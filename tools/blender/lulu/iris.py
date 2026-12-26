"""Her iris, polar around the pupil: mint green, a warm ring close to the pupil, a dark rim. No pupil: the game draws it.

python iris.py <out.png> [size]
"""

import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd

S = int(sys.argv[2]) if len(sys.argv) > 2 else 512
y, x = np.mgrid[0:S, 0:S]
x = (x + 0.5) / S * 2 - 1
y = (y + 0.5) / S * 2 - 1
r, a = np.hypot(x, y), np.arctan2(y, x)
IR = np.degrees(np.arcsin(0.80)) / 100  # where the iris ends in this map (see globe() in dress.py)
t = r / IR
rng = np.random.default_rng(5)
# fibres: noise stretched along the radius
g = nd.gaussian_filter(rng.normal(size=(64, 720)), (3.0, 0.9), mode="wrap")
g /= g.std()
g2 = nd.gaussian_filter(rng.normal(size=(64, 720)), (7, 3), mode="wrap")
g2 /= g2.std()
u = (a / (2 * np.pi) % 1) * 720
f = nd.map_coordinates(g, [np.clip(t, 0, 1.2) * 45, u], order=1, mode="wrap")
f2 = nd.map_coordinates(g2, [np.clip(t, 0, 1.2) * 45, u], order=1, mode="wrap")
lin = lambda h: np.array([((int(h[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)])
st = lambda t, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))[..., None]
c = lin("b9bd62") * (1 - st(t + 0.05 * f2, 0.30, 0.62)) + lin("a5c98f") * st(t + 0.05 * f2, 0.30, 0.62)
c = c * (1 - 0.35 * st(t, 0.72, 0.93))
c = c * (1 - 0.0 * t[..., None]) * np.exp(0.13 * f + 0.10 * f2)[..., None]
c = c * (1 - st(t, 0.90, 1.0)) + lin("14120f") * st(t, 0.90, 1.0)
white = st(t, 1.10, 1.25)
c = c * (1 - white) + lin("6b5a50") * white
s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)[::-1]).save(sys.argv[1])
