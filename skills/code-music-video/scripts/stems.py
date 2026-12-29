"""Optional: vocal and drum stems with the Demucs node of a running ComfyUI (VRGDG_GetStems)
-> audio/stems/vocals.mp3 and drums.mp3. A clean vocal stem makes lyric alignment far more reliable on dense mixes.

  python stems.py <project> [--url http://127.0.0.1:8188]
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project  # noqa: E402

proj, rest = project()
url = rest[rest.index("--url") + 1] if "--url" in rest else "http://127.0.0.1:8188"


def call(path, body=None):
    req = urllib.request.Request(url + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"{}")


tag = os.path.basename(proj).replace(" ", "_")
graph = {
    "1": {"class_type": "VRGDG_GetStems", "inputs": {"model_name": "htdemucs", "device": "auto",
                                                     "audio_file_path": os.path.join(proj, "audio", "song.wav")}},
    "2": {"class_type": "SaveAudioMP3", "inputs": {"audio": ["1", 0], "filename_prefix": f"cmv/{tag}_vocals", "quality": "V0"}},
    "3": {"class_type": "SaveAudioMP3", "inputs": {"audio": ["1", 1], "filename_prefix": f"cmv/{tag}_drums", "quality": "V0"}},
}
pid = call("/prompt", {"prompt": graph})["prompt_id"]
while True:
    hist = call(f"/history/{pid}")
    if pid in hist:
        break
    time.sleep(3)
if hist[pid].get("status", {}).get("status_str") == "error":
    raise SystemExit("[CMV] stem separation failed in ComfyUI: " + json.dumps(hist[pid]["status"])[:800])
for out in hist[pid]["outputs"].values():
    for items in out.values():
        for f in items if isinstance(items, list) else []:
            if isinstance(f, dict) and "filename" in f:
                name = "vocals" if "vocals" in f["filename"] else "drums"
                q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""),
                                            "type": f.get("type", "output")})
                with urllib.request.urlopen(f"{url}/view?{q}", timeout=300) as r, \
                        open(os.path.join(proj, "audio", "stems", name + ".mp3"), "wb") as fh:
                    fh.write(r.read())
                print("[CMV] saved", name)
try:
    call("/free", {"unload_models": True, "free_memory": True})
except Exception:  # freeing memory is a courtesy; a failure must not fail the step
    pass
