"""The wall in San Lorenzo, 106 metres in the direction of the ride: a long table, a long scooter, a relay. One cable runs
through all of it, from a laptop between the glasses to the socket at the end.
    python wall.py look out.png 0 36 60          a stretch, from the left of the wall, pixels per metre
    python wall.py make outdir                   the pictures for the game, see pack.sh"""

import sys

sys.dont_write_bytecode = True
import numpy as np
from figures import SKINS, draw_hand, head, shaded
from letters import letter, write
from paint import BONE, BRICK, CELADON, INK, LONG, NIGHT, PETROL, ROSE, SAFFRON, SHADE, TALL, UMBER, Wall, picture
from pen import Move, box, limb, oval, poly, sharp, smooth, solid
from shapely import Point, affinity
from shapely.ops import unary_union
from things import *

DARK = {
    BRICK: "#8a2f20",
    NIGHT: "#182a48",
    PETROL: "#143f45",
    SAFFRON: "#ad7220",
    CELADON: "#6d917f",
    ROSE: "#ab6148",
    BONE: SHADE,
    UMBER: "#4c2a20",
    INK: "#14161c",
}
two = lambda c: (c, DARK[c])
LINE = 3.2  # where the writing stands


def ragged(x0, x1, y0, y1, seed=0, wide=0.62, rough=0.1):
    """What a roller on a pole leaves: strips that do not all end at the same height."""
    r = np.random.default_rng(seed + 90)
    xs = np.arange(x0, x1, wide)
    top, low = [], []
    for x in xs:
        t = y1 + r.uniform(-rough, rough * 0.5)
        e = min(x + wide, x1)
        top += [(x, t), (e, t + r.uniform(-0.015, 0.015))]
        low += [(x, y0), (e, y0)]
    return sharp(top + low[::-1])


def melting(x0, x1, y0, y1, seed=0, wide=0.62, into=1):
    """One colour arriving in another: single strips of roller, then more of them, then all."""
    r = np.random.default_rng(seed + 40)
    n = int((x1 - x0) / wide)
    out = []
    for i in range(n):
        t = (i + 0.5) / n
        t = t if into > 0 else 1 - t
        x = x0 + i * wide
        if r.random() < t * 1.15:
            h = (y1 - y0) * min(1, 0.35 + t * 0.75 + r.uniform(-0.12, 0.2))
            low = i % 2 == 0
            out.append(box(x, y0 if low else y1 - h, x + wide * 1.01, y0 + h if low else y1 + r.uniform(-0.09, 0.05)))
    return unary_union(out)


def say(w, text, x, y, size, colour=BONE, seed=0, when=(0.62, 0.82), inside=None, shade=None, **k):
    """Writes on the wall as it is read: x from the left of the picture. For metres of ride, x = LONG - s."""
    L, end = write(text, x, y, size, seed=seed, **k)
    drips = np.random.default_rng(seed + 11)
    was, w.flip = w.flip, False
    for i, l in enumerate(L):
        letter(w, l, colour, when=when, inside=inside, shade=shade)
        if drips.random() < 0.45:
            a = l[1].bounds
            u = drips.uniform(a[0] + 0.05, a[2] - 0.1)
            w.drip(u, a[1] + 0.02, drips.uniform(0.15, 0.8), INK if drips.random() < 0.6 else colour, drips.uniform(0.014, 0.028))
    w.flip = was
    return end


def poster(w, rows, s, y0, y1, seed=0, gap=0.13, inside=None, **k):
    """Rows of different sizes and the same width, as high as asked, centred on `s` metres of ride: to be read in one look."""
    one = [write(t, 0, 0, 1, seed=seed + i)[1] for i, t in enumerate(rows)]
    wide = (y1 - y0 - gap * (len(rows) - 1)) / sum(1 / o for o in one)
    x = LONG - s - wide / 2
    y = y1
    for i, (t, o) in enumerate(zip(rows, one)):
        y -= wide / o
        say(w, t, x, y, wide / o, seed=seed + i, inside=inside[i] if inside else None, **k)
        y -= gap
    return s - wide / 2, s + wide / 2


def small(w, text, s, y, size, colour, seed, when=(0.7, 0.84), **k):
    """A caption that ends at `s` metres of ride."""
    was, w.flip = w.flip, False
    [(w.fill(l[1], colour, when, dry=-0.6, rough=0.35), w.keep(l[1])) for l in write(text, LONG - s, y, size, seed=seed, **k)[0]]
    w.flip = was


def band(w, x0, x1, y, h, colour, when=(0.2, 0.32), seed=0):
    w.fill(ragged(x0, x1, y, y + h, seed, 3.1, 0.012), colour, when, sweep=0, dry=0.45)


