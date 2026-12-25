"""The mason. Fields of distance for every kind of piece, cut into blocks, then two thousand years of weather."""
import numpy as np
from numba import njit, prange
from plan import W, W_IN

F = np.float32
# ---- noise -------------------------------------------------------------------------------------------------
@njit(inline="always", fastmath=True)
def h3(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff) / 16777215.0
@njit(fastmath=True)
def vn(x, y, z, s):
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); u, v, w = x - i, y - j, z - k; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w)
    a = h3(i, j, k, s) * (1 - u) + h3(i + 1, j, k, s) * u; b = h3(i, j + 1, k, s) * (1 - u) + h3(i + 1, j + 1, k, s) * u; c = h3(i, j, k + 1, s) * (1 - u) + h3(i + 1, j, k + 1, s) * u; d = h3(i, j + 1, k + 1, s) * (1 - u) + h3(i + 1, j + 1, k + 1, s) * u
    return ((a * (1 - v) + b * v) * (1 - w) + (c * (1 - v) + d * v) * w) * 2 - 1
@njit(fastmath=True)
def fbm(x, y, z, s): return .54 * vn(x, y, z, s) + .28 * vn(x * 2.1 + 3, y * 2.1, z * 2.1, s + 1) + .18 * vn(x * 4.3, y * 4.3 + 5, z * 4.3, s + 2)
@njit(inline="always", fastmath=True)
def ss(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)
@njit(inline="always", fastmath=True)
def smax(a, b, k): h = max(k - abs(a - b), 0.) / k; return max(a, b) + h * h * k * .25
@njit(inline="always", fastmath=True)
def bi(T, u, v):
    """Field drawn on a flat grid of 1 cm, first axis u from -1, second v from -.5."""
    a, b = (u + 1.) * 100., (v + .5) * 100.; i = min(max(int(a), 0), T.shape[0] - 2); j = min(max(int(b), 0), T.shape[1] - 2); p, q = min(max(a - i, 0.), 1.), min(max(b - j, 0.), 1.)
    return (T[i, j] * (1 - p) + T[i + 1, j] * p) * (1 - q) + (T[i, j + 1] * (1 - p) + T[i + 1, j + 1] * p) * q

def profile(pts, vmax):
    """Distance to a solid given by its outline [(out, up)...], filled towards out = -1."""
    p = np.array([(-3., pts[0][1])] + list(pts) + [(-3., pts[-1][1])], F); u = np.arange(0, 301) / 100 - 1; v = np.arange(0, int((vmax + 1) * 100) + 1) / 100 - .5; U, V = np.meshgrid(u, v, indexing="ij"); best = np.full(U.shape, 1e9); ins = np.zeros(U.shape, bool)
    for a, b in zip(p, np.roll(p, -1, 0)):
        d = b - a; l = max(d @ d, 1e-12); t = np.clip(((U - a[0]) * d[0] + (V - a[1]) * d[1]) / l, 0, 1); best = np.minimum(best, np.hypot(U - a[0] - t * d[0], V - a[1] - t * d[1]))
        c = (a[1] > V) != (b[1] > V); ins ^= c & (U < (b[0] - a[0]) * (V - a[1]) / (d[1] if abs(d[1]) > 1e-9 else 1e-9) + a[0])
    return np.where(ins, -best, best).astype(F)
def curve(a, b, n=6, bulge=0.):
    """Quarter round between two corners of an outline."""
    t = np.linspace(0, np.pi / 2, n); (x0, y0), (x1, y1) = a, b
    return [(x0 + (x1 - x0) * (1 - np.cos(k)), y0 + (y1 - y0) * np.sin(k)) for k in t] if not bulge else [(x0 + (x1 - x0) * np.sin(k), y0 + (y1 - y0) * (1 - np.cos(k))) for k in t]
def torus(x, y0, y1, r, n=7): return [(x + r * np.sin(k), y0 + (y1 - y0) * (1 - np.cos(k)) / 2) for k in np.linspace(0, np.pi, n)]

