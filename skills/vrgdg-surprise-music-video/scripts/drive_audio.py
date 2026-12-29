"""The two audio files of a scene: real.wav (what is heard) and drive.wav (what moves the lips).

They are the same slice of the song unless plan.json says otherwise for the scene (all times in scene seconds):
  "mute": [[A, B], ...]   the voice is taken out from A to B, so her lips rest while a held word or a backing voice plays on
  "hold": [A, B, C]       the steady vowel between A and B is repeated from C to the end, so she keeps singing a fading long note
"""
import subprocess

import numpy as np

SR = 48000


def load(path, start, dur):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ss", f"{start:.6f}", "-t", f"{dur:.6f}", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True).stdout
    a, n = np.frombuffer(r, np.float32).reshape(-1, 2), round(dur * SR)
    out = np.zeros((n, 2), np.float32)
    out[:min(n, len(a))] = a[:n]
    return out


def save(path, a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s16le", path],
                   input=np.clip(a, -1, 1).astype(np.float32).tobytes(), check=True)


def build(work, d, spec):
    start, dur = round(spec["start"] * 24) / 24, spec["frames"] / 24 + spec["extra"] + 0.75
    song = load(work + "/audio/SONG.wav", start, dur)
    save(d + "/real.wav", song)
    drive = song.copy()
    if spec["mute"]:
        inst = sum(load(f"{work}/stems/{s}.wav", start, dur) for s in ("drums", "bass", "other"))
        t = np.arange(len(song)) / SR
        for a, b in spec["mute"]:
            g = np.clip(np.minimum((t - a) / .03, (b - t) / .03), 0, 1)[:, None]
            drive = drive * (1 - g) + inst * g
    if spec["hold"]:
        a, b, c = spec["hold"]
        seg = load(work + "/stems/vocals.wav", start, dur)[int(a * SR):int(b * SR)]
        x = int(.12 * SR)
        if len(seg) < 3 * x:
            raise SystemExit(f"scene {spec['n']}: the vowel in \"hold\" must be at least 0.36 s long")
        up = np.sin(np.linspace(0, np.pi / 2, x))[:, None]
        loop, at = np.zeros((len(song) + len(seg), 2), np.float32), int(c * SR)
        while at < len(song):
            s = seg.copy()
            s[:x] *= up
            s[-x:] *= up[::-1]
            loop[at:at + len(s)] += s
            at += len(s) - x
        drive = drive * .7 + loop[:len(song)] * 1.2
        drive /= max(1, float(np.abs(drive).max()))
    save(d + "/drive.wav", drive)
