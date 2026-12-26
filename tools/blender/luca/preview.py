"""The judge's picture: Luca assembled, textured, on the box scooter, seen by the game camera.
--pose ride|walk --cams game,near --light dawn|day|dusk --px 720x900 --samples 48 [--bare] (no helmet, no backpack)"""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, scene, pack

which = opt("pose", "ride")
FAB = os.path.join(TMP, "fabrics")
open_blend("08_luca")
with bpy.data.libraries.load(os.path.join(BLEND, "08_pack.blend")) as (a, b):
    b.objects = [n for n in a.objects]
P = [o for o in b.objects if o.type == "MESH"]
for o in P:
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = pack.matrix(which)
rig = obj("rig")
sk = fk.Skeleton(rig)
p = fk.ride_pose(sk) if which == "ride" else fk.stand_pose(sk)
p.hold_pack(pack.matrix(which))
p.apply()

DETAIL = {
    "denim": ("denim", 0.020, 0.75, 0.35),
    "knit": ("knit", 0.032, 0.8, 0.45),
    "backpack_fabric": ("ballistic", 0.024, 0.8, 0.5),
    "strap": ("webbing", 0.020, 0.8, 0.4),
    "strap_pad": ("ballistic", 0.024, 0.7, 0.4),
}
for m in bpy.data.materials:
    if not m.use_nodes or "Principled BSDF" not in m.node_tree.nodes:
        continue
    k = m.name.split("_ride")[0].split("_walk")[0]
    nt, bs = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    L, N = nt.links.new, nt.nodes.new
    if k in ("knit", "denim"):
        bs.inputs["Sheen Weight"].default_value = 0.55 if k == "knit" else 0.22
        bs.inputs["Sheen Roughness"].default_value = 0.45
        bs.inputs["Sheen Tint"].default_value = (0.55, 0.62, 0.85, 1) if k == "knit" else (0.8, 0.88, 1, 1)
        bs.inputs["Specular IOR Level"].default_value = 0.25
    if k == "skin":
        bs.inputs["Subsurface Weight"].default_value = 0.25
        bs.inputs["Subsurface Scale"].default_value = 0.006
    if k not in DETAIL:
        continue
    f, size, sn, sa = DETAIL[k]
    u = N("ShaderNodeUVMap")
    u.uv_map = "metric"
    v = N("ShaderNodeVectorMath")
    v.operation = "SCALE"
    v.inputs["Scale"].default_value = 1 / size
    L(u.outputs[0], v.inputs[0])

    def tex(n):
        t = N("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(FAB, n), check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        L(v.outputs[0], t.inputs[0])
        return t

    d, n = tex(f + "_detail.png"), tex(f + "_normal.png")
    sep = N("ShaderNodeSeparateColor")
    L(d.outputs[0], sep.inputs[0])
    # albedo times detail (0.5 means unchanged)
    link = bs.inputs["Base Color"].links
    mul = N("ShaderNodeMath")
    mul.operation = "MULTIPLY_ADD"
    mul.inputs[1].default_value = 2 * sa
    mul.inputs[2].default_value = 1 - sa
    L(sep.outputs[0], mul.inputs[0])
    vm = N("ShaderNodeVectorMath")
    vm.operation = "SCALE"
    if link:
        L(link[0].from_socket, vm.inputs[0])
    else:
        vm.inputs[0].default_value = bs.inputs["Base Color"].default_value[:3]
    L(mul.outputs[0], vm.inputs["Scale"])
    L(vm.outputs[0], bs.inputs["Base Color"])
    nm = [x for x in nt.nodes if x.type == "NORMAL_MAP"]
    sub = N("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 1)
    L(n.outputs[0], sub.inputs[0])
    sc = N("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.inputs["Scale"].default_value = sn
    L(sub.outputs[0], sc.inputs[0])
    ad = N("ShaderNodeVectorMath")
    ad.operation = "ADD"
    L(sc.outputs[0], ad.inputs[0])
    if nm:
        nm = nm[0]
        L(nm.inputs["Color"].links[0].from_socket, ad.inputs[1])
    else:
        nm = N("ShaderNodeNormalMap")
        nm.uv_map = "metric"
        ad.inputs[1].default_value = (0.5, 0.5, 1)
        L(nm.outputs[0], bs.inputs["Normal"])
    L(ad.outputs[0], nm.inputs["Color"])
other = "walk" if which == "ride" else "ride"
for o in bpy.data.objects:
    if (
        o.name in (other, other + "_lod1", which + "_lod1")
        or (o.name == "hair" and not opt("bare"))
        or (o.name == "hair_nape" and opt("bare"))
        or (opt("bare") and o.name in ("helmet", "visor"))
    ):
        o.hide_render = True
for n in (opt("hide") or "").split(","):
    if n in bpy.data.objects:
        bpy.data.objects[n].hide_render = True
if which == "ride":
    scene.mannequin()
scene.light(opt("light", "day"))
s = bpy.context.scene
w, h = (int(x) for x in opt("px", "560x760").split("x"))
if opt("zoom"):
    for k, (a, b, l) in list(scene.CAMS.items()):
        scene.CAMS[k] = (a, b, l * float(opt("zoom")))
scene.render(
    opt("cams", "game,q3").split(","), os.path.join(PICS, opt("out", "final_" + which)), px=(w, h), samples=int(opt("samples", 48))
)
