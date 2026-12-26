"""The two metres of wall that pass closest to the eye: damp that climbs from the ground, plaster that comes off in flakes
with a lip, a plinth mended in other years, names that somebody sprayed across both.

A wall is cut by its openings, and its points are only where something changes: a shade, a corner, a channel. The shades are
on the points, so none of this asks the graphics card for a new shader."""

import numpy as np
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
from .ground import earclip, polys
from .mesh import UP, LENT, unit, v3, hexrgb


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, seed=0, octaves=3):
    """Slow noise, 0 to 1 with 0.5 in the middle, one lump per unit."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    out, amp, tot = np.zeros(x.shape), 1.0, 0.0
    for k in range(octaves):
        X, Y = x * 2**k + 17.3 * k + seed * 3.71, y * 2**k - 9.1 * k + seed * 1.37
        i, j = np.floor(X), np.floor(Y)
        f, g = X - i, Y - j
        f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
        h = lambda a, b: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453))[0]
        out += amp * ((h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g)
        tot += amp
        amp *= 0.5
    return out / tot


BRICKS, SMALL = 1.45, {"brick": 1.45, "tuff": 1.9}  # the photograph has larger bricks than the ones of 1890


class Damp:
    """What water does to a wall. `tide`: how high it has climbed, in metres. Returns what the colour is multiplied by, point by point."""

    def __init__(s, seed, tide=0.75, salt=0.5, soot=0.5, cut=False, slow=0.28, dark=0.46):
        s.cut, s.slow, s.dark = cut, slow, dark
        s.seed, s.tide, s.salt, s.soot = seed, tide, salt, soot
        s.runs = []
        s.splash = 0.40, 0.42  # how high and how dark is what wheels throw at it

    def high(s, u):
        return s.tide * (0.25 + 1.5 * noise(u / 2.3, 0, s.seed, 4) ** 1.4)

    def run(s, u, top, long, wide=0.09, dark=0.5, rust=0.0):
        s.runs.append((u, top, long, wide, dark, rust))
        return s

    def __call__(s, u, h):
        """`h` is the height over the pavement."""
        u, h = np.asarray(u, float), np.asarray(h, float)
        t = s.high(u)
        ragged = (noise(u / 0.35, h / 0.35, s.seed + 5, 2) - 0.5) * 0.35
        wet = smooth(0.16, -0.30, h - t + ragged)
        line = np.exp(-(((h - t + ragged - 0.06) / 0.10) ** 2)) * s.salt * noise(u / 1.1, 0, s.seed + 9)
        k = np.ones(u.shape + (3,)) * (1 - s.dark * wet[..., None] * np.array([0.86, 1.0, 1.16]))
        k = k * (1 - line[..., None] * 0.55) + line[..., None] * 0.55 * np.array([1.30, 1.34, 1.42])
        k *= (1 - s.splash[1] * smooth(s.splash[0], 0.0, h + (noise(u / 0.6, 0, s.seed + 2) - 0.5) * 0.3))[..., None] * np.array(
            [1.0, 0.985, 0.95]
        ) ** smooth(0.5, 0, h)[..., None]  # what wheels and brooms throw at it
        k *= (1 - s.slow / 2 + s.slow * noise(u / 3.1, h / 1.7, s.seed + 3))[..., None]
        for c, top, long, wide, dark, rust in s.runs:
            d = np.clip((top - h) / long, 0, 1)
            a = np.exp(-(((u - c - 0.02 * np.sin(h * 5 + c)) / (wide * (0.7 + 0.9 * d))) ** 2)) * (h < top + 0.01) * (1 - d) ** 0.8
            k *= 1 - (a * dark)[..., None] * (np.array([0.35, 0.82, 1.12]) if rust else np.array([0.92, 1.0, 1.08]))
        return np.clip(k, 0.18, 1.6)


def zip_strip(A, B):
    """Triangles between two rows of points sorted along u: indices of the lower row, then of the upper."""
    (ia, ua), (ib, ub) = A, B
    i = j = 0
    F = []
    while i < len(ia) - 1 or j < len(ib) - 1:
        if j == len(ib) - 1 or (i < len(ia) - 1 and ua[i + 1] <= ub[j + 1]):
            F.append((ia[i], ia[i + 1], ib[j]))
            i += 1
        else:
            F.append((ia[i], ib[j + 1], ib[j]))
            j += 1
    return F


def wall(
    o,
    y0,
    y1,
    mat="plaster",
    tint=None,
    holes=None,
    courses=None,
    damp=None,
    fine=0.0,
    off=0.0,
    u0=0.0,
    u1=None,
    dens=None,
    eaves=False,
    reveal=None,
    foot=0.22,
    dust=None,
    sides=True,
    step=None,
):
    """A wall between two heights, `off` metres in front of the wall `o`. `damp` paints it up to `fine` metres, `courses` = (height of a course,
    depth) cuts channels in it. Openings are (left, right, foot, head, depth, colour inside, which corner of the sill drips)."""
    if (
        off > 0 and u0 == 0 and u1 is None and hasattr(o, "corner")
    ):  # two plinths that stand out of two walls must meet at the corner: a slit as wide as they are thick shows the street behind the house
        e0, e1 = (off if o.corner(k) else 0 for k in (0, 1))
        u0, u1 = -e0, o.w + e1
        o.skirts.append((off, u0, u1, e0 > 0, e1 > 0))
        # where the next house goes on from here its plinth is never as thick as this one: without an end of its own, whoever walks along the wall looks between the two and sees straight through the house
        for u, side, w, turns in ((u0, o.N, -0.12, e0), (u1, -o.N, off, e1)):
            turns or o.S.bag.quad(
                o.ch,
                mat,
                o.at(u, y0, w),
                side,
                UP,
                off + 0.12,
                y1 - y0,
                tint=(*(np.array(tint if tint is not None else o.tint, float) * 0.9), o.age),
                dens=6,
                uv0=o.uvo,
            )
    u1 = o.w if u1 is None else u1
    g = max(o.g0, o.g1)
    tint = np.array(tint if tint is not None else o.tint, float)
    H = [h for h in (o.holes if holes is None else holes) if h[3] > y0 + 0.01 and h[2] < y1 - 0.01 and h[1] > u0 and h[0] < u1]
    dens = dens or o.dens
    EPS = 0.004
    lines = {y0, y1}
    [lines.update((h[2], h[3])) for h in H]
    [lines.add(max(y0, h[2] - 1.2)) for h in H if h[2] > g + 0.4]
    if eaves:
        lines.add(y1 - 0.6)
    if damp is not None and fine > y0:
        lines |= set(np.arange(max(y0, g), min(fine, y1), step or (0.24 if fine - g < 3 else 0.3)))
    streams = damp.runs if damp is not None and damp.cut else []  # each one gets points of its own, wherever on the wall it is
    for c, top, long, *_ in streams:
        lines |= {v for v in (top - 0.02, top - long * 0.35, top - long) if y0 + 0.05 < v < y1 - 0.05}
    cut = {}
    if courses:
        for y in np.arange(y0 + courses[0], y1 - 0.1, courses[0]):
            lines = {v for v in lines if abs(v - y) > 0.03 or any(abs(v - e) < 1e-6 for h in H for e in h[2:4]) or v in (y0, y1)}
            for dy, dp in ((-0.022, 0), (-0.010, 1), (0.010, 1), (0.022, 0)):
                lines.add(y + dy)
                cut[round(y + dy, 5)] = (dp, dy)
    if step:  # a wall looked at from the street: one row every so often is enough, and the ones that a stain asks for take the place of the others
        must = {y0, y1} | {v for h in H for v in h[2:4]}
        kept = sorted(must)
        for v in sorted(lines - must, key=lambda v: min(abs(v - a) for a in must)):
            min(abs(v - a) for a in kept) > step * 0.55 and kept.append(v)
        lines = set(kept)
    L = sorted(v for v in lines if y0 - 1e-6 <= v <= y1 + 1e-6)
    lines = [y for i, y in enumerate(L) if i == 0 or y - L[i - 1] > EPS]
    rows = []
    for lo, hi in zip(lines, lines[1:]):  # what is left of each row between the openings
        c = (lo + hi) / 2
        gaps = sorted((max(u0, h[0]), min(u1, h[1])) for h in H if h[2] < c < h[3])
        x, seg = u0, []
        for a, b in gaps:
            if a - x > EPS:
                seg.append((x, a))
            x = max(x, b)
        if u1 - x > EPS:
            seg.append((x, u1))
        rows.append(seg)
    P, F, at = [], [], []
    for k, y in enumerate(lines):
        near = (rows[k - 1] if k else []) + (rows[k] if k < len(rows) else [])
        us = {q for s in near for q in s}
        if damp is not None and y < fine + 0.01:
            us |= {q for q in np.arange(u0 + (step or 0.45), u1 - 0.1, step or 0.45) if any(a < q < b for a, b in near)}
        for h in H:  # where the water that drips from a sill is
            if h[2] > g + 0.4 and h[2] - 1.21 < y < h[2] + 0.01:
                c = drip(h)
                us |= {q for q in (c - 0.22, c - 0.05, c + 0.05, c + 0.22) if any(a <= q <= b for a, b in near)}
        for c, top, long, wide, *_ in streams:
            if top - long - 0.01 < y < top + 0.05:
                us |= {q for q in (c - wide * 2, c - wide * 0.7, c + wide * 0.7, c + wide * 2) if any(a < q < b for a, b in near)}
        us = sorted(us)
        us = [q for i, q in enumerate(us) if i == 0 or q - us[i - 1] > EPS or any(abs(q - e) < 1e-9 for s in near for e in s)]
        at.append((np.arange(len(us)) + len(P), np.array(us)))
        P += [(q, y, k) for q in us]
    for k, seg in enumerate(rows):
        for a, b in seg:
            A, B = ((i[m], u[m]) for i, u in (at[k], at[k + 1]) for m in [(u > a - 1e-7) & (u < b + 1e-7)])
            F += zip_strip(A, B)
    if not F:
        return None
    P = np.array(P)
    a, b = P[:, 0], P[:, 1]
    deep = np.array([courses[1] * cut.get(round(v, 5), (0, 0))[0] if courses else 0 for v in lines])[P[:, 2].astype(int)]
    tilt = np.array([-np.sign(cut[round(v, 5)][1]) * cut[round(v, 5)][0] if round(v, 5) in cut else 0 for v in lines])[P[:, 2].astype(int)]
    gy = o.g0 + (o.g1 - o.g0) * a / o.w
    M = np.zeros((len(a), 4))
    M[:, 3] = deep > 0
    M[:, 1] = foot * np.clip(
        1 - (b - gy) / 0.9, 0, 1
    )  # the shader has a camouflage of its own for the foot of a wall: here the points know better
    if eaves:
        M[:, 2] = np.clip(1 - (y1 - b) / 0.6, 0, 1)
        M[:, 0] = M[:, 2] * 0.35
    for h in H:
        if h[2] > g + 0.4:
            d = np.abs(a - drip(h))
            M[:, 0] = np.maximum(M[:, 0], np.clip(1.3 - d / 0.17, 0, 1) * np.clip((b - h[2] + 1.2) / 1.2, 0, 1) * (b < h[2] + 0.01))
    T = np.tile(np.append(tint, o.age), (len(a), 1))
    if damp is not None:
        T[:, :3] = np.clip(T[:, :3] * damp(a, b - gy) ** (1 / 2.2), 0.02, 1)
    if dust is not None:
        T[:, :3] = np.clip(T[:, :3] * dust(a, b), 0.02, 1)
    N = o.N + tilt[:, None] * UP * 0.9
    N /= np.linalg.norm(N, axis=1)[:, None]
    chart = o.S.bag.atlas.chart(u1 - u0, y1 - y0, dens)
    o.S.bag.add(
        o.ch,
        mat,
        o.O + a[:, None] * o.U + b[:, None] * UP + (off - deep)[:, None] * o.N,
        N,
        F,
        np.stack([a + o.uvo[0], b + o.uvo[1]], 1),
        T,
        M,
        np.stack([a - u0, b - y0], 1),
        chart,
    )
    for h in H if sides else []:
        lo, hi = max(h[2], y0), min(h[3], y1)
        d = h[4] + off
        ink = h[5] if len(h) > 5 and h[5] is not None else (*(tint * 0.84), o.age)
        r = dict(tint=ink, dens=8 if dens > 5 else 4, uv0=o.uvo)
        m = reveal or mat
        q = o.S.bag.quad
        p = lambda u, y, w=0.0: o.at(u, y, off + w)
        q(o.ch, m, p(h[0], lo), -o.N, UP, d, hi - lo, **r)
        q(o.ch, m, p(h[1], lo, -d), o.N, UP, d, hi - lo, **r)
        if hi == h[3]:
            q(o.ch, m, p(h[0], hi, -d), o.U, o.N, h[1] - h[0], d, **r)
        if lo == h[2]:
            q(o.ch, m, p(h[0], lo), o.U, -o.N, h[1] - h[0], d, **r)
    return Sheet(o, off, u0, y0, chart, tint, H, damp)


def drip(h):
    return h[0] + 0.04 if (h[6] if len(h) > 6 else (h[0] * 7.3 + h[2] * 3.1) % 1 > 0.5) else h[1] - 0.04


def lived(S, side, ch, O, U, N, w, y0, T, fl, g, tint, age, uvo, dens, inset, rng, mends=None):
    """The front of a small house after seventy years: water under every sill and below the gutter, damp at its foot, and what was mended with whatever
    was in the van: a square of cement, the scar of a pipe, a corner in last year's paint. Returns the sheet, for whoever has more to lay on it."""
    side.O, side.U, side.N, side.g0, side.g1, side.tint, side.age, side.dens, side.uvo, side.ch = O, U, N, *g, tint, age, dens, uvo, ch
    o = side
    D = Damp(int(rng.integers(1e4)), rng.uniform(0.30, 0.95), rng.uniform(0.2, 0.6), 0.5, True)
    for h in o.holes:
        if h[2] > fl + 0.4:
            for c in (h[0] + 0.02, h[1] - 0.02):
                rng.random() < 0.8 and D.run(c, h[2] - 0.01, rng.uniform(0.45, 1.5), rng.uniform(0.05, 0.10), rng.uniform(0.22, 0.52))
    for _ in range(int(rng.integers(2, 5))):
        D.run(rng.uniform(0.3, w - 0.3), T - 0.02, rng.uniform(0.6, 2.4), rng.uniform(0.08, 0.24), rng.uniform(0.18, 0.42))
    if rng.random() < 0.5:
        D.run(rng.uniform(0.5, w - 0.5), rng.uniform(fl + 1.6, T - 0.8), rng.uniform(0.5, 1.0), 0.05, 0.5, 1)  # a bracket that rusts
    A = wall(o, y0, T, "plaster", tint, damp=D, fine=max(g) + 1.0, u0=inset, u1=w - inset, foot=0.35, eaves=True, dens=dens, sides=False)
    if A is None:
        return None
    old = np.array(tint)
    paint = lambda: np.clip(old * rng.uniform(0.84, 1.16) + rng.normal(0, 0.012, 3), 0.05, 0.92)
    # `mends`: a front that is looked at from two metres says which ones it wants: a grey square on it is only a grey square
    for kind in (
        mends if mends is not None else rng.permutation(["square", "scar", "coat", "scar", "square", "corner"])[: int(rng.integers(2, 4))]
    ):
        if kind == "square":
            q, h = rng.uniform(0.4, 1.1), rng.uniform(0.35, 0.9)
            p = sbox(-q / 2, -h / 2, q / 2, h / 2)
        elif kind == "scar":
            q, h = rng.uniform(0.10, 0.18), rng.uniform(1.3, 2.8)
            p = sbox(-q / 2, -h / 2, q / 2, h / 2).union(sbox(-q / 2, h / 2 - q, rng.uniform(0.3, 0.9), h / 2))
        elif kind == "coat":
            q, h = rng.uniform(1.2, 2.4), rng.uniform(0.8, 1.3)
            p = sbox(-q / 2, -h / 2, q / 2, h / 2)
        else:
            q, h = rng.uniform(0.5, 0.9), rng.uniform(0.5, 1.2)
            p = Polygon([(-q / 2, -h / 2), (q / 2, -h / 2), (q / 2, h * 0.1), (0, h / 2), (-q / 2, h * 0.3)])
        u, y = (
            rng.uniform(q / 2 + 0.3, max(q / 2 + 0.31, w - q / 2 - 0.3)),
            fl + (rng.uniform(0.9, 1.7) if kind != "square" else rng.uniform(0.9, max(1.0, T - fl - 0.8))),
        )
        from shapely.affinity import rotate, translate

        p = Polygon(ragged(rotate(p, rng.normal(0, 1.6), origin=(0, 0)).exterior, rng, 0.012, 0.35)).buffer(0)
        g_ = A.free(translate(p, u, y).intersection(sbox(inset + 0.02, y0, w - inset - 0.02, T - 0.1)), 0.05)
        coat = kind in ("coat", "corner")
        g_ = unary_union([q for q in polys(g_) if q.area > 0.03] or [Polygon()])
        if not g_.is_empty:
            A.lay(
                g_,
                "plaster" if coat else "cement",
                paint() if coat else np.array((0.53, 0.50, 0.455)) * rng.uniform(0.85, 1.12),
                0.004,
                0.3 if coat else 0.6,
                0.9,
                (0.1, 0.15, 0, 0),
            )
    for _ in range(int(rng.integers(0, 3)) if mends is None else 0):
        A.flake(
            lost(
                rng.uniform(0.6, w - 0.6), max(g) + rng.uniform(0.5, 0.9), rng.uniform(0.5, 1.3), rng.uniform(0.3, 0.9), rng, 6
            ).intersection(sbox(inset + 0.02, y0, w - inset - 0.02, T - 0.2)),
            rng,
            (("cement", tuple(np.array((0.50, 0.46, 0.40)) * rng.uniform(0.85, 1.1))),),
            lip=0.007,
        )
    return A


