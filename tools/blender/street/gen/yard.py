"""The yard of the house at the edge of the city: concrete somebody poured himself, in five goes, thirty years ago. And what a
family leaves on it. Everything is told in the metres of its front: `u` along the wall, `o` away from it."""

import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from .ground import earclip, polys, up_facing
from .mesh import LENT, UP, unit, v3
from . import parts as K

HOUSE, LIFT, LOW, THICK = (
    "home",
    0.003,
    -0.013,
    0.11,
)  # the concrete is as high as the plan says, because wheels and paws walk on the plan: it is the earth that has gone down
STEPS = (0.165, 0.34, 0.29)  # of `borgata.house`: how high, how deep the first, how deep the others
TERRA, ZINC, GREEN = (0.62, 0.36, 0.25), (0.55, 0.56, 0.55), (0.27, 0.36, 0.16)


class Yard:
    def __init__(s, S):
        b = next(b for b in S.plan.d["buildings"] if b["id"] == HOUSE)
        p = np.array(b["poly"], float)
        s.S = S
        s.A, d = p[0], p[1] - p[0]
        s.w = float(np.linalg.norm(d))
        s.U = d / s.w
        s.N = np.array([-s.U[1], s.U[0]])
        s.N = s.N if s.N @ (p[0] - p.mean(0)) > 0 else -s.N
        s.yaw = float(np.arctan2(*s.N))
        s.rng = np.random.default_rng(1994)
        s.stands = []
        s.name = "rich_" + S.chunk([s.A + s.U * s.w / 2 + s.N * 2])
        s.gate = None
        s.edge = s.nibble(s.outline())
        s.plot = Polygon([(-0.7, -0.2), (s.w + 0.7, -0.2), (s.w + 0.7, 9.4), (-0.7, 9.4)])
        w = Polygon(s.xz(np.array(s.plot.exterior.coords)[:-1])).difference(S.g.covered)
        s.area = max(polys(w), key=lambda q: q.area)

    def xz(s, L):
        L = np.asarray(L, float).reshape(-1, 2)
        return s.A + L[:, :1] * s.U + L[:, 1:] * s.N

    def local(s, W):
        W = np.asarray(W, float) - s.A
        return np.stack([W @ s.U, W @ s.N], 1)

    def ramp(s, L):
        """In front of the garage the concrete climbs to its threshold: a wheel has to get in."""
        if s.gate is None:
            return np.zeros(len(L))
        a, b, y = s.gate
        k = (
            np.clip(1 - (L[:, 1] - 0.05) / 0.62, 0, 1)
            * np.clip((L[:, 0] - a + 0.35) / 0.3, 0, 1)
            * np.clip((b + 0.35 - L[:, 0]) / 0.3, 0, 1)
        )
        W = s.xz(L)
        return k * np.maximum(0, y - 0.012 - LIFT - s.S.plan.y(W[:, 0], W[:, 1]))

    def y(s, L):
        L = np.asarray(L, float).reshape(-1, 2)
        W = s.xz(L)
        return s.S.plan.y(W[:, 0], W[:, 1]) + s.ramp(L)

    def outline(s):
        """Where the concrete ends: no board held it on that side, and what the wheels bit off is gone. It breaks in straight bits, a hand long, never in curves. Two strips go on towards the road."""
        r = s.rng
        walk = lambda a, b, f: (lambda x: [(u, f(u) + r.choice([-1, 1]) * r.uniform(0.0, 0.07)) for u in x])(
            np.sort(np.r_[a, b, r.uniform(a, b, int((b - a) / 0.17))])
        )
        top = lambda u: 3.9 + 0.22 * np.sin(u * 0.8 + 1) + (0.25 if 5.42 < u < 8.05 else 0) - (0.3 if u > 10.5 else 0)
        g = Polygon([(0.35, -0.1), *walk(0.35, 12.62, top), (12.62, -0.1)])
        for c, l in ((3.15, 7.3), (4.72, 6.6)):  # a strip for each wheel of a car, and they do not agree on where to stop
            o = np.sort(np.r_[3.2, l, r.uniform(3.2, l, 20)])
            g = g.union(
                Polygon(
                    [(c - 0.33 + r.uniform(-0.045, 0.045), q) for q in o]
                    + [(c + 0.33 + r.uniform(-0.045, 0.045), q + r.uniform(-0.05, 0.05)) for q in o][::-1]
                ).buffer(0)
            )
        for u, o, q in (
            (0.3, 3.9, 0.6),
            (6.4, 4.4, 0.42),
            (9.1, 4.2, 0.34),
            (12.75, 3.4, 0.7),
            (1.9, 4.2, 0.28),
            (12.72, 1.3, 0.2),
            (0.28, 1.7, 0.18),
            (11.1, 3.7, 0.2),
            (3.55, 5.6, 0.15),
            (4.36, 6.3, 0.16),
            (5.1, 5.0, 0.12),
        ):
            a = np.sort(r.uniform(0, 2 * np.pi, 7))
            g = g.difference(
                Polygon([(u + np.cos(t) * q * k, o + np.sin(t) * q * k) for t, k in zip(a, r.uniform(0.6, 1.25, 7))]).buffer(0)
            )
        return max(polys(g.buffer(0)), key=lambda q: q.area)

    def nibble(s, g):
        """Old concrete never ends in a line: every few centimetres a grain is missing, and here and there a bite as wide as a hand. Along the house it was poured against the wall."""
        r = np.random.default_rng(77)
        L = np.array(shapely.segmentize(g.exterior, 0.05).coords)[:-1]
        n = len(L)
        d = np.roll(L, -1, 0) - np.roll(L, 1, 0)
        d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
        m = np.stack([-d[:, 1], d[:, 0]], 1) * (1 if g.exterior.is_ccw else -1)
        into = np.abs(r.normal(0, 0.009, n)) + r.uniform(0, 0.006, n)
        for i in r.choice(n, n // 13, replace=False):
            w = int(r.integers(1, 3))
            k = np.arange(i - w, i + w + 1) % n
            into[k] += r.uniform(0.015, 0.045) * (1 - np.abs(np.arange(-w, w + 1)) / (w + 1)) * r.uniform(0.7, 1.2, 2 * w + 1)
        free = L[:, 1] > 0.25
        q = Polygon(np.where(free[:, None], L + m * into[:, None], L)).buffer(0)
        return max(polys(q), key=lambda q: q.area)

    # ---- the earth around it: bald where they walk and park, grass again under the fence ----
    def worn(s, q, base):
        def mask(L, W):
            o = np.zeros((len(W), 4))
            l = s.local(W)
            d = shapely.distance(s.edge, shapely.points(l))
            n = np.sin(W[:, 0] * 1.9 + 1.2 * np.sin(W[:, 1] * 1.3)) * np.sin(W[:, 1] * 1.7 + np.sin(W[:, 0] * 2.3))
            rut = np.exp(-(((l[:, 0] - 3.15) / 0.3) ** 2)) + np.exp(-(((l[:, 0] - 4.72) / 0.3) ** 2))
            o[:, 0] = np.clip(
                1.25 - d / 2.6 + 0.30 * n + 0.5 * rut - 1.2 * np.clip((0.6 - np.minimum(l[:, 0], s.w - l[:, 0])) / 1.2, 0, 1), 0, 1
            )
            return o

        def tint(L, W):
            t = base["tint"](L, W) if base else np.tile((0.95, 0.95, 0.92, 0.5), (len(W), 1))
            l = s.local(W)
            d = shapely.distance(s.edge, shapely.points(l))
            k = np.clip(1 - d / 0.5, 0, 1)[:, None]
            damp = np.exp(-(((l[:, 0] - 12.7) / 0.6) ** 2 + ((l[:, 1] - 1.2) / 1.6) ** 2))[:, None]
            t[:, :3] *= (1 - 0.16 * k) * (1 - 0.4 * damp) * np.array([1.0, 0.97, 0.92])
            return t

        return dict(mask=mask, tint=tint)

    TRENCH = 0.30

    def low(s, V):
        """How far the earth lies under what the plan says. Rain runs off the concrete and digs along it: there one sees how thick it is."""
        V = np.asarray(V, float).reshape(-1, 2)
        d = np.where(shapely.contains_xy(s.edge, V[:, 0], V[:, 1]), 0, shapely.distance(s.edge, shapely.points(V)))
        k = np.clip(1 - d / s.TRENCH, 0, 1)
        k = k * k * (3 - 2 * k)
        u, o = V[:, 0], V[:, 1]
        return (
            LOW
            + 0.004
            - k * (0.031 + 0.007 * np.sin(u * 3.1 + 1.4 * np.sin(o * 2.3)) * np.sin(o * 2.7 + np.sin(u * 1.9)))
            + 0.003
            * np.sin(u * 17 + 2 * np.sin(o * 13))
            * np.sin(o * 19 + 2 * np.sin(u * 11))
            * np.clip(d / 0.06, 0, 1)
            * np.clip((0.34 - d) / 0.1, 0, 1)
        )

    def bank(s, base):
        """The strip of earth that goes down to the foot of the concrete."""
        inner = s.edge.simplify(0.04)
        g = inner.buffer(s.TRENCH + 0.06, join_style=2).simplify(0.02).difference(inner.buffer(-0.18))
        local = Polygon(s.local(np.array(s.area.exterior.coords)[:-1]))
        g = g.intersection(local).intersection(sbox(-9, 0.02, 30, 30))
        V, F, n, cell = [], [], 0, 0.15
        x0, y0, x1, y1 = g.bounds
        for a in np.arange(x0, x1, cell):
            for b in np.arange(y0, y1, cell):
                for q in polys(g.intersection(sbox(a, b, a + cell, b + cell))):
                    v, f = earclip(q)
                    V.append(v)
                    F.append(f + n)
                    n += len(v)
        V, F = np.vstack(V), np.vstack(F)
        _, k, inv = np.unique(V.round(4), axis=0, return_index=True, return_inverse=True)
        V, F = V[k], inv.reshape(-1)[F]
        W = s.xz(V)
        h = lambda L: (lambda w: s.S.plan.y(w[:, 0], w[:, 1]) + s.low(L))(s.xz(L))
        e = 0.04
        dy = lambda d: (h(V + d) - h(V - d)) / (2 * e)
        N = UP - np.outer(dy(np.array([e, 0])), v3(s.U[0], 0, s.U[1])) - np.outer(dy(np.array([0, e])), v3(s.N[0], 0, s.N[1]))
        N /= np.linalg.norm(N, axis=1)[:, None]
        t = s.worn(s.area, base)
        c = t["tint"](V, W)
        c[:, :3] *= (1 - 0.30 * np.clip((LOW - s.low(V)) / 0.03, 0, 1))[:, None]
        m = t["mask"](V, W)
        m[:, 0] = np.maximum(m[:, 0], 0.9)
        s.S.bag.add(
            s.name,
            "land",
            np.stack([W[:, 0], h(V), W[:, 1]], 1),
            N,
            up_facing(W, F),
            W,
            c,
            m,
            V - (x0, y0),
            s.S.bag.atlas.chart(x1 - x0, y1 - y0, 8),
        )
        # a phone gets the same earth without the dip: fifty triangles and not three thousand
        for q in polys(
            inner.simplify(0.12)
            .buffer(s.TRENCH + 0.10, join_style=2)
            .difference(inner.simplify(0.12).buffer(-0.18))
            .intersection(local)
            .intersection(sbox(-9, 0.02, 30, 30))
        ):
            v, f = earclip(q)
            w = s.xz(v)
            s.S.bag.add(
                s.name.replace("rich_", "lite_"),
                "land",
                np.stack([w[:, 0], s.S.plan.y(w[:, 0], w[:, 1]) + LOW, w[:, 1]], 1),
                np.tile(UP, (len(v), 1)),
                up_facing(w, f),
                w,
                t["tint"](v, w),
                t["mask"](v, w),
                v - (x0, y0),
                s.S.bag.atlas.chart(x1 - x0, y1 - y0, 3),
            )

    def crumbs(s):
        """What has come off the edge and lies where it fell: bits of the same concrete, with corners, nearer to it the bigger they are."""
        r = np.random.default_rng(78)
        P, N, F, C, L = [], [], [], [], []
        for _ in range(210):
            at = r.uniform(0, s.rim.length)
            p = np.array(s.rim.interpolate(at).coords[0])
            q = np.array(s.rim.interpolate((at + 0.05) % s.rim.length).coords[0]) - p
            q /= max(np.linalg.norm(q), 1e-6)
            out = np.array([q[1], -q[0]]) if s.rim.is_ccw else np.array([-q[1], q[0]])
            far = r.exponential(0.09) + 0.012
            p = p + out * far
            if p[1] < 0.3 or s.edge.contains(Point(*p)):
                continue
            z = min(0.05, r.uniform(0.011, 0.022) + r.exponential(0.011) * np.exp(-far / 0.12))
            n = int(r.integers(4, 7))
            a = np.sort(r.uniform(0, 6.28, n))
            R = np.stack([np.cos(a), np.sin(a)], 1) * (z * r.uniform(0.7, 1.2, n))[:, None]
            t = np.array((0.56, 0.525, 0.47)) * r.uniform(0.75, 1.15) * (1, 0.985, 0.96)
            w = s.xz(p + R)
            wc = s.xz([p])[0]
            y = float(s.S.plan.y(wc[:1], wc[1:])[0]) + float(s.low([p])[0]) - 0.003
            b = len(P)
            top = z * r.uniform(0.45, 0.9)
            lean = r.normal(0, 0.25, 2)
            for i in range(n):
                for h in (0, top + float(R[i] @ lean)):
                    k = 0.86 if h else 1
                    x = wc + (w[i] - wc) * k
                    P.append(v3(x[0], y + h, x[1]))
                    N.append(unit(v3(w[i][0] - wc[0], 1.6 * z if h else 1.1 * z, w[i][1] - wc[1])))
                    C.append((*(t * (1 if h else 0.7)), 0.8))
                    L.append(p + 0.8)
            T = (
                [(b + 2 * i, b + 2 * i + 1, b + 2 * ((i + 1) % n) + 1) for i in range(n)]
                + [(b + 2 * i, b + 2 * ((i + 1) % n) + 1, b + 2 * ((i + 1) % n)) for i in range(n)]
                + [(b + 1, b + 2 * i + 1, b + 2 * i + 3) for i in range(1, n - 1)]
            )
            for f in T:
                X = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]) @ (N[f[0]] + N[f[1]] + N[f[2]])
                F.append(f if X > 0 else f[::-1])
        L = np.array(L)
        s.S.bag.add(
            s.name, "cement", np.array(P), np.array(N), F, L * 1.0 + np.array(P)[:, 1:2] * 3, np.array(C), (0, 0.3, 0, 0), L, s.chart + LENT
        )

    def earth(s):
        g = s.S.g
        hole = Polygon(s.xz(np.array(s.edge.simplify(0.04).buffer(s.TRENCH, join_style=2).simplify(0.05).exterior.coords)[:-1]))
        house = Polygon(next(b for b in s.S.plan.d["buildings"] if b["id"] == HOUSE)["poly"]).buffer(-0.3)
        base = g.worn(s.area) if g.worn else None
        for q in polys(s.area.buffer(0.03).difference(unary_union([hole, house]))):
            g.emit("land_yard", "land", q, lambda L: L, lambda L, W: W, q.bounds, dens=8, cell=1.3, lift=LOW, **s.worn(q, base))
        s.bank(base)

    # ---- the concrete ----
    def sheet(s, g, tint, up=0.0, chunk=None, mask=None, cell=0.17, own=False, mat="cement", tilt=(0, 0), turn=0.0):
        """A piece of it, cut in cells so that dirt can gather on it and it can follow the slope."""
        V, F, n = [], [], 0
        x0, y0, x1, y1 = g.bounds
        for a in np.arange(np.floor(x0 / cell) * cell, x1, cell):
            for b in np.arange(np.floor(y0 / cell) * cell, y1, cell):
                for q in polys(g.intersection(sbox(a, b, a + cell, b + cell))):
                    v, f = earclip(q)
                    V.append(v)
                    F.append(f + n)
                    n += len(v)
        if not V:
            return
        V, F = np.vstack(V), np.vstack(F)
        _, k, inv = np.unique(V.round(4), axis=0, return_index=True, return_inverse=True)
        V, F = V[k], inv.reshape(-1)[F]
        W = s.xz(V)
        c = V.mean(0)
        y = s.y(V) + LIFT + up + (V - c) @ np.asarray(tilt)
        e = 0.12
        dy = lambda d: (s.y(V + d) - s.y(V - d)) / (2 * e)
        N = (
            UP
            - np.outer(dy(np.array([e, 0])) + tilt[0], v3(s.U[0], 0, s.U[1]))
            - np.outer(dy(np.array([0, e])) + tilt[1], v3(s.N[0], 0, s.N[1]))
        )
        N /= np.linalg.norm(N, axis=1)[:, None]
        co, si = np.cos(turn), np.sin(turn)
        uv = np.stack([V[:, 0] * co - V[:, 1] * si, V[:, 0] * si + V[:, 1] * co], 1) + turn * 7
        if own:
            tint = s.years(V, np.asarray(tint, float))
        s.S.bag.add(
            chunk or s.name,
            mat,
            np.stack([W[:, 0], y, W[:, 1]], 1),
            N,
            up_facing(W, F),
            uv,
            tint,
            s.dirt(V) if mask is None else mask,
            V + 0.8,
            s.chart + (0 if own else LENT),
        )

    OIL = (
        (3.52, 2.30, 0.19, 0.14),
        (3.21, 2.62, 0.11, 0.15),
        (3.86, 2.02, 0.13, 0.09),
        (4.42, 1.52, 0.15, 0.11),
    )  # it drips from an engine that is never left in the same spot twice
    SPILT = (
        (2.0, 0.70, 0.60, 0.75, 0.42, (0.95, 1.0, 0.97)),
        (12.35, 0.8, 0.36, 0.95, 0.42, (0.90, 1.0, 0.88)),
        (7.5, 1.95, 0.8, 0.30, 0.20, (1, 0.97, 0.92)),
        (5.55, 0.55, 0.5, 0.45, 0.30, (0.95, 1, 0.93)),
        (10.4, 0.5, 1.0, 0.5, 0.22, (1, 0.98, 0.94)),
    )

    def years(s, V, tint):
        """What thirty years leave in the concrete, with no edge anywhere: oil where the scooter sleeps, water under the tap and the pipe, the way of the wheels, moss at the foot of the wall, earth that comes in from the sides."""
        u, o = V[:, 0], V[:, 1]
        wob = lambda a, b, k: np.sin(u * a + 1.7 * np.sin(o * b + k)) * np.sin(o * a * 0.9 + 1.3 * np.sin(u * b * 1.1 + k * 2))
        c = np.tile(tint[:3], (len(V), 1)) * (1 + 0.055 * wob(1.3, 0.9, 1) + 0.045 * wob(3.7, 2.1, 2) + 0.035 * wob(9, 6, 3))[:, None]
        for x, y, w, h, k, t in s.SPILT:
            d = np.hypot((u - x) / w, (o - y) / h) + 0.16 * wob(7, 5, x) + 0.09 * wob(17, 11, y)
            q = np.clip(1.15 - d, 0, 1)
            q = (q * q * (3 - 2 * q))[:, None] * k
            c *= 1 - q * (1 - 0.35 * np.array(t))
        for x in (3.15, 4.72):
            c *= (
                1
                - (0.15 * np.exp(-(((u - x - 0.05 * np.sin(o)) / 0.13) ** 2)) * np.clip(o / 1.2, 0, 1) * (0.75 + 0.25 * wob(2, 1.5, 4)))[
                    :, None
                ]
            )
        near = np.clip(1 - shapely.distance(s.rim, shapely.points(V)) / (0.13 + 0.10 * wob(4, 2.6, 5)), 0, 1) * (o > 0.3)
        k = (near * np.clip(0.52 + 0.25 * wob(8, 5, 6) + 0.30 * wob(31, 27, 3), 0, 0.95))[:, None]
        c = c * (1 - k) + np.array((0.40, 0.355, 0.29)) * k
        foot = np.clip(1 - o / (0.16 + 0.09 * wob(3, 2, 7)), 0, 1)[:, None] * 0.5
        c = c * (1 - foot) + np.array((0.30, 0.33, 0.24)) * foot
        return np.concatenate([np.clip(c, 0.03, 0.9), np.full((len(V), 1), 0.75)], 1)

    def dirt(s, V):
        """Rain washes the middle: earth stays along the edges and at the foot of the wall."""
        d = shapely.distance(s.rim, shapely.points(V))
        o = np.zeros((len(V), 4))
        o[:, 1] = np.clip(0.95 - d / 0.55, 0, 0.95) + np.clip(0.5 - V[:, 1] / 0.6, 0, 0.5)
        return o

    def skirt(s, g, tint, up, tilt=(0, 0), deep=THICK):
        """The side of a slab, as thick as it was poured. It leans up more than it does: four centimetres above the earth it gets the light of the earth, not that of the sky alone."""
        for hole, ring in enumerate([g.exterior, *g.interiors]):
            L = np.array(ring.coords)
            L = L if ring.is_ccw else L[::-1]
            L = L[::-1] if hole else L
            c = np.array(g.centroid.coords[0])
            W = s.xz(L)
            y = s.y(L) + LIFT + up + (L - c) @ np.asarray(tilt)
            P, N, F, uv, C, M, T = [], [], [], [], [], [], []
            k = 0.92 + 0.16 * np.sin(L[:, 0] * 23 + 2 * np.sin(L[:, 1] * 17)) * np.sin(L[:, 1] * 19)
            run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
            for i in range(len(L) - 1):
                d = L[i + 1] - L[i]
                l = np.linalg.norm(d)
                if l < 1e-5:
                    continue
                out = np.array([d[1], -d[0]]) / l
                n = out[0] * s.U + out[1] * s.N
                b = len(P)
                for j, h in ((i, 0), (i + 1, 0), (i + 1, -deep), (i, -deep)):
                    P.append(v3(W[j][0], y[j] + h, W[j][1]))
                    N.append(unit(v3(n[0], 1.5, n[1])))
                    uv.append((run[j], h))
                    C.append(L[j] + 0.8)
                    M.append((0, 0.2 if h == 0 else 0.8, 0, 0))
                    T.append((*(np.asarray(tint[:3]) * ((0.70, 0.675, 0.635) if h == 0 else (0.20, 0.165, 0.125)) * k[j]), tint[3]))
                q = np.cross(P[b + 1] - P[b], P[b + 2] - P[b]) @ N[b] > 0
                F += [(b, b + 1, b + 2), (b, b + 2, b + 3)] if q else [(b, b + 2, b + 1), (b, b + 3, b + 2)]
            s.S.bag.add(s.name, "cement", P, N, F, uv, np.array(T), M, C, s.chart + LENT)

    def crack(s, p, a, l, wild=0.32):
        r = s.rng
        P = [np.array(p, float)]
        while l > 0:
            q = r.uniform(0.05, 0.16)
            a += r.normal(0, wild)
            P.append(P[-1] + q * np.array([np.cos(a), np.sin(a)]))
            l -= q
            a += (0 - 0) * 0.1
        return P

    def split(s, P, w0, w1=0.0008):
        """A crack is a wedge, not a stripe: open where it starts and closed where it ends."""
        n = len(P)
        w = np.linspace(w0, w1, n) * s.rng.uniform(0.6, 1.4, n)
        d = np.gradient(np.array(P), axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        m = np.stack([-d[:, 1], d[:, 0]], 1)
        return Polygon([*(np.array(P) + m * w[:, None]), *(np.array(P) - m * w[:, None])[::-1]]).buffer(0)

    def pour(s):
        r = s.rng
        s.chart = s.S.bag.atlas.chart(s.w + 1.6, 9.0, 10)
        s.rim = s.edge.exterior
        tone = np.array((0.60, 0.575, 0.53))
        cuts = []
        s.seams = []
        for u in (2.36, 5.42, 8.05, 10.5):
            x = [(u + r.normal(0, 0.006), o) for o in np.linspace(-0.2, 4.7, 9)]
            cuts.append(LineString(x).buffer(r.uniform(0.006, 0.010), cap_style=2))
            s.seams += x[1:]
        for a, b, o in ((0.2, 2.36, 2.1), (5.42, 8.05, 2.3), (8.05, 12.7, 2.06), (2.36, 5.42, 3.15)):
            x = [(u, o + r.normal(0, 0.006)) for u in np.linspace(a - 0.02, b + 0.02, 6)]
            cuts.append(LineString(x).buffer(r.uniform(0.005, 0.008), cap_style=2))
            s.seams += x
        # it breaks where it is weak: from the corners of the steps, from the drain, across the way of the wheels
        for p, a, l, w in (
            ((6.45, 1.9), 2.3, 2.6, 0.006),
            ((8.7, 1.9), 0.9, 2.4, 0.005),
            ((2.3, 0.9), 0.35, 3.1, 0.007),
            ((4.0, 1.5), 1.7, 2.9, 0.005),
            ((9.6, 3.0), 0.3, 2.6, 0.006),
            ((11.4, 0.1), 1.9, 2.3, 0.004),
            ((1.1, 0.2), 1.2, 2.2, 0.005),
            ((3.15, 5.2), 0.4, 0.9, 0.008),
            ((4.4, 5.9), -0.3, 0.8, 0.007),
            ((6.0, 3.9), -1.1, 1.8, 0.006),
        ):
            P = s.crack(p, a, l)
            cuts.append(s.split(P, w))
            s.seams += [tuple(q) for q in P[: len(P) // 2]]
            for _ in range(2):
                k = int(r.integers(2, len(P) - 2))
                cuts.append(s.split(s.crack(P[k], a + r.choice([-1, 1]) * r.uniform(0.7, 1.3), r.uniform(0.3, 0.9)), w * 0.6))
        steps = sbox(6.95, -0.2, 8.15, 1.6)
        pieces = [p for p in polys(s.edge.difference(unary_union(cuts))) if p.area > 0.0015]
        for p in pieces:
            c = p.centroid
            new = 5.42 < c.x < 8.05 and c.y < 2.3
            t = tone * r.normal(1, 0.035) * (1.10 if new else 1) * np.array([1, 1, 1 + r.normal(0, 0.012)])
            up = float(r.normal(0, 0.0008)) - (0.004 if p.area < 0.3 else 0)
            tilt = r.normal(0, 0.0007 if p.area > 0.5 else 0.010, 2)
            s.sheet(p, (*np.clip(t, 0, 1), 0.75), up, own=True, tilt=tilt, turn=float(r.uniform(0, 0.2)) if p.area > 2 else 0)
            s.skirt(p.simplify(0.002), (*t, 0.9), up, tilt)
        low = s.edge.buffer(-0.02)
        climb = sbox(s.gate[0] - 0.5, -0.2, s.gate[1] + 0.5, 0.9)
        for q, cell in ((low.difference(climb), 1.0), (low.intersection(climb), 0.17)):
            s.sheet(
                q, (0.30, 0.26, 0.205, 0.8), -0.019, mask=(0, 0.3, 0, 0), cell=cell
            )  # what has collected at the bottom of every crack: cut as small as the concrete where this climbs, or it comes out of it
        plain = s.edge.simplify(0.12)
        s.sheet(max(polys(plain), key=lambda q: q.area), (*tone, 0.75), 0, chunk=s.name.replace("rich_", "lite_"), cell=2.0)
        s.stains()
        s.crumbs()

    def stains(s):
        """Oil: four patches that the concrete drank years ago, wider than they were and paler, the drops around them, the last ones still wet. And the square mended last summer."""
        r = s.rng
        blob = lambda x, y, w, h, n, k: Polygon(
            [(x + np.cos(t) * w * q, y + np.sin(t) * h * q) for t, q in zip(np.linspace(0, 6.28, n + 1)[:-1], k)]
        )
        for x, y, w, h in s.OIL:  # three rings, one inside the other: pale where it spread, dark where it fell
            n = 22
            k = np.clip(
                1
                + 0.30 * np.sin(np.arange(n) * 6.28 / n * 2 + r.uniform(0, 6)) * r.uniform(0.4, 1)
                + 0.20 * np.sin(np.arange(n) * 6.28 / n * 5 + r.uniform(0, 6))
                + r.normal(0, 0.06, n),
                0.45,
                1.6,
            )
            for q, z in enumerate((2.3, 1.95, 1.6, 1.25, 0.9, 0.55)):
                c = np.array((0.585, 0.535, 0.465)) * (1 - 0.050 * q)
                s.sheet(blob(x, y, w * z, h * z, n, k ** (1 - 0.1 * q)), (*c, 0.6), 0.0010 + 0.0006 * q, mask=(0, 0, 0, 0))
            for _ in range(9):
                a, d = r.uniform(0, 6.28), r.uniform(1.4, 2.8)
                q = r.uniform(0.006, 0.020)
                s.sheet(
                    blob(x + np.cos(a) * d * w, y + np.sin(a) * d * h, q, q * r.uniform(0.8, 1.2), 7, r.uniform(0.8, 1.15, 7)),
                    (0.44, 0.405, 0.355, 0.6),
                    0.005,
                    mask=(0, 0, 0, 0),
                )
        for _ in range(7):
            c, q = np.array((3.45, 2.38)) + r.normal(0, (0.30, 0.22)), r.uniform(0.007, 0.020)
            s.sheet(
                Polygon(
                    [
                        (c[0] + np.cos(t) * q * k, c[1] + np.sin(t) * q * k)
                        for t, k in zip(np.linspace(0, 6.28, 9)[:-1], r.uniform(0.8, 1.15, 8))
                    ]
                ),
                (0.30, 0.275, 0.24, 0.5),
                0.006,
                mask=(0, 0, 0, 0),
            )
        q = sbox(8.75, 2.45, 9.75, 3.2)
        g = Polygon([(x + r.normal(0, 0.010), y + r.normal(0, 0.010)) for x, y in np.array(q.exterior.segmentize(0.11).coords)[:-1]])
        s.sheet(g, (0.635, 0.615, 0.575, 0.4), 0.0055, mask=(0, 0.1, 0, 0), cell=0.5)
        s.skirt(g, (0.46, 0.44, 0.40, 0.6), 0.0055, deep=0.006)

    # ---- what stands on it ----
    def step(s, k, side):
        """The end of a tread: 0 is the threshold."""
        h, a, b = STEPS
        d = s.door
        o = a / 2 + 0.02 if k == 0 else a + (k - 0.5) * b
        return d[0] + side * ((d[1] + 0.3 + k * 0.04) / 2 - 0.15), o, d[2] - k * h - 0.01

    def put(s, name, build, u, o, y=None, yaw=0.0, k=1.0, room=0.0):
        c = np.array([[u, o]])
        w = s.xz(c)[0]
        h = float(s.y(c)[0]) + LIFT if y is None else y
        s.S.parts.place("yard_" + name, build, v3(w[0], h, w[1]), s.yaw + yaw, k, "#ffffff", float(s.rng.random()))
        s.stands.append((name, u, o, h, y is not None, room))

    def furnish(s, side, door, window):
        """door, window: (middle, width, foot)."""
        s.door = door
        r = s.rng
        g = lambda u, o=0.2: float(s.y([[u, o]])[0])
        for k, sd, kind, z in (
            (0, 1, "geranium", 0.92),
            (1, 1, "basil", 0.95),
            (2, 1, "tin", 0.95),
            (3, 1, "geranium", 1.0),
            (5, 1, "trail", 1.05),
            (1, -1, "succulent", 0.9),
            (3, -1, "basil", 1.0),
            (4, -1, "geranium", 1.08),
        ):
            u, o, y = s.step(k, sd)
            s.put(kind + str(k % 2), PLANTS[kind](k % 2), u, o, y, r.uniform(0, 6), z)
        s.put("tub0", big(0), 5.62, 0.34, room=0.24)
        s.put("tub1", big(1), 2.28, 0.32, room=0.24)
        s.S.parts.place("poor_tub1", big(2), s.S.parts.items["yard_tub1"][-1][0], s.yaw, 1.0, "#ffffff", 0.5)
        s.put("geranium0", geranium(0), 5.98, 0.24, None, 1.0, 1.1, 0.15)
        s.put("tin1", tin(1), 8.62, 0.22, None, 2.0, 1.1, 0.14)
        s.put("succulent1", succulent(1), 8.93, 0.20, None, 0.5, 1.0, 0.12)
        s.put("trail1", trail(1), 12.1, 0.24, None, 0.5, 1.2, 0.15)
        s.put("planter", planter, window[0], 0.07, window[2] + 0.045)
        s.put("wash", wash, window[0] - 0.05, 0, window[2] - 0.14)
        s.put("wood", logs, 0.95, 0.24, room=0.0)
        s.put("tap", tap, 1.86, 0, g(1.86) + 0.72)
        s.put("hose", hose, 1.72, 0.42, room=0.3)
        s.put("gas", gas, 6.42, 0, g(6.42) + 0.45)
        s.put("beads", beads, door[0], -0.045, door[2])
        s.put("bell", bell, door[0] - 0.78, 0, door[2] + 1.28)
        s.put("mat", mat, door[0], STEPS[1] - 0.15, door[2] - 0.010)
        s.put("broom", broom, 8.32, 0.20, room=0.05)
        s.put("can", can, 5.52, 0.85, None, 0.8, 1, 0.16)
        s.put("bowl", bowl, 8.55, 1.35, None, 0, 1, 0.1)
        s.put("ball", ball, 11.7, 1.15, room=0.12)
        for _ in range(34):  # small stones: along the edge, in the joints, against the wall. Never in the middle, where somebody sweeps
            p = (
                np.array(s.rim.interpolate(r.uniform(0, s.rim.length)).coords[0]) + r.normal(0, 0.16, 2)
                if r.random() < 0.72
                else np.array(s.seams[int(r.integers(len(s.seams)))]) + r.normal(0, 0.05, 2)
            )
            if p[1] > 0.1:
                v = int(r.integers(3))
                c = p[None]
                w = s.xz(c)[0]
                s.S.parts.place(
                    f"yard_pebbles{v}",
                    pebbles(v),
                    v3(w[0], float(s.y(c)[0]) + (LIFT if s.edge.contains(Point(*p)) else float(s.low(c)[0])), w[1]),
                    r.uniform(0, 6),
                    r.uniform(0.7, 1.25),
                    "#ffffff",
                    r.random(),
                )
        for p in [s.seams[i] for i in r.permutation(len(s.seams))[:44]] + [
            np.array(s.rim.interpolate(t).coords[0]) for t in r.uniform(0, s.rim.length, 34)
        ]:  # only where there is a crack to come out of
            if p[1] > 0.25 and not sbox(2.5, -0.1, 5.3, 5).contains(Point(*p)) and not sbox(6.8, 0, 8.3, 2.1).contains(Point(*p)):
                w = s.xz([p])[0]
                v = int(r.integers(4))
                s.S.parts.place(
                    f"yard_grass{v}",
                    grass(v),
                    v3(w[0], float(s.y([p])[0]) - 0.016, w[1]),
                    r.uniform(0, 6),
                    r.uniform(0.45, 0.95),
                    "#ffffff",
                    r.random(),
                )
        w = s.xz([[9.75, 5.0]])[0]
        s.S.lay(1, *w, s.yaw + 0.06, 0.62, 0.62, LOW + 0.006)

    def check(s):
        """Nothing floats, nothing stands inside something else, nobody has to climb over a pot to get home, and the way of the wheels is free."""
        bad = []
        tops = [s.door[2] - k * STEPS[0] - 0.01 for k in range(7)] + [s.door[2] - 0.010]
        for n, u, o, y, given, room in s.stands:
            if given and o > 0.1 and min(abs(y - t) for t in tops) > 0.004:
                bad.append(f"yard: {n} at {u:.2f}, {o:.2f} is on no step")
            if not given and not s.edge.buffer(-0.02).contains(Point(u, o)):
                bad.append(f"yard: {n} at {u:.2f}, {o:.2f} stands off the concrete")
            if o > 0.3 and not given and s.gate and s.gate[0] + 0.2 < u < s.gate[1] - 0.2:
                bad.append(f"yard: {n} is in the way of the garage")
        for i, a in enumerate(s.stands):
            for b in s.stands[i + 1 :]:
                if a[5] and b[5] and np.hypot(a[1] - b[1], a[2] - b[2]) < a[5] + b[5] - 0.06:
                    bad.append(f"yard: {a[0]} and {b[0]} stand in each other")
        if bad:
            raise SystemExit("\n".join(bad))
        print(f"yard: {len(s.stands)} things on {s.edge.area:.0f} m² of concrete, 0 faults")


# ---- each thing, built once. Leaves have an outline of their own here: they are looked at from a metre away ----
def leaf(P, N, F, T, c, n, along, w, l, tint, k=6, cup=0.18):
    n = unit(n)
    a = unit(np.asarray(along) - n * (n @ np.asarray(along)))
    b = np.cross(n, a)
    i = len(P)
    P.append(c + a * l * 0.45 - n * cup * w)
    N.append(n)
    T.append((*np.asarray(tint) * 0.82, 0.5))
    for t in np.linspace(0, 2 * np.pi, k + 1)[:-1]:
        x, y = np.cos(t), np.sin(t)
        P.append(c + a * l * (0.5 - 0.5 * x) + b * w * 0.5 * y * (1 - 0.25 * -x))
        N.append(unit(n + b * y * 0.5 - a * x * 0.3))
        T.append((*tint, 0.5))
    F += [(i, i + 1 + j, i + 1 + (j + 1) % k) for j in range(k)]


def grown(p, seed, n, r, h, foot, w, l, green, wild=0.35, k=6, flower=None, spread=1.0):
    """A plant in a pot: stems from the middle, a leaf at every turn, the heads above them."""
    rng = np.random.default_rng(seed)
    P, N, F, T = [], [], [], []
    for i in range(n):
        a, q = i * 2.399963 + seed, np.sqrt((i + 0.5) / n)
        up = h * (1 - 0.62 * q * q) * rng.uniform(0.75, 1.15)
        d = v3(np.cos(a), 0, np.sin(a))
        c = d * r * q * spread * rng.uniform(0.8, 1.1) + UP * (foot + up)
        nn = unit(d * q * 1.1 + UP * 0.8 + rng.normal(0, wild, 3))
        g = (
            np.array(green)
            * rng.uniform(0.7, 1.35)
            * (0.55 + 0.45 * up / h)
            * np.array([1 + rng.uniform(-0.08, 0.22), 1, 1 - rng.uniform(0, 0.2)])
        )
        s = rng.uniform(0.7, 1.2)
        leaf(P, N, F, T, c - d * l * s * 0.4, nn, d + UP * 0.1, w * s, l * s, np.clip(g, 0.03, 0.8), k)
    P = np.array(P)
    t = np.cross(P[[f[1] for f in F]] - P[[f[0] for f in F]], P[[f[2] for f in F]] - P[[f[0] for f in F]])
    F = [f if x @ N[f[0]] > 0 else f[::-1] for f, x in zip(F, t)]
    back = [tuple(q + len(P) for q in f[::-1]) for f in F]
    p.b.add(
        p.n,
        "prop",
        np.vstack([P, P]),
        np.vstack([N, -np.array(N)]),
        F + back,
        (0, 0),
        np.vstack([T, np.array(T) * (0.8, 0.8, 0.7, 1)]),
        (0.75, 0, 0, 0.1),
    )
    for i in range(0, n, 4):
        a, q = i * 2.399963 + seed, np.sqrt((i + 0.5) / n)
        d = v3(np.cos(a), 0, np.sin(a))
        p.tube(
            [UP * foot + d * r * 0.15, d * r * q * 0.8 * spread + UP * (foot + h * (1 - 0.62 * q * q) * 0.85)],
            0.003,
            3,
            tint=(0.30, 0.33, 0.17),
            own=0,
            rough=0.9,
            grime=0.2,
        )
    for i in range(flower[1] if flower else 0):
        a = rng.uniform(0, 6.28)
        c = v3(np.cos(a), 0, np.sin(a)) * r * rng.uniform(0.1, 0.8) + UP * (foot + h * rng.uniform(1.0, 1.35))
        p.tube([c - UP * h * 0.5 - c * v3(0.4, 0, 0.4), c], 0.0025, 3, tint=(0.36, 0.42, 0.2), own=0, rough=0.9)
        for _ in range(9):
            d = unit(rng.normal(size=3) + UP * 0.4)
            u = unit(np.cross(d, v3(0.3, 0.1, 1)))
            t = np.array(flower[0]) * rng.uniform(0.75, 1.15)
            q = c + d * 0.020
            p.b.add(
                p.n,
                "prop",
                [q + u * 0.014, q + np.cross(d, u) * 0.014, q - u * 0.014, q - np.cross(d, u) * 0.014],
                d,
                [(0, 1, 2), (0, 2, 3)],
                (0, 0),
                (*np.clip(t, 0, 0.85), 0.5),
                (0.8, 0, 0, 0),
            )


def shoots(p, seed, n, m, r, h, foot, w, l, green, open_, k):
    """A bush in a big pot: many stems from the foot, leaves all the way along each of them, smaller and paler at the tips."""
    rng = np.random.default_rng(seed)
    P, N, F, T = [], [], [], []
    for i in range(n):
        a, q = i * 2.399963, np.sqrt((i + 0.5) / n)
        d = v3(np.cos(a), 0, np.sin(a))
        H = h * (1 - 0.45 * q * q) * rng.uniform(0.78, 1.12)
        b0, b1, b2 = (
            UP * foot + d * r * q * 0.45,
            UP * (foot + H * 0.5) + d * r * q * 1.15,
            UP * (foot + H) + d * r * q * 1.25 + v3(*rng.normal(0, 0.035, 3)),
        )
        at = lambda t: b0 * (1 - t) ** 2 + b1 * 2 * t * (1 - t) + b2 * t * t
        p.tube([at(t) for t in (0, 0.35, 0.7, 1)], 0.0032, 3, tint=(0.30, 0.26, 0.18), own=0, rough=0.95, grime=0.3)
        for j in range(m):
            t = 0.14 + 0.86 * (j + rng.random()) / m
            e = j * 2.4 + rng.normal(0, 0.4)
            o = v3(np.cos(e), 0, np.sin(e))
            z = rng.uniform(0.75, 1.2) * (1.1 - 0.5 * t**4)
            g = np.array(green) * rng.uniform(0.75, 1.25) * (0.5 + 0.5 * t) * np.array([1 + 0.25 * t**3, 1 + 0.1 * t**3, 1])
            leaf(
                P,
                N,
                F,
                T,
                at(t),
                unit(o * open_ * 2 + UP * 0.7 + rng.normal(0, 0.25, 3)),
                o + UP * rng.uniform(0.2, 0.9),
                w * z,
                l * z,
                np.clip(g, 0.03, 0.8),
                k,
            )
    P = np.array(P)
    t = np.cross(P[[f[1] for f in F]] - P[[f[0] for f in F]], P[[f[2] for f in F]] - P[[f[0] for f in F]])
    F = [f if x @ N[f[0]] > 0 else f[::-1] for f, x in zip(F, t)]
    back = [tuple(q + len(P) for q in f[::-1]) for f in F]
    p.b.add(
        p.n,
        "prop",
        np.vstack([P, P]),
        np.vstack([N, -np.array(N)]),
        F + back,
        (0, 0),
        np.vstack([T, np.array(T) * (0.8, 0.8, 0.7, 1)]),
        (0.7, 0, 0, 0.1),
    )


SOIL = dict(tint=(0.16, 0.125, 0.095), own=0, rough=1, grime=0.2)


def clay(p, r=0.105, h=0.19, tint=TERRA, c=(0, 0, 0), n=14):
    p.lathe(
        [
            (0, 0),
            (r * 0.72, 0),
            (r * 0.74, 0.006),
            (r * 0.95, h * 0.78),
            (r * 1.10, h * 0.79),
            (r * 1.13, h * 0.98),
            (r * 1.08, h),
            (r * 0.98, h * 0.99),
            (r * 0.96, h * 0.9),
        ],
        n,
        c=c,
        tint=tint,
        own=0,
        rough=0.92,
        grime=0.75,
    )
    p.lathe([(r * 0.97, h * 0.9), (0, h * 0.92)], n, c=c, **SOIL)


def geranium(v):
    def b(p):
        clay(p, 0.10, 0.175, np.array(TERRA) * (1, 0.93)[v])
        grown(
            p,
            11 + v,
            44,
            0.155,
            0.19,
            0.16,
            0.058,
            0.055,
            (0.25, 0.36, 0.13),
            flower=((0.74, 0.07, 0.08) if v == 0 else (0.82, 0.38, 0.45), 5 + v * 2),
            k=7,
        )

    return b


def basil(v):
    def b(p):
        clay(p, 0.088, 0.15, np.array(TERRA) * (1.05, 0.86)[v])
        grown(p, 31 + v, 84, 0.115, 0.17, 0.13, 0.030, 0.044, (0.26, 0.42, 0.12), wild=0.5)

    return b


def succulent(v):
    def b(p):
        clay(p, 0.095, 0.12, (0.52, 0.47, 0.40) if v else TERRA)
        [grown(p, 51 + v + q, 26, 0.05, 0.045, 0.11, 0.022, 0.046, (0.36, 0.45, 0.33), wild=0.12, k=4, spread=1) for q in range(1)]
        grown(p, 58 + v, 34, 0.10, 0.10, 0.10, 0.018, 0.05, (0.33, 0.42, 0.30), wild=0.3, k=4)

    return b


def tin(v):
    """What the tomatoes came in: five kilos, a few holes in the bottom."""

    def b(p):
        c = ((0.56, 0.50, 0.33), (0.42, 0.50, 0.52))[v]
        p.lathe(
            [
                (0, 0),
                (0.077, 0),
                (0.080, 0.004),
                (0.078, 0.012),
                (0.078, 0.055),
                (0.0765, 0.062),
                (0.078, 0.070),
                (0.078, 0.125),
                (0.0765, 0.132),
                (0.078, 0.14),
                (0.078, 0.20),
                (0.081, 0.206),
                (0.079, 0.21),
                (0.075, 0.205),
                (0.074, 0.19),
            ],
            16,
            tint=c,
            own=0,
            rough=0.42,
            metal=0.55,
            grime=0.95,
        )
        p.lathe([(0.075, 0.19), (0, 0.195)], 12, **SOIL)
        grown(p, 71 + v, 60, 0.12, 0.22, 0.18, 0.026, 0.058, (0.27, 0.38, 0.17), wild=0.45, k=5)

    return b


def trail(v):
    """A plant that has long left its pot and goes down looking for another."""

    def b(p):
        clay(p, 0.11, 0.17, np.array(TERRA) * 0.95)
        grown(p, 91 + v, 40, 0.13, 0.09, 0.16, 0.036, 0.046, (0.30, 0.42, 0.16))
        rng = np.random.default_rng(95 + v)
        P, N, F, T = [], [], [], []
        for a in rng.uniform(0, 6.28, 9):
            d = v3(np.cos(a), 0, np.sin(a))
            l = rng.uniform(0.10, 0.17)
            path = [d * 0.09 + UP * 0.18, d * 0.135 + UP * 0.175, d * 0.155 + UP * (0.17 - l * 0.5), d * 0.16 + UP * (0.17 - l)]
            p.tube(path, 0.0025, 3, tint=(0.33, 0.36, 0.2), own=0, rough=0.9)
            for t in np.linspace(0.2, 1, 7):
                q = np.array(path)[1] * (1 - t) + np.array(path)[3] * t
                leaf(
                    P,
                    N,
                    F,
                    T,
                    q,
                    d + rng.normal(0, 0.3, 3) + UP * 0.3,
                    -UP + np.cross(d, UP) * rng.choice([-1, 1]) * 0.9,
                    0.030,
                    0.038,
                    np.array((0.30, 0.42, 0.16)) * rng.uniform(0.75, 1.3),
                    5,
                )
        P = np.array(P)
        F = [f if np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]) @ N[f[0]] > 0 else f[::-1] for f in F]
        p.b.add(p.n, "prop", P, N, F, (0, 0), T, (0.75, 0, 0, 0.1))

    return b


PLANTS = {"geranium": geranium, "basil": basil, "succulent": succulent, "tin": tin, "trail": trail}


def big(v):
    def b(p):
        clay(p, 0.20, 0.36, np.array(TERRA) * (0.92, 1.02, 1.02)[v], n=20 if v < 2 else 12)
        clay_ = (0.36, 0.45, 0.33)
        if v == 2:
            shoots(
                p, 111, 30, 22, 0.21, 0.48, 0.34, 0.030, 0.062, clay_, 0.62, 3
            )  # the same bush for a phone: a third of the needles, twice as wide
        elif v:
            shoots(
                p, 111, 42, 52, 0.21, 0.48, 0.34, 0.015, 0.052, clay_, 0.62, 4
            )  # rosemary: needles so thick that the wood under them is hardly seen, or it is a bunch of sticks
        else:
            shoots(p, 112, 20, 17, 0.24, 0.74, 0.34, 0.040, 0.078, (0.21, 0.33, 0.13), 0.30, 6)

    return b


def planter(p):
    p.box((0, 0.075, 0.02), (0.78, 0.15, 0.17), tint=(0.60, 0.36, 0.27, 0.5), own=0, rough=0.85, bevel=0.012, grime=0.6, faces="udlrf")
    p.box((0, 0.146, 0.02), (0.75, 0.012, 0.14), **SOIL, faces="u")
    for i, x in enumerate((-0.27, -0.09, 0.10, 0.28)):
        q = Sub(p, v3(x, 0, 0.03))
        grown(
            q,
            130 + i,
            30,
            0.13,
            0.18,
            0.13,
            0.055,
            0.052,
            (0.25, 0.36, 0.13),
            flower=((0.74, 0.07, 0.08) if i % 3 else (0.80, 0.30, 0.40), 4),
            k=6,
        )


class Sub:
    """The same hands, a little to one side."""

    def __init__(s, p, d):
        s.p, s.d, s.n, s.b = p, d, p.n, s

    def add(s, n, m, P, *a):
        s.p.b.add(n, m, np.asarray(P, float).reshape(-1, 3) + s.d, *a)

    def tube(s, path, *a, **k):
        s.p.tube(np.asarray(path, float) + s.d, *a, **k)


def cloth(p, shape, x, z, tint, seed):
    K.hung(p, shape, x, 0, z, tint, seed, 3 if shape[0][2] - shape[0][1] > 0.4 else 2)


def wash(p):
    """Two irons under the window and a line: what a family of four wears on a weekday."""
    for x in (-1.12, 1.12):
        p.tube([(x, 0, 0), (x, 0, 0.46)], 0.009, 5, tint=(0.36, 0.34, 0.31), own=0, rough=0.6, metal=0.5, grime=0.9)
        p.tube([(x, -0.22, 0.005), (x, -0.02, 0.30)], 0.006, 4, tint=(0.36, 0.34, 0.31), own=0, rough=0.6, metal=0.5, grime=0.9)
    for z in (0.24, 0.42):
        p.tube([(x, -0.018 * (1 - (x / 1.12) ** 2), z) for x in np.linspace(-1.12, 1.12, 7)], 0.0045, 3, tint=(0.70, 0.68, 0.63), own=0)
    shirt, leg = K.shirt, K.leg
    cloth(p, [(0, -0.24, 0.24), (0.2, -0.24, 0.24), (0.45, -0.24, 0.24), (0.70, -0.235, 0.24)], -0.80, 0.42, (0.80, 0.78, 0.73), 1)
    cloth(p, shirt(1), -0.24, 0.42, (0.36, 0.45, 0.55), 2)
    cloth(p, leg(-0.17, 0.0), 0.30, 0.42, (0.24, 0.27, 0.34), 3)
    cloth(p, leg(-0.005, 0.17), 0.30, 0.425, (0.24, 0.27, 0.34), 4)
    cloth(p, shirt(0.72), 0.74, 0.42, (0.74, 0.55, 0.34), 5)
    cloth(p, [(0, -0.16, 0.16), (0.2, -0.16, 0.16), (0.42, -0.155, 0.16)], -0.62, 0.24, (0.62, 0.30, 0.26), 6)
    cloth(p, shirt(0.95), 0.06, 0.24, (0.78, 0.77, 0.74), 7)
    cloth(p, [(0, -0.22, 0.22), (0.25, -0.22, 0.22), (0.5, -0.22, 0.22)], 0.62, 0.24, (0.58, 0.66, 0.62), 8)


def logs(p):
    rng = np.random.default_rng(5)
    for j, n in enumerate((6, 5, 5, 3)):
        for i in range(n):
            r = rng.uniform(0.055, 0.075)
            x, y, z = -0.43 + i * 0.148 + (j % 2) * 0.07 + rng.normal(0, 0.008), 0.066 + j * 0.125, rng.normal(0, 0.018)
            c = np.array((0.40, 0.31, 0.22)) * rng.uniform(0.75, 1.15)
            a = np.linspace(0, 2 * np.pi, 9)[:-1] + rng.uniform(0, 1)
            k = rng.uniform(0.88, 1.1, 8)
            E = np.stack([x + np.cos(a) * r * k, y + np.sin(a) * r * k, 0 * a], 1)
            P = np.vstack([E + (0, 0, z + 0.20), E + (0, 0, z - 0.20)])
            N = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
            p.b.add(
                p.n,
                "prop",
                P,
                np.vstack([N, N]),
                [t for q in range(8) for w in [(q + 1) % 8] for t in ((q + 8, w + 8, w), (q + 8, w, q))],
                (0, 0),
                (*(c * 0.62), 0.5),
                (0.98, 0, 0, 0.7),
            )
            P = np.vstack([E + (0, 0, z + 0.20), (x, y, z + 0.202)])
            p.b.add(
                p.n,
                "prop",
                P,
                v3(0, 0.1, 1),
                [(q, (q + 1) % 8, 8) for q in range(8)],
                (0, 0),
                np.vstack([np.tile((*(c * 1.25), 0.5), (8, 1)), (*(c * 1.6), 0.5)]),
                (0.95, 0, 0, 0.3),
            )


BRASS, RUBBER = dict(tint=(0.55, 0.43, 0.22), own=0, rough=0.35, metal=0.85, grime=0.8), (0.16, 0.36, 0.20)


def tap(p):
    p.tube([(0, -0.72, 0.025), (0, 0, 0.025)], 0.011, 6, tint=(0.50, 0.49, 0.46), own=0, rough=0.5, metal=0.7, grime=0.9)
    p.tube([(0, 0, 0.02), (0, 0.005, 0.08), (0, 0, 0.125), (0, -0.05, 0.135)], 0.012, 7, **BRASS)
    p.tube([(0, 0.01, 0.075), (0, 0.045, 0.075)], 0.007, 5, **BRASS)
    p.box((0, 0.048, 0.075), (0.075, 0.010, 0.014), tint=(0.62, 0.12, 0.10), own=0, rough=0.5, bevel=0.003)
    p.tube(
        [(0, -0.05, 0.135), (0.01, -0.20, 0.145), (-0.04, -0.45, 0.20), (-0.10, -0.66, 0.30), (-0.14, -0.70, 0.36)],
        0.0095,
        6,
        tint=RUBBER,
        own=0,
        rough=0.45,
        grime=0.6,
    )
    for y in (-0.15, -0.55):
        p.box((0, y, 0.015), (0.035, 0.018, 0.03), tint=(0.45, 0.44, 0.42), own=0, rough=0.5, metal=0.6)


def hose(p):
    rng = np.random.default_rng(8)
    path = [
        (np.cos(t) * r, y, np.sin(t) * r * 0.92)
        for t in np.linspace(0, 6.28 * 5.3, 92)
        for r, y in [(0.235 + 0.022 * np.sin(t * 0.61 + 1) - 0.004 * t * 0.2, 0.010 + 0.0185 * (t // 6.28) * 0.8 + 0.004 * np.sin(t * 3))]
    ]
    e = path[-1]
    path += [(e[0] + 0.10, 0.010, e[2] + 0.13), (e[0] + 0.22, 0.010, e[2] + 0.20), (e[0] + 0.40, 0.010, e[2] + 0.20)]
    p.tube(path, 0.0095, 5, tint=RUBBER, own=0, rough=0.45, grime=0.6)


def gas(p):
    G, Y = dict(tint=(0.60, 0.61, 0.59), own=0, rough=0.5, grime=0.75), dict(tint=(0.70, 0.53, 0.12), own=0, rough=0.5, grime=0.7)
    p.box((0, 0.29, 0.10), (0.42, 0.58, 0.20), bevel=0.008, **G)
    p.box((0, 0.29, 0.203), (0.375, 0.535, 0.008), bevel=0.003, **G)
    for y in (0.10, 0.12, 0.14, 0.44, 0.46, 0.48):
        p.box((0, y, 0.2075), (0.24, 0.006, 0.004), tint=(0.12, 0.12, 0.11), own=0, rough=0.9)
    p.lathe([(0, 0), (0.011, 0), (0.011, 0.004), (0, 0.005)], 8, c=(0.15, 0.29, 0.207), tint=(0.2, 0.2, 0.2), own=0)
    bend = np.linspace(0, np.pi / 2, 6)
    p.tube(
        [
            (0.10, 0.58, 0.10),
            (0.10, 0.66, 0.055),
            (0.10, 1.93, 0.055),
            *((0.10, 1.93 + 0.075 * np.sin(a), -0.020 + 0.075 * np.cos(a)) for a in bend[1:]),
            (0.10, 2.005, -0.08),
        ],
        0.0135,
        8,
        **Y,
    )
    ring = np.linspace(0, 2 * np.pi, 13)[:-1]
    R = np.array([(np.cos(a), np.sin(a), 0) for a in ring])
    V = np.vstack([R * 0.040 + (0, 0, 0.002), R * 0.034 + (0, 0, 0.010), R * 0.012 + (0, 0, 0.014)]) + (0.10, 2.005, 0)
    i = np.arange(12)
    j = (i + 1) % 12  # where it goes into the wall: a collar, and the plaster that was made good around it
    p.b.add(
        p.n,
        "prop",
        V,
        np.vstack([R * 0.8 + (0, 0, 0.6), R * 0.3 + (0, 0, 0.9), np.tile((0, 0, 1.0), (12, 1))]),
        np.vstack([q for a in (0, 12) for q in (np.stack([i + a, j + a, j + a + 12], 1), np.stack([i + a, j + a + 12, i + a + 12], 1))]),
        (0, 0),
        (0.62, 0.60, 0.56, 0.5),
        (0.4, 0.5, 0, 0.6),
    )
    p.tube([(-0.12, -0.42, 0.06), (-0.12, 0.0, 0.06)], 0.0125, 7, **Y)
    for y in (0.80, 1.30, 1.78):
        p.box((0.10, y, 0.028), (0.040, 0.018, 0.080), tint=(0.5, 0.49, 0.46), own=0, rough=0.5, metal=0.6)


def beads(p):
    """Flies stay out, whoever comes home does not knock. One side is tucked behind a nail."""
    rng = np.random.default_rng(3)
    p.tube([(-0.49, 2.2, 0), (0.49, 2.2, 0)], 0.008, 5, tint=(0.5, 0.45, 0.38), own=0)
    n = 58
    for i, x in enumerate(np.linspace(-0.475, 0.475, n)):
        pull = 0.42 * np.clip((x + 0.05) / 0.5, 0, 1) ** 1.2
        y = np.linspace(2.19, 0.05 + rng.uniform(0, 0.04), 6)
        bow = np.sin(np.clip((2.19 - y) / 1.2, 0, 1) * 1.57)
        X = x + pull * bow * (0.475 - x) / 0.5 * 1.05 + rng.normal(0, 0.004, 6) * bow
        P = np.stack([X, y, 0.016 * np.sin(i * 2.1) * bow + rng.normal(0, 0.003, 6)], 1)
        p.tube(P, 0.0036, 3, tint=np.array((0.52, 0.37, 0.20)) * rng.uniform(0.62, 1.18), own=0, rough=0.4, grime=0.3)


def bell(p):
    p.box((0, 0, 0.008), (0.062, 0.098, 0.016), tint=(0.80, 0.78, 0.72, 0.5), own=0, rough=0.45, bevel=0.004, grime=0.7)
    p.lathe([(0, 0.02), (0.010, 0.02), (0.011, 0.012), (0.013, 0.0)], 10, c=(0, 0, 0), tint=(0.2, 0.19, 0.17), own=0) if False else p.box(
        (0, -0.012, 0.019), (0.022, 0.022, 0.008), tint=(0.16, 0.15, 0.14), own=0, rough=0.4, bevel=0.004
    )
    p.tube([(0, 0.049, 0.006), (0, 0.60, 0.006)], 0.0035, 4, tint=(0.78, 0.75, 0.68), own=0)


def mat(p):
    p.box((0, 0.008, 0), (0.56, 0.016, 0.27), tint=(0.31, 0.235, 0.15, 0.5), own=0, rough=1, bevel=0.005, grime=0.6)
    for z in (-0.10, 0.10):
        p.box((0, 0.0165, z), (0.50, 0.002, 0.016), tint=(0.17, 0.12, 0.09), own=0, rough=1, faces="u")


def broom(p):
    a, b = v3(0, 0.20, 0.16), v3(0.04, 1.42, -0.17)
    p.tube([a, b], 0.011, 6, tint=(0.60, 0.47, 0.30), own=0, rough=0.7, grime=0.5)
    d = unit(a - b)
    rng = np.random.default_rng(6)
    p.box(a, (0.20, 0.045, 0.04), tint=(0.55, 0.16, 0.12), own=0, rough=0.6, bevel=0.008)
    for x in np.linspace(-0.09, 0.09, 13):
        [
            p.tube(
                [a + v3(x, -0.015, z), v3(x * 1.35 + rng.normal(0, 0.006), 0.004, a[2] + z * 1.6 + 0.02)],
                0.0045,
                3,
                tint=(0.62, 0.52, 0.30),
                own=0,
                rough=0.9,
            )
            for z in (-0.012, 0.012)
        ]


def can(p):
    p.lathe(
        [(0, 0), (0.095, 0), (0.10, 0.006), (0.098, 0.20), (0.092, 0.215), (0.06, 0.22)],
        16,
        tint=ZINC,
        own=0,
        rough=0.45,
        metal=0.75,
        grime=0.8,
    )
    p.tube([(0.09, 0.05, 0), (0.20, 0.17, 0), (0.29, 0.27, 0)], 0.014, 7, tint=ZINC, own=0, rough=0.45, metal=0.75, grime=0.8)
    p.lathe([(0.012, 0), (0.038, 0.028), (0.036, 0.034), (0, 0.036)], 10, c=(0.292, 0.262, 0), tint=ZINC, own=0, rough=0.45, metal=0.75)
    a = np.linspace(-0.3, 2.6, 9)
    p.tube([(-0.05 - np.cos(t - 1.2) * 0.10, 0.20 + np.sin(t) * 0.10, 0) for t in a], 0.007, 5, tint=ZINC, own=0, rough=0.45, metal=0.75)


def bowl(p):
    p.lathe(
        [(0.055, 0), (0.075, 0.003), (0.066, 0.045), (0.060, 0.045), (0.052, 0.014), (0, 0.012)],
        16,
        tint=(0.66, 0.42, 0.20),
        own=0,
        rough=0.35,
        grime=0.4,
    )
    p.lathe([(0.056, 0.030), (0, 0.030)], 14, tint=(0.13, 0.15, 0.15), own=0, rough=0.05, grime=0)


def ball(p):
    a = np.linspace(-1.57, 1.57, 11)
    p.lathe([(np.cos(t) * 0.108, 0.108 + np.sin(t) * 0.108) for t in a], 18, tint=(0.66, 0.30, 0.14), own=0, rough=0.6, grime=0.8)


def pebbles(v):
    def b(p):
        rng = np.random.default_rng(170 + v)
        for _ in range(13):
            r = 0.006 + rng.exponential(0.006)
            c = v3(rng.normal(0, 0.15), r * 0.45, rng.normal(0, 0.15))
            a = np.linspace(0, 6.28, 6)[:-1] + rng.uniform(0, 1)
            k = rng.uniform(0.75, 1.25, 5)
            R = np.stack([np.cos(a) * r * k, 0 * a, np.sin(a) * r * k * rng.uniform(0.7, 1)], 1)
            P = np.vstack([c + R, c + UP * r * 0.6])
            t = np.array(
                ((0.52, 0.49, 0.44), (0.42, 0.40, 0.37), (0.58, 0.50, 0.40), (0.36, 0.35, 0.34))[int(rng.integers(4))]
            ) * rng.uniform(0.85, 1.1)
            Q = np.vstack([c + R * 0.9 - UP * r * 0.5, P])
            p.b.add(
                p.n,
                "prop",
                Q,
                [unit(q - c + UP * 0.001) for q in Q],
                [z for i in range(5) for j in [(i + 1) % 5] for z in ((i, 5 + i, 5 + j), (i, 5 + j, j), (5 + i, 10, 5 + j))],
                (0, 0),
                (*t, 0.5),
                (0.95, 0, 0, 0.4),
            )

    return b


def grass(v):
    """Blades, one by one: what comes up through a joint is thin, and each one is bent its own way."""

    def b(p):
        rng = np.random.default_rng(190 + v)
        P, N, F, T = [], [], [], []
        for _ in range(17):
            a, l, w = rng.uniform(0, 6.28), rng.uniform(0.05, 0.15), rng.uniform(0.0022, 0.0042)
            d = v3(np.cos(a), 0, np.sin(a))
            q = np.cross(d, UP)
            c = d * rng.uniform(0, 0.03) + q * rng.normal(0, 0.02)
            e = rng.uniform(0.2, 0.9)
            g = np.array((0.36, 0.42, 0.18) if rng.random() < 0.72 else (0.60, 0.53, 0.32)) * rng.uniform(0.75, 1.2)
            i = len(P)
            P += [
                c - q * w,
                c + q * w,
                c + UP * l * 0.6 + d * l * 0.2 * e + q * w * 0.8,
                c + UP * l * 0.6 + d * l * 0.2 * e - q * w * 0.8,
                c + UP * l * (1 - 0.25 * e) + d * l * 0.75 * e,
            ]
            N += [unit(UP * 0.8 - d * 0.4)] * 5
            T += [(*(g * k), 0.5) for k in (0.6, 0.6, 0.95, 0.95, 1.1)]
            f = [(i, i + 1, i + 2), (i, i + 2, i + 3), (i + 3, i + 2, i + 4)]
            F += f + [z[::-1] for z in f]
        p.b.add(p.n, "prop", P, N, F, (0, 0), T, (0.8, 0, 0, 0))

    return b
