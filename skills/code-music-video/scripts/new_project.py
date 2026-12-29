"""Create a video project: folders, the song as audio/song.wav, lyrics.txt, and the page starter in web/.

  python new_project.py <project folder> <song file> [lyrics.txt]
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SKILL_DIR, ffmpeg, project  # noqa: E402

proj, rest = project()
if not rest:
    raise SystemExit(__doc__)
for d in ("web/img", "audio/sfx", "audio/stems", "logs", "final", "tools"):
    os.makedirs(os.path.join(proj, d), exist_ok=True)
subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", rest[0], "-ar", "48000", "-ac", "2",
                os.path.join(proj, "audio", "song.wav")], check=True)
if len(rest) > 1:
    shutil.copy2(rest[1], os.path.join(proj, "lyrics.txt"))
for name in ("index.html", "engine.js"):
    dst = os.path.join(proj, "web", name)
    if not os.path.isfile(dst):
        shutil.copy2(os.path.join(SKILL_DIR, "assets", name), dst)
print(f"[CMV] project ready: {proj}")
print("[CMV] next: write lyrics.txt (one sung line per row, no section tags), then analyze.py")
