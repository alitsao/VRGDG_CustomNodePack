"""Song -> web/data.js: beats, lyric line and word timings, loudness and a 16-band spectrum per frame.

  python analyze.py <project> [--model large-v3] [--device cuda|cpu] [--fps 30] [--start S] [--end S]

Reads   audio/song.wav, audio/stems/vocals.mp3 (if present, used for the lyrics), lyrics.txt, pins.json (optional)
Writes  web/data.js (window.D), logs/align.json, logs/transcript.txt, audio/song_cut.wav (the part the video uses)

lyrics.txt: one sung line per row, in song order, no [Section] tags. Without it the plain transcription is used.
pins.json:  {"12": [93.44, 96.30], ...}  line index -> [start, end] in song seconds, for lines the aligner got wrong.
--start/--end cut the song (seconds); every time in data.js is then relative to --start.
The report marks suspicious lines with "<<"; fix those with pins.json and run again.
"""
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ffmpeg, project  # noqa: E402

proj, rest = project()


def opt(key, default):
    return rest[rest.index(key) + 1] if key in rest else default


fps, model_name, device = int(opt("--fps", 30)), opt("--model", "large-v3"), opt("--device", "cuda")
song = os.path.join(proj, "audio", "song.wav")
vocals = os.path.join(proj, "audio", "stems", "vocals.mp3")
voice = vocals if os.path.isfile(vocals) else song
lyr_path = os.path.join(proj, "lyrics.txt")
lines_txt = []
if os.path.isfile(lyr_path):
    lines_txt = [x.strip() for x in open(lyr_path, encoding="utf-8").read().splitlines()
                 if x.strip() and not x.strip().startswith("[")]

import librosa  # noqa: E402
import stable_whisper  # noqa: E402

try:
    model = stable_whisper.load_model(model_name, device=device)
except Exception as exc:
    print(f"[CMV] {device} model load failed ({exc}); using CPU")
    model = stable_whisper.load_model(model_name, device="cpu")
heard = model.transcribe(voice, language="en", vad=False, verbose=None)
with open(os.path.join(proj, "logs", "transcript.txt"), "w", encoding="utf-8") as fh:
    for s in heard.segments:
        fh.write(f"{s.start:8.2f} - {s.end:8.2f}  {s.text.strip()}\n")
res = model.align(voice, "\n".join(lines_txt), language="en", original_split=True, verbose=None) if lines_txt else heard
L = []
for s in res.segments:
    words = [{"w": w.word.strip(), "start": round(float(w.start), 3), "end": round(float(w.end), 3)}
             for w in s.words if w.word.strip()]
    if words:
        L.append({"text": s.text.strip(), "start": round(float(s.start), 3), "end": round(float(s.end), 3), "words": words})
pins_path = os.path.join(proj, "pins.json")
pins = json.load(open(pins_path, encoding="utf-8")) if os.path.isfile(pins_path) else {}
for k, (a, b) in pins.items():
    ln = L[int(k)]
    n = len(ln["words"])
    ln["start"], ln["end"] = a, b
    for i, w in enumerate(ln["words"]):
        w["start"] = round(a + (b - a) * i / n, 3)
        w["end"] = round(a + (b - a) * (i + 1) / n, 3)

y, sr = librosa.load(song, sr=22050, mono=True)
start, end = float(opt("--start", 0)), float(opt("--end", len(y) / sr))
tempo, bf = librosa.beat.beat_track(y=y, sr=sr, units="frames", tightness=140)
beats_all = librosa.frames_to_time(bf, sr=sr)
source = "the vocal stem" if voice == vocals else "the full mix"
print(f"[CMV] {len(y) / sr:.1f} s, {float(np.atleast_1d(tempo)[0]):.1f} BPM, lyrics from {source}")
flagged = 0
for i, ln in enumerate(L):
    nw, d = len(ln["words"]), ln["end"] - ln["start"]
    odd = (d > max(4.0, nw * 1.1) or d < nw * 0.12 or (i and ln["start"] < L[i - 1]["start"])) and str(i) not in pins
    flagged += bool(odd)
    print(f"  {i:3d} {ln['start']:8.2f} - {ln['end']:8.2f}  {ln['text']}{'   << check (pin it)' if odd else ''}")
print(f"[CMV] {flagged} line(s) look wrong; compare with logs/transcript.txt" if flagged
      else "[CMV] all line timings look plausible")
json.dump(L, open(os.path.join(proj, "logs", "align.json"), "w", encoding="utf-8"), indent=1)

for ln in L:
    ln["start"] = round(ln["start"] - start, 3)
    ln["end"] = round(ln["end"] - start, 3)
    for w in ln["words"]:
        w["start"] = round(w["start"] - start, 3)
        w["end"] = round(w["end"] - start, 3)
L = [ln for ln in L if ln["end"] > 0 and ln["start"] < end - start]
yc = y[int(start * sr):int(end * sr)]
hop = sr // fps
rms = librosa.feature.rms(y=yc, frame_length=2048, hop_length=hop)[0]
rms = np.clip(rms / (np.percentile(rms, 98) + 1e-9), 0, 1)
S = np.abs(librosa.stft(yc, n_fft=2048, hop_length=hop))
freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
edges = np.geomspace(40, 9000, 17)
bands = np.log1p(np.stack([S[(freqs >= a) & (freqs < b)].mean(axis=0) for a, b in zip(edges[:-1], edges[1:])]) * 20)
spec = np.clip((bands / (np.percentile(bands, 99, axis=1, keepdims=True) + 1e-9)).T, 0, 1)
onset = librosa.onset.onset_strength(y=yc, sr=sr, hop_length=hop)
onset = np.clip(onset / (np.percentile(onset, 99) + 1e-9), 0, 1)
data = {"dur": round(end - start, 3), "fps": fps, "bpm": round(float(np.atleast_1d(tempo)[0]), 2),
        "beats": [round(float(b - start), 3) for b in beats_all if start <= b < end], "lines": L,
        "rms": [round(float(v), 2) for v in rms], "onset": [round(float(v), 2) for v in onset],
        "spec": [[round(float(v), 2) for v in row] for row in spec]}
with open(os.path.join(proj, "web", "data.js"), "w", encoding="utf-8") as fh:
    fh.write("window.D = " + json.dumps(data, separators=(",", ":")) + ";\n")
subprocess.run([ffmpeg(), "-v", "error", "-y", "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", song,
                "-ar", "48000", "-ac", "2", os.path.join(proj, "audio", "song_cut.wav")], check=True)
print(f"[CMV] wrote web/data.js: {data['dur']} s, {len(data['beats'])} beats, {len(L)} lines")
