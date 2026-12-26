"""Pictures to judge with, not part of the build:  blender -b --factory-startup -P look.py -- WORK out.png name[:lod][@view] ... [--px 480] [--spp 24] [--hdr sky.hdr] [--clay]
Views: full (whole piece), eye (from the saddle, 3 m), close, back, top."""

import json
import math
import os
import subprocess
import sys
import bpy
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
WORK, OUT = a[:2]
todo = []
for w in a[2:]:
    if w.startswith("--"):
        break
    todo.append(w)
px, spp, clay = int(opt("--px", 480)), int(opt("--spp", 24)), "--clay" in a
geo = np.load(f"{WORK}/geo.npz")
info = json.load(open(f"{WORK}/info.json"))
aspect = float(opt("--aspect", 0.75))
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
tint = [float(x) for x in opt("--tint", "0.03,0.19,0.075").split(",")]


def image(name, space):
    im = bpy.data.images.load(os.path.abspath(f"{WORK}/{name}.png"))
    im.colorspace_settings.name = space
    return im


def material(kind):
    m = bpy.data.materials.get(kind)
    if m:
        return m
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
    b.inputs["Roughness"].default_value = 0.6
    if kind == "glass_lamp":
        b.inputs["Base Color"].default_value = (0.75, 0.74, 0.68, 1)
        b.inputs["Alpha"].default_value = 0.28
        b.inputs["Roughness"].default_value = 0.12
    elif kind.startswith("light_"):
        b.inputs["Base Color"].default_value = {
            "light_red": (0.35, 0.02, 0.02, 1),
            "light_amber": (0.5, 0.2, 0.02, 1),
            "light_green": (0.02, 0.25, 0.13, 1),
        }.get(kind, (0.8, 0.78, 0.7, 1))
        b.inputs["Roughness"].default_value = 0.25
        if "--lit" in a:
            b.inputs["Emission Color"].default_value = (1, 0.6, 0.28, 1)
            b.inputs["Emission Strength"].default_value = 25
    elif not clay:
        c, o, n = (nt.nodes.new("ShaderNodeTexImage") for _ in range(3))
        c.image, o.image, n.image = (
            bpy.data.images.get(k + ".png") or image(k, s) for k, s in (("color", "sRGB"), ("orm", "Non-Color"), ("normal", "Non-Color"))
        )
        s = nt.nodes.new("ShaderNodeSeparateColor")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.uv_map = "UVMap"
        nt.links.new(o.outputs[0], s.inputs[0])
        nt.links.new(s.outputs[1], b.inputs["Roughness"])
        nt.links.new(s.outputs[2], b.inputs["Metallic"])
        nt.links.new(n.outputs[0], nm.inputs[1])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
        out = c.outputs[0]
        if kind == "tint":
            x = nt.nodes.new("ShaderNodeMix")
            x.data_type = "RGBA"
            x.blend_type = "MULTIPLY"
            x.inputs[0].default_value = 1
            x.inputs[7].default_value = (*tint, 1)
            nt.links.new(out, x.inputs[6])
            out = x.outputs[2]
        nt.links.new(out, b.inputs["Base Color"])
    return m


def piece(name, lod, at, yaw=0):
    n = next(n for n in info["nodes"] if n["name"] == name + ("_lod1" if lod else ""))
    obs = []
    for key, kind in n["prims"]:
        P, N, U, F = (geo[f"{key}_{k}"] for k in "PNUF")
        me = bpy.data.meshes.new(key)
        g = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
        me.vertices.add(len(P))
        me.vertices.foreach_set("co", g(P).ravel())
        me.loops.add(F.size)
        me.loops.foreach_set("vertex_index", F.ravel().astype("i4"))
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3))
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", U[F.ravel()].ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        me.update()
        me.normals_split_custom_set_from_vertices(g(N).tolist())
        me.materials.append(material(kind))
        o = bpy.data.objects.new(key, me)
        o.location = (at[0], -at[2], at[1])
        o.rotation_euler = (0, 0, yaw)
        S.collection.objects.link(o)
        obs.append(o)
    return obs


def ground(kind, size, loc, rot=(0, 0, 0), scale=0.5):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=rot)
    g = bpy.context.object
    m = bpy.data.materials.new(kind)
    g.data.materials.append(m)
    m.use_nodes = True
    nt = m.node_tree
    f = opt("--" + kind)
    if f:
        i = nt.nodes.new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(os.path.abspath(f))
        t = nt.nodes.new("ShaderNodeTexCoord")
        p = nt.nodes.new("ShaderNodeMapping")
        p.inputs["Scale"].default_value = (scale,) * 3
        nt.links.new(t.outputs["Object"], p.inputs[0])
        nt.links.new(p.outputs[0], i.inputs[0])
        nt.links.new(i.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    else:
        nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            (0.16, 0.155, 0.15, 1) if kind == "floor" else (0.42, 0.27, 0.16, 1)
        )
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    return g


