"""The aqueduct, as eighteen centuries left it. Not a drawing with a thickness: a solid, carved out of a field of distances.
First the arcade as it was built, then what happened to it: brick linings that shored up weak arches, walled bays, buttresses,
facing that fell off the core, bays that came down and left a stump, feet gnawed by water and goats, earth heaped against them.
The surface is walked by naive surface nets; light from the real sky is measured at every vertex, so vaults are dark because
they are vaults. Metres: `u` along a leg, `y` up, `w` out of it."""

import json, os
from pathlib import Path
import numpy as np
from shapely import contains_xy
from .mesh import UP, v3, unit, srgb2lin

PIER, SPAN, DEPTH = 3.35, 5.55, 3.15
PITCH = PIER + SPAN
CROWN = 4.7  # masonry between the crown of an arch and the top of the ruin
# albedo wanted (linear) for what is still faced with brick, for the bare core, for the repairs, for the earth at its feet
BRICK, CORE, MEND, EARTH = (0.440, 0.292, 0.190), (0.470, 0.385, 0.285), (0.400, 0.245, 0.160), (0.165, 0.128, 0.084)


# ---- noise ----
def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- from the field to triangles ----
def nets(F):
    """Naive surface nets: one vertex in every cell the surface crosses, one quad for every edge it cuts. Vertices in grid units."""
    S = F < 0
    c = np.zeros([n - 1 for n in F.shape], int)
    O = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    nx, ny, nz = F.shape
    for i, j, k in O:
        c += S[i : nx - 1 + i, j : ny - 1 + j, k : nz - 1 + k]
    cell = np.argwhere((c > 0) & (c < 8))
    idx = -np.ones(c.shape, int)
    idx[tuple(cell.T)] = np.arange(len(cell))
    acc, cnt = np.zeros((len(cell), 3)), np.zeros(len(cell))
    for a in range(3):
        for p in (0, 1):
            for q in (0, 1):
                o = np.insert([p, q], a, 0)
                e = np.eye(3, dtype=int)[a]
                A = F[tuple((cell + o).T)]
                B = F[tuple((cell + o + e).T)]
                m = (A < 0) != (B < 0)
                t = A[m] / (A[m] - B[m])
                acc[m] += o + t[:, None] * e
                cnt[m] += 1
    V = cell + acc / cnt[:, None]
    Q = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        lo = [slice(None)] * 3
        hi = [slice(None)] * 3
        lo[a], hi[a] = slice(0, -1), slice(1, None)
        A, B = S[tuple(lo)], S[tuple(hi)]
        at = np.argwhere(A != B)
        at = at[(at[:, b] > 0) & (at[:, d] > 0) & (at[:, b] < F.shape[b] - 1) & (at[:, d] < F.shape[d] - 1)]
        eb, ed = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[d]
        q = np.stack([idx[tuple((at - x).T)] for x in (eb + ed, ed, 0 * eb, eb)], 1)
        out = A[tuple(at.T)]
        q = np.where(out[:, None], q, q[:, ::-1])
        Q.append(q)
    Q = np.concatenate(Q)
    return V, np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])


