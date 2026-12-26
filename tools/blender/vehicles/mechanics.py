"""Running gear shared by the two bodies: fork, controls, engine, exhaust, shocks, stands."""

import math
import numpy as np
from kernel import *
import wheels

A = np.array
RAKE = math.radians(26.5)
UP = A([0, math.cos(RAKE), -math.sin(RAKE)])  # along the fork, upwards
AF, AR = A([0, 0.283, 0.667]), A([0, 0.300, -0.667])


def rolling(res, rim_mat="rim", style="y"):
    q = Q[0]
    Q[0] = max(q, 0.14) if LEVEL[0] == 2 else q  # a wheel with corners is the first thing one sees
    try:
        return _rolling(res, rim_mat, style)
    finally:
        Q[0] = q


def _rolling(res, rim_mat, style):
    res["wheel_front"] += xf(
        wheels.tyre(0.283, 0.100, 0.214, 26)
        + wheels.rim(0.214, 0.100, rim_mat, style=style, spread=15.5 if style == "y" else 12)
        + wheels.disc(0.113, 0.046),
        None,
        AF,
    )
    res["wheel_front"] += xf(both(lathe([(0.044, 0.026), (0.044, 0.045), (0.030, 0.047)], "metal_dark", n=20)), None, AF)
    for i in range(5):
        a = math.radians(i * 72 + 18)
        res["wheel_front"] += bolt(
            AF + A([0.048, 0.053 * math.cos(a), 0.053 * math.sin(a)]), (1, 0, 0), "metal_brushed", r=0.0048, kind="allen"
        )
    res["wheel_front"] += lathe([(0.066, 0.043), (0.066, 0.045), (0.040, 0.045)], "metal_dark", c=AF, n=30)
    res["wheel_rear"] += xf(
        wheels.tyre(0.300, 0.112, 0.216, 24, rear=True)
        + wheels.rim(0.216, 0.112, rim_mat, rear=True, style=style, spread=15.5 if style == "y" else 12)
        + wheels.disc(0.108, 0.050, slots=9),
        None,
        AR,
    )


def both(c):
    return mirrored(c)


def fork(res, mat="metal_dark"):
    f = lambda x, s: AF + UP * s + A([x, 0, 0])
    k = "st_black"
    for x in (-0.079, 0.079):
        R = aim(UP)
        res[k] += xf(
            lathe(
                [
                    (0, -0.034),
                    (0.013, -0.034),
                    (0.0165, -0.028, 0.004),
                    (0.0165, 0.020, 0.01),
                    (0.0215, 0.045, 0.01),
                    (0.0215, 0.205),
                    (0.0245, 0.208, 0.002),
                    (0.0245, 0.236, 0.003),
                    (0.0175, 0.240),
                    (0.0150, 0.242),
                ],
                mat,
                axis="z",
                n=22,
            ),
            R,
            f(x, 0),
        )
        res[k] += xf(lathe([(0.0150, 0.236), (0.0150, 0.46)], "chrome", axis="z", n=18), R, f(x, 0))
        res[k] += xf(
            lathe([(0.027, 0.40), (0.030, 0.405, 0.004), (0.030, 0.50, 0.004), (0.026, 0.505)], "plastic_black", axis="z", n=18), R, f(x, 0)
        )
        s = np.sign(x)
        res[k] += lathe(
            [(0.020, 0), (0.020, 0.012, 0.002), (0.012, 0.013), (0.012, 0.020, 0.002), (0, 0.020)],
            "metal_brushed",
            axis=(s, 0, 0),
            c=f(x + s * 0.004, 0),
            n=14,
        )
        # side reflector on its bracket
        p = f(x + s * 0.0235, 0.150) + A([0, 0.010, 0.012])
        R2 = aim((s, 0, 0), up=UP)
        ol = lambda g: poly_r(
            [
                (-0.0115 - g, -0.036 - g, 0.006),
                (0.0115 + g, -0.036 - g, 0.006),
                (0.0115 + g, 0.036 + g, 0.006),
                (-0.0115 - g, 0.036 + g, 0.006),
            ]
        )
        res[k] += xf(extrude(ol(0.002), -0.010, 0.002, "plastic_black", r=0.001, axis="z"), R2, p) + xf(
            extrude(ol(0), 0.002, 0.0052, "reflector_orange", r=0.0014, axis="z"), R2, p
        )
    res[k] += tube([f(-0.095, 0), f(0.095, 0)], 0.0085, "metal_brushed", smooth=False, n=12)
    res[k] += lathe([(0.018, 0.056), (0.018, 0.064), (0.012, 0.064)], "metal_dark", c=AF, n=16) + lathe(
        [(0.024, -0.062), (0.024, -0.040), (0.03, -0.034)], "metal_dark", c=AF, n=18
    )
    # caliper behind the left leg, hose climbing to the handlebar
    R = rot("x", -108)
    c = AF + R @ A([0.046, 0.086, 0])
    res[k] += xf(wheels.caliper(mat), R, c)
    res[k] += extrude(
        poly_r([(0.012, -0.020, 0.006), (0.012, 0.034, 0.006), (-0.050, 0.030, 0.008), (-0.070, 0.008, 0.008), (-0.050, -0.020, 0.008)]),
        0.060,
        0.067,
        mat,
        r=0.0015,
        t=AF + A([0, 0.02, -0.022]),
    )
    res[k] += tube(
        [
            c + A([0.012, 0.010, -0.030]),
            c + A([0.022, 0.06, -0.055]),
            f(0.104, 0.16) + A([0, 0, -0.03]),
            f(0.106, 0.30) + A([0, 0, -0.02]),
            f(0.092, 0.42),
            f(0.070, 0.56),
        ],
        0.0042,
        "rubber",
        n=7,
    )
    res[k] += tube(
        [AF + A([-0.055, 0, 0]), f(-0.098, 0.05) + A([0, 0, -0.03]), f(-0.106, 0.20) + A([0, 0, -0.028]), f(-0.095, 0.40), f(-0.06, 0.56)],
        0.0036,
        "rubber",
        n=7,
    )
    for s in (0.10, 0.22):
        res[k] += tube([f(0.095, s) + A([0, 0, -0.026]), f(0.115, s) + A([0, 0, -0.026])], 0.0065, "metal_dark", smooth=False, n=8)
    # stem and lower clamp, visible through the arch
    res[k] += xf(lathe([(0.022, 0.30), (0.022, 0.74)], mat, axis="z", n=16), aim(UP), AF - A([0, 0, 0.05]))
    res[k] += xf(box((0.205, 0.050, 0.040), mat, r=0.012), aim(UP), f(0, 0.425) - A([0, 0, 0.018]))


