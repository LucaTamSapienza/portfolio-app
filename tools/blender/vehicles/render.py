"""Render a saved build: blender -b file.blend -P render.py -- out.png --views a,b [--px 700]. Kept apart so building never waits for the GPU."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import look
a = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
bpy.ops.preferences.addon_enable(module="cycles")
if opt("--glb"):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module="cycles"); bpy.ops.import_scene.gltf(filepath=os.path.abspath(opt("--glb")))
    for k in ("steer", "wheel_front", "wheel_rear"):               # --steer 25 turns the bars, to prove that the pivots work
        if opt("--" + k):
            import math
            o = bpy.data.objects[k]; q = o.rotation_quaternion.copy(); o.rotation_mode = "QUATERNION"
            from mathutils import Quaternion
            o.rotation_quaternion = q @ Quaternion((0, 0, 1) if k == "steer" else (1, 0, 0), math.radians(float(opt("--" + k))))
look.stage(hdr=opt("--hdr", "urban.hdr"), sun=float(opt("--sun", 2.5)))
look.shoot(a[0], opt("--views", "side_l,back34_l").split(","), px=int(opt("--px", 700)), samples=int(opt("--samples", 24)), aspect=float(opt("--aspect", 1)), engine=opt("--engine", "cycles"))
print("LOOK", a[0])
