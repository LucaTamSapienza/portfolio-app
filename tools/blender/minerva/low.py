# The stone the game draws. The head gets most of the triangles: it is the one people look in the eye.
#   blender -b --factory-startup -P low.py -- <work folder> [head] [shoulder] [hand]
import bpy, bmesh, sys, numpy as np

a = sys.argv[sys.argv.index("--") + 1 :]
W = a[0]
want = dict(zip(("head", "body", "hand"), [int(v) for v in a[1:]] or (18500, 3600, 4400)))
bpy.ops.wm.open_mainfile(filepath=f"{W}/high.blend")
Ps, Is, HP, HN, n0 = [], [], [], [], 0


def arrays(me):
    p = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", p)
    n = np.empty_like(p)
    me.vertices.foreach_get("normal", n)
    return p.reshape(-1, 3), n.reshape(-1, 3)


for name, n in want.items():
    o = bpy.data.objects[name]
    p, q = arrays(o.data)
    HP.append(p)
    HN.append(q)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = n / sum(len(f.vertices) - 2 for f in o.data.polygons)
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="d")
    # what is under the water is never seen
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, -0.14), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.triangulate(b, faces=b.faces[:])
    b.to_mesh(o.data)
    b.free()
    p, _ = arrays(o.data)
    i = np.empty(len(o.data.polygons) * 3, "i4")
    o.data.loops.foreach_get("vertex_index", i)
    Ps.append(p)
    Is.append(i.reshape(-1, 3) + n0)
    n0 += len(p)
    print("low", name, len(p), "points", len(i) // 3, "triangles")
np.savez(f"{W}/low.npz", P=np.vstack(Ps), I=np.vstack(Is))
up = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]]
np.savez(f"{W}/high.npz", P=up(np.vstack(HP)), N=up(np.vstack(HN)))
