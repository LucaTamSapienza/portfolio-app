"""What they carry, eat, ride and plug in."""

import numpy as np
from figures import DRAW, FACE, PAINT, SKINS, draw_hand, head, shaded
from paint import BONE, BRICK, CELADON, INK, NIGHT, PETROL, ROSE, SAFFRON, SHADE, UMBER
from pen import Move, box, even, limb, melt, oval, poly, sharp, smooth, solid
from shapely import affinity
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

LATE = (0.62, 0.74)
arc = lambda x, y, r, a, b, n=40, ry=None: np.c_[x + np.cos(np.linspace(a, b, n)) * r, y + np.sin(np.linspace(a, b, n)) * (ry or r)]


# --------------------------------------------------------------------------------------------------------- on the table
def plate(w, x, y, r=0.42, rim=BRICK, food=None, seed=0):
    w.fill(oval(x + 0.03, y - 0.05, r * 1.02), SHADE, (0.36, 0.42), dry=0)
    w.shape(oval(x, y, r), "#f1e8d3", 0.042)
    w.edge(oval(x, y, r * 0.9), 0.028, rim, LATE)
    w.edge(oval(x, y, r * 0.68), 0.016, INK, LATE)
    R = np.random.default_rng(seed + 3)
    if food == "pasta":
        w.fill(oval(x, y, r * 0.56), "#e2ab45", FACE)
        for i in range(9):
            a = R.uniform(0, 6.28)
            w.line(
                arc(x + np.cos(a) * r * 0.18, y + np.sin(a) * r * 0.18, r * R.uniform(0.2, 0.36), a, a + 4.6),
                0.03,
                BONE if i % 3 == 0 else INK,
                LATE,
                load=0.85,
            ) if i % 3 != 1 else w.line(arc(x + np.cos(a) * r * 0.2, y + np.sin(a) * r * 0.2, r * 0.3, a, a + 4), 0.035, "#c4812a", LATE)
        for i in range(4):
            a = i * 1.7 + 0.4
            w.fill(oval(x + np.cos(a) * r * 0.28, y + np.sin(a) * r * 0.28, r * 0.11, r * 0.09, a), BRICK, LATE)
    elif food == "olives":
        for i in range(7):
            a = i * 0.9
            q = r * (0.38 if i else 0)
            w.shape(oval(x + np.cos(a) * q, y + np.sin(a) * q, r * 0.15, r * 0.12, a), "#5f7046", 0.02, fill=FACE, draw=LATE)
            w.fill(oval(x + np.cos(a) * q - 0.01, y + np.sin(a) * q + 0.012, r * 0.035), BONE, LATE)
    elif food == "gear":
        gear(w, x, y, r * 0.52, PETROL)
    elif food == "artichoke":
        artichoke(w, x, y - r * 0.1, r * 1.0)


def gear(w, x, y, r, colour, teeth=9, turn=0.2, ink=0.034):
    a = np.linspace(0, 2 * np.pi, teeth * 4, endpoint=False) + turn
    q = np.where(np.arange(teeth * 4) % 4 < 2, r, r * 0.76)
    w.shape(
        sharp(np.c_[x + np.cos(a) * q, y + np.sin(a) * q]).buffer(-0.01).buffer(0.01).difference(oval(x, y, r * 0.28)),
        colour,
        ink,
        fill=FACE,
        draw=LATE,
    )
    w.edge(oval(x, y, r * 0.5), ink * 0.6, INK, LATE)


def artichoke(w, x, y, k):
    """The Roman kind, round, with the stalk on."""
    shaded(w, limb([(x, y - k * 0.75), (x + 0.02, y - k * 0.3)], [0.075 * k / 0.4, 0.08 * k / 0.4]), "#7f8b58", None, w=0.034)
    g = poly(
        [
            (x - 0.42 * k, y - 0.28 * k),
            (x - 0.56 * k, y + 0.1 * k),
            (x - 0.3 * k, y + 0.52 * k),
            (x, y + 0.66 * k),
            (x + 0.3 * k, y + 0.52 * k),
            (x + 0.56 * k, y + 0.1 * k),
            (x + 0.42 * k, y - 0.28 * k),
            (x, y - 0.42 * k),
        ]
    )
    shaded(w, g, "#6f7f4e", "#4f5d3c", (-0.07 * k, 0.05 * k), w=0.042)
    for row, n in ((0.34, 3), (0.12, 4), (-0.12, 3)):
        for i in range(n):
            u = (i - (n - 1) / 2) * 0.27 * k
            w.line(
                smooth(
                    [
                        (x + u - 0.13 * k, y + (row - 0.16) * k),
                        (x + u - 0.09 * k, y + (row + 0.04) * k),
                        (x + u, y + (row + 0.16) * k, "c"),
                        (x + u + 0.09 * k, y + (row + 0.04) * k),
                        (x + u + 0.13 * k, y + (row - 0.16) * k),
                    ]
                ),
                0.026,
                INK,
                LATE,
            )
            w.line([(x + u, y + (row + 0.1) * k), (x + u, y + row * k)], 0.03, "#a9749a" if row > 0 else "#8d9c67", LATE)


