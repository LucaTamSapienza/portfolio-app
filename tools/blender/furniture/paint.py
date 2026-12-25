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

WORK = sys.argv[1]; T0 = time.time(); info = json.load(open(f"{WORK}/info.json")); MATS, NAMES, LODS, SIZE = info["mats"], info["names"], np.array(info["lods"]), info["size"]
Z = np.load(f"{WORK}/texels.npz"); mask = Z["mask"]; P, N, U, M, T, PPM = (Z[k] for k in "PNUMTK"); N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6); n = len(P)
AO = np.load(f"{WORK}/ao.npy").astype("f4"); AO = gaussian_filter(AO, .7)[mask].clip(0, 1)
col = np.full((n, 3), .3, "f4"); rou = np.full(n, .6, "f4"); met = np.zeros(n, "f4"); H = np.zeros(n, "f4"); NRM = {}
A3 = lambda *c: np.array(c, "f4")
DUST, RUST, RUST2, SOOT, LIME, MOSS = A3(.27, .235, .19), A3(.155, .060, .022), A3(.30, .125, .040), A3(.022, .020, .018), A3(.50, .48, .43), A3(.045, .060, .018)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def hash3(i, seed):
    k = (i[..., 0] * 73856093) ^ (i[..., 1] * 19349663) ^ (i[..., 2] * 83492791) ^ (seed * 2654435); k = (k ^ (k >> 13)) * 1274126177 & 0x7fffffff; return ((k ^ (k >> 16)) & 0xffff).astype("f4") / 65535


def noise(Q, seed=0):
    i = np.floor(Q).astype(np.int64); t = (Q - i).astype("f4"); t = t * t * (3 - 2 * t); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                r = r + (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2]) * hash3(i + np.array([dx, dy, dz]), seed)
    return r


def fbm(p, f, k=3, seed=0):
    f = np.asarray(f, float); return sum(noise(p * f * 2.03 ** j, seed + j) * .5 ** j for j in range(k)) / sum(.5 ** j for j in range(k))


def ridge(p, f, seed=0):
    """Thin lines: 1 on the line, 0 away from it."""
    return 1 - np.abs(2 * noise(p * np.asarray(f, float), seed) - 1)


class Part:
    """The texels of some materials, with everything one needs to dirty them."""
    def __init__(s, *mats, of=None):
        ok = np.isin(M, [MATS.index(m) for m in mats if m in MATS])
        if of:
            ok &= np.isin(T, [i for i, x in enumerate(NAMES) if x in of])
        s.i = np.flatnonzero(ok); s.p = P[s.i]; s.n = N[s.i]; s.ao = AO[s.i]; s.u = U[s.i]; s.up = s.n[:, 1].clip(0, 1); s.y = s.p[:, 1]; s.cav = 1 - s.ao; s.q = s.p + T[s.i, None] // 2 * np.array([7.3, 0, 3.1])      # every piece gets its own stains
        s.col = np.zeros((len(s.i), 3), "f4"); s.r = np.full(len(s.i), .6, "f4"); s.m = np.zeros(len(s.i), "f4"); s.h = np.zeros(len(s.i), "f4"); s.big = fbm(s.q, 3.1, 3, 1); s.mid = fbm(s.q, 19, 3, 5); s.fine = fbm(s.q, 130, 2, 9); s.run = fbm(s.q, (42, 1.3, 42), 3, 13)      # run: stains that go down with the rain

    def base(s, c, r, m=0.0, vary=.18):
        s.col[:] = np.array(c, "f4") * (1 + vary * (2 * s.mid - 1) + vary * (2 * s.big - 1))[:, None]; s.r[:] = r + .10 * (s.mid - .5); s.m[:] = m; return s

    def lay(s, c, k, r=None, m=0.0, h=0.0):
        """A coat of something: colour c where k is 1."""
        k = np.clip(k, 0, 1); s.col += (np.asarray(c, "f4") - s.col) * k[:, None]; s.h += h * k
        if r is not None:
            s.r += (r - s.r) * k
        s.m += (m - s.m) * k; return s

    def soil(s, dust=.35, low=.5, soot=.5, y0=.0):
        """Dust on what looks up, splashes near the ground, black in the corners, a dark line where it meets the pavement."""
        up = step(.35, .95, s.up); s.lay(DUST, dust * up * (.35 + 1.0 * s.mid), .92).lay(DUST * .62, low * step(.42, .03, s.y - y0) * (.25 + 1.1 * s.mid) * (.5 + s.big * .8), .92).lay(SOOT, soot * step(.35, .9, s.cav) * (.4 + .8 * s.mid), .85)
        s.lay(SOOT * 1.4, .75 * step(.030, .0, s.y - y0 + .02 * (s.mid - .5)), .8); return s

    def rust(s, k, streak=.5):
        """k: where the paint gave up. Under it the rain writes long brown lines."""
        a = step(.42, .62, s.mid * .55 + s.fine * .2 + k * .55 - .12); s.lay(RUST * (.6 + .9 * s.fine)[:, None], a, .93, 0, -.00025).lay(RUST2, a * step(.55, .8, s.fine) * .55, .95); s.lay(RUST2 * .75, streak * step(.50, .78, s.run) * np.clip(k, 0, 1) * .8, .8); return s

    def chips(s, under, k=.5, size=26, seed=30):
        """Flakes missing from the last coat: small, in families, mostly low down and on whatever sticks out."""
        fam = step(.46, .74, fbm(s.q, 4.6, 2, seed + 3)) + .5 * step(.35, .0, s.y); f = .62 * fbm(s.q, size * 2.4, 3, seed) + .38 * fbm(s.q, size * .8, 2, seed + 7) + .05 * (s.fine - .5); t = .770 - .10 * k - .125 * np.clip(fam, 0, 1.3); a = step(t, t + .018, f); s.lay(under, a, .75, 0, -.0003); return s

    def done(s):
        i = s.i; col[i], rou[i], met[i], H[i] = s.col, s.r, s.m, s.h; return s


