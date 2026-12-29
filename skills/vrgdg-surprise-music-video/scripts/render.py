"""Drafts, approvals and finals.

render.py WORK draft N [N ...]        2-step drafts of the scenes at their current "v" (about 3 min each)
render.py WORK approve N [N ...]      the user's OK: the final will use exactly this draft's frozen inputs
render.py WORK final [N ...]          all pass 1s (25 steps), then all pass 2s (4 steps). Finished passes are skipped, so re-run to resume
  --check        build and check every graph, queue nothing
A file WORK/STOP ends the run before its next render.
  --open         open each finished draft in the player

Each scene version is frozen in WORK/scenes/sNN_vV (prompt, start frame, refs, audio). Changed anything? Raise "v" in plan.json.
Same seed for every version of a scene (seed_base + 100 * scene), so a changed word changes only what it says.
"""
import hashlib
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive_audio
from common import ASSETS, FPS, OUT, clear, ff, frame_count, http, logger, probe, project, queue, read, run_graph, scenes, write

MODEL = "Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8.safetensors"
TURBO = "minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16.safetensors"
TWO_STEP = "PiH3\\minimax_pi_h3_2step_fl2va_pruned_rank_64_fp16.safetensors"


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def package(work, p, s, v, root=None):
    """Freeze one scene version. An existing package must still match its sources."""
    n = s["n"]
    d = f"{root or work + '/scenes'}/s{n:02d}_v{v}"
    prompt = f"{work}/video_prompts/s{n:02d}_v{v}.txt"
    frame = s["frame"] if os.path.isabs(s["frame"]) else f"{OUT}/{p['title']} frames/{s['frame']}"
    refs = list(p.get("refs", [])) + list(s.get("props", []))
    if not refs:
        raise SystemExit("project.json needs 'refs': the picked character sheet")
    for f in [prompt, frame, *refs]:
        if not os.path.isfile(f):
            raise SystemExit(f"scene {n}: missing file {f}")
    spec = {"n": n, "v": v, "start": s["start"], "end": s["end"], "frames": frame_count(s), "extra": float(s.get("extra", 0)),
            "mute": s.get("mute", []), "hold": s.get("hold", []), "seed": int(s.get("seed", p["seed_base"] + 100 * n)),
            "prompt_md5": md5(prompt), "frame_md5": md5(frame), "refs_md5": [md5(r) for r in refs]}
    if os.path.isfile(d + "/scene.json"):
        old = read(d + "/scene.json")
        diff = [k for k in spec if old.get(k) != spec[k]]
        if diff:
            raise SystemExit(f"scene {n} v{v} was already packed with other inputs ({', '.join(diff)}): raise its \"v\" in plan.json")
        return d, old
    os.makedirs(d, exist_ok=True)
    shutil.copy2(prompt, d + "/prompt.txt")
    ff("-i", frame, "-vf", "scale=1920:1080:flags=lanczos,crop=1920:1056:0:12", d + "/start_1920x1056.png")
    ff("-i", d + "/start_1920x1056.png", "-vf", "scale=1280:704:flags=lanczos", d + "/start_1280x704.png")
    spec["refs"] = [shutil.copy2(r, f"{d}/picture_{i}{os.path.splitext(r)[1]}") for i, r in enumerate(refs, 1)]
    drive_audio.build(work, d, spec)
    write(d + "/scene.json", spec)
    return d, spec


def fill(g, d, spec, start):
    g["138"]["inputs"]["value"] = open(d + "/prompt.txt", encoding="utf-8").read().strip()
    g["132"]["inputs"]["value"] = round(spec["frames"] / FPS + spec["extra"], 3)
    g["180"]["inputs"]["image_paths"] = json.dumps([f"{d}/{start}"] + [r.replace("\\", "/") for r in spec["refs"]])
    g["171"]["inputs"]["audio_file"] = os.path.normpath(d + "/drive.wav")
    for node in g.values():
        if node["class_type"] == "VRGDG_MiniMaxH3ImageReferenceToVideo":
            for i in range(len(spec["refs"])):
                node["inputs"][f"ref_images.ref_image_{i}"] = ["180", i + 1]


def pass1(p, d, spec, steps):
    g = read(ASSETS + "/pass1.json")
    fill(g, d, spec, "start_1280x704.png")
    g["129"]["inputs"]["noise_seed"] = g["9420"]["inputs"]["seed"] = spec["seed"]
    g["124"]["inputs"]["steps"] = g["9420"]["inputs"]["steps"] = steps
    tag = f"s{spec['n']:02d}_v{spec['v']}"
    if steps == 2:
        g["142"]["inputs"]["filename_prefix"] = f"{p['title']} drafts/{tag}"
        g["draft_save"]["inputs"]["checkpoint_path"] = os.path.normpath(d + "/draft_2step.pt")
    else:                                              # the final never uses the 2-step LoRA or its latent
        del g["9201"]
        g["9202"]["inputs"]["model"] = ["141", 0]
        g["142"]["inputs"]["filename_prefix"] = f"{p['title']} finals/pass 1/{tag}"
        g["draft_save"]["inputs"]["checkpoint_path"] = os.path.normpath(d + "/pass1.pt")
    return g


