"""What makes the university square a place where people are: bicycles at a rack, bays for three cars."""

import numpy as np
from .mesh import UP, v3, unit
from .parts import col


def bike(kind):
    """A city bicycle that has slept outside for three winters. Its front looks at +z, its wheels touch the ground."""

    def b(p):
        R, zf, zr, y = 0.335, 0.53, -0.53, 0.345
        iron = dict(rough=0.35, metal=0.9, own=0)
        rub = dict(tint=col("#17171a"), rough=0.85, own=0)
        ring = lambda z, r, n=20: [v3(0, y + r * np.sin(a), z + r * np.cos(a)) for a in np.linspace(0, 2 * np.pi, n + 1)]
        for z in (zf, zr):
            p.tube(ring(z, R - 0.012), 0.019, 6, **rub)
            p.tube(ring(z, R - 0.036), 0.010, 4, tint=col("#a8a8a4"), **iron)
            p.tube([v3(-0.045, y, z), v3(0.045, y, z)], 0.02, 6, tint=col("#77777a"), **iron)
            for k in range(14):
                a = 2 * np.pi * k / 14
                p.tube(
                    [v3(0.02 * (-1) ** k, y, z), v3(0, y + (R - 0.04) * np.sin(a), z + (R - 0.04) * np.cos(a))],
                    0.0022,
                    3,
                    tint=col("#9a9a98"),
                    **iron,
                )
        bb, seat, head, low = v3(0, 0.29, -0.10), v3(0, 0.80, -0.24), v3(0, 0.86, 0.36), v3(0, 0.70, 0.40)
        T = dict(rough=0.4, own=1, grime=0.5)
        for a, c, r in ((bb, seat, 0.016), (bb, low, 0.019), (head, low, 0.02)):
            p.tube([a, c], r, 8, **T)
        p.tube([seat - UP * 0.06, head - UP * 0.03] if kind == 0 else [bb + v3(0, 0.22, -0.04), low + UP * 0.04], 0.016, 8, **T)
        for sx in (-1, 1):
            p.tube([seat - UP * 0.05, v3(sx * 0.055, y, zr)], 0.009, 6, **T)
            p.tube([bb, v3(sx * 0.055, y, zr)], 0.010, 6, **T)
            p.tube([low, low + v3(sx * 0.05, -0.05, 0.02), v3(sx * 0.05, y, zf)], 0.011, 6, **T)
        p.tube([seat, seat + v3(0, 0.12, -0.03)], 0.012, 6, tint=col("#b9b9b6"), **iron)
        p.box(seat + v3(0, 0.15, -0.05), (0.15, 0.05, 0.27), tint=col("#1c1a19"), rough=0.55, own=0, bevel=0.02)
        p.tube([head, head + v3(0, 0.13, -0.02)], 0.012, 6, tint=col("#b9b9b6"), **iron)
        g = head + v3(0, 0.14, -0.02)
        p.tube(
            [g + v3(-0.27, 0.03, -0.16), g + v3(-0.2, 0.04, -0.03), g, g + v3(0.2, 0.04, -0.03), g + v3(0.27, 0.03, -0.16)],
            0.011,
            6,
            tint=col("#b9b9b6"),
            **iron,
        )
        for sx in (-1, 1):
            p.tube([g + v3(sx * 0.27, 0.03, -0.16), g + v3(sx * 0.285, 0.025, -0.27)], 0.017, 6, **rub)
            p.tube([bb + v3(sx * 0.05, 0, 0), bb + v3(sx * 0.07, -0.12 * sx, 0.12 * sx)], 0.009, 5, tint=col("#8d8d8a"), **iron)
            p.box(bb + v3(sx * 0.12, -0.12 * sx, 0.12 * sx), (0.09, 0.02, 0.07), tint=col("#1c1a19"), rough=0.8, own=0)
        p.tube(
            [bb + v3(0.035, 0.09 * np.sin(a), 0.09 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 13)],
            0.006,
            4,
            tint=col("#6d6a66"),
            **iron,
        )
        for z, a0, a1 in ((zf, 0.5, 2.7), (zr, 0.3, 3.3)):
            p.tube([v3(0, y + (R + 0.025) * np.sin(a), z + (R + 0.025) * np.cos(a)) for a in np.linspace(a0, a1, 9)], 0.014, 5, **T)
        if kind == 1:  # a basket, with somebody's flyer still in it
            c = g + v3(0, -0.10, 0.20)
            for q in range(4):
                h = -0.11 + q * 0.075
                k = 0.9 + 0.06 * q
                p.tube(
                    [c + v3(x * 0.17 * k, h, z * 0.12 * k) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))],
                    0.005,
                    4,
                    tint=col("#8b7350"),
                    rough=0.8,
                    own=0,
                )
            for x, z in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)):
                p.tube(
                    [c + v3(x * 0.153, -0.11, z * 0.108), c + v3(x * 0.184, 0.115, z * 0.13)],
                    0.005,
                    4,
                    tint=col("#8b7350"),
                    rough=0.8,
                    own=0,
                )
            p.box(c - UP * 0.06, (0.2, 0.005, 0.15), tint=col("#d9d2bd"), rough=0.9, own=0)
        # the chain that holds it there
        p.tube(
            [
                v3(0, 0.62, zf - 0.10) + v3(0.09 * np.cos(a), 0.14 * np.sin(a) - 0.05, 0.05 * np.sin(2 * a))
                for a in np.linspace(0, 2 * np.pi, 11)
            ],
            0.011,
            5,
            tint=col(("#2c3f6b", "#6b2c2c", "#23231f")[kind]),
            rough=0.5,
            own=0,
        )

    return b


