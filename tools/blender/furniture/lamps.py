"""What gives light: the zinc-coated curve of the suburbs, the lantern on the wall, the cast-iron post of the centre,
the low one of the campus. And the wooden pole that only carries wires."""

import math
import numpy as np
from shapes import *


def lamp(L):
    """Steel post in one piece bent over the road, 7.3 m, arm 1.2 m, old sodium head."""
    far = L > 0
    n = 6 if far else 14
    res = []
    y0, y1, reach = 5.75, 7.26, 0.92  # where the bend starts, where the head sits
    t = np.linspace(0, 1, 5 if far else 13)[:, None]
    a = np.array([0, y0, 0.0])
    b = np.array([0, y0 + 1.25, 0.02])
    c = np.array([0, y1 - 0.02, 0.32])
    d = np.array([0, y1 + 0.10, reach])
    arc = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t**2 * c + t**3 * d
    low = np.array([[0, y, 0] for y in ((0, 2.3) if far else (0, 1.15, 2.3, 4.0))])
    P = np.vstack([low, arc])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    R = np.interp(s, [0, 2.3, 5.75, s[-1]], [0.082, 0.073, 0.056, 0.030])
    T, X, Y = frames(P, up=(0, 0, 1))
    th = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    ring = P[:, None] + R[:, None, None] * (np.cos(th)[None, :, None] * X[:, None] + np.sin(th)[None, :, None] * Y[:, None])
    k = 2 if far else 3  # pieces, so that what is at eye height gets its pixels
    for i, j in ((0, k), (k - 1, len(P))):
        res += sweep(ring[i:j], "zinc_low" if i == 0 else "zinc", caps=(False, False))
    # head: a pressed shell with a bowl under it, tipped up a little
    tip = xf_at((0, y1 + 0.10, reach - 0.06), 9)
    prof = [
        (0, 0.030, 0.032, 0.030),
        (0.05, 0.045, 0.045, 0.040),
        (0.16, 0.095, 0.070, 0.045),
        (0.30, 0.135, 0.082, 0.046),
        (0.46, 0.140, 0.070, 0.044),
        (0.58, 0.105, 0.046, 0.036),
        (0.635, 0.050, 0.020, 0.022),
    ]
    prof = prof[::2] if far else prof
    m = 8 if far else 18
    th = np.linspace(0, 2 * math.pi, m + 1)[:-1]
    shell = [
        [(w * math.copysign(abs(math.cos(q)) ** 0.8, math.cos(q)), (h if math.sin(q) > 0 else lo) * math.sin(q), z) for q in th]
        for z, w, h, lo in prof
    ]
    res += xf(sweep(shell, "head"), *tip)
    bowl = [
        (z, w, dp)
        for z, w, dp in ((0.20, 0.075, 0.012), (0.27, 0.108, 0.050), (0.38, 0.116, 0.072), (0.49, 0.100, 0.050), (0.55, 0.066, 0.012))
    ]
    if far:
        res += xf([sheet_bowl(bowl[::2], 4, "bulb", 1.0)], *tip)
    else:
        res += xf([sheet_bowl(bowl, 8, "glass", 1.0)], *tip) + xf([sheet_bowl(bowl, 6, "bulb", 0.72)], *tip)
        res += xf(slab((0.05, 0.018, 0.085), "head", (0, 0.082, 0.30)), *tip) + xf(
            turn([(0.040, -0.03), (0.043, -0.028), (0.043, 0.05), (0.038, 0.055)], "zinc", 14, axis="z", c=(0, 0, 0.02)), *tip
        )
        # ground: a ring of mortar, the little door, bands, a cable that somebody clipped on
        res += turn([(0.215, 0), (0.20, 0.022, 0.01), (0.135, 0.060, 0.012), (0.079, 0.085)], "mortar", 18, a=22)
        res += door(0.0795, 0.82, 0.10, 0.30, "zinc_low") + [q for y in (2.32, 2.62, 5.2) for q in band(radius(y), y, "steel")]
        res += bar([(radius(y) * -0.75, y, -radius(y) * 0.8) for y in (0.09, 1.2, 2.4, 3.2)], 0.007, "black", n=4, a=36) + turn(
            [(0.0815, 2.27), (0.0815, 2.33)], "zinc", 14
        )
    if far:
        res += turn([(0.20, 0), (0.082, 0.08)], "mortar", 6)
    return res, {"socket_light": (0, 7.3 - 0.02, 1.2)}