def pass2(p, d, spec):
    g = read(ASSETS + "/pass2.json")
    fill(g, d, spec, "start_1920x1056.png")
    g["125"]["inputs"]["checkpoint_path"] = os.path.normpath(d + "/pass1.pt")
    g["211"]["inputs"]["noise_seed"] = spec["seed"] + 50000
    g["142"]["inputs"]["filename_prefix"] = f"{p['title']} finals/pass 2/s{spec['n']:02d}_v{spec['v']}"
    return g


def problems(g, kind, spec):
    bad, inp = [], lambda k: g[k]["inputs"]
    for k, node in g.items():
        for a, v in node["inputs"].items():
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str) and isinstance(v[1], int) and v[0] not in g:
                bad.append(f"{k}.{a} points at missing node {v[0]}")
    loras = [x["inputs"]["lora_name"] for x in g.values() if "Lora" in x["class_type"]]
    if inp("141")["model_name"] != MODEL:
        bad.append("wrong model")
    if [inp("186")["expression"], inp("187")["expression"]] != ["1280", "704"]:
        bad.append("wrong size")
    if kind == "pass2":
        if loras != [TURBO] or (inp("190")["value"], inp("191")["value"], inp("185")["value"], inp("184")["value"]) != (4, 0.3, 1.5, 1080):
            bad.append("pass 2 settings")
    else:
        want = (2, [TWO_STEP]) if kind == "draft" else (25, [])
        if (inp("124")["steps"], loras) != want or inp("9420")["steps"] != want[0] or inp("125")["sampler"] != ["9420", 0]:
            bad.append("pass 1 settings")
        if inp("129")["noise_seed"] != spec["seed"]:
            bad.append("seed")
    for f in json.loads(inp("180")["image_paths"]) + [inp("171")["audio_file"]]:
        if not os.path.isfile(f):
            bad.append("missing file " + f)
    for i in range(len(spec["refs"])):
        if f"<Picture {i + 1}>" not in inp("138")["value"]:
            bad.append(f"the prompt never names <Picture {i + 1}>")
    return bad


def installed(g):
    """Missing node classes and model files, when ComfyUI is up (read-only)."""
    bad = []
    for c in {x["class_type"] for x in g.values()}:
        info = http("/object_info/" + c).get(c)
        if not info:
            bad.append("node not installed: " + c)
            continue
        spec = {**info["input"].get("required", {}), **info["input"].get("optional", {})}
        for x in (x for x in g.values() if x["class_type"] == c):
            for k, v in x["inputs"].items():
                if k.endswith("_name") and isinstance(v, str) and k in spec:
                    opts = spec[k][0] if isinstance(spec[k][0], list) else (spec[k][1] if len(spec[k]) > 1 else {}).get("options", [])
                    if opts and v not in opts:
                        bad.append("file not found: " + v)
    return bad


def video_of(entry):
    v = [i["fullpath"] for o in entry["outputs"].values() for i in o.get("gifs", []) if i.get("fullpath", "").endswith("-audio.mp4")]
    return v[-1] if v else None


