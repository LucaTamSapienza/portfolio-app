# The fist that has not let go of the spear. It was built bone by bone before, and looked it: this is the hand of a woman who was
# holding a pencil, scanned to a tenth of a millimetre, turned into her other hand, opened from a pencil to a spear, and broken at the wrist.
#   blender -b --factory-startup -P hand.py -- <pencil hands.glb, or the .npz of one of them> <work> [voxel]
# Writes hand_high.npz, in Blender's axes, where the spear of plan.py goes through it. Then fist.py.
import bpy, bmesh, sys, os, numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from plan import *

src, W, *r = sys.argv[sys.argv.index("--") + 1 :]
VOX = float(r[0]) if r else 0.0095
rng = np.random.default_rng(23)
WHICH = "Default_OBJ.003"
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene


def points(me):
    a = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3).astype(float)


def faces(me):
    me.calc_loop_triangles()
    a = np.empty(len(me.loop_triangles) * 3, "i4")
    me.loop_triangles.foreach_get("vertices", a)
    return a.reshape(-1, 3)


def body(P, I):
    me = bpy.data.meshes.new("hand")
    me.from_pydata(P.tolist(), [], I.tolist())
    o = bpy.data.objects.new("hand", me)
    S.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    return o


if src.endswith(".npz"):
    d = np.load(src)
    P, I = d["P"].astype(float), d["I"]
else:
    bpy.ops.import_scene.gltf(filepath=src)
    P, I, n = [], [], 0
    for o in [o for o in S.objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name == WHICH]:
        M = np.array(o.matrix_world)
        q = points(o.data) @ M[:3, :3].T + M[:3, 3]
        P.append(q)
        I.append(faces(o.data) + n)
        n += len(q)
    [bpy.data.objects.remove(o) for o in list(S.objects)]
    P, I = np.vstack(P), np.vstack(I)
    _, a, inv = np.unique(np.round(P * 200).astype("i8"), axis=0, return_index=True, return_inverse=True)
    P, I = P[a], inv.reshape(-1)[I]
    I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]

# ---- the pencil: its two ends stick out, and between them it is a straight line. Millimetres
c = P.mean(0)
far = np.argsort(-np.linalg.norm(P - c, axis=1))[:150]
a = P[far[0]]
b = P[np.argmax(np.linalg.norm(P - a, axis=1))]
for _ in range(12):
    ax = unit(b - a)
    q = P - a
    h = q @ ax
    rad = np.linalg.norm(q - np.outer(h, ax), axis=1)
    L = h.max()
    on = (rad < 6) & ((h < L * 0.17) | (h > L * 0.86)) & (h > 3) & (h < L - 14)
    lo, hi = P[on & (h < L / 2)].mean(0), P[on & (h > L / 2)].mean(0)
    a = lo + unit(hi - lo) * (h.min() - (lo - a) @ ax)
    b = hi
q = P - lo
h = q @ ax
rad = np.linalg.norm(q - np.outer(h, ax), axis=1)
R0 = np.percentile(rad[on], 90)
print("PENCIL radius", R0.round(2), "length", L.round(1), "axis", ax.round(3))

# ---- in its own frame: z along the shaft towards the thumb, x towards the wrist. A right hand becomes a left one
flesh = rad > R0 * 1.25
wrist = P[np.argsort(-rad)[:2500]].mean(0)
w = wrist - lo
w -= ax * (w @ ax)
X = unit(w)
mid = (h[flesh].min() + h[flesh].max()) / 2
# the thumb is on the side of the first finger, and the first finger is where the hand is widest away from the little one
Z = ax * float(os.environ.get("THUMB", -1))
Y = np.cross(Z, X)
q = P - lo - ax * mid
p = np.stack([q @ X, q @ Y, q @ Z], 1)
p[:, 1] *= -1
I = I[:, ::-1]
K = SHAFT / GROW * 1000
rr = np.hypot(p[:, 0], p[:, 1])
R1 = R0 * 1.06
# opened like flesh, which gives way but does not shrink: every ring keeps its area. The pencil grows into the spear, and is taken away at the end
p[:, :2] *= np.where(rr < R1, K * 0.97 / R1, np.sqrt(np.maximum(rr**2 + (K * 0.97) ** 2 - R1**2, 0)) / np.maximum(rr, 1e-6))[:, None]
p = p * GROW / 1000


