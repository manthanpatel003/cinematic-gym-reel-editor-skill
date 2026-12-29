"""Learn from past successful edits and feedback; suggestions are stored, never applied silently."""
import datetime
import numpy as np
from common import *


def learn(video):
    import scenes as SC, color as C, audio_chain as A
    from beats import track
    s = SC.detect(video)
    ln = [x["end"] - x["start"] for x in s["scenes"]]
    st = C.analyze(video, 12, path("working", "scenes", mk=True))
    fr = C.sample_frames(video, 12)
    d = {"file": os.path.basename(video), "date": str(datetime.date.today()), "duration": round(s["duration"], 1), "shots": len(ln),
         "median_shot_s": round(float(np.median(ln)), 2), "luma": round(float(fr.mean()), 3), "contrast_p95_p5": round(float(np.percentile(fr, 95) - np.percentile(fr, 5)), 3),
         "chroma": round(float((fr.max(-1) - fr.min(-1)).mean()), 3), "wb_confidence": st.get("wb_confidence")}
    try:
        d["lufs"], d["bpm"] = A.measure(video)["I"], track(video)["bpm"]
    except (Exception, SystemExit):
        pass
    p = profile()
    p["learned"] = [x for x in p["learned"] if x["file"] != d["file"]] + [d]
    n = np.median([x["median_shot_s"] for x in p["learned"]])
    p["suggestion"] = {"from_edits": len(p["learned"]), "style": "aggressive-gym" if n < 1.1 else "premium-fitness" if n < 2.2 else "slow-motion",
                       "median_shot_s": round(float(n), 2), "duration": round(float(np.median([x["duration"] for x in p["learned"]])), 1)}
    save(path("config", "profile.json"), p)
    print(json.dumps({"measured": d, "suggestion": p["suggestion"]}, indent=2))


def feedback(project, text):
    p = profile()
    p["feedback"].append({"project": project, "date": str(datetime.date.today()), "note": text})
    save(path("config", "profile.json"), p)
    print("saved")
