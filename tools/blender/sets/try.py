"""One picture of a room before any baking.   blender -b room.blend -P try.py -- OUT.jpg cam [w h spp exposure bulb day screen]"""

import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from kit import *
import look, lamps

a = sys.argv[sys.argv.index("--") + 1 :]
out, cam = a[0], a[1]
w, h, spp = (int(v) for v in (a[2:5] or (960, 540, 24)))
ex, bulb, day, scr = (
    float(v) for v in ([x for x in a[5:9] if x != "--rest"] + ["0", "1", "1", "1"][len([x for x in a[5:9] if x != "--rest"]) :])
)
room = bpy.context.scene["room"]
lamps.light(room, dict(bulb=bulb, day=day, screen=scr), colour=True)
c = bpy.data.objects.get(cam)
if "--rest" in a:  # the pieces as they wait on the bench
    kids = [o for o in bpy.data.objects if o.get("under", "").startswith("part_")]
    rel = {k.name: bpy.data.objects[k["under"]].matrix_world.inverted() @ k.matrix_world for k in kids}
    for o in bpy.data.objects:
        if o.name.startswith("part_"):
            o.matrix_world = bpy.data.objects["rest_" + o.name[5:]].matrix_world
    for k in kids:
        k.matrix_world = bpy.data.objects[k["under"]].matrix_world @ rel[k.name]
    for n in ("cables",):
        bpy.data.objects[n].hide_render = True
if c:
    at = CI @ c.matrix_world.translation
    to, fov = c["look"], c["fov"]
else:
    v = [float(x) for x in cam.split(",")]
    at, to, fov = v[:3], v[3:6], v[6]
look.shot(out, at, to, fov, w, h, spp, ex)
