"""Small surface kernel for hard-surface vehicles.

Bodywork is made of B-spline surfaces trimmed in their own parameter space. Panels get a rolled edge and a flange,
so shut lines are real gaps. Normals come from the surface, never from the triangles: reflections stay clean at any
density and every LOD is the same shape sampled again.

Game axes everywhere: X left of the rider, Y up, Z forward. Metres.
"""

import math
import numpy as np

Q = [1.0]  # tessellation quality, 1 = LOD0
LEVEL = [0]  # LOD being built: parts drop small things when it grows
META = {}  # places parts want the assembler to know, e.g. the axis of the speedometer needle


def tol(deg):  # allowed turn between two segments
    return math.radians(deg) / max(Q[0], 0.05) ** 0.5


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


A_ = lambda x: np.asarray(x, float)


class Chunk:
    __slots__ = ("P", "N", "F", "UV", "mat")

    def __init__(self, P, N, F, UV, mat):
        self.P, self.N = np.asarray(P, float).reshape(-1, 3), unit(np.asarray(N, float).reshape(-1, 3))
        self.F, self.UV, self.mat = np.array(F, int).reshape(-1, 3), np.asarray(UV, float).reshape(-1, 2), mat
        # winding follows the normals, so callers never think about orientation
        a, b, c = (self.P[self.F[:, i]] for i in range(3))
        g = np.cross(b - a, c - a)
        n = self.N[self.F].sum(1)
        bad = (g * n).sum(1) < 0
        self.F[bad] = self.F[bad][:, ::-1]
        keep = np.linalg.norm(g, axis=1) > 1e-11
        self.F = self.F[keep]

    def xf(self, R=None, t=(0, 0, 0)):
        R = np.eye(3) if R is None else np.asarray(R, float)
        return Chunk(self.P @ R.T + np.asarray(t, float), self.N @ np.linalg.inv(R), self.F, self.UV, self.mat)

    def mirror(self):
        return self.xf(np.diag([-1.0, 1, 1]))


def mirrored(chunks):
    return list(chunks) + [c.mirror() for c in chunks]


def xf(chunks, R=None, t=(0, 0, 0)):
    return [c.xf(R, t) for c in chunks]


def rot(axis, deg):
    a, (x, y, z) = (
        math.radians(deg),
        unit(np.asarray({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}.get(axis, axis) if isinstance(axis, str) else axis, float)),
    )
    c, s = math.cos(a), math.sin(a)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) * c + s * K + (1 - c) * np.outer((x, y, z), (x, y, z))


def aim(d, up=(0, 1, 0)):
    """Rotation whose local Z looks along d."""
    d = unit(np.asarray(d, float))
    x = np.cross(up, d)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross((1, 0, 0), d)
    x = unit(x)
    return np.stack([x, np.cross(d, x), d], 1)


# ---------------------------------------------------------------- curves
def spline_eval(t, C, tt):
    """Natural cubic interpolation of C (n, ...) at knots t."""
    t, C, tt = np.asarray(t, float), np.asarray(C, float), np.asarray(tt, float)
    n = len(t)
    if n == 2:
        w = ((tt - t[0]) / (t[1] - t[0])).reshape(tt.shape + (1,) * (C.ndim - 1))
        return C[0] * (1 - w) + C[1] * w
    h = np.diff(t)
    A = np.zeros((n, n))
    R = np.zeros((n,) + C.shape[1:])
    A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        R[i] = 6 * ((C[i + 1] - C[i]) / h[i] - (C[i] - C[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, R.reshape(n, -1)).reshape(R.shape)
    k = np.clip(np.searchsorted(t, tt, side="right") - 1, 0, n - 2)
    sh = tt.shape + (1,) * (C.ndim - 1)
    a, b, hk = (t[k + 1] - tt).reshape(sh), (tt - t[k]).reshape(sh), h[k].reshape(sh)
    return (M[k] * a**3 + M[k + 1] * b**3) / (6 * hk) + (C[k] / hk - M[k] * hk / 6) * a + (C[k + 1] / hk - M[k + 1] * hk / 6) * b


def chord(P):
    P = np.asarray(P, float)
    d = np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=-1), 1e-9)
    s = np.concatenate([[0], np.cumsum(d**0.75)])  # between centripetal and chordal: no loops, little overshoot
    return s / s[-1]


def curve(P, n=60):
    P = np.asarray(P, float)
    return P if len(P) < 3 else spline_eval(chord(P), P, np.linspace(0, 1, n))


