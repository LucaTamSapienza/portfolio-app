"""Bodywork of the grey 125: every outline below was read, in metres, off a metric grid laid over side and front photographs."""

import math
import numpy as np
from kernel import *
import mechanics

A = np.array


def both(chunks):
    return mirrored(chunks)


# ------------------------------------------------------------------ front
def front_surface():
    """Cowl and cheeks as horizontal slices, centre line first. The wheel arch is cut out later."""
    st = []
    #        y     zc     x1    z1     x2    z2     x3    z3    xe    ze
    for y, zc, x1, z1, x2, z2, x3, z3, xe, ze in (
        (0.965, 0.345, 0.050, 0.345, 0.090, 0.340, 0.112, 0.336, 0.120, 0.322),
        (0.930, 0.432, 0.056, 0.428, 0.100, 0.412, 0.126, 0.385, 0.134, 0.345),
        (0.880, 0.502, 0.062, 0.494, 0.112, 0.468, 0.143, 0.420, 0.152, 0.372),
        (0.820, 0.560, 0.066, 0.550, 0.122, 0.514, 0.158, 0.455, 0.168, 0.408),
        (0.760, 0.598, 0.068, 0.586, 0.127, 0.540, 0.168, 0.474, 0.180, 0.438),
        (0.720, 0.610, 0.068, 0.598, 0.128, 0.546, 0.172, 0.478, 0.184, 0.446),
        (0.670, 0.604, 0.066, 0.592, 0.126, 0.536, 0.172, 0.466, 0.183, 0.426),
        (0.600, 0.575, 0.064, 0.562, 0.122, 0.506, 0.168, 0.438, 0.178, 0.388),
        (0.520, 0.535, 0.062, 0.524, 0.118, 0.474, 0.163, 0.412, 0.173, 0.356),
        (0.420, 0.490, 0.060, 0.480, 0.114, 0.440, 0.157, 0.392, 0.168, 0.340),
        (0.320, 0.455, 0.058, 0.446, 0.110, 0.412, 0.151, 0.372, 0.162, 0.330),
        (0.240, 0.425, 0.054, 0.418, 0.102, 0.390, 0.138, 0.356, 0.150, 0.318),
        (0.196, 0.380, 0.046, 0.374, 0.086, 0.352, 0.116, 0.326, 0.126, 0.296),
    ):
        st.append([(0, y, zc), (x1, y, z1), (x2, y, z2, 0.018), (x3, y, z3), (xe, y, ze)])
    return loft(st, out=(0.3, 0, 1), sym=(True, False))


ARCH = [
    (0, 0.688),
    (0.040, 0.690),
    (0.082, 0.688),
    (0.112, 0.668),
    (0.126, 0.62),
    (0.128, 0.54),
    (0.124, 0.44),
    (0.118, 0.34),
    (0.108, 0.25),
    (0.096, 0.19),
]


def front(res):
    S = front_surface()
    e = lambda x, y: S.inv(A([(x, y)]), "xy", hint=(0, 1, 0, 1))[0]
    # parameters of the arch and of the split between paint and black
    arch = S.inv(curve(ARCH, 60), "xy", hint=(0, 0.97, 0, 1))
    k = np.argmin(np.abs(S(arch[:, 0], arch[:, 1])[:, 1] - 0.592))
    split = S.inv(curve([tuple(S(*arch[k])[[2, 1]]), (0.44, 0.574), (0.372, 0.552)], 24), "zy", hint=(0.3, 1, 0.4, 0.85))
    split[-1, 0] = 1.0
    v_split = split[-1, 1]
    vt = 0.028
    # black shield at the top, with its bright blade under it
    shield = S.inv(curve([(0.098, 0.938), (0.070, 0.905), (0.030, 0.868), (0, 0.858)], 30), "xy", hint=(0, 0.9, 0, 0.7))
    shield[-1, 0] = 0
    blade = S.inv(curve([(0.104, 0.930), (0.076, 0.893), (0.036, 0.846), (0, 0.834)], 30), "xy", hint=(0, 0.9, 0, 0.7))
    blade[-1, 0] = 0
    lens = S.inv(
        path2(
            [(0.098, 0.884), (0.118, 0.860), (0.139, 0.815), (0.143, 0.775)],
            [(0.143, 0.775), (0.128, 0.752), (0.107, 0.748)],
            [(0.107, 0.748), (0.099, 0.80), (0.0935, 0.85), (0.098, 0.884)],
            r=0.006,
        ),
        "xy",
        hint=(0.2, 0.95, 0.1, 0.75),
    )
    # painted cowl: right half, seam on the centre line
    top = [(u, vt) for u in np.linspace(shield[0, 0] * 1.0, 1, 12)]
    corner = shield[0]
    outer = np.vstack(
        [
            blade[::-1],
            [corner * [1, 0] + [0, vt]],
            top[1:],
            [(1, v) for v in np.linspace(vt, v_split, 30)[1:]],
            split[::-1][1:],
            arch[:k][::-1],
        ]
    )
    outer = round_corners(outer * [S.Lu, S.Lv], [(A([1, vt]) * [S.Lu, S.Lv], 0.012), (A(outer[len(blade)]) * [S.Lu, S.Lv], 0.004)]) / [
        S.Lu,
        S.Lv,
    ]
    res["paint"] += both(panel(S, outer, "paint", holes=[lens], center=True, depth=0.014, a=5, hmax=0.035, hole_gap=0.0016))
    sh = np.vstack([shield[::-1], [corner * [1, 0] + [0, vt]], [(0, vt)]])
    res["black"] += both(panel(S, sh, "plastic_gloss", center=True, gap=0.0015, depth=0.006))
    bl = np.vstack([blade[::-1], shield])
    Sb = S.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0022))
    res["black"] += both(panel(Sb, bl, "metal_brushed", center=True, gap=0.0012, depth=0.005, a=5))
    # black cheeks around the wheel, down to the belly
    v_end = 0.985
    low = np.vstack(
        [
            split,
            [(1, v) for v in np.linspace(v_split, v_end, 24)[1:]],
            [(u, v_end) for u in np.linspace(1, arch[-1, 0], 8)[1:]],
            arch[k:][::-1],
        ]
    )
    res["black"] += both(panel(S, low, "plastic_black", center=False, depth=0.012, a=7))
    # indicator: clear lens flush with the cowl, bowl and bulb behind it
    res["black"] += both(lamp(S, lens, "glass_clear", "reflector", 0.034, bulb=[((0.120, 0.800), "light_turn", 0.011)], ribs=True))
    # inner arch: dark splash guard behind the wheel
    st = []
    for y, z in ((0.70, 0.50), (0.64, 0.47), (0.55, 0.425), (0.44, 0.385), (0.32, 0.350), (0.22, 0.325)):
        st.append([(0, y, z - 0.02), (0.05, y, z - 0.018), (0.095, y, z), (0.114, y, z + 0.016), (0.120, y, z + 0.030)])
    G = loft(st, out=(0, 0, 1), sym=(True, False))
    res["black"] += both([grid(G, "plastic_black", a=14, hmax=0.12)])
    roof = loft(
        [[(0, 0.682, z), (0.05, 0.682, z), (0.085, 0.674, z), (0.110, 0.652, z - 0.01)] for z in (0.535, 0.50, 0.47)],
        out=(0, -1, 0),
        sym=(True, False),
    )
    res["black"] += both([grid(roof, "plastic_black", a=14, hmax=0.12)])
    return S


