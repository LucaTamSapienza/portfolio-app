# The head the game draws: two levels of detail that share one unfolding.
#   blender -b --factory-startup -P low.py -- <work folder> [triangles] [triangles far]
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; W = a[0]; N0 = int(a[1]) if len(a) > 1 else 28000; N1 = int(a[2]) if len(a) > 2 else 5000
bpy.ops.wm.open_mainfile(filepath=f"{W}/high.blend"); high = bpy.data.objects["high"]
def fewer(src, n, name):
    o = src.copy(); o.data = src.data.copy(); o.name = o.data.name = name; bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = n / sum(len(p.vertices) - 2 for p in o.data.polygons); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d"); return o
low = fewer(high, N0 + 1500, "low")
# what is under the water is never seen
import bmesh
b = bmesh.new(); b.from_mesh(low.data); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, -0.16), plane_no=(0, 0, 1), clear_inner=True); bmesh.ops.triangulate(b, faces=b.faces[:]); b.to_mesh(low.data); b.free()
me = low.data; print("low", len(me.vertices), "points", len(me.polygons), "triangles")
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); tri = np.empty(len(me.polygons) * 3, dtype=np.int32); me.loops.foreach_get("vertex_index", tri)
np.savez(f"{W}/low.npz", P=co.reshape(-1, 3).astype("f4"), I=tri.reshape(-1, 3)); bpy.ops.wm.save_as_mainfile(filepath=f"{W}/low.blend", compress=True)
