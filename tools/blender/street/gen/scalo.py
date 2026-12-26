"""The first minute of San Lorenzo: out of a tunnel, under the flyover, along the wall of the goods yard.
Concrete that remembers its boards, arches bricked up by somebody else, and under the bridge what the market leaves behind."""

import numpy as np
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
from shapely import affinity
from .mesh import UP, v3, unit, hexrgb
from . import parts as K, skin, campus
from .parts import X, Y, Z, col
from .ground import polys, earclip


class Flat:
    """A wall of its own, for whoever is not a house: same questions as `palazzo.Wall`."""

    def __init__(s, S, ch, O, U, w, N, g0, g1, tint, age=0.4, dens=6, uvo=(0, 0)):
        s.S, s.ch, s.O, s.U, s.w, s.N, s.g0, s.g1, s.tint, s.age, s.dens, s.uvo = (
            S,
            ch,
            np.asarray(O, float),
            U,
            w,
            N,
            g0,
            g1,
            tint,
            age,
            dens,
            np.array(uvo, float),
        )
        s.holes = []
        s.yaw = float(np.arctan2(N[0], N[2]))

    def at(s, u, y, o=0.0):
        return s.O + s.U * u + UP * y + s.N * o

    def part(s, name, build, u, y, o=0.0, color="#ffffff", scale=1, seed=None):
        s.S.parts.place(name, build, s.at(u, y, o), s.yaw, scale, color, float(s.S.rng.random()) if seed is None else seed)


def frames(S, w):
    """The straight pieces of a wall, seen from its road: (start, along, length, outward)."""
    pts = np.array(w["pts"], float)
    for a, b in zip(pts, pts[1:]):
        L = np.linalg.norm(b - a)
        if L < 0.05 or not S.near((a + b) / 2, L / 2 + 6):
            continue
        U = (b - a) / L
        m = (a + b) / 2
        r = min(S.plan.roads.values(), key=lambda r: abs(r.project(m[None])[1][0]))
        c = r.at(r.project(m[None])[0][0])[0]
        N = np.array([-U[1], U[0]])
        N = -N if N @ (c - m) < 0 else N
        if np.cross(v3(U[0], 0, U[1]), UP) @ v3(N[0], 0, N[1]) < 0:
            a, b, U = b, a, -U
        yield a, U, L, N


def sheet(o, off, u0, y0, w, h, damp=None, dens=None):
    return skin.Sheet(o, off, u0, y0, o.S.bag.atlas.chart(w, h, dens or o.dens), o.tint, [], damp)


SOOT = (0.70, 0.735, 0.735)


