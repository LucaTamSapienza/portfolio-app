"""Where you come in from the street: what stands under the pillars of the office, what is painted and parked in front of it,
and what the people upstairs keep on their balconies. Nobody believes in a door with nothing beside it."""

import numpy as np
from .mesh import UP, v3, unit
from . import parts as K, potted
from .campus import bike
from .letters import write

X, Y, Z = K.X, K.Y, K.Z
BRASS, DARK = (0.80, 0.61, 0.29), (0.05, 0.042, 0.035)


def bells(p):
    """Two columns of buttons under a grille, each with its strip of paper. The paper is blank: whose name it is, is nobody's business."""
    p.box((0, 0.17, 0.014), (0.17, 0.34, 0.028), tint=K.col("#a9a69c"), rough=0.32, metal=0.8, own=0, bevel=0.005)
    for k in range(4):
        p.box((0, 0.285 + k * 0.011, 0.0285), (0.10, 0.004, 0.002), tint=K.col("#1d1c1a"), own=0, faces="f")
    for k in range(5):
        for sx in (-1, 1):
            p.box((sx * 0.062, 0.045 + k * 0.044, 0.031), (0.016, 0.016, 0.008), tint=K.col("#e8e4d6"), rough=0.4, own=0, faces="udlrf")
            p.box((sx * 0.028, 0.045 + k * 0.044, 0.029), (0.040, 0.020, 0.003), tint=K.col("#efeadb"), own=0, faces="f")


def mailboxes(p):
    """Ten of them in two rows, pressed steel, and somebody never takes the leaflets out."""
    w, h = 0.27, 0.36
    p.box((0, h, 0.13), (5 * w + 0.04, 2 * h + 0.04, 0.24), tint=K.col("#5d554a"), rough=0.5, metal=0.3, own=0, faces="udlr")
    p.box((0, h, 0.235), (5 * w + 0.04, 2 * h + 0.04, 0.01), tint=K.col("#37322b"), rough=0.6, own=0, faces="f")
    for i in range(5):
        for j in range(2):
            c = (i - 2) * w, j * h + h / 2
            p.box(
                (*c, 0.247),
                (w - 0.018, h - 0.018, 0.014),
                tint=K.col("#8f8676" if (i + 2 * j) % 4 else "#998f7d"),
                rough=0.38,
                metal=0.55,
                own=0,
                bevel=0.004,
                faces="udlrf",
            )
            p.box((c[0], c[1] + 0.10, 0.2555), (0.17, 0.022, 0.003), tint=K.col("#15130f"), own=0, faces="f")
            p.box((c[0], c[1] - 0.02, 0.2555), (0.085, 0.026, 0.003), tint=K.col("#e6e0cf"), own=0, faces="f")
            p.lathe(
                [(0, 0.006), (0.011, 0.006), (0.011, 0)],
                8,
                c=(c[0], c[1] - 0.10, 0.254),
                tint=K.col("#c9c4b4"),
                rough=0.3,
                metal=0.8,
                own=0,
            )
            if (i, j) in ((1, 1), (3, 0), (4, 1)):
                p.box(
                    (c[0] + 0.01, c[1] + 0.135, 0.272),
                    (0.15, 0.085, 0.012),
                    tint=K.col(("#d8d2c2", "#c9b27a", "#b9c3c8")[i % 3]),
                    rough=0.8,
                    own=0,
                    rot=(X, unit(Y + Z * 0.55), unit(Z - Y * 0.55)),
                )


def ashtray(p):
    p.lathe(
        [
            (0, 0),
            (0.15, 0),
            (0.15, 0.02),
            (0.125, 0.03),
            (0.125, 0.60),
            (0.14, 0.61),
            (0.14, 0.64),
            (0.12, 0.64),
            (0.115, 0.60),
            (0, 0.605),
        ],
        20,
        tint=K.col("#6f706c"),
        rough=0.38,
        metal=0.7,
        own=0,
    )
    for a, r in ((0.3, 0.05), (2.1, 0.07), (3.7, 0.03), (5.2, 0.08)):
        p.tube(
            [(np.cos(a) * r, 0.605, np.sin(a) * r), (np.cos(a) * r + 0.012, 0.632, np.sin(a) * r + 0.01)],
            0.004,
            5,
            tint=K.col("#d9c9a4"),
            own=0,
        )


