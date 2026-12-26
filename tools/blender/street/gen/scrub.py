"""What grows on a hill that nobody mows. A photograph of any tunnel in Rome has no bare slope over it: a dark mass of bushes that leans over the
wall, holm oaks as round as clouds, and pines that came up together and share the light, never one here and one there."""

import numpy as np
from .mesh import UP, v3, unit
from . import green
from .green import BODY, CELL, WHOLE, body, leaves, turned

# How a hill stands against the sky: a stop and a half darker than a hedge by the road, and with little yellow left. Lit like a hedge it was a heap of lettuce that shone by itself
DEEP, LATE = 0.55, 0.42


def lobe(it, p, c, r, heart, cell, n, size, rng):
    """One round part of a plant: dark inside, leaves on the skin, none underneath where nobody looks. `heart`: middle of the whole plant, which the light goes round."""
    r = np.asarray(r, float)
    a = np.linspace(0, 2 * np.pi, 7)[:-1]
    turn = rng.uniform(0, 6)
    # the dark part ends in a point below: cut flat, against the sky it was the bottom of a pot
    body(
        p,
        cell,
        np.array(
            [
                [c + UP * y * r[1] + v3(np.cos(t + turn) * r[0], 0, np.sin(t + turn) * r[2]) * w * rng.uniform(0.8, 1.1) for t in a]
                for y, w in ((-0.86, 0.06), (-0.45, 0.50), (0.05, 0.66), (0.62, 0.30))
            ]
        ),
    )
    look = lambda q: unit((q - c) / r) * 0.55 + unit(q - heart) * 0.55 + UP * 0.22
    for i in range(n):
        z = 1 - (i + 0.5) / n * 1.62
        t = i * 2.399963 + turn
        k = np.sqrt(max(0, 1 - z * z))
        d = unit(v3(np.cos(t) * k, z, np.sin(t) * k) + rng.normal(0, 0.16, 3))
        out = rng.uniform(0.66, 1.04) if rng.random() < 0.8 else rng.uniform(1.04, 1.24)
        q = c + d * r * out
        right, up = turned(d, rng, 0.5, 0.5)
        s = size * rng.uniform(0.6, 1.2) * (1 if out < 1.04 else 0.7)
        it.append(
            (
                q - up * s / 2,
                right,
                up,
                s,
                s,
                CELL[cell],
                WHOLE,
                float(np.clip(DEEP + 0.30 * (z < -0.1) + 0.2 * ((q - heart) @ d < 0) + rng.normal(0, 0.08), 0.3, 0.95)),
                look,
            )
        )


def bramble(seed):
    """As tall as a man and wider: three plants that grew into each other."""
    cell = ("shrub", "hedge", "shrub", "hedge")[seed]

    def b(p):
        rng = np.random.default_rng(700 + seed)
        it = []
        heart = UP * 0.35
        for c, r, n in (
            ((0, 0.78, 0), (1.05, 0.88, 1.0), 34),
            ((rng.uniform(0.7, 1.1), 0.48, rng.uniform(-0.4, 0.4)), (0.80, 0.60, 0.74), 21),
            ((-rng.uniform(0.6, 1.0), 0.56, rng.uniform(-0.4, 0.4)), (0.84, 0.66, 0.80), 21),
        ):
            lobe(it, p, v3(*c), r, heart, cell, n, 0.54, rng)
        for _ in range(9):
            t = rng.uniform(0, 6.28)
            q = rng.uniform(0.1, 0.8)
            u = unit(v3(np.cos(t) * 0.6, 1, np.sin(t) * 0.6))
            h = rng.uniform(0.26, 0.44)
            it.append(
                (
                    v3(np.cos(t) * q, 1.30 - 0.55 * q, np.sin(t) * q),
                    unit(np.cross(UP, u) + v3(0.01, 0, 0)),
                    u,
                    h * 0.8,
                    h,
                    CELL[cell],
                    WHOLE,
                    DEEP,
                    u + UP * 0.3,
                )
            )  # what this year added: a hand or two. As long as an arm it was one leaf on its own in the sky
        leaves(p, it)

    return b


def holm(seed):
    """Where a holm oak stands. The tree itself is one of those of the game (`holm_a`, `holm_b` in tools/blender/trees): a cloud of big cards on a stick was a tree of cardboard. This is what is left where there are no models."""

    def b(p):
        T = dict(tint=(0.075, 0.092, 0.058, 0.5), own=0, rough=0.95, grime=0)
        p.tube([(0, -0.4, 0), (0.1, 1.4, 0), (0, 2.4, 0.1)], 0.15, 5, tint=(0.20, 0.17, 0.135, 0.6), own=0, rough=0.95)
        for k in range(4):
            t = k * 1.57 + seed
            q = 0 if k == 3 else 1.3
            p.lathe(
                [(0.05, -0.5), (1.2, -0.3), (1.5, 0.1), (1.0, 0.8), (0.02, 1.05)],
                6,
                c=(np.cos(t) * q, 3.4 + 0.7 * (k == 3), np.sin(t) * q),
                **T,
            )

    return b