def railway(S, w, seed):
    """The wall of the yard, 1890: buttresses, blind arches that somebody closed one by one, water that comes through and leaves its salt."""
    rng = np.random.default_rng(500 + seed)
    th, H, BAY = 0.8, w["h"], 6.2
    for a, U, L, N in frames(S, w):
        U3, N3 = v3(U[0], 0, U[1]), v3(N[0], 0, N[1])
        n = max(1, round(L / BAY))
        step = L / n
        back = None
        for i in range(n):
            p = a + U * step * i
            q = p + U * step
            g0, g1 = float(S.plan.y(*p)), float(S.plan.y(*q))
            g = min(g0, g1)
            ch = S.chunk([(p + q) / 2])
            near = min(np.linalg.norm(r.at(r.project(((p + q) / 2)[None])[0][0])[0] - (p + q) / 2) for r in S.plan.roads.values()) < 16
            o = Flat(S, ch, v3(p[0], 0, p[1]) + N3 * th / 2, U3, step, N3, g0, g1, SOOT, 0.45, 7 if near else 4, (i * step + seed * 3.7, 0))
            D = skin.Damp(int(rng.integers(1e4)), rng.uniform(0.7, 1.5), 0.9)
            D.splash = 0.85, 0.62
            top = g + H
            for _ in range(int(rng.integers(3, 7))):
                D.run(rng.uniform(0.2, step - 0.2), H - 0.05, rng.uniform(0.8, 2.6), rng.uniform(0.10, 0.22), rng.uniform(0.25, 0.55))
            for _ in range(int(rng.integers(0, 3))):
                D.run(
                    rng.uniform(0.6, step - 0.6),
                    rng.uniform(1.4, 2.8),
                    rng.uniform(0.6, 1.3),
                    rng.uniform(0.12, 0.25),
                    -rng.uniform(0.25, 0.5),
                )  # salt comes out, and runs too
            face = sheet(o, 0, 0, g - 0.5, step, H + 0.5, D)
            arch = near and step > 5 and rng.random() < 0.95 and H < 5.5
            full = sbox(0, g - 0.5, step, top)
            if arch:
                c, hw, sp = step / 2, 2.05, g + 1.75 + rng.uniform(-0.1, 0.1)
                rise = min(1.35, top - sp - 0.75)
                t = np.linspace(0, np.pi, 19)
                open_ = Polygon([(c - hw, g - 0.5), (c + hw, g - 0.5), *[(c + hw * np.cos(k), sp + rise * np.sin(k)) for k in t]])
                full = full.difference(open_.buffer(0.0))
                d = rng.uniform(0.10, 0.20)
                kind = int(rng.integers(4))
                mat, tint = (
                    ("tuff", (0.86, 0.90, 0.92)),
                    ("brick", (0.80, 0.84, 0.80)),
                    ("plaster", (0.68, 0.64, 0.565)),
                    ("tuff", (0.94, 0.97, 0.98)),
                )[kind]
                D2 = skin.Damp(int(rng.integers(1e4)), rng.uniform(0.8, 1.6), 0.8)
                D2.splash = 0.85, 0.55
                fill = sheet(o, -d, c - hw, g - 0.5, 2 * hw, sp + rise - g + 0.5, D2)
                fill.o = Flat(S, ch, o.O, U3, step, N3, g0, g1, tint, 0.45, o.dens, (rng.uniform(0, 20), rng.uniform(0, 1)))
                fill.tint = np.array(tint)
                fill.own(open_, mat, tint, 0.42)
                ring = [(np.cos(k), np.sin(k)) for k in np.linspace(0, np.pi, 34)]  # two rows of bricks on edge, each its own red
                for k, (A, B) in enumerate(zip(ring, ring[1:])):
                    e = 0.008
                    P = [(c + (hw + r) * x, sp + (rise + r) * y) for (x, y), r in ((A, 0), (A, 0.30), (B, 0.30), (B, 0))]
                    m = np.mean(P, 0)
                    P = [tuple(m + (np.array(z) - m) * (1 - e * 4)) for z in P]
                    s = rng.uniform(0.50, 0.84)
                    P3 = [o.at(x, y, 0.018) for x, y in P]
                    F = [(0, 1, 2), (0, 2, 3)]
                    F = F if np.cross(P3[1] - P3[0], P3[2] - P3[0]) @ N3 > 0 else [f[::-1] for f in F]
                    S.bag.add(
                        ch,
                        "brick",
                        P3,
                        N3,
                        F,
                        [(0, 0), (0.27, 0), (0.27, 0.065), (0, 0.065)],
                        (s, s * 1.02, s * 1.02, 0.5),
                        (0, 0, 0, 0),
                        [(x - 0, y - g + 0.5) for x, y in P],
                        face.chart + skin.LENT,
                    )
                R = np.array(open_.exterior.coords)[1:]
                for A, B in zip(R, R[1:]):  # thickness of the arch
                    t2 = B - A
                    l = np.linalg.norm(t2)
                    if l > 0.01:
                        nn = np.array([t2[1], -t2[0]]) / l
                        nn = nn if nn @ (np.array([c, sp]) - (A + B) / 2) > 0 else -nn
                        P3 = [o.at(*A), o.at(*B), o.at(*B, -d), o.at(*A, -d)]
                        n3 = U3 * nn[0] + UP * nn[1]
                        F = [(0, 1, 2), (0, 2, 3)]
                        F = F if np.cross(P3[1] - P3[0], P3[2] - P3[0]) @ n3 > 0 else [f[::-1] for f in F]
                        S.bag.add(
                            ch,
                            "brick",
                            P3,
                            n3,
                            F,
                            [(0, 0), (l, 0), (l, d), (0, d)],
                            (0.5, 0.52, 0.52, 0.6),
                            (0, 0, 0, 0),
                            [(0, 0), (l, 0), (l, d), (0, d)],
                            S.bag.atlas.chart(l, d, 5),
                        )
                if kind == 2:
                    fill.lie(rng, c, g, sp)
                if rng.random() < 0.5:
                    S.parts.place(
                        f"grass{int(rng.integers(2))}",
                        *(lambda gr: (gr.tuft("grass", 60, 4),))(__import__("gen.green", fromlist=["tuft"])),
                        o.at(c + rng.uniform(-1.6, 1.6), g + 0.02, -d + 0.05),
                        rng.uniform(0, 6),
                        rng.uniform(0.5, 0.9),
                        "#ffffff",
                        rng.random(),
                    )
            face.own(full, "brick", SOOT, 0.42)
            if near:
                for _ in range(rng.poisson(1.3)):
                    t = int(rng.choice([8, 9, 10, 11, 6, 7]))
                    q = rng.uniform(0.9, 2.0)
                    (face if not arch else fill).tag(t, step / 2 + rng.uniform(-0.8, 0.8), g + rng.uniform(0.9, 1.7), q, q * 0.8)
            # buttress with a sloping head
            bw = 0.92
            bh = H - rng.uniform(0.65, 0.8)
            bo = o.at(0, g, 0.14)
            close = near and (p + q)[1] / 2 < 34
            if close:
                shaft(S, "rich_" + ch, bo, U3, N3, bw, bh, i * step, seed + i)
            low = "lite_" + ch if close else ch  # a phone keeps the plain box
            S.bag.box(
                low,
                "brick",
                bo + UP * (bh / 2 - 0.2),
                U3,
                UP,
                N3,
                (bw, bh + 0.4, 0.30),
                bevel=0.012,
                tint=(*np.array(SOOT) * rng.uniform(0.9, 1.0), 0.5),
                mask=(0.3, 0.2, 0.2, 0),
                dens=7,
                faces="flr",
                uv0=(i * step, 0),
            )
            fine(S, low, 3)
            S.bag.box(
                ch,
                "sill",
                bo + UP * (bh + 0.10) + N3 * -0.01,
                U3,
                unit(UP * 0.8 + N3 * 0.6),
                unit(N3 * 0.8 - UP * 0.6),
                (bw + 0.06, 0.07, 0.52),
                bevel=0.012,
                tint=(0.50, 0.47, 0.41, 0.8),
                mask=(0.3, 0, 0.2, 0),
                dens=6,
                faces="uflrd",
            )
            if close:
                arris(S, ch, bo + N3 * 0.15, U3, N3, bw, bh, np.random.default_rng(seed * 100 + i))
            if near and rng.random() < 0.55:
                t = int(rng.choice([8, 10, 11]))
                S.decal(t, bo + UP * rng.uniform(1.1, 1.8) + N3 * 0.158, U3, UP, 0.8, 0.64)
            m = rng.uniform(1.05, 1.35)
            x = 0.0
            while x < step - 0.05:
                l = min(rng.uniform(0.9, 1.5), step - x)
                l = step - x if step - x - l < 0.4 else l
                S.bag.box(
                    ch,
                    "sill",
                    o.at(x + l / 2, top + 0.075 + rng.normal(0, 0.006), -th / 2 + rng.normal(0, 0.006)),
                    unit(U3 + UP * rng.normal(0, 0.004)),
                    UP,
                    N3,
                    (l - 0.008, 0.17, th + 0.16),
                    bevel=0.028,
                    tint=(*np.array((0.54, 0.505, 0.44)) * rng.uniform(0.78, 1.05), 0.8),
                    mask=(0.3, 0, 0.3, rng.random()),
                    dens=6,
                    faces="uflrd",
                    uv0=(rng.uniform(0, 9), 0),
                )
                x += l
            if near:
                for _ in range(rng.poisson(5)):
                    v = int(rng.integers(2))
                    dry = rng.random() < 0.6
                    S.parts.place(
                        f"{'straw' if dry else 'grass'}{v}",
                        tufts(dry, v),
                        o.at(rng.uniform(0, step), top + 0.14, -th / 2 + rng.uniform(-0.3, 0.3)),
                        rng.uniform(0, 6),
                        (rng.uniform(0.4, 0.8), rng.uniform(0.35, 0.75), rng.uniform(0.4, 0.8)) if dry else rng.uniform(0.6, 1.3),
                        "#ffffff",
                        rng.random(),
                    )
                if rng.random() < 0.33:
                    S.over(o.at(0, 0, -th / 2) * v3(1, 0, 1), U3, N3, step * 0.5, top + 0.1, rng)
            elif H > 3 and rng.random() < 0.35:
                S.over(o.at(0, 0, -th / 2) * v3(1, 0, 1), U3, N3, step * 0.6, top + 0.1, rng)
        # where the wall stops one sees how thick it is: a pier of bricks closes it, as wide as it is deep
        for u, q in ((0, a), (L, a + U * L)):
            if any(np.hypot(*(np.array(z) - q)) < 0.4 for k in S.plan.d["walls"] if k is not w for z in k["pts"]) or not S.near(q, 4):
                continue
            g = float(S.plan.y(*q))
            O = v3(q[0], g, q[1]) + U3 * (0.22 if u else -0.22)
            ch = S.chunk([q])
            S.bag.box(
                ch,
                "brick",
                O + UP * (H / 2 - 0.1),
                U3,
                UP,
                N3,
                (0.5, H + 0.36, th + 0.12),
                bevel=0.012,
                tint=(*np.array(SOOT) * 0.96, 0.6),
                mask=(0.3, 0.25, 0.2, 0),
                dens=7,
                faces="flrb",
                uv0=(u, 0),
            )
            fine(S, ch, 4)
            S.bag.box(
                ch,
                "sill",
                O + UP * (H + 0.13),
                U3,
                UP,
                N3,
                (0.62, 0.20, th + 0.26),
                bevel=0.03,
                tint=(0.48, 0.45, 0.39, 0.8),
                mask=(0.3, 0, 0.3, 0.4),
                dens=6,
                faces="uflrbd",
            )
        if L > 40:  # the water main of the yard, on brackets
            g = float(S.plan.y(*a))
            k = max(1, round(L / 3))
            U_, yaw = L / k, float(np.arctan2(N[0], N[1]))
            for j in range(k):
                c = a + U * U_ * j
                S.parts.place(
                    "pipemain",
                    main,
                    v3(c[0], float(S.plan.y(*c)) + H - 0.62, c[1]) + N3 * (th / 2 + 0.30),
                    yaw,
                    (U_ / 3, 1, 1),
                    "#ffffff",
                    rng.random(),
                )


