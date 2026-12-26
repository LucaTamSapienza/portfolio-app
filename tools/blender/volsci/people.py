# Five people of Via dei Volsci who are not going anywhere: the baker out for air, two at the bar, a woman at her window, somebody fixing a wheel.
#   blender -b --factory-startup -P tools/blender/volsci/people.py -- <09_luca.blend> <out.glb>
# As in the square of the university (minerva/students.py) the bodies are Luca's and nothing else is: height, weight, clothes, hair and
# colours are theirs, and the faces are smoothed until they are nobody's. Origin on the ground under the pelvis, front +Z.
# The head is a mesh of its own, `<name>_head`, turning on its neck: the only thing that moves when a scooter goes by.
import bpy, bmesh, sys, os, subprocess, numpy as np
from mathutils import Matrix, Vector, Quaternion

src, out = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.open_mainfile(filepath=src)
S = bpy.context.scene
rig = bpy.data.objects["rig"]
B = rig.pose.bones
rng = np.random.default_rng(8)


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


def spin(bone, q):
    b = B[bone]
    h = b.head.copy()
    b.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ b.matrix
    bpy.context.view_layer.update()


def turn(bone, axis, deg):
    spin(bone, Quaternion({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis], np.radians(deg)))


def aim(bone, child, d):
    spin(bone, (B[child].head - B[bone].head).rotation_difference(Vector(d)))


def arm(s, hand, elbow):
    """Two sides of a triangle: the hand goes to a point, the elbow leans towards a direction. +X is their left, -Y in front."""
    a, b, c = (np.array(B[f"{n}_{s}"].head) for n in ("upperarm", "lowerarm", "hand"))
    l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b)
    t = np.array(hand, float)
    v = t - a
    d = min(np.linalg.norm(v), (l1 + l2) * 0.995)
    v /= np.linalg.norm(v)
    e = np.array(elbow, float)
    e -= v * (e @ v)
    e /= np.linalg.norm(e)
    k = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    p = a + v * l1 * k + e * l1 * np.sqrt(max(0, 1 - k * k))
    aim(f"upperarm_{s}", f"lowerarm_{s}", p - a)
    aim(f"lowerarm_{s}", f"hand_{s}", t - np.array(B[f"lowerarm_{s}"].head))


def hand(s, d, roll=0.0):
    """Which way the fingers go, and how far the palm turns round them."""
    aim(f"hand_{s}", f"middle_01_{s}", d)
    roll and spin(f"hand_{s}", Quaternion(Vector(d).normalized(), np.radians(roll)))


def curl(s, deg):
    for f in ("index", "middle", "ring", "pinky"):
        for k in (1, 2):
            b = B[f"{f}_0{k}_{s}"]
            b.rotation_mode = "QUATERNION"
            b.matrix_basis = b.matrix_basis @ Quaternion((1, 0, 0), np.radians(deg)).to_matrix().to_4x4()
    bpy.context.view_layer.update()


def leg(s, foot, knee):
    a, b, c = (np.array(B[f"{n}_{s}"].head) for n in ("thigh", "calf", "foot"))
    l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b)
    t = np.array(foot, float)
    v = t - a
    d = min(np.linalg.norm(v), (l1 + l2) * 0.995)
    v /= np.linalg.norm(v)
    e = np.array(knee, float)
    e -= v * (e @ v)
    e /= np.linalg.norm(e)
    k = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    p = a + v * l1 * k + e * l1 * np.sqrt(max(0, 1 - k * k))
    aim(f"thigh_{s}", f"calf_{s}", p - a)
    aim(f"calf_{s}", f"foot_{s}", t - np.array(B[f"calf_{s}"].head))
    f, q = np.array(B[f"foot_{s}"].head), np.array(B[f"ball_{s}"].head)
    aim(f"foot_{s}", f"ball_{s}", (t[0] * 0.25, -0.13, -0.06) if t[2] < 0.14 else q - f)