def controls(res, box_y=1.06):
    """Grips, levers, mirrors, switches. The hands of the rider are authored for these places."""
    k = "st_black"
    for s in (1, -1):
        gy, gz = 1.06, 0.200
        prof = [(0.0145, 0.238), (0.0225, 0.240, 0.002), (0.0225, 0.2445, 0.002), (0.0170, 0.247, 0.003)]
        x = 0.2500
        n = 10 if LEVEL[0] == 0 else 0
        for i in range(n):  # rings of the rubber
            prof += [(0.0166, x), (0.0179, x + 0.0014), (0.0179, x + 0.0054), (0.0166, x + 0.0068)]
            x += 0.0079
        prof += [(0.0172, 0.332), (0.0205, 0.334, 0.002), (0.0205, 0.338, 0.002), (0.0165, 0.340)]
        res[k] += [c if s > 0 else c.mirror() for c in lathe(prof, "rubber", c=(0, gy, gz), n=14 if LEVEL[0] == 0 else 8, a=30)]
        end = lathe(
            [(0.0160, 0.340), (0.0160, 0.346, 0.002), (0.0125, 0.372, 0.002), (0.007, 0.372), (0.007, 0.369), (0, 0.369)],
            "plastic_gloss",
            c=(0, gy, gz),
            n=18,
        )
        res[k] += [c if s > 0 else c.mirror() for c in end]
        # lever: perch, pivot, two-finger blade with a ball end
        path = curve(
            [(0.222, 1.052, 0.262), (0.250, 1.050, 0.272), (0.290, 1.046, 0.270), (0.330, 1.041, 0.262), (0.362, 1.036, 0.262)], 40
        )
        lv = tube(path, lambda t: 0.0085 - 0.0035 * t, "metal_brushed", n=10, ry=0.62) + tube(
            [path[-1] - [0.002, 0, 0], path[-1] + [0.010, -0.001, 0]], 0.0075, "metal_brushed", n=10
        )
        lv += lathe(
            [(0.011, -0.010), (0.013, -0.009, 0.002), (0.013, 0.009, 0.002), (0.011, 0.010), (0, 0.010)],
            "metal_dark",
            axis="y",
            c=(0.226, 1.052, 0.258),
            n=14,
        ) + box((0.034, 0.026, 0.034), "metal_dark", r=0.007, t=(0.232, 1.052, 0.238))
        res[k] += lv if s > 0 else [c.mirror() for c in lv]
        # mirror: rubber boot, bent stem, shell and glass
        base = A([0.196, 1.094, 0.243])
        m = tube([base, base + [0, 0.030, 0]], lambda t: 0.0125 - 0.005 * t, "rubber", n=12, smooth=False)
        m += lathe([(0.0145, -0.002), (0.0145, 0.006, 0.002), (0.011, 0.007)], "rubber", axis="y", c=base, n=14)
        ctr = A([0.308, 1.246, 0.212])
        m += tube(
            [
                base + [0, 0.02, 0],
                base + [0.001, 0.062, 0],
                base + [0.014, 0.088, -0.003],
                base + [0.066, 0.124, -0.014],
                ctr + [-0.040, -0.026, 0.010],
            ],
            (0.0056, 0.0062, 0.0085)[LEVEL[0]],
            "metal_dark",
            n=9,
        )
        m += mirror_head(ctr)
        res[k] += m if s > 0 else [c.mirror() for c in m]
    # switches: left high/low, turn, horn; right starter and blank
    for x, y, w, h, mt in (
        (0.212, 1.093, 0.020, 0.020, "plastic_gloss"),
        (0.210, 1.067, 0.030, 0.015, "plastic_gloss"),
        (0.212, 1.047, 0.026, 0.010, "plastic_gloss"),
        (-0.212, 1.084, 0.028, 0.018, "rubber"),
        (-0.212, 1.052, 0.024, 0.010, "plastic_gloss"),
    ):
        res[k] += box((w, h, 0.012), mt, r=0.0022, t=(x, y, 0.212), R=rot("x", 10))
    res[k] += box((0.007, 0.009, 0.014), "plastic_grey", r=0.002, t=(0.210, 1.067, 0.204), R=rot("x", 10))
    res[k] += tube(
        [(-0.20, 1.035, 0.235), (-0.17, 1.018, 0.255), (-0.11, 1.008, 0.27), (-0.05, 0.985, 0.285)], 0.0040, "rubber", n=7
    ) + tube([(0.20, 1.035, 0.235), (0.16, 1.014, 0.258), (0.10, 1.004, 0.27), (0.05, 0.98, 0.285)], 0.0046, "rubber", n=7)