def shaft(S, ch, c, U, N, w, h, u0, seed):
    """The three faces of a buttress one rides past, dark where the street splashes them."""
    ys = np.array([-0.4, 0.08, 0.32, 0.62, 1.1, h])
    D = skin.Damp(seed + 70, 0.8, 0.5)
    D.splash = 0.8, 0.62
    W = [np.linspace(0, w, 3), np.array([0, 0.30]), np.array([0, 0.30])]
    for x, O, u, n in (
        (W[0], c - U * w / 2 + N * 0.15, U, N),
        (W[1], c - U * w / 2 - N * 0.15, N, -U),
        (W[2], c + U * w / 2 + N * 0.15, -N, U),
    ):
        a, b = (q.ravel() for q in np.meshgrid(x, ys))
        m = len(x)
        P = O + a[:, None] * u + b[:, None] * UP
        T = np.ones((len(a), 4)) * 0.5
        T[:, :3] = np.clip(np.array(SOOT) * 0.95 * D(a + u0, np.maximum(b, 0)) ** (1 / 2.2), 0.02, 1)
        f = np.array(
            [
                t
                for j in range(len(ys) - 1)
                for i in range(m - 1)
                for k in [j * m + i]
                for t in ((k, k + 1, k + m + 1), (k, k + m + 1, k + m))
            ]
        )
        f = f if np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]]) @ n > 0 else f[:, ::-1]
        S.bag.add(
            ch,
            "brick",
            P,
            n,
            f,
            np.stack([a + u0, b], 1) * skin.BRICKS,
            T,
            np.stack([0 * a + 0.3, np.clip(1 - b / 0.7, 0.1, 1), 0 * a + 0.2, 0 * a], 1),
            np.stack([a, b + 0.4], 1),
            S.bag.atlas.chart(x[-1], h + 0.4, 7),
        )


def arris(S, ch, c, U, N, w, h, rng):
    """The two edges of a buttress, brick by brick, header and stretcher in turn: each goes round the corner, some have lost it. Not on a phone."""
    y, k = 0.02, 0
    while y < h - 0.06:
        for sg in (-1, 1):
            if rng.random() < 0.16:
                continue
            a, b = (0.265, 0.125) if (k + (sg > 0)) % 2 else (0.125, 0.265)
            a, b = a * rng.uniform(0.9, 1.05), min(b, 0.27)
            out = rng.uniform(0.004, 0.013)
            t = (
                np.array([(0.300, 0.172, 0.108), (0.335, 0.215, 0.135), (0.25, 0.145, 0.09)][int(rng.choice(3, p=[0.6, 0.25, 0.15]))])
                * rng.uniform(0.40, 0.58)
                * (1 - 0.5 * np.exp(-y / 0.35))
            )  # as sooty as the wall
            S.bag.box(
                "farb" + ch,
                "cement",
                c + U * sg * (w / 2 - a / 2 + out) + N * (out - b / 2) + UP * (y + 0.028),
                U,
                UP,
                N,
                (a, 0.054, b),
                bevel=0,
                tint=(*(t ** (1 / 2.2)), 0.5),
                mask=(0, 0.3 * np.exp(-y / 0.4), 0, 0),
                dens=5,
                faces="fu" + ("r" if sg > 0 else "l"),
                uv0=tuple(rng.uniform(0, 2.5, 2)),
            )
        y += 0.066
        k += 1


def fine(S, ch, n):
    """The last `n` faces that were built get bricks of the right size."""
    l = S.bag.items[(ch, "brick")]
    for k in range(-n, 0):
        q = list(l[k])
        q[3] = q[3] * skin.BRICKS
        l[k] = tuple(q)


def tufts(dry, v):
    from .green import tuft

    return tuft("dry", 80 + v, 4, 1.25, 0.8) if dry else tuft("grass", 60 + v, 4)


def main(p):
    T = dict(tint=col("#5b4a3f"), own=0, rough=0.7, grime=1)
    p.tube([(0, 0, 0.12), (3, 0, 0.12)], 0.075, 9, **T)
    p.tube([(1.42, 0, 0.12), (1.58, 0, 0.12)], 0.098, 9, **T)
    p.tube([(1.47, 0, 0.12), (1.53, 0, 0.12)], 0.125, 9, **T)
    for x in (0.4, 2.5):
        p.box((x, -0.09, -0.05), (0.05, 0.03, 0.46), faces="udlrf", **T)
        p.box((x, 0.0, 0.12), (0.035, 0.19, 0.19), faces="lrf", **T)


def foot(S, O, U3, N3, step, g0, g1, uv0, seed):
    """Under the painted wall: a skirt of cement, laid and relaid, dark at the bottom."""
    rng = np.random.default_rng(3300 + seed)
    ch = S.chunk([(O + U3 * step / 2)[[0, 2]]])
    o = Flat(S, ch, O, U3, step, N3, g0, g1, (0.50, 0.475, 0.43), 0.4, 7, uv0)
    D = skin.Damp(seed + 50, 0.55, 0.5, 0.8)
    y0, y1 = min(g0, g1) - 0.4, max(g0, g1) + 0.56
    A = skin.wall(o, y0, y1, "cement", o.tint, damp=D, fine=y1, off=0.07, foot=0.1)
    S.bag.sweep(
        ch,
        "cement",
        [o.at(0, y1), o.at(step, y1)],
        [(0.07, 0), (0.055, 0.03), (0, 0.075)],
        side=N3,
        tint=(0.44, 0.42, 0.38, 0.5),
        dens=6,
        uv0=uv0,
    )
    # nobody touches the picture, out of respect or fear. The cement under it is everybody's
    own = np.random.default_rng(9100 + seed)
    for u in np.arange(0.9, step - 0.8, 1.5):
        if own.random() < 0.62:
            q = own.uniform(0.62, 0.98)
            A.tag(
                int(own.choice([8, 9, 10, 11])),
                float(u + own.uniform(-0.3, 0.3)),
                g0 + (g1 - g0) * u / step + 0.30 + own.uniform(-0.03, 0.05),
                q,
                q / 2,
            )


def poured(S, ch, O, U, N, w, h, g, tint, damp, rng, dens=8, plank=0.25):
    """A face of concrete with the boards of its mould still on it: every plank a little in or out, a fin of cement where two met."""
    n = max(3, round(w / plank))
    e = 0.012
    us, off, nx = [], [], []
    d = rng.uniform(-0.004, 0.004, n)
    for k in range(n):
        a, b = k * w / n, (k + 1) * w / n
        us += [a + e * 0.4, a + e, b - e, b - e * 0.4]
        off += [0.007, d[k], d[k], 0.007 if rng.random() < 0.6 else -0.004]
        nx += [-0.75, 0, 0, 0.75]
    us[0], us[-1] = 0, w
    off[0] = off[-1] = 0
    nx[0] = nx[-1] = 0
    lift = 1.22
    ys = sorted(
        {
            round(y, 3)
            for y in [*np.arange(0, min(h, 2.6), 0.33), *np.arange(2.6, h, 0.9), h]
            + [z for k in range(1, int(h / lift) + 1) for z in (k * lift - 0.012, k * lift, k * lift + 0.012) if z < h]
        }
    )
    us, off, nx, ys = map(np.array, (us, off, nx, ys))
    a, b = np.meshgrid(us, ys)
    r = np.abs(((b + lift / 2) % lift) - lift / 2) < 0.004
    O3 = np.tile(off, (len(ys), 1)) + np.where(r, 0.008, 0)
    P = np.asarray(O) + a.ravel()[:, None] * U + b.ravel()[:, None] * UP + O3.ravel()[:, None] * N
    Nn = N + np.tile(nx, len(ys))[:, None] * U * 0.8
    Nn /= np.linalg.norm(Nn, axis=1)[:, None]
    m = len(us)
    F = [
        t
        for j in range(len(ys) - 1)
        for i in range(m - 1)
        for t in ((j * m + i, j * m + i + 1, (j + 1) * m + i + 1), (j * m + i, (j + 1) * m + i + 1, (j + 1) * m + i))
    ]
    tone = np.repeat(rng.uniform(0.88, 1.08, n), 4)
    T = np.tile(np.append(tint, 0.45), (len(P), 1))
    k = damp(a.ravel(), b.ravel()) * np.tile(tone, len(ys))[:, None]
    T[:, :3] = np.clip(T[:, :3] * k ** (1 / 2.2), 0.02, 1)
    S.bag.add(
        ch,
        "cement",
        P,
        Nn,
        F,
        np.stack([a.ravel(), b.ravel() + g], 1),
        T,
        (0.1, 0.12, 0.1, 0),
        np.stack([a.ravel(), b.ravel()], 1),
        c := S.bag.atlas.chart(w, h, dens),
    )
    return c


