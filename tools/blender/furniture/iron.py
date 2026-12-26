"""What stands at the height of the hands: the fountain, the bollard, the bin, the no-parking sign, the traffic light."""

import math
import numpy as np
from shapes import *
from lamps import door, band

STONE = 0.062  # the kerb of the fountain above the pavement


def nasone(L):
    """The Roman fountain: a cast drum of 1.15 m on its stone, one bent pipe that never stops."""
    far = L > 0
    n = 9 if far else 30
    y = STONE
    res = []
    F = np.array([0, 0, -0.16])
    body = []
    if far:
        body += turn_smooth(
            [
                (0.166, y),
                (0.166, y + 0.20),
                (0.138, y + 0.30),
                (0.145, y + 0.37),
                (0.125, y + 0.41),
                (0.121, y + 0.98),
                (0.150, y + 1.02),
                (0.150, y + 1.06),
            ],
            "cast",
            n,
        ) + turn([(0.150, y + 1.06), (0.085, y + 1.075), (0.06, y + 1.12), (0, y + 1.15)], "cast", n)
        body += bar([(0, y + 0.665, 0.12), (0, y + 0.66, 0.24), (0, y + 0.56, 0.30)], 0.015, "spout", n=4)
        res = xf(body, None, F)
        return res + slab((0.92, STONE, 1.06), "stone", (0, STONE / 2, 0.05), skip=("-y",)) + slab(
            (0.24, 0.004, 0.24), "grate", (0, STONE, DRAIN)
        ), SOCK
    body += turn(
        [(0.170, y - 0.01), (0.170, y + 0.195, 0.012), (0.158, y + 0.215, 0.01), (0.139, y + 0.285, 0.03), (0.137, y + 0.315)],
        "cast",
        n,
        a=22,
    )  # foot
    body += turn(
        [(0.137, y + 0.315), (0.152, y + 0.330, 0.012), (0.152, y + 0.368, 0.012), (0.131, y + 0.390, 0.006), (0.1275, y + 0.415)],
        "cast",
        n,
        a=22,
    )
    body += (
        turn([(0.1275, y + 0.415), (0.1235, y + 0.845)], "cast_body", n)
        + turn([(0.1235, y + 0.845), (0.138, y + 0.855, 0.008), (0.138, y + 0.880, 0.008), (0.1235, y + 0.890)], "cast", n, a=22)
        + turn([(0.1235, y + 0.890), (0.1235, y + 0.985)], "cast_body", n)
    )
    body += turn(
        [
            (0.1235, y + 0.985),
            (0.134, y + 1.000, 0.008),
            (0.152, y + 1.018, 0.01),
            (0.156, y + 1.045, 0.012),
            (0.147, y + 1.062, 0.004),
            (0.146, y + 1.066),
        ],
        "cast",
        n,
        a=22,
    ) + turn([(0.146, y + 1.066), (0.140, y + 1.072, 0.004), (0.084, y + 1.079), (0.080, y + 1.083)], "cast", n)
    # the hat: a shell with sixteen petals
    pet = lambda A, Y: 0.0065 * np.abs(np.cos(8 * A)) * np.interp(Y, [y + 1.083, y + 1.10, y + 1.135, y + 1.150], [0.4, 1, 0.8, 0])
    t = np.linspace(0, math.pi / 2, 7)
    body += turn_smooth(np.stack([0.078 * np.cos(t) ** 0.8, y + 1.082 + 0.066 * np.sin(t)], 1), "cast", 48, wobble=pet) + ball(
        (0, y + 1.150, 0), 0.013, "cast", 8, 5
    )
    # boss, spout, the plug behind, the plate with two screws, the arms of the city without a word on them
    ys = y + 0.665
    body += turn(
        [
            (0.050, 0.118),
            (0.050, 0.128, 0.004),
            (0.040, 0.133),
            (0.040, 0.141, 0.004),
            (0.029, 0.146),
            (0.029, 0.154, 0.004),
            (0.019, 0.158),
        ],
        "cast",
        22,
        axis="z",
        c=(0, ys, 0),
        a=22,
    )
    body += bar(
        [
            (0, ys, 0.148),
            (0, ys + 0.010, 0.185),
            (0, ys + 0.004, 0.225),
            (0, ys - 0.030, 0.262),
            (0, ys - 0.075, 0.283),
            (0, ys - 0.118, 0.290),
        ],
        lambda s: 0.0145 - 0.001 * s + 0.003 * math.exp(-(((s - 0.97) / 0.03) ** 2)),
        "spout",
        n=10,
        ds=0.03,
        a=16,
        caps=False,
    )
    body += turn([(0.0115, 0), (0.0150, 0.001), (0.0150, 0.02)], "spout", 12, axis=(0, 1, -0.07), c=(0, ys - 0.118, 0.290)) + [
        Chunk(c.P, -c.N, c.F, c.UV, "black_in")
        for c in turn([(0.0112, 0), (0.0112, 0.03), (0, 0.03)], "black_in", 10, axis=(0, 1, -0.07), c=(0, ys - 0.118, 0.290))
    ]
    body += xf(
        turn(
            [(0.013, 0.115), (0.013, 0.150), (0.018, 0.150), (0.018, 0.163, 0.003), (0.007, 0.166), (0.007, 0.185), (0, 0.186)],
            "brass_old",
            8,
            axis="z",
            c=(0, y + 0.935, 0),
        ),
        rot("y", 98),
    )
    body += wrap_plate(0.1240, y + 0.935, 0.078, 0.058, "cast", 0.0035) + shield(0.1246, y + 0.78, "cast")
    res += xf(body, None, F)
    # the stone: worn slab with a bowl where the water has been falling since before anybody was born
    w, d, cz = 0.47, 0.55, 0.05
    us = np.linspace(-w, w, 17)
    vs = np.unique(np.concatenate([np.linspace(-d, d, 9), np.linspace(-0.10, 0.32, 11)]))
    wear = lambda a, b: 0.004 * np.sin(a * 5 + 1) * np.cos(b * 4) + 0.0015 * np.sin(a * 17 + b * 13)

    def top(u, v):
        z = v + cz
        q = np.maximum(np.abs(u) / 0.20, np.abs(z - DRAIN) / 0.20)
        bowl = np.clip(1 - np.hypot(u / 0.30, (z - DRAIN) / 0.30), 0, 1)
        e = np.minimum(w - np.abs(u), d - np.abs(v))
        h = STONE - 0.003 + wear(u, z) * 0.55 - 0.036 * np.clip(bowl * 2.4, 0, 1) ** 1.2 - 0.012 * np.exp(-e / 0.014)
        r = 1 - 0.004 * (np.sin(u * 31) * np.sin(v * 27)) * (e < 0.001)
        return np.stack([u * r, h, z], -1)

    res += sheet(top, us, vs, "stone", (0, 1, 0))
    rim = np.concatenate([[(u, -d) for u in us], [(w, v) for v in vs[1:]], [(u, d) for u in us[::-1][1:]], [(-w, v) for v in vs[::-1][1:]]])
    E = top(rim[:, 0], rim[:, 1])
    q = np.stack([E * [1, 0, 1] - [0, 0.03, 0], E], 1)
    c = skin(q, "stone")
    s = np.sign((c.N * (c.P - [0, 0, cz])).sum())
    res.append(Chunk(c.P, c.N * s, c.F, c.UV, "stone"))
    g = STONE - 0.036
    bars = [(-0.085 + 0.034 * i) for i in range(6)]
    res += slab((0.25, 0.010, 0.25), "black_in", (0, g - 0.010, DRAIN), skip=("-y", "-x", "+x", "-z", "+z"))
    for s in (-1, 1):
        res += cube((0.25, 0.014, 0.030), "grate", 0.003, t=(0, g + 0.002, DRAIN + s * 0.110)) + cube(
            (0.030, 0.014, 0.19), "grate", 0.003, t=(s * 0.110, g + 0.002, DRAIN)
        )
    for b in bars[1:-1] if len(bars) > 5 else bars:
        res += cube((0.017, 0.012, 0.20), "grate", 0.003, skip=("-y", "-z", "+z"), t=(b, g + 0.001, DRAIN))
    return res, SOCK


