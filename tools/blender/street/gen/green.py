"""Leaves: hedges, creepers over walls, weeds where asphalt meets plaster. Cards with soft normals, material `leaf`."""
import numpy as np
from .mesh import UP, v3, unit
from . import parts as K

# cells of the leaf sheet (4 x 2): what each card shows
CELL = {"hedge": 0, "ivy": 1, "shrub": 2, "weed": 3, "grass": 4, "dry": 5, "flower": 6, "litter": 7}
def cards(p, items, n_from=None):
    """items: (centre, right, up, width, height, cell)."""
    P, N, F, uv, M = [], [], [], [], []
    for c, r, u, w, h, cell in items:
        b = len(P); nn = unit(np.cross(r, u)); cx, cy = cell % 4, cell // 4
        for x, y in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)): q = c + r * x * w + u * y * h; P.append(q); N.append(unit(q - n_from + UP * .15) if n_from is not None else unit(nn * .3 + UP)); uv.append(((cx + .02 + .96 * (x + .5)) / 4, (cy + .02 + .96 * (1 - y)) / 2)); M.append((.8, y, 0, 0))
        F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    p.b.add(p.n, "leaf", P, N, F, uv, (1, 1, 1, .5), M)
def bush(cell, seed, n=46, r=(.5, .5, .5), size=.42):
    def b(p):
        rng = np.random.default_rng(seed); it = []
        for _ in range(n):
            d = unit(rng.normal(size=3) + v3(0, .35, 0)); c = d * np.array(r) * rng.uniform(.55, 1) + UP * r[1]; q = unit(d + rng.normal(0, .45, 3)); right = unit(np.cross(UP, q) + rng.normal(0, .2, 3)); up = unit(np.cross(q, right)); s = size * rng.uniform(.7, 1.25); it.append((c - up * s / 2, right, up, s, s, CELL[cell]))
        cards(p, it, UP * r[1] * .7)
    return b
def tuft(cell, seed, n=5, w=.35, h=.3):
    def b(p):
        rng = np.random.default_rng(seed); a0 = rng.uniform(0, 3); cards(p, [(v3(rng.normal(0, .05), -.02, rng.normal(0, .05)), v3(np.cos(a0 + k * np.pi / n), 0, np.sin(a0 + k * np.pi / n)), unit(v3(rng.normal(0, .2), 1, rng.normal(0, .2))), w * rng.uniform(.7, 1.2), h * rng.uniform(.7, 1.2), CELL[cell]) for k in range(n)])
    return b
def hanging(seed, w=1.2, h=.95, n=58):
    """Creeper falling over a wall: a cap on top, a ragged curtain on the street side."""
    def b(p):
        rng = np.random.default_rng(seed); it = []
        for k in range(n):
            t = rng.random() ** 1.5; x = rng.uniform(-w / 2, w / 2); fall = h * t * (1 - abs(x) / w) * (.72 + .28 * np.sin(x * 9 + seed)); z = .16 + rng.uniform(0, .1) if t > .1 else rng.uniform(-.2, .2); q = unit(v3(rng.normal(0, .5), .25, 1) if t > .1 else v3(rng.normal(0, .5), 1, .4)); right = unit(np.cross(UP, q)); up = np.cross(q, right); s = rng.uniform(.15, .27); it.append((v3(x, .08 - fall, z) - up * s / 2, right, up, s, s, CELL["ivy"]))
        cards(p, it, v3(0, -h * .4, -.9))
    return b
