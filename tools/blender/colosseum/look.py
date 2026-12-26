"""Grey pictures of carved pieces, one bay or a run of them, in a few seconds:
Blender -b --factory-startup -P look.py -- DIR out.png "s1a,c1@0,0;s2a,c2@0,1" x,y,z tx,ty,tz [lens] [px]
Each group is pieces@bay offset,storey."""

import bpy, sys, numpy as np, pathlib
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1 :]
D = pathlib.Path(a[0])
cam, tgt = (Vector([float(v) for v in s.split(",")]) for s in a[3:5])
lens = float(a[5]) if len(a) > 5 else 35
px = int(a[6]) if len(a) > 6 else 900
FLOOR = [0, 10.6, 22.45, 34.05]
W = 6.77
K = 1 / 100.0
s = bpy.context.scene
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
mat = bpy.data.materials.new("m")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.46, 0.4, 1)
mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
for g in a[2].split(";"):
    n, w = g.split("@")
    off, f = (int(v) for v in w.split(","))
    for name in n.split(","):
        m = name.startswith("-")
        z = np.load(D / f"{name.strip('-')}.npz")
        V = z["V"].copy()
        F = z["F"]
        if m:
            V[:, 0] *= -1
            F = F[:, ::-1]
        x = (V[:, 0] + off * W) * K
        r = 1 / K + V[:, 2]
        P = np.stack([r * np.sin(x), -(r * np.cos(x) - 1 / K), V[:, 1] + FLOOR[f]], 1)
        me = bpy.data.meshes.new(name)
        me.from_pydata(P.tolist(), [], F.tolist())
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        s.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 0))
bpy.context.object.data.materials.append(mat)
# game axes to Blender: x, -z, y
B = lambda v: Vector((v[0], -v[2], v[1]))
c = bpy.data.cameras.new("c")
c.lens = lens
o = bpy.data.objects.new("c", c)
s.collection.objects.link(o)
o.location = B(cam)
o.rotation_euler = (B(tgt) - B(cam)).to_track_quat("-Z", "Y").to_euler()
s.camera = o
L = bpy.data.lights.new("s", "SUN")
L.energy = 4
L.angle = 0.01
l = bpy.data.objects.new("s", L)
l.rotation_euler = Vector((-0.6, -0.55, 0.75)).to_track_quat("Z", "Y").to_euler()
s.collection.objects.link(l)
w = bpy.data.worlds.new("w")
s.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.45, 0.6, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
s.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "METAL"
pr.get_devices()
s.cycles.device = "GPU"
s.cycles.samples = 24
s.cycles.use_denoising = True
s.cycles.max_bounces = 3
s.render.resolution_x = px
s.render.resolution_y = int(px * 1.15) if "tall" in a else int(px * 0.62)
s.render.filepath = str(pathlib.Path(a[1]).resolve())
bpy.ops.render.render(write_still=True)
