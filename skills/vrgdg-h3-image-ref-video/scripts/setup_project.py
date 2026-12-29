"""Create the Builder project from WORK/plan.json: settings, song, timeline, cards, mapping, video refs, cut counts.

usage: setup_project.py WORK [--timeline-only]
plan keys used: project, song, settings (minimax_h3 overrides), subjects [{id,name,description,image}],
locations [{id,name,description,image}], scenes [{n,start,end,lyrics,location,shots}].
Safe to re-run: the project is created only if missing; --timeline-only rebuilds just the timeline (wipes scene media).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import api, api_data, base, load_plan  # noqa: E402

# The user's tested Image + Reference to Video two-pass setup (the image-reference example). Notes in the folder override.
DEFAULT_H3 = {
    "video_mode": "image_reference_to_video", "audio_mode": "input_audio", "render_pass": "two_pass",
    "resolution_preset": "2k", "aspect_ratio": "16:9 (Widescreen)",
    "diffusion_model_name": "Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8.safetensors",
    "clip_name": "qwen3vl_32b_minimax_h3_int8_convrot.safetensors",
    "video_vae_name": "minimax_h3_video_vae_fp16.safetensors", "audio_vae_name": "minimax_h3_audio_vae_fp32.safetensors",
    "two_pass_pass1_megapixels": 0.5, "two_pass_pass1_steps": 25, "two_pass_pass1_denoise": 1.0,
    "two_pass_pass1_sampler": "res_multistep", "two_pass_pass1_scheduler": "simple",
    "two_pass_pass2_megapixels": 1.5, "two_pass_pass2_steps": 3, "two_pass_pass2_denoise": 0.2,
    "two_pass_pass2_sampler": "res_multistep", "two_pass_pass2_scheduler": "simple",
    "two_pass_lora_name": "minimax_h3_open_regenerate_2k_refiner_rank_16_bf16.safetensors", "two_pass_lora_strength": 1.0,
    "two_pass_latent_upscale_scale": 2, "use_turbo_lora": False, "use_loras": False, "lora_count": 0, "loras": [],
    "warmup_frames": 5, "cooldown_frames": 5, "continuity_mode": "off", "pass2_use_feedforward": False,
}


def check(label, res):
    code, out = res
    good = code == 0 and '"ok": true' in out
    print(f"{label}: " + ("ok" if good else "FAILED " + out[-300:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--timeline-only", action="store_true")
    a = ap.parse_args()
    plan = load_plan(a.work)
    p, B, W = plan["project"], base(plan["project"]), a.work
    if not a.timeline_only:
        if not api_data("GET", f"{B}/summary"):
            check("create", api("POST", "/projects", body={"name": p}, work=W))
        h3 = {**DEFAULT_H3, **plan.get("settings", {})}
        check("settings", api("PATCH", f"{B}/settings", "--if-match", "auto", work=W,
                              body={"project": {"video_engine": "minimax_h3"}, "minimax_h3": h3}))
        check("audio", api("PUT", f"{B}/audio", "--if-match", "auto", body={"audio_path": plan["song"]}, work=W))
    text = "\n".join(f"{s['start']:.4f} --> {s['end']:.4f} {s.get('lyrics', '').replace(' / ', ' ')}".rstrip()
                     for s in plan["scenes"])
    check("timeline", api("POST", f"{B}/timeline/bulk", "--if-match", "auto", "--wait", work=W,
                          body={"mode": "ranges", "action": "replace", "text": text}))
    scenes = api_data("GET", f"{B}/scenes")["items"]
    for c in plan.get("subjects", []):
        check(f"subject {c['id']}", api("PUT", f"{B}/references/subjects/{c['id']}", "--if-match", "auto", work=W, body={
            "name": c["name"], "reference_type": "character", "description": c.get("description", ""),
            "image": {"path": c["image"], "name": os.path.basename(c["image"])}}))
    for c in plan.get("locations", []):
        check(f"location {c['id']}", api("PUT", f"{B}/references/locations/{c['id']}", "--if-match", "auto", work=W, body={
            "name": c["name"], "description": c.get("description", c["name"]),
            "image": {"path": c["image"], "name": os.path.basename(c["image"])}}))
    subj = [c["id"] for c in plan.get("subjects", [])]
    mapping = {"subjects": {}, "locations": {}}
    for sc, ps in zip(scenes, plan["scenes"]):
        mapping["subjects"][sc["id"]] = ps.get("subjects", subj)
        if ps.get("location"):
            mapping["locations"][sc["id"]] = ps["location"]
    check("mapping", api("PUT", f"{B}/references/scene-mapping", "--if-match", "auto", body=mapping, work=W))
    for sc, ps in zip(scenes, plan["scenes"]):
        n = sc["number"]
        # Video gets only the start frame + character sheet(s); the location lives in the start frame.
        api("PUT", f"{B}/scenes/{n}/minimax-references", "--if-match", "auto", work=W,
            body={"keys": [f"subject:{s}" for s in ps.get("subjects", subj)]})
        # Shot count: frequency 2 gives 3 shots on 9-10 s, 2 shots on 6-8 s (8 s needs 3). 0 = one continuous shot.
        api("PATCH", f"{B}/scenes/{n}", "--if-match", "auto", work=W,
            body={"scene_defaults": {"minimax_h3_cut_frequency": int(ps.get("cut_frequency", 2))}})
    print(f"{len(scenes)} scenes ready")


if __name__ == "__main__":
    main()
