"""blender -b composed.blend -P export.py -- out.glb [--quality 88]   (textures as WebP, both UV sets, custom normals)"""

import os
import sys
import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1 :]
q = int(a[a.index("--quality") + 1]) if "--quality" in a else 88
os.makedirs(os.path.dirname(os.path.abspath(a[0])), exist_ok=True)
LOD = int(a[a.index("--lod") + 1]) if "--lod" in a else 0
MESH = list({o.data.name: o.data for o in bpy.data.objects if o.type == "MESH"}.values())  # each mesh once, wheels share theirs
uses_atlas = lambda m: any(n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("vehicle_color") for n in m.node_tree.nodes)
GRAIN = {"plastic_black": 25.0, "seat": 22.0}  # tiles per metre of the one normal map; everything else sits on its flat corner


def merge():
    """All that lives in the atlas becomes one material, so each node is one draw call plus paint, glass and lamps."""
    src = bpy.data.materials.get("plastic_black") or next(m for m in bpy.data.materials if m.name != "paint" and m.users and uses_atlas(m))
    at = src.copy()
    at.name = "atlas"
    nt = at.node_tree
    for n in [n for n in nt.nodes if n.type == "MAPPING"]:
        uv = next(k for k in nt.nodes if k.type == "UVMAP" and k.uv_map == "metric")
        im = next(k for k in nt.nodes if k.type == "TEX_IMAGE" and k.image and k.image.name.startswith("grain"))
        nt.links.new(uv.outputs[0], im.inputs[0])
        nt.nodes.remove(n)
    if LOD:
        for l in [l for l in nt.links if l.to_socket.name == "Normal" and l.to_node.type == "BSDF_PRINCIPLED"]:
            nt.links.remove(l)
    for me in MESH:
        n = len(me.polygons)
        mi = np.empty(n, int)
        me.polygons.foreach_get("material_index", mi)
        old = list(me.materials)
        into = [m.name != "paint" and uses_atlas(m) for m in old]
        if LOD == 0:
            uv = np.empty(len(me.loops) * 2)
            L = me.uv_layers["metric"].data
            L.foreach_get("uv", uv)
            uv = uv.reshape(-1, 2)
            k = np.array([GRAIN.get(m.name, 0) if j else 0 for m, j in zip(old, into)])[np.repeat(mi, 3)]
            uv = np.where(k[:, None] > 0, uv * k[:, None], 3 / 256)
            L.foreach_set("uv", uv.ravel())
        else:
            me.uv_layers.remove(me.uv_layers["metric"])
        keep = [m for m, j in zip(old, into) if not j]
        new = ([at] if any(into) else []) + keep
        to = np.array([0 if j else new.index(m) for m, j in zip(old, into)])
        me.materials.clear()
        for m in new:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", to[mi])
        me.update()


for me in MESH:
    if "island" in me.attributes:
        me.attributes.remove(me.attributes["island"])
merge()
bpy.ops.export_scene.gltf(
    filepath=os.path.abspath(a[0]),
    export_format="GLB",
    export_image_format="WEBP",
    export_image_quality=q,
    export_yup=True,
    export_apply=False,
    export_animations=False,
    export_lights=False,
    export_cameras=False,
    export_extras=False,
    export_tangents=False,
)
print("GLB", a[0], os.path.getsize(a[0]) // 1024, "KB")
