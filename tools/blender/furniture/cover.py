"""Puts the scooter of the game under its cover and lets it settle:  blender -b --factory-startup -P cover.py -- scooter.glb out.npz
The cover is sewn like a real one, a long tent closed at both ends with elastic in the hem. Processor only, half a minute."""
import os
import sys
import bpy
import numpy as np

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
ob = [o for o in S.objects if o.type == "MESH"]; bpy.ops.object.select_all(action="DESELECT")
for o in ob:
    o.select_set(True)
bpy.context.view_layer.objects.active = ob[0]; bpy.ops.object.join(); bike = bpy.context.object; bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply()
m = bike.modifiers.new("solid", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .035; bpy.ops.object.modifier_apply(modifier="solid"); bike.rotation_euler = (0, .10, 0)        # on its stand, leaning
V = np.array([v.co for v in bike.data.vertices]); print("BIKE", V.min(0).round(2), V.max(0).round(2))
c = bike.modifiers.new("c", "COLLISION"); bike.collision.thickness_outer = .010; bike.collision.cloth_friction = 8
NU, NV = 97, 73; t = np.linspace(-1, 1, NU); t = .45 * t + .55 * np.sin(t * np.pi / 2); s = np.linspace(-1, 1, NV); y0, y1 = V[:, 1].min() - .05, V[:, 1].max() + .09; half = np.maximum(1 - np.abs(t) ** 5, 0) ** .3; yy = (y0 + y1) / 2 + t * (y1 - y0) / 2
prof = np.interp(yy, [y0, y0 + .15, -.30, -.10, .25, .80, y1], [.98, 1.10, 1.32, 1.34, 1.05, 1.03, .92])                     # the front of the bike is towards -Y: tall there, low over the seat
A = s[None] * np.pi / 2; W = (.010 + .46 * half)[:, None]; X = W * np.sign(np.sin(A)) * np.abs(np.sin(A)) ** .6 + .09 * np.cos(A) * half[:, None]; Z = .055 + (prof[:, None] - .055) * np.abs(np.cos(A)) ** .45; Y = np.repeat(yy[:, None], NV, 1) + 0 * X
P = np.stack([X, Y, Z], -1); i = np.arange(NU * NV).reshape(NU, NV); F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist(); a, b = i[0], i[-1]
for e, r in ((a, 0), (b, 1)):                                                           # both ends sewn shut: left half on right half
    n = NV // 2; F += [[int(e[k]), int(e[k + 1]), int(e[NV - 2 - k]), int(e[NV - 1 - k])] for k in range(n - 1)] + [[int(e[n - 1]), int(e[n]), int(e[n + 1])]]
me = bpy.data.meshes.new("cover"); me.from_pydata(P.reshape(-1, 3).tolist(), [], F); o = bpy.data.objects.new("cover", me); S.collection.objects.link(o)
g = o.vertex_groups.new(name="hem"); [g.add([int(k)], w, "REPLACE") for q, w in ((0, 1), (1, .7), (2, .3), (NV - 1, 1), (NV - 2, .7), (NV - 3, .3)) for k in i[:, q]]
k = o.modifiers.new("cloth", "CLOTH"); q = k.settings; q.quality = 7; q.mass = .25; q.tension_stiffness = q.compression_stiffness = 15; q.shear_stiffness = 5; q.bending_stiffness = .5; q.air_damping = 3; q.vertex_group_shrink = "hem"; q.shrink_min = 0; q.shrink_max = .10; k.collision_settings.collision_quality = 3; k.collision_settings.distance_min = .006; k.collision_settings.use_self_collision = True; k.collision_settings.self_distance_min = .007
bpy.ops.mesh.primitive_plane_add(size=8); f_ = bpy.context.object; f_.modifiers.new("c", "COLLISION"); f_.collision.thickness_outer = .004; f_.collision.cloth_friction = 40
END = 55; k.point_cache.frame_end = END
for f in range(1, END + 1):
    S.frame_set(f)
e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = np.array([v.co for v in e.data.vertices]).reshape(NU, NV, 3)
for r, k_ in ((0, 1.0), (1, .45), (2, .15), (-1, 1.0), (-2, .45), (-3, .15)):                # the seam itself: the two lips meet, the rows behind follow
    q[r] += ((q[r] + q[r][::-1]) / 2 - q[r]) * k_
# where each thread is on the cut cloth: metres along, metres across
u = yy - y0; w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[NU // 2], axis=0), axis=1))]); R = np.stack(np.meshgrid(w, u)[::1], -1)
q = np.stack([q[..., 0], np.maximum(q[..., 2], .004), -q[..., 1]], -1); np.savez(out, P=q, rest=R); print("COVER", q.reshape(-1, 3).min(0).round(2), q.reshape(-1, 3).max(0).round(2))