def viaduct(S, b):
    """The flyover. It drips from every joint, and each drip has drawn its line."""
    P = np.array(b["poly"], float)
    U, V = P[1] - P[0], P[3] - P[0]
    L, W = np.linalg.norm(U), np.linalg.norm(V)
    U, V = U / L, V / W
    base = float(np.median(S.plan.y(P[:, 0], P[:, 1])))
    y = base + 6.1
    ch = "viaduct"
    U3, V3 = v3(U[0], 0, U[1]), v3(V[0], 0, V[1])
    O = v3(P[0][0], 0, P[0][1])
    con = (0.545, 0.52, 0.475)
    at = lambda u, v, h: O + U3 * u + V3 * v + UP * h
    down = 1 if np.cross(U3, V3)[1] < 0 else -1
    rng = np.random.default_rng(88)
    joints = np.arange(6.5, L, 14.0)
    k = 91
    tone = lambda u, v: 0
    S.bag.panel(
        ch,
        "cement",
        at(0, 0, y + 0.9) if down > 0 else at(0, W, y + 0.9),
        U3,
        V3 * down,
        np.linspace(0, L, 13),
        [0, W],
        None,
        (*np.array(con) * 0.82, 0.6),
        lambda u, v: (0.3, 0, 0.3, 0),
        5,
    )
    n = 5
    for k in range(n):
        v = (k + 0.5) * W / n
        S.bag.box(
            ch,
            "cement",
            at(L / 2, v, y + 0.45),
            U3,
            UP,
            V3,
            (L, 0.95, 0.55),
            bevel=0.03,
            tint=(*np.array(con) * rng.uniform(0.86, 0.98), 0.55),
            mask=(0.3, 0, 0.2, 0),
            dens=5,
            faces="fbd",
            uv0=(k * 7, 0),
        )
    for v, sg in ((0, -1), (W, 1)):  # parapet beams, streaked
        N = V3 * sg
        Uo = U3 if np.cross(U3, UP) @ N > 0 else -U3
        start = at(0 if Uo @ U3 > 0 else L, v, 0) + N * 0.5
        o = Flat(S, ch, start, Uo, L, N, y, y, con, 0.5, 6)
        D = skin.Damp(70 + int(v), 0.02, 0)
        for u in np.arange(0.3, L, 0.55):
            u += rng.uniform(-0.25, 0.25)
            D.run(u, 0.95 + rng.uniform(-0.1, 0.08), rng.uniform(0.4, 1.1), rng.uniform(0.05, 0.16), rng.uniform(0.18, 0.6))
        for u in joints:
            [D.run((u if Uo @ U3 > 0 else L - u) + q, 1.0, 1.1, 0.20, 0.55, rust=rng.random() < 0.5) for q in (-0.15, 0.2)]
        streaked(o, y + 0.70, y + 1.60, D, y + 0.62)
        S.bag.box(
            ch,
            "cement",
            at(L / 2, v + sg * 0.25, y + 1.15),
            U3,
            UP,
            V3,
            (L, 0.49, 0.9),
            tint=(*np.array(con) * 0.8, 0.6),
            dens=5,
            faces="d",
        )
        D2 = skin.Damp(75 + int(v), 0.02, 0)
        [D2.run(rng.uniform(0, L), 0.2, 0.3, 0.2, 0.4) for _ in range(120)]
        S.bag.box(
            ch,
            "cement",
            at(L / 2, v + sg * 0.42, y + 1.9),
            U3,
            UP,
            V3,
            (L, 1.0, 0.18),
            bevel=0.02,
            tint=(*np.array(con) * 0.92, 0.6),
            mask=(0.5, 0, 0.4, 0),
            dens=6,
            faces="fbud",
        )
        S.bag.box(
            ch,
            "cement",
            at(L / 2, v + sg * 0.42, y + 1.41),
            U3,
            UP,
            V3,
            (L, 0.06, 0.26),
            tint=(*np.array(con) * 0.7, 0.6),
            dens=4,
            faces="fbd",
        )
        for u in np.arange(0, L, 2.0):
            S.parts.place(
                "rail_2.0", K.rail(2.0, 1.0, 0.4), at(u, v + sg * 0.42, y + 2.4), float(np.arctan2(V[0], V[1])), 1, "#6f7672", 0.5
            )
    roads = [r.ribbon(-r.width / 2 - r.walkR - 0.7, r.width / 2 + r.walkL + 0.7) for r in S.plan.roads.values()]
    for u in np.arange(6, L - 3, 14.0):
        spot = lambda u: Polygon([(at(u + i, v, 0))[[0, 2]] for i, v in ((-0.6, 0), (0.6, 0), (0.6, W), (-0.6, W))])
        while any(g.intersects(spot(u)) for g in roads) and u < L:
            u += 0.5
        S.bag.box(
            ch,
            "cement",
            at(u, W / 2, y - 0.35),
            U3,
            UP,
            V3,
            (1.3, 0.8, W - 0.6),
            bevel=0.03,
            tint=(*np.array(con) * 0.9, 0.6),
            mask=(0.4, 0, 0.3, 0),
            dens=6,
        )
        for v in (1.4, W - 1.4):
            c = at(u, v, 0)
            g = float(S.plan.y(c[0], c[2]))
            h = y - 0.75 - g
            r = 0.5
            S.anchors.setdefault("piers", []).append([*(round(float(q), 2) for q in at(u, v, base)[[0, 2]]), 0.7])
            for d, e in ((V3, U3), (-V3, U3), (U3, V3), (-U3, V3)):
                e = e if np.cross(e, UP) @ d > 0 else -e
                D = skin.Damp(int(rng.integers(1e4)), rng.uniform(0.5, 1.1), 0.6, 1)
                for _ in range(int(rng.integers(2, 5))):
                    D.run(
                        rng.uniform(0.05, 0.95),
                        h + 0.1,
                        rng.uniform(1.5, 5.0),
                        rng.uniform(0.04, 0.11),
                        rng.uniform(0.3, 0.65),
                        rust=rng.random() < 0.35,
                    )
                if rng.random() < 0.6:
                    D.run(rng.uniform(0.2, 0.8), h * rng.uniform(0.5, 0.9), rng.uniform(0.8, 2.0), rng.uniform(0.03, 0.07), -0.55)
                face = c + d * r - e * r
                near = 3 < abs(c[0]) < 24
                if not near:
                    S.bag.quad(
                        ch, "cement", face + UP * (g - 0.1), e, UP, 2 * r, h + 0.1, tint=(*np.array(con) * 0.85, 0.5), dens=3, uv0=(u, 0)
                    )
                    continue
                q = poured(S, ch, face + UP * g, e, d, 2 * r, h, g, con, D, rng, 8)
                o = Flat(S, ch, face * v3(1, 0, 1), e, 2 * r, d, g, g, con, 0.5, 8)
                sh = skin.Sheet(o, 0.009, 0, g, q, con, [], D)
                for _ in range(int(rng.integers(1, 5))):  # posters on posters: what stays when they are torn
                    a, bb = rng.uniform(0.28, 0.72), g + rng.uniform(1.0, 1.9)
                    p = affinity.rotate(sbox(a - 0.27, bb - 0.38, a + 0.27, bb + 0.38), rng.normal(0, 3))
                    left = p.difference(skin.lost(a + rng.uniform(-0.3, 0.3), bb - rng.uniform(-0.1, 0.5), 0.8, 0.7, rng, 5)).intersection(
                        sbox(0.02, g, 0.98, g + 4)
                    )
                    sh.lay(
                        left,
                        "plaster",
                        hexrgb(str(rng.choice(["#cfc8b8", "#b7b2a6", "#8fa0ad", "#b59a8b", "#c8b98a", "#9aa08a"]))),
                        0.003 + rng.random() * 0.003,
                        age=0.2,
                    )
                rng.random() < 0.55 and S.decal(
                    int(rng.choice([12, 13])),
                    o.at(rng.uniform(0.35, 0.65), g + rng.uniform(1.25, 1.75), 0.021),
                    unit(e + UP * rng.normal(0, 0.03)),
                    UP,
                    0.55,
                    0.75,
                )
                rng.random() < 0.75 and S.decal(
                    int(rng.choice([8, 10, 11, 9])), o.at(0.5, g + rng.uniform(0.9, 2.1), 0.024), e, UP, 0.82, 0.66
                )


