"""Do the three versions of a tree cover the same sky?   python match.py trees.npz leaf_c.png   (no graphics card)
Throws points on every triangle, keeps those the cut-out keeps, and compares the silhouettes at 12 pixels per metre, seen from the side."""

import sys
import numpy as np
from PIL import Image

Z = np.load(sys.argv[1])
A = np.asarray(Image.open(sys.argv[2]))[..., 3] / 255.0
S = A.shape[0]
K = 12
rng = np.random.default_rng(1)


def cover(n, lod, turn):
    g = np.zeros((20 * K, 20 * K), bool)
    light = []
    for k in ("bark", "leaf"):
        P, U, C, F = (Z[f"{n}/{lod}/{k}/{a}"] for a in "PUCF")
        if not len(F):
            continue
        area = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2
        m = rng.choice(len(F), 500000, p=area / area.sum())
        r = np.sqrt(rng.random(len(m)))
        q = rng.random(len(m))
        w = np.stack([1 - r, r * (1 - q), r * q], 1)[..., None]
        p = (P[F[m]] * w).sum(1)
        ok = np.ones(len(m), bool)
        if k == "leaf":
            u = (U[F[m]] * w).sum(1)
            ok = A[np.clip((u[:, 1] * S).astype(int), 0, S - 1), np.clip((u[:, 0] * S).astype(int), 0, S - 1)] > 0.5
            light.append((C[F[m]] * w).sum(1)[ok, 0].mean())
        x = p[:, 0] * np.cos(turn) - p[:, 2] * np.sin(turn)
        g[np.clip((p[ok, 1] * K).astype(int), 0, 20 * K - 1), np.clip((x[ok] * K + 10 * K).astype(int), 0, 20 * K - 1)] = True
    return g, light[0]


for n in sorted({k.split("/")[0] for k in Z.files}):
    a, la = cover(n, 0, 0.4)
    b, lb = cover(n, 1, 0.4)
    print(
        f"{n:13s} sky covered m2: lod0 {a.sum() / K**2:6.1f}  lod1 {b.sum() / K**2:6.1f} ({100 * (b.sum() / a.sum() - 1):+.0f}%)  same pixels {100 * (a & b).sum() / (a | b).sum():.0f}%   sky seen {la:.2f} / {lb:.2f}"
    )