class Sheet:
    """A wall that has been built, for whatever lies on it: flakes and mends read the light that was measured on the wall itself."""

    def __init__(s, o, off, u0, y0, chart, tint, holes, damp):
        s.o, s.off, s.u0, s.y0, s.chart, s.tint, s.holes, s.damp = o, off, u0, y0, chart, tint, holes, damp

    def free(s, g, room=0.0):
        for h in s.holes:
            g = g.difference(sbox(h[0] - room, h[2] - room, h[1] + room, h[3] + room))
        return g

    def lay(s, g, mat, tint, out=0.004, age=0.5, cell=0.3, mask=(0, 0, 0, 0), damp=True):
        """A flat patch of something else, cut in cells so that the damp shows on it too."""
        o = s.o
        for p in polys(g):
            x0, y0, x1, y1 = p.bounds
            nx, ny = max(1, round((x1 - x0) / cell)), max(1, round((y1 - y0) / cell))
            X, Y = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
            V, F, n = [], [], 0
            for i in range(nx):
                for j in range(ny):
                    for q in polys(p.intersection(sbox(X[i], Y[j], X[i + 1], Y[j + 1]))):
                        v, f = earclip(q)
                        f = f[np.abs(area(v, f)) > 1e-9]
                        f = np.where((area(v, f) < 0)[:, None], f[:, ::-1], f)
                        V.append(v)
                        F.append(f + n)
                        n += len(v)
            if V:
                V = np.vstack(V)
                s.put(mat, V, out, np.vstack(F), o.N, s.shade(V, tint, age, damp), mask)

    def own(s, g, mat, tint, age=0.45, cell=0.42, foot=0.12):
        """The wall itself, when its outline is not a rectangle: this is what the light is measured on."""
        s.first = True
        s.lay(g, mat, tint, 0, age, cell, (0.1, foot, 0.1, 0))
        s.first = False

    def lie(s, rng, c, g, sp):
        for _ in range(3):
            s.flake(
                lost(
                    c + rng.uniform(-1.3, 1.3), g + rng.uniform(0.0, 1.4), rng.uniform(0.6, 1.5), rng.uniform(0.4, 0.9), rng, 7
                ).intersection(sbox(c - 1.95, g, c + 1.95, sp)),
                rng,
                (("brick", (0.62, 0.62, 0.60)),),
                lip=0.005,
            )

    def shade(s, V, tint, age, damp=True):
        T = np.tile(np.append(np.asarray(tint, float)[:3], age), (len(V), 1))
        d = s.damp
        if d is not None and damp:
            T[:, :3] = np.clip(T[:, :3] * d(V[:, 0], V[:, 1] - s.o.g0) ** (1 / 2.2), 0.02, 1)
        return T

    def put(s, mat, V, out, F, N, T, mask=(0, 0, 0, 0)):
        o = s.o
        out = np.broadcast_to(np.asarray(out, float), len(V))
        o.S.bag.add(
            o.ch,
            mat,
            o.O + V[:, :1] * o.U + V[:, 1:2] * UP + (s.off + out)[:, None] * o.N,
            N,
            F,
            (V + o.uvo) * SMALL.get(mat, 1),
            T,
            mask,
            np.stack([V[:, 0] - s.u0, V[:, 1] - s.y0], 1),
            s.chart + (0 if getattr(s, "first", False) else LENT),
        )

    def flake(s, g, rng, coats=(("cement", (0.50, 0.46, 0.40)),), lip=0.011, curl=0.030):
        """Plaster that has come off. Under it another coat, or the bricks; round it the broken edge, a finger thick, that keeps in the shade what is just below it."""
        o = s.o
        g = s.free(g, 0.02)
        for p in polys(g.buffer(0)):
            if p.area < 0.035:
                continue  # smaller than a hand it is a sticker
            p = Polygon(ragged(p.exterior, rng, step=0.14)).buffer(0)
            for q in polys(p):
                s.lay(q, coats[0][0], coats[0][1], 0.004, cell=0.6)
                deep = q.buffer(-0.05 - 0.05 * rng.random())
                for k, (mat, tint) in enumerate(coats[1:]):
                    for r in polys(deep):
                        r = Polygon(ragged(r.exterior, rng, 0.02)).buffer(0).intersection(q.buffer(-0.02))
                        s.lay(r, mat, tint, 0.0055 + k * 0.0015)
                        deep = r.buffer(-0.09) if not r.is_empty else r
                R = np.array(q.exterior.coords)[:-1]
                R = R if q.exterior.is_ccw else R[::-1]
                n = len(R)
                if n < 4:
                    continue
                t = np.roll(R, -1, 0) - np.roll(R, 1, 0)
                t /= np.maximum(np.linalg.norm(t, axis=1), 1e-6)[:, None]
                m = np.stack([t[:, 1], -t[:, 0]], 1)
                lift = lip * (0.35 + 1.1 * noise(np.arange(n) / 5.0, 0, float(rng.random()) * 50))
                N3 = lambda k: m[:, :1] * k * o.U + m[:, 1:] * k * UP + o.N * np.sqrt(max(0, 1 - k * k))
                rim = np.vstack([R - m * 0.003, R + m * 0.001, R + m * curl])
                outs = np.concatenate([np.full(n, 0.003), 0.004 + lift, np.full(n, 0.0015)])
                i = np.arange(n)
                j = (i + 1) % n
                F = np.concatenate(
                    [np.stack([i + a, j + a, j + a + n], 1) for a in (0, n)] + [np.stack([i + a, j + a + n, i + a + n], 1) for a in (0, n)]
                )
                V = np.vstack([rim[: 2 * n], rim[n:]])
                O = np.concatenate([outs[: 2 * n], outs[n:]])
                F = np.vstack(
                    [
                        np.stack([i, j, j + n], 1),
                        np.stack([i, j + n, i + n], 1),
                        np.stack([i, j, j + n], 1) + 2 * n,
                        np.stack([i, j + n, i + n], 1) + 2 * n,
                    ]
                )[:, ::-1]
                T = s.shade(V, s.tint, o.age)
                T[: 2 * n, :3] *= 0.93
                s.put("plaster", V, O, F, np.vstack([N3(-0.86), N3(-0.86), N3(0.30), N3(0.12)]), T)
                # the shade of that edge on the coat behind: deep under the upper side, a thread on the others
                over = np.clip(m[:, 1], 0, 1)
                V = np.vstack([R, R - m * (0.012 + 0.026 * over)[:, None]])
                T = s.shade(V, coats[0][1], 0.5)
                T[:n, :3] *= (0.72 - 0.34 * over)[:, None]
                s.put(coats[0][0], V, 0.0085, np.vstack([np.stack([i, j + n, j], 1), np.stack([i, i + n, j + n], 1)])[:, ::-1], o.N, T)

    def tag(s, cell, u, y, w, h, step=None):
        """A word sprayed on the wall. `step` = (height, metres): below that height the wall comes forward, and the paint with it."""
        o = s.o
        S = o.S
        if not step or y - h / 2 > step[0]:
            S.decal(cell, o.at(u, y, s.off + 0.006), o.U, UP, w, h)
            return
        part = (0, 0, 1, 1)
        if 8 <= cell <= 13:
            got = S.pick(cell, o.at(u, y, s.off), w)
            if not got:
                return
            cell, part, w, h = got
        k = min(1, max(0, (step[0] - (y - h / 2)) / h))
        for a, b, out in ((0, k, step[1]), (k, 1, s.off)):
            if b - a > 0.02:
                sprayed(S, cell, part, o, u, y - h / 2 + a * h, w, h * (b - a), out + 0.006, 1 - b, 1 - a)


