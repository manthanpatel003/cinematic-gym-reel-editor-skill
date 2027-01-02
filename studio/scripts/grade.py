"""gym-cinematic look, per-shot correction and grade test sheets."""
import cv2, numpy as np
from common import *
import color as C, luts as L


def fast_samples(video, samples=12, pre="", width=480):
    """Same evenly spaced frames as the engine, from one FFmpeg pass instead of one process per frame."""
    from vs_common import probe
    info = probe(video)
    crop = pre.startswith("crop=")
    width = width if crop else min(width, 240)
    if info["duration"] > 20 or info["duration"] < 0.2:
        return SLOW_SAMPLES(video, samples, pre, width)
    n = max(1, int(info["duration"] * info["fps"]))
    idx = sorted({min(n - 1, int(n * (i + 0.5) / samples)) for i in range(samples)})
    sel = "select='" + "+".join(f"eq(n,{i})" for i in idx) + "'"
    vf = ",".join(x for x in [sel, pre, f"scale={width}:-2", "format=rgb24"] if x)
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-an", "-vf", vf, "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True)
    h = width if crop else int(round(width * info["height"] / info["width"] / 2)) * 2
    k = len(p.stdout) // (width * h * 3)
    if p.returncode or not k or len(p.stdout) % (width * h * 3):
        return SLOW_SAMPLES(video, samples, pre, width)
    return np.frombuffer(p.stdout, np.uint8).reshape(k, h, width, 3).astype(np.float32) / 255.0


SLOW_SAMPLES, C.sample_frames = C.sample_frames, fast_samples


def regrade(frames, chain):
    """Run a filter chain on small frames in memory."""
    n, h, w, _ = frames.shape
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "30", "-i", "-", "-vf", chain + ",format=rgb24",
                        "-f", "rawvideo", "-"], input=(frames * 255).astype(np.uint8).tobytes(), capture_output=True)
    if r.returncode or len(r.stdout) != n * h * w * 3:
        raise RuntimeError("grade preview failed: " + r.stderr.decode(errors="ignore")[-400:])
    return np.frombuffer(r.stdout, np.uint8).reshape(frames.shape).astype(np.float32) / 255


def warm_mask(frames):
    """Skin-coloured pixels at any brightness, found by hue in the ungraded frames."""
    hsv = np.stack([cv2.cvtColor(f, cv2.COLOR_RGB2HSV) for f in frames])
    m = (hsv[..., 0] > 6) & (hsv[..., 0] < 50) & (hsv[..., 1] > 0.18) & (hsv[..., 1] < 0.8) & (hsv[..., 2] > 0.12)
    return m if m.mean() > 0.004 else None


def sat_at(frames, mask):
    px = frames[mask]
    mx = px.max(1)
    return float(np.median((mx - px.min(1)) / (mx + 1e-6)))


def gym_cinematic(c):
    x = L.scurve(c, -0.24, 0.38)
    x = L.shoulder(x, 0.78, 0.45)
    x = L.tone(x, shadows=(-0.010, 0.002, 0.018), highs=(0.008, 0.002, -0.008))
    x = L.sat(x, 0.93)
    return L.levels(x, 0.012, 0.985)


def build_lut(intensity=1.0):
    p = path("assets", "lut", mk=True) + ("/gym-cinematic.cube" if intensity >= 0.999 else f"/.gym-cinematic_{int(round(intensity * 100))}.cube")
    if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(os.path.abspath(__file__)):
        c = L.lattice()
        out = np.clip(gym_cinematic(c.copy()), 0, 1)
        w = L.skin_mask(c) * 0.45
        out = out * (1 - w) + c * w
        L.write_cube(p, c + (out - c) * min(intensity, 1.0), "gym-cinematic")
    return p


def gym_moody(c):
    """Low-key gym look: deep mids, muted cool colours, rich plates, warm skin held brighter."""
    x = np.clip(c.reshape(-1, 3).astype(np.float32), 0, 1)
    hsv = cv2.cvtColor(x.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV).reshape(-1, 3)
    y = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    skin = np.asarray(L.skin_mask(c)).reshape(-1)
    y2 = np.power(y, 1.5 - 0.27 * skin) * 0.97
    y2 = np.where(y2 > 0.72, 0.72 + (1 - np.exp(-(y2 - 0.72) / 0.22)) * 0.22, y2)
    keep = np.interp(hsv[:, 0], [0, 20, 45, 62, 90, 150, 190, 215, 245, 300, 340, 360], [0.78, 0.84, 0.84, 0.78, 0.5, 0.5, 0.5, 0.58, 0.32, 0.3, 0.65, 0.78]).astype(np.float32)
    k = (y2 / np.maximum(y, 1e-4))[:, None]
    out = y2[:, None] + (x - y[:, None]) * k * keep[:, None]
    low = np.clip(1 - y2 / 0.3, 0, 1)[:, None]
    out = out + low * np.array([-0.003, 0.004, 0.006]) + 0.006
    return np.clip(out, 0, 1).reshape(c.shape)


def moody_lut(intensity):
    p = path("assets", "lut", mk=True) + ("/gym-moody.cube" if intensity >= 0.999 else f"/.gym-moody_{int(round(intensity * 100))}.cube")
    if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(os.path.abspath(__file__)):
        c = L.lattice()
        L.write_cube(p, c + (gym_moody(c.copy()) - c) * min(intensity, 1.0), "gym-moody")
    return p


