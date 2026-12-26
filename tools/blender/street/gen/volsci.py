"""San Lorenzo. The same blocks of 1890 as elsewhere, but lived in: the foot mended ten times, pipes and wires that arrived one by one,
Roman shutters each left the way somebody likes it. What is close to the road is drawn from here; the rest of the block stays simple."""

import numpy as np, shapely
from shapely.geometry import Point, Polygon, box as sbox
from shapely import affinity
from .mesh import UP, v3, unit, hexrgb
from . import blind, parts as K, potted, skin, letters, campus
from .audit import reach
from .parts import X, Y, Z, col
from .palazzo import Wall, COLORS, STONES, sides, hue, top, balcony, shown, yard
from .borgata import SHUTTER, IRON, shade

STATES = {
    "shut": (0, 0, 0, 0),
    "ajar": (0.42, 0.20, 0, 0),
    "open": (2.98, 2.93, 0, 0),
    "one": (0, 2.9, 0, 0),
    "flap": (0, 0, 0.62, 0.50),
    "flap1": (0, 0.10, 0.55, 0),
    "crook": (2.72, 0.5, 0, 0),
}


def leaf(p, w, h, z, angle, side, pitch, flap=0.0, drop=0.0):
    """One leaf of a Roman shutter. `flap`: its lower half swings out from the middle rail, to look down without being seen. `drop`: a hinge gave way."""
    a = angle
    U = v3(np.cos(a) * -side, 0, np.sin(a))
    W = np.cross(U, Y) * -side
    V = Y
    if drop:
        U, V = U * np.cos(drop) - Y * np.sin(drop), Y * np.cos(drop) + U * np.sin(drop)
    R = U * -side
    O = v3(side * w, 0, z)
    f, t, m = 0.075, 0.038, h * 0.44
    T = dict(rough=0.62, grime=0.6)
    at = lambda u, y, o=0.0: O + U * u + V * y + W * o
    q = lambda c, s, F, r: p.box(c, s, rot=r, faces=F, **T)
    for u in (f / 2, w - f / 2):
        q(at(u, h / 2), (f, h, t), "lrfb", (R, V, W))
    for y in (h - f / 2, m):
        q(at(w / 2, y), (w - 2 * f, f, t), "udf", (R, V, W))

    def panel(o, up, out, hi, rail):
        """Slats under `o`, `hi` metres down along -up."""
        if rail:
            q(o - up * (hi - f / 2), (w - 2 * f, f, t), "udf", (R, up, out))
            hi -= f
        n = max(1, int(hi / pitch))
        s = hi / n
        for k in range(n):
            b = o - up * (s * (k + 1)) + out * 0.012 - R * (w / 2 - f)
            e = up * s - out * 0.024
            p.quad(b, R, e, w - 2 * f, np.linalg.norm(e), rough=0.62, grime=0.35 + 0.4 * (k * 7 % 5 == 0))
        p.quad(o + R * (w / 2 - f) - up * hi - out * 0.014, -R, up, w - 2 * f, hi, tint=(0.62, 0.62, 0.62), rough=0.8)

    panel(at(w / 2, h - f), V, W, h - f - m - f / 2, False)
    c, s = np.cos(flap), np.sin(flap)
    panel(at(w / 2, m - f / 2), V * c - W * s, W * c + V * s, m - f / 2, True)


def pane(p, w, h, d, frame, bars=1, cw=0.06):
    z = -d
    T = dict(tint=frame, rough=0.5, own=0)
    for x in (-w / 2 + cw / 2, w / 2 - cw / 2):
        p.box((x, h / 2, z), (cw, h, 0.06), faces="lrf", **T)
    for y, F in ((cw / 2, "uf"), (h - cw / 2, "df")):
        p.box((0, y, z), (w - 2 * cw, cw, 0.06), faces=F, **T)
    p.box((0, h / 2, z + 0.012), (0.085, h - 2 * cw, 0.06), faces="lrf", **T)
    for k in range(bars):
        p.box((0, h * (k + 1) / (bars + 1), z), (w - 2 * cw, 0.03, 0.045), faces="udf", **T)
    p.quad((-w / 2 + cw, cw, z + 0.004), X, Y, w - 2 * cw, h - 2 * cw, mat="glass", rough=0.06, uv0=(0, 0))


def window(w, h, state, far=False, frame="#d9d2c0"):
    """Glass a hand and a half behind the wall, and outside it the two green leaves."""

    def b(p):
        l, r, fl, fr = STATES[state]
        pitch = 0.13 if far else 0.066
        hw = w / 2 + 0.004
        pane(p, w, h, 0.175, col(frame), 1)
        leaf(p, hw - 0.003, h - 0.025, 0.025, l, -1, pitch, fl, 0.055 if state == "crook" else 0)
        leaf(p, hw - 0.003, h - 0.025, 0.025, r, 1, pitch, fr)
        if not far:
            for sx in (-1, 1):
                for y in (0.2, 0.8):
                    p.box((sx * (hw + 0.02), h * y, 0.02), (0.06, 0.035, 0.035), tint=col("#33312d"), own=0, faces="udlrf")

    l, r = STATES[state][:2]
    return reach(-w / 2 - (w / 2 + 0.06 if l > 1.2 else 0.06), w / 2 + (w / 2 + 0.06 if r > 1.2 else 0.06), 0, h, "trim")(b)


def back(p):
    """A window on the yard: nobody rides through there."""
    pane(p, 1.0, 1.7, 0.175, col("#c9c2b0"), 0)
    p.box((0, 1.32, -0.10), (0.98, 0.74, 0.03), rough=0.6, grime=0.6, faces="fd")


def grille(w, h):
    """The window at the height of people: bars that stand a hand out at the foot, as in half of Rome, where a pot of basil fits, then lean back to the wall.
    Every bar is an upright, a short bend and an upright: only what is upright can be drawn wider from afar (`thin.ts`), and a bar all curved would break into a zigzag."""

    def b(p):
        pane(p, w, h, 0.175, col("#b9ae98"), 2)
        T = dict(rough=0.7, grime=0.8)
        far, near, lo, hi = 0.125, -0.035, h * 0.40, h * 0.56
        r = 0.0105
        for x in np.linspace(-w / 2 + 0.05, w / 2 - 0.05, 7):
            p.tube([(x, 0.0, far), (x, lo, far)], r, 3, **T)
            p.tube([(x, lo - 0.01, far), (x, hi + 0.01, near)], r * 1.1, 3, **T)
            p.tube([(x, hi, near), (x, h, near)], r, 3, **T)
        for y, o in ((0.04, far), (lo, far), (hi + 0.02, near)):
            p.box((0, y, o), (w + 0.03, 0.030, 0.011), faces="udf", **T)
        for y in (0.04, lo):  # and into the wall at both ends
            for x in (-1, 1):
                p.box((x * (w / 2 + 0.012), y, (far - 0.04) / 2), (0.011, 0.030, far + 0.05), faces="lr", **T)

    return b


def threshold(w):
    """A block of stone that a hundred and thirty years of shoes have hollowed in the middle. Its front goes down into the pavement: lighter where the shoes scrape it, black in the corner where the water stops."""

    def b(p):
        n, d = 12, 0.50
        x = np.linspace(-w / 2 - 0.10, w / 2 + 0.10, n + 1)
        dip = -0.030 * np.exp(-((x / (w * 0.21)) ** 2))
        sl = np.gradient(dip, x)
        P, N, F, T = [], [], [], []
        rows = [
            (-0.34, 0, 1.0, (0, 1, 0), 0.74),
            (0.02, 0, 1.0, (0, 1, 0), 0.92),
            (0.11, 0, 1.25, (0, 1, 0.25), 0.98),
            (0.137, -0.022, 1.5, (0, 0.5, 1), 1.0),
            (0.140, -0.055, 1.2, (0, 0.12, 1), 0.86),
            (0.140, -0.12, 0, (0, 0.1, 1), 0.70),
            (0.140, -0.19, 0, (0, 0.1, 1), 0.48),
            (0.140, -d, 0, (0, 0.1, 1), 0.34),
        ]
        for z, y, k, nn, c in rows:
            for i in range(n + 1):
                u = abs(x[i]) / (w / 2 + 0.1)
                q = c * (1 - 0.16 * u**6)
                P.append(v3(x[i], y + dip[i] * k, z))
                N.append(unit(v3(-sl[i] * k, *nn[1:])))
                T.append((q, q * 0.985, q * 0.955, 0.5))
        for j in range(len(rows) - 1):
            F += [
                t
                for i in range(n)
                for t in (
                    (j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1),
                    (j * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1),
                )
            ]
        P = np.array(P)
        p.b.add(
            p.n,
            "stone",
            P,
            N,
            F,
            np.stack([P[:, 0], P[:, 2] - P[:, 1]], 1),
            T,
            (0.55, 0, 1, 0.25),
        )
        for s in (-1, 1):
            p.box((s * (w / 2 + 0.095), -d / 2 - 0.02, 0.0), (0.012, d - 0.04, 0.27), faces="lr", mat="stone", rough=0.8, grime=0.7)

    return b


@reach(-0.43, 0.43, -0.06, 0.44, "trim")
def cellar(p):
    """A hole on a level with the shoes, a rusty grate, a net somebody put there against the pigeons."""
    p.quad((-0.35, 0, -0.17), X, Y, 0.7, 0.36, tint=(0.045, 0.042, 0.04, 0.5), rough=0.95, own=0)
    for x in np.linspace(-0.29, 0.29, 7):
        p.box((x, 0.18, -0.045), (0.018, 0.36, 0.018), faces="lrf", grime=1, tint=col("#6d4a35"), own=0, rough=0.9)
    for y in (0.10, 0.26):
        p.box((0, y, -0.036), (0.7, 0.024, 0.010), faces="fud", grime=1, tint=col("#6d4a35"), own=0, rough=0.9)
    for x, y, w, h in ((-0.39, 0.18, 0.08, 0.52), (0.39, 0.18, 0.08, 0.52), (0, 0.40, 0.7, 0.08), (0, -0.03, 0.7, 0.06)):
        p.box((x, y, 0.0), (w, h, 0.13), faces="udlrf", mat="stone", rough=0.85, grime=0.9)


