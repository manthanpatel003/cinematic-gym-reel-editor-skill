"""Score every clip: exposure, sharpness, shake, movement, reps, sound hits. Writes ranked candidate moments."""
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
from scipy.signal import find_peaks, savgol_filter
from common import *

RATE = 7.5
JOINTS = {"left_elbow": (11, 13, 15), "right_elbow": (12, 14, 16), "left_knee": (23, 25, 27), "right_knee": (24, 26, 28),
          "left_hip": (11, 23, 25), "right_hip": (12, 24, 26), "left_shoulder": (13, 11, 23), "right_shoulder": (14, 12, 24)}


def pose_model():
    m = path("config", "models", "pose_landmarker_lite.task")
    if not os.path.exists(m):
        return None
    try:
        import mediapipe as mp
        from mediapipe.tasks import python as P
        from mediapipe.tasks.python import vision as V
        opt = V.PoseLandmarkerOptions(base_options=P.BaseOptions(model_asset_path=m, delegate=P.BaseOptions.Delegate.CPU),
                                      running_mode=V.RunningMode.VIDEO)
        lm = V.PoseLandmarker.create_from_options(opt)
        return lambda rgb, ms: lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ms).pose_landmarks
    except Exception as e:
        print("pose model unavailable, using motion only:", e)
        return None


def angle(p, a, b, c):
    u, v = p[a, :2] - p[b, :2], p[c, :2] - p[b, :2]
    return np.degrees(np.arccos(np.clip(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9), -1, 1)))


def camera_shift(a, b, n=6):
    """Median shift of points spread evenly over the frame, so a moving lifter cannot outvote the background."""
    h, w = a.shape; pts = []
    for y in range(n + 2):
        for x in range(n):
            x0, y0, x1, y1 = x * w // n, y * h // (n + 2), (x + 1) * w // n, (y + 1) * h // (n + 2)
            p = cv2.goodFeaturesToTrack(a[y0:y1, x0:x1], 2, 0.05, 5)
            if p is not None:
                pts += [(q[0][0] + x0, q[0][1] + y0) for q in p]
    if len(pts) < 8:
        return np.zeros(2)
    p0 = np.float32(pts).reshape(-1, 1, 2)
    p1, st, _ = cv2.calcOpticalFlowPyrLK(a, b, p0, None, winSize=(21, 21), maxLevel=3)
    d = (p1 - p0).reshape(-1, 2)[st.reshape(-1) == 1]
    return np.median(d, axis=0) if len(d) >= 8 else np.zeros(2)


