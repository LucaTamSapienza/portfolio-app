"""Is every wheel whole? Looks at a finished car from the side, as somebody across the road does.

blender -b --factory-startup -P whole.py -- car.glb...      (run gltfpack -noq first if the file is packed: whole.sh does)

Asks, for each wheel: does any part of the body pass in front of it, below the lip of the arch? Is there a dark hole behind it, or
does one see the road through? Does it stand on the ground? Exits with 1 when something is wrong, so build.sh and transplant.sh stop."""

import math
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def soup(objects):
    V, F, who, o = [], [], [], 0
    for ob in objects:
        me = ob.data
        me.calc_loop_triangles()
        n = len(me.vertices)
        v = np.empty(n * 3)
        me.vertices.foreach_get("co", v)
        M = np.array(ob.matrix_world)
        v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        V += v.tolist()
        names = [s.material.name if s.material else "?" for s in ob.material_slots] or ["?"]
        for t in me.loop_triangles:
            F.append([o + i for i in t.vertices])
            who.append(names[t.material_index])
        o += n
    return np.array(V), F, who


def family(o):
    while o:
        if o.name.startswith("wheel_"):
            return o.name[:8]
        o = o.parent
    return "body"


bad = 0
for path in sys.argv[sys.argv.index("--") + 1 :]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    by = {}
    for o in bpy.data.objects:
        if o.type == "MESH":
            by.setdefault(family(o), []).append(o)
    wheels = {k: soup(v) for k, v in by.items() if k != "body"}
    V, F, who = soup(by["body"])
    tree = BVHTree.FromPolygons(V.tolist(), F)
    said = [] if wheels else ["it has no wheel_* nodes: ask the near model"]
    for k, (W, _, _) in sorted(wheels.items()):
        lo, hi = W.min(0), W.max(0)
        mid = (lo + hi) / 2
        R = (hi[2] - lo[2]) / 2
        s = math.copysign(1, mid[0])
        face = hi[0] if s > 0 else lo[0]
        front, empty, asked = {}, 0, 0
        if abs(mid[0]) < 0.2:  # three wheels: the one in the middle lives under the nose
            continue
        if abs(lo[2]) > 0.015:
            said.append(f"{k} stops {lo[2]:.3f} m from the ground")
        for a in np.linspace(-0.96, 0.96, 25):
            for z in np.linspace(0.04, R * 1.96, 25):
                r = math.hypot(a * R, z - R)
                if r > R * 0.97:  # out of the tyre there must be something dark behind, not the other side of the road
                    continue
                h = tree.ray_cast(Vector((face + s * 0.5, mid[1] + a * R, z)), Vector((-s, 0, 0)), 0.5 - 0.004)
                asked += 1
                if h[0] is not None:
                    q = (who[h[2]], "under the axle" if z < R else "above it")
                    front[q] = front.get(q, 0) + 1
        # the upper edge of an arch may hide the top of a tyre by a finger. A sill may not hide anything
        for (m, where), n in front.items():
            if where == "under the axle" or n / asked > 0.08:
                said.append(f"{k}: {m} hides {100 * n / asked:.0f}% of it, {where}")
        for d in np.linspace(math.radians(30), math.radians(150), 9):
            q = R + 0.02
            p = Vector((face + s * 0.5, mid[1] + q * math.cos(d), R + q * math.sin(d)))
            if tree.ray_cast(p, Vector((-s, 0, 0)), 0.5 + abs(face) + 0.3)[0] is None:
                empty += 1
        if empty:
            said.append(f"{k}: the road shows through its arch in {empty} places of 9")
    print("WHOLE", path.split("/")[-1], "ok" if not said else "WRONG", "; ".join(said))
    bad += bool(said)
sys.stdout.flush()
if bad:
    raise SystemExit(1)