# ---- a marble hand is not hollow: the hole for the shaft was drilled last, and between the fingers and the bronze there is stone
def core(z0, z1, r, n=40, m=26):
    a = np.arange(n) / n * 2 * np.pi
    z = np.linspace(z0, z1, m)
    wob = 1 + 0.035 * np.sin(z[:, None] * 9 + 2 * a) + 0.025 * np.sin(z[:, None] * 23 + 3 * a + 1)
    P = np.stack([np.cos(a)[None] * r * wob, np.sin(a)[None] * r * wob, np.repeat(z[:, None], n, 1)], -1).reshape(-1, 3)
    P = np.vstack([P, [0, 0, z0], [0, 0, z1]])
    F = []
    for i in range(m - 1):
        F += [
            t
            for k in range(n)
            for t in ((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n), (i * n + k, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
        ]
    F += [(m * n, (k + 1) % n, k) for k in range(n)] + [(m * n + 1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n) for k in range(n)]
    return P, np.array(F)


rr = np.hypot(p[:, 0], p[:, 1])
grasp = np.percentile(p[(rr > SHAFT * 1.25) & (rr < SHAFT * 2.0), 2], [1.5, 98.5])
print("GRASP", grasp.round(3))
cP, cF = core(grasp[0] + 0.07, grasp[1] - 0.07, SHAFT * 1.27)
I = np.vstack([I, cF + len(p)])
p = np.vstack([p, cP])

# ---- the wrist breaks: a plane across it, not square, and everything behind it is gone. Closed, then made of one skin
o = body(p, I)
bm = bmesh.new()
bm.from_mesh(o.data)
n = unit(BREAK[1])
at = np.array(BREAK[0])
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=n, clear_outer=True)
rim = [e for e in bm.edges if e.is_boundary]
bmesh.ops.holes_fill(bm, edges=rim, sides=0)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(o.data)
bm.free()
m = o.modifiers.new("skin", "REMESH")
m.mode = "VOXEL"
m.voxel_size = VOX
bpy.ops.object.modifier_apply(modifier="skin")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.separate(type="LOOSE")
bpy.ops.object.mode_set(mode="OBJECT")
al = sorted(bpy.context.selected_objects, key=lambda q: -len(q.data.vertices))
[bpy.data.objects.remove(q) for q in al[1:]]
o = al[0]
bm = bmesh.new()
bm.from_mesh(o.data)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.to_mesh(o.data)
bm.free()
p, I = points(o.data), faces(o.data)
print("SKIN", len(p), p.min(0).round(2), p.max(0).round(2))

E_ = np.unique(np.sort(np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]), 1), axis=0)
deg = np.bincount(E_.ravel(), minlength=len(p)).astype(float)


def soft(v, times):
    v = v.astype(float).copy()
    for _ in range(times):
        s = np.zeros_like(v)
        np.add.at(s, E_[:, 0], v[E_[:, 1]])
        np.add.at(s, E_[:, 1], v[E_[:, 0]])
        v = v * 0.4 + 0.6 * s / (deg[:, None] if v.ndim > 1 else deg)
    return v


def normals(p):
    f = p[I]
    n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
    out = np.zeros_like(p)
    [np.add.at(out, I[:, k], n) for k in range(3)]
    return out / (np.linalg.norm(out, axis=1)[:, None] + 1e-12)


def noise(q, f, seed):
    q = q * f + 31.7 * seed
    i = np.floor(q).astype(np.int64)
    t = q - i
    t = t * t * (3 - 2 * t)
    r = 0
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
        k = i + d
        h = (k[:, 0] * 374761393 + k[:, 1] * 668265263 + k[:, 2] * 1274126177 + seed * 9176) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        h = (h ^ (h >> 16)) / 0xFFFFFFFF
        r = r + h * np.prod(np.where(d, t, 1 - t), axis=1)
    return r * 2 - 1


# ---- a sculptor says it louder than skin does: tendons, knuckles, the folds between the fingers; and the pores of the skin go
p0 = soft(p, 3)
nn = normals(p0)
broad = ((p0 - soft(p0, 90)) * nn).sum(1)
fine = ((p0 - soft(p0, 14)) * nn).sum(1)
lift = np.clip(0.85 * broad + 0.90 * fine, -0.07, 0.045)
p = p0 + nn * soft(lift, 2)[:, None]