DRAIN = -0.16 + 0.312
SOCK = {"socket_water": (0, STONE + 0.665 - 0.120, -0.16 + 0.290), "socket_drain": (0, STONE - 0.030, DRAIN)}


def wrap_plate(r, y, w, h, mat, th, face=0.0):
    k = w / 2 / r
    res = []
    for a0, a1 in ((-k, k),):
        A = np.linspace(a0, a1, 5)
        at = lambda a, q, d: (np.sin(a + face) * (r + d), y + q, np.cos(a + face) * (r + d))
        P = np.array([[at(a, q, th) for a in A] for q in (-h / 2, h / 2)])
        N = np.array([[(math.sin(a + face), 0, math.cos(a + face)) for a in A]] * 2)
        res += [quads(P, N, mat)]
        loop = [(a, -h / 2) for a in A] + [(a, h / 2) for a in A[::-1]]
        q = np.array([[at(a, b, d) for d in (0, th)] for a, b in loop + loop[:1]])
        c = skin(q, mat)
        s = np.sign(((c.P - q[:, 1].mean(0)) * c.N).sum())
        res.append(Chunk(c.P, c.N * s, c.F, c.UV, mat))
    for s in (-1, 1):
        a = s * k * 0.72
        res += turn([(0.004, 0), (0.004, 0.0025), (0, 0.0025)], "rust", 6, axis=(math.sin(a), 0, math.cos(a)), c=at(a, 0, th))
    return res


