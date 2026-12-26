"""Paints the upper half of the leaf sheet: real little branches, needle by needle, photographed square on without any light.
Blender -b --factory-startup -P sprays.py -- OUTDIR [samples]   ->  spray_c.png (albedo, cut-out), spray_n.png (normal xy, translucency)"""

import bpy, sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sheet import CELLS, SIZE

out = Path(sys.argv[sys.argv.index("--") + 1])
spp = int((sys.argv[sys.argv.index("--") + 2 :] or [48])[0])
rng = np.random.default_rng(5)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
P, F, COL, NRM, count = [], [], [], [], 0  # x right, y up, z towards the eye; colour with translucency in the fourth, normal


def put(p, f, col, thin, n):
    global count
    p = np.asarray(p, float)
    k = len(p)
    P.append(p)
    F.append(np.asarray(f) + count)
    c = np.broadcast_to(np.asarray(col, float), (k, 3))
    COL.append(np.c_[c, np.broadcast_to(thin, k)])
    NRM.append(np.broadcast_to(n, (k, 3)))
    count += k


class Cell:
    """Local units: 0 to 1 across the longer side, origin in the middle of the bottom edge."""

    def __init__(s, name):
        x0, y0, x1, y1 = CELLS[name]
        s.k = max(x1 - x0, y1 - y0)
        s.o = np.array([(x0 + x1) / 2, SIZE - y1, 0.0])
        s.w, s.h = (x1 - x0) / s.k, (y1 - y0) / s.k

    def __call__(s, p):
        return s.o + np.asarray(p) * s.k


def ribbon(cell, a, b, w0, w1, c0, c1, thin, n, bend=None):
    """Flat strips that face the eye. a, b: (m, 3)."""
    m = len(a)
    d = b - a
    q = unit(np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1))
    mid = (a + b) / 2 + (bend if bend is not None else 0)
    w0, w1 = np.broadcast_to(w0, m)[:, None], np.broadcast_to(w1, m)[:, None]
    v = np.stack([a - q * w0, a + q * w0, mid - q * w0, mid + q * w0, b - q * w1, b + q * w1], 1)
    c0, c1 = np.broadcast_to(c0, (m, 3)), np.broadcast_to(c1, (m, 3))
    c = np.stack([c0, c0, (c0 + c1) / 2, (c0 + c1) / 2, c1, c1], 1)
    sg = np.array([-1, 1, -1, 1, -1, 1])[None, :, None]
    N = unit(n[:, None] + q[:, None] * sg * 0.45)
    f = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]])[None] + np.arange(m)[:, None, None] * 6
    put(cell(v.reshape(-1, 3)), f.reshape(-1, 3), c.reshape(-1, 3), np.repeat(np.broadcast_to(thin, m), 6), N.reshape(-1, 3))


def wood(cell, pts, w0, w1, col=(0.105, 0.072, 0.05)):
    pts = np.asarray(pts, float)
    w = np.linspace(w0, w1, len(pts))
    c = np.array(col) * rng.uniform(0.8, 1.2, (len(pts) - 1, 1))
    ribbon(cell, pts[:-1], pts[1:], (w[:-1] + w[1:]) / 2, w[1:], c, c, 0.0, np.tile([0, 0, 1.0], (len(pts) - 1, 1)))


def arc(a, b, lift, n=8):
    t = np.linspace(0, 1, n)[:, None]
    a, b = np.array(a, float), np.array(b, float)
    return a + (b - a) * t + np.array(lift) * (t * (1 - t) * 4) * 0.5


OLD, NEW = np.array([0.036, 0.054, 0.024]), np.array([0.078, 0.104, 0.044])  # olive, and dark: a stone pine is never the green of a leaf


