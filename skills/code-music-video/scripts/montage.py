"""Tile test frames into one sheet for review.

  python montage.py <project> <out name> <columns> <t1> <t2> ...   -> logs/<out name>.jpg from logs/test_<t>.png
"""
import os
import sys

from PIL import Image, ImageDraw

proj, out, cols, ts = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4:]
ims = [Image.open(os.path.join(proj, "logs", f"test_{t}.png")).convert("RGB").resize((960, 540), Image.NEAREST) for t in ts]
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (960 * cols, 540 * rows))
for i, im in enumerate(ims):
    sheet.paste(im, (960 * (i % cols), 540 * (i // cols)))
    ImageDraw.Draw(sheet).text((960 * (i % cols) + 6, 540 * (i // cols) + 4), ts[i] + " s", fill=(255, 255, 0))
dst = os.path.join(proj, "logs", out + ".jpg")
sheet.save(dst, quality=90)
print("[CMV] wrote", dst)
