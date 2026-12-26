"""What everybody knows from afar, at its real size: a dome above the roofs, the city around it.
The arches that brought the water to Rome are in ruin.py."""

import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from .mesh import UP, v3, unit, hexrgb

PLAIN = (1, 0, 0, 0)  # a far wall without windows
lin3 = lambda h, k=1.0: tuple(np.clip(np.array(hexrgb(h)) * k, 0, 1))


def lathe(S, ch, prof, c, n=32, tint=(1, 1, 1), turn=0.0, squash=1.0):
    """A profile [(radius, height), ...] from the ground up, turned around `c`. Each step keeps its own edge."""
    c = np.asarray(c, float)
    a = turn + np.arange(n + 1) / n * 2 * np.pi
    d = np.stack([np.cos(a), np.zeros(n + 1), np.sin(a) * squash], 1)
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        if abs(r0 - r1) + abs(y0 - y1) < 1e-6:
            continue
        P = np.concatenate([c + d * r0 + UP * y0, c + d * r1 + UP * y1])
        m = np.array([y1 - y0, r0 - r1])
        m = m / np.linalg.norm(m)
        N = d * m[0] + UP * m[1]
        i = np.arange(n)
        F = np.concatenate([np.stack([i, i + n + 1, i + n + 2], 1), np.stack([i, i + n + 2, i + 1], 1)])
        S.bag.add(
            ch,
            "far",
            P,
            np.concatenate([N, N]),
            F,
            np.stack([np.tile(a * max(r0, r1), 2), np.repeat([y0, y1], n + 1)], 1),
            (*tint, 0.4),
            PLAIN,
        )


def block(S, ch, c, size, yaw=0.0, tint=(1, 1, 1), mask=PLAIN, faces="lrfbu", uv0=(0, 0)):
    U, W = v3(np.cos(yaw), 0, -np.sin(yaw)), v3(np.sin(yaw), 0, np.cos(yaw))
    S.bag.box(
        ch,
        "far",
        np.asarray(c, float),
        U,
        UP,
        W,
        size,
        tint=(*tint, 0.4) if len(tint) == 3 else tint,
        mask=mask,
        faces=faces,
        lm=False,
        uv0=uv0,
    )


def shrub(S, ch, c, r, h, turn, tint):
    """The green of a terrace three streets away: a lump, never the same from two sides. Those that are near have leaves (`planter`, field.py)."""
    n, rings = 4, ((0.75, 0), (1, 0.55))
    a = turn + np.arange(n) / n * 2 * np.pi
    m = len(rings)
    i = np.arange(n)
    j = (i + 1) % n
    wide = lambda y: r * (1 + 0.24 * np.sin(a * 2 + turn * 7 + y * 2.1) + 0.13 * np.sin(a * 3 - turn * 11 + y))
    P = np.vstack(
        [
            *(
                np.stack(
                    [np.cos(a) * k * wide(y), np.full(n, y * h) + 0.07 * h * np.sin(a * 2 + turn * 5 + y * 9), np.sin(a) * k * wide(y)], 1
                )
                for k, y in rings
            ),
            [[0.12 * r, h, -0.08 * r]],
        ]
    )
    F = np.concatenate(
        [
            *(
                np.concatenate([np.stack([i + b, i + b + n, j + b + n], 1), np.stack([i + b, j + b + n, j + b], 1)])
                for b in range(0, (m - 1) * n, n)
            ),
            np.stack([i + (m - 1) * n, np.full(n, m * n), j + (m - 1) * n], 1),
        ]
    )
    N = P - [0, h * 0.35, 0]
    N = N / np.linalg.norm(N, axis=1)[:, None]
    S.bag.add(
        ch,
        "far",
        np.asarray(c, float) + P,
        N,
        F,
        P[:, [0, 1]],
        [(*(np.array(tint) * k), 0.4) for k in np.interp(P[:, 1], [0, h], [0.45, 1.12])],
        PLAIN,
    )


