"""Parked cars: one shell for the body, one for the glasshouse, cut into real panels with real gaps.

blender -b -P car.py -- <panda|...> [--lod 0] [--save out.blend]

A car is a table of numbers (SPECS): outlines seen from the side, half widths by height, and the loops of doors,
windows and lamps. The shells are lofted from plan sections (half outlines seen from above, front centre to rear
centre), so a panel can run round a corner without a joint.
"""

import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kernel as K
from kernel import *
import wheels
from symphony import both, faceted, A


def lerp(tab, x):
    t = A(tab)
    i = np.argsort(t[:, 0])
    return np.interp(x, t[i, 0], t[i, 1])


def soft(tab, x):
    """The same table read as a smooth curve."""
    c = curve([tuple(p) for p in sorted(tab)], 200)
    return np.interp(x, c[:, 0], c[:, 1])


def offset(lp, d):
    """Closed 2D outline grown by d."""
    lp = np.asarray(lp, float)
    e = np.roll(lp, -1, 0) - lp
    ln = np.linalg.norm(e, axis=1)
    lp = lp[ln > 1e-6]
    T = unit(np.roll(lp, -1, 0) - lp)
    n1 = np.stack([T[:, 1], -T[:, 0]], 1)
    n0 = np.roll(n1, 1, 0)
    n = unit(n0 + n1)
    k = 1 / np.maximum((n * n1).sum(1), 0.6)
    s = np.sign((lp[:, 0] * np.roll(lp[:, 1], -1) - np.roll(lp[:, 0], -1) * lp[:, 1]).sum())
    return lp + n * (k * d * s)[:, None]


class Shell:
    """Loft of half plans at rising heights. front/side/back turn points of the flat views into parameters."""

    def __init__(self, ys, zf, zr, W, side_z, taper, rf, rr, bf, br, nf, nr):
        st = []
        for y in ys:
            f, r, w = zf(y), zr(y), W(y)
            hw = lambda z: w * (taper(z, y) if callable(taper) else soft(taper, z))
            s = [(0, y, f), (nf * 0.55 * w, y, f - bf(y) * 0.30), (nf * w - (0 if rf(y) else 0), y, f - bf(y), rf(y))]
            a, b = f - bf(y), r + br(y)
            zz = [z for z in side_z if b + rr(y) * 1.3 < z < a - rf(y) * 1.3]
            zz = np.linspace(a - rf(y) * 1.6, b + rr(y) * 1.6, len(side_z))
            s += [(hw(z), y, z) for z in zz]
            s += [(nr * w, y, b, rr(y)), (nr * 0.55 * w, y, r + br(y) * 0.30), (0, y, r)]
            st.append(s)
        self.S = loft(st, out=(1, 0, 0), sym=(True, True))
        self.find()

    def find(self):
        g = np.linspace(0, 1, 400)
        P, N, *_ = self.S.frame(g, np.full(400, 0.5))
        s = np.abs(N[:, 0]) > 0.5
        self.ua, self.ub = g[s.argmax()], g[399 - s[::-1].argmax()]

    def displaced(self, h):
        o = Shell.__new__(Shell)
        o.S = self.S.displaced(h)
        o.ua, o.ub = self.ua, self.ub
        return o

    def side(self, p):
        return self.S.inv(A(p), "zy", hint=(max(0, self.ua - 0.03), min(1, self.ub + 0.03), 0, 1))

    def front(self, p):
        q = self.S.inv(A(p), "xy", hint=(0, self.ua + 0.08, 0, 1))
        q[np.abs(A(p)[:, 0]) < 1e-9, 0] = 0
        return q

    def back(self, p):
        q = self.S.inv(A(p), "xy", hint=(self.ub - 0.08, 1, 0, 1))
        q[np.abs(A(p)[:, 0]) < 1e-9, 0] = 1
        return q


def run(uv0, uv1, n=24):
    return np.linspace(uv0, uv1, n)


def chain(*parts):
    """Join runs of parameters, dropping points that repeat."""
    P = np.vstack([np.atleast_2d(p) for p in parts])
    k = np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-5
    return P[k]


def smooth_corners(S, uv, corners):
    """Round chosen corners of a parameter outline by a radius in metres."""
    sc = A([S.Lu, S.Lv])
    return round_corners(uv * sc, [(A(c) * sc, r) for c, r in corners]) / sc


def pocket(S, loop, depth, mat, wall=None, a=14, hmax=0.08, facets=0):
    """A recess behind a hole: walls going in and a floor."""
    F = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -depth))
    res = panel(F, loop, mat, gap=0, rim=False, a=a, hmax=hmax)
    X = resample(np.hstack([S(loop[:, 0], loop[:, 1]), loop]), ds=0.03, closed=True)
    X = np.vstack([X, X[:1]])
    P0 = X[:, :3]
    P1 = F(X[:, 3], X[:, 4])
    c = P0.mean(0)
    res.append(quads(np.stack([P0, P1], 1), np.stack([unit(c - P0)] * 2, 1), wall or mat))
    return res


def light(
    res,
    S,
    loop,
    lens,
    depth=0.045,
    bulb=None,
    bulb_mat="light_head",
    bowl="reflector",
    gap=0.004,
    group="body",
    quad=None,
    even=False,
    flutes=0,
):
    """Lens flush with the sheet, reflector behind it. `flutes`: the upright ribs moulded in old headlamp glass, which smear what they mirror into thin vertical lines."""
    res[group] += both(panel(S, loop, lens, gap=gap, r=0.003, depth=0.008, a=9, hmax=0.06))
    if flutes and LEVEL[0] == 0:
        lo, hi = loop.min(0), loop.max(0)
        s_, t_ = np.linspace(0, 1, flutes * 4 + 1), np.linspace(0, 1, 9)
        P, N, *_ = S.frame(*np.meshgrid(lo[0] + (hi[0] - lo[0]) * s_, lo[1] + (hi[1] - lo[1]) * t_, indexing="ij"))
        e = np.maximum(np.abs(s_ * 2 - 1)[:, None], np.abs(t_ * 2 - 1)[None])
        X = P - N * (0.010 + depth * (1 - e**3))[..., None]
        T = unit(np.gradient(P, axis=0))
        res[group] += both(
            [
                quads(
                    X,
                    unit(
                        N
                        + T * (0.62 * np.sin(s_ * flutes * 2 * np.pi))[:, None, None]
                        - np.array([0, 1.0, 0]) * (0.35 * (t_ * 2 - 1))[None, :, None]
                    ),
                    bowl,
                )
            ]
        )
        return
    n = 7 if LEVEL[0] == 0 else 2
    n += 4 * even * (LEVEL[0] == 0)
    lo, hi = loop.min(0), loop.max(0)
    U, V = np.meshgrid(np.linspace(lo[0], hi[0], n), np.linspace(lo[1], hi[1], n), indexing="ij")
    if quad is not None:  # follow the four corners of a slanted lamp
        a_, b_, c_, d_ = map(A, quad)
        s_, t_ = np.meshgrid(np.linspace(0.01, 0.99, n), np.linspace(0.01, 0.99, n), indexing="ij")
        s_, t_ = s_[..., None], t_[..., None]
        q = (a_ * (1 - s_) + b_ * s_) * (1 - t_) + (d_ * (1 - s_) + c_ * s_) * t_
        U, V = q[..., 0], q[..., 1]
    P, N, *_ = S.frame(U, V)
    e = np.maximum(np.abs(np.linspace(-1, 1, n))[:, None], np.abs(np.linspace(-1, 1, n))[None])
    X = P - N * (0.010 + depth * (1 - e**3))[..., None]
    if LEVEL[0] < 2:
        Nx = unit(np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)))
        Nx = Nx * np.sign((Nx * N).sum(-1, keepdims=True) + 1e-9)
        res[group] += both([quads(X, Nx, bowl)] if even else faceted(X, X.mean((0, 1)) + N.mean((0, 1)), bowl))


def ribs(S, quad, depth, mat, pitch=0.0075):
    """Tail lamp behind its lens: fine level prisms, two faces each, as every moulded lens has them."""
    a, b, c, d = map(A, quad)
    at = lambda s_, t_: (a * (1 - s_) + b * s_) * (1 - t_) + (d * (1 - s_) + c * s_) * t_
    if LEVEL[0]:
        q = A([[at(i / 3, t_) for t_ in (0, 0.5, 1)] for i in range(4)])
        P, N, *_ = S.frame(q[..., 0], q[..., 1])
        return [quads(P - N * depth, N, mat)]
    h = np.linalg.norm(S(*at(0.5, 0)[:, None]) - S(*at(0.5, 1)[:, None]))
    n = int(max(4, min(44, round(h / pitch))))
    m = 6
    out = []
    for j in range(2 * n):
        q = A([[at(i / (m - 1), min(max((j + k) / (2 * n), 0.004), 0.996)) for k in (0, 1)] for i in range(m)])
        P, N, *_ = S.frame(q[..., 0], q[..., 1])
        X = P - N * (depth + A([0, 0.0038] if j % 2 else [0.0038, 0]))[None, :, None]
        f = unit(np.cross(X[1:, 0] - X[:-1, 0], X[:-1, 1] - X[:-1, 0]))
        f = np.vstack([f, f[-1:]])
        f = f * np.sign((f * N[:, 0]).sum(1))[:, None]
        out.append(quads(X, np.stack([f, f], 1), mat))
    return [
        Chunk(
            np.concatenate([q.P for q in out]),
            np.concatenate([q.N for q in out]),
            np.concatenate([q.F + i * 2 * m for i, q in enumerate(out)]),
            np.concatenate([q.P[:, [0, 1]] + [0, 0] for q in out]),
            mat,
        )
    ]


def dish(c, r, bulb="light_head", ax=(0, 0, 1)):
    """Round reflector with its chrome ring."""
    n = 28 if LEVEL[0] == 0 else 12
    res = lathe(
        [(r + 0.007, -0.012), (r + 0.007, 0.002, 0.002), (r, 0.003, 0.002), (r - 0.003, -0.006)], "chrome", axis=ax, c=c, n=n
    ) + lathe(
        [(r - 0.003, -0.006), (r * 0.86, -0.022), (r * 0.60, -0.038), (r * 0.3, -0.046), (0.010, -0.049)], "reflector", axis=ax, c=c, n=n
    )
    return res + lathe([(0.0095, -0.050), (0.0095, -0.026, 0.005), (0, -0.021)], bulb, axis=ax, c=c, n=10)


