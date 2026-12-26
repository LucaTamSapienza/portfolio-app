# From the high hand to the one the game draws: fewer triangles, a sheet, and every picture that has to be cooked.
#   blender -b --factory-startup -P fist.py -- <work with hand_high.npz and solid.json> [size] [triangles] [gpu]
import bpy, bmesh, sys, os, json, numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from stone import marble, show_marks, sheet, grab
from lamps import lamps

W, *r = sys.argv[sys.argv.index("--") + 1 :]
size = int(r[0]) if r else 1024
want = int(r[1]) if len(r) > 1 else 7600
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
d = np.load(f"{W}/hand_high.npz")


def card(C):
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.get_devices()
    [setattr(x, "use", True) for x in p.devices]
    C.device = "GPU"


def body(name, P, I):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(P, float).reshape(-1, 3).tolist(), [], np.asarray(I).reshape(-1, 3).tolist())
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    return o


def only(*o):
    bpy.ops.object.select_all(action="DESELECT")
    [q.select_set(True) for q in o]
    bpy.context.view_layer.objects.active = o[-1]


high = body("high", d["P"], d["I"])
low = body("low", d["P"], d["I"])
only(low)
m = low.modifiers.new("d", "DECIMATE")
m.ratio = want / len(d["I"])
m.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier="d")
b = bmesh.new()
b.from_mesh(low.data)
bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, -0.14), plane_no=(0, 0, 1), clear_inner=True)
bmesh.ops.triangulate(b, faces=b.faces[:])
b.to_mesh(low.data)
b.free()
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=np.radians(62), island_margin=0.006, area_weight=0.6)
bpy.ops.object.mode_set(mode="OBJECT")
low.data.shade_smooth()
print("FIST", len(low.data.polygons), "triangles")
# what stands round it and throws shadows: she, her shield, the shaft. In the game's axes, so back to Blender's
s, m = (json.load(open(f"{W}/{k}.json")) for k in ("solid", "bronze"))
P = np.array(s["P"] + m["P"]).reshape(-1, 3)
rest = body("rest", np.c_[P[:, 0], -P[:, 2], P[:, 1]], s["I"] + [i + len(s["P"]) // 3 for i in m["I"]])
g = bpy.data.materials.new("rest")
g.use_nodes = True
g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.29, 0.26, 1)
g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
rest.data.materials.append(g)
S.render.engine = "CYCLES"
C = S.cycles
C.use_denoising = False
C.device = "CPU"
len(r) > 2 and card(C)
C.max_bounces = C.diffuse_bounces = 3
C.sample_clamp_indirect = 6
img = sheet(size, low.data)
high.data.materials.append(marble())
B = S.render.bake
B.use_selected_to_active = True
B.cage_extrusion = 0.04
B.max_ray_distance = 0.09
B.margin = 0
B.use_clear = True


def cook(kind, n, file, **o):
    C.samples = n
    only(high, low)
    bpy.ops.object.bake(type=kind, **o)
    a = grab(img, f"{W}/{file}.npy")
    print("FIST", file, a.mean().round(3), a.max().round(3), flush=True)


rest.hide_render = True
B.normal_space = "TANGENT"
cook("NORMAL", 4, "h_normal")
rest.hide_render = False
S.world = bpy.data.worlds.new("w")
S.world.light_settings.distance = 0.5
cook("AO", 32, "h_shade")
S.world.light_settings.distance = 0.05
cook("AO", 24, "h_fold")
B.use_pass_direct = B.use_pass_indirect = True
B.use_pass_color = False
for what, n in (("sky", 40), ("flood", 40), ("answer", 24)):
    had = set(S.objects)
    lamps(S, what)
    cook("DIFFUSE", n, f"h_{what}")
    [bpy.data.objects.remove(o) for o in set(S.objects) - had]
t = high.data.materials[0].node_tree
show_marks(high)
cook("EMIT", 1, "h_marks")
geo = t.nodes.new("ShaderNodeNewGeometry")
e = t.nodes.new("ShaderNodeEmission")
half = t.nodes.new("ShaderNodeVectorMath")
half.operation = "MULTIPLY_ADD"
half.inputs[1].default_value = half.inputs[2].default_value = (0.1, 0.1, 0.1)
t.links.new(geo.outputs["Position"], half.inputs[0])
t.links.new(half.outputs[0], e.inputs[0])
t.links.new(e.outputs[0], t.nodes["Material Output"].inputs[0])
cook("EMIT", 1, "h_where")
t.links.new(geo.outputs["Normal"], half.inputs[0])
half.inputs[1].default_value = half.inputs[2].default_value = (0.5, 0.5, 0.5)
cook("EMIT", 1, "h_way")
low.data.materials.clear()
low.name = low.data.name = "fist"
low.data.materials.append(bpy.data.materials.new("marble"))
only(low)
bpy.ops.export_scene.gltf(
    filepath=f"{W}/fist_raw.glb",
    use_selection=True,
    export_apply=True,
    export_tangents=False,
    export_materials="EXPORT",
    export_vertex_color="NONE",
)
