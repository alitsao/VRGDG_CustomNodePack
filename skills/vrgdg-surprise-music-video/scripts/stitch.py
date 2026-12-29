"""All finished finals in order under the real song.  stitch.py WORK -> output/<Title> finals/<Title>_FINAL.mp4 (an older one is kept)"""
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FPS, OUT, ff, frame_count, probe, project, scenes


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    work = os.path.abspath(sys.argv[1]).replace("\\", "/")
    p, sc = project(work), scenes(work)
    folder, slug, files = f"{OUT}/{p['title']} finals", p["title"].replace(" ", "_"), []
    for a, b in zip(sc, sc[1:]):
        if abs(a["end"] - b["start"]) > 1e-3:
            raise SystemExit(f"gap or overlap between scenes {a['n']} and {b['n']}")
    for s in sc:
        f, want = f"{folder}/{slug}_scene_{s['n']:02d}.mp4", f"1920,1080,{frame_count(s)}"
        if not os.path.isfile(f) or probe(f) != want:
            raise SystemExit(f"scene {s['n']}: {f} is missing or is not {want}")
        files.append(f)
    total, out, lst = sum(frame_count(s) for s in sc), f"{folder}/{slug}_FINAL.mp4", work + "/stitch.txt"
    with open(lst, "w", encoding="utf-8") as fh:
        fh.writelines("file '" + f.replace("'", "'\\''") + "'\n" for f in files)
    if os.path.exists(out):
        os.makedirs(folder + "/old versions", exist_ok=True)
        shutil.move(out, f"{folder}/old versions/{time.strftime('%Y%m%d_%H%M%S')}_{os.path.basename(out)}")
    ff("-f", "concat", "-safe", 0, "-i", lst, "-i", work + "/audio/SONG.wav", "-map", "0:v", "-map", "1:a", "-frames:v", total, "-t", f"{total / FPS:.6f}",
       "-c:v", "libx264", "-preset", "slow", "-crf", 14, "-r", FPS, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", out)
    got = probe(out)
    if got != f"1920,1080,{total}":
        raise SystemExit(f"FAILED {out} is {got}, wanted {total} frames")
    print(out, got, "ok")


if __name__ == "__main__":
    main()
