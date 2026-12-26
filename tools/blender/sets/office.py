"""The office at sunset: white desks nobody has tidied, a glass room somebody thinks in, and a small hoop on the wood."""

import math, random
import pc
from garage import carton
from kit import *

W, D, H = 9.0, 6.4, 2.8
X = W / 2
TOP = 0.74
ART = pc.ART
q90 = math.pi / 2
BACK = 9.3  # the end of the glass room behind
WINDOWS = ((3.0, 2.5), (0.0, 2.5), (-3.0, 2.5))
SILL, HEAD = 0.42, 2.70


def shell(m):
    s = Solid("shell")
    w = m["wall"]
    f = m["floor"]
    s.tiles((-X, 0, D), (1, 0, 0), (0, 0, -1), W, D, f, 0.6)
    s.tiles((1.2, 0, BACK), (1, 0, 0), (0, 0, -1), X - 1.2, BACK - D, f, 0.7)
    # the open ceiling comes in panels, and a few of them are lamps or mouths of air
    n, k = 15, 11
    tx, tz = W / n, D / k
    for i in range(n):
        for j in range(k):
            if (i, j) in SPECIAL:
                continue
            x, z = -X + i * tx, j * tz
            s.raw(
                [(x, H, z), (x + tx, H, z), (x + tx, H, z + tz), (x, H, z + tz)],
                [(0, 1, 2, 3)],
                m["ceiling"],
                False,
                [(0, 0), (1, 0), (1, 1), (0, 1)],
            )
    for i in range(6):
        for j in range(5):
            x, z, a, b = 1.2 + i * 0.55, D + j * 0.58, 0.55, 0.58
            s.raw(
                [(x, H, z), (x + a, H, z), (x + a, H, z + b), (x, H, z + b)],
                [(0, 1, 2, 3)],
                m["ceiling"],
                False,
                [(0, 0), (1, 0), (1, 1), (0, 1)],
            )
    s.tiles((-X, 0, D), (0, 0, -1), (0, 1, 0), D, H, w, 3)
    s.tiles((X, 0, 0), (0, 0, 1), (0, 1, 0), D, H, w, 3)  # right (-x) and left (+x)
    s.tiles((-1.06, 0, D), (-1, 0, 0), (0, 1, 0), X - 1.06, H, w, 4)
    s.tiles((1.14, 0, D - 0.004), (-1, 0, 0), (0, 1, 0), 2.28, H, m["skirt"], 9)  # behind the wood it is dark
    s.tiles((1.32, 0, D - 0.02), (-1, 0, 0), (0, 1, 0), 0.24, H, w, 4)
    t = Solid("sketch")
    t.tiles((X, 0, BACK), (-1, 0, 0), (0, 1, 0), X - 1.2, H, m["thought_a"], 99, uv=True)
    t.make(sharp=20, weld=False, sharp_=2.4)
    s.tiles((X, 0, D), (0, 0, 1), (0, 1, 0), BACK - D, H, w, 0.9)
    s.tiles((1.2, 0, BACK), (0, 0, -1), (0, 1, 0), BACK - D, H, w, 0.9)
    # the front wall, with its three openings
    e = [X]
    [e.extend((x + a / 2, x - a / 2)) for x, a in WINDOWS]
    e.append(-X)
    for a, b in zip(e[::2], e[1::2]):
        s.tiles((b, 0, 0), (1, 0, 0), (0, 1, 0), a - b, H, w, 4)
    for x, a in WINDOWS:
        s.tiles((x - a / 2, 0, 0), (1, 0, 0), (0, 1, 0), a, SILL, w, 4)
        s.tiles((x - a / 2, HEAD, 0), (1, 0, 0), (0, 1, 0), a, H - HEAD, w, 4)
        s.box((x, SILL - 0.015, 0.02), (a + 0.06, 0.03, 0.24), m["marble"], 0.004)
        [s.box((x + g * (a / 2 + 0.001), (SILL + HEAD) / 2, -0.1), (0.004, HEAD - SILL, 0.2), w) for g in (-1, 1)]
        s.box((x, HEAD + 0.001, -0.1), (a, 0.004, 0.2), w)
    # skirting
    for a, b in (((-X + 0.008, 0.5 * D), (0.014, D)), ((X - 0.008, 0.5 * D), (0.014, D))):
        s.box((a[0], 0.04, a[1]), (b[0], 0.08, b[1]), m["skirt"], 0.002)
    [s.box(((a + b) / 2, 0.04, D - 0.008), (b - a, 0.08, 0.014), m["skirt"], 0.002) for a, b in ((-2.25, -1.11), (-X, -3.25))]
    s.make(sharp=20, weld=False)["shell"] = 1


SPECIAL = {(3, 3): "lamp", (7, 3): "lamp", (11, 3): "dead", (3, 8): "lamp", (7, 8): "lamp", (11, 8): "lamp", (5, 5): "air", (10, 6): "air"}


def overhead(m):
    """Louvred lamps and round mouths of air, let into the ceiling."""
    s = Solid("overhead")
    g = Solid("light_ceiling")
    n, k = 15, 11
    tx, tz = W / n, D / k
    al = m["louvre"]
    fr = m["white_metal"]
    at = []
    for (i, j), kind in SPECIAL.items():
        cx, cz = -X + (i + 0.5) * tx, (j + 0.5) * tz
        hx, hz = tx / 2, tz / 2
        if kind == "air":
            for a, b, c, d in (
                (cx - hx, cx + hx, cz - hz, cz - 0.235),
                (cx - hx, cx + hx, cz + 0.235, cz + hz),
                (cx - hx, cx - 0.235, cz - 0.235, cz + 0.235),
                (cx + 0.235, cx + hx, cz - 0.235, cz + 0.235),
            ):
                s.box(((a + b) / 2, H + 0.003, (c + d) / 2), (b - a, 0.006, d - c), fr)
            s.lathe([(0.05, H - 0.028), (0, H - 0.028)][::-1], fr, 32, (cx, 0, cz))
            s.lathe([(0, H - 0.03), (0.052, H - 0.026), (0.054, H - 0.016)], fr, 32, (cx, 0, cz), cap=False)
            for r in (0.085, 0.125, 0.165, 0.205):
                s.lathe(
                    [(r - 0.012, H + 0.004), (r, H - 0.012 - (0.235 - r) * 0.06), (r + 0.016, H - 0.006)], fr, 36, (cx, 0, cz), cap=False
                )
                s.lathe(
                    [(r + 0.016, H - 0.003), (r, H - 0.009 - (0.235 - r) * 0.06), (r - 0.012, H + 0.007)],
                    m["dark_air"],
                    36,
                    (cx, 0, cz),
                    cap=False,
                )
            s.box((cx, H + 0.05, cz), (tx, 0.004, tz), m["dark_air"])
            s.lathe([(0.225, H + 0.002), (0.238, H - 0.006), (0.246, H - 0.001)], fr, 40, (cx, 0, cz), cap=False)
            [s.box((cx + a * 0.236 * 0.86, H + 0.001, cz + b * 0.236 * 0.86), (0.075, 0.003, 0.075), fr) for a in (-1, 1) for b in (-1, 1)]
            continue
        for a, b, c, d in (
            (cx - hx, cx + hx, cz - hz, cz - hz + 0.03),
            (cx - hx, cx + hx, cz + hz - 0.03, cz + hz),
            (cx - hx, cx - hx + 0.03, cz - hz + 0.03, cz + hz - 0.03),
            (cx + hx - 0.03, cx + hx, cz - hz + 0.03, cz + hz - 0.03),
        ):
            s.box(((a + b) / 2, H - 0.003, (c + d) / 2), (b - a, 0.010, d - c), fr, 0.001)
        N, M = 4, 8  # parabolic blades: long ones along the tubes, short ones across
        for u in range(N + 1):
            x = cx - hx + 0.03 + (tx - 0.06) * u / N
            s.raw(
                [
                    (x - 0.010, H + 0.055, cz - hz + 0.03),
                    (x - 0.0015, H + 0.004, cz - hz + 0.03),
                    (x + 0.0015, H + 0.004, cz - hz + 0.03),
                    (x + 0.010, H + 0.055, cz - hz + 0.03),
                    (x - 0.010, H + 0.055, cz + hz - 0.03),
                    (x - 0.0015, H + 0.004, cz + hz - 0.03),
                    (x + 0.0015, H + 0.004, cz + hz - 0.03),
                    (x + 0.010, H + 0.055, cz + hz - 0.03),
                ],
                [(5, 4, 0, 1), (6, 5, 1, 2), (7, 6, 2, 3)],
                al,
            )
        for v in range(1, M):
            z = cz - hz + 0.03 + (tz - 0.06) * v / M
            s.raw(
                [
                    (cx - hx + 0.03, H + 0.05, z - 0.007),
                    (cx - hx + 0.03, H + 0.008, z - 0.001),
                    (cx - hx + 0.03, H + 0.008, z + 0.001),
                    (cx - hx + 0.03, H + 0.05, z + 0.007),
                    (cx + hx - 0.03, H + 0.05, z - 0.007),
                    (cx + hx - 0.03, H + 0.008, z - 0.001),
                    (cx + hx - 0.03, H + 0.008, z + 0.001),
                    (cx + hx - 0.03, H + 0.05, z + 0.007),
                ],
                [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2)],
                al,
            )
        tray = g if kind == "lamp" else s
        low = H + (
            0.003 if kind == "lamp" else 0.06
        )  # a lit one has an opal plate in front of the blades: seen from across the room, blades alone look switched off
        tray.raw(
            [
                (cx - hx + 0.03, low, cz - hz + 0.03),
                (cx + hx - 0.03, low, cz - hz + 0.03),
                (cx + hx - 0.03, low, cz + hz - 0.03),
                (cx - hx + 0.03, low, cz + hz - 0.03),
            ],
            [(0, 1, 2, 3)],
            m["light_ceiling"] if kind == "lamp" else m["dark_air"],
            False,
        )
        if kind == "lamp":
            at.append((cx, H - 0.01, cz))
    for x, z in ((1.6, 3.2), (-2.4, 2.9)):
        s.lathe([(0, H - 0.045), (0.03, H - 0.045), (0.048, H - 0.030), (0.052, H - 0.008), (0.052, H)], fr, 24, (x, 0, z), cap=False)
    s.make(sharp=30)
    g.make()["atlas"] = "none"
    return at


