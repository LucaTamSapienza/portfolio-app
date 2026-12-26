"""The open land at the edge of the city: hummocks, a path nobody drew, reeds where the water stands, a vegetable garden on
land that belongs to somebody else, a fence somebody put up and somebody drove into. Behind it, the first blocks."""

import numpy as np
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from shapely import contains_xy, distance, points, prepare
from .mesh import UP, v3, unit
from . import parts as K
from .green import CELL, WHOLE, bush, cards, leaves, tuft, wisp

EARTH, WOOD, RUST = (0.30, 0.235, 0.17), (0.36, 0.30, 0.235), (0.33, 0.20, 0.13)
PATH = (
    (177, -3.6),
    (184, -8),
    (194, -14),
    (206, -17.5),
    (222, -17),
    (238, -17.5),
    (252, -13),
    (268, -8.5),
    (286, -7),
    (306, -9.0),
    (330, -7.6),
)  # along the road, then across it
SIDE = ((200, -16), (206, -22), (209, -27))  # to the gate of the garden
PLOT = (-45.5, 197.0, -27.5, 222.0)
wood = lambda k=1.0: dict(tint=(*(np.array(WOOD) * k), 0.5), own=0, rough=0.95, grime=0.8)


def P_holes(S):
    return S.plan.holes.buffer(0.6)


