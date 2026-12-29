"""the FX preset FX on COPIES of the scene finals, then the stitch with the real song mix. Originals are never touched.
usage: fx_stitch.py WORK fx [N ...] | WORK stitch [NAME] | WORK plain [NAME]   (plain = the untouched finals)
Each scene is trimmed frame-exactly to its timeline length and center-cropped to 1920x1080 (the Builder writes
1088). The real song (audio/SONG.wav) goes under the joined picture. An existing output is never overwritten."""
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

W = os.path.abspath(sys.argv[1])
sys.argv = [sys.argv[0]] + sys.argv[2:]
CFG = config.load(W)
NODE = os.path.join(config.COMFY_DIR, "custom_nodes", "VRGDG_CustomNodePack", "optional_nodes", "general_utilities",
                    "VRGDG_SavedFX.py")
P = os.path.join(config.OUT, CFG["builder_project"])
V, OUT = os.path.join(P, "rendered_scene_videos"), os.path.join(P, "fx_scenes")
SONG = os.path.join(W, "audio", "SONG.wav")
plan = json.load(open(os.path.join(W, "plan.json"), encoding="utf-8"))["scenes"]


def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                        "stream=width,height,nb_read_frames", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip()
    return [int(x) for x in r.split(",")[:3]]


def fx(ids):
    spec = importlib.util.spec_from_file_location("savedfx", NODE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    st = json.loads(m.PRESET_PATH.read_text(encoding="utf-8-sig"))
    os.makedirs(OUT, exist_ok=True)
    for n in ids:
        src, dst = os.path.join(V, f"video_{n:04d}-audio.mp4"), os.path.join(OUT, f"video_{n:04d}-fx.mp4")
        w, h, _ = probe(src)
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "24", "-i", "-",
                                "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "14",
                                "-pix_fmt", "yuv420p", "-c:a", "copy", dst], stdin=subprocess.PIPE)
        size, i = w * h * 3, 0
        while True:
            buf = dec.stdout.read(size)
            if len(buf) < size:
                break
            enc.stdin.write(m._adjust_bgr(np.frombuffer(buf, np.uint8).reshape(h, w, 3), st, np.random.default_rng(int(st["seed"]) + i)).tobytes())
            i += 1
        enc.stdin.close()
        enc.wait()
        dec.wait()
        print(f"S{n}: {i} frames {w}x{h}", flush=True)


def stitch(plain=False):
    """Frame-exact: every scene trimmed to its own frame count, video joined, then the real mix laid under it."""
    args, fc, parts, total = ["ffmpeg", "-v", "error", "-y"], [], [], 0
    for k, s in enumerate(plan):
        f = os.path.join(V, f"video_{s['n']:04d}-audio.mp4") if plain else os.path.join(OUT, f"video_{s['n']:04d}-fx.mp4")
        want = round(s["end"] * 24) - round(s["start"] * 24)
        w, h, have = probe(f)
        print(s["n"], "frames", have, "want", want, "" if have == want else "  <-- adjusted")
        args += ["-i", f]
        fc.append(f"[{k}:v]fps=24,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={want},setpts=PTS-STARTPTS,crop=1920:1080,setsar=1[v{k}]")
        parts.append(f"[v{k}]")
        total += want
    out = os.path.join(P, sys.argv[2] if len(sys.argv) > 2 else (config.slug(CFG["title"]) + ("_FINAL.mp4" if plain else "_FINAL_FX.mp4")))
    assert not os.path.exists(out), out + " already exists"
    fc.append("".join(parts) + f"concat=n={len(plan)}:v=1:a=0[v]")
    args += ["-i", SONG, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", f"{len(plan)}:a", "-c:v", "libx264", "-preset", "slow",
             "-crf", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-t", f"{total / 24:.4f}", "-movflags", "+faststart", out]
    subprocess.run(args, check=True)
    print(out, total, "frames", total / 24)


if __name__ == "__main__":
    if sys.argv[1] == "fx":
        fx([int(x) for x in sys.argv[2:]] or [s["n"] for s in plan])
    else:
        stitch(plain=sys.argv[1] == "plain")