def mirror_head(c):
    """Teardrop shell, glass set back in its frame, turned slightly to the rider."""
    R = rot("y", 172) @ rot("x", 4)  # local Z looks back
    ol = path2(
        [(0.074, 0.022), (0.068, 0.038), (0.050, 0.046), (0.010, 0.047), (-0.034, 0.044)],
        [(-0.034, 0.044), (-0.058, 0.012), (-0.068, -0.018)],
        [(-0.068, -0.018), (-0.062, -0.040), (-0.040, -0.050), (-0.010, -0.048), (0.030, -0.030), (0.062, -0.002), (0.074, 0.022)],
        r=0.012,
    )
    ol = resample(ol, n=44, closed=True)
    ol = ol * [-1, 1]
    st = []
    for t, k in ((0, 1.0), (0.004, 1.012), (-0.010, 0.99), (-0.024, 0.84), (-0.034, 0.52), (-0.038, 0.06)):
        st.append(t)
    rows = [
        np.column_stack([ol * k, np.full(len(ol), z)])
        for z, k in (
            (0.003, 0.955),
            (0.005, 0.985),
            (0.003, 1.0),
            (-0.008, 1.0),
            (-0.020, 0.90),
            (-0.030, 0.68),
            (-0.035, 0.42),
            (-0.037, 0.20),
            (-0.0375, 0.01),
        )
    ]
    X = np.stack(rows, 1)
    X = np.concatenate([X, X[:1]])
    du = np.gradient(X, axis=0)
    du[0] = du[-1] = (X[1] - X[-2]) / 2
    dv = np.gradient(X, axis=1)
    N = np.cross(du, dv)
    ref = X * [1, 1, 0] + [0, 0, 0]
    ref[..., 2] = X[..., 2] - np.linspace(0.03, -0.03, X.shape[1]) * -1
    N = np.where((N * (X - [0, 0, -0.012])).sum(-1, keepdims=True) < 0, -N, N)
    N[:, -1] = (0, 0, -1)
    out = [quads(X, N, "plastic_black")]
    g = np.column_stack([ol * 0.955, np.full(len(ol), 0.0015)])
    g = np.vstack([[0, 0, 0.0015], g])
    m = len(ol)
    P = g.copy()
    nn = unit(np.column_stack([P[:, :2] * 0.8, np.ones(m + 1)]))  # slightly convex glass
    out.append(Chunk(P, nn, [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)], P[:, :2], "mirror"))
    return xf(out, R, c)


# ------------------------------------------------------------------ engine and swing arm
CASE = [
    (-0.180, 0.262),
    (-0.182, 0.322),
    (-0.235, 0.366),
    (-0.330, 0.388),
    (-0.440, 0.384),
    (-0.545, 0.352),
    (-0.622, 0.312),
    (-0.642, 0.262),
    (-0.612, 0.212),
    (-0.555, 0.192),
    (-0.450, 0.204),
    (-0.300, 0.230),
]


