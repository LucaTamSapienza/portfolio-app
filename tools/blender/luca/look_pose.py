"""Quick look at the naked body in the riding pose on the box scooter."""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, scene

open_blend("01_body")
sk = fk.Skeleton(obj("rig"))
p = fk.ride_pose(sk)
p.apply()
print("POSE elbow stretch", p.stretch)
for s in "lr":
    G, P = p.solve()
    a, b, c = P["lowerarm_" + s], P["hand_" + s], P["middle_01_" + s]
    print(
        "POSE",
        s,
        "wrist bend",
        round(math.degrees((b - a).angle(c - b)), 1),
        "forearm slope",
        round(math.degrees(math.asin((b - a).normalized().z)), 1),
        {
            k: round(math.degrees(v.to_quaternion().angle))
            for k, v in p.local.items()
            if k.endswith("_" + s) and k[:3] in ("ind", "mid", "rin", "pin", "thu")
        },
    )
if opt("real"):
    bpy.ops.import_scene.gltf(filepath=os.path.join(WORK, "assets", "vehicles", "scooter.glb"))
else:
    scene.mannequin()
b = obj("body")
shade_smooth(b)
b.data.materials.clear()
b.data.materials.append(scene.material("t", (0.5, 0.4, 0.35), 0.6))
scene.light(opt("light", "day"))
scene.CAMS.update(
    ha=((-0.62, 0.30, 1.30), (-0.30, -0.21, 1.05), 70),
    hb=((-0.62, -0.52, 1.12), (-0.29, -0.22, 1.05), 70),
    hc=((-0.02, 0.02, 0.93), (-0.30, -0.20, 1.05), 60),
    hd=((-0.36, -0.10, 1.50), (-0.30, -0.20, 1.05), 60),
)
scene.render(
    (opt("cams") or "side,back,q3,front").split(","),
    os.path.join(PICS, "pose"),
    samples=16,
    engine=opt("engine") or "BLENDER_EEVEE_NEXT",
    px=tuple(int(v) for v in opt("px", "480x640").split("x")),
)