# ------------------------------------------------------------------ what people add
def on_post(s, ang, y, w, h, turn=0.0, cx=0.0, cz=0.0, r=None):
    """Coordinates (0..1, 0..1) of a rectangle wrapped around a post, and whether a point is inside it."""
    x, z = s.p[:, 0] - cx, s.p[:, 2] - cz; r = np.hypot(x, z) if r is None else r; d = (np.arctan2(x, z) - ang + math.pi) % (2 * math.pi) - math.pi; a = d * r; b = s.y - y; c, q = math.cos(turn), math.sin(turn); u, v = (a * c + b * q) / w + .5, (b * c - a * q) / h + .5; return u, v, (u > 0) & (u < 1) & (v > 0) & (v < 1)


def look(im, u, v):
    a = im if im.ndim == 3 else im[..., None]; h, w = a.shape[:2]; c = [np.clip((1 - v) * h - .5, 0, h - 1), np.clip(u * w - .5, 0, w - 1)]; r = np.stack([map_coordinates(a[..., k], c, order=1) for k in range(a.shape[2])], 1); return r if im.ndim == 3 else r[:, 0]


lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def glue(s, u, v, inside, picture, shape=None, seed=0, wear=.45, fade=.45):
    """Paper on iron: torn along noisy lines down to its white back, faded by the sun, curled at the edge."""
    i = np.flatnonzero(inside)
    if not len(i):
        return
    q = np.stack([u[i] * 3, v[i] * 3, 0 * u[i] + seed], 1); f = fbm(q, 1.0, 4, seed); edge = np.minimum.reduce([u[i], 1 - u[i], v[i], 1 - v[i]]); keep = step(wear - .02, wear + .015, f + edge * .5); ply = step(wear + .055, wear + .075, f + edge * .5)
    if shape is not None:
        keep = keep * look(shape, u[i], v[i])
    c = lin(look(picture, u[i], v[i])) * .80; g = c.mean(1, keepdims=True); c = (c * (1 - fade * .6) + g * fade * .6) * (1 - fade * .25) + .10 * fade; c = np.where(ply[:, None] > .5, c, .50 + .1 * (f[:, None] - .5)); c = c * (.62 + .45 * s.mid[i])[:, None]
    s.col[i] += (c - s.col[i]) * keep[:, None]; s.r[i] += (.82 - s.r[i]) * keep; s.m[i] *= 1 - keep; s.h[i] += keep * (.00022 + .0001 * ply)


def spray(s, u, v, inside, tag, c, k=.9):
    i = np.flatnonzero(inside); a = look(tag, u[i], v[i]) * k * (.75 + .5 * s.fine[i]).clip(0, 1); s.col[i] += (np.asarray(c, "f4") - s.col[i]) * a[:, None]; s.r[i] += (.5 - s.r[i]) * a; s.m[i] *= 1 - a


def post(s, seed, count, y0, y1, cx=0.0, cz=0.0, scale=1.0):
    """A post at the height of the hands collects stickers, leaflets and names."""
    r = np.random.default_rng(seed)
    for k in range(count):
        a, y, t = r.uniform(-math.pi, math.pi), r.uniform(y0, y1), r.normal(0, .10); kind = r.random()
        if kind < .55:
            im, sh = drawings.sticker(seed * 31 + k); w = r.uniform(.05, .09) * scale; glue(s, *on_post(s, a, y, w, w, t * 2, cx, cz), im, sh, seed + k, r.uniform(.22, .44), r.uniform(.2, .9))
        elif kind < .82:
            im = drawings.leaflet(int(r.integers(0, 6))); w = r.uniform(.10, .15) * scale; glue(s, *on_post(s, a, y, w, w * r.choice([.7, 1.41]), t, cx, cz), im, None, seed + k, r.uniform(.36, .52), r.uniform(.3, .9))
        else:
            spray(s, *on_post(s, a, y, .30 * scale, .15 * scale, t, cx, cz), drawings.scrawl(seed * 7 + k), [(.02, .02, .025), (.55, .56, .58), (.03, .06, .22)][int(r.integers(0, 3))])


R0 = lambda s: np.hypot(s.p[:, 0], s.p[:, 2]); ANG = lambda s: np.arctan2(s.p[:, 0], s.p[:, 2]); hz = lambda s: s.p * [1, 1, 1]
hammer = lambda s, k=1.0: k * (.00055 * (fbm(s.q, 95, 2, 71) - .5) + .00030 * (fbm(s.q, 310, 2, 73) - .5))     # sand casting under thick paint

