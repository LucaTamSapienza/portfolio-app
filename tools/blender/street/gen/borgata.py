"""Self-built houses of the thirties to fifties: one to three storeys, plaster, a cement skirting, everything added later."""

import numpy as np
from .mesh import UP, LENT, v3, unit, hexrgb
from . import parts as K, potted, skin
from .audit import Front

PLASTER = {
    "yellow": "#d6ae6a",
    "ochre": "#c2925f",
    "pink": "#cb967a",
    "white": "#d3ccbd",
    "cream": "#dcc4a5",
    "red": "#a5503a",
    "brick": "#a2664c",
    "grey": "#b0a99b",
    "salmon": "#cf987c",
}
SHUTTER = ["#3f5a45", "#4b3a2c", "#5d4633", "#35523f", "#6b5a48", "#7d7f78", "#54634f"]
IRON = ["#2b2e28", "#2c362f", "#332b25", "#242526", "#3b3e3a"]  # any lighter, a low sun turns a whole railing orange
STONE = "#c9c0ae"


def shade(c, rng, k=0.05):
    c = np.array(hexrgb(c))
    return tuple(np.clip(c * (1 + rng.normal(0, k)) + rng.normal(0, 0.012, 3), 0.03, 0.95))


class Side(Front):
    """What the check of the fronts wants to know of a wall of these houses."""

    def __init__(s, S, w, holes, at, yaw, floors, ground):
        s.S, s.holes, s.at, s.yaw = S, holes, at, yaw
        q = at(0, 0)
        s.open(S, f"house at {q[0]:.1f}, {q[2]:.1f}", w, ground)
        s.levels = floors

    def part(s, name, build, u, y, o=0.0, color="#ffffff", scale=1, seed=0.5):
        s.note(build, u, y, scale, name)
        s.S.parts.place(name, build, s.at(u, y, o), s.yaw, scale, color, seed)


def openings(w, rng, pitch, ww, hand=0.09):
    """Middles of the windows along a wall: a rhythm, then a hand that did not measure."""
    n = max(1, int((w - 1.2) / pitch))
    m = (w - n * pitch) / 2
    return [m + (i + 0.5) * pitch + rng.normal(0, hand) for i in range(n)]


