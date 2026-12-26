# What is behind the three shop windows that are open in San Lorenzo: a bakery, a bar, somebody who mends bicycles.
#   blender -b --factory-startup -P tools/blender/volsci/shops.py -- <out.glb>
# Real rooms, three metres deep. Nothing has a texture: colour on the points, and in the second UV set how much of the light
# of the street (v, upside down) and how much of the lamps (u) each point sees, so the storm can take one and leave the other.
import bpy, sys, os, subprocess
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "street"))
from gen.mesh import Bag, UP, v3, unit, srgb2lin
from gen.parts import P, X, Y, Z, col
from gen.campus import bike

OUT = sys.argv[sys.argv.index("--") + 1]
W, H, D, FL = 2.35, 3.0, 3.3, 0.03
rng = np.random.default_rng(12)


class Room(P):
    """The hole in the wall is W by H, its foot in the middle at the origin, the street towards +Z."""

    def __init__(s, name):
        super().__init__(Bag(), name)
        s.lamps = []
        s.glow = []
        s.panes = []

    def sheet(s, o, u, v, w, h, c, cell=0.3):
        u, v = unit(u), unit(v)
        s.b.panel(
            s.n,
            "prop",
            v3(*o),
            u,
            v,
            np.linspace(0, w, max(2, round(w / cell) + 1)),
            np.linspace(0, h, max(2, round(h / cell) + 1)),
            tint=(*hexc(c), 0.5),
            lm=False,
        )

    def shell(s, wall, low, floor, wide=1.46, dado=1.35):
        x0, x1 = -wide, wide
        tiles = lambda o, u, n: [s.tiled(o, u, n, dado, low), s.sheet(v3(*o) + Y * dado, u, Y, n, H - dado, wall)]
        tiles((x0, 0, -D), X, 2 * wide)
        tiles((x0, 0, -0.24), -Z, D - 0.24)
        tiles((x1, 0, -D), Z, D - 0.24)
        s.sheet((x0, FL, -0.24), X, -Z, 2 * wide, D - 0.24, floor)
        s.sheet((x0, H, -D), X, Z, 2 * wide, D - 0.24, "#d8d2c4")
        s.sheet((-W / 2, 0, -0.24), -X, Y, wide - W / 2, H, wall)
        s.sheet((wide, 0, -0.24), -X, Y, wide - W / 2, H, wall)
        s.quad((-W / 2, FL - 0.002, 0), X, -Z, W, 0.25, tint=hexc(floor))

    def tiled(s, o, u, w, h, c, a=0.20):
        """Tiles by hand: no two took the glaze in the same way, and the joints have gone dark."""
        s.sheet(o, u, Y, w, h, np.array(hexc(c)) * 0.62, 0.5)
        n = np.cross(unit(u), Y)
        nx, ny = max(1, round(w / a)), max(1, round(h / a))
        x, y = w / nx, h / ny
        for i in range(nx):
            for j in range(ny):
                s.quad(
                    v3(*o) + n * 0.004 + unit(u) * (i * x + 0.006) + Y * (j * y + 0.006),
                    u,
                    Y,
                    x - 0.012,
                    y - 0.012,
                    tint=np.clip(np.array(hexc(c)) * rng.normal(1, 0.045), 0, 1),
                )

    def lamp(s, x, y, z, c="#ffe2b0", r=0.085, cord=True):
        s.lamps.append(v3(x, y - 0.03, z))
        a = len(s.b.items.get((s.n, "prop"), []))
        s.lathe([(0, -0.10), (r * 0.8, -0.07), (r, 0), (r * 0.7, 0.07), (0, 0.10)], 10, c=(x, y, z), tint=hexc(c))
        s.glow.append(a)
        if cord:
            s.tube([(x, y + 0.08, z), (x, H, z)], 0.006, 4, tint=hexc("#2a2724"))
            s.lathe([(r * 1.7, 0.02), (r * 0.9, 0.13), (0.02, 0.16)], 10, c=(x, y, z), tint=hexc("#3f5a50"))

    def tube_light(s, x, z, l):
        a = len(s.b.items.get((s.n, "prop"), []))
        s.box((x, H - 0.12, z), (l, 0.05, 0.05), tint=hexc("#f4f8ff"), faces="udlrfb")
        s.glow.append(a)
        s.box((x, H - 0.07, z), (l + 0.1, 0.05, 0.10), tint=hexc("#c9c9c4"))
        [s.lamps.append(v3(x + q * l, H - 0.20, z)) for q in (-0.3, 0.3)]

    def pane(s, x0, x1, y0, y1, z):
        s.panes.append([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])


