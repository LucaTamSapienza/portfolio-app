"""Who is on the wall: hands, profiles, runners, a cat, a very long scooter. Flat colour, one darker tone on the side away from
the sun, a brush line around. The faces look sideways with one almond eye, as they have done around here for 2500 years."""

import numpy as np
from paint import BONE, BRICK, CELADON, INK, NIGHT, PETROL, ROSE, SAFFRON, SHADE, UMBER
from pen import Move, box, even, limb, lines, melt, oval, poly, sharp, smooth, solid
from shapely import affinity
from shapely.geometry import LineString
from shapely.ops import unary_union

SKINS = {
    "dark": ("#6b3d2a", "#4c2a20", "#a5694c"),
    "brown": ("#9c5b3b", "#763f2a", "#c98a62"),
    "olive": ("#c98a5c", "#a0613d", "#e6b68c"),
    "rose": ("#dd9b7c", "#b96d50", "#f0c6a8"),
    "pale": ("#e9bf9c", "#c58d6b", "#f6dfc6"),
}
PAINT, FACE, DRAW = (0.32, 0.46), (0.44, 0.54), (0.52, 0.68)


def shaded(wall, g, colour, dark=None, off=(-0.05, 0.05), w=0.05, ink=INK, fill=PAINT, draw=DRAW, **k):
    """A shape, its shadow side (what is left when the shape slides towards the light), its contour."""
    wall.fill(g, colour, fill, **k)
    if dark:
        d = g.difference(affinity.translate(g, *off)).buffer(-0.006).buffer(0.006)
        if not d.is_empty:
            wall.fill(d, dark, (fill[1] - 0.04, fill[1] + 0.06), dry=0.1)
    if w:
        wall.edge(g, w, ink, draw)


# ---------------------------------------------------------------------------------------------------------------- hands
# The wrist is at the origin, the hand points along +x, the thumb is up. A palm is one unit wide.
def _finger(base, turn, long, r=0.15, bend=0.0, tip=0.8):
    a = np.radians(turn)
    b = a + np.radians(bend)
    p0 = np.array(base, float)
    p1 = p0 + long * 0.45 * np.array([np.cos(a), np.sin(a)])
    p2 = p1 + long * 0.32 * np.array([np.cos((a + b) / 2), np.sin((a + b) / 2)])
    p3 = p2 + long * 0.23 * np.array([np.cos(b), np.sin(b)])
    return limb([tuple(p0), tuple(p1), tuple(p2), tuple(p3)], [r, r * 1.0, r * 0.93, r * tip]), p3, b, r * tip


