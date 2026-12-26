"""Scooters that only ever stand by the kerb: the sheet steel one of sixty years ago, and the big one with a windscreen
and a box that everybody rides to work on. Nobody gets on them, so they are one body and a stand that is down.

blender -b -P parked.py -- <old|maxi> [--lod 1] [--save out.blend] [--look out.png]

Drawn from the general proportions of their kind. No maker's shape is copied and nothing is written on them.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kernel as K
from kernel import *
import wheels

A = np.array
both = mirrored


def wheel(R, W, r, z, spokes=0, mat="rim_silver"):
    res = wheels.tyre(R, W, r, 30 if LEVEL[0] < 2 else 20)
    if spokes:
        res += wheels.rim(r, W, mat, spokes=spokes, spread=13)
    else:  # pressed steel: a dish, a hub, five nuts
        w = W * 0.36
        for s in (1, -1):
            d = lathe(
                [
                    (r + 0.002, w),
                    (r - 0.008, w + 0.003, 0.003),
                    (r - 0.022, w * 0.5, 0.008),
                    (r * 0.55, w * 0.62, 0.02),
                    (r * 0.42, w * 0.95, 0.006),
                    (0.022, w * 0.95),
                    (0.018, w * 1.35, 0.004),
                    (0, w * 1.35),
                ],
                mat,
                n=26 if LEVEL[0] < 2 else 14,
            )
            res += d if s > 0 else [c.mirror() for c in d]
        res += lathe([(r + 0.002, -w), (r - 0.02, -w * 0.5), (r - 0.02, w * 0.5), (r + 0.002, w)], mat, n=20)
    return xf(res, t=(0, R, z))


def skin(rows, out, mat, mirror=(True, True), a=8, hmax=0.10):
    return both([grid(loft(rows, out=out, sym=mirror), mat, a=a, hmax=hmax)])


def fender(R, z, a0, a1, wide, crown, drop, mat, R0=0, nose=0.0):
    """Sheet bent over a wheel: `crown` above the tyre in the middle, reaching `drop` towards the hub at the sides."""

    def f(u, v):
        u, v = np.broadcast_arrays(u, v)
        a = np.radians(a0 + (a1 - a0) * u)
        t = v * math.pi - math.pi / 2
        end = 1 - np.clip(np.abs(u - 0.5) * 2, 0, 1) ** 5
        q = np.sin(t)
        w = wide * (0.62 + 0.38 * end)
        r = (
            R
            + crown * np.cos(t) ** 0.6 * (0.55 + 0.45 * end)
            - drop * np.abs(q) ** 3
            + nose * np.exp(-(((u - 0.28) / 0.2) ** 2)) * np.cos(t)
        )
        return np.stack([w * np.sign(q) * np.abs(q) ** 0.75, R0 + r * np.sin(a), z + r * np.cos(a)], -1)

    S = Surf(f, lambda p: A([p[0], p[1] - R0, p[2] - z]))
    S.seam = False
    return [
        grid(S, mat, a=4 if LEVEL[0] < 2 else 9, hmax=0.045 if LEVEL[0] < 2 else 0.09)
    ]  # its edge against the road is the line one sees first


def mirror_(x, y, z, stalk, big=0.058):
    far = LEVEL[0] > 1
    N = 12 if far else 20  # from afar a stalk as thin as the real one is the first thing to be simplified away, and the mirror floats
    o = tube(
        [stalk, (stalk[0] + (x - stalk[0]) * 0.55, y - 0.05, stalk[2] + 0.01), (x, y - 0.01, z + 0.012)],
        0.0095 if far else 0.0052,
        "chrome",
        n=4 if far else 6,
    )
    R = aim(A([0.05, 0.05, -1]))
    return (
        o
        + xf(
            lathe([(0, 0.030), (big * 0.8, 0.022, 0.012), (big, 0.004, 0.004), (big - 0.004, 0)], "plastic_black", axis="z", n=N)[::1],
            R @ np.diag([1.0, 1, -1.0]),
            (x, y, z),
        )
        + xf(lathe([(big - 0.004, 0), (0, 0.0)], "mirror", axis="z", n=N), R, (x, y, z))
    )


def grips(x, y, z, r=0.0155, lever=True):
    o = lathe(
        [(r, x - 0.115), (r + 0.003, x - 0.112, 0.002), (r + 0.001, x - 0.09), (r + 0.002, x - 0.01, 0.004), (r - 0.003, x), (0, x)],
        "rubber",
        c=(0, y, z),
        n=12,
    )
    if lever:
        o += tube(
            [(x - 0.13, y - 0.004, z + 0.02), (x - 0.09, y - 0.002, z + 0.058), (x + 0.012, y - 0.006, z + 0.062)],
            0.0052,
            "metal_brushed",
            n=6,
        )
    return both(o)


def plate(y, z, up):
    """The board behind the number: the game writes on it (world/plates.ts)."""
    return box((0.180, 0.180, 0.006), "plastic_black", r=0.002, R=rot("x", math.degrees(up)), t=(0, y, z + 0.005))


# ------------------------------------------------------------------ sheet steel
def old():
    o = []
    R, zf, zr = 0.216, 0.625, -0.575
    o += wheel(R, 0.092, 0.128, zf, mat="rim_silver") + wheel(R, 0.092, 0.128, zr, mat="rim_silver")
    # one back, like a loaf, that comes down in front to become the floor
    rows = []
    for z, top, w, low in (
        (-0.885, 0.470, 0.050, 0.400),
        (-0.860, 0.570, 0.100, 0.330),
        (-0.780, 0.665, 0.140, 0.300),
        (-0.640, 0.722, 0.150, 0.300),
        (-0.460, 0.748, 0.152, 0.290),
        (-0.290, 0.748, 0.146, 0.270),
        (-0.175, 0.728, 0.134, 0.240),
        (-0.115, 0.640, 0.120, 0.215),
        (-0.085, 0.500, 0.108, 0.205),
        (-0.055, 0.330, 0.118, 0.200),
        (0.0, 0.262, 0.150, 0.205),
    ):
        h = top - low
        rows.append(
            [
                (0, top, z),
                (w * 0.55, top - 0.004, z),
                (w * 0.93, top - h * 0.16, z),
                (w, top - h * 0.45, z),
                (w, low + h * 0.2, z),
                (w * 0.97, low, z),
            ]
        )
    o += skin(rows, lambda p: A([p[0], 0.25 * (p[1] - 0.45), 0]), "paint", (True, False), hmax=0.075)

    # two cheeks: the engine is in one, the spare things of a life in the other
    def cheek(u, v):
        u, v = np.broadcast_arrays(u, v)
        s = np.sin(math.pi * np.clip(u, 0, 1)) ** 0.62
        lean = 0.16 * (u - 0.5)
        b = v * math.pi
        z = -0.880 + 0.690 * u
        yc = 0.448 + lean * 0.3
        hy = (0.172 - 0.03 * u) * s
        c, d = np.cos(b), np.sin(b) ** 0.8
        return np.stack([0.112 + 0.128 * d * s**0.8 * (1 - 0.22 * (u - 0.42) ** 2 * 4), yc + hy * c, z - 0.02 * c], -1)

    C = Surf(cheek, (1, 0, 0))
    C.seam = False
    o += both([grid(C, "paint", a=8, hmax=0.06)])
    o += both(tube([(0.2375, 0.352, -0.76), (0.2520, 0.345, -0.56), (0.2370, 0.356, -0.36)], 0.0055, "chrome", n=6))
    # slits for the air of the fan, on the right cheek only
    for i in range(6):
        o += box((0.004, 0.070, 0.010), "black_hole", r=0.001, R=rot("z", 8), t=(-0.2405 + 0.0016 * abs(i - 2), 0.465, -0.640 + i * 0.026))
    # the floor turns up and becomes the shield, as wide as two knees, rolled at the edge
    rows = []
    for y, z, w, back in (
        (0.262, -0.060, 0.150, 0),
        (0.236, 0.000, 0.172, 0),
        (0.226, 0.120, 0.176, 0),
        (0.228, 0.240, 0.178, 0),
        (0.262, 0.325, 0.182, 0.004),
        (0.350, 0.372, 0.196, 0.018),
        (0.500, 0.392, 0.222, 0.034),
        (0.650, 0.384, 0.232, 0.044),
        (0.790, 0.366, 0.222, 0.046),
        (0.880, 0.352, 0.180, 0.036),
        (0.925, 0.345, 0.110, 0.018),
        (0.940, 0.342, 0.040, 0.004),
    ):
        rows.append([(0, y, z), (w * 0.5, y, z - back * 0.12), (w * 0.86, y, z - back * 0.5), (w, y, z - back)])
    front = loft(rows, out=lambda p: A([0, -0.4, 1]), sym=(True, False))
    o += both([grid(front, "paint", a=8, hmax=0.075)])
    e = np.linspace(0.10, 0.93, 22)
    rim_ = front(np.ones(22), e)
    o += both(tube([tuple(p) for p in rim_], 0.0065, "chrome", n=6, smooth=False, ds=0.05))
    # inside of it: a dark glove box, and four strips of rubber where the feet go
    o += both(skin_box((0.150, 0.240, 0.120), (0.108, 0.560, 0.322), "paint", 0.035)) + both(
        box((0.055, 0.010, 0.004), "chrome", r=0.001, t=(0.108, 0.600, 0.260))
    )
    for x in (0.055, 0.098, 0.141):
        o += both(
            tube([(x, 0.2385, 0.015), (x, 0.2320, 0.120), (x, 0.2335, 0.235), (x + 0.002, 0.262, 0.315)], 0.0062, "rubber", n=5, ry=0.8)
        )

    # the casting that hides the steering tube
    def nose(u, v):
        u, v = np.broadcast_arrays(u, v)
        y = 0.400 + 0.520 * u
        s = np.sin(math.pi * (u * 0.86 + 0.09)) ** 0.5
        b = v * math.pi
        w = 0.040 + 0.012 * (1 - u)
        return np.stack(
            [
                w * np.cos(b) * s,
                y,
                np.interp(y, [0.35, 0.5, 0.65, 0.79, 0.92], [0.366, 0.386, 0.378, 0.360, 0.340]) + 0.046 * np.sin(b) * s,
            ],
            -1,
        )

    N = Surf(nose, (0, 0, 1))
    N.seam = False
    o += [grid(N, "paint", a=10, hmax=0.08)]
    for i in range(3):
        o += box((0.052 - i * 0.003, 0.007, 0.006), "black_hole", r=0.001, t=(0, 0.775 - i * 0.021, 0.4085 + i * 0.002))
    o += fender(R, zf, 28, 172, 0.080, 0.034, 0.060, "paint", R0=R, nose=0.010)
    # one arm, on one side only: that is how the wheel comes off in the rain
    o += (
        tube([(0, 0.420, 0.470), (0.010, 0.330, 0.520), (0.066, 0.270, 0.560), (0.068, 0.216, 0.615)], 0.020, "metal_cast", n=8)
        + lathe([(0.034, 0.040), (0.034, 0.078, 0.006), (0.014, 0.086), (0, 0.086)], "metal_cast", c=(0, R, zf), n=16)
        + tube([(0.078, 0.250, 0.575), (0.074, 0.395, 0.515)], 0.016, "metal_dark", n=8, smooth=False)
    )

    # headset: a pebble with a round eye, the speed on top
    def pebble(u, v):
        u, v = np.broadcast_arrays(u, v)
        a, b = u * 2 * math.pi, v * math.pi
        r = np.sin(b) ** 0.8
        return np.stack([0.082 * r * np.cos(a), 0.985 + 0.062 * r * np.sin(a), 0.350 - 0.125 * np.cos(b) + 0.012 * r * np.sin(a)], -1)

    P = Surf(pebble, lambda p: p - A([0, 0.985, 0.35]), wrap=True)
    P.seam = False
    o += [grid(P, "paint", a=10, hmax=0.06)]
    for s in (1, -1):
        o += tube(
            [(s * 0.05, 0.985, 0.340), (s * 0.15, 0.990, 0.325), (s * 0.245, 0.988, 0.268)],
            lambda t: 0.031 - 0.013 * t,
            "paint",
            n=10,
            caps=False,
        )
    R_ = rot("x", 6)
    o += xf(
        lathe(
            [(0.074, -0.045), (0.076, 0.0, 0.004), (0.0765, 0.010, 0.003), (0.069, 0.013, 0.003), (0.068, 0.006)], "chrome", axis="z", n=26
        )
        + lathe([(0.069, 0.007), (0.055, 0.017, 0.02), (0.030, 0.024, 0.02), (0, 0.026)], "lamp_white", axis="z", n=26),
        R_,
        (0, 0.985, 0.452),
    )
    o += xf(
        lathe([(0.040, 0), (0.040, 0.008, 0.003), (0.034, 0.010), (0.034, 0.007)], "chrome", axis="z", n=20)
        + lathe([(0.034, 0.007), (0, 0.008)], "glass_dark", axis="z", n=20),
        aim(A([0, 1, -0.55])),
        (0, 1.036, 0.315),
    )
    o += (
        xf(grips(0.345, 0, 0), None, (0, 0.982, 0.245))
        + mirror_(0.235, 1.190, 0.235, (0.205, 0.995, 0.275))
        + mirror_(-0.235, 1.190, 0.235, (-0.205, 0.995, 0.275))
    )
    # a bench for two, stitched, with its strap
    rows = []
    for z, top, w, low in (
        (-0.808, 0.800, 0.090, 0.752),
        (-0.785, 0.826, 0.122, 0.746),
        (-0.700, 0.838, 0.134, 0.744),
        (-0.500, 0.838, 0.136, 0.744),
        (-0.330, 0.826, 0.130, 0.744),
        (-0.200, 0.818, 0.108, 0.740),
        (-0.145, 0.800, 0.078, 0.740),
        (-0.128, 0.768, 0.060, 0.738),
    ):
        rows.append([(0, top, z), (w * 0.55, top + 0.002, z), (w * 0.92, top - 0.012, z), (w, top - 0.034, z), (w * 0.97, low, z)])
    o += skin(rows, lambda p: A([p[0], p[1] - 0.78, 0.2 * (p[2] + 0.46)]), "seat", (True, False), hmax=0.07)
    o += both(
        tube(
            [
                (0.098, 0.748, -0.79),
                (0.136, 0.748, -0.700),
                (0.138, 0.748, -0.500),
                (0.132, 0.748, -0.330),
                (0.110, 0.746, -0.200),
                (0.060, 0.744, -0.140),
            ],
            0.0055,
            "chrome",
            n=5,
        )
    ) + tube(
        [(-0.139, 0.756, -0.47), (-0.128, 0.834, -0.47), (0, 0.842, -0.47), (0.128, 0.834, -0.47), (0.139, 0.756, -0.47)],
        0.013,
        "seat",
        n=6,
        ry=0.3,
    )
    # what is under it: engine, silencer, a stand with two feet
    o += (
        box((0.200, 0.165, 0.250), "metal_cast", r=0.04, t=(-0.050, 0.245, -0.545))
        + tube([(-0.100, 0.200, -0.45), (-0.135, 0.165, -0.55)], 0.018, "metal_heat", n=8)
        + xf(
            lathe(
                [(0, -0.130), (0.045, -0.125, 0.015), (0.058, -0.09, 0.02), (0.058, 0.09, 0.02), (0.040, 0.125, 0.015), (0, 0.130)],
                "metal_heat",
                axis="z",
                n=16,
            ),
            rot("x", 4),
            (-0.095, 0.158, -0.600),
        )
        + tube([(-0.125, 0.140, -0.72), (-0.135, 0.120, -0.80)], 0.013, "metal_heat", n=8)
    )
    o += both(
        tube([(0.030, 0.215, -0.195), (0.085, 0.110, -0.215), (0.130, 0.014, -0.235), (0.165, 0.010, -0.236)], 0.0105, "metal_brushed", n=7)
    ) + tube([(-0.085, 0.110, -0.215), (0.085, 0.110, -0.215)], 0.009, "metal_brushed", n=6, smooth=False)
    # tail: a small lamp with a chromed eyebrow
    o += (
        xf(
            lathe([(0.036, 0), (0.036, 0.016, 0.004), (0.030, 0.026, 0.008), (0, 0.030)], "lens_red", axis="z", n=16),
            rot("x", 180 - 14) @ np.diag([1.35, 1, 1]),
            (0, 0.612, -0.846),
        )
        + box((0.106, 0.008, 0.040), "chrome", r=0.003, R=rot("x", -14), t=(0, 0.652, -0.862))
        + plate(0.480, -0.905, 0.16)
    )
    return o


def skin_box(size, at, mat, r):
    return box(size, mat, r=r, t=at)


# ------------------------------------------------------------------ the big one
def maxi():
    o = []
    Rf, Rr, zf, zr = 0.300, 0.290, 0.790, -0.720
    o += wheel(Rf, 0.112, 0.190, zf, spokes=5, mat="rim_silver") + wheel(Rr, 0.140, 0.180, zr, spokes=5, mat="rim_silver")
    o += xf(wheels.disc(0.130, 0.062), None, (0, Rf, zf)) + xf(wheels.disc(0.120, -0.075), None, (0, Rr, zr))
    # tail: high, sharp, wide at the hips
    rows = []
    for z, top, w, low in (
        (-1.105, 0.880, 0.050, 0.835),
        (-1.080, 0.892, 0.100, 0.775),
        (-0.980, 0.892, 0.155, 0.700),
        (-0.800, 0.855, 0.190, 0.600),
        (-0.580, 0.770, 0.205, 0.470),
        (-0.360, 0.715, 0.208, 0.350),
        (-0.180, 0.690, 0.200, 0.270),
        (-0.070, 0.600, 0.188, 0.225),
        (-0.020, 0.440, 0.180, 0.215),
        (0.030, 0.360, 0.185, 0.215),
    ):
        h = top - low
        rows.append(
            [
                (0, top, z),
                (w * 0.6, top, z),
                (w * 0.92, top - h * 0.12, z),
                (w, top - h * 0.36, z, 0.02),
                (w * 0.93, low + h * 0.28, z),
                (w * 0.84, low, z),
            ]
        )
    B = loft(rows, out=lambda p: A([p[0], 0.2 * (p[1] - 0.5), 0]), sym=(True, False))
    o += both([grid(B, "paint", a=8, hmax=0.08)])
    # a dark waist, and lamps cut into the corner
    U, V = lambda a, b, n: np.linspace(a, b, n), None
    band = B.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.003))
    o += (
        both([grid(band, "plastic_black", U(0.72, 0.995, 5), U(0.16, 0.93, 14))])
        + both([grid(band, "lens_red", U(0.30, 0.62, 6), U(0.035, 0.115, 4))])
        + both([grid(band, "lens_orange", U(0.44, 0.60, 4), U(0.118, 0.150, 2))])
    )
    # floor and tunnel
    rows = [
        [(0, y, z), (0.075, y, z), (0.105, y - 0.02, z, 0.02), (0.120, 0.268, z, 0.02), (0.200, 0.262, z), (0.214, 0.225, z)]
        for z, y in ((-0.05, 0.430), (0.10, 0.400), (0.25, 0.420), (0.40, 0.520))
    ]
    o += skin(rows, lambda p: A([p[0] * 0.4, 1, 0]), "plastic_black", (True, False)) + both(
        [
            grid(
                loft(
                    [[(0.214, 0.245, z), (0.222, 0.215, z), (0.205, 0.160, z), (0.120, 0.125, z)] for z in (-0.12, 0.1, 0.3, 0.46)],
                    out=(1, -0.3, 0),
                ),
                "paint",
                a=12,
                hmax=0.2,
            )
        ]
    )
    # face
    rows = []
    for y, zc, w, zs in (
        (1.100, 0.420, 0.100, 0.345),
        (1.050, 0.520, 0.160, 0.360),
        (0.980, 0.610, 0.200, 0.385),
        (0.900, 0.690, 0.222, 0.400),
        (0.800, 0.755, 0.234, 0.400),
        (0.700, 0.780, 0.236, 0.385),
        (0.610, 0.745, 0.230, 0.365),
        (0.500, 0.640, 0.222, 0.345),
        (0.380, 0.560, 0.216, 0.335),
        (0.240, 0.500, 0.200, 0.330),
    ):
        d = zc - zs
        rows.append(
            [(0, y, zc), (w * 0.38, y, zc - d * 0.10), (w * 0.74, y, zc - d * 0.38), (w * 0.96, y, zc - d * 0.72, 0.015), (w, y, zs)]
        )
    F = loft(rows, out=(0.3, 0, 1), sym=(True, False))
    o += both([grid(F, "paint", a=8, hmax=0.08)])
    g = F.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0035))
    h = F.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0060))
    slant = lambda S, mat, u0, u1, v0, v1, k: both([slanted(S, mat, u0, u1, v0, v1, k)])
    o += (
        slant(g, "plastic_gloss", 0.22, 0.80, 0.33, 0.52, -0.10)
        + slant(h, "lamp_white", 0.28, 0.70, 0.36, 0.47, -0.10)
        + slant(h, "lens_orange", 0.72, 0.79, 0.335, 0.43, -0.05)
        + both([grid(g, "plastic_black", U(0, 0.34, 4), U(0.52, 0.62, 3))])
        + both([grid(g, "plastic_black", U(0, 0.97, 8), U(0.70, 0.99, 6))])
    )
    # behind it: a black wall with two pockets
    o += skin(
        [
            [(0, y, z), (w * 0.6, y, z + 0.01), (w, y, z + 0.035)]
            for y, z, w in (
                (0.500, 0.395, 0.205),
                (0.700, 0.345, 0.222),
                (0.900, 0.320, 0.212),
                (1.020, 0.330, 0.170),
                (1.090, 0.372, 0.100),
            )
        ],
        (0, 0, -1),
        "plastic_black",
        (True, False),
    ) + both(box((0.125, 0.120, 0.02), "plastic_grey", r=0.008, R=rot("x", 8), t=(0.120, 0.800, 0.330)))
    # windscreen, tall enough for a coat and a tie
    rows = [
        [(0, y, z), (w * 0.5, y, z - w * 0.10), (w * 0.86, y, z - w * 0.38), (w, y, z - w * 0.72)]
        for y, z, w in (
            (1.020, 0.575, 0.165),
            (1.120, 0.505, 0.205),
            (1.260, 0.420, 0.222),
            (1.390, 0.345, 0.210),
            (1.465, 0.305, 0.165),
            (1.492, 0.292, 0.085),
        )
    ]
    W = loft(rows, out=(0, 0.3, 1), sym=(True, False))
    o += both([grid(W, "glass_side" if LEVEL[0] < 2 else "screen_far", a=9, hmax=0.09)])
    o += both(tube([(0.150, 1.02, 0.465), (0.150, 1.150, 0.420), (0.120, 1.215, 0.425)], 0.006, "metal_dark", n=6))
    # bars in their cover
    for s in (1, -1):
        o += tube(
            [(0, 1.085, 0.235), (s * 0.12, 1.090, 0.235), (s * 0.24, 1.080, 0.185)],
            lambda t: 0.036 - 0.014 * t,
            "plastic_black",
            n=9,
            caps=False,
        )
    o += (
        box((0.190, 0.060, 0.085), "plastic_black", r=0.022, R=rot("x", -30), t=(0, 1.095, 0.270))
        + box((0.130, 0.005, 0.055), "glass_dark", r=0.002, R=rot("x", -38), t=(0, 1.128, 0.250))
        + xf(grips(0.375, 0, 0, 0.017), None, (0, 1.068, 0.150))
        + mirror_(0.330, 1.265, 0.205, (0.215, 1.090, 0.205), 0.066)
        + mirror_(-0.330, 1.265, 0.205, (-0.215, 1.090, 0.205), 0.066)
    )
    o += fender(Rf, zf, 18, 165, 0.078, 0.026, 0.055, "paint", R0=Rf)
    o += both(tube([(0.082, 0.300, 0.790), (0.082, 0.420, 0.725), (0.074, 0.640, 0.610)], 0.024, "metal_dark", n=8, smooth=False)) + xf(
        wheels.caliper("metal_dark", 0.06, 0.04, 0.045), rot("x", 60), (0.068, Rf + 0.02, zf - 0.115)
    )
    # a saddle in two steps
    rows = []
    for z, top, w, low in (
        (-1.000, 0.925, 0.090, 0.880),
        (-0.960, 0.955, 0.130, 0.870),
        (-0.820, 0.960, 0.150, 0.845),
        (-0.640, 0.945, 0.158, 0.800),
        (-0.585, 0.900, 0.162, 0.770),
        (-0.540, 0.838, 0.166, 0.752),
        (-0.420, 0.806, 0.168, 0.730),
        (-0.250, 0.802, 0.150, 0.705),
        (-0.130, 0.798, 0.105, 0.690),
        (-0.075, 0.770, 0.060, 0.680),
    ):
        rows.append([(0, top, z), (w * 0.6, top + 0.002, z), (w * 0.93, top - 0.014, z), (w, top - 0.040, z), (w * 0.95, low, z)])
    o += skin(rows, lambda p: A([p[0], p[1] - 0.82, 0]), "seat", (True, False), hmax=0.07)
    # the box: helmet, waterproofs, shopping
    c = (0, 1.115, -1.115)
    rows = [
        [
            (0, c[1] + 0.165 * s**0.5, z),
            (0.13 * s**0.5, c[1] + 0.162 * s**0.5, z),
            (0.205 * s**0.5, c[1] + 0.125 * s, z, 0.03),
            (0.222 * s**0.5, c[1] - 0.02, z),
            (0.200 * s**0.5, c[1] - 0.115 * s, z, 0.03),
            (0.10 * s, c[1] - 0.130 * s**0.5, z),
            (0, c[1] - 0.130 * s**0.5, z),
        ]
        for z, s in (
            (c[2] - 0.208, 0.30),
            (c[2] - 0.195, 0.74),
            (c[2] - 0.130, 0.96),
            (c[2], 1),
            (c[2] + 0.130, 0.98),
            (c[2] + 0.185, 0.78),
            (c[2] + 0.198, 0.34),
        )
    ]
    X = loft(rows, out=lambda p: p - A(c))
    X = loft(rows, out=lambda p: p - A(c), sym=(True, True))
    o += both([grid(X, "plastic_black", a=9, hmax=0.085)])
    xs = X.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.003))
    o += (
        both([grid(xs, "lens_red", U(0.02, 0.60, 6), U(0.045, 0.075, 2))])
        if False
        else both(box((0.150, 0.034, 0.008), "lens_red", r=0.003, t=(0.100, 1.085, -1.326)))
        + both(tube([(0.222, 1.090, -1.24), (0.2265, 1.090, -1.115), (0.222, 1.090, -0.99)], 0.004, "plastic_grey", n=5))
    )
    for s in (1, -1):
        o += tube(
            [(s * 0.07, 0.885, -0.93), (s * 0.085, 0.945, -1.02), (s * 0.085, 0.975, -1.12), (s * 0.07, 0.975, -1.25)],
            0.012,
            "metal_dark",
            n=7,
        )
    # engine, belt cover on the left, a silencer as big as a thigh on the right
    o += (
        box((0.105, 0.150, 0.460), "metal_cast", r=0.045, R=rot("x", 4), t=(0.130, 0.310, -0.560))
        + box((0.240, 0.180, 0.260), "metal_dark", r=0.03, t=(0, 0.330, -0.330))
        + xf(
            lathe(
                [(0, -0.225), (0.050, -0.222, 0.012), (0.068, -0.17, 0.02), (0.074, 0.06, 0.03), (0.055, 0.20, 0.02), (0, 0.215)],
                "metal_dark",
                axis="z",
                n=18,
            ),
            rot("x", 12),
            (-0.170, 0.385, -0.850),
        )
        + box((0.012, 0.100, 0.260), "metal_brushed", r=0.005, R=rot("x", 12), t=(-0.243, 0.400, -0.850))
        + tube([(-0.10, 0.22, -0.35), (-0.150, 0.260, -0.52), (-0.170, 0.335, -0.66)], 0.021, "metal_heat", n=8)
    )
    o += (
        both(tube([(0.145, 0.355, -0.720), (0.158, 0.640, -0.640)], 0.021, "metal_dark", n=9, smooth=False))
        + tube([(0, 0.74, -1.05), (0, 0.62, -1.10), (0, 0.48, -1.11)], 0.030, "plastic_black", n=6, ry=0.5)
        + plate(0.560, -1.140, 0.26)
    )
    o += tube([(0.120, 0.200, -0.080), (0.165, 0.110, -0.060), (0.200, 0.010, -0.040)], 0.012, "metal_dark", n=7) + box(
        (0.045, 0.008, 0.040), "metal_dark", r=0.003, t=(0.205, 0.008, -0.038)
    )
    return o


def helmet():
    """An open one, from when the scooter was new, hung on the left mirror by whoever will be back in a minute."""
    R = rot("z", -14) @ rot("x", 16)
    at = (0.243, 1.158, 0.228)
    o = lathe(
        [(0.112, -0.105), (0.128, -0.075, 0.02), (0.139, -0.010, 0.05), (0.128, 0.070, 0.05), (0.078, 0.126, 0.04), (0, 0.142)],
        "helmet_old",
        axis="y",
        n=26,
    ) + lathe([(0.106, -0.104), (0.120, -0.050, 0.02), (0.118, 0.040, 0.05), (0.060, 0.108, 0.03), (0, 0.118)], "cloth", axis="y", n=20)
    o += tube(
        [(0.110 * math.cos(t), -0.106, 0.110 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 33)],
        0.0065,
        "rubber",
        n=6,
        caps=False,
        smooth=False,
    ) + tube(
        [(0.075, -0.10, 0.06), (0.050, -0.215, 0.075), (0.012, -0.245, 0.060), (-0.030, -0.21, 0.03), (-0.075, -0.10, -0.02)],
        0.006,
        "cloth",
        n=5,
        ry=0.35,
    )
    a = np.linspace(-0.95, 0.95, 9)
    P = np.stack(
        [
            np.stack([r * np.sin(a), np.full(9, y) - 0.010 * (a / 0.95) ** 2, r * np.cos(a)], 1)
            for r, y in ((0.136, 0.012), (0.168, 0.000), (0.192, -0.018))
        ],
        1,
    )
    N = np.tile([0, 1.0, 0.2], (9, 3, 1))
    o.append(quads(P, N, "plastic_black"))
    return xf(o, R, at)


def slanted(S, mat, u0, u1, v0, v1, k):
    """A patch of a surface whose far end climbs: a lamp that frowns."""
    u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 5), indexing="ij")
    a = u0 + (u1 - u0) * u
    b = v0 + (v1 - v0) * (0.5 + (v - 0.5) * np.sin(np.clip(u * 2.6 + 0.35, 0, math.pi / 2)) * (1 - 0.35 * u)) + k * u**1.4
    P, N, *_ = S.frame(a, b)
    return quads(P, N, mat)


SPECS = {"old": old, "maxi": maxi}
LODQ = {0: 0.30, 1: 0.10, 2: 0.020}


def assemble(name, lod):
    import bpy
    import materials

    LEVEL[0], Q[0] = max(1, lod), LODQ[lod]
    by = {"body": SPECS[name]()}
    by.update({"helmet": helmet()} if name == "old" else {})
    full = K.tris(by["body"])
    floor = min(c.P[:, 1].min() for c in by["body"])
    assert -0.02 < floor < 0.02, f"stands {floor:.3f} m off the road"
    materials.orient(by)
    by = {n: materials.slim(ch, max(1, lod)) for n, ch in by.items()}
    # each part on its own: most of these have no helmet, and what it hides has to be there when it is gone
    by = {n: materials.cull({n: ch}, need=0.08 if lod < 2 else 0.15)[n] for n, ch in by.items()}
    root = bpy.data.objects.new("root", None)
    bpy.context.scene.collection.objects.link(root)
    for n, ch in by.items():
        x = bpy.data.objects.new(n, K.to_mesh(n, ch))
        bpy.context.scene.collection.objects.link(x)
        x.parent = root
    materials.variant(name)
    bpy.context.scene["vehicle"] = name
    P = np.concatenate([c.P for c in by["body"]])
    print("TRIS", name, "lod", lod, full, "->", K.tris(by["body"]), "size", np.ptp(P, axis=0).round(2))


if __name__ == "__main__":
    import bpy
    import materials

    a = sys.argv[sys.argv.index("--") + 1 :]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    assemble(a[0], int(opt("--lod", 1)))
    materials.apply()
    if "--save" in a:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--save")), compress=True)
