"""CapCut FX markers (SRT) from the song's stems: big / medium hits and every beat, the a natural-light example method.

usage: hit_markers.py WORK [--big N] [--medium N] [--bpm 90]

Reads WORK/stems/{drums,bass,other}.wav (VRGDG stem split; vocals are not used for hits), WORK/audio/SONG.wav,
WORK/plan.json (scene cuts) and WORK/lyrics.txt + WORK/words_full.json (or scribe_words.json) for section starts.
project.json may hold "sections": {"CHORUS 1": 52.3, ...} to override the automatic section starts.

Writes to output/<builder_project>/FX Markers:
  <Title>_HITS.srt       big + medium hits (label = size, stems, FX idea, scene / cut, section start)
  <Title>_BIG_HITS.srt   big hits only
  <Title>_BEATS.srt      every beat: "BAR n . 1", ". 2", ...
  <Title>_HITS.csv       the hits with time, size, stems, strength, scene
  <Title>_hits_click_check.wav  the song with a click on every hit (high = big, low = medium) to check by ear
In CapCut: import an SRT as captions, its blocks sit exactly on the hits; add the FX there, then delete the captions.
"""
import csv
import json
import os
import re
import sys

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import find_peaks

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

WORK = os.path.abspath(sys.argv[1])
CFG = config.load(WORK)
NAME = config.slug(CFG["title"])
OUTDIR = os.path.join(config.OUT, CFG["builder_project"], "FX Markers")
FILES = {"DRUMS": "drums.wav", "BASS": "bass.wav", "OTHER": "other.wav"}
CORE = ("DRUMS", "BASS")   # always used
QUIET = ("OTHER",)         # pad-like stems: a hit only has to stand out inside the stem itself
SR, HOP = 22050, 128
FPS = SR / HOP


def arg(k, d, cast=int):
    return cast(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def env(y, win=0.012):
    w = max(1, int(win * SR))
    c = np.cumsum(np.r_[0, y.astype(np.float64) ** 2])
    i = np.arange(0, len(y) - w, HOP)
    return np.sqrt((c[i + w] - c[i]) / w)


def mean_at(e, a, b):
    """Mean of e over frames f+a .. f+b, for every frame f."""
    a, b = int(round(a * FPS)), int(round(b * FPS))
    c = np.cumsum(np.r_[0.0, e])
    f = np.arange(len(e))
    lo, hi = np.clip(f + a, 0, len(e)), np.clip(f + b, 0, len(e))
    return (c[hi] - c[lo]) / np.maximum(1, hi - lo)


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower())


def section_starts():
    """{"VERSE 1": t, "CHORUS 1": t, ...}: each lyric section's first sung word (project.json "sections" wins)."""
    if CFG.get("sections"):
        return {k: float(v) for k, v in CFG["sections"].items()}
    lp = os.path.join(WORK, "lyrics.txt")
    wf = next((os.path.join(WORK, f) for f in ("words_full.json", "scribe_words.json") if os.path.isfile(os.path.join(WORK, f))), None)
    if not (os.path.isfile(lp) and wf):
        return {}
    words = json.load(open(wf, encoding="utf-8"))
    words = words.get("words", []) if isinstance(words, dict) else words
    words = [(norm(w["text"]), float(w["start"])) for w in words if w.get("type", "word") == "word" and norm(w["text"])]
    out, count, pos, tag = {}, {}, 0, None
    for line in open(lp, encoding="utf-8"):
        line = line.strip()
        m = re.match(r"\[([a-z \-]+)", line.lower())
        if m:
            tag = m.group(1).strip().upper()
            continue
        if not line or not tag:
            continue
        first = [norm(w) for w in line.split()[:2]]
        for i in range(pos, len(words) - 1):
            if words[i][0] == first[0] and words[i + 1][0] == first[1]:
                count[tag] = count.get(tag, 0) + 1
                out[f"{tag} {count[tag]}"] = words[i][1]
                pos = i + 2
                break
        tag = None
    if out:
        last = max((k for k in out if k.startswith("CHORUS")), key=lambda k: out[k], default=None)
        if last and count.get("CHORUS", 0) > 1:
            out["FINAL CHORUS"] = out.pop(last)
    return out


os.makedirs(OUTDIR, exist_ok=True)
Y = {k: librosa.load(os.path.join(WORK, "stems", f), sr=SR, mono=True)[0] for k, f in FILES.items()}
n = min(map(len, Y.values()))
Y = {k: v[:n] for k, v in Y.items()}
DUR = n / SR
N_BIG, N_MED = arg("--big", round(DUR / 6.5)), arg("--medium", round(DUR / 2.7))
SECTIONS = section_starts()

