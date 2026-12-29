"""Split the chosen song with the VRGDG stem separator node (VRGDG_GetStems, Demucs htdemucs_ft).

usage: stems.py WORK   (reads WORK/audio/SONG.wav) -> WORK/stems/{vocals,drums,bass,other}.wav
"""
import glob
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402


def post(path, body):
    r = urllib.request.Request(config.COMFY + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=120).read() or b"{}")


def main():
    work = os.path.abspath(sys.argv[1])
    cfg = config.load(work)
    song = os.path.join(work, "audio", "SONG.wav")
    prefix = f"{cfg['frames_folder']}/stems"
    g = {"1": {"class_type": "VRGDG_GetStems", "inputs": {"model_name": "htdemucs_ft", "device": "auto", "audio_file_path": song}}}
    for i, name in enumerate(("vocals", "drums", "bass", "other")):
        g[str(10 + i)] = {"class_type": "SaveAudio", "inputs": {"audio": ["1", i], "filename_prefix": f"{prefix}/{name}"}}
    post("/free", {"unload_models": True, "free_memory": True})
    pid = post("/prompt", {"prompt": g})["prompt_id"]
    while True:
        time.sleep(5)
        h = json.loads(urllib.request.urlopen(f"{config.COMFY}/history/{pid}", timeout=60).read() or b"{}")
        if pid in h and h[pid].get("status", {}).get("completed") is not None:
            break
    post("/free", {"unload_models": True, "free_memory": True})
    if not h[pid]["status"].get("completed"): raise RuntimeError("Stem extraction failed")
    print("[VRGDG] stems", h[pid]["status"].get("status_str"))
    os.makedirs(os.path.join(work, "stems"), exist_ok=True)
    for name in ("vocals", "drums", "bass", "other"):
        f = max(glob.glob(os.path.join(config.OUT, cfg["frames_folder"], "stems", f"{name}_*.flac")), key=os.path.getmtime)
        dst = os.path.join(work, "stems", f"{name}.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-c:a", "pcm_s16le", dst], check=True)
        print(name, dst)


if __name__ == "__main__":
    main()

