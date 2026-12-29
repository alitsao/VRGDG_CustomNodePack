"""What has been made before, so the new idea is nothing like it.  past_projects.py -> each project's title, notes and first lyrics"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT

library = os.environ.get("VRGDG_PROJECT_LIBRARY")
projects = glob.glob(os.path.join(OUT, "*", "_claude_work"))
if library:
    projects.extend(glob.glob(os.path.join(library, "*", "_claude_work")))
for w in sorted(set(projects), key=os.path.getmtime, reverse=True):
    print("\n##", os.path.basename(os.path.dirname(w)))
    for f, n in (("NOTES.md", 600), ("HANDOFF.md", 300), ("lyrics.txt", 160)):
        if os.path.isfile(f"{w}/{f}"):
            with open(f"{w}/{f}", encoding="utf-8", errors="ignore") as fh:
                print(f"{f}:", " ".join(fh.read(n).split()))
sys.stdout.flush()