def resample(P, ds=None, n=None, closed=False, ang=None):
    """Even spacing, or as few points as the turn allows when `ang` is given."""
    P = np.asarray(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    if ang is None:
        n = n or max(2, int(math.ceil(s[-1] / ds)) + 1)
        x = np.linspace(0, s[-1], n)
    else:
        T = unit(np.diff(P, axis=0))
        turn = np.arccos(np.clip((T[1:] * T[:-1]).sum(1), -1, 1))
        w = np.concatenate([[0], np.cumsum(np.diff(s) / ds + np.concatenate([[0], turn]) / ang)])
        x = np.interp(np.linspace(0, w[-1], max(4, int(math.ceil(w[-1])) + 1)), w, s)
    R = np.stack([np.interp(x, s, P[:, i]) for i in range(P.shape[1])], 1)
    return R[:-1] if closed else R


def path2(*segs, r=0.004, closed=True, n=48):
    """2D outline from runs of points. A run of three or more is splined; runs meet in corners rounded by r.
    A run may be (points, r) to set the radius of the corner where it starts."""
    P, corners = [], []
    for i, s in enumerate(segs):
        rr = r
        if isinstance(s, tuple) and len(s) == 2 and np.isscalar(s[1]):
            s, rr = s
        run = curve(s, n) if len(s) > 2 else np.asarray(s, float)
        if closed or i:
            corners.append((run[0], rr))
        for p in run:
            if not P or np.linalg.norm(p - P[-1]) > 1e-5:
                P.append(p)
    if closed and np.linalg.norm(P[0] - P[-1]) < 1e-5:
        P.pop()
    return round_corners(np.array(P), corners, closed)


def round_corners(P, corners, closed=True):
    """Cut the outline at distance ~r on both sides of each corner and join with a smooth arc."""
    for c, r in corners:
        if r <= 0:
            continue
        n = len(P)
        i = int(np.argmin(np.linalg.norm(P - c, axis=1)))
        if np.linalg.norm(P[i] - c) > 1e-4:
            P = np.insert(P, i + 1, c, 0)
            i += 1
            n += 1

        def walk(step):
            left, j, p = r * 1.4, i, P[i]
            for _ in range(n - 1):
                k = j + step
                if not closed and not 0 <= k < n:
                    return p, j
                k %= n
                d = np.linalg.norm(P[k] - p)
                if d >= left:
                    return p + (P[k] - p) * left / d, k
                left -= d
                p, j = P[k], k
            return p, j

        a, ja = walk(-1)
        b, jb = walk(1)
        t = np.linspace(0, 1, 9)[:, None]
        arc = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * (a + (P[i] - a) * 0.6) + 3 * (1 - t) * t**2 * (b + (P[i] - b) * 0.6) + t**3 * b
        if closed:
            keep, k = [], jb
            for _ in range(n):
                keep.append(P[k])
                if k == ja:
                    break
                k = (k + 1) % n
            P = np.vstack([arc, keep])
        else:
            P = np.vstack([P[: ja + 1], arc, P[jb:]])
    d = np.linalg.norm(np.diff(np.vstack([P, P[:1]]) if closed else P, axis=0), axis=1)
    keep = np.concatenate([d > 1e-6, [] if closed else [True]]).astype(bool)
    return P[keep]


def poly_r(pts, closed=True):
    """Polygon from (a, b, radius) triples."""
    P = np.array([p[:2] for p in pts], float)
    return round_corners(P, [(np.array(p[:2], float), p[2] if len(p) > 2 else 0) for p in pts], closed)


def ellipse(cx, cy, rx, ry=None, n=64, rot_deg=0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ry = ry or rx
    x, y = rx * np.cos(a), ry * np.sin(a)
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)


def half(P):
    """The x >= 0 side of a closed outline drawn on both sides of the mirror plane, so nothing gets rounded on the seam itself."""
    P = np.asarray(P, float)
    P = P[np.abs(P[:, 0]) > 1e-7]
    n = len(P)
    on = P[:, 0] > 0
    k = next(i for i in range(n) if on[i] and not on[i - 1])
    Q_ = np.roll(P, -k, 0)
    m = int((Q_[:, 0] > 0).argmin())
    Q_ = np.vstack([Q_[-1], Q_[:m], Q_[m]])
    a = Q_[0] + (Q_[1] - Q_[0]) * (-Q_[0, 0] / (Q_[1, 0] - Q_[0, 0]))
    b = Q_[-2] + (Q_[-1] - Q_[-2]) * (Q_[-2, 0] / (Q_[-2, 0] - Q_[-1, 0]))
    a[0] = b[0] = 0
    return np.vstack([a, Q_[1:-1], b])


def off_seam(P, on):
    """The part of a closed outline that is not on the mirror plane, in order, whatever point the outline starts from."""
    n = len(P)
    k = next(i for i in range(n) if on[i] and not on[(i + 1) % n])
    i = (np.arange(n) + k + 1) % n
    return P[i][~on[i]]


# ---------------------------------------------------------------- surfaces
class Surf:
    """f(u, v) -> points, u and v in 0..1. `out` is a direction (or function of P) the normal must agree with."""

    def __init__(self, f, out=(1, 0, 0), wrap=False):
        self.f, self.out, self.wrap = f, out, wrap
        self.sign = 1.0
        self.seam = True
        P, N, *_ = self.frame(np.array([0.5]), np.array([0.5]))
        o = out(P[0]) if callable(out) else np.asarray(out, float)
        if (N[0] * o).sum() < 0:
            self.sign = -1.0
        g = np.linspace(0, 1, 25)
        U, V = np.meshgrid(g, g, indexing="ij")
        X = self.f(U, V)
        self.Lu = np.linalg.norm(np.diff(X, axis=0), axis=-1).sum(0).max()
        self.Lv = np.linalg.norm(np.diff(X, axis=1), axis=-1).sum(1).max()

    def __call__(self, u, v):
        return self.f(np.asarray(u, float), np.asarray(v, float))

    def frame(self, u, v, h=4e-4):
        u, v = np.asarray(u, float), np.asarray(v, float)
        if self.wrap:
            u0, u1 = u - h, u + h
        else:
            u0, u1 = np.clip(u - h, 0, 1), np.clip(u + h, 0, 1)
        v0, v1 = np.clip(v - h, 0, 1), np.clip(v + h, 0, 1)
        Su = (self.f(u1, v) - self.f(u0, v)) / (u1 - u0)[..., None]
        Sv = (self.f(u, v1) - self.f(u, v0)) / (v1 - v0)[..., None]
        P, N = self.f(u, v), unit(np.cross(Su, Sv)) * self.sign
        if self.seam:  # half bodies: the surface crosses x = 0 at a right angle
            s = np.abs(P[..., 0]) < 1e-6
            N[..., 0] = np.where(s, 0, N[..., 0])
            N = unit(N)
        return P, N, Su, Sv

    def displaced(self, h):
        """Move along the normal by h(P, u, v)."""

        def g(u, v, s=self):
            P, N, *_ = s.frame(u, v)
            return P + N * h(P, u, v)[..., None]

        return Surf(g, self.out, self.wrap)

    def inv(self, pts, plane="zy", hint=None, iters=8, n=160):
        """Parameters of the surface points seen at `pts` in a flat view (zy side, xy front, xz top)."""
        ax = ["xyz".index(c) for c in plane]
        pts = np.asarray(pts, float)
        lo_u, hi_u, lo_v, hi_v = hint or (0, 1, 0, 1)
        U, V = np.meshgrid(np.linspace(lo_u, hi_u, n), np.linspace(lo_v, hi_v, n), indexing="ij")
        X = self.f(U, V)[..., ax].reshape(-1, 2)
        k = np.array([np.argmin(((X - p) ** 2).sum(1)) for p in pts])
        u, v = U.reshape(-1)[k], V.reshape(-1)[k]
        bu, bv, be = u.copy(), v.copy(), np.full(len(u), 1e9)
        for _ in range(iters + 1):
            P, _, Su, Sv = self.frame(u, v)
            e = pts - P[:, ax]
            en = (e**2).sum(1)
            q = en < be
            bu, bv, be = (
                np.where(q, u, bu),
                np.where(q, v, bv),
                np.where(q, en, be),
            )  # near a tight corner the steps can run away: keep the best
            a, b, c, d = Su[:, ax[0]], Sv[:, ax[0]], Su[:, ax[1]], Sv[:, ax[1]]
            det = a * d - b * c
            ok = np.abs(det) > 1e-6
            det = np.where(ok, det, 1)
            du = np.where(ok, (d * e[:, 0] - b * e[:, 1]) / det, 0)
            dv = np.where(ok, (-c * e[:, 0] + a * e[:, 1]) / det, 0)
            m = np.maximum(1, np.maximum(np.abs(du), np.abs(dv)) / 0.05)
            u, v = np.clip(u + du / m, lo_u, hi_u), np.clip(v + dv / m, lo_v, hi_v)
        return np.stack([bu, bv], 1)


def bspline_basis(x, n):
    """Uniform cubic B-spline over n control points (already padded), x in 0..1 -> weights."""
    s = np.clip(x, 0, 1) * (n - 3)
    k = np.minimum(s.astype(int), n - 4)
    t = s - k
    return k, np.stack([(1 - t) ** 3, 3 * t**3 - 6 * t**2 + 4, -3 * t**3 + 3 * t**2 + 3 * t + 1, t**3], -1) / 6


def loft(stations, out, closed=False, sym=(False, False), ts=None, vsym=False):
    """Surface through cross-sections. Each section is a list of control points (x, y, z[, r]): the curve is a cubic
    B-spline of them, and a point with r gets two companions at that distance, which tightens it into a crease.
    sym: the first / last control point sits on the mirror plane x = 0 and the surface crosses it smoothly.
    vsym: the same for the first section, when sections run outwards from the plane."""
    if vsym:
        flip = lambda S: [(-p[0],) + tuple(p[1:]) for p in S]
        stations = [flip(stations[2]), flip(stations[1])] + list(stations)
    nets = []
    for S in stations:
        S = [tuple(p) + (0,) * (4 - len(p)) for p in S]
        P = np.array([p[:3] for p in S], float)
        K = []
        m = len(P)
        for i, p in enumerate(S):
            if p[3] and (closed or 0 < i < m - 1):
                a, b = P[(i - 1) % m], P[(i + 1) % m]
                la, lb = np.linalg.norm(a - P[i]), np.linalg.norm(b - P[i])
                K += [P[i] + (a - P[i]) * min(0.45, p[3] / la), P[i], P[i] + (b - P[i]) * min(0.45, p[3] / lb)]
            else:
                K.append(P[i])
        nets.append(K)
    C = np.array(nets)  # stations x control x 3
    mir = np.array([-1.0, 1, 1])
    if closed:
        C = np.concatenate([C[:, -1:], C, C[:, :2]], 1)
    else:
        a = C[:, 1:2] * mir if sym[0] else 2 * C[:, :1] - C[:, 1:2]
        b = C[:, -2:-1] * mir if sym[1] else 2 * C[:, -1:] - C[:, -2:-1]
        C = np.concatenate([a, C, b], 1)
    nk = C.shape[1]
    if ts is None:
        ts = np.mean(
            [
                chord(C[:, i]) if np.linalg.norm(np.diff(C[:, i], axis=0), axis=1).min() > 1e-6 else np.linspace(0, 1, len(C))
                for i in range(1, nk - 1)
            ],
            0,
        )
    ts = np.asarray(ts, float)
    if vsym:
        ts = (ts - ts[2]) / (1 - ts[2])
    # u runs with average arc length, so panels and textures have even density
    g = np.linspace(0, 1, 400)
    k, W = bspline_basis(g, nk)
    X = sum(C[:, k + j] * W[None, :, j, None] for j in range(4))
    L = np.linalg.norm(np.diff(X, axis=1), axis=-1).mean(0)
    L = np.concatenate([[0], np.cumsum(L)])
    L /= L[-1]

    def f(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        if closed:
            u = u % 1.0
        s = np.interp(u, L, g)
        sh = s.shape
        k, W = bspline_basis(s.ravel(), nk)
        vv = np.clip(v.ravel(), 0, 1)
        out_ = 0
        uv_, inv_ = np.unique(vv, return_inverse=True)
        Cv = spline_eval(ts, C, uv_)  # unique v x control x 3
        for j in range(4):
            out_ = out_ + Cv[inv_, k + j] * W[:, j, None]
        return out_.reshape(sh + (3,))

    return Surf(f, out, wrap=closed)


def lines(S, axis, a, lo=0.0, hi=1.0, hmax=0.05, probes=9, fine=240, nmax=34, grade=None):
    """Parameter values along one axis, close together where the surface bends. grade: how fast the spacing may grow
    away from a bend; without it wide triangles start right at the end of a corner and the highlight zigzags over them."""
    x = np.linspace(lo, hi, fine)
    o = np.linspace(0.04, 0.96, probes)
    U, V = np.meshgrid(x, o, indexing="ij")
    P, N, *_ = S.frame(U, V) if axis == 0 else S.frame(V, U)
    turn = np.arccos(np.clip((N[1:] * N[:-1]).sum(-1), -1, 1)).max(1)
    leng = np.linalg.norm(np.diff(P, axis=0), axis=-1).max(1)
    dens = np.maximum(turn / a, leng / (hmax / max(Q[0], 0.1) ** 0.5))
    if grade:
        at = np.cumsum(leng)
        h = leng / np.maximum(dens, 1e-12)
        dens = leng / (h[None] + grade * np.abs(at[:, None] - at[None])).min(1)
        nmax *= 2
    w = np.concatenate([[0], np.cumsum(dens)])
    n = min(int(math.ceil(w[-1])), max(3, int(nmax * max(Q[0], 0.1) ** 0.5)))
    return np.interp(np.linspace(0, w[-1], max(1, n) + 1), w, x)


def grid(S, mat, u=None, v=None, a=7, hmax=0.06, wrap=None, flip=False, nmax=34):
    """The whole surface as a regular grid."""
    wrap = S.wrap if wrap is None else wrap
    u = lines(S, 0, tol(a), hmax=hmax, nmax=nmax) if u is None else np.asarray(u, float)
    v = lines(S, 1, tol(a), hmax=hmax, nmax=nmax) if v is None else np.asarray(v, float)
    U, V = np.meshgrid(u, v, indexing="ij")
    P, N, *_ = S.frame(U, V)
    if flip:
        N = -N
    return quads(P, N, mat, np.stack([U * S.Lu, V * S.Lv], -1))


def quads(P, N, mat, UV=None):
    n, m = P.shape[:2]
    if UV is None:
        a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1).max(1))])
        b = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1).max(0))])
        UV = np.stack(np.meshgrid(a, b, indexing="ij"), -1)
    i = np.arange(n * m).reshape(n, m)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    return Chunk(P, N, np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]), UV, mat)


