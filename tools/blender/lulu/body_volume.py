"""Trunk, legs, paws and tail as one smooth signed distance field, sampled on any set of points.

The sphynx gives anatomy and pose, blurred until no wrinkle is left and padded where Lulù is stout.
The paws come from the other source: closed, round, a cat's.
"""

import sys
import numpy as np, igl
from scipy import ndimage as nd
from scipy.interpolate import RegularGridInterpolator
import shape as sh

FW = igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER


def grid_sdf(v, f, axes, coarse=4, band=4):
    h = axes[0][1] - axes[0][0]
    lo = [a[::coarse] for a in axes]
    g = np.stack(np.meshgrid(*lo, indexing="ij"), -1).reshape(-1, 3)
    c = igl.signed_distance(g, v, f, sign_type=FW)[0].reshape([len(a) for a in lo])
    I = RegularGridInterpolator(lo, c, bounds_error=False, fill_value=None)
    full = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
    s = I(full)
    near = np.abs(s) < band * h
    s[near] = igl.signed_distance(full[near], v, f, sign_type=FW)[0]
    return s.reshape([len(a) for a in axes]).astype(np.float32)


def bump(p, c, r):
    d = ((p - np.asarray(c)) / np.asarray(r)) ** 2
    return np.exp(-d.sum(-1))


def capsule(p, a, b, ra, rb):
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


class Body:
    def __init__(self, sphynx, curious):
        d = np.load(sphynx)
        self.bones = {str(n): (sh.body(a), sh.body(b)) for n, a, b in zip(d["bones"], d["heads"], d["tails"])}
        v, f = sh.body(d["Sphinx_Cat_material_v"]), d["Sphinx_Cat_material_f"]
        h = 0.0025
        self.axes = [np.arange(a, b, h) for a, b in ((-0.10, 0.10), (-0.32, 0.17), (-0.02, 0.38))]
        s = grid_sdf(v, f, self.axes, 2, 5)
        s = 0.5 * (s + s[::-1])  # both sides averaged
        # wrinkles go away with a wide blur on the trunk and a gentle one on the legs, which are thin
        wide, slim = nd.gaussian_filter(s, 3.2), nd.gaussian_filter(s, 1.4)
        z = self.axes[2][None, None, :]
        t = np.clip((z - 0.13) / 0.06, 0, 1)
        self.trunk = RegularGridInterpolator(self.axes, slim * (1 - t) + wide * t, bounds_error=False, fill_value=0.1)

        c = np.load(curious)
        self.paws = []
        for lo, hi, dst, yaw, scale in PAWS:
            v, f = c["v0"], c["f0"]
            m = np.all((v > np.array(lo) - 0.03) & (v < np.array(hi) + 0.03), 1)
            g = f[m[f].any(1)]
            ax = [np.arange(a, b, 0.006) for a, b in zip(lo, hi)]
            p = grid_sdf(v, f, ax, 3, 4)
            self.paws.append(
                (
                    RegularGridInterpolator(ax, p * sh.H * scale, bounds_error=False, fill_value=None),
                    lo,
                    hi,
                    np.array(dst),
                    np.radians(yaw),
                    scale,
                )
            )

    def pad(self, p):
        """How much meat to add, in metres."""
        q = p
        a = 0.0035
        a = a + 0.013 * bump(q, (0, -0.05, 0.150), (0.09, 0.10, 0.05))  # belly and ribs
        a += 0.006 * bump(q, (0, -0.16, 0.18), (0.09, 0.05, 0.06))  # chest
        a += 0.004 * bump(q, (0.03, 0.07, 0.17), (0.05, 0.05, 0.06))  # thighs
        return a

    def __call__(self, p):
        p = np.asarray(p, float)
        s = self.trunk(p) - self.pad(p)
        # the sphynx head goes, a sturdier neck takes its place
        n = (NECK_B - NECK_A) / np.linalg.norm(NECK_B - NECK_A)
        s = np.maximum(s, (p - NECK_A) @ n - 0.012)
        s = np.where(p[..., 2] > 0.19, np.maximum(s, p[..., 1] - 0.108), s)
        s = sh.smin(s, capsule(p * [1, 1, 1], NECK_A, NECK_B, 0.050, 0.0385), 0.030)
        # the splayed feet of the sphynx go too: a shaft down to the new paws
        hind = p[..., 1] > 0
        s = np.maximum(s, np.where(hind, 0.056, 0.078) - p[..., 2])
        for a, b, ra, rb in SHAFTS:
            s = sh.smin(s, capsule(p, a, b, ra, rb), 0.012)
        for I, lo, hi, dst, yaw, scale in self.paws:
            q = p - dst
            q = np.stack(
                [q[..., 0] * np.cos(yaw) + q[..., 1] * np.sin(yaw), -q[..., 0] * np.sin(yaw) + q[..., 1] * np.cos(yaw), q[..., 2]], -1
            ) / (sh.H * scale)
            q = q + np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, -0.548])
            lo_, hi_ = np.array(lo) + 0.004, np.array(hi) - 0.004
            e = np.linalg.norm(np.maximum(np.maximum(lo_ - q, q - hi_), 0), axis=-1) * sh.H * scale
            w = I(np.clip(q, lo_, hi_))
            w = np.where(e > 0, np.maximum(w, 0) + e, w)
            s = sh.smin(s, w, 0.005)
        names = [f"tail_0{i}" for i in range(1, 10)]
        chain = [next(v for k, v in self.bones.items() if k.startswith(n)) for n in names]
        pts = np.array([sh.tail(a) for a, _ in chain] + [sh.tail(chain[-1][1])])
        rad = np.interp(np.arange(10), [0, 1, 3, 7, 9], [0.0200, 0.0165, 0.0135, 0.0120, 0.0085])
        t = np.min([capsule(p, a, b, ra, rb) for a, b, ra, rb in zip(pts[:-1], pts[1:], rad[:-1], rad[1:])], 0)
        return sh.smin(s, t, 0.032)


NECK_A, NECK_B = np.array([0, -0.148, 0.218]), np.array([0, -0.190, 0.283])
SHAFTS = [
    (np.array([0.0300, -0.1520, 0.105]), np.array([0.0335, -0.1590, 0.046]), 0.0190, 0.0135),
    (np.array([0.0375, 0.1130, 0.085]), np.array([0.0375, 0.1030, 0.040]), 0.0150, 0.0125),
]

# source box of the paw, where its centre lands (metres), turn, scale
PAWS = [
    ((0.45, -0.20, -0.56), (0.66, 0.06, -0.36), (0.034, -0.167, 0.0), -8, 1.06),
    ((-0.02, 0.09, -0.56), (0.20, 0.33, -0.36), (0.037, 0.080, 0.0), -8, 1.0),
]
