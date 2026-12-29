"""Lyric times (ElevenLabs), how long the voice really lasts, beats and scene cuts.

timing.py WORK take FILE       rate a song take: length, % of the lyric words heard, what was heard, loudness
timing.py WORK align           Scribe + Forced Alignment of the vocal stem -> words.json; also voice.json (where the voice sounds) and beats.json
timing.py WORK cuts [TARGET]   scene cuts of about TARGET seconds (default 10) on beats, between sung words -> cuts.json
timing.py WORK cues [N ...]    per scene from plan.json: every word, held notes and safe shot cuts, all in scene seconds
Set ELEVENLABS_API_KEY or ELEVENLABS_KEY_FILE for lyric timing.
"""
import difflib
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import KEYFILE, ff, project, read, scenes, write
from drive_audio import SR, load

HOP = 0.05


def call(url, fields, path):
    try:
        import truststore
        ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except ImportError:
        ctx = ssl.create_default_context()
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key and KEYFILE:
        with open(KEYFILE, encoding="utf-8-sig") as handle:
            key = next((line.strip() for line in handle if line.strip()), "")
    if not key:
        raise SystemExit("Set ELEVENLABS_API_KEY or ELEVENLABS_KEY_FILE for lyric timing.")
    b = "----vrgdg" + uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="audio.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()
    body += open(path, "rb").read() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(url, body, {"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={b}"})
    try:
        return json.loads(urllib.request.urlopen(req, context=ctx, timeout=900).read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ElevenLabs HTTP {e.code}: {e.read()[:300]!r}")


def keep(words):
    return [{"text": w["text"], "start": round(w["start"], 3), "end": round(w["end"], 3)} for w in words
            if w["text"].strip() and w.get("type", "word") == "word"]


def scribe(mp3):
    return keep(call("https://api.elevenlabs.io/v1/speech-to-text", {"model_id": "scribe_v2", "timestamps_granularity": "word",
                                                                     "tag_audio_events": "false", "diarize": "false"}, mp3)["words"])


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("\u2019", "'"))


def lines(work):
    return [x.strip() for x in open(work + "/lyrics.txt", encoding="utf-8") if x.strip() and not x.strip().startswith("[")]


def match(work, heard):
    lyr = [norm(w) for x in lines(work) for w in x.split() if norm(w)]
    sm = difflib.SequenceMatcher(None, lyr, [norm(w["text"]) for w in heard], autojunk=False)
    return sum(b.size for b in sm.get_matching_blocks()), len(lyr)


def level(a):
    n = int(HOP * SR)
    m = a.mean(1)[:len(a) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((m ** 2).mean(1)) + 1e-6)


def length(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True, check=True).stdout)


def voice_spans(work):
    """Where the voice really sounds, including held notes that word times miss."""
    db = level(load(work + "/stems/vocals.wav", 0, length(work + "/audio/SONG.wav")))
    on = db > max(np.percentile(db, 95) - 20, -50)
    spans, i = [], 0
    while i < len(on):
        if not on[i]:
            i += 1
            continue
        j = i
        while j < len(on) and on[j]:
            j += 1
        a, b = i * HOP, j * HOP
        if spans and a - spans[-1][1] < 0.25:
            spans[-1][1] = b
        else:
            spans.append([a, b])
        i = j
    return [[round(a, 2), round(b, 2)] for a, b in spans if b - a > 0.15]


def beats(work):
    """A beat grid over the whole song. Uses the full mix when there are no drums."""
    import librosa
    dur = length(work + "/audio/SONG.wav")
    y = load(work + "/stems/drums.wav", 0, dur).mean(1)
    if np.sqrt((y ** 2).mean()) < 0.003:
        y = load(work + "/audio/SONG.wav", 0, dur).mean(1)
    y = librosa.resample(y, orig_sr=SR, target_sr=22050)
    tempo, fr = librosa.beat.beat_track(y=y, sr=22050, hop_length=256, tightness=120)
    b = [float(x) for x in librosa.frames_to_time(fr, sr=22050, hop_length=256)] or [0.0]
    step = float(np.median(np.diff(b))) if len(b) > 8 else 0.5
    while b[0] - step > 0:
        b.insert(0, b[0] - step)
    while b[-1] + step < dur:
        b.append(b[-1] + step)
    return round(float(np.atleast_1d(tempo)[0]), 1), [round(x, 3) for x in b]


def align(work):
    mp3 = work + "/audio/_vocals.mp3"
    ff("-i", work + "/stems/vocals.wav", "-ac", 1, "-b:a", "192k", mp3)
    heard = scribe(mp3)
    write(work + "/heard.json", heard)
    hit, total = match(work, heard)
    words = keep(call("https://api.elevenlabs.io/v1/forced-alignment", {"text": "\n".join(lines(work))}, mp3)["words"])
    write(work + "/words.json", words)
    write(work + "/voice.json", voice_spans(work))
    tempo, grid = beats(work)
    write(work + "/beats.json", {"tempo": tempo, "beats": grid})
    print(f"{len(words)} words aligned; Scribe heard {hit} of {total} lyric words; {tempo} BPM")
    squeezed = sum(w["end"] - w["start"] < 0.04 for w in words)
    if hit < 0.85 * total or squeezed > 4:
        print("WARNING: the sung words may differ from lyrics.txt. Compare with the heard text, put what is REALLY sung in lyrics.txt, run align again:")
        print(" ".join(w["text"] for w in heard))