# ---------------------------------------------------------------- trimmed panels
def cdt(outer, holes, inner, rows=()):
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector

    V, E = [], []
    for loop in [outer] + list(holes):
        b = len(V)
        n = len(loop)
        V += [Vector((float(p[0]), float(p[1]))) for p in loop]
        E += [(b + i, b + (i + 1) % n) for i in range(n)]
    nb = len(V)
    V += [Vector((float(p[0]), float(p[1]))) for p in inner]
    E += [(int(i), int(j)) for i, j in rows]
    vo, _, fo, ov, _, _ = delaunay_2d_cdt(V, E, [], 0, 1e-7)
    tri = np.array([f for f in fo if len(f) == 3], int).reshape(-1, 3)
    X = np.array([(p.x, p.y) for p in vo])
    c = X[tri].mean(1)
    ok = inside(c, outer)
    for h in holes:
        ok &= ~inside(c, h)
    return X, tri[ok], [o[0] if o else -1 for o in ov], nb


def inside(p, loop):
    p, L = np.asarray(p, float), np.asarray(loop, float)
    M = np.roll(L, -1, 0)
    r = np.zeros(len(p), bool)
    for a, b in zip(L, M):
        if a[1] == b[1]:
            continue
        r ^= ((a[1] > p[:, 1]) != (b[1] > p[:, 1])) & (p[:, 0] < (b[0] - a[0]) * (p[:, 1] - a[1]) / (b[1] - a[1]) + a[0])
    return r


