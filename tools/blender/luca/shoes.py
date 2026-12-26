"""White leather court sneakers, size 42, modelled around the foot. No brand, no logo: just a plain good shoe."""

from common import *

# Outline of the sole (x outwards, y back) and, point for point, the edge of the opening (x, y, z). Left shoe.
OUTLINE = np.array(
    [
        (-0.008, -0.236),
        (0.030, -0.224),
        (0.050, -0.186),
        (0.057, -0.142),
        (0.054, -0.092),
        (0.045, -0.030),
        (0.040, 0.018),
        (0.030, 0.050),
        (0.000, 0.064),
        (-0.030, 0.050),
        (-0.037, 0.015),
        (-0.038, -0.030),
        (-0.045, -0.080),
        (-0.053, -0.135),
        (-0.051, -0.182),
        (-0.037, -0.220),
    ]
)
OPENING = np.array(
    [
        (-0.003, -0.128, 0.086),
        (0.007, -0.123, 0.089),
        (0.013, -0.110, 0.095),
        (0.017, -0.090, 0.104),
        (0.022, -0.062, 0.114),
        (0.032, -0.024, 0.103),
        (0.037, 0.010, 0.090),
        (0.026, 0.040, 0.099),
        (0.000, 0.054, 0.108),
        (-0.026, 0.040, 0.100),
        (-0.036, 0.010, 0.094),
        (-0.032, -0.024, 0.106),
        (-0.023, -0.062, 0.115),
        (-0.019, -0.090, 0.104),
        (-0.017, -0.110, 0.095),
        (-0.011, -0.123, 0.089),
    ]
)
TOE = np.array([1, 1, 0.9, 0.6, 0.25, 0.05, 0, 0, 0, 0, 0, 0.05, 0.25, 0.6, 0.9, 1])


def loop(ctrl, n):
    """Closed Catmull-Rom through the control points."""
    k = len(ctrl)
    t = np.linspace(0, k, n, endpoint=False)
    i = t.astype(int)
    f = (t - i)[:, None]
    c = ctrl.reshape(k, -1)
    a, b, d, e = c[(i - 1) % k], c[i % k], c[(i + 1) % k], c[(i + 2) % k]
    return 0.5 * (2 * b + (d - a) * f + (2 * a - 5 * b + 4 * d - e) * f**2 + (3 * b - a - 3 * d + e) * f**3)


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise2(x, y, seed=0):
    r = np.random.default_rng(seed)
    s = np.zeros_like(x)
    for f, a in ((25, 1), (55, 0.5), (110, 0.25)):
        for _ in range(5):
            th, ph = r.uniform(0, 6.283, 2)
            s += a * np.sin(f * (x * math.cos(th) + y * math.sin(th)) + ph)
    return s / 5


def upper(M, K, detail=True):
    out, op, toe = loop(OUTLINE, M), loop(OPENING, M), np.clip(loop(TOE, M)[:, 0], 0, 1)
    p0 = np.c_[out * [0.955, 0.982], np.full(M, 0.027)]
    p0[:, 2] += spring(p0[:, 1])
    p3 = op
    away = p0 - p3
    away[:, 2] = 0
    away /= np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-6)
    p1 = p0 + np.c_[np.zeros((M, 2)), np.interp(toe, [0, 1], [0.040, 0.046])] + away * 0.003
    side = p3 - np.array([0, 0, 0.030]) + away * 0.008
    front = p3 + away * np.linalg.norm((p0 - p3)[:, :2], axis=1)[:, None] * 0.52 - np.array([0, 0, 0.012])
    p2 = side * (1 - toe[:, None]) + front * toe[:, None]
    t = np.linspace(0, 1, K)[:, None, None]
    P = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t**2 * p2 + t**3 * p3
    if detail:
        du = np.roll(P, -1, 1) - np.roll(P, 1, 1)
        dv = np.gradient(P, axis=0)
        n = np.cross(du, dv)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        P = P + n * relief(P, t[..., 0], np.arange(M) / M)[..., None]
    return P


def edge_distance(P):
    """Metres along the surface from the opening edge."""
    s = np.linalg.norm(np.diff(P[::-1], axis=0), axis=2)
    return np.vstack([np.zeros((1, P.shape[1])), np.cumsum(s, 0)])[::-1]


