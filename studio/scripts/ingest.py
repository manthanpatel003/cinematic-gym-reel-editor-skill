"""Probe originals, build light proxies, thumbnails and contact sheets. Originals are only ever read."""
import json, os, subprocess
from common import *


def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", f], capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video"), None)
    if not v:
        return None
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    rot = next((int(float(x["rotation"])) for x in v.get("side_data_list", []) if "rotation" in x), 0)
    w, h = v["width"], v["height"]
    if rot % 180:
        w, h = h, w
    n, m = map(int, v["avg_frame_rate"].split("/"))
    fps = n / m if m else 30.0
    trc = v.get("color_transfer", "unknown")
    st = os.stat(f)
    return {"src": f, "width": w, "height": h, "rotation": rot, "fps": round(fps, 3), "duration": float(d["format"]["duration"]),
            "codec": v["codec_name"], "pix_fmt": v.get("pix_fmt"), "transfer": trc, "primaries": v.get("color_primaries", "unknown"),
            "hdr": trc in ("smpte2084", "arib-std-b67"), "audio": bool(a), "bitrate_mbps": round(int(d["format"].get("bit_rate", 0)) / 1e6, 1),
            "size": st.st_size, "mtime": st.st_mtime}


def make_proxy(f, m):
    """480p, 15 fps proxy; scales on the video chip and falls back to software."""
    out = m["proxy"][:-4] + ".part.mp4"
    enc = [*h264("1800k"), "-g", "15", "-c:a", "aac", "-b:a", "96k", out]
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream_side_data=rotation", "-of", "csv=p=0", f], capture_output=True, text=True).stdout
    rot = int(float((r.replace(",", " ").split() or ["0"])[0])) % 360
    turn = {0: "", 270: "transpose=1,", 90: "transpose=2,", 180: "hflip,vflip,"}.get(rot)
    w, h = (m["height"], m["width"]) if rot in (90, 270) else (m["width"], m["height"])
    k = 480 / min(w, h)
    mac = sys.platform == "darwin"
    even = lambda v: int(round(v * k / 2)) * 2
    try:
        if turn is None or not mac:
            raise ValueError("no video chip path")
        ff(["-display_rotation", "0", "-hwaccel", "videotoolbox", "-hwaccel_output_format", "videotoolbox_vld", "-i", f, "-map", "0:v:0", "-map", "0:a:0?",
            "-vf", f"fps=15,scale_vt=w={even(w)}:h={even(h)},hwdownload,format=nv12,{turn}format=yuv420p"] + enc)
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt):
            raise
        sc = "scale=480:-2" if m["height"] >= m["width"] else "scale=-2:480"
        if mac:
            print("software proxy:", os.path.basename(f))
        ff([*(["-hwaccel", "videotoolbox"] if mac else []), "-i", f, "-map", "0:v:0", "-map", "0:a:0?", "-vf", f"fps=15,{sc},format=yuv420p"] + enc)
    os.replace(out, m["proxy"])


def ingest(project, sources):
    files = []
    for s in sources or [path("input", project)]:
        s = os.path.abspath(os.path.expanduser(s))
        files += [os.path.join(s, x) for x in sorted(os.listdir(s)) if x.lower().endswith(VID)] if os.path.isdir(s) else [s]
    if not files:
        sys.exit("no video files found")
    pdir, tdir = path("working", "proxies", project, mk=True), path("working", "thumbnails", project, mk=True)
    clips = []
    for i, f in enumerate(files):
        m = probe(f)
        if not m:
            print("skipped, no video stream:", f); continue
        m["id"] = f"c{i + 1:02d}"
        m["proxy"] = os.path.join(pdir, f"{m['id']}.mp4")
        m["sheet"] = os.path.join(tdir, f"{m['id']}.jpg")
        fresh = lambda p: os.path.exists(p) and os.path.getmtime(p) > m["mtime"] and os.path.getsize(p)
        if not fresh(m["proxy"]):
            make_proxy(f, m)
        if not fresh(m["sheet"]):
            step = max(m["duration"] / 12, 0.1)
            ff(["-i", m["proxy"], "-vf", f"fps=1/{step:.4f}:round=down,scale=200:-2,tile=6x2:padding=4", "-frames:v", "1", "-strict", "unofficial", "-q:v", "4", m["sheet"]])
        clips.append(m)
        print(f"{m['id']} {os.path.basename(f)} {m['width']}x{m['height']} {m['fps']}fps {m['duration']:.1f}s {'HDR' if m['hdr'] else 'SDR'}")
    save(report(project, "media.json"), {"project": project, "clips": clips})