def hexc(h):
    return tuple(int(h.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)) if isinstance(h, str) else tuple(h)


def frame(r, x0, x1, y0, y1, c, z=-0.17, t=0.055, faces="udlrfb"):
    for x in (x0 + t / 2, x1 - t / 2):
        r.box((x, (y0 + y1) / 2, z), (t, y1 - y0, 0.06), tint=hexc(c), faces="lrfb")
    for y in (y0 + t / 2, y1 - t / 2):
        r.box(((x0 + x1) / 2, y, z), (x1 - x0 - 2 * t, t, 0.06), tint=hexc(c), faces="udfb")


def leafdoor(r, hx, side, w, h, angle, c, z=-0.17):
    """A glazed door left open towards the room, hinged at hx."""
    a = np.radians(angle)
    U = v3(np.cos(a) * -side, 0, -np.sin(a))
    N = np.cross(U, Y)
    o = v3(hx, FL, z)
    rot = (U, Y, N)
    B = lambda u, y, s: r.box(o + U * u + Y * y, s, tint=hexc(c), faces="udlrfb", rot=rot)
    B(0.035, h / 2, (0.07, h, 0.045))
    B(w - 0.035, h / 2, (0.07, h, 0.045))
    B(w / 2, 0.17, (w - 0.14, 0.34, 0.045))
    B(w / 2, h - 0.045, (w - 0.14, 0.09, 0.045))
    B(w / 2, 1.02, (w - 0.14, 0.05, 0.03))
    q = [o + U * 0.07 + Y * 0.34, o + U * (w - 0.07) + Y * 0.34, o + U * (w - 0.07) + Y * (h - 0.09), o + U * 0.07 + Y * (h - 0.09)]
    r.panes.append([tuple(k) for k in q])


CRUST = np.array([(0.72, 0.46, 0.20), (0.62, 0.36, 0.14), (0.50, 0.27, 0.10), (0.78, 0.55, 0.28)])


