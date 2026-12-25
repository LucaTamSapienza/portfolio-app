"""Half a metre of paint seen from close by, repeating: the orange peel of a roller, the ridge where it stopped, a few hairs of
brush. Normal in red and alpha, as the other surfaces of the street have it.   python relief.py out.png"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

N = 512; r = np.random.default_rng(12); g = lambda sy, sx: (lambda a: a / a.std())(gaussian_filter(r.standard_normal((N, N)), (sy, sx), mode="wrap"))
peel = g(2.2, 1.7) * .55 + g(4.5, 3.2) * .5; hairs = g(70, 1.1) * .5; x = np.arange(N) / N; ridge = sum(np.exp(-((((x - c + .5) % 1) - .5) / .006) ** 2) for c in (.18, .71))[None] * np.clip(g(60, 1) * .4 + .5, 0, 1.4) * 2.2
h = peel * (1 - .45 * np.clip(g(60, 60) * .5 + .5, 0, 1)) + hairs * np.clip(g(60, 60) * .6 + .3, 0, 1) + ridge
dx, dy = [(np.roll(h, -1, a) - np.roll(h, 1, a)) * .5 for a in (1, 0)]; k = .42; n = np.dstack([-dx * k, dy * k, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
u = ((n * .5 + .5) * 255 + .5).astype(np.uint8); Image.fromarray(np.dstack([u[..., 0]] * 3 + [u[..., 1]])).save(sys.argv[1])
