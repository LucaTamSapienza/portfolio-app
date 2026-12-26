"""Leaves: hedges, creepers over walls, weeds where asphalt meets plaster. Cards with soft normals, material `leaf`.

Three rules that a gardener knows. A hedge is dark inside and all its leaves are on the skin: so there is a dark body, and
cards only around it. Ivy sits on the wall that is there: so it is grown last, by asking the finished street where its
stones are, one tuft at a time. And whatever is green has something under it: `check` stops everything otherwise."""

import re
import numpy as np
from .mesh import UP, v3, unit
from . import parts as K

# cells of the leaf sheet (4 x 2): what each card shows
CELL = {"hedge": 0, "ivy": 1, "shrub": 2, "weed": 3, "grass": 4, "dry": 5, "flower": 6, "cane": 7}
# the ivy cell holds two pictures: a curtain, and one shoot alone. And some cells are solid in the middle, for the dark inside of a plant: x0, y0, x1, y1
CURTAIN, SHOOT, BODY = (
    (0.0, 0.0, 0.66, 1.0),
    (0.70, 0.0, 1.0, 1.0),
    {
        "hedge": (0.36, 0.34, 0.64, 0.62),
        "ivy": (0.20, 0.14, 0.46, 0.46),
        "shrub": (0.38, 0.36, 0.62, 0.60),
        "flower": (0.38, 0.36, 0.62, 0.60),
    },
)
WHOLE = (0.0, 0.0, 1.0, 1.0)
# how much of its yellow a leaf has lost with the light: under a blue sky after sunset grass is darker than stone, not a lamp. Set by `Green` for the place it grows in.
# It is half as bright as what it grows on, never a hole: pushed to the end every hedge and every tuft was cut out of black paper
DUSK = {"minerva": 0.50, "colosseo": 0.56}
dusk = 0.0


def evening(k):
    """No two sprays of a plant have lost the same: old leaves went first. `k`: any number that belongs to the spray."""
    return min(1.0, dusk * (0.55, 1.0, 1.32)[int(abs(k) * 977) % 3])


def leaves(p, items):
    """items: (centre of the foot, right, up, width, height, cell, picture in the cell, how deep in the shade 0-1, normal or a function of the point)."""
    P, N, F, uv, M = [], [], [], [], []
    for c, r, u, w, h, cell, (x0, y0, x1, y1), deep, look in items:
        b = len(P)
        cx, cy = cell % 4, cell // 4
        flip = r[0] < 0
        late = evening(c[0] + c[1] * 1.7 + c[2] * 2.3 + w)
        for x, y in ((-0.5, 0), (0.5, 0), (0.5, 1), (-0.5, 1)):
            q = c + r * x * w + u * y * h
            t = x + 0.5
            P.append(q)
            N.append(unit(look(q) if callable(look) else look))
            uv.append(((cx + 0.02 + 0.96 * (x0 + (x1 - x0) * (1 - t if flip else t))) / 4, (cy + 0.02 + 0.96 * (y1 + (y0 - y1) * y)) / 2))
            M.append((0.8, y if deep < 0.6 else 0.4, deep, late))
        F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    p.b.add(p.n, "leaf", P, N, F, uv, (1, 1, 1, 0.5), M)


def cards(p, items, n_from=None, deep=0.0):
    """items: (centre, right, up, width, height, cell)."""
    leaves(
        p,
        [
            (
                c,
                r,
                u,
                w,
                h,
                cell,
                WHOLE,
                deep,
                (lambda q: unit(q - n_from) + UP * 0.15) if n_from is not None else unit(np.cross(r, u)) * 0.3 + UP,
            )
            for c, r, u, w, h, cell in items
        ],
    )


def body(p, cell, C, close=True):
    """The dark inside. C: rings of points, one after the other; every face wears the solid middle of its cell."""
    x0, y0, x1, y1 = BODY[cell]
    k, m = C.shape[:2]
    mid = C.mean((0, 1))
    cx, cy = CELL[cell] % 4, CELL[cell] // 4
    P, N, F, uv = [], [], [], []
    for i in range(k - 1):
        for j in range(m if close else m - 1):
            q = [C[i, j], C[i, (j + 1) % m], C[i + 1, (j + 1) % m], C[i + 1, j]]
            b = len(P)
            P += q
            N += [unit(unit(a - mid) + UP * 0.2) for a in q]
            uv += [((cx + x) / 4, (cy + y) / 2) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
            F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    p.b.add(p.n, "leaf", P, N, F, uv, (1, 1, 1, 0.5), (0.8, 0.3, 1.0, dusk))


def turned(n, rng, wild=0.35, spin=0.15):
    """A card that looks along n, more or less: its right and its up."""
    q = unit(n + rng.normal(0, wild, 3))
    r = unit(np.cross(UP, q) + rng.normal(0, spin, 3))
    return r, unit(np.cross(q, r))


def bush(cell, seed, n=46, r=(0.5, 0.5, 0.5), size=0.42):
    def b(p):
        rng = np.random.default_rng(seed)
        it = []
        r_ = np.array(r)
        out = lambda q: unit((q - UP * r[1] * 0.7) / r_) + UP * 0.25
        big = r[0] > 0.3
        if big:
            a = np.linspace(0, 2 * np.pi, 7)[:-1]
            body(
                p,
                cell,
                np.array(
                    [
                        [UP * (r[1] + y * r[1]) + v3(np.cos(t) * r[0], 0, np.sin(t) * r[2]) * w * rng.uniform(0.85, 1.1) for t in a]
                        for y, w in ((-0.95, 0.5), (-0.1, 0.66), (0.62, 0.30))
                    ]
                ),
            )
        for i in range(int(n * (1.15 if big else 1))):
            z = 1 - (i + 0.5) / n * 1.35
            a = i * 2.399963 + seed
            k = np.sqrt(max(0, 1 - z * z))
            d = unit(v3(np.cos(a) * k, z, np.sin(a) * k) + rng.normal(0, 0.12, 3))
            c = d * r_ * rng.uniform(0.66, 1.08) + UP * r[1]
            right, up = turned(d, rng, 0.4, 0.2)
            s = size * rng.uniform(0.6, 1.1) * (0.86 if big else 1)
            it.append((c - up * s / 2, right, up, s, s, CELL[cell], WHOLE, 0.30 * (z < -0.1), out))
        leaves(p, it)

    return b


def clipped(seed, more=False, foot=True, top=True):
    """A metre of hedge, front +z, a unit high: a dark lumpy body, and on its skin the sprays that the shears left, a few that grew after them.
    A tall hedge is one on top of the other, never one that is stretched: `foot` off for the upper, `top` off for the lower.
    `more`: the second half of the leaves, for whoever can afford them."""

    def b(p):
        rng = np.random.default_rng(900 + seed)
        it = []
        wave = lambda x, y: 0.03 * np.sin(6.28 * x + 1.3 * seed) + 0.025 * np.sin(9 * y + 2 * seed)
        look = lambda q: v3(0.25 * q[0], max(-0.1, (q[1] - 0.45) * 1.3) + 0.22, q[2] * 3.2)
        size = 0.36
        if not more:
            S_ = (
                [(-0.06, 0.13), (0.40, 0.175), (0.80, 0.16), (0.90, 0.05)]
                if top
                else [(-0.06, 0.13), (0.40, 0.175), (0.80, 0.165), (1.0, 0.15)]
            )
            C = np.array(
                [[v3(x, y, w + wave(x, y)) for y, w in S_] + [v3(x, y, -w + wave(x, -y)) for y, w in S_[::-1]] for x in (-0.5, 0, 0.5)]
            )
            body(p, "hedge", C, close=False)
        if more and foot:
            for x in (-0.3, 0.02, 0.33):
                x += rng.normal(0, 0.05)
                p.tube(
                    [v3(x, -0.12, 0.17), v3(x + rng.normal(0, 0.06), 0.30, 0.19)],
                    0.012,
                    3,
                    tint=(0.15, 0.12, 0.09),
                    own=0,
                    rough=0.95,
                    grime=0.3,
                )
        # rows of a net, shaken: chance alone leaves holes, and a hole in a hedge is the first thing one sees
        spots = (
            [(x, y, 1) for y in (0.10, 0.32, 0.54, 0.76) for x in (-0.36, -0.12, 0.12, 0.36)]
            + [(x, y, -1) for y in (0.2, 0.5, 0.78) for x in (-0.3, 0.05, 0.38)]
            + (
                [(x, 1.0, z) for z in (-0.5, 0.5) for x in (-0.38, -0.13, 0.12, 0.37)]
                if top
                else [(x, 0.97, 1) for x in (-0.38, -0.13, 0.12, 0.37)] + [(x, 0.98, -1) for x in (-0.2, 0.2)]
            )
        )
        # what one sees through where a branch has died: not the wall, the dark and the bare wood. One piece in two has such a place, each somewhere else
        gap = [(-0.16, 0.60, 0.21), (0.27, 0.70, 0.15), (0.20, 0.36, 0.20), None][seed]
        for i, (x, y, f) in enumerate(spots):
            if (i % 2 == 1) != more or (more and f == -1):
                continue  # behind, half as many: who rides sees the front
            if gap and f == 1 and y < 1.0 and np.hypot(x + (0.12 if int(y * 9) % 2 else 0) - gap[0], (y - gap[1]) * 0.9) < gap[2]:
                rng.normal(size=9)
                continue
            x += (0.12 if int(y * 9) % 2 else 0) + rng.normal(0, 0.035)
            lid = y == 1.0
            s = size * rng.uniform(0.82, 1.22)
            if lid:
                c, n = (
                    v3(x, 0.90 + 0.085 * np.sin(x * 7.1 + seed * 1.9) + rng.normal(0, 0.045), f * 0.28),
                    v3(0, 1, f * 0.7),
                )  # nobody holds shears level for ten metres
            else:
                y += rng.normal(0, 0.03)
                c, n = v3(x, y, f * (0.235 - 0.05 * max(0, y - 0.6)) + wave(x, y)), v3(0, 0.22, f)
            r, u = turned(n, rng, 0.30, 0.28)
            it.append((c - u * s / 2, r * rng.choice([-1, 1]), u, s, s, CELL["hedge"], WHOLE, float(np.clip(0.38 - y, 0, 0.4)), look))
        if gap and more:
            for _ in range(11):
                a_ = v3(gap[0] + rng.normal(0, 0.07), gap[1] - 0.22 + rng.normal(0, 0.05), 0.17)
                b_ = v3(gap[0] + rng.normal(0, 0.17), gap[1] + rng.uniform(0.02, 0.26), rng.uniform(0.20, 0.27))
                p.tube(
                    [a_, (a_ + b_) / 2 + v3(rng.normal(0, 0.025), 0, 0.015), b_],
                    rng.uniform(0.0035, 0.0075),
                    3,
                    tint=(0.27, 0.215, 0.155),
                    own=0,
                    rough=0.95,
                    grime=0.2,
                )
        for _ in range(4 if top and more else 0):  # what grew since June
            x = rng.uniform(-0.42, 0.42)
            r = unit(v3(1, 0, rng.normal(0, 0.7)))
            u = unit(v3(rng.normal(0, 0.3), 1, rng.normal(0, 0.3)))
            h = rng.uniform(0.20, 0.42)
            it.append((v3(x, 0.80, rng.uniform(-0.12, 0.12)), r, u, h * 0.8, h * rng.uniform(1.0, 1.25), CELL["hedge"], WHOLE, 0.0, look))
        leaves(p, it)

    return b


def blade(P, N, F, uv, M, c, n, along, w, l, cell, rng, deep=0.0, ivy=False):
    """One leaf with an outline of its own, folded along its rib. It wears the solid middle of the sheet, so nothing of it is ever cut by a pixel."""
    n = unit(n)
    a = unit(along - n * (n @ along))
    b = np.cross(n, a)
    x0, y0, x1, y1 = BODY[cell]
    cx, cy = CELL[cell] % 4, CELL[cell] // 4
    u0, v0 = x0 + (x1 - x0 - 0.05) * rng.random(), y0 + (y1 - y0 - 0.05) * rng.random()
    i = len(P)
    up = w * 0.22
    bright = rng.uniform(0.35, 1.25)
    late = evening(rng.random())
    if ivy:
        R = [(0, 0), (-0.06, 0.5), (0.36, 0.42), (0.45, 0.20), (1, 0), (0.45, -0.20), (0.36, -0.42), (-0.06, -0.5)]
        T = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 6), (0, 6, 7)]
    else:
        R = [(0, 0), (0.32, 0.5), (0.72, 0.34), (1, 0), (0.72, -0.34), (0.32, -0.5)]
        T = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
    for x, y in R:
        P.append(c + a * x * l + b * y * w + n * (abs(y) * up * 2 - x * x * l * 0.16))
        N.append(unit(n + b * y * 0.7 + a * x * 0.15))
        uv.append(((cx + u0 + 0.05 * x) / 4, (cy + v0 + 0.05 * (y + 0.5)) / 2))
        M.append((0.8, bright * (0.8 + 0.25 * x), deep, late))
    F += [tuple(i + k for k in t) for t in T]


