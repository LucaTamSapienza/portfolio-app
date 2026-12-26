"""Body and skeleton: MPFB (CC0) tuned to a lean 1.80 m guy of 22, on the Unreal-named game rig."""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import addon_utils

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True)  # this session only, preferences are not saved
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService
from bl_ext.blender_org.mpfb.services.locationservice import LocationService

macro = TargetService.get_default_macro_info_dict()
macro.update(gender=1.0, age=0.5, muscle=0.60, weight=0.45, proportions=0.72, height=0.56)
macro["race"] = dict(asian=0.12, caucasian=0.88, african=0.0)
human = HumanService.create_human(macro_detail_dict=macro, scale=0.1)
TG = LocationService.get_mpfb_data("targets")
for path, w in {
    "torso/torso-vshape-incr": 0.35,
    "torso/torso-muscle-dorsi-incr": 0.2,
    "neck/neck-circ-incr": None,
    "hands/l-hand-scale-incr": None,
}.items():
    f = os.path.join(TG, path + ".target.gz")
    if w and os.path.exists(f):
        TargetService.load_target(human, f, weight=w)
TargetService.bake_targets(human)
human.name = "body"
co = coords(human)
vg = human.vertex_groups["body"].index
ids = [v.index for v in human.data.vertices if any(g.group == vg for g in v.groups)]
h = co[ids, 2].max() - co[ids, 2].min()
print("HEIGHT", h)
k = 1.785 / h
co *= k
co[:, 2] += 0.026 - co[ids, 2].min()  # he stands in his shoes
set_coords(human, co)
rig = HumanService.add_builtin_rig(human, "game_engine")
rig.name = rig.data.name = "rig"
rig.data.bones["Root"].name = "root"
print(
    "BONES",
    [
        (b.name, [round(x, 3) for x in b.head_local], [round(x, 3) for x in b.tail_local])
        for b in rig.data.bones
        if not b.name[-2:] in ("_r",) and not any(s in b.name for s in ("ring", "pinky", "middle"))
    ],
)
print("GROUPS", len(human.vertex_groups), [g.name for g in human.vertex_groups if not g.name.startswith(("joint", "helper"))][:140])
print("MATS", [m.name if m else None for m in human.data.materials], "UV", [u.name for u in human.data.uv_layers], len(human.data.vertices))
save_blend("01_body")