# ---- the orders --------------------------------------------------------------------------------------------
ORDER = [  # pedestal, base, shaft end, capital end, storey height, springing, half width of the arch, foot of the opening
    dict(ped=0.0, base=.75, neck=7.85, cap=8.55, H=10.6, spring=4.95, half=2.1, sill=0., r=.47, set=.10),
    dict(ped=1.95, base=2.42, neck=9.25, cap=9.95, H=11.85, spring=6.3, half=2.08, sill=1.95, r=.45, set=-.02),
    dict(ped=1.9, base=2.36, neck=8.85, cap=9.8, H=11.6, spring=6.2, half=2.08, sill=1.9, r=.44, set=-.12),
]
def tables(f):
    o = ORDER[f]; p, b, n, c, H, r = (o[k] for k in ("ped", "base", "neck", "cap", "H", "r")); s = o["set"]
    # entablature: three bands, a plain frieze, a cornice that throws the water off
    e = (H - c); a1, a2 = c + e * .34, c + e * .60; x = .16
    ent = [(x, c), (x, c + e * .11), (x + .045, c + e * .115), (x + .045, c + e * .22), (x + .09, c + e * .225), (x + .09, a1 - .1), *curve((x + .09, a1 - .1), (x + .17, a1 - .03)), (x + .17, a1), (x + .02, a1 + .01), (x + .02, a2), *curve((x + .04, a2), (x + .2, a2 + .16)), (x + .22, a2 + .17), (x + .22, a2 + .26), (x + .56, a2 + .28), (x + .56, a2 + .50), *curve((x + .58, a2 + .5), (x + .80, H - .08)), (x + .82, H - .07), (x + .82, H - .02), (0., H + .04)]
    # column: plinth, two rings, a shaft that swells and thins, a capital
    col = [(r + .2, p), (r + .2, p + (b - p) * .42), *torus(r + .1, p + (b - p) * .42, p + (b - p) * .72, .09), (r + .06, p + (b - p) * .76), *torus(r + .03, p + (b - p) * .8, b - .02, .05), (r + .01, b)] + [(r * (1 - .13 * t ** 1.7), b + (n - b) * t) for t in np.linspace(.01, 1, 12)]
    t = r * .87
    col += ([(t + .06, n + .02), (t + .06, n + .09), (t, n + .1), (t, n + .3), *curve((t + .03, n + .31), (t + .19, n + .47), bulge=1), (t + .22, n + .48), (t + .22, c)] if f == 0 else [(t + .05, n + .02), (t + .05, n + .08), (t + .01, n + .09), *curve((t + .03, n + .2), (t + .17, n + .38), bulge=1), (t + .14, n + .55), (t + .2, n + .56), (t + .2, c)] if f == 1 else [(t + .05, n + .02), (t + .05, n + .08), (t, n + .1), (t + .05, n + .4), (t + .10, n + .42), (t + .07, n + .6), (t + .16, n + .72), (t + .22, c - .13), (t + .26, c - .12), (t + .26, c)])
    ped = [(.14, 0), (.14, .28), *curve((.14, .28), (.03, .42), bulge=1), (.03, p - .3), *curve((.03, p - .3), (.14, p - .14)), (.15, p - .13), (.15, p)] if p else [(.1, -.6), (.1, .0)]
    sp = o["spring"]; imp = [(0, sp - .55), (.05, sp - .54), (.05, sp - .38), *curve((.05, sp - .38), (.15, sp - .16)), (.17, sp - .15), (.17, sp - .02), (0, sp)]
    # archivolt, read as (out of the wall, away from the opening)
    vol = [(.06, 0), (.06, .2), (.1, .205), (.1, .4), *curve((.1, .4), (.17, .5)), (.17, .56), (0, .57)]
    return [profile(q, 13) for q in (ent, col, ped, imp, vol)]
ATTIC_H = 14.45
def attic_tables():
    H = ATTIC_H; wall = [(.12, 0), (.12, 2.1), *curve((.12, 2.1), (0, 2.3), bulge=1), (0, 11.95), (.05, 11.96), (.05, 12.2), (.1, 12.21), (.1, 12.42), *curve((.1, 12.45), (.2, 12.6)), (.05, 12.62), (.05, 13.2), (.1, 13.21), *curve((.12, 13.22), (.3, 13.45)), (.62, 13.5), (.62, 13.8), *curve((.64, 13.8), (.86, 14.3)), (.88, 14.42), (0, H)]
    pil = [(.36, 0), (.36, 1.95), *curve((.36, 1.95), (.24, 2.2), bulge=1), (.24, 2.6), (.3, 2.62), *torus(.26, 2.65, 2.85, .07), (.21, 2.9), (.2, 10.7), (.25, 10.72), (.25, 10.8), (.2, 10.82), (.27, 11.2), (.31, 11.22), (.28, 11.42), (.36, 11.6), (.42, 11.8), (.42, 11.95), (.1, 11.96)]
    return [profile(q, 16) for q in (wall, pil)]

