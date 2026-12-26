"""Bake one map at a time so that every job in the queue stays short.
--set ride|walk|sit|pack|shoe|helmet|body  --what normal|ao|vertex  --px 2048"""

import sys, os, json, time

sys.path.insert(0, os.path.dirname(__file__))
from common import *

which, what, px = opt("set", "ride"), opt("what", "normal"), int(opt("px", 2048))
SRC = dict(ride="06_ride", walk="06_walk", sit="06_sit", pack="05_pack_low", shoe="05_shoe", helmet="05_helmet", body="05_body")
open_blend(SRC[which])
S = bpy.context.scene
gpu()
S.cycles.samples = int(opt("samples", 4 if what == "normal" else 48))
S.cycles.use_denoising = False
S.world = S.world or bpy.data.worlds.new("w")
S.world.light_settings.distance = float(opt("reach", 0.20))
b = S.render.bake
b.margin, b.margin_type = 12, "EXTEND"
t = time.time()

JOBS = {
    "ride": [("jeans", "jeans_high", "atlas"), ("polo", "polo_high", "atlas"), ("collar", None, "atlas")],
    "pack": [("pack_low", "pack", "atlas")],
    "shoe": [("shoe_low", "shoe_high", "UVMap")],
    "helmet": [("helmet", None, "metric")],
}
JOBS["walk"] = JOBS["sit"] = JOBS["ride"]
# Everything else in the file shadows the piece being baked: that is where the contact shade of the straps comes from.
if which in ("ride", "walk"):
    P = os.path.join(BLEND, "05_pack.blend")
    import pack, scene

    with bpy.data.libraries.load(P) as (a, c):
        c.objects = [n for n in a.objects if n in ("pack", "pack_parts")]
    for o in c.objects:
        S.collection.objects.link(o)
        o.matrix_world = pack.matrix(which)
    if which == "ride":
        for o in scene.mannequin():
            if not o.name.startswith(("moto_seat", "moto_floor")):
                bpy.data.objects.remove(o)
if which == "sit":  # the stone he sits on is there for good: its shade can be baked
    import scene, seat

    scene.box("wall", (-1.2, seat.STONE[0], 0), (1.2, seat.STONE[1], seat.WALL), scene.material("m_wall", (0.5, 0.5, 0.5)), 0.012)
hide = [
    o
    for o in S.objects
    if o.name.endswith("_lod1")
    or o.name.startswith(("moto_ground",))
    or (what == "ao" and (o.name.endswith("_high") or (which == "pack" and o.name == "pack")))
    or o.name in ("body",)
]
if what == "vertex":
    names = opt("objects").split(",")
    hide = [o for o in S.objects if o.name.endswith(("_lod1", "_high")) or o.name == "body"]
    for o in S.objects:
        o.hide_render = o in hide
    for n in names:
        o = obj(n)
        o.hide_render = False
        a = o.data.color_attributes.get("ao") or o.data.color_attributes.new("ao", "BYTE_COLOR", "POINT")
        o.data.color_attributes.active_color = a
        activate(o)
        bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
        print("VERTEX", n)
    bpy.ops.wm.save_mainfile()
    sys.exit()
if what == "skin":
    JOBS["body"] = [("body", None, "atlas")]
    m = obj("body").data.materials[0]
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    nw = nt.nodes.new
    tx, uvn, ca, no, mx, em, out = (
        nw("ShaderNode" + k) for k in ("TexImage", "UVMap", "VertexColor", "TexNoise", "Mix", "Emission", "OutputMaterial")
    )
    tx.image = bpy.data.images.load(os.path.join(MH, "skins/young_caucasian_male/young_lightskinned_male_diffuse.png"))
    uvn.uv_map, ca.layer_name = "UVMap", "hairtint"
    no.inputs["Scale"].default_value = 900
    mx.data_type = "RGBA"
    mr = nw("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.84, 1.25
    mu = nw("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    mu.use_clamp = True
    L = nt.links.new
    L(uvn.outputs[0], tx.inputs[0])
    L(tx.outputs[0], mx.inputs["A"])
    mx.inputs["B"].default_value = (0.026, 0.019, 0.015, 1)
    L(no.outputs[0], mr.inputs[0])
    L(mr.outputs[0], mu.inputs[0])
    L(ca.outputs[0], mu.inputs[1])
    L(mu.outputs[0], mx.inputs["Factor"])
    L(mx.outputs["Result"], em.inputs[0])
    L(em.outputs[0], out.inputs[0])
    hide = [o for o in S.objects if o.name != "body"]
for o in S.objects:
    o.hide_render = o in hide
img = bpy.data.images.new("bake", px, px, alpha=False, float_buffer=True, is_data=True)
img.generated_color = (0.5, 0.5, 1, 1) if what == "normal" else (1, 1, 1, 1)
for low, high, uv in JOBS[which]:
    o = obj(low)
    if (
        which == "sit" and what == "ao"
    ):  # he hardly moves here, so one garment may darken the other: the lap under the shirt, the sleeve against the side
        for x in S.objects:
            if x.type == "MESH":
                x.hide_render = x.name not in ("jeans", "polo", "collar", "moto_wall")
    if which in ("ride", "walk") and what == "ao":
        # Every garment alone: layers that touch would black each other out, and they move apart in the game.
        for x in S.objects:
            if x.type == "MESH":
                x.hide_render = x is not o
    o.hide_render = False
    o.data.uv_layers.active = o.data.uv_layers[uv]
    for m in o.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        n = nt.nodes.get("bake") or nt.nodes.new("ShaderNodeTexImage")
        n.name, n.image = "bake", img
        nt.nodes.active = n
    use = bool(high) and what == "normal"
    bpy.ops.object.select_all(action="DESELECT")
    if use:
        obj(high).hide_render = False
        obj(high).hide_set(False)
        obj(high).select_set(True)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(
        type={"normal": "NORMAL", "skin": "EMIT"}.get(what, "AO"),
        use_selected_to_active=use,
        cage_extrusion=0.006,
        max_ray_distance=0.014,
        use_clear=False,
        margin=12,
    )
    print("BAKED", low, what, round(time.time() - t, 1), "s")
f = os.path.join(TMP, "maps", f"{which}_{what}.npy")
os.makedirs(os.path.dirname(f), exist_ok=True)
a = np.empty(px * px * 4, np.float32)
img.pixels.foreach_get(a)
np.save(f, a.reshape(px, px, 4)[..., :3].astype(np.float16))  # rows already run upwards, like UVs
print("MAP", os.path.basename(f))
