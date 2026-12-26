"""Is the light model still the same car?  blender -b --factory-startup -P same.py -- whole.glb light.glb [centimetres]
Looks at both from the sides, from the ends and from above, along the same three thousand lines. Where one meets metal and the other a hole, or a dent deeper than allowed, a door has opened.
Exits with 1 when more than two lines in a hundred disagree: this is how black triangles on a door are found before anybody rides past them."""

import os
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1 :]
far = float(a[2]) / 100 if len(a) > 2 else 0.02


def solid(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    V, F = [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith("wheel"):
            continue
        me = o.data
        me.calc_loop_triangles()
        k = len(V)
        V += [o.matrix_world @ v.co for v in me.vertices]
        F += [tuple(i + k for i in t.vertices) for t in me.loop_triangles]
    return BVHTree.FromPolygons(V, F), np.array(V)


one, V = solid(a[0])
two, _ = solid(a[1])
lo, hi = V.min(0), V.max(0)
rng = np.random.default_rng(5)
bad = {}
n = 0
# above the sills only: under them there are wheels, and what is under a car is nobody's business
for name, axis, sign in (("left", 0, 1), ("right", 0, -1), ("front", 1, -1), ("back", 1, 1), ("above", 2, 1)):
    for u in rng.uniform(0.04, 0.96, (600, 3)):
        p = lo + (hi - lo) * u
        p[2] = max(p[2], 0.62) if axis != 2 else p[2]
        p[axis] = (hi if sign > 0 else lo)[axis] + sign
        d = Vector([-sign * (i == axis) for i in range(3)])
        q, r = one.ray_cast(Vector(p), d), two.ray_cast(Vector(p), d)
        if q[0] is None and r[0] is None:
            continue
        n += 1
        if q[0] is None or r[0] is None or abs(q[3] - r[3]) > far:
            bad[name] = bad.get(name, 0) + 1
wrong = sum(bad.values())
print("SAME", a[1].split("/")[-1], "ok" if wrong <= n * 0.02 else "WRONG", f"{wrong} of {n} lines differ", bad or "")
sys.stdout.flush()
os._exit(0 if wrong <= n * 0.02 else 1)
