"""Fast checks before a render: timed strips, graded planning stills, and a close look at every flash."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image, ImageDraw
from common import *


def tile(items, cols, out):
    w, h = max(i.width for _, i in items), max(i.height for _, i in items)
    s = Image.new("RGB", (cols * (w + 2), -(-len(items) // cols) * (h + 2)))
    for k, (t, im) in enumerate(items):
        ImageDraw.Draw(im).text((3, 2), t, fill="yellow"); s.paste(im, (k % cols * (w + 2), k // cols * (h + 2)))
    s.save(out); print(out)


def strip(project, specs, cols=16, width=110):
    """specs: CLIP:START:SECONDS:FPS"""
    def one(a):
        c, t, d, f = a.split(":"); src = path("working", "proxies", project) + f"/{c}.mp4"
        r = cv2.VideoCapture(src); W, H = int(r.get(3)), int(r.get(4)); w = width if H > W else int(width * 1.6); h = int(w * H / W) // 2 * 2
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", t, "-t", d, "-i", src, "-vf", f"fps={f},scale={w}:{h},format=rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
        return [(f"{c} {float(t) + i / float(f):.2f}", Image.frombytes("RGB", (w, h), b[i * w * h * 3:(i + 1) * w * h * 3])) for i in range(len(b) // (w * h * 3))]
    with ThreadPoolExecutor(3) as e:
        x = [i for r in e.map(one, specs) for i in r]
    if not x:
        sys.exit("nothing decoded: check the clip ids and times")
    tile(x, cols, path("working", "thumbnails", project, mk=True) + "/strip.png")


def preview(project):
    """Start, hit and end of every shot with its real crop and look. Takes seconds, catches most mistakes."""
    import grade as G, edit as E
    from color import grab
    edl = E.relock(load(report(project, "edl.json"))); save(report(project, "edl.json"), edl)
    W, H = edl.get("size", (1080, 1920)); r = W / H; tw, th = (180, 320) if H > W else (320, 180); groups = {}
    for s in edl["shots"]:
        cfg = {**edl["grade"], **s.get("grade", {})}
        for t in (s["in"] + .03, s.get("hit", (s["in"] + s["out"]) / 2), s["out"] - .05):
            im = grab(path("working", "proxies", project) + f"/{s['clip']}.mp4", t, 960); h, w = im.shape[:2]
            cw, ch = (h * r, h) if w / h > r else (w, w / r); k = s.get("tight", 1); cw, ch = int(cw * k), int(ch * k)
            x = int(min(max(s.get("cx", .5) * w - cw / 2, 0), w - cw)); y = int(min(max(s.get("cy", .5) * h - ch / 2, 0), h - ch))
            f = cv2.resize(im[y:y + ch, x:x + cw], (tw, th)).astype(np.float32); f = f / 255 if f.max() > 1.5 else f
            groups.setdefault((cfg["look"], cfg["intensity"]), []).append((len(groups), s["id"], t, np.clip(f * 2 ** cfg.get("exposure", 0), 0, 1)))
    out = []
    for (look, i), x in groups.items():
        lk = G.look_filter(look, i, path("working"))
        g = G.regrade(np.stack([a[3] for a in x]), lk) if lk else np.stack([a[3] for a in x])
        out += [(a[1], a[2], b) for a, b in zip(x, g)]
    out.sort(key=lambda a: (a[0], a[1]))
    tile([(f"{a} {t:.2f}", Image.fromarray((np.clip(o, 0, 1) * 255).astype(np.uint8))) for a, t, o in out], 9 if H > W else 6, path("working", "thumbnails", project, mk=True) + "/preview.png")
    beat = 60 / edl["music"]["bpm"]
    for s in edl["shots"]:
        print(s["id"], s["clip"], f"{s['start']:.2f}-{s['end']:.2f}s", f"hit on beat {(s['start'] + (s.get('hit', s['in']) - s['in']) / s.get('speed', 1)) / beat:.2f}", s["why"])
    print("drop", edl.get("drop"), "length", edl["duration"])


def flashes(project, v=None):
    """Frames around every flash in the newest render."""
    from build import next_version
    v = v or next_version(project) - 1; f = path("output", "review") + f"/{project}_v{v:02d}.mp4"
    if not os.path.exists(f):
        sys.exit(f"no render found: {f}")
    import edit
    edl = edit.relock(load(report(project, "edl.json"))); fps, at = edl["fps"], []
    for i, s in enumerate(edl["shots"]):
        c = round(s["start"] * fps)
        if i and s.get("enter"):
            at.append((s["id"], c - 5, c + (2 if s["enter"] == "pop" else 7)))
        for t in s.get("pulse") or []:
            k = c + round((t - s["in"]) * fps); at.append((s["id"], k - 1, k + 4))
    if not at:
        sys.exit("this edit has no mask flashes")
    W, H = edl.get("size", (1080, 1920)); w, h = (110, 196) if H > W else (196, 110)
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"scale={w}:{h},format=rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout; n = w * h * 3
    tile([(f"{a} {k / fps:.2f}", Image.frombytes("RGB", (w, h), b[k * n:(k + 1) * n])) for a, p, q in at for k in range(max(p, 0), q) if (k + 1) * n <= len(b)], 16, report(project, f"qc_v{v:02d}") + "/flashes.png")
