# The light on her, one lamp for each channel: the blue hour, the floodlights under the water, the glow of the books when she answers.
#   blender -b --factory-startup -P light.py -- <work> <sky|flood|answer> [size] [samples] [bronze] [cpu]
import bpy, sys, os, math; sys.path.insert(0, os.path.dirname(__file__)); from stone import *
from mathutils import Vector
W, what, *r = sys.argv[sys.argv.index("--") + 1:]; size = int(r[0]) if r else 2048; n = int(r[1]) if len(r) > 1 else 96
S, high, low, img = ready(W, size, n, gpu="cpu" not in r); br = metal(W); onto = "bronze" in r; S.cycles.max_bounces = 3; S.cycles.diffuse_bounces = 3; S.cycles.sample_clamp_indirect = 6
# Blender's -y is the side she looks at. The water gives back little, but it is all round her
bpy.ops.mesh.primitive_plane_add(size=60); w = bpy.context.object; m = bpy.data.materials.new("water"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.10, 0.10, 0.10, 1); w.data.materials.append(m)
world = S.world = bpy.data.worlds.new("w"); world.use_nodes = True; t = world.node_tree; bg = t.nodes["Background"]; bg.inputs[1].default_value = 1 if what == "sky" else 0
if what == "sky":
    # brighter towards the horizon, brightest where the sun went: behind her, on her right
    L = t.links; N = t.nodes; co = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(co.outputs["Generated"], sep.inputs[0]); dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; L.new(co.outputs["Generated"], dot.inputs[0]); dot.inputs[1].default_value = Vector((0.6, 0.8, 0.12)).normalized()
    a = N.new("ShaderNodeMapRange"); a.inputs[1].default_value = 0; a.inputs[2].default_value = 1; a.inputs[3].default_value = 0.72; a.inputs[4].default_value = 0.36; L.new(sep.outputs[2], a.inputs[0]); b = N.new("ShaderNodeMapRange"); b.interpolation_type = "SMOOTHSTEP"; b.inputs[1].default_value = 0.2; b.inputs[2].default_value = 1; b.inputs[3].default_value = 0; b.inputs[4].default_value = 1.15; L.new(dot.outputs["Value"], b.inputs[0]); s = N.new("ShaderNodeMath"); L.new(a.outputs[0], s.inputs[0]); L.new(b.outputs[0], s.inputs[1]); L.new(s.outputs[0], bg.inputs[0])
def spot(x, y, z, to, power, wide, soft):
    d = bpy.data.lights.new("s", "SPOT"); d.energy = power; d.spot_size = math.radians(wide); d.spot_blend = 0.9; d.shadow_soft_size = soft; o = bpy.data.objects.new("s", d); o.location = (x, y, z); o.rotation_euler = (Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
if what == "flood":
    # The lamp at the edge of the square finds one cheek. The rest comes from under the water, at half of what it was: enough
    # for the shield to glow behind her, not enough to turn her into a lantern. One narrow beam climbs the spear.
    spot(-15.2, -5.6, 4.4, (-.1, -.4, 2.9), 9800, 34, 0.10); spot(-2.6, -4.9, 0.05, (0, -0.9, 2.4), 150, 80, 0.12)
    spot(-3.5, 1.5, 0.05, (-1.9, 3.9, 3.4), 900, 120, 0.12); spot(3.2, 1.7, 0.05, (1.8, 3.9, 3.4), 900, 120, 0.12); spot(6.4, -1.9, 0.05, (5.72, -.18, 9.5), 2600, 26, 0.06); spot(3.6, -3.0, 0.05, (4.9, .2, 1.3), 150, 70, 0.10)
if what == "answer":
    d = bpy.data.lights.new("a", "AREA"); d.energy = 1300; d.shape = "DISK"; d.size = 2.8; o = bpy.data.objects.new("a", d); o.location = (0.9, -7.6, 3.6); o.rotation_euler = (Vector((0.4, 0, 2.6)) - o.location).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
B = S.render.bake; B.use_pass_direct = B.use_pass_indirect = True; B.use_pass_color = False; bpy.ops.object.select_all(action="DESELECT")
if onto: img = sheet(size, br.data); low.hide_render = True; B.use_selected_to_active = False; br.select_set(True); bpy.context.view_layer.objects.active = br
else: high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.object.bake(type="DIFFUSE"); a = grab(img, f"{W}/light_{what}{'_bronze' if onto else ''}.npy"); print("light", what, a.shape, a.mean(), a.max())
