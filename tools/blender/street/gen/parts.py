"""Small pieces that repeat. Each is built once in its own axes (front +Z, foot or opening on y = 0, wall plane on z = 0)
and placed many times. Material `prop`: tint is its own colour, mask = (roughness, metal, takes the instance colour, grime)."""

import numpy as np
from .audit import reach
from .mesh import Bag, UP, v3, unit, hexrgb

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
WHITE = (1, 1, 1)


def col(h, a=0.5):
    return (*hexrgb(h), a)


class Parts:
    def __init__(s):
        s.bag, s.names, s.items = Bag(), [], {}

    def place(s, name, build, pos, yaw=0.0, scale=1.0, color="#ffffff", seed=0.5, probe=None):
        if name not in s.items:
            s.names.append(name)
            s.items[name] = []
            build(P(s.bag, name))
        sc = np.broadcast_to(np.asarray(scale, float), 3)
        n = v3(np.sin(yaw), 0, np.cos(yaw))
        pos = np.asarray(pos, float)
        s.items[name].append(
            (
                pos,
                yaw,
                sc,
                hexrgb(color) if isinstance(color, str) else color,
                seed,
                pos + (n * 0.25 + UP * 0.6 if probe is None else np.asarray(probe, float)),
            )
        )


class P:
    """Short names for building one part."""

    def __init__(s, bag, name):
        s.b, s.n = bag, name

    def box(s, c, size, tint=WHITE, rough=0.6, metal=0, own=1, grime=0.3, bevel=0, faces="udlrf", mat="prop", rot=None):
        U, V, W = (X, Y, Z) if rot is None else rot
        s.b.box(
            s.n,
            mat,
            v3(*c),
            U,
            V,
            W,
            size,
            bevel=bevel,
            tint=tint if len(tint) == 4 else (*tint, 0.5),
            mask=(rough, metal, own, grime),
            faces=faces,
            lm=False,
        )

    def quad(s, o, u, v, w, h, tint=WHITE, rough=0.6, metal=0, own=1, grime=0.3, mat="prop", uv0=(0, 0), N=None):
        s.b.quad(
            s.n,
            mat,
            v3(*o),
            unit(u),
            unit(v),
            w,
            h,
            tint=tint if len(tint) == 4 else (*tint, 0.5),
            mask=lambda a, b: (rough, metal, own, grime),
            uv0=uv0,
            N=N,
            lm=False,
        )

    def tube(s, path, r, n=6, tint=WHITE, rough=0.5, metal=0, own=1, grime=0.3):
        s.b.tube(s.n, "prop", path, r, n, tint=tint if len(tint) == 4 else (*tint, 0.5), mask=(rough, metal, own, grime))

    def lathe(s, prof, n=12, c=(0, 0, 0), tint=WHITE, rough=0.6, metal=0, own=1, grime=0.3):
        prof = np.array(prof, float)
        k = len(prof)
        d = np.gradient(prof, axis=0)
        Pp, Nn, F = [], [], []
        for j in range(n + 1):
            a = 2 * np.pi * j / n
            o = v3(np.cos(a), 0, np.sin(a))
            for (r, y), (dr, dy) in zip(prof, d):
                Pp.append(v3(*c) + o * r + UP * y)
                Nn.append(unit(o * dy - UP * dr))
            if j:
                b = (j - 1) * k
                F += [t for i in range(k - 1) for t in ((b + i, b + i + 1, b + k + i + 1), (b + i, b + k + i + 1, b + k + i))]
        s.b.add(s.n, "prop", Pp, Nn, F, (0, 0), tint if len(tint) == 4 else (*tint, 0.5), (rough, metal, own, grime))


# ---- openings: origin at the middle of the sill, on the face of the wall; the reveal goes back `d` ----
def glass(p, w, h, d, cw=0.055, bars=0, frame=col("#e9e4d8"), own=0, two=True):
    z = -d + 0.03
    T = dict(tint=frame, rough=0.45, own=own)
    for x in (-w / 2 + cw / 2, w / 2 - cw / 2):
        p.box((x, h / 2, z), (cw, h, 0.06), **T)
    for y in (cw / 2, h - cw / 2):
        p.box((0, y, z), (w - 2 * cw, cw, 0.06), **T)
    if two:
        p.box((0, h / 2, z + 0.008), (0.07, h - 2 * cw, 0.06), **T)
    for k in range(bars):
        p.box((0, h * (k + 1) / (bars + 1), z), (w - 2 * cw, 0.028, 0.045), **T)
    p.quad((-w / 2 + cw, cw, z + 0.004), X, Y, w - 2 * cw, h - 2 * cw, mat="glass", rough=0.06, uv0=(0, 0))


def leaf(p, x0, w, h, z, angle, side, pitch=0.052):
    """One shutter leaf hinged at x0. side +1 opens to the right."""
    a = angle * side
    U, W = v3(np.cos(a), 0, -np.sin(a)) * -side, None
    W = np.cross(U, Y) if side < 0 else -np.cross(U, Y)
    U2 = U if side < 0 else -U
    O = v3(x0, 0, z)
    rot = (U2, Y, W)
    at = lambda u, y, o=0: O + U * u + Y * y + W * o
    f, t = 0.07, 0.036
    for u in (f / 2, w - f / 2):
        p.box(at(u, h / 2), (f, h, t), rough=0.55, rot=rot, faces="lrfb")
    for y in (f / 2, h * 0.46, h - f / 2):
        p.box(at(w / 2, y), (w - 2 * f, f, t), rough=0.55, rot=rot, faces="udfb")
    for y0, y1 in ((f, h * 0.46 - f / 2), (h * 0.46 + f / 2, h - f)):
        n = int((y1 - y0) / pitch)
        s = pitch / 0.052
        gap = (y1 - y0) / n - 0.048 * s  # between two slats nothing shows, or from the street a shutter is a sieve
        for k in range(n):
            y = y0 + (k + 0.5) * (y1 - y0) / n
            a0, a1 = at(f if side < 0 else w - f, y - 0.024 * s, 0.014), at(f if side < 0 else w - f, y + 0.024 * s, -0.014)
            p.quad(a0, U2, a1 - a0, w - 2 * f, np.linalg.norm(a1 - a0), rough=0.55, grime=0.5)
            s == 1 and p.quad(
                at(w - f if side < 0 else f, y - 0.024, -0.014), -U2, unit(Y * 0.048 + W * 0.028), w - 2 * f, 0.056, rough=0.55, grime=0.8
            )
            k < n - 1 and p.quad(a1, U2, unit(W * 0.028 + Y * gap), w - 2 * f, float(np.hypot(0.028, gap)), rough=0.9, grime=1)


BLINDS = ["#8f836a", "#57302a", "#4c534b", "#5d5447"]  # as the caretaker found them on offer, one decade after the other


def window(w, h, state, d=0.2):
    def b(p):
        kind, _, v = state.partition(":")
        v, _, ink = v.partition(":")
        far = kind.endswith("~")
        kind = kind.rstrip("~")
        pitch = 0.13 if far else 0.052
        if kind == "shut":
            glass(p, w, h, d)
        elif kind == "roll":  # tapparella: v is how far down it is
            glass(p, w, h, d, own=0)
            v = float(v)
            n = int(h * v / 0.045)
            for k in range(n):
                p.quad(
                    (-w / 2 + 0.01, h - (k + 1) * 0.045, -d + 0.10),
                    X,
                    v3(0, 0.045, 0.012 if k % 1 == 0 else 0),
                    w - 0.02,
                    0.044,
                    rough=0.5,
                    grime=0.25 + 0.3 * (k % 2),
                )
            if n:
                p.box((0, h - n * 0.045 - 0.02, -d + 0.105), (w - 0.02, 0.04, 0.02), rough=0.5)
        elif kind == "grid":  # iron frame in tall panes
            glass(p, w, h, d, cw=0.045, bars=max(1, int(h / 0.75)), frame=(1, 1, 1, 0.5), own=1, two=False)
            for x in (-w / 6, w / 6):
                p.box((x, h / 2, -d + 0.035), (0.045, h, 0.06), rough=0.45)
            p.box((0, h * 0.68, -d + 0.04), (w, 0.09, 0.08), rough=0.45)
            v = float(v or 0)
            n = int(h * v / 0.055)
            cloth = col(BLINDS[int(ink or 0)])
            for k in range(n):
                p.quad(
                    (-w / 2 + 0.02, h - (k + 1) * 0.055, -d + 0.085),
                    X,
                    v3(0, 0.055, 0.014),
                    w - 0.04,
                    0.054,
                    tint=cloth,
                    own=0,
                    rough=0.55,
                    grime=0.3 + 0.25 * (k % 2),
                )
            if n:
                p.box((0, h - n * 0.055 - 0.02, -d + 0.09), (w - 0.04, 0.05, 0.02), tint=cloth, own=0, rough=0.55)
        else:
            glass(p, w, h, d)
        if kind == "shut":
            l, r = (float(q) for q in v.split(","))
            hw = w / 2 + 0.005
            leaf(p, -hw, hw - 0.004, h - 0.02, 0.02, l, -1, pitch)
            leaf(p, hw, hw - 0.004, h - 0.02, 0.02, r, 1, pitch)
            for sx in (-1, 1):
                p.box((sx * (hw + 0.02), h * 0.2, 0.02), (0.05, 0.03, 0.03), tint=col("#3a3834"), own=0)
                p.box((sx * (hw + 0.02), h * 0.8, 0.02), (0.05, 0.03, 0.03), tint=col("#3a3834"), own=0)
        if kind == "bars":
            for x in np.arange(-w / 2 + 0.06, w / 2 - 0.03, 0.115):
                p.box((x, h / 2, -0.05), (0.014, h, 0.014), rough=0.6, metal=0.0, faces="lrf")
            for y in (h * 0.12, h * 0.5, h * 0.88):
                p.box((0, y, -0.045), (w, 0.03, 0.008), rough=0.6)
            if v:  # whoever lives at the height of the street lets the roller down at dusk: laths of wood, a chink of light between two of them where the cord has given way
                for k in range(int(h / 0.048)):
                    slip = 0.006 * (k % 9 == 4)
                    p.quad(
                        (-w / 2 + 0.01, h - (k + 1) * 0.048 - slip, -d + 0.10),
                        X,
                        v3(0, 0.048, 0.013),
                        w - 0.02,
                        0.046,
                        tint=np.array(col("#6d5a41")) * (0.86 + 0.14 * ((k * 7) % 5) / 4),
                        own=0,
                        rough=0.62,
                        grime=0.25 + 0.3 * (k % 2),
                    )

    l, r = (float(q) if q else 0 for q in (state.partition(":")[2] + ",0").split(",")[:2]) if state.startswith("shut") else (0, 0)
    return reach(-w / 2 - (w / 2 + 0.06 if l > 1.2 else 0.06), w / 2 + (w / 2 + 0.06 if r > 1.2 else 0.06), 0, h, "trim")(
        b
    )  # an open leaf lies on the wall beside the window


