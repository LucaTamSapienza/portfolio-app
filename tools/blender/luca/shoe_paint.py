"""The sneakers, painted again on their pattern. Every seam was there and none could be seen from three metres: two bars of soap. The lines are cut deeper with a
thread on each side, the heel has its own piece of suede, the rubber has a line around it and a row of stitches above.
uv run --with numpy --with pillow --with scipy python tools/blender/luca/shoe_paint.py <sneaker.png> <out.png>
The picture comes out of the model with tools/assets/dump.mjs and goes back with repaint.mjs (sneaker_albedo). The boxes are those of shoes.py."""

import sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation as grow, gaussian_filter as blur

im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255
n = im.shape[0]
lin = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4)
Y, X = np.mgrid[0:n, 0:n]
u, v = (X + 0.5) / n, 1 - (Y + 0.5) / n
L = lin.mean(-1)
upper, sole = v > 0.482, (v > 0.222) & (v < 0.396)
# ---- the lines that were already there, by what they take away from the leather next to them
seam = np.clip((blur(L, 14) - blur(L, 0.8)) / 0.05 - 0.25, 0, 1) * upper
near = grow(seam > 0.3, iterations=4) & ~grow(seam > 0.3, iterations=2)
k = 1 - 0.62 * seam
k = np.where(near & ((X + Y) % 9 < 6), k * 1.16, k)
# the counter of the heel: suede, from the rubber to the collar, and a tab on top of it
heel = upper & (np.abs(u - 0.488) < 0.155)
tab = heel & (v > 0.86)
k = np.where(heel, k * 0.56, k)
k = np.where(tab, k * 0.82, k)
for y in (0.862, 0.874):
    k = np.where(heel & (np.abs(v - y) < 0.0022) & (X % 9 < 6), 0.95, k)
side = np.abs(u - 0.488)
half = 0.262 + 0.05 * np.clip((v - 0.482) / 0.3, 0, 1)
part = upper & ~heel & (side < half)
k = np.where(part, k * 0.72, k)  # a quarter in grey: what is one colour has no parts
k = np.where(upper & (np.abs(side - half) < 0.0045), k * 0.5, k)
k = np.where(upper & (np.abs(side - half - 0.011) < 0.0018) & (Y % 9 < 6), 0.98, k)
edge = np.abs(np.abs(u - 0.488) - 0.155)
k = np.where(upper & (edge < 0.0035), k * 0.45, k)
k = np.where(upper & (np.abs(edge - 0.009) < 0.0016) & (Y % 9 < 6), 0.98, k)
out = lin * k[..., None]
out = np.where(heel[..., None], out * np.array([1.06, 0.99, 0.90]), out)
# ---- rubber: clean, a groove two thirds of the way up, a band of fine ribs under the toe, dirt from the road at the bottom
t = np.clip((v - 0.222) / 0.174, 0, 1)
base = np.array([0.52, 0.505, 0.46]) * (1 - 0.10 * np.exp(-(((t - 0.1) / 0.16) ** 2)))[..., None]
rng = np.random.default_rng(11)
dirt = np.clip(blur(rng.standard_normal((n, n)), 9) * 9 - 0.3, 0, 1) * np.clip(1 - t * 1.6, 0, 1)
base = (
    base
    * (1 - 0.28 * dirt)[..., None]
    * (1 - 0.62 * np.exp(-(((t - 0.60) / 0.022) ** 2)))[..., None]
    * (1 - 0.5 * np.exp(-(((t - 0.93) / 0.03) ** 2)))[..., None]
)
base = np.where(((np.abs(t - 0.78) < 0.018) & (X % 11 < 7))[..., None], base * 0.62, base)
toe = (np.minimum(u, 1 - u) < 0.13) & (t < 0.5) & (t > 0.12)
base = np.where((toe & (X % 6 < 2))[..., None], base * 0.6, base)
out = np.where(sole[..., None], base, out)
out = np.clip(out, 0.02, 0.85)
s = np.where(out <= 0.0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - 0.055)
Image.fromarray((np.clip(s, 0, 1) * 255 + 0.5).astype(np.uint8)).save(sys.argv[2])