def ceiling_lamp(p):
    """A disc of opal glass in an iron ring: the light that stays on under every porch of Rome."""
    p.lathe([(0.0, 0), (0.19, 0), (0.19, -0.05), (0.165, -0.055)][::-1], 24, tint=K.col("#34312c"), rough=0.5, own=0)
    n = 20
    q = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    P = (
        [v3(0, -0.105, 0)]
        + [v3(np.cos(a) * 0.10, -0.092, np.sin(a) * 0.10) for a in q]
        + [v3(np.cos(a) * 0.165, -0.05, np.sin(a) * 0.165) for a in q]
    )
    N = [-UP] + [unit(v3(np.cos(a) * 0.35, -1, np.sin(a) * 0.35)) for a in q] + [unit(v3(np.cos(a), -0.6, np.sin(a))) for a in q]
    F = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)] + [
        t for k in range(n) for e in [(k + 1) % n] for t in ((1 + k, 1 + n + k, 1 + n + e), (1 + k, 1 + n + e, 1 + e))
    ]
    p.b.add(p.n, "glass", P, N, F, (0.05, 1.45), (1, 1, 1, 0.5), (0.06, 0, 0, 0))


def rack(p):
    p.tube(
        [(-0.3, 0, 0), (-0.3, 0.70, 0), (-0.24, 0.77, 0), (0.24, 0.77, 0), (0.3, 0.70, 0), (0.3, 0, 0)],
        0.022,
        8,
        tint=K.col("#7d7f7c"),
        rough=0.4,
        metal=0.7,
        own=0,
    )


def chain(p):
    a = np.linspace(0, 2 * np.pi, 15)
    p.tube(
        [v3(np.cos(t) * 0.16, 0.52 + 0.17 * np.sin(t) - 0.03 * np.cos(2 * t), 0.02 + 0.09 * np.cos(t)) for t in a],
        0.013,
        6,
        tint=K.col("#7a2f28"),
        rough=0.6,
        own=0,
    )
    p.box((0.02, 0.34, 0.05), (0.055, 0.07, 0.03), tint=K.col("#b59a5a"), rough=0.35, metal=0.8, own=0, bevel=0.006)


def no_stopping(p):
    """The board of a driveway: a white plate with the round sign on it. The words are written by whoever hangs it."""
    p.box((0, 0, 0.008), (0.45, 0.62, 0.012), tint=K.col("#d9d6cc"), rough=0.45, own=0, grime=0.5, bevel=0.003)
    p.box((0, 0, -0.012), (0.05, 0.5, 0.03), tint=K.col("#7d7f7c"), own=0, faces="lr")
    disc = lambda r, z, c, n=28: p.b.add(
        p.n,
        "prop",
        [v3(0, 0.07, z)] + [v3(np.cos(a) * r, 0.07 + np.sin(a) * r, z) for a in np.linspace(0, 2 * np.pi, n + 1)],
        Z,
        [(0, k + 1, k + 2) for k in range(n)],
        (0, 0),
        K.col(c),
        (0.45, 0, 0, 0.3),
    )
    disc(0.185, 0.0150, "#a62b22")
    disc(0.150, 0.0156, "#23508c")
    d = unit(X + -Y)
    n = unit(np.cross(Z, d))
    o = v3(0, 0.07, 0.0163)
    p.b.add(
        p.n,
        "prop",
        [o - d * 0.165 - n * 0.018, o + d * 0.165 - n * 0.018, o + d * 0.165 + n * 0.018, o - d * 0.165 + n * 0.018],
        Z,
        [(0, 1, 2), (0, 2, 3)],
        (0, 0),
        K.col("#a62b22"),
        (0.45, 0, 0, 0.3),
    )


