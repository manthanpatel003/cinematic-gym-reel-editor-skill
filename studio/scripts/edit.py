"""Draft a beat-locked edit decision list from ranked candidates. Claude then refines edl.json by eye."""
from common import *
import timeline as TL

FPS_KEEP = (24, 25, 30, 50, 60)


def grid(edl):
    """Beat times on the output timeline, starting at 0."""
    m, total = edl.get("music") or {}, edl["target_duration"] + 8
    if m.get("beats"):
        b = [x - m["start"] for x in m["beats"] if x >= m["start"] - 0.02]
        if len(b) > 2:
            while b[-1] < total:
                b.append(b[-1] + (b[-1] - b[-9]) / 8 if len(b) > 9 else b[-1] + b[-1] - b[-2])
            return [max(0.0, b[0])] + b[1:] if b[0] < 0.05 else [0.0] + b
    p = 60 / float(m.get("bpm") or 130)
    return [i * p for i in range(int(total / p) + 2)]


def shot_len(clip, fps):
    s, T, fr = TL.time_map(clip, fps)
    return TL.with_freezes(s, T, fr)[-1]


def fit_out(clip, target, fps, limit):
    """Find the source out-point so the ramped shot lasts exactly `target` output seconds."""
    lo, hi = clip["in"] + 0.05, limit
    if shot_len({**clip, "out": hi}, fps) < target:
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        if shot_len({**clip, "out": mid}, fps) < target:
            lo = mid
        else:
            hi = mid
    return round(hi, 4)


def relock(edl):
    """Recompute every out-point so cuts land exactly on beats after any manual change."""
    media = {c["id"]: c for c in load(report(edl["project"], "media.json"))["clips"]}
    g, fps, b = grid(edl), edl["fps"], 0
    q = lambda x: round(x * fps) / fps
    for i, s in enumerate(edl["shots"]):
        nxt = edl["shots"][i + 1] if i + 1 < len(edl["shots"]) else None
        over = float((nxt.get("transition") or {}).get("dur", 0)) if nxt and isinstance(nxt.get("transition"), dict) else 0
        lead = float((s.get("transition") or {}).get("dur", 0)) if i and isinstance(s.get("transition"), dict) else 0
        a, z = q(g[b]) - lead / 2, q(g[b + s["beats"]]) + over / 2
        limit = media[s["clip"]]["duration"] - 0.05
        out = fit_out({**s, "out": limit}, q(z - a), fps, limit)
        if out is None:
            need = shot_len({**s, "out": limit}, fps)
            s["in"] = round(max(0.0, s["in"] - (q(z - a) - need) * 1.2), 3)
            out = fit_out({**s, "out": limit}, q(z - a), fps, limit)
            if out is None:
                sys.exit(f"{s['id']}: source clip too short for {s['beats']} beats, lower `beats`")
        s["out"], s["start"], s["end"] = out, round(q(g[b]), 3), round(q(g[b + s["beats"]]), 3)
        b += s["beats"]
    edl["duration"] = edl["shots"][-1]["end"]
    return edl


def pick_style(clips):
    luma = sum(c["luma"] for c in clips) / len(clips)
    reps = sum(c["rep_count_estimate"] for c in clips)
    move = max((p["move"] for c in clips for p in c["candidates"]), default=0)
    if luma < 0.24:
        return "dark-cinematic"
    if reps >= 8 and move > 0.6:
        return "aggressive-gym"
    return "premium-fitness"