def windows(m):
    """Dark frames, and wide slats that somebody turned halfway and one that never came back."""
    s = Solid("frames")
    k = m["alu"]
    b = Solid("blinds")
    R = random.Random(4)
    g = Solid("window_glass")
    for x, a in WINDOWS:
        l, r = x - a / 2, x + a / 2
        for c, z in (
            (((l + r) / 2, SILL + 0.03), (a, 0.06)),
            (((l + r) / 2, HEAD - 0.03), (a, 0.06)),
            ((l + 0.03, (SILL + HEAD) / 2), (0.06, HEAD - SILL)),
            ((r - 0.03, (SILL + HEAD) / 2), (0.06, HEAD - SILL)),
            ((x, (SILL + HEAD) / 2), (0.08, HEAD - SILL)),
        ):
            s.box((*c, -0.13), (*z, 0.055), k, 0.003)
        s.box((x + 0.07, 1.35, -0.09), (0.025, 0.12, 0.03), m["white_metal"], 0.006)
        g.raw([(l, SILL, -0.13), (r, SILL, -0.13), (r, HEAD, -0.13), (l, HEAD, -0.13)], [(3, 2, 1, 0)], m["glass_window"], False)
        n = 27
        w2 = a - 0.05
        b.box((x, HEAD - 0.03, -0.045), (w2, 0.045, 0.06), m["slat"], 0.004)
        t0 = {3.0: 0.50, 0.0: 0.46, -3.0: 0.62}[x]
        for i in range(n):
            y = HEAD - 0.085 - i * 0.0805
            t = t0 + R.uniform(-0.035, 0.035)
            tilt = 0
            dx = 0
            if x == 0.0 and i == 9:
                tilt = 0.022
            if y < SILL + 0.03:
                break
            pts = [(-0.040, -0.004), (-0.014, 0.003), (0.014, 0.003), (0.040, -0.004)]
            P = []
            for e in (-1, 1):
                P += [
                    (x + dx + e * w2 / 2, y + tilt * e + v * math.cos(t) - u * math.sin(t), -0.045 + u * math.cos(t) + v * math.sin(t))
                    for u, v in pts
                ]
            b.raw(P, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], m["slat"])
            b.raw([(p[0], p[1] - 0.0012, p[2]) for p in P], [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2)], m["slat"])
        b.box((x, y + 0.01, -0.045), (w2, 0.018, 0.05), m["slat"], 0.003)
        [
            b.tube([(x + e * w2 * 0.36, HEAD - 0.05, -0.045 + u), (x + e * w2 * 0.36, y, -0.045 + u)], 0.0011, m["cord"], 4)
            for e in (-1, 0, 1)
            for u in (-0.041, 0.041)
        ]
        b.tube([(l + 0.16, HEAD - 0.06, 0.0), (l + 0.165, 1.25, 0.004)], 0.0045, m["wand"], 6)
    s.make(sharp_=0.6)
    b.make(sharp=60, sharp_=0.7)
    g.make()["atlas"] = "none"
    r = Solid("radiators")
    for x, a in WINDOWS:
        for i in range(16):
            r.box((x - 0.62 + i * 0.083, 0.235, 0.10), (0.070, 0.34, 0.075), m["white_metal"], 0.012)
        r.tube([(x - 0.66, 0.10, 0.10), (x + 0.70, 0.10, 0.10)], 0.012, m["white_metal"], 8)
    r.make(sharp_=0.5)


def glass_room(m):
    """Black aluminium and glass from floor to ceiling, with a door left open."""
    s = Solid("partition")
    k = m["alu"]
    z = D
    x0, x1 = 1.32, X
    g = Solid("panes")
    y1 = 2.12
    posts = [x1 - 0.03, 3.42, 2.42, x0 + 0.03]
    for x in posts:
        s.box((x, H / 2, z), (0.06, H, 0.07), k, 0.003)
    for y in (0.05, H - 0.03):
        s.box(((x0 + x1) / 2, y, z), (x1 - x0, 0.10 if y < 1 else 0.06, 0.066), k, 0.003)
    s.box(((x0 + x1) / 2, y1 + 0.03, z), (x1 - x0, 0.06, 0.066), k, 0.003)
    for a, b, lo, hi in (
        (posts[1], posts[0], 0.1, y1),
        (posts[3], posts[2], 0.1, y1),
        (posts[1], posts[0], y1 + 0.06, H - 0.06),
        (posts[2], posts[1], y1 + 0.06, H - 0.06),
        (posts[3], posts[2], y1 + 0.06, H - 0.06),
    ):
        g.raw([(a, lo, z), (b, lo, z), (b, hi, z), (a, hi, z)], [(3, 2, 1, 0)], m["glass_wall"], False)
    w = posts[1] - posts[2] - 0.07  # the door, hinged on the side of the wall
    with s.at((posts[1] - 0.035, 0, z), (0, 0.95, 0)):
        for c, d in (
            ((-w / 2, 0.07), (w, 0.10)),
            ((-w / 2, y1 - 0.03), (w, 0.06)),
            ((-0.03, y1 / 2), (0.06, y1 - 0.02)),
            ((-w + 0.03, y1 / 2), (0.06, y1 - 0.02)),
        ):
            s.box((*c, 0), (*d, 0.045), k, 0.003)
        for e in (-1, 1):
            s.tube(
                bend(
                    [(-w + 0.03, 0.92, e * 0.022), (-w + 0.03, 0.92, e * 0.07), (-w + 0.03, 1.22, e * 0.07), (-w + 0.03, 1.22, e * 0.022)],
                    0.025,
                    4,
                ),
                0.010,
                m["black"],
                8,
            )
    with g.at((posts[1] - 0.035, 0, z), (0, 0.95, 0)):
        g.raw(
            [(-w + 0.05, 0.12, 0), (-0.05, 0.12, 0), (-0.05, y1 - 0.05, 0), (-w + 0.05, y1 - 0.05, 0)],
            [(3, 2, 1, 0)],
            m["glass_wall"],
            False,
        )
    s.make()
    g.make()["atlas"] = "none"


def hoop(m):
    """A toy, screwed to the wood with the seriousness of a federation."""
    p = Solid("panel")
    [p.box((x, H / 2, D - 0.025), (0.7285, H - 0.004, 0.05), m["veneer"], 0.0015) for x in (-0.733, 0, 0.733)]
    p.make(sharp_light=1.75, sharp_=1.05)
    y, z, r = 2.12, 6.15, 0.135
    b = Solid("board")
    f = 6.34
    w, h = 0.46, 0.32
    cy = 2.27
    b.box((0, cy, f + 0.001), (w, h, 0.012), m["board"], 0.003)
    [
        b.box(c, d, m["red"])
        for c, d in (
            ((0, cy + h / 2 - 0.010, f - 0.0055), (w - 0.008, 0.012, 0.0012)),
            ((0, cy - h / 2 + 0.010, f - 0.0055), (w - 0.008, 0.012, 0.0012)),
            ((w / 2 - 0.010, cy, f - 0.0055), (0.012, h - 0.032, 0.0012)),
            ((-w / 2 + 0.010, cy, f - 0.0055), (0.012, h - 0.032, 0.0012)),
            ((0, cy + 0.03, f - 0.0055), (0.17, 0.008, 0.0012)),
            ((0, cy - 0.085, f - 0.0055), (0.17, 0.008, 0.0012)),
            ((0.081, cy - 0.0275, f - 0.0055), (0.008, 0.107, 0.0012)),
            ((-0.081, cy - 0.0275, f - 0.0055), (0.008, 0.107, 0.0012)),
        )
    ]
    [b.cyl((a * (w / 2 - 0.03), cy + c * (h / 2 - 0.035), f - 0.007), 0.006, 0.004, m["steel"], 10, "z") for a in (-1, 1) for c in (-1, 1)]
    o = b.make((0, 0, 0))
    tag(o, atlas="hero", node=1)
    k = Solid("rim")
    k.tube(
        [(r * 1.04 * math.cos(t), 0, r * 1.04 * math.sin(t)) for t in np.linspace(0, TAU, 40, endpoint=False)],
        0.0052,
        m["orange"],
        8,
        closed=True,
    )
    k.box((0, -0.010, r + 0.040), (0.075, 0.004, 0.075), m["orange"], 0.001)
    k.box((0, -0.032, r + 0.046 + 0.006), (0.085, 0.075, 0.004), m["orange"], 0.001)
    [k.tube([(e * 0.062, 0, r * 0.86), (e * 0.034, -0.055, r + 0.044)], 0.0034, m["orange"], 6) for e in (-1, 1)]
    [k.cyl((e * 0.028, -0.045 + 0.03 * j, r + 0.048), 0.005, 0.004, m["steel"], 8, "z") for e in (-1, 1) for j in (0, 1)]
    for i in range(10):
        t = TAU * (i + 0.5) / 10
        k.tube(
            [
                (
                    r * 1.04 * math.cos(t) + 0.0055 * math.cos(a) * math.cos(t),
                    0.0055 * math.sin(a) - 0.004,
                    r * 1.04 * math.sin(t) + 0.0055 * math.cos(a) * math.sin(t),
                )
                for a in np.linspace(0, TAU, 7)
            ],
            0.0011,
            m["white_metal"],
            4,
        )
    tag(k.make((0, y, z)), atlas="hero", node=1)
    empty("socket_rim", (0, y, z))
    net(m, (0, y, z), r)


