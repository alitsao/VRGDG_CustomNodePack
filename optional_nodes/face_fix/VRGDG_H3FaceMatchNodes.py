"""Face pass nodes for videos with more than one person: they find the person in your pictures and leave everybody else alone.

Order: Find This Person -> Close-up Prompt + Face Pass Latent -> H3 pass 2 at scale 1 -> Paste This Person.
The latent node is the one in VRGDG_H3FacePassNodes.py. All math is in h3_face_match_core.py.
"""

import hashlib
import os
import urllib.request

import torch

import comfy.utils
import folder_paths

from . import h3_face_match_core as match
from . import h3_face_pass_core as core
from .VRGDG_H3FacePassNodes import LOG, _mask_net, _numbers, _to_fix

CATEGORY = "VRGDG/MiniMax H3/Face Pass"
PERSON_PLAN = "VRGDG_H3_PERSON_PLAN"
KNOW_FILE = "face_recognition_sface_2021dec.onnx"
KNOW_URL = "https://huggingface.co/opencv/face_recognition_sface/resolve/main/" + KNOW_FILE
KNOW_SHA256 = "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"


def recognizer_path():
    """The face recognition model SFace (Apache 2.0): models/face_fix, or a checked download (39 MB, only once)."""
    target = os.path.join(folder_paths.models_dir, "face_fix", KNOW_FILE)
    if os.path.isfile(target):
        return target
    os.makedirs(os.path.dirname(target), exist_ok=True)
    print(f"{LOG} Downloading the face recognition model (39 MB, only once): {KNOW_URL}")
    part, digest = target + ".part", hashlib.sha256()
    try:
        with urllib.request.urlopen(KNOW_URL, timeout=60) as response, open(part, "wb") as handle:
            while block := response.read(1 << 20):
                digest.update(block)
                handle.write(block)
        if digest.hexdigest() != KNOW_SHA256:
            raise RuntimeError("the downloaded file is not complete")
        os.replace(part, target)
    except Exception as exc:
        if os.path.exists(part):
            os.remove(part)
        raise RuntimeError(f"Could not download the face recognition model ({exc}). Download {KNOW_URL} yourself and put it in "
                           f"{os.path.dirname(target)}") from exc
    return target


def _session(path):
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.log_severity_level = 3
    options.intra_op_num_threads = max(1, min(8, (os.cpu_count() or 8) // 2))
    return onnxruntime.InferenceSession(path, options, providers=["CPUExecutionProvider"])


class VRGDG_H3FaceMatchPlan:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "pass1_frames": ("IMAGE", {"tooltip": "The decoded pass 1, all frames, not trimmed."}),
            "prompt": ("STRING", {"forceInput": True, "tooltip": "The scene prompt. Its shot times help to find the real cuts."}),
            "person_sheet": ("IMAGE", {"tooltip": "A picture of the person to fix, with a clear face. Only this person may be in it."}),
            "face_size": ("INT", {"default": 1024, "min": 512, "max": 1536, "step": 64,
                                  "tooltip": "Size of the enlarged face square H3 works on. 1024 is tested."}),
            "zoom": ("FLOAT", {"default": 2.4, "min": 1.5, "max": 5.0, "step": 0.1,
                               "tooltip": "Side of the square, counted in face heights. 2.4 holds the head, hair and shoulders."}),
            "pick_person": ("STRING", {"default": "", "tooltip":
                "Only when the check picture shows the wrong person: shot = letter, for example 2=B, 5=A+C, 7=none. A+C joins two pieces of "
                "the same person, none keeps the normal pass 2."}),
        }, "optional": {
            "person_closeups": ("IMAGE", {"tooltip": "Close-ups of the same person. They make the search surer."}),
        }}

    RETURN_TYPES = (PERSON_PLAN, "IMAGE", "STRING", "IMAGE")
    RETURN_NAMES = ("person_plan", "face_squares", "shot_list", "check_picture")
    FUNCTION = "plan"
    CATEGORY = CATEGORY
    DESCRIPTION = ("For videos with more than one person. Compares every face in a finished pass 1 with your pictures, follows the person "
                   "who matches, and cuts a smooth, enlarged square around that face. Shots without this person are left alone.")

    def plan(self, pass1_frames, prompt, person_sheet, face_size, zoom, pick_person, person_closeups=None):
        picks = match.parse_picks(pick_person)
        frames = pass1_frames[..., :3].cpu().float().numpy()
        if len(frames) < 5:
            raise ValueError("Connect the whole decoded pass 1 video.")
        finder = _session(os.path.join(os.path.dirname(__file__), "assets", "face_detection_yunet_2023mar.onnx"))
        recognizer = _session(recognizer_path())
        pictures = [picture[..., :3].cpu().float().numpy() for batch in (person_sheet, person_closeups) if batch is not None for picture in batch]
        references = match.reference_vectors(pictures, finder, recognizer)
        if not references:
            raise ValueError("No clear face in the pictures of the person to fix. Use a picture where the face is large and not covered.")
        bar = comfy.utils.ProgressBar(len(frames))
        found, vectors = match.look_at(frames, finder, recognizer, lambda done: bar.update_absolute(done))
        plan = match.make_person_plan(frames, prompt, found, vectors, references, face_size, zoom, picks)
        squares = torch.empty((len(frames), face_size, face_size, 3), dtype=torch.float32)
        core.cut_squares(plan, frames, squares.numpy())
        text = match.person_list(plan)
        print(f"{LOG}\n{text}")
        return (plan, squares, text, torch.from_numpy(match.person_sheet(plan, frames).copy())[None])


