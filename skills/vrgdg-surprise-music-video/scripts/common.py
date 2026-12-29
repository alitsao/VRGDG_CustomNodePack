"""Shared paths, project files and a crash-proof ComfyUI render call.

WORK/project.json   title, song_style, seed_base, refs (sheet file paths in <Picture N> order), skip_drafts (bool)
WORK/plan.json      {"scenes": [{n, start, end, area, frame, v, shots, mute, hold, extra, props, approved}]}
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
COMFY_DIR = os.path.abspath(os.environ.get("COMFYUI_DIR") or "ComfyUI")
OUT = os.path.abspath(os.environ.get("COMFYUI_OUTPUT_DIR") or os.path.join(COMFY_DIR, "output")).replace(os.sep, "/")
COMFY = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
LAUNCHER = os.environ.get("COMFYUI_LAUNCHER")
KEYFILE = os.environ.get("ELEVENLABS_KEY_FILE")
YUE2_ROOT = os.environ.get("YUE2_ROOT")
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
FPS = 24


def read(path):
    return json.load(open(path, encoding="utf-8"))


def write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def project(work):
    p = read(work + "/project.json")
    for k in ("title", "seed_base"):
        if not p.get(k):
            raise SystemExit(f"project.json needs '{k}'")
    return p


def scenes(work):
    return read(work + "/plan.json")["scenes"]


def frame_count(s):
    return round(s["end"] * FPS) - round(s["start"] * FPS)


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def probe(video):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,nb_frames", "-of", "csv=p=0", video],
                          capture_output=True, text=True).stdout.strip()


def http(path, body=None, timeout=120):
    r = urllib.request.Request(COMFY + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read() or b"{}")


def queue():
    try:
        return http("/queue", timeout=30)
    except Exception:
        return None


def alive():
    """True while the ComfyUI process exists, even when it is too busy to answer."""
    q = "@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*ComfyUI\\main.py*' }).Count"
    return subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True).stdout.strip() != "0"


def ensure_up(log=print):
    """Wait for ComfyUI; start it with the user's own launcher only when its process is gone."""
    t0, starts = time.time(), 0
    while queue() is None:
        if not LAUNCHER or os.name != "nt":
            raise SystemExit(f"ComfyUI is not responding at {COMFY}. Start your local ComfyUI server.")
        if not alive():
            if starts == 3:
                raise SystemExit("FAILED ComfyUI did not come back after 3 starts")
            starts += 1
            log("ComfyUI is not running, starting it, try", starts)
            launcher = os.path.abspath(os.path.expanduser(LAUNCHER))
            if not os.path.isfile(launcher):
                raise SystemExit("Set COMFYUI_LAUNCHER to the path of your launcher.")
            subprocess.Popen([launcher], cwd=os.path.dirname(launcher), creationflags=subprocess.CREATE_NO_WINDOW)
            time.sleep(60)
        elif time.time() - t0 > 2400:
            raise SystemExit("FAILED ComfyUI is running but has not answered for 40 min")
        time.sleep(10)


def clear():
    for p, b in (("/vrgdg/resource-monitor/clear-memory", {}), ("/free", {"unload_models": True, "free_memory": True})):
        try:
            http(p, b)
        except Exception:
            pass
    time.sleep(4)


def wait_idle(log=print):
    said = False
    while True:
        ensure_up(log)
        q = queue()
        if q is not None and not q["queue_running"] and not q["queue_pending"]:
            return
        if not said:
            log("ComfyUI is busy with another job, waiting")
            said = True
        time.sleep(15)


def run_graph(graph, label, log=print, limit=5400):
    """One job, memory cleared before and after. Returns (history entry or None, message)."""
    wait_idle(log)
    clear()
    try:
        r = http("/prompt", {"prompt": graph})
    except urllib.error.HTTPError as e:
        return None, "REFUSED " + e.read().decode()[:1500]
    except Exception as e:
        return None, f"could not queue: {e}"
    pid, t0, down, lost = r["prompt_id"], time.time(), 0, 0
    log(label, "queued", pid)
    while True:
        time.sleep(3)
        try:
            h = http("/history/" + pid, timeout=60)
            down = 0
        except Exception:
            down += 1
            if down % 12 == 0 and LAUNCHER and os.name == "nt" and not alive():
                ensure_up(log)
                return None, "ComfyUI crashed during the render"
            continue
        if pid in h and h[pid].get("status", {}).get("completed") is not None:
            break
        q = queue()
        if q is not None:
            lost = 0 if any(pid in x for x in q["queue_running"] + q["queue_pending"]) else lost + 1
            if lost > 8:
                return None, "the job disappeared (ComfyUI was restarted)"
        if time.time() - t0 > limit:
            try:
                http("/interrupt", {"prompt_id": pid})
            except Exception:
                pass
            return None, f"over {limit // 60} min, stopped"
    clear()
    st = h[pid]["status"]
    if st["status_str"] != "success":
        e = [m[1] for m in st.get("messages", []) if m[0] == "execution_error"]
        return None, (f"{e[0].get('node_type')}: {e[0].get('exception_message')}" if e else json.dumps(st))[:700]
    return h[pid], f"{(time.time() - t0) / 60:.1f} min"


def logger(path):
    def log(*a):
        s = time.strftime("%I:%M %p ") + " ".join(map(str, a))
        print(s, flush=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(s + "\n")
    return log
