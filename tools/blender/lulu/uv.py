"""Mark regions and seams on the bound mesh and unwrap it, both sides on their own texels.

blender -b -P uv.py -- <rig.blend> <skin.npz> <out.blend>
Regions are kept as a face attribute: 0 coat, 1 head, 2 inner ear, 3 mouth, 4 socket, 5 sole.
"""

import bpy, bmesh, sys, heapq, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC, SKIN, OUT = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.open_mainfile(filepath=SRC)
ob = bpy.data.objects["body"]
me = ob.data
d = np.load(SKIN)
LM = dict(zip([str(x) for x in d["names"]], d["landmarks"]))
eye, eye_r = d["eye"], float(d["eye_r"])
nf = len(me.polygons)
C = np.array([p.center for p in me.polygons])
N = np.array([p.normal for p in me.polygons])
tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
rng = np.random.default_rng(1)
dirs = rng.normal(size=(40, 3))
dirs /= np.linalg.norm(dirs, axis=1)[:, None]


def ball(p, u):
    """Does the ray hit one of the eyeballs?"""
    for sx in (1, -1):
        c = np.array([eye[0] * sx, eye[1], eye[2]]) - p
        t = c @ u
        if t > 0 and c @ c - t * t < eye_r**2:
            return True
    return False


def sky(i):
    n, k, hit = N[i], 0, 0
    p = C[i] + n * 1e-4
    for u in dirs:
        u = u if u @ n > 0 else -u
        k += 1
        if tree.ray_cast(Vector(p), Vector(u), 0.12)[0] is not None or ball(p, u):
            hit += 1
    return 1 - hit / k


region = np.zeros(nf, int)
head = (C[:, 1] < -0.17) & (C[:, 2] > 0.2)
view = np.ones(nf)
for i in np.where(head)[0]:
    view[i] = sky(i)
f = (-(C[:, 1] + 0.183) + 0.25 * (C[:, 2] - 0.285)) / np.hypot(1, 0.25)
region[(f > -0.004) & (C[:, 2] > 0.2)] = 1
for sx in (1, -1):
    m = np.array([sx, 1, 1])
    r = np.linalg.norm(C - eye * m, axis=1)
    inward = np.einsum("ij,ij->i", N, eye * m - C) > 0
    region[(r < eye_r + 0.0012) & inward] = 4
    tip, a, b = LM["ear_tip"] * m, LM["ear_in"] * m, LM["ear_out"] * m
    base = (a + b) / 2
    front = np.cross(b - a, tip - base)
    front *= -np.sign(front[1]) if front[1] else 1
    front /= np.linalg.norm(front)
    h = (C - base) @ (tip - base) / ((tip - base) @ (tip - base))
    w = np.abs((C - base) @ (b - a)) / ((b - a) @ (b - a))
    region[
        (h > 0.0)
        & (h < 1.1)
        & (w < 0.75)
        & (N @ front > 0.12)
        & (np.linalg.norm(C - (tip + base) / 2, axis=1) < 0.036)
        & ((C - base) @ front < 0.012)
    ] = 2
mouth = head & (view < 0.13) & (np.abs(C[:, 0]) < 0.026) & (C[:, 2] < LM["nose_b"][2] + 0.004) & (C[:, 1] < -0.19)
region[mouth & (region != 4)] = 3
region[(C[:, 2] < 0.010) & (N[:, 2] < -0.80)] = 5

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()
# majority vote cleans the borders
nb = [[g.index for e in fc.edges for g in e.link_faces if g != fc] for fc in bm.faces]
for _ in range(4):
    new = region.copy()
    for i in range(nf):
        v = region[nb[i]]
        u, c = np.unique(v, return_counts=True)
        if c.max() >= 2 and u[c.argmax()] != region[i]:
            new[i] = u[c.argmax()]
    region = new
# islands that are too small go back to what surrounds them
seen = np.full(nf, -1)
for i in range(nf):
    if seen[i] >= 0:
        continue
    st, comp = [i], [i]
    seen[i] = i
    while st:
        for j in nb[st.pop()]:
            if seen[j] < 0 and region[j] == region[i]:
                seen[j] = i
                st.append(j)
                comp.append(j)
    if len(comp) < 40:
        out = [region[j] for k in comp for j in nb[k] if region[j] != region[i]]
        if out:
            region[comp] = np.bincount(out).argmax()
print("REGIONS", np.bincount(region))

seam = set()
for e in bm.edges:
    if len(e.link_faces) == 2 and region[e.link_faces[0].index] != region[e.link_faces[1].index]:
        seam.add(e.index)

P = np.array([v.co for v in bm.verts])