def house(S, b):
    rng = np.random.default_rng(1000 + b["seed"] * 7 + sum(map(ord, b["id"])))
    bag, plan, parts = S.bag, S.plan, S.parts
    ch = S.chunk(b["poly"])
    poly = np.array(b["poly"], float)
    area = np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1])
    fl = float(max(plan.y(*p) for p in poly)) + 0.16
    y0 = b["y"] - 0.5
    H = 3.1
    n = b["floors"]
    tint = shade(PLASTER.get(b.get("color"), "#d9c79f"), rng)
    age = float(np.clip(rng.beta(2, 2.4), 0.08, 0.95))
    shutter = SHUTTER[rng.integers(len(SHUTTER))]
    iron = IRON[rng.integers(len(IRON))]
    tiled = b.get("roof") == "tiles" or (n < 3 and rng.random() < 0.45)
    top = fl + n * H + (0.12 if tiled else 0)
    par = 0 if tiled else rng.choice([0.35, 0.75, 0.95])
    uvo = rng.uniform(0, 40, 2)
    ww, wh = [(0.95, 1.35), (1.05, 1.4), (1.2, 1.35)][rng.integers(3)]
    roll = rng.random() < 0.35
    pitch = rng.uniform(2.5, 3.1)
    dado = rng.uniform(0.45, 0.85)
    dcol = [(0.62, 0.60, 0.56), (0.55, 0.53, 0.50), (0.66, 0.60, 0.52)][rng.integers(3)]
    band = rng.random() < 0.45
    k = len(poly)
    walls = []
    for i in range(k):
        a, c = poly[i], poly[(i + 1) % k]
        if area < 0:
            a, c = c, a  # so that U runs to the right for someone looking at the wall
        U = c - a
        w = np.linalg.norm(U)
        U = U / w
        nrm = np.array([-U[1], U[0]])
        mid = (a + c) / 2
        if (mid - poly.mean(0)) @ nrm < 0:
            a, c, U = c, a, -U
            nrm = -nrm
        walls.append((i, a, v3(U[0], 0, U[1]), w, v3(nrm[0], 0, nrm[1]), i in b["fronts"], (i + 2) % k in b["fronts"]))
    for i, a, U, w, N, front, back in walls:
        yaw = float(np.arctan2(N[0], N[2]))
        O = v3(a[0], 0, a[1])
        at = lambda u, y, o=0: O + U * u + UP * y + N * o
        holes = []
        g0, g1 = plan.y(*a), plan.y(*(a + U[[0, 2]] * w))
        g = min(g0, g1)
        side = Side(S, w, holes, at, yaw, [fl + f * H for f in range(1, n)], max(g0, g1))
        near = front or not back
        doorcol = SHUTTER[rng.integers(len(SHUTTER))]

        def put(u, y, wd, hg, name, build, depth=0.2, color="#ffffff"):
            holes.append((u - wd / 2, u + wd / 2, y, y + hg, depth))
            side.note(build, u, y)
            parts.place(name, build, at(u, y), yaw, 1, color, rng.random())

        def win(u, f, wd=ww, hg=wh, sy=0.98):
            y = fl + f * H + sy
            if roll:
                v = rng.choice([0.0, 0.25, 0.4, 0.6, 1.0], p=[0.2, 0.25, 0.2, 0.15, 0.2])
                put(u, y, wd, hg, f"win_{wd}_{hg}_r{v}", K.window(wd, hg, f"roll:{v}"), color=shutter)
            elif f == 0 and rng.random() < 0.55:
                put(u, y, wd, hg, f"win_{wd}_{hg}_bars", K.window(wd, hg, "bars"), color=iron)
            else:
                v = [("0", "0"), ("2.95", "2.95"), ("2.7", "3.0"), ("0", "2.9"), ("0.35", "0.2"), ("1.9", "2.6")][
                    rng.choice(6, p=[0.26, 0.30, 0.16, 0.08, 0.12, 0.08])
                ]
                put(u, y, wd, hg, f"win_{wd}_{hg}_s{v[0]}_{v[1]}", K.window(wd, hg, f"shut:{v[0]},{v[1]}"), color=shutter)
            parts.place(f"sill_{wd}", K.sill(wd), at(u, y), yaw, 1, STONE, rng.random())

        us = openings(w, rng, pitch, ww, 0.09)
        di = len(us) // 2 if front else -1
        balc = None
        if front and b.get("garage"):
            # a true opening: the door and the room behind it are a set of their own (tools/blender/sets/garage.py). The throw of the dice stays, or the whole street would change
            us = []
            gy = max(float(plan.y(*(a + U[[0, 2]] * (w * 0.3 + q)))) for q in (-1.25, 1.25)) + 0.03
            holes.append((w * 0.3 - 1.25, w * 0.3 + 1.25, gy, gy + 2.4, 0.2))
            rng.random()
            S.anchors["garage"] = [*map(float, at(w * 0.3, gy)), yaw]
            S.yard.gate = (w * 0.3 - 1.25, w * 0.3 + 1.25, gy)
            put(w * 0.58, fl, 1.0, 2.25, "door_w1", K.door(1.0, 2.25, "wood"), 0.2, "#5a4030")
            win(w * 0.8, 0)
            parts.place("lamp", K.lamp, at(w * 0.58 + 0.75, fl + 2.1), yaw)
        if n > 2 and near and not front:
            us = openings(w, rng, 2.45, ww, 0.07)  # three storeys of flats have a room behind every stretch of wall
        stairs = front and b.get("stairs") and n > 1
        for f in range(n):
            for j, u in enumerate(us):
                if u - ww / 2 < 0.35 or u + ww / 2 > w - 0.35:
                    continue
                if front and f == 0 and j == di:
                    put(
                        u,
                        fl,
                        1.05,
                        2.3,
                        f"door_{'g' if rng.random() < 0.4 else 'w'}",
                        K.door(1.05, 2.3, "wood" if rng.random() < 0.6 else "glass"),
                        0.22,
                        doorcol,
                    )
                    parts.place("lamp", K.lamp, at(u + 0.85, fl + 2.15), yaw)
                    continue
                if stairs and f == 0 and j > di:
                    continue
                if front and f > 0 and n > 1 and j == di and not stairs:
                    put(
                        u,
                        fl + f * H + 0.02,
                        1.05,
                        2.3,
                        f"french_{'r' if roll else 's'}",
                        K.window(1.05, 2.3, "roll:0.35" if roll else "shut:2.9,2.95"),
                        0.2,
                        shutter,
                    )
                    balc = (u, f)
                    l = rng.uniform(2.2, 3.4)
                    side.slabs.append((u - l / 2, u + l / 2, fl + f * H))
                    balcony(S, ch, at, U, N, yaw, u, fl + f * H, l, rng, iron, tint)
                    continue
                if stairs and f == 1 and j == len(us) - 1:
                    put(u, fl + H + 0.02, 0.95, 2.2, "door_up", K.door(0.95, 2.2, "glass"), 0.2, iron)
                    side.slabs.append((u - 0.80, u + 0.80, fl + H))
                    staircase(S, ch, at, U, N, yaw, u, fl, H, w, rng, iron, tint, plan)
                    continue
                if not near and rng.random() < 0.35:
                    continue
                if not front and rng.random() < (0.3 if n < 3 else 0.12):
                    put(u, fl + f * H + 1.5, 0.6, 0.75, "win_small", K.window(0.6, 0.75, "bars" if f == 0 else "plain"), 0.2, iron)
                    continue
                win(u, f)
        # the wall itself, cut by its holes, painted where water runs
        T = top + par
        lines_u = {0, w}
        lines_v = {y0, min(g0, g1), max(g0, g1) + 0.9, T - 0.5, T}
        for h in holes:
            lines_u |= {h[0], h[1], max(0, h[0] - 0.18), min(w, h[1] + 0.18)}
            lines_v |= {h[2], h[3], max(y0, h[2] - 1.1)}
        us_, vs_ = sorted(lines_u), sorted(v for v in lines_v if y0 <= v <= T)
        us_ = [x for q, x in enumerate(us_) if q == 0 or x - us_[q - 1] > 0.004]
        vs_ = [x for q, x in enumerate(vs_) if q == 0 or x - vs_[q - 1] > 0.004]

        def mask(u, v):
            leak = max([1.0 for h in holes if h[0] - 0.02 <= u <= h[1] + 0.02 and abs(v - h[2]) < 0.01 and h[2] > fl + 0.3] + [0.0])
            gy = g0 + (g1 - g0) * u / w
            return (leak, float(np.clip(1 - (v - gy) / 0.9, 0, 1)), float(np.clip(1 - (T - v) / 0.5, 0, 1)), 0)

        skip = lambda u, v: any(h[0] < u < h[1] and h[2] < v < h[3] for h in holes)
        c = 0.022
        rich = (
            front or (near and N[2] < -0.4 and b["id"].startswith("main"))
        ) and w > 3  # and the side that whoever rides by has in front of the eyes before the front
        full = (
            None
            if not rich
            else skin.lived(
                S,
                side,
                "rich_" + ch,
                O,
                U,
                N,
                w,
                y0,
                T,
                fl,
                (g0, g1),
                tint,
                age,
                uvo + i * 7.3,
                9,
                c,
                np.random.default_rng(b["seed"] * 31 + i + 11),
                ("coat",) if b.get("garage") else None,
            )
        )
        bag.panel(
            "lite_" + ch if full else ch,
            "plaster",
            O,
            U,
            UP,
            [max(c, min(w - c, x)) for x in us_],
            vs_,
            skip,
            (*tint, age),
            mask,
            9 if near else 5,
            uv0=uvo + i * 7.3,
            chart=full.chart + LENT if full else None,
        )  # the same wall twice: one that has lived, one that a phone can afford
        n2 = (
            walls[(i + 1) % k][4]
            if (walls[(i + 1) % k][1] - (a + U[[0, 2]] * w)) @ (walls[(i + 1) % k][1] - (a + U[[0, 2]] * w)) < 0.01
            else walls[(i - 1) % k][4]
        )
        C = O + U * (w - c)
        D = O + U * w - n2 * c * 0 - N * c
        e = D - C
        L = np.linalg.norm(e)
        vv = [y0, max(g0, g1) + 0.9, T]  # rounded corner
        P = [C + UP * y for y in vv] + [D + UP * y for y in vv]
        m = [mask(w, y) for y in vv] * 2
        bag.add(
            ch,
            "plaster",
            P,
            [N] * 3 + [n2] * 3,
            [(0, 3, 4), (0, 4, 1), (1, 4, 5), (1, 5, 2)],
            [(x + uvo[0] + i * 7.3 + w, y + uvo[1]) for x in (0, L) for y in vv],
            (*tint, min(1, age + 0.2)),
            m,
            [(x, y - y0) for x in (0, L) for y in vv],
            bag.atlas.chart(L, T - y0, 5),
        )
        for h in holes:  # reveals
            d = h[4]
            sd = dict(tint=(*tint, age), dens=9 if near else 5, uv0=uvo)
            bag.quad(ch, "plaster", at(h[0], h[2], 0), -N, UP, d, h[3] - h[2], **sd)
            bag.quad(ch, "plaster", at(h[1], h[2], -d), N, UP, d, h[3] - h[2], **sd)
            bag.quad(ch, "plaster", at(h[0], h[3], -d), U, N, h[1] - h[0], d, **sd)
            bag.quad(ch, "sill", at(h[0], h[2], 0), U, -N, h[1] - h[0], d, tint=(*hexrgb(STONE), 0.5), dens=6)
        # cement skirting, broken where the doors are
        xs = sorted([(h[0] - 0.03, h[1] + 0.03) if h[1] - h[0] < 2.4 else (h[0] + 0.015, h[1] - 0.015) for h in holes if h[2] < fl + dado])
        x = 0.0  # around a garage it runs up to the frame
        for x0, x1 in xs + [(w, w)]:
            if x0 - x > 0.05 and full and front:
                skin.plinth(full, x, min(x0, w), y0, fl + dado, dcol, np.random.default_rng(int(b["seed"]) * 17 + i * 5 + int(x * 10)))
            if x0 - x > 0.05:
                bag.sweep(
                    "lite_" + ch if full and front else ch,
                    "cement",
                    [at(x, 0), at(min(x0, w), 0)],
                    [(0.0 + 0.024, y0), (0.024, fl + dado - 0.02), (0, fl + dado)],
                    side=N,
                    tint=(*dcol, age),
                    mask=[(0, 1, 0, 0), (0, 0.15, 0, 0), (0, 0.1, 0, 0)],
                    dens=8 if near else 4,
                    uv0=uvo,
                    caps=x > 0 or x0 < w,
                )
            x = x1
        for h in holes:  # under doors the skirting carries on
            if h[2] < fl + dado and h[2] - y0 > 0.1:
                bag.quad(ch, "cement", at(h[0] - 0.03, y0, 0.012), U, UP, h[1] - h[0] + 0.06, h[2] - y0, tint=(*dcol, age), dens=6)
        if band and n > 1:
            bag.sweep(
                ch,
                "sill",
                [at(-0.05, fl + H - 0.06), at(w + 0.05, fl + H - 0.06)],
                [(0, 0), (0.05, 0.02), (0.06, 0.1), (0, 0.12)],
                side=N,
                tint=(*tint, 0.6),
                dens=4,
            )
        # steps where the door is higher than the street
        for h in holes:
            if h[2] > fl + 0.05 or h[1] - h[0] > 2:
                continue
            u = (h[0] + h[1]) / 2
            gl = min(float(plan.y(*(a + U[[0, 2]] * q + N[[0, 2]] * 0.5))) for q in (h[0], h[1]))
            n_ = int(np.ceil((h[2] - gl) / 0.17))
            for q in range(max(0, n_)):
                top_ = h[2] - q * 0.165 - 0.01
                dep = 0.34 + q * 0.29
                bag.box(
                    ch,
                    "sill",
                    at(u, (top_ + gl - 0.1) / 2, dep / 2),
                    U,
                    UP,
                    N,
                    (h[1] - h[0] + 0.3 + q * 0.04, top_ - gl + 0.1, dep),
                    bevel=0.014,
                    tint=(*hexrgb("#b7ae9d"), 0.8),
                    mask=(0, 0.25, 0, 0),
                    dens=6,
                    faces="ulrf",
                )
        # what people hang on a house
        if near:
            for u in (0.18, w - 0.18):
                if rng.random() < 0.80:
                    y = g + 0.1
                    while y < T - 0.3:
                        l = min(3.0, T - 0.25 - y)
                        side.part(
                            f"pipe_{l:.1f}", K.pipe(round(l, 1)), u, y, 0, "#8d7f6c" if rng.random() < 0.5 else "#a29a8c", 1, rng.random()
                        )
                        y += l
            free = [(us[j] + us[j + 1]) / 2 for j in range(len(us) - 1)] or [w * 0.5]
            for u in free:
                if any(h[0] - 0.5 < u < h[1] + 0.5 and h[2] < fl + 0.5 for h in holes):
                    continue
                if rng.random() < (0.22):
                    side.hang("aircon", K.aircon, u, fl + (n - 1) * H + rng.uniform(1.5, 2.1) - 0.2, seed=0.5)
            if front:
                side.hang("meter", K.meter, rng.uniform(0.6, 1.1), fl + 0.35, seed=rng.random())
                (rng.random() < 0.5) and side.hang("meter", K.meter, rng.uniform(1.2, 1.7), fl + 0.35, scale=0.8, seed=0.5)
            if rich and not b.get("garage"):
                wired(S, side, w, n, fl, H, T, top, holes, np.random.default_rng(b["seed"] * 41 + i))
            if front and b.get("garage"):
                S.yard.pour()
                S.yard.furnish(side, *(((h[0] + h[1]) / 2, h[1] - h[0], h[2]) for h in holes[1:3]))
    roof(S, ch, poly, walls, top, par, tiled, tint, age, rng)
    aerials(S, poly, top, par, tiled, n, np.random.default_rng(b["seed"] * 43 + 5))