def surround(w, h, kind):
    """Stucco and stone around an opening. The instance colour is the colour of the stone."""

    def b(p):
        t, z = 0.17, 0.025
        T = dict(rough=0.85, grime=0.55, mat="stone")
        if kind == "thin":
            for x in (-1, 1):
                p.box((x * (w / 2 + 0.05), h / 2, z), (0.1, h + 0.2, 0.09), faces="lrfu", **T)
            for y in (-0.05, h + 0.05):
                p.box((0, y, z), (w, 0.1, 0.09), faces="udf", **T)
            return
        if kind in ("portal", "shop"):
            t = 0.30 if kind == "portal" else 0.22
        for x in (-1, 1):
            p.box((x * (w / 2 + t / 2), h / 2, z), (t, h, 0.07), faces="lrf", **T)
            p.box((x * (w / 2 + t * 0.72), h / 2, z + 0.02), (t * 0.3, h, 0.07), faces="lrf", **T)
            if kind == "portal":
                p.box((x * (w / 2 + t / 2), 0.3, z + 0.03), (t + 0.06, 0.6, 0.12), faces="lrfu", **T)
                p.box((x * (w / 2 + t / 2), h - 0.02, z + 0.03), (t + 0.08, 0.14, 0.14), faces="lrfud", **T)
        p.box((0, h + t / 2, z), (w + 2 * t, t, 0.07), faces="lrfud", **T)
        p.box((0, h + t * 0.72, z + 0.02), (w + 2 * t, t * 0.3, 0.07), faces="lrfud", **T)
        if kind in ("flat", "hood", "ped"):
            p.box((0, -0.05, 0.06), (w + 0.5, 0.09, 0.2), faces="lrfud", **T)
            [p.box((x * (w / 2 + 0.05), -0.17, 0.04), (0.12, 0.16, 0.1), faces="lrfd", **T) for x in (-1, 1)]
        if kind == "flat":
            p.box((0, h + t + 0.035, 0.06), (w + 2 * t + 0.1, 0.07, 0.16), faces="lrfud", **T)
            return
        if kind in ("hood", "ped", "portal", "shop"):
            y = h + t + (0.16 if kind != "shop" else 0.03)
            W = w + 2 * t + 0.16
            p.box((0, y - 0.08, 0.02), (w + 2 * t, 0.16, 0.05), faces="f", **T)
            p.box((0, y + 0.03, 0.09), (W - 0.06, 0.06, 0.22), faces="lrfud", **T)
            p.box((0, y + 0.09, 0.12), (W, 0.07, 0.28), faces="lrfud", **T)
            if kind != "shop":
                [p.box((x * (w / 2 + t / 2), y - 0.12, 0.08), (0.13, 0.26, 0.16), faces="lrfd", **T) for x in (-1, 1)]
            if kind == "ped":
                a = np.arctan2(0.42, W / 2)
                L = np.hypot(0.42, W / 2)
                for x in (-1, 1):
                    U = v3(np.cos(a), -x * np.sin(a), 0)
                    V = v3(x * np.sin(a), np.cos(a), 0)
                    p.box((x * W / 4, y + 0.12 + 0.21, 0.12), (L + 0.03, 0.09, 0.28), faces="lrfud", rot=(U, V, Z), **T)
                p.b.add(
                    p.n,
                    "stone",
                    [v3(-W / 2 + 0.1, y + 0.12, 0.04), v3(W / 2 - 0.1, y + 0.12, 0.04), v3(0, y + 0.5, 0.04)],
                    Z,
                    [(0, 1, 2)],
                    (0, 0),
                    (0.9, 0.9, 0.9, 0.5),
                    (0.85, 0, 1, 0.6),
                )

    t = {"thin": 0.10, "portal": 0.38, "shop": 0.30}.get(kind, 0.25)
    return reach(-w / 2 - t, w / 2 + t, -0.25 if kind in ("flat", "hood", "ped") else 0, h + t + (0.5 if kind == "ped" else 0.2), "trim")(b)


def lantern():
    """The iron arm and glass box that light the narrow streets, five metres up on the wall."""

    @reach(-0.05, 0.05, -0.1, 0.4)
    def b(p):
        T = dict(tint=col("#23221f"), own=0, rough=0.6, grime=0.3)
        a = np.linspace(0, 1, 7)
        p.tube(np.stack([0 * a, 0.25 + 0.28 * np.sin(a * 1.57), a * 0.72], 1), 0.016, 5, **T)
        p.tube([(0, -0.05, 0.02), (0, 0.20, 0.34), (0, 0.46, 0.60)], 0.011, 4, **T)
        p.box((0, 0.15, 0.015), (0.09, 0.5, 0.03), **T)
        p.lathe([(0.19, 0.30), (0.20, 0.33), (0.10, 0.43), (0.03, 0.50), (0.0, 0.52)], 6, c=(0, 0, 0.72), **T)
        p.lathe([(0.0, -0.13), (0.05, -0.12), (0.10, -0.08), (0.11, -0.06)], 6, c=(0, 0, 0.72), **T)
        for k in range(6):
            t0, t1 = k * np.pi / 3, (k + 1) * np.pi / 3
            A, B, C, D = (
                v3(np.cos(t) * r, y, 0.72 + np.sin(t) * r)
                for t, r, y in ((t0, 0.105, -0.06), (t1, 0.105, -0.06), (t1, 0.185, 0.30), (t0, 0.185, 0.30))
            )
            n = unit(np.cross(D - A, B - A))
            p.b.add(
                p.n,
                "glass",
                [A, B, C, D],
                n,
                [(0, 2, 1), (0, 3, 2)],
                [(0, 1.3), (0.1, 1.3), (0.1, 1.6), (0, 1.6)],
                (1, 1, 1, 0.5),
                (0.06, 0, 0, 0),
            )
            p.tube([A, D], 0.007, 4, **T)

    return b


def uplight(p):
    """The lamp in the ground that washes a monument: a cast box on a bracket, its glass leaning back towards the wall. Its back looks at +z."""
    T = dict(tint=col("#2a2b2a"), own=0, rough=0.55, grime=0.6)
    a = np.radians(38)
    up, back = v3(0, np.cos(a), -np.sin(a)), v3(0, np.sin(a), np.cos(a))
    c = v3(0, 0.165, 0)
    p.box(c, (0.36, 0.13, 0.22), rot=(v3(1, 0, 0), up, back), bevel=0.012, **T)
    p.box((0, 0.03, 0.02), (0.30, 0.06, 0.16), **T)
    for x in (-0.19, 0.19):
        p.box((x, 0.11, 0.0), (0.012, 0.20, 0.05), **T)
    for k in range(5):
        p.box(
            c - up * 0.075 + v3(-0.14 + 0.07 * k, 0, 0) + back * 0.02, (0.008, 0.03, 0.18), rot=(v3(1, 0, 0), up, back), faces="lrdfb", **T
        )
    q = c + up * 0.067
    p.b.add(
        p.n,
        "glass",
        [
            q - v3(0.155, 0, 0) + back * 0.088,
            q + v3(0.155, 0, 0) + back * 0.088,
            q + v3(0.155, 0, 0) - back * 0.088,
            q - v3(0.155, 0, 0) - back * 0.088,
        ],
        up,
        [(0, 1, 2), (0, 2, 3)],
        [(0, 1.3), (0.1, 1.3), (0.1, 1.6), (0, 1.6)],
        (1, 1, 1, 0.5),
        (0.06, 0, 0, 0),
    )