def engine(res, case_mat="metal_dark", cover_mat="metal_dark", kick=False):
    k = "swing"
    cs = resample(curve(CASE + CASE[:1], 160)[:-1], n=90, closed=True)
    # transmission: a body, a stepped lid, screws round the edge
    res[k] += extrude(cs, 0.060, 0.118, case_mat, r=0.003)
    c = cs.mean(0)
    lid = c + (cs - c) * [0.955, 0.90]
    res[k] += extrude(lid, 0.118, 0.146, case_mat, r=0.012)
    for i in range(0, 90, 9):
        p = c + (cs[i] - c) * [0.978, 0.945]
        res[k] += lathe([(0.0075, 0.116), (0.0075, 0.126, 0.002), (0, 0.126)], case_mat, c=(0, p[1], p[0]), n=10) + bolt(
            (0.126, p[1], p[0]), (1, 0, 0), "metal_brushed", r=0.0040, washer=False
        )
    q = A([-0.582, 0.266])
    res[k] += lathe(
        [
            (0.062, 0.140),
            (0.062, 0.152, 0.004),
            (0.054, 0.156, 0.004),
            (0.054, 0.168, 0.005),
            (0.036, 0.172, 0.003),
            (0.034, 0.169, 0.002),
            (0, 0.169),
        ],
        cover_mat,
        c=(0, q[1], q[0]),
        n=40,
    )
    # cooling snorkel
    res[k] += lathe(
        [
            (0, -0.325),
            (0.018, -0.325, 0.006),
            (0.027, -0.316, 0.010),
            (0.027, -0.190, 0.002),
            (0.031, -0.188, 0.002),
            (0.031, -0.176, 0.002),
            (0.024, -0.172),
        ],
        "plastic_black",
        axis="z",
        c=(0.150, 0.306, 0),
        n=22,
    )
    res[k] += tube([(0.150, 0.306, -0.18), (0.146, 0.318, -0.150), (0.128, 0.345, -0.118)], 0.024, "rubber", n=14)
    # reduction gear housing in bare aluminium, ribs and mixed screws
    gh = path2(
        [
            (-0.520, 0.372),
            (-0.600, 0.392),
            (-0.690, 0.372),
            (-0.742, 0.318),
            (-0.735, 0.258),
            (-0.680, 0.222),
            (-0.590, 0.222),
            (-0.530, 0.250),
            (-0.520, 0.372),
        ][:-1]
        + [(-0.520, 0.372)],
        r=0,
    )
    res[k] += extrude(gh, 0.058, 0.100, "metal_cast", r=0.007) + extrude(
        gh.mean(0) + (gh - gh.mean(0)) * 1.05, 0.052, 0.064, "metal_cast", r=0.002, r0=0.002
    )
    res[k] += lathe(
        [(0.036, 0.10), (0.034, 0.112, 0.004), (0.020, 0.114, 0.002), (0.019, 0.106), (0, 0.106)], "metal_cast", c=(0, 0.300, -0.667), n=24
    )
    for i, (z, y) in enumerate(
        ((-0.560, 0.378), (-0.625, 0.384), (-0.688, 0.362), (-0.728, 0.312), (-0.722, 0.262), (-0.678, 0.234), (-0.612, 0.230))
    ):
        res[k] += lathe([(0.0115, 0.05), (0.0105, 0.104, 0.003), (0, 0.104)], "metal_cast", c=(0, y, z), n=12) + bolt(
            (0.104, y, z), (1, 0, 0), "metal_brushed", r=0.0062
        )
    for z0, y0, z1, y1 in ((-0.667, 0.336, -0.655, 0.388), (-0.700, 0.315, -0.738, 0.330), (-0.640, 0.335, -0.600, 0.385)):
        d = A([z1 - z0, y1 - y0])
        L = np.linalg.norm(d)
        res[k] += box(
            (0.012, L, 0.006),
            "metal_cast",
            r=0.002,
            R=rot("x", math.degrees(math.atan2(d[0], d[1]))),
            t=(0.102, (y0 + y1) / 2, (z0 + z1) / 2),
        )
    # crankcase, sump, cylinder lying forward, right hand arm to the axle
    res[k] += extrude(
        poly_r(
            [
                (-0.200, 0.225, 0.02),
                (-0.200, 0.335, 0.02),
                (-0.290, 0.372, 0.02),
                (-0.470, 0.365, 0.03),
                (-0.500, 0.290, 0.03),
                (-0.470, 0.205, 0.02),
                (-0.300, 0.190, 0.02),
            ]
        ),
        -0.088,
        0.062,
        "metal_cast",
        r=0.008,
        r0=0.008,
    )
    res[k] += extrude(
        poly_r([(-0.120, 0.225, 0.012), (-0.120, 0.325, 0.012), (-0.215, 0.335, 0.012), (-0.215, 0.215, 0.012)]),
        -0.070,
        0.058,
        "metal_dark",
        r=0.006,
        r0=0.006,
    )
    res[k] += extrude(
        path2(
            [(-0.42, 0.335), (-0.50, 0.350), (-0.60, 0.345), (-0.685, 0.335)],
            ([(-0.685, 0.335), (-0.705, 0.300), (-0.690, 0.270)], 0.01),
            ([(-0.690, 0.270), (-0.60, 0.255), (-0.50, 0.240), (-0.42, 0.235)], 0.01),
            r=0.012,
        ),
        -0.092,
        -0.072,
        "metal_cast",
        r=0.004,
        r0=0.004,
    )
    res[k] += lathe(
        [(0.022, -0.090), (0.022, -0.104, 0.003), (0.013, -0.105), (0.013, -0.116, 0.002), (0, -0.116)][::-1],
        "metal_brushed",
        c=(0, 0.300, -0.667),
        n=18,
    )
    # flywheel cover with its spiral grille
    f = A([-0.372, 0.292])
    fan = lathe(
        [(0.084, 0.086), (0.084, 0.118, 0.008), (0.070, 0.132, 0.006), (0.064, 0.132), (0.064, 0.122), (0, 0.122)],
        "plastic_black",
        c=(0, f[1], f[0]),
        n=36,
    )
    if LEVEL[0] == 0:
        for i in range(12):
            a = math.radians(i * 30)
            g = [A([0.131, f[1] + r * math.cos(a + r * 9), f[0] + r * math.sin(a + r * 9)]) for r in (0.016, 0.032, 0.048, 0.066)]
            fan += tube(g, 0.0030, "plastic_black", n=5, caps=False, ds=0.02)
        for r in (0.016, 0.042):
            fan += lathe(
                [(r - 0.003, 0.128), (r - 0.003, 0.1335), (r + 0.003, 0.1335), (r + 0.003, 0.128)], "plastic_black", c=(0, f[1], f[0]), n=24
            )
    res[k] += [c_.mirror() for c_ in fan]
    if kick:
        res[k] += (
            lathe([(0.016, 0.146), (0.016, 0.166, 0.003), (0, 0.166)], "metal_dark", c=(0, 0.300, -0.375), n=16)
            + tube(
                [(0.160, 0.300, -0.375), (0.170, 0.306, -0.42), (0.168, 0.328, -0.475), (0.166, 0.346, -0.505)], 0.0075, "metal_dark", n=9
            )
            + tube([(0.166, 0.346, -0.505), (0.215, 0.350, -0.507)], 0.0095, "rubber", n=10, smooth=False)
        )