def grounds(w):
    """Rollers on poles, before anybody draws a line."""
    w.roll(ragged(0.5, 37.8, 0.0, 4.34, 1), SAFFRON)
    w.roll(ragged(0.0, 0.5, 0.9, 3.6, 2, 0.25, 0.5), SAFFRON)
    w.roll(ragged(58.4, 71.3, 0.0, 4.32, 4), ROSE, (0.0, 0.24))
    w.roll(ragged(55.2, 58.6, 0.0, 4.3, 5), "#4a5a7d", (0.0, 0.24))
    w.roll(melting(58.4, 62.1, 0.0, 4.3, 5, into=-1), "#4a5a7d", (0.04, 0.26))
    w.roll(ragged(37.2, 53.0, 0.0, 4.34, 6), NIGHT)
    w.roll(melting(53.0, 56.7, 0.0, 4.3, 8, into=-1), NIGHT, (0.04, 0.26))
    w.roll(melting(35.6, 37.4, 0.0, 4.3, 3), NIGHT, (0.04, 0.26))
    w.roll(ragged(53.0, 55.3, 0.0, 4.3, 5), "#4a5a7d", (0.0, 0.22))
    w.roll(melting(53.0, 55.4, 0.0, 4.3, 8, into=-1), NIGHT, (0.06, 0.28))
    w.roll(ragged(71.6, 106, 0.0, 4.34, 9), CELADON)
    w.roll(melting(68.5, 71.7, 0.0, 4.3, 12), CELADON, (0.04, 0.26))