def wired(S, o, w, n, fl, H, T, top, holes, rng):
    """Every tenant paid for his own line: two bundles along the wall, a box where they meet, and the conduit that goes down to the meters."""
    from .volsci import cable, drop

    for y in (fl + (n - 1) * H + 2.62 + rng.uniform(-0.06, 0.06), fl + 2.60 + rng.uniform(-0.05, 0.08) if n > 1 else fl + 2.44):
        k = max(1, round((w - 0.1) / 3.2))
        l = (w - 0.1) / k
        for j in range(k):
            q = int(rng.integers(3))
            o.part(f"pipecable{q}", cable(3.2, q), 0.05 + j * l, y, 0, scale=(l / 3.2, 1, 1), seed=rng.random())
    k = int(rng.integers(3))
    l = round(float(rng.uniform(1.0, 1.7)), 1)
    free = [
        u
        for u in np.arange(0.55, w - 0.5, 0.2)
        if not any(h[0] - 0.25 < u < h[1] + 0.25 and h[2] < fl + 2.6 for h in holes)
        and not any(q[0] - 0.2 < u < q[1] + 0.2 and q[2] < fl + 2.8 and q[3] > fl + 0.6 for q in o.bars())
    ]
    if free:
        o.part(f"pipedrop{k}_{l}", drop(l, k), float(rng.choice(free)), fl + 2.52 - l, 0, seed=rng.random())