radius = lambda y: float(np.interp(y, [0, 2.3, 5.75], [0.082, 0.073, 0.056]))
xf_at = lambda p, pitch: (rot("x", -pitch), np.array(p, float))


def sheet_bowl(prof, m, mat, k):
    """The belly of the lamp: rows across, going down in the middle."""
    a = np.linspace(-math.pi / 2, math.pi / 2, m + 1)
    P = np.array([[(w * k * math.sin(q), -0.036 - dp * k * math.cos(q), 0.38 + (z - 0.38) * k) for q in a] for z, w, dp in prof])
    return down(skin(P, mat))


def down(c):
    return c if c.N[:, 1].mean() < 0 else Chunk(c.P, -c.N, c.F, c.UV, c.mat)


def door(r, y, w, h, mat, face=0.0, th=0.004):
    """Inspection door on a round post: a curved plate with an edge, one triangular lock."""
    k = w / 2 / r
    A = np.linspace(-k, k, 5)
    at = lambda a, q, d: (np.sin(a + face) * (r + d), y + q, np.cos(a + face) * (r + d))
    res = []
    P = np.array([[at(a, q, th) for a in A] for q in (0, h)])
    N = np.array([[at(a, 0, 1 - r) for a in A]] * 2) * [1, 0, 1]
    res += [quads(P, unit(N), mat)]
    rim = [(a, 0) for a in A] + [(a, h) for a in A[::-1]]
    q = np.array([[at(a, b, d) for d in (-0.002, th)] for a, b in rim + rim[:1]])
    res += [skin(q, mat)]
    o = q[:, 1].mean(0)
    c = res[-1]
    s = np.sign(((c.P - o) * c.N).sum())
    res[-1] = Chunk(c.P, c.N * s, c.F, c.UV, mat)
    return res + turn(
        [(0.011, 0), (0.011, 0.006), (0.006, 0.006), (0.0055, 0.002), (0, 0.002)],
        "steel",
        8,
        axis=(math.sin(face), 0, math.cos(face)),
        c=at(0, h * 0.82, th),
    )


def band(r, y, mat, h=0.019, face=2.4):
    return turn([(r, y), (r + 0.0035, y), (r + 0.0035, y + h), (r, y + h)], mat, 14) + xf(
        slab((0.034, h + 0.008, 0.012), mat, (0, y + h / 2, r + 0.006), skip=("-z",)), rot("y", math.degrees(face))
    )


