"""Photographs every finished tree from four sides, and the wide ones from above, for the copies that stand far away. Lower half of the leaf sheet.
Blender -b --factory-startup -P far.py -- trees.npz DIR [samples]     DIR holds leaf_c/leaf_n/bark_c .png; writes far_col.npy, far_aux.npy, far.json"""

import bpy, json, sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sheet import SIZE

npz, D, *r = sys.argv[sys.argv.index("--") + 1 :]
Z = np.load(npz)
D = Path(D)
spp = int((r or [48])[0])
H = SIZE // 2
names = sorted({k.split("/")[0] for k in Z.files})
get = lambda n, k: [Z[f"{n}/0/{k}/{a}"].astype(float) for a in "PNUC"] + [Z[f"{n}/0/{k}/F"]]
SCALE = lambda n: (
    28 if n.startswith("pine") else 26 if n.startswith("cypress") else 25 if n.startswith("tree") else 26 if n.startswith("holm") else 46
)


def turn(t):
    c, s = np.cos(t), np.sin(t)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])  # rows: right, up, towards the eye


TOP = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
# groups on the horizon: who stands where (x, z, turn, size)
GROUPS = {
    "pine_far_a": [
        ("pine_a", -13, 0, 0.4, 1),
        ("pine_c", -8.2, -4, 2, 0.92),
        ("pine_b", -2.5, 1, 4, 0.97),
        ("pine_a", 4.5, -5, 3, 0.9),
        ("pine_c", 9, 1, 5, 1.02),
        ("pine_a", 14.5, -2, 1.1, 0.95),
    ],
    "pine_far_b": [
        ("pine_b", -14, -2, 1, 0.95),
        ("pine_a", -8.5, 1, 5.2, 1.0),
        ("pine_a", -1, -4, 2.2, 0.86),
        ("pine_c", 6.5, 0, 0.7, 1.08),
        ("pine_b", 13, -3, 3.6, 0.9),
    ],
}
shots = []  # name, kind, frame, list of (P, N, U, C, F, material, paleness), metres, pixels per metre
for n in names:
    parts = [(*get(n, k), k, 0.0) for k in ("bark", "leaf")]
    for i in range(4):
        shots.append([n, f"side{i}", turn(i * np.pi / 4), parts, SCALE(n)])
    if n.startswith(("pine", "tree")):
        shots.append([n, "top", TOP, parts, SCALE(n) * 0.6])  # seen only from a hill
for g, who in GROUPS.items():
    if not {w[0] for w in who} <= set(names):
        continue
    parts = []
    for n, x, z, t, s in who:
        for k in ("bark", "leaf"):
            P, N, U, C, F = get(n, k)
            R = turn(t)
            parts.append((P @ R.T * s + [x, 0, z], N @ R.T, U, C, F, k, np.clip(-z / 5, 0, 1) * 0.5))
    shots.append([g, "side0", turn(0), parts, 14])
for s in shots:
    q = np.concatenate([p[0] @ s[2].T for p in s[3]])
    s += [q.min(0), q.max(0), None]


def shelves(f):
    """Tallest first, one row under the other; None when the sheet is too small."""
    for s in shots:
        s[7] = np.ceil((s[6] - s[5])[:2] * s[4] * f).astype(int) + 8
    x = y = row = 0
    out = {}
    for i in sorted(range(len(shots)), key=lambda i: -shots[i][7][1]):
        w, h = shots[i][7]
        if x + w > SIZE:
            x, y, row = 0, y + row, 0
        if y + h > H:
            return None
        out[i] = (int(x), int(y), int(x + w), int(y + h))
        x += w
        row = max(row, h)
    return out


f = 1.4
while not (boxes := shelves(f)):
    f *= 0.985
for s in shots:
    s[4] *= f
print(f"far sheet: pines at {28 * f:.1f} pixels per metre")
s = bpy.context.scene
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]