def fringe(seed, end=False, foot=True, top=True):
    """What an eye two metres away needs to believe in a hedge: a skin of single leaves that stick out of it, each its own way, and among them the holes.
    `end`: the short side of a hedge, where the shears never go: twigs a hand or two long come out of it, leaves all along them. It looks towards +x."""

    def b(p):
        rng = np.random.default_rng(1300 + seed + 50 * end)
        P, N, F, uv, M = [], [], [], [], []
        put = lambda c, n, d, k=1.0: blade(
            P, N, F, uv, M, c, n, d, 0.024 * k * rng.uniform(0.8, 1.3), 0.046 * k * rng.uniform(0.75, 1.3), "hedge", rng
        )
        hi = 0.97 if top else 1.02
        if not end:
            for i in range(80):  # in handfuls on their shoots, not one here and one there
                if i % 5 == 0:
                    x, y, roof = rng.uniform(-0.5, 0.5), rng.uniform(0, hi), top and rng.random() < 0.24
                    s_ = unit(
                        v3(rng.normal(0, 0.8), rng.uniform(0.2, 1.2), 1.1 if not roof else rng.normal(0, 0.6)) + (UP * 1.2 if roof else 0)
                    )
                    q = v3(x, 0.93, rng.uniform(-0.22, 0.24)) if roof else v3(x, y, 0.235 - 0.05 * max(0, y - 0.6))
                    reach = rng.uniform(0.05, 0.15)
                t = (i % 5) / 4
                e = i * 2.4
                c = q + s_ * reach * t
                o = unit(v3(np.cos(e), np.sin(e), 0.3))
                put(c, unit(v3(0, 0.7, 0.7) + rng.normal(0, 0.45, 3)), unit(s_ * 0.7 + o), 1.32 - 0.4 * t)
        else:
            body(
                p,
                "hedge",
                np.array(
                    [
                        [v3(0.02 + x, y, z * w) for z, w in ((-1, 0.13), (-0.4, 0.17), (0.4, 0.17), (1, 0.13))]
                        for x, y in ((0, -0.06), (0.05, 0.4), (0.03, hi - 0.1))
                    ]
                ),
                close=False,
            )
            for _ in range(16):
                y, z = rng.uniform(0.02, hi), rng.uniform(-0.2, 0.2)
                s_ = unit(v3(1, rng.normal(0.25, 0.4), rng.normal(0, 0.55) + z * 1.5))
                l = rng.uniform(0.10, 0.23)
                q = v3(0.02, y, z)
                k = q + s_ * l + UP * rng.normal(0, 0.02)
                p.tube([q, (q + k) / 2 + UP * 0.008, k], 0.0022, 3, tint=(0.22, 0.18, 0.12), own=0, rough=0.95, grime=0.2)
                for j in range(7):
                    t = 0.14 + 0.86 * j / 6
                    e = j * 2.4 + y * 20
                    c = q + (k - q) * t
                    o = unit(np.cross(s_, v3(np.cos(e), np.sin(e), 0.4)))
                    put(c, unit(v3(0.5, 0.7, 0) + rng.normal(0, 0.5, 3)), unit(s_ * 0.6 + o), 2.0 - 0.8 * t)
        p.b.add(p.n, "leaf", P, N, F, uv, (1, 1, 1, 0.5), M)

    return b


def ivyskin(seed):
    """A few real leaves over a hand of curtain: they stand off the wall by two fingers, one over the other like tiles."""

    def b(p):
        rng = np.random.default_rng(1500 + seed)
        P, N, F, uv, M = [], [], [], [], []
        for i in range(15):
            x, y = rng.uniform(-0.21, 0.21), rng.uniform(-0.40, 0.05)
            k = rng.uniform(0.55, 1.25)
            blade(
                P,
                N,
                F,
                uv,
                M,
                v3(x, y, 0.085 + 0.035 * rng.random()),
                v3(rng.normal(0, 0.35), rng.uniform(0.1, 0.8), 1),
                v3(rng.normal(0, 0.5), -1, 0.15),
                0.062 * k,
                0.062 * k,
                "ivy",
                rng,
                0.0,
                True,
            )
        p.b.add(p.n, "leaf", P, N, F, uv, (1, 1, 1, 0.5), M)

    return b


def tuft(cell, seed, n=5, w=0.35, h=0.3):
    def b(p):
        rng = np.random.default_rng(seed)
        a0 = rng.uniform(0, 3)
        cards(
            p,
            [
                (
                    v3(rng.normal(0, 0.05), -0.02, rng.normal(0, 0.05)),
                    v3(np.cos(a0 + k * np.pi / n), 0, np.sin(a0 + k * np.pi / n)),
                    unit(v3(rng.normal(0, 0.2), 1, rng.normal(0, 0.2))),
                    w * rng.uniform(0.7, 1.2),
                    h * rng.uniform(0.7, 1.2),
                    CELL[cell],
                )
                for k in range(n)
            ],
            deep=0.30 if dusk and cell in ("dry", "weed") else 0.0,
        )  # straw at midnight under a street lamp: pale by nature, it would be the brightest thing on the pavement
        # a plant is dark where it leaves the ground, and stands in what it has dropped: without this it hovers
        a0 = rng.uniform(0, 3)
        leaves(
            p,
            [
                (
                    v3(-np.sin(a), 0, np.cos(a)) * -w * 0.36 + UP * 0.012,
                    v3(np.cos(a), 0, np.sin(a)),
                    v3(-np.sin(a), 0.02, np.cos(a)),
                    w * 0.95,
                    w * 0.74,
                    CELL["dry"],
                    WHOLE,
                    0.92,
                    UP,
                )
                for a in (a0,)
            ],
        )

    return b


def turf(cell, seed):
    """Grass that is mown now and then, on ground that is green by itself: a few low blades and no mat under them. With the mat of a tuft each of them was a leaf on a pond."""

    def b(p):
        rng = np.random.default_rng(860 + seed)
        a0 = rng.uniform(0, 3)
        cards(
            p,
            [
                (
                    v3(rng.normal(0, 0.13), -0.02, rng.normal(0, 0.13)),
                    v3(np.cos(a0 + k * 1.05), 0, np.sin(a0 + k * 1.05)),
                    unit(v3(rng.normal(0, 0.3), 1, rng.normal(0, 0.3))),
                    0.42 * rng.uniform(0.6, 1.2),
                    0.30 * rng.uniform(0.5, 1.25),
                    CELL[cell],
                )
                for k in range(3)
            ],
            deep=0.12,
        )

    return b


