"""Shared helpers for the vrgdg-h3-image-ref-video scripts (standard library only)."""
import json
import os
import subprocess
import sys
import urllib.parse

PACK = os.environ.get("VRGDG_NODE_PACK")
COMFY_DIR = os.environ.get("COMFYUI_DIR") or "ComfyUI"
PY = os.environ.get("COMFYUI_PYTHON") or sys.executable
SKILLS = os.environ.get("CLAUDE_SKILLS_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VB = os.path.join(SKILLS, "vrgdg-builder-api", "scripts", "vb.py")
OUTPUT = os.path.abspath(os.environ.get("COMFYUI_OUTPUT_DIR") or os.path.join(COMFY_DIR, "output"))
ENV = {**os.environ, "MSYS_NO_PATHCONV": "1"}


def plan_path(work):
    return os.path.join(work, "plan.json")


def load_plan(work):
    return json.load(open(plan_path(work), encoding="utf-8"))


def save_plan(work, plan):
    json.dump(plan, open(plan_path(work), "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def base(project):
    return "/projects/" + urllib.parse.quote(project)


def api(*args, body=None, work=None):
    """Call the Agent API through vb.py. Returns (exit_code, stdout). body is written to a temp JSON file."""
    cmd = [PY, VB, *args]
    if body is not None:
        tmp = os.path.join(work or os.environ.get("TEMP", "."), "_body.json")
        json.dump(body, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
        cmd += ["--json-file", tmp]
    r = subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=PACK)
    return r.returncode, r.stdout


def api_data(*args, body=None, work=None):
    code, out = api(*args, "--data", body=body, work=work)
    return json.loads(out) if code == 0 and out.strip().startswith(("{", "[")) else None
