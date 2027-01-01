"""Soft text: natural letter shapes, wall dimmed behind the words, letters lit like the scene, slow fade in and out."""
import subprocess
import cv2, numpy as np
from PIL import Image, ImageDraw
import depthtext as D, fonts

WARM = (255, 240, 216)
IN, OUT = 14, 9


def plate(t, W, H):
    f = fonts.font(t.get("font", D.FONT), 600, t.get("index", 0))
    sp = int(600 * t.get("track", .02)); x = 0; pos = []
    for ch in t["word"]:
        pos.append(x); x += f.getlength(ch) + sp
    _, y0, _, y1 = f.getbbox("H")
    tail = max(0, f.getbbox(t["word"])[3] - y1)
    im = Image.new("L", (int(x - sp), y1 - y0 + 30 + tail), 0); d = ImageDraw.Draw(im)
    for ch, p in zip(t["word"], pos):
        d.text((p, 15 - y0), ch, 255, font=f)
    h = t["h"] * H; cap = y1 - y0 + 30; k = min(h / cap, t.get("maxw", .93) * W / im.width)
    w, h = int(im.width * k), int(im.height * k)
    g = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    a = np.zeros((H, W), np.float32); x, y = int(t.get("x", .5) * W - w / 2), int(t["y"] * H - cap * k / 2)
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    a[Y0:Y1, X0:X1] = g[Y0 - y:Y1 - y, X0 - x:X1 - x]
    ramp = np.clip(1.04 - .26 * (np.arange(H) - y) / max(cap * k, 1), .78, 1.04).astype(np.float32)[:, None]
    return a, ramp, (int(t.get("x", .5) * W), int(t["y"] * H))


def ease(x):
    x = min(max(x, 0), 1); return x * x * (3 - 2 * x)


def low(a, q, s):
    h, w = a.shape[:2]
    return cv2.resize(cv2.GaussianBlur(cv2.resize(a, (w // q, h // q), interpolation=cv2.INTER_AREA), (0, 0), s), (w, h))


def frame(f, items, m, W, H, dim):
    """items: (t, plate, ramp, centre, step, length). dim: how dark the wall goes, 1 = untouched."""
    env = [ease((k + 1) / IN) * ease((n - k) / OUT) for *_, k, n in items]
    m = np.clip((cv2.resize(m, (W, H)) - .3) / .45, 0, 1) if m is not None else np.zeros((H, W), np.float32)
    e = max(env)
    g = cv2.cvtColor(f.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    tex = np.clip((g + 12) / (low(g, 8, 7) + 12), .55, 1.35)
    f = f * (1 - (1 - dim) * e * (1 - m))[..., None]
    for (t, p, ramp, c, k, n), v in sorted(zip(items, env), key=lambda x: x[0][0]["layer"] == "front"):
        s = 1.05 - .05 * ease((k + 1) / IN) + .025 * k / max(n, 1)
        a = cv2.warpAffine(p, cv2.getRotationMatrix2D(c, 0, s), (W, H))
        if k < IN * .7:
            a = cv2.GaussianBlur(a, (0, 0), .4 + 9 * (1 - k / (IN * .7)))
        a *= v; col = np.array(WARM[::-1], np.float32)
        if t["layer"] == "front":
            f = f * (1 - .5 * low(a, 8, 5))[..., None]; lit = ramp
        else:
            a = a * (1 - m); lit = ramp * (.91 + .09 * tex) * (1 - .5 * low(m, 8, 5))
        f = f * (1 - .97 * a[..., None]) + col * (np.broadcast_to(lit, (H, W)) * .97 * a)[..., None]
        halo = low(a, 8, 9) * .1 * (1 - a) * (1 if t["layer"] == "front" else 1 - m)
        f = f + col * halo[..., None]
    return np.clip(f, 0, 255)


def wall(f, m, items, W, H):
    """Dim only as much as this wall needs: the part under the words should sit near 30 of 255."""
    g = cv2.cvtColor(f.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = np.max([i[1] for i in items], 0) > .5
    if m is not None:
        k &= cv2.resize(m, (W, H)) < .3
    v = float(np.percentile(g[k], 75)) if k.sum() > 500 else 30
    return float(np.clip(38 / max(v, 1), .4, .85))


def pipe(src, out, W, H, fps, fn):
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", "format=bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "11", "-c:a", "copy", out], stdin=subprocess.PIPE)
    i, n = 0, W * H * 3
    while len(b := r.stdout.read(n)) == n:
        g = fn(i, b)
        w.stdin.write(b if g is None else g.astype(np.uint8).tobytes()); i += 1
    w.stdin.close(); r.wait()
    if w.wait():
        raise RuntimeError("picture pass failed")
    return out


def dissolve(edl, spec, src, work, W, H):
    """Soft cuts: shots marked enter=dissolve melt in over `melt` frames, using the spare footage around each cut."""
    fps, half, plan = edl["fps"], edl.get("melt", 12) // 2, {}
    S, C = edl["shots"], spec["clips"]
    def grab(c, t, n):
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.4f}", "-i", c["src"], "-vf", f"fps={fps},format=bgr24", "-frames:v", str(n), "-f", "rawvideo", "-"], capture_output=True).stdout
        return [np.frombuffer(b[j:j + W * H * 3], np.uint8).reshape(H, W, 3) for j in range(0, len(b) - W * H * 3 + 1, W * H * 3)]
    for i, s in enumerate(S):
        if s.get("enter") == "dissolve" and i:
            c = round(s["start"] * fps); new = grab(C[i], C[i]["in"] - half / fps, half); old = grab(C[i - 1], C[i - 1]["out"], half)
            for k in range(half):
                plan[c - half + k] = (new[k], ease((k + .5) / (2 * half))) if k < len(new) else None
                plan[c + k] = (old[min(k, len(old) - 1)], 1 - ease((half + k + .5) / (2 * half)))
    def fn(i, b):
        if plan.get(i):
            o, a = plan[i]; return np.frombuffer(b, np.uint8).reshape(H, W, 3) * (1 - a) + o.astype(np.float32) * a
    return pipe(src, f"{work}/melted.mp4", W, H, fps, fn)


def run(edl, src, work, W, H, only=None):
    fps, half, plan, S = edl["fps"], edl.get("melt", 12) // 2, {}, edl["shots"]
    for j, s in enumerate(S):
        if not s.get("text") or (only and s["id"] not in only):
            continue
        a, z = round(s["start"] * fps), round(s["end"] * fps)
        ms = D.cutouts(src, a, z - a, f"{work}/cut_{s['id']}", W, H, fps, s.get("cutout") == "person")
        stop = z - (half if j + 1 < len(S) and S[j + 1].get("enter") == "dissolve" else 0)
        for t in s["text"]:
            p, r, c = plate(t, W, H); b = a + round(t.get("at", 0) * fps)
            for i in range(b, stop):
                plan.setdefault(i, [[], ms[min(i - a, len(ms) - 1)] if ms else None, s])[0].append((t, p, r, c, i - b, stop - b))
    dims = {}
    def fn(i, b):
        if i in plan:
            items, m, s = plan[i]; f = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32)
            if s["id"] not in dims:
                dims[s["id"]] = s.get("dim") or wall(f, m, items, W, H); print("wall", s["id"], round(dims[s["id"]], 2))
            return frame(f, items, m, W, H, dims[s["id"]])
    return pipe(src, f"{work}/texted.mp4", W, H, fps, fn)
