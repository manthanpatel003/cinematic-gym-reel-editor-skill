"""Generate gym-like footage and music with known reps, beats and drop, then run the whole pipeline and compare."""
import hashlib, shutil, subprocess
import cv2, numpy as np
from common import *

P = "selftest"
CLIPS = [("a_squat_cool.mp4", dict(period=2.0, cast=(1.12, 1.0, .9), gain=.95)), ("b_press_warm.mp4", dict(period=1.6, cast=(.84, .98, 1.1), gain=1.05, ox=60)),
         ("c_row_dark.mp4", dict(period=2.4, gain=.55, noise=5)), ("d_wide.mp4", dict(period=1.8, land=True)), ("e_shaky.mp4", dict(period=2.0, shake=26)), ("f_unusable_black.mp4", dict(period=2.0, gain=.03))]


def footage(out, period, cast=(1, 1, 1), gain=1.0, noise=2, shake=0, land=False, ox=0, secs=10, fps=30):
    w, h = (1920, 1080) if land else (1080, 1920)
    rng = np.random.default_rng(3)
    bg = np.full((h + 120, w + 120, 3), 62, np.uint8)
    for i in range(0, w + 120, 90):
        cv2.line(bg, (i, 0), (i, h + 120), (74, 72, 70), 3)
    for _ in range(260):
        x, y0, r = int(rng.integers(0, w)), int(rng.integers(0, h)), int(rng.integers(8, 40)); v = int(rng.integers(40, 105))
        cv2.rectangle(bg, (x, y0), (x + r, y0 + r), (v, v, v), -1)
    cv2.rectangle(bg, (0, int(h * .8)), (w + 120, h + 120), (44, 46, 50), -1)
    cv2.rectangle(bg, (int(w * .1), 130), (int(w * .9), 190), (225, 225, 225), -1)
    for i, c in enumerate(((60, 60, 190), (60, 150, 60), (180, 90, 50), (128, 128, 128))):
        cv2.rectangle(bg, (90 + i * 110, int(h * .84)), (180 + i * 110, int(h * .84) + 90), c, -1)
    wav = out + ".wav"
    from audio_chain import write_wav
    from sound import plate_clank
    sr = 48000; y = rng.normal(size=(int(secs * sr),)) * 0.004
    bottoms = [t for t in np.arange(period / 2, secs, period)]
    for t in bottoms:
        k = int(t * sr); c = plate_clank(rng) * 0.18; n = min(len(c), len(y) - k); y[k:k + n] += c[:n]
    write_wav(wav, np.stack([y, y], 1), sr)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-i", wav, "-vf", "scale=out_color_matrix=bt709:out_range=tv,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
                          "-c:v", "h264_videotoolbox", "-b:v", "16M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    skin, cx = (112, 142, 196), w // 2 + ox
    for i in range(int(secs * fps)):
        t = i / fps
        sx, sy = (rng.integers(-shake, shake + 1, 2) if shake else (0, 0))
        f = bg[60 + sy:60 + sy + h, 60 + sx:60 + sx + w].copy()
        d = (1 - np.cos(2 * np.pi * t / period)) / 2
        y0 = int(h * (.36 + .2 * d)); u = int(h * .055)
        for sgn in (-1, 1):
            cv2.line(f, (cx + sgn * u, y0 + 5 * u), (cx + sgn * int(u * (1.4 + 1.6 * d)), int(h * .68)), (70, 60, 55), u)
            cv2.line(f, (cx + sgn * int(u * (1.4 + 1.6 * d)), int(h * .68)), (cx + sgn * int(1.4 * u), int(h * .8)), skin, int(u * .8))
            cv2.line(f, (cx + sgn * int(1.5 * u), y0 + u), (cx + sgn * 3 * u, y0 + int(.2 * u)), skin, int(u * .7))
        cv2.ellipse(f, (cx, y0 + 3 * u), (int(1.7 * u), int(2.6 * u)), 0, 0, 360, (58, 48, 128), -1)
        cv2.circle(f, (cx, y0 - int(.6 * u)), int(.9 * u), skin, -1)
        cv2.line(f, (cx - 7 * u, y0), (cx + 7 * u, y0), (190, 190, 190), 12)
        for sgn in (-1, 1):
            cv2.rectangle(f, (cx + sgn * 6 * u - 24, y0 - 2 * u), (cx + sgn * 6 * u + 24, y0 + 2 * u), (28, 28, 30), -1)
        n = rng.normal(0, noise, (h // 2, w // 2, 1)).astype(np.float32)
        f = f.astype(np.float32) * np.array(cast, np.float32) * gain + cv2.resize(n, (w, h))[..., None]
        p.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("could not generate footage")
    os.remove(wav)
    return bottoms


def song(out, bpm=128, bars=16, drop_bar=6, sr=48000):
    from audio_chain import write_wav
    rng = np.random.default_rng(5); beat = 60 / bpm; n = int(bars * 4 * beat * sr); y = np.zeros(n + sr)
    t = np.arange(int(.3 * sr)) / sr
    kick = np.sin(2 * np.pi * (48 * t + 5 * (1 - np.exp(-t * 35)))) * np.exp(-t / .09)
    for b in range(bars * 4):
        k = int(b * beat * sr); hot = b >= drop_bar * 4
        y[k:k + len(kick)] += kick * (1.0 if hot else .35)
        hat = rng.normal(size=2400) * np.exp(-np.arange(2400) / 350); k2 = k + int(beat / 2 * sr); y[k2:k2 + 2400] += hat * .12
        if hot:
            m = int(beat * sr); u = np.arange(m) / sr; y[k:k + m] += .45 * np.tanh(3 * np.sin(2 * np.pi * (55 if b % 8 < 4 else 49) * u)) * np.exp(-u / .3)
    y = y[:n] / np.abs(y).max() * .8
    write_wav(out, np.stack([y, y], 1), sr)
    return bpm, drop_bar * 4 * beat


def main():
    from ingest import ingest
    from analyze import analyze
    from grade import test_sheet
    from edit import draft
    from build import build
    from checks import qc
    from sound import analyze_music
    d = path("input", P, mk=True); truth, bad = {}, []
    def check(n, ok, v):
        print(f"[{'ok' if ok else 'FAIL'}] {n}: {v}"); ok or bad.append(n)
    for sub in ("proxies", "thumbnails", "scenes"):
        shutil.rmtree(path("working", sub, P), ignore_errors=True)
    shutil.rmtree(path("reports", P), ignore_errors=True)
    for n, k in CLIPS:
        f = f"{d}/{n}"
        truth[n] = [t for t in np.arange(k["period"] / 2, 10, k["period"])] if os.path.exists(f) else footage(f, **k)
    m = path("assets", "music", mk=True) + "/selftest_track.wav"
    bpm, drop = song(m)
    before = {n: hashlib.md5(open(f"{d}/{n}", "rb").read()).hexdigest() for n, _ in CLIPS}
    a = analyze_music(m)
    check("tempo", abs(a["bpm"] - bpm) < 1, f"{a['bpm']} vs {bpm}")
    check("drop position", a["drops"] and min(abs(x["t"] - drop) for x in a["drops"]) < .1, f"{a['drops'][:1]} vs {drop:.3f}")
    grid_err = max(abs(b * bpm / 60 - round(b * bpm / 60)) * 60 / bpm for b in a["beats"][2:-2])
    check("beat grid error", grid_err < .04, f"{grid_err * 1000:.0f} ms")
    ingest(P, []); analyze(P)
    an = {c["file"]: c for c in load(report(P, "analysis.json"))["clips"]}
    for n in ("a_squat_cool.mp4", "b_press_warm.mp4", "c_row_dark.mp4", "d_wide.mp4"):
        c = an[n]; per = dict(CLIPS)[n]["period"]; want = 10 / per
        check(f"reps {n}", abs(c["rep_count_estimate"] - want) <= 1.5, f"{c['rep_count_estimate']} vs {want:.1f} via {c['rep_signal']}")
        pts = [p["t"] for p in c["candidates"] if p["kind"] != "moment"]
        err = [min(abs(t - x) for x in np.arange(0, 10.1, per / 2)) for t in pts]
        check(f"rep timing {n}", bool(err) and np.median(err) < .2, f"median error {np.median(err) if err else None}")
    check("black clip rejected", not an["f_unusable_black.mp4"]["candidates"], len(an["f_unusable_black.mp4"]["candidates"]))
    check("shaky clip ranked down", an["e_shaky.mp4"]["score"] < an["a_squat_cool.mp4"]["score"], f"{an['e_shaky.mp4']['score']} < {an['a_squat_cool.mp4']['score']}")
    test_sheet(P)
    draft(P, "aggressive-gym", 14, m)
    edl = load(report(P, "edl.json"))
    check("hero shot on the drop", edl["drop"] and any(s["role"] == "drop" and abs(s["start"] - edl["drop"]) < .05 for s in edl["shots"]), edl["drop"])
    build(P); r = qc(P)
    check("QC hard checks", not r["fails"], r["fails"] or "none failed")
    after = {n: hashlib.md5(open(f"{d}/{n}", "rb").read()).hexdigest() for n, _ in CLIPS}
    check("originals untouched", before == after, "checksums equal")
    sk = [s["skin_sat"] for s in r["shots"] if "skin_sat" in s]
    check("skin stays natural in every light", bool(sk) and max(sk) <= .6, f"max saturation {max(sk, default=0)}")
    check("cuts exact", not any("cuts on planned" in w for w in r["warns"]), [w for w in r["warns"] if "cuts" in w] or "all on frame")
    print("\nSELFTEST", "FAILED: " + ", ".join(bad) if bad else "PASSED")
    return 1 if bad else 0