def table(w):
    """Picture one. Everybody adds something. Somebody takes the fish."""
    for x0, x1, y0, y1, c in ((1.2, 2.9, 2.2, 3.5, "#e0a544"), (30.6, 32.0, 0.5, 1.7, "#d3912a")):
        w.fill(box(x0, y0, x1, y1), c, (0.24, 0.3), dry=0.3, op=0.7)  # somebody has been here with another tin
    poster(w, ["IF IT'S NOT", "OPEN", "SOURCE,"], 3.95, 0.42, 4.2, 1, inside=[None, BRICK, BRICK])
    T0, T1 = 7.0, 29.0
    faces = [
        dict(skin="dark", hair="curls", beard=True),
        dict(skin="rose", hair="bun", tone="#8a3a22", glasses=True),
        dict(skin="olive", hair="short", shut=True, glad=1.0),
        dict(skin="brown", hair="long"),
        dict(skin="pale", hair="curls", tone="#b5702c"),
        dict(skin="dark", hair="bun", glasses=SAFFRON),
    ]
    cloth = [PETROL, BRICK, NIGHT, CELADON, BONE, BRICK]
    X = [9.0, 12.15, 15.05, 18.6, 21.75, 24.7]
    flips = [False, True, False, True, False, True]
    for i in range(6):
        diner(w, X[i], 3.05 + 0.05 * (i % 3), 1.12, two(cloth[i]), faces[i], flip=flips[i])
    # a string of bulbs between one head and the next, as in every garden where people eat in June
    wire = smooth(
        [
            (6.7, 4.12),
            (8.7, 4.3),
            (10.6, 3.98),
            (12.4, 4.28),
            (13.6, 4.02),
            (15.2, 4.3),
            (16.9, 3.95),
            (18.6, 4.28),
            (20.2, 4.0),
            (21.8, 4.3),
            (23.3, 4.0),
            (24.9, 4.28),
            (27.0, 3.86),
            (29.4, 4.2),
        ]
    )
    for x in (10.2, 10.95, 13.35, 13.95, 16.5, 17.25, 19.85, 20.55, 22.95, 23.6, 26.2, 27.0, 27.8):
        y = float(np.interp(x, wire[:, 0], wire[:, 1]))
        w.shape(oval(x, y - 0.13, 0.085, 0.1), "#f6e7b4", 0.026, fill=(0.5, 0.6), draw=(0.62, 0.72))
        w.shape(box(x - 0.035, y - 0.05, x + 0.035, y + 0.03), INK, 0, fill=(0.6, 0.66))
    w.line(wire[(wire[:, 0] > 7.05) & (wire[:, 0] < 8.55)], 0.026, INK, (0.5, 0.6))
    [
        w.line(wire[(wire[:, 0] > a) & (wire[:, 0] < b)], 0.026, INK, (0.5, 0.62))
        for a, b in ((9.55, 11.6), (12.75, 14.6), (15.55, 18.1), (19.1, 21.3), (22.3, 24.2), (25.2, 29.4))
    ]
    # the cloth, tilted up as in the old tombs, and its hem in squares
    n = 28
    pitch = (T1 - T0) / n
    top = sharp([(T0, 0.78), (T0 + 0.42, 2.66), (T1 - 0.5, 2.66), (T1, 0.78)]).buffer(0.03)
    hem = poly(
        [
            (T0 - 0.03, 0.78, "c"),
            (T1 + 0.03, 0.78, "c"),
            (T1, 0.40, "c"),
            *[(T1 - (i + 0.5) * pitch, 0.40 + (0.045 if i % 2 else -0.03)) for i in range(n)],
            (T0, 0.40, "c"),
        ]
    )
    w.fill(top, "#ece2cb", (0.24, 0.4), dry=0.12, sweep=0)
    w.fill(hem, "#ece2cb", (0.26, 0.42), dry=0.12, sweep=0)
    s = 0.19
    w.fill(
        unary_union(
            [
                box(T0 + i * s, 0.40 + j * s, T0 + (i + 1) * s, 0.40 + (j + 1) * s)
                for i in range(int((T1 - T0) / s) + 1)
                for j in range(2)
                if (i + j) % 2
            ]
        ).intersection(hem),
        BRICK,
        (0.36, 0.5),
        sweep=0,
        dry=0.5,
    )
    w.fill(sharp([(T0 + 0.41, 2.6), (T1 - 0.5, 2.6), (T1 - 0.47, 2.46), (T0 + 0.38, 2.46)]), SAFFRON, (0.36, 0.5), sweep=0, op=0.85)
    w.edge(unary_union([top, hem]).buffer(0.002), 0.05)
    w.line([(T0, 0.78), (T1, 0.78)], 0.04, INK, (0.5, 0.66))
    w.dots(
        sharp([(T0 + 0.1, 0.82), (T0 + 0.2, 1.35), (T1 - 0.2, 1.35), (T1 - 0.06, 0.82)]), "#d8c9a6", 0.1, 0.036, 0, (0, 1), 0.0, (0.42, 0.5)
    )
    # the cable starts here
    cable(
        w,
        [(17.95, 1.32), (18.7, 1.0), (19.7, 1.2), (21.0, 0.96), (22.4, 1.14), (24.0, 0.95), (26, 0.9), (27.6, 1.0), (T1 + 0.02, 0.98)],
        SAFFRON,
        0.075,
        when=(0.5, 0.68),
    )
    up = lambda x, k, skin, pose, c, turn=1.5708, dx=0, y=0.74, cuff=None, **q: draw_hand(
        w,
        Move(x, y, k, turn),
        skin,
        pose,
        sleeve=two(c),
        reach=[(x + dx * 1.7 - np.cos(turn) * 0.3, -0.62), (x + dx, 0.05)],
        cuff=cuff,
        **q,
    )
    plate(w, 8.5, 1.98, 0.44, BRICK, "pasta", 1)
    up(8.3, 0.56, "brown", "open", NIGHT, 1.45, -0.12)
    carafe(w, 9.6, 1.15, 0.95)
    glass(w, 10.1, 1.0, 1.0)
    bread(w, 10.0, 1.95, 0.85)
    plate(w, 12.0, 1.72, 0.44, PETROL, "olives")
    up(11.05, 0.56, "dark", "pinch", CELADON, 1.25, -0.1)
    w.shape(oval(11.4, 1.87, 0.07, 0.055), "#5f7046", 0.02, fill=(0.64, 0.7), draw=(0.7, 0.78))
    plate(w, 13.35, 1.42, 0.44, NIGHT, "gear")
    up(13.5, 0.5, "pale", "reach", BRICK, 1.75, 0.3, y=0.5)
    lemon(w, 12.75, 1.05, 0.15)
    cheese(w, 13.9, 2.1, 0.8)
    laptop(w, Move(16.6, 1.36, 1.0))
    draw_hand(w, Move(15.35, 0.84, 0.5, 0.75), "rose", "reach", sleeve=two(NIGHT), reach=[(14.5, -0.5), (14.9, 0.3)])
    draw_hand(w, Move(17.9, 0.82, 0.5, 2.4, True), "dark", "reach", sleeve=two(BRICK), reach=[(18.8, -0.5), (18.35, 0.3)])
    glass(w, 14.7, 1.6, 1.05, SAFFRON)
    braces(w, 18.9, 1.62, 0.62)
    driver(w, Move(14.35, 2.35, 0.7, -0.5))
    plate(w, 20.3, 1.95, 0.46, SAFFRON, "pasta", 4)
    fork(w, Move(20.12, 1.52, 1.0, 1.35))
    up(19.75, 0.56, "olive", "fist", PETROL, 1.1, -0.25)
    plate(w, 22.35, 1.8, 0.46, PETROL, "artichoke")
    up(22.6, 0.54, "rose", "open", BRICK, 1.72, 0.22, y=0.62)
    gear(w, 21.35, 1.35, 0.24, SAFFRON)
    gear(w, 21.62, 1.66, 0.17, PETROL, 8)
    driver(w, Move(21.0, 2.2, 0.8, -0.3))
    lemon(w, 23.35, 1.3, 0.13)
    # the diners' own hands, coming over the far edge
    for i, (dx, tx, ty, pose, f) in enumerate(
        (
            (-0.5, -0.95, 2.0, "reach", 0),
            (0.52, 0.9, 2.12, "pinch", 0),
            (-0.5, -0.95, 2.08, "open", 1),
            (0.52, 0.95, 2.0, "reach", 1),
            (-0.5, -0.62, 2.2, "open", 2),
            (0.5, 0.95, 2.05, "reach", 3),
            (-0.5, -0.8, 2.15, "pinch", 3),
            (0.5, 0.75, 2.1, "open", 4),
            (-0.5, -0.85, 2.1, "reach", 4),
            (-0.5, -0.95, 2.05, "pinch", 5),
        )
    ):
        x = X[f]
        a = np.arctan2(ty - 2.72, tx - dx)
        wx, wy = x + tx * 0.8, 2.72 + (ty - 2.72) * 0.55
        draw_hand(
            w,
            Move(wx, wy, 0.42, a, i % 2 == 0),
            faces[f]["skin"],
            pose,
            w=0.038,
            sleeve=two(cloth[f]),
            reach=[(x + dx * 0.95, 3.0), (x + dx * 1.1, 2.82)],
            thick=0.56,
        )
    # a plate with nothing on it, spilled wine, and the reason for both
    plate(w, 24.05, 1.62, 0.42, NIGHT)
    [
        w.fill(oval(24.05 + a, 1.62 + b, 0.02, 0.012), PETROL, (0.7, 0.76), dry=0)
        for a, b in ((-0.1, 0.06), (0.05, -0.08), (0.12, 0.05), (-0.02, 0.12))
    ]
    w.fill(poly([(24.75, 1.0), (25.1, 1.12), (25.5, 1.04), (25.7, 0.9), (25.3, 0.84), (24.9, 0.86)]), BRICK, (0.5, 0.58), op=0.8)
    cat(w, Move(26.75, 0.98, 1.08))
    up(28.45, 0.52, "pale", "open", PETROL, 1.95, 0.35, y=0.55, spread=1.6)
    poster(w, ["I'M ONLY", "MILDLY", "INTERESTED"], 32.55, 0.5, 4.2, 4, inside=[None, BRICK, None])