def near(p, mask=None):
    dd = np.linalg.norm(P - np.asarray(p), axis=1)
    if mask is not None:
        dd = np.where(mask, dd, 9)
    return int(dd.argmin())


def path(a, b, cost=lambda p: 1.0):
    """Cheapest way along the edges."""
    a, b = near(a), near(b)
    D, prev, Q = {a: 0.0}, {}, [(0.0, a)]
    while Q:
        c, i = heapq.heappop(Q)
        if i == b:
            break
        if c > D[i]:
            continue
        for e in bm.verts[i].link_edges:
            j = e.other_vert(bm.verts[i]).index
            w = c + e.calc_length() * cost((P[i] + P[j]) / 2)
            if w < D.get(j, 1e9):
                D[j] = w
                prev[j] = (i, e.index)
                heapq.heappush(Q, (w, j))
    while b != a:
        b, e = prev[b]
        seam.add(e)


mid = lambda p: 1 + 400 * abs(p[0])
low = lambda p: 1 + 400 * abs(p[0]) + 30 * max(0, p[2] - 0.12)
path((0, -0.187, 0.205), (0, -0.05, 0.13), mid)
path((0, -0.05, 0.13), (0, 0.06, 0.14), low)
path((0, 0.06, 0.14), (0, 0.125, 0.205), mid)
path((0, 0.125, 0.205), (0, 0.385, 0.222), lambda p: 1 + 400 * abs(p[0]) + 60 * max(0, p[2] - 0.225))
path((0, -0.187, 0.205), tuple(np.array([0, LM["nose_b"][1] + 0.010, LM["nose_b"][2] - 0.022])), mid)  # throat to chin
for sx in (1, -1):
    path((0, -0.125, 0.14), (0.014 * sx, -0.150, 0.09), lambda p: 1 + 20 * abs(p[2] - 0.13))
    path((0.014 * sx, -0.150, 0.09), (0.026 * sx, -0.150, 0.006), lambda p: 1 + 60 * max(0, abs(p[0]) - 0.022))
    path((0, 0.05, 0.14), (0.020 * sx, 0.070, 0.11), lambda p: 1)
    path((0.020 * sx, 0.070, 0.11), (0.028 * sx, 0.100, 0.006), lambda p: 1 + 60 * max(0, abs(p[0]) - 0.028))
    m = np.array([sx, 1, 1])
    tip, base = LM["ear_tip"] * m, (LM["ear_in"] + LM["ear_out"]) / 2 * m
    path(tip, base + [0, 0.028, 0.004])  # behind the ear
    path(base + [0, 0.028, 0.004], (0.012 * sx, -0.176, 0.318))
for e in bm.edges:
    e.seam = e.index in seam
a = bm.faces.layers.int.get("region") or bm.faces.layers.int.new("region")
for fc in bm.faces:
    fc[a] = int(region[fc.index])
bm.to_mesh(me)
bm.free()

bpy.context.view_layer.objects.active = ob
ob.select_set(True)
while me.uv_layers:
    me.uv_layers.remove(me.uv_layers[0])
me.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", fill_holes=True, iterations=30, margin=0.0)
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode="OBJECT")

# the face is what people look at: its islands get more texels, the mouth and the sockets fewer
uv = np.array([x.uv for x in me.uv_layers[0].data])
gain = {0: 1.0, 1: 1.45, 2: 1.2, 3: 0.7, 4: 0.4, 5: 0.8}
for p in me.polygons:
    uv[p.loop_start : p.loop_start + 3] *= gain[int(region[p.index])]
me.uv_layers[0].data.foreach_set("uv", uv.ravel())
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.004, shape_method="CONCAVE", margin_method="FRACTION")
bpy.ops.object.mode_set(mode="OBJECT")
uv = np.array([x.uv for x in me.uv_layers[0].data]).reshape(-1, 3, 2)
co = np.array([v.co for v in me.vertices])[np.array([p.vertices[:] for p in me.polygons])]
A3 = np.linalg.norm(np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0]), axis=1) / 2
e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
A2 = (e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
den = np.sqrt(np.abs(A2) / np.maximum(A3, 1e-12))
print("UV used", round(np.abs(A2).sum(), 3), "flipped", int((A2 < 0).sum()), "area m2", round(A3.sum(), 4))
for r in range(6):
    q = den[region == r]
    if len(q):
        print(
            "  region",
            r,
            "texels per mm at 2K: median",
            round(np.median(q) * 2.048, 2),
            "p5",
            round(np.percentile(q, 5) * 2.048, 2),
            "p95",
            round(np.percentile(q, 95) * 2.048, 2),
        )
np.savez(OUT.replace(".blend", "_uv.npz"), uv=uv, region=region, view=view)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