class Field:
    def __init__(s, S):
        s.S, P = S, S.plan
        s.main = main = P.roads["main"]
        line = lambda q: LineString([main.at(d, o)[0] for d, o in q])
        walk = lambda l, a: LineString(
            [np.array(l.interpolate(d).coords[0]) + (np.sin(d * 0.35) * a, np.cos(d * 0.27) * a) for d in np.arange(0, l.length, 1.0)]
        )
        s.path = unary_union([walk(line(PATH), 0.5), walk(line(SIDE), 0.2)])
        s.plot = sbox(*PLOT)
        prepare(s.path)
        prepare(s.plot)
        s.y = lambda x, z: float(P.y(x, z))
        s.taken = s.house = None
        s.posts = []
        s.main_line = main.ribbon(-main.width / 2, main.width / 2)
        s.roads = unary_union([r.ribbon(-r.width / 2, r.width / 2) for r in P.roads.values()])
        prepare(s.roads)

    def worn(s, q):
        """How a piece of land looks: bald where people walk, dug where they grow things, and never one colour for long."""

        def feet(W):
            X = points(W)
            d = distance(s.path, X)
            return np.clip(1.15 - d / 0.75, 0, 1) + 0.35 * np.clip(1 - d / 2.4, 0, 1), np.clip(1 - distance(s.plot, X) / 1.0, 0, 1)

        def mask(L, W):
            a, b = feet(W)
            o = np.zeros((len(W), 4))
            o[:, 0] = np.clip(a + b + 0.8 * s.bald(W.T), 0, 1)
            return o

        # by the road the earth is grey with dust, and the red of the scan would glow in a warm shade
        def tint(L, W):
            a, b = feet(W)
            X = points(W)
            x, z = W[:, 0], W[:, 1]
            n = np.sin(x * 0.19 + 1.3 * np.sin(z * 0.11)) * np.sin(z * 0.23 + 1.1 * np.sin(x * 0.07))
            c = np.stack([0.965 + 0.035 * n, 0.945 + 0.01 * n, 0.905 - 0.06 * n], 1) * (
                1 - np.clip(1.5 - distance(s.roads, X) / 1.2, 0, 1)[:, None] * np.array([0.02, 0.03, 0.03])
            )
            a, b = a.clip(0, 1)[:, None], b[:, None]
            c = c * (1 - 0.16 * a) * (1 - b) + b * np.array([0.72, 0.64, 0.58])
            return np.concatenate([np.clip(c, 0, 1), np.full((len(W), 1), 0.5)], 1)

        n = distance(q, unary_union([s.path, s.plot]))
        return dict(
            mask=mask,
            tint=tint,
            **(dict(cell=1.0) if n < 0.8 else dict(cell=4.0) if q.bounds[3] < 156 and q.distance(s.main_line) > 4 else {}),
        )

    def bald(s, q):
        """Three tenths of the field have no grass: builders' sand, a fire, the place where vans turn. In patches as wide as a car, with a ragged edge."""
        from .ground import lumps

        x, z = np.asarray(q[0], float), np.asarray(q[1], float)
        return np.clip((lumps(x / 3.7, z / 3.7, 21) + 0.45 * lumps(x / 1.2, z / 1.2, 22) - 0.20) / 0.16, 0, 1)

    def free(s, q, r=0):
        return (
            s.S.near(q)
            and s.S.plan_inside(q)
            and not contains_xy(s.taken, *q)
            and not contains_xy(s.house, *q)
            and s.path.distance(Point(*q)) > 0.55 + r
            and not s.plot.buffer(0.6).contains(Point(*q))
        )

    def at(s, q, dy=0.0):
        return v3(q[0], s.y(*q) + dy, q[1])

    def grow(s):
        S, main = s.S, s.main
        P = S.plan
        rng = np.random.default_rng(123)
        place = S.parts.place
        s.house = unary_union(
            [Polygon(b["poly"]).buffer(9 if b["style"] == "borgata" else 1.5) for b in P.d["buildings"]] + [P.holes.buffer(1)]
        )
        s.taken = S.g.covered.buffer(0.7)
        prepare(s.house)
        prepare(s.taken)
        lump = lambda x, z: np.sin(x * 0.23 + 1.7 * np.sin(z * 0.09)) + np.sin(z * 0.31 + 1.3 * np.sin(x * 0.13))
        for d in np.arange(128, main.length - 14, 0.42):  # what comes up by itself, thick by the road
            for sg in (1, -1):
                for _ in range(rng.poisson(4.4)):
                    off = main.width / 2 + (main.walkL if sg > 0 else main.walkR) + 0.6 + rng.exponential(5.5)
                    q = main.at(d + rng.uniform(-0.3, 0.3), sg * off)[0]
                    if off > 30 or not s.free(q) or lump(*q) < rng.normal(-0.35, 0.5):
                        continue
                    if float(s.bald(q)) > 0.5:
                        if rng.random() < 0.07:
                            S.lay(
                                str(rng.choice(["crumbs", "drift", "robinia", "silt"])),
                                *q,
                                rng.uniform(0, 6),
                                rng.uniform(0.5, 1.1),
                                rng.uniform(0.4, 0.8),
                                lift=0.014,
                            )
                        continue
                    S.G.rough(s.at(q), rng, 1.0 if off < 14 else 1.25)
        # short grass over the bare ground, where the eye passes low
        for _ in range(1500):
            d, sg = rng.uniform(150, main.length - 30), rng.choice([-1, 1], p=[0.72, 0.28])
            q = main.at(d, sg * (main.width / 2 + 1.2 + rng.exponential(9)))[0]
            if s.free(q, 0.2) and float(s.bald(q)) < 0.5 and lump(q[0] + 9, q[1]) > rng.normal(-0.5, 0.4):
                v = int(rng.integers(3))
                place(
                    f"tallow{v}",
                    sward(v),
                    s.at(q),
                    rng.uniform(0, 6),
                    (rng.uniform(0.8, 1.4), rng.uniform(0.6, 1.3), rng.uniform(0.8, 1.4)),
                    "#ffffff",
                    rng.random(),
                )
        for _ in range(420):  # farther, clumps: the field is long and nobody mows it
            q = (
                np.array([rng.uniform(-55, -14), rng.uniform(158, 344)])
                if rng.random() < 0.7
                else np.array([rng.uniform(22, 66), rng.uniform(200, 344)])
            )
            if (
                s.free(q, 0.5)
                and float(s.bald(q)) < 0.5
                and main.project(q[None])[1][0].__abs__() > 11
                and lump(*q) > rng.normal(-0.2, 0.5)
            ):
                S.G.rough(s.at(q), rng, 1.3)
        # the humps that the bulldozers left are the first thing to go to seed, and nobody walks up there: grass all over, one pace from the next, thinner where the earth is bald
        dice, n = np.random.default_rng(1310), 0
        for x in np.arange(-54, 40, 0.92):
            for z in np.arange(150, 262, 0.92):
                q = np.array([x, z]) + dice.uniform(-0.4, 0.4, 2)
                t, off = main.project(q[None])
                off = abs(float(off[0]))
                luck = dice.random(4)
                if not 6 < off < 46:
                    continue
                rise = s.y(*q) - s.y(*main.at(float(t[0]), 0)[0])
                thick = np.clip((rise - 0.12) / 0.3, 0, 1) * (0.86 + 0.22 * np.tanh(2 * lump(q[0] * 1.7 + 4, q[1] * 1.7)))
                if luck[0] > thick or not s.free(q, 0.3) or float(s.bald(q)) > 0.5:
                    continue
                v = int(luck[1] * 3)
                k = 1.05 + 0.55 * luck[2]
                n += 1
                place(f"tallheath{v}", heath(v), s.at(q), luck[3] * 6.28, (k, k * (0.55 + 0.4 * luck[1]), k), "#ffffff", luck[2])
        print(f"   field: {n} paces of grass on the humps")
        s.hem()
        s.reeds(rng)
        s.fence(rng)
        s.garden(rng)
        s.rubbish(rng)
        for lying, path, r in s.posts:  # a post that is down lies on the earth all along: nothing hangs from its own wires
            off = [abs(p[1] - r * 0.8 - s.y(p[0], p[2])) for p in path] if lying else [max(0, path[0][1] - s.y(path[0][0], path[0][2]))]
            if max(off) > 0.02:
                raise SystemExit(f"field: a post floats {max(off):.2f} m over the ground at {path[0].round(1)}")

    def hem(s):
        """Where the asphalt ends nobody drew a line: grit and leaves that the cars throw aside, a few blades that stand it. A band of clean earth between a wall and a road was a strip of cloth."""
        S, main = s.S, s.main
        rng = np.random.default_rng(808)
        n = 0
        for d in np.arange(100, main.length - 12, 0.55):
            for sg, walk in ((1, main.walkL), (-1, main.walkR)):
                if walk > 0.3:
                    continue
                q = main.at(d + rng.uniform(-0.25, 0.25), sg * (main.width / 2 + rng.uniform(-0.06, 0.16)))[0]
                t = main.at(min(main.length, d + 0.5), 0)[0] - main.at(d, 0)[0]
                yaw = float(np.arctan2(*t))
                if not S.near(q) or not S.plan_inside(q) or P_holes(S).contains(Point(*q)):
                    continue
                if rng.random() < 0.34:
                    w = rng.uniform(0.5, 1.0)
                    S.lay(
                        str(rng.choice(["silt", "drift", "crumbs", "pine", "dust"], p=[0.30, 0.22, 0.22, 0.14, 0.12])),
                        *q,
                        yaw + (np.pi if sg > 0 else 0) + np.pi / 2 + rng.normal(0, 0.14),
                        w,
                        w * rng.uniform(0.5, 0.8),
                        lift=0.012 + 0.003 * rng.random(),
                    )
                    n += 1
                if rng.random() < 0.42:
                    q = main.at(d, sg * (main.width / 2 + rng.uniform(0.10, 0.75)))[0]
                    v = int(rng.integers(4))
                    k = rng.uniform(0.14, 0.34)
                    S.parts.place(
                        f"tallwisp{v}", wisp(v), s.at(q), rng.uniform(0, 6), (k, k * rng.uniform(0.7, 1.2), k), "#ffffff", rng.random()
                    )
        print(f"   field: {n} drifts of grit along the road")

    def reeds(s, rng):
        for d0, o0, n, r in (
            (186, -30, 30, 3.0),
            (208, 17, 12, 3.2),
            (229, -31, 34, 4.2),
            (258, -20, 26, 3.6),
            (300, 13, 26, 4.0),
            (342, -15, 18, 3.0),
        ):  # thick in the middle, never a rectangle
            for _ in range(n):
                q = s.main.at(d0 + rng.normal(0, r * 1.25), o0 + rng.normal(0, r * 0.5))[0]
                if s.free(q, 0.5):
                    v = int(rng.integers(3))
                    k = rng.uniform(0.75, 1.2)
                    s.S.parts.place(
                        f"cane{v}", reed(v), s.at(q, -0.06), rng.uniform(0, 6), (k, k * rng.uniform(0.8, 1.15), k), "#ffffff", rng.random()
                    )

    def fence(s, rng):
        """Chestnut posts and two wires. Whoever put them up stopped coming, whoever drives through did not stop."""
        S, bag = s.S, s.S.bag
        for lo, hi, off, down in ((179.5, 226, -6.2, (3, 4, 11, 12, 13)), (286, 330, 9.6, (4, 5, 9))):
            prev = None
            for k, d in enumerate(np.arange(lo, hi, 2.7)):
                q = s.main.at(d, off + np.sin(d * 0.4) * 0.35 - (max(0, d - 196) * 0.16 if off < 0 else 0))[0]
                if not S.near(q) or contains_xy(s.taken, *q) or s.path.distance(Point(*q)) < 0.7:
                    prev = None
                    continue
                a = rng.uniform(0, 6)
                tilt = rng.uniform(0.9, 1.25) if k in down else abs(rng.normal(0, 0.12))
                up = unit(v3(np.sin(a) * tilt, 1 - 0.75 * min(1, tilt), np.cos(a) * tilt))
                g = s.at(q)
                top = g + up * rng.uniform(1.15, 1.5)
                r = rng.uniform(0.035, 0.055)
                c = np.array(WOOD) * rng.uniform(0.75, 1.1)
                if k in down:  # it is down: all of it on the earth, one end still where it stood, and its wires with it
                    L = np.linalg.norm(top - g)
                    d_ = v3(np.sin(a), 0, np.cos(a))
                    lie = lambda t: s.at((g + d_ * L * t)[[0, 2]], r * 0.8)
                    g, top = lie(0), lie(1)
                    path = [lie(0), lie(0.5), lie(1)]
                else:
                    path = [g - UP * 0.15, (g + top) / 2 + v3(rng.normal(0, 0.015), 0, rng.normal(0, 0.015)), top]
                bag.tube("b_fence", "prop", path, r, 5, tint=tuple(c), mask=(0.95, 0, 0, 0.8))
                s.posts.append((k in down, path, r))
                if prev is not None:
                    for h in (0.42, 0.9):
                        u = np.linspace(0, 1, 9 if {k, k - 1} & set(down) else 6)[:, None]
                        w = (prev[0] + prev[1] * h) * (1 - u) + (g + (top - g) * h) * u - UP * rng.uniform(0.03, 0.16) * 4 * u * (1 - u)
                        w[:, 1] = np.maximum(w[:, 1], [s.y(q[0], q[2]) + 0.012 for q in w])
                        bag.tube("b_fence", "prop", w, 0.006, 3, tint=RUST, mask=(0.8, 0, 0, 0.6))
                prev = (g, top - g)

    def garden(s, rng):
        """Rows of beans on crossed reeds, cabbages, tomatoes left to dry, a shed made of doors, a bathtub for the water."""
        S = s.S
        x0, z0, x1, z1 = PLOT
        place = S.parts.place
        put = lambda n, b, x, z, yaw=0.0, k=1.0, col="#ffffff", dy=0.0, probe=None: place(
            n, b, v3(x, s.y(x, z) + dy, z), yaw, k, col, rng.random(), probe
        )
        for i, x in enumerate(np.arange(x0 + 1.6, x1 - 1, 1.75)):
            kind = ("beans", "cabbage", "beans", "bare", "beans", "cabbage", "stakes", "beans", "bare", "cabbage")[i % 10]
            for z in np.arange(z0 + (6.5 if x < x0 + 7 else 1.4), z1 - 3.0, 3.0):
                y = [s.y(x, z), s.y(x, z + 3)]
                t = np.arctan2(y[0] - y[1], 3)
                S.bag.sweep(
                    "b_garden",
                    "dirt",
                    [(x, y[0] - 0.02, z), (x, y[1] - 0.02, z + 3)],
                    [(-0.42, -0.05), (-0.26, 0.13), (-0.05, 0.20), (0.10, 0.19), (0.28, 0.11), (0.42, -0.05)],
                    side=v3(1, 0, 0),
                    smooth=True,
                    tint=(0.62, 0.55, 0.50, 0.5),
                    mask=(1, 0, 0, 0),
                    dens=3,
                )
                if kind == "beans" and rng.random() < 0.93:
                    v = int(rng.integers(3))
                    put(f"trellis{v}", trellis(v), x, z + 1.5, rng.normal(0, 0.02))
                elif kind == "stakes":
                    put("stakes", stakes, x, z + 1.5)
                elif kind == "cabbage":
                    [
                        put(
                            f"potcab{int(q * 7) % 2}",
                            bush("shrub", 140 + int(q * 7) % 2, 9, (0.17, 0.12, 0.17), 0.26),
                            x + rng.normal(0, 0.05),
                            z + q,
                            rng.uniform(0, 6),
                            rng.uniform(0.7, 1.25),
                            dy=0.12,
                        )
                        for q in np.arange(0.3, 3, 0.62)
                        if rng.random() < 0.85
                    ]
        put("shed", shed, x0 + 3.2, z0 + 3.0, 0.12)
        put("tub", tub, x0 + 7.6, z0 + 2.2, 1.45)
        put("drum", drum, x0 + 6.2, z0 + 1.6, 0, 1, "#3d6c93", probe=v3(0, 0.7, 0.6))
        put("drum", drum, x0 + 6.0, z0 + 2.35, 1, 0.96, "#54708a", probe=v3(0, 0.7, 0.6))
        c = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]
        col = (0.34, 0.33, 0.29, 0.5)  # bed frames, net and posts of three different ages
        for (ax, az), (bx, bz) in zip(c, c[1:]):
            l = np.hypot(bx - ax, bz - az)
            n = int(l / 2.3)
            prev = None
            for k in range(n + 1):
                x, z = ax + (bx - ax) * k / n + rng.normal(0, 0.05), az + (bz - az) * k / n + rng.normal(0, 0.05)
                g = s.at((x, z))
                top = g + unit(v3(rng.normal(0, 0.07), 1, rng.normal(0, 0.07))) * rng.uniform(1.15, 1.6)
                S.bag.tube(
                    "b_garden",
                    "prop",
                    [g - UP * 0.1, top],
                    rng.uniform(0.022, 0.045),
                    5,
                    tint=tuple(np.array(WOOD) * rng.uniform(0.7, 1.1)),
                    mask=(0.95, 0, 0, 0.8),
                )
                if prev is not None and not (ax == x1 == bx and k in (5, 6)):
                    S.bag.add(
                        "b_garden",
                        "net",
                        [prev[0], g, g + UP * 1.12, prev[0] + UP * 1.12],
                        unit(np.cross(g - prev[0], UP)),
                        [(0, 1, 2), (0, 2, 3)],
                        [(0, 0), (l / n, 0), (l / n, 1.12), (0, 1.12)],
                        col,
                    )
                prev = (g, top)

    def rubbish(s, rng):
        for _ in range(46):
            d, sg = rng.uniform(130, s.main.length - 20), rng.choice([-1, 1])
            q = s.main.at(d, sg * (s.main.width / 2 + 1.6 + rng.exponential(4)))[0]
            if not s.free(q):
                continue
            k = rng.choice(["bag", "tyre", "crate", "bottle"], p=[0.4, 0.15, 0.15, 0.3])
            s.S.parts.place(
                k,
                getattr(K, k),
                s.at(q),
                rng.uniform(0, 6),
                rng.uniform(0.85, 1.15),
                rng.choice(["#e6e3da", "#7fa3b8", "#c9b45a", "#d9d6cc"]) if k == "bag" else K.spent(q) if k == "bottle" else "#ffffff",
                rng.random(),
            )