def lamp(S, loop, lens_mat, bowl_mat, depth, bulb=(), ribs=False, facets=None, r=0.001):
    """Lens flush with the body, a bowl sinking behind it, bulbs with their own material. bulb: ((plane x, y), material, radius)."""
    out = panel(S, loop, lens_mat, gap=0.0008, r=r, depth=0.004, a=6)
    lp = resample(np.asarray(loop), n=60, closed=True)[:-1] if len(loop) > 60 else np.asarray(loop)
    P, N, *_ = S.frame(lp[:, 0], lp[:, 1])
    c = P.mean(0)
    n = unit(N.mean(0))
    rows, m = [], 4 if LEVEL[0] == 0 else 2
    for i in range(m + 1):
        t = i / m
        q = P * (1 - 0.55 * t**1.6) + c * 0.55 * t**1.6
        d = depth * math.sin(t * math.pi / 2)
        q = q - n * d
        if i == m:
            q = q - ((q - c) @ n)[:, None] * n * 0.85 - n * depth * 0.85
        rows.append(q)
    R = np.stack(rows, 1)
    R = np.concatenate([R, R[:1]])
    ax0 = np.gradient(R, axis=0)
    ax1 = np.gradient(R, axis=1)
    NN = np.cross(ax0, ax1)
    mid = R.mean((0, 1))
    flipv = ((mid + n * depth - R) * NN).sum(-1)
    NN = np.where(flipv[..., None] < 0, -NN, NN)
    if facets:  # broken reflector: flat shaded cells
        out += faceted(R, mid + n * depth, bowl_mat)
    else:
        out.append(quads(R, NN, bowl_mat))
    B = R[:-1, -1]
    k = len(B)
    out.append(
        Chunk(
            np.vstack([B.mean(0)[None], B]),
            np.tile(n, (k + 1, 1)),
            [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)],
            np.zeros((k + 1, 2)) + 0.001 * np.arange(k + 1)[:, None],
            bowl_mat,
        )
    )
    for (a, b), mat, rad in bulb:
        uv = S.inv(A([(a, b)]), "xy")[0]
        p, nn, *_ = S.frame(uv[:1], uv[1:])
        p = p[0] - n * depth * 0.80
        out += xf(
            lathe(
                [(rad, 0), (rad, rad * 0.9, rad * 0.5), (0, rad * 1.7, rad * 0.6)][:2]
                + [(rad * 0.55, rad * 1.75, rad * 0.5), (0, rad * 1.95)],
                mat,
                axis="z",
                n=14,
            ),
            aim(n),
            p,
        )
        out += xf(lathe([(rad * 1.5, -0.002), (rad * 1.5, 0.002), (rad * 1.0, 0.003)], "metal_brushed", axis="z", n=14), aim(n), p)
    return out


def faceted(R, eye, mat):
    n, m = R.shape[:2]
    P, N, F = [], [], []
    for i in range(n - 1):
        for j in range(m - 1):
            q = [R[i, j], R[i + 1, j], R[i + 1, j + 1], R[i, j + 1]]
            nn = unit(np.cross(q[2] - q[0], q[3] - q[1]))
            c = sum(q) / 4
            nn = nn if nn @ (eye - c) > 0 else -nn
            nn = unit(nn + 0.25 * np.sin(A([i * 12.9 + j * 7.1, i * 4.7 + j * 3.3, i * 8.1 + j * 5.7])))
            b = len(P)
            P += q
            N += [nn] * 4
            F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    P = A(P)
    return [Chunk(P, N, F, P[:, :2], mat)]


# ------------------------------------------------------------------ inner shield, floor, tunnel
def shield(res, rows=None):
    """What the rider's knees face: rolls over the edge of the cowl, sinks beside the column, stands out at the centre."""
    st = []
    #         y     xe    ze     x1    z1    x2   z2    x3   z3    x4   z4    zc
    for y, xe, ze, x1, z1, x2, z2, x3, z3, x4, z4, zc in (
        (
            (0.955, 0.121, 0.330, 0.118, 0.305, 0.098, 0.287, 0.074, 0.268, 0.050, 0.246, 0.236),
            (0.920, 0.136, 0.344, 0.133, 0.316, 0.108, 0.296, 0.080, 0.276, 0.054, 0.244, 0.232),
            (0.870, 0.154, 0.374, 0.152, 0.342, 0.124, 0.318, 0.092, 0.296, 0.062, 0.262, 0.250),
            (0.800, 0.173, 0.415, 0.171, 0.378, 0.142, 0.344, 0.106, 0.322, 0.074, 0.292, 0.283),
            (0.735, 0.185, 0.441, 0.184, 0.402, 0.152, 0.356, 0.114, 0.338, 0.080, 0.296, 0.287),
            (0.660, 0.184, 0.418, 0.183, 0.384, 0.152, 0.348, 0.114, 0.336, 0.082, 0.294, 0.283),
            (0.580, 0.178, 0.374, 0.177, 0.346, 0.150, 0.328, 0.114, 0.322, 0.082, 0.284, 0.270),
            (0.500, 0.173, 0.345, 0.173, 0.322, 0.150, 0.310, 0.116, 0.306, 0.084, 0.268, 0.252),
            (0.420, 0.169, 0.334, 0.169, 0.312, 0.150, 0.298, 0.118, 0.292, 0.086, 0.250, 0.234),
            (0.350, 0.166, 0.330, 0.166, 0.306, 0.152, 0.286, 0.124, 0.272, 0.092, 0.238, 0.222),
            (0.312, 0.164, 0.326, 0.164, 0.290, 0.154, 0.250, 0.130, 0.222, 0.098, 0.200, 0.190),
        )
        if rows is None
        else rows
    ):
        st.append([(xe, y, ze), (x1, y, z1, 0.010), (x2, y, z2, 0.016), (x3, y, z3, 0.014), (x4, y, z4, 0.012), (0, y, zc)])
    S = loft(st, out=(0, 0, -1), sym=(False, True))
    # glove box door: a panel inside the panel
    door = S.inv(
        path2(
            [(0.0, 0.742), (0.060, 0.742), (0.104, 0.735)],
            [(0.104, 0.735), (0.106, 0.66), (0.096, 0.60)],
            [(0.096, 0.60), (0.05, 0.590), (0, 0.588)],
            [(0, 0.588), (0, 0.742)],
            r=0.010,
        ),
        "xy",
        hint=(0.3, 1, 0, 1),
    )
    seam = np.abs(S(door[:, 0], door[:, 1])[:, 0]) < 2e-3
    door[seam, 0] = 1.0
    outer = np.vstack([[(u, 0) for u in np.linspace(0, 1, 16)], [(1, v) for v in np.linspace(0, door[seam, 1].min(), 14)[1:]]])
    d = np.roll(door, -int(np.argmin(np.where(seam, door[:, 1], 9))), 0)
    if S(*d[3])[0] < S(*d[-3])[0]:
        d = np.roll(d[::-1], 1, 0)
    ds = np.abs(S(d[:, 0], d[:, 1])[:, 0]) < 2e-3
    path = d[~ds]
    if path[0, 1] > path[-1, 1]:
        path = path[::-1]
    full = np.vstack(
        [
            outer,
            path,
            [(1, v) for v in np.linspace(door[seam, 1].max(), 1, 14)],
            [(u, 1) for u in np.linspace(1, 0, 16)[1:]],
            [(0, v) for v in np.linspace(1, 0, 40)[1:-1]],
        ]
    )
    res["black"] += both(panel(S, full, "plastic_black", center=True, depth=0.012, a=7))
    res["black"] += both(
        panel(
            S,
            np.vstack([path, [(1, v) for v in np.linspace(door[seam, 1].max(), door[seam, 1].min(), 8)]]),
            "plastic_black",
            center=True,
            depth=0.012,
            a=7,
        )
    )
    # lock of the door, ignition with its key, bag hook
    p = S(*S.inv(A([(0.0, 0.705)]), "xy", hint=(0.8, 1, 0, 1))[0])
    res["black"] += lathe(
        [(0.0125, -0.004), (0.0125, 0.003, 0.001), (0.0095, 0.003), (0.0095, 0.001), (0, 0.001)],
        "metal_brushed",
        axis=(0, 0.12, -1),
        c=p,
        n=18,
    )
    p, n, *_ = S.frame(*S.inv(A([(-0.092, 0.868)]) * [-1, 1], "xy")[:, :].T)
    p, n = p[0] * [-1, 1, 1], n[0] * [-1, 1, 1]
    res["black"] += lathe(
        [(0.021, -0.006), (0.021, 0.005, 0.002), (0.015, 0.007, 0.001), (0.0135, 0.003), (0, 0.003)], "plastic_gloss", axis=n, c=p, n=24
    )
    k = aim(n)
    res["black"] += xf(box((0.0022, 0.009, 0.030), "metal_brushed", r=0.0006), k, p + n * 0.018) + xf(
        extrude(
            poly_r([(-0.013, 0, 0.004), (0.013, 0, 0.004), (0.011, 0.032, 0.010), (-0.011, 0.032, 0.010)]),
            -0.0045,
            0.0045,
            "plastic_black",
            r=0.0015,
            r0=0.0015,
        ),
        k @ rot("y", 90) @ rot("x", 90),
        p + n * 0.030,
    )
    hk = A([0, 0.835, 0.262])
    res["black"] += tube(
        [hk, hk + [0, -0.006, -0.020], hk + [0, -0.030, -0.030], hk + [0, -0.042, -0.020], hk + [0, -0.036, -0.010]],
        0.0052,
        "plastic_black",
        n=8,
    )
    res["black"] += box((0.030, 0.055, 0.010), "plastic_black", r=0.004, t=hk + [0, -0.004, 0.002], R=rot("x", -14))
    for x in (-0.118, 0.118):
        q, nq, *_ = S.frame(*S.inv(A([(abs(x), 0.905)]), "xy").T)
        res["black"] += bolt(q[0] * [np.sign(x), 1, 1], nq[0] * [np.sign(x), 1, 1], "metal_dark", r=0.0042, kind="allen")
    return S


