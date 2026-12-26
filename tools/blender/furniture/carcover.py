"""A fitted sheet over a car, sewn and let go:  blender -b --factory-startup -P carcover.py -- car.glb out.json
The cut follows the outline of the car and is a size too big, as they all are, in heavy stuff that folds wide. It falls, an elastic gathers the hem under the
bumpers, and the mirrors, that come out only once the cloth has landed, pull at it. Processor only, three minutes."""
import json
import os
import sys
import bpy
import numpy as np
from mathutils.geometry import convex_hull_2d

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
STEP, LOOSE, LONG, HEM, END = .036, .018, .022, .27, 90
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
ob = [o for o in S.objects if o.type == "MESH"]; bpy.ops.object.select_all(action="DESELECT")
for o in ob:
    o.select_set(True)
bpy.context.view_layer.objects.active = ob[0]
if len(ob) > 1:
    bpy.ops.object.join()
car = bpy.context.object; bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply(); raw = np.array([v.co for v in car.data.vertices])
m = car.modifiers.new("solid", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .032; bpy.ops.object.modifier_apply(modifier="solid")
V = np.array([v.co for v in car.data.vertices]); y0, y1, top = V[:, 1].min(), V[:, 1].max(), V[:, 2].max(); print("CAR", V.min(0).round(2), V.max(0).round(2), len(V))

# the mirrors are folded in when the sheet comes down
MIRROR, WAIST = (np.abs(V[:, 0]) > .79) & (V[:, 2] > .80), .79
car.shape_key_add(name="Basis"); key = car.shape_key_add(name="out"); basis = car.data.shape_keys.key_blocks["Basis"]
flat = V.copy(); flat[MIRROR, 0] = np.sign(V[MIRROR, 0]) * (WAIST - .03 + .06 * (np.abs(V[MIRROR, 0]) - WAIST))
basis.data.foreach_set("co", flat.astype("f4").ravel()); car.data.vertices.foreach_set("co", flat.astype("f4").ravel()); key.data.foreach_set("co", V.astype("f4").ravel())
key.value = 0; key.keyframe_insert("value", frame=25); key.value = 1; key.keyframe_insert("value", frame=52)
car.modifiers.new("c", "COLLISION"); car.collision.thickness_outer = .008; car.collision.cloth_friction = 2; car.collision.damping = .4

# the cut: at each station the outline pulled tight around the car, down to the ground, a little loose, and the angle under the windscreen filled in
ys = np.arange(y0 - .001, y1 + .03, .03); rows = []
for y in ys:
    q = flat[np.abs(flat[:, 1] - np.clip(y, y0 + .02, y1 - .02)) < .045][:, [0, 2]]; q = np.vstack([q, q * [-1, 1]]); w = np.abs(q[q[:, 1] > .25][:, 0]).max(); q = np.vstack([q, [[w, 0], [-w, 0]]])
    h = q[convex_hull_2d(q.tolist())]; a = np.arctan2(h[:, 1] - .3, h[:, 0]); rows.append(h[np.argsort(a)])
A = np.linspace(-np.pi / 2, np.pi * 1.5, 160, endpoint=False); R = []
for h in rows:                                                                         # each outline as rays from a point of its own
    c = np.array([0, .3]); d = np.stack([np.cos(A), np.sin(A)], 1); n = np.roll(h, -1, 0) - h; nn = np.stack([n[:, 1], -n[:, 0]], 1); l = np.linalg.norm(nn, axis=1); ok = l > 1e-6; nn = nn[ok] / l[ok, None]; k = ((h[ok] - c) * nn).sum(1); s = np.sign(k); s[s == 0] = 1; nn *= s[:, None]; k *= s
    p = d @ nn.T; R.append(np.where(p > 1e-4, k / np.maximum(p, 1e-4), 1e9).min(1))
R = np.array(R)
for _ in range(60):                                                                    # cloth spans a hollow: along the car no outline is deeper than halfway between its neighbours, less a hair
    R[1:-1] = np.maximum(R[1:-1], (R[:-2] + R[2:]) / 2 - .0011)
R += LOOSE; Y = (ys - (y0 + y1) / 2) * (1 + 2 * LONG / (y1 - y0)) + (y0 + y1) / 2
P = np.stack([np.cos(A)[None] * R, np.repeat(Y[:, None], len(A), 1), .3 + np.sin(A)[None] * R], -1); NU, NV = P.shape[:2]; i = np.arange(NU * NV).reshape(NU, NV); j = np.roll(i, -1, 1); F = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4).tolist() + [i[0].tolist()[::-1], i[-1].tolist()]
me = bpy.data.meshes.new("cover"); me.from_pydata(P.reshape(-1, 3).tolist(), [], F); o = bpy.data.objects.new("cover", me); S.collection.objects.link(o); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
m = o.modifiers.new("weave", "REMESH"); m.mode = "VOXEL"; m.voxel_size = STEP; bpy.ops.object.modifier_apply(modifier="weave")
m = o.modifiers.new("iron", "SMOOTH"); m.factor = .5; m.iterations = 14; bpy.ops.object.modifier_apply(modifier="iron")
import bmesh
b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().z < HEM or (f.normal.z < -.5 and f.calc_center_median().z < .4)], context="FACES"); loose = [v for v in b.verts if not v.link_faces]; bmesh.ops.delete(b, geom=loose, context="VERTS"); b.to_mesh(o.data)
rest = np.array([v.co for v in o.data.vertices]); edge = {v.index for e in b.edges if e.is_boundary for v in e.verts}; b.free(); print("SHEET", len(rest), "threads", rest.min(0).round(2), rest.max(0).round(2), "hem", len(edge))

