# The front of a real votive shield as a picture of heights.   blender -b --factory-startup -P relief.py -- <shield scan.glb> <work>
import bpy, sys, numpy as np
src, W = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); P = []
for o in bpy.context.scene.objects:
    if o.type == "MESH": a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", a); m = np.array(o.matrix_world); P.append(a.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
P = np.vstack(P); print("shield scan", len(P), P.min(0), P.max(0)); np.save(f"{W}/shield_points.npy", P.astype("f4"))
