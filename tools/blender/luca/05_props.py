"""The parts that do not depend on the pose: visible skin, eyes, hair, shoes, helmet, light backpack.
--part body|shoe|helmet|pack   (body needs strands.png in the work folder)"""

import sys, os, json

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import bmesh

part = opt("part")


def tris(o):
    return sum(p.loop_total - 2 for p in o.data.polygons)


def reduce(o, target):
    activate(o)
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = min(1, target / tris(o))
    bpy.ops.object.modifier_apply(modifier="d")


if part == "shoe":
    import shoes

    bpy.ops.wm.read_factory_settings(use_empty=True)
    hi = shoes.make("shoe_high", "l", (0, 0, 0), M=448, K=120)
    bm = bmesh.new()
    bm.from_mesh(hi.data)  # only leather and sole have relief worth baking
    ly = bm.faces.layers.int["panel"]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[ly] not in (0, 2)], context="FACES")
    bm.to_mesh(hi.data)
    bm.free()
    lo = shoes.make("shoe_low", "l", (0, 0, 0), M=64, K=15, detail=False)
    lo.data.materials.append(bpy.data.materials.new("sneaker"))
    print("SHOE", tris(lo))
    save_blend("05_shoe")

if part == "helmet":
    import helmet

    bpy.ops.wm.read_factory_settings(use_empty=True)
    h, v = helmet.build(detail=1)
    print("HELMET", tris(h), tris(v))
    save_blend("05_helmet")

if part == "pack":
    open_blend("05_pack")
    o = obj("pack")
    lo = o.copy()
    lo.data = o.data.copy()
    lo.name = "pack_low"
    bpy.context.scene.collection.objects.link(lo)
    # Pattern coordinates packed once: body, bottom, pocket.
    m = lo.data.uv_layers["metric"]
    v = np.empty(len(m.data) * 2, np.float32)
    m.data.foreach_get("uv", v)
    v = v.reshape(-1, 2)
    pn = np.empty(len(lo.data.polygons), int)
    lo.data.attributes["panel"].data.foreach_get("value", pn)
    lp = np.repeat(pn, [p.loop_total for p in lo.data.polygons])
    place = {0: (0.008, 0.008), 1: (0.300, 0.470), 2: (0.008, 0.470)}
    S_, out = 1.08, {}
    for q in range(3):
        k = lp == q
        a, b = v[k].min(0), v[k].max(0)
        v[k] = (v[k] - a + place[q]) * S_
        out[q] = dict(lo=a.tolist(), hi=b.tolist(), at=list(place[q]), scale=S_)
        print("PANEL", q, (b - a).round(3), v[k].max(0).round(3))
    json.dump(out, open(os.path.join(BLEND, "atlas_pack.json"), "w"))
    u = lo.data.uv_layers.new(name="atlas")
    u.data.foreach_set("uv", v.ravel())
    s = o.modifiers.new("s", "SUBSURF")
    s.levels = s.render_levels = 2
    reduce(lo, 8000)
    reduce(obj("pack_lining"), 2200)
    reduce(obj("pack_parts"), 10500)
    print("PACK", tris(lo), "parts", tris(obj("pack_parts")), "lining", tris(obj("pack_lining")))
    save_blend("05_pack_low")

if part == "body":
    import hair, patterns

    open_blend("01_body")
    full = coords(obj("body"))
    b = obj("body")
    eyes = {}
    for s in "lr":
        g = b.vertex_groups.get(f"joint-{s}-eye")
        ids = [v.index for v in b.data.vertices if any(q.group == g.index for q in v.groups)]
        eyes[s] = full[ids].mean(0)
    print("EYES", eyes)
    open_blend("02_patterns")
    for n in ("jeans", "polo", "shoe_l", "shoe_r"):
        bpy.data.objects.remove(obj(n))
    rig, b = obj("rig"), obj("body")
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    names = deform_bones(rig)
    dom, w = patterns.dominant(b, names)
    rest = coords(b)
    h1 = hair.build(b, eyes=eyes)
    h2 = hair.build(b, nape=True)
    # Hair colour under the hair: a soft clipped edge, no bald patches.
    mask = np.array([hair.scalp(p) for p in rest], np.float32)
    ear = b.vertex_groups["ears"].index
    for v in b.data.vertices:
        if any(g.group == ear and g.weight > 0.2 for g in v.groups):
            mask[v.index] = 0
    a = b.data.color_attributes.new("hairtint", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.repeat(mask[:, None], 4, 1).ravel())

    def shown(i):
        n = dom[i]
        if n in ("head", "neck_01") or n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")):
            return True
        if n.startswith("lowerarm"):
            return (Vector(rest[i]) - rig.data.bones["hand_" + n[-1]].head_local).length < 0.055
        return n.startswith(("spine_03", "clavicle")) and rest[i][2] > 1.525 and abs(rest[i][0]) < 0.085

    bm = bmesh.new()
    bm.from_mesh(b.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not shown(v.index)], context="VERTS")
    bm.to_mesh(b.data)
    bm.free()
    write_weights(b, names, weights_array(b, names))
    e = []
    for s in "lr":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.0122, location=eyes[s], rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        # Seen from the pole the iris is a disc: V is the distance from it.
        x = coords(o) - eyes[s]
        r = np.arccos(np.clip(-x[:, 1] / 0.0122, -1, 1)) / np.pi
        t = np.arctan2(x[:, 2], x[:, 0])
        uv = o.data.uv_layers.active
        for l in o.data.loops:
            i = l.vertex_index
            uv.data[l.index].uv = (0.5 + r[i] * math.cos(t[i]) * 0.98, 0.5 + r[i] * math.sin(t[i]) * 0.98)
        e.append(o)
    activate(e[0])
    e[1].select_set(True)
    bpy.ops.object.join()
    ey = bpy.context.object
    ey.name = "eyes"
    shade_smooth(ey)
    ey.data.materials.clear()
    ey.data.materials.append(bpy.data.materials.new("eye"))
    for o in (h1, h2, ey):
        o.vertex_groups.new(name="head").add(range(len(o.data.vertices)), 1, "REPLACE")
        if o is not ey:
            o.data.materials.append(bpy.data.materials.get("hair") or bpy.data.materials.new("hair"))
    # New packed UVs for the few parts of skin that are left.
    b.data.uv_layers.active = b.data.uv_layers[0]
    b.data.uv_layers[0].name = "UVMap"
    n = b.data.uv_layers.new(name="atlas")
    b.data.uv_layers.active = n
    activate(b)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin=0.008)
    bpy.ops.object.mode_set(mode="OBJECT")
    b.data.materials.clear()
    b.data.materials.append(bpy.data.materials.new("skin"))
    shade_smooth(b)
    print("BODY", tris(b), "HAIR", tris(h1), tris(h2), "EYES", tris(ey))
    save_blend("05_body")
