"""Publishing package: checks reports/NAME/package.json and writes it as one readable page. Never publishes."""
from common import *

STALE = ("no pain no gain", "beast mode", "rise and grind", "hustle", "trust the process", "sky is the limit", "never give up", "unleash", "level up", "consistency is key", "stay hard")
NEED = {"hooks": 10, "captions": 5, "songs": 3}


def check(p):
    e = [f"{k}: need {n}, have {len(p.get(k, []))}" for k, n in NEED.items() if len(p.get(k, [])) < n]
    e += [f"missing {k}" for k in ("best", "on_screen", "pinned_comment", "hashtags", "posting_time", "grade", "why", "sfx", "share_reason") if not p.get(k)]
    txt = json.dumps([p.get("hooks"), p.get("captions"), p.get("on_screen")], ensure_ascii=False).lower()
    e += [f"stale phrase: {s}" for s in STALE if s in txt]
    if len(p.get("hashtags", [])) > 5: e.append("more than 5 hashtags")
    e += [f"song without link, date or reel count: {s.get('title')}" for s in p.get("songs", []) if not all(s.get(k) for k in ("link", "checked", "reels"))]
    e += [f"number in text needs a source in facts: {n}" for n in set(re.findall(r"\d+\s?kg", txt)) if n not in " ".join(p.get("facts", [])).lower()]
    return e


def package(project):
    p = load(report(project, "package.json")); e = check(p)
    if e:
        sys.exit("package not ready:\n- " + "\n- ".join(e))
    b = p["best"]; c = {x["style"]: x for x in p["captions"]}[b["caption"]]
    L = [f"# Publishing package: {p['title']}", "", "Nothing here is posted. You approve and post.", "", "## Best combination", "",
         f"- **Video:** `{p['video']}`", f"- **On screen:** {b['hook']}", f"- **Song:** {b['song']}", f"- **Post:** {p['posting_time']}", f"- **Colour:** {p['grade']}", "", "**Caption**", "", "```", c["text"], "", " ".join(p["hashtags"]), "```", "",
         f"**Pinned comment:** {p['pinned_comment']}", "", f"**Why:** {p['why']}", "", f"**Why someone would share it:** {p['share_reason']}", "", "## Songs", ""]
    L += [f"{i}. [{s['title']} - {s['artist']}]({s['link']}): {s['reels']} reels on {s['checked']}. {s['how']}" for i, s in enumerate(p["songs"], 1)]
    L += ["", "## On-screen text", "", *[f"- {t}" for t in p["on_screen"]], "", "## Sound effects", "", p["sfx"], "", "## 10 hooks", "", *[f"{i}. {h}" for i, h in enumerate(p["hooks"], 1)], "", "## 5 captions", ""]
    for x in p["captions"]:
        L += [f"**{x['style']}**", "", "```", x["text"], "```", ""]
    q = report(project, f"qc_v{p['version']:02d}.json")
    L += ["## Quality check", "", p.get("qc", "") or (f"See `{q}`" if os.path.exists(q) else "Not run"), "", "## To check before posting", "", *[f"- {t}" for t in p.get("before_posting", [])]]
    o = report(project, "publishing-package.md"); open(o, "w").write("\n".join(L) + "\n"); print(o)