E = {k: env(v) for k, v in Y.items()}
F = min(map(len, E.values()))
E = {k: v[:F] for k, v in E.items()}
RISE = {k: np.maximum(0, mean_at(e, 0.0, 0.09) - mean_at(e, -0.12, -0.01)) for k, e in E.items()}  # attack size
ref = float(np.percentile(np.concatenate([RISE["DRUMS"], RISE["BASS"]]), 99.5))  # a strong drum / bass attack
# where the drums are silent (intros, quiet verses) the bass carries the song: there a bass note counts like a quiet-stem hit
DRUMLESS = mean_at(E["DRUMS"], -1.0, 1.0) < 0.05 * np.percentile(mean_at(E["DRUMS"], -1.0, 1.0), 90)
events = []
for k, r in RISE.items():
    own = np.percentile(r, 99.7) + 1e-9
    floor = 0.5 * own if k in QUIET else (0.22 * ref if k in CORE else 0.55 * ref)
    pk, _ = find_peaks(r, height=floor, distance=int(0.18 * FPS), prominence=0.35 * floor)
    if k == "BASS" and DRUMLESS.any():
        rq = np.where(DRUMLESS, r, 0.0)
        ownq = np.percentile(r[DRUMLESS], 99.7) + 1e-9
        pq, _ = find_peaks(rq, height=0.5 * ownq, distance=int(0.18 * FPS), prominence=0.175 * ownq)
        pk = np.union1d(pk, pq)
    for p in pk:
        e = E[k]
        a = max(0, p - int(0.06 * FPS))
        b = min(F - 1, p + int(0.05 * FPS))
        d = np.diff(e[a:b + 1])
        t = (a + int(np.argmax(d)) + 0.5) * HOP / SR if len(d) else p * HOP / SR  # steepest rise = the attack
        s = max(float(r[p] / ref), 0.55 * float(r[p] / own)) if k in QUIET else float(r[p] / ref)
        if k == "BASS" and DRUMLESS[p]:
            s = max(s, 0.55 * float(r[p] / ownq))
        events.append((t, k, s, float(r[p] / own)))
events.sort()
groups = []  # stems that hit together (within 70 ms) are one hit
for ev in events:
    if groups and ev[0] - groups[-1][0][0] < 0.07:
        groups[-1].append(ev)
    else:
        groups.append([ev])
hits = []
for g in groups:
    best = {}
    for t, k, s, o in g:
        if k not in best or s > best[k][1]:
            best[k] = (t, s, o)
    strength = sum(s for _, s, _ in best.values()) + 0.15 * max(0, len(best) - 1)
    main = max(best.items(), key=lambda x: x[1][1] + (0.2 if x[0] == "DRUMS" else 0))
    hits.append({"t": main[1][0], "s": strength, "stems": [k for k, _ in sorted(best.items(), key=lambda x: -x[1][1])]})
hits = [h for h in hits if h["s"] >= (0.3 if DRUMLESS[min(F - 1, int(h["t"] * FPS))] else 0.6)]
# judged against its neighbours and the song, plus a lift where the music jumps up (chorus starts, drops)
ME = env(sum(v.astype(np.float64) for v in Y.values()), 0.05)[:F]
glob = np.median([h["s"] for h in hits])
for h in hits:
    f = int(h["t"] * FPS)
    loc = np.median([x["s"] for x in hits if abs(x["t"] - h["t"]) <= 14])
    before = ME[max(0, f - int(3.0 * FPS)):max(1, f - int(0.1 * FPS))].mean()
    after = ME[f:f + int(2.5 * FPS)].mean()
    jump = float(np.clip(np.log2(after / max(before, 1e-5)), 0, 1.6))
    prev = [x["t"] for x in hits if x["t"] < h["t"] - 0.3 and x["s"] > 0.75 * loc]
    gap = h["t"] - max(prev) if prev else 9.0
    h["raw"] = h["s"]
    h["s"] = 0.45 * h["s"] / glob + 0.55 * h["s"] / loc + 0.9 * jump + (0.35 if gap > 3.0 else 0.0)
    h["jump"] = jump
    h["sec"] = next((k for k, t in SECTIONS.items() if abs(h["t"] - t) < 0.3 and h["raw"] > 1.0), "")
    h["s"] += 1.2 if h["sec"] else 0.0
hits.sort(key=lambda h: -h["s"])
picked = []
for size, count, gap_big, gap_any in (("BIG", N_BIG, 1.6, 0.9), ("MEDIUM", N_MED, 0.9, 0.55)):
    for h in hits:
        if sum(p["size"] == size for p in picked) >= count:
            break
        if any(p is h for p in picked) or "size" in h:
            continue
        if all(abs(h["t"] - p["t"]) >= (gap_big if p["size"] == "BIG" and size == "BIG" else gap_any) for p in picked):
            h["size"] = size
            picked.append(h)
picked.sort(key=lambda h: h["t"])
cuts = {s["n"]: s["start"] for s in json.load(open(os.path.join(WORK, "plan.json"), encoding="utf-8"))["scenes"]}


