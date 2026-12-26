"""Turns place, normal and occlusion of every texel into colour, occlusion-roughness-metal and normals: what forty years on
a Roman pavement do to iron, wood and plastic. Everything depends on where a point is, so it can be tuned without the graphics card.
  tools/blender/street/uvrun.sh tools/blender/furniture/paint.py WORK        about half a minute on the processor"""

import json
import math
import sys
import time
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import drawings

WORK = sys.argv[1]
T0 = time.time()
info = json.load(open(f"{WORK}/info.json"))
MATS, NAMES, LODS, SIZE = info["mats"], info["names"], np.array(info["lods"]), info["size"]
Z = np.load(f"{WORK}/texels.npz")
mask = Z["mask"]
P, N, U, M, T, PPM = (Z[k] for k in "PNUMTK")
N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
n = len(P)
AO = np.load(f"{WORK}/ao.npy").astype("f4")
AO = gaussian_filter(AO, 0.7)[mask].clip(0, 1)
col = np.full((n, 3), 0.3, "f4")
rou = np.full(n, 0.6, "f4")
met = np.zeros(n, "f4")
H = np.zeros(n, "f4")
NRM = {}
A3 = lambda *c: np.array(c, "f4")
DUST, RUST, RUST2, SOOT, LIME, MOSS = (
    A3(0.27, 0.235, 0.19),
    A3(0.155, 0.060, 0.022),
    A3(0.30, 0.125, 0.040),
    A3(0.022, 0.020, 0.018),
    A3(0.50, 0.48, 0.43),
    A3(0.045, 0.060, 0.018),
)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hash3(i, seed):
    k = (i[..., 0] * 73856093) ^ (i[..., 1] * 19349663) ^ (i[..., 2] * 83492791) ^ (seed * 2654435)
    k = (k ^ (k >> 13)) * 1274126177 & 0x7FFFFFFF
    return ((k ^ (k >> 16)) & 0xFFFF).astype("f4") / 65535


def noise(Q, seed=0):
    i = np.floor(Q).astype(np.int64)
    t = (Q - i).astype("f4")
    t = t * t * (3 - 2 * t)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                r = r + (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2]) * hash3(
                    i + np.array([dx, dy, dz]), seed
                )
    return r


def fbm(p, f, k=3, seed=0):
    f = np.asarray(f, float)
    return sum(noise(p * f * 2.03**j, seed + j) * 0.5**j for j in range(k)) / sum(0.5**j for j in range(k))


def ridge(p, f, seed=0):
    """Thin lines: 1 on the line, 0 away from it."""
    return 1 - np.abs(2 * noise(p * np.asarray(f, float), seed) - 1)


class Part:
    """The texels of some materials, with everything one needs to dirty them."""

    def __init__(s, *mats, of=None):
        ok = np.isin(M, [MATS.index(m) for m in mats if m in MATS])
        if of:
            ok &= np.isin(T, [i for i, x in enumerate(NAMES) if x in of])
        s.i = np.flatnonzero(ok)
        s.p = P[s.i]
        s.n = N[s.i]
        s.ao = AO[s.i]
        s.u = U[s.i]
        s.up = s.n[:, 1].clip(0, 1)
        s.y = s.p[:, 1]
        s.cav = 1 - s.ao
        s.q = s.p + T[s.i, None] // 2 * np.array([7.3, 0, 3.1])  # every piece gets its own stains
        s.col = np.zeros((len(s.i), 3), "f4")
        s.r = np.full(len(s.i), 0.6, "f4")
        s.m = np.zeros(len(s.i), "f4")
        s.h = np.zeros(len(s.i), "f4")
        s.big = fbm(s.q, 3.1, 3, 1)
        s.mid = fbm(s.q, 19, 3, 5)
        s.fine = fbm(s.q, 130, 2, 9)
        s.run = fbm(s.q, (42, 1.3, 42), 3, 13)  # run: stains that go down with the rain

    def base(s, c, r, m=0.0, vary=0.18):
        s.col[:] = np.array(c, "f4") * (1 + vary * (2 * s.mid - 1) + vary * (2 * s.big - 1))[:, None]
        s.r[:] = r + 0.10 * (s.mid - 0.5)
        s.m[:] = m
        return s

    def lay(s, c, k, r=None, m=0.0, h=0.0):
        """A coat of something: colour c where k is 1."""
        k = np.clip(k, 0, 1)
        s.col += (np.asarray(c, "f4") - s.col) * k[:, None]
        s.h += h * k
        if r is not None:
            s.r += (r - s.r) * k
        s.m += (m - s.m) * k
        return s

    def soil(s, dust=0.35, low=0.5, soot=0.5, y0=0.0):
        """Dust on what looks up, splashes near the ground, black in the corners, a dark line where it meets the pavement."""
        up = step(0.35, 0.95, s.up)
        s.lay(DUST, dust * up * (0.35 + 1.0 * s.mid), 0.92).lay(
            DUST * 0.62, low * step(0.42, 0.03, s.y - y0) * (0.25 + 1.1 * s.mid) * (0.5 + s.big * 0.8), 0.92
        ).lay(SOOT, soot * step(0.35, 0.9, s.cav) * (0.4 + 0.8 * s.mid), 0.85)
        s.lay(SOOT * 1.4, 0.75 * step(0.030, 0.0, s.y - y0 + 0.02 * (s.mid - 0.5)), 0.8)
        return s

    def rust(s, k, streak=0.5):
        """k: where the paint gave up. Under it the rain writes long brown lines."""
        a = step(0.42, 0.62, s.mid * 0.55 + s.fine * 0.2 + k * 0.55 - 0.12)
        s.lay(RUST * (0.6 + 0.9 * s.fine)[:, None], a, 0.93, 0, -0.00025).lay(RUST2, a * step(0.55, 0.8, s.fine) * 0.55, 0.95)
        s.lay(RUST2 * 0.75, streak * step(0.50, 0.78, s.run) * np.clip(k, 0, 1) * 0.8, 0.8)
        return s

    def chips(s, under, k=0.5, size=26, seed=30):
        """Flakes missing from the last coat: small, in families, mostly low down and on whatever sticks out."""
        fam = step(0.46, 0.74, fbm(s.q, 4.6, 2, seed + 3)) + 0.5 * step(0.35, 0.0, s.y)
        f = 0.62 * fbm(s.q, size * 2.4, 3, seed) + 0.38 * fbm(s.q, size * 0.8, 2, seed + 7) + 0.05 * (s.fine - 0.5)
        t = 0.770 - 0.10 * k - 0.125 * np.clip(fam, 0, 1.3)
        a = step(t, t + 0.018, f)
        s.lay(under, a, 0.75, 0, -0.0003)
        return s

    def done(s):
        i = s.i
        col[i], rou[i], met[i], H[i] = s.col, s.r, s.m, s.h
        return s