# an elastic all round, stronger at the two ends
g = o.vertex_groups.new(name="hem"); d = np.min(np.linalg.norm(rest[:, None, ::1] - rest[sorted(edge)][None], axis=2), 1); ends = np.clip((np.abs(rest[:, 1] - (y0 + y1) / 2) - (y1 - y0) / 2 + .55) / .45, 0, 1); pull = np.clip(1 - d / .055, 0, 1) * (.35 + .65 * ends)
for k in np.nonzero(pull > .02)[0]:
    g.add([int(k)], float(pull[k]), "REPLACE")
c = o.modifiers.new("cloth", "CLOTH"); q = c.settings; q.quality = 7; q.mass = .5; q.tension_stiffness = 45; q.compression_stiffness = 6; q.shear_stiffness = 5; q.bending_stiffness = 22; q.tension_damping = 8; q.compression_damping = 2; q.air_damping = 2; q.vertex_group_shrink = "hem"; q.shrink_min = 0; q.shrink_max = .22
q = c.collision_settings; q.collision_quality = 4; q.distance_min = .006; q.use_self_collision = True; q.self_distance_min = .005; q.self_friction = 2
bpy.ops.mesh.primitive_plane_add(size=12); f_ = bpy.context.object; f_.modifiers.new("c", "COLLISION"); f_.collision.thickness_outer = .004; f_.collision.cloth_friction = 30
c.point_cache.frame_end = END
for f in range(1, END + 1):
    S.frame_set(f)
e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = np.array([v.co for v in e.vertices]); F = np.array([list(p.vertices) + [p.vertices[-1]] * (4 - len(p.vertices)) for p in e.polygons if len(p.vertices) < 5])
E = np.array([ed.vertices for ed in e.edges]); E = np.vstack([E, E[:, ::-1]]); rim = np.zeros(len(q), bool); rim[sorted(edge)] = True; E = E[~rim[E[:, 0]] | rim[E[:, 1]]]; n = np.maximum(np.bincount(E[:, 0], minlength=len(q)), 1)[:, None]   # the hem only listens to the hem
def relax(q, k):
    m = np.zeros_like(q); np.add.at(m, E[:, 0], q[E[:, 1]]); return q + (m / n - q) * k
for _ in range(22):                                                                    # a crease shorter than a hand is the machine's, not the cloth's: there and back, so that the rest does not shrink
    q = relax(relax(q, .52), -.545)
print("DOWN", q.min(0).round(2), q.max(0).round(2)); lay = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], -1).round(4).ravel().tolist()
json.dump({"P": lay(q), "rest": lay(rest), "F": F.ravel().tolist(), "hem": sorted(map(int, edge))}, open(out, "w"))   # tools/assets/carcover.mjs takes it from here
