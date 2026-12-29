"""Record the user's pick for a scene and move that scene's other renders out of the frames folder.

usage: approve.py WORK SCENE FILE [--keep]
  FILE  = the approved image's file name in output/<out_folder>/ (e.g. s0302_00001_.png)
  --keep  record only, move nothing
Writes frames.json "approved": {"SCENE": FILE} and appends a line to WORK/STYLE.md.
Every other image of the scene (s<SCENE*100+v>_*.png and s<SCENE:04d>_*.png) moves to
output/<out_folder> - not used/. Nothing is deleted. Images that some frame uses as a reference are never moved.
"""
import json
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import OUTPUT, load  # noqa: E402


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    work, scene, chosen = sys.argv[1], int(sys.argv[2]), os.path.basename(sys.argv[3])
    cfg = load(work)
    folder = os.path.join(OUTPUT, cfg["out_folder"])
    if not os.path.isfile(os.path.join(folder, chosen)):
        raise SystemExit(f"[approve] not found: {os.path.join(folder, chosen)}")
    cfg.setdefault("approved", {})[str(scene)] = chosen
    path = os.path.join(work, "frames.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, path)
    with open(os.path.join(work, "STYLE.md"), "a", encoding="utf-8") as fh:
        fh.write(f"- Approved: image {scene} = {chosen} ({time.strftime('%Y-%m-%d %I:%M %p')})\n")
    print(f"[approve] scene {scene} = {chosen}")
    if "--keep" in sys.argv:
        return
    used_as_ref = {os.path.basename(r) for f in cfg["frames"].values() for r in f.get("refs", [])}
    pat = re.compile(rf"^s(?:{scene:04d}|{scene:02d}\d\d)_\d+_\.png$")
    dest = folder + " - not used"
    moved = []
    for f in sorted(os.listdir(folder)):
        if pat.match(f) and f != chosen and f not in used_as_ref:
            os.makedirs(dest, exist_ok=True)
            shutil.move(os.path.join(folder, f), os.path.join(dest, f))
            moved.append(f)
    print(f"[approve] moved {len(moved)} to {dest}: {', '.join(moved) or '-'}")


if __name__ == "__main__":
    main()
