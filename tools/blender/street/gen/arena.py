"""What only the square of the Colosseum has: kerbs round the lawns, crowd barriers, grass on the bank, capers in the old walls."""
import numpy as np
from shapely.geometry import Point, Polygon
from shapely import contains_xy, prepare
from .mesh import UP, v3, unit
from . import parts as K
from .green import hanging, tuft

def barrier(p):
    """The steel barrier every city owns too many of: 2.3 metres, two flat feet, bars a hand apart."""
    T = dict(tint=(.52, .53, .52), own=0, rough=.42, grime=.35); w, h = 1.1, 1.08
    p.tube([(-w, .12, 0), (-w, h - .1, 0), (-w + .03, h - .03, 0), (-w + .1, h, 0), (w - .1, h, 0), (w - .03, h - .03, 0), (w, h - .1, 0), (w, .12, 0)], .019, 6, **T); p.tube([(-w, .2, 0), (w, .2, 0)], .016, 5, **T)
    for x in np.linspace(-w, w, 17)[1:-1]: p.tube([(x, .2, 0), (x, h, 0)], .0065, 4, **T)
    for x in (-w * .72, w * .72): p.box((x, .012, 0), (.05, .014, .62), **T); p.box((x, .11, 0), (.022, .2, .022), **T, faces="lrfb")

def along(line, step):
    """Points at equal steps on a polyline, with the direction there."""
    q = np.asarray(line, float); d = np.linalg.norm(np.diff(q, axis=0), axis=1); s = np.r_[0, np.cumsum(d)]; at = lambda t: np.array([np.interp(t, s, q[:, k]) for k in (0, 1)]); n = max(1, int(s[-1] // step))
    for i in range(n): m = (i + .5) * s[-1] / n; t = at(min(s[-1], m + .4)) - at(max(0, m - .4)); yield at(m), t / np.linalg.norm(t)

def build(S):
    P, rng = S.plan, np.random.default_rng(80); Z = P.d["zones"]; c = P.d["colosseum"]; y = lambda q: float(P.y(*q))
    def ring(deg, off): t = np.radians(deg); n = np.array([np.cos(t) / c["a"], np.sin(t) / c["b"]]); return np.array([c["a"] * np.cos(t), c["b"] * np.sin(t)]) + off * n / np.linalg.norm(n)
    arc = lambda a, b, off: [ring(t, off) for t in np.linspace(a, b, max(2, int(abs(b - a) * 1.4)))]
    # kerbs of travertine round the three lawns, a hand higher than the paving, blackened where the tyres and the rain reach them
    for a, b in Z["beds"]["spans"]:
        near, far = Z["beds"]["near"], Z["beds"]["far"]
        for line in (arc(a, b, near), arc(a, b, far), [ring(a, near), ring(a, far)], [ring(b, near), ring(b, far)]):
            for q, t in along(line, 1.56):
                g = rng.uniform(.40, .47); U = v3(t[0], 0, t[1]); W = unit(np.cross(U, UP)); S.bag.box(S.chunk([q]), "kerb", v3(q[0], y(q) + .005 + rng.uniform(-.003, .003), q[1]), U, UP, W, (1.554, .27, .18), bevel=.02, tint=(g, g * .965, g * .89, rng.random()), mask=(.2, .8, .1, rng.random()), dens=4, faces="ufb", uv0=tuple(rng.uniform(0, 9, 2)))
    # barriers: two bends that close the square, two short runs on the step of the monument
    for line in Z["barriers"]["lines"] + [[p.tolist() for p in arc(*r, 5.5)] for r in Z["barriers"].get("step", [])]:
        for q, t in along(line, 2.32):
            if S.near(q): S.parts.place("barrier", barrier, v3(q[0], y(q), q[1]), float(np.arctan2(t[0], t[1]) + np.pi / 2 + rng.normal(0, .025)), 1, "#ffffff", rng.random())
    # the bank and the lawns are mown twice a year: tufts, thicker where the mower does not reach
    lawns = S.g.squares.get("grass", [])
    for g in lawns:
        prepare(g); x0, z0, x1, z1 = g.bounds; edge = g.exterior
        for x, z in zip(rng.uniform(x0, x1, int((x1 - x0) * (z1 - z0) * .5)), rng.uniform(z0, z1, int((x1 - x0) * (z1 - z0) * .5))):
            if not contains_xy(g, x, z): continue
            e = 1e-1; steep = abs(y((x + e, z)) - y((x - e, z))) / (2 * e) + abs(y((x, z + e)) - y((x, z - e))) / (2 * e); d = edge.distance(Point(x, z)); lump = np.sin(x * .31 + 1.7 * np.sin(z * .13)) + np.sin(z * .27 + 1.3 * np.sin(x * .19))
            if rng.random() > (.5 if steep > .2 else .5 if d < .5 else .042) * (.55 + .45 * lump): continue
            k = "straw" if rng.random() < .12 + .12 * lump else "tall"; v = int(rng.integers(2)); S.parts.place(f"{k}{v}", tuft("grass" if k == "tall" else "dry", 80 + v, 4, 1.25, .8), v3(x, y((x, z)) - .03, z), rng.uniform(0, 6), (rng.uniform(.4, .8), rng.uniform(.22, .55), rng.uniform(.4, .8)), "#ffffff", rng.random())
    # capers root in the joints of tuff, halfway up, and hang from there
    roads = list(P.roads.values())
    for w in P.d["walls"]:
        if w["style"] != "tuff" or w["h"] > 3.5: continue
        for q, t in along(w["pts"], 7.5):
            if rng.random() < .3: continue
            r = min(roads, key=lambda r: abs(r.project(q[None])[1][0])); o = r.at(r.project(q[None])[0][0])[0] - q if w.get("id") != "toe" else -q; n = np.array([-t[1], t[0]]); n = n if n @ o > 0 else -n; k = int(rng.integers(3)); up = rng.uniform(.62, 1.0) * w["h"]
            S.parts.place(f"creeper{k}", hanging(20 + k), v3(q[0], y(q + n * .6) + up, q[1]) + v3(n[0], 0, n[1]) * (.1 if up < w["h"] - .1 else 0), float(np.arctan2(n[0], n[1])), rng.uniform(.45, .95), "#ffffff", rng.random())
