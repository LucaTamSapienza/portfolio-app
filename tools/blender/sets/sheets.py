# Puts the baked maps of a room in the sizes the game downloads, and the shade of each piece on one small sheet.
#   uvrun.sh sheets.py DIR
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

D = Path(sys.argv[1])
for g in ("room", "hero"):
    if not (D / f"{g}_orm.png").exists():
        continue
    full = Image.open(D / f"{g}_colour.png").width
    for w in ("orm", "normal"):
        im = Image.open(D / f"{g}_{w}.png")
        if g == "room":
            im = im.reduce(2)
        if w == "normal":
            v = np.asarray(im).astype("f4") / 127.5 - 1
            v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6)
            im = Image.fromarray(((v + 1) * 127.5 + 0.5).clip(0, 255).astype("u1"))
        im.save(D / f"out_{g}_{w}.png", compress_level=1)
    Image.open(D / f"{g}_colour.png").save(D / f"out_{g}_colour.png", compress_level=1)
Z = np.load(D / "light.npz")
names = sorted(k for k in Z.files if k.startswith("shade_"))
if names:
    a = np.zeros((256, 384), "f4")
    for i, k in enumerate(names):
        a[(i // 3) * 128 : (i // 3) * 128 + 128, (i % 3) * 128 : (i % 3) * 128 + 128] = Z[k]
    Image.fromarray(np.dstack([np.zeros((256, 384, 3)), a * 255]).astype("u1"), "RGBA").save(D / "out_shade.png")
