"""Some of his moves by themselves, without a body: --only a,b --out <raw.glb>. tools/assets/clips.mjs puts them in a finished model."""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from common import *

open_blend("09_luca")
only, rig = opt("only").split(","), obj("rig")
for a in list(bpy.data.actions):
    if a.name not in only:
        bpy.data.actions.remove(a)
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
for o in list(bpy.data.objects):
    if o != rig:
        bpy.data.objects.remove(o)
rig.name = "luca"
bpy.ops.export_scene.gltf(
    filepath=opt("out"),
    export_format="GLB",
    export_yup=True,
    export_animations=True,
    export_animation_mode="ACTIONS",
    export_anim_slide_to_zero=True,
    export_optimize_animation_size=True,
    export_def_bones=False,
    export_rest_position_armature=True,
    export_lights=False,
    export_cameras=False,
    export_force_sampling=True,
    export_frame_step=1,
    export_extras=False,
)
print("WROTE", sorted(a.name for a in bpy.data.actions))
