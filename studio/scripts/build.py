"""Render an EDL: prepare graded 1080x1920 shots from originals, assemble, finish, mix, export versions."""
import hashlib, shutil, subprocess
from common import *
import edit as E, grade as G, looks as LK, sound as SND
import timeline as TL, vs_common as VC

W, H = 1080, 1920
TAGS = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"


def base_shot(s, m, work, fps):
    """Crop, zoom and scale the needed seconds of the original to a near-lossless vertical master."""
    pad = 0.25
    a, z = max(0, s["in"] - pad), min(m["duration"], s["out"] + pad)
    keep = round(m["fps"]) if m["fps"] >= fps * 1.8 else fps
    key = hashlib.md5(json.dumps([m["src"], m["mtime"], a, z, keep, s.get("zoom"), s.get("cx"), s.get("cy"), s.get("punch"), s.get("flash"), s.get("fx"), s["in"], s["out"], W, H, s.get("tight"), 3]).encode()).hexdigest()[:12]
    out = f"{work}/base_{key}.mov"
    if os.path.exists(out):
        return out, a
    if m["hdr"]:
        sys.exit(f"{m['id']} is HDR ({m['transfer']}); this FFmpeg build has no zscale for a correct SDR conversion. Install a full build or export SDR first.")
    w, h = m["width"], m["height"]
    r, k = W / H, s.get("tight", 1)
    cw, ch = (min(w, int(h * r)), h) if w / h > r else (w, min(h, int(w / r)))
    cw, ch = int(cw * k) // 2 * 2, int(ch * k) // 2 * 2
    x = int(min(max(s.get("cx", 0.5) * w - cw / 2, 0), w - cw)) // 2 * 2
    y = int(min(max(s.get("cy", 0.5) * h - ch / 2, 0), h - ch)) // 2 * 2 if h > ch else 0
    vf = [f"fps={keep}", f"crop={cw}:{ch}:{x}:{y}"]
    z0, z1 = s.get("zoom") or (1, 1)
    punch = s.get("punch") or []
    if (z0, z1) != (1, 1) or punch:
        i0, i1 = s["in"] - a, s["out"] - a
        p = f"clip((it-{i0:.3f})/{max(i1 - i0, .1):.3f},0,1)"
        e = f"{z0}+({z1 - z0:.4f})*{p}" + "".join(f"+{k['amount']}*exp(-pow((it-{k['at'] - a:.3f})/{k.get('dur', .12)},2))" for k in punch)
        vf.append(f"zoompan=z='max(1,{e})':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={keep}")
    else:
        vf.append(f"scale={W}:{H}:flags=lanczos")
    if s.get("flash"):
        t = s["in"] - a
        vf.append(f"eq=brightness=0.22:enable='between(t,{t - .001:.3f},{t + 2.2 / keep:.3f})'")
    for x in s.get("fx") or []:
        t, g, d = x["at"] - a - 0.5 / keep, x.get("gain", 0.8), x.get("decay", 0.07)
        vf.append(f"eq=brightness='{g}*exp(-(t-{t:.4f})/{d})':eval=frame:enable='between(t,{t:.4f},{t + 5 * d:.4f})'")
    ff(["-ss", f"{a:.4f}", "-t", f"{z - a:.4f}", "-i", m["src"], "-map", "0:v:0", "-map", "0:a:0?", "-vf", ",".join(vf + [TAGS, "format=yuv420p"]),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out])
    return out, a


def look_finish(edl):
    n = edl["grade"]["look"]
    return LK.get(n).get("finish", {}) if n in LK.names() else {}


def hero_still(shot_base, cfg, work):
    chain, _ = G.shot_chain(shot_base, {**cfg, "look": "none", "match_strength": 0}, work)
    p = f"{work}/hero.png"
    ff(["-ss", "0.5", "-i", shot_base, "-vf", chain or "null", "-frames:v", "1", p])
    return p


def resolve_sfx(edl, spec, work):
    """Place each effect so its loudest point lands on the shot start or on the rep peak."""
    _, _, fps, clips = TL.load_spec(spec, work)
    TL.resolve(clips, fps)
    pos = {}
    for s, c in zip(edl["shots"], clips):
        sm, T, fr = c["_map"]
        r = TL.rate_fn(c)
        pos[s["id"]] = (c["S"] + c["_tr"]["dur"] / 2, c["S"] + TL.out_time(s["hit"] - s["_a"] - c["in"], sm, T, fr, r(c["in"]), r(c["out"])))
    out = []
    for x in edl["sfx"]:
        t = x["t"] if "t" in x else pos[x["at_shot_start"]][0] if "at_shot_start" in x else pos[x["at_hit"]][1]
        k = SND.sfx_peak(x["kind"])
        out.append({**x, "target": round(t, 3), "t": round(max(0, t - k), 3), "file": SND.sfx_file(x["kind"])})
    return out, pos


