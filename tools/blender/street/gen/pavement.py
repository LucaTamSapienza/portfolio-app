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
def lived(S):
    """Everything that stands or lies on the pavement and is nobody's furniture."""
    g, plan, bag, rng = S.g, S.plan, S.bag, np.random.default_rng(1962); walk = plan.areas["sidewalk"]; top = lambda q: float(plan.y(*q)) + .11 * float(g.fall(np.asarray(q)[None])[0]) + float(g.heave(*q)); on = lambda q, r=.3: walk.buffer(-r).contains(Point(*q)) and not plan.holes.buffer(1.5).contains(Point(*q))
    def frame(q): r = min(plan.roads.values(), key=lambda r: abs(r.project(q[None])[1][0]) - r.width / 2); (s,), (o,) = r.project(q[None]); t = unit(r.at(min(r.length, s + .5), o)[0] - r.at(max(0, s - .5), o)[0]); return r, s, o, t
    def mend(q, t, w, l, tone):
        """A trench filled again. The saw went straight, the asphalt around it broke away: no side is a line, no corner is square. Whoever closed it ran a brush of
        bitumen along the joint, and the joint is what one sees. A phone gets a plain sheet of four corners. They go block by block: a packed piece has 16 thousand steps
        from end to end, and in one as long as the street the seven millimetres between the patch and the brush are less than a step."""
        n = np.array([t[1], -t[0]]); a, b = l / 2, w / 2; k = rng.uniform(.04, .16, 8); C = np.array([(-a + k[0], -b), (a - k[1], -b), (a, -b + k[2]), (a, b - k[3]), (a - k[4], b), (-a + k[5], b), (-a, b - k[6]), (-a, -b + k[7])]); C[:, 1] += C[:, 0] * rng.normal(0, .035)
        at = lambda Q: q + Q[:, :1] * t + Q[:, 1:] * n; lift = lambda Q, h: np.array([v3(p[0], top(p) + h, p[1]) for p in at(Q)]); L = lambda Q: Q + [a + .2, b + .25]; ch = bag.atlas.chart(l + .4, w + .5, 8)
        def fan(name, Q, h, tint):
            from .ground import earclip
            m = max(2, round(l / .45)); V, F = earclip(Polygon(Q).buffer(0)) if m < 3 else (None, None); parts_ = [Polygon(Q).buffer(0)] if m < 3 else [g for i in range(m) for g in [Polygon(Q).buffer(0).intersection(Polygon([(-a - .2 + (l + .4) * i / m, -b - 1), (-a - .2 + (l + .4) * (i + 1) / m, -b - 1), (-a - .2 + (l + .4) * (i + 1) / m, b + 1), (-a - .2 + (l + .4) * i / m, b + 1)]))] if g.area > .001]
            for g in (z for p in parts_ for z in getattr(p, "geoms", [p]) if z.geom_type == "Polygon" and z.area > .0008):
                V, F = earclip(g); V = np.asarray(V, float); F = np.asarray(F); P = lift(V, h); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])[:, 1] < 0; F = np.where(c[:, None], F[:, ::-1], F); bag.add(name, "cement", P, UP, F, P[:, [0, 2]], tint, (0, .5, 0, 0), L(V), ch)
        fan("lite_patch", C[[0, 1, 4, 5]], .006, (*tone, .7))
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([C, C[:1]]), axis=0).T))]; m = int(d[-1] / .12); s_ = np.linspace(0, d[-1], m, endpoint=False); loop = np.vstack([C, C[:1]]); Q = np.stack([np.interp(s_, d, loop[:, 0]), np.interp(s_, d, loop[:, 1])], 1); out = Q / np.maximum(1e-6, np.linalg.norm(Q / [a, b], axis=1))[:, None] / [a, b]; out /= np.linalg.norm(out, axis=1)[:, None]
        slow = np.interp(np.arange(m), np.arange(0, m + 6, 5), rng.normal(0, 1, len(np.arange(0, m + 6, 5)))); slow[-3:] = slow[-3:] * [.7, .4, .2] + slow[0] * np.array([.3, .6, .8]); Q = Q + out * (slow * .022 + rng.normal(0, .007, m))[:, None]; own = f"rich_{S.chunk([q])}patch"; fan(own, Q, .006, (*tone, .7))
        if rng.random() < .65:      # the brush: three fingers wide, thinner where it ran dry. Wider than this it is the outline of a drawing
            wd = np.clip(.016 + .007 * np.interp(np.arange(m), np.arange(0, m + 4, 3), rng.normal(0, 1, len(np.arange(0, m + 4, 3)))) + rng.normal(0, .002, m), .004, .034); A, B = Q + out * wd[:, None], Q - out * wd[:, None] * rng.uniform(.6, 1.1, m)[:, None]; P = np.vstack([lift(A, .0135), lift(B, .0135)]); i = np.arange(m); j = (i + 1) % m; F = np.concatenate([np.stack([i, j, j + m], 1), np.stack([i, j + m, i + m], 1)]); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])[:, 1] < 0; F = np.where(c[:, None], F[:, ::-1], F)
            bag.add(own, "cement", P, UP, F, P[:, [0, 2]], (.125, .123, .12, .8), (0, .2, 0, 0), L(np.vstack([A, B])), ch)
    def crack(q, a, l):
        """Asphalt lets go in a wedge: open where it starts, closed where it ends, chipped by every stone it goes around, with thinner ones that leave from it. As a thread of
        one width it was drawn with a felt pen."""
        P = []; p = np.array(q, float)
        for _ in range(int(l / .11)):
            P.append(p); a += rng.normal(0, .33); p = p + np.array([np.sin(a), np.cos(a)]) * .11
            if not on(p, .02): break
        if len(P) < 3: return
        r = np.random.default_rng(int(abs(q[0]) * 7919 + abs(q[1]) * 104729)); wide = rng.uniform(.0035, .0062)
        def split(P, w0, w1, deep=0):
            P = np.array(P); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(5, int(d[-1] / .034)); x = np.linspace(0, d[-1], n); C = np.stack([np.interp(x, d, P[:, k]) for k in (0, 1)], 1); t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.stack([-t[:, 1], t[:, 0]], 1)
            C = C + m * (r.normal(0, .0052, n) + np.interp(x, np.arange(0, d[-1] + .2, .09), r.normal(0, .013, len(np.arange(0, d[-1] + .2, .09)))))[:, None]; w = np.linspace(w0, w1, n) * np.interp(x, np.arange(0, d[-1] + .4, .19), r.uniform(.45, 1.5, len(np.arange(0, d[-1] + .4, .19)))); w[-1] = .0002
            Q = np.vstack([C + m * (w * r.uniform(.5, 1.5, n))[:, None], C - m * (w * r.uniform(.5, 1.5, n))[:, None]]); V = np.array([v3(z[0], top(z) + .0045, z[1]) for z in Q]); i = np.arange(n - 1); F = np.concatenate([np.stack([i, i + 1, i + 1 + n], 1), np.stack([i, i + 1 + n, i + n], 1)]); c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 1] < 0; F = np.where(c[:, None], F[:, ::-1], F)
            k = np.tile(np.clip(1.5 - w / wide, .75, 1.35), 2)[:, None]; bag.add(S.chunk([q]), "prop", V, UP, F, V[:, [0, 2]], np.concatenate([k * [.135, .125, .117], np.full((2 * n, 1), .5)], 1), (.98, 0, 0, 0))
            if deep < 2 and d[-1] > .5:      # where it gives way again
                for at in r.choice(np.arange(2, len(P) - 1), min(len(P) - 3, int(r.integers(1, 3))), replace=False) if len(P) > 4 else ():
                    b = float(np.arctan2(*(P[at] - P[at - 1]))) + r.choice([-1, 1]) * r.uniform(.6, 1.25); z = P[at]; B = [z]
                    for _ in range(int(d[-1] * r.uniform(.18, .42) / .07)): b += r.normal(0, .3); z = z + np.array([np.sin(b), np.cos(b)]) * .07; B.append(z)
                    len(B) > 2 and on(B[-1], .02) and split(B, np.interp(at, np.arange(len(P)), np.linspace(w0, w1, len(P))) * .62, .0009, deep + 1)
        split(P, wide, .0011)
    def earth(q, t):
        """What a pavement leaves to a tree: earth that the roots have raised around the trunk, trodden at the rim, with the needles of last summer on it. It follows the swelling
        of the pavement a hand at a time: laid flat, the asphalt came up through it."""
        from .skin import noise
        n = np.array([t[1], -t[0]]); m = 13; u = np.linspace(-1, 1, m) * PIT; B, A = np.meshgrid(u, u); r = np.hypot(A, B); X, Z = q[0] + A * t[0] + B * n[0], q[1] + A * t[1] + B * n[1]; rise = .030 + .085 * np.exp(-(np.maximum(r - .22, 0) / .17) ** 2) + .034 * (noise(X * 4.7, Z * 4.7, 7) - .5)
        P = np.stack([X, np.vectorize(lambda a, b: top(np.array([a, b])))(X, Z) + rise, Z], -1); N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=-1)[..., None]; N *= np.sign(N[m // 2, m // 2, 1]); i, j = (k.ravel() for k in np.meshgrid(range(m - 1), range(m - 1), indexing="ij")); k = i * m + j; F = np.concatenate([np.stack([k, k + m, k + m + 1], 1), np.stack([k, k + m + 1, k + 1], 1)]); V = P.reshape(-1, 3); F = F if np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]])[1] > 0 else F[:, ::-1]
        bag.add("patch", "dirt", V, N.reshape(-1, 3), F, V[:, [0, 2]], (.50, .41, .33, .95), (0, .9, 0, 0), np.stack([A, B], -1).reshape(-1, 2) + PIT, bag.atlas.chart(2 * PIT, 2 * PIT, 12))
        for i in range(7): a = i * 2.4 + rng.normal(0, .3); d = .31 + .22 * (i / 6); p = q + np.array([np.sin(a), np.cos(a)]) * d; w = rng.uniform(.34, .5); S.lay(("needles", "pine", "drift")[i % 3], *p, rng.uniform(0, 6), w, w, lift=top(p) - float(plan.y(*p)) + .062 + .0015 * i)
    def drift(a, y, yaw, w, l):
        """Pine needles combed one way by the water that left them there: a picture of them, cut out. Modelled, they were sticks on a brown paper bag."""
        S.lay(rng.choice(["needles", "drift", "pine"], p=[.55, .3, .15]), *a, yaw, w, l, lift=y - float(plan.y(*a)) + .008 + rng.random() * .003)
    for q in g.trees:      # a square of earth, four stones that the roots have pushed out of line
        r, s, o, t = frame(q); n = np.array([t[1], -t[0]]); ch = S.chunk([q]); earth(q, t)
        for d, e in ((t, n), (-t, n), (n, t), (-n, t)):
            c = q + d * (PIT + .05); a = v3(*(lambda p: (p[0], top(p), p[1]))(c - e * PIT)); b = v3(*(lambda p: (p[0], top(p), p[1]))(c + e * PIT)); U = unit(b - a); k = rng.uniform(.58, .74); bag.box(ch, "kerb", (a + b) / 2 + UP * rng.uniform(-.015, .022), U, unit(UP + U * rng.normal(0, .03)), np.cross(U, UP), (2 * PIT + (.2 if d @ t else -.0), .16, .10), bevel=.014, tint=(k, k * .97, k * .92, .8), mask=(0, .5, 0, .4), dens=7, faces="ulrfb")
        for _ in range(rng.integers(4, 7)): a = rng.uniform(0, 6.28); crack(q + np.array([np.sin(a), np.cos(a)]) * PIT * 1.25, a, rng.uniform(.7, 2.4))
        for _ in range(5): p = q + rng.uniform(-.5, .5, 2); k = int(rng.integers(2)); S.parts.place(f"{'dry' if k else 'grass'}{k}", __import__("gen.green", fromlist=["tuft"]).tuft("dry" if k else "grass", 60 + k, 4), v3(p[0], top(p), p[1]), rng.uniform(0, 6), rng.uniform(.35, .8), "#ffffff", rng.random())
        for _ in range(9): u, sg = rng.normal(0, 2.6), np.sign(o); e = r.width / 2; f = rng.choice([e - .16, e + .30, e + (r.walkL if sg > 0 else r.walkR) - .22], p=[.5, .2, .3]); a = r.at(np.clip(s + u, 1, r.length - 1), sg * f)[0]; y = top(a) if f > e else float(plan.y(*a)); plan.holes.buffer(1).contains(Point(*a)) or drift(a, y, float(np.arctan2(*t)) + rng.normal(0, .12), rng.uniform(.26, .30) if f < e else rng.uniform(.4, .75), rng.uniform(.8, 1.7))
    for p in plan.d["props"]:
        if p["type"] in ("lamp", "sign_no"): q = np.array([p["x"], p["z"]]); k = 1 if p["type"] == "lamp" else .55; on(q, 0) and S.parts.place("collar", collar, v3(q[0], top(q), q[1]), rng.uniform(0, 3), (k, k, k), "#ffffff", rng.random())
    near = lambda q, d: any(np.linalg.norm(q - t) < d for t in g.trees)
    for r in plan.roads.values():
        for sg, w in ((1, r.walkL), (-1, r.walkR)):
            if w < 1: continue
            spot = lambda d, k: r.at(float(np.clip(d, .5, r.length - .5)), sg * (r.width / 2 + w * k))[0]
            for d in np.arange(rng.uniform(4, 9), r.length - 3, 11.0):      # the gas, the water, the telephone: each dug on its own
                q = spot(d + rng.uniform(-3, 3), rng.uniform(.35, .7)); l, m = rng.uniform(.7, 3.6), rng.uniform(.45, .9); k = rng.choice([.42, .465, .51]) * rng.uniform(.92, 1.08)
                if on(q, .5) and not near(q, 2.4) and g.fall(np.array([q + frame(q)[3] * k_ for k_ in np.linspace(-l / 2 - .5, l / 2 + .5, 7)])).min() > .985: mend(q, frame(q)[3], min(m, w - .5), l, (k, k * .985, k * .955))
            for d in np.arange(rng.uniform(6, 14), r.length - 3, 23.0):
                q = spot(d + rng.uniform(-4, 4), rng.uniform(.3, .7)); t = frame(q)[3]; big = rng.random() < .4
                if on(q, .35) and not near(q, 1.8): S.lay(1 if big else 3, *q, float(np.arctan2(*t)), *((.72, .72) if big else (.30, .30)), lift=top(q) - float(plan.y(*q)) + .012)
            for d in np.arange(rng.uniform(2, 6), r.length - 3, 7.5): q = spot(d + rng.uniform(-3, 3), rng.uniform(.2, .9)); on(q, .1) and crack(q, rng.uniform(0, 6.28), rng.uniform(.8, 3.2))
            for d in np.arange(rng.uniform(2, 5), r.length - 3, 6.0):      # leaves against the foot of the wall
                q = spot(d + rng.uniform(-2, 2), .90); on(q, .05) and S.lay(int(rng.choice([4, 5])), *q, float(np.arctan2(*frame(q)[3])) + np.pi / 2, .9, .7, lift=top(q) - float(plan.y(*q)) + .010)
    leavings(S, spot_=lambda r, d, sg, w, k: r.at(float(np.clip(d, .5, r.length - .5)), sg * (r.width / 2 + w * k))[0], on=on, top=top, frame=frame, near=near)
def butts(seed):
    """What people drop while they wait. The chewing gum is already in the shader of the pavement."""
    def b(p):
        rng = np.random.default_rng(700 + seed); add = lambda P, F, c, r=.95: p.b.add(p.n, "prop", P, UP, F, np.asarray(P)[:, [0, 2]], (*c, .5), (r, 0, 0, 0))
        for _ in range(8):
            c, a, l = v3(rng.normal(0, .34), 0, rng.normal(0, .13)), rng.uniform(0, 6.28), rng.uniform(.018, .04); d = v3(np.cos(a), 0, np.sin(a)); n = v3(-d[2], 0, d[0]) * .004
            for x0, x1, col in ((0, .02, (.70, .46, .24)), (.02, .02 + l, (.80, .78, .73))):
                A, B = c + d * x0, c + d * x1; P = [A - n, B - n, B + UP * .0078, A + UP * .0078, A + n, B + n]; add(P, [(0, 2, 1), (0, 3, 2), (3, 4, 5), (3, 5, 2)], np.array(col) * rng.uniform(.75, 1.05))
    return b
def paper(seed):
    """A receipt, a leaflet, a paper napkin: folded once, walked on twice."""
    def b(p):
        rng = np.random.default_rng(800 + seed); w, h, col = ((.08, .19, (.80, .79, .75)), (.148, .21, (.72, .64, .42)), (.16, .16, (.82, .81, .78)))[seed % 3]; n = 5; u, v = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, n)); u, v = u.ravel(), v.ravel(); fold = rng.uniform(-.2, .2); y = .003 + .022 * np.abs(v - fold) * (v > fold) + .010 * rng.random(n * n) + .02 * np.maximum(0, u * v * 4 - .4); k = 1 - .10 * (np.abs(u) * 2) ** 3 * rng.random(n * n); P = np.stack([u * w * k, y, v * h * k], 1); F = [t for j in range(n - 1) for i in range(n - 1) for q in [j * n + i] for t in ((q, q + n, q + 1), (q + 1, q + n, q + n + 1))]
        T = [(*(np.array(col) * rng.uniform(.82, 1.02)), .5) for _ in P]; g = np.gradient(y.reshape(n, n)); N = np.stack([-g[1].ravel() / (w / 4), np.ones(n * n), -g[0].ravel() / (h / 4)], 1); N /= np.linalg.norm(N, axis=1)[:, None]; p.b.add(p.n, "prop", P, N, F, P[:, [0, 2]], T, (.92, 0, 0, .1))
    return b
