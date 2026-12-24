"""blender -b composed.blend -P export.py -- out.glb [--quality 88]   (textures as WebP, both UV sets, custom normals)"""
import os
import sys
import bpy
a = sys.argv[sys.argv.index("--") + 1:]; q = int(a[a.index("--quality") + 1]) if "--quality" in a else 88
os.makedirs(os.path.dirname(os.path.abspath(a[0])), exist_ok=True)
for o in bpy.data.objects:
    if o.type == "MESH":
        o.data.attributes.remove(o.data.attributes["island"])
        if not any("grain" in (n.image.name if n.type == "TEX_IMAGE" and n.image else "") for m in o.data.materials for n in m.node_tree.nodes):
            o.data.uv_layers.remove(o.data.uv_layers["metric"])   # the second set only serves the grain
bpy.ops.export_scene.gltf(filepath=os.path.abspath(a[0]), export_format="GLB", export_image_format="WEBP", export_image_quality=q, export_yup=True, export_apply=False, export_animations=False,
                          export_lights=False, export_cameras=False, export_extras=False, export_tangents=False)
print("GLB", a[0], os.path.getsize(a[0]) // 1024, "KB")
