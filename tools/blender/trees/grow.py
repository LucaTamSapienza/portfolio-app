"""Skeletons and foliage, from rules of growth. Game axes: metres, Y up. Nothing here needs Blender.

A tree is a graph of nodes. Every new shoot leaves the wood that is already there where it costs least: short way, small
change of direction, not too far from the root. Thickness comes last, from the tips down, as water pipes would add up."""

import numpy as np

UP = np.array([0.0, 1.0, 0.0])


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def side(d, rng):
    """Any direction square to d."""
    r = rng.normal(size=3)
    return unit(r - d * r.dot(d))


class Wood:
    def __init__(s, seed):
        s.rng = np.random.default_rng(seed)
        s.p, s.t, s.up, s.far, s.tag, s.tip = [], [], [], [], [], {}

    def node(s, p, t, parent, tag):
        s.p.append(np.asarray(p, float))
        s.t.append(unit(t))
        s.up.append(parent)
        s.far.append(0.0 if parent < 0 else s.far[parent] + np.linalg.norm(p - s.p[parent]))
        s.tag.append(tag)
        return len(s.p) - 1

    def curve(s, a, b, ta, tb, parent, tag, step=0.4, wob=0.03):
        """A bent shoot from node `parent` at a to b. Real wood is never a clean arc: it changes its mind a little."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        n = max(2, int(np.ceil(L / step)))
        u = np.linspace(0, 1, n + 1)[1:, None]
        ta, tb = unit(ta) * L * 1.05, unit(tb) * L * 1.05
        h = (2 * u**3 - 3 * u**2 + 1) * a + (u**3 - 2 * u**2 + u) * ta + (-2 * u**3 + 3 * u**2) * b + (u**3 - u**2) * tb
        if wob:
            k = s.rng.normal(0, wob * L, (3, 3))
            f = np.sin(np.pi * u * np.array([[1, 2, 3]])) / np.array([[1, 1.6, 2.2]])
            h = h + (f @ k) * np.sin(np.pi * u)
        q = parent
        prev = a
        for x in h:
            q = s.node(x, x - prev, q, tag)
            prev = x
        return q

    def reach(s, target, tag, near=None, bend=1.4, root=0.28, rise=0.5, lift=0.6, min_far=0.0, step=0.4, wob=0.03, pool=None):
        """Grow a shoot to `target` from the best place on the tree."""
        P, T, F = np.array(s.p), np.array(s.t), np.array(s.far)
        d = target - P
        L = np.linalg.norm(d, axis=1) + 1e-9
        c = (d * T).sum(1) / L
        cost = L * (1 + bend * (1 - c)) + root * F + rise * np.maximum(0, -d[:, 1])
        cost[F < min_far] = 1e9
        cost[c < -0.1] += 50
        if near is not None:
            cost[L > near] += 100
        if pool is not None:
            m = np.ones(len(P), bool)
            m[pool] = False
            cost[m] += 1000
        q = int(np.argmin(cost))
        w = unit(d[q])
        return s.curve(P[q], target, T[q] * 0.75 + w * 0.8, w + UP * lift, q, tag, step, wob)

    def thickness(s, foot, tip=0.007, power=2.35):
        n = len(s.p)
        kids = [[] for _ in range(n)]
        for i, u in enumerate(s.up):
            if u >= 0:
                kids[u].append(i)
        a = np.zeros(n)
        for i in range(n - 1, -1, -1):
            a[i] = sum(a[k] for k in kids[i]) if kids[i] else tip**power
        r = a ** (1 / power)
        s.r = tip + (r - tip) * (foot - tip) / max(r[0] - tip, 1e-6)
        s.kids = kids
        return s

    def limbs(s):
        """Chains of nodes: the thickest child carries on, the others start inside the parent."""
        out = []
        todo = [(0, None)]
        while todo:
            i, frm = todo.pop()
            chain = ([frm] if frm is not None else []) + [i]
            while s.kids[i]:
                k = sorted(s.kids[i], key=lambda j: -s.r[j])
                todo += [(j, i) for j in k[1:]]
                i = k[0]
                chain.append(i)
            r = s.r[chain].copy()
            if frm is not None:
                r[0] = min(s.r[frm] * 0.92, r[1] * 1.45)  # the collar where a limb leaves
            out.append((np.array(s.p)[chain], r, s.tag[chain[-1]], frm is None))
        return sorted(out, key=lambda c: -c[1].max())


def frames(P):
    T = unit(np.gradient(P, axis=0))
    n = np.cross(T[0], [1, 0, 0]) if abs(T[0][0]) < 0.9 else np.cross(T[0], [0, 0, 1])
    N = [unit(n)]
    for a, b in zip(T, T[1:]):
        v = N[-1] - b * N[-1].dot(b)
        N.append(unit(v))
    N = np.array(N)
    return T, N, np.cross(T, N)


class Mesh:
    """Triangles with everything the game wants: position, normal, uv, colour (sky seen, sway, tone, 1)."""

    def __init__(s):
        s.P, s.N, s.U, s.C, s.F, s.n = [], [], [], [], [], 0

    def add(s, P, N, U, C, F):
        s.P.append(P)
        s.N.append(N)
        s.U.append(U)
        s.C.append(C)
        s.F.append(np.asarray(F) + s.n)
        s.n += len(P)

    def arrays(s):
        return dict(
            P=np.concatenate(s.P).astype("f4"),
            N=unit(np.concatenate(s.N)).astype("f4"),
            U=np.concatenate(s.U).astype("f4"),
            C=np.concatenate(s.C).astype("f4"),
            F=np.concatenate(s.F).astype("i4"),
        )


# strips of the bark sheet: u from, u to, metres of bark across one full tile
STRIP = {"pine": (0.0, 0.5, 1.9), "plane": (0.5, 0.75, 1.4), "cypress": (0.75, 1.0, 1.3)}
VREP = 32.0  # v is stored divided by this, so it fits sixteen bits


def tube(m, P, r, n, strip, flare=0.0, tone=0.5, sway=lambda p: 0.0, rough=0.0, seed=0, whole=False, at=0.0, scale=None):
    """Bark around a line. Thick wood wraps the strip once, thin wood folds it out and back so no seam shows.
    `at`, `scale`: where on the bark this piece begins, when it goes on from another."""
    rng = np.random.default_rng(seed)
    T, A, B = frames(P)
    a = np.linspace(0, 2 * np.pi, n + 1)
    u0, u1, W = STRIP[strip]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    L = L + at
    k = len(P)
    v0, o0 = rng.random(), rng.random() * 0.4
    R = r[:, None] * np.ones(n + 1)
    ph = rng.uniform(0, 6.28, 3)
    if rough:
        R = R * (
            1
            + rough
            * (
                np.sin(a * 2 + ph[0] + L[:, None] * 0.9) * 0.5
                + np.sin(a * 3 + ph[1] - L[:, None] * 1.7) * 0.35
                + np.sin(a * 5 + ph[2] + L[:, None] * 2.3) * 0.2
            )
        )
    if flare:  # an old tree does not stand on the ground, it holds it: the foot swells, and four or five roots go down on their own
        h = np.maximum(P[:, 1], 0)[:, None]
        toe = (0.5 + 0.5 * np.sin(a * 4 + ph[0] + 0.7 * np.sin(a * 2 + ph[1]))) ** 2.2
        R = R * (1 + 0.16 * np.exp(-h / 0.55)) + flare * r[0] * (0.22 + 1.15 * toe) * np.exp(-h / (0.13 + 0.13 * toe))
    d = A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]
    Q = P[:, None] + d * R[..., None]
    slope = np.gradient(r, np.maximum(L, 1e-6) + np.arange(k) * 1e-6) if k > 1 else 0 * r
    N = unit(d - T[:, None] * slope[:, None, None])
    if flare:
        g = np.concatenate([Q[:, -2:-1], Q, Q[:, 1:2]], 1)
        e = np.cross(np.gradient(Q, axis=0), np.gradient(g, axis=1)[:, 1:-1])
        N = unit(e * np.sign((e * d).sum(-1, keepdims=True)))  # the light has to see the roots too
    round_ = 2 * np.pi * r.mean()
    if whole:
        f = a / (2 * np.pi)
        span = 1.0
        scale = scale or max(round_, 1.2)
    else:
        span = min(0.5, round_ / 2 / W + 0.06)
        h = n // 2
        f = o0 + span * np.r_[np.arange(h + 1) / h, np.arange(n - h - 1, -1, -1) / (n - h)]
        scale = round_ / 2 / span
    U = np.stack(
        [
            np.broadcast_to(u0 + (u1 - u0) * (0.004 + 0.992 * f), (k, n + 1)),
            np.broadcast_to(((L / scale + v0) / VREP)[:, None], (k, n + 1)),
        ],
        -1,
    )
    C = np.stack(
        [
            np.ones((k, n + 1)),
            np.broadcast_to(np.array([sway(p) for p in P])[:, None], (k, n + 1)),
            np.full((k, n + 1), tone),
            np.ones((k, n + 1)),
        ],
        -1,
    )
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing="ij")
    q = (i * (n + 1) + j).ravel()
    F = np.concatenate([np.stack([q, q + n + 1, q + 1], 1), np.stack([q + 1, q + n + 1, q + n + 2], 1)])
    c = np.cross(Q[1, 0] - Q[0, 0], Q[0, 1] - Q[0, 0])  # the first triangle says which way round they all go
    m.add(Q.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2), C.reshape(-1, 4), F if c.dot(d[0, 0]) > 0 else F[:, [0, 2, 1]])


def cards(m, items, cells):
    """items: base, right, up, width, height, cell name, normal, tone, sway at the tip, mirrored."""
    n = len(items)
    b = np.array([i[0] for i in items])
    r = np.array([i[1] for i in items])
    u = np.array([i[2] for i in items])
    w = np.array([i[3] for i in items])[:, None]
    h = np.array([i[4] for i in items])[:, None]
    N = np.array([i[6] for i in items])
    box = np.array([cells[i[5]] for i in items], float)
    fl = np.array([i[9] for i in items], bool)
    x0, x1 = np.where(fl, box[:, 2], box[:, 0]), np.where(fl, box[:, 0], box[:, 2])
    P, U, C, NN = [], [], [], []
    for x, y in ((-0.5, 0), (0.5, 0), (0.5, 1), (-0.5, 1)):
        o = r * x * w + u * y * h
        P.append(b + o)
        NN.append(unit(N + (r * x * 0.55 + u * (y - 0.4) * 0.35)))
        U.append(np.stack([np.where(x < 0, x0, x1), box[:, 3] + (box[:, 1] - box[:, 3]) * y], 1))
        C.append(
            np.stack([np.ones(n), np.array([i[8] for i in items]) * (0.35 + 0.65 * y), np.array([i[7] for i in items]), np.ones(n)], 1)
        )
    q = np.arange(n) * 4
    F = np.concatenate([np.stack([q, q + 1, q + 2], 1), np.stack([q, q + 2, q + 3], 1)]).reshape(2, n, 3).transpose(1, 0, 2).reshape(-1, 3)
    m.add(np.stack(P, 1).reshape(-1, 3), np.stack(NN, 1).reshape(-1, 3), np.stack(U, 1).reshape(-1, 2), np.stack(C, 1).reshape(-1, 4), F)


def sky_seen(at, normal, puffs, size, density, dirs=40, reach=5.0, seed=1, floor=0.05, spread=0.55):
    """How much sky a point sees through the foliage: straight rays through a cloud of tufts, each eating some light."""
    rng = np.random.default_rng(seed)
    cell = 0.3
    lo = puffs.min(0) - 1
    dim = np.ceil((puffs.max(0) + 1 - lo) / cell).astype(int) + 1
    g = np.zeros(dim)
    i = ((puffs - lo) / cell).astype(int)
    np.add.at(g, tuple(i.T), size)
    for ax in range(3):
        g = (np.roll(g, 1, ax) + 2 * g + np.roll(g, -1, ax)) / 4
    z = 1 - (np.arange(dirs) + 0.5) / dirs * (1 + 0.3)
    a = np.arange(dirs) * 2.399963 + rng.random()
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), z, np.sqrt(1 - z * z) * np.sin(a)], 1)
    t = np.arange(0.3, reach, 0.28)
    out = np.zeros(len(at))
    tot = np.zeros(len(at))
    for d in D:
        w = np.maximum(0, (normal @ d) * spread + (1 - spread)) * (1.0 if d[1] > 0 else 0.35)
        q = at[:, None] + d * t[None, :, None]
        k = ((q - lo) / cell).astype(int)
        ok = ((k >= 0) & (k < dim)).all(-1)
        k = np.clip(k, 0, dim - 1)
        s = (g[k[..., 0], k[..., 1], k[..., 2]] * ok).sum(1)
        out += w * np.exp(-density * s * 0.28)
        tot += w
    return np.clip(out / tot, floor, 1)