def floor(res):
    """Foot board, side skirts and belly in one skin, from behind the front wheel to under the seat."""
    st = []
    for z, w, yt, yl, yb, wb in (
        (0.335, 0.160, 0.352, 0.345, 0.200, 0.120),
        (0.300, 0.164, 0.318, 0.320, 0.194, 0.124),
        (0.250, 0.166, 0.303, 0.309, 0.190, 0.128),
        (0.150, 0.168, 0.300, 0.307, 0.184, 0.132),
        (0.050, 0.169, 0.300, 0.307, 0.178, 0.132),
        (-0.010, 0.168, 0.304, 0.311, 0.180, 0.130),
        (-0.045, 0.165, 0.322, 0.330, 0.186, 0.124),
        (-0.070, 0.160, 0.350, 0.358, 0.192, 0.118),
    ):
        st.append(
            [
                (0, yt, z),
                (0.07, yt, z),
                (w - 0.034, yt + 0.001, z, 0.006),
                (w - 0.016, yl, z, 0.006),
                (w - 0.002, yl - 0.012, z, 0.006),
                (w, (yl + yb) / 2 + 0.02, z),
                (w - 0.006, yb + 0.035, z, 0.02),
                (wb, yb, z, 0.02),
                (0.05, yb - 0.003, z),
                (0, yb - 0.003, z),
            ]
        )
    S = loft(st, out=(0, 1, 0), sym=(True, True))
    res["black"] += both([grid(S, "plastic_black", a=8, hmax=0.06)])
    # rubber ribs of the mat
    if LEVEL[0] == 0:
        for sg in (-1, 1):
            for i in range(7):
                z = 0.240 - i * 0.034
                res["black"] += extrude(
                    poly_r([(-0.040, -0.0035, 0.003), (0.040, -0.0035, 0.003), (0.040, 0.0035, 0.003), (-0.040, 0.0035, 0.003)]),
                    0.2995,
                    0.3024,
                    "rubber",
                    r=0.001,
                    axis="y",
                    R=rot("y", 14 * sg),
                    t=(sg * 0.078, 0, z),
                )
    # keel: frame tubes and stand bracket showing under the belly
    res["black"] += both(
        tube(
            [(0.09, 0.185, 0.30), (0.10, 0.172, 0.15), (0.10, 0.176, -0.02), (0.10, 0.21, -0.14), (0.105, 0.26, -0.21)], 0.013, "metal_dark"
        )
    )


def under_seat(res):
    """Black tunnel wall under the nose of the seat."""
    st = []
    for y, zf, zm, x1, x2, ze in (
        (0.660, 0.012, 0.008, 0.070, 0.116, -0.150),
        (0.600, 0.006, 0.000, 0.074, 0.124, -0.125),
        (0.520, -0.002, -0.010, 0.080, 0.134, -0.085),
        (0.440, -0.010, -0.020, 0.088, 0.146, -0.070),
        (0.380, -0.012, -0.026, 0.096, 0.156, -0.080),
        (0.330, 0.010, -0.012, 0.104, 0.162, -0.080),
    ):
        st.append(
            [
                (0, y, zf),
                (x1 * 0.6, y, zf),
                (x1, y, zm, 0.012),
                (x2 - 0.008, y, zm - 0.045, 0.02),
                (x2, y, (zm + ze) / 2 - 0.02),
                (x2 + 0.004, y, ze),
            ]
        )
    S = loft(st, out=(0, 0, 1), sym=(True, False))
    res["black"] += both([grid(S, "plastic_black", a=8, hmax=0.06)])


# ------------------------------------------------------------------ side and tail
def side_surface():
    """Flank from the seat rail to its lower edge, stations along the bike. A shoulder, a crease, a tuck."""
    st = []
    #         z     xt    yt    xs    ys    xc    yc    xm    ym    xl    yl
    for z, xt, yt, xs, ys, xc, yc, xm, ym, xl, yl in (
        (0.000, 0.112, 0.650, 0.128, 0.628, 0.136, 0.590, 0.146, 0.510, 0.150, 0.400),
        (-0.070, 0.118, 0.652, 0.136, 0.632, 0.145, 0.600, 0.156, 0.520, 0.160, 0.430),
        (-0.150, 0.122, 0.656, 0.143, 0.640, 0.154, 0.612, 0.166, 0.545, 0.168, 0.480),
        (-0.250, 0.124, 0.680, 0.148, 0.668, 0.163, 0.642, 0.175, 0.585, 0.176, 0.515),
        (-0.340, 0.126, 0.716, 0.151, 0.704, 0.168, 0.676, 0.180, 0.612, 0.179, 0.530),
        (-0.440, 0.127, 0.754, 0.152, 0.742, 0.170, 0.712, 0.180, 0.656, 0.176, 0.578),
        (-0.540, 0.124, 0.786, 0.149, 0.773, 0.167, 0.744, 0.174, 0.698, 0.168, 0.632),
        (-0.640, 0.114, 0.810, 0.139, 0.796, 0.157, 0.768, 0.162, 0.728, 0.154, 0.676),
        (-0.740, 0.096, 0.830, 0.121, 0.817, 0.139, 0.792, 0.143, 0.757, 0.134, 0.712),
        (-0.820, 0.074, 0.840, 0.097, 0.829, 0.115, 0.808, 0.119, 0.779, 0.110, 0.740),
        (-0.885, 0.046, 0.840, 0.066, 0.831, 0.082, 0.815, 0.086, 0.792, 0.080, 0.762),
    ):
        st.append([(xt, yt, z), (xs, ys, z, 0.012), (xc, yc, z, 0.014), (xm, ym, z), (xl, yl, z)])
    return loft(st, out=(1, 0, 0))


SIDE_TOP = [(-0.128, 0.655), (-0.2, 0.668), (-0.3, 0.700), (-0.4, 0.738), (-0.5, 0.772), (-0.62, 0.803), (-0.74, 0.827), (-0.872, 0.836)]
SIDE_LOW = [
    (-0.032, 0.437),
    (-0.08, 0.462),
    (-0.15, 0.508),
    (-0.21, 0.526),
    (-0.27, 0.530),
    (-0.315, 0.533),
    (-0.37, 0.556),
    (-0.45, 0.597),
    (-0.56, 0.650),
    (-0.655, 0.690),
]


def rear(res):
    S = side_surface()
    fold = curve([(-0.300, 0.520), (-0.335, 0.570), (-0.385, 0.640), (-0.440, 0.700), (-0.52, 0.745)], 80)

    def h(P, u, v):
        q = np.stack([P[..., 2].ravel(), P[..., 1].ravel()], 1)
        d = dist_loop(q, fold, closed=False).reshape(P.shape[:-1])
        # behind the fold the skin steps out a few millimetres and dies away towards the tail
        sidez = np.interp(P[..., 1], fold[:, 1], fold[:, 0]) - P[..., 2]
        amp = 0.0065 * np.clip((0.80 - P[..., 1]) / 0.10, 0, 1) * np.clip((P[..., 2] + 0.72) / 0.22, 0, 1)
        t = np.clip(sidez / 0.030 + 0.5, 0, 1)
        return amp * t * t * (3 - 2 * t) * np.clip((P[..., 1] - 0.40) / 0.08, 0, 1)

    S = S.displaced(h)
    tip = (-0.668, 0.705)
    lens_top, lens_low = [tip, (-0.74, 0.752), (-0.81, 0.788), (-0.880, 0.822)], [(-0.880, 0.822), (-0.860, 0.775), (-0.815, 0.738)]
    loop = path2(
        ([(-0.128, 0.655), (-0.085, 0.60), (-0.045, 0.52), (-0.028, 0.455), (-0.032, 0.437)][::-1], 0.012),
        (SIDE_TOP, 0.010),
        ([SIDE_TOP[-1], (-0.880, 0.822)], 0.003),
        (lens_top[::-1], 0.003),
        (SIDE_LOW[::-1], 0.004),
    )
    uv = S.inv(loop, "zy")
    res["paint"] += both(panel(S, uv, "paint", depth=0.012, a=5, hmax=0.035))
    # dark strip that closes the flank above the wheel
    low = path2(
        ([(-0.655, 0.690)] + SIDE_LOW[::-1][1:-4], 0.003),
        ([(-0.27, 0.530), (-0.30, 0.515)], 0.003),
        ([(-0.30, 0.515), (-0.36, 0.535), (-0.45, 0.578), (-0.56, 0.632), (-0.66, 0.672), (-0.72, 0.688)], 0.004),
        ([(-0.72, 0.688), (-0.655, 0.690)], 0.003),
    )
    return S


