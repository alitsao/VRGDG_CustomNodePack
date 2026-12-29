"""Reads every scene's video prompt and reports what went wrong before.  check_prompts.py WORK [N ...]

FIX lines must be fixed before rendering. LOOK lines need a second look and may be fine.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project, scenes
from timing import norm, scene_voice, scene_words

SECTIONS = ["subject_definitions:", "summary:", "retention_analysis:", "detailed_description:", "overall_soundscape:", "non_diegetic_music:"]
CUE = re.compile(r"from ([\d.]+) s to (?:([\d.]+) s|the end of the shot)[^<]*<d>\[([^\]]*)\]\s*(.*?)</d>", re.S)
SHOT = re.compile(r"\[Shot (\d+)\] (\d\d):(\d\d\.\d{3})\.")
LOOK = [
    (r"\b(no|not|never|none|nobody|nothing|without|don't|doesn't|isn't|can't)\b", "negative wording: say what IS there"),
    (r"\b(fade|fades|fading|dissolve)\b", "fades are added by the user afterwards"),
    (r"mouth (opens|open|wide)|open-mouthed|\bjaw\b", "mouth-opening words: use 'her mouth moving in sync with the vocals'"),
    (r"\b(blazing|burning|fiery|sparkling) (\w+ )?eyes|fire in (her|his) eyes", "figurative eye words get drawn literally"),
    (r"\b(giggl|laugh)\w*", "laughing words often look fake while singing"),
    (r"\b(confetti|glitter|petals|feathers)\b", "small thrown or falling pieces look bad in motion (lying still is fine)"),
    (r"\b(wet|sweat|sweaty|dripping)\b", "wet words make a greasy face"),
    (r"\b(reflection|mirror|reflected)\b", "reflections can show a camera person or a wrong double"),
]


def check(work, p, s):
    n, d = s["n"], s["end"] - s["start"]
    path = f"{work}/video_prompts/s{n:02d}_v{s['v']}.txt"
    if not os.path.isfile(path):
        return [f"FIX  missing {path}"]
    t, out = open(path, encoding="utf-8").read(), []
    pos = [t.find(x) for x in SECTIONS]
    if -1 in pos or pos != sorted(pos):
        return [f"FIX  the six sections must all be there in this order: {' '.join(SECTIONS)}"]
    nref = len(p.get("refs", [])) + len(s.get("props", []))
    for i in range(1, nref + 1):
        if f"<Picture {i}>" not in t[:pos[1]]:
            out.append(f"FIX  <Picture {i}> is not described in subject_definitions")
    for i in sorted({int(x) for x in re.findall(r"<Picture (\d+)>", t)}):
        if i > nref:
            out.append(f"FIX  <Picture {i}> has no reference file")
    if "The supplied opening is" not in t[:pos[1]]:
        out.append("FIX  subject_definitions must end with 'The supplied opening is ...' (what the start frame shows)")
    body = t[pos[3]:pos[4]]
    shots = [(int(m[1]), int(m[2]) * 60 + float(m[3]), m.start()) for m in SHOT.finditer(body)]
    if not shots or shots[0][1] != 0 or [x[0] for x in shots] != list(range(1, len(shots) + 1)):
        return out + ["FIX  shots must be '[Shot 1] 00:00.000.', '[Shot 2] 00:0S.mmm.' ..."]
    if len(shots) > 3:
        out.append("FIX  at most 3 shots in a scene of about 10 s")
    times = [x[1] for x in shots] + [d]
    words, voice = scene_words(work, s), scene_voice(work, s)
    for a, b in s.get("mute", []):
        voice = [x for v0, v1 in voice for x in ([v0, min(v1, a)], [max(v0, b), v1]) if x[1] - x[0] > 0.1]
    if any(b - a < 1.8 for a, b in zip(times, times[1:])):
        out.append("LOOK a shot is shorter than 1.8 s")
    said, covered = [], []
    for k, (num, at, i) in enumerate(shots):
        txt = body[i:shots[k + 1][2] if k + 1 < len(shots) else len(body)]
        if k == 0 and "Begin exactly from the supplied opening." not in txt:
            out.append("FIX  shot 1 must start with 'Begin exactly from the supplied opening.'")
        if k and "HARD CUT" not in txt[:60]:
            out.append(f"FIX  shot {num} must start with 'HARD CUT to ...'")
        if k and any(w["start"] + 0.04 < at < w["end"] - 0.04 for w in words):
            out.append(f"FIX  the cut to shot {num} at {at:.2f} falls inside a sung word")
        cs = CUE.findall(txt)
        if txt.count("<d>") != len(cs):
            out.append(f"FIX  shot {num}: every lyric must read 'from X s to Y s, <d>[English, feeling, singing] words</d>'")
        if cs and "mouth moving in sync with the vocals" not in txt and "continue" not in txt:
            out.append(f"FIX  shot {num}: singing needs 'sings with passion in full voice, her mouth moving in sync with the vocals'")
        for a, b, _, w in cs:
            a, b = float(a), float(b or times[k + 1])
            said += [norm(x) for x in re.sub(r"<[^>]+>", "", w).split() if norm(x)]
            covered.append((a, b))
            if a < at - 0.3 or (k + 1 < len(shots) and b > times[k + 1] + 0.1):
                out.append(f"FIX  shot {num}: the lyric at {a}-{b} s is outside the shot ({at:.2f}-{times[k + 1]:.2f})")
            if '"' in w or "\u201c" in w:
                out.append(f"FIX  shot {num}: no quote marks around lyrics")
        if k and re.search(r"\b(door|lid|drawer|curtain|gate)\b[^.]*\bopen|\bopen\w*\b[^.]*\b(door|lid|drawer|curtain|gate)\b", txt):
            out.append(f"LOOK shot {num}: something that opens, after a cut. H3 starts it shut: let it open in shot 1, then show it open and still")
        seen = [(max(a, at), min(b, times[k + 1])) for a, b in voice if b > at + 0.2 and a < times[k + 1] - 0.2]
        if seen and not cs:
            out.append(f"LOOK shot {num}: the voice sounds at {[(round(a, 2), round(b, 2)) for a, b in seen]} and nobody sings. Hide the mouth, or \"mute\" it")
    want = [norm(w["text"]) for w in words if norm(w["text"])]
    if said != want:
        out.append(f"LOOK the lyrics in the prompt differ from the sung words (an extra line for a held note is fine)\n        sung:   {' '.join(want)}\n        prompt: {' '.join(said)}")
    for a, b in voice if covered else []:
        left = [(a, b)]
        for c, e in covered:
            left = [x for v0, v1 in left for x in ((v0, min(v1, c)), (max(v0, e), v1)) if x[1] > x[0]]
        out += [f"LOOK the voice still sounds from {v0:.2f} to {v1:.2f} s outside every lyric line: a held note? Let the singing go on to its end"
                for v0, v1 in left if v1 - v0 > 0.9]
    plain = re.sub(r"<d>.*?</d>", " ", t[pos[1]:], flags=re.S)
    for rx, why in LOOK:
        hit = sorted({m.group(0).lower() for m in re.finditer(rx, plain, re.I)})
        if hit:
            out.append(f"LOOK {hit}: {why}")
    return out


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    work = os.path.abspath(sys.argv[1]).replace("\\", "/")
    p, only, bad = project(work), {int(x) for x in sys.argv[2:]}, 0
    for s in scenes(work):
        if only and s["n"] not in only:
            continue
        r = check(work, p, s)
        bad += sum(x.startswith("FIX") for x in r)
        print(f"scene {s['n']} v{s['v']}:", "" if r else "ok")
        for x in r:
            print("  ", x)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
