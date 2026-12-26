"""The garage of a small Roman house: twenty years of things that may still be useful, and a bench cleared for one evening."""

import math, random
import pc, pc_plan as P
from kit import *

W, D, H, T = 4.2, 5.2, 2.6, 0.2  # inside: x from -2.1 to 2.1, z from the wall (.2) to 5.4
BACK = T + D
TOP = 0.86
OPEN_W, OPEN_H = 2.5, 2.4


def lime(name, **k):
    """Plaster given by hand in layers: white over an older green, bare where the damp climbs, dirty where shoulders pass."""

    def more(s, c, r):
        w = s.n("ShaderNodeNewGeometry").outputs["Position"]
        sep = s.n("ShaderNodeSeparateXYZ")
        s.L.new(w, sep.inputs[0])
        y = sep.outputs["Z"]
        big, mid, fine = s.noise(0.9, 5, 0.6, w), s.noise(3.2, 9, 0.68, w), s.noise(30, 6, 0.7, w)
        paint = s.mix(s.ramp(big, 0.38, 0.62), lin("#b9b2a0"), lin("#a39c88"))
        paint = s.mix(0.35, paint, c, "SOFT_LIGHT")
        low = s.ramp(y, 1.45, 0.0)  # the lower part gave up first
        gone = s.ramp(
            s.math("ADD", s.math("ADD", mid, s.math("MULTIPLY", low, 0.21)), s.math("MULTIPLY", s.math("SUBTRACT", big, 0.5), 0.3)),
            0.635,
            0.655,
        )
        edge = s.ramp(
            s.math("ADD", s.math("ADD", mid, s.math("MULTIPLY", low, 0.21)), s.math("MULTIPLY", s.math("SUBTRACT", big, 0.5), 0.3)),
            0.60,
            0.637,
        )
        green = lin("#7f8f7c")
        under = s.mix(s.ramp(s.noise(6, 7, 0.7, w), 0.46, 0.54), c, green)
        out = s.mix(gone, paint, under)
        rim = s.math("SUBTRACT", edge, gone, True)
        out = s.mix(s.math("MULTIPLY", rim, 0.5), out, lin("#d6d0c0"))
        damp = s.math("MULTIPLY", s.ramp(y, 0.55, 0.02), s.ramp(s.math("ADD", big, s.math("MULTIPLY", fine, 0.3)), 0.5, 0.8))
        out = s.mix(s.math("MULTIPLY", damp, 0.62), out, lin("#4d463b"))
        hand = s.math("MULTIPLY", s.ramp(s.noise(1.7, 6, 0.7, w), 0.52, 0.74), 0.32)
        out = s.mix(hand, out, lin("#6b5f4c"))
        h = s.math("ADD", s.math("MULTIPLY", gone, -1.0), s.math("MULTIPLY", s.noise(55, 6, 0.7, w), 0.22))
        s.bump(h, 0.004)
        return out, s.math("ADD", s.math("MULTIPLY", r, 0.3), 0.58, True)

    return surface(name, "grey_plaster_02", 2.0, world=True, extra=more, **k)


def slab(name):
    def more(s, c, r):
        w = s.n("ShaderNodeNewGeometry").outputs["Position"]
        big, mid = s.noise(0.7, 6, 0.6, w), s.noise(2.6, 8, 0.65, w)

        def stain(x, z, rad, seed):
            d = s.n("ShaderNodeVectorMath", operation="DISTANCE")
            s.L.new(w, d.inputs[0])
            d.inputs[1].default_value = (x, -z, 0)
            return s.ramp(
                s.math(
                    "ADD",
                    s.math("DIVIDE", d.outputs["Value"], rad),
                    s.math("MULTIPLY", s.math("SUBTRACT", s.noise(4 + seed, 6, 0.6, w), 0.5), 1.7),
                ),
                1.12,
                0.22,
            )

        oil = 0.0
        for i, (x, z, q) in enumerate(
            (
                (0.30, 1.75, 0.62),
                (-0.45, 2.35, 0.40),
                (0.75, 2.95, 0.20),
                (-1.0, 1.15, 0.30),
                (0.05, 3.35, 0.15),
                (1.05, 0.8, 0.34),
                (-0.10, 1.05, 0.16),
                (-0.75, 3.0, 0.12),
            )
        ):
            v = stain(x, z, q, i)
            oil = v if i == 0 else s.math("MAXIMUM", oil, v)
        c = s.mix(s.math("MULTIPLY", s.ramp(big, 0.4, 0.7), 0.35), c, lin("#5a5348"))
        halo = s.ramp(oil, 0.0, 0.45)
        c = s.mix(s.math("MULTIPLY", halo, 0.40), c, lin("#453a2b"))
        c = s.mix(
            s.math("MULTIPLY", oil, 0.72), c, lin("#1f1810")
        )  # old oil is brown and concrete drinks it: no edge, and no shine that would give back the sky
        return c, s.math("MAXIMUM", s.math("MULTIPLY", r, 0.95), 0.66)

    return surface(name, "garage_floor", 2.6, gain=0.92, world=True, extra=more, bump=0.012, dirt=0.8, dust=0.14, reach=0.16)


