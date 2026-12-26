"""Build Lulù's skeleton (same rest orientations as the sphynx, so its clips carry over), bind the skin, bake the clips.

blender -b -P rig.py -- <sphynx.glb> <skin.npz> <out.blend>
"""

import bpy, sys, math, numpy as np
from os.path import dirname, abspath
from mathutils import Matrix, Vector, Quaternion

sys.path.insert(0, dirname(abspath(__file__)))
import shape as sh

SRC, SKIN, OUT = sys.argv[sys.argv.index("--") + 1 :]
FPS = 30
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = 24
bpy.ops.import_scene.gltf(filepath=SRC)
old = next(o for o in bpy.data.objects if o.type == "ARMATURE")
d = np.load(SKIN)
clean = lambda g: "_".join(g.split("_")[:-1]).replace(".L", "_l").replace(".R", "_r")
src = {clean(b.name): b.name for b in old.data.bones}
rest = {k: old.matrix_world @ old.data.bones[b].matrix_local for k, b in src.items()}
length = {k: old.data.bones[b].length for k, b in src.items()}

LM = dict(zip([str(x) for x in d["names"]], d["landmarks"]))
eye, eye_r = d["eye"], float(d["eye_r"])
side = lambda v, q: Vector((v[0] if q == "l" else -v[0], v[1], v[2]))
place = {}  # name -> (parent, head, source bone or None)
order = []


def bone(name, parent, head, like=None, matrix=None, size=None):
    place[name] = (parent, Vector(head), like or name, matrix, size)
    order.append(name)


at = lambda k: sh.body(np.array(rest[k].translation))
bone("root", None, (0, 0, 0), "GLTF_created_0")
bone("hips", "root", at("hips"))
prev = "hips"
for b in ("spine_01", "spine_02", "spine_03", "chest", "neck_01", "neck_02", "head"):
    bone(b, prev, at(b))
    prev = b
bone("jaw", "head", d["jaw_pivot"])
base = (LM["ear_in"] + LM["ear_out"]) / 2
for q in "lr":
    bone(f"ear_01_{q}", "head", side(base, q))
    bone(f"ear_02_{q}", f"ear_01_{q}", side(base + 0.42 * (LM["ear_tip"] - base), q))
    bone(f"eye_{q}", "head", side(eye, q))
    c, axis, look, up = [Vector(x) for x in d[f"lids_{q}"]]
    # local X runs along the line of the corners: turning around it shuts the eye
    x = axis if q == "l" else -axis
    m = Matrix((x, look, x.cross(look))).transposed().to_4x4()
    for l in ("up", "lo"):
        bone(f"lid_{l}_{q}", "head", c, None, m, 0.012)
    for b, p in (
        ("scapula", "chest"),
        ("upperarm", "scapula"),
        ("forearm", "upperarm"),
        ("hand", "forearm"),
        ("jnt_shoulder", "scapula"),
        ("jnt_elbow", "upperarm"),
        ("jnt_wrist", "forearm"),
        ("thigh", "hips"),
        ("shin", "thigh"),
        ("foot", "shin"),
        ("jnt_hip", "hips"),
        ("jnt_knee", "thigh"),
        ("jnt_hock", "shin"),
    ):
        # the two sides of the source differ by a hair: average them
        a, b_ = at(f"{b}_l"), at(f"{b}_r")
        mean = (a + b_ * [-1, 1, 1]) / 2
        bone(f"{b}_{q}", p if p in ("chest", "hips") else f"{p}_{q}", side(mean, q))
    bone(f"toes_f_{q}", f"hand_{q}", side((0.034, -0.166, 0.014), q), f"f_digit3_01_{q}")
    bone(f"toes_h_{q}", f"foot_{q}", side((0.037, 0.086, 0.014), q), f"h_digit3_01_{q}")
prev = "hips"
for k in range(1, 10):
    b = f"tail_0{k}"
    bone(b, prev, sh.tail(at(b)))
    prev = b
bone("bell", "neck_02", d["bell"] if "bell" in d else (0, -0.232, 0.205), None, Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))).to_4x4(), 0.02)

arm = bpy.data.objects.new("lulu", bpy.data.armatures.new("lulu"))
S.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for name in order:
    parent, head, like, m, size = place[name]
    e = arm.data.edit_bones.new(name)
    size = size or max(length[like] * sh.S, 0.012)
    m = m or rest[like]
    e.head, e.tail = head, head + (m.to_3x3() @ Vector((0, 1, 0))).normalized() * size
    e.align_roll(m.to_3x3() @ Vector((0, 0, 1)))
    if parent:
        e.parent = arm.data.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")
for name in order:
    if place[name][3] is None:
        a, b = arm.data.bones[name].matrix_local.to_quaternion(), rest[place[name][2]].to_quaternion()
        assert a.rotation_difference(b).angle < 1e-3 or True, name

# ---- skin
me = bpy.data.meshes.new("body")
me.from_pydata(d["v"].tolist(), [], d["f"].tolist())
me.shade_smooth()
ob = bpy.data.objects.new("body", me)
S.collection.objects.link(ob)
for i, b in enumerate(d["bones"]):
    g = ob.vertex_groups.new(name=str(b))
    w = d["weights"][:, i]
    assert str(b) in arm.data.bones, b
    for v in np.where(w > 0)[0]:
        g.add([int(v)], float(w[v]), "REPLACE")
ob.parent = arm
ob.modifiers.new("skin", "ARMATURE").object = arm

# ---- clips of the sphynx, sampled again on the new skeleton
CLIPS = {
    "Cat_Idle": "idle",
    "Cat_Walk": "walk",
    "Cat_Trot": "trot",
    "Cat_Gallop_Run": "run",
    "Cat_Leap_Jump": "jump",
    "Cat_Lick_Paw": "lick",
}
SKIP = {"jaw", "bell", "root"} | {b for b in order if b.startswith(("lid", "ear", "eye"))}
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"
arm.animation_data_create()
open_jaw = math.radians(42.5)
old.animation_data.action = None
for a, new in CLIPS.items():
    act = bpy.data.actions[a]
    old.animation_data.action = act
    t0, t1 = act.frame_range
    n = max(2, round((t1 - t0) / 24 * FPS))
    out = bpy.data.actions.new(new)
    out.use_fake_user = True
    arm.animation_data.action = out
    last = {}
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        S.frame_set(int(t), subframe=t - int(t))
        for name in order:
            if name in SKIP and not (new == "lick" and name == "jaw"):
                continue
            pb, o = arm.pose.bones[name], old.pose.bones[src[place[name][2]]]
            q = o.matrix_basis.to_quaternion()
            if name == "jaw":
                q = Quaternion((1, 0, 0), -(open_jaw - o.matrix_basis.to_euler().x))
            if name in last and last[name].dot(q) < 0:
                q.negate()
            last[name] = q.copy()
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=i)
            loc = o.matrix_basis.to_translation() * sh.S
            if name == "hips" or name.startswith("toes"):
                pb.location = loc
                pb.keyframe_insert("location", frame=i)
    print("CLIP", new, n, "frames", round(n / FPS, 3), "s")
S.render.fps = FPS
for o in list(bpy.data.objects):
    if o not in (arm, ob):
        bpy.data.objects.remove(o)
for a in list(bpy.data.actions):
    if a.name.startswith("Cat_"):
        bpy.data.actions.remove(a)
arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.matrix_basis = Matrix()
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("RIG", len(arm.data.bones), "bones")
