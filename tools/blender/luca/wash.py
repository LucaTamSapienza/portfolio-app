"""The jeans, painted again on their pattern. They came out of the oven with seams that were a row of orange crumbs and with pale clouds on
the thighs: from two metres, satin with a light of its own. Now the cloth is one matt blue with its diagonal, and what is sewn is drawn:
two threads side by side that never stop, pockets with an edge, a hem.
uv run --with numpy --with pillow --with scipy python tools/blender/luca/wash.py <cloth.png> <out.png>
The picture comes out of the model with tools/assets/dump.mjs and goes back with repaint.mjs (cloth_albedo). Only the jeans are touched."""

import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur

im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255
n = im.shape[0]
assert n == 2048, "the pattern below is in points of a 2048 picture"
lin = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4)
x0, x1, y0, y1 = 0, 1494, 1139, n
h, w = y1 - y0, x1 - x0
X, Y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
rng = np.random.default_rng(5)
noise = lambda s: (lambda a: a / a.std())(blur(rng.standard_normal((h, w)), s))

# ---- what is sewn: lines of the pattern, the same ones the folds were pressed with
PANELS = [0, 360, 746, 1106]  # a leg is two of them, and closes on itself
seams = [[(s + o, 0), (s + o, h)] for s in PANELS for o in (6, 15)]
rise = [[(x, 0), (x, 283)] for x in (110.5, 119.5, 621, 631, 987, 997, 1218, 1228)]
waist = [[(0, y), (w, y)] for y in (12, 35)]
hem = [[(0, 887), (w, 887)]]
front = [[(210, 32), (230, 80), (270, 115), (356, 129)], [(896, 32), (879, 80), (833, 115), (752, 129)]]
front += [[(219, 32), (238, 74), (274, 106), (356, 119)], [(887, 32), (871, 74), (829, 106), (752, 119)]]
yoke = [[(366, 66), (634, 106)], [(366, 74), (634, 114)], [(1218, 106), (1486, 63)], [(1218, 114), (1486, 71)]]
POCKETS = [[(433, 126), (573, 133), (566, 245), (502, 276), (438, 245)], [(1279, 133), (1418, 126), (1413, 245), (1350, 277), (1284, 247)]]


def way(lines):
    """How far every point is from the nearest of these lines, and how far along it."""
    D, A = np.full((h, w), 1e3), np.zeros((h, w))
    for p in lines:
        run = 0.0
        for (ax, ay), (bx, by) in zip(p, p[1:]):
            l = np.hypot(bx - ax, by - ay)
            u = ((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / l
            c = np.clip(u, 0, l)
            d = np.hypot(X - ax - c * (bx - ax) / l, Y - ay - c * (by - ay) / l)
            near = d < D
            D = np.where(near, d, D)
            A = np.where(near, run + c, A)
            run += l
    return D, A


def shrink(p, k):
    c = np.mean(p, 0)
    q = [tuple(np.array(v) - (np.array(v) - c) / np.linalg.norm(np.array(v) - c) * k) for v in p]
    return q


edge = [p + p[:1] for p in POCKETS]
inner = [(lambda q: q + q[:1])(shrink(p, 9)) for p in POCKETS]
D, A = way(seams + rise + waist + hem + front + yoke + inner)
thread = np.clip(1.55 - D, 0, 1) * (0.80 + 0.20 * np.cos(A * 2 * np.pi / 6.5))  # stitches of four millimetres that touch
fold, _ = way(
    edge + [[(s, 0), (s, h)] for s in PANELS + [w]] + [[(x, 0), (x, 283)] for x in (115, 626, 992, 1223)]
)  # where cloth lies on cloth it ends in an edge
inside = np.zeros((h, w), bool)
for p in POCKETS:
    q = np.array(p, float)
    s = np.stack([(b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0]) for a, b in zip(q, np.roll(q, -1, 0))])
    inside |= (s > 0).all(0) | (s < 0).all(0)

# ---- the cloth: 0 deep indigo, 1 white with wear. Two years old, washed at thirty degrees: no light painted on it
t = 0.43 * np.ones((h, w))
fronts = np.min([np.abs(X - m) for m in (205, 905)], axis=0)
t += 0.055 * np.exp(-((fronts / 120) ** 2)) * np.exp(-(((Y - 330) / 330) ** 2))  # thigh to knee, as wide as the leg
t += 0.070 * np.exp(-((fronts / 95) ** 2)) * np.exp(-(((Y - 500) / 95) ** 2))  # and the knee, where he kneels next to cats
t += 0.010 * noise(60) + 0.014 * noise(9)  # clouds as wide as a hand were read as stains
t += 0.045 * np.sin((X + Y) * 2 * np.pi / 5.2) + 0.030 * noise(0.7)  # the diagonal, and the thread itself
slub = blur(rng.standard_normal((1, w)), (0, 1.1))
t += 0.022 * slub / slub.std()
t += 0.05 * inside
t -= 0.20 * np.exp(-((fold / 3.2) ** 2))
t += (
    0.13 * np.exp(-(((fold - 7) / 3.5) ** 2)) * (0.6 + 0.4 * np.sin(A * 2 * np.pi / 21))
)  # a valley, and next to it the ridge that rubs, puckered
t += 0.16 * np.exp(-(((h - 3 - Y) / 5) ** 2))  # the hem is worn at its edge
t = np.clip(t, 0, 1)[..., None]
deep, worn = (
    np.array([0.030, 0.0405, 0.066]),
    np.array([0.150, 0.2025, 0.330]),
)  # one hue from the seam to the knee: what changes is how much of it is left
out = deep * (worn / deep) ** t
dirt = (np.clip(Y - 800, 0, 110) / 110) ** 2 * 0.16
out = out * (1 - dirt[..., None]) + np.array([0.030, 0.026, 0.020]) * dirt[..., None]
out = out * (1 - 0.30 * np.exp(-(((D - 1.8) / 1.1) ** 2))[..., None])  # the thread sinks a little
out = out * (1 - 0.85 * thread[..., None]) + np.array([0.235, 0.140, 0.058]) * 0.85 * thread[..., None]
lin[y0:y1, x0:x1] = out
# the sweater keeps its light and dark, and loses the violet and the green that a small format had put in it
wool = np.ones((n, n), bool)
wool[y0:y1, x0:x1] = False
L = (lin @ np.array([0.2126, 0.7152, 0.0722]))[wool]
lin[wool] = np.array([0.0145, 0.0196, 0.0345]) / 0.01958 * L[:, None]
s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 0) ** (1 / 2.4) - 0.055)
Image.fromarray((np.clip(s, 0, 1) * 255 + 0.5).astype(np.uint8)).save(sys.argv[2])
print("jeans", [round(float(v), 3) for v in out.mean((0, 1))])