def heath(seed):
    """A square pace of dry grass, knee high: stalks from everywhere and not from one root, so that a hundred of these are a slope and not a hundred plants."""

    def b(p):
        rng = np.random.default_rng(260 + seed)
        it = []
        for i in range(6):
            a = i * 0.52 + rng.normal(0, 0.15)
            w = rng.uniform(0.85, 1.25)
            it.append(
                (
                    v3(rng.uniform(-0.42, 0.42), -0.05, rng.uniform(-0.42, 0.42)),
                    v3(np.cos(a), 0, np.sin(a)),
                    unit(v3(rng.normal(0, 0.22), 1, rng.normal(0, 0.22))),
                    w,
                    rng.uniform(0.34, 0.62),
                    CELL["dry" if i % 3 or seed == 1 else "grass"],
                    WHOLE,
                    0.10 * (i % 2),
                    unit(v3(rng.normal(0, 0.3), 1, rng.normal(0, 0.3))),
                )
            )
        leaves(p, it)

    return b


def sward(seed):
    """A hand of short grass seen from the side: low cards leaning on each other."""

    def b(p):
        rng = np.random.default_rng(200 + seed)
        cards(
            p,
            [
                (
                    v3(rng.uniform(-0.55, 0.55), -0.03, rng.uniform(-0.55, 0.55)),
                    v3(np.cos(a), 0, np.sin(a)),
                    unit(v3(rng.normal(0, 0.35), 1, rng.normal(0, 0.35))),
                    rng.uniform(0.5, 0.8),
                    rng.uniform(0.13, 0.28),
                    CELL[("grass", "dry", "grass")[seed]],
                )
                for a in rng.uniform(0, 3.14, 6)
            ],
        )

    return b


