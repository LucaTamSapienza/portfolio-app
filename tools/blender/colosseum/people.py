# The people of the square: three small groups at the foot of the Colosseum, two on the bench, two at the parapet above.
#   blender -b --factory-startup -P people.py -- <09_luca.blend> <out.glb>
# Same recipe as minerva/students.py: their bodies are Luca's, clothes, hair and colours are not, and the faces are smoothed
# until they are nobody's. Nobody moves. Colour on the vertices, light in the second UV set (u: the lit arches, v: open sky).
import bpy, bmesh, sys, os, subprocess, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

src, out = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.open_mainfile(filepath=src)
S = bpy.context.scene
rig = bpy.data.objects["rig"]
B = rig.pose.bones
rng = np.random.default_rng(3)
AX, BZ = 94, 78  # the ellipse of the outer wall


def ring(deg, off):
    t = np.radians(deg)
    n = np.array([np.cos(t) / AX, np.sin(t) / BZ])
    return np.array([AX * np.cos(t), BZ * np.sin(t)]) + off * n / np.linalg.norm(n)


home = lambda p: float(np.degrees(np.arctan2(p[0], p[1])))  # the yaw that looks at the middle of the arena


def pose(action, frame):
    a = bpy.data.actions[action]
    rig.animation_data_create()
    rig.animation_data.action = a
    if getattr(a, "slots", None):
        rig.animation_data.action_slot = a.slots[0]
    S.frame_set(frame)
    keep = {b.name: b.matrix_basis.copy() for b in B}
    rig.animation_data.action = None
    for b in B:
        b.matrix_basis = keep[b.name]
    bpy.context.view_layer.update()


def turn(bone, axis, deg):
    b = B[bone]
    h = b.head.copy()
    b.matrix = Matrix.Translation(h) @ Matrix.Rotation(np.radians(deg), 4, axis) @ Matrix.Translation(-h) @ b.matrix
    bpy.context.view_layer.update()


def reach(side, y, z):
    """Foot flat with the ankle at y, z: two sides of a triangle."""
    hip, knee, ank = (np.array(B[f"{n}_{side}"].head)[1:] for n in ("thigh", "calf", "foot"))
    a, c = np.linalg.norm(knee - hip), np.linalg.norm(ank - knee)
    t = np.array([y, z]) - hip
    d = min(np.linalg.norm(t), (a + c) * 0.995)
    ang = lambda v: np.degrees(np.arctan2(v[1], -v[0]))
    up = np.degrees(np.arccos(np.clip((a * a + d * d - c * c) / (2 * a * d), -1, 1)))
    was = ang(knee - hip)
    turn(f"thigh_{side}", "X", -(ang(t) + up - was))
    knee, ank = (np.array(B[f"{n}_{side}"].head)[1:] for n in ("calf", "foot"))
    turn(f"calf_{side}", "X", -(ang(np.array([y, z]) - knee) - ang(ank - knee)))
    f, b = (np.array(B[f"{n}_{side}"].head) for n in ("foot", "ball"))
    turn(f"foot_{side}", "X", -(-24 - ang((b - f)[1:])))


def snap(name, tris, soft=0):
    """The mesh as it stands now, light enough for somebody thirty metres away."""
    o = bpy.data.objects[name]
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(o.matrix_world)
    q = bpy.data.objects.new("q", me)
    S.collection.objects.link(q)
    m = q.modifiers.new("d", "DECIMATE")
    m.ratio = min(1, tris / max(1, sum(len(p.vertices) - 2 for p in me.polygons)))
    m.use_collapse_triangulate = True
    e = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(q)
    V = np.array([v.co for v in e.vertices])
    F = np.array([p.vertices for p in e.polygons])
    M = np.array([(e.materials[p.material_index].name if e.materials and e.materials[p.material_index] else "") for p in e.polygons])
    return V, F, M