def roof(S, ch, c, w, d, h, yaw, tint, hip=0.5, over=0.45):
    """Four slopes of tiles over a house `w` x `d`, ridge along the longer side."""
    if d > w:
        w, d, yaw = d, w, yaw + np.pi / 2
    U, W = v3(np.cos(yaw), 0, -np.sin(yaw)), v3(np.sin(yaw), 0, np.cos(yaw))
    a, b, r = w / 2 + over, d / 2 + over, max(0.0, w / 2 - d / 2 * hip * 2)
    c = np.asarray(c, float)
    A, B, C, D = c - U * a - W * b, c + U * a - W * b, c + U * a + W * b, c - U * a + W * b
    R0, R1 = c - U * r + UP * h, c + U * r + UP * h
    for q in ((D, C, R1, R0), (B, A, R0, R1), (C, B, R1), (A, D, R0)):
        q = np.array(q)
        n = unit(np.cross(q[1] - q[0], q[2] - q[0]))
        f = [(0, 1, 2), (0, 2, 3)][: len(q) - 2]
        if n[1] < 0:
            n, f = -n, [t[::-1] for t in f]
        S.bag.add(ch, "far", q, n, f, q[:, [0, 2]], (*tint, 0.4), PLAIN)


# ---- the dome ----
STONE, LEAD, DARK = "#6f5f61", "#50505c", "#332c31"  # it stands between us and the sun: a shape darker than the sky, mauve and warm grey