def brush(cell, tip, axis, n, L, body, spread=(0.35, 1.0), w=0.0021, dry=0.02):
    """The end of a shoot: needles in pairs all round the last centimetres, leaning forward, paler at the point."""
    axis = unit(np.array(axis, float))
    e = unit(np.cross(axis, [0.3, 0.2, 1.0]))
    g = np.cross(axis, e)
    s = rng.random(n) ** 0.8
    a = np.arange(n) * 2.399963
    tilt = rng.uniform(*spread, n) * (1.12 - 0.62 * s)
    d = axis * np.cos(tilt)[:, None] + (e * np.cos(a)[:, None] + g * np.sin(a)[:, None]) * np.sin(tilt)[:, None]
    base = np.array(tip) - axis * ((1 - s) * body)[:, None]
    l = L * rng.uniform(0.78, 1.12, n) * (0.82 + 0.18 * s)
    end = base + d * l[:, None]
    young = np.clip(0.15 + 0.75 * s * rng.random(n) + 0.1 * d[:, 1], 0, 1)[:, None]
    deep = np.clip(0.72 + d[:, 2] * 0.28, 0.4, 1)[:, None]
    c = (OLD + (NEW - OLD) * young) * rng.uniform(0.82, 1.18, (n, 1)) * deep
    c = np.where(rng.random((n, 1)) < dry, np.array([0.19, 0.12, 0.05]), c)
    ribbon(
        cell,
        base,
        end,
        w,
        w * 0.45,
        c * 0.62,
        c * 1.12,
        0.35 + 0.6 * rng.random(n) * (d[:, 2] * 0.5 + 0.5),
        unit(d * [0.9, 0.9, 0.5] + [0, 0, 0.75]),
        bend=np.stack([0 * l, l * 0.05, 0 * l], 1),
    )


def pine(name, tilt, seed):
    """The end of a bough: a spine, some fifteen shoots of every length on both sides of it, and on each a handful of small tufts. There is sky between one shoot and the next and none
    between the tufts of one: with few big tufts a whole picture was a hand with its fingers open, and from forty metres every pine had the leaves of a fig."""
    global rng
    rng = np.random.default_rng(seed)
    c = Cell(name)
    main = arc((0, -0.01, 0), (tilt * 0.16, 0.80, 0), (rng.normal(0, 0.08), 0, 0), 17)
    wood(c, main, 0.008, 0.003)
    tufts = []
    for i in range(17):
        q = 0.10 + 0.84 * (i + rng.uniform(-0.3, 0.3)) / 16
        s = main[int(np.clip(q * 16, 0, 16))]
        sg = 1 if i % 2 else -1
        a = sg * (1.25 - 0.85 * q) + rng.normal(0, 0.13) + tilt * 0.12
        l = (0.44 * np.sin(np.pi * min(1, 0.22 + q * 0.72)) ** 0.7 + 0.05) * rng.uniform(0.62, 1.12)
        e = s + np.array([np.sin(a) * l, np.cos(a) * l * 0.92, rng.uniform(-0.14, 0.14)])
        e[0] = np.clip(e[0], -0.44, 0.44)
        e[1] = min(e[1], 0.93)
        p = arc(s, e, (0, 0.10 * l / 0.4, 0), 9)
        wood(c, p, 0.0036, 0.002)
        n = max(3, int(l / 0.042))
        for j in range(n):
            t = 0.24 + 0.76 * (j + 1) / n
            b = p[int(np.clip(t * 8, 0, 8))]
            d = unit(p[min(8, int(t * 8) + 1)] - p[max(0, int(t * 8) - 2)])
            w = (1 if j % 2 else -1) * (0 if j == n - 1 else rng.uniform(0.5, 1.15))
            r = 0 if j == n - 1 else rng.uniform(0.018, 0.060)
            o = np.array([d[0] * np.cos(w) - d[1] * np.sin(w), d[0] * np.sin(w) + d[1] * np.cos(w), rng.normal(0, 0.3)])
            tufts.append((b + o * r, unit(o * 0.6 + d * 0.4 + [0, 0.45, 0]), b))
    for t, ax, b in sorted(tufts, key=lambda q: q[0][2]):
        wood(c, [b, t], 0.002, 0.0014)
        brush(c, t, ax, 46, 0.052 * rng.uniform(0.8, 1.2), 0.034, spread=(0.4, 1.45), w=0.00125)


