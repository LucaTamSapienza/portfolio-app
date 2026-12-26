"""The ground: carriageways and pavements unrolled along their road, kerbs, yards, and the land behind the walls."""

import numpy as np, shapely, mapbox_earcut as earcut
from shapely.geometry import Polygon, box as sbox, Point
from shapely.ops import unary_union
from shapely import prepare, contains_xy, distance, points
from .mesh import LENT, UP, unit, v3
from .campus import bays
from . import pavement

ROW = 24.0  # metres of road in one strip of the road painting
KERB = 0.11  # height of a pavement above the road


def polys(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1e-4] if not g.is_empty else []


def earclip(p):
    rings = [np.array(p.exterior.coords)[:-1]] + [np.array(r.coords)[:-1] for r in p.interiors]
    V = np.vstack(rings)
    F = np.array(earcut.triangulate_float64(V, np.cumsum([len(r) for r in rings]).astype(np.uint32))).reshape(-1, 3)
    return V, F


def up_facing(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    F = F[np.abs(s) > 1e-9]
    s = s[np.abs(s) > 1e-9]
    return np.where((s > 0)[:, None], F[:, ::-1], F)  # x right, z up on paper: counter-clockwise there looks down


def heights(P, F, Q):
    """How high a sheet made of these triangles is at some points: what lies on it has to follow its flat cells, not the hill they stand for."""
    T = np.asarray(P)[np.asarray(F).reshape(-1, 3)]
    k = shapely.STRtree(shapely.polygons(T[:, :, [0, 2]])).nearest(shapely.points(Q))
    a, b, c = T[k, 0], T[k, 1], T[k, 2]
    u, v, w = b - a, c - a, Q - a[:, [0, 2]]
    D = u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]
    return a[:, 1] + ((w[:, 0] * v[:, 2] - w[:, 1] * v[:, 0]) * u[:, 1] + (u[:, 0] * w[:, 1] - u[:, 2] * w[:, 0]) * v[:, 1]) / np.where(
        np.abs(D) < 1e-9, 1e-9, D
    )


