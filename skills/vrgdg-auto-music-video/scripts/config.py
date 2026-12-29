"""Shared paths and the per-project config WORK/project.json for the vrgdg-auto-music-video scripts.

project.json keys (written in step 1, extended as the project goes):
  title            song / video title, e.g. "the original-song example"
  builder_project  Builder project id after setup (setup_project.py may add "_002" when the folder exists)
  frames_folder    output sub-folder for H3 Image sheets and start frames, e.g. "the original-song example frames"
  song_style       YuE2 style caption
  song_seed        the chosen YuE2 take (after step 3)
  singer           singer's name as used in the prompts, e.g. "Lead Singer"
  pad_seconds      silence added after the song for the Builder audio (default 3.0; the last scene ends at song + 1.5 s, so the audio is always longer)
  preset           model preset from presets.py ("ORG 25/8", "SR 25/8", "LCA 50/3", "AF 4/2", "AF+ 4/2"); default SR 25/8.
                   plan.py applies its settings, and its "expect" is the graph check unless project.json overrides keys.
  expect           graph check for the first draft: {"model": ..., "pass2_lora": ..., "self_refine": true,
                   "pass1_steps": 20, "pass1_size": ["1280", "704"], "also": [names the graph must also hold]}
"""
import json
import os
import sys

COMFY_DIR = os.path.abspath(os.environ.get("COMFYUI_DIR") or "ComfyUI")
OUT = os.path.abspath(os.environ.get("COMFYUI_OUTPUT_DIR") or os.path.join(COMFY_DIR, "output"))
COMFY = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
PY = os.environ.get("COMFYUI_PYTHON") or sys.executable
SKILLS = os.environ.get("CLAUDE_SKILLS_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMGREF = os.path.join(SKILLS, "vrgdg-h3-image-ref-video", "scripts")   # common.py, setup_project.py, scribe.py
FILM = os.path.join(SKILLS, "vrgdg-h3-film", "scripts")                # gen_music.py (yue2_graph), common.py (Comfy)
FRAMES = os.path.join(SKILLS, "vrgdg-h3-start-frames", "scripts", "frames.py")
KEYFILE = os.environ.get("ELEVENLABS_KEY_FILE")
YUE2_ROOT = os.environ.get("YUE2_ROOT")

DEFAULT_EXPECT = {      # filled in by the preset (presets.py); kept for older project.json files
    "model": "Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8",
    "pass2_lora": "minimax_h3_ref2v_turbo_8step_v1.1_768p",
    "self_refine": True,
    "pass1_steps": 25,
    "pass1_size": ["1280", "704"],
}


def load(work):
    """Return WORK/project.json with defaults filled in."""
    c = json.load(open(os.path.join(work, "project.json"), encoding="utf-8"))
    c.setdefault("pad_seconds", 3.0)
    c.setdefault("frames_folder", c["title"] + " frames")
    c.setdefault("builder_project", c["title"])
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import presets
    c["preset"], preset = presets.get(c.get("preset"))
    c["expect"] = {**DEFAULT_EXPECT, **preset["expect"], **c.get("expect", {})}
    return c


def elevenlabs_key():
    key = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()
    if not key and KEYFILE:
        with open(KEYFILE, encoding="utf-8-sig") as handle:
            key = next((line.strip() for line in handle if line.strip()), "")
    if not key:
        raise SystemExit("Set ELEVENLABS_API_KEY or ELEVENLABS_KEY_FILE before using ElevenLabs.")
    return key


def slug(title):
    return title.replace(" ", "_")
