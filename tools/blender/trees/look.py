"""Photographs trees before the game sees them.
Blender -b --factory-startup -P look.py -- trees.npz SHEETS out.png view lod name [name ...]      view: front, back (against the sun), under, near"""

import bpy, sys
import numpy as np
from mathutils import Vector

npz, sheets, out, view, lod, *names = sys.argv[sys.argv.index("--") + 1 :]
Z = np.load(npz)
S = bpy.context.scene
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]


def image(f, data=False):
    i = bpy.data.images.load(f"{sheets}/{f}.png")
    i.colorspace_settings.name = "Non-Color" if data else "sRGB"
    i.alpha_mode = "CHANNEL_PACKED"
    return i


def material(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    t = m.node_tree
    N = t.nodes
    L = t.links
    N.clear()
    o = N.new("ShaderNodeOutputMaterial")
    c = N.new("ShaderNodeTexImage")
    c.image = image(kind + "_c")
    d = N.new("ShaderNodeBsdfDiffuse")
    L.new(c.outputs[0], d.inputs[0])
    s = d.outputs[0]
    if kind == "leaf":
        tr = N.new("ShaderNodeBsdfTranslucent")
        g = N.new("ShaderNodeMixRGB")
        g.blend_type = "MULTIPLY"
        g.inputs[0].default_value = 1
        g.inputs[2].default_value = (1.5, 1.7, 0.5, 1)
        L.new(c.outputs[0], g.inputs[1])
        L.new(g.outputs[0], tr.inputs[0])
        a = N.new("ShaderNodeMixShader")
        a.inputs[0].default_value = 0.4
        L.new(s, a.inputs[1])
        L.new(tr.outputs[0], a.inputs[2])
        k = N.new("ShaderNodeMath")
        k.operation = "GREATER_THAN"
        k.inputs[1].default_value = 0.5
        L.new(c.outputs[1], k.inputs[0])
        x = N.new("ShaderNodeMixShader")
        tp = N.new("ShaderNodeBsdfTransparent")
        L.new(k.outputs[0], x.inputs[0])
        L.new(tp.outputs[0], x.inputs[1])
        L.new(a.outputs[0], x.inputs[2])
        s = x.outputs[0]
    L.new(s, o.inputs[0])
    return m


M = {k: material(k) for k in ("bark", "leaf")}
hi = 0
for i, n in enumerate(names):
    for k in ("bark", "leaf"):
        key = f"{n}/{lod}/{k}/"
        if key + "P" not in Z:
            continue
        P, F, U, NN = (Z[key + a] for a in "PFUN")
        if not len(F):
            continue
        P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
        hi = max(hi, P[:, 2].max())
        me = bpy.data.meshes.new(key)
        me.from_pydata(P.tolist(), [], F.tolist())
        uv = me.uv_layers.new()
        q = U[F.ravel()].copy()
        if k == "bark":
            q[:, 1] *= 32
        else:
            q[:, 1] = 1 - q[:, 1]
        uv.data.foreach_set("uv", q.astype("f4").ravel())
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices(np.stack([NN[:, 0], -NN[:, 2], NN[:, 1]], 1).tolist())
        me.materials.append(M[k])
        o = bpy.data.objects.new(key, me)
        o.location = ((i - (len(names) - 1) / 2) * (12.5 if hi > 5 else 4), 0, 0)
        S.collection.objects.link(o)
wide = (12.5 if hi > 5 else 4) * len(names)
w = bpy.data.worlds.new("w")
S.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.30, 0.48, 0.82, 1) if view != "back" else (0.95, 0.80, 0.62, 1)
bg.inputs[1].default_value = 1.0
me = bpy.data.meshes.new("g")
me.from_pydata([(-200, -200, 0), (200, -200, 0), (200, 200, 0), (-200, 200, 0)], [], [(0, 1, 2, 3)])
g = bpy.data.objects.new("g", me)
m = bpy.data.materials.new("g")
m.diffuse_color = (0.2, 0.2, 0.15, 1)
m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.16, 0.17, 0.09, 1)
me.materials.append(m)
S.collection.objects.link(g)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4
sun.data.angle = 0.01
sun.data.color = (1, 0.92, 0.8)
sun.rotation_euler = Vector({"back": (0.25, 1, 0.28)}.get(view, (-0.6, -0.7, 0.8))).to_track_quat("Z", "Y").to_euler()
S.collection.objects.link(sun)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
S.collection.objects.link(cam)
S.camera = cam
at, to = {"under": ((2.2, -4.5, 1.6), (0, 0, hi * 0.74)), "near": ((1.5, -16, 3.5), (0, 0, hi * 0.78))}.get(
    view, ((0, -wide * 1.55 - 6, 1.7), (0, 0, hi * 0.5))
)
cam.location = at
cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = {"under": 24, "near": 50}.get(view, 50)
S.render.engine = "CYCLES"
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "METAL"
p.get_devices()
[setattr(d, "use", d.type == "METAL") for d in p.devices]
S.cycles.device = "GPU"
S.cycles.samples = 48
S.cycles.use_denoising = False
S.cycles.max_bounces = 4
S.cycles.transparent_max_bounces = 48
S.render.resolution_x, S.render.resolution_y = (1500, 760) if view in ("front", "back") else (760, 760)
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.render.filepath = out
bpy.ops.render.render(write_still=True)
