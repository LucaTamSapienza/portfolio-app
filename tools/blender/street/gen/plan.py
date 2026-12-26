"""The plan of a place with the questions a builder asks it: how high is the ground here, which road is this."""

import json
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[4]


class Road:
    def __init__(s, d):
        s.__dict__.update({k: d[k] for k in ("id", "surface", "width", "walkL", "walkR", "closed", "step")})
        p = np.array(d["pts"], float)
        s.c = p[:, [0, 2]]
        s.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.c, axis=0), axis=1))])
        s.length = s.s[-1]
        t = np.gradient(s.c, axis=0)
        s.t = t / np.linalg.norm(t, axis=1)[:, None]

    def at(s, d, off=0.0):
        d = np.atleast_1d(np.asarray(d, float))
        f = lambda a: np.stack([np.interp(d, s.s, a[:, i]) for i in (0, 1)], 1)
        c, t = f(s.c), f(s.t)
        t /= np.linalg.norm(t, axis=1)[:, None]
        return c + np.stack([t[:, 1], -t[:, 0]], 1) * np.reshape(off, (-1, 1))

    def project(s, X):
        """(along, to the left) of points."""
        X = np.atleast_2d(X)
        a, b = s.c[:-1], s.c[1:]
        d = b - a
        l2 = (d**2).sum(1)
        S = np.zeros(len(X))
        T = np.zeros(len(X))
        for i in range(0, len(X), 4000):
            q = X[i : i + 4000, None] - a
            f = np.clip((q * d).sum(2) / l2, 0, 1)
            r = q - f[..., None] * d
            k = (r**2).sum(2).argmin(1)
            j = np.arange(len(k))
            S[i : i + 4000] = s.s[k] + f[j, k] * np.sqrt(l2[k])
            n = np.stack([d[k, 1], -d[k, 0]], 1) / np.sqrt(l2[k])[:, None]
            T[i : i + 4000] = (r[j, k] * n).sum(1)
        return S, T

    def ribbon(s, a, b, s0=0.0, s1=None):
        """Strip between offsets a < b (left is positive)."""
        d = np.linspace(s0, s.length if s1 is None else s1, max(2, int(((s1 or s.length) - s0) / 1.0) + 1))
        return Polygon(np.vstack([s.at(d, a), s.at(d, b)[::-1]])).buffer(0)


class Plan:
    def __init__(s, name):
        s.d = json.loads((ROOT / f"src/world/layouts/{name}.json").read_text())
        s.name = name
        s.shift = 36 if name == "martes" else 0
        s.block = 100 if name == "colosseo" else 48
        [b.setdefault("id", f"b{i}") for i, b in enumerate(s.d["buildings"])]
        s.roads = {r["id"]: Road(r) for r in s.d["roads"]}
        s.lines = {r["id"]: r.get("lines") for r in s.d["roads"]}
        h = s.d["height"]
        s.h = np.array(h["data"], float).reshape(h["nz"], h["nx"])
        s.h0 = h
        s.sky = s.d["sky"]
        from .portal import Bore

        s.bores = [Bore(k, p) for k, p in s.d["portals"].items()]
        s.holes = unary_union([b.hole for b in s.bores])
        s.banks = unary_union([b.zone for b in s.bores])
        s.areas = {}
        for a in s.d["areas"]:
            s.areas.setdefault(a["surface"], []).append(Polygon(a["outer"], a["holes"]).buffer(0))
        s.areas = {k: unary_union(v) for k, v in s.areas.items()}
        s.down = next((s.valley(w) for w in s.d.get("landmarks", []) if w["type"] == "panorama"), lambda x, z: np.zeros(np.shape(x)))

    def valley(s, w):
        """How far below the plan the ground is: on one side of a road the hill falls away."""
        r, sg = s.roads[w["road"]], 1 if w["side"] == "L" else -1

        def d(x, z):
            x, z = np.asarray(x, float), np.asarray(z, float)
            t = np.clip((r.project(np.stack([x.ravel(), z.ravel()], 1))[1] * sg - w["from"]) / (w["to"] - w["from"]), 0, 1)
            return (w["depth"] * t * t * (3 - 2 * t)).reshape(x.shape)

        return d

    def clip_walls(s):
        """Walls stop where the bank of a tunnel begins."""
        from shapely.geometry import LineString

        for w in s.d["walls"]:
            g = LineString(w["pts"]).difference(s.banks)
            for l in getattr(g, "geoms", [g]):
                if l.length > 0.8:
                    yield {**w, "pts": [list(p) for p in l.coords]}

    def y(s, x, z):
        """Same bilinear reading as Ground.terrain in the game."""
        h = s.h0
        u = np.clip((np.asarray(x, float) - h["x0"]) / h["step"], 0, h["nx"] - 1.001)
        v = np.clip((np.asarray(z, float) - h["z0"]) / h["step"], 0, h["nz"] - 1.001)
        i, j = u.astype(int), v.astype(int)
        f, g = u - i, v - j
        H = s.h
        return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g - s.down(x, z)
