"""Builds one place from its plan and writes what the bake and the packer need.
uv run ... python -m gen.scene <place> --out DIR [--clip x0,z0,x1,z1] [--texels N] [--width W]"""

import argparse, json, re, sys, time
from pathlib import Path
import numpy as np
from shapely import contains_xy
from shapely.geometry import box as sbox, Point
from .mesh import Atlas, Bag, ROWS, UP, LENT, v3, unit, srgb2lin
from .plan import Plan, ROOT
from .ground import Ground, painting, save_road, sheet_cols
from .parts import Parts
from . import (
    audit,
    arena,
    campus,
    borgata,
    school,
    rettorato,
    far,
    palazzo,
    walls,
    works,
    portal,
    parts as K,
    green,
    field,
    flats,
    pavement,
    volsci,
    scalo,
    yard,
)

# what lies on the ground: cell of the sheet, column and row of its quarter. And what the trees of each place let fall
FALLEN = {
    "plane": (4, 0, 0),
    "robinia": (4, 1, 0),
    "pine": (4, 0, 1),
    "crumbs": (4, 1, 1),
    "dust": (5, 0, 0),
    "needles": (5, 1, 0),
    "silt": (5, 0, 1),
    "drift": (5, 1, 1),
}
LITTER = {
    "borgata": ("robinia", "pine", "crumbs", "needles", "drift", "robinia"),
    "sanlorenzo": ("plane", "crumbs", "robinia", "plane", "drift", "silt"),
    "martes": ("pine", "needles", "crumbs", "drift", "robinia"),
    "minerva": ("pine", "needles", "crumbs", "drift"),
    "colosseo": ("pine", "crumbs", "needles", "robinia", "drift"),
}


