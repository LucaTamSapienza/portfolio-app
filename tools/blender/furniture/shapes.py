"""Building blocks for street furniture, on top of the kernel made for the vehicles.

Every piece is a Chunk: points, normals, triangles, an unfolding in metres and the name of what it is made of. What it is
made of decides how it is painted (paint.py) and which of the few materials of the game it ends up in (KIND below).
Game axes: X right to left of who looks at it from the front, Y up, front towards +Z. Metres.
"""

import math
import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vehicles"))
import kernel as K
from kernel import Chunk, unit, xf, quads, rot, aim, curve, resample, frames, cdt, ellipse, poly_r, round_corners

UP = np.array([0.0, 1, 0])
#  material in the file, for whatever is not simply `solid`
KIND = {
    "glass": "glass_lamp",
    "bulb": "light_lamp",
    "lens_red": "light_red",
    "lens_amber": "light_amber",
    "lens_green": "light_green",
    "shell": "tint",
}


def fine(on):
    """Full detail or the far version: the kernel takes its tolerances from here."""
    K.Q[0], K.LEVEL[0] = (1.0, 0) if on else (0.12, 1)


def turn(prof, mat, n=20, c=(0, 0, 0), axis="y", arc=(0, 360), a=30):
    """Turned on a lathe. Profile of (radius, along[, fillet]), read upwards."""
    return K.lathe(prof, mat, axis=axis, c=c, n=n, arc=arc, a=a)


def skin(P, mat, closed=False, flip=False, UV=None, normals=None):
    """Smooth sheet through a grid of points (rows x columns). closed: the columns come back to the start."""
    P = np.asarray(P, float)
    if closed:
        P = np.concatenate([P, P[:, :1]], 1)
    if normals is None:
        du = np.gradient(P, axis=0)
        dv = np.gradient(P, axis=1)
        if closed:
            w = (P[:, 1] - P[:, -2]) / 2
            dv[:, 0] = dv[:, -1] = w
        N = np.cross(dv, du)
        bad = np.linalg.norm(N, axis=-1) < 1e-12
        N = unit(N)
        if bad.any():  # a row pinched to a point looks where its neighbours look
            for i, j in np.argwhere(bad):
                k = i + 1 if i + 1 < len(P) and not bad[i + 1, j] else i - 1
                N[i, j] = unit(N[k].mean(0))
    else:
        N = normals
    return quads(P, -N if flip else N, mat, UV)


def sweep(sections, mat, caps=(True, True), flip=False):
    """Closed rings (n x k x 3) joined into a skin; ends closed flat."""
    S = np.asarray(sections, float)
    res = [skin(S, mat, closed=True, flip=flip)]
    mid = S.mean((0, 1))
    if (np.einsum("ij,ij->i", res[0].P - np.repeat(S.mean(1), S.shape[1] + 1, 0), res[0].N).mean()) < 0:
        res[0].N *= -1
        res[0] = Chunk(res[0].P, res[0].N, res[0].F, res[0].UV, mat)
    for i, on in ((0, caps[0]), (-1, caps[1])):
        if on:
            res += lid(S[i], mat, S[i].mean(0) - mid)
    return res


def lid(ring, mat, out):
    """Flat face over a ring."""
    ring = np.asarray(ring, float)
    c = ring.mean(0)
    n = unit(sum(np.cross(ring[i] - c, ring[(i + 1) % len(ring)] - c) for i in range(len(ring))))
    if n @ np.asarray(out) < 0:
        n = -n
    x = unit(ring[0] - c)
    x = unit(x - n * (x @ n))
    y = np.cross(n, x)
    q = np.stack([(ring - c) @ x, (ring - c) @ y], 1)
    X, tri, *_ = cdt(q, [], np.zeros((0, 2)))
    return [Chunk(c + X[:, :1] * x + X[:, 1:] * y, np.tile(n, (len(X), 1)), tri, X, mat)]


