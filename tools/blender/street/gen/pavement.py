"""What sixty years do to a pavement: pines that lift it, corners cut round, kerbs brought down for a gate, men who dig and mend."""
import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from .mesh import UP, v3, unit, hexrgb
from . import parts as K

PIT = .62        # half of the square of earth left around a trunk
CORNER = 1.7     # radius of a corner between two streets

def pines(plan):
    walk = plan.areas.get("sidewalk"); return [np.array([p["x"], p["z"]]) for p in plan.d["props"] if p["type"] == "pine" and walk.buffer(.3).contains(Point(p["x"], p["z"]))]
def heave(trees):
    """Roots swell under the slabs, in three or four directions, most of all beside the pit."""
    def f(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float); y = np.zeros(np.broadcast(x, z).shape)
        for i, t in enumerate(trees): dx, dz = x - t[0], z - t[1]; d = np.hypot(dx, dz); a = np.arctan2(dx, dz); y = y + .062 * np.exp(-(np.maximum(d - .7, 0) / .85) ** 2) * np.clip(.42 + .58 * np.cos(3 * a + i * 1.9) + .25 * np.sin(5 * a + i), 0, 1.2)
        return y
    return f
def corners(plan):
    """Cuts every corner between two streets round. Returns the middles of the arcs: (centre, from, to)."""
    roads = list(plan.roads.values()); arcs, bits = [], []
    for r in roads:
        for q in roads:
            if q is r or not (r.walkL or r.walkR): continue
            body = q.ribbon(-q.width / 2, q.width / 2)
            for end in (0, 1):
                along = lambda d: d if end == 0 else r.length - d
                if not body.contains(Point(*r.at(along(.05), 0)[0])): continue
                for sg in (-1, 1):
                    d = next((d for d in np.arange(0, 9, .02) if not body.contains(Point(*r.at(along(d), sg * r.width / 2)[0]))), None)
                    if d is None: continue
                    C = r.at(along(d), sg * r.width / 2)[0]; t2 = unit(r.at(along(d + .8), sg * r.width / 2)[0] - C); (s,), (o,) = q.project(C[None]); side = np.sign(o) * q.width / 2; t1 = unit(q.at(s + .5, side)[0] - q.at(s - .5, side)[0]); t1 = t1 if t1 @ (C - r.at(along(d), 0)[0]) > 0 else -t1
                    m = C + (t1 + t2) * CORNER; bits.append(Polygon([C - (t1 + t2) * .02, C + t1 * CORNER, m, C + t2 * CORNER]).difference(Point(*m).buffer(CORNER, 32))); arcs.append((m, -t2, -t1))
    if bits: cut = unary_union(bits); a = plan.areas; a["sidewalk"] = a["sidewalk"].difference(cut); a["asphalt"] = unary_union([a["asphalt"], cut.buffer(.006)])
    return arcs
def drives(plan):
    """Pieces of kerb that a car climbs: in front of a gate, in front of a garage."""
    from .walls import doors
    from .flats import garages
    spots = [p for w in plan.d["walls"] if w["style"] == "garden" for p in doors(plan, w)] + [p for b in plan.d["buildings"] if b.get("shop") for p in garages(b)]; out = []
    for p in spots:
        r = min(plan.roads.values(), key=lambda r: abs(r.project(p[None])[1][0]) - r.width / 2); (s,), (o,) = r.project(p[None]); sg = np.sign(o); h = r.width / 2
        if (r.walkL if sg > 0 else r.walkR) and abs(o) - h < 8: out.append(r.ribbon(*sorted((sg * h, sg * (h + .22))), max(0, s - 1.45), min(r.length, s + 1.45)))
    return unary_union(out) if out else None