# ------------------------------------------------------------------ what people add
def on_post(s, ang, y, w, h, turn=0.0, cx=0.0, cz=0.0, r=None):
    """Coordinates (0..1, 0..1) of a rectangle wrapped around a post, and whether a point is inside it."""
    x, z = s.p[:, 0] - cx, s.p[:, 2] - cz
    r = np.hypot(x, z) if r is None else r
    d = (np.arctan2(x, z) - ang + math.pi) % (2 * math.pi) - math.pi
    a = d * r
    b = s.y - y
    c, q = math.cos(turn), math.sin(turn)
    u, v = (a * c + b * q) / w + 0.5, (b * c - a * q) / h + 0.5
    return u, v, (u > 0) & (u < 1) & (v > 0) & (v < 1)


def look(im, u, v):
    a = im if im.ndim == 3 else im[..., None]
    h, w = a.shape[:2]
    c = [np.clip((1 - v) * h - 0.5, 0, h - 1), np.clip(u * w - 0.5, 0, w - 1)]
    r = np.stack([map_coordinates(a[..., k], c, order=1) for k in range(a.shape[2])], 1)
    return r if im.ndim == 3 else r[:, 0]


lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def glue(s, u, v, inside, picture, shape=None, seed=0, wear=0.45, fade=0.45):
    """Paper on iron: torn along noisy lines down to its white back, faded by the sun, curled at the edge."""
    i = np.flatnonzero(inside)
    if not len(i):
        return
    q = np.stack([u[i] * 3, v[i] * 3, 0 * u[i] + seed], 1)
    f = fbm(q, 1.0, 4, seed)
    edge = np.minimum.reduce([u[i], 1 - u[i], v[i], 1 - v[i]])
    keep = step(wear - 0.02, wear + 0.015, f + edge * 0.5)
    ply = step(wear + 0.055, wear + 0.075, f + edge * 0.5)
    if shape is not None:
        keep = keep * look(shape, u[i], v[i])
    c = lin(look(picture, u[i], v[i])) * 0.80
    g = c.mean(1, keepdims=True)
    c = (c * (1 - fade * 0.6) + g * fade * 0.6) * (1 - fade * 0.25) + 0.10 * fade
    c = np.where(ply[:, None] > 0.5, c, 0.50 + 0.1 * (f[:, None] - 0.5))
    c = c * (0.62 + 0.45 * s.mid[i])[:, None]
    s.col[i] += (c - s.col[i]) * keep[:, None]
    s.r[i] += (0.82 - s.r[i]) * keep
    s.m[i] *= 1 - keep
    s.h[i] += keep * (0.00022 + 0.0001 * ply)


def spray(s, u, v, inside, tag, c, k=0.9):
    i = np.flatnonzero(inside)
    a = look(tag, u[i], v[i]) * k * (0.75 + 0.5 * s.fine[i]).clip(0, 1)
    s.col[i] += (np.asarray(c, "f4") - s.col[i]) * a[:, None]
    s.r[i] += (0.5 - s.r[i]) * a
    s.m[i] *= 1 - a


def post(s, seed, count, y0, y1, cx=0.0, cz=0.0, scale=1.0):
    """A post at the height of the hands collects stickers, leaflets and names."""
    r = np.random.default_rng(seed)
    for k in range(count):
        a, y, t = r.uniform(-math.pi, math.pi), r.uniform(y0, y1), r.normal(0, 0.10)
        kind = r.random()
        if kind < 0.55:
            im, sh = drawings.sticker(seed * 31 + k)
            w = r.uniform(0.05, 0.09) * scale
            glue(s, *on_post(s, a, y, w, w, t * 2, cx, cz), im, sh, seed + k, r.uniform(0.22, 0.44), r.uniform(0.2, 0.9))
        elif kind < 0.82:
            im = drawings.leaflet(int(r.integers(0, 6)))
            w = r.uniform(0.10, 0.15) * scale
            glue(
                s,
                *on_post(s, a, y, w, w * r.choice([0.7, 1.41]), t, cx, cz),
                im,
                None,
                seed + k,
                r.uniform(0.36, 0.52),
                r.uniform(0.3, 0.9),
            )
        else:
            spray(
                s,
                *on_post(s, a, y, 0.30 * scale, 0.15 * scale, t, cx, cz),
                drawings.scrawl(seed * 7 + k),
                [(0.02, 0.02, 0.025), (0.55, 0.56, 0.58), (0.03, 0.06, 0.22)][int(r.integers(0, 3))],
            )


R0 = lambda s: np.hypot(s.p[:, 0], s.p[:, 2])
ANG = lambda s: np.arctan2(s.p[:, 0], s.p[:, 2])
hz = lambda s: s.p * [1, 1, 1]
hammer = lambda s, k=1.0: (
    k * (0.00055 * (fbm(s.q, 95, 2, 71) - 0.5) + 0.00030 * (fbm(s.q, 310, 2, 73) - 0.5))
)  # sand casting under thick paint

# ------------------------------------------------------------------ zinc: the suburban lamp, signs, arms of the container
s = Part("zinc", "zinc_low", "zinc_worn", "steel", "alu")
s.base((0.185, 0.190, 0.195), 0.60, 0.25, 0.10)
sp = noise(s.q * [120, 45, 120], 3)
s.col *= (0.88 + 0.24 * sp)[:, None]
s.r += 0.10 * (sp - 0.5)
s.lay(A3(0.29, 0.29, 0.285), 0.35 * step(0.55, 0.75, fbm(s.q, (16, 5, 16), 3, 22)), 0.8).lay(
    A3(0.075, 0.072, 0.068), 0.55 * step(0.50, 0.74, s.run) * (0.5 + s.big), 0.7
)
s.h += 0.0001 * (s.fine - 0.5)
s.rust(0.75 * step(0.35, 0.0, s.y) + 0.45 * step(0.4, 0.9, s.cav) + 0.10, 0.7).soil(0.35, 0.55, 0.5)
w = np.isin(M[s.i], [MATS.index("zinc_worn")])
s.lay(A3(0.42, 0.41, 0.40), w * 0.5 * step(0.5, 0.7, s.mid), 0.32, 0.8)
k = np.isin(T[s.i], [i for i, x in enumerate(NAMES) if x == "lamp"]) & (M[s.i] == MATS.index("zinc_low"))
L = Part("zinc_low", of=("lamp",))
L.col, L.r, L.m, L.h = s.col[k], s.r[k], s.m[k], s.h[k]
pee = step(0.62, 0.10, L.y + 0.18 * L.big) * step(0.42, 0.66, fbm(L.q, (30, 2.2, 30), 3, 77))
L.lay(SOOT * 1.6, 0.7 * pee, 0.6)
post(L, 5, 13, 0.75, 1.95)
spray(L, *on_post(L, 0.3, 1.42, 0.30, 0.16, 0.05), drawings.scrawl(3), (0.02, 0.02, 0.03))
L.lay(DUST * 0.7, 0.22 * step(0.4, 0.7, L.run) * step(2.1, 1.2, L.y), 0.85)
s.col[k], s.r[k], s.m[k], s.h[k] = L.col, L.r, L.m, L.h
s.done()
s = Part("head")
s.base((0.20, 0.205, 0.205), 0.62, 0, 0.08).chips((0.28, 0.28, 0.27), 0.3).soil(0.75, 0, 0.6).lay(
    SOOT * 2, 0.5 * step(0.48, 0.75, s.run) * (s.n[:, 1] < 0.5), 0.8
).lay((0.62, 0.61, 0.56), step(0.70, 0.72, fbm(s.q, 24, 3, 44)) * step(0.5, 0.9, s.up), 0.85).done()

