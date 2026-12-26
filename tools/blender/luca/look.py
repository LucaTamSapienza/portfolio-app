"""Dress Luca with the simulated cloth and take pictures. --pose ride|walk --cams a,b --light day|dawn|dusk"""

import sys, os, json

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, scene, pack, straps
import patterns, helmet, bmesh

which = opt("pose", "ride")
open_blend("02_patterns")
rig, body = obj("rig"), obj("body")
sk = fk.Skeleton(rig)
(fk.ride_pose(sk) if which == "ride" else fk.stand_pose(sk)).apply()
if which == "ride":
    scene.mannequin()
for n, c, r in (
    ("jeans", (0.34, 0.44, 0.56), 0.85),
    ("polo", (0.012, 0.016, 0.035), 0.85),
    ("body", (0.55, 0.38, 0.3), 0.5),
    ("shoe_l", (0.7, 0.7, 0.68), 0.5),
    ("shoe_r", (0.7, 0.7, 0.68), 0.5),
):
    o = obj(n)
    f = os.path.join(BLEND, f"sim_{which}_{n}.npy")
    if os.path.exists(f):
        o.shape_key_clear()
        set_coords(o, np.load(f))
        s = o.modifiers.new("s", "SUBSURF")
        s.levels = s.render_levels = 1
    o.data.materials.clear()
    o.data.materials.append(scene.material("t_" + n, c, r))
# Clothes on: what they cover is not there.
names = deform_bones(rig)
dom, w = patterns.dominant(body, names)
rest = coords(body)


def shown(i):
    n = dom[i]
    if n == "head" or n == "neck_01" or n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")):
        return True
    if n.startswith("lowerarm"):
        return (Vector(rest[i]) - rig.data.bones["hand_" + n[-1]].head_local).length < 0.06
    return n.startswith(("spine_03", "clavicle")) and rest[i][2] > 1.50 and abs(rest[i][0]) < 0.10


if not opt("naked"):
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not shown(v.index)], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()
if which == "ride" or opt("helmet"):
    h, vis = helmet.build()
    vis.rotation_euler.x = math.radians(helmet.VISOR_UP)
    pb = rig.pose.bones["head"]
    M = pb.matrix @ pb.bone.matrix_local.inverted()
    for o in (h, vis):
        bpy.context.view_layer.update()
        o.matrix_world = M @ o.matrix_world
    scene.material("helmet_shell", (0.018, 0.018, 0.019), 0.42)
    scene.material("helmet_rubber", (0.02, 0.02, 0.02), 0.6)
    scene.material("liner", (0.03, 0.03, 0.032), 0.95)
    m = scene.material("visor", (0.9, 0.92, 0.92), 0.03)
    m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1
    m.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.1
P = os.path.join(BLEND, "05_pack.blend")
if os.path.exists(P) and not opt("nopack"):
    with bpy.data.libraries.load(P) as (a, b):
        b.objects = [n for n in a.objects if n.startswith("pack")]
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = pack.matrix(which)
    for n, c, r, m in (
        ("backpack_fabric", (0.022, 0.022, 0.024), 0.55, 0),
        ("lining", (0.03, 0.03, 0.032), 0.8, 0),
        ("strap", (0.02, 0.02, 0.022), 0.7, 0),
        ("zip", (0.05, 0.05, 0.05), 0.35, 0.6),
        ("plastic", (0.03, 0.03, 0.03), 0.4, 0),
        ("reflective", (0.42, 0.43, 0.44), 0.5, 0),
    ):
        scene.material(n, c, r, m)
    s = bpy.data.objects["pack"].modifiers.new("s", "SUBSURF")
    s.levels = s.render_levels = 1
f = os.path.join(BLEND, f"straps_{which}.npy")
if os.path.exists(f) and not opt("nopack"):
    paths = np.load(f, allow_pickle=True).item()
    for s in "lr":
        A, N, _ = straps.cut(paths[s], 0, paths[s]["l"][-1], 80)
        v, fc, _ = straps.ribbon(None, A, N, np.interp(np.arange(80), [0, 6, 46, 55, 79], [0.05, 0.064, 0.062, 0.024, 0.024]), 0.010, 0)
        o = new_mesh("strap_" + s, v, fc)
        shade_smooth(o)
        o.data.materials.append(scene.material("strap", (0.02, 0.02, 0.022), 0.7))
scene.light(opt("light", "day"))
w, h = (int(x) for x in opt("px", "560x760").split("x"))
scene.render(
    opt("cams", "game,q3,side,q3l").split(","),
    os.path.join(PICS, opt("out", "look_" + which)),
    px=(w, h),
    samples=int(opt("samples", 24)),
    engine=opt("engine", "BLENDER_EEVEE_NEXT"),
)