# ------------------------------------------------------------------ wheels
def steel_wheel(R=0.278, W=0.145, rim=0.168, cap="plastic_grey", x=0.68, z=1.0, mat="rim_silver"):
    """Pressed steel disc with round holes and a plain cap."""
    keep = LEVEL[0]
    LEVEL[0] = max(1, keep)
    t = wheels.tyre(R, W, rim, 40)
    LEVEL[0] = keep
    n = {0: 40, 1: 24, 2: 14}[keep]
    w = W * 0.42
    rimp = [
        (rim + 0.004, w),
        (rim - 0.002, w + 0.004, 0.003),
        (rim - 0.010, w, 0.004),
        (rim - 0.014, w - 0.030, 0.008),
        (rim - 0.024, w - 0.040, 0.008),
        (rim - 0.030, w - 0.040),
    ]
    res = lathe(rimp[::-1], mat, n=n)
    r1, r2 = rim - 0.028, 0.062
    hs = []
    if keep == 0:
        for i in range(12):
            a = 2 * math.pi * i / 12
            hs.append(ellipse(math.cos(a) * 0.116, math.sin(a) * 0.116, 0.0125, n=10))
    lp = ellipse(0, 0, r1 + 0.002, n=n)
    res += extrude(lp, w - 0.046, w - 0.038, mat, holes=hs, r=0.0015, caps=(False, True))
    if hs:
        res += lathe([(0.140, w - 0.06), (0.09, w - 0.06)][::-1], "black_hole", n=16)
    res += lathe(
        [
            (0.088, w - 0.040),
            (0.082, w - 0.026, 0.008),
            (0.062, w - 0.018, 0.006),
            (0.050, w - 0.020),
        ],
        mat,
        n=n,
    )
    res += lathe([(0.056, w - 0.022), (0.054, w - 0.006, 0.006), (0.030, w + 0.002, 0.02), (0, w + 0.003)], cap, n=n)
    if keep == 0:
        for i in range(4):
            a = 2 * math.pi * (i + 0.5) / 4
            res += bolt((w - 0.020, math.cos(a) * 0.068, math.sin(a) * 0.068), (1, 0, 0), "metal_dark", r=0.0085, h=0.010, washer=False)
    res += lathe([(rim, -w), (rim - 0.02, -w * 0.8), (rim - 0.02, w - 0.03)], "metal_dark", n=max(12, n // 2))
    return [c.xf(None, (0, 0, 0)) for c in t + res]


# ------------------------------------------------------------------ the Panda
def panda():
    res = {}
    from collections import defaultdict

    res = defaultdict(list)
    yB = 0.968  # belt
    taper = [
        (1.75, 0.885),
        (1.62, 0.905),
        (1.30, 0.955),
        (0.95, 0.985),
        (0.55, 1.0),
        (-0.4, 1.0),
        (-1.0, 0.990),
        (-1.35, 0.968),
        (-1.62, 0.935),
        (-1.75, 0.925),
    ]
    WB = [
        (0.18, 0.700),
        (0.26, 0.722),
        (0.36, 0.736),
        (0.50, 0.742),
        (0.64, 0.741),
        (0.70, 0.733),
        (0.80, 0.720),
        (0.90, 0.702),
        (0.968, 0.684),
    ]
    WG = [(0.968, 0.684), (1.05, 0.672), (1.2, 0.646), (1.3, 0.626), (1.388, 0.604)]
    zf = lambda y: soft([(0.18, 1.60), (0.36, 1.635), (0.60, 1.652), (0.70, 1.642), (0.80, 1.622), (0.97, 1.58)], y)
    zr = lambda y: soft([(0.18, -1.58), (0.36, -1.60), (0.65, -1.622), (0.85, -1.625), (0.93, -1.617), (0.97, -1.600)], y)
    sz = list(np.linspace(1.4, -1.4, 9))
    con = lambda c: lambda y: c
    B = Shell(
        [0.18, 0.26, 0.36, 0.50, 0.60, 0.68, 0.76, 0.84, 0.92, 0.968],
        zf,
        zr,
        lambda y: soft(WB, y),
        sz,
        taper,
        con(0.05),
        con(0.055),
        con(0.030),
        con(0.022),
        0.905,
        0.930,
    )

    def press(P, u, v):
        """Pressed lines of the sheet: they are what makes a flat door look like steel."""
        y, z = P[..., 1], P[..., 2]
        g = lambda c, w: np.exp(-(((y - c) / w) ** 2))
        s = lambda c, w: 1 / (1 + np.exp(-(y - c) / w))
        on = np.clip((z + 1.50) / 0.04, 0, 1) * np.clip((1.50 - z) / 0.04, 0, 1)
        return on * (
            0.0045 * (s(0.612, 0.003) - s(0.655, 0.003)) * np.clip((z + 0.80) / 0.12, 0, 1) * np.clip((0.76 - z) / 0.10, 0, 1)
            - 0.0030 * g(0.905, 0.006)
            + 0.0028 * (1 - s(0.500, 0.003))
        )

    B = B.displaced(press) if LEVEL[0] == 0 else B
    S = B.S
    HL = [(0.66, 0.8725), (0.85, 0.8600), (1.10, 0.8390), (1.35, 0.8150), (1.52, 0.7985), (1.60, 0.7900)]  # hood line seen from the side
    fa = path2(
        [(1.335, 0.365), (1.315, 0.470), (1.285, 0.560), (1.225, 0.626), (1.15, 0.640)],
        [(1.15, 0.640), (1.0, 0.640)],
        [(1.0, 0.640), (0.925, 0.628), (0.862, 0.575), (0.815, 0.475), (0.795, 0.365)],
        r=0,
        closed=False,
    )
    ra = path2(
        [(-0.800, 0.365), (-0.828, 0.490), (-0.875, 0.580), (-0.945, 0.628), (-1.02, 0.640)],
        [(-1.02, 0.640), (-1.18, 0.640)],
        [(-1.18, 0.640), (-1.262, 0.622), (-1.33, 0.560), (-1.365, 0.470), (-1.385, 0.365)],
        r=0,
        closed=False,
    )
    lampz, lampx = -1.545, 0.572
    # front wing: up the door gap, along the bonnet, down behind the indicator, over the arch
    fz = lambda pts: B.side(pts)
    hl = curve(HL, 60)
    hl = hl[hl[:, 0] < 1.535]
    fend = chain(
        fz(run((0.617, 0.365), (0.617, 0.950))),
        fz(run((0.617, 0.950), (0.665, 0.930), 6)),
        fz(run((0.665, 0.930), (0.735, 0.8685), 10)),
        fz(hl[hl[:, 0] > 0.735]),
        fz(run((1.535, 0.797), (1.535, 0.604), 12)),
        fz(run((1.535, 0.604), (1.297, 0.604), 12)),
        fz(fa[(fa[:, 1] < 0.604) | (fa[:, 0] < 1.25)]),
        fz(run((0.795, 0.365), (0.617, 0.365), 10)),
    )
    door = chain(
        fz(run((-0.437, 0.365), (0.617, 0.365), 50)),
        fz(run((0.617, 0.365), (0.617, 0.966), 30)),
        fz(run((0.617, 0.966), (-0.437, 0.966), 50)),
        fz(run((-0.437, 0.966), (-0.437, 0.365), 30)),
    )
    guard = path2([(-0.702, 0.365), (-0.722, 0.470), (-0.768, 0.570), (-0.850, 0.625), (-0.945, 0.6385)], r=0, closed=False)
    bx = B.back(run((lampx, 0.966), (lampx, 0.936), 6))
    low = B.side([(lampz, 0.936), (lampz, 0.672)])
    quarter = chain(
        fz(run((-0.437, 0.365), (-0.437, 0.966), 30)),
        run(fz([(-0.437, 0.966)])[0], bx[0], 60),
        bx,
        run(bx[-1], low[0], 20),
        fz(run((lampz, 0.936), (lampz, 0.672), 12)),
        fz(run((lampz, 0.672), (-1.225, 0.672), 14)),
        fz(ra[(ra[:, 0] > -1.232) & (ra[:, 0] < -0.945)][::-1]),
        fz(guard[::-1]),
        fz(run((-0.702, 0.365), (-0.437, 0.365), 12)),
    )
    k = dict(gap=0.0025, r=0.001, depth=0.022, a=6, hmax=0.16, ds=0.045, crease=True, flange_mat="black_hole")
    dcor = [(c, 0.006) for c in fz([(-0.437, 0.365), (0.617, 0.365)])]
    fuel = fz(ellipse(-0.842, 0.735, 0.046, n=24))
    if LEVEL[0] < 2:
        res["paint"] += (
            both(panel(S, fend, "paint", **k))
            + both(panel(S, smooth_corners(S, door, dcor), "paint", **k))
            + both(panel(S, quarter, "paint", **k))
        )
    else:
        res["paint"] += both(panel(S, fend, "paint", **k)) + both(panel(S, door, "paint", **k)) + both(panel(S, quarter, "paint", **k))
    gate = chain(
        run((1, B.back([(0, 0.676)])[0][1]), B.back([(lampx, 0.676)])[0], 24),
        B.back(run((lampx, 0.676), (lampx, 0.966), 16)),
        run(B.back([(lampx, 0.966)])[0], (1, B.back([(0, 0.966)])[0][1]), 24),
        run((1, B.back([(0, 0.966)])[0][1]), (1, B.back([(0, 0.676)])[0][1]), 10),
    )
    res["paint"] += both(panel(S, gate, "paint", center=True, **k))
    # black sill and the stone guard in front of the rear wheel
    T = S.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.003))
    sill = chain(
        fz(run((-0.812, 0.262), (0.782, 0.262), 40)),
        fz(run((0.782, 0.262), (0.797, 0.362), 6)),
        fz(run((0.797, 0.362), (-0.702, 0.362), 40)),
        fz(guard[::1]),
        fz(ra[(ra[:, 0] > -0.945)][::-1]),
    )
    res["black"] += both(panel(T, sill, "plastic_black", gap=0, r=0.004, depth=0.03, a=9, hmax=0.16, ds=0.05))

    # lamps
    def band(y0, y1):  # tail lamp slice wrapping the corner
        i, o = B.back([(lampx, y0), (lampx, y1)]), B.side([(lampz, y0), (lampz, y1)])
        return chain(run(i[0], o[0], 20), run(o[0], o[1], 6), run(o[1], i[1], 20), run(i[1], i[0], 6))

    for y0, y1, lens, bowl in (
        (0.866, 0.934, "glass_red", "reflector_red"),
        (0.806, 0.866, "glass_red", "reflector_red"),
        (0.756, 0.806, "glass_orange", "reflector_orange"),
        (0.680, 0.756, "glass_red", "reflector_red"),
    ):
        i, o = B.back([(lampx, y0), (lampx, y1)]), B.side([(lampz, y0), (lampz, y1)])
        res["lamps"] += both(panel(S, band(y0, y1), lens, gap=0.0012, r=0.0015, depth=0.008, a=9, hmax=0.08, ds=0.05)) + (
            both(ribs(S, (i[1], o[1], o[0], i[0]), 0.013, bowl)) if LEVEL[0] < 2 else []
        )
    yl, yh = 0.610, 0.786
    e0, e1 = B.front([(0.607, yl), (0.607, yh)])
    o0, o1 = B.side([(1.538, yl), (1.538, yh)])
    light(
        res,
        S,
        chain(run(e0, o0, 20), run(o0, o1, 8), run(o1, e1, 20), run(e1, e0, 8)),
        "glass_orange",
        depth=0.03,
        bowl="reflector_orange",
        group="lamps",
    )
    hl2 = B.front(poly_r([(0.378, yl, 0.012), (0.602, yl, 0.010), (0.602, yh - 0.004, 0.010), (0.378, yh - 0.004, 0.012)]))
    light(res, S, hl2, "glass_clear", depth=0.075, group="lamps", flutes=22)
    if LEVEL[0] == 0:  # moulded ribs of the glass, bulb and its shade
        for x in np.linspace(0.395, 0.585, 12):
            q = B.front(run((x, yl + 0.012), (x, yh - 0.018), 5))
            P, N, *_ = S.frame(q[:, 0], q[:, 1])
            res["lamps"] += both(tube(P + N * 0.0002, 0.0011, "glass_clear", n=4, caps=False))
        res["lamps"] += both(lathe([(0.016, 0), (0.016, 0.020, 0.006), (0, 0.026)], "light_head", axis="z", c=(0.49, 0.700, 1.565), n=14))
    # black grille: a flat field with slats, nothing on it
    gl = B.front([(0, yl)])[0], B.front([(0.370, yl), (0.370, yh - 0.004), (0, yh - 0.004)])
    lp = chain(run(gl[0], gl[1][0], 14), run(gl[1][0], gl[1][1], 8), run(gl[1][1], gl[1][2], 14), run(gl[1][2], gl[0], 8))
    G_ = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.022))
    res["black"] += both(panel(G_, lp, "plastic_black", center=True, gap=0, rim=False, a=14, hmax=0.2))
    for y in np.linspace(yl + 0.012, yh - 0.016, 7) if LEVEL[0] == 0 else np.linspace(yl + 0.02, yh - 0.02, 3):
        q = B.front(run((0, y), (0.370, y), 8))
        P, N, *_ = S.frame(q[:, 0], q[:, 1])
        P = P + N * -0.006
        hh = 0.0055 if LEVEL[0] == 0 else 0.013
        X = np.stack([P + [0, hh, -0.014], P + [0, hh, 0], P + [0, -hh, 0.002], P + [0, -hh, -0.014]], 1)
        Nn = np.stack([np.tile([0, 1.0, 0], (8, 1)), unit(N + [0, 0.8, 0]), unit(N + [0, -0.8, 0]), np.tile([0, -1.0, 0], (8, 1))], 1)
        res["black"] += both([quads(X, Nn, "plastic_black")])
    edge_ = tube([(0.374, yl, zf(yl) - 0.012), (0.374, yh, zf(yh) - 0.012)], 0.005, "plastic_black", n=6, smooth=False)
    res["black"] += both(edge_)

    # bonnet: clamshell with a flat field between two soft shoulders
    st = []
    xs_at = lambda z: float(
        np.max(
            np.interp(
                z, *A(sorted([(p[2], p[0]) for p in S(np.linspace(B.ua, B.ub, 200), np.full(200, float(B.side([(1.2, 0.83)])[0][1])))])).T
            )
        )
    )
    for z, yc in (
        (0.735, 0.930),
        (0.90, 0.921),
        (1.10, 0.904),
        (1.30, 0.882),
        (1.46, 0.860),
        (1.555, 0.839),
        (1.600, 0.822),
        (1.622, 0.803),
        (1.632, 0.790),
    ):
        yl_ = float(lerp(HL + [(1.64, 0.7875)], z))
        q = B.side([(min(z, 1.50), yl_)])[0]
        xs = float(S(q[0], q[1])[0]) * (1 if z <= 1.5 else 1 - (z - 1.5) * 0.20)
        bow = 0.030 * np.clip((z - 1.40) / 0.2, 0, 1)
        sh = yc - yl_
        zz = lambda x: z - bow * (x / 0.66) ** 2
        st.append(
            [
                (0, yc, z),
                (0.34, yc - 0.001, zz(0.34)),
                (0.52, yc - 0.004, zz(0.52)),
                (0.592, yc - 0.010 - sh * 0.06, zz(0.59), 0.016),
                (xs - 0.012, yl_ + sh * 0.30, zz(0.66)),
                (xs - 0.001, yl_ + 0.003, zz(0.66)),
            ]
        )
    H = loft(st, out=(0, 1, 0), sym=(True, False))
    res["paint"] += both(
        panel(
            H,
            A(
                [(0, v) for v in np.linspace(0, 1, 40)]
                + [(u, 1) for u in np.linspace(0, 1, 24)[1:]]
                + [(1, v) for v in np.linspace(1, 0, 40)[1:]]
                + [(u, 0) for u in np.linspace(1, 0, 24)[1:-1]]
            ),
            "paint",
            center=True,
            gap=0.003,
            r=0.003,
            depth=0.014,
            a=5,
            hmax=0.16,
            ds=0.06,
        )
    )

    # glasshouse
    gf = lambda y: soft([(0.968, 0.700), (1.10, 0.568), (1.25, 0.410), (1.388, 0.262)], y)
    gr = lambda y: soft([(0.968, -1.600), (1.10, -1.508), (1.25, -1.398), (1.388, -1.292)], y)
    G = Shell(
        [0.966, 1.05, 1.14, 1.23, 1.32, 1.388],
        gf,
        gr,
        lambda y: soft(WG, y),
        sz,
        [(1.75, 0.96), (0.62, 0.985), (0.45, 0.998), (-0.4, 1.0), (-1.0, 0.990), (-1.35, 0.968), (-1.62, 0.935)],
        con(0.050),
        con(0.060),
        lambda y: 0.085,
        lambda y: 0.040,
        0.945,
        0.930,
    )
    g = G.S
    top = 1.387
    side = G.side
    pil = A(
        [(0.612, 0.967), (0.500, 1.075), (0.385, 1.185), (0.280, 1.285), (0.205, 1.345), (0.135, 1.374)]
    )  # door frame along the windscreen pillar
    win_f = path2(
        [(-0.372, 0.984), (0.462, 0.984)],
        [(0.462, 0.984), (0.470, 1.040), (0.420, 1.105)],
        [(0.420, 1.105), (0.330, 1.198), (0.215, 1.305)],
        [(0.215, 1.305), (0.140, 1.350), (0.030, 1.362)],
        [(0.030, 1.362), (-0.372, 1.366)],
        [(-0.372, 1.366), (-0.372, 0.984)],
        r=0.030,
    )
    win_r = path2(
        [(-0.482, 0.984), (-1.180, 0.984)],
        [(-1.180, 0.984), (-1.205, 1.03), (-1.178, 1.105)],
        [(-1.178, 1.105), (-1.130, 1.215), (-1.070, 1.330)],
        [(-1.070, 1.330), (-1.030, 1.366)],
        [(-1.030, 1.366), (-0.482, 1.366)],
        [(-0.482, 1.366), (-0.482, 0.984)],
        r=0.030,
    )
    ws_x, ws_b, ws_t = lambda y: np.interp(y, [0.97, 1.36], [0.602, 0.540]), 0.972, 1.352
    hx = lambda y: np.interp(y, [0.968, 1.388], [0.572, 0.518])
    kg = dict(gap=0.0025, r=0.001, depth=0.030, a=6, hmax=0.16, ds=0.045, crease=True, flange_mat="black_hole")
    B0 = lambda z: side([(z, 0.967)])[0]
    T0 = lambda z: side([(z, top)])[0]
    # frame of the windscreen: pillar and header in one piece, open at the bottom where the black cowl is
    inner = G.front([(ws_x(y), y) for y in np.linspace(0.967, ws_t - 0.035, 16)])
    arc = G.front(
        [(ws_x(ws_t) - 0.035 + 0.035 * math.cos(t), ws_t - 0.035 + 0.035 * math.sin(t)) for t in np.linspace(0.1, math.pi / 2, 7)]
    )
    hd = run(arc[-1], (0, G.front([(0, ws_t)])[0][1]), 16)
    pu = side(curve([tuple(p) for p in pil], 40))
    roof_f = run((0, 1.0), T0(0.05), 40)
    frame = chain(
        inner,
        arc,
        hd,
        roof_f,
        run(T0(0.05), side([(0.05, 1.3745)])[0], 3),
        run(side([(0.05, 1.3745)])[0], pu[-1], 4),
        pu[::-1],
        run(pu[0], inner[0], 6),
    )
    res["paint"] += both(panel(g, frame, "paint", center=True, **kg))
    # door frame and rear side in one skin each, holes for the windows
    dfr = chain(
        run(B0(-0.437), pu[0], 40), pu, run(pu[-1], side([(-0.437, 1.3745)])[0], 24), run(side([(-0.437, 1.3745)])[0], B0(-0.437), 16)
    )
    dil = lambda w, d: offset(w, d)
    res["paint"] += both(panel(g, dfr, "paint", holes=[side(dil(win_f, 0.009))], hole_gap=0, **kg))
    hb, ht = G.back([(hx(0.967), 0.967)])[0], G.back([(hx(top), top)])[0]
    rs = chain(
        run(B0(-0.437), side([(-0.437, 1.3745)])[0], 16),
        run(side([(-0.437, 1.3745)])[0], side([(0.05, 1.3745)])[0], 14),
        run(side([(0.05, 1.3745)])[0], T0(0.05), 3),
        run(T0(0.05), ht, 60),
        G.back([(hx(y), y) for y in np.linspace(top, 0.967, 24)]),
        run(hb, B0(-0.437), 60),
    )
    res["paint"] += both(panel(g, rs, "paint", holes=[side(dil(win_r, 0.009))], hole_gap=0, **kg))
    # tailgate frame
    rx, rb, rt = lambda y: np.interp(y, [1.04, 1.36], [0.512, 0.472]), 1.030, 1.352
    rw = lambda d: [(x * s, y) for x, y, s in []]

    def rear_win(d):
        o = poly_r([(-rx(rb) - d, rb - d, 0.035), (rx(rb) + d, rb - d, 0.035), (rx(rt) + d, rt + d, 0.035), (-rx(rt) - d, rt + d, 0.035)])
        h = half(o)
        h = h if h[0, 1] < h[-1, 1] else h[::-1]
        q = G.back(h)
        q[0, 0] = q[-1, 0] = 1
        return q

    q = rear_win(0.009)
    hatch = chain(
        run((1, G.back([(0, 0.967)])[0][1]), hb, 30),
        G.back([(hx(y), y) for y in np.linspace(0.967, top, 24)]),
        run(ht, (1, 1), 30),
        run((1, 1), q[-1], 4),
        q[::-1],
        run(q[0], (1, G.back([(0, 0.967)])[0][1]), 4),
    )
    res["paint"] += both(panel(g, hatch, "paint", center=True, **kg))
    # glass and its rubber
    gin = g.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.007))
    gl_ = dict(gap=0, r=0.001, depth=0.004, a=8, hmax=0.25, ds=0.06)
    for w in (win_f, win_r):
        res["black"] += both(
            panel(
                g.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0015)),
                side(dil(w, 0.010)),
                "rubber",
                holes=[side(dil(w, -0.006))],
                gap=0,
                r=0.003,
                depth=0.012,
                a=9,
                hmax=0.3,
                ds=0.06,
            )
        )
        res["glass"] += both(panel(gin, side(w), "glass_side", **gl_))
    ring = g.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0015))

    def open_ring(o, i):  # C-shaped seal meeting the mirror plane at both ends
        return chain(o, i[::-1])

    res["black"] += both(
        panel(
            ring, open_ring(rear_win(0.021), rear_win(-0.010)), "rubber", center=True, gap=0, r=0.003, depth=0.012, a=9, hmax=0.3, ds=0.06
        )
    )
    res["glass_rear"] += both(panel(gin, rear_win(0), "glass_smoke", center=True, **gl_))

    def screen(d):
        o = poly_r(
            [
                (-ws_x(ws_b) - d, ws_b - d, 0.02),
                (ws_x(ws_b) + d, ws_b - d, 0.02),
                (ws_x(ws_t) + d, ws_t + d, 0.035),
                (-ws_x(ws_t) - d, ws_t + d, 0.035),
            ]
        )
        h = half(o)
        h = h if h[0, 1] < h[-1, 1] else h[::-1]
        q = G.front(h)
        q[0, 0] = q[-1, 0] = 0
        return q

    res["black"] += both(
        panel(ring, open_ring(screen(0.004), screen(-0.016)), "rubber", center=True, gap=0, r=0.003, depth=0.012, a=9, hmax=0.3, ds=0.06)
    )
    res["glass"] += both(panel(gin, screen(-0.004), "glass_clear", center=True, **gl_))
    # a hand written card behind the rear window, its own node so the game can take it off
    X = np.stack(np.meshgrid(np.linspace(-0.02, 0.36, 7), np.linspace(1.055, 1.265, 5), indexing="ij"), -1)
    q = G.back(X.reshape(-1, 2) @ A([[1, 0.035], [-0.035, 1]]) + [0.035, 0])
    P, N, *_ = g.frame(q[:, 0], q[:, 1])
    P = (P - N * 0.020).reshape(7, 5, 3)
    uv = np.stack(np.meshgrid(np.linspace(1, 0, 7), np.linspace(0, 1, 5), indexing="ij"), -1)
    res["sign_for_sale"] += [
        quads(P, N.reshape(7, 5, 3), "sign_card", uv),
        quads(P - N.reshape(7, 5, 3) * 0.002, -N.reshape(7, 5, 3), "trim_light"),
    ]
    # roof: the top plan drawn in towards the middle, with a gutter along the sides
    u = np.linspace(0, 1, 61)
    rim_ = g(u, np.ones(61))
    mid = -0.52 + (rim_[:, 2] + 0.52) * 0.55
    st = []
    for k_, dy in ((0, 0), (0.022, 0.0095), (0.045, 0.0125), (0.075, 0.0165), (0.16, 0.0235), (0.42, 0.029), (0.75, 0.031), (1.0, 0.0315)):
        st.append([(p[0] * (1 - k_), p[1] + dy, p[2] + (m - p[2]) * k_) for p, m in zip(rim_, mid)])
    R = loft(st, out=(0, 1, 0), sym=(True, True))
    c = grid(R, "paint", a=8, hmax=0.16)
    flat = c.P[:, 1] > top + 0.0295
    c.N[flat] = (0, 1, 0)
    res["paint"] += both([c])
    if LEVEL[0] < 2:
        q = np.linspace(G.ua + 0.012, G.ub - 0.012, 40)
        P = R(q, np.full(40, 0.075))
        res["black"] += both(tube(P + [0, 0.0015, 0], 0.0042, "rubber", n=6, a=8))

    # bumpers
    def bumper(front):
        sg = 1 if front else -1
        st = []
        rows = (
            (
                (0.232, 1.600, 0.640),
                (0.262, 1.652, 0.672),
                (0.310, 1.676, 0.690),
                (0.430, 1.694, 0.702),
                (0.550, 1.690, 0.706),
                (0.590, 1.682, 0.706),
                (0.600, 1.670, 0.700),
                (0.603, 1.630, 0.680),
            )
            if front
            else (
                (0.352, 1.600, 0.660),
                (0.385, 1.660, 0.702),
                (0.430, 1.690, 0.722),
                (0.520, 1.704, 0.738),
                (0.630, 1.704, 0.744),
                (0.655, 1.698, 0.744),
                (0.667, 1.684, 0.738),
                (0.670, 1.620, 0.715),
            )
        )
        for y, z, w in rows:
            e = 1.24 if front else 1.22
            st.append(
                [
                    (0, y, sg * z),
                    (0.36, y, sg * (z - 0.006)),
                    (w - 0.075, y, sg * (z - 0.028), 0.03),
                    (w - 0.004, y, sg * (z - 0.105), 0.035),
                    (w + 0.016, y, sg * (z - 0.26)),
                    (w + 0.030 - (0 if front else 0.012), y, sg * e),
                ]
            )
        C = loft(st, out=(0, 0, sg), sym=(True, False))
        cut = fa if front else ra
        pts = cut[(cut[:, 1] < (0.600 if front else 0.665)) & ((cut[:, 0] > 1.2) if front else (cut[:, 0] < -1.2))]
        pts = pts if pts[0, 1] < pts[-1, 1] else pts[::-1]
        up = 0.985
        cu = C.inv(pts, "zy", hint=(0.45, 1, 0, up))
        lp = chain(run((0, 0), (cu[0, 0], 0), 24), cu, run((cu[-1, 0], 1), (0, 1), 24), run((0, 1), (0, 0), 10))
        res["black"] += both(panel(C, lp, "plastic_black", center=True, gap=0, r=0.002, depth=0.02, a=7, hmax=0.14, ds=0.05, crease=True))
        return C

    Cf, Cr = bumper(True), bumper(False)
    # plates: white, blue bands, no writing
    for y, z, w, h, n in ((0.375, 1.699, 0.185, 0.056, (0, 0.02, 1)), (0.545, -1.712, 0.260, 0.056, (0, 0.04, -1))):
        Rn = aim(unit(A(n)))
        res["black"] += xf(
            extrude(
                poly_r(
                    [
                        (-w - 0.008, -h - 0.008, 0.008),
                        (w + 0.008, -h - 0.008, 0.008),
                        (w + 0.008, h + 0.008, 0.008),
                        (-w - 0.008, h + 0.008, 0.008),
                    ]
                ),
                -0.020,
                0.001,
                "plastic_black",
                r=0.002,
                axis="z",
            ),
            Rn,
            (0, y, z),
        )
        res["plate"] += xf(
            extrude(poly_r([(-w, -h, 0.006), (w, -h, 0.006), (w, h, 0.006), (-w, h, 0.006)]), 0.001, 0.003, "plate", r=0.0006, axis="z"),
            Rn,
            (0, y, z),
        )
        for s in (-1, 1):
            res["plate"] += xf(
                extrude(
                    poly_r(
                        [
                            (s * (w - 0.002), -h + 0.002, 0.004),
                            (s * (w - 0.002), h - 0.002, 0.004),
                            (s * (w - 0.036), h - 0.002),
                            (s * (w - 0.036), -h + 0.002),
                        ]
                    ),
                    0.003,
                    0.0032,
                    "plate_blue",
                    r=0,
                    axis="z",
                    caps=(False, True),
                ),
                Rn,
                (0, y, z),
            )
    if LEVEL[0] < 2:  # slots under the front plate line
        for x in (0.055, 0.165, 0.275):
            res["black"] += both(box((0.088, 0.020, 0.006), "black_hole", r=0.002, t=(x, 0.490, 1.6925 - x * 0.012))) + both(
                box((0.088, 0.020, 0.006), "black_hole", r=0.002, t=(x, 0.455, 1.6945 - x * 0.012))
            )

    # cowl, wipers, vents at the foot of the pillars
    st = [
        [
            (0, y, z),
            (0.30, y - 0.001, z - 0.012),
            (0.52, y - 0.004, z - 0.038),
            (0.650, y - 0.010, z - 0.085),
            (0.676, y - 0.030, z - 0.110),
        ]
        for y, z in ((0.972, 0.690), (0.958, 0.715), (0.934, 0.735), (0.900, 0.752))
    ]
    res["black"] += both([grid(loft(st, out=(0, 1, 0.5), sym=(True, False)), "plastic_black", a=12, hmax=0.2)])
    if LEVEL[0] < 2:
        for x0, x1 in ((-0.10, 0.42), (0.44, 0.02 - 0.10)):
            pv = A([x0 if x1 > 0 else -0.44, 0.964, 0.742])
            a_ = G.front([(abs(x0 + (x1 - x0) * 0.15) + 1e-6, 1.0), (abs(x1), 1.045)]) if False else None
        for px, tip, bl in (
            (-0.02, (0.36, 1.030), (0.10, 0.985, 0.56, 1.010)),
            (-0.46, (-0.12, 1.035), (-0.42, 0.985, 0.02 - 0.06, 1.014)),
        ):
            f3 = lambda x, y: (lambda P: A([x, y, P[0, 2] + 0.010]))(g(*G.front([(abs(x) + 1e-6, y)]).T))
            p0 = A([px, 0.962, 0.738])
            t = f3(*tip)
            res["black"] += tube(
                [p0, p0 + [0, 0.012, 0.004], (p0 + t) / 2 + [0, 0.008, 0.012], t + [0, 0, 0.006]], 0.0055, "metal_dark", n=6
            ) + lathe([(0.011, 0), (0.010, 0.014, 0.004), (0, 0.016)], "metal_dark", axis="y", c=p0 - [0, 0.004, 0], n=10)
            res["black"] += tube(
                [f3(x, y) - [0, 0, 0.003] for x, y in zip(np.linspace(bl[0], bl[2], 7), np.linspace(bl[1], bl[3], 7))],
                0.0042,
                "rubber",
                n=5,
            )
    vent = fz(
        path2(
            [(0.632, 0.940), (0.632, 0.872)],
            [(0.632, 0.872), (0.742, 0.8645)],
            [(0.742, 0.8645), (0.690, 0.912), (0.660, 0.936)],
            [(0.660, 0.936), (0.632, 0.940)],
            r=0.004,
        )
    )
    res["black"] += both(
        panel(S.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.003)), vent, "plastic_black", gap=0, r=0.002, depth=0.006, a=10, hmax=0.2)
    )

    # mirrors on their black triangles, handles, fuel cap, side repeaters, locks
    tri = side(path2([(0.470, 0.978), (0.585, 0.978)], [(0.585, 0.978), (0.470, 1.090)], [(0.470, 1.090), (0.470, 0.978)], r=0.006))
    res["black"] += both(panel(ring, tri, "plastic_black", gap=0, r=0.002, depth=0.012, a=10, hmax=0.2))
    c = A([0.765, 1.010, 0.478])
    hd_ = poly_r([(-0.075, -0.050, 0.022), (0.070, -0.046, 0.022), (0.078, 0.040, 0.022), (-0.068, 0.046, 0.022)])
    Rm = rot("y", 180 - 12)
    m = extrude(hd_, -0.050, 0, "plastic_black", r=0.004, r0=0.030, axis="z") + extrude(
        offset(hd_, -0.007), 0, 0.0006, "mirror", r=0, axis="z", caps=(False, True)
    )
    res["black"] += both(xf(m, Rm, c))
    res["black"] += both(tube([(0.668, 1.000, 0.515), (0.700, 1.002, 0.510), (0.735, 1.006, 0.505)], 0.014, "plastic_black", n=8, ry=0.7))
    p, n, *_ = S.frame(*fz([(-0.375, 0.868)]).T)
    Rh = aim(n[0], up=(0, 1, 0))
    res["black"] += (
        both(
            xf(
                extrude(
                    poly_r([(-0.050, -0.019, 0.012), (0.050, -0.019, 0.012), (0.050, 0.019, 0.012), (-0.050, 0.019, 0.012)]),
                    -0.002,
                    0.004,
                    "plastic_black",
                    r=0.0025,
                    axis="z",
                ),
                Rh,
                p[0],
            )
        )
        + both(
            xf(
                extrude(
                    poly_r([(-0.040, -0.004, 0.004), (0.022, -0.004, 0.004), (0.022, 0.013, 0.004), (-0.040, 0.013, 0.004)]),
                    0.004,
                    0.013,
                    "plastic_black",
                    r=0.003,
                    axis="z",
                ),
                Rh,
                p[0],
            )
        )
        + both(
            xf(
                lathe([(0.008, 0.004), (0.008, 0.0065, 0.001), (0, 0.0065)], "metal_brushed", axis="z", n=12),
                Rh,
                p[0] + Rh @ A([0.035, 0, 0]),
            )
        )
    )
    p, n, *_ = S.frame(*fz([(-0.842, 0.735)]).T)
    res["black"] += xf(
        lathe(
            [
                (0.048, -0.002),
                (0.048, 0.003, 0.0015),
                (0.043, 0.0035),
                (0.041, 0.001),
                (0.034, 0.001),
                (0.032, 0.014, 0.004),
                (0.012, 0.015),
                (0.011, 0.012),
                (0, 0.012),
            ],
            "plastic_black",
            axis="z",
            n=26,
        ),
        aim(-n[0] * [1, -1, -1], up=(0, 1, 0)),
        p[0] * [-1, 1, 1],
    )
    p, n, *_ = S.frame(*fz([(0.835, 0.722)]).T)
    res["lamps"] += both(
        xf(
            lathe([(0.019, 0), (0.018, 0.008, 0.004), (0, 0.012)], "glass_orange", axis="z", n=16),
            aim(n[0], up=(0, 1, 0)) @ np.diag([1.25, 1, 1]),
            p[0],
        )
    )
    p = S.frame(*B.back([(0.0, 0.742)]).T)[0][0]
    res["black"] += lathe(
        [(0.017, 0), (0.017, 0.010, 0.003), (0.008, 0.011), (0.008, 0.008), (0, 0.008)], "plastic_black", axis=(0, 0, -1), c=p, n=16
    )

    # the wiper asleep on the rear window, and the recess where four fingers open the hatch, with its two small lamps for the plate
    if LEVEL[0] < 2:
        rp = lambda x, y, d: (lambda q_: g(*q_)[0] + g.frame(*q_)[1][0] * d)(G.back([(abs(x) + 1e-6, y)]).T) * [1 if x >= 0 else -1, 1, 1]
        res["black"] += tube(
            [rp(-0.02, rb - 0.034, 0.004), rp(-0.02, rb - 0.032, 0.022), rp(-0.05, rb + 0.010, 0.020), rp(-0.20, rb + 0.030, 0.015)],
            0.0062,
            "plastic_black",
            n=6,
        ) + tube([rp(x, rb + 0.022 + 0.035 * (x + 0.40), 0.0085) for x in np.linspace(-0.40, -0.02, 8)], 0.0050, "rubber", n=5)
        p_, n_, *_ = S.frame(*B.back([(1e-6, 0.826)]).T)
        p_, n_ = p_[0] * [0, 1, 1], n_[0] * [0, 1, 1]
        Rk = aim(unit(n_), up=(0, 1, 0))
        box_ = lambda w_, h_, r_, y_=0.0: poly_r([(-w_, y_ - h_, r_), (w_, y_ - h_, r_), (w_, y_ + h_, r_), (-w_, y_ + h_, r_)])
        res["black"] += (
            xf(
                extrude(
                    box_(0.128, 0.031, 0.010), -0.004, 0.009, "plastic_black", holes=[box_(0.112, 0.015, 0.006, -0.006)], r=0.003, axis="z"
                ),
                Rk,
                p_,
            )
            + xf(extrude(box_(0.114, 0.017, 0.006, -0.006), -0.003, 0.0008, "black_hole", r=0, axis="z", caps=(False, True)), Rk, p_)
            + xf(extrude(box_(0.108, 0.0045, 0.003, 0.007), 0.001, 0.012, "plastic_black", r=0.002, axis="z"), Rk, p_)
        )
    # inside: skins facing in, so the car is not hollow seen through its windows
    inn = dict(gap=0, rim=False, a=22, hmax=0.35, ds=0.12)

    def back_side(ch, mat):
        return [Chunk(c.P, -c.N, c.F, c.UV, mat) for c in ch]

    gi = g.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.028))
    bi = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.045))
    res["inside"] += (
        both(back_side(panel(gi, frame, "x", center=True, **inn), "trim_light"))
        + both(back_side(panel(gi, dfr, "x", holes=[side(dil(win_f, 0.009))], **inn), "trim_dark"))
        + both(back_side(panel(gi, rs, "x", holes=[side(dil(win_r, 0.009))], **inn), "trim_light"))
        + both(back_side(panel(gi, hatch, "x", center=True, **inn), "trim_light"))
    )
    res["inside"] += (
        both(back_side(panel(bi, door, "x", **inn), "trim_dark"))
        + both(
            back_side(
                panel(
                    bi,
                    chain(
                        fz(run((-0.437, 0.365), (-0.437, 0.966), 8)),
                        fz(run((-0.437, 0.966), (-1.52, 0.966), 20)),
                        fz(run((-1.52, 0.966), (-1.52, 0.66), 8)),
                        fz(run((-1.52, 0.66), (-0.437, 0.365), 12)),
                    ),
                    "x",
                    **inn,
                ),
                "trim_dark",
            )
        )
        + both(back_side(panel(bi, gate, "x", center=True, **inn), "trim_dark"))
    )
    res["inside"] += both(back_side([grid(R.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.022)), "x", a=25, hmax=0.4)], "trim_light"))
    cabin(res, dash_z=0.60, seat_z=-0.02, rear_z=-0.86, floor=0.265, width=0.655, belt=0.95)
    underbody(res, 1.075, -1.10, 0.278, 0.165, floor=0.235, front=1.55, rear=-1.55, half=0.66)
    # wheels
    res["wheel"] += steel_wheel(R=0.278, W=0.142, rim=0.170)
    # exhaust, tow eye, aerial
    res["black"] += tube([(-0.36, 0.235, -1.20), (-0.36, 0.240, -1.55), (-0.36, 0.238, -1.655)], 0.019, "metal_heat", n=10)
    res["black"] += tube(
        [(0.50, 1.398, 0.16), (0.505, 1.45, 0.10), (0.515, 1.60, -0.02), (0.523, 1.72, -0.115)],
        lambda t: 0.0035 - 0.002 * t,
        "metal_dark",
        n=5,
    ) + lathe([(0.014, 0), (0.010, 0.016, 0.005), (0, 0.018)], "plastic_black", axis="y", c=(0.50, 1.392, 0.162), n=10)
    META["car"] = dict(
        glass_rear=gin,
        half=(0.45,),
        wheels={"fl": (0.640, 0.278, 1.075), "fr": (-0.640, 0.278, 1.075), "rl": (0.640, 0.278, -1.10), "rr": (-0.640, 0.278, -1.10)},
    )
    return res