def finish(video, d, spec, out, crf):
    """Exact scene length and the real song slice, whatever audio drove the lips."""
    t = spec["frames"] / FPS
    tmp = out + ".tmp.mp4"
    ff("-i", video, "-i", d + "/real.wav", "-map", "0:v", "-map", "1:a", "-frames:v", spec["frames"], "-t", f"{t:.6f}", "-c:v", "libx264",
       "-preset", "slow", "-crf", crf, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", tmp)
    got = probe(tmp).split(",")[-1]
    if got != str(spec["frames"]):
        raise SystemExit(f"FAILED {out}: {got} frames, wanted {spec['frames']}")
    os.replace(tmp, out)


def sheets(video, d, kind, spec):
    """4 pictures a second with times, plus the last second and a half frame by frame."""
    t = "drawtext=text='%{pts\\:flt}':fontsize=22:fontcolor=yellow:x=5:y=5"
    ff("-i", video, "-vf", f"fps=4,scale=480:-2,{t},tile=6x{max(1, -(-spec['frames'] // 36))}", "-frames:v", 1, f"{d}/{kind}_sheet.jpg")
    ff("-ss", max(0, spec["frames"] / FPS - 1.5), "-i", video, "-vf", "fps=12,scale=480:-2,tile=5x4", "-frames:v", 1, f"{d}/{kind}_end.jpg")
    return f"{d}/{kind}_sheet.jpg"


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[1] not in ("draft", "approve", "final"):
        raise SystemExit(__doc__)
    work, mode, check = os.path.abspath(a[0]).replace("\\", "/"), a[1], "--check" in a
    p, all_s = project(work), {s["n"]: s for s in scenes(work)}
    nums = [int(x) for x in a[2:] if x.isdigit()] or (sorted(all_s) if mode == "final" else [])
    if not nums or any(n not in all_s for n in nums):
        raise SystemExit(f"give scene numbers that are in plan.json, got {nums}")
    log = logger(work + "/render.log")

    if mode == "approve":
        plan = read(work + "/plan.json")
        for s in plan["scenes"]:
            if s["n"] in nums:
                if not os.path.isfile(f"{work}/scenes/s{s['n']:02d}_v{s['v']}/draft.json"):
                    raise SystemExit(f"scene {s['n']} v{s['v']} has no finished draft")
                s["approved"] = s["v"]
                log(f"APPROVED s{s['n']:02d} v{s['v']}")
        write(work + "/plan.json", plan)
        return

    skip = bool(p.get("skip_drafts"))
    if mode == "final" and not skip:
        waiting = [n for n in nums if not all_s[n].get("approved")]
        if waiting:
            raise SystemExit(f"not approved yet: scenes {waiting}. The user approves drafts first (or asks for skip_drafts)")
    root = work + "/_check" if check else None
    jobs = []
    for n in nums:
        s = all_s[n]
        v = s["v"] if mode == "draft" or skip else s["approved"]
        if mode == "final" and not skip and not check:
            d = f"{work}/scenes/s{n:02d}_v{v}"
            jobs.append((n, d, read(d + "/scene.json")))
        else:
            jobs.append((n, *package(work, p, s, v, root)))
    if check:
        try:
            up = queue() is not None
            for n, d, spec in jobs:
                for kind in (("draft",) if mode == "draft" else ("pass1", "pass2")):
                    g = pass2(p, d, spec) if kind == "pass2" else pass1(p, d, spec, 2 if kind == "draft" else 25)
                    bad = problems(g, kind, spec) + (installed(g) if up else [])
                    print(f"s{n:02d} {kind}:", bad or ("ok" if up else "ok (ComfyUI is not running, nodes and models not checked)"))
        finally:
            shutil.rmtree(root, ignore_errors=True)
        return

    def job(n, d, spec, kind, build, done):
        g = build()
        bad = problems(g, kind, spec)
        if bad:
            raise SystemExit(f"FAILED GRAPH s{n:02d} {kind}: {bad}")
        write(f"{d}/graph_{kind}.json", g)
        for _ in range(4 if kind == "pass2" else 3):
            if os.path.exists(work + "/STOP"):
                clear()
                raise SystemExit("stopped: WORK/STOP exists (delete it to go on)")
            entry, info = run_graph(g, f"s{n:02d} v{spec['v']} {kind}", log)
            video = video_of(entry) if entry else None
            log(f"s{n:02d} {kind}", "OK" if video else "FAILED", info)
            if video or info.startswith("REFUSED"):
                break
        if not video:
            return False
        rec = {"video": video, "time": info}
        if kind == "draft":
            out = f"{OUT}/{p['title']} drafts/scene_{n:02d}_v{spec['v']}_draft.mp4"
            finish(video, d, spec, out, 16)
        elif kind == "pass2":
            out = f"{OUT}/{p['title']} finals/{p['title'].replace(' ', '_')}_scene_{n:02d}.mp4"
            if os.path.exists(out):
                old = f"{OUT}/{p['title']} finals/old versions"
                os.makedirs(old, exist_ok=True)
                shutil.move(out, f"{old}/{time.strftime('%Y%m%d_%H%M%S')}_{os.path.basename(out)}")
            finish(video, d, spec, out, 14)
        else:
            out = video
        rec.update(out=out, probe=probe(out), sheet=sheets(out, d, kind, spec))
        write(done, rec)
        log("  ", out, rec["probe"], rec["sheet"])
        if kind == "draft" and "--open" in a:
            os.startfile(os.path.normpath(out))
        return True

    failed = []
    if mode == "draft":
        for n, d, spec in jobs:
            done = d + "/draft.json"
            if not os.path.isfile(done) and not job(n, d, spec, "draft", lambda: pass1(p, d, spec, 2), done):
                failed.append(n)
    else:
        for _ in (1, 2):                               # a second round picks up anything that failed
            failed = []
            for kind in ("pass1", "pass2"):
                for n, d, spec in jobs:
                    done = f"{d}/{kind}.json"
                    if os.path.isfile(done):
                        continue
                    if kind == "pass2" and not os.path.isfile(d + "/pass1.json"):
                        failed.append(n)
                        continue
                    if not job(n, d, spec, kind, lambda: pass2(p, d, spec) if kind == "pass2" else pass1(p, d, spec, 25), done):
                        failed.append(n)
            if not failed:
                break
    clear()
    log(f"FAILED scenes {sorted(set(failed))}" if failed else f"ALL DONE {mode} {nums}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
