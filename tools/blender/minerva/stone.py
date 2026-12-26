# What the bakes share: the high head in its stone, the low one that receives, how a picture is taken off it.
import bpy, numpy as np


def metal(W):
    """Crest, shield and spear, as one thing that throws shadows and takes light."""
    d = np.load(f"{W}/bronze.npz")
    keep = ~np.isin(d["names"], ["rim"])
    me = bpy.data.meshes.new("bronze")
    me.from_pydata(d["P"].tolist(), [], d["I"][keep].tolist())
    uv = me.uv_layers.new(name="uv")
    uv.data.foreach_set("uv", d["U"][d["I"][keep].ravel()].ravel())
    me.shade_smooth()
    me.normals_split_custom_set_from_vertices(d["N"].tolist())
    o = bpy.data.objects.new("bronze", me)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("bronze")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.13, 0.10, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    me.materials.append(m)
    return o


def sheet(size, *meshes):
    """A picture that every material of these meshes is ready to receive."""
    img = bpy.data.images.new("sheet", size, size, float_buffer=True, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    for me in meshes:
        if not me.materials:
            m = bpy.data.materials.new("target")
            m.use_nodes = True
            me.materials.append(m)
        t = me.materials[0].node_tree.nodes
        n = t.new("ShaderNodeTexImage")
        n.image = img
        t.active = n
    return img


def ready(W, size, samples, gpu=False, bronze=False):
    bpy.ops.wm.open_mainfile(filepath=f"{W}/high.blend")
    S = bpy.context.scene
    bpy.ops.object.select_all(action="DESELECT")
    parts = [bpy.data.objects[k] for k in ("head", "body", "hand")]
    [o.select_set(True) for o in parts]
    high = bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    high.name = "high"
    high.data.materials.clear()
    d = np.load(f"{W}/unfolded.npz")
    P, I, U = d["P"], d["I"], d["U"]
    me = bpy.data.meshes.new("low")
    me.from_pydata(P.tolist(), [], I.tolist())
    uv = me.uv_layers.new(name="uv")
    uv.data.foreach_set("uv", U[I.ravel()].ravel())
    me.shade_smooth()
    low = bpy.data.objects.new("low", me)
    S.collection.objects.link(low)
    L = np.load(f"{W}/low.npz")
    # split along the seams of the sheet, but lit as one surface
    weld = np.zeros((len(L["P"]), 3))
    f = L["P"][L["I"]]
    n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
    [np.add.at(weld, L["I"][:, k], n) for k in range(3)]
    weld /= np.linalg.norm(weld, axis=1, keepdims=True) + 1e-12
    N = weld[d["M"]]
    me.normals_split_custom_set_from_vertices(N.tolist())
    np.savez(f"{W}/normals.npz", N=N.astype("f4"))
    S.render.engine = "CYCLES"
    C = S.cycles
    C.samples = samples
    C.use_denoising = False
    C.device = "CPU"
    if gpu:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "METAL"
        p.get_devices()
        [setattr(x, "use", True) for x in p.devices]
        C.device = "GPU"
    img = sheet(size, me)
    high.data.materials.append(marble())
    B = S.render.bake
    B.use_selected_to_active = True
    B.cage_extrusion = 0.04
    B.max_ray_distance = 0.09
    B.margin = 0
    B.use_clear = True
    bpy.ops.object.select_all(action="DESELECT")
    high.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    return S, high, low, img


def grab(img, file):
    a = np.empty(img.size[0] * img.size[1] * 4, dtype="f4")
    img.pixels.foreach_get(a)
    a = a.reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
    np.save(file, a.astype("f2"))
    return a


def marble():
    """What a scan of a small thing cannot know about a large one: chisel, pores, veins that the rain has opened, cracks."""
    m = bpy.data.materials.new("marble")
    m.use_nodes = True
    t = m.node_tree
    N, K = t.nodes, t.links
    pbsdf = N["Principled BSDF"]
    pbsdf.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
    pbsdf.inputs["Roughness"].default_value = 1
    pbsdf.inputs["Specular IOR Level"].default_value = 0
    co = N.new("ShaderNodeTexCoord").outputs["Object"]

    def noise(scale, detail=4, rough=0.55, stretch=(1, 1, 1)):
        v = N.new("ShaderNodeMapping")
        v.inputs["Scale"].default_value = stretch
        K.new(co, v.inputs[0])
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        K.new(v.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(x, a, b, lo=0.0, hi=1.0):
        r = N.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        r.inputs[1].default_value = a
        r.inputs[2].default_value = b
        r.inputs[3].default_value = lo
        r.inputs[4].default_value = hi
        K.new(x, r.inputs[0])
        return r.outputs[0]

    def do(op, a, b):
        r = N.new("ShaderNodeMath")
        r.operation = op
        [
            K.new(q, r.inputs[i]) if not isinstance(q, (int, float)) else setattr(r.inputs[i], "default_value", q)
            for i, q in enumerate((a, b))
        ]
        return r.outputs[0]

    vor = N.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 16
    K.new(co, vor.inputs["Vector"])
    pores = do("MULTIPLY", ramp(vor.outputs["Distance"], 0.08, 0.30, -1, 0), ramp(noise(2.3, 3), 0.50, 0.66))
    fine = do("MULTIPLY", do("SUBTRACT", noise(26, 6, 0.62), 0.5), 1.0)
    rain = do("MULTIPLY", do("SUBTRACT", noise(9, 5, 0.6, (1, 1, 0.22)), 0.5), 1.1)
    chips = ramp(noise(3.1, 5, 0.6), 0.64, 0.70, 0, -1.5)
    crack = N.new("ShaderNodeTexVoronoi")
    crack.feature = "DISTANCE_TO_EDGE"
    crack.inputs["Scale"].default_value = 0.42
    warp = N.new("ShaderNodeVectorMath")
    warp.operation = "MULTIPLY_ADD"
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.7
    nz.inputs["Detail"].default_value = 6
    K.new(co, nz.inputs["Vector"])
    K.new(nz.outputs["Color"], warp.inputs[0])
    warp.inputs[1].default_value = (0.55, 0.55, 0.55)
    K.new(co, warp.inputs[2])
    K.new(warp.outputs[0], crack.inputs["Vector"])
    split = do("MULTIPLY", ramp(crack.outputs["Distance"], 0.0, 0.011, -3.2, 0), ramp(noise(0.8, 2), 0.42, 0.56))
    h = do("ADD", do("ADD", do("ADD", pores, fine), do("ADD", rain, chips)), split)
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 1
    b.inputs["Distance"].default_value = 0.0085
    K.new(h, b.inputs["Height"])
    K.new(b.outputs["Normal"], pbsdf.inputs["Normal"])
    # the same marks, for whoever paints: pores, chips, cracks
    c = N.new("ShaderNodeCombineColor")
    K.new(do("MULTIPLY", pores, -1), c.inputs[0])
    K.new(do("MULTIPLY", chips, -0.66), c.inputs[1])
    K.new(do("MULTIPLY", split, -0.31), c.inputs[2])
    e = N.new("ShaderNodeEmission")
    e.name = "marks"
    K.new(c.outputs[0], e.inputs[0])
    return m


def show_marks(high):
    t = high.data.materials[0].node_tree
    t.links.new(t.nodes["marks"].outputs[0], t.nodes["Material Output"].inputs[0])