# ------------------------------------------------------------------ everything else that is parked in Rome
def cover_wheel(R, W, rim, holes=7, mat="rim_silver"):
    """Steel wheel under a plastic cover with cut-outs."""
    keep = LEVEL[0]
    LEVEL[0] = max(1, keep)
    res = wheels.tyre(R, W, rim, 40)
    LEVEL[0] = keep
    n = {0: 32, 1: 18, 2: 12}[keep]
    w = W * 0.42
    hs = []
    res += lathe(
        [(rim + 0.003, w), (rim - 0.003, w + 0.004, 0.003), (rim - 0.012, w - 0.004, 0.004), (rim - 0.018, w - 0.030)][::-1], mat, n=n
    )
    if keep < 2:
        for i in range(holes):
            a = 2 * math.pi * i / holes
            q = poly_r([(0.074, -0.012, 0.008), (rim - 0.034, -0.034, 0.012), (rim - 0.034, 0.034, 0.012), (0.074, 0.012, 0.008)])
            c, s_ = math.cos(a), math.sin(a)
            hs.append(q @ A([[c, s_], [-s_, c]]))
    res += (
        extrude(ellipse(0, 0, rim - 0.010, n=n), w - 0.016, w - 0.006, mat, holes=hs, r=0.003, caps=(False, True))
        + lathe([(rim - 0.02, w - 0.04), (0, w - 0.04)], "black_hole", n=max(10, n // 2))
        + lathe([(0.034, w - 0.008), (0.032, w, 0.004), (0, w + 0.002)], mat, n=max(10, n // 2))
    )
    return res + lathe([(rim, -w), (rim - 0.02, -w * 0.8), (rim - 0.02, w - 0.045)], "metal_dark", n=max(10, n // 2))


def build_car(c):
    """Small cars and vans from a table. Lamps are given by four corners: inner top, outer top, outer bottom, inner bottom;
    inner ones seen from the front (x, y), outer ones from the side (z, y)."""
    from collections import defaultdict

    res = defaultdict(list)
    top, yB, ys, y0, R = c["top"], c["belt"], c["sill"], c["low"], c["R"]
    L = LEVEL[0]
    con = lambda v: v if callable(v) else (lambda y: v)
    tab = lambda t: lambda y: soft(t, y)
    zf, zr, gf, gr = map(tab, (c["nose"], c["back"], c["screen"], c["hatch"]))
    WB, WG = tab(c["wide"]), tab(c["cabin"])
    sz = list(np.linspace(1.4, -1.4, 9))
    nr = c.get("nr", 0.92)
    (zF, zR), Ra = c["axles"], c["arch"]
    low_, high = c["taper"], c["taper_g"]
    mixy = lambda y: (lambda t: t * t * (3 - 2 * t))(float(np.clip((y - yB + 0.14) / 0.40, 0, 1)))
    blend = lambda p_, q_: lambda y: p_ + (q_ - p_) * mixy(y)
    # one side from the sill to the roof: doors carry their window frames and the rear quarter has no joint at the belt.
    # above the belt the nose just goes on, nobody uses that part; the windscreen has its own shell
    W1, Z1 = tab(c["wide"] + c["cabin"][1:]), tab(c["back"] + c["hatch"][1:])
    B = Shell(
        list(c["ys"]) + list(np.linspace(yB, top, 7)[1:]),
        lambda y: zf(min(y, yB)) - max(0, y - yB) * 0.5,
        Z1,
        W1,
        sz,
        lambda z, y: soft(low_, z) * (1 - mixy(y)) + soft(high, z) * mixy(y),
        con(c.get("rf", 0.16)),
        blend(c.get("rr", 0.12), c.get("grr", 0.06)),
        con(c.get("bf", 0.10)),
        blend(c.get("br", 0.05), c.get("gbr", 0.05)),
        c.get("nf", 0.86),
        nr,
    )
    lines_ = c.get("lines", ())

    def press(P, u, v):
        y, z = P[..., 1], P[..., 2]
        on = np.clip((z - c["press"][0]) / 0.25, 0, 1) * np.clip((c["press"][1] - z) / 0.25, 0, 1) * np.clip((yB - y) / 0.10, 0, 1)
        h = 0
        for y_, slope, amp, w in lines_:
            h = h + amp * np.tanh((y - y_ - slope * z) / w)
        return on * h

    def flare(P, u, v):  # the lip round the wheels, or tyres look stuck on
        h = 0
        for zc in (zF, zR):
            r = np.hypot(P[..., 2] - zc, P[..., 1] - R) - Ra
            h = h + c.get("flare", 0.014) * np.exp(-((np.maximum(r, 0) / 0.055) ** 2))
        return h * np.clip((P[..., 1] - y0 - 0.04) / 0.10, 0, 1) * np.clip(np.abs(P[..., 0]) / 0.25 - 1.2, 0, 1)

    plain = B
    calm = (B.displaced(press) if L == 0 and lines_ else B).S
    B = B.displaced(lambda P, u, v: (press(P, u, v) if L == 0 and lines_ else 0) + flare(P, u, v))
    S = B.S
    fz = B.side
    one = lambda p: B.side([p])[0]
    F1 = lambda p: B.front([p])[0]
    R1 = lambda p: B.back([p])[0]
    flared = plain.displaced(flare).S
    swell = (
        np.vstack(
            [
                plain.side([(zc + r * math.cos(t), R + r * math.sin(t)) for t in np.linspace(0.12, math.pi - 0.12, 15 if L == 0 else 8)])
                for zc in (zF, zR)
                for r in ((Ra + 0.022, Ra + 0.050, Ra + 0.085, Ra + 0.13) if L == 0 else (Ra + 0.05, Ra + 0.12))
            ]
        )
        if L < 2
        else None
    )
    k = dict(
        gap=c.get("gap", 0.002) * (1.7 if L and "gap" in c else 1),
        r=c.get("edge", 0.001),
        depth=0.022,
        a=7,
        hmax=0.18,
        ds=0.045,
        crease=True,
        flange_mat="black_hole",
        calm=calm,
        extra=swell,
    )
    paint = lambda lp, **q: res["paint"].extend(both(panel(S, lp, q.pop("mat", "paint"), **dict(k, **q))))

    def arc(zc, r, a0, a1, n=30):
        t = np.linspace(a0, a1, n)
        return np.stack([zc + r * np.cos(t), R + r * np.sin(t)], 1)

    foot = lambda y, r=Ra: math.asin((y - R) / r)
    HL, (zd1, zb), (Af, Bf, Cf, Df), (Ar, Br, Cr, Dr), yef, yrb, xt = (
        c["hood"],
        c["doors"],
        c["lamp"],
        c["tail"],
        c["bumper_f"],
        c["bumper_r"],
        c["gate"],
    )
    zq = c.get("rear_door")
    hood = lambda z: float(lerp(HL, z))
    zh = HL[0][0]
    a_, b_, c_, d_ = F1(Af), one(Bf), one(Cf), F1(Df)
    sc_ = A([S.Lu, S.Lv])
    mid_ = (a_ + b_ + c_ + d_) / 4

    def bow(p_, q_, h, n=16, centre=mid_):  # an edge of a lamp, swelling outwards by h metres in the middle
        t = np.linspace(0, 1, n)[:, None]
        e = (q_ - p_) * sc_
        o = A([e[1], -e[0]])
        o = o / np.linalg.norm(o)
        o = o * np.sign(o @ (((p_ + q_) / 2 - centre) * sc_))
        return p_ + (q_ - p_) * t + o * h * 4 * t * (1 - t) / sc_

    hb = c.get("lamp_bow", (0.010, 0.016, 0.022, 0.008))
    top_, out_, bot_, in_ = bow(a_, b_, hb[0]), bow(b_, c_, hb[1]), bow(c_, d_, hb[2]), bow(d_, a_, hb[3])
    hl = A([(z, hood(z)) for z in np.linspace(zh, Bf[0], 16)])
    ef, er = foot(yef), math.pi - foot(yrb)
    paint(
        chain(
            fz(run((zd1, ys), (zd1, yB - 0.004), 12)),
            run(one((zd1, yB - 0.004)), one(hl[0]), 6),
            fz(hl),
            out_,
            run(c_, one(arc(zF, Ra, ef, ef, 1)[0]), 8),
            fz(arc(zF, Ra, ef, math.pi - foot(ys))),
            fz(run(arc(zF, Ra, math.pi - foot(ys), 0, 1)[0], (zd1, ys), 5)),
        )
    )
    col = c.get("bumper_mat", "paint")
    paint(
        chain(
            run((0, F1((0, y0 + 0.02))[1]), one((zF + 0.60, y0)), 20),
            run(one((zF + 0.60, y0)), one(arc(zF, Ra, foot(y0), 0, 1)[0]), 8),
            fz(arc(zF, Ra, foot(y0), ef, 10)),
            run(one(arc(zF, Ra, ef, 0, 1)[0]), c_, 8),
            bot_,
            in_,
            run(a_, (0, F1((0, c["lip"]))[1]), 14),
            run((0, F1((0, c["lip"]))[1]), (0, F1((0, y0 + 0.02))[1]), 10),
        ),
        center=True,
        mat=col,
    )
    yt = top - 0.001
    T1 = lambda z: one((z, yt))
    pil = curve(c["pillar"], 30)
    zt = c["pillar"][-1][0]
    wins = [path2(*w, r=c.get("win_r", 0.030)) for w in c["windows"]]
    hole = lambda w: fz(offset(w, 0.009))
    glazed = dict(hole_gap=0)
    paint(
        chain(
            fz(run((zb, ys), (zd1, ys), 20)),
            fz(run((zd1, ys), (zd1, yB - 0.004), 12)),
            fz(pil),
            run(one(pil[-1]), T1(zt), 3),
            run(T1(zt), T1(zb), 16),
            fz(run((zb, yt), (zb, ys), 30)),
        ),
        holes=[hole(wins[0])],
        **glazed,
    )
    back_edge = A(run((zb, yt), (zb, ys), 30))
    rest_w = wins[1:]
    if zq:  # rear door: down behind its window, then round the arch
        w = arc(zR, Ra + 0.055, math.pi * 0.30, foot(ys, Ra + 0.055), 14)
        w = w[w[:, 0] >= zq]
        back_edge = np.vstack([curve(list(c["rear_edge"]) + [(zq, w[0, 1] + 0.16), (zq, w[0, 1] + 0.02)], 26), w])
        paint(
            chain(fz(run((zb, ys), (zb, yt), 30)), run(T1(zb), one(back_edge[0]), 16), fz(back_edge), fz(run(back_edge[-1], (zb, ys), 10))),
            holes=[hole(wins[1])],
            **glazed,
        )
        rest_w = wins[2:]
    cx = lambda y: float(lerp(list(xt) + list(c["gate_g"])[1:], y))
    Ar, Dr = (cx(Ar[1]), Ar[1]), (cx(Dr[1]), Dr[1])
    ta, tb, tc, td = R1(Ar), one(Br), one(Cr), R1(Dr)
    low = R1((cx(yrb), yrb))
    eR = one(arc(zR, Ra, er, 0, 1)[0])
    ht = R1((cx(yt), yt))
    cut = lambda y_0, y_1, n=24: B.back([(cx(y), y) for y in np.linspace(y_0, y_1, n)])
    mt_ = (ta + tb + tc + td) / 4
    tbow = c.get("tail_bow", (0, 0.010, 0))
    t_top, t_out, t_bot = bow(ta, tb, tbow[0], 16, mt_), bow(tb, tc, tbow[1], 16, mt_), bow(tc, td, tbow[2], 16, mt_)
    lampin = td[1] > low[1] + 0.004
    paint(
        chain(
            fz(back_edge[::-1]),
            run(one(back_edge[0]), ht, 40),
            cut(yt, Ar[1]),
            t_top,
            t_out,
            t_bot,
            run(td, low, 5) if lampin else low[None],
            run(low, eR, 18),
            fz(arc(zR, Ra, er, foot(ys))),
            fz(run(arc(zR, Ra, foot(ys), 0, 1)[0], back_edge[-1], 4)),
        ),
        holes=[hole(w) for w in rest_w],
        **glazed,
    )
    paint(
        chain(
            run((1, R1((0, y0 + 0.04))[1]), one((zR - 0.52, y0 + 0.02)), 20),
            run(one((zR - 0.52, y0 + 0.02)), one(arc(zR, Ra, math.pi - foot(y0 + 0.02), 0, 1)[0]), 6),
            fz(arc(zR, Ra, math.pi - foot(y0 + 0.02), er, 10)),
            run(eR, low, 18),
            run(low, (1, R1((0, yrb))[1]), 20),
            run((1, R1((0, yrb))[1]), (1, R1((0, y0 + 0.04))[1]), 8),
        ),
        center=True,
        mat=c.get("bumper_mat_r", col),
    )
    rb, rt, xrb, xrt = c["rw"]

    def pane(fn, y_0, y_1, x_0, x_1, d, end, r=c.get("rw_r", 0.045)):
        o = poly_r([(-x_0 - d, y_0 - d, r), (x_0 + d, y_0 - d, r), (x_1 + d, y_1 + d, r), (-x_1 - d, y_1 + d, r)])
        h = half(o)
        h = h if h[0, 1] < h[-1, 1] else h[::-1]
        q = fn(h)
        q[0, 0] = q[-1, 0] = end
        return q

    b0, t0_ = (1, R1((0, yrb))[1]), (1, R1((0, yt))[1])
    gate = chain(run(b0, low, 20), cut(yrb, yt, 40), run(ht, t0_, 24))
    q = pane(B.back, rb, rt, xrb, xrt, 0.009, 1) if rb else None
    paint(chain(gate, run(t0_, q[-1], 4), q[::-1], run(q[0], b0, 8)) if rb else chain(gate, run(t0_, b0, 14)), center=True)
    paint(
        chain(
            fz(run(arc(zR, Ra, foot(y0), 0, 1)[0], arc(zF, Ra, math.pi - foot(y0), 0, 1)[0], 24)),
            fz(arc(zF, Ra, math.pi - foot(y0), math.pi - foot(ys), 5)),
            fz(run(arc(zF, Ra, math.pi - foot(ys), 0, 1)[0], arc(zR, Ra, foot(ys), 0, 1)[0], 24)),
            fz(arc(zR, Ra, foot(ys), foot(y0), 5)),
        ),
        mat=c.get("sill_mat", "paint"),
    )
    # lamps
    res["lamps"] += both(panel(S, chain(top_, out_, bot_, in_), "glass_clear", gap=0.002, r=0.002, depth=0.008, a=9, hmax=0.08, ds=0.05))
    if L < 2:
        n = 9 if L == 0 else 4
        s_, t_ = np.meshgrid(np.linspace(0.01, 0.99, n), np.linspace(0.01, 0.99, n), indexing="ij")
        q = (a_ * (1 - s_[..., None]) + b_ * s_[..., None]) * (1 - t_[..., None]) + (d_ * (1 - s_[..., None]) + c_ * s_[..., None]) * t_[
            ..., None
        ]
        mm = 4 * A([hb[0], hb[2]])
        o_ = (d_ - a_ + c_ - b_) / 2 * sc_
        o_ = o_ / np.linalg.norm(o_) / sc_
        q = q + o_ * ((s_ * (1 - s_)) * (t_ * mm[1] - (1 - t_) * mm[0]))[..., None]
        e = np.maximum(np.abs(2 * s_ - 1), np.abs(2 * t_ - 1))
        P, N, *_ = S.frame(q[..., 0], q[..., 1])
        X = P - N * (0.008 + 0.110 * (1 - e**6))[..., None]
        Nx = unit(np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)))
        res["lamps"] += both([quads(X, Nx * np.sign((Nx * N).sum(-1, keepdims=True) + 1e-9), "lamp_shell")])
        for f, r_, bulb in c.get("dishes", ((0.33, 0.056, "light_head"), (0.66, 0.036, "lens_orange"))):
            m = (
                (a_ + d_) / 2 * (1 - f)
                + (out_[8] + (b_ + c_) / 2) / 2 * f
                + ((bot_[8] - d_ / 2 - c_ / 2) + (top_[8] - a_ / 2 - b_ / 2)) / 2
            )
            P_, N_, *_ = S.frame(m[:1], m[1:])
            ax = unit(N_[0] * 0.5 + A([0, 0, 0.5]))
            M_ = aim(ax)
            t = np.linspace(0, 2 * math.pi, 13)[:-1]
            X_ = P_[0] + (r_ + 0.008) * (np.cos(t)[:, None] * M_[:, 0] + np.sin(t)[:, None] * M_[:, 1])
            near = B.front(X_[:, :2])
            back = max(0, (X_[:, 2] - S(near[:, 0], near[:, 1])[:, 2]).max()) + 0.007
            res["lamps"] += both(dish(P_[0] - ax * back, r_, bulb, ax))
    mix = lambda q0, q1, t: q0 + (q1 - q0) * t
    at_ = lambda e_, t: A([np.interp(t, np.linspace(0, 1, len(e_)), e_[:, i]) for i in (0, 1)])
    for t0, t1, lens, bowl in c.get(
        "tail_cut",
        (
            (0, 0.45, "glass_red", "reflector_red"),
            (0.45, 0.72, "glass_orange", "reflector_orange"),
            (0.72, 1, "glass_red", "reflector_red"),
        ),
    ):
        if c.get("tail_flat"):  # low wide lamps are divided along their length
            seg = lambda e_: A([at_(e_, x) for x in np.linspace(t0, t1, 8)])
            tp, bt = seg(t_top), seg(t_bot[::-1])
            lp = chain(tp, seg(t_out)[:0] if t1 < 1 else t_out, bt[::-1])
            qd = (tp[0], tp[-1], bt[-1], bt[0])
        else:
            i0, i1 = mix(ta, td, t0), mix(ta, td, t1)
            oo = A([at_(t_out, x) for x in np.linspace(t0, t1, 8)])
            lp = chain(t_top if t0 == 0 else run(i0, oo[0], 14), oo, t_bot if t1 == 1 else run(oo[-1], i1, 14), run(i1, i0, 6))
            qd = (i0, oo[0], oo[-1], i1)
        res["lamps"] += both(panel(S, lp, lens, gap=0.0012, r=0.0015, depth=0.008, a=9, hmax=0.08, ds=0.05))
        res["lamps"] += both(ribs(S, qd, 0.013, bowl)) if L < 2 else []
    # black openings in the nose
    T = S.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.006 if not c.get("bands") else (0.0105, 0.021, 0.028)[L]))
    for x1, yl, yh, taper_, slats in c["mouths"]:
        q = B.front(half(poly_r([(-x1 + taper_, yl, 0.02), (x1 - taper_, yl, 0.02), (x1, yh, 0.02), (-x1, yh, 0.02)])))
        q = q if q[0, 1] < q[-1, 1] else q[::-1]
        q[0, 0] = q[-1, 0] = 0
        res["black"] += both(panel(T, q, "black_hole", center=True, gap=0, r=0.002, depth=0.010, a=8, hmax=0.10))
        for y in np.linspace(yl, yh, slats + 2)[1:-1] if L < 2 else ():
            w = B.front(run((0, y), (x1 - taper_ * (yh - y) / (yh - yl) - 0.012, y), 8))
            P, N, *_ = S.frame(w[:, 0], w[:, 1])
            res["black"] += both(tube(P + N * 0.003, 0.0065, "plastic_black", n=5, a=20))
    # bonnet: from the foot of the windscreen to its lip, crown over soft shoulders
    lipc = np.vstack([run((0, F1((0, c["lip"]))[1]), a_, 12), top_[1:]])
    X = S(lipc[:, 0], lipc[:, 1])
    st = []
    fr = 1 - (1 - np.linspace(0, 1, 17)) ** 1.35
    Xr = lambda q: A([np.interp(q * X[-1, 0], X[:, 0], X[:, i]) for i in range(3)])
    fall = c.get("fall", 3.0)
    for t in (0, 0.22, 0.45, 0.68, 0.86, 0.955, 1.0):
        zs = zh + (Bf[0] - zh) * t
        e = S(*one((zs, hood(zs))))
        zc = c["hood_z"] + (X[0, 2] - c["hood_z"]) * t
        yc = float(soft(c["crown"], t))
        s_ = []
        for q in fr:
            y = e[1] + (yc - e[1]) * (1 - q**fall)
            p = A([e[0] * q, y, zc + (e[2] - zc) * q**2.2])
            if t > 0.9:
                w = 1 if t == 1 else 0.55
                r_ = Xr(q)
                p = p * (1 - w) + r_ * w
                p[1] += 0.012 * (t < 1) * (1 - q**4)
            s_.append(tuple(p))
        st.append(s_)
    H = loft(st, out=(0, 1, 0), sym=(True, False))
    g_ = np.linspace(0, 1, 30)
    res["paint"] += both(
        panel(
            H,
            A([(0, v) for v in g_] + [(u, 1) for u in g_[1:]] + [(1, v) for v in g_[::-1][1:]] + [(u, 0) for u in g_[::-1][1:-1]]),
            "paint",
            center=True,
            gap=0.004,
            r=0.0025,
            depth=0.014,
            a=6,
            hmax=0.18,
            ds=0.07,
        )
    )

    # glasshouse
    G = Shell(
        np.linspace(yB - 0.002, top, 6),
        gf,
        gr,
        WG,
        sz,
        c["taper_g"],
        con(c.get("grf", 0.06)),
        con(c.get("grr", 0.06)),
        con(c.get("gbf", 0.11)),
        con(c.get("gbr", 0.05)),
        0.945,
        nr,
    )
    g = G.S
    side = G.side
    kg = dict(gap=0.002, r=0.001, depth=0.028, a=7, hmax=0.18, ds=0.045, crease=True, flange_mat="black_hole")
    B0 = lambda z: side([(z, yB - 0.001)])[0]
    T0 = lambda z: side([(z, yt)])[0]
    pil = side(curve(c["pillar"], 30))
    wb, wt, xb, xtp = c["ws"]
    wx = lambda y, d=0: float(np.interp(y, [wb, wt], [xb, xtp])) + d
    inner = G.front([(wx(y), y) for y in np.linspace(yB - 0.001, wt, 18)])
    paint_g = lambda lp, **q: res["paint"].extend(both(panel(g, lp, "paint", **dict(kg, **q))))
    zt = c["pillar"][-1][0]
    paint_g(
        chain(
            inner,
            run(inner[-1], (0, G.front([(0, wt)])[0][1]), 16),
            run((0, G.front([(0, wt)])[0][1]), (0, 1), 3),
            run((0, 1), T0(zt), 30),
            run(T0(zt), pil[-1], 3),
            pil[::-1],
            run(pil[0], inner[0], 6),
        ),
        center=True,
    )
    hx = cx
    hb_, htg = G.back([(hx(yB), yB - 0.001)])[0], G.back([(hx(yt), yt)])[0]
    hy = np.linspace(yB - 0.001, yt, 18)
    he = G.back([(hx(y), y) for y in hy])
    rest = chain(run(B0(zb), T0(zb), 10), run(T0(zb), htg, 40), he[::-1], run(hb_, B0(zb), 40))
    v1 = lambda y: (1, G.back([(0, y)])[0][1])
    hatch_ = chain(run(v1(yB - 0.001), hb_, 24), he, run(htg, (1, 1), 24))
    if rb:
        q = pane(G.back, rb, rt, xrb, xrt, 0.009, 1)
        hatch_ = chain(hatch_, run((1, 1), q[-1], 4), q[::-1], run(q[0], v1(yB - 0.001), 4))
    else:
        hatch_ = chain(hatch_, run((1, 1), v1(yB - 0.001), 10))
    gin = g.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.006))
    ring = g.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0012))
    gl_ = dict(gap=0, r=0.001, depth=0.004, a=10, hmax=0.3, ds=0.07)
    rg = dict(gap=0, r=0.002, depth=0.010, a=12, hmax=0.4, ds=0.07)
    sin_, sring = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.006)), S.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0012))
    for w in wins:
        res["black"] += both(panel(sring, fz(offset(w, 0.010)), "rubber", holes=[fz(offset(w, -0.006))], **rg))
        res["glass"] += both(panel(sin_, fz(w), "glass_side", **gl_))
    if rb:
        res["black"] += both(
            panel(
                sring,
                chain(pane(B.back, rb, rt, xrb, xrt, 0.010, 1), pane(B.back, rb, rt, xrb, xrt, -0.010, 1)[::-1]),
                "rubber",
                center=True,
                **rg,
            )
        )
        res["glass_rear"] += both(panel(sin_, pane(B.back, rb, rt, xrb, xrt, 0, 1), "glass_side", center=True, **gl_))
        if L < 2:  # rear wiper, parked to one side
            rp = lambda x, y, d: (
                (lambda q_: S(*q_)[0] + S.frame(*q_)[1][0] * d)(B.back([(abs(x) + 1e-6, y)]).T) * [1 if x >= 0 else -1, 1, 1]
            )
            res["black"] += tube(
                [rp(0.0, rb - 0.030, 0.012), rp(0.02, rb - 0.005, 0.020), rp(0.16, rb + 0.035, 0.016)], 0.006, "plastic_black", n=5
            ) + tube([rp(x, rb + 0.012 + 0.16 * x, 0.008) for x in np.linspace(0.03, 0.34, 6)], 0.0045, "rubber", n=4)
    res["black"] += both(
        panel(
            ring,
            chain(pane(G.front, wb, wt, xb, xtp, 0.006, 0), pane(G.front, wb, wt, xb, xtp, -0.022, 0)[::-1]),
            "rubber",
            center=True,
            **rg,
        )
    )
    res["glass"] += both(panel(gin, pane(G.front, wb, wt, xb, xtp, -0.002, 0), "glass_clear", center=True, **gl_))
    # black covers between the side windows
    for lp in c.get("pillars", ()):
        res["black"] += both(panel(S.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0025)), fz(poly_r(lp)), "plastic_gloss", **rg))
    u = np.linspace(0, 1, 61)
    rim_ = g(u, np.ones(61))
    mid = c["mid"] + (rim_[:, 2] - c["mid"]) * 0.55
    h_ = c.get("dome", 0.055)
    st = []
    for k_, dy in ((0, 0), (0.03, 0.24), (0.07, 0.42), (0.14, 0.60), (0.28, 0.80), (0.50, 0.93), (0.78, 0.99), (1.0, 1.0)):
        st.append([(p[0] * (1 - k_), p[1] + dy * h_, p[2] + (m - p[2]) * k_) for p, m in zip(rim_, mid)])
    Rf = loft(st, out=(0, 1, 0), sym=(True, True))
    q = grid(Rf, "paint", a=9, hmax=0.18)
    fl = q.P[:, 1] > top + h_ * 0.985
    q.N[fl] = unit(q.N[fl] * 0.2 + A([0, 1, 0]))
    res["paint"] += both([q])

    # small things: cowl, wipers, mirrors, handles, plates, reflectors
    z0 = gf(yB)
    st = [
        [
            (0, y, z0 + z),
            (0.30, y - 0.002, z0 + z - 0.014),
            (0.52, y - 0.006, z0 + z - 0.045),
            (WB(yB) - 0.05, y - 0.016, z0 + z - 0.11),
            (WB(yB) - 0.012, y - 0.04, z0 + z - 0.15),
        ]
        for y, z in ((yB + 0.012, -0.010), (yB - 0.005, 0.022), (yB - 0.030, 0.050), (yB - 0.070, 0.070))
    ]
    res["black"] += both([grid(loft(st, out=(0, 1, 0.5), sym=(True, False)), "plastic_black", a=14, hmax=0.25)])
    if L < 2:
        f3 = lambda x, y, d=0.010: (lambda P: A([x, y, P[0, 2] + d]))(g(*G.front([(abs(x) + 1e-6, y)]).T))
        for px, dx in ((0.05, 0.46), (-0.50, 0.44)):
            y1 = wb + 0.05
            res["black"] += tube(
                [(px, yB + 0.004, z0 + 0.03), f3(px + dx * 0.5, yB + 0.035, 0.024), f3(px + dx, y1, 0.016)], 0.006, "metal_dark", n=5
            ) + tube([f3(px + dx * t, wb + 0.012 + 0.045 * t, 0.007) for t in np.linspace(0.02, 1.12, 6)], 0.0045, "rubber", n=4)
    zm = c["pillar"][0][0] - 0.16
    c0 = A([WB(yB) + 0.085, yB + 0.055, zm])
    m = extrude(
        poly_r([(-0.095, -0.055, 0.03), (0.080, -0.060, 0.03), (0.092, 0.040, 0.035), (-0.080, 0.055, 0.03)]),
        -0.075,
        0,
        c.get("mirror_mat", "plastic_black"),
        r=0.006,
        r0=0.045,
        axis="z",
    ) + extrude(
        poly_r([(-0.085, -0.046, 0.025), (0.070, -0.050, 0.025), (0.080, 0.032, 0.03), (-0.072, 0.045, 0.025)]),
        0,
        0.0008,
        "mirror",
        r=0,
        axis="z",
        caps=(False, True),
    )
    res["black"] += both(xf(m, rot("y", 168), c0)) + both(
        tube(
            [(WB(yB) - 0.02, yB + 0.02, zm + 0.05), (WB(yB) + 0.02, yB + 0.030, zm + 0.04)],
            0.020,
            "plastic_black",
            n=6,
            ry=0.7,
            smooth=False,
        )
    )
    for z, y in c["handles"]:
        p, n, *_ = S.frame(*fz([(z, y)]).T)
        Rh = aim(n[0], up=(0, 1, 0))
        res["black"] += both(
            xf(
                extrude(
                    poly_r([(-0.085, -0.013, 0.012), (0.085, -0.013, 0.012), (0.085, 0.013, 0.012), (-0.085, 0.013, 0.012)]),
                    0.010,
                    0.026,
                    c.get("handle_mat", "plastic_black"),
                    r=0.006,
                    axis="z",
                ),
                Rh,
                p[0],
            )
            + xf(extrude(ellipse(0, 0, 0.055, 0.022, n=16), -0.003, 0.001, "black_hole", r=0, axis="z"), Rh, p[0])
        )
    for fn, y, w, h, end in ((B.front, c["plate_f"], 0.26, 0.056, 1), (B.back, c["plate_r"], 0.26, 0.056, -1)):
        p = S(*fn([(1e-6, y)])[0])
        n = A([0, 0.03, end])
        Rn = aim(unit(n))
        o = p * [0, 1, 1] + A([0, 0, end * (0.012 if not c.get("bands") or end < 0 else (0.012, 0.025, 0.031)[L])])
        res["black"] += xf(
            extrude(
                poly_r(
                    [
                        (-w - 0.008, -h - 0.008, 0.008),
                        (w + 0.008, -h - 0.008, 0.008),
                        (w + 0.008, h + 0.008, 0.008),
                        (-w - 0.008, h + 0.008, 0.008),
                    ]
                ),
                -0.05,
                0.001,
                "plastic_black",
                r=0.002,
                axis="z",
            ),
            Rn,
            o,
        )
        res["plate"] += xf(
            extrude(poly_r([(-w, -h, 0.006), (w, -h, 0.006), (w, h, 0.006), (-w, h, 0.006)]), 0.001, 0.003, "plate", r=0.0006, axis="z"),
            Rn,
            o,
        )
        for s_ in (-1, 1):
            res["plate"] += xf(
                extrude(
                    poly_r(
                        [
                            (s_ * (w - 0.002), -h + 0.002, 0.004),
                            (s_ * (w - 0.002), h - 0.002, 0.004),
                            (s_ * (w - 0.036), h - 0.002),
                            (s_ * (w - 0.036), -h + 0.002),
                        ]
                    ),
                    0.003,
                    0.0032,
                    "plate_blue",
                    r=0,
                    axis="z",
                    caps=(False, True),
                ),
                Rn,
                o,
            )
    x, y = c.get("reflector", (0.50, 0.40))
    q = B.back(
        poly_r([(x - 0.06, y - 0.014, 0.006), (x + 0.06, y - 0.014, 0.006), (x + 0.06, y + 0.014, 0.006), (x - 0.06, y + 0.014, 0.006)])
    )
    res["lamps"] += both(panel(T, q, "reflector_red", gap=0, r=0.001, depth=0.004, a=20))
    # what is too thin to be cut out of the shell: the outline of a sliding door, its rail, a moulding round the wheels
    on = lambda pts, d: (lambda q_: S(q_[:, 0], q_[:, 1]) + S.frame(q_[:, 0], q_[:, 1])[1] * d)(fz(A(pts)))
    for pts, r_, mt, d_out in c.get("seams", ()) if L < 2 else ():
        r_ = r_ if L == 0 else r_ * 1.8  # from fourteen metres away a joint of eight millimetres breaks into dashes
        res["black"] += both(
            tube(
                on(np.vstack([run(p_, q_, 10)[:-1] for p_, q_ in zip(pts, pts[1:])] + [A([pts[-1]])]), d_out),
                r_,
                mt,
                n=5,
                a=20,
                smooth=False,
            )
        )
    if c.get("arch_lip") and L < 2:
        for zc in (zF, zR):
            res["black"] += both(
                tube(
                    on(arc(zc, Ra + 0.014, foot(y0 + 0.04), math.pi - foot(y0 + 0.04), 40), 0.004),
                    0.020,
                    "plastic_black",
                    n=8,
                    ry=0.55,
                    smooth=False,
                )
            )
    for lp, mt in c.get("trim", ()):  # rubbing strips and the like, seen from the side
        res["black"] += both(
            panel(
                plain.S.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.014)),
                plain.side(poly_r(lp)),
                mt,
                gap=0,
                r=0.004,
                depth=0.020,
                a=8,
                hmax=0.12,
                ds=0.07,
            )
        )
    for end, y1_, y2_, mt in c.get("bands", ()):  # black strips that run round a bumper
        zc, fn, u0, sg = (zF, B.front, 0, 1) if end == "front" else (zR, B.back, 1, -1)
        pf = plain.front if end == "front" else plain.back
        e_ = lambda y: plain.side([(zc + sg * (math.sqrt(max(Ra**2 - (y - R) ** 2, 0)) + 0.036), y)])[0]
        c0_ = lambda y: A([u0, pf([(1e-6, y)])[0][1]])
        res["black"] += both(
            panel(
                flared.displaced(lambda P, u, v: np.full(P.shape[:-1], (0.008, 0.018, 0.024)[L])),
                chain(run(c0_(y1_), e_(y1_), 30), run(e_(y1_), e_(y2_), 3), run(e_(y2_), c0_(y2_), 30), run(c0_(y2_), c0_(y1_), 3)),
                mt,
                center=True,
                gap=0,
                r=0.004,
                depth=0.016,
                a=8,
                hmax=0.14,
                ds=0.06,
            )
        )
    if c.get("split"):  # vans open at the back like a wardrobe
        ys_ = np.linspace(yrb + 0.01, yB - 0.004, 8)
        res["black"] += tube(S(*B.back([(1e-6, y) for y in ys_]).T) * [0, 1, 1], 0.003 if L == 0 else 0.0065, "black_hole", n=4) + tube(
            S(*B.back([(1e-6, y) for y in np.linspace(yB - 0.004, yt, 10)]).T) * [0, 1, 1], 0.003 if L == 0 else 0.0065, "black_hole", n=4
        )

    # inside
    inn = dict(gap=0, rim=False, a=26, hmax=0.45, ds=0.14)
    inv_ = lambda ch, mat: [Chunk(q.P, -q.N, q.F, q.UV, mat) for q in ch]
    gi, gb = (g.displaced(lambda P, u, v, d=d: np.full(P.shape[:-1], -d)) for d in (0.028, 0.060))
    bi = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.045))
    if L < 2:
        res["inside"] += (
            both(
                inv_(
                    panel(
                        gi,
                        chain(run(B0(zb), pil[0], 24), pil, run(pil[-1], T0(zt), 3), run(T0(zt), T0(zb), 16), run(T0(zb), B0(zb), 10)),
                        "x",
                        holes=[side(offset(wins[0], 0.009))],
                        **inn,
                    ),
                    "trim_dark",
                )
            )
            + both(inv_(panel(gb, rest, "x", holes=[side(offset(w, 0.009)) for w in wins[1:]], **inn), "trim_light"))
            + both(inv_(panel(gb, hatch_, "x", center=True, **inn), "trim_light"))
        )
        res["inside"] += both(
            inv_([grid(Rf.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.03)), "x", a=30, hmax=0.5)], "trim_light")
        ) + both(
            inv_(
                panel(
                    bi,
                    fz(
                        resample(
                            A(
                                [
                                    (zR + Ra + 0.09, ys + 0.05),
                                    (zd1, ys + 0.05),
                                    (zd1, yB - 0.01),
                                    (zR - 0.3, yB - 0.01),
                                    (zR - 0.3, R + Ra + 0.09),
                                    (zR + Ra + 0.09, R + Ra + 0.09),
                                ]
                            ),
                            ds=0.12,
                            closed=True,
                        )
                    ),
                    "x",
                    **inn,
                ),
                "trim_dark",
            )
        )
        cabin(
            res,
            dash_z=gf(yB) - 0.10,
            seat_z=c["seat"],
            rear_z=c.get("bench"),
            floor=y0 + 0.06,
            width=WB(yB) - 0.03,
            belt=yB - 0.02,
            roof=top,
        )
    wheel = cover_wheel(R, c["W"], c["rim"], c.get("spokes", 7), c.get("wheel_mat", "rim_silver"))
    wide = max(q.P[:, 0].max() for q in wheel)
    res["wheel"] += wheel
    xw = {}
    for zc in (zF, zR):  # the tyre stays 14 mm inside the upper half of its arch, where one sees it
        q = fz(arc(zc, Ra + 0.002, math.radians(38), math.radians(142)))
        xw[zc] = float(S(q[:, 0], q[:, 1])[:, 0].min()) - 0.014 - wide
    skin = lambda y, z: (lambda q_: S(q_[:, 0], q_[:, 1])[:, 0])(fz(np.stack([z, np.maximum(y, y0 + 0.02)], 1)))
    underbody(
        res,
        zF,
        zR,
        R,
        c["W"],
        floor=y0,
        front=zf(0.4) - 0.30,
        rear=zr(0.4) + 0.22,
        half=WB(0.5) - 0.075,
        nose=0.62,
        skin=skin,
        inner={zF: xw[zF] - wide - 0.03, zR: xw[zR] - wide - 0.03},
    )
    META["car"] = dict(wheels={"fl": (xw[zF], R, zF), "fr": (-xw[zF], R, zF), "rl": (xw[zR], R, zR), "rr": (-xw[zR], R, zR)})
    return res