# ------------------------------------------------------------------ zinc: the suburban lamp, signs, arms of the container
s = Part("zinc", "zinc_low", "zinc_worn", "steel", "alu"); s.base((.185, .190, .195), .60, .25, .10); sp = noise(s.q * [120, 45, 120], 3); s.col *= (.88 + .24 * sp)[:, None]; s.r += .10 * (sp - .5)
s.lay(A3(.29, .29, .285), .35 * step(.55, .75, fbm(s.q, (16, 5, 16), 3, 22)), .8).lay(A3(.075, .072, .068), .55 * step(.50, .74, s.run) * (.5 + s.big), .7); s.h += .0001 * (s.fine - .5); s.rust(.75 * step(.35, .0, s.y) + .45 * step(.4, .9, s.cav) + .10, .7).soil(.35, .55, .5)
w = np.isin(M[s.i], [MATS.index("zinc_worn")]); s.lay(A3(.42, .41, .40), w * .5 * step(.5, .7, s.mid), .32, .8)
k = np.isin(T[s.i], [i for i, x in enumerate(NAMES) if x == "lamp"]) & (M[s.i] == MATS.index("zinc_low")); L = Part("zinc_low", of=("lamp",)); L.col, L.r, L.m, L.h = s.col[k], s.r[k], s.m[k], s.h[k]
pee = step(.62, .10, L.y + .18 * L.big) * step(.42, .66, fbm(L.q, (30, 2.2, 30), 3, 77)); L.lay(SOOT * 1.6, .7 * pee, .6); post(L, 5, 13, .75, 1.95); spray(L, *on_post(L, .3, 1.42, .30, .16, .05), drawings.scrawl(3), (.02, .02, .03)); L.lay(DUST * .7, .22 * step(.4, .7, L.run) * step(2.1, 1.2, L.y), .85); s.col[k], s.r[k], s.m[k], s.h[k] = L.col, L.r, L.m, L.h
s.done()
s = Part("head"); s.base((.20, .205, .205), .62, 0, .08).chips((.28, .28, .27), .3).soil(.75, 0, .6).lay(SOOT * 2, .5 * step(.48, .75, s.run) * (s.n[:, 1] < .5), .8).lay((.62, .61, .56), step(.70, .72, fbm(s.q, 24, 3, 44)) * step(.5, .9, s.up), .85).done()

# ------------------------------------------------------------------ wood of the wire pole
s = Part("wood", "wood_low"); g = np.stack([ANG(s) * .12, s.y, 0 * s.y], 1); warp = np.stack([.010 * (fbm(g, (6, 1.1, 1), 2, 2) - .5), 0 * s.y, 0 * s.y], 1); g = g + warp
grain = fbm(g, (170, 3.2, 1), 3, 4); crack = step(.90, .985, ridge(g, (26, .55, 1), 8)) * step(.42, .6, fbm(g, (9, .9, 1), 2, 6)); crack2 = step(.88, .97, ridge(g, (85, 1.7, 1), 18)) * step(.45, .62, fbm(g, (14, 1.3, 1), 2, 16)); s.base((.118, .092, .070), .86, 0, .16); s.col *= (.62 + .76 * grain)[:, None]
s.lay((.165, .155, .140), .55 * step(.45, .72, fbm(g, (22, .8, 1), 3, 7)) * step(.8, 3.2, s.y), .88).lay((.055, .040, .028), .55 * step(1.3, .1, s.y + .5 * (s.run - .5)), .7).lay(MOSS * 1.6, .32 * step(.52, .75, s.big) * step(-.2, .8, s.n[:, 2] * -1) * step(4.5, 1, s.y), .9); s.h += .0011 * (grain - .5) - .0042 * crack - .0016 * crack2; s.lay((.018, .013, .010), .92 * crack + .7 * crack2, .95)
knot = lambda a, y, r: np.hypot(((ANG(s) - a + math.pi) % (2 * math.pi) - math.pi) * .115, (s.y - y) * .6) / r
for i, (a, y, r) in enumerate(((.4, 1.62, .020), (-1.6, 2.5, .024), (2.2, 3.4, .022), (.1, 4.3, .026), (-.9, 5.6, .02), (1.5, 1.05, .018), (.9, 6.6, .02))):
    d = knot(a, y, r); s.lay((.050, .034, .022), .85 * step(1.05, .55, d), .8); s.h -= .0016 * np.exp(-(d - 1) ** 2 * 6)
r = np.random.default_rng(4)
for i in range(26):                                                                    # staples and nails of forty years of lost cats and evictions
    a, y = r.uniform(-1.6, 1.6), r.uniform(1.05, 2.1); d = np.hypot(((ANG(s) - a + math.pi) % (2 * math.pi) - math.pi) * .13, s.y - y); s.lay((.30, .29, .28) if i % 3 else RUST, step(.0045, .0030, d), .5); below = (s.y < y) & (s.y > y - .10); s.lay(RUST * .7, .55 * below * step(.006, .002, np.abs(((ANG(s) - a + math.pi) % (2 * math.pi) - math.pi) * .13)) * (1 - (y - s.y) / .10), .8)
low = s.y < 2.4; glue(s, *on_post(s, .15, 1.62, .150, .212, .04), drawings.leaflet(1), None, 9, .30, .55); glue(s, *on_post(s, -.95, 1.50, .15, .21, -.06), drawings.leaflet(3), None, 3, .47, .8); glue(s, *on_post(s, 1.15, 1.75, .21, .15, .02), drawings.leaflet(0), None, 5, .46, .7); s.soil(.2, .5, .25).done()

