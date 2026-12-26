"""The parapets of the Colosseum: blocks of travertine carved one by one, because the eye passes two metres from them and they fill a third of the picture.

A flat box with a texture is plastic at that distance. Here every block is a small relief: it stands a little in or out of the wall, its edges are eaten,
something has broken a corner of it, and rain and exhaust have written on it for a century. The light is baked fine enough (four centimetres) to find all that."""

import numpy as np
from .mesh import LENT, UP, v3, unit

STONE = np.array((0.640, 0.615, 0.560))  # travertine by a road is grey with a little cream left (sRGB)
SOOT, MOSS, EARTH, FRESH = (
    np.array((0.150, 0.142, 0.130)),
    np.array((0.215, 0.225, 0.120)),
    np.array((0.250, 0.212, 0.160)),
    np.array((0.735, 0.700, 0.625)),
)
FINE, DEEP = 26, 0.011  # texels in a metre of wall; how far down the mortar is
EDGE = 0.013  # how far from a joint a block begins to turn. Three centimetres of it, and a headlight that skims the wall drew a white bar at every joint


def hashed(i, j, seed):
    q = np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
    return q - np.floor(q)


def noise(x, y, seed=0):
    """Smooth noise from -1 to 1, one wave in a unit."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    i, j = np.floor(x), np.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    a, b, c, d = (hashed(i + p, j + q, seed) for p, q in ((0, 0), (1, 0), (0, 1), (1, 1)))
    return ((a * (1 - f) + b * f) * (1 - g) + (c * (1 - f) + d * f) * g) * 2 - 1


def many(x, y, seed, n=3):
    return sum(noise(x * 2**k, y * 2**k, seed + 13 * k) * 0.55**k for k in range(n)) / 1.6


step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
mix = lambda a, b, k: a + (b - a) * np.asarray(k)[..., None]


def eased(pts, reach=2.4):
    """Where the plan turns on a point, whoever lays stone turns in a few strides: at a sharp corner the coping and the blocks under it went two different ways."""
    p = np.asarray(pts, float)
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = a - b, c - b
        k, l = np.linalg.norm(u), np.linalg.norm(v)
        if (u / k) @ (v / l) < -np.cos(np.radians(20)):
            out.append(b)
            continue
        r = min(reach, k * 0.45, l * 0.45)
        A, C = b + u / k * r, b + v / l * r
        out += [(1 - t) ** 2 * A + 2 * t * (1 - t) * b + t * t * C for t in np.linspace(0, 1, 9)]
    return np.array([*out, p[-1]])


class Line:
    """The middle of a wall that bends, by metres: where it is, which way it looks, how high the ground is under it. `level`: over how many metres its top forgets the hollows of the ground."""

    def __init__(s, S, pts, level=2.0):
        p = eased(pts)
        d = np.linalg.norm(np.diff(p, axis=0), axis=1)
        s.s = np.r_[0, np.cumsum(d)]
        s.length = s.s[-1]
        s.p = p
        n = max(2, int(s.length / 0.25))
        s.t = np.linspace(0, s.length, n + 1)
        q = s.at(s.t)
        g = np.gradient(q, axis=0)
        g /= np.linalg.norm(g, axis=1)[:, None]
        w = np.ones(9) / 9
        smooth = lambda a: np.convolve(np.pad(a, 4, mode="edge"), w, "valid")
        g = np.stack([smooth(g[:, k]) for k in (0, 1)], 1)
        g /= np.linalg.norm(g, axis=1)[:, None]
        s.g = g
        m = 2 * int(level / 0.5) + 1
        calm = lambda a: np.convolve(np.pad(a, m // 2, mode="reflect", reflect_type="odd"), np.ones(m) / m, "valid")
        s.y = calm(calm(np.array([float(S.plan.y(*v)) for v in q])))  # nobody lays a coping that follows every hollow of the ground

    def at(s, u):
        return np.stack([np.interp(u, s.s, s.p[:, k]) for k in (0, 1)], -1)

    def place(s, u, h, out):
        """Along, up from the ground, away from the middle (to the right of who walks it)."""
        u = np.asarray(u, float)
        c = s.at(u)
        g = np.stack([np.interp(u, s.t, s.g[:, k]) for k in (0, 1)], -1)
        y = np.interp(u, s.t, s.y)
        return np.stack([c[..., 0] - g[..., 1] * out, y + h, c[..., 1] + g[..., 0] * out], -1)


def shade(P):
    """Normals of a sheet of points, and its triangles."""
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    n /= np.maximum(1e-9, np.linalg.norm(n, axis=-1))[..., None]
    a, b = P.shape[:2]
    i, j = (k.ravel() for k in np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij"))
    k = i * b + j
    return n, np.concatenate([np.stack([k, k + 1, k + b + 1], 1), np.stack([k, k + b + 1, k + b], 1)])


def sheet(bag, ch, P, want, uv, tint, mask, L, chart):
    """`want`: roughly which way it looks."""
    n, F = shade(P)
    V = P.reshape(-1, 3)
    f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    W = np.broadcast_to(want, P.shape).reshape(-1, 3)
    if (f * W[F[:, 0]]).sum() < 0:
        F = F[:, ::-1]
    N = n.reshape(-1, 3)
    N = N * np.where((N * W).sum(1) < 0, -1, 1)[:, None]
    # a headlight skims this wall, and the worn edge of every block looked straight at it: a white bar at each joint, ruled from coping to ground. What turns along the wall turns a quarter of the way
    t = np.cross(UP, W)
    t /= np.maximum(1e-9, np.linalg.norm(t, axis=1))[:, None]
    N = N - 0.75 * (N * t).sum(1)[:, None] * t
    N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]
    bag.add(ch, "ashlar", V, N, F, uv.reshape(-1, 2), np.clip(tint, 0, 1).reshape(-1, 4), mask.reshape(-1, 4), L.reshape(-1, 2), chart)


def ticks(a, b, cell, edge):
    """Lines of a net: two close to each border, where the stone is broken, and the others as far apart as `cell`."""
    if cell > 0.2:
        return np.array([a, a + edge, b - edge, b])
    n = max(2, round((b - a - 2 * edge) / cell))
    return np.r_[a, a + edge * 0.4, np.linspace(a + edge, b - edge, n + 1), b - edge * 0.4, b]


def relief(U, V, a, b, c, d, rng, seed, rough=1.0):
    """How far the face of a block (a..b along, c..d up) stands out at each point of it, and how much of it is fresh fracture. Metres."""
    e = np.minimum(np.minimum(U - a, b - U), np.minimum(V - c, d - V))
    worn = 0.008 + 0.005 * many(U * 9, V * 9, seed)
    z = -DEEP * (1 - np.clip(e / np.maximum(worn, 0.004), 0, 1)) ** 2
    z = (
        z
        + rough * (0.0030 * many(U * 5, V * 7, seed + 3) + 0.0016 * many(U * 13, V * 22, seed + 5))
        + rng.uniform(-0.003, 0.004)
        + (U - (a + b) / 2) * rng.normal(0, 0.004)
        + (V - (c + d) / 2) * rng.normal(0, 0.006)
    )
    new = np.zeros_like(z)
    for _ in range(int(rng.integers(1, 4))):  # what prams, mirrors and scooters have taken: always from an edge, more often from the top
        side = rng.random()
        x, y = (rng.uniform(a, b), d if side < 0.55 else c) if side < 0.75 else (rng.choice([a, b]), rng.uniform(c, d))
        r = np.array([rng.uniform(0.03, 0.085), rng.uniform(0.02, 0.055)])
        q = np.hypot((U - x) / r[0], (V - y) / r[1]) + 0.28 * many(U * 21, V * 21, seed + 7)
        k = np.clip(1.15 - q, 0, 1)
        z -= k * rng.uniform(0.010, 0.024)
        new = np.maximum(new, np.clip(k * 2.4, 0, 1) * rng.uniform(0.2, 1))
    return np.maximum(z, -DEEP - 0.010), new, e


def stained(u, h, H, seed, tone, new, e):
    """Colour of the stone where rain, exhaust and earth have been. `u` runs along the whole wall: they do not know where a block ends."""
    c = np.broadcast_to(STONE * tone, (*np.shape(u), 3))
    c = mix(c, FRESH * tone, new * 0.55)
    under = H - h
    # black hangs from the coping in tongues: a few long ones, many short ones, and clean stone between them
    tongue = 0.5 + 0.5 * many(u * 3.1, h * 0.22, seed + 31)
    thin = 0.5 + 0.5 * many(u * 11, h * 0.5, seed + 37)
    long = 0.05 + 0.30 * np.clip(tongue, 0, 1) ** 1.6 + 0.12 * thin
    soot = np.clip(1 - under / np.maximum(long, 0.03), 0, 1) ** 0.7 * (0.45 + 0.55 * thin)
    soot = np.maximum(soot, 0.75 * np.clip(1 - under / 0.035, 0, 1))
    c = mix(c, SOOT, 0.86 * soot)
    high = 0.07 + 0.11 * (0.5 + 0.5 * many(u * 1.7, 3.3, seed + 41)) + 0.05 * many(u * 7, h * 7, seed + 43)
    foot = np.clip(1 - h / np.maximum(high, 0.03), 0, 1) ** 0.6
    green = step(-0.15, 0.35, many(u * 0.9, 7.7, seed + 47) + 0.3 * many(u * 6, h * 9, seed + 53))
    c = mix(c, EARTH * (1 - green[..., None]) + MOSS * green[..., None], 0.80 * foot)
    c = c * (1 + 0.10 * many(u * 2.3, h * 3.1, seed + 59) + 0.06 * many(u * 9, h * 26, seed + 61))[..., None]
    return c * (1 - 0.62 * np.clip(1 - e / 0.011, 0, 1) * (1 - new * 0.6))[..., None]  # a joint is a place where no light goes


def cuts(a, b, lo, hi, rng):
    q = [a]
    while (left := b - q[-1]) > hi:
        q.append(q[-1] + (rng.uniform(lo, min(hi, left - lo)) if left > 2 * lo else left / 2))
    return list(zip(q, [*q[1:], b]))


def carved(at, seed, H):
    """Chunk for what is cut in the stone: a piece of wall as long as two buses, that a computer draws only when its near end is within thirty-five metres (`farbrail`, see level.ts). From farther away two centimetres of relief are nothing, and the plain wall behind has the same colours."""
    return f"farbrail{int(at // (24 if H > 0.6 else 80))}_{int(seed)}"


def face(S, l, side, half, H, u0, u1, rows, rng, seed, fine, cell=0.13):
    """One side of the wall between two metres of it. Behind the joints there is mortar, and a phone draws only that, as a wall."""
    bag = S.bag
    m = float((u0 + u1) / 2)
    ch = S.chunk([l.at(m)], 40)
    own = side * half
    out = l.place(m, 0, side) - l.place(m, 0, 0)
    dens = FINE if fine else 8
    cell = cell if fine else 0.30
    c = bag.atlas.chart(u1 - u0, H, dens)
    X = np.linspace(u0, u1, max(2, round((u1 - u0) / 1.5) + 1))
    Y = np.array([-0.4, 0, H * 0.5, H - 0.2, H])
    U, V = np.meshgrid(X, Y)
    back = stained(U, V, H, seed, 0.88, np.zeros_like(U), np.full_like(U, 1.0))
    sheet(
        bag,
        ch,
        l.place(U, V, own - side * DEEP),
        out,
        np.stack([U, V], -1),
        np.concatenate([back, np.full((*U.shape, 1), 0.2)], -1),
        np.zeros((*U.shape, 4)),
        np.stack([U - u0, np.maximum(V, 0)], -1),
        c + LENT,
    )
    for j, (c0, c1) in enumerate(rows):
        for a, b in cuts(u0, u1, 0.60, 1.20, rng):
            g = rng.uniform(0.0025, 0.006, 4)
            a, b, lo, hi = a + g[0], b - g[1], c0 + (g[2] if j else 0), c1 - g[3] * (c1 < H)
            k = int(rng.integers(1 << 14))
            tone = float(np.clip(rng.normal(1, 0.075), 0.84, 1.15)) * np.array([1, rng.uniform(0.985, 1.01), rng.uniform(0.94, 1.03)])
            xs, ys = ticks(a, b, cell, EDGE), ticks(lo, hi, cell * 0.8, EDGE)
            ys = np.r_[-0.35, ys] if j == 0 else ys
            U, V = np.meshgrid(xs, ys)
            z, new, e = relief(U, V, a, b, lo - (0.2 if j == 0 else 0), hi + (0.03 if c1 >= H else 0), rng, k)
            col = stained(U, V, H, seed, tone, new, e)
            d = rng.uniform(0, 1.6, 2)
            up = H - V
            mask = np.stack(
                [
                    0.55 * np.clip(1 - up / 0.45, 0, 1),
                    0.5 * np.clip(1 - V / 0.2, 0, 1),
                    0.5 * np.clip(1 - up / 0.2, 0, 1),
                    np.zeros_like(U),
                ],
                -1,
            )
            sheet(
                bag,
                carved(m, (seed + 1) // 7, H),
                l.place(U, V, own + side * z),
                out,
                np.stack([U + d[0], V + d[1]], -1),
                np.concatenate([col, np.full((*U.shape, 1), 0.2)], -1),
                mask,
                np.stack([U - u0, np.maximum(V, 0)], -1),
                c,
            )
    return c


def coping(S, l, half, H, u0, u1, high, over, rng, seed, broken=(), cell=0.095):
    """Slabs a metre long that stick out by four centimetres. Seats of trousers have polished the top, everything else has bitten the edge."""
    bag = S.bag
    w = half + over
    r = 0.009  # sawn stone keeps its edge: rounder than this it is soap
    ch = S.chunk([l.at((u0 + u1) / 2)], 40)
    lay = lambda x, y, z: l.place(x, H + y, z)
    # round the slab from under one side to under the other: how far out, how high, and how much of it is an edge
    turn = np.array(
        [
            (half - 0.012, 0, 0),
            (w - 0.012, 0, 0.6),
            (w, 0.010, 1),
            (w, high - r, 0.8),
            (w - r * 0.32, high - r * 0.32, 1),
            (w - r * 1.3, high, 0.7),
        ]
    )
    turn = np.vstack([turn, (0, high + 0.003, 0), (turn * [-1, 1, 1])[::-1]])
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(turn[:, :2], axis=0).T))]
    c = bag.atlas.chart(u1 - u0, run[-1], FINE)
    X = np.array([u0, (u0 + u1) / 2, u1])
    box = np.array(
        [
            (half, 0.0),
            (w - 0.02, 0.012),
            (w - 0.02, high - 0.02),
            (0, high - 0.016),
            (-w + 0.02, high - 0.02),
            (-w + 0.02, 0.012),
            (-half, 0),
        ]
    )
    R = np.interp(np.linspace(0, 1, 7), np.linspace(0, 1, len(run)), run)
    U, K = np.meshgrid(X, np.arange(7))
    P = lay(U, box[K, 1], box[K, 0])
    mid = lay(U, high * 0.4, 0 * U)
    sheet(
        bag,
        ch,
        P,
        P - mid,
        np.stack([U, R[K]], -1),
        np.concatenate([np.broadcast_to(STONE * 0.78, (*U.shape, 3)), np.full((*U.shape, 1), 0.2)], -1),
        np.zeros((*U.shape, 4)),
        np.stack([U - u0, R[K]], -1),
        c + LENT,
    )
    for a, b in cuts(u0, u1, 0.72, 1.18, rng):
        k = int(rng.integers(1 << 14))
        g = rng.uniform(0.002, 0.006, 2)
        a, b = a + g[0], b - g[1]
        tone = float(np.clip(rng.normal(1.03, 0.06), 0.88, 1.16)) * np.array([1, rng.uniform(0.985, 1.01), rng.uniform(0.95, 1.02)])
        xs = ticks(a, b, cell, 0.012)
        n = len(turn)
        U, K = np.meshgrid(xs, np.arange(n))
        O, Y, E = (turn[K, i] for i in range(3))
        side = np.sign(O)
        R = run[K]
        far = np.minimum(U - a, b - U)
        end = (1 - np.clip(far / 0.007, 0, 1)) ** 2 * 0.006
        bite = E * (0.0035 + 0.0050 * np.clip(many(U * 8, side * 3 + Y * 9, k), -0.6, 1) + 0.0035 * many(U * 23, side * 5, k + 3))
        new = np.zeros_like(U)
        for _ in range(int(rng.integers(1, 4))):
            x, s_ = rng.uniform(a, b), rng.choice([-1, 1])
            q = np.hypot((U - x) / rng.uniform(0.03, 0.08), (Y - high * rng.choice([0, 1])) / rng.uniform(0.03, 0.06)) + 0.3 * many(
                U * 19, Y * 19, k + 9
            )
            v = np.clip(1.1 - q, 0, 1) * (side == s_) * (E > 0.1)
            bite = bite + v * rng.uniform(0.012, 0.028)
            new = np.maximum(new, np.clip(v * 2, 0, 1) * 0.7)
        for x, s_ in broken:  # a whole corner is gone: a lorry, one night, and nobody ever came
            if a <= x <= b:
                x = a if x - a < b - x else b
                q = np.hypot((U - x) / 0.23, np.clip(w - np.abs(O), 0, 1) / 0.13) + 0.22 * many(U * 11, O * 11 + Y * 13, k + 5)
                v = step(1.05, 0.55, q) * (side == s_) * (E + (np.abs(O) > w * 0.5) > 0.1)
                bite = bite + v * 0.075
                new = np.maximum(new, v)
        # bites go towards the heart of the slab, wherever it is from there
        cy = high * 0.5
        dx, dy = -side, np.sign(cy - Y) * 0.75
        y = Y + dy * (bite + end) + 0.0022 * many(U * 4, O * 5, k + 11) + rng.normal(0, 0.0016)
        o = O + dx * bite * np.where(np.abs(O) > 0.05, 1, 0)
        P = lay(U, y, o)
        top = step(0.6, 1, Y / high) * (E < 0.9)
        col = np.broadcast_to(STONE * tone, (*U.shape, 3))
        col = mix(col, FRESH, new * 0.6)
        lichen = step(0.22, 0.5, many(U * 5 + 3, O * 7, seed + 71) + 0.35 * many(U * 17, O * 17, seed + 73)) * top
        col = mix(col, np.array((0.33, 0.32, 0.25)), 0.55 * lichen)
        lip = np.clip(1 - Y / (high * 0.55), 0, 1) * (np.abs(O) > half) * (0.55 + 0.45 * many(U * 6, side, seed + 79))
        col = mix(col, SOOT, 0.72 * lip)
        col = (
            col
            * (
                1 + 0.13 * many(U * 2.1, O * 3, seed + 83) + 0.10 * many(U * 7, O * 31, seed + 89) + 0.07 * many(U * 1.1, O * 17, seed + 97)
            )[..., None]
            * (1 - 0.6 * (1 - np.clip(far / 0.010, 0, 1)))[..., None]
        )
        d = rng.uniform(0, 1.6, 2)
        mask = np.stack([0.45 * lip, 0 * U, 0.35 * lip, 0 * U], -1)
        sheet(
            bag,
            carved((u0 + u1) / 2, (seed + 1) // 7, H),
            P,
            P - lay(U, cy, 0 * U),
            np.stack([U + d[0], R + d[1]], -1) * 1.6,
            np.concatenate([col, np.full((*U.shape, 1), 0.2)], -1),
            mask,
            np.stack([U - u0, R], -1),
            c,
        )


def post(S, q, N, H, y, seed):
    """Where two parapets of different thickness meet there is a pillar: three blocks and a lid."""
    rng = np.random.default_rng(3100 + seed)
    bag = S.bag
    ch = S.chunk([q], 40)
    w = 0.30
    N = unit(N)
    U_ = np.cross(UP, N)
    O = v3(q[0], y, q[1])
    for m, (u_, n_) in enumerate(((U_, N), (N, -U_), (-U_, -N), (-N, U_))):
        c = bag.atlas.chart(2 * w, H, FINE)
        for j, (lo, hi) in enumerate(((0, H * 0.5), (H * 0.5, H))):
            k = int(rng.integers(1 << 14))
            tone = float(np.clip(rng.normal(1, 0.06), 0.86, 1.12))
            xs, ys = ticks(-w, w, 0.10, EDGE), ticks(lo + 0.003 * j, hi - 0.003 * (1 - j), 0.09, EDGE)
            ys = ys if j else np.r_[-0.35, ys]
            U, V = np.meshgrid(xs, ys)
            z, new, e = relief(U, V, -w, w, lo - 0.2 * (1 - j), hi, rng, k)
            P = O + U[..., None] * u_ + V[..., None] * UP + (w + z)[..., None] * n_
            col = stained(
                U + 9 * m + q[0], V, H, seed, tone, new, np.minimum(e + 0.006, np.minimum(V - lo, hi - V) + 1.0 * (1 - j) * (V < 0.05))
            )
            sheet(
                bag,
                carved(0, 100 + seed, H),
                P,
                n_,
                np.stack([U + rng.uniform(0, 1.6), V + rng.uniform(0, 1.6)], -1),
                np.concatenate([col, np.full((*U.shape, 1), 0.2)], -1),
                np.zeros((*U.shape, 4)),
                np.stack([U + w, np.maximum(V, 0)], -1),
                c,
            )
    bag.box(
        ch,
        "ashlar",
        O + UP * (H / 2 - 0.17),
        U_,
        UP,
        N,
        (2 * w - 0.04, H + 0.34, 2 * w - 0.04),
        bevel=0,
        tint=(*(STONE * 0.85), 0.2),
        mask=(0, 0.3, 0, 0),
        dens=4,
        faces="lrfb",
    )  # the same pillar, plain: for a phone, and for whoever is far away
    bag.box(
        ch,
        "ashlar",
        O + UP * (H + 0.07),
        U_,
        UP,
        N,
        (0.70, 0.15, 0.70),
        bevel=0.022,
        tint=(*(STONE * 1.02), 0.2),
        mask=(0.3, 0, 0.3, 0),
        dens=FINE,
        faces="ulrfbd",
        uv0=tuple(rng.uniform(0, 1.6, 2)),
    )


def build(S, w, seed):
    """A wall of the plan with the style `travertine`, on both sides, with its lid. The low bench round the meadow is the same thing with one course."""
    pts = np.array(w["pts"], float)
    H = w["h"]
    low = H < 0.6
    l = Line(S, pts, 9.0 if low else 2.0)
    rng = np.random.default_rng(3000 + seed)
    half = w["thick"] / 2
    rows = [(0, H)] if low else [(0, H * 0.53), (H * 0.53, H)]
    n = max(1, round(l.length / 9))
    breaks = np.linspace(0, l.length, n + 1)
    before = S.bag.triangles()
    roads = list(S.plan.roads.values())
    c = min((r.at(r.project(l.at(l.length / 2)[None])[0][0])[0] for r in roads), key=lambda q: np.linalg.norm(q - l.at(l.length / 2)))
    road = 1 if (l.place(l.length / 2, 0, 1) - l.place(l.length / 2, 0, 0))[[0, 2]] @ (c - l.at(l.length / 2)) > 0 else -1
    lost = [] if low else [(x, road) for x in (l.length * 0.31 + 1.7, l.length * 0.74 + 0.6)]
    made = {1: [], -1: []}
    hush = bool(w.get("id"))  # by the terrace one goes slowly, stops and sits down; down the ramps the wall goes by
    for a, b in zip(breaks, breaks[1:]):
        if not S.near(l.at((a + b) / 2), 8):
            continue
        for side in (1, -1):
            made[side].append(
                (a, b, face(S, l, side, half, H, a, b, rows, rng, seed * 7 + side, side == road and not low, 0.13 if hush else 0.19))
            )
        coping(S, l, half, H, a, b, 0.12 if not low else 0.10, 0.04, rng, seed * 7, lost, 0.3 if low else 0.12 if hush else 0.22)
    if w.get("id"):  # who hangs something on this wall asks where its light is, on the side of the road
        for a, b, ch in made[road]:
            p, q = l.place(a, 0, road * half), l.place(b, 0, road * half)
            flat = lambda v: v * [1, 0, 1]
            d = unit(flat(q - p))
            N = unit(flat(l.place((a + b) / 2, 0, road) - l.place((a + b) / 2, 0, 0)))
            S.faces.setdefault(w["id"], []).append(
                dict(
                    o=[float(v) for v in flat(p)],
                    u=[float(v) for v in d],
                    n=[float(v) for v in N],
                    width=float(b - a),
                    height=float(H - 0.5),
                    ground=float(p[1] + 0.5),
                    slope=float((q[1] - p[1]) / (b - a)),
                    chart=ch,
                )
            )
    if not low:
        for q in (pts[0], pts[-1]) if w.get("id") else (pts[0] if np.hypot(*pts[0]) < np.hypot(*pts[-1]) else pts[-1],):
            if S.near(q, 2):
                i = 0 if np.allclose(q, pts[0]) else -1
                g = l.g[i]
                post(S, q, v3(-g[1], 0, g[0]) * road, H + (0.03 if w.get("id") else 0.0), float(l.y[i]), seed + i)
    print(f"   parapet {w.get('id', '')}: {l.length:.0f} m, {S.bag.triangles() - before} triangles")