def dome(S, at, yaw=0.0):
    """Saint Peter's, 136 metres to the top of the cross. `yaw` is where the facade looks."""
    O = np.asarray(at, float)
    U, W = v3(np.cos(yaw), 0, -np.sin(yaw)), v3(np.sin(yaw), 0, np.cos(yaw))
    ch = "dome"
    st, ld, dk = lin3(STONE), lin3(LEAD), lin3(DARK)
    P = lambda x, y, z: O + U * x + UP * y + W * z
    # the church under it: crossing, nave, facade with its attic, the two small domes
    block(S, ch, P(0, 22, 0), (138, 46, 46), yaw, st)
    block(S, ch, P(0, 22, 0), (62, 46, 132), yaw, st)
    block(S, ch, P(0, 22, 92), (60, 45, 74), yaw, st)
    block(S, ch, P(0, 23.5, 131), (115, 47, 12), yaw, st)
    block(S, ch, P(0, 49, 131), (46, 5, 8), yaw, st)
    roof(S, ch, P(0, 45, 92), 40, 74, 7, yaw, lin3("#7f6a62"))
    block(S, ch, P(0, 48, 0), (66, 8, 66), yaw, st)
    for x in np.linspace(-52, 52, 13):
        block(S, ch, P(x, 49.6, 132), (1.6, 5.6, 1.6), yaw, st)  # the saints along the top
    for sx in (-1, 1):
        c = P(sx * 37, 0, 52)
        lathe(S, ch, [(9.6, 44), (9.6, 56), (10.4, 56.4), (10.4, 57.4), (8.8, 57.8)], c, 16, st)
        lathe(S, ch, [(8.8 * np.cos(t) + 0.2, 57.8 + 10.5 * np.sin(t)) for t in np.linspace(0, 1.36, 6)], c, 16, ld)
        lathe(S, ch, [(1.9, 67.5), (1.9, 72), (2.4, 72.2), (0.1, 75.5)], c, 8, st)
        for k in range(8):
            a = (k + 0.5) / 8 * 2 * np.pi
            block(S, ch, c + v3(np.cos(a), 0, np.sin(a)) * 9.9 + UP * 50, (3.0, 8, 1.2), -a + np.pi / 2, dk, faces="f")
    lathe(S, ch, [(32, 46), (32, 53), (30, 53.4)], O, 32, st)
    # drum: a dark wall between sixteen pairs of columns that carry nothing but their own shadow
    lathe(
        S,
        ch,
        [(24.6, 53), (24.6, 70.4), (26.2, 70.6), (26.2, 72.2), (25.4, 72.4), (25.4, 77.4), (26.6, 77.8), (26.6, 78.8), (24.9, 79)],
        O,
        48,
        st,
    )
    for k in range(16):
        a = (k + 0.5) / 16 * 2 * np.pi
        d = v3(np.cos(a), 0, np.sin(a))
        t = np.cross(UP, d)
        q = -a + np.pi / 2
        block(S, ch, O + d * 26.6 + UP * 61.6, (4.6, 16.4, 3.6), q, st, faces="lrf")
        block(S, ch, O + d * 27.4 + UP * 71.2, (5.4, 2.2, 5.0), q, st)
        for s in (-1, 1):
            S.bag.tube(
                ch,
                "far",
                [O + d * 29.0 + t * s * 1.45 + UP * 54.2, O + d * 29.0 + t * s * 1.45 + UP * 70],
                0.82,
                6,
                tint=(*st, 0.4),
                mask=PLAIN,
            )
        b = k / 16 * 2 * np.pi
        e = v3(np.cos(b), 0, np.sin(b))
        block(S, ch, O + e * 25.4 + UP * 61.5, (3.6, 8.6, 1.4), -b + np.pi / 2, dk, faces="f")
        block(S, ch, O + e * 25.9 + UP * 67.2, (4.6, 1.3, 2.0), -b + np.pi / 2, st, faces="fud")
        block(S, ch, O + e * 25.9 + UP * 75, (3.0, 2.4, 1.6), -b + np.pi / 2, dk, faces="f")
    # the shell: an arc of a circle whose centre is on the other side, so the top is a little pointed
    R, off, y0 = 30.4, 5.7, 79.0
    hs = R * np.sin(np.linspace(0, 1.17, 11))
    arc = [(np.sqrt(R * R - h * h) - off, y0 + h) for h in hs]
    lathe(S, ch, arc, O, 48, ld)
    for k in range(16):
        a = (k + 0.5) / 16 * 2 * np.pi
        d = v3(np.cos(a), 0, np.sin(a))
        t = np.cross(UP, d)
        Q, N, F = [], [], []
        for i, (r, y) in enumerate(arc):
            w = 0.95 * (0.45 + 0.55 * r / arc[0][0])
            p = O + d * r + UP * y
            n = unit(d * (r + off) + UP * (y - y0))
            Q += [p - t * w, p - t * w * 0.8 + n * 0.95, p + t * w * 0.8 + n * 0.95, p + t * w]
            N += [unit(-t + n * 0.3), n, n, unit(t + n * 0.3)]
            if i:
                j = (i - 1) * 4
                F += [x for m in range(3) for x in ((j + m, j + m + 4, j + m + 5), (j + m, j + m + 5, j + m + 1))]
        Q = np.array(Q)
        g = np.cross(Q[F[2][1]] - Q[F[2][0]], Q[F[2][2]] - Q[F[2][0]])
        F = F if g @ N[1] > 0 else [f[::-1] for f in F]
        S.bag.add(ch, "far", Q, N, F, np.zeros((len(Q), 2)), (*lin3("#7d7a82"), 0.4), PLAIN)
        b = k / 16 * 2 * np.pi
        e = v3(np.cos(b), 0, np.sin(b))
        for h, w, l in ((5.0, 2.6, 3.2), (13.0, 2.0, 2.4), (20.0, 1.4, 1.6)):
            r = np.sqrt(R * R - h * h) - off
            block(S, ch, O + e * (r + 0.1) + UP * (y0 + h), (w, l, 2.2), -b + np.pi / 2, dk, faces="lrfu")
    lathe(
        S,
        ch,
        [
            (6.4, 106.2),
            (7.6, 106.6),
            (7.6, 107.8),
            (4.0, 108),
            (3.5, 108.2),
            (3.5, 117.4),
            (5.2, 117.8),
            (5.2, 118.8),
            (3.7, 119.2),
            (3.4, 121.4),
            (2.0, 122.4),
            (1.3, 127.2),
            (0.5, 128.2),
        ],
        O,
        24,
        st,
    )
    for k in range(16):
        a = (k + 0.5) / 16 * 2 * np.pi
        d = v3(np.cos(a), 0, np.sin(a))
        block(S, ch, O + d * 4.4 + UP * 112.8, (0.62, 9.4, 1.3), -a + np.pi / 2, st, faces="lrf")
        b = k / 16 * 2 * np.pi
        block(S, ch, O + v3(np.cos(b), 0, np.sin(b)) * 3.7 + UP * 112.6, (0.7, 7, 0.5), -b + np.pi / 2, dk, faces="f")
    lathe(S, ch, [(1.25 * np.sin(t), 129.2 - 1.25 * np.cos(t)) for t in np.linspace(0.02, 3.12, 7)], O, 10, lin3("#8a7460"))
    block(S, ch, P(0, 133.2, 0), (0.42, 5.6, 0.42), yaw, dk)
    block(S, ch, P(0, 134.2, 0), (2.9, 0.42, 0.42), yaw, dk)