def streaked(o, y0, y1, D, g):
    """A long face with a point every hand, for streaks that are thinner than a window."""
    n = int(o.w / 0.16)
    us, ys = np.linspace(0, o.w, n + 1), np.array([y0, y0 + 0.12, y0 + 0.4, y0 + 0.7, y1])
    a, b = (q.ravel() for q in np.meshgrid(us, ys))
    m = n + 1
    F = [
        t
        for j in range(4)
        for i in range(n)
        for t in ((j * m + i, j * m + i + 1, (j + 1) * m + i + 1), (j * m + i, (j + 1) * m + i + 1, (j + 1) * m + i))
    ]
    T = np.tile(np.append(o.tint, 0.5), (len(a), 1))
    T[:, :3] = np.clip(T[:, :3] * D(a, b - g) ** (1 / 2.2), 0.02, 1)
    for i0 in range(0, n, 180):  # charts no wider than the sheet
        i1 = min(n, i0 + 180)
        k = (np.arange(5)[:, None] * m + np.arange(i0, i1 + 1)).ravel()
        mm = i1 - i0 + 1
        F = [
            t
            for j in range(4)
            for i in range(mm - 1)
            for t in ((j * mm + i, j * mm + i + 1, (j + 1) * mm + i + 1), (j * mm + i, (j + 1) * mm + i + 1, (j + 1) * mm + i))
        ]
        o.S.bag.add(
            o.ch,
            "cement",
            o.O + a[k][:, None] * o.U + b[k][:, None] * UP,
            o.N,
            F,
            np.stack([a[k], b[k]], 1),
            T[k],
            (0.2, 0, 0.1, 0),
            np.stack([a[k] - us[i0], b[k] - y0], 1),
            o.S.bag.atlas.chart(us[i1] - us[i0], y1 - y0, 6),
        )


# ---- the open space on the left ----
class Block:
    """Something that stands in one place only and is worth its own light: boxes in its own axes, front +Z."""

    def __init__(s, S, x, z, yaw, ch="square", y=None):
        s.S, s.ch = S, ch
        s.g = float(S.plan.y(x, z)) if y is None else y
        s.o = v3(x, s.g, z)
        s.W = v3(np.sin(yaw), 0, np.cos(yaw))
        s.U = np.cross(UP, s.W)
        s.yaw = yaw

    def at(s, x, y, z):
        return s.o + s.U * x + UP * y + s.W * z

    def box(s, c, size, tint, rough=0.6, metal=0, grime=0.6, bevel=0, faces="udlrfb", mat="prop", dens=9, rot=None):
        t = hexrgb(tint) if isinstance(tint, str) else tint
        U, V, W = (s.U, UP, s.W) if rot is None else [s.U * r[0] + UP * r[1] + s.W * r[2] for r in rot]
        s.S.bag.box(
            s.ch,
            mat,
            s.at(*c),
            U,
            V,
            W,
            size,
            bevel=bevel,
            tint=(*t[:3], 0.5),
            mask=(rough, metal, 0, grime) if mat == "prop" else (0, 0.1, 0, 0),
            dens=dens,
            faces=faces,
        )

    def grid(s, P, tint, rough=0.9, grime=0.5, two=False, dens=10):
        """A sheet of points (rows x columns x 3, in its own axes), shaded smooth: cloth, tarpaulin."""
        P = np.asarray(P, float)
        r, c = P.shape[:2]
        Q = s.o + P[..., :1] * s.U + P[..., 1:2] * UP + P[..., 2:] * s.W
        du, dv = np.gradient(Q, axis=1), np.gradient(Q, axis=0)
        N = np.cross(du, dv)
        N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
        F = [
            t
            for j in range(r - 1)
            for i in range(c - 1)
            for t in ((j * c + i, j * c + i + 1, (j + 1) * c + i + 1), (j * c + i, (j + 1) * c + i + 1, (j + 1) * c + i))
        ]
        lu, lv = np.linalg.norm(du, axis=2).max(0).cumsum(), np.linalg.norm(dv, axis=2).max(1).cumsum()
        A, B = np.meshgrid(lu - lu[0], lv - lv[0])
        t = np.asarray(tint, float)
        t = np.tile([*t, 0.5], (r * c, 1)) if t.ndim == 1 else np.column_stack([t.reshape(-1, 3), np.full(r * c, 0.5)])
        for sg in (1, -1)[: 1 + two]:
            s.S.bag.add(
                s.ch,
                "prop",
                Q.reshape(-1, 3),
                (N * sg).reshape(-1, 3),
                F if sg > 0 else [f[::-1] for f in F],
                np.stack([A, B], 2).reshape(-1, 2),
                t,
                (rough, 0, 0, grime),
                np.stack([A, B], 2).reshape(-1, 2),
                s.S.bag.atlas.chart(A.max(), B.max(), dens),
            )


def postbox(b, x, z):
    """The red box of the post, screwed to the side of the newsstand at the height of a hand: a lid that throws the rain off, a slot under it, a door with a lock, a plate that says when, worn to nothing."""
    R, D = "#a02c22", "#7d211a"
    b.box((x - 0.125, 1.20, z), (0.21, 0.50, 0.38), R, 0.45, bevel=0.028, faces="udlrfb")
    b.box((x - 0.130, 1.468, z), (0.245, 0.045, 0.42), D, 0.45, bevel=0.018, faces="udlrfb", rot=((0.985, 0.17, 0), (0, 1, 0), (0, 0, 1)))
    b.box((x - 0.2315, 1.385, z), (0.004, 0.026, 0.27), "#0d0b0a", 0.9, grime=0, faces="l", bevel=0)
    b.box((x - 0.243, 1.412, z), (0.030, 0.010, 0.30), D, 0.45, faces="udlrfb")  # the slot, and the lip over it
    for y, h_ in ((1.335, 0.004), (0.985, 0.004)):
        b.box((x - 0.2315, y, z), (0.003, h_, 0.32), "#3a100c", 0.9, faces="l")
    for s in (-1, 1):
        b.box((x - 0.2315, 1.16, z + s * 0.16), (0.003, 0.35, 0.004), "#3a100c", 0.9, faces="l")
    b.box((x - 0.233, 1.20, z - 0.03), (0.005, 0.13, 0.19), "#cfc6ae", 0.6, grime=0.7, faces="udlrfb")
    [
        b.box(
            (x - 0.2362, 1.235 - k * 0.026, z - 0.03 + (0.012 if k % 2 else 0)),
            (0.001, 0.006, 0.15 - (k % 3) * 0.03),
            "#4a443a",
            0.8,
            grime=0,
            faces="l",
        )
        for k in range(4)
    ]
    b.box((x - 0.235, 1.08, z + 0.11), (0.010, 0.022, 0.022), "#8f8d84", 0.35, 0.8, bevel=0.004, faces="udlrf")
    for y in (1.05, 1.36):
        b.box((x - 0.012, y, z), (0.024, 0.035, 0.46), "#4c4f4b", 0.5, 0.5, bevel=0.004, faces="udlrf")