def pine_top():
    """The same bough seen from the end of its shoots: stars of needles in loose families, the ones at the rim on their own."""
    global rng
    rng = np.random.default_rng(31)
    c = Cell("pine_top")
    o = np.array([0, 0.5, 0])
    pts = []
    for i in range(23):
        q = np.sqrt((i + 0.4) / 23) * 0.37
        a = i * 2.399963 + rng.normal(0, 0.25)
        m = o + [np.cos(a) * q, np.sin(a) * q, rng.uniform(-0.1, 0.1)]
        for j in range(int(rng.integers(5, 11))):
            r = 0.072 * np.sqrt(j / 7)
            b = j * 2.4 + i
            p = m + [np.cos(b) * r, np.sin(b) * r, rng.uniform(-0.03, 0.03)]
            np.hypot(*(p - o)[:2]) < 0.445 and pts.append((p, m))
    for p, m in sorted(pts, key=lambda p: p[0][2]):
        wood(c, arc(o + [0, 0, -0.2], m + [0, 0, -0.14], (rng.normal(0, 0.05), rng.normal(0, 0.05), 0), 6), 0.004, 0.002)
        wood(c, [m + [0, 0, -0.13], p + [0, 0, -0.04]], 0.002, 0.0014)
        out_ = (p - m) * [6, 6, 0] + (p - o) * [1.2, 1.2, 0] + [0, 0, 0.7]
        brush(c, p, out_ + rng.normal(0, 0.12, 3), 48, 0.054, 0.026, spread=(0.5, 1.5), w=0.00125)


def cypress(name, seed):
    """Flat plumes of scales that all point up, split again and again."""
    global rng
    rng = np.random.default_rng(seed)
    c = Cell(name)
    dark, pale = np.array([0.038, 0.060, 0.029]), np.array([0.092, 0.122, 0.053])

    def plume(p, d, L, lev, z):
        q = arc(p, p + d * L, (rng.normal(0, 0.1) * L, 0, 0), 7)
        w = [0.006, 0.0046, 0.0036][lev]
        t = np.linspace(0, 1, 7)
        col = dark + (pale - dark) * (t[:-1, None] * 0.6 + 0.15 * lev + rng.uniform(-0.1, 0.2))
        ribbon(
            c,
            q[:-1],
            q[1:],
            w,
            w * 0.8,
            col,
            col * 1.1,
            0.25 + 0.2 * lev,
            unit(np.tile([d[0] * 0.7, 0.25, 0.8], (6, 1)) + rng.normal(0, 0.2, (6, 3))),
        )
        if lev < 2:
            n = 13 if lev == 0 else 9
            for i in range(n):
                s = (i + 0.7) / n
                b = q[min(6, int(s * 6.99))]
                sg = 1 if i % 2 else -1
                a = sg * rng.uniform(0.32, 0.62)
                dd = unit(np.array([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a), 0]) + [0, 0.25, 0])
                plume(b + [0, 0, 0.01 * lev], dd, L * (0.46 - 0.22 * s) * rng.uniform(0.8, 1.2), lev + 1, z)

    for i in range(9):
        x = rng.uniform(-0.08, 0.08)
        a = x * 1.9 + rng.normal(0, 0.06)
        d = unit(np.array([np.sin(a), np.cos(a), 0]))
        plume(np.array([x * 0.7, rng.uniform(-0.02, 0.36), -0.1 + i * 0.025]), d, rng.uniform(0.36, 0.5), 0, i)


def blade(cell, base, d, L, W, face, col, back, thin, shape, vein=0.0, curl=0.12, n=7):
    """One real leaf: outline from `shape`, folded along the middle, veins a little paler."""
    d = unit(np.array(d, float))
    face = np.array(face, float)
    face = unit(face - d * face.dot(d))
    r = np.cross(d, face)
    t = np.linspace(0, 1, n)
    w = shape(t) * W
    mid = np.array(base) + d * (t * L)[:, None] - face * (curl * L * t * t)[:, None]
    l = mid - r * w[:, None] + face * (w * 0.28)[:, None]
    q = mid + r * w[:, None] + face * (w * 0.28)[:, None]
    v = np.concatenate([l, mid, q])
    f = []
    for i in range(n - 1):
        for a, b in ((0, n), (n, 2 * n)):
            f += [[a + i, b + i, b + i + 1], [a + i, b + i + 1, a + i + 1]]
    seen = face[2] > 0
    c = np.array(col if seen else back) * rng.uniform(0.78, 1.22)
    C = np.concatenate([np.tile(c, (n, 1)), np.tile(c * (1 + vein), (n, 1)), np.tile(c * 0.94, (n, 1))])
    N = face if seen else -face
    nn = np.concatenate([np.tile(unit(N - r * 0.3), (n, 1)), np.tile(N, (n, 1)), np.tile(unit(N + r * 0.3), (n, 1))])
    put(cell(v), f, C, thin, nn)