def rack(p):
    for x in (-1.05, -0.35, 0.35, 1.05):
        p.tube(
            [v3(x, 0, -0.22), v3(x, 0.66, -0.22), v3(x, 0.74, -0.14), v3(x, 0.74, 0.14), v3(x, 0.66, 0.22), v3(x, 0, 0.22)],
            0.022,
            7,
            tint=col("#8f938f"),
            rough=0.45,
            metal=0.7,
            own=0,
            grime=0.8,
        )
    for z in (-0.22, 0.22):
        p.box((0, 0.012, z), (2.4, 0.024, 0.06), tint=col("#7c7f7b"), rough=0.5, metal=0.6, own=0, grime=0.9)


def bench(p):
    """Two blocks and a slab of travertine, the edge rounded by ninety years of trousers. Its front looks at +z."""
    for x in (-0.72, 0.72):
        p.box((x, 0.165, 0), (0.30, 0.33, 0.38), tint=(0.50, 0.47, 0.40), own=0, rough=0.85, grime=0.9, faces="lrfb")
    p.box((0, 0.395, 0), (2.1, 0.13, 0.50), bevel=0.024, tint=(0.60, 0.57, 0.49), own=0, rough=0.62, grime=0.55, faces="udlrfb")


def transenna(p):
    """The barrier with the closed top, the one that carries notices."""
    from .arena import barrier

    barrier(p)
    p.box((0, 0.74, 0.024), (1.36, 0.50, 0.006), tint=(0.70, 0.68, 0.62), own=0, rough=0.7, grime=0.35, faces="fblrud")
    for x in (-0.60, 0.60):
        for y in (0.95, 0.53):
            p.box((x, y, 0.012), (0.022, 0.012, 0.05), tint=(0.03, 0.03, 0.03), own=0, rough=0.6, faces="lrudf")


def sheet(seed):
    """A page of notes that has been rained on: it holds the ground with its middle, and one corner has not given up."""

    def b(p):
        rng = np.random.default_rng(seed)
        n = 5
        w, h = 0.21, 0.297
        us = np.linspace(-0.5, 0.5, n)
        c, e = rng.uniform(0.4, 0.8), rng.integers(2) * 2 - 1
        lift = lambda u, v: (
            0.004 + 0.035 * max(0, u * e + v - 0.45) ** 1.3 * 2 + 0.0035 * np.sin(u * 9 + seed) * np.sin(v * 7 + seed * 2) + 0.0035
        )
        P = [v3(u * w, lift(u, v), v * h) for v in us for u in us]
        F = [t for j in range(n - 1) for i in range(n - 1) for a in [j * n + i] for t in ((a, a + n, a + 1), (a + 1, a + n, a + n + 1))]
        p.b.add(p.n, "prop", P, UP, F, (0.3, 0.3), (0.56, 0.54, 0.48, 0.5), (0.7, 0, 0, 0.25))
        for k in range(8):  # lines of writing: what makes it a page and not a tile
            z = -h / 2 + 0.035 + k * 0.029
            l = w * rng.uniform(0.45, 0.76)
            p.b.add(
                p.n,
                "prop",
                [v3(-w * 0.38 + a, lift((-w * 0.38 + a) / w, (z + d) / h) + 0.0012, z + d) for a in (0, l / 2, l) for d in (0, 0.007)],
                UP,
                [(0, 1, 2), (2, 1, 3), (2, 3, 4), (4, 3, 5)],
                (0.3, 0.3),
                (0.20, 0.20, 0.24, 0.5),
                (0.9, 0, 0, 0),
            )

    return b