def wisp(seed):
    """Dry grass as it is by a road in Rome: five to eight blades from one root, each bent its own way, and the ground seen between them. No picture of a tuft: blades, and nothing where there is no blade."""

    def b(p):
        rng = np.random.default_rng(2600 + seed)
        P, N, F, uv, M = [], [], [], [], []
        for i in range(int(rng.integers(5, 9))):
            a = i * 2.4 + rng.normal(0, 0.5)
            d = v3(np.cos(a), 0, np.sin(a))
            side = v3(-d[2], 0, d[0])
            l, lean, w = rng.uniform(0.45, 1.0), rng.uniform(0.15, 0.85), rng.uniform(0.013, 0.024)
            o = v3(*(rng.normal(0, 0.05, 3) * (1, 0, 1)))
            cell = CELL["weed"]
            k = len(P)
            bright, late = rng.uniform(0.65, 1.0), evening(rng.random())
            u0, v0 = 0.53 + rng.uniform(0, 0.05), 0.72 + rng.uniform(0, 0.05)
            for j, t in enumerate((0, 0.4, 0.75, 1.0)):  # up, over, and the point hangs
                q = o + d * l * lean * t**1.8 + UP * (l * t * (1 - 0.28 * lean * t) - 0.03)
                r = w * (1 - t) ** 0.6 * 0.5 if j < 3 else 0
                for sg in (-1, 1) if j < 3 else (0,):
                    P.append(q + side * r * sg)
                    N.append(unit(UP * 1.1 + d * (0.2 - 0.8 * t) + side * sg * 0.4))
                    uv.append((((cell % 4) + u0 + 0.03 * sg) / 4, (cell // 4 + v0 + 0.04 * t) / 2))
                    M.append((0.8, bright * (0.45 + 0.55 * t), 0.12 * (1 - t), late))
            F += [(k, k + 1, k + 3), (k, k + 3, k + 2), (k + 2, k + 3, k + 5), (k + 2, k + 5, k + 4), (k + 4, k + 5, k + 6)]
        p.b.add(p.n, "leaf", P, N, F, uv, (1, 1, 1, 0.5), M)

    return b


def joint(cell, seed, w=0.34, h=0.27):
    """What comes up where the wall meets the ground: a fan in front of the wall (z = 0) and nothing behind it. It leans out, away from the plaster that shades it."""

    def b(p):
        rng = np.random.default_rng(seed)
        it = []
        for a in np.array((-0.95, -0.42, 0.06, 0.50, 1.02)) + rng.normal(0, 0.09, 5):
            r = v3(np.cos(a), 0, np.sin(a)) * rng.choice([-1, 1])
            w_ = w * rng.uniform(0.65, 1.1)
            u = unit(v3(rng.normal(0, 0.16), 1, rng.uniform(0.10, 0.42)))
            it.append(
                (
                    v3(rng.normal(0, 0.05), -0.02, 0.012 + abs(np.sin(a)) * w_ / 2 + rng.uniform(0, 0.02)),
                    r,
                    u,
                    w_,
                    h * rng.uniform(0.55, 1.2),
                    CELL[cell],
                    WHOLE,
                    0.30 if dusk and cell in ("dry", "weed") else 0.0,
                    unit(v3(0, 1, 0.45)),
                )
            )
        it.append((v3(0, 0.012, w * 0.60), v3(1, 0, 0), v3(0, 0.02, -1), w * 0.95, w * 0.55, CELL["dry"], WHOLE, 0.80, UP))
        leaves(p, it)

    return b


# ---- ivy: four small things that cling, and a gardener that puts them where the stones are. All of them hang from their origin, wall behind at z = 0 ----
def hoop(hit=False):
    """Two feet in the ground and a bow between them, knee high: what keeps cars off every flower bed of Rome."""

    def b(p):
        T = dict(tint=(0.055, 0.115, 0.075), own=0, rough=0.5, grime=0.8)
        a = np.linspace(0, np.pi, 9)
        lean = 0.16 if hit else 0.0
        p.tube(
            [
                v3(-0.30, -0.12, 0),
                *[
                    v3(-0.30 * np.cos(t), 0.24 + 0.20 * np.sin(t), lean * (0.5 + 0.5 * np.sin(t)) * (1.6 if np.cos(t) > 0 else 0.7))
                    for t in a
                ],
                v3(0.30, -0.12, 0),
            ],
            0.013,
            6,
            **T,
        )

    return b


def mat(seed):
    """What lies on a coping: leaves that look at the sky, one over the other, nothing seen through them."""

    def b(p):
        rng = np.random.default_rng(700 + seed)
        it = [(v3(0, 0.012, 0.13), v3(1, 0, 0), v3(0, 0.10, -1), 0.30, 0.26, 1, BODY["ivy"], 1.0, UP)]
        for k in range(4):
            a = k * 1.57 + rng.normal(0, 0.4)
            d = v3(np.cos(a), 0, np.sin(a))
            u = unit(d * -0.8 + UP * rng.uniform(0.45, 0.95))
            r = unit(np.cross(UP, d) + rng.normal(0, 0.15, 3))
            w = rng.uniform(0.24, 0.32)
            it.append((d * rng.uniform(0.10, 0.15) + UP * 0.002, r, u, w, w * 1.05, 1, CURTAIN, 0.1, UP + d * 0.5))
        leaves(p, it)

    return b


def cling(seed):
    """A hand of curtain, thick: dark against the wall, leaves like tiles over it."""

    def b(p):
        rng = np.random.default_rng(720 + seed)
        it = [(v3(0, -0.30, 0.010), v3(1, 0, 0), UP, 0.22, 0.30, 1, BODY["ivy"], 1.0, v3(0, 0.2, 1))]
        it.append(
            (v3(0.025, -0.50, 0.016), v3(1, 0, 0), UP, 0.42, 0.52, 1, CURTAIN, 1.0, v3(0, 0.2, 1))
        )  # its shadow, a little lower than itself: no light map has room for a leaf
        for x, y, z in ((-0.05, 0.05, 0.045), (0.06, 0.01, 0.060), (0, -0.05, 0.080)):
            t = rng.normal(0, 0.22)
            r = unit(v3(np.cos(t), np.sin(t), rng.normal(0, 0.25))) * rng.choice([-1, 1])
            u = unit(v3(-np.sin(t), np.cos(t), -0.16))
            u = u if u[1] > 0 else -u
            w = rng.uniform(0.26, 0.33)
            h = w * rng.uniform(1.25, 1.5)
            it.append((v3(x, y, z) - u * h, r, u, w, h, 1, CURTAIN, 0.0, v3(rng.normal(0, 0.3), 0.45, 1)))
        leaves(p, it)

    return b


def strand(seed):
    """A shoot on its own: the stem with a leaf on each side, two of them that do not agree on the way."""

    def b(p):
        rng = np.random.default_rng(740 + seed)
        it = []
        for z, a in ((0.018, rng.normal(0, 0.12)), (0.035, rng.normal(0, 0.3))):
            r = unit(v3(np.cos(a), np.sin(a), rng.normal(0, 0.3))) * rng.choice([-1, 1])
            u = unit(v3(-np.sin(a), 1, -0.05))
            h = rng.uniform(0.34, 0.42)
            it.append((v3(0, 0.02, z) - u * h, r, u, h * 0.30, h, 1, SHOOT, 0.0, v3(0, 0.4, 1)))
        leaves(p, it)

    return b


def riser(seed):
    """What has reached the top and found nothing more to hold on to: shoots that stand up from the coping, bow under their own leaves and look for the next wall. A plant that ends in a straight line is a wig."""

    def b(p):
        rng = np.random.default_rng(760 + seed)
        it = []
        x0, y0, x1, y1 = SHOOT
        for k in range(3):
            a, out = rng.normal(0, 0.55), rng.uniform(-0.35, 0.75)
            u = unit(v3(np.sin(a), 1.0, out))
            r = unit(np.cross(u, v3(rng.normal(0, 0.5), 0.1, 1)))
            h = rng.uniform(0.17, 0.36)
            o = v3((k - 1) * 0.07 + rng.normal(0, 0.02), -0.02, rng.uniform(-0.03, 0.05))
            it.append((o, r, u, h * 0.42, h, 1, (x0, y1, x1, y0), 0.0, v3(0, 0.6, 1)))
            if rng.random() < 0.6:
                v = unit(u * v3(1.4, 0.25, 1.2) + v3(rng.normal(0, 0.4), 0, 0.25))
                l = h * rng.uniform(0.5, 0.9)
                it.append((o + u * h * 0.86, unit(np.cross(v, v3(0, 0.4, 1))), v, l * 0.44, l, 1, (x0, y1, x1, y0), 0.0, v3(0, 0.8, 0.6)))
        c = v3(rng.normal(0, 0.04), -0.03, 0.0)
        q = rng.uniform(0.13, 0.22)
        it.append(
            (
                c,
                unit(v3(1, rng.normal(0, 0.2), 0)),
                unit(v3(rng.normal(0, 0.3), 1, 0.25)),
                q * 1.5,
                q,
                1,
                (CURTAIN[0], CURTAIN[3], CURTAIN[2], CURTAIN[1]),
                0.05,
                v3(0, 0.7, 0.8),
            )
        )
        leaves(p, it)

    return b


CLING = {"m": mat, "c": cling, "s": strand, "r": riser}


def hanging(seed, w=1.3):
    """All of it in one piece, for a rock face where nobody can count on a coping: a cushion, and three falls of different length."""

    def b(p):
        rng = np.random.default_rng(seed)
        it = []
        for _ in range(9):
            x = rng.normal(0, w * 0.20)
            d = unit(v3(rng.normal(0, 0.6), 0.8, rng.uniform(0.1, 1)))
            r, u = turned(d, rng, 0.2, 0.3)
            q = rng.uniform(0.26, 0.36)
            it.append(
                (
                    v3(x, 0.02 + 0.10 * np.exp(-((x / w * 3) ** 2)) * rng.random(), rng.uniform(-0.08, 0.16)) - u * q * 0.5,
                    r,
                    u,
                    q,
                    q * 1.2,
                    1,
                    CURTAIN,
                    0.0,
                    d + UP * 0.4,
                )
            )
        for l in rng.permutation([0.30, 0.55, 0.95])[:3] * rng.uniform(0.8, 1.25, 3):
            x, y, a, n = rng.uniform(-w * 0.32, w * 0.32), 0.06, rng.normal(0, 0.2), max(1, int(l / 0.22))
            it.append(
                (v3(x + np.sin(a) * l * 0.4, y - l * 0.75, 0.135), v3(1, 0, 0), UP, 0.16, l * 0.7, 1, BODY["ivy"], 1.0, v3(0, 0.2, 1))
            )
            for i in range(n + 1):
                thin = i == n
                q = (0.30 if not thin else 0.15) * (1 - 0.35 * i / n)
                h = q * (1.4 if not thin else 2.8)
                t = a + rng.normal(0, 0.15)
                u = unit(v3(-np.sin(t), np.cos(t), -0.12))
                it.append(
                    (
                        v3(x, y, 0.155 + 0.02 * (i % 2)) - u * h,
                        unit(np.cross(u, v3(0, 0, 1))) * rng.choice([-1, 1]),
                        u,
                        q,
                        h,
                        1,
                        SHOOT if thin else CURTAIN,
                        0.0,
                        v3(0, 0.4, 1),
                    )
                )
                x += np.sin(a) * 0.22
                y -= 0.22
                a += rng.normal(0, 0.2)
        leaves(p, it)

    return b


class Solid:
    """The finished street as somebody who feels his way with a stick knows it: where does this straight line meet a stone?"""

    SOFT = ("leaf", "net", "decal", "glass", "water", "far")

    def __init__(s, bag, size=2.0):
        T, M = [], []
        s.names = []
        for (c, m), D in bag.merged():
            if m in s.SOFT or c == "cables":
                continue
            s.names.append(m)
            T.append(D[0][D[2]])
            M.append(np.full(len(D[2]), len(s.names) - 1))
        s.t, s.m, s.size = np.concatenate(T), np.concatenate(M), size
        lo, hi = (np.floor(f(1)[:, [0, 2]] / size).astype(int) for f in (s.t.min, s.t.max))
        n = np.prod(hi - lo + 1, 1)
        s.big = np.flatnonzero(n > 400)
        s.cells = {}
        for i in np.flatnonzero(n <= 400):
            for x in range(lo[i, 0], hi[i, 0] + 1):
                for z in range(lo[i, 1], hi[i, 1] + 1):
                    s.cells.setdefault((x, z), []).append(i)
        s.cells = {k: np.array(v) for k, v in s.cells.items()}

    def cast(s, o, d, far):
        """(how far, what) along the line, or None."""
        o, d = np.asarray(o, float), np.asarray(d, float)
        e = o + d * far
        a, b = np.floor(np.minimum(o, e)[[0, 2]] / s.size).astype(int), np.floor(np.maximum(o, e)[[0, 2]] / s.size).astype(int)
        I = np.concatenate(
            [s.big] + [s.cells[k] for k in ((x, z) for x in range(a[0], b[0] + 1) for z in range(a[1], b[1] + 1)) if k in s.cells]
        ).astype(int)
        T = s.t[I]
        A, U, V = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        h = np.cross(d, V)
        det = (U * h).sum(1)
        ok = abs(det) > 1e-12
        det = np.where(ok, det, 1)
        w = o - A
        u = (w * h).sum(1) / det
        q = np.cross(w, U)
        v = q @ d / det
        t = (V * q).sum(1) / det
        ok &= (u > -1e-4) & (v > -1e-4) & (u + v < 1.0002) & (t > 0) & (t < far)
        if not ok.any():
            return None
        i = np.flatnonzero(ok)[t[ok].argmin()]
        return float(t[i]), s.names[s.m[I[i]]]

    def under(s, q, up=0.6, down=1.2):
        """Height and matter of whatever is underfoot at q."""
        h = s.cast(np.asarray(q, float) + UP * up, -UP, up + down)
        return None if h is None else (q[1] + up - h[0], h[1])


class Upright:
    """The same street for whoever grows in it: only what stands up, cut at the height of an ankle. How near is the nearest stone, and which way does it look?"""

    def __init__(s, solid):
        t = solid.t
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        l = np.linalg.norm(n, axis=1) + 1e-12
        k = np.abs(n[:, 1]) / l < 0.5
        s.t, n = t[k], n[k]
        s.n = n[:, [0, 2]] / (np.linalg.norm(n[:, [0, 2]], axis=1)[:, None] + 1e-12)
        s.cells = {}
        lo, hi = np.floor(s.t.min(1)[:, [0, 2]]).astype(int), np.floor(s.t.max(1)[:, [0, 2]]).astype(int)
        for i in range(len(s.t)):
            for x in range(lo[i, 0], hi[i, 0] + 1):
                for z in range(lo[i, 1], hi[i, 1] + 1):
                    s.cells.setdefault((x, z), []).append(i)

    def cut(s, q, far, up):
        """Every stretch of wall within `far` of q, `up` over the ground: its two ends and where it looks."""
        a, b = np.floor(q[[0, 2]] - far).astype(int), np.floor(q[[0, 2]] + far).astype(int)
        I = np.array([i for x in range(a[0], b[0] + 1) for z in range(a[1], b[1] + 1) for i in s.cells.get((x, z), ())], int)
        if not len(I):
            return None
        I = np.unique(I)
        T, y = s.t[I], q[1] + up
        d = T[..., 1] - y
        k = (d.min(1) < 0) & (d.max(1) >= 0)
        if not k.any():
            return None
        I, T, d = I[k], T[k], d[k]
        E = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            c = (d[:, i] < 0) != (d[:, j] < 0)
            t = np.where(c, d[:, i] / np.where(c, d[:, i] - d[:, j], 1), 0)[:, None]
            E.append((c, (T[:, i] + (T[:, j] - T[:, i]) * t)[:, [0, 2]]))
        first = np.where(E[0][0][:, None], E[0][1], E[1][1])
        last = np.where(E[2][0][:, None], E[2][1], E[1][1])
        return first, last, s.n[I]

    def near(s, q, far, up=0.10, but=None):
        """(how far, the point, the way that wall looks) or None. `but`: not the walls that look this way."""
        c = s.cut(q, far, up)
        if c is None:
            return None
        A, B, N = c
        if but is not None:
            k = N @ but < 0.7
            A, B, N = A[k], B[k], N[k]
        if not len(A):
            return None
        o = q[[0, 2]]
        d = B - A
        t = np.clip(((o - A) * d).sum(1) / ((d * d).sum(1) + 1e-12), 0, 1)[:, None]
        P = A + d * t
        l = np.linalg.norm(P - o, axis=1)
        i = l.argmin()
        return None if l[i] > far else (float(l[i]), P[i], N[i])

    def crosses(s, q, w, up=0.10):
        """Is there a stone between here and there?"""
        a, b = q[[0, 2]], w[[0, 2]]
        c = s.cut((q + w) / 2 * v3(1, 0, 1) + UP * q[1], float(np.linalg.norm(b - a)) / 2 + 0.02, up)
        if c is None:
            return False
        A, B, _ = c
        X = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
        return bool(((X(b - a, A - a) * X(b - a, B - a) < 0) & (X(B - A, a - A) * X(B - A, b - A) < 0)).any())


PAVED = {"sidewalk", "asphalt", "sampietrini", "slab", "course", "paving", "cement", "kerb", "sill"}
ROOTED = re.compile(r"(weed|grass|dry|tall|straw|bramble|hedge\dl?$)")
# what a tree lets fall: quarter of the sheet, see S.lay
DROPS = {"pine": "pine", "cypress": "pine", "tree_plane": "plane", "lemon": "crumbs", "oleander": "robinia"}


class Green:
    def __init__(s, S):
        global dusk
        dusk = DUSK.get(S.plan.name, 0.0)
        s.S, s.rng, s.runs, s.nth, s.tips = S, np.random.default_rng(77), [], 0, []

    def close(s, q, most=5.5):
        """Whether whoever rides past ever comes near enough to tell one leaf from another."""
        return any(abs(r.project(q[None][:, [0, 2]])[1][0]) < r.width / 2 + most for r in s.S.plan.roads.values())

    def hedge(s, O, U, l, top, h, g, rng, on=(False, False)):
        """`on`: at which end the next piece of the same hedge begins. There it neither stops nor shows its twigs, or there is a slit every three metres with the sun in it."""
        dice = max(1, round(max(l - 0.44, 0.3) / 0.8))
        # twigs stick out by a forearm: at the end of the wall there is no twig hanging in the air. Where the wall only bends, the hedge goes on
        bends = np.array([p for w in s.S.plan.d["walls"] for p in w["pts"][1:-1]] or [(9e9, 9e9)], float)
        goes = lambda q: np.hypot(*(bends - q[[0, 2]]).T).min() < 0.62
        a, b = (-0.04 if k or goes(q) else 0.22 for k, q in zip(on, (O, O + U * l)))
        O, l = O + U * a, max(l - a - b, 0.3)
        n = max(1, round(l / 0.9))
        mine = np.random.default_rng(int(abs(O[0] * 911 + O[2] * 357)) + 7)
        yaw = float(np.arctan2(-U[2], U[0]))
        N = unit(np.cross(U, UP))
        m_ = (O + U * l / 2)[[0, 2]]
        r_ = min(s.S.plan.roads.values(), key=lambda r: abs(r.project(m_[None])[1][0]))
        c_ = r_.at(r_.project(m_[None])[0][0])[0] - m_
        N = N if N[0] * c_[0] + N[2] * c_[1] > 0 else -N
        high = h + top - g
        bare = top - g < 0.1  # on open ground one sees where it stands
        for i in range(dice):  # the houses behind are drawn with the same dice: what a hedge does not use it still throws
            rng.normal()
            [(rng.integers(3), rng.uniform(), rng.integers(2), rng.random()) for _ in range(2)]
            if bare and i % 2:
                rng.uniform(), rng.uniform()
        for i in range(n):
            at = O + U * ((i + 0.5) * l / n + mine.normal(0, 0.02))
            y = float(s.S.plan.y(*at[[0, 2]]))
            k = int(mine.integers(4))
            sc = (
                l / n / 1.0 * 1.07 * mine.choice([-1, 1]),
                high * (1 + 0.075 * np.sin(at[0] * 1.3 + at[2] * 0.9) + 0.045 * np.sin(at[0] * 2.9 - at[2] * 2.3) + mine.normal(0, 0.03)),
                1.0 + 0.12 * np.sin(at[0] * 0.7 + at[2] * 1.1),
            )
            luck = mine.random()
            tiers = max(1, round(sc[1] / 1.02))
            step = sc[1] / tiers
            for t in range(tiers):
                kind = "" if tiers == 1 else "l" if t == 0 else "t" if t == tiers - 1 else "m"
                k_ = (k + t) % 4
                o = at + UP * (y + step * t)
                light = UP * step * 0.7 + N * 0.95
                s.close(o) and s.S.parts.place(
                    f"skin_hedge{k_}{kind}",
                    fringe(k_, False, kind in ("", "l"), kind in ("", "t")),
                    o,
                    float(np.arctan2(N[0], N[2])),
                    (abs(sc[0]), step, sc[2]),
                    "#ffffff",
                    luck,
                    probe=light,
                )
                for w_, tip in ((-1, i == 0 and a > 0), (1, i == n - 1 and b > 0)):
                    if tip:
                        e_ = U * w_
                        s.tips.append(
                            (
                                O + U * (l if w_ > 0 else 0) - e_ * 0.05 + UP * (y + step * t),
                                (f"hedge{k_}{kind or 'w'}end", fringe(k_, True, kind in ("", "l"), kind in ("", "t"))),
                                (float(np.arctan2(-e_[2], e_[0])), (1, step, sc[2]), "#ffffff", luck),
                                light,
                            )
                        )
                for more in (False, True):
                    s.S.parts.place(
                        f"hedge{k_}{kind}{'x' if more else ''}",
                        clipped(k_, more, kind in ("", "l"), kind in ("", "t")),
                        o,
                        yaw,
                        (sc[0], step, sc[2]),
                        "#ffffff",
                        luck,
                        probe=UP * step * 0.7 + N * 0.95,
                    )  # light is asked for well in front of the leaves, on the side of the road: in among them, or in the tall grass behind, it is what other leaves let through, and that is orange
            if bare and i % 2:
                s.S.lay(
                    4, *(at + unit(np.cross(U, UP)) * mine.uniform(-0.35, 0.35))[[0, 2]], mine.uniform(0, 6), 1.1, 0.9
                )  # what it dropped last autumn

    def over(s, O, U, N, l, top, rng, many=0.8):
        """Somebody's garden comes over the wall. Only where is written down here: it grows in `grow`, when the wall is there to be climbed."""
        x = rng.uniform(0.2, 1.1)
        go = False
        while x < l:
            rng.integers(5)
            if rng.random() < many * 0.85:
                rng.normal(), rng.choice([-1, 1]), rng.uniform(), rng.uniform(), rng.random()
                go = True
            x += 1.25
        if go:
            s.runs.append((np.asarray(O, float), unit(U), unit(N), float(l), float(top)))

    def grow(s, solid):
        """Runs that touch become one wall, and on every wall ivy is thick in a few places and nowhere else."""
        S, left = s.S, 0
        for O, U, N, l, top in s.runs:
            rng = np.random.default_rng(int(abs(O[0] * 1327 + O[2] * 739 + O[1] * 31)) + 5)
            form = ("curtain", "corner", "fringe", "falls", "climber", "curtain", "fringe")[s.nth % 7]
            s.nth += 1
            at = lambda x, y, z: v3(O[0], 0, O[2]) + U * x + N * z + UP * y
            if rng.random() < 0.22:
                continue
            a = min(rng.uniform(0.45, 1.1) + 1.3 * rng.random() ** 3, l * 0.5)
            c = rng.uniform(a * 0.8, max(a * 0.81, l - a * 0.8))
            lip = {}
            if (
                form == "climber"
            ):  # what climbs from the ground does it beside the writing, not in front of it: the nearest free place on the same wall
                free = [
                    x
                    for x in np.arange(a * 0.8, max(a * 0.81, l - a * 0.8), 0.1)
                    if not any(s.hides(at(x + k * a, 1.5, 0.1)) for k in (-1, -0.5, 0, 0.5, 1))
                ]
                c = min(free, key=lambda x: abs(x - c)) if free else c

            def edge(x):
                """Height of the coping at x, and how far out it comes."""
                k = round(x, 2)
                if k not in lip:
                    h = solid.cast(at(x, top + 1.7, 0), -UP, 3.4)
                    lip[k] = None
                    if (
                        h and abs(h[0] - 1.7) < 0.95
                    ):  # what lies a metre under the coping is not the coping: on the stones of an arch a run of ivy closed into a ball
                        y = top + 1.7 - h[0]
                        on = lambda z: (lambda q: bool(q) and abs(q[0] - 0.5) < 0.09)(solid.cast(at(x, y + 0.5, z), -UP, 0.8))
                        z0, z1 = 0.0, 0.75
                        for _ in range(6):
                            m = (z0 + z1) / 2
                            z0, z1 = (m, z1) if on(m) else (z0, m)
                        if z1 < 0.74:
                            lip[k] = (y, z0)
                return lip[k]

            def face(x, y, z):
                """The wall behind a point, or nothing."""
                h = solid.cast(at(x, y, z + 0.30), -N, 0.75)
                return None if h is None or h[1] in ("land", "dirt") else z + 0.30 - h[0]

            def put(kind, x, y, z, k):
                nonlocal left
                v = int(rng.integers(4))
                q = at(x, y, z)
                k = k * ((0.74, 1.0, 1.0, 1.24)[int(rng.integers(4))] if kind in "cs" else 1.0)
                if not s.clings(solid, kind, q, N, k) or s.hides(q, k):
                    return
                S.parts.place(
                    f"creeper{kind}{v}",
                    CLING[kind](v),
                    q,
                    float(np.arctan2(N[0], N[2])),
                    (k * rng.uniform(0.9, 1.12), k * rng.uniform(0.88, 1.15), min(1.15, k)),
                    "#ffffff",
                    rng.random(),
                    probe=N * 0.62 + UP * 0.05,
                )
                left += 1
                if kind == "c" and left % 2 and s.close(q):
                    S.parts.place(
                        f"skin_ivy{v}",
                        ivyskin(v),
                        q,
                        float(np.arctan2(N[0], N[2])),
                        k,
                        "#ffffff",
                        S.parts.items[f"creeper{kind}{v}"][-1][4],
                        probe=N * 0.62 + UP * 0.05,
                    )

            def wood(P):
                """What holds it up: a stem as thick as a pencil that has been there for twenty years, seen where a leaf has gone."""
                P = [q for q in P if not s.hides(q, 0.4)]
                if len(P) > 2:
                    S.bag.tube(
                        "rich_" + S.chunk([P[0][[0, 2]]]),
                        "prop",
                        P,
                        rng.uniform(0.0045, 0.0095),
                        4,
                        tint=(0.235, 0.19, 0.145),
                        mask=(0.9, 0, 0, 0.7),
                    )

            def fall(x, l_, lean, k, thick):
                """One way down the wall, tile after tile, thinner and thinner, until it is a single shoot."""
                e = edge(x)
                if not e:
                    return
                stem = []
                y, d = e[0] - 0.05, 0.0
                bottom = float(S.plan.y(*at(x, 0, e[1] + 0.2)[[0, 2]])) + 0.22
                while d < l_ and y > bottom:
                    z = face(x, y - 0.12, e[1])
                    if z is None or z < e[1] - 0.45:
                        break
                    t = d / l_
                    thin = t > (0.62 if thick else 0.15)
                    stem.append(at(x + 0.012 * np.sin(y * 23), y + 0.02, z + 0.013))
                    (d < 0.05 or rng.random() > 0.17) and put("s" if thin else "c", x, y, z + 0.004, k * (1 - 0.32 * t))
                    step = (0.24 if thin else 0.19) * k
                    lean += rng.normal(0, 0.16) - lean * 0.2
                    x += np.sin(lean) * step
                    y -= step
                    d += step
                    if not (0.05 < x < l - 0.05):
                        break
                wood(stem)

            m = max(2, int(2 * a / 0.165))
            X = c - a + (np.arange(m) + 0.5) * 2 * a / m
            for x in X:  # the cushion on the coping, and its hem
                w = 1 - ((x - c) / a) ** 2 if form != "corner" else (x - c + a) / (2 * a)
                e = edge(x)
                if not e or rng.random() > 0.35 + 1.5 * w or x < 0.04 or x > l - 0.04:
                    continue
                near = [edge(x + dx) for dx in (-0.14, 0.14)]
                if any(q is None or abs(q[0] - e[0]) > 0.22 for q in near):
                    continue  # never over the end of a wall
                k = 0.72 + 0.42 * w
                put("m", x, e[0] - 0.012, max(0, e[1] - 0.16 * k), k)
                if w > 0.45:
                    put("m", x + 0.07, e[0] + 0.03, max(-0.05, e[1] - 0.26), k * 0.9)
                if rng.random() < 0.30 + 0.35 * w:
                    put(
                        "r",
                        x + rng.normal(0, 0.04),
                        e[0] + 0.02 + 0.05 * w,
                        e[1] - rng.uniform(0.02, 0.20),
                        rng.uniform(0.65, 1.0) + 0.35 * w,
                    )
                if w < 0.55 and rng.random() < 0.7:  # at its two ends it is single shoots, and between them one sees the wall
                    z = face(x, e[0] - 0.05, e[1])
                    z is not None and put("s", x, e[0] + 0.03, max(z, e[1]) + 0.004, rng.uniform(0.6, 1.0))
                    continue
                z = face(x, e[0] - 0.05, e[1])
                z is not None and put("c", x + rng.normal(0, 0.03), e[0] + 0.055 * k, max(z, e[1]) + 0.002, k * 0.95)
            if form == "curtain":
                for x in np.arange(c - a * 0.8, c + a * 0.8, 0.18):
                    w = (1 - ((x - c) / a) ** 2) * (0.55 + 0.45 * np.sin(x * 4.1 + c * 7)) * (0.75 + 0.25 * np.sin(x * 9.7 + c))
                    rng.random() < 0.82 and fall(
                        x + rng.normal(0, 0.03), (0.18 + 1.15 * w) * rng.uniform(0.5, 1.3), rng.normal(0, 0.2), 0.72 + 0.3 * w, w > 0.25
                    )
            elif form == "corner":
                for x in np.arange(c - a * 0.5, c + a * 0.95, 0.18):
                    w = (x - c + a) / (2 * a) * (0.75 + 0.25 * np.sin(x * 5.3 + c * 3))
                    fall(
                        x + rng.normal(0, 0.03),
                        (0.15 + 1.7 * w**2) * rng.uniform(0.5, 1.3),
                        rng.normal(-0.08, 0.15),
                        0.74 + 0.32 * w,
                        w > 0.4,
                    )
            elif form == "fringe":
                for x in np.arange(c - a * 0.9, c + a * 0.9, 0.21):
                    fall(x, rng.uniform(0.18, 0.5), rng.normal(0, 0.3), rng.uniform(0.75, 0.95), rng.random() < 0.5)
            elif form == "falls":
                for x in np.sort(rng.uniform(c - a * 0.8, c + a * 0.8, 4)):
                    q = rng.uniform(0.6, 1.7)
                    fall(x, q, rng.normal(0, 0.3), 0.95, True)
                    fall(x + 0.14, q * 0.5, 0.3, 0.85, True)
            else:  # it came up from a crack in the pavement and has just reached the top
                e = edge(c)
                if e:
                    foot = float(S.plan.y(*at(c, 0, e[1] + 0.2)[[0, 2]]))
                    H = e[0] - foot
                    for i in range(9):
                        stem = [at(c, foot - 0.02, (face(c, foot + 0.25, e[1]) or 0) + 0.016)]
                        x, y, lean = c + rng.normal(0, 0.05), foot + 0.30, (i - 4) * 0.22 + rng.normal(0, 0.08)
                        reach = min(H, 2.6) * rng.uniform(0.6, 1.0) * (1 - 0.06 * abs(i - 4))
                        d = 0.0
                        while d < reach and y < e[0] - 0.02:
                            z = face(x, y - 0.12, e[1])
                            if z is None or z < e[1] - 0.45 or not 0.05 < x < l - 0.05:
                                break
                            stem.append(at(x, y, z + 0.013))
                            (rng.random() > 0.2 + 0.25 * (d < 0.5)) and put(
                                "s" if d > reach * 0.7 else "c", x, y, z + 0.004, 1.0 - 0.35 * d / reach
                            )
                            x += np.sin(lean) * 0.2
                            y += np.cos(lean) * 0.2
                            d += 0.2
                            lean += rng.normal(0, 0.10)
                        wood(stem)
        return left

    def clings(s, solid, kind, q, n, k):
        """A cushion lies on something, a curtain has a wall a finger behind it or hangs from a ledge."""
        return bool(
            solid.cast(q + UP * 0.25, -UP, 0.45)
            if kind in "mr"
            else solid.cast(q - UP * 0.10 * k + n * 0.2, -n, 0.27) or solid.cast(q - n * 0.05 + UP * 0.1, -UP, 0.25)
        )

    def hides(s, q, k=1.0):
        """Would it hang over the mural? Whoever paints a hundred metres of wall also cuts the ivy, and not only where the words are."""
        z = s.S.plan.d["zones"].get("mural") or {}
        return (
            abs(q[0] - z.get("x", 1e9)) < 1.2
            and q[1] - 0.5 * k < 5.0
            and (z.get("from", 1e9) - 0.3 * k < q[2] < z.get("to", -1e9) + 0.3 * k)
        )

    def rough(s, q, rng, tall=1.0):
        """One plant of the kind nobody planted."""
        k = rng.choice(["tall", "straw", "bramble", "weed"], p=[0.36, 0.575, 0.035, 0.03])
        v = int(rng.integers(2))
        yaw = rng.uniform(0, 6)
        if k in ("tall", "straw"):  # three heights, in families: all as tall as each other they were the same plant a thousand times
            from .ground import lumps

            wide = (rng.uniform(0.7, 1.25), rng.uniform(0.5, 1.15), rng.uniform(0.7, 1.25))
            f = float(lumps(np.array(q[0] / 3.3), np.array(q[2] / 3.3), 41)) + 0.9 * (wide[1] - 0.82)
            h = 0.30 if f < -0.18 else 0.62 if f < 0.34 else 1.18
            v = (v + 2 * (int(abs(q[0] * 37 + q[2] * 61)) % 2)) % 4
            s.S.parts.place(
                f"{k}{v}",
                tuft("grass" if k == "tall" else "dry", 80 + v, 4, (1.25, 1.25, 0.85, 1.0)[v], (0.8, 0.8, 0.95, 0.6)[v]),
                q,
                yaw,
                (wide[0], h * (0.8 + 0.4 * (wide[1] - 0.5) / 0.65) * tall, wide[2]),
                "#ffffff",
                rng.random(),
            )
        elif k == "bramble":
            s.S.parts.place(
                f"bramble{v}",
                bush("ivy" if v else "shrub", 90 + v, 18, (0.8, 0.42, 0.7), 0.5),
                q,
                yaw,
                rng.uniform(0.6, 1.3),
                "#ffffff",
                rng.random(),
            )
        else:
            s.S.parts.place(f"weed{v}", tuft("weed", 60 + v, 4), q, yaw, rng.uniform(0.7, 1.6), "#ffffff", rng.random())

    def clump(s, q, y, rng, r=0.30, along=None, size=1.0, out=None):
        """Grass does not stand in line: one old plant, its children around it, smaller the further they are. `y`: height of the ground at a point; `along`: the wall it follows, `out`: which side of it the street is."""
        k = rng.choice(["weed", "grass", "dry"], p=[0.30, 0.42, 0.28])
        a = None if along is None else unit(np.asarray(along, float))
        side = 1 if a is None or out is None or np.array([-a[1], a[0]]) @ out > 0 else -1
        for i in range(int(rng.integers(3, 8))):
            d = rng.normal(0, r, 2) * (i > 0)
            d = d if a is None else a * d[0] * 1.5 + np.array([-a[1], a[0]]) * side * abs(d[1]) * 0.22
            p = np.asarray(q, float) + d
            far = np.linalg.norm(d) / r
            kind = k if rng.random() < 0.75 else rng.choice(["weed", "grass", "dry"])
            v = int(rng.integers(2))
            s.S.parts.place(
                f"{kind}{v}",
                tuft(kind, 60 + v, 4),
                v3(p[0], y(p), p[1]),
                rng.uniform(0, 6),
                size * rng.uniform(0.75, 1.2) * max(0.3, 1.05 - 0.38 * far),
                "#ffffff",
                rng.random(),
            )

    def sow(s, area, y, rng, per=0.35, r=0.45, size=1.0):
        """A lawn or a field for whoever builds one: clumps, `per` of them each square metre, thick where the ground lies low and wet. `area`: a shapely polygon, `y`: height at a point."""
        from shapely import contains_xy, prepare

        prepare(area)
        x0, z0, x1, z1 = area.bounds
        n = 0
        for x, z in rng.uniform((x0, z0), (x1, z1), (int((x1 - x0) * (z1 - z0) * per * 1.6), 2)):
            if contains_xy(area, x, z) and rng.random() < 0.62 + 0.38 * (
                np.sin(x * 0.31 + 1.7 * np.sin(z * 0.13)) + np.sin(z * 0.27 + 1.3 * np.sin(x * 0.19))
            ):
                s.clump((x, z), y, rng, r, None, size)
                n += 1
        return n

    def verge(s, dens):
        """What grows between a road and the houses when the city forgets to mow."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely import contains_xy, prepare

        S, rng = s.S, np.random.default_rng(321)
        P = S.plan
        lawn = (P.d["zones"].get("lawn") or {}).get("poly")
        no = unary_union(
            ([Polygon(lawn).buffer(0.3)] if lawn else [])
            + [Polygon(b["poly"]).buffer(0.5) for b in P.d["buildings"]]
            + [P.holes.buffer(1), S.g.covered.buffer(0.25)]
        )
        prepare(no)
        x0, z0, x1, z1 = P.d["bounds"]
        lump = lambda x, z: np.sin(x * 0.31 + 1.7 * np.sin(z * 0.13)) + np.sin(z * 0.27 + 1.3 * np.sin(x * 0.19))
        for r in P.roads.values():
            for d in np.arange(2, r.length - 2, 0.5):
                for sg, w in ((1, r.walkL), (-1, r.walkR)):
                    for _ in range(rng.poisson(dens)):
                        q = r.at(d + rng.uniform(-0.3, 0.3), sg * (r.width / 2 + w + 0.3 + rng.exponential(5)))[0]
                        if not (x0 < q[0] < x1 and z0 < q[1] < z1) or contains_xy(no, *q) or lump(*q) < rng.normal(-0.2, 0.6):
                            continue
                        s.rough(v3(q[0], float(P.y(*q)), q[1]), rng, 0.55)

    def wild(s):
        """Weeds along the feet of walls and kerbs, in families."""
        S, rng = s.S, s.rng
        walk = S.plan.areas.get("sidewalk")
        y = lambda q: float(S.plan.y(*q)) + (0.11 if walk is not None and walk.distance(Point_(q)) < 0.02 else 0)
        for w in S.plan.d["walls"]:
            pts = np.array(w["pts"], float)
            for a, b in zip(pts, pts[1:]):
                L = np.linalg.norm(b - a)
                for _ in range(rng.poisson(L * 0.30)):
                    p = a + (b - a) * rng.random()
                    r = min(S.plan.roads.values(), key=lambda r: abs(r.project(p[None])[1][0]))
                    c = r.at(r.project(p[None])[0][0])[0]
                    q = p + unit(c - p) * rng.uniform(0.15, 0.26)
                    if S.near(q):
                        s.clump(q, y, rng, 0.30, b - a, rng.uniform(0.45, 1.0), c - p)

    def feet(s, solid):
        """Every tree gets something to stand in: a metre and a half of earth and a kerb where the ground is paved, and around it what it has let fall."""
        S = s.S
        rng = np.random.default_rng(61)
        w = 0.78
        pits = [np.asarray(q) for q in S.g.trees]
        s.rooted = []
        for q in S.plan.d["props"]:
            if q["type"] not in DROPS or not S.near((q["x"], q["z"])):
                continue
            x, z = q["x"], q["z"]
            g = solid.under(v3(x, float(S.plan.y(x, z)), z))
            y = g[0] if g else float(S.plan.y(x, z))
            paved = bool(g) and g[1] in PAVED and not any(np.hypot(*(p - (x, z))) < 1 for p in pits)
            s.rooted.append((x, z, q["type"]))
            kind = DROPS[q["type"]]
            if paved:
                c = v3(x, y, z)
                ch = S.chunk([(x, z)])
                r = min(S.plan.roads.values(), key=lambda r: abs(r.project(np.array([[x, z]]))[1][0]))
                d = r.at(r.project(np.array([[x, z]]))[0][0] + 0.5)[0] - r.at(r.project(np.array([[x, z]]))[0][0] - 0.5)[0]
                a0 = float(np.arctan2(d[0], d[1]))
                f, e = v3(np.sin(a0), 0, np.cos(a0)), v3(np.cos(a0), 0, -np.sin(a0))
                X = np.linspace(-1, 1, 5)
                G = np.array(
                    [
                        [
                            c
                            + e * a * w
                            + f * b * w
                            + UP * (0.034 + 0.026 * np.exp(-3.2 * (a * a + b * b)) + rng.normal(0, 0.003) * (abs(a) < 1 and abs(b) < 1))
                            for a in X
                        ]
                        for b in X
                    ]
                )
                n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
                n /= np.linalg.norm(n, axis=-1)[..., None]
                n *= np.sign(n[2, 2, 1])
                i, j = (k.ravel() for k in np.meshgrid(range(4), range(4), indexing="ij"))
                k = i * 5 + j
                F = np.concatenate([np.stack([k, k + 5, k + 6], 1), np.stack([k, k + 6, k + 1], 1)])
                V = G.reshape(-1, 3)
                F = F if np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]])[1] > 0 else F[:, ::-1]
                L = np.stack(np.meshgrid(X, X), -1).reshape(-1, 2) * w + w
                S.bag.add(
                    ch,
                    "dirt",
                    V,
                    n.reshape(-1, 3),
                    F,
                    L + rng.uniform(0, 5, 2),
                    (0.52, 0.43, 0.34, 0.95),
                    (0, 0.9, 0, 0),
                    L,
                    S.bag.atlas.chart(2 * w, 2 * w, 10),
                )
                for k in range(4):
                    m = (f, e, -f, -e)[k]
                    u = np.cross(UP, m)
                    o = c + m * (w + 0.06) + UP * 0.015
                    for h in (-1, 1):
                        t = rng.uniform(0.50, 0.66)
                        S.bag.box(
                            ch,
                            "kerb",
                            o + u * h * (w + 0.06 * (1 - k % 2) * 2) / 2 + UP * rng.uniform(-0.010, 0.014),
                            unit(u + UP * rng.normal(0, 0.010)),
                            UP,
                            m,
                            (w + 0.12 * (1 - k % 2) - 0.006, 0.19, 0.12),
                            bevel=0.014,
                            tint=(t, t * 0.97, t * 0.91, rng.random()),
                            mask=(0, 0.5, 0, float(rng.random())),
                            dens=8,
                            faces="uflrb",
                            uv0=(rng.uniform(0, 9), 0),
                        )
                for _ in range(3):
                    a = rng.uniform(0, 6.28)
                    p = (e * np.sin(a) + f * np.cos(a)) * 0.60
                    s.clump((x + p[0], z + p[2]), lambda q, y=y: y + 0.03, rng, 0.07, None, rng.uniform(0.35, 0.6))
                for i in range(7):
                    a = i * 2.4 + rng.normal(0, 0.3)
                    d = 0.20 + 0.32 * (i / 6)
                    p = np.array([x + np.sin(a) * d, z + np.cos(a) * d])
                    k = rng.uniform(0.42, 0.60)
                    S.lay(
                        kind if i % 3 else "crumbs", *p, rng.uniform(0, 6), k, k, lift=y + 0.066 + 0.0012 * i - float(S.plan.y(*p))
                    )  # on the earth, not under it
                s.rooted[-1] += (True,)
            n = {"pine": 9, "cypress": 4, "tree_plane": 8, "lemon": 2, "oleander": 3}[q["type"]]
            for i in range(n):  # most of it near the foot, the rest where it was blown
                if paved and i < 3:
                    continue
                a = i * 2.4 + rng.normal(0, 0.3)
                d = 0.42 + 1.75 * (i / n) ** 0.8
                p = np.array([x + np.sin(a) * d, z + np.cos(a) * d])
                g = solid.under(v3(p[0], y, p[1]), 0.4, 0.6)
                if g and abs(g[0] - y) < 0.3 and g[1] not in ("kerb", "sill"):
                    k = rng.uniform(0.75, 1.2)
                    S.lay(kind, *p, rng.uniform(0, 6), k, k * rng.uniform(0.6, 0.95), lift=g[0] - float(S.plan.y(*p)) + 0.005 + 0.0012 * i)

    def settle(s, solid):
        """Seeds fall everywhere: here they find what is really there. On a ramp or a doorstep they roll down to the crack beside it; under a stone, or over nothing, they do not come up."""
        S, moved, lost, grown, stones = s.S, 0, 0, {}, Upright(solid)
        for n, v in S.parts.items.items():
            if not ROOTED.match(n) or n.startswith("hedge"):
                continue
            keep = []
            for pos, *rest in v:
                g = solid.under(pos, 0.35, 0.5)
                q = pos
                if (
                    g
                    and g[1] == "cement"
                    and not n.startswith("bramble")
                    and g[0] > float(S.plan.y(pos[0], pos[2])) - 0.3
                    and g[0] < float(S.plan.y(pos[0], pos[2])) + 0.3
                    and not any(np.hypot(pos[0] - t[0], pos[2] - t[1]) < 1.2 for t in s.rooted)
                ):
                    g = None
                    for d in np.arange(0.15, 3.2, 0.15):
                        o = next(
                            (
                                (a, h)
                                for a in np.arange(0, 6.28, 0.524)
                                for p in [pos + v3(np.cos(a), 0, np.sin(a)) * d]
                                for h in [solid.under(p, 0.35, 0.5)]
                                if h and h[1] in ("sidewalk", "land", "dirt", "asphalt") and abs(h[0] - pos[1]) < 0.25
                            ),
                            None,
                        )
                        if o:
                            q = pos + v3(np.cos(o[0]), 0, np.sin(o[0])) * (d + 0.02)
                            g = solid.under(q, 0.35, 0.5)
                            moved += 1
                            break
                y = g[0] - 0.02 if g else pos[1]
                q = v3(q[0], y if abs(y - q[1]) > 0.025 else q[1], q[2])
                got = s.stand(solid, stones, n, q, *rest)
                if got is None:
                    lost += 1
                else:
                    name, *it = got
                    (keep if name == n else grown.setdefault(name, [])).append(tuple(it))
            v[:] = keep
        for (name, kind, v), its in (
            (k, w) for k, w in ((re.fullmatch(r"((weed|grass|dry)j(\d))", k).groups(), w) for k, w in grown.items())
        ):
            for q, yaw, sc, col, seed, probe in its:
                S.parts.place(name, joint(kind, 160 + int(v)), q, yaw, sc, col, seed, probe - q)
        s.stones = stones
        return moved, lost, sum(map(len, grown.values()))

    WIDE = {"weed": 0.19, "grass": 0.19, "dry": 0.19, "tall": 0.62, "straw": 0.62, "bramble": 0.75}

    def stand(s, solid, stones, n, q, yaw, sc, col, seed, probe):
        """Nothing grows through a stone. What is small and near a wall comes up from the joint, in front of it; what is large makes itself smaller and stands aside.
        And it asks for its light on its own side of the wall: asked for on the other, inside somebody's hedge, it comes back black."""
        kind = next(k for k in s.WIDE if n.startswith(k))
        r = s.WIDE[kind] * sc[0]
        e = stones.near(q, r)
        k, out, name = 1.0, None, n
        if e:
            d, at, N = e
            out = v3(N[0], 0, N[1])
            if kind in ("weed", "grass", "dry"):
                name = f"{kind}j{n[-1]}"
                q = v3(at[0], q[1], at[1]) + out * 0.008
                yaw = float(np.arctan2(N[0], N[1]))
                other = stones.near(q + out * 0.02, r, but=N)
                k = 1 if other is None else other[0] / r
            else:
                inside = (q[[0, 2]] - at) @ N < 0
                k = 1 if inside else np.clip(d / r, 0.5, 1)
                q = v3(at[0], q[1], at[1]) + out * r * k
                other = stones.near(q, r * k * 0.85)
                k = 0 if other else k
            if k < 0.4:
                return None
        g = solid.under(q, 0.16, 0.5)
        high = solid.under(q, 0.35, 0.5)  # from no higher than a kerb: under a coping one would find the coping
        if high and g and high[0] > g[0] + 0.04 and (high[1] in ("land", "grass", "dirt") or name == n):
            g = high if high[1] in ("land", "grass", "dirt") and high[0] - q[1] < 0.15 else None
        if g is None or abs(g[0] - q[1]) > 0.15 or g[1] == "sill":
            return None
        q = v3(q[0], g[0] - 0.02, q[2])
        best = None
        if name == n and stones.near(q, r * k * 0.5):
            return None  # on a slope the ground it was moved to has other stones around it
        for i in range(9 if out is None else 5):
            a = yaw + (i * 0.785 if out is None else (0, 0.6, -0.6, 1.1, -1.1)[i])
            w = q + v3(np.sin(a), 0, np.cos(a)) * (0.5 if i < 8 else 0)
            e = stones.near(w, 0.3, 0.5)
            room = -1 if stones.crosses(q + (0 if out is None else out * 0.01), w) else e[0] if e else 0.3
            if best is None or room > best[0] + 0.02:
                best = room, w
            if room >= 0.3:
                break
        if best[0] < 0.1 or s.blind(stones, q, best[1]):
            return None
        return name, q, yaw, np.asarray(sc) * k, col, seed, (q + UP * (0.95 * sc[1] + 0.3) if kind == "bramble" else best[1] + UP * 0.5)

    def blind(s, stones, q, probe):
        """Is there a wall between a plant and where it asks for its light? One question for who plants and for who checks: asked in two ways, a tuft in the corner of two walls passed the first and stopped the build at the second."""
        return stones.crosses(q + (probe - q) * v3(0.05, 0, 0.05), probe * v3(1, 0, 1) + UP * q[1])

    def prune(s, solid):
        """Horizon pines sown on paving or in the way, and creepers that hold on to nothing."""
        S, out = s.S, 0
        for n, v in S.parts.items.items():
            if n.startswith(("farpine", "farholm")):
                k = [q for q in v if not (S.plan_inside((q[0][0], q[0][2])) and (g := solid.under(q[0], 3, 3)) and g[1] in PAVED)]
                out += len(v) - len(k)
                v[:] = k
            elif re.fullmatch(r"creeper\d", n):
                k = [(*q[:5], q[0] + v3(np.sin(q[1]), 0, np.cos(q[1])) * 0.75) for q in v if s.holds(solid, q)]
                out += len(v) - len(k)
                v[:] = k
        return out

    def holds(s, solid, q, need=2):
        """Is there a wall behind this creeper, or a ledge under it?"""
        pos, yaw, sc = q[:3]
        n, r = v3(np.sin(yaw), 0, np.cos(yaw)), v3(np.cos(yaw), 0, -np.sin(yaw))
        return (
            sum(
                bool(solid.cast(pos + r * x * sc[0] + UP * y * sc[1] + n * 0.5, -n, 1.0))
                or bool(solid.cast(pos + r * x * sc[0] + UP * 0.3, -UP, 0.5))
                for x, y in ((0, -0.05), (-0.3, -0.1), (0.3, -0.1))
            )
            >= need
        )

    def lawn(s):
        """The corner that the city calls a garden: grass that nobody waters, a path that everybody has cut across it, hoops of green iron along the pavement, some of them missing, some of them hit by a car."""
        from shapely.geometry import LineString, Polygon
        from shapely.ops import unary_union

        S = s.S
        Z = S.plan.d["zones"].get("lawn")
        if not Z:
            return
        from shapely import contains_xy, prepare

        rng = np.random.default_rng(417)
        y = lambda q: float(S.plan.y(*q))
        way = LineString(Z["path"]).buffer(Z["half"])
        area = Polygon(Z["poly"]).difference(
            unary_union(
                [way, S.g.covered.buffer(0.15), S.plan.holes.buffer(0.4)] + [Polygon(b["poly"]).buffer(0.4) for b in S.plan.d["buildings"]]
            )
        )
        prepare(area)
        x0, z0, x1, z1 = area.bounds
        n = 0
        from .ground import lumps

        rim, walked = Polygon(Z["poly"]).exterior, LineString(Z["path"])
        for x, z in rng.uniform(
            (x0, z0), (x1, z1), (int((x1 - x0) * (z1 - z0) * 5.4), 2)
        ):  # low, wide and all of a kind: sown like a verge it was a heath
            bald = float(lumps(np.array(x / 1.9), np.array(z / 1.9), 31) + 0.5 * lumps(np.array(x / 0.7), np.array(z / 0.7), 32))
            d = min(rim.distance(Point_((x, z))), max(0, walked.distance(Point_((x, z))) - Z["half"]))
            if not contains_xy(area, x, z) or bald > 0.30 + 0.5 * np.exp(-d / 0.4):
                continue
            burnt = float(lumps(np.array(x / 3.1), np.array(z / 3.1), 33))
            kind = "dry" if burnt + rng.normal(0, 0.25) > 0.35 else "grass"
            edge = np.exp(-((d / 0.32) ** 2))
            k = rng.uniform(0.75, 1.35)
            v = int(rng.integers(4))
            if edge < 0.4 and rng.random() < 0.22:
                continue
            S.parts.place(
                f"{kind}low{v}",
                turf(kind, v + (4 if kind == "dry" else 0)),
                v3(x, y((x, z)), z),
                rng.uniform(0, 6),
                (k, k * (rng.choice([0.32, 0.5, 0.85], p=[0.5, 0.36, 0.14]) + rng.uniform(0.4, 1.0) * edge), k),
                "#ffffff",
                rng.random(),
            )
            n += 1  # where the mower does not reach, along the hoops and the path, it stands
        # the field under the tufts is green too, or they float on it like lilies on a pond; and it is bare earth where everybody walks. The tint of a field says whose it is (SOIL in ground.ts)
        from shapely import distance, points

        whole = Polygon(Z["poly"])
        track = LineString(Z["path"])
        dyed = 0
        for (c, m), pieces in S.bag.items.items():
            for P, N, F, uv, tint, mask, *_ in pieces if m == "land" else ():
                Q = points(P[:, [0, 2]])
                d = distance(whole, Q)
                k = np.clip(1 - d / 0.8, 0, 1)
                if not k.any():
                    continue
                trod = np.clip(1.5 - distance(track, Q) / Z["half"] / 1.2, 0, 1) * k
                g = (k * (1 - trod))[:, None]
                lush = (0.5 + 0.5 * np.sin(P[:, 0] * 0.31 + 1.7 * np.sin(P[:, 2] * 0.23)))[:, None]
                tint[:, :3] = tint[:, :3] * (1 - g) + (np.array([0.86, 0.95, 0.60]) * (1 - lush) + np.array([0.70, 0.92, 0.50]) * lush) * g
                mask[:, 0] = np.maximum(mask[:, 0], trod)
                dyed += int((g > 0.5).sum())
        if dyed < 50:
            raise SystemExit("the lawn found no field to lie on")
        for line in Z["hoops"]:
            a, b = (np.array(q, float) for q in line)
            L = np.linalg.norm(b - a)
            U = (b - a) / L
            for k in range(int(L / 0.62)):
                if rng.random() < 0.13:
                    continue
                q = a + U * (k + 0.5) * 0.62
                hit = rng.random() < 0.12
                S.parts.place(
                    f"yard_hoop{int(hit)}",
                    hoop(hit),
                    v3(q[0], y(q), q[1]),
                    float(np.arctan2(-U[1], U[0])) + rng.normal(0, 0.03),
                    (1, rng.uniform(0.93, 1.04), 1),
                    "#ffffff",
                    rng.random(),
                )
        P = np.asarray(Z["path"], float)
        for _ in range(26):  # what was thrown from the path, never far from it
            i = int(rng.integers(len(P) - 1))
            q = P[i] + (P[i + 1] - P[i]) * rng.random() + rng.normal(0, 1.1, 2)
            S.lay(4, *q, rng.uniform(0, 6), rng.uniform(0.3, 0.55), rng.uniform(0.25, 0.45))
        print(f"lawn: {n} tufts on {area.area:.0f} m2")

    def finish(s):
        """Last of all, when every stone is in its place."""
        at = np.array([q[0][[0, 2]] for q in s.tips] or np.zeros((0, 2)))
        for i, (q, piece, how, light) in enumerate(
            s.tips
        ):  # a hedge is built a stretch at a time: its short side is where no other stretch goes on
            o = np.hypot(*(at - at[i]).T)
            same = np.array([z[2][0] == how[0] for z in s.tips])
            if not ((o < 0.9) & ~same).any():
                s.S.parts.place(*piece, q, *how, probe=light)
        solid = Solid(s.S.bag)
        s.feet(solid)
        solid = Solid(s.S.bag)
        a = s.grow(solid)
        b = s.settle(solid)
        c = s.prune(solid)
        s.check(solid)
        print(
            f"green: {a} tufts of ivy on {len(s.runs)} walls, {b[0]} weeds moved off a ramp, {b[1]} lost, {b[2]} in the joint of a wall, {c} taken away, {len(s.rooted)} trees rooted"
        )

    def check(s, solid):
        """What gives a street away before anything else. If one of these comes back, nothing is built."""
        S, bad = s.S, []
        for n, v in S.parts.items.items():
            small = bool(re.match(r"(weed|grass|dry|tall|straw)", n))
            for q in v:
                if small and s.blind(s.stones, q[0], q[5]):
                    bad.append(f"a plant that reads its light through a wall: {n} at {q[0].round(2)}")
                if small and n[-2] != "j" and s.stones.near(q[0], 0.45 * s.WIDE[next(k for k in s.WIDE if n.startswith(k))] * q[2][0]):
                    bad.append(f"a plant that grows through a stone: {n} at {q[0].round(2)}")
                if np.abs(q[5] - q[0]).max() > 4:
                    say = (
                        f"light asked for in another street (`probe` starts from the piece): {n} at {q[0].round(2)}, probe {q[5].round(2)}"
                    )
                    bad.append(say) if re.match(r"creeper|hedge|bramble|bush", n) else print("green:", say)
                if n.startswith("fartree") and np.hypot(*(q[5] - q[0])[[0, 2]]) < 1.6 * float(q[2][0]):
                    bad.append(f"a tree that reads its light among its own leaves, where it is always night: {n} at {q[0].round(2)}")
                p = q[0]
                n_ = v3(np.sin(q[1]), 0, np.cos(q[1]))
                if re.match(r"creeper", n) and s.hides(p, float(q[2][1]) * 0.85):
                    bad.append(f"ivy over the writing: {n} at {p.round(2)}")
                if re.match(r"creeper[mcsr]", n):
                    s.clings(solid, n[7], p, n_, q[2][1]) or bad.append(f"ivy on nothing: {n} at {p.round(2)}")
                elif re.match(r"creeper", n):
                    s.holds(solid, q) or bad.append(f"a creeper that holds on to nothing: {n} at {p.round(2)}")
                elif ROOTED.match(n):
                    g = solid.under(p, 0.16 if n[-2] == "j" else 0.35, 0.5)
                    (g is None or abs(g[0] - p[1]) > (0.36 if n[0] == "h" else 0.16)) and bad.append(
                        f"a plant with no ground: {n} at {p.round(2)}"
                    )
        for x, z, kind, *bed in s.rooted:
            g = solid.under(v3(x, float(S.plan.y(x, z)), z), 0.8, 0.5)
            if g is None or abs(g[0] - float(S.plan.y(x, z))) > 0.40:
                bad.append(f"a {kind} with no earth under it at {x:.1f}, {z:.1f}: {g}, plan {float(S.plan.y(x, z)):.2f}")
        if bad:
            raise SystemExit(f"{S.plan.name}: {len(bad)} green things out of place\n   " + "\n   ".join(bad[:20]))


def Point_(q):
    from shapely.geometry import Point

    return Point(*q)