def patched_run(fps, orig=TL.run):
    """Engine 2.2.0 drops the frame rate after a plain cut, so a later xfade silently ends the picture."""
    def run(cmd, *a, **k):
        g = next((c for c in cmd if str(c).endswith("assemble.txt")), None)
        if g:
            with open(g) as f:
                t = f.read()
            t = re.sub(r"offset=([\d.]+)", lambda m: f"offset={max(0, float(m[1]) - 0.002):.4f}", t)
            with open(g, "w") as f:
                f.write(t.replace("concat=n=2:v=1:a=0,settb=AVTB", f"concat=n=2:v=1:a=0,fps={fps},settb=AVTB"))
        for v in (c for c in cmd if str(c).endswith(".v.txt")):
            with open(v) as f:
                t = f.read()
            with open(v, "w") as f:
                f.write(re.sub(r"(minterpolate=[^,]*),(?!fps=)", rf"\1,fps={fps}:start_time=0,", t))
        return orig(cmd, *a, **k)
    return run


def frame_count(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f], capture_output=True, text=True)
    return int(r.stdout.strip().strip(",") or 0)


def next_version(project):
    d = path("output", "review", mk=True)
    n = [int(m.group(1)) for f in os.listdir(d) if (m := re.fullmatch(re.escape(project) + r"_v(\d+)\.mp4", f))]
    return max(n, default=0) + 1