def net(m, at, r, n=8, rows=9, h=0.20):
    """Eight cords to the right and eight to the left, as thick as a shoelace: any thinner and from the desk they are a cloud of dots. They cross in knots. uv.y goes from 0 at the rim to 1 at the hem, uv.x around."""
    P, F, U, K = [], [], [], []
    rad = lambda v: r * 1.02 * (1 - v) + (r * 0.56) * v + 0.012 * math.sin(math.pi * v) * -1
    red, white, blue = lin("#a8201c"), lin("#d2d0c8"), lin("#1f3b86")
    for way in (1, -1):
        for i in range(n):
            base = len(P)
            for j in range(rows):
                v = j / (rows - 1)
                t = TAU * (i + 0.5 + way * v * 2) / n
                c = V(rad(v) * math.cos(t), -0.008 - h * v, rad(v) * math.sin(t))
                out = V(math.cos(t), 0, math.sin(t))
                side = V(-math.sin(t), 0, math.cos(t))
                c += out * 0.0012 * way
                for a in range(3):
                    e = TAU * a / 3
                    P.append(
                        C
                        @ (
                            c
                            + (out * math.cos(e) + (side * 0.8 + V(0, 0.5 * way, 0)) * math.sin(e))
                            * (0.0031 + 0.0014 * (abs((v * 4) % 1 - 0.5) > 0.40))
                        )
                    )
                    U.append(((t / TAU) % 1, v))
                    K.append((*(red if v < 0.34 else white if v < 0.7 else blue), 1))
            F += [
                (base + j * 3 + a, base + j * 3 + (a + 1) % 3, base + j * 3 + 3 + (a + 1) % 3, base + j * 3 + 3 + a)
                for j in range(rows - 1)
                for a in range(3)
            ]
    me = bpy.data.meshes.new("net")
    me.from_pydata(P, [], F)
    u = me.uv_layers.new(name="UVMap")
    q = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    vi = [l.vertex_index for l in me.loops]
    u.uv.foreach_set("vector", np.array([U[i] for i in vi], "f4").ravel())
    q.data.foreach_set("color", np.array([K[i] for i in vi], "f4").ravel())
    me.materials.append(m["net"])
    me.shade_smooth()
    o = bpy.data.objects.new("net", me)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = pose(at)
    tag(o, atlas="none")


def ball(m, at):
    r = 0.062
    s = Solid("ball")
    P, F = [], []
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=11, use_grid_fill=True)
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        x, y, z = v.co
        P.append(
            tuple(
                r * c
                for c in (
                    x * math.sqrt(max(0, 1 - y * y / 2 - z * z / 2 + y * y * z * z / 3)),
                    y * math.sqrt(max(0, 1 - z * z / 2 - x * x / 2 + z * z * x * x / 3)),
                    z * math.sqrt(max(0, 1 - x * x / 2 - y * y / 2 + x * x * y * y / 3)),
                )
            )
        )
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    s.raw(P, F, m["ball"])
    bm.free()
    return tag(s.make(at, (0.3, 0.5, 0.2), sharp=90, sharp_=1.4), atlas="hero", node=1)


def ball_skin():
    """Pebbled rubber: grains, and the eight black channels of a basketball."""
    s = Mat("ball")
    at = s.where(1.0, shift=False)
    sep = s.n("ShaderNodeSeparateXYZ")
    s.L.new(at, sep.inputs[0])
    x, y, z = (s.math("DIVIDE", sep.outputs[k], 0.062) for k in "XYZ")
    ab = lambda v: s.math("ABSOLUTE", v)
    a, b = ab(x), ab(z)
    arc = ab(
        s.math(
            "SUBTRACT",
            s.math("ADD", s.math("MULTIPLY", y, y), s.math("MULTIPLY", s.math("SUBTRACT", ab(x), 1.10), s.math("SUBTRACT", ab(x), 1.10))),
            0.50,
        )
    )
    line = s.math("MINIMUM", s.math("MINIMUM", a, b), s.math("MULTIPLY", arc, 0.62))
    seam = s.ramp(line, 0.036, 0.022)
    v = s.n("ShaderNodeTexVoronoi", feature="SMOOTH_F1")
    v.inputs["Scale"].default_value = 520
    s.L.new(at, v.inputs["Vector"])
    peb = s.ramp(v.outputs["Distance"], 0.62, 0.12)
    base = s.mix(s.ramp(s.noise(30), 0.42, 0.62), lin("#a01a17"), lin("#8a1512"))
    base = s.mix(s.math("MULTIPLY", peb, 0.25), base, lin("#c0332a"))
    base = s.mix(seam, base, lin("#0d0c0c"))
    s.bump(s.math("SUBTRACT", s.math("MULTIPLY", peb, 0.3), seam), 0.0011)
    return s.done(base, s.math("ADD", 0.46, s.math("MULTIPLY", seam, 0.2)), 0, dirt=0.3, dust=0.1)


def desk(m, x, z, w=1.6, d=0.8, rot=0):
    s = Solid("desk")
    s.box((0, TOP - 0.0125, 0), (w - 0.003, 0.025, d - 0.003), m["laminate"], 0.0015)
    s.box((0, TOP - 0.0125, 0), (w - 0.001, 0.021, d - 0.001), m["edge"])
    leg = m["grey_metal"]
    for e in (-1, 1):
        s.box((e * (w / 2 - 0.06), 0.02, 0), (0.05, 0.03, d - 0.1), leg, 0.003)
        s.box((e * (w / 2 - 0.06), (TOP - 0.025) / 2, 0), (0.045, TOP - 0.06, 0.09), leg, 0.003)
        s.box((e * (w / 2 - 0.06), TOP - 0.04, 0), (0.045, 0.03, d - 0.14), leg, 0.002)
        [s.cyl((e * (w / 2 - 0.06), 0.006, f * (d / 2 - 0.08)), 0.016, 0.012, m["black"], 10) for f in (-1, 1)]
    s.box((0, TOP - 0.045, d * 0.18), (w - 0.16, 0.04, 0.03), leg, 0.002)
    s.box((0, TOP - 0.15, d * 0.34), (w * 0.7, 0.06, 0.12), leg, 0.004)
    return s.make((x, 0, z), (0, rot, 0))


def chair(m, at, rot, seat=0.0, tris=6500):
    if "chair" not in CACHE:
        me = model("task_chair", None, tris, path=STORE / "interni-sedia/model.glb", age=(0.25, 0.35))
        me.materials.clear()
        [me.materials.append(m["chair"]) for _ in range(1)]
        for p in me.polygons:
            p.material_index = 0
        CACHE["chair"] = me
    return put(CACHE["chair"], at, (0, rot, 0), 0.5, name="chair")


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def tote(m):
    """A canvas bag on a peg with a laptop in it. The straps pull it up at four points, and from there the folds run down. The peg is the origin, the wall is behind (+z)."""
    s = Solid("tote")
    W, H, drop, a = 0.37, 0.41, 0.265, 0.082

    def edge(x, front):
        return -(0.026 if front else 0.012) * (1 - math.exp(-((min(abs(x - a), abs(x + a)) / 0.055) ** 2)))

    def side(front):
        def at(u, v):
            q = 2 * u - 1
            k = abs(q)
            half = W / 2 * (1 - 0.06 * v**3) * (1 - 0.07 * (1 - smooth(0, 0.10, v)))
            x = q * half
            top = -drop + edge(x, front)
            low = -drop - H + 0.016 * k**6 + 0.006 * noise.noise(Vector((q * 2, 3, 0)))
            y = low + (top - low) * v
            seam = (1 - k**9) * (1 - (1 - v) ** 12)
            lap = (1 - k**7) * smooth(0.02, 0.10, v) * (1 - smooth(0.52, 0.70, v))
            f = 0.0
            for e in (-a, a):
                dx, dy = x - e, top - y + 0.004
                r = math.hypot(dx, dy)
                f += 0.0105 * math.cos(math.atan2(dx, dy) * 7 + e * 30) * math.exp(-r / 0.17) * smooth(0.004, 0.035, r)
            f += 0.0075 * noise.noise(Vector((q * 2.6, v * 3.4, 7 * front))) + 0.0022 * noise.noise(Vector((q * 7, v * 8, 3 + front))) * (
                1 - 0.6 * lap
            )
            return (
                x,
                y,
                -(0.010 + 0.030 * lap + 0.016 * (1 - k**3) * smooth(0.62, 1, v) + f) * seam if front else (0.007 + 0.6 * f) * seam,
            )

        return at

    front, back = side(True), side(False)
    s.sheet(lambda u, v: front(1 - u, v), 34, 40, m["tote"])
    s.sheet(back, 22, 26, m["canvas"], uv=False)
    s.sheet(
        lambda u, v: tuple(np.array(front(u, v)) + (0, -0.001, 0.0016)), 22, 26, m["canvas"], uv=False
    )  # whoever looks at it has +x on his left
    for f, fn in ((True, front), (False, back)):  # straps: flat where they are sewn, on edge where they lie over the peg
        P = []
        for e in (-1, 1):
            u = 0.5 + e * a / (W * 0.94)
            sewn = [np.array(fn(u, v)) + (0, 0, -0.0022 if f else 0.0022) for v in (0.86, 0.93, 1.0)]
            end = np.array((e * 0.006, 0.004, -0.008 if f else 0.008))
            way = [
                sewn[-1] + (end - sewn[-1]) * t + np.array((e * 0.003, 0, (-0.010 if f else 0.004))) * math.sin(math.pi * t)
                for t in np.linspace(0, 1, 13)[1:]
            ]
            q = sewn + way
            P += q if e < 0 else q[::-1]
        n = len(P) - 1

        def ribbon(u, v):
            i = min(n - 1, int(v * n))
            k = v * n - i
            c = P[i] * (1 - k) + P[i + 1] * k
            d = P[i + 1] - P[i]
            d = d / np.linalg.norm(d)
            flat = np.array((-d[1], d[0], 0))
            flat = flat / max(1e-6, np.linalg.norm(flat))
            near = smooth(0.10, 0.0, abs(v - 0.5))
            w = flat * (1 - near) + np.array((0, 0, 1.0)) * near
            w = w / np.linalg.norm(w)
            return tuple(c + w * (u - 0.5) * (0.026 - 0.008 * near))

        s.sheet(ribbon, 4, 44, m["canvas"], uv=False)
        s.sheet(lambda u, v: tuple(np.array(ribbon(1 - u, v)) + (0, 0.0012, 0.0012)), 4, 44, m["canvas"], uv=False)
    return s