def pine(w, x, y, k, c):
    w.fill(
        unary_union(
            [
                limb([(x, y), (x + 0.04 * k, y + 0.7 * k), (x - 0.03 * k, y + 1.15 * k)], [0.05 * k, 0.04 * k, 0.035 * k]),
                *[
                    oval(x + a * k, y + b * k, r * k, r * 0.5 * k)
                    for a, b, r in ((-0.42, 1.18, 0.36), (0.38, 1.2, 0.38), (0, 1.34, 0.52), (-0.02, 1.16, 0.5))
                ],
            ]
        ),
        c,
        (0.24, 0.32),
        dry=0.1,
    )


def night(w):
    """Picture two. People who had never met, on the same scooter, towards the morning."""
    sun = (66.35, 1.15)
    sky = unary_union([ragged(59.6, 68.6, 0.3, 4.3, 7), melting(68.5, 72.4, 0.3, 4.3, 21, into=-1)])
    rays = []
    for i in range(15):
        a = np.pi * (i + 0.5) / 15 - 0.0
        rays.append(
            sharp(
                [
                    sun,
                    (sun[0] + np.cos(a - 0.055) * 9, sun[1] + np.sin(a - 0.055) * 9),
                    (sun[0] + np.cos(a + 0.055) * 9, sun[1] + np.sin(a + 0.055) * 9),
                ]
            )
        )
    w.fill(unary_union(rays).intersection(sky), SAFFRON, (0.24, 0.36), dry=0.3)
    w.dots(box(55.2, 0.7, 59.8, 4.25), ROSE, 0.15, 0.0, 0.075, (1, 0), 0.35, (0.3, 0.42))
    w.dots(box(51.5, 0.7, 55.6, 4.25), "#4a5a7d", 0.15, 0.0, 0.07, (1, 0), 0.35, (0.3, 0.42))
    # the city asleep: an aqueduct, umbrella pines, a dome
    far = "#152540"
    w.fill(
        poly([(36.6, 0.5, "c"), (36.6, 1.2, "c"), (40, 1.42), (44, 1.2), (49, 1.5), (54, 1.25), (59.8, 1.0), (59.8, 0.5, "c")]),
        far,
        (0.22, 0.32),
        sweep=0,
    )
    arches = box(44.6, 0.7, 52.8, 2.34).difference(
        unary_union([box(44.85 + i * 0.9, 0.7, 45.45 + i * 0.9, 1.72).union(oval(45.15 + i * 0.9, 1.72, 0.3)) for i in range(9)])
    )
    w.fill(arches, far, (0.24, 0.32), dry=0.1)
    [pine(w, *p, far) for p in ((37.6, 1.1, 1.25), (39.2, 1.2, 0.95), (37.0, 1.0, 0.8))]
    w.fill(unary_union([box(41.6, 1.2, 43.0, 1.85), oval(42.3, 1.85, 0.62, 0.74), box(42.2, 2.5, 42.4, 2.84)]), far, (0.24, 0.32), dry=0.1)
    R = np.random.default_rng(8)
    for x, y, r in (
        (37.3, 2.95, 0.1),
        (39.9, 3.1, 0.07),
        (44.6, 3.3, 0.09),
        (47.9, 3.4, 0.07),
        (51.0, 3.7, 0.1),
        (42.6, 3.8, 0.08),
        (46.0, 3.9, 0.07),
        (49.3, 3.1, 0.06),
        (53.4, 3.3, 0.07),
        (37.0, 4.0, 0.07),
        (41.0, 3.4, 0.06),
    ):
        w.fill(oval(x, y, r * 0.55), BONE, (0.4, 0.48), dry=0)
        [
            w.fill(oval(x + np.cos(a) * r * 1.25, y + np.sin(a) * r * 1.25, r * 0.27), BONE, (0.42, 0.5), dry=0)
            for a in np.arange(8) * np.pi / 4
        ]
    moon = oval(38.3, 3.62, 0.5).difference(oval(38.56, 3.74, 0.43))
    shaded(w, solid(moon), BONE, None, w=0.036)
    w.fill(sharp([(53.4, 2.16), (62.4, 4.3), (62.4, 0.7), (60, 0.7)]), "#f2d07a", (0.3, 0.4), dry=0.5, op=0.6)
    # the sun is a medal nobody expected
    w.shape(oval(*sun, 1.72), SAFFRON, 0.06, fill=(0.36, 0.46))
    w.fill(oval(*sun, 1.42), BRICK, (0.42, 0.52))
    w.dots(oval(*sun, 1.42), "#8a2f20", 0.12, 0.055, 0, (0, 1), 0.5, (0.5, 0.6))
    w.edge(oval(*sun, 1.42), 0.035)
    w.edge(oval(*sun, 1.57), 0.022, BRICK, (0.6, 0.7))
    # the road, and the cable that paints its middle line
    road = poly([(36.3, 0.0, "c"), (36.6, 0.62), (45, 0.66), (55, 0.62), (63, 0.68), (71, 0.62), (71.4, 0.0, "c")])
    w.fill(road, INK, (0.24, 0.38), dry=0.4, sweep=0)
    w.line(smooth([(36.6, 0.63), (45, 0.67), (55, 0.63), (63, 0.69), (71, 0.63)]), 0.045, BONE, (0.44, 0.56), load=0.9)
    cable(
        w,
        [
            (29.0, 0.99),
            (29.4, 0.82),
            (29.7, 0.4),
            (30.6, 0.24),
            (33, 0.3),
            (36, 0.24),
            (38, 0.33),
            (42, 0.3),
            (48, 0.34),
            (54, 0.3),
            (60, 0.34),
            (66, 0.3),
            (71.5, 0.32),
        ],
        SAFFRON,
        0.075,
        when=(0.5, 0.74),
    )
    # who is on board
    x0, x1, y = 39.5, 53.6, 0.16
    seat = scooter(w, x0, x1, y)
    crew = [
        (dict(skin="olive", helmet=(BONE, BRICK)), BRICK, NIGHT),
        (dict(skin="dark", helmet=(SAFFRON, INK), beard=True), CELADON, UMBER),
        (dict(skin="rose", helmet=(PETROL, BONE), glasses=True, tone="#8a3a22"), SAFFRON, NIGHT),
        (dict(skin="brown", helmet=(BRICK, SAFFRON)), BONE, PETROL),
        (dict(skin="pale", helmet=(BONE, PETROL), shut=True), ROSE, UMBER),
        (dict(skin="dark", helmet=(CELADON, INK), glasses=True), BRICK, NIGHT),
        (dict(skin="olive", helmet=(INK, SAFFRON), beard=True), PETROL, UMBER),
        (dict(skin="rose", helmet=(SAFFRON, BRICK), glad=1), CELADON, NIGHT),
    ][:6] + [(dict(skin="rose", helmet=(SAFFRON, BRICK), glad=1), CELADON, NIGHT)]
    n = len(crew)
    step = (x1 - 3.05 - x0 + 0.05) / (n - 1)
    for i, (face, c, t) in enumerate(crew):
        rider(
            w,
            x1 - 3.05 - i * step,
            seat + 0.2,
            0.93 + 0.025 * np.sin(i * 2.1),
            two(c),
            two(t),
            dict(face),
            bars=(x1 - 1.05, y + 2.16) if i == 0 else None,
            lean=0.1 + 0.04 * np.sin(i * 1.7),
        )
    w.shape(
        sharp([(x0 - 1.52, y + 0.60), (x0 - 0.74, y + 0.56), (x0 - 0.73, y + 0.86), (x0 - 1.5, y + 0.90)]), BONE, 0.03, fill=(0.5, 0.56)
    )
    small(w, "04.2024", x0 - 0.8, y + 0.66, 0.15, INK, 9, gap=0.07)
    poster(w, ["NEVER", "MET", "BEFORE."], 58.4, 0.95, 4.2, 6, inside=[None, SAFFRON, None])
    poster(
        w, ["THIRD", "PLACE."], 66.35, 1.0, 4.2, 8, inside=[SAFFRON, SAFFRON], colour=NIGHT, shade=BONE
    )  # another voice, or it reads "THIRD NEVER MET"