# ------------------------------------------------------------------ cast iron with many coats of paint
s = Part("cast", "cast_body"); ff = step(-.6, .5, s.n[:, 2]); s.base((.128, .134, .142), .50, 0, .07); s.h += hammer(s, 1.25); s.chips((.060, .062, .066), -.25, 34).lay((.20, .205, .21), .35 * step(.55, .75, s.big), .55)
wet = s.y - .062; edge = wet + .10 * (s.mid - .5) + .16 * (fbm(s.q, (13, 5, 13), 2, 61) - .5); front = .10 + .20 * ff; grow = step(front + .10, front - .08, edge + .16 * (s.run - .5))
s.lay((.052, .050, .046), .80 * grow * (.45 + .55 * ff), .55, 0, .0002); s.lay(RUST2 * (.14 + .55 * s.fine * s.mid * 1.6)[:, None], .85 * grow * (.12 + .75 * step(-.1, .9, s.n[:, 2])) * step(.46, .72, fbm(s.q, (30, 9, 30), 3, 66)), .55, 0, .0004); s.lay(MOSS * (.45 + .9 * s.fine)[:, None], .85 * grow * step(.42, .66, fbm(s.q, 17, 3, 68)) * (1.1 - .5 * ff), .8, 0, .0014)
s.lay(LIME * .75, .42 * step(.52, .85, .6 * s.run + .4 * s.mid) * step(.75, .25, wet) * (.3 + .7 * ff), .75).lay((.30, .30, .29), .30 * step(.60, .82, s.run) * step(.3, .9, wet), .7).rust(.40 * step(.45, .9, s.cav) + .05, .35).soil(.40, .1, .55, .062)
spray(s, *on_post(s, -1.15, .56, .26, .15, .15, 0, -.16), drawings.scrawl(12), (.02, .035, .30), .8); s.r -= .10 * step(front + .1, front - .1, edge); s.done()
s = Part("spout"); s.base((.115, .085, .062), .42, .35, .2).rust(.45, .5).lay((.30, .23, .14), .45 * step(.5, .75, s.mid), .28, .9).lay(LIME, .6 * step(.03, .0, s.y - (.062 + .545)) * s.fine, .6).done()
s = Part("iron", "iron_flute", "iron_leaf"); s.base((.034, .035, .037), .50, 0, .10); a = ANG(s); fl = M[s.i] == MATS.index("iron_flute"); le = M[s.i] == MATS.index("iron_leaf"); s.h += hammer(s, .9) + fl * -.0042 * np.abs(np.sin(8 * a)) ** 1.4 * step(.80, .84, s.y) * np.where(s.y < 1.45, step(1.38, 1.34, s.y), step(1.52, 1.56, s.y) * step(3.35, 3.31, s.y)); vein = np.abs(np.sin(24 * a + 6 * (s.y - .2) * np.sign(np.sin(8 * a)))); s.h += le * .0022 * vein
s.lay(SOOT * .8, .5 * le * (1 - vein) + .45 * fl * np.abs(np.sin(8 * a)) ** 3, .8).chips((.075, .068, .058), .1, 30).rust(.62 * step(.40, .85, s.cav) + .34 * step(.16, .02, s.y) + .04, .5).soil(.55, .55, .3); s.lay(LIME * .9, step(.71, .73, fbm(s.q, 26, 3, 47)) * step(.45, .8, s.up) * (s.y > 4.5), .85); post(s, 21, 7, .95, 1.36); s.lay(DUST * .55, .20 * step(.45, .75, s.run), .85).done()
s = Part("iron_post"); s.base((.040, .041, .043), .48, 0, .10); s.h += hammer(s, .8); s.chips((.115, .112, .105), .32, 44).rust(.75 * step(.16, .01, s.y) + .5 * step(.45, .9, s.cav) + .26 * np.exp(-((s.y - .37) / .05) ** 2) + .05, .6)
scr = step(.80, .93, noise(s.q * [55, 420, 55] + [0, 0, 5], 31)) * np.exp(-((s.y - .40) / .10) ** 2) * step(.2, .8, np.sin(ANG(s) - .6)); s.lay((.42, .41, .39), .8 * scr, .4, .4).lay((.45, .05, .035), .55 * step(.6, .7, fbm(s.q, (30, 160, 30), 2, 33)) * np.exp(-((s.y - .335) / .022) ** 2) * step(.0, .6, np.sin(ANG(s) - 1.0)), .5)
im, sh = drawings.sticker(77); glue(s, *on_post(s, -.3, .53, .055, .055, .2), im, sh, 4, .30, .5); s.lay(DUST * .7, .34 * step(.35, .0, s.y) * (.4 + s.mid), .9).lay((.10, .10, .10), .25 * step(.7, .95, s.up), .42).soil(.45, .4, .3).done()
s = Part("bin", "bin_rib"); s.base((.046, .047, .046), .56, 0, .10); a = ANG(s); rib = M[s.i] == MATS.index("bin_rib"); w = np.abs(((a * 30 / math.pi) % 1) - .5) * 2; s.h += hammer(s, .6) + rib * .0030 * step(.35, .60, w) * step(.085, .10, s.y) * step(.685, .67, s.y); s.lay(SOOT, .5 * rib * step(.5, .25, w), .8).chips((.10, .098, .09), .12, 30).rust(.5 * step(.10, .0, s.y) + .5 * step(.5, .9, s.cav), .4)
ONE = lambda u, v, i: (u, v, i & rib); spray(s, *ONE(*on_post(s, .55, .36, .42, .22, .12)), drawings.scrawl(31), (.42, .46, .46)); spray(s, *ONE(*on_post(s, -.9, .50, .30, .15, -.1)), drawings.scrawl(9), (.40, .10, .26), .8); post(s, 8, 6, .2, .62); s.lay(LIME * .8, .5 * step(.58, .8, s.run) * step(.74, .6, s.y) * step(.45, .7, s.y), .7).lay(DUST * .7, .35 * step(.55, .85, s.up) * s.mid * 1.6, .9).soil(.45, .6, .4).done()
s = Part("iron_blue"); s.base((.062, .080, .088), .62, 0, .14); s.h += hammer(s, .6); s.lay((.20, .225, .23), .42 * step(.50, .75, s.mid), .8).chips((.045, .050, .048), .3, 60).rust(.55 * step(.45, .85, s.cav) + .10, .5).soil(.55, 0, .5).done()
s = Part("brass"); s.base((.150, .098, .045), .48, .55, .22); s.lay((.050, .038, .024), .75 * step(.40, .66, s.mid) + .5 * step(.5, .9, s.cav), .62, .15).lay((.36, .245, .10), .40 * step(.62, .80, s.fine) * step(.35, .65, s.big), .30, .9).lay((.11, .19, .155), .40 * step(.62, .8, fbm(s.q, 40, 3, 52)) * step(.3, .8, s.cav), .8).lay(LIME * .8, .8 * step(.70, .73, fbm(s.q, 34, 3, 48)) * step(.5, .9, s.up), .85).soil(.5, 0, .4).done()
s = Part("brass_old"); s.base((.17, .125, .062), .5, .5, .2).lay((.06, .05, .035), .6 * step(.4, .7, s.mid), .6).soil(.4, 0, .5).done()
s = Part("rust"); s.base(RUST * 1.1, .92, 0, .3); s.lay(RUST2, .6 * step(.45, .7, s.fine), .95).lay((.06, .04, .03), .5 * step(.5, .8, s.mid), .8); s.h += .0004 * (s.fine - .5); s.soil(.2, .2, .4).done()
s = Part("grate"); s.base((.075, .060, .048), .45, .35, .2).rust(.10, .1).lay(SOOT * 2, .5 * step(.4, .7, s.mid), .5).lay(MOSS, .4 * step(.5, .7, s.mid), .7).done(); s = Part("black_in"); s.base((.008, .007, .006), .5).done()

