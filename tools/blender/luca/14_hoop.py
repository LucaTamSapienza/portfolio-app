"""What he throws the ball in: one set of clothes with four falls in it. The shape in the file is the one while he aims; `free` (the ball leaves),
`end` (the arm stays up) and `rest` (the hands come down) are shapes the game blends in with the clip (src/actors/luca/body.ts).
--lod 0|1  Writes raw/hoop.glb or raw/hoop_lod1.glb, with the two clips of 12_shot.py in it."""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from common import *
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import fk, shot, act
from parts import append, material, dress, clean, thin, on_rig, flat, follow, beside, undo

LOD = int(opt("lod", 0))
KEYS = ("free", "end", "rest")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = act.FPS
M = {n: material(n + "_hoop", (0.03, 0.04, 0.07) if n == "knit" else (0.1, 0.14, 0.2), rough=0.9) for n in ("denim", "knit")}
M["button"] = material("button", (0.035, 0.037, 0.050), rough=0.35, uv="metric")
D = append("06_hoop_aim", ["rig", "body", "jeans", "polo", "collar", "buttons", "jeans_high", "polo_high"])
E = {k: append("06_hoop_" + k, ["rig", "jeans_high", "polo_high", "collar", "buttons"]) for k in KEYS}
rig = D["rig"]
bpy.context.view_layer.update()
names = deform_bones(rig)
here, there = bone_matrices(rig, names), {k: bone_matrices(E[k]["rig"], names) for k in KEYS}
full = D["collar"].copy()
full.data = D["collar"].data.copy()
bpy.context.scene.collection.objects.link(full)
sewn = D["buttons"].copy()
sewn.data = D["buttons"].data.copy()
bpy.context.scene.collection.objects.link(sewn)
HIGH = {"polo": D["polo_high"], "jeans": D["jeans_high"], "collar": full, "buttons": sewn}
OTHER = lambda k, n: E[k][n + "_high" if n in ("polo", "jeans") else n]
for n, (big, small) in dict(jeans=(8000, 2600), polo=(17000, 4600), collar=(1700, 900), buttons=(200, 40)).items():
    thin(D[n], small if LOD else big)


def sky(at, nr, tree, reach=0.11, rays=56):
    g = (1 + 5**0.5) / 2
    i = np.arange(rays) + 0.5
    z = np.sqrt(1 - i / rays)
    r = np.sqrt(1 - z * z)
    f = 2 * np.pi * i / g  # cosine weighted, so every ray counts the same
    ray = np.c_[r * np.cos(f), r * np.sin(f), z]
    out = np.zeros(len(at))
    for v, (p, n) in enumerate(zip(at, nr)):
        a = np.cross(n, (0, 0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0, 0))
        a /= np.linalg.norm(a)
        b = np.cross(n, a)
        s, o = 0.0, Vector(p + n * 0.0025)
        for q in ray @ np.array([a, b, n]):
            d = tree.ray_cast(o, Vector(q), reach)[3]
            s += 1 if d is None else min(1, d / reach) ** 1.5
        out[v] = s / rays
    return out


def tree(objs):
    v, f, k = [], [], 0
    for o in objs:
        x = coords(o)
        v += [tuple(p) for p in x]
        f += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
        k += len(x)
    return BVHTree.FromPolygons(v, f)