def glass(w, x, y, k=1.0, wine=BRICK):
    """An osteria tumbler, seen from the side."""
    g = sharp([(x - 0.15 * k, y + 0.46 * k), (x - 0.115 * k, y), (x + 0.115 * k, y), (x + 0.15 * k, y + 0.46 * k)]).buffer(0.012)
    w.fill(g, "#dfe3cf", PAINT, dry=0, op=0.85)
    w.fill(
        sharp([(x - 0.135 * k, y + 0.3 * k), (x - 0.115 * k, y + 0.05 * k), (x + 0.115 * k, y + 0.05 * k), (x + 0.135 * k, y + 0.3 * k)]),
        wine,
        FACE,
        dry=0,
    )
    w.edge(g, 0.034, INK, DRAW)
    for u in (-0.05, 0.03):
        w.line([(x + u * k, y + 0.06 * k), (x + u * 1.2 * k, y + 0.27 * k)], 0.018, BONE, LATE, load=0.8)


def carafe(w, x, y, k=1.0):
    g = poly(
        [
            (x - 0.1 * k, y + 1.0 * k, "c"),
            (x - 0.08 * k, y + 0.72 * k),
            (x - 0.22 * k, y + 0.45 * k),
            (x - 0.22 * k, y + 0.08 * k),
            (x - 0.17 * k, y, "c"),
            (x + 0.17 * k, y, "c"),
            (x + 0.22 * k, y + 0.08 * k),
            (x + 0.22 * k, y + 0.45 * k),
            (x + 0.08 * k, y + 0.72 * k),
            (x + 0.1 * k, y + 1.0 * k, "c"),
        ]
    )
    w.fill(g, "#dfe3cf", PAINT, dry=0, op=0.85)
    w.fill(g.buffer(-0.02).intersection(box(x - 1, y - 1, x + 1, y + 0.52 * k)), SAFFRON, FACE, dry=0)
    w.edge(g, 0.042)
    w.line([(x - 0.13 * k, y + 0.1 * k), (x - 0.13 * k, y + 0.42 * k)], 0.03, BONE, LATE, load=0.8)


def bread(w, x, y, k=1.0):
    g = poly(
        [
            (x - 0.5 * k, y),
            (x - 0.46 * k, y + 0.2 * k),
            (x - 0.15 * k, y + 0.34 * k),
            (x + 0.22 * k, y + 0.32 * k),
            (x + 0.5 * k, y + 0.16 * k),
            (x + 0.48 * k, y - 0.03 * k),
            (x, y - 0.09 * k),
        ]
    )
    shaded(w, g, "#c98a45", "#94592e", (-0.03, 0.08), w=0.042)
    for i in range(3):
        u = x + (-0.24 + i * 0.24) * k
        w.line(smooth([(u - 0.07 * k, y + 0.08 * k), (u, y + 0.2 * k), (u + 0.1 * k, y + 0.28 * k)]), 0.05, BONE, LATE, load=0.85)


def fork(w, m, colour="#d8d6c8"):
    g = unary_union(
        [
            m(box(-0.9, -0.03, 0.1, 0.03, 0.02)),
            m(poly([(0.06, -0.04), (0.16, -0.1), (0.3, -0.105), (0.3, 0.105), (0.16, 0.1), (0.06, 0.04)])),
            *[m(box(0.27, u - 0.016, 0.56, u + 0.016, 0.01)) for u in (-0.085, -0.028, 0.028, 0.085)],
        ]
    )
    w.shape(solid(g), colour, 0.026, draw=DRAW)


def laptop(w, m, screen=PETROL, lid="#c9ccc0", busy=True):
    """Open, seen from the front. The origin is the middle of the hinge, two units wide."""
    top = m(box(-1.0, 0.06, 1.0, 1.36, 0.08))
    shaded(w, top, lid, None, w=0.045)
    s = m(box(-0.9, 0.16, 0.9, 1.26, 0.03))
    w.fill(s, screen, FACE, dry=0.05)
    w.edge(s, 0.022, INK, LATE)
    base = m(sharp([(-1.0, 0.02), (1.0, 0.02), (1.22, -0.44), (-1.22, -0.44)]).buffer(0.03))
    shaded(w, base, lid, None, w=0.045)
    k = m.k
    for r in range(3):
        y = -0.08 - r * 0.085
        [
            w.fill(
                m(box(-0.88 + i * 0.15 - r * 0.02, y - 0.03, -0.77 + i * 0.15 - r * 0.02 + 0.012, y + 0.025)), INK, LATE, dry=0, rough=0.4
            )
            for i in range(12)
        ]
    w.edge(m(sharp([(-0.24, -0.35), (0.24, -0.35), (0.26, -0.42), (-0.26, -0.42)])), 0.016, INK, LATE)
    if busy:  # lines of code, as far as a brush can write them
        R = np.random.default_rng(5)
        for r, ind in enumerate((0, 1, 1, 2, 2, 1, 0)):
            x = -0.78 + ind * 0.14
            while x < 0.55:
                l = R.uniform(0.1, 0.38)
                w.line(
                    m([(x, 1.12 - r * 0.135), (x + l, 1.12 - r * 0.135)]),
                    0.058 * k,
                    [BONE, SAFFRON, CELADON, ROSE][R.integers(4)],
                    (0.66, 0.8),
                    load=1.1,
                    ends=(0.9, 0.8),
                    shake=0.4,
                )
                x += l + 0.09
                x += 9 if R.random() < 0.26 else 0


