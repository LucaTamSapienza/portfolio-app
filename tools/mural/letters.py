"""An alphabet made for this wall: Roman stone letters done with a wide flat brush. Every stroke swells at both ends, bars are
thinner than stems, bowls are a little lopsided. No two copies of a letter are the same."""

import numpy as np
from pen import Move, even, normals, sharp, smooth, solid
from shapely.geometry import Point
from shapely.ops import unary_union

H, L_, X_ = 0.905, 0.095, 0.66  # centre of a top bar, of a bottom bar, height of the small letters


def ring(cx, cy, rx, ry, a0=100, a1=462):
    t = np.radians(np.linspace(a0, a1, 22))
    return [(cx + np.cos(v) * rx, cy + np.sin(v) * ry) for v in t]


C = [(0.66, 0.74), (0.55, 0.86), (0.38, 0.91), (0.17, 0.82), (0.04, 0.5), (0.16, 0.19), (0.38, 0.09), (0.56, 0.13), (0.68, 0.25)]
BOWL = [(0, H), (0.26, H), (0.47, 0.85), (0.53, 0.69), (0.45, 0.52), (0.25, 0.455), (0, 0.455)]
# glyph: width, then strokes as (points, thickness). Two points make a straight stroke, more make a curve.
G = {
    "A": (0.70, [([(0.03, 0), (0.36, 1)], 0.82), ([(0.33, 1), (0.68, 0)], 1.05), ([(0.16, 0.3), (0.55, 0.3)], 0.72)]),
    "B": (
        0.56,
        [
            ([(0.05, 0), (0.05, 1)], 1),
            ([(0, H), (0.25, H), (0.44, 0.84), (0.46, 0.68), (0.38, 0.56), (0.2, 0.53), (0, 0.53)], 0.85),
            ([(0.1, 0.53), (0.32, 0.52), (0.51, 0.43), (0.53, 0.26), (0.43, 0.13), (0.24, L_), (0, L_)], 0.88),
        ],
    ),
    "C": (0.68, [(C, 0.95)]),
    "D": (0.64, [([(0.05, 0), (0.05, 1)], 1), ([(0, H), (0.24, H), (0.49, 0.8), (0.59, 0.5), (0.5, 0.21), (0.25, L_), (0, L_)], 0.95)]),
    "E": (
        0.52,
        [([(0.05, 0), (0.05, 1)], 1), ([(0, H), (0.52, H)], 0.74), ([(0.03, 0.5), (0.43, 0.5)], 0.7), ([(0, L_), (0.55, L_)], 0.76)],
    ),
    "F": (0.50, [([(0.05, 0), (0.05, 1)], 1), ([(0, H), (0.52, H)], 0.76), ([(0.03, 0.49), (0.42, 0.49)], 0.7)]),
    "G": (0.70, [(C[:-1] + [(0.64, 0.2)], 0.95), ([(0.64, 0.03), (0.64, 0.47)], 0.92), ([(0.42, 0.43), (0.72, 0.43)], 0.68)]),
    "H": (0.62, [([(0.05, 0), (0.05, 1)], 1), ([(0.59, 0), (0.59, 1)], 1), ([(0.04, 0.52), (0.6, 0.52)], 0.7)]),
    "I": (0.10, [([(0.05, 0), (0.05, 1)], 1)]),
    "K": (0.6, [([(0.05, 0), (0.05, 1)], 1), ([(0.55, 1), (0.08, 0.44)], 0.78), ([(0.2, 0.56), (0.6, 0)], 1)]),
    "L": (0.48, [([(0.05, 0), (0.05, 1)], 1), ([(0, L_), (0.51, L_)], 0.76)]),
    "M": (
        0.84,
        [([(0.07, 0), (0.12, 1)], 0.82), ([(0.11, 1), (0.44, 0.16)], 1), ([(0.42, 0.16), (0.74, 1)], 0.78), ([(0.73, 1), (0.8, 0)], 1)],
    ),
    "N": (0.66, [([(0.05, 0), (0.05, 1)], 0.84), ([(0.04, 0.98), (0.62, 0.02)], 1), ([(0.61, 0), (0.61, 1)], 0.84)]),
    "O": (0.80, [(ring(0.4, 0.5, 0.355, 0.405), 0.95)]),
    "P": (0.54, [([(0.05, 0), (0.05, 1)], 1), (BOWL, 0.86)]),
    "R": (0.60, [([(0.05, 0), (0.05, 1)], 1), (BOWL, 0.86), ([(0.24, 0.47), (0.6, 0)], 1)]),
    "S": (
        0.56,
        [
            (
                [
                    (0.53, 0.77),
                    (0.43, 0.88),
                    (0.28, 0.915),
                    (0.11, 0.84),
                    (0.06, 0.69),
                    (0.15, 0.57),
                    (0.31, 0.5),
                    (0.46, 0.42),
                    (0.52, 0.28),
                    (0.44, 0.13),
                    (0.27, 0.085),
                    (0.11, 0.115),
                    (0.01, 0.24),
                ],
                0.95,
            )
        ],
    ),
    "T": (0.64, [([(0.32, 0), (0.32, 0.98)], 1), ([(0, H), (0.64, H)], 0.78)]),
    "U": (0.62, [([(0.05, 1), (0.05, 0.36), (0.12, 0.16), (0.31, 0.085), (0.5, 0.16), (0.57, 0.36), (0.57, 1)], 0.95)]),
    "V": (0.68, [([(0.02, 1), (0.36, 0)], 1.05), ([(0.33, 0), (0.66, 1)], 0.8)]),
    "W": (
        0.94,
        [([(0.02, 1), (0.26, 0)], 1), ([(0.24, 0), (0.47, 0.86)], 0.78), ([(0.46, 0.86), (0.7, 0)], 1), ([(0.68, 0), (0.92, 1)], 0.78)],
    ),
    "Y": (0.64, [([(0.02, 1), (0.34, 0.46)], 1), ([(0.63, 1), (0.31, 0.46)], 0.8), ([(0.32, 0.52), (0.32, 0)], 1)]),
    "i": (0.10, [([(0.05, 0), (0.05, X_)], 1), ([(0.05, 0.83), (0.05, 0.985)], 1.1)]),
    "m": (
        0.78,
        [
            ([(0.05, 0), (0.05, X_)], 1),
            ([(0.05, 0.4), (0.14, 0.57), (0.26, 0.6), (0.38, 0.52), (0.4, 0.36), (0.4, 0)], 0.9),
            ([(0.4, 0.4), (0.5, 0.57), (0.61, 0.6), (0.72, 0.52), (0.74, 0.36), (0.74, 0)], 0.9),
        ],
    ),
    "p": (
        0.50,
        [
            ([(0.05, -0.3), (0.05, X_)], 1),
            ([(0.05, 0.46), (0.18, 0.59), (0.34, 0.57), (0.46, 0.33), (0.34, 0.09), (0.18, 0.07), (0.05, 0.19)], 0.88),
        ],
    ),
    "o": (0.54, [(ring(0.27, 0.33, 0.225, 0.27), 0.92)]),
    "r": (0.34, [([(0.05, 0), (0.05, X_)], 1), ([(0.06, 0.36), (0.14, 0.54), (0.25, 0.6), (0.36, 0.57)], 0.88)]),
    "t": (0.36, [([(0.14, 0.92), (0.14, 0.2), (0.2, 0.1), (0.36, 0.09)], 0.95), ([(0, 0.585), (0.35, 0.585)], 0.72)]),
    "c": (0.46, [([(0.45, 0.49), (0.34, 0.59), (0.2, 0.58), (0.05, 0.33), (0.18, 0.09), (0.34, 0.075), (0.46, 0.17)], 0.92)]),
    "h": (0.50, [([(0.05, 0), (0.05, 1.02)], 1), ([(0.05, 0.4), (0.14, 0.57), (0.28, 0.6), (0.42, 0.52), (0.45, 0.36), (0.45, 0)], 0.9)]),
    "_": (0.50, [([(0, -0.09), (0.5, -0.09)], 0.68)]),
    "a": (
        0.50,
        [
            ([(0.06, 0.52), (0.2, 0.605), (0.36, 0.57), (0.44, 0.42), (0.44, 0)], 0.9),
            ([(0.44, 0.37), (0.22, 0.36), (0.06, 0.25), (0.08, 0.1), (0.24, 0.075), (0.44, 0.2)], 0.82),
        ],
    ),
    "d": (
        0.50,
        [
            ([(0.45, 0), (0.45, 1.02)], 1),
            ([(0.45, 0.46), (0.32, 0.59), (0.16, 0.57), (0.04, 0.33), (0.16, 0.09), (0.32, 0.07), (0.45, 0.19)], 0.88),
        ],
    ),
    "e": (
        0.50,
        [
            (
                [
                    (0.06, 0.335),
                    (0.45, 0.335),
                    (0.41, 0.51),
                    (0.26, 0.6),
                    (0.1, 0.52),
                    (0.045, 0.33),
                    (0.13, 0.12),
                    (0.3, 0.07),
                    (0.46, 0.15),
                ],
                0.84,
            )
        ],
    ),
    "s": (
        0.42,
        [
            (
                [
                    (0.39, 0.5),
                    (0.28, 0.595),
                    (0.14, 0.58),
                    (0.07, 0.47),
                    (0.16, 0.37),
                    (0.32, 0.3),
                    (0.37, 0.18),
                    (0.27, 0.075),
                    (0.12, 0.075),
                    (0.01, 0.17),
                ],
                0.84,
            )
        ],
    ),
    "2": (
        0.56,
        [
            ([(0.05, 0.72), (0.12, 0.87), (0.29, 0.92), (0.46, 0.82), (0.47, 0.64), (0.34, 0.42), (0.05, 0.1)], 0.95),
            ([(0, L_), (0.57, L_)], 0.78),
        ],
    ),
    "0": (0.60, [(ring(0.3, 0.5, 0.25, 0.405), 0.95)]),
    "4": (0.60, [([(0.43, 0), (0.43, 1)], 0.95), ([(0.45, 0.99), (0.03, 0.31)], 0.76), ([(0, 0.3), (0.62, 0.3)], 0.74)]),
    "'": (0.10, [([(0.06, 0.98), (0.03, 0.7)], 0.95)]),
    ".": (0.12, [([(0.03, 0.09), (0.13, 0.09)], 1.15)]),
    ",": (0.12, [([(0.08, 0.13), (0.0, -0.15)], 1)]),
    "-": (0.4, [([(0.02, 0.4), (0.38, 0.4)], 0.8)]),
}


