"""How much sky every texel sees:  blender -b WORK/scene.blend -P ao.py -- WORK [--size 2048] [--spp 40]      (graphics card, a few seconds)"""
import os
import sys
import bpy
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d: int(a[a.index(k) + 1]) if k in a else d
S = bpy.context.scene; n = opt("--size", 2048); bpy.ops.preferences.addon_enable(module="cycles"); S.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
for d in p.devices:
    d.use = d.type == "METAL"
S.cycles.device = "GPU"; S.cycles.samples = opt("--spp", 40); S.cycles.use_denoising = False; S.world = bpy.data.worlds.new("w"); S.world.light_settings.distance = .55
im = bpy.data.images.new("ao", n, n, float_buffer=True, is_data=True); m = bpy.data.materials["m"]; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t; m.use_backface_culling = False
bpy.ops.object.select_all(action="DESELECT"); ob = [o for o in bpy.data.objects if o.name.startswith("piece_")]
for o in ob:
    o.select_set(True)
bpy.context.view_layer.objects.active = ob[0]; bpy.ops.object.bake(type="AO", margin=4, margin_type="EXTEND", use_clear=True)
px = np.empty(n * n * 4, "f4"); im.pixels.foreach_get(px); np.save(os.path.join(a[0], "ao.npy"), px.reshape(n, n, 4)[..., 0].astype("f2")); print("BAKED ao")