YELLOW = col("#a18c58")  # it was yellow in 1974


def gas(l):
    """The gas came in the seventies: outside, painted yellow, straight across everything that was there."""

    @reach(-0.03, 0.03, 0, l, "pipe")
    def b(p):
        T = dict(tint=YELLOW, own=0, rough=0.55, grime=0.7)
        p.tube([(0, 0, 0.05), (0, l, 0.05)], 0.0155, 7, **T)
        for y in np.arange(0.5, l, 1.25):
            p.box((0, y, 0.028), (0.07, 0.026, 0.055), tint=col("#8b8778"), own=0, rough=0.6, faces="udlrf")

    return b


@reach(-0.18, 0.18, 0.02, 2.6, "pipe")
def gasfoot(p):
    T = dict(tint=YELLOW, own=0, rough=0.55, grime=0.9)
    p.tube([(0, 0.52, 0.05), (0, 1.36, 0.05)], 0.0155, 7, **T)
    p.tube([(0, 1.44, 0.05), (0, 2.6, 0.05)], 0.0155, 7, **T)
    C = dict(tint=col("#8b887c"), own=0, rough=0.6, grime=0.9)
    p.box((0, 0.30, 0.085), (0.34, 0.50, 0.17), bevel=0.008, **C)
    p.box((0, 0.30, 0.172), (0.29, 0.44, 0.010), faces="udlrf", **C)
    for k in range(3):
        p.box((0, 0.40 + 0.035 * k, 0.178), (0.19, 0.010, 0.004), tint=col("#33322f"), own=0, faces="uf")
    p.box((0, 1.40, 0.05), (0.05, 0.10, 0.05), tint=col("#8f7a3c"), own=0, metal=0.6, rough=0.4, bevel=0.01)
    p.box((0.035, 1.41, 0.085), (0.12, 0.018, 0.012), tint=col("#a8322a"), own=0, rough=0.5, faces="udlrf")
    for y in (0.8, 2.1):
        p.box((0, y, 0.028), (0.05, 0.022, 0.05), tint=col("#8b8778"), own=0, rough=0.6)


@reach(-0.03, 0.30, 0, 0.5, "pipe")
def gasend(p):
    """Where it goes in: an elbow, a hand of pipe along the wall, and a collar."""
    T = dict(tint=YELLOW, own=0, rough=0.55, grime=0.7)
    p.tube(
        [
            (0, 0, 0.05),
            (0, 0.34, 0.05),
            (0.02, 0.39, 0.05),
            (0.07, 0.41, 0.05),
            (0.21, 0.41, 0.05),
            (0.25, 0.41, 0.03),
            (0.26, 0.41, -0.05),
        ],
        0.0155,
        7,
        **T,
    )
    p.box((0.26, 0.41, 0.006), (0.07, 0.07, 0.014), tint=col("#77736a"), own=0, rough=0.7, faces="udlrf")
    p.box((0, 0.16, 0.028), (0.07, 0.026, 0.055), tint=col("#8b8778"), own=0, rough=0.6, faces="udlrf")


@reach(-0.09, 0.09, 0, 2.2, "pipe")
def ironfoot(p):
    """The last two metres of a downpipe are cast iron, because of the carts. Then of the scooters."""
    T = dict(tint=col("#57504a"), own=0, rough=0.75, grime=0.95)
    p.tube([(0, 0.16, 0.085), (0, 2.2, 0.085)], 0.056, 7, **T)
    p.tube([(0, 0.20, 0.085), (0, 0.10, 0.10), (0, 0.045, 0.17)], 0.058, 7, **T)
    for y in (0.52, 1.35, 2.16):
        p.lathe([(0.057, y - 0.035), (0.068, y - 0.02), (0.068, y + 0.02), (0.057, y + 0.035)], 7, c=(0, 0, 0.085), **T)
        p.box((0, y, 0.02), (0.16, 0.03, 0.03), faces="udlrf", **T)


def cabinet(k):
    """Meters. Every one of a different year, and none was asked if it looked good there."""

    def b(p):
        rng = np.random.default_rng(40 + k)
        x = 0.0
        for j in range(1 + k % 2):
            w, h = ((0.42, 0.58), (0.36, 0.50), (0.52, 0.42))[k % 3]
            c = ("#85837a", "#918c7e", "#7b7c76")[(k + 2 * j) % 3]
            y = h / 2 + rng.uniform(-0.008, 0.008)
            T = dict(tint=col(c), own=0, rough=0.55, grime=0.95)
            p.box((x + w / 2, y, 0.035), (w, h, 0.09), bevel=0.006, **T)
            p.box((x + w / 2, y, 0.083), (w - 0.05, h - 0.05, 0.012), bevel=0.004, **T)
            p.box((x + w - 0.06, y, 0.093), (0.022, 0.05, 0.014), tint=col("#2c2b29"), own=0)
            for q in range(4):
                p.box(
                    (x + w * 0.42, y - h * 0.30 - q * 0.022 + 0.05, 0.0905), (w * 0.4, 0.007, 0.004), tint=col("#33322f"), own=0, faces="fu"
                )
            x += w + 0.025

    w, h = ((0.42, 0.58), (0.36, 0.50), (0.52, 0.42))[k % 3]
    n = 1 + k % 2
    return reach(0, w * n + 0.025 * (n - 1), 0, h + 0.02)(b)


@reach(-0.09, 0.09, 0.01, 0.15)
def jbox(p):
    p.box((0, 0.08, 0.03), (0.17, 0.13, 0.07), tint=col("#8d8f8b"), own=0, rough=0.55, bevel=0.006, grime=0.8)
    for x, y in ((-0.05, -1), (0.04, -1), (0.0, 1)):
        p.tube([(x, 0.08, 0.02), (x, 0.08 + y * 0.6, 0.015)], 0.010 if y < 0 else 0.013, 5, tint=col("#a9a9a4"), own=0, rough=0.6)


def drop(l, k):
    """A box and the conduit it hangs from, with its clips. `l` is how far down it comes."""

    def b(p):
        c = col(("#8f908a", "#a7a498", "#5d5b55")[k])
        p.box((0, 0.09, 0.035), (0.15 + 0.03 * k, 0.18, 0.075), tint=col("#8d8f8b"), own=0, rough=0.55, bevel=0.006, grime=0.9)
        p.box((0, 0.09, 0.076), (0.10, 0.13, 0.008), tint=col("#7f817d"), own=0, rough=0.5, faces="fudlr", grime=0.8)
        x = (-0.03, 0, 0.035)[k]
        p.box((x, (0.18 + l) / 2, 0.016), (0.024, l - 0.18, 0.026), tint=c, own=0, rough=0.55, faces="lrf", grime=0.8)
        for y in np.arange(0.42, l, 0.62):
            p.box((x, y, 0.017), (0.046, 0.018, 0.034), tint=col("#6d6c66"), own=0, metal=0.4, faces="udlrf", grime=0.8)

    return reach(-0.10, 0.10, 0, l)(b)


@reach(-0.10, 0.10, 0, 0.40)
def plate(p):
    """The buzzers of eighteen flats, and the names have faded."""
    p.box((0, 0.2, 0.010), (0.20, 0.40, 0.024), tint=col("#a3854c"), rough=0.38, metal=0.85, own=0, bevel=0.004, grime=0.7)
    p.box((0, 0.355, 0.024), (0.12, 0.05, 0.004), tint=col("#2a2825"), own=0, faces="f")
    for x in (-0.048, 0.048):
        for q in range(7):
            y = 0.035 + q * 0.040
            p.box(
                (x - 0.015, y, 0.0235), (0.052, 0.016, 0.003), tint=col("#cfc7ae" if (q * 3 + (x > 0)) % 5 else "#8f8874"), own=0, faces="f"
            )
            p.lathe([(0.0, 0.006), (0.007, 0.005), (0.008, 0.0)], 6, c=(x + 0.025, y, 0.0), tint=col("#d8d2bf"), own=0) if False else p.box(
                (x + 0.026, y, 0.0255), (0.013, 0.013, 0.007), tint=col("#d9d3c1"), own=0, faces="udlrf"
            )


def cable(l, k):
    """Two or three wires clipped to the wall, with the slack each electrician left."""

    def b(p):
        rng = np.random.default_rng(90 + k)
        for j, (c, r) in enumerate((("#151514", 0.010), ("#1d1c1b", 0.007), ("#b5b0a3", 0.0055))[: 2 + k % 2]):
            xs = np.linspace(0, l, 7)
            s = rng.uniform(0.008, 0.03)
            y = -0.045 * j - s * np.abs(np.sin(xs / l * np.pi * 3)) + rng.normal(0, 0.004, 7)
            y[0] = y[-1] = -0.045 * j
            p.tube([(a, h, 0.022 + 0.006 * j) for a, h in zip(xs, y)], r, 3, tint=col(c), own=0, rough=0.7, grime=0.5)

    return b


def soffit(w, h, state):
    """What is left to see of a shop whose shutter is half down: the dark, and two chairs turned over."""
    base = K.shop(w, h, "half")

    def b(p):
        s = p.b
        keep = s.items.get((p.n, "glass"), [])
        base(p)
        s.items.pop((p.n, "glass"), None)
        p.quad((-w / 2, 0, -0.62), X, Y, w, h * 0.6, tint=(0.05, 0.047, 0.043, 0.5), rough=0.9, own=0)
        p.quad((-w / 2, 0.0, -0.62), X, Z, w, 0.4, tint=(0.12, 0.11, 0.10, 0.5), rough=0.9, own=0, N=Y)
        for x in (-1, 1):
            p.quad(
                (x * w / 2, 0, -0.62 if x > 0 else -0.22), Z * x, Y, 0.4, h * 0.62, tint=(0.06, 0.056, 0.05, 0.5), rough=0.9, own=0
            )  # and its sides, or from the saddle one looks behind the house

    return b