def leavings(S, spot_, on, top, frame, near):
    """Ends of cigarettes where people stop, paper where the wind stops, needles and leaves against the foot of the wall and in the gutter. Only a computer counts them (`litter…` in spare.ts)."""
    rng = np.random.default_rng(2002); plan = S.plan; put = lambda n, b, q, y=None: S.parts.place(n, b, v3(q[0], (top(q) if y is None else y) + .001, q[1]), rng.uniform(0, 6.28), 1, "#ffffff", rng.random())
    for r in plan.roads.values():
        for sg, w in ((1, r.walkL), (-1, r.walkR)):
            if w < 1: continue
            for d in np.arange(rng.uniform(1, 4), r.length - 2, 6.4): q = spot_(r, d + rng.uniform(-1.8, 1.8), sg, w, rng.choice([.12, .85, .5], p=[.4, .3, .3])); v = int(rng.integers(3)); on(q, .1) and put(f"litter_butts{v}", butts(v), q)
            for d in np.arange(rng.uniform(3, 9), r.length - 2, 12.0): q = spot_(r, d + rng.uniform(-4, 4), sg, w, rng.choice([.10, .92, .6], p=[.4, .4, .2])); v = int(rng.integers(3)); on(q, .08) and put(f"litter_paper{v}", paper(v), q)
            S.desk = "rich_"
            for d in np.arange(rng.uniform(1, 2), r.length - 2, 1.7):      # in long drifts, not one by one: where there is one there is the next
                if np.sin(d * .31 + sg) + .6 * np.sin(d * .13) < -.15: continue
                q = spot_(r, d + rng.uniform(-.4, .4), sg, w, .93); k = rng.choice(["needles", "drift", "pine"], p=[.45, .35, .2]); on(q, .03) and S.lay(k, *q, float(np.arctan2(*frame(q)[3])) + (np.pi / 2 if sg > 0 else -np.pi / 2), rng.uniform(.9, 1.5), rng.uniform(.35, .7), lift=top(q) - float(plan.y(*q)) + .008 + rng.random() * .003)
            S.desk = ""
    for (c, _), parts in S.bag.items.items():      # 14 bits from end to end is what `pack.mjs` keeps: the brush lies seven millimetres over its patch, and has to stay there
        P = np.vstack([x[0] for x in parts]); step = float(np.ptp(P, axis=0).max()) / 2 ** 14
        if c.startswith("rich_") and c.endswith("patch") and step > .0045: raise SystemExit(f"pavement: {c} is {step * 2 ** 14:.0f} m long, packed it moves by {step * 1000:.0f} mm and its layers become one")
