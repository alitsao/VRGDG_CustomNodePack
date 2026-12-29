"""Multi-outfit METHOD skeleton. Paste the parts into WORK/plan_frames.py
and WORK/plan.py. Every <placeholder> is written fresh for each video from its own song and story: this file holds
NO looks, outfits, places or story on purpose. Nothing in <...> may come from an earlier video.

IDs: 91vv her face sheet, 92vv his face sheet (3 versions each), then one hundred-block per character x outfit:
     93vv her outfit 1, 94vv her outfit 2, 95vv his outfit 1, 96vv his outfit 2 ... ; start frames scene*100 + version.
sheets.json: {"face_her", "face_him", "her1", "her2", "him1", "him2"} -> the chosen files.
"""
import json
import os

W = os.path.dirname(os.path.abspath(__file__))
SP = os.path.join(W, "sheets.json")
SHEET = json.load(open(SP, encoding="utf-8")) if os.path.isfile(SP) else {}
AP = os.path.join(W, "approved.json")
APPROVED = json.load(open(AP, encoding="utf-8")) if os.path.isfile(AP) else {}

LIGHTS = ("Clear, even, soft studio lighting from the front with gentle shadows, true-to-life skin texture, sharp focus, "
          "a realistic photograph.")

# ---- one face text per character (face, skin, eyes, lips, hair, makeup) - shared by every outfit ----
HER_FACE = "<Name>, a woman around 25, <role>: <face shape>, <skin>, <eyes>, <lips>, <hair>, <makeup>."
HIM_FACE = "<Partner>, a man around 25, <role>: <face shape>, <skin>, <eyes>, <facial hair>, <hair>, <makeup if any>."
HERF = "<her hair, skin, lips and makeup in a short phrase>"   # used in the keep blocks
HIMF = "<his hair, skin and makeup in a short phrase>"
HANDS = "<her nails and rings>"                               # same in every outfit unless the story changes them

# ---- each outfit twice: FULL (sheet + video card) and UPPER-BODY (medium / close start frames) ----
HER1, U_HER1 = "<outfit 1: headpiece, every garment, shoes>", "<outfit 1 from the waist up only, no shoes>, " + HANDS
HER2, U_HER2 = "<outfit 2: ...>", "<outfit 2 from the waist up only>, " + HANDS
HIM1, U_HIM1 = "<his outfit 1: ...>", "<his outfit 1 from the waist up only>"
HIM2, U_HIM2 = "<his outfit 2: ...>", "<his outfit 2 from the waist up only>"
BUILD_HER, BUILD_HIM = "She has a <build> build.", "He has a <build> build."

KEEP = " Keep every face, hair and outfit exactly as in the character sheets. "
KU1 = f" <Name> has {HERF}, and wears {U_HER1}. <Partner> has {HIMF}, and wears {U_HIM1}." + KEEP
KU2 = f" <Name> has {HERF}, and wears {U_HER2}. <Partner> has {HIMF}, and wears {U_HIM2}." + KEEP
# (K1 / K2 with the FULL outfit texts only for true full-body / wide frames.)


def face_sheet(she, face):
    """3-panel head close-ups, front / 45 / 90 profile, no outfit, no grey circles."""
    p, s, o = ("her", "She", "she") if she else ("his", "He", "he")
    return ("subject_definitions:\n<Subject 1> is " + face + f" {s} has bare shoulders. There are no source pictures; {o} is "
            "created from this description.\n\nsummary:\nA three-panel close-up face reference sheet of <Subject 1>: the "
            "face from the front, at a three-quarter angle and in full side profile.\n\nretention_analysis:\n<Subject 1>: "
            "face shape, skin, eyes, lips, hair and makeup stay identical across all three panels.\n\ndetailed_description:\n"
            "The image is one clean three-panel face reference sheet on a plain neutral grey studio background, three "
            "side-by-side panels of equal width with the same person in each, every panel an extreme close-up of the head "
            "from the top of the hair to just below the chin, the face filling most of the panel. Left panel: the face "
            f"straight on, looking into the lens. Center panel: {p} head turned 45 degrees, a three-quarter view of the "
            f"face. Right panel: {p} head turned 90 degrees, a clean side profile facing the left edge of the image. {s} has "
            f"a calm expression in every panel. {s} is the only person in the image. " + LIGHTS)


