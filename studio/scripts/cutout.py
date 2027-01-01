"""Person and subject cutouts: Apple Vision on a Mac with Xcode tools, MediaPipe everywhere else."""
import os, shutil, subprocess, sys
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "config", "models", "pose_landmarker_lite.task")
_lm = None


def backend():
    b = os.environ.get("GVS_CUTOUT")
    if b in ("vision", "mediapipe"):
        return b
    ready = all(os.path.exists(os.path.join(HERE, "..", "bin", t)) for t in ("personmask", "subjectmask"))
    return "vision" if sys.platform == "darwin" and (ready or shutil.which("swiftc")) else "mediapipe"


def vision(tool, out, files):
    b = os.path.join(HERE, "..", "bin", tool)
    if not os.path.exists(b):
        os.makedirs(os.path.dirname(b), exist_ok=True)
        subprocess.run(["swiftc", "-O", os.path.join(HERE, tool + ".swift"), "-o", b], check=True)
    subprocess.run([b, out, *files], check=True, capture_output=True)


def poses(out, files):
    """One mask per person. The model's mask is small, so its edge is pulled onto the edges in the picture."""
    global _lm
    import mediapipe as mp
    from mediapipe.tasks import python as P
    from mediapipe.tasks.python import vision as V
    if _lm is None:
        with open(MODEL, "rb") as f:
            _lm = V.PoseLandmarker.create_from_options(V.PoseLandmarkerOptions(base_options=P.BaseOptions(model_asset_buffer=f.read()), num_poses=4, output_segmentation_masks=True))
    for p in files:
        bgr = cv2.imread(p); h, w = bgr.shape[:2]
        r = _lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
        g = bgr.astype(np.float32) / 255
        for i, m in enumerate(r.segmentation_masks or []):
            m = cv2.resize(np.squeeze(m.numpy_view()).astype(np.float32), (w, h))
            m = cv2.ximgproc.guidedFilter(g, m, max(2, w // 90), 1e-3)
            cv2.imwrite(os.path.join(out, f"{os.path.splitext(os.path.basename(p))[0]}_{i + 1}.png"), (np.clip(m, 0, 1) * 255).astype(np.uint8))


def people(out, files):
    vision("personmask", out, files) if backend() == "vision" else poses(out, files)


def subjects(out, files):
    """Body plus what it holds. MediaPipe sees the body only, so words pass in front of the weights there."""
    vision("subjectmask", out, files) if backend() == "vision" else poses(out, files)
