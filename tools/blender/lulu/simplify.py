"""High resolution half to game mesh: Lulù's proportions, fewer triangles, then the mirrored whole.

blender -b -P simplify.py -- <work dir> <triangles of one half> <out.npz>
"""
import bpy, sys, numpy as np
from os.path import join, dirname, abspath
sys.path.insert(0, dirname(abspath(__file__)))
import shape as sh
W, TRIS, OUT = sys.argv[sys.argv.index("--") + 1:]
TRIS = int(TRIS)
bpy.ops.wm.read_factory_settings(use_empty=True)
d = np.load(join(W, "half.npz"))
v, f = d["v"], d["f"]


def bump(p, c, r):
    return np.exp(-(((p - np.asarray(c)) / np.asarray(r)) ** 2).sum(-1))


m = bpy.data.meshes.new("half")
m.from_pydata(v.tolist(), [], f.tolist())
o = bpy.data.objects.new("half", m)
bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.objects.active = o

# where detail is worth its triangles: lids, nose, mouth, then ears and paws
w = 0.06 + 0.10 * (v[:, 1] < -0.18) * (v[:, 2] > 0.21)
w += 0.9 * bump(v, (0.018, -0.232, 0.292), (0.014, 0.016, 0.011))
w += 0.7 * bump(v, (0.005, -0.250, 0.268), (0.012, 0.012, 0.012))
w += 0.25 * bump(v, (0.010, -0.230, 0.250), (0.02, 0.03, 0.012))
er = np.linalg.norm(v - sh.head(sh.EYE_C), axis=1)
w[(er < sh.EYE_R * sh.H + 0.0008) & (v[:, 1] > sh.head(sh.EYE_C)[1] - 0.004)] = 0.0          # the socket is never seen
w += 0.16 * (v[:, 2] < 0.024) + 0.05 * (v[:, 2] < 0.10)
g = o.vertex_groups.new(name="keep")
for lvl in np.unique(np.round(w, 2)):
    g.add(np.where(np.round(w, 2) == lvl)[0].tolist(), float(min(lvl, 1)), "REPLACE")
mod = o.modifiers.new("d", "DECIMATE")
mod.ratio = TRIS / len(f)
mod.vertex_group = "keep"
mod.invert_vertex_group = True     # the modifier eats the group, so hand it the opposite
mod.vertex_group_factor = 4.0
mod.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier="d")
v = np.array([x.co for x in m.vertices])
m.calc_loop_triangles()
f = np.array([t.vertices[:] for t in m.loop_triangles])
e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
u, c = np.unique(e, axis=0, return_counts=True)
rim = np.unique(u[c == 1])
print("SIMPLE verts", len(v), "tris", len(f), "rim", len(rim), "worst rim x mm", 1000 * np.abs(v[rim, 0]).max(), "non manifold", (c > 2).sum())
v[rim, 0] = 0
v[:, 0] = np.maximum(v[:, 0], 0)
n = len(v)
back = np.arange(n)
back[~np.isin(np.arange(n), rim)] = n + np.arange(n - len(rim))
other = np.setdiff1d(np.arange(n), rim)
V = np.vstack([v, v[other] * [-1, 1, 1]])
F = np.vstack([f, back[f][:, ::-1]])
t = V[F]
if np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() < 0:      # normals must look outwards
    F = F[:, ::-1]
mirror = np.r_[back, other]          # index of the twin of every vertex
np.savez(OUT, v=V, f=F, mirror=mirror, half=n)