def shield(r, y, mat):
    """A crowned shield in relief, worn by a hundred coats of paint."""
    on = lambda q, d: (
        np.stack([np.sin(q[:, 0] / r) * (r + d), y + q[:, 1], np.cos(q[:, 0] / r) * (r + d)], 1),
        np.stack([np.sin(q[:, 0] / r), 0 * q[:, 0], np.cos(q[:, 0] / r)], 1),
    )
    res = []
    out = np.array(
        [
            (-0.030, 0.034),
            (-0.012, 0.028),
            (0, 0.033),
            (0.012, 0.028),
            (0.030, 0.034),
            (0.028, 0.010),
            (0.031, -0.006),
            (0.020, -0.026),
            (0, -0.042),
            (-0.020, -0.026),
            (-0.031, -0.006),
            (-0.028, 0.010),
        ]
    )
    cr = np.array(
        [
            (-0.026, 0.040),
            (0.026, 0.040),
            (0.029, 0.046),
            (0.033, 0.062),
            (0.019, 0.054),
            (0.011, 0.066),
            (0, 0.055),
            (-0.011, 0.066),
            (-0.019, 0.054),
            (-0.033, 0.062),
            (-0.029, 0.046),
        ]
    )
    for lp, d in ((out, 0.0055), (out * 0.78, 0.0075), (cr, 0.0065)):
        for a, k in ((1.0, d - 0.002), (0.93, d)):
            c = lp.mean(0)
            X = c + (lp - c) * a
            res += patch(X, lambda q: on(q, k), mat)
        P0, N0 = on(lp * 1.0, 0)
        P1, _ = on(lp, d - 0.002)
        q = np.stack([P0, P1], 1)
        q = np.concatenate([q, q[:1]])
        c = skin(q, mat)
        s = np.sign(((c.P - P1.mean(0)) * c.N).sum())
        res.append(Chunk(c.P, c.N * s, c.F, c.UV, mat))
    return res


