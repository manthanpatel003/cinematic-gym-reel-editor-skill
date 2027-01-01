"""New effects (30 Dec 2026): window, outline, split, trail, shake, sunsweep, colourhit. Frames are float BGR 0-255, masks float 0-1."""
import cv2, numpy as np


def m3(m): return m[..., None]
def ease(v): v = min(max(v, 0), 1); return 1 - (1 - v) ** 3
def gray(f): return np.repeat(f.mean(2, keepdims=True), 3, 2)


def scale(f, k, dx=0, dy=0, border=cv2.BORDER_REFLECT):
    h, w = f.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, k); M[0, 2] += dx; M[1, 2] += dy
    return cv2.warpAffine(f, M, (w, h), borderMode=border)


def window(out, inc, m, v):
    """The next shot fills the body, then the body grows past the frame. v 0-1."""
    if v > .45:
        k = 1 + 9 * ((v - .45) / .55) ** 2; ys, xs = np.nonzero(m > .5); h, w = m.shape
        cx, cy = (xs.mean(), ys.mean()) if len(xs) else (w / 2, h / 2)
        M = np.float32([[k, 0, cx - k * cx], [0, k, cy - k * cy]]); m = cv2.warpAffine(m, M, (w, h))
    a = m * min(1, v / .15)
    edge = np.clip(cv2.GaussianBlur(m, (0, 0), 9) - m, 0, 1) * 1.4
    f = out * (1 - .45 * min(1, v / .3)) * (1 - m3(a)) + inc * m3(a)
    return f + m3(edge) * np.float32([190, 220, 235]) * min(1, v / .15)


def outline(f, m, v, width=9):
    """Freeze look: gym goes dark and grey, body stays, cream line around it."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width * 2 + 1,) * 2)
    ring = np.clip(cv2.GaussianBlur(cv2.dilate(m, k), (0, 0), 1.5) - m, 0, 1)
    halo = cv2.GaussianBlur(ring, (0, 0), 22) * .8
    bg = gray(f) * (1 - .72 * v)
    g = bg * (1 - m3(m)) + np.clip(f * (1 + .18 * v), 0, 255) * m3(m)
    g = g + m3(halo) * np.float32([150, 190, 205]) * v
    return g * (1 - m3(ring) * v) + np.float32([205, 228, 236]) * m3(ring) * v


def split(frames, ages, gap=8):
    """Stacked strips; each slides in from alternating sides when its age (frames) passes 0."""
    h, w = frames[0].shape[:2]; n = len(frames); sh = (h - gap * (n - 1)) // n; out = np.zeros_like(frames[0])
    for i, (f, a) in enumerate(zip(frames, ages)):
        y = i * (sh + gap)
        if a < 0:
            out[y:y + sh] = gray(f[:sh]) * .3; continue
        x = int((1 - ease((a + 1) / 6)) * w) * (1 if i % 2 else -1)
        s = f[:sh]; b = np.clip(1 + .5 * (1 - a / 5), 1, 1.5)
        out[y:y + sh] = cv2.warpAffine(np.clip(s * b, 0, 255), np.float32([[1, 0, x], [0, 1, 0]]), (w, sh))
    return out


def trail(f, m, past):
    """Earlier real positions of the body, oldest faintest. past: [(frame, mask), ...] oldest first."""
    g = f * .6
    for i, (pf, pm) in enumerate(past):
        a = m3(pm) * (.45 + .25 * i / max(1, len(past) - 1)); g = g * (1 - a) + np.clip(gray(pf) * 1.3 + np.float32([80, 62, 44]), 0, 255) * a
    return g * (1 - m3(m)) + f * m3(m)


def shake(f, age, n=9, power=1.0):
    """Camera kick with colour split, dying out over n frames."""
    if not 0 <= age < n: return f
    v = (1 - age / n) ** 1.6 * power; sx, sy = [(1, -.6), (-.9, .7), (.6, .5), (-.5, -.4)][age % 4]
    f = scale(f, 1 + .09 * v, 34 * v * sx, 34 * v * sy); d = int(round(22 * v))
    if d:
        f = np.stack([np.roll(f[..., 0], -d, 1), f[..., 1], np.roll(f[..., 2], d, 1)], 2)
    return f


def sunsweep(f, v):
    """Warm beam crossing the frame. v 0-1, peak on the cut at .5."""
    h, w = f.shape[:2]; y, x = np.mgrid[0:h:8, 0:w:8].astype(np.float32); p = (x + y * .35) / (w + h * .35)
    c = -.35 + 1.7 * v; s = np.sin(np.pi * v)
    b = np.exp(-((p - c) / .2) ** 2) * 1.15 * s + .28 * s; b = np.clip(cv2.resize(b, (w, h)), 0, 1)[..., None]
    light = np.float32([95, 175, 255]) * b + np.float32([140, 70, 0]) * np.clip(b - .55, 0, 1) * 1.6
    return 255 - (255 - f) * (255 - np.clip(light, 0, 255)) / 255


def colourhit(f, m, body, scene):
    """Black and white; body colour then scene colour come back (0-1)."""
    g = np.clip((gray(f) - 20) * 1.12, 0, 255); a = np.maximum(m * body, scene)[..., None]
    return g * (1 - a) + f * a