def drain(v):
    """A metre of the iron grating that keeps the rain of the hill out of the tunnel. Nobody has cleaned it: the iron is rust and tyre dust, and half of its slots are full of earth.
    As clean metal it gave back the sky, nine metres of pale line drawn across the road."""
    def b(p):
        rng = np.random.default_rng(70 + v); p.quad((-.5, .000, .17), v3(1, 0, 0), v3(0, 0, -1), 1, .34, tint=(.02, .02, .022), own=0, rough=1)
        for z in (-.17, .17): p.box((0, .002, z), (1, .03, .035), tint=tuple(np.array((.098, .083, .070)) * rng.uniform(.8, 1.15)), own=0, rough=.95, metal=0, faces="ufb")
        full = np.interp(np.arange(14), np.arange(0, 18, 3), rng.uniform(0, 1, 6))
        for k in range(14):
            x = -.5 + (k + .5) / 14; p.box((x, .001, 0), (.034, .022, .32), tint=tuple(np.array((.090, .074, .062)) * rng.uniform(.75, 1.2)), own=0, rough=.95, metal=0, faces="ulr")
            if full[k] > .42: l = .32 * min(1, .3 + full[k] * .8); p.quad((x + 1 / 28 - .02, .006, rng.uniform(-.5, .5) * (.32 - l) + l / 2), v3(1, 0, 0), v3(0, 0, -1), .04, l, tint=tuple(np.array((.120, .098, .070)) * rng.uniform(.8, 1.25)), own=0, rough=1)
    return b
