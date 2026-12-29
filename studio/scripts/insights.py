"""Reel numbers: one JSON record per reel, rates with stated denominators, readable history. Missing stays missing."""
from common import *

F = path("reports", mk=True) + "/reels.json"
KEYS = ("views", "viewers", "non_followers_pct", "likes", "comments", "saves", "shares", "follows", "length_s", "avg_watch_s")


def db():
    return load(F) if os.path.exists(F) else {"account": "your_account", "reels": []}


def rates(r):
    """Per viewer. None when either side was not collected."""
    def d(k, base="viewers"):
        a, b = r.get(k), r.get(base)
        return None if a is None or not b else a / b * 100
    parts = [r.get(k) for k in ("likes", "comments", "saves", "shares")]
    eng = None if None in parts or not r.get("viewers") else sum(parts) / r["viewers"] * 100
    nf = None if r.get("non_followers_pct") is None or r.get("views") is None else r["views"] * r["non_followers_pct"] / 100
    return {"engagement": eng, "shares": d("shares"), "saves": d("saves"), "follows": d("follows"), "new_people_views": nf,
            "watched": None if not r.get("avg_watch_s") or not r.get("length_s") else r["avg_watch_s"] / r["length_s"] * 100}


def add(name, date, kv, traits):
    """Add a dated snapshot; earlier snapshots of the same reel are kept."""
    d = db(); r = next((x for x in d["reels"] if x["name"] == name), None)
    if r is None:
        r = {"name": name, "posted": date, "traits": {}, "snapshots": []}; d["reels"].append(r)
    if traits:
        r["traits"].update(traits)
    bad = set(kv) - set(KEYS) - {"checked"}
    if bad:
        sys.exit(f"unknown number {sorted(bad)}; use {KEYS}")
    if kv:
        r["snapshots"].append(kv)
    save(F, d); history()


def f(v, s=""):
    return "not collected" if v is None else (f"{v:.2f}{s}" if isinstance(v, float) else f"{v:,}{s}")


def history():
    d = db(); L = ["# Reel performance history", "", f"Account: {d['account']}. Rates are per viewer (Instagram's \"Viewers\"). Engagement = likes + comments + saves + shares.", "",
                   "| Reel | Posted | Checked | Length | Views | Viewers | New-people views | Engagement | Shares | Saves | Follows |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = sorted(d["reels"], key=lambda r: r["posted"], reverse=True)
    for r in rows:
        if not r["snapshots"]:
            L.append(f"| {r['name']} | {r['posted']} | waiting for numbers |" + " |" * 8); continue
        s = r["snapshots"][-1]; q = rates(s)
        L.append(f"| {r['name']} | {r['posted']} | {s.get('checked', '?')} | {f(s.get('length_s'), ' s')} | {f(s.get('views'))} | {f(s.get('viewers'))} | " +
                 (f"{q['new_people_views']:,.0f}" if q["new_people_views"] is not None else "not collected") + " | " + " | ".join(f(q[k], " %") for k in ("engagement", "shares", "saves", "follows")) + " |")
    L += ["", "## What was in each reel", ""]
    for r in rows:
        L.append(f"- **{r['name']}**: " + ("; ".join(f"{k}: {v}" for k, v in r["traits"].items()) or "not recorded"))
    L += ["", "## Rule for reading this", "", "One reel is one data point. Call something a pattern only when at least 3 comparable reels agree and nothing else changed with it. Below that, call it a guess to test."]
    open(path("reports") + "/reel-performance-history.md", "w").write("\n".join(L) + "\n")
    print(path("reports") + "/reel-performance-history.md")
