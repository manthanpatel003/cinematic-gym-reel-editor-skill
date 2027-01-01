"""Install on macOS, Windows or Linux: python install.py. Later updates: python install.py --update"""
import datetime, os, shutil, subprocess, sys, venv

HERE = os.path.dirname(os.path.abspath(__file__)); HOME = os.path.expanduser("~")
STUDIO = os.path.join(HOME, "Movies", "GymVideoStudio"); SKILLS = os.path.join(HOME, ".claude", "skills")
PAIRS = [(os.path.join(HERE, "studio"), STUDIO)] + [(os.path.join(HERE, "skills", n), os.path.join(SKILLS, n)) for n in ("gym-video-editor", "instagram-insights")]
KEEP = {"profile.json", "data.md"}  # your own settings and numbers


def main():
    update = "--update" in sys.argv[1:]
    if sys.version_info < (3, 12):
        sys.exit("Python 3.12 or newer is needed; 3.13 is tested")
    there = [t for _, t in PAIRS if os.path.exists(t)]
    if there and not update:
        sys.exit("Already installed, nothing changed:\n  " + "\n  ".join(there) + "\nRun again with --update to replace it.")
    backup = os.path.join(STUDIO, "backup", datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    for src, dst in PAIRS:
        for r, _, fs in os.walk(src):
            if "__pycache__" in r:
                continue
            for f in fs:
                a = os.path.join(r, f); rel = os.path.relpath(a, src); b = os.path.join(dst, rel)
                if os.path.exists(b):
                    if f in KEEP:
                        continue
                    o = os.path.join(backup, os.path.basename(dst), rel); os.makedirs(os.path.dirname(o), exist_ok=True); shutil.copy2(b, o)
                os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(a, b)
    env = os.path.join(STUDIO, ".venv"); py = os.path.join(env, *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
    if not os.path.exists(py):
        venv.create(env, with_pip=True)
    subprocess.run([py, "-m", "pip", "install", "-q", "-r", os.path.join(STUDIO, "requirements.txt")], check=True)
    if os.name != "nt":
        os.chmod(os.path.join(STUDIO, "gvs"), 0o755)
    sys.exit(subprocess.run([py, os.path.join(STUDIO, "scripts", "studio.py"), "doctor"], env={**os.environ, "PYTHONUTF8": "1"}).returncode)


if __name__ == "__main__":
    main()