def kiosk(S, x, z, yaw):
    """The newsstand: green steel of the seventies, shutters half down because nobody buys a paper after eleven."""
    b = Block(S, x, z, yaw)
    G, D, T = "#2f5a44", "#264a38", "#77796f"
    w, d, h = 3.0, 2.1, 2.45
    rng = np.random.default_rng(17)
    b.box((0, 0.06, 0), (w + 0.3, 0.12, d + 0.3), "#8b8578", mat="cement", faces="ulrfb", rough=0.9)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box((sx * (w / 2 - 0.05), 0.12 + h / 2, sz * (d / 2 - 0.05)), (0.1, h, 0.1), D, 0.5, bevel=0.006, faces="lrfb")
    b.box((0, 0.12 + h / 2, -d / 2 + 0.03), (w - 0.2, h, 0.04), G, 0.5, faces="fb")
    b.box((0, 0.50, d / 2 - 0.10), (w - 0.2, 0.76, 0.06), G, 0.5, faces="fu", bevel=0.01)
    for k in range(5):
        b.box((-1.12 + k * 0.56, 0.50, d / 2 - 0.06), (0.44, 0.56, 0.02), D, 0.5, bevel=0.008, faces="udlrf")
    b.box((0, 0.92, d / 2 + 0.06), (w - 0.1, 0.05, 0.5), "#8f8d84", 0.5, 0.3, faces="udlrf", bevel=0.008)  # the counter

    def curtain(c, U, ww, y0, y1, W):  # roller shutter, slat by slat
        n = int((y1 - y0) / 0.085)
        b.box(
            (c[0] - W[0] * 0.016, (y0 + y1) / 2, c[1] - W[2] * 0.016),
            (ww, y1 - y0, 0.004),
            np.array(hexrgb(D)) * 0.55,
            0.8,
            faces="fb",
            dens=3,
            rot=(U, (0, 1, 0), W),
        )  # slats hook into each other: no daylight between them
        for k in range(n):
            y = y1 - (k + 0.5) * (y1 - y0) / n
            b.box(
                (c[0], y, c[1]),
                (ww, (y1 - y0) / n - 0.006, 0.022),
                np.array(hexrgb(G)) * rng.uniform(0.9, 1.08),
                0.5,
                0.1,
                0.8,
                bevel=0.007,
                faces="fud",
                rot=(U, (0, 1, 0), W),
                dens=5,
            )

    curtain((0, d / 2 - 0.08), (1, 0, 0), w - 0.2, 1.72, 2.55, (0, 0, 1))
    [curtain((s * (w / 2 - 0.06), 0), (0, 0, -s), d - 0.2, 0.14, 2.55, (s, 0, 0)) for s in (-1, 1)]
    b.box((0, 1.4, -0.2), (w - 0.22, 1.1, 0.02), "#1d1b18", 0.9, faces="f")
    shelf = ["#b8443a", "#3c5f8f", "#d9c98a", "#e3ded2", "#5b8a6a", "#c98a3a", "#8a4a6a", "#cfcac0"]
    tilt = ((1, 0, 0), (0, 0.94, -0.34), (0, 0.34, 0.94))
    lean = lambda x, y, z, u, v, out: (x + u, y + v * 0.94 + out * 0.34, z - v * 0.34 + out * 0.94)
    for r_ in range(
        4
    ):  # what is left on the racks: magazines one half over the other, each with its band, its picture and two lines of shouting. A cover all of one colour is a brick
        x0 = -w / 2 + 0.17
        while x0 < w / 2 - 0.40:
            ww = rng.uniform(0.20, 0.235)
            hh = ww * rng.uniform(1.26, 1.38)
            X0, Y0, Z0 = x0 + ww / 2, 0.955 + r_ * 0.165, d / 2 - 0.36 - r_ * 0.13
            out = float(rng.uniform(0, 0.012))
            paper, band, pic = (
                np.array(hexrgb(str(rng.choice(q)))) * rng.uniform(0.85, 1)
                for q in (
                    ("#dcd6c8", "#cfc6b2", "#d9cfae", "#b9c4c8", "#c9b0a4"),
                    shelf,
                    ("#5a5048", "#7c6a58", "#4d5a66", "#8b6f5a", "#6b7a63", "#a08a72"),
                )
            )
            if rng.random() < 0.93:
                T = dict(grime=0.12, faces="f", rot=tilt, dens=5)
                b.box(lean(X0, Y0, Z0, 0, hh / 2, out), (ww, hh, 0.008), paper, 0.42, grime=0.12, faces="flru", rot=tilt, dens=5)
                b.box(lean(X0, Y0, Z0, -0.01, hh * 0.88, out + 0.005), (ww * 0.78, hh * 0.13, 0.002), band, 0.42, **T)
                pw, ph = ww * rng.uniform(0.55, 0.86), hh * rng.uniform(0.42, 0.60)
                b.box(lean(X0, Y0, Z0, rng.uniform(-0.5, 0.5) * (ww * 0.9 - pw), hh * 0.47, out + 0.005), (pw, ph, 0.002), pic, 0.42, **T)
                b.box(
                    lean(X0, Y0, Z0, -0.02, hh * 0.40, out + 0.0065),
                    (ww * 0.5, hh * 0.035, 0.002),
                    band if rng.random() < 0.5 else paper,
                    0.42,
                    **T,
                )
            x0 += ww * rng.uniform(0.66, 0.92)
    for k, x_ in enumerate((-0.95, -0.62, -0.28, 0.10, 0.44, 0.83)):  # the papers of the day, in piles that went down unevenly
        n_ = int(rng.integers(2, 7))
        b.box(
            (x_, 0.945 + n_ * 0.006, d / 2 + 0.10),
            (0.29, n_ * 0.012, 0.36),
            "#cdc8ba",
            0.9,
            grime=0.2,
            faces="udlrf",
            rot=(unit(v3(1, 0, rng.normal(0, 0.05))), (0, 1, 0), (0, 0, 1)),
        )
        b.box((x_, 0.9465 + n_ * 0.012, d / 2 + 0.02), (0.25, 0.002, 0.05), "#33312e" if k % 3 else "#8f3029", 0.9, faces="u")
        b.box((x_ - 0.06, 0.9465 + n_ * 0.012, d / 2 + 0.15), (0.12, 0.002, 0.15), "#8b867b", 0.9, faces="u")
    for y, e, t, c in ((2.62, 0.0, 0.16, D), (2.72, 0.42, 0.07, G), (2.80, 0.30, 0.10, D), (2.90, 0.10, 0.12, G), (2.99, -0.35, 0.10, D)):
        b.box((0, y, 0), (w + 2 * e, t, d + 2 * e), c, 0.5, bevel=0.02, faces="udlrfb")
    b.box((0, 2.62, d / 2 + 0.02), (w - 0.5, 0.15, 0.03), "#c9c3ae", 0.5, faces="f")  # its board, blank since the sun ate it
    b.box((w / 2 + 0.34, 0.52, 0.55), (0.42, 0.80, 0.34), "#5f6a66", 0.5, 0.2, bevel=0.02, faces="udlrf")
    postbox(b, -w / 2, 0.66)
    for q in range(3):
        b.box((w / 2 + 0.32, 0.15 + q * 0.10, -0.45), (0.40, 0.095, 0.30), "#c8c2b2", 0.9, faces="udlrfb")  # returns, tied in bundles