class Scene:
    def __init__(s, name, clip=None):
        s.plan = Plan(name)
        s.only = sbox(*clip) if clip else None
        s.bag = Bag(Atlas())
        s.parts = Parts()
        s.anchors = {}
        s.lit = []
        s.lamps = []
        s.faces = {}
        s.night = name in ("minerva", "colosseo")
        s.lots = []
        s.fronts = []
        s.wires, s.hooks, s.poles = [], [], []
        s.pasted = set()
        s.walls_ = {"hand": [], "bill": [], "big": []}
        s.g = Ground(s.plan, s.bag, s.only)
        s.G = green.Green(s)
        s.rng = np.random.default_rng(5)

    def plan_inside(s, p):
        x0, z0, x1, z1 = s.plan.d["bounds"]
        return x0 < p[0] < x1 and z0 < p[1] < z1

    def near(s, q, r=0):
        return s.only is None or s.only.distance(Point(*q)) <= r

    def chunk(s, pts, size=48):
        size = s.plan.block
        c = np.mean(np.asarray(pts, float), 0)
        return f"b{int((c[0] + s.plan.shift) // size)}_{int(c[1] // size)}"

    def top(s, q):
        """Height of whatever is underfoot: the pavement where there is one, the ground elsewhere."""
        return float(s.plan.y(*q)) + (0.11 if s.plan.areas["sidewalk"].buffer(0.02).contains(Point(*q)) else 0) + 0.004

    def mine(s, c, kind, n, apart):
        """Which of `n` pictures nobody has seen within `apart` metres of here; None when all have been used."""
        used = {k for q, k in s.walls_[kind] if np.linalg.norm(q - c) < apart}
        free = [k for k in range(n) if k not in used]
        if not free:
            return None
        k = free[int(abs(np.sin(c[0] * 12.9898 + c[2] * 78.233 + c[1] * 37.7) * 43758.5) % len(free))]
        s.walls_[kind].append((c.copy(), k))
        return k

    def pick(s, cell, c, w):
        """8 to 11 is a signature and 12, 13 a poster, whoever asks: which one is decided here, because the same hand twice in one street is a photocopy. Never within forty metres, never more than three together.
        Its cell, which part of the cell, and how large it wants to be; or nothing."""
        c = np.asarray(c, float)
        near = [q for q, _ in s.walls_["hand"] if np.linalg.norm(q - c) < 5]
        if cell > 11:
            k = s.mine(c, "bill", 6, 16)
            return (
                None if k is None else ((12, 13, 20, 21, 22, 23)[k], (0, 0, 1, 1), w, w * 1.42)
            )  # the same concert twice in one street is how it is done, twice on one wall is not
        k = s.mine(c, "hand", 16, 40) if len(near) < 3 else None
        w = min(w * 1.12, 1.7)
        return None if k is None else ((8 if k < 8 else 12) + k // 2, (0, (k % 2) / 2, 1, (k % 2 + 1) / 2), w, w / 2)

    def scrawl(s, cell, c, U, V, w, h):
        got = s.pick(cell, c, w)
        if got:
            s.decal(got[0], c, U, V, got[2], got[3], part=got[1])

    def decal(s, cell, c, U, V, w, h, dens=5, part=None):
        """A flat picture stuck on a surface; its cell of the sheet travels in the uv."""
        if part is None and 8 <= cell <= 13:
            return s.scrawl(cell, c, U, V, w, h)
        U, V = unit(U), unit(V)
        c = np.asarray(c, float)
        P = [c + U * x * w + V * y * h for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
        x0, y0, x1, y1 = (
            (cell % 4, cell // 4, cell % 4 + 1, cell // 4 + 1)
            if not part
            else (cell % 4, cell // 4 + part[0], cell % 4 + part[2], cell // 4 + part[1])
            if len(part) == 3
            else (cell % 4 + part[0], cell // 4 + part[1], cell % 4 + part[2], cell // 4 + part[3])
        )
        e = 0.004
        uv = [((x0 + (x1 - x0) * x) / 4, (y1 + (y0 - y1) * y) / ROWS) for x, y in ((e, e), (1 - e, e), (1 - e, 1 - e), (e, 1 - e))]
        s.bag.add(
            s.__dict__.get("desk", "") + s.chunk([P[0][[0, 2]]]),
            "decal",
            P,
            unit(np.cross(U, V)),
            [(0, 1, 2), (0, 2, 3)],
            uv,
            (1, 1, 1, 0.5),
            (cell / 255, 0, 0, 0),
            [(0, 0), (w, 0), (w, h), (0, h)],
            s.bag.atlas.chart(w, h, dens),
        )

    def iron(s, cell, road, q, w, luck):
        """A lid is set square to the kerb, a hair out of true: the hole was cut along the road. `luck` 0 to 3."""
        (d,), (o,) = road.project(np.asarray(q)[None])
        from .ground import marks_of

        for kind, a, b, *_ in marks_of(
            s.plan, road.id
        ):  # nobody paints a stripe over a lid: the lid of a crossing is one stride before it or after
            if kind == "zebra" and a - 0.8 < d < b + 0.8:
                d = a - 1.3 if d < (a + b) / 2 and a > 2.2 else b + 1.3
                q = road.at(float(d), float(o))[0]
        t = unit(road.at(min(road.length, d + 0.5), o)[0] - road.at(max(0, d - 0.5), o)[0])
        s.lay(cell, *q, float(np.arctan2(t[0], t[1])) + (luck / 3 - 0.5) * 0.05, w, w)
        s.__dict__.setdefault("irons", []).append((tuple(map(float, q)), float(t[0]), float(t[1]), road.width / 2 - abs(float(o))))

    def lay(s, cell, x, z, yaw, w, h, lift=0.006):
        """The same on the ground, following its slope. What the wind and the trees leave has eight pictures, a quarter of a cell each: 4 and 5 take one that belongs to this place, a name takes that one. Earth and drifts only by name: rain leaves them along a kerb, never in the middle of a road."""
        part = None
        if cell in (4, 5) or cell in FALLEN:
            luck = int(abs(x * 7919 + z * 104729 + w * 31))
            k = (
                cell
                if cell in FALLEN
                else "dust"
                if cell == 5
                else (lambda q: q[luck % len(q)])([q for q in LITTER[s.plan.name] if q not in ("silt", "drift")])
            )
            cell, a, b = FALLEN[k]
            m = (luck // 7) % 2
            part = ((a + m) / 2, b / 2, (a + 1 - m) / 2, (b + 1) / 2)
        y = lambda a, b: float(s.plan.y(a, b))
        e = 0.3
        n = unit(v3(-(y(x + e, z) - y(x - e, z)) / (2 * e), 1, -(y(x, z + e) - y(x, z - e)) / (2 * e)))
        f = v3(np.sin(yaw), 0, np.cos(yaw))
        U = unit(np.cross(f, n))
        s.decal(cell, v3(x, y(x, z) + lift, z), U, unit(np.cross(n, U)), w, h, part=part)

    def sign(s, o, k, u, y, w, h, out):
        s.decal(14 + k // 4, o.at(u, y, out), o.U, UP, w, h, part=((k % 4) / 4, (k % 4 + 1) / 4, 1))

    def shop(s, o, u, y, w, h, state, rng, pharmacy=False):
        """The board over a shop, what covers its shutter, an awning now and then."""
        k = 0 if pharmacy else int(rng.integers(1, 8))
        if state != "shut" or rng.random() < 0.6:
            bw = 2.2
            bg = rng.choice(["#2f4a3c", "#5a2a24", "#2d3a4d", "#6b5a3a", "#d8d1bf"]) if not pharmacy else "#e4e0d6"
            o.box(u, y + h + 0.74, 0.06, bw + 0.1, 0.56, 0.08, "sill", bg, 0.4, dens=6)
            s.sign(o, k, u, y + h + 0.74, bw, 0.55, 0.105)
        if state == "shut" and rng.random() < 0.85:
            s.decal(
                int(rng.choice([8, 9, 10, 11])),
                o.at(u + rng.uniform(-0.3, 0.3), y + rng.uniform(1.0, 1.5), -0.235),
                o.U,
                UP,
                *(lambda q: (q, q * 0.8))(rng.uniform(1.3, 2.0)),
            )
        if state == "open" and rng.random() < 0.6:
            s.parts.place(
                "awning",
                K.awning,
                o.at(u, y + h - 0.02, 0.08),
                o.yaw,
                (0.8, 1, 0.75),
                rng.choice(["#3f6b4e", "#8a3b32", "#4a5d6b", "#b9a67c"]),
                rng.random(),
            )

    def tags(s, o, fl, w, holes, rng, density):
        """San Lorenzo writes on itself; elsewhere a word every now and then. Never over an opening."""
        wrote = []
        own = np.random.default_rng(int(abs(o.at(0, 0)[0] * 91 + o.at(0, 0)[2] * 53)) + 7)
        clear = lambda u, y, q, hh: (
            u > q / 2 + 0.2
            and u < w - q / 2 - 0.2
            and not any(
                h[0] - 0.3 < u + q / 2 and u - q / 2 < h[1] + 0.3 and y - hh / 2 < h[3] + 0.3 and y + hh / 2 > h[2] - 0.3 for h in holes
            )
        )
        # a long blind wall has one large piece that somebody took a night over, and nobody signs across it. And where somebody did care, a roller has passed
        if w > 6 and density >= 1:
            for _ in range(6):
                q = own.uniform(2.7, 3.5)
                u, y = own.uniform(q / 2 + 0.2, w - q / 2 - 0.2), fl + q / 4 + own.uniform(0.12, 0.3)
                if clear(u, y, q, q / 2) and not any(np.linalg.norm(p - o.at(u, y, 0)) < 90 for p, _ in s.walls_["big"]):
                    s.walls_["big"].append((o.at(u, y, 0), 0))
                    s.decal(24, o.at(u, y, 0.008), o.U, UP, q, q / 2, part=(0, 0, 2, 1))
                    wrote.append((u, q, y, q / 2))
                    break
        for _ in range(own.poisson(w * 0.03 * density)):
            q = own.uniform(1.1, 1.9)
            hh = q * own.uniform(0.55, 0.8)
            u, y = own.uniform(q / 2 + 0.2, max(q / 2 + 0.3, w - q / 2 - 0.2)), fl + own.uniform(0.9, 1.5)
            if clear(u, y, q, hh) and not any(abs(u - a) < (q + b) / 2 and abs(y - c) < (hh + d) / 2 for a, b, c, d in wrote):
                s.decal(26 + int(own.integers(2)), o.at(u, y, 0.006), o.U, UP, q, hh, part=(0, 0, 1, 1))
                own.random() < 0.4 or wrote.append((u, q, y, hh))
        for _ in range(rng.poisson(w * 0.22 * density)):
            t = rng.choice([8, 9, 10, 11, 6, 7, 12, 13], p=[0.2, 0.2, 0.17, 0.17, 0.04, 0.04, 0.1, 0.08])
            q = rng.uniform(0.6, 1.5) if t < 12 else rng.uniform(0.5, 0.75)
            hh = q * (0.8 if t < 12 else 1.35)
            u, y = rng.uniform(q / 2 + 0.2, w - q / 2 - 0.2), fl + rng.uniform(1.0, 1.75)
            if (
                y + hh / 2 > fl + 3.4
                or any(
                    h[0] - 0.38 < u + q / 2 and u - q / 2 < h[1] + 0.38 and y - hh / 2 < h[3] + 0.3 and y + hh / 2 > h[2] - 0.3
                    for h in holes
                )
                or any(abs(u - a) < (q + b) / 2 and abs(y - c) < (hh + d) / 2 for a, b, c, d in wrote)
            ):
                continue
            if t > 11:  # nobody prints the same sheet twice for one street
                if t in s.pasted:
                    continue
                s.pasted.add(t)
            wrote.append((u, q, y, hh))
            s.decal(int(t), o.at(u, y, 0.008), unit(o.U + UP * rng.normal(0, 0.03)), UP, q, hh)

    def litter(s):
        rng = np.random.default_rng(31)
        for r in s.plan.roads.values():
            if r.surface not in ("asphalt", "sampietrini"):
                continue
            hw = r.width / 2

            def ok(q):
                return s.near(q) and contains_xy(s.g.paved, *q) and not s.plan.holes.buffer(1.2).contains(Point(*q))

            for d in np.arange(rng.uniform(4, 14), r.length, 23):
                q = r.at(d + rng.uniform(-4, 4), rng.choice([-1, 1]) * hw * rng.uniform(0.15, 0.55))[0]
                ok(q) and s.iron(int(rng.choice([0, 0, 1])), r, q, 0.9, rng.uniform(0, 3))  # 64 centimetres of iron, and the tar around it
            for d in np.arange(rng.uniform(3, 9), r.length, 17):
                q = r.at(d, rng.choice([-1, 1]) * hw * rng.uniform(0.6, 0.85))[0]
                ok(q) and s.iron(3, r, q, 0.24, rng.uniform(0, 3))
            for d in np.arange(rng.uniform(5, 15), r.length, 31):
                for sg in (1, -1):
                    q = r.at(d, sg * (hw - 0.27))[0]
                    t = r.at(d + 0.5, sg * (hw - 0.27))[0] - q
                    ok(q) and s.lay(2, *q, float(np.arctan2(t[0], t[1])), 0.48, 0.48)

            # the wind and the rain leave everything in the same places: long against the kerb, in a heap before a grate, behind a corner. And between them there is nothing
            def drop(d, sg, off, w, h, k, turn=0.0):
                q = r.at(d, sg * (hw - off))[0]
                t = r.at(d + 0.5, sg * (hw - 0.3))[0] - r.at(d, sg * (hw - 0.3))[0]
                ok(q) and s.lay(k, *q, float(np.arctan2(t[0], t[1])) - sg * np.pi / 2 + turn, w, h, 0.005 + rng.random() * 0.004)

            d = rng.uniform(1, 5)
            while d < r.length:
                sg = int(rng.choice([-1, 1]))
                kind = LITTER[s.plan.name][rng.integers(len(LITTER[s.plan.name]))]
                run = rng.uniform(0.8, 5.5)
                e = d
                while e < d + run:
                    w = rng.uniform(0.6, 1.35)
                    drop(e, sg, rng.uniform(0.13, 0.20), w, w * rng.uniform(0.30, 0.55), kind if rng.random() < 0.7 else "drift")
                    e += w * rng.uniform(0.5, 0.95)
                for _ in range(rng.poisson(run * 0.35)):
                    w = rng.uniform(0.45, 0.9)
                    drop(
                        rng.uniform(d, d + run),
                        sg,
                        0.35 + rng.exponential(0.45),
                        w,
                        w * rng.uniform(0.7, 1),
                        kind if rng.random() < 0.6 else 4 if rng.random() < 0.6 else 5,
                        rng.uniform(0, 6),
                    )
                d = e + rng.uniform(2.5, 9)

    def hedge(s, *a):
        s.G.hedge(*a)

    def over(s, *a):
        s.G.over(*a)

    def build(s):
        s.g.roads()
        s.g.kerbs()
        s.g.skirts()
        s.field = field.Field(s) if s.plan.name == "borgata" else None
        s.g.worn = s.field and s.field.worn
        s.yard = yard.Yard(s) if s.plan.name == "borgata" else None
        road = s.g.covered
        s.g.covered = road.union(s.yard.area) if s.yard else road
        s.g.land()
        s.yard and s.yard.earth()
        for b in s.plan.d["buildings"]:
            if not s.near(np.mean(b["poly"], 0), 12):
                continue
            if b["style"] == "borgata":
                borgata.house(s, b)
            elif b["style"] == "school":
                school.school(s, b)
            elif b["style"] == "viaduct":
                works.viaduct(s, b)
            elif b["style"] == "rettorato":
                rettorato.rettorato(s, b)
            elif b["style"] == "palazzina":
                flats.palazzina(s, b)
            elif b["style"] == "umbertino" and s.plan.name == "sanlorenzo":
                volsci.palace(s, b)
            else:
                getattr(palazzo, b["style"])(s, b)
        [f.settle() for f in s.fronts]
        for i, w in enumerate(s.plan.clip_walls()):
            if w["style"] in ("garden", "railing", "mesh", "hedge"):
                walls.garden(s, w, i)
            elif w["style"] == "gate":
                school.gate(s, w)
            else:
                works.wall(s, w, i)
        s.cables()
        s.signs()
        s.G.wild()
        s.G.lawn()
        s.litter()
        s.plan.name == "martes" and (pavement.arcs(s), pavement.lived(s), pavement.drains(s))
        portal.build(s)
        s.field and s.field.grow()
        s.yard and s.yard.stands and s.yard.check()
        (s.plan.name in ("martes", "minerva")) and s.G.verge(1.6 if s.plan.name == "martes" else 0.5)
        (s.plan.name == "minerva") and campus.furnish(s)
        (s.plan.name == "colosseo") and arena.build(s)
        (s.plan.name == "sanlorenzo") and (scalo.furnish(s), volsci.kerb(s))
        far.build(s)
        s.G.finish()
        s.home()
        audit.check(s)
        return s

    def home(s):
        """After sunset somebody is in: which panes glow, and how. The rest of the street is lit by its lamps."""
        share = {"minerva": 0.19, "colosseo": 0.34, "sanlorenzo": 0.06}.get(s.plan.name)
        if not share:
            return
        rng = np.random.default_rng(77)
        # at this hour the university is one lecture that runs late and one corridor nobody has switched off: (box of the windows, colour)
        rooms = {
            "minerva": [
                ((-29, 4, 95, -27, 8, 106), (0.80, 0.92, 1.0)),
                ((8, 8, 33, 10, 12, 52), (0.50, 0.27, 0.10)),
                ((-24, 4, 146, -19, 7, 148), (0.62, 0.36, 0.15)),
            ]
        }.get(s.plan.name, [])
        for n, v in s.parts.items.items():
            if not re.match(r"(w_|wF_|wr_|wp_|wq_|win_|glass_por|door_por|door_uni|portone|shop_open)", n) or re.search(
                r"(_0_0~?|_r1\.0|_1\.0)$", n
            ):
                continue
            for i in range(len(v)):
                late = next((c for b, c in rooms if all(b[k] < v[i][0][k] < b[k + 3] for k in range(3))), None)
                if late:
                    s.lit.append([n, i, *(np.array(late) * rng.uniform(0.9, 1.1)).round(3).tolist()])
                    continue
                if not s.night:  # by day only offices and shops keep the light on, and it is cold
                    if n.startswith(("wr_", "shop_open")) and rng.random() < (0.5 if n[0] == "s" else 0.09):
                        s.lit.append([n, i, *(np.array([1.0, 0.97, 0.86]) * rng.uniform(0.5, 1.3)).round(3).tolist()])
                    continue
                public = n.startswith(("glass_por", "door_por", "door_uni", "shop_open"))
                if rng.random() >= (0.95 if public else share):
                    continue
                t = rng.random()
                c = np.array([1, 0.44, 0.13]) * (1 - t) + np.array([1, 0.64, 0.32]) * t
                k = rng.random() if s.plan.name == "minerva" and not public else 1
                if k < 0.46:
                    c = np.array([1, 0.80, 0.52] if k < 0.34 else [0.74, 0.88, 1.0])  # a study with its lamp, a corridor with its tubes
                s.lit.append(
                    [
                        n,
                        i,
                        *(c * (rng.uniform(1.0, 1.5) if public else rng.lognormal(0, 0.5) * (0.32 if s.plan.name == "colosseo" else 0.8)))
                        .round(3)
                        .tolist(),
                    ]
                )

    def signs(s):
        """The two signs before a school and the pole of the bus, where the plan wants them. They look at who comes: down the road."""
        for q in s.plan.d["props"]:
            if q["type"] in K.POSTS:
                name = q["type"]
                s.parts.place(name, K.POSTS[name], v3(q["x"], q["y"] + 0.1, q["z"]), q["yaw"] + np.pi, 1, "#ffffff", 0.5)

    def cables(s):
        """Wires between poles, from a pole to the corner of a house, from one front to the one across. Every end is tied to something: `audit.wires` looks."""
        from shapely.geometry import Polygon, LineString

        rng = np.random.default_rng(9)
        P = [v3(p["x"], p["y"] + 7.9, p["z"]) for p in s.plan.d["props"] if p["type"] == "pole"]
        T = dict(tint=(0.07, 0.07, 0.07), mask=(0.8, 0, 0, 0))
        s.poles = P
        plot = [(Polygon(b["poly"]), b) for b in s.plan.d["buildings"]]

        def hang(a, b, r=0.011):
            L = np.linalg.norm(b - a)
            sag = L * rng.uniform(0.014, 0.028)
            t = np.linspace(0, 1, 13)[:, None]
            s.bag.tube("cables", "prop", a + (b - a) * t - UP * (4 * sag * t * (1 - t)), r, 4, **T)
            s.wires.append((a, b, sag))

        def hook(p, n):
            s.parts.place("hook", K.hook, p, float(np.arctan2(n[0], n[2])), 1, "#ffffff", rng.random())
            e = p + n * 0.24 + UP * 0.10
            s.hooks.append(e)
            return e

        def clear(p, n):
            """The nearest place on this front where a hook does not end up in a window."""
            for f in s.fronts:
                if not hasattr(f, "O") or f.N @ n < 0.95 or abs((p - f.O) @ f.N) > 0.3:
                    continue
                u, y = float((p - f.O) @ f.U), float(p[1])
                if -0.5 < u < f.w + 0.5:
                    for d in sorted(np.arange(-1.6, 1.61, 0.1), key=abs):
                        if 0.3 < u + d < f.w - 0.3 and f.free((u + d - 0.1, u + d + 0.1, y - 0.15, y + 0.25), 0.06):
                            return f.at(u + d, y)
                    return None
            return p

        for a, b in zip(P, P[1:]):
            if np.linalg.norm(a - b) < 70 and s.near((a + b)[[0, 2]] / 2, 40):
                for dy, dx in ((0, 0), (-0.35, 0.06), (-0.7, 0)):
                    hang(a + UP * dy + v3(dx, 0, 0), b + UP * dy + v3(dx, 0, 0))
        tall = [g for g, b in plot if b["style"] == "umbertino"]

        def across(c, d):  # where a line from the middle of the street meets a front
            l = LineString([c, c + d * 14])
            e = [
                np.array(q.coords[0])
                for g in tall
                for q in [l.intersection(g.exterior)]
                if not q.is_empty
                for q in [min(getattr(q, "geoms", [q]), key=lambda z: z.distance(Point(*c)))]
            ]
            return min(e, key=lambda q: np.linalg.norm(q - c)) if e else None

        for r in s.plan.roads.values():  # what the electrician left between two fronts
            d = 9.0
            while tall and d < r.length - 9:
                k = d + rng.uniform(-2, 2)
                c = r.at(k)[0]
                side = unit(r.at(k, 1.0)[0] - c)
                q = [across(c, side), across(c, -side)]
                if all(z is not None for z in q) and np.linalg.norm(q[0] - q[1]) < 24:
                    h = rng.uniform(6.5, 13)
                    n = v3(side[0], 0, side[1])
                    E = [clear(v3(z[0], s.plan.y(*z) + h + rng.uniform(-0.7, 0.7), z[1]), n * g) for z, g in zip(q, (-1, 1))]
                    if all(z is not None for z in E):
                        A, B = hook(E[0], -n), hook(E[1], n)
                        hang(A, B, 0.010)
                        (rng.random() < 0.6) and hang(A - UP * 0.16, B - UP * 0.12, 0.007)
                d += rng.uniform(13, 27)
        for (
            g,
            b,
        ) in plot:  # the meter of every house hangs from a pole of the street: from the corner that is nearest to it, and never across somebody's windows
            if b["style"] != "borgata" or not P:
                continue
            p = np.array(b["poly"], float)
            u = unit(p[1] - p[0])
            n = np.array([-u[1], u[0]])
            n = n if n @ (p[0] - p.mean(0)) > 0 else -n
            y = max(float(s.plan.y(*q)) for q in p) + 0.16 + b["floors"] * 3.1 - 0.62
            best = []
            for e in (p[0] + u * 0.35, p[1] - u * 0.35):
                w = e + n * 0.24
                for q in P:
                    l = LineString([w, q[[0, 2]]])
                    (2 < l.length < 32) and not any(l.intersects(z) for z, k in plot) and best.append((l.length, tuple(e), tuple(q)))
            if best and s.near(np.mean(p[:2], 0), 12):
                _, e, q = min(best)
                hang(np.array(q) - UP * 0.5, hook(v3(e[0], y, e[1]), v3(n[0], 0, n[1])), 0.009)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("place")
    a.add_argument("--out", required=True)
    a.add_argument("--clip")
    a.add_argument("--scale", type=float, default=1)
    a.add_argument("--width", type=int, default=2048)
    o = a.parse_args()
    t = time.time()
    clip = [float(x) for x in o.clip.split(",")] if o.clip else None
    S = Scene(o.place, clip).build()
    o.place == "sanlorenzo" and S.bag.coarse(("brick", "tuff", "slab", "decal", "cement", "sill", "kerb", "asphalt", "land", "sidewalk"))
    size = S.bag.atlas.pack(o.width, scale=o.scale)
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    reg = json.loads((ROOT / "src/world/materials.json").read_text())
    arrays, meshes = {}, []

    def store(key, kind, chunk, mat, D, lm):
        P, N, F, uv, tint, mask, L, ch = D
        lent = ch[F[:, 0]] >= LENT
        F = np.concatenate([F[~lent], F[lent]])
        ch = np.where(ch >= LENT, ch - LENT, ch)
        g = {
            "P": P.astype("f4"),
            "N": N.astype("f4"),
            "F": F.astype("u4"),
            "uv": uv.astype("f4"),
            "tint": (np.clip(tint, 0, 1) * 255 + 0.5).astype("u1"),
            "mask": (np.clip(mask, 0, 1) * 255 + 0.5).astype("u1"),
        }
        if lm:
            g["lm"] = S.bag.atlas.uv(ch, L).astype("f4")
            g["lb"] = S.bag.atlas.uv(ch, L, True).astype("f4")
        for k, v in g.items():
            arrays[f"{key}/{k}"] = v
        meshes.append({"key": key, "kind": kind, "chunk": chunk, "mat": mat, "lm": lm, "tris": len(F), "own": int((~lent).sum())})

    # one stone without a place in the lightmap would take it away from all that is drawn with it, and in the rain a whole wall would shine like the open sky: a few railings go on their own, a wall never
    for i, ((c, m), D) in enumerate(S.bag.merged()):
        if m == "sidewalk" and o.place == "sanlorenzo":
            m = "flags"  # the one district whose pavements are still laid in slabs; for everybody who asks where one may walk they are pavements like the others
        has = D[7] >= 0
        if has.all() or not has.any():
            store(f"m{i}", "still", c, m, D, bool(has.all()))
            continue
        if m != "prop":
            raise SystemExit(f"light asked for and lost: {c} {m}, {int((~has).sum())} points of {len(has)}")
        for tail, keep in (("", has), ("n", ~has)):
            at = np.cumsum(keep) - 1
            F = D[2][keep[D[2]].all(1)]
            store(f"m{i}{tail}", "still", c + tail, m, [D[0][keep], D[1][keep], at[F], *(q[keep] for q in D[3:])], not tail)
    for i, ((c, m), D) in enumerate(S.parts.bag.merged()):
        store(f"p{i}", "part", c, m, D, False)
    inst = {
        n: {
            "pos": np.array([q[0] for q in v], "f4"),
            "yaw": np.array([q[1] for q in v], "f4"),
            "scale": np.array([q[2] for q in v], "f4"),
            "color": np.array([q[3] for q in v], "f4"),
            "seed": np.array([q[4] for q in v], "f4"),
            "probe": np.array([q[5] for q in v], "f4"),
        }
        for n, v in S.parts.items.items()
    }
    for n, v in inst.items():
        for k, x in v.items():
            arrays[f"i/{n}/{k}"] = x
    np.savez(out / "scene.npz", **arrays)
    rows = S.g.rows
    if rows:
        from PIL import Image

        save_road(painting(S.plan, rows), out)
        cols = sheet_cols(len(rows))
        R = -(-len(rows) // cols)
    tri = sum(m["tris"] for m in meshes if m["kind"] == "still")
    per = {}
    [per.__setitem__(m["chunk"], per.get(m["chunk"], 0) + m["tris"]) for m in meshes if m["kind"] == "part"]
    it = sum(per[n] * len(v["yaw"]) for n, v in inst.items())
    meta = {
        "place": o.place,
        "atlas": size,
        "meshes": meshes,
        "parts": list(inst),
        "rows": [[r, k, len(S.g.rows)] for r, k in rows],
        "roadSheet": [cols, R] if rows else None,
        "roads": {r.id: {"width": r.width, "length": r.length} for r in S.plan.roads.values()},
        "anchors": S.anchors,
        "lit": S.lit,
        "shift": S.plan.shift,
        "night": S.night,
        "walls": {
            n: [
                {
                    **{k: v for k, v in q.items() if k != "chart"},
                    "map": S.bag.atlas.uv(np.full(3, q["chart"]), np.array([[0, 0], [q["width"], 0], [0, q["height"] + 0.5]]))
                    .round(6)
                    .tolist(),
                }
                for q in v
            ]
            for n, v in S.faces.items()
        },
        "lamps": S.lamps + [[p["type"], p["x"], p["y"], p["z"], p.get("yaw", 0)] for p in S.plan.d["props"] if "lamp" in p["type"]],
        "clip": clip,
        "sky": S.plan.sky,
    }
    (out / "scene.json").write_text(json.dumps(meta))
    print(
        f"{o.place}: {len(meshes)} meshes, {tri} still tris, {it} in {sum(len(v['yaw']) for v in inst.values())} instances of {len(inst)} parts, lightmap {size}, {time.time() - t:.1f}s"
    )
    print("heaviest:", sorted(((per[n] * len(v["yaw"]), n) for n, v in inst.items()), reverse=True)[:30])


if __name__ == "__main__":
    main()
