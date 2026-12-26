# A left hand closed around a pole, borrowed from Luca on his scooter: the two fingers that rest on the brake close like the others.
#   blender -b --factory-startup -P grip.py -- <09_luca.blend, see tools/blender/luca> <out.blend>
import bpy, sys, numpy as np
from mathutils import Quaternion

src, out = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.open_mainfile(filepath=src)
S = bpy.context.scene
rig, body = bpy.data.objects["rig"], bpy.data.objects["body"]
rig.animation_data_create()
act = bpy.data.actions["ride"]
rig.animation_data.action = act
if getattr(act, "slots", None):
    rig.animation_data.action_slot = act.slots[0]
S.frame_set(20)
B = rig.pose.bones
bpy.context.view_layer.update()
keep = {b.name: b.matrix_basis.copy() for b in B}
rig.animation_data.action = None
for b in B:
    b.matrix_basis = keep[b.name]
q = {k: B[f"ring_0{k}_l"].matrix_basis.to_quaternion() for k in (1, 2, 3)}
print("CURL", [round(np.degrees(v.angle), 1) for v in q.values()], [np.round(v.axis, 2).tolist() for v in q.values()])
for f, more in (("index", 0.92), ("middle", 1.0), ("ring", 1.04), ("pinky", 1.0)):
    for k in (1, 2, 3):
        b = B[f"{f}_0{k}_l"]
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion(q[k].axis, q[k].angle * more)
bpy.context.view_layer.update()
W = rig.matrix_world
J = {n: np.array(W @ B[n].head) for n in ("hand_l", "lowerarm_l")}
ring = np.array(
    [W @ B[f"{f}_0{k}_l"].tail for f in ("index", "middle", "ring", "pinky") for k in (1, 2)]
    + [W @ B[f"{f}_01_l"].head for f in ("index", "middle", "ring", "pinky")]
)
print("JOINTS", J, "middle of the fist", ring.mean(0).round(4))
me = bpy.data.meshes.new_from_object(body.evaluated_get(bpy.context.evaluated_depsgraph_get()))
me.transform(body.matrix_world)
o = bpy.data.objects.new("mano", me)
for x in list(S.objects):
    bpy.data.objects.remove(x)
S.collection.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=out)