def scene(t):
    return max((k for k, s in cuts.items() if s <= t + 1e-6), default=1)


def near_cut(t):
    return next((k for k, s in cuts.items() if k > 1 and abs(s - t) <= 0.12), None)


def ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def label(h):
    names = " + ".join(h["stems"][:3])
    idea = "flash + shake" if h["size"] == "BIG" else "zoom bump"
    if h["sec"]:
        names += f" · {h['sec']} STARTS"
    c = near_cut(h["t"])
    return f"{h['size']} HIT · {names} · {idea}" + (f" · on the cut into scene {c}" if c else f" · scene {scene(h['t'])}")


def write(path, items, dur):
    with open(path, "w", encoding="utf-8") as f:
        for i, (t, text) in enumerate(items):
            end = t + dur if i + 1 == len(items) else min(t + dur, items[i + 1][0] - 0.01)
            f.write(f"{i + 1}\n{ts(t)} --> {ts(max(end, t + 0.05))}\n{text}\n\n")


write(os.path.join(OUTDIR, NAME + "_HITS.srt"), [(h["t"], label(h)) for h in picked], 0.5)
write(os.path.join(OUTDIR, NAME + "_BIG_HITS.srt"), [(h["t"], label(h)) for h in picked if h["size"] == "BIG"], 0.6)
BPM = arg("--bpm", 90, float)  # the song's tempo from its style text
o = sum(librosa.onset.onset_strength(y=v, sr=SR, hop_length=512) for v in Y.values())
tempo, bf = librosa.beat.beat_track(onset_envelope=o, sr=SR, hop_length=512, start_bpm=BPM, tightness=120)
bt = librosa.frames_to_time(bf, sr=SR, hop_length=512)
tempo = float(np.atleast_1d(tempo)[0])
while tempo > 1.4 * BPM and len(bt) > 8:  # double time: keep the half of the beats that sits on the hits
    halves = [bt[0::2], bt[1::2]]
    bt = max(halves, key=lambda hb: sum(h["s"] for h in hits for b in hb if abs(h["t"] - b) < 0.1))
    tempo /= 2
# the tracker drops a quiet opening: carry the steady grid back to where the instruments come in
period = float(np.median(np.diff(bt)))
start = int(np.argmax(ME > 0.05 * np.percentile(ME, 90))) / FPS
bt = np.r_[bt[0] - period * np.arange(int((bt[0] - start) / period + 0.5), 0, -1), bt]
bt = bt[bt >= 0]
kick = np.array([sum(h["s"] for h in hits if abs(h["t"] - b) < 0.1) for b in bt])
ph = int(np.argmax([kick[p::4].mean() for p in range(4)]))
beats = [(b, (i - ph) // 4 + 1, (i - ph) % 4 + 1) for i, b in enumerate(bt)]
write(os.path.join(OUTDIR, NAME + "_BEATS.srt"), [(b, f"BAR {m} · {k}" if k == 1 else f"· {k}") for b, m, k in beats if m >= 1], 0.2)
with open(os.path.join(OUTDIR, NAME + "_HITS.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["time_s", "timecode", "size", "stems", "strength", "scene"])
    for h in picked:
        w.writerow([f"{h['t']:.3f}", ts(h["t"]), h["size"], "+".join(h["stems"]), f"{h['s']:.2f}", scene(h["t"])])
mix, sr = sf.read(os.path.join(WORK, "audio", "SONG.wav"))
mono = (mix.mean(1) if mix.ndim > 1 else mix) * 0.5
for h in picked:
    L = int(0.05 * sr)
    x = np.arange(L) / sr
    c = np.sin(2 * np.pi * (2200 if h["size"] == "BIG" else 1100) * x) * np.exp(-x * 70) * (0.7 if h["size"] == "BIG" else 0.4)
    i = int(h["t"] * sr)
    L = min(L, len(mono) - i)
    mono[i:i + L] += c[:L]
sf.write(os.path.join(OUTDIR, NAME + "_hits_click_check.wav"), np.clip(mono, -1, 1), sr)
print("[VRGDG] markers ->", OUTDIR)
print("sections", {k: round(v, 2) for k, v in SECTIONS.items()})
print("tempo", round(tempo, 1), "beats", len(beats), "BIG", sum(h["size"] == "BIG" for h in picked),
      "MEDIUM", sum(h["size"] == "MEDIUM" for h in picked))
for h in picked:
    print(f"{h['t']:7.2f} {h['size']:6s} {h['s']:.2f} j{h['jump']:.1f} {'+'.join(h['stems'])}  s{scene(h['t'])}"
          + (f" CUT{near_cut(h['t'])}" if near_cut(h['t']) else "") + (f" {h['sec']}" if h["sec"] else ""))