def ashlar(w, h):
    """The frame of a street door in real blocks: joints of four millimetres, worn edges, a sill hollowed by a century of shoes."""

    @reach(-w / 2 - 0.39, w / 2 + 0.39, 0, h + 0.7, "trim")
    def b(p):
        rng = np.random.default_rng(12)
        T = dict(rough=0.86, grime=0.55, mat="stone")
        t = 0.32
        tone = lambda: (*np.full(3, rng.uniform(0.86, 1.05)), rng.random())
        dark = dict(tint=(0.35, 0.33, 0.30), rough=0.95, grime=0.9, mat="stone")
        for x in (-1, 1):
            c = x * (w / 2 + t / 2)
            p.box((c, h / 2, 0.015), (t - 0.02, h, 0.07), faces="lrf", **dark)
            y = 0.0
            for k, q in enumerate((0.62, 0.46, 0.40, 0.46, 0.40, 0.46, h - 2.8)):
                base = k == 0
                wide = t + (0.07 if base else 0.035 * (k % 2))
                p.box(
                    (x * (w / 2 + wide / 2), y + q / 2, 0.045 if base else 0.03),
                    (wide, q - 0.005, 0.17 if base else 0.12),
                    tint=tone(),
                    bevel=0.014,
                    faces="lrfud",
                    **T,
                )
                y += q
            p.box((x * (w / 2 + t / 2 + 0.02), h + 0.05, 0.05), (t + 0.10, 0.10, 0.18), tint=tone(), bevel=0.014, faces="lrfud", **T)
        n = 5
        W = w + 2 * t
        for k in range(n):
            x = (k + 0.5) / n - 0.5
            mid = k == n // 2
            p.box(
                (x * W, h + 0.10 + t / 2, 0.06 if mid else 0.03),
                (W / n - 0.005, t + (0.06 if mid else 0), 0.18 if mid else 0.12),
                tint=tone(),
                bevel=0.014,
                faces="lrfud",
                **T,
            )
        p.box((0, h + 0.10 + t / 2, 0.015), (W - 0.02, t, 0.06), faces="f", **dark)
        y = h + 0.10 + t
        for d, q, z in ((0.06, 0.06, 0.20), (0.12, 0.08, 0.28), (0.16, 0.05, 0.33)):
            p.box((0, y + q / 2, z / 2 - 0.02), (W + d, q, z), bevel=0.012, faces="lrfud", **T)
            y += q
        # the sill: hollow in the middle, where everybody steps
        U, V = np.linspace(-1.05, 1.05, 15), np.linspace(-0.38, 0.38, 7)
        P = [
            v3(u, 0.08 - 0.012 * np.exp(-((u / 0.5) ** 2)) * (1 + 1.1 * (v > -0.05)) - (0.012 if abs(v) > 0.37 else 0), v)
            for v in V
            for u in U
        ]
        m = len(U)
        F = [
            q
            for j in range(len(V) - 1)
            for i in range(m - 1)
            for q in ((j * m + i, (j + 1) * m + i, (j + 1) * m + i + 1), (j * m + i, (j + 1) * m + i + 1, j * m + i + 1))
        ]
        N = [unit(v3(-0.05 * q[0] * np.exp(-((q[0] / 0.5) ** 2)), 1, 0.5 if q[2] > 0.36 else 0)) for q in P]
        p.b.add(p.n, "stone", P, N, F, [(q[0], q[2]) for q in P], (0.92, 0.90, 0.86, 0.6), (0.55, 0, 1, 0.5))
        p.box((0, -0.184, 0), (2.1, 0.5, 0.76), faces="lrf", **T)

    return b


def knobs(p):
    """Brass the size of a fist, polished by every hand that has pulled the door shut."""
    for sx in (-1, 1):
        q = dict(c=(0, 0, 0), tint=col("#d2ab58"), rough=0.16, metal=1, own=0, grime=0.1)
        a = np.linspace(0, np.pi, 9)
        prof = [(0.05, -0.10), (0.05, -0.092), (0.022, -0.085), (0.02, -0.05)] + [
            (max(0.001, np.sin(t) * 0.047), -np.cos(t) * 0.047) for t in a[1:]
        ]
        n = 16
        prof = np.array(prof)
        d = np.gradient(prof, axis=0)
        k = len(prof)
        Pp, Nn, F = [], [], []
        for j in range(n + 1):
            t = 2 * np.pi * j / n
            o = v3(np.cos(t), np.sin(t), 0)
            for (r, z), (dr, dz) in zip(prof, d):
                Pp.append(v3(sx * 0.13, 1.12, 0.02) + o * r + v3(0, 0, z))
                Nn.append(unit(o * dz - v3(0, 0, 1) * dr))
            if j:
                b = (j - 1) * k
                F += [f for i in range(k - 1) for f in ((b + i, b + k + i + 1, b + i + 1), (b + i, b + k + i, b + k + i + 1))]
        p.b.add(p.n, "prop", Pp, Nn, F, (0, 0), (*q["tint"][:3], 0.5), (0.24, 0.3, 0, 0.1))


def portone(w, h):
    """The street door of a Roman block: two leaves of old wood, a glazed fanlight with iron bars, brass worn by hands."""

    def b(p):
        z = -0.2
        hd = h - 0.72
        T = dict(rough=0.91, grime=0.55)
        for sx in (-1, 1):
            p.box((sx * w / 4, hd / 2, z), (w / 2 - 0.008, hd, 0.07), **T)
            for y0, y1 in ((0.10, 0.62), (0.72, 1.62), (1.72, hd - 0.1)):
                p.box((sx * w / 4, (y0 + y1) / 2, z + 0.045), (w / 2 - 0.22, y1 - y0, 0.04), bevel=0.016, **T)
                p.box((sx * w / 4, (y0 + y1) / 2, z + 0.07), (w / 2 - 0.40, y1 - y0 - 0.18, 0.03), bevel=0.012, **T)
            p.lathe(
                [(0, 0), (0.035, 0.0), (0.045, 0.02), (0.02, 0.04), (0, 0.045)],
                12,
                c=(sx * 0.13, 1.12, z + 0.10),
                tint=col("#a8843f"),
                rough=0.28,
                metal=1,
                own=0,
            )
            a = np.linspace(0, 2 * np.pi, 13)
            p.tube(
                np.stack([sx * 0.13 + np.cos(a) * 0.05, 1.05 + np.sin(a) * 0.05, 0 * a + z + 0.115], 1),
                0.009,
                5,
                tint=col("#a8843f"),
                rough=0.28,
                metal=1,
                own=0,
            )
        p.box((0, hd / 2, z + 0.045), (0.07, hd, 0.05), **T)
        p.box((0, hd + 0.05, z + 0.02), (w, 0.12, 0.12), **T)
        p.quad((-w / 2, hd + 0.1, z - 0.01), X, Y, w, h - hd - 0.1, mat="glass", rough=0.06)
        for x in np.arange(-w / 2 + 0.12, w / 2, 0.16):
            p.box((x, hd + 0.1 + (h - hd - 0.1) / 2, z + 0.04), (0.018, h - hd - 0.1, 0.018), tint=col("#2d2c2a"), own=0, faces="lrf")
        p.box((0, h - 0.02, z + 0.03), (w, 0.05, 0.08), **T)

    return b


def shop(w, h, state):
    """A shop on the street: roller shutter down, half way, or the window behind it."""

    def b(p):
        z = -0.26
        y0 = {"shut": 0, "half": h * 0.52, "open": h - 0.42}[state]
        r = 0.078
        n = int((h - 0.34 - y0) / r)
        Q, Nn, F = [], [], []
        xs = np.array((-0.5, -0.17, 0.2, 0.5)) * (w - 0.06)
        c = len(xs)
        for k in range(n + 1):
            y = h - 0.34 - k * r
            for q in range(4):
                a = q / 4
                Q += [v3(x, y - a * r, z + 0.016 * np.sin(a * 2 * np.pi)) for x in xs]
                m = unit(v3(0, 0.016 * 2 * np.pi / r * np.cos(a * 2 * np.pi), 1))
                Nn += [m] * c
        m = (4 * n + 1) * c
        F = [t for i in range(4 * n) for j in range(c - 1) for o in [i * c + j] for t in ((o, o + c, o + c + 1), (o, o + c + 1, o + 1))]
        # nobody washes a shutter: mud thrown up from the street at the foot, black where the hands and the rain come down, one side worse than the other
        T = np.array(
            [
                (*[1 - 0.42 * np.clip(1 - q[1] / 0.95, 0, 1) ** 1.5 - 0.20 * d - 0.10 * np.clip((q[1] - h + 0.9) / 0.6, 0, 1)] * 3, 0.5)
                for i, q in enumerate(Q[:m])
                for d in [(0.15, 1, 0.2, 0.7)[i % c]]
            ]
        )
        T[:, 2] *= 0.955
        T[:, 1] *= 0.985
        if n > 0:
            p.b.add(p.n, "prop", Q[:m], Nn[:m], F, [(q[0], q[1]) for q in Q[:m]], T, (0.5, 0.35, 1, 0.75))
            p.box((0, y0 + 0.04, z + 0.01), (w - 0.06, 0.09, 0.05), rough=0.5, metal=0.3, grime=0.8, faces="fdu")
        for x in (-1, 1):
            p.box((x * (w / 2 - 0.02), h / 2, z + 0.02), (0.05, h, 0.07), rough=0.5, metal=0.3, faces="lrf")
        p.box((0, h - 0.18, z + 0.04), (w, 0.36, 0.1), rough=0.6, tint=(0.6, 0.6, 0.6), faces="fd")
        if state != "shut":
            zz = z - 0.06
            F2 = dict(tint=col("#4a4238"), own=0, rough=0.45)
            p.quad((-w / 2, 0.55, zz), X, Y, w, h - 0.9, mat="glass", rough=0.05)
            p.box((-w * 0.22, 0.27, zz + 0.02), (w * 0.56, 0.54, 0.06), **F2)
            for x in (-w / 2 + 0.04, w * 0.06, w * 0.5 - 0.04, w * 0.06 + 0.04):
                p.box((x, h / 2 - 0.1, zz + 0.02), (0.07, h - 0.3, 0.07), **F2)
            p.quad((w * 0.06, 0.02, zz), X, Y, w * 0.44, 0.6, mat="glass", rough=0.05)
            p.box((w * 0.28, 1.05, zz + 0.05), (0.35, 0.04, 0.04), tint=col("#b9b5aa"), metal=1, rough=0.3, own=0)

    return b