def material(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    t = m.node_tree
    N, L = t.nodes, t.links
    N.clear()
    o = N.new("ShaderNodeOutputMaterial")
    e = N.new("ShaderNodeEmission")
    c = N.new("ShaderNodeTexImage")
    c.image = bpy.data.images.load(str(D / f"{kind}_c.png"))
    c.image.alpha_mode = "CHANNEL_PACKED"
    v = N.new("ShaderNodeVertexColor")
    v.layer_name = "col"
    mul = N.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1
    L.new(c.outputs[0], mul.inputs[1])
    L.new(v.outputs[0], mul.inputs[2])
    L.new(mul.outputs[0], e.inputs[0])
    a = N.new("ShaderNodeVertexColor")
    a.layer_name = "aux"
    sh = e.outputs[0]
    if kind == "leaf":
        k = N.new("ShaderNodeMath")
        k.operation = "GREATER_THAN"
        k.inputs[1].default_value = 0.5
        L.new(c.outputs[1], k.inputs[0])
        x = N.new("ShaderNodeMixShader")
        tp = N.new("ShaderNodeBsdfTransparent")
        L.new(k.outputs[0], x.inputs[0])
        L.new(tp.outputs[0], x.inputs[1])
        L.new(sh, x.inputs[2])
        sh = x.outputs[0]
    L.new(sh, o.inputs[0])
    return m, lambda aux: L.new((a if aux else mul).outputs[0], e.inputs[0])


mats = {k: material(k) for k in ("bark", "leaf")}
info = {}
for i, (n, kind, M, parts, k, lo, hi, size) in enumerate(shots):
    x0, y0, x1, y1 = boxes[i]
    pad = 4 / k
    info.setdefault(n, {})[kind] = dict(box=[x0, y0 + H, x1, y1 + H], lo=(lo - pad).tolist(), hi=(lo[:2] - pad + (size / k)).tolist())
    for P, N, U, C, F, mat, pale in parts:
        if not len(F):
            continue
        q = (P @ M.T - np.r_[lo[:2] - pad, 0]) * k + [x0, H - y1, 0]
        nn = N @ M.T
        me = bpy.data.meshes.new("m")
        me.vertices.add(len(q))
        me.vertices.foreach_set("co", np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1).astype("f4").ravel())
        me.loops.add(F.size)
        me.loops.foreach_set("vertex_index", F.astype("i4").ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype="i4"))
        me.polygons.foreach_set("loop_total", np.full(len(F), 3, "i4"))
        t = U[F.ravel()].copy()
        t[:, 1] = t[:, 1] * 32 if mat == "bark" else 1 - t[:, 1]
        me.uv_layers.new().data.foreach_set("uv", t.astype("f4").ravel())
        ao = C[:, :1] ** 0.75
        tone = (0.86 + 0.28 * C[:, 2:3]) if mat == "leaf" else 1
        col = ao * tone * (1 + pale) * np.ones(3)
        aux = np.c_[nn[:, :2] * 0.5 + 0.5, np.full(len(nn), 0.6 if mat == "leaf" else 0.0) * ao[:, 0]]
        for a, v in (("col", col), ("aux", aux)):
            me.color_attributes.new(a, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[v, np.ones(len(v))].astype("f4").ravel())
        me.update(calc_edges=True)
        me.materials.append(mats[mat][0])
        s.collection.objects.link(bpy.data.objects.new("o", me))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
s.collection.objects.link(cam)
s.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = SIZE
cam.data.clip_end = 5000
cam.location = (SIZE / 2, -2000, H / 2)
cam.rotation_euler = (np.pi / 2, 0, 0)
s.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "METAL"
pr.get_devices()
[setattr(d, "use", d.type == "METAL") for d in pr.devices]
c = s.cycles
c.device = "GPU"
c.samples = spp
c.use_adaptive_sampling = False
c.use_denoising = False
c.max_bounces = 0
c.transparent_max_bounces = 64
c.filter_width = 1.1
s.render.film_transparent = True
s.render.resolution_x, s.render.resolution_y = SIZE, H
s.view_settings.view_transform = "Raw"
s.render.image_settings.file_format = "OPEN_EXR"
s.render.image_settings.color_depth = "16"
for n in ("col", "aux"):
    [m[1](n == "aux") for m in mats.values()]
    s.render.filepath = str((D / f"far_{n}.exr").resolve())
    bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(s.render.filepath)
    q = np.empty(SIZE * H * 4, "f4")
    i.pixels.foreach_get(q)
    np.save(D / f"far_{n}.npy", q.reshape(H, SIZE, 4)[::-1].astype("f2"))
(D / "far.json").write_text(json.dumps(info))
print("FAR", len(shots), "shots")
