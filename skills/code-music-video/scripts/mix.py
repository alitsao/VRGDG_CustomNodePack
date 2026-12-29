"""Song + sound effects at the page's cue times -> final/<title>.mp4, final/audio_mix.wav and web/mix.mp3 (for the live preview).

  python mix.py <project> <Title_For_File> [--sfx-gain 0.5] [--lufs -14] [--fade 0.4]

Run capture.mjs first: it writes final/video_silent.mp4 and logs/sfx_events.json (cue times, song offset, total length).
Effects are looked up as audio/sfx/<name>.wav or .mp3. Without --lufs the song keeps its own level.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ffmpeg, project  # noqa: E402

proj, rest = project()
title = next((a for a in rest if not a.startswith("--") and not a.replace(".", "").replace("-", "").isdigit()), "video")


def opt(key, default):
    return rest[rest.index(key) + 1] if key in rest else default


ev = json.load(open(os.path.join(proj, "logs", "sfx_events.json"), encoding="utf-8"))
total, offset, events = ev["total_seconds"], ev.get("song_offset", 0), ev["events"]
gain, fade, lufs = float(opt("--sfx-gain", 0.5)), float(opt("--fade", 0.4)), opt("--lufs", None)
ff = ffmpeg()
cmd = [ff, "-v", "error", "-y", "-i", os.path.join(proj, "audio", "song_cut.wav")]
chains, labels, missing = [f"[0:a]adelay={int(offset * 1000)}:all=1[s]"], ["[s]"], set()
n = 0
for e in events:
    path = next((p for p in (os.path.join(proj, "audio", "sfx", e["name"] + x) for x in (".wav", ".mp3")) if os.path.isfile(p)), None)
    if not path:
        missing.add(e["name"])
        continue
    n += 1
    cmd += ["-i", path]
    chains.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={e.get('gain', 1) * gain},"
                  f"adelay={int(e['t'] * 1000)}:all=1[e{n}]")
    labels.append(f"[e{n}]")
if missing:
    print("[CMV] no sound file for:", ", ".join(sorted(missing)))
chains.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,alimiter=limit=0.95,atrim=0:{total:.3f},"
              f"afade=t=out:st={max(0, total - fade):.3f}:d={fade}[out]")
mix = os.path.join(proj, "final", "audio_mix.wav")
subprocess.run(cmd + ["-filter_complex", ";".join(chains), "-map", "[out]", "-ar", "48000", "-ac", "2", mix], check=True)
out = os.path.join(proj, "final", title + ".mp4")
af = ["-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11"] if lufs else []
subprocess.run([ff, "-v", "error", "-y", "-i", os.path.join(proj, "final", "video_silent.mp4"), "-i", mix, "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", *af, "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", out], check=True)
subprocess.run([ff, "-v", "error", "-y", "-i", mix, "-b:a", "192k", os.path.join(proj, "web", "mix.mp3")], check=True)
print(f"[CMV] wrote {out} ({total:.1f} s, {n} sound effects)")
