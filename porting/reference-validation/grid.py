#!/usr/bin/env python3
"""usage: grid.py OUTDIR [COLS] -- tile OUTDIR/shots/*.png (320x200) into OUTDIR/grid.png, labelled."""
import os, sys
from PIL import Image, ImageDraw
d = sys.argv[1]; cols = int(sys.argv[2]) if len(sys.argv) > 2 else 4
fs = sorted(f for f in os.listdir(os.path.join(d, "shots")) if f.endswith(".png"))
rows = (len(fs) + cols - 1) // cols
g = Image.new("RGB", (320 * cols, 200 * rows))
for i, f in enumerate(fs):
    im = Image.open(os.path.join(d, "shots", f)).convert("RGB")
    ImageDraw.Draw(im).text((2, 190), f[:-4], fill=(255, 255, 0))
    g.paste(im, ((i % cols) * 320, (i // cols) * 200))
g.save(os.path.join(d, "grid.png"))
print(os.path.join(d, "grid.png"), len(fs))