@reach(-0.36, 0.36, 0, 0.36, "trim")
def cellar(p):
    p.quad((-0.35, 0, -0.16), X, Y, 0.7, 0.36, tint=(0.05, 0.05, 0.05, 0.5), rough=0.95, own=0)
    for x in np.arange(-0.28, 0.33, 0.11):
        p.box((x, 0.18, -0.04), (0.016, 0.36, 0.016), faces="lrf", grime=0.9)
    p.box((0, 0.18, -0.035), (0.7, 0.02, 0.01), faces="fud", grime=0.9)


def cellar_back(o, u, y):
    """The dark behind the grate belongs to the house, not to the grate: seventy metres away the grate is no longer drawn, and a hole without a back is a white dot at the foot of the wall."""
    o.S.bag.quad(o.ch, "plaster", o.at(u - 0.37, y - 0.02, -0.20), o.U, UP, 0.74, 0.40, tint=(0.17, 0.165, 0.16, 0.6), dens=3)


def modillion(p):
    p.box((0, -0.05, 0.22), (0.17, 0.16, 0.42), rough=0.85, grime=0.6, faces="lrfd", mat="stone")
    p.box((0, 0.05, 0.27), (0.22, 0.05, 0.5), rough=0.85, grime=0.6, faces="lrfd", mat="stone")


def bracket(p):
    p.box((0, -0.07, 0.30), (0.15, 0.14, 0.6), rough=0.85, grime=0.7, faces="lrfd", mat="stone")
    p.box((0, -0.21, 0.17), (0.13, 0.16, 0.34), rough=0.85, grime=0.7, faces="lrfd", mat="stone")
    p.box((0, -0.34, 0.08), (0.11, 0.12, 0.16), rough=0.85, grime=0.7, faces="lrfd", mat="stone")


def awning(p):
    w, d, dr = 3.1, 1.75, 0.95
    n = 7
    P, N, F, uv = [], [], [], []
    for i in range(n):
        x = -w / 2 + w * i / (n - 1)
        for y, z in ((0, 0.05), (-dr * 0.55 - 0.025 * np.sin(i * 1.7), d * 0.55), (-dr, d), (-dr - 0.2 - 0.02 * (i % 2), d + 0.01)):
            P.append(v3(x, y, z))
            N.append(unit(v3(0, d, dr)) if z < d else Z)
            uv.append((x, z))
        if i:
            b = (i - 1) * 4
            F += [t for q in range(3) for t in ((b + q, b + q + 1, b + q + 5), (b + q, b + q + 5, b + q + 4))]
    for sg in (1, -1):
        p.b.add(p.n, "prop", P, [m * sg for m in N], F if sg > 0 else [f[::-1] for f in F], uv, (1, 1, 1, 0.5), (0.95, 0, 1, 0.55))
    for x in (-w / 2, w / 2):
        p.tube([(x, -0.5, 0.04), (x, -dr, d)], 0.012, 4, tint=col("#c9c6bd"), own=0)
    p.tube([(-w / 2, -dr, d), (w / 2, -dr, d)], 0.02, 5, tint=col("#c9c6bd"), own=0)
    p.box((0, 0.03, 0.06), (w + 0.05, 0.12, 0.12), tint=col("#c9c6bd"), own=0, faces="lrfud")