def blob(c, r, n=2, cut=None):
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=n, radius=1)
    V = np.array([v.co for v in b.verts])
    F = np.array([[v.index for v in f.verts] for f in b.faces])
    b.free()
    return V * r + c, F


def block(c, size, R=np.eye(3)):
    V = np.array([[x, y, z] for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]) * size
    F = np.array(
        [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]
    )
    V, F = V[F.ravel()], np.arange(36).reshape(-1, 3)
    return V @ R.T + c, F


PV, PF, PC, screens = [], [], [], []
count = 0


def add(V, F, C):
    global count
    PV.append(V)
    PF.append(F + count)
    PC.append(np.broadcast_to(np.asarray(C, float), (len(V), 3)) if np.ndim(C) == 1 else C)
    count += len(V)


def person(x, z, y, yaw, look, extra=()):
    """`look`: skin, hair, top, trousers, shoes; length of the hair."""
    skin, hair, top, legs, shoe, long = look
    a = np.radians(180 + yaw)
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    put = lambda V: V @ R.T + [x, -z, y]
    head = np.array(B["head"].head)
    T = np.array(B["head"].matrix.to_3x3()) @ np.linalg.inv(np.array(rig.data.bones["head"].matrix_local.to_3x3()))
    top_, fwd, side = T @ [0, 0, 1], T @ [0, -1, 0], T @ [1, 0, 0]
    V, F, _ = snap("body", 1000)
    b = bmesh.new()
    vs = [b.verts.new(v) for v in V]
    [b.faces.new([vs[i] for i in f]) for f in F if len(set(f)) == 3]
    k = head + top_ * 0.06 + fwd * 0.10
    face = [v for v in vs if np.linalg.norm(np.array(v.co) - k) < 0.085]
    for _ in range(5):
        bmesh.ops.smooth_vert(b, verts=face, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.normal_update()
    V = np.array([v.co for v in vs])
    N = np.array([v.normal for v in vs])
    b.free()
    q = V - head
    h, f_, s_ = q @ top_, q @ fwd, q @ side
    hands = (
        np.minimum(np.linalg.norm(V - np.array(B["hand_l"].head), axis=1), np.linalg.norm(V - np.array(B["hand_r"].head), axis=1)) < 0.24
    )
    near = (h > -0.12) & (np.linalg.norm(q, axis=1) < 0.32)
    keep = near | hands
    scalp = near & (h - 0.55 * np.maximum(f_, -0.02) > 0.055) & (np.linalg.norm(q, axis=1) < 0.4)
    V = V + N * np.where(scalp, 0.018 + 0.010 * rng.random(len(V)), 0)[:, None]
    C = np.where(scalp[:, None], hair, skin) * (1 + 0.05 * rng.normal(size=(len(V), 1)))
    F = F[keep[F].all(1)]
    add(put(V), F, C)
    for name, n, col in (("shoes", 260, shoe), ("walk_lod1", 1500, None)):
        V, F, M = snap(name, n)
        C = np.tile(np.array(top, float), (len(V), 1))
        if col:
            C[:] = col
        else:
            C[np.unique(F[np.char.startswith(M.astype(str), "denim")])] = legs
            C = C * (1 + 0.07 * rng.normal(size=(len(V), 1)))
        add(put(V), F, C)
    if long:  # hair down to the shoulders, one soft shape behind the ears
        V, F = blob(np.zeros(3), 1, 3)
        w = V.copy()
        down = np.clip(-V[:, 2], 0, 1)
        w = np.c_[
            V[:, 0] * (0.098 + 0.022 * down),
            V[:, 1] * (0.085 - 0.02 * down) + 0.045 + 0.03 * down,
            V[:, 2] * np.where(V[:, 2] < 0, long, 0.115) + 0.07,
        ]
        w += rng.normal(0, 0.003, w.shape)
        w[:, 0] *= 1 + 0.10 * np.sin(V[:, 0] * 14 + V[:, 2] * 3)
        add(put(head + w[:, :1] * side - w[:, 1:2] * fwd + w[:, 2:] * top_), F, np.array(hair) * (1 + 0.12 * rng.normal(size=(len(V), 1))))
    for V, F, C in extra:
        add(put(V), F, C)
    return put


SKIN = [(0.50, 0.33, 0.24), (0.56, 0.39, 0.30), (0.42, 0.27, 0.19), (0.24, 0.14, 0.09), (0.60, 0.43, 0.34)]
HAIR = [(0.035, 0.024, 0.018), (0.10, 0.052, 0.026), (0.02, 0.017, 0.015), (0.30, 0.19, 0.09), (0.33, 0.31, 0.29)]
TOP = [
    (0.23, 0.055, 0.045),
    (0.42, 0.40, 0.34),
    (0.055, 0.075, 0.065),
    (0.10, 0.13, 0.20),
    (0.30, 0.22, 0.12),
    (0.07, 0.07, 0.075),
    (0.36, 0.30, 0.24),
    (0.13, 0.16, 0.11),
]
LEGS = [(0.045, 0.055, 0.085), (0.10, 0.085, 0.07), (0.12, 0.11, 0.10), (0.22, 0.20, 0.16), (0.05, 0.05, 0.055)]
SHOE = [(0.55, 0.53, 0.50), (0.10, 0.09, 0.085), (0.06, 0.06, 0.06)]


def look(i):
    return SKIN[i * 3 % 5], HAIR[i * 2 % 5], TOP[i * 5 % 8], LEGS[i * 3 % 5], SHOE[i % 3], (0.0, 0.26, 0.0, 0.22, 0.12)[i % 5]


who = 0
feet = []


def stands(p, y, yaw, *moves, frame=60, extra=()):
    """Somebody on their feet, each at another moment of the same idle, with a few joints turned."""
    global who
    pose("idle", frame + who * 37 % 120)
    for bone, axis, deg in moves:
        turn(bone, axis, deg)
    person(p[0], p[1], y, yaw, look(who), extra)
    feet.append([p[0], y, p[1]])
    who += 1


def sits(p, y, yaw, frame, *moves):
    global who
    pose("sit_wall", frame)
    [turn(*m) for m in moves]
    [reach(s, a, SEAT - y + 0.10) for s, a in (("l", -0.52), ("r", -0.66))]
    person(p[0], p[1], y - SEAT, yaw, look(who))
    who += 1


SEAT = 0.47
# two who have just arrived, right below, heads back
p = ring(86, 8.4)
stands(p, 0, home(p) + 6, ("head", "X", -24))
stands(p + [0.86, 0.2], 0, home(p) - 9, ("head", "X", -16), ("head", "Z", 14))
# three who have to decide where to eat, and will still be there in half an hour
p = ring(117, 9.6)
[
    stands(
        p + 0.62 * np.array([np.sin(a), np.cos(a)]), 0, np.degrees(a) + rng.normal(0, 7), ("head", "X", 5), ("head", "Z", rng.normal(0, 14))
    )
    for a in (0.3, 2.3, 4.3)
]
# one takes a picture of it, the other waits for the picture
p = ring(65, 8.8)
phone = [(*block(np.array([0, -0.40, 1.50]), np.array([0.076, 0.010, 0.155])), (0.03, 0.03, 0.035))]
arms = (
    [(f"upperarm_{q}", "X", -52) for q in "lr"]
    + [(f"lowerarm_{q}", "X", -62) for q in "lr"]
    + [(f"lowerarm_{q}", "Z", 24 * (1 if q == "l" else -1)) for q in "lr"]
)
stands(p, 0, home(p) + 4, *arms, ("head", "X", -8), extra=phone)
stands(p + [1.1, 0.5], 0, home(p) + 60, ("head", "Z", 22))
# two on the bench at the edge of the grass
p = ring(97, 36.9)
sits(p, 0.54, home(p) + 5, 40, ("head", "Z", -20))
sits(p + [0.62, 0.01], 0.54, home(p) - 4, 150, ("head", "Z", 24), ("spine_02", "Z", 6))
# and two at the parapet, up on the terrace
p = np.array([-15.0, 159.95])
y = 8.33
stands(p, y, 8, ("spine_02", "X", 10), ("head", "X", -6))
stands(p + [0.74, 0.06], y, -14, ("spine_02", "X", 7), ("head", "Z", 20))

V, F, C = np.vstack(PV), np.vstack(PF), np.clip(np.vstack(PC), 0.02, 0.85)
me = bpy.data.meshes.new("people")
me.from_pydata(V.tolist(), [], F.tolist())
me.shade_smooth()
me.update()
n = np.empty(len(V) * 3, "f4")
me.vertices.foreach_get("normal", n)
n = n.reshape(-1, 3)
# light: how much sky each point sees past the others, and how much of the lit wall, which is as wide as half the horizon
G = np.array([[-300, -300, 0], [300, -300, 0], [300, 300, 0], [-300, 300, 0]], float)
tree = BVHTree.FromPolygons([Vector(v) for v in V], F.tolist())
d = rng.normal(size=(48, 3))
d /= np.linalg.norm(d, axis=1)[:, None]
sky, lit = np.zeros(len(V)), np.zeros(len(V))
for i in range(len(V)):
    o = Vector(V[i] + n[i] * 0.012)
    q = np.where((d @ n[i])[:, None] < 0, -d, d)
    w = q @ n[i]
    open_ = np.array([r[2] > -0.05 and tree.ray_cast(o, Vector(r), 3)[0] is None for r in q])
    sky[i] = (w * open_ * (0.35 + 0.65 * np.clip(q[:, 2], 0, 1))).sum() / w.sum()
    c = np.array([-V[i][0], -V[i][1]])
    r = np.linalg.norm(c)
    wide = np.arctan(80 / r)
    face = (q[:, :2] @ c) / r / np.maximum(1e-6, np.linalg.norm(q[:, :2], axis=1)) > np.cos(wide)
    tall = q[:, 2] < np.sin(np.arctan(45 / max(8, r - 82)))
    lit[i] = (w * open_ * face * tall).sum() / w.sum()
lit = np.clip(lit, 0, 1) ** 0.5
print("people", who, len(V), "points", len(F), "triangles, wall", np.percentile(lit, [10, 50, 90]).round(2), "sky", sky.mean().round(2))
print("feet", [[round(float(v), 2) for v in f] for f in feet])
uv0, uv1 = me.uv_layers.new(name="UVMap"), me.uv_layers.new(name="light")
idx = np.empty(len(me.loops), "i4")
me.loops.foreach_get("vertex_index", idx)
uv0.data.foreach_set("uv", np.zeros(len(idx) * 2))
uv1.data.foreach_set("uv", np.stack([lit, 1 - np.clip(sky, 0, 1)], 1)[idx].astype("f4").ravel())
ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
ca.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype("f4").ravel())
me.color_attributes.active_color = ca
m = bpy.data.materials.new("cloth")
me.materials.clear()
me.materials.append(m)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
o = bpy.data.objects.new("people", me)
S.collection.objects.link(o)
raw = out + ".raw.glb"
bpy.ops.export_scene.gltf(
    filepath=raw,
    export_format="GLB",
    export_yup=True,
    export_animations=False,
    export_vertex_color="ACTIVE",
    export_all_vertex_colors=False,
    export_materials="EXPORT",
    export_active_vertex_color_when_no_material=True,
)
r = subprocess.run(
    ["npx", "-y", "gltfpack@0.24", "-i", raw, "-o", out, "-kn", "-km", "-kv", "-cc", "-vpf", "-vtf"], capture_output=True, text=True
)
os.remove(raw)
print(r.stdout[-200:], r.stderr[-300:], os.path.getsize(out) // 1024, "KB")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ.get("KEEP", "/tmp"), "people.blend")) if "KEEP" in os.environ else None
