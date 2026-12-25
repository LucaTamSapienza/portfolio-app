"""Folds put in by hand over the simulated ones. A jersey simulated at 8 mm wrinkles 2 or 3 mm deep, which is true of a
T-shirt and invisible from the saddle: the cloth people see on a rider is a heavy knit with a few folds a finger thick. Those
few are the ones a sculptor would lay: drags out of the armpit, rolls stacked in the bend of the elbow, a sleeve slumped on
the cuff. Every one has its own path, height and end, and the two arms are dealt different hands."""
import math
import numpy as np


DEEP, BROAD = 1.25, 1.2


def ridge(x, n, line, high, wide, lean=0.0, down=(0, 0, -1)):
    """One fold along a polyline: a rounded back, a shallow ditch on both sides, ends that die out. `lean` rolls it over."""
    high, wide = high * DEEP, wide * BROAD
    d2 = ((x[:, None] - line[None]) ** 2).sum(2)
    k = d2.argmin(1)
    d, t = np.sqrt(d2[np.arange(len(x)), k]), k / (len(line) - 1)
    along = np.clip(np.minimum(t, 1 - t) / .30, 0, 1)
    along = along * along * (3 - 2 * along)
    w = wide * (.65 + .35 * along)
    top = np.exp(-(d / w) ** 1.7)
    ditch = np.exp(-((d - 2.1 * w) / (.8 * w)) ** 2)
    h = high * along * (top - .26 * ditch)
    near = d < 5 * w
    return np.where(near, h, 0)[:, None] * n + np.where(near, high * along * top * lean, 0)[:, None] * np.asarray(down, float)