def aerials(S, poly, top, par, tiled, n, rng):
    """One for each family, and nobody ever took the old ones down."""
    c = poly.mean(0)
    for _ in range(int(rng.integers(1, 3)) if tiled else int(rng.integers(3, 7)) if n > 1 else 2):
        q = c + (poly[rng.integers(4)] - c) * rng.uniform(0.1, 0.45 if tiled else 0.82)
        S.parts.place(
            "antenna_far",
            K.aerial,
            v3(q[0], top + (0.35 if tiled else 0), q[1]),
            rng.uniform(0, 6),
            float(rng.uniform(0.75, 1.25)),
            "#ffffff",
            rng.random(),
        )
    if not tiled and n > 1:
        for _ in range(int(rng.integers(1, 3))):
            q = c + (poly[rng.integers(4)] - c) * rng.uniform(0.6, 0.85)
            S.parts.place("dish", K.dish, v3(q[0], top + par * 0.6, q[1]), 2.4 + rng.normal(0, 0.1), 1, "#ffffff", rng.random())


def balcony(S, ch, at, U, N, yaw, u, y, w, rng, iron, tint):
    d = rng.uniform(0.8, 1.05)
    S.bag.box(
        ch, "cement", at(u, y - 0.07, d / 2), U, UP, N, (w, 0.15, d), bevel=0.012, tint=(0.68, 0.65, 0.6, 0.6), mask=(0.6, 0, 1, 0), dens=8
    )
    for q in (-1, 1):
        S.bag.box(
            ch,
            "cement",
            at(u + q * (w / 2 - 0.3), y - 0.24, d * 0.35),
            U,
            UP,
            N,
            (0.12, 0.2, d * 0.7),
            bevel=0.02,
            tint=(0.66, 0.63, 0.58, 0.6),
            dens=6,
            faces="dlrf",
        )
    S.parts.place(f"rail_{w:.1f}", K.rail(round(w, 1), 0.95), at(u - w / 2, y, d - 0.04), yaw, (w / round(w, 1), 1, 1), iron, rng.random())
    r = round(d, 1)
    for q in (-1, 1):
        S.parts.place(
            f"rail_{r}", K.rail(r, 0.95), at(u + q * (w / 2 - 0.02), y, d - 0.04), yaw + np.pi / 2, (d / r, 1, 1), iron, rng.random()
        )
    if rng.random() < 0.55:
        rng.integers(1, 5)
        K.laundry(S, tuple(np.round(at(0, 0), 1)), at, yaw, u, y + 0.92, d, y)
    for _ in range(rng.integers(1, 5)):
        potted.put(
            S, at(u + rng.uniform(-w / 2 + 0.2, w / 2 - 0.2), y, d - rng.uniform(0.24, 0.32)), rng.uniform(0, 6), rng.uniform(0.7, 1.1), rng
        )


