"""Paths, engine lookup and small helpers shared by the studio scripts."""
import glob, json, os, re, subprocess, sys  # re-exported

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VID = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".3gp")


def engine():
    env = os.environ.get("VIDEO_STUDIO_CORE")
    pats = [env] if env else [
        os.path.expanduser("~/.claude/plugins/cache/claude-video-editing-skills/video-studio/*/skills/video-studio-core"),
        os.path.expanduser("~/.claude/skills/video-studio-core")]
    hits = [h for p in pats for h in glob.glob(p) if os.path.isdir(os.path.join(h, "scripts"))]
    if not hits:
        sys.exit("video-studio-core not found: install the video-studio plugin first")
    ver = lambda p: [int(x) for x in re.findall(r"\d+", p.replace("\\", "/").split("video-studio/")[-1])[:3]]
    return os.path.join(max(hits, key=ver), "scripts")


ENGINE = engine()
sys.path.append(ENGINE)


def path(*p, mk=False):
    full = os.path.join(ROOT, *p)
    if mk:
        os.makedirs(full, exist_ok=True)
    return full


def load(p, default=None):
    if not os.path.exists(p):
        if default is None:
            sys.exit(f"missing {p}")
        return default
    with open(p) as f:
        return json.load(f)


def save(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(data, f, indent=2, default=float)


def report(project, name):
    return path("reports", project, mk=True) + "/" + name


def h264(bitrate):
    """Video chip on a Mac, software everywhere else."""
    return ["-c:v", "h264_videotoolbox", "-b:v", bitrate] if sys.platform == "darwin" else ["-c:v", "libx264", "-preset", "veryfast", "-b:v", bitrate]


def ff(args, **kw):
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, args)], capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError(f"ffmpeg failed: {' '.join(map(str, args))[:600]}\n{r.stderr[-1500:]}")
    return r


def ffout(args):
    return subprocess.run(["ffmpeg", "-hide_banner", *map(str, args)], capture_output=True, text=True).stderr


def profile():
    return load(path("config", "profile.json"))


def clean_name(s):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", s):
        sys.exit("project name: letters, digits, - and _ only")
    return s
