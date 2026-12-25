# From a statuette of forty centimetres to a head of four metres and a half: base sawn off, nose given back but for its tip.
#   blender -b --factory-startup -P sculpt.py -- <scan.glb> <out folder>
import bpy, sys, os, numpy as np
from mathutils import Matrix
src, out = sys.argv[sys.argv.index("--") + 1:][:2]; os.makedirs(out, exist_ok=True)
SCALE, WATER, SAW = 13.2, 0.181, 0.120          # times larger; heights on the statuette, metres
LEAN, NOD = -6.5, -3.0                         # degrees
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.object
o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix()
# out of Blender's axes: x right, y up, z towards who looks at her
me = o.data; n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); P = np.c_[co[:, 0], co[:, 2], -co[:, 1]]

def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def noise(p, f, seed=0):
    """Value noise on a lattice, -1 to 1."""
    q = p * f + 31.7 * seed; i = np.floor(q).astype(np.int64); t = q - i; t = t * t * (3 - 2 * t); r = 0
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); k = i + d; h = (k[:, 0] * 374761393 + k[:, 1] * 668265263 + k[:, 2] * 1274126177 + seed * 9176) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h = (h ^ (h >> 16)) / 0xffffffff
        r = r + h * np.prod(np.where(d, t, 1 - t), axis=1)
    return r * 2 - 1

# the nose, Greek: one straight line from the forehead, wider at the wings, and a break where the tip was
XM, TOP, TIP, FOOT = -0.0020, 0.336, 0.2705, 0.2615
x, y, z = P[:, 0] - XM, P[:, 1], P[:, 2]; near = (np.abs(x) < 0.03) & (y > 0.252) & (y < 0.352) & (z > 0.085)
k = np.clip((TOP - y) / (TOP - TIP), 0, 1); ridge = 0.1212 + (0.1445 - 0.1212) * k ** 1.12
under = smooth(FOOT - 0.0005, TIP + 0.0015, y); ridge = np.where(y < TIP, 0.112 + (ridge - 0.112) * under, ridge)
wide = 0.0082 + 0.0036 * k + 0.0052 * smooth(0.296, 0.274, y); u = np.abs(x) / wide
wing = 0.0150 * np.exp(-((y - 0.2738) / 0.0062) ** 2) * np.exp(-((np.abs(x) - 0.0132) / 0.0048) ** 2); body = ridge - 0.0165 * np.clip(u - 0.22, 0, None) ** 2.1; body = np.maximum(body, np.where(wing > 0.002, 0.1085 + wing, 0))
# two dark commas where she would breathe
body -= 0.0045 * np.exp(-((y - 0.2655) / 0.0022) ** 2) * np.exp(-((np.abs(x) - 0.0066) / 0.0024) ** 2)
# the break: a tilted plane, rough as marble breaks
cut = 0.1335 + (y - 0.2735) * 0.42 + x * 0.10 + noise(P, 210, 1) * 0.0009 + noise(P, 520, 2) * 0.00045; body = np.minimum(body, cut)
fade = smooth(0.0265, 0.019, np.abs(x)) * smooth(0.256, 0.262, y) * smooth(0.349, 0.336, y); goal = z + (body - z) * fade; s = 0.0016
grown = np.where(near, s * np.logaddexp(z / s, goal / s) - s * np.log(2) * np.exp(-((goal - z) / (3 * s)) ** 2), z); z2 = np.where(near, np.maximum(grown, z), z); print("nose moved", int((z2 - z > 1e-4).sum()), "points, at most", round(float((z2 - z).max()) * 1000, 1), "mm")
P[:, 2] = z2

# larger, standing on the water: y = 0 is the surface
c = P[(P[:, 1] > SAW)]; mid = [(c[:, 0].min() + c[:, 0].max()) / 2, WATER, (c[:, 2].min() + c[:, 2].max()) / 2]; P = (P - mid) * SCALE
# she has settled unevenly, as heavy things do: a little to her left, and her eyes a touch above the horizon
a, e = np.radians(LEAN), np.radians(NOD); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]]); P = P @ R.T
co = np.c_[P[:, 0], -P[:, 2], P[:, 1]]; me.vertices.foreach_set("co", co.ravel()); me.update()
import bmesh
b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, -0.30), plane_no=(0, 0, 1), clear_inner=True); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); b.to_mesh(me); b.free()
m = o.modifiers.new("skin", "REMESH"); m.mode = "VOXEL"; m.voxel_size = 0.0088; m.adaptivity = 0; bpy.ops.object.modifier_apply(modifier="skin")
m = o.modifiers.new("calm", "CORRECTIVE_SMOOTH"); m.iterations = 1; m.factor = 0.3; m.use_only_smooth = False; bpy.ops.object.modifier_remove(modifier="calm")
# voxels may leave crumbs: keep the largest piece
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT"); all_ = sorted([q for q in bpy.context.scene.objects if q.type == "MESH"], key=lambda q: -len(q.data.vertices))
for q in all_[1:]: bpy.data.objects.remove(q)
o = all_[0]; o.name = "high"; me = o.data; me.materials.clear(); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth()
for a in list(me.uv_layers): me.uv_layers.remove(a)
n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); nn = np.empty(n * 3); me.vertices.foreach_get("normal", nn); nn = nn.reshape(-1, 3)
np.savez(f"{out}/high.npz", P=np.c_[co[:, 0], co[:, 2], -co[:, 1]].astype("f4"), N=np.c_[nn[:, 0], nn[:, 2], -nn[:, 1]].astype("f4")); bpy.ops.wm.save_as_mainfile(filepath=f"{out}/high.blend", compress=True)
print("high", n, "points", len(me.polygons), "faces, box", co.min(0).round(2), co.max(0).round(2))