def drains(S):
    """The grating, and the concrete it was set in: poured by hand between two roads that were there before, it ends where it ends. That is what covers the line between the street and the tunnel."""
    from .ground import earclip
    for B in S.plan.bores:
        n = 9; rng = np.random.default_rng(int(abs(B.p0[0] * 5 + B.p0[1] * 11)) + 3)
        for k in range(n): q, a = B.at(-.42, (k - (n - 1) / 2) * 1.0); S.parts.place(f"drain{k * 2 % 3}", drain(k * 2 % 3), v3(q[0], float(S.plan.y(*q)) + .006, q[1]), a, 1, "#ffffff", .5)
        ch, X = f"mouth_{B.id}", np.arange(-4.30, 4.301, .10); m = len(X); wave = lambda c, k: np.interp(np.arange(m), np.arange(0, m + k, k), rng.normal(0, 1, len(np.arange(0, m + k, k)))) * c
        for near, far, tone, lift in ((-.245, .17 + wave(.07, 9) + wave(.035, 3) + rng.normal(0, .012, m), (.150, .138, .122), .009), (-.595, -.90 + wave(.10, 10) + wave(.045, 3) + rng.normal(0, .012, m), (.165, .155, .140), .008)):
            far = np.clip(far, .05, .42) if near > -.4 else np.clip(far, -1.25, -.70); P, L, T = [], [], []
            for r in (0, .5, 1):
                for i, x in enumerate(X): d = near + (far[i] - near) * r; q, _ = B.at(d, x); y = max(float(S.plan.y(*q)), B.y) if d < 0 else B.y; P.append(v3(q[0], y + (lift if r < 1 else .001), q[1])); L.append((x + 4.4, abs(d - near))); T.append((*np.array(tone) * (.86 + .22 * rng.random()) * (.8 if r == 0 else 1), .9))
            P, L = np.array(P), np.array(L); F = np.array([t for r in range(2) for i in range(m - 1) for k in [r * m + i] for t in ((k, k + 1, k + m + 1), (k, k + m + 1, k + m))]); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])[:, 1] < 0; F = np.where(c[:, None], F[:, ::-1], F); S.bag.add(ch, "cement", P, UP, F, P[:, [0, 2]], np.array(T), (0, .6, 0, 0), L, S.bag.atlas.chart(8.7, .7, 8))
        for _ in range(7): x = rng.choice([-1, 1]) * rng.uniform(1.6, 4.0); q, a = B.at(rng.uniform(-.75, -.2), x); S.lay(str(rng.choice(["drift", "silt"])), *q, a + np.pi / 2 + rng.normal(0, .15), rng.uniform(.6, 1.2), rng.uniform(.4, .7), .032)