def remix(plan, silent_src, picture, out, work):
    """Same picture, new audio mix: used for the clean version without copyrighted music."""
    from audio_chain import build_mix_graph
    info = VC.probe(silent_src)
    inp, lines, label = build_mix_graph(plan, info, info["duration"], platform="reels", pdir=work, work=work, first_input=1, src_path=silent_src)
    g = f"{work}/remix.txt"
    with open(g, "w") as f:
        f.write(";\n".join(lines))
    VC.run(["ffmpeg", "-y", "-hide_banner", "-i", silent_src, *inp, "-i", picture, "-filter_complex_script", g, "-map", f"{1 + inp.count('-i')}:v:0", "-map", label,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{info['duration']:.4f}", "-movflags", "+faststart", out])


def build(project, fast=False):
    edl = E.relock(load(report(project, "edl.json")))
    global W, H
    W, H = edl.get("size", (1080, 1920))
    media = {c["id"]: c for c in load(report(project, "media.json"))["clips"]}
    work = path("working", "scenes", project, "build", mk=True)
    for c in media.values():
        st = os.stat(c["src"])
        if (st.st_size, st.st_mtime) != (c["size"], c["mtime"]):
            sys.exit(f"{c['src']} changed since ingest; run ingest again")
    fps, shots = edl["fps"], edl["shots"]
    bases = []
    for s in shots:
        b, s["_a"] = base_shot(s, media[s["clip"]], work, fps)
        bases.append(b); print("prepared", s["id"])
    hero_i = next((i for i, s in enumerate(shots) if s["role"] == "hook"), 0)
    hero = hero_still(bases[hero_i], edl["grade"], work) if edl["grade"].get("match_strength") else None
    spec = {"format": "16:9" if W > H else "9:16", "width": W, "height": H, "fps": fps, "clips": []}
    for i, (s, b) in enumerate(zip(shots, bases)):
        cfg = {**edl["grade"], **s.get("grade", {})}
        chain, s["grade_info"] = G.shot_chain(b, cfg, work, None if i == hero_i else hero)
        extra = ",".join(LK.finish_filters({**look_finish(edl), **s.get("finish", {})})).replace("W2:H2", f"{W}:{H}")
        bg = s.get("background", edl.get("background"))
        g = f"{work}/graded_{hashlib.md5((b + chain + extra + (json.dumps(bg) if bg else '')).encode()).hexdigest()[:12]}.mov"
        if not os.path.exists(g):
            ff(["-i", b, "-vf", ",".join(x for x in (chain, extra, "scale=out_color_matrix=bt709:out_range=tv", "format=yuv420p", TAGS) if x),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-c:a", "copy", g])
            if bg:
                import separate
                separate.run(g, bg, W, H, fps)
        c = {"src": g, "in": round(s["in"] - s["_a"], 4), "out": round(s["out"] - s["_a"], 4), "audio": s.get("audio", "keep"), "volume": s.get("volume", 0.25)}
        for k in ("speed", "smooth", "transition", "reverse"):
            if s.get(k) and not (fast and k == "smooth"):
                c[k] = s[k]
        for k in ("speedRamp", "freeze"):
            if s.get(k):
                c[k] = [{**r, "at": r["at"] - s["_a"]} for r in s[k]]
        spec["clips"].append(c); print("graded", s["id"], s["grade_info"])
    save(f"{work}/timeline_spec.json", spec)
    sfx, pos = resolve_sfx(edl, spec, work)
    TL.run = patched_run(fps)
    TL.build(spec, work, transcribe=False, spec_base=work)
    n, want = frame_count(f"{work}/assembled.mp4"), round(edl["duration"] * fps)
    if abs(n - want) > 1:
        sys.exit(f"assembly is broken: {n} frames, expected {want}")
    cut = f"{work}/assembled.mp4"
    soft = edl.get("text_style") == "soft"
    if soft:
        import softtext
        cut = softtext.dissolve(edl, spec, cut, work, W, H)
        cut = softtext.run(edl, cut, work, W, H)
    elif any(x.get("text") for x in shots):
        import depthtext
        cut = depthtext.run(edl, cut, work, W, H)
    import moves
    if not soft and any(x.get("enter") in ("pop", "bloom") or x.get("pulse") for x in shots):
        import maskflash
        cut = maskflash.run(edl, bases, cut, work, W, H)
    if any(x.get("enter") in moves.KINDS or x.get("echo") for x in shots):
        cut = moves.run(edl, cut, work, W, H)
    mus = edl.get("music") or {}
    plan = {"output": {"width": W, "height": H, "fps": fps}, "finish": {**edl["finish"], **{k: v for k, v in look_finish(edl).items() if k in ("grain", "vignette", "sharpen")}}, "audio": {"platform": "reels", "voice": False, **edl.get("audio", {})}, "roomTone": False,
            "sfx": [{"t": x["t"], "file": x["file"], "gain": x["gain"]} for x in sfx]}
    if mus.get("src"):
        plan["music"] = {"src": mus["src"], "start": mus["start"], "volume": mus.get("volume", 0.8), "duck": False, "fadeOut": 1.0}
    save(f"{work}/plan.json", plan)
    v = next_version(project)
    out = path("output", "review", mk=True) + f"/{project}_v{v:02d}.mp4"
    r = subprocess.run([sys.executable, f"{ENGINE}/finish.py", f"{work}/plan.json", "--in", cut, "--out", out, "--platform", "reels"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout[-1500:] + r.stderr[-1500:])
    if mus.get("src"):
        clean = out.replace(".mp4", "_clean-no-music.mp4")
        remix({k: x for k, x in plan.items() if k != "music"}, f"{work}/assembled.mp4", out, clean, work)
    edl["render"] = {"version": v, "file": out, "sfx": sfx, "hits": {k: round(p[1], 3) for k, p in pos.items()}, "starts": {k: round(p[0], 3) for k, p in pos.items()}}
    for s in shots:
        s.pop("_a", None)
    save(report(project, f"edl_v{v:02d}.json"), edl)
    write_reports(project, edl, media, v)
    print("review render:", out)
    return out


def write_reports(project, edl, media, v):
    L1 = [f"# {project} v{v:02d}: source timestamps", "", "| Shot | On timeline | Source file | Source in-out | Speed | Role | Why |", "|---|---|---|---|---|---|---|"]
    for s in edl["shots"]:
        sp = "ramp " + "/".join(str(r["rate"]) for r in s["speedRamp"]) if s.get("speedRamp") else str(s.get("speed", 1)) + "x"
        L1.append(f"| {s['id']} | {s['start']:.2f}-{s['end']:.2f} | {os.path.basename(media[s['clip']]['src'])} | {s['in']:.2f}-{s['out']:.2f} | {sp} | {s['role']} | {s['why']} |")
    with open(report(project, f"source_timestamps_v{v:02d}.md"), "w") as f:
        f.write("\n".join(L1) + "\n")
    m = edl.get("music") or {}
    L2 = [f"# {project} v{v:02d}: editing report", "", f"- Style: {edl['style']}", f"- Length: {edl['duration']:.2f}s, {len(edl['shots'])} shots, {edl['fps']} fps",
          f"- Grade: {edl['grade']['look']} at {edl['grade']['intensity']}, hero match {edl['grade'].get('match_strength', 0)}",
          f"- Music: {os.path.basename(m['src']) + ' from ' + format(m['start'], '.2f') + 's' if m.get('src') else 'none embedded'} ({m.get('bpm')} BPM)",
          *( [f"- Add in Instagram: {m['instagram']}"] if m.get("instagram") else []), f"- Drop on timeline: {edl.get('drop')}", "", "## Sound effects", "",
          *[f"- {x['target']:.2f}s {x['kind']}: {x.get('why', '')}" for x in edl["render"]["sfx"]], "", "## Per-shot grade", "",
          *[f"- {s['id']}: {s.get('grade_info')}" for s in edl["shots"]]]
    with open(report(project, f"editing_report_v{v:02d}.md"), "w") as f:
        f.write("\n".join(L2) + "\n")


def approve(project, v=None):
    v = v or next_version(project) - 1
    q = load(report(project, f"qc_v{v:02d}.json"))
    if q["fails"]:
        sys.exit("QC has failures, not promoting: " + "; ".join(q["fails"]))
    if not q.get("visual_review"):
        sys.exit("visual review not recorded: view the QC sheets, then run `review PROJECT --notes ...`")
    d = path("output", "final", mk=True)
    for suf in ("", "_clean-no-music"):
        src = path("output", "review") + f"/{project}_v{v:02d}{suf}.mp4"
        if os.path.exists(src):
            dst = f"{d}/{project}_final_v{v:02d}{suf}.mp4"
            shutil.copy2(src, dst); print(dst)
