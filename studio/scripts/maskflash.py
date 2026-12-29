"""Mask flash: the next shot's subject pops up as a white silhouette, or swells into a full glow, before the cut."""
import os, glob, subprocess, shutil
import numpy as np, cv2

BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bin", "personmask")


def tool():
    if not os.path.exists(BIN):
        os.makedirs(os.path.dirname(BIN), exist_ok=True)
        subprocess.run(["swiftc", "-O", os.path.join(os.path.dirname(os.path.abspath(__file__)), "personmask.swift"), "-o", BIN], check=True)
    return BIN


def masks(jobs, work, W, H):
    """jobs: {key: (base clip, seconds)} -> soft person mask per key, small background people dropped."""
    d = f"{work}/masks"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    ps = [subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(t, 0):.4f}", "-i", b, "-frames:v", "1", f"{d}/{k}.png"]) for k, (b, t) in jobs.items()]
    [p.wait() for p in ps]
    subprocess.run([tool(), d, *[f"{d}/{k}.png" for k in jobs]], check=True, capture_output=True)
    out = {}
    for k in jobs:
        m = [cv2.resize(cv2.imread(f, 0), (W, H)).astype(np.float32) / 255 for f in sorted(glob.glob(f"{d}/{k}_*.png"))]
        if not m:
            print("no person found for", k); continue
        big = max(x.sum() for x in m)
        x = np.max([x for x in m if x.sum() > 0.3 * big], 0)
        out[k] = cv2.GaussianBlur(np.clip((x - 0.25) / 0.45, 0, 1), (0, 0), 3.5)
    return out


def glow(m, s):
    q = cv2.resize(m, None, fx=0.125, fy=0.125, interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(q, (0, 0), s / 8), (m.shape[1], m.shape[0]))


def white(f, a):
    return f * (1 - a[..., None]) + 250.0 * a[..., None]


def apply(src, out, plan, m, W, H, fps):
    """plan: {frame: (key, kind, step)}"""
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", "format=bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "11", "-c:a", "copy", out], stdin=subprocess.PIPE)
    i, n = 0, W * H * 3
    while len(b := r.stdout.read(n)) == n:
        for key, kind, st in plan.get(i, []):
            f = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32); k = m.get(key)
            if k is None:
                continue
            if kind == "pop":
                f = white(f, np.maximum(k, glow(k, 26) * 0.35))
            elif st < 0:
                g = {-4: (26, .35, 0), -3: (60, .7, .04), -2: (120, 1.1, .10), -1: (200, 1.4, .38)}[st]
                f = white(f, np.clip(np.maximum(k, glow(k, g[0]) * g[1]) + g[2], 0, 1))
            else:
                a, blur = [(.58, 22), (.48, 14), (.38, 7), (.28, 0), (.19, 0), (.11, 0), (.05, 0)][st]
                if blur:
                    f = cv2.GaussianBlur(f, (0, 0), blur)
                f = 255 - (255 - f) * (1 - a)
            b = np.clip(f, 0, 255).astype(np.uint8).tobytes()
        w.stdin.write(b); i += 1
    w.stdin.close(); w.wait(); r.wait()


def run(edl, bases, src, work, W, H):
    fps, jobs, plan = edl["fps"], {}, {}
    for s, b in zip(edl["shots"], bases):
        c = round(s["start"] * fps)
        if s.get("enter") and c:
            jobs[s["id"]] = (b, s["in"] - s["_a"])
            for st in (range(-3, 0) if s["enter"] == "pop" else range(-4, 7)):
                plan.setdefault(c + st, []).append((s["id"], s["enter"], st))
        for j, t in enumerate(s.get("pulse") or []):
            k = f"{s['id']}p{j}"; jobs[k] = (b, t - s["_a"])
            for st in range(3):
                plan.setdefault(c + round((t - s["in"]) * fps) + st, []).append((k, "pop", st))
    out = f"{work}/masked.mp4"
    apply(src, out, plan, masks(jobs, work, W, H), W, H, fps)
    return out