def rear_brake(res, mat="metal_dark"):
    k = "swing"
    R = rot("x", -28)
    c = AR + R @ A([0.050, 0.084, 0])
    res[k] += xf(wheels.caliper(mat, w=0.066, h=0.042, d=0.044), R, c)
    res[k] += tube(
        [c + [0.016, 0.022, 0.01], c + [0.030, 0.045, 0.05], (0.088, 0.398, -0.60), (0.080, 0.392, -0.52), (0.086, 0.36, -0.40)],
        0.0044,
        "metal_brushed",
        n=7,
    )


def airbox(res, cover_mat="plastic_black"):
    k = "swing"
    ol = path2(
        [
            (-0.275, 0.430),
            (-0.290, 0.474),
            (-0.345, 0.520),
            (-0.430, 0.552),
            (-0.500, 0.558),
            (-0.548, 0.535),
            (-0.585, 0.480),
            (-0.597, 0.425),
            (-0.580, 0.392),
            (-0.540, 0.384),
            (-0.430, 0.394),
            (-0.330, 0.408),
            (-0.275, 0.430),
        ],
        r=0,
    )
    res[k] += extrude(ol, 0.080, 0.118, "plastic_black", r=0.002) + extrude(
        ol.mean(0) + (ol - ol.mean(0)) * 1.025, 0.112, 0.121, "plastic_black", r=0.002, r0=0.002
    )
    # lid: domed, with three pressed ribs
    c = A([-0.445, 0.468])
    st = []
    m = resample(ol, n=40, closed=True)
    for x, s in ((0.120, 0.985), (0.146, 0.975), (0.158, 0.935), (0.165, 0.85), (0.1685, 0.60), (0.1695, 0.30), (0.170, 0.02)):
        st.append([(x, c[1] + (p[1] - c[1]) * s, c[0] + (p[0] - c[0]) * s) for p in m])
    S = loft(st, out=lambda p: p - A([0.09, c[1], c[0]]), closed=True)

    def h(P, u, v):
        d = 0
        for i, (a0, a1) in enumerate(
            (((-0.445, 0.500), (-0.560, 0.470)), ((-0.430, 0.468), (-0.572, 0.444)), ((-0.415, 0.436), (-0.578, 0.418)))
        ):
            q = np.stack([P[..., 2].ravel(), P[..., 1].ravel()], 1)
            r = dist_loop(q, A([a0, a1]), closed=False).reshape(P.shape[:-1])
            d = d - 0.0045 * np.exp(-((r / 0.0052) ** 4))
        return d * (P[..., 0] > 0.13)

    if LEVEL[0] == 0:
        S = S.displaced(h)
    res[k] += [grid(S, cover_mat, a=10, hmax=0.012 if LEVEL[0] == 0 else 0.06, nmax=46)]
    for z, y in ((-0.300, 0.488), (-0.425, 0.562), (-0.520, 0.562), (-0.604, 0.440), (-0.560, 0.380), (-0.420, 0.384)):
        res[k] += lathe([(0.0085, 0.108), (0.0085, 0.124, 0.002), (0, 0.124)], "plastic_black", c=(0, y, z), n=12) + bolt(
            (0.124, y, z), (1, 0, 0), "metal_brushed", r=0.0040, washer=False
        )
    res[k] += tube([(0.10, 0.45, -0.29), (0.07, 0.455, -0.24), (0.02, 0.43, -0.21), (0, 0.39, -0.22)], 0.026, "rubber", n=14)


