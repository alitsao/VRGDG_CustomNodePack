"""Lyric timing with ElevenLabs: Scribe (audio only) and Forced Alignment (audio + lyrics).

usage:
  lyric_timing.py take WORK FILE.mp3   song pick: Scribe the take, % of lyric words heard, length, loudness every 10 s
  lyric_timing.py full WORK            full song: Scribe on stems/vocals.wav -> cues.json + scribe_words.json (line
                                       times for planning scenes) and Forced Alignment of the whole vocal stem with
                                       the lyrics -> words_full.json (every official lyric word with its time)
  lyric_timing.py scenes WORK [N ...]  per scene (needs plan.json): slice the vocal stem -> scene_scribe/sNN.mp3,
                                       Scribe it (scene_scribe/sNN.json, a check), then Forced Alignment of the slice
                                       with that scene's lyric words -> scene_align/sNN.json (scene-relative times).
                                       plan.py reads scene_align/ for every shot's lyric line.
Use ELEVENLABS_API_KEY or ELEVENLABS_KEY_FILE.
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

try:
    import truststore
    CTX = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
except ImportError:
    CTX = ssl.create_default_context()


def multipart(fields, path):
    b = "----vrgdg" + uuid.uuid4().hex
    body = b"".join(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields.items())
    body += (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"audio.mp3\"\r\n"
             f"Content-Type: audio/mpeg\r\n\r\n").encode() + open(path, "rb").read() + f"\r\n--{b}--\r\n".encode()
    return body, f"multipart/form-data; boundary={b}"


def call(url, fields, path):
    body, ctype = multipart(fields, path)
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"xi-api-key": config.elevenlabs_key(), "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=900) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"[VRGDG] ElevenLabs HTTP {exc.code}: {exc.read()[:300]!r}")


def to_mp3(src, dst, a=None, b=None):
    cut = (["-ss", f"{a:.3f}", "-to", f"{b:.3f}"] if a is not None else [])
    subprocess.run(["ffmpeg", "-v", "error", "-y", *cut, "-i", src, "-ac", "1", "-b:a", "192k", dst], check=True)
    return dst


def scribe(mp3):
    r = call("https://api.elevenlabs.io/v1/speech-to-text",
             {"model_id": "scribe_v2", "timestamps_granularity": "word", "tag_audio_events": "false", "diarize": "false"}, mp3)
    return [{"text": w["text"], "start": round(w["start"], 2), "end": round(w["end"], 2)}
            for w in r.get("words", []) if w.get("type", "word") == "word"]


def align(mp3, text):
    r = call("https://api.elevenlabs.io/v1/forced-alignment", {"text": text}, mp3)
    return [{"text": w["text"], "start": round(w["start"], 2), "end": round(w["end"], 2)}
            for w in r.get("words", []) if w["text"].strip()]


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def lyric_lines(work):
    out, sec = [], ""
    for raw in open(os.path.join(work, "lyrics.txt"), encoding="utf-8"):
        raw = raw.strip()
        if raw.startswith("["):
            sec = raw.strip("[]")
        elif raw:
            out.append((sec, raw))
    return out


def take(work, mp3):
    words = scribe(to_mp3(mp3, os.path.join(work, "audio", "_take.mp3")))
    lyr = [norm(w) for _, l in lyric_lines(work) for w in l.split() if norm(w)]
    sm = difflib.SequenceMatcher(None, lyr, [norm(w["text"]) for w in words], autojunk=False)
    hit = sum(b.size for b in sm.get_matching_blocks())
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3],
                               capture_output=True, text=True).stdout)
    vol = []
    for t in range(0, int(dur), 10):
        r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(t), "-t", "10", "-i", mp3, "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        m = re.search(r"mean_volume: ([-\d.]+)", r)
        vol.append(m.group(1) if m else "?")
    print(f"[VRGDG] {os.path.basename(mp3)}: {dur:.1f} s, lyric words heard {hit}/{len(lyr)} ({100 * hit / max(1, len(lyr)):.0f}%)")
    print("  mean dB per 10 s:", " ".join(vol))


def full(work):
    voc = os.path.join(work, "stems", "vocals.wav")
    subprocess.run([sys.executable, os.path.join(config.IMGREF, "scribe.py"), work, voc, os.path.join(work, "lyrics.txt")], check=True)
    text = "\n".join(l for _, l in lyric_lines(work))
    words = align(to_mp3(voc, os.path.join(work, "audio", "_vocals.mp3")), text)
    json.dump(words, open(os.path.join(work, "words_full.json"), "w", encoding="utf-8"), indent=1)
    print("[VRGDG] words_full.json:", len(words), "words;", " ".join(f"{w['text']}@{w['start']}" for w in words[:12]), "...")
    print("  check cues.json for held notes Scribe stretched over silence (a last word ending seconds after the line).")


def scenes(work, only):
    plan = json.load(open(os.path.join(work, "plan.json"), encoding="utf-8"))["scenes"]
    allw = json.load(open(os.path.join(work, "words_full.json"), encoding="utf-8"))
    voc = os.path.join(work, "stems", "vocals.wav")
    for d in ("scene_scribe", "scene_align"):
        os.makedirs(os.path.join(work, d), exist_ok=True)
    for s in plan:
        n, a, b = s["n"], s["start"], s["end"]
        if only and n not in only:
            continue
        mine = [w for w in allw if a <= (w["start"] + w["end"]) / 2 < b]
        mp3 = to_mp3(voc, os.path.join(work, "scene_scribe", f"s{n:02d}.mp3"), a, b)
        heard = scribe(mp3)
        json.dump({"n": n, "words": heard}, open(os.path.join(work, "scene_scribe", f"s{n:02d}.json"), "w", encoding="utf-8"), indent=1)
        if not mine:
            json.dump({"n": n, "text": "", "words": []}, open(os.path.join(work, "scene_align", f"s{n:02d}.json"), "w", encoding="utf-8"))
            print(n, "-- no lyrics" + (f" (Scribe heard: {' '.join(w['text'] for w in heard)})" if heard else ""))
            continue
        text = " ".join(w["text"] for w in mine)
        words = align(mp3, text)
        json.dump({"n": n, "text": text, "words": words},
                  open(os.path.join(work, "scene_align", f"s{n:02d}.json"), "w", encoding="utf-8"), indent=1)
        gaps = [f"gap {words[i]['end']:.2f}-{words[i + 1]['start']:.2f}" for i in range(len(words) - 1)
                if words[i + 1]["start"] - words[i]["end"] >= 0.8]
        print(n, f"{b - a:.2f}s |", " ".join(f"{w['text']}@{w['start']}-{w['end']}" for w in words), "|", "; ".join(gaps))


if __name__ == "__main__":
    mode, wk = sys.argv[1], os.path.abspath(sys.argv[2])
    if mode == "take":
        take(wk, sys.argv[3])
    elif mode == "full":
        full(wk)
    else:
        scenes(wk, {int(x) for x in sys.argv[3:]})