def cheese(w, x, y, k=1.0):
    shaded(
        w,
        sharp([(x - 0.4 * k, y), (x + 0.36 * k, y - 0.06 * k), (x + 0.4 * k, y + 0.2 * k), (x - 0.4 * k, y + 0.3 * k)]).buffer(0.015),
        "#ecd9a0",
        None,
        w=0.04,
    )
    w.fill(
        sharp([(x + 0.3 * k, y - 0.05 * k), (x + 0.36 * k, y - 0.055 * k), (x + 0.4 * k, y + 0.19 * k), (x + 0.34 * k, y + 0.2 * k)]),
        INK,
        LATE,
    )
    w.dots(
        sharp([(x - 0.38 * k, y + 0.02), (x + 0.3 * k, y - 0.03), (x + 0.33 * k, y + 0.19 * k), (x - 0.38 * k, y + 0.28 * k)]),
        INK,
        0.075,
        0.012,
        0.008,
        (1, 0),
        0.6,
        LATE,
    )


def lemon(w, x, y, r=0.17):
    w.shape(oval(x, y, r), SAFFRON, 0.034)
    w.fill(oval(x, y, r * 0.74), "#f3e6b0", FACE)
    [w.line([(x, y), (x + np.cos(a) * r * 0.7, y + np.sin(a) * r * 0.7)], 0.018, SAFFRON, LATE) for a in np.arange(8) * np.pi / 4]


def braces(w, x, y, k=0.5, colour="#c98a45"):
    """Biscuits, for those who miss them."""
    for s in (-1, 1):
        shaded(
            w,
            limb(
                [
                    (x + s * 0.16 * k, y + 0.5 * k),
                    (x + s * 0.32 * k, y + 0.42 * k),
                    (x + s * 0.32 * k, y + 0.14 * k),
                    (x + s * 0.46 * k, y),
                    (x + s * 0.32 * k, y - 0.14 * k),
                    (x + s * 0.32 * k, y - 0.42 * k),
                    (x + s * 0.16 * k, y - 0.5 * k),
                ],
                [0.075 * k] * 7,
            ),
            colour,
            None,
            w=0.03,
        )


def driver(w, m):
    shaded(w, m(box(0, -0.03, 0.52, 0.03, 0.01)), "#d8d6c8", None, w=0.026)
    shaded(w, m(box(-0.42, -0.08, 0.02, 0.08, 0.05)), BRICK, "#8a2f20", (-0.0, 0.04), w=0.036)
    w.line(m([(-0.34, 0.02), (-0.06, 0.02)]), 0.02, BONE, LATE)


def cable(w, pts, colour=INK, thick=0.07, when=(0.6, 0.84), light=BONE):
    """The one line that crosses the whole wall."""
    P = smooth(pts)
    w.line(P, thick + 0.035, INK if colour != INK else BONE, when, load=1.35, ends=(1, 1), shake=0.3)
    w.line(P, thick, colour, (when[0] + 0.02, when[1] + 0.03), load=1.35, ends=(1, 1), shake=0.3)
    w.line(P + [0, thick * 0.22], thick * 0.2, light, (when[0] + 0.06, when[1] + 0.06), load=0.75, shake=0.5) if light else None