def stall(S, x, z, yaw, w, d, tint, seed):
    """A market stall at one in the afternoon: everything under a tarpaulin, and a rope round it."""
    b = Block(S, x, z, yaw)
    rng = np.random.default_rng(seed)
    nx, nz = 40, 30
    us, vs = np.linspace(-1, 1, nx), np.linspace(-1, 1, nz)
    A, B = np.meshgrid(us, vs)
    heap = np.full(A.shape, 0.86)
    for _ in range(6):
        cx, cz, rx, rz, hh = (
            rng.uniform(-0.7, 0.7),
            rng.uniform(-0.6, 0.6),
            rng.uniform(0.15, 0.4),
            rng.uniform(0.2, 0.4),
            rng.uniform(0.92, 1.42),
        )
        heap = np.maximum(heap, np.where((np.abs(A - cx) < rx) & (np.abs(B - cz) < rz), hh, 0))
    from scipy.ndimage import gaussian_filter

    heap = gaussian_filter(heap, 1.1, mode="nearest")
    r = np.maximum(np.abs(A), np.abs(B))
    k = np.clip((r - 0.74) / 0.26, 0, 1)
    inn = np.minimum(1, r / 0.74) / np.maximum(r, 1e-6)
    X_, Z_ = A * inn * w / 2, B * inn * d / 2
    ang = np.arctan2(B, A)
    fold = 0.045 * np.sin(ang * 17 + seed) + 0.03 * np.sin(ang * 31 + 2)
    hem = 0.30 + 0.10 * np.sin(ang * 5 + seed)
    Yy = heap * (1 - k) + (hem) * k
    flare = k * (0.05 + fold * 1.3)
    X_ = X_ * (1 + flare / (w / 2))
    Z_ = Z_ * (1 + flare / (d / 2))
    Yy += (0.012 * np.sin(A * 23 + B * 9) + skin.noise(A * 4, B * 4, seed) * 0.05) * (1 - k)
    T = np.array(hexrgb(tint))[None, None] * (0.78 + 0.34 * skin.noise(A * 3 + 5, B * 3, seed))[..., None] * (1 - 0.35 * k)[..., None]
    b.grid(np.stack([X_, Yy, Z_], 2)[::-1], np.clip(T[::-1], 0, 1), 0.55, 0.12)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box((sx * (w / 2 - 0.12), 0.42, sz * (d / 2 - 0.12)), (0.05, 0.84, 0.05), "#6b6962", 0.6, 0.3, faces="lrfb")
            b.box((sx * (w / 2 - 0.12), 0.10, sz * (d / 2 - 0.12)), (0.05, 0.2, 0.2), "#222120", 0.9, faces="lrfbu")
    for y, e in ((0.66, 0.085),):
        [
            b.box(c, s, "#c9b892", 0.9, faces="udlrfb")
            for c, s in (
                ((0, y, d / 2 + e), (w + 0.16, 0.018, 0.018)),
                ((0, y - 0.03, -d / 2 - e), (w + 0.16, 0.018, 0.018)),
                ((w / 2 + e, y, 0), (0.018, 0.018, d + 0.16)),
                ((-w / 2 - e, y - 0.02, 0), (0.018, 0.018, d + 0.16)),
            )
        ]


def barrier(p):
    """A crowd barrier. Rome has more of these than of crowds."""
    T = dict(tint=col("#8f938f"), own=0, rough=0.42, metal=0.7, grime=0.8)
    a = np.linspace(0, np.pi / 2, 4)
    w, h = 2.2, 1.06
    loop = [(-w / 2, 0.12, 0), (-w / 2, h - 0.1, 0), (-w / 2 + 0.1, h, 0), (w / 2 - 0.1, h, 0), (w / 2, h - 0.1, 0), (w / 2, 0.12, 0)]
    p.tube(loop, 0.019, 6, **T)
    p.tube([(-w / 2, 0.22, 0), (w / 2, 0.22, 0)], 0.016, 6, **T)
    for x in np.linspace(-w / 2 + 0.13, w / 2 - 0.13, 16):
        p.tube([(x, 0.22, 0), (x, h, 0)], 0.007, 4, **T)
    for x in (-w / 2 + 0.12, w / 2 - 0.12):
        p.box((x, 0.03, 0), (0.045, 0.012, 0.56), faces="udlrfb", **T)
        p.tube([(x, 0.03, -0.22), (x, 0.22, 0), (x, 0.03, 0.22)], 0.013, 5, **T)


def island(S, ring):
    """Two plane trees, a hedge that nobody waters, a kerb that the cars keep moving."""
    rng = np.random.default_rng(29)
    g = Polygon(ring).buffer(-1.2).buffer(1.2, 6)
    c = g.centroid
    ch = S.chunk([(c.x, c.y)])
    C = np.array(g.exterior.segmentize(1.0).coords)
    y = lambda q: float(S.plan.y(*q))
    inner = g.buffer(-0.10)
    ccw = g.exterior.is_ccw
    V, F, m = [], [], 0
    x0, z0, x1, z1 = g.bounds
    for i in np.arange(x0, x1, 1.0):
        for j in np.arange(z0, z1, 1.0):
            for q in polys(inner.intersection(sbox(i, j, i + 1, j + 1))):
                v, f = earclip(q)
                V.append(v)
                F.append(f + m)
                m += len(v)
    V, F = np.vstack(V), np.vstack(F)
    d = np.array([inner.exterior.distance(Point(*q)) for q in V])
    lift = 0.11 + 0.10 * skin.smooth(0, 1.8, d) + (skin.noise(V[:, 0] / 1.3, V[:, 1] / 1.3, 4) - 0.5) * 0.10 * skin.smooth(0, 0.6, d)
    from_up = __import__("gen.ground", fromlist=["up_facing"]).up_facing
    S.bag.add(
        ch,
        "land",
        np.stack([V[:, 0], S.plan.y(V[:, 0], V[:, 1]) + lift, V[:, 1]], 1),
        UP,
        from_up(V, F),
        V,
        (0.5, 0.5, 0.5, 0.6),
        (0, 0, 0, 0),
        V - (x0, z0),
        S.bag.atlas.chart(x1 - x0, z1 - z0, 6),
    )
    for a, b in zip(C, C[1:]):
        t = b - a
        l = np.linalg.norm(t)
        if l < 0.1:
            continue
        t /= l
        n = np.array([t[1], -t[0]]) * (1 if ccw else -1)
        m2 = (a + b) / 2
        U, N = v3(t[0], 0, t[1]), v3(n[0], 0, n[1])
        U = U if np.cross(U, UP) @ N > 0 else -U
        q = rng.uniform(0.44, 0.66)
        S.bag.box(
            ch,
            "kerb",
            v3(m2[0], y(m2) + 0.03 + rng.uniform(-0.01, 0.012), m2[1]) + N * rng.uniform(-0.012, 0.012),
            unit(U + UP * rng.normal(0, 0.008)),
            UP,
            N,
            (l - 0.004, 0.28, 0.14),
            bevel=0.02,
            tint=(q, q * 0.97, q * 0.91, rng.random()),
            mask=(0, 0.7, 0, rng.random()),
            dens=8,
            faces="uflrb",
            uv0=(rng.uniform(0, 9), 0),
        )
    for _ in range(150):
        q = np.array([rng.uniform(x0, x1), rng.uniform(z0, z1)])
        if inner.buffer(-0.2).contains(Point(*q)):
            dd = inner.exterior.distance(Point(*q))
            S.G.rough(v3(q[0], y(q) + 0.12 + 0.08 * min(1, dd / 1.8), q[1]), rng, 0.42)
    for k, (u, v) in enumerate(((-4.3, -0.6), (-3.2, 0.7), (3.6, 0.9), (4.6, -0.7), (0.4, -0.9), (1.7, 1.0))):
        v_ = 10 + int(rng.integers(3))
        from .green import bush

        q = np.array([c.x + u, c.y + v])
        inner.buffer(-0.5).contains(Point(*q)) and S.parts.place(
            f"hedge{v_ - 10}",
            bush("hedge", v_, 27, (0.55, 0.5, 0.36), 0.5),
            v3(q[0], y(q) + 0.05, q[1]),
            rng.uniform(0, 6),
            rng.uniform(0.8, 1.25),
            "#ffffff",
            rng.random(),
        )