# ------------------------------------------------------------------ wood of the wire pole
s = Part("wood", "wood_low")
g = np.stack([ANG(s) * 0.12, s.y, 0 * s.y], 1)
warp = np.stack([0.010 * (fbm(g, (6, 1.1, 1), 2, 2) - 0.5), 0 * s.y, 0 * s.y], 1)
g = g + warp
grain = fbm(g, (170, 3.2, 1), 3, 4)
crack = step(0.90, 0.985, ridge(g, (26, 0.55, 1), 8)) * step(0.42, 0.6, fbm(g, (9, 0.9, 1), 2, 6))
crack2 = step(0.88, 0.97, ridge(g, (85, 1.7, 1), 18)) * step(0.45, 0.62, fbm(g, (14, 1.3, 1), 2, 16))
s.base((0.118, 0.092, 0.070), 0.86, 0, 0.16)
s.col *= (0.62 + 0.76 * grain)[:, None]
s.lay((0.165, 0.155, 0.140), 0.55 * step(0.45, 0.72, fbm(g, (22, 0.8, 1), 3, 7)) * step(0.8, 3.2, s.y), 0.88).lay(
    (0.055, 0.040, 0.028), 0.55 * step(1.3, 0.1, s.y + 0.5 * (s.run - 0.5)), 0.7
).lay(MOSS * 1.6, 0.32 * step(0.52, 0.75, s.big) * step(-0.2, 0.8, s.n[:, 2] * -1) * step(4.5, 1, s.y), 0.9)
s.h += 0.0011 * (grain - 0.5) - 0.0042 * crack - 0.0016 * crack2
s.lay((0.018, 0.013, 0.010), 0.92 * crack + 0.7 * crack2, 0.95)
knot = lambda a, y, r: np.hypot(((ANG(s) - a + math.pi) % (2 * math.pi) - math.pi) * 0.115, (s.y - y) * 0.6) / r
for i, (a, y, r) in enumerate(
    ((0.4, 1.62, 0.020), (-1.6, 2.5, 0.024), (2.2, 3.4, 0.022), (0.1, 4.3, 0.026), (-0.9, 5.6, 0.02), (1.5, 1.05, 0.018), (0.9, 6.6, 0.02))
):
    d = knot(a, y, r)
    s.lay((0.050, 0.034, 0.022), 0.85 * step(1.05, 0.55, d), 0.8)
    s.h -= 0.0016 * np.exp(-((d - 1) ** 2) * 6)
r = np.random.default_rng(4)
for i in range(26):  # staples and nails of forty years of lost cats and evictions
    a, y = r.uniform(-1.6, 1.6), r.uniform(1.05, 2.1)
    d = np.hypot(((ANG(s) - a + math.pi) % (2 * math.pi) - math.pi) * 0.13, s.y - y)
    s.lay((0.30, 0.29, 0.28) if i % 3 else RUST, step(0.0045, 0.0030, d), 0.5)
    below = (s.y < y) & (s.y > y - 0.10)
    s.lay(
        RUST * 0.7,
        0.55 * below * step(0.006, 0.002, np.abs(((ANG(s) - a + math.pi) % (2 * math.pi) - math.pi) * 0.13)) * (1 - (y - s.y) / 0.10),
        0.8,
    )
low = s.y < 2.4
glue(s, *on_post(s, 0.15, 1.62, 0.150, 0.212, 0.04), drawings.leaflet(1), None, 9, 0.30, 0.55)
glue(s, *on_post(s, -0.95, 1.50, 0.15, 0.21, -0.06), drawings.leaflet(3), None, 3, 0.47, 0.8)
glue(s, *on_post(s, 1.15, 1.75, 0.21, 0.15, 0.02), drawings.leaflet(0), None, 5, 0.46, 0.7)
s.soil(0.2, 0.5, 0.25).done()

