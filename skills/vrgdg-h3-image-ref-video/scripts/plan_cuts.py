"""Cut the song into scenes at gaps between sung lines.

usage: plan_cuts.py WORK SONG_SECONDS [--min 8] [--max 10] [--target 9]
reads WORK/cues.json, writes WORK/plan.json "scenes": [{"n","start","end","lyrics","cues"}] (keeps other plan keys).
Cuts land in the middle of a gap between lines (snapped to 1/24 s); the intro and the outro become their own scenes
when long enough. Review the printout; edit plan.json by hand if a cut splits a sentence badly.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_plan, plan_path, save_plan  # noqa: E402


def snap(t):
    return round(t * 24) / 24


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("song_seconds", type=float)
    ap.add_argument("--min", type=float, default=8.0)
    ap.add_argument("--max", type=float, default=10.0)
    ap.add_argument("--target", type=float, default=9.0)
    a = ap.parse_args()
    cues = [c for c in json.load(open(os.path.join(a.work, "cues.json"), encoding="utf-8")) if c["start"] is not None]
    cues.sort(key=lambda c: c["start"])
    cand = [snap((x["end"] + min(y["start"], x["end"] + 0.6)) / 2) if y["start"] - x["end"] > 0.05 else snap(y["start"])
            for x, y in zip(cues, cues[1:])]
    cand.append(snap(cues[0]["start"] - 0.15)) if cues[0]["start"] > a.min * 0.6 else None
    cand = sorted(set(cand))
    end = a.song_seconds
    cuts = [0.0]
    while end - cuts[-1] > a.max + 0.5:
        opts = [c for c in cand if a.min <= c - cuts[-1] <= a.max] or \
               [c for c in cand if a.min - 2 <= c - cuts[-1] <= a.max + 2] or [cuts[-1] + a.target]
        cuts.append(min(opts, key=lambda c: abs(c - cuts[-1] - a.target)))
    if end - cuts[-1] < 4.0 and len(cuts) > 1:
        cuts.pop()  # fold a short tail into the previous scene
    cuts.append(end)
    plan = load_plan(a.work) if os.path.exists(plan_path(a.work)) else {}
    scenes = []
    for n, (s, e) in enumerate(zip(cuts, cuts[1:]), 1):
        inside = [c for c in cues if s <= c["start"] < e]
        scenes.append({"n": n, "start": round(s, 4), "end": round(e, 4), "lyrics": " / ".join(c["text"] for c in inside),
                       "cues": [[round(c["start"] - s, 2), round(c["end"] - s, 2), c["text"]] for c in inside]})
        print(f"S{n:02d} {s:7.2f}-{e:7.2f} {e - s:5.2f}s | {scenes[-1]['lyrics'][:110]}")
    plan["scenes"] = scenes
    save_plan(a.work, plan)


if __name__ == "__main__":
    main()
