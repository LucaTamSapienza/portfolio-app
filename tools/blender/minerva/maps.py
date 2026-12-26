# One map off the high stone.   blender -b --factory-startup -P maps.py -- <work> <normal|shade|marks> [size]
import bpy, sys, os

sys.path.insert(0, os.path.dirname(__file__))
from stone import *

W, what, *r = sys.argv[sys.argv.index("--") + 1 :]
size = int(r[0]) if r else 2048
S, high, low, img = ready(W, size, {"normal": 4, "shade": 40, "marks": 1}[what])
B = S.render.bake
if what == "normal":
    B.normal_space = "TANGENT"
    bpy.ops.object.bake(type="NORMAL")
if what == "marks":
    show_marks(high)
    bpy.ops.object.bake(type="EMIT")
if what == "shade":
    metal(W)
    S.world = bpy.data.worlds.new("w")
    S.world.light_settings.distance = 0.9
    bpy.ops.object.bake(type="AO")
a = grab(img, f"{W}/{what}.npy")
print("map", what, a.shape, a.min(), a.mean(), a.max())