# ------------------------------------------------------------------ cast iron with many coats of paint
s = Part("cast", "cast_body")
ff = step(-0.6, 0.5, s.n[:, 2])
s.base((0.128, 0.134, 0.142), 0.50, 0, 0.07)
s.h += hammer(s, 1.25)
s.chips((0.060, 0.062, 0.066), -0.25, 34).lay((0.20, 0.205, 0.21), 0.35 * step(0.55, 0.75, s.big), 0.55)
wet = s.y - 0.062
edge = wet + 0.10 * (s.mid - 0.5) + 0.16 * (fbm(s.q, (13, 5, 13), 2, 61) - 0.5)
front = 0.10 + 0.20 * ff
grow = step(front + 0.10, front - 0.08, edge + 0.16 * (s.run - 0.5))
s.lay((0.052, 0.050, 0.046), 0.80 * grow * (0.45 + 0.55 * ff), 0.55, 0, 0.0002)
s.lay(
    RUST2 * (0.14 + 0.55 * s.fine * s.mid * 1.6)[:, None],
    0.85 * grow * (0.12 + 0.75 * step(-0.1, 0.9, s.n[:, 2])) * step(0.46, 0.72, fbm(s.q, (30, 9, 30), 3, 66)),
    0.55,
    0,
    0.0004,
)
s.lay(MOSS * (0.45 + 0.9 * s.fine)[:, None], 0.85 * grow * step(0.42, 0.66, fbm(s.q, 17, 3, 68)) * (1.1 - 0.5 * ff), 0.8, 0, 0.0014)
s.lay(LIME * 0.75, 0.42 * step(0.52, 0.85, 0.6 * s.run + 0.4 * s.mid) * step(0.75, 0.25, wet) * (0.3 + 0.7 * ff), 0.75).lay(
    (0.30, 0.30, 0.29), 0.30 * step(0.60, 0.82, s.run) * step(0.3, 0.9, wet), 0.7
).rust(0.40 * step(0.45, 0.9, s.cav) + 0.05, 0.35).soil(0.40, 0.1, 0.55, 0.062)
spray(s, *on_post(s, -1.15, 0.56, 0.26, 0.15, 0.15, 0, -0.16), drawings.scrawl(12), (0.02, 0.035, 0.30), 0.8)
s.r -= 0.10 * step(front + 0.1, front - 0.1, edge)
s.done()
s = Part("spout")
s.base((0.115, 0.085, 0.062), 0.42, 0.35, 0.2).rust(0.45, 0.5).lay((0.30, 0.23, 0.14), 0.45 * step(0.5, 0.75, s.mid), 0.28, 0.9).lay(
    LIME, 0.6 * step(0.03, 0.0, s.y - (0.062 + 0.545)) * s.fine, 0.6
).done()
s = Part("iron", "iron_flute", "iron_leaf")
s.base((0.034, 0.035, 0.037), 0.50, 0, 0.10)
a = ANG(s)
fl = M[s.i] == MATS.index("iron_flute")
le = M[s.i] == MATS.index("iron_leaf")
s.h += hammer(s, 0.9) + fl * -0.0042 * np.abs(np.sin(8 * a)) ** 1.4 * step(0.80, 0.84, s.y) * np.where(
    s.y < 1.45, step(1.38, 1.34, s.y), step(1.52, 1.56, s.y) * step(3.35, 3.31, s.y)
)
vein = np.abs(np.sin(24 * a + 6 * (s.y - 0.2) * np.sign(np.sin(8 * a))))
s.h += le * 0.0022 * vein
s.lay(SOOT * 0.8, 0.5 * le * (1 - vein) + 0.45 * fl * np.abs(np.sin(8 * a)) ** 3, 0.8).chips((0.075, 0.068, 0.058), 0.1, 30).rust(
    0.62 * step(0.40, 0.85, s.cav) + 0.34 * step(0.16, 0.02, s.y) + 0.04, 0.5
).soil(0.55, 0.55, 0.3)
s.lay(LIME * 0.9, step(0.71, 0.73, fbm(s.q, 26, 3, 47)) * step(0.45, 0.8, s.up) * (s.y > 4.5), 0.85)
post(s, 21, 7, 0.95, 1.36)
s.lay(DUST * 0.55, 0.20 * step(0.45, 0.75, s.run), 0.85).done()
s = Part("iron_post")
s.base((0.040, 0.041, 0.043), 0.48, 0, 0.10)
s.h += hammer(s, 0.8)
s.chips((0.115, 0.112, 0.105), 0.32, 44).rust(
    0.75 * step(0.16, 0.01, s.y) + 0.5 * step(0.45, 0.9, s.cav) + 0.26 * np.exp(-(((s.y - 0.37) / 0.05) ** 2)) + 0.05, 0.6
)
scr = (
    step(0.80, 0.93, noise(s.q * [55, 420, 55] + [0, 0, 5], 31))
    * np.exp(-(((s.y - 0.40) / 0.10) ** 2))
    * step(0.2, 0.8, np.sin(ANG(s) - 0.6))
)
s.lay((0.42, 0.41, 0.39), 0.8 * scr, 0.4, 0.4).lay(
    (0.45, 0.05, 0.035),
    0.55 * step(0.6, 0.7, fbm(s.q, (30, 160, 30), 2, 33)) * np.exp(-(((s.y - 0.335) / 0.022) ** 2)) * step(0.0, 0.6, np.sin(ANG(s) - 1.0)),
    0.5,
)
im, sh = drawings.sticker(77)
glue(s, *on_post(s, -0.3, 0.53, 0.055, 0.055, 0.2), im, sh, 4, 0.30, 0.5)
s.lay(DUST * 0.7, 0.34 * step(0.35, 0.0, s.y) * (0.4 + s.mid), 0.9).lay((0.10, 0.10, 0.10), 0.25 * step(0.7, 0.95, s.up), 0.42).soil(
    0.45, 0.4, 0.3
).done()
s = Part("bin", "bin_rib")
s.base((0.046, 0.047, 0.046), 0.56, 0, 0.10)
a = ANG(s)
rib = M[s.i] == MATS.index("bin_rib")
w = np.abs(((a * 30 / math.pi) % 1) - 0.5) * 2
s.h += hammer(s, 0.6) + rib * 0.0030 * step(0.35, 0.60, w) * step(0.085, 0.10, s.y) * step(0.685, 0.67, s.y)
s.lay(SOOT, 0.5 * rib * step(0.5, 0.25, w), 0.8).chips((0.10, 0.098, 0.09), 0.12, 30).rust(
    0.5 * step(0.10, 0.0, s.y) + 0.5 * step(0.5, 0.9, s.cav), 0.4
)
ONE = lambda u, v, i: (u, v, i & rib)
spray(s, *ONE(*on_post(s, 0.55, 0.36, 0.42, 0.22, 0.12)), drawings.scrawl(31), (0.42, 0.46, 0.46))
spray(s, *ONE(*on_post(s, -0.9, 0.50, 0.30, 0.15, -0.1)), drawings.scrawl(9), (0.40, 0.10, 0.26), 0.8)
post(s, 8, 6, 0.2, 0.62)
s.lay(LIME * 0.8, 0.5 * step(0.58, 0.8, s.run) * step(0.74, 0.6, s.y) * step(0.45, 0.7, s.y), 0.7).lay(
    DUST * 0.7, 0.35 * step(0.55, 0.85, s.up) * s.mid * 1.6, 0.9
).soil(0.45, 0.6, 0.4).done()
s = Part("iron_blue")
s.base((0.062, 0.080, 0.088), 0.62, 0, 0.14)
s.h += hammer(s, 0.6)
s.lay((0.20, 0.225, 0.23), 0.42 * step(0.50, 0.75, s.mid), 0.8).chips((0.045, 0.050, 0.048), 0.3, 60).rust(
    0.55 * step(0.45, 0.85, s.cav) + 0.10, 0.5
).soil(0.55, 0, 0.5).done()
s = Part("brass")
s.base((0.150, 0.098, 0.045), 0.48, 0.55, 0.22)
s.lay((0.050, 0.038, 0.024), 0.75 * step(0.40, 0.66, s.mid) + 0.5 * step(0.5, 0.9, s.cav), 0.62, 0.15).lay(
    (0.36, 0.245, 0.10), 0.40 * step(0.62, 0.80, s.fine) * step(0.35, 0.65, s.big), 0.30, 0.9
).lay((0.11, 0.19, 0.155), 0.40 * step(0.62, 0.8, fbm(s.q, 40, 3, 52)) * step(0.3, 0.8, s.cav), 0.8).lay(
    LIME * 0.8, 0.8 * step(0.70, 0.73, fbm(s.q, 34, 3, 48)) * step(0.5, 0.9, s.up), 0.85
).soil(0.5, 0, 0.4).done()
s = Part("brass_old")
s.base((0.17, 0.125, 0.062), 0.5, 0.5, 0.2).lay((0.06, 0.05, 0.035), 0.6 * step(0.4, 0.7, s.mid), 0.6).soil(0.4, 0, 0.5).done()
s = Part("rust")
s.base(RUST * 1.1, 0.92, 0, 0.3)
s.lay(RUST2, 0.6 * step(0.45, 0.7, s.fine), 0.95).lay((0.06, 0.04, 0.03), 0.5 * step(0.5, 0.8, s.mid), 0.8)
s.h += 0.0004 * (s.fine - 0.5)
s.soil(0.2, 0.2, 0.4).done()
s = Part("grate")
s.base((0.075, 0.060, 0.048), 0.45, 0.35, 0.2).rust(0.10, 0.1).lay(SOOT * 2, 0.5 * step(0.4, 0.7, s.mid), 0.5).lay(
    MOSS, 0.4 * step(0.5, 0.7, s.mid), 0.7
).done()
s = Part("black_in")
s.base((0.008, 0.007, 0.006), 0.5).done()