def cat(w, m, coat="#a3825a", dark="#4a382c", w_=0.05):
    """A tabby who walks off with a fish and looks straight at you."""
    k = m.k
    tail = limb([(-0.92, 0.86), (-1.2, 1.0), (-1.38, 1.32), (-1.3, 1.68), (-1.05, 1.82)], [0.1, 0.1, 0.105, 0.11, 0.1])
    far = [
        limb([(0.55, 0.62), (0.72, 0.32), (0.86, 0.08)], [0.15, 0.1, 0.085]),
        limb([(-0.62, 0.6), (-0.52, 0.32), (-0.62, 0.08)], [0.2, 0.1, 0.085]),
    ]
    near = [
        limb([(0.38, 0.66), (0.3, 0.34), (0.22, 0.07)], [0.17, 0.115, 0.09]),
        limb([(-0.74, 0.68), (-0.98, 0.36), (-1.02, 0.07)], [0.24, 0.115, 0.09]),
    ]
    paws = [
        poly([(x - 0.1, y - 0.02), (x - 0.09, y + 0.1), (x + 0.08, y + 0.11), (x + 0.2, y + 0.04), (x + 0.2, y - 0.04), (x, y - 0.055)])
        for x, y in ((0.88, 0.04), (-0.6, 0.04), (0.24, 0.03), (-1.0, 0.03))
    ]
    for g, p in zip(far, paws[:2]):
        shaded(w, m(solid(unary_union([g, p]))), "#7c6144", None, w=w_)
    body = poly(
        [
            (-1.0, 0.78),
            (-0.98, 1.02),
            (-0.72, 1.13),
            (-0.2, 1.07),
            (0.25, 1.12),
            (0.62, 1.24),
            (0.84, 1.1),
            (0.8, 0.78),
            (0.6, 0.56),
            (0.1, 0.52),
            (-0.4, 0.56),
            (-0.8, 0.5),
        ]
    )
    whole = melt(unary_union([body, tail, *near, *paws[2:]]), 0.05)
    G = m(whole)
    shaded(w, G, coat, "#7c6144", (-0.05 * k, 0.09 * k), w=w_)
    w.fill(m(poly([(0.7, 0.6), (0.1, 0.535), (-0.4, 0.575), (-0.1, 0.66), (0.4, 0.7), (0.72, 0.82)])), BONE, FACE, dry=0.1, op=0.9)
    inside = G.buffer(-w_ * 0.5)
    cut = lambda pts, r: w.fill(m(limb(pts, r)).intersection(inside), dark, LATE, dry=0.1)
    for x, l, s in (
        (-0.78, 0.36, -0.06),
        (-0.58, 0.34, -0.03),
        (-0.37, 0.32, 0),
        (-0.16, 0.32, 0.02),
        (0.05, 0.33, 0.04),
        (0.25, 0.34, 0.05),
    ):
        cut([(x, 1.2), (x + s, 1.0), (x + s * 2.4 - 0.02, 1.12 - l - 0.06)], [0.05, 0.042, 0.008])
    for i, (x, y, dx, dy) in enumerate(
        ((-1.12, 0.95, 0.07, 0.12), (-1.28, 1.1, 0.13, 0.06), (-1.36, 1.28, 0.14, 0), (-1.35, 1.47, 0.14, -0.03), (-1.26, 1.66, 0.1, -0.11))
    ):
        cut([(x - dx, y + dy * -1), (x + dx, y + dy)], [0.036, 0.036])
    cut([(-1.12, 1.92), (-1.0, 1.8), (-1.06, 1.7)], [0.12, 0.1, 0.1])
    for a, b in (
        ((0.16, 0.4), (0.42, 0.44)),
        ((0.14, 0.27), (0.38, 0.3)),
        ((-1.12, 0.46), (-0.8, 0.5)),
        ((-1.12, 0.3), (-0.86, 0.34)),
        ((-1.02, 0.62), (-0.62, 0.7)),
    ):
        cut([a, b], [0.032, 0.024])
    for x in (0.18, 0.25, -1.06, -0.99):
        w.line(m([(x + 0.06, 0.0), (x + 0.05, 0.06)]), 0.022, INK, LATE)
    # the head, turned to whoever rides past
    h = lambda P: P + np.array([0.98, 1.36]) if isinstance(P, np.ndarray) else affinity.translate(P, 0.98, 1.36)
    skull = poly(
        [
            (-0.36, 0.02),
            (-0.35, 0.2),
            (-0.375, 0.5, "c"),
            (-0.17, 0.345),
            (0, 0.365),
            (0.17, 0.345),
            (0.375, 0.5, "c"),
            (0.35, 0.2),
            (0.36, 0.02),
            (0.27, -0.17),
            (0.12, -0.27),
            (-0.12, -0.27),
            (-0.27, -0.17),
        ]
    )
    S = m(h(skull))
    shaded(w, S, coat, "#7c6144", (-0.04 * k, 0.05 * k), w=w_, fill=FACE, draw=LATE)
    w.fill(
        m(h(poly([(0, 0.03), (-0.13, -0.05), (-0.2, -0.17), (-0.1, -0.25), (0.1, -0.25), (0.2, -0.17), (0.13, -0.05)]))), BONE, LATE, dry=0
    )
    for s in (-1, 1):
        q = lambda pts: m(h(np.array(pts, float) * [s, 1]))
        w.fill(m(h(affinity.scale(sharp([(-0.33, 0.4), (-0.31, 0.25), (-0.2, 0.32)]), s, 1, origin=(0, 0)))), ROSE, LATE, dry=0)
        e = m(h(affinity.scale(poly([(-0.255, 0.1, "c"), (-0.17, 0.165), (-0.075, 0.085, "c"), (-0.15, 0.035)]), s, 1, origin=(0, 0))))
        w.shape(e, "#d7c14b", 0.03 * k / 0.9, fill=LATE, draw=(0.68, 0.8))
        w.fill(m(h(oval(-0.155 * s, 0.1, 0.024, 0.052))), INK, (0.7, 0.8), dry=0)
        w.line(q([(-0.1, 0.2), (-0.085, 0.34)]), 0.036 * k, dark, (0.7, 0.8))
        w.line(q([(-0.2, 0.23), (-0.2, 0.33)]), 0.034 * k, dark, (0.7, 0.8))
        w.line(q([(-0.35, 0.08), (-0.24, 0.045)]), 0.032 * k, dark, (0.7, 0.8))
        w.line(q([(-0.34, -0.03), (-0.22, -0.035)]), 0.03 * k, dark, (0.7, 0.8))
        for j in range(3):
            w.line(
                q([(-0.17, -0.1 - j * 0.025), (-0.36, -0.06 - j * 0.06), (-0.52, -0.05 - j * 0.09)]),
                0.013 * k,
                BONE,
                (0.76, 0.86),
                load=1.1,
            )
    w.fill(m(h(poly([(-0.045, 0.012), (0.045, 0.012), (0, -0.045)]))), ROSE, (0.7, 0.8), dry=0)
    w.line(m(h(np.array([(0, 0.2), (0, 0.35)]))), 0.034 * k, dark, (0.7, 0.8))
    fish(w, Move(*m(h(np.array([[0.0, -0.2]])))[0], 0.62 * k, 0.1))
    w.line(m(h(smooth([(-0.13, -0.12), (-0.05, -0.1), (0, -0.06), (0.05, -0.1), (0.13, -0.12)]))), 0.026 * k, INK, (0.76, 0.86))
    return G