def collar(p): p.lathe([(.27, -.02), (.255, .035), (.20, .07), (.115, .085)], 12, tint=K.col("#8d877c"), rough=.95, own=0, grime=.8)
def needles(seed):
    """A drift of pine needles, brown and flat, combed one way by the water that left them there."""
    def b(p):
        rng = np.random.default_rng(seed); n = 13; a = np.linspace(0, 2 * np.pi, n + 1)[:-1]; r = .5 * rng.uniform(.6, 1.1, n); rim = np.stack([np.cos(a) * r, 0 * a + .003, np.sin(a) * r * .34], 1); mid = rim * [.5, 1, .5] + UP * .016; P = np.vstack([rim, mid, [[0, .024, 0]]]); F = []
        for i in range(n): j = (i + 1) % n; F += [(i, n + i, n + j), (i, n + j, j), (n + i, 2 * n, n + j)]
        T = [(*(np.array((.33, .235, .165)) * rng.uniform(.7, 1.1)), .5) for _ in P]; p.b.add(p.n, "prop", P, UP, F, P[:, [0, 2]], T, (.97, 0, 0, .15))
        for _ in range(74):
            c = v3(rng.normal(0, .27), 0, rng.normal(0, .10)); c[1] = .012 + .018 * np.exp(-(c[0] ** 2 + 6 * c[2] ** 2) * 9); d = unit(v3(1, rng.normal(0, .06), rng.normal(0, .55))) * rng.uniform(.05, .085); w = np.cross(unit(d), UP) * .0028; k = rng.uniform(.6, 1.25); p.b.add(p.n, "prop", [c - d - w, c - d + w, c + d], UP, [(0, 1, 2), (0, 2, 1)], (.3, .3), (.47 * k, .315 * k, .20 * k, .5), (.9, 0, 0, 0))
    return b