def sample(G, P):
    """Trilinear reading of a grid at points in grid units."""
    P = np.clip(P, 0, np.array(G.shape) - 1.001)
    i = P.astype(int)
    f = P - i
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r = r + G[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * np.where(a, f[:, 0], 1 - f[:, 0]) * np.where(
                    b, f[:, 1], 1 - f[:, 1]
                ) * np.where(c, f[:, 2], 1 - f[:, 2])
    return r


def thin(V, F, keep):
    """Fewer triangles where the wall is flat, the same ones where it is broken."""
    import fast_simplification as fs

    if keep >= 1:
        return V, F
    v, f = fs.simplify(V.astype("f4"), F.astype("i4"), 1 - keep, agg=4 if keep > 0.2 else 6)
    return np.asarray(v, float), np.asarray(f, int)


# ---- the sky over it ----
_sky = {}


def sky(S, n=72):
    """The dome of this place as `n` directions with their light, 1 being open ground under all of it."""
    if S.plan.name in _sky:
        return _sky[S.plan.name]
    k = np.arange(n) + 0.5
    y = 1 - 2 * k / n
    r = np.sqrt(1 - y * y)
    a = np.pi * (1 + 5**0.5) * k
    D = np.stack([r * np.cos(a), y, r * np.sin(a)], 1)
    f = Path(__file__).resolve().parents[4] / f".lavoro/tmp/strade/tex/sky_{S.plan.name}_lit.hdr"
    if f.exists():
        q = f.read_bytes()
        i = q.index(b"\n\n") + 2
        j = q.index(b"\n", i)
        h, w = int(q[i:j].split()[1]), int(q[i:j].split()[3])
        q = np.frombuffer(q, "u1", h * w * 4, j + 1).reshape(h, w, 4)[::4, ::4]
        im = q[..., :3] * np.exp2(q[..., 3:].astype("f4") - 136)
        h, w = im.shape[:2]
        el = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
        az = ((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi
        E, Z = np.meshgrid(el, az, indexing="ij")
        d = np.stack([np.cos(E) * np.cos(Z), np.sin(E), np.cos(E) * np.sin(Z)], -1).reshape(-1, 3)
        near = (d @ D.T).argmax(1)
        wt = np.cos(E).ravel()
        L = np.stack([np.bincount(near, wt * im[..., c].ravel(), n) / np.maximum(np.bincount(near, wt, n), 1e-6) for c in range(3)], 1)
    else:
        L = np.ones((n, 3))
    up = np.maximum(D[:, 1], 0)
    E0 = (L[D[:, 1] > 0] * up[D[:, 1] > 0, None]).sum(0) * 4 * np.pi / n
    L = L / E0.mean() * np.pi
    L[D[:, 1] <= 0] = 0.20 * np.array([1, 0.86, 0.68])
    _sky[S.plan.name] = (D, L)
    return D, L


def light(S, G, P, N, h, axes, floor):
    """Light that reaches points of the surface: sky they can see through the arches, and the ground."""
    D, L = sky(S)
    U3, W3 = axes
    out = np.zeros((len(P), 3))
    solid = G < 0
    lim = np.array(G.shape)
    start = P + N * (0.9 / 1)
    for d, l in zip(D, L):
        c = np.clip(N[:, 0] * (d @ U3) + N[:, 1] * d[1] + N[:, 2] * (d @ W3), 0, 1)
        on = c > 0.02
        loc = np.array([d @ U3, d[1], d @ W3])
        see = np.ones(on.sum())
        for t in (0.9, 1.8, 3, 4.6, 6.6, 9.2, 12.5):
            q = np.round(start[on] + loc * t / h).astype(int)
            ok = ((q >= 0) & (q < lim)).all(1)
            hit = np.zeros(len(q), bool)
            hit[ok] = solid[tuple(q[ok].T)]
            see[hit] *= 0.12
        out[on] += (c[on] * see)[:, None] * l
    return out * 4 / len(D)


# ---- one leg ----
class Noise:
    """Smooth noise and numbers by the block, nailed to the wall: the same place answers the same whatever grid asks, so the wall one rides past and the one across the fields are the same wall."""

    def __init__(s, seed, lo, hi):
        s.seed, s.lo, s.hi = seed, np.asarray(lo, float), np.asarray(hi, float)

    def __call__(s, k, axes, scale, octaves=1, fall=0.5, dims=(0, 1, 2)):
        """About -1 to 1. `axes`: one list of coordinates for each of `dims`."""
        out = 0
        for o in range(octaves):
            r = np.random.default_rng(s.seed * 1009 + k * 31 + o)
            sc = np.broadcast_to(np.asarray(scale, float) * 0.5**o, len(axes))
            off = r.random(len(axes))
            L = r.uniform(-1, 1, [int((s.hi[d] - s.lo[d]) / q) + 3 for d, q in zip(dims, sc)]).astype("f4")
            for a, d, q, f in zip(axes, dims, sc, off):
                t = np.clip((np.asarray(a, float) - s.lo[d]) / q + f, 0, L.shape[0] - 1.001)
                i = t.astype(int)
                f_ = t - i
                f_ = (f_ * f_ * (3 - 2 * f_)).astype("f4")
                W = np.zeros((len(t), L.shape[0]), "f4")
                W[np.arange(len(t)), i] = 1 - f_
                W[np.arange(len(t)), i + 1] = f_
                L = np.tensordot(L, W, (0, 1))
            out = out + L * fall**o
        return out * 1.35

    def stones(s, k, axes, size, dims=(0, 1, 2)):
        """One number for every stone, rows laid across the joints of the row below: what falls, falls by the block. The second of `axes` is the height."""
        T = np.random.default_rng(s.seed * 1013 + k).uniform(-1, 1, (127, 113, 31)).astype("f4")
        at = [np.asarray(a, float) - s.lo[d] for a, d in zip(axes, dims)]
        j = np.floor(at[1] / size[1]).astype(int)
        shift = np.random.default_rng(k + 5).random(997)[j % 997]
        i = np.floor(at[0][:, None] / size[0] + shift[None]).astype(int)
        if len(axes) == 2:
            return T[i % 127, j[None] % 113, 7]
        q = np.floor(at[2] / size[2]).astype(int)
        return T[i[:, :, None] % 127, j[None, :, None] % 113, q[None, None] % 31]


GRIDS = (
    (0.055, 0.11),
    (0.11, 0.33),
    (0.2, 0.33),
    (0.3, 0.44),
    (0.4, 0.5),
)  # metres of a grid, and how high the steps are in which it can still show a wall losing its bricks


class Leg:
    """One straight stretch of it, as a field of distances: negative in the masonry. Any grid can be asked of it, near or far, and it is always one solid without a joint."""

    def __init__(s, i, a, b, top, bays, spring, floor, fate, quiet=None):
        s.i, s.a, s.top, s.bays, s.spring, s.floor, s.fate = i, a, top, bays, spring, floor, fate
        s.L = float(np.linalg.norm(b - a))
        U = (b - a) / s.L
        s.U3 = v3(U[0], 0, U[1])
        s.W3 = np.cross(s.U3, UP)
        s.pad, s.wide = 2.4, 4.6
        s.g0 = min(floor(u) for u in np.linspace(0, s.L, 9)) - 1.6
        s.n = Noise(700 + i, (-s.pad - 1, s.g0 - 1, -s.wide - 1), (s.L + s.pad + 1, top + 3, s.wide + 1))
        s.quiet = quiet
        rng = np.random.default_rng(520 + i)
        L, pad = s.L, s.pad
        s.cx = np.arange(-pad - 1, L + pad + 1, 0.1)
        c = np.zeros(len(s.cx))
        u = -pad - 1
        while u < L + pad + 1:
            l = float(np.clip(rng.lognormal(1.6, 0.6), 1.6, 16))
            c[(s.cx >= u) & (s.cx < u + l)] = rng.choice([0, 0.4, 0.9, 1.5, 2.3], p=[0.30, 0.26, 0.20, 0.15, 0.09])
            u += l
        k = 5
        c = np.convolve(np.pad(c, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
        s.crest_ = c + np.abs(s.n(1, [s.cx], 1.9, 3, dims=(0,))) * 0.42 + np.maximum(0, s.n(2, [s.cx], 6.0, dims=(0,))) * 0.7
        s.crest_ += (
            0.30
            * np.repeat(
                np.random.default_rng(40 + i).uniform(-1, 1, len(s.cx)), 1 + np.random.default_rng(41 + i).integers(2, 13, len(s.cx))
            )[: len(s.cx)]
        )
        s.crest_ = np.maximum(0, s.crest_) * (0.35 + 0.65 * s.calm(s.cx))
        s.runs = []
        for k in sorted(fate["fallen"]):
            s.runs[-1].append(k) if s.runs and s.runs[-1][-1] == k - 1 else s.runs.append([k])
        s.cuts = [
            (
                bays[r[0]][0],
                bays[r[-1]][1],
                bays[r[0]][2],
                rng.uniform(0.5, 2.0, 2),
                rng.uniform(0, 0.13, 2),
                [(bays[k][1], bays[k + 1][0], fate["fallen"][k], rng.uniform(-0.5, 0.5)) for k in r[:-1]],
                [(rng.uniform(-1, 1), rng.normal(0, 1.9), rng.uniform(0.4, 1.4), rng.uniform(0.9, 2.3)) for _ in range(4 + 3 * len(r))],
            )
            for r in s.runs
        ]
        s.feet = rng.uniform(0.02, 0.09, len(bays) + 1)
        s.near = {}

    def calm(s, x):
        """1 where anything may have happened, 0 in the bays the sun rises in: those are left as they were built."""
        k = np.ones(len(x), "f4")
        for q in s.quiet or ():
            p, r, _ = s.bays[q]
            k = np.minimum(k, ease(1.0, 6, np.maximum(p - x, x - r)))
        return k

    def at(s, u, y, o=0.0):
        return v3(s.a[0], 0, s.a[1]) + s.U3 * u + UP * y + s.W3 * o

    def ground(s, X):
        return np.array([s.floor(float(np.clip(u, 0, s.L))) for u in X], "f4")

    def field(s, h, step, x0=None, x1=None):
        L, top, bays, n = s.L, s.top, s.bays, s.n
        X = np.arange(-s.pad if x0 is None else x0, (L + s.pad if x1 is None else x1) + h, h)
        Y = np.arange(np.floor(s.g0 / h) * h, top + 1.0, h)
        W = np.arange(-DEPTH / 2 - 1.15 - (1.9 if s.fate["props"] else 0), DEPTH / 2 + 1.15 + h + (1.9 if s.fate["props"] else 0), h)
        sh = (len(X), len(Y), len(W))
        f4 = lambda a: np.asarray(a, "f4")
        x, y, w = f4(X)[:, None, None], f4(Y)[None, :, None], f4(W)[None, None]
        gr = s.ground(X)
        g = gr[:, None, None]
        calm = f4(s.calm(X))[:, None]
        up = f4(Y)[None] - gr[:, None]
        fine = h < 0.08
        brick = h < 0.15
        crest = f4(top - np.interp(X, s.cx, s.crest_))
        wound = np.zeros(len(X), "f4")
        for p, q, *_ in s.cuts:
            wound = np.maximum(wound, 1 - ease(0, 8, np.maximum(p - X, X - q)))
        wound = wound[:, None]
        # where the bricks end they end by the brick: noise is read once for every block, not once for every point, and the edge of a loss is a row of teeth
        yq = np.floor(Y / step) * step
        xq = np.floor(X / (step * 1.4)) * step * 1.4
        # the facing: a foot thick, gone in sheets with the rubble showing. More of it at the feet, along the crest, and next to what came down
        half, bare = [], []
        for side in (0, 1):
            m = (
                n(10 + side, [xq, yq], (4.4, 3.1), 2, 0.6, (0, 1))
                + 0.30 * n.stones(20 + side, [X, Y], (step * 1.9, step), (0, 1))
                + 0.75 * np.exp(-np.maximum(up, 0) / 3.6)
                + 0.55 * wound
                + 1.15 * ease(3.4, 0.3, crest[:, None] - Y[None])
                - 0.80
                + (calm - 1) * 0.22
            )
            b = ease(0, 0.10 if fine else 0.16, m)
            d = 0.11 + 0.13 * np.clip(m, 0, 1) + 0.10 * np.clip(n(12 + side, [X, Y], (1.1, 0.8), 2, 0.6, (0, 1)), -0.8, 1)
            small = 0.013 * n(14 + side, [X, Y], (1.5, 1.1), 2, 0.5, (0, 1)) + (
                0.007 * n.stones(24, [X, Y], (0.27, 0.055), (0, 1)) if fine else 0
            )
            sill = s.spring - 0.35
            proud = (np.abs(Y - sill) < 0.15) * 0.11 + (np.abs(Y - top + 2.75) < 0.17) * 0.15
            proud = proud[None] * (n.stones(26 + side, [X, Y], (0.62, 0.4), (0, 1)) > -0.62)
            half.append(f4(DEPTH / 2 + (1 - b) * (proud + small) - b * d))
            bare.append(f4(b))
        # feet: the footing comes out of the ground wider than the pier, and above it damp, carts and goats have eaten a waist
        eat = (
            np.clip(0.42 + 0.75 * n(30, [X, Y], (3.2, 1.3), 2, 0.6, (0, 1)) + 0.3 * n.stones(31, [X, Y], (0.5, 0.33), (0, 1)), 0, 1.5)
            * np.exp(-(((up - 1.35) / 0.85) ** 2))
            * 0.34
            * (0.35 + 0.65 * calm)
        )
        toe = (
            np.clip(0.50 + 0.45 * n(32, [xq, yq], (1.3, 0.5), 2, 0.6, (0, 1)) + 0.35 * n.stones(33, [X, Y], (0.62, 0.33), (0, 1)), 0, 1.2)
            * ease(0.60, 0.48, up - 0.22 * n.stones(34, [X, Y], (1.1, 9), (0, 1)))
            * 0.26
        )
        belt = f4(toe - eat)
        half = [q + belt for q in half]
        raw = f4(np.maximum(ease(0.85, 0.45, up), ease(0.12, 0.3, eat)))
        far_side = W < 0
        H_ = lambda pair: np.where(far_side[None, None], pair[0][..., None], pair[1][..., None])
        core = np.maximum(H_(bare), raw[..., None])
        lump = n(40, [X, Y, W], (0.42, 0.34, 0.42), 2 if brick else 1, 0.6)
        face = np.abs(w) - H_(half) + core * lump * (0.075 if brick else 0.05)
        # tunnels under the arches, and what their sides lost
        room = np.full(sh[:2], -9.0, "f4")
        mended = np.zeros(sh[:2], bool)
        xx, yy = X[:, None], Y[None]
        for k, (p, q, sp) in enumerate(bays):
            c, r = (p + q) / 2, (q - p) / 2
            lined = s.fate["lined"].get(k)
            if lined:
                r -= lined
                mended |= (np.abs(xx - c) < r + 0.95) & (yy < sp + r + 0.95) & (np.abs(xx - c) > r - 0.5)
            room = np.maximum(room, np.where(yy > sp, r - np.hypot(xx - c, yy - sp), r - np.abs(xx - c)))
        wq = np.floor(W / (step * 1.4)) * step * 1.4
        jamb = (
            n(50, [X, yq, wq], (7.0, 2.6, 1.9), 2, 0.6)
            + 0.30 * n.stones(51, [X, Y, W], (9, step, step * 1.8))
            + (0.55 * np.exp(-np.maximum(up, 0) / 3.0) - 0.66 + (calm - 1) * 0.22)[..., None]
        )
        jb = ease(0, 0.10 if fine else 0.16, jamb)
        void = (
            room[..., None]
            + jb * (0.10 + 0.15 * np.clip(jamb, 0, 1) + 0.07 * lump)
            + (0 if h > 0.15 else 0.012 * n(52, [X, Y, W], (5, 0.5, 0.7)))
            - belt[..., None] * 0.8
        )
        near_room = room[..., None] > -0.42
        core = np.maximum(core, np.where(near_room & (face < -0.28), np.maximum(jb, raw[..., None]), 0))
        lid = y - crest[:, None, None] - 0.20 * n.stones(60, [X, Y, W], (0.7, 0.33, 0.6))
        body = np.maximum(np.maximum(face, void), lid)
        # corners are the first to go: course by course, a finger here and an arm there
        gone = np.clip(
            n(70, [xq, yq], (3.4, 2.3), 2, 0.55, (0, 1))
            + 0.30 * n.stones(71, [X, Y], (4.0, step), (0, 1))
            + 0.22 * n.stones(73, [X, Y], (4.0, step * 3), (0, 1))
            + 0.40 * np.exp(-np.maximum(up, 0) / 2.0)
            - 0.42,
            0,
            1.0,
        ) * (0.30 + 0.70 * calm)
        gone = f4(0.022 + 0.020 * n.stones(74, [X, Y], (4.0, step), (0, 1)) + 0.62 * gone)
        arch = ease(s.spring - 0.2, s.spring + 0.5, Y)[None]
        gone = gone * (1 - 0.45 * arch)
        body = np.maximum(body, (face + void) * 0.7071 + gone[..., None])
        body = np.maximum(
            body, (face + lid) * 0.7071 + 0.09 + f4(0.24 * np.clip(n(72, [X], 1.7, 2, dims=(0,)), -0.7, 1))[:, None, None] * calm[..., None]
        )
        core = np.maximum(core, np.where((face > -0.5) & (lid > -0.9), 1, 0))
        core = np.maximum(core, ease(0.10, 0.16, gone)[..., None] * ((face + void) > -1.42 * gone[..., None] - 0.22))
        body = np.maximum(body, np.maximum(-x, x - L) - 1.6)
        # what came down. At the two ends of a gap the arch still tries: a stub of it hangs in the air
        heap = np.zeros((len(X), len(W)), "f4")
        for p, q, sp, (s0, s1), (k0, k1), piers, stones in s.cuts:
            ragged = 0.55 * n(80, [xq, yq, W], (1.5, 1.6, 1.8), 2, 0.6) + 0.30 * n.stones(81, [X, Y, W], (0.8, step, 0.75))
            hi = np.maximum(y - sp - 1, 0)
            cut = np.minimum(x - (p + s0 - k0 * hi), (q - s1 + k1 * hi) - x)
            for a1, b1, H, tilt in piers:
                m = (a1 + b1) / 2
                cut = np.minimum(cut, np.maximum(np.abs(x - m) - PIER / 2 - 0.5, y - (g + H + (x - m) * tilt)))
            if H_ is not None:
                body = np.maximum(body, cut + ragged)
                core = np.maximum(core, cut + ragged > -0.55)
            for m, z, hh, r in stones:
                m = (p + q) / 2 + m * ((q - p) / 2 + 1)
                heap = np.maximum(heap, f4(hh * np.exp(-((X[:, None] - m) ** 2 + (W[None] - z) ** 2) / r**2)))
            ch = np.minimum(0.46 - np.abs(w), np.minimum(y - (top - 2.35), top - 0.75 - y))
            body = np.maximum(body, np.where((x > p - 2.6) & (x < q + 2.6), ch, -9))  # the channel, seen in section where it was cut
        kind = np.zeros(sh, "f4")
        kind[mended] = 1
        kind *= 1 - 0.8 * core
        # walls somebody built into an arch, to keep animals in or the rest of it up; and buttresses against a pier
        for k, H in s.fate["walled"].items():
            p, q, sp = bays[k]
            fill = (
                np.maximum(
                    np.maximum(np.maximum(p - 0.2 - x, x - q - 0.2), np.abs(w + 0.35) - 0.42),
                    y - (g + H) - 0.35 * n(83, [X, Y], (1.1, 0.6), 2, 0.5, (0, 1))[..., None],
                )
                + lump * 0.03
            )
            m = fill < body
            kind[m] = 1
            core = np.where(m, 0, core)
            body = np.minimum(body, fill)
        for k, (H, side) in s.fate["props"].items():
            m = bays[k][0] - PIER / 2
            out = DEPTH / 2 - 0.3 + 2.3 * np.clip(1 - (y - g) / H, 0, 1) ** 0.9
            prop = np.maximum(np.maximum(np.abs(x - m) - 1.05, w * side - out), np.maximum(-(w * side), y - (g + H))) + lump * 0.05
            m = prop < body
            kind[m] = 1
            core = np.where(m, 0.15, core)
            body = np.minimum(body, prop)
        # the holes of the scaffolding, where one passes close enough to see that they are holes
        if fine:
            for u, v, e, hgt, side in s.putlogs():
                i0, i1, j0, j1 = *np.searchsorted(X, (u - e, u + e)), *np.searchsorted(Y, (v, v + hgt))
                i0 < i1 <= len(X) - 1 and np.maximum(
                    body[i0:i1, j0:j1], np.where(w[0, 0] * side > DEPTH / 2 - 0.42, 0.05, -9), out=body[i0:i1, j0:j1]
                )
        foot = np.zeros((len(X), len(W)), "f4")
        for k in range(len(bays) + 1):
            m = bays[k][0] - PIER / 2 if k < len(bays) else bays[-1][1] + PIER / 2
            d = np.maximum(np.maximum(np.abs(X[:, None] - m) - PIER / 2, np.abs(W[None]) - DEPTH / 2), 0)
            foot = np.maximum(foot, s.feet[k] * np.exp(-((d / 0.45) ** 2)))
        earth = y - g - (np.maximum(foot, heap) * (1 + 0.3 * n(84, [X, W], 0.9, 2, 0.5, (0, 2))))[:, None] + 0.12
        soil = earth < body
        body = f4(np.minimum(body, earth))
        body[:, :, 0] = body[:, :, -1] = body[0] = body[-1] = body[:, -1] = 1
        from scipy.ndimage import median_filter

        if not fine:
            body = median_filter(body, 3)  # a sheet one step of the grid thick, a splinter alone in the air: no mason leaves those
        return (
            body,
            (X, Y, W),
            dict(
                core=f4(np.broadcast_to(core, sh)),
                kind=kind,
                soil=f4(soil),
                blot=f4(np.broadcast_to(n(90, [X, Y], 9, 1, dims=(0, 1))[..., None], sh)),
                fine=f4(n(91, [X, Y, W], 1.1, 2)),
            ),
            gr,
        )

    def putlogs(s):
        """Where the beams of the scaffolding went in. Whoever built it had an eye and no ruler: rows a little off, some holes closed, some that have since grown."""
        if "logs" in s.near:
            return s.near["logs"]
        r = np.random.default_rng(60 + s.i)
        out = []
        y = s.floor(s.L / 2) + 2.0
        while y < s.top - 1.3:
            for side in (-1, 1):
                u = r.uniform(0.2, 1.6)
                while u < s.L - 0.3:
                    if r.random() < 0.64:
                        e = float(np.clip(r.lognormal(-2.55, 0.32), 0.05, 0.17))
                        out.append((u, y + r.normal(0, 0.06), e, e * r.uniform(1.6, 2.7), side))
                    u += float(np.clip(r.normal(1.65, 0.42), 0.8, 3.0))
            y += float(np.clip(r.normal(1.62, 0.26), 1.1, 2.4))
        s.near["logs"] = out
        return out

    def solid(s, u, y, w):
        """Distance from the wall at one point, read on the grid the leg was drawn with: negative in the masonry."""
        G, (X, Y, W) = s.near["grid"]
        h = X[1] - X[0]
        return float(sample(G, np.array([[(u - X[0]) / h, (y - Y[0]) / h, (w - W[0]) / h]]))[0])

    def flush(s, u, y, side, reach=0.09):
        """Whether the facing is still there: full just behind its plane, empty just before it."""
        return s.solid(u, y, side * (DEPTH / 2 - reach)) < -0.01 and s.solid(u, y, side * (DEPTH / 2 + 0.16)) > 0


STRAY = 0.13  # metres a corner may stand off the wall it was cut from


def rest(V, W, h):
    """Fewer triangles must not mean longer thorns: a corner that left the wall goes back to it."""
    from scipy.spatial import cKDTree

    d, i = cKDTree(W).query(V)
    far = d * h > STRAY
    return np.where(far[:, None], W[i], V)


LAP = 0.30  # how far the wall beside the road goes on over its neighbour


def skin(S, leg, cut, h, want, name, clip=None, eye=None, tone=(1, 1, 1)):
    """Triangles of a field with their colour and their light, about `want` of them. `clip`: the stretch to keep, inside or outside of it."""
    from scipy.ndimage import gaussian_filter

    G, (X, Y, W), fields, gr = cut
    U3, W3, top, floor = leg.U3, leg.W3, leg.top, leg.floor
    V, F = nets(G)
    y_ = Y[0] + V[:, 1] * h
    gg = np.interp(X[0] + V[:, 0] * h, X, gr)
    F = F[(y_[F] > gg[F] - 0.25).any(1)]
    if clip:
        x_ = X[0] + V[:, 0] * h
        inn = ((x_[F] > clip[0]) & (x_[F] < clip[1])).all(1)
        F = F[inn if clip[2] else ~inn]
    use = np.unique(F)
    new = -np.ones(len(V), int)
    new[use] = np.arange(len(use))
    V, F = V[use], new[F]
    whole = V
    V, F = thin(V, F, min(1, want / len(F)))
    V = rest(V, whole, h)
    n = np.stack([sample(np.gradient(G, axis=k), V) for k in range(3)], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    flip = (fn * n[F].mean(1)).sum(1) < 0
    if flip.mean() > 0.5:
        F = F[:, ::-1]
    k = max(1, round(0.2 / h))
    E = light(S, G[::k, ::k, ::k], V / k, n, h * k, (U3, W3), floor)
    lum = E @ [0.2126, 0.7152, 0.0722]
    E = (
        E * 0.28 + lum[:, None] * np.array([1.13, 0.98, 0.80]) * 0.72
    )  # what bounces between brown walls is brown: a ruin in the shade is never blue
    lx, ly, lw = X[0] + V[:, 0] * h, Y[0] + V[:, 1] * h, W[0] + V[:, 2] * h
    P = v3(leg.a[0], 0, leg.a[1]) + lx[:, None] * U3 + ly[:, None] * UP + lw[:, None] * W3
    NN = n[:, :1] * U3 + n[:, 1:2] * UP + n[:, 2:] * W3
    fg = lambda A: sample(A, V)
    naked, new_, dirt, blot, fine = (fg(fields[k]) for k in ("core", "kind", "soil", "blot", "fine"))
    gl = np.interp(lx, X, gr)
    hollow = fg(gaussian_filter(G, 0.14 / h)) - fg(G)
    alb = np.array(BRICK) * (1 - naked[:, None]) + np.array(CORE) * naked[:, None]
    alb = alb * (1 - new_[:, None]) + np.array(MEND) * new_[:, None]
    band = np.sin(ly * 7.9 + 2.2 * np.sin(ly * 1.7) + 1.4 * blot) * np.clip(0.5 + 0.8 * np.sin(lx * 0.9 + ly * 0.35), 0, 1)
    alb = (
        alb
        * (1 + 0.26 * blot + 0.20 * fine + 0.085 * band - 0.17 * (np.abs((ly - top) % 1.48 - 0.74) < 0.075) * (1 - naked))[:, None]
        * np.where((fine > 0.35)[:, None], [1.04, 0.98, 0.90], 1)
    )  # some courses were laid with bricks from another kiln; and no two square metres have the same history
    alb = alb * np.clip(1 + 4.0 * np.clip(hollow, -0.17, 0.03), 0.34, 1.10)[:, None]
    # rain runs down from the crest and leaves it black; the feet are the colour of the field
    soot = ease(3.2, 0.2, top - ly) * 0.30 + 0.16 * ease(0.2, 0.8, blot)
    alb = alb * (1 - soot)[:, None] * np.where(soot[:, None] > 0, 1 - soot[:, None] * np.array([0.12, 0.02, -0.08]), 1)
    e = np.maximum(ease(0.75, 0.05, ly - gl) * 0.6, dirt)
    alb = alb * (1 - e[:, None]) + np.array(EARTH) * e[:, None]
    alb = alb * (np.array(tone) if eye is None else 1 + ease(18, 70, np.abs(lx - eye))[:, None] * (np.array(FAR) - 1))
    # two materials: bricks, and the rubble they were hiding
    rough = np.maximum(naked, dirt)[F].mean(1) > 0.5
    ax = np.abs(n[F].mean(1)).argmax(1)
    reg = REG()
    for mat, m in (("roman", ~rough), ("core", rough)):
        mean = np.array(reg["sets"][reg["materials"][mat]["set"]]["mean"])
        for axis in range(3):
            f = F[m & (ax == axis)]
            if not len(f):
                continue
            ids, inv = np.unique(f, return_inverse=True)
            q = inv.reshape(-1, 3)
            uv = {0: np.stack([lw[ids] + 7, ly[ids]], 1), 1: np.stack([lw[ids] + 3, lx[ids]], 1), 2: np.stack([lx[ids], ly[ids]], 1)}[axis]
            t = np.clip(alb[ids] * E[ids] / mean, 0, 1) ** (1 / 2.2)
            S.bag.add(name, mat, P[ids], NN[ids], q, uv, np.concatenate([t, np.full((len(t), 1), 0.7)], 1), (0.25, 0, 0.15, 0))
    leg.shade = [E[(n[:, 2] * k > 0.8) & (ly > gl + 8)].mean(0) for k in (-1, 1)]
    return len(F)


FAR = (1.38, 1.0, 0.60)  # the air between is blue: what is far must be browner than brown to arrive brown


def tinted(leg, C, side, set_, tone=(1, 1, 1)):
    return np.concatenate(
        [
            np.clip(np.asarray(C) * tone * leg.shade[int(side > 0)] / np.array(REG()["sets"][set_]["mean"]), 0, 1) ** (1 / 2.2),
            np.full((len(C), 1), 0.7),
        ],
        1,
    )


def quads(S, name, mat, Q, N, uv, C, mask=(0.2, 0, 0.1, 0)):
    """Loose four-cornered faces, each turned to look along its normal."""
    if not len(Q):
        return 0
    Q, N = np.asarray(Q, float), np.asarray(N, float)
    flip = (np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]) * N).sum(1) < 0
    i = np.arange(len(Q))[:, None] * 4
    F = np.where(flip[:, None, None], np.stack([i + [2, 1, 0], i + [3, 2, 0]], 1), np.stack([i + [0, 1, 2], i + [0, 2, 3]], 1))
    C = np.repeat(np.asarray(C, float), 4, 0) if len(C) == len(Q) else C
    S.bag.add(name, mat, Q.reshape(-1, 3), np.repeat(N, 4, 0), F.reshape(-1, 3), np.asarray(uv, float).reshape(-1, 2), C, mask)
    return len(Q) * 2


def ring(S, leg, k, side, name, tone, near, n=18):
    """Two rows of bricks a foot and a half long, stood on edge around the arch: they fan out, they stand proud of the wall by the thickness of a hand, and that is how one knows it is an arch.
    Where the facing fell the ring went with it. `near`: one counts the bricks, with the lime sunk between them."""
    p, q, sp = leg.bays[k]
    lined = leg.fate["lined"].get(k, 0)
    c, r0 = (p + q) / 2, (q - p) / 2 - lined - 0.02
    rng = np.random.default_rng(900 + leg.i * 40 + k * 2 + (side > 0))
    at, U3, W3 = leg.at, leg.U3, leg.W3
    col = np.array(MEND) * rng.uniform(0.66, 0.84) * (1.16, 1.0, 0.88)
    pt = lambda a, r, o: at(c - np.cos(a) * r, sp + np.sin(a) * r, side * (DEPTH / 2 + o))
    ray = lambda a: -np.cos(a) * U3 + np.sin(a) * UP
    tris = 0
    rows = ((r0, r0 + 0.30, 0.065), (r0 + 0.315, r0 + 0.60, 0.042))
    stands = lambda a, r: (
        leg.flush(c - np.cos(a) * r, sp + np.sin(a) * r, side)
        if not lined
        else leg.solid(c - np.cos(a) * r, sp + np.sin(a) * r, side * (DEPTH / 2 - 0.1)) < 0
    )
    for lo, hi, lift in rows:
        Q, N, V, C = [], [], [], []
        m = int((np.pi + 0.16) * (lo + hi) / 2 / (0.062 if near else (np.pi * r0 / n)))
        step = (np.pi + 0.16) / m
        ok = [stands(-0.08 + (j + 0.5) * step, (lo + hi) / 2 + 0.06) for j in range(m)]
        if not near:
            ok = [o and (ok[j - 1] if j else True) or (o and j + 1 < m and ok[j + 1]) for j, o in enumerate(ok)]
        for j in range(m):
            if not ok[j] or (near and rng.random() < 0.03):
                continue
            a, b = -0.08 + j * step, -0.08 + (j + 1) * step
            if near:  # the lime first, then the brick over it
                Q.append([pt(a, lo, 0.02), pt(b, lo, 0.02), pt(b, hi, 0.02), pt(a, hi, 0.02)])
                N.append(W3 * side)
                V.append([(a * lo, lo), (b * lo, lo), (b * hi, hi), (a * hi, hi)])
                C.append(np.array([0.36, 0.30, 0.23]) * 0.62)
                d = 0.0075 / ((lo + hi) / 2)
                a, b = a + d * rng.uniform(0.7, 1.6), b - d * rng.uniform(0.7, 1.6)
                lo_, hi_ = lo + rng.uniform(-0.008, 0.012), hi - rng.uniform(0, 0.035)
            else:
                lo_, hi_ = lo, hi
            o = lift + (rng.uniform(-0.014, 0.012) if near else rng.uniform(-0.012, 0.012))
            tint = (
                col * (rng.uniform(0.72, 1.2) if near else rng.uniform(0.88, 1.1)) * [1, rng.uniform(0.90, 1.04), rng.uniform(0.84, 1.04)]
            )
            mid = (a + b) / 2
            T = -np.array(np.sin(mid)) * -U3 + np.cos(mid) * UP
            back = 0.0 if near else -0.22
            Q.append([pt(a, lo_, o), pt(b, lo_, o), pt(b, hi_, o), pt(a, hi_, o)])
            N.append(unit(W3 * side + S_(rng, U3) * (1 if near else 0)))
            V.append([(lo_, a * hi), (lo_, b * hi), (hi_, b * hi), (hi_, a * hi)])
            C.append(tint)
            for r_, s_, k_ in ((hi_, 1, 1.0), (lo_, -1, 0.62)):
                Q.append([pt(a, r_, back), pt(b, r_, back), pt(b, r_, o), pt(a, r_, o)])
                N.append(ray(mid) * s_)
                V.append([(0, a * hi), (0, b * hi), (0.1, b * hi), (0.1, a * hi)])
                C.append(tint * k_)
            for e, s_, open_ in ((a, -1, near or not (j and ok[j - 1])), (b, 1, near or not (j + 1 < m and ok[j + 1]))):
                if open_:
                    Q.append([pt(e, lo_, back), pt(e, hi_, back), pt(e, hi_, o), pt(e, lo_, o)])
                    N.append(T * s_)
                    V.append([(lo_, 0), (hi_, 0), (hi_, 0.1), (lo_, 0.1)])
                    C.append(tint * 0.7)
        if Q:
            tris += quads(S, name, "cement" if near else "brick", Q, N, V, tinted(leg, C, side, "concrete" if near else "laterizio", tone))
    return tris


def courses(S, leg, name, sides, tone, skip=None, lift=0.032):
    """Five rows of small bricks, one of large flat ones, all the way up. From across the fields it is lines, darker where the lime washed out, paler where somebody mended: what says bricks when a brick is less than a pixel."""
    rng = np.random.default_rng(1200 + leg.i)
    Q, N, V, C = [], [], [], []
    tris = 0
    y = np.floor(leg.g0) + 2.4
    for side in sides:
        Q, N, V, C = [], [], [], []
        y = leg.floor(leg.L / 2) + 1.4
        while y < leg.top - 0.5:
            u = rng.uniform(-0.5, 1)
            hgt = float(rng.choice([0.07, 0.10, 0.14, 0.30], p=[0.4, 0.3, 0.2, 0.1]))
            while u < leg.L:
                l = float(np.clip(rng.lognormal(0.6, 0.6), 0.5, 6))
                a, b = max(0.1, u), min(leg.L - 0.1, u + l)
                u += l * rng.uniform(1.0, 1.5)
                if skip and b > skip[0] and a < skip[1]:
                    continue
                e = np.arange(a, b, 0.3)
                good = [leg.flush(v, y, side, 0.07) for v in e]
                run = None
                for v, g in zip(np.append(e, b), good + [False]):  # only the part of it that still has a wall under it
                    if g and run is None:
                        run = v
                    if not g and run is not None:
                        if v - run > 0.55:
                            q0, q1 = run + 0.06, v - 0.24
                            Q.append(
                                [
                                    leg.at(q0, y - hgt / 2, side * (DEPTH / 2 + lift)),
                                    leg.at(q1, y - hgt / 2, side * (DEPTH / 2 + lift)),
                                    leg.at(q1, y + hgt / 2, side * (DEPTH / 2 + lift)),
                                    leg.at(q0, y + hgt / 2, side * (DEPTH / 2 + lift)),
                                ]
                            )
                            N.append(leg.W3 * side)
                            V.append([(q0, y), (q1, y), (q1, y + hgt), (q0, y + hgt)])
                            C.append(
                                np.array(BRICK)
                                * (
                                    (rng.uniform(0.56, 0.80) if skip is None else rng.uniform(0.70, 0.88))
                                    if rng.random() < 0.8
                                    else rng.uniform(1.06, 1.18)
                                )
                            )
                        run = None
            y += float(rng.choice([0.44, 0.74, 1.48], p=[0.3, 0.45, 0.25]))
        if Q:
            tris += quads(S, name, "roman", Q, N, V, tinted(leg, C, side, "cortina", tone))
    return tris


def holes(S, leg, name, sides, tone, skip=None):
    """The same holes of the scaffolding for whoever sees them from the road: black, uneven, one in three closed."""
    Q, N, V, C = [], [], [], []
    rng = np.random.default_rng(61 + leg.i)
    for u, y, e, hgt, side in leg.putlogs():
        if side not in sides or (skip and skip[0] < u < skip[1]):
            continue
        o = DEPTH / 2 + 0.1
        while o > DEPTH / 2 - 0.5 and leg.solid(u, y + hgt / 2, side * o) > 0:
            o -= 0.04
        if o < DEPTH / 2 - 0.46 or any(leg.solid(u + a, y + hgt / 2 + b, side * (o - 0.14)) > 0 for a in (-0.3, 0.3) for b in (-0.3, 0.3)):
            continue
        j = lambda: rng.uniform(0.78, 1.18)
        Q.append(
            [
                leg.at(u - e * j(), y, side * (o + 0.05)),
                leg.at(u + e * j(), y + rng.normal(0, 0.02), side * (o + 0.05)),
                leg.at(u + e * j(), y + hgt * j(), side * (o + 0.05)),
                leg.at(u - e * j(), y + hgt * j(), side * (o + 0.05)),
            ]
        )
        N.append(leg.W3 * side)
        V.append([(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)])
        C.append((0.16, 0.13, 0.11, 0.7))
    return quads(S, name, "core", Q, N, V, np.repeat(np.array(C), 4, 0), (0.9, 0, 0.1, 0)) if Q else 0


_reg = None


def REG():
    global _reg
    if _reg is None:
        _reg = json.loads((Path(__file__).resolve().parents[4] / "src/world/materials.json").read_text())
    return _reg


# What happened to each leg, decided by hand: the sun rises in the bays the road looks at, everything else may have fallen.
# fallen: bay -> height of the stump on its right, when the next bay fell too. grid: metres; want: triangles; seen from this far it is one solid like the one beside the road, only with fewer of them.
FATE = [
    dict(fallen={3: 9, 4: 0}, lined={1: 0.5, 10: 0.55}, grid=0.40, want=4200),
    dict(fallen={2: 0, 7: 12, 8: 0}, lined={4: 0.5, 11: 0.5}, grid=0.30, want=5600),
    dict(fallen={3: 0}, lined={0: 0.55, 5: 0.5}, walled={1: 6}, grid=0.20, want=7000, rich=26000),
    dict(lined={-2: 0.5}),
    dict(
        fallen={2: 0, 7: 13, 8: 6, 9: 0},
        lined={0: 0.5, 4: 0.6, 6: 0.5},
        walled={5: 7.5},
        props={4: (12, -1), 11: (9, -1)},
        grid=0.20,
        want=9000,
        rich=30000,
    ),
    dict(fallen={1: 0, 6: 7, 7: 0}, lined={3: 0.5, 8: 0.55}, grid=0.30, want=5600),
    dict(fallen={3: 0, 8: 4, 9: 0}, lined={5: 0.5}, grid=0.40, want=4200),
]


def whole(leg, cut):
    """No light may come through it: every loose piece of a leg stands on the ground, and nothing in it is thinner than a brick is long."""
    from scipy.ndimage import label

    G, (X, Y, W), _, gr = cut
    L, n = label(G < 0)
    low = np.unique(L[np.arange(len(X))[:, None], np.clip(np.searchsorted(Y, gr + 0.3), 0, len(Y) - 1)[:, None], np.arange(len(W))[None]])
    loose = np.setdiff1d(np.arange(1, n + 1), low)
    if len(loose):
        G[np.isin(L, loose)] = 0.5
    return len(loose)


def aqueduct(S, w, base):
    """Fifteen metres of arch, six hundred of ruin. One bay is wider and has a road in it."""
    from .far import ground_y

    pts = np.array(w["pts"], float)
    own = w["cross"]["leg"] - 1
    c = np.array(w["cross"]["at"], float)
    half = w["cross"]["span"] / 2
    top = w["top"]
    total = 0
    only = os.environ.get("LEGS")
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        if only and str(i) not in only:
            continue
        L = float(np.linalg.norm(b - a))
        U = (b - a) / L
        near = i == own
        floor = (lambda u, a=a, U=U: float(S.plan.y(*(a + U * u)))) if near else (lambda u, a=a, U=U: ground_y(S, *(a + U * u), base))
        spring = top - CROWN - SPAN / 2
        fate = dict(FATE[i % len(FATE)])
        quiet = None
        if near:
            m = float((c - a) @ U)
            bays = [(m - half, m + half, top - 5.6 - half)]
            x = m + half
            while x + PITCH < L + 0.6:
                bays.append((x + PIER, x + PITCH, spring))
                x += PITCH
            x = m - half
            while x - PITCH > -0.6:
                bays.insert(0, (x - PITCH, x - PIER, spring))
                x -= PITCH
            road = next(k for k, q in enumerate(bays) if abs((q[0] + q[1]) / 2 - m) < 0.1)
            quiet = set(range(max(0, road - 3), road + 2))
            fate["fallen"] = {road + 3: 11.5, road + 4: 0} if road + 4 < len(bays) else {}
            fate["lined"] = {road + 2: 0.5, 0: 0.5}
            fate["props"] = {road + 2: (10, -1)}
        else:
            n = int((L - PIER) // PITCH)
            o = (L - n * PITCH - PIER) / 2
            bays = [(o + PIER + k * PITCH, o + (k + 1) * PITCH, spring) for k in range(n)]
        for k in ("fallen", "lined", "walled", "props"):
            fate[k] = {q: v for q, v in fate.get(k, {}).items() if 0 <= q < len(bays)}
        leg = Leg(i, a, b, top, bays, spring, floor, fate, quiet)
        mid_ = (a + b) / 2
        face = 1 if leg.W3[[0, 2]] @ (np.array([-4, 200.0]) - mid_) > 0 else -1
        name = f"aqueduct{i}"
        up = [k for k in range(len(bays)) if k not in fate["fallen"]]
        tris = 0

        def cut(h, step, *x):
            q = leg.field(h, step, *x)
            return q, whole(leg, q)

        if near:
            span = (bays[road - 1][0] + 0.5, bays[road + 1][1] - 0.5)
            (rough, _) = cut(0.20, 0.33)
            leg.near["grid"] = rough[:2]
            light_ = skin(S, leg, rough, 0.20, 24000, "lite_" + name, eye=m)
            mid, loose = cut(0.11, 0.33)
            leg.near["grid"] = mid[:2]
            tris += skin(S, leg, mid, 0.11, 62000, "rich_" + name, (span[0] + 0.02, span[1] - 0.02, False), eye=m)
            fine, more = cut(0.055, 0.11, span[0] - 0.5, span[1] + 0.5)
            tris += skin(S, leg, fine, 0.055, 95000, "rich_" + name, (span[0] - LAP, span[1] + LAP, True), eye=m)
            loose += more
            for k in up:
                here = span[0] - 0.6 < bays[k][0] and bays[k][1] < span[1] + 0.6
                for side in (-1, 1):
                    tris += ring(S, leg, k, side, "rich_" + name, (1, 1, 1), here, 24)
                    light_ += ring(S, leg, k, side, "lite_" + name, (1, 1, 1), False, 10) if side == face else 0
            tris += courses(S, leg, "rich_" + name, (-1, 1), (1, 1, 1), span, 0.014) + holes(
                S, leg, "rich_" + name, (-1, 1), (1, 1, 1), span
            )
        else:
            h = fate["grid"]
            far, loose = cut(h, max(0.33, h * 1.3))
            leg.near["grid"] = far[:2]
            rich = fate.get("rich")
            light_ = skin(S, leg, far, h, fate["want"], ("lite_" if rich else "") + name, tone=FAR)
            if rich:
                tris += skin(S, leg, far, h, rich, "rich_" + name, tone=FAR)
            for k in up:
                if rich:
                    tris += sum(ring(S, leg, k, side, "rich_" + name, FAR, False, 16) for side in (-1, 1))
                light_ += ring(S, leg, k, face, ("lite_" if rich else "") + name, FAR, False, 9)
            tris += courses(S, leg, "rich_" + name, (face,), FAR) + holes(S, leg, "rich_" + name, (face,), FAR)
        dress(S, leg, bays, near, np.random.default_rng(530 + i))
        total += tris
        print(f"  leg {i}: {tris} close, {light_} from afar, {loose} loose stones taken away" + (" (the road)" if near else ""))
        if near:
            for k, (p, q, _) in enumerate(bays):
                for u in (p - PIER / 2,) + ((q + PIER / 2,) if k == len(bays) - 1 else ()):
                    S.anchors.setdefault("piers", []).append([*[round(float(v), 2) for v in leg.at(u, 0)[[0, 2]]], 2.05])
    print(f"aqueduct: {total} triangles")


S_ = lambda rng, U3: U3 * rng.normal(0, 0.05) + UP * rng.normal(0, 0.05)


def rubble(v):
    """A lump of the core, corners knocked off, half in the earth."""

    def b(p):
        rng = np.random.default_rng(300 + v)
        D = np.array(
            [(np.cos(a) * np.sin(t), np.cos(t), np.sin(a) * np.sin(t)) for t in (0.9, 1.75) for a in np.arange(5) * 2 * np.pi / 5 + t]
            + [(0, 1, 0)]
        )
        P = D * [0.17, 0.13, 0.13] * rng.uniform(0.7, 1.25, (11, 1)) + [0, 0.05, 0]
        F = [t for k in range(5) for j in [(k + 1) % 5] for t in ((k, 10, j), (k, j, k + 5), (j, j + 5, k + 5))]
        for f in F:
            q = P[list(f)]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            q = q if n @ (q.mean(0) - [0, 0.05, 0]) > 0 else q[::-1]
            n = unit(np.cross(q[1] - q[0], q[2] - q[0]))
            p.b.add(
                p.n,
                "stone",
                q,
                unit(n + unit(q.mean(0)) * 0.5),
                [(0, 1, 2)],
                q[:, [0, 1]] + q[:, [2, 2]],
                (0.9, 0.9, 0.9, 0.5),
                (0.9, 0, 1, 0.4),
            )

    return b


def dress(S, leg, bays, near, rng):
    """What grows on it and at its feet: capers and ivy down the face, a fig in a crack, high grass where nobody can mow."""
    from .green import hanging, bush

    i, top, floor, at, probe, L, W3 = leg.i, leg.top, leg.floor, leg.at, leg.solid, leg.L, leg.W3
    seen = i in (2, 3, 4, 5)
    if not seen:
        return
    keep = S.g.covered.buffer(0.25)
    free = lambda q: not near or not contains_xy(keep, q[0], q[2])  # people walk there: nothing roots in a pavement

    def crest(u, w=0.0):
        y = top + 0.6
        while y > floor(u) + 3 and probe(u, y, w) > 0:
            y -= 0.25
        return y

    for _ in range(int(L * {3: 1.1, 4: 0.8}.get(i, 0.35))):
        u, o = rng.uniform(0.5, L - 0.5), rng.uniform(-1.2, 1.2)
        y = crest(u, o)
        if y < floor(u) + 4:
            continue
        if rng.random() < 0.8:
            S.G.rough(at(u, y - 0.1, o), rng, 0.8)
        else:
            s = -1 if rng.random() < 0.75 else 1
            S.parts.place(
                f"creeper{int(rng.integers(3))}",
                hanging(20 + int(rng.integers(3))),
                at(u, y - 0.1, s * (DEPTH / 2 - 0.15)),
                float(np.arctan2(W3[0] * s, W3[2] * s)),
                rng.uniform(0.9, 2.0),
                "#ffffff",
                rng.random(),
            )
    for _ in range({3: 4, 4: 6}.get(i, 3)):
        u = rng.uniform(4, L - 4)
        y = crest(u)
        v = int(rng.integers(2))
        y > floor(u) + 5 and S.parts.place(
            f"bramble{v}",
            bush("ivy" if v else "shrub", 90 + v, 26, (0.8, 0.42, 0.7), 0.5),
            at(u, y - 0.25, rng.uniform(-0.9, 0.3)),
            rng.uniform(0, 6),
            (rng.uniform(1.5, 2.6), rng.uniform(2.0, 3.6), rng.uniform(1.5, 2.4)),
            "#ffffff",
            rng.random(),
        )
    for k, (p, q, _) in enumerate(bays):
        for u0 in (p - PIER / 2,) + ((q + PIER / 2,) if k == len(bays) - 1 else ()):
            for _ in range(7 if near else 0):  # what fell from it is still there
                s = -1 if rng.random() < 0.7 else 1
                u, o = u0 + rng.normal(0, 1.5), s * (DEPTH / 2 + 0.15 + abs(rng.normal(0, 0.55)))
                g = floor(float(np.clip(u, 0, L)))
                v = int(rng.integers(3))
                free(at(u, g, o)) and S.parts.place(
                    f"rubble{v}",
                    rubble(v),
                    at(u, g - 0.03, o),
                    rng.uniform(0, 6),
                    rng.uniform(0.5, 1.6) * (1 if rng.random() < 0.8 else 1.7),
                    str(rng.choice(["#8d7a64", "#7d6552", "#96866f", "#84604a"])),
                    rng.random(),
                )
            for _ in range(9 if near else 6 if i == 4 else 3):
                s = -1 if rng.random() < 0.8 else 1
                u, o = u0 + rng.uniform(-2.4, 2.4), s * (DEPTH / 2 + abs(rng.normal(0.25, 0.5)))
                g = floor(float(np.clip(u, 0, L)))
                if not free(at(u, g, o)):
                    continue
                if rng.random() < 0.16:
                    v = int(rng.integers(2))
                    S.parts.place(
                        f"bramble{v}",
                        bush("ivy" if v else "shrub", 90 + v, 26, (0.8, 0.42, 0.7), 0.5),
                        at(u, g - 0.1, o),
                        rng.uniform(0, 6),
                        rng.uniform(0.8, 1.9),
                        "#ffffff",
                        rng.random(),
                    )
                else:
                    S.G.rough(at(u, g - 0.02, o), rng, 1.3)
