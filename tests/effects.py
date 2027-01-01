"""Quick check of the parts the self-test does not reach: fonts, text, transitions and the MediaPipe cutout."""
import os, subprocess, sys, tempfile
ROOT = os.environ.get("GVS_STUDIO") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import cv2, numpy as np
import cutout, depthtext, fonts, maskflash, moves, softtext

W, H, N = 540, 960, 60
with tempfile.TemporaryDirectory() as d:
    d = d.replace("\\", "/"); src = f"{d}/in.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:r=30:d=2", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest", "-frames:v", str(N), "-pix_fmt", "yuv420p", src], check=True)
    count = lambda f: int(cv2.VideoCapture(f).get(cv2.CAP_PROP_FRAME_COUNT))
    assert fonts.find("Impact.ttf")[0], "no usable font on this system"
    shots = [{"id": "s01", "start": 0, "end": 1}, {"id": "s02", "start": 1, "end": 2, "enter": "whip", "echo": .8}]
    assert count(moves.run({"fps": 30, "shots": shots}, src, d, W, H)) == N; print("ok transitions")
    txt = {"word": "BACK", "layer": "front", "y": .5}
    assert count(depthtext.run({"fps": 30, "shots": [{**shots[0], "text": [txt]}]}, src, d, W, H)) == N; print("ok big text")
    os.environ["GVS_CUTOUT"] = "mediapipe"
    line = {"word": "Aaj chest day hai, bhai", "layer": "front", "y": .7, "h": .04, "font": "NewYork.ttf"}
    assert count(softtext.run({"fps": 30, "shots": [{**shots[0], "text": [line]}]}, src, d, W, H)) == N; print("ok soft text")
    m = np.zeros((H, W), np.float32); m[300:700, 200:340] = 1
    maskflash.apply(src, f"{d}/flash.mp4", {k: [("a", "pop", k - 30)] for k in range(27, 30)}, {"a": m}, W, H, 30)
    assert count(f"{d}/flash.mp4") == N; print("ok mask flash")
    photo = os.environ.get("GVS_TEST_PHOTO")
    if photo:
        cutout.people(d, [photo]); n = os.path.splitext(os.path.basename(photo))[0]
        a = cv2.imread(f"{d}/{n}_1.png", 0); assert a is not None and .03 < (a > 127).mean() < .9, "person not found"; print("ok person cutout", round(float((a > 127).mean()), 2))
print("EFFECTS PASSED")