def bollard(L):
    """The "parigino" of San Lorenzo: cast iron, a neck, a ball. Somebody parked into this one, and it never stood straight again."""
    far = L > 0
    hit = lambda P: (
        P
        + np.stack(
            [0.030 * np.clip(P[:, 1] / 0.8, 0, 1) ** 1.6 + 0 * P[:, 0], 0 * P[:, 0], -0.018 * np.clip(P[:, 1] / 0.8, 0, 1) ** 1.3], 1
        )
    )
    if far:
        return moved(
            turn_smooth([(0.055, 0), (0.040, 0.05), (0.036, 0.66)], "iron_post", 5)
            + turn([(0.036, 0.66), (0.046, 0.69), (0.043, 0.765), (0, 0.80)], "iron_post", 5),
            hit,
        ), {}
    n = 18
    dent = lambda A, Y: (
        -0.0075 * np.exp(-(((Y - 0.37) / 0.035) ** 2)) * np.exp(-(((A - 2.1) / 0.55) ** 2))
        - 0.004 * np.exp(-(((Y - 0.52) / 0.02) ** 2)) * np.exp(-(((A - 4.4) / 0.4) ** 2))
    )
    res = turn(
        [(0.066, 0), (0.064, 0.012, 0.004), (0.056, 0.020, 0.004), (0.050, 0.052, 0.006), (0.0415, 0.062)], "iron_post", n
    ) + turn_smooth(
        [
            (0.0415, 0.062),
            (0.0405, 0.20),
            (0.040, 0.31),
            (0.0398, 0.345),
            (0.0396, 0.38),
            (0.0393, 0.42),
            (0.039, 0.49),
            (0.0388, 0.52),
            (0.0385, 0.55),
            (0.0378, 0.640),
        ],
        "iron_post",
        n,
        wobble=dent,
    )
    res += turn(
        [(0.0378, 0.640), (0.0465, 0.646, 0.003), (0.0465, 0.664, 0.003), (0.030, 0.674, 0.004), (0.0265, 0.690), (0.0265, 0.712)],
        "iron_post",
        n,
        a=24,
    )
    t = np.linspace(-1.02, math.pi / 2, 9)
    res += turn_smooth(np.stack([0.0455 * np.cos(t), 0.744 + 0.0455 * np.sin(t) * 1.06], 1), "iron_post", n) + turn(
        [(0.012, 0.790), (0.009, 0.7975, 0.002), (0, 0.800)], "iron_post", 8
    )
    return moved(res, hit), {}


def bin_(L):
    """Street bin of dark cast iron: ribbed drum, a hood on four feet, the bag folded over the mouth."""
    far = L > 0
    res = []
    R = 0.205
    if far:
        return turn([(0.225, 0), (R, 0.06), (R, 0.74)], "bin", 8) + turn([(R - 0.02, 0.74), (R - 0.02, 0.86)], "bag", 8) + turn(
            [(0.23, 0.86), (0.225, 0.90), (0.10, 0.965), (0, 0.975)], "bin", 8
        ), {}
    res += (
        turn([(0.232, 0), (0.232, 0.040, 0.006), (0.214, 0.058, 0.008), (R, 0.075)], "bin", 32)
        + turn([(R, 0.075), (R, 0.690)], "bin_rib", 32)
        + turn(
            [(R, 0.690), (0.222, 0.700, 0.006), (0.222, 0.728, 0.006), (0.206, 0.742, 0.004), (0.186, 0.742), (0.186, 0.70)],
            "bin",
            32,
            a=20,
        )
    )
    rng = np.random.default_rng(8)
    f = rng.uniform(0, 6, 4)
    fold = lambda A, Y: (
        0.004 * np.sin(5 * A + f[0]) * np.interp(Y, [0.60, 0.69, 0.74, 0.80], [1, 0.1, 0.1, 0.6]) + 0.0022 * np.sin(13 * A + f[1] + Y * 30)
    )
    res += turn_smooth(
        [
            (0.214, 0.640),
            (0.2165, 0.690),
            (0.2275, 0.702),
            (0.2285, 0.730),
            (0.212, 0.764),
            (0.190, 0.768),
            (0.172, 0.745),
            (0.160, 0.66),
            (0.10, 0.58),
            (0.0, 0.57),
        ],
        "bag",
        34,
        wobble=lambda A, Y: fold(A, Y) + 0.003 * (Y < 0.69) * np.sin(9 * A + f[2]),
    )
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        q = lambda r, y: (r * math.sin(a), y, r * math.cos(a))
        res += strap([q(0.200, 0.735), q(0.205, 0.81), q(0.200, 0.885)], 0.052, 0.010, "bin", side=(math.cos(a), 0, -math.sin(a)))
    res += turn(
        [
            (0.186, 0.872),
            (0.236, 0.872),
            (0.241, 0.880, 0.004),
            (0.241, 0.905, 0.006),
            (0.226, 0.918, 0.006),
            (0.150, 0.958, 0.05),
            (0.050, 0.982, 0.03),
            (0.032, 0.985),
            (0.028, 0.997, 0.004),
            (0, 0.999),
        ],
        "bin",
        32,
        a=18,
    ) + turn([(0.19, 0.874), (0, 0.874)][::1], "bin", 20)
    res += wrap_plate(R + 0.008, 0.50, 0.10, 0.13, "brass_old", 0.003) + door(R + 0.006, 0.16, 0.05, 0.035, "bin", 1.2)
    return moved(res, lambda P: P + np.stack([0.022 * P[:, 1], 0 * P[:, 0], -0.012 * P[:, 1]], 1)), {}


