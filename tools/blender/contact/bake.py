# The soft dark patch under the scooter and its rider: how much of the sky the ground still sees there.
# blender -b --factory-startup -P bake.py -- scooter.glb out.png [rider.glb]
import bpy, sys, math
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in [args[0]] + args[2:]:
    bpy.ops.import_scene.gltf(filepath=f)
for o in list(bpy.data.objects):
    if (
        o.type == "MESH"
        and any(s.material and s.material.name.split(".")[0].startswith("glass") for s in o.material_slots)
        and len(o.material_slots) == 1
    ):
        bpy.data.objects.remove(o)
if len(args) < 3:
    # a stand-in rider: legs, trunk, backpack (Blender axes: front is -Y)
    def box(w, h, d, x, y, z, rx=0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -z, y), rotation=(rx, 0, 0))
        bpy.context.object.scale = (w, d, h)

    box(0.36, 0.6, 0.24, 0, 1.12, -0.2)
    box(0.3, 0.44, 0.17, 0, 1.12, -0.42)
    for s in (-1, 1):
        box(0.14, 0.14, 0.42, 0.1 * s, 0.82, -0.02)
        box(0.11, 0.42, 0.12, 0.12 * s, 0.56, 0.12)
        box(0.1, 0.08, 0.27, 0.12 * s, 0.33, 0.12)
W, D = 2.4, 3.6
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
p = bpy.context.object
p.scale = (W, D, 1)
bpy.ops.object.transform_apply(scale=True)
img = bpy.data.images.new("ao", 128, 192, float_buffer=True)
img.colorspace_settings.name = "Non-Color"
m = bpy.data.materials.new("g")
m.use_nodes = True
n = m.node_tree.nodes.new("ShaderNodeTexImage")
n.image = img
m.node_tree.nodes.active = n
p.data.materials.append(m)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 1536
s.world = bpy.data.worlds.new("w")
s.world.light_settings.distance = 2.2
s.cycles.device = "CPU"
s.render.threads_mode = "FIXED"
s.render.threads = 6
bpy.ops.object.select_all(action="DESELECT")
p.select_set(True)
bpy.context.view_layer.objects.active = p
bpy.ops.object.bake(type="AO", margin=2)
# far from the wheels it has to be exactly white, or the edge of the picture would show on the road
import numpy as np

a = np.empty(128 * 192 * 4, "f4")
img.pixels.foreach_get(a)
a = a.reshape(192, 128, 4)
v = a[..., 0]
for _ in range(2):
    q = np.pad(v, 1, "edge")
    soft = (
        sum(q[1 + j : 193 + j, 1 + i : 129 + i] * w for j, wj in ((-1, 1), (0, 2), (1, 1)) for i, w in ((-1, wj), (0, 2 * wj), (1, wj)))
        / 16
    )
    keep = np.clip((v.max() - v) * 1.6, 0, 1)
    v = soft * (1 - keep) + v * keep
y, x = np.mgrid[0:192, 0:128]
rim = np.maximum(abs(x / 63.5 - 1), abs(y / 95.5 - 1))
t = np.clip((1 - rim) / 0.55, 0, 1)
t = t * t * (3 - 2 * t)
top = np.percentile(v[rim > 0.9], 50)
v = 1 - np.clip(1 - v / top, 0, 1) * t
a[..., :3] = v[..., None]
a[..., 3] = 1
img.pixels.foreach_set(a.ravel())
s.view_settings.view_transform = "Raw"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "BW"
img.save_render(args[1], scene=s)
print("BAKED", args[1])
