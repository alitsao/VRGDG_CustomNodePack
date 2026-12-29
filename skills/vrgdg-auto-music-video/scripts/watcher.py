"""Watcher for the overnight run. Checks ComfyUI every MIN minutes and EXITS (so Claude gets a notification) on:
  - ComfyUI down twice in a row 60 s apart -> relaunches only if COMFYUI_LAUNCHER is configured, then waits for it;
  - a new FAILED line in the log files given (any line containing FAILED / OOM / Traceback);
  - GPU queue empty AND every log file unchanged for 30 min ("IDLE");
  - the file WORK/WATCH_DONE exists ("DONE").
usage: watcher.py WORK MIN LOGFILE [LOGFILE ...]
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

U = config.COMFY
LAUNCHER = os.environ.get("COMFYUI_LAUNCHER")
work, minutes, logs = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
LOG = os.path.join(work, "watcher.log")


def say(*a):
    line = time.strftime("%I:%M %p ") + " ".join(str(x) for x in a)
    print(line, flush=True)
    open(LOG, "a", encoding="utf-8").write(line + "\n")


def queue():
    try:
        q = json.loads(urllib.request.urlopen(U + "/queue", timeout=30).read())
        return len(q.get("queue_running", [])) + len(q.get("queue_pending", []))
    except Exception:
        return None


def bad_lines():
    out = []
    for f in logs:
        if os.path.isfile(f):
            for l in open(f, encoding="utf-8", errors="ignore"):
                if any(w in l for w in ("FAILED", "OutOfMemory", "OOM", "Traceback")):
                    out.append(l.strip())
    return out


def mtime():
    return max([os.path.getmtime(f) for f in logs if os.path.isfile(f)] or [0])


seen = len(bad_lines())
idle_since = None
say("watching every", minutes, "min:", ", ".join(os.path.basename(f) for f in logs))
while True:
    time.sleep(minutes * 60)
    if os.path.isfile(os.path.join(work, "WATCH_DONE")):
        say("DONE flag found")
        sys.exit(0)
    n = queue()
    if n is None:
        time.sleep(60)
        if queue() is None:
            if not LAUNCHER:
                say("ComfyUI is down. Set COMFYUI_LAUNCHER to enable automatic restart.")
                sys.exit(3)
            launcher = os.path.abspath(LAUNCHER)
            if not os.path.isfile(launcher):
                raise SystemExit("COMFYUI_LAUNCHER does not point to a file.")
            command = [launcher]
            if os.name == "nt" and launcher.lower().endswith((".bat", ".cmd")):
                command = ["cmd", "/d", "/c", launcher]
            say("ComfyUI is down. Starting the configured launcher.")
            subprocess.Popen(command, cwd=os.path.dirname(launcher))
            t0 = time.time()
            while queue() is None and time.time() - t0 < 900:
                time.sleep(15)
            say("RESTARTED" if queue() is not None else "RESTART FAILED (no answer after 15 min)")
            sys.exit(3)
    bad = bad_lines()
    if len(bad) > seen:
        say("NEW FAILURE:", bad[-1][-300:])
        sys.exit(2)
    if n == 0 and time.time() - mtime() > 1800:
        say("IDLE: queue empty and logs unchanged for 30 min")
        sys.exit(4)
    say(f"ok - queue {n}, newest log {int((time.time() - mtime()) / 60)} min old")
