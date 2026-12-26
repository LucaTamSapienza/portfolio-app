"""What lies beyond the plan: the ground that carries on, the city in the haze, a line of pines. Few triangles, no lightmap."""

import numpy as np
from shapely.geometry import box as sbox, LineString, Polygon, Point
from shapely.ops import unary_union
from .mesh import Bag, UP, v3, unit, hexrgb
from . import block, corso, parts as K, landmarks

# how the city around looks: distance where it starts, spacing, storeys, how many plots are built, trees per hundred metres
AROUND = {
    "borgata": dict(
        open=True,
        near=34,
        step=30,
        floors=(4, 9),
        built=0.42,
        pines=0.5,
        colors=["#d3ab8a", "#cc9a74", "#c9b0a0", "#d9c5b2", "#bd8263", "#bba79a"],
    ),
    "sanlorenzo": dict(
        near=9,
        step=19,
        floors=(4, 7),
        built=0.96,
        pines=0.05,
        balconies=1,
        colors=["#a8713f", "#b08a4a", "#8c4c38", "#8f8a7c", "#a5663f", "#b39c70", "#7c5a48"],
    ),
    "martes": dict(
        near=20, step=27, floors=(4, 7), built=0.62, pines=0.9, colors=["#b08a6e", "#8a5340", "#b89a72", "#7a4a3a", "#b7a68c", "#94604a"]
    ),  # against the light walls go to rose and warm grey
    "minerva": dict(near=18, step=30, floors=(4, 7), built=0.66, pines=0.5, colors=["#cdbcae", "#b98a72", "#cbb4a2", "#a5735c"]),
    "colosseo": dict(
        near=30, step=26, floors=(2, 4), built=0.5, pines=1.0, colors=["#bf9f86", "#cdb498", "#b18f79", "#c9bbab"]
    ),  # the lamps are orange already: a house as red as by day comes out like a brick
}


def swell(S, x, z, out):
    """Open land beyond the plan is not a table either."""
    if not AROUND[S.plan.name].get("open"):
        return 0 * out
    k = np.clip(out / 16, 0, 1) * np.clip(2 - out / 260, 0, 1)
    return k * (
        0.75 * np.sin(x * 0.083 + 1.7 * np.sin(z * 0.041)) * np.sin(z * 0.071 + 1.3 * np.sin(x * 0.037))
        + 0.38 * np.sin(x * 0.27 + z * 0.11) * np.sin(z * 0.23 - x * 0.07)
        + 0.25
    )


CROPS = np.array([(1, 0.97, 0.86), (0.80, 0.92, 0.70), (0.70, 0.60, 0.53), (0.94, 0.95, 0.84), (0.88, 0.86, 0.72), (0.64, 0.54, 0.47)])


def parcel(x, z):
    """Which strip of field a point is in: long and narrow, as inheritance leaves them."""
    a = x * 0.92 + z * 0.39 + 4 * np.sin(z * 0.03)
    b = -x * 0.39 + z * 0.92
    i = np.floor(a / 34).astype(int)
    j = np.floor(b / 78 + 0.37 * (i % 3)).astype(int)
    return (i * 7 + j * 13) % 6, i * 1000 + j