# ------------------------------------------------------------------ painted steel of the campus and of the crossing
s = Part("green")
s.base((0.016, 0.042, 0.030), 0.46, 0, 0.10)
s.h += 0.00012 * (fbm(s.q, 180, 2, 3) - 0.5)
s.lay((0.045, 0.085, 0.066), 0.35 * step(0.5, 0.75, s.big), 0.6).chips((0.085, 0.080, 0.070), 0.12, 34).rust(
    0.70 * step(0.14, 0.0, s.y) + 0.55 * step(0.5, 0.9, s.cav), 0.55
).lay(DUST * 0.6, 0.25 * step(0.5, 0.78, s.run), 0.85).soil(0.55, 0.55, 0.4)
s.lay(LIME, 0.9 * step(0.70, 0.72, fbm(s.q, 26, 3, 49)) * step(0.5, 0.9, s.up) * (s.y > 2.5), 0.85)
post(s, 33, 10, 0.8, 1.9)
s.done()
s = Part("signal")
s.base((0.020, 0.032, 0.028), 0.52, 0, 0.08).lay((0.075, 0.085, 0.078), 0.50 * step(0.2, 0.95, s.up) * (0.4 + s.big), 0.75).lay(
    DUST * 0.55, 0.30 * step(0.48, 0.75, s.run), 0.85
).soil(0.6, 0, 0.5)
im, sh = drawings.sticker(5)
i = (s.p[:, 0] > 0.11) & (s.y < 2.2) & (s.n[:, 0] > 0.9)
glue(
    s,
    (s.p[:, 2] + 0.03) / 0.07 + 0.5,
    (s.y - 2.07) / 0.07 + 0.5,
    i & (np.abs(s.p[:, 2] + 0.03) < 0.035) & (np.abs(s.y - 2.07) < 0.035),
    im,
    sh,
    2,
    0.3,
    0.5,
)
s.done()
s = Part("box_yellow")
s.base((0.52, 0.30, 0.025), 0.5, 0, 0.08).chips((0.12, 0.11, 0.09), 0.15).lay((0.55, 0.42, 0.16), 0.4 * step(0.4, 0.8, s.big), 0.7).soil(
    0.4, 0, 0.6
).done()
s = Part("box_grey", "plate", "pipe")
s.base((0.30, 0.30, 0.285), 0.66, 0, 0.08).lay((0.16, 0.155, 0.145), 0.55 * step(0.46, 0.75, s.run), 0.8).rust(
    0.4 * step(0.5, 0.9, s.cav), 0.5
).soil(0.5, 0.5, 0.5).done()
s = Part("plate")
s.base((0.42, 0.34, 0.06), 0.6).lay(SOOT, 0.7 * (np.abs(s.p[:, 1] - 2.05) < 0.028) * (np.abs(s.p[:, 0] + 0.02) < 0.02), 0.7).rust(
    0.35, 0.5
).done()
s = Part("black")
s.base((0.020, 0.020, 0.021), 0.62, 0, 0.15).soil(0.45, 0.4, 0.2).done()
s = Part("china")
s.base((0.56, 0.54, 0.49), 0.22, 0, 0.06).lay((0.16, 0.13, 0.10), 0.55 * step(0.35, 0.8, s.cav) + 0.35 * step(0.5, 0.8, s.run), 0.5).done()
s = Part("enamel")
s.base((0.62, 0.60, 0.54), 0.3).soil(0.2, 0, 0.4).done()
s = Part("mortar")
s.base((0.23, 0.22, 0.20), 0.92, 0, 0.2)
s.h += 0.0018 * (fbm(s.q, 60, 3, 3) - 0.5)
s.lay(SOOT * 2, 0.5 * step(0.4, 0.7, s.mid), 0.9).lay(MOSS, 0.4 * step(0.55, 0.7, s.big), 0.9).soil(0.1, 0.3, 0.5).done()

# ------------------------------------------------------------------ stone of the fountain
s = Part("stone")
x, z = s.p[:, 0], s.p[:, 2]
d = np.hypot(x, z - 0.152)
s.base((0.215, 0.205, 0.185), 0.82, 0, 0.20)
pit = step(0.66, 0.80, fbm(s.q, 75, 2, 81))
s.h += 0.0028 * (fbm(s.q, 22, 3, 80) - 0.5) - 0.0012 * pit
s.col *= (0.80 + 0.4 * s.fine)[:, None]
s.lay(SOOT * 2.4, 0.55 * pit, 0.9)
damp = step(0.52, 0.22, d + 0.20 * (s.big - 0.5) + 0.10 * (s.mid - 0.5))
s.lay((0.052, 0.046, 0.038), 0.82 * damp, 0.24).lay(
    RUST2 * 0.40, 0.60 * step(0.27, 0.10, d + 0.12 * (s.mid - 0.5)) * step(0.38, 0.68, fbm(s.q, 16, 3, 82)), 0.30
).lay((0.20, 0.14, 0.07), 0.5 * step(0.42, 0.30, np.abs(d - 0.30) * 3 + 0.3 * s.mid), 0.5).lay(
    MOSS * 0.9, 0.62 * step(0.46, 0.80, fbm(s.q, 30, 4, 84)) * step(0.55, 0.15, np.abs(d - 0.30) * 2.6 + 0.1), 0.8, 0, 0.0010
).lay(LIME * 0.75, 0.55 * step(0.55, 0.72, fbm(s.q, 9, 3, 86)) * step(0.40, 0.60, d), 0.85)
s.lay(SOOT * 1.8, 0.6 * step(0.025, 0.0, s.y), 0.9).soil(0, 0, 0.5).done()

