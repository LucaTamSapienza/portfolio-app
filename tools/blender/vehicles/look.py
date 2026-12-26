"""Preview renders. Not part of the build: only for judging."""

import math
import os
import subprocess
import bpy
from mathutils import Vector

TMP = os.path.join(os.path.dirname(__file__), "..", "..", "..", ".lavoro", "tmp", "moto")
B = lambda p: Vector((p[0], -p[2], p[1]))

VIEWS = {  # eye, target, lens (mm); None = orthographic with a width in metres
    "back34_r": ((-1.75, 1.6, -3.3), (0, 0.58, -0.05), 62),
    "back34_l": ((1.75, 1.6, -3.3), (0, 0.58, -0.05), 62),
    "game": ((0.0, 1.6, -3.9), (0, 0.62, 0), 60),
    "front34_l": ((1.9, 1.25, 3.0), (0, 0.6, 0.05), 60),
    "front34_r": ((-1.9, 1.25, 3.0), (0, 0.6, 0.05), 60),
    "side_l": ((9, 0.75, -0.02), (0, 0.62, -0.02), 145),
    "side_r": ((-9, 0.75, -0.02), (0, 0.62, -0.02), 145),
    "rear": ((0, 0.8, -6), (0, 0.66, 0), 135),
    "front": ((0, 0.8, 6), (0, 0.66, 0), 135),
    "top": ((0, 6, 0), (0, 0, 0), (2.1,)),
    "tail": ((0.85, 1.15, -2.0), (0.02, 0.70, -0.80), 70),
    "engine_l": ((1.6, 0.75, -0.9), (0.1, 0.38, -0.45), 60),
    "engine_r": ((-1.6, 0.75, -0.9), (-0.1, 0.38, -0.45), 60),
    "dash": ((0, 1.55, -0.45), (0, 1.06, 0.27), 45),
    "nose": ((0.75, 1.05, 1.95), (0, 0.85, 0.4), 60),
    "wheel": ((1.2, 0.5, 1.3), (0, 0.28, 0.667), 60),
    "lamp": ((0.35, 1.15, 1.35), (0, 1.07, 0.36), 85),
    "lampr": ((0.42, 0.98, -1.75), (0.03, 0.77, -0.82), 75),
    "dial": ((0, 1.42, 0.0), (0, 1.13, 0.26), 60),
    "fender": ((0.45, 1.0, 1.7), (0, 0.60, 0.76), 90),
    "bars": ((0.30, 1.35, -0.75), (0, 1.08, 0.24), 60),
    "car_r34": ((3.4, 1.65, -4.6), (0, 0.66, -0.1), 50),
    "car_f34": ((3.6, 1.55, 4.4), (0, 0.64, 0.1), 50),
    "car_side": ((12, 0.9, 0), (0, 0.70, 0), 115),
    "car_rear": ((0, 1.1, -9), (0, 0.72, 0), 130),
    "car_front": ((0, 1.1, 9), (0, 0.72, 0), 130),
    "car_tail": ((1.5, 1.35, -3.0), (0.35, 0.85, -1.4), 60),
    "car_nose": ((1.4, 1.2, 3.1), (0.35, 0.72, 1.45), 60),
    "car_in": ((2.2, 1.55, 0.2), (0, 0.95, -0.2), 45),
    "stand": ((1.7, 0.75, -1.0), (0.1, 0.30, -0.05), 50),
    "eye_r": ((2.9, 1.55, -3.5), (0.25, 0.72, -0.9), 32),
    "eye_f": ((2.8, 1.5, 3.6), (0.25, 0.66, 0.8), 32),
    "eye_arch": ((2.2, 1.35, -2.6), (0.75, 0.5, -1.25), 55),
    "lampf": ((1.5, 1.25, 3.0), (0.62, 0.70, 1.6), 85),
    "lampb": ((1.5, 1.3, -3.2), (0.72, 0.80, -1.75), 85),
    "car_strip": ((3.0, 1.3, 0.9), (0.8, 0.75, 0.3), 75),
    "car_top": ((2.6, 1.9, 0.2), (0.8, 1.7, 0.5), 80),
    "car_corner": ((1.6, 1.7, -3.6), (0.6, 1.2, -1.7), 60),
    "car_gate": ((0.3, 1.2, -4.0), (0, 0.95, -1.9), 80),
    "ape_nose": ((1.5, 1.35, 2.7), (0.05, 0.85, 0.55), 55),
    "ape_tail": ((1.7, 1.55, -3.0), (0.1, 0.65, -0.9), 50),
    "sill": ((1.5, 0.75, -0.05), (0.17, 0.33, -0.12), 70),
    "tread": ((0.55, 0.35, -1.6), (0, 0.22, -0.72), 80),
    "floor": ((0.9, 1.35, -0.35), (0, 0.45, 0.15), 40),
}


