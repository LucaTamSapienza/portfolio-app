"""One atlas for the whole vehicle. Stages, so nothing holds the GPU for long:

blender -b in.blend -P atlas.py -- pack out.blend            lay out the islands (CPU)
blender -b out.blend -P atlas.py -- bake outdir ao|pos|nor|id  one map at a time (GPU queue)
blender -b out.blend -P atlas.py -- compose bakedir out.blend [--seed n]   write colour and ORM, wire materials (CPU)
"""

import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import materials

a = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
SIZE = int(opt("--size", 2048))
T0 = time.time()
if bpy.context.scene.get("vehicle"):
    materials.variant(bpy.context.scene["vehicle"])
MESH = list(
    {o.data.name: o for o in reversed(bpy.data.objects) if o.type == "MESH" and not o.name.startswith("sign")}.values()
)  # four wheels, one mesh; the card has its own picture
# these stay plain factors: see-through parts, lamps the game switches, mirrors
PLAIN = tuple(
    n
    for n in materials.TABLE
    if n.startswith(("glass_", "light_", "sign_", "emissive_")) and n not in ("glass_dark", "light_plate", "light_position", "light_turn")
)
COARSE = {"underbody": 0.25, "trim_": 0.30, "cloth": 0.40, "black_hole": 0.45, "mirror": 0.30}  # what you hardly see gets fewer pixels


def activate(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def pack(out):
    # own shelf packer: islands are metric rectangles already, only position matters
    isl = []
    for o in MESH:
        me = o.data
        n = len(me.loops)
        uv = np.empty(n * 2)
        me.uv_layers["UVMap"].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        ids = np.empty(len(me.polygons), int)
        me.attributes["island"].data.foreach_get("value", ids)
        li = np.repeat(ids, 3)
        for i in np.unique(ids):
            k = np.where(li == i)[0]
            mat = me.materials[me.polygons[int(k[0]) // 3].material_index].name
            if mat.startswith("sign_"):
                continue
            q = uv[k]
            q = (q - q.min(0)) * (0.08 if mat in PLAIN else next((v for n, v in COARSE.items() if mat.startswith(n)), 1))
            w, h = q.max(0)
            rot = h > w
            if rot:
                q = q[:, ::-1]
                w, h = h, w
            isl.append([o.name, k, q, w, h])
    # tiny screws need not be sharp, nor the insides of the body
    isl.sort(key=lambda s: -s[4])
    pad = 3.0 / SIZE

    def place(sc):
        x = y = pad
        row = 0
        pos = []
        for _, _, _, w, h in isl:
            w, h = w * sc, h * sc
            if w + 2 * pad > 1:
                return None
            if x + w + pad > 1:
                x = pad
                y += row + pad
                row = 0
            if y + h + pad > 1:
                return None
            pos.append((x, y))
            x += w + pad
            row = max(row, h)
        return pos

    # long strips are folded in half first so they do not dictate the scale
    lo, hi = 0.02, 4.0
    for _ in range(26):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if place(mid) else (lo, mid)
    pos = place(lo)
    print("ISLANDS", len(isl), "px per metre", round(lo * SIZE))
    for (name, k, q, w, h), (x, y) in zip(isl, pos):
        me = bpy.data.objects[name].data
        d = me.uv_layers["UVMap"].data
        for l, (u, v) in zip(k.tolist(), (q * lo + (x, y)).tolist()):
            d[l].uv = (u, v)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)


def bake(outdir, what):
    os.makedirs(outdir, exist_ok=True)
    S = bpy.context.scene
    bpy.ops.preferences.addon_enable(module="cycles")
    S.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "METAL"
    S.cycles.device = "GPU"
    S.cycles.samples = {"ao": 48}.get(what, 1)
    S.cycles.use_denoising = False
    img = bpy.data.images.new(what, SIZE, SIZE, float_buffer=True, is_data=True)
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        nt.nodes.active = n
        b = nt.nodes.get("Principled BSDF")
        if b:
            b.inputs["Alpha"].default_value = 1
        if m.name.startswith("glass_"):  # glass must not shade what is behind it
            for l in list(nt.links):
                if l.to_node.type == "OUTPUT_MATERIAL":
                    nt.links.remove(l)
            t = nt.nodes.new("ShaderNodeBsdfTransparent")
            nt.links.new(t.outputs[0], nt.nodes["Material Output"].inputs[0])
    if what == "id":
        for i, m in enumerate(sorted(bpy.data.materials, key=lambda m: m.name)):
            nt = m.node_tree
            e = nt.nodes.new("ShaderNodeEmission")
            e.inputs[0].default_value = ((i + 1) / 128, 0, 0, 1)
            nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
        open(os.path.join(outdir, "ids.txt"), "w").write("\n".join(sorted(m.name for m in bpy.data.materials)))
    if what == "ao":
        bpy.ops.mesh.primitive_plane_add(size=6)
        g = bpy.context.object
        w = bpy.data.worlds.get("w") or bpy.data.worlds.new("w")
        S.world = w
        w.light_settings.distance = 0.35
    for o in MESH:
        o.data.uv_layers.active = o.data.uv_layers["UVMap"]
    activate(MESH)
    k = dict(margin=6, use_clear=True, margin_type="EXTEND")
    if what == "ao":
        bpy.ops.object.bake(type="AO", **k)
    elif what == "pos":
        bpy.ops.object.bake(type="POSITION", **k)
    elif what == "id":
        bpy.ops.object.bake(type="EMIT", **k)
    else:
        bpy.ops.object.bake(type="NORMAL", normal_space="OBJECT", **k)
    px = np.empty(SIZE * SIZE * 4, np.float32)
    img.pixels.foreach_get(px)
    np.save(
        os.path.join(outdir, what + ".npy"), px.reshape(SIZE, SIZE, 4)[..., :3].astype(np.float32 if what in ("pos", "id") else np.float16)
    )
    print("BAKED", what, round(time.time() - T0, 1), "s")


if a[0] == "pack":
    pack(a[1])
    print("PACK", round(time.time() - T0, 1), "s")
elif a[0] == "bake":
    bake(a[1], a[2])
elif a[0] == "compose":
    import weather

    weather.compose(a[1], a[2], SIZE, PLAIN, MESH, seed=int(opt("--seed", 1)))
    print("COMPOSE", round(time.time() - T0, 1), "s")
