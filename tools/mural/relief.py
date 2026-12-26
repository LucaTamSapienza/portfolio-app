"""Half a metre of paint seen from close by, repeating: the orange peel of a roller, the ridge where it stopped, a few hairs of
brush. Normal in red and alpha, as the other surfaces of the street have it.   python relief.py out.png"""

import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

N = 512
r = np.random.default_rng(12)
g = lambda sy, sx: (lambda a: a / a.std())(gaussian_filter(r.standard_normal((N, N)), (sy, sx), mode="wrap"))
peel = g(2.2, 1.7) * 0.55 + g(4.5, 3.2) * 0.5
hairs = g(70, 1.1) * 0.5
x = np.arange(N) / N
ridge = sum(np.exp(-(((((x - c + 0.5) % 1) - 0.5) / 0.006) ** 2)) for c in (0.18, 0.71))[None] * np.clip(g(60, 1) * 0.4 + 0.5, 0, 1.4) * 2.2
h = peel * (1 - 0.45 * np.clip(g(60, 60) * 0.5 + 0.5, 0, 1)) + hairs * np.clip(g(60, 60) * 0.6 + 0.3, 0, 1) + ridge
dx, dy = [(np.roll(h, -1, a) - np.roll(h, 1, a)) * 0.5 for a in (1, 0)]
k = 0.42
n = np.dstack([-dx * k, dy * k, np.ones_like(h)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
u = ((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)
Image.fromarray(np.dstack([u[..., 0]] * 3 + [u[..., 1]])).save(sys.argv[1])