def used(s, c, r):
    """The top of a bench keeps a diary: rings of tins, burns, drops of every colour the house has had."""
    w = s.n("ShaderNodeNewGeometry").outputs["Position"]
    big, mid = s.noise(1.3, 6, 0.65, w), s.noise(7, 8, 0.7, w)
    c = s.mix(s.math("MULTIPLY", s.ramp(big, 0.38, 0.62), 0.55), c, s.mix(1.0, c, lin("#8a6a48"), "MULTIPLY"))
    c = s.mix(s.math("MULTIPLY", s.ramp(mid, 0.60, 0.70), 0.5), c, lin("#2a1f17"))

    def spot(x, z, rad, thick):
        d = s.n("ShaderNodeVectorMath", operation="DISTANCE")
        s.L.new(w, d.inputs[0])
        d.inputs[1].default_value = (x, -z, TOP)
        v = d.outputs["Value"]
        return s.math(
            "MULTIPLY",
            s.math("SUBTRACT", s.ramp(v, rad + 0.003, rad), s.ramp(v, rad - thick, rad - thick - 0.004), True),
            s.ramp(s.noise(14, 5, 0.6, w), 0.36, 0.52),
        )

    for x, z, q, t, col, a in (
        (-0.30, 4.93, 0.062, 0.005, "#33506b", 0.75),
        (0.98, 4.93, 0.085, 0.005, "#2a1f17", 0.8),
        (-0.15, 4.67, 0.040, 0.004, "#2a1f17", 0.6),
        (0.70, 4.98, 0.035, 0.036, "#1c1611", 0.55),
    ):
        c = s.mix(s.math("MULTIPLY", spot(x, z, q, t), a), c, lin(col))
    # the photograph is a metre wide and an eye comes to forty centimetres: fibres as thin as a pencil line, and pores, on top of it
    thin = s.n("ShaderNodeMapping")
    thin.inputs["Scale"].default_value = (1, 26, 26)
    s.L.new(w, thin.inputs["Vector"])
    fibre = s.noise(21, 4, 0.72, thin.outputs[0])
    pore = s.ramp(s.noise(46, 3, 0.6, thin.outputs[0]), 0.60, 0.70)
    c = s.mix(s.math("MULTIPLY", s.ramp(fibre, 0.56, 0.40), 0.42), c, s.mix(1.0, c, lin("#6e5136"), "MULTIPLY"))
    c = s.mix(s.math("MULTIPLY", s.ramp(fibre, 0.55, 0.72), 0.22), c, lin("#c3a67c"))
    c = s.mix(s.math("MULTIPLY", pore, 0.5), c, lin("#241912"))
    v = s.n("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 11
    s.L.new(w, v.inputs["Vector"])
    drop = s.math("MULTIPLY", s.ramp(v.outputs["Distance"], 0.075, 0.055), s.ramp(s.noise(2.2, 3, 0.5, w), 0.52, 0.58))
    return s.mix(s.math("MULTIPLY", drop, 0.85), c, lin("#b9b4a4")), r


def shell(m):
    s = Solid("shell")
    wall, x = m["wall"], W / 2

    # loose tiles: each gets the sharpness that its own distance from the eye deserves
    def wallpaper(O, U, V_, w, h, mat, step=0.52):
        nu, nv = max(1, round(w / step)), max(1, round(h / step))
        O, U, V_ = V(O), V(U), V(V_)
        for i in range(nu):
            for j in range(nv):
                a, b, c, d = w * i / nu, w * (i + 1) / nu, h * j / nv, h * (j + 1) / nv
                s.raw([O + U * a + V_ * c, O + U * b + V_ * c, O + U * b + V_ * d, O + U * a + V_ * d], [(0, 1, 2, 3)], mat, False)

    wallpaper((-x, 0, BACK), (1, 0, 0), (0, 0, -1), W, D, m["floor"])
    wallpaper((-OPEN_W / 2, 0, T), (1, 0, 0), (0, 0, -1), OPEN_W, T + 0.02, m["floor"])
    wallpaper((-x, H, T), (1, 0, 0), (0, 0, 1), W, D, m["ceil"], 0.9)
    wallpaper((x, 0, BACK), (-1, 0, 0), (0, 1, 0), W, H, wall)
    wallpaper((x, 0, T), (0, 0, 1), (0, 1, 0), D, H, wall, 0.65)
    wallpaper((-x, 0, BACK), (0, 0, -1), (0, 1, 0), D, H, wall, 0.65)
    for x0, x1, y0 in ((-x, -OPEN_W / 2, 0), (OPEN_W / 2, x, 0), (-OPEN_W / 2, OPEN_W / 2, OPEN_H)):
        wallpaper((x0, y0, T), (1, 0, 0), (0, 1, 0), x1 - x0, H - y0, wall, 0.9)
    s.box((0, H - 0.09, 2.75), (W, 0.18, 0.24), m["ceil"], 0.012)
    o = s.make(sharp=20, weld=False)
    o["atlas"] = "room"
    o["shell"] = 1
    f = Solid("frame")
    k = m["door_iron"]  # the iron of the door, that stays
    for e in (-1, 1):
        f.box((e * (OPEN_W / 2 - 0.02), OPEN_H / 2, 0.13), (0.04, OPEN_H, 0.05), k, 0.003)
        f.box((e * (OPEN_W / 2 - 0.045), 1.35, 0.185), (0.012, 2.1, 0.03), k, 0.002)
        f.box((e * (OPEN_W / 2 + 0.06), 1.0 - e * 0.2, 0.26), (0.09, 0.62, 0.09), k, 0.006)
        f.tube([(e * (OPEN_W / 2 + 0.06), 1.3 - e * 0.2, 0.26), (e * (OPEN_W / 2 + 0.06), 2.36, 0.26)], 0.003, m["steel"], 5)
        f.cyl((e * (OPEN_W / 2 + 0.06), 2.36, 0.24), 0.045, 0.02, k, 18, "x")
        f.box((e * (OPEN_W / 2 - 0.05), 2.375, 0.72), (0.035, 0.03, 1.1), k, 0.003)
    f.box((0, OPEN_H - 0.015, 0.13), (OPEN_W, 0.03, 0.05), k, 0.003)
    f.box((0, 0.006, 0.1), (OPEN_W, 0.012, 0.05), k, 0.003)
    f.make(sharp_=0.6)["atlas"] = "room"


def door(m):
    """Up and over: the middle climbs in the rails while the top slides in under the ceiling. Origin in its middle, faces the street (-Z)."""
    s = Solid("door")
    w, h = OPEN_W - 0.10, OPEN_H - 0.06
    n = 21
    k = m["door_paint"]
    pr = []
    for i in range(n):
        x0 = -w / 2 + w * i / n
        u = w / n
        pr += [(x0, -0.012), (x0 + u * 0.30, -0.012), (x0 + u * 0.42, 0), (x0 + u * 0.88, 0)]
    pr.append((w / 2, -0.012))
    s.raw(
        [(x, y, z) for y in (-h / 2 + 0.03, h / 2 - 0.03) for x, z in pr],
        [(i, i + len(pr), i + 1 + len(pr), i + 1) for i in range(len(pr) - 1)],
        k,
        False,
    )
    s.raw(
        [(x, y, z + 0.0012) for y in (-h / 2 + 0.03, h / 2 - 0.03) for x, z in pr],
        [(i, i + 1, i + 1 + len(pr), i + len(pr)) for i in range(len(pr) - 1)],
        k,
        False,
    )
    for y in (-h / 2 + 0.02, h / 2 - 0.02, 0):
        s.box((0, y, 0.016), (w, 0.04, 0.03), k, 0.002)
    for x in (-w / 2 + 0.02, w / 2 - 0.02, 0):
        s.box((x, 0, 0.016), (0.04, h, 0.03), k, 0.002)
    for e in (-1, 1):
        s.box((e * w * 0.25, 0, 0.02), (0.012, h * 1.0, 0.012), k, 0.001, rot=(0, 0, e * 0.44))
    s.lathe([(0.0, -0.05), (0.010, -0.05), (0.010, -0.024), (0.024, -0.022), (0.026, -0.012)], m["steel"], 14, (0.0, -0.12, 0), "z")
    s.box((0, -0.12, -0.052), (0.11, 0.018, 0.012), m["steel"], 0.005, seg=2)
    s.cyl((0, -0.20, -0.013), 0.011, 0.006, m["brass"], 14, "z")
    s.box((0, -h / 2 + 0.012, -0.004), (w, 0.03, 0.006), m["rubber"], 0.001)
    return s.make(
        (0, OPEN_H - 0.04 - 1.2 * math.cos(OPENED), 0.1), (OPENED, 0, 0), sharp_=0.6, least=130
    )  # its outside is met in the street, where no camera of the room is


OPENED = math.radians(86)


def bench(m):
    s = Solid("bench")
    z0, z1, L = 4.60, 5.33, 2.36
    R = random.Random(2)
    d = (z1 - z0) / 4
    k = m["wood_top"]
    for i in range(4):
        s.box(
            (R.uniform(-0.012, 0.012), TOP - 0.024 + R.uniform(-0.0012, 0.0012), z0 + d * (i + 0.5)),
            (L + R.uniform(-0.02, 0.02), 0.048, d - 0.004 - R.random() * 0.003),
            k,
            0.004,
            seg=2,
            rot=(0, R.uniform(-0.002, 0.002), 0),
        )
    s.make(sharp_=2.5)["atlas"] = "room"
    s = Solid("bench_edge")
    s.box((0, TOP - 0.0238, z0 - 0.003), (L + 0.022, 0.0496, 0.012), k, 0.003, seg=2)
    s.make(sharp_=3.0)["atlas"] = (
        "room"  # the strip nailed along the front: whoever sits down has it a hand from the eyes, and it needs three times the pixels of the planks behind it
    )
    s = Solid("bench_frame")
    for x in (-L / 2 + 0.10, L / 2 - 0.10):
        for z in (z0 + 0.08, z1 - 0.06):
            s.box((x, (TOP - 0.05) / 2, z), (0.088, TOP - 0.05, 0.088), m["wood_leg"], 0.005)
        s.box((x, 0.20, (z0 + z1) / 2), (0.045, 0.09, z1 - z0 - 0.1), m["wood_leg"], 0.004)
    s.box((0, TOP - 0.11, z0 + 0.055), (L - 0.12, 0.12, 0.032), m["wood_leg"], 0.004)
    s.box((0, TOP - 0.11, z1 - 0.05), (L - 0.12, 0.12, 0.032), m["wood_leg"], 0.004)
    for i in range(3):
        s.box((R.uniform(-0.02, 0.02), 0.255, z0 + 0.15 + i * 0.2), (L - 0.1, 0.022, 0.17), m["wood_top"], 0.003)
    for x in (-L / 2 + 0.2, -0.4, 0.5, L / 2 - 0.2):
        [s.cyl((x + R.uniform(-0.02, 0.02), TOP + 0.0004, z0 + d * (i + 0.5)), 0.0045, 0.0016, m["rust"], 8) for i in range(4)]
    s.make(sharp_=1.6)["atlas"] = "room"


def jar(name, prof, m, seg=20):
    s = Solid(name)
    s.lathe(prof, m, seg)
    return s


def passata(m, fill="sauce"):
    """Beer bottles and jars kept all winter to be filled with tomato in August."""
    s = Solid("bottle")
    R = 0.031
    s.lathe(
        [(0.0, 0.004), (0.022, 0.0), (R - 0.002, 0.002), (R, 0.006), (R, 0.150), (R * 0.95, 0.165), (R * 0.70, 0.186)],
        m[fill],
        18,
        cap=False,
    )
    s.lathe([(R * 0.70, 0.186), (0.0145, 0.206), (0.0128, 0.222), (0.0128, 0.238)], m["glass_dark"], 18, cap=False)
    s.lathe([(0.0128, 0.236), (0.0162, 0.237), (0.0168, 0.240), (0.0165, 0.2445), (0.0135, 0.2465), (0, 0.2468)], m["cap_gold"], 18)
    return s.make()


def vaso(m, fill, lid):
    s = Solid("jar")
    R = 0.043
    s.lathe([(0, 0.004), (R - 0.006, 0), (R, 0.006), (R, 0.085), (R - 0.004, 0.096), (R - 0.008, 0.102)], m[fill], 20, cap=False)
    s.lathe([(R - 0.004, 0.100), (R - 0.003, 0.102), (R - 0.003, 0.113), (R - 0.005, 0.1152), (0, 0.1145)], m[lid], 24)
    return s.make()


def damigiana(m, dressed=True, seed=0):
    s = Solid("demijohn")
    R = 0.205
    g = m["glass_green"]
    body = [
        (0, 0.012),
        (0.12, 0.006),
        (0.175, 0.03),
        (0.203, 0.11),
        (0.206, 0.19),
        (0.192, 0.28),
        (0.155, 0.355),
        (0.10, 0.41),
        (0.058, 0.438),
        (0.040, 0.465),
        (0.034, 0.52),
        (0.034, 0.555),
        (0.043, 0.558),
        (0.044, 0.575),
        (0.036, 0.580),
        (0.0, 0.578),
    ]
    s.lathe(body, g, 28)
    s.cyl((0, 0.592, 0), 0.029, 0.04, m["cork"], 12, bevel=0.004)
    if dressed:  # the basket: staves and hoops of plastic, as every cellar has them
        n = 22
        for i in range(n):
            a = TAU * i / n
            f = lambda r: (r * math.cos(a), r * math.sin(a))
            s.tube(
                [
                    (f(0.17)[0], 0.004, f(0.17)[1]),
                    (f(0.196)[0], 0.04, f(0.196)[1]),
                    (f(0.212)[0], 0.13, f(0.212)[1]),
                    (f(0.217)[0], 0.245, f(0.217)[1]),
                    (f(0.218)[0], 0.33, f(0.218)[1]),
                ],
                0.0052,
                m["straw"],
                5,
            )
        for j in range(17):
            y = 0.012 + j * 0.0195
            r = np.interp(y, [0, 0.04, 0.13, 0.25, 0.34], [0.172, 0.198, 0.214, 0.219, 0.220])
            s.tube(
                [
                    (
                        (r + 0.0028 * (-1) ** (i + j)) * math.cos(TAU * i / (n * 1)),
                        y + 0.0015 * math.sin(i * 2.3 + j),
                        (r + 0.0028 * (-1) ** (i + j)) * math.sin(TAU * i / (n * 1)),
                    )
                    for i in range(n)
                ],
                0.0060,
                m["straw"],
                4,
                closed=True,
            )
        for e in (0, math.pi):
            s.tube(
                [
                    (0.222 * math.cos(e + t), 0.325 + 0.06 * math.cos(t / 0.30 * math.pi / 2), 0.222 * math.sin(e + t))
                    for t in np.linspace(-0.30, 0.30, 9)
                ],
                0.009,
                m["straw"],
                6,
            )
    return s.make()


def tin(m, body, r=0.085, h=0.19, open_=False, run="white_paint"):
    s = Solid("tin")
    s.lathe(
        [
            (0, 0.004),
            (r - 0.004, 0.004),
            (r - 0.001, 0.0),
            (r + 0.0012, 0.002),
            (r, 0.006),
            (r, h * 0.33),
            (r + 0.001, h * 0.335),
            (r, h * 0.34),
            (r, h - 0.006),
            (r + 0.0014, h - 0.002),
            (r - 0.001, h),
            (r - 0.006, h - 0.003),
        ]
        + (
            [(r - 0.008, h * 0.55), (0, h * 0.55)]
            if open_
            else [(r - 0.010, h - 0.007), (r - 0.018, h - 0.004), (r - 0.020, h - 0.009), (0, h - 0.009)]
        ),
        m[body],
        28,
    )
    R = random.Random(hash(body) % 97)
    for i in range(5):
        a = R.uniform(0, TAU)
        l = R.uniform(0.02, 0.11)
        s.sheet(
            lambda u, v, a=a, l=l: (
                (r + 0.0010 * math.sin(u * math.pi)) * math.cos(a + (u - 0.5) * (0.13 if v < 0.85 else 0.09)),
                h - 0.003 - l * v,
                (r + 0.0012 * math.sin(u * math.pi)) * math.sin(a + (u - 0.5) * 0.13),
            ),
            4,
            4,
            m[run],
            uv=False,
        )
    s.tube(
        [(r * 1.01 * math.cos(t), h - 0.02 - 0.10 * math.sin(t), r * 1.01 + 0.004) for t in np.linspace(0, math.pi, 14)],
        0.0014,
        m["steel"],
        5,
    )
    return s.make()


def carton(m, w, h, d, open_=(1.9, 2.2, 1.6, 2.4), mat="card_box", tape=True, seed=0, inside=True):
    """Corrugated board: flaps that stayed where the hand left them."""
    s = Solid("carton")
    t = 0.004
    R = random.Random(seed)
    k = m[mat]
    bx, bz = w / 2, d / 2
    for sg, ax in ((1, "x"), (-1, "x"), (1, "z"), (-1, "z")):
        if ax == "x":
            s.box((sg * bx, h / 2, 0), (t, h, d), k)
        else:
            s.box((0, h / 2, sg * bz), (w, h, t), k)
    s.box((0, t / 2, 0), (w, t, d), k)
    if open_ is None:
        s.box((0, h, 0), (w + 0.001, t, d + 0.001), k, 0.0012)
        tape and s.box((0, h + 0.0024, 0), (w + 0.003, 0.0006, 0.05), m["tape"])
        tape and [s.box((e * (bx + 0.0024), h - 0.03, 0), (0.0006, 0.06, 0.05), m["tape"]) for e in (-1, 1)]
    else:
        l = d / 2
        for sg, a, ax in ((1, open_[0], "z"), (-1, open_[1], "z"), (1, open_[2], "x"), (-1, open_[3], "x")):
            q = l if ax == "z" else min(l, w / 2)
            n = 4
            bow = R.uniform(0.03, 0.12)

            def fn(u, v, sg=sg, a=a, ax=ax, q=q, bow=bow):
                e = q * v
                b = a + bow * v
                o, y = math.sin(b) * e, math.cos(b) * e
                return ((u - 0.5) * (w - 0.004), h + y, sg * (bz + o)) if ax == "z" else (sg * (bx + o), h + y, (u - 0.5) * (d - 0.004))

            s.sheet(fn, 1, n, k, uv=False)
            s.sheet(
                lambda u, v, f=fn, up=0.003 if (ax == "z") == (sg > 0) else -0.003: tuple(np.array(f(1 - u, v)) + (0, up, 0)),
                1,
                n,
                k,
                uv=False,
            )
    return s.make()


def tools_board(m):
    x0, y0, w, h = 0.28, 1.12, 1.66, 0.84
    z = BACK - 0.022
    s = Solid("tool_board")
    s.box((x0, y0 + h / 2, z + 0.008), (w, h, 0.016), m["ply"], 0.001)
    R = random.Random(9)
    for i in range(16):
        s.cyl((x0 - w / 2 + 0.05 + i * w / 16 * 1.0, y0 + h - 0.07 - 0.24 * (i % 3 == 1), z - 0.012), 0.0016, 0.03, m["steel"], 6, "z")
    s.box((x0 - 0.36, y0 + 0.045, z - 0.030), (0.50, 0.018, 0.06), m["wood_leg"], 0.002)
    s.box((x0 - 0.36, y0 + 0.07, z - 0.058), (0.50, 0.05, 0.006), m["wood_leg"], 0.001)
    s.make()["atlas"] = "room"
    w_ = z - 0.010

    def h_(name, x, y, rot, tris, pick=None, scale=1, off=0.0, base="centre", **k):
        return put(model(name, pick, tris, base=base, age=(0.45, 0.3), **k), (x, y, w_ - off), rot, scale, atlas="room")

    q = math.pi / 2
    h_("handsaw_wood", x0 + 0.42, y0 + 0.60, (q * 0, q, 0.10), 900, off=0.014)
    h_("rusted_hacksaw", x0 + 0.40, y0 + 0.34, (0, math.pi, -0.05), 1300, off=0.014)
    h_("cross_pein_hammer", x0 + 0.115, y0 + 0.44, (0, 0, 0.04), 800, off=0.012)
    h_("wooden_hammer_01", x0 - 0.015, y0 + 0.47, (0, math.pi, -0.05), 900, off=0.012)
    h_("adjustable_wrench", x0 - 0.15, y0 + 0.47, (0, 0, 0.03), 900, off=0.012)
    h_("pipe_wrench", x0 - 0.28, y0 + 0.46, (0, math.pi, 0.03), 1500, off=0.016)
    h_("pliers", x0 - 0.42, y0 + 0.42, (0, 0, math.pi + 0.08), 1100, off=0.010)
    h_("tongue_groove_pliers", x0 - 0.53, y0 + 0.43, (q, 0, math.pi), 900, off=0.010)
    h_("combination_wrench", x0 - 0.64, y0 + 0.44, (q, 0, 0.05), 700, off=0.010)
    h_("combination_wrench", x0 - 0.71, y0 + 0.47, (q, 0, -0.04), 700, scale=0.8, off=0.010)
    h_("trowel_01", x0 + 0.74, y0 + 0.42, (q, 0, 0.06), 900, off=0.03)
    for i, (n, p) in enumerate(
        (("flathead_screwdriver", None), ("screwdriver", None), ("flathead_screwdriver", None), ("screwdriver", None))
    ):
        put(
            model(n, p, 500, base="centre", age=(0.4, 0.3)),
            (x0 - 0.55 + i * 0.085, y0 + 0.10, z - 0.032),
            (math.pi, i * 1.3, 0.06 * (-1) ** i),
            0.9,
            atlas="room",
        )
    h_("vintage_hand_drill", x0 + 0.22, y0 + 0.34, (0, 0.5, 0.03), 1800, off=0.05)
    h_("measuring_tape_01", x0 - 0.20, y0 + 0.11, (0, 0.5, 0), 700, off=0.025)
    s = Solid("coil")
    [
        s.tube(
            [
                ((0.10 + 0.004 * k) * math.cos(t) + x0 + 0.56, y0 + 0.19 + (0.12 + 0.003 * k) * math.sin(t), w_ - 0.012 - 0.007 * (k % 3))
                for t in np.linspace(0, TAU, 28, endpoint=False)
            ],
            0.0036,
            m["cable_orange"],
            5,
            closed=True,
        )
        for k in range(5)
    ]
    s.make()["atlas"] = "room"


def left_side(m):
    """The shelves (+x): August in bottles, paint of rooms that changed colour, wine from an uncle."""
    R = random.Random(12)
    x = 1.86
    rack = model("worn_metal_rack", None, 1500, age=(0.5, 0.4))
    b = passata(m)
    b2 = passata(m, "sauce2")
    j = [vaso(m, *q) for q in (("peach", "lid_gold"), ("olive", "lid_green"), ("sauce", "lid_gold"), ("pickle", "lid_white"))]
    tins = [
        tin(m, *q) for q in (("tin_white", 0.085, 0.19), ("tin_blue", 0.085, 0.19), ("tin_green", 0.062, 0.13), ("tin_grey", 0.11, 0.24))
    ]
    for o in [b, b2, *j, *tins]:
        o.hide_render = True
        o["proto"] = 1

    def again(o, at, rot=0, scale=1):
        return put(o.data, at, (0, rot, 0), scale, name=o.name + "_", atlas="room")

    for zc, k in ((3.62, 0), (2.66, 1)):
        put(rack, (x, 0, zc), (0, math.pi / 2, 0), (1, 1, 0.72), atlas="room")
        ys = [y + 0.003 for y in levels(rack)]
        for sh, y in enumerate(ys):
            for row in range(3):
                for i in range(11):
                    px, pz = x - 0.145 + row * 0.083 + R.uniform(-0.006, 0.006), zc - 0.385 + i * 0.077 + R.uniform(-0.006, 0.006)
                    if (k, sh) in ((0, 1), (0, 2), (1, 2)) and R.random() < (0.93 if row else 0.8):
                        again(b if R.random() < 0.7 else b2, (px, y, pz), R.uniform(0, 6))
            if (k, sh) == (0, 3):
                [
                    again(
                        j[R.randrange(4)], (x - 0.13 + (i % 2) * 0.11 + R.uniform(-0.01, 0.01), y, zc - 0.38 + i * 0.058), R.uniform(0, 6)
                    )
                    for i in range(13)
                ]
            if (k, sh) == (1, 1):
                [
                    again(tins[q], (x + dx, y, zc + dz), a)
                    for q, dx, dz, a in (
                        (0, -0.09, -0.33, 1),
                        (1, -0.07, -0.12, 2.4),
                        (0, -0.10, 0.10, 4),
                        (2, -0.12, 0.27, 0),
                        (3, 0.02, 0.33, 5),
                        (0, 0.11, -0.25, 3),
                    )
                ]
                again(tins[1], (x - 0.02, y + 0.191, zc - 0.12), 5)
                again(tins[2], (x - 0.10, y + 0.191, zc + 0.10), 2)
            if (k, sh) == (1, 3):
                put(model("cardboard_box_01", None, 1200, age=(0.4, 0.5)), (x - 0.02, y, zc - 0.18), (0, 0.1, 0), 0.85, atlas="room")
                put(model("wicker_basket_01", None, 2000, age=(0.4, 0.5)), (x - 0.02, y, zc + 0.22), (0, 1.5, 0), 0.95, atlas="room")
            if (k, sh) == (0, 0):
                put(model("plastic_crate_02", None, 1500, age=(0.5, 0.4)), (x - 0.01, y, zc + 0.16), (0, 1.57, 0), 0.8, atlas="room")
                put(model("metal_jerrycan", None, 1500, age=(0.4, 0.4)), (x - 0.02, y, zc - 0.26), (0, 1.4, 0), 0.82, atlas="room")
            if (k, sh) == (1, 0):
                put(model("oil_tin", None, 900, age=(0.4, 0.4)), (x - 0.07, y, zc - 0.30), (0, 1.2, 0), atlas="room")
                put(model("can_rusted", None, 1100, age=(0.3, 0.3)), (x - 0.06, y, zc - 0.10), (0, 2, 0), atlas="room")
                put(model("small_oil_can_01", None, 1400, age=(0.3, 0.3)), (x - 0.05, y, zc + 0.12), (0, 0.7, 0), atlas="room")
                put(
                    model("cleaner_tin_01", None, 900, age=(0.3, 0.3), recolour=dict(tint="#c98a5a", Saturation=0.6)),
                    (x - 0.10, y, zc + 0.33),
                    (0, 4.2, 0),
                    atlas="room",
                )
    d = damigiana(m)
    d.matrix_world = pose((1.60, 0, 1.92), (0, 0.4, 0))
    d["atlas"] = "room"
    put(d.data, (1.80, 0, 1.48), (0, 1.9, 0), 0.86, name="demijohn", atlas="room")
    e = damigiana(m, False)
    e.matrix_world = pose((1.30, 0, 1.55), (0, 0, 0), 0.55)
    e["atlas"] = "room"
    put(
        model("old_tyre", None, 1500, base="centre", age=(0.4, 0.5)),
        (1.93, 0.295, 0.78),
        (
            0,
            math.pi / 2,
            0.2,
        )[:3],
        atlas="room",
    )
    put(model("old_tyre", None, 1500, base="centre", age=(0.4, 0.5)), (1.80, 0.29, 0.82), (0.0, math.pi / 2 + 0.12, 0.9), atlas="room")


def levels(me, least=0.05):
    """Heights of the shelves of a rack, read from the model itself."""
    h = {}
    for f in me.polygons:
        if f.normal.z > 0.9 and f.area > 0:
            k = round(f.center.z, 2)
            h[k] = h.get(k, 0) + f.area
    out = []
    for k in sorted(h):
        if h[k] > least:
            (out.append(k) if not out or k - out[-1] > 0.1 else out.__setitem__(-1, k))
    return out


def right_side(m):
    """The other wall (-x): a boy's bicycle, a ladder, the hose, whatever stands up by itself."""
    q = math.pi / 2
    bike = model(
        "bike", None, 7000, path=STORE / "interni-bici/model.glb", age=(0.45, 0.35), recolour=dict(Hue=0.52, Saturation=1.6, Value=0.62)
    )
    s = 0.0078
    put(bike, (-1.72, 0, 2.30), (0, q + math.pi, 0.0), s, name="bike", atlas="room")
    put(model("wooden_ladder_02", None, 1300, age=(0.5, 0.4)), (-1.86, 0, 3.86), (0, q, 0), (1, 1.12, 0.55), atlas="room")
    put(model("garden_hose_wall_mounted_01", None, 2400, base="centre", age=(0.35, 0.4)), (-1.965, 1.52, 3.05), (0, q, 0), atlas="room")
    put(model("plastic_broom", None, 1100, base="ground", age=(0.4, 0.3)), (-1.83, 0.02, 1.28), (0, q, 0), atlas="room")
    put(model("rusted_spade_01", None, 900, age=(0.4, 0.4)), (-1.98, 0.0, 1.02), (0, q, 0.0), atlas="room")
    put(model("small_lpg_tank", None, 1200, age=(0.5, 0.4)), (-1.78, 0, 0.62), (0, 0.8, 0), 0.9, atlas="room")
    put(
        model("rubber_boots", "rubber_boots_dirty_l|rubber_boots_dirt_r", 1500, age=(0.4, 0.4)), (-1.42, 0, 0.55), (0, 1.0, 0), atlas="room"
    )
    put(model("dirty_football", None, 1200, base="ground", age=(0.3, 0.2)), (-1.30, 0, 3.95), (0, 1, 0), atlas="room")
    put(model("tire_pump", None, 1000, age=(0.4, 0.4)), (-1.93, 0, 3.30), (0, 1.2, 0.0), atlas="room")
    put(
        model("cement_bag", None, 700, age=(0.5, 0.5), recolour=dict(Saturation=0.45, Value=0.8)),
        (-1.78, 0, 4.72),
        (0, 0.2, 0),
        atlas="room",
    )
    put(
        model("plastic_crate_01", None, 1900, age=(0.5, 0.4), recolour=dict(Hue=0.18, Saturation=0.8)),
        (-1.62, 0.17, 4.70),
        (0, 0.35, 0),
        atlas="room",
    )


def shelf(m):
    """A board on two brackets, over the screen, where small things go to be forgotten."""
    s = Solid("shelf")
    y, z = 1.475, BACK - 0.11
    s.box((-1.02, y, z), (1.16, 0.026, 0.20), m["wood_top"], 0.003)
    [
        s.box((x, y - 0.07, BACK - 0.006), (0.028, 0.16, 0.006), m["door_iron"], 0.001)
        or s.box((x, y - 0.018, z), (0.028, 0.006, 0.18), m["door_iron"], 0.001)
        or s.tube([(x, y - 0.13, BACK - 0.008), (x, y - 0.02, z - 0.06)], 0.005, m["door_iron"], 6)
        for x in (-0.56, -1.46)
    ]
    s.make()["atlas"] = "room"
    t = y + 0.013
    R = random.Random(8)
    put(model("boombox", None, 2000, age=(0.45, 0.5)), (-1.22, t, z + 0.01), (0, math.pi + 0.05, 0), 0.86, atlas="room")
    put(model("propane_torch", None, 1400, age=(0.4, 0.4)), (-0.80, t, z), (0, 2, 0), 0.95, atlas="room")
    for i, x in enumerate((-0.49, -0.575, -0.665)):  # jars of screws, one full, one almost
        g = Solid("screws")
        r = 0.037
        h = (0.052, 0.070, 0.034)[i]
        g.lathe([(0, 0.003), (r - 0.004, 0.002), (r, 0.006), (r, h), (r * 0.5, h + 0.004), (0, h + 0.002)], m["screws"], 16)
        g.lathe([(r + 0.001, h), (r + 0.001, 0.078), (r - 0.004, 0.088)], m["jar_glass"], 18, cap=False)
        g.lathe([(r - 0.003, 0.086), (r - 0.002, 0.103), (r - 0.004, 0.105), (0, 0.1045)], m[("lid_gold", "lid_white", "lid_green")[i]], 20)
        g.make((x, t, z - 0.02 + 0.02 * (i % 2)))["atlas"] = "room"


def on_bench(m):
    shelf(m)
    put(model("food_apple_01", None, 700, age=(0.1, 0.0)), (-0.34, TOP, 5.17), (0.1, 1, 0), 0.82, atlas="room")
    put(model("television_02", None, 1500, age=(0.45, 0.6)), (-1.78, 0, 5.12 - 0.02), (0, math.pi * 0.5 + 0.5, 0), 0.95, atlas="room")
    s = Solid("tape_roll")
    s.lathe(
        [
            (0.030, 0),
            (0.047, 0),
            (0.0475, 0.001),
            (0.0475, 0.018),
            (0.047, 0.019),
            (0.030, 0.019),
            (0.0295, 0.018),
            (0.0295, 0.001),
            (0.030, 0),
        ],
        m["insulating"],
        28,
    )
    s.make((-0.332, TOP, 4.978))["atlas"] = "room"
    s = Solid("syringe")
    s.cyl((0, 0.006, 0), 0.0055, 0.062, m["lid_white"], 12, "x")
    s.cyl((0.040, 0.006, 0), 0.0022, 0.016, m["resist"], 8, "x")
    s.cyl((-0.045, 0.006, 0), 0.0035, 0.034, m["resist"], 8, "x")
    s.cyl((-0.063, 0.006, 0), 0.0075, 0.002, m["resist"], 10, "x")
    s.box((-0.028, 0.006, 0), (0.003, 0.004, 0.022), m["lid_white"], 0.001)
    s.make((0.10, TOP, 4.625), (0, 0.5, 0))["atlas"] = "room"
    s = Solid("ties")
    Rr = random.Random(5)
    [
        s.tube(
            [
                (x + 0.0012 * i, 0.0012 + i * 0.0010, z_)
                for x, z_ in ((-0.06 + 0.012 * k, 0.004 * math.sin(k * 0.8 + i) + i * 0.003) for k in range(11))
            ],
            0.0011,
            m["nylon_ties"],
            4,
        )
        for i in range(7)
    ]
    s.make((-0.30, TOP, 4.885), (0, 0.3, 0))["atlas"] = "room"
    s = Solid("rag")
    s.sheet(
        lambda u, v: (
            (u - 0.5) * 0.27 + 0.03 * noise.noise(Vector((v * 3, 1, 5))),
            0.004 + 0.040 * abs(noise.noise(Vector((u * 3.1, v * 2.6, 3)))) + 0.014 * abs(noise.noise(Vector((u * 9, v * 8, 4)))),
            (v - 0.5) * 0.21 + 0.03 * noise.noise(Vector((u * 3, 2, 5))),
        ),
        30,
        24,
        m["rag"],
        up=True,
    )
    s.make((1.02, TOP + 0.001, 4.71), (0, 0.7, 0))["atlas"] = "room"
    put(
        model("spray_paint_bottles", None, 1300, age=(0.3, 0.3), recolour=dict(Saturation=0.8)),
        (-1.05, TOP, 5.20),
        (0, 0.3, 0),
        atlas="room",
    )
    put(model("small_plastic_torch", None, 1100, age=(0.4, 0.3)), (1.02, TOP + 0.027, 5.05), (0, 2.1, 0), atlas="room")
    put(model("screwdrivers_02", "02_a", 700, base="centre", age=(0.3, 0.2)), (0.03, TOP + 0.0135, 4.655), (0, 1.25, 0), atlas="room")
    put(model("screwdriver", None, 800, base="centre", age=(0.3, 0.2)), (-0.20, TOP + 0.0135, 4.70), (q90, 0, 1.2), atlas="room")
    s = Solid("dish")
    s.lathe(
        [(0, 0.0025), (0.052, 0.0025), (0.058, 0.006), (0.064, 0.018), (0.0665, 0.0185), (0.060, 0.003), (0.054, 0)][::-1], m["enamel"], 28
    )
    R = random.Random(3)
    for i in range(16):
        a, r = R.uniform(0, TAU), R.uniform(0, 0.042)
        s.cyl((r * math.cos(a), 0.0050, r * math.sin(a)), 0.0030, 0.0030, m["steel"] if i % 3 else m["brass"], 7)
    s.make((-0.06, TOP, 4.78))["atlas"] = "room"
    s = Solid("manual")
    s.sheet(
        lambda u, v: (
            (u - 0.5) * 0.30,
            0.0025 + 0.010 * math.exp(-(((u - 0.5) / 0.06) ** 2)) * 1 + 0.012 * abs(u - 0.5) ** 1.5,
            (v - 0.5) * 0.21,
        ),
        20,
        2,
        m["manual"],
        up=True,
    )
    s.make((-0.36, TOP + 0.001, 4.72), (0, math.pi + 0.22, 0))["atlas"] = "room"
    s = Solid("list")
    s.sheet(
        lambda u, v: ((u - 0.5) * 0.148, 0.0012 + 0.009 * max(0, v - 0.7) ** 1.5 * 6 + 0.004 * (u - 0.5) ** 2 * 4, (v - 0.5) * 0.21),
        6,
        10,
        m["todo"],
        up=True,
    )
    s.make((-0.62, TOP + 0.001, 4.665), (0, math.pi - 0.35, 0), sharp_=1.3)["atlas"] = "room"
    g = Solid("glass_of_water")
    g.lathe([(0, 0.004), (0.026, 0), (0.028, 0.003), (0.035, 0.095), (0.0335, 0.095), (0.027, 0.008), (0, 0.008)], m["glass_cup"], 24)
    g.make((0.985, TOP, 4.80))["atlas"] = "none"
    s = Solid("biscuits")
    [
        s.box(
            (R.uniform(-0.004, 0.004), 0.004 + i * 0.0072, 0),
            (0.062, 0.0066, 0.036),
            m["biscuit"],
            0.0015,
            rot=(0, R.uniform(-0.2, 0.2), 0),
        )
        for i in range(4)
    ]
    s.make((0.93, TOP + 0.001, 4.86), (0, 0.5, 0))["atlas"] = "room"


q90 = math.pi / 2


def boxes(m):
    """The boxes of the pieces: opened an hour ago."""
    for w, h, d, at, r, mat, op, sd in (
        (0.40, 0.30, 0.30, (0.72, 0, 4.30), 0.35, "card_box", (2.3, 1.9, 2.0, 2.6), 1),
        (0.56, 0.24, 0.52, (1.10, 0, 3.55 + 1.35), 0.1, "card_box", None, 2),
        (0.34, 0.09, 0.30, (1.12, 0.245, 4.86), 0.25, "box_red", None, 3),
        (0.36, 0.10, 0.26, (-0.62, 0, 4.36), -0.5, "box_dark", (2.7, 2.5, 2.2, 2.4), 4),
        (0.30, 0.32, 0.24, (-1.02, 0, 4.98), 0.1, "card_box", (1.2, 2.4, 2.0, 1.4), 5),
    ):
        o = carton(m, w, h, d, op, mat, mat == "card_box", sd)
        o.matrix_world = pose(at, (0, r, 0))
        o["atlas"] = "room"
    s = Solid("foam")
    [
        s.box((0.72 + a, 0.20 + b, 4.30 + c), (0.10, 0.08, 0.12), m["foam"], 0.01, rot=(0.3 * a * 9, 0.4, 0.5 * c * 9))
        for a, b, c in ((-0.10, 0.06, 0.02), (0.07, 0.08, -0.05), (0.02, 0.04, 0.08))
    ]
    s.make()["atlas"] = "room"
    s = Solid("bag_antistatic")
    s.sheet(
        lambda u, v: (
            (u - 0.5) * 0.34,
            0.002 + 0.003 * abs(noise.noise(Vector((u * 5, v * 4, 1)))) + 0.002 * abs(noise.noise(Vector((u * 14, v * 11, 2)))),
            (v - 0.5) * 0.28,
        ),
        22,
        18,
        m["antistatic"],
        uv=False,
        up=True,
    )
    s.make((0.40, TOP + 0.001, 4.75), (0, 0.12, 0))["atlas"] = "room"
    put(model("plastic_monobloc_chair_01", None, 1700, age=(0.5, 0.45)), (0.95, 0, 3.72), (0, math.pi + 0.75, 0), atlas="room")
    put(model("folding_wooden_stool", None, 1100, age=(0.4, 0.4)), (-0.42, 0, 3.92), (0, 0.4, 0), (0.8, 1.05, 0.8), atlas="room")


def wires(m):
    s = Solid("conduit")
    k = m["conduit"]
    y = 2.18
    s.tube(
        bend(
            [
                (-0.30, 1.02, BACK - 0.012),
                (-0.30, y, BACK - 0.012),
                (-W / 2 + 0.013, y, BACK - 0.012),
                (-W / 2 + 0.013, y, 1.0),
                (-W / 2 + 0.013, 1.25, 1.0),
            ],
            0.05,
            5,
        ),
        0.0095,
        k,
        8,
    )
    s.tube(
        bend([(-0.30, y, BACK - 0.012), (-0.30, H - 0.012, BACK - 0.012), (-0.30, H - 0.012, 4.35), (0.26, H - 0.012, 4.35)], 0.05, 5),
        0.0095,
        k,
        8,
    )
    for x, z in ((-0.30, BACK - 0.026),):
        s.box((x, 1.04, z), (0.12, 0.080, 0.05), m["switch"], 0.006)
        s.box((x, 1.04, z - 0.027), (0.095, 0.055, 0.004), m["switch"], 0.002)
        [
            s.cyl((x - 0.024 + (i // 3) * 0.048, 1.04 + (i % 3 - 1) * 0.0125, z - 0.0295), 0.0024, 0.001, m["resist"], 8, "z")
            for i in range(6)
        ]
    s.box((-W / 2 + 0.024, 1.22, 1.0), (0.045, 0.08, 0.08), m["switch"], 0.006)
    s.box((-W / 2 + 0.05, 1.22, 1.0), (0.008, 0.03, 0.02), m["switch"], 0.003, rot=(0, 0, 0.15))
    s.box((-0.30, y, BACK - 0.02), (0.08, 0.08, 0.04), k, 0.005)
    s.cyl((0.26, H - 0.018, 4.35), 0.045, 0.036, m["switch"], 20, bevel=0.004)
    s.make(sharp_=0.45)["atlas"] = "room"
    put(model("power_box_01", None, 1300, base="centre", age=(0.4, 0.4)), (-2.02, 1.62, 1.55), (0, q90, 0), 0.62, atlas="room")
    s = Solid("bulb_cord")
    s.tube(hang((0.26, H - 0.03, 4.35), (0.30, 2.13, 4.12), -0.0, 10), 0.0032, m["cord"], 6)
    s.cyl((0.30, 2.10, 4.12), 0.019, 0.055, m["bakelite"], 16, bevel=0.003, r2=0.017)
    s.cyl((0.30, 2.070, 4.12), 0.0145, 0.02, m["brass"], 14)
    s.make()["atlas"] = "room"
    s = Solid("bulb")
    s.lathe(
        [
            (0.0132, 0.010),
            (0.0145, -0.004),
            (0.022, -0.026),
            (0.0295, -0.046),
            (0.0305, -0.060),
            (0.0265, -0.077),
            (0.016, -0.0885),
            (0, -0.092),
        ][::-1],
        m["light_bulb"],
        24,
    )
    o = s.make((0.30, 2.055, 4.12))
    o["atlas"] = "none"
    return (0.30, 1.995, 4.12)


def desk_things(m, p):
    """Screen, keys and mouse on the right, with their tails."""
    a, scr = pc.monitor(p, 0.4765, 0.268)
    at, r = (-0.66, TOP, 5.10), (0, math.pi - 0.24, 0)
    o = a.make(at, r)
    o["atlas"] = "hero"
    o = scr.make(at, r)
    o.name = "screen"
    o["atlas"] = "none"
    k = pc.keyboard(p).make((-0.66, TOP, 4.80), (0, math.pi - 0.12, 0))
    k["atlas"] = "hero"
    ms = pc.mouse(p).make((-0.98, TOP, 4.80), (0, math.pi + 0.15, 0))
    ms["atlas"] = "hero"
    s = Solid("tails")
    c = p["wire"]
    s.tube(lay([(-0.69, 4.88), (-0.60, 4.95), (-0.43, 4.97), (-0.36, 5.06), (-0.34, 5.22), (-0.10, 5.28)], TOP, 6, 0.0022), 0.0022, c, 6)
    s.tube(lay([(-0.985, 4.745), (-1.02, 4.88), (-0.98, 5.0), (-0.93, 5.16), (-0.62, 5.27), (-0.2, 5.26)], TOP, 6, 0.0018), 0.0018, c, 6)
    s.tube(
        bend([(-0.70, TOP + 0.20, 5.175), (-0.69, TOP + 0.08, 5.26), (-0.55, TOP + 0.004, 5.28), (-0.2, TOP + 0.004, 5.24)], 0.06, 6),
        0.0032,
        c,
        6,
    )
    s.tube(
        bend([(-0.72, TOP + 0.20, 5.175), (-0.74, TOP + 0.10, 5.27), (-0.50, 1.0, BACK - 0.03), (-0.325, 1.05, BACK - 0.055)], 0.06, 6),
        0.0032,
        c,
        6,
    )
    s.tube(
        bend([(-0.05, TOP + 0.07, 5.26), (-0.12, TOP + 0.02, 5.31), (-0.22, 0.95, BACK - 0.03), (-0.276, 1.04, BACK - 0.055)], 0.05, 6),
        0.0036,
        c,
        6,
    )
    [s.cyl((x, 1.04 + 0.0, BACK - 0.068), 0.017, 0.034, m["bakelite"], 14, "z", 0.003) for x in (-0.324, -0.276)]
    s.make(sharp_=0.4)["atlas"] = "hero"


# the cooler lies on its side, the fan to the ceiling: it touches with its bracket and with the last fin, six degrees between the two. As yaw, pitch and roll of `pose`
LYING = (0.1103, -1.9208, 1.5708)
REST = {
    "part_board": ((0.475, TOP + 0.0125, 4.625), (-math.pi / 2, math.pi + 0.12, 0)),
    "part_cooler": ((0.205, TOP + 0.0420, 4.70), LYING),
    "part_memory": ((-0.085, TOP + 0.0045, 4.935), (-math.pi / 2, math.pi + 0.35, 0)),
    "part_disk": ((0.625, TOP + 0.0045, 4.905), (-math.pi / 2, math.pi - 0.35, 0)),
    "part_graphics": ((0.735, TOP + 0.0068, 4.70), (math.pi, 0.28, 0)),
    "part_power": ((0.86, TOP + 0.0445, 5.02), (0, math.pi - 0.45, 0)),
}
PC_AT, PC_ROT = (0.02, TOP, 5.10), (0, math.pi - 0.06, 0)


def build():
    m = matter()
    p = pc.assemble_matter()
    m.update({k: p[k] for k in ("steel", "resist", "rubber")})
    shell(m)
    dr = door(m)
    dr["atlas"] = "room"
    dr["node"] = 1
    bench(m)
    tools_board(m)
    left_side(m)
    right_side(m)
    on_bench(m)
    boxes(m)
    lamp = wires(m)
    desk_things(m, p)
    pcs = pc.machine(p, PC_AT, PC_ROT)
    side = Solid("side_panel")
    side.box((0, 0.239, 0), (0.46, 0.478, 0.004), p["coat"], 0.001, faces=None)
    side.box((0, 0.239, 0.004), (0.40, 0.42, 0.003), p["coat"], 0.0015)
    [side.cyl((0.222, y, 0.004), 0.004, 0.008, m["steel"], 10, "z") for y in (0.04, 0.438)]
    side.make((0.10, 0.001, 4.50), (0.17, math.pi + 0.08, 0.0))["atlas"] = "hero"
    for k, (at, r) in REST.items():
        empty("rest_" + k[5:], at, r)
    empty("cam_bench", (0.03, 1.55, 3.56), look=(0.01, 1.085, 4.98), fov=43)
    empty("cam_door", (0.35, 1.55, -3.4), look=(-0.02, 1.12, 3.4), fov=42)
    empty("stand_luca", (-0.62, 0, 3.30), (0, 0.35, 0))
    empty("sit_lulu", (0.42, TOP, 5.08), (0, math.pi - 0.1, 0))
    empty("soft_bench", (-0.10, TOP, 4.56))
    empty("soft_door", (0, 0, 0.8))
    return dict(bulb=lamp, pcs=pcs)


def matter():
    k = dict(dirt=0.5, dust=0.35)

    def glassy(n, c, r=0.10):
        return plain(n, c, r, dirt=0.25, dust=0.4, uneven=0.3)

    return dict(
        wall=lime("plaster", dirt=0.5, dust=0.0, reach=0.22),
        ceil=surface("ceiling", "grey_plaster_02", 2.2, tint="#b5ae9f", mix=0.7, gain=1.15, world=True, dirt=0.4, dust=0, reach=0.3),
        floor=slab("floor"),
        door_iron=plain("door_iron", "#55605a", 0.5, edge=dict(c="#6b4a34", metal=0.2, r=0.004), **k),
        door_paint=plain(
            "door_paint", "#6b776f", 0.46, edge=dict(c="#7a5238", metal=0.15, r=0.003), scratch=0.3, uneven=0.25, dirt=0.5, dust=0.2
        ),
        brass=plain("brass", "#a8854a", 0.3, 1.0, **k),
        wood_top=surface(
            "wood_top",
            "wood_table_worn",
            1.15,
            gain=2.1,
            sat=0.62,
            rough=1.0,
            bump=0.005,
            extra=used,
            edge=dict(c="#a98a62", r=0.004),
            dirt=0.6,
            dust=0.35,
        ),
        wood_leg=surface("wood_leg", "raw_wooden_floor_01", 1.1, gain=0.72, sat=0.7, bump=0.006, dirt=0.7, dust=0.4, stretch=(1, 1, 1)),
        ply=surface("ply", "plywood", 1.2, gain=1.1, sat=0.75, bump=0.002, dirt=0.5, dust=0.1),
        rust=plain("rust", "#5a3420", 0.8, 0.4, **k),
        sauce=glassy("sauce", "#7a1408"),
        sauce2=glassy("sauce_old", "#8f2409"),
        peach=glassy("peach", "#b8661a"),
        olive=glassy("olive", "#4d4a1c"),
        pickle=glassy("pickle", "#77773a"),
        glass_dark=glassy("bottle_neck", "#2a1408", 0.08),
        glass_green=plain("bottle_green", "#345838", 0.34, dirt=0.4, dust=0.6, uneven=0.5),
        cap_gold=plain("cap_gold", "#a88a4e", 0.34, 0.9, edge=dict(c="#6b4a34", metal=0.3, r=0.001), **k),
        lid_gold=plain("lid_gold", "#a5803c", 0.34, 0.9, **k),
        lid_green=plain("lid_green", "#3d5a35", 0.4, **k),
        lid_white=plain("lid_white", "#b9b5a8", 0.4, **k),
        cork=plain("cork", "#8f6a45", 0.85, **k),
        straw=surface("straw", "raw_wooden_floor_01", 0.5, gain=0.8, sat=0.9, bump=0.002, dirt=0.8, dust=0.5, reach=0.03),
        tin_white=plain("tin_white", "#b8b5aa", 0.4, scratch=0.5, edge=dict(c="#6b4a34", metal=0.3, r=0.002), **k),
        tin_blue=plain("tin_blue", "#33506b", 0.4, scratch=0.5, edge=dict(c="#6b4a34", metal=0.3, r=0.002), **k),
        tin_green=plain("tin_green", "#4a6a4a", 0.4, scratch=0.5, edge=dict(c="#6b4a34", metal=0.3, r=0.002), **k),
        tin_grey=plain("tin_grey", "#8b8d8c", 0.36, 0.85, scratch=0.5, **k),
        white_paint=plain("white_paint", "#c4bfb0", 0.5, dirt=0.2),
        card_box=surface("card_box", "plywood", 0.9, tint="#a17a50", mix=0.94, gain=1.0, rough=1.2, bump=0.0006, dirt=0.35, dust=0.25),
        box_red=plain("box_red", "#6d1613", 0.34, edge=dict(c="#b7a892", metal=0, r=0.002), **k),
        box_dark=plain("box_dark", "#1c2126", 0.36, edge=dict(c="#a89a86", metal=0, r=0.002), **k),
        tape=plain("tape", "#a88b5c", 0.22, dirt=0.2),
        foam=plain("foam", "#b9bab8", 0.8, grain=0.0006, grain_scale=500, dirt=0.3),
        antistatic=plain("antistatic", "#5b5a66", 0.2, 0.75, dirt=0.1, dust=0.1),
        enamel=plain("enamel", "#c2c1b8", 0.2, edge=dict(c="#1a1d2a", metal=0, r=0.002), **k),
        manual=picture("manual", pc.ART / "manual.png", 0.55, dirt=0.2, dust=0.05),
        todo=picture("todo", pc.ART / "todo.png", 0.7, dirt=0.15, dust=0.0),
        biscuit=plain("biscuit", "#a8743a", 0.8, grain=0.0008, grain_scale=300, dirt=0.2, dust=0),
        glass_cup=glass("glass_cup", "#dfe8e6", 0.16),
        cable_orange=plain("cable_orange", "#b4501c", 0.5, **k),
        conduit=plain("conduit", "#8f8f88", 0.5, **k),
        switch=plain("switch", "#b3ab95", 0.42, **k),
        cord=plain("cord", "#8a857a", 0.6, **k),
        bakelite=plain("bakelite", "#201a16", 0.3, **k),
        screws=surface("screws", "rusty_metal_02", 0.12, tint="#77736a", mix=0.8, gain=1.2, bump=0.004, metal=0.7, dirt=0.5, dust=0),
        jar_glass=plain("jar_glass", "#4d5650", 0.07, dirt=0.2, dust=0.4),
        insulating=plain("insulating", "#101113", 0.28, dust=0.2),
        nylon_ties=plain("nylon_ties", "#14151a", 0.4),
        rag=surface("rag", "denim_fabric", 0.5, tint="#8d8574", mix=0.7, bump=0.001, dirt=0.4, dust=0, uneven=0.5),
        light_bulb=glow("light_bulb", "#ffb45e", 60),
        acrylic=plain("acrylic", "#0c0d10", 0.06, dirt=0.1, dust=0.5),
    )
