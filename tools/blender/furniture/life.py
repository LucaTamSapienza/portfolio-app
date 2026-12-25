"""Signs that people live here: a scooter under its sheet, a plastic chair by a door, a fruit crate, a bag nobody has collected."""
import math
import os
import numpy as np
from shapes import *


def cover(L):
    """The sheet from cover.py: the game gets every second or sixth thread, the folds in between go to the normal map."""
    d = np.load(os.path.join(os.environ["WORK"], "cover.npz")); P, rest = d["P"], d["rest"]; k = 12 if L else 2; full = skin(P, "sheet").N.reshape(P.shape); n = full if full[..., 1].mean() > 0 else -full; UV = np.stack([rest[..., 1], rest[..., 0]], -1)
    c = quads(P[::k, ::k], unit(n[::k, ::k]), "sheet" if not L else "sheet_far", UV[::k, ::k])
    tyre = [(.20, -.044), (.275, -.046), (.300, -.022), (.300, .022), (.275, .046), (.20, .044)]      # the bottom of the two wheels is all one sees of the bike, and all one needs
    return [c] + [q for z in (-.68, .53) for q in turn(tyre, "wheel", 8 if L else 22, c=(.0, .300, z), axis="x")], {}


def chair(L):
    """The white plastic chair that sits outside every door south of Milan."""
    far = L > 0; res = []; w0, w1 = .215, .200
    # a shell: seat, bend, back, all one skin; u along it, v across
    path = curve(np.array([(.230, .405), (.215, .432), (.12, .437), (-.02, .428), (-.13, .428), (-.185, .455), (-.215, .55), (-.250, .70), (-.285, .84), (-.300, .865)]), 60); s = np.linspace(0, 1, len(path)); half = np.interp(s, [0, .1, .45, .6, .93, 1], [.205, .222, .212, .205, .185, .150])
    def f(u, v, dy=0.0):
        z = np.interp(u, s, path[:, 0]); y = np.interp(u, s, path[:, 1]); w = np.interp(u, s, half); back = K.unit(np.array([1, 0]))[0] * np.clip((u - .52) / .1, 0, 1); dish = v ** 2 * (.018 * (1 - back)); curl = v ** 2 * .045 * back; return np.stack([v * w, y + dish + dy, z + curl], -1)
    if far:
        res += sheet(f, [0, .1, .5, .62, 1], [-1, 1], "plastic_white", (0, 1, .5))
        for sx in (-1, 1):
            for z in (.19, -.20):
                res += bar([(sx * .20, .43, z * .9), (sx * .235, 0, z * 1.25)], .020, "plastic_white", n=3, smooth=False, caps=False)
            res += slab((.045, .016, .40), "plastic_white", (sx * .245, .640, -.02))
        return res, {}
    # the back is made of slats between two rails
    U = [0, .03, .10, .22, .34, .45, .52, .58, .63]; V = np.linspace(-1, 1, 9); T = .0045
    def solid(us, vs):
        a = sheet(f, us, vs, "plastic_white", (0, 1, .6)); A = f(*np.meshgrid(us, vs, indexing="ij")); n = a[0].N.reshape(A.shape); b = Chunk((A - n * T).reshape(-1, 3), -n.reshape(-1, 3), a[0].F, a[0].UV, "plastic_white"); e = [(i, 0) for i in range(len(us))] + [(-1, j) for j in range(1, len(vs))] + [(i, -1) for i in range(len(us) - 2, -1, -1)] + [(0, j) for j in range(len(vs) - 2, 0, -1)]
        q = np.array([[A[x], A[x] - n[x] * T] for x in e + e[:1]]); c = skin(q, "plastic_white"); mid = A.mean((0, 1)); t = np.sign(((c.P - mid) * c.N).sum()); return a + [b, Chunk(c.P, c.N * t, c.F, c.UV, "plastic_white")]
    res += solid(U, V) + solid([.90, .94, .975, 1.0], V)
    for i in range(7):
        v = -.84 + i * .28; res += solid([.625, .72, .82, .905], [v - .085, v + .085])
    # front apron, legs with a rib, arms
    for sx in (-1, 1):
        for z, zz in ((.185, .245), (-.175, -.275)):
            a, b = np.array([sx * .198, .425, z]), np.array([sx * .238, .0, zz]); d = b - a; t = np.linspace(0, 1, 4)[:, None]; w = .030 - .010 * t; out = np.array([sx, 0, .0]); fz = np.array([0, 0, math.copysign(1, z)])
            for e, nn in ((fz, out), (out, fz)):
                strip = np.stack([a + d * t + 0 * e, a + d * t - e * w * 1.35], 1); c = skin(strip, "plastic_white"); g = np.sign((c.N @ nn).sum()); res += [Chunk(c.P, c.N * g, c.F, c.UV, "plastic_white"), Chunk(c.P - nn * .004, -c.N * g, c.F, c.UV, "plastic_white")]
        arm = [(sx * .212, .435, .175), (sx * .243, .56, .195), (sx * .250, .625, .165), (sx * .250, .645, .06), (sx * .244, .650, -.08), (sx * .222, .640, -.20), (sx * .190, .635, -.245)]; res += strap(arm, .046, .007, "plastic_white", side=(1, 0, 0), a=14, ds=.09)
        res += bar([(sx * .236, .012, .243), (sx * .236, .0, .246)], .013, "plastic_white", n=6, smooth=False)
    res += strap([(-.205, .418, .212), (-.10, .400, .232), (0, .395, .236), (.10, .400, .232), (.205, .418, .212)], .030, .004, "plastic_white", side=(0, 1, 0), a=14)
    return res, {}