def pole(L):
    """Chestnut trunk that has leaned away from its own wires. The wires pass over the origin; the wood stands behind them."""
    far = L > 0
    n = 6 if far else 14
    rng = np.random.default_rng(3)
    H = 8.5
    top = -0.165  # how far the top has gone sideways at the height of the first wire
    Y = np.array([0, 2.4, H]) if far else np.array([0, 0.5, 1.2, 2.3, 3.6, 5.0, 6.4, 7.6, H])
    bow = lambda y: np.array([top * (y / 7.9) ** 1.35, 0, 0.035 * math.sin(y * 0.55)])
    th = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    ph = rng.uniform(0, 6, 3)

    def ring(y):
        r = np.interp(y, [0, 0.35, 2, H], [0.150, 0.134, 0.124, 0.086])
        q = r * (1 + 0.025 * np.sin(2 * th + ph[0] + y * 0.5) + 0.015 * np.sin(5 * th + ph[1] - y * 0.9))
        c = bow(y)
        return np.stack([c[0] + q * np.sin(th), np.full(n, y), c[2] + q * np.cos(th)], 1)

    R = [ring(y) for y in Y]
    k = 2 if far else 4
    res = sweep(R[:k], "wood_low", (False, False)) + sweep(R[k - 1 :], "wood", (False, True))
    at = lambda y, x=0, z=0: bow(y) + (x, y, z)
    # zinc hat, three spools on their irons, a box, straps, the pipe that takes the wire underground
    for y in (7.9, 7.55, 7.2):
        c = np.array([0, y, 0.0])
        w = at(y)
        if far:
            res += turn([(0.04, y - 0.045), (0.04, y + 0.045)], "china", 5)
            continue
        res += turn(
            [
                (0.022, y - 0.046),
                (0.040, y - 0.044, 0.006),
                (0.043, y - 0.022, 0.008),
                (0.024, y - 0.004, 0.006),
                (0.024, y + 0.004, 0.006),
                (0.043, y + 0.022, 0.008),
                (0.040, y + 0.044, 0.006),
                (0.022, y + 0.046),
            ],
            "china",
            10,
            a=30,
        )
        for s in (-1, 1):
            res += slab((abs(w[0]) + 0.02, 0.006, 0.034), "rust", (w[0] / 2 + 0.005, y + s * 0.056, bow(y)[2] * 0.5))
        res += bar([(0, y - 0.085, 0), (0, y + 0.075, 0)], 0.008, "rust", n=5, smooth=False)
    if not far:
        r = lambda y: float(np.interp(y, [0, 0.35, 2, H], [0.150, 0.134, 0.124, 0.086])) * 1.02
        res += turn([(0.105, 8.50), (0.106, 8.525), (0.05, 8.56), (0, 8.575)], "zinc", 12, c=bow(8.5)) + slab(
            (0.05, 0.95, 0.008), "rust", at(7.55, 0.088, 0), R=rot("y", 90)
        )
        res += [q for y in (7.02, 6.2, 3.05, 2.72) for q in xf(band(r(y), 0, "steel", face=-1.0), None, at(y))]
        b = at(2.88, 0, r(2.9) + 0.055)
        res += (
            cube((0.20, 0.29, 0.10), "box_grey", 0.008, t=b)
            + slab((0.17, 0.012, 0.004), "black", b + (0, -0.10, 0.051))
            + bar(
                [b + (0.05, -0.14, 0), at(2.4, 0.05, r(2.4) + 0.02), at(1.2, 0.055, r(1.2) + 0.018), at(0.0, 0.06, r(0) + 0.012)],
                0.016,
                "pipe",
                n=7,
                a=34,
            )
        )
        res += bar(
            [
                b + (-0.05, 0.14, 0),
                at(3.6, -0.05, r(3.6) + 0.008),
                at(5.5, -0.03, r(5.5) + 0.008),
                at(6.9, 0.05, r(6.9) + 0.01),
                at(7.18, 0.10, 0.04),
                at(7.2, 0.16, 0.02),
            ],
            0.008,
            "black",
            n=4,
            a=36,
        ) + bar([at(7.2, 0.15, 0.02), at(7.05, 0.11, 0.09), at(7.3, 0.10, 0.08), at(7.55, 0.15, 0.02)], 0.006, "black", n=4, a=36)
        res += slab((0.085, 0.115, 0.003), "plate", at(2.05, 0, r(2.05) + 0.003))
    return res, {f"socket_wire_{i + 1}": (0, y, 0) for i, y in enumerate((7.9, 7.55, 7.2))}


WALL = 0.72  # from the light to the plaster