def reed(seed):
    def b(p):
        rng = np.random.default_rng(300 + seed)
        a0 = rng.uniform(0, 3)
        cards(
            p,
            [
                (
                    v3(rng.normal(0, 0.3), 0, rng.normal(0, 0.3)),
                    v3(np.cos(a0 + k * 1.05), 0, np.sin(a0 + k * 1.05)),
                    unit(v3(rng.normal(0, 0.10), 1, rng.normal(0, 0.10))),
                    rng.uniform(2.3, 3.0),
                    rng.uniform(3.0, 4.4),
                    CELL["cane"],
                )
                for k in range(3)
            ],
        )

    return b


def trellis(seed):
    """Reeds crossed two by two under a pole, and what climbs them."""

    def b(p):
        rng = np.random.default_rng(400 + seed)
        p.tube([(rng.normal(0, 0.02), 1.62, -1.6), (0, 1.58, 0), (rng.normal(0, 0.02), 1.63, 1.6)], 0.013, 4, **wood(1.15))
        leaf = []
        for z in np.arange(-1.35, 1.5, 0.54):
            for sg in (-1, 1):
                z_ = z + rng.normal(0, 0.04)
                a, e = (
                    v3(sg * rng.uniform(0.34, 0.44), 0, z_),
                    v3(-sg * rng.uniform(0.06, 0.16), rng.uniform(1.8, 2.15), z_ + rng.normal(0, 0.06)),
                )
                p.tube([a, e], 0.010, 3, **wood(rng.uniform(0.9, 1.4)))
            for _ in range(int(rng.integers(1, 5))):
                t = rng.uniform(0.05, 0.8)
                r = unit(v3(rng.normal(0, 0.4), 0, 1))
                q = rng.uniform(0.22, 0.38)
                leaf.append(
                    (
                        v3(rng.choice([-1, 1]) * 0.38 * (1 - t * 1.1), 1.7 * t, z + rng.normal(0, 0.12)),
                        r,
                        unit(v3(rng.normal(0, 0.3), 1, 0.1)),
                        q,
                        q,
                        CELL["ivy" if seed % 2 else "shrub"],
                    )
                )
        cards(p, leaf, v3(0, 0.6, 0))

    return b


