"""Word-time the vocal stem with ElevenLabs Scribe and align the lyric lines to it.

usage: scribe.py WORK VOCAL_STEM LYRICS_TXT [--key KEY_FILE]
writes WORK/scribe_words.json (raw) and WORK/cues.json: [{"start","end","text","section"}], full-song seconds.
The key file's first non-blank line is the key. It is never printed.
"""
import argparse
import difflib
import json
import os
import re
import ssl
import subprocess
import tempfile
import urllib.error
import urllib.request
import uuid

CTX = ssl.create_default_context()


def scribe(key, path):
    mp3 = os.path.join(tempfile.mkdtemp(), "vocal.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-b:a", "160k", mp3], check=True)
    b = "----vrgdg" + uuid.uuid4().hex
    fields = {"model_id": "scribe_v2", "timestamps_granularity": "word", "tag_audio_events": "false", "diarize": "false"}
    body = b"".join(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields.items())
    body += (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"vocal.mp3\"\r\n"
             f"Content-Type: audio/mpeg\r\n\r\n").encode() + open(mp3, "rb").read() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, method="POST",
                                 headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={b}"})
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=900) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"Scribe HTTP {exc.code}: {exc.read()[:300]!r}")


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("vocal")
    ap.add_argument("lyrics")
    ap.add_argument("--key", default=os.environ.get("ELEVENLABS_KEY_FILE"), help="File containing an ElevenLabs key")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    key = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()
    if a.key:
        with open(a.key, encoding="utf-8-sig") as handle:
            key = next((line.strip() for line in handle if line.strip()), "")
    if not key:
        ap.error("Set ELEVENLABS_API_KEY or supply a key file with --key.")
    data = scribe(key, a.vocal)
    json.dump(data, open(os.path.join(a.work, "scribe_words.json"), "w"), indent=1)
    words = [w for w in data.get("words", []) if w.get("type", "word") == "word" and norm(w.get("text", ""))]

    # Lyric lines with their section headers.
    lines, section = [], ""
    for raw in open(a.lyrics, encoding="utf-8"):
        raw = raw.strip()
        if not raw:
            continue
        if raw.startswith("["):
            section = raw.strip("[]")
            continue
        lines.append((section, raw))
    lyric_words = [(i, norm(w)) for i, (_, l) in enumerate(lines) for w in l.split() if norm(w)]

    # Global alignment of lyric words to transcript words.
    sm = difflib.SequenceMatcher(None, [w for _, w in lyric_words], [norm(w["text"]) for w in words], autojunk=False)
    hit = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            hit[blk.a + k] = words[blk.b + k]
    cues = []
    for i, (sec, text) in enumerate(lines):
        idx = [j for j, (li, _) in enumerate(lyric_words) if li == i and j in hit]
        if idx:
            cues.append({"start": round(hit[idx[0]]["start"], 3), "end": round(hit[idx[-1]]["end"], 3),
                         "text": text, "section": sec, "matched": f"{len(idx)}/{sum(1 for li, _ in lyric_words if li == i)}"})
        else:
            cues.append({"start": None, "end": None, "text": text, "section": sec, "matched": "0"})
    json.dump(cues, open(os.path.join(a.work, "cues.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    miss = [c["text"] for c in cues if c["start"] is None]
    print(f"{len(cues)} lines, {len(miss)} unmatched" + (": " + " | ".join(miss) if miss else ""))


if __name__ == "__main__":
    main()