def fish(w, m, colour="#8fb0b4", back=PETROL):
    k = m.k
    g = poly(
        [
            (0.78, 0.02),
            (0.6, 0.17),
            (0.2, 0.24),
            (-0.25, 0.16),
            (-0.55, 0.045),
            (-0.86, 0.26, "c"),
            (-0.79, 0.0),
            (-0.88, -0.24, "c"),
            (-0.55, -0.05),
            (-0.2, -0.16),
            (0.25, -0.2),
            (0.6, -0.12),
        ]
    )
    shaded(w, m(g), colour, None, w=0.042, fill=(0.64, 0.7), draw=(0.7, 0.8))
    w.fill(
        m(g.buffer(-0.02).intersection(poly([(0.75, 0.06), (0.5, 0.07), (0, 0.06), (-0.6, 0.04), (-0.6, 0.4), (0.8, 0.4)]))),
        back,
        (0.68, 0.74),
        dry=0.1,
    )
    w.shape(m(oval(0.55, 0.05, 0.055)), BONE, 0.022, fill=(0.72, 0.76), draw=(0.74, 0.8))
    w.fill(m(oval(0.555, 0.05, 0.022)), INK, (0.76, 0.8), dry=0)
    w.line(m(smooth([(0.4, 0.17), (0.34, 0.0), (0.4, -0.15)])), 0.028, INK, (0.72, 0.82))
    for i in range(3):
        x = 0.2 - i * 0.19
        w.line(m(smooth([(x, 0.09), (x - 0.05, 0), (x, -0.09)])), 0.02, INK, (0.74, 0.84), load=0.8)


# ----------------------------------------------------------------------------------------------------------- the riders
def wheel(w, x, y, r, tyre=INK, spokes=14, rim=BONE):
    w.fill(oval(x, y, r), tyre, PAINT, dry=0.05)
    w.fill(oval(x, y, r * 0.74), SAFFRON, FACE)
    w.edge(oval(x, y, r * 0.74), 0.03, rim, DRAW)
    w.edge(oval(x, y, r * 0.97), 0.02, "#4a4d57", LATE)
    for i in range(spokes):
        a = i / spokes * 2 * np.pi + 0.1
        w.line(
            [(x + np.cos(a) * r * 0.16, y + np.sin(a) * r * 0.16), (x + np.cos(a + 0.32) * r * 0.7, y + np.sin(a + 0.32) * r * 0.7)],
            0.03,
            INK,
            LATE,
            ends=(1, 0.7),
        )
    w.shape(oval(x, y, r * 0.2), BRICK, 0.032, fill=LATE, draw=LATE)


def side_laptop(w, x, y, k=1.0, glow=CELADON):
    """From the side: a thin wedge and the light it throws on a face."""
    hinge = np.array([x + 0.46 * k, y])
    w.shape(solid(LineString([(x, y), tuple(hinge)]).buffer(0.036 * k + 0.01, cap_style=2)), "#c9ccc0", 0.026, fill=FACE, draw=LATE)
    w.shape(
        solid(LineString([tuple(hinge), tuple(hinge + [0.13 * k, 0.5 * k])]).buffer(0.03 * k + 0.01, cap_style=2)),
        "#c9ccc0",
        0.026,
        fill=FACE,
        draw=LATE,
    )


def rider(w, x, y, k, cloth, trousers, face, bars=None, lap=True, lean=0.12):
    """Sits at x, y. Looks ahead, works on the back of whoever sits in front."""
    c, cd = cloth
    P = lambda *a: [(x + p[0] * k, y + p[1] * k, *p[2:]) for p in a]
    F = (0.34, 0.46)
    if lap and bars is None:
        w.fill(sharp(P((1.15, 0.56), (1.27, 1.0), (0.2, 1.86), (0.2, 1.1))), CELADON, (0.3, 0.4), dry=0.3, op=0.5)
    leg = limb(P((0, 0.14), (0.52, 0.16), (0.62, -0.12), (0.56, -0.62)), [0.19 * k, 0.165 * k, 0.14 * k, 0.1 * k])
    shaded(w, leg, trousers[0], trousers[1], (-0.03, 0.07), w=0.042, fill=F)
    shoe = poly(P((0.44, -0.62), (0.45, -0.8), (0.66, -0.82), (0.9, -0.8), (0.86, -0.7), (0.68, -0.6)))
    shaded(w, shoe, BONE, None, w=0.036, fill=F)
    top = np.array([x + (lean + 0.02) * k, y + 0.98 * k])
    body = poly(
        P(
            (-0.27, 0.0),
            (-0.25, 0.4),
            (-0.17 + lean * 0.7, 0.82),
            (-0.02 + lean, 1.02),
            (0.14 + lean, 0.98),
            (0.27 + lean * 0.8, 0.74),
            (0.27, 0.4),
            (0.24, 0.0),
            (0, -0.06),
        )
    )
    shaded(w, body, c, cd, (-0.06, 0.05), w=0.045, fill=F)
    head(w, Move(top[0] - 0.12 * k, top[1] - 0.02 * k, 0.86 * k, -0.05), w=0.036, **face)
    collar = limb(P((-0.1 + lean, 0.95), (0.05 + lean, 0.9), (0.2 + lean, 0.97)), [0.075 * k] * 3)
    shaded(w, collar, c, None, w=0.034, fill=LATE, draw=(0.7, 0.78))
    sh = P((0.03 + lean, 0.8))[0]
    to = bars if bars is not None else (x + 0.86 * k, y + 0.60 * k)
    mid = ((sh[0] + to[0]) / 2 - 0.02 * k, (sh[1] + to[1]) / 2 - 0.2 * k)
    if lap and bars is None:
        side_laptop(w, x + 0.72 * k, y + 0.5 * k, k)
    v = np.array(to) - np.array(mid)
    L = np.linalg.norm(v)
    wrist = np.array(mid) + v * (1 - 0.2 * k / L) if L > 0.2 * k else np.array(mid)
    draw_hand(
        w,
        Move(*wrist, 0.15 * k, np.arctan2(v[1], v[0]) + (0.25 if bars is None else 0)),
        face.get("skin", "olive"),
        "type" if bars is None else "fist",
        w=0.028,
        nails=False,
        fill=(0.5, 0.6),
        draw=(0.66, 0.78),
    )
    arm = limb([sh, mid, tuple(np.array(wrist) + v / L * 0.02)], [0.14 * k, 0.125 * k, 0.09 * k])
    shaded(w, arm, c, cd, (-0.03, 0.05), w=0.042, fill=(0.48, 0.58), draw=(0.64, 0.76))


