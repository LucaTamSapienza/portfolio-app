"""Signs that people live here: a scooter under its sheet, a plastic chair by a door, a fruit crate, a bag nobody has collected."""

import math
import os
import numpy as np
from shapes import *


def cover(L):
    """The sheet from cover.py: the game gets every second or sixth thread, the folds in between go to the normal map."""
    d = np.load(os.path.join(os.environ["WORK"], "cover.npz"))
    P, rest = d["P"], d["rest"]
    k = 12 if L else 2
    full = skin(P, "sheet").N.reshape(P.shape)
    n = full if full[..., 1].mean() > 0 else -full
    UV = np.stack([rest[..., 1], rest[..., 0]], -1)
    c = quads(P[::k, ::k], unit(n[::k, ::k]), "sheet" if not L else "sheet_far", UV[::k, ::k])
    tyre = [
        (0.20, -0.044),
        (0.275, -0.046),
        (0.300, -0.022),
        (0.300, 0.022),
        (0.275, 0.046),
        (0.20, 0.044),
    ]  # the bottom of the two wheels is all one sees of the bike, and all one needs
    return [c] + [q for z in (-0.68, 0.53) for q in turn(tyre, "wheel", 8 if L else 22, c=(0.0, 0.300, z), axis="x")], {}


def chair(L):
    """The white plastic chair that sits outside every door south of Milan."""
    far = L > 0
    res = []
    w0, w1 = 0.215, 0.200
    # a shell: seat, bend, back, all one skin; u along it, v across
    path = curve(
        np.array(
            [
                (0.230, 0.405),
                (0.215, 0.432),
                (0.12, 0.437),
                (-0.02, 0.428),
                (-0.13, 0.428),
                (-0.185, 0.455),
                (-0.215, 0.55),
                (-0.250, 0.70),
                (-0.285, 0.84),
                (-0.300, 0.865),
            ]
        ),
        60,
    )
    s = np.linspace(0, 1, len(path))
    half = np.interp(s, [0, 0.1, 0.45, 0.6, 0.93, 1], [0.205, 0.222, 0.212, 0.205, 0.185, 0.150])

    def f(u, v, dy=0.0):
        z = np.interp(u, s, path[:, 0])
        y = np.interp(u, s, path[:, 1])
        w = np.interp(u, s, half)
        back = K.unit(np.array([1, 0]))[0] * np.clip((u - 0.52) / 0.1, 0, 1)
        dish = v**2 * (0.018 * (1 - back))
        curl = v**2 * 0.045 * back
        return np.stack([v * w, y + dish + dy, z + curl], -1)

    if far:
        res += sheet(f, [0, 0.1, 0.5, 0.62, 1], [-1, 1], "plastic_white", (0, 1, 0.5))
        for sx in (-1, 1):
            for z in (0.19, -0.20):
                res += bar([(sx * 0.20, 0.43, z * 0.9), (sx * 0.235, 0, z * 1.25)], 0.020, "plastic_white", n=3, smooth=False, caps=False)
            res += slab((0.045, 0.016, 0.40), "plastic_white", (sx * 0.245, 0.640, -0.02))
        return res, {}
    # the back is made of slats between two rails
    U = [0, 0.03, 0.10, 0.22, 0.34, 0.45, 0.52, 0.58, 0.63]
    V = np.linspace(-1, 1, 9)
    T = 0.0045

    def solid(us, vs):
        a = sheet(f, us, vs, "plastic_white", (0, 1, 0.6))
        A = f(*np.meshgrid(us, vs, indexing="ij"))
        n = a[0].N.reshape(A.shape)
        b = Chunk((A - n * T).reshape(-1, 3), -n.reshape(-1, 3), a[0].F, a[0].UV, "plastic_white")
        e = (
            [(i, 0) for i in range(len(us))]
            + [(-1, j) for j in range(1, len(vs))]
            + [(i, -1) for i in range(len(us) - 2, -1, -1)]
            + [(0, j) for j in range(len(vs) - 2, 0, -1)]
        )
        q = np.array([[A[x], A[x] - n[x] * T] for x in e + e[:1]])
        c = skin(q, "plastic_white")
        mid = A.mean((0, 1))
        t = np.sign(((c.P - mid) * c.N).sum())
        return a + [b, Chunk(c.P, c.N * t, c.F, c.UV, "plastic_white")]

    res += solid(U, V) + solid([0.90, 0.94, 0.975, 1.0], V)
    for i in range(7):
        v = -0.84 + i * 0.28
        res += solid([0.625, 0.72, 0.82, 0.905], [v - 0.085, v + 0.085])
    # front apron, legs with a rib, arms
    for sx in (-1, 1):
        for z, zz in ((0.185, 0.245), (-0.175, -0.275)):
            a, b = np.array([sx * 0.198, 0.425, z]), np.array([sx * 0.238, 0.0, zz])
            d = b - a
            t = np.linspace(0, 1, 4)[:, None]
            w = 0.030 - 0.010 * t
            out = np.array([sx, 0, 0.0])
            fz = np.array([0, 0, math.copysign(1, z)])
            for e, nn in ((fz, out), (out, fz)):
                strip = np.stack([a + d * t + 0 * e, a + d * t - e * w * 1.35], 1)
                c = skin(strip, "plastic_white")
                g = np.sign((c.N @ nn).sum())
                res += [Chunk(c.P, c.N * g, c.F, c.UV, "plastic_white"), Chunk(c.P - nn * 0.004, -c.N * g, c.F, c.UV, "plastic_white")]
        arm = [
            (sx * 0.212, 0.435, 0.175),
            (sx * 0.243, 0.56, 0.195),
            (sx * 0.250, 0.625, 0.165),
            (sx * 0.250, 0.645, 0.06),
            (sx * 0.244, 0.650, -0.08),
            (sx * 0.222, 0.640, -0.20),
            (sx * 0.190, 0.635, -0.245),
        ]
        res += strap(arm, 0.046, 0.007, "plastic_white", side=(1, 0, 0), a=14, ds=0.09)
        res += bar([(sx * 0.236, 0.012, 0.243), (sx * 0.236, 0.0, 0.246)], 0.013, "plastic_white", n=6, smooth=False)
    res += strap(
        [(-0.205, 0.418, 0.212), (-0.10, 0.400, 0.232), (0, 0.395, 0.236), (0.10, 0.400, 0.232), (0.205, 0.418, 0.212)],
        0.030,
        0.004,
        "plastic_white",
        side=(0, 1, 0),
        a=14,
    )
    return res, {}


