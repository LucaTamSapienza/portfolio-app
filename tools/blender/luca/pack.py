"""The backpack: black ballistic nylon, zip open at the top because a cat lives in it.

Local space: origin at the top of the back panel, -Y towards Luca's back, +Y towards whoever follows, Z up."""

from common import *
from patterns import Grid, resample_open
from shoes import step, noise2

H = 0.435  # height of the body
CELL = 0.0085
PLACE = dict(ride=(Vector((0, 0.233, 1.392)), 16.5), walk=(Vector((0, 0.064, 1.540)), 1.5))


def matrix(which="ride"):
    p, tilt = PLACE[which]
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(tilt), 4, "X")


def section(t):
    """Half width, front depth, squareness at t = 0 bottom .. 1 top. The back panel stays at y = 0."""
    w = np.interp(t, [0, 0.06, 0.2, 0.5, 0.8, 1], [0.136, 0.150, 0.157, 0.156, 0.146, 0.131])
    d = np.interp(t, [0, 0.06, 0.2, 0.5, 0.8, 1], [0.145, 0.164, 0.176, 0.176, 0.178, 0.176])
    e = np.interp(t, [0, 0.3, 0.8, 1], [4.2, 3.8, 3.2, 2.7])
    return w, d, e


def ring(t, n):
    w, d, e = section(t)
    a = np.linspace(0, 2 * np.pi, 720, endpoint=False) - np.pi / 2  # start at the middle of the back panel
    c, s = np.cos(a), np.sin(a)
    r = (np.abs(c) ** e + np.abs(s) ** e) ** (-1 / e)
    p = np.c_[c * r * w, s * r * d / 2 + d / 2, np.zeros(720)]
    q = np.vstack([p, p[:1]])
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    k = np.linspace(0, l[-1], n, endpoint=False)
    return np.stack([np.interp(k, l, q[:, i]) for i in range(3)], 1)


def rim_height(p):
    """The open mouth: high behind Luca's neck, sagging where the paws lean, lowest at the two zip ends."""
    y = p[:, 1] / 0.176
    side = np.exp(-(((y - 0.42) / 0.20) ** 2))
    return 0.012 * (1 - step(y, 0.1, 0.4)) - 0.030 * side * step(np.abs(p[:, 0]), 0.08, 0.125) - 0.014 * step(y, 0.75, 1.0)


def build(cell=CELL):
    g = Grid()
    N = int(round(0.90 / cell / 4)) * 4
    R = int(round(H / cell))
    rings = []
    for i in range(R + 1):
        t = i / R
        p = ring(t, N)
        p[:, 2] = -H + H * t
        k = step(np.full(N, t), 0.72, 1.0)
        p[:, 2] += rim_height(p) * k
        ids = g.ring(p)
        if rings:
            for j in range(N):
                b = (j + 1) % N
                x0, y0 = j * cell, i * cell
                g.quad(
                    rings[-1][j], rings[-1][b], ids[b], ids[j], ((x0, y0 - cell), (x0 + cell, y0 - cell), (x0 + cell, y0), (x0, y0)), "body"
                )
        rings.append(ids)
    # Facing: a hem folded inside the mouth, so the edge has thickness and the inside is not a paper-thin sheet.
    inner = []
    top = np.array([g.v[i] for i in rings[-1]])
    cen = top.mean(0)
    # Bottom: a grid of shrinking rings.
    prev = rings[0]
    base = np.array([g.v[i] for i in rings[0]])
    c0 = np.array([0, 0.078, -H - 0.004])
    K = int(round(0.075 / cell))
    for i in range(1, K + 1):
        k = 1 - i / (K + 1)
        p = c0 + (base - c0) * k
        p[:, 2] = -H - 0.004 * (1 - k**3)
        ids = g.ring(p)
        for j in range(N):
            b = (j + 1) % N
            uv = tuple((g.v[q][0] + 2.0, g.v[q][1]) for q in (ids[j], ids[b], prev[b], prev[j]))
            g.quad(ids[j], ids[b], prev[b], prev[j], uv, "bottom")
        prev = ids
    mid = g.add(c0)
    for j in range(0, N, 2):
        a, b, c = prev[j], prev[(j + 1) % N], prev[(j + 2) % N]
        g.quad(mid, c, b, a, tuple((g.v[q][0] + 2.0, g.v[q][1]) for q in (mid, c, b, a)), "bottom")
    # Front pocket: its own piece of cloth, sewn along the border, fuller than the wall behind it.
    mid_col = N // 2
    hw = int(round(0.122 / cell))
    r0, r1 = int(round(0.030 / cell)), int(round(0.262 / cell))
    cols = list(range(mid_col - hw, mid_col + hw + 1))
    pocket = []
    for i in range(r0, r1 + 1):
        row = []
        v = (i - r0) / (r1 - r0)
        for q, j in enumerate(cols):
            u = (q / (len(cols) - 1)) * 2 - 1
            edge = i in (r0, r1) or q in (0, len(cols) - 1)
            base_id = rings[i][j % N]
            if edge:
                row.append(base_id)
                continue
            b = np.array(g.v[base_id])
            lift = 0.040 * (1 - abs(u) ** 5) * min(1, v * 5) * min(1, (1 - v) * 3.2) ** 0.8
            row.append(g.add(b + np.array([0, 1, 0]) * lift + np.array([u * 0.006 * (1 - abs(u) ** 6), 0, -0.008 * math.sin(math.pi * v)])))
        pocket.append(row)
    for i in range(1, len(pocket)):
        for q in range(len(cols) - 1):
            x0, y0 = 1.0 + q * cell, i * cell
            g.quad(
                pocket[i - 1][q],
                pocket[i - 1][q + 1],
                pocket[i][q + 1],
                pocket[i][q],
                ((x0, y0 - cell), (x0 + cell, y0 - cell), (x0 + cell, y0), (x0, y0)),
                "pocket",
            )
    o = g.build("pack", ["body", "bottom", "pocket"])
    return o, dict(rings=rings, pocket=pocket, cols=cols, N=N, R=R, cell=cell, r0=r0, r1=r1)


def contents():
    """What is inside: a folded jumper at the bottom, a cat above it. They hold the cloth up from within."""
    parts = []
    for loc, sc in (
        ((0, 0.083, -0.345), (0.140, 0.076, 0.085)),
        ((0.014, 0.086, -0.215), (0.126, 0.074, 0.125)),
        ((0, 0.088, -0.085), (0.105, 0.068, 0.080)),
        ((0.095, 0.08, -0.355), (0.052, 0.058, 0.065)),
        ((-0.088, 0.09, -0.30), (0.060, 0.064, 0.085)),
        ((0.03, 0.195, -0.335), (0.070, 0.017, 0.052)),
    ):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=loc)
        o = bpy.context.object
        o.scale = sc
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.name = "stuff"
        parts.append(o)
    return parts