def loaf(r, c, l, w, h, yaw=0, cuts=3, tone=None, n=(9, 7), flour=0.25):
    """A loaf is a stone that was soft: darker on the ridge, pale where the blade went, flour on its shoulders."""
    a, b = n
    t = np.linspace(-1, 1, a)
    q = np.linspace(0, np.pi, b)
    Pp, C = [], []
    base = CRUST[rng.integers(4)] if tone is None else np.array(tone)
    k = rng.uniform(0.8, 1.12)
    ph = rng.uniform(0, 6)
    for i in t:
        s = np.sqrt(max(0, 1 - abs(i) ** 2.6))
        for g in q:
            x, y = -np.cos(g) * s * w / 2 * (1 + 0.06 * np.sin(i * 7 + ph)), np.sin(g) * (0.35 + 0.65 * s) * h * (s > 0.02)
            Pp.append((i * l / 2, y, x))
            cut = cuts and np.sin((i * cuts + 0.3 * np.cos(g)) * np.pi) > 0.80 and 0.5 < g < 2.6
            C.append(
                np.clip(
                    np.array((0.86, 0.68, 0.42))
                    if cut
                    else base * k * (1.08 - 0.35 * np.sin(g) ** 4) + flour * max(0, np.sin(g) - 0.5) * rng.random() * 0.5,
                    0,
                    0.9,
                )
            )
    F = [
        f
        for i in range(a - 1)
        for j in range(b - 1)
        for f in ((i * b + j, i * b + j + 1, (i + 1) * b + j + 1), (i * b + j, (i + 1) * b + j + 1, (i + 1) * b + j))
    ]
    Pp = np.array(Pp)
    cs, sn = np.cos(yaw), np.sin(yaw)
    R = np.array([[cs, 0, sn], [0, 1, 0], [-sn, 0, cs]])
    N = Pp / np.array([l / 2, h, w / 2]) ** 2
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]
    g = np.cross(Pp[F[len(F) // 2][1]] - Pp[F[len(F) // 2][0]], Pp[F[len(F) // 2][2]] - Pp[F[len(F) // 2][0]])
    F = F if g @ N[F[len(F) // 2][0]] > 0 else [f[::-1] for f in F]
    r.b.add(r.n, "prop", Pp @ R.T + v3(*c), N @ R.T, F, (0, 0), np.column_stack([C, np.full(len(C), 0.5)]))


def slab(r, c, l, w, tone=(0.80, 0.58, 0.28), h=0.035, red=0.0):
    """Pizza by the metre: dimples, blisters, one side always more cooked than the other."""
    a, b = 16, 8
    us, vs = np.linspace(-1, 1, a), np.linspace(-1, 1, b)
    A, B = np.meshgrid(us, vs)
    e = np.clip(np.minimum(1 - np.abs(A), 1 - np.abs(B)) / 0.12, 0, 1)
    hh = h * (0.35 + 0.65 * e) + rng.normal(0, 0.005, A.shape) * e
    Pp = np.stack([A * l / 2, hh, B * w / 2], 2).reshape(-1, 3)
    dark = rng.random(A.shape)
    C = np.array(tone) * (1.05 - 0.55 * (dark > 0.8) * rng.random(A.shape) - 0.25 * (1 - e))[..., None]
    if red:
        C = np.where(
            (e > 0.6)[..., None], np.array((0.62, 0.16, 0.06)) * (1 + 0.5 * rng.random(A.shape))[..., None] * red + C * (1 - red), C
        )
    F = [
        f
        for j in range(b - 1)
        for i in range(a - 1)
        for f in ((j * a + i, (j + 1) * a + i, (j + 1) * a + i + 1), (j * a + i, (j + 1) * a + i + 1, j * a + i + 1))
    ]
    r.b.add(r.n, "prop", Pp + v3(*c), Y, F, (0, 0), np.column_stack([np.clip(C.reshape(-1, 3), 0, 0.9), np.full(a * b, 0.5)]))


def basket(r, c, w, d, h):
    for k in range(4):
        y = h * (k + 0.5) / 4
        t = 0.9 + 0.1 * k / 3
        r.box(
            (c[0], c[1] + y, c[2] + d / 2 * t),
            (w * t, h / 4 - 0.006, 0.014),
            tint=np.array(hexc("#9c7440")) * rng.uniform(0.8, 1.1),
            faces="udf",
        )
        [
            r.box(
                (c[0] + sx * w / 2 * t, c[1] + y, c[2]),
                (0.014, h / 4 - 0.006, d * t),
                tint=np.array(hexc("#9c7440")) * rng.uniform(0.8, 1.1),
                faces="udlr",
            )
            for sx in (-1, 1)
        ]
    r.quad((c[0] - w / 2, c[1] + h * 0.5, c[2] + d / 2), X, -Z, w, d, tint=hexc("#5a3f22"))


def forno():
    r = Room("forno")
    r.shell("#c2b08f", "#c4bba6", "#7d6e5b")
    wood = "#6b4a2e"
    dx = 0.30  # window on the left, door on the right
    r.box((-0.44, 0.30, -0.17), (1.47, 0.54, 0.10), tint=hexc("#4e3524"), faces="udf")
    r.box((-0.44, 0.30, -0.118), (1.25, 0.36, 0.02), tint=hexc("#5a3e2b"), bevel=0.01)
    frame(r, -W / 2, dx, 0.57, 2.62, wood)
    frame(r, dx, W / 2, FL, 2.62, wood)
    r.pane(-W / 2 + 0.05, dx - 0.05, 0.62, 2.56, -0.17)
    leafdoor(r, W / 2 - 0.06, 1, 0.76, 2.5, 74, wood)
    r.box((-0.44, 0.60, -0.46), (1.42, 0.03, 0.52), tint=hexc("#c9c2b2"), faces="udf")
    r.box((-0.44, 1.16, -0.52), (1.38, 0.02, 0.34), tint=hexc("#a8c0b8"), faces="udf")
    [r.box((x, 0.89, -0.52), (0.02, 0.55, 0.02), tint=hexc("#b9b5aa")) for x in (-1.10, 0.22)]  # the sill, and a shelf of glass
    basket(r, (-0.86, 0.615, -0.44), 0.46, 0.34, 0.13)
    [
        loaf(r, (-0.86 + a, 0.70 + b, -0.44 + c), 0.30, 0.17, 0.12, y, 3)
        for a, b, c, y in ((-0.08, 0, 0.06, 0.3), (0.10, 0.0, -0.02, 1.2), (-0.02, 0.08, -0.02, -0.5))
    ]
    slab(r, (-0.10, 0.625, -0.42), 0.52, 0.24, (0.82, 0.62, 0.34))
    slab(r, (-0.13, 0.655, -0.45), 0.46, 0.22, (0.78, 0.55, 0.26))
    [loaf(r, (0.12 - k * 0.10, 0.615, -0.62), 0.10, 0.09, 0.065, k, 0, flour=0.4) for k in range(3)]
    [
        loaf(r, (-0.92 + k * 0.13, 1.17, -0.50 + rng.uniform(-0.03, 0.03)), 0.11, 0.10, 0.07, rng.uniform(0, 3), 1, flour=0.35)
        for k in range(4)
    ]
    [
        r.lathe([(0, 0), (0.055, 0), (0.06, 0.09), (0.05, 0.10), (0, 0.11)], 9, c=(-0.20 + k * 0.15, 1.17, -0.52), tint=c)
        for k, c in enumerate([(0.55, 0.30, 0.13), (0.80, 0.62, 0.33)])
    ]
    z = -2.05
    r.box((-0.42, 0.52, z), (2.0, 0.98, 0.60), tint=hexc("#cdc4b0"), faces="udlrf")
    r.box((-0.42, 0.30, z + 0.305), (1.9, 0.42, 0.02), tint=hexc("#8a5f3a"), bevel=0.008)
    r.box((-0.42, 1.035, z), (2.06, 0.05, 0.70), tint=hexc("#d9d5c9"), faces="udlrf")  # counter
    for x, l, red in ((-1.12, 0.50, 0), (-0.56, 0.50, 0.85), (-0.04, 0.44, 0)):
        r.box((x, 1.07, z + 0.02), (l + 0.06, 0.02, 0.40), tint=hexc("#4a4a48"))
        slab(r, (x, 1.08, z + 0.02), l, 0.34, red=red)
    r.box((0.38, 1.17, z), (0.26, 0.24, 0.30), tint=hexc("#d8d6cf"), bevel=0.02)
    r.box((0.38, 1.33, z + 0.02), (0.22, 0.10, 0.03), tint=hexc("#2c332f"))  # scales
    for x in (-1.40, -0.46, 0.48, 1.42):
        r.box((x, 1.5, -3.08), (0.05, 2.2, 0.40), tint=hexc(wood), faces="lrf")
    for y in (1.12, 1.52, 1.92, 2.32):  # bread stands in groups, and by noon half of it has gone
        r.box((0, y, -3.08), (2.84, 0.03, 0.40), tint=hexc(wood), faces="udf")
        r.box((0, y + 0.06, -2.89), (2.84, 0.025, 0.015), tint=hexc(wood))
        for b0 in (-1.36, -0.42, 0.52):
            kind = rng.integers(5)
            if kind == 0 and y > 1.2:
                continue
            m = int(rng.integers(2, 6))
            s = b0 + rng.uniform(0.03, 0.20)
            for k in range(m):
                if kind == 1:
                    loaf(r, (s + 0.10 + k * 0.19, y + 0.015, -3.02), 0.32, 0.17, 0.13, 1.45 + rng.normal(0, 0.08), 3)
                elif kind == 2:
                    loaf(r, (s + 0.13 + k * 0.25, y + 0.015, -3.05), 0.24, 0.24, 0.14, rng.uniform(0, 3), 2, flour=0.5)
                elif kind == 3:
                    k < 3 and [
                        loaf(r, (s + 0.20 + k * 0.33, y + 0.015 + j * 0.08, -3.04), 0.30, 0.13, 0.09, rng.normal(0, 0.06), 4)
                        for j in range(2 if k < 2 else 1)
                    ]
                else:
                    [
                        loaf(
                            r,
                            (s + 0.06 + k * 0.13, y + 0.015 + j * 0.06, -3.0 - 0.06 * j),
                            0.11,
                            0.11,
                            0.07,
                            rng.uniform(0, 3),
                            1,
                            flour=0.4,
                            n=(7, 6),
                        )
                        for j in range(1 + (k % 2))
                    ]
                if s + 0.3 + k * 0.25 > b0 + 0.84:
                    break
    r.box((1.20, 0.55, -1.2), (0.50, 1.05, 0.9), tint=hexc("#a9aaa4"), bevel=0.02)
    r.box((0.94, 0.55, -1.2), (0.02, 0.9, 0.8), tint=hexc("#1f2a2c"))
    board(r, 1.45, 1.62, -2.15, 0.95, 0.70, 9)
    r.sheet((1.45, 1.55, -1.45), Z, Y, 0.62, 0.8, "#7d6a4c")
    r.lamp(-0.75, 2.18, -1.85)
    r.lamp(0.45, 2.18, -1.85)
    r.lamps.append(v3(-0.4, 2.4, -0.75))
    return r


def board(r, x, y, z, w, h, lines):
    """Prices in chalk on a slate, on the wall to the right: from the saddle they are only lines, and they only have to be."""
    r.box((x, y + h / 2, z), (0.03, h + 0.07, w + 0.07), tint=hexc("#6b4a2e"), faces="udlf")
    r.box((x - 0.018, y + h / 2, z), (0.004, h, w), tint=hexc("#262b28"), faces="l")
    for k in range(lines):
        q = y + h - 0.07 - k * (h - 0.1) / lines
        l = rng.uniform(0.30, 0.62) * w
        r.box((x - 0.022, q, z - w / 2 + 0.06 + l / 2), (0.002, 0.022, l), tint=hexc("#cfcbbd"), faces="l")
        r.box((x - 0.022, q, z + w / 2 - 0.09), (0.002, 0.022, 0.09), tint=hexc("#e2c98a"), faces="l")


def bar():
    r = Room("bar")
    r.shell("#a98458", "#5a3f2c", "#6d5c4c")
    al = "#8d7a55"
    dx = -0.36
    r.box((0.41, 0.27, -0.17), (1.48, 0.48, 0.08), tint=hexc("#5b3a2a"), faces="udf")
    frame(r, dx, W / 2, 0.50, 2.62, al, t=0.05)
    frame(r, -W / 2, dx, FL, 2.62, al, t=0.05)
    r.pane(dx + 0.05, W / 2 - 0.05, 0.55, 2.57, -0.17)
    leafdoor(r, -W / 2 + 0.05, -1, 0.72, 2.5, 80, al)
    r.box((0.41, 1.05, -0.30), (1.4, 0.035, 0.28), tint=hexc("#7c5636"))
    [
        r.lathe([(0, 0), (0.03, 0), (0.035, 0.06), (0.036, 0.075), (0, 0.075)], 8, c=(x, 1.07, -0.28), tint=hexc("#e6e1d4"))
        for x in (0.05, 0.16)
    ]
    r.box((0.75, 1.075, -0.29), (0.30, 0.012, 0.21), tint=hexc("#cfc8b4"))  # yesterday's paper
    x, z0, z1 = 0.95, -2.9, -0.85
    r.box((x, 0.55, (z0 + z1) / 2), (0.62, 1.04, z1 - z0), tint=hexc("#6e4a33"), faces="udlrf")
    r.box((x - 0.02, 1.09, (z0 + z1) / 2), (0.74, 0.05, z1 - z0 + 0.08), tint=hexc("#c9c4b8"), faces="udlrf")
    r.box((x - 0.33, 0.18, (z0 + z1) / 2), (0.05, 0.03, z1 - z0), tint=hexc("#a8976a"))
    m = (x + 0.06, 1.12, -1.65)
    r.box((m[0], m[1] + 0.20, m[2]), (0.46, 0.32, 0.74), tint=hexc("#b8b9b6"), bevel=0.03)
    r.box((m[0] - 0.02, m[1] + 0.40, m[2]), (0.50, 0.07, 0.78), tint=hexc("#a3312a"), bevel=0.02)
    [
        r.tube([(m[0] - 0.24, m[1] + 0.17, m[2] + q), (m[0] - 0.40, m[1] + 0.15, m[2] + q)], 0.016, 6, tint=hexc("#2a2725"))
        for q in (-0.18, 0.18)
    ]
    [
        r.lathe(
            [(0, 0), (0.032, 0), (0.04, 0.055), (0, 0.055)],
            8,
            c=(m[0] - 0.13 + 0.09 * (k % 3), m[1] + 0.435, m[2] - 0.28 + 0.09 * (k // 3)),
            tint=hexc("#ece8dc"),
        )
        for k in range(14)
    ]
    r.box((x, 1.24, -1.0), (0.44, 0.30, 0.22), tint=hexc("#cfd3cf"), faces="udlrf")
    [loaf(r, (x - 0.1 + 0.11 * k, 1.12, -0.93), 0.12, 0.07, 0.05, 0.3 * k, 0, (0.70, 0.42, 0.16), (7, 5), 0.1) for k in range(3)]
    r.sheet((1.0 - 0.2, 1.35, -3.22), X, Y, 1.2, 1.35, "#54636a")
    glassy = ["#2f5a3c", "#6d3a1c", "#b98a3a", "#7f8f92", "#5a1f22", "#c9c3a8", "#24403a"]
    for y in (1.38, 1.76, 2.14):
        r.box((0.34, y, -3.10), (2.2, 0.025, 0.24), tint=hexc("#7c5636"), faces="udf")
        q = -0.70
        while q < 1.34:
            c, k = glassy[rng.integers(7)], int(rng.integers(1, 5))
            hh = rng.uniform(0.19, 0.25)
            for j in range(k):
                r.lathe(
                    [(0, 0), (0.034, 0), (0.034, hh * 0.62), (0.013, hh * 0.8), (0.013, hh), (0, hh)],
                    7,
                    c=(q, y + 0.013, -3.08 + rng.normal(0, 0.012)),
                    tint=np.array(hexc(c)) * rng.uniform(0.85, 1.1),
                )
                r.box(
                    (q, y + 0.013 + hh * 0.32, -3.044),
                    (0.045, hh * 0.26, 0.004),
                    tint=hexc("#d9cfb4") if k % 2 else hexc("#a33a2e"),
                    faces="f",
                )
                q += 0.078
            q += rng.uniform(0.04, 0.28)
    for y in (1.62, 2.0):  # and the good ones along the counter, where the street can see them
        r.box((1.34, y, -1.95), (0.22, 0.025, 1.7), tint=hexc("#7c5636"), faces="udlb")
        q = -2.72
        while q < -1.2:
            c, k = glassy[rng.integers(7)], int(rng.integers(1, 4))
            hh = rng.uniform(0.19, 0.26)
            for j in range(k):
                r.lathe(
                    [(0, 0), (0.034, 0), (0.034, hh * 0.62), (0.013, hh * 0.8), (0.013, hh), (0, hh)],
                    7,
                    c=(1.33 + rng.normal(0, 0.012), y + 0.013, q),
                    tint=np.array(hexc(c)) * rng.uniform(0.85, 1.1),
                )
                r.box(
                    (1.294, y + 0.013 + hh * 0.32, q),
                    (0.004, hh * 0.26, 0.045),
                    tint=hexc("#d9cfb4") if k % 2 else hexc("#a33a2e"),
                    faces="l",
                )
                q += 0.078
            q += rng.uniform(0.05, 0.26)
    r.box((-1.10, 0.95, -2.7), (0.70, 1.85, 0.60), tint=hexc("#b9b8b2"), bevel=0.02)
    r.box((-0.74, 1.0, -2.7), (0.02, 1.45, 0.48), tint=hexc("#27343a"))
    [
        r.box((-0.725, 0.5 + k * 0.33, -2.7 + j * 0.11), (0.01, 0.20, 0.07), tint=hexc(glassy[(k * 3 + j) % 7]))
        for k in range(4)
        for j in (-1, 0, 1)
    ]
    for zz in (-1.15, -1.75, -2.35):
        r.lathe([(0.16, 0.72), (0.165, 0.75), (0, 0.76)], 12, c=(0.35, 0, zz), tint=hexc("#7a2f26"))
        r.tube([(0.35, FL, zz), (0.35, 0.74, zz)], 0.02, 6, tint=hexc("#8f8f8a"))
        r.lathe([(0.17, 0.0), (0.15, 0.02), (0.02, 0.04)], 12, c=(0.35, FL, zz), tint=hexc("#8f8f8a"))
    r.box((-1.445, 1.75, -1.5), (0.02, 0.62, 0.46), tint=hexc("#d8cfb8"))
    r.box((-1.43, 1.78, -1.5), (0.01, 0.42, 0.36), tint=hexc("#4d6a78"))
    [r.lamp(0.55, 2.12, zz, "#ffd79a", 0.075) for zz in (-1.2, -2.3)]
    r.lamps.append(v3(-1.0, 2.3, -1.6))
    return r


def bici():
    r = Room("bici")
    r.shell("#35322b", "#2d3532", "#2d2a25", 1.62, 1.2)
    st = "#29312e"
    dx = 0.38  # pale walls a step from the street came out as a white sheet: grease and thirty years of tyres made them dark
    r.box((-0.40, 0.24, -0.17), (1.56, 0.42, 0.08), tint=hexc("#3c4541"), faces="udf")
    frame(r, -W / 2, dx, 0.45, 2.62, st, t=0.05)
    frame(r, dx, W / 2, FL, 2.62, st, t=0.05)
    r.pane(-W / 2 + 0.05, dx - 0.05, 0.50, 2.57, -0.17)
    leafdoor(r, W / 2 - 0.05, 1, 0.70, 2.5, 78, st)
    r.box((-0.40, 0.47, -0.50), (1.50, 0.05, 0.60), tint=hexc("#4f4334"), faces="udf")
    r.box((0.42, 0.45, -2.85), (2.2, 0.86, 0.62), tint=hexc("#5a4632"), faces="udlrf")
    r.box((0.42, 0.90, -2.85), (2.3, 0.05, 0.70), tint=hexc("#7a5f42"))
    r.sheet((-0.6, 1.15, -3.27), X, Y, 2.1, 1.15, "#a98a5a", 0.4)
    for k in range(26):
        x, y = -0.46 + (k % 9) * 0.225 + rng.normal(0, 0.02), 1.35 + (k // 9) * 0.32
        l = rng.uniform(0.12, 0.24)
        r.box((x, y + 0.05, -3.24), (0.022, l, 0.02), tint=hexc(["#a9aaa6", "#8f3a2c", "#3d5a78", "#a9aaa6"][k % 4]))
        k % 3 == 0 and r.box((x, y + 0.05 + l / 2, -3.24), (0.06, 0.035, 0.02), tint=hexc("#9a9b97"))
    for k in range(9):
        r.box(
            (-0.55 + k * 0.24 + rng.uniform(-0.03, 0.03), 0.925 + 0.05, -2.80 + rng.uniform(-0.15, 0.15)),
            (rng.uniform(0.06, 0.2), 0.10, 0.12),
            tint=hexc(["#8a3b2f", "#c2a24a", "#3b4f5c", "#7f7a6e", "#2c2b29"][k % 5]),
            faces="udlrf",
        )
    ring = lambda c, R, t, n=22, ax=(X, Y): [
        v3(*c) + v3(*ax[0]) * np.cos(a) * t + v3(*ax[1]) * np.sin(a) * t for a in np.linspace(0, 2 * np.pi, n + 1)
    ]
    for k in range(7):
        z = -0.75 - k * 0.24
        R = 0.335 if k % 3 else 0.30
        r.tube(
            ring((-1.50 + 0.02 * (k % 2), 2.15 + 0.05 * (k % 2), z), 0, R, 20, (Z, Y)), 0.019, 5, tint=hexc("#1d1c1b")
        )  # tyres on a rail
    for k in range(2):
        z = -2.2 - k * 0.5
        c = (1.54, 1.95, z)
        r.tube(ring(c, 0, 0.31, 20, (Z, Y)), 0.012, 5, tint=hexc("#a9a9a4"))
        [
            r.tube([v3(*c), v3(*c) + (Z * np.cos(a) + Y * np.sin(a)) * 0.3], 0.003, 3, tint=hexc("#8f8f8c"))
            for a in np.linspace(0, 2 * np.pi, 13)[:-1]
        ]
    for kind, c, yaw, lift, tint in (
        (0, (-0.36, 0, -0.50), np.pi / 2 - 0.06, 0.495, "#b8402f"),
        (1, (-0.30, 0, -0.86), -np.pi / 2 + 0.10, 1.42, "#c9b04a"),
        (1, (1.12, 0, -1.95), -0.12, FL, "#3f7488"),
        (0, (1.46, 0, -1.02), 0.02, 1.05, "#8f8a78"),
    ):  # one stands in the window, one hangs behind it: side on, that is how a bicycle is recognised
        q = P(Bag(), "b")
        bike(kind)(q)
        cs, sn = np.cos(yaw), np.sin(yaw)
        R = np.array([[cs, 0, sn], [0, 1, 0], [-sn, 0, cs]])
        for it in q.b.items[("b", "prop")]:
            own = it[5][:, 2:3]
            r.b.add(
                r.n,
                "prop",
                it[0] @ R.T + v3(c[0], lift, c[2]),
                it[1] @ R.T,
                it[2],
                (0, 0),
                np.column_stack([it[4][:, :3] * (1 - own) + it[4][:, :3] * np.array(hexc(tint)) * own, np.full(len(it[0]), 0.5)]),
            )
    for x, z in ((-0.72, -0.84), (0.14, -0.88)):
        r.tube([(x, 2.0, z), (x, H, z)], 0.008, 4, tint=hexc("#3a3835"))
    r.tube_light(-0.3, -1.7, 1.2)
    r.lamps.append(v3(0, 2.4, -0.9))
    return r


def light(r):
    """What each point sees of the street through the hole, and of the lamps."""
    it = list(r.b.items[(r.n, "prop")])
    own = np.concatenate([np.full(len(q[0]), k in r.glow) for k, q in enumerate(it)])
    k = np.cumsum([0] + [len(q[0]) for q in it])
    V, N, F, T = (
        np.vstack([q[0] for q in it]),
        np.vstack([q[1] for q in it]),
        np.vstack([q[2] + o for q, o in zip(it, k)]),
        np.vstack([q[4][:, :3] for q in it]),
    )
    lampf = np.array([own[f[0]] for f in F])
    tree = BVHTree.FromPolygons([Vector(v) for v in V], F[~lampf].tolist())
    d = rng.normal(size=(56, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    day, lamp = np.zeros(len(V)), np.zeros(len(V))
    T_ = np.maximum(np.linalg.norm(N, axis=1), 1e-9)
    N = N / T_[:, None]
    for i in range(len(V)):
        n = N[i]
        o = V[i] + n * 0.008
        if own[i]:
            lamp[i] = 1e3
            continue
        q = np.where((d @ n)[:, None] < 0, -d, d)
        w = q @ n
        open_ = q[:, 2] > 0.02
        t = np.where(open_, (0.02 - o[2]) / np.where(open_, q[:, 2], 1), 0)
        hit = o + q * t[:, None]
        through = open_ & (np.abs(hit[:, 0]) < W / 2) & (hit[:, 1] > 0) & (hit[:, 1] < H - 0.35) if o[2] < 0.02 else q[:, 1] > -0.1
        for j in np.nonzero(through)[0]:
            day[i] += (
                w[j]
                * (0.55 + 0.45 * max(0, q[j, 1]))
                * (tree.ray_cast(Vector(o), Vector(q[j]), float(min(t[j], 9) if o[2] < 0.02 else 9))[0] is None)
            )
        day[i] /= w.sum()
        for s in r.lamps:
            e = s - o
            l = np.linalg.norm(e)
            e /= l
            a = max(0, e @ n)
            a > 0 and tree.ray_cast(Vector(o), Vector(e), l - 0.02)[0] is None and lamp.__setitem__(i, lamp[i] + a / (l * l + 0.12))
    day = day + 0.035 * np.clip(1 + V[:, 2] / D, 0, 1)
    lamp = np.where(own, 1e3, lamp / len(r.lamps) + 0.10)
    x, y, z = V.T
    age = (
        0.5 * np.sin(x * 2.9 + z * 2.1 + 1) * np.sin(y * 2.6 - z * 1.7)
        + 0.3 * np.sin(x * 7.3 - y * 5.1 + z * 6.1)
        + 0.2 * np.sin(y * 13 + x * 11 + z * 9)
    )
    T = np.clip(
        T * (0.93 + 0.11 * age - 0.16 * np.exp(-np.maximum(y, 0) / 0.22) - 0.10 * np.exp(-np.maximum(H - y, 0) / 0.30))[:, None], 0, 1
    )  # walls that people lean on, and a ceiling over an oven
    return V, N, F, T, day, lamp


S = bpy.context.scene
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
mat, glass = bpy.data.materials.new("shop"), bpy.data.materials.new("glass")


def make(name, V, F, T, uv, m, N=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(v[0], -v[2], v[1]) for v in V], [], [list(map(int, f)) for f in F])
    me.update()
    idx = np.empty(len(me.loops), "i4")
    me.loops.foreach_get("vertex_index", idx)
    a, b = me.uv_layers.new(name="UVMap"), me.uv_layers.new(name="light")
    a.data.foreach_set("uv", np.zeros(len(idx) * 2))
    b.data.foreach_set("uv", uv[idx].astype("f4").ravel())
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.c_[T, np.ones(len(T))].astype("f4").ravel())
    me.color_attributes.active_color = ca
    me.materials.append(m)
    if N is not None:
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices([(n[0], -n[2], n[1]) for n in N])
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)


for f in (forno, bar, bici):
    r = f()
    V, N, F, T, day, lamp = light(r)
    FULL = 0.55
    uv = np.stack([np.clip(lamp / FULL, 0, 1) ** 0.5, 1 - np.clip(day / 0.6, 0, 1)], 1)
    print(r.n, len(F), "triangles, street", np.percentile(day, [10, 50, 90]).round(3), "lamps", np.percentile(lamp, [10, 50, 90]).round(3))
    make(r.n, V, F, np.clip(srgb2lin(T), 0.02, 0.85), np.stack([uv[:, 0], 1 - uv[:, 1]], 1) * [1, 1], mat, N)
    G = np.vstack([np.array(p) for p in r.panes])
    make(
        r.n + "_glass",
        G,
        [t for k in range(len(r.panes)) for t in ((4 * k, 4 * k + 1, 4 * k + 2), (4 * k, 4 * k + 2, 4 * k + 3))],
        np.ones((len(G), 3)),
        np.zeros((len(G), 2)),
        glass,
    )
raw = OUT + ".raw.glb"
bpy.ops.export_scene.gltf(
    filepath=raw,
    export_format="GLB",
    export_yup=True,
    export_animations=False,
    export_vertex_color="ACTIVE",
    export_all_vertex_colors=False,
    export_materials="EXPORT",
    export_active_vertex_color_when_no_material=True,
)
q = subprocess.run(
    ["npx", "-y", "gltfpack@0.24", "-i", raw, "-o", OUT, "-kn", "-km", "-kv", "-cc", "-vpf", "-vtf"], capture_output=True, text=True
)
os.remove(raw)
print(q.stdout[-200:], q.stderr[-300:], os.path.getsize(OUT) // 1024, "KB")