HATCH = dict(
    belt=0.930,
    top=1.385,
    sill=0.300,
    low=0.205,
    R=0.295,
    W=0.165,
    rim=0.185,
    arch=0.337,
    axles=(1.22, -1.28),
    lip=0.735,
    bumper_f=0.565,
    bumper_r=0.620,
    ys=[0.18, 0.25, 0.34, 0.46, 0.58, 0.68, 0.78, 0.86, 0.930],
    wide=[
        (0.18, 0.72),
        (0.25, 0.785),
        (0.34, 0.812),
        (0.46, 0.826),
        (0.58, 0.830),
        (0.68, 0.826),
        (0.78, 0.812),
        (0.86, 0.794),
        (0.93, 0.770),
    ],
    cabin=[(0.93, 0.770), (1.1, 0.724), (1.25, 0.674), (1.385, 0.612)],
    nose=[(0.18, 1.86), (0.30, 1.955), (0.45, 1.975), (0.60, 1.955), (0.74, 1.900), (0.93, 1.78)],
    back=[(0.18, -1.80), (0.30, -1.90), (0.50, -1.935), (0.62, -1.925), (0.78, -1.895), (0.93, -1.850)],
    screen=[(0.93, 0.985), (1.1, 0.705), (1.25, 0.455), (1.385, 0.215)],
    hatch=[(0.93, -1.850), (1.1, -1.745), (1.25, -1.630), (1.385, -1.500)],
    taper=[(1.95, 0.87), (1.75, 0.955), (1.56, 0.990), (1.2, 0.995), (0.7, 1.0), (-0.8, 1.0), (-1.3, 0.995), (-1.62, 0.985), (-1.9, 0.94)],
    taper_g=[(1.0, 0.97), (0.6, 1.0), (-0.6, 1.0), (-1.2, 0.985), (-1.9, 0.925)],
    rf=0.17,
    rr=0.16,
    grr=0.11,
    bf=0.17,
    br=0.09,
    nf=0.80,
    nr=0.90,
    lines=((0.715, -0.018, 0.0035, 0.010), (0.420, -0.01, -0.003, 0.008)),
    press=(-1.65, 1.35),
    hood=[(0.86, 0.905), (1.1, 0.880), (1.3, 0.848), (1.53, 0.795)],
    hood_z=1.02,
    crown=[(0, 0.945), (0.25, 0.932), (0.5, 0.905), (0.75, 0.862), (1, 0.735)],
    fall=3.4,
    doors=(0.700, -0.235),
    rear_door=-1.02,
    lamp=((0.455, 0.748), (1.53, 0.795), (1.60, 0.655), (0.500, 0.598)),
    tail=((0.6, 0.930), (-1.70, 0.940), (-1.74, 0.650), (0.6, 0.650)),
    gate=[(0.62, 0.640), (0.75, 0.625), (0.93, 0.600)],
    gate_g=[(0.93, 0.600), (1.385, 0.535)],
    mouths=((0.33, 0.650, 0.705, 0.03, 1), (0.52, 0.270, 0.390, 0.07, 2)),
    pillar=[(0.700, 0.930), (0.560, 1.045), (0.400, 1.165), (0.250, 1.270), (0.110, 1.345), (0.03, 1.372)],
    ws=(0.955, 1.345, 0.665, 0.545),
    rw=(1.005, 1.325, 0.560, 0.492),
    mid=-0.62,
    dome=0.060,
    windows=[
        (
            [(-0.185, 0.955), (0.600, 0.955)],
            [(0.600, 0.955), (0.565, 1.000), (0.420, 1.115)],
            [(0.420, 1.115), (0.270, 1.225), (0.100, 1.318)],
            [(0.100, 1.318), (-0.185, 1.335)],
            [(-0.185, 1.335), (-0.185, 0.955)],
        ),
        (
            [(-0.975, 0.975), (-0.285, 0.955)],
            [(-0.285, 0.955), (-0.285, 1.335)],
            [(-0.285, 1.335), (-0.745, 1.322)],
            [(-0.745, 1.322), (-0.975, 0.975)],
        ),
    ],
    pillars=([(-0.276, 0.957), (-0.194, 0.957), (-0.194, 1.334), (-0.276, 1.334)],),
    handles=((-0.12, 0.800), (-0.90, 0.815)),
    plate_f=0.500,
    plate_r=0.745,
    seat=0.02,
    bench=-0.92,
    mirror_mat="paint",
    handle_mat="paint",
    trim=(),
    rear_edge=[(-0.80, 1.384), (-0.90, 1.27), (-1.01, 1.09), (-1.03, 0.98)],
    bands=(("front", 0.470, 0.530, "plastic_black"), ("rear", 0.500, 0.565, "plastic_black")),
)
CITY = dict(
    belt=0.945,
    top=1.420,
    sill=0.290,
    low=0.200,
    R=0.290,
    W=0.165,
    rim=0.190,
    arch=0.332,
    axles=(1.13, -1.17),
    lip=0.760,
    bumper_f=0.590,
    bumper_r=0.600,
    ys=[0.18, 0.25, 0.34, 0.46, 0.58, 0.68, 0.78, 0.86, 0.945],
    wide=[
        (0.18, 0.70),
        (0.25, 0.765),
        (0.34, 0.795),
        (0.46, 0.812),
        (0.58, 0.816),
        (0.68, 0.808),
        (0.78, 0.790),
        (0.86, 0.768),
        (0.945, 0.735),
    ],
    cabin=[(0.945, 0.735), (1.1, 0.700), (1.25, 0.655), (1.42, 0.580)],
    nose=[(0.18, 1.60), (0.30, 1.700), (0.45, 1.725), (0.60, 1.710), (0.76, 1.640), (0.945, 1.46)],
    back=[(0.18, -1.60), (0.30, -1.705), (0.50, -1.735), (0.62, -1.715), (0.78, -1.675), (0.945, -1.620)],
    screen=[(0.945, 0.850), (1.1, 0.625), (1.25, 0.415), (1.42, 0.150)],
    hatch=[(0.945, -1.620), (1.1, -1.530), (1.25, -1.425), (1.42, -1.260)],
    taper=[(1.72, 0.87), (1.55, 0.955), (1.42, 0.990), (1.1, 0.995), (0.6, 1.0), (-0.7, 1.0), (-1.17, 0.995), (-1.47, 0.985), (-1.7, 0.92)],
    taper_g=[(0.9, 0.97), (0.5, 1.0), (-0.5, 1.0), (-1.1, 0.974), (-1.7, 0.895)],
    rf=0.17,
    rr=0.18,
    bf=0.15,
    br=0.12,
    nf=0.78,
    nr=0.86,
    lines=((0.800, 0.010, 0.0045, 0.012),),
    press=(-1.45, 1.20),
    hood=[(0.72, 0.925), (0.95, 0.905), (1.12, 0.875), (1.33, 0.825)],
    hood_z=0.88,
    crown=[(0, 0.965), (0.25, 0.955), (0.5, 0.930), (0.75, 0.885), (1, 0.760)],
    fall=2.8,
    doors=(0.560, -0.420),
    lamp=((0.430, 0.768), (1.33, 0.825), (1.42, 0.660), (0.480, 0.612)),
    tail=((0.5, 0.745), (-1.49, 0.740), (-1.52, 0.618), (0.5, 0.618)),
    gate=[(0.56, 0.505), (0.75, 0.535), (0.945, 0.560)],
    gate_g=[(0.945, 0.560), (1.42, 0.505)],
    grr=0.13,
    mouths=((0.26, 0.655, 0.690, 0.03, 0), (0.46, 0.235, 0.325, 0.05, 1)),
    pillar=[(0.560, 0.945), (0.440, 1.060), (0.310, 1.180), (0.180, 1.290), (0.060, 1.375), (-0.02, 1.405)],
    ws=(0.968, 1.378, 0.640, 0.520),
    rw=(1.010, 1.335, 0.535, 0.455),
    mid=-0.55,
    dome=0.068,
    windows=[
        (
            [(-0.365, 0.970), (0.470, 0.970)],
            [(0.470, 0.970), (0.440, 1.010), (0.310, 1.130)],
            [(0.310, 1.130), (0.180, 1.245), (0.030, 1.345)],
            [(0.030, 1.345), (-0.365, 1.368)],
            [(-0.365, 1.368), (-0.365, 0.970)],
        ),
        (
            [(-0.985, 1.005), (-0.475, 0.970)],
            [(-0.475, 0.970), (-0.475, 1.366)],
            [(-0.475, 1.366), (-0.815, 1.350)],
            [(-0.815, 1.350), (-0.985, 1.005)],
        ),
    ],
    win_r=0.045,
    pillars=([(-0.466, 0.972), (-0.374, 0.972), (-0.374, 1.366), (-0.466, 1.366)],),
    handles=((-0.29, 0.800),),
    plate_f=0.480,
    plate_r=0.470,
    seat=0.0,
    bench=-0.80,
    mirror_mat="paint",
    handle_mat="chrome",
    tail_cut=(
        (0, 0.24, "glass_clear", "reflector"),
        (0.24, 0.52, "glass_orange", "reflector_orange"),
        (0.52, 1, "glass_red", "reflector_red"),
    ),
    spokes=8,
    lamp_bow=(0.012, 0.022, 0.030, 0.012),
    tail_flat=True,
    tail_bow=(0.006, 0.012, 0.004),
    rw_r=0.075,
    reflector=(0.56, 0.300),
    bands=(("front", 0.225, 0.575, "plastic_black"),),
    bumper_mat_r="plastic_black",
)
VAN = dict(
    belt=1.050,
    top=1.750,
    sill=0.330,
    low=0.225,
    R=0.305,
    W=0.175,
    rim=0.190,
    arch=0.345,
    axles=(1.32, -1.36),
    lip=0.840,
    bumper_f=0.560,
    bumper_r=0.470,
    ys=[0.20, 0.27, 0.36, 0.50, 0.64, 0.78, 0.90, 0.98, 1.050],
    wide=[
        (0.20, 0.735),
        (0.27, 0.806),
        (0.36, 0.838),
        (0.50, 0.858),
        (0.64, 0.864),
        (0.78, 0.860),
        (0.90, 0.847),
        (0.98, 0.833),
        (1.05, 0.817),
    ],
    cabin=[(1.05, 0.817), (1.25, 0.800), (1.5, 0.764), (1.75, 0.700)],
    nose=[(0.20, 1.93), (0.32, 2.030), (0.48, 2.050), (0.62, 2.035), (0.84, 1.960), (1.05, 1.80)],
    back=[(0.20, -2.03), (0.32, -2.085), (0.50, -2.105), (0.80, -2.095), (1.05, -2.080)],
    screen=[(1.05, 1.230), (1.25, 1.010), (1.5, 0.745), (1.75, 0.430)],
    hatch=[(1.05, -2.080), (1.25, -2.062), (1.5, -2.030), (1.75, -1.975)],
    taper=[(2.05, 0.88), (1.85, 0.952), (1.68, 0.982), (1.3, 0.992), (0.5, 1.0), (-0.6, 1.0), (-1.4, 0.990), (-2.1, 0.950)],
    taper_g=[(1.2, 0.972), (0.6, 1.0), (-0.6, 1.0), (-1.5, 0.988), (-2.1, 0.945)],
    rf=0.20,
    rr=0.11,
    bf=0.16,
    br=0.05,
    nf=0.84,
    nr=0.955,
    grr=0.07,
    gbr=0.025,
    gap=0.0045,
    edge=0.0025,
    flare=0.020,
    arch_lip=True,
    lines=((0.905, 0.0, -0.0085, 0.014), (0.480, 0, 0.0060, 0.014)),
    press=(-1.95, 1.45),
    hood=[(1.10, 1.020), (1.30, 0.995), (1.48, 0.960), (1.66, 0.900)],
    hood_z=1.26,
    crown=[(0, 1.065), (0.25, 1.050), (0.5, 1.020), (0.75, 0.965), (1, 0.840)],
    fall=3.4,
    doors=(0.920, -0.120),
    lamp=((0.500, 0.846), (1.66, 0.900), (1.74, 0.690), (0.560, 0.655)),
    tail=((0.7, 1.200), (-2.000, 1.215), (-2.010, 0.760), (0.7, 0.760)),
    gate=[(0.47, 0.735), (1.05, 0.720)],
    gate_g=[(1.05, 0.720), (1.75, 0.640)],
    bumper_mat="plastic_black",
    sill_mat="plastic_black",
    mouths=((0.40, 0.690, 0.800, 0.03, 2), (0.56, 0.300, 0.410, 0.05, 1)),
    pillar=[(0.920, 1.050), (0.790, 1.180), (0.640, 1.330), (0.480, 1.480), (0.320, 1.620), (0.22, 1.690), (0.137, 1.749)],
    ws=(1.080, 1.690, 0.715, 0.640),
    rw=(None, None, 0, 0),
    mid=-0.75,
    dome=0.055,
    windows=[
        (
            [(-0.045, 1.080), (0.830, 1.080)],
            [(0.830, 1.080), (0.800, 1.120), (0.660, 1.265)],
            [(0.660, 1.265), (0.500, 1.425), (0.360, 1.555)],
            [(0.360, 1.555), (-0.045, 1.585)],
            [(-0.045, 1.585), (-0.045, 1.080)],
        )
    ],
    handles=((0.0, 0.930), (-0.26, 0.930)),
    plate_f=0.500,
    plate_r=0.560,
    seat=0.34,
    bench=None,
    trim=(([(-1.00, 0.560, 0.01), (0.90, 0.560, 0.01), (0.90, 0.640, 0.01), (-1.00, 0.640, 0.01)], "plastic_black"),),
    split=True,
    seams=(
        ([(-1.02, 0.345), (-1.02, 1.690)], 0.0040, "black_hole", 0.0),
        ([(-1.02, 1.690), (-0.120, 1.690)], 0.0035, "black_hole", 0.0),
        ([(-1.03, 0.985), (-1.93, 0.985)], 0.0075, "black_hole", 0.0005),
        ([(-1.03, 1.003), (-1.93, 1.003)], 0.0045, "metal_dark", 0.002),
    ),
    reflector=(0.62, 0.380),
    spokes=6,
)


