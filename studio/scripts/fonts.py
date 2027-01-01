"""Find a font by path or name on any system, with close replacements when it is missing."""
import functools, os
from PIL import ImageFont

DIRS = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"), os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts"),
        "/System/Library/Fonts", "/Library/Fonts", os.path.expanduser("~/Library/Fonts"),
        "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.local/share/fonts"), os.path.expanduser("~/.fonts")]
HEAVY = ["Impact.ttf", "Anton-Regular.ttf", "BebasNeue-Regular.ttf", "LiberationSansNarrow-Bold.ttf", "DejaVuSansCondensed-Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "arialbd.ttf"]
SERIF = ["NewYork.ttf", "georgia.ttf", "times.ttf", "DejaVuSerif.ttf", "LiberationSerif-Regular.ttf", "NotoSerif-Regular.ttf"]
PLAIN = ["HelveticaNeue.ttc", "Helvetica.ttc", "arial.ttf", "segoeui.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf", "NotoSans-Regular.ttf"]


@functools.lru_cache(None)
def installed():
    return {f.lower(): os.path.join(r, f) for d in DIRS if os.path.isdir(d) for r, _, fs in os.walk(d) for f in fs if f.lower().endswith((".ttf", ".ttc", ".otf"))}


@functools.lru_cache(None)
def find(name):
    if os.path.isfile(name):
        return name, True
    base = name.replace("\\", "/").split("/")[-1].lower(); have = installed()
    if base in have:
        return have[base], True
    group = SERIF if any(k in base for k in ("newyork", "didot", "georgia", "times", "serif")) else PLAIN if any(k in base for k in ("helvetica", "arial", "segoe")) else HEAVY
    for f in group + HEAVY + PLAIN:
        if f.lower() in have:
            print(f"font {base} not found, using {f}"); return have[f.lower()], False
    return None, False


def font(name, size, index=0):
    f, same = find(name)
    return ImageFont.truetype(f, size, index=index if same else 0) if f else ImageFont.load_default(size)