def scooter(w, x0, x1, y, colour=BRICK, dark="#8a2f20", r=0.56):
    """As long as it takes. `x0`, `x1`: the axles."""
    seat = y + 1.02
    wheel(w, x0, y + r, r)
    wheel(w, x1, y + r, r)
    fork_ = limb([(x1, y + r), (x1 - 0.34, y + 1.3), (x1 - 0.62, y + 2.02)], [0.07, 0.08, 0.07])
    shaded(w, fork_, "#c9ccc0", None, w=0.04)
    body = poly(
        [
            (x0 - 0.95, y + 1.0),
            (x0 - 0.8, y + 1.18),
            (x0 - 0.2, y + 1.16),
            (x1 - 2.6, y + 1.1),
            (x1 - 2.2, y + 0.92),
            (x1 - 2.0, y + 0.62),
            (x1 - 1.72, y + 0.5),
            (x1 - 1.1, y + 0.52),
            (x1 - 0.92, y + 0.8),
            (x1 - 0.84, y + 1.5),
            (x1 - 0.8, y + 1.98),
            (x1 - 0.5, y + 2.02),
            (x1 - 0.42, y + 1.5),
            (x1 - 0.3, y + 1.14),
            (x1 - 0.66, y + 0.5),
            (x1 - 1.0, y + 0.27),
            (x1 - 2.4, y + 0.27),
            (x1 - 2.75, y + 0.55),
            (x0 + 0.85, y + 0.5),
            (x0 + 0.62, y + 0.82),
            (x0, y + 1.0),
            (x0 - 0.55, y + 0.86),
        ]
    )
    shaded(w, body, colour, dark, (-0.03, 0.11), w=0.055)
    w.fill(limb([(x0 - 0.5, y + 1.05), (x1 - 2.7, y + 0.99)], [0.022, 0.022]), BONE, LATE)
    guard = poly(
        [
            (x1 - 0.64, y + 0.86),
            (x1 - 0.42, y + 1.2),
            (x1, y + 1.27),
            (x1 + 0.4, y + 1.12),
            (x1 + 0.6, y + 0.78),
            (x1 + 0.34, y + 0.98),
            (x1, y + 1.08),
            (x1 - 0.36, y + 1.0),
        ]
    )
    shaded(w, guard, colour, None, w=0.045)
    s = poly(
        [
            (x0 - 0.7, y + 1.17),
            (x0 - 0.55, y + 1.33),
            (x0, y + 1.34),
            (x1 - 2.7, y + 1.27),
            (x1 - 2.45, y + 1.14),
            (x1 - 2.7, y + 1.07),
            (x0 - 0.2, y + 1.12),
        ]
    )
    shaded(w, s, INK, None, w=0.03)
    w.line([(x0 - 0.4, y + 1.28), (x1 - 2.9, y + 1.215)], 0.022, "#5b5e68", LATE)
    lamp = poly([(x1 - 0.55, y + 1.78), (x1 - 0.28, y + 1.84), (x1 - 0.2, y + 2.02), (x1 - 0.3, y + 2.18), (x1 - 0.62, y + 2.2)])
    shaded(w, lamp, SAFFRON, None, w=0.042, fill=FACE)
    w.line(smooth([(x1 - 0.62, y + 2.12), (x1 - 0.8, y + 2.24), (x1 - 1.06, y + 2.2)]), 0.085, INK, LATE, ends=(1, 1))
    w.shape(oval(x0 - 0.93, y + 1.06, 0.075, 0.1), "#e4573a", 0.03, fill=FACE)
    return seat


