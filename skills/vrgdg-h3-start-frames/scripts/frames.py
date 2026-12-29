"""Render H3 Image start frames from WORK/frames.json, one GPU job at a time .

usage:
  frames.py WORK ID [ID ...] [--offset K] [--dry] [--no-sheet] [--no-sound]
  frames.py WORK scene S          (every version id of scene S: S*100 .. S*100+99)

IDs are integers: scene * 100 + version (301 = scene 3 version 1). A lone number below 100 is also fine (1 = scene 1).
Each id renders to output/<out_folder>/s<ID:04d>_NNNNN_.png. The prompt text actually sent is saved in WORK/prompts/.
After the run: one contact sheet per scene (WORK/review/s<scene>.jpg, newest image of each id stacked) and a sound.
--offset K adds K to the seed (a re-roll with the same words). --dry builds and prints, posts nothing.
Standard library only; ffmpeg must be on PATH for the contact sheet.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

COMFY = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFY_DIR = os.path.abspath(os.environ.get("COMFYUI_DIR") or "ComfyUI")
OUTPUT = os.path.abspath(os.environ.get("COMFYUI_OUTPUT_DIR") or os.path.join(COMFY_DIR, "output"))
PACK = os.environ.get("VRGDG_NODE_PACK")
TPL = os.path.join(PACK, "Workflows", "UsedForUIDoNotTouch", "minimax_h3_image_edit_API.json") if PACK else None

# The user's tested H3 Image set. frames.json "settings" overrides any key.
DEFAULTS = {
    "steps": 8, "cfg": 1, "sampler_name": "euler", "scheduler": "beta",
    "loras": [["minimax_h3\\Seedreamstyle_H3_Resume_6K.safetensors", 0.3], ["minimaxh3_image_Enhancer_20.safetensors", 1.0]],
    "width": 5472, "height": 3072, "final_width": 1920, "final_height": 1080,
    "seed_base": 1000000,
}


def load(work):
    return json.load(open(os.path.join(work, "frames.json"), encoding="utf-8"))


def get(path):
    return json.loads(urllib.request.urlopen(COMFY + path, timeout=60).read() or b"{}")


def post(path, body):
    req = urllib.request.Request(COMFY + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read() or b"{}")


def free():
    try:
        post("/free", {"unload_models": True, "free_memory": True})
    except Exception as exc:  # noqa: BLE001
        print("[frames] free failed", exc)


def wait_idle(max_min=30):
    """Never queue behind someone else's job: wait for an empty ComfyUI queue."""
    t0, said = time.time(), False
    while True:
        q = get("/queue")
        if not q.get("queue_running") and not q.get("queue_pending"):
            return True
        if not said:
            print("[frames] ComfyUI is busy, waiting for an empty queue...", flush=True)
            said = True
        if time.time() - t0 > max_min * 60:
            print("[frames] still busy after", max_min, "min - stopped, nothing queued")
            return False
        time.sleep(15)


def expand(text, blocks):
    """Replace {NAME} with blocks[NAME]; repeat so blocks can use other blocks. Unknown names are an error."""
    for _ in range(5):
        new = re.sub(r"\{([A-Z][A-Z0-9_]*)\}", lambda m: blocks[m.group(1)], text)
        if new == text:
            return new
        text = new
    return text


def resolve_ref(name, cfg):
    if os.path.isabs(name) and os.path.isfile(name):
        return name
    for d in (cfg.get("refs_dir", ""), os.path.join(OUTPUT, cfg["out_folder"])):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            return p
    raise SystemExit(f"[frames] reference not found: {name} (looked in refs_dir and the frames folder)")


def build(cfg, fid, offset):
    fr = cfg["frames"][str(fid)]
    st = {**DEFAULTS, **cfg.get("settings", {}), **fr.get("settings", {})}
    text = expand(fr["prompt"], cfg.get("blocks", {}))
    left = re.findall(r"\{[A-Z][A-Z0-9_]*\}", text)
    assert not left, f"unexpanded blocks {left}"
    refs = [resolve_ref(r, cfg) for r in fr.get("refs", [])]
    n_named = len(set(re.findall(r"Picture (\d+)", text)))
    if refs and n_named < len(refs):
        print(f"[frames] WARNING s{fid}: {len(refs)} refs but only {n_named} 'Picture N' named in the prompt")
    seed = int(fr.get("seed", st["seed_base"] + fid)) + offset
    if not TPL:
        raise SystemExit("Set VRGDG_NODE_PACK to the installed Video Builder node pack directory.")
    g = json.load(open(TPL, encoding="utf-8"))
    g["32"]["inputs"]["prompt"] = text
    g["64"]["inputs"]["value"], g["65"]["inputs"]["value"] = st["width"], st["height"]
    g["66"]["inputs"].update({"width": st["final_width"], "height": st["final_height"]})
    lo = {"lora_count": len(st["loras"])}
    for i, (name, strength) in enumerate(st["loras"], 1):
        lo[f"lora_{i}"], lo[f"strength_{i}"] = name, strength
    for i in range(len(st["loras"]) + 1, 21):
        lo[f"lora_{i}"] = "[none]"
    g["80"]["inputs"].update(lo)
    g["38"]["inputs"].update({"steps": st["steps"], "cfg": st["cfg"], "sampler_name": st["sampler_name"],
                              "scheduler": st["scheduler"], "seed": seed})
    for i, p in enumerate(refs, 1):
        g[str(1000 + i)] = {"class_type": "VRGDG_ImageBatchMultiFromPaths",
                            "inputs": {"image_paths": json.dumps([p]), "upscale_method": "bilinear"}}
        g["32"]["inputs"][f"images.image_{i}"] = [str(1000 + i), 0]
    g["79"] = {"class_type": "SaveImage", "inputs": {"images": g["79"]["inputs"]["images"],
                                                     "filename_prefix": f"{cfg['out_folder']}/s{fid:04d}"}}
    return g, text, seed


