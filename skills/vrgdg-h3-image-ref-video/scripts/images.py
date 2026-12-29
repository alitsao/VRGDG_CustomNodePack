"""Generate H3 Image start frames for scenes from WORK/plan.json, one GPU job at a time.

usage: images.py WORK N [N ...]        (or "all")
each scene needs image_prompt, image_refs (ordered list of picture paths: character sheet(s) first, then the location
image unless the prompt builds the background itself) and seed. Writes the saved preview path back to the plan
(scenes[n].image) and prints it. Uses the Builder's H3 Image preset (4-step DMAD + Enhancer LoRA, 5472x3072 -> 1920x1080).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import api, base, load_plan, save_plan  # noqa: E402


def main():
    work, ids = sys.argv[1], sys.argv[2:]
    plan = load_plan(work)
    B = base(plan["project"])
    wanted = [s for s in plan["scenes"] if ids == ["all"] or str(s["n"]) in ids]
    for s in wanted:
        body = {"mode": "minimax_h3_image", "prompt": s["image_prompt"], "seed": int(s["seed"]), "seed_mode": "fixed",
                "image_ingredients": [{"path": p, "name": os.path.basename(p)} for p in s["image_refs"]]}
        code, out = api("POST", f"{B}/scenes/{s['n']}/image/generate", "--wait", body=body, work=work)
        line = next((l for l in out.splitlines() if "saved_path" in l), "")
        path = line.split('": "', 1)[-1].rstrip('",').replace("\\\\", "\\") if line else ""
        if path:
            plan = load_plan(work)
            next(x for x in plan["scenes"] if x["n"] == s["n"])["image"] = path
            save_plan(work, plan)
        print(s["n"], path or "FAILED " + out[-300:], flush=True)


if __name__ == "__main__":
    main()