def umbrella(m):
    """It has just stopped raining, somewhere. A long one, rolled up in a hurry, hung by its handle: the weight ends up under the peg."""
    s = Solid("umbrella")
    r = 0.036
    lean = 0.045
    P = [(r * math.cos(t), r * math.sin(t) - 0.030, 0) for t in np.linspace(math.radians(205), 0, 14)]
    down = lambda d: (r - lean * d, -0.030 - d, 0.002 * d)
    s.tube(P + [down(d) for d in (0.03, 0.07, 0.115)], 0.0105, m["door_wood"], 12)
    s.tube([down(0.112), down(0.128)], 0.0125, m["steel"], 14)
    s.tube([down(0.12), down(0.24)], 0.0045, m["grey_metal"], 8)
    s.tube([down(0.79), down(0.855)], 0.0042, m["grey_metal"], 8, rr=[0.0042, 0.003])
    lobes = 8

    def cloth(u, v):
        t = TAU * u
        w = t + 1.3 * v
        R = (0.009 + 0.024 * v**0.75) * (
            1
            + 0.17 * abs(math.sin(lobes / 2 * w))
            + 0.07 * math.sin(3 * w + 9 * v)
            + 0.05 * noise.noise(Vector((math.cos(t) * 2, math.sin(t) * 2, v * 9)))
        )
        R *= 1 - 0.22 * math.exp(-(((v - 0.60) / 0.035) ** 2))
        c = np.array(down(0.80 - 0.575 * v - 0.012 * abs(math.sin(lobes / 2 * w)) * smooth(0.9, 1, v)))
        return (c[0] + R * math.cos(t), c[1], c[2] - R * 0.9 * math.sin(t))

    s.sheet(cloth, 48, 44, m["umbrella"], uv=False)
    s.sheet(lambda u, v: tuple(np.array(cloth(u, 1)) * (1 - v) + np.array(down(0.27)) * v), 48, 3, m["umbrella"], uv=False, up=True)
    c = down(0.80 - 0.575 * 0.60)
    s.tube(
        [(c[0] + 0.0265 * math.cos(t), c[1] + 0.003 * math.sin(t), c[2] - 0.0250 * math.sin(t)) for t in np.linspace(0, TAU, 25)[:-1]],
        0.0035,
        m["umbrella"],
        6,
        closed=True,
    )
    return s


def garment(m, name, pick, mat, tris, drop=0.5, wide=0.21, hood=0, up=False):
    """Clothes come with their arms open: here they fall, as when nobody wears them."""
    me = model(name, pick, tris, path=STORE / "interni-panni/model.glb", age=(0.1, 0.1), base="ground")
    P = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3) * 0.01
    top = P[:, 2].max()
    for e in (-1, 1):
        x = P[:, 0] * e
        k = np.clip((x - wide * 0.72) / (wide * 0.7), 0, 1)
        k = k * k * (3 - 2 * k) * drop
        px, pz = wide * 0.8, (hood - 0.09 if hood else top - 0.08)
        dx, dz = x - px, P[:, 2] - pz
        nx, nz = dx * np.cos(k) + dz * np.sin(k), -dx * np.sin(k) + dz * np.cos(k)
        on = x > 0
        P[on, 0] = ((px + nx) * e)[on]
        P[on, 2] = (pz + nz)[on]
    if hood and not up:
        t = np.clip(P[:, 2] - hood, 0, None)
        T = t.max()
        P[:, 1] += np.minimum(t * 0.9, 0.15)
        P[:, 2] = np.where(t > 0, hood + 0.05 * np.sin(np.pi * np.minimum(t / T, 1)) - t * 0.62, P[:, 2])
        top = P[:, 2].max()
    P += np.array(
        [
            [0.012 * noise.noise(Vector(p) * 7), 0.014 * noise.noise(Vector(p) * 6 + Vector((9, 0, 0))), 0.008 * noise.noise(Vector(p) * 5)]
            for p in P
        ]
    )
    P[:, 2] -= top
    me.vertices.foreach_set("co", P.astype("f4").ravel())
    me.materials.clear()
    me.materials.append(mat)
    [setattr(p, "material_index", 0) or setattr(p, "use_smooth", True) for p in me.polygons]
    me.update()
    return me


def laptop(m, open_=1.95):
    s = Solid("laptop")
    w, d = 0.312, 0.221
    s.plate([(x, y) for x, y in rect(-w / 2, -d / 2, w / 2, d / 2, 0.012)], m["space_grey"], 0.013, to=lambda x, y, z: (x, 0.0155 + z, -y))
    if open_:
        s.plate(
            [(x, y) for x, y in rect(-w / 2 + 0.016, -0.012, w / 2 - 0.016, 0.080, 0.003)],
            m["black"],
            0,
            to=lambda x, y, z: (x, 0.0157, -y),
        )
        s.plate([(x, y) for x, y in rect(-0.06, -0.100, 0.06, -0.025, 0.004)], m["space_grey2"], 0, to=lambda x, y, z: (x, 0.0157, -y))
        for r in range(5):
            [s.box((-0.128 + i * 0.0197, 0.0162, -0.070 + r * 0.0178), (0.0165, 0.0011, 0.0145), m["key_side"]) for i in range(14)]
        with s.at((0, 0.0155, -d / 2 + 0.003), (-(open_ - q90), 0, 0)):
            s.plate([(x, y + 0.110) for x, y in rect(-w / 2, -0.108, w / 2, 0.108, 0.010)], m["space_grey"], 0.0045)
            s.plate(
                [(x, y + 0.110) for x, y in rect(-w / 2 + 0.005, -0.100, w / 2 - 0.005, 0.103, 0.006)],
                m["black"],
                0,
                to=lambda x, y, z: (x, y, 0.0004),
            )
    else:
        s.plate(
            [(x, y) for x, y in rect(-w / 2, -d / 2, w / 2, d / 2, 0.012)], m["space_grey"], 0.0045, to=lambda x, y, z: (x, 0.0205 + z, -y)
        )
    return s


def cup(m, r=0.035, h=0.092, full=0.0):
    s = Solid("paper_cup")
    s.lathe(
        [
            (0, 0.004),
            (r * 0.70, 0.004),
            (r * 0.72, 0),
            (r * 0.98, h - 0.002),
            (r * 1.03, h),
            (r * 1.02, h + 0.002),
            (r * 0.96, h - 0.001),
            (r * 0.72, 0.012),
            (0, 0.012),
        ],
        m["paper"],
        24,
    )
    full and s.lathe([(0, h * full + 0.0002), (r * (0.72 + 0.25 * full), h * full)][::-1], m["coffee"], 20, cap=False)
    return s


def mug(m, mat):
    s = Solid("mug")
    s.lathe(
        [
            (0, 0.003),
            (0.030, 0),
            (0.038, 0.004),
            (0.040, 0.012),
            (0.0405, 0.090),
            (0.039, 0.093),
            (0.0365, 0.090),
            (0.036, 0.010),
            (0, 0.008),
        ],
        m[mat],
        28,
    )
    s.tube(bend([(0.039, 0.075, 0), (0.066, 0.076, 0), (0.066, 0.026, 0), (0.039, 0.022, 0)], 0.02, 5), 0.0052, m[mat], 8, cap=False)
    s.lathe([(0.0362, 0.058), (0, 0.058)], m["coffee"], 24, cap=False)
    return s


def bottle(m, glassy, label, level=0.6):
    """A litre and a half of water: ribs, a waist, a label. The plastic is another object, seen through."""
    a, b = Solid("bottle"), Solid("bottle_glass")
    R = 0.044
    b.lathe(
        [
            (0, 0.012),
            (0.024, 0.004),
            (0.036, 0),
            (R, 0.012),
            (R, 0.05),
            (R - 0.003, 0.056),
            (R, 0.062),
            (R, 0.085),
            (R - 0.003, 0.091),
            (R, 0.097),
            (R, 0.12),
            (R - 0.005, 0.15),
            (R - 0.001, 0.175),
            (R, 0.23),
            (R - 0.003, 0.255),
            (0.026, 0.292),
            (0.0145, 0.312),
            (0.0145, 0.322),
        ],
        m[glassy],
        24,
        cap=False,
    )
    a.lathe([(R + 0.0006, 0.176), (R + 0.0008, 0.232)], m[label], 24, cap=False, uv=True)
    a.lathe([(0.0165, 0.318), (0.0165, 0.333), (0.015, 0.335), (0, 0.335)], m["cap"], 20, cap=False)
    return a, b