def sheet(p):
    """A metre of the fence round a building site: ribbed steel, painted once."""
    Q, N = [], []
    prof = [(0, 0), (0.05, 0), (0.075, 0.03), (0.125, 0.03), (0.15, 0), (0.2, 0)]
    for k in range(5):
        for x, z in prof[:-1] if k < 4 else prof:
            Q += [v3(k * 0.2 + x - 0.5, 0, z), v3(k * 0.2 + x - 0.5, 1, z)]
    for i in range(len(Q) // 2):
        a, b = Q[max(0, 2 * i - 2)], Q[min(len(Q) - 2, 2 * i + 2)]
        t = unit(b - a)
        m = v3(-t[2], 0, t[0])
        N += [m, m]
    F = [t for i in range(len(Q) // 2 - 1) for t in ((2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1))]
    for sg in (1, -1):
        p.b.add(
            p.n,
            "prop",
            Q,
            [m * sg for m in N],
            F if sg > 0 else [f[::-1] for f in F],
            [(q[0], q[1] * 2.4) for q in Q],
            (1, 1, 1, 0.5),
            (0.55, 0.15, 1, 0.8),
        )


def sill(w):
    return lambda p: p.box(
        (0, -0.02, 0.0), (w + 0.16, 0.045, 0.24), rough=0.75, bevel=0.008, faces="udlrf", grime=0.6, tint=(1, 1, 1), mat="stone"
    )


def ledge(w):
    """A sill cut out of one slab, a hand out of the wall."""
    return lambda p: p.box((0, -0.045, -0.10), (w + 0.26, 0.11, 0.58), rough=0.8, faces="udlrf", grime=0.7, tint=(1, 1, 1), mat="stone")


def door(w, h, style, d=0.2):
    def b(p):
        z = -d + 0.04
        if style == "wood":
            for sx in (-1, 1):
                p.box((sx * w / 4, h / 2, z), (w / 2 - 0.006, h, 0.05), rough=0.5)
                for y0, y1 in ((0.12, 0.42), (0.47, h * 0.66), (h * 0.69, h - 0.1)):
                    p.box((sx * w / 4, (y0 + y1) / 2, z + 0.03), (w / 2 - 0.2, y1 - y0, 0.025), rough=0.45, bevel=0.012, grime=0.5)
            p.box((0.05, 1.02, z + 0.06), (0.035, 0.035, 0.05), tint=col("#b08d4a"), rough=0.3, metal=1, own=0, bevel=0.01)
            p.box((-0.05, 1.02, z + 0.06), (0.035, 0.035, 0.05), tint=col("#b08d4a"), rough=0.3, metal=1, own=0, bevel=0.01)
        elif (
            style == "hall"
        ):  # two leaves of iron and clear glass, a pane over them; the hall behind is drawn by the pane itself (`hall_` in street/wall.ts)
            F = dict(tint=(1, 1, 1, 0.5), own=1, rough=0.5)
            hd = min(h - 0.62, 2.55)
            for x in (-w / 2 + 0.05, w / 2 - 0.05):
                p.box((x, h / 2, z), (0.10, h, 0.09), faces="lrf", **F)
            for y in (h - 0.05, hd + 0.05):
                p.box((0, y, z), (w - 0.2, 0.10, 0.09), faces="udf", **F)
            for sx in (-1, 1):
                lw = w / 2 - 0.10
                for x in (0.045, lw - 0.04):
                    p.box((sx * x, hd / 2, z + 0.01), (0.075, hd, 0.06), faces="lrf", **F)
                for y, t in ((0.16, 0.32), (hd - 0.04, 0.08), (1.02, 0.05)):
                    p.box((sx * lw / 2, y, z + 0.01), (lw - 0.1, t, 0.055), faces="udf", **F)
                p.tube([(sx * 0.14, 0.80, z + 0.10), (sx * 0.14, 1.55, z + 0.10)], 0.014, 4, tint=col("#b08d4a"), rough=0.3, metal=1, own=0)
                [
                    p.box((sx * 0.14, y, z + 0.07), (0.02, 0.02, 0.07), faces="ud", tint=col("#b08d4a"), rough=0.3, metal=1, own=0)
                    for y in (0.84, 1.51)
                ]
            for x in (-w / 6, w / 6):
                p.box((x, (h + hd) / 2, z), (0.035, h - hd - 0.1, 0.05), faces="lrf", **F)
            p.quad((-w / 2 + 0.08, 0.02, z + 0.004), X, Y, w - 0.16, h - 0.06, mat="glass", rough=0.04, uv0=(-w / 2 + 0.08, 0.02))
        elif style == "glass":  # iron and frosted glass, as in any landing of the fifties
            glass(p, w, h, d, cw=0.08, bars=2, frame=(1, 1, 1, 0.5), own=1)
            p.box((0, 0.2, z), (w, 0.4, 0.05), rough=0.5)
            for k in range(5):
                x = (k - 2) * w / 5.4
                p.box((x, h / 2 + 0.2, z + 0.05), (0.014, h - 0.5, 0.014), rough=0.5, faces="lrf")
        p.box((0, 0.01, -0.04), (w, 0.03, 0.3), tint=col("#b7b0a2"), rough=0.7, own=0, bevel=0.006)

    return b


# ---- on the street ----
GRIME = 0.2  # iron under paint: more than this and all of it turns the colour of rust, not the patches where water stands


def gate(w, h, style):
    def b(p):
        for sx in (-1, 1):
            p.box((sx * (w / 2 - 0.02), h / 2, 0), (0.04, h, 0.04), rough=0.55, grime=GRIME, faces="lrfbu")
        if w > 1.6:
            p.box((0, h / 2, 0), (0.07, h, 0.04), rough=0.55, grime=GRIME, faces="lrfbu")
        for y in (0.1, h * 0.45, h - 0.06):
            p.box((0, y, 0), (w, 0.04, 0.025), rough=0.55, grime=GRIME, faces="udfb")
        if style == "sheet":
            p.box((0, h * 0.275, -0.005), (w - 0.04, h * 0.35, 0.006), rough=0.6, faces="fb")
        if style == "full":
            p.box((0, h * 0.5, -0.005), (w - 0.04, h * 0.9, 0.006), rough=0.6, faces="fb")
        for x in np.arange(-w / 2 + 0.11, w / 2 - 0.05, 0.115):
            p.box((x, h * 0.51 + 0.045, 0), (0.014, h * 1.02 - 0.09, 0.014), rough=0.55, grime=GRIME, faces="lrfb")
            p.b.add(
                p.n,
                "prop",
                [v3(x - 0.012, h * 1.02, 0), v3(x + 0.012, h * 1.02, 0), v3(x, h * 1.07, 0)],
                Z,
                [(0, 1, 2), (0, 2, 1)],
                (0, 0),
                (1, 1, 1, 0.5),
                (0.55, 0, 1, GRIME),
            )

    return b


def rail(w, h, step=0.115, top=0.03):
    """Straight iron railing from x = 0 to w."""

    def b(p):
        for y in (0.05, h - 0.02):
            p.box((w / 2, y, 0), (w, top, 0.022), rough=0.55, grime=GRIME, faces="udfb")
        for x in np.arange(step / 2, w, step):
            p.box((x, h / 2 + 0.02, 0), (0.013, h - 0.04, 0.013), rough=0.55, grime=GRIME, faces="lrfb")
        p.box((0, h / 2, 0), (0.035, h + 0.06, 0.035), rough=0.55, grime=GRIME, faces="lrfbu")

    return b


def flat(p, pts, z, tint, rough=0.5):
    """A cut plate that looks at +z: `pts` turn anticlockwise."""
    c = np.mean(pts, 0)
    n = len(pts)
    p.b.add(
        p.n,
        "prop",
        [v3(*c, z)] + [v3(x, y, z) for x, y in pts],
        Z,
        [(0, i + 1, (i + 1) % n + 1) for i in range(n)],
        (0, 0),
        tint if len(tint) == 4 else (*tint, 0.5),
        (rough, 0, 0, 0.45),
    )


def plate(p, pts, z, tint):
    """Its front, a back of bare steel and an edge as thick as a coin."""
    flat(p, pts, z, tint)
    c = np.mean(pts, 0)
    n = len(pts)
    p.b.add(
        p.n,
        "prop",
        [v3(*c, z - 0.004)] + [v3(x, y, z - 0.004) for x, y in pts],
        -Z,
        [(0, (i + 1) % n + 1, i + 1) for i in range(n)],
        (0, 0),
        (0.30, 0.31, 0.32, 0.5),
        (0.55, 0.4, 0, 0.6),
    )


def ring_(r, n=24, c=(0, 0)):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return [(c[0] + np.cos(t) * r, c[1] + np.sin(t) * r) for t in a]


def triangle(r, y, soft=0.16):
    """A triangle with its corners cut round, point up."""
    V = [np.array((np.cos(t), np.sin(t))) * r for t in (np.pi / 2, np.pi / 2 + 2.0944, np.pi / 2 + 4.1888)]
    out = []
    for i in range(3):
        a, b, c = V[i - 1], V[i], V[(i + 1) % 3]
        p0, p1 = b + (a - b) * soft, b + (c - b) * soft
        out += [tuple((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1 + (0, y)) for t in (0, 0.35, 0.65, 1)]
    return out


STEEL = dict(tint=(0.34, 0.35, 0.35), own=0, rough=0.5, metal=0.5, grime=0.6)


def sign_school(p):
    """Children ahead, and thirty an hour. The sun of ten summers has eaten the red."""
    p.tube([(0, 0, 0), (0, 3.05, 0)], 0.03, 8, **STEEL)
    red, white, black = (0.50, 0.06, 0.05), (0.70, 0.69, 0.65), (0.05, 0.05, 0.05)
    y = 2.72
    plate(p, triangle(0.46, y - 0.06), 0.040, red)
    flat(p, triangle(0.335, y - 0.06), 0.048, white)
    for x, k, lean in ((-0.055, 1.0, 0.02), (0.07, 0.82, 0.03)):  # a big one and a small one, hand in hand, running
        b = y - 0.20
        g = lambda q: [(x + a * k, b + c * k) for a, c in q]
        flat(p, ring_(0.026 * k, 10, (x + lean, b + 0.235 * k)), 0.056, black)
        flat(p, g([(-0.035, 0.09), (0.030, 0.08), (0.045, 0.20), (-0.010, 0.205)]), 0.056, black)
        flat(p, g([(-0.03, 0.095), (-0.065, 0.005), (-0.045, 0.0), (0, 0.09)]), 0.056, black)
        flat(p, g([(0.005, 0.09), (0.045, 0.0), (0.065, 0.008), (0.030, 0.095)]), 0.056, black)
    flat(p, [(-0.04, y - 0.06), (0.05, y - 0.085), (0.05, y - 0.065), (-0.04, y - 0.04)], 0.057, black)
    c = (0, 1.98)
    plate(p, ring_(0.30, 28, c), 0.040, red)
    flat(p, ring_(0.225, 28, c), 0.048, white)
    stroke = lambda l, w=0.034: [
        flat(p, [tuple(np.array(a) + m * s_ + c) for a, s_ in ((A, -1), (B, -1), (B, 1), (A, 1))], 0.056, black)
        for A, B in zip(l, l[1:])
        for m in [np.array([-(B[1] - A[1]), B[0] - A[0]]) / np.hypot(B[0] - A[0], B[1] - A[1]) * w / 2]
    ]
    stroke([(-0.135, 0.085), (-0.045, 0.085), (-0.045, 0.0), (-0.105, 0.0)])
    stroke([(-0.045, 0.017), (-0.045, -0.085), (-0.135, -0.085)])
    stroke([(0.035, -0.102), (0.035, 0.102)])
    stroke([(0.125, 0.102), (0.125, -0.102)])
    stroke([(0.035, 0.085), (0.125, 0.085)])
    stroke([(0.035, -0.085), (0.125, -0.085)])
    for h in (1.88, 2.08, 2.55, 2.78):
        p.box((0, h, 0.012), (0.10, 0.03, 0.05), **STEEL)


def bus_stop(p):
    """A pole, a panel with the lines nobody waits for in vain, a timetable under plastic. No company's name on it."""
    p.tube([(0, 0, 0), (0, 2.95, 0)], 0.036, 8, **STEEL)
    box = lambda x, y, w, h, z, t: flat(
        p, [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)], z, t
    )
    plate(p, [(-0.26, 2.08), (0.26, 2.08), (0.26, 2.90), (-0.26, 2.90)], 0.045, (0.60, 0.59, 0.55))
    box(0, 2.80, 0.52, 0.20, 0.053, (0.42, 0.28, 0.05))
    box(0, 2.805, 0.30, 0.035, 0.060, (0.06, 0.06, 0.06))
    box(0, 2.765, 0.20, 0.018, 0.060, (0.06, 0.06, 0.06))
    for i in range(3):
        y = 2.60 - i * 0.15
        box(-0.15, y, 0.13, 0.09, 0.060, (0.10, 0.17, 0.30))
        box(0.09, y + 0.018, 0.26 - 0.05 * i, 0.016, 0.060, (0.12, 0.12, 0.12))
        box(0.07, y - 0.018, 0.20 + 0.03 * i, 0.012, 0.060, (0.25, 0.25, 0.24))
    plate(p, [(-0.15, 1.22), (0.15, 1.22), (0.15, 1.68), (-0.15, 1.68)], 0.045, (0.52, 0.51, 0.47))
    [box(0, 1.63 - k * 0.032, 0.24 - 0.03 * (k % 3), 0.008, 0.053, (0.2, 0.2, 0.2)) for k in range(12)]
    for h in (1.3, 1.6, 2.2, 2.75):
        p.box((0, h, 0.014), (0.11, 0.03, 0.055), **STEEL)


POSTS = {"sign_school": sign_school, "bus_stop": bus_stop}


def bag(p):
    """A shopping bag knotted by its handles: it sags on the side it rests on, its folds all run to the knot, and two ears stand up. With a die thrown for every corner it was a white gem."""
    n, m = 22, 12
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    G = np.zeros((m, n, 3))
    for j in range(m):
        t = j / (m - 1)
        r = float(
            np.interp(t, [0, 0.06, 0.22, 0.45, 0.64, 0.76, 0.82, 0.90, 1], [0.055, 0.125, 0.172, 0.160, 0.095, 0.040, 0.026, 0.046, 0.062])
        )
        y = float(
            np.interp(t, [0, 0.06, 0.22, 0.45, 0.64, 0.76, 0.82, 0.90, 1], [0.004, 0.006, 0.050, 0.130, 0.190, 0.212, 0.222, 0.250, 0.285])
        )
        pull = float(np.interp(t, [0, 0.3, 0.7, 1], [0.03, 0.06, 0.30, 0.12]))
        fold = np.sin(a * 7 + 1.1 * np.sin(a * 2) + t * 1.6) * 0.62 + np.sin(a * 11 + 2.1 - t * 2) * 0.38
        ear = 1 + (0.85 * np.cos(2 * a) if t > 0.85 else 0)
        q = r * (1 + pull * fold) * ear
        q = q * (1 + 0.16 * np.cos(a - 0.7) * (1 - t))
        lean = 0.05 * t * t
        G[j] = np.stack(
            [
                np.cos(a) * q + lean,
                y + (0.012 * np.sin(a * 3 + 0.5) * (t > 0.3) + (0.05 * np.abs(np.cos(a)) if t > 0.95 else 0)) * np.ones(n),
                np.sin(a) * q * 0.92,
            ],
            1,
        )
    du = np.roll(G, -1, 1) - np.roll(G, 1, 1)
    dv = np.gradient(G, axis=0)
    N = np.cross(dv, du)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    F = [
        t
        for j in range(1, m)
        for i in range(n)
        for t in (((j - 1) * n + i, j * n + i, j * n + (i + 1) % n), ((j - 1) * n + i, j * n + (i + 1) % n, (j - 1) * n + (i + 1) % n))
    ]
    p.b.add(p.n, "prop", list(G.reshape(-1, 3)), list(N.reshape(-1, 3)), F, (0, 0), (1, 1, 1, 0.5), (0.38, 0, 1, 0.35))


def tyre(p):
    a = np.linspace(0, 2 * np.pi, 11)
    p.lathe([(0.235 + 0.065 * np.cos(t), 0.09 + 0.085 * np.sin(t)) for t in a[::-1]], 18, tint=col("#262523"), rough=0.85, own=0, grime=0.8)


def crate(p):
    for k in range(3):
        for sg in (-1, 1):
            p.box((0, 0.05 + k * 0.1, sg * 0.17), (0.5, 0.07, 0.012), tint=col("#8b6d45"), own=0, rough=0.9, faces="fbud")
            p.box((sg * 0.25, 0.05 + k * 0.1, 0), (0.012, 0.07, 0.34), tint=col("#81643f"), own=0, rough=0.9, faces="lrud")
    p.box((0, 0.01, 0), (0.5, 0.015, 0.34), tint=col("#75593a"), own=0, rough=0.9, faces="ud")


def bottle(p):
    """A beer somebody finished, lying where it rolled: shoulders, neck and lip, thick dark glass (the colour is the piece's own), what the rain has left of the label."""
    L = [
        (0, -0.138),
        (0.024, -0.145),
        (0.033, -0.142),
        (0.0365, -0.134),
        (0.0365, 0.012),
        (0.0352, 0.030),
        (0.0296, 0.058),
        (0.0212, 0.084),
        (0.0163, 0.102),
        (0.0140, 0.127),
        (0.0137, 0.131),
        (0.0166, 0.133),
        (0.0166, 0.142),
        (0.0128, 0.1455),
        (0.0098, 0.1440),
        (0.0088, 0.120),
    ]

    def turn(prof, a0, a1, n, **k):
        prof = np.array(prof, float)
        d = np.gradient(prof, axis=0)
        m, Q, N, F = len(prof), [], [], []
        for j in range(n + 1):
            a = a0 + (a1 - a0) * j / n
            o = v3(0, np.sin(a), np.cos(a))
            for (r, x), (dr, dx) in zip(prof, d):
                Q.append(v3(x, 0.0365, 0) + o * r)
                N.append(unit(o * dx - X * dr))
            if j:
                c = (j - 1) * m
                F += [t for i in range(m - 1) for t in ((c + i, c + i + 1, c + m + i + 1), (c + i, c + m + i + 1, c + m + i))]
        p.b.add(p.n, "prop", Q, N, F, (0, 0), (*k.get("tint", WHITE)[:3], 0.5), (k["rough"], 0, k["own"], k["grime"]))

    turn(L, 0, 2 * np.pi, 12, rough=0.09, own=1, grime=0.25)
    turn([(0.0368, -0.098), (0.0368, -0.018)], 0.35, 4.1, 8, tint=col("#a39678"), rough=0.85, own=0, grime=0.7)
    turn([(0.0370, -0.070), (0.0370, -0.046)], 0.9, 3.3, 6, tint=col("#74302a"), rough=0.85, own=0, grime=0.7)


GLASS = ("#2f5237", "#40291a")  # green or brown, by where it lies: no die is thrown, or everything placed after it would move


def spent(q):
    return GLASS[int(abs(q[0] * 7.3 + q[1] * 3.1)) % 2]


def flagpole(p):
    p.tube([(0, 0, 0), (0, 0.9, 1.5)], 0.022, 6, tint=col("#b9b5a8"), own=0, rough=0.4)
    n = 7
    Q, N = [], []
    for i in range(n):
        t = i / (n - 1)
        x = 0.05 * np.sin(t * 9)
        [
            (
                Q.append(v3(x * (1 - k * 0.3) + 0.04 * k * np.sin(t * 5), 0.9 - (1 - t) * 0.55 - k * 0.72, 1.5 - (1 - t) * 0.9)),
                N.append(unit(v3(1, 0, -np.cos(t * 9) * 0.5))),
            )
            for k in (0, 1)
        ]
    F = [t for i in range(n - 1) for t in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))]
    for sg in (1, -1):
        p.b.add(p.n, "prop", Q, [m * sg for m in N], F if sg > 0 else [f[::-1] for f in F], (0, 0), (1, 1, 1, 0.5), (0.95, 0, 1, 0.3))


def netpost(h):
    def b(p):
        p.tube([(0, -0.1, 0), (0, h + 0.05, 0)], 0.024, 7, rough=0.55, grime=0.6)
        p.lathe([(0.026, h + 0.05), (0.02, h + 0.065), (0, h + 0.07)], 7, rough=0.5)
        for y in (0.06, h * 0.5, h - 0.03):
            p.tube([(0, y, 0.02), (1.2, y, 0.012), (2.4, y, 0.02)], 0.0022, 3, rough=0.4)

    return b


def pipe(l):
    @reach(-0.06, 0.06, 0, l, "pipe")
    def b(p):
        p.tube([(0, 0, 0.07), (0, l, 0.07)], 0.045, 7, rough=0.5)
        for y in (0.3, l - 0.3):
            p.tube([(0, y - 0.02, 0.07), (0, y + 0.02, 0.07)], 0.053, 6, rough=0.5, grime=0.6)
            p.box((0, y, 0.02), (0.02, 0.03, 0.06), rough=0.6)
        p.tube([(0, l - 0.06, 0.07), (0, l, 0.07)], 0.052, 6, rough=0.5)

    return b


@reach(-0.41, 0.53, 0, 0.6)
def aircon(p):
    p.box((0, 0.3, 0.2), (0.82, 0.56, 0.28), tint=col("#dcd8cd"), rough=0.45, own=0, bevel=0.02, faces="udlrf", grime=0.6)
    p.lathe([(0.0, 0.0), (0.23, 0.0), (0.235, 0.012), (0.24, 0)], 18, tint=col("#4a4a47"), own=0) if False else None
    c = v3(-0.12, 0.3, 0.345)
    for r in (0.10, 0.19):  # wire seen from the street: flat, for a third of the triangles of a round one
        a = np.linspace(0, 2 * np.pi, 11)[:-1]
        d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        p.b.add(
            p.n,
            "prop",
            np.vstack([c + d * (r - 0.006), c + d * (r + 0.006)]) + Z * 0.006,
            Z,
            [q for i in range(10) for q in ((i, 10 + i, 10 + (i + 1) % 10), (i, 10 + (i + 1) % 10, (i + 1) % 10))],
            (0, 0),
            col("#8d8b84"),
            (0.8, 0, 0, 0.3),
        )
    a = np.linspace(0, 2 * np.pi, 19)[:-1]
    p.b.add(
        p.n,
        "prop",
        np.vstack([c - Z * 0.003, c - Z * 0.003 + np.stack([np.cos(a) * 0.225, np.sin(a) * 0.225, 0 * a], 1)]),
        Z,
        [(0, i + 1, (i + 1) % 18 + 1) for i in range(18)],
        (0, 0),
        col("#2b2b2a"),
        (0.8, 0, 0, 0.3),
    )
    for x in (-0.3, 0.3):
        p.box((x, 0, 0.17), (0.035, 0.04, 0.34), tint=col("#c9c5bb"), own=0, faces="udlrf")
    p.tube([(0.41, 0.2, 0.15), (0.5, 0.1, 0.06), (0.52, -0.4, 0.02), (0.52, -1.1, 0.02)], 0.016, 4, tint=col("#e4e0d5"), own=0)


def hook(p):
    """An iron arm in the wall and two porcelain bells: what holds a wire."""
    T = dict(tint=col("#3a3532"), own=0, rough=0.7, grime=0.6)
    p.box((0, 0, 0.012), (0.07, 0.20, 0.024), faces="lrfud", **T)
    p.tube([(0, 0, 0), (0, 0, 0.24), (0, 0.06, 0.24)], 0.011, 5, **T)
    p.tube([(0, -0.07, 0.01), (0, 0, 0.19)], 0.007, 4, **T)
    p.lathe(
        [(0.012, 0.035), (0.036, 0.045), (0.030, 0.070), (0.020, 0.080), (0.026, 0.100), (0.010, 0.118)],
        7,
        c=(0, 0, 0.24),
        tint=col("#c9c2b2"),
        own=0,
        rough=0.25,
        grime=0.5,
    )


def aerial(p):
    """An antenna as one sees it from the end of the street: flat, eighteen triangles."""
    T = dict(tint=col("#6f6f6c"), own=0, rough=0.6)
    for a, b, w in (
        ((0, 0, 0), (0, 2.6, 0), 0.035),
        ((0, 2.42, -0.5), (0, 2.45, 0.7), 0.028),
        ((-0.3, 1.9, 0), (0.45, 1.9, 0), 0.028),
        *(((-l, 2.43, z), (l, 2.43, z), 0.022) for z, l in ((-0.42, 0.34), (-0.1, 0.28), (0.25, 0.22), (0.6, 0.16))),
        ((-0.2, 1.62, 0), (-0.2, 2.2, 0), 0.022),
        ((0.35, 1.62, 0), (0.35, 2.2, 0), 0.022),
    ):
        a, b = v3(*a), v3(*b)
        d = b - a
        n = v3(1, 0, 0) if abs(d[0]) < 0.01 and abs(d[2]) > 0.01 else v3(0, 0, 1)
        s = unit(np.cross(n, d)) * w
        p.quad(a - s / 2, d, s, np.linalg.norm(d), w, **T)


def antenna(p):
    p.tube([(0, 0, 0), (0, 2.6, 0)], 0.018, 3, tint=col("#8f908d"), rough=0.4, metal=0.7, own=0)
    p.tube([(0, 2.4, -0.5), (0, 2.45, 0.7)], 0.009, 3, tint=col("#a5a6a3"), metal=0.7, own=0)
    for k in range(7):
        z = -0.45 + k * 0.17
        l = 0.34 - k * 0.028
        p.tube([(-l, 2.41 + z * 0.04, z), (l, 2.41 + z * 0.04, z)], 0.005, 3, tint=col("#a5a6a3"), metal=0.7, own=0)
    p.tube([(-0.2, 1.9, 0), (0.5, 1.9, 0)], 0.009, 3, tint=col("#a5a6a3"), metal=0.7, own=0)
    for k in range(4):
        x = -0.15 + k * 0.2
        p.tube([(x, 1.5 + k * 0.04, 0), (x, 2.3 - k * 0.04, 0)], 0.005, 3, tint=col("#a5a6a3"), metal=0.7, own=0)


def dish(p):
    c = v3(0, 0.55, 0.32)
    ax = unit(v3(0.25, 0.5, 1))
    u = unit(np.cross(Y, ax))
    v = np.cross(ax, u)
    n = 12
    Pp, Nn, F = [], [], []
    for j in range(3):
        r = 0.4 * j / 2
        for i in range(n):
            a = 2 * np.pi * i / n
            Pp.append(c + (u * np.cos(a) + v * np.sin(a) * 1.08) * r + ax * (r * r * 0.5))
            Nn.append(unit(ax - (u * np.cos(a) + v * np.sin(a)) * r))
    for j in range(2):
        for i in range(n):
            a, b2 = j * n + i, j * n + (i + 1) % n
            F += [(a, a + n, b2 + n), (a, b2 + n, b2), (a, b2 + n, a + n), (a, b2, b2 + n)]
    p.b.add(p.n, "prop", Pp, Nn, F, (0, 0), col("#cfccc4"), (0.5, 0, 0, 0.7))
    p.tube([(0, 0.1, 0), (0, 0.4, 0.1), c - ax * 0.02], 0.02, 4, tint=col("#777672"), own=0)
    p.tube([c - v * 0.36 + ax * 0.05, c + ax * 0.42], 0.009, 3, tint=col("#777672"), own=0)
    p.box(c + ax * 0.44, (0.05, 0.05, 0.1), tint=col("#b9b6ac"), own=0, faces="udlrfb")


def chimney(p):
    p.box((0, 0.55, 0), (0.45, 1.1, 0.45), rough=0.9, faces="lrfb", bevel=0.015, mat="stone")
    p.box((0, 1.13, 0), (0.56, 0.06, 0.56), tint=col("#a49c8c"), rough=0.9, own=0, faces="udlrfb", bevel=0.01, mat="stone")
    for x in (-0.17, 0.17):
        for z in (-0.17, 0.17):
            p.box((x, 1.24, z), (0.09, 0.17, 0.09), tint=col("#a4624a"), own=0, rough=0.9, faces="lrfb", mat="stone")
    p.box((0, 1.36, 0), (0.6, 0.06, 0.6), tint=col("#a4624a"), own=0, rough=0.9, faces="udlrfb", bevel=0.01, mat="stone")


@reach(-0.21, 0.21, 0, 0.6)
def meter(p):
    p.box((0, 0.3, 0.0), (0.42, 0.6, 0.05), tint=col("#b9b7ae"), rough=0.5, own=0, bevel=0.006, grime=0.7)
    p.box((0.15, 0.3, 0.03), (0.02, 0.05, 0.015), tint=col("#33322f"), own=0)
    p.box((0, 0.42, 0.027), (0.12, 0.05, 0.004), tint=col("#d9d5c6"), own=0)


@reach(-0.12, 0.12, 0, 0.34)
def letterbox(p):
    p.box((0, 0.17, 0.05), (0.24, 0.34, 0.1), rough=0.45, bevel=0.01, metal=0)
    p.box((0, 0.28, 0.103), (0.17, 0.025, 0.006), tint=col("#1d1c1a"), own=0)


@reach(-0.05, 0.05, 0, 0.18)
def buzzer(p):
    p.box((0, 0.09, 0.012), (0.1, 0.18, 0.025), tint=col("#a7a49a"), rough=0.35, metal=0.8, own=0, bevel=0.005)
    for k in range(2):
        p.box((0.02, 0.05 + k * 0.07, 0.028), (0.02, 0.02, 0.01), tint=col("#e8e4d6"), own=0)
        p.box((-0.02, 0.05 + k * 0.07, 0.026), (0.035, 0.02, 0.004), tint=col("#efeadb"), own=0)


def lamp(p):
    p.box((0, 0.06, 0.02), (0.09, 0.14, 0.04), tint=col("#2f2d2a"), own=0, rough=0.5)
    p.tube([(0, 0.1, 0.03), (0, 0.22, 0.1), (0, 0.22, 0.2)], 0.012, 5, tint=col("#2f2d2a"), own=0)
    p.lathe(
        [(0.0, 0.1), (0.055, 0.1), (0.07, 0.16), (0.05, 0.22), (0, 0.235)], 10, c=(0, -0.03, 0.2), tint=col("#e9dfc4"), rough=0.2, own=0
    )
    p.lathe([(0.12, 0.19), (0.05, 0.235), (0, 0.245)], 10, c=(0, -0.03, 0.2), tint=col("#2f2d2a"), own=0)


def tank(p):
    p.lathe([(0, 0), (0.45, 0), (0.46, 0.05), (0.46, 0.95), (0.42, 1.0), (0, 1.06)], 18, tint=col("#9fa09a"), rough=0.4, metal=0.6, own=0)
    for y in (0.3, 0.6):
        p.lathe([(0.462, y - 0.015), (0.475, y), (0.462, y + 0.015)], 18, tint=col("#9fa09a"), rough=0.4, metal=0.6, own=0)


def hung(p, shape, x, y, z, tint, seed, pegs=2, dip=0.022, stripe=None):
    """A thing on a line. `shape`: rows of (depth, left, right). The hem sags between one peg and the next, every fold starts from a peg and opens going
    down, and what is wet and heavy pulls the middle lower than the corners."""
    rng = np.random.default_rng(seed)
    w = shape[0][2] - shape[0][1]
    n = max(5, int(round(w / 0.09)) + 1)
    t = np.linspace(0, 1, n)
    f, g = rng.uniform(15, 23), rng.uniform(0, 6)
    deep = shape[-1][0]
    P, T = [], []
    away = np.abs(((t * (pegs - 1)) % 1) - 0.5) * 2  # 1 at a peg, 0 half way between two
    for d, a, b in shape:
        u = a + (b - a) * t
        k = d / deep
        fold = 0.62 * np.sin(u * f + g + 1.1 * k) + 0.38 * np.sin(u * f * 1.9 + g * 2 + 0.5 * k)
        wide = 0.004 + 0.034 * k**0.7 * (1 - 0.35 * away * (1 - k))
        low = dip * (1 - away) * (1 - 0.55 * k) + 0.018 * k * np.sin(t * 5 + g)
        c = np.array(tint) * (1 + 0.20 * fold[:, None] * (0.35 + 0.65 * k)) * (0.93 + 0.07 * k)
        c = c if stripe is None or not stripe[0] < d < stripe[1] else c * np.array(stripe[2])
        P += [v3(x + q, y - d - l, z + o + 0.03 * k * k) for q, l, o in zip(u, low, wide * fold)]
        T += [(*np.clip(e, 0.03, 0.84), 0.5) for e in c]
    F = [
        q for r in range(len(shape) - 1) for i in range(n - 1) for m in [r * n + i] for q in ((m, m + n, m + n + 1), (m, m + n + 1, m + 1))
    ]
    P = np.array(P)
    N = np.zeros_like(P)
    for q in F:
        m = np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]])
        for i in q:
            N[i] += m
    N = np.array([unit(q) for q in N])
    for sg in (1, -1):
        p.b.add(p.n, "prop", P, N * sg, F if sg > 0 else [q[::-1] for q in F], (0, 0), T, (0.95, 0, 0, 0.1))
    for q in np.linspace(shape[0][1] + 0.02, shape[0][2] - 0.02, pegs):
        p.box(
            (x + q, y + 0.006, z),
            (0.011, 0.048, 0.015),
            tint=((0.55, 0.42, 0.28), (0.30, 0.45, 0.60), (0.75, 0.35, 0.30))[int(rng.integers(3))],
            own=0,
            rough=0.8,
            faces="lrf",
        )