def stakes(p):
    rng = np.random.default_rng(9)
    leaf = []
    for z in np.arange(-1.2, 1.4, 0.6):
        p.tube([(0, 0, z), (rng.normal(0, 0.08), rng.uniform(1.1, 1.5), z + rng.normal(0, 0.08))], 0.011, 3, **wood(1.2))
        leaf += [
            (
                v3(rng.normal(0, 0.1), rng.uniform(0.05, 0.6), z),
                unit(v3(np.cos(a), 0, np.sin(a))),
                UP,
                0.42,
                0.42,
                CELL["dry" if a < 1 else "shrub"],
            )
            for a in rng.uniform(0, 3, 2)
        ]
    cards(p, leaf)


def shed(p):
    """Two doors, a sheet of iron, a roof held down by stones."""
    rng = np.random.default_rng(12)
    X = np.linspace(-1.25, 1.25, 11)
    for i, (a, b) in enumerate(zip(X, X[1:])):
        for z in (-0.95, 0.95):
            p.box(
                ((a + b) / 2, 0.98, z),
                (b - a - 0.008, 1.96 - 0.02 * rng.random(), 0.025),
                **{**wood(rng.uniform(0.55, 1.2)), "faces": "fblru"},
            )
    for x in (-1.25, 1.25):
        for z in np.linspace(-0.85, 0.85, 8):
            p.box((x, 1.0, z), (0.025, 2.0, 0.235), **{**wood(rng.uniform(0.5, 1.1)), "faces": "fblru"})
    p.box((0.35, 0.93, 0.985), (0.78, 1.86, 0.035), tint=K.col("#6d8a86"), own=0, rough=0.8, grime=0.9, faces="fblru")
    p.box((0.64, 0.95, 1.01), (0.03, 0.12, 0.03), tint=K.col("#3a332c"), own=0)
    for k in range(17):
        x = -1.6 + k * 0.2
        p.quad(
            (x, 2.02 + 0.02 * (k % 2), 1.25),
            (1, 0.2 if k % 2 else -0.2, 0),
            (0, 0.10, -1),
            0.205,
            2.55,
            tint=(*(np.array([0.42, 0.33, 0.27]) * (1.12 if k % 2 else 0.8)), 0.5),
            own=0,
            rough=0.75,
            metal=0.15,
            grime=0.9,
            N=unit(v3(-0.4 if k % 2 else 0.4, 1, 0.1)),
        )
    for x, z in ((-1.0, 0.6), (0.2, 0.9), (0.9, -0.5), (-0.3, -0.7)):
        p.lathe(
            [(0.02, -0.06), (0.13, -0.04), (0.15, 0.03), (0.08, 0.10), (0.01, 0.12)],
            6,
            c=(x, 2.10 - z * 0.10, z),
            tint=(0.45, 0.42, 0.38),
            own=0,
            rough=0.95,
            grime=0.6,
        )


