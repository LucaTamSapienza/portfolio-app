"""Mouths of the tunnels seen from outside: a stone arch in a retaining wall, the bank of earth over it, a fence on top.
The bore itself belongs to the game (src/world/tunnel.ts): here only its outline is needed, to keep the ground out of it."""

import numpy as np
from shapely.geometry import Polygon, box as sbox, LineString, Point
from shapely.ops import unary_union
from .mesh import UP, LENT, v3, unit, hexrgb
from . import parts as K, green, scrub
from .borgata import IRON

HALF, JAMB, RISE, MODULE, RADIUS = 4.4, 2.6, 2.9, 12, 90  # as in src/world/bore.ts and tunnel.ts
APPROACH = [0, 0] + [1] * 11
TILE, LIP = (
    0.06,
    0.105,
)  # how far inside the arch the first tiles stand (`lip` in src/world/tunnel/skin.ts), and the masonry that hides where they begin
FRONT = 0.7  # the wall stands this far before the first piece of the bore
# no hill comes down alike on both sides. For who looks at the mouth from outside, left and right: up to where the wall is as high as over the arch, and where it is down to the knee
SIDES = {
    "borgata": ((10.8, 19.4), (7.2, 15.2)),
    "sanlorenzo": ((7.2, 18), (7.2, 18)),
    "martes": ((7.2, 14.8), (11.4, 19.6)),
    "minerva": ((11.0, 19.4), (7.2, 15.0)),
    "colosseo": ((7.2, 18), (9.0, 18.4)),
}
LOOK = {
    "borgata": ("plaster", (0.60, 0.565, 0.50), "#b5ad9b"),
    "sanlorenzo": ("brick", (0.86, 0.80, 0.74), "#bcb29c"),
    "martes": ("cement", (0.62, 0.59, 0.54), "#aaa497"),
    "minerva": ("slab", (0.78, 0.73, 0.635), "#cfc6b2"),
    "colosseo": ("tuff", (1.0, 0.95, 0.9), "#bdb29a"),
}