lance = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) ** 0.9
egg = lambda t: np.sin(np.pi * np.clip(t, 0.02, 1) ** 0.72) ** 0.75


def palm(cell, base, d, L, face, col, back, thin):
    """Plane leaf: five pointed lobes, cut a third of the way in."""
    d = unit(np.array(d, float))
    face = np.array(face, float)
    face = unit(face - d * face.dot(d))
    r = np.cross(d, face)
    A = np.array([-2.5, -1.95, -1.55, -1.15, -0.78, -0.42, 0, 0.42, 0.78, 1.15, 1.55, 1.95, 2.5])
    R = np.array([0.30, 0.52, 0.34, 0.80, 0.50, 0.62, 1.0, 0.62, 0.50, 0.80, 0.34, 0.52, 0.30]) * rng.uniform(0.92, 1.08, 13)
    o = np.array(base) + d * L * 0.3
    v = [np.array(base), o] + [
        o + (d * np.cos(a) + r * np.sin(a)) * L * 0.72 * q - face * L * 0.22 * q * q * abs(np.sin(a * 1.3)) for a, q in zip(A, R)
    ]
    seen = face[2] > 0
    c = np.array(col if seen else back) * rng.uniform(0.75, 1.25)
    C = np.array([c * 1.1, c * 1.25] + [c * (0.92 + 0.1 * (i % 2)) for i in range(13)])
    N = face if seen else -face
    nn = np.array([N, N] + [unit(N + (d * np.cos(a) + r * np.sin(a)) * 0.25) for a in A])
    put(cell(v), [[1, i, i + 1] for i in range(2, 14)] + [[0, 1, 2], [0, 14, 1]], C, thin, nn)


def leafy(name, kind, n, seed, col, back, L, W=0.3):
    global rng
    rng = np.random.default_rng(seed)
    c = Cell(name)
    hw = c.w / 2
    stems = [
        arc((0, -0.01, 0), (x, y, z), (x * 0.4, 0, 0), 9)
        for x, y, z in (
            (0, 0.8 * c.h, 0),
            (-0.27 * c.w / 0.5 * 0.5, 0.62 * c.h, -0.08),
            (0.28 * c.w / 0.5 * 0.5, 0.58 * c.h, 0.08),
            (-0.14 * c.w, 0.72 * c.h, 0.1),
            (0.15 * c.w, 0.75 * c.h, -0.1),
        )
    ]
    for s in stems:
        wood(c, s, 0.006, 0.0025, (0.10, 0.085, 0.05))
    items = []
    for i in range(n):
        s = stems[i % len(stems)]
        t = rng.uniform(0.22, 1)
        p = s[min(8, int(t * 8.99))]
        a = rng.normal(0, 0.95)
        d = np.array([np.sin(a), np.cos(a) * 0.75 - 0.12, rng.uniform(-0.7, 0.7)])
        items.append((p, d))
    for p, d in sorted(items, key=lambda q: q[0][2] + q[1][2]):
        l = L * rng.uniform(0.7, 1.15)
        room = hw - 0.02 - abs(p[0])
        d = unit(d)
        d[0] = np.clip(d[0], -room / l, room / l) if room > 0 else 0
        face = np.array([rng.normal(0, 0.45), 0.45, rng.uniform(0.25, 1.1) * (1 if rng.random() < 0.82 else -1)])
        deep = np.clip(0.8 + (p[2] + d[2] * l) * 1.6, 0.55, 1.05)
        args = (np.array(col) * deep, np.array(back) * deep, rng.uniform(0.45, 0.9))
        q = p + d * l * 0.12
        wood(c, [p, q], 0.002, 0.0016, (0.12, 0.14, 0.05))
        if kind == "palm":
            palm(c, q, d, l, face, *args)
        else:
            blade(c, q, d, l, l * W, face, args[0], args[1], args[2], egg, 0.25)