def sink(z):
    """Moves the whole body so that the pelvis is `z` from the ground."""
    b = B["pelvis"]
    b.matrix = Matrix.Translation((0, 0, z - b.head.z)) @ b.matrix
    bpy.context.view_layer.update()


def snap(name, tris):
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
    return (
        np.array([v.co for v in e.vertices]),
        np.array([p.vertices for p in e.polygons]),
        np.array([(e.materials[p.material_index].name if e.materials and e.materials[p.material_index] else "") for p in e.polygons]),
    )


def blob(n=3):
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=n, radius=1)
    V = np.array([v.co for v in b.verts])
    F = np.array([[v.index for v in f.verts] for f in b.faces])
    b.free()
    return V, F


def ring(c, u, v, r, t, n=20, m=5):
    """A tube bent into a circle round c, in the plane of u and v."""
    w = np.cross(u, v)
    P = [
        np.array(c) + (u * np.cos(a) + v * np.sin(a)) * (r + t * np.cos(b)) + w * t * np.sin(b)
        for a in np.linspace(0, 2 * np.pi, n, False)
        for b in np.linspace(0, 2 * np.pi, m, False)
    ]
    F = [
        f
        for i in range(n)
        for j in range(m)
        for f in (
            (i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m),
            (i * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m),
        )
    ]
    return np.array(P), np.array(F)


def rod(a, b, r, n=6):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    d /= np.linalg.norm(d)
    u = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    P = [c + (u * np.cos(k) + v * np.sin(k)) * r for c in (a, b) for k in np.linspace(0, 2 * np.pi, n, False)]
    return np.array(P), np.array([f for j in range(n) for f in ((j, (j + 1) % n, n + (j + 1) % n), (j, n + (j + 1) % n, n + j))])


made = []