def dist_loop(p, loop, closed=True):
    A = np.asarray(loop, float)
    B = np.roll(A, -1, 0)
    if not closed:
        A, B = A[:-1], B[:-1]
    d = np.full(len(p), 1e9)
    for a, b in zip(A, B):
        ab = b - a
        t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-18), 0, 1)
        d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * ab, axis=1))
    return d


def panel(
    S,
    loop,
    mat,
    holes=(),
    gap=0.0025,
    r=0.0015,
    depth=0.010,
    a=7,
    hmax=0.05,
    ds=0.03,
    center=False,
    rim=True,
    flange_mat=None,
    hole_gap=None,
    crease=False,
    calm=None,
    extra=None,
):
    """Piece of S inside `loop` (parameters), inset by half a gap, with a rolled edge and a flange going in.
    center: boundary points on x = 0 are a mirror seam, they stay put and get no edge.
    calm: the surface without its local swellings, to space the grid; extra: points that describe those swellings."""
    sc = np.array([S.Lu, S.Lv])
    res, edges = [], []

    def prep(lp, inward, g):
        lp = np.asarray(lp, float)
        X = S(lp[:, 0], lp[:, 1])
        dense = resample(np.hstack([X, lp]), ds=0.002, closed=True)[:, 3:]
        X3 = S(dense[:, 0], dense[:, 1])
        idx = pick(X3, ds / max(Q[0], 0.1) ** 0.5, tol(a * 1.6))
        if center:  # the two points where the outline leaves the mirror plane must be there exactly
            on = np.abs(X[:, 0]) < 4e-4
            for i in np.where(on & ~(np.roll(on, 1) & np.roll(on, -1)))[0]:
                d_ = np.linalg.norm(X3 - X[i], axis=1)
                j = int(d_.argmin())
                dense[j] = lp[i]
                X3[j] = X[i]
                idx = np.unique(np.append(idx[d_[idx] > 0.003], j))
        lp = dense[idx]
        P, N, Su, Sv = S.frame(lp[:, 0], lp[:, 1])
        seam = np.abs(P[:, 0]) < 4e-4 if center else np.zeros(len(P), bool)
        T = unit(np.roll(P, -1, 0) - P)
        T0 = np.roll(T, 1, 0)
        area = ((lp[:, 0] * sc[0]) * np.roll(lp[:, 1] * sc[1], -1) - np.roll(lp[:, 0] * sc[0], -1) * (lp[:, 1] * sc[1])).sum()
        o1, o0 = unit(np.cross(T, N)), unit(np.cross(T0, N))
        for q in (0,):
            o = unit(o0 + o1)
            mit = 1 / np.maximum((o * o1).sum(1), 0.5)
        # decide which way is out of the material
        test = lp + np.stack(solve2(Su, Sv, o * 1e-3), 1)
        if (inside(test * sc, lp * sc).mean() > 0.5) == inward:
            o = -o
        k = np.where(seam, 0, (g / 2 + (r if rim else 0)) * mit)
        move = o * k[:, None]
        if seam.any():  # where the outline meets the mirror plane it slides along the plane
            g_ = g / 2 + (r if rim else 0)
            sd = unit(np.cross(N, (1.0, 0, 0)))
            flip = -1 if (np.sum(o * unit(o0 + o1), 1).mean() < 0) else 1
            for i in np.where(seam)[0]:
                before, after = seam[i - 1], seam[(i + 1) % len(lp)]
                if before != after:
                    ob = (o0[i] if after else o1[i]) * flip
                    c = sd[i] @ ob
                    move[i] = sd[i] * (g_ / (c if abs(c) > 0.3 else math.copysign(0.3, c)))
        lp2 = lp - np.stack(solve2(Su, Sv, move), 1)
        lp2 = np.clip(lp2, 0, 1) if not S.wrap else lp2
        return lp2, seam

    outer, so = prep(loop, True, gap)
    hs = [prep(h, False, gap if hole_gap is None else hole_gap) for h in holes]
    # interior points on lines that crowd where the surface bends
    lo, hi = outer.min(0), outer.max(0)
    gr = 0.5 if crease and LEVEL[0] == 0 else None
    u = lines(calm or S, 0, tol(a), lo[0], hi[0], hmax, grade=gr)
    v = lines(calm or S, 1, tol(a), lo[1], hi[1], hmax, grade=gr)
    L_ = (u, v)
    tight = [[j for j in range(1, len(w) - 1) if crease and (w[j + 1] - w[j - 1]) * sc[x] < 0.045] for x, w in enumerate(L_)]
    if tight[0] or tight[1]:  # pressed lines run right up to the edge: give the outline a point there

        def cross_points(lp, seam):
            q, s = [], []
            for i in range(len(lp)):
                a_, b_ = lp[i], lp[(i + 1) % len(lp)]
                q.append(a_)
                s.append(seam[i])
                h = b_ - a_
                for w in sorted(
                    t for x in (0, 1) if abs(h[x]) > 1e-9 for t in [(L_[x][j] - a_[x]) / h[x] for j in tight[x]] if 0.03 < t < 0.97
                ):
                    q.append(a_ + h * w)
                    s.append(seam[i] and seam[(i + 1) % len(lp)])
            q = A_(q)
            keep = np.linalg.norm((q - np.roll(q, 1, 0)) * sc, axis=1) > 1e-4
            return q[keep], np.array(s)[keep]

        outer, so = cross_points(outer, so)
        hs = [cross_points(*h) for h in hs]
    U, V = np.meshgrid(u, v, indexing="ij")
    G = np.stack([U.ravel(), V.ravel()], 1) * sc
    ok = inside(G, outer * sc) & (dist_loop(G, outer * sc) > min(0.35 * hmax, 0.008) / max(Q[0], 0.2) ** 0.5)
    for h, _ in hs:
        ok &= ~inside(G, h * sc) & (dist_loop(G, h * sc) > 0.006)
    if extra is not None:
        E = np.asarray(extra, float) * sc
        E = E[inside(E, outer * sc)]
        E = E[dist_loop(E, outer * sc) > 0.010] if len(E) else E
        for h, _ in hs:
            E = E[~inside(E, h * sc) & (dist_loop(E, h * sc) > 0.012)] if len(E) else E
        if len(E):
            ok &= np.linalg.norm(G[:, None] - E[None], axis=2).min(1) > 0.030
    # neighbours along a crease stay joined, or thin rows get skipped and the sheet looks crumpled
    idx = np.where(ok, np.cumsum(ok) - 1, -1).reshape(len(u), len(v))
    rows = []
    if crease:
        B = np.vstack([outer] + [h for h, _ in hs])
        nb = len(B)
        for x in (1, 0):  # along u for every v, then along v (a tight corner of the body)
            for j in range(len(L_[x])):
                line = idx[:, j] if x else idx[j]
                w = L_[1 - x]
                e = [(w[i], nb + line[i]) for i in range(len(w)) if line[i] >= 0] + (
                    [(B[k][1 - x], k) for k in np.where(np.abs(B[:, x] - L_[x][j]) < 1e-7)[0]] if j in tight[x] else []
                )
                e.sort()
                m = A_([((e[i][0] + e[i + 1][0]) / 2, L_[x][j])[:: 1 if x else -1] for i in range(len(e) - 1)]).reshape(-1, 2) * sc
                if len(m):
                    g = inside(m, outer * sc)
                    for h, _ in hs:
                        g &= ~inside(m, h * sc)
                    rows += [(e[i][1], e[i + 1][1]) for i in range(len(m)) if g[i]]
    if extra is not None and len(E) and rows:  # those lines must not run straight through a swelling
        B = np.vstack([outer * sc] + [h * sc for h, _ in hs] + [G[ok]])
        r_ = np.array(rows)
        t = np.linspace(0, 1, 7)[None, :, None]
        seg = B[r_[:, 0]][:, None] * (1 - t) + B[r_[:, 1]][:, None] * t
        rows = r_[np.linalg.norm(seg[:, :, None] - E[None, None], axis=3).min((1, 2)) > 0.028].tolist()
    X, tri, _, _ = cdt(outer * sc, [h * sc for h, _ in hs], G[ok] if extra is None or not len(E) else np.vstack([G[ok], E]), rows)
    uv = X / sc
    P, N, *_ = S.frame(uv[:, 0], uv[:, 1])
    if center:
        s = np.abs(P[:, 0]) < 4e-4
        P[s, 0] = 0
        N[s, 0] = 0
    res.append(Chunk(P, N, tri, X, mat))
    if rim:
        for (lp, seam), inward in [((outer, so), True)] + [(h, False) for h in hs]:
            res.append(edge(S, lp, seam, inward, r, depth, flange_mat or mat, sc))
    return res