def tail(res, S):
    """Top cover, wrap-around lamp and the black beak above it."""
    # lamp body as its own surface: sections along x, from the centre to the pointed end on the flank
    st = []
    for x, zt, yt, zm, ym, zb, yb in (
        (0, -0.892, 0.816, -0.880, 0.776, -0.846, 0.732),
        (0.045, -0.890, 0.816, -0.878, 0.776, -0.844, 0.732),
        (0.082, -0.878, 0.815, -0.865, 0.775, -0.832, 0.733),
        (0.108, -0.852, 0.807, -0.840, 0.770, -0.808, 0.734),
        (0.128, -0.805, 0.787, -0.795, 0.760, -0.770, 0.732),
        (0.145, -0.738, 0.752, -0.733, 0.740, -0.722, 0.724),
        (0.156, -0.672, 0.708, -0.671, 0.706, -0.670, 0.703),
    ):
        st.append([(x, yt, zt), (x + 0.002, ym, zm), (x, yb, zb)])
    L = loft(st, out=(0, 0, -1), vsym=True)
    vs = 0.205  # red ends here, clear indicator beyond
    n = 26
    red = np.vstack(
        [
            [(0, v) for v in np.linspace(0, vs, 14)],
            [(u, vs + 0.050 * u) for u in np.linspace(0, 1, 10)[1:]],
            [(1, v) for v in np.linspace(vs, 0, 14)[1:]],
            [(u, 0) for u in np.linspace(1, 0, 10)[1:-1]],
        ]
    )
    clear = np.vstack(
        [
            [(u, vs + 0.050 * u) for u in np.linspace(1, 0, 10)],
            [(0, v) for v in np.linspace(vs, 0.985, n)[1:]],
            [(1, v) for v in np.linspace(0.985, vs, n)[:-1]],
        ]
    )
    bulk = []
    bulk += panel(L, red, "glass_red", center=True, gap=0.0006, r=0.0008, depth=0.004, a=6, hmax=0.02)
    bulk += panel(L, clear, "glass_clear", gap=0.0006, r=0.0008, depth=0.004, a=6, hmax=0.02)
    # inside: stepped red reflector with tail and stop chambers, chrome bowl for the indicator
    d = lambda k: loft([[tuple(A(p) + A([0, 0, k])) for p in s] for s in st], out=(0, 0, -1), vsym=True)
    D = d(0.030)
    g = 9 if LEVEL[0] == 0 else 3
    m = 12 if LEVEL[0] == 0 else 4
    U, V = np.meshgrid(np.linspace(0.03, 0.97, g), np.linspace(0, vs + 0.05, m), indexing="ij")
    X = D(U, V)
    X[..., 2] += 0.012 * (np.indices(U.shape).sum(0) % 2)
    bulk += faceted(X.transpose(1, 0, 2), X.mean((0, 1)) + A([0, 0, -0.2]), "reflector_red")
    U, V = np.meshgrid(np.linspace(0.03, 0.97, g), np.linspace(vs + 0.06, 0.93, m), indexing="ij")
    X = D(U, V)
    X[..., 2] += 0.010 * np.sin(U * 9) * np.sin((V - vs) / (1 - vs) * math.pi)
    bulk += faceted(X.transpose(1, 0, 2), X.mean((0, 1)) + A([0.05, 0, -0.2]), "reflector")
    # walls between the chambers and rim of the housing
    P0, P1 = L(np.linspace(0, 1, 9), vs + 0.050 * np.linspace(0, 1, 9)), D(np.linspace(0, 1, 9), vs + 0.050 * np.linspace(0, 1, 9))
    bulk.append(quads(np.stack([P0, P1], 1), np.tile([1.0, 0, 0], (9, 2, 1)), "reflector"))
    for u in (0, 1):
        v = np.linspace(0, 1, 20)
        P0, P1 = L(np.full(20, u), v), D(np.full(20, u), v)
        bulk.append(
            quads(np.stack([P0, P1], 1), np.tile([0, -1.0 if u == 0 else 1.0, 0], (20, 2, 1)), "plastic_black")
        )  # its edge comes out around the lens: of chrome, under a street lamp it was a neon sign
    right = [c.mirror() for c in bulk]
    p = L(0.42, 0.42) + A([-0.006, 0, 0.036])
    for side, sg in (("l", 1), ("r", -1)):
        q = p * [sg, 1, 1]
        bulk_ = lathe(
            [(0.0095, 0), (0.0105, 0.008, 0.004), (0.007, 0.018, 0.004), (0, 0.021)],
            "light_turn_" + side,
            axis=(sg * 0.45, 0, -1),
            c=q,
            n=14,
        )
        res["lamp_turn_" + side] += bulk_
    res["black"] += bulk + right
    # tail and stop are two bulbs with their own nodes, a lit strip behind the red lens
    ring = []
    for x in np.linspace(-0.066, 0.066, 9):
        ring += lathe(
            [(0.0042, 0), (0.0042, 0.003, 0.0015), (0, 0.0035)],
            "light_tail",
            axis=(0, 0.15, -1),
            c=(x, 0.803 - 0.10 * abs(x), -0.857 + 1.2 * x * x),
            n=8,
        )
    res["lamp_tail"] += ring
    res["lamp_brake"] += lathe(
        [(0.012, 0), (0.013, 0.009, 0.005), (0.009, 0.021, 0.005), (0, 0.025)], "light_brake", axis=(0, 0, -1), c=(0, 0.765, -0.852), n=16
    )
    # painted cover on top between the flanks, black beak over the lamp
    st = [
        [(0, y + 0.004, z), (w * 0.5, y + 0.003, z), (w, y - 0.004, z)]
        for z, y, w in ((-0.56, 0.796, 0.124), (-0.66, 0.820, 0.112), (-0.76, 0.838, 0.095), (-0.84, 0.843, 0.074), (-0.884, 0.838, 0.058))
    ]
    T = loft(st, out=(0, 1, 0), sym=(True, False))
    res["paint"] += both([grid(T, "paint", a=6, hmax=0.04)])
    st = [
        [
            (x, 0.840 - k, z0 + 0.030),
            (x, 0.8405 - k, z0),
            (x, 0.836 - k, z0 - 0.006, 0.002),
            (x, 0.8285 - k, z0 - 0.004, 0.002),
            (x, 0.8185 - k, z0 + 0.006),
        ]
        for x, z0, k in (
            (0, -0.892, 0),
            (0.045, -0.890, 0.001),
            (0.084, -0.877, 0.002),
            (0.110, -0.850, 0.010),
            (0.128, -0.805, 0.028),
            (0.138, -0.768, 0.045),
        )
    ]
    Bk = loft(st, out=(0, 1, -1), vsym=True)
    res["black"] += both([grid(Bk, "plastic_gloss", a=9, hmax=0.03)])
    return L