def hand(pose="open", spread=1.0):
    """Palm, fingers from the farthest to the nearest, nails (centre, direction, size)."""
    F = lambda *a, **k: _finger(*a, **k)
    if pose == "open":
        palm = poly(
            [
                (-0.1, 0.27),
                (0.3, 0.4),
                (0.72, 0.5),
                (1.05, 0.47),
                (1.16, 0.2),
                (1.13, -0.2),
                (1.0, -0.5),
                (0.6, -0.52),
                (0.25, -0.38),
                (-0.1, -0.27),
            ]
        )
        fs = [
            F((0.92, -0.36), -15 * spread, 0.72, 0.135),
            F((1.02, -0.13), -5 * spread, 0.92, 0.15),
            F((1.05, 0.11), 2 * spread, 1.0, 0.155),
            F((1.0, 0.34), 10 * spread, 0.9, 0.15),
            F((0.3, 0.28), 48, 0.98, 0.175, bend=-34, tip=0.78),
        ]
    elif pose == "reach":  # palm down, fingers a little curled, the index ahead
        palm = poly(
            [
                (-0.1, 0.27),
                (0.3, 0.4),
                (0.72, 0.5),
                (1.05, 0.45),
                (1.15, 0.2),
                (1.1, -0.2),
                (0.96, -0.48),
                (0.6, -0.52),
                (0.25, -0.38),
                (-0.1, -0.27),
            ]
        )
        fs = [
            F((0.88, -0.36), -18, 0.52, 0.135, bend=-25),
            F((1.0, -0.13), -8, 0.68, 0.15, bend=-18),
            F((1.04, 0.11), 0, 0.78, 0.155, bend=-10),
            F((1.0, 0.34), 7, 0.86, 0.15, bend=-6),
            F((0.3, 0.28), 40, 0.92, 0.175, bend=-30, tip=0.78),
        ]
    elif pose == "pinch":  # thumb and index meet at (1.72, .5)
        palm = poly(
            [
                (-0.1, 0.27),
                (0.3, 0.42),
                (0.7, 0.52),
                (1.0, 0.46),
                (1.12, 0.2),
                (1.08, -0.2),
                (0.95, -0.46),
                (0.6, -0.5),
                (0.25, -0.38),
                (-0.1, -0.27),
            ]
        )
        fs = [
            F((0.88, -0.32), -34, 0.74, 0.13, bend=-20),
            F((1.0, -0.1), -20, 0.86, 0.145, bend=-18),
            F((1.02, 0.1), -8, 0.92, 0.15, bend=-16),
        ]
        fs += [
            (limb([(0.98, 0.3), (1.42, 0.24), (1.68, 0.36), (1.76, 0.52)], [0.15, 0.145, 0.135, 0.115]), np.array([1.75, 0.5]), 1.1, 0.115),
            (limb([(0.3, 0.3), (0.72, 0.72), (1.2, 0.82), (1.64, 0.66)], [0.18, 0.17, 0.15, 0.12]), np.array([1.62, 0.67]), -0.35, 0.12),
        ]
    elif pose == "fist":  # around a bar that runs along y through (.86, 0): back of the hand on the left, four fingers coming round
        palm = poly(
            [
                (-0.1, 0.27),
                (0.25, 0.42),
                (0.62, 0.56),
                (0.95, 0.54),
                (1.05, 0.2),
                (1.02, -0.3),
                (0.9, -0.56),
                (0.55, -0.56),
                (0.2, -0.4),
                (-0.1, -0.27),
            ]
        )
        fs = [
            (limb([(0.72, y), (1.12, y + 0.01), (1.2, y - 0.005)], [r, r, r * 0.95]), np.array([1.2, y]), 0.0, 0)
            for y, r in ((-0.44, 0.135), (-0.17, 0.148), (0.12, 0.152), (0.41, 0.15))
        ]
        fs += [
            (limb([(0.3, 0.42), (0.62, 0.74), (1.0, 0.72), (1.24, 0.62)], [0.18, 0.17, 0.15, 0.125]), np.array([1.22, 0.63]), -0.4, 0.125)
        ]
    elif pose == "type":  # seen from the side, fingers hanging on the keys
        palm = poly([(-0.1, 0.24), (0.3, 0.38), (0.75, 0.42), (1.05, 0.28), (1.0, -0.05), (0.7, -0.16), (0.3, -0.24), (-0.1, -0.24)])
        fs = [
            F((0.8, 0.02), -48, 0.62, 0.13, bend=-38),
            F((0.9, 0.08), -34, 0.74, 0.14, bend=-46),
            F((0.98, 0.14), -20, 0.82, 0.145, bend=-58),
            F((0.3, -0.02), -34, 0.74, 0.15, bend=-6),
        ]
    return palm, fs


