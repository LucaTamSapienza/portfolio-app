"""Pictures for judging, from Blender. Small ones: the queue belongs to everybody."""

import math, time
import bpy
from kit import V, empty, pose


def cycles(spp=32, denoise=True):
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.get_devices()
    [setattr(d, "use", d.type == "METAL") for d in p.devices]
    S.cycles.device = "GPU"
    S.cycles.samples = spp
    S.cycles.use_denoising = denoise
    S.cycles.max_bounces = 6
    S.cycles.transparent_max_bounces = 16
    S.cycles.sample_clamp_indirect = 8
    return S


def studio():
    S = bpy.context.scene
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.6, 0.8, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    l = bpy.data.lights.new("k", "AREA")
    l.energy = 26
    l.size = 0.5
    l.color = (1, 0.86, 0.68)
    o = bpy.data.objects.new("k", l)
    S.collection.objects.link(o)
    e = empty("t", (0.7, 1.5, 1.0), look=(0, 0.25, 0))
    o.matrix_world = e.matrix_world.copy()
    from mathutils import Vector

    o.rotation_euler = (e.matrix_world.translation - V(0, 0, 0.25)).to_track_quat("Z", "Y").to_euler()


def camera(at, look, fov):
    from kit import C

    c = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", c)
    bpy.context.scene.collection.objects.link(o)
    a, b = C @ V(at), C @ V(look)
    o.location = a
    o.rotation_euler = (b - a).to_track_quat("-Z", "Y").to_euler()
    c.sensor_fit = "VERTICAL"
    c.angle = math.radians(fov)
    c.clip_start = 0.02
    bpy.context.scene.camera = o
    return o


def shot(path, at, look, fov=40, w=960, h=540, spp=32, exposure=0.0, view="AgX"):
    S = cycles(spp)
    t = time.time()
    camera(at, look, fov)
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = w, h, 100
    S.view_settings.view_transform = view
    S.view_settings.exposure = exposure
    S.render.image_settings.file_format = "JPEG" if path.endswith("jpg") else "PNG"
    S.render.filepath = path if path.startswith("/") else __import__("os").path.abspath(path)
    bpy.ops.render.render(write_still=True)
    print("SHOT", path, f"{time.time() - t:.1f}s")
