"""Hair card texture: four strips of loose strands, root at the top. RGB albedo, A coverage. python strands.py out.png"""
import sys
import numpy as np
from PIL import Image
N = 512
r = np.random.default_rng(2)
col = np.zeros((N, N, 3)) + np.array([.034, .024, .018])
a = np.zeros((N, N))
yy = np.arange(N)
for strip in range(4):
    x0, w = strip * N / 4 + 5, N / 4 - 10
    for k in range(95 if strip < 2 else 75):
        t = np.linspace(0, 1, N)
        u = r.uniform(.04, .96)
        end = r.uniform(.55, 1.0) if r.random() < .75 else r.uniform(.3, .7)
        clump = np.round(u * 6) / 6
        x = x0 + w * (u + (clump - u) * .55 * t ** 1.6 + r.normal(0, .02) * np.sin(t * r.uniform(2, 5) + r.uniform(0, 6)))
        width = r.uniform(.8, 1.7) * (1 - .6 * t)
        shade = r.uniform(.6, 1.7)
        c = np.array([.029, .021, .016]) * shade * (1 + .25 * r.random() * np.array([1, .8, .6]))
        for y in range(int(end * N)):
            lo, hi = int(x[y] - 3), int(x[y] + 4)
            xs = np.arange(max(lo, 0), min(hi, N))
            cov = np.clip(width[y] - np.abs(xs - x[y]) + .5, 0, 1) * np.clip((end - y / N) * 14, 0, 1)
            m = cov > .05
            col[y, xs[m]] = col[y, xs[m]] * (1 - cov[m, None]) + c * (.55 + .6 * t[y]) * cov[m, None]
            a[y, xs] = np.maximum(a[y, xs], cov)
col = np.clip(col, 0, 1) ** (1 / 2.2)
Image.fromarray(np.uint8(np.dstack([col, a]) * 255 + .5)).save(sys.argv[1])