def draw_hand(
    wall,
    m,
    skin="olive",
    pose="open",
    w=0.045,
    sleeve=None,
    reach=None,
    cuff=None,
    spread=1.0,
    nails=True,
    fill=PAINT,
    draw=DRAW,
    thick=0.74,
):
    """`sleeve`: colour of the cloth, or its (colour, darker). `reach`: points where the arm comes from, on the wall."""
    base, dark, light = SKINS[skin]
    palm, fs = hand(pose, spread)
    P, Fs = m(palm), [m(f[0]) for f in fs]
    k = m.k
    if reach is not None:
        # the forearm grows out of the wrist, the sleeve stops a little before it
        wrist = m([(-0.02, 0)])[0]
        pts = [*map(tuple, reach), tuple(wrist)]
        n = len(pts)
        fore = limb(pts, list(np.linspace(0.5, 0.29, n) * k))
        whole = melt(unary_union([P, *Fs, fore]), 0.05 * k)
    else:
        whole = melt(unary_union([P, *Fs]), 0.05 * k)
    shaded(wall, whole, base, dark, off=(-0.05 * k, 0.07 * k), w=w, fill=fill, draw=draw)
    inside = whole.buffer(-w * 0.55)
    body = P.buffer(-0.13 * k) if pose != "fist" else P.buffer(-0.4 * k)
    for i, f in enumerate(Fs):
        c = LineString(f.exterior.coords).intersection(inside).difference(body)
        for g in Fs[i + 1 :]:
            c = c.difference(g.buffer(0.004))
        for q in lines(c, 0.1 * k):
            wall.line(q, w * 0.8, INK, draw, ends=(0.45, 0.3))
    if nails:
        for f, (_, tip, a, r) in zip(Fs, fs):
            if not r:
                continue
            c = np.array(tip) - np.array([np.cos(a), np.sin(a)]) * r * 0.05
            o = m(affinity.rotate(oval(c[0], c[1], r * 0.72, r * 0.56), np.degrees(a), origin=(c[0], c[1]))).intersection(
                f.buffer(-0.012 * k)
            )
            wall.fill(o, light, (fill[1], fill[1] + 0.08), dry=0)
            [
                wall.line(q[: int(len(q) * 0.7)], w * 0.42, dark, (draw[1], draw[1] + 0.05))
                for q in [np.array(o.exterior.coords)]
                if len(q) > 8
            ]
    if sleeve is not None:
        c, d = sleeve if isinstance(sleeve, tuple) else (sleeve, None)
        far = list(map(tuple, reach))
        wrist = np.array(m([(-0.02, 0)])[0])
        t = wrist - np.array(far[-1])
        near = wrist - t / np.linalg.norm(t) * 0.8 * k
        cloth = limb([*far, tuple(near)], list(np.linspace(thick, 0.5, len(far) + 1) * k), caps=False)
        shaded(wall, cloth, c, d, off=(-0.08 * k, 0.12 * k), w=w, fill=(fill[0] + 0.04, fill[1] + 0.04), draw=draw)
        t = near - np.array(far[-1])
        t /= np.linalg.norm(t)
        n = np.array([-t[1], t[0]])
        band = sharp(
            [
                near - t * 0.2 * k + n * 0.54 * k,
                near + t * 0.04 * k + n * 0.54 * k,
                near + t * 0.04 * k - n * 0.54 * k,
                near - t * 0.2 * k - n * 0.54 * k,
            ]
        )
        shaded(wall, band, cuff or c, d, w=w, fill=(fill[0] + 0.06, fill[1] + 0.06), draw=draw)
        r = np.random.default_rng(int(abs(near[0]) * 100))
        for j in range(3):
            o = near - t * (0.45 + j * 0.42 + r.uniform(-0.1, 0.1)) * k
            wall.line(
                smooth([o + n * 0.5 * k, o + n * 0.2 * k - t * 0.1 * k, o - n * r.uniform(-0.05, 0.15) * k - t * 0.06 * k]),
                w * 0.7,
                INK,
                draw,
                ends=(0.9, 0.2),
            )
    return whole


