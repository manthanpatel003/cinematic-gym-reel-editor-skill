"""Extra transitions and trails: enter = blink | whip | zoomblur, and "echo" on a shot. Runs last on the picture."""
import cv2, numpy as np
import softtext as S

KINDS = ("blink", "whip", "zoomblur")


def smear(f, n, vertical=False):
    k = np.zeros((n, n), np.float32)
    k[(slice(None), n // 2) if vertical else (n // 2, slice(None))] = 1 / n
    return cv2.filter2D(f, -1, k, borderType=cv2.BORDER_REFLECT)


def lids(f, v, W, H):
    """v 0 open, 1 closed: two soft curved lids meet in the middle."""
    x = (np.arange(W) / W - .5) * 2; y = np.arange(H)[:, None] / H
    gap = (1 - v) * .62 * (1 - .35 * x * x)
    a = np.clip((gap - np.abs(y - .5)) / .09 + .5, 0, 1).astype(np.float32) if v < 1 else np.zeros((H, W), np.float32)
    return f * a[..., None]


def zoomblur(f, v, W, H):
    acc = np.zeros_like(f)
    for i in range(7):
        acc += cv2.warpAffine(f, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + .16 * v * i / 6), (W, H), borderMode=cv2.BORDER_REFLECT)
    return acc / 7


def run(edl, src, work, W, H):
    fps, plan, trail = edl["fps"], {}, {}
    for i, s in enumerate(edl["shots"]):
        c = round(s["start"] * fps)
        if i and s.get("enter") in KINDS:
            n = {"blink": 5, "whip": 4, "zoomblur": 4}[s["enter"]]
            for k in range(-n, n):
                plan[c + k] = (s["enter"], 1 - (abs(k + .5) - .5) / n)
        if s.get("echo"):
            for k in range(c, round(s["end"] * fps)):
                trail[k] = (s["echo"], k == c)
    last = [None]
    def fn(i, b):
        if i not in plan and i not in trail:
            return None
        f = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32)
        if i in trail:
            v, first = trail[i]
            last[0] = f if first or last[0] is None else np.maximum(f, last[0] * v)
            f = f * .55 + last[0] * .45
        if i in plan:
            kind, v = plan[i]
            f = lids(f, v * .8, W, H) if kind == "blink" else smear(f, int(20 + 260 * v) | 1) if kind == "whip" else zoomblur(f, v, W, H)
        return np.clip(f, 0, 255)
    return S.pipe(src, f"{work}/moved.mp4", W, H, fps, fn)