def ape():
    """The three-wheeler that brings vegetables to the market: a small cab, a flat bed, a wheel in the middle."""
    from collections import defaultdict

    res = defaultdict(list)
    L = LEVEL[0]
    con = lambda v: lambda y: v
    tab = lambda t: lambda y: soft(t, y)
    yB, top = 0.900, 1.470
    sz = list(np.linspace(1, 0, 6))
    zf = tab([(0.34, 0.985), (0.50, 1.050), (0.68, 1.045), (0.90, 0.985)])
    WB = tab([(0.34, 0.520), (0.42, 0.572), (0.55, 0.598), (0.70, 0.606), (0.90, 0.598)])
    fl = [(1.2, 0.94), (0.8, 0.985), (0.4, 1.0), (0.1, 1.0)]
    B = Shell([0.34, 0.42, 0.52, 0.64, 0.76, 0.90], zf, con(0.170), WB, sz, fl, con(0.20), con(0.05), con(0.17), con(0.012), 0.74, 0.93)
    S = B.S
    fz = B.side
    k = dict(gap=0.005, r=0.0025, depth=0.020, a=7, hmax=0.18, ds=0.06, crease=True)
    gf = tab([(0.90, 0.985), (1.1, 0.925), (1.3, 0.850), (1.47, 0.765)])
    WG = tab([(0.90, 0.598), (1.1, 0.586), (1.3, 0.560), (1.47, 0.515)])
    G = Shell(
        np.linspace(yB - 0.002, top, 6),
        gf,
        tab([(0.90, 0.170), (1.47, 0.195)]),
        WG,
        sz,
        fl,
        con(0.12),
        con(0.05),
        con(0.13),
        con(0.012),
        0.84,
        0.93,
    )
    g = G.S
    side = G.side
    kg = dict(k, depth=0.026)
    P = lambda sh, lp, **q: res["paint"].extend(both(panel(sh, lp, "paint", **dict(k, **q))))
    v0 = lambda y: (0, B.front([(0, y)])[0][1])
    v1 = lambda sh, y: (1, sh.back([(0, y)])[0][1])
    one = lambda p: fz([p])[0]
    # nose, cut out over the wheel; door; back wall
    arch = B.front(
        half(
            path2(
                [(-0.150, 0.335), (-0.140, 0.400), (-0.080, 0.462), (0, 0.478), (0.080, 0.462), (0.140, 0.400), (0.150, 0.335)],
                [(0.150, 0.335), (-0.150, 0.335)],
                r=0,
            )
        )
    )
    arch = arch[S(arch[:, 0], arch[:, 1])[:, 1] > 0.345]
    arch = arch if arch[0, 0] < arch[-1, 0] else arch[::-1]
    arch[0, 0] = 0
    arch = arch[np.r_[True, arch[1:, 0] > 1e-4]]
    P(
        S,
        chain(
            arch,
            run(arch[-1], one((0.700, 0.345)), 24),
            fz(run((0.700, 0.345), (0.700, yB - 0.002), 16)),
            run(one((0.700, yB - 0.002)), v0(yB - 0.002), 30),
            run(v0(yB - 0.002), arch[0], 12),
        ),
        center=True,
    )
    P(
        S,
        chain(
            fz(run((0.245, 0.400), (0.700, 0.400), 16)),
            fz(run((0.700, 0.400), (0.700, yB - 0.002), 14)),
            fz(run((0.700, yB - 0.002), (0.245, yB - 0.002), 16)),
            fz(run((0.245, yB - 0.002), (0.245, 0.400), 14)),
        ),
    )
    P(
        S,
        chain(
            fz(run((0.245, 0.345), (0.700, 0.345), 14)),
            fz(run((0.700, 0.345), (0.700, 0.400), 4)),
            fz(run((0.700, 0.400), (0.245, 0.400), 14)),
            fz(run((0.245, 0.400), (0.245, 0.345), 4)),
        ),
        mat="paint",
    ) if False else None
    res["black"] += both(
        panel(
            S,
            chain(
                fz(run((0.245, 0.345), (0.700, 0.345), 14)),
                fz(run((0.700, 0.345), (0.700, 0.400), 4)),
                fz(run((0.700, 0.400), (0.245, 0.400), 14)),
                fz(run((0.245, 0.400), (0.245, 0.345), 4)),
            ),
            "plastic_black",
            **k,
        )
    )
    P(
        S,
        chain(
            run(one((0.245, 0.345)), v1(B, 0.345), 20),
            run(v1(B, 0.345), v1(B, yB - 0.002), 8),
            run(v1(B, yB - 0.002), one((0.245, yB - 0.002)), 20),
            fz(run((0.245, yB - 0.002), (0.245, 0.345), 12)),
        ),
        center=True,
    )
    # upper half: screen frame, door frame, back with its small window
    wx = lambda y: float(np.interp(y, [0.93, 1.41], [0.500, 0.435]))
    T0 = lambda z: side([(z, top - 0.001)])[0]
    B0 = lambda z: side([(z, yB - 0.001)])[0]
    pil = side(curve([(0.700, yB - 0.001), (0.690, 1.05), (0.640, 1.22), (0.560, 1.40), (0.530, 1.455)], 24))
    inner = G.front([(wx(y), y) for y in np.linspace(yB - 0.001, 1.41, 16)])
    hd = (0, G.front([(0, 1.41)])[0][1])
    P(
        g,
        chain(
            inner,
            run(inner[-1], hd, 14),
            run(hd, (0, 1), 3),
            run((0, 1), T0(0.52), 24),
            run(T0(0.52), pil[-1], 3),
            pil[::-1],
            run(pil[0], inner[0], 6),
        ),
        center=True,
        depth=0.026,
    )
    win = path2(
        [(0.295, 0.935), (0.650, 0.935)],
        [(0.650, 0.935), (0.640, 1.06), (0.598, 1.20)],
        [(0.598, 1.20), (0.520, 1.392)],
        [(0.520, 1.392), (0.300, 1.400)],
        [(0.300, 1.400), (0.295, 0.935)],
        r=0.035,
    )
    P(
        g,
        chain(run(B0(0.245), pil[0], 16), pil, run(pil[-1], T0(0.52), 3), run(T0(0.52), T0(0.245), 10), run(T0(0.245), B0(0.245), 10)),
        holes=[side(offset(win, 0.009))],
        hole_gap=0,
        depth=0.026,
    )

    def pane(fn, y0, y1, x0, x1, d, end, r=0.05):
        o = poly_r([(-x0 - d, y0 - d, r), (x0 + d, y0 - d, r), (x1 + d, y1 + d, r), (-x1 - d, y1 + d, r)])
        h = half(o)
        h = h if h[0, 1] < h[-1, 1] else h[::-1]
        q = fn(h)
        q[0, 0] = q[-1, 0] = end
        return q

    q = pane(G.back, 1.02, 1.36, 0.42, 0.38, 0.009, 1)
    P(
        g,
        chain(
            run(v1(G, yB - 0.001), B0(0.245), 24),
            run(B0(0.245), T0(0.245), 10),
            run(T0(0.245), (1, 1), 24),
            run((1, 1), q[-1], 4),
            q[::-1],
            run(q[0], v1(G, yB - 0.001), 4),
        ),
        center=True,
        depth=0.026,
    )
    gin = g.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.006))
    ring = g.displaced(lambda P, u, v: np.full(P.shape[:-1], 0.0015))
    gl_ = dict(gap=0, r=0.001, depth=0.004, a=10, hmax=0.3, ds=0.07)
    rg = dict(gap=0, r=0.006, depth=0.014, a=8, hmax=0.4, ds=0.05)
    res["black"] += both(panel(ring, side(offset(win, 0.011)), "rubber", holes=[side(offset(win, -0.008))], **rg))
    res["glass"] += both(panel(gin, side(win), "glass_side", **gl_))
    for fn, a_, e, m in ((G.front, (0.925, 1.41, 0.500, 0.435), 0, "glass_clear"), (G.back, (1.02, 1.36, 0.42, 0.38), 1, "glass_side")):
        res["black"] += both(panel(ring, chain(pane(fn, *a_, 0.012, e), pane(fn, *a_, -0.012, e)[::-1]), "rubber", center=True, **rg))
        res["glass"] += both(panel(gin, pane(fn, *a_, 0, e), m, center=True, **gl_))
    u = np.linspace(0, 1, 49)
    rim_ = g(u, np.ones(49))
    mid = 0.48 + (rim_[:, 2] - 0.48) * 0.5
    R = loft(
        [
            [(p[0] * (1 - k_), p[1] + dy, p[2] + (m - p[2]) * k_) for p, m in zip(rim_, mid)]
            for k_, dy in ((0, 0), (0.04, 0.016), (0.10, 0.028), (0.22, 0.040), (0.45, 0.049), (0.75, 0.053), (1, 0.054))
        ],
        out=(0, 1, 0),
        sym=(True, True),
    )
    c = grid(R, "paint", a=9, hmax=0.18)
    fl_ = c.P[:, 1] > top + 0.0525
    c.N[fl_] = unit(c.N[fl_] * 0.2 + A([0, 1, 0]))
    res["paint"] += both([c])
    # face: one round lamp, two small indicators, a rubber strip
    p = S(*B.front([(1e-6, 0.665)])[0]) * [0, 1, 1] + A([0, 0, 0.048])
    res["black"] += lathe(
        [(0.094, -0.10), (0.092, -0.02), (0.090, 0.012, 0.008), (0.080, 0.020, 0.004), (0.076, 0.012)],
        "chrome",
        axis="z",
        c=p,
        n=32 if L == 0 else 14,
    )
    res["lamps"] += (
        lathe([(0.077, 0.010), (0.060, 0.020, 0.03), (0, 0.026)], "glass_clear", axis="z", c=p, n=28 if L == 0 else 12)
        + [
            Chunk(c.P, -c.N, c.F, c.UV, c.mat)
            for c in lathe(
                [(0.077, 0.010), (0.060, -0.025, 0.02), (0.030, -0.045, 0.02), (0, -0.05)],
                "reflector",
                axis="z",
                c=p,
                n=24 if L == 0 else 10,
            )
        ]
        + lathe([(0.011, -0.05), (0.011, -0.02, 0.004), (0, -0.016)], "light_head", axis="z", c=p, n=8)
    )
    q, n, *_ = S.frame(*B.front([(0.400, 0.735)]).T)
    res["lamps"] += both(
        xf(
            lathe([(0.034, -0.004), (0.034, 0.006, 0.002), (0.028, 0.020, 0.008), (0, 0.024)], "glass_orange", axis="z", n=18),
            aim(n[0]),
            q[0],
        )
    )
    w = B.front(run((0, 0.540), (0.44, 0.560), 12))
    X, N, *_ = S.frame(w[:, 0], w[:, 1])
    res["black"] += both(
        tube(X + N * 0.005, 0.015, "rubber", n=12 if L == 0 else 8)
    )  # six flat faces caught a low sun one at a time, and drew a dotted line across the nose
    # bed: floor, ribbed sides on hinges, tail board
    x0, z0, z1, yf, hs = 0.625, -1.420, 0.120, 0.560, 0.300
    res["paint"] += box((x0 * 2, 0.035, z1 - z0), "paint", r=0.004, t=(0, yf - 0.018, (z0 + z1) / 2))

    def board(w_, h_):
        o = extrude(
            poly_r([(-w_ / 2, 0, 0.008), (w_ / 2, 0, 0.008), (w_ / 2, h_, 0.008), (-w_ / 2, h_, 0.008)]),
            -0.010,
            0.010,
            "paint",
            r=0.003,
            r0=0.003,
            axis="z",
        )
        for y in (0.045, h_ * 0.52, h_ - 0.035):
            o += [
                c
                for s_ in (1, -1)
                for c in xf(
                    tube([(-w_ / 2 + 0.05, y, 0), (w_ / 2 - 0.05, y, 0)], 0.011, "paint", n=6, smooth=False), None, (0, 0, s_ * 0.008)
                )
            ]
        return o

    res["paint"] += (
        both(xf(board(z1 - z0 - 0.01, hs), rot("y", 90), (x0, yf - 0.010, (z0 + z1) / 2)))
        + xf(board(x0 * 2 - 0.03, hs), None, (0, yf - 0.010, z0))
        + xf(board(x0 * 2 - 0.03, hs + 0.12), None, (0, yf - 0.010, z1))
    )
    for z in (z0 + 0.03, z1 - 0.03, (z0 + z1) / 2):
        res["black"] += both(box((0.016, 0.10, 0.035), "metal_dark", r=0.003, t=(x0 + 0.014, yf + 0.02, z)))
    res["black"] += both(box((0.020, 0.050, 0.030), "metal_brushed", r=0.004, t=(x0 + 0.010, yf + hs - 0.05, z0 + 0.012)))
    # crates of a greengrocer: slats, not a solid block
    if L < 2:
        r_ = np.random.default_rng(3)
        for cx, cz, cy, tw in (
            (-0.30, -0.95, 0, 4),
            (0.27, -0.90, 0, -3),
            (-0.28, -0.42, 0, -2),
            (-0.29, -0.93, 0.165, 7),
            (0.30, -0.36, 0, 5),
        ):
            Rc = rot("y", tw)
            q = []
            for i in range(3):
                for s_ in (-1, 1):
                    q += box((0.50, 0.040, 0.008), "wood", r=0.001, t=(0, 0.030 + i * 0.052, s_ * 0.165)) + box(
                        (0.008, 0.040, 0.33), "wood", r=0.001, t=(s_ * 0.25, 0.030 + i * 0.052, 0)
                    )
            for a_ in (-1, 1):
                for b_ in (-1, 1):
                    q += box((0.022, 0.160, 0.022), "wood", r=0.001, t=(a_ * 0.236, 0.082, b_ * 0.150))
            res["black"] += xf(q + box((0.49, 0.008, 0.32), "wood", r=0.001, t=(0, 0.010, 0)), Rc, (cx, yf + cy, cz))
            if cy or cz > -0.6:
                fruit = "fruit_orange" if tw != -2 else "fruit_green"
                n_ = 9 if L else 20
                for i in range(n_):
                    f = A([r_.uniform(-0.20, 0.20), 0.075 + r_.uniform(0, 0.055), r_.uniform(-0.125, 0.125)])
                    res["black"] += xf(
                        lathe(
                            [(0, -0.036), (0.030, -0.022, 0.02), (0.037, 0, 0.02), (0.030, 0.022, 0.02), (0, 0.036)],
                            fruit,
                            axis="y",
                            n=8,
                            a=30,
                        ),
                        Rc,
                        Rc @ f + A([cx, yf + cy, cz]),
                    )
    # what hangs below: rails, engine box, mudguards, lamps, plate
    res["under"] += (
        both(box((0.05, 0.08, 1.95), "underbody", r=0.005, t=(0.27, 0.455, -0.44)))
        + box((0.50, 0.24, 0.46), "underbody", r=0.03, t=(0.02, 0.36, -0.82))
        + box((0.86, 0.05, 0.56), "underbody", r=0.01, t=(0, 0.375, 0.46))
        + tube([(-0.46, 0.215, -0.80), (0.46, 0.215, -0.80)], 0.028, "underbody", n=8, smooth=False)
        + tube([(0.20, 0.30, -1.0), (0.24, 0.27, -1.25), (0.24, 0.27, -1.40)], 0.020, "metal_heat", n=8)
    )
    a_ = np.radians(np.linspace(8, 172, 14 if L == 0 else 7))
    yy, zz = 0.215 + 0.262 * np.sin(a_), -0.80 + 0.262 * np.cos(a_)
    X = np.stack([np.stack([np.full(len(a_), x), yy, zz], 1) for x in (0.420, 0.620)], 1)
    N = np.stack([np.stack([0 * a_, np.sin(a_), np.cos(a_)], 1)] * 2, 1)
    res["black"] += both([quads(X, N, "plastic_black"), quads(X - N * 0.006, -N, "plastic_black")])
    a_ = np.radians(np.linspace(20, 165, 12 if L == 0 else 6))
    yy, zz = 0.215 + 0.240 * np.sin(a_), 0.860 + 0.240 * np.cos(a_)
    X = np.stack([np.stack([np.full(len(a_), x), yy - 0.012 * abs(x) / 0.06, zz], 1) for x in (-0.066, -0.03, 0.03, 0.066)], 1)
    N = np.stack([np.stack([0 * a_ + x * 5, np.sin(a_), np.cos(a_)], 1) for x in (-0.066, -0.03, 0.03, 0.066)], 1)
    res["paint"] += [quads(X, N, "paint"), quads(X - unit(N) * 0.004, -N, "plastic_black")]
    for s_ in (-1, 1):
        res["black"] += box((0.018, 0.30, 0.030), "metal_dark", r=0.004, t=(s_ * 0.082, 0.330, 0.850))
        o = (s_ * 0.47, 0.470, z0 + 0.01)
        res["black"] += box((0.20, 0.085, 0.05), "plastic_black", r=0.006, t=o)
        for dx, m, b in ((-0.055, "glass_red", "reflector_red"), (0.040, "glass_orange", "reflector_orange")):
            lp = poly_r([(-0.045, -0.034, 0.005), (0.045, -0.034, 0.005), (0.045, 0.034, 0.005), (-0.045, 0.034, 0.005)])
            at = (o[0] + s_ * dx, o[1], z0 - 0.016)
            res["lamps"] += xf(extrude(lp, 0, 0.012, m, r=0.004, axis="z", caps=(False, True)), rot("y", 180), at) + xf(
                extrude(lp, 0.001, 0.002, b, r=0, axis="z", caps=(False, True)), rot("y", 180), at
            )
    Rn = rot("y", 180)
    o = (0, 0.455, z0 - 0.006)
    res["black"] += box((0.20, 0.17, 0.012), "plastic_black", r=0.004, t=(0, 0.455, z0))
    res["plate"] += xf(
        extrude(
            poly_r([(-0.0885, -0.0885, 0.006), (0.0885, -0.0885, 0.006), (0.0885, 0.0885, 0.006), (-0.0885, 0.0885, 0.006)]),
            0.001,
            0.003,
            "plate",
            r=0.0006,
            axis="z",
        ),
        Rn,
        o,
    )
    for s_ in (-1, 1):
        res["plate"] += xf(
            extrude(
                poly_r([(s_ * 0.0868, -0.086, 0.004), (s_ * 0.0868, 0.086, 0.004), (s_ * 0.066, 0.086), (s_ * 0.066, -0.086)]),
                0.003,
                0.0032,
                "plate_blue",
                r=0,
                axis="z",
                caps=(False, True),
            ),
            Rn,
            o,
        )
    # mirrors on stalks, handles, wiper
    c0 = A([0.735, 1.120, 0.700])
    m = extrude(
        poly_r([(-0.060, -0.085, 0.03), (0.060, -0.085, 0.03), (0.060, 0.085, 0.03), (-0.060, 0.085, 0.03)]),
        -0.030,
        0,
        "plastic_black",
        r=0.004,
        r0=0.02,
        axis="z",
    ) + extrude(
        poly_r([(-0.053, -0.078, 0.026), (0.053, -0.078, 0.026), (0.053, 0.078, 0.026), (-0.053, 0.078, 0.026)]),
        0,
        0.0008,
        "mirror",
        r=0,
        axis="z",
        caps=(False, True),
    )
    res["black"] += both(xf(m, rot("y", 170), c0)) + both(
        tube([(0.575, 0.960, 0.690), (0.640, 0.990, 0.700), (0.700, 1.060, 0.712), (0.728, 1.110, 0.716)], 0.008, "metal_dark", n=6)
    )
    p, n, *_ = S.frame(*fz([(0.315, 0.830)]).T)
    Rh = aim(n[0], up=(0, 1, 0))
    res["black"] += both(xf(box((0.10, 0.022, 0.020), "metal_brushed", r=0.005), Rh, p[0] + n[0] * 0.016))
    f3 = lambda x, y, d_=0.012: (lambda q: A([x, y, q[0, 2] + d_]))(g(*G.front([(abs(x) + 1e-6, y)]).T))
    res["black"] += tube([f3(0.04, 0.915, 0.02), f3(-0.10, 1.10, 0.02)], 0.006, "metal_dark", n=5, smooth=False) + tube(
        [f3(-0.02 - 0.16 * t, 0.97 + 0.27 * t, 0.008) for t in np.linspace(0, 1, 5)], 0.005, "rubber", n=4
    )
    # inside
    if L < 2:
        inn = dict(gap=0, rim=False, a=26, hmax=0.4, ds=0.12)
        inv_ = lambda ch, mat: [Chunk(c.P, -c.N, c.F, c.UV, mat) for c in ch]
        bi = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.03))
        u8 = lambda *q: chain(*q)
        res["inside"] += both(
            inv_(
                panel(
                    bi,
                    u8(
                        run((0, 0.30), (1, 0.30), 50),
                        run((1, 0.30), (1, 0.99), 6),
                        run((1, 0.99), (0, 0.99), 50),
                        run((0, 0.99), (0, 0.30), 6),
                    ),
                    "x",
                    center=True,
                    **inn,
                ),
                "trim_dark",
            )
        ) + both(inv_([grid(R.displaced(lambda P, u, v: np.full(P.shape[:-1], -0.03)), "x", a=30, hmax=0.5)], "trim_light"))
        o = res["inside"]
        o += (
            xf(cushion(0.95, 0.34, 0.10), rot("x", -4), (0, 0.56, 0.40))
            + xf(cushion(0.95, 0.40, 0.08), rot("x", 78), (0, 0.66, 0.235))
            + box((0.90, 0.20, 0.34), "trim_dark", r=0.02, t=(0, 0.48, 0.40))
        )
        c0 = A([0, 1.00, 0.72])
        n = unit(A([0, 0.75, -0.66]))
        Rw = aim(n)
        o += (
            tube([c0 + Rw @ A([0.30 * t, 0.02 - 0.05 * t * t, 0]) for t in np.linspace(-1, 1, 7)], 0.013, "metal_dark", n=6)
            + both(tube([c0 + Rw @ A([0.20, 0.0, 0]), c0 + Rw @ A([0.31, -0.035, 0])], 0.019, "rubber", n=7, smooth=False))
            + tube([c0, (0, 0.45, 0.86)], 0.03, "trim_dark", n=7, smooth=False)
            + box((0.70, 0.10, 0.12), "trim_dark", r=0.03, t=(0, 0.92, 0.86))
        )
    res["wheel"] += [c.xf(np.diag([0.72, 0.772, 0.772])) for c in steel_wheel(R=0.278, W=0.142, rim=0.176)]
    META["car"] = dict(wheels={"front": (0, 0.215, 0.860), "rl": (0.515, 0.215, -0.80), "rr": (-0.515, 0.215, -0.80)})
    return res


