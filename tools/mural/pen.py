"""Lines and shapes, in metres on the wall: x runs with the ride, y goes up. Nothing here knows about pixels."""

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union

A = lambda p: np.asarray(p, float).reshape(-1, 2)


def smooth(points, closed=False, step=0.02):
    """A curve through the points (centripetal Catmull-Rom). A point written (x, y, "c") is a corner: the curve breaks there."""
    corner = [len(p) > 2 for p in points]
    P = np.array([p[:2] for p in points], float)
    if closed:
        if any(corner):
            k = corner.index(True)
            P = np.roll(P, -k, 0)
            corner = corner[k:] + corner[:k]
            return smooth([(*p, "c") if c else tuple(p) for p, c in zip([*P, P[0]], [*corner, True])], False, step)
        Q = np.vstack([P[-1], P, P[0], P[1]])
        return _spans(Q, step)
    cuts = [0, *[i for i in range(1, len(P) - 1) if corner[i]], len(P) - 1]
    out = []
    for a, b in zip(cuts, cuts[1:]):
        seg = P[a : b + 1]
        Q = np.vstack([2 * seg[0] - seg[1], seg, 2 * seg[-1] - seg[-2]])
        c = _spans(Q, step)
        out.append(c if not out else c[1:])
    return np.vstack(out)


def _spans(Q, step):
    out = [Q[1][None]]
    for p0, p1, p2, p3 in zip(Q, Q[1:], Q[2:], Q[3:]):
        d = [max(np.linalg.norm(b - a), 1e-6) ** 0.5 for a, b in ((p0, p1), (p1, p2), (p2, p3))]
        t0, t1 = 0, d[0]
        t2 = t1 + d[1]
        t3 = t2 + d[2]
        n = max(2, int(np.ceil(d[1] ** 2 / step)) + 1)
        t = np.linspace(t1, t2, n)[1:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return np.vstack(out)


def even(P, step):
    """The same line with points at even distances."""
    P = A(P)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(np.ceil(d[-1] / step)) + 1)
    s = np.linspace(0, d[-1], n)
    return np.c_[np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])]


def normals(P):
    t = np.gradient(P, axis=0)
    t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    return np.c_[-t[:, 1], t[:, 0]]


def limb(points, radii, caps=True, step=0.02):
    """A shape of changing thickness along a curve: fingers, arms, legs, sleeves, tails."""
    P = smooth(points, step=step)
    K = A([p[:2] for p in points])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    at = [d[np.argmin(np.hypot(*(P - k).T))] for k in K]
    at[0], at[-1] = 0, d[-1]
    r = np.interp(d, np.maximum.accumulate(at), radii)
    r = np.convolve(np.pad(r, 4, mode="edge"), np.ones(9) / 9, "valid")
    N = normals(P)
    quads = [
        Polygon([P[i] + N[i] * r[i], P[i + 1] + N[i + 1] * r[i + 1], P[i + 1] - N[i + 1] * r[i + 1], P[i] - N[i] * r[i]]).buffer(1e-4)
        for i in range(len(P) - 1)
    ]
    balls = [Point(*P[i]).buffer(r[i], 20) for i in (range(0, len(P)) if caps else range(4, len(P) - 4))]
    return solid(unary_union(quads + balls))


def solid(g):
    """The one polygon that matters."""
    g = g.buffer(0)
    return max(g.geoms, key=lambda q: q.area) if isinstance(g, MultiPolygon) else g


def poly(points, step=0.02):
    return solid(Polygon(smooth(points, True, step)))


def sharp(points):
    return solid(Polygon(points))


def oval(x, y, rx, ry=None, turn=0.0, n=96):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    p = np.c_[np.cos(a) * rx, np.sin(a) * (rx if ry is None else ry)]
    c, s = np.cos(turn), np.sin(turn)
    return Polygon(p @ np.array([[c, s], [-s, c]]) + [x, y])


def box(x0, y0, x1, y1, r=0.0):
    g = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    return g.buffer(-r).buffer(r, 12) if r else g


def melt(g, r):
    """Rounds the inner corners: skin between fingers."""
    return solid(g.buffer(r, 12).buffer(-r, 12))


class Move:
    """Puts something drawn around the origin where it belongs: scale, mirror, turn, place."""

    def __init__(self, x=0.0, y=0.0, k=1.0, turn=0.0, flip=False):
        self.x, self.y, self.k, self.turn, self.flip = x, y, k, turn, flip

    def m(self):
        c, s = np.cos(self.turn) * self.k, np.sin(self.turn) * self.k
        f = -1 if self.flip else 1
        return (c * f, -s, s * f, c, self.x, self.y)

    def __call__(self, g):
        a, b, d, e, x, y = self.m()
        if hasattr(g, "geom_type"):
            return affinity.affine_transform(g, [a, b, d, e, x, y])
        P = A(g)
        return np.c_[a * P[:, 0] + b * P[:, 1] + x, d * P[:, 0] + e * P[:, 1] + y]


def rings(g):
    """Every closed outline of a shape."""
    if g.is_empty:
        return []
    gs = g.geoms if hasattr(g, "geoms") else [g]
    return [np.array(r.coords) for q in gs if q.geom_type == "Polygon" for r in (q.exterior, *q.interiors)]


def lines(g, least=0.0):
    """Every open line of a geometry, joined where the pieces touch."""
    from shapely.ops import linemerge

    if g.is_empty:
        return []
    if g.geom_type in ("MultiLineString", "GeometryCollection"):
        g = linemerge([q for q in g.geoms if q.geom_type == "LineString"])
    return [np.array(q.coords) for q in (g.geoms if hasattr(g, "geoms") else [g]) if q.length > least]


line = LineString