def stroke(points, w, r):
    """One mark of the flat brush: butt ends, wider at the ends than in the middle."""
    P = even(np.array(points, float) if len(points) == 2 else smooth(points), 0.012)
    t = np.linspace(-1, 1, len(P))
    half = w / 2 * (0.93 + 0.2 * np.abs(t) ** 5 + 0.022 * np.sin(np.linspace(0, r.uniform(2, 5), len(P)) + r.uniform(0, 6)))
    N = normals(P)
    a, b = r.normal(0, 0.05, 2) * w
    T = np.c_[N[:, 1], -N[:, 0]]
    l, q = P + N * half[:, None], P - N * half[:, None]
    l[0] += T[0] * a
    q[0] -= T[0] * a
    l[-1] += T[-1] * b
    q[-1] -= T[-1] * b
    bits = [sharp([l[i], l[i + 1], q[i + 1], q[i]]).buffer(4e-4) for i in range(len(P) - 1) if np.linalg.norm(l[i + 1] - q[i + 1]) > 0]
    return solid(unary_union(bits)), P


def write(text, x, y, size, seed=1, weight=0.215, gap=0.1, word=0.4, wide=1.0, bounce=0.012):
    """Letters as (character, shape, centre lines, Move), set by eye: each one slides left until the air next to it is right.
    Returns them and the x where the line ends. `gap` and `word` in units of `size`."""
    r = np.random.default_rng(seed)
    out = []
    at = x
    last = None
    blank = False
    for ch in text:
        if ch == " ":
            blank = True
            continue
        w, S = G[ch]
        bits = [stroke([(p[0] * wide, p[1]) for p in P], weight * k, r) for P, k in S]
        shape = unary_union([b[0] for b in bits]).buffer(0.008).buffer(-0.008)
        k, turn, up = size * r.normal(1, 0.01), r.normal(0, 0.012), y + r.normal(0, bounce) * size
        if last is None:
            at = x - shape.bounds[0] * size
        else:
            # two stems need air, two open letters eat into each other a little; a comma is measured against the whole height
            tall = lambda g: g.buffer(size * 0.16)
            lo, hi = last.bounds[0], last.bounds[2] + size
            for _ in range(22):
                at = (lo + hi) / 2
                g = Move(at, up, k, turn)(shape)
                near = tall(last).distance(g) + size * 0.16 if tall(last).distance(g) > 0 else last.distance(g)
                body = g.bounds[0] - last.bounds[2]
                if near * 0.62 + max(body, -0.12 * size) * 0.38 > gap * size + (word * size if blank else 0):
                    hi = at
                else:
                    lo = at
        m = Move(at, up, k, turn)
        last = m(shape)
        out.append((ch, last, [m(b[1]) for b in bits], m))
        blank = False
    return out, last.bounds[2]


def letter(wall, item, colour, ink="#23262f", when=(0.66, 0.84), shadow=(-0.045, -0.055), edge=0.022, inside=None, shade=None):
    """Paints one letter: a dropped shadow in ink, the body, then a thin contour that does not quite follow it."""
    from shapely import affinity

    _, g, spine, m = item
    a, b = when
    k = m.k
    if shadow:
        n = 7
        wall.fill(
            unary_union([affinity.translate(g, shadow[0] * k * j / n, shadow[1] * k * j / n) for j in range(1, n + 1)]),
            shade or ink,
            (a, a + (b - a) * 0.5),
            dry=-0.6,
        )
    wall.fill(g, colour, (a + (b - a) * 0.25, b), dry=-0.6)
    wall.keep(g)  # dry below zero: the paint is thick, no pits
    if edge:
        wall.edge(g, edge * max(k, 0.7), ink, (b - 0.06, b + 0.05))
    if inside:  # the light line a sign painter leaves in the middle of a stroke
        for s in spine:
            q = even(s, 0.02)
            n = len(q)
            wall.line(q[int(n * 0.12) : int(n * 0.72)], 0.05 * k, inside, (b, b + 0.08), load=0.75)