def seat(res, thread="thread"):
    """Two-level seat with a waist, a hip and welt lines."""
    st = []
    #         z     yt    w     yb    hw(top)
    for z, yt, w, yb, top in (
        (0.052, 0.672, 0.070, 0.650, 0.045),
        (0.046, 0.705, 0.098, 0.648, 0.066),
        (0.020, 0.752, 0.112, 0.645, 0.078),
        (-0.015, 0.785, 0.122, 0.643, 0.086),
        (-0.060, 0.800, 0.130, 0.643, 0.094),
        (-0.120, 0.802, 0.138, 0.648, 0.102),
        (-0.200, 0.798, 0.144, 0.664, 0.110),
        (-0.280, 0.802, 0.146, 0.690, 0.112),
        (-0.350, 0.816, 0.143, 0.714, 0.110),
        (-0.420, 0.840, 0.138, 0.738, 0.106),
        (-0.500, 0.860, 0.132, 0.762, 0.101),
        (-0.580, 0.875, 0.122, 0.784, 0.093),
        (-0.650, 0.886, 0.106, 0.802, 0.079),
        (-0.700, 0.890, 0.080, 0.816, 0.054),
        (-0.722, 0.872, 0.045, 0.826, 0.026),
    ):
        st.append(
            [
                (0, yt, z),
                (top * 0.55, yt - 0.001, z),
                (top, yt - 0.010, z),
                (w - 0.006, yt - (yt - yb) * 0.34, z),
                (w, yb + (yt - yb) * 0.30, z),
                (w - 0.002, yb + 0.004, z, 0.004),
                (w - 0.014, yb - 0.003, z),
            ]
        )
    S = loft(st, out=(0, 1, 0), sym=(True, False))
    # welts: the side panel is sewn to the top along a line that climbs with the hip
    line = curve(
        [
            (0.035, 0.690),
            (0.000, 0.738),
            (-0.05, 0.764),
            (-0.14, 0.770),
            (-0.24, 0.768),
            (-0.33, 0.780),
            (-0.42, 0.806),
            (-0.52, 0.832),
            (-0.62, 0.853),
            (-0.690, 0.866),
        ],
        160,
    )
    luv = S.inv(line, "zy", hint=(0.1, 0.95, 0, 1))
    cross = curve([(0, -0.375), (0.05, -0.372), (0.09, -0.350), (0.12, -0.315)], 60)
    cuv = S.inv(A([(x, z) for x, z in cross]), "xz", hint=(0, 0.8, 0.2, 0.8))
    sc = A([S.Lu, S.Lv])

    def h(P, u, v):
        q = np.stack([u.ravel(), v.ravel()], 1) * sc
        d = np.minimum(dist_loop(q, luv * sc, closed=False), dist_loop(q, cuv * sc, closed=False)).reshape(u.shape)
        soft = 0.0009 * np.sin(P[..., 2] * 61 + 1.0) * np.sin(P[..., 0] * 47 + P[..., 2] * 23)
        return -0.0034 * np.exp(-((d / 0.0032) ** 2)) + 0.0018 * np.exp(-(((d - 0.012) / 0.009) ** 2)) + soft

    Sd = S.displaced(h)
    U, V = lines(Sd, 0, tol(9), nmax=44), lines(Sd, 1, tol(9), nmax=62)
    c = grid(Sd, "seat", U, V)
    res["seat"] += both([c])
    if LEVEL[0] == 0:  # stitches, 5 mm apart, both sides of the welt
        for q0, step in ((luv, 0.0056), (cuv, 0.0056)):
            X = Sd(q0[:, 0], q0[:, 1])
            dn = resample(np.hstack([X, q0]), ds=step)[:, 3:]
            for off in (0.0042,):
                P, N, Su, Sv = Sd.frame(dn[:, 0], dn[:, 1])
                T = unit(np.gradient(P, axis=0))
                o = np.cross(T, N)
                o = np.where(o[:, 1:2] < 0, -o, o)
                duv = np.stack(solve2(Su, Sv, o * off), 1)
                q = np.clip(dn + duv, 0, 1)
                P, N, *_ = Sd.frame(q[:, 0], q[:, 1])
                T = unit(np.gradient(P, axis=0))
                B_ = np.cross(N, T)
                a, b, w = T * 0.0017, B_ * 0.00055, N * 0.0005
                V_ = np.stack([P - a - b, P - a + b, P + a - b, P + a + b, P - a * 0.6 + w, P + a * 0.6 + w], 1)
                Nn = np.stack([-B_ - T, B_ - T, -B_ + T, B_ + T, N, N], 1)
                n_ = len(P)
                base = np.arange(n_)[:, None, None] * 6
                F = (base + A([(0, 4, 2), (4, 5, 2), (1, 3, 4), (3, 5, 4)])[None]).reshape(-1, 3)
                ch = Chunk(
                    V_.reshape(-1, 3),
                    Nn.reshape(-1, 3) + np.repeat(N, 6, 0) * 0.4,
                    F,
                    np.tile(A([(0, 0), (0, 0.001), (0.003, 0), (0.003, 0.001), (0.001, 0.0005), (0.002, 0.0005)]), (n_, 1)),
                    thread,
                )
                res["seat"] += both([ch])
    # pan under the foam, and the rubber gap line above the flank
    st = [
        [(0, yb - 0.004, z), (w - 0.020, yb - 0.004, z), (w - 0.012, yb - 0.010, z, 0.003), (w - 0.014, yb - 0.030, z)]
        for z, yb, w in (
            (0.030, 0.645, 0.094),
            (-0.06, 0.643, 0.130),
            (-0.2, 0.664, 0.144),
            (-0.35, 0.714, 0.143),
            (-0.5, 0.762, 0.132),
            (-0.65, 0.802, 0.106),
        )
    ]
    G = loft(st, out=(0, -1, 0), sym=(True, False))
    res["black"] += both([grid(G, "plastic_black", a=14, hmax=0.12)])
    return Sd


def casting(res, st, mat):
    """A bar of changing section along (z, x, y, width, thickness), one side mirrored, closed on the centre line."""
    P = A([(x, y, z) for z, x, y, *_ in st])
    T = unit(np.gradient(P, axis=0))
    T[-1] = (-1, 0, 0)
    sec = []
    for p, tt, (_, _, _, w, t) in zip(P, T, st):
        side = unit(np.cross((0, 1, 0), tt))
        side = side if side @ (p * [1, 0, 0] + A([0, 0, -0.4])) > 0 else -side
        up = unit(np.cross(side, tt))
        up = up if up[1] > 0 else -up
        r = min(t, w) * 0.30
        sec.append([tuple(p + side * a * w / 2 + up * b * t / 2) + (r,) for a, b in ((1, 0.4), (0.35, 1), (-1, 0.7), (-1, -1), (0.6, -1))])
    S = loft(sec, out=lambda p: p - P[4] + A([0, 0, 0]), closed=True)
    S.sign = 1.0
    p0, n0, *_ = S.frame(A([0.5]), A([0.5]))
    ctr = S(np.linspace(0, 1, 12, endpoint=False), np.full(12, 0.5)).mean(0)
    S.sign = 1.0 if (p0[0] - ctr) @ n0[0] > 0 else -1.0
    c = grid(S, mat, a=10, hmax=0.05)
    res["black"] += both([c])
    e = S(np.linspace(0, 1, 13), np.zeros(13))
    res["black"] += both(
        [
            Chunk(
                np.vstack([e.mean(0), e]),
                np.tile(unit(P[0] - P[1]), (14, 1)),
                [(0, 1 + i, 2 + i) for i in range(12)],
                np.vstack([e.mean(0), e])[:, :2],
                mat,
            )
        ]
    )


def grab_rail(res, mat="plastic_black"):
    """One casting: two arms rising along the seat into a flat plate behind it."""
    casting(
        res,
        (
            (-0.505, 0.146, 0.781, 0.008, 0.008),
            (-0.530, 0.152, 0.790, 0.020, 0.018),
            (-0.590, 0.162, 0.816, 0.030, 0.030),
            (-0.670, 0.167, 0.852, 0.034, 0.034),
            (-0.750, 0.160, 0.880, 0.042, 0.030),
            (-0.820, 0.144, 0.900, 0.052, 0.024),
            (-0.872, 0.108, 0.914, 0.056, 0.019),
            (-0.893, 0.056, 0.920, 0.058, 0.017),
            (-0.897, 0, 0.921, 0.058, 0.017),
        ),
        mat,
    )
    # posts
    for z, x, y0, y1 in ((-0.598, 0.150, 0.788, 0.806), (-0.755, 0.060, 0.834, 0.884)):
        res["black"] += both(
            lathe([(0.014, 0), (0.011, (y1 - y0) * 0.5, 0.004), (0.013, y1 - y0)], "plastic_black", axis="y", c=(x, y0, z), n=14)
        )
    st = [
        [(0, y + 0.003, z), (w, y + 0.003, z, 0.006), (w, y - 0.008, z, 0.004), (0, y - 0.008, z)]
        for z, y, w in ((-0.742, 0.888, 0.040), (-0.78, 0.892, 0.085), (-0.83, 0.902, 0.110), (-0.885, 0.915, 0.085))
    ]
    Pl = loft(st, out=(0, 1, 0), sym=(True, True))
    res["black"] += both([grid(Pl, mat, a=12, hmax=0.06)])