def solve2(Su, Sv, d):
    a, b, c = (Su * Su).sum(1), (Su * Sv).sum(1), (Sv * Sv).sum(1)
    e, f = (Su * d).sum(1), (Sv * d).sum(1)
    D = np.maximum(a * c - b * b, 1e-14)
    return (c * e - b * f) / D, (a * f - b * e) / D


def pick(X, ds, ang):
    """Indices of a closed dense polyline kept so that spacing and turning stay under the limits."""
    n = len(X)
    T = unit(np.roll(X, -1, 0) - X)
    turn = np.arccos(np.clip((T * np.roll(T, 1, 0)).sum(1), -1, 1))
    d = np.linalg.norm(np.roll(X, -1, 0) - X, axis=1)
    w = np.concatenate([[0], np.cumsum(d / ds + turn / ang)])
    m = max(6, int(math.ceil(w[-1])))
    return np.unique(np.searchsorted(w[:-1], np.linspace(0, w[-1], m, endpoint=False)) % n)


def edge(S, lp, seam, inward, r, depth, mat, sc, steps=None):
    P, N, Su, Sv = S.frame(lp[:, 0], lp[:, 1])
    if seam.any():
        P[seam, 0] = 0
        N[seam, 0] = 0
        N = unit(N)
    T = unit(unit(np.roll(P, -1, 0) - P) + unit(P - np.roll(P, 1, 0)))
    o = unit(np.cross(T, N))
    test = lp + np.stack(solve2(Su, Sv, o * 1e-3), 1)
    if (inside(test * sc, lp * sc).mean() > 0.5) == inward:
        o = -o
    if seam.any():
        o[seam, 0] = 0
        o = unit(o)
    k = steps or (3 if LEVEL[0] == 0 and r > 0.0012 else 1)
    rows, nr = [], []
    for i in range(k + 1):
        t = math.pi / 2 * i / k
        rows.append(P + o * r * math.sin(t) - N * r * (1 - math.cos(t)))
        nr.append(N * math.cos(t) + o * math.sin(t))
    if depth > r:
        rows.append(rows[-1] - N * (depth - r))
        nr.append(o)
    R, M = np.stack(rows, 1), np.stack(nr, 1)
    R, M = np.concatenate([R, R[:1]]), np.concatenate([M, M[:1]])
    c = quads(R, M, mat)
    if seam.any():  # no wall along the mirror plane
        s = np.concatenate([seam, seam[:1]])
        m = R.shape[1]
        row = np.arange(len(c.P)) // m
        dead = s[row[c.F]].all(1)
        c.F = c.F[~dead]
    return c