def exhaust(res, shield_mat="plastic_black", bright=None):
    k = "swing"
    a, b = A([-0.150, 0.262, -0.330]), A([-0.186, 0.478, -0.812])
    d = unit(b - a)
    R = aim(d)
    L = np.linalg.norm(b - a)
    st = []
    for t, rx, ry in (
        (-0.02, 0.018, 0.018),
        (0.03, 0.022, 0.025),
        (0.12, 0.031, 0.037),
        (0.28, 0.041, 0.050),
        (0.50, 0.049, 0.060),
        (0.75, 0.054, 0.066),
        (0.93, 0.055, 0.067),
        (0.985, 0.051, 0.063),
    ):
        c = a + d * L * t
        th = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        st.append([tuple(c + R @ A([rx * math.cos(q), ry * math.sin(q), 0])) for q in th])
    S = loft(st, out=lambda p: p - A([-0.17, p[1] - 0.0, p[2]]) + A([0, 0, 0]), closed=True)
    ctr = S(np.linspace(0, 1, 20, endpoint=False), np.full(20, 0.5)).mean(0)
    p, n, *_ = S.frame(A([0.3]), A([0.5]))
    S.sign *= 1 if (p[0] - ctr) @ n[0] > 0 else -1
    res[k] += [grid(S, "metal_heat", a=11, hmax=0.08)]
    # end cap: rolled rim, sunk disc, outlet pointing down and out
    e = a + d * L * 0.985
    cap = lathe(
        [(0.0510, -0.004), (0.0510, 0.003, 0.002), (0.046, 0.004, 0.002), (0.044, -0.004, 0.003), (0.016, -0.008), (0, -0.008)],
        "metal_heat",
        axis="z",
        n=30,
    )
    res[k] += xf(cap, R @ np.diag([1, 1.235, 1]), e)
    o = e + R @ A([0.006, -0.012, -0.01])
    res[k] += tube([o, o + d * 0.030, o + d * 0.046 + A([-0.004, -0.006, 0])], 0.0125, "metal_heat", n=14, caps=False) + tube(
        [o + d * 0.046 + A([-0.004, -0.006, 0]), o + d * 0.012], 0.0105, "black_hole", n=12, smooth=False
    )
    # heat shield, only on the side that can touch a leg
    # it is pressed sheet: a flat outer face with a ridge above it
    ax = lambda P: ((P - a) @ d) / L
    off = S.displaced(
        lambda P, u, v: 0.008 + 0.006 * np.exp(-((((P - a) @ R[:, 1] - 0.030) / 0.012) ** 2)) * np.clip((ax(P) - 0.1) / 0.2, 0, 1)
    )
    sec = np.linspace(0, 1, 200, endpoint=False)
    pos, nn, *_ = S.frame(sec, np.full(200, 0.5))
    w = nn @ unit(A([-1, 0.62, 0]))
    u0 = sec[int(np.argmax(w))]
    shift = Surf(lambda u, v: off.f((u - 0.5 + u0) % 1.0, v), out=A([-1, 0.5, 0]), wrap=False)
    lp = path2(
        ([(0.24, 0.12), (0.34, 0.10), (0.50, 0.09), (0.66, 0.11), (0.74, 0.17)], 0.02),
        ([(0.74, 0.17), (0.775, 0.45), (0.765, 0.74), (0.70, 0.90)], 0.03),
        ([(0.70, 0.90), (0.52, 0.985), (0.36, 0.965)], 0.03),
        ([(0.36, 0.965), (0.25, 0.80), (0.225, 0.45), (0.24, 0.12)], 0.03),
        r=0.02,
    )
    holes = []
    if bright:
        holes = [
            path2(
                ([(0.56, 0.24), (0.61, 0.22), (0.65, 0.26)], 0.01),
                ([(0.65, 0.26), (0.68, 0.55), (0.66, 0.80)], 0.01),
                ([(0.66, 0.80), (0.60, 0.86), (0.55, 0.80)], 0.01),
                ([(0.55, 0.80), (0.535, 0.5), (0.56, 0.24)], 0.01),
                r=0.01,
            )
        ]
    res[k] += panel(shift, lp, shield_mat, holes=holes, gap=0, r=0.002, depth=0.008, a=6, hmax=0.05)
    if bright:
        up = Surf(lambda u, v: S.displaced(lambda P, a_, b_: np.full(P.shape[:-1], 0.011)).f((u - 0.5 + u0) % 1.0, v), out=A([-1, 0.5, 0]))
        res[k] += panel(up, holes[0], bright, gap=0.001, r=0.002, depth=0.006, a=6)
    for u, v in ((0.50, 0.24), (0.42, 0.52), (0.50, 0.80)):
        P, N, *_ = shift.frame(A([u]), A([v]))
        res[k] += bolt(P[0], N[0], "metal_brushed", r=0.0055, kind="allen")
    res[k] += tube(
        [(-0.03, 0.215, -0.150), (-0.055, 0.178, -0.170), (-0.100, 0.172, -0.225), (-0.140, 0.205, -0.290), tuple(a + d * 0.01)],
        0.0150,
        "metal_heat",
        n=12,
    )
    m = a + d * L * 0.40
    res[k] += extrude(
        poly_r(
            [
                (m[2] + 0.05, m[1] + 0.000, 0.008),
                (m[2] + 0.03, m[1] + 0.075, 0.010),
                (m[2] - 0.055, m[1] + 0.030, 0.010),
                (m[2] - 0.04, m[1] - 0.02, 0.008),
            ]
        ),
        -0.120,
        -0.110,
        "metal_cast",
        r=0.002,
    )