def tub(p):
    E = dict(tint=K.col("#d9d6cc"), own=0, rough=0.35, grime=0.9)
    a = np.linspace(0, 2 * np.pi, 17)
    ring = lambda r, y: [(np.cos(t) * 0.34 * r, y, np.sin(t) * 0.80 * r) for t in a]
    p.tube(ring(1.02, 0.58), 0.025, 5, **E)
    # one skin from the plug to the rim: made of flat strips, all as wide at the foot as at the top, it had teeth
    L = [(0.02, 0.10), (0.55, 0.10), (0.72, 0.125), (0.84, 0.20), (0.92, 0.32), (1.0, 0.58)]
    G = np.array([ring(r, y) for r, y in L])
    du, dv = np.gradient(G, axis=1), np.gradient(G, axis=0)
    N = np.cross(dv, du)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    m = 17
    p.b.add(
        p.n,
        "prop",
        list(G.reshape(-1, 3)),
        list(N.reshape(-1, 3)),
        [
            t
            for j in range(1, len(L))
            for i in range(16)
            for t in (((j - 1) * m + i, j * m + i, j * m + i + 1), ((j - 1) * m + i, j * m + i + 1, (j - 1) * m + i + 1))
        ],
        (0, 0),
        (*E["tint"][:3], 0.5),
        (E["rough"], 0, 0, E["grime"]),
    )
    W = [v3(*q) for q in ring(0.955, 0.50)]
    p.b.add(
        p.n,
        "prop",
        [v3(0, 0.50, 0)] + W,
        [UP] * 18,
        [(0, i + 2, i + 1) for i in range(16)],
        (0, 0),
        (0.05, 0.06, 0.055, 0.5),
        (0.08, 0, 0, 0.1),
    )  # rain water, as far as the enamel and not beyond
    for x, z in ((-0.2, 0.5), (0.2, 0.5), (-0.2, -0.5), (0.2, -0.5)):
        p.box((x, 0.06, z), (0.16, 0.12, 0.16), tint=(0.40, 0.38, 0.35, 0.5), own=0, rough=0.95, faces="fblr")