def measure(clip):
    cap = cv2.VideoCapture(clip["proxy"])
    fps = cap.get(cv2.CAP_PROP_FPS) or 15
    step = max(1, round(fps / RATE))
    pose = pose_model()
    rows, prev, pbig, k = [], None, None, -1
    while True:
        if not cap.grab():
            break
        k += 1
        if k % step:
            continue
        ok, fr = cap.retrieve()
        if not ok:
            break
        t = k / fps
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        s = cv2.resize(g, (0, 0), fx=160 / max(g.shape), fy=160 / max(g.shape), interpolation=cv2.INTER_AREA)
        big = cv2.resize(g, (0, 0), fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        r = {"t": t, "luma": g.mean() / 255, "p5": np.percentile(g, 5) / 255, "p95": np.percentile(g, 95) / 255,
             "clipped": float((g > 250).mean()), "sharp": cv2.Laplacian(g, cv2.CV_64F).var(), "camx": 0, "camy": 0, "move": 0, "vy": 0,
             "vis": 0, "cx": 0.5, "cy": 0.5, "size": 0, **{j: np.nan for j in JOINTS}, "wrist_up": np.nan, "torso": np.nan}
        if prev is not None:
            cam = camera_shift(pbig, big) / big.shape[1] * s.shape[1]
            al = cv2.warpAffine(prev, np.float32([[1, 0, cam[0]], [0, 1, cam[1]]]), (s.shape[1], s.shape[0]), borderMode=cv2.BORDER_REPLICATE)
            res = cv2.calcOpticalFlowFarneback(al, s, None, 0.5, 2, 13, 2, 5, 1.1, 0)
            mag = np.hypot(res[..., 0], res[..., 1])
            hot = mag > max(0.4, np.percentile(mag, 90))
            r.update(camx=cam[0], camy=cam[1], move=float(mag.mean()), vy=float(res[..., 1][hot].mean()) if hot.any() else 0)
            if hot.sum() > 20:
                ys, xs = np.nonzero(hot)
                r.update(cx=xs.mean() / s.shape[1], cy=ys.mean() / s.shape[0])
        prev, pbig = s, big
        if pose:
            lm = pose(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB), int(t * 1000))
            if lm:
                p = np.array([[q.x * fr.shape[1], q.y * fr.shape[0], q.visibility] for q in lm[0]])
                r["vis"] = float(p[11:29, 2].mean())
                x, y = p[[11, 12, 23, 24], 0], p[[11, 12, 23, 24], 1]
                r.update(cx=float(np.clip(x.mean() / fr.shape[1], 0, 1)), cy=float(np.clip(y.mean() / fr.shape[0], 0, 1)),
                         size=float(np.ptp(p[11:29, 1]) / fr.shape[0]))
                for j, (a, b, c) in JOINTS.items():
                    if p[[a, b, c], 2].min() > 0.5:
                        r[j] = angle(p, a, b, c)
                sh, hp = p[[11, 12], :2].mean(0), p[[23, 24], :2].mean(0)
                r["wrist_up"] = float((sh[1] - p[[15, 16], 1].mean()) / (abs(hp[1] - sh[1]) + abs(hp[0] - sh[0]) + 1e-6))
                r["torso"] = float(np.degrees(np.arctan2(abs(hp[0] - sh[0]), abs(hp[1] - sh[1]))))
        rows.append(r)
    cap.release()
    return {k: np.array([r[k] for r in rows], float) for k in rows[0]} if rows else None


def measure_cached(job):
    c, npz = job
    if os.path.exists(npz) and os.path.getmtime(npz) > os.path.getmtime(c["proxy"]):
        return dict(np.load(npz))
    m = measure(c)
    if m is None:
        print(c["id"], "unreadable"); return None
    np.savez_compressed(npz, **m)
    print("measured", c["id"], flush=True)
    return m


def fill(x):
    ok = np.isfinite(x)
    return np.interp(np.arange(len(x)), np.nonzero(ok)[0], x[ok]) if ok.mean() > 0.5 else None


