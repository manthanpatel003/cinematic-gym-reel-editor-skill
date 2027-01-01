"""Inspect the rendered file itself: picture faults, cuts, colour drift, sync, loudness. Builds sheets for viewing."""
import subprocess
import cv2, numpy as np
from common import *


def gate(rep, name, ok, value, need, hard=True):
    st = "pass" if ok else "fail" if hard else "warn"
    rep["checks"].append({"check": name, "status": st, "value": value, "expected": need})
    if st != "pass":
        rep["fails" if hard else "warns"].append(f"{name}: {value} (expected {need})")


def frames_of(f, w=270, h=480):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f, "-vf", f"scale={w}:{h}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n = w * h * 3
    while len(b := p.stdout.read(n)) == n:
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


def tile(imgs, cols, out):
    from PIL import Image, ImageDraw
    w, h = imgs[0][1].shape[1], imgs[0][1].shape[0]
    S = Image.new("RGB", (cols * (w + 4), ((len(imgs) + cols - 1) // cols) * (h + 18)))
    for i, (lab, f) in enumerate(imgs):
        x, y = (i % cols) * (w + 4), (i // cols) * (h + 18)
        S.paste(Image.fromarray(f[..., ::-1]), (x, y + 14)); ImageDraw.Draw(S).text((x + 2, y + 1), lab, fill="white")
    S.save(out, quality=86)


def qc(project, v=None):
    from build import next_version
    import color as C, audio_chain as A
    v = v or next_version(project) - 1
    edl = load(report(project, f"edl_v{v:02d}.json"))
    f, fps = edl["render"]["file"], edl["fps"]
    rep = {"file": f, "checks": [], "fails": [], "warns": []}
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", f], capture_output=True, text=True).stdout)
    vs, au = (next(s for s in p["streams"] if s["codec_type"] == k) for k in ("video", "audio"))
    dur, nf = float(p["format"]["duration"]), int(vs["nb_read_packets"])
    gate(rep, "resolution", (vs["width"], vs["height"]) == tuple(edl.get("size", (1080, 1920))), f"{vs['width']}x{vs['height']}", "planned size")
    gate(rep, "square pixels", vs.get("sample_aspect_ratio", "1:1") == "1:1", vs.get("sample_aspect_ratio"), "1:1")
    gate(rep, "codec", vs["codec_name"] == "h264" and vs["pix_fmt"] == "yuv420p", f"{vs['codec_name']} {vs['pix_fmt']}", "h264 yuv420p")
    tags = [vs.get(k) for k in ("color_primaries", "color_transfer", "color_space")]
    gate(rep, "Rec.709 tags", tags == ["bt709"] * 3, tags, "bt709")
    gate(rep, "constant frame rate", vs["avg_frame_rate"] == vs["r_frame_rate"] and abs(nf / fps - float(vs["duration"])) < 2 / fps, f"{vs['avg_frame_rate']} / {nf} frames", f"{fps} constant")
    gate(rep, "duration", abs(dur - edl["duration"]) < 0.1, round(dur, 3), edl["duration"])
    gate(rep, "audio matches video length", abs(float(vs["duration"]) - float(au["duration"])) < 0.08, round(float(vs["duration"]) - float(au["duration"]), 3), "<0.08s")
    br = int(p["format"]["bit_rate"]) / 1e6
    gate(rep, "bitrate", 3 <= br <= 40, round(br, 1), "3-40 Mbps", hard=False)

    gate(rep, "complete picture", abs(nf - edl["duration"] * fps) <= 1, f"{nf} frames", round(edl["duration"] * fps))
    cuts = [c for s in edl["shots"][1:] if (c := round(s["start"] * fps)) < nf - 1]
    soft = {round(s["start"] * fps) for s in edl["shots"][1:] if isinstance(s.get("transition"), dict)}
    ramps = [(s["start"], s["end"]) for s in edl["shots"] if s.get("speedRamp") or s.get("freeze") or (s.get("speed", 1) < 1)]
    prev, diff, luma, thumbs, near, stat = None, [], [], [], {}, []
    want = {c + d for c in cuts for d in (-1, 0)}
    step = max(1, int(fps / 2))
    for i, fr in enumerate(frames_of(f, *((480, 270) if vs["width"] > vs["height"] else (270, 480)))):
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        luma.append(g.mean())
        diff.append(0 if prev is None else float(np.abs(g.astype(int) - prev).mean())); prev = g.astype(int)
        if i % step == 0:
            thumbs.append((f"{i / fps:.1f}s", cv2.resize(fr, (288, 162) if fr.shape[1] > fr.shape[0] else (162, 288), interpolation=cv2.INTER_AREA)))
        if i in want:
            near[i] = cv2.resize(fr, (288, 162) if fr.shape[1] > fr.shape[0] else (162, 288), interpolation=cv2.INTER_AREA)
        if i % 5 == 0:
            lab = cv2.cvtColor(fr.astype(np.float32) / 255, cv2.COLOR_BGR2LAB).reshape(-1, 3)
            sk = C.skin_mask_frame(fr[..., ::-1].astype(np.float32) / 255) > 0
            r = fr[..., ::-1][sk].astype(float) if sk.sum() > 400 else None
            stat.append((i / fps, lab.mean(0), None if r is None else r.mean(0), float((g <= 17).mean()), float((g >= 250).mean())))
    diff, luma = np.array(diff), np.array(luma)
    dark = np.nonzero(luma < 8)[0]
    gate(rep, "black frames", len(dark) == 0, [round(i / fps, 2) for i in dark[:8]], "none")
    run, worst, at = 0, 0, 0
    for i, d in enumerate(diff[1:], 1):
        run = run + 1 if d < 0.02 else 0
        if run > worst:
            worst, at = run, i / fps
    in_ramp = any(a - 0.1 <= at <= b + 0.1 for a, b in ramps)
    gate(rep, "frozen frames", worst <= (4 if in_ramp else 2), f"{worst} repeats near {at:.2f}s", "<=2")
    masked = {round(s["start"] * fps) for s in edl["shots"] if s.get("enter")}
    hits = []
    for c in cuts:
        w = diff[max(1, c - 4):c + 5]
        k = max(1, c - 4) + int(np.argmax(w))
        hits.append((c, k, float(w.max())))
    off = [(round(c / fps, 2), k - c) for c, k, d in hits if c not in soft and k != c and d > 6 and c not in masked]
    gate(rep, "cuts on planned beat frames", not off, off or f"{len(cuts)} cuts exact", "0 frames off", hard=False)
    typical = np.median(diff[1:]) + 1e-6
    legit = {j for c in cuts for j in range(c - 8 if c in soft else c - 1, (c + 9 if c in soft else c + 4))}
    odd = [round(i / fps, 2) for i in range(2, len(diff) - 1) if i not in legit and diff[i] > max(25, 12 * typical) and diff[i + 1] > max(25, 12 * typical)]
    gate(rep, "single-frame glitches", not odd, odd[:6], "none")
    lj = np.abs(np.diff(luma)) > 25
    per_s = max((int(lj[i:i + int(fps)].sum()) for i in range(0, max(1, len(lj) - int(fps)))), default=0)
    gate(rep, "flashing (photosensitivity)", per_s <= 6, per_s, "<=6 luma jumps in any second")

    shots = []
    for s in edl["shots"]:
        xs = [x for x in stat if s["start"] + 0.1 <= x[0] < s["end"] - 0.05] or [min(stat, key=lambda x: abs(x[0] - (s["start"] + s["end"]) / 2))]
        sk = [x[2] for x in xs if x[2] is not None]
        o = {"id": s["id"], "L": round(float(np.mean([x[1][0] for x in xs])), 1), "a": round(float(np.mean([x[1][1] for x in xs])), 1), "b": round(float(np.mean([x[1][2] for x in xs])), 1),
             "crushed": round(float(np.mean([x[3] for x in xs])), 3), "clipped": round(float(np.mean([x[4] for x in xs])), 3)}
        if sk:
            r, gg, b = np.mean(sk, 0) / 255
            mx, mn = max(r, gg, b), min(r, gg, b)
            o["skin_hue"] = round(float((60 * ((gg - b) / (mx - mn + 1e-6))) % 360), 1); o["skin_sat"] = round(float((mx - mn) / (mx + 1e-6)), 2)
        shots.append(o)
    rep["shots"] = shots
    med = {k: np.median([o[k] for o in shots]) for k in "Lab"}
    drift = [o["id"] for o in shots if abs(o["L"] - med["L"]) > 16 or np.hypot(o["a"] - med["a"], o["b"] - med["b"]) > 12]
    gate(rep, "colour consistency", not drift, drift or "all shots close", "within 16 L / 12 ab of median", hard=False)
    gate(rep, "crushed shadows", max(o["crushed"] for o in shots) < 0.35, max(o["crushed"] for o in shots), "<35% of any shot at black", hard=False)
    gate(rep, "clipped highlights", max(o["clipped"] for o in shots) < 0.06, max(o["clipped"] for o in shots), "<6%", hard=False)
    sk = [o for o in shots if "skin_hue" in o]
    ms = np.median([o["skin_sat"] for o in sk]) if sk else 0
    bad = [o["id"] for o in sk if not (8 <= o["skin_hue"] <= 38) or o["skin_sat"] > 0.6 or abs(o["skin_sat"] - ms) > 0.14]
    gate(rep, "skin tone", not bad, bad or (f"{len(sk)} shots with skin-coloured areas ok" if sk else "no skin found"), "hue 8-38, saturation <=0.6 and even between shots", hard=False)
    leg = C.qc(f)
    gate(rep, "legal levels", bool(leg.get("legal", True)), {k: leg.get(k) for k in ("ymin", "ymax", "brng_pct_max")}, "EBU R103", hard=False)

    a = A.measure(f)
    aim = (edl.get("audio") or {}).get("lufs", -14)
    gate(rep, "loudness", abs(a["I"] - aim) <= 1.2, a["I"], f"{aim} +-1.2 LUFS")
    gate(rep, "true peak", a["TP"] <= -0.9, a["TP"], "<= -1 dBTP")
    y = A.decode(f, sr=48000, ch=2)
    m = np.abs(y).max(1)
    n = len(m) // 4800
    rms = np.sqrt((y[:n * 4800].mean(1).reshape(n, 4800) ** 2).mean(1))
    quiet = [round(i / 10, 1) for i in range(3, n - 5) if rms[i] < 10 ** (-65 / 20)]
    gate(rep, "digital silence", len(quiet) < 5, quiet[:6], "<0.5s", hard=False)
    ck = np.nonzero(np.abs(np.diff(y[:, 0])) > 0.9)[0]
    gate(rep, "audio clicks", len(ck) == 0, [round(i / 48000, 2) for i in ck[:5]], "none", hard=False)
    beats = (edl.get("music") or {}).get("beats") if (edl.get("music") or {}).get("src") else None
    if beats:
        import librosa
        mono = librosa.resample(y.mean(1), orig_sr=48000, target_sr=22050)
        env = librosa.onset.onset_strength(y=mono, sr=22050, hop_length=128)
        st = edl["music"]["start"]
        ref = np.zeros(len(env)); fr = 22050 / 128
        for b in beats:
            k = int(round((b - st) * fr))
            if .13 * fr < k < len(ref):  # the file starting is not a drum hit
                ref[max(0, k - 2):k + 3] = 1
        lags = range(-int(0.12 * fr), int(0.12 * fr) + 1)
        c = [float((np.roll(env, -l) * ref).sum()) for l in lags]
        off = list(lags)[int(np.argmax(c))] / fr
        gate(rep, "music in sync with beat grid", abs(off) <= 0.05, round(off, 3), "within 50 ms")

    od = path("reports", project, f"qc_v{v:02d}", mk=True)
    for n in range(0, len(thumbs), 40):
        tile(thumbs[n:n + 40], 6 if vs["width"] > vs["height"] else 10, f"{od}/timeline_{n // 40 + 1}.jpg")
    pairs = [(f"{s['id']} {'last' if d else 'first'} {(c - d) / fps:.2f}s", near[c - d]) for s, c in zip(edl["shots"][1:], cuts) for d in (1, 0) if c - d in near]
    for n in range(0, len(pairs), 40):
        tile(pairs[n:n + 40], 6 if vs["width"] > vs["height"] else 10, f"{od}/cuts_{n // 40 + 1}.jpg")
    for t in sorted({round(s["start"] + (s["end"] - s["start"]) * 0.5, 2) for s in edl["shots"]})[::max(1, len(edl["shots"]) // 4)][:5]:
        ff(["-ss", t, "-i", f, "-frames:v", "1", "-strict", "unofficial", "-q:v", "3", f"{od}/full_{t:06.2f}s.jpg"])
    ff(["-i", f, "-filter_complex", "[0:a]asplit[a][b];[a]showwavespic=s=1400x240:colors=0x6cc4ff[w];[b]showspectrumpic=s=1400x360:legend=0,scale=1400:360[s];[w][s]vstack", "-frames:v", "1", f"{od}/audio.png"])
    e = subprocess.run([sys.executable, f"{ENGINE}/qc.py", f, "--platform", "reels", "--out-dir", od], capture_output=True, text=True)
    ej = f"{od}/qc_{os.path.basename(f)[:-4]}.json"
    if os.path.exists(ej):
        for r in load(ej)["checks"]:
            if r["status"] in ("fail", "warn"):
                gate(rep, "engine: " + r["check"], False, r["value"], r["expected"], hard=False)
    else:
        gate(rep, "engine QC", False, (e.stdout + e.stderr)[-300:], "report written", hard=False)
    rep["visual_review"] = None
    rep["not_verified"] = ["Claude cannot hear audio: loudness, peaks, sync and spectrum are measured, not listened to", "movement and form quality need a human eye"]
    save(report(project, f"qc_v{v:02d}.json"), rep)
    for c in rep["checks"]:
        print(f"{c['status'].upper():5} {c['check']}: {c['value']}")
    print(f"\n{len(rep['fails'])} fail, {len(rep['warns'])} warn. View every image in {od}")
    return rep


def review(project, notes, v=None):
    from build import next_version
    v = v or next_version(project) - 1
    p = report(project, f"qc_v{v:02d}.json")
    r = load(p); r["visual_review"] = notes; save(p, r)
    print("recorded")