# ------------------------------------------------------------------ shared: cabin, floor, wheel wells
def cushion(w, d, h, crown=0.02, mat="cloth"):
    """Seat cushion lying flat: width along X, depth along Z, height up."""
    st = []
    for z, k in ((-d / 2, 0.0), (-d / 2 + 0.02, 0.75), (-d / 4, 1), (d / 4, 1), (d / 2 - 0.02, 0.8), (d / 2, 0.0)):
        hh = h * (0.35 + 0.65 * k)
        st.append(
            [(0, hh + crown * k, z), (w * 0.30, hh + crown * k * 0.7, z), (w / 2 - 0.02, hh, z), (w / 2, hh * 0.6, z), (w / 2 - 0.01, 0, z)]
        )
    return both([grid(loft(st, out=(0, 1, 0), sym=(True, False)), mat, a=16, hmax=0.12)])


def cabin(res, dash_z, seat_z, rear_z, floor, width, belt, roof=1.387):
    o = res["inside"]
    w = width
    # dashboard: a shelf with a rolled front and a binnacle
    st = [
        [(0, y, z), (w * 0.5, y, z - 0.01), (w * 0.97, y - 0.01, z - 0.04)]
        for y, z in (
            (belt + 0.005, dash_z + 0.06),
            (belt - 0.005, dash_z - 0.10),
            (belt - 0.03, dash_z - 0.15),
            (belt - 0.10, dash_z - 0.13),
            (belt - 0.22, dash_z - 0.10),
            (belt - 0.30, dash_z + 0.02),
        )
    ]
    o += both([grid(loft(st, out=(0, 1, -1), sym=(True, False)), "trim_dark", a=16, hmax=0.3)])
    o += box((0.34, 0.10, 0.12), "trim_dark", r=0.02, t=(0.33, belt + 0.02, dash_z - 0.10))
    # steering wheel, on the left
    c = A([0.33, belt - 0.02, dash_z - 0.30])
    n = unit(A([0, 0.42, -1]))
    Rw = aim(n)
    t = np.linspace(0, 2 * math.pi, 41)
    ring = [c + Rw @ A([0.185 * math.cos(q), 0.185 * math.sin(q), 0]) for q in t]
    o += tube(ring, 0.013, "rubber", n=7, caps=False, a=20) + xf(
        lathe([(0.055, -0.02), (0.055, 0.012, 0.008), (0, 0.016)], "trim_dark", axis="z", n=14), Rw, c
    )
    for q in (-0.35, math.pi + 0.35, -math.pi / 2):
        o += tube([c, c + Rw @ A([0.18 * math.cos(q), 0.18 * math.sin(q), 0])], 0.011, "trim_dark", n=5, smooth=False)
    o += tube([c, c - n * 0.28], 0.022, "trim_dark", n=6, smooth=False)
    # seats
    for x in (0.33, -0.33):
        o += (
            xf(cushion(0.47, 0.50, 0.13), rot("x", -6), (x, floor + 0.20, seat_z))
            + xf(cushion(0.45, 0.56, 0.10), rot("x", 74), (x, floor + 0.32, seat_z - 0.30))
            + xf(cushion(0.26, 0.16, 0.07), rot("x", 78), (x, floor + 0.83, seat_z - 0.43))
        )
        o += (
            box((0.38, 0.20, 0.40), "trim_dark", r=0.01, t=(x, floor + 0.10, seat_z))
            + tube(
                [(x - 0.06, floor + 0.72, seat_z - 0.42), (x - 0.06, floor + 0.86, seat_z - 0.45)], 0.006, "metal_dark", n=5, smooth=False
            )
            + tube(
                [(x + 0.06, floor + 0.72, seat_z - 0.42), (x + 0.06, floor + 0.86, seat_z - 0.45)], 0.006, "metal_dark", n=5, smooth=False
            )
        )
    if rear_z is not None:
        o += xf(cushion(1.16, 0.46, 0.14), rot("x", -5), (0, floor + 0.20, rear_z + 0.24)) + xf(
            cushion(1.18, 0.52, 0.11), rot("x", 72), (0, floor + 0.32, rear_z - 0.02)
        )
    # floor and the shelf behind the bench
    if rear_z is not None:
        o += box((1.14, 0.015, 0.50), "trim_dark", r=0.004, t=(0, belt - 0.055, rear_z - 0.40))
    else:  # a van: wall behind the seats
        o += box((w * 2 - 0.12, roof - floor - 0.06, 0.02), "trim_light", r=0.004, t=(0, (roof + floor) / 2, seat_z - 0.60))
    o += box((w * 2 - 0.02, 0.02, 2.2), "trim_dark", r=0.002, t=(0, floor, seat_z - 0.33)) + box(
        (0.12, 0.10, 0.9), "trim_dark", r=0.02, t=(0, floor + 0.05, 0.1)
    )
    o += tube([(0, floor + 0.1, dash_z - 0.30), (0, floor + 0.30, dash_z - 0.36)], 0.008, "metal_dark", n=6, smooth=False) + lathe(
        [(0, 0), (0.020, 0.004, 0.004), (0.020, 0.035, 0.010), (0, 0.042)], "rubber", axis="y", c=(0, floor + 0.29, dash_z - 0.36), n=10
    )
    # rear-view mirror
    o += box((0.20, 0.055, 0.02), "trim_dark", r=0.008, t=(0, roof - 0.10, dash_z - 0.315))