def plate_holder(res, mat="plastic_black"):
    """Rear guard: two arms from under the tail, plate lamp, reflectors, the plate itself, pointed end."""
    st = []
    #        s: centre line point (y, z), half width, depth of the section
    for y, z, w, d, crown in (
        (0.712, -0.700, 0.128, 0.030, 0.010),
        (0.690, -0.780, 0.112, 0.046, 0.012),
        (0.655, -0.840, 0.082, 0.050, 0.014),
        (0.600, -0.872, 0.072, 0.034, 0.012),
        (0.540, -0.905, 0.074, 0.022, 0.008),
        (0.480, -0.940, 0.072, 0.016, 0.007),
        (0.430, -0.972, 0.058, 0.012, 0.006),
        (0.392, -1.000, 0.034, 0.010, 0.004),
        (0.374, -1.014, 0.010, 0.008, 0.002),
    ):
        st.append(
            [
                (0, y, z - crown),
                (w * 0.55, y, z - crown * 0.8),
                (w - 0.004, y + 0.002, z, 0.008),
                (w, y + d * 0.5, z + d, 0.004),
                (w - 0.010, y + d * 0.4, z + d - 0.002),
            ]
        )
    S = loft(st, out=(0, 0, -1), sym=(True, False))
    res["black"] += both([grid(S, mat, a=8, hmax=0.05)])
    back = loft(
        [
            [(0, s[0][1] + 0.012, s[0][2] + 0.016), (s[2][0] * 0.6, s[0][1] + 0.012, s[0][2] + 0.016), (s[2][0], s[3][1], s[3][2])]
            for s in st
        ],
        out=(0, 0, 1),
        sym=(True, False),
    )
    res["black"] += both([grid(back, "plastic_black", a=14, hmax=0.1)])
    n = unit(A([0, 0.47, -0.88]))
    R = aim(n)
    # lamp hood that lights the plate
    st = [
        [
            (0, 0.672 - 0.4 * t, -0.846 - t),
            (w * 0.7, 0.671 - 0.4 * t, -0.845 - t),
            (w, 0.660 - 0.4 * t, -0.840 - t, 0.006),
            (w * 0.96, 0.640 - 0.3 * t, -0.846 - t * 0.9, 0.004),
            (0, 0.636 - 0.3 * t, -0.850 - t * 0.9),
        ]
        for t, w in ((-0.01, 0.034), (0.02, 0.033), (0.045, 0.030), (0.058, 0.024))
    ]
    H = loft(st, out=(0, 1, -0.3), sym=(True, True))
    res["black"] += both([grid(H, "plastic_gloss", a=10, hmax=0.03)])
    res["black"] += box((0.036, 0.010, 0.014), "light_plate", r=0.004, t=(0, 0.640, -0.890))
    # plate: 177 mm square, white, blue bands at the sides, nothing written on it
    c = A([0, 0.508, -0.941])
    pl = poly_r([(-0.0885, -0.0885, 0.008), (0.0885, -0.0885, 0.008), (0.0885, 0.0885, 0.008), (-0.0885, 0.0885, 0.008)])
    res["plate"] += xf(extrude(pl, 0, 0.0012, "plate", r=0.0004, axis="z"), R, c)
    for s in (-1, 1):
        res["plate"] += xf(
            extrude(
                poly_r([(s * 0.0868, -0.086, 0.006), (s * 0.0868, 0.086, 0.006), (s * 0.066, 0.086), (s * 0.066, -0.086)]),
                0.0012,
                0.00135,
                "plate_blue",
                r=0,
                axis="z",
                caps=(False, True),
            ),
            R,
            c,
        )
        res["plate"] += bolt(c + R @ A([s * 0.040, 0.052, 0.0012]), n, "metal_brushed", r=0.0045, kind="allen")
    res["plate"] += xf(
        extrude(
            poly_r([(-0.093, -0.093, 0.010), (0.093, -0.093, 0.010), (0.093, 0.093, 0.010), (-0.093, 0.093, 0.010)]),
            -0.004,
            -0.0002,
            "plastic_black",
            r=0.0008,
            axis="z",
        ),
        R,
        c,
    )
    # red reflector under the lamp, orange ones on the flanks
    p = A([0, 0.612, -0.888])
    res["black"] += xf(
        extrude(
            poly_r([(-0.036, -0.012, 0.003), (0.036, -0.012, 0.003), (0.036, 0.012, 0.003), (-0.036, 0.012, 0.003)]),
            -0.006,
            0.003,
            "reflector_red",
            r=0.0012,
            axis="z",
        ),
        R,
        p,
    )
    for s in (-1, 1):
        res["black"] += lathe(
            [(0.021, -0.004), (0.021, 0.003, 0.001), (0.0185, 0.003)], "plastic_black", axis=(s, 0, 0), c=(s * 0.118, 0.672, -0.745), n=24
        ) + lathe(
            [(0.0185, 0.002), (0.0185, 0.0042, 0.001), (0, 0.0048)], "reflector_orange", axis=(s, 0, 0), c=(s * 0.118, 0.672, -0.745), n=24
        )
        res["black"] += box((0.05, 0.05, 0.05), "plastic_black", r=0.012, t=(s * 0.094, 0.672, -0.745))


def sill(res):
    """Painted blade that runs from the foot board up to the flank, with the metal insert."""
    st = []
    #         z     x_top y_top  x_mid y_mid  x_low y_low
    for z, xt, yt, xm, ym, xl, yl in (
        (0.262, 0.166, 0.206, 0.167, 0.2045, 0.166, 0.203),
        (0.200, 0.168, 0.234, 0.1735, 0.220, 0.170, 0.204),
        (0.100, 0.170, 0.260, 0.1775, 0.240, 0.172, 0.212),
        (0.000, 0.171, 0.299, 0.181, 0.270, 0.175, 0.222),
        (-0.060, 0.172, 0.352, 0.184, 0.310, 0.178, 0.232),
        (-0.105, 0.173, 0.412, 0.186, 0.360, 0.180, 0.243),
        (-0.150, 0.175, 0.458, 0.188, 0.410, 0.180, 0.262),
        (-0.190, 0.176, 0.490, 0.188, 0.444, 0.178, 0.315),
        (-0.240, 0.178, 0.522, 0.187, 0.478, 0.176, 0.392),
        (-0.285, 0.179, 0.533, 0.184, 0.508, 0.174, 0.470),
        (-0.312, 0.180, 0.534, 0.181, 0.528, 0.176, 0.520),
    ):
        st.append([(xt - 0.008, yt + 0.001, z), (xt, yt, z, 0.003), (xm, ym, z), (xl, yl + (ym - yl) * 0.30, z), (xl - 0.010, yl, z)])
    S = loft(st, out=(1, 0, 0))
    ins = S.inv(
        path2(
            [(-0.082, 0.368), (-0.172, 0.470)],
            [(-0.172, 0.470), (-0.186, 0.462)],
            [(-0.186, 0.462), (-0.150, 0.420), (-0.098, 0.360)],
            [(-0.098, 0.360), (-0.082, 0.368)],
            r=0.006,
        ),
        "zy",
    )
    res["paint"] += both([grid(S, "paint", a=5, hmax=0.04)])
    I = S.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.004))
    res["black"] += both(panel(I, ins, "metal_brushed", gap=0, depth=0.008, a=6))
    p, n, *_ = S.frame(*S.inv(A([(0.195, 0.2195)]), "zy").T)
    res["black"] += both(bolt(p[0], n[0], "metal_dark", r=0.0045, kind="allen"))
    # black skin behind it, up to the flank
    st = [
        [(x, yt, z), (x + 0.004, (yt + yl) / 2, z), (x, yl, z)]
        for z, x, yt, yl in (
            (-0.012, 0.146, 0.42, 0.24),
            (-0.045, 0.160, 0.448, 0.24),
            (-0.08, 0.167, 0.470, 0.24),
            (-0.15, 0.170, 0.515, 0.26),
            (-0.22, 0.171, 0.532, 0.36),
            (-0.29, 0.172, 0.537, 0.49),
        )
    ]
    K = loft(st, out=(1, 0, 0))
    res["black"] += both([grid(K, "plastic_black", a=10, hmax=0.08)])


