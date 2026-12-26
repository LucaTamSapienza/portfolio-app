"""Open face helmet, warm ivory, a few years of city on it. Clear visor on its own pivot. Built on the rest-pose head."""

from common import *
import hardware as hw
from shoes import grid_faces, step
from mathutils.bvhtree import BVHTree

C = np.array([0, -0.047, 1.712])
A = np.array([0.1215, 0.1395, 0.1300])  # half width, half length, height above the centre
PIVOT_Z, PIVOT_Y = 1.722, -0.060


def edge(phi):
    """Height of the rim. phi 0 looks forward, pi is the nape."""
    a = np.abs((phi + np.pi) % (2 * np.pi) - np.pi)
    x = np.degrees(a)
    pts = [
        (0, 1.768),
        (30, 1.766),
        (44, 1.752),
        (56, 1.712),
        (66, 1.664),
        (78, 1.628),
        (95, 1.612),
        (125, 1.606),
        (155, 1.600),
        (180, 1.598),
    ]
    k, z = zip(*pts)
    return np.interp(x, k, z)


def shell(M, K, grow=0.0, drop=0.0):
    phi = np.linspace(0, 2 * np.pi, M, endpoint=False)
    zed = edge(phi)
    f = np.fft.rfft(zed)
    f[14:] = 0
    zed = np.fft.irfft(f, M) + drop
    P = np.zeros((K, M, 3))
    a, b, h = A + grow
    # Longitude lines measured by angle from the crown; each stops at its own rim height.
    for j in range(M):
        dx, dy = math.sin(phi[j]), -math.cos(phi[j])
        lo = (zed[j] - C[2]) / h
        # Below the middle the shell keeps going almost straight down, then tucks in a little.
        t = np.linspace(0, 1, K)
        th_end = math.acos(max(-1, min(1, lo))) if lo > 0 else math.pi / 2 + (-lo) * 1.0
        th = th_end * t**1.0
        for i, q in enumerate(th):
            if q <= math.pi / 2:
                r, z = math.sin(q) ** 0.94, math.cos(q)
            else:
                u = q - math.pi / 2
                r, z = 1 - 0.22 * u**2 - 0.05 * u, -u
            e = 2.25
            s = (abs(dx) ** e + abs(dy) ** e) ** (-1 / e)
            back = 1.0 if dy < 0 else 1.0
            P[i, j] = C + np.array([dx * s * r * a, dy * s * r * b * back, z * h])
    return P, phi


