"""Depth text: huge words behind the athlete, in front of them, or both, using a cutout that includes what they hold."""
import glob, os, shutil, subprocess
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import maskflash

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, "..", "bin", "subjectmask")
FONT = "/System/Library/Fonts/Supplemental/Impact.ttf"
CREAM = (238, 232, 218)


def tool():
    if not os.path.exists(BIN):
        os.makedirs(os.path.dirname(BIN), exist_ok=True)
        subprocess.run(["swiftc", "-O", f"{HERE}/subjectmask.swift", "-o", BIN], check=True)
    return BIN


def cutouts(src, a, n, d, W, H, fps, person=False):
    """One soft mask per frame for frames a..a+n, small bystanders dropped, lightly smoothed in time."""
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(a - .5) / fps if a else 0:.4f}", "-i", src, "-frames:v", str(n), "-vf", f"scale={W // 2}:-2", f"{d}/f%04d.png"], check=True)
    fs = sorted(glob.glob(f"{d}/f????.png"))
    for i in range(0, len(fs), 40):
        subprocess.run([maskflash.tool() if person else tool(), d, *fs[i:i + 40]], check=True, capture_output=True)
    out, last = [], None
    for f in fs:
        m = [cv2.imread(x, 0).astype(np.float32) / 255 for x in sorted(glob.glob(f[:-4] + "_*.png"))]
        if m:
            big = max(x.sum() for x in m); last = np.max([x for x in m if x.sum() > .25 * big], 0)
        out.append(last)
    first = next((x for x in out if x is not None), None)
    shutil.rmtree(d, ignore_errors=True)
    if first is None:
        return None
    out = [first if x is None else x for x in out]
    return [np.mean([out[max(0, i - 1)], out[i], out[i], out[min(len(out) - 1, i + 1)]], 0) for i in range(len(out))]


def plate(t, W, H):
    """Word drawn at its final size: alpha 0..1, stretched to the asked width and height."""
    f = ImageFont.truetype(t.get("font", FONT), 600)
    x0, y0, x1, y1 = f.getbbox(t["word"])
    im = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).text((-x0, -y0), t["word"], 255, font=f)
    w = int(t.get("w", .96) * W)
    h = int(t["h"] * H) if t.get("h") else int(w * im.height / im.width)
    a = np.zeros((H, W), np.float32)
    g = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    x, y = int(t.get("x", .5) * W - w / 2), int(t["y"] * H - h / 2)
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    a[Y0:Y1, X0:X1] = g[Y0 - y:Y1 - y, X0 - x:X1 - x]
    return a, (int(t.get("x", .5) * W), int(t["y"] * H))


def moved(p, c, k, n):
    """Slams in over six frames, then keeps drifting slowly."""
    s = 1 + .28 * (1 - min(k / 6, 1)) ** 3 + .035 * k / max(n, 1)
    a = cv2.warpAffine(p, cv2.getRotationMatrix2D(c, 0, s), (p.shape[1], p.shape[0]), flags=cv2.INTER_LINEAR)
    if k < 4:
        a = cv2.GaussianBlur(a, (0, 0), [14, 8, 4, 1.5][k])
    return a * min(1, .45 + k * .2)


def run(edl, src, work, W, H):
    fps, plan = edl["fps"], {}
    for s in edl["shots"]:
        if not s.get("text"):
            continue
        a, z = round(s["start"] * fps), round(s["end"] * fps)
        ms = cutouts(src, a, z - a, f"{work}/cut_{s['id']}", W, H, fps, s.get("cutout") == "person") if any(t["layer"] == "behind" for t in s["text"]) else None
        if ms is None and any(t["layer"] == "behind" for t in s["text"]):
            raise SystemExit(f"{s['id']}: no subject found, cannot put text behind")
        for t in s["text"]:
            p, c = plate(t, W, H); b = a + round(t.get("at", 0) * fps); e = min(z, a + round(t["until"] * fps)) if t.get("until") else z
            for i in range(b, e):
                plan.setdefault(i, []).append((t["layer"] == "front", t, p, c, i - b, e - b, ms[min(i - a, len(ms) - 1)] if ms else None))
    out = f"{work}/texted.mp4"
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", "format=bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "11", "-c:a", "copy", out], stdin=subprocess.PIPE)
    i, n = 0, W * H * 3
    while len(b := r.stdout.read(n)) == n:
        if i in plan:
            f = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32)
            for front, t, p, c, k, ln, m in sorted(plan[i], key=lambda x: x[0]):
                a = moved(p, c, k, ln) * t.get("alpha", .96)
                col = np.array(t.get("color", CREAM)[::-1], np.float32)
                if not front:
                    m = np.clip((cv2.resize(m, (W, H)) - .3) / .45, 0, 1)
                    sh = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 8, H // 8)), (0, 0), 6), (W, H))
                    a = a * (1 - m)
                    light = (1 - .55 * sh)[..., None]
                else:
                    sh = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 8, H // 8)), (0, 0), 4), (W, H))
                    f = f * (1 - .4 * sh[..., None]); light = 1
                f = f * (1 - a[..., None]) + col * light * a[..., None]
            b = np.clip(f, 0, 255).astype(np.uint8).tobytes()
        w.stdin.write(b); i += 1
    w.stdin.close(); r.wait()
    if w.wait():
        raise RuntimeError("text pass failed")
    return out