def plate(S, ch, o, u, y):
    """The plate beside the bells is as big as such plates are, five metres deep in the shade of a porch: nobody has ever read it from a saddle. This one is on the end of the house that
    whoever arrives has in front of him, over the pillars: a sheet of brass on four studs, letters as tall as a hand is long and half."""
    S.bag.box(
        ch,
        "prop",
        o.at(u, y, 0.045),
        o.U,
        UP,
        o.N,
        (2.62, 0.56, 0.012),
        tint=(0.60, 0.49, 0.285, 0.5),
        mask=(0.34, 0.35, 0, 0.15),
        dens=16,
        faces="lrfbu",
    )
    write(S.bag, ch, "MARTES AI", o.at(u, y), o.U, o.N, 0.30, deep=0.012, off=0.052, tint=(*DARK, 0.5), mask=(0.5, 0.3, 0, 0.1), dens=16)
    for sx in (-1, 1):
        for sy in (-1, 1):
            S.bag.box(
                ch,
                "prop",
                o.at(u + sx * 1.25, y + sy * 0.22, 0.026),
                o.U,
                UP,
                o.N,
                (0.035, 0.035, 0.062),
                tint=(0.55, 0.42, 0.22, 0.5),
                mask=(0.3, 0.9, 0, 0.1),
                dens=6,
                faces="lrfu",
            )


def upright(S, ch, o, u, y, tall):
    """The same name down the side of a pillar, a letter under the other: whoever rides by sees those sides one after the other and never the wall behind them, and a word half a metre wide is a grey smear from there."""
    s = -1.0 if o.U[2] > 0 else 1.0
    n = o.U * s
    right = np.cross(UP, n) * (1 if np.cross(UP, o.N) @ o.U > 0 else -1)
    at = o.at(u + s * 0.25, y, -0.3)
    word = "MARTES AI"
    step = (tall - 0.10) / (len(word) - 0.4)
    S.bag.box(
        ch,
        "prop",
        at + n * 0.012,
        right,
        UP,
        n,
        (0.38, tall, 0.010),
        tint=(0.66, 0.54, 0.315, 0.5),
        mask=(0.40, 0.2, 0, 0.15),
        dens=24,
        faces="lrfbu",
    )
    q = tall / 2 - 0.05 - step / 2
    for c in word:
        if c == " ":
            q -= step * 0.6
            continue
        write(
            S.bag,
            ch,
            c,
            at + UP * q,
            right,
            n,
            step * 0.80,
            deep=0.006,
            off=0.020,
            tint=(*DARK, 0.5),
            mask=(0.5, 0.3, 0, 0.1),
            dens=24,
            thick=0.17,
        )
        q -= step