class Ground:
    def __init__(s, plan, bag, only=None):
        s.p, s.b, s.only = plan, bag, only
        if (
            plan.name == "colosseo"
        ):  # what is left of a pavement when two streets and a corner cut it: fingers of stone as thin as a coin. They go to the cobbles
            w = unary_union(
                [
                    Polygon(q.exterior, [r for r in q.interiors if not Polygon(r).buffer(-0.1).is_empty])
                    for q in polys(plan.areas["sidewalk"])
                    if not q.buffer(-0.2).is_empty
                ]
            )
            plan.areas["sidewalk"] = o = w.buffer(-0.08, join_style=2).buffer(0.08, join_style=2).intersection(w)
            plan.areas["sampietrini"] = unary_union([plan.areas["sampietrini"], w.difference(o).buffer(0.02)]).difference(o)
        s.turns()
        s.worn = None
        s.flush = s.meet() if plan.name == "minerva" else s.stones()
        s.rows = []
        s.trod = s.paths()
        old = plan.name == "martes"
        s.arcs = pavement.corners(plan) if old else []
        s.trees = pavement.pines(plan) if old else []
        s.heave = pavement.heave(s.trees)
        s.mouths = s.corners()
        s.drives = pavement.drives(plan) if old else None
        s.drives is not None and prepare(s.drives)
        s.solid = unary_union([Polygon(b["poly"]) for b in plan.d["buildings"] if b.get("solid", True)] or [Point(0, 0)])

    def paths(s):
        """Lines that people have trodden in a meadow, with half their width, and all the room they take."""
        z = s.p.d["zones"].get("trod")
        if not z:
            return None
        from shapely.geometry import LineString

        l = [(LineString(p), h) for h, p in z["lines"]]
        return l, unary_union([p.buffer(h * 1.7 + 0.5) for p, h in l])

    def turns(s):
        """Before a tunnel the pavement opens towards the jamb of the arch: stopped dead, it left a strip of earth that nobody would have."""
        a = s.p.areas
        more = []
        if "sidewalk" not in a or s.p.name == "minerva":
            return
        built = unary_union([Polygon(b["poly"]) for b in s.p.d["buildings"] if b.get("solid", True)] or [Point(1e6, 0)])
        for B in s.p.bores:
            f = np.array([np.sin(B.yaw0), np.cos(B.yaw0)])
            n = np.array([f[1], -f[0]])
            at = lambda d, l: B.p0 - f * d + n * l
            for sg in (-1, 1):
                out = [l for l in np.arange(2.0, 4.6, 0.05) if a["sidewalk"].contains(Point(*at(3.6, sg * l)))]
                if out and out[-1] < 4.45:
                    e = out[-1]
                    more.append(
                        Polygon(
                            [
                                at(3.6, sg * (e - 0.05)),
                                at(2.6, sg * (e + 0.22)),
                                at(1.5, sg * 4.75),
                                at(0.85, sg * 5.25),
                                at(0.6, sg * 5.25),
                                at(0.6, sg * 4.45),
                                at(0.04, sg * 4.45),
                                at(0.04, sg * (e - 0.05)),
                            ]
                        )
                        .buffer(0)
                        .difference(built)
                    )
        if more:
            a["sidewalk"] = unary_union([a["sidewalk"], *more])

    def stones(s):
        """At the Colosseum the kerb turns at every corner (zone `kerbs` of the plan), so no pavement has to slope down where it ends."""
        return None

    def meet(s):
        """The square is as high as the road: pavements stop at its edge with a round corner and slope down to it."""
        a = s.p.areas
        sq = a["travertine"].envelope
        walk = a["sidewalk"].difference(sq)
        more = []
        R = 1.2
        for r in s.p.roads.values():
            for d in (0.0, r.length):
                for sg in (-1, 1):
                    c = r.at(d, sg * r.width / 2)[0]
                    if sq.distance(Point(*c)) > 1.2:
                        continue
                    t = r.at(min(r.length, d + 0.5), 0)[0] - r.at(max(0, d - 0.5), 0)[0]
                    t = t / np.linalg.norm(t) * (1 if d == 0 else -1)
                    n = r.at(d, sg * (r.width / 2 + 1))[0] - c
                    e = c + t * max(0, next((q for q in np.arange(0, 2.5, 0.01) if not sq.contains(Point(*(c + t * q + n * 0.3)))), 0))
                    m = e + (t + n) * R
                    more.append(Polygon([e - t * 0.02, e + t * R, m, e + n * R - t * 0.02]).difference(Point(*m).buffer(R, 24)))
        more = unary_union(more)
        a["sidewalk"] = walk.difference(more)
        a["travertine"] = unary_union([a["travertine"], more.buffer(0.004)])
        return unary_union([sq, more])

    def corners(s):
        """Where a street cuts the pavement of another."""
        if s.p.name == "colosseo":
            return None
        R = list(s.p.roads.values())
        cuts = [
            r.ribbon(*((r.width / 2, r.width / 2 + w) if sg > 0 else (-r.width / 2 - w, -r.width / 2)), 0, r.length).intersection(
                q.ribbon(-q.width / 2, q.width / 2, 0, q.length)
            )
            for r in R
            for q in R
            if q is not r
            for sg, w in ((1, r.walkL), (-1, r.walkR))
            if w
        ]
        g = unary_union([c for c in cuts if not c.is_empty and c.area > 0.5] or [Point(1e6, 1e6)])
        prepare(g)
        return None if g.geom_type == "Point" else g

    def emit(
        s,
        chunk,
        mat,
        poly,
        to_xz,
        to_uv,
        chart_box,
        lift=0.0,
        dens=8,
        tint=(1, 1, 1, 0.5),
        mask=None,
        cell=1.0,
        edge=None,
        big=None,
        chart=None,
        on=None,
    ):
        """Fills `poly`, given in flat local coordinates, with cells; `to_xz` puts them in the world. Where the ground is level cells join up to `big`, so many across and so many along: triangles are for slopes."""
        V, F, n = [], [], 0
        prepare(poly)
        under = None if on is None else shapely.STRtree(shapely.polygons(on[0][on[1]][:, :, [0, 2]]))
        for a, b, c, d in s.cells(poly.bounds, cell, big, to_xz):
            q = sbox(a, b, c, d)
            if on is not None:  # folded where the sheet under it folds
                for k in under.query(q):
                    for t in polys(poly.intersection(q).intersection(under.geometries[k])):
                        v, f = earclip(t)
                        V.append(v)
                        F.append(f + n)
                        n += len(v)
                continue
            if poly.covers(q):
                V.append(np.array([[a, b], [c, b], [c, d], [a, d]]))
                F.append(np.array([[0, 1, 2], [0, 2, 3]]) + n)
                n += 4
                continue
            if not poly.intersects(q):
                continue
            for p in polys(poly.intersection(q)):
                v, f = earclip(p)
                V.append(v)
                F.append(f + n)
                n += len(v)
        if not V:
            return
        L = np.vstack(V)
        F = np.vstack(F)
        _, k, inv = np.unique(np.round(L, 4), axis=0, return_index=True, return_inverse=True)
        L = L[k]
        F = inv.reshape(-1)[F]
        W = to_xz(L)
        y = s.p.y(W[:, 0], W[:, 1]) if on is None else heights(*on, W)
        e = 0.25
        N = np.stack(
            [
                -(s.p.y(W[:, 0] + e, W[:, 1]) - s.p.y(W[:, 0] - e, W[:, 1])) / (2 * e),
                np.ones(len(W)),
                -(s.p.y(W[:, 0], W[:, 1] + e) - s.p.y(W[:, 0], W[:, 1] - e)) / (2 * e),
            ],
            1,
        )
        N /= np.linalg.norm(N, axis=1)[:, None]
        bx = chart_box
        ch = s.b.atlas.chart(bx[2] - bx[0], bx[3] - bx[1], dens) if chart is None else chart
        if lift > 0 and s.trees:
            h = s.heave
            y = y + h(W[:, 0], W[:, 1])
            N = (
                N
                - np.stack(
                    [h(W[:, 0] + 0.1, W[:, 1]) - h(W[:, 0] - 0.1, W[:, 1]), 0 * y, h(W[:, 0], W[:, 1] + 0.1) - h(W[:, 0], W[:, 1] - 0.1)], 1
                )
                / 0.2
            )
            N /= np.linalg.norm(N, axis=1)[:, None]
        s.b.add(
            chunk,
            mat,
            np.stack([W[:, 0], y + lift * (s.fall(W) if lift else 1), W[:, 1]], 1),
            N,
            up_facing(W, F),
            to_uv(L, W),
            tint(L, W) if callable(tint) else tint,
            mask(L, W) if callable(mask) else (mask or (0, 0, 0, 0)),
            L - np.array(bx[:2]),
            ch,
        )
        return ch

    def cells(s, b, cell, big, to_xz):
        """Rectangles that cover a box. At the Colosseum they hang from one grid for the whole place: two sheets that meet on a slope then share the points of their edge, and no crack opens."""
        x0, y0, x1, y1 = b
        if not big:
            X, Y = (np.linspace(p, q, max(1, round((q - p) / cell)) + 1) for p, q in ((x0, x1), (y0, y1)))
            k = (1, 1)
        else:
            X, Y = (np.arange(np.floor(p / cell + 1e-6), np.ceil(q / cell - 1e-6) + 1) * cell for p, q in ((x0, x1), (y0, y1)))
            k = tuple(max(1, round(v / cell)) for v in big)
        if big:
            X, Y = (np.r_[p, Q[2:]] if len(Q) > 2 and Q[1] - p < 0.1 else Q for Q, p in ((X, x0), (Y, y0)))
            X, Y = (np.r_[Q[:-2], q] if len(Q) > 2 and q - Q[-2] < 0.1 else Q for Q, q in ((X, x1), (Y, y1)))  # no slivers
        # they join on the grid too, not from the corner of each sheet
        cut = lambda Q, m: (
            sorted({0, len(Q) - 1, *(i for i in range(len(Q)) if round(Q[i] / cell) % m == 0)}) if m > 1 else list(range(len(Q)))
        )
        I, J = cut(X, k[0]), cut(Y, k[1])
        for i0, i1 in zip(I, I[1:]):
            for j0, j1 in zip(J, J[1:]):
                if i1 - i0 > 1 or j1 - j0 > 1:
                    gx, gy = np.meshgrid(*(np.linspace(Q[a], Q[b], (b - a) * 3 + 1) for Q, a, b in ((X, i0, i1), (Y, j0, j1))))
                    u, v = ((q.ravel() - q.min()) / np.ptp(q) for q in (gx, gy))
                    W = to_xz(np.stack([gx.ravel(), gy.ravel()], 1))
                    h = s.p.y(W[:, 0], W[:, 1])
                    c = h.reshape(gx.shape)
                    # level, or leaning as one table: what is lost is less than the thickness of the mortar
                    if (
                        np.abs((c[0, 0] * (1 - u) + c[0, -1] * u) * (1 - v) + (c[-1, 0] * (1 - u) + c[-1, -1] * u) * v - h).max() < 0.002
                        and np.ptp(h) < 0.1
                    ):
                        yield X[i0], Y[j0], X[i1], Y[j1]
                        continue
                for i in range(i0, i1):
                    for j in range(j0, j1):
                        yield X[i], Y[j], X[i + 1], Y[j + 1]

    def inside(s, g):
        """What is inside the picture and outside the tunnels: there the ground is theirs."""
        g = g.difference(s.p.holes)
        return g if s.only is None else g.intersection(s.only)

    def fall(s, X):
        """1 on open ground, 0 at the mouth of a tunnel: pavements come down to the road before going in, two stones long. Where a side street cuts them they slope, for prams."""
        X = np.atleast_2d(X)
        k = np.ones(len(X))
        for b in s.p.bores:
            d = b.depth(X)
            near = np.linalg.norm(X - b.p0, axis=1) < 9
            k = np.where(near, np.minimum(k, np.clip((d - 0.45) / 2.3, 0, 1)), k)  # two stones long
        if s.mouths is not None:
            k = np.minimum(k, np.clip((distance(s.mouths, points(X)) - 0.02) / 1.15, 0.12, 1))
        if s.drives is not None:
            k = np.minimum(k, np.clip((distance(s.drives, points(X)) - 0.02) / 0.95, 0.16, 1))
        if s.flush is not None:
            k = np.minimum(k, np.clip((distance(s.flush, points(X)) - 0.02) / 1.3, 0.03, 1))
        return np.where(contains_xy(s.p.holes, X[:, 0], X[:, 1]), 0, k)

    # the kerb that goes round behind the barriers is out of sight: a phone does without it
    def cell(s, r, k):
        c = r.at(min(r.length, (k + 0.5) * ROW))[0]
        back = "farb" if not r.width and c[1] < 34 else ""
        return back + f"b{int((c[0] + s.p.shift) // s.p.block)}_{int(c[1] // s.p.block)}"

    def local(s, road, world, s0, s1, a, b):
        """A piece of a road, in (along, left) coordinates."""
        g = s.inside(world).intersection(road.ribbon(a, b, max(0, s0 - 0.5), min(road.length, s1 + 0.5)))
        out = []
        for p in polys(g):

            def flat(r):
                S, T = road.project(np.array(r.coords)[:-1])
                return np.stack([S, T], 1)

            q = Polygon(flat(p.exterior), [flat(r) for r in p.interiors]).buffer(0).intersection(sbox(s0, a, s1, b))
            out += polys(q)
        return out

    def roads(s):
        """Carriageways first in the order of the plan, then pavements around what is left."""
        p = s.p
        taken = None
        s.lanes = {}
        for r in p.roads.values():
            g = r.ribbon(-r.width / 2, r.width / 2)
            g = g if taken is None else g.difference(taken)
            s.lanes[r.id] = g
            taken = g if taken is None else taken.union(g)
        s.paved = taken
        squares = {k: v.difference(taken) for k, v in p.areas.items() if k not in ("sidewalk",)}
        walk_all = p.areas.get("sidewalk", Polygon())
        left = walk_all
        for r in p.roads.values():
            n = int(np.ceil(r.length / ROW))
            h = r.width / 2
            for k in range(n):
                s0, s1 = k * ROW, min(r.length, (k + 1) * ROW)
                for surf, q in [(m, t) for q in s.local(r, s.lanes[r.id], s0, s1, -h, h) for m, g in s.sill(r, q) for t in polys(g)]:
                    row = len(s.rows)
                    s.rows.append((r.id, k))
                    s.emit(
                        s.cell(r, k),
                        surf,
                        q,
                        lambda L: r.at(L[:, 0], L[:, 1]),
                        lambda L, W: np.stack([L[:, 1], L[:, 0]], 1),
                        (s0, -h, s1, h),
                        dens=10,
                        mask=(row / 255, k / 255, r.width / 20, 0),
                        cell=1.0,
                        big=(1, 12) if s.p.name == "colosseo" else None,
                        tint=(0.80, 0.80, 0.82, 0.5) if surf == "asphalt" and s.p.name == "colosseo" else (1, 1, 1, 0.5),
                    )
                for sg, w in ((1, r.walkL), (-1, r.walkR)):
                    if not w:
                        continue
                    w += 1.7 * any(
                        np.linalg.norm(r.at((s0 + s1) / 2)[0] - B.p0) < ROW / 2 + 3 for B in p.bores
                    )  # it opens before a tunnel, see `turns`
                    a, b = (h, h + w) if sg > 0 else (-h - w, -h)
                    mine = left.intersection(
                        r.ribbon(a, b, max(0, s0 - 0.5), min(r.length, s1 + 0.5))
                    )  # at a corner two pavements claim the same square
                    for q in s.local(r, mine, s0, s1, a, b):
                        s.emit(
                            s.cell(r, k),
                            "sidewalk",
                            q,
                            lambda L: r.at(L[:, 0], L[:, 1]),
                            lambda L, W: np.stack([L[:, 1], L[:, 0]], 1),
                            (s0, a, s1, b),
                            lift=KERB,
                            cell=0.4
                            if any(
                                abs(r.project(t[None])[0][0] - (s0 + s1) / 2) < ROW / 2 + 2 and abs(r.project(t[None])[1][0]) < b + 1
                                for t in s.trees
                            )
                            and sg > 0
                            else 1.0,
                            dens=10,
                            mask=lambda L, W: np.stack(
                                [
                                    np.clip(1 - np.abs(np.abs(L[:, 1]) - h) / w, 0, 1),
                                    np.clip(np.abs(np.abs(L[:, 1]) - h) / w, 0, 1),
                                    0 * L[:, 0],
                                    0 * L[:, 0],
                                ],
                                1,
                            ),
                        )
                    left = left.difference(r.ribbon(a, b, s0, s1))
        s.squares = {}
        s.sheets = {}
        if s.p.name == "colosseo":  # what belongs to no street: the pavement that turns a corner, and the one that goes round the monument
            face = unary_union([taken] + [v for k, v in squares.items() if k == "sampietrini"])
            prepare(face)
            for q in polys(s.inside(left)):
                if q.area < 0.02:
                    continue
                c = q.centroid
                far = lambda L, W: (lambda d: np.stack([np.clip(1 - d, 0, 1), np.clip(d, 0, 1), 0 * d, 0 * d], 1))(
                    distance(face, points(W)) / 1.6
                )
                x0, z0, x1, z1 = q.bounds
                for x in np.arange(x0, x1, 24.0):
                    for z in np.arange(z0, z1, 24.0):
                        for t in polys(q.intersection(sbox(x, z, x + 24, z + 24))):
                            s.emit(
                                f"b{int((t.centroid.x + s.p.shift) // s.p.block)}_{int(t.centroid.y // s.p.block)}",
                                "sidewalk",
                                t,
                                lambda L: L,
                                lambda L, W: W,
                                t.bounds,
                                lift=KERB,
                                dens=6,
                                mask=far,
                            )
        for surf, g in squares.items():
            g = s.inside(g.buffer(-0.01).buffer(0.035))  # a finger under the edge of the road: no light through the seam
            for i, q in enumerate(polys(g)):
                if q.area < 1:
                    continue
                s.squares.setdefault(surf, []).append(q)
                if surf == "grass":
                    s.lawn(q)
                    continue
                b = q.bounds
                c = "_".join(str(int((v + o) // s.p.block)) for v, o in zip(q.centroid.coords[0], (s.p.shift, 0)))
                s.sheets.setdefault(surf, []).append(
                    (
                        q,
                        s.emit(
                            f"b{c}",
                            {"travertine": "paving"}.get(surf, surf),
                            q,
                            lambda L: L,
                            lambda L, W: W,
                            b,
                            lift=-0.004,
                            big=(8, 8) if s.p.name == "colosseo" else None,
                            dens=8 if q.area < 900 else 5,
                            tint=(0.60, 0.555, 0.47, 0.6) if surf == "travertine" else (1, 1, 1, 0.5),
                        ),
                    )
                )
        s.covered = unary_union([taken, walk_all] + [q for v in s.squares.values() for q in v])

    def sill(s, r, q):
        """Where the cobbles take over along an asphalt street: [(what it is made of, the piece)]. The row of slabs between the two is laid by arena.py."""
        z = s.p.d["zones"].get("sills", {}).get(r.id)
        if not z:
            return [(r.surface, q)]
        cut, way = z
        up, down = q.intersection(sbox(cut, -99, 1e4, 99)), q.intersection(sbox(-99, -99, cut, 99))
        return [("sampietrini", up if way > 0 else down), (r.surface, down if way > 0 else up)]

    def steps(s, L, W):
        """Where feet have passed the grass gives up, first in the middle."""
        k = np.max([np.clip(1.25 - distance(l, points(W)) / (1.35 * h), 0, 1) for l, h in s.trod[0]], 0)
        return np.stack([k, 0 * k, 0 * k, 0 * k], 1)

    def draped(s, L, W):
        """The picture of the grass lies on the slope as it does on the level: thrown from above it came down the bank in stripes."""
        c = W - np.array([0, 60.0])
        return W + c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-6) * (s.p.y(W[:, 0], W[:, 1]) * 0.32)[:, None]

    def burnt(s, L, W):
        m = np.zeros((len(W), 4))
        m[:, 0] = bare(W[:, 0], W[:, 1])
        return m

    def patchy(s, L, W):
        """Two measures of difference, a pace and eight metres: where the water stops it is greener, where it runs off it is straw."""
        a, b = lumps(W[:, 0] / 8, W[:, 1] / 8, 5), lumps(W[:, 0] / 1.3, W[:, 1] / 1.3, 9)
        c = 1 + 0.20 * a + 0.16 * b
        return np.clip(np.stack([c * (1 + 0.05 * a), c, c * (1 - 0.08 * a), np.full(len(W), 0.5)], 1), 0.3, 1.25)

    def lawn(s, g, tile=24.0):
        """A lawn is large and its light is soft: tiles, with few texels each."""
        x0, z0, x1, z1 = g.bounds
        if s.p.name == "colosseo":
            x0, z0 = np.floor(x0 / tile) * tile, np.floor(z0 / tile) * tile  # tiles end on the grid of their cells
        for x in np.arange(x0, x1, tile):
            for z in np.arange(z0, z1, tile):
                for q in polys(g.intersection(sbox(x, z, x + tile, z + tile))):
                    if q.area <= 0.02:
                        continue
                    ch = s.emit(
                        f"land{int(x // 120)}_{int(z // 120)}",
                        "grass",
                        q,
                        lambda L: L,
                        s.draped if s.p.name == "colosseo" else lambda L, W: W,
                        q.bounds,
                        lift=-0.004,
                        dens=2.5,
                        cell=1.5,
                        **(dict(big=(3, 3), mask=s.burnt, tint=s.patchy) if s.p.name == "colosseo" else {}),
                    )
                    if ch is None:
                        continue
                    lawn = s.b.items[(f"land{int(x // 120)}_{int(z // 120)}", "grass")][-1]
                    lawn = lawn[0], lawn[2]
                    # a trodden path is a sheet of its own on the lawn, with cells as small as a step and the light of what it lies on: a phone does without it (chunks called farb, see level.ts)
                    for t in polys(q.intersection(s.trod[1])) if s.trod else []:
                        if t.area > 0.02:
                            s.emit(
                                f"farbland{int(x // 120)}_{int(z // 120)}",
                                "grass",
                                t,
                                lambda L: L,
                                lambda L, W: W,
                                q.bounds,
                                lift=0.02,
                                dens=2.5,
                                cell=0.75,
                                big=(0.75, 0.75),
                                mask=s.steps,
                                chart=ch + LENT if ch >= 0 else -1,
                                on=lawn,
                            )

    def kerbs(s, stone="kerb", width=0.13):
        """Kerb stones about a metre long, laid along a string, wherever a pavement meets the road."""
        rng = np.random.default_rng(5)
        walk = s.p.areas.get("sidewalk")
        s.string, s.laid = [], []  # how far each stone is from the mason's string, for the audit
        if walk is None:
            return
        prepare(walk)
        s.underlay()
        paved, turned = s.paved, s.lines()
        if turned:
            paved = unary_union([s.paved] + s.squares.get("sampietrini", []))
            prepare(paved)
        for r in [*s.p.roads.values(), *turned]:
            for sg, w in ((1, r.walkL), (-1, r.walkR)):
                if not w:
                    continue
                d = 0.0
                edge = lambda q: (
                    0 < q < r.length
                    and contains_xy(walk, *r.at(q, sg * (r.width / 2 + 0.06))[0])
                    and contains_xy(paved, *r.at(q, sg * (r.width / 2 - 0.06))[0])
                )
                stood = lambda q: (
                    0 < q < r.length
                    and float(s.fall(r.at(q, sg * (r.width / 2 + 0.3))[0])[0]) > 0.02
                    and contains_xy(walk, *r.at(q, sg * (r.width / 2 + 0.3))[0])
                    and contains_xy(paved, *r.at(q, sg * (r.width / 2 - 0.3))[0])
                )
                while d < r.length - (0.2 if turned else 0.4):
                    l = min(rng.uniform(0.8, 1.15) if r not in turned else rng.uniform(0.42, 0.58), r.length - d)
                    if turned:  # a stone ends where the edge ends, and the next one begins there: at a corner no hole and no two stones in one place
                        if not edge(d + 0.02):
                            d += 0.05
                            continue
                        l = next((e for e in np.arange(0.05, l, 0.05) if not edge(d + e)), l)
                        if l < 0.1:
                            d += l
                            continue
                    m = d + l / 2
                    c = r.at(m, sg * (r.width / 2 + 0.3))[0]
                    f = r.at(m, sg * (r.width / 2 - 0.3))[0]
                    low = float(s.fall(c)[0])
                    if (
                        low > 0.02
                        and (turned or contains_xy(walk, *c) and contains_xy(paved, *f))
                        and (s.only is None or contains_xy(s.only, *c))
                    ):
                        a, b = (
                            r.at(d + 0.0015, sg * (r.width / 2 + width / 2 - 0.012))[0],
                            r.at(d + l - 0.0015, sg * (r.width / 2 + width / 2 - 0.012))[0],
                        )
                        A, B = (
                            np.array(
                                [
                                    q[0],
                                    s.p.y(q[0], q[1])
                                    + 0.8 * float(s.heave(q[0], q[1]))
                                    + KERB * float(s.fall(r.at(e, sg * (r.width / 2 + 0.3))[0])[0]),
                                    q[1],
                                ]
                            )
                            for q, e in ((a, d + 0.01), (b, d + l - 0.01))
                        )
                        U = B - A
                        L = np.linalg.norm(U)
                        U = U / L
                        W = unit(np.cross(U, UP)) * (1 if sg > 0 else -1)
                        # front of the stone looks at the road. The mason pulled a string: seen from the saddle, along the line, six millimetres from a stone to the next are a kerb that jerks
                        # stones of one quarry, laid by one hand: the colour drifts slowly along the street, and from a stone to the next it hardly moves
                        lift, nudge = rng.uniform(-0.003, 0.004), rng.uniform(-0.0015, 0.0015)
                        g = 0.60 + 0.035 * np.sin(d * 0.11 + sg * 2) + 0.02 * np.sin(d * 0.43) + rng.uniform(-0.035, 0.035)
                        g *= 0.84 if s.p.name == "colosseo" else 1
                        warm = (g, g * rng.uniform(0.97, 1), g * rng.uniform(0.93, 0.97), rng.uniform(0.3, 0.8))
                        worn = rng.random()
                        uv = (rng.uniform(0, 9), rng.uniform(0, 9))
                        ends = "" if stood(d - 0.5) and stood(d + l + 0.5) else "lr"
                        # on a hill the pavement leans: two millimetres were not enough to keep it under the stone
                        along, up = U * (1 if np.cross(U, UP) @ W > 0 else -1), unit(np.cross(W, U) * (1 if np.cross(W, U)[1] > 0 else -1))
                        mid = (A + B) / 2 + UP * ((0.006 + lift) * min(1, low * 4) + (0.006 if s.trees else 0.002) - 0.13) + W * nudge
                        round_ = rng.uniform(0.016, 0.03)
                        gap = rng.uniform(0.001, 0.004)
                        s.b.box(
                            s.cell(r, d // ROW),
                            stone,
                            mid,
                            along,
                            up,
                            W,
                            (L - gap * 2, 0.26, width + 0.02),
                            bevel=round_,
                            tint=warm,
                            mask=(0, 0.6, 0, worn),
                            dens=8,
                            faces="u" + ends,
                            uv0=uv,
                        )
                        s.string.append(abs(nudge))
                        s.laid += [(*a, *b)] if turned else []
                        # earth and mortar show in the joints, never the void. A crack measured from inside would be black: it borrows the light of the stone over it
                        ch = s.cell(r, d // ROW)
                        lent = int(s.b.items[(ch, stone)][-1][7][0]) + LENT if s.b.atlas else -1
                        e, m0 = along * (L / 2 + 0.02), (A + B) / 2 - UP * 0.015
                        f0, r0 = W * (width / 2 + 0.001), -W * 0.09
                        s.b.add(
                            ch,
                            "cement",
                            [m0 - e + f0, m0 + e + f0, m0 + e + r0, m0 - e + r0, m0 - e + f0 - UP * 0.24, m0 + e + f0 - UP * 0.24],
                            [UP, UP, UP, UP, W, W],
                            [(0, 1, 2), (0, 2, 3), (4, 5, 1), (4, 1, 0)],
                            (0, 0),
                            (0.23, 0.21, 0.185, 0.9),
                            (0, 1, 0, 0),
                            (L / 2, 0.07),
                            lent,
                        )
                        s.face(
                            s.cell(r, d // ROW),
                            stone,
                            mid + W * (width / 2 + 0.01),
                            along,
                            up,
                            W,
                            L / 2 - gap,
                            max(0.13, 0.26 - KERB * low),
                            round_,
                            warm,
                            worn,
                            uv,
                        )
                    d += l

    def lines(s):
        """Edges that no street has: corners, and the paving round the monument. Streets without a width, with the pavement on their left."""
        out = []
        for i, l in enumerate(s.p.d["zones"].get("kerbs", {}).get("lines", [])):
            out.append(
                type(next(iter(s.p.roads.values())))(
                    {
                        "id": f"kerb{i}",
                        "surface": "",
                        "width": 0,
                        "walkL": 1.6,
                        "walkR": 0,
                        "closed": False,
                        "step": 0.5,
                        "pts": [[x, 0, z] for x, z in l],
                    }
                )
            )
        return out

    def gaps(s):
        """Metres of pavement that look at a carriageway with no kerb between them."""
        if not s.laid:
            return []
        from shapely.geometry import LineString

        walk = s.p.areas["sidewalk"]
        face = unary_union([s.paved] + s.squares.get("sampietrini", []))
        kerb = unary_union([LineString([l[:2], l[2:]]).buffer(0.16, cap_style=2) for l in s.laid]).buffer(0.03)
        edge = walk.boundary.intersection(face.buffer(0.03)).difference(kerb)
        edge = edge if s.only is None else edge.intersection(s.only.buffer(-0.5))
        from shapely.ops import linemerge

        edge = linemerge(edge) if edge.geom_type == "MultiLineString" else edge
        return [
            (round(g.length, 2), *np.round(g.coords[0], 2).tolist(), *np.round(g.coords[-1], 2).tolist())
            for g in getattr(edge, "geoms", [edge])
            if g.length > 0.3 and float(s.fall(np.array(g.interpolate(0.5, True).coords[0]))[0]) > 0.9
        ]  # inside a tunnel the pavement is as low as the road

    def face(s, chunk, stone, O, U, V, W, h, buried, b, tint, worn, uv):
        """The side of a stone that looks at the road. Tyres and gutter water keep it darker than the top, and darker still at the foot.
        What is under the road borrows the light of the line where it comes out: measured down there, one stone in ten came out lit and the others black."""
        k = 0.29 * b
        ys = [0, buried, min(buried + 0.035, 0.21), 0.26 - b, 0.26 - k]
        dark, foot = (0.46, 0.46, 0.72, 0.82, 0.9), (1, 1, 0.85, 0.55, 0.5)
        P, N, T, M, Q = [], [], [], [], []
        for j, y in enumerate(ys):
            for e in (-1, 1):
                x = e * (h - (k if j == 4 else 0))
                P.append(O + U * x + V * (y - 0.13) - W * (k if j == 4 else 0))
                N.append(unit(W + V + U * e * 0.3) if j == 4 else W)
                T.append((*(c * dark[j] for c in tint[:3]), tint[3]))
                M.append((0, foot[j], 0, worn))
                Q.append((x + h, y))
        Q = np.array(Q)
        s.b.add(
            chunk,
            stone,
            P,
            N,
            [t for j in range(4) for t in ((j * 2, j * 2 + 1, j * 2 + 3), (j * 2, j * 2 + 3, j * 2 + 2))],
            Q + uv,
            T,
            M,
            np.stack([Q[:, 0], np.maximum(0, Q[:, 1] - buried)], 1),
            s.b.atlas.chart(2 * h, 0.26 - buried, 10) if s.b.atlas else -1,
        )

    def underlay(s, cell=6.0):
        """Dark earth a hand below everything that is paved: where two pieces do not quite meet one sees ground, not sky."""
        cell = 3.0 if s.p.name == "colosseo" else cell  # next to a bank six metres of flat earth come up through the cobbles
        P, F = [], []
        soft = s.squares.get("grass")
        near = (
            (s.covered.difference(unary_union(soft).buffer(-1)) if soft else s.covered)
            .buffer(0.2 if s.p.name == "colosseo" else 1.5)
            .difference(s.p.holes.buffer(0.1))
        )
        x0, z0, x1, z1 = near.bounds
        prepare(near)
        for box in (
            s.cells((x0, z0, x1, z1), cell, (12, 12) if s.p.name == "colosseo" else None, lambda L: L)
            if s.p.name == "colosseo"
            else ((x, z, x + cell, z + cell) for x in np.arange(x0, x1, cell) for z in np.arange(z0, z1, cell))
        ):
            for q in polys(near.intersection(sbox(*box))):
                v, f = earclip(q)
                F += [tuple(t + len(P)) for t in np.asarray(f)]
                P += [tuple(k) for k in v]
        P = np.array(P)
        low = s.p.y(P[:, 0], P[:, 1])
        if s.p.name == "colosseo":
            low = np.maximum(
                low - 1.15, np.min([s.p.y(P[:, 0] + a, P[:, 1] + b) for a in (-2.2, 0, 2.2) for b in (-2.2, 0, 2.2)], 0)
            )  # as low as the lowest ground around, or on a bank it comes up between two points
        s.b.add(
            "under",
            "cement",
            np.stack([P[:, 0], low - 0.13, P[:, 1]], 1),
            UP,
            up_facing(P, np.array(F)),
            P,
            (0.27, 0.245, 0.21, 0.9),
            (0, 1, 0, 0),
        )

    def skirts(s):
        """Where a pavement ends without a kerb its thickness shows: at the head of a street, along a lawn."""
        walk = s.p.areas.get("sidewalk")
        if walk is None:
            return
        solid = unary_union([Polygon(b["poly"]).buffer(0.05) for b in s.p.d["buildings"]] + [s.p.holes])
        rng = np.random.default_rng(8)
        turned = s.lines()

        def kerbed(m):
            if any(-0.05 < q.project(m)[0][0] < q.length + 0.05 and abs(q.project(m)[1][0]) < 0.2 for q in turned):
                return True
            for r in s.p.roads.values():
                (a,), (t,) = r.project(m)
                if (r.walkL if t > 0 else r.walkR) and abs(abs(t) - r.width / 2) < 0.2 and 0.3 < a < r.length - 0.3:
                    return True
            return False

        for q in polys(s.inside(walk)):
            for ring in [q.exterior, *q.interiors]:
                C = np.array(ring.segmentize(2.5).coords)
                for a, b in zip(C[:-1], C[1:]):
                    d = b - a
                    l = np.linalg.norm(d)
                    if l < 0.02:
                        continue
                    d /= l
                    n = np.array([d[1], -d[0]])
                    m = (a + b) / 2
                    n = -n if contains_xy(q, *(m + n * 0.04)) else n
                    o = m + n * 0.06
                    if contains_xy(walk, *o) or contains_xy(solid, *o) or contains_xy(s.paved, *o) and kerbed(m):
                        continue
                    k = float(s.fall(m)[0]) * KERB
                    if k < 0.01:
                        continue
                    A, B = (v3(p[0], s.p.y(*p) + k + 0.002, p[1]) for p in (a, b))
                    U = B - A
                    N = v3(n[0], 0, n[1])
                    if np.cross(U, UP) @ N < 0:
                        A, B, U = B, A, -U
                    g = rng.uniform(0.52, 0.6)
                    L = np.linalg.norm(U)
                    s.b.panel(
                        f"b{int((m[0] + s.p.shift) // s.p.block)}_{int(m[1] // s.p.block)}",
                        "kerb",
                        A - UP * (k + 0.06),
                        U,
                        UP,
                        [0, L],
                        [0, 0.07, k + 0.06],
                        tint=(g, g * 0.97, g * 0.92, 0.7),
                        mask=lambda x, y: (0, 0.6, 0, 0.4),
                        dens=8,
                        sunk=0.07,
                    )

    def land(s, tile=24.0, dens=2.5):
        """Everything else, down to the edge of the plan."""
        x0, z0, x1, z1 = s.p.d["bounds"]
        bank = s.p.name == "colosseo"
        slope = bank or s.p.name in ("borgata", "martes")
        free = s.inside(sbox(x0, z0, x1, z1).difference(s.covered.buffer(-0.3 if slope else -0.02)))
        free = free.difference(
            unary_union(
                [
                    Polygon(b["poly"]).buffer(-0.45)
                    for b in s.p.d["buildings"]
                    if b.get("solid", True) and not b.get("pilotis") and not b.get("portico")
                ]
            )
        )  # nobody sees the earth under a house, and a room may want its floor there
        close = s.covered.buffer(1.5)
        prepare(
            close
        )  # what lies by the road is seen from two metres, and there the light of a kerb or a gate is as fine as on the asphalt
        # on a slope two sheets with cells of different size do not meet, and the sky came through in white dashes: the far one goes on for a metre under the near one, and the near one under the road
        lap, low = (1.0, (-0.02, -0.045)) if bank else (1.0, (-0.004, -0.02)) if slope else (0.04, (0, 0))
        for i in range(int(np.ceil((x1 - x0) / tile))):
            for j in range(int(np.ceil((z1 - z0) / tile))):
                b = (x0 + i * tile, z0 + j * tile, min(x1, x0 + (i + 1) * tile), min(z1, z0 + (j + 1) * tile))
                g = free.intersection(sbox(*b))
                k = 0
                for q, d in [(q, 0) for q in polys(g.intersection(close))] + [
                    (q, 9)
                    for q in polys((free.intersection(sbox(*b).buffer(0.06, join_style=2)) if slope else g).difference(close.buffer(-lap)))
                ]:
                    if q.area < 0.02:
                        continue
                    s.emit(
                        f"land{i // (6 if s.p.name == 'martes' else s.p.block // 16)}_{j // (6 if s.p.name == 'martes' else s.p.block // 16)}",
                        "sidewalk" if s.p.name == "sanlorenzo" else "land",
                        q,
                        lambda L: L,
                        lambda L, W: W,
                        q.bounds,
                        **{
                            "dens": dens if d > 1 else 8,
                            "cell": 2.0 if d > 1 or bank else 1.0,
                            "lift": low[int(d > 1)],
                            "big": (8, 8) if bank else (1, 1) if slope else None,
                            **(s.worn(q) if s.worn else {}),
                        },
                    )
                    k += 1


def lumps(x, z, seed):
    """Smooth chance between -1 and 1, one lump in a unit."""
    i, j = np.floor(x), np.floor(z)
    f, g = x - i, z - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    r = lambda a, b: (lambda v: v - np.floor(v))(np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453)
    return ((r(i, j) * (1 - f) + r(i + 1, j) * f) * (1 - g) + (r(i, j + 1) * (1 - f) + r(i + 1, j + 1) * f) * g) * 2 - 1


def bare(x, z):
    """How much of the bank of the Colosseum is earth and no grass: a quarter of it, in patches as large as a room with the edges eaten."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    v = lumps(x / 7, z / 7, 3) + 0.55 * lumps(x / 2.6, z / 2.6, 4) + 0.25 * lumps(x / 1.1, z / 1.1, 6)
    return np.clip((v - 0.22) / 0.35, 0, 1)


FINE, WIDE = 0.08, 0.22  # metres on the two sides of a line in which its distance is told: cracks and paint, edges of the patches


def _paint_road(job):
    """One road, in road coordinates. Tone: repaving, wheel polish, drips. Everything with an edge is kept as a distance, so that the shader cuts it
    sharp at any zoom: patches (their edge, and the tone inside), cracks (how near, and on which side: a ridge between two texels would come out in dashes), paint."""
    from scipy.ndimage import gaussian_filter, zoom

    length, width, seed, (W, H), marks, wear, shade = job
    px = W / ROW
    n = int(np.ceil(length / ROW))
    w, hw, py = W * n, width / 2, H / width
    rng = np.random.default_rng(seed)

    def noise(sx, sy, o, cols):
        a = np.zeros((H, cols), np.float32)
        amp = 1.0
        L = cols / px
        for k in range(o):
            gx, gy = max(3, int(L / sx * 2**k)), max(3, int(width / sy * 2**k))
            a += zoom(rng.normal(size=(gy + 3, gx + 3)).astype(np.float32), (H / gy, cols / gx), order=1)[:H, :cols] * amp
            amp *= 0.55
        a = gaussian_filter(a, 1.0)
        return a / a.std()

    # noise is drawn once on a stretch and slid around: cheap, and nobody can tell
    stretch = min(w, 4 * W)
    big = noise(6, 3, 3, w)
    mid = noise(1.2, 0.8, 3, stretch)
    fine = noise(0.35, 0.25, 2, stretch)
    slow = noise(8, 60, 2, w)[:1]
    wob = noise(1.5, 50, 2, w)[:1]

    def cut(a, i0, i1):
        o = int(rng.integers(0, max(1, a.shape[1] - (i1 - i0)))) if i1 - i0 < a.shape[1] else 0
        return a[:, np.arange(o, o + i1 - i0) % a.shape[1]]

    T = 0.5 + 0.034 * big + 0.022 * mid[:, np.arange(w) % stretch]
    y = ((np.arange(H) + 0.5) / py - hw)[:, None]
    C = np.zeros((H, w), np.float32)
    V = np.ones((H, w), np.float32)
    F = np.full((H, w), -9, np.float32)
    P = np.full((H, w), 0.5, np.float32)
    # wheels polish two lines per lane, the middle of the lane keeps the oil
    for c, a, k in (
        (-hw * 0.72, 0.062, 0.25),
        (-hw * 0.24, 0.062, 0.25),
        (hw * 0.24, 0.062, 0.25),
        (hw * 0.72, 0.062, 0.25),
        (-hw * 0.48, -0.07, 0.2),
        (hw * 0.48, -0.07, 0.2),
    ):
        T += a * np.exp(-(((y - c - wob * 0.05) / k) ** 2)) * (0.7 + 0.3 * slow)
    rx, ry = int(np.ceil(FINE * px)) + 1, int(np.ceil(FINE * py)) + 1
    near = np.array([(i, j) for i in range(-rx, rx + 1) for j in range(-ry, ry + 1)])

    def crack(x0, y0, dx, dy, l, wd=0.012, turn=0.35, deep=0, shut=0.15):
        m = max(2, int(l / 0.02))
        aim = np.arctan2(dy, dx)
        e = rng.normal(size=m) * turn * 0.35
        g = np.empty(m)
        v = 0.0
        for i in range(m):
            v = v * 0.94 + e[i]
            g[i] = v
        X, Y = x0 + np.cumsum(np.cos(aim + g)) * 0.02, y0 + np.cumsum(np.sin(aim + g)) * 0.02
        t = np.linspace(0, 1, m)
        q = max(3, int(l / 0.3))
        half = wd / 2 * np.interp(t, np.linspace(0, 1, q), rng.uniform(0.35, 1.25, q)) * np.clip(np.minimum(t, 1 - t) * l / 0.25, shut, 1)
        ix, iy = np.round(X * px - 0.5).astype(int), np.round((Y + hw) * py - 0.5).astype(int)
        gx, gy = ix[:, None] + near[:, 0], iy[:, None] + near[:, 1]
        ox, oy = (gx + 0.5) / px - X[:, None], (gy + 0.5) / py - hw - Y[:, None]
        far = np.maximum(np.hypot(ox, oy) - half[:, None], 0) / FINE
        side = np.where(np.cos(aim + g)[:, None] * oy - np.sin(aim + g)[:, None] * ox >= 0, 1, -1)
        k = (gx >= 0) & (gx < w) & (gy >= 0) & (gy < H) & (far < 1)
        k[k] &= 1 - far[k] > C[gy[k], gx[k]]
        o = np.argsort(-far[k], kind="stable")
        gx, gy, far, side = (a[k][o] for a in (gx, gy, far, side))
        C[gy, gx] = 1 - far
        V[gy, gx] = side * far  # the nearest is written last, and stays
        if deep < 3:
            for i in np.nonzero(rng.random(m) < 0.003)[0]:
                if l > 0.4:
                    t_ = aim + g[i] + rng.choice([-1, 1]) * rng.uniform(0.6, 1.3)
                    crack(X[i], Y[i], np.cos(t_), np.sin(t_), min(1.5, (l - i * 0.02) * 0.5), wd * 0.7, turn, deep + 1)

    def patch(pts, tone, over=False):
        """A piece of asphalt laid later, from the corners of the cut. Never over another one: where they would cross, no patch."""
        pts = np.asarray(pts, float)
        i0, i1 = max(0, int((pts[:, 0].min() - 0.5) * px)), min(w, int((pts[:, 0].max() + 0.5) * px))
        if i1 - i0 < 6:
            return None
        X = ((np.arange(i0, i1) + 0.5) / px)[None]
        d = np.full((H, i1 - i0), 9.0)
        inside = np.zeros((H, i1 - i0), bool)
        for a, b in zip(pts, np.roll(pts, -1, 0)):
            e = b - a
            t = np.clip(((X - a[0]) * e[0] + (y - a[1]) * e[1]) / max(1e-9, e @ e), 0, 1)
            d = np.minimum(d, np.hypot(X - a[0] - t * e[0], y - a[1] - t * e[1]))
            if e[1]:
                inside ^= ((a[1] > y) != (b[1] > y)) & (X < a[0] + (y - a[1]) / e[1] * e[0])
        d = np.where(inside, d, -d)
        S = np.s_[:, i0:i1]
        zone = d > -WIDE - 0.1
        if (F[S][zone] > -WIDE - 0.1).any():
            return None
        F[S] = np.where(zone, d, F[S])
        P[S] = np.where(zone, tone + 0.02 * cut(mid, i0, i1), P[S])
        C[S] = np.where(d > 0, 0, C[S])
        return S, d

    L, s0, U = length, 0.0, rng.uniform
    new = []
    while s0 < L:  # repaving in long pieces, one half older than the other
        l = U(18, 60)
        d = rng.normal(0, 0.045)
        T[:, int(s0 * px) : int(min(L, s0 + l) * px)] += np.where(y > 0.1, d, -d * 0.6)
        if s0 > 0:
            crack(s0, -hw, 0, 1, width, 0.012, 0.1)
        s0 += l
    for s0 in np.arange(0, L, 9):
        (rng.random() < 0.8 * wear) and crack(s0, rng.normal(0.05, 0.04), 1, 0, 9.3, 0.012, 0.12)
    for _ in range(int(L / 4 * wear)):
        crack(U(0, L), U(-hw, hw), rng.normal(), rng.normal(), U(0.8, 4), 0.008)
    for _ in range(
        int(round(L / 38 * wear))
    ):  # crocodile skin: where the wheels pass the ground has given way, and the asphalt lies there in plates as big as a hand
        from scipy.spatial import Voronoi

        at, reach = np.array([U(3, L - 3), rng.choice([-1, 1]) * hw * U(0.42, 0.82)]), np.array([U(0.8, 2.3), U(0.32, 0.55)])
        q = []
        for c in rng.uniform(-1.5, 1.5, (900, 2)) * reach:
            if all(np.hypot(*(c - o)) > 0.15 + 0.1 * np.hypot(*(o / reach)) for o in q):
                q.append(c)  # smaller in the middle, where it gave way first
        net = Voronoi(np.array(q))
        for a, b in net.ridge_vertices:
            if a < 0 or b < 0:
                continue
            A, B = net.vertices[a], net.vertices[b]
            e = np.hypot(*((A + B) / 2 / reach))
            l = np.hypot(*(B - A))
            if e < 1 and l > 0.03 and rng.random() < 1.5 * (1.12 - e):
                crack(*(at + A), *(B - A), l + 0.02, 0.013 - 0.007 * e, 0.12, 3, 0.8)
    # who dug here: a crew for the gas, with a saw; one for the water, in a hurry; and the rain, that needs nobody
    fresh = lambda: 0.5 + rng.choice([-0.19, -0.15, -0.12, -0.09, 0.07, 0.1], p=[0.2, 0.25, 0.2, 0.1, 0.15, 0.1]) + rng.normal(0, 0.015)
    quad = lambda s0, s1, a, b, k=0.0, r=0.03: [
        (s + k * v + rng.normal(0, r), v + rng.normal(0, r)) for s, v in ((s0, a), (s1, a), (s1, b), (s0, b))
    ]
    for _ in range(int(L / 45)):
        s0 = U(4, L - 4)
        new.append(patch(quad(s0, s0 + U(0.5, 0.85), -hw - 0.3, hw + 0.3, U(-0.15, 0.15), 0.02), fresh()))  # pipes across the road
    for _ in range(max(1, int(L / 130))):
        s0 = U(0, L * 0.7)
        a = U(-hw * 0.6, hw * 0.4)
        new.append(patch(quad(s0, s0 + U(18, 40), a, a + U(0.45, 0.6), 0, 0.04), fresh()))  # a trench along it
    for _ in range(
        int(L / 24 * max(0.6, wear))
    ):  # a whole corner of the lane, from the kerb inwards: many short sides, none of them square
        s0, l, d, sg = U(0, L), U(2.6, 7), U(1.1, min(2.6, hw * 1.1)), rng.choice([-1, 1])
        q = np.sort(U(0, l, rng.integers(2, 5)))
        new.append(
            patch(
                [
                    (s0 - 0.1, sg * (hw + 0.4)),
                    *((s0 + k, sg * (hw - d * U(0.62, 1.05))) for k in (0, *q, l)),
                    (s0 + l + U(-0.3, 0.5), sg * (hw + 0.4)),
                ],
                fresh(),
            )
        )
    for _ in range(int(L / 8 * wear)):
        s0 = U(0, L)
        l = rng.choice([U(0.6, 1.8), U(2, 6)])
        a = U(-hw, hw - 0.6)
        new.append(patch(quad(s0, s0 + l, a, a + U(0.6, 1.7), U(-0.06, 0.06)), fresh()))
    for _ in range(int(L / 9 * wear)):
        c, r = (U(0, L), U(-hw, hw)), U(0.13, 0.42)
        t = np.arange(11) / 11 * 2 * np.pi
        k = r * (1 + 0.28 * np.interp(np.arange(11), np.arange(0, 12, 2.2), rng.normal(size=6)))
        new.append(patch(np.stack([c[0] + np.cos(t) * k * 1.25, c[1] + np.sin(t) * k], 1), 0.5 + rng.choice([-0.2, -0.16, -0.1])))
    for _ in range(int(L / 5)):  # oil
        cx, cy, q = U(0, L), rng.normal(0, 0.3) + rng.choice([-1, 1]) * hw * 0.48, U(0.03, 0.16)
        i0, i1 = max(0, int((cx - 0.6) * px)), min(w, int((cx + 0.6) * px))
        X = ((np.arange(i0, i1) + 0.5) / px)[None]
        T[:, i0:i1] -= 0.13 * np.exp(-((((X - cx) ** 2 + (y - cy) ** 2) / q**2) ** 1.4))
    late = np.random.default_rng(seed + 4040)
    for _ in range(int(L / 26)):  # somebody braked: two bands a car apart, faint where they start and black where it stopped
        s0, l, c, k = late.uniform(0, L), late.uniform(2.2, 8.5), late.choice([-1, 1]) * hw * late.uniform(0.36, 0.6), late.normal(0, 0.02)
        i0, i1 = max(0, int(s0 * px)), min(w, int((s0 + l) * px))
        if i1 - i0 < 8:
            continue
        X = ((np.arange(i0, i1) + 0.5) / px - s0)[None]
        t = X / l
        t = t if c < 0 else 1 - t  # each lane brakes its own way
        for e in (-0.68, 0.68):
            (late.random() < 0.85) and np.subtract(
                T[:, i0:i1],
                late.uniform(0.15, 0.25)
                * np.clip(t * 1.3, 0, 1)
                * np.clip((1 - t) * 9, 0, 1)
                * np.exp(-(((y - c - e - k * X) / 0.075) ** 2)),
                out=T[:, i0:i1],
                casting="unsafe",
            )
    dust = np.clip((np.abs(y) - hw + 0.5 + 0.12 * wob) / 0.5, 0, 1) * 0.10
    T += dust
    P += dust * 0.6  # along the edges
    T -= gaussian_filter(np.clip(C * 3 - 2, 0, 1), 4) * 0.13
    M = _marks(np.zeros_like(C), marks, px, hw, y)
    zebra = [(a, b) for kind, a, b, *_ in marks if kind == "zebra"]
    walk = [slice(max(0, int(a * px)), max(0, int(b * px))) for a, b in zebra]
    whole = [float(M[:, q].sum()) for q in walk]
    for (
        q
    ) in new:  # who digs through a line does not paint it again; through a crossing he has to, and there the stripes go on over his patch
        if q and rng.random() < 0.6:
            gone = np.clip(0.5 - q[1] / (2 * FINE), 0, 1)
            at = (np.arange(w)[None, q[0][1]] + 0.5) / px
            gone = np.where(np.any([(at > a - 0.3) & (at < b + 0.3) for a, b in zebra], 0) if zebra else False, 1, gone)
            M[q[0]] = np.minimum(M[q[0]], gone)
    for q, was in zip(walk, whole):
        if float(M[:, q].sum()) < was * 0.995:
            raise SystemExit(f"a crossing with its stripes dug away, at {q.start / px:.1f} m of a road")
    return [np.clip(a, 0, 1) for a in (T + shade, 0.5 + F / (2 * WIDE), P + shade * 0.5, C, 0.5 + V / 2, M)]


def _marks(M, marks, px, hw, y):
    """White paint: crossings, centre lines, stop lines. The wear is left to the shader, which knows the stones."""
    w = M.shape[1]
    for kind, s0, s1, a, b in marks:
        i0, i1 = max(0, int((s0 - 0.2) * px)), min(w, int((s1 + 0.2) * px))
        if i1 - i0 < 2:
            continue
        X = ((np.arange(i0, i1) + 0.5) / px)[None]
        bar = lambda u0, u1, v0, v1: np.clip(0.5 + np.minimum(np.minimum(X - u0, u1 - X), np.minimum(y - v0, v1 - y)) / (2 * FINE), 0, 1)
        q = np.zeros((M.shape[0], i1 - i0), np.float32)
        if kind == "zebra":
            for v in np.arange(a + 0.25, b - 0.4, 1.0):
                q = np.maximum(q, bar(s0, s1, v, v + 0.5))
        elif kind == "dash":
            for u in np.arange(s0, s1 - 3, 7.5):
                q = np.maximum(q, bar(u, u + 3, a, b))
        else:
            q = bar(s0, s1, a, b)
        M[:, i0:i1] = np.maximum(M[:, i0:i1], q)
    return M


def marks_of(plan, road):
    r = plan.roads[road]
    m = [
        ("zebra", z["from"], z["to"], -r.width / 2, r.width / 2)
        for n, z in plan.d["zones"].items()
        if n != "piano" and isinstance(z, dict) and z.get("road") == road and "half" in z and "from" in z
    ]  # that one is made of keys: src/play/keyboard.ts
    m += bays(plan, road) + [("zebra", d, d + 3.5, -r.width / 2 + 0.1, r.width / 2 - 0.1) for d in CROSSINGS.get((plan.name, road), ())]
    if plan.lines.get(road) == "centre":
        m.append(("dash", 2, r.length, -0.06, 0.06))
    return m


# where people cross, in metres along the road
CROSSINGS = {("sanlorenzo", "arrivo"): (54.5,), ("martes", "viale"): (82,), ("minerva", "viale"): (103.2,)}
# how long since the last repaving: the edge of the city waits longest. And how far from the common grey: laid yesterday, or bleached by ten summers
WEAR = {"martes": 0.85, "minerva": 0.5, "colosseo": 0.5}
SHADE = {"sanlorenzo": -0.085, "minerva": 0.03}


def painting(plan, rows, seed=1, res=(1024, 216)):
    """(tone, edge of the patches, tone inside them; nearness of a crack, side of it, white paint) of every strip of road in `rows`, all 0..1. 0.5 is untouched asphalt, or a line. One process per road."""
    from concurrent.futures import ProcessPoolExecutor

    ids = list(dict.fromkeys(r for r, _ in rows))
    jobs = [
        (
            plan.roads[i].length,
            plan.roads[i].width,
            seed * 97 + sum(map(ord, i)),
            res,
            marks_of(plan, i),
            WEAR.get(plan.name, 1.0),
            SHADE.get(plan.name, 0),
        )
        for i in ids
    ]
    with ProcessPoolExecutor(min(3, len(jobs))) as ex:
        full = dict(zip(ids, ex.map(_paint_road, jobs)))
    W = res[0]
    return [tuple(a[:, k * W : (k + 1) * W] for a in full[r]) for r, k in rows]


def sheet_cols(n):
    return 4 if n > 12 else 2


def save_road(strips, out):
    """The strips side by side in two pictures. `road.png`: tone, edge and tone of the patches, all of them slow, at half the size. `marks.png`: cracks and paint."""
    from PIL import Image

    cols = sheet_cols(len(strips))
    R = -(-len(strips) // cols)
    sheet = np.zeros((R * 224, cols * 1024, 6), np.float32)
    sheet[..., [0, 2]] = 0.5
    sheet[..., 4] = 1
    for i, maps in enumerate(strips):
        r, c = divmod(i, cols)
        sheet[r * 224 : (r + 1) * 224, c * 1024 : (c + 1) * 1024] = np.pad(np.dstack(maps), ((4, 4), (0, 0), (0, 0)), mode="edge")
    half = sheet[..., :3].reshape(R * 112, 2, cols * 512, 2, 3).mean((1, 3))
    byte = lambda a: Image.fromarray((a * 255 + 0.5).astype("u1"))
    byte(half).save(out / "road.png")
    byte(np.ascontiguousarray(sheet[..., [3, 4, 4, 5]])).save(out / "marks.png")
