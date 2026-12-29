"""Chiptune sound effects synthesized from square waves and noise (no samples, no AI) -> audio/sfx/<name>.wav

  python sfx_synth.py <project>

Names: coin start go powerup oneup hit roar gameover explode fanfare blip off click whoosh
Add or change entries in S below (copy this file into the project's tools/ folder first if the edit is project-specific).
"""
import os
import sys
import wave

import numpy as np

proj = os.path.abspath(sys.argv[1])
SR = 48000


def sq(freqs, dur, duty=0.5, vol=0.5, decay=0.0):
    """Square-wave notes; a (start, end) tuple is a pitch slide."""
    out = []
    for f in freqs:
        t = np.arange(int(SR * dur)) / SR
        hz = np.full_like(t, f) if np.isscalar(f) else np.linspace(f[0], f[1], len(t))
        w = np.where((np.cumsum(hz) / SR % 1) < duty, 1.0, -1.0) * vol * np.exp(-decay * t)
        w[:48] *= np.linspace(0, 1, 48)
        w[-96:] *= np.linspace(1, 0, 96)
        out.append(w)
    return np.concatenate(out)


def noise(dur, decay, vol=0.6, hold=8):
    n = int(SR * dur)
    r = np.random.RandomState(7).uniform(-1, 1, n // hold + 1).repeat(hold)[:n]
    return r * vol * np.exp(-decay * np.arange(n) / SR)


def N(m):
    return 440 * 2 ** ((m - 69) / 12)


S = {
    "coin": np.concatenate([sq([N(83)], 0.07, vol=0.45), sq([N(88)], 0.38, vol=0.45, decay=7)]),
    "start": sq([N(n) for n in (60, 64, 67, 72, 76, 79)], 0.07, duty=0.25, vol=0.4),
    "go": sq([N(72), N(79), N(84)], 0.09, vol=0.4),
    "powerup": sq([N(n) for n in (60, 64, 67, 72, 64, 67, 72, 76, 67, 72, 76, 84)], 0.05, duty=0.25, vol=0.42),
    "oneup": sq([N(n) for n in (76, 79, 88, 84, 86, 91)], 0.085, vol=0.4),
    "hit": sq([(520, 90)], 0.28, vol=0.5, decay=4) + noise(0.28, 9, 0.3),
    "roar": sq([(110, 55)], 1.2, duty=0.3, vol=0.45, decay=1.2) + noise(1.2, 2.5, 0.35, hold=40),
    "gameover": sq([N(n) for n in (67, 64, 60, 55, 52, 48)], 0.17, vol=0.42, decay=3),
    "explode": noise(0.9, 4.5, 0.75, hold=14),
    "fanfare": sq([N(n) for n in (72, 72, 72, 76, 79, 84)], 0.11, duty=0.25, vol=0.42),
    "blip": sq([N(88)], 0.09, vol=0.45, decay=12),
    "off": sq([(900, 40)], 0.5, vol=0.35, decay=5),
    "click": noise(0.03, 120, 0.7, hold=2),
    "whoosh": noise(0.45, 5, 0.5, hold=30) * np.sin(np.linspace(0, np.pi, int(SR * 0.45))),
}
os.makedirs(os.path.join(proj, "audio", "sfx"), exist_ok=True)
for k, v in S.items():
    with wave.open(os.path.join(proj, "audio", "sfx", k + ".wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.repeat(np.clip(v, -1, 1)[:, None], 2, axis=1) * 32767).astype("<i2").tobytes())
print("[CMV] wrote", len(S), "sound effects to audio/sfx")