def shocks(res):
    for s, g in ((1, "shock_l"), (-1, "shock_r")):
        top, bot = A([s * 0.116, 0.640, -0.530]), A([s * 0.116, 0.384, -0.648])
        d = unit(bot - top)
        L = np.linalg.norm(bot - top)
        R = aim(d)
        q = []
        q += lathe(
            [(0.0065, 0), (0.0065, L - 0.10)], "metal_dark", axis="z", n=12
        )  # polished it was a row of white dots between the coils, like diodes
        q += lathe(
            [(0.012, L - 0.135), (0.0205, L - 0.130, 0.003), (0.0205, L - 0.040, 0.004), (0.0125, L - 0.025, 0.004), (0.0125, L)],
            "metal_dark",
            axis="z",
            n=18,
        )
        q += lathe([(0.028, 0.022), (0.030, 0.024, 0.002), (0.030, 0.030, 0.002), (0.018, 0.034)], "metal_dark", axis="z", n=20) + lathe(
            [(0.012, 0), (0.018, 0.010, 0.003), (0.018, 0.024)], "metal_dark", axis="z", n=14
        )
        q += lathe(
            [(0.021, L - 0.098), (0.030, L - 0.094, 0.002), (0.030, L - 0.086, 0.002), (0.021, L - 0.082)], "metal_dark", axis="z", n=20
        )
        n = 9.5
        z0, z1 = 0.034, L - 0.098
        t = np.linspace(0, n * 2 * math.pi, {0: 110, 1: 50, 2: 20}[LEVEL[0]])
        if LEVEL[0] < 2:
            z = z0 + (z1 - z0) * (t / t[-1])
            P = np.stack([0.0255 * np.cos(t), 0.0255 * np.sin(t), z], 1)
            T, X, Y = frames(P, up=(0, 0, 1))
            m = 5 if LEVEL[0] == 0 else 4
            th = np.linspace(0, 2 * math.pi, m + 1)
            N = np.cos(th)[None, :, None] * X[:, None] + np.sin(th)[None, :, None] * Y[:, None]
            q += [quads(P[:, None] + N * 0.0044, N, "metal_dark")]
        else:
            q += lathe([(0.028, z0), (0.028, z1)], "metal_dark", axis="z", n=7)
        for z in (0, L):
            q += xf(
                lathe([(0.015, -0.013), (0.015, 0.013)], "metal_dark", axis="x", n=14)
                + lathe([(0.0075, -0.018), (0.0075, 0.018), (0, 0.018)], "metal_brushed", axis="x", n=8),
                None,
                (0, 0, z),
            )
        res[g] += xf(q, R, top)
        res[g] += bolt(bot + [s * 0.018, 0, 0], (s, 0, 0), "metal_brushed", r=0.0075)


def hugger(res):
    st = []
    for z, y, w, yl in (
        (-0.500, 0.520, 0.058, 0.470),
        (-0.550, 0.556, 0.064, 0.500),
        (-0.620, 0.578, 0.067, 0.528),
        (-0.700, 0.580, 0.067, 0.538),
        (-0.780, 0.560, 0.064, 0.528),
        (-0.845, 0.528, 0.050, 0.510),
        (-0.872, 0.512, 0.020, 0.505),
    ):
        st.append([(0, y, z), (w * 0.6, y - 0.003, z), (w, y - 0.020, z, 0.012), (w + 0.002, yl, z)])
    S = loft(st, out=(0, 1, 0), sym=(True, False))
    res["swing"] += both(
        [
            grid(S, "plastic_black", a=9, hmax=0.06),
            grid(S.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.003)), "plastic_black", a=14, hmax=0.1, flip=True),
        ]
    )
    res["swing"] += extrude(
        poly_r([(-0.50, 0.50, 0.01), (-0.50, 0.54, 0.01), (-0.60, 0.56, 0.01), (-0.62, 0.53, 0.01)]), 0.060, 0.072, "plastic_black", r=0.003
    )


def stands(res):
    """Both stands folded. The side one goes down with rotation.x = -1.99 and the scooter leaning 7 degrees
    on it (root rotation.z = -.122); the centre one with rotation.x = -1.92 and the rear wheel off the ground."""
    p = A([0.115, 0.205, -0.02])
    g = "stand_side"
    res[g] += tube([p, p + [0.012, -0.004, -0.05], p + [0.016, -0.006, -0.158]], 0.0095, "metal_dark", n=10) + tube(
        [p + [0.016, -0.006, -0.153], p + [0.034, -0.002, -0.172], p + [0.040, 0.002, -0.178]], 0.008, "metal_dark", n=8
    )
    res[g] += (
        box((0.034, 0.006, 0.040), "metal_dark", r=0.0028, t=p + [0.036, 0, -0.180], R=rot("z", 25))
        + lathe([(0.017, -0.010), (0.017, 0.012, 0.003), (0, 0.012)], "metal_dark", c=p, n=14)
        + bolt(p + [0.012, 0, 0], (1, 0, 0), "metal_brushed", r=0.007)
    )
    if LEVEL[0] == 0:
        t = np.linspace(0, 16 * 2 * math.pi, 110)
        a, b = p + A([0.006, 0.014, 0.012]), p + A([0.014, 0.004, -0.095])
        d = b - a
        P = a + d * (t / t[-1])[:, None] + (np.cos(t)[:, None] * unit(np.cross(d, (1, 0, 0))) + np.sin(t)[:, None] * A([1, 0, 0])) * 0.0050
        T, X, Y = frames(P)
        th = np.linspace(0, 2 * math.pi, 5)
        N = np.cos(th)[None, :, None] * X[:, None] + np.sin(th)[None, :, None] * Y[:, None]
        res[g] += [quads(P[:, None] + N * 0.0011, N, "metal_brushed")]
    c = A([0, 0.185, -0.245])
    g = "stand_center"
    for s in (-1, 1):
        res[g] += tube(
            [c + [s * 0.060, 0, 0], c + [s * 0.068, -0.004, -0.10], c + [s * 0.098, -0.010, -0.205], c + [s * 0.112, -0.006, -0.222]],
            0.0110,
            "metal_dark",
            n=10,
        )
        res[g] += box((0.030, 0.012, 0.046), "metal_dark", r=0.004, t=c + [s * 0.112, -0.006, -0.228])
    res[g] += tube([c + [-0.066, 0, 0], c + [0.066, 0, 0]], 0.0125, "metal_dark", smooth=False, n=12) + tube(
        [c + [-0.070, -0.005, -0.115], c + [0.070, -0.005, -0.115]], 0.0085, "metal_dark", smooth=False, n=8
    )
    res[g] += tube([c + [0.070, -0.004, -0.10], c + [0.120, 0.006, -0.115], c + [0.165, 0.022, -0.105]], 0.0075, "metal_dark", n=8) + box(
        (0.034, 0.005, 0.026), "rubber", r=0.002, t=c + [0.168, 0.026, -0.105], R=rot("z", 14)
    )
    res["swing"] += extrude(
        poly_r([(-0.215, 0.215, 0.008), (-0.215, 0.170, 0.008), (-0.275, 0.160, 0.010), (-0.300, 0.215, 0.008)]),
        -0.082,
        -0.070,
        "metal_cast",
        r=0.002,
    ) + extrude(
        poly_r([(-0.215, 0.215, 0.008), (-0.215, 0.170, 0.008), (-0.275, 0.160, 0.010), (-0.300, 0.215, 0.008)]),
        0.058,
        0.070,
        "metal_cast",
        r=0.002,
    )