def cuts(f, seed, w, H, lo=.62, hi=.92):
    """Heights of the courses, the same for every piece of a storey, and the joints of each course, its own."""
    c = np.random.default_rng(900 + f); y = [0.]
    while y[-1] < H + .5: y.append(y[-1] + c.uniform(lo, hi))
    g = np.random.default_rng(seed); J = np.full((len(y), 9), 99., F)
    for k in range(len(y)):
        x, i = -w / 2 + .35 + g.uniform(0, 1.1), 0
        while x < w / 2 - .35 and i < 9: J[k, i] = x; x += g.uniform(.8, 1.9); i += 1
    return np.array(y, F), J
def holes(seed, n, w, H, ys, J, y0=.4):
    """Where the iron was dug out: beside the joints, fist to head sized."""
    g = np.random.default_rng(seed + 77); out = []
    for _ in range(n):
        k = g.integers(0, len(ys) - 1); y = ys[k] + g.choice([0, 1]) * (ys[k + 1] - ys[k]) + g.normal(0, .06); j = J[k][J[k] < 90]; x = (g.choice(j) + g.normal(0, .09)) if len(j) and g.random() < .7 else g.uniform(-w / 2 + .4, w / 2 - .4)
        if y0 < y < H: r = g.uniform(.05, .115); out.append((x, y, g.uniform(.0, .1), r, r * g.uniform(.8, 1.6), g.uniform(.10, .24), g.uniform(-1, 1), g.random()))
    return np.array(out or [(99, 0, 0, .1, .1, .1, 0, 0)], F)

# ---- one point ---------------------------------------------------------------------------------------------
# P: [kind, f, w, half, spring, sill, zc(column), H, wear, lost, seed, win, broken, ped, cap, neck]
@njit(fastmath=True)
def courses(x, y, ys, J, bond):
    k = 0
    while k < len(ys) - 2 and ys[k + 1] < y: k += 1
    e = min(y - ys[k], ys[k + 1] - y); left = -9.
    for i in range(J.shape[1]):
        j = J[k, i] + bond
        if j > 50: break
        e = min(e, abs(x - j))
        if x > j: left = j
    return e, h3(k, int(left * 50), 7, 3)