class Bore:
    def __init__(s, id, p):
        s.id, s.y = id, p["y"]
        s.p0 = np.array([p["x"], p["z"]], float)
        s.yaw0 = p["yaw"]
        s.pose = [(s.p0, s.yaw0)]
        s.bends = [b * p.get("turn", 1) for b in APPROACH]
        for b in s.bends:
            s.pose.append(s.inside(*s.pose[-1], b, MODULE))
        s.length = MODULE * len(APPROACH)
        s.hole = s.strip(HALF + 0.12, -0.02)
        s.zone = s.strip(20, -1.5)

    @staticmethod
    def inside(p, yaw, bend, d, lat=0.0):
        a = bend * d / RADIUS
        u, w = (bend * RADIUS * (1 - np.cos(a)) + lat * np.cos(a), bend * RADIUS * np.sin(a) - lat * np.sin(a)) if bend else (lat, d)
        sn, cs = np.sin(yaw), np.cos(yaw)
        return np.array([p[0] + u * cs + w * sn, p[1] - u * sn + w * cs]), yaw + a

    def at(s, d, lat=0.0):
        """(point, heading) at `d` metres inside; negative is outside, straight ahead of the mouth."""
        i = int(np.clip(d // MODULE, 0, len(APPROACH) - 1))
        return s.inside(*s.pose[i], s.bends[i] if d >= 0 else 0, d - i * MODULE, lat)

    def strip(s, half, d0, d1=None):
        D = np.linspace(d0, d1 or s.length, 80)
        return Polygon([s.at(d, half)[0] for d in D] + [s.at(d, -half)[0] for d in D[::-1]]).buffer(0)

    def depth(s, X):
        """Metres before the mouth for points of the plan (positive outside)."""
        f = np.array([np.sin(s.yaw0), np.cos(s.yaw0)])
        return -(np.atleast_2d(X) - s.p0) @ f


def arch(half=HALF, jamb=JAMB, rise=RISE, n=28, y0=-0.6):
    a = np.linspace(0, np.pi, n + 1)
    return [(half, y0)] + [(half * np.cos(t), jamb + rise * np.sin(t)) for t in a] + [(-half, y0)]


def slope(l, flat, foot, H, low):
    t = np.clip((np.abs(l) - flat) / (foot - flat), 0, 1)
    return low + (H - low) * (1 - t * t * (3 - 2 * t))


def build(S):
    from .ground import earclip, polys

    solid = unary_union([Polygon(b["poly"]).buffer(0.4) for b in S.plan.d["buildings"] if b.get("solid", True)] or [Point(1e6, 0)])
    for B in S.plan.bores:
        if not S.near(B.p0, 60):
            continue
        rng = np.random.default_rng(int(abs(B.p0[0] * 7 + B.p0[1] * 3)) + 5)
        mat, tint, stone = LOOK[S.plan.name]
        f = v3(np.sin(B.yaw0), 0, np.cos(B.yaw0))
        U = np.cross(UP, -f)
        N = -f
        O = v3(B.p0[0], B.y, B.p0[1]) + N * FRONT
        ch = f"mouth_{B.id}"
        H = 7.7
        reach = {}
        # U runs right for who looks at the mouth from outside
        for sg in (-1, 1):
            l = SIDES[S.plan.name][sg > 0][1] - 1
            while l > 7 and LineString([(O + U * sg * 5)[[0, 2]], (O + U * sg * l)[[0, 2]]]).buffer(0.6).intersects(solid):
                l -= 0.5
            reach[sg] = l
        xs = np.linspace(-reach[-1], reach[1], 41)
        left, right = SIDES[S.plan.name]
        prof = lambda x: np.where(np.asarray(x) < 0, slope(x, *left, H, 1.0), slope(x, *right, H, 1.0))
        face = Polygon([(xs[0], -0.6)] + [(x, float(prof(x))) for x in xs] + [(xs[-1], -0.6)]).difference(Polygon(arch()))
        ga = lambda x: float(S.plan.y(*(O + U * x)[[0, 2]])) - B.y
        V, F, n = [], [], 0
        x0, y0, x1, y1 = face.bounds
        for i in np.arange(np.floor(x0), x1, 1.6):
            for j in (-0.6, 0.5, 1.5, 3, 4.5, 6, 7):
                for q in polys(face.intersection(sbox(i, j, i + 1.6, {-0.6: 0.5, 0.5: 1.5, 1.5: 3, 3: 4.5, 4.5: 6, 6: 7, 7: 9}[j]))):
                    v, t = earclip(q)
                    V.append(v)
                    F.append(t + n)
                    n += len(v)
        L = np.vstack(V)
        F = np.vstack(F)
        P = O + L[:, :1] * U + L[:, 1:] * UP
        g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) @ N
        F = np.where((g < 0)[:, None], F[:, ::-1], F)
        t = prof(L[:, 0])
        M = np.stack(
            [
                np.clip(1 - (t - L[:, 1]) / 2.2, 0, 1) * 0.9,
                np.clip(1.15 - L[:, 1] / 1.2, 0, 1),
                np.clip(1 - (t - L[:, 1]) / 0.5, 0, 1),
                0 * t,
            ],
            1,
        )
        own = S.bag.atlas.chart(x1 - x0, y1 - y0, 8)
        S.bag.add(ch, mat, P, N, F, L + 7, (*tint, 0.75), M, L - [x0, y0], own)
        weather(S, ch, mat, tint, O, U, N, face, prof, own, (x0, y0), reach)
        # the ring of the arch: wedges cut to close on each other, a finger of mortar between them, and the short piece of vault between the wall and the bore
        A = np.array(arch(y0=0, n=60))
        seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))])
        k = 33
        col = np.array(hexrgb(stone))
        Z0, Z1 = -0.34, 0.045
        on = lambda m: np.array([np.interp(m, seg, A[:, 0]), np.interp(m, seg, A[:, 1])])

        def ray(m):  # where the ring is at `m` metres, and which way a joint points there
            d = on(min(m + 0.15, seg[-1])) - on(max(m - 0.15, 0))
            r = np.array([d[1], -d[0]]) / np.linalg.norm(d)
            return on(m), r if r @ (on(m) - [0, 1.0]) > 0 else -r

        wet = rng.choice([-1, 1]) * rng.uniform(1.4, 2.8)

        def tear(
            V,
        ):  # water found one way down from the coping, and goes over stones and joints alike: that is all the stones have in common
            V = np.asarray(V, float)
            return 1 - 0.30 * np.exp(-(((V[:, 0] - wet - 0.06 * np.sin(V[:, 1] * 3)) / 0.42) ** 2)) * np.clip((V[:, 1] - 2.2) / 3, 0.15, 1)

        def put(mat, V, z, n_, F, tint, mask, dens=9, q=None):
            V = np.asarray(V, float)
            P = O + V[:, :1] * U + V[:, 1:2] * UP + np.broadcast_to(np.asarray(z, float), len(V))[:, None] * N
            F = np.array(F)
            g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
            n_ = np.broadcast_to(n_, P.shape)
            F = np.where(((g * n_[F[:, 0]]).sum(1) < 0)[:, None], F[:, ::-1], F)
            uv = V[:, :2] + 7 if q is None else None
            q = V[:, :2] if q is None else np.asarray(q, float)
            q = q - q.min(0)
            T = np.tile(np.asarray(tint, float), (len(V), 1))
            T[:, :3] *= tear(V)[:, None]
            S.bag.add(
                ch, mat, P, n_, F, q + rng.uniform(0, 9, 2) if uv is None else uv, T, mask, q, S.bag.atlas.chart(*(q.max(0) + 0.01), dens)
            )

        def deep(a, b, z0, z1, n_, T, M):
            l = np.linalg.norm(b - a)
            put(
                "cement", [a, b, b, a], [z0, z0, z1, z1], unit(n_), [(0, 1, 2), (0, 2, 3)], T, M, 9, [(0, z0), (l, z0), (l, z1), (0, z1)]
            )  # a side that runs into the wall: unrolled, not looked at from the front

        flat = lambda v: U * v[0] + UP * v[1]
        joints = [ray(seg[-1] * i / k) for i in range(k + 1)]
        tall = [
            0.84 if i == k // 2 else (0.74 if i % 2 else 0.52) if min(joints[i][0][1], joints[i + 1][0][1]) < JAMB - 0.1 else 0.60
            for i in range(k)
        ]
        R = [
            q
            for i in range(k)
            for h in [min(tall[max(0, i - 1) : i + 2]) - 0.02]
            for p, r in joints[i : i + 2]
            for q in (p - r * 0.02, p + r * h)
        ]
        put(
            "cement",
            R,
            Z1 - 0.022,
            N,
            [t for i in range(k) for t in ((4 * i, 4 * i + 1, 4 * i + 3), (4 * i, 4 * i + 3, 4 * i + 2))],
            (0.30, 0.275, 0.24, 0.9),
            (0.3, 0.3, 0, 0),
            5,
        )  # the mortar
        for i in range(k):
            (p0, r0), (p1, r1) = joints[i], joints[i + 1]
            key = i == k // 2
            jamb = min(p0[1], p1[1]) < JAMB - 0.1
            hh = tall[i]
            c = col * 0.92 * rng.uniform(0.92, 1.08)
            wear = 1 if not jamb else 0.72 + 0.28 * min(1, p0[1] / 1.4)
            side = unit(np.append(p1 - p0, 0))[:2] * 0.005
            z1 = Z1 + (0.07 if key else rng.uniform(0, 0.010))
            Q = np.array([p0 - r0 * 0.03 + side, p1 - r1 * 0.03 - side, p1 + r1 * hh - side, p0 + r0 * hh + side])
            M = (0.25, max(0, 1 - p0[1] / 1.1), 0, rng.random() * 0.2)
            T = (*(c * wear), 0.35)
            mid = Q.mean(0)
            e = 0.022
            I = Q + (mid - Q) * (e / np.maximum(np.linalg.norm(mid - Q, axis=1), 0.01) * 1.35)[:, None]
            H_ = Q + (I - Q) * 0.3
            put(
                "cement",
                np.vstack([I, H_]),
                [z1] * 4 + [z1 - 0.3 * e] * 4,
                np.array([N] * 4 + [unit(N + flat(h - m_) * 0.9 / 0.4) for h, m_ in zip(H_, [mid] * 4)]),
                [(0, 1, 2), (0, 2, 3)] + [t for a_ in range(4) for b_ in [(a_ + 1) % 4] for t in ((a_, a_ + 4, b_ + 4), (a_, b_ + 4, b_))],
                T,
                M,
            )
            for a_, b_, n_ in ((Q[0], Q[1], -flat(r0 + r1)), (Q[3], Q[2], flat(r0 + r1))):
                deep(a_, b_, z1 - 0.3 * e, Z0, n_, T, M)
            if jamb or key:  # longer than its neighbours: its two beds show
                for a_, b_, n_ in ((Q[0], Q[3], -flat(p1 - p0)), (Q[1], Q[2], flat(p1 - p0))):
                    deep(a_, b_, z1 - 0.3 * e, 0, n_, T, M)
        # in one joint, high up where nobody weeds, something has taken root and hangs
        from .green import CLING

        p, r = joints[int(k * rng.choice([0.27, 0.70]))]
        q = p + r * 0.5
        for n, (dx, dy, s_) in enumerate(((0, 0, 0.62), (-0.05, 0.02, 0.48), (0.06, -0.01, 0.52), (0.01, -0.07, 0.40))):
            v = int(rng.integers(4))
            S.parts.place(
                f"creepers{v}",
                CLING["s"](v),
                O + U * (q[0] + dx) + UP * (q[1] + dy) + N * (Z1 + 0.02),
                float(np.arctan2(N[0], N[2])),
                (s_, s_ * rng.uniform(0.8, 1.2), s_),
                "#ffffff",
                rng.random(),
                probe=N * 0.62 + UP * 0.05,
            )
        # the wall has an end, and an end has a thickness
        for sg in (-1, 1):
            x = sg * reach[sg]
            h = float(prof(x))
            S.bag.box(
                ch,
                mat,
                O + U * (x - sg * 0.02) + UP * ((h - 0.6) / 2) - N * 0.22,
                U,
                UP,
                N,
                (0.45, h + 0.6, 0.5),
                bevel=0.015,
                tint=(*(np.array(tint) * 0.96), 0.8),
                mask=(0.4, 0.3, 0.2, 0),
                dens=7,
                faces="flrb",
                uv0=(x + 7, 7),
            )
        A2 = np.array(arch())
        Pn, Nn, Fq, Lq = [], [], [], []
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A2, axis=0), axis=1))])
        for i, (x, y) in enumerate(A2):
            nn = unit(-U * x - UP * max(0, y - JAMB))
            [(Pn.append(O + U * x + UP * y - N * d), Nn.append(nn), Lq.append((run[i], d))) for d in (0, FRONT + 0.08)]
            if i:
                b = 2 * i
                Fq += [(b - 2, b, b + 1), (b - 2, b + 1, b - 1)]
        Pn, Fq = np.array(Pn), np.array(Fq)
        g = np.cross(Pn[Fq[:, 1]] - Pn[Fq[:, 0]], Pn[Fq[:, 2]] - Pn[Fq[:, 0]])
        Fq = np.where(((g * np.array(Nn)[Fq[:, 0]]).sum(1) < 0)[:, None], Fq[:, ::-1], Fq)
        S.bag.add(ch, "cement", Pn, Nn, Fq, Lq, (0.55, 0.52, 0.47, 0.9), (0.3, 0.2, 0, 0), Lq, S.bag.atlas.chart(run[-1], FRONT + 0.08, 8))
        # masonry round the bore, right before its first tiles, which stand two fingers inside the stones (`lip` in src/world/tunnel/skin.ts): a low sun would find the gap between
        # the two and draw a wedge of light on the pavement, and whoever rides by would see a thread of sky
        ins, out = np.array(arch(HALF - LIP, JAMB, RISE - LIP, 112)), np.array(arch(HALF + 1.6, JAMB, RISE + 1.6, 112))
        m = len(ins)
        seam()
        ring = np.vstack([ins, out])
        put(
            "cement",
            ring,
            -FRONT + 0.004,
            N,
            [t for i in range(m - 1) for t in ((i, i + 1, m + i + 1), (i, m + i + 1, m + i))],
            (0.5, 0.48, 0.44, 0.9),
            (0, 0, 0, 0),
            1,
        )
        # coping that follows the wall down, a moulding over the arch, pilasters
        for a, b in zip(xs, xs[1:]):
            p, q = O + U * a + UP * prof(a), O + U * b + UP * prof(b)
            d = unit(q - p)
            S.bag.box(
                ch,
                "sill",
                (p + q) / 2 + UP * 0.06,
                d,
                unit(np.cross(N, d)),
                N,
                (np.linalg.norm(q - p) - 0.006, 0.17, 0.8),
                bevel=0.02,
                tint=(*(col * rng.uniform(0.84, 1.02)), 0.9),
                mask=(0.2, 0, 0.1, rng.random() * 0.3),
                dens=7,
                faces="fudlr",
                uv0=rng.uniform(0, 9, 2),
            )
        S.bag.sweep(
            ch,
            "sill",
            [O + U * -7.0 + UP * 6.75, O + U * 7.0 + UP * 6.75],
            [(0, 0), (0.06, 0.02), (0.08, 0.14), (0.2, 0.2), (0.21, 0.3), (0, 0.34)],
            side=N,
            tint=(*col, 0.85),
            mask=(0.4, 0, 0.4, 0),
            dens=7,
            caps=True,
        )
        for x in (-6.3, 6.3):
            S.bag.box(
                ch,
                "cement",
                O + U * x + UP * 3.2 + N * 0.1,
                U,
                UP,
                N,
                (0.95, 7.4, 0.3),
                bevel=0.02,
                tint=(*(col * 0.88), 0.4),
                mask=(0.4, 0.15, 0.2, 0),
                dens=7,
                faces="flr",
                uv0=(x + 7, 7),
            )
        o = type("o", (), {})()
        o.S, o.U, o.N = S, U, N
        o.at = lambda u, y, q=0.0: O + U * u + UP * (y - B.y) + N * q
        w = 9.0

        # the wing of the wall comes down and ends: above its top and past its end there is no wall to write on
        def air(sg):
            return [
                (
                    k * 0.4,
                    k * 0.4 + 0.4,
                    -99 if max(abs(q) for q in e) > reach[sg] - 0.1 else B.y + min(float(prof(q)) for q in e) + 0.25,
                    999,
                )
                for k in range(12)
                for e in [(sg * 9.6 - 2.4 + k * 0.4, sg * 9.6 - 2 + k * 0.4)]
            ]

        for sg in (-1, 1):
            p = type("o", (), {})()
            p.S, p.U, p.N = S, U, N
            p.at = (lambda sg: lambda u, y, q=0.0: O + U * (sg * 9.6 - 2.4 + u) + UP * (y - B.y) + N * q)(sg)
            S.tags(p, B.y, 4.8, air(sg), rng, 1.4)
        # the stone round a mouth is warm because two lanterns hang on it, outside its pilasters
        if S.night and S.plan.name == "minerva":
            for x in (-7.55, 7.55):
                q = O + U * x + UP * 3.7 + N * 0.01
                S.parts.place("lantern", K.lantern(), q, float(np.arctan2(N[0], N[2])), 1, "#ffffff", 0.5)
                S.lit.append(["lantern", len(S.parts.items["lantern"]) - 1, 5.2, 2.7, 0.95])
                S.lamps.append(["lantern", *map(float, q + N * 0.72 - UP * 0.05), 0])
        # an iron railing where somebody could fall on the road, the green that comes over the wall, and the hill the road goes under
        for a in np.arange(-7.2 - 2.4 * int((left[0] - 7.2) / 2.4), right[0] - 2.3, 2.4):
            S.parts.place(
                "mouthrail",
                K.rail(2.4, 1.05, 0.13),
                O + U * (a if U @ np.cross(UP, N) > 0 else a + 2.4) + UP * (float(prof(a + 1.2)) + 0.13) - N * 0.22,
                float(np.arctan2(N[0], N[2])),
                1,
                IRON[1],
                rng.random(),
            )
        for a in np.arange(-reach[-1] + 0.5, reach[1] - 0.6, 2.4):
            y, y2 = float(prof(a)), float(prof(min(a + 2.4, reach[1])))
            if rng.random() < 0.75:
                S.over(O + U * a + UP * 0, U, N, 2.2, (y + y2) / 2 + 0.12, rng, 0.85)
        bank(S, B, reach, prof, ch, rng)


