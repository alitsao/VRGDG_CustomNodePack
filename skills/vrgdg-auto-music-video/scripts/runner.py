"""Self-driving draft / finalize queue for one Builder project. One GPU job at a time.
usage: runner.py WORK   (in the background, >> WORK/runner.log; watcher.py watches it)
The scene prompt sent to H3 = "detailed_description:" + one [Shot n] block per shot, at the plan's lyric cut
times (plan.json scene "times"; even cuts only when a scene has none). The first draft's real graph is checked
against project.json "expect"; a mismatch writes WORK/ABORT and stops the queue.

tasks.txt  : one task per line, "draft N" or "finalize N" (append to add; redo = another "draft N").
done.log   : "<line index>\t<time>\t<task>\t<OK|FAILED>\t<info>" per finished task.
Drafts always run before finalizes (a draft never waits behind pass 2). Memory is freed before and after every
render, and before every pass 2. Feedforward on both passes for scenes longer than 8 s. Start frames are checked by
file content before each draft. The Builder header "music-video style" is swapped to "cinematic style".
Stops when tasks are all done and STOP exists (or keeps polling every 20 s).
"""
import filecmp
import glob
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

sys.path.insert(0, config.IMGREF)
from common import api, api_data, base  # noqa: E402

W = os.path.abspath(sys.argv[1])
CFG = config.load(W)
PROJ = CFG["builder_project"]
B = base(PROJ)
OUT = config.OUT
SESSION = os.path.join(OUT, PROJ, "vrgdg_builder_session.json")
TASKS, DONE = os.path.join(W, "tasks.txt"), os.path.join(W, "done.log")


def log(*a):
    print(time.strftime("%I:%M%p"), *a, flush=True)


def free():
    t0 = time.time()  # ComfyUI may be restarting after a crash (the watcher relaunches it): wait up to 20 min
    while time.time() - t0 < 1200:
        try:
            urllib.request.urlopen(config.COMFY + "/queue", timeout=20).read()
            break
        except Exception:
            time.sleep(20)
    try:
        req = urllib.request.Request(config.COMFY + "/free", data=b'{"unload_models":true,"free_memory":true}',
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=120).read()
        time.sleep(3)
    except Exception as e:
        log("free failed", e)


def plan():
    """Rebuild plan.json from plan.py; if plan.py errors, log it and keep going on the last good plan.json."""
    r = subprocess.run([sys.executable, os.path.join(W, "plan.py")], cwd=W, capture_output=True, text=True)
    if r.returncode:
        log("plan.py FAILED - using the last good plan.json:", (r.stderr or r.stdout).strip().splitlines()[-1:])
    return json.load(open(os.path.join(W, "plan.json"), encoding="utf-8"))


def session():
    return json.load(open(SESSION, encoding="utf-8"))


def selected_frame(seg):
    h = seg.get("image_history") or []
    if h:
        return h[max(0, min(len(h) - 1, int(seg.get("image_history_index") or 0)))]
    return seg.get("approved_image_path") or seg.get("custom_image_path") or ""


def set_start_frame(n, want):
    api("POST", f"{B}/scenes/{n}/image/approve", "--if-match", "auto", body={"image_path": want}, work=W)
    seg = session()["segments"][n - 1]
    hist = seg.get("image_history") or []
    for i, h in enumerate(hist):  # select by content after approve (approve can reorder / copy the file)
        if os.path.isfile(h) and filecmp.cmp(h, want, shallow=False):
            api("POST", f"{B}/scenes/{n}/image/revert", "--if-match", "auto", body={"index": i}, work=W)
            break
    sel = selected_frame(session()["segments"][n - 1])
    return bool(sel and os.path.isfile(sel) and filecmp.cmp(sel, want, shallow=False)), sel


def newest_video(n):
    pat = os.path.join(OUT, "VRGDG_MiniMaxH3", "*", f"scene_{n:04d}", "*.mp4")
    files = [f for f in glob.glob(pat) if config.slug(PROJ) in f or PROJ in f]
    return max(files, key=os.path.getmtime) if files else ""


def res_count(n, s):
    """Save the refs and shot count for the scene."""
    c1, _ = api("PUT", f"{B}/scenes/{n}/minimax-references", "--if-match", "auto", work=W,
                body={"keys": [f"subject:{x}" for x in s["subjects"]]})
    c2, _ = api("PATCH", f"{B}/scenes/{n}", "--if-match", "auto", work=W,
                body={"scene_defaults": {"minimax_h3_cut_frequency": int(s["cut_frequency"])}})
    return c1 == 0 and c2 == 0


def graph_problems(t0, prompt, ff):
    """Read the graph the draft really used and compare it with what the user asked for."""
    fs = [f for f in glob.glob(os.path.join(OUT, PROJ, "minimax_drafts", "*", "workflow.json")) if os.path.getmtime(f) > t0 - 5]
    if not fs:
        return "no draft workflow.json found"
    txt = open(max(fs, key=os.path.getmtime), encoding="utf-8").read()
    ex = CFG["expect"]
    also = list(ex.get("also", []))  # extra names the graph must hold, e.g. LiteCa / AnyFlow / pass-2 LoRAs
    need = [ex["model"], ex["pass2_lora"]] + (["SamplerSelfRefinePlus"] if ex["self_refine"] else []) + also
    bad = [w for w in need if w not in txt]
    if not ex["self_refine"] and "SamplerSelfRefinePlus" in txt:
        bad.append("SamplerSelfRefinePlus present")
    bad += [w + " present" for w in ("fl2va", "regenerate_2k_refiner") if w in txt and w not in ex["model"] + ex["pass2_lora"] + "".join(also)]
    g = json.loads(txt)["prompt"]
    steps = [n["inputs"].get("steps") for k, n in g.items() if k == "124"]
    size = (g.get("186", {}).get("inputs", {}).get("expression"), g.get("187", {}).get("inputs", {}).get("expression"))
    if steps != [ex["pass1_steps"]] or list(size) != list(ex["pass1_size"]):
        bad.append(f"pass1 steps {steps} size {size}")
    ffk = any("Feed" in n["class_type"] for n in g.values())
    if ffk != ff:
        log(f"NOTE feedforward in graph {ffk}, wanted {ff}")
    if bad:
        return ", ".join(bad)
    texts = [v for n in json.loads(txt)["prompt"].values() for v in n["inputs"].values() if isinstance(v, str)]
    if max(texts, key=len, default="").strip() != prompt.strip():
        log("NOTE prompt in the graph differs from the plan")
    return ""