# ---------------------------------------------------------------- solids
def join(chunks, along):
    """Strips that share an edge become one texture island, laid side by side."""
    if len(chunks) < 2:
        return chunks
    P, N, F, U, b, off = [], [], [], [], 0, 0.0
    for c in chunks:
        q = c.UV - c.UV.min(0)
        q[:, along] += off
        off = q[:, along].max()
        P.append(c.P)
        N.append(c.N)
        F.append(c.F + b)
        U.append(q)
        b += len(c.P)
    return [Chunk(np.concatenate(P), np.concatenate(N), np.concatenate(F), np.concatenate(U), chunks[0].mat)]


def lathe(prof, mat, axis="x", c=(0, 0, 0), n=None, a=9, arc=(0, 360), closed=False, seg_mat=None):
    """Profile of (radius, along[, fillet]) turned around an axis. Corners without a fillet stay hard."""
    pts = [tuple(p) + (0,) * (3 - len(p)) for p in prof]
    runs = hard_runs(pts, closed, a)
    rmax = max(p[0] for p in pts)
    n = n or max(8, int(math.ceil(math.radians(arc[1] - arc[0]) / tol(a) * min(1, 0.45 + rmax * 6))))
    th = np.radians(np.linspace(arc[0], arc[1], n + 1))
    ex, ey, ez = (
        {"x": ((0, 0, 1), (0, 1, 0), (1, 0, 0)), "y": ((0, 0, 1), (1, 0, 0), (0, 1, 0)), "z": ((1, 0, 0), (0, 1, 0), (0, 0, 1))}[axis]
        if isinstance(axis, str)
        else tuple(aim(axis).T)
    )
    ex, ey, ez = map(np.asarray, (ex, ey, ez))
    res = []
    D = np.cos(th)[:, None] * ex + np.sin(th)[:, None] * ey
    for R, Nn in runs:
        P = np.asarray(c) + D[:, None] * R[None, :, :1] + ez * R[None, :, 1:2]
        N = D[:, None] * Nn[None, :, :1] + ez * Nn[None, :, 1:2]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))])
        uv = np.stack(np.meshgrid(th * max(R[:, 0].mean(), 1e-3), s, indexing="ij"), -1)
        res.append(quads(P, N, mat, uv))
    return join(res, 1)