def weather(S, ch, mat, tint, O, U, N, face, prof, chart, corner, reach):
    """What forty winters do to a wall that holds up a hill: water that comes over the coping and out of the weep holes, and leaves its road; the joints
    of the boards it was cast in, and the squares where somebody put cement back. A stain has the colour of the wall at its edges, so it has no edges."""
    ch = "rich_" + ch  # a phone does without
    rng = np.random.default_rng(int(abs(O[0] * 3 + O[2] * 7)) + 9)
    own = np.array(tint, float)
    busy = lambda x: abs(abs(x) - 6.3) < 0.75 or abs(x) < 5.35

    def lay(xs, ys, dark, out, m=mat):  # `dark(x, y)`: what the colour is multiplied by
        a, b = (q.ravel() for q in np.meshgrid(xs, ys))
        n = len(xs)
        V = np.stack([a, b], 1)
        t = prof(a)
        M = np.stack([np.clip(1 - (t - b) / 2.2, 0, 1) * 0.9, np.clip(1.15 - b / 1.2, 0, 1), np.clip(1 - (t - b) / 0.5, 0, 1), 0 * t], 1)
        T = np.concatenate([np.clip(own * dark(a, b), 0.02, 1), np.full((len(a), 1), 0.75)], 1)
        F = [
            t_
            for j in range(len(ys) - 1)
            for i in range(n - 1)
            for k in [j * n + i]
            for t_ in ((k, k + 1, k + n + 1), (k, k + n + 1, k + n))
        ]
        S.bag.add(ch, m, O + V[:, :1] * U + V[:, 1:] * UP + N * out, N, F, V + 7, T, M, V - corner, chart + LENT)

    ran = []

    def run(x, top, long, wide, deep, salt=0.0):
        if any(abs(x - a) < wide + b + 0.01 for a, b in ran):
            return  # a stain is a sheet with the colour of the wall at its edges: over another one those edges are a cut
        d = lambda a, b: (
            1
            + (np.clip(1 - np.abs(a - x) / wide, 0, 1) * np.clip((b - top + long) / long, 0, 1) ** 0.7 * (b < top + 0.001))[:, None]
            * (np.array([0.55, 0.62, 0.75]) * salt - np.array([0.92, 1.0, 1.05]) * deep)
        )
        lay(x + wide * np.array([-1, -0.35, 0.3, 1]), np.linspace(top - long, top, 4), d, 0.003)
        ran.append((x, wide))

    raw = mat == "cement"  # nobody painted this one: all that comes over the coping can be read on it
    for _ in range(70 if raw else 34):
        x = rng.uniform(-reach[-1] + 1, reach[1] - 1)
        top = min(6.72, float(min(prof(x - 0.3), prof(x + 0.3))) - 0.03) if abs(x) < 7 else float(min(prof(x - 0.3), prof(x + 0.3))) - 0.03
        if busy(x) or top < 1.6:
            continue
        run(
            x,
            top,
            rng.uniform(0.8, min(5.0 if raw else 4.2, top)),
            rng.uniform(0.10, 0.55 if raw else 0.42),
            rng.uniform(0.38, 0.74) if raw else rng.uniform(0.25, 0.55),
        )
    for sg in (-1, 1):
        for x in np.arange(7.7, reach[sg] - 0.6, 2.1):
            if float(prof(sg * x)) < 2.2:
                continue
            y = 1.35 + 0.05 * rng.normal()
            S.bag.box(
                ch,
                "sill",
                O + U * sg * x + UP * y + N * 0.02,
                U,
                UP,
                N,
                (0.11, 0.11, 0.05),
                tint=(0.055, 0.05, 0.045, 0.9),
                dens=4,
                faces="f",
            )
            run(sg * x, y - 0.05, rng.uniform(0.7, 1.3), rng.uniform(0.10, 0.2), rng.uniform(0.0, 0.35), rng.uniform(0.1, 0.5))
    if mat != "cement":
        return
    dark = dict(tint=(*(own * 0.52), 0.9), dens=3)
    lift = [q for q in (1.95, 3.9, 5.85)]
    for y in lift:
        for sg in (-1, 1):
            e = max([x for x in np.linspace(6.9, reach[sg], 60) if prof(sg * x) > y + 0.25], default=0)
            if e > 7.2:
                a, b = sorted((sg * 6.8, sg * e))
                S.bag.quad(ch, mat, O + U * a + UP * (y - 0.011) + N * 0.004, U, UP, b - a, 0.022, **dark)
            for x in np.arange(6.8 + 1.45, reach[sg], 2.9):
                hi = min(y, float(prof(sg * x)) - 0.1)
                lo = y - 1.95
                if hi - lo > 0.4:
                    S.bag.quad(ch, mat, O + U * (sg * x - 0.008) + UP * lo + N * 0.004, U, UP, 0.016, hi - lo, **dark)
                for dx, dy in ((0.5, 0.5), (0.5, 1.45), (-0.5, 0.5), (-0.5, 1.45)):  # where the ties of the boards came out
                    if float(prof(sg * (x + dx))) > lo + dy + 0.3:
                        S.bag.quad(ch, mat, O + U * (sg * (x + dx) - 0.02) + UP * (lo + dy) + N * 0.004, U, UP, 0.04, 0.04, **dark)
    for sg in (-1, 1):  # two ribs a side: a hill is not held by a sheet
        for x in (8.25, 12.6):
            h = float(min(prof(sg * (x - 0.3)), prof(sg * (x + 0.3)))) - 0.5
            if x + 0.5 < reach[sg] and h > 1.5:
                S.bag.box(
                    ch,
                    mat,
                    O + U * sg * x + UP * (h / 2 - 0.3) + N * 0.16,
                    U,
                    UP,
                    N,
                    (0.55, h + 0.6, 0.34),
                    bevel=0.02,
                    tint=(*(own * 0.97), 0.8),
                    mask=(0.5, 0.2, 0.2, 0),
                    dens=7,
                    faces="flr",
                    uv0=(x, 0),
                )
                S.bag.box(
                    ch,
                    "sill",
                    O + U * sg * x + UP * (h + 0.07) + N * 0.13,
                    U,
                    unit(UP * 0.8 + N * 0.6),
                    unit(N * 0.8 - UP * 0.6),
                    (0.62, 0.07, 0.52),
                    bevel=0.012,
                    tint=(0.50, 0.48, 0.43, 0.85),
                    mask=(0.3, 0, 0.2, 0),
                    dens=6,
                    faces="uflrd",
                )
    for lap in range(4):
        x, y, a, b = (
            rng.choice([-1, 1]) * rng.uniform(9, max(9.1, min(reach.values()) - 2)),
            rng.uniform(0.8, 2.6),
            rng.uniform(0.5, 1.3),
            rng.uniform(0.4, 0.9),
        )
        if min(float(prof(x)), float(prof(x + a))) > y + b + 0.3:
            k = rng.uniform(0.80, 1.16)
            lay(np.array([x, x + a * 0.5, x + a]), np.array([y, y + b]), lambda a_, b_: np.full((len(a_), 1), k), 0.0068 + 0.0003 * lap)
    # where the iron came to the surface and the cement fell, somebody closed it by hand: one patch pale, one dark, neither square. And at the height of an arm, posters on posters
    from .ground import earclip, polys
    from .walls import story

    x0, x1 = corner[0], reach[1]
    ground = lambda u: float(S.plan.y(*(O + U * (x0 + u))[[0, 2]])) - float(O[1])
    for sg, tone, wide in ((-1, 1.06, 1.5), (1, 0.80, 2.1)):
        x = sg * (8.25 + 4.35 / 2 + rng.uniform(-0.3, 0.3))
        y = min(3.3, float(prof(x)) - 1.6)
        w = wide * rng.uniform(0.9, 1.1)
        h = w * rng.uniform(0.5, 0.7)
        a = np.linspace(0, 2 * np.pi, 41)[
            :-1
        ]  # the edge of a trowel, straight where the arm went straight: round and pale it was a pillow hung on the wall
        if y < 1.2 or abs(x) + w / 2 > reach[sg]:
            continue
        Q = (
            np.stack(
                [
                    x + np.sign(np.cos(a)) * abs(np.cos(a)) ** 0.22 * w / 2,
                    y + np.sign(np.sin(a)) * abs(np.sin(a)) ** 0.30 * h / 2 + 0.10 * h * np.cos(a * 1.0 + sg),
                ],
                1,
            )
            + rng.normal(0, 0.022, (40, 2))
            + np.repeat(rng.normal(0, 0.045, (10, 2)), 4, 0)
        )
        g = Polygon(Q).buffer(0)
        for shape, k, out in ((g, tone * 0.82, 0.0078), (g.buffer(-0.035), tone, 0.0092)):
            for q in polys(shape):
                V, F = earclip(q)
                V, F = np.asarray(V, float), np.asarray(F)
                c = np.cross(U * 1.0, UP) @ N
                d = (V[F[:, 1]] - V[F[:, 0]]), (V[F[:, 2]] - V[F[:, 0]])
                F = np.where(((d[0][:, 0] * d[1][:, 1] - d[0][:, 1] * d[1][:, 0]) * c < 0)[:, None], F[:, ::-1], F)
                S.bag.add(
                    ch,
                    mat,
                    O + V[:, :1] * U + V[:, 1:] * UP + N * out,
                    N,
                    F,
                    V * 1.7 + 31,
                    (*np.clip(own * k, 0.02, 1), 0.6),
                    (0.15, 0.1, 0, 0),
                    V - corner,
                    chart + LENT,
                )
    for a, b in ((8.75, 12.15), (-11.6, -8.75)):
        a, b = max(a, -reach[-1] + 0.4), min(b, reach[1] - 0.4)
        top = float(min(prof(a), prof(b))) - 0.15
        if b - a > 1.4 and top > 2.0:
            story(
                S, ch, O + U * x0, U, N, x1 - x0, ground, corner[1], top, chart, own, mat, np.array([7.0 + x0, 7.0]), only=(a - x0, b - x0)
            )


