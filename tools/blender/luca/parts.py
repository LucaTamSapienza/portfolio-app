"""What every file of Luca is put together with: pieces from other files, materials the exporter understands, fewer triangles."""

from common import *
from mathutils.bvhtree import BVHTree

TEX = os.path.join(TMP, "tex")


def append(blend, names):
    with bpy.data.libraries.load(os.path.join(BLEND, blend + ".blend")) as (a, b):
        b.objects = [n for n in a.objects if n in names]
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
    return {o.name.split(".")[0]: o for o in b.objects}


def image(name, color):
    f = os.path.join(TEX, name + ".png")
    i = bpy.data.images.get(name + ".png") or bpy.data.images.load(f)
    i.colorspace_settings.name = "sRGB" if color else "Non-Color"
    return i


def material(name, base=None, alb=None, nrm=None, orm=None, rough=0.6, metal=0.0, uv="atlas", alpha=False, both=False, ao=False):
    m = bpy.data.materials.new("new")
    old = bpy.data.materials.get(name)
    if old:
        old.name = name + "_old"
    m.name = name
    m.use_nodes = True
    m.use_backface_culling = not both
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    u = nt.nodes.new("ShaderNodeUVMap")
    u.uv_map = uv
    L = nt.links.new

    def tex(n, c):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image(n, c)
        t.name = n
        L(u.outputs[0], t.inputs[0])
        return t

    if alb:
        t = tex(alb, True)
        L(t.outputs[0], p.inputs["Base Color"])
        if alpha:
            L(t.outputs[1], p.inputs["Alpha"])
    elif base:
        p.inputs["Base Color"].default_value = (*base, 1)
    p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = rough, metal
    if orm:
        t = tex(orm, False)
        s = nt.nodes.new("ShaderNodeSeparateColor")
        L(t.outputs[0], s.inputs[0])
        L(s.outputs[1], p.inputs["Roughness"])
        g = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        if not g.interface.items_tree:
            g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        gn = nt.nodes.new("ShaderNodeGroup")
        gn.node_tree = g
        L(s.outputs[0], gn.inputs[0])
    if nrm:
        t = tex(nrm, False)
        n = nt.nodes.new("ShaderNodeNormalMap")
        n.uv_map = uv
        L(t.outputs[0], n.inputs["Color"])
        L(n.outputs[0], p.inputs["Normal"])
    m["kind"] = name
    return m


def dress(o, mats):
    """mats: name of the old material -> new material."""
    for i, s in enumerate(o.data.materials):
        k = s.name.split(".")[0].replace("_old", "")
        o.data.materials[i] = mats[k]


def clean(o, uvs, color=False):
    for l in [l.name for l in o.data.uv_layers if l.name not in uvs]:
        o.data.uv_layers.remove(o.data.uv_layers[l])
    o.data.uv_layers.active = o.data.uv_layers[uvs[0]]
    for a in [a.name for a in o.data.attributes if a.name in ("panel", "hairtint")]:
        o.data.attributes.remove(o.data.attributes[a])
    if not color and "ao" in o.data.color_attributes:
        o.data.color_attributes.remove(o.data.color_attributes["ao"])


def thin(o, target):
    """Collapse to about `target` triangles, keeping the seams of the texture layout."""
    tri = sum(p.loop_total - 2 for p in o.data.polygons)
    if tri <= target:
        return
    activate(o)
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio, m.delimit = target / tri, {"UV", "MATERIAL"}
    while o.modifiers[0] != m:
        bpy.ops.object.modifier_move_up(modifier="d")
    bpy.ops.object.modifier_apply(modifier="d")
    print("THIN", o.name, tri, "->", sum(p.loop_total - 2 for p in o.data.polygons))


def on_rig(o, rig):
    o.parent = rig
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    m = o.modifiers.new("rig", "ARMATURE")
    m.object = rig


def flat(o):
    """Coordinates and normals in the world, without modifiers."""
    o.modifiers.clear()
    o.parent = None
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
    o.data.update()
    n = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("normal", n)
    return coords(o), n.reshape(-1, 3)


def fan(o):
    """Triangles, and where their corners are on the paper pattern."""
    uv = np.zeros(len(o.data.loops) * 2, np.float32)
    if "atlas" in o.data.uv_layers:
        o.data.uv_layers["atlas"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    t = [
        (p.vertices[0], p.vertices[j], p.vertices[j + 1], p.loop_indices[0], p.loop_indices[j], p.loop_indices[j + 1])
        for p in o.data.polygons
        for j in range(1, p.loop_total - 1)
    ]
    t = np.array(t)
    return t[:, :3], uv[t[:, 3:]]


def follow(low, high, moves):
    """Values given on the vertices of `high`, read at the vertices of its thinner copy: they share the paper pattern."""
    tri, uv = fan(high)
    flat3 = np.concatenate([uv, np.zeros((len(uv), 3, 1))], 2)
    tree = BVHTree.FromPolygons([tuple(p) for p in flat3.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(uv))])
    lt = np.empty(len(low.data.loops), int)
    low.data.loops.foreach_get("vertex_index", lt)
    lu = np.empty(len(lt) * 2, np.float32)
    low.data.uv_layers["atlas"].data.foreach_get("uv", lu)
    lu = lu.reshape(-1, 2)
    out, seen = [np.zeros((len(low.data.vertices), m.shape[1])) for m in moves], np.zeros(len(low.data.vertices))
    for v, q in zip(lt, lu):
        co, _, i, _ = tree.find_nearest(Vector((q[0], q[1], 0)))
        a, b, c = uv[i]
        k = np.linalg.lstsq(np.array([[a[0], b[0], c[0]], [a[1], b[1], c[1]], [1, 1, 1]]), np.array([co.x, co.y, 1]), rcond=None)[0]
        for o_, m in zip(out, moves):
            o_[v] += k @ m[tri[i]]
        seen[v] += 1
    return [o_ / np.maximum(seen, 1)[:, None] for o_ in out]


def beside(low, high, move):
    """The same through the shortest way in space: for the collar, whose pattern is folded on itself."""
    tri, _ = fan(high)
    h = coords(high)
    tree = BVHTree.FromPolygons([tuple(p) for p in h], [tuple(int(i) for i in t) for t in tri])
    out = np.zeros((len(low), 3))
    for v, p in enumerate(low):
        co, _, i, _ = tree.find_nearest(Vector(p))
        a, b, c = h[tri[i]]
        k = np.linalg.lstsq(np.array([a, b, c]).T, np.array(co), rcond=None)[0]
        out[v] = (k / max(k.sum(), 1e-9)) @ move[tri[i]]
    return out


def undo(x, n, w, mats):
    """Back to the skeleton at rest. three.js skins normals with the plain matrix: undo exactly that."""
    m = np.linalg.inv(np.einsum("vb,bij->vij", w, mats))
    n = np.einsum("vij,vj->vi", m[:, :3, :3], n)
    return np.einsum("vij,vj->vi", m[:, :3, :3], x) + m[:, :3, 3], n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
