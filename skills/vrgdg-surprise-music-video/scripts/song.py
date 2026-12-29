"""The song: YuE2 takes, the pick, and Demucs stems.

song.py WORK make SEED [SEED ...]   YuE2 from lyrics.txt + project.json "song_style" -> audio/song_SEED.mp3 (about 10 min each)
song.py WORK use FILE               the picked take, or the user's own song -> audio/SONG.wav
song.py WORK stems                  Demucs htdemucs_ft (VRGDG_GetStems node) -> stems/vocals, drums, bass, other .wav
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, YUE2_ROOT, ff, http, logger, project, run_graph


def node(cls, **inputs):
    """An API node with every widget at its default, then the given inputs."""
    info = http("/object_info/" + cls).get(cls)
    if not info:
        raise SystemExit("ComfyUI node not installed: " + cls)
    out = {}
    for group in ("required", "optional"):
        for name, val in info["input"].get(group, {}).items():
            kind, opts = val[0], (val[1] if len(val) > 1 else {})
            if isinstance(kind, list):
                out[name] = opts.get("default", kind[0] if kind else "")
            elif kind == "COMBO":
                out[name] = opts.get("default", (opts.get("options") or [""])[0])
            elif "default" in opts:
                out[name] = opts["default"]
    return {"class_type": cls, "inputs": {**out, **inputs}}


def yue2(p, lyrics, seed):
    install_settings = {"target_root": YUE2_ROOT} if YUE2_ROOT else {}
    return {"1": node("VRGDG_YuE2Installer", local_files_only=True, memory_budget_gib=24.0, **install_settings),
            "2": node("VRGDG_YuE2Generate", yue2_config=["1", 0], style=p["song_style"], lyrics=lyrics, seed=seed, filename_prefix=f"song_{seed}"),
            "3": {"class_type": "SaveAudioMP3", "inputs": {"audio": ["2", 0], "filename_prefix": f"{p['title']} song/song_{seed}", "quality": "V0"}}}


def main():
    if len(sys.argv) < 3 or sys.argv[2] not in ("make", "use", "stems"):
        raise SystemExit(__doc__)
    work, mode = os.path.abspath(sys.argv[1]).replace("\\", "/"), sys.argv[2]
    p, log = project(work), logger(work + "/song.log")
    os.makedirs(work + "/audio", exist_ok=True)
    os.makedirs(work + "/stems", exist_ok=True)
    if mode == "use":
        ff("-i", sys.argv[3], "-ar", 48000, "-ac", 2, "-c:a", "pcm_s16le", work + "/audio/SONG.wav")
        log("song:", sys.argv[3])
        return
    if mode == "make":
        lyrics = open(work + "/lyrics.txt", encoding="utf-8").read()
        for seed in map(int, sys.argv[3:]):
            g = yue2(p, lyrics, seed)
            for _ in range(3):
                entry, info = run_graph(g, f"YuE2 {seed}", log, limit=10800)
                if entry or info.startswith("REFUSED"):
                    break
            mp3 = [i for o in entry["outputs"].values() for i in o.get("audio", []) if i["filename"].endswith(".mp3")] if entry else []
            if not mp3:
                raise SystemExit(f"FAILED YuE2 {seed}: {info}")
            ff("-i", f"{OUT}/{mp3[-1]['subfolder']}/{mp3[-1]['filename']}", "-c", "copy", f"{work}/audio/song_{seed}.mp3")
            log(f"OK audio/song_{seed}.mp3", info)
        return
    g = {"1": {"class_type": "VRGDG_GetStems", "inputs": {"model_name": "htdemucs_ft", "device": "auto",
                                                          "audio_file_path": os.path.normpath(work + "/audio/SONG.wav")}}}
    names = ("vocals", "drums", "bass", "other")
    for i, name in enumerate(names):
        g[str(10 + i)] = {"class_type": "SaveAudio", "inputs": {"audio": ["1", i], "filename_prefix": f"{p['title']} song/stems/{name}"}}
    entry, info = run_graph(g, "stems", log)
    if not entry:
        raise SystemExit("FAILED stems: " + info)
    for i, name in enumerate(names):
        a = entry["outputs"][str(10 + i)]["audio"][0]
        ff("-i", f"{OUT}/{a['subfolder']}/{a['filename']}", "-c:a", "pcm_s16le", f"{work}/stems/{name}.wav")
    log("OK stems")


if __name__ == "__main__":
    main()
