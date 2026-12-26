"""City buildings: the Umbertine blocks of 1890, the travertine of the university. The palazzine of the sixties are in flats.py.
They share one idea of wall: openings first, then the skin around them, then what sticks out."""

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from .mesh import LENT, UP, v3, unit, hexrgb
from . import blind, parts as K, potted
from .audit import Front
from .borgata import SHUTTER, IRON, shade

COLORS = {
    "ochre": "#c58d4e",
    "salmon": "#cb8f72",
    "cream": "#d3bf97",
    "red": "#a9573f",
    "grey": "#b3aa9b",
    "yellow": "#d3ab66",
    "travertine": "#c9bfa9",
    "brick": "#a2664c",
    "white": "#d3ccbd",
    "pink": "#cb967a",
}
STONES = ["#aea48f", "#a69a82", "#b3a88f", "#9f9581"]


class Wall(Front):
    """One side of a building. `at(u, y, o)`: metres to the right, height, metres out of the wall."""

    def __init__(s, S, ch, a, U, w, N, tint, age, uvo, dens):
        s.S, s.ch, s.U, s.w, s.N, s.tint, s.age, s.uvo, s.dens = S, ch, U, w, N, tint, age, uvo, dens
        s.O = v3(a[0], 0, a[1])
        s.yaw = float(np.arctan2(N[0], N[2]))
        s.holes = []
        s.skins = []
        s.g0, s.g1 = float(S.plan.y(*a)), float(S.plan.y(*(a + U[[0, 2]] * w)))
        s.open(S, f"wall at {a[0]:.1f}, {a[1]:.1f}", w, max(s.g0, s.g1))

    def at(s, u, y, o=0.0):
        return s.O + s.U * u + UP * y + s.N * o

    def hole(s, u, y, wd, hg, d=0.22):
        s.holes.append((u - wd / 2, u + wd / 2, y, y + hg, d))

    def part(s, name, build, u, y, o=0.0, color="#ffffff", scale=1, seed=None, probe=None):
        s.note(build, u, y, scale, name)
        s.S.parts.place(
            name,
            build,
            s.at(u, y, o),
            s.yaw,
            scale,
            color,
            float(s.S.rng.random()) if seed is None else seed,
            None if probe is None else probe - s.at(u, y, o),
        )  # asked for as a point of the wall, kept as a step from the piece

    def box(s, u, y, o, w, h, d, mat="sill", col="#c4bba8", age=0.6, bevel=0.012, mask=(0.2, 0, 0.2, 0), dens=6, faces="ulrfd"):
        s.S.bag.box(
            s.ch,
            mat,
            s.at(u, y, o),
            s.U,
            UP,
            s.N,
            (w, h, d),
            bevel=bevel,
            tint=(*(hexrgb(col) if isinstance(col, str) else col), age),
            mask=mask,
            dens=dens,
            faces=faces,
            uv0=s.uvo,
        )

    def corner(s, end):
        """Does the wall turn here, or does another house go on from it?"""
        from shapely.geometry import Point, Polygon

        q = s.at(s.w + 0.15 if end else -0.15, 0, -0.15)[[0, 2]]
        return not any(len(b["poly"]) > 2 and Polygon(b["poly"]).distance(Point(*q)) < 0.06 for b in s.S.plan.d["buildings"])

    def rise(s, name, u, y0, y1, half=0.02):
        s.rises.append((name, u, y0, y1, half))

    def plinth(s, u0, u1, y):
        s.feet.append((u0, u1, y))

    def band(s, y, prof, u0=0.0, u1=None, col="#c4bba8", mat="sill", age=0.6, mask=(0, 0, 0, 0), dens=6, worn=False, mitre=(False, False)):
        u1 = s.w if u1 is None else u1
        first = len(s.S.bag.atlas.w)
        s.bands.append((u0, u1, y + min(q[1] for q in prof), y + max(q[1] for q in prof)))
        s.S.bag.sweep(
            ("lite_" if worn else "") + s.ch,
            mat,
            [s.at(u0, y), s.at(u1, y)],
            prof,
            side=s.N,
            tint=(*(hexrgb(col) if isinstance(col, str) else col), age),
            mask=mask,
            dens=dens,
            caps=True,
            uv0=s.uvo,
            mitre=mitre,
        )
        if worn:
            s.worn(y, np.array(prof, float), u0, u1, np.array(hexrgb(col) if isinstance(col, str) else col), mat, age, mask, first)

    def worn(s, y, prof, u0, u1, col, mat, age, mask, chart):
        """The same cornice after a hundred and thirty years, for whoever passes under it: the nose has lost its edge and here and there a bite, rain has left its
        black on the top and under the drip, and the wall below lies in its shade. It borrows the light of the clean one, which stays on phones."""
        rng = np.random.default_rng(int(abs(s.O[0] * 331 + s.O[2] * 173 + y * 59)) + 3)
        n = max(3, int((u1 - u0) / 0.62))
        u = np.linspace(u0, u1, n + 1)
        u[1:-1] += rng.uniform(-0.19, 0.19, n - 1)
        k = len(prof)
        far = prof[:, 0].max()
        nose = np.clip(prof[:, 0] / far, 0, 1) ** 2
        bite = np.where(rng.random(n + 1) < 0.13, rng.uniform(0.25, 0.75, n + 1), rng.uniform(0.03, 0.13, n + 1))
        bite[[0, -1]] = 0.05
        o = prof[None, :, 0] * (1 - bite[:, None] * nose[None]) - 0.002 * (prof[None, :, 0] > 0)
        h = prof[None, :, 1] + rng.normal(0, 0.003, (n + 1, 1)) - (bite[:, None] > 0.2) * 0.02 * nose[None]
        pl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        wash = np.interp(u, np.arange(u0 - 1, u1 + 2.2, 1.1), rng.uniform(0, 1, len(np.arange(u0 - 1, u1 + 2.2, 1.1))))
        P, N, uv, T, M, L, F = [], [], [], [], [], [], []
        for e in range(k - 1):
            d = prof[e + 1] - prof[e]
            m = np.array([d[1], -d[0]]) / max(1e-6, np.hypot(*d))
            dirt = 0.30 * (m[1] > 0.5) + 0.34 * (m[1] < -0.4) + 0.10
            for i in range(n):
                j = len(P)
                for a, q in ((i, e), (i + 1, e), (i + 1, e + 1), (i, e + 1)):
                    P.append(s.at(u[a], y + h[a, q], o[a, q]))
                    N.append(unit(s.N * (m[0] + 0.5 * nose[q] * (bite[a] > 0.2)) + UP * m[1]))
                    uv.append((u[a] + s.uvo[0], pl[q] + s.uvo[1]))
                    T.append(
                        (*np.clip(col * (1 - dirt * (0.35 + 0.85 * wash[a])) * (0.92 if bite[a] > 0.2 and nose[q] > 0.5 else 1), 0, 1), age)
                    )
                    M.append(mask)
                    L.append((u[a] - u0, pl[q]))
                f = [(j, j + 1, j + 2), (j, j + 2, j + 3)]
                F += f if np.cross(P[j + 1] - P[j], P[j + 2] - P[j]) @ (s.N * m[0] + UP * m[1]) > 0 else [t[::-1] for t in f]
        for a, g in ((0, -1), (n, 1)):
            j = len(P)
            c = prof.mean(0)
            q_ = [(0, c[1], pl[k // 2])] + [(o[a, q], h[a, q], pl[q]) for q in range(k)]
            for x, v, l in q_:
                P.append(s.at(u[a], y + v, x))
                N.append(s.U * g)
                uv.append((x + s.uvo[0], v + s.uvo[1]))
                T.append((*np.clip(col * 0.85, 0, 1), age))
                M.append(mask)
                L.append((u[a] - u0, l))
            for q in range(1, k):
                f = (j, j + q, j + q + 1)
                F.append(f if np.cross(P[f[1]] - P[j], P[f[2]] - P[j]) @ s.U * g >= 0 else f[::-1])
        s.S.bag.add("rich_" + s.ch, mat, P, N, F, uv, T, M, L, chart + LENT)
        lo = y + prof[:, 1].min()
        wall = next((q for q in s.skins if q[0] < lo - 0.2 and q[1] > lo - 0.01 and q[4] <= u0 + 0.01 and q[5] >= u1 - 0.01), None)
        if wall is None:
            return
        _, _, wm, wt, a0, _, wc, v0 = wall
        cuts = sorted([(x[0], x[1]) for x in s.holes if x[2] < lo and x[3] > lo - 0.17])
        at = u0
        runs = []
        for a, b in cuts:
            a > at + 0.05 and runs.append((at, a))
            at = max(at, b)
        u1 > at + 0.05 and runs.append((at, u1))
        for a, b in runs:
            V = [(a, lo - 0.16), (b, lo - 0.16), (b, lo + 0.01), (a, lo + 0.01)]
            f = [(0, 1, 2), (0, 2, 3)]
            f = f if np.cross(s.U, UP) @ s.N > 0 else [t[::-1] for t in f]
            s.S.bag.add(
                "rich_" + s.ch,
                wm,
                [s.at(*q, 0.004) for q in V],
                s.N,
                f,
                [(q[0] + s.uvo[0], q[1] + s.uvo[1]) for q in V],
                [(*np.array(wt[:3]) * c, wt[3]) for c in (1, 1, 0.70, 0.70)],
                (0, 0, 0, 0),
                [(q[0] - a0, q[1] - v0) for q in V],
                wc + LENT,
            )

    def skin(s, y0, y1, mat="plaster", tint=None, courses=None, u0=0.0, u1=None, foot=True, cap=True, dens=None, reveal=None):
        """The wall between two heights, cut by its openings. `courses` = (height of a course, depth) cuts horizontal channels in it."""
        u1 = s.w if u1 is None else u1
        tint = (*(tint if tint is not None else s.tint), s.age)
        H = [h for h in s.holes if h[3] > y0 + 0.01 and h[2] < y1 - 0.01 and h[1] > u0 and h[0] < u1]
        g = max(s.g0, s.g1)
        dens = max(dens or s.dens, 5 if H else 2)
        us, vs = {u0, u1}, {y0, y1}
        if foot and y0 < g + 0.9 < y1:
            vs.add(g + 0.9)
        cap = 0.6 if cap is True else cap or 0  # metres under the top where the black of the coping runs down
        if cap and y1 - cap > y0:
            vs.add(y1 - cap)
        for h in H:
            us |= {h[0], h[1], h[0] - 0.2, h[1] + 0.2}
            vs |= {h[2], h[3], h[2] - 1.2}

        def clean(q, lo, hi):
            q = sorted(x for x in q if lo - 1e-6 <= x <= hi + 1e-6)
            return [x for i, x in enumerate(q) if i == 0 or x - q[i - 1] > 0.004]

        joints = np.arange(y0 + courses[0], y1 - 0.1, courses[0]) if courses else []
        cut = {}
        for y in joints:
            vs = {v for v in vs if abs(v - y) > 0.03 or any(abs(v - e) < 1e-6 for h in H for e in h[2:4])}
            for dy, dp in ((-0.022, 0), (-0.010, 1), (0.010, 1), (0.022, 0)):
                vs.add(y + dy)
                cut[round(y + dy, 5)] = (dp, dy)
        us, vs = clean(us, u0, u1), clean(vs, y0, y1)
        a, b = np.meshgrid(us, vs)
        a, b = a.ravel(), b.ravel()
        nu = len(us)
        F = []
        for j in range(len(vs) - 1):
            for i in range(nu - 1):
                cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
                if not any(h[0] < cu < h[1] and h[2] < cv < h[3] for h in H):
                    k = j * nu + i
                    F += [(k, k + 1, k + nu + 1), (k, k + nu + 1, k + nu)]
        if not F:
            return
        off = np.array([courses[1] * cut.get(round(v, 5), (0, 0))[0] if courses else 0 for v in vs])
        tilt = np.array([-np.sign(cut[round(v, 5)][1]) * cut[round(v, 5)][0] if courses and round(v, 5) in cut else 0 for v in vs])
        oj, tj = np.repeat(off, nu), np.repeat(tilt, nu)
        P = s.O + a[:, None] * s.U + (b)[:, None] * UP - oj[:, None] * s.N
        Nn = s.N + tj[:, None] * UP * 0.9
        Nn /= np.linalg.norm(Nn, axis=1)[:, None]
        gy = s.g0 + (s.g1 - s.g0) * a / s.w
        M = np.zeros((len(a), 4))
        M[:, 3] = oj > 0
        for h in H:
            if h[2] > g + 0.4:
                M[:, 0] = np.where((a >= h[0] - 0.03) & (a <= h[1] + 0.03) & (np.abs(b - h[2]) < 0.012), 1, M[:, 0])
        if foot:
            M[:, 1] = np.clip(1 - (b - gy) / 0.9, 0, 1)
        if cap:
            M[:, 2] = np.clip(1 - (y1 - b) / cap, 0, 1)
            M[:, 0] = np.maximum(M[:, 0], M[:, 2] * 0.35)
        chart = s.S.bag.atlas.chart(us[-1] - us[0], vs[-1] - vs[0], dens)
        s.skins.append((y0, y1, mat, tint, us[0], us[-1], chart, vs[0]))
        s.S.bag.add(s.ch, mat, P, Nn, F, np.stack([a + s.uvo[0], b + s.uvo[1]], 1), tint, M, np.stack([a - us[0], b - vs[0]], 1), chart)
        for h in H:
            lo, hi = max(h[2], y0), min(h[3], y1)
            d = h[4]
            r = dict(tint=h[5] if len(h) > 5 else tint, dens=8 if dens > 5 else 4, uv0=s.uvo)
            m = reveal or mat
            q = s.S.bag.quad
            q(s.ch, m, s.at(h[0], lo), -s.N, UP, d, hi - lo, **r)
            q(s.ch, m, s.at(h[1], lo, -d), s.N, UP, d, hi - lo, **r)
            if hi == h[3]:
                q(s.ch, m, s.at(h[0], hi, -d), s.U, s.N, h[1] - h[0], d, **r)
            if lo == h[2]:
                q(s.ch, "sill", s.at(h[0], lo), s.U, -s.N, h[1] - h[0], d, tint=(*hexrgb("#b9b09d"), 0.7), dens=6)


def sides(S, b):
    """Every side seen from outside, and what stands against it: (index, start, direction, width, outward, kind, height of the neighbour)."""
    poly = np.array(b["poly"], float)
    c = poly.mean(0)
    k = len(poly)
    out = []
    roads = S.plan.roads.values()
    for i in range(k):
        a, e = poly[i], poly[(i + 1) % k]
        U = e - a
        w = np.linalg.norm(U)
        U = U / w
        n = np.array([-U[1], U[0]])
        m = (a + e) / 2
        if (m - c) @ n < 0:
            n = -n
        if np.cross(v3(U[0], 0, U[1]), UP) @ v3(n[0], 0, n[1]) < 0:
            a, e, U = e, a, -U
        by = 0.0
        ends = [Point(a + (e - a) * t + n * 0.7) for t in (0.12, 0.5, 0.88)]
        for o in S.plan.d["buildings"]:  # a neighbour that hides only a piece of this side does not hide it
            if o is not b and o["floors"] and all(Polygon(o["poly"]).contains(t) for t in ends):
                by = max(by, o["y"] + 0.12 + HEIGHT.get(o["style"], lambda f: f * 3.2)(o["floors"]))
        d = min(abs(r.project(m[None])[1][0]) - r.width / 2 for r in roads)
        kind = "front" if i in b["fronts"] else "party" if by else "side" if d < 12 else "back"
        out.append((i, a, v3(U[0], 0, U[1]), w, v3(n[0], 0, n[1]), kind, by))
    return poly, out


def shown(S, b, a, U, w, N, far=130):
    """Is a side that turns its back really behind? Not if whoever rides past has it before his eyes for ten metres of road with nothing in between."""
    m = np.asarray(a, float) + U[[0, 2]] * w / 2
    n = N[[0, 2]]
    near = [
        Polygon(o["poly"])
        for o in S.plan.d["buildings"]
        if o is not b and o["floors"] and len(o["poly"]) > 2 and Polygon(o["poly"]).distance(Point(*m)) < far
    ]
    hits = 0
    line = np.array([q[:2] for q in S.plan.d["route"]], float)
    for e in line:
        v = e - m
        if 6 < np.hypot(*v) < far and v @ n > 0.22 * np.hypot(*v) and not any(LineString([e, m + n * 0.6]).intersects(q) for q in near):
            hits += 1
    return hits >= 7


def room(S, b, o, u, out=1.9, half=1.5):
    """Does a balcony fit here, or would it touch the house next door?"""
    q = [Point(*o.at(u + k, 0, out)[[0, 2]]) for k in (-half, half)]
    return all(Polygon(c["poly"]).distance(t) > 0.9 for c in S.plan.d["buildings"] if c is not b and len(c["poly"]) > 2 for t in q)


HEIGHT = {
    "umbertino": lambda f: 4.7 + (f - 1) * 3.85,
    "palazzina": lambda f: f * 3.2 + 0.6,
    "rationalist": lambda f: f * 4.1,
    "rettorato": lambda f: 16.7,
}


def top(S, ch, poly, y, rng, kind="flat"):
    """Terraces nobody sees from the street, and what shows above the cornice."""
    c = poly.mean(0)
    P = np.array([v3(p[0], y, p[1]) for p in poly])
    F = [(0, i, i + 1) for i in range(1, len(P) - 1)]
    g = np.cross(P[1] - P[0], P[2] - P[0])
    F = F if g[1] > 0 else [f[::-1] for f in F]
    lo, hi = poly.min(0), poly.max(0)
    S.bag.add(ch, "cement", P, UP, F, poly, (0.6, 0.57, 0.53, 0.7), (0, 0, 0, 0), poly - lo, S.bag.atlas.chart(*(hi - lo), 1.5))
    q = lambda r=0.7: (lambda p: v3(p[0], y, p[1]))(c + (poly[rng.integers(len(poly))] - c) * rng.uniform(0.1, r))
    lit_ = S.plan.name == "colosseo"  # against a night sky an aerial is a broken thread
    for _ in range(rng.integers(2, 6)):
        q_, a_, k_ = q(0.92), rng.uniform(0, 6), rng.uniform(1, 1.6)
        lit_ or S.parts.place("antenna", K.antenna, q_, a_, k_)
    for _ in range(rng.integers(1, 4)):
        S.parts.place("dish", K.dish, q(0.92) + UP * 0.3, 2.4)
    for _ in range(rng.integers(1, 4)):
        S.parts.place(
            "chimney", K.chimney, *(lambda p: (p, rng.uniform(0, 3), rng.uniform(1.1, 1.5), "#b9a98e", 0.5, UP * 2.4))(q(0.9))
        )  # its light is read over it: a chimney is wider than the arm that reads


def shutters(rng, f):
    v = [("0", "0"), ("2.95", "2.95"), ("2.7", "3.0"), ("0", "2.9"), ("0.35", "0.2"), ("1.9", "2.6"), ("0.0", "0.35")][
        rng.choice(7, p=[0.36, 0.22, 0.12, 0.07, 0.11, 0.06, 0.06])
    ]
    return v[0], v[1]


PAINTS = ["#c7a07a", "#b98a63", "#d8c39c", "#9c6750", "#c8b39e", "#b9a98c", "#d09a66", "#a98b72", "#c9a184", "#b7785a"]


def hue(c, rng):
    """The colour in the plan, as each owner mixed it: no two houses on a street are painted the same."""
    k = rng.uniform(0, 0.6)
    q = np.array(hexrgb(c)) * (1 - k) + np.array(hexrgb(rng.choice(PAINTS))) * k
    q = q * 0.72 + q.mean() * np.array([1.04, 1.0, 0.95]) * 0.28  # forty years of traffic take the orange out
    return tuple(np.clip(q * rng.uniform(0.80, 1.08) + rng.normal(0, 0.012, 3), 0.05, 0.92))


def umbertino(S, b):
    rng = np.random.default_rng(4000 + b["seed"] * 11 + sum(map(ord, b["id"])))
    S.rng = rng
    poly, W = sides(S, b)
    ch = S.chunk(b["poly"], 40)
    n = b["floors"]
    fl = max(float(S.plan.y(*p)) for p in poly) + 0.12
    H0, H = 4.7, 3.85
    T = fl + H0 + (n - 1) * H
    y1 = fl + H0
    tint = hue(COLORS[b.get("color", "ochre")], rng)
    night = S.plan.name == "colosseo"
    base = np.array(hexrgb(rng.choice(["#b9ae99", "#c2b190", "#ad9f8b", "#c9b591"]))) if rng.random() < 0.75 else np.array(tint) * 0.92
    age = float(np.clip(rng.beta(2.6, 2), 0.2, 0.95))
    stone = rng.choice(STONES)
    stone = "#%02x%02x%02x" % tuple(int(int(stone[k : k + 2], 16) * 0.62) for k in (1, 3, 5)) if night else stone
    shut = ["#38523c", "#3f5a45", "#4b3a2c", "#54402f", "#2f4a3a", "#5b5142"][rng.integers(6)]
    shut = "#%02x%02x%02x" % tuple(round(int(shut[k : k + 2], 16) * 0.5 + 22) for k in (1, 3, 5)) if night else shut
    iron = IRON[rng.integers(len(IRON))]
    hood = rng.permutation(["ped", "hood", "flat"])
    quoin = rng.random() < 0.6
    door = SHUTTER[rng.integers(1, 5)]
    ww, pitch = rng.uniform(1.08, 1.2), rng.uniform(2.85, 3.3)
    ww = round(ww, 1) + 0.05
    for i, a, U, w, N, kind, by in W:
        o = Wall(S, ch, a, U, w, N, tint, age, rng.uniform(0, 40, 2), 7 if kind in ("front", "side") else 2.5)
        y0 = min(o.g0, o.g1) - 0.4
        if i == b.get("blind"):
            blind.side(S, o, T, rng)
            continue
        if kind == "party":
            if T + 0.5 > by + 0.2:
                o.skin(by - 0.3, T + 0.5, foot=False, tint=shade("#a99f8f", rng))
            continue
        if kind == "back":
            if shown(S, b, a, U, w, N):
                yard(S, b, o, w, n, fl, H0, H, T, y0, shut, iron, stone, i)
                continue
            for f in range(n):
                for u in np.arange(1.8, w - 1.2, 3.6):
                    y = fl + (0 if f == 0 else H0 + (f - 1) * H) + 1
                    o.hole(u, y, 1.0, 1.7)
                    o.part("win_back", K.window(1.0, 1.7, "roll:0.4"), u, y, color=shut)
            o.skin(y0, T + 0.3)
            continue
        nb = max(2, round((w - 0.6) / pitch))
        m = (w - (nb - 1) * w / nb) / 2
        us = [m + k * w / nb for k in range(nb)]
        front = kind == "front"
        di = nb // 2 if rng.random() < 0.6 else rng.integers(1, max(2, nb - 1))
        shops = set()
        if front and b.get("shop"):
            free = [k for k in range(nb) if k != di or not b.get("door")]
            rng.shuffle(free)
            shops = set(free[: int(b["shop"])])
        if front and not b.get("shop") and rng.random() < 0.5:
            shops = {k for k in rng.permutation(nb)[:1] if k != di}
        o.levels = [fl + H0 + (f - 1) * H for f in range(1, n)]
        # ground floor
        for k, u in enumerate(us):
            if front and k == di and k not in shops:
                o.hole(u, fl - 0.1, 1.75, 3.35, 0.42)
                o.part("portone", K.portone(1.75, 3.35), u, fl - 0.1, -0.18, door)
                fine = S.plan.name == "colosseo"
                o.part("portal", K.ashlar(1.75, 3.35) if fine else K.surround(1.75, 3.35, "portal"), u, fl - 0.1, 0, stone)
                fine and o.part("knobs", K.knobs, u, fl - 0.1, 0, "#ffffff")
                fine or o.box(u, fl - 0.27, 0.02, 2.1, 0.52, 0.72, col="#a39a87", mask=(0.1, 0.5, 0, 0), faces="ulrf")
                o.hang("buzzer", K.buzzer, u + 1.32, fl + 1.35, 0.06)
                continue
            if k in shops:
                sw = 2.35
                st = "shut" if rng.random() < 0.55 else "half" if rng.random() < 0.3 else "open"
                o.hole(u, fl - 0.1, sw, 3.0, 0.34)
                o.part(
                    f"shop_{st}", K.shop(sw, 3.0, st), u, fl - 0.1, 0, rng.choice(["#8a8d8a", "#6d7a72", "#7a6a58", "#5f6d78", "#8f8a80"])
                )
                o.part("shopframe", K.surround(sw, 3.0, "shop"), u, fl - 0.1, 0, stone)
                o.box(u, fl - 0.33, -0.10, sw + 0.06, 0.5, 0.42, col="#9c9482", mask=(0.1, 0.5, 0, 0), faces="ulrf")
                S.shop(o, u, fl - 0.1, sw, 3.0, st, rng, bool(b.get("pharmacy")) and k == min(shops))
                continue
            o.hole(u, fl + 1.55, 1.0, 1.65)
            o.part("win_gd" if night else "win_g", K.window(1.0, 1.65, "bars:1" if night else "bars"), u, fl + 1.55, 0, iron)
            o.part("sur_g", K.surround(1.0, 1.65, "flat"), u, fl + 1.55, 0, stone)
            if rng.random() < 0.7:
                o.hole(u, fl + 0.16, 0.7, 0.36, 0.2)
                o.part("cellar", K.cellar, u, fl + 0.16, 0, iron)
                K.cellar_back(o, u, fl + 0.16)
        c = (0.44, 0.026)
        dcol = np.array(hexrgb(stone)) * 0.8
        pl = fl + 0.92
        xs = sorted((h[0] - 0.2, h[1] + 0.2) for h in o.holes if h[2] < fl)
        x = 0.0  # plinth between the doors
        o.skin(y0, y1 - 0.12, "plaster", base, c)
        for x0, x1 in xs + [(w, w)]:
            if x0 - x > 0.1 and night:
                slabs(S, o, ch, x, min(x0, w), y0, pl, hexrgb(stone), rng.integers(1 << 30))
            elif x0 - x > 0.1:
                S.bag.sweep(
                    ch,
                    "sill",
                    [o.at(x, 0), o.at(min(x0, w), 0)],
                    [(0.05, y0), (0.05, pl - 0.05), (0.025, pl), (0, pl + 0.005)],
                    side=N,
                    tint=(*dcol, 0.9),
                    mask=[(0, 1, 0, 0), (0, 0.2, 0, 0), (0.2, 0, 0, 0), (0, 0, 0, 0)],
                    dens=7,
                    uv0=o.uvo,
                    caps=True,
                )
            x = x1
        # above
        for f in range(1, n):
            yf = fl + H0 + (f - 1) * H
            hg = 2.15 if f < n - 1 or n < 4 else 1.75
            hg = 2.3 if f == 1 else hg
            kindw = hood[0] if f == 1 else hood[1] if f == 2 else "flat"
            lod = "" if f < 2 else "~"
            for k, u in enumerate(us):
                if front and f == 1 and k == di and rng.random() < 0.75:
                    o.hole(u, yf + 0.06, ww, 2.95)
                    p, q = shutters(rng, f)
                    o.part(f"wF_{ww}_{p}_{q}", K.window(ww, 2.95, f"shut:{p},{q}"), u, yf + 0.06, 0, shut)
                    o.part(f"sF_{ww}_{kindw}", K.surround(ww, 2.95, kindw), u, yf + 0.06, 0, stone)
                    balcony(o, u, yf, 2.6, rng, iron, stone)
                    continue
                p, q = shutters(rng, f)
                o.hole(u, yf + 0.95, ww, hg)
                o.part(f"w_{ww}_{hg}_{p}_{q}{lod}", K.window(ww, hg, f"shut{lod}:{p},{q}"), u, yf + 0.95, 0, shut)
                o.part(f"s_{ww}_{hg}_{kindw}", K.surround(ww, hg, kindw), u, yf + 0.95, 0, stone)
                if rng.random() < 0.19:
                    rng.integers(1, 5)
                    night or K.laundry(S, o.name, o.at, o.yaw, u, yf + 0.85, 0.16)
                elif rng.random() < 0.10:
                    [
                        potted.put(S, o.at(u + q, yf + 0.97, 0.02), o.yaw + 9 * q, 0.62, rng, potted.pick(rng, True))
                        for q in (-0.3, 0.05, 0.32)
                    ]
        o.skin(y1 - 0.12, T, "plaster")
        o.band(
            y1 - 0.16,
            [(0, 0), (0.05, 0.02), (0.07, 0.12), (0.16, 0.17), (0.17, 0.27), (0.03, 0.31), (0, 0.32)],
            col=stone,
            mask=(0.25, 0, 0.3, 0),
            worn=True,
        )
        o.band(y1 + 0.82, [(0, 0), (0.05, 0.015), (0.055, 0.09), (0, 0.11)], col=stone, mask=(0.2, 0, 0, 0), worn=True)
        for f in range(2, n):
            o.band(
                fl + H0 + (f - 1) * H - 0.03,
                [(0, 0), (0.045, 0.015), (0.05, 0.12), (0, 0.14)],
                col=stone if rng.random() < 0.6 else tint,
                mask=(0.2, 0, 0, 0),
                dens=4,
            )
        o.band(
            T - 0.62,
            [
                (0, 0),
                (0.05, 0.01),
                (0.055, 0.22),
                (0.10, 0.25),
                (0.11, 0.40),
                (0.16, 0.44),
                (0.56, 0.50),
                (0.60, 0.62),
                (0.68, 0.74),
                (0.69, 0.84),
                (0.62, 0.87),
                (0, 0.98),
            ],
            col=stone,
            mask=(0.35, 0, 0.4, 0),
            dens=5,
        )
        mo = max(3, round(w / 0.62))
        [o.part("modillion", K.modillion, (k + 0.5) * w / mo, T - 0.16, 0, stone) for k in range(mo)]
        if quoin:
            o.trims += [(0, 0.62, y1, T, "quoin"), (w - 0.62, w, y1, T, "quoin")]
            for x, sg in ((0, 1), (w, -1)):
                for q in range(int((T - 0.7 - y1 - 0.2) / 0.46)):
                    l = 0.62 if q % 2 else 0.4
                    o.box(x + sg * l / 2, y1 + 0.4 + q * 0.46, 0.012, l, 0.42, 0.05, col=stone, bevel=0, faces="fudlr", dens=4)
        # added in a hundred and thirty years
        for u in (0.22, w - 0.22):
            if rng.random() < 0.75:
                y = min(y1 + 0.1, o.g0 + 4.4)
                while y < T - 0.9:
                    l = min(3.0, T - 0.75 - y)
                    o.part(f"pipe_{l:.1f}", K.pipe(round(l, 1)), u, y, 0.02, "#8d7f6c")
                    y += l
                o.part("pipe_iron", K.pipe(4.4), u, o.g0 + 0.05, 0.05, "#4a4640", probe=o.at(u, o.g0 + 2.4, 0.27))
        if rng.random() < 0.8:
            y = y1 + 0.55 + rng.uniform(-0.1, 0.1)
            S.bag.tube(
                ch,
                "prop",
                [o.at(u, y + 0.02 * np.sin(u * 2.1), 0.025) for u in np.linspace(0.1, w - 0.1, 9)],
                0.012,
                4,
                tint=(0.10, 0.10, 0.10),
                mask=(0.7, 0, 0, 0),
            )
            S.bag.tube(
                ch,
                "prop",
                [o.at(u, y - 0.06 + 0.015 * np.sin(u * 1.3 + 1), 0.02) for u in np.linspace(0.1, w - 0.1, 9)],
                0.007,
                4,
                tint=(0.75, 0.72, 0.66),
                mask=(0.7, 0, 0, 0),
            )
        if rng.random() < 0.6:
            u = rng.choice(us) + w / nb / 2
            u < w - 0.5 and S.bag.tube(
                ch,
                "prop",
                [o.at(u, o.g0 + (o.g1 - o.g0) * u / w - 0.05, 0.07), o.at(u, T - 0.5, 0.07)],
                0.014,
                5,
                tint=hexrgb("#b9a23e"),
                mask=(0.5, 0, 0, 0.5),
            )
        for u in us[:-1]:
            if rng.random() < 0.13:
                o.hang("aircon", K.aircon, u + w / nb / 2, fl + H0 + rng.integers(0, n - 1) * H + 1.1)
        S.tags(o, fl, w, [h for h in o.holes if h[2] < fl + 2.6], rng, 1.0 if front else 1.4)
        if S.night:
            for u in np.arange(min(w / 2, 5.0), w - 2, 15.0):
                u = min(us, key=lambda q: abs(q - u)) + w / nb / 2 if nb > 1 else u
                u = min(u, w - 0.6)
                free = lambda q: min(
                    [max(h[0] - q, q - h[1]) for h in o.holes if h[2] < fl + 4.6 and h[3] > fl + 2.6], default=9
                )  # nobody hangs a lantern in front of a window: it would burn the frame white
                if free(u) < 0.5:
                    u = min(np.arange(0.6, w - 0.5, 0.1), key=lambda q: abs(q - u) + 20 * max(0, 0.5 - free(q)))
                q = o.at(u, fl + 4.0, 0.02)
                o.part("lantern", K.lantern(), u, fl + 4.0, 0.02)
                S.lit.append(["lantern", len(S.parts.items["lantern"]) - 1, 5.2, 2.7, 0.95])
                S.lamps.append(["lantern", *map(float, q + N * 0.72 - UP * 0.05), 0])
    top(S, ch, poly, T + 0.3, rng)


def yard(S, b, o, w, n, fl, H0, H, T, y0, shut, iron, stone, i, half=None):
    """The side over the courtyard, when one sees it. No architect drew it: a column of kitchens with a balcony each, one of bathrooms added when the water came upstairs, and
    the rest are windows that nobody ever made to match. A few kinds of window for all of them, because every new kind is one more call."""
    from . import skin

    half = half or ("win_back", K.window(1.0, 1.7, "roll:0.4"))
    rng = np.random.default_rng([b["seed"], i, 1890])
    D_ = skin.Damp(b["seed"] * 31 + i, 0.8, 0.4, 0.5, True, slow=0.36, dark=0.34)
    D_.splash = 0.40, 0.3
    o.levels = [fl + H0 + (f - 1) * H for f in range(1, n)]
    us = np.arange(1.8, w - 1.2, 3.6)
    us = us + (w - us[0] - us[-1]) / 2
    k_ = len(us)
    bath = int(rng.integers(k_)) if k_ > 2 else -1
    free = [k for k in range(k_) if k != bath and w > 6 and room(S, b, o, us[k])]
    cook = int(rng.choice(free)) if free else -1
    last = None
    for f in range(n):
        y = fl + (0 if f == 0 else H0 + (f - 1) * H)
        for k, u in enumerate(us):
            if k == bath:
                o.hole(u, y + 1.75, 0.6, 0.95, 0.24)
                o.part("win_bath", K.window(0.6, 0.95, "plain", 0.24), u, y + 1.75, 0, shut)
                o.part("sill_0.6", K.sill(0.6), u, y + 1.75, 0, stone)
                continue
            if k == cook and f:
                o.hole(u, y + 0.06, 1.0, 2.6, 0.24)
                o.part("win_kitchen", K.window(1.0, 2.6, "roll:0.3", 0.24), u, y + 0.06, 0, shut)
                balcony(o, u, y, 2.6, rng, iron, stone, 1.15, False)
                rng.random() < 0.4 and K.laundry(S, o.name, o.at, o.yaw, u, y + 1.02, 1.17)
                continue
            r = str(rng.choice([q for q in ("0", "0.4", "1") if q != last]))
            last = r
            o.hole(u, y + 1, 1.0, 1.7, 0.24)
            o.part(*(half if r == "0.4" else ("win_back" + r, K.window(1.0, 1.7, "roll:" + r, 0.24))), u, y + 1, 0, shut)
            [
                rng.random() < 0.6 and D_.run(u + q, y + 0.95, rng.uniform(0.5, 1.8), rng.uniform(0.05, 0.12), rng.uniform(0.25, 0.5))
                for q in (-0.54, 0.54)
            ]
            o.part("sill_1.0", K.sill(1.0), u, y + 1, 0, stone)
            if f and rng.random() < 0.16 and u + 1.5 < w:
                o.hang("aircon", K.aircon, u + 1.1, y + 0.5)
    for _ in range(3):
        D_.run(rng.uniform(0.4, w - 0.4), T - 0.05, rng.uniform(1.4, 4.0), rng.uniform(0.14, 0.32), rng.uniform(0.25, 0.42))
    skin.wall(o, y0, T, damp=D_, fine=T - 0.1, step=1.7, eaves=True)
    o.band(fl + H0 - 0.2, [(0, 0), (0.05, 0.015), (0.06, 0.15), (0, 0.17)], col=stone, mask=(0.2, 0, 0.2, 0), dens=4)
    o.band(
        T - 0.30,
        [(0, 0), (0.06, 0.01), (0.08, 0.14), (0.34, 0.18), (0.36, 0.34), (0.30, 0.37), (0, 0.60)],
        col=stone,
        mask=(0.35, 0, 0.4, 0),
        dens=4,
    )
    if bath >= 0:
        u, y = us[bath] + 0.62, o.g0 + 0.1
        while y < T - 0.5:
            l = min(3.0, T - 0.35 - y)
            o.part(f"pipe_{l:.1f}", K.pipe(round(l, 1)), u, y, 0.02, "#8d7f6c")
            y += l


def slabs(S, o, ch, x0, x1, y0, top, col, seed):
    """The plinth of a house on a street where headlights pass: slabs of travertine a stride long, five centimetres out of the wall, every one its own tone, a coping on them and a black joint between two. At a corner the two sides meet in an edge, they do not melt into each other."""
    rng = np.random.default_rng(int(seed))
    D, C = 0.05, 0.09
    lo, hi = (x0 - D if x0 < 0.01 and o.corner(False) else x0), (x1 + D if x1 > o.w - 0.01 and o.corner(True) else x1)
    n = max(1, round((hi - lo) / 0.92))
    cut = np.linspace(lo, hi, n + 1)
    cut[1:-1] += rng.uniform(-0.06, 0.06, n - 1)
    col = np.array(col)
    o.box(
        (lo + hi) / 2,
        (y0 + top) / 2 - 0.02,
        0.012,
        hi - lo - 0.02,
        top - y0 - 0.04,
        0.05,
        col=col * 0.3,
        age=0.95,
        bevel=0,
        mask=(0, 0.6, 0, 0),
        faces="f",
    )
    for i, (a, b) in enumerate(zip(cut[:-1], cut[1:])):
        first, last = i == 0 and lo < x0, i == n - 1 and hi > x1
        j0, j1 = (0 if first else 0.005), (0 if last else 0.005)
        f = "fu" + ("" if first else "l") + ("" if last else "r")
        t = np.clip(col * rng.uniform(1.0, 1.45) * np.array([1, rng.uniform(0.97, 1.0), rng.uniform(0.90, 0.98)]), 0, 1)
        vein = tuple(
            np.random.default_rng([int(seed), i]).uniform(0, 1.6, 2)
        )  # no two of them come from the same block: the stains of one were the stains of all
        slab = lambda y, h, out, c, bevel, mask, f: S.bag.box(
            ch,
            "ashlar",
            o.at((a + j0 + b - j1) / 2, y, 0),
            o.U,
            UP,
            o.N,
            (b - a - j0 - j1, h, out),
            bevel=bevel,
            tint=(*np.clip(c, 0, 1), rng.uniform(0.6, 0.9) * 0.4),
            mask=mask,
            dens=6,
            faces=f,
            uv0=vein,
        )
        slab((y0 + top - C) / 2, top - C - y0, 2 * (D + rng.uniform(-0.004, 0.003)), t, 0.007, (0.1, 0.5, 0, 0), f)
        slab(top - C / 2 + 0.003, C, 2 * (D + 0.016), t * 1.08, 0.01, (0.35, 0, 0.1, 0), f + "d")


def balcony(o, u, y, w, rng, iron, stone, d=0.95, pots=True):
    o.slabs.append((u - w / 2, u + w / 2, y + 0.045))
    o.box(u, y - 0.02, d / 2, w, 0.13, d, col=stone, mask=(0.6, 0, 1, 0), dens=8)
    for q in (-1, 1):
        o.part("bracket", K.bracket, u + q * (w / 2 - 0.35), y - 0.09, 0, stone)
    r = round(w, 1)
    o.part(f"rail_{r}", K.rail(r, 1.0, 0.12), u - w / 2, y + 0.04, d - 0.05, iron)
    r = round(d - 0.05, 1)
    for q in (-1, 1):
        S = o.S
        S.parts.place(
            f"rail_{r}",
            K.rail(r, 1.0, 0.12),
            o.at(u + q * (w / 2 - 0.02), y + 0.04, d - 0.05),
            o.yaw + np.pi / 2,
            ((d - 0.05) / r, 1, 1),
            iron,
            rng.random(),
        )
    for _ in range(rng.integers(0, 4) if pots else 0):
        x = u + rng.uniform(-w / 2 + 0.25, w / 2 - 0.25)
        potted.put(o.S, o.at(x, y + 0.05, d - 0.28), o.yaw + 5 * x, rng.uniform(0.8, 1.1), rng)


def written(S, o, fl, pt, w, us, door):
    """Travertine does not flake, but in this neighbourhood nobody spares it: names on the plinth, on the pilasters, in the strip next to a window. Each one lies on a single plane, or it would float where the stone steps back. Computers only."""
    rng = np.random.default_rng(int(abs(o.O[0] * 53 + o.O[2] * 29)) + 3)
    S.desk = "rich_"
    bay = w / len(us)
    pick = lambda: int(rng.choice([8, 9, 10, 11, 8]))
    put = lambda u, y, out, q: S.decal(pick(), o.at(u, y, out + 0.002 * rng.random()), o.U, UP, q, q * 0.8)
    free = lambda u, q: q / 2 + 0.05 < u < w - q / 2 - 0.05 and (door is None or abs(u - us[door]) > 1.35 + q / 2)
    u = 0.3
    while u < w - 0.3:  # the plinth, from one end to the other, thick in places and then nothing for two metres
        q = rng.uniform(0.45, (pt - fl) / 0.8 - 0.06)
        free(u, q) and put(u, fl + q * 0.4 + rng.uniform(0.0, max(0.01, pt - fl - q * 0.8 - 0.02)), 0.115, q)
        u += rng.exponential(0.55) + 0.25 if rng.random() < 0.8 else rng.uniform(1.6, 2.6)
    for k in range(len(us) + 1):
        u = float(np.clip(k * bay, 0.3, w - 0.3))
        for y in np.arange(pt + 0.30, fl + 2.05, 0.42):
            rng.random() < 0.55 and put(u, y + rng.uniform(-0.06, 0.06), 0.115, rng.uniform(0.40, 0.52))
        for sg in (-1, 1):  # between the pilaster and the frame of the window
            x = u + sg * (bay / 2 - 0.75 - 0.275) / 2 + sg * 0.275 - sg * 0.05
            q = min(0.62, bay / 2 - 0.75 - 0.275 - 0.16)
            if q > 0.3 and 0.4 < x < w - 0.4 and (door is None or abs(x - us[door]) > 1.35 + q / 2):
                [
                    rng.random() < 0.5 and put(x, y + rng.uniform(-0.05, 0.05), 0.008, q * rng.uniform(0.85, 1))
                    for y in np.arange(pt + 0.3, fl + 2.0, 0.5)
                ]
    S.desk = ""


def rationalist(S, b):
    """The university of the thirties: travertine or brick, tall windows in a grid that never moves, no ornament at all."""
    rng = np.random.default_rng(9000 + b["seed"] * 17 + sum(map(ord, b["id"])))
    S.rng = rng
    poly, W = sides(S, b)
    ch = S.chunk(b["poly"], 40)
    n = b["floors"]
    frame = rng.choice(["#a29d91", "#948e80", "#827c6e"])
    H = 4.1
    fl = max(float(S.plan.y(*p)) for p in poly) + 0.15
    T = fl + n * H
    col = b.get("color", "travertine")
    skin, tint = (
        ("slab", (0.80, 0.775, 0.712))
        if col == "travertine"
        else ("brick", (0.95, 0.92, 0.88))
        if col in ("brick", "red", "ochre")
        else ("plaster", shade(COLORS[col], rng, 0.03))
    )
    trav = (0.80, 0.775, 0.712)
    paint = np.random.default_rng(b["seed"] + 71)
    main = int(paint.integers(4))
    ink = lambda: main if paint.random() < 0.6 else int(paint.integers(4))
    age = 0.72
    port = b.get("portico")
    deep = b.get("deep")
    ww = 1.5
    # ninety years of rain: no surround is as clean as its neighbour, and all of them are darker than the day they were cut. White and equal, a grid of them is a drawing of a building
    old = np.random.default_rng(b["seed"] * 13 + 5)
    worn = lambda c: (
        "#%02x%02x%02x"
        % tuple(
            int(np.clip(int(c[i : i + 2], 16) * k * m, 0, 255))
            for k in [old.choice([0.93, 1.0, 1.0, 1.05, 1.08])]
            for i, m in ((1, 1.0), (3, 0.99), (5, 0.965))
        )
    )
    for i, a, U, w, N, kind, by in W:
        front = kind == "front"
        o = Wall(S, ch, a, U, w, N, tint, age, rng.uniform(0, 40, 2), 6 if front else 4 if kind == "side" else 2.5)
        y0 = min(o.g0, o.g1) - 0.4
        nb = max(2, round(w / 3.4))
        us = [(k + 0.5) * w / nb for k in range(nb)]
        mid = nb // 2
        P = 3 * H - 0.6 if n > 3 else 2 * H - 0.6
        if kind == "party":
            if T > by + 0.2:
                o.skin(by - 0.3, T, foot=False)
            continue
        bays = range(mid - 2, mid + 3) if front and port and nb > 6 else ()
        for f in range(n):
            y = fl + f * H
            for k, u in enumerate(us):
                if k in bays and y < fl + P:
                    continue
                if f == 0 and front and k == mid:
                    o.hole(u, fl, 2.2, 3.2, 0.4)
                    o.part("door_uni", K.door(2.2, 3.2, "hall"), u, fl, -0.1, "#5b4a34")
                    o.part("door_frame", K.surround(2.2, 3.2, "shop"), u, fl, 0, "#cfc6b2")
                    o.box(u, fl - 0.11, 0.10, 2.7, 0.20, 0.62, col="#b3aa97", mask=(0.1, 0.5, 0, 0), faces="ulrf", bevel=0)
                    continue
                hg = 2.75 if f else 2.2
                if deep:  # walls half a metre thick: the glass is far back, the sill is a slab, the blinds stop where somebody left them
                    o.hole(u, y + 0.85, ww, hg, 0.46)
                    v = rng.choice([0.0, 0.3, 0.55, 0.9], p=[0.46, 0.22, 0.20, 0.12])
                    c = ink()
                    o.part(f"wr_d{hg}_{c}_{v}", K.window(ww, hg, f"grid:{v}:{c}", 0.40), u, y + 0.85, 0, frame)
                    o.part("sill_d", K.ledge(ww), u, y + 0.85, 0, worn("#9d9483"))
                    (rng.random() < 0.07) and o.hang("aircon", K.aircon, u + ww / 2 + 0.55, y + 1.5)
                    o.part(f"fr_{hg}", K.surround(ww, hg, "thin"), u, y + 0.85, 0, worn("#a39b8a"))
                    continue
                o.hole(u, y + 0.85, ww, hg, 0.28)
                v = rng.choice([0.0, 0.2, 0.45, 0.7, 1.0], p=[0.38, 0.24, 0.18, 0.1, 0.1])
                c = ink()
                o.part(f"wr_{hg}_{c}_{v}", K.window(ww, hg, f"grid:{v}:{c}"), u, y + 0.85, 0, frame)
                o.part("sill_u", K.sill(ww + 0.16), u, y + 0.85, 0.02, worn("#968e7e"))
                (rng.random() < 0.07) and o.hang("aircon", K.aircon, u + ww / 2 + 0.55, y + 1.5)
                o.part(f"fr_{hg}", K.surround(ww, hg, "thin"), u, y + 0.85, 0, worn("#a39b8a"))
        if bays:  # tall portico: the wall goes back, square pillars stay in front
            x0, x1 = us[bays[0]] - w / nb / 2, us[bays[-1]] + w / nb / 2
            o.holes.append((x0, x1, y0 - 1, fl + P, 0.01))
            d = 4.6
            r = Wall(S, ch, a + U[[0, 2]] * x0 - N[[0, 2]] * d, U, x1 - x0, N, trav, age, o.uvo, 5)
            m = (x1 - x0) / 5
            for k in range(5):
                r.hole((k + 0.5) * m, fl, 1.9, 3.4, 0.3)
                r.part("door_por", K.door(1.9, 3.4, "glass"), (k + 0.5) * m, fl, 0, "#5b4a34")
                r.hole((k + 0.5) * m, fl + 4.3, 1.9, P - 5.4, 0.3)
                r.part("glass_por", K.window(1.9, P - 5.4, "grid"), (k + 0.5) * m, fl + 4.3, 0, "#6f6a5c")
            r.skin(fl - 0.1, fl + P, "slab", trav)
            q = S.bag.quad
            q(ch, "slab", o.at(x0, fl + P, -d), U, N, x1 - x0, d, tint=(*trav, 0.3), dens=4)
            q(ch, "slab", o.at(x0, fl, 0), U, -N, x1 - x0, d, tint=(*trav, 0.7), dens=5)
            q(ch, "slab", o.at(x0, fl, 0), -N, UP, d, P, tint=(*trav, 0.4), dens=5)
            q(ch, "slab", o.at(x1, fl, -d), N, UP, d, P, tint=(*trav, 0.4), dens=5)
            for k in range(6):
                o.box(
                    np.clip(x0 + k * m, x0 + 0.45, x1 - 0.45),
                    fl + P / 2,
                    -0.45,
                    0.9,
                    P,
                    0.9,
                    "slab",
                    trav,
                    age=0.5,
                    bevel=0.01,
                    mask=(0.1, 0.3, 0.2, 0),
                    dens=6,
                    faces="fblr",
                )
            for k in range(4):
                o.box(
                    (x0 + x1) / 2,
                    fl - 0.02 - k * 0.15 - 0.07,
                    0.2 + k * 0.36,
                    x1 - x0 + 1 + k * 0.7,
                    0.15,
                    1.2 + k * 0.7,
                    "sill",
                    (0.76, 0.71, 0.62),
                    dens=6,
                    mask=(0, 0.3, 0, 0),
                )
        low = fl + H - 0.5 if skin != "slab" else T
        if (
            deep and kind != "back" and not bays
        ):  # what was added since: gutters come down where the roof wanted them, not where the architect did, and each office bought its own air conditioner
            for j in sorted(old.choice(np.arange(1, nb), min(nb - 1, 2 if w > 24 else 1), replace=False)):
                u = np.clip(j * w / nb + 0.37 * old.choice([-1, 1]), 0.5, w - 0.5)
                y = o.g0 + 4.4
                c = old.choice(["#7b6f5e", "#6a5d4c", "#8a8070"])
                o.part(
                    "pipe_iron", K.pipe(4.4), u, o.g0 + 0.05, 0.09, "#4a4640", probe=o.at(u, o.g0 + 2.4, 0.35)
                )  # cast iron as high as a car can hit it
                while y < T - 0.5:
                    l = min(3.0, T - 0.3 - y)
                    o.part(f"pipe_{l:.1f}", K.pipe(round(l, 1)), u, y, 0.09, c)
                    y += l
            for f_, k_ in {(int(old.integers(1, n)), int(old.integers(nb))) for _ in range(2 + int(w // 14))}:
                o.hang("aircon", K.aircon, us[k_] - ww / 2 - 0.55, fl + f_ * H + old.choice([1.1, 1.35, 2.2]))
        if kind != "back" and not bays:
            for f in range(1, n):
                o.band(
                    fl + f * H + 0.28,
                    [(0, 0), (0.05, 0.01), (0.05, 0.16), (0, 0.18)],
                    mat="slab",
                    col=(0.74, 0.71, 0.65),
                    mask=(0.35, 0, 0.2, 0),
                    dens=5,
                )
            pt = fl + 0.85 - (0.10 if deep else 0.045)
            ph = pt - fl + 0.10  # the plinth stops right under the sills: they rest on it, and the frames rest on them
            for k in range(nb + 1):
                u = np.clip(k * w / nb, 0.3, w - 0.3)
                o.rise("pilaster", u, pt, T, 0.275)
                o.trims.append((u - 0.28, u + 0.28, pt, T, "pilaster"))
                o.box(
                    u,
                    (pt + T) / 2 - 0.02,
                    0.04,
                    0.55,
                    T - pt - 0.04,
                    0.14,
                    "slab",
                    (0.79, 0.76, 0.695),
                    age=0.5,
                    bevel=0.008,
                    mask=(0.25, 0, 0.25, 0),
                    dens=5,
                    faces="flr",
                )
            for x0, x1 in ((0, w),) if not front else ((0, us[mid] - 1.3), (us[mid] + 1.3, w)):
                o.plinth(x0, x1, pt)
                x0, x1 = (
                    x0 - 0.11 * (x0 == 0 and S.plan.name == "minerva"),
                    x1 + 0.11 * (x1 == w and S.plan.name == "minerva"),
                )  # two plinths meet at the corner, or a finger of bright wall stands between them
                o.box(
                    (x0 + x1) / 2,
                    pt - ph / 2,
                    0.05,
                    x1 - x0,
                    ph,
                    0.12,
                    "slab",
                    (0.70, 0.672, 0.62) if S.plan.name != "minerva" else (0.36, 0.345, 0.315),
                    age=0.7,
                    mask=(0.1, 0.8, 0, 0),
                    dens=6,
                    faces="fulr" if front else "fu",
                )
            if S.plan.name == "sanlorenzo":
                written(S, o, fl, pt, w, us, mid if front else None)
        if skin != "slab":
            o.skin(y0, low, "slab", trav, cap=False)
        o.skin(low if skin != "slab" else y0, T, skin, tint, foot=skin == "slab", reveal="slab")
        o.band(T - 0.05, [(0, 0), (0.10, 0.01), (0.10, 0.32), (-0.2, 0.34)], mat="slab", col=trav, mask=(0.5, 0, 0.3, 0), dens=4)
        if skin != "slab":
            o.band(low - 0.05, [(0, 0), (0.05, 0.01), (0.05, 0.2), (0, 0.22)], mat="slab", col=trav, mask=(0.4, 0, 0, 0), dens=5, worn=True)
    top(S, ch, poly, T + 0.1, rng)