def staircase(S, ch, at, U, N, yaw, u, fl, H, w, rng, iron, tint, plan):
    n = 18
    r = H / n
    t = 0.27
    wd = 1.05
    land = 1.40
    x1 = u - land / 2 - 0.1
    S.bag.box(ch, "cement", at(u, fl + H - 0.08, wd / 2), U, UP, N, (land + 0.2, 0.16, wd), bevel=0.01, tint=(0.68, 0.65, 0.6, 0.6), dens=8)
    T = dict(tint=(*tint, 0.7), dens=8)
    for i in range(n - 1):
        x = x1 - (i + 1) * t
        y = fl + H - (i + 1) * r
        S.bag.quad(ch, "sill", at(x - 0.02, y, 0) + N * wd, U, -N, t + 0.02, wd, tint=(*hexrgb(STONE), 0.6), dens=6)
        S.bag.quad(ch, "plaster", at(x, y - r, wd), -N, UP, wd, r, **T)
        g = fl - 0.5
        if y - g > 0.1:
            S.bag.quad(ch, "plaster", at(x, g, wd), U, UP, t, y - g, **T)
        if i % 3 == 0:
            S.parts.place("rail_0.8", K.rail(0.8, 0.9), at(x - 0.27 * 1, y + 0.02, wd - 0.05), yaw, 1, iron, 0.5)
    S.parts.place("rail_1.6", K.rail(1.6, 0.95), at(u - 0.8, fl + H, wd - 0.05), yaw, 1, iron, 0.5)