def mural(w, h):
    """A shutter somebody painted one night and nobody has dared to repaint: a coffee pot, and its steam.
    The paint is cut out slat by slat: colours on the corners of a grid would give the pot a staircase for an outline."""

    def b(p):
        K.shop(w, h, "shut")(p)
        s = p.b
        it = s.items[(p.n, "prop")]
        it.pop(max(range(len(it)), key=lambda i: len(it[i][0])))
        top = h - 0.34
        r = 0.078
        n = int(top / r)
        round_ = lambda g, k: g.buffer(-k).buffer(2 * k).buffer(-k)
        disc = Point(0, 1.55).buffer(0.92, 24)
        lower, upper = (
            Polygon([(-0.40, 0.42), (0.40, 0.42), (0.27, 1.12), (-0.27, 1.12)]),
            Polygon([(-0.27, 1.18), (0.27, 1.18), (0.42, 1.86), (-0.42, 1.86)]),
        )
        lid = Polygon([(-0.42, 1.90), (0.42, 1.90), (0.06, 2.08), (-0.06, 2.08)])
        knob = Point(0, 2.13).buffer(0.07)
        spout = Polygon([(-0.40, 1.86), (-0.62, 1.86), (-0.34, 1.45)])
        hand = round_(Polygon([(0.36, 1.80), (0.74, 1.78), (0.66, 1.12), (0.56, 1.12), (0.60, 1.66), (0.34, 1.66)]), 0.03)
        belt = Polygon([(-0.31, 1.08), (0.31, 1.08), (0.31, 1.20), (-0.31, 1.20)])
        steam = [skinline([(x + 0.10 * np.sin(k * 1.3 + x * 9), 2.18 + k * 0.07) for k in range(7)], 0.035) for x in (-0.55, -0.40)]
        shine = [
            Polygon([(-0.30, 0.52), (-0.24, 0.52), (-0.17, 1.04), (-0.22, 1.04)]),
            Polygon([(-0.20, 1.27), (-0.15, 1.27), (-0.24, 1.78), (-0.30, 1.78)]),
        ]
        ink = "#2b2430"
        gone = skin.lost(-0.3, 0.02, 1.5, 0.30, np.random.default_rng(3), 6).union(
            skin.lost(0.65, 0.03, 0.8, 0.22, np.random.default_rng(5), 5)
        )
        layers = [(disc, "#e8c36a")]
        [
            layers.extend([(g.boundary.buffer(0.026).union(g), ink), (g.buffer(-0.006), c)])
            for g, c in (
                (hand, ink),
                (lower, "#7fa3a6"),
                (upper, "#a9c4c2"),
                (spout, "#a9c4c2"),
                (belt, "#4f6f77"),
                (lid, "#7fa3a6"),
                (knob, ink),
            )
        ]
        layers += [(g, "#d5e2dc") for g in shine] + [(g, "#f1e7d6") for g in steam] + [(gone, "#8d8f8b")]
        left = sbox(-w / 2 + 0.01, 0, w / 2 - 0.01, top)
        cut = []
        for g, c in layers[::-1]:
            cut.append((left.intersection(g), c))
            left = left.difference(g)
        cut.append((left, "#d59a8c"))
        P, N, F, C = [], [], [], []
        for j in range(2 * n + 1):
            y1 = top - j * r / 2
            y0 = max(0, y1 - r / 2)
            up = 1 if j % 2 else -1
            if y1 <= 0:
                break
            for g, c in cut:
                q = g.intersection(sbox(-w, y0, w, y1))
                if q.is_empty:
                    continue
                for t in shapely.constrained_delaunay_triangles(q).geoms:
                    a = np.array(t.exterior.coords)[:3]
                    if t.area < 1e-6:
                        continue
                    if (a[1][0] - a[0][0]) * (a[2][1] - a[0][1]) < (a[1][1] - a[0][1]) * (a[2][0] - a[0][0]):
                        a = a[::-1]
                    k = len(P)
                    F.append((k, k + 1, k + 2))
                    for x, y in a:
                        v = (y1 - y) / (r / 2)
                        P.append((x, y, -0.26 + 0.016 * (2 * v - 1) * up * -1))
                        N.append(unit(v3(0, 0.55 * up, 1)))
                        C.append(
                            np.array(hexrgb(c))
                            * (0.86 + 0.2 * float(skin.noise(np.array([x * 3]), np.array([y * 3]), 4)[0]))
                            * (1 - 0.25 * float(skin.smooth(1.2, 0.1, np.array([y]))[0]))
                        )
        P = np.array(P)
        s.add(
            p.n, "prop", P, np.array(N), F, P[:, :2], np.column_stack([np.clip(C, 0.02, 0.95), np.full(len(P), 0.5)]), (0.55, 0.12, 0, 0.7)
        )

    return b


def skinline(pts, r):
    from shapely.geometry import LineString

    return LineString(pts).buffer(r)


# Every owner has a colour of their own, and in the rain one still tells them apart: the paint, what the ground floor is made of, the leaves of the shutters, the door.
# What is stone stays stone: colder than any paint, and twice as pale.
COAT = {
    "ochre": ("#c2935a", "#b0aa9e", "#2f5a44", "#23423a"),
    "red": ("#a1604c", "#b7b1a4", "#8a9186", "#3a2a1e"),
    "salmon": ("#c99a88", "#a39d93", "#35604a", "#5a2620"),
    "cream": ("#ccc0a2", "#a8a195", "#5e3f2a", "#28394a"),
    "grey": ("#9d9b93", "#7f817d", "#37564a", "#6e4a2c"),
    "yellow": ("#cbab6e", "#b9b3a5", "#54452f", "#4a2c1c"),
    "white": ("#d0c9ba", "#a5a198", "#3b5566", "#234338"),
}
STONE = ["#cbc8bf", "#c4c2ba", "#d0ccc1", "#c0bdb3"]


def coat(b):
    # the film of the game gives back a third of the colour that is taken out here: written pure, a red house is a fire engine
    r = np.random.default_rng(600 + b["seed"])
    paint, foot, leaf_, door = COAT[b["color"]]
    mix = lambda c, k: np.clip(np.array(hexrgb(c)) * r.uniform(1 - k, 1 + k) + r.normal(0, 0.010, 3), 0.05, 0.92)
    t = mix(paint, 0.05)
    t = np.clip(t * 0.70 + t.mean() * np.array([1.04, 1.0, 0.95]) * 0.30, 0.05, 0.92)
    g = mix(foot, 0.05) if r.random() < 0.7 else t * 0.90
    return tuple(t), np.array(g), str(r.choice(STONE)), leaf_, door


HERO = ("forno", "bar", "bici")
light = lambda c: float((np.asarray(c, float)[:3] ** 2.2) @ (0.2126, 0.7152, 0.0722))  # of a colour as it is written, sRGB


def plinth(tint, base, k=0.72):
    """The foot of a wall is always darker than the wall, and never a black band: a quarter less light, more or less, whatever it is made of."""
    r = light(tint) / light(base)
    return np.clip(np.asarray(tint, float) * (np.clip(r, k - 0.05, k + 0.03) / r) ** (1 / 2.2), 0.02, 0.9)


def wept(D, o, fl, y1):
    """What a hundred autumns wrote on the ground floor: a black thread from each end of every sill, broader ones from the joints of the cornice, and the first metre always wet."""
    r = np.random.default_rng(int(abs(o.O[0] * 17 + o.O[2] * 29)) + 23)
    g = min(o.g0, o.g1)
    D.splash = 1.0, 0.40
    for h in o.holes:
        if h[2] > fl + 1.2 and h[1] - h[0] < 1.4:
            for u in (h[0] - 0.16, h[1] + 0.16):
                r.random() < 0.85 and D.run(
                    u + r.normal(0, 0.03), h[2] - 0.12 - g, r.uniform(0.6, 1.35), r.uniform(0.05, 0.10), r.uniform(0.34, 0.60)
                )
    for _ in range(int(o.w / 3.2)):
        D.run(r.uniform(0.3, o.w - 0.3), y1 - 0.15 - g, r.uniform(0.7, 2.2), r.uniform(0.09, 0.22), r.uniform(0.28, 0.48))


