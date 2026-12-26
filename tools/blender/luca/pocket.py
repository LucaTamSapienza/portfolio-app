"""The front pocket of the backpack was baked with the cloth under it in the way, and came out in the dark: here it gets the light its neighbours have.
uv run --with numpy --with pillow python tools/blender/luca/pocket.py <pack_orm.png> <out.png>"""

import sys, numpy as np
from PIL import Image, ImageFilter

im = Image.open(sys.argv[1]).convert("RGB")
a = np.asarray(im, float).copy()
r = a[..., 0]
S = len(r)
inner = np.zeros_like(r, bool)
b = [int(v * S) for v in (0.708, 0.955, 0.358, 0.612)]
inner[b[0] : b[1], b[2] : b[3]] = True
lost = inner & (r < 60)
edge = (
    np.asarray(Image.fromarray((lost * 255).astype("u1")).filter(ImageFilter.GaussianBlur(S / 170)), float) / 255
)  # still darker along the seam, where it is sewn
r[lost] = 235 * (0.45 + 0.55 * np.clip((edge[lost] - 0.5) * 2, 0, 1))
r[~lost] = np.maximum(r[~lost], 70)
a[..., 0] = r
Image.fromarray(a.astype("u1")).save(sys.argv[2])
print("POCKET", int(lost.sum()), "texels")