# -------------------------------------------------------------------------------------------------------------- profiles
# Looks along +x. From chin to crown is one unit, the origin is where the neck meets the shoulders.
def head(
    wall,
    m,
    skin="olive",
    hair="short",
    tone=INK,
    w=0.042,
    glad=0.5,
    beard=False,
    glasses=False,
    helmet=None,
    nose=1.0,
    neck=True,
    fill=FACE,
    draw=DRAW,
    shut=False,
    hi=None,
):
    """`hair`: short, curls, bun, long, bald. `helmet`: (shell, stripe)."""
    base, dark, light = SKINS[skin]
    k = m.k
    n = 0.075 * nose
    up = 0.02 * glad
    face = poly(
        [
            (0.50, 1.12),
            (0.615, 1.0),
            (0.645, 0.86),
            (0.675, 0.80),
            (0.70 + n * 0.5, 0.70),
            (0.735 + n, 0.605),
            (0.725 + n * 0.7, 0.565, "c"),
            (0.685, 0.545),
            (0.672, 0.515),
            (0.715, 0.485),
            (0.712, 0.455),
            (0.678, 0.438, "c"),
            (0.708, 0.415),
            (0.700, 0.382),
            (0.668, 0.362),
            (0.690, 0.31),
            (0.675, 0.255),
            (0.60, 0.222),
            (0.50, 0.245),
            (0.36, 0.32),
            (0.27, 0.42),
            (0.14, 0.60),
            (0.13, 0.85),
            (0.28, 1.08),
        ],
        0.012,
    )
    nk = poly(
        [
            (0.10, 0.62),
            (0.08, 0.3),
            (0.02, 0.08),
            (-0.06, -0.06),
            (0.2, -0.12),
            (0.46, -0.06),
            (0.44, 0.1),
            (0.45, 0.27),
            (0.40, 0.45),
            (0.3, 0.6),
        ],
        0.012,
    )
    whole = solid(unary_union([face, nk])) if neck else face
    shaded(wall, m(whole), base, None, w=w, fill=fill, draw=draw)
    wall.fill(
        m(poly([(0.27, 0.40), (0.36, 0.31), (0.50, 0.235), (0.45, 0.2), (0.445, 0.06), (0.36, 0.0), (0.33, 0.16), (0.28, 0.28)], 0.012)),
        dark,
        (fill[1], fill[1] + 0.06),
        dry=0,
    )
    if hi:
        wall.fill(
            m(poly([(0.60, 0.93), (0.63, 0.82), (0.66, 0.72), (0.72 + n, 0.60), (0.66, 0.60), (0.61, 0.70), (0.585, 0.84)], 0.012)),
            hi,
            (fill[1], fill[1] + 0.06),
            dry=0,
        )
    wall.fill(
        m(oval(0.55, 0.49, 0.055, 0.04, 0.3)), {"dark": "#8c4a33"}.get(skin, "#cf6e50"), (fill[1], fill[1] + 0.06), op=0.55
    )  # a warm cheek
    d2 = (draw[0] + 0.06, draw[1] + 0.06)
    if shut:
        wall.line(m(smooth([(0.50, 0.705), (0.555, 0.682), (0.615, 0.698)])), w * 0.85, INK, d2, ends=(0.4, 0.4))
    else:
        wall.fill(
            m(poly([(0.478, 0.690, "c"), (0.53, 0.738), (0.585, 0.735), (0.632, 0.702, "c"), (0.58, 0.672), (0.52, 0.668)], 0.008)),
            BONE,
            (fill[1], fill[1] + 0.05),
            dry=0,
            rough=0.4,
        )
        wall.fill(m(oval(0.583, 0.704, 0.027, 0.034)), INK, (fill[1] + 0.04, fill[1] + 0.08), dry=0, rough=0.3)
        wall.line(m(smooth([(0.455, 0.688), (0.52, 0.742), (0.59, 0.742), (0.645, 0.700)])), w * 0.8, INK, d2, ends=(0.35, 0.5))
        wall.line(m(smooth([(0.50, 0.667), (0.56, 0.660), (0.62, 0.683)])), w * 0.4, INK, d2)
    wall.line(m(smooth([(0.465, 0.80), (0.54, 0.842), (0.635, 0.812)])), w * 1.05, tone if hair != "bald" else INK, d2, ends=(0.5, 0.3))
    wall.line(m(smooth([(0.68, 0.440), (0.625, 0.432 + up), (0.565, 0.452 + up * 2.2)])), w * 0.62, INK, d2, ends=(0.8, 0.3))
    wall.line(m(smooth([(0.665, 0.555), (0.632, 0.570), (0.638, 0.605)])), w * 0.5, INK, d2, ends=(0.6, 0.3))
    scalp = [
        (0.50, 1.13),
        (0.60, 1.03),
        (0.575, 0.94),
        (0.47, 0.92),
        (0.40, 0.86),
        (0.39, 0.74),
        (0.35, 0.66),
        (0.30, 0.60),
        (0.24, 0.44),
        (0.12, 0.46),
        (0.03, 0.62),
        (0.0, 0.84),
        (0.09, 1.05),
        (0.27, 1.18),
    ]
    if beard:
        b = m(
            poly(
                [
                    (0.385, 0.66),
                    (0.42, 0.55),
                    (0.52, 0.50),
                    (0.60, 0.50),
                    (0.665, 0.535, "c"),
                    (0.655, 0.50),
                    (0.60, 0.475),
                    (0.60, 0.43),
                    (0.66, 0.40),
                    (0.665, 0.355),
                    (0.705, 0.30),
                    (0.69, 0.21),
                    (0.60, 0.155),
                    (0.47, 0.18),
                    (0.34, 0.29),
                    (0.27, 0.42),
                    (0.30, 0.60),
                ],
                0.012,
            )
        )
        shaded(wall, b, tone, None, w=w * 0.7, fill=(fill[1], fill[1] + 0.06), draw=d2)
    if not helmet and hair != "bald":
        if hair == "curls":
            g = solid(
                unary_union(
                    [
                        poly(scalp, 0.012),
                        *[
                            oval(x, y, 0.105)
                            for x, y in (
                                (0.56, 1.05),
                                (0.44, 1.14),
                                (0.28, 1.19),
                                (0.13, 1.13),
                                (0.02, 1.0),
                                (-0.04, 0.84),
                                (-0.02, 0.67),
                                (0.08, 0.53),
                                (0.20, 0.50),
                            )
                        ],
                    ]
                )
            )
        elif hair == "bun":
            g = solid(unary_union([poly(scalp, 0.012), oval(-0.08, 0.98, 0.17, 0.155)]))
        elif hair == "long":
            g = poly(
                [
                    (0.50, 1.13),
                    (0.60, 1.03),
                    (0.56, 0.95),
                    (0.44, 0.93),
                    (0.385, 0.84),
                    (0.37, 0.7),
                    (0.33, 0.58),
                    (0.30, 0.38),
                    (0.25, 0.14),
                    (0.10, -0.10),
                    (-0.14, -0.14),
                    (-0.12, 0.1),
                    (-0.06, 0.4),
                    (-0.03, 0.68),
                    (-0.0, 0.9),
                    (0.1, 1.08),
                    (0.27, 1.18),
                ],
                0.012,
            )
        else:
            g = poly(scalp, 0.012)
        g = m(g)
        shaded(wall, g, tone, None, w=w * 0.8, fill=(fill[1], fill[1] + 0.06), draw=d2)
        s = "#4a4d57" if tone == INK else INK
        if hair in ("long", "bun", "short"):
            for j in range(4):
                t = j / 3
                wall.line(
                    m(
                        smooth(
                            [
                                (0.50 - t * 0.06, 1.05 + 0.03 * t),
                                (0.26 - t * 0.05, 1.06 - t * 0.05),
                                (0.12 - t * 0.04, 0.88 - t * 0.1),
                                (0.12 + t * 0.02, 0.62 - t * 0.03),
                            ]
                        )
                    ),
                    w * 0.38,
                    s,
                    (d2[1], d2[1] + 0.05),
                    load=0.7,
                )
        else:
            for x, y in ((0.44, 1.10), (0.28, 1.13), (0.14, 1.06), (0.06, 0.92), (0.05, 0.76), (0.2, 0.95), (0.33, 1.0), (0.14, 0.62)):
                a = np.linspace(0.4, 4.6, 14)
                wall.line(m(np.c_[x + np.cos(a) * 0.05, y + np.sin(a) * 0.05]), w * 0.38, s, (d2[1], d2[1] + 0.05), load=0.8)
        ear = (
            poly([(0.335, 0.72), (0.40, 0.74), (0.425, 0.67), (0.40, 0.59), (0.355, 0.54), (0.33, 0.60)], 0.01) if hair != "long" else None
        )
    else:
        ear = poly([(0.27, 0.74), (0.345, 0.76), (0.37, 0.68), (0.345, 0.59), (0.295, 0.54), (0.265, 0.62)], 0.01) if not helmet else None
    if ear is not None:
        shaded(wall, m(ear), base, None, w=w * 0.6, fill=(fill[1] + 0.04, fill[1] + 0.08), draw=d2)
        wall.line(m(smooth([(0.36, 0.70), (0.385, 0.67), (0.36, 0.61)])), w * 0.35, INK, d2)
    if glasses:
        wall.edge(m(oval(0.565, 0.70, 0.088, 0.082)), w * 0.55, INK if not isinstance(glasses, str) else glasses, (d2[1], d2[1] + 0.06))
        wall.line(m([(0.478, 0.715), (0.36, 0.70)]), w * 0.5, INK, (d2[1], d2[1] + 0.06))
        wall.line(m([(0.652, 0.712), (0.70, 0.70)]), w * 0.5, INK, (d2[1], d2[1] + 0.06))
    if helmet:
        shell, band = helmet
        g = m(
            poly(
                [
                    (0.655, 0.90, "c"),
                    (0.655, 1.02),
                    (0.56, 1.18),
                    (0.34, 1.27),
                    (0.10, 1.21),
                    (-0.07, 1.02),
                    (-0.10, 0.78),
                    (-0.03, 0.56),
                    (0.10, 0.43),
                    (0.255, 0.42, "c"),
                    (0.335, 0.58),
                    (0.40, 0.76),
                    (0.50, 0.88),
                ],
                0.012,
            )
        )
        shaded(wall, g, shell, None, w=w, fill=(fill[1], fill[1] + 0.06), draw=d2)
        st = m(limb([(0.60, 1.0), (0.40, 1.115), (0.14, 1.05), (-0.02, 0.80), (0.06, 0.5)], [0.035] * 5)).intersection(g.buffer(-w * 0.6))
        wall.fill(st, band, (fill[1] + 0.05, fill[1] + 0.1), dry=0.1)
        wall.line(m(smooth([(0.30, 0.52), (0.38, 0.36), (0.52, 0.235)])), w * 0.8, INK, d2)
        wall.line(m(smooth([(0.20, 1.17), (0.34, 1.215), (0.48, 1.18)])), w * 0.8, BONE, (d2[1], d2[1] + 0.05), load=0.8)
    return m(whole)


def crescent(g, dx, dy):
    return g.difference(affinity.translate(g, dx, dy))
