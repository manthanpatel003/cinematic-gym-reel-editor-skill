"""Lighting behind the athlete: tracked person mask, darker and calmer background, body pixels untouched."""
import glob, shutil, subprocess
import cv2, numpy as np
from common import *
import maskflash


def track(video, d, every=2, width=540):
    """Mask every other frame, drop bystanders, smooth over time."""
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    ff(["-i", video, "-vf", f"select='not(mod(n,{every}))',scale={width}:-2", "-fps_mode", "passthrough", f"{d}/f%04d.png"])
    fs = sorted(glob.glob(f"{d}/f????.png"))
    for i in range(0, len(fs), 60):
        subprocess.run([maskflash.tool(), d, *fs[i:i + 60]], check=True, capture_output=True)
    out, last = [], None
    for f in fs:
        m = [cv2.imread(x, 0).astype(np.float32) / 255 for x in sorted(glob.glob(f[:-4] + "_*.png"))]
        if m:
            big = max(x.sum() for x in m); x = np.max([cv2.resize(x, (m[0].shape[1], m[0].shape[0])) for x in m if x.sum() > .3 * big], 0)
        else:
            x = last
        out.append(x); last = x if x is not None else last
    if last is None:
        return None
    first = next(x for x in out if x is not None)
    out = [first if x is None else x for x in out]
    return [np.mean(out[max(0, i - 1):i + 2], 0) for i in range(len(out))]


def run(video, bg, W, H, fps):
    """bg: exposure in stops (negative), saturation, feather in pixels."""
    if bg.get("exposure", 0) > 0:
        sys.exit("background exposure must be zero or negative")
    d = video[:-4] + "_m"; ms = track(video, d)
    if ms is None:
        print("no person found, background left alone:", os.path.basename(video)); shutil.rmtree(d, ignore_errors=True); return
    q = (W // 4, H // 4); s = bg.get("feather", 40) / 4
    ms = [cv2.GaussianBlur(cv2.dilate(cv2.resize(m, q), np.ones((7, 7))), (0, 0), s) for m in ms]
    e, sat, n = 2 ** bg.get("exposure", -.35), bg.get("saturation", .8), W * H * 3
    tmp = video[:-4] + "_sep.mov"
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", video, "-vf", "format=bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    k = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", video], capture_output=True, text=True).stdout.strip().strip(",")
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", k, "-i", "-", "-i", video, "-map", "0:v", "-map", "1:a?",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-c:a", "copy", tmp], stdin=subprocess.PIPE)
    i = 0
    while len(b := r.stdout.read(n)) == n:
        f = np.frombuffer(b, np.uint8).reshape(H, W, 3); m = np.clip(cv2.resize(ms[min(i // 2, len(ms) - 1)], (W, H)), 0, 1)
        g = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        o = cv2.convertScaleAbs(cv2.addWeighted(f, sat, g, 1 - sat, 0), alpha=e)
        w.stdin.write(cv2.blendLinear(f, o, m.astype(np.float32), (1 - m).astype(np.float32)).tobytes()); i += 1
    w.stdin.close(); r.wait()
    if w.wait():
        raise RuntimeError("background pass failed")
    os.replace(tmp, video); shutil.rmtree(d, ignore_errors=True)
