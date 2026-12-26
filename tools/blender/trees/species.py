"""The trees of Rome. Each function returns {lod: (bark, leaf)} meshes; `python species.py OUT.npz` writes them all."""

import sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grow import UP, Mesh, Wood, cards, side, sky_seen, tube, unit
from sheet import UV


def resample(P, r, step):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(round(L[-1] / step)) + 1)
    t = np.linspace(0, L[-1], n)
    return np.stack([np.interp(t, L, P[:, i]) for i in range(3)], 1), np.interp(t, L, r)


def bark(w, strip, foot, sway, limits, flare=0.5, tone=lambda p, r: 0.5, rough=0.05, sizes=None):
    """limits: list of (radius from, sides, metres between rings); wood thinner than the last one is left to the leaf cards."""
    m = Mesh()
    for i, (P, r, tag, trunk) in enumerate(w.limbs()):
        big = r.max()
        lim = next((l for l in limits if big >= l[0]), None)
        if lim is None:
            continue
        keep = r >= limits[-1][0] * 0.45
        k = max(2, int(keep.sum()))
        P, r = P[:k], r[:k]
        Q, q = resample(P, r, lim[2])
        n = lim[1]
        if (
            trunk and flare
        ):  # the foot is a piece of its own, with more sides and rings where the roots are, and a hand of it under the ground: the earth is never quite where the plan says
            k = min(1, max(q[0] / 0.25, 0.35))
            y = np.array([-0.22, -0.02, 0.06, 0.14, 0.24, 0.40, 0.62, 0.95]) * k
            line = lambda y: (
                np.stack([np.interp(np.maximum(y, 0), P[:, 1], P[:, j]) if j != 1 else y for j in range(3)], 1),
                np.interp(np.maximum(y, 0), P[:, 1], r),
            )
            (A, a), (B, b), up = line(y), line(np.array([0.88 * k])), Q[:, 1] > 1.1 * k
            Q, q = np.concatenate([B, Q[up]]), np.concatenate([b, q[up]])
            wide = max(2 * np.pi * q.mean(), 1.2)
            tube(m, A, a, 16 if n > 6 else 10, strip, flare, tone(A[-1], big), lambda p: 0.0, rough, i, whole=True, scale=wide)
            tube(m, Q, q, n, strip, 0, tone(Q[len(Q) // 2], big), sway, rough, i, whole=True, at=1.10 * k, scale=wide)
            continue
        tube(m, Q, q, n, strip, 0, tone(Q[len(Q) // 2], big), sway, rough if big > 0.06 else 0, i, whole=trunk or big > 0.085)
    return m


def light(m, puffs, size, density, spread=0.55, floor=0.05, lift=0.0, seed=1):
    """Bakes the sky each vertex sees into the red of its colour."""
    a = m.arrays()
    a["C"][:, 0] = sky_seen(a["P"] + a["N"] * 0.08 + UP * lift, a["N"], puffs, size, density, seed=seed, spread=spread, floor=floor)
    return a


# ---------------------------------------------------------------- stone pine
def pine(
    seed,
    H,
    R,
    dome,
    bole,
    foot,
    forks,
    lean=(0, 0),
    pads=26,
    hang=6,
    squash=1.0,
    off=(0, 0),
    sag=0.0,
    tufts=2600,
    twin=False,
    bend=0.35,
    pad=(1.0, 1.55),
):
    """H top of the crown, R its radius, dome its height, bole where the trunk forks. The crown is a dome of cushions: needles sit on
    their upper side only, because below there is no light, so from the road one sees bare dark limbs opening like a fan."""
    w = Wood(seed)
    rng = w.rng
    base = H - dome
    C = np.array([lean[0] + off[0], base, lean[1] + off[1]])
    top = np.array([lean[0] * 0.75, bole, lean[1] * 0.75])
    k = w.node(np.zeros(3), UP, -1, "trunk")
    k = w.curve(
        np.zeros(3),
        top,
        UP - np.array([lean[0], 0, lean[1]]) * bend * 0.09,
        UP + np.array([lean[0], 0, lean[1]]) * 0.12,
        k,
        "trunk",
        0.45,
        0.012,
    )
    trunk = k
    first = len(w.p)
    # cushions: a sunflower on the dome, a few lower ones hanging at the edge
    pad_c = []
    g = 2.399963
    n = 900
    q = np.sqrt((np.arange(n) + 0.5) / n)
    a = np.arange(n) * g
    dome_y = lambda q: (dome - 0.55) * np.maximum(0, 1 - q**2.3) ** 0.62
    steep = np.hypot(1, np.gradient(dome_y(q), q * (R - 0.75) + 1e-6))
    D = np.stack([np.cos(a) * q * (R - 0.75), dome_y(q), np.sin(a) * q * (R - 0.75)], 1)
    D = D[rng.random(n) < np.clip(steep / 3, 0.25, 1)]
    pick = [int(np.argmax(D[:, 1]))]
    far_ = np.linalg.norm(D - D[pick[0]], axis=1)  # always the point of the dome farthest from the cushions already there
    while len(pick) < pads:
        pick.append(int(np.argmax(far_ * rng.uniform(0.88, 1, len(D)))))
        far_ = np.minimum(far_, np.linalg.norm(D - D[pick[-1]], axis=1))
    for x, y, z in D[pick]:
        q = np.hypot(x, z) / (R - 0.75)
        s = rng.uniform(*pad) * (1.08 - 0.22 * q) * rng.choice([0.72, 1.0, 1.22], p=[0.4, 0.38, 0.22])
        pad_c.append((np.array([C[0] + x, base + y - 0.25 + rng.normal(0, 0.14), C[2] + z * squash]), s, s * rng.uniform(0.46, 0.62)))
    for i in range(hang):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.45, 0.8) * R
        pad_c.append(
            (
                np.array([C[0] + np.cos(a) * r, base + rng.uniform(-0.25, 0.5) - sag * rng.random(), C[2] + np.sin(a) * r * squash]),
                rng.uniform(0.6, 0.95),
                rng.uniform(0.28, 0.42),
            )
        )
    # the fork: a few heavy limbs first, then everything else finds its way from them
    a0 = rng.uniform(0, 6.28)
    ends = []
    for i in range(forks):
        a = a0 + 2 * np.pi * i / forks + rng.normal(0, 0.25)
        r = R * rng.uniform(0.36, 0.52)
        e = np.array([C[0] + np.cos(a) * r, base + dome * rng.uniform(0.12, 0.3), C[2] + np.sin(a) * r * squash])
        q = trunk if i < 2 or not first else max(1, trunk - int(rng.integers(0, 3)))
        d = unit(e - w.p[q])
        ends.append(w.curve(w.p[q], e, unit(UP * 0.55 + d * 0.8), unit(d * 0.8 + UP * 0.7), q, "limb", 0.45, 0.05))
    order = sorted(range(len(pad_c)), key=lambda i: np.linalg.norm(pad_c[i][0] - top) + rng.normal(0, 0.3))
    minfar = w.far[trunk] + 0.5
    hubs = {}
    for i in order:
        c, s, h = pad_c[i]
        hubs[i] = w.reach(c - UP * h * 0.5, "limb", bend=1.1, root=0.42, rise=1.6, lift=0.45, min_far=minfar, step=0.4, wob=0.045)
    # inside each cushion the wood fans out once more
    twigs = []
    for i, (c, s, h) in enumerate(pad_c):
        near = [j for j in range(len(w.p)) if np.linalg.norm(w.p[j] - c) < s * 1.5 and w.far[j] > minfar] or [hubs[i]]
        m = max(5, int(9 * s * s))
        for j in range(m):
            q = np.sqrt((j + 0.5) / m)
            a = j * g + i
            e = c + np.array([np.cos(a) * q * s * 0.9, h * 0.72 * np.sqrt(1 - 0.8 * q * q) - 0.12, np.sin(a) * q * s * 0.9])
            e += rng.normal(0, 0.07, 3)
            twigs.append((i, w.reach(e, "twig", bend=0.9, root=0.3, rise=0.8, lift=0.8, min_far=minfar, step=0.45, wob=0.05, pool=near)))
    w.thickness(foot, 0.011, 2.3)
    # tufts on the upper side of the cushions, none where another cushion covers them
    A = np.array([s * s for _, s, _ in pad_c])
    per = tufts * A / A.sum()
    pts, nor = [], []
    for i, (c, s, h) in enumerate(pad_c):
        n = int(per[i])
        z = 1 - (np.arange(n) + 0.5) / n * 1.22
        a = np.arange(n) * g + i * 1.7
        rr = np.sqrt(np.maximum(0, 1 - z * z))
        d = np.stack([rr * np.cos(a), z, rr * np.sin(a)], 1)
        lump = 1 + 0.14 * np.sin(a * 3 + i) * rr + rng.normal(0, 0.06, n)
        p = c + d * np.array([s, h, s]) * lump[:, None]
        nn = unit(d / np.array([s, h, s]))
        ok = np.ones(n, bool)
        for j, (c2, s2, h2) in enumerate(pad_c):
            if j != i:
                e = (p - c2) / np.array([s2, h2, s2])
                ok &= ~(
                    ((e * e).sum(1) < 0.62)
                    | (((e[:, 0] ** 2 + e[:, 2] ** 2) < 0.55) & (e[:, 1] < -0.2) & (e[:, 1] > -2.2) & (rng.random(n) < 0.55))
                )
        pts.append(p[ok])
        nor.append(nn[ok])
    P, N = np.concatenate(pts), np.concatenate(nor)
    crown = unit((P - (C - UP * (R * 0.55))) * np.array([1, 1.5, 1]))
    V = unit(N * 0.62 + crown * 0.55 + rng.normal(0, 0.1, P.shape))
    size = np.full(len(P), 1.0)
    far = lambda p: np.clip((np.linalg.norm(p - top) if p[1] > bole else 0) / (R * 1.25), 0, 1) ** 1.6 * 0.55
    tone = lambda p, r: np.clip(0.25 + 0.75 * (p[1] - bole * 0.55) / (H - bole * 0.55), 0, 1)

    def leaf(pick, k, flat):
        it = []
        for q in pick:
            p, n = P[q], N[q]
            grow = unit(n * 0.75 + UP * 0.55 + rng.normal(0, 0.33, 3))
            t = rng.random()
            s = k * rng.uniform(0.8, 1.22)
            fl = rng.random() < 0.5
            sw = 0.55 + 0.45 * far(p)
            if rng.random() < flat:
                r = side(n, rng)
                u = np.cross(n, r)
                it.append((p - u * s * 0.5 + n * 0.02, r, u, s, s, "pine_top", V[q], t, sw, fl))
            else:
                r = side(grow, rng)
                it.append((p - grow * s * 0.52, r, grow, s, s, f"pine{rng.integers(3)}", V[q], t, sw, fl))
        m = Mesh()
        cards(m, it, UV)
        return m

    puffs, sz, out = P - N * 0.1, size * (2600 / tufts), {}
    ids = rng.permutation(len(P))
    shade = dict(density=2.6, spread=0.62, floor=0.06)
    for lod, limits, tris, k, flat in (
        (0, [(0.12, 9, 0.6), (0.05, 5, 0.7), (0.026, 3, 0.8), (0.0165, 3, 1.3)], 9200, 0.78, 0.26),
        (1, [(0.12, 6, 1.1), (0.05, 4, 1.3), (0.03, 3, 1.7)], 2700, 1.22, 0.3),
    ):
        b = bark(w, "pine", foot, far, limits, 0.95, tone, 0.045)
        nb = sum(len(f) for f in b.F)
        n = min(len(ids), (tris - nb) // 2)
        out[lod] = (light(b, puffs, sz, **shade), light(leaf(ids[:n], k, flat), puffs, sz, **shade))
        print(f"   lod{lod}: bark {nb}, cards {n} of {len(ids)}")
    return out


# ---------------------------------------------------------------- the others
def scatter(rng, P, N, V, sway, names, k, aspect, lean, wild, tone=None, tuck=0.5, taper=None):
    """One spray for each point, growing along its normal and towards the light."""
    it = []
    for i, (p, n, v) in enumerate(zip(P, N, V)):
        grow = unit(n * lean + UP * (1 - lean) + rng.normal(0, wild, 3))
        r = side(grow, rng) if rng.random() < 0.5 else unit(np.cross(grow, n + rng.normal(0, 0.5, 3)))
        s = k * rng.uniform(0.78, 1.22) * (1 if taper is None else taper(p))
        it.append(
            (
                p - grow * s * tuck,
                r,
                grow,
                s * aspect,
                s,
                names[rng.integers(len(names))],
                v,
                rng.random() if tone is None else tone,
                sway(p),
                rng.random() < 0.5,
            )
        )
    m = Mesh()
    cards(m, it, UV)
    return m


def pickle_(w, strip, foot, sway, bl, P, N, V, tris, leafs, puff, shade, flare=0.4, extra=None, tone=lambda p, r: 0.5):
    out = {}
    ids = w.rng.permutation(len(P))
    for lod in (0, 1):
        b = bark(w, strip, foot, sway, bl[lod], flare, tone)
        nb = sum(len(f) for f in b.F)
        ex = extra(lod) if extra else None
        ne = sum(len(f) for f in ex.F) if ex else 0
        n = min(len(ids), (tris[lod] - nb - ne) // 2)
        l = leafs(ids[:n], lod)
        if ex:
            for a, c in (("P", l.P), ("N", l.N), ("U", l.U), ("C", l.C)):
                c.extend(getattr(ex, a))
            for f in ex.F:
                l.F.append(f + l.n)
            l.n += ex.n
        out[lod] = (light(b, *puff, **shade), light(l, *puff, **shade))
        print(f"   lod{lod}: bark {nb}, cards {n} of {len(ids)}, fruit {ne}")
    return out


def cypress(seed, H, R, lean=(0, 0), split=0.0):
    """A flame of upright plumes. Never smooth: some tufts break away, the point is never quite straight."""
    w = Wood(seed)
    rng = w.rng
    axis = lambda t: np.array([lean[0] * t * t + 0.12 * np.sin(t * 5 + seed), 0, lean[1] * t * t + 0.1 * np.sin(t * 4 + 1)])
    k = w.node(np.zeros(3), UP, -1, "trunk")
    w.curve(np.zeros(3), axis(1) + UP * H * 0.9, UP, UP, k, "trunk", 0.7, 0.004)
    w.thickness(0.17, 0.02, 2.2)
    w.r = np.interp([q[1] for q in w.p], [0, H * 0.9], [0.17, 0.03])
    n = 4200
    t = (np.arange(n) + 0.5) / n
    t = 0.035 + 0.965 * t**1.22
    a = np.arange(n) * 2.399963
    prof = np.minimum(1, (t / 0.16) ** 0.55) * np.maximum(0, 1 - np.maximum(0, t - 0.3) / 0.7) ** 0.74
    lump = (
        1
        + 0.13 * np.sin(a * 3 + t * 17 + seed)
        + 0.10 * np.sin(a * 5 - t * 31)
        + 0.07 * np.sin(a * 2 + t * 53)
        - split * np.exp(-(((np.mod(a - t * 1.5, 6.283) - 3) / 0.35) ** 2)) * (t > 0.35)
    )
    deep = np.where(rng.random(n) < 0.24, rng.uniform(0.45, 0.8, n), 1.0)
    r = (R * prof + 0.05) * lump * deep
    P = np.array([axis(q) for q in t]) + np.stack([np.cos(a) * r, t * (H - 0.45) + 0.1, np.sin(a) * r], 1)
    N = unit(np.stack([np.cos(a), np.full(n, 0.28), np.sin(a)], 1))
    V = unit(N + rng.normal(0, 0.16, P.shape))
    sway = lambda p: 0.1 + 0.75 * (p[1] / H) ** 1.5
    return pickle_(
        w,
        "cypress",
        0.17,
        sway,
        ([(0.05, 8, 1.2)], [(0.05, 5, 3.0)]),
        P,
        N,
        V,
        (5300, 1500),
        lambda ids, lod: scatter(
            rng,
            P[ids],
            N[ids],
            V[ids],
            sway,
            ("cypress0", "cypress1"),
            (1.08, 1.58)[lod],
            (0.52, 0.52)[lod],
            0.13,
            0.09,
            tuck=0.42,
            taper=lambda p: 1.05 - 0.62 * np.clip(p[1] / H, 0, 1) ** 3,
        ),
        (P, np.ones(n)),
        dict(density=1.15, spread=0.75, floor=0.12),
        0.8,
    )


def plane(seed, H, R, bole, lean=(0, 0)):
    """City plane: cut back again and again, so heavy knuckled limbs go up like a candlestick and young shoots carry big leaves."""
    w = Wood(seed)
    rng = w.rng
    k = w.node(np.zeros(3), UP, -1, "trunk")
    top = np.array([lean[0], bole, lean[1]])
    k = w.curve(np.zeros(3), top, UP, UP, k, "trunk", 0.5, 0.012)
    trunk = k
    n0 = 5
    mid = np.array([lean[0], (H + bole) / 2 + 0.35, lean[1]])
    hy = (H - bole) / 2 + 0.1
    for i in range(n0):
        a = i * 2 * np.pi / n0 + rng.normal(0, 0.25)
        r = R * rng.uniform(0.42, 0.62)
        e = np.array([lean[0] + np.cos(a) * r, bole + (H - bole) * rng.uniform(0.34, 0.52), lean[1] + np.sin(a) * r])
        q = trunk - int(rng.integers(0, 2))
        w.curve(w.p[q], e, unit((e - w.p[q]) * [1, 0.55, 1]), UP, q, "limb", 0.45, 0.05)
    hubs = []
    for i in range(64):
        z = 1 - (i + 0.5) / 64 * 1.66
        a = i * 2.399963 + seed
        b = 0.80 + 0.20 * np.sin(a * 2 + z * 3 + seed) + 0.13 * np.sin(a * 3 - z * 5)
        s = np.sqrt(1 - z * z) * rng.uniform(0.5, 1.04) * b
        rng.random() < 0.8 and hubs.append(
            mid + np.array([np.cos(a) * s * R, z * hy * rng.uniform(0.6, 1.06) * (0.9 + 0.15 * b), np.sin(a) * s * R])
        )
    for h in sorted(hubs, key=lambda q: np.linalg.norm(q - top)):
        w.reach(h, "twig", bend=1.0, root=0.35, rise=1.2, lift=0.6, min_far=w.far[trunk] + 0.5, step=0.45, wob=0.05)
    w.thickness(0.23, 0.010, 2.25)
    P, N = [], []
    for h in hubs:
        m = 46
        z = 1 - (np.arange(m) + 0.5) / m * 1.75
        a = np.arange(m) * 2.399963
        d = np.stack([np.sqrt(1 - z * z) * np.cos(a), z, np.sqrt(1 - z * z) * np.sin(a)], 1)
        P.append(h + d * np.array([0.56, 0.44, 0.56]) * R / 3.7 * rng.uniform(0.5, 1.15, (m, 1)) * rng.uniform(0.7, 1.25))
        N.append(d)
    P, N = np.concatenate(P), np.concatenate(N)
    V = unit(N * 0.5 + unit((P - mid) / [R, hy, R]) * 0.7 + rng.normal(0, 0.15, P.shape))
    sway = lambda p: float(np.clip(np.linalg.norm(p - top) / R, 0, 1) ** 1.5 * 0.7) if p[1] > bole else 0.0
    return pickle_(
        w,
        "plane",
        0.23,
        sway,
        ([(0.1, 10, 0.45), (0.045, 6, 0.6), (0.018, 4, 0.8)], [(0.1, 6, 1.1), (0.045, 3, 1.5)]),
        P,
        N,
        V,
        (7600, 2000),
        lambda ids, lod: scatter(rng, P[ids], N[ids], V[ids], sway, ("plane",), (0.74, 1.35)[lod], 1.0, 0.62, 0.42),
        (P, np.full(len(P), 1.0)),
        dict(density=1.35, spread=0.6, floor=0.10),
        0.85,
    )


def holm(seed, H, R, fork, lean=(0, 0), hubs_=30):
    """Holm oak nobody prunes: it forks as high as a man, its head is wider than it is tall, black-green and closed on top, and below it is open: one sees the limbs and the sky between them."""
    w = Wood(seed)
    rng = w.rng
    k = w.node(np.zeros(3), UP, -1, "trunk")
    top = np.array([lean[0] * 0.4, fork, lean[1] * 0.4])
    k = w.curve(np.zeros(3), top, UP, UP, k, "trunk", 0.35, 0.03)
    trunk = k
    hy = (H - fork) * 0.62
    mid = np.array([lean[0], H - hy - 0.15, lean[1]])
    hubs = []
    for i in range(hubs_):
        z = 1 - (i + 0.5) / hubs_ * 1.32
        a = i * 2.399963 + seed
        b = 0.84 + 0.16 * np.sin(a * 2 + seed) + 0.12 * np.sin(a * 3 - z * 4)
        s = np.sqrt(1 - z * z) * rng.uniform(0.62, 1.02) * b
        hubs.append(
            (
                mid + np.array([np.cos(a) * s * R, z * hy * rng.uniform(0.72, 1.0) if z > 0 else z * hy * 0.8, np.sin(a) * s * R]),
                rng.uniform(0.34, 0.62) * R / 2.4,
            )
        )
    for h, _ in sorted(hubs, key=lambda q: np.linalg.norm(q[0] - top)):
        w.reach(h, "twig", bend=1.0, root=0.35, rise=1.1, lift=0.5, min_far=w.far[trunk] * 0.7, step=0.4, wob=0.06)
    w.thickness(0.17, 0.010, 2.25)
    P, N = [], []
    for h, r in hubs:
        m = 52
        z = 1 - (np.arange(m) + 0.5) / m * 1.6
        a = np.arange(m) * 2.399963
        d = np.stack([np.sqrt(1 - z * z) * np.cos(a), z, np.sqrt(1 - z * z) * np.sin(a)], 1)
        P.append(h + d * np.array([1.15, 0.72, 1.15]) * r * rng.uniform(0.55, 1.2, (m, 1)))
        N.append(d)
    P, N = np.concatenate(P), np.concatenate(N)
    V = unit(N * 0.5 + unit((P - mid) / [R, hy, R]) * 0.7 + rng.normal(0, 0.14, P.shape))
    sway = lambda p: float(np.clip(np.linalg.norm(p - top) / R, 0, 1) ** 1.5 * 0.4) if p[1] > fork else 0.0

    def leafs(ids, lod):
        k = (0.62, 0.80)[lod]
        a = scatter(rng, P[ids[::3]], N[ids[::3]], V[ids[::3]], sway, ("holm0",), k * 1.1, 0.5, 0.6, 0.42)
        o = np.setdiff1d(ids, ids[::3])
        b = scatter(rng, P[o], N[o], V[o], sway, ("holm1", "holm2"), k * 0.66, 2.0, 0.6, 0.42)
        for x, y in ((a.P, b.P), (a.N, b.N), (a.U, b.U), (a.C, b.C)):
            x.extend(y)
        for f in b.F:
            a.F.append(f + a.n)
        a.n += b.n
        return a

    return pickle_(
        w,
        "cypress",
        0.17,
        sway,
        ([(0.1, 7, 0.5), (0.035, 4, 0.7), (0.016, 3, 0.9)], [(0.1, 5, 0.9), (0.035, 3, 1.2)]),
        P,
        N,
        V,
        (3600, 1900),
        leafs,
        (P, np.full(len(P), 1.0)),
        dict(density=1.7, spread=0.6, floor=0.07),
        0.7,
    )


def ball(m, c, r, long, n, k, cell, tone, sway):
    """A lemon: an egg with a small nipple, hanging."""
    t = np.linspace(0, np.pi, k + 1)
    a = np.linspace(0, 2 * np.pi, n + 1)
    R = np.sin(t) ** 0.85 * r
    y = np.cos(t) * long * (1 + 0.1 * (np.abs(np.cos(t)) > 0.98))
    P = np.stack([R[:, None] * np.cos(a), np.repeat(y[:, None], n + 1, 1), R[:, None] * np.sin(a)], -1)
    N = unit(P / np.array([r, long, r]))
    x0, y0, x1, y1 = UV[cell]
    U = np.stack(
        [np.broadcast_to(x0 + (x1 - x0) * a / 6.2832, P.shape[:2]), np.broadcast_to((y0 + (y1 - y0) * t / np.pi)[:, None], P.shape[:2])], -1
    )
    i, j = np.meshgrid(np.arange(k), np.arange(n), indexing="ij")
    q = (i * (n + 1) + j).ravel()
    f = np.concatenate([np.stack([q, q + 1, q + n + 1], 1), np.stack([q + 1, q + n + 2, q + n + 1], 1)])
    f = f[np.r_[n : len(q), len(q) : 2 * len(q) - n]] if k > 1 else f
    m.add(P.reshape(-1, 3) + c, N.reshape(-1, 3), U.reshape(-1, 2), np.tile([1, sway, tone, 1.0], (P.size // 3, 1)), f)


def lemon(seed=5, H=2.6, R=1.05):
    w = Wood(seed)
    rng = w.rng
    k = w.node(np.zeros(3), UP, -1, "trunk")
    top = np.array([0.05, 0.85, 0.02])
    k = w.curve(np.zeros(3), top, UP, UP, k, "trunk", 0.2, 0.03)
    mid = np.array([0.05, H - 0.98, 0])
    hy = 0.82
    hubs = []
    for i in range(34):
        z = 1 - (i + 0.5) / 34 * 1.8
        a = i * 2.399963
        s = np.sqrt(1 - z * z) * rng.uniform(0.5, 0.92)
        hubs.append(mid + np.array([np.cos(a) * s * R, z * hy * rng.uniform(0.6, 0.9), np.sin(a) * s * R]))
    for h in sorted(hubs, key=lambda q: np.linalg.norm(q - top)):
        w.reach(h, "twig", bend=0.9, root=0.3, rise=0.8, lift=0.5, min_far=0.75, step=0.2, wob=0.06)
    w.thickness(0.062, 0.005, 2.2)
    P, N = [], []
    for h in hubs:
        m = 44
        z = 1 - (np.arange(m) + 0.5) / m * 1.85
        a = np.arange(m) * 2.399963
        d = np.stack([np.sqrt(1 - z * z) * np.cos(a), z, np.sqrt(1 - z * z) * np.sin(a)], 1)
        P.append(h + d * 0.27 * rng.uniform(0.5, 1.15, (m, 1)))
        N.append(d)
    P, N = np.concatenate(P), np.concatenate(N)
    V = unit(N * 0.45 + unit((P - mid) / [R, hy, R]) * 0.7 + rng.normal(0, 0.15, P.shape))
    sway = lambda p: float(np.clip(np.linalg.norm(p - top) / R, 0, 1) * 0.4)
    fr = np.random.default_rng(8)
    spots = [
        mid + np.array([np.cos(a) * np.sqrt(1 - z * z) * R, z * hy, np.sin(a) * np.sqrt(1 - z * z) * R]) * fr.uniform(0.9, 1.06)
        for a, z in zip(np.arange(38) * 2.4, fr.uniform(-0.8, 0.72, 38))
    ]

    def fruit(lod):
        m = Mesh()
        [
            ball(m, c, 0.031 * q, 0.044 * q, (6, 4)[lod], (5, 3)[lod], "lemon_skin", t, 0.35)
            for c, q, t in zip(spots, np.linspace(0.85, 1.12, 38), np.linspace(0, 1, 38))
        ]
        return m

    return pickle_(
        w,
        "cypress",
        0.062,
        sway,
        ([(0.03, 7, 0.2), (0.012, 4, 0.25), (0.006, 3, 0.3)], [(0.03, 4, 0.5), (0.014, 3, 0.5)]),
        P,
        N,
        V,
        (5000, 1700),
        lambda ids, lod: scatter(rng, P[ids], N[ids], V[ids], sway, ("lemon",), (0.42, 0.62)[lod], 1.0, 0.6, 0.4),
        (P * 2.2, np.full(len(P), 0.8)),
        dict(density=1.1, spread=0.6, floor=0.1),
        0.25,
        fruit,
    )


def oleander(seed, colour, H=2.4, R=1.15):
    """A dozen canes from one foot, bowed outwards by their own flowers."""
    w = Wood(seed)
    rng = w.rng
    root = w.node(np.zeros(3) - UP * 0.05, UP, -1, "trunk")
    P, N, T = [], [], []
    for i in range(24):
        a = i * 2.399963
        q = np.sqrt((i + 0.5) / 24)
        e = np.array([np.cos(a) * q * R * 0.8, (H - 0.5) * (1 - 0.42 * q**2.2) * rng.uniform(0.86, 1.02), np.sin(a) * q * R * 0.8])
        k = w.curve(
            np.array([np.cos(a), 0, np.sin(a)]) * 0.13 * q - UP * 0.05,
            e,
            UP + np.array([np.cos(a), 0, np.sin(a)]) * q * 0.5,
            UP + np.array([np.cos(a), 0, np.sin(a)]) * q * 0.8,
            root,
            "limb",
            0.3,
            0.035,
        )
        for j in range(30):
            h = rng.random() ** 0.75
            c = np.array([e[0], 0, e[2]]) * (0.72 + 0.33 * np.sin(min(1, h * 1.25) * 1.57)) + UP * (0.16 + (e[1] - 0.16) * h)
            d = unit(np.array([np.cos(a) * q, 0.5, np.sin(a) * q]) + rng.normal(0, 0.55, 3))
            P.append(c + d * rng.uniform(0.05, 0.22))
            N.append(d)
            T.append(h > 0.62 and rng.random() < 0.5)
    w.thickness(0.05, 0.009, 2.2)
    w.r = np.clip(w.r, 0.009, 0.02)
    P, N, T = np.array(P), np.array(N), np.array(T)
    mid = np.array([0, H * 0.4, 0])
    V = unit(N * 0.4 + unit((P - mid) / [R, H * 0.55, R]) * 0.8 + rng.normal(0, 0.12, P.shape))
    sway = lambda p: float(np.clip(p[1] / H, 0, 1) ** 1.5 * 0.7)
    x0, y0, x1, y1 = UV[colour]
    UV["olean_leaf"] = (x0, y0 + (y1 - y0) * 0.40, x1, y1)

    def leafs(ids, lod):
        k = (0.72, 1.05)[lod]
        m = Mesh()
        it = []
        for i in ids:
            f = T[i]
            grow = unit(N[i] * 0.45 + UP * 0.75 + rng.normal(0, 0.2, 3))
            s = k * rng.uniform(0.8, 1.15) * (0.8 if f else 0.72)
            it.append(
                (
                    P[i] - grow * s * 0.45,
                    side(grow, rng),
                    grow,
                    s * (0.5 if f else 0.8),
                    s,
                    colour if f else "olean_leaf",
                    V[i],
                    rng.random(),
                    sway(P[i]),
                    rng.random() < 0.5,
                )
            )
        cards(m, it, UV)
        return m

    return pickle_(
        w,
        "cypress",
        0.02,
        sway,
        ([(0.006, 4, 0.5)], [(0.006, 3, 1.2)]),
        P,
        N,
        V,
        (2400, 760),
        leafs,
        (P * 2.2, np.full(len(P), 1.0)),
        dict(density=1.2, spread=0.6, floor=0.1),
        0.0,
    )


KINDS = {
    "pine_a": lambda: pine(
        11, 15.4, 5.3, 3.3, 7.6, 0.30, 3, lean=(-0.8, 0.3), pads=52, hang=9, tufts=4600, off=(0.3, 0), pad=(1.05, 1.5)
    ),  # old and wide
    "pine_b": lambda: pine(
        27, 14.0, 4.6, 3.7, 6.4, 0.27, 2, lean=(1.5, -0.6), pads=46, hang=8, tufts=4400, off=(0.7, -0.3), bend=1.6, squash=0.88, sag=0.5
    ),  # crooked, two limbs
    "pine_c": lambda: pine(
        43, 13.2, 3.9, 4.3, 7.0, 0.215, 4, lean=(0.25, 0.2), pads=48, hang=6, tufts=4400, pad=(0.95, 1.4), sag=0.0
    ),  # young, still round
    "cypress_a": lambda: cypress(3, 13.4, 0.95, (0.25, 0.1)),
    "cypress_b": lambda: cypress(8, 10.8, 0.80, (-0.35, 0.2), 0.28),
    "tree_plane_a": lambda: plane(4, 11.2, 4.0, 3.5),
    "tree_plane_b": lambda: plane(9, 9.6, 3.5, 3.0, (0.3, -0.2)),
    "holm_a": lambda: holm(5, 5.6, 2.9, 1.7, (0.3, 0.1), 34),
    "holm_b": lambda: holm(12, 4.6, 2.5, 1.3, (-0.4, 0.25), 28),
    "lemon_a": lambda: lemon(),
    "oleander_a": lambda: oleander(6, "pink"),
    "oleander_b": lambda: oleander(14, "white", 2.3, 1.05),
}
if __name__ == "__main__":
    out = {}
    only = sys.argv[2:]
    for name, f in KINDS.items():
        if only and name not in only:
            continue
        print(name)
        for lod, (b, l) in f().items():
            for kind, a in (("bark", b), ("leaf", l)):
                for k, v in a.items():
                    out[f"{name}/{lod}/{kind}/{k}"] = v
    np.savez(sys.argv[1], **out)