def crate(L):
    """Two poplar crates, the top one still with oranges."""
    far = L > 0
    rng = np.random.default_rng(6)
    res = []
    W, D, H = 0.50, 0.30, 0.155
    if far:
        for k in (0, 1):
            y = k * (H + 0.012)
            res += [
                c
                for s in (-1, 1)
                for c in slab((W, H * 0.8, 0.006), "poplar", (0, y + H / 2, s * D / 2))
                + slab((0.006, H * 0.8, D), "poplar", (s * W / 2, y + H / 2, 0))
            ] + slab((W, 0.006, D), "poplar", (0, y + 0.02, 0), skip=("-y", "+x", "-x", "+z", "-z"))
        return res + slab((W * 0.8, 0.05, D * 0.8), "orange", (0, H * 1.8, 0), skip=("-y",)), {}
    for k in (0, 1):
        one = []
        y0 = k * (H + 0.012)
        for s in (-1, 1):
            for i in range(3):
                j = rng.normal(0, 0.0025, 3)
                one += slab(
                    (W + j[0], 0.038, 0.0042),
                    "poplar",
                    (j[1], 0.026 + i * 0.049 + j[2], s * (D / 2 + 0.0021)),
                    R=rot("z", rng.normal(0, 0.35)),
                )
            for i in range(2):
                one += slab((0.0085, 0.052, D - 0.004), "poplar", (s * (W / 2 - 0.004), 0.045 + i * 0.066, 0))
            for t in (-1, 1):
                one += K.extrude(
                    np.array([(0, 0), (0.030, 0), (0, 0.030)]) * [-s, -t],
                    0,
                    H + 0.012,
                    "poplar_end",
                    r=0,
                    axis="y",
                    t=(s * (W / 2 - 0.009), 0, t * (D / 2 - 0.001)),
                )
        for i in range(5):
            one += slab((W - 0.012, 0.004, 0.048), "poplar", (rng.normal(0, 0.003), 0.010, (i - 2) * 0.059))
        res += xf(one, rot("y", k * 7.0), (k * 0.018, y0, k * -0.012))
    R = rot("y", 7.0)
    spots = [(x, z) for x in np.linspace(-0.185, 0.185, 5) for z in (-0.095, 0, 0.095)]
    rng.shuffle(spots)
    for i, (x, z) in enumerate(spots[:11]):
        r = rng.uniform(0.036, 0.042)
        p = R @ np.array([x + rng.normal(0, 0.006), H + 0.012 + 0.014 + r + (0.030 if i > 8 else 0), z + rng.normal(0, 0.005)]) + (
            0.018,
            0,
            -0.012,
        )
        res += xf(ball((0, 0, 0), r, "orange", 10, 6, 0.95), rot((rng.normal(), rng.normal(), rng.normal()), rng.uniform(0, 180)), p)
    return res, {}


def bag(L):
    """A black rubbish bag, tied, sagging on the pavement."""
    far = L > 0
    rng = np.random.default_rng(4)
    f = rng.uniform(0, 6, 9)
    n, m = (8, 5) if far else (36, 16)
    t = np.linspace(0, 1, m + 1)
    r = np.interp(t, [0, 0.04, 0.16, 0.42, 0.68, 0.82, 0.88, 0.93, 1], [0, 0.21, 0.275, 0.285, 0.205, 0.070, 0.026, 0.05, 0.070])
    y = np.interp(t, [0, 0.04, 0.16, 0.42, 0.68, 0.82, 0.88, 0.93, 1], [0.004, 0.004, 0.045, 0.165, 0.325, 0.415, 0.450, 0.480, 0.515])

    def folds(A, Y):
        k = np.interp(Y, [0, 0.05, 0.25, 0.42, 0.50, 0.56], [0.0, 0.5, 0.6, 1, 0.35, 1.0])
        return 0.045 * np.sin(2 * A + f[0]) * np.interp(Y, [0, 0.02, 0.2, 0.45], [0, 1, 1, 0]) + k * (
            0.019 * np.sin(5 * A + f[1] + Y * 9) + 0.010 * np.sin(9 * A + f[2] - Y * 14) + 0.006 * np.sin(17 * A + f[3] + Y * 21)
        )

    c = turn_smooth(np.stack([r, y], 1), "bag_black", n, wobble=lambda A, Y: folds(A, Y) * np.clip(np.interp(Y, y[1:], r[1:]) / 0.08, 0, 1))
    return moved(c, lambda P: P + np.stack([0.05 * np.clip(P[:, 1] / 0.56, 0, 1) ** 2, 0 * P[:, 0], 0.03 * np.sin(P[:, 1] * 6)], 1)), {}