def outfit_sheet(she, face, outfit, build):
    """Normal grey-circle 3-panel sheet; Picture 1 = the chosen face sheet (refs: [SHEET['face_her']])."""
    p, s, o = ("her", "She", "she") if she else ("his", "He", "he")
    name = face.split(",")[0]
    return (f"Picture 1 is the face reference sheet of {name}: {p} face from the front, at a three-quarter angle and in "
            "profile. Keep exactly this face, skin, eyes, lips, hair and makeup.\n\nsubject_definitions:\n<Subject 1> is "
            + face + f" {p.capitalize()} face is the face in Picture 1. {s} wears " + outfit + ". " + build +
            f"\n\nsummary:\nA three-panel studio character reference sheet of <Subject 1>: face close-up, waist-up and full "
            f"body, with {p} face covered by a grey circle in the center and right panels.\n\nretention_analysis:\n"
            f"<Subject 1>: face from Picture 1; hair, body proportions and outfit stay identical across all three panels; "
            f"{p} face is shown only in the left panel.\n\ndetailed_description:\n"
            "The image is one clean three-panel character reference sheet on a plain neutral grey studio background, three "
            "side-by-side panels of equal width with the same person in each. Left panel: extreme close-up face-only portrait "
            "from the top of the hair to just below the chin, the face filling most of the panel. Center panel: waist-up "
            "portrait from the top of the head to the waist, showing shoulders, chest, arms and outfit details. Right panel: "
            "full-body standing view from the top of the head to the shoes, the whole outfit and both feet visible. Each panel "
            f"uses a clearly different camera distance. In every panel <Subject 1> stands facing the camera straight on with "
            f"{p} arms relaxed at {p} sides. In the left panel {o} has a calm expression and looks into the lens. In the "
            f"center panel and the right panel {p} face is completely covered by a solid flat grey circle, the same grey as the "
            f"background, so only the face in the left panel is visible. {s} is the only person in the image. " + LIGHTS)


# frames.json entries (step 1 faces, pick -> sheets.json; step 2 outfits, which need the face picks):
#   for v in 1..3: FR[str(9100+v)] = {"prompt": face_sheet(True, HER_FACE)}; FR[str(9200+v)] = {... HIM_FACE}
#   for v in 1..3: FR[str(9300+v)] = {"refs": [SHEET["face_her"]], "prompt": outfit_sheet(True, HER_FACE, HER1, BUILD_HER)}
#                  9400 -> HER2, 9500 -> HIM1 (face_him), 9600 -> HIM2

FR = {}
VER = {}  # {scene: version} for retakes


def F(n, who, outfit, prompt, note="", anchor=None):
    """who 'h' / 'm' / 'hm'; outfit 1 or 2; anchor = an approved scene of the SAME place AND the SAME outfit."""
    if anchor and str(anchor) not in APPROVED:
        return  # waits for its anchor frame
    refs, txt = [], ""
    if "h" in who:
        refs.append(SHEET[f"her{outfit}"])
        txt += (f"Picture {len(refs)} is the character sheet of <Name>: her face close-up on the left, her upper body and "
                "her full outfit; the grey circles only hide her face in the middle and right panels. ")
    if "m" in who:
        refs.append(SHEET[f"him{outfit}"])
        txt += (f"Picture {len(refs)} is the character sheet of <Partner>: his face close-up on the left, his upper body "
                "and his full outfit; the grey circles only hide his face in the middle and right panels. ")
    if anchor:
        refs.append(APPROVED[str(anchor)])
        txt += (f"Picture {len(refs)} is another frame from this film, given only for the look of its place: keep "
                "that place, its materials and its light, with the camera now much closer to the people, as described below. ")
    FR[str(n * 100 + VER.get(n, 1))] = {"note": note, "refs": refs, "prompt": txt + prompt}

# Start frame use:  F(n, "hm", 2, "{PLACE}{PEOPLE_PART}<a medium shot framed from the waist up: ...>" + KU2 + "{L_PLACE}{FILM}")


# ---- plan.py side: one CARD per character x outfit; each scene lists only its own outfit ----
# HER_BASE = "<her face/hair/makeup phrase>, "      HIM_BASE = "<his ...>, "
# CARDS = {
#     "her1": ("<Name> (<outfit 1 label>)", SHEET["her1"], "<Name>, the singer: " + HER_BASE + "<HER1 text>, " + HANDS),
#     "her2": ("<Name> (<outfit 2 label>)", SHEET["her2"], "<Name>, the singer: " + HER_BASE + "<HER2 text>, " + HANDS),
#     "him1": ("<Partner> (<label>)", SHEET["him1"], "<Partner>, a silent <role>: " + HIM_BASE + "<HIM1 text>"),
#     "him2": ("<Partner> (<label>)", SHEET["him2"], "<Partner>, a silent <role>: " + HIM_BASE + "<HIM2 text>"),
# }
# A1, A2 = ["her1", "him1"], ["her2", "him2"]
# S(1, ..., A1, ...) ... S(k, ..., A2, ...)    # the change = a hard cut into scene k, on a big hit