# ------------------------------------------------------------------ the container: neutral plastic, the colour comes later
s = Part("shell")
x, y, z = s.p.T
s.base((0.55, 0.55, 0.55), 0.56, 0, 0.05)
s.h += 0.00016 * (s.fine - 0.5)
fr = s.n[:, 2] > 0.5
rect = lambda x0, x1, y0, y1, b=0.012: np.minimum(step(x0 - b, x0, x) * step(x1 + b, x1, x), step(y0 - b, y0, y) * step(y1 + b, y1, y))
tubf = y < 1.05
s.h += (
    -0.006
    * tubf
    * (rect(-0.70, 0.70, 0.485, 0.690) + rect(-0.70, 0.70, 0.765, 1.005) + 0.7 * rect(-0.70, 0.70, 0.285, 0.42))
    * (np.abs(s.n[:, 2]) > 0.5)
)
rx = np.abs(((x + 0.9) % 0.15) - 0.075)
s.h += 0.004 * step(0.018, 0.010, rx) * (~tubf) * step(1.24, 1.26, y) * step(1.52, 1.48, y) * (np.abs(s.n[:, 0]) < 0.5) * (np.abs(x) > 0.62)
s.lay(
    (0.72, 0.72, 0.72), 0.45 * step(0.4, 0.95, s.up) * (0.3 + s.big) + 0.22 * step(0.5, 0.8, s.big), 0.72
)  # plastic goes milky in the sun
for j, (fx, fy, th) in enumerate(((26, 330, 0.80), (240, 14, 0.84), (9, 260, 0.82), (160, 30, 0.85))):
    q = np.stack([x + 0.3 * j * y, y + 0.2 * x * (j % 2), z], 1)
    s.lay(
        (0.84, 0.84, 0.84),
        0.55 * step(th, th + 0.09, noise(q * [fx, fy, 30], 90 + j)) * step(0.45, 0.66, fbm(s.q, 4.0, 2, 95 + j)),
        0.7,
        0,
        -0.0002,
    )
s.lay((0.16, 0.15, 0.13), 0.78 * step(0.42, 0.74, s.run) * (0.45 + s.big) * (0.6 + 0.6 * step(1.3, 1.0, y)), 0.72).lay(
    (0.24, 0.225, 0.19), 0.42 * step(0.42, 0.72, fbm(s.q, (5, 2.2, 5), 4, 101)), 0.78
).lay((0.10, 0.09, 0.075), 0.70 * step(0.40, 0.16, y + 0.10 * (s.mid - 0.5)) * (0.45 + 0.7 * s.mid), 0.85).lay(
    (0.13, 0.12, 0.10), 0.5 * step(0.03, 0.0, np.abs(y - 1.10)) * s.mid * 1.5, 0.8
).lay((0.09, 0.08, 0.07), 0.75 * step(0.35, 0.85, s.cav), 0.85)
drip = lambda cx, w, y0, y1: step(w, w * 0.5, np.abs(x - cx + 0.012 * (s.mid - 0.5))) * step(y0, y0 + 0.04, y) * step(y1 + 0.02, y1, y) * fr
s.lay(
    (0.07, 0.06, 0.045),
    0.75 * (drip(0.18, 0.035, 0.30, 1.08) + drip(-0.33, 0.02, 0.55, 1.09) + drip(0.27, 0.014, 0.20, 1.08)) * (0.5 + s.fine),
    0.35,
)
i = fr & (y < 1.05)
[
    spray(s, (x - cx) / w + 0.5, (y - cy) / h_ + 0.5, i & (np.abs(x - cx) < w / 2) & (np.abs(y - cy) < h_ / 2), drawings.scrawl(k), c, 0.92)
    for cx, cy, w, h_, k, c in ((-0.18, 0.60, 0.78, 0.36, 17, (0.022, 0.022, 0.024)), (0.30, 0.92, 0.46, 0.20, 23, (0.03, 0.03, 0.035)))
]
bk = s.n[:, 2] < -0.5
spray(
    s,
    (0.1 - x) / 1.2 + 0.5,
    (y - 0.68) / 0.55 + 0.5,
    bk & (np.abs(x - 0.1) < 0.6) & (np.abs(y - 0.68) < 0.27),
    drawings.scrawl(50),
    (0.03, 0.03, 0.035),
)
sd = (np.abs(s.n[:, 0]) > 0.7) & (y < 1.05)
spray(
    s,
    (z + 0.02) / 0.75 + 0.5,
    (y - 0.62) / 0.36 + 0.5,
    sd & (np.abs(z + 0.02) < 0.37) & (np.abs(y - 0.62) < 0.18),
    drawings.scrawl(61),
    (0.02, 0.02, 0.03),
)
s.soil(0.25, 0, 0.3).done()
s = Part("wheel")
s.base((0.035, 0.034, 0.033), 0.8, 0, 0.2).soil(0.3, 0.7, 0.3).done()
for i in range(6):  # leaflets: their own coordinates start from the middle of the sheet
    s = Part(f"paper_{i}")
    f = drawings.leaflet(i)
    w = 0.16 if i in (0, 3) else 0.13
    u, v = s.u[:, 0] / w + 0.5, s.u[:, 1] / (w * 0.72) + 0.5
    c = lin(look(f, u.clip(0, 1), v.clip(0, 1))) * 0.80
    g = c.mean(1, keepdims=True)
    c = c * 0.62 + g * 0.38 + 0.02
    peel = step(0.62, 0.65, fbm(np.stack([s.u[:, 0], s.u[:, 1], 0 * u + i], 1), 26, 3, 7 + i))
    s.col[:] = c * (0.55 + 0.55 * s.mid)[:, None]
    s.r[:] = 0.8
    s.lay((0.52, 0.50, 0.45), peel * 0.9, 0.9, 0, -0.0001).lay((0.20, 0.17, 0.13), 0.45 * step(0.5, 0.75, s.run), 0.85)
    s.h += 0.0005 * ridge(s.q, 38, 6 + i) ** 6 + 0.0003 * (s.mid - 0.5)
    s.done()