def lived(S):
    """Everything that stands or lies on the pavement and is nobody's furniture."""
    g, plan, bag, rng = S.g, S.plan, S.bag, np.random.default_rng(1962); walk = plan.areas["sidewalk"]; top = lambda q: float(plan.y(*q)) + .11 * float(g.fall(np.asarray(q)[None])[0]) + float(g.heave(*q)); on = lambda q, r=.3: walk.buffer(-r).contains(Point(*q)) and not plan.holes.buffer(1.5).contains(Point(*q))
    def frame(q): r = min(plan.roads.values(), key=lambda r: abs(r.project(q[None])[1][0]) - r.width / 2); (s,), (o,) = r.project(q[None]); t = unit(r.at(min(r.length, s + .5), o)[0] - r.at(max(0, s - .5), o)[0]); return r, s, o, t
    def sheet(q, t, w, l, mat, tint, lift, mask=(0, 0, 0, 0), jag=0.0):
        """A piece of ground laid over the ground, following it."""
        n = np.array([t[1], -t[0]]); m = max(2, round(l / .4)); P, L = [], []
        for i in range(m + 1):
            for e in (-1, 1): p = q + t * (i / m - .5) * l + n * e * (w / 2 + (rng.uniform(-jag, jag) if jag else 0)); P.append(v3(p[0], top(p) + lift, p[1])); L.append((i / m * l, (e + 1) / 2 * w))
        F = [f for i in range(m) for a in [2 * i] for f in ((a, a + 1, a + 3), (a, a + 3, a + 2))]; P = np.array(P); c = np.cross(P[F[0][1]] - P[F[0][0]], P[F[0][2]] - P[F[0][0]]); F = F if c[1] > 0 else [f[::-1] for f in F]; bag.add(S.chunk([q]), mat, P, UP, F, P[:, [0, 2]], tint, mask, L, bag.atlas.chart(l + .01, w + 2 * jag + .01, 8))
    def crack(q, a, l):
        P = []; p = np.array(q, float)
        for _ in range(int(l / .11)):
            P.append(v3(p[0], top(p) + .001, p[1])); a += rng.normal(0, .33); p = p + np.array([np.sin(a), np.cos(a)]) * .11
            if not on(p, .02): break
        if len(P) > 2: bag.tube(S.chunk([q]), "prop", P, rng.uniform(.004, .0075), 3, tint=(.13, .12, .115), mask=(.98, 0, 0, 0))
    for q in g.trees:      # a square of earth, four stones that the roots have pushed out of line
        r, s, o, t = frame(q); n = np.array([t[1], -t[0]]); ch = S.chunk([q]); sheet(q, t, 2 * PIT, 2 * PIT, "cement", (.235, .19, .15, .95), .022, (0, .9, 0, 0))
        for d, e in ((t, n), (-t, n), (n, t), (-n, t)):
            c = q + d * (PIT + .05); a = v3(*(lambda p: (p[0], top(p), p[1]))(c - e * PIT)); b = v3(*(lambda p: (p[0], top(p), p[1]))(c + e * PIT)); U = unit(b - a); k = rng.uniform(.58, .74); bag.box(ch, "kerb", (a + b) / 2 + UP * rng.uniform(-.015, .022), U, unit(UP + U * rng.normal(0, .03)), np.cross(U, UP), (2 * PIT + (.2 if d @ t else -.0), .16, .10), bevel=.014, tint=(k, k * .97, k * .92, .8), mask=(0, .5, 0, .4), dens=7, faces="ulrfb")
        for _ in range(rng.integers(4, 7)): a = rng.uniform(0, 6.28); crack(q + np.array([np.sin(a), np.cos(a)]) * PIT * 1.25, a, rng.uniform(.7, 2.4))
        for _ in range(5): p = q + rng.uniform(-.5, .5, 2); k = int(rng.integers(2)); S.parts.place(f"{'dry' if k else 'grass'}{k}", __import__("gen.green", fromlist=["tuft"]).tuft("dry" if k else "grass", 60 + k, 4), v3(p[0], top(p), p[1]), rng.uniform(0, 6), rng.uniform(.35, .8), "#ffffff", rng.random())
        for _ in range(9): u, sg = rng.normal(0, 2.6), np.sign(o); e = r.width / 2; f = rng.choice([e - .16, e + .30, e + (r.walkL if sg > 0 else r.walkR) - .22], p=[.5, .2, .3]); a = r.at(np.clip(s + u, 1, r.length - 1), sg * f)[0]; v = int(rng.integers(3)); y = top(a) if f > e else float(plan.y(*a)); plan.holes.buffer(1).contains(Point(*a)) or S.parts.place(f"needles{v}", needles(v), v3(a[0], y + .004, a[1]), float(np.arctan2(-t[1], t[0])) + rng.normal(0, .12), (rng.uniform(.8, 1.9), 1, rng.uniform(.7, 1.3)), "#ffffff", rng.random())
    for p in plan.d["props"]:
        if p["type"] in ("lamp", "sign_no"): q = np.array([p["x"], p["z"]]); k = 1 if p["type"] == "lamp" else .55; on(q, 0) and S.parts.place("collar", collar, v3(q[0], top(q), q[1]), rng.uniform(0, 3), (k, k, k), "#ffffff", rng.random())
    near = lambda q, d: any(np.linalg.norm(q - t) < d for t in g.trees)
    for r in plan.roads.values():
        for sg, w in ((1, r.walkL), (-1, r.walkR)):
            if w < 1: continue
            spot = lambda d, k: r.at(float(np.clip(d, .5, r.length - .5)), sg * (r.width / 2 + w * k))[0]
            for d in np.arange(rng.uniform(4, 9), r.length - 3, 11.0):      # the gas, the water, the telephone: each dug on its own
                q = spot(d + rng.uniform(-3, 3), rng.uniform(.35, .7)); l, m = rng.uniform(.7, 3.6), rng.uniform(.45, .9); k = rng.choice([.30, .36, .50]) * rng.uniform(.9, 1.1)
                if on(q, .5) and not near(q, 2.4) and g.fall(np.array([q + frame(q)[3] * k_ for k_ in np.linspace(-l / 2 - .5, l / 2 + .5, 7)])).min() > .985: sheet(q, frame(q)[3], min(m, w - .5), l, "cement", (k, k * .985, k * .96, .7), .006, (0, .5, 0, 0), .018)
            for d in np.arange(rng.uniform(6, 14), r.length - 3, 23.0):
                q = spot(d + rng.uniform(-4, 4), rng.uniform(.3, .7)); t = frame(q)[3]; big = rng.random() < .4
                if on(q, .35) and not near(q, 1.8): S.lay(1 if big else 3, *q, float(np.arctan2(*t)), *((.72, .72) if big else (.30, .30)), lift=top(q) - float(plan.y(*q)) + .012)
            for d in np.arange(rng.uniform(2, 6), r.length - 3, 7.5): q = spot(d + rng.uniform(-3, 3), rng.uniform(.2, .9)); on(q, .1) and crack(q, rng.uniform(0, 6.28), rng.uniform(.8, 3.2))
            for d in np.arange(rng.uniform(2, 5), r.length - 3, 6.0):      # leaves against the foot of the wall
                q = spot(d + rng.uniform(-2, 2), .90); on(q, .05) and S.lay(int(rng.choice([4, 5])), *q, float(np.arctan2(*frame(q)[3])) + np.pi / 2, .9, .7, lift=top(q) - float(plan.y(*q)) + .010)