def relief(P, t, u):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    h = np.zeros(x.shape)
    d = edge_distance(P)
    # Overlays are 1.2 mm leather: mudguard round the toe, eyestay, heel counter, collar padding.
    guard = step(0.036 + 0.010 * step(-y, 0.10, 0.2) - (P[..., 2] - 0.027), 0, 0.0012) * step(-y, 0.088, 0.0895)
    stay = step(0.021 - d, 0, 0.0012) * step(-y, 0.012, 0.0132)
    heel = step(y - (0.004 - 0.30 * (z - 0.06)), 0, 0.0012)
    h += np.maximum(np.maximum(guard, stay), heel) * 0.0012
    h += 0.0028 * step(0.026 - d, 0, 0.014) * step(y, -0.035, -0.005)  # padded collar
    # Where the foot bends the leather keeps the memory of every step.
    bend = np.exp(-(((y + 0.148) / 0.020) ** 2)) * step(z, 0.040, 0.060)
    h += bend * 0.0011 * np.sin((y + 0.10 * x + 0.004 * noise2(x, y, 3)) * 620)
    h += 0.0005 * noise2(x, y * 1.3, 5)
    return h


def spring(y):
    return 0.013 * np.clip((-y - 0.150) / 0.086, 0, 1) ** 2 + 0.003 * np.clip((y - 0.03) / 0.034, 0, 1) ** 2


def sole(M):
    out = loop(OUTLINE, M)
    t = np.roll(out, -1, 0) - np.roll(out, 1, 0)
    n = np.c_[-t[:, 1], t[:, 0]]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    if (n * out).sum() < 0:
        n = -n
    rings = []
    for off, z in (
        (-0.010, 0.000),
        (-0.002, 0.0005),
        (0.0012, 0.004),
        (0.0018, 0.012),
        (0.0014, 0.0185),
        (0.0004, 0.0192),
        (0.0004, 0.0202),
        (0.0013, 0.0210),
        (0.0012, 0.0280),
        (-0.0002, 0.0305),
        (-0.004, 0.0308),
        (-0.007, 0.0270),
    ):
        p = np.c_[out + n * off, np.full(M, z)]
        p[:, 2] += spring(p[:, 1])
        rings.append(p)
    return np.array(rings)


def grid_faces(M, K, start=0, flip=False):
    f = []
    for i in range(K - 1):
        for j in range(M):
            a, b = start + i * M + j, start + i * M + (j + 1) % M
            q = (a, b, b + M, a + M)
            f.append(q[::-1] if flip else q)
    return f