def roof(S, ch, poly, walls, top, par, tiled, tint, age, rng):
    bag, parts = S.bag, S.parts
    c = poly.mean(0)
    if not tiled:
        T = top + par
        inner = [c + (p - c) * (1 - 0.25 / max(1, np.linalg.norm(p - c))) for p in poly]
        P = [v3(p[0], top, p[1]) for p in inner]
        k = len(P)
        F = [(0, i, i + 1) for i in range(1, k - 1)]
        g = np.cross(P[1] - P[0], P[2] - P[0])
        F = F if g[1] > 0 else [f[::-1] for f in F]
        lo = np.min(inner, 0)
        hi = np.max(inner, 0)
        bag.add(ch, "cement", P, UP, F, inner, (0.6, 0.57, 0.53, 0.7), (0, 0, 0, 0), np.array(inner) - lo, bag.atlas.chart(*(hi - lo), 2))
        for i, a, U, w, N, front, back in walls:
            O = v3(a[0], 0, a[1])
            bag.quad(ch, "plaster", O + U * w + UP * top - N * 0.22, -U, UP, w, par, tint=(*tint, age), dens=3) if par > 0 else None
            bag.box(
                ch,
                "sill",
                O + U * w / 2 + UP * (T + 0.03) - N * 0.1,
                U,
                UP,
                N,
                (w + 0.1, 0.06, 0.32),
                bevel=0.01,
                tint=(*hexrgb("#b9b1a1"), 0.7),
                mask=(0, 0, 0, 0),
                dens=6,
            )
        q = lambda: (lambda p: v3(p[0], top, p[1]))(c + (poly[rng.integers(4)] - c) * rng.uniform(0.2, 0.75))
        (rng.random() < 0.7) and parts.place("tank", K.tank, q(), 0, rng.uniform(0.8, 1.1), probe=v3(0, 0.7, 0.75))
        parts.place("antenna", K.antenna, q(), rng.uniform(0, 6))
        parts.place("chimney", K.chimney, *(lambda c_: (c_, walls[0][4] @ v3(1, 0, 0), 1, "#b9a98e", 0.5, UP * 1.8))(q()))
        (rng.random() < 0.8) and parts.place("dish", K.dish, q() + UP * (par * 0.6), 2.4 + rng.normal(0, 0.06))
        return
    # hip roof with coppi: eaves all round, the ridge along the longer side
    ov, k = 0.42, len(poly)
    E = []
    for i in range(k):
        W0, W1 = walls[i - 1], walls[i]
        n0, n1 = W0[4][[0, 2]], W1[4][[0, 2]]
        m = n0 + n1
        E.append(poly[i] + m / max(0.4, m @ n1) * ov)
    E = np.array(E)
    l0, l1 = np.linalg.norm(E[1] - E[0]), np.linalg.norm(E[2] - E[1])
    s = 0 if l0 >= l1 else 1
    q = np.roll(E, -s, 0)
    short = min(l0, l1)
    rise = short / 2 * rng.uniform(0.32, 0.42)
    y = top - 0.05
    m0, m1 = (q[1] + q[2]) / 2, (q[3] + q[0]) / 2
    ax = unit(m1 - m0)
    R0, R1 = m0 + ax * short / 2, m1 - ax * short / 2
    e3 = lambda p, h: v3(p[0], h, p[1])
    for A, B, C, D in ((q[0], q[1], R0, R1), (q[1], q[2], R0, None), (q[2], q[3], R1, R0), (q[3], q[0], R1, None)):
        a, b2 = e3(A, y), e3(B, y)
        top_ = [e3(C, y + rise)] + ([e3(D, y + rise)] if D is not None else [])
        U = unit(b2 - a)
        n = np.cross(U, top_[0] - a)
        if n[1] < 0:
            n = -n
        n = unit(n)
        V = unit(np.cross(n, U))
        V = V if V[1] > 0 else -V
        P = np.array([a, b2] + top_)
        L = np.stack([(P - a) @ U, (P - a) @ V], 1)
        F = [(0, 1, 2)] + ([(0, 2, 3)] if D is not None else [])
        g = np.cross(P[1] - P[0], P[2] - P[0])
        F = F if g @ n > 0 else [f[::-1] for f in F]
        lo = L.min(0)
        bag.add(ch, "coppi", P, n, F, L + rng.uniform(0, 9), (1, 1, 1, age), (0, 0, 0, 0), L - lo, bag.atlas.chart(*(L.max(0) - lo), 4))
        w = np.linalg.norm(b2 - a)
        out = v3(-U[2], 0, U[0])
        out = out if out[[0, 2]] @ (A - poly.mean(0) + B - poly.mean(0)) > 0 else -out
        yaw = float(np.arctan2(out[0], out[2]))
        cnt = max(1, round(w / 1.0))
        st = np.cross(UP, out)
        for j in range(cnt):
            p0 = (a if U @ st > 0 else b2) + st * (j + 0.5) * w / cnt
            parts.place(
                *(("eave", eave) if abs(S.plan.roads["main"].project(p0[[0, 2]][None])[1][0]) < 13 else ("eave_far", eave_far)),
                p0,
                yaw,
                (w / cnt, 1, 1),
                "#ffffff",
                rng.random(),
            )
        S.bag.quad(ch, "plaster", (a if U @ st > 0 else b2) - out * ov + UP * (-0.03), st, out, w, ov, tint=(*tint, 0.6), dens=4)
        parts.place(f"gutter", gutter, (a + b2) / 2 + out * 0.03 - UP * 0.03, yaw, (w, 1, 1), "#8a7663", rng.random())
    for A, B in ((q[0], R1), (q[1], R0), (q[2], R0), (q[3], R1), (R0, R1)):
        a, b2 = e3(A, y + (0 if A is not R0 else rise)), e3(B, y + rise)
        S.bag.tube(ch, "ridge", [a + UP * 0.03, b2 + UP * 0.03], 0.1, 7, tint=hexrgb("#a8664a"), mask=(0, 0, 0, 0))
    p = e3((R0 + poly[rng.integers(4)]) / 2, y + rise * 0.45)
    parts.place("chimney", K.chimney, p, float(np.arctan2(ax[0], ax[1])), 1, "#b9a98e", 0.5, UP * 1.8)
    parts.place("antenna", K.antenna, p + v3(0.4, 0.2, 0.3), rng.uniform(0, 6))
    (rng.random() < 0.7) and parts.place("dish", K.dish, p + v3(-0.5, 0.2, -0.4), 2.4)