@njit(fastmath=True)
def shape(x, y, z, P, T0, T1, T2, T3, T4, ys, J):
    """Distance to the clean solid, distance to the nearest joint, number of the block, what it is."""
    kind, f, w, half, sp, sill, zc, H, seed = int(P[0]), int(P[1]), P[2], P[3], P[4], P[5], P[6], P[7], int(P[10]); xm = abs(x); rad = np.hypot(x, y - sp); op = (rad if y > sp else xm) - half; opn = max(op, sill - y)
    e, b = courses(x, y, ys, J, 0.); part = 0
    if kind == 0:
        # the parapet is thin: behind it the floor of the corridor is a metre lower
        if sill > 0 and z < -.75: opn = max(op, sill - 1. - y)
        d = max(max(z, -2.4 - z), -opn)
        if y > sp and rad < half + 1.05:
            a = np.arctan2(y - sp, x) / np.pi * 15.; e = min(abs(a - round(a)) / 15. * np.pi * rad, (half + 1.05 - rad)); b = h3(int(np.floor(a)), 5, 1, seed); part = 1
        if z < -.12: ez = abs(((z + .12) / .78) - round((z + .12) / .78)) * .78; e = min(e, ez + .01 if ez > .02 else ez)
        v = max(bi(T4, z, op), sp - y)
        if v < d: d = v; e = max(e, .0)
        # the impost runs round the pier, out as far as the column
        q = max(z, -op); i = bi(T3, q, y)
        if i < d: d = i; part = 2; e = min(e, .3 + abs(((z + 9.) % 1.1) - .55))
        en = max(bi(T0, z, y), -2.4 - z)
        if en < d or y > P[14]: d = min(d, en); part = 3 if en <= d + 1e-6 else part
        if f == 2 and y > H - .98 and y < H - .72:       # small brackets under the last cornice
            m = abs((x + 50 * w) % (w / 14.) - w / 28.) - .1; md = max(max(m, z - .56), max(H - .98 - y, y - H + .7)); d = min(d, md)
        if P[13] > 0 and y < P[13] + .3:
            # pedestals stand forward under the columns, the parapet between them hangs back
            d = min(d, max(max(bi(T2, z - .02, y), -2.4 - z), -opn) if y > sill else max(bi(T2, z - .02, y), -.75 - z)); s = bi(T2, max(z - .42 - zc, xm * -1 + w / 2 - .72), y); s = max(s, y - P[13])
            if s < d: d = s; part = 4
        c = bi(T1, np.hypot(xm - w / 2, z - zc), y); c = max(max(c, y - P[14] - .02), P[13] - y - .02)
        if f == 1 and y > P[15] + .12:                      # ionic scrolls, left as plain drums
            c = min(c, max(np.hypot(abs(xm - w / 2) - .36, y - P[15] - .30) - .2, abs(z - zc - .12) - .36))
        if f == 2 and y > P[15] + .1 and y < P[14]:         # leaves never carved: two rows of smooth tongues
            r = np.hypot(xm - w / 2, z - zc); a = np.arctan2(z - zc, w / 2 - xm) / np.pi * 8.; row = 1. if y > P[15] + .45 else 0.; u = abs((a + row * .5) - round(a + row * .5)); yy = (y - P[15] - .1 - row * .36) / .42; c = min(c, r - (.40 + .13 * yy + row * .05 + .05 * ss(.45, .1, u) * (1.2 - yy)))
        sq = max(xm * -1 + w / 2 - .62, z - zc - .62)       # square slab on top, square plinth below
        c = min(c, max(sq, max(P[14] - .16 - y, y - P[14] - .02))); c = min(c, max(sq - .06, max(P[13] - .05 - y, y - P[13] - (.3 if f == 0 else .2))))
        if c < d:
            d = c; part = 5; k = np.floor((y + .7 * f) / 1.62); e = min(abs((y + .7 * f) / 1.62 - round((y + .7 * f) / 1.62)) * 1.62, abs(y - P[14]) + .02); b = h3(int(k), 3, 9, 41 + f)
        if P[11] == 3:                                      # the arch walled up, as it was when it was about to fall
            u = max(max(op, z + 1.2 + .06 * vn(x * 2, y * 2, 1., 8) - .5 * ss(1.3, .2, y - sill) * ss(.2, -.1, -op - .6 - vn(x, 2., 2., 8))), -2.4 - z)      # a metre and more inside, or the ring round it is only a drawing
            if u < d: d = u; part = 8; e = .4; b = .5
        if f == 0: st = max(z - 1.0 + .42 * (1 if y > .16 else 0), y - .32); st = max(max(st, -opn if False else -9.), -2.4 - z); d = min(d, max(st, -(op) if z < .1 else -9.)) if y < .6 else d
        return d, e, b, part
    if kind == 1:
        d = max(bi(T0, z, y), -2.1 - z); pw = max(bi(T1, z, y), (xm * -1 + w / 2) - .5 - (.1 if y < 2.9 else 0.))
        if pw < d and z > .02: d = pw; part = 4; e2, b = courses(9., y, ys, J, 0.); e = e2
        for i in (-1, 0, 1):                                # brackets that held the masts of the awning
            u = abs(x - i * w * .25) - .26; k = max(max(u, z - .62 + .5 * max(0., 8.75 - y)), max(8.15 - y, y - 8.85)); k = max(k, -z - .5)
            if k < d: d = k; part = 2; e = .5; b = h3(i + 4, 2, 2, seed)
        if y > 12.95 and y < 13.5: m = abs((x + 50 * w) % (w / 7.) - w / 14.) - .17; d = min(d, max(max(m, z - .56), max(12.98 - y, y - 13.52)))
        if P[11] == 1: d = max(d, -max(xm - .72, abs(y - 6.2) - 1.0)); fr = max(max(xm - .95, abs(y - 6.2) - 1.24), max(z - .06, -z - .3)); fr = max(fr, -max(xm - .72, abs(y - 6.2) - 1.0)); d = min(d, fr)
        if P[11] == 2: d = max(d, -max(abs(x) - .46, abs(y - 1.2) - .5))
        return d, e, b, part
    if kind == 2:
        # the corridor: barrel vault, floor, and the second wall with its own arch
        zz = z + 2.4 + 2.55; arch = (rad if y > sp else xm) - 1.9; vault = max(-(np.hypot(zz, max(0., y - 6.0 - (.2 if f else 0))) - 2.55), -7.6 - z) if zz < 2.3 or y > 7. else .6; inner = max(z + 7.5, -9.4 - z); floor = y - ((sill - 1.) if f else .3)
        if f == 2: inner = max(inner, y - 2.4 - .5 * vn(x * .9, 1., 1., 99) * ss(.0, .6, w / 2 - xm)); roof = 9.; over = 9.
        else: roof = vault; inner = max(min(inner, max(vault, -9.4 - z) if z < -7.45 else 9.), -arch); over = min(max(z + 9.4, 8.4 - y), z + 13.6)
        d = min(min(inner, floor), min(max(roof, z + 2.35) if z > -7.45 else 9., over)); part = 6 if (z > -7.45 and roof <= d + 1e-5) else (7 if floor <= d + 1e-5 else 0)
        i = bi(T3, max(z + 7.5, -((rad if y > sp else xm) - 1.9)), y) if f < 2 else 9.
        if i < d: d = i; part = 2
        if part == 6: a = np.arctan2(y - 6., zz) * 2.55 / .5; e = min(abs(a - round(a)) * .5 + .02, .2); b = h3(int(np.floor(a)), int(x * 1.3 + 50), 4, seed)
        return d, e, b, part
    if kind == 4:                                           # a raking wall of brick; behind it the corridor comes out through an arch
        u = x + w / 2; deep = 9.6 if f < 3 else 2.1; L = P[12]; top = P[7] if f < 3 else 13.6; slope = (u - L * (1 - y / top)) * top / np.hypot(top, L); d = max(max(max(z - .04, -deep - z), -.06 - u), slope)
        if f < 3: zz = z + 4.95; a = (np.hypot(zz, y - 5.6) if y > 5.6 else abs(zz)) - 2.1; d = max(d, -max(a, (.95 if f else -9.) - y))
        k = max(max(z - .1, -z - deep), max(abs(slope) - .16, -.06 - u))
        if f < 3:                                           # the last half column of the wall is his, in brick
            c = bi(T1, np.hypot(u, z - zc), y); c = max(max(c, y - P[14] - .02), P[13] - y - .02); sq = max(u - .62, z - zc - .62); c = min(c, max(sq, max(P[14] - .16 - y, y - P[14] - .02))); c = min(c, max(sq - .06, max(P[13] - .05 - y, y - P[13] - .25)))
            if P[13] > 0: c = min(c, max(max(u - .72, bi(T2, max(z - .42 - zc, u - .72), y)), y - P[13]))
            c = min(c, max(bi(T0, max(z, u - .55), y), -2.4 - z)); c = max(c, -.06 - u)
            if c < d and c < k: return c, .4, .5, 5
        if k < d and f < 3: return k, abs((y / .9) - round(y / .9)) * .9, h3(int(np.floor(y / .9 + .5)), 1, 1, 4), 2
        return d, .4, .5, 8
    if kind == 5:
        # Stern's spur: a mass of brick that leans on the wall and holds it. Four metres thick at the foot and hardly one at the top, on both
        # its sloping faces: from anywhere round the ring its edge is a slanted line, never the cut of a knife
        u = x + w / 2; face = 9.4 - 6.2 * y / 46.; proud = .5 + 2.3 * (1. - ss(0., 44., y)) ** 1.35; row = np.floor(y / .264)
        # the bricks of the edge were laid in teeth, to be joined to a wall that nobody built: some are there, some fell in handfuls. Only the edge:
        # carried over the whole flank the teeth are planks, and the mass becomes a fence
        bite = .34 * h3(int(np.floor(y / 1.32)), 4, 2, 77) * h3(int(row), 1, 2, 78) + (.16 * (int(row) % 2)) * ss(proud - 1.3, proud - .4, z) + .30 * max(0., vn(3.1, y * .55, z * .45, 79)); chip = .07 * h3(int(row), int(np.floor(z / .28)), 3, 80)
        edge = max((u - face + bite * (.25 + .75 * ss(proud - 2.6, proud - .6, z)) + chip) * .991, (z - proud + .5 * bite * ss(1.6, .1, face - u) + .035 * vn(u * .9, y * .9, 1., 81)) * .998); d = max(max(max(edge, -9.6 - z), -.06 - u), y - 46.2 - .7 * vn(x * 1.4, 1., 1., 5) + .35 * np.floor(u * 1.4)); part = 8; e = .4; b = .5
        # at every storey he carried the cornice of the old wall on in travertine, as far as the money went: it stops in the air
        for g in range(3):
            top = (10.6, 22.45, 34.05)[g]; end = face - (.15, 1.5, .55)[g] + .55 * h3(int(np.floor(y / .3)), g, 5, 82); out = proud + (.16 if y < top - 1.25 else .30 if y < top - .62 else .72 if y < top - .2 else .84)
            k = max(max(max(z - out, -1.2 - z), max(top - 1.95 - y, y - top)), max(u - end, -.06 - u))
            if k < d: d = k; part = 3; at = u / 1.35 + .4 * g; e = min(abs(at - round(at)) * 1.35, min(abs(y - top + .62), abs(y - top + 1.25)) + .01); b = h3(int(np.floor(at)), g, 3, 83)
        # and a plinth, where carriages would have broken the bricks
        k = max(max(max(z - proud - .22, -9.7 - z), u - face - .25), max(y - 1.35, -.06 - u))
        if k < d: d = k; part = 4; at = (u + max(0., -z)) / 1.5; e = min(abs(at - round(at)) * 1.5, abs(y - .7) + .01); b = h3(int(np.floor(at)), int(y > .7), 6, 84)
        return d, e, b, part
    # the inner ring: plain piers that lost their skin
    d = max(max(z, -2.2 - z), -opn); q = max(z, -op); i = bi(T3, q, y)
    if y > sp and rad < half + .8: a = np.arctan2(y - sp, x) / np.pi * 17.; e = min(abs(a - round(a)) / 17. * np.pi * rad, half + .8 - rad); b = h3(int(np.floor(a)), 5, 1, seed); part = 1
    if i < d: d = i; part = 2
    pl = max(max(z - .16, -z - .3), xm * -1 + w / 2 - .62)
    if pl < d: d = pl; part = 4
    band = max(max(z - .3, -z - .5), max(H - .95 - y, y - H + .3)) if f == 0 else 9.
    if band < d: d = band; part = 3
    if f == 1:                                              # above the second arches a brick wall with a ragged head
        n = .5 + .5 * fbm(x * .55 + 7, 2., 3., int(P[10])); edge = 1 - ss(.0, 1.1, w / 2 - xm); top = 14.9 * edge + (1 - edge) * (13.6 + 3.4 * n + .5 * vn(x * 2.6, 1., 1., 5)); step = np.floor(top / .32) * .32; d = max(d, y - step)
        if P[11] == 1: d = max(d, -max((np.hypot(x, y - 12.1) if y > 12.1 else xm) - .85, 11. - y))
        if y > 11.1 + 1.2 * vn(x * .7, 3., 4., 6) * ss(0., .8, w / 2 - xm): part = 8; e = .4; b = .5
    elif P[9] > 0 and y > 8.2 + vn(x, 5., 5., seed) * ss(0., .8, w / 2 - xm): part = 8; e = .4; b = .5
    return d, e, b, part

