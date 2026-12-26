"""The street behind the square of the Colosseum: a road with its two pavements and a row of houses, seen from a hundred metres and never from nearer.
The road takes real light from the lamps that stand along it, at one texel a metre and a half: a pool every thirty metres, which is all one reads of a street from there.
The houses are the same painted fronts as the rest of the city, but shoulder to shoulder, with their feet in the ground. Where it goes is written in the plan (zone `corso`)."""
import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from .mesh import UP, hexrgb, unit, v3

BASE = .06      # over the bare ground, and what is under it goes down a metre: from far away a street that hovers is a line of light under every car
def room(plan):
    """Where nothing else may stand: the road, and the plots of its houses."""
    Z = plan.d["zones"].get("corso")
    if not Z: return []
    return [LineString(l).buffer(Z["half"] + Z["walk"] + 1.5) for l in Z["lines"]] + [Polygon([(x + ux * i * w / 2 + nx * j * d / 2, z + uz * i * w / 2 + nz * j * d / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(3) for x, z, ux, uz, nx, nz, w, d, *_ in Z["houses"]]

def slab(S, c, U, W, size, tint, faces="lrfbud"): S.bag.box("farb", "far", c, U, UP, np.cross(U, UP), size, tint=(*np.clip(tint, 0, 1), 0), mask=(1, 0, 0, 0), faces=faces, lm=False)
SHOPS = [(.10, .13, .12), (.17, .075, .06), (.08, .09, .13), (.15, .13, .10), (.21, .19, .15)]      # signs nobody pays the light for at this hour
def front(S, o, U, W, wide, deep, floors, H, c, uv, rng):
    """What a front has standing out of it, on the side that looks at the square: a course at every floor, a head and a sill to each window where the paint has one, the signs of the shops.
    From a hundred metres a head of twenty centimetres is one pixel, but it is that pixel, lit from below, which says that there are windows and not holes."""
    pale = c * rng.uniform(1.2, 1.45); plain = rng.random() < .3;
    for f in range(2, floors): slab(S, o + UP * (f * 3.15 + .10), U, W, (wide + .22, .20, deep + .26), c * 1.16, "lrfbud")
    for f in range(1, floors):
        for i in range(int(round(wide / 3))):
            a = o + U * (-wide / 2 + 3 * i + 1.5) + W * (deep / 2 + .07) + UP * (f * 3.15 + 1.76); slab(S, a - UP * .84, U, W, (1.42, .16, .22), pale, "lrfud")
            if not plain or f == 1: slab(S, a + UP * .86, U, W, (1.42 if f > 1 else 1.62, .20 if f > 1 else .28, .24), pale, "lrfud")
            if not plain: [slab(S, a + U * s * .60, U, W, (.14, 1.6, .12), pale * .94, "lrf") for s in (-1, 1)]
    i = int(rng.integers(2))
    while i * 3 + 3 <= wide:      # not every door is a shop, and no two signs are as long
        n = int(rng.integers(1, 3)); w = min(n * 3, wide - i * 3) - rng.uniform(.4, .9)
        if rng.random() < .7: slab(S, o + U * (-wide / 2 + i * 3 + w / 2 + .3) + W * (deep / 2 + .12) + UP * rng.uniform(2.75, 2.95), U, W, (w, rng.uniform(.5, .75), .20), np.array(SHOPS[int(rng.integers(len(SHOPS)))]) * rng.uniform(.8, 1.3), "lrfud")
        i += n + int(rng.random() < .4)
def setback(S, o, U, W, wide, deep, c, uv, seed, rng):
    """Two houses in five gave up their tiles for a floor more, a step behind the line of the street, with a terrace in front of it."""
    if rng.random() > .42: return False
    a, b = wide - 3, deep - 4.4; m = o + UP * .37
    for z in (deep / 2 + .12, -deep / 2 - .12): slab(S, m + W * z + UP * .42, U, W, (wide + .3, .84, .16), c * 1.05)
    for x in (wide / 2 + .06, -wide / 2 - .06): slab(S, m + U * x + UP * .42, U, W, (.16, .84, deep + .2), c * 1.05)
    S.bag.box("farb", "far", m, U, UP, np.cross(U, UP), (wide + .2, .06, deep + .2), tint=(.30, .27, .24, 0), mask=(1, 0, 0, 0), faces="u", lm=False)
    S.bag.box("far", "far", m + UP * 1.575, U, UP, np.cross(U, UP), (a, 3.15, b), tint=(*np.clip(c * 1.08, 0, 1), seed), mask=(0, ((uv[1] + 3.15) % 32) / 32, 0, 0), faces="lrfb", lm=False, uv0=uv)
    slab(S, m + UP * 3.25, U, W, (a + .9, .22, b + 1.0), c * .9)
    x = rng.uniform(-.3, .3) * a; slab(S, m + U * x + UP * 4.1, U, W, (2.2, 1.6, 2.4), c * .8, "lrfbu")
    return True

def build(S, A, base):
    from . import far
    Z = S.plan.d["zones"].get("corso")
    if not Z: return
    bag, rng = S.bag, np.random.default_rng(1870); h, w = Z["half"], Z["walk"]; ground = lambda x, z: far.ground_y(S, x, z, base)
    for l in Z["lines"]:
        q = np.asarray(l, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; n = np.stack([-g[:, 1], g[:, 0]], 1); y = np.array([max(ground(*(p + k * m)) for k in (-h - w, 0, h + w)) for p, m in zip(q, n)]) + BASE; y = np.convolve(np.pad(y, 2, mode="edge"), np.ones(5) / 5, "valid")
        # across: down into the earth, pavement, kerb, road, kerb, pavement, and down again
        prof = [(-h - w, -1., 0), (-h - w, .13, 0), (-h - .16, .13, 0), (-h - .16, .13, 1), (-h, .13, 1), (-h, 0, 1), (-h, 0, 2), (0, .05, 2), (h, 0, 2), (h, 0, 1), (h, .13, 1), (h + .16, .13, 1), (h + .16, .13, 0), (h + w, .13, 0), (h + w, -1., 0)]
        for a in range(0, len(q) - 1, 12):
            b = min(len(q) - 1, a + 12); ch = "farb" + S.chunk([q[(a + b) // 2]]); c = bag.atlas.chart(s[b] - s[a], 2 * (h + w) + 2, .7)
            for (o0, y0, k0), (o1, y1, k1) in zip(prof, prof[1:]):
                if k0 != k1: continue
                P, N, F, uv, T, L = [], [], [], [], [], []; up = unit(v3(0, 1, 0)) if abs(o1 - o0) > .01 else None
                for i in range(a, b + 1):
                    for o, e in ((o0, y0), (o1, y1)): p = q[i] + n[i] * o; P.append(v3(p[0], y[i] + e, p[1])); N.append(up if up is not None else v3(n[i][0], 0, n[i][1]) * (1 if o > 0 else -1) * (1 if e < 0 or y1 < 0 or y0 < 0 else -1)); uv.append((s[i], o + e)); L.append((s[i] - s[a], o + h + w + 1)); t = {0: (.50, .49, .47), 1: (.62, .60, .56), 2: (.30, .30, .31)}[k0]; T.append((*t, .5))
                for i in range(b - a): F += [(2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2)]
                P, F = np.array(P), np.array(F); f = np.cross(P[F[0, 1]] - P[F[0, 0]], P[F[0, 2]] - P[F[0, 0]]); F = F if f @ N[0] > 0 else F[:, ::-1]
                bag.add(ch, "cement", P, N, F, uv, T, (.2, 0, 0, .3), L, c)
    own = np.random.default_rng(1871)
    for x, z, ux, uz, nx, nz, wide, deep, floors, col in Z["houses"]:
        U, W = v3(ux, 0, uz), v3(nx, 0, nz); H = floors * 3.15 + .9; y = min(ground(x + ux * i * wide / 2 + nx * j * deep / 2, z + uz * i * wide / 2 + nz * j * deep / 2) for i in (-1, 1) for j in (-1, 1)); y = min(y, ground(x, z)) + BASE + .13; c = np.array(hexrgb(col)) * rng.uniform(.68, .82); seed = rng.random(); uv = rng.integers(0, 40, 2) * np.array([3., 3.15])
        # the shader paints the windows; what is under the ground goes down a metre and a half, so that nowhere daylight comes in under a house
        for sg, ax, name in ((-1, W, "b"), (1, W, "f"), (1, U, "r"), (-1, U, "l")): bag.box("far", "far", v3(x, y + H / 2, z), U, UP, np.cross(U, UP), (wide, H, deep), tint=(*np.clip(c, 0, 1), seed), mask=(0, ((uv[1] + H) % 32) / 32, 0, 0), faces=name, lm=False, uv0=uv)
        bag.box("farb", "far", v3(x, y - .55, z), U, UP, np.cross(U, UP), (wide + .12, 2.5, deep + .12), tint=(*np.clip(c * [.56, .56, .58], 0, 1), 0), mask=(1, 0, 0, 0), faces="lrfbu", lm=False); bag.box("farb", "far", v3(x, y + 3.55, z), U, UP, np.cross(U, UP), (wide + .16, .26, deep + .24), tint=(*np.clip(c * 1.16, 0, 1), 0), mask=(1, 0, 0, 0), faces="lrfbu", lm=False)
        bag.box("farb", "far", v3(x, y + H + .15, z), U, UP, np.cross(U, UP), (wide + .7, .45, deep + .9), tint=(*np.clip(c * .95, 0, 1), 0), mask=(1, 0, 0, 0), faces="lrfbd", lm=False); front(S, v3(x, y, z), U, W, wide, deep, floors, H, c, uv, own)
        if not setback(S, v3(x, y + H, z), U, W, wide, deep, c, uv, seed, own): far.hipped(S, v3(x, y + H + .32, z), U, W, wide, deep, rng)
        S.__dict__.setdefault("eaves", [])
    walls = unary_union([p for p in room(S.plan)]); wrong = [r.id for r in S.plan.roads.values() if walls.intersects(r.ribbon(-r.width / 2 - 1, r.width / 2 + 1))]
    if wrong: raise SystemExit(f"corso: it runs into {wrong}")
    print(f"   corso: {sum(LineString(l).length for l in Z['lines']):.0f} m of street, {len(Z['houses'])} houses")