for m, sg in (("chevron_l", 1), ("chevron_r", -1)):
    s = Part(m)
    a = ((s.u[:, 0] * sg + s.u[:, 1]) / 0.115) % 1
    s.base((0.66, 0.65, 0.61), 0.45).lay((0.40, 0.030, 0.025), step(0.0, 0.03, a) * step(0.53, 0.50, a), 0.42).lay(
        (0.50, 0.26, 0.20), 0.35 * step(0.5, 0.8, s.big), 0.6
    ).chips((0.30, 0.29, 0.27), 0.22, 30).lay((0.16, 0.14, 0.11), 0.5 * step(0.45, 0.75, s.run) + 0.4 * step(0.6, 0.8, s.mid), 0.8).done()
s = Part("label")
x, y = s.u.T
s.base((0.60, 0.60, 0.57), 0.5).lay((0.05, 0.11, 0.30), step(0.0745, 0.073, np.hypot(x, y - 0.045)), 0.5).lay(
    (0.45, 0.03, 0.03),
    step(0.0745, 0.073, np.hypot(x, y - 0.045))
    * np.maximum(step(0.056, 0.058, np.hypot(x, y - 0.045)), step(0.011, 0.0095, np.abs(x + y - 0.045) * 0.707)),
    0.5,
).lay(
    (0.05, 0.05, 0.055),
    step(-0.05, -0.052, y) * step(-0.13, -0.128, y) * (noise(np.stack([x * 190, y * 75, 0 * x], 1), 5) > 0.55) * (np.abs(x) < 0.08),
    0.6,
).chips((0.36, 0.35, 0.33), 0.20, 34).lay((0.22, 0.19, 0.15), 0.5 * step(0.45, 0.75, s.run), 0.8).done()

# ------------------------------------------------------------------ signs
s = Part("sign_blue")
x, y = s.p[:, 0] - 0.020 * s.y, s.y - 2.16
d = np.hypot(x, y)
ring = np.maximum(step(0.158, 0.160, d) * step(0.199, 0.197, d), step(0.0165, 0.0150, np.abs(x + y) * 0.707) * (d < 0.165))
s.base((0.030, 0.085, 0.25), 0.42, 0, 0.06).lay((0.40, 0.035, 0.032), ring, 0.42).lay((0.62, 0.61, 0.58), step(0.197, 0.199, d), 0.45)
s.lay(s.col * 0.55 + 0.13, 0.55 * step(0.35, 0.8, s.big), 0.6)
im, sh = drawings.sticker(12)
glue(s, (x + 0.09) / 0.075 + 0.5, (y + 0.08) / 0.075 + 0.5, (np.abs(x + 0.09) < 0.037) & (np.abs(y + 0.08) < 0.037), im, sh, 6, 0.28, 0.5)
im, sh = drawings.sticker(18)
glue(s, (x - 0.05) / 0.06 + 0.5, (y + 0.125) / 0.06 + 0.5, (np.abs(x - 0.05) < 0.03) & (np.abs(y + 0.125) < 0.03), im, sh, 8, 0.36, 0.7)
s.lay((0.16, 0.14, 0.11), 0.42 * step(0.52, 0.8, s.run), 0.7).lay(
    RUST, step(0.71, 0.74, fbm(s.q, 45, 3, 57)) * step(0.17, 0.2, d), 0.9
).done()
s = Part("sign_white")
x, y = s.p[:, 0] - 0.036, s.y - 1.80
s.base((0.62, 0.61, 0.58), 0.45, 0, 0.05)
f = s.n[:, 2] > 0.5
bar_ = (np.abs(y) < 0.006) & (np.abs(x) < 0.07)
tip = (np.abs(y) < (0.088 - np.abs(x)) * 0.8) & (np.abs(x) > 0.062)
s.lay((0.02, 0.02, 0.022), (f & (bar_ | tip)).astype("f4"), 0.45).chips((0.33, 0.31, 0.28), 0.15, 40).lay(
    RUST2 * 0.7, 0.5 * step(0.5, 0.8, s.run), 0.8
).lay((0.16, 0.14, 0.11), 0.35 * s.mid, 0.7).done()