def sleeve(low, rr, elbow, last, joints, seed):
    """Paths on one sleeve, as (ring, column) curves. Column 0 is the inside of the arm."""
    rng = np.random.default_rng(seed)
    M = len(rr[0])
    G = np.array([low[r] for r in rr])
    mid = G.mean(1)
    sh, el, wr = joints
    into = (sh + wr) / 2 - el
    bend = int(np.argmax((G[elbow] - mid[elbow]) @ (into / np.linalg.norm(into))))
    pit = int(np.argmax((G[7] - mid[7]) @ np.array([-np.sign(el[0]) * .8, .15, -.6])))
    back = 1 if (np.roll(G[elbow - 8], -bend, 0)[M // 4] - mid[elbow - 8])[1] > 0 else -1     # which way round is the side the camera sees
    out = []

    def path(pts, high, wide, lean=0.2):
        p = np.array(pts, float)
        s = np.linspace(0, len(p) - 1, 48)
        i = np.interp(s, range(len(p)), p[:, 0]); j = np.interp(s, range(len(p)), p[:, 1])
        for _ in range(8):
            i[1:-1] = (i[:-2] + 2 * i[1:-1] + i[2:]) / 4; j[1:-1] = (j[:-2] + 2 * j[1:-1] + j[2:]) / 4
        i = np.clip(i, 0, len(rr) - 1.001); a, f = i.astype(int), (i % 1)[:, None]
        g = j % M; b, e = g.astype(int), (g % 1)[:, None]
        at = lambda r: G[r, b] * (1 - e) + G[r, (b + 1) % M] * e
        out.append((at(a) * (1 - f) + at(a + 1) * f, high, wide, lean))

    jit = lambda s: rng.normal(0, s)
    seen = int(np.argmax((G[elbow - 9] - mid[elbow - 9])[:, 1]))          # the line that faces whoever follows
    span = ((seen - pit + M // 2) % M) - M // 2                             # from the armpit to that line, the short way round
    # drags: the weight of the arm hangs from the armpit, and the cloth points at it. They cross the side the camera sees
    # and die towards the outside, steeper and steeper: the first almost level, the last down to the elbow.
    for q in range(4):
        r0 = 4.5 + q * 2.6 + jit(.6); drop = 3.5 + q * 3.6 + jit(1.1); far = rng.uniform(1.15, 1.95)
        path([(r0, pit + span * .1), (r0 + drop * .30, pit + span * .55), (r0 + drop * .75, pit + span * far * .8), (r0 + drop, pit + span * far)], rng.uniform(.0065, .0105), rng.uniform(.0085, .0115), .25)
    # and one or two from the point of the shoulder, long and shallow, that the wind smooths and the arm brings back
    for q in range(2):
        a = seen + np.sign(span) * (9 + 8 * q + jit(2)); path([(9 + 3 * q + jit(1), a), (elbow - 12 + jit(1), a - np.sign(span) * (3 + jit(1))), (elbow - 4 - 2 * q, a - np.sign(span) * (9 + jit(2)))], rng.uniform(.0045, .0065), rng.uniform(.0100, .0125), .1)
    # the sleeve slides down and sits on the elbow: short rolls right above its point, seen square from behind
    r = elbow - 2.4
    for q in range(2):
        a = seen + jit(5); half = rng.uniform(9, 17); tilt = rng.uniform(-2.2, 2.2)
        path([(r - 1.5 + tilt, a - half), (r + jit(.4), a), (r - 1.2 - tilt, a + half)], rng.uniform(.0050, .0080), rng.uniform(.0085, .0105), .45)
        r -= rng.uniform(3.4, 4.4)
    # rolls stacked above the bend, deep inside, dying before the point of the elbow; no two reach as far
    r = elbow - 1.5
    for q in range(5):
        far, near = rng.uniform(13, 23), rng.uniform(8, 16)
        path([(r - 2.4 + jit(.8), bend - back * near), (r + 1 + jit(.4), bend), (r - 1.2 - q * .7 + jit(1), bend + back * far * .55), (r - 4 - q * 1.1 + jit(1.4), bend + back * far)], rng.uniform(.0065, .0115) * (1 - .09 * q), rng.uniform(.0080, .0115), .35)
        r -= rng.uniform(2.3, 3.5)
    r = elbow + 2
    for q in range(4):
        far, near = rng.uniform(10, 20), rng.uniform(9, 17)
        path([(r + 2 + jit(.8), bend - back * near), (r + jit(.4), bend), (r + 2 + q * .5 + jit(1), bend + back * far)], rng.uniform(.005, .009), rng.uniform(.0075, .0105), .2)
        r += rng.uniform(2.2, 3.2)
    # slumped on the cuff
    r = last - 1.4
    for q in range(5):
        a, half = rng.uniform(0, M), rng.uniform(11, 22)
        path([(r + jit(.8), a - half), (r - rng.uniform(.4, 1.6), a), (r + jit(1.1), a + half)], rng.uniform(.004, .0075), rng.uniform(.007, .0095), .1)
        r -= rng.uniform(1.6, 2.6)
    print('ARM', 'pit', pit, 'seen', seen, 'bend', bend, 'elbow', elbow, 'of', len(rr))
    return out


def trunk(cast, z0, seed):
    """Back of the shirt. `cast(x, z)` gives the point of the cloth seen from behind there."""
    rng = np.random.default_rng(seed)
    out = []

    def path(pts, high, wide, lean=.2):
        p = np.array(pts, float); s = np.linspace(0, len(p) - 1, 60)
        X, Z = np.interp(s, range(len(p)), p[:, 0]), np.interp(s, range(len(p)), p[:, 1])
        for _ in range(10):
            X[1:-1] = (X[:-2] + 2 * X[1:-1] + X[2:]) / 4; Z[1:-1] = (Z[:-2] + 2 * Z[1:-1] + Z[2:]) / 4
        q = [cast(a, b) for a, b in zip(X, Z)]
        q = [v for v in q if v is not None]
        if len(q) > 12:
            out.append((np.array(q), high, wide, lean))
    # what blouses over the band: sagging rolls from the hips towards the middle, none of them all the way across
    for sg, zz, reach, h in ((-1, .020, .15, .010), (1, .030, .10, .009), (1, .058, .17, .008), (-1, .052, .09, .008), (-1, .086, .13, .006), (1, .094, .08, .006)):
        a = sg * .175
        path([(a, z0 + zz + .022), (a - sg * reach * .5, z0 + zz + .004 + rng.normal(0, .003)), (a - sg * reach, z0 + zz + .006)], h, rng.uniform(.0095, .013), .4)
    return out


def shoulder(cast, pit, seed):
    """Drags across the shoulder blade: from under the arm up to the edge of the strap, which bites and stops them."""
    rng = np.random.default_rng(seed)
    out = []
    sg = np.sign(pit[0])
    for q in range(3):
        a = (pit[0] - sg * .012, pit[2] + .012 + .030 * q); b = (sg * (.115 + .008 * q), pit[2] + .055 + .050 * q + rng.normal(0, .008))
        s = np.linspace(0, 1, 40)
        p = [cast(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + .012 * math.sin(t * math.pi)) for t in s]
        p = [v for v in p if v is not None]
        if len(p) > 12:
            out.append((np.array(p), rng.uniform(.0045, .0075), rng.uniform(.009, .012), .1))
    return out