# ------------------------------------------------------------------ painted steel of the campus and of the crossing
s = Part("green"); s.base((.016, .042, .030), .46, 0, .10); s.h += .00012 * (fbm(s.q, 180, 2, 3) - .5); s.lay((.045, .085, .066), .35 * step(.5, .75, s.big), .6).chips((.085, .080, .070), .12, 34).rust(.70 * step(.14, .0, s.y) + .55 * step(.5, .9, s.cav), .55).lay(DUST * .6, .25 * step(.5, .78, s.run), .85).soil(.55, .55, .4); s.lay(LIME, .9 * step(.70, .72, fbm(s.q, 26, 3, 49)) * step(.5, .9, s.up) * (s.y > 2.5), .85); post(s, 33, 10, .8, 1.9); s.done()
s = Part("signal"); s.base((.020, .032, .028), .52, 0, .08).lay((.075, .085, .078), .50 * step(.2, .95, s.up) * (.4 + s.big), .75).lay(DUST * .55, .30 * step(.48, .75, s.run), .85).soil(.6, 0, .5); im, sh = drawings.sticker(5); i = (s.p[:, 0] > .11) & (s.y < 2.2) & (s.n[:, 0] > .9); glue(s, (s.p[:, 2] + .03) / .07 + .5, (s.y - 2.07) / .07 + .5, i & (np.abs(s.p[:, 2] + .03) < .035) & (np.abs(s.y - 2.07) < .035), im, sh, 2, .3, .5); s.done()
s = Part("box_yellow"); s.base((.52, .30, .025), .5, 0, .08).chips((.12, .11, .09), .15).lay((.55, .42, .16), .4 * step(.4, .8, s.big), .7).soil(.4, 0, .6).done()
s = Part("box_grey", "plate", "pipe"); s.base((.30, .30, .285), .66, 0, .08).lay((.16, .155, .145), .55 * step(.46, .75, s.run), .8).rust(.4 * step(.5, .9, s.cav), .5).soil(.5, .5, .5).done(); s = Part("plate"); s.base((.42, .34, .06), .6).lay(SOOT, .7 * (np.abs(s.p[:, 1] - 2.05) < .028) * (np.abs(s.p[:, 0] + .02) < .02), .7).rust(.35, .5).done()
s = Part("black"); s.base((.020, .020, .021), .62, 0, .15).soil(.45, .4, .2).done(); s = Part("china"); s.base((.56, .54, .49), .22, 0, .06).lay((.16, .13, .10), .55 * step(.35, .8, s.cav) + .35 * step(.5, .8, s.run), .5).done(); s = Part("enamel"); s.base((.62, .60, .54), .3).soil(.2, 0, .4).done(); s = Part("mortar"); s.base((.23, .22, .20), .92, 0, .2); s.h += .0018 * (fbm(s.q, 60, 3, 3) - .5); s.lay(SOOT * 2, .5 * step(.4, .7, s.mid), .9).lay(MOSS, .4 * step(.55, .7, s.big), .9).soil(.1, .3, .5).done()

# ------------------------------------------------------------------ stone of the fountain
s = Part("stone"); x, z = s.p[:, 0], s.p[:, 2]; d = np.hypot(x, z - .152); s.base((.215, .205, .185), .82, 0, .20); pit = step(.66, .80, fbm(s.q, 75, 2, 81)); s.h += .0028 * (fbm(s.q, 22, 3, 80) - .5) - .0012 * pit; s.col *= (.80 + .4 * s.fine)[:, None]; s.lay(SOOT * 2.4, .55 * pit, .9)
damp = step(.52, .22, d + .20 * (s.big - .5) + .10 * (s.mid - .5)); s.lay((.052, .046, .038), .82 * damp, .24).lay(RUST2 * .40, .60 * step(.27, .10, d + .12 * (s.mid - .5)) * step(.38, .68, fbm(s.q, 16, 3, 82)), .30).lay((.20, .14, .07), .5 * step(.42, .30, np.abs(d - .30) * 3 + .3 * s.mid), .5).lay(MOSS * .9, .62 * step(.46, .80, fbm(s.q, 30, 4, 84)) * step(.55, .15, np.abs(d - .30) * 2.6 + .1), .8, 0, .0010).lay(LIME * .75, .55 * step(.55, .72, fbm(s.q, 9, 3, 86)) * step(.40, .60, d), .85); s.lay(SOOT * 1.8, .6 * step(.025, .0, s.y), .9).soil(0, 0, .5).done()

