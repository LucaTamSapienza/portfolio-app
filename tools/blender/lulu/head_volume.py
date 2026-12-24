"""Head sculpt, step 1: turn the source head into a clean, symmetric half volume without its solid whiskers.

Works in source units (one unit is about 24 cm). Output: a signed distance grid of the +X half.
"""
import sys
import numpy as np, igl
from scipy import ndimage as nd

src, out = sys.argv[1:3]
MIDLINE = 0.5283484          # the head is upright in the source, its symmetry plane is x = MIDLINE
H = 0.002                    # half a millimetre once scaled
LO, HI = np.array([-0.01, -0.95, -0.12]), np.array([0.34, -0.40, 0.60])

d = np.load(src)
v = d["v0"] - [MIDLINE, 0, 0]
f = d["f0"]
axes = [np.arange(a, b, H) for a, b in zip(LO, HI)]
shape = tuple(len(a) for a in axes)

# exact distances only near the surface, flood the rest with a coarse sign
lo_axes = [a[::4] for a in axes]
g = np.stack(np.meshgrid(*lo_axes, indexing="ij"), -1).reshape(-1, 3)
coarse = igl.signed_distance(g, v, f, sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[0].reshape([len(a) for a in lo_axes])
sdf = nd.zoom(coarse, [n / m for n, m in zip(shape, coarse.shape)], order=1, grid_mode=False)
near = np.argwhere(np.abs(sdf) < 5 * H)
pts = LO + near * H
sdf[tuple(near.T)] = igl.signed_distance(pts, v, f, sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[0]
print("grid", shape, "exact", len(near))

# opening: what is thinner than two radii disappears. Only where whiskers grow, so ears, lids and teeth stay.
R = 0.0055
inside = nd.distance_transform_edt(sdf < 0) * H > R
opened = nd.distance_transform_edt(~inside) * H - R
X, Y, Z = np.meshgrid(*axes, indexing="ij", sparse=True)


def box(a, b, soft=0.02):
    m = 1.0
    for t, lo, hi in zip((X, Y, Z), a, b):
        m = m * np.clip((t - lo) / soft + 1, 0, 1) * np.clip((hi - t) / soft + 1, 0, 1)
    return m


pad = box((0.082, -1.0, 0.02), (0.5, -0.74, 0.27), 0.008)
brow = box((0.05, -1.0, 0.36), (0.13, -0.70, 0.6), 0.015)
k = np.maximum(pad, brow)
smooth = nd.gaussian_filter(np.maximum(sdf, opened), 1.8)
sdf = sdf * (1 - k) + smooth * k
np.savez(out, sdf=sdf.astype(np.float32), lo=LO, h=H)