def draft(project, style="auto", duration=None, music=None, start=None, bpm=None, instagram=None, wide=False, sfx=False, mask_flash=False):
    prof, styles = profile(), load(path("config", "styles.json"))
    media = {c["id"]: c for c in load(report(project, "media.json"))["clips"]}
    clips = [c for c in load(report(project, "analysis.json"))["clips"] if c["candidates"]]
    if not clips:
        sys.exit("no usable footage found; see analysis.json")
    if style == "auto":
        style = prof["style"] if prof["style"] != "auto" else pick_style(clips)
    st, duration = styles[style], duration or prof["export"]["duration"]
    rates = [round(media[c["id"]]["fps"]) for c in clips]
    base = max(set(rates), key=rates.count)
    fps = min(FPS_KEEP, key=lambda f: abs(f - base)) if prof["export"]["fps"] == "source" else prof["export"]["fps"]
    mus = {"bpm": bpm or prof["audio"]["no_music_bpm"], "instagram": instagram}
    drop = None
    if music:
        from sound import analyze_music
        a = analyze_music(music)
        save(report(project, "music.json"), a)
        d = a["drops"][0]["t"] if a["drops"] else None
        if start is None:
            before = [x for x in a["beats"] if d and x <= d - min(5, duration * 0.2)]
            start = before[-1] if before else (a["beats"][0] if a["beats"] else 0)
        mus = {"src": a["src"], "start": start, "bpm": a["bpm"], "beats": a["beats"], "volume": 0.8}
        drop = d - start if d and start < d < start + duration * 0.7 else None
    edl = {"project": project, "style": style, "fps": fps, "target_duration": duration, "music": mus, "drop": drop,
           "grade": dict(prof["grade"]) if prof["grade"].get("locked") else {**prof["grade"], "intensity": st["intensity"], "exposure": st["exposure"]}, "size": [1920, 1080] if wide else [prof["export"]["width"], prof["export"]["height"]],
           "audio": {} if music else {"lufs": -20, "tp": -3}, "finish": prof["finish"],
           "ambience": st["ambience"], "shots": [], "sfx": []}
    g = grid(edl)
    pool = sorted(({**p, "clip": c["id"], "move_guess": c["movement_guess"]} for c in clips for p in c["candidates"]), key=lambda p: -p["score"])
    hook = pool.pop(0)
    rest = [p for p in pool if p["clip"] != hook["clip"]] or pool
    end = rest[0] if rest else None
    if end:
        pool.remove(end)
    plan, b, k, used = [(hook, 2 if g[2] > 0.8 else 4, "hook")], 2 if g[2] > 0.8 else 4, 0, {hook["clip"]: 1}
    order = sorted({p["clip"] for p in pool})
    tail = 4
    while pool and g[min(b + tail, len(g) - 1)] < duration:
        last = plan[-1][0]["clip"]
        def rank(p):
            return p["score"] - 0.13 * used.get(p["clip"], 0) - (0.3 if p["clip"] == last else 0) - 0.12 * abs(order.index(p["clip"]) / max(len(order) - 1, 1) - g[b] / duration)
        p = max(pool, key=rank); pool.remove(p)
        n = st["beats_per_shot"][k % len(st["beats_per_shot"])]
        at_drop = drop is not None and g[b] <= drop < g[b + n]
        plan.append((p, max(n, 4) if at_drop else n, "drop" if at_drop else "build"))
        used[p["clip"]] = used.get(p["clip"], 0) + 1; b += plan[-1][1]; k += 1
    if end:
        plan.append((end, tail, "ending"))
    ramps, b = st["ramps"], 0
    for i, (p, n, role) in enumerate(plan):
        want = g[b + n] - g[b]
        s = {"id": f"s{i + 1:02d}", "clip": p["clip"], "role": role, "beats": n, "hit": p["t"], "in": round(max(0, p["t"] - want * 0.45), 3),
             "why": f"{role}: {p['kind']} of {p['move_guess']}, score {p['score']}", "cx": p["cx"], "audio": "keep", "volume": st["ambience"]}
        if st["zoom"]:
            s["zoom"] = [1.0, 1 + st["zoom"]] if i % 2 == 0 else [1 + st["zoom"], 1.0]
        if ramps and role in ("hook", "drop", "ending") and want > 0.9:
            hfr = media[p["clip"]]["fps"] / fps >= 1.8
            s["in"] = round(max(0, p["t"] - want * 0.7), 3)
            s["speed"] = 1.5
            s["speedRamp"] = [{"at": p["t"], "rate": 0.5 if hfr else 0.65, "ramp": 0.35}]
            s["smooth"] = not hfr
            ramps -= 1
        if i and role == "drop" and st["flash"]:
            s["flash"] = True
        if i and st["transition"] == "whip" and p["clip"] != plan[i - 1][0]["clip"] and role != "drop" and i % 4 == 0:
            s["transition"] = {"type": "whip", "dur": round(6 / fps, 3)}
        edl["shots"].append(s); b += n
    relock(edl)
    edl["sfx"] = draft_sfx(edl, st) if sfx else []
    if mask_flash:
        for s in edl["shots"]:
            s.pop("flash", None); s.pop("transition", None)
            s["enter"] = None if s["role"] == "hook" else "bloom" if s["role"] in ("drop", "ending") else "pop"
        relock(edl)
    save(report(project, "edl.json"), edl)
    print(f"{style}: {len(edl['shots'])} shots, {edl['duration']}s @ {fps}fps, drop {drop}, sfx {len(edl['sfx'])} -> reports/{project}/edl.json")


def draft_sfx(edl, st):
    """Effects follow real moments: reps, the drop and visible transitions."""
    out, kinds = [], st["sfx"]
    gain = profile()["sfx"]["gain"]
    cap = max(2, int(edl["duration"] / 10 * profile()["sfx"]["max_per_10s"]))
    for s in edl["shots"]:
        if s["role"] == "drop":
            if "riser" in kinds and s["start"] > 1.3:
                out.append({"at_shot_start": s["id"], "kind": "riser", "gain": gain * 0.7, "why": "tension into the drop"})
            low = next((k for k in kinds if k in ("bass-drop", "sub-drop")), None)
            if low:
                out.append({"at_shot_start": s["id"], "kind": low, "gain": gain, "why": "drop"})
        elif isinstance(s.get("transition"), dict) and "whoosh-short" in kinds:
            out.append({"at_shot_start": s["id"], "kind": "whoosh-short", "gain": gain * 0.7, "why": "whip transition"})
        elif s["role"] in ("hook", "ending") and "thud" in kinds:
            out.append({"at_hit": s["id"], "kind": "thud", "gain": gain, "why": "peak of the rep"})
        elif "plate-clank" in kinds and "bottom" in s["why"] and int(s["id"][1:]) % 3 == 0:
            out.append({"at_hit": s["id"], "kind": "plate-clank", "gain": gain * 0.6, "why": "bottom of the rep"})
    return out[:cap]