# ------------------------------------------------------------------ the container: neutral plastic, the colour comes later
s = Part("shell"); x, y, z = s.p.T; s.base((.55, .55, .55), .56, 0, .05); s.h += .00016 * (s.fine - .5); fr = s.n[:, 2] > .5
rect = lambda x0, x1, y0, y1, b=.012: np.minimum(step(x0 - b, x0, x) * step(x1 + b, x1, x), step(y0 - b, y0, y) * step(y1 + b, y1, y)); tubf = (y < 1.05); s.h += -.006 * tubf * (rect(-.70, .70, .485, .690) + rect(-.70, .70, .765, 1.005) + .7 * rect(-.70, .70, .285, .42)) * (np.abs(s.n[:, 2]) > .5)
rx = np.abs(((x + .9) % .15) - .075); s.h += .004 * step(.018, .010, rx) * (~tubf) * step(1.24, 1.26, y) * step(1.52, 1.48, y) * (np.abs(s.n[:, 0]) < .5) * (np.abs(x) > .62)
s.lay((.72, .72, .72), .45 * step(.4, .95, s.up) * (.3 + s.big) + .22 * step(.5, .8, s.big), .72)                             # plastic goes milky in the sun
for j, (fx, fy, th) in enumerate(((26, 330, .80), (240, 14, .84), (9, 260, .82), (160, 30, .85))):
    q = np.stack([x + .3 * j * y, y + .2 * x * (j % 2), z], 1); s.lay((.84, .84, .84), .55 * step(th, th + .09, noise(q * [fx, fy, 30], 90 + j)) * step(.45, .66, fbm(s.q, 4.0, 2, 95 + j)), .7, 0, -.0002)
s.lay((.16, .15, .13), .78 * step(.42, .74, s.run) * (.45 + s.big) * (.6 + .6 * step(1.3, 1.0, y)), .72).lay((.24, .225, .19), .42 * step(.42, .72, fbm(s.q, (5, 2.2, 5), 4, 101)), .78).lay((.10, .09, .075), .70 * step(.40, .16, y + .10 * (s.mid - .5)) * (.45 + .7 * s.mid), .85).lay((.13, .12, .10), .5 * step(.03, .0, np.abs(y - 1.10)) * s.mid * 1.5, .8).lay((.09, .08, .07), .75 * step(.35, .85, s.cav), .85)
drip = lambda cx, w, y0, y1: step(w, w * .5, np.abs(x - cx + .012 * (s.mid - .5))) * step(y0, y0 + .04, y) * step(y1 + .02, y1, y) * fr; s.lay((.07, .06, .045), .75 * (drip(.18, .035, .30, 1.08) + drip(-.33, .02, .55, 1.09) + drip(.27, .014, .20, 1.08)) * (.5 + s.fine), .35)
i = fr & (y < 1.05); [spray(s, (x - cx) / w + .5, (y - cy) / h_ + .5, i & (np.abs(x - cx) < w / 2) & (np.abs(y - cy) < h_ / 2), drawings.scrawl(k), c, .92) for cx, cy, w, h_, k, c in ((-.18, .60, .78, .36, 17, (.022, .022, .024)), (.30, .92, .46, .20, 23, (.03, .03, .035)))]; bk = s.n[:, 2] < -.5; spray(s, (.1 - x) / 1.2 + .5, (y - .68) / .55 + .5, bk & (np.abs(x - .1) < .6) & (np.abs(y - .68) < .27), drawings.scrawl(50), (.03, .03, .035)); sd = (np.abs(s.n[:, 0]) > .7) & (y < 1.05); spray(s, (z + .02) / .75 + .5, (y - .62) / .36 + .5, sd & (np.abs(z + .02) < .37) & (np.abs(y - .62) < .18), drawings.scrawl(61), (.02, .02, .03)); s.soil(.25, 0, .3).done()
s = Part("wheel"); s.base((.035, .034, .033), .8, 0, .2).soil(.3, .7, .3).done()
for i in range(6):                                                                       # leaflets: their own coordinates start from the middle of the sheet
    s = Part(f"paper_{i}"); f = drawings.leaflet(i); w = .16 if i in (0, 3) else .13; u, v = s.u[:, 0] / w + .5, s.u[:, 1] / (w * .72) + .5; c = lin(look(f, u.clip(0, 1), v.clip(0, 1))) * .80; g = c.mean(1, keepdims=True); c = c * .62 + g * .38 + .02; peel = step(.62, .65, fbm(np.stack([s.u[:, 0], s.u[:, 1], 0 * u + i], 1), 26, 3, 7 + i)); s.col[:] = c * (.55 + .55 * s.mid)[:, None]; s.r[:] = .8; s.lay((.52, .50, .45), peel * .9, .9, 0, -.0001).lay((.20, .17, .13), .45 * step(.5, .75, s.run), .85); s.h += .0005 * ridge(s.q, 38, 6 + i) ** 6 + .0003 * (s.mid - .5); s.done()
