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
def hanging(seed, w=1.2, h=.9, n=26):
    """Creeper falling over a wall: a cap on top, a ragged curtain on the street side."""
    def b(p):
        rng = np.random.default_rng(seed); it = []
        for k in range(n):
            t = rng.random() ** 1.6; x = rng.uniform(-w / 2, w / 2); fall = h * t * (1 - abs(x) / w); z = .16 + rng.uniform(0, .1) if t > .1 else rng.uniform(-.2, .2); q = unit(v3(rng.normal(0, .5), .25, 1) if t > .1 else v3(rng.normal(0, .5), 1, .4)); right = unit(np.cross(UP, q)); up = np.cross(q, right); s = rng.uniform(.26, .42); it.append((v3(x, .08 - fall, z) - up * s / 2, right, up, s, s, CELL["ivy"]))
        cards(p, it, v3(0, -h * .4, -.9))
    return b
class Green:
    def __init__(s, S): s.S, s.rng = S, np.random.default_rng(77)
    def tuft(s, pos, size, rng): k = int(rng.integers(3)); s.S.parts.place(f"potgreen{k}", bush("shrub" if k else "flower", 40 + k, 12, (.2, .22, .2), .3), pos, rng.uniform(0, 6), size / .35 * rng.uniform(.8, 1.2), "#ffffff", rng.random())
    def hedge(s, O, U, l, top, h, g, rng):
        n = max(1, round(l / .8)); yaw = float(np.arctan2(-U[2], U[0]))
        for i in range(n):
            for lay in range(2): k = int(rng.integers(3)); H = h / 2; s.S.parts.place(f"hedge{k}", bush("hedge", 10 + k, 40, (.55, .5, .36), .4), O + U * ((i + .5) * l / n + rng.normal(0, .06)) + UP * (g + lay * (h + top - g - .6) / 2 * rng.uniform(.85, 1.05)), yaw + rng.integers(2) * np.pi, (1.05, (h + top - g) / 2.4, 1), "#ffffff", rng.random())
    def over(s, O, U, N, l, top, rng):
        yaw = float(np.arctan2(N[0], N[2]))
        for x in np.arange(rng.uniform(0, .6), l, .75): (rng.random() < .8) and s.S.parts.place(f"creeper{rng.integers(3)}", hanging(20 + int(rng.integers(3))), O + U * x + UP * (top + .05), yaw, rng.uniform(.75, 1.3), "#ffffff", rng.random())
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