def shirt(k):
    return [
        (0, -0.20 * k, 0.20 * k),
        (0.05, -0.30 * k, 0.30 * k),
        (0.16, -0.30 * k, 0.30 * k),
        (0.165, -0.19 * k, 0.19 * k),
        (0.40 * k, -0.19 * k, 0.19 * k),
        (0.58 * k, -0.20 * k, 0.20 * k),
    ]


def leg(a, b):
    return [(0, a, b), (0.25, a, b - 0.01), (0.5, a + 0.01, b - 0.02), (0.78, a + 0.015, b - 0.03)]


def spread(w, h):
    return [(0, -w / 2, w / 2), (h * 0.2, -w / 2, w / 2), (h * 0.65, -w / 2 + 0.008, w / 2 - 0.006), (h, -w / 2 + 0.006, w / 2 - 0.012)]


LINEN, CREAM, SKY, NAVY, BRICK, SAND, SAGE = (
    (0.80, 0.785, 0.74),
    (0.76, 0.71, 0.61),
    (0.50, 0.60, 0.70),
    (0.20, 0.24, 0.32),
    (0.58, 0.28, 0.23),
    (0.70, 0.58, 0.40),
    (0.52, 0.60, 0.53),
)
SOCK = [(0, -0.035, 0.035), (0.15, -0.035, 0.035), (0.17, -0.040, 0.060), (0.23, -0.030, 0.095)]
TOWEL, ROSE, OLIVE, INK, WHITE_ = (0.62, 0.66, 0.68), (0.70, 0.46, 0.42), (0.38, 0.40, 0.30), (0.13, 0.14, 0.17), (0.82, 0.81, 0.78)
# what is on the line: (shape, where along it, colour, line: 0 the far one and 1 the near one, pegs, stripe). Nobody hangs what the neighbour hangs: `laundry` sees to it
LOADS = {
    "sheet": [(spread(1.72, 0.98), -0.30, LINEN, 0, 6, (0.66, 0.98, (0.80, 0.88, 1.0))), (spread(0.46, 0.62), 1.00, LINEN, 0, 2, None)],
    "shirts": [
        (shirt(1.0), -0.95, WHITE_, 0, 2, None),
        (shirt(0.95), -0.28, NAVY, 0, 2, None),
        (shirt(1.0), 0.40, TOWEL, 0, 2, (0.20, 0.28, (0.5, 0.45, 0.45))),
        (shirt(0.62), 0.98, SAND, 0, 2, None),
    ],
    "socks": [(SOCK, -0.18, INK, 1, 1, None), (SOCK, 0.02, INK, 1, 1, None), (SOCK, 0.27, (0.52, 0.20, 0.18), 1, 1, None)],
    "week": [
        (leg(-0.17, 0), -0.98, (0.30, 0.31, 0.30), 0, 2, None),
        (leg(-0.005, 0.17), -0.98, (0.30, 0.31, 0.30), 0, 2, None),
        (shirt(1), -0.44, SKY, 0, 2, None),
        (spread(0.40, 0.62), 0.06, LINEN, 0, 2, None),
        (spread(0.36, 0.58), 1.03, BRICK, 0, 2, None),
        (spread(0.5, 0.5), -0.70, CREAM, 1, 2, None),
    ],
    "jeans": [
        (leg(-0.18, -0.01), -0.75, NAVY, 0, 2, None),
        (leg(0, 0.17), -0.75, NAVY, 0, 2, None),
        (leg(-0.15, -0.01), -0.20, (0.33, 0.40, 0.50), 0, 2, None),
        (leg(0, 0.14), -0.20, (0.33, 0.40, 0.50), 0, 2, None),
        (SOCK, 0.55, WHITE_, 1, 1, None),
        (SOCK, 0.70, WHITE_, 1, 1, None),
    ],
    "kitchen": [
        (spread(1.05, 0.80), 0.55, ROSE, 0, 4, (0.10, 0.70, (1.12, 1.25, 1.25))),
        (spread(0.42, 0.44), -0.42, CREAM, 0, 2, (0.08, 0.14, (0.7, 0.8, 1.0))),
        (spread(0.42, 0.47), -0.98, CREAM, 0, 2, (0.08, 0.14, (1.0, 0.7, 0.65))),
    ],
    "small": [
        (shirt(0.48), -0.62, (0.78, 0.70, 0.45), 0, 2, None),
        (shirt(0.45), -0.12, SAGE, 0, 2, None),
        (leg(-0.10, 0.0), 0.32, SKY, 0, 1, None),
        (leg(0.0, 0.10), 0.32, SKY, 0, 1, None),
        (spread(0.30, 0.34), 0.80, WHITE_, 0, 2, None),
    ],
    "towels": [
        (spread(0.70, 1.02), -0.72, OLIVE, 0, 3, (0.84, 0.90, (1.5, 1.5, 1.6))),
        (spread(0.44, 0.66), 0.10, OLIVE, 0, 2, (0.52, 0.57, (1.5, 1.5, 1.6))),
    ],
    "bed": [(spread(1.10, 0.90), -0.72, SKY, 0, 4, None), (spread(1.10, 0.66), 0.60, WHITE_, 0, 4, (0.0, 0.12, (0.75, 0.82, 0.95)))],
}


