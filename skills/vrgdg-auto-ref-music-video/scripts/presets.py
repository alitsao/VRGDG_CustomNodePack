"""Model presets for the auto music video . Ask which one before the run starts.

Every preset: Singularity v1.3 int8, Reference to Video, 2 Pass with pass 1 at 1280x704 and a
1.5x learned latent upscale to 1920x1056 for pass 2 (RTX VSR to 2k after). project.json "preset" names one;
plan.py applies its "settings" on top of the base settings and config.py takes its "expect" for the graph
check of the first draft. "+" on pass 2 always means LMS 0.60 + regenerate 2K refiner 0.70 on pass 2.
"""

MODEL = "Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8.safetensors"
TURBO = "minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16.safetensors"
ANYFLOW = "AnyFlow2\\AnyFlow2-H3-Ref2VA-33B-4step.pt"
LMS = "minimax_h3_lms_v1.0_r64.safetensors"
REGEN_2K = "minimax_h3_open_regenerate_2k_refiner_rank_16_bf16.safetensors"
PLUS = [{"name": LMS, "strength": 0.6, "apply_to": "pass2"},
        {"name": REGEN_2K, "strength": 0.7, "apply_to": "pass2"}]
PLUS_NAMES = ["minimax_h3_lms_v1.0_r64", "minimax_h3_open_regenerate_2k_refiner_rank_16_bf16"]

COMMON = {"video_mode": "reference_to_video", "audio_mode": "input_audio", "continuity_mode": "off",
    "diffusion_model_name": MODEL, "render_pass": "two_pass",
    "two_pass_latent_upscale_scale": 1.5, "resolution_preset": "2k", "aspect_ratio": "16:9 (Widescreen)",
    "two_pass_pass1_sampler": "res_multistep", "two_pass_pass1_scheduler": "simple",
    "two_pass_pass2_sampler": "res_multistep", "two_pass_pass2_scheduler": "simple",
    "self_refine_pass1": False, "liteca_pass1": False, "anyflow_pass1": False,
    "sigma_pass1_enabled": False, "sigma_pass2_enabled": False,
    "use_turbo_lora": False, "use_loras": False, "lora_count": 0, "loras": [],
}
TURBO_P2 = {"two_pass_lora_name": TURBO, "two_pass_lora_strength": 1.0, "two_pass_lora_preset": 8,
            "two_pass_pass2_steps": 4, "two_pass_pass2_denoise": 0.3}
ANYFLOW_BOTH = {
    "anyflow_pass1": True, "two_pass_pass1_steps": 4, "two_pass_pass1_sampler": "euler",
    "sigma_pass1_enabled": True, "sigma_pass1_video": 12, "sigma_pass1_audio": 3,
    "two_pass_lora_name": ANYFLOW, "two_pass_lora_strength": 1.0,
    "two_pass_pass2_steps": 2, "two_pass_pass2_denoise": 0.3, "two_pass_pass2_sampler": "euler",
    "sigma_pass2_enabled": True, "sigma_pass2_video": 12, "sigma_pass2_audio": 3,
}


def _expect(steps, lora, self_refine=False, also=()):
    return {"model": MODEL.replace(".safetensors", ""), "pass2_lora": lora, "self_refine": self_refine,
            "pass1_steps": steps, "pass1_size": ["1280", "704"], "also": list(also)}


PRESETS = {
    "ORG 25/8": {
        "about": "pass 1 25 steps, Self-Refine off, no LoRAs | pass 2 turbo 8-step 768p, 4 steps, denoise 0.30",
        "settings": {**COMMON, **TURBO_P2, "two_pass_pass1_steps": 25},
        "expect": _expect(25, "minimax_h3_ref2v_turbo_8step_v1.1_768p"),
    },
    "SR 25/8": {
        "about": "pass 1 25 steps, Self-Refine on, no LoRAs | pass 2 turbo 8-step 768p, 4 steps, denoise 0.30",
        "settings": {**COMMON, **TURBO_P2, "two_pass_pass1_steps": 25, "self_refine_pass1": True},
        "expect": _expect(25, "minimax_h3_ref2v_turbo_8step_v1.1_768p", self_refine=True),
    },
    "LCA 50/3": {
        "about": "pass 1 50 steps, LiteCa-H3 on, Self-Refine off, no LoRAs | pass 2 turbo 8-step 768p, 3 steps, "
                 "denoise 0.25, + LMS 0.60 + Regen 2K 0.70",
        "settings": {**COMMON, **TURBO_P2, "two_pass_pass1_steps": 50, "liteca_pass1": True,
                     "two_pass_pass2_steps": 3, "two_pass_pass2_denoise": 0.25,
                     "use_loras": True, "lora_count": 2, "loras": PLUS},
        "expect": _expect(50, "minimax_h3_ref2v_turbo_8step_v1.1_768p", also=["VRGDG_LiteCaH3Cache"] + PLUS_NAMES),
    },
    "AF 4/2": {
        "about": "pass 1 AnyFlow 4 steps, Self-Refine off | pass 2 AnyFlow LoRA, 2 steps, denoise 0.30",
        "settings": {**COMMON, **ANYFLOW_BOTH},
        "expect": _expect(4, "AnyFlow2-H3-Ref2VA-33B-4step", also=["AnyFlow2Sigmas", "AnyFlow2LoraLoader", "MiniMaxH3SigmaShift"]),
    },
    "AF+ 4/2": {
        "about": "pass 1 AnyFlow 4 steps, Self-Refine off | pass 2 AnyFlow LoRA, 2 steps, denoise 0.25, "
                 "+ LMS 0.60 + Regen 2K 0.70",
        "settings": {**COMMON, **ANYFLOW_BOTH, "two_pass_pass2_denoise": 0.25,
                     "use_loras": True, "lora_count": 2, "loras": PLUS},
        "expect": _expect(4, "AnyFlow2-H3-Ref2VA-33B-4step",
                          also=["AnyFlow2Sigmas", "AnyFlow2LoraLoader", "MiniMaxH3SigmaShift"] + PLUS_NAMES),
    },
}
DEFAULT = "SR 25/8"   # the skill's old default (Self-Refine + turbo), now at 25 steps


def get(name):
    """The preset dict for a name; spaces and case are ignored."""
    key = {k.replace(" ", "").lower(): k for k in PRESETS}.get(str(name or DEFAULT).replace(" ", "").lower())
    if not key:
        raise SystemExit(f"unknown preset {name!r}; choose one of {', '.join(PRESETS)}")
    return key, PRESETS[key]


if __name__ == "__main__":
    for k, v in PRESETS.items():
        print(f"{k:9} {v['about']}")