def eave_far(p):
    """The same for the side street, where nobody stands under it."""
    for i in range(5):
        x = -0.5 + (i + 0.5) / 5
        a = np.linspace(0, np.pi, 4)
        q = [v3(x + np.cos(w) * 0.09, np.sin(w) * 0.068, 0.07) for w in a] + [
            v3(x + np.cos(w) * 0.078, 0.17 + np.sin(w) * 0.058, -0.4) for w in a
        ]
        p.b.add(
            p.n,
            "prop",
            q,
            [unit(v3(np.cos(w), np.sin(w), 0.3)) for w in a] * 2,
            [t for j in range(3) for t in ((j, j + 4, j + 5), (j, j + 5, j + 1))],
            (0, 0),
            K.col(["#a8603f", "#b06a48", "#9c5a3e", "#b87a55", "#a06044"][i]),
            (0.9, 0, 0, 0.6),
        )
    p.quad((-0.5, 0.02, 0.03), K.X, unit(v3(0, 0.35, -1)), 1, 0.5, tint=K.col("#6b4433"), own=0, rough=0.9, grime=0.4)
    p.quad((-0.5, -0.06, 0.06), K.X, K.Y, 1, 0.09, tint=K.col("#6a4331"), own=0, rough=0.9, grime=0.6)