def rect_uv(M, K, box, wrap=True, extra=0):
    """UVs for grid_faces laid out in a rectangle of the shoe texture (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    out = []
    w = M if wrap else M - 1
    for i in range(K - 1):
        for j in range(w):
            a, b = x0 + (x1 - x0) * j / w, x0 + (x1 - x0) * (j + 1) / w
            c, d = y0 + (y1 - y0) * i / (K - 1), y0 + (y1 - y0) * (i + 1) / (K - 1)
            out.append(((a, c), (b, c), (b, d), (a, d)))
    return out


BOX = dict(
    upper=(0.002, 0.462, 0.998, 0.998),
    lining=(0.002, 0.402, 0.998, 0.456),
    sole=(0.002, 0.222, 0.998, 0.396),
    bottom=(0.004, 0.004, 0.500, 0.214),
    tongue=(0.520, 0.004, 0.680, 0.214),
    laces=(0.700, 0.004, 0.840, 0.214),
    sock=(0.860, 0.004, 0.996, 0.214),
)


def lace_tubes(P, rows=6):
    """Flat laces across the throat, from eyelet to eyelet."""
    M = P.shape[1]
    top = P[-1]
    left = top[: M // 2]
    curves = []
    ys = np.linspace(-0.116, -0.040, rows)
    for i, y in enumerate(ys):
        a = left[np.argmin(np.abs(left[:, 1] - y) + (left[:, 1] > 0) * 9)]
        rest = top[M // 2 :]
        b = rest[np.argmin(np.abs(rest[:, 1] - y) + (rest[:, 1] > 0) * 9)]
        out = np.array([0.010, 0, -0.0035])
        a2, b2 = a + out, b + out * [-1, 1, 1]
        mid = (a + b) / 2 + [0, 0, 0.0065]
        curves.append(
            np.array(
                [
                    a2 - [0, 0, 0.003],
                    a2 + [-0.002, 0, 0.003],
                    a + [0, 0, 0.0045],
                    mid,
                    b + [0, 0, 0.0045],
                    b2 + [0.002, 0, 0.003],
                    b2 - [0, 0, 0.003],
                ]
            )
        )
    return curves


def ribbon(ctrl, width, thick, n=20, up=(0, 0, 1)):
    k = len(ctrl)
    t = np.linspace(0, k - 1, n)
    p = np.stack([np.interp(t, np.arange(k), ctrl[:, i]) for i in range(3)], 1)
    for _ in range(3):
        p[1:-1] = (p[:-2] + p[2:] + 2 * p[1:-1]) / 4
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.cross(d, np.array(up))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    nn = np.cross(side, d)
    ring = [(1, 0), (0.8, 0.8), (0, 1), (-0.8, 0.8), (-1, 0), (-0.8, -0.8), (0, -1), (0.8, -0.8)]
    v = np.array([[p[i] + side[i] * a * width / 2 + nn[i] * b * thick / 2 for a, b in ring] for i in range(n)]).reshape(-1, 3)
    return v, grid_faces(8, n)


def tongue(K=18, W=11):
    v = []
    for i in range(K):
        t = i / (K - 1)
        y = -0.128 + 0.098 * t
        z = 0.083 + 0.043 * t**1.1
        if t > 0.85:
            y += 0.004 * (t - 0.85) / 0.15
        w = np.interp(t, [0, 0.3, 1], [0.010, 0.017, 0.027])
        for j in range(W):
            s = j / (W - 1) * 2 - 1
            v.append((s * w, y + 0.006 * s * s, z - 0.010 * s * s + 0.0015 * (1 - s**4)))
    v = np.array(v)
    f = [(i * W + j, i * W + j + 1, (i + 1) * W + j + 1, (i + 1) * W + j) for i in range(K - 1) for j in range(W - 1)]
    return v, f


def sock(M=40):
    """What shows between the shoe and the hem: a white ribbed sock around the ankle."""
    rings = []
    for z, rx, ry, cy in (
        (0.085, 0.031, 0.040, 0.004),
        (0.110, 0.029, 0.038, 0.002),
        (0.14, 0.028, 0.040, 0.000),
        (0.18, 0.030, 0.042, 0.000),
        (0.22, 0.034, 0.047, 0.001),
    ):
        a = np.linspace(0, 2 * np.pi, M, endpoint=False)
        rings.append(np.c_[np.cos(a) * rx, np.sin(a) * ry + cy, np.full(M, z)])
    v = np.array(rings).reshape(-1, 3)
    return v, grid_faces(M, len(rings))


def make(name, side, origin, M=112, K=26, detail=True, splay=0.0):
    """One shoe standing on the ground under the foot. Returns the object; panels tell the parts apart."""
    parts = []
    P = upper(M, K, detail)
    parts.append(("upper", P.reshape(-1, 3), grid_faces(M, K), rect_uv(M, K, BOX["upper"])))
    # The leather turns inside at the opening.
    lip = np.stack(
        [P[-1], P[-1] * [0.90, 0.97, 1] + [0, 0, 0.0010], P[-1] * [0.84, 0.94, 1] - [0, 0, 0.012], P[-1] * [0.80, 0.92, 1] - [0, 0, 0.035]]
    )
    parts.append(("lining", lip.reshape(-1, 3), grid_faces(M, 4), rect_uv(M, 4, BOX["lining"])))
    S = sole(M)
    f = grid_faces(M, len(S))
    f.append(tuple(range(M))[::-1])
    b = BOX["bottom"]
    flat = lambda p: (b[0] + (p[1] + 0.24) / 0.31 * (b[2] - b[0]), b[1] + (p[0] + 0.06) / 0.125 * (b[3] - b[1]))
    parts.append(("sole", S.reshape(-1, 3), f, rect_uv(M, len(S), BOX["sole"]) + [[flat(S[0][j]) for j in range(M)][::-1]]))
    tv, tf = tongue()
    parts.append(("tongue", tv, tf, rect_uv(11, 18, BOX["tongue"], wrap=False)))
    n_lace = 20 if detail else 11
    for c in lace_tubes(P):
        lv, lf = ribbon(c, 0.0075, 0.0022, n_lace)
        parts.append(("laces", lv, lf, rect_uv(8, n_lace, BOX["laces"])))
    sv, sf = sock(40 if detail else 18)
    parts.append(("sock", sv, sf, rect_uv(40 if detail else 18, 5, BOX["sock"])))
    V, F, T, UV, n = [], [], [], [], 0
    names = ["upper", "lining", "sole", "tongue", "laces", "sock"]
    for tag, v, fc, uv in parts:
        V.append(v)
        F += [tuple(i + n for i in q) for q in fc]
        T += [names.index(tag)] * len(fc)
        UV += uv if side == "l" else [q[::-1] for q in uv]
        n += len(v)
    V = np.vstack(V)
    if side == "r":
        V = V * [-1, 1, 1]
        F = [q[::-1] for q in F]
    a = splay if side == "l" else -splay
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    o = new_mesh(name, V @ R.T + np.asarray(origin), F)
    u = o.data.uv_layers.new(name="UVMap")
    u.data.foreach_set("uv", np.array([c for q in UV for c in q], np.float32).ravel())
    at = o.data.attributes.new("panel", "INT", "FACE")
    at.data.foreach_set("value", T)
    o["panels"] = ",".join(names)
    shade_smooth(o)
    activate(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if side == "l":
        bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    return o
