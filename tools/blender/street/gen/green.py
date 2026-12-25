"""Leaves: hedges, creepers over walls, weeds where asphalt meets plaster. Cards with soft normals, material `leaf`."""
import numpy as np
from .mesh import UP, v3, unit
from . import parts as K

# cells of the leaf sheet (4 x 2): what each card shows
CELL = {"hedge": 0, "ivy": 1, "shrub": 2, "weed": 3, "grass": 4, "dry": 5, "flower": 6, "cane": 7}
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
def clipped(seed, foot):
    """Eighty centimetres of hedge, flat where the shears pass. `foot`: the half that stands on the earth, with its bare stems, and leaves that go under the grass."""
    def b(p):
        rng = np.random.default_rng(seed); it = []
        for k in range(18 if foot else 20):
            f = rng.random(); y = rng.uniform(-.08, 1.0) if k > 5 else rng.uniform(-.15, .08) if foot else rng.uniform(.8, 1.02); d = unit(v3(rng.normal(0, .35), .25 if y < .85 else 1.6, 1 if f < .5 else -1)); c = v3(rng.uniform(-.48, .48), y, d[2] * rng.uniform(.22, .33) if y < .85 else rng.uniform(-.28, .28)); q = unit(d + rng.normal(0, .35, 3)); right = unit(np.cross(UP, q) + rng.normal(0, .15, 3)); up = unit(np.cross(q, right)); s = .47 * rng.uniform(.75, 1.2); it.append((c - up * s / 2, right, up, s, s, CELL["hedge"]))
        cards(p, it, v3(0, .3, 0))
        if foot:
            for x in np.linspace(-.33, .33, 3): x += rng.normal(0, .06); p.tube([v3(x, -.12, rng.normal(0, .06)), v3(x + rng.normal(0, .08), .6, rng.normal(0, .08))], .016, 3, tint=(.13, .10, .075), own=0, rough=.95, grime=.4)
    return b
def tuft(cell, seed, n=5, w=.35, h=.3):
    def b(p):
        rng = np.random.default_rng(seed); a0 = rng.uniform(0, 3); cards(p, [(v3(rng.normal(0, .05), -.02, rng.normal(0, .05)), v3(np.cos(a0 + k * np.pi / n), 0, np.sin(a0 + k * np.pi / n)), unit(v3(rng.normal(0, .2), 1, rng.normal(0, .2))), w * rng.uniform(.7, 1.2), h * rng.uniform(.7, 1.2), CELL[cell]) for k in range(n)])
    return b
def hanging(seed, w=1.3):
    """Creeper over a wall: a mat on the coping, and shoots that come down each on its own way, fork, and thin out. One or two still look for the sky."""
    def b(p):
        rng = np.random.default_rng(seed); it = []; S = lambda t: rng.uniform(.10, .165) * (1 - .45 * t)      # a leaf is as long as a finger, not as a hand
        def leaf(c, out, t): q = unit(v3(rng.normal(0, .55), .25, 1) if out else v3(rng.normal(0, .6), 1, rng.normal(.2, .5))); r = unit(np.cross(UP, q)) if out else unit(np.cross(q, v3(np.sin(k := rng.uniform(0, 6)), 0, np.cos(k)))); u = np.cross(q, r); z = S(t); it.append((c - u * z / 2, r, u, z, z, CELL["ivy"]))
        def shoot(x, y, l, lean, fork):
            P = [v3(x, y, .155)]; n = max(3, int(l / .10))
            for i in range(n): lean += rng.normal(0, .22); P.append(P[-1] + v3(np.sin(lean), -np.cos(lean), 0) * l / n + v3(0, 0, rng.normal(0, .008))); [leaf(P[-1] + v3(rng.normal(0, .05), rng.uniform(-.02, .05), rng.uniform(.015, .06)), True, i / n) for _ in range(3 if i < n * .35 else 2 if i < n * .75 else 1)]
            p.tube(P[:-1:4] + [P[-1]], .005, 3, tint=(.20, .15, .10), own=0, rough=.95, grime=.3)
            if fork and l > .5: k = int(n * rng.uniform(.3, .6)); shoot(P[k][0], P[k][1], l * rng.uniform(.35, .6), lean + rng.choice([-1, 1]) * rng.uniform(.5, .95), False)
        for _ in range(26): x = rng.normal(0, w * .3); leaf(v3(x, .03 + abs(rng.normal(0, .05)), rng.uniform(-.17, .19)), False, abs(x) / w * .6)
        for i in range(int(rng.integers(2, 4))): shoot(rng.uniform(-w * .42, w * .42), .03, rng.uniform(.22, .6) if i else rng.uniform(.75, 1.35), rng.normal(0, .55), i == 0)
        for _ in range(int(rng.integers(0, 3))): c = v3(rng.uniform(-w * .4, w * .4), .08, rng.uniform(-.1, .1)); d = unit(v3(rng.normal(0, .6), 1, rng.normal(0, .3))); [leaf(c + d * h, True, .3 + h) for h in np.arange(.05, rng.uniform(.12, .26), .05)]
        cards(p, it, v3(0, -.4, -.9))
    return b
class Green:
    def __init__(s, S): s.S, s.rng = S, np.random.default_rng(77)
    def tuft(s, pos, size, rng): k = int(rng.integers(3)); s.S.parts.place(f"potgreen{k}", bush("shrub" if k else "flower", 40 + k, 12, (.2, .22, .2), .3), pos, rng.uniform(0, 6), size / .35 * rng.uniform(.8, 1.2), "#ffffff", rng.random())
    def hedge(s, O, U, l, top, h, g, rng):
        O, l = O + U * .22, max(l - .44, .3)       # twigs stick out by a forearm: at the end of the wall there is no twig hanging in the air
        n = max(1, round(l / .8)); yaw = float(np.arctan2(-U[2], U[0])); tall = (h + top - g) / 2 * .93; bare = top - g < .1      # on open ground one sees where it stands
        for i in range(n):
            at = O + U * ((i + .5) * l / n + rng.normal(0, .03)); y = float(s.S.plan.y(*at[[0, 2]])); wide = l / n / .8 * 1.06
            for lay in range(2): k = int(rng.integers(3)); s.S.parts.place(f"hedge{'foot' if not lay else ''}{k}", clipped(10 + k + 3 * lay, not lay), at + UP * (y + lay * tall * rng.uniform(.94, 1.03)), yaw + rng.integers(2) * np.pi, (wide, tall, 1), "#ffffff", rng.random())
            if bare and i % 2: s.S.lay(4, *(at + unit(np.cross(U, UP)) * rng.uniform(-.35, .35))[[0, 2]], rng.uniform(0, 6), 1.1, .9)      # what it dropped last autumn
    def over(s, O, U, N, l, top, rng, many=.8):
        yaw = float(np.arctan2(N[0], N[2]))
        for x in np.arange(rng.uniform(.2, 1.1), l, 1.25): v = int(rng.integers(5)); (rng.random() < many * .85) and s.S.parts.place(f"creeper{v}", hanging(20 + v), O + U * (x + rng.normal(0, .2)) + UP * (top + .05), yaw, (rng.choice([-1, 1]) * rng.uniform(.8, 1.3), rng.uniform(.7, 1.25), 1), "#ffffff", rng.random())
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