def entry(S, o, r, u, fl, back, high, pillars):
    """`o` is the front of the house, `r` the wall at the back of the porch, `u` the middle of the door."""
    ch, put = (
        r.ch,
        lambda n, b, du, y, out, yaw=0.0, color="#ffffff", scale=1, seed=0.4: S.parts.place(
            n, b, r.at(u + du, fl + y, out), r.yaw + yaw, scale, color, seed
        ),
    )
    rng = np.random.default_rng(118)
    S.anchors["door"] = [round(float(q), 3) for q in r.at(u, fl, 0.02)]
    plan = S.plan.d["markers"]["office"].get("door")
    far = np.hypot(*(np.array(plan, float) - np.array(S.anchors["door"])[[0, 2]])) if plan else 9
    if far > 0.5:
        raise SystemExit(
            f"porch: the plan says the door is at {plan}, it is at {S.anchors['door']}: the words over it would hang in the air"
        )
    # on the side of the hinges, over the plant: on the other one a pillar hides half of it from whoever rides by
    r.box(
        u - 1.60, fl + 1.72, 0.010, 0.40, 0.25, 0.014, "prop", BRASS, 0.5, bevel=0.004, mask=(0.38, 0.35, 0, 0.15), dens=40, faces="ulrfd"
    )
    write(
        S.bag,
        ch,
        "MARTES AI",
        r.at(u - 1.60, fl + 1.725),
        r.U,
        r.N,
        0.046,
        deep=0.0035,
        off=0.0165,
        tint=(*DARK, 0.5),
        mask=(0.5, 0.3, 0, 0.1),
        dens=40,
    )
    for sx in (-1, 1):
        for sy in (-1, 1):
            r.box(
                u - 1.60 + sx * 0.18,
                fl + 1.72 + sy * 0.105,
                0.0185,
                0.012,
                0.012,
                0.004,
                "prop",
                (0.55, 0.42, 0.22),
                0.5,
                bevel=0.001,
                mask=(0.3, 0.9, 0, 0.1),
                dens=10,
            )
    put("porch_bells", bells, 1.62, 1.20, 0.002)
    put("porch_boxes", mailboxes, -3.05, 1.0, 0.002)
    r.box(u, fl + 0.012, 0.42, 1.25, 0.024, 0.72, "prop", (0.15, 0.098, 0.055), 0.8, bevel=0.004, mask=(0.95, 0, 0, 0.5), dens=12)
    put("porch_ashtray", ashtray, 2.25, 0, 0.34)
    for du, s in ((2.95, 1.75), (-1.62, 1.2)):
        p = r.at(u + du, fl + 0.002, 0.42)
        potted.put(S, p, r.yaw + du, s, rng, "pot_laurel" if du > 0 else "pot_geranium1")
    put("porch_rack", rack, -5.1, 0, 0.62)
    put("porch_bike", bike(0), -4.95, 0, 0.78, np.pi / 2 + 0.04, "#3d5a4c")
    put("porch_chain", chain, -5.05, 0, 0.70)
    for du, out in ((0, 1.7), (-m_of(o) * 2, back * 0.5), (m_of(o) * 2, back * 0.5)):
        put("lamp_porch", ceiling_lamp, du, high, out)
        S.lit.append(["lamp_porch", len(S.parts.items["lamp_porch"]) - 1, 4.6, 3.1, 1.55])
    k = pillars[len(pillars) // 2]
    at = o.at(k, fl + 1.95, -0.04)
    S.parts.place("no_stopping", no_stopping, at, o.yaw, 1, "#ffffff", 0.5)
    write(
        S.bag,
        "rich_" + ch,
        "PASSO CARRABILE",
        at - UP * 0.215 + o.N * 0.013,
        o.U,
        o.N,
        0.030,
        deep=0.001,
        off=0.0025,
        tint=(0.03, 0.03, 0.035, 0.5),
        mask=(0.5, 0, 0, 0.1),
        dens=8,
        thick=0.15,
    )
    upright(S, "rich_" + ch, o, min((k for k in pillars if (k - u) * o.U[2] < 0), key=lambda k: abs(k - u)), fl + high - 1.45, 2.2)
    forecourt(S, o)


def m_of(o):
    return (o.w - 0.6) / max(2, round(o.w / 3.7))


def lived(S, o, y, f, us, segs, D, pots, awn):
    """The balconies of the storeys that are not an office. Written storey by storey: what one keeps, the next does not."""
    rng = np.random.default_rng(900 + f * 7)
    inside = lambda x, r=0.0: any(a + r < x < b - r for a, b in segs)
    HANG = {2: {5: "sheet"}, 3: {1: "socks"}, 4: {6: "rack"}}
    BIKE = {2: 6, 4: 1}
    COOL = {1: (1, 5), 2: (0,), 3: (4,), 4: (0, 6)}
    SHADE = {1: (6,), 3: (0,), 4: (5,)}
    for k, u in enumerate(us):
        if not inside(u):
            continue
        under = inside(u + 1.0, 0.5)  # the stretch below the window, where there is no door to stop
        if k in HANG.get(f, ()) and inside(u - 1.4) and inside(u + 1.4):
            K.laundry(S, o.name, o.at, o.yaw, u, y + 0.95, D + 0.02, y, HANG[f][k])
        if k in SHADE.get(f, ()) and inside(u - 1.55) and inside(u + 1.55):
            o.part("awning", K.awning, u, y + 2.75, 0.02, awn, seed=0.6)
        if BIKE.get(f) == k and under:
            S.parts.place("porch_bike", bike(0), o.at(u + 0.95, y + 0.012, 0.52), o.yaw + np.pi / 2 - 0.05, 1, "#8a3b32", 0.7)
        elif k in COOL.get(f, ()) and under:
            S.parts.place("aircon_floor", pots["cooler"], o.at(u + 1.0, y + 0.02, 0.12), o.yaw, 1, "#ffffff", float(rng.random()))
        for _ in range(int(rng.integers(0, 4))):
            x = u + rng.uniform(-1.6, 1.6)
            s = rng.uniform(0.8, 1.25)
            if inside(x, 0.25):
                p = o.at(x, y + 0.01, D - 0.3)
                potted.put(S, p, o.yaw + 5 * x, s, rng)


DEEP = 6.0  # from the front of the house to the pavement
LINES = (4.3, 7.5, 10.1, 19.1, 21.7, 24.1, 26.7)  # where the lines are, along the front. Whoever parks is in the plan: `martes.mjs`


def forecourt(S, o):
    """Blue lines that two summers of tyres have eaten, a manhole, and what the wind leaves where it cannot go on."""
    at = lambda u, out: o.at(u, 0, out)[[0, 2]]
    rng = np.random.default_rng(41)
    ch = o.ch
    y = lambda x, z: float(S.plan.y(x, z))
    bays = [(*at(u, 0.75), *at(u, 5.0)) for u in LINES] + [
        (*at(a, 0.75), *at(b, 0.75)) for a, b in ((LINES[0], LINES[2]), (LINES[3], LINES[6]))
    ]
    for q in S.plan.d["props"]:  # who parks across a line, or before the door, was put there by somebody who did not look
        if not q["type"].startswith("car_"):
            continue
        u, out = (v3(q["x"], 0, q["z"]) - o.O) @ o.U, (v3(q["x"], 0, q["z"]) - o.O) @ o.N
        if 0 < u < o.w and 0 < out < DEEP + 1 and (min(abs(u - l) for l in LINES) < 0.95 or LINES[2] < u < LINES[3]):
            raise SystemExit(f"forecourt: {q['type']} at u {u:.2f} stands on a line or before the door")
    for x0, z0, x1, z1 in bays:
        A, B = np.array((x0, z0), float), np.array((x1, z1), float)
        L = np.linalg.norm(B - A)
        d = (B - A) / L
        n = np.array((-d[1], d[0]))
        t, on = 0.0, True
        while t < L:
            s = min(rng.uniform(0.25, 0.95) if on else rng.uniform(0.03, 0.16) * (1.9 if rng.random() < 0.25 else 1), L - t)
            if on and s > 0.04:
                w0, w1 = rng.uniform(0.046, 0.068, 2), rng.uniform(0.046, 0.068, 2)
                P = [A + d * t - n * w0[0], A + d * (t + s) - n * w1[0], A + d * (t + s) + n * w1[1], A + d * t + n * w0[1]]
                P = [v3(a, y(a, b) + 0.022, b) for a, b in P]
                g = rng.uniform(0.75, 1.1)
                N = unit(np.cross(P[1] - P[0], P[3] - P[0]))
                F = [(0, 1, 2), (0, 2, 3)]
                if N[1] < 0:
                    N, F = -N, [(0, 2, 1), (0, 3, 2)]
                S.bag.add(
                    ch,
                    "cement",
                    P,
                    N,
                    F,
                    [p[[0, 2]] for p in P],
                    (0.25 * g, 0.42 * g, 0.70 * g, 0.7),
                    (0.5, 0, 0, 0),
                    [(0, 0), (s, 0), (s, 0.1), (0, 0.1)],
                    S.bag.atlas.chart(s, 0.1, 4),
                )
            t += s
            on = not on
    S.lay(1, *at(13.1, 3.4), 0.3, 0.74, 0.74)
    S.lay(3, *at(17.6, 1.5), 0.1, 0.42, 0.42)
    for i, (u, out) in enumerate(
        ((0.7, 0.35), (0.6, DEEP - 0.6), (o.w - 0.7, 0.4), (o.w - 0.5, DEEP - 0.5), (10.6, 0.3), (20.9, 0.3), (17.6, 0.28))
    ):  # along the step of the porch and in the four corners
        for j in range(3):
            S.lay(
                4,
                *at(u + rng.uniform(-0.6, 0.6), max(0.2, out + rng.uniform(-0.1, 0.35))),
                rng.uniform(0, 6),
                *([rng.uniform(0.6, 1.2)] * 2),
                lift=0.007 + 0.001 * j,
            )
        S.lay("drift" if i % 2 else "dust", *at(u, out + 0.1), rng.uniform(-0.2, 0.2) + np.pi / 2, 1.0, 1.6, lift=0.005)
