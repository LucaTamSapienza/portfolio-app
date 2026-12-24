"""Join head and body into one closed half of Lulù, at high resolution, mouth still open.

python compose.py <work dir>   reads sphynx.npz, curious_parts.npz, head_sdf.npz, fit.npz; writes half.npz
"""
import sys
from os.path import join
import numpy as np
from scipy import ndimage as nd
from scipy.interpolate import RegularGridInterpolator, RBFInterpolator
from skimage.measure import marching_cubes
import shape as sh
import body_volume as bv

W = sys.argv[1]
B = bv.Body(join(W, "sphynx.npz"), join(W, "curious_parts.npz"))
h = 0.0013
ax = [np.arange(-0.0195, 0.095, h), np.arange(-0.29, 0.395, h), np.arange(-0.008, 0.35, h)]
g = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
g[..., 0] = np.abs(g[..., 0])
body = np.concatenate([B(x) for x in np.array_split(g, 16)]).astype(np.float32)

d = np.load(join(W, "head_sdf.npz"))
hs, hlo, hh = d["sdf"], d["lo"], float(d["h"])
hax = [hlo[i] + np.arange(hs.shape[i]) * hh for i in range(3)]
Head = RegularGridInterpolator(hax, hs, bounds_error=False, fill_value=0.2)
n = np.array([0, -1, 0.25]) / np.hypot(1, 0.25)       # the cut passes behind the jaw and behind the ears
O = np.array([0, -0.183, 0.285])
front = ((g - O) @ n).astype(np.float32)
head = (Head(sh.head_inv(g.reshape(-1, 3))) * sh.H).reshape(body.shape).astype(np.float32)
s = sh.smin(body, np.maximum(head, -front), 0.020)

# joints are kneaded together: a wide blur that only acts there
z, y = g[..., 2], g[..., 1]
ramp = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1)
legs = 0.7 * ramp(z, 0.034, 0.055) * (1 - ramp(z, 0.095, 0.125))
neck = ramp(z, 0.12, 0.15) * ramp(front, -0.085, -0.055) * (1 - ramp(front, -0.002, 0.016))
root = bv.bump(g, (0, 0.115, 0.232), (0.045, 0.045, 0.040))
trunk = ramp(z, 0.10, 0.13) * (1 - neck) * (1 - ramp(y, 0.10, 0.13))
wide = nd.gaussian_filter(s, 0.011 / h)
s = s + (wide - s) * np.maximum(neck, 0.6 * root)
mid = nd.gaussian_filter(s, 0.007 / h)
s = s + (mid - s) * np.maximum(legs, 0.8 * trunk)
Coarse = RegularGridInterpolator(ax, s, bounds_error=False, fill_value=0.1)

# the head keeps its own fine grid and melts into the kneaded neck before the cut
q = np.stack(np.meshgrid(*hax, indexing="ij"), -1)
p = sh.head(q.reshape(-1, 3))
f = (p - O) @ n
near = f > -0.03
c = np.full(len(p), 0.1)
c[near] = Coarse(np.c_[np.abs(p[near, 0]), p[near, 1:]])
w = 1 - ramp(f, 0.006, 0.018)
fine = (hs.reshape(-1) * sh.H * (1 - w) + c * w).reshape(hs.shape)

# the eyeball leaves its socket and the lids stay
ball = np.linalg.norm(q - sh.EYE_C, axis=-1) - (sh.EYE_R + 0.0012)
fine = np.maximum(fine, -ball * sh.H)

CUT = 0.004                                       # along the neck axis, just behind the skull


def surface(field, lo, step, space=None):
    v, t, _, _ = marching_cubes(field, 0)
    v = v * step + lo
    return (space(v) if space else v), t[:, ::-1]


vh, th = surface(fine, hlo, hh, sh.head)
vb, tb = surface(s, [a[0] for a in ax], h)
np.savez(join(W, "halves.npz"), vh=vh, th=th, vb=vb, tb=tb, n=n, o=O + n * CUT)
print("head", len(th), "body", len(tb))
