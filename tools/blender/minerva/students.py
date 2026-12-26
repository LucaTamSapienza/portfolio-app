# Three people at the end of the square: two on the steps with one laptop and a deadline, one who came out for air.
#   blender -b --factory-startup -P students.py -- <09_luca.blend> <out.glb>
# Their bodies are Luca's, their clothes, hair and colours are not, and the faces are smoothed until they are nobody's.
# Nothing moves and nothing has a texture: colour on the vertices, light in the second UV set (u: the screen, v: open sky).
import bpy, bmesh, sys, os, subprocess, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

src, out = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.open_mainfile(filepath=src)
S = bpy.context.scene
rig = bpy.data.objects["rig"]
B = rig.pose.bones
rng = np.random.default_rng(3)
FLOOR = 0.12
RISE = 2.2 / 14
step = lambda k: (FLOOR - 0.1 + (k + 1) * RISE, 144.7 - 1.9 - (13 - k) * 0.40)  # top of a step and where its edge is: rettorato.py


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
    V, F, _ = snap("body", 1500)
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
    for name, n, col in (("shoes", 420, shoe), ("walk_lod1", 2100, None)):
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


# the one who has to hand it in tomorrow
K = 4
h, edge = step(K)
SEAT = 0.47
pose("sit_wall", 40)
turn("spine_03", "X", 9)
turn("head", "X", 16)
[turn(f"lowerarm_{q}", "X", -26) for q in "lr"]
[turn(f"hand_{q}", "X", 14) for q in "lr"]
for s, d in (("l", 0.02), ("r", -0.03)):
    reach(s, -0.74 + d, SEAT - 2 * RISE + 0.10)
tilt = lambda d: np.array(Matrix.Rotation(np.radians(d), 3, "X"))
SC = np.array([0, -0.575, 0.755])
RS = tilt(-22)
lap = [
    (*block(np.array([0, -0.455, 0.640]), np.array([0.32, 0.225, 0.016])), (0.30, 0.31, 0.33)),
    (*block(SC, np.array([0.32, 0.008, 0.215]), RS), (0.30, 0.31, 0.33)),
    (*block(SC + RS @ [0, 0.006, 0], np.array([0.295, 0.003, 0.185]), RS), (0.8, 0.8, 0.8)),
]
put = person(
    11.55,
    edge + 0.20,
    h - SEAT,
    6,
    ((0.50, 0.33, 0.24), (0.035, 0.024, 0.018), (0.23, 0.055, 0.045), (0.045, 0.055, 0.085), (0.55, 0.53, 0.50), 0),
    lap,
)
screens = [put((SC + RS @ [u, 0.012, v])[None])[0] for u in (-0.1, 0, 0.1) for v in (-0.06, 0.06)]
facing = put((SC + RS @ [0, 1.0, 0])[None])[0] - put(SC[None])[0]
# the friend who has already handed it in
pose("sit_wall", 150)
turn("spine_02", "X", 10)
turn("spine_02", "Z", 14)
turn("head", "Z", 30)
turn("head", "X", 12)
reach("l", -0.50, SEAT - RISE + 0.10)
reach("r", -0.78, SEAT - 2 * RISE + 0.10)
person(
    12.32,
    edge + 0.20,
    h - SEAT,
    -5,
    ((0.56, 0.39, 0.30), (0.10, 0.052, 0.026), (0.42, 0.40, 0.34), (0.10, 0.085, 0.07), (0.10, 0.09, 0.085), 0.24),
)
# and somebody at the top, out of the door for a minute, who has not decided whether to go back in
h, edge = step(13)
pose("idle", 60)
turn("head", "Z", -22)
turn("head", "X", 10)
bag = [(*block(np.array([0.19, 0.06, 0.86]), np.array([0.10, 0.30, 0.34]), np.array(Matrix.Rotation(0.12, 3, "Y"))), (0.16, 0.10, 0.05))]
person(
    9.35,
    edge + 0.55,
    h,
    24,
    ((0.42, 0.27, 0.19), (0.02, 0.017, 0.015), (0.055, 0.075, 0.065), (0.12, 0.11, 0.10), (0.06, 0.06, 0.06), 0.10),
    bag,
)

V, F, C = np.vstack(PV), np.vstack(PF), np.clip(np.vstack(PC), 0.02, 0.85)
me = bpy.data.meshes.new("students")
me.from_pydata(V.tolist(), [], F.tolist())
me.shade_smooth()
me.update()
n = np.empty(len(V) * 3, "f4")
me.vertices.foreach_get("normal", n)
n = n.reshape(-1, 3)
# light: how much sky each point sees past the others and the steps, how much of the screen
stairs = [block(np.array([11, -(step(k)[1] + 3), step(k)[0] - RISE / 2]), np.array([9, 6, RISE])) for k in range(14)]
W, G, c0 = [V], [F], len(V)
for v, f in stairs:
    W.append(v)
    G.append(f + c0)
    c0 += len(v)
tree = BVHTree.FromPolygons([Vector(v) for v in np.vstack(W)], np.vstack(G).tolist())
d = rng.normal(size=(40, 3))
d /= np.linalg.norm(d, axis=1)[:, None]
sky, lit = np.zeros(len(V)), np.zeros(len(V))
facing /= np.linalg.norm(facing)
for i in range(len(V)):
    o = Vector(V[i] + n[i] * 0.012)
    q = np.where((d @ n[i])[:, None] < 0, -d, d)
    w = q @ n[i]
    sky[i] = (
        sum(a * (0.35 + 0.65 * max(0, r[2])) for r, a in zip(q, w) if r[2] > -0.05 and tree.ray_cast(o, Vector(r))[0] is None) / w.sum()
    )
    for s in screens:
        t = s - np.array(o)
        l = np.linalg.norm(t)
        t /= l
        a, b = max(0, t @ n[i]), max(0, -t @ facing)
        if a > 0 and b > 0 and tree.ray_cast(o, Vector(t), l - 0.015)[0] is None:
            lit[i] += a * b / (l * l + 0.01) / len(screens)
glow = slice(None)
scr = np.linalg.norm(C - 0.8, axis=1) < 1e-3
lit = np.clip(lit / 9, 0, 1) ** 0.5
lit[scr] = 1
print("students", len(V), "points", len(F), "triangles, screen", np.percentile(lit, [50, 90, 99]).round(2), "sky", sky.mean().round(2))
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
o = bpy.data.objects.new("students", me)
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
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ.get("KEEP", "/tmp"), "students.blend")) if "KEEP" in os.environ else None