def seam():
    """The bore begins two fingers inside the stones, in chords of its own (`lining` in src/world/tunnel/shape.ts), and the ring in front of it is made of others. When the two had the same radius,
    wherever a chord of one bent less than a chord of the other there was a grain of sky: white dots along the vault, in every mouth. The ring has to cover the vault everywhere, and by a finger."""
    vault = Polygon(arch(HALF - TILE, JAMB, RISE - TILE, 26, 0.3))
    ring = Polygon(arch(HALF - LIP, JAMB, RISE - LIP, 112, 0.3))
    over = LineString(arch(HALF - TILE, JAMB, RISE - TILE, 26, 0.3)).distance(LineString(arch(HALF - LIP, JAMB, RISE - LIP, 112, 0.3)))
    if not vault.buffer(1e-6).contains(ring) or over < 0.02:
        raise SystemExit(f"portal: the ring covers the vault by {over * 1000:.0f} mm, light comes through")


# what the road goes under. Metres of earth over the wall, and what stands on it
OVER = {
    "borgata": (4.6, "road"),
    "sanlorenzo": (2.4, "railway"),
    "martes": (3.6, "street"),
    "minerva": (3.4, "park"),
    "colosseo": (4.8, "park"),
}


def mast(p):
    """What holds the wire over a railway: a post of steel, an arm, two insulators."""
    T = dict(tint=K.col("#6d706c"), own=0, rough=0.7, metal=0.2)
    p.box((0, 3.6, 0), (0.22, 7.2, 0.16), faces="lrfbu", **T)
    p.tube([(0, 6.7, 0), (2.7, 6.9, 0)], 0.035, 5, **T)
    p.tube([(0, 5.6, 0), (2.5, 6.0, 0)], 0.03, 5, **T)
    p.tube([(0, 7.1, 0), (1.5, 6.82, 0)], 0.012, 4, **T)
    [
        p.lathe(
            [(0.03, y), (0.07, y + 0.05), (0.03, y + 0.1), (0.07, y + 0.15), (0.03, y + 0.2)],
            7,
            c=(x, 0, 0),
            tint=K.col("#5a3a2a"),
            own=0,
            rough=0.3,
        )
        for x, y in ((0.45, 6.62), (0.45, 5.6))
    ]