def square(h0, h1, w0, w1):
    return np.array([[(sx * w, y, sz * w) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, w in ((h0, w0), (h1, w1))])


def panes(h0, h1, w0, w1, mat):
    q = square(h0, h1, w0, w1)
    res = []
    for i in range(4):
        P = np.array([q[0, i], q[0, (i + 1) % 4], q[1, (i + 1) % 4], q[1, i]])
        n = unit(np.cross(P[1] - P[0], P[3] - P[0]))
        n = n if n @ (P.mean(0) * [1, 0, 1]) > 0 else -n
        x = unit(P[1] - P[0])
        y = np.cross(n, x)
        res.append(Chunk(P, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], np.stack([(P - P[0]) @ x, (P - P[0]) @ y], 1), mat))
    return res


def edges(h0, h1, w0, w1, r, mat):
    q = square(h0, h1, w0, w1)
    return [c for i in range(4) for c in bar([q[0, i], q[1, i]], r, mat, n=4, smooth=False, caps=False)]


def lamp_wall(L):
    """Square lantern on a cast bracket, as in any lane of the centre: brass that went brown, frosted panes."""
    far = L > 0
    y0, y1, y2 = 4.40, 4.79, 4.935
    b, w, e = 0.098, 0.192, 0.222
    res = []
    hoop = lambda y, w_, t, h, m: [
        c
        for s in (-1, 1)
        for c in slab((2 * w_ + t, h, t), m, (0, y, s * w_)) + slab((t, h, 2 * w_ - t), m, (s * w_, y, 0), skip=("-z", "+z"))
    ]
    if far:
        res += (
            panes(y0, y1, b, w, "bulb")
            + sweep(square(y1, y2, e, 0.10), "brass", (True, True))
            + turn([(0.05, y2), (0.0, y2 + 0.09)], "brass", 5)
            + sweep(square(y0 - 0.10, y0, 0.03, b), "brass", (True, False))
        )
        res += slab((0.03, 0.035, WALL), "iron_blue", (0, y0 - 0.115, -WALL / 2)) + slab(
            (0.012, 0.20, 0.42), "iron_blue", (0, y0 - 0.24, -WALL + 0.21)
        )
        return res, {"socket_light": (0, 4.6, 0)}
    res += (
        panes(y0, y1, b, w, "glass")
        + edges(y0, y1, b, w, 0.0095, "brass")
        + hoop(y0, b, 0.022, 0.024, "brass")
        + hoop(y1 - 0.004, w, 0.022, 0.020, "brass")
    )
    res += (
        sweep([sq for sq in square(y1 + 0.004, y1 + 0.022, e, e)] + [square(0, y1 + 0.030, 1, e - 0.03)[1]], "brass", (True, False))
        + panes(y1 + 0.030, y2, e - 0.035, 0.108, "glass")
        + edges(y1 + 0.026, y2, e - 0.030, 0.112, 0.009, "brass")
        + hoop(y2, 0.106, 0.020, 0.018, "brass")
    )
    res += turn(
        [
            (0.112, y2 + 0.008),
            (0.080, y2 + 0.028, 0.01),
            (0.060, y2 + 0.045),
            (0.060, y2 + 0.066),
            (0.076, y2 + 0.070),
            (0.040, y2 + 0.092, 0.01),
            (0.012, y2 + 0.100),
            (0.012, y2 + 0.112),
        ],
        "brass",
        14,
        a=24,
    ) + ball((0, y2 + 0.128, 0), 0.020, "brass", 8, 5)
    res += turn_smooth([(0.012, 4.445), (0.034, 4.47), (0.050, 4.54), (0.052, 4.60), (0.040, 4.68), (0.012, 4.72)], "bulb", 10) + turn(
        [(0.024, y0), (0.024, y0 + 0.05)], "china", 8
    )
    res += sweep(square(y0 - 0.006, y0, b + 0.008, b + 0.008), "brass", (True, True)) + turn(
        [
            (0.016, y0 - 0.125),
            (0.034, y0 - 0.118, 0.006),
            (0.034, y0 - 0.096, 0.006),
            (0.018, y0 - 0.080, 0.006),
            (0.018, y0 - 0.040, 0.006),
            (0.052, y0 - 0.006),
        ],
        "iron_blue",
        12,
        a=24,
    )
    # the bracket: a round bar, and under it what the foundry liked best
    yb = y0 - 0.108
    wall = -WALL
    res += bar([(0, yb + 0.005, 0.01), (0, yb, -0.35), (0, yb - 0.012, wall)], 0.0135, "iron_blue", n=8) + ball(
        (0, yb + 0.004, 0.022), 0.020, "iron_blue", 8, 5
    )
    res += slab((0.052, 0.40, 0.014), "iron_blue", (0, yb - 0.175, wall + 0.007), skip=("-z",)) + [
        c
        for y in (yb - 0.02, yb - 0.33)
        for c in turn([(0.011, 0), (0.011, 0.007), (0.004, 0.010), (0, 0.010)], "rust", 6, axis="z", c=(0.0, y, wall + 0.014))
    ]
    res += strap(
        [
            (0, yb - 0.345, wall + 0.014),
            (0, yb - 0.335, wall + 0.10),
            (0, yb - 0.24, wall + 0.26),
            (0, yb - 0.13, wall + 0.38),
            (0, yb - 0.055, wall + 0.50),
            (0, yb - 0.03, wall + 0.56),
        ],
        0.022,
        0.009,
        "iron_blue",
    )
    for cz, cy, r, a0, turns in (
        (0.105, -0.105, 0.088, -90, 1.7),
        (0.245, -0.105, 0.066, 200, -1.5),
        (0.115, -0.265, 0.062, 90, 1.4),
        (0.362, -0.066, 0.045, 230, -1.4),
        (0.462, -0.036, 0.026, 230, -1.2),
    ):
        res += strap(spiral((0, yb + cy, wall + cz), r, r * 0.20, a0, turns, n=30), 0.016, 0.007, "iron_blue", a=36) + ball(
            (0, yb + cy, wall + cz), r * 0.22, "iron_blue", 6, 4
        )
    res += bar(
        [
            (0, yb + 0.015, -0.03),
            (0.02, yb + 0.02, -0.3),
            (0.018, yb + 0.012, wall + 0.03),
            (0.02, yb + 0.30, wall + 0.012),
            (0.02, yb + 0.75, wall + 0.010),
        ],
        0.006,
        "black",
        n=4,
        a=36,
    )
    return res, {"socket_light": (0, 4.6, 0)}