def hard_runs(pts, closed, a=9):
    """Split a filleted polyline into straight and curved runs with their own normals. Out is right of travel:
    walk along the axis and the outside surface faces out."""
    P = [np.array(p[:2], float) for p in pts]
    n = len(P)
    E = []
    cut = {}
    for i, p in enumerate(pts):
        if not closed and i in (0, n - 1) or not p[2]:
            cut[i] = (P[i], P[i], None)
            continue
        A, B = P[i - 1], P[(i + 1) % n]
        da, db = unit(A - P[i]), unit(B - P[i])
        ang = math.acos(np.clip(da @ db, -1, 1))
        d = min(p[2] / math.tan(ang / 2), 0.49 * np.linalg.norm(A - P[i]), 0.49 * np.linalg.norm(B - P[i]))
        cut[i] = (P[i] + da * d, P[i] + db * d, (da, db, math.pi - ang))
    side = lambda d: np.array([d[1], -d[0]])
    m = n if closed else n - 1
    cur, curn = [], []
    runs = []

    def flush():
        nonlocal cur, curn
        if len(cur) > 1:
            runs.append((np.array(cur), np.array(curn)))
        cur, curn = [], []

    for i in range(m):
        j = (i + 1) % n
        s, e = cut[i][1], cut[j][0]
        if np.linalg.norm(e - s) < 1e-9:
            d = unit(P[j] - P[i])
        else:
            d = unit(e - s)
        nn = side(d)
        if cur and cut[i][2] is None:
            flush()
        cur += [s, e]
        curn += [nn, nn]
        if cut[j][2] is not None and (closed or j < n - 1):
            da, db, turn = cut[j][2]
            d2 = db
            k = max(1, int(math.ceil(turn / tol(a * 2.4))))
            b0, b1 = cut[j][0], cut[j][1]
            sgn = np.sign(d[0] * d2[1] - d[1] * d2[0]) or 1
            t2 = np.linalg.norm(b0 - P[j])
            R = t2 / max(math.tan(turn / 2), 1e-9)
            cen = b0 - nn * R * sgn
            for q in range(1, k):
                w = turn * q / k * sgn
                c_, s_ = math.cos(w), math.sin(w)
                nq = np.array([nn[0] * c_ - nn[1] * s_, nn[0] * s_ + nn[1] * c_])
                cur.append(cen + nq * R * sgn)
                curn.append(nq)
        else:
            flush()
    flush()
    # merge consecutive duplicates
    out = []
    for R, N in runs:
        k = np.concatenate(
            [[True], (np.linalg.norm(np.diff(R, axis=0), axis=1) > 1e-8) | (np.linalg.norm(np.diff(N, axis=0), axis=1) > 1e-6)]
        )
        out.append((R[k], N[k]))
    return out


def extrude(loop, x0, x1, mat, holes=(), r=0.0015, axis="x", R=None, t=(0, 0, 0), caps=(True, True), ds=0.02, cap_mat=None, r0=None):
    """Flat outline pushed along an axis, front edge (x1) rounded by r, back edge by r0. For 'x' the outline is (z, y)."""
    r0 = 0 if r0 is None else r0
    M = {"x": np.array([[0, 0, 1], [0, 1, 0], [1, 0, 0]], float), "y": np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float), "z": np.eye(3)}[
        axis
    ]
    loops = []
    for lp, ins in [(np.asarray(loop, float), True)] + [(np.asarray(h, float), False) for h in holes]:
        L3 = np.hstack([lp, np.zeros((len(lp), 1))])
        d = resample(L3, ds=0.0008 if np.ptp(lp) < 0.05 else 0.0025, closed=True)
        lp = d[pick(d, ds / max(Q[0], 0.1) ** 0.5, tol(13))][:, :2]
        T = unit(np.roll(lp, -1, 0) - lp)
        o1 = np.stack([T[:, 1], -T[:, 0]], 1)
        o0 = np.roll(o1, 1, 0)
        cosb = (o1 * o0).sum(1)
        if inside(lp + unit(o0 + o1) * 1e-5, lp).mean() > 0.5:
            o1, o0 = -o1, -o0
        if not ins:
            o1, o0 = -o1, -o0
        loops.append((lp, unit(o0 + o1), 1 / np.maximum((unit(o0 + o1) * o1).sum(1), 0.5), o0, o1, cosb))
    res = []
    k = 2 if LEVEL[0] == 0 else 1
    to = lambda p2, h: np.hstack([p2, np.full((len(p2), 1), h)])
    for lp, o, mit, o0, o1, cosb in loops:
        prof = []
        for i in range(k + 1):
            if r0 > 0:
                w = math.pi / 2 * i / k
                prof.append((-r0 * (1 - math.sin(w)), x0 + r0 * (1 - math.cos(w)), math.sin(w), -math.cos(w)))
        if r0 <= 0:
            prof.append((0, x0, 1, 0))
        for i in range(k + 1):
            if r > 0:
                w = math.pi / 2 * i / k
                prof.append((-r * (1 - math.cos(w)), x1 - r * (1 - math.sin(w)), math.cos(w), math.sin(w)))
        if r <= 0:
            prof.append((0, x1, 1, 0))
        # split at hard corners of the outline
        hard = np.where(cosb < math.cos(math.radians(38)))[0]
        n = len(lp)
        order = (
            [(0, n)]
            if len(hard) == 0
            else [(hard[i], hard[(i + 1) % len(hard)] + (n if i + 1 >= len(hard) else 0)) for i in range(len(hard))]
        )
        for s, e in order:
            ii = np.arange(s, e + 1) % n
            nn = o[ii].copy()
            if len(hard):
                nn[0], nn[-1] = o1[ii[0]], o0[ii[-1]]
            P = np.stack([to(lp[ii] + o[ii] * mit[ii, None] * dr, h) for dr, h, *_ in prof], 1)
            N = np.stack([np.hstack([nn * a, np.full((len(ii), 1), b)]) for *_, a, b in prof], 1)
            res.append(quads(P, N, mat))
    res = join(res, 0)
    for side, on in ((1, caps[1]), (0, caps[0])):
        if not on:
            continue
        rr = r if side else r0
        ls = [lp - o * mit[:, None] * max(rr, 0) for lp, o, mit, *_ in loops]
        X, tri, *_ = cdt(ls[0], ls[1:], np.zeros((0, 2)))
        N = np.tile([0, 0, 1.0 if side else -1.0], (len(X), 1))
        res.append(Chunk(to(X, x1 if side else x0), N, tri, X, cap_mat or mat))
    A = M if R is None else np.asarray(R) @ M
    return [Chunk(c.P @ A.T + np.asarray(t, float), c.N @ A.T, c.F, c.UV, c.mat) for c in res]