def oleander(name, petal, eye, seed):
    """Long leaves in threes up a straight stem, and a loose bunch of flowers on top."""
    global rng
    rng = np.random.default_rng(seed)
    c = Cell(name)
    for x, y, z in ((-0.1, 0.56, -0.12), (0.11, 0.52, -0.1), (0, 0.72, 0)):
        s = arc((x * 0.15, -0.01, z), (x, y, z), (x * 0.3, 0, 0), 12)
        wood(c, s, 0.006, 0.003, (0.11, 0.12, 0.06))
        for i in range(2, 12):
            for j in range(3):
                a = j * 2.09 + i * 1.05 + rng.normal(0, 0.2)
                d = np.array([np.cos(a) * 0.62, 0.62 + rng.normal(0, 0.1), np.sin(a) * 0.6])
                if s[i][1] + 0.16 > 0.585:
                    continue  # the lower part is also used alone, as a spray without flowers: nothing may cross the cut
                blade(
                    c,
                    s[i],
                    d,
                    0.2 * rng.uniform(0.75, 1.1),
                    0.021,
                    (rng.normal(0, 0.3), 0.3, 1 if rng.random() < 0.85 else -1),
                    (0.060, 0.100, 0.040),
                    (0.105, 0.135, 0.075),
                    0.5,
                    lance,
                    0.45,
                    0.08,
                )
    fl = [
        np.array(
            [
                np.cos(i * 2.4) * np.sqrt(i / 24) * 0.18,
                0.80 + np.sin(i * 2.4) * np.sqrt(i / 24) * 0.15,
                0.1 + 0.07 * (1 - i / 24) + rng.uniform(-0.04, 0.04),
            ]
        )
        for i in range(24)
    ]
    for p in fl:
        wood(c, arc((0, 0.68, 0.02), p, (0, -0.03, 0), 5), 0.0028, 0.0018, (0.13, 0.15, 0.07))
    for p in sorted(fl, key=lambda p: p[2]):
        if rng.random() < 0.3:  # still closed
            blade(c, p, (rng.normal(0, 0.4), 1, 0.1), 0.055, 0.011, (0, 0, 1), np.array(petal) * 0.8, petal, 0.7, lance, 0, 0)
            continue
        f = unit(np.array([p[0] * 2.4, (p[1] - 0.76) * 2.2, 0.8]) + rng.normal(0, 0.2, 3))
        e = unit(np.cross(f, [0, 1, 0.1]))
        g = np.cross(f, e)
        a0 = rng.uniform(0, 6)
        R = rng.uniform(0.034, 0.046)
        petal_ = np.array(petal) * rng.uniform(0.8, 1.04)
        for j in range(5):
            a = a0 + j * 1.2566
            d = e * np.cos(a) + g * np.sin(a) + f * 0.18
            blade(
                c,
                p,
                d,
                R,
                R * 0.47,
                f + (e * np.sin(a) - g * np.cos(a)) * 0.3,
                petal_,
                petal_ * 0.9,
                0.85,
                lambda t: np.sin(np.pi * np.clip(t, 0.06, 1) ** 1.35 * 0.93 + 0.08) ** 0.6,
                -0.12,
                -0.1,
                6,
            )
        k = 9
        a = np.linspace(0, 2 * np.pi, k + 1)[:-1]
        put(
            c(np.concatenate([[p + f * 0.012], p + f * 0.01 + (e * np.cos(a)[:, None] + g * np.sin(a)[:, None]) * R * 0.2])),
            [[0, i + 1, (i + 1) % k + 1] for i in range(k)],
            eye,
            0.4,
            f,
        )


pine("pine0", 0, 1)
pine("pine1", 0.5, 2)
pine("pine2", -0.5, 3)
pine_top()
cypress("cypress0", 4)
cypress("cypress1", 6)
leafy("plane", "palm", 190, 7, (0.072, 0.104, 0.036), (0.11, 0.135, 0.070), 0.135)
leafy("lemon", "egg", 95, 8, (0.050, 0.092, 0.024), (0.105, 0.14, 0.055), 0.2, 0.25)
for i in range(3):
    leafy(
        f"holm{i}", "egg", (74, 86, 86)[i], 21 + i, (0.030, 0.043, 0.020), (0.085, 0.092, 0.066), 0.115, 0.42
    )  # holm oak: leaves as long as a thumb, black-green above, felt underneath
