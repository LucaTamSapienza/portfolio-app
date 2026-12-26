# The colossus, from a scanned head: helmet and face five metres high, a shoulder that breaks the water, a fist that holds a spear.
#   blender -b --factory-startup -P sculpt.py -- <head scan.glb> <body with a closed hand.blend> <out folder>
# Blender's -y is the side she looks at, z = 0 is the water, metres. Writes high.blend (stone) and mid.npy (the line of her helmet, for the crest).
import bpy, bmesh, sys, os, numpy as np
from mathutils import Matrix, Vector

src, grip, out = sys.argv[sys.argv.index("--") + 1 :][:3]
os.makedirs(out, exist_ok=True)
sys.path.insert(0, os.path.dirname(__file__))
from plan import *

VOX = float(os.environ.get("VOX", 0.0105))
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
C = bpy.context


def points(o):
    a = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def put(o, P):
    o.data.vertices.foreach_set("co", np.asarray(P, float).ravel())
    o.data.update()


def rot(axis, deg):
    return np.array(Matrix.Rotation(np.radians(deg), 3, axis))


def noise(p, f, seed=0):
    q = p * f + 31.7 * seed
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


# ---- the head
all_ = [q for q in C.scene.objects if q.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
[q.select_set(True) for q in all_]
C.view_layer.objects.active = all_[0]
bpy.ops.object.join()
o = C.object  # the scan comes in pieces
o.data.transform(o.matrix_world)
o.parent = None
o.matrix_world = Matrix()
P = points(o)
P = (P - (P.min(0) + P.max(0)) / 2) @ rot("Z", TURN).T
b = bmesh.new()
b.from_mesh(o.data)
[setattr(v, "co", p) for v, p in zip(b.verts, P)]
bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
b.verts.ensure_lookup_table()
# under the chin the camera of the scan could not see: calm it down
V = np.array([v.co for v in b.verts])
under = (V[:, 2] < -0.43) & (V[:, 2] > -0.80) & (np.abs(V[:, 0]) < 0.34) & (V[:, 1] < -0.02)
for _ in range(26):
    bmesh.ops.smooth_vert(
        b, verts=[b.verts[i] for i in np.flatnonzero(under)], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True
    )
bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
b.to_mesh(o.data)
b.free()
P = points(o)
np.save(f"{out}/mid.npy", P[np.abs(P[:, 0] - MIDX) < 0.012])
M = head_matrix()
put(o, (np.c_[P, np.ones(len(P))] @ M.T)[:, :3])
head = o
head.name = "head"
print("head", points(o).min(0).round(2), points(o).max(0).round(2))


# ---- what carries it, under the water: a chest, and the shoulder of the arm that is raised, with the cloth that covers it
def lump(c, r, name, tilt=(0, 0, 0), sub=6, shape=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
    q = C.object
    p = points(q)
    p = p * np.array(r) if shape is None else shape(p) * np.array(r)
    for ax, d in zip("XYZ", tilt):
        p = p @ rot(ax, d).T
    put(q, p + np.array(c))
    q.name = name
    return q


def folds(p):
    # cloth pulled from the neck over the shoulder: ridges that run along the arm and part as they go down
    a = np.arctan2(p[:, 1], p[:, 2]) + 0.10 * noise(p, 2.2, 3) + p[:, 0] * 0.22
    k = np.abs(np.sin(a * 6.5 + 0.8 * noise(p, 1.1, 5)))
    ridge = (1 - k) ** 1.6 * 0.085 + (1 - np.abs(np.sin(a * 15 + 2.2 * noise(p, 1.7, 9)))) ** 2 * 0.022
    return p * (1 + ridge * sm(-0.2, 0.5, p[:, 2]))[:, None]


parts = [head, lump((0.05, 0.55, -1.45), (2.5, 1.45, 1.05), "chest"), lump(SHOULDER, (1.75, 1.10, 1.02), "shoulder", (0, 9, 8), 7, folds)]

# ---- the fist. A left hand that was holding the grip of a scooter
with bpy.data.libraries.load(grip) as (a, c_):
    c_.objects = ["mano"]
h = c_.objects[0]
C.scene.collection.objects.link(h)
p = points(h)
wrist, fore, knuckle = np.array([0.3217, -0.1221, 1.1156]), np.array([0.0872, 0.2522, 0.0093]), np.array([0.2946, -0.2302, 1.0872])
fore = fore / np.linalg.norm(fore)
keep = (p[:, 0] > 0.2) & (np.linalg.norm(p - wrist, axis=1) < 0.33) & ((p - wrist) @ fore < 0.022)
b = bmesh.new()
b.from_mesh(h.data)
b.verts.ensure_lookup_table()
bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(~keep)], context="VERTS")
bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(b, faces=b.faces[:])
b.to_mesh(h.data)
b.free()
m = h.modifiers.new("s", "SUBSURF")
m.levels = 2
C.view_layer.objects.active = h
bpy.ops.object.select_all(action="DESELECT")
h.select_set(True)
bpy.ops.object.modifier_apply(modifier="s")
p = points(h) - np.array(GRIP)
w0, k0 = wrist - np.array(GRIP), knuckle - np.array(GRIP)
R = rot("Y", 90)
p, w0, f0 = p @ R.T, R @ w0, R @ fore  # thumb up, back of the hand outwards
p = p @ rot("Z", HAND_YAW).T * HAND
ax, up = np.array(spear_axis()), HAND_AT
T = Vector((0, 0, 1)).rotation_difference(Vector(ax)).to_matrix()
p = p @ np.array(T).T + (spear_at(up) + HAND_SHIFT)
put(h, p)
h.name = "fist"
w1 = ((w0 @ rot("Z", HAND_YAW).T) * HAND) @ np.array(T).T + (spear_at(up) + HAND_SHIFT)
f1 = (f0 @ rot("Z", HAND_YAW).T) @ np.array(T).T
# the arm comes up out of the water: it was hidden by a sleeve, so it is made here, oval and thicker towards the elbow
L, Q = 26, 40
down = f1 * [0.62, 0.62, 0] + np.array([-0.18, 0, -1.0])
down /= np.linalg.norm(down)
t = np.linspace(0, 1, L)[:, None]
A, B_, D_ = w1 - f1 * 0.30, w1 + f1 * 0.16, w1 + f1 * 0.22 + down * 3.0
path = (1 - t) ** 2 * A + 2 * t * (1 - t) * B_ + t * t * D_
tan = np.gradient(path, axis=0)
tan /= np.linalg.norm(tan, axis=1)[:, None]
side = np.cross(tan, [0, 0, 1.0] if abs(down[2]) < 0.2 else f1)
side /= np.linalg.norm(side, axis=1)[:, None]
nor = np.cross(side, tan)
k = np.linspace(0, 1, L)
wd, th = 0.335 + 0.10 * sm(0.35, 1, k) - 0.03 * np.exp(-(((k - 0.33) / 0.12) ** 2)), 0.235 + 0.16 * sm(0.35, 1, k)
an = np.linspace(0, 2 * np.pi, Q, endpoint=False)
ringp = (
    path[:, None]
    + side[:, None] * (np.cos(an)[None, :, None] * wd[:, None, None])
    + nor[:, None] * (np.sin(an)[None, :, None] * th[:, None, None])
)
V = np.vstack([ringp.reshape(-1, 3), path[:1], path[-1:]])
F = (
    [(i * Q + j, i * Q + (j + 1) % Q, (i + 1) * Q + (j + 1) % Q, (i + 1) * Q + j) for i in range(L - 1) for j in range(Q)]
    + [(L * Q, (j + 1) % Q, j) for j in range(Q)]
    + [(L * Q + 1, (L - 1) * Q + j, (L - 1) * Q + (j + 1) % Q) for j in range(Q)]
)
me = bpy.data.meshes.new("arm")
me.from_pydata(V.tolist(), [], F)
arm = bpy.data.objects.new("arm", me)
C.scene.collection.objects.link(arm)
parts += [h, arm]
WR = w1
print("fist", p.min(0).round(2), p.max(0).round(2))


