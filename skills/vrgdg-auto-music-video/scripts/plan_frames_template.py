"""<TITLE>: writes WORK/frames.json for frames.py (H3 Image): the character sheets and one start frame per scene.

Copy to WORK/plan_frames.py, fill it in, run it, then:
  python frames.py WORK 9101 9102 9103 --no-sound        (sheets: 3 versions of each)
  python frames.py WORK 101 201 301 ... --no-sound       (start frames, after sheets.json names the chosen sheets)
IDs: sheets 91xx (singer) / 92xx (partner); start frames scene*100 + version (VER bumps a retake to version 2, 3...).
Seed = seed_base + ID, so a new version id = a new seed; a wording change under the same id re-renders the same seed.
"""
import json
import os

W = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(W, "project.json"), encoding="utf-8"))
SHEET = json.load(open(os.path.join(W, "sheets.json"), encoding="utf-8")) if os.path.isfile(os.path.join(W, "sheets.json")) else {}

# ---- sheets: the user-approved H3 Image three-panel sheet with grey face circles (do not change this wording) ----
PANELS = ("The image is one clean three-panel character reference sheet on a plain neutral grey studio background, three "
          "side-by-side panels of equal width with the same person in each. Left panel: extreme close-up face-only portrait "
          "from the top of the hair to just below the chin, the face filling most of the panel. Center panel: waist-up "
          "portrait from the top of the head to the waist, showing shoulders, chest, arms and outfit details. Right panel: "
          "full-body standing view from the top of the head to the shoes, the whole outfit and both feet visible. Each panel "
          "uses a clearly different camera distance. ")
LIGHTS = "Clear, even, soft studio lighting from the front with gentle shadows, true-to-life skin texture, sharp focus, a realistic photograph. "


def sheet(she, look):
    """look = '<Name>, a woman in her mid-twenties, a <role>: <face, hair, makeup>. She wears <every garment>. <rings, nails,
    shoes>. She has a <build> build.' Everything the video must keep (rings, nails, clasp, shoes) is named here."""
    p, s, o = ("her", "She", "she") if she else ("his", "He", "he")
    return ("subject_definitions:\n<Subject 1> is " + look + f" There are no source pictures; {o} is created from this description.\n\n"
            f"summary:\nA three-panel studio character reference sheet of <Subject 1>: face close-up, waist-up and full body, with {p} "
            "face covered by a grey circle in the center and right panels.\n\nretention_analysis:\n<Subject 1>: hair, body proportions "
            f"and outfit stay identical across all three panels; {p} face is shown only in the left panel.\n\ndetailed_description:\n"
            "{PANELS}" + f"In every panel <Subject 1> stands facing the camera straight on with {p} arms relaxed at {p} sides. In the "
            f"left panel {o} has a calm, sultry expression and looks into the lens. In the center panel and the right panel {p} face is "
            "completely covered by a solid flat grey circle, the same grey as the background, so only the face in the left panel is "
            f"visible. {s} is the only person in the image. " + "{LIGHTS}")


# Looks come from THIS song and story (SKILL.md step 6) - no stock face. Age ~25 unless the user gives one.
HER_LOOK = "<Name>, a woman around 25, a <role>: ..."
HIM_LOOK = ""  # "<Name>, a man around 25, a <role>: ..."  ("" = no partner)

# ---- start-frame blocks: places, light, film look ----
B = {
    "PANELS": PANELS, "LIGHTS": LIGHTS,
    "HERCARD": "Picture {h} is the character sheet of <Name>: her face close-up on the left, her upper body and her full outfit; "
               "the grey circles only hide her face in the middle and right panels. ",
    "HIMCARD": "Picture {m} is the character sheet of <Partner>: his face close-up on the left, his upper body and his full outfit; "
               "the grey circles only hide his face in the middle and right panels. ",
    "KEEPHER": "Keep her face, hair, headpiece and outfit exactly as in Picture {h}. ",
    "KEEPHIM": "Keep his face, hair and clothes exactly as in Picture {m}. ",
    "KEEPBOTH": "Keep every face, hair and outfit exactly as in the pictures. ",
    "PEOPLE_PART": "The people are part of the place, lit by its light. ",
    # one block per location: "The setting is <place, its props, time of day>. "
    "LOC1": "The setting is ... ",
    # one light block per location: low-key, every warm light from a VISIBLE source, fog on the ground only
    "L_LOC1": "Light: ... ",
    "FILM": "A real unretouched frame from a live-action <genre> film shot on a large-format cinema camera: rich deep "
            "blacks, muted desaturated colors, soft film contrast, fine grain, true skin, fabric and leather texture.",
}
HAIR = "<her face, hair, makeup, headpiece - the sheet's words>"
GOWN = "<her outfit - the sheet's words>"

FR = {}
VER = {}  # {scene: version} for retakes, e.g. {6: 2}


def F(n, who, prompt, note=""):
    """who: 'h', 'm' or 'hm' (picture order: her sheet first). The sheet is the only picture: the place is written."""
    refs, h, m = [], None, None
    if "h" in who:
        refs.append(SHEET["her"])
        h = len(refs)
    if "m" in who:
        refs.append(SHEET["him"])
        m = len(refs)
    text = ("{HERCARD}" if h else "") + ("{HIMCARD}" if m else "") + prompt
    for k in ("HERCARD", "HIMCARD", "KEEPHER", "KEEPHIM"):
        text = text.replace("{" + k + "}", B[k])
    text = text.replace("{h}", str(h)).replace("{m}", str(m))
    FR[str(n * 100 + VER.get(n, 1))] = {"note": note, "refs": refs, "prompt": text}


# ---- start frames: one per scene ----
# F(1, "h", "She is the only person in the image. {LOC1}{PEOPLE_PART}<framing, camera height, where she is in the frame, "
#   "pose, hands, face direction, expression, lips>. She has " + HAIR + ", " + GOWN + ". {KEEPHER}{L_LOC1}{FILM}", "note")

path = os.path.join(W, "frames.json")
cfg = json.load(open(path, encoding="utf-8")) if os.path.isfile(path) else {
    "project": CFG["title"], "refs_dir": "", "out_folder": CFG.get("frames_folder", CFG["title"] + " frames"),
    "settings": {"seed_base": CFG.get("seed_base", 20260000)}, "blocks": {}, "frames": {}}
cfg["blocks"].update(B)
for v in (1, 2, 3):
    if HER_LOOK and "<" not in HER_LOOK:
        cfg["frames"][str(9100 + v)] = {"note": f"singer sheet v{v}", "prompt": sheet(True, HER_LOOK)}
    if HIM_LOOK and "<" not in HIM_LOOK:
        cfg["frames"][str(9200 + v)] = {"note": f"partner sheet v{v}", "prompt": sheet(False, HIM_LOOK)}
cfg["frames"].update(FR)
json.dump(cfg, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(FR), "start frames,", len([k for k in cfg["frames"] if k.startswith("9")]), "sheet entries in frames.json")