for m, sg in (("chevron_l", 1), ("chevron_r", -1)):
    s = Part(m); a = ((s.u[:, 0] * sg + s.u[:, 1]) / .115) % 1; s.base((.66, .65, .61), .45).lay((.40, .030, .025), step(.0, .03, a) * step(.53, .50, a), .42).lay((.50, .26, .20), .35 * step(.5, .8, s.big), .6).chips((.30, .29, .27), .22, 30).lay((.16, .14, .11), .5 * step(.45, .75, s.run) + .4 * step(.6, .8, s.mid), .8).done()
s = Part("label"); x, y = s.u.T; s.base((.60, .60, .57), .5).lay((.05, .11, .30), step(.0745, .073, np.hypot(x, y - .045)), .5).lay((.45, .03, .03), step(.0745, .073, np.hypot(x, y - .045)) * np.maximum(step(.056, .058, np.hypot(x, y - .045)), step(.011, .0095, np.abs(x + y - .045) * .707)), .5).lay((.05, .05, .055), step(-.05, -.052, y) * step(-.13, -.128, y) * (noise(np.stack([x * 190, y * 75, 0 * x], 1), 5) > .55) * (np.abs(x) < .08), .6).chips((.36, .35, .33), .20, 34).lay((.22, .19, .15), .5 * step(.45, .75, s.run), .8).done()

# ------------------------------------------------------------------ signs
s = Part("sign_blue"); x, y = s.p[:, 0] - .020 * s.y, s.y - 2.16; d = np.hypot(x, y); ring = np.maximum(step(.158, .160, d) * step(.199, .197, d), step(.0165, .0150, np.abs(x + y) * .707) * (d < .165)); s.base((.030, .085, .25), .42, 0, .06).lay((.40, .035, .032), ring, .42).lay((.62, .61, .58), step(.197, .199, d), .45); s.lay(s.col * .55 + .13, .55 * step(.35, .8, s.big), .6); im, sh = drawings.sticker(12); glue(s, (x + .09) / .075 + .5, (y + .08) / .075 + .5, (np.abs(x + .09) < .037) & (np.abs(y + .08) < .037), im, sh, 6, .28, .5); im, sh = drawings.sticker(18); glue(s, (x - .05) / .06 + .5, (y + .125) / .06 + .5, (np.abs(x - .05) < .03) & (np.abs(y + .125) < .03), im, sh, 8, .36, .7)
s.lay((.16, .14, .11), .42 * step(.52, .8, s.run), .7).lay(RUST, step(.71, .74, fbm(s.q, 45, 3, 57)) * step(.17, .2, d), .9).done()
s = Part("sign_white"); x, y = s.p[:, 0] - .036, s.y - 1.80; s.base((.62, .61, .58), .45, 0, .05); f = s.n[:, 2] > .5; bar_ = (np.abs(y) < .006) & (np.abs(x) < .07); tip = (np.abs(y) < (.088 - np.abs(x)) * .8) & (np.abs(x) > .062); s.lay((.02, .02, .022), (f & (bar_ | tip)).astype("f4"), .45).chips((.33, .31, .28), .15, 40).lay(RUST2 * .7, .5 * step(.5, .8, s.run), .8).lay((.16, .14, .11), .35 * s.mid, .7).done()