class VRGDG_H3FaceMatchPrompt:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "person_plan": (PERSON_PLAN,),
            "prompt": ("STRING", {"forceInput": True, "tooltip": "The scene prompt of pass 1."}),
            "person": ("STRING", {"default": "woman", "tooltip": "Who is fixed, in one or two words: woman, man, girl, old man, robot."}),
            "others_say": ("STRING", {"default": "", "multiline": True, "tooltip":
                "Words that somebody else says or sings, one line each, as they are between <d> and </d> in your prompt. Without this the "
                "fixed person would move the lips to them. Leave it empty when only the fixed person sings or speaks."}),
            "lyric_times": ("BOOLEAN", {"default": True, "tooltip":
                "On: the face pass runs in one piece and reads when each line is sung. Off: it runs in windows, which each "
                "start their own clock at 0, so times would mislead it."}),
            "character": ("STRING", {"default": "", "multiline": True, "tooltip":
                "Optional: age, hair, eyes, jewelry and top, as seen in a close-up. Empty: uses the <Picture 1> line of your prompt."}),
            "place": ("STRING", {"default": "", "tooltip": "Optional: where it is, for example: an old roller rink."}),
            "look": ("STRING", {"default": "live-action footage of a real person, skin with pores, loose strands of hair that swing with every move",
                                "multiline": True, "tooltip": "What the video looks like. Change it for animation."}),
            "shot_notes": ("STRING", {"default": "", "multiline": True, "tooltip":
                "Optional: one line per shot, how the head is seen, for example: in profile, looking to the left. Empty lines are fine."}),
        }, "optional": {
            "person_sheet": ("IMAGE", {"tooltip": "<Picture 1> of the face pass."}),
            "person_closeups": ("IMAGE", {"tooltip": "<Picture 2> of the face pass. Leave it out if you have no close-up picture."}),
        }}

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("face_prompt",)
    FUNCTION = "write"
    CATEGORY = CATEGORY
    DESCRIPTION = "Writes the close-up prompt for the chosen person from your scene prompt and the shots that are really in the video."

    def write(self, person_plan, prompt, person, others_say, lyric_times, character, place, look, shot_notes, person_sheet=None,
              person_closeups=None):
        pictures = 1 if person_closeups is None else 2
        return (match.person_prompt(person_plan, prompt, person, pictures, character, place, look, shot_notes, lyric_times, others_say),)


class VRGDG_H3FaceMatchPaste:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "person_plan": (PERSON_PLAN,),
            "normal_frames": ("IMAGE", {"tooltip": "The finished normal pass 2, in its final size."}),
            "skip_shots": ("STRING", {"default": "", "tooltip": "Shot numbers that keep the normal pass 2, for example 2, 5. The numbers "
                                                                "are in the shot list. The face pass is not rendered again for this."}),
            "match_sharpness": ("BOOLEAN", {"default": True, "tooltip": "Gives the new face the same fine detail as the picture around it."}),
        }, "optional": {
            "face_frames": ("IMAGE", {"lazy": True, "tooltip": "The decoded face pass. It is not rendered when no shot needs it."}),
        }}

    RETURN_TYPES = ("IMAGE", "IMAGE")
    RETURN_NAMES = ("fixed_frames", "before_after")
    FUNCTION = "paste"
    CATEGORY = CATEGORY
    DESCRIPTION = ("Shrinks the new face and hair of the chosen person and pastes them over the normal pass 2. Faces of other people "
                   "inside the square stay as they are in the normal video.")

    def check_lazy_status(self, person_plan, normal_frames, skip_shots, match_sharpness, face_frames=None):
        return ["face_frames"] if face_frames is None and _to_fix(person_plan, skip_shots) else []

    def paste(self, person_plan, normal_frames, skip_shots, match_sharpness, face_frames=None):
        shots = _to_fix(person_plan, skip_shots)
        if not shots:
            return (normal_frames, normal_frames[:1])
        if face_frames is None:
            raise ValueError("Connect the decoded face pass.")
        normal = normal_frames[..., :3].cpu().float()
        old, new, fixed = normal.numpy(), face_frames[..., :3].cpu().float().numpy(), normal.clone()
        same = len(old) == len(new) == person_plan["frames"]            # paste_faces explains it when they differ
        gains = match.sharpness(person_plan, old, new) if match_sharpness and same else None
        bar = comfy.utils.ProgressBar(sum(shot["z"] - shot["on"] for shot in shots))
        sheet = core.paste_faces(person_plan, old, new, _mask_net(), fixed.numpy(), _numbers(skip_shots),
                                 lambda done: bar.update_absolute(done), match.keep_person, gains)
        return (fixed, torch.from_numpy(sheet)[None])


NODE_CLASS_MAPPINGS = {
    "VRGDG_H3FaceMatchPlan": VRGDG_H3FaceMatchPlan,
    "VRGDG_H3FaceMatchPrompt": VRGDG_H3FaceMatchPrompt,
    "VRGDG_H3FaceMatchPaste": VRGDG_H3FaceMatchPaste,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "VRGDG_H3FaceMatchPlan": "H3 Face Pass 1 - Find This Person (VRGDG)",
    "VRGDG_H3FaceMatchPrompt": "H3 Face Pass 2 - Close-up Prompt, Several People (VRGDG)",
    "VRGDG_H3FaceMatchPaste": "H3 Face Pass 4 - Paste This Person (VRGDG)",
}