# ---- marble does not bend, it snaps: flat faces, a grain, a sharp edge with small bites out of it
def snap(p, at, n, reach, seed, rough=1.0):
    n = unit(n)
    h = (p - at) @ n
    near = np.linalg.norm(p - at, axis=1) < reach
    face = 0.040 * noise(p, 2.6, seed) + 0.024 * noise(p, 7, seed + 1) + 0.013 * noise(p, 19, seed + 2) + 0.0085 * noise(p, 44, seed + 3)
    conch = 0.010 * np.abs(np.sin(9 * np.linalg.norm(p - at - n * 0.1, axis=1) + 3 * noise(p, 2, seed + 4))) ** 3
    over = h - (face - conch) * rough
    k = near & (over > 0)
    q = p.copy()
    q[k] -= np.outer(over[k], n)
    return q, k


done = np.zeros(len(p), bool)


def chip(a, z, deep, tilt, reach, seed):
    # where a ray from the shaft, at this angle and height, comes out of the hand
    a = np.radians(a - TURN_HAND)
    d = np.array([np.cos(a), np.sin(a), 0])
    q = p - [0, 0, z]
    h = q @ d
    k = np.linalg.norm(q - np.outer(h, d), axis=1) < 0.035
    at_ = q[k][np.argmax(h[k])] + [0, 0, z]
    n = unit([d[0], d[1], tilt])
    return at_ - n * deep, n, reach, seed, 0.45


for at_, n_, reach, seed, rough in [(BREAK[0], BREAK[1], 9, 1, 1.0)] + [chip(*c) for c in CHIPS]:
    p, k = snap(p, np.array(at_), n_, reach, seed, rough)
    done |= k
nn = normals(p)
p = p + nn * ((0.0045 * noise(p, 3.1, 11) + 0.0022 * noise(p, 9, 12)) * ~done)[:, None]
# the pencil goes; the spear is where it was
rr = np.hypot(p[:, 0], p[:, 1])
held = p[(rr > SHAFT * 1.35) & (rr < SHAFT * 2.2), 2]
out = (p[:, 2] < held.min() + 0.02) | (p[:, 2] > held.max() - 0.02)
k = (rr > SHAFT * np.where(out, 1.10, 0.985))[I].all(1)
I = I[k]
used, inv = np.unique(I, return_inverse=True)
p, I, done = p[used], inv.reshape(-1, 3), done[used]
bits = np.arange(len(p))  # and the crumbs of it
for _ in range(4000):
    low = bits[I].min(1)
    new = bits.copy()
    [np.minimum.at(new, I[:, k], low) for k in range(3)]
    new = new[new]
    if (new == bits).all():
        break
    bits = new
I = I[bits[I[:, 0]] == np.bincount(bits).argmax()]
used, inv = np.unique(I, return_inverse=True)
p, I, done = p[used], inv.reshape(-1, 3), done[used]
# ---- into the basin: the shaft of the hand on the shaft of the spear
T = spear_axis()
e1 = np.array([1.0, 0, 0])
e1 -= T * (e1 @ T)
e1 = unit(e1)
e2 = np.cross(T, e1)
g = np.radians(TURN_HAND)
q = np.stack([p[:, 0] * np.cos(g) - p[:, 1] * np.sin(g), p[:, 0] * np.sin(g) + p[:, 1] * np.cos(g), p[:, 2]], 1)
V = spear_at(HAND_AT) + np.outer(q[:, 0], e1) + np.outer(q[:, 1], e2) + np.outer(q[:, 2], T)
f = V[I]
vol = (f[:, 0] * np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])).sum() / 6
I = I[:, ::-1] if vol < 0 else I
np.savez(f"{W}/hand_high.npz", P=V.astype("f4"), I=I.astype("i4"), local=p.astype("f4"), snapped=done)
print(
    "HAND",
    len(V),
    "points",
    len(I),
    "triangles",
    V.min(0).round(2),
    V.max(0).round(2),
    "volume",
    abs(vol).round(3),
    "local",
    p.min(0).round(2),
    p.max(0).round(2),
)