@njit(fastmath=True)
def worn(x, y, z, P, T0, T1, T2, T3, T4, ys, J, HO):
    w, wear, seed, lost = P[2], P[8], int(P[10]), P[9]; own = ss(.02, .34, w / 2 - abs(x)); f = int(P[1]); kind = int(P[0])
    # near the two edges every piece is the same, so any of them can stand beside any other
    s = seed; common = 5000 + f; q = own
    n1 = fbm(x * 1.7, y * 1.7, z * 1.7, s) * q + fbm(abs(x) * 1.7, y * 1.7, z * 1.7, common) * (1 - q); n2 = fbm(x * 6, y * 9, z * 6, s + 9) * q + fbm(abs(x) * 6, y * 9, z * 6, common + 9) * (1 - q)
    d, e, b, part = shape(x, y, z, P, T0, T1, T2, T3, T4, ys, J)
    if d > .35: return d, part, b, e
    gap = .003 + .012 * max(0., n1); rnd = .016 + (.015 + .16 * max(0., n1 + .05)) * wear
    if part == 6 or part == 7: rnd *= .4
    if part == 8: solid = d
    else: solid = min(smax(d + (b - .5) * .022 * q * min(wear, 1.5), gap - e, rnd), d + .07 + .03 * n2)
    out = solid + n1 * .016 * wear + n2 * .010 * wear
    # travertine is laid in beds: thin hollows that follow the layers
    bed = vn(x * 1.3 + b * 9, y * 21 + b * 40 + .6 * vn(x * 1.1, y, z, 3), z * 1.3, 17); out += ss(.35, .9, bed) * .014 * wear * (q if part != 5 else 1.)
    if lost > 0 and part == 3 and z > .1: g = ss(.18, .42, fbm(x * .8, y * .35, z * .6, s + 31)) * q; out = max(out, z - .95 + .72 * g) if g > 0 else out
    if kind == 1 and P[12] > 0: cut = 12.55 + .5 * np.floor(2.4 * (.5 + .5 * vn(x * .75, 2., 2., s))) * q - .12 * n1; cut = 15. if P[12] == 2 and x < .7 + .9 * np.floor((y - 12.) / .85) * h3(int(y / .85), 1, 1, s) else cut; out = max(out, y - cut)
    big = fbm(x * .9 + 20, y * .9, z * .9, s + 55); out += ss(.3, .62, big) * .06 * q * wear
    for i in range(HO.shape[0]):
        dx = x - HO[i, 0]
        if abs(dx) < .4 and part < 6 or part == 8 and abs(dx) < .4:
            dy = y - HO[i, 1]
            if abs(dy) < .4: k = HO[i, 6] * .5; u = dx + dy * k; v = dy - dx * k; g = (np.sqrt((u / HO[i, 3]) ** 2 + (v / HO[i, 4]) ** 2 + ((min(z, .7) - HO[i, 2] + (0. if part != 5 else -.45)) / HO[i, 5]) ** 2) - 1) * HO[i, 3] + n2 * .025; out = smax(out, -g, .03)
    return out, part, b, e