def drain(p):
    """A metre of the iron grating that keeps the rain of the hill out of the tunnel."""
    p.quad((-.5, .002, .17), v3(1, 0, 0), v3(0, 0, -1), 1, .34, tint=(.02, .02, .022), own=0, rough=.95)
    for z in (-.17, .17): p.box((0, .006, z), (1, .03, .035), tint=(.20, .185, .17), own=0, rough=.5, metal=.5, faces="ufb")
    for k in range(14): p.box((-.5 + (k + .5) / 14, .005, 0), (.034, .022, .32), tint=(.17, .155, .145), own=0, rough=.45, metal=.6, faces="ulr")
def drains(S):
    for B in S.plan.bores:
        D = np.linspace(-.6, -7.4, 9); X = np.linspace(-3.6, 3.6, 5); P, C, F = [], [], []      # the last metres are cement, and the further in the more they have of the soot and of the lamps
        for i, d in enumerate(D):
            for x in X: q, _ = B.at(d, x); P.append(v3(q[0], float(S.plan.y(*q)) + .0035, q[1])); k = (1 - i / 8) ** 1.4; C.append((*(np.array((.215, .205, .20)) * (1 - k) + np.array((.31, .195, .06)) * k), .8))
        for i in range(8):
            for j in range(4): a = i * 5 + j; F += [(a, a + 1, a + 6), (a, a + 6, a + 5)]
        P = np.array(P); F = F if np.cross(P[1] - P[0], P[6] - P[0])[1] > 0 else [f[::-1] for f in F]; L = [(x + 3.6, -.6 - d) for d in D for x in X]; S.bag.add(S.chunk([P.mean(0)[[0, 2]]]), "cement", P, UP, F, P[:, [0, 2]], C, (0, .3, 0, 0), L, S.bag.atlas.chart(7.2, 6.8, 6))
        n = 9
        for k in range(n): q, a = B.at(-.42, (k - (n - 1) / 2) * 1.0); S.parts.place("drain", drain, v3(q[0], float(S.plan.y(*q)) + .006, q[1]), a, 1, "#ffffff", .5)
def arcs(S):
    """The kerb goes round the corner: short stones, each a little turned."""
    g, rng = S.g, np.random.default_rng(17)
    for m, a, b in g.arcs:
        t0, t1 = np.arctan2(a[1], a[0]), np.arctan2(b[1], b[0]); t1 = t0 + (t1 - t0 + np.pi) % (2 * np.pi) - np.pi; n = 7
        for k in range(n):
            q = [m + np.array([np.cos(t), np.sin(t)]) * (CORNER - .065) for t in (t0 + (t1 - t0) * (k + .01) / n, t0 + (t1 - t0) * (k + .99) / n)]; A, B = (v3(p[0], float(S.plan.y(*p)) + .11 * float(g.fall(np.asarray(p)[None])[0]), p[1]) for p in q); U = unit(B - A); W = unit(v3(*(lambda c: (c[0], 0, c[1]))((q[0] + q[1]) / 2 - m))); U = U if np.cross(U, UP) @ W > 0 else -U; c = rng.uniform(.5, .8); S.bag.box(S.chunk([m]), "kerb", (A + B) / 2 + UP * (rng.uniform(-.004, .006) + .004 - .13), U, UP, W, (np.linalg.norm(B - A), .26, .15), bevel=.018, tint=(c, c * .98, c * .93, rng.random()), mask=(0, .7, 0, rng.random()), dens=8, faces="uflr", uv0=rng.uniform(0, 9, 2))
