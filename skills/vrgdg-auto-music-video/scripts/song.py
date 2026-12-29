"""YuE2 song takes from WORK/lyrics.txt and project.json "song_style".

usage: song.py WORK SEED [SEED ...]   -> WORK/audio/song_SEED.mp3
Then pick a take (see SKILL.md step 3) and run: song.py WORK --pick SEED
  -> audio/SONG.mp3, audio/SONG.wav and audio/render_audio.wav (SONG + pad_seconds of silence, the Builder's audio).
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

sys.path.insert(0, config.FILM)
from common import Comfy  # noqa: E402
from gen_music import yue2_graph  # noqa: E402


def pick(work, seed):
    cfg = config.load(work)
    a = os.path.join(work, "audio")
    src = os.path.join(a, f"song_{seed}.mp3")
    shutil.copy2(src, os.path.join(a, "SONG.mp3"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ar", "48000", "-ac", "2", os.path.join(a, "SONG.wav")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(a, "SONG.wav"), "-af",
                    f"apad=pad_dur={cfg['pad_seconds']}", os.path.join(a, "render_audio.wav")], check=True)
    print("[VRGDG] picked", seed, "->", os.path.join(a, "SONG.wav"), "+ render_audio.wav")


def main():
    work = os.path.abspath(sys.argv[1])
    if sys.argv[2] == "--pick":
        return pick(work, int(sys.argv[3]))
    if not config.YUE2_ROOT:
        raise SystemExit("Set YUE2_ROOT to the YuE2 directory before generating a song.")
    cfg = config.load(work)
    os.makedirs(os.path.join(work, "audio"), exist_ok=True)
    os.makedirs(os.path.join(work, "logs"), exist_ok=True)
    c = Comfy(config.COMFY, os.path.join(work, "logs", "song.log"))
    lyrics = open(os.path.join(work, "lyrics.txt"), encoding="utf-8").read()
    for seed in [int(s) for s in sys.argv[2:]]:
        g = yue2_graph(c, config.YUE2_ROOT, {"caption": cfg["song_style"], "lyrics": lyrics}, seed,
                       f"{config.slug(cfg['title']).lower()}/song_{seed}")
        e = c.run(g, f"yue2 seed {seed}", timeout=3 * 3600)
        for o in e.get("outputs", {}).values():
            for lst in o.values():
                for it in lst if isinstance(lst, list) else []:
                    if isinstance(it, dict) and it.get("filename", "").lower().endswith(".mp3"):
                        c.log("saved " + c.fetch_output(it, os.path.join(work, "audio", f"song_{seed}.mp3")))
    c.free(unload_models=True)


if __name__ == "__main__":
    main()