def arcs(S):
    """The kerb goes round the corner: short stones, each a little turned."""
    g, rng = S.g, np.random.default_rng(17)
    for m, a, b in g.arcs:
        t0, t1 = np.arctan2(a[1], a[0]), np.arctan2(b[1], b[0]); t1 = t0 + (t1 - t0 + np.pi) % (2 * np.pi) - np.pi; n = max(7, round(abs(t1 - t0) * CORNER / .30))      # short enough that the corner is a curve and not a polygon
        for k in range(n):
            q = [m + np.array([np.cos(t), np.sin(t)]) * (CORNER - .065) for t in (t0 + (t1 - t0) * (k + .01) / n, t0 + (t1 - t0) * (k + .99) / n)]; A, B = (v3(p[0], float(S.plan.y(*p)) + .11 * float(g.fall(np.asarray(p)[None])[0]), p[1]) for p in q); U = unit(B - A); W = unit(v3(*(lambda c: (c[0], 0, c[1]))((q[0] + q[1]) / 2 - m))); U = U if np.cross(U, UP) @ W > 0 else -U; c = rng.uniform(.62, .70); O, l, uv = (A + B) / 2 + UP * (rng.uniform(-.004, .006) + .004 - .13), np.linalg.norm(B - A), rng.uniform(0, 9, 2); t = (c, c * .98, c * .95, rng.uniform(.3, .8)); S.bag.box(S.chunk([m]), "kerb", O, U, UP, W, (l, .26, .15), bevel=.02, tint=t, mask=(0, .6, 0, rng.random()), dens=8, faces="u", uv0=uv); g.face(S.chunk([m]), "kerb", O + W * .075, U, UP, W, l / 2, .15, .02, t, rng.random(), uv)
