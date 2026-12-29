"""<TITLE> video plan: writes plan.json (settings, cards, scenes, shots with lyric lines) for setup_project.py and runner.py.

Copy to WORK/plan.py and fill CARDS, the S(...) scenes and LYR. Re-run after every edit (runner.py re-runs it before
every task, so a fix here reaches the next draft).
Start frames come from approved.json {"scene": "file.png"} (falls back to the scene's first version, sN01).
Lyric lines: LYR words are matched against scene_align/sNN.json (ElevenLabs Forced Alignment, lyric_timing.py scenes);
the times always come from that file, never typed by hand.
"""
import json
import math
import os
import re

W = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.environ.get("CLAUDE_SKILLS_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "skills")
SKILL = os.environ.get("VRGDG_AUTO_MUSIC_VIDEO_SCRIPTS") or os.path.join(SKILLS, "vrgdg-auto-music-video", "scripts")
CFG = json.load(open(os.path.join(W, "project.json"), encoding="utf-8"))
OUTPUT = os.environ.get("COMFYUI_OUTPUT_DIR") or os.path.join(os.environ.get("COMFYUI_DIR", "ComfyUI"), "output")
FR = os.path.join(OUTPUT, CFG.get("frames_folder", CFG["title"] + " frames"))
SHEET = json.load(open(os.path.join(W, "sheets.json"), encoding="utf-8"))  # {"her": "s9101_00001_.png", "him": ...}

# Card text = the sheet's wording, word for word (hair, face, makeup, every garment, rings, nails, shoes).
CARDS = {
    "her": ("<Name> (singer)", SHEET["her"], "<Name>, the singer: <hair>, <skin>, <eyes>, <lips>, <makeup>, <headpiece>, "
            "<outfit, every garment>, <jewellery and nails>, <shoes>"),
    # "him": ("<Name>", SHEET["him"], "<Name>, a silent <role>: <hair>, <face>, <outfit>, <shoes>"),
}
SINGER = "<Name>"
OPEN = "Opens exactly on the start frame: "
NEW = "A new camera angle in the same place, continuing the same moment: "
DET = NEW + "an extreme close-up detail shot: "
# POSITIVE WORDING ONLY (user rule): H3 video prompts are positive-only - "never sings", "lips stay closed", "no ..."
# make H3 do the thing. Never write the mouth opening wide or the jaw moving (it goes too wide / funky): the mouth is
# only ever "moving in sync with <Audio 1>". Silent people get a calm listening line with no mouth words at all.
SING = f"{SINGER} sings with passion in full voice, her mouth moving in sync with <Audio 1>, her brow tight with feeling."
HERQ = f"{SINGER} listens quietly, her expression calm and soft."
HIMQ = "<Partner> listens quietly, his expression calm and intent."
N = {}


def S(n, a, b, refs, extra, *shots):
    """Scene n from a to b seconds (song time). refs = card keys in picture order (<Picture 2>, <Picture 3>...)."""
    N[n] = (a, b, refs, extra, list(shots))


# --- scenes -------------------------------------------------------------------------------------------------
# Every scene: 3 shots on 8-10.5 s (2 on 5-7 s), one of them an extreme close-up detail shot. Shot 1 restates the
# start frame and its action. Singing shots end with + SING (+ HIMQ when he is in it). Non-singing faces: HERQ / HIMQ.
S(1, 0.0, 10.0, ["her"], "",
  "the camera <move> as <Name> <action from the start frame>. " + HERQ,
  DET + "<hands / fabric / prop close-up>; focus pulls from <a> to <b>.",
  NEW + "a close-up of the woman from <Picture 2> <action>. " + HERQ)

# --- lyric lines ----------------------------------------------------------------------------------------------
# LYR[n] = (shot order, shot start times in scene seconds, {original shot index: (sung words, "emotion1, emotion2")})
# Words = exactly the words of scene_align/sNN.json in order, split at the cuts, official spelling, <i>stress</i> on
# 1-3 words; no <breath>, no quote marks. Put cuts in the gaps lyric_timing.py prints: singing shots hold the
# words, detail / closed-mouth shots sit in the instrumental gaps. Reorder shots (order list) so a detail shot that
# would land on vocals moves into a gap. A detail shot that must carry words gets an "off screen" line.
V, C = "sultry, beckoning", "yearning, passionate"
LYR = {
    # 3: ([0, 2, 1], [0, 3.04, 5.8], {0: ("Follow my <i>voice</i> through", V), 2: ("the fading <i>heather</i>", V)}),
}


def lyric_line(x, y, words, emo, on_screen):
    lead = (f" {SINGER} sings in sync with the vocals in the song from {x:.2f} s to {y:.2f} s, " if on_screen else
            f" Her vocals in the song continue off screen from {x:.2f} s to {y:.2f} s, ")
    return lead + f"<d>[English, {emo}, singing] {words}</d>."


def plain(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def card_lines(refs, extra):
    out = [f"<Picture {i}> is the character sheet of {CARDS[r][2]}." for i, r in enumerate(refs, 2)]
    keep = " Keep her face, hair, headpiece and outfit exactly as in <Picture 2>. " if refs == ["her"] else \
        " Keep his face, hair and clothes exactly as in <Picture 2>. " if len(refs) == 1 else \
        " Keep every face, hair and outfit exactly as in those pictures." + extra + " "
    if len(refs) == 2:
        out.append("Exactly two people are in the video.")
    else:
        out.append(("She" if refs == ["her"] else "He") + " is the only person in the video.")
    return " ".join(out) + keep


def freq_for(dur, shots):
    mx = max(0, math.ceil(dur - 1e-6) - 1)
    if shots == 1:
        return 0
    for f in range(1, 10):
        if min(max(1, mx - 1), max(1, int(round(mx * f / 10.0)))) == shots - 1:
            return f
    raise SystemExit(f"no cut frequency for {dur} s / {shots} shots")


def with_lyrics(n, a, b, shots):
    """Apply LYR[n]: reorder, time the cuts, add each singing shot's lyric line from scene_align/sNN.json."""
    order, tt, lines = LYR[n]
    assert sorted(order) == list(range(len(shots))) and order[0] == 0 and len(tt) == len(shots), n
    al = json.load(open(os.path.join(W, "scene_align", f"s{n:02d}.json"), encoding="utf-8"))["words"]
    pos, win = 0, {}
    for i in sorted(lines, key=order.index):
        words, emo = lines[i]
        toks = re.sub(r"<[^>]+>", "", words).split()
        seg = al[pos:pos + len(toks)]
        assert [plain(x) for x in toks] == [plain(w["text"]) for w in seg], (n, toks, [w["text"] for w in seg])
        pos += len(toks)
        win[i] = (seg[0]["start"], seg[-1]["end"], words, emo)
    assert pos == len(al), ("scene words not all placed", n, pos, len(al))
    ends = tt[1:] + [b - a]
    out = []
    for k, i in enumerate(order):
        t = shots[i]
        if SING in t and i not in win:
            raise SystemExit(f"scene {n} shot {i + 1} sings but has no lyric line")
        if i in win:
            x, y, words, emo = win[i]
            assert tt[k] - 0.05 <= x < y <= ends[k] + 0.05, (n, k, x, y, tt[k], ends[k], "move the cut")
            t += lyric_line(x, y, words, emo, "detail shot" not in t)
        out.append(t)
    return out, tt


def main():
    s = json.load(open(os.path.join(SKILL, "base_h3_settings.json"), encoding="utf-8"))
    s.update({
        "diffusion_model_name": "Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8.safetensors",
        "video_mode": "image_reference_to_video", "audio_mode": "input_audio", "render_pass": "two_pass",
        "two_pass_pass1_megapixels": 0.5, "two_pass_latent_upscale_scale": 1.5,
        "two_pass_pass1_seed": -1, "two_pass_pass1_sampler": "res_multistep", "two_pass_pass1_scheduler": "simple",
        "two_pass_final_resize_method": "nvidia_rtx_vsr", "resolution_preset": "2k", "aspect_ratio": "16:9 (Widescreen)",
        "warmup_frames": 5, "cooldown_frames": 0, "continuity_mode": "off", "ref_image_size": "max",
        "pass1_use_feedforward": False, "pass2_use_feedforward": False, "two_pass_use_feedforward": False, "use_feedforward": False,
    })
    # The model preset (scripts/presets.py, project.json "preset"): pass 1 1280x704 -> 1.5x -> pass 2, the
    # steps, Self-Refine / LiteCa / AnyFlow and the pass-2 LoRAs. h3_overrides still win over it.
    import sys
    sys.path.insert(0, SKILL)
    import presets
    pname, preset = presets.get(CFG.get("preset"))
    s.update(preset["settings"])
    print("preset", pname, "|", preset["about"])
    s.update(CFG.get("h3_overrides", {}))
    appr = json.load(open(os.path.join(W, "approved.json"), encoding="utf-8")) if os.path.isfile(os.path.join(W, "approved.json")) else {}
    subjects = [{"id": k, "name": v[0], "image": os.path.join(FR, v[1]), "description": v[2]} for k, v in CARDS.items()]
    scenes, prev = [], 0.0
    for n in sorted(N):
        a, b, refs, extra, shots = N[n]
        a, b = round(a * 24) / 24, round(b * 24) / 24
        assert abs(a - prev) < 1e-6, (n, a, prev)
        assert b - a <= 12, (n, b - a)
        prev = b
        shots, tt = list(shots), None
        if n in LYR:
            shots, tt = with_lyrics(n, a, b, shots)
        elif any(SING in t for t in shots) and os.path.isdir(os.path.join(W, "scene_align")):
            raise SystemExit(f"scene {n} has singing shots but no LYR entry")
        shots[0] = card_lines(refs, extra) + OPEN + shots[0][0].lower() + shots[0][1:]
        for t in shots:
            plain = re.sub(r"<d>.*?</d>", "", t)
            bad = re.findall(r"\b(slow\w*|breath\w*|steam|vapor|wet\w*|sweat\w*|blaz\w*|\")", plain, re.I)
            if bad:
                print("CHECK WORDS", n, bad)
            # A safety net only - it never stops plan.py (an overnight run must never fail on wording). Claude writes
            # positive prompts in the first place; this prints WORDING so the problem shows when the plan is read.
            neg = re.findall(r"\b(never|not|no|nothing|none|without|don't|doesn't|isn't|aren't|won't|can't|cannot|"
                             r"lips? stays? closed|mouth (?:opening|open|opens|wide)|open(?:s|ing)? wide|wide open|jaw\w*)\b",
                             plain, re.I)
            if neg:
                print("WORDING", n, neg, "- rewrite positively; the mouth is only ever 'moving in sync with <Audio 1>'")
        img = os.path.join(FR, appr.get(str(n), f"s{n * 100 + 1:04d}_00001_.png"))
        scenes.append({"n": n, "start": a, "end": b, "subjects": refs, "image": img, "shots": shots,
                       "cut_frequency": freq_for(b - a, len(shots)), "times": tt})
    json.dump({"project": CFG.get("builder_project", CFG["title"]), "song": os.path.join(W, "audio", "render_audio.wav"),
               "settings": s, "subjects": subjects, "locations": [], "scenes": scenes},
              open(os.path.join(W, "plan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(len(scenes), "scenes", sum(len(x["shots"]) for x in scenes), "shots; end", prev,
          "| longest", max(x["end"] - x["start"] for x in scenes))


if __name__ == "__main__":
    main()