def stage(hdr="urban.hdr", sun=2.5, strength=1.0, rotz=0.0, ground=True):
    S = bpy.context.scene
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    nt = w.node_tree
    e = nt.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(os.path.join(TMP, hdr))
    m = nt.nodes.new("ShaderNodeMapping")
    t = nt.nodes.new("ShaderNodeTexCoord")
    m.inputs["Rotation"].default_value[2] = rotz
    nt.links.new(t.outputs["Generated"], m.inputs[0])
    nt.links.new(m.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = strength
    if sun:
        s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        s.data.energy = sun
        s.data.angle = 0.02
        s.rotation_euler = (math.radians(48), 0, math.radians(-40))
        S.collection.objects.link(s)
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=30)
        g = bpy.context.object
        mt = bpy.data.materials.new("ground")
        g.data.materials.append(mt)
        mt.use_nodes = True
        nt = mt.node_tree
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(os.path.join(TMP, "asphalt.jpg"))
        mp = nt.nodes.new("ShaderNodeMapping")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp.inputs["Scale"].default_value = (0.5, 0.5, 0.5)
        nt.links.new(tc.outputs["Object"], mp.inputs[0])
        nt.links.new(mp.outputs[0], im.inputs[0])
        nt.links.new(im.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
        nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85


def shoot(out, views, px=700, samples=24, engine="cycles", aspect=1.0, extra=None, exposure=0.0):
    S = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    S.collection.objects.link(cam)
    S.camera = cam
    cam.data.clip_start = 0.02
    if engine == "cycles":
        S.render.engine = "CYCLES"
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "METAL"
        p.get_devices()
        for d in p.devices:
            d.use = d.type == "METAL"
        S.cycles.device = "GPU"
        S.cycles.samples = samples
        S.cycles.use_denoising = True
        S.cycles.max_bounces = 6
        S.cycles.transparent_max_bounces = 12
    else:
        S.render.engine = "BLENDER_EEVEE_NEXT"
        S.eevee.taa_render_samples = samples
    S.render.resolution_x, S.render.resolution_y = int(px * aspect), px
    S.view_settings.view_transform = "AgX"
    S.view_settings.exposure = exposure
    S.view_settings.look = "AgX - Medium High Contrast"
    fs = []
    V = dict(VIEWS, **(extra or {}))
    for v in views:
        eye, tgt, lens = V[v]
        cam.location = B(eye)
        d = B(tgt) - B(eye)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        if isinstance(lens, tuple):
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = lens[0]
        else:
            cam.data.type = "PERSP"
            cam.data.lens = lens
        f = f"{out}.{v}.png"
        S.render.filepath = os.path.abspath(f)
        bpy.ops.render.render(write_still=True)
        fs.append(f)
    if len(fs) == 1:
        os.replace(fs[0], out)
    else:
        subprocess.run(["magick", "montage", *fs, "-tile", f"{2 if len(fs) in (2, 4) else 3}x", "-geometry", "+4+4", out], check=True)
        for f in fs:
            os.remove(f)