def frames(P, up=None):
    T = unit(np.gradient(P, axis=0))
    a = np.asarray(up if up is not None else ((0, 1, 0) if abs(T[0][1]) < 0.9 else (1, 0, 0)), float)
    n = unit(a - T[0] * (a @ T[0]))
    X = [n]
    for i in range(1, len(P)):
        n = X[-1] - T[i] * (X[-1] @ T[i])
        X.append(unit(n))
    X = np.array(X)
    return T, X, np.cross(T, X)


def tube(path, r, mat, n=None, smooth=True, caps=True, ds=0.03, a=14, ry=None):
    """Round (or oval) bar along points. r may be a function of 0..1."""
    P = curve(path, 200) if smooth and len(path) > 2 else resample(np.asarray(path, float), n=80)
    P = resample(P, ds=ds / max(Q[0], 0.1) ** 0.5, ang=tol(a))
    s = np.linspace(0, 1, len(P))
    rr = np.array([r(x) for x in s]) if callable(r) else np.full(len(P), float(r))
    k = n or max(5, int(round((10 if rr.max() > 0.006 else 7) * Q[0] ** 0.5)))
    T, X, Y = frames(P)
    th = np.linspace(0, 2 * math.pi, k + 1)
    C, S_ = np.cos(th), np.sin(th)
    q = ry or 1.0
    V = P[:, None] + rr[:, None, None] * (C[None, :, None] * X[:, None] + q * S_[None, :, None] * Y[:, None])
    N = C[None, :, None] * X[:, None] * q + S_[None, :, None] * Y[:, None]
    res = [quads(V, N, mat)]
    if caps:
        for i, d in ((0, -1), (-1, 1)):
            c = np.vstack([P[i], V[i][:-1]])
            m = k
            res.append(
                Chunk(
                    c,
                    np.tile(T[i] * d, (m + 1, 1)),
                    [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)],
                    (c - P[i]) @ np.stack([X[i], Y[i]], 1),
                    mat,
                )
            )
    return res


def box(size, mat, r=0.002, R=None, t=(0, 0, 0)):
    x, y, z = np.asarray(size, float) / 2
    q = min(x, y, z) * 0.98
    r = min(r, q)
    return extrude(poly_r([(-z, -y, r), (z, -y, r), (z, y, r), (-z, y, r)]), -x, x, mat, r=r, r0=r, R=R, t=t)


def bolt(p, d, mat="metal_brushed", r=0.005, h=0.004, kind="hex", washer=True):
    """Hex or socket-head screw at p, pointing out along d."""
    if LEVEL[0] > 0 and r < 0.009:
        return []
    R = aim(d)
    res = []
    if washer:
        res += lathe([(r * 1.55, 0), (r * 1.55, 0.0012), (r * 0.9, 0.0012)], mat, axis="z", n=12)
    z0 = 0.0012 if washer else 0
    if kind == "hex":
        res += extrude(ellipse(0, 0, r * 1.12, n=6), z0, z0 + h, mat, r=0.0006, axis="z", caps=(False, True))
    else:
        res += lathe([(r, z0), (r, z0 + h, 0.0006), (r * 0.55, z0 + h), (r * 0.55, z0 + h * 0.35), (0, z0 + h * 0.35)], mat, axis="z", n=12)
    return xf(res, R, p)


# ---------------------------------------------------------------- to Blender
def to_mesh(name, chunks):
    """One mesh, one slot per material. UVMap: packed later; `metric`: the same islands in metres, for tiling grain."""
    import bpy

    chunks = [c for c in chunks if len(c.F)]
    P, N, F, M, U, I = [], [], [], [], [], []
    mats = []
    b = 0
    for i, c in enumerate(chunks):
        if c.mat not in mats:
            mats.append(c.mat)
        P.append(c.P)
        N.append(c.N)
        F.append(c.F + b)
        b += len(c.P)
        U.append(c.UV)
        M.append(np.full(len(c.F), mats.index(c.mat)))
        I.append(np.full(len(c.F), i))
    P, N, F, M, U, I = (np.concatenate(x) for x in (P, N, F, M, U, I))
    g = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)  # game -> Blender axes
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", g(P).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3))
    me.polygons.foreach_set("material_index", M)
    for m in mats:
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", U[F.ravel()].ravel())
    uv = me.uv_layers.new(name="metric")
    uv.data.foreach_set("uv", U[F.ravel()].ravel())
    at = me.attributes.new("island", "INT", "FACE")
    at.data.foreach_set("value", I)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update()
    me.normals_split_custom_set(g(N)[F.ravel()].tolist())
    return me


def tris(chunks):
    return sum(len(c.F) for c in chunks)
