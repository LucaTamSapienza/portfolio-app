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
def solid():
    m = car.modifiers.new("solid", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .032; bpy.context.view_layer.objects.active = car; bpy.ops.object.modifier_apply(modifier="solid"); return np.array([v.co for v in car.data.vertices])
A = np.linspace(-np.pi / 2, np.pi * 1.5, 160, endpoint=False); D = np.stack([np.cos(A), np.sin(A)], 1)
def outline(V, y):                                                                     # pulled tight around the car at one station, down to the ground, as rays from a point of its own
    q = V[np.abs(V[:, 1] - y) < .045][:, [0, 2]]; q = np.vstack([q, q * [-1, 1]]); w = np.abs(q[q[:, 1] > .25][:, 0]).max(); q = np.vstack([q, [[w, 0], [-w, 0]]])
    h = q[convex_hull_2d(q.tolist())]; h = h[np.argsort(np.arctan2(h[:, 1] - .3, h[:, 0]))]; n = np.roll(h, -1, 0) - h; nn = np.stack([n[:, 1], -n[:, 0]], 1); l = np.linalg.norm(nn, axis=1); ok = l > 1e-6; nn = nn[ok] / l[ok, None]; k = ((h[ok] - [0, .3]) * nn).sum(1); s = np.sign(k); s[s == 0] = 1; nn *= s[:, None]; k *= s
    p = D @ nn.T; return np.where(p > 1e-4, k / np.maximum(p, 1e-4), 1e9).min(1)
def tube(name, R, Y):
    P = np.stack([D[:, 0][None] * R, np.repeat(Y[:, None], len(A), 1), .3 + D[:, 1][None] * R], -1); NU, NV = P.shape[:2]; i = np.arange(NU * NV).reshape(NU, NV); j = np.roll(i, -1, 1); F = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4).tolist() + [i[0].tolist()[::-1], i[-1].tolist()]
    me = bpy.data.meshes.new(name); me.from_pydata(P.reshape(-1, 3).tolist(), [], F); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
V = solid(); y0, y1, top = V[:, 1].min(), V[:, 1].max(), V[:, 2].max(); print("CAR", V.min(0).round(2), V.max(0).round(2), len(V))
# a car is hollow and cloth finds every way in: a full body fills it, a finger inside its skin
ys = np.arange(y0 + .05, y1 - .05, .03); body = V[(np.abs(V[:, 0]) < .79) | (V[:, 2] < .8)]; R = np.array([outline(body, y) for y in ys]); R = np.min([np.roll(np.pad(R, ((2, 2), (0, 0)), "edge"), k, 0)[2:-2] for k in range(-2, 3)], 0) - .012
fill = tube("fill", R, ys); bpy.ops.object.select_all(action="DESELECT"); fill.select_set(True); car.select_set(True); bpy.context.view_layer.objects.active = car; bpy.ops.object.join(); V = solid(); print("FULL", V.min(0).round(2), V.max(0).round(2), len(V))

# the mirrors are folded in when the sheet comes down
MIRROR, WAIST = (np.abs(V[:, 0]) > .79) & (V[:, 2] > .80), .79
car.shape_key_add(name="Basis"); key = car.shape_key_add(name="out"); basis = car.data.shape_keys.key_blocks["Basis"]
flat = V.copy(); flat[MIRROR, 0] = np.sign(V[MIRROR, 0]) * (WAIST - .03 + .06 * (np.abs(V[MIRROR, 0]) - WAIST))
basis.data.foreach_set("co", flat.astype("f4").ravel()); car.data.vertices.foreach_set("co", flat.astype("f4").ravel()); key.data.foreach_set("co", V.astype("f4").ravel())
key.value = 0; key.keyframe_insert("value", frame=25); key.value = 1; key.keyframe_insert("value", frame=52)
car.modifiers.new("c", "COLLISION"); car.collision.thickness_outer = .008; car.collision.cloth_friction = 2; car.collision.damping = .4

# the cut: the outline at each station, a little loose, and the angle under the windscreen filled in
ys = np.arange(y0 - .001, y1 + .03, .03); R = np.array([outline(flat, np.clip(y, y0 + .02, y1 - .02)) for y in ys])
for _ in range(60):                                                                    # cloth spans a hollow: along the car no outline is deeper than halfway between its neighbours, less a hair
    R[1:-1] = np.maximum(R[1:-1], (R[:-2] + R[2:]) / 2 - .0011)
R += LOOSE; Y = (ys - (y0 + y1) / 2) * (1 + 2 * LONG / (y1 - y0)) + (y0 + y1) / 2
o = tube("cover", R, Y); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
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
from mathutils.bvhtree import BVHTree
tree = BVHTree.FromPolygons(V.tolist(), [list(p.vertices) for p in car.data.polygons]); deep = 0
for k, p in enumerate(q):                                                              # what the ironing pressed into the car comes back out
    at, n_, _, _ = tree.find_nearest(p.tolist()); h = float((p - np.array(at)) @ np.array(n_)); deep = min(deep, h); q[k] = p + np.array(n_) * max(0, .012 - h) if h < .012 else p
print("DEEPEST", round(deep, 3)); assert deep > -.05, "the sheet went through the car"
print("DOWN", q.min(0).round(2), q.max(0).round(2)); lay = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], -1).round(4).ravel().tolist()
json.dump({"P": lay(q), "rest": lay(rest), "F": F.ravel().tolist(), "hem": sorted(map(int, edge))}, open(out, "w"))   # tools/assets/carcover.mjs takes it from here
