"""Colour looks as readable profiles: config/color-profiles/NAME.json -> 3D LUT in assets/lut plus optional finishing filters."""
import glob, hashlib
import cv2, numpy as np
from common import *
import luts as L

DIR = path("config", "color-profiles", mk=True)
Y = np.array([0.2126, 0.7152, 0.0722], np.float32)


def names():
    return sorted(os.path.basename(f)[:-5] for f in glob.glob(f"{DIR}/*.json"))


def get(name):
    return load(f"{DIR}/{name}.json")


def curve(x, pts):
    """Smooth monotone curve through [in, out] points."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(pts, float)
    return PchipInterpolator(p[:, 0], p[:, 1])(np.clip(x, p[0, 0], p[-1, 0])).astype(np.float32)


def by_hue(h, pts):
    p = sorted(pts); xs = [a for a, _ in p]; ys = [b for _, b in p]
    return np.interp(h, [xs[-1] - 360, *xs, xs[0] + 360], [ys[-1], *ys, ys[0]]).astype(np.float32)


def render(c, p):
    """Order: balance, lift/gamma/gain, curves, hue tools, luminance tools, skin, tints, limits."""
    src = np.clip(np.asarray(c, np.float32).reshape(-1, 3), 0, 1)
    skin = np.asarray(L.skin_mask(src)).reshape(-1)
    x = src * 2 ** p.get("exposure", 0)
    t, g = p.get("temp", 0), p.get("tint", 0)
    x = x * np.array([1 + t, 1 + g, 1 - t], np.float32)
    lift, gam, gain = (np.array(p.get(k, d), np.float32) for k, d in (("lift", [0, 0, 0]), ("gamma", [1, 1, 1]), ("gain", [1, 1, 1])))
    x = np.clip(x * gain + lift * (1 - x), 0, 1) ** (1 / gam)
    y = x @ Y
    if p.get("luma_curve"):
        y2 = curve(y, p["luma_curve"])
        sk = p.get("skin", {}).get("curve_keep", 0) * skin
        y2 = y2 * (1 - sk) + y * sk
        x = y2[:, None] + (x - y[:, None]) * (y2 / np.maximum(y, 1e-3))[:, None] ** p.get("curve_sat", 0.8)
    for i, ch in enumerate(("red_curve", "green_curve", "blue_curve")):
        if p.get(ch):
            x[:, i] = curve(x[:, i], p[ch])
    x = np.clip(x, 0, 1)
    hsv = cv2.cvtColor(x.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV).reshape(-1, 3)
    if p.get("hue_vs_hue"):
        w = np.clip(hsv[:, 1] / 0.15, 0, 1); y0 = x @ Y
        h2 = hsv.copy(); h2[:, 0] = (hsv[:, 0] + by_hue(hsv[:, 0], p["hue_vs_hue"]) * w) % 360
        x = cv2.cvtColor(h2.reshape(-1, 1, 3), cv2.COLOR_HSV2RGB).reshape(-1, 3); x = x + (y0 - x @ Y)[:, None]
    y = x @ Y; s = np.full(len(x), p.get("saturation", 1), np.float32)
    if p.get("hue_vs_sat"):
        s = s * by_hue(hsv[:, 0], p["hue_vs_sat"])
    if p.get("luma_vs_sat"):
        s = s * curve(y, p["luma_vs_sat"])
    k = p.get("skin", {})
    if "saturation" in k:
        s = s * (1 - skin) + k["saturation"] * skin
    x = y[:, None] + (x - y[:, None]) * s[:, None]
    if p.get("hue_vs_luma"):
        x = x * (1 + (by_hue(hsv[:, 0], p["hue_vs_luma"]) - 1) * np.clip(hsv[:, 1] / 0.3, 0, 1))[:, None]
    if k.get("luma"):
        x = x * (1 + k["luma"] * skin)[:, None]
    y = np.clip(x @ Y, 0, 1)
    lo, hi = np.clip(1 - y / 0.4, 0, 1) ** 1.3, np.clip((y - 0.55) / 0.45, 0, 1)
    guard = 1 - 0.8 * skin
    x = x + (lo * guard)[:, None] * np.array(p.get("shadow_tint", [0, 0, 0]), np.float32) + (hi * guard)[:, None] * np.array(p.get("highlight_tint", [0, 0, 0]), np.float32)
    a, b = p.get("rolloff", [0.8, 0.96])
    m = x.max(1); m2 = np.where(m > a, a + (b - a) * (1 - np.exp(-(m - a) / (b - a))), m)
    x = x * (m2 / np.maximum(m, 1e-4))[:, None]
    lo = p.get("black", 0.008)
    return np.clip(lo + x * (1 - lo), 0, 1).reshape(np.shape(c))


def cube(name, intensity=1.0):
    """gym-moody keeps its original approved maths; every other look is built from its profile."""
    p = get(name)
    if p.get("engine") == "gym-moody":
        import grade
        return grade.moody_lut(intensity)
    key = hashlib.md5((json.dumps(p, sort_keys=True) + open(os.path.abspath(__file__)).read()).encode()).hexdigest()[:8]
    full = intensity >= 0.999
    f = path("assets", "lut", mk=True) + (f"/{name}.cube" if full else f"/.{name}_{round(intensity * 100)}_{key}.cube")
    stamp = f"{path('assets', 'lut')}/.{name}.key"
    if not os.path.exists(f) or (full and (not os.path.exists(stamp) or open(stamp).read() != key)):
        c = L.lattice()
        L.write_cube(f, c + (render(c.copy(), p) - c) * min(intensity, 1.0), name)
        if full:
            open(stamp, "w").write(key)
    return f


def finish_filters(f):
    """Shot-level finishing: local contrast, halation, bloom. Everything is a mild blend over the graded picture."""
    out = []
    if f.get("local_contrast"):
        out.append(f"unsharp=13:13:{f['local_contrast']}:3:3:0")
    b, h = f.get("bloom", 0), f.get("halation", 0)
    if b or h:
        r = "format=gbrp,split=3[a][b][c];[b]scale=iw/4:-2,lutrgb=r='max(0,val-{t})*2':g='max(0,val-{t})*2':b='max(0,val-{t})*2',gblur=sigma=9,lutrgb=r='val*{b}':g='val*{b}':b='val*{b}'[g1];" \
            "[c]scale=iw/4:-2,lutrgb=r='max(0,val-{t})*2':g='max(0,val-{t})*0.5':b='max(0,val-{t})*0.15',gblur=sigma=4,lutrgb=r='val*{h}':g='val*{h}':b='val*{h}'[g2];" \
            "[g1][g2]blend=all_mode=addition,scale=W2:H2:flags=bilinear[g];[a][g]blend=all_mode=screen"
        out.append(r.format(t=f.get("glow_from", 170), b=b, h=h))
    return out
