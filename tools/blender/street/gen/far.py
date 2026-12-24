"""What lies beyond the plan: the ground that carries on, the city in the haze, a line of pines. Few triangles, no lightmap."""
import numpy as np
from shapely.geometry import box as sbox, Polygon, Point
from shapely.ops import unary_union
from .mesh import UP, v3, unit, hexrgb

# how the city around looks: distance where it starts, spacing, storeys, how many plots are built, trees per hundred metres
AROUND = {
    "borgata": dict(near=34, step=30, floors=(4, 9), built=.42, pines=.5, colors=["#c9b08a", "#c79a72", "#b9ab97", "#cfc3ad", "#b98a6c", "#a99f92"]),
    "sanlorenzo": dict(near=9, step=19, floors=(4, 7), built=.96, pines=.05, colors=["#c98f5c", "#cfae72", "#c07f5c", "#c9b99a", "#b56f50", "#d0a878"]),
    "martes": dict(near=16, step=27, floors=(4, 7), built=.62, pines=.8, colors=["#cdbda2", "#c4a27e", "#b5a998", "#d3cabb", "#a87e62"]),
    "minerva": dict(near=18, step=30, floors=(4, 7), built=.66, pines=.5, colors=["#cbbfa8", "#b98d6e", "#c9b79a", "#a7775a"]),
    "colosseo": dict(near=30, step=26, floors=(3, 6), built=.5, pines=1.0, colors=["#c99a68", "#cfb07c", "#bf8a62", "#c9b998"]),
}

def ground(S, A):
    x0, z0, x1, z1 = S.plan.d["bounds"]; per = [(x, z0) for x in np.arange(x0, x1, 12)] + [(x1, z) for z in np.arange(z0, z1, 12)] + [(x, z1) for x in np.arange(x1, x0, -12)] + [(x0, z) for z in np.arange(z1, z0, -12)]; per = np.array(per, float); c = np.array([(x0 + x1) / 2, (z0 + z1) / 2]); y = S.plan.y(per[:, 0], per[:, 1]); base = float(np.median(y)); d = per - c; d /= np.linalg.norm(d, axis=1)[:, None]; k = len(per); P = []
    for off, f in ((0, 0), (25, .35), (90, .8), (260, 1), (700, 1)): q = per + d * off; P += [v3(a, h * (1 - f) + base * f - (.03 if off == 0 else .15), b) for (a, b), h in zip(q, y)]
    F = []
    for r in range(4):
        for i in range(k): a, b = r * k + i, r * k + (i + 1) % k; F += [(a, b, b + k), (a, b + k, a + k)]
    F = np.array(F); P = np.array(P); n = np.cross(P[F[0][1]] - P[F[0][0]], P[F[0][2]] - P[F[0][0]]); F = F if n[1] > 0 else F[:, ::-1]; S.bag.add("far", "land", P, UP, F, P[:, [0, 2]], (1, 1, 1, .5))
    return base

def city(S, A, base):
    rng = np.random.default_rng(sum(map(ord, S.plan.name))); x0, z0, x1, z1 = S.plan.d["bounds"]; near = A["near"]; st = A["step"]; keep = unary_union([r.ribbon(-r.width / 2 - near, r.width / 2 + near) for r in S.plan.roads.values()] + [Polygon(b["poly"]).buffer(6) for b in S.plan.d["buildings"]] + [Point(p["x"], p["z"]).buffer(16) for p in S.plan.d["portals"].values()] + ([sbox(-125, -85, 125, 85)] if S.plan.name == "colosseo" else [])); mouth = [(p["x"], p["z"], p["yaw"]) for p in S.plan.d["portals"].values()]
    turn = rng.uniform(-.2, .2); cs, sn = np.cos(turn), np.sin(turn); reach = 230; n = 0
    for gx in np.arange(x0 - reach, x1 + reach, st):
        for gz in np.arange(z0 - reach, z1 + reach, st):
            cx, cz = gx + rng.uniform(-.18, .18) * st, gz + rng.uniform(-.18, .18) * st; out = max(x0 - cx, cx - x1, z0 - cz, cz - z1, 0)
            if rng.random() > A["built"] * (1 if out < 120 else .8): 
                if rng.random() < A["pines"] and not keep.contains(Point(cx, cz)): S.parts.place(f"farpine{rng.integers(2)}", pine(int(rng.integers(2))), (cx, ground_y(S, cx, cz, base), cz), rng.uniform(0, 6), rng.uniform(.8, 1.35), "#ffffff", rng.random())
                continue
            w, d = st * rng.uniform(.55, .86), st * rng.uniform(.42, .72); a = turn + rng.choice([0, np.pi / 2]); U, W = v3(np.cos(a), 0, np.sin(a)), v3(-np.sin(a), 0, np.cos(a)); c = v3(cx, 0, cz); foot = Polygon([(c + U * i * w / 2 + W * j * d / 2)[[0, 2]] for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if keep.intersects(foot) or (S.only is not None and S.only.distance(foot) > 200): continue
            h = rng.integers(A["floors"][0], A["floors"][1] + 1) * 3.15 + 1; y = ground_y(S, cx, cz, base) - .5; col = np.array(hexrgb(rng.choice(A["colors"]))) * rng.uniform(.85, 1.08); uv = rng.integers(0, 40, 2) * 3.0
            S.bag.box("far", "far", v3(cx, y + h / 2, cz), U, UP, np.cross(U, UP), (w, h, d), tint=(*np.clip(col, 0, 1), rng.random()), mask=(0, 0, 0, 0), faces="lrfb", lm=False, uv0=uv); S.bag.box("far", "far", v3(cx, y + h + .1, cz), U, UP, np.cross(U, UP), (w, .4, d), tint=(.55, .5, .45, 0), mask=(1, 0, 0, 0), faces="u", lm=False)
            if rng.random() < .7: q = v3(cx, y + h + 1.2, cz) + U * rng.uniform(-.3, .3) * w; S.bag.box("far", "far", q, U, UP, np.cross(U, UP), (w * .22, 2.4, d * .4), tint=(*np.clip(col * .95, 0, 1), 0), mask=(1, 0, 0, 0), faces="lrfbu", lm=False)
            n += 1
    return n
def ground_y(S, x, z, base):
    x0, z0, x1, z1 = S.plan.d["bounds"]; out = max(x0 - x, x - x1, z0 - z, z - z1, 0); y = float(S.plan.y(np.clip(x, x0, x1), np.clip(z, z0, z1))); f = min(1, out / 100); return y * (1 - f) + base * f

def pine(seed):
    """A stone pine as a shape in the haze: bare trunk, flat crown in three clumps."""
    def b(p):
        rng = np.random.default_rng(seed); H = 13.0; G = (.17, .22, .12, .5)
        p.tube([(0, 0, 0), (.2, H * .4, 0), (0, H * .8, .2)], .28, 6, tint=(.33, .25, .2, .5), own=0, rough=.9)
        for k in range(5):
            c = (rng.uniform(-2.2, 2.2), H * .78 + rng.uniform(0, .9), rng.uniform(-2.2, 2.2)); r = rng.uniform(2.2, 3.3); p.lathe([(.05, -.5), (r * .7, -.35), (r, .1), (r * .8, .75), (r * .4, 1.2), (0.02, 1.35)], 9, c=c, tint=G, own=0, rough=.95, grime=0)
    return b
def build(S):
    A = AROUND[S.plan.name]; base = ground(S, A); return city(S, A, base)
