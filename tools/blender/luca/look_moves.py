"""Contact sheets of the actions, quick and grey: --only a,b --cam q3 --n 8"""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import scene

open_blend(opt("from", "09_luca"))
S = bpy.context.scene
rig = obj("rig")
names = opt("only").split(",")
az, n = float(opt("az", 35)), int(opt("n", 8))
S.render.engine = "BLENDER_WORKBENCH"
S.display.shading.light, S.display.shading.color_type, S.display.shading.show_cavity = "STUDIO", "MATERIAL", True
S.render.resolution_x, S.render.resolution_y = 300, 420
w = bpy.data.worlds.new("w")
S.world = w
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
S.collection.objects.link(cam)
S.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = float(opt("size", 2.3))
a = math.radians(az)
RIDE = ("ride", "mount", "dismount")
if any(x in RIDE for x in names):
    scene.mannequin()
for x in names:
    act = bpy.data.actions[x]
    rig.animation_data.action = act
    f0, f1 = act.frame_range
    for i in range(n):
        f = f0 + (f1 - f0) * i / (n - (0 if x in ("ride", "idle", "walk", "jog", "pet", "sit_wall", "hoop_aim") else 1))
        S.frame_set(int(round(f)))
        seated = x in ("ride",) or (x == "mount" and f > 40) or (x == "dismount" and f < 20)
        for o in bpy.data.objects:
            if o.name in ("ride", "walk"):
                o.hide_render = o.name != ("ride" if seated and "ride" in bpy.data.objects else "walk")
            if o.name.endswith("_lod1") or o.name in ("hair",):
                o.hide_render = True
        c = Vector((float(opt("cx", 0)), 0, float(opt("cz", 1.0))))
        if x in ("walk", "jog"):
            c.y = rig.pose.bones["pelvis"].head.y
        d = Vector((math.sin(a), math.cos(a), 0.12))
        cam.location = c + d * 6
        cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        S.render.filepath = os.path.join(TMP, "mv", f"{x}_{i:02d}.png")
        bpy.ops.render.render(write_still=True)
print("PICTURE", names)