def crown(r, y, k, mat, h=0.032):
    """The little palmettes around the hat of a Roman lantern."""
    return [
        c
        for i in range(k)
        for c in xf(
            [
                Chunk(
                    [(-0.4 * h, 0, 0), (0.4 * h, 0, 0), (0.34 * h, 0.55 * h, 0.004), (0, h, 0.008), (-0.34 * h, 0.55 * h, 0.004)],
                    [(0, 0, 1)] * 5,
                    [(0, 1, 2), (0, 2, 4), (4, 2, 3)],
                    np.array([(-0.4, 0), (0.4, 0), (0.34, 0.55), (0, 1), (-0.34, 0.55)]) * h,
                    mat,
                )
            ],
            rot("y", 360 * i / k),
            rot("y", 360 * i / k) @ (0, y, r),
        )
    ]


def lamp_roman(L):
    """Cast-iron post of the centre with a round lantern. The light sits at five metres."""
    far = L > 0
    res = []
    y = 4.66
    if far:
        res += turn_smooth(
            [(0.24, 0), (0.20, 0.16), (0.12, 0.5), (0.085, 0.95), (0.062, 1.2), (0.040, y - 0.22), (0.06, y - 0.1), (0.10, y)], "iron", 7
        ) + turn_smooth([(0.112, y), (0.178, y + 0.40)], "bulb", 7)
        return res + turn([(0.235, y + 0.40), (0.235, y + 0.45), (0.12, y + 0.57), (0.03, y + 0.70)], "iron", 7), {
            "socket_light": (0, 5.0 - 0.13, 0)
        }
    # plinth and first drum
    res += turn(
        [
            (0.262, 0),
            (0.262, 0.055, 0.008),
            (0.232, 0.075, 0.006),
            (0.232, 0.115, 0.006),
            (0.205, 0.135, 0.01),
            (0.186, 0.175, 0.012),
            (0.186, 0.20),
        ],
        "iron",
        18,
    )
    leaf = lambda A, Y: 0.013 * np.abs(np.cos(4 * A)) * np.interp(Y, [0.2, 0.3, 0.62, 0.70], [0.2, 1, 1, 0])
    res += turn_smooth([(0.186, 0.20), (0.178, 0.30), (0.146, 0.46), (0.112, 0.62), (0.104, 0.70)], "iron_leaf", 32, wobble=leaf)
    res += turn([(0.104, 0.70), (0.128, 0.715, 0.006), (0.128, 0.745, 0.006), (0.100, 0.765, 0.006), (0.092, 0.80)], "iron", 18) + turn(
        [(0.088, 0.80), (0.083, 1.38)], "iron_flute", 20
    )
    res += turn(
        [(0.083, 1.38), (0.104, 1.395, 0.008), (0.108, 1.425, 0.008), (0.086, 1.445, 0.006), (0.070, 1.49, 0.02), (0.066, 1.52)], "iron", 18
    )
    res += (
        turn([(0.064, 1.52), (0.052, 3.35)], "iron_flute", 16)
        + turn([(0.052, 3.35), (0.070, 3.365, 0.006), (0.070, 3.40, 0.006), (0.050, 3.42, 0.005), (0.048, 3.46)], "iron", 16)
        + turn([(0.047, 3.46), (0.041, y - 0.30)], "iron", 14)
    )
    res += turn(
        [
            (0.041, y - 0.30),
            (0.066, y - 0.285, 0.006),
            (0.066, y - 0.262, 0.006),
            (0.040, y - 0.235, 0.01),
            (0.036, y - 0.19, 0.02),
            (0.052, y - 0.14, 0.02),
            (0.090, y - 0.075, 0.02),
            (0.112, y - 0.03, 0.008),
            (0.122, y - 0.012),
            (0.122, y + 0.012),
            (0.104, y + 0.016),
        ],
        "iron",
        18,
    )
    # lantern
    g0, g1 = 0.108, 0.176
    h = 0.41
    res += turn_smooth([(g0, y + 0.014), (g1, y + h)], "glass", 18)
    ribs = 6
    for i in range(ribs):
        a = 2 * math.pi * i / ribs
        q = lambda r, yy: (r * math.sin(a), yy, r * math.cos(a))
        res += bar([q(g0 + 0.004, y + 0.01), q(g1 + 0.004, y + h)], 0.0068, "iron", n=4, smooth=False, caps=False)
    res += turn(
        [
            (0.150, y + h - 0.010),
            (0.186, y + h - 0.010),
            (0.190, y + h + 0.012),
            (0.232, y + h + 0.022, 0.006),
            (0.236, y + h + 0.044, 0.006),
            (0.206, y + h + 0.058),
        ],
        "iron",
        18,
    ) + crown(0.224, y + h + 0.044, 18, "iron", 0.040)
    res += turn(
        [
            (0.206, y + h + 0.058),
            (0.190, y + h + 0.085, 0.02),
            (0.120, y + h + 0.150, 0.05),
            (0.074, y + h + 0.172),
            (0.074, y + h + 0.205),
            (0.096, y + h + 0.212, 0.004),
            (0.070, y + h + 0.240, 0.02),
            (0.022, y + h + 0.262, 0.01),
            (0.014, y + h + 0.280),
        ],
        "iron",
        18,
    ) + ball((0, y + h + 0.298, 0), 0.021, "iron", 8, 6, 1.25)
    res += (
        turn_smooth(
            [(0.014, y + 0.06), (0.036, y + 0.09), (0.050, y + 0.17), (0.050, y + 0.24), (0.038, y + 0.31), (0.012, y + 0.345)], "bulb", 10
        )
        + turn([(0.028, y + 0.016), (0.028, y + 0.07)], "china", 8)
        + turn([(0.17, y + h - 0.012), (0.03, y + h - 0.03), (0, y + h - 0.03)], "enamel", 12)
    )
    # door for the electrician, low on the drum
    res += door(0.0862, 0.86, 0.085, 0.24, "iron", face=2.6)
    return res, {"socket_light": (0, y + 0.21, 0)}