def eave(p):
    """One metre of tile ends: five coppi seen from the street, slope as the roof behind."""
    n, r = 5, 0.1
    prop = dict(own=0, rough=0.9, grime=0.4)
    for i in range(n):
        x = -0.5 + (i + 0.5) / n
        a = np.linspace(0, np.pi, 5)
        col = K.col(["#a8603f", "#b06a48", "#9c5a3e", "#b87a55", "#a06044"][i])
        arc = lambda z, rr, y: [v3(x + np.cos(q) * rr, y + np.sin(q) * rr * 0.75, z) for q in a]
        f, bk, inn = arc(0.07, 0.088, 0.0), arc(-0.4, 0.075, 0.17), arc(0.07, 0.07, 0.0)
        p.b.add(
            p.n,
            "prop",
            f + bk,
            [unit(v3(np.cos(q), np.sin(q), 0.3)) for q in a] * 2,
            [t for j in range(4) for t in ((j, j + 5, j + 6), (j, j + 6, j + 1))],
            (0, 0),
            col,
            (0.9, 0, 0, 0.5),
        )
        p.b.add(
            p.n,
            "prop",
            f + inn,
            v3(0, 0, 1),
            [t for j in range(4) for t in ((j, j + 1, j + 6), (j, j + 6, j + 5))],
            (0, 0),
            col,
            (0.9, 0, 0, 0.8),
        )
    p.quad((-0.5, 0.02, 0.03), K.X, unit(v3(0, 0.35, -1)), 1, 0.5, tint=K.col("#6b4433"), **prop)
    p.quad((-0.5, -0.04, 0.03), K.X, K.Y, 1, 0.06, tint=K.col("#57402f"), **prop)


def gutter(p):
    a = np.linspace(np.pi, 2 * np.pi, 7)
    P = [v3(x, np.sin(q) * 0.06, 0.07 + np.cos(q) * 0.06) for x in (-0.5, 0.5) for q in a]
    N = [v3(0, np.sin(q), np.cos(q)) for q in a] * 2
    F = [t for j in range(6) for t in ((j, j + 7, j + 8), (j, j + 8, j + 1))]
    g = np.cross(P[F[0][1]] - P[F[0][0]], P[F[0][2]] - P[F[0][0]])
    F = F if g @ N[0] > 0 else [f[::-1] for f in F]
    p.b.add(p.n, "prop", P, N, F, (0, 0), (1, 1, 1, 0.5), (0.45, 0.5, 1, 0.6))
    p.b.add(p.n, "prop", P, [-m for m in N], [f[::-1] for f in F], (0, 0), (0.6, 0.6, 0.6, 0.5), (0.6, 0.3, 1, 0.9))