def render(work, cfg, fid, offset):
    g, text, seed = build(cfg, fid, offset)
    os.makedirs(os.path.join(work, "prompts"), exist_ok=True)
    with open(os.path.join(work, "prompts", f"s{fid:04d}.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"seed {seed}\n\n{text}\n")
    free()
    pid = post("/prompt", {"prompt": g})["prompt_id"]
    t0 = time.time()
    while True:
        time.sleep(3)
        h = get(f"/history/{pid}")
        if pid in h and h[pid].get("status", {}).get("completed") is not None:
            break
        if time.time() - t0 > 900:
            print(f"s{fid:04d} TIMEOUT"); free(); return None
    free()
    imgs = [i for o in h[pid]["outputs"].values() for i in o.get("images", [])]
    if imgs:
        print(f"s{fid:04d} {time.time() - t0:.0f}s seed {seed} OK {imgs[-1]['filename']}", flush=True)
        return imgs[-1]["filename"]
    print(f"s{fid:04d} FAILED " + json.dumps(h[pid]["status"])[-600:], flush=True)
    return None


def newest(folder, fid):
    pat = re.compile(rf"^s{fid:04d}_\d+_\.png$")
    files = [f for f in os.listdir(folder) if pat.match(f)] if os.path.isdir(folder) else []
    return max(files, key=lambda f: os.path.getmtime(os.path.join(folder, f))) if files else None


def sheet(work, cfg, ids):
    folder = os.path.join(OUTPUT, cfg["out_folder"])
    os.makedirs(os.path.join(work, "review"), exist_ok=True)
    for scene in sorted({i // 100 if i >= 100 else i for i in ids}):
        mine = [i for i in ids if (i // 100 if i >= 100 else i) == scene]
        files = [os.path.join(folder, f) for f in (newest(folder, i) for i in mine) if f]
        if not files:
            continue
        out = os.path.join(work, "review", f"s{scene:02d}.jpg")
        args = ["ffmpeg", "-y", "-v", "error"]
        for f in files:
            args += ["-i", f]
        chain = "".join(f"[{k}:v]scale=1180:-2[v{k}];" for k in range(len(files)))
        chain += "".join(f"[v{k}]" for k in range(len(files))) + (f"vstack={len(files)}" if len(files) > 1 else "null")
        subprocess.run(args + ["-filter_complex", chain, "-q:v", "3", out], check=False)
        print("sheet", out, "<-", ", ".join(os.path.basename(f) for f in files))


def ding():
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "1..3|%{[console]::beep(880,250);[console]::beep(1320,350);Start-Sleep -Milliseconds 250};"
                    "(New-Object Media.SoundPlayer 'C:\\Windows\\Media\\tada.wav').PlaySync()"], check=False)


def main():
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    work = a.pop(0)
    flags = {x for x in a if x.startswith("--") and x != "--offset"}
    offset = 0
    if "--offset" in a:
        k = a.index("--offset"); offset = int(a[k + 1]); del a[k:k + 2]
    a = [x for x in a if not x.startswith("--")]
    cfg = load(work)
    if a[:1] == ["scene"]:
        s = int(a[1]); ids = sorted(int(k) for k in cfg["frames"] if s * 100 <= int(k) < s * 100 + 100)
    else:
        ids = [int(x) for x in a]
    missing = [i for i in ids if str(i) not in cfg["frames"]]
    if missing or not ids:
        raise SystemExit(f"[frames] no such frame id(s): {missing or a}")
    if "--dry" in flags:
        for i in ids:
            g, text, seed = build(cfg, i, offset)
            refs = [g[k]["inputs"]["image_paths"] for k in sorted(g) if k.startswith("100")]
            print(f"--- s{i:04d} seed {seed} refs {refs}\n{text}\n")
        return
    if not wait_idle():
        return
    for i in ids:
        render(work, cfg, i, offset)
    if "--no-sheet" not in flags:
        sheet(work, cfg, ids)
    if "--no-sound" not in flags:
        ding()


if __name__ == "__main__":
    main()