def ground(S, A):
    x0, z0, x1, z1 = S.plan.d["bounds"]
    st = 6 if A.get("open") else 12
    per = (
        [(x, z0) for x in np.arange(x0, x1, st)]
        + [(x1, z) for z in np.arange(z0, z1, st)]
        + [(x, z1) for x in np.arange(x1, x0, -st)]
        + [(x0, z) for z in np.arange(z1, z0, -st)]
    )
    per = np.array(per, float)
    c = np.array([(x0 + x1) / 2, (z0 + z1) / 2])
    y = S.plan.y(per[:, 0], per[:, 1]) + S.plan.down(per[:, 0], per[:, 1])
    base = float(np.median(y))
    d = per - c
    d /= np.linalg.norm(d, axis=1)[:, None]
    k = len(per)
    P = []
    far_ = (
        ((0, 0), (25, 0.35), (90, 0.8), (260, 1), (700, 1))
        if not S.plan.d.get("landmarks")
        else ((0, 0), (12, 0.1), (25, 0.35), (50, 0.6), (90, 0.8), (260, 1), (700, 1), (1600, 1))
    )
    if A.get("open"):
        far_ = tuple((r, min(1, r / 100)) for r in (0, 5, 11, 18, 26, 35, 46, 60, 78, 100, 128, 165, 215, 280, 380, 520, 1600))
    down = S.plan.down
    for off, f in far_:
        q = per + d * off
        P += [v3(a, h * (1 - f) + base * f - z - (0.03 if off == 0 else 0.15), b) for (a, b), h, z in zip(q, y, down(q[:, 0], q[:, 1]))]
    from .ground import earclip, polys, up_facing

    V, F, n = [], [], 0
    for r in range(len(far_) - 1):
        for i in range(k):
            q = [P[r * k + i], P[r * k + (i + 1) % k], P[(r + 1) * k + (i + 1) % k], P[(r + 1) * k + i]]
            cell = Polygon([(a[0], a[2]) for a in q]).buffer(0)
            if not cell.intersects(S.plan.holes):
                V += q
                F += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
                n += 4
                continue
            for g in polys(cell.difference(S.plan.holes)):
                v, t = earclip(g)
                V += [v3(a, ground_y(S, a, b, base) - 0.06, b) for a, b in v]
                F += [tuple(x + n) for x in t]
                n += len(v)
    V = np.array(V)
    tint, up = (1, 1, 1, 0.5), UP
    if A.get("open"):
        out = np.maximum.reduce([x0 - V[:, 0], V[:, 0] - x1, z0 - V[:, 2], V[:, 2] - z1, 0 * V[:, 0]])
        V[:, 1] += swell(S, V[:, 0], V[:, 2], out)
        k = np.clip(out / 10, 0, 1)[:, None]
        tint = np.concatenate([1 - k + k * CROPS[parcel(V[:, 0], V[:, 2])[0]], np.full((len(V), 1), 0.5)], 1)
        h = lambda a, b: swell(S, V[:, 0] + a, V[:, 2] + b, out)
        up = unit(np.stack([-(h(1, 0) - h(-1, 0)) / 2, 1 + 0 * out, -(h(0, 1) - h(0, -1)) / 2], 1))
    S.bag.add("far", "land", V, up, up_facing(V[:, [0, 2]], np.array(F)), V[:, [0, 2]], tint)
    return base


SEEN = {"borgata": 78.0, "martes": 71.0}  # metres from the road the ride follows within which a block is built and not painted


def open_(plan, eyes, q):
    """From how many of these places on the road (one every three metres) a block stands in the open. Behind a row of low houses only its top shows, and a painted one will do."""
    H = unary_union([Polygon(b["poly"]) for b in plan.d["buildings"]])
    return sum(not LineString([e, q]).intersects(H) for e in eyes)


def garden(S, cx, cz, U, W, w, d, base, rng):
    """At its feet: a few trees nobody planted, never against a door."""
    for _ in range(6):
        sg = rng.choice([-1, 1])
        q = v3(cx, 0, cz) + (
            U * rng.uniform(-0.7, 0.7) * w + W * sg * (d / 2 + rng.uniform(5, 10))
            if rng.random() < 0.6
            else W * rng.uniform(-0.7, 0.7) * d + U * sg * (w / 2 + rng.uniform(5, 10))
        )
        tree(S, q[[0, 2]], base, rng.uniform(0.9, 1.7), rng)


# where somebody stands still long enough to count the balconies of what is behind him: the yard of the house, the camera at its door
YARD = {"borgata": ((5.0, 92.0), 27, 58, 270)}


def posed(S, x, z):
    if S.plan.name not in YARD:
        return False
    (a, b), lo, hi, far = YARD[S.plan.name]
    return np.hypot(x - a, z - b) < far and lo < np.degrees(np.arctan2(b - z, x - a)) < hi