def crate(L):
    """Two poplar crates, the top one still with oranges."""
    far = L > 0; rng = np.random.default_rng(6); res = []; W, D, H = .50, .30, .155
    if far:
        for k in (0, 1):
            y = k * (H + .012); res += [c for s in (-1, 1) for c in slab((W, H * .8, .006), "poplar", (0, y + H / 2, s * D / 2)) + slab((.006, H * .8, D), "poplar", (s * W / 2, y + H / 2, 0))] + slab((W, .006, D), "poplar", (0, y + .02, 0), skip=("-y", "+x", "-x", "+z", "-z"))
        return res + slab((W * .8, .05, D * .8), "orange", (0, H * 1.8, 0), skip=("-y",)), {}
    for k in (0, 1):
        one = []; y0 = k * (H + .012)
        for s in (-1, 1):
            for i in range(3):
                j = rng.normal(0, .0025, 3); one += slab((W + j[0], .038, .0042), "poplar", (j[1], .026 + i * .049 + j[2], s * (D / 2 + .0021)), R=rot("z", rng.normal(0, .35)))
            for i in range(2):
                one += slab((.0085, .052, D - .004), "poplar", (s * (W / 2 - .004), .045 + i * .066, 0))
            for t in (-1, 1):
                one += K.extrude(np.array([(0, 0), (.030, 0), (0, .030)]) * [-s, -t], 0, H + .012, "poplar_end", r=0, axis="y", t=(s * (W / 2 - .009), 0, t * (D / 2 - .001)))
        for i in range(5):
            one += slab((W - .012, .004, .048), "poplar", (rng.normal(0, .003), .010, (i - 2) * .059))
        res += xf(one, rot("y", k * 7.0), (k * .018, y0, k * -.012))
    R = rot("y", 7.0); spots = [(x, z) for x in np.linspace(-.185, .185, 5) for z in (-.095, 0, .095)]; rng.shuffle(spots)
    for i, (x, z) in enumerate(spots[:11]):
        r = rng.uniform(.036, .042); p = R @ np.array([x + rng.normal(0, .006), H + .012 + .014 + r + (.030 if i > 8 else 0), z + rng.normal(0, .005)]) + (.018, 0, -.012); res += xf(ball((0, 0, 0), r, "orange", 10, 6, .95), rot((rng.normal(), rng.normal(), rng.normal()), rng.uniform(0, 180)), p)
    return res, {}


def bag(L):
    """A black rubbish bag, tied, sagging on the pavement."""
    far = L > 0; rng = np.random.default_rng(4); f = rng.uniform(0, 6, 9); n, m = (8, 5) if far else (36, 16); t = np.linspace(0, 1, m + 1); r = np.interp(t, [0, .04, .16, .42, .68, .82, .88, .93, 1], [0, .21, .275, .285, .205, .070, .026, .05, .070]); y = np.interp(t, [0, .04, .16, .42, .68, .82, .88, .93, 1], [.004, .004, .045, .165, .325, .415, .450, .480, .515])
    def folds(A, Y):
        k = np.interp(Y, [0, .05, .25, .42, .50, .56], [.0, .5, .6, 1, .35, 1.0]); return .045 * np.sin(2 * A + f[0]) * np.interp(Y, [0, .02, .2, .45], [0, 1, 1, 0]) + k * (.019 * np.sin(5 * A + f[1] + Y * 9) + .010 * np.sin(9 * A + f[2] - Y * 14) + .006 * np.sin(17 * A + f[3] + Y * 21))
    c = turn_smooth(np.stack([r, y], 1), "bag_black", n, wobble=lambda A, Y: folds(A, Y) * np.clip(np.interp(Y, y[1:], r[1:]) / .08, 0, 1)); return moved(c, lambda P: P + np.stack([.05 * np.clip(P[:, 1] / .56, 0, 1) ** 2, 0 * P[:, 0], .03 * np.sin(P[:, 1] * 6)], 1)), {}