def palace(S, b):
    rng = np.random.default_rng(4000 + b["seed"] * 11 + sum(map(ord, b["id"])))
    S.rng = rng
    poly, W = sides(S, b)
    ch = S.chunk(b["poly"], 40)
    n = b["floors"]
    fl = max(float(S.plan.y(*p)) for p in poly) + 0.12
    H0, H = 4.7, 3.85
    T = fl + H0 + (n - 1) * H
    y1 = fl + H0
    close = not b["id"].startswith("equi")
    tint = hue(COLORS[b.get("color", "ochre")], rng)
    base = np.array(hexrgb(rng.choice(["#a99f8c", "#b3a489", "#a09483", "#b8a78b"]))) if rng.random() < 0.6 else np.array(tint) * 0.90
    age = float(rng.uniform(0.25, 0.5))
    stone = rng.choice(STONES)
    shut = ["#2f4634", "#38523f", "#46382b", "#4b3b2c", "#2b4236", "#554c3f"][rng.integers(6)]
    own_ = b.get("color", "ochre") in COAT
    iron = IRON[rng.integers(len(IRON))]
    hood = rng.permutation(["ped", "hood", "flat"])
    quoin = rng.random() < 0.6
    door = SHUTTER[rng.integers(1, 5)]
    tint, base, stone, shut, door = coat(b) if own_ else (tint, base, stone, shut, door)
    ww = round(rng.uniform(1.08, 1.2), 1) + 0.05
    pitch = rng.uniform(2.85, 3.3)
    rustic = rng.random() < 0.5
    foot = ("render", "paint", "trav")[int(rng.integers(3))]
    pl = fl + rng.uniform(0.72, 1.12)
    states = ["shut", "ajar", "open", "one", "flap", "flap1", "crook"]
    odds = [0.24, 0.17, 0.20, 0.09, 0.17, 0.09, 0.04]
    for i, a, U, w, N, kind, by in W:
        o = Wall(S, ch, a, U, w, N, tint, age, rng.uniform(0, 40, 2), 7 if kind in ("front", "side") else 2.5)
        y0 = min(o.g0, o.g1) - 0.4
        if i == b.get("blind"):
            blind.side(S, o, T, rng)
            continue
        if kind == "party":
            if T + 0.5 > by + 0.2:
                skin.wall(o, by - 0.3, T + 0.5, tint=shade("#a99f8f", rng), eaves=True)
            continue
        if kind == "back":
            if shown(S, b, a, U, w, N):
                yard(S, b, o, w, n, fl, H0, H, T, y0, shut, iron, stone, i, ("win_back2", back))
                continue
            for f in range(n):
                for u in np.arange(1.8, w - 1.2, 3.6):
                    y = fl + (0 if f == 0 else H0 + (f - 1) * H) + 1
                    o.hole(u, y, 1.0, 1.7)
                    o.part("win_back2", back, u, y, color=shut)
            skin.wall(o, y0, T + 0.3)
            continue
        if b["id"] == "equi_L15" and kind == "side":
            gone(S, b, o, w, n, fl, H0, H, T, y0, shut, stone)
            continue
        front = kind == "front"
        bays = b.get("bays") if front else None
        if not bays:
            k = max(2, round((w - 0.6) / pitch))
            bays = ["w"] * k
            if front:
                bays[k // 2] = "D"
            for _ in range(int(b.get("shop") or 0) if front else 0):
                bays[int(rng.integers(0, k))] = "S"
        nb = len(bays)
        us = [(k + 0.5) * w / nb for k in range(nb)]
        sw = 2.35
        doors = []
        for k, (u, bay) in enumerate(zip(us, bays)):
            if bay == "D":
                o.hole(u, fl - 0.1, 1.75, 3.35, 0.42)
                o.part("portone", K.portone(1.75, 3.35), u, fl - 0.1, -0.18, door)
                o.part("portal", K.surround(1.75, 3.35, "portal"), u, fl - 0.1, 0, stone)
                o.part("soglia_1.75", threshold(1.75), u, fl - 0.02, 0.02, "#a39c8d")
                o.hang("buzzer_plate", plate, u + 1.36, fl + 1.28, 0.075)
                doors.append(u)
                continue
            if bay != "w":
                o.hole(u, fl - 0.1, sw, 3.0, 0.34)
                o.part("shopframe", K.surround(sw, 3.0, "shop"), u, fl - 0.1, 0, stone)
                o.part("soglia_2.35", threshold(sw), u, fl - 0.075, 0.0, "#9d978a")
                steel = rng.choice(["#7d807c", "#6b746e", "#766a5c", "#67727a", "#85817a"])
                if bay in HERO:
                    S.anchors.setdefault("shops", []).append([bay, *(round(float(q), 3) for q in o.at(u, fl - 0.1)), round(o.yaw, 4)])
                    o.part("shop_hollow", hollow(sw, 3.0), u, fl - 0.1)
                    opened(S, o, u, fl, bay, b, rng)
                    continue
                o.part("shop_mural", mural(sw, 3.0), u, fl - 0.1, 0, "#8d8f8b") if bay == "M" else o.part(
                    "shop_half2", soffit(sw, 3.0, "half"), u, fl - 0.1, 0, steel
                ) if bay == "H" else o.part("shop_shut", K.shop(sw, 3.0, "shut"), u, fl - 0.1, 0, steel)
                if rng.random() < 0.75:
                    board(S, o, u, fl + 2.9, rng, b.get("pharmacy") and k == 0)
                for q in rng.uniform(0.75, 1.7, rng.integers(1, 3)) if bay == "S" else ():
                    cell, off, broad = int(rng.choice([8, 9, 10, 11, 6, 7])), rng.uniform(-0.45, 0.45), rng.uniform(1.1, 1.9)
                    room = sw / 2 - 0.06 - broad * 0.56  # nobody writes past the edge of the shutter, into the wall
                    S.decal(cell, o.at(u + float(np.clip(off, -room, room)), fl + q, -0.235), o.U, UP, broad, broad * 0.8)
                continue
            o.hole(u, fl + 1.55, 1.0, 1.65)
            o.part("win_g2", grille(1.0, 1.65), u, fl + 1.55, 0, iron)
            o.part("sur_g", K.surround(1.0, 1.65, "flat"), u, fl + 1.55, 0, stone)
            if rng.random() < 0.7 and pl > fl + 0.75:
                o.hole(u, fl + 0.20, 0.7, 0.36, 0.2)
                o.part("cellar2", cellar if close else K.cellar, u, fl + 0.20, 0.05, stone)
                K.cellar_back(o, u, fl + 0.20)
        low = [h for h in o.holes if h[2] < fl + 2.6]
        D = (
            skin.Damp(int(rng.integers(1e4)), rng.uniform(0.9, 1.5), rng.uniform(0.35, 0.8), cut=True, slow=0.46, dark=0.44)
            if close
            else None
        )
        close and wept(D, o, fl, y1)
        off = {"render": 0.045, "paint": 0.022, "trav": 0.05}[foot]
        ptint = {
            "render": np.array(hexrgb(rng.choice(["#776f62", "#7d7466", "#6d665c"]))),
            "paint": np.array(base) * rng.uniform(0.52, 0.68),
            "trav": np.array(hexrgb("#968b78")),
        }[foot]
        ptint = plinth(ptint, base)
        o.foot = light(ptint) / light(base)
        pmat = {"render": "cement", "paint": "plaster", "trav": "slab"}[foot]
        A = skin.wall(o, y0, pl, pmat, ptint, damp=D, fine=pl, off=off, foot=0.15)
        _, x, past, *_ = o.skirts[-1]
        for x0, x1 in sorted((h[0], h[1]) for h in o.holes if h[2] < pl < h[3]) + [(past, past)]:
            if x0 - x > 0.08:
                S.bag.sweep(
                    ch,
                    pmat,
                    [o.at(x, pl), o.at(x0, pl)],
                    [(off, 0), (off - 0.012, 0.022), (-0.002, 0.04)],
                    side=N,
                    tint=(*np.clip(ptint * 0.88, 0, 1), age),
                    dens=6,
                    uv0=o.uvo,
                )
            x = x1
        B = skin.wall(
            o,
            pl,
            y1 - 0.12,
            "plaster",
            base,
            damp=D,
            fine=fl + 2.5,
            courses=(0.46, 0.024) if rustic else None,
            foot=0.12,
            step=None if rustic else 0.8,
        )
        o.levels = [fl + H0 + (f - 1) * H for f in range(1, n)]
        # above
        out_ = len(us) // 2 if kind == "side" and b["id"] in SEEN[4:] else -1
        bleach = np.random.default_rng([b["seed"], i, 60])
        green = shut
        for f in range(1, n):
            yf = fl + H0 + (f - 1) * H
            hg = 2.15 if f < n - 1 or n < 4 else 1.75
            hg = 2.3 if f == 1 else hg
            kindw = hood[0] if f == 1 else hood[1] if f == 2 else "flat"
            far = f > 1 or not close
            lod = "~" if far else ""
            for k, u in enumerate(us):
                st = rng.choice(states, p=odds)
                shut = faded(green, bleach)
                if k == out_:
                    st = "ajar" if f % 2 else "open"
                    o.hole(u, yf + 0.06, ww, 2.6)
                    o.part(f"wF_{ww}_{st}2.6", window(ww, 2.6, st, far), u, yf + 0.06, 0, shut)
                    o.part(f"sF_{ww}_2.6", K.surround(ww, 2.6, "flat"), u, yf + 0.06, 0, stone)
                    balcony(o, u, yf, 2.4, rng, iron, stone, pots=False)
                    continue
                if front and f == 1 and (bays[k] == "D" or b.get("balcony") == k) and (rng.random() < 0.8 or "balcony" in b):
                    st = "open" if rng.random() < 0.5 else "ajar"
                    o.hole(u, yf + 0.06, ww, 2.95)
                    o.part(f"wF_{ww}_{st}", window(ww, 2.95, st, far), u, yf + 0.06, 0, shut)
                    o.part(f"sF_{ww}_{kindw}", K.surround(ww, 2.95, kindw), u, yf + 0.06, 0, stone)
                    balcony(o, u, yf, 2.4, rng, iron, stone)
                    continue
                if front and b.get("lean") == [f, k]:
                    folk(S, "window", o.at(u, yf + 0.95 + 0.03 - 0.855, -0.22), o.yaw)
                    st = "open"
                name = f"w_{ww}_{hg}_{st}{lod}"
                o.hole(u, yf + 0.95, ww, hg)
                o.part(
                    name if not front or b.get("lean") != [f, k] else name + "_out",
                    window(ww, hg, st, far) if not front or b.get("lean") != [f, k] else wide(ww, hg),
                    u,
                    yf + 0.95,
                    0,
                    shut,
                )
                o.part(f"s_{ww}_{hg}_{kindw}", K.surround(ww, hg, kindw), u, yf + 0.95, 0, stone)
                if front and b.get("lean") == [f, k]:
                    continue
                if st in ("open", "ajar") and rng.random() < 0.30:
                    rng.integers(1, 5)
                    K.laundry(S, o.name, o.at, o.yaw, u, yf + 0.85, 0.16)
                elif st not in ("flap", "flap1") and rng.random() < 0.12:
                    [
                        potted.put(S, o.at(u + q, yf + 0.97, 0.02), o.yaw + 9 * q, 0.62, rng, potted.pick(rng, True))
                        for q in ((-0.3, 0.05, 0.32) if f < 3 else (0.05,))
                    ]
        shut = green
        weather(o, y1 - 0.12, T, tint, us, ww, front or b["id"] in SEEN)
        o.band(
            y1 - 0.16,
            [(0, 0), (0.05, 0.02), (0.07, 0.12), (0.16, 0.17), (0.17, 0.27), (0.03, 0.31), (0, 0.32)],
            col=stone,
            mask=(0.25, 0, 0.3, 0),
            worn=close,
        )
        o.band(y1 + 0.82, [(0, 0), (0.05, 0.015), (0.055, 0.09), (0, 0.11)], col=stone, mask=(0.2, 0, 0, 0))
        for f in range(2, n):
            o.band(
                fl + H0 + (f - 1) * H - 0.03,
                [(0, 0), (0.045, 0.015), (0.05, 0.12), (0, 0.14)],
                col=stone if rng.random() < 0.6 else tint,
                mask=(0.2, 0, 0, 0),
                dens=4,
            )
        o.band(
            T - 0.62,
            [
                (0, 0),
                (0.05, 0.01),
                (0.055, 0.22),
                (0.10, 0.25),
                (0.11, 0.40),
                (0.16, 0.44),
                (0.56, 0.50),
                (0.60, 0.62),
                (0.68, 0.74),
                (0.69, 0.84),
                (0.62, 0.87),
                (0, 0.98),
            ],
            col=stone,
            mask=(0.35, 0, 0.4, 0),
            dens=5,
        )
        mo = max(3, round(w / 0.62))
        [o.part("modillion", K.modillion, (k + 0.5) * w / mo, T - 0.16, 0, stone) for k in range(mo)]
        if quoin:
            o.trims += [(0, 0.62, y1, T, "quoin"), (w - 0.62, w, y1, T, "quoin")]
            for x, sg in ((0, 1), (w, -1)):
                for q in range(int((T - 0.7 - y1 - 0.2) / 0.46)):
                    l = 0.62 if q % 2 else 0.4
                    o.box(x + sg * l / 2, y1 + 0.4 + q * 0.46, 0.012, l, 0.42, 0.05, col=stone, bevel=0, faces="fudlr", dens=4)
        if front:
            S.bag.quad(
                ch, "plaster", o.at(w - 0.10, y0, -0.03), U, UP, 0.22, T - y0, tint=(*np.clip(np.array(tint) * 0.7, 0, 1), 0.5), dens=2
            )  # two houses never quite touch: something has to be there
        life(S, o, b, A, B, D, rng, us, w / nb, doors, low, fl, pl, off, y1, T, n, H0, H, base, tint, close, front)
    top(S, ch, poly, T + 0.3, rng)


SEEN = ("scalo_L0", "volsci_L6", "volsci_R21", "volsci_L16", "equi_R11")  # the houses whose sides anybody rides past, too


def faded(c, rng):
    """One colour for the whole house, says the rule. Then every flat paints its own when it can, and the sun does the rest."""
    q = np.array(hexrgb(c))
    q = q * rng.uniform(0.72, 1.30)
    g = q.mean()
    q = q + (g * 1.25 - q) * max(0, rng.normal(0.16, 0.22))
    return "#%02x%02x%02x" % tuple(int(np.clip(v, 0.03, 0.9) * 255) for v in q)


def gone(S, b, o, w, n, fl, H0, H, T, y0, shut, stone):
    """The house next door fell in the summer of 1943 and nobody built it again. Its rooms are still on the wall: the colour each family had chosen, the tiles of
    the kitchens, a dark line where every floor went in, the stairs climbing to nothing, the soot of the chimneys. The few windows were opened later."""
    rng = np.random.default_rng([b["seed"], 1943])
    D = skin.Damp(b["seed"], 0.9, 0.5, 0.5, True, slow=0.42, dark=0.38)
    D.splash = 0.40, 0.3
    o.tint = (0.50, 0.445, 0.36)
    o.age = 0.8
    lev = [fl + 4.1 + 3.55 * k for k in range(n - 1)]
    roof = lev[-1] + 0.4
    o.levels = lev
    for u, f, big in ((w * 0.80, n - 1, 1), (w * 0.80, 2, 0), (w * 0.30, n - 1, 0), (w * 0.55, 1, 1)):
        y = fl + H0 + (f - 1) * H + 1.05
        q = (1.0, 1.7) if big else (0.6, 0.95)
        o.hole(u, y, *q, 0.24)
        o.part("win_back2", back, u, y, color=faded(shut, rng)) if big else o.part(
            "win_bath", K.window(0.6, 0.95, "plain", 0.24), u, y, 0, shut
        )
        o.part(f"sill_{q[0]}", K.sill(q[0]), u, y, 0, stone)
        for e in (-0.5, 0.5):
            D.run(u + e * q[0], y - 0.05, rng.uniform(0.8, 2.2), rng.uniform(0.06, 0.12), rng.uniform(0.3, 0.55))
    for _ in range(5):
        D.run(rng.uniform(0.4, w - 0.4), T - 0.05, rng.uniform(1.6, 5.5), rng.uniform(0.14, 0.40), rng.uniform(0.28, 0.5))
    walls = [0.5, w * 0.27, w * 0.56, w - 1.1]
    [D.run(u, roof - 0.2, 4.6, 0.34, 0.5) for u in (walls[1] + 0.7, walls[2] + 0.8)]  # the soot of the flues came through
    C = skin.wall(o, y0, T, damp=D, fine=T - 0.1, step=1.5, eaves=True)
    lay = lambda g, m, c, out, tear=0.05: C.lay(
        C.free(Polygon(skin.ragged(g.exterior, rng, tear, 0.30)).buffer(0), 0.06), m, c, out, 0.85, 1.7
    )
    hues = [(0.50, 0.60, 0.52), (0.72, 0.52, 0.46), (0.48, 0.57, 0.66), (0.76, 0.66, 0.42), (0.74, 0.70, 0.60), (0.62, 0.50, 0.52)]
    last = None
    for f, y in enumerate([fl + 0.2] + lev[:-1]):
        for a, c in zip(walls[1:-1] if f == 0 else walls[1:], walls[2:]):
            last = int(rng.choice([k for k in range(6) if k != last]))
            top = lev[f] - 0.22
            lay(
                sbox(a + 0.07, y + 0.16, c - 0.07, top - rng.uniform(0.05, 0.3)),
                "plaster",
                np.array(hues[last]) * rng.uniform(0.68, 0.80) + np.array(o.tint) * 0.24,
                0.004,
            )
            if a == walls[2]:
                u = a + 0.5
                lay(
                    sbox(u, y + 0.2, u + 1.5 + 0.25 * (f % 2), y + 1.35 + 0.1 * (f % 2)), "plaster", (0.70, 0.70, 0.65), 0.009, 0.02
                )  # the tiles over the sink: kitchens stand one on the other, like the pipes
            for _ in range(int(rng.integers(1, 4)) if f else 0):
                C.flake(
                    skin.lost(
                        rng.uniform(a + 0.2, c - 0.2), rng.uniform(y + 0.2, top - 0.8), rng.uniform(0.7, 2.1), rng.uniform(0.5, 1.5), rng, 8
                    ).intersection(sbox(a + 0.1, y + 0.2, c - 0.1, top - 0.1)),
                    rng,
                    (("brick", (0.62, 0.60, 0.56)),),
                    lip=0.010,
                )
    for y in lev:
        [
            lay(sbox(e, y - 0.14, min(e + d, w - 1.05), y + 0.10), "cement", (0.33, 0.29, 0.24), 0.010, 0.05)
            for e, d in ((0.45, w * 0.36), (w * 0.42, w * 0.3), (w * 0.74, 9))
            if rng.random() < 0.85
        ]  # where the floors went in
    for a in walls[1:-1]:
        lay(sbox(a - 0.08, fl, a + 0.08, lev[-2]), "cement", (0.44, 0.40, 0.35), 0.008, 0.03)
    for f, y in enumerate([fl + 0.1] + lev[:-2]):  # the stairs, one flight a floor, one this way and one that
        a, c = walls[0] + 0.1, walls[1] - 0.15
        a, c = (a, c) if f % 2 else (c, a)
        m = 9
        h = (lev[f] - y) / m
        P = [(a, y)]
        for k in range(m):
            u = a + (c - a) * k / m
            P += [(u, y + h * (k + 1)), (a + (c - a) * (k + 1) / m, y + h * (k + 1))]
        g = Polygon(P + [(c, y + h * m - 0.34), (a, y - 0.30)]).buffer(0)
        [C.lay(C.free(q, 0.06), "cement", (0.36, 0.33, 0.29), 0.012, 0.9, 1.0) for q in getattr(g, "geoms", [g])]
    for u in (walls[1] + 0.7, walls[2] + 0.8):
        lay(
            sbox(u - 0.19, lev[0] + 0.5 + 2.2 * rng.random(), u + 0.19, roof - 0.1), "cement", (0.25, 0.225, 0.195), 0.013, 0.03
        )  # flues, open like a cut vein
    ridge = lambda u: roof + 1.0 - 1.4 * abs(u - w * 0.46) / (w * 0.46)
    for a, c in ((0.3, w * 0.19), (w * 0.24, w * 0.46), (w * 0.46, w * 0.63), (w * 0.70, w - 0.9)):
        lay(
            Polygon([(a, ridge(a)), (c, ridge(c)), (c, ridge(c) + 0.24), (a, ridge(a) + 0.24)]), "cement", (0.23, 0.21, 0.185), 0.015, 0.03
        )  # what is left of the tar that kept the rain out of the joint with the roof
    o.band(
        T - 0.30,
        [(0, 0), (0.06, 0.01), (0.08, 0.14), (0.20, 0.18), (0.21, 0.34), (0.18, 0.37), (0, 0.60)],
        col=stone,
        mask=(0.35, 0, 0.4, 0),
        dens=4,
    )


def weather(o, y0, T, tint, us, ww, seen):
    """The storeys above the shops. The sun eats the paint by the room and not by the hand, every sill cries from its two corners, the gutter
    leaks where it is joined, and who had scaffolding up for a window painted round the window. Without all this a front in the sun is a sheet of paper."""
    if not seen:
        skin.wall(o, y0, T, "plaster", eaves=True, foot=0)
        return
    rng = np.random.default_rng(int(abs(o.O[0] * 31 + o.O[2] * 47)) + 11)
    D = skin.Damp(int(rng.integers(1e4)), 0.02, 0, cut=True, slow=0.62)
    g = min(o.g0, o.g1)
    up = [h for h in o.holes if h[2] > y0 + 0.3]
    for i in rng.permutation(len(up))[: max(3, len(up) * 4 // 5)]:
        h = up[i]
        D.run(h[0 if rng.random() < 0.5 else 1], h[2] - 0.06 - g, rng.uniform(0.7, 1.9), rng.uniform(0.07, 0.13), rng.uniform(0.40, 0.68))
    for _ in range(int(rng.integers(2, 4))):
        D.run(rng.uniform(0.3, o.w - 0.3), T - 0.1 - g, rng.uniform(1.6, 4.5), rng.uniform(0.14, 0.34), rng.uniform(0.30, 0.52))
    C = skin.wall(o, y0, T, "plaster", tint, damp=D, fine=T - 0.1, step=1.15, eaves=True, foot=0)
    base = np.array(tint)
    for i in rng.permutation(len(up))[
        : int(rng.integers(2, 5))
    ]:  # where a sill was mended: a hand of newer paint under it, or cement that nobody painted, with the edge that a trowel leaves
        h = up[i]
        y_ = h[2] - rng.uniform(0.18, 0.30)
        a_, b_ = h[0] - rng.uniform(-0.3, 0.5), h[1] + rng.uniform(-0.3, 0.6)
        q = Polygon(skin.ragged(sbox(a_, max(y0 + 0.4, y_ - rng.uniform(0.4, 0.95)), b_, y_).exterior, rng, 0.035, 0.30)).buffer(0)
        grey = rng.random() < 0.3
        C.lay(
            C.free(q, 0.16),
            "cement" if grey else "plaster",
            np.clip(
                base * 0.45 + np.array((0.53, 0.50, 0.45)) * 0.50 if grey else base * rng.uniform(0.86, 1.07) + rng.normal(0, 0.005, 3),
                0.05,
                0.92,
            ),
            0.004,
            0.4,
            0.9,
        )
    for _ in range(int(rng.integers(1, 3))):
        C.flake(
            skin.lost(
                rng.uniform(0.8, o.w - 0.8), rng.uniform(y0 + 0.6, T - 2.2), rng.uniform(0.5, 1.2), rng.uniform(0.4, 1.0), rng, 6
            ).intersection(sbox(0.05, y0 + 0.5, o.w - 0.05, T - 0.8)),
            rng,
            (("cement", tuple(base * 0.28 + np.array((0.52, 0.49, 0.44)) * 0.68)),),
            lip=0.012,
        )


def hollow(w, h):
    """The hole of a shop that is open: its room is a model of its own (tools/blender/volsci/shops.py), this is only the casing of the shutter."""

    def b(p):
        p.box((0, h - 0.16, -0.12), (w, 0.32, 0.22), rough=0.6, tint=col("#77756e"), own=0, faces="fd", grime=0.9)
        for x in (-1, 1):
            p.box(
                (x * (w / 2 - 0.02), h / 2, -0.12),
                (0.045, h, 0.07),
                rough=0.5,
                metal=0.3,
                tint=col("#77756e"),
                own=0,
                faces="lrf",
                grime=0.9,
            )

    return b


def wide(w, h):
    """The one window that is really open, leaves and glass, because somebody is at it."""

    def b(p):
        for s in (-1, 1):
            leaf(p, w / 2, h - 0.025, 0.025, 2.96, s, 0.066)
            K_ = col("#d9d2c0")
            a = 1.9
            U = v3(-s * np.cos(a), 0, -np.sin(a))
            O = v3(s * (w / 2 - 0.05), 0, -0.19)
            p.box(O + U * 0.03 + Y * h / 2, (0.05, h, 0.05), tint=K_, own=0)
            p.box(O + U * (w / 2 - 0.06) + Y * h / 2, (0.05, h, 0.05), tint=K_, own=0)
        d = 0.9
        dark = lambda c: dict(tint=c, own=0, rough=0.95, grime=0)
        p.quad((-w / 2 - 0.5, -0.2, -0.2 - d), X, Y, w + 1, h + 0.4, **dark((0.13, 0.115, 0.10, 0.5)))
        p.quad((-w / 2, 0, -0.2), -Z, Y, d, h, N=X, **dark((0.23, 0.20, 0.17, 0.5)))
        p.quad((w / 2, 0, -0.2 - d), Z, Y, d, h, N=-X, **dark((0.19, 0.17, 0.145, 0.5)))
        p.quad((-w / 2, h, -0.2 - d), X, Z, w, d, N=-Y, **dark((0.20, 0.18, 0.16, 0.5)))

    return b


NAMES = {"FARMACIA": 0, "BAR": 1, "FORNO": 2, "FERRAMENTA": 3, "TIPOGRAFIA": 4, "TRATTORIA": 5, "BICICLETTE": 6, "MERCERIA": 7}


def board(S, o, u, y, rng, pharmacy=False, k=None):
    k = k if k is not None else 0 if pharmacy else int(rng.choice([3, 4, 5, 7]))
    o.box(
        u,
        y + 0.74,
        0.06,
        2.3,
        0.56,
        0.08,
        "sill",
        rng.choice(["#2f4a3c", "#4d2822", "#2d3a4d", "#5e5036", "#b9b19d"]) if not pharmacy else "#c9c5b9",
        0.3,
        dens=6,
    )
    S.sign(o, k, u, y + 0.74, 2.2, 0.55, 0.105)


def life(S, o, b, A, B, D, rng, us, bw, doors, low, fl, pl, off, y1, T, n, H0, H, base, tint, close, front):
    """A hundred and thirty years of whoever had a pipe to run, a wire to hang, something to write."""
    w, ch = o.w, o.ch
    mid = [u + bw / 2 for u in us[:-1]]
    clear = lambda u, q, y, h: (
        not any(k[0] - 0.30 < u + q and u - q < k[1] + 0.30 and y - 0.05 < k[3] + 0.3 and y + h + 0.05 > k[2] - 0.3 for k in low)
    )
    for u in (0.24, w - 0.24):
        if rng.random() < 0.75:
            y = fl + 2.2
            while y < T - 0.9:
                l = min(3.0, T - 0.75 - y)
                o.part(f"pipe_{l:.1f}", K.pipe(round(l, 1)), u, y, 0.02, "#83766a")
                y += l
            g = (o.g0 if u < 1 else o.g1) + 0.12
            o.part("pipe_foot", ironfoot, u, g, off * 0.7, probe=o.at(u, fl + 2.8, 0.27))
            g + 2.2 < fl + 2.19 and o.part("pipe_2.2", K.pipe(2.2), u, fl, 0.02, "#57504a")
            D and D.run(u, fl + 2, 1.9, 0.16, 0.30)
    if not close:
        return
    seen = front or b["id"] in SEEN
    for y in (y1 + 0.56, y1 - 0.55):
        if seen and rng.random() < 0.8:
            k = max(1, round(w / 3.2))
            [
                o.part(f"pipecable{q}", cable(3.2, q), j * w / k, y, 0.0, scale=(w / k / 3.2, 1, 1))
                for j in range(k)
                for q in [int(rng.integers(3))]
            ]
    free = [u for u in mid if clear(u, 0.3, fl, 2.4)]
    rng.shuffle(free)
    if free:
        u = free[0]
        g = o.g0 + (o.g1 - o.g0) * u / w
        o.part("pipegas_foot", gasfoot, u, g + 0.1, off * 0.6)
        y = g + 2.7

        while y < T - 1.4:
            l = round(min(3.0, T - 1.2 - y), 1)
            o.part(f"pipegas{l}", gas(l), u, y, 0.0)
            y += l
        o.part("pipegas_end", gasend, u, y, 0.0)
        k = int(rng.integers(6))
        o.hang(f"meter_k{k}", cabinet(k), u + 0.12, fl + rng.uniform(0.62, 0.9), 0.0)
    for u in free[1 : 3 if front else 2]:
        k = int(rng.integers(6)) if front else 2 * int(rng.integers(2))
        rng.random() < 0.5 and o.hang(f"meter_k{k}", cabinet(k), u - 0.3, fl + rng.uniform(0.7, 1.15), 0.0)
        o.hang("meter_box", jbox, u + 0.1, fl + rng.uniform(2.3, 2.7), 0)
    # every box has its wire: it comes down the wall in a grey conduit from the bundle under the cornice. One piece, so that the box cannot slide away from it
    if seen:
        own = np.random.default_rng(int(abs(o.O[0] * 53 + o.O[2] * 71)) + 3)
        for u in free[1:4]:
            l = round(float(own.choice([1.5, 1.7, 1.9])), 1)
            k = int(own.integers(3))
            o.hang(f"drop_{l}_{k}", drop(l, k), u - 0.3 + own.uniform(-0.1, 0.1), y1 - 0.55 - l, 0)
    for u in mid:
        if rng.random() < 0.16:
            o.hang("aircon", K.aircon, u, fl + H0 + rng.integers(0, n - 1) * H + 1.1)
    # mended, painted over, mended again
    lum = float(
        np.mean(base)
    )  # in the rain all of it gets twice as dark: painted any darker than this, a missing piece of plaster looks like a hole
    # what comes out under it is the same wall, twenty years dirtier: half way between the paint and the render. Bricks show only where the hole is old and deep
    half = lambda c, k: np.array(c) * rng.uniform(0.95, 1.05) * 0.68 + np.asarray(k)[:3] * 0.84 * 0.32
    under = [("cement", half((0.52, 0.485, 0.435), base)), ("brick", np.array((0.86, 0.82, 0.78)))]
    back = [("cement", half((0.50, 0.47, 0.42), A.tint))]
    for _ in range(int(rng.integers(1, 4))):  # the town hall paints over names, never with the right colour
        q, h = rng.uniform(0.9, 2.6), rng.uniform(0.7, 1.3)
        u = rng.uniform(0.6, w - 0.6)
        g = B.free(sbox(u - q / 2, max(pl + 0.05, fl + 0.9), u + q / 2, fl + 1.0 + h), 0.26)
        B.lay(
            g,
            "plaster",
            np.clip(np.array(base) * rng.uniform(0.88, 1.12) + rng.normal(0, 0.007, 3), 0, 1),
            0.0035,
            age=0.3,
            mask=(0, 0.1, 0, 0),
        )
    # plaster falls where the water is: at the foot, and next to a pipe that leaks
    wet = [(q[0] + q[1]) / 2 for q in o.pipes] + [0, w]
    spots = [u for u in np.arange(0.5, w - 0.4, 0.55) if clear(u, 0.25, pl, 0.6)]
    spots.sort(key=lambda u: min(abs(u - q) for q in wet) + rng.uniform(0, 1.2))
    for u in spots[: int(rng.integers(3, 5)) if seen else 1]:
        B.flake(
            skin.lost(u, pl + 0.03, rng.uniform(0.6, 1.9), rng.uniform(0.35, 1.05), rng, int(rng.integers(5, 13))).buffer(-0.01),
            rng,
            under if rng.random() < 0.3 else under[:1],
            lip=0.017 if seen else 0.011,
        )
    for u in spots[4:7] if seen else ():
        if min(abs(u - q) for q in wet) < 0.7:
            B.flake(
                skin.lost(u, fl + rng.uniform(1.4, 2.0), rng.uniform(0.3, 0.6), rng.uniform(0.3, 0.7), rng, 4), rng, under[:1], lip=0.015
            )
    for u in spots[-2:] if seen else ():
        A.flake(
            skin.lost(
                u, fl + rng.uniform(-0.05, 0.1), rng.uniform(0.5, 1.5), rng.uniform(0.2, 0.45), rng, int(rng.integers(4, 9))
            ).intersection(sbox(0, fl - 0.1, w, pl - 0.03)),
            rng,
            back,
            lip=0.013,
        )
    for _ in range(rng.poisson(w * (0.34 if front else 0.5))):
        t = int(rng.choice([8, 9, 10, 11, 6, 7, 12, 13], p=[0.2, 0.2, 0.17, 0.17, 0.05, 0.05, 0.09, 0.07]))
        q = rng.uniform(0.6, 1.7) if t < 12 else rng.uniform(0.5, 0.7)
        h = q * (0.8 if t < 12 else 1.35)
        u, y = rng.uniform(q / 2 + 0.4, w - q / 2 - 0.4), fl + (rng.uniform(0.75, 1.7) if t < 12 else rng.uniform(1.35, 1.7))
        if clear(u, q / 2, y - h / 2, h):
            B.tag(t, u, y, q, h, (pl, off))
    # one name calls another: they crowd on the same piece of wall, at the height of an arm, and leave the next one clean
    # and on every shutter that is down, and on the corners where nobody lives behind the wall. A phone keeps the ones above and does without these (`desk`)
    S.desk = "rich_" if ch[:5] != "rich_" else ""
    many = np.random.default_rng(int(abs(o.O[0] * 91 + o.O[2] * 37)) + 5)
    if seen or front:
        for x in (0.55, w - 0.55):
            for _ in range(int(many.integers(2, 5))):
                q = many.uniform(0.55, 1.25)
                u, y = (
                    float(np.clip(x + many.normal(0, 0.3), q / 2 + 0.05, w - q / 2 - 0.05)),
                    fl + float(np.clip(many.normal(1.1, 0.4), 0.5, 1.9)),
                )
                clear(u, q / 2 - 0.3, y - q * 0.4, q * 0.8) and B.tag(int(many.choice([8, 9, 10, 11])), u, y, q, q * 0.8, (pl, off))
        x = 0.9
        while x < w - 0.9:
            for q in (many.uniform(0.6, 1.4), many.uniform(0.5, 0.9), 0.5):  # where a big one has no room, a small one under the window
                y = fl + float(np.clip(many.normal(1.15 if q > 0.9 else 0.8, 0.38), 0.30, 1.95))
                if clear(x, q / 2 - 0.28, y - q * 0.4, q * 0.8):
                    B.tag(int(many.choice([8, 9, 10, 11, 8])), x, y, q, q * 0.8, (pl, off))
                    break
            x += many.exponential(0.72) + 0.22
        for h_ in o.holes:
            if h_[2] < fl + 0.1 and h_[1] - h_[0] > 2.2 and not any(b_ in HERO for b_ in (b.get("bays") or ()) if front):
                for _ in range(int(many.integers(1, 4))):
                    q = many.uniform(0.7, 1.6)
                    S.decal(
                        int(many.choice([8, 9, 10, 11])),
                        o.at((h_[0] + h_[1]) / 2 + many.uniform(-0.45, 0.45), fl + many.uniform(0.6, 1.7), -0.232),
                        o.U,
                        UP,
                        q,
                        q * 0.8,
                    )
    S.desk = ""
    if seen or front:  # posters between one window and the next, above the plinth, where the hand of whoever glues them arrives
        from .walls import story

        x, room = 0.55, []
        for a_, b_ in sorted((h_[0] - 0.32, h_[1] + 0.32) for h_ in o.holes if h_[2] < pl + 1.3 and h_[3] > pl + 0.1) + [(w - 0.55, w)]:
            a_ - x > 0.85 and room.append((x, a_))
            x = max(x, b_)
        for a_, b_ in room:
            if many.random() < 0.85 and not any(q[0] < b_ and q[1] > a_ for q in o.pipes):
                story(
                    S,
                    ("rich_" if ch[:5] != "rich_" else "") + ch,
                    o.O + o.U * 0,
                    o.U,
                    o.N,
                    w,
                    lambda u: pl - 0.52,
                    B.y0,
                    pl + 1.9,
                    B.chart,
                    np.array(base),
                    "plaster",
                    o.uvo,
                    only=(a_, b_),
                )
    calls = [u for u in np.arange(0.7, w - 0.6, 0.45) if clear(u, 0.35, fl + 0.9, 0.9)]
    rng.shuffle(calls)
    for u0 in calls[: 2 if front else 1] if seen or front else ():
        for _ in range(int(rng.integers(3, 6))):
            q = rng.uniform(0.35, 0.95)
            u, y = (
                float(np.clip(u0 + rng.normal(0, 0.38), q / 2 + 0.1, w - q / 2 - 0.1)),
                fl + float(np.clip(rng.normal(1.35, 0.28), 0.7, 2.0)),
            )
            if clear(u, q / 2 - 0.2, y - q * 0.4, q * 0.8):
                B.tag(int(rng.choice([8, 9, 10, 11, 10, 8])), u, y, q, q * 0.8, (pl, off))
    if S.night:
        return


AWNING = {"forno": "#8f4a35", "bar": "#3d5c4a", "bici": None}


def folk(S, name, at, yaw):
    S.anchors.setdefault("people", []).append([name, *(round(float(q), 3) for q in at), round(float(yaw), 4)])


def opened(S, o, u, fl, kind, b, rng):
    """A shop that is open shows it: its name in relief, an awning, and half of its things out on the pavement."""
    text = {"forno": "FORNO", "bar": "BAR", "bici": "BICICLETTE"}[kind]
    back, ink = {
        "forno": ("#3a1f14", (0.93, 0.84, 0.62, 0.5)),
        "bar": ("#23392f", (0.83, 0.78, 0.66, 0.5)),
        "bici": ("#c4b897", (0.10, 0.16, 0.24, 0.5)),
    }[kind]
    h = min(0.34, 2.05 / letters.measure(text, 0.32))
    S.bag.box(
        "square",
        "prop",
        o.at(u, fl + 3.60, 0.055),
        o.U,
        UP,
        o.N,
        (2.5, 0.54, 0.07),
        bevel=0.012,
        tint=(*hexrgb(back), 0.5),
        mask=(0.5, 0, 0, 0.6),
        dens=9,
        faces="udlrf",
    )
    letters.write(
        S.bag, "square", text, o.at(u, fl + 3.60, 0.06), o.U, o.N, h, deep=0.007, tint=ink, mask=(0.55, 0, 0, 0.3), dens=34, gap=0.32
    )  # a street is read at a slant: letters that stood out by three centimetres showed their sides there, and one filled the gap to the next
    if AWNING[kind]:
        o.part("awning_deep", K.awning, u, fl + 3.12, 0.10, scale=(0.84, 0.72, 0.78), color=AWNING[kind])
    g = lambda du, out: o.at(u + du, fl - 0.01, out)
    put = lambda n, bld, du, out, yaw=0.0, sc=1, c="#ffffff", dy=0.0: S.parts.place(
        n, bld, g(du, out) + UP * dy, o.yaw + yaw, sc, c, rng.random()
    )
    dry = b["id"].startswith("scalo")
    if kind == "forno":
        put("boards", cards, -1.45, 0.06, 0)
        put("easel", easel, -1.0, 0.95, 0.35)
        put("crate", K.crate, 1.55, 0.32, 0.1)
        put("crate", K.crate, 1.57, 0.33, -0.05, dy=0.30)
        if dry:
            folk(S, "baker", g(1.22, 0.62), o.yaw + 0.55)
    if kind == "bar":
        for k, du in enumerate((0.95,) if dry else (0.95, -1.55)):
            put("cafetable", table, du, 0.92, 0.3 + k)
            a = 0.66
            for sg in (-1, 1):
                put("cafechair", chair, du + sg * a, 0.92 + (0.06 if k else -0.02) * sg, -sg * np.pi / 2 + rng.normal(0, 0.05), c="#7a3b2c")
        if dry:
            folk(S, "teller", g(0.95 - 0.64, 0.90), o.yaw + np.pi / 2)
            folk(S, "listener", g(0.95 + 0.64, 0.96), o.yaw - np.pi / 2 + 0.25)
        put("easel", easel, 2.05, 1.35, -0.2)
        for du, out, sc in ((-1.36, 0.30, 1.7), (1.62, 0.28, 1.5)):
            potted.put(S, g(du, out), rng.uniform(0, 6), sc, rng, "pot_laurel" if du < 0 else "pot_trailing")
    if kind == "bici":
        put("bike1", campus.bike(1), -1.75, 0.34, np.pi / 2 + 0.12, c="#2f5a6b")
        put("bike0", campus.bike(0), 1.55, 0.38, np.pi / 2 - 0.1, c="#7c2c26")
        put("tyre", K.tyre, 1.25, 0.75)
        put("tyre", K.tyre, 1.27, 0.74, dy=0.09)
        put("crate", K.crate, 0.62, 1.30, 0.2)
        if dry:
            put("crate", K.crate, -0.35, 1.0, 0.5)
            folk(S, "fixer", g(-0.35, 1.0), o.yaw + 0.55)


def table(p):
    T = dict(tint=col("#3a3b39"), own=0, rough=0.55, grime=0.6)
    p.lathe([(0.0, 0.0), (0.22, 0.0), (0.20, 0.025), (0.035, 0.05), (0.028, 0.70)], 14, **T)
    p.lathe([(0.31, 0.705), (0.315, 0.72), (0.31, 0.738), (0, 0.74)], 20, tint=col("#a9a294"), own=0, rough=0.35, grime=0.5)
    for x, z in ((0.10, 0.08), (-0.12, -0.10)):
        p.lathe([(0, 0.742), (0.055, 0.742), (0.058, 0.750), (0.02, 0.748)], 10, c=(x, 0, z), tint=col("#e2dccd"), own=0, rough=0.3)
        p.lathe(
            [(0.018, 0.748), (0.028, 0.765), (0.030, 0.795), (0.024, 0.795), (0, 0.785)],
            9,
            c=(x, 0, z),
            tint=col("#e2dccd"),
            own=0,
            rough=0.3,
        )
    p.lathe(
        [(0, 0.742), (0.045, 0.742), (0.05, 0.762), (0.04, 0.762), (0, 0.750)], 9, c=(-0.05, 0, 0.16), tint=col("#7e3327"), own=0, rough=0.4
    )
    p.box((0.02, 0.747, -0.19), (0.24, 0.010, 0.16), tint=col("#cfc9b8"), own=0, rough=0.9, faces="udlrf")


def chair(p):
    """The bentwood chair of every bar, front +Z."""
    T = dict(rough=0.5, grime=0.6)
    p.lathe([(0.0, 0.425), (0.19, 0.425), (0.205, 0.44), (0.19, 0.455), (0, 0.452)], 14, **T)
    for sx in (-1, 1):
        p.tube([(sx * 0.15, 0.44, 0.13), (sx * 0.19, 0, 0.18)], 0.013, 5, **T)
        p.tube(
            [(sx * 0.20, 0, -0.21), (sx * 0.165, 0.44, -0.15), (sx * 0.165, 0.66, -0.20), (sx * 0.13, 0.84, -0.235), (0, 0.89, -0.245)],
            0.013,
            6,
            **T,
        )
        p.tube([(sx * 0.11, 0.45, -0.15), (sx * 0.10, 0.66, -0.19), (0, 0.78, -0.22)], 0.009, 5, **T)
    p.tube([(-0.165, 0.22, 0.15), (0.165, 0.22, 0.15), (0.18, 0.22, -0.18), (-0.18, 0.22, -0.18), (-0.165, 0.22, 0.15)], 0.008, 5, **T)


def cards(p):
    """Boxes opened flat and left for a lorry that comes at night, or tomorrow."""
    rng = np.random.default_rng(6)
    for k in range(5):
        w, h, a = rng.uniform(0.45, 0.85), rng.uniform(0.6, 1.0), 0.12 + k * 0.035
        U, V = unit(v3(1, rng.normal(0, 0.05), 0)), unit(v3(0, np.cos(a), -np.sin(a)))
        W = np.cross(U, V)
        p.box(
            v3(rng.normal(0, 0.10), 0, 0.04 + 0.05 * k) + V * h / 2 + v3(0, 0, np.sin(a) * h * 0.5),
            (w, h, 0.012),
            tint=col(("#8b7a62", "#80705a", "#988468")[k % 3]),
            own=0,
            rough=0.95,
            grime=0.6,
            faces="udlrf",
            rot=(U, V, W),
        )


def easel(p):
    """The board with what there is today. Nobody can read it from the saddle, and it has not changed since Monday."""
    for s in (1, -1):
        V = unit(v3(0, 1, -s * 0.20))
        W = np.cross(X * s, V)
        p.box(v3(0, 0.42, s * 0.10), (0.50, 0.86, 0.025), tint=col("#6b4a2c"), own=0, rough=0.7, rot=(X * s, V, W), faces="udlrf")
        p.box(v3(0, 0.45, s * 0.10) + W * 0.014, (0.42, 0.70, 0.006), tint=col("#23272a"), own=0, rough=0.9, rot=(X * s, V, W), faces="f")
        [
            p.box(
                v3(x, y, s * (0.10 - 0.20 * (y - 0.45))) + W * 0.0185,
                (w, 0.022, 0.002),
                tint=col("#b9b7ad"),
                own=0,
                rough=0.95,
                rot=(X * s, V, W),
                faces="f",
                grime=0,
            )
            for x, y, w in (
                (0, 0.70, 0.24),
                (-0.05, 0.59, 0.24),
                (-0.06, 0.51, 0.22),
                (-0.03, 0.43, 0.28),
                (-0.07, 0.35, 0.20),
                (-0.05, 0.27, 0.24),
            )
        ]


def pole(kind):
    """Eight years of stickers on a post, and above them what one may not do here."""

    def b(p):
        T = dict(tint=col("#85888a"), own=0, rough=0.45, metal=0.6, grime=0.8)
        p.tube([(0, 0, 0), (0, 2.75, 0)], 0.030, 9, **T)
        p.lathe([(0.034, 2.75), (0.02, 2.775), (0, 2.78)], 9, **T)
        rng = np.random.default_rng(4)
        for k in range(9):
            y, a = rng.uniform(0.9, 1.9), rng.uniform(-1.2, 1.2)
            c = v3(np.sin(a) * 0.0315, y, np.cos(a) * 0.0315)
            p.box(
                c,
                (0.045, rng.uniform(0.04, 0.09), 0.003),
                tint=col(("#d9d4c5", "#b8443a", "#2b3f66", "#d2b13f", "#1f1f1f", "#5d8a70")[k % 6]),
                own=0,
                rough=0.5,
                rot=(v3(np.cos(a), 0, -np.sin(a)), Y, v3(np.sin(a), 0, np.cos(a))),
                faces="f",
            )
        if kind == "park":  # white letter on blue, bent by a mirror
            R = (unit(v3(1, 0.02, 0.10)), Y, unit(v3(-0.10, 0, 1)))
            p.box((0, 2.42, 0.045), (0.42, 0.62, 0.012), tint=col("#24539a"), own=0, rough=0.4, rot=R, faces="udlrfb")
            B = lambda x, y, w, h: p.box(
                v3(0, 2.44, 0.052) + R[0] * x + Y * y, (w, h, 0.004), tint=col("#e6e6e0"), own=0, rough=0.4, rot=R, faces="f"
            )
            B(-0.075, 0, 0.055, 0.32)
            B(0.02, 0.135, 0.15, 0.05)
            B(0.02, -0.02, 0.15, 0.05)
            B(0.085, 0.057, 0.055, 0.20)
            B(0, -0.235, 0.32, 0.035)
            for k in range(3):
                p.box(
                    v3(-0.10 + 0.11 * k, 2.20 + 0.05 * (k % 2), 0.055),
                    (0.07, 0.05, 0.003),
                    tint=col(("#d9d4c5", "#c0392b", "#222222")[k]),
                    own=0,
                    rough=0.5,
                    faces="f",
                )

    return b


def kerb(S):
    """What stands on the edge between who walks and who parks. Nothing in front of the painted wall: that is Luca's."""
    rng = np.random.default_rng(45)
    y = lambda x, z: float(S.plan.y(x, z)) + 0.115
    put = lambda n, b, x, z, yaw=0.0, c="#ffffff", sc=1, dy=0.0: S.parts.place(n, b, v3(x, y(x, z) + dy, z), yaw, sc, c, rng.random())
    put("pole_park", pole("park"), 4.38, 81.6, np.pi)
    put("pole_bare", pole("bare"), 4.42, 67.6, np.pi)
    put("bike2", campus.bike(2), 4.60, 67.5, 0.10, "#3d4b3f")
    put("bike1", campus.bike(1), 4.28, 67.9, np.pi - 0.16, "#6d2f2a")
    for x, z, c in (
        (5.9, 98.7, "#1f2021"),
        (5.85, 99.1, "#1f2021"),
        (4.6, 76.55, "#b7b5ac"),
        (4.75, 125.9, "#1f2021"),
        (4.62, 126.3, "#3b4a5a"),
    ):
        put("bag", K.bag, x, z, rng.uniform(0, 6), c, rng.uniform(1.5, 2.1))
    put("boards", cards, 6.02, 131.9, -np.pi / 2)
    put("boards", cards, 6.0, 91.9, -np.pi / 2)
    for r, lo, hi, sides_ in (("scalo", 22, 136, (1, -1)), ("volsci", 14, 140, (1, -1)), ("arrivo", 36, 74, (1, -1))):
        R = S.plan.roads[r]
        for d in np.arange(lo, hi, 2.6):
            for sg in sides_:
                if rng.random() < 0.55:
                    q = R.at(d + rng.uniform(-1, 1), sg * (R.width / 2 - rng.uniform(0.14, 0.34)))[0]
                    t = R.at(d + 0.5, 0)[0] - R.at(d, 0)[0]
                    w = rng.uniform(0.8, 1.5)
                    S.lay(
                        int(rng.choice([4, 4, 5])),
                        *q,
                        float(np.arctan2(t[0], t[1])) + np.pi / 2 + rng.normal(0, 0.1),
                        w,
                        w * rng.uniform(0.35, 0.6),
                        0.008 + rng.random() * 0.003,
                    )