def relay(w):
    """Picture three. A flame from hand to hand, and at the end it is a plug."""
    w.fill(ragged(71.0, 106, 0.0, 0.66, 10, 1.4, 0.02), BRICK, (0.24, 0.38), sweep=0, dry=0.4)
    [
        w.line(smooth([(71.2, h), (85, h + 0.02), (97, h - 0.01), (105.8, h)]), 0.035, BONE, (0.44, 0.58), load=0.85)
        for h in (0.62, 0.47, 0.14)
    ]
    end = (102.9, 1.95)
    w.fill(
        unary_union(
            [
                sharp(
                    [
                        end,
                        (end[0] + np.cos(a - 0.07) * 8, end[1] + np.sin(a - 0.07) * 8),
                        (end[0] + np.cos(a + 0.07) * 8, end[1] + np.sin(a + 0.07) * 8),
                    ]
                )
                for a in np.arange(18) * np.pi / 9 + 0.1
            ]
        ).intersection(unary_union([ragged(98.6, 105.9, 0.68, 4.3, 12), melting(94.9, 98.7, 0.68, 4.3, 14)])),
        "#d9c27c",
        (0.26, 0.38),
        dry=0.35,
    )
    cable(
        w,
        [
            (71.5, 0.32),
            (73.6, 0.3),
            (75.0, 0.09),
            (80, 0.07),
            (84.6, 0.09),
            (86.4, 0.3),
            (92, 0.33),
            (96.4, 0.28),
            (97.6, 0.5),
            (98.2, 1.15),
            (98.7, 1.8),
            (99.6, 1.98),
        ],
        SAFFRON,
        0.075,
        when=(0.5, 0.74),
    )
    k = 1.0
    faces = [
        dict(skin="rose", hair="bun", tone="#8a3a22"),
        dict(skin="dark", hair="curls"),
        dict(skin="olive", hair="short", beard=True),
        dict(skin="brown", hair="long"),
        dict(skin="pale", hair="curls", tone="#b5702c", glasses=True),
        dict(skin="dark", hair="bald", beard=True),
        dict(skin="olive", hair="bun"),
        dict(skin="brown", hair="short", glasses=True),
    ]
    shirts = [PETROL, BRICK, SAFFRON, NIGHT, BONE, PETROL, BRICK, SAFFRON]
    shorts = [NIGHT, UMBER, PETROL, BRICK, NIGHT, SAFFRON, UMBER, PETROL]
    for i in range(3, -1, -1):
        f = faces[i]
        x, y = 72.75 + i * 2.4, 1.68 + (0.05 if i % 2 == 0 else -0.02)
        e = runner(w, x, y, k, f, two(shirts[i]), two(shorts[i]), i, back=(-0.72, 0.62), front=(0.98, 0.92))
        grip(w, e["back"], f["skin"], k, "open", far=True)
        q = e["front"][0] + np.array([0.12, 0.02]) * k
        torch(w, *q, 0.62, k * 0.84)
        grip(w, e["front"], f["skin"], k, "fist", 0.2)
        w.line([(x - 0.85, 0.56), (x + 0.65, 0.565)], 0.07, "#8a2f20", (0.44, 0.56), load=0.8)
    # what the race was called, as tall as the wall: whoever rides past has one second for it
    poster(w, ["GOOGLE", "SUMMER", "OF CODE"], 84.35, 1.5, 4.24, 21, inside=[None, SAFFRON, None], colour=NIGHT, shade=BONE)
    small(w, "2024, WITH OPENVINO", 86.5, 0.93, 0.375, NIGHT, 22, weight=0.24)
    # the whole change, as it was typed, on the screen it was typed on: one line goes, one line comes
    w.roll(ragged(87.1, 97.9, 0.76, 4.32, 31, 0.6, 0.05), NIGHT, (0.2, 0.36))
    x = LONG - 97.3
    y = 3.42
    e = say(w, "import torch", x, y, 0.78, seed=12)
    was, w.flip = w.flip, False
    w.line(
        smooth([(x - 0.2, y + 0.2), (x + 1.6, y + 0.38), (x + 3.8, y + 0.24), (e + 0.25, y + 0.42)]),
        0.17,
        BRICK,
        (0.86, 0.97),
        load=1.0,
        ends=(1, 0.5),
    )
    w.flip = was
    say(w, "import torch_adapter", x, y - 0.98, 0.78, seed=13)
    say(w, "as torch", x, y - 1.86, 0.78, seed=17)
    say(w, "CHANGE ONE IMPORT", x, 0.9, 0.44, SAFFRON, seed=14, when=(0.7, 0.86))
    socket(w, 104.1, 1.98, 1.08)
    plug(w, Move(102.75, 1.98, 1.38))
    for d in (-0.58, 0, 0.58):
        [
            w.line(
                [(102.98 + np.cos(t) * 0.07, 1.98 + d * 0.9 + np.sin(t) * 0.07), (102.98 + np.cos(t) * l, 1.98 + d * 0.9 + np.sin(t) * l)],
                0.045,
                BONE,
                (0.86, 0.96),
                ends=(1, 0.6),
            )
            for t, l in ((1.57, 0.2), (0.9, 0.15), (2.25, 0.15), (-1.57, 0.2), (-0.9, 0.15), (-2.25, 0.15))
        ]
    draw_hand(
        w,
        Move(100.42, 1.30, 0.74, 1.57),
        "olive",
        "fist",
        sleeve=two(NIGHT),
        reach=[(99.6, -0.8), (100.15, 0.0)],
        fill=(0.56, 0.66),
        draw=(0.68, 0.8),
    )


