"""Builds a room and keeps it.   blender -b --factory-startup -P build.py -- garage|office OUT.blend"""

import importlib, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from kit import *

name, out = sys.argv[sys.argv.index("--") + 1 :][:2]
clear()
room = importlib.import_module(name)
info = room.build()
for o in list(bpy.data.objects):
    if o.get("proto"):
        bpy.data.objects.remove(o)
S = bpy.context.scene
S["room"] = name
S["top"] = getattr(room, "TOP", 0.74)
S["bulb"] = [float(v) for v in info["bulb"]] if "bulb" in info else [0, 0, 0]


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


rows = sorted(((tris(o), o.name) for o in bpy.data.objects if o.type == "MESH"), reverse=True)
print("INFO triangles", sum(r[0] for r in rows), "objects", len(rows), rows[:24])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)
print("DONE", out)