def church(S, ch, c, k, yaw, rng):
    """One of the other domes: there are nine hundred churches down there."""
    c = np.asarray(c, float)
    st = lin3(rng.choice(["#9b8782", "#a08478", "#a5948f"]))
    ld = lin3(rng.choice(["#73737d", "#7d7476"]))
    h = 17 * k
    f = v3(np.sin(yaw), 0, np.cos(yaw))
    block(S, ch, c + f * 9 * k + UP * h / 2, (17 * k, h, 34 * k), yaw, st)
    roof(S, ch, c + f * 9 * k + UP * h, 17 * k, 34 * k, 4 * k, yaw, lin3("#a06a48"))
    block(S, ch, c + f * 26 * k + UP * (h * 0.62), (19 * k, h * 1.24, 1.6 * k), yaw, st)
    lathe(S, ch, [(6.6 * k, h - 1), (6.6 * k, h + 8 * k), (7.3 * k, h + 8.3 * k), (7.3 * k, h + 9 * k), (6.5 * k, h + 9.2 * k)], c, 12, st)
    lathe(S, ch, [(6.5 * k * np.cos(t), h + 9.2 * k + 7.6 * k * np.sin(t)) for t in np.linspace(0, 1.38, 6)], c, 12, ld)
    lathe(S, ch, [(1.3 * k, h + 16.4 * k), (1.3 * k, h + 20 * k), (1.7 * k, h + 20.2 * k), (0.05, h + 23.4 * k)], c, 6, st)
    for j in range(8):
        a = (j + 0.5) / 8 * 2 * np.pi
        block(
            S,
            ch,
            c + v3(np.cos(a), 0, np.sin(a)) * 6.7 * k + UP * (h + 4.4 * k),
            (1.7 * k, 4.4 * k, 0.8),
            -a + np.pi / 2,
            lin3(DARK),
            faces="f",
        )


def tower(S, ch, c, h, yaw):
    """A bell tower of brick, one floor of arches over the other."""
    b = lin3("#8f6a5c")
    c = np.asarray(c, float)
    block(S, ch, c + UP * h / 2, (5.2, h, 5.2), yaw, b)
    roof(S, ch, c + UP * h, 5.2, 5.2, 2.4, yaw, lin3("#93583c"), over=0.5)
    for y in np.arange(h * 0.42, h - 2, 4.6):
        block(S, ch, c + UP * (y - 0.9), (5.7, 0.5, 5.7), yaw, lin3("#cdb897"), faces="lrfbud")
        for q in range(4):
            a = yaw + q * np.pi / 2
            f, r = v3(np.sin(a), 0, np.cos(a)), v3(np.cos(a), 0, -np.sin(a))
            for s in (-1, 1):
                block(S, ch, c + f * 2.35 + r * s * 1.05 + UP * (y + 1.1), (1.15, 2.6, 0.8), a, lin3("#2c2620"), faces="f")


