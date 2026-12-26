"""The blind side of a palazzo at the end of the street, with Lulù asleep on it, five storeys of her. Her eyes are two real
windows: the lids are painted on the roller shutters, so when the shutters go up she wakes. She points left, where the road goes.
    python giant.py look out.png [pixels per metre]        by day, by night, and small as it is from the start of the street
    python giant.py make outdir                            the pictures for the game, see giant.sh
Metres on the wall, from its lower left corner as it is seen from the street."""

import sys

sys.dont_write_bytecode = True
import numpy as np
from figures import crescent
from paint import BONE, BRICK, CELADON, INK, NIGHT, PETROL, ROSE, SAFFRON, SHADE, UMBER, Wall, lin, picture, srgb
from pen import box, limb, melt, oval, poly, sharp, smooth, solid
from shapely import affinity
from shapely.geometry import Point
from shapely.ops import unary_union
from wall import ragged

W, H = 19.0, 24.0
# the two windows: centre, width, height. src/play/giant.ts and the plan say the same.
EYES, WIDE, HIGH = ((5.95, 14.0), (11.85, 14.0)), 2.7, 1.8
COAT, DARK, PALE, SOOT, SKY = "#a5977c", "#6f604c", "#d8cbab", "#33302f", PETROL
C = np.array([9.45, 14.0])
TURN = 0.8  # she looks a little to the left: what is in the middle of the face slides that way, the outline stays


def f(*p):
    return [(C[0] + q[0] - TURN * max(0, 1 - (q[0] / 6.6) ** 2), C[1] + q[1], *q[2:]) for q in p]


def stay(*p):
    return [(C[0] + q[0], C[1] + q[1], *q[2:]) for q in p]


def almond(i, grow=0.0):
    """The opening of an eye, wider than its window: the corners go on over the wall. Inner corners are lower."""
    s = 1 if i else -1
    x, y = EYES[i]
    return poly(
        [
            (x - s * (1.72 + grow), y - 0.46 - grow * 0.3, "c"),
            (x - s * 0.9, y + 0.55 + grow),
            (x + s * 0.1, y + 0.95 + grow),
            (x + s * 1.0, y + 0.76 + grow),
            (x + s * (1.66 + grow), y + 0.24 + grow * 0.4, "c"),
            (x + s * 1.0, y - 0.55 - grow),
            (x, y - 0.92 - grow),
            (x - s * 0.95, y - 0.8 - grow),
        ]
    )


def tufts(shape, where, long=0.42, wide=0.36, lean=0.5, seed=0):
    """Fur that breaks an outline: teeth along the part of the contour that lies in `where`."""
    from pen import even, rings, normals

    r = np.random.default_rng(seed + 60)
    R = even(rings(shape)[0], wide)
    N = normals(R)
    T = np.c_[-N[:, 1], N[:, 0]]
    out = [shape]
    if shape.contains(Point(*(R[3] + N[3] * 0.05))):
        N = -N
    for p, n, t in zip(R, N, T):
        if where.contains(Point(*p)) and r.random() < 0.8:
            down = t if t[1] < 0 or (abs(t[1]) < 0.3 and t[0] < 0) else -t
            k = long * r.uniform(0.5, 1.25)
            out.append(sharp([p + t * wide * 0.62 - n * 0.1, p + n * k + down * k * lean * 1.6, p - t * wide * 0.62 - n * 0.1]))
    return solid(unary_union(out))


def ticking(w, shape, flow, n, colour, when, long=0.5, thick=0.055, seed=0):
    """Agouti: every hair has two colours. Short strokes along the fur, where a brush would leave them."""
    r = np.random.default_rng(seed + 5)
    x0, y0, x1, y1 = shape.bounds
    k = 0
    while k < n:
        p = np.array([r.uniform(x0, x1), r.uniform(y0, y1)])
        k += 1
        if not shape.contains(Point(*p)):
            continue
        d = np.array(flow(*p), float)
        d = d / (np.hypot(*d) + 1e-6)
        a = r.normal(0, 0.16)
        d = np.array([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a)])
        l = long * r.uniform(0.5, 1.3)
        w.line(
            [p, p + d * l * 0.5 + [0, -0.01], p + d * l], thick * r.uniform(0.7, 1.4), colour, when, load=0.95, ends=(0.9, 0.1), shake=0.6
        )