def plinth(A, x0, x1, y0, top, tint, rng, out=0.017):
    """The cement at the foot of a house, thrown on with a trowel by whoever was there: its upper edge wanders, here and there a piece has come off, and the first
    forty centimetres are the colour of the road. A straight edge and one grey is a panel leaning against the wall."""
    o = A.o
    n = max(3, int((x1 - x0) / 0.042))
    u = np.linspace(x0, x1, n)
    s_ = float(rng.uniform(0, 60))
    y = (
        top
        + (noise(u / 1.3, 0, s_) - 0.5) * 0.055
        + (noise(u / 0.22, 0, s_ + 3, 2) - 0.5) * 0.045
        + (noise(u / 0.075, 0, s_ + 5) - 0.5) * 0.022
        + rng.normal(0, 0.006, n)
    )
    for _ in range(rng.poisson((x1 - x0) * 0.75)):
        c, w, d = rng.uniform(x0, x1), rng.uniform(0.06, 0.24), rng.uniform(0.03, 0.13)
        b_ = np.clip(1.15 - ((u - c) / w) ** 2, 0, 1)
        y -= d * np.clip(b_ * 3, 0, 1) * (0.55 + 0.9 * noise(u / 0.07, 0, s_ + 7, 2)) * (b_ > 0)  # it breaks off, it does not melt
    g = A.free(Polygon([(x0, y0), (x1, y0), *zip(u[::-1], y[::-1])]).buffer(0))
    base = np.asarray(tint, float)
    spots = [(rng.uniform(x0, x1), rng.uniform(0.10, 0.30), rng.uniform(0.25, 0.6)) for _ in range(max(1, int((x1 - x0) * 0.7)))]

    def ink(V):
        h = V[:, 1] - (o.g0 + (o.g1 - o.g0) * V[:, 0] / o.w)
        u = V[:, 0]
        reach = 0.42 + 0.30 * noise(u / 0.55, 0, s_ + 11)
        mud = smooth(reach, -0.02, h + (noise(u / 0.16, h / 0.16, s_ + 13, 2) - 0.5) * 0.16)[:, None]
        k = 1 + 0.22 * (noise(u / 0.9, h / 0.5, s_ + 17) - 0.5) + 0.12 * (noise(u / 0.2, h / 0.3, s_ + 19, 2) - 0.5)
        for c, w, d in spots:
            k = k * (
                1 - d * 0.55 * np.exp(-(((u - c - 0.03 * np.sin(h * 7)) / w) ** 2)) * smooth(-0.1, 0.5, h)
            )  # what ran down from the wall above
        lip = np.exp(-(((np.interp(u, np.linspace(x0, x1, n), y) - V[:, 1]) / 0.035) ** 2))[:, None]
        C = base * k[:, None]
        C = C * (1 - 0.82 * mud) + np.array((0.185, 0.150, 0.108)) * 0.82 * mud
        return np.concatenate([np.clip(C * (1 - 0.16 * lip), 0.03, 0.9), np.full((len(V), 1), 0.8)], 1)

    for p in polys(g):
        if p.area < 0.01:
            continue
        a, b, c, d = p.bounds
        X, Y = (
            np.linspace(a, c, max(2, round((c - a) / 0.20)) + 1),
            np.r_[b, np.arange(max(b + 0.06, max(o.g0, o.g1) + 0.01), d - 0.05, 0.13), d],
        )
        V, F, m = [], [], 0
        for i in range(len(X) - 1):
            for j in range(len(Y) - 1):
                for q in polys(p.intersection(sbox(X[i], Y[j], X[i + 1], Y[j + 1]))):
                    v, f = earclip(q)
                    f = f[np.abs(area(v, f)) > 1e-9]
                    f = np.where((area(v, f) < 0)[:, None], f[:, ::-1], f)
                    V.append(v)
                    F.append(f + m)
                    m += len(v)
        V = np.vstack(V)
        A.put("cement", V, out, np.vstack(F), o.N, ink(V), (0, 0.1, 0, 0))
        Q = np.array(p.exterior.coords)[:-1]
        Q = Q if p.exterior.is_ccw else Q[::-1]
        Q2 = np.roll(Q, -1, 0)
        t = Q2 - Q
        l = np.linalg.norm(t, axis=1)
        k = (l > 1e-5) & ~((Q[:, 1] < y0 + 0.001) & (Q2[:, 1] < y0 + 0.001))
        Q, Q2, t = Q[k], Q2[k], t[k] / l[k][:, None]
        m = len(Q)
        N = (t[:, 1:] * o.U - t[:, :1] * UP) * 0.8 + o.N * 0.6
        V = np.vstack([Q, Q2, Q2, Q])
        T = ink(V)
        chip = noise(V[:, 0] / 0.09, V[:, 1] / 0.09, s_ + 23)[:, None]
        T[:, :3] = np.clip(T[:, :3] * (0.82 + 0.62 * chip), 0, 0.9)
        i = np.arange(
            m
        )  # where it broke last it is paler, and nowhere for longer than a hand: one tone all along was a white thread, and in the straight stretches a splinter of glass
        # and right above it the shadow of a finger of cement, no more: four fingers of dark along the whole edge looked like burnt paper
        e = np.flatnonzero((-t[:, 0] > 0.25) & (Q[:, 1] > b + 0.3))
        W = np.vstack([Q[e], Q2[e], Q2[e] + [0, 0.013], Q[e] + [0, 0.013]])
        w_ = len(e)
        Tw = A.shade(W, A.tint, 0.7)
        Tw[: 2 * w_, :3] *= 0.66
        j = np.arange(w_)
        if w_:
            A.put("plaster", W, 0.003, np.vstack([np.stack([j, j + 3 * w_, j + 2 * w_], 1), np.stack([j, j + 2 * w_, j + w_], 1)]), o.N, Tw)
        A.put(
            "cement",
            V,
            np.r_[np.full(2 * m, out), np.zeros(2 * m)],
            np.vstack([np.stack([i, i + 2 * m, i + m], 1), np.stack([i, i + 3 * m, i + 2 * m], 1)]),
            np.vstack([N] * 4),
            T,
            (0, 0.1, 0, 0),
        )


