"""Pots with something in them. Pot, soil, stems and leaves are one piece: when they were two, each thrown where chance said, the bush stood in the air next to its pot.
Every stem starts under the soil and every leaf starts on a stem. Three plants, the ones on every balcony of Rome: a geranium, a small laurel, one that hangs over the rim."""

import numpy as np
from .mesh import UP, unit, v3
from .yard import SOIL, TERRA, leaf

SOIL_AT = 0.255  # height of the soil: the stems start lower than this
TERRE = np.array(TERRA)


def shape(p, tint, r=0.155, h=0.29):
    p.lathe(
        [(r * 0.68, 0), (r * 0.94, h * 0.80), (r * 1.10, h * 0.81), (r * 1.13, h), (r * 0.97, h), (r * 0.95, h * 0.87)],
        9,
        tint=tint,
        own=0,
        rough=0.92,
        grime=0.8,
    )
    p.lathe([(r * 0.96, h * 0.88), (0, h * 0.90)], 9, **SOIL)


THIN = [False]  # while the plants of the upper floors are drawn


def plant(p, rng, paths, m, w, l, green, first=0.3, k=4, open_=1.0, tone=0.5, wood=(0.30, 0.26, 0.18), thick=0.0045):
    """`paths`: three points for each stem. `m` leaves along each, from `first` to the tip, where they are small and pale."""
    if THIN[0]:
        m, w, l, k = -(-m // 2), w * 1.36, l * 1.30, min(k, 4)
    P, N, F, T = [], [], [], []
    for b0, b1, b2 in paths:
        at = lambda t: b0 * (1 - t) ** 2 + b1 * 2 * t * (1 - t) + b2 * t * t
        assert b0[1] < SOIL_AT * 1.02, "a stem that starts in the air"
        p.tube([at(t) for t in (0, 0.5, 1)], thick, 3, tint=wood, own=0, rough=0.95, grime=0.3)
        turn = rng.uniform(0, 6)
        for j in range(m):
            t = first + (1 - first) * min(1, (j + 0.3 + 0.6 * rng.random()) / (m - 0.6))
            e = turn + j * 2.4 + rng.normal(0, 0.35)
            o = v3(np.cos(e), 0, np.sin(e))
            out = unit(v3(b2[0], 0, b2[2]) + 1e-4)
            o = unit(o + out * 0.35)
            z = rng.uniform(0.72, 1.2) * (1.12 - 0.55 * t**4)
            g = (
                np.array(green)
                * rng.uniform(0.7, 1.3)
                * (1 - tone + tone * t)
                * np.array([1 + rng.uniform(-0.05, 0.3), 1, 1 - rng.uniform(0, 0.25)])
            )
            leaf(
                P,
                N,
                F,
                T,
                at(t),
                unit(o * open_ * 0.8 + UP * 0.8 + rng.normal(0, 0.28, 3)),
                o + UP * rng.uniform(-0.15, 0.75),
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
        np.vstack([T, np.array(T) * (0.8, 0.85, 0.65, 1)]),
        (0.75, 0, 0, 0.1),
    )


def fan(rng, n, r, h, lean=1.25, foot=0.05):
    out = []
    for i in range(n):
        a, q = i * 2.399963 + rng.normal(0, 0.25), np.sqrt((i + 0.4) / n)
        d = v3(np.cos(a), 0, np.sin(a))
        H = h * (1 - 0.42 * q * q) * rng.uniform(0.8, 1.12)
        s = SOIL_AT - 0.02
        out.append(
            (UP * s + d * foot * q, UP * (s + H * 0.55) + d * r * q * 0.75, UP * (s + H) + d * r * q * lean + v3(*rng.normal(0, 0.02, 3)))
        )
    return out


def geranium(v):
    def b(p):
        rng = np.random.default_rng(21 + v)
        shape(p, TERRE * (1, 0.88)[v])
        S_ = fan(rng, 10, 0.20, 0.27)
        plant(p, rng, S_, 6, 0.100, 0.094, (0.24, 0.35, 0.13), first=0.28, k=5, wood=(0.34, 0.36, 0.20))
        c_ = np.array(((0.70, 0.06, 0.07), (0.80, 0.36, 0.44))[v])
        for i in range(5 + v):  # a head on a bare stalk, well above the leaves
            top = S_[(i * 2 + v) % len(S_)][2]
            c = top * v3(1.05, 1, 1.05) + UP * rng.uniform(0.07, 0.14)
            p.tube([top - UP * 0.05, c], 0.003, 3, tint=(0.36, 0.42, 0.2), own=0, rough=0.9)
            for _ in range(8):
                d = unit(rng.normal(size=3) + UP * 0.4)
                u = unit(np.cross(d, v3(0.3, 0.1, 1)))
                q = c + d * 0.022
                p.b.add(
                    p.n,
                    "prop",
                    [q + u * 0.021, q + np.cross(d, u) * 0.021, q - u * 0.021, q - np.cross(d, u) * 0.021],
                    d,
                    [(0, 1, 2), (0, 2, 3)],
                    (0, 0),
                    (*np.clip(c_ * rng.uniform(0.72, 1.12), 0, 0.85), 0.5),
                    (0.8, 0, 0, 0),
                )

    return b


def laurel(p):
    """Three trunks out of the soil, bare for a hand, then the leaves all the way up."""
    rng = np.random.default_rng(33)
    shape(p, TERRE * 0.95)
    s = SOIL_AT - 0.03
    for a in (0.4, 2.5, 4.5):
        d = v3(np.cos(a), 0, np.sin(a))
        p.tube(
            [UP * s + d * 0.02, UP * (s + 0.16) + d * 0.035, UP * (s + 0.34) + d * 0.05],
            0.009,
            5,
            tint=(0.27, 0.22, 0.165),
            own=0,
            rough=0.95,
            grime=0.4,
        )
    P_ = []
    for a in (0.4, 2.5, 4.5):
        d = v3(np.cos(a), 0, np.sin(a))
        P_ += [(UP * s + d * 0.02, UP * (s + 0.30) + d * 0.045, UP * (s + 0.62) + d * 0.08)]
        for i in range(2):
            e = a + (i - 0.5) * 1.1
            q = v3(np.cos(e), 0, np.sin(e))
            P_ += [(UP * s + d * 0.02, UP * (s + 0.36) + d * 0.05, UP * (s + rng.uniform(0.34, 0.56)) + q * rng.uniform(0.14, 0.20))]
    plant(p, rng, P_, 12, 0.072, 0.130, (0.17, 0.27, 0.11), first=0.42, k=4, open_=0.8, tone=0.45)


def trailing(p):
    """It has left its pot and goes down between the bars, looking for the street."""
    rng = np.random.default_rng(45)
    shape(p, TERRE * 1.04)
    s = SOIL_AT - 0.02
    P_ = fan(rng, 5, 0.13, 0.13)
    plant(p, rng, P_, 5, 0.075, 0.080, (0.27, 0.39, 0.15), first=0.35, wood=(0.33, 0.36, 0.2))
    long = []
    for i in range(7):
        a = i * 0.8976 + rng.normal(0, 0.12)
        d = v3(np.cos(a), 0, np.sin(a))
        l = rng.uniform(0.10, 0.27)
        long.append(
            (UP * s + d * 0.05, d * 0.27 + UP * 0.46, d * rng.uniform(0.215, 0.25) + UP * (0.27 - l))
        )  # over the rim, clear of it, then down
    plant(p, rng, long, 9, 0.066, 0.072, (0.29, 0.41, 0.16), first=0.40, open_=1.4, tone=0.2, wood=(0.33, 0.36, 0.2), thick=0.003)


KINDS = {"pot_geranium0": geranium(0), "pot_geranium1": geranium(1), "pot_laurel": laurel, "pot_trailing": trailing}


def thinner(build):
    """The same plant for whoever sees it from the street, two floors down: half the leaves, each a third larger."""

    def b(p):
        THIN[0] = True
        try:
            build(p)
        finally:
            THIN[0] = False

    return b


KINDS.update({k + "_up": thinner(b) for k, b in list(KINDS.items())})
ANY = ("pot_geranium0", "pot_laurel", "pot_trailing", "pot_geranium1", "pot_laurel", "pot_geranium0")


def pick(rng, low=False):
    """`low` for a window sill, where a laurel would knock on the glass above."""
    k = int(rng.integers(3)) * 2 + int(rng.random() < 0.5)
    return ("pot_geranium0", "pot_geranium1", "pot_trailing", "pot_geranium0", "pot_geranium1", "pot_trailing")[k] if low else ANY[k]


def put(S, pos, yaw, k, rng, kind=None):
    kind = kind or pick(rng)
    kind += "_up" if pos[1] - float(S.plan.y(pos[0], pos[2])) > 3 else ""
    S.parts.place(kind, KINDS[kind], pos, yaw, (k, k * rng.uniform(0.88, 1.14), k), "#ffffff", rng.random())


def check(S):
    """No crown without a stem: a plant of a balcony comes with its pot, or it is not a plant. That its stems start in the soil, `plant` sees by itself."""
    return [
        f"{n} at {S.parts.items[n][0][0].round(1)}: foliage by itself, without a pot" for n in S.parts.items if n.startswith("potgreen")
    ]