# for who looks at the mouth from outside, left is plus. Pines: how far in, how far to a side, which one, how tall. They stand in families: two or three from the same
# stretch of ground, each where the others leave it light, and somebody on their own on the other side
PINES = {
    "borgata": [
        (14.0, 5.4, 0, 1.02),
        (17.5, 8.3, 1, 0.84),
        (13.2, 9.9, 1, 0.66),
        (21.0, 3.2, 0, 0.92),
        (24.0, 11.6, 0, 1.06),
        (15.5, -6.6, 0, 0.90),
        (20.0, -9.4, 1, 0.70),
    ],
    "martes": [
        (14.5, -4.6, 0, 0.96),
        (17.0, -7.8, 1, 0.82),
        (13.4, -9.7, 0, 0.66),
        (21.0, -2.0, 1, 0.90),
        (25.0, -11.0, 0, 1.0),
        (16.5, 5.6, 1, 0.74),
    ],
    "minerva": [
        (13.5, 5.6, 0, 0.98),
        (15.8, 8.5, 1, 0.80),
        (12.6, 11.0, 1, 0.66),
        (19.0, 2.8, 0, 0.88),
        (22.0, 10.5, 0, 0.94),
        (14.8, -7.2, 0, 0.80),
    ],
    "colosseo": [(12.0, -7.4, 0, 1.08), (15.6, -10.0, 1, 0.82), (18.0, -3.6, 1, 0.74), (14.0, 7.9, 0, 0.92), (18.6, 5.4, 1, 0.72)],
}
HOLMS = {
    "borgata": [(10.6, 1.0, 1.0), (9.0, -3.9, 0.84), (8.4, 13.4, 1.05), (10.4, -11.4, 1.1), (12.6, 7.4, 0.8), (11.8, 15.6, 1.2)],
    "martes": [(9.8, -13.2, 1.1), (11.0, 0.8, 0.86), (8.8, 7.8, 0.9), (11.6, -6.8, 0.8), (9.2, -16.4, 0.95)],
    "minerva": [(9.2, 14.2, 1.1), (10.6, 0.4, 0.92), (9.4, -4.9, 1.0), (8.2, -10.4, 0.9), (10.8, 8.0, 0.8)],
    "colosseo": [(9.4, 1.6, 0.9), (8.8, -11.6, 1.0), (9.8, 10.8, 1.0)],
}
# along the railway they cut everything once a year: what is left stays low, and near the edge
THICK, ROWS = {"sanlorenzo": (0.30, 0.52)}, {"sanlorenzo": 3}


def shaded(build):
    """The same plant with less light in it: see LATE."""

    def b(p):
        was, green.dusk = green.dusk, max(green.dusk, LATE)
        try:
            build(p)
        finally:
            green.dusk = was

    return b


def clothe(S, plant, name, reach, rng):
    """`plant(d, l, name, build, scale, light)` puts a thing on the hill, `d` metres behind the wall and `l` to the left of who looks at it."""
    many, tall = THICK.get(name, (0.62, 1.0))
    luck = rng.uniform(0, 9)
    for i in range(ROWS.get(name, 7)):
        d = 1.15 + i * 1.55
        for l in np.arange(-reach[1] + 0.8, reach[-1] - 0.8, 1.75):
            u, w = d + rng.uniform(-0.5, 0.5), l + rng.uniform(-0.6, 0.6) + (i % 2) * 0.85
            thick = many + 0.34 * np.sin(w * 0.55 + luck) + 0.2 * np.sin(w * 1.7 - u * 0.6 + luck * 2)
            k = int(rng.integers(4))
            size = rng.uniform(0.62, 1.0) * (0.72 if i == 0 else 1 + 0.05 * i) * tall
            go = rng.random() < thick
            if go:
                plant(
                    u,
                    w,
                    f"scrub{k}",
                    shaded(bramble(k)),
                    (size * rng.uniform(0.9, 1.25), size * rng.uniform(0.8, 1.2), size * rng.uniform(0.9, 1.25)),
                    UP * 2.4 * size,
                )
    for d, l, w in HOLMS.get(name, []):
        k = int(rng.integers(2))
        plant(
            d,
            l,
            f"farholm{k}",
            holm(k),
            (w * rng.uniform(0.95, 1.15), w * rng.uniform(0.9, 1.1), w * rng.uniform(0.95, 1.15)),
            UP * 3.6 * w,
        )