def front_fender(res):
    """Painted mudguard, turns with the fork."""
    st = []
    for z, y, w, yl, wl in (
        (0.846, 0.5700, 0.006, 0.5670, 0.008),
        (0.842, 0.5735, 0.013, 0.5690, 0.016),
        (0.834, 0.5800, 0.021, 0.5720, 0.024),
        (0.820, 0.591, 0.029, 0.578, 0.033),
        (0.795, 0.608, 0.037, 0.586, 0.043),
        (0.745, 0.634, 0.048, 0.594, 0.060),
        (0.680, 0.652, 0.056, 0.600, 0.070),
        (0.610, 0.662, 0.060, 0.598, 0.075),
        (0.555, 0.662, 0.061, 0.565, 0.076),
        (0.515, 0.652, 0.060, 0.552, 0.074),
        (0.480, 0.630, 0.056, 0.552, 0.070),
    ):
        st.append(
            [
                (0, y, z),
                (w * 0.55, y - 0.003, z),
                (w, y - min(0.016, w * 0.45), z, min(0.014, w * 0.4)),
                (wl, (y + yl) / 2 - min(0.004, w * 0.1), z),
                (wl, yl, z),
            ]
        )
    S = loft(st, out=(0, 1, 0), sym=(True, False))
    lp = round_corners(
        A([[S.Lu, S.Lv]])
        * A(
            [(0, v) for v in np.linspace(0, 1, 40)]
            + [(u, 1) for u in np.linspace(0, 1, 10)[1:]]
            + [(1, v) for v in np.linspace(1, 0, 40)[1:]]
            + [(u, 0) for u in np.linspace(1, 0, 6)[1:-1]]
        ),
        [(A([S.Lu, S.Lv]), 0.012)],
    ) / [S.Lu, S.Lv]
    res["st_paint"] += both(panel(S, lp, "paint", center=True, gap=0, r=0.0018, depth=0.006, a=5, hmax=0.04))
    In = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.010))
    res["st_black"] += both([grid(In, "plastic_black", v=np.linspace(0.10, 0.96, 10), a=12, hmax=0.06, flip=True)])


LAMP = [(0, 1.120), (0.047, 1.116, 0.006), (0.081, 1.080, 0.010), (0.070, 1.040, 0.012), (0.040, 1.000, 0.008), (0, 0.998)]
BOWLS = ((1.098, 0.038, 0.017, 0.350, "light_head"), (1.045, 0.034, 0.017, 0.368, "light_high"))

FACE = (
    (0, 1.150, 0.312, 1.118, 0.372, 1.040, 0.420, 0.984, 0.396),
    (0.030, 1.149, 0.311, 1.117, 0.371, 1.040, 0.418, 0.984, 0.394),
    (0.062, 1.142, 0.305, 1.108, 0.362, 1.036, 0.404, 0.985, 0.384),
    (0.098, 1.118, 0.296, 1.088, 0.338, 1.034, 0.366, 0.992, 0.352),
    (0.150, 1.092, 0.276, 1.072, 0.302, 1.040, 0.314, 1.008, 0.306),
    (0.236, 1.094, 0.256, 1.078, 0.275, 1.054, 0.280, 1.026, 0.275),
)