def lamppost(p):
    T = dict(tint=K.col("#4a4d4a"), own=0, rough=0.6)
    p.tube([(0, -0.2, 0), (0, 6.2, 0)], 0.06, 7, **T)
    p.tube([(0, 6.2, 0), (0, 6.75, 0.5), (0, 6.85, 1.3)], 0.035, 5, **T)
    p.box((0, 6.83, 1.55), (0.2, 0.09, 0.55), faces="lrfbud", **T)


def bank(S, B, reach, prof, ch, rng):
    from .far import pine

    R, kind = OVER[S.plan.name]
    D = np.array([-FRONT + 0.3, 1.2, 3, 5, 7.5, 10, 13, 16, 20, *np.arange(24, B.length + 26, 5.0)])
    E = np.linspace(-1, 1, 25)

    def hill(d, e):
        """A point of it, `d` metres in and `e` from one side to the other. It climbs behind the wall as a cutting does, goes down again at the sides and at the far end."""
        fade = 1 - np.clip((d - B.length + 4) / 28, 0, 1) ** 2 if d > B.length - 4 else 1
        wide = 1 + min(1, max(0, d) / 25) * 0.35
        lat = e * (reach[1] if e < 0 else reach[-1]) * wide
        p, _ = B.at(min(d, B.length - 0.01), lat)
        f = B.at(B.length - 0.01)[1]
        p = p + np.array([np.sin(f), np.cos(f)]) * max(0, d - B.length + 0.01)
        g = float(S.plan.y(*p)) if S.plan_inside(p) else B.y
        h = float(prof(np.clip(-lat / wide, -19.3, 19.3)))
        up = np.clip((d - 0.4) / 10, 0, 1)
        up = R * up * up * (3 - 2 * up) * np.clip((1 - abs(e)) / 0.42, 0, 1) ** 1.2 * (1 - 0.55 * np.clip((d - 26) / 40, 0, 1))
        top = (
            B.y
            + h
            - 0.12
            + up
            + (np.sin(p[0] * 0.31 + p[1] * 0.17) * 0.35 + np.sin(p[0] * 0.9 - p[1] * 0.7) * 0.12) * min(1, max(0, d) / 6)
        )
        edge = min(1, (1 - abs(e)) / 0.12)
        return v3(p[0], g - 0.5 + (max(top, g + 0.1) - g + 0.5) * fade * edge if abs(e) > 0.88 or fade < 1 else top, p[1])

    P, L = [], []
    for d in D:
        for e in E:
            P.append(hill(d, e))
            L.append((d - D[0], (e + 1) * 17))
    P, L = np.array(P), np.array(L)
    k = len(E)
    F = np.array(
        [
            t
            for i in range(len(D) - 1)
            for j in range(k - 1)
            for t in ((i * k + j, i * k + j + 1, (i + 1) * k + j + 1), (i * k + j, (i + 1) * k + j + 1, (i + 1) * k + j))
        ]
    )
    g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    F = np.where((g[:, 1] < 0)[:, None], F[:, ::-1], F)
    Nn = np.zeros_like(P)
    g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    [np.add.at(Nn, F[:, i], g) for i in range(3)]
    Nn /= np.linalg.norm(Nn, axis=1)[:, None]
    S.bag.add(ch, "land", P, Nn, F, P[:, [0, 2]], (1.0, 0.95, 0.80, 0.5), (0, 0, 0, 0), L, S.bag.atlas.chart(D[-1] - D[0], 34, 1.5))

    def lie(x, z):  # height of the sheet that is really there, not of the hill it stands for
        T = P[F]
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        D_ = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2])
        D_ = np.where(np.abs(D_) < 1e-9, 1e-9, D_)
        u = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / D_
        v = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / D_
        m = (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6)
        return float((u * a[:, 1] + v * b[:, 1] + (1 - u - v) * c[:, 1])[m].max()) if m.any() else None

    # high grass and brambles: in families, a big one with its children around it and bare earth between one and the next. One here and one there, all as tall, they are dots on a cloth
    for _ in range(26):
        i = min(int(abs(rng.normal(0, 0.34)) * 12), len(D) - 2)
        j = rng.integers(1, k - 1)
        m = P[i * k + j] * (1 - (t := rng.random())) + P[(i + 1) * k + j] * t
        r = rng.uniform(0.5, 1.9)
        for n in range(int(rng.integers(3, 15))):
            q = m + v3(rng.normal(0, r), 0, rng.normal(0, r)) * (n > 0)
            y = lie(q[0], q[2])
            if y is not None:
                S.G.rough(v3(q[0], y - 0.03, q[2]), rng, rng.uniform(0.8, 1.5) * (1.25 if n == 0 else 0.75))
    f = np.array([np.sin(B.yaw0), np.cos(B.yaw0)])
    yaw = float(np.arctan2(-f[0], -f[1]))
    side = np.array([f[1], -f[0]])

    def stand(d, l, name, build, sc=1, color="#ffffff", turn=0.0, sink=0.06):
        q = B.p0 + f * d + side * l
        y = lie(*q)
        if y is not None:
            S.parts.place(name, build, v3(q[0], y - sink, q[1]), yaw + turn, sc, color, rng.random())
        return y

    def railing(d, color, tall=1.02, step=1.8, half=9.0):
        """One handrail that goes up and down with the hill, and a post every step that really stands in it. In pieces, each at the height of its own bit of ground, it was a flight of planks hung in the sky."""
        L = np.arange(-half, half + 0.01, 0.45)
        Y = [lie(*(B.p0 + f * d + side * l)) for l in L]
        ok = np.array([y is not None for y in Y])
        if ok.sum() < 6:
            return
        L = L[ok]
        Y = np.array([y for y in Y if y is not None])
        run = np.array([Y[np.abs(L - l) < 1.4].mean() for l in L])
        at = lambda l, y: v3(*(lambda q: (q[0], y, q[1]))(B.p0 + f * d + side * l))
        T = dict(tint=K.col(color), mask=(0.6, 0.25, 0, 0.4))
        top = lambda l: float(np.interp(l, L, run)) + tall
        for up, r in ((0, 0.036), (-0.46, 0.024)):
            S.bag.tube(ch, "prop", [at(l, top(l) + up) for l in L], r, 5, **T)
        for l in np.arange(L[0] + 0.1, L[-1], step):
            foot = float(np.interp(l, L, Y))
            S.bag.tube(ch, "prop", [at(l, foot - 0.25), at(l, top(l) + 0.01)], 0.034, 5, **T)
            if not 0.8 < top(l) - foot < 1.3:
                raise SystemExit(f"portal: a handrail {top(l) - foot:.2f} m over the hill")

    tree = lambda d, l, v, w=1.0: stand(d, l, f"farpine{v}", pine(v), (w, w, w), sink=0.25, turn=rng.uniform(0, 6))
    if kind == "road":
        railing(12.5, "#6f7472")
    elif kind == "railway":
        [stand(9, l, "mast", mast, turn=np.pi * (l > 0), sink=0.3) for l in (-7.5, 7.5)]
        railing(6.0, "#5d625f")
    elif kind == "street":
        railing(9.5, "#6f7472")
        [stand(12, l, "lamppost", lamppost, sink=0.1) for l in (-8.5, 4.5)]
    for q in scrub.PINES.get(S.plan.name, []):
        tree(*q)

    def plant(d, l, name, build, sc, light):
        q = B.p0 + f * d + side * l
        y = lie(*q)
        if y is not None:
            S.parts.place(name, build, v3(q[0], y - 0.10, q[1]), rng.uniform(0, 6.28), sc, "#ffffff", rng.random(), probe=light)

    scrub.clothe(S, plant, S.plan.name, reach, rng)