def ficus(m, at, seed=3):
    """The plant that came as a present. It is doing what it can."""
    s = Solid("ficus")
    R = random.Random(seed)
    r = 0.062
    s.lathe(
        [
            (0, 0.002),
            (r * 0.74, 0),
            (r * 0.76, 0.004),
            (r, 0.112),
            (r * 1.09, 0.113),
            (r * 1.10, 0.130),
            (r * 1.02, 0.131),
            (r * 0.97, 0.112),
            (0, 0.110),
        ],
        m["pot"],
        28,
    )
    s.sheet(
        lambda u, v: (
            r * 0.97 * v * math.cos(TAU * u),
            0.1115 + 0.006 * noise.noise(Vector((9 * v * math.cos(TAU * u), 9 * v * math.sin(TAU * u), 1))),
            r * 0.97 * v * math.sin(TAU * u),
        ),
        20,
        5,
        m["soil"],
        up=True,
    )
    tips = []
    for a, l in ((0.3, 1.0), (2.2, 0.8), (4.0, 0.9), (5.3, 0.6)):
        P = [V(0.012 * math.cos(a), 0.108, 0.012 * math.sin(a))]
        d = V(0.35 * math.cos(a), 1, 0.35 * math.sin(a)).normalized()
        for i in range(7):
            d = (d + V(R.uniform(-0.22, 0.22), 0.08, R.uniform(-0.22, 0.22))).normalized()
            P.append(P[-1] + d * 0.031 * l)
            i > 1 and tips.append((P[-1], d))
        s.tube(P, 0.006, m["bark"], 6, rr=[0.013 * (1 - 0.13 * i) * (1.25 if i == 0 else 1) for i in range(8)])
        tips += [(P[-1], d)] * 3
        for i in (3, 4, 5, 6):
            e = V(R.uniform(-1, 1), R.uniform(0.1, 0.7), R.uniform(-1, 1)).normalized()
            Q = [P[i], P[i] + e * 0.028, P[i] + e * 0.055 + V(0, 0.006, 0)]
            s.tube(Q, 0.002, m["bark"], 4)
            tips += [(Q[1], e), (Q[2], e), (Q[2], e)]

    def leaf(p, d, L, mat, curl=0.3):
        d = d.normalized()
        side = d.cross(V(0, 1, 0)).normalized()
        up = side.cross(d)
        pr = ((0, 0), (0.22, 0.30), (0.55, 0.36), (0.85, 0.18), (1, 0))
        P = []
        [
            P.extend(
                (
                    p + d * L * t + up * (-curl * L * t * t) + side * L * w * 0.62 + up * 0.10 * L * w,
                    p + d * L * t + up * (-curl * L * t * t),
                    p + d * L * t + up * (-curl * L * t * t) - side * L * w * 0.62 + up * 0.10 * L * w,
                )
            )
            for t, w in pr
        ]
        s.raw(
            P,
            [f for j in range(4) for f in ((j * 3 + 3, j * 3 + 4, j * 3 + 1, j * 3), (j * 3 + 4, j * 3 + 5, j * 3 + 2, j * 3 + 1))],
            m[mat],
        )

    for p, d in tips:
        for k in range(R.randint(2, 4)):
            e = (d + V(R.uniform(-1.1, 1.1), R.uniform(-0.5, 0.7), R.uniform(-1.1, 1.1))).normalized()
            leaf(p, e, R.uniform(0.030, 0.052), "leaf_old" if R.random() < 0.16 else "leaf", R.uniform(0.1, 0.7))
    for i in range(5):
        a = R.uniform(0, TAU)
        q = V(R.uniform(0.085, 0.17) * math.cos(a), 0.004, R.uniform(0.085, 0.17) * math.sin(a))
        leaf(q, V(math.cos(a * 3), 0.04, math.sin(a * 3)), 0.042, "leaf_old", -0.12)
    return s.make(at, sharp_=1.2)


def headphones(m):
    s = Solid("headphones")
    s.tube(
        [(0.078 * math.cos(t), 0.012, 0.085 * math.sin(t) - 0.02) for t in np.linspace(-0.25, math.pi + 0.25, 18)], 0.0065, m["black"], 8
    )
    [
        s.lathe(
            [(0, 0.0), (0.030, 0), (0.036, 0.006), (0.036, 0.020), (0.028, 0.028), (0.015, 0.024), (0, 0.024)],
            m["black"],
            20,
            (e * 0.075, 0.0, -0.045),
        )
        for e in (-1, 1)
    ]
    return s


def tangle(s, m, pts, r, mat, seed=0):
    s.tube(lay(pts, TOP, 7, r, seed), r, m[mat], 6)


def left_desks(m, p):
    """Two and two, back to back; whoever sits here faces the sunset or turns his back to it."""
    zf, zb = 3.05, 3.85
    [desk(m, x, z, rot=r) for x, z, r in ((2.05, zf, 0), (2.05, zb, math.pi), (3.65, zf, 0), (3.65, zb, math.pi))]
    n = 0
    made = []
    for x, z, r in ((2.02, 3.30, math.pi - 0.10), (2.35, 3.68, 0.12), (3.62, 3.33, math.pi + 0.08)):
        made.append(screen(m, p, (x, TOP, z), r))
    kb = pc.keyboard(p)
    o = kb.make((2.00, TOP, 2.90), (0, math.pi - 0.06, 0))
    o["atlas"] = "hero"
    put(o.data, (3.60, TOP, 2.93), (0, math.pi + 0.12, 0), name="keyboard", atlas="hero")
    ms = pc.mouse(p).make((1.70, TOP, 2.90), (0, math.pi + 0.3, 0))
    ms["atlas"] = "hero"
    put(ms.data, (3.28, TOP, 2.92), (0, math.pi - 0.1, 0), name="mouse", atlas="hero")
    a = laptop(m, 1.95).make((2.62, TOP, 2.95), (0, math.pi + 0.5, 0))
    a["atlas"] = "hero"
    laptop(m, None).make((2.95, TOP, 3.95), (0, 0.3, 0))["atlas"] = "hero"
    ficus(m, (1.46, TOP, 3.42))
    headphones(m).make((1.52, TOP, 2.86), (0, 2.3, 0))
    cup(m, full=0.4).make((1.40, TOP, 3.12))
    cup(m).make((2.44, TOP + 0.0355, 3.20), (q90 + 0.13, 1.2, 0))
    mug(m, "mug_white").make((3.10, TOP, 3.12), (0, 2.5, 0))
    mug(m, "mug_dark").make((1.72, TOP, 3.72), (0, 0.5, 0))
    for (g, l), at in (
        (("glass_green", "label_green"), (2.98, TOP, 3.35)),
        (("glass_clear", "label_water"), (1.62, TOP, 3.98)),
        (("glass_clear", "label_water"), (3.98, TOP, 3.02)),
    ):
        a, b = bottle(m, g, l)
        a.make(at)
        b.make(at)["atlas"] = "none"
    sheets(
        m,
        11,
        (
            (2.35, 3.0, 0.3),
            (2.38, 2.99, 0.05),
            (3.32, 3.18, -0.4),
            (3.30, 3.17, -0.3),
            (1.95, 3.92, 0.2),
            (3.75, 3.95, 1.2),
            (1.62, 3.10, 0.9),
        ),
    )
    put(sleeve(m), (3.92, TOP, 3.78), (0, 0.5, 0), name="sleeve")
    s = Solid("wires")
    R = random.Random(8)
    tangle(s, m, [(2.02, 3.36), (1.86, 3.50), (1.60, 3.55), (1.66, 3.70), (2.0, 3.62), (2.2, 3.50), (2.3, 3.44)], 0.0028, "cable_white", 1)
    tangle(s, m, [(2.35, 3.62), (2.60, 3.52), (2.52, 3.38), (2.78, 3.30), (2.95, 3.47), (3.2, 3.44)], 0.0032, "black", 2)
    tangle(s, m, [(2.62, 3.06), (2.55, 3.20), (2.80, 3.22), (2.86, 3.44)], 0.0024, "cable_white", 3)
    tangle(s, m, [(2.00, 2.98), (1.96, 3.12), (2.12, 3.24), (2.08, 3.44)], 0.0020, "black", 4)
    tangle(s, m, [(1.70, 2.955), (1.74, 3.08), (1.88, 3.16), (1.94, 3.42)], 0.0018, "black", 5)
    tangle(s, m, [(3.60, 3.01), (3.66, 3.13), (3.50, 3.22), (3.44, 3.44)], 0.0020, "black", 6)
    tangle(s, m, [(1.52, 2.80), (1.62, 2.72), (1.78, 2.76), (1.84, 2.84), (2.3, 3.10), (2.42, 3.44)], 0.0016, "cable_white", 7)
    for i in range(6):
        x = 2.1 + i * 0.22
        s.tube(
            hang((x, TOP - 0.06, 3.45), (x + R.uniform(-0.3, 0.3), 0.05, 3.45 + R.uniform(-0.25, 0.25)), -0.0, 9, 0.06, i),
            0.0032,
            m["black" if i % 3 else "cable_white"],
            5,
        )
    s.box((2.55, 0.022, 3.30), (0.38, 0.044, 0.055), m["cap"], 0.004, rot=(0, 0.3, 0))
    [s.box((2.42 + i * 0.062, 0.058, 3.34 - i * 0.019), (0.03, 0.04, 0.03), m["black"], 0.004, rot=(0, 0.3, 0)) for i in range(4)]
    s.make(sharp_=0.6)
    chair(m, (1.98, 0, 2.22), 0.22)
    put(CACHE["hoodie"], (1.915, 1.075, 1.925), (0, 0.22, 0), name="hoodie", atlas="room")
    chair(m, (3.55, 0, 2.30), -0.5)
    chair(m, (2.35, 0, 4.62), math.pi + 0.4)
    chair(m, (3.5, 0, 4.75), math.pi - 0.7)


