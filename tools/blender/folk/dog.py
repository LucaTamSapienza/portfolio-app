"""A dog of no particular breed, and how he walks.
   blender -b --factory-startup -P tools/blender/folk/dog.py -- <cast dir> <moves dir>
Balls and cones melted together, thinned, hung on eighteen bones. Same files as people: rest pose and weights in one, moves in the other."""

import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

A = sys.argv[sys.argv.index("--") + 1 :]
OUT, MOV = A
tau = 2 * math.pi
J = np.array(
    [(0, 0.20, 0.42), (0, -0.02, 0.43), (0, -0.20, 0.465), (0, -0.285, 0.60), (0, 0.265, 0.445), (0, 0.36, 0.50)]
    + [q for s in (1, -1) for q in ((s * 0.06, -0.165, 0.36), (s * 0.068, -0.125, 0.235), (s * 0.068, -0.15, 0.075))]
    + [q for s in (1, -1) for q in ((s * 0.058, 0.19, 0.38), (s * 0.072, 0.105, 0.235), (s * 0.068, 0.235, 0.125))],
    float,
)
PARENT = [-1, 0, 1, 2, 0, 4, 1, 6, 7, 1, 9, 10, 0, 12, 13, 0, 15, 16]
END = {
    8: (0.068, -0.185, 0.012),
    11: (-0.068, -0.185, 0.012),
    14: (0.068, 0.195, 0.012),
    17: (-0.068, 0.195, 0.012),
    3: (0, -0.46, 0.575),
    5: (0, 0.43, 0.58),
}
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = []


def rod(pts, ks=None):
    """A chain of balls: x, y, z, radius (side), radius (up)."""
    P = np.array(pts, float)
    t = np.linspace(0, len(P) - 1, (len(P) - 1) * 9 + 1)
    Q = np.stack([np.interp(t, np.arange(len(P)), P[:, i]) for i in range(5)], 1)
    for x, y, z, a, b in Q:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        me = bpy.data.meshes.new("b")
        [setattr(v, "co", Vector((v.co.x * a + x, v.co.y * (a + b) / 2 + y, v.co.z * b + z))) for v in bm.verts]
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("b", me)
        bpy.context.scene.collection.objects.link(o)
        parts.append(o)


rod(
    [
        (0, 0.235, 0.425, 0.062, 0.070),
        (0, 0.13, 0.415, 0.078, 0.085),
        (0, 0.0, 0.395, 0.088, 0.108),
        (0, -0.12, 0.39, 0.088, 0.118),
        (0, -0.20, 0.43, 0.066, 0.092),
    ]
)  # barrel: deep in front, tucked up behind
rod([(0, -0.18, 0.47, 0.058, 0.072), (0, -0.25, 0.555, 0.046, 0.052), (0, -0.29, 0.605, 0.050, 0.050)])  # neck
rod(
    [(0, -0.300, 0.625, 0.056, 0.054), (0, -0.345, 0.615, 0.046, 0.046), (0, -0.40, 0.592, 0.027, 0.029), (0, -0.452, 0.582, 0.021, 0.022)]
)  # skull and muzzle
rod([(0, 0.27, 0.445, 0.022, 0.022), (0, 0.36, 0.50, 0.019, 0.019), (0, 0.425, 0.575, 0.012, 0.012)])  # tail, up: good mood
for s in (1, -1):
    rod(
        [
            (s * 0.052, -0.165, 0.39, 0.040, 0.062),
            (s * 0.066, -0.13, 0.245, 0.028, 0.034),
            (s * 0.068, -0.142, 0.15, 0.017, 0.019),
            (s * 0.068, -0.150, 0.075, 0.016, 0.018),
            (s * 0.068, -0.165, 0.025, 0.021, 0.018),
            (s * 0.068, -0.19, 0.018, 0.020, 0.015),
        ]
    )
    rod(
        [
            (s * 0.050, 0.20, 0.39, 0.044, 0.070),
            (s * 0.066, 0.135, 0.285, 0.040, 0.052),
            (s * 0.072, 0.12, 0.235, 0.029, 0.034),
            (s * 0.069, 0.20, 0.165, 0.017, 0.021),
            (s * 0.068, 0.236, 0.115, 0.014, 0.016),
            (s * 0.068, 0.222, 0.045, 0.016, 0.017),
            (s * 0.068, 0.195, 0.018, 0.020, 0.015),
        ]
    )
    rod(
        [(s * 0.050, -0.285, 0.662, 0.010, 0.012), (s * 0.068, -0.292, 0.640, 0.008, 0.022), (s * 0.076, -0.300, 0.600, 0.006, 0.014)]
    )  # ears that gave up
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
o = bpy.context.view_layer.objects.active
m = o.modifiers.new("r", "REMESH")
m.mode = "VOXEL"
m.voxel_size = 0.0065
m = o.modifiers.new("s", "SMOOTH")
m.iterations = 4
m.factor = 0.5
full = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
out = {}