def normals(x, tri):
    n = np.zeros_like(x)
    a = np.cross(x[tri[:, 1]] - x[tri[:, 0]], x[tri[:, 2]] - x[tri[:, 0]])
    for c in range(3):
        np.add.at(n, tri[:, c], a)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def belted(o, x, moved, w):
    """The four falls are right where they were made. Between them, and while he breathes, the hem went with the chest and the trousers with the hips, and
    they came through each other. Round the waist the shirt goes with the trousers, and in every fall there is a finger of air."""
    up = np.array([any(q in b for q in ("arm", "hand", "clavicle", "index", "middle", "ring", "pinky", "thumb")) for b in names])
    mid = J["x"][J["x"][:, 2] > J["x"][:, 2].max() - 0.03].mean(0)
    turn = lambda p: ((np.arctan2(p[:, 0] - mid[0], p[:, 1] - mid[1]) + np.pi) / (2 * np.pi) * 36).astype(int) % 36
    band = np.array([J["x"][turn(J["x"]) == i][:, 2].max() for i in range(36)])
    over = x[:, 2] - band[turn(x)]
    t = np.clip(1 - (over - 0.01) / 0.15, 0, 1)
    t = t * t * (3 - 2 * t) * (w[:, up].sum(1) < 0.2)
    kd = KDTree(len(J["x"]))
    for i, p in enumerate(J["x"]):
        kd.insert(p, i)
    kd.balance()
    for v in np.where(t > 0)[0]:
        near = kd.find_n(x[v], 10)
        k = np.array([1 / (d + 0.004) for _, _, d in near])
        w[v] = w[v] * (1 - t[v]) + (J["w"][[i for _, i, _ in near]] * k[:, None]).sum(0) / k.sum() * t[v]
    write_weights(o, names, w)
    w = weights_array(o, names)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    e = np.empty(len(o.data.edges) * 2, int)
    o.data.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    many = np.maximum(np.bincount(e.ravel(), minlength=len(x)), 1)[:, None]

    def clear(p, q, name):
        p = p.copy()
        wall = BVHTree.FromPolygons([tuple(a) for a in q], [tuple(int(i) for i in f) for f in J["tri"]])
        was = 0
        for r in range(6):
            mv = np.zeros_like(p)
            for v in np.where(t > 0.02)[0]:
                co, no, _, d = wall.find_nearest(Vector(p[v]), 0.06)
                if co is not None:
                    k = (Vector(p[v]) - co).dot(no)
                    gap = 0.010 * min(1, t[v] * 2)
                    if k < gap:
                        mv[v] = np.array(no) * (gap - k)
                        was += r == 0 and k < 0
            m = np.zeros_like(p)
            np.add.at(m, e[:, 0], mv[e[:, 1]])
            np.add.at(m, e[:, 1], mv[e[:, 0]])
            m /= many
            p += np.where(np.linalg.norm(mv, axis=1, keepdims=True) > 0, mv, m)
        print("BELT", name, "was inside", int(was), "moved at most", round(float(np.linalg.norm(mv, axis=1).max()) * 1000, 1))
        return p

    # and the band goes there all in one piece: what each point does is what the points a thumb around it do
    zone = np.where((over < 0.24) & (w[:, up].sum(1) < 0.2))[0]
    far = np.linalg.norm(x[zone][:, None] - x[zone][None], axis=2)
    near = np.exp(-((far / 0.014) ** 2))
    near[far > 0.04] = 0
    soft = np.clip(1 - (over[zone] - 0.10) / 0.13, 0, 1)[:, None]
    still = {}
    for k, q in moved.items():
        go = (q - x)[zone]
        mid_ = np.array([np.median(go[f < 0.03], axis=0) for f in far])
        lost = np.linalg.norm(go - mid_, axis=1) > 0.012
        go[lost] = mid_[lost]
        for _ in range(3):
            go = near @ go / near.sum(1, keepdims=True)
        still[k] = q.copy()
        still[k][zone] = x[zone] + (q - x)[zone] * (1 - soft) + go * soft
        print("BAND", k, "strays", int(lost.sum()), "of", len(zone))
    moved = still
    return clear(x, J["x"], "aim"), {k: clear(q, J["moved"][k], k) for k, q in moved.items()}, w, (zone, soft[:, 0])


for o in [*HIGH.values(), *(OTHER(k, n) for k in KEYS for n in HIGH), *(D[n] for n in HIGH)]:
    flat(o)
