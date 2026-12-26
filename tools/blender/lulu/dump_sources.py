"""Read the two source models once and store them as plain arrays, so the sculpting runs outside Blender.

blender -b -P dump_sources.py -- <sphynx.glb> <curious.glb> <out dir>
"""

import bpy, sys, numpy as np
from os.path import join

sphynx, curious, out = sys.argv[sys.argv.index("--") + 1 :]


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Icosphere")]


def arrays(o):
    m = o.data
    m.calc_loop_triangles()
    v = np.array([o.matrix_world @ x.co for x in m.vertices])
    f = np.array([t.vertices[:] for t in m.loop_triangles])
    return v, f


data = {}
objs = load(sphynx)
for o in objs:
    n = o.material_slots[0].material.name
    v, f = arrays(o)
    data[f"{n}_v"], data[f"{n}_f"] = v, f
    if n.startswith("Sphinx"):
        w = np.zeros((len(v), len(o.vertex_groups)), np.float32)
        for i, x in enumerate(o.data.vertices):
            for g in x.groups:
                w[i, g.group] = g.weight
        data["weights"] = w
        data["groups"] = np.array([g.name for g in o.vertex_groups])
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
data["bones"] = np.array([b.name for b in arm.data.bones])
data["heads"] = np.array([arm.matrix_world @ b.head_local for b in arm.data.bones])
data["tails"] = np.array([arm.matrix_world @ b.tail_local for b in arm.data.bones])
np.savez(join(out, "sphynx.npz"), **data)

data = {}
for i, o in enumerate(load(curious)):
    data[f"v{i}"], data[f"f{i}"] = arrays(o)
    print("PART", i, o.name, len(data[f"v{i}"]))
np.savez(join(out, "curious.npz"), **data)