def seg(V, a, b):
    d = b - a
    t = np.clip(((V - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(V - a - t[:, None] * d, axis=1)


kids = {i: [k for k, p in enumerate(PARENT) if p == i] for i in range(18)}
for L, tris in enumerate((1500, 520)):
    q = bpy.data.objects.new("q", full.copy())
    bpy.context.scene.collection.objects.link(q)
    full.calc_loop_triangles()
    d = q.modifiers.new("d", "DECIMATE")
    d.ratio = tris / len(full.loop_triangles)
    d.use_collapse_triangulate = True
    me = q.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    V = np.array([v.co for v in me.vertices])
    F = np.array([t.vertices for t in me.loop_triangles])
    N = np.array([v.normal for v in me.vertices])
    W = np.zeros((len(V), 18))
    for b in range(18):
        ends = [np.array(END[b])] if b in END else [J[k] for k in (kids[b] if b > 1 else {0: [1, 4], 1: [2]}[b])]
        dist = np.min([seg(V, J[b], e) for e in ends], 0)
        r = 0.055 if b < 2 else 0.035 if b < 4 else 0.012
        W[:, b] = np.exp(-np.maximum(dist - r, 0) * 75)
    side = np.where(V[:, 0] > 0, 1, -1)
    for b, s, lo in (
        (6, 1, 0.40),
        (7, 1, 9),
        (8, 1, 9),
        (9, -1, 0.40),
        (10, -1, 9),
        (11, -1, 9),
        (12, 1, 0.42),
        (13, 1, 9),
        (14, 1, 9),
        (15, -1, 0.42),
        (16, -1, 9),
        (17, -1, 9),
    ):
        W[side != s, b] = 0
        W[V[:, 2] > lo, b] *= 0.2
    low = V[:, 2] < 0.25
    W[np.ix_(low, [0, 1, 2, 3, 4, 5])] *= 0.02
    W **= 3
    o4 = np.argsort(-W, axis=1)[:, :4]
    w = np.take_along_axis(W, o4, 1)
    w /= w.sum(1, keepdims=True)
    # a coat of two colours, a dark nose, and the light that does not get under him
    tr = BVHTree.FromPolygons(V.tolist(), F.tolist())
    r0 = np.random.default_rng(3)
    D = r0.normal(size=(32, 3))
    D /= np.linalg.norm(D, axis=1)[:, None]
    ao = np.array(
        [
            1 - np.mean([tr.ray_cast(Vector(v + n * 0.003), Vector(x * np.sign(x @ n)), 0.22)[0] is not None for x in D])
            for v, n in zip(V, N)
        ]
    )
    belly = np.clip((0.40 - V[:, 2]) / 0.10, 0, 1) * (np.abs(N[:, 2]) < 2)
    reg = np.zeros(len(V), int)
    white = (V[:, 2] < 0.11) | ((V[:, 1] < -0.17) & (V[:, 2] < 0.47) & (N[:, 1] < -0.2)) | ((V[:, 1] > 0.40) & (V[:, 2] > 0.53))
    reg[white] = 1
    nose = np.linalg.norm(V - [0, -0.474, 0.588], axis=1) < 0.017
    eye = np.min([np.linalg.norm(V - [s * 0.036, -0.355, 0.636], axis=1) for s in (1, -1)], 0) < 0.012
    reg[nose | eye] = 2
    ear = (np.abs(V[:, 0]) > 0.058) & (V[:, 2] > 0.57)
    sh = (0.35 + 0.65 * ao) * (1 + 0.10 * r0.normal(size=len(V))) * np.where(ear, 0.62, 1)
    out.update(
        {f"V{L}": V, f"N{L}": N, f"F{L}": F, f"R{L}": reg, f"S{L}": np.clip(sh, 0.06, 1.9)[:, None] * np.ones(3), f"J{L}": o4, f"W{L}": w}
    )
    print("CAST dog lod", L, len(F), "triangles")
np.savez_compressed(f"{OUT}/dog.npz", H=J, parent=np.array(PARENT), tall=0.66, **out)


# ---- moves: everything turns round the axis that goes from one side to the other, but the head and the tail
def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def solve(f):
    """f: body pitch, height, chest pitch, neck and head rotations, tail, and for each foot where it is and how much the last joint folds."""
    R = [np.eye(3)] * 18
    P = np.zeros((18, 3))
    P[0] = J[0] + [f.get("x", 0), 0, f["up"]]
    R[0] = rx(f["pitch"])
    R[1] = rx(f["pitch"] + f.get("chest", 0))
    R[2] = rx(f["neck"]) @ rz(f.get("look", 0) * 0.4)
    R[3] = rz(f.get("look", 0)) @ rx(f["head"])
    R[4] = rz(f["wag"] * 0.5) @ rx(f["pitch"] - f.get("tail", 0))
    R[5] = rz(f["wag"]) @ rx(f["pitch"] - 1.4 * f.get("tail", 0))
    for b in range(1, 6):
        p = PARENT[b]
        P[b] = P[p] + R[p] @ (J[b] - J[p])
    for leg, (dy, dz, fold) in f["feet"].items():
        a, b, c = leg, leg + 1, leg + 2
        p = PARENT[a]
        P[a] = P[p] + R[p] @ (J[a] - J[p])
        tip = np.array(END[c]) + [0, dy, dz]
        R[c] = rx(fold)
        t = tip - R[c] @ (np.array(END[c]) - J[c])
        l1, l2 = np.linalg.norm((J[b] - J[a])[1:]), np.linalg.norm((J[c] - J[b])[1:])
        v = (t - P[a])[1:]
        d = min(np.linalg.norm(v), (l1 + l2) * 0.998)
        base = math.atan2(v[1], v[0])
        k = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
        s = 1 if leg < 12 else -1
        ang = base + s * k
        knee = P[a][1:] + l1 * np.array([math.cos(ang), math.sin(ang)])
        r1 = (J[b] - J[a])[1:]
        r2 = (J[c] - J[b])[1:]
        e = P[a][1:] + v / np.linalg.norm(v) * d - knee
        R[a] = rx(ang - math.atan2(r1[1], r1[0]))
        R[b] = rx(math.atan2(e[1], e[0]) - math.atan2(r2[1], r2[0]))
        P[b] = P[a] + R[a] @ (J[b] - J[a])
        P[c] = P[b] + R[b] @ (J[c] - J[b])
    return [list(Matrix(r.tolist()).to_quaternion()) for r in R], P[0] - J[0]


def save(name, fr, fps, stride=0.0):
    Q = np.array([f[0] for f in fr])
    [Q[i].__setitem__(slice(None), np.where((Q[i] * Q[i - 1]).sum(1)[:, None] < 0, -Q[i], Q[i])) for i in range(1, len(Q))]
    np.savez_compressed(f"{MOV}/{name}.npz", Q=Q, P=np.array([f[1] for f in fr]), fps=fps, stride=stride)
    print("MOVE", name, len(fr))


STEP = 0.46


def step(t, duty=0.62):
    """One foot: on the ground it goes back at the speed of the road, in the air it comes forward."""
    t %= 1
    if t < duty:
        return (-0.5 + t / duty) * STEP * duty, 0.0, 0.25 * max(0, t / duty - 0.75) * 4 * 0.9
    u = (t - duty) / (1 - duty)
    e = u * u * (3 - 2 * u)
    return (0.5 - e) * STEP * duty, 0.055 * math.sin(math.pi * u), 0.9 * math.sin(math.pi * min(1, u * 1.15 + 0.12))


def walk(t, nose=0.0):
    ph = {12: 0.0, 6: 0.22, 15: 0.5, 9: 0.72}
    feet = {}
    for leg, p in ph.items():
        y, z, f = step(t + p)
        feet[leg] = (y, z, f * (1 if leg < 12 else 0.8))
    b = math.sin(tau * 2 * t)
    return solve(
        dict(
            up=0.004 * b - 0.006,
            pitch=0.018 * math.sin(tau * 2 * t + 1),
            x=0.006 * math.sin(tau * t),
            neck=0.05 * b + 0.95 * nose,
            head=-0.04 * b + 0.55 * nose,
            wag=0.42 * math.sin(tau * 2 * t),
            tail=0.1,
            look=0.06 * math.sin(tau * t),
            feet=feet,
        )
    )


save("dog_walk", [walk(i / 16) for i in range(16)], 24, STEP)
still = {k: (0.0, 0.0, 0.0) for k in (6, 9, 12, 15)}
mix = lambda a, b, x: min(1, max(0, (x - a) / (b - a)))
save(
    "dog_wait",
    [
        solve(
            dict(
                up=-0.006,
                pitch=0,
                neck=0.05 + 1.05 * g,
                head=0.02 + 0.75 * g + 0.05 * math.sin(tau * 9 * t) * g,
                wag=0.55 * math.sin(tau * 14 * t) * (1 - 0.6 * g),
                tail=0.15 - 0.3 * g,
                look=0.55 * math.sin(tau * t + 1) * (1 - g),
                feet=still,
            )
        )
        for t in np.arange(84) / 84
        for g in [min(mix(0.42, 0.52, t), 1 - mix(0.78, 0.90, t))]
    ],
    12,
)