@njit(parallel=True, fastmath=True)
def grid(G, o, h, P, T0, T1, T2, T3, T4, ys, J, HO):
    for i in prange(G.shape[0]):
        for j in range(G.shape[1]):
            for k in range(G.shape[2]): G[i, j, k] = worn(o[0] + i * h, o[1] + j * h, o[2] + k * h, P, T0, T1, T2, T3, T4, ys, J, HO)[0]
@njit(parallel=True, fastmath=True)
def look(X, P, T0, T1, T2, T3, T4, ys, J, HO):
    R = np.empty((len(X), 3), np.float32)
    for i in prange(len(X)): d, p, b, e = worn(X[i, 0], X[i, 1], X[i, 2], P, T0, T1, T2, T3, T4, ys, J, HO); R[i, 0] = p; R[i, 1] = b; R[i, 2] = e
    return R
@njit(parallel=True, fastmath=True)
def mixwear(G, S, o, h, seed, amount, w):
    """Worn edges: where the noise says so, the field follows its own blurred copy."""
    for i in prange(G.shape[0]):
        x = o[0] + i * h; q = ss(.02, .34, w / 2 - abs(x))
        for j in range(G.shape[1]):
            for k in range(G.shape[2]):
                n = fbm(x * 2.3, (o[1] + j * h) * 2.3, (o[2] + k * h) * 2.3, seed + 71); m = min(1., (.25 + .9 * max(0., n + .15)) * amount) * q + .3 * (1 - q); G[i, j, k] += (max(S[i, j, k], G[i, j, k]) - G[i, j, k]) * m