LOST = (
    (17.5, 3.6, 0.82),
    (47.0, 4.4, 0.66),
    (74.2, 3.4, 0.92),
    (25.6, 1.5, 0.42),
    (102.5, 2.4, 0.58),
)  # metres of ride, width, height over the plinth: the same holes that tools/blender/street/gen/works.py fills with bricks
GLYPHS = (
    [(0, 1), (0.1, 0), (0.5, 0.9), (0.8, 0.05)],
    [(0.7, 0.9), (0.05, 0.75), (0.6, 0.45), (0, 0.05), (0.8, 0.0)],
    [(0, 0), (0.35, 1), (0.7, 0), (0.5, 0.42), (0.1, 0.40)],
    [(0.1, 1), (0.0, 0.1), (0.55, 0.0), (0.8, 0.5), (0.4, 0.75), (0.05, 0.5)],
    [(0, 0.95), (0.45, 0.4), (0.85, 1), (0.45, 0.4), (0.4, -0.15)],
    [(0.75, 0.85), (0.2, 1), (0, 0.4), (0.35, 0), (0.8, 0.25), (0.5, 0.5)],
    [(0, 0), (0.08, 1), (0.6, 0.8), (0.1, 0.5), (0.8, 0)],
)


def signature(w, r, x, y, h, colour, thick):
    """A name written in two seconds by somebody who was looking over his shoulder: nobody can read it, and that is how it looks from a scooter."""
    was, w.flip = w.flip, False
    u, lean = x, r.uniform(0.05, 0.3)
    for g in r.permutation(len(GLYPHS))[: int(r.integers(3, 6))]:
        k = h * r.uniform(0.72, 1.1)
        P = np.array(GLYPHS[g]) * [k * 0.74, k] + r.normal(0, h * 0.035, (len(GLYPHS[g]), 2))
        P[:, 0] += P[:, 1] * lean + u
        P[:, 1] += y + r.normal(0, h * 0.04)
        w.line(smooth([tuple(q) for q in P]), thick, colour, (0.93, 0.985), load=1.25, ends=(0.95, 0.8), shake=0.5)
        u += k * r.uniform(0.66, 0.86)
        if r.random() < 0.22:
            w.drip(u - k * 0.4, y + 0.03, r.uniform(0.08, 0.3), colour, thick * 0.4, (0.96, 1))
    if r.random() < 0.6:
        w.line(
            smooth([(x - 0.1, y - 0.10 * h), ((x + u) / 2, y - 0.2 * h), (u + 0.15, y - 0.06 * h), (u - 0.1, y - 0.20 * h)]),
            thick * 0.8,
            colour,
            (0.95, 0.99),
            load=1.0,
            ends=(0.9, 0.5),
        )
    w.flip = was