def city(S, A, base):
    odd = np.random.default_rng(1961)
    green = np.random.default_rng(1962)
    rng = np.random.default_rng(sum(map(ord, S.plan.name)))
    x0, z0, x1, z1 = S.plan.d["bounds"]
    near = A["near"]
    st = A["step"]
    keep = unary_union(
        [r.ribbon(-r.width / 2 - near, r.width / 2 + near) for r in S.plan.roads.values()]
        + [Polygon(b["poly"]).buffer(6) for b in S.plan.d["buildings"]]
        + [S.plan.banks.buffer(5)]
        + ([sbox(-125, -85, 125, 85)] if S.plan.name == "colosseo" else [])
        + corso.room(S.plan)
        + [landmarks.room(S.plan, 13)]
    )
    meadow = landmarks.room(S.plan, 95)
    mouth = [(p["x"], p["z"], p["yaw"]) for p in S.plan.d["portals"].values()]
    turn = rng.uniform(-0.2, 0.2)
    cs, sn = np.cos(turn), np.sin(turn)
    reach = 230
    n = 0
    for gx in np.arange(x0 - reach, x1 + reach, st):
        for gz in np.arange(z0 - reach, z1 + reach, st):
            cx, cz = gx + rng.uniform(-0.18, 0.18) * st, gz + rng.uniform(-0.18, 0.18) * st
            out = max(x0 - cx, cx - x1, z0 - cz, cz - z1, 0)
            if S.plan.down(np.array([cx]), np.array([cz]))[0] > 0.5:
                continue  # there the hill falls away, and what is below is drawn apart
            wild = meadow.contains(Point(cx, cz))
            if wild or rng.random() > A["built"] * (1 if out < 120 else 0.8):
                if rng.random() < (0.42 if wild else A["pines"]) and not keep.contains(Point(cx, cz)):
                    S.parts.place(
                        f"farpine{rng.integers(2)}",
                        pine(int(rng.integers(2))),
                        (cx, ground_y(S, cx, cz, base), cz),
                        rng.uniform(0, 6),
                        (rng.uniform(0.8, 1.25), rng.uniform(0.75, 1.3), rng.uniform(0.8, 1.25)),
                        "#ffffff",
                        rng.random(),
                    )
                continue
            w, d = (max(6, round(v * st / 3) * 3) for v in (rng.uniform(0.55, 0.86), rng.uniform(0.42, 0.72)))  # whole windows only
            a = turn + rng.choice([0, np.pi / 2])
            U, W = v3(np.cos(a), 0, np.sin(a)), v3(-np.sin(a), 0, np.cos(a))
            c = v3(cx, 0, cz)
            foot = Polygon([(c + U * i * w / 2 + W * j * d / 2)[[0, 2]] for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if keep.intersects(foot) or (S.only is not None and S.only.distance(foot) > 200):
                continue
            fl_ = int(rng.integers(A["floors"][0], A["floors"][1] + 1))
            h = fl_ * 3.15 + 1
            y = ground_y(S, cx, cz, base) - 0.5
            col = np.array(hexrgb(rng.choice(A["colors"]))) * rng.uniform(0.85, 1.08)
            uv = rng.integers(0, 40, 2) * np.array([3.0, 3.15])
            if (
                S.plan.name == "colosseo"
            ):  # half a stop below the monument, or they ask to be looked at as much as it does. And on this hill there is hardly a house without a pine in front of it
                col = col * 0.72
                to = unit(v3(-cx, 0, 40 - cz))
                q = c + to * (max(w, d) / 2 + green.uniform(4, 8)) + np.cross(to, UP) * green.uniform(-0.55, 0.55) * w
                if green.random() < 0.62 and not keep.contains(Point(q[0], q[2])):
                    k_ = green.uniform(0.72, 1.25)
                    S.parts.place(
                        f"farpine{green.integers(2)}",
                        pine(int(green.integers(2))),
                        (q[0], ground_y(S, q[0], q[2], base), q[2]),
                        green.uniform(0, 6),
                        (k_, k_ * green.uniform(0.94, 1.1), k_),
                        "#ffffff",
                        green.random(),
                    )
            if A.get("open"):  # the few that whoever rides past looks at are built, not painted
                line = np.concatenate([r.at(np.arange(0, r.length, 3.0)) for k, r in S.plan.roads.items() if k == "main"])
                gap = np.hypot(*(line - (cx, cz)).T)
                i = int(gap.argmin())
                if gap[i] < SEEN["borgata"] and open_(S.plan, line[gap < SEEN["borgata"] + 25], (cx, cz)) >= 5:
                    print(f"  built block at {cx:.0f} {cz:.0f}, {gap[i]:.0f} m from the road")
                    block.block(S, cx, cz, U, W, w, d, y, fl_, col, rng.random(), line[i])
                    garden(S, cx, cz, U, W, w, d, base, rng)
                    n += 1
                    continue
            ghost = None
            if S.plan.name in SEEN and not A.get(
                "open"
            ):  # here too, but whatever else stands around stays where it was: the painted one is drawn on a sheet that is thrown away
                line = S.plan.roads["viale"].at(np.arange(0, S.plan.roads["viale"].length, 3.0))
                gap = np.hypot(*(line - (cx, cz)).T)
                i = int(gap.argmin())
                if gap[i] < SEEN[S.plan.name] and open_(S.plan, line[gap < SEEN[S.plan.name] + 40], (cx, cz)) >= 20 and cz > 100:
                    ghost = S.bag, S.parts, list(S.__dict__.setdefault("eaves", [])), line[i]
                    S.bag, S.parts = Bag(), K.Parts()
            if (
                out < 75
            ):  # a house stands on something: a darker foot, painted when the rest was, and splashed since. It ends a finger under the lowest sills: any higher it cut the windows in half
                S.bag.box(
                    "farb",
                    "far",
                    v3(cx, y + 0.05, cz),
                    U,
                    UP,
                    np.cross(U, UP),
                    (w + 0.10, 1.9, d + 0.10),
                    tint=(*np.clip(col * [0.60, 0.60, 0.62], 0, 1), 0),
                    mask=(1, 0, 0, 0),
                    faces="lrfbu",
                    lm=False,
                )
            seed = rng.random()
            S.bag.box(
                "far",
                "far",
                v3(cx, y + h + 0.1, cz),
                U,
                UP,
                np.cross(U, UP),
                (w, 0.4, d),
                tint=(0.55, 0.5, 0.45, 0),
                mask=(1, 0, 0, 0),
                faces="u",
                lm=False,
            )
            tiled = S.plan.name == "colosseo" and odd.random() < 0.72
            if tiled:
                hipped(S, v3(cx, y + h + 0.30, cz), U, W, w, d, odd)
            near_ = rng.random() < 0.75
            bal = rng.uniform(0.7, 0.98) * np.array([1, 0.98, 0.95])
            for sg, ax, l, dd in ((1, W, w, d), (-1, W, w, d), (1, U, d, w), (-1, U, d, w)):  # columns of balconies and the storey lines
                V_ = U if ax is W else W
                fr = v3(cx, 0, cz) + ax * sg * dd / 2
                R_ = V_ if np.cross(V_, UP) @ (ax * sg) > 0 else -V_
                S.__dict__.setdefault("eaves", []).append(
                    (fr + UP * (y + h), ax * sg)
                )  # the cornice looks outwards on all four sides: on two it looked into the house, and one saw the sky between the wall and its roof
                S.bag.box(
                    "farb",
                    "far",
                    fr + UP * (y + h + 0.15) + ax * sg * 0.15,
                    R_,
                    UP,
                    np.cross(R_, UP),
                    (l + 0.8, 0.5, 0.5),
                    tint=(*np.clip(col * 0.92, 0, 1), 0),
                    mask=(1, 0, 0, 0),
                    faces="fd",
                    lm=False,
                )
                first, every = int(rng.integers(0, 2)), int(rng.choice([3.0, 6.0, 6.0, 9.0]) / 3)
                still = posed(S, cx, cz)
                there = bool((near_ or still) and l > 9 and out < (230 if still else A.get("balconies", 55)))
                every = min(every, 2) if still else every
                k = round(l / 3)
                flip = (ax is W) == (sg < 0)
                # the shader draws the windows, the slabs are real: this tells it in which columns to draw doors, counted as its own columns are
                at0 = int(uv[0] / 3) + (k - 1 - first - every * ((k - 1 - first) // every) if flip else first)
                S.bag.box(
                    "far",
                    "far",
                    v3(cx, y + h / 2, cz),
                    U,
                    UP,
                    np.cross(U, UP),
                    (w, h, d),
                    tint=(*np.clip(col, 0, 1), seed),
                    mask=(0, ((uv[1] + h) % 32) / 32, (at0 % every) / 8 if there else 0, every / 8 if there else 0),
                    faces={(1, 1): "f", (1, 0): "b", (0, 1): "r", (0, 0): "l"}[(int(ax is W), int(sg > 0))],
                    lm=False,
                    uv0=uv,
                )
                if there:
                    balconies(
                        S,
                        np.random.default_rng(int(seed * 1e6) + 2 * sg + (ax is W)) if still else odd,
                        fr,
                        ax * sg,
                        V_,
                        l,
                        y,
                        int((h - 1) / 3.15),
                        first,
                        every,
                        col,
                        seed,
                        out,
                        0.34 if still else 0.16,
                    )
            for _ in range(1 if A.get("balconies", 55) < 9 else 2):
                S.parts.place(
                    "antenna",
                    K.antenna,
                    v3(cx, y + h, cz) + U * rng.uniform(-0.4, 0.4) * w + W * rng.uniform(-0.4, 0.4) * d,
                    rng.uniform(0, 6),
                    rng.uniform(1.3, 2.0),
                ) if out < 40 and rng.random() < 0.4 and S.plan.name != "colosseo" else None
            if rng.random() < 0.85 and not tiled:
                q = v3(cx, y + h + 1.2, cz) + U * rng.uniform(-0.3, 0.3) * w
                S.bag.box(
                    "far",
                    "far",
                    q,
                    U,
                    UP,
                    np.cross(U, UP),
                    (w * 0.22, 2.4, d * 0.4),
                    tint=(*np.clip(col * 0.95, 0, 1), 0),
                    mask=(1, 0, 0, 0),
                    faces="lrfbu",
                    lm=False,
                )
            # what each owner put on the roof: a flat set back, and an aerial for every family. A phone does not count them
            if odd.random() < 0.45 and not tiled:
                k = odd.uniform(0.5, 0.72)
                o_ = odd.uniform(-0.13, 0.13)
                S.bag.box(
                    "farb",
                    "far",
                    v3(cx, y + h + 1.45, cz) + U * o_ * w,
                    U,
                    UP,
                    np.cross(U, UP),
                    (round(w * k / 3) * 3, 2.9, d * 0.62),
                    tint=(*np.clip(col * odd.uniform(0.86, 1.12), 0, 1), odd.random()),
                    mask=(0, 0.09, 0, 0),
                    faces="lrfb",
                    lm=False,
                    uv0=(float(uv[0]), 3.15 * 40),
                )
                S.bag.box(
                    "farb",
                    "far",
                    v3(cx, y + h + 2.95, cz) + U * o_ * w,
                    U,
                    UP,
                    np.cross(U, UP),
                    (round(w * k / 3) * 3 + 0.8, 0.22, d * 0.62 + 0.8),
                    tint=(*np.clip(col * 0.85, 0, 1), 0),
                    mask=(1, 0, 0, 0),
                    faces="lrfbud",
                    lm=False,
                )
            if out < 90 and S.plan.name != "colosseo":
                for q_ in range(int(odd.integers(6, 12)) // (2 if S.plan.name == "sanlorenzo" else 1)):
                    (S.parts.place if q_ % 3 or S.plan.name != "sanlorenzo" else lambda *a: None)(
                        "antenna_far",
                        K.aerial,
                        v3(cx, y + h + 0.2, cz) + U * odd.uniform(-0.46, 0.46) * w + W * odd.choice([-1, 1]) * odd.uniform(0.3, 0.46) * d,
                        odd.uniform(0, 6),
                        odd.uniform(1.0, 1.7),
                        "#ffffff",
                        odd.random(),
                    )
            if A.get("open") and out < 170:  # at its feet: garages, a wall, trees nobody planted
                for _ in range(7):
                    sg = rng.choice([-1, 1])
                    t = rng.uniform(-0.75, 0.75)
                    q = v3(cx, 0, cz) + (
                        U * t * w + W * sg * (d / 2 + rng.uniform(3, 9))
                        if rng.random() < 0.6
                        else W * t * d + U * sg * (w / 2 + rng.uniform(3, 9))
                    )
                    tree(S, q[[0, 2]], base, rng.uniform(0.9, 1.9), rng)
                if rng.random() < 0.7:
                    q = v3(cx, 0, cz) - W * (d / 2 + rng.uniform(11, 16))
                    l = rng.uniform(12, 26)
                    S.bag.box(
                        "far",
                        "far",
                        q + UP * (ground_y(S, q[0], q[2], base) + 1.1),
                        U,
                        UP,
                        W,
                        (l, 2.8, 5),
                        tint=(*np.clip(col * 0.9, 0, 1), 0),
                        mask=(1, 0, 0, 0),
                        faces="lrfbu",
                        lm=False,
                    )
            if ghost:
                S.bag, S.parts, S.eaves, eye = ghost
                print(f"  built block at {cx:.0f} {cz:.0f}, {np.hypot(*(eye - (cx, cz))):.0f} m from the road")
                block.block(S, cx, cz, U, W, w, d, y, fl_, col, (np.abs(np.sin(cx * 12.9 + cz * 78.2)) * 43758.5) % 1, eye)
            n += 1
    return n


def hipped(S, O, U, W, w, d, rng):
    """The roof of an old house, four slopes of tiles that lean out over the street, a gutter all round and a chimney or two. A flat lid is what a shoe box has. A phone gets the slopes and not the rest: chunks called farb are not for it."""
    if d > w:
        U, W, w, d = W, U, d, w
    e = 0.55
    a, b = w / 2 + e, d / 2 + e
    rise = b * rng.uniform(0.36, 0.44)
    r = max(0.3, a - b)
    P = lambda u, y, q: O + U * u + UP * y + W * q
    t = np.array([0.33, 0.19, 0.125]) * rng.uniform(0.8, 1.12)
    for quad in (
        [(-a, 0, b), (a, 0, b), (r, rise, 0), (-r, rise, 0)],
        [(a, 0, -b), (-a, 0, -b), (-r, rise, 0), (r, rise, 0)],
        [(a, 0, b), (a, 0, -b), (r, rise, 0)],
        [(-a, 0, -b), (-a, 0, b), (-r, rise, 0)],
    ):
        V = [P(*q) for q in quad]
        N = unit(np.cross(V[1] - V[0], V[2] - V[0]))
        F = [(0, 1, 2), (0, 2, 3)][: len(V) - 2]
        if N[1] < 0:
            N, F = -N, [f[::-1] for f in F]
        S.bag.add("far", "far", V, N, F, [(q[0] + O[0], q[2] + O[2]) for q in quad], (*np.clip(t, 0, 1), 0), (1, 0, 0, 0), (0, 0), -1)
    for sg, ax, al, l, off in ((1, W, U, 2 * a, b), (-1, W, U, 2 * a, b), (1, U, W, 2 * b, a), (-1, U, W, 2 * b, a)):
        c = O + ax * sg * off
        S.bag.box(
            "farb",
            "far",
            c - UP * 0.05,
            al,
            UP,
            np.cross(al, UP),
            (l, 0.15, 0.15),
            tint=(0.27, 0.165, 0.11, 0),
            mask=(1, 0, 0, 0),
            faces="fbd",
            lm=False,
        )
        S.bag.box(
            "farb",
            "far",
            c - ax * sg * (e / 2 + 0.02) - UP * 0.10,
            al,
            UP,
            np.cross(al, UP),
            (l - 0.1, 0.05, e),
            tint=(0.33, 0.25, 0.18, 0),
            mask=(1, 0, 0, 0),
            faces="d",
            lm=False,
        )
    for _ in range(int(rng.integers(1, 3))):
        q = P(rng.uniform(-0.6, 0.6) * r, rise * 0.8, rng.uniform(-0.3, 0.3) * b)
        S.bag.box(
            "farb",
            "far",
            q + UP * 0.5,
            U,
            UP,
            np.cross(U, UP),
            (0.9, 1.5, 0.55),
            tint=(0.42, 0.30, 0.22, 0),
            mask=(1, 0, 0, 0),
            faces="lrfbu",
            lm=False,
        )


def balconies(S, rng, fr, N, U, l, y, floors, first, every, col, seed, out, cloth=0.16):
    """The balconies of one front: a slab, and on it either a parapet or a railing one looks through. Side by side they are one balcony from end to end, with a panel
    between two owners. Some have an awning out. The mask tells the shader (city, in wall.ts): (1, 0, 0, 0) paint, z a railing, z and w a railing with the wall behind it, w alone striped cloth."""
    U = U if np.cross(U, UP) @ N > 0 else -U
    F = dict(lm=False)
    rails = seed < 0.6
    clip = lambda c, a=seed: (*np.clip(c, 0, 1), a)
    slab = np.array(((0.70, 0.67, 0.61), (0.60, 0.55, 0.49), col * 1.22, (0.74, 0.70, 0.60))[rng.integers(4)])
    wall = np.array(((0.72, 0.69, 0.62), col * 1.25, col * 0.74, (0.62, 0.50, 0.40))[rng.integers(4)])
    at = [-l / 2 + 1.5 + 3 * k for k in range(first, round(l / 3), every)]
    at = [u if np.cross(U, UP) @ N > 0 else -u for u in at]
    dye = [np.array(c) for c in ((0.62, 0.27, 0.14), (0.24, 0.40, 0.28), (0.62, 0.49, 0.26), (0.50, 0.22, 0.18))][rng.integers(4)]
    for f in range(1, floors):
        g = y + f * 3.15 + 0.12
        runs = []
        for u in at:
            if every > 1:
                rng.random() < 0.9 and runs.append([u, u])
            elif runs and rng.random() < 0.8 and abs(runs[-1][1] - u) < 3.1:
                runs[-1][1] = u
            else:
                runs.append([u, u])
        for a, b in runs:
            c, w = (a + b) / 2, b - a + 2.7
            tone = rng.uniform(0.88, 1.07)
            S.bag.box(
                "farb",
                "far",
                fr + U * c + UP * (g + 0.08) + N * 0.57,
                U,
                UP,
                N,
                (w + 0.08, 0.16, 1.14),
                tint=clip(slab * tone),
                mask=(1, 0, 0, 0),
                faces="lrfd",
                **F,
            )
            S.bag.box(
                "farb",
                "far",
                fr + U * c + UP * (g - 0.19) + N * 0.012,
                U,
                UP,
                N,
                (w + 0.3, 0.36, 0.02),
                tint=clip(col * 0.42),
                mask=(1, 0, 0, 0),
                faces="f",
                **F,
            )  # what a slab throws on the wall below it
            if rails:
                S.bag.box(
                    "farb",
                    "far",
                    fr + U * c + UP * (g + 0.66) + N * 0.53,
                    U,
                    UP,
                    N,
                    (w, 1.0, 1.06),
                    tint=clip(col),
                    mask=(1, 0, 1, 1),
                    faces="f",
                    uv0=(0.15, 0),
                    **F,
                )
                S.bag.box(
                    "farb",
                    "far",
                    fr + U * c + UP * (g + 0.66) + N * 0.53,
                    U,
                    UP,
                    N,
                    (w, 1.0, 1.06),
                    tint=clip(col),
                    mask=(1, 0, 1, 0),
                    faces="lr",
                    **F,
                )
            else:
                S.bag.box(
                    "farb",
                    "far",
                    fr + U * c + UP * (g + 0.62) + N * 0.53,
                    U,
                    UP,
                    N,
                    (w, 0.92, 1.06),
                    tint=clip(wall * tone),
                    mask=(1, 0, 0, 0),
                    faces="lrf",
                    **F,
                )  # its back would lie on the wall of the house
            for u in np.arange(min(a, b), max(a, b) + 0.1, 3.0):
                if u > min(a, b) + 1 and out < 40:
                    S.bag.box(
                        "farb",
                        "far",
                        fr + U * (u - 1.5) + UP * (g + 1.05) + N * 0.5,
                        U,
                        UP,
                        N,
                        (0.08, 1.8, 1.0),
                        tint=clip(slab * 0.8),
                        mask=(1, 0, 0, 0),
                        faces="lrf",
                        **F,
                    )  # between two owners
                if rng.random() < cloth and (out < 70 or cloth > 0.3):  # rolled out to the rail, or only half way
                    d, drop = ((1.25, 1.0), (0.8, 0.45), (1.25, 0.75))[rng.integers(3)]
                    top = fr + U * (u - 1.3) + UP * (g + 2.72) + N * 0.02
                    V = -(N * d - UP * drop)
                    n = unit(np.cross(U, unit(V)))
                    k = float(np.hypot(d, drop))
                    n = n if n[1] > 0 else -n
                    S.bag.quad("farb", "far", top - V, U, V, 2.6, k, tint=clip(dye), mask=lambda *_: (1, 0, 0, 1), N=n, **F)
                    S.bag.quad(
                        "farb", "far", top - V - UP * 0.22, U, UP, 2.6, 0.22, tint=clip(dye * 0.9), mask=lambda *_: (1, 0, 0, 1), **F
                    )


def tree(S, q, base, k, rng):
    from .field import tree as crown

    v = int(rng.integers(2))
    y = ground_y(S, *q, base) - 0.3 * k
    q = np.asarray(q, float)
    near = min((r.at(float(r.project(q[None])[0][0]), 0)[0] for r in S.plan.roads.values()), key=lambda c: np.hypot(*(c - q)))
    d = (near - q) / max(1, np.hypot(*(near - q)))
    # its light is read outside the crown, on the side of whoever passes: in the middle of its own leaves it is always night, and it was a blue shape cut out of paper
    turn, size, luck = rng.uniform(0, 6), (k * rng.uniform(0.8, 1.3), k * rng.uniform(0.75, 1.2), k * rng.uniform(0.8, 1.3)), rng.random()
    if any(b.strip(4.6 + 3.2 * k, 3).contains(Point(*q)) and y < b.y + 5.6 for b in S.plan.bores):
        return  # behind the hill there is a tunnel: its crown would hang in it
    S.parts.place(
        f"fartree{v}",
        crown(v),
        (q[0], y, q[1]),
        turn,
        size,
        "#ffffff",
        luck,
        probe=(q[0] + d[0] * 2.7 * k, y + 2.3 * k, q[1] + d[1] * 2.7 * k),
    )


def edge(S, base):
    """Between the fields and the blocks: hedgerows where one strip ends, a few low houses that were here before everybody."""
    rng = np.random.default_rng(911)
    x0, z0, x1, z1 = S.plan.d["bounds"]
    keep = unary_union([landmarks.room(S.plan, 9)] + [r.ribbon(-r.width / 2 - 16, r.width / 2 + 16) for r in S.plan.roads.values()])
    for _ in range(5200):
        x, z = rng.uniform(x0 - 190, x1 + 190), rng.uniform(90, z1 + 150)
        out = max(x0 - x, x - x1, z0 - z, z - z1, 0)
        if out < 6 or keep.contains(Point(x, z)) or np.sin(x * 0.05 + z * 0.031) < rng.uniform(-1, 0.5):
            continue
        if parcel(x, z)[1] == parcel(x + 2.2, z)[1] == parcel(x, z + 2.2)[1]:
            continue
        tree(S, (x, z), base, rng.uniform(0.28, 0.8) * (1.5 if rng.random() < 0.14 else 1), rng)
    for _ in range(60):
        x, z = rng.uniform(x0 - 170, x1 + 170), rng.uniform(130, z1 + 130)
        out = max(x0 - x, x - x1, z0 - z, z - z1, 0)
        if out < 45 or landmarks.room(S.plan, 22).contains(Point(x, z)) or rng.random() < 0.45:
            continue
        a = rng.uniform(0, 3)
        U, W = v3(np.cos(a), 0, np.sin(a)), v3(-np.sin(a), 0, np.cos(a))
        w, d, h = rng.uniform(7, 13), rng.uniform(5.5, 8), rng.choice([3.4, 6.4])
        y = ground_y(S, x, z, base) - 0.4
        c = v3(x, y, z)
        col = np.array(hexrgb(rng.choice(["#d3ab8a", "#cbb6a4", "#c98f78", "#d9c5b2"]))) * rng.uniform(0.8, 1)
        F = dict(lm=False)
        S.bag.box("far", "far", c + UP * h / 2, U, UP, np.cross(U, UP), (w, h, d), tint=(*col, 0), mask=(1, 0, 0, 0), faces="lrfb", **F)
        T = (0.56, 0.37, 0.28, 0)
        for sg in (-1, 1):
            n = unit(W * sg + UP * 2.2)
            S.bag.quad(
                "far",
                "far",
                c + UP * (h - 0.1) + W * sg * (d / 2 + 0.4) - U * sg * (w / 2 + 0.3),
                U * sg,
                unit(-W * sg * (d / 2 + 0.4) + UP * d * 0.19),
                w + 0.6,
                float(np.hypot(d / 2 + 0.4, d * 0.19)),
                tint=T,
                mask=lambda *_: (1, 0, 0, 0),
                N=n,
                **F,
            )
        for _ in range(3):
            b = rng.uniform(0, 6.3)
            tree(S, (x + np.cos(b) * (w * 0.6 + 2), z + np.sin(b) * (w * 0.6 + 2)), base, rng.uniform(0.6, 1.3), rng)


def ground_y(S, x, z, base):
    x0, z0, x1, z1 = S.plan.d["bounds"]
    out = max(x0 - x, x - x1, z0 - z, z - z1, 0)
    q = np.clip(x, x0, x1), np.clip(z, z0, z1)
    y = float(S.plan.y(*q)) + float(S.plan.down(np.array([q[0]]), np.array([q[1]]))[0])
    f = min(1, out / 100)
    return y * (1 - f) + base * f + float(swell(S, x, z, np.float64(out))) - float(S.plan.down(np.array([x]), np.array([z]))[0])


def pine(seed):
    """A stone pine as a shape in the haze: bare trunk, flat crown in three clumps."""

    def b(p):
        rng = np.random.default_rng(seed)
        H = 13.0
        G = (0.17, 0.22, 0.12, 0.5)
        T = dict(tint=(0.33, 0.25, 0.2, 0.5), own=0, rough=0.9)
        p.tube([(0, 0, 0), (0.25, H * 0.35, 0), (0, H * 0.62, 0.2)], 0.26, 5, **T)
        n = 5
        for k in range(n):
            a = k * 6.283 / (n - 1) + rng.uniform(-0.4, 0.4)
            q = 0 if k == n - 1 else rng.uniform(1.7, 3.0)
            r = rng.uniform(1.5, 2.3) if q else 2.4
            c = (np.cos(a) * q, H * 0.80 + (0.75 if not q else rng.uniform(-0.3, 0.35)), np.sin(a) * q)
            p.tube([(0, H * 0.6, 0.2), (c[0] * 0.75, c[1] - 0.2, c[2] * 0.75)], 0.10, 3, **T)
            g = rng.uniform(0.75, 1.15)
            p.lathe(
                [(0.05, -0.35), (r * 0.8, -0.55), (r, -0.05), (r * 0.86, 0.65), (r * 0.5, 1.15), (0.02, 1.35)],
                6,
                c=c,
                tint=(G[0] * g, G[1] * g, G[2] * g, 0.5),
                own=0,
                rough=0.95,
                grime=0,
            )

    return b


def build(S):
    A = AROUND[S.plan.name]
    base = ground(S, A)
    n = city(S, A, base)
    corso.build(S, A, base)
    (A.get("open")) and edge(S, base)
    landmarks.build(S, base)
    return n