# ---------------------------------------------------------------------------------------------------------- the relay
def flame(w, x, y, k=1.0, turn=0.5):
    m = Move(x, y, k, turn)
    f = lambda s: m(
        affinity.scale(
            poly(
                [
                    (0, -0.05),
                    (0.24, 0.1),
                    (0.29, 0.38),
                    (0.15, 0.62),
                    (0.16, 0.86),
                    (0.02, 1.16, "c"),
                    (-0.05, 0.86),
                    (-0.2, 0.7),
                    (-0.19, 0.5),
                    (-0.3, 0.62, "c"),
                    (-0.31, 0.3),
                    (-0.2, 0.06),
                ]
            ),
            s,
            s,
            origin=(0, 0),
        )
    )
    shaded(w, f(1), BRICK, None, w=0.045, fill=(0.5, 0.6), draw=(0.66, 0.78))
    w.fill(f(0.68), SAFFRON, (0.58, 0.68))
    w.fill(f(0.36), BONE, (0.64, 0.74))


def torch(w, x, y, turn, k=1.0, fire=True):
    """Held at the origin, the cup is .62 away."""
    m = Move(x, y, k, turn)
    shaded(
        w,
        m(sharp([(-0.42, -0.045), (0.5, -0.085), (0.5, 0.085), (-0.42, 0.045)]).buffer(0.01)),
        UMBER,
        None,
        w=0.036,
        fill=(0.5, 0.58),
        draw=(0.64, 0.74),
    )
    shaded(
        w,
        m(sharp([(0.44, -0.12), (0.68, -0.17), (0.68, 0.17), (0.44, 0.12)]).buffer(0.012)),
        "#c9ccc0",
        None,
        w=0.036,
        fill=(0.52, 0.6),
        draw=(0.64, 0.76),
    )
    [w.line(m([(q, -0.06), (q, 0.06)]), 0.028, SAFFRON, (0.66, 0.76)) for q in (-0.32, 0.1, 0.2)]
    if fire:
        q = m([(0.68, 0)])[0]
        flame(w, *q, k * 0.82, turn - np.pi / 2 + 0.45)
    return m([(-0.42, 0)])[0]


def runner(w, x, y, k, face, shirt, shorts, phase=0, back=None, front=None):
    """Hips at x, y. `back`, `front`: where the two hands go, relative to the hips."""
    skin = SKINS[face["skin"]]
    P = lambda *a: [(x + p[0] * k, y + p[1] * k, *p[2:]) for p in a]
    F = (0.34, 0.48)
    legs = (
        [[(0.06, 0.0), (0.64, -0.02), (0.60, -0.66)], [(-0.02, 0.0), (-0.34, -0.58), (-1.0, -0.52)]]
        if phase % 2 == 0
        else [[(0.06, 0.0), (0.52, -0.34), (0.84, -0.88)], [(-0.02, 0.0), (-0.30, -0.60), (-0.92, -0.86)]]
    )

    def foot(a, turn):
        m = Move(x + a[0] * k, y + a[1] * k, k, turn)
        g = m(poly([(-0.1, 0.06), (-0.11, -0.13), (0.05, -0.15), (0.33, -0.14), (0.35, -0.05), (0.16, 0.02), (0.09, 0.08)]))
        shaded(w, g, BONE, None, w=0.036, fill=F)
        w.line(m([(-0.1, -0.115), (0.33, -0.11)]), 0.04, BRICK, LATE, ends=(1, 1))

    def leg(L, turn, far):
        g = limb(P(*L), [0.19 * k, 0.145 * k, 0.08 * k])
        foot(L[-1], turn)
        shaded(w, g, skin[1] if far else skin[0], None if far else skin[1], (-0.03, 0.06), w=0.045, fill=F)
        s = limb(P(L[0], tuple(np.array(L[0]) * 0.42 + np.array(L[1]) * 0.58)), [0.225 * k, 0.2 * k])
        shaded(w, s, shorts[1] if far else shorts[0], None, w=0.042, fill=F)

    def arm(to, far):
        sh = np.array([0.30, 0.84])
        to = np.array(to, float)
        v = to - sh
        n = np.array([v[1], -v[0]]) / max(np.linalg.norm(v), 0.1)
        mid = sh + v * 0.48 + n * 0.15 * (1 if v[0] > 0 else -1)
        pts = P(sh, mid, to)
        g = limb(pts, [0.105 * k, 0.09 * k, 0.062 * k])
        shaded(
            w,
            g,
            skin[1] if far else skin[0],
            None if far else skin[1],
            (-0.02, 0.05),
            w=0.042,
            fill=F if far else (0.46, 0.56),
            draw=DRAW if far else (0.62, 0.74),
        )
        s = limb(P(sh, sh + (mid - sh) * 0.6), [0.15 * k, 0.13 * k])
        shaded(w, s, shirt[1] if far else shirt[0], None, w=0.042, fill=F if far else (0.48, 0.58), draw=DRAW if far else (0.64, 0.76))
        return np.array(pts[-1][:2]), np.array(pts[-1][:2]) - np.array(pts[1][:2])

    ends = {}
    if back is not None:
        ends["back"] = arm(back, True)
    leg(legs[1], -1.15 if phase % 2 == 0 else -0.75, True)
    body = poly(
        P((-0.2, -0.04), (-0.13, 0.34), (0.0, 0.78), (0.16, 0.98), (0.38, 0.98), (0.48, 0.78), (0.42, 0.4), (0.26, 0.0), (0.02, -0.1))
    )
    shaded(w, body, shirt[0], shirt[1], (-0.07, 0.05), w=0.048, fill=F)
    leg(legs[0], 0.22 if phase % 2 == 0 else 0.42, False)
    w.fill(body.buffer(-0.035).intersection(sharp(P((-0.5, 0.42), (0.9, 0.3), (0.9, 0.44), (-0.5, 0.56)))), BONE, LATE)
    head(w, Move(x + 0.13 * k, y + 0.92 * k, 0.8 * k, -0.1), w=0.036, **face)
    if front is not None:
        ends["front"] = arm(front, False)
    return ends