oleander("pink", (0.66, 0.155, 0.24), (0.55, 0.08, 0.16), 9)
oleander("white", (0.74, 0.72, 0.66), (0.62, 0.60, 0.34), 10)
# lemon skin: a full swatch, pitted
c = Cell("lemon_skin")
g = 64
x, y = np.meshgrid(np.linspace(-0.5, 0.5, g), np.linspace(0, 1, g))
h = rng.normal(0, 1, (g, g))
col = np.array([0.68, 0.47, 0.045]) * (1 + 0.10 * np.clip(h, -2, 1))[..., None]
nn = unit(np.stack([np.gradient(h, axis=1) * 0.16, np.gradient(h, axis=0) * 0.16, np.ones((g, g))], -1))
i, j = np.meshgrid(np.arange(g - 1), np.arange(g - 1), indexing="ij")
q = (i * g + j).ravel()
f = np.concatenate([np.stack([q, q + 1, q + g + 1], 1), np.stack([q, q + g + 1, q + g], 1)])
k = count
put(c(np.stack([x, y, 0 * x], -1).reshape(-1, 3)), f, col.reshape(-1, 3), 0.3, [0, 0, 1.0])
NRM[-1] = nn.reshape(-1, 3)

# ------------------------------------------------ photograph
P, F, COL, NRM = np.concatenate(P), np.concatenate(F).astype("i4"), np.concatenate(COL), np.concatenate(NRM)
print("triangles", len(F))
s = bpy.context.scene
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
me = bpy.data.meshes.new("s")
me.vertices.add(len(P))
me.vertices.foreach_set("co", np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype("f4").ravel())
me.loops.add(F.size)
me.loops.foreach_set("vertex_index", F.ravel())
me.polygons.add(len(F))
me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype="i4"))
me.polygons.foreach_set("loop_total", np.full(len(F), 3, "i4"))
for n, a in (
    ("col", np.c_[COL[:, :3], np.ones(len(P))]),
    ("aux", np.c_[NRM[:, 0] * 0.5 + 0.5, NRM[:, 1] * 0.5 + 0.5, COL[:, 3], np.ones(len(P))]),
):
    me.color_attributes.new(n, "FLOAT_COLOR", "POINT").data.foreach_set("color", a.astype("f4").ravel())
me.update(calc_edges=True)
o = bpy.data.objects.new("s", me)
s.collection.objects.link(o)
m = bpy.data.materials.new("m")
m.use_nodes = True
t = m.node_tree
t.nodes.clear()
mo = t.nodes.new("ShaderNodeOutputMaterial")
em = t.nodes.new("ShaderNodeEmission")
a = t.nodes.new("ShaderNodeVertexColor")
t.links.new(a.outputs[0], em.inputs[0])
t.links.new(em.outputs[0], mo.inputs[0])
me.materials.append(m)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
s.collection.objects.link(cam)
s.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = SIZE
cam.data.clip_end = 5000
cam.location = (SIZE / 2, -2000, SIZE * 0.75)
cam.rotation_euler = (np.pi / 2, 0, 0)
s.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "METAL"
pr.get_devices()
[setattr(d, "use", d.type == "METAL") for d in pr.devices]
s.cycles.device = "GPU"
s.cycles.samples = spp
s.cycles.use_adaptive_sampling = False
s.cycles.use_denoising = False
s.cycles.max_bounces = 0
s.cycles.filter_width = 1.1
s.render.film_transparent = True
s.render.resolution_x, s.render.resolution_y = SIZE, SIZE // 2
s.view_settings.view_transform = "Raw"
s.render.image_settings.file_format = "OPEN_EXR"
s.render.image_settings.color_depth = "16"
for n in ("col", "aux"):
    a.layer_name = n
    s.render.filepath = str(out / f"spray_{n}.exr")
    bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(s.render.filepath)
    q = np.empty(SIZE * SIZE // 2 * 4, "f4")
    i.pixels.foreach_get(q)
    np.save(out / f"spray_{n}.npy", q.reshape(SIZE // 2, SIZE, 4)[::-1].astype("f2"))
