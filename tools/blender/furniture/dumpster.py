"""The street container of Rome: ribbed plastic tub, a lid that never closes, zinc arms for the truck, a bar to open it with the foot.
The plastic is painted neutral and tinted by the material: green or grey from the same file."""

import math
import numpy as np
from shapes import *

H0, H1 = 0.16, 1.10  # the tub, from its feet to the rim


def rect(hw, z0, z1, r, y, n=4):
    """Rounded rectangle at height y, from the back z0 to the front z1."""
    P = []
    c = [(hw - r, z1 - r, 0), (-(hw - r), z1 - r, 90), (-(hw - r), z0 + r, 180), (hw - r, z0 + r, 270)]
    for x, z, a0 in c:
        for t in np.linspace(0, 90, n + 1):
            a = math.radians(a0 + t)
            P.append((x + r * math.cos(a), y, z + r * math.sin(a)))
    return P


def dumpster(L):
    far = L > 0
    res = []
    rng = np.random.default_rng(11)
    wide = lambda y: np.interp(y, [H0, H0 + 0.10, H1], [0.760, 0.800, 0.885])
    front = lambda y: np.interp(y, [H0, H0 + 0.10, 0.55, H1], [0.415, 0.455, 0.515, 0.555])
    back = lambda y: np.interp(y, [H0, H1], [-0.42, -0.50])
    ys = [H0, H1] if far else [H0, H0 + 0.03, H0 + 0.10, 0.42, 0.435, 0.455, 0.47, 0.70, 0.715, 0.735, 0.75, 0.94, H1]
    step = lambda y: 0 if far else -0.012 * ((0.43 < y < 0.46) or (0.71 < y < 0.74))  # two grooves around the tub
    res += sweep(
        [
            rect(
                wide(y) + step(y),
                back(y) - step(y),
                front(y) + step(y) + (0 if far else 0.012 * math.sin(math.pi * (y - H0) / (H1 - H0))),
                0.03 if far else 0.075,
                y,
                1 if far else 4,
            )
            for y in ys
        ],
        "shell",
        (True, far),
    )
    # lid: seen from the side it is a hump, higher at the back, with a rolled lip in front
    lidp = [
        (0.600, 1.135),
        (0.585, 1.20),
        (0.545, 1.36),
        (0.47, 1.49),
        (0.34, 1.575),
        (0.15, 1.605),
        (-0.10, 1.60),
        (-0.36, 1.565),
        (-0.50, 1.49),
        (-0.535, 1.30),
        (-0.53, 1.13),
    ]
    prof = np.array(lidp[::3] + [lidp[-1]]) if far else np.array(lidp)
    xs = np.array([-0.9, 0.9]) if far else np.array([-0.900, -0.885, -0.60, -0.57, -0.30, 0, 0.30, 0.57, 0.60, 0.885, 0.900])
    m = prof.mean(0)

    def hump(i, j):
        x = xs[j]
        z, y = prof[i]
        k = abs(x) / 0.9
        s = 1 - (0.03 if k > 0.995 and not far else 0)
        sag = 0 if far else -0.022 * math.exp(-(((x + 0.12) / 0.33) ** 2)) * max(0, (y - 1.3) / 0.3)
        rib = 0.010 * (abs(abs(x) - 0.45) < 0.16) * (0.2 < i / len(prof) < 0.8)
        return (x, m[1] + (y - m[1]) * s + sag + rib, m[0] + (z - m[0]) * s)

    P = np.array([[hump(i, j) for j in range(len(xs))] for i in range(len(prof))])
    c = skin(P, "shell")
    s = np.sign(((c.P - (0, m[1], m[0])) * c.N).sum())
    res.append(Chunk(c.P, c.N * s, c.F, c.UV, "shell"))
    for j, d in ((0, -1), (-1, 1)):
        res += lid(P[:, j], "shell", (d, 0, 0))
    if far:
        res += (
            slab((1.80, 0.05, 0.05), "black", (0, 1.115, 0.57))
            + [c for d in (-1, 1) for c in slab((0.03, 1.36, 0.13), "zinc", (d * 0.925, 0.93, -0.05), R=rot("x", 4))]
            + slab((1.70, 0.03, 0.03), "zinc", (0, 0.30, 0.545))
            + slab((1.3, 0.16, 0.6), "black", (0, 0.08, 0), skip=("+y", "-y"))
        )
        return res, {}
    lip = [
        (x, 1.128 - 0.012 * math.exp(-(((x - 0.15) / 0.4) ** 2)), 0.598 + 0.006 * math.sin(x * 4)) for x in np.linspace(-0.905, 0.905, 9)
    ]
    res += bar(lip, 0.031, "shell", n=9, ds=0.12) + bar([(x, y - 0.048, z - 0.010) for x, y, z in lip], 0.015, "black", n=6, ds=0.2)
    res += sweep([rect(0.905, -0.515, 0.572, 0.07, y) for y in (1.055, 1.062, 1.092, 1.099)], "shell", (True, True))
    # what the truck grabs: a zinc plate on each side with two pins, and the frame around the lid
    for d in (-1, 1):
        arm = poly_r(
            [
                (-0.02, 0.30, 0.02),
                (0.11, 0.30, 0.02),
                (0.12, 1.02, 0.03),
                (0.05, 1.30, 0.05),
                (-0.02, 1.66, 0.02),
                (-0.09, 1.66, 0.02),
                (-0.06, 1.02, 0.03),
            ]
        )
        x = d * 0.925
        res += K.extrude(arm, x - 0.009, x + 0.009, "zinc", r=0.0, r0=0.0, ds=0.08)
        for y, z, r in ((1.02, 0.03, 0.024), (1.60, -0.05, 0.017)):
            res += turn([(r, 0), (r, 0.095, 0.003), (r * 0.4, 0.097), (0, 0.097)], "zinc", 9, axis=(d, 0, 0), c=(x, y, z)) + turn(
                [(r * 1.9, 0.008), (r * 1.9, 0.016, 0.002), (r, 0.017)], "zinc", 9, axis=(d, 0, 0), c=(x, y, z)
            )
        for y, z in ((0.40, 0.045), (0.62, 0.045), (0.84, 0.045)):
            res += nut((x + d * 0.009, y, z), (d, 0, 0), 0.0105)
        res += slab((0.05, 0.05, 0.10), "zinc", (d * 0.895, 0.42, 0.045)) + slab((0.05, 0.05, 0.10), "zinc", (d * 0.905, 0.98, 0.02))
    res += slab((1.86, 0.022, 0.040), "zinc", (0, 1.655, -0.055))
    # the bar for the foot goes around three sides
    y = 0.315
    k = 0.058
    path = [
        (-0.905, y + 0.10, -0.10),
        (-0.905, y + 0.02, 0.10),
        (-0.90, y, 0.42),
        (-0.84, y - 0.005, 0.515 + k),
        (-0.70, y - 0.006, 0.53 + k),
        (0, y - 0.022, 0.535 + k),
        (0.70, y - 0.006, 0.53 + k),
        (0.84, y - 0.005, 0.515 + k),
        (0.90, y, 0.42),
        (0.905, y + 0.02, 0.10),
        (0.905, y + 0.10, -0.10),
    ]
    res += bar(path, 0.0155, "zinc_worn", n=6, ds=0.14, a=30) + [
        c for x in (-0.62, 0.62) for c in slab((0.05, 0.035, 0.09), "zinc", (x, y - 0.005, 0.515))
    ]
    # feet and casters under it
    res += slab((1.42, 0.05, 0.70), "black", (0, H0 - 0.012, 0), skip=("+y",))
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = np.array([sx * 0.60, 0, sz * 0.27])
            res += (
                turn(
                    [
                        (0.058, -0.021),
                        (0.062, -0.012, 0.004),
                        (0.062, 0.012, 0.004),
                        (0.058, 0.021),
                        (0.02, 0.021),
                        (0.02, -0.021),
                        (0.058, -0.021),
                    ],
                    "wheel",
                    10,
                    axis="x",
                    c=q + (0, 0.062, 0),
                )
                + slab((0.006, 0.10, 0.055), "zinc", q + (-0.030, 0.10, 0))
                + slab((0.006, 0.10, 0.055), "zinc", q + (0.030, 0.10, 0))
                + slab((0.07, 0.008, 0.08), "zinc", q + (0, 0.148, 0))
            )
    return res + litter(rng, front, prof), {}