def underbody(res, zf, zr, R, W, floor, front, rear, half, nose=0.36, wells=(0.055, 0.055), skin=None, inner=None):
    o = res["under"]
    o += (
        box((half * 2 - 0.10, 0.04, zf - zr - 2 * R - 0.16), "underbody", r=0.01, t=(0, floor, (zf + zr) / 2))
        + box((half * 2 - nose, 0.16, front - zf + 0.30), "underbody", r=0.02, t=(0, floor + 0.08, (front + zf - 0.30) / 2))
        + box((half * 2 - nose, 0.16, zr - rear + 0.30), "underbody", r=0.02, t=(0, floor + 0.10, (rear + zr + 0.30) / 2))
    )
    n = {0: 14, 1: 8, 2: 6}[LEVEL[0]]
    rw = R + 0.072
    for z, out in ((zf, wells[0]), (zr, wells[1])):
        a = np.radians(np.linspace(14, 166, n + 1))
        yy = R + rw * np.sin(a)
        zz = z + rw * np.cos(a)
        x0, x1 = half - 0.24, half + out
        if skin:  # reach the sheet itself, all along the arch
            x0 = inner[z]
            x1 = skin(yy, zz) - 0.010
        P = np.stack([np.stack([np.zeros(n + 1) + x, yy, zz], 1) for x in (x0, x1)], 1)
        N = np.stack([np.stack([0 * a, -np.sin(a), -np.cos(a)], 1)] * 2, 1)
        o += both([quads(P, N, "underbody")])
        c = np.vstack([[x0, R, z], P[:, 0]])
        o += both([Chunk(c, np.tile([1.0, 0, 0], (n + 2, 1)), [(0, 1 + i, 2 + i) for i in range(n)], c[:, 1:], "underbody")])
    o += tube([(-half + 0.1, R, zr), (half - 0.1, R, zr)], 0.03, "underbody", n=8, smooth=False)