def washing(kind):
    """Two lines out of a window or over a railing, and on them one of the loads above."""

    def b(p):
        L = 2.6
        far, near = 0.34, 0.12
        seed = sum(map(ord, kind))
        for z in (near, far):
            p.tube(
                [(q, 0.12 - 0.022 * (1 - (q / (L / 2)) ** 2) - 0.12, z) for q in np.linspace(-L / 2, L / 2, 5)],
                0.003,
                3,
                tint=col("#e5e2d8"),
                own=0,
            )
        for q in (-L / 2, L / 2):
            p.tube([(q, 0, near - 0.10), (q, 0, far + 0.03)], 0.008, 3, tint=(0.36, 0.34, 0.31), own=0, rough=0.6, metal=0.4)
        for i, (shape, x, tint, line, pegs, stripe) in enumerate(LOADS[kind]):
            hung(p, shape, x, -0.012, near if line else far, tint, seed + 37 * i, pegs, stripe=stripe)

    return b


def airer(p):
    """The folding rack that lives on a balcony, for who has no line: low, on its crossed legs, half of it empty."""
    T = dict(tint=(0.72, 0.72, 0.70), own=0, rough=0.4, metal=0.3, grime=0.4)
    for x in (-0.62, 0.62):
        p.tube([(x, 0, -0.24), (x, 0.90, 0.24)], 0.010, 4, **T)
        p.tube([(x, 0, 0.24), (x, 0.90, -0.24)], 0.010, 4, **T)
    for z in np.linspace(-0.24, 0.24, 5):
        p.tube([(-0.62, 0.90, z), (0.62, 0.90, z)], 0.006, 3, **T)
    for shape, x, z, tint, k in (
        (spread(0.52, 0.52), -0.30, 0.24, (0.50, 0.60, 0.70), 1),
        (shirt(0.62), 0.33, 0.24, WHITE_, 2),
        (spread(0.34, 0.40), -0.38, 0.0, ROSE, 3),
        (SOCK, 0.10, 0.12, INK, 4),
        (SOCK, 0.22, 0.12, INK, 5),
    ):
        hung(p, shape, x, 0.905, z, tint, 700 + k, 2)