def spill(p):
    """What did not fit in the bin: cups, a crushed page, the box of a pizza folded in two."""
    rng = np.random.default_rng(12)
    paper = dict(tint=(0.58, 0.56, 0.50), own=0, rough=0.85, grime=0.5)
    p.box(
        (0.02, 0.93, 0.0),
        (0.30, 0.035, 0.29),
        rot=(unit(v3(1, 0.5, 0.1)), unit(v3(-0.5, 1, 0.12)), unit(v3(-0.04, -0.17, 1))),
        tint=(0.40, 0.30, 0.19),
        own=0,
        rough=0.9,
        grime=0.6,
        faces="udlrfb",
    )
    for x, y, z, r in (
        (-0.09, 0.92, 0.08, 0.045),
        (0.10, 0.91, 0.11, 0.04),
        (-0.05, 0.94, -0.09, 0.05),
        (0.33, 0.035, 0.16, 0.04),
        (-0.30, 0.03, 0.24, 0.036),
    ):
        p.lathe([(0.002, -r), (r * 0.8, -r * 0.55), (r, 0.1 * r), (r * 0.62, r * 0.7), (0.002, r * 0.9)], 6, c=(x, y, z), **paper)
    for x, y, z, a in ((0.0, 0.96, 0.1, 0.7), (0.29, 0.036, -0.08, 1.57), (-0.36, 0.036, 0.02, 1.5)):
        d = v3(np.sin(a), np.cos(a), 0.2 * np.sin(a))
        p.tube([v3(x, y, z), v3(x, y, z) + unit(d) * 0.095], 0.034, 8, tint=(0.52, 0.50, 0.46), own=0, rough=0.6)
        p.tube([v3(x, y, z) + unit(d) * 0.088, v3(x, y, z) + unit(d) * 0.1], 0.037, 8, tint=(0.06, 0.05, 0.05), own=0, rough=0.5)


#: Where the pages of whoever studied outside ended up: against whatever stopped them.
PAGES = (
    (-21.7, 84.6, 0.4),
    (-21.2, 85.3, 1.9),
    (-21.9, 87.4, 2.6),
    (-14.6, 83.7, 0.2),
    (-13.2, 85.3, 1.1),
    (-6.9, 90.6, 0.8),
    (-3.4, 90.9, 2.1),
    (-21.6, 101.6, 2.9),
    (21.6, 83.4, 0.5),
    (21.1, 85.9, 1.7),
    (-16.4, 80.2, 1.3),
    (-9.6, 86.9, 2.2),
)


def square(S):
    """Benches, barriers, pages. Each one stands clear of the way through, or nothing is built. `yard_`: a phone does without."""
    way = np.array(S.plan.d["route"])
    rng = np.random.default_rng(9)
    at = lambda x, z: v3(x, float(S.plan.y(x, z)), z)
    for q in S.plan.d["props"]:
        if q["type"] not in ("bench_stone", "transenna") and not q.get("full"):
            continue
        near = np.hypot(way[:, 0] - q["x"], way[:, 1] - q["z"]).min()
        assert near > 3, f"{q['type']} at {q['x']}, {q['z']} is {near:.1f} m from the way through"
        name, build = dict(bench_stone=("bench_stone", bench), transenna=("transenna", transenna)).get(q["type"], ("yard_spill", spill))
        S.parts.place(name, build, at(q["x"], q["z"]), q["yaw"], 1.0, "#ffffff", rng.random())
    for k, (x, z, a) in enumerate(PAGES):
        S.parts.place(f"yard_page{k % 3}", sheet(k % 3 + 1), at(x, z), a, rng.uniform(0.96, 1.04), "#ffffff", rng.random())


def furnish(S):
    square(S)
    rng = np.random.default_rng(4)
    for q in S.plan.d["props"]:
        if q["type"] != "bikes":
            continue
        yaw, c = q["yaw"], v3(q["x"], float(S.plan.y(q["x"], q["z"])), q["z"])
        U = v3(np.cos(yaw), 0, -np.sin(yaw))
        W = v3(np.sin(yaw), 0, np.cos(yaw))
        S.parts.place("bike_rack", rack, c, yaw)
        for k, (x, color, turn) in enumerate(((-0.44, "#7f2a24", 0.05), (0.28, "#2f5a50", -0.07), (0.96, "#c9c4b6", 0.12))):
            S.parts.place(f"bike{k}", bike(k), c + U * x - W * (0.48 + 0.05 * k), yaw + turn, rng.uniform(0.98, 1.03), color, rng.random())


def bays(plan, road):
    """Three bays along the left kerb, painted once, a long time ago: (kind, from, to, right edge, left edge)."""
    if plan.name != "minerva" or road != "viale":
        return []
    return [("bar", 60, 75.7, 2.32, 2.43)] + [("bar", d, d + 0.11, 2.32, 4.36) for d in (60, 65.2, 70.4, 75.6)]
