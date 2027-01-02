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
    spec = f"{d}/fast.json"; open(spec, "w").write('{"punch":[0.5],"stutter":[[1.0,0.3]],"glitch":[[0,0.3]],"neg":[1.5],"black":[[1.7,1.8]],"dim":[[1.2,1.4,0.15]],"labels":[{"text":"140 KG","at":0,"until":2}]}')
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "fast.py"), src, f"{d}/fast.mp4", spec], check=True)
    assert count(f"{d}/fast.mp4") == N; print("ok fast cuts")
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "fast.py"), src, f"{d}/fast.jpg", spec, "0.1,0.5,1.1,1.5"], check=True)
    ct = f"{d}/text.json"; open(ct, "w").write('{"lines":["Bro to Bro,","click all the buttons."],"y":0.2,"size":60}')
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "captiontext.py"), src, f"{d}/text.mp4", ct], check=True)
    assert count(f"{d}/text.mp4") == N; print("ok text block")
    os.makedirs(os.path.join(ROOT, "config"), exist_ok=True); cfg = os.path.join(ROOT, "config", "style-menu.json"); had = os.path.exists(cfg)
    if not had:
        open(cfg, "w").write('{"title":"Test","tiles":[{"n":1,"name":"Punch","status":"ready","src":"%s","t":0.5},{"n":2,"name":"Stills","status":"built","img":"%s","cell":[0,0,4,1]}]}' % (f"{d}/fast.mp4", f"{d}/fast.jpg"))
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "menu.py"), f"{d}/menu.jpg"], check=True); os.remove(cfg)
        assert cv2.imread(f"{d}/menu.jpg") is not None; print("ok style menu")
    photo = os.environ.get("GVS_TEST_PHOTO")
    if photo:
        cutout.people(d, [photo]); n = os.path.splitext(os.path.basename(photo))[0]
        a = cv2.imread(f"{d}/{n}_1.png", 0); assert a is not None and .03 < (a > 127).mean() < .9, "person not found"; print("ok person cutout", round(float((a > 127).mean()), 2))
print("EFFECTS PASSED")