def cuts(work, target):
    """Pick beat times so that every scene is 7 to 12 s, near the target, and no cut falls on a sung word."""
    dur = length(work + "/audio/SONG.wav")
    words, spans, grid = read(work + "/words.json"), read(work + "/voice.json"), read(work + "/beats.json")["beats"]

    def cost(t):
        if any(w["start"] - 0.1 < t < w["end"] + 0.02 for w in words):
            return 400.0
        return 12.0 if any(a < t < b for a, b in spans) else 0.0     # a held note carries over the cut
    pts = [0.0] + [b for b in grid if 5 < b < dur - 5] + [dur]
    best = {0: (0.0, None)}
    for j in range(1, len(pts)):
        opts = [(best[i][0] + (pts[j] - pts[i] - target) ** 2 + (0 if j == len(pts) - 1 else cost(pts[j])), i)
                for i in best if 7 <= pts[j] - pts[i] <= 12]
        if opts:
            best[j] = min(opts)
    j = len(pts) - 1
    if j not in best:
        raise SystemExit("no set of 7 to 12 s scenes fits this song, try another target")
    out = [pts[j]]
    while best[j][1] is not None:
        j = best[j][1]
        out.append(pts[j])
    out.reverse()
    rows = []
    for n, (a, b) in enumerate(zip(out, out[1:]), 1):
        sung = " ".join(w["text"] for w in words if a <= (w["start"] + w["end"]) / 2 < b)
        note = "" if b == dur else {12.0: "HELD NOTE OVER THE CUT  ", 400.0: "CUT ON A WORD  "}.get(cost(b), "")
        rows.append({"n": n, "start": round(a, 3), "end": round(b, 3), "sung": sung})
        print(f"{n:2d}  {a:7.2f} - {b:7.2f}  {b - a:5.2f} s  {note}{sung or '(music only)'}")
    write(work + "/cuts.json", rows)


def scene_words(work, s):
    return [{"text": w["text"], "start": round(w["start"] - s["start"], 2), "end": round(w["end"] - s["start"], 2)}
            for w in read(work + "/words.json") if s["start"] <= (w["start"] + w["end"]) / 2 < s["end"]]


def scene_voice(work, s):
    d = s["end"] - s["start"]
    return [[round(max(0, a - s["start"]), 2), round(min(d, b - s["start"]), 2)] for a, b in read(work + "/voice.json")
            if b > s["start"] and a < s["end"]]


def cues(work, only):
    grid = read(work + "/beats.json")["beats"]
    for s in scenes(work):
        if only and s["n"] not in only:
            continue
        d, words, voice = s["end"] - s["start"], scene_words(work, s), scene_voice(work, s)
        print(f"\nSCENE {s['n']}  {d:.2f} s  {s.get('area', '')}")
        print("  words:", "  ".join(f"{w['text']} {w['start']:.2f}-{w['end']:.2f}" for w in words) or "(music only)")
        print("  voice sounds:", "  ".join(f"{a:.2f}-{b:.2f}" for a, b in voice) or "(never)")
        for i, w in enumerate(words):
            nxt = words[i + 1]["start"] if i + 1 < len(words) else d
            hold = max([min(b, nxt) for a, b in voice if a <= w["end"] + 0.15 and b > w["end"]] or [0])
            if hold - w["end"] > 0.4:
                print(f"  HELD: '{w['text']}' goes on until {hold:.2f}" + ("  (the very end of the scene)" if hold > d - 0.1 else ""))
        first = words[0]["start"] if words else d
        if any(a < first - 0.5 for a, _ in voice):
            print("  VOICE BEFORE THE FIRST WORD: a held note from the scene before, or backing vocals. Hide her mouth, or use \"mute\"")
        safe = [b - s["start"] for b in grid if 1.8 < b - s["start"] < d - 1.8]
        safe = [x for x in safe if not any(w["start"] - 0.05 < x < w["end"] + 0.03 for w in words)]
        print("  safe shot cuts (beats between words):", " ".join(f"{x:.3f}" for x in safe))


def take(work, path):
    mp3, dur = work + "/audio/_take.mp3", length(path)
    ff("-i", path, "-ac", 1, "-b:a", "192k", mp3)
    heard = scribe(mp3)
    hit, total = match(work, heard)
    db, n = level(load(path, 0, dur)), int(10 / HOP)
    print(f"{os.path.basename(path)}: {dur:.1f} s, {hit} of {total} lyric words heard")
    print("dB per 10 s:", " ".join(f"{db[i:i + n].mean():.0f}" for i in range(0, len(db), n)))
    print("heard:", " ".join(w["text"] for w in heard))


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    work, mode = os.path.abspath(sys.argv[1]).replace("\\", "/"), sys.argv[2]
    project(work)
    if mode == "take":
        take(work, sys.argv[3])
    elif mode == "align":
        align(work)
    elif mode == "cuts":
        cuts(work, float(sys.argv[3]) if len(sys.argv) > 3 else 10.0)
    elif mode == "cues":
        cues(work, {int(x) for x in sys.argv[3:]})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