def slab(size, mat, t=(0, 0, 0), R=None, skip=(), chamfer=0.0):
    """Box with flat faces, no roundings: twelve triangles. t is its centre. skip: faces nobody sees, like '-y'.
    chamfer: a bevel on the front-most silhouette, so that edges catch light."""
    if chamfer:
        return K.box(size, mat, r=chamfer, R=R, t=t)
    h = np.asarray(size, float) / 2
    res = []
    for ax in range(3):
        for s in (-1, 1):
            if ("-" if s < 0 else "+") + "xyz"[ax] in skip:
                continue
            u, v = (ax + 1) % 3, (ax + 2) % 3
            P = np.zeros((4, 3))
            P[:, ax] = s * h[ax]
            P[:, u] = np.array([-1, 1, 1, -1]) * h[u]
            P[:, v] = np.array([-1, -1, 1, 1]) * h[v]
            N = np.zeros((4, 3))
            N[:, ax] = s
            res.append(Chunk(P, N, [(0, 1, 2), (0, 2, 3)], P[:, [u, v]], mat))
    return xf(res, R, t)


def cube(size, mat, b=0.006, t=(0, 0, 0), R=None, skip=()):
    """Box whose edges are bevelled and shaded as if they were round: ten triangles a face."""
    h = np.asarray(size, float) / 2
    b = min(b, h.min() * 0.95)
    res = []
    for ax in range(3):
        for s in (-1, 1):
            if ("-" if s < 0 else "+") + "xyz"[ax] in skip:
                continue
            u, v = (ax + 1) % 3, (ax + 2) % 3
            q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
            P = np.zeros((8, 3))
            N = np.zeros((8, 3))
            k = b * 0.293
            for i in range(4):
                P[i, [ax, u, v]] = s * h[ax], q[i, 0] * (h[u] - b), q[i, 1] * (h[v] - b)
                N[i, ax] = s
                P[i + 4, [ax, u, v]] = s * (h[ax] - k), q[i, 0] * (h[u] - k), q[i, 1] * (h[v] - k)
                N[i + 4, [ax, u, v]] = s, q[i, 0], q[i, 1]
            F = [(0, 1, 2), (0, 2, 3)] + [t_ for i in range(4) for t_ in ((i, i + 4, (i + 1) % 4 + 4), (i, (i + 1) % 4 + 4, (i + 1) % 4))]
            res.append(Chunk(P, N, F, P[:, [u, v]], mat))
    return xf(res, R, t)


def nut(p, d, r=0.009, h=0.008, mat="rust"):
    """Six-sided head of a bolt."""
    a = np.arange(6) * math.pi / 3
    ring = np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1)
    res = [
        quads(
            np.stack([ring[[i, (i + 1) % 6]], ring[[i, (i + 1) % 6]] + [0, 0, h]], 1),
            np.tile(unit(ring[i] + ring[(i + 1) % 6]), (2, 2, 1)),
            mat,
        )
        for i in range(6)
    ]
    return xf(
        K.join(res, 0)
        + [Chunk(ring + [0, 0, h], np.tile([0, 0, 1.0], (6, 1)), [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)], ring[:, :2], mat)],
        aim(d),
        p,
    )


def bar(path, r, mat, n=6, smooth=True, caps=True, ds=0.05, a=18, ry=None):
    return K.tube(path, r, mat, n=n, smooth=smooth, caps=caps, ds=ds, a=a, ry=ry)