def run_draft(n, p):
    s = p["scenes"][n - 1]
    ok, sel = set_start_frame(n, s["image"])
    if not ok:
        return False, f"start frame wrong: {os.path.basename(sel)}"
    if res_count(n, s) is False:
        return False, "cut frequency / refs not saved"
    res = api_data("POST", f"{B}/scenes/{n}/prompts/minimax/assemble", "--if-match", "auto",
                   body={"shots": s["shots"], "save": True}, work=W)
    if not res or not res.get("valid"):
        return False, f"prompt invalid {res and res.get('errors')}"
    if res.get("shots_used") != len(s["shots"]):
        return False, f"shot count {res.get('shots_used')} != {len(s['shots'])}"
    step = (s["end"] - s["start"]) / len(s["shots"])
    tt = s.get("times") or [k * step for k in range(len(s["shots"]))]
    prompt = "detailed_description:\nThe target video is in a photorealistic cinematic style.\n\n" + "\n\n".join(
        (f"[Shot 1] The shot begins exactly from <Picture 1>. {t}" if k == 0 else
         f"[Shot {k + 1}] At {int(tt[k] // 60):02d}:{tt[k] % 60:06.3f}, {t}") for k, t in enumerate(s["shots"]))
    api("PATCH", f"{B}/scenes/{n}", "--if-match", "auto", body={"minimax_h3_prompt": prompt}, work=W)
    open(os.path.join(W, "prompts", f"video_s{n:02d}.txt"), "w", encoding="utf-8").write(prompt)
    ff = (s["end"] - s["start"]) > 8.0
    api("PATCH", f"{B}/settings", "--if-match", "auto", work=W,
        body={"minimax_h3": {"pass1_use_feedforward": ff, "pass2_use_feedforward": ff}})
    free()
    t0 = time.time()
    for attempt in (1, 2, 3):
        code, out = api("POST", f"{B}/scenes/{n}/video/render", "--wait",
                        body={"mode": "minimax_h3", "render_phase": "draft"}, work=W)
        if code == 0:
            break
        free()
    free()
    if code == 0:
        bad = graph_problems(t0, prompt, ff)
        if bad:
            open(os.path.join(W, "ABORT"), "w").write(f"scene {n}: {bad}")
            return False, f"GRAPH WRONG: {bad}"
    return code == 0, (newest_video(n) if code == 0 else out[-300:].replace("\n", " "))


def run_finalize(n, p):
    s = p["scenes"][n - 1]
    ff = (s["end"] - s["start"]) > 8.0
    api("PATCH", f"{B}/settings", "--if-match", "auto", work=W,
        body={"minimax_h3": {"pass1_use_feedforward": ff, "pass2_use_feedforward": ff}})
    free()  # clear RAM and VRAM before the latent upscale / pass 2 (user)
    for attempt in (1, 2, 3, 4):
        code, out = api("POST", f"{B}/scenes/{n}/video/render", "--wait",
                        body={"mode": "minimax_h3", "render_phase": "finalize"}, work=W)
        if code == 0:
            break
        free()
    free()
    seg = session()["segments"][n - 1]
    return code == 0, (seg.get("video_path") or newest_video(n)) if code == 0 else out[-300:].replace("\n", " ")


def pending():
    tasks = [l.strip() for l in open(TASKS, encoding="utf-8")] if os.path.isfile(TASKS) else []
    done = set()
    if os.path.isfile(DONE):
        for l in open(DONE, encoding="utf-8"):
            if l.strip():
                done.add(int(l.split("\t")[0]))
    todo = [(i, t) for i, t in enumerate(tasks) if t and i not in done]
    ap = os.path.join(W, "approved.txt")  # scene numbers the USER approved; anything else never gets pass 2
    ok = set(open(ap).read().split()) if os.path.isfile(ap) else set()
    todo = [x for x in todo if x[1].startswith("draft") or x[1].split()[1] in ok]
    drafts = [x for x in todo if x[1].startswith("draft")]
    return (drafts or todo)[:1]


def main():
    os.makedirs(os.path.join(W, "prompts"), exist_ok=True)
    while True:
        if os.path.isfile(os.path.join(W, "ABORT")):
            log("ABORT", open(os.path.join(W, "ABORT")).read())
            return
        nxt = pending()
        if not nxt:
            if os.path.isfile(os.path.join(W, "STOP")):
                log("queue empty, STOP found - exiting")
                return
            time.sleep(20)
            continue
        i, task = nxt[0]
        phase, n = task.split()[0], int(task.split()[1])
        log("start", task)
        p = plan()
        ok, info = (run_draft if phase == "draft" else run_finalize)(n, p)
        with open(DONE, "a", encoding="utf-8") as f:
            f.write(f"{i}\t{time.strftime('%I:%M%p')}\t{task}\t{'OK' if ok else 'FAILED'}\t{info}\n")
        log(task, "OK" if ok else "FAILED", info)


if __name__ == "__main__":
    main()