def grip(w, end, skin, k, pose="fist", turn=0.0, far=False):
    """The hand at the end of an arm drawn by `runner`."""
    p, d = end
    a = np.arctan2(d[1], d[0]) + turn
    draw_hand(
        w,
        Move(*(p - np.array([np.cos(a), np.sin(a)]) * 0.03 * k), 0.2 * k, a),
        skin,
        pose,
        w=0.03,
        nails=False,
        fill=(0.58, 0.66) if not far else (0.4, 0.5),
        draw=(0.7, 0.8) if not far else DRAW,
    )
    return p + np.array([np.cos(a), np.sin(a)]) * 0.17 * k


def diner(w, x, y, k, cloth, face, flip=False):
    """Somebody behind the table: shoulders and a profile."""
    m = Move(x, y, k, 0, flip)
    shaded(
        w,
        m(
            poly(
                [
                    (-0.62, -0.95, "c"),
                    (-0.66, -0.35),
                    (-0.5, -0.05),
                    (-0.16, 0.08),
                    (0.24, 0.08),
                    (0.5, -0.06),
                    (0.66, -0.36),
                    (0.62, -0.95, "c"),
                ]
            )
        ),
        cloth[0],
        cloth[1],
        ((-0.09 if not flip else 0.09) * k, 0.05 * k),
        w=0.05,
        fill=(0.34, 0.46),
    )
    head(w, Move(x + (-0.16 if not flip else 0.16) * k, y - 0.02 * k, 1.02 * k, 0, flip), w=0.042, **face)
    shaded(w, m(limb([(-0.16, 0.04), (0.06, -0.04), (0.27, 0.05)], [0.07] * 3)), cloth[0], None, w=0.036, fill=LATE, draw=(0.7, 0.78))


# --------------------------------------------------------------------------------------------------------- the last yard
def plug(w, m, shell=BONE, dark=SHADE):
    """Three pins in a line, the Italian way. The pins point along +x and end at the origin."""
    for y in (-0.38, 0, 0.38):
        shaded(w, m(box(-0.62, y - 0.075, 0, y + 0.075, 0.07)), "#d9b25a", "#a77a2c", (-0.0, 0.06 * m.k), w=0.042)
        w.fill(m(box(-0.62, y - 0.075, -0.38, y + 0.075)), INK, FACE, dry=0)
    g = m(
        poly(
            [
                (-0.6, 0.62, "c"),
                (-0.6, -0.62, "c"),
                (-1.0, -0.66),
                (-1.5, -0.5),
                (-1.9, -0.2),
                (-2.05, -0.13, "c"),
                (-2.05, 0.13, "c"),
                (-1.9, 0.2),
                (-1.5, 0.5),
                (-1.0, 0.66),
            ]
        )
    )
    shaded(w, g, shell, dark, (-0.05, 0.16), w=0.062)
    for i in range(4):
        x = -1.02 - i * 0.15
        h = 0.44 - i * 0.07
        w.line(m(smooth([(x, h), (x - 0.05, 0), (x, -h)])), 0.045, INK, LATE)
    for i in range(3):
        w.shape(m(box(-2.32 + i * 0.1, -0.11, -2.25 + i * 0.1, 0.11, 0.02)), INK, 0.0, fill=FACE)


def socket(w, x, y, k=1.0, face="#f1e8d3"):
    g = box(x - 0.82 * k, y - 1.3 * k, x + 0.82 * k, y + 1.3 * k, 0.16 * k)
    w.fill(affinity.translate(g, 0.1, -0.12), INK, (0.34, 0.42), dry=0.05)
    shaded(w, g, face, SHADE, (-0.09, 0.1), w=0.065)
    i = box(x - 0.52 * k, y - 0.98 * k, x + 0.52 * k, y + 0.98 * k, 0.1 * k)
    w.edge(i, 0.036, INK, LATE)
    for d in (-0.58, 0, 0.58):
        w.shape(oval(x, y + d * k, 0.15 * k), INK, 0.03, fill=FACE, draw=LATE)
        w.line(arc(x, y + d * k, 0.19 * k, -0.6, 1.9), 0.03, SAFFRON, (0.72, 0.82))
    for d in (-1.13, 1.13):
        w.shape(oval(x, y + d * k, 0.06 * k), "#c9ccc0", 0.026, fill=FACE, draw=LATE)
        w.line([(x - 0.04 * k, y + d * k - 0.03), (x + 0.04 * k, y + d * k + 0.03)], 0.02, INK, LATE)