def drum(p):
    p.lathe(
        [
            (0.27, 0),
            (0.29, 0.02),
            (0.29, 0.28),
            (0.302, 0.30),
            (0.29, 0.32),
            (0.29, 0.58),
            (0.302, 0.60),
            (0.29, 0.62),
            (0.29, 0.86),
            (0.275, 0.88),
            (0.25, 0.86),
            (0.01, 0.85),
        ],
        14,
        rough=0.6,
        grime=0.9,
    )


def planter(seed):
    """What somebody keeps on a terrace: an oleander, a lemon, a jasmine gone wild. A metre wide and as tall, seen from the avenue: as a lump of flat faces it was a black gem on a white roof."""

    def b(p):
        rng = np.random.default_rng(1560 + seed)
        it = []
        for h, (x, y, z, k) in enumerate(
            (
                (0, 0.52, 0, 0.50),
                (0.24, 0.30, 0.16, 0.36),
                (-0.20, 0.34, -0.22, 0.40),
                (rng.uniform(-0.1, 0.1), 0.86, rng.uniform(-0.1, 0.1), 0.30),
            )[: 4 - seed % 2]
        ):
            for i in range(5):
                t = 1 - (i + 0.5) / 5 * 1.4
                a = i * 2.4 + h + seed
                q = np.sqrt(max(0, 1 - t * t))
                d = unit(v3(np.cos(a) * q, t, np.sin(a) * q) + rng.normal(0, 0.16, 3))
                n = unit(d + rng.normal(0, 0.4, 3))
                r = unit(np.cross(UP, n) + 1e-6)
                u = np.cross(n, r)
                w = k * rng.uniform(1.0, 1.55)
                o = v3(x, y, z) + d * k * 0.5
                it.append(
                    (
                        o - u * w / 2,
                        r,
                        u,
                        w,
                        w,
                        CELL[("shrub", "hedge")[(seed + i) % 2]],
                        WHOLE,
                        float(np.clip(0.22 - 0.3 * t, 0, 0.4)),
                        (lambda p_, c=v3(x, y, z): unit(p_ - c) + UP * 0.45),
                    )
                )
        leaves(p, it)

    return b