def frame(res):
    """What shows through the holes: tubes, hoses, looms. It makes the gap above the engine busy, as it is on a real one."""
    k = "black"
    res[k] += both(
        tube(
            [(0.085, 0.40, -0.05), (0.090, 0.47, -0.14), (0.096, 0.555, -0.30), (0.098, 0.640, -0.50), (0.080, 0.700, -0.70)],
            0.0125,
            "metal_dark",
            n=10,
        )
    )
    for z, x in ((-0.33, 0.096), (-0.52, 0.098)):
        res[k] += tube([(-x, 0.565 + (-0.33 - z) * 0.45, z), (x, 0.565 + (-0.33 - z) * 0.45, z)], 0.011, "metal_dark", smooth=False, n=10)
    res[k] += both(box((0.026, 0.040, 0.030), "metal_dark", r=0.006, t=(0.106, 0.642, -0.530)))
    # helmet box and tank: a dark volume under the seat
    st = [
        [
            (0, 0.60 + (-0.1 - z) * 0.30, z),
            (0.070, 0.60 + (-0.1 - z) * 0.30, z),
            (0.108, 0.63 + (-0.1 - z) * 0.30, z),
            (0.112, 0.70 + (-0.1 - z) * 0.24, z),
        ]
        for z in (-0.02, -0.16, -0.32, -0.48, -0.62, -0.72)
    ]
    B_ = loft(st, out=(0, -1, 0), sym=(True, False))
    res[k] += both([grid(B_, "plastic_black", a=14, hmax=0.1)])
    for path, r, m in (
        ([(0.05, 0.44, -0.18), (0.075, 0.50, -0.22), (0.082, 0.55, -0.30), (0.070, 0.60, -0.36)], 0.0065, "rubber"),
        ([(-0.06, 0.37, -0.24), (-0.085, 0.44, -0.22), (-0.092, 0.52, -0.27), (-0.080, 0.58, -0.34)], 0.0055, "rubber"),
        ([(-0.075, 0.33, -0.23), (-0.108, 0.40, -0.21), (-0.100, 0.50, -0.24)], 0.0040, "rubber"),
        ([(0.088, 0.39, -0.20), (0.100, 0.43, -0.18), (0.095, 0.52, -0.25), (0.085, 0.57, -0.33)], 0.0032, "wire"),
        ([(-0.03, 0.375, -0.33), (-0.05, 0.43, -0.34), (-0.045, 0.50, -0.40), (-0.03, 0.58, -0.42)], 0.0060, "rubber"),
        ([(0.02, 0.38, -0.36), (0.03, 0.44, -0.42), (0.02, 0.52, -0.44), (0, 0.60, -0.45)], 0.0045, "rubber"),
    ):
        res["swing" if m == "x" else k] += tube(path, r, m, n=7)
    res[k] += box((0.060, 0.055, 0.070), "metal_dark", r=0.010, t=(-0.02, 0.420, -0.300)) + lathe(
        [(0.024, 0), (0.024, 0.050, 0.004), (0, 0.050)], "metal_dark", axis="y", c=(-0.02, 0.44, -0.30), n=18
    )


def build(res, rim_mat="rim", rim_style="y", case="metal_dark", kick=False, bright=None, fork_mat="metal_dark"):
    rolling(res, rim_mat, rim_style)
    fork(res, fork_mat)
    controls(res)
    engine(res, case, case, kick)
    rear_brake(res)
    airbox(res)
    exhaust(res, bright=bright)
    shocks(res)
    hugger(res)
    stands(res)
    frame(res)