SCREENS = []


def screen(m, p, at, rot, size=(0.597, 0.336)):
    a, scr = pc.monitor(p, *size)
    o = a.make(at, (0, rot, 0))
    o["atlas"] = "hero"
    o = scr.make(at, (0, rot, 0))
    SCREENS.append((at, rot))
    o.name = f"screen_{len(SCREENS)}"
    o["atlas"] = "none"
    return o


def sleeve(m):
    s = Solid("sleeve")
    s.sheet(
        lambda u, v: (
            (abs(2 * u - 1) ** 0.9 * math.copysign(1, u - 0.5)) * 0.175,
            0.004 + 0.018 * (1 - abs(2 * u - 1) ** 9) * (1 - abs(2 * v - 1) ** 9) + 0.0015 * noise.noise(Vector((u * 5, v * 4, 0))),
            (v - 0.5) * 0.25,
        ),
        24,
        18,
        m["neoprene"],
        uv=False,
        up=True,
    )
    s.tube([(x * 0.172, 0.010, z * 0.122) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.0018, m["black"], 5, closed=True)
    o = s.make()
    me = o.data
    bpy.data.objects.remove(o)
    return me


def sheets(m, seed, where):
    R = random.Random(seed)
    s = Solid("papers")
    for i, (x, z, a) in enumerate(where):
        s_ = s.at((x, TOP + 0.0008 + i * 0.0004, z), (0, a, 0))
        s_.__enter__()
        s.sheet(
            lambda u, v, k=i: (
                (u - 0.5) * 0.21,
                0.004 * max(0, noise.noise(Vector((u * 2.5, v * 2.5, k)))) + 0.010 * max(0, u + v - 1.6) ** 2,
                (v - 0.5) * 0.297,
            ),
            6,
            8,
            m[("printed", "printed_text", "printed_table")[(i + len(where)) % 3]],
            up=True,
        )
        s_.__exit__()
    s.make()


def right_desk(m, p):
    """The desk by the wall, and what has not been opened yet."""
    desk(m, -2.55, 3.55)
    screen(m, p, (-2.72, TOP, 3.72), math.pi + 0.22)
    k = [o for o in bpy.data.objects if o.name.startswith("keyboard")][0]
    put(k.data, (-2.62, TOP, 3.40), (0, math.pi + 0.15, 0), name="keyboard", atlas="hero")
    k = [o for o in bpy.data.objects if o.name.startswith("mouse")][0]
    put(k.data, (-2.95, TOP, 3.38), (0, math.pi, 0), name="mouse", atlas="hero")
    cup(m).make((-2.18, TOP, 3.80))
    cup(m).make((-2.18, TOP + 0.006, 3.80), (0, 1, 0))
    cup(m, full=0.7).make((-2.28, TOP, 3.36))
    mug(m, "mug_blue").make((-3.2, TOP, 3.62), (0, 1, 0))
    sheets(m, 5, ((-2.12, 3.62, 0.5), (-3.15, 3.33, -0.2)))
    a, b = bottle(m, "glass_clear", "label_water")
    a.make((-3.28, TOP, 3.82))
    b.make((-3.28, TOP, 3.82))["atlas"] = "none"
    s = Solid("wires2")
    tangle(s, m, [(-2.72, 3.80), (-2.5, 3.88), (-2.3, 3.72), (-2.42, 3.62), (-2.2, 3.90)], 0.0030, "black", 3)
    tangle(s, m, [(-2.62, 3.49), (-2.58, 3.60), (-2.72, 3.66), (-2.75, 3.85)], 0.0020, "black", 4)
    tangle(s, m, [(-1.85, 3.30), (-1.98, 3.46), (-1.82, 3.62), (-2.02, 3.78), (-2.1, 3.92)], 0.0024, "cable_white", 6)
    s.box((-1.86, TOP + 0.014, 3.27), (0.028, 0.028, 0.052), m["cap"], 0.004, rot=(0, 0.4, 0))
    s.make(sharp_=0.6)
    chair(m, (-2.35, 0, 2.62), -0.35)
    chair(m, (-3.6, 0, 4.6), 2.0)
    for w, h, d, at, r, t, sd in (
        (0.46, 0.36, 0.36, (-4.12, 0, 5.92), 0.06, True, 1),
        (0.40, 0.28, 0.32, (-4.10, 0.362, 5.94), -0.12, True, 2),
        (0.52, 0.30, 0.40, (-3.55, 0, 5.98), 0.16, True, 3),
        (0.34, 0.22, 0.28, (-3.52, 0.302, 6.0), 0.5, True, 6),
        (0.44, 0.34, 0.34, (-4.16, 0, 5.30), -0.08, True, 4),
    ):
        o = carton(m, w, h, d, None, "card_box", t, sd)
        o.matrix_world = pose(at, (0, r, 0))
    put(model("cardboard_box_01", None, 1500, age=(0.3, 0.2)), (-4.14, 0.342, 5.28), (0, 1.5, 0), 0.8)
    b = Solid("bin")
    b.lathe(
        [(0, 0.006), (0.105, 0), (0.110, 0.004), (0.135, 0.30), (0.137, 0.303), (0.132, 0.30), (0.107, 0.010), (0, 0.012)], m["black"], 28
    )
    R = random.Random(4)
    [
        b.sheet(
            lambda u, v, c=c, k=i: tuple(
                np.array(c)
                + (
                    0.040
                    + 0.012
                    * noise.noise(
                        Vector(
                            (
                                5 * math.cos(TAU * u) * math.sin(math.pi * v),
                                5 * math.cos(math.pi * v),
                                5 * math.sin(TAU * u) * math.sin(math.pi * v) + 9 * k,
                            )
                        )
                    )
                )
                * np.array((math.cos(TAU * u) * math.sin(math.pi * v), math.cos(math.pi * v), -math.sin(TAU * u) * math.sin(math.pi * v)))
            ),
            12,
            8,
            m["paper"],
            uv=False,
        )
        for i, c in enumerate(((0.02, 0.25, 0.03), (-0.05, 0.26, -0.02), (0.04, 0.27, -0.05), (-0.01, 0.30, 0.0)))
    ]
    b.make((-1.55, 0, 3.95))


def far_wall(m):
    """A cream door in its wooden frame, coats, the red bottle the law wants."""
    s = Solid("door")
    x, w, h = -2.75, 0.84, 2.08
    z = D
    s.box((x, h / 2, z - 0.012), (w, h, 0.03), m["cream_door"], 0.002)
    [s.box((x + e * (w / 2 + 0.035), (h + 0.07) / 2, z - 0.018), (0.07, h + 0.07, 0.05), m["door_wood"], 0.003) for e in (-1, 1)]
    s.box((x, h + 0.036, z - 0.018), (w - 0.001, 0.068, 0.048), m["door_wood"], 0.003)
    s.cyl((x + w / 2 - 0.06, 1.02, z - 0.034), 0.024, 0.008, m["steel"], 18, "z")
    s.tube(
        bend([(x + w / 2 - 0.06, 1.02, z - 0.03), (x + w / 2 - 0.06, 1.02, z - 0.075), (x + w / 2 - 0.175, 1.02, z - 0.075)], 0.014, 4),
        0.0085,
        m["steel"],
        8,
    )
    s.box((x + w / 2 + 0.20, 1.12, z - 0.006), (0.085, 0.085, 0.010), m["white_metal"], 0.003)
    s.box((x + w / 2 + 0.20, 1.12, z - 0.013), (0.040, 0.044, 0.006), m["white_metal"], 0.002, rot=(0.08, 0, 0))
    s.make()["atlas"] = "room"
    bpy.context.scene.objects["door"].name = "far_door"
    k = Solid("hooks")
    hx, hy = -1.62, 1.74
    k.box((hx + 0.01, hy, z - 0.010), (0.60, 0.05, 0.018), m["door_wood"], 0.003)
    [
        k.tube(
            bend([(hx + a, hy, z - 0.02), (hx + a, hy - 0.01, z - 0.07), (hx + a, hy + 0.035, z - 0.085)], 0.015, 4), 0.006, m["black"], 7
        )
        or k.lathe([(0, 0.012), (0.011, 0.008), (0.012, 0), (0, -0.004)][::-1], m["black"], 12, (hx + a, hy + 0.035, z - 0.085))
        for a in (-0.18, -0.04, 0.10, 0.24)
    ]
    k.make()
    tote(m).make((hx + 0.10, hy + 0.012, z - 0.058), (0, 0, 0.025), sharp=60)
    umbrella(m).make((hx - 0.18, hy + 0.012, z - 0.062), (0, 0.3, 0), sharp=60)
    e = Solid("extinguisher")
    ex, ez = -3.55, D - 0.10
    e.lathe(
        [(0, 0.0), (0.068, 0), (0.072, 0.006), (0.072, 0.30), (0.060, 0.345), (0.024, 0.372), (0.020, 0.39)],
        m["red_gloss"],
        24,
        (ex, 1.0, ez),
    )
    e.box((ex, 1.405, ez), (0.022, 0.035, 0.085), m["black"], 0.004)
    e.tube(bend([(ex, 1.385, ez - 0.02), (ex + 0.10, 1.38, ez - 0.03), (ex + 0.088, 1.05, ez - 0.03)], 0.05, 5), 0.0075, m["black"], 7)
    e.lathe([(0.0725, 0.12), (0.0727, 0.24)], m["paper"], 20, (ex, 1.0, ez), arc=2.4, cap=False)
    e.box((ex, 1.95, D - 0.004), (0.15, 0.15, 0.004), m["sign_red"], 0.001)
    e.box((ex - 0.015, 1.93, D - 0.0065), (0.030, 0.085, 0.001), m["paper"])
    e.box((ex - 0.015, 1.980, D - 0.0065), (0.046, 0.012, 0.001), m["paper"])
    e.make()


def thinking_room(m, p):
    t = Solid("meeting_table")
    t.box((3.0, TOP, 7.9), (2.0, 0.026, 0.9), m["laminate"], 0.002)
    [t.box((3.0 + a * 0.9, TOP / 2, 7.9 + b * 0.36), (0.045, TOP, 0.045), m["grey_metal"], 0.002) for a in (-1, 1) for b in (-1, 1)]
    t.make()
    [chair(m, at, r) for at, r in (((2.4, 0, 8.65), math.pi + 0.2), ((3.5, 0, 8.7), math.pi - 0.3), ((2.7, 0, 7.15), 0.3))]
    laptop(m, None).make((2.75, TOP + 0.013, 7.9), (0, 0.3, 0))
    a, b = bottle(m, "glass_clear", "label_water")
    a.make((3.3, TOP + 0.013, 7.8))
    b.make((3.3, TOP + 0.013, 7.8))["atlas"] = "none"
    [cup(m).make((x, TOP + 0.013, z)) for x, z in ((3.05, 8.1), (2.3, 7.75))]


def side_walls(m):
    """Left (+x): a whiteboard and a row of binders. Right (-x): shelves that wait for their books."""
    s = Solid("whiteboard")
    x, z0, z1, y0, y1 = X - 0.012, 1.7, 3.9, 0.95, 2.15
    s.raw(
        [(x - 0.004, y0, z1), (x - 0.004, y0, z0), (x - 0.004, y1, z0), (x - 0.004, y1, z1)],
        [(3, 2, 1, 0)],
        m["thought_b"],
        False,
        [(0, 0), (1, 0), (1, 1), (0, 1)],
    )
    [
        s.box(c, d, m["grey_metal"], 0.002)
        for c, d in (
            ((x, y0, (z0 + z1) / 2), (0.02, 0.025, z1 - z0 + 0.02)),
            ((x, y1, (z0 + z1) / 2), (0.02, 0.025, z1 - z0 + 0.02)),
            ((x, (y0 + y1) / 2, z0), (0.02, y1 - y0, 0.025)),
            ((x, (y0 + y1) / 2, z1), (0.02, y1 - y0, 0.025)),
            ((x - 0.03, y0 - 0.014, (z0 + z1) / 2), (0.07, 0.006, 0.6)),
        )
    ]
    [
        s.cyl((x - 0.035, y0 - 0.003, (z0 + z1) / 2 - 0.2 + i * 0.13), 0.0085, 0.12, m[k], 10, "z")
        for i, k in enumerate(("black", "red", "mug_blue"))
    ]
    s.make(sharp_=0.8)
    c = Solid("cabinet")
    cx, cz = -X + 0.23, 2.0
    c.box((cx, 0.41, cz), (0.42, 0.80, 1.6), m["white_metal"], 0.004)
    [c.box((cx + 0.212, 0.42, cz + e * 0.40), (0.012, 0.74, 0.785), m["laminate"], 0.002) for e in (-1, 1)]
    [c.box((cx + 0.226, 0.62, cz + e * 0.05), (0.016, 0.12, 0.012), m["steel"], 0.003) for e in (-1, 1)]
    c.box((cx, 0.822, cz), (0.44, 0.022, 1.62), m["laminate"], 0.002)
    R = random.Random(7)
    z = cz - 0.55
    for i in range(7):
        w = R.choice((0.05, 0.075))
        c.box(
            (cx + 0.02, 0.833 + 0.155, z),
            (0.27, 0.31, w),
            m[("mug_blue", "black", "grey_metal", "red")[R.randrange(4)]],
            0.002,
            rot=(R.uniform(-0.01, 0.01) if i < 6 else 0.22, 0, 0),
        )
        c.box((cx + 0.1555, 0.833 + 0.20, z), (0.002, 0.10, w * 0.7), m["paper"]) if i < 6 else None
        z += w + 0.004
    c.make()
    put(CACHE["ficus_mesh"], (cx + 0.02, 0.833, cz + 0.42), (0, 2, 0), 1.25, name="ficus2") if "ficus_mesh" in CACHE else None


def shift(dx, make, which=lambda o: True):
    """Builds something, then moves it all sideways."""
    old = set(bpy.data.objects)
    n = len(SCREENS)
    make()
    [setattr(o, "matrix_world", Matrix.Translation((dx, 0, 0)) @ o.matrix_world) for o in bpy.data.objects if o not in old and which(o)]
    SCREENS[n:] = [((at[0] + dx, *at[1:]), r) for at, r in SCREENS[n:]]


def build():
    m = matter()
    p = pc.assemble_matter()
    m.update({k: p[k] for k in ("steel", "key_side")})
    SCREENS.clear()
    CACHE["hoodie"] = garment(m, "hoodie", "Object_6$|Object_8$", m["melange"], 7000, 0.42, hood=0.76)
    shell(m)
    lamps_at = overhead(m)
    windows(m)
    glass_room(m)
    hoop(m)
    shift(-0.27, lambda: left_desks(m, p))
    CACHE["ficus_mesh"] = next(o for o in bpy.data.objects if o.name.startswith("ficus")).data
    shift(0.42, lambda: right_desk(m, p), lambda o: not o.name.startswith(("carton", "cardboard")))
    far_wall(m)
    thinking_room(m, p)
    side_walls(m)
    ball(m, (1.03, TOP + 0.0622, 2.80))
    empty("cam_throw", (-0.92, 1.58, 0.42), look=(-0.02, 1.63, 6.2), fov=43)
    empty("cam_window", (-0.9, 1.5, 4.9), look=(0.9, 1.42, 0), fov=46)
    empty("stand_luca", (0.26, 0, 2.35), (0, -0.04, 0))
    empty("sit_lulu", (-1.52, TOP, 3.42), (0, -2.5, 0))
    empty("soft_throw", (0.15, 0, 3.4))
    empty("soft_flight", (0.05, 0, 4.7))
    empty("soft_rim", (0, 0, 6.05))
    bpy.context.scene["ceiling_lamps"] = [v for a in lamps_at for v in a]
    bpy.context.scene["screens"] = [v for at, r in SCREENS for v in (*at, r)]
    return {}


def matter():
    k = dict(dirt=0.25, dust=0.15)
    far = dict(dirt=0.15, dust=0.0)

    def grid():
        s = Mat("ceiling")
        u = s.n("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
        s.bump(s.image(ART / "ceiling_h.png", u, True, False).outputs[0], 0.006)
        return s.done(s.image(ART / "ceiling_c.png", u, box=False).outputs[0], 0.55, dirt=0.1, dust=0, uneven=0.10)

    def scuffed(s, c, r):
        w = s.n("ShaderNodeNewGeometry").outputs["Position"]
        sep = s.n("ShaderNodeSeparateXYZ")
        s.L.new(w, sep.inputs[0])
        low = s.ramp(sep.outputs["Z"], 0.9, 0.1)
        q = s.math("MULTIPLY", s.ramp(s.noise(3.0, 9, 0.72, w), 0.60, 0.72), s.math("ADD", s.math("MULTIPLY", low, 0.5), 0.10))
        return s.mix(q, c, lin("#7d776a")), r

    def grain(s, c, r):  # flames of the wood, each sheet its own
        # sliced from three different trunks: a flame is two fingers wide and as tall as a forearm, and it always stands up
        w = s.n("ShaderNodeNewGeometry").outputs["Position"]
        sep = s.n("ShaderNodeSeparateXYZ")
        s.L.new(w, sep.inputs[0])
        sheet = s.math("FLOOR", s.math("DIVIDE", s.math("ADD", sep.outputs["X"], 1.0995), 0.733))
        own = s.math("FRACT", s.math("MULTIPLY", s.math("SINE", s.math("ADD", s.math("MULTIPLY", sheet, 12.9898), 4.1)), 437.585))
        apart = s.n("ShaderNodeCombineXYZ")
        s.L.new(s.math("MULTIPLY", sheet, 7.31), apart.inputs[0])
        s.L.new(s.math("MULTIPLY", sheet, 3.77), apart.inputs[2])
        add = s.n("ShaderNodeVectorMath")
        add.operation = "ADD"
        s.L.new(s.where((1, 1, 0.085)), add.inputs[0])
        s.L.new(apart.outputs[0], add.inputs[1])
        a = s.noise(13.0, 3, 0.42, add.outputs[0])
        rings = s.math("ABSOLUTE", s.math("SUBTRACT", s.math("FRACT", s.math("MULTIPLY", a, 9.0)), 0.5))
        c = s.mix(s.math("MULTIPLY", own, 0.34), c, lin("#5e3c22"))
        fine = s.noise(1, 5, 0.7, s.where((160, 160, 3)))
        c = s.mix(s.math("MULTIPLY", s.ramp(rings, 0.20, 0.48), 0.30), c, lin("#5a3216"))
        return s.mix(s.math("MULTIPLY", s.ramp(fine, 0.5, 0.72), 0.30), c, lin("#4a2a14")), r

    def terrazzo():
        """Cream cement with crumbs of marble from the size of a grain of rice to that of a coin, polished by forty years of shoes."""
        s = Mat("terrazzo")
        w = s.n("ShaderNodeNewGeometry").outputs["Position"]
        base = s.mix(s.noise(5, 6, 0.6, w), lin("#c9bfa9"), lin("#b8ac93"))
        h = 0.0
        for scale, keep, tones in (
            (26, 0.55, ("#d8d2c2", "#a8977a", "#8a8176")),
            (58, 0.50, ("#dcd7ca", "#9c8c74", "#6f675c")),
            (120, 0.5, ("#d5cebd", "#8c7d66", "#b7a88e")),
        ):
            v = s.n("ShaderNodeTexVoronoi")
            v.inputs["Scale"].default_value = scale
            v.inputs["Randomness"].default_value = 0.95
            s.L.new(w, v.inputs["Vector"])
            sep = s.n("ShaderNodeSeparateColor")
            s.L.new(v.outputs["Color"], sep.inputs[0])
            r, g, b = sep.outputs[0], sep.outputs[1], sep.outputs[2]
            size = s.math("ADD", 0.24, s.math("MULTIPLY", b, 0.24))
            edge = s.ramp(
                s.math(
                    "SUBTRACT",
                    size,
                    s.math(
                        "ADD", v.outputs["Distance"], s.math("MULTIPLY", s.math("SUBTRACT", s.noise(scale * 2.4, 3, 0.6, w), 0.5), 0.22)
                    ),
                ),
                0.0,
                0.05,
            )
            on = s.math("MULTIPLY", edge, s.math("LESS_THAN", r, keep))
            tone = s.mix(s.math("GREATER_THAN", g, 0.55), lin(tones[0]), lin(tones[1]))
            tone = s.mix(s.math("GREATER_THAN", g, 0.86), tone, lin(tones[2]))
            base = s.mix(s.math("MULTIPLY", on, 0.82), base, tone)
        sp = s.n("ShaderNodeSeparateXYZ")
        s.L.new(w, sp.inputs[0])
        joint = 0.0
        for k in ("X", "Y"):
            q = s.math("ABSOLUTE", s.math("SUBTRACT", s.math("FRACT", s.math("DIVIDE", sp.outputs[k], 0.40)), 0.5))
            joint = s.math("MAXIMUM", joint, s.ramp(q, 0.4955, 0.4985))
        base = s.mix(s.math("MULTIPLY", joint, 0.55), base, lin("#6e6555"))
        base = s.mix(s.math("MULTIPLY", s.ramp(s.noise(0.8, 4, 0.5, w), 0.35, 0.8), 0.12), base, lin("#8a8070"))
        return s.done(
            base,
            s.math(
                "ADD",
                s.math("ADD", 0.11, s.math("MULTIPLY", joint, 0.3)),
                s.math("MULTIPLY", s.ramp(s.noise(1.1, 4, 0.5, w), 0.25, 0.85), 0.15),
            ),
            0,
            dirt=0.35,
            dust=0.04,
            reach=0.1,
        )

    return dict(
        wall=surface(
            "wall",
            "beige_wall_001",
            1.8,
            tint="#e2dccd",
            mix=0.92,
            gain=1.08,
            bump=0.0010,
            world=True,
            extra=scuffed,
            dirt=0.35,
            dust=0,
            reach=0.12,
        ),
        floor=terrazzo(),
        ceiling=grid(),
        thought_a=picture("thought_a", ART / "wall_a.png", 0.25, **far),
        thought_b=picture("thought_b", ART / "wall_b.png", 0.22, **far),
        marble=surface("marble", "terrazzo_tiles", 0.9, tint="#c2b8a6", mix=0.7, bump=0, **k),
        skirt=plain("skirt", "#26221e", 0.4, **k),
        louvre=plain("louvre", "#c8cac8", 0.18, 0.9, dirt=0.1, dust=0.1),
        white_metal=plain("white_metal", "#c6c3ba", 0.38, dirt=0.3, dust=0.2),
        dark_air=plain("dark_air", "#23221f", 0.8),
        light_ceiling=glow("light_ceiling", "#ffffff", 4),
        alu=plain("alu", "#141414", 0.36, 0.0, edge=dict(c="#6a6a68", metal=0.6, r=0.0015), dirt=0.2, dust=0.25),
        slat=plain("slat", "#bdb6a4", 0.38, dirt=0.3, dust=0.45),
        cord=plain("cord_white", "#b5b0a2", 0.7),
        wand=plain("wand", "#a9a9a4", 0.2),
        glass_window=glass("glass_window", "#cfd8d8", 0.06),
        glass_wall=glass("glass_wall", "#c8d2d0", 0.09),
        veneer=surface(
            "veneer",
            "okoume_veneer",
            0.5,
            stretch=(1, 1, 3),
            tint="#7c5636",
            mix=0.75,
            gain=0.78,
            sat=0.72,
            rough=0.7,
            bump=0.0006,
            extra=grain,
            dirt=0.2,
            dust=0.02,
        ),
        board=plain("board", "#cbc9c2", 0.25, scratch=0.2, dirt=0.3, dust=0.1),
        red=plain("red", "#a3201b", 0.4, **k),
        orange=plain("orange", "#b93a16", 0.34, edge=dict(c="#7a5a48", metal=0.7, r=0.0012), dirt=0.3, dust=0.15),
        net=net_matter(),
        ball=ball_skin(),
        laminate=plain("laminate", "#cdcac1", 0.36, dirt=0.35, dust=0.10, uneven=0.10, grain=0.00008),
        edge=plain("edge", "#4d4b47", 0.5, **k),
        grey_metal=plain("grey_metal", "#8d8e8c", 0.42, 0.1, **k),
        black=plain("black", "#17171a", 0.45, dirt=0.2, dust=0.3),
        chair=surface(
            "chair_cloth",
            "poly_wool_herringbone",
            0.12,
            tint="#1b1b1e",
            mix=1,
            gain=1.0,
            bump=0.0006,
            rough=0.9,
            dirt=0.1,
            dust=0.45,
            uneven=0.2,
        ),
        melange=surface(
            "melange", "jersey_melange", 0.22, tint="#6d7078", mix=0.8, gain=1.15, bump=0.0004, dirt=0.4, dust=0.05, reach=0.05
        ),
        tote=picture("tote", ART / "tote.png", 0.92, dirt=0.25, dust=0.05, reach=0.03),
        canvas=plain("canvas", "#3a4a3c", 0.92, dirt=0.25, dust=0.05, grain=0.0002, grain_scale=900),
        umbrella=plain("umbrella", "#15161b", 0.58, dirt=0.1, dust=0.12),
        space_grey=plain("space_grey", "#55565a", 0.34, 0.85, dirt=0.1, dust=0.2),
        space_grey2=plain("space_grey2", "#606166", 0.28, 0.7),
        paper=plain("paper", "#c9c7be", 0.7, dirt=0.1, dust=0),
        printed=picture("printed", ART / "page.png", 0.65, dirt=0.05, dust=0),
        printed_text=picture("printed_text", ART / "page_text.png", 0.65, dirt=0.05, dust=0),
        printed_table=picture("printed_table", ART / "page_table.png", 0.65, dirt=0.05, dust=0),
        coffee=plain("coffee", "#1c0f08", 0.12),
        mug_white=plain("mug_white", "#c9c6bc", 0.16, dirt=0.2),
        mug_dark=plain("mug_dark", "#26282c", 0.22),
        mug_blue=plain("mug_blue", "#22416e", 0.25),
        glass_green=glass("glass_green", "#2f8f56", 0.34, 0.06),
        glass_clear=glass("glass_clear", "#cfdde2", 0.17, 0.05),
        label_green=picture("label_green", ART / "green.png", 0.35),
        label_water=picture("label_water", ART / "water.png", 0.35),
        cap=plain("cap", "#c4c4c0", 0.4),
        pot=plain("pot", "#383a3d", 0.6, dirt=0.4, dust=0.4),
        soil=plain("soil", "#2a1d13", 0.95, grain=0.003, grain_scale=160),
        bark=plain("bark", "#6d5c48", 0.8, dirt=0.5, grain=0.0012, grain_scale=140),
        leaf=plain("leaf", "#2f5a20", 0.34, uneven=0.6, dust=0.35),
        leaf_old=plain("leaf_old", "#a08226", 0.55, uneven=0.6),
        cable_white=plain("cable_white", "#bcbab2", 0.45, **k),
        neoprene=plain("neoprene", "#141417", 0.75, grain=0.0002, grain_scale=900, dust=0.35),
        card_box=surface("card_box", "plywood", 0.9, tint="#a8825a", mix=0.94, gain=1.0, rough=1.2, bump=0.0006, dirt=0.25, dust=0.10),
        tape=plain("tape", "#a88b5c", 0.22, dirt=0.2),
        cream_door=plain("cream_door", "#c2b592", 0.4, uneven=0.12, dirt=0.4, dust=0.05),
        door_wood=surface("door_wood", "okoume_veneer", 0.9, tint="#8a4f26", mix=0.8, bump=0.0004, dirt=0.3, dust=0.1),
        red_gloss=plain("red_gloss", "#8f1512", 0.18, dirt=0.2, dust=0.25),
        sign_red=plain("sign_red", "#a51f1a", 0.4),
    )


def net_matter():
    s = Mat("solid_net")
    a = s.n("ShaderNodeVertexColor", layer_name="Col")
    s.L.new(a.outputs[0], s.p.inputs["Base Color"])
    s.p.inputs["Roughness"].default_value = 0.8
    return s.m