def noise_level(frames):
    v = []
    for f in frames:
        g = f.astype(np.float32).mean(2) * 255
        d = np.abs(g - cv2.medianBlur(g.astype(np.uint8), 3))
        flat = cv2.blur(np.abs(cv2.Laplacian(cv2.blur(g, (7, 7)), cv2.CV_32F)), (9, 9)) < 1.0
        if flat.sum() > 500:
            v.append(d[flat].mean())
    return float(np.median(v)) if v else 0.0


def look_filter(look, intensity, work, w=1080, h=1920):
    if look in (None, "none") or intensity <= 0:
        return ""
    if look == "gym-cinematic":
        return C.lut_filter(build_lut(intensity))
    if look == "gym-moody":
        return C.lut_filter(moody_lut(intensity))
    import looks
    if look in looks.names():
        return C.lut_filter(looks.cube(look, intensity))
    if look.endswith(".cube"):
        return C.lut_filter(os.path.abspath(os.path.expanduser(look)))
    return C.look_chain(look, intensity, w, h, work)


MEASURED = {}


def measured(base, work, side=400):
    """Correction stats, noise and original skin saturation of a shot, measured once."""
    k = (base, os.path.getmtime(base))
    if k not in MEASURED:
        MEASURED[k] = (C.analyze(base, 8, work), noise_level(C.sample_frames(base, 3, f"crop={side}:{side}", side)), C.sample_frames(base, 3))
    return MEASURED[k]


def shot_chain(base, cfg, work, hero=None):
    """Correct, optionally match to the hero still, then apply the look."""
    stats, noise, raw = measured(base, work)
    cc = {"auto": cfg.get("auto", True), "wb_strength": cfg.get("wb_strength", 0.8)}
    for k in ("exposure", "contrast", "saturation", "wb"):
        if cfg.get(k) not in (None, 0):
            cc[k] = cfg[k]
    if hero and cfg.get("match_strength", 0) > 0:
        cc.update(match=hero, match_strength=cfg["match_strength"])
    dn = cfg.get("denoise", "auto")
    if dn == "auto":
        dn = "light" if noise > 2.2 else "off"
    fix, guard = C.correction_chain(stats, cc, work), 1.0
    lk = look_filter(cfg.get("look", "gym-moody"), cfg.get("intensity", 0.8), work)
    mask = warm_mask(raw) if cfg.get("protect_skin", True) else None
    if mask is not None:
        limit = min(max(sat_at(raw, mask) * 1.08, 0.3), 0.52)
        for _ in range(3):
            now = sat_at(regrade(raw, ",".join(x for x in (fix, f"eq=saturation={guard:.3f}", lk) if x)), mask)
            if now <= limit * 1.03:
                break
            guard = max(0.45, guard * limit / now)
        if guard < 1:
            fix = ",".join(x for x in (fix, f"eq=saturation={guard:.3f}") if x)
    parts = [{"light": "hqdn3d=1.5:1.2:3:3", "strong": "hqdn3d=3:2.5:5:5"}.get(dn, ""), fix, lk]
    return ",".join(p for p in parts if p), {"skin_guard": round(guard, 2), "noise": round(noise, 2), "denoise": dn, "wb_confidence": stats.get("wb_confidence"), "likely_log": stats.get("likely_log")}


def test_sheet(project, times=None, intensities=(0.5, 0.8, 1.0)):
    """Rows of frames under different lighting; columns: original, corrected, look strengths."""
    from PIL import Image, ImageDraw
    media = load(report(project, "media.json"))["clips"]
    an = {c["id"]: c for c in load(report(project, "analysis.json"))["clips"]}
    work = path("working", "scenes", project, mk=True)
    picks = sorted((c for c in media if an.get(c["id"], {}).get("candidates")), key=lambda c: an[c["id"]]["luma"])
    picks = [picks[i] for i in sorted({round(k * (len(picks) - 1) / 5) for k in range(6)})] if picks else []
    rows = []
    for c in picks:
        t = an[c["id"]]["candidates"][0]["t"]
        still = f"{work}/gt_{c['id']}.mov"
        ff(["-ss", max(0, t - 1), "-t", 2, "-i", c["proxy"], "-an", "-c:v", "libx264", "-crf", "12", still])
        chain = lambda look, i: shot_chain(still, {"look": look, "intensity": i, "match_strength": 0}, work)[0]
        cols = [("original", ""), ("corrected", chain("none", 0))] + [(f"moody {i}", chain("gym-moody", i)) for i in intensities]
        row = []
        for name, chain in cols:
            im = Image.fromarray((C.grab(still, 1.0, 300, chain) * 255).astype(np.uint8)); im.thumbnail((300, 420))
            cv = Image.new("RGB", (300, 440)); cv.paste(im, (0, 20)); ImageDraw.Draw(cv).text((4, 4), f"{c['id']} {t}s {name}", fill="white"); row.append(cv)
        rows.append(row)
    if not rows:
        sys.exit("no usable frames to grade")
    S = Image.new("RGB", (304 * len(rows[0]), 444 * len(rows)))
    for y, row in enumerate(rows):
        for x, im in enumerate(row):
            S.paste(im, (x * 304, y * 444))
    out = path("working", "thumbnails", project, mk=True) + "/grade_test.jpg"
    S.save(out, quality=88)
    print(out)