class Green:
    def __init__(s, S): s.S, s.rng = S, np.random.default_rng(77)
    def tuft(s, pos, size, rng): k = int(rng.integers(3)); s.S.parts.place(f"potgreen{k}", bush("shrub" if k else "flower", 40 + k, 12, (.2, .22, .2), .3), pos, rng.uniform(0, 6), size / .35 * rng.uniform(.8, 1.2), "#ffffff", rng.random())
    def hedge(s, O, U, l, top, h, g, rng):
        n = max(1, round(l / .8)); yaw = float(np.arctan2(-U[2], U[0]))
        for i in range(n):
            for lay in range(2): k = int(rng.integers(3)); H = h / 2; s.S.parts.place(f"hedge{k}", bush("hedge", 10 + k, 40, (.55, .5, .36), .4), O + U * ((i + .5) * l / n + rng.normal(0, .06)) + UP * (g + lay * (h + top - g - .6) / 2 * rng.uniform(.85, 1.05)), yaw + rng.integers(2) * np.pi, (1.05, (h + top - g) / 2.4, 1), "#ffffff", rng.random())
    def over(s, O, U, N, l, top, rng, many=.8):
        yaw = float(np.arctan2(N[0], N[2]))
        for x in np.arange(rng.uniform(0, .6), l, .75): (rng.random() < many) and s.S.parts.place(f"creeper{rng.integers(3)}", hanging(20 + int(rng.integers(3))), O + U * x + UP * (top + .05), yaw, rng.uniform(.75, 1.3), "#ffffff", rng.random())
    def rough(s, q, rng, tall=1.0):
        """One plant of the kind nobody planted."""
        k = rng.choice(["tall", "straw", "bramble", "weed"], p=[.36, .575, .035, .03]); v = int(rng.integers(2)); yaw = rng.uniform(0, 6)
        if k in ("tall", "straw"): s.S.parts.place(f"{k}{v}", tuft("grass" if k == "tall" else "dry", 80 + v, 4, 1.25, .8), q, yaw, (rng.uniform(.7, 1.25), rng.uniform(.5, 1.15) * tall, rng.uniform(.7, 1.25)), "#ffffff", rng.random())
        elif k == "bramble": s.S.parts.place(f"bramble{v}", bush("ivy" if v else "shrub", 90 + v, 26, (.8, .42, .7), .5), q, yaw, rng.uniform(.6, 1.3), "#ffffff", rng.random())
        else: s.S.parts.place(f"weed{v}", tuft("weed", 60 + v, 4), q, yaw, rng.uniform(.7, 1.6), "#ffffff", rng.random())
    def verge(s, dens):
        """What grows between a road and the houses when the city forgets to mow."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely import contains_xy, prepare
        S, rng = s.S, np.random.default_rng(321); P = S.plan; no = unary_union([Polygon(b["poly"]).buffer(.5) for b in P.d["buildings"]] + [P.holes.buffer(1), S.g.covered.buffer(.25)]); prepare(no); x0, z0, x1, z1 = P.d["bounds"]
        lump = lambda x, z: np.sin(x * .31 + 1.7 * np.sin(z * .13)) + np.sin(z * .27 + 1.3 * np.sin(x * .19))
        for r in P.roads.values():
            for d in np.arange(2, r.length - 2, .5):
                for sg, w in ((1, r.walkL), (-1, r.walkR)):
                    for _ in range(rng.poisson(dens)):
                        q = r.at(d + rng.uniform(-.3, .3), sg * (r.width / 2 + w + .3 + rng.exponential(5)))[0]
                        if not (x0 < q[0] < x1 and z0 < q[1] < z1) or contains_xy(no, *q) or lump(*q) < rng.normal(-.2, .6): continue
                        s.rough(v3(q[0], float(P.y(*q)), q[1]), rng, .55)
    def fields(s):
        """Empty land at the edge of the city: high dry grass by the road, a cane brake, a path people made, what they left."""
        from shapely.geometry import Polygon, LineString
        from shapely.ops import unary_union
        from shapely import contains_xy, prepare
        S, rng = s.S, np.random.default_rng(123); P = S.plan; house = unary_union([Polygon(b["poly"]).buffer(9 if b["style"] == "borgata" else 1.5) for b in P.d["buildings"]] + [P.holes.buffer(1)]); taken = S.g.covered.buffer(.7); prepare(house); prepare(taken); main = P.roads["main"]
        lump = lambda x, z: np.sin(x * .23 + 1.7 * np.sin(z * .09)) + np.sin(z * .31 + 1.3 * np.sin(x * .13))
        path = [main.at(d, o)[0] for d, o in ((172, 9), (190, 15), (206, 20), (226, 27), (246, 33), (262, 44))] if False else [main.at(d, o)[0] for d, o in ((176, -9), (192, -14), (212, -15), (236, -19), (262, -13), (282, -8), (304, -9.5), (330, -8))]; line = LineString(path); trail = line.buffer(.45)
        t = np.linspace(0, line.length, int(line.length)); pts = np.array([line.interpolate(d).coords[0] for d in t]); pts += np.stack([np.sin(t * .35) * .5, np.cos(t * .27) * .4], 1); trail = LineString(pts).buffer(.42).difference(taken).difference(house); 
        from .ground import polys
        for i, q in enumerate(polys(S.g.inside(trail))): S.g.emit(f"b_trail{i}", "dirt", q, lambda L: L, lambda L, W: W, q.bounds, lift=.012, dens=3, cell=1.0)
        prepare(trail)
        for d in np.arange(128, main.length - 14, .42):
            for sg in (1, -1):
                n = rng.poisson(5.2)
                for _ in range(n):
                    off = main.width / 2 + (main.walkL if sg > 0 else main.walkR) + .6 + rng.exponential(5.5); q = main.at(d + rng.uniform(-.3, .3), sg * off)[0]
                    if off > 32 or not S.near(q) or contains_xy(taken, *q) or contains_xy(house, *q) or contains_xy(trail, *q) or lump(*q) < rng.normal(-.35, .5): continue
                    s.rough(v3(q[0], float(P.y(*q)), q[1]), rng, 1.0 if off < 14 else 1.25)
        for d0, o0, n, r in ((196, 17, 46, 3.2), (252, -20, 60, 4.5), (300, 13, 54, 4.0), (342, -15, 40, 3.0)):       # canes, thick in the middle
            for _ in range(n):
                q = main.at(d0 + rng.normal(0, r), o0 + rng.normal(0, r * .45))[0]
                if contains_xy(taken, *q) or contains_xy(house, *q) or not S.near(q): continue
                v = int(rng.integers(2)); S.parts.place(f"cane{v}", tuft("grass" if v else "dry", 95 + v, 4, 1.3, 2.7), v3(q[0], float(P.y(*q)) - .05, q[1]), rng.uniform(0, 6), rng.uniform(.75, 1.2), "#ffffff", rng.random())
        for _ in range(46):      # rubbish
            d, sg = rng.uniform(130, main.length - 20), rng.choice([-1, 1]); q = main.at(d, sg * (main.width / 2 + 1.6 + rng.exponential(4)))[0]
            if contains_xy(taken, *q) or contains_xy(house, *q) or not S.near(q): continue
            k = rng.choice(["bag", "tyre", "crate", "bottle"], p=[.4, .15, .15, .3]); S.parts.place(k, getattr(K, k), v3(q[0], float(P.y(*q)), q[1]), rng.uniform(0, 6), rng.uniform(.85, 1.15), rng.choice(["#e6e3da", "#7fa3b8", "#c9b45a", "#d9d6cc"]) if k == "bag" else "#ffffff", rng.random())
        # a fence somebody put up and somebody drove into
        a, tilt, prev = np.arange(286, 330, 2.6), 0.0, None
        for d in a:
            q = main.at(d, main.width / 2 + 7 + np.sin(d * .4) * .4)[0]; tilt = .7 * tilt + rng.normal(0, .13); g = v3(q[0], float(P.y(*q)), q[1]); up = unit(v3(np.sin(tilt) * .8, 1, np.cos(d) * tilt)); top = g + up * rng.uniform(1.15, 1.45)
            if not S.near(q): prev = None; continue
            S.bag.tube("b_fence", "prop", [g - UP * .1, top], .03, 6, tint=(.30, .24, .18), mask=(.9, 0, 0, .8))
            if prev is not None and rng.random() < .88: S.bag.add("b_fence", "net", [prev[0], g, top - UP * .05, prev[1] - UP * .05], unit(np.cross(g - prev[0], UP)), [(0, 1, 2), (0, 2, 3)], [(0, 0), (2.6, 0), (2.6, 1.3), (0, 1.3)], (.35, .33, .28, .5))
            prev = (g, top)
    def wild(s):
        """Weeds along the feet of walls and kerbs."""
        S, rng = s.S, s.rng
        for w in S.plan.d["walls"]:
            pts = np.array(w["pts"], float)
            for a, b in zip(pts, pts[1:]):
                L = np.linalg.norm(b - a)
                for _ in range(rng.poisson(L * 1.5)):
                    p = a + (b - a) * rng.random(); r = min(S.plan.roads.values(), key=lambda r: abs(r.project(p[None])[1][0])); c = r.at(r.project(p[None])[0][0])[0]; q = p + unit(c - p) * rng.uniform(.13, .3)
                    if not S.near(q): continue
                    k = rng.choice(["weed", "grass", "dry"], p=[.35, .4, .25]); v = int(rng.integers(2)); walk = S.plan.areas.get("sidewalk"); lift = .11 if walk is not None and walk.distance(Point_(q)) < .02 else 0
                    S.parts.place(f"{k}{v}", tuft(k, 60 + v, 4), v3(q[0], float(S.plan.y(*q)) + lift, q[1]), rng.uniform(0, 6), rng.uniform(.35, 1.1), "#ffffff", rng.random())
def Point_(q):
    from shapely.geometry import Point
    return Point(*q)