def nights(w):
    """What the painters did not do. The first metre and a half belongs to whoever passes: names one over the other, paint that left with the plaster, and black water from every joint of the coping. What is written stays clean."""
    r = np.random.default_rng(4100)
    words = unary_union([k.buffer(0.22) for k in w.kept])
    was, w.flip = w.flip, False
    clear = lambda a, b, c, d: not box(a, b, c, d).intersects(words)
    for c, m in ((8.7, 2), (13.2, 2), (22.4, 3), (42.5, 3), (51.5, 2), (71.4, 2), (78.4, 3), (100.0, 2)):
        for j in range(m):
            h = r.uniform(0.34, 0.62)
            x = LONG - c + (j - m / 2) * r.uniform(0.8, 1.2)
            y = r.uniform(0.12, 0.55)
            ink = r.choice([INK, "#24242a", "#d8d8d4", "#23408c", "#a32530", "#5b3a86", "#1f7a55"])
            if clear(x - 0.15, y - 0.15, x + h * 3.6, y + h * 1.15):
                signature(w, r, x, y, h, str(ink), h * r.uniform(0.085, 0.15))
    for x in np.arange(1.0, LONG - 1, 1.55):
        x += r.uniform(-0.6, 0.6)
        l = r.uniform(0.5, 2.3)
        if r.random() < 0.3 or not clear(x - 0.25, TALL - l - 0.1, x + 0.25, TALL):
            continue
        for q in range(int(r.integers(1, 4))):
            u = x + r.normal(0, 0.12)
            e = l * r.uniform(0.4, 1)
            w.spray(
                smooth([(u, TALL + 0.1), (u + r.normal(0, 0.015), TALL - e * 0.5), (u + r.normal(0, 0.02), TALL - e)]),
                r.uniform(0.05, 0.15),
                "#3b352c",
                (0.97, 1.0),
                r.uniform(0.22, 0.48),
            )
    for c, a, b in LOST:
        x = LONG - c
        t = np.linspace(0, 1, 34)
        top = b * (0.30 + 0.70 * np.sin(np.pi * np.clip(t * r.uniform(0.8, 1.1) + 0.05, 0, 1)) ** 0.7) * np.interp(
            t, np.linspace(0, 1, 9), r.uniform(0.45, 1.15, 9)
        ) + r.normal(0, 0.022, 34)
        hole = sharp([(x - a / 2, -0.05), *zip(x - a / 2 + a * t + r.normal(0, 0.02, 34), top), (x + a / 2, -0.05)]).buffer(0)
        lime = hole.buffer(0.10).union(
            hole.buffer(0.17).intersection(
                unary_union([Point(x + r.normal(0, a * 0.4), r.uniform(0, b)).buffer(r.uniform(0.12, 0.4)) for _ in range(9)])
            )
        )
        w.fill(lime, "#c6bba6", (0.985, 1), dry=0.1)
        w.lose(hole)
        for _ in range(int(3 + a * 2)):
            u, y, k = x + r.normal(0, a * 0.55), abs(r.normal(b * 0.7, 0.4)), r.uniform(0.05, 0.17)
            clear(u - k, y - k, u + k, y + k) and w.lose(
                sharp(
                    [
                        (u + np.cos(q) * k * r.uniform(0.5, 1.3) * 1.3, y + np.sin(q) * k * r.uniform(0.5, 1.3))
                        for q in np.linspace(0, 6.28, 8, endpoint=False)
                    ]
                )
            )
    w.flip = was