def headset(res, lamp=LAMP, bowls=BOWLS, blades=True, face=None):
    """Handlebar cover: painted mask in front with the head lamp, black tray and column behind."""
    dy = 0.016
    st = []
    # vertical slices from the centre out to the switch boxes: front half, top edge -> lamp -> bottom edge
    for x, yt, zt, y1, z1, y2, z2, yb, zb in face or FACE:
        st.append([(x, yt + dy, zt), (x, y1 + dy, z1, 0.012), (x, y2 + dy, z2, 0.012), (x, yb + dy, zb)])
    F = loft(st, out=(0, 0, 1), vsym=True)
    lens = poly_r(lamp)
    lens[np.abs(lens[:, 0]) < 1e-4, 0] = 0
    luv = F.inv(lens + [0, dy], "xy")
    luv[np.abs(lens[:, 0]) < 1e-9, 1] = 0
    arc = off_seam(luv, lens[:, 0] <= 1e-9)
    arc = arc if arc[0, 0] < arc[-1, 0] else arc[::-1]
    out = np.vstack(
        [
            [(0, 0)],
            [(u, 0) for u in np.linspace(0, arc[0, 0], 5)[1:-1]],
            [(arc[0, 0], 0)],
            arc,
            [(arc[-1, 0], 0)],
            [(u, 0) for u in np.linspace(arc[-1, 0], 1, 5)[1:]],
            [(1, v) for v in np.linspace(0, 1, 40)[1:]],
            [(u, 1) for u in np.linspace(1, 0, 12)[1:]],
            [(0, v) for v in np.linspace(1, 0, 40)[1:-1]],
        ]
    )
    res["st_paint"] += both(panel(F, out, "paint", center=True, gap=0.001, r=0.0016, depth=0.014, a=5, hmax=0.03))
    lo = np.vstack([arc, [(arc[-1, 0], 0)], [(u, 0) for u in np.linspace(arc[-1, 0], arc[0, 0], 10)[1:]]])
    Fg = F.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0015))
    res["st_black"] += both(panel(Fg, lo, "glass_clear", center=True, gap=0.0012, r=0.0015, depth=0.008, a=6, hmax=0.02))
    # lamp: black bezel, two bowls one above the other, bright blades beside them
    dd = lambda k, mt, q, m: faceted(
        (lambda X: X + A([0, 0, -k]) + A([0, 0, 1.0]) * 0)(
            Fg(*[a.T for a in np.meshgrid(np.linspace(*q[0], m), np.linspace(*q[1], m), indexing="ij")])
        ),
        A([0, 1.06, 2.0]),
        mt,
    )
    hv = arc[:, 1].max()
    back = Fg(*np.meshgrid(np.linspace(arc[0, 0], arc[-1, 0], 8), np.linspace(0, hv, 6), indexing="ij")) - A([0, 0, 0.060])
    res["st_black"] += both([quads(back, np.tile([0, 0, 1.0], back.shape[:2] + (1,)), "plastic_gloss")])
    pr = Fg(arc[:, 0], arc[:, 1])
    res["st_black"] += both(
        [quads(np.stack([pr, pr - [0, 0, 0.06]], 1), np.stack([unit(A([0, 1.075, 0]) - pr * [1, 1, 0]) * 1.0] * 2, 1), "plastic_gloss")]
    )
    for y, w, hh, z, mat in bowls:
        el = ellipse(0, 0, w, hh, 28)
        rows = np.stack(
            [np.column_stack([el * (1 - 0.62 * t**1.8), np.full(28, -0.030 * math.sin(t * math.pi / 2))]) for t in np.linspace(0, 1, 5)], 1
        )
        rows = np.concatenate([rows, rows[:1]])
        N = -rows * [1 / w**2, 1 / hh**2, 0] * 1e-3 + A([0, 0, 0.035])
        res["st_black"] += [Chunk(c.P + A([0, y, z]), c.N, c.F, c.UV, c.mat) for c in [quads(rows, N, "reflector")]]
        res["lamp_head" if mat == "light_head" else "lamp_high"] += xf(
            lathe([(0.012, -0.028), (0.012, -0.018, 0.004), (0, -0.012)], mat, axis="z", n=16), None, (0, y, z)
        ) + (
            [] if LEVEL[0] else xf(extrude(ellipse(0, 0, w * 0.42, hh * 0.42, 16), -0.030, -0.027, mat, r=0.001, axis="z"), None, (0, y, z))
        )
        res["st_black"] += xf(
            extrude(ellipse(0, 0, w + 0.004, hh + 0.004, 28), -0.004, 0.002, "chrome", holes=[ellipse(0, 0, w, hh, 28)], r=0.001, axis="z"),
            None,
            (0, y, z),
        )
    if blades:
        res["st_black"] += both(
            tube(
                [(0.046, 1.120, 0.352), (0.062, 1.098, 0.346), (0.056, 1.062, 0.356), (0.040, 1.040, 0.372)], 0.0042, "light_position", n=8
            )
        )
    # rear tray: from the edge of the mask back and down into the column
    st = []
    for x, yt, zt, y1, z1, y2, z2, y3, z3, yb, zb in (
        (0, 1.150, 0.312, 1.130, 0.218, 1.082, 0.196, 1.020, 0.194, 0.985, 0.204),
        (0.040, 1.148, 0.310, 1.128, 0.218, 1.080, 0.197, 1.020, 0.196, 0.984, 0.208),
        (0.070, 1.138, 0.304, 1.118, 0.222, 1.074, 0.204, 1.018, 0.206, 0.984, 0.222),
        (0.096, 1.114, 0.294, 1.099, 0.232, 1.066, 0.218, 1.016, 0.222, 0.988, 0.240),
        (0.108, 1.100, 0.288, 1.088, 0.252, 1.062, 0.240, 1.020, 0.240, 0.996, 0.250),
        (0.122, 1.088, 0.282, 1.080, 0.250, 1.060, 0.239, 1.022, 0.240, 1.004, 0.250),
        (0.160, 1.083, 0.272, 1.075, 0.236, 1.057, 0.228, 1.026, 0.230, 1.010, 0.244),
        (0.200, 1.090, 0.262, 1.080, 0.214, 1.060, 0.206, 1.032, 0.210, 1.016, 0.230),
        (0.236, 1.094, 0.256, 1.084, 0.212, 1.064, 0.205, 1.036, 0.209, 1.022, 0.228),
    ):
        fc = A(face or FACE)
        d_ = np.interp(x, fc[:, 0], fc[:, 1]) - np.interp(x, A(FACE)[:, 0], A(FACE)[:, 1])
        yt, y1, y2, zt = yt + d_, y1 + d_ * 0.9, y2 + d_ * 0.4, np.interp(x, fc[:, 0], fc[:, 2])
        st.append(
            [
                (x, yt + dy, zt),
                (x, y1 + dy, z1, 0.010),
                (x, y2 + dy, z2),
                (x, y3 + dy, z3, 0.010),
                (x, yb + dy, zb),
                (x, yb + dy + 0.002, zb + 0.04),
            ]
        )
    T = loft(st, out=(0, 0.3, -1), vsym=True)
    T0 = (T.Lu, T.Lv)
    rim_ = [(0.070, 0.290), (0.074, 0.262), (0.052, 0.236)]
    dash = T.inv(
        half(
            path2(
                [(-0.070, 0.290), (-0.040, 0.299), (0, 0.3005), (0.040, 0.299), (0.070, 0.290)],
                rim_,
                [(0.052, 0.236), (0.02, 0.228), (0, 0.2275), (-0.02, 0.228), (-0.052, 0.236)],
                [(-x, z) for x, z in rim_[::-1]],
                r=0.012,
            )
        ),
        "xz",
        hint=(0, 0.45, 0, 0.8),
    )
    seam = T.inv(
        curve([(0.060, 1.150), (0.082, 1.120), (0.080, 1.085), (0.062, 1.045), (0.052, 1.002)], 40), "xy", hint=(0.05, 1, 0, 0.8)
    ) * [T.Lu, T.Lv]
    T = (
        T.displaced(
            lambda P, u, v: (
                -0.0022
                * np.exp(
                    -((dist_loop(np.stack([u.ravel() * T0[0], v.ravel() * T0[1]], 1), seam, closed=False).reshape(u.shape) / 0.0022) ** 2)
                )
            ),
        )
        if LEVEL[0] == 0
        else T
    )
    q = T(dash[:, 0], dash[:, 1])[:, 0] < 1.5e-3
    dash[q, 1] = 0
    da = off_seam(dash, q)
    da = da if da[0, 0] < da[-1, 0] else da[::-1]
    da = np.vstack([[(da[0, 0], 0)], da, [(da[-1, 0], 0)]])
    out = np.vstack(
        [
            [(0, 0)],
            [(u, 0) for u in np.linspace(0, da[0, 0], 4)[1:]],
            da,
            [(u, 0) for u in np.linspace(da[-1, 0], 1, 14)],
            [(1, v) for v in np.linspace(0, 1, 40)[1:]],
            [(u, 1) for u in np.linspace(1, 0, 12)[1:]],
            [(0, v) for v in np.linspace(1, 0, 40)[1:-1]],
        ]
    )
    res["st_black"] += both(panel(T, out, "plastic_black", center=True, gap=0.001, depth=0.012, a=7, hmax=0.035))
    G = T.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.002))
    dl = np.vstack([da, [(u, 0) for u in np.linspace(da[-1, 0], da[0, 0], 10)]])
    res["st_black"] += both(panel(G, dl, "glass_dash", center=True, gap=0.001, depth=0.004, a=8))
    I = T.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.006))
    res["st_black"] += both(panel(I, dl, "dash_trim", center=True, gap=0, rim=False, a=8))
    # the dial sits in the tray, tilted like the glass
    p, n, *_ = T.frame(A([np.mean([da[0, 0], da[-1, 0]])]), A([0.0]))
    p, n = p[0], unit(n[0] * [0, 1, 1])
    k = aim(n, up=(0, 0.4, 1))
    o = p - n * 0.009
    res["st_black"] += lathe([(0.034, 0), (0.034, 0.003, 0.001), (0.030, 0.003), (0.030, 0.0012)], "metal_brushed", axis=n, c=o, n=40)
    res["dash"] += xf(extrude(ellipse(0, 0, 0.030, n=40), 0, 0.0012, "emissive_dash", r=0, axis="z", caps=(False, True)), k, o)
    META["needle"] = (tuple(o), tuple(n))
    if LEVEL[0] == 0:
        for i in range(27):
            a = math.radians(-40 + i * 260 / 26)
            L_ = 0.0045 if i % 2 else 0.0075
            w = 0.0005 if i % 2 else 0.0009
            c = A([math.cos(a), math.sin(a), 0])
            res["dash"] += xf(
                [
                    Chunk(
                        [c * L_ / 2 * a_ + np.cross(c, (0, 0, 1)) * w * b_ for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                        [(0, 0, 1)] * 4,
                        [(0, 1, 2), (0, 2, 3)],
                        [(0, 0), (L_, 0), (L_, w), (0, w)],
                        "dash_marks",
                    )
                ],
                k,
                o + k @ (c * (0.0275 - L_ / 2) + A([0, 0, 0.0015])),
            )
        a = math.radians(205)
        c = A([math.cos(a), math.sin(a), 0])
        res["needle"] += xf(
            box((0.0006, 0.0016, 0.024), "needle", r=0.0002, R=aim(c, up=(0, 0, 1)) @ rot("z", 90)),
            k,
            o + k @ (c * 0.010 + A([0, 0, 0.0028])),
        ) + lathe([(0.0045, 0.0012), (0.0045, 0.0045, 0.001), (0, 0.005)], "plastic_black", axis=n, c=o, n=14)
        for s, m in ((-1, "tell_turn"), (1, "tell_turn"), (0, "tell_beam")):
            res["dash"] += lathe(
                [(0.0028, 0), (0.0028, 0.0015, 0.0005), (0, 0.0018)],
                m,
                axis=n,
                c=o + k @ A([s * 0.046 if s else 0.046, 0.012 if s else -0.006, 0.001]),
                n=10,
            )
    for x, y in ((0.108, 1.106), (0.205, 1.030)):
        p, n, *_ = T.frame(*T.inv(A([(x, y)]), "xy", hint=(0.1, 1, 0, 1)).T)
        res["st_black"] += both(bolt(p[0], n[0], "metal_dark", r=0.0036, kind="allen", washer=False))
    # column cover going down into the shield
    st = [
        [(0, y, zb), (w * 0.6, y, zb + 0.002), (w, y, zb + 0.030, 0.02), (w * 0.95, y, zf - 0.03, 0.02), (0, y, zf)]
        for y, w, zb, zf in (
            (1.050, 0.104, 0.222, 0.37),
            (1.015, 0.096, 0.212, 0.36),
            (0.98, 0.080, 0.212, 0.350),
            (0.94, 0.063, 0.219, 0.335),
            (0.90, 0.053, 0.233, 0.330),
        )
    ]
    C = loft(st, out=(0, 0, -1), sym=(True, True))
    res["st_black"] += both([grid(C, "plastic_black", a=9, hmax=0.05)])
    return F


def build():
    from collections import defaultdict

    res = defaultdict(list)
    front(res)
    shield(res)
    floor(res)
    under_seat(res)
    S = rear(res)
    tail(res, S)
    seat(res)
    grab_rail(res)
    plate_holder(res)
    sill(res)
    front_fender(res)
    headset(res)
    mechanics.build(res)
    return res