def tree(seed):
    """A broad crown in the haze, down to the ground: what hides the feet of a block. Five or six heads of leaves, each round by itself, pale on top and dark where it goes under the next one:
    with one round normal for all of it a tree in the shade was a flat blue shape cut in a wall."""

    def b(p):
        rng = np.random.default_rng(1500 + seed)
        heads = [(v3(0, 1.75, 0), 1.15)] + [
            (v3(np.cos(a) * r, y, np.sin(a) * r), k)
            for a, r, y, k in (
                (0.3, 0.95, 1.15, 0.95),
                (1.7, 1.05, 0.95, 0.9),
                (2.9, 0.9, 1.35, 0.85),
                (4.1, 1.05, 0.85, 1.0),
                (5.3, 0.95, 1.2, 0.9),
            )
        ]
        it = []
        for h, (c, k) in enumerate(heads):
            for i in range(7):
                z = 1 - (i + 0.5) / 7 * 1.45
                a = i * 2.4 + h
                q = np.sqrt(max(0, 1 - z * z))
                d = unit(v3(np.cos(a) * q, z, np.sin(a) * q) + rng.normal(0, 0.12, 3))
                n = unit(d + rng.normal(0, 0.35, 3))
                r = unit(np.cross(UP, n) + 1e-6)
                u = np.cross(n, r)
                w = k * rng.uniform(1.0, 1.5)
                o = c + d * k * 0.62
                it.append(
                    (
                        o - u * w / 2,
                        r,
                        u,
                        w,
                        w,
                        CELL[("hedge", "shrub")[(seed + i) % 2]],
                        WHOLE,
                        float(np.clip(0.34 - 0.42 * z - 0.10 * (o[1] - 1.1), 0, 0.55)),
                        (lambda p_, c=c: unit(p_ - c) * 1.2 + UP * 0.25),
                    )
                )
        leaves(p, it)

    return b
