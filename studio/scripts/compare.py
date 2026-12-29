"""Side-by-side colour comparison on real frames, with measured numbers and optional short preview clips."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from common import *
import grade as G, looks as LK


def font(n):
    for f in ("/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, n)
    return ImageFont.load_default()


def pick(edl, n):
    """Darkest, brightest and most different shots, one per clip."""
    from color import grab
    r = []
    for s in edl["shots"]:
        t = s.get("hit", (s["in"] + s["out"]) / 2); im = grab(path("working", "proxies", edl["project"]) + f"/{s['clip']}.mp4", t, 240)
        im = im / 255 if im.max() > 1.5 else im
        r.append((s, float(np.median(im)), im.mean((0, 1))))
    r.sort(key=lambda a: a[1]); out = [r[0], r[-1]]
    while len(out) < min(n, len(r)):
        rest = [a for a in r if all(a[0] is not b[0] for b in out)]
        out.append(max(rest, key=lambda a: min(abs(a[1] - b[1]) + np.abs(a[2] - b[2]).sum() + .25 * (a[0]["clip"] != b[0]["clip"]) for b in out)))
    return [a[0] for a in out]


def stats(im):
    lab = cv2.cvtColor(im.astype(np.float32), cv2.COLOR_RGB2LAB); c = np.hypot(lab[..., 1], lab[..., 2])
    return {"median_L": round(float(np.median(lab[..., 0])), 1), "chroma": round(float(c.mean()), 1), "black_pct": round(float((lab[..., 0] < 3).mean() * 100), 1), "clip_pct": round(float((im.min(-1) > .985).mean() * 100), 2)}


def chain(look, cfg, W, H, work):
    p = LK.get(look); lut = G.look_filter(look, p.get("intensity", 1), work)
    ex = cfg.get("exposure", 0)
    pre = f"exposure=exposure={ex}" if ex else ""
    fin = ",".join(LK.finish_filters(p.get("finish", {}))).replace("W2:H2", f"{W}:{H}")
    v = p.get("finish", {}).get("vignette", 0)
    return ",".join(x for x in (pre, lut, fin, f"vignette=angle={v * .9:.3f}" if v else "") if x)


def sheet(project, looks=None, shots=4, clips=False):
    import edit as E
    edl = E.relock(load(report(project, "edl.json"))); W, H = edl.get("size", (1080, 1920)); r = W / H
    looks = looks or ["gym-moody", *[n for n in LK.names() if n != "gym-moody"]]
    bad = [n for n in looks if n not in LK.names()]
    if bad:
        sys.exit(f"unknown look {bad}; have {LK.names()}")
    media = {c["id"]: c for c in load(report(project, "media.json"))["clips"]}; work = path("working", "scenes", project, "compare", mk=True)
    ss = pick(edl, shots); w, h = (540, 960) if H > W else (960, 540)
    def still(s):
        m = media[s["clip"]]; f = f"{work}/{s['id']}.png"; mw, mh = m["width"], m["height"]
        cw, ch = (mh * r, mh) if mw / mh > r else (mw, mw / r); k = s.get("tight", 1); cw, ch = int(cw * k) // 2 * 2, int(ch * k) // 2 * 2
        x, y = int(min(max(s.get("cx", .5) * mw - cw / 2, 0), mw - cw)), int(min(max(s.get("cy", .5) * mh - ch / 2, 0), mh - ch))
        ff(["-ss", s.get("hit", s["in"]), "-i", m["src"], "-frames:v", 1, "-vf", f"crop={cw}:{ch}:{x}:{y},scale={w}:{h}", f]); return f
    with ThreadPoolExecutor(3) as ex:
        raw = list(ex.map(still, ss))
    cell = (270, 480) if H > W else (426, 240); head = 26
    S = Image.new("RGB", ((cell[0] + 6) * (len(looks) + 1) + 6, (cell[1] + 6) * len(ss) + head + 6), (18, 18, 18)); d = ImageDraw.Draw(S); info = {}
    jobs = [(i, j, n) for i in range(len(ss)) for j, n in enumerate(looks)]
    def one(a):
        i, j, n = a; s = ss[i]; f = f"{work}/{s['id']}_{n}.png"
        ff(["-i", raw[i], "-vf", chain(n, {**edl["grade"], **s.get("grade", {})}, w, h, work), f]); return i, j, n, f
    for n in looks:
        LK.cube(n, LK.get(n).get("intensity", 1)) if LK.get(n).get("engine") is None else None
    with ThreadPoolExecutor(4) as ex:
        done = list(ex.map(one, jobs))
    d.text((8, 5), "original", font=font(15), fill="white")
    for i, f in enumerate(raw):
        S.paste(Image.open(f).convert("RGB").resize(cell), (6, head + i * (cell[1] + 6)))
    for i, j, n, f in done:
        im = Image.open(f).convert("RGB"); S.paste(im.resize(cell), ((j + 1) * (cell[0] + 6) + 6, head + i * (cell[1] + 6)))
        if not i: d.text(((j + 1) * (cell[0] + 6) + 8, 5), n + (" (current)" if n == edl["grade"]["look"] else ""), font=font(15), fill="white")
        info.setdefault(n, {})[ss[i]["id"]] = stats(np.asarray(im, np.float32) / 255)
    o = report(project, "colour"); os.makedirs(o, exist_ok=True); S.save(o + "/comparison.jpg", quality=90)
    save(o + "/comparison.json", {"shots": {s["id"]: s["clip"] for s in ss}, "measured": info, "parameters": {n: LK.get(n) for n in looks}})
    for n in looks:
        a = info[n].values(); print(f"{n:20s} median L {np.mean([x['median_L'] for x in a]):5.1f}  chroma {np.mean([x['chroma'] for x in a]):4.1f}  black {np.mean([x['black_pct'] for x in a]):4.1f}%  clipped {np.mean([x['clip_pct'] for x in a]):.2f}%")
    print(o + "/comparison.jpg")
    if clips:
        for n in looks:
            motion(edl, media, ss[-1], n, W, H, work, f"{o}/preview_{n}.mp4")


def motion(edl, media, s, n, W, H, work, out):
    """Two seconds of one shot in one look, silent."""
    import build as B
    B.W, B.H = W, H
    b, a = B.base_shot(s, media[s["clip"]], work, edl["fps"])
    ff(["-ss", max(0, s["in"] - a), "-t", 2, "-i", b, "-vf", chain(n, {**edl["grade"], **s.get("grade", {})}, W, H, work) + ",scale=720:-2:out_color_matrix=bt709,format=yuv420p" , "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", 18, "-movflags", "+faststart", out]); print(out)