trees = {"aim": tree(HIGH.values()), **{k: tree([OTHER(k, n) for n in HIGH]) for k in KEYS}}
parts = []
for n in ("jeans", "polo", "collar", "buttons"):
    o, h = D[n], HIGH[n]
    x, nr = coords(o), np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("normal", nr)
    nr = nr.reshape(-1, 3)
    Hx = coords(h)
    move = {k: coords(OTHER(k, n)) - Hx for k in KEYS}
    if n in ("collar", "buttons"):
        moved = {k: x + beside(x, h, m) for k, m in move.items()}
    else:
        base, *d = follow(o, h, [Hx, *move.values()])
        off = np.linalg.norm(base - x, axis=1)
        print(
            "FOLLOW",
            n,
            "mm, half 99% all",
            *[round(float(np.percentile(off, q)) * 1000, 1) for q in (50, 99, 100)],
            "lost",
            int((off > 0.008).sum()),
        )
        good, bad = np.where(off <= 0.008)[0], np.where(off > 0.008)[0]
        for v in bad:  # it fell on the piece of pattern next door: it does what the cloth around it does
            r = np.linalg.norm(x[good] - x[v], axis=1)
            i = np.argsort(r)[:4]
            w_ = 1 / (r[i] + 1e-4)
            for q in d:
                q[v] = (q[good[i]] * w_[:, None]).sum(0) / w_.sum()
        e = np.empty(len(o.data.edges) * 2, int)
        o.data.edges.foreach_get("vertices", e)
        e = e.reshape(-1, 2)
        many = np.maximum(np.bincount(e.ravel(), minlength=len(x)), 1)[:, None]
        for q in d:  # and nobody goes alone where none of his neighbours goes
            for _ in range(6):
                m_ = np.zeros_like(q)
                np.add.at(m_, e[:, 0], q[e[:, 1]])
                np.add.at(m_, e[:, 1], q[e[:, 0]])
                m_ /= many
                far = np.linalg.norm(q - m_, axis=1) > 0.014
                q[far] = m_[far]
            print("ALONE", n, int(far.sum()))
        moved = {k: x + q for k, q in zip(KEYS, d)}
    o.data.calc_loop_triangles()
    tri = np.array([t.vertices for t in o.data.loop_triangles])
    w = weights_array(o, names)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    if n == "jeans":
        J = dict(x=x, w=w, tri=tri, moved=moved)
    if n == "polo":
        x, moved, w, band = belted(o, x, moved, w)
    x0, n0 = undo(x, nr, w, here)
    dark = [sky(x, nr, trees["aim"])]
    shapes = {}
    for k in KEYS:
        nk = normals(moved[k], tri)
        dark.append(sky(moved[k], nk, trees[k]))
        if n == "polo":  # it was moved off the cloth the shade was measured on: there it keeps the shade it has while he aims
            dark[-1][band[0]] += (np.maximum(dark[0], 0.55)[band[0]] - dark[-1][band[0]]) * np.minimum(1, band[1] * 1.6)
        xk, m = undo(moved[k], nk, w, there[k])
        shapes[k] = (xk - x0, m)
    dress(o, M)
    if "atlas" not in o.data.uv_layers:
        o.data.uv_layers.new(name="atlas")
    clean(o, ["atlas", "metric"])
    for k, (dx, m) in shapes.items():
        a = o.data.attributes.new("go_" + k, "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", dx.astype(np.float32).ravel())
        a = o.data.attributes.new("nr_" + k, "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", m.astype(np.float32).ravel())
    a = o.data.attributes.new("at", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", n0.astype(np.float32).ravel())
    # four pictures of the same darkness, one for each shape: aim, free, end, rest
    q = np.clip((np.array(dark).T - 0.12) / 0.74, 0, 1)
    q = 0.30 + 0.70 * q**0.8
    a = o.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", q.astype(np.float32).ravel())
    print("DARK", n, q.min(0).round(2), q.mean(0).round(2))
    set_coords(o, x0)
    shade_smooth(o)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = D["jeans"]
for n in ("jeans", "polo", "collar", "buttons"):
    D[n].data.uv_layers.active = D[n].data.uv_layers["atlas"]
    D[n].select_set(True)
bpy.ops.object.join()
o = bpy.context.object
o.name = o.data.name = "hoop"


def take(k):
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.attributes[k].data.foreach_get("vector", a)
    o.data.attributes.remove(o.data.attributes[k])
    return a.reshape(-1, 3).copy()


at, go, nr = take("at"), {k: take("go_" + k) for k in KEYS}, {k: take("nr_" + k) for k in KEYS}
o.data.normals_split_custom_set_from_vertices([tuple(q) for q in at])
for q in list(bpy.data.objects):
    if q not in (o, rig, D["body"]):  # his hands know how to close by the shape of his skin
        bpy.data.objects.remove(q)
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
rig.animation_data_clear()
on_rig(o, rig)
o.shape_key_add(name="Basis")
for k in KEYS:
    o.shape_key_add(name=k)
    set_coords(o, coords(o) + go[k], k)
    o.data.shape_keys.key_blocks[k].value = 0
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
shot.clips(rig)
bpy.data.objects.remove(D["body"])
rig.name = "luca"
os.makedirs(os.path.join(TMP, "raw"), exist_ok=True)
f = os.path.join(TMP, "raw", "hoop_lod1.glb" if LOD else "hoop.glb")
print("TRIANGLES", sum(p.loop_total - 2 for p in o.data.polygons), "VERTS", len(o.data.vertices), [m.name for m in o.data.materials])
bpy.ops.export_scene.gltf(
    filepath=f,
    export_format="GLB",
    export_yup=True,
    export_apply=False,
    export_animations=True,
    export_animation_mode="ACTIONS",
    export_anim_slide_to_zero=True,
    export_optimize_animation_size=True,
    export_def_bones=False,
    export_rest_position_armature=True,
    export_all_influences=False,
    export_influence_nb=4,
    export_tangents=False,
    export_morph=True,
    export_morph_normal=True,
    export_morph_animation=False,
    export_vertex_color="ACTIVE",
    export_active_vertex_color_when_no_material=True,
    export_image_format="AUTO",
    export_lights=False,
    export_cameras=False,
    export_force_sampling=True,
    export_frame_step=1,
    export_extras=False,
)
print("WROTE", os.path.getsize(f) // 1024, "KB")