def turning_points(sig, floor):
    n = len(sig)
    if n < 12:
        return None
    sm = savgol_filter(sig, 5, 2)
    w = int(RATE * 8) | 1
    pad = np.pad(sm, w // 2, mode="edge")
    sm = sm - np.convolve(pad, np.ones(w) / w, "valid") if n > w else sm - sm.mean()
    rng = np.percentile(sm, 95) - np.percentile(sm, 5)
    if rng < floor:
        return None
    kw = dict(prominence=max(0.45 * rng, floor * 0.6), distance=int(RATE * 0.7))
    hi, lo = find_peaks(sm, **kw)[0], find_peaks(-sm, **kw)[0]
    if len(hi) + len(lo) < 3:
        return None
    gaps = np.diff(np.sort(lo if len(lo) >= len(hi) else hi))
    reg = 1 / (1 + (gaps.std() / gaps.mean() if len(gaps) > 1 else 0.6))
    return {"hi": hi, "lo": lo, "range": rng, "score": reg * min(rng / (floor * 3), 1.5) * min(max(len(hi), len(lo)) / 3, 1)}


def find_reps(m):
    best = None
    for j in JOINTS:
        s = fill(m[j])
        tp = turning_points(s, 25) if s is not None else None
        if tp and (best is None or tp["score"] > best["score"]):
            best = {**tp, "signal": j}
    tp = turning_points(np.cumsum(m["vy"] - np.median(m["vy"])), 4)
    if tp and (best is None or tp["score"] > 1.25 * best["score"]):
        best = {**tp, "signal": "motion"}
    return best


def guess_move(m, reps):
    if not reps or reps["signal"] == "motion":
        return "unknown"
    rng = {j: np.nanpercentile(m[j], 90) - np.nanpercentile(m[j], 10) if np.isfinite(m[j]).mean() > 0.4 else 0 for j in JOINTS}
    top = lambda n: max(rng[f"left_{n}"], rng[f"right_{n}"])
    knee, hip, elbow = top("knee"), top("hip"), top("elbow")
    up, torso = np.nanmedian(m["wrist_up"]), np.nanmedian(m["torso"])
    if knee > 40 and hip > 35:
        return "squat / leg press pattern"
    if hip > 35 and knee <= 40:
        return "hinge / deadlift pattern"
    if knee > 40:
        return "leg extension / curl pattern"
    if elbow > 35:
        return "lying press pattern" if torso > 50 else "overhead press / pulldown pattern" if up > 0.3 else "row / curl / pushdown pattern"
    return "raise / fly pattern"


def sound_hits(clip):
    if not clip["audio"]:
        return []
    import librosa
    from audio_chain import decode
    y = decode(clip["proxy"], sr=22050, ch=1)
    y = np.asarray(y, np.float32).reshape(-1)
    if len(y) < 4096:
        return []
    env = librosa.onset.onset_strength(y=y, sr=22050, hop_length=512)
    pk, pr = find_peaks(env, height=env.mean() + 3 * env.std(), distance=20)
    order = np.argsort(-pr["peak_heights"])[:25]
    return sorted({round(float(pk[i] * 512 / 22050), 2) for i in order})


def analyze(project, per_clip=6):
    media = load(report(project, "media.json"))
    import scenes as SC
    cache = path("working", "scenes", project, mk=True)
    with ProcessPoolExecutor(2) as ex:
        got = list(ex.map(measure_cached, [(c, os.path.join(cache, c["id"] + ".npz")) for c in media["clips"]]))
    data = [(c, m) for c, m in zip(media["clips"], got) if m]
    sharp_ref = np.percentile(np.concatenate([m["sharp"] for _, m in data]), 85)
    move_ref = np.percentile(np.concatenate([m["move"] for _, m in data]), 85) + 1e-6
    out = []
    for c, m in data:
        t = m["t"]
        win = max(3, int(RATE * 1.0))
        avg = lambda x: np.convolve(np.pad(x, win // 2, mode="edge"), np.ones(win) / win, "valid")[:len(x)]
        jit = np.hypot(np.diff(m["camx"], prepend=0), np.diff(m["camy"], prepend=0))
        q = {"sharp": np.clip(avg(m["sharp"]) / sharp_ref, 0, 1), "move": np.clip(avg(m["move"]) / move_ref, 0, 1),
             "steady": 1 - np.clip(avg(jit) / 1.5, 0, 1), "vis": avg(m["vis"]),
             "light": np.clip((avg(m["p95"]) - 0.08) / 0.3, 0, 1) * np.clip((avg(m["luma"]) - 0.04) / 0.12, 0, 1) * (1 - np.clip(avg(m["clipped"]) * 6, 0, 0.8))}
        has_pose = m["vis"].mean() > 0.2
        score = 0.24 * q["sharp"] + 0.24 * q["move"] + 0.2 * q["steady"] + 0.2 * q["light"] + 0.12 * (q["vis"] if has_pose else 0.5)
        bad = (q["sharp"] < 0.12) | (q["light"] < 0.15) | (q["steady"] < 0.2)
        reps = find_reps(m)
        pts = sorted([(int(i), "top") for i in reps["hi"]] + [(int(i), "bottom") for i in reps["lo"]]) if reps else []
        cand = [(i, k, score[i] + 0.12) for i, k in pts] + [(i, "moment", score[i]) for i in range(0, len(t), int(RATE * 1.5))]
        picked = []
        for i, k, s in sorted(cand, key=lambda z: -z[2]):
            if len(picked) >= per_clip:
                break
            if bad[i] or t[i] < 0.6 or t[i] > c["duration"] - 0.8 or any(abs(t[i] - p["t"]) < 1.6 for p in picked):
                continue
            picked.append({"t": round(float(t[i]), 2), "kind": k, "score": round(float(s), 3), "cx": round(float(avg(m["cx"])[i]), 3),
                           "cy": round(float(avg(m["cy"])[i]), 3), **{n: round(float(v[i]), 2) for n, v in q.items()}})
        spans, start = [], None
        for i, b in enumerate(list(bad) + [False]):
            if b and start is None:
                start = i
            if not b and start is not None:
                if t[i - 1] - t[start] > 0.4:
                    why = [n for n, lim in (("sharp", .12), ("light", .15), ("steady", .2)) if q[n][start:i].mean() < lim * 1.6]
                    spans.append({"from": round(float(t[start]), 2), "to": round(float(t[i - 1]), 2), "why": why})
                start = None
        lead = reps["lo"] if reps and len(reps["lo"]) >= len(reps["hi"]) else reps["hi"] if reps else []
        try:
            sc = SC.detect(c["proxy"])
            cuts = [s["start"] for s in sc["scenes"]][1:]
        except Exception as e:
            cuts = f"failed: {e}"
        out.append({"id": c["id"], "file": os.path.basename(c["src"]), "duration": round(c["duration"], 2), "score": round(float(np.percentile(score, 80)), 3),
                    "movement_guess": guess_move(m, reps), "rep_signal": reps["signal"] if reps else None, "rep_count_estimate": len(lead),
                    "rep_times": [round(float(t[i]), 2) for i in lead], "luma": round(float(m["luma"].mean()), 3), "clipped_pct": round(float(m["clipped"].mean() * 100), 2),
                    "source_cuts": cuts, "sound_hits": sound_hits(c), "unusable": spans, "candidates": sorted(picked, key=lambda p: -p["score"])})
        print(f"{c['id']} score {out[-1]['score']} reps~{len(lead)} via {out[-1]['rep_signal']} candidates {len(picked)} unusable {len(spans)}")
    save(report(project, "analysis.json"), {"project": project, "clips": out})
    sheet(project, media, out)


def sheet(project, media, out):
    from PIL import Image, ImageDraw
    prox = {c["id"]: c["proxy"] for c in media["clips"]}
    tiles = []
    for c in out:
        cap = cv2.VideoCapture(prox[c["id"]])
        for p in sorted(c["candidates"], key=lambda p: p["t"]):
            cap.set(cv2.CAP_PROP_POS_MSEC, p["t"] * 1000)
            ok, f = cap.read()
            if ok:
                im = Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)); im.thumbnail((200, 320))
                cv = Image.new("RGB", (200, 340)); cv.paste(im, ((200 - im.width) // 2, 20))
                ImageDraw.Draw(cv).text((4, 4), f"{c['id']} {p['t']}s {p['kind']} {p['score']}", fill="white")
                tiles.append(cv)
    for n in range(0, len(tiles), 24):
        part = tiles[n:n + 24]
        S = Image.new("RGB", (8 * 204, ((len(part) + 7) // 8) * 344))
        for i, im in enumerate(part):
            S.paste(im, ((i % 8) * 204, (i // 8) * 344))
        S.save(path("working", "thumbnails", project, mk=True) + f"/candidates_{n // 24 + 1}.jpg", quality=85)
