"""Render a saved build: blender -b file.blend -P render.py -- out.png --views a,b [--px 700]. Kept apart so building never waits for the GPU."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import look
a = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
bpy.ops.preferences.addon_enable(module="cycles")
look.stage(hdr=opt("--hdr", "urban.hdr"), sun=float(opt("--sun", 2.5)))
look.shoot(a[0], opt("--views", "side_l,back34_l").split(","), px=int(opt("--px", 700)), samples=int(opt("--samples", 24)), aspect=float(opt("--aspect", 1)), engine=opt("--engine", "cycles"))
print("LOOK", a[0])