def person(
    name,
    look,
    scale=1.0,
    wide=1.0,
    bare=False,
    apron=None,
    long=0,
    cap=None,
    belly=0.0,
    skirt=None,
    cut=None,
    extra=(),
    beard=None,
    bald=False,
):
    """`look`: skin, hair, top, trousers, shoes, linear."""
    skin, hair, top, legs, shoe = (np.array(c, float) for c in look)
    PV, PF, PC, HV, HF, HC = [], [], [], [], [], []
    nb = np.array(B["neck_01"].head) * 0.35 + np.array(B["head"].head) * 0.65
    head = np.array(B["head"].head)
    T = np.array(B["head"].matrix.to_3x3()) @ np.linalg.inv(np.array(rig.data.bones["head"].matrix_local.to_3x3()))
    up, fwd, side = T @ [0, 0, 1], T @ [0, -1, 0], T @ [1, 0, 0]

    def add(V, F, C, h=False):
        v, f, c = (HV, HF, HC) if h else (PV, PF, PC)
        f.append(np.array(F) + sum(map(len, v)))
        v.append(np.array(V, float))
        c.append(np.broadcast_to(np.asarray(C, float), (len(V), 3)).copy())

    V, F, _ = snap("body", 1900)
    b = bmesh.new()
    vs = [b.verts.new(v) for v in V]
    [b.faces.new([vs[i] for i in f]) for f in F if len(set(f)) == 3]
    k = head + up * 0.06 + fwd * 0.10
    face = [v for v in vs if np.linalg.norm(np.array(v.co) - k) < 0.085]
    for _ in range(4):
        bmesh.ops.smooth_vert(b, verts=face, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.normal_update()
    V = np.array([v.co for v in vs])
    N = np.array([v.normal for v in vs])
    b.free()
    q = V - head
    h, f_, s_ = q @ up, q @ fwd, q @ side
    hands = (
        np.minimum(np.linalg.norm(V - np.array(B["hand_l"].head), axis=1), np.linalg.norm(V - np.array(B["hand_r"].head), axis=1)) < 0.24
    )
    near = (h > -0.13) & (np.linalg.norm(q, axis=1) < 0.32)
    scalp = near & (h - 0.55 * np.maximum(f_, -0.02) > (0.055 if not bald else 0.5)) & (np.linalg.norm(q, axis=1) < 0.4)
    chin = near & (h < 0.018 + 0.25 * np.abs(s_)) & (h > -0.045) & (f_ > 0.035) if beard is not None else np.zeros(len(V), bool)
    V = V + N * np.where(scalp, 0.020 + 0.012 * rng.random(len(V)), 0)[:, None] + N * np.where(chin, 0.010, 0)[:, None]
    C = np.where(scalp[:, None], hair, skin) * (1 + 0.05 * rng.normal(size=(len(V), 1)))
    C[chin] = np.array(beard) * 0.45 + skin * 0.5 if beard is not None else 0
    brow = near & (np.abs(h - 0.075) < 0.012) & (f_ > 0.06) & (np.abs(np.abs(s_) - 0.032) < 0.024)
    eye = near & (np.abs(h - 0.052) < 0.012) & (f_ > 0.05) & (np.abs(np.abs(s_) - 0.032) < 0.016)
    C[brow] = hair * 0.35 + skin * 0.35
    C[eye] = skin * 0.42
    add(V, F[near[F].all(1)], C, True)
    add(V, F[(hands & ~near)[F].all(1)], C)
    # clothes
    V, F, M = snap("shoes", 420)
    add(V, F, shoe)
    V, F, M = snap("walk_lod1", 2700)
    den = np.zeros(len(V), bool)
    den[np.unique(F[np.char.startswith(M.astype(str), "denim")])] = True
    C = np.where(den[:, None], legs, top)
    pel = np.array(B["pelvis"].head)
    chest = np.array(B["spine_03"].head)
    if belly:
        a = pel * 0.45 + chest * 0.55 + np.array([0, -0.10, 0])
        d = np.linalg.norm((V - a) * [1, 1, 0.8], axis=1)
        V = V + (np.exp(-((d / 0.17) ** 2)) * belly)[:, None] * np.array([0, -1, -0.15])
    if bare:  # sleeves rolled up: the forearm is as thin as it really is
        for s in "lr":
            a, c = np.array(B[f"lowerarm_{s}"].head), np.array(B[f"hand_{s}"].head)
            d = c - a
            l = np.linalg.norm(d)
            d /= l
            t = (V - a) @ d
            r = V - a - t[:, None] * d
            w = np.linalg.norm(r, axis=1)
            on = (t > l * 0.12) & (t < l + 0.05) & (w < 0.13) & ~den
            V[on] = (a + t[:, None] * d + r * (0.62 - 0.10 * np.clip(t / l, 0, 1))[:, None])[on]
            C[on] = skin
    if apron is not None:
        n = np.zeros_like(V)
        g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        [np.add.at(n, F[:, i], g) for i in range(3)]
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        on = (n[:, 1] < -0.15) & (np.abs(V[:, 0]) < 0.165) & (V[:, 2] > pel[2] - 0.36) & (V[:, 2] < chest[2] + 0.10)
        V[on] += n[on] * 0.008
        C[on] = apron
    if skirt is not None:
        C[den & (V[:, 2] > 0.42)] = skirt
        C[den & (V[:, 2] <= 0.42)] = skin
    C = C * (1 + 0.06 * rng.normal(size=(len(V), 1)))
    add(V, F, C)
    if long:
        V, F = blob(3)
        d = np.clip(-V[:, 2], 0, 1)
        w = np.c_[
            V[:, 0] * (0.100 + 0.020 * d),
            V[:, 1] * (0.086 - 0.02 * d) + 0.042 + 0.03 * d,
            V[:, 2] * np.where(V[:, 2] < 0, long, 0.118) + 0.07,
        ]
        w += rng.normal(0, 0.003, w.shape)
        w[:, 0] *= 1 + 0.10 * np.sin(V[:, 0] * 14 + V[:, 2] * 3)
        add(head + w[:, :1] * side - w[:, 1:2] * fwd + w[:, 2:] * up, F, hair * (1 + 0.16 * rng.normal(size=(len(V), 1))), True)
    if cap is not None:
        V, F = blob(3)
        V = V[:, :]
        F = F[(V[F][:, :, 2] > -0.05).all(1)]
        w = V * [0.108, 0.126, 0.108] + [0, 0.004, 0.098]
        add(head + w[:, :1] * side - w[:, 1:2] * fwd + w[:, 2:] * up, F, cap, True)
    for v, f, c in extra:
        add(v, f, c)
    V, F, C = np.vstack(PV), np.vstack(PF), np.vstack(PC)
    if cut is not None:
        keep = (V[:, 2] > cut)[F].any(1)
        F = F[keep]
    base = pel * [1, 1, 0]
    K = np.array([wide, wide, 1]) * scale
    made.append((name, (V - base) * K, F, C, None))
    made.append(
        (
            name + "_head",
            (np.vstack(HV) - nb) * scale * [1 + (wide - 1) * 0.4, 1 + (wide - 1) * 0.4, 1],
            np.vstack(HF),
            np.vstack(HC),
            (nb - base) * K,
        )
    )
    print(name, len(F) + len(made[-1][2]), "triangles", "head at", ((nb - base) * K).round(2))


WHITE_, SKIN = (
    (0.52, 0.49, 0.43),
    [(0.33, 0.20, 0.135), (0.27, 0.155, 0.10), (0.36, 0.225, 0.16), (0.15, 0.078, 0.048), (0.33, 0.18, 0.115)],
)
# the baker: up since three, arms folded, looking at the weather
pose("idle", 40)
turn("spine_01", "X", -3)
turn("head", "X", 4)
c = np.array(B["spine_03"].head)
arm("l", c + [-0.10, -0.245, -0.015], (0.6, 0.1, -1))
arm("r", c + [0.12, -0.215, -0.075], (-0.6, 0.1, -1))
hand("l", (-0.35, 0.25, 0.9), 0)
hand("r", (0.55, 0.35, 0.75), 0)
person(
    "baker",
    (SKIN[4], (0.16, 0.15, 0.14), WHITE_, (0.40, 0.39, 0.37), (0.10, 0.09, 0.08)),
    0.97,
    1.12,
    bare=True,
    apron=(0.47, 0.45, 0.40),
    belly=0.075,
    cap=(0.52, 0.50, 0.46),
    beard=np.array((0.13, 0.11, 0.10)),
)


# at the table: one tells a story, the other has heard it
def seated(h, feet, lean):
    pose("sit_wall", 60)
    sink(h)
    turn("spine_01", "X", lean)
    [leg(s, (x, y, z), (0.12 if s == "l" else -0.12, -1, 0.6)) for s, (x, y, z) in zip("lr", feet)]


seated(0.53, ((0.13, -0.44, 0.09), (-0.12, -0.36, 0.09)), 10)
turn("spine_03", "X", 8)
turn("head", "X", -10)
arm("l", (0.20, -0.40, 0.80), (0.8, 0.1, -0.8))
arm("r", (-0.16, -0.42, 0.79), (-0.9, 0.1, -0.7))
person(
    "teller",
    (SKIN[1], (0.03, 0.025, 0.02), (0.10, 0.17, 0.20), (0.30, 0.26, 0.19), (0.09, 0.06, 0.045)),
    0.99,
    1.03,
    bare=True,
    beard=np.array((0.05, 0.04, 0.035)),
)
seated(0.53, ((0.16, -0.50, 0.09), (-0.10, -0.42, 0.09)), -8)
turn("head", "X", 12)
turn("head", "Z", 10)
arm("l", (0.10, -0.36, 0.79), (0.9, 0.1, -0.6))
arm("r", (-0.06, -0.24, 0.72), (-0.9, 0.2, -0.5))
person("listener", (SKIN[2], (0.075, 0.060, 0.050), (0.33, 0.085, 0.07), (0.05, 0.06, 0.09), (0.20, 0.17, 0.14)), 0.95, 1.0, long=0.17)
# the woman on the second floor, elbows on the marble since the war or so it seems
pose("idle", 90)
[turn(f"spine_0{k}", "X", d) for k, d in ((1, 16), (2, 12), (3, 8))]
turn("head", "X", -14)
turn("head", "Z", -16)
c = np.array(B["spine_03"].head)
SILL = c[2] - 0.30
arm("l", (-0.07, c[1] - 0.40, SILL + 0.045), (0.9, -0.2, -0.9))
arm("r", (0.09, c[1] - 0.35, SILL + 0.085), (-0.9, -0.2, -0.9))
hand("l", (-1, 0.1, 0.12), 175)
hand("r", (1, 0.15, -0.12), 175)
print("SILL", SILL.round(3), "elbows", np.array(B["lowerarm_l"].head).round(2), np.array(B["pelvis"].head).round(2))
person(
    "window",
    (SKIN[4], (0.21, 0.19, 0.17), (0.30, 0.14, 0.20), (0.10, 0.10, 0.14), (0.1, 0.1, 0.1)),
    0.95,
    1.08,
    long=0.10,
    belly=0.03,
    bare=True,
    cut=0.82,
)
# on an upturned crate in front of the workshop, with a wheel that will not stay straight
seated(0.40, ((0.24, -0.34, 0.09), (-0.22, -0.42, 0.09)), 16)
[turn(f"spine_0{k}", "X", 9) for k in (2, 3)]
turn("head", "X", 10)
arm("l", (0.17, -0.50, 0.60), (1, 0.1, -0.4))
arm("r", (-0.12, -0.44, 0.46), (-1, 0.1, -0.4))
Y, Z = np.array([0, 1.0, 0]), np.array([0, 0, 1.0])
hub = np.array([0.03, -0.56, 0.345])
tilt = np.array([0.12, 0, 1])
tilt /= np.linalg.norm(tilt)
wheel = [
    (*ring(hub, Y, tilt, 0.322, 0.019, 24, 6), (0.012, 0.012, 0.013)),
    (*ring(hub, Y, tilt, 0.300, 0.010, 24, 4), (0.42, 0.42, 0.41)),
    (*rod(hub - [0.06, 0, 0], hub + [0.06, 0, 0], 0.02), (0.3, 0.3, 0.3)),
] + [
    (*rod(hub, hub + (Y * np.cos(a) + tilt * np.sin(a)) * 0.295, 0.0028, 3), (0.35, 0.35, 0.34))
    for a in np.linspace(0, 2 * np.pi, 16, False)
]
person(
    "fixer",
    (SKIN[3], (0.012, 0.010, 0.010), (0.055, 0.075, 0.12), (0.055, 0.06, 0.07), (0.13, 0.11, 0.09)),
    1.0,
    0.97,
    bare=True,
    extra=wheel,
    long=0,
    cap=(0.30, 0.09, 0.05),
)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
m = bpy.data.materials.new("cloth")
for name, V, F, C, at in made:
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.shade_smooth()
    me.update()
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.c_[np.clip(C, 0.012, 0.85), np.ones(len(C))].astype("f4").ravel())
    me.color_attributes.active_color = ca
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    if at is not None:
        o.location = at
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
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ["KEEP"], "neighbours.blend")) if "KEEP" in os.environ else None
r = subprocess.run(["npx", "-y", "gltfpack@0.24", "-i", raw, "-o", out, "-kn", "-km", "-vpf"], capture_output=True, text=True)
os.remove(raw)
print(r.stdout[-200:], r.stderr[-300:], os.path.getsize(out) // 1024, "KB")