# ---- the city under the hill ----
def panorama(S, w, base):
    """Roofs as far as the eye goes, with the dome in the middle of the light."""
    from .field import planter

    rng = np.random.default_rng(1506)
    E = v3(*w["eye"])
    lo = base - w["depth"]
    far_ = v3(0, 0, 1)
    road = S.plan.roads[w["road"]]
    ways = [0.12, 0.62, -0.35]
    at = lambda deg, r: v3(E[0] + np.sin(np.radians(deg)) * r, lo, E[2] + np.cos(np.radians(deg)) * r)
    taken = []
    q = w["dome"]
    O = at(q["angle"], q["distance"]) + UP * q.get("lift", 0)
    f = E - O
    dome(S, O, float(np.arctan2(f[0], f[2])) + q.get("turn", 0))
    taken.append(Point(O[0], O[2]).buffer(120))
    for deg, r, k in ((37, 262, 0.8), (20.5, 540, 1.25), (54, 330, 1.2), (4.5, 640, 0.95), (43, 690, 1.6), (72, 420, 1.1), (90, 330, 0.9)):
        c = at(deg, r)
        church(S, f"roofs{int(deg // 40)}", c, k, rng.uniform(0, 6), rng)
        taken.append(Point(c[0], c[2]).buffer(17 * k))
    for deg, r, h in ((26.5, 290, 34), (15.5, 470, 36), (48, 460, 36), (62, 270, 31), (33, 600, 41)):
        c = at(deg, r)
        tower(S, f"roofs{int(deg // 40)}", c, h, rng.uniform(0, 1.5))
        taken.append(Point(c[0], c[2]).buffer(6))
    # houses by rings: the nearer the finer. Nobody can see a street from up here, only that there are streets: old blocks lean on each other,
    # so each house is wider than its place and its roof cuts into the next one, a floor higher or lower
    parks = [(56, 175, 34), (30, 410, 52), (78, 260, 40)]
    parks = [(at(d_, r_), k) for d_, r_, k in parks]
    r = 62.0
    n = 0
    while r < 1120:
        st = 12.6 + r * 0.0175
        cnt = int(np.radians(150) * r / st)
        for i in range(cnt):
            deg = -14 + (i + rng.uniform(0.2, 0.8)) * 150 / cnt
            c = at(deg, r + rng.uniform(-0.35, 0.35) * st)
            if road.project(c[[0, 2]][None])[1][0] < w["from"] + 26 and c[2] < 300:
                continue
            if any(t.contains(Point(c[0], c[2])) for t in taken):
                continue
            green = any(np.hypot(*(c - o)[[0, 2]]) < k for o, k in parks)
            if rng.random() < (0.86 if green else 0.045):
                if r < 640:
                    for _ in range(3 if green else 1):
                        S.parts.place(
                            f"farpine{rng.integers(2)}",
                            pine(int(rng.integers(2))),
                            c + v3(*(rng.uniform(-0.6, 0.6, 3) * st * green)) * [1, 0, 1] + UP * rng.uniform(-1, 3),
                            rng.uniform(0, 6),
                            (rng.uniform(0.8, 1.2), rng.uniform(0.9, 1.45), rng.uniform(0.8, 1.2)),
                            "#ffffff",
                            rng.random(),
                        )
                continue
            zone = int((np.sin(c[0] * 0.008) + np.cos(c[2] * 0.007)) * 1.4 + 1.5) % 3
            yaw = ways[zone] + rng.normal(0, 0.025) + (np.pi / 2 if rng.random() < 0.45 else 0)
            wd, dp = st * rng.uniform(0.98, 1.42), st * rng.uniform(0.74, 1.04)
            h = rng.choice([3, 4, 4, 5, 5, 6]) * 3.3 + rng.uniform(0, 1.8)
            near = r < 430
            ch = f"roofs{max(0, int(deg // 40))}{'f' if r > 480 else ''}"
            col = np.array(
                lin3(rng.choice(["#d8b096", "#cf9c86", "#dcc4b2", "#c48a74", "#dfcec2", "#cda28a", "#c6917a"]), rng.uniform(0.82, 1.04))
            )
            uv = rng.integers(0, 40, 2) * np.array([3.0, 3.15])
            U, W = v3(np.cos(yaw), 0, -np.sin(yaw)), v3(np.sin(yaw), 0, np.cos(yaw))
            on = lambda x, y, z: c + U * x * wd / 2 + W * z * dp / 2 + UP * (h + y)
            block(
                S,
                ch,
                c + UP * h / 2,
                (wd, h, dp),
                yaw,
                (*col, rng.random()),
                mask=(0, ((uv[1] + h) % 32) / 32, 0, 0) if r < 480 else PLAIN,
                faces="lrfb",
                uv0=uv,
            )
            if rng.random() < 0.7:
                tiles = lin3(rng.choice(["#8f6853", "#9c7763", "#7d5a49", "#a4826c", "#927060", "#86604c"]), rng.uniform(0.8, 1.14))
                top = rng.uniform(1.7, 2.9)
                roof(S, ch, c + UP * h, wd, dp, top, yaw, tiles, hip=rng.choice([0, 0.5, 0.5]))
                if near and rng.random() < 0.3:
                    a = on(rng.uniform(-0.4, 0.4), top * 0.5, rng.uniform(-0.3, 0.3))
                    block(S, ch, a + UP * 0.9, (3.6, 3.0, 3.1), yaw, tuple(col))
                    roof(S, ch, a + UP * 2.4, 3.6, 3.1, 0.9, yaw, tiles, over=0.35)  # the little room on top, with the best view of all
            else:
                # a terrace: a parapet, the room of the stairs, the plants somebody carries water to
                block(S, ch, c + UP * (h + 0.4), (wd, 0.8, dp), yaw, tuple(col * 0.96))
                top = 0.8
                block(
                    S,
                    ch,
                    on(rng.uniform(-0.5, 0.5), 2.0, rng.uniform(-0.4, 0.4)),
                    (wd * rng.uniform(0.22, 0.4), 2.7, dp * rng.uniform(0.3, 0.5)),
                    yaw,
                    tuple(col * 0.95),
                )
                for _ in range(rng.integers(2, 7) if near else 0):
                    k, q, t, dye = (
                        rng.uniform(0.7, 1.6),
                        on(rng.uniform(-0.9, 0.9), 0.7, rng.choice([-0.86, 0.86])),
                        rng.uniform(0, 3),
                        lin3(rng.choice(["#59663c", "#66704a", "#4d5a38"])),
                    )
                    if r < 230:
                        v = int(t * 7) % 3
                        S.parts.place(
                            f"planter{v}", planter(v), q, t * 2, (k * 0.95, k * 1.05, k * 0.95), "#ffffff", t / 3, probe=UP * 3.4
                        )  # read over the roof of the stairs: inside it, it is always night
                    else:
                        shrub(S, ch, q, k * 0.62, k * 1.05, t, dye)
            for _ in range(rng.integers(1, 4) if near else 0):
                k = rng.uniform(0.9, 1.9)
                block(
                    S,
                    ch,
                    on(rng.uniform(-0.8, 0.8), top * 0.4 + k / 2, rng.uniform(-0.7, 0.7)),
                    (0.62, k + top * 0.6, 0.62),
                    yaw,
                    lin3(rng.choice(["#a98469", "#c2a98c", "#8f7466"])),
                )
            if r < 210 and rng.random() < 0.6:
                a = on(rng.uniform(-0.7, 0.7), top, rng.uniform(-0.5, 0.5))
                block(S, ch, a + UP * 1.5, (0.05, 3.4, 0.05), yaw, lin3("#6a645e"))
                block(S, ch, a + UP * 2.9, (1.5, 0.035, 0.035), yaw + 0.5, lin3("#6a645e"))
                block(S, ch, a + UP * 2.5, (1.0, 0.035, 0.035), yaw + 0.5, lin3("#6a645e"))
            n += 1
        r += st * 0.9
    # the hills behind, in two tones of air
    for rad, high, tint, sd in ((1180, 30, "#5c6250", 3), (1560, 62, "#6b6d64", 8)):
        g = np.random.default_rng(sd)
        ph = g.uniform(0, 6, 5)
        deg = np.linspace(-24, 146, 86)
        top = np.array(
            [
                lo
                + high
                * (
                    0.62
                    + 0.2 * np.sin(a * 0.055 + ph[0])
                    + 0.13 * np.sin(a * 0.16 + ph[1])
                    + 0.05 * np.sin(a * 0.47 + ph[2])
                    + 0.035 * np.sin(a * 1.3 + ph[3])
                )
                + 14
                for a in deg
            ]
        )
        A = np.array([at(a, rad) for a in deg])
        lowv, topv = A - UP * 14, A.copy()
        topv[:, 1] = top
        k = len(deg)
        i = np.arange(k - 1)
        N = np.tile(unit(E - at(60, rad)) + UP * 0.4, (2 * k, 1))
        F = np.concatenate([np.stack([i, i + k, i + k + 1], 1), np.stack([i, i + k + 1, i + 1], 1)])
        V = np.concatenate([lowv, topv])
        t = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
        F = F if t @ N[0] > 0 else F[:, ::-1]
        S.bag.add(
            "hills",
            "far",
            V,
            N / np.linalg.norm(N[0]),
            F,
            np.stack([np.tile(deg * 20, 2), np.repeat([0, 60], k)], 1),
            (*lin3(tint), 0.4),
            PLAIN,
        )
    return n


def pine(seed):
    from .far import pine as p

    return p(seed)


def build(S, base):
    from . import ruin

    for w in S.plan.d.get("landmarks", []):
        {"aqueduct": ruin.aqueduct, "panorama": panorama}[w["type"]](S, w, base)


def room(plan, r):
    """Ground that belongs to a landmark: nobody built there, or the arches would frame blocks of flats and not the sky."""
    return unary_union([LineString([p for p in w["pts"]]).buffer(r) for w in plan.d.get("landmarks", []) if w["type"] == "aqueduct"])
