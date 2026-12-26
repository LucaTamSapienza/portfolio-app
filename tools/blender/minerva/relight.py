# The three lamps on the bronze alone, when its shape has changed and hers has not: light.py without the high head.
#   blender -b --factory-startup -P relight.py -- <work with solid.json, bronze.json, hand_high.npz> [size] [samples]
import bpy, sys, os, json, numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from stone import sheet, grab
from lamps import lamps

W, *r = sys.argv[sys.argv.index("--") + 1 :]
size = int(r[0]) if r else 1024
n = int(r[1]) if len(r) > 1 else 48
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
back = lambda v: np.c_[v[:, 0], -v[:, 2], v[:, 1]]
three = lambda a: np.array(a, float).reshape(-1, 3)


def body(name, P, I, colour):
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], np.asarray(I).reshape(-1, 3).tolist())
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = 1
    b.inputs["Specular IOR Level"].default_value = 0
    me.materials.append(m)
    return o


s, b, h = json.load(open(f"{W}/solid.json")), json.load(open(f"{W}/bronze.json")), np.load(f"{W}/hand_high.npz")
body("stone", back(three(s["P"])), s["I"], (0.5, 0.5, 0.5))
body("hand", h["P"], h["I"], (0.5, 0.5, 0.5))
I = np.array(b["I"])
br = body("bronze", back(three(b["P"])), I, (0.12, 0.13, 0.10))
U = np.array(b["U"]).reshape(-1, 2)
U[:, 1] = 1 - U[:, 1]
uv = br.data.uv_layers.new(name="uv")
uv.data.foreach_set("uv", U[I].ravel())
br.data.normals_split_custom_set_from_vertices(back(three(b["N"])).tolist())
S.render.engine = "CYCLES"
C = S.cycles
C.samples = n
C.use_denoising = False
C.device = "CPU"
C.max_bounces = C.diffuse_bounces = 3
C.sample_clamp_indirect = 6
img = sheet(size, br.data)
B = S.render.bake
B.margin = 0
B.use_clear = True
B.use_pass_direct = B.use_pass_indirect = True
B.use_pass_color = False
for what in ("sky", "flood", "answer"):
    had = set(S.objects)
    lamps(S, what)
    bpy.ops.object.select_all(action="DESELECT")
    br.select_set(True)
    bpy.context.view_layer.objects.active = br
    bpy.ops.object.bake(type="DIFFUSE")
    a = grab(img, f"{W}/light_{what}_bronze.npy")
    print("RELIGHT", what, a.mean().round(3), a.max().round(2), flush=True)
    [bpy.data.objects.remove(o) for o in set(S.objects) - had]