# ------------------------------------------------------------------ assembly
SPECS = {"panda": panda, "hatch": lambda: build_car(HATCH), "city": lambda: build_car(CITY), "van": lambda: build_car(VAN), "ape": ape}
LODQ = {0: 0.22, 1: 0.07, 2: 0.02}
GLASS = ("glass", "glass_rear")


def assemble(name, lod=0):
    import bpy
    import materials

    LEVEL[0], Q[0] = lod, LODQ[lod]
    parts = SPECS[name]()
    W = META["car"]["wheels"]
    by = {}
    for g, ch in parts.items():
        by.setdefault(g if g.startswith("sign") or g == "wheel" and lod == 0 else "body", []).extend(
            ch if g != "wheel" or lod == 0 else [c.xf(None if p[0] >= 0 else np.diag([-1.0, 1, -1]), p) for p in W.values() for c in ch]
        )
    w_ = {"wheel": by.pop("wheel")} if "wheel" in by else {}
    materials.orient(by)
    w_ and materials.orient(w_, outer=True)
    by.update(w_)
    if lod:
        by = {n: materials.slim(ch, lod) for n, ch in by.items() if not (n.startswith("sign") and lod == 2)}
    wheel = by.pop("wheel", None)
    by = materials.cull(by, need=(0, 0.08, 0.15)[lod])
    by.update({"wheel": wheel} if wheel else {})
    col = bpy.context.scene.collection
    root = bpy.data.objects.new("root", None)
    col.objects.link(root)
    ob = {}
    for n, ch in by.items():
        me = K.to_mesh(n, ch)
        for m, p in [("wheel_" + w, p) for w, p in W.items()] if n == "wheel" else [(n, (0, 0, 0))]:
            o = bpy.data.objects.new(m, me)
            col.objects.link(o)
            o.parent = root
            o.location = (p[0], -p[2], p[1])
            ob[m] = o
            if p[0] < 0:  # the right hand wheels are the same wheel turned round
                o.rotation_euler = (0, 0, math.pi)
    materials.variant(name)
    bpy.context.scene["vehicle"] = name
    print(
        "TRIS",
        name,
        "lod",
        lod,
        sum(K.tris(c) * (4 if n == "wheel" else 1) for n, c in by.items()),
        {g: K.tris(c) for g, c in parts.items()},
    )
    return ob


if __name__ == "__main__":
    import bpy
    import materials

    a = sys.argv[sys.argv.index("--") + 1 :]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    assemble(a[0], int(opt("--lod", 0)))
    materials.apply()
    print("BUILD", round(time.time() - t, 1), "s")
    if "--save" in a:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--save")), compress=True)