def sprayed(S, cell, part, o, u, y, w, h, out, v0, v1):
    """`part` of a cell of the sheet, from `v0` to `v1` counted from its top."""
    from .mesh import ROWS

    x_, y_ = (lambda x: part[0] + (part[2] - part[0]) * x), (lambda v: part[1] + (part[3] - part[1]) * v)
    P = [o.at(u + x * w, y + z * h, out) for x, z in ((-0.5, 0), (0.5, 0), (0.5, 1), (-0.5, 1))]
    uv = [
        ((cell % 4 + x_(x)) / 4, (cell // 4 + y_(z)) / ROWS)
        for x, z in ((0.004, min(v1, 0.996)), (0.996, min(v1, 0.996)), (0.996, max(v0, 0.004)), (0.004, max(v0, 0.004)))
    ]
    S.bag.add(
        S.__dict__.get("desk", "") + o.ch,
        "decal",
        P,
        o.N,
        [(0, 1, 2), (0, 2, 3)],
        uv,
        (1, 1, 1, 0.5),
        (cell / 255, 0, 0, 0),
        [(0, 0), (w, 0), (w, h), (0, h)],
        S.bag.atlas.chart(w, h, 5),
    )


def area(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 2


def ragged(ring, rng, amp=0.022, step=0.10):
    """A torn edge: short straight breaks, never a curve."""
    C = np.array(LineString(ring.coords).simplify(0.014).segmentize(step).coords)[:-1]
    return C + rng.normal(0, amp, C.shape) * (0.4 + 0.6 * rng.random((len(C), 1)))


def lost(u, y, w, h, rng, n=9):
    """The outline of a piece of plaster that fell: slabs that broke one next to the other, wider at the foot."""
    P = []
    for _ in range(n):
        t = rng.random() ** 1.6
        c = (u + rng.normal(0, 0.30) * w * (1 - 0.55 * t), y + t * h)
        r = rng.uniform(0.10, 0.26) * min(w, h) * (1.15 - 0.5 * t)
        a = np.sort(rng.uniform(0, 2 * np.pi, int(rng.integers(6, 10))))
        q = Polygon(
            [(c[0] + np.cos(k) * r * rng.uniform(0.8, 1.25) * 1.6, c[1] + np.sin(k) * r * rng.uniform(0.7, 1.2)) for k in a]
        ).buffer(0)
        if not q.is_empty:
            P.append(q.buffer(0.02, join_style="mitre"))
    g = unary_union(P).buffer(-0.028).buffer(0.05, quad_segs=1).intersection(sbox(-99, y, 999, 99))
    return unary_union(
        [p for p in polys(g) if p.area > 0.07] or [max(polys(g), key=lambda p: p.area)] if not g.is_empty else []
    )  # crumbs look like confetti
