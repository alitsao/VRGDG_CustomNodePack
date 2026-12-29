"""Queue drafts (pass 1) or finalize (pass 2) for scenes in WORK/plan.json, one at a time.

usage: render.py WORK draft|finalize|full N [N ...]   (or "all")
draft:    approves scenes[n].image as the scene image, saves the assembled multi-shot prompt from scenes[n].shots,
          renders pass 1 (render_phase draft). One automatic retry.
finalize: pass 2 from the saved draft latent. Scenes longer than 8 s get pass2_use_feedforward (avoids OOM);
          the setting is switched back off at the end.
Writes one line per scene to WORK/render.log.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import api, api_data, base, load_plan  # noqa: E402


def main():
    work, phase, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
    plan = load_plan(work)
    B = base(plan["project"])
    wanted = [s for s in plan["scenes"] if ids == ["all"] or str(s["n"]) in ids]
    log = open(os.path.join(work, "render.log"), "a", encoding="utf-8")
    ff_now = None
    for s in wanted:
        n, dur = s["n"], s["end"] - s["start"]
        if phase == "draft" or phase == "full":
            # The Builder adds no character line: shot 1 must tell H3 the sheet is the character.
            if not s.get("no_character") and "<Picture 2>" not in s["shots"][0]:
                print(n, "PROMPT MISSING CHARACTER SHEET LINE (<Picture 2> is the character sheet of ...)",
                      file=log, flush=True)
                continue
            api("POST", f"{B}/scenes/{n}/image/approve", "--if-match", "auto", body={"image_path": s["image"]}, work=work)
            res = api_data("POST", f"{B}/scenes/{n}/prompts/minimax/assemble", "--if-match", "auto",
                           body={"shots": s["shots"], "save": True}, work=work)
            if not res or not res.get("valid"):
                print(n, "PROMPT INVALID", res and res.get("errors"), file=log, flush=True)
                continue
            if res.get("shots_used") != len(s["shots"]):
                print(n, f"SHOT COUNT MISMATCH: wrote {len(s['shots'])}, Builder used {res.get('shots_used')}"
                      " - fix the scene's cut frequency", file=log, flush=True)
                continue
        if phase in ("finalize", "full"):
            ff = dur > 8.0
            if ff != ff_now:
                api("PATCH", f"{B}/settings", "--if-match", "auto", body={"minimax_h3": {"pass2_use_feedforward": ff}}, work=work)
                ff_now = ff
        rp = {"draft": "draft", "finalize": "finalize", "full": "full"}[phase]
        for _ in (1, 2):
            code, out = api("POST", f"{B}/scenes/{n}/video/render", "--wait",
                            body={"mode": "minimax_h3", "render_phase": rp}, work=work)
            if code == 0:
                break
        print(n, phase, f"{dur:.2f}s", "OK" if code == 0 else "FAILED " + out[-300:].replace("\n", " "), file=log, flush=True)
    if ff_now:
        api("PATCH", f"{B}/settings", "--if-match", "auto", body={"minimax_h3": {"pass2_use_feedforward": False}}, work=work)


if __name__ == "__main__":
    main()