def litter(rng, front, prof):
    """Everything people stick on it: leaflets half torn away, the reflective chevrons, a yellow label nobody can read any more."""
    slope = np.arctan2(front(1.0) - front(0.55), 0.45)
    bulge = lambda y: front(y) + 0.012 * np.sin(math.pi * (y - H0) / (H1 - H0))
    res = []
    e = [0.0022]

    def tub(q):
        y = q[:, 1]
        g = (np.abs(y - 0.445) < 0.02) | (np.abs(y - 0.725) < 0.02)
        return np.stack([q[:, 0], y, bulge(y) + e[0] - 0.004 * g], 1), np.tile(
            unit(np.array([0, -math.sin(slope), math.cos(slope)])), (len(q), 1)
        )

    Zl, Yl = prof[:4, 0], prof[:4, 1]

    def hood(q):
        y = q[:, 1]
        z = np.interp(y, Yl, Zl)
        t = np.interp(y, Yl[:-1], np.arctan2(-np.diff(Zl), np.diff(Yl)))
        rib = 0.010 * (np.abs(np.abs(q[:, 0]) - 0.45) < 0.16)
        return np.stack([q[:, 0], y + rib * 0.6, z + e[0] + 0.006 + rib], 1), np.stack([0 * t, np.sin(t), np.cos(t)], 1)

    def stick(loop, c, turn_, on, mat, k=1.0):
        e[0] += 0.0004
        a = math.radians(turn_)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        lp = np.asarray(loop) @ R.T + c
        loop_ = resample(np.hstack([lp, 0 * lp[:, :1]]), ds=0.16, closed=True)[:, :2] if len(lp) < 5 else lp
        X, tri, *_ = cdt(loop_, [], np.zeros((0, 2)))
        P, N = on(X)
        return [Chunk(P, N, tri, (X - c) @ R, mat)]

    for s in (-1, 1):
        res += stick(
            poly_r([(-0.055, -0.19), (0.055, -0.19), (0.055, 0.19), (-0.055, 0.19)]),
            (s * 0.735, 0.70),
            s * -4,
            tub,
            "chevron_l" if s < 0 else "chevron_r",
        )
    res += stick(np.array([(-0.10, -0.145), (0.10, -0.145), (0.10, 0.145), (0.03, 0.15), (-0.10, 0.145)]), (0.50, 0.72), 1, tub, "label")
    for i in range(9):
        w, h = ((0.15, 0.09), (0.105, 0.148), (0.15, 0.09), (0.21, 0.148), (0.11, 0.07))[i % 5]
        x, y = -0.60 + (i * 0.618 % 1) * 0.98, 0.60 + ((i * 0.7548 + 0.2) % 1) * 0.38
        res += stick(torn(w, h, rng), (x, y), rng.normal(0, 4), tub, f"paper_{i % 6}")
    for i in range(3):
        w, h = ((0.15, 0.08), (0.12, 0.07), (0.15, 0.105))[i % 3]
        res += stick(
            torn(w, h, rng), ((-0.52, -0.34, 0.47)[i], 1.25 + (i * 0.7548 % 1) * 0.15), rng.normal(0, 4), hood, f"paper_{(i + 2) % 6}"
        )
    return res