# ------------------------------------------------------------------ plastic, poplar, fruit, bags, cloth
s = Part("plastic_white"); s.base((.60, .585, .53), .50, 0, .05); s.h += .00010 * (s.fine - .5); s.lay((.42, .37, .27), .55 * step(.45, .8, s.big), .55).lay((.17, .150, .115), .60 * step(.25, .75, s.cav) * (.4 + s.mid) + .55 * step(.16, .0, s.y) * s.mid * 1.4 + .30 * step(.60, .85, s.run), .8).lay((.23, .21, .17), .40 * step(.80, .94, noise(s.q * [260, 60, 40], 6)) * step(.45, .7, s.mid), .7).soil(.28, .25, .35).done()
s = Part("poplar", "poplar_end"); o = 40 * np.stack([np.floor(s.y / .049), 0 * s.y, np.sign(s.p[:, 2])], 1); lg = np.abs(s.n[:, 0]) > .7; q = np.where(lg[:, None], s.p[:, [2, 1, 0]], s.p); g = fbm(q + o, (5, 150, 150), 3, 3); s.base((.40, .285, .165), .78, 0, .12); s.col *= (.70 + .6 * g)[:, None]; s.h += .0007 * (g - .5); s.lay((.24, .20, .15), .5 * step(.45, .75, s.big), .85).lay((.11, .075, .045), .8 * step(.75, .8, noise(q * [34, 60, 60] + o, 9)) * step(.5, .7, s.mid), .8); lab = (s.n[:, 0] > .8) & (np.abs(s.p[:, 2]) < .07); s.lay((.10, .20, .10), .55 * lab * step(.4, .55, fbm(q, (120, 60, 60), 2, 2)), .7).lay(SOOT * 2, .6 * step(.4, .9, s.cav), .85).soil(.15, .35, .3).done()
s = Part("orange"); s.base((.60, .205, .022), .42, 0, .10); s.h -= .0007 * step(.62, .74, noise(s.q * 420, 5)); s.lay((.62, .33, .05), .35 * step(.5, .8, s.big), .45).lay((.12, .09, .03), .4 * step(.3, .9, s.cav), .6).done()
s = Part("bag"); cr = ridge(s.q, (34, 11, 34), 3) ** 5 + .6 * ridge(s.q + .02 * s.mid[:, None], (75, 30, 75), 8) ** 5; s.base((.40, .40, .385), .34, 0, .08); s.h += .0016 * cr; s.lay((.10, .09, .07), .55 * step(.35, .8, s.cav) + .25 * step(.6, .8, s.mid), .5).done()
s = Part("bag_black"); a = np.arctan2(s.p[:, 0], s.p[:, 2]); top = step(.10, .46, s.y); w = .5 * s.mid + .35 * s.big; ray = np.stack([np.sin(a) * 1.5, .9 * s.y, np.cos(a) * 1.5], 1) + .05 * (s.mid - .5)[:, None]; cr = (.35 + 1.0 * top) * ridge(ray, (3.4, 1.6, 3.4), 3) ** 4 + (.3 + .8 * top) * ridge(ray, (7.5, 3, 7.5), 8) ** 5 + .8 * (1 - top) * ridge(s.p + .03 * w[:, None], (12, 15, 12), 12) ** 6 + .25 * ridge(s.p + .03 * w[:, None], (38, 38, 38), 14) ** 5; s.base((.016, .016, .018), .40, 0, .1); s.r += .16 * (s.big - .5); s.h += .0062 * cr; s.lay(DUST * .7, .22 * step(.4, .95, s.up) * s.mid + .35 * step(.08, .0, s.y), .7).done()
s = Part("sheet", "sheet_far"); s.base((.120, .138, .160), .60, 0, .07); hem = np.minimum(s.u[:, 1], s.u[:, 1].max() - s.u[:, 1]); s.h += .0016 * np.sin(s.u[:, 0] * 300 + 3 * s.mid) * step(.11, .02, hem);      # nylon shines a little; the elastic in the hem gathers it in small pleats
wv = np.sin(s.u[:, 0] * 2400) * np.sin(s.u[:, 1] * 2400); s.h += .00004 * wv; seam = np.minimum.reduce([np.abs(s.u[:, 0] - x) for x in (.62, 1.34)]); s.lay((.085, .098, .115), .7 * step(.007, .004, seam), .7, 0, .0006).lay((.060, .068, .080), .85 * step(.040, .034, hem), .75, 0, .0010).lay((.27, .285, .30), .45 * step(.3, .95, s.up) * (.4 + s.big), .74).lay((.10, .095, .085), .50 * step(.50, .78, s.run) + .6 * step(.36, .15, s.y) * s.mid * 1.5, .85)
s.lay((.62, .61, .57), .9 * step(.725, .74, fbm(s.q, 21, 3, 59)) * step(.5, .85, s.up), .85).soil(.40, .2, .45).done()
print("PAINT", round(time.time() - T0, 1), "s")

# ------------------------------------------------------------------ from height to normals, in the axes of the atlas
idx = distance_transform_edt(~mask, return_distances=False, return_indices=True).astype("i4"); full = lambda v: (lambda a: (a.__setitem__(mask, v), a[idx[0], idx[1]])[1])(np.zeros(mask.shape + v.shape[1:], "f4"))
h = full(H * PPM); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; n3 = np.stack([-gx, -gy, np.ones_like(gx)], -1)
# the cover: folds that the light mesh lost, taken from the full cloth
d = np.load(f"{WORK}/cover.npz"); Q = d["P"]; rest = d["rest"]; du, dv = np.gradient(Q, axis=0), np.gradient(Q, axis=1); fn = np.cross(du, dv); fn /= np.maximum(np.linalg.norm(fn, axis=-1, keepdims=True), 1e-9); fn *= np.sign(fn[..., 1].mean()); PF = full(P); tu = np.gradient(PF, axis=1); tv = np.gradient(PF, axis=0)
for m in ("sheet", "sheet_far"):
    k = np.flatnonzero(M == MATS.index(m)); ri, ci = np.nonzero(mask); ri, ci = ri[k], ci[k]; us = rest[:, 0, 1]; vs = rest[0, :, 0]; c = [np.interp(U[k, 0], us, np.arange(len(us))), np.interp(U[k, 1], vs, np.arange(len(vs)))]; hn = np.stack([map_coordinates(fn[..., j], c, order=1) for j in range(3)], 1); nn = N[k]; hn *= np.sign((hn * nn).sum(1, keepdims=True) + 1e-9)
    t = tu[ri, ci]; t -= nn * (t * nn).sum(1, keepdims=True); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); b = tv[ri, ci]; b -= nn * (b * nn).sum(1, keepdims=True); b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9); w = np.stack([(hn * t).sum(1), (hn * b).sum(1), (hn * nn).sum(1).clip(.25)], 1); w /= w[:, 2:]; lim = np.maximum(1, np.hypot(w[:, 0], w[:, 1]) / 1.6); n3[ri, ci, 0] += w[:, 0] / lim; n3[ri, ci, 1] += w[:, 1] / lim
n3 /= np.linalg.norm(n3, axis=-1, keepdims=True)
# occlusion only touches soft light in the game: a little of it goes into the colour of the corners as dirt already did
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-7) ** (1 / 2.4) - .055); u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype("u1")[::-1]
Image.fromarray(u8(srgb(full(np.clip(col, .012, .85))))).save(f"{WORK}/color.png"); Image.fromarray(u8(full(np.stack([.12 + .88 * AO, np.clip(rou, .12, 1), np.clip(met, 0, 1)], 1)))).save(f"{WORK}/orm.png"); Image.fromarray(u8(n3 * .5 + .5)).save(f"{WORK}/normal.png"); print("SHEETS", round(time.time() - T0, 1), "s")
