"""Gym Video Studio command line. Run `gvs -h`."""
import argparse, shutil, subprocess
from common import *


def doctor():
    import importlib
    ok = True
    def line(n, good, hint=""):
        nonlocal ok; ok &= bool(good); print(f"[{'ok' if good else 'MISSING'}] {n}" + (f"  {hint}" if not good else ""))
    line("video-studio engine: " + ENGINE, True)
    for t in ("ffmpeg", "ffprobe"):
        line(t, shutil.which(t), {"darwin": "brew install ffmpeg", "win32": "winget install Gyan.FFmpeg, then open a new terminal"}.get(sys.platform, "sudo apt install ffmpeg"))
    for m in ("numpy", "scipy", "cv2", "PIL", "librosa", "scenedetect", "mediapipe"):
        try:
            importlib.import_module(m); line(m, True)
        except Exception as e:
            line(m, False, str(e))
    fl = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    for f in ("lut3d", "xfade", "zoompan", "minterpolate", "hqdn3d", "alimiter", "ebur128"):
        line("filter " + f, f" {f} " in fl)
    print("[info] HDR clips:", "supported by zscale" if " zscale " in fl else "not supported by this FFmpeg build; SDR footage only")
    line("pose model", os.path.exists(path("config", "models", "pose_landmarker_lite.task")), "optional: motion-only rep detection is used")
    import cutout, fonts
    print("[info] cutouts:", "Apple Vision" if cutout.backend() == "vision" else "MediaPipe (body only; on a Mac, xcode-select --install gives finer ones)")
    f, same = fonts.find("Impact.ttf"); print("[info] big-word font:", f or "none found", "" if same else "(install Impact or Anton for the intended look)")
    free = shutil.disk_usage(ROOT).free / 1e9
    line(f"disk space {free:.0f} GB free", free > 8, "free at least 8 GB")
    return ok


def main():
    ap = argparse.ArgumentParser(prog="gvs"); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor"); sub.add_parser("selftest")
    for n in ("ingest", "analyze", "grade-test", "draft", "build", "qc", "review", "approve", "feedback", "clean"):
        p = sub.add_parser(n); p.add_argument("project", type=clean_name)
        if n == "ingest": p.add_argument("sources", nargs="*")
        if n == "draft":
            p.add_argument("--style", default="auto", choices=["auto", *load(path("config", "styles.json"))]); p.add_argument("--duration", type=float)
            p.add_argument("--music"); p.add_argument("--start", type=float); p.add_argument("--bpm", type=float); p.add_argument("--instagram")
            p.add_argument("--wide", action="store_true"); p.add_argument("--sfx", action="store_true"); p.add_argument("--mask-flash", action="store_true")
        if n == "build": p.add_argument("--fast", action="store_true", help="skip optical-flow slow motion for a quick look")
        if n in ("qc", "review", "approve"): p.add_argument("--version", type=int)
        if n == "review": p.add_argument("--notes", required=True)
        if n == "feedback": p.add_argument("text")
    p = sub.add_parser("strip", help="timed frames: CLIP:START:SECONDS:FPS ..."); p.add_argument("project", type=clean_name); p.add_argument("specs", nargs="+")
    sub.add_parser("preview", help="graded stills of every planned shot").add_argument("project", type=clean_name)
    p = sub.add_parser("flashes", help="frames around every mask flash"); p.add_argument("project", type=clean_name); p.add_argument("--version", type=int)
    p = sub.add_parser("compare", help="colour looks side by side on this footage"); p.add_argument("project", type=clean_name); p.add_argument("--looks", nargs="+"); p.add_argument("--shots", type=int, default=4); p.add_argument("--clips", action="store_true")
    p = sub.add_parser("reel", help="save a reel's Instagram numbers"); p.add_argument("name"); p.add_argument("--posted", required=True); p.add_argument("--numbers", nargs="*", default=[]); p.add_argument("--checked"); p.add_argument("--traits", nargs="*", default=[])
    sub.add_parser("history", help="rebuild reports/reel-performance-history.md")
    p = sub.add_parser("song", help="save a dated reel count for a song"); p.add_argument("link"); p.add_argument("title"); p.add_argument("artist"); p.add_argument("count"); p.add_argument("--date"); p.add_argument("--fit", default="")
    sub.add_parser("songs", help="songs with evidence, fastest growing first"); sub.add_parser("package", help="check and write the publishing package").add_argument("project", type=clean_name)
    for n in ("music", "learn"):
        sub.add_parser(n).add_argument("file")
    a = ap.parse_args()
    if a.cmd == "doctor": sys.exit(0 if doctor() else 1)
    if a.cmd == "selftest": import selftest; sys.exit(selftest.main())
    if a.cmd == "ingest": from ingest import ingest; ingest(a.project, a.sources)
    if a.cmd == "analyze": from analyze import analyze; analyze(a.project)
    if a.cmd == "grade-test": from grade import test_sheet; test_sheet(a.project)
    if a.cmd == "draft": from edit import draft; draft(a.project, a.style, a.duration, a.music and os.path.abspath(a.music), a.start, a.bpm, a.instagram, a.wide, a.sfx, a.mask_flash)
    if a.cmd == "build": from build import build; build(a.project, a.fast)
    if a.cmd == "qc": from checks import qc; sys.exit(1 if qc(a.project, a.version)["fails"] else 0)
    if a.cmd == "review": from checks import review; review(a.project, a.notes, a.version)
    if a.cmd == "approve": from build import approve; approve(a.project, a.version)
    if a.cmd == "feedback": from learn import feedback; feedback(a.project, a.text)
    if a.cmd == "learn": from learn import learn; learn(os.path.abspath(a.file))
    if a.cmd == "reel":
        import insights as I
        kv = {k: float(v) if "." in v else int(v) for k, v in (x.split("=", 1) for x in a.numbers)}
        if kv: kv["checked"] = a.checked or __import__("datetime").date.today().isoformat()
        I.add(a.name, a.posted, kv, dict(x.split("=", 1) for x in a.traits))
    if a.cmd == "history": from insights import history; history()
    if a.cmd == "song": from audio import add; add(a.link, a.title, a.artist, a.count, a.date, a.fit)
    if a.cmd == "songs": from audio import table; table()
    if a.cmd == "package": from package import package; package(a.project)
    if a.cmd == "compare": from compare import sheet; sheet(a.project, a.looks, a.shots, a.clips)
    if a.cmd == "strip": from look import strip; strip(a.project, a.specs)
    if a.cmd == "preview": from look import preview; preview(a.project)
    if a.cmd == "flashes": from look import flashes; flashes(a.project, a.version)
    if a.cmd == "music":
        from sound import analyze_music
        m = analyze_music(os.path.abspath(a.file)); print(json.dumps({"bpm": m["bpm"], "duration": m["duration"], "drops": m["drops"], "first_downbeats": m["downbeats"][:6]}, indent=2))
    if a.cmd == "clean":
        d = path("working", "scenes", a.project, "build")
        shutil.rmtree(d, ignore_errors=True); print("removed render cache", d)


if __name__ == "__main__":
    main()