def outline(w, shape, keep, wide, when, colour=INK):
    """Only the part of a contour that a painter would draw."""
    from pen import lines

    for l in lines(shape.exterior.intersection(keep), 0.4):
        w.line(l, wide, colour, when, ends=(0.7, 0.3))


def painting():
    w = Wall(W, H)
    w.flip = False
    INKW = 0.2
    every = box(-1, -1, W + 1, H + 1)
    # ---- the ground: petrol rolled from a lift, the plaster left bare all round, and one sun behind her
    w.roll(ragged(0.7, W - 0.7, 1.7, H - 1.3, 5, 0.62, 0.55), SKY, dry=0.42)
    g = box(0.7, 1.7, W - 0.75, H - 1.5)
    sun = oval(9.3, 15.6, 8.35).intersection(g)
    w.fill(sun, SAFFRON, (0.2, 0.3), dry=0.35)
    w.dots(crescent(sun, 0, 1.9), "#b8641f", 0.34, 0.15, 0.02, (0, 1), 0.4, (0.3, 0.4))
    # ---- the tail first, it comes from behind her: rings, and a black tip like an arrow
    tail = limb(
        [(16.6, 6.2), (18.05, 4.9), (16.7, 3.15), (13.6, 2.75), (10.2, 3.15), (6.8, 3.5), (3.9, 3.15), (2.3, 3.45), (1.2, 4.15)],
        [0.8, 0.92, 0.92, 0.88, 0.86, 0.86, 0.86, 0.7, 0.16],
    )
    tail = tufts(tail, box(0.5, 0, 5.4, 5), 0.2, 0.4, 1.4, 3)
    w.fill(tail, COAT, (0.32, 0.46))
    w.dots(crescent(tail, 0, 0.75), DARK, 0.27, 0.115, 0.03, (0, 1), 0.4, (0.4, 0.5))
    tin = tail.buffer(-0.08)
    for x, y, t, r in (
        (17.75, 4.0, 0.9, 0.3),
        (16.2, 3.0, 0.4, 0.3),
        (14.5, 2.8, 0.1, 0.32),
        (12.7, 2.85, -0.1, 0.32),
        (10.9, 3.05, -0.12, 0.32),
        (9.1, 3.3, -0.1, 0.33),
        (7.4, 3.45, 0, 0.34),
    ):
        w.fill(
            limb([(x + t, y + 1.15), (x - 0.1, y), (x + t * 0.6 + 0.15, y - 1.15)], [r * 1.25, r * 0.8, r * 1.2]).intersection(tin),
            INK,
            (0.42, 0.56),
            dry=0.12,
        )
    w.fill(tail.intersection(sharp([(0, 0), (5.9, 0), (5.5, 2.4), (6.0, 3.2), (5.4, 4.0), (6.0, 6), (0, 6)])), INK, (0.42, 0.56), dry=0.1)
    ticking(w, tail.intersection(box(0, 0, 5.8, 6)).buffer(-0.12), lambda x, y: (-1, 0.1), 60, "#5b5852", (0.5, 0.6), 0.7, 0.06)
    w.edge(tail, INKW, when=(0.46, 0.6))
    # ---- the back, a hill of fur with stripes that come down from the spine
    body = poly(
        [
            (10.5, 17.0),
            (14.2, 17.6),
            (17.0, 15.6),
            (18.3, 11.8),
            (18.35, 8.0),
            (17.6, 5.2),
            (15.6, 4.35),
            (11, 4.5),
            (6.6, 4.55),
            (5.3, 5.6),
            (5.6, 8.5),
        ]
    )
    body = tufts(body, unary_union([box(4, 3.8, 9.5, 5.4), box(17.4, 6, 19, 13)]), 0.35, 0.4, 0.9, 9)
    w.fill(body, COAT, (0.4, 0.52))
    inside = body.buffer(-0.1)
    w.dots(crescent(body, -2.2, 0.4), DARK, 0.3, 0.125, 0.02, (-1, 0.1), 0.4, (0.46, 0.56))
    st = lambda pts, r, c=INK, when=(0.48, 0.6): w.fill(limb(pts, r).intersection(inside), c, when, dry=0.14)
    ticking(w, inside, lambda x, y: (0.35, -1), 620, DARK, (0.46, 0.56), 0.62, 0.06, 1)
    ticking(w, inside, lambda x, y: (0.35, -1), 380, PALE, (0.48, 0.58), 0.55, 0.05, 2)
    for a, b, c, r in (
        ((14.9, 17.7), (15.5, 15.0), (15.4, 12.9), 0.3),
        ((16.3, 16.6), (16.8, 13.9), (16.25, 11.3), 0.34),
        ((17.6, 14.8), (17.65, 12.0), (16.9, 9.6), 0.34),
        ((18.4, 12.2), (18.05, 9.9), (17.2, 8.2), 0.3),
    ):
        st([a, b, c], [r, r * 1.1, 0.05])
        st([np.array(a) + [0.55, -0.7], np.array(b) + [0.55, -0.3], np.array(c) + [0.75, 1.2]], [0.1, 0.13, 0.03])
    thigh = smooth([(18.2, 8.6), (16.6, 8.9), (15.0, 7.9), (14.3, 6.2), (14.6, 4.7)])
    w.line(thigh, INKW, INK, (0.54, 0.66), ends=(0.4, 0.5))
    for a, b, c in (
        ((17.9, 7.6), (16.8, 7.5), (15.9, 6.9)),
        ((18.1, 6.5), (17.0, 6.4), (16.1, 5.8)),
        ((17.7, 5.4), (16.9, 5.4), (16.3, 5.0)),
    ):
        st([a, b, c], [0.27, 0.25, 0.05])
    w.edge(body, INKW, when=(0.52, 0.64))
    # ---- the arms: one tucked in, one stretched out, and that one points the way
    tuck = poly([(9.6, 8.6), (13.4, 8.4), (14.5, 7.2), (14.2, 5.6), (12.6, 4.75), (10.2, 4.9), (9.0, 6.4)])
    w.fill(tuck, COAT, (0.46, 0.58))
    w.dots(crescent(tuck, 0, 0.9), DARK, 0.27, 0.115, 0.02, (0, 1), 0.4, (0.5, 0.6))
    w.edge(tuck, INKW, when=(0.54, 0.66))
    [
        w.fill(limb(p, [0.12, 0.28, 0.08]).intersection(tuck.buffer(-0.1)), INK, (0.54, 0.64), dry=0.1)
        for p in ([(14.6, 7.5), (13.6, 7.1), (12.9, 7.2)], [(14.6, 6.4), (13.5, 6.0), (12.7, 6.1)])
    ]
    arm = limb([(13.2, 7.6), (10.2, 7.35), (6.6, 6.95), (3.6, 6.85)], [1.35, 1.4, 1.24, 1.12])
    paw = melt(
        unary_union(
            [
                oval(2.95, 6.85, 1.5, 1.32),
                oval(1.95, 7.75, 0.8, 0.52, 0.35),
                oval(1.45, 7.12, 0.86, 0.52, 0.08),
                oval(1.45, 6.4, 0.86, 0.52, -0.08),
                oval(2.0, 5.86, 0.78, 0.5, -0.3),
            ]
        ),
        0.1,
    )
    whole = melt(unary_union([arm, paw]), 0.35)
    whole = tufts(whole, box(7.5, 4.5, 12.5, 6.4), 0.4, 0.36, 1.0, 21)
    w.fill(affinity.translate(whole, 0.1, -0.35).intersection(unary_union([body, tail])), DARK, (0.52, 0.6), dry=0.25)
    w.fill(whole, COAT, (0.54, 0.64))
    ain = whole.buffer(-0.09)
    w.dots(crescent(whole, 0.1, 1.0), DARK, 0.27, 0.115, 0.02, (0, 1), 0.4, (0.58, 0.66))
    ticking(w, ain, lambda x, y: (-1, -0.12), 300, DARK, (0.58, 0.66), 0.55, 0.055, 3)
    ticking(w, ain, lambda x, y: (-1, -0.12), 200, PALE, (0.6, 0.68), 0.5, 0.05, 4)
    w.fill(
        poly([(1.0, 6.9), (1.5, 7.75), (2.7, 8.0), (3.5, 7.2), (3.2, 6.1), (1.9, 5.7), (1.0, 6.2)]).intersection(ain),
        PALE,
        (0.58, 0.68),
        dry=0.22,
    )
    for x, r in ((4.35, 0.24), (5.4, 0.28), (6.6, 0.32), (8.0, 0.32)):
        w.fill(
            limb([(x + 0.45, 8.7), (x, 7.3), (x + 0.1, 6.4), (x + 0.5, 5.0)], [r * 1.5, r * 0.8, r * 0.7, r * 1.4]).intersection(ain),
            INK,
            (0.6, 0.7),
            dry=0.1,
        )
    outline(w, whole, box(-1, 0, 12.2, H), INKW, (0.62, 0.74))
    [
        w.line(smooth(p), 0.16, INK, (0.64, 0.74))
        for p in (
            [(0.95, 7.45), (1.7, 7.42), (2.45, 7.55)],
            [(0.85, 6.76), (1.6, 6.76), (2.35, 6.82)],
            [(1.05, 6.12), (1.75, 6.1), (2.45, 6.12)],
        )
    ]
    # ---- the head
    ears = [
        poly(stay((-6.55, 2.9), (-7.2, 5.4), (-7.35, 7.7), (-6.85, 8.75), (-6.0, 8.6), (-4.3, 7.4), (-2.5, 5.5), (-3.4, 3.4))),
        poly(stay((5.75, 2.9), (6.75, 5.4), (7.05, 7.7), (6.65, 8.75), (5.75, 8.65), (3.9, 7.5), (1.75, 5.6), (2.9, 3.4))),
    ]
    skull = poly(
        stay(
            (-6.45, 3.2),
            (-6.85, 1.0),
            (-6.6, -1.4),
            (-5.6, -3.4),
            (-3.9, -4.75),
            (-2.4, -5.5),
            (-0.95, -5.8),
            (0.6, -5.55),
            (2.6, -4.85),
            (4.75, -3.5),
            (5.9, -1.4),
            (6.15, 1.0),
            (5.75, 3.2),
            (3.9, 5.1),
            (1.5, 5.9),
            (-0.6, 6.05),
            (-2.7, 5.85),
            (-4.8, 4.9),
        )
    )
    head = melt(unary_union([skull, *ears]), 1.1)
    head = tufts(head, unary_union([box(1, 9.3, 5.2, 13.9), box(13, 9.3, 17, 14)]), 0.5, 0.42, 0.8, 12)
    F, D, L = (0.62, 0.72), (0.7, 0.82), (0.72, 0.84)
    w.fill(affinity.translate(head, 0.35, -0.6).intersection(unary_union([body, whole, tuck])), SOOT, (0.6, 0.68), dry=0.2, op=0.92)
    w.fill(head, COAT, F)
    hin = head.buffer(-0.11)
    w.dots(crescent(head, -1.9, 0.3), DARK, 0.3, 0.125, 0.02, (-1, 0.1), 0.4, (0.66, 0.74))
    for i, e in enumerate(ears):
        s = 1 if i else -1
        mid = (C[0] + (5.25 if i else -5.7), C[1] + 4.4)
        inner = affinity.scale(e, 0.68, 0.74, origin=mid).difference(skull.buffer(-0.35))
        w.fill(inner, ROSE, (0.66, 0.74), dry=0.15)
        w.dots(crescent(inner, -s * 0.5, 0.9), BRICK, 0.27, 0.11, 0.02, (0, 1), 0.4, (0.68, 0.76))
        w.fill(
            poly(stay((s * 7.9, 6.3), (s * 8.2, 9.6), (s * 4.2, 9.6), (s * 5.2 - 0.2, 7.75), (s * 6.3 - 0.2, 7.35))).intersection(hin),
            INK,
            L,
            dry=0.1,
        )
        for k in range(7):
            a = np.array([C[0] + s * (3.6 + k * 0.42) - 0.35, C[1] + 4.2 - k * 0.16])
            w.line(
                smooth([a, a + [s * (0.35 + k * 0.16), 0.9 + k * 0.05], a + [s * (0.55 + k * 0.3), 1.9 + (k % 3) * 0.25]]),
                0.15,
                PALE,
                (0.74, 0.84),
                ends=(1, 0.15),
            )
    out = lambda x, y: (x - C[0] + 0.9, (y - C[1] + 1.8) * (1.0 if y > C[1] else 0.55))
    ticking(w, hin.difference(unary_union([almond(0, 0.7), almond(1, 0.7)])), out, 820, DARK, (0.66, 0.74), 0.55, 0.055, 6)
    ticking(w, hin.difference(unary_union([almond(0, 0.7), almond(1, 0.7)])), out, 640, PALE, (0.68, 0.76), 0.5, 0.055, 7)
    # pale round the eyes, on the cheeks and on the chin
    P = lambda *p, c=PALE, when=(0.68, 0.78), dry=0.18: w.fill(poly(f(*p)).intersection(hin), c, when, dry=dry)
    q = lambda pts, r, when=(0.74, 0.86): w.fill(limb(f(*pts), r).intersection(hin), INK, when, dry=0.08)
    for i in (0, 1):
        w.fill(almond(i, 0.42), PALE, (0.68, 0.78), dry=0.3)
    P(
        (-3.35, -3.0),
        (-1.9, -2.2),
        (-0.1, -2.6),
        (1.7, -2.2),
        (3.05, -3.0),
        (2.7, -4.2),
        (1.3, -5.15),
        (-0.1, -5.6),
        (-1.5, -5.15),
        (-3.0, -4.2),
        c=BONE,
    )
    # the crown and its lines: black between the ears, then fingers down the forehead that never match
    w.fill(
        tufts(
            poly(f((-3.3, 7.4), (-2.7, 5.2), (-1.7, 4.5), (-0.2, 4.75), (1.3, 4.5), (2.3, 5.2), (2.9, 7.4))),
            box(3, 17.8, 14, 19.6),
            0.7,
            0.4,
            0.6,
            5,
        ).intersection(hin),
        INK,
        L,
        dry=0.12,
    )
    q([(-3.0, 5.2), (-2.75, 3.9), (-2.45, 2.55), (-2.5, 1.9)], [0.36, 0.38, 0.24, 0.05])
    q([(-1.75, 4.9), (-1.6, 3.4), (-1.25, 2.2), (-1.15, 1.3)], [0.3, 0.34, 0.22, 0.05])
    q([(-0.62, 4.9), (-0.55, 3.9), (-0.5, 2.7)], [0.2, 0.24, 0.05])
    q([(0.2, 4.9), (0.25, 3.6), (0.2, 2.1)], [0.22, 0.26, 0.05])
    q([(1.3, 4.9), (1.25, 3.4), (0.95, 2.3), (0.9, 1.4)], [0.3, 0.33, 0.2, 0.05])
    q([(2.6, 5.2), (2.5, 3.8), (2.2, 2.6), (2.25, 1.9)], [0.36, 0.38, 0.22, 0.05])
    q([(-4.6, 4.5), (-4.45, 3.4), (-3.9, 2.45)], [0.3, 0.36, 0.07])
    q([(4.3, 4.5), (4.2, 3.4), (3.7, 2.45)], [0.3, 0.36, 0.07])
    q([(-5.6, 3.6), (-5.4, 2.7), (-4.9, 2.0)], [0.16, 0.24, 0.05])
    q([(5.2, 3.6), (5.05, 2.7), (4.6, 2.0)], [0.16, 0.24, 0.05])
    # two lines leave each eye for the cheek, as if drawn with a pencil
    q([(-4.75, 0.35), (-5.5, -0.1), (-6.3, -0.15), (-7.1, 0.25)], [0.14, 0.26, 0.3, 0.3])
    q([(-4.4, -1.55), (-5.0, -2.1), (-5.8, -2.25), (-6.8, -1.75)], [0.06, 0.22, 0.3, 0.3])
    q([(-7.1, 2.1), (-6.2, 1.75), (-5.6, 1.8)], [0.32, 0.2, 0.05])
    q([(4.8, 0.35), (5.2, -0.1), (5.7, -0.15), (6.5, 0.25)], [0.14, 0.26, 0.3, 0.3])
    q([(4.5, -1.55), (4.8, -2.1), (5.4, -2.25), (6.2, -1.75)], [0.06, 0.22, 0.3, 0.3])
    q([(6.5, 2.1), (5.7, 1.75), (5.2, 1.8)], [0.32, 0.2, 0.05])
    q([(-4.1, -3.0), (-4.7, -3.6), (-5.7, -3.55)], [0.05, 0.2, 0.22])
    q([(4.0, -3.0), (4.5, -3.6), (5.3, -3.5)], [0.05, 0.2, 0.22])
    # the bridge of the nose, brown and then nearly black, and a brick nose
    P(
        (-0.5, -0.2),
        (-0.18, 0.5),
        (0.15, -0.2),
        (0.55, -1.4),
        (0.92, -2.75),
        (-0.18, -2.5),
        (-1.28, -2.75),
        (-0.9, -1.4),
        c=UMBER,
        when=(0.72, 0.8),
        dry=0.3,
    )
    P(
        (-0.82, -1.75),
        (-0.5, -1.2),
        (0.15, -1.2),
        (0.48, -1.75),
        (0.98, -2.75),
        (-0.18, -2.45),
        (-1.34, -2.75),
        c="#3b2a20",
        when=(0.74, 0.82),
        dry=0.35,
    )
    q([(-1.15, -1.35), (-1.4, -1.9), (-1.55, -2.45)], [0.05, 0.19, 0.06], (0.74, 0.82))
    q([(0.8, -1.35), (1.05, -1.9), (1.2, -2.45)], [0.05, 0.19, 0.06], (0.74, 0.82))
    nose = poly(f((-1.22, -2.72), (-0.18, -2.42), (0.86, -2.72), (0.62, -3.25), (-0.18, -3.75), (-0.98, -3.25)))
    nx, ny = nose.centroid.coords[0]
    w.shape(nose, "#c4694a", 0.16, fill=L, draw=(0.8, 0.88))
    w.fill(poly([(nx - 0.7, ny + 0.32), (nx, ny + 0.5), (nx + 0.5, ny + 0.36), (nx, ny + 0.22)]), "#e39a78", (0.8, 0.88), dry=0.1)
    [w.fill(oval(nx + s * 0.48, ny - 0.12, 0.21, 0.1, -s * 0.5), INK, (0.82, 0.9), dry=0) for s in (-1, 1)]
    w.line(smooth(f((-0.18, -3.75), (-0.2, -4.25))), 0.18, INK, (0.8, 0.88))
    w.line(
        smooth(f((-2.35, -4.3), (-1.7, -4.62), (-0.95, -4.62), (-0.2, -4.25), (0.55, -4.62), (1.3, -4.62), (1.95, -4.3))),
        0.2,
        INK,
        (0.8, 0.9),
        ends=(0.3, 0.3),
    )
    w.line(smooth(f((-0.75, -5.15), (-0.2, -5.25), (0.35, -5.15))), 0.13, DARK, (0.8, 0.9))
    for s, x in ((-1, -1.5), (1, 1.15)):
        [
            w.fill(
                oval(f((x + s * (k % 3) * 0.46 + (k // 3) * 0.16 * s, 0))[0][0], C[1] - 3.1 - (k // 3) * 0.42 - (k % 3) * 0.04, 0.1),
                INK,
                (0.84, 0.9),
                dry=0,
            )
            for k in range(6)
        ]
    outline(w, head, every, INKW * 1.15, (0.78, 0.9))
    # ---- asleep: the lids are fur, one heavy line across each window and its corners on the wall
    for i in (0, 1):
        s = 1 if i else -1
        x, y = EYES[i]
        a = almond(i)
        w.fill(a.buffer(0.2), COAT, (0.76, 0.84), dry=0.05)
        ticking(w, a, lambda u, v: (s * 0.5, -1), 90, DARK, (0.78, 0.85), 0.4, 0.05, 40 + i)
        w.fill(crescent(a, 0, 0.5).intersection(a), DARK, (0.78, 0.86), dry=0.35)
        w.line(
            smooth(
                [(x - s * 1.8, y + 0.2), (x - s * 0.8, y + 1.0), (x + s * 0.3, y + 1.14), (x + s * 1.3, y + 0.85), (x + s * 1.85, y + 0.5)]
            ),
            0.09,
            DARK,
            (0.8, 0.88),
            ends=(0.2, 0.3),
        )
        w.fill(
            poly(
                [
                    (x - s * 1.85, y - 0.72, "c"),
                    (x - s * 1.45, y - 0.55),
                    (x - s * 0.5, y - 0.78),
                    (x + s * 0.4, y - 0.68),
                    (x + s * 1.2, y - 0.2),
                    (x + s * 2.1, y + 0.62, "c"),
                    (x + s * 1.4, y - 0.5),
                    (x + s * 0.45, y - 1.08),
                    (x - s * 0.5, y - 1.14),
                    (x - s * 1.4, y - 0.92),
                ]
            ),
            INK,
            (0.82, 0.9),
            dry=0,
        )
        for k in range(3):
            p = np.array([x + s * (0.75 + k * 0.42), y - 0.68 + k * 0.26])
            w.line([p, p + [s * 0.25, -0.32], p + [s * 0.55, -0.45]], 0.12, INK, (0.84, 0.9), ends=(1, 0.2))
    # ---- the collar and the little bell, on the arm: she always has it on
    bell = np.array([8.35, 7.55])
    w.line(smooth([(6.0, 8.75), (7.2, 8.35), (8.4, 8.25), (9.8, 8.4), (11.4, 8.9)]), 0.42, INK, (0.72, 0.8), ends=(0.8, 0.8))
    w.shape(oval(*bell, 0.62), "#d6d4c6", 0.15, fill=(0.78, 0.86), draw=(0.8, 0.88))
    w.fill(oval(bell[0] - 0.2, bell[1] + 0.22, 0.16, 0.1, 0.6), "#f4f0e2", (0.84, 0.9), dry=0)
    w.line([bell + [-0.55, -0.08], bell + [0, -0.16], bell + [0.55, -0.08]], 0.09, INK, (0.84, 0.9))
    w.fill(oval(bell[0], bell[1] - 0.36, 0.12), INK, (0.86, 0.92), dry=0)
    w.line([bell + [0, -0.36], bell + [0, -0.6]], 0.08, INK, (0.86, 0.92))
    # ---- whiskers last, with a long brush
    for x, y, dx, dy, b in (
        (-2.8, -2.95, -6.2, 1.0, 0.5),
        (-2.9, -3.3, -6.6, -0.4, 0.35),
        (-2.7, -3.7, -5.9, -2.0, 0.1),
        (2.4, -2.95, 6.0, 1.0, 0.5),
        (2.5, -3.3, 6.5, -0.4, 0.35),
        (2.3, -3.7, 5.8, -2.0, 0.1),
    ):
        p = np.array(f((x, y))[0])
        w.line(smooth([p, p + [dx * 0.5, dy * 0.5 + b], p + [dx, dy]]), 0.1, BONE, (0.88, 0.95), load=1.25, ends=(1, 0.2))
    # ---- what a wall that size does to a painter
    r = np.random.default_rng(8)
    for x, y, c in (
        (2.4, 5.35, INK),
        (3.1, 2.3, INK),
        (4.6, 2.35, INK),
        (8.6, 5.6, INK),
        (12.7, 8.4, INK),
        (15.9, 2.15, INK),
        (6.2, 13.0, INK),
        (11.2, 12.95, INK),
        (2.3, 13.8, INK),
        (1.6, 1.75, SKY),
        (6.3, 1.7, SKY),
        (10.2, 1.8, SKY),
        (12.0, 1.7, SKY),
        (17.4, 1.8, SKY),
        (15.1, 21.6, INK),
    ):
        w.drip(x, y, r.uniform(0.4, 1.5), c, r.uniform(0.05, 0.09))
    for x, y, a, b in (
        (1.2, 20.6, 0.5, 0.3),
        (17.9, 20.9, 0.5, 0.5),
        (16.4, 9.9, 0.3, 0.4),
        (10.4, 22.2, 0.6, 0.2),
        (18.0, 3.2, 0.3, 0.5),
        (1.4, 10.6, 0.4, 0.5),
    ):
        w.lose(
            poly(
                [(x + np.cos(t) * a * r.uniform(0.5, 1.3), y + np.sin(t) * b * r.uniform(0.5, 1.3)) for t in np.linspace(0, 6.28, 12)[:-1]]
            )
        )
    return w


def awake(img, ppm):
    """A quick idea of the open eyes, for the preview only."""
    import cv2

    out = img.astype(np.float32)
    h = img.shape[0]
    yy, xx = np.mgrid[:h, : img.shape[1]]
    X, Y = (xx + 0.5) / ppm, H - (yy + 0.5) / ppm
    from paint import rings

    for i, (x, y) in enumerate(EYES):
        rect = (abs(X - x) < WIDE / 2) & (abs(Y - y) < HIGH / 2)
        m = np.zeros(img.shape[:2], np.uint8)
        cv2.fillPoly(m, [np.round(np.c_[rings(almond(i))[0][:, 0] * ppm, (H - rings(almond(i))[0][:, 1]) * ppm]).astype(np.int32)], 1)
        d = np.hypot((X - x), (Y - y - 0.1))
        iris = np.array([205, 232, 120]) * np.clip(1.15 - d * 0.32, 0.4, 1.2)[..., None]
        pupil = ((X - x) / 0.33) ** 2 + ((Y - y) / 0.86) ** 2 < 1
        iris[pupil] = 12
        out[rect] = np.where((m > 0)[..., None], iris, 14)[rect]
    return np.clip(out, 0, 255).astype(np.uint8)


def eye(n=512):
    """What is behind the shutters. On the left a green curtain with a lamp behind it, on the right the panes: black paint on
    the glass gives the window the shape of an eye."""
    y, x = (np.mgrid[:n, :n] + 0.5) / n
    X, Y = (x - 0.5) * 1.6 * WIDE, (0.5 - y) * 1.6 * HIGH
    r = np.random.default_rng(3)
    fold = sum(
        np.sin(X * k + p + np.sin(Y * 1.3 + p) * 0.12) * a for k, p, a in zip((9, 17, 31, 53), r.uniform(0, 6, 4), (0.5, 0.3, 0.22, 0.12))
    )
    glow = np.exp(-((X / 1.35) ** 2 + ((Y + 0.1) / 0.95) ** 2) * 0.75)
    base = lin("#86b52e")[None, None] * (1 - glow[..., None]) + lin("#eaf07a")[None, None] * glow[..., None]
    ray = 1 + 0.10 * np.sin(np.arctan2(Y, X) * 23 + 3 * np.sin(np.arctan2(Y, X) * 5)) * np.clip(np.hypot(X, Y) * 1.2, 0, 1)
    iris = base * (0.30 + 0.85 * glow)[..., None] * (1 + fold * 0.17)[..., None] * ray[..., None]
    iris[..., 0] *= 0.82 + 0.18 * glow
    import cv2
    from pen import rings

    glass = []
    for i in (0, 1):
        m = np.zeros((n * 2, n), np.uint8)
        ex, ey = EYES[i]
        q = rings(almond(i))[0]
        cv2.fillPoly(
            m,
            [np.round(np.c_[((q[:, 0] - ex) / WIDE + 0.5) * n, (0.5 - (q[:, 1] - ey) / HIGH) * n * 2]).astype(np.int32)],
            255,
            cv2.LINE_AA,
        )
        glass.append(255 - cv2.resize(m, (n, n), interpolation=cv2.INTER_AREA))
    return (srgb(np.clip(iris, 0, 1)) * 255 + 0.5).astype(np.uint8), glass


if __name__ == "__main__":
    from PIL import Image

    if sys.argv[1] == "look":
        ppm = float(sys.argv[3]) if len(sys.argv) > 3 else 36
        a = picture(painting().render(0, W, ppm))
        e = awake(np.zeros_like(a), ppm)
        dusk = np.where((e.max(2) > 60)[..., None], e, awake(a, ppm).astype(np.float32) * 0.28 + 4).astype(np.uint8)
        out = Image.new("RGB", (a.shape[1] * 2 + 170, a.shape[0]), "#7f97b4")
        out.paste(Image.fromarray(a), (0, 0))
        out.paste(Image.fromarray(dusk), (a.shape[1] + 5, 0))
        for i, q in enumerate((a, dusk)):
            out.paste(Image.fromarray(q).resize((136, 172), Image.LANCZOS), (a.shape[1] * 2 + 22, 40 + 220 * i))
        out.save(sys.argv[2])
    else:
        out = sys.argv[2]
        r = painting().render(0, W, 1616 / W, 2048)
        Image.fromarray((srgb(r["art"]) * 255 + 0.5).astype(np.uint8)).save(f"{out}/giant.png")
        # the same three channels as the long wall, all in the past: nobody sees this one being painted. Green says where there are two coats
        t = r["when"]
        two = np.clip((t[..., 1] - t[..., 0]) * 8, 0, 1) * 0.16
        k = np.dstack([two * 0, two, t[..., 2]])
        Image.fromarray((k * 255 + 0.5).astype(np.uint8)).resize((808, 1024), Image.BOX).save(f"{out}/giant_order.png")
        iris, (g0, g1) = eye()
        a = np.hstack(
            [np.full(g0.shape, 255, np.uint8), np.vstack([np.asarray(Image.fromarray(g).resize((512, 256), Image.BOX)) for g in (g0, g1)])]
        )
        Image.fromarray(np.dstack([np.hstack([iris, np.full_like(iris, 6)]), a])).save(f"{out}/giant_eye.png")