def cut(o):
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, -0.42), plane_no=(0, 0, 1), clear_inner=True)
    b.to_mesh(o.data)
    b.free()
    o.data.materials.clear()
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    C.view_layer.objects.active = o
    bpy.ops.object.shade_smooth()
    [o.data.uv_layers.remove(a) for a in list(o.data.uv_layers)]
    return o


def solid(objs, name, vox):
    for o in objs:
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        b.to_mesh(o.data)
        b.free()
    bpy.ops.object.select_all(action="DESELECT")
    [q.select_set(True) for q in objs]
    C.view_layer.objects.active = objs[0]
    bpy.ops.object.join() if len(objs) > 1 else None
    o = C.object
    o.name = o.data.name = name
    m = o.modifiers.new("skin", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = vox
    bpy.ops.object.modifier_apply(modifier="skin")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    al = sorted(C.selected_objects, key=lambda q: -len(q.data.vertices))
    [bpy.data.objects.remove(q) for q in al[1:]]
    o = al[0]
    C.view_layer.objects.active = o
    o.name = name  # voxels leave crumbs
    return cut(o)


bpy.ops.object.select_all(action="DESELECT")
body = solid(parts[1:3], "body", VOX * 1.3)
head = cut(head)
hand = solid(parts[3:], "hand", VOX * 0.8)
# one skin over wrist and arm
b = bmesh.new()
b.from_mesh(hand.data)
b.verts.ensure_lookup_table()
ring = [v for v in b.verts if np.linalg.norm(np.array(v.co) - WR) < 0.62]
for _ in range(int(30 * (0.0105 / VOX) + 8)):
    bmesh.ops.smooth_vert(b, verts=ring, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
b.to_mesh(hand.data)
b.free()
# marble that somebody carved: flat strokes of the chisel where the hand of the scan was smooth, corners knocked off
p = points(hand)
b = bmesh.new()
b.from_mesh(hand.data)
b.normal_update()
n = np.array([v.normal for v in b.verts])
b.free()
put(hand, p + n * (0.010 * noise(p, 3.1, 11) + 0.005 * noise(p, 9, 12))[:, None])
for o in [head, body, hand]:
    print(o.name, len(o.data.vertices), "points", points(o).min(0).round(2), points(o).max(0).round(2))
for q in list(C.scene.objects):
    if q not in (head, body, hand):
        bpy.data.objects.remove(q)
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/high.blend", compress=True)