def sign_no(L):
    """No parking: a disc that lost its colours to the sun, on a zinc pole that took a mirror or two."""
    far = L > 0
    res = []
    n = 5 if far else 12
    tilt = lambda P: P + np.stack([0.020 * P[:, 1], 0 * P[:, 0], 0.004 * P[:, 1]], 1)
    Rd = 0.205
    y = 2.16
    res += (
        turn([(0.030, 0), (0.030, 1.2)], "zinc_low", n)
        + turn([(0.030, 1.2), (0.030, 2.46)], "zinc", n)
        + turn([(0.032, 2.455), (0.030, 2.475), (0, 2.48)], "black", n)
    )
    face = (
        turn([(Rd, 0.0), (Rd, 0.012, 0.003), (Rd - 0.006, 0.012), (Rd - 0.006, 0.009)], "alu", 10 if far else 32, axis="z", c=(0, y, 0.040))
        if not far
        else []
    )
    k = 10 if far else 32
    ring = ellipse(0, 0, Rd - 0.004, n=k)
    res += (
        face
        + patch(ring, lambda q: (np.stack([q[:, 0], y + q[:, 1], 0 * q[:, 0] + 0.049], 1), np.tile([0, 0, 1.0], (len(q), 1))), "sign_blue")
        + patch(ring, lambda q: (np.stack([q[:, 0], y + q[:, 1], 0 * q[:, 0] + 0.040], 1), np.tile([0, 0, -1.0], (len(q), 1))), "alu")
    )
    if not far:
        res += turn([(0.075, 0), (0.060, 0.012, 0.004), (0.032, 0.022)], "mortar", 14) + [
            c
            for s in (-0.09, 0.09)
            for c in slab((0.24, 0.030, 0.008), "zinc", (0, y + s, 0.035))
            + turn([(0.0305, y + s - 0.015), (0.034, y + s - 0.015), (0.034, y + s + 0.015), (0.0305, y + s + 0.015)], "zinc", 12)
        ]
        res += (
            slab((0.20, 0.095, 0.003), "sign_white", (0, 1.80, 0.034))
            + slab((0.05, 0.02, 0.006), "zinc", (0, 1.80, 0.030))
            + [c for q in (1.02, 1.10) for c in band(0.030, q, "steel", 0.010, 1.0)]
        )
    return moved(res, tilt), {}


