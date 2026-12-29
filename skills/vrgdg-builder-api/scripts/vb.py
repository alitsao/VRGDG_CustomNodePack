"""Tiny client for the VRGDG Agent API (/vrgdg/api/v1). Python 3.9+ standard library only.

Usage:
  python vb.py GET  /health
  python vb.py GET  /projects/MySong/summary
  python vb.py PATCH /projects/MySong/settings --json '{"minimax_h3": {"render_pass": "two_pass"}}' --if-match auto
  python vb.py POST /projects/MySong/scenes/3/video/render --json '{"mode": "minimax_h3"}' --wait
  python vb.py POST /projects/MySong/minimax-prompts --json-file body.json --wait
  python vb.py WAIT <job_id>          # follow a job that is already running
  python vb.py BUSY                   # exit 1 (and say why) if ComfyUI or the API queue is busy

--if-match auto reads the project's current revision first (409 means someone saved in between).
--wait follows a 202 job: prints new log lines, ends on succeeded/failed/cancelled/interrupted,
and exits 1 unless it succeeded. Output is the JSON envelope (data only with --data).
Env: VRGDG_API_URL (default http://127.0.0.1:8188/vrgdg/api/v1), VRGDG_API_TOKEN.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("VRGDG_API_URL", "http://127.0.0.1:8188/vrgdg/api/v1").rstrip("/")
TOKEN = os.environ.get("VRGDG_API_TOKEN", "")
FINAL = {"succeeded", "failed", "cancelled", "interrupted"}


def call(method, path, body=None, if_match=None, timeout=120):
    url = BASE + (path if path.startswith("/") else "/" + path)
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method.upper())
    req.add_header("Accept", "application/json")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    if if_match is not None:
        req.add_header("If-Match", str(if_match))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        status = exc.code
    except urllib.error.URLError as exc:
        return 0, {"ok": False, "error": {"code": "UNREACHABLE", "message": f"{exc.reason} - is ComfyUI running at {BASE}?"}}
    try:
        return status, json.loads(raw) if raw else {}
    except ValueError:
        return status, {"ok": False, "error": {"code": "NOT_JSON", "message": raw[:500]}}


def project_revision(path):
    match = re.match(r"^/?projects/([^/]+)", path)
    if not match:
        sys.exit("--if-match auto needs a /projects/{pid}/... path")
    _, env = call("GET", f"/projects/{match.group(1)}/summary")
    rev = env.get("revision")
    if rev is None and isinstance(env.get("data"), dict):
        rev = env["data"].get("revision")
    if rev is None:
        sys.exit(f"Could not read the project revision: {json.dumps(env)[:400]}")
    return rev


def wait_job(job_id, poll=5.0):
    since = 0
    while True:
        _, log = call("GET", f"/jobs/{job_id}/log?since={since}")
        for entry in (log.get("data") or {}).get("logs") or []:
            since = max(since, int(entry.get("seq") or since))
            print(f"  [{entry.get('level', 'info')}] {entry.get('message', '')}", file=sys.stderr)
        _, env = call("GET", f"/jobs/{job_id}")
        job = env.get("data") or {}
        status = job.get("status")
        if status in FINAL:
            return env
        prog = job.get("progress") or {}
        print(f"  [{status}] {prog.get('percent', '')}% {prog.get('stage', '')}", file=sys.stderr)
        time.sleep(poll)


def busy():
    reasons = []
    _, health = call("GET", "/health")
    data = health.get("data") or {}
    if not health.get("ok"):
        reasons.append("API not healthy: " + json.dumps(health)[:200])
    elif data.get("queue_depth"):
        reasons.append(f"ComfyUI queue has {data['queue_depth']} item(s) (the user may be rendering)")
    _, queue = call("GET", "/queue")
    q = queue.get("data") or {}
    if q.get("gpu_running") or q.get("gpu_queued"):
        reasons.append(f"API GPU jobs running={q.get('gpu_running')} queued={q.get('gpu_queued')} "
                       f"active={q.get('active_job_id')}")
    return reasons


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    method = argv[0].upper()
    if method == "BUSY":
        reasons = busy()
        print("busy: " + "; ".join(reasons) if reasons else "idle")
        sys.exit(1 if reasons else 0)
    if method == "WAIT":
        env = wait_job(argv[1])
        print(json.dumps(env, indent=2, ensure_ascii=False))
        sys.exit(0 if (env.get("data") or {}).get("status") == "succeeded" else 1)

    path, rest = argv[1], argv[2:]
    body, if_match, wait, data_only = None, None, False, False
    i = 0
    while i < len(rest):
        arg = rest[i]
        if arg == "--json":
            body = json.loads(rest[i + 1]); i += 1
        elif arg == "--json-file":
            with open(rest[i + 1], "r", encoding="utf-8") as handle:
                body = json.load(handle)
            i += 1
        elif arg == "--if-match":
            if_match = rest[i + 1]; i += 1
        elif arg == "--wait":
            wait = True
        elif arg == "--data":
            data_only = True
        else:
            sys.exit(f"Unknown argument: {arg}")
        i += 1
    if if_match == "auto":
        if_match = project_revision(path)
    if method in ("POST", "PUT", "PATCH") and body is None:
        body = {}

    status, env = call(method, path, body, if_match)
    job_id = (env.get("data") or {}).get("job_id") if isinstance(env.get("data"), dict) else None
    if wait and job_id:
        print(f"job {job_id} started", file=sys.stderr)
        env = wait_job(job_id)
        status = 200 if (env.get("data") or {}).get("status") == "succeeded" else 500
    out = env.get("data") if data_only and env.get("ok") else env
    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(0 if env.get("ok") and status < 400 else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