w = bpy.data.worlds.new("w")
S.world = w
w.use_nodes = True
nt = w.node_tree
if opt("--hdr"):
    e = nt.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(os.path.abspath(opt("--hdr")))
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = math.radians(float(opt("--turn", 0)))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Generated"], mp.inputs[0])
    nt.links.new(mp.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = float(opt("--sky", 1))
else:
    nt.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.9, 1)
    nt.nodes["Background"].inputs[1].default_value = 0.9
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = float(opt("--sun", 3.2))
sun.data.angle = 0.012
sun.data.color = (1, 0.93, 0.82)
sun.rotation_euler = (math.radians(52), 0, math.radians(float(opt("--sunyaw", 38))))
S.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
S.collection.objects.link(cam)
S.camera = cam
ground("floor", 60, (0, 0, 0))
bpy.ops.preferences.addon_enable(module="cycles")
S.render.engine = "CYCLES"
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "METAL"
p.get_devices()
for d in p.devices:
    d.use = d.type == "METAL"
S.cycles.device = "GPU"
S.cycles.samples = spp
S.cycles.use_denoising = True
S.cycles.max_bounces = 5
S.render.resolution_x, S.render.resolution_y = int(px * aspect), px
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.view_settings.exposure = float(opt("--exposure", 0))
fs = []
S.render.use_persistent_data = True
SIZE = {
    "lamp": 7.4,
    "pole": 8.6,
    "lamp_wall": 0.85,
    "lamp_roman": 5.4,
    "lamp_low": 4,
    "bollard": 0.82,
    "dumpster": 1.7,
    "nasone": 1.22,
    "traffic_light": 3.5,
    "bin": 1.0,
    "sign_no": 2.5,
    "scooter_cover": 1.3,
    "chair": 0.9,
    "crate": 0.4,
    "bag": 0.56,
}
wall = ground("wall", 20, (0, lampw := 0.72, 5), (math.pi / 2, 0, 0))
wall.hide_render = True
for i, w_ in enumerate(todo):
    n, _, view = w_.partition("@")
    n, _, lod = n.partition(":")
    view = view or "full"
    obs = piece(n, int(lod or 0), (0, 0, 0))
    h = SIZE[n]
    mid = h / 2 if n != "lamp_wall" else 4.55
    wide = max(h, 2.1 if n in ("dumpster", "scooter_cover") else 0)
    wall.hide_render = n != "lamp_wall"
    d = {
        "full": (0.62, 0.22, 1),
        "back": (-0.7, 0.3, -1),
        "close": (0.5, 0.25, 1),
        "side": (1, 0.08, 0.02),
        "eye": (0.35, 0.3, 1),
        "top": (0.4, 1.3, 0.8),
        "low": (0.5, -0.25, 1),
        "front": (0.02, 0.1, 1),
    }[view]
    d = Vector((d[0], -d[2], d[1])).normalized()
    if view == "close":  # the part one looks at
        mid, wide = {
            "lamp": (7.1, 1.7),
            "pole": (7.3, 1.9),
            "lamp_roman": (4.95, 1.0),
            "lamp_low": (3.7, 0.7),
            "nasone": (0.80, 0.55),
            "bollard": (0.62, 0.4),
            "traffic_light": (2.7, 1.2),
            "dumpster": (0.95, 0.9),
            "sign_no": (2.1, 0.6),
            "bin": (0.75, 0.55),
            "lamp_wall": (4.62, 0.5),
            "chair": (0.6, 0.5),
            "crate": (0.25, 0.3),
            "scooter_cover": (0.9, 0.9),
            "bag": (0.35, 0.4),
        }[n]
    if view == "low" or view == "eye":
        mid, wide = {"lamp": (0.9, 1.9), "pole": (1.6, 3.2), "lamp_roman": (0.75, 1.6), "lamp_low": (0.5, 1.1)}.get(n, (mid, wide))
        d = Vector((0.5, -1, 0.18)).normalized() if view == "eye" else d
    cam.data.lens = 60
    c = Vector((0, 0 if n != "lamp" or view != "close" else -0.6, mid))
    cam.location = c + d * wide * 1.95 / min(1, aspect)
    cam.location.z = max(cam.location.z, 0.12) if n != "lamp_wall" else cam.location.z
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    f = f"{OUT}.{i}.png"
    S.render.filepath = os.path.abspath(f)
    bpy.ops.render.render(write_still=True)
    fs.append(f)
    for o in obs:
        bpy.data.objects.remove(o)
subprocess.run(["magick", "montage", *fs, "-tile", f"{opt('--cols', min(len(fs), 5))}x", "-geometry", "+4+4", OUT], check=True)
for f in fs:
    os.remove(f)
print("LOOK", OUT)