@njit(parallel=True, fastmath=True)
def sample(G, X):
    R = np.empty((len(X), 4), np.float32); nx, ny, nz = G.shape
    def at(a, b, c):
        a = min(max(a, 0.), nx - 1.001); b = min(max(b, 0.), ny - 1.001); c = min(max(c, 0.), nz - 1.001); i, j, k = int(a), int(b), int(c); u, v, w = a - i, b - j, c - k
        q = lambda i, j: G[i, j, k] * (1 - w) + G[i, j, k + 1] * w
        return (q(i, j) * (1 - u) + q(i + 1, j) * u) * (1 - v) + (q(i, j + 1) * (1 - u) + q(i + 1, j + 1) * u) * v
    for n in prange(len(X)): a, b, c = X[n, 0], X[n, 1], X[n, 2]; R[n, 0] = at(a, b, c); R[n, 1] = at(a + 1, b, c) - at(a - 1, b, c); R[n, 2] = at(a, b + 1, c) - at(a, b - 1, c); R[n, 3] = at(a, b, c + 1) - at(a, b, c - 1)
    return R

def setup(p):
    """Everything `worn` needs for a piece, and the box it lives in."""
    f, seed = p["f"], p["seed"]; k = {"outer": 0, "attic": 1, "hall": 2, "inner": 3, "wedge": 4, "spur": 5}[p["kind"]]; wear, lost = p.get("wear", 1.), p.get("lost", 0); win = {"high": 1, "low": 2, "brick": 3}.get(p.get("win"), 0)
    if k == 1:
        o, H, w = ORDER[2], ATTIC_H, W; a, b = attic_tables(); T = [a, b, a, a, a]; n = 14; box = ((-w / 2 - .04, -.06, -2.2), (w / 2 + .04, H + .12, 1.1)); ys, J = cuts(f, seed, w, H, .75, 1.1)
    elif k == 3:
        o = dict(ORDER[f]); o.update(half=1.95, spring=o["spring"] - .3); w = W_IN; H = o["H"]; T = tables(f); sp = o["spring"]; T[3] = profile([(0, sp - .5), (.07, sp - .49), (.07, sp - .3), (.16, sp - .22), (.16, sp), (0, sp + .02)], 13); n = 46; ys, J = cuts(f + 6, seed, w, H + 7, .6, .95); box = ((-w / 2 - .04, -.06, -2.3), (w / 2 + .04, H + (.02 if f == 0 else 6.6), .5)); win = 1 if seed % 2 else 0
    elif k < 4:
        o = ORDER[f]; w, H, T = W, o["H"], tables(f); ys, J = cuts(f, seed, w, H); n = [26, 16, 9][f]; box = ((-w / 2 - .04, -.06, -2.5), (w / 2 + .04, H + .08, 1.12)) if k == 0 else ((-w / 2 - .04, -.12 if f == 0 else .3, -14.2 if f < 2 else -9.6), (w / 2 + .04, 9. if f < 2 else 3.2, -2.3))
    if k > 3:
        o = dict(ORDER[min(f, 2)]); H = [10.6, 11.85, 11.6, 13.6][f] if k == 4 else 46.4; w = W; T = tables(min(f, 2)); ys, J = cuts(f, seed, w, 12); L = [2.6, 3.0, 2.9, 4.6][f]; p = dict(p, broken=L); box = ((-w / 2 - .04, -.06, -9.75 if f < 3 else -2.2), (-w / 2 + L + .3, H + .25, .25)) if k == 4 else ((-w / 2 - .04, -.06, -9.8), (-w / 2 + 9.9, 47.2, 3.75))
    HO = holes(seed, 0 if k in (2, 4, 5) else int(n * wear), w, min(H, 11) if k != 1 else 12, ys, J)
    P = np.array([k, f, w, o["half"], o["spring"], o["sill"], o["set"], H, wear if k != 2 else .7, lost, seed, win, p.get("broken", 0), o["ped"], o["cap"], o["neck"]], np.float64)
    return P, T, ys, J, HO, box