def lamp_low(L):
    """The post of the campus lawns: plain steel, a milky cone, a flat hat. The light sits at 3.7 m."""
    far = L > 0
    res = []
    y = 3.50
    if far:
        return turn_smooth([(0.10, 0), (0.052, 0.06), (0.045, 1.2), (0.036, y - 0.06), (0.05, y)], "green", 6) + turn_smooth(
            [(0.085, y), (0.150, y + 0.34)], "bulb", 7
        ) + turn([(0.255, y + 0.34), (0.25, y + 0.37), (0.05, y + 0.455), (0, y + 0.47)], "green", 7), {"socket_light": (0, 3.7, 0)}
    res += turn([(0.150, 0), (0.150, 0.014, 0.003), (0.070, 0.016), (0.070, 0.07, 0.006), (0.0585, 0.078)], "green", 20) + [
        c for i in range(4) for c in xf(nut((0, 0.014, 0.118), (0, 1, 0), 0.0125, 0.014), rot("y", 45 + 90 * i))
    ]
    res += (
        turn([(0.0575, 0.07), (0.0575, 1.10)], "green", 16)
        + turn([(0.0575, 1.10), (0.064, 1.105, 0.003), (0.064, 1.135, 0.003), (0.046, 1.165)], "green", 16)
        + turn([(0.045, 1.16), (0.038, y - 0.09)], "green", 14)
        + door(0.0575, 0.42, 0.075, 0.22, "green", face=0.4)
    )
    res += turn(
        [
            (0.038, y - 0.09),
            (0.052, y - 0.085, 0.004),
            (0.052, y - 0.060, 0.004),
            (0.044, y - 0.05),
            (0.060, y - 0.03, 0.01),
            (0.100, y - 0.012),
            (0.104, y + 0.004),
            (0.088, y + 0.006),
        ],
        "green",
        18,
    )
    res += (
        turn_smooth([(0.086, y + 0.004), (0.120, y + 0.17), (0.150, y + 0.335)], "glass", 18)
        + turn_smooth([(0.014, y + 0.08), (0.034, y + 0.10), (0.042, y + 0.17), (0.034, y + 0.24), (0.010, y + 0.265)], "bulb", 12)
        + turn([(0.030, y + 0.004), (0.030, y + 0.08)], "china", 8)
    )
    for i in range(4):
        a = math.pi * (0.25 + 0.5 * i)
        q = lambda r, yy: (r * math.sin(a), yy, r * math.cos(a))
        res += bar([q(0.098, y), q(0.160, y + 0.34)], 0.0055, "green", n=5, smooth=False, caps=False)
    res += turn(
        [
            (0.145, y + 0.334),
            (0.262, y + 0.334),
            (0.268, y + 0.346, 0.004),
            (0.250, y + 0.362, 0.01),
            (0.070, y + 0.425, 0.02),
            (0.060, y + 0.452, 0.01),
            (0.012, y + 0.466),
            (0, y + 0.468),
        ],
        "green",
        24,
    )
    return res, {"socket_light": (0, 3.7, 0)}