def traffic_light(L):
    """Three lamps on a dark green post, dusty hoods, a box for whoever walks."""
    far = L > 0
    res = []
    n = 5 if far else 14
    W, D, y0, h = 0.285, 0.175, 2.42, 0.295
    z = 0.165
    res += (
        turn([(0.060, 0), (0.060, 1.3)], "green", n)
        + turn([(0.060, 1.3), (0.052, 1.36), (0.050, 3.42)], "green", n)
        + turn([(0.052, 3.42), (0.03, 3.45), (0, 3.455)], "green", n)
    )
    names = ("lens_green", "lens_amber", "lens_red")
    if far:
        res += slab((W, 3 * h, D), "signal", (0, y0 + 1.5 * h, z)) + slab((0.24, 0.25, 0.12), "signal", (0.17, 2.05, 0))
        for i, m in enumerate(names):
            res += patch(
                ellipse(0, 0, 0.10, n=7),
                lambda q: (
                    np.stack([q[:, 0], y0 + (i + 0.5) * h + q[:, 1], 0 * q[:, 0] + z + D / 2 + 0.004], 1),
                    np.tile([0, 0, 1.0], (len(q), 1)),
                ),
                m,
            )
        return res, {"socket_red": (0, y0 + 2.5 * h, z + D / 2), "socket_green": (0, y0 + 0.5 * h, z + D / 2)}
    res += (
        turn([(0.105, 0), (0.105, 0.012, 0.003), (0.066, 0.02), (0.066, 0.10, 0.005), (0.0605, 0.11)], "green", 18)
        + door(0.060, 0.55, 0.078, 0.26, "green", face=0.5)
        + [
            c
            for y in (y0 + 0.12, y0 + 0.76)
            for c in cube((0.05, 0.035, 0.12), "signal", 0.004, t=(0, y, 0.06))
            + turn([(0.051, y - 0.02), (0.057, y - 0.02), (0.057, y + 0.02), (0.051, y + 0.02)], "signal", 14)
        ]
    )
    for i, m in enumerate(names):
        c = np.array([0, y0 + (i + 0.5) * h, z])
        res += cube((W, h - 0.006, D), "signal", 0.022, t=c) + slab(
            (W - 0.03, 0.010, D - 0.03), "black", c + (0, h / 2, 0), skip=("-y", "+y")
        )
        f = z + D / 2
        res += turn([(0.118, -0.002), (0.118, 0.012, 0.003), (0.104, 0.014), (0.102, 0.002)], "signal", 18, axis="z", c=(0, c[1], f))
        a = np.linspace(-0.16, math.pi + 0.16, 13)
        hood = lambda r, k: np.array(
            [
                [
                    (r * math.cos(q), c[1] + r * math.sin(q), f + (0.012 if j == 0 else 0.035 + 0.165 * max(0, math.sin(q)) ** 0.6))
                    for q in a
                ]
                for j in (0, 1)
            ]
        )
        H = skin(hood(0.112, 0), "signal")
        s = np.sign(((H.P - (0, c[1], f)) * H.N * [1, 1, 0]).sum())
        res += [Chunk(H.P, H.N * s, H.F, H.UV, "signal")]
        H = skin(hood(0.109, 0), "black")
        s = np.sign(((H.P - (0, c[1], f)) * H.N * [1, 1, 0]).sum())
        res += [Chunk(H.P, -H.N * s, H.F, H.UV, "black")]
        t = np.linspace(0, math.pi / 2, 5)[::-1]
        dome = turn_smooth(np.stack([0.101 * np.sin(t[::-1]), 0.022 * np.cos(t[::-1])], 1)[::-1], m, 18)
        res += xf(dome, rot("x", 90), (0, c[1], f + 0.002))
    p = np.array([0.175, 2.06, 0.0])
    res += (
        cube((0.225, 0.25, 0.115), "signal", 0.014, t=p)
        + slab((0.08, 0.04, 0.04), "signal", (0.075, 2.06, 0))
        + cube((0.17, 0.19, 0.012), "black", 0.004, t=p + (0, 0, 0.058))
        + bar([(0.09, 1.98, 0.02), (0.07, 1.90, 0.03), (0.055, 1.80, 0.03)], 0.009, "black", n=6)
    )
    res += cube((0.085, 0.135, 0.062), "box_yellow", 0.010, t=(0, 1.10, 0.086)) + turn(
        [(0.024, 0), (0.024, 0.006, 0.002), (0, 0.010)], "black", 12, axis="z", c=(0, 1.085, 0.117)
    )
    return res, {
        "socket_red": (0, y0 + 2.5 * h, z + D / 2 + 0.02),
        "socket_amber": (0, y0 + 1.5 * h, z + D / 2 + 0.02),
        "socket_green": (0, y0 + 0.5 * h, z + D / 2 + 0.02),
    }