def laundry(S, house, at, yaw, u, y, out, floor=None, kind=None, **k):
    """Somebody has washed. `y`: the height of the rail or of the sill, `out` how far from the wall it stands, `floor`: that of the balcony, where a rack can stand.
    One front in two hangs nothing where the dice would have it; nobody hangs under somebody else's washing, and no load is seen twice on one house or within thirty metres."""
    done = S.__dict__.setdefault("linen", [])
    q = at(u, y, out)
    if any(h == house and np.linalg.norm(q - p) < 6.5 for h, _, p in done) or sum(h == house for h, *_ in done) >= 3:
        return
    if kind is None:
        luck = np.abs(np.sin(q @ v3(12.9, 78.2, 37.7)) * 43758.5) % 1
        if luck < 0.30:
            return
        free = [
            n
            for n in (*LOADS, *(("rack",) if floor is not None else ()))
            if not any(n == w and (h == house or np.linalg.norm(q - p) < 30) for h, w, p in done)
        ]
        if not free:
            return
        kind = free[int(luck * 9973) % len(free)]
    done.append((house, kind, q))
    if kind == "rack":
        S.parts.place("washing_rack", airer, at(u, floor + 0.01, out - 0.42), yaw, 1, "#ffffff", 0.5)
    else:
        S.parts.place(f"washing_{kind}", washing(kind), q, yaw, 1, "#ffffff", 0.5)