def strap(path, w, th, mat, side=(1, 0, 0), a=16, ds=0.06):
    """Flat iron bent along a path that stays square to `side`: what blacksmiths make scrolls of."""
    P = curve(path, 160) if len(path) > 2 else np.asarray(path, float)
    P = resample(P, ds=ds / max(K.Q[0], 0.1) ** 0.5, ang=K.tol(a)) if len(P) > 2 else P
    T = unit(np.gradient(P, axis=0))
    s = np.asarray(side, float)
    n = unit(np.cross(T, s))
    res = []
    c = [P + n * i * th / 2 + s * j * w / 2 for i, j in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    norm = [n, s + 0 * n, -n, -s + 0 * n]
    parts = [quads(np.stack([c[k], c[(k + 1) % 4]], 1), np.stack([norm[k]] * 2, 1), mat) for k in range(4)]
    res += K.join(parts, 1)
    for e, d in ((0, -1), (-1, 1)):
        q = np.stack([x[e] for x in c])
        res.append(Chunk(q, np.tile(T[e] * d, (4, 1)), [(0, 1, 2), (0, 2, 3)], [(0, 0), (w, 0), (w, th), (0, th)], mat))
    return res


def spiral(c, r0, r1, a0, turns, plane="zy", n=40):
    """Points of a scroll that closes from r0 to r1 around c, starting at the angle a0 (degrees)."""
    t = np.linspace(0, 1, n)
    a = math.radians(a0) + t * turns * 2 * math.pi
    r = r0 + (r1 - r0) * t**0.8
    P = np.tile(np.asarray(c, float), (n, 1))
    P[:, "xyz".index(plane[0])] += r * np.cos(a)
    P[:, "xyz".index(plane[1])] += r * np.sin(a)
    return P


def ball(c, r, mat, n=12, m=7, sy=1.0):
    t = np.linspace(-math.pi / 2, math.pi / 2, m + 1)
    return turn_smooth(np.stack([np.cos(t) * r, np.sin(t) * r * sy], 1), mat, n, c)


def turn_smooth(prof, mat, n=16, c=(0, 0, 0), wobble=None):
    """Turned, but with one soft surface from end to end. wobble(angle, y) moves the radius: flutes, dents, folds."""
    p = np.asarray(prof, float)
    th = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    R, A = np.meshgrid(p[:, 0], th, indexing="ij")
    Y = np.repeat(p[:, 1:2], n, 1)
    if wobble is not None:
        R = R + wobble(A, Y)
    P = np.stack([R * np.sin(A), Y, R * np.cos(A)], -1) + np.asarray(c, float)
    ch = sweep_open(P, mat)
    N = ch.N
    o = ch.P - np.asarray(c, float)
    d = np.gradient(p, axis=0)
    out = np.stack([d[:, 1], -d[:, 0]], 1)
    out = np.repeat(out[:, None], n + 1, 1).reshape(-1, 2)
    rad = np.hypot(o[:, 0], o[:, 2])
    s = N[:, 1] * out[:, 1] + np.where(rad > 1e-9, (N[:, 0] * o[:, 0] + N[:, 2] * o[:, 2]) / np.maximum(rad, 1e-9), 0) * out[:, 0]
    if s.sum() < 0:
        N = -N
    return [Chunk(ch.P, N, ch.F, ch.UV, mat)]


def sweep_open(P, mat):
    return skin(P, mat, closed=True)


def sheet(f, us, vs, mat, out):
    """Surface P = f(u, v) sampled on two lists; `out` tells which side is the front."""
    U, V = np.meshgrid(us, vs, indexing="ij")
    c = skin(f(U, V), mat)
    if (c.N @ np.asarray(out, float)).sum() < 0:
        c = Chunk(c.P, -c.N, c.F, c.UV, mat)
    return [c]


def patch(loop, place, mat):
    """A flat outline (metres) laid on a surface by place(xy) -> points, normals."""
    X, tri, *_ = cdt(np.asarray(loop, float), [], np.zeros((0, 2)))
    P, N = place(X)
    return [Chunk(P, N, tri, X, mat)]


def torn(w, h, rng):
    """Outline of a leaflet after a winter: one corner gone along a ragged line, or nothing at all."""
    c = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) * (1 + rng.normal(0, 0.012, (4, 1)))
    P = []
    gone = int(rng.integers(0, 6))
    for i in range(4):
        a, b, z = c[i], c[(i + 1) % 4], c[i - 1]
        if i == gone:
            p, q = a + (z - a) * rng.uniform(0.25, 0.7), a + (b - a) * rng.uniform(0.2, 0.6)
            n = np.array([-(q - p)[1], (q - p)[0]])
            P += [p] + [p + (q - p) * t + n * rng.uniform(-0.07, 0.09) for t in (0.2, 0.37, 0.52, 0.66, 0.83)] + [q]
        else:
            P.append(a)
    return np.array(P)


def moved(chunks, f):
    """Bend finished pieces: f(P) -> P. Normals follow through small differences."""
    e = 1e-4
    res = []
    for c in chunks:
        a = np.where(np.abs(c.N[:, 1:2]) < 0.9, [[0.0, 1, 0]], [[1.0, 0, 0]])
        t = unit(np.cross(c.N, a))
        b = np.cross(c.N, t)
        P = f(c.P)
        n = np.cross(f(c.P + t * e) - P, f(c.P + b * e) - P)
        n = unit(n)
        n = np.where((n * c.N).sum(1, keepdims=True) < 0, -n, n)
        res.append(Chunk(P, n, c.F, c.UV, c.mat))
    return res


def lean(deg_x=0.0, deg_z=0.0):
    return rot("x", deg_x) @ rot("z", deg_z)
