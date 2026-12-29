"""Song evidence log. Reel counts are saved with the date, so 'rising' comes from two real counts, never a guess."""
import datetime as dt
from common import *

F = path("research", mk=True) + "/audio-log.json"


def db():
    return load(F) if os.path.exists(F) else {"songs": []}


def num(s):
    s = str(s).strip().upper().replace(",", ""); k = {"K": 1e3, "M": 1e6}.get(s[-1], 1)
    return int(float(s[:-1] if k > 1 else s) * k)


def add(link, title, artist, count, date=None, fit="", note="", recent=None):
    if not re.match(r"https://www\.instagram\.com/reels/audio/\d+/", link):
        sys.exit("need the Instagram audio link: https://www.instagram.com/reels/audio/ID/")
    date = date or dt.date.today().isoformat(); d = db()
    s = next((x for x in d["songs"] if x["link"] == link), None)
    if s is None:
        s = {"link": link, "title": title, "artist": artist, "counts": []}; d["songs"].append(s)
    s["counts"] = [c for c in s["counts"] if c["date"] != date] + [{"date": date, "reels": num(count)}]
    s["counts"].sort(key=lambda c: c["date"])
    if fit: s["fit"] = fit
    if note: s["note"] = note
    if recent is not None: s["recent"] = {"date": date, "top_reels_last_14_days": recent}
    save(F, d)


def trend(s):
    """New reels per day between the two latest counts."""
    c = s["counts"]
    if len(c) < 2:
        return None, "one count only, cannot tell yet"
    a, b = c[-2], c[-1]; days = (dt.date.fromisoformat(b["date"]) - dt.date.fromisoformat(a["date"])).days or 1
    r = (b["reels"] - a["reels"]) / days; p = r / max(a["reels"], 1) * 100
    return p, f"{'rising' if p >= 1 else 'flat'}: {r:+,.0f} reels a day ({p:+.1f} %), {a['date']} to {b['date']}"


def crowd(n):
    return "very crowded" if n >= 1e6 else "crowded" if n >= 2e5 else "busy" if n >= 5e4 else "open" if n >= 3e3 else "very small"


def table():
    today = dt.date.today()
    for s in sorted(db()["songs"], key=lambda s: -(trend(s)[0] or 0)):
        c = s["counts"][-1]; age = (today - dt.date.fromisoformat(c["date"])).days
        r = s.get("recent"); print(f"{s['title']} - {s['artist']}: {c['reels']:,} reels on {c['date']} ({crowd(c['reels'])})" + (f"; {r['top_reels_last_14_days']} of its 12 top reels were under 14 days old" if r else "") +
                                  f"; {trend(s)[1]}" + ("; TOO OLD, recount before using" if age > 7 else "") + f"\n   {s['link']}  {s.get('fit', '')}")