# ------------------------------------------------------------------ plastic, poplar, fruit, bags, cloth
s = Part("plastic_white")
s.base((0.60, 0.585, 0.53), 0.50, 0, 0.05)
s.h += 0.00010 * (s.fine - 0.5)
s.lay((0.42, 0.37, 0.27), 0.55 * step(0.45, 0.8, s.big), 0.55).lay(
    (0.17, 0.150, 0.115),
    0.60 * step(0.25, 0.75, s.cav) * (0.4 + s.mid) + 0.55 * step(0.16, 0.0, s.y) * s.mid * 1.4 + 0.30 * step(0.60, 0.85, s.run),
    0.8,
).lay((0.23, 0.21, 0.17), 0.40 * step(0.80, 0.94, noise(s.q * [260, 60, 40], 6)) * step(0.45, 0.7, s.mid), 0.7).soil(
    0.28, 0.25, 0.35
).done()
s = Part("poplar", "poplar_end")
o = 40 * np.stack([np.floor(s.y / 0.049), 0 * s.y, np.sign(s.p[:, 2])], 1)
lg = np.abs(s.n[:, 0]) > 0.7
q = np.where(lg[:, None], s.p[:, [2, 1, 0]], s.p)
g = fbm(q + o, (5, 150, 150), 3, 3)
s.base((0.40, 0.285, 0.165), 0.78, 0, 0.12)
s.col *= (0.70 + 0.6 * g)[:, None]
s.h += 0.0007 * (g - 0.5)
s.lay((0.24, 0.20, 0.15), 0.5 * step(0.45, 0.75, s.big), 0.85).lay(
    (0.11, 0.075, 0.045), 0.8 * step(0.75, 0.8, noise(q * [34, 60, 60] + o, 9)) * step(0.5, 0.7, s.mid), 0.8
)
lab = (s.n[:, 0] > 0.8) & (np.abs(s.p[:, 2]) < 0.07)
s.lay((0.10, 0.20, 0.10), 0.55 * lab * step(0.4, 0.55, fbm(q, (120, 60, 60), 2, 2)), 0.7).lay(
    SOOT * 2, 0.6 * step(0.4, 0.9, s.cav), 0.85
).soil(0.15, 0.35, 0.3).done()
s = Part("orange")
s.base((0.60, 0.205, 0.022), 0.42, 0, 0.10)
s.h -= 0.0007 * step(0.62, 0.74, noise(s.q * 420, 5))
s.lay((0.62, 0.33, 0.05), 0.35 * step(0.5, 0.8, s.big), 0.45).lay((0.12, 0.09, 0.03), 0.4 * step(0.3, 0.9, s.cav), 0.6).done()
s = Part("bag")
cr = ridge(s.q, (34, 11, 34), 3) ** 5 + 0.6 * ridge(s.q + 0.02 * s.mid[:, None], (75, 30, 75), 8) ** 5
s.base((0.40, 0.40, 0.385), 0.34, 0, 0.08)
s.h += 0.0016 * cr
s.lay((0.10, 0.09, 0.07), 0.55 * step(0.35, 0.8, s.cav) + 0.25 * step(0.6, 0.8, s.mid), 0.5).done()
s = Part("bag_black")
a = np.arctan2(s.p[:, 0], s.p[:, 2])
top = step(0.10, 0.46, s.y)
w = 0.5 * s.mid + 0.35 * s.big
ray = np.stack([np.sin(a) * 1.5, 0.9 * s.y, np.cos(a) * 1.5], 1) + 0.05 * (s.mid - 0.5)[:, None]
cr = (
    (0.35 + 1.0 * top) * ridge(ray, (3.4, 1.6, 3.4), 3) ** 4
    + (0.3 + 0.8 * top) * ridge(ray, (7.5, 3, 7.5), 8) ** 5
    + 0.8 * (1 - top) * ridge(s.p + 0.03 * w[:, None], (12, 15, 12), 12) ** 6
    + 0.25 * ridge(s.p + 0.03 * w[:, None], (38, 38, 38), 14) ** 5
)
s.base((0.016, 0.016, 0.018), 0.40, 0, 0.1)
s.r += 0.16 * (s.big - 0.5)
s.h += 0.0062 * cr
s.lay(DUST * 0.7, 0.22 * step(0.4, 0.95, s.up) * s.mid + 0.35 * step(0.08, 0.0, s.y), 0.7).done()
s = Part("sheet", "sheet_far")
s.base((0.120, 0.138, 0.160), 0.60, 0, 0.07)
hem = np.minimum(s.u[:, 1], s.u[:, 1].max() - s.u[:, 1])
s.h += (
    0.0016 * np.sin(s.u[:, 0] * 300 + 3 * s.mid) * step(0.11, 0.02, hem)
)  # nylon shines a little; the elastic in the hem gathers it in small pleats
wv = np.sin(s.u[:, 0] * 2400) * np.sin(s.u[:, 1] * 2400)
s.h += 0.00004 * wv
seam = np.minimum.reduce([np.abs(s.u[:, 0] - x) for x in (0.62, 1.34)])
s.lay((0.085, 0.098, 0.115), 0.7 * step(0.007, 0.004, seam), 0.7, 0, 0.0006).lay(
    (0.060, 0.068, 0.080), 0.85 * step(0.040, 0.034, hem), 0.75, 0, 0.0010
).lay((0.27, 0.285, 0.30), 0.45 * step(0.3, 0.95, s.up) * (0.4 + s.big), 0.74).lay(
    (0.10, 0.095, 0.085), 0.50 * step(0.50, 0.78, s.run) + 0.6 * step(0.36, 0.15, s.y) * s.mid * 1.5, 0.85
)
s.lay((0.62, 0.61, 0.57), 0.9 * step(0.725, 0.74, fbm(s.q, 21, 3, 59)) * step(0.5, 0.85, s.up), 0.85).soil(0.40, 0.2, 0.45).done()
print("PAINT", round(time.time() - T0, 1), "s")

# ------------------------------------------------------------------ from height to normals, in the axes of the atlas
idx = distance_transform_edt(~mask, return_distances=False, return_indices=True).astype("i4")
full = lambda v: (lambda a: (a.__setitem__(mask, v), a[idx[0], idx[1]])[1])(np.zeros(mask.shape + v.shape[1:], "f4"))
h = full(H * PPM)
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
n3 = np.stack([-gx, -gy, np.ones_like(gx)], -1)
# the cover: folds that the light mesh lost, taken from the full cloth
d = np.load(f"{WORK}/cover.npz")
Q = d["P"]
rest = d["rest"]
du, dv = np.gradient(Q, axis=0), np.gradient(Q, axis=1)
fn = np.cross(du, dv)
fn /= np.maximum(np.linalg.norm(fn, axis=-1, keepdims=True), 1e-9)
fn *= np.sign(fn[..., 1].mean())
PF = full(P)
tu = np.gradient(PF, axis=1)
tv = np.gradient(PF, axis=0)
for m in ("sheet", "sheet_far"):
    k = np.flatnonzero(M == MATS.index(m))
    ri, ci = np.nonzero(mask)
    ri, ci = ri[k], ci[k]
    us = rest[:, 0, 1]
    vs = rest[0, :, 0]
    c = [np.interp(U[k, 0], us, np.arange(len(us))), np.interp(U[k, 1], vs, np.arange(len(vs)))]
    hn = np.stack([map_coordinates(fn[..., j], c, order=1) for j in range(3)], 1)
    nn = N[k]
    hn *= np.sign((hn * nn).sum(1, keepdims=True) + 1e-9)
    t = tu[ri, ci]
    t -= nn * (t * nn).sum(1, keepdims=True)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    b = tv[ri, ci]
    b -= nn * (b * nn).sum(1, keepdims=True)
    b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
    w = np.stack([(hn * t).sum(1), (hn * b).sum(1), (hn * nn).sum(1).clip(0.25)], 1)
    w /= w[:, 2:]
    lim = np.maximum(1, np.hypot(w[:, 0], w[:, 1]) / 1.6)
    n3[ri, ci, 0] += w[:, 0] / lim
    n3[ri, ci, 1] += w[:, 1] / lim
n3 /= np.linalg.norm(n3, axis=-1, keepdims=True)
# occlusion only touches soft light in the game: a little of it goes into the colour of the corners as dirt already did
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-7) ** (1 / 2.4) - 0.055)
u8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype("u1")[::-1]
Image.fromarray(u8(srgb(full(np.clip(col, 0.012, 0.85))))).save(f"{WORK}/color.png")
Image.fromarray(u8(full(np.stack([0.12 + 0.88 * AO, np.clip(rou, 0.12, 1), np.clip(met, 0, 1)], 1)))).save(f"{WORK}/orm.png")
Image.fromarray(u8(n3 * 0.5 + 0.5)).save(f"{WORK}/normal.png")
print("SHEETS", round(time.time() - T0, 1), "s")
