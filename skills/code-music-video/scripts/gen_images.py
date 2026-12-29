"""Optional still images, only when the user asked for an image model. Uses the VRGDG Video Builder's Krea 2 route
(Krea 2 first pass + Z-Image enhance) in a running ComfyUI, then resizes each image for the page.

  python gen_images.py <project> [--url http://127.0.0.1:8188] [--look retro|clean] [--size 480x360]

Reads  images.json: [{"name": "kid", "prompt": "...", "seed": 41, "w": 1440, "h": 1080}, ...]
Writes web/img_src/<name>.png (full size) and web/img/<name>.png (page size; "retro" adds grain, a faded tint, a
vignette and a reduced dithered palette so photos sit inside pixel or 90s-style frames).
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project  # noqa: E402

proj, rest = project()


def opt(key, default):
    return rest[rest.index(key) + 1] if key in rest else default


url, look = opt("--url", "http://127.0.0.1:8188"), opt("--look", "retro")
pw, ph = (int(v) for v in opt("--size", "480x360").split("x"))


def call(path, body=None):
    req = urllib.request.Request(url + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read() or b"{}")


os.makedirs(os.path.join(proj, "web", "img_src"), exist_ok=True)
os.makedirs(os.path.join(proj, "web", "img"), exist_ok=True)
for spec in json.load(open(os.path.join(proj, "images.json"), encoding="utf-8")):
    src = os.path.join(proj, "web", "img_src", spec["name"] + ".png")
    if not os.path.isfile(src):
        w, h = spec.get("w", 1440), spec.get("h", 1080)
        built = call("/vrgdg/workflow_runner/build_krea2_prompt", {
            "prompt": spec["prompt"], "use_zimage_enhance": True, "zimage_enhance_strength": 0.5, "seed": spec.get("seed", 1),
            "seed_mode": "fixed", "batch_size": 1, "width": w, "height": h,
            "first_pass_width": round(w * 0.533 / 16) * 16, "first_pass_height": round(h * 0.533 / 16) * 16})
        if not built.get("prompt"):
            raise SystemExit(f"[CMV] image route failed: {built.get('error') or built}")
        pid = call("/prompt", {"prompt": built["prompt"]})["prompt_id"]
        while True:
            hist = call(f"/history/{pid}")
            if pid in hist:
                break
            time.sleep(2)
        files = [f for out in hist[pid]["outputs"].values() for items in out.values() if isinstance(items, list)
                 for f in items if isinstance(f, dict) and f.get("filename", "").lower().endswith(".png")]
        if not files:
            raise SystemExit(f"[CMV] {spec['name']}: no image came back")
        q = urllib.parse.urlencode({"filename": files[-1]["filename"], "subfolder": files[-1].get("subfolder", ""),
                                    "type": files[-1].get("type", "output")})
        with urllib.request.urlopen(f"{url}/view?{q}", timeout=600) as r, open(src, "wb") as fh:
            fh.write(r.read())
        print("[CMV] generated", spec["name"])
    im = Image.open(src).convert("RGB").resize((pw, ph), Image.LANCZOS)
    if look == "retro":
        im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(0.82)).enhance(1.08)
        a = np.asarray(im).astype(np.float32)
        a += np.random.RandomState(sum(map(ord, spec["name"]))).normal(0, 9, a.shape[:2])[..., None]
        a[..., 0] = a[..., 0] * 1.04 + 6
        a[..., 2] *= 0.94
        yy, xx = np.mgrid[0:ph, 0:pw]
        a *= (1 - 0.35 * (((xx - pw / 2) / (pw * 0.62)) ** 2 + ((yy - ph / 2) / (ph * 0.62)) ** 2))[..., None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.4))
        im = im.quantize(colors=96, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG).convert("RGB")
    im.save(os.path.join(proj, "web", "img", spec["name"] + ".png"))
print("[CMV] images ready in web/img")