def build(detail=2):
    shell_parts, rubber, liner = hw.Parts(), hw.Parts(), hw.Parts()
    M, K = 64 * detail, 22 * detail
    P, phi = shell(M, K)
    v = P.reshape(-1, 3)
    f = grid_faces(M, K)
    uv = []
    for i in range(K - 1):
        for j in range(M):
            a = lambda jj, ii: (
                0.5 + (ii / (K - 1)) * 0.5 * math.sin(2 * math.pi * jj / M),
                0.5 - (ii / (K - 1)) * 0.5 * math.cos(2 * math.pi * jj / M),
            )
            uv.append((a(j, i), a(j + 1, i), a(j + 1, i + 1), a(j, i + 1)))
    shell_parts.add(v, f, uv, "helmet_shell")
    rim = P[-1]
    # Rubber edging: a soft U that grips the rim.
    out = np.c_[np.sin(phi), -np.cos(phi), np.zeros(M)]
    prof = [
        (0.0042, 0.0065),
        (0.0048, 0.0),
        (0.0030, -0.0040),
        (-0.0010, -0.0050),
        (-0.0060, -0.0030),
        (-0.0070, 0.0030),
        (-0.0060, 0.0080),
        (0.0010, 0.0085),
    ]
    d = np.roll(rim, -1, 0) - np.roll(rim, 1, 0)
    rubber.add(
        *hw.sweep(rim, np.array([0, 0, 1.0]) * 1.0 + out * 0, [(-a if False else a, b) for a, b in prof], closed=True), "helmet_rubber"
    )
    # Liner: what the eye finds inside the rim, dark brushed fabric, with cheek pads.
    I, _ = shell(48, 14, grow=-0.0075, drop=0.004)
    J, _ = shell(48, 14, grow=-0.027, drop=0.012)
    ring = np.stack([I[-1], I[-1] * 0.55 + J[-1] * 0.45 - [0, 0, 0.010], J[-1] - [0, 0, 0.004], J[-2], J[-3], J[-5], J[-8]])
    liner.add(ring.reshape(-1, 3), grid_faces(48, 7), "liner")
    # Pivots, vents, strap keeper at the back.
    tree = BVHTree.FromPolygons([tuple(p) for p in v], f)
    for sg in (1, -1):
        h = tree.ray_cast(Vector((sg * 0.3, PIVOT_Y, PIVOT_Z)), Vector((-sg, 0, 0)))
        n = np.array(h[1]) * (1 if h[1].x * sg > 0 else -1)
        p = np.array(h[0])
        for r, t in ((0.0155, 0.0050), (0.0060, 0.0066)):
            a = np.linspace(0, 2 * np.pi, 20 * detail, endpoint=False)
            u = np.cross(n, [0, 0, 1.0])
            u /= np.linalg.norm(u)
            w = np.cross(n, u)
            c = lambda rr, tt: p + n * tt + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) * rr
            rr = np.vstack([c(r, -0.003), c(r, t - 0.0010), c(r - 0.0010, t), c(r * 0.3, t)])
            m = 20 * detail
            shell_parts.add(rr, grid_faces(m, 4) + [tuple(range(3 * m, 4 * m))], "helmet_rubber")
    h = tree.ray_cast(Vector((0, 0.3, 1.655)), Vector((0, -1, 0)))
    p, n = np.array(h[0]), np.array([0, 1.0, 0.0])
    strap = np.array(
        [
            p + n * k + np.array([0, 0, z])
            for k, z in (
                (0.0005, 0.024),
                (0.0022, 0.021),
                (0.0046, 0.012),
                (0.0050, 0.0),
                (0.0046, -0.012),
                (0.0022, -0.021),
                (0.0005, -0.024),
            )
        ]
    )
    shell_parts.add(*hw.webbing(hw.smooth_path(strap, 18, 1), n, 0.017, 0.0018), "strap")
    shell_parts.add(
        *hw.tube(
            strap[:1] * 0
            + np.array(
                [p + n * 0.0050 + [math.cos(t) * 0.0045, 0.0008, math.sin(t) * 0.0045 - 0.012] for t in np.linspace(0, 2 * np.pi, 13)[:-1]]
            ),
            0.0014,
            up=(0, 1, 0),
            k=6,
            closed=True,
        ),
        "zip",
    )
    # Chin strap, from both cheeks under the jaw.
    t = np.linspace(-1, 1, 41)
    y = -0.075 - 0.035 * (1 - t**2)
    z = 1.588 + 0.060 * np.abs(t) ** 2.4
    x = 0.098 * np.sign(t) * np.abs(t) ** 0.8
    path = np.c_[x, y, z]
    up = np.c_[x * 6, np.full(41, -0.25), -(1 - np.abs(t)) - 0.05]
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    shell_parts.add(*hw.webbing(path, up, 0.020, 0.0020), "strap")
    b = 30
    hw.buckle(shell_parts, path[b] + up[b] * 0.003, path[b + 1] - path[b - 1], up[b], 0.020)
    # Visor: clear bubble, hinged on the pivots.
    vis = hw.Parts()
    m, k = 40 * detail, 14 * detail
    a = np.linspace(-1.50, 1.50, m)
    narrow = step(np.abs(a), 0.90, 1.50)  # the sides taper down to the hinge
    V = []
    for i in range(k):
        q = i / (k - 1)
        z = 1.778 - 0.150 * q
        bow = 1 + 0.085 * math.sin(math.pi * min(1, q * 0.9 + 0.08))
        V.append(
            np.c_[
                np.sin(a) * (A[0] + 0.0085) * (1 + 0.0 * q),
                C[1] - np.cos(a) * (A[1] + 0.010) * (1 + (bow - 1) * (1 - narrow)) - 0.004,
                z * (1 - narrow) + (PIVOT_Z + 0.015 * (1 - 2 * q)) * narrow,
            ]
        )
    V = np.array(V)
    thick = np.concatenate([V, V[::-1] * 1.0], 0)
    n = np.zeros_like(V)
    n[..., 0], n[..., 1] = np.sin(a), -np.cos(a)
    thick = np.concatenate([V + n * 0.0010, (V - n * 0.0010)[::-1]], 0)
    fc = []
    kk = 2 * k
    for i in range(kk):
        for j in range(m - 1):
            fc.append((i * m + j, ((i + 1) % kk) * m + j, ((i + 1) % kk) * m + j + 1, i * m + j + 1))
    fc += [tuple(i * m for i in range(kk)), tuple(i * m + m - 1 for i in range(kk))[::-1]]
    vis.add(thick.reshape(-1, 3), fc, "visor")
    vis.add(*hw.tube(V[-1] + [0, 0, 0], 0.0022, k=6), "helmet_rubber")
    vis.add(*hw.tube(V[0] + [0, 0, 0], 0.0016, k=6), "helmet_rubber")
    helmet = hw.Parts()
    for part in (shell_parts, rubber, liner):
        pass
    o1 = shell_parts.build("helmet")
    o2, o3 = rubber.build("helmet_edge"), liner.build("helmet_liner")
    activate(o1)
    o2.select_set(True)
    o3.select_set(True)
    bpy.ops.object.join()
    visor = vis.build("visor")
    piv = Vector((0, PIVOT_Y, PIVOT_Z))
    visor.data.transform(Matrix.Translation(-piv))
    visor.location = piv
    for o in (o1, visor):
        activate(o)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    return o1, visor


VISOR_UP = -62.0  # degrees about X, raised over the crown