def bench(p):
    T = dict(tint=col("#5b6a5c"), own=0, rough=0.6, grime=0.8)
    for x in (-0.75, 0.75):
        p.box((x, 0.21, 0), (0.06, 0.42, 0.42), tint=col("#3a3c39"), own=0, faces="udlrfb")
        p.box((x, 0.62, -0.21), (0.05, 0.44, 0.05), tint=col("#3a3c39"), own=0, faces="lrfbu")
    for k in range(4):
        p.box((0, 0.44, -0.15 + k * 0.105), (1.8, 0.035, 0.085), bevel=0.006, faces="udlrfb", **T)
    for k in range(3):
        p.box((0, 0.60 + k * 0.12, -0.19), (1.8, 0.085, 0.03), bevel=0.006, faces="udlrfb", **T)


def ground(S):
    """The asphalt of the square: dug up, closed, dug up again; bays painted when there was money for paint."""
    q = max(S.g.sheets.get("asphalt", []), key=lambda k: k[0].area, default=None)
    if q is None:
        return
    g, chart = q
    x0, z0 = g.bounds[:2]
    rng = np.random.default_rng(66)
    n = [0]

    def lay(p, tint, lift, rough=(0, 0, 0, 0)):
        from .ground import up_facing

        n[0] += 1
        V, F, m = [], [], 0
        b = p.bounds
        for i in np.arange(np.floor(b[0]), b[2], 1.0):
            for j in np.arange(np.floor(b[1]), b[3], 1.0):
                for r in polys(p.intersection(sbox(i, j, i + 1, j + 1)).intersection(g)):
                    v, f = earclip(r)
                    V.append(v)
                    F.append(f + m)
                    m += len(v)
        if V:
            V, F = np.vstack(V), np.vstack(F)
            t = np.tile([*tint, 0.6], (len(V), 1))
            t[:, :3] *= (0.86 + 0.28 * skin.noise(V[:, 0] / 1.4, V[:, 1] / 1.4, n[0]))[:, None]
            S.bag.add(
                S.chunk([V.mean(0)]),
                "cement",
                np.stack([V[:, 0], S.plan.y(V[:, 0], V[:, 1]) + lift + n[0] * 2e-5, V[:, 1]], 1),
                UP,
                up_facing(V, F),
                V * 1.7,
                np.clip(t, 0, 1),
                rough,
                V - (x0, z0),
                chart + skin.LENT,
            )

    for _ in range(9):
        c = (rng.uniform(7, 29), rng.uniform(8, 45))
        w, h = rng.uniform(0.8, 3.2), rng.uniform(0.7, 2.4)
        p = affinity.rotate(sbox(c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2), rng.normal(0, 5))
        lay(p, np.array((0.245, 0.24, 0.235)) * rng.uniform(0.8, 1.25), 0.003)
        lay(p.buffer(0.035, join_style="mitre").difference(p.buffer(-0.02)), (0.10, 0.10, 0.10), 0.0035)
    lay(LineString([(6.5, 15.8), (13, 16.6), (19, 15.9), (29.5, 17.4)]).buffer(0.34, cap_style="flat"), (0.225, 0.22, 0.215), 0.003)
    lay(LineString([(27, 9), (26.4, 22), (28.2, 40)]).buffer(0.30, cap_style="flat"), (0.27, 0.265, 0.25), 0.003)
    for _ in range(11):
        c = np.array([rng.uniform(7, 29), rng.uniform(8, 45)])
        a = rng.uniform(0, 6)
        pts = [c]
        [
            pts.append(pts[-1] + np.array([np.cos(a + rng.normal(0, 0.5)), np.sin(a + rng.normal(0, 0.5))]) * 0.45)
            for _ in range(int(rng.integers(5, 14)))
        ]
        lay(LineString(pts).buffer(0.016), (0.09, 0.09, 0.09), 0.0036)
    paint = []
    for k in range(9):
        x = 7.6 + k * 2.45
        paint += [LineString([(x, 7.2), (x - 0.5, 12.2)]).buffer(0.055, cap_style="flat")]
    for k in range(6):
        x = 9.5 + k * 2.5
        paint += [LineString([(x, 39.6), (x + 0.1, 44.4)]).buffer(0.055, cap_style="flat")]
    paint += [
        LineString([(9.4, 39.6), (22.1, 39.7)]).buffer(0.055, cap_style="flat"),
        LineString([(6.9, 12.3), (26.7, 12.3)]).buffer(0.055, cap_style="flat"),
    ]
    worn = unary_union(
        [
            affinity.rotate(
                affinity.scale(Point(rng.uniform(6, 30), z).buffer(rng.uniform(0.05, 0.32), 3), 1, rng.uniform(0.5, 2)), rng.uniform(0, 90)
            )
            for z in np.concatenate([rng.uniform(7, 12.6, 420), rng.uniform(39.2, 44.6, 300)])
        ]
    )
    lay(unary_union(paint).difference(worn), (0.62, 0.61, 0.57), 0.0045)
    for p in paint[:3]:
        pass


def furnish(S):
    """Everything between the road and the hoarding, in one piece of drawing: it is seen from the first second."""
    ground(S)
    island(S, [(9.4, 31.8), (24.2, 32.6), (24.0, 37.4), (9.2, 36.8)])
    kiosk(S, 8.7, 50.6, -np.pi / 2 - 0.06)
    stall(S, 11.6, 22.0, 0.25, 2.9, 1.7, "#2f4a3a", 3)
    stall(S, 16.4, 25.2, -0.12, 2.3, 1.5, "#33485c", 8)
    stall(S, 15.2, 21.2, 0.1, 1.9, 1.3, "#5f5c52", 5)
    rng = np.random.default_rng(14)
    y = lambda x, z: float(S.plan.y(x, z))
    put = lambda n, b, x, z, yaw, sc=1, c="#ffffff", dy=0.0: S.parts.place(n, b, v3(x, y(x, z) + dy, z), yaw, sc, c, rng.random())
    for k in range(4):
        put("barrier", barrier, 8.0 + k * 0.16, 25.6 + k * 0.05, 1.45 + k * 0.02)
    put("barrier", barrier, 13.4, 18.6, 0.15)
    put("barrier", barrier, 20.4, 19.6, -0.35)
    put("barrier", barrier, 9.2, 18.2, -0.12)
    for k in range(7):
        x, z = 19.6 + (k % 3) * 0.52 + rng.normal(0, 0.03), 23.6 + (k // 3) * 0.01
        [put("crate", K.crate, x, z, rng.normal(0, 0.12), 1, "#ffffff", j * 0.30) for j in range([4, 3, 5, 0, 0, 0, 0][k])]
    for x, z in ((18.6, 24.6), (12.9, 24.0), (17.9, 22.6)):
        put("crate", K.crate, x, z, rng.uniform(0, 3))
    for k, x in enumerate((21.8, 22.5, 23.25, 23.9, 24.7)):
        i = int(rng.integers(3))
        put(
            f"bike{i}",
            campus.bike(i),
            x,
            28.0 + rng.normal(0, 0.05),
            rng.normal(0, 0.10),
            1,
            rng.choice(["#6b2f2a", "#2c3f5b", "#3c3c3a", "#5c6b4a", "#8a8a84"]),
        )
    for x, z, a in ((13.8, 31.1, np.pi), (19.4, 31.4, np.pi)):
        put("bench", bench, x, z - 0.15, a)
    for _ in range(26):
        x, z = rng.uniform(7, 28), rng.uniform(18, 30)
        S.lay(
            int(rng.choice([4, 5, 4])), x, z, rng.uniform(0, 6), rng.uniform(0.6, 1.3), rng.uniform(0.5, 1.0), 0.007 + rng.random() * 0.003
        )
    for x, z in ((14.8, 9.0), (15.5, 9.3), (22.9, 9.2)):
        put("bag", K.bag, x, z, rng.uniform(0, 6), rng.uniform(1.6, 2.2), rng.choice(["#1f2021", "#3b4a5a", "#b9b7ae"]))