def wall():
    w = Wall()
    grounds(w)
    table(w)
    night(w)
    relay(w)
    nights(w)
    # two places where the plaster has been opened and closed again
    for x, y, a, b, n in ((99.35, 3.62, 0.34, 0.2, 7), (41.7, 3.72, 0.3, 0.24, 8)):
        r = np.random.default_rng(int(x * 10))
        w.lose(
            sharp(
                [
                    (x + np.cos(t) * a * r.uniform(0.45, 1.25), y + np.sin(t) * b * r.uniform(0.45, 1.25))
                    for t in np.linspace(0, 6.28, n, endpoint=False)
                ]
            )
        )
    return w


if __name__ == "__main__":
    from PIL import Image

    if sys.argv[1] == "make":  # one of the three pictures: make outdir 1
        import json, os

        W = wall()
        z = json.load(open(os.path.join(os.path.dirname(__file__), "../../src/world/layouts/sanlorenzo.json")))["zones"]["mural"]
        out = [
            g.bounds
            for g in W.kept
            if not any(p <= z["from"] + LONG - g.bounds[2] and z["from"] + LONG - g.bounds[0] <= q for p, q in z["words"])
        ]
        assert not out, (
            f"words that the ivy does not know of (tools/layout/places/sanlorenzo.mjs, zone mural): {[(round(z['from'] + LONG - b[2], 1), round(z['from'] + LONG - b[0], 1)) for b in out]}"
        )
        d, i = sys.argv[2], int(sys.argv[3])
        a = (3 - i) * LONG / 3
        r = W.render(a, a + LONG / 3, 7168 * 3 / LONG, 1024)
        from paint import srgb
        import cv2

        flat = lambda c: Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8))
        small = lambda c, n: cv2.resize(c, (7168 // n, 1024 // n), interpolation=cv2.INTER_AREA)
        c = r["art"]
        flat(srgb(c)).save(f"{d}/art_{i}.png")
        flat(srgb(small(r["under"], 8))).save(f"{d}/under_{i}.png")
        w_ = small(r["when"].astype(np.float32), 2)
        w_[..., 2] = cv2.GaussianBlur(w_[..., 2], (0, 0), 1.7)
        w_ = cv2.resize(w_, (2688, 384), interpolation=cv2.INTER_AREA)
        w_[..., :2] = np.dstack([cv2.GaussianBlur(cv2.medianBlur(w_[..., k].copy(), 5), (0, 0), 1.6) for k in (0, 1)])
        flat(w_).save(f"{d}/when_{i}.png")
        print(i, "light", float(c.min()), float(c.max()))
    if sys.argv[1] == "look":
        a, b, p = map(float, sys.argv[3:6])
        Image.fromarray(picture(wall().render(a, b, p))).save(sys.argv[2])
