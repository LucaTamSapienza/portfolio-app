"""Write the raw GLB files the packer turns into the final ones.  --what luca|lod1|pack|pack_lod1"""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from common import *

what = opt("what", "luca")
RAW = os.path.join(TMP, "raw")
os.makedirs(RAW, exist_ok=True)
open_blend("08_pack" if what.startswith("pack") else "09_luca")


def tris(o):
    return sum(p.loop_total - 2 for p in o.data.polygons)


def thin(o, target):
    if tris(o) <= target:
        return
    activate(o)
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = target / tris(o)
    while o.modifiers[0] != m:
        bpy.ops.object.modifier_move_up(modifier="d")
    bpy.ops.object.modifier_apply(modifier="d")


def split(o, keep):
    """A copy of o with only the faces of some materials."""
    import bmesh

    c = o.copy()
    c.data = o.data.copy()
    bpy.context.scene.collection.objects.link(c)
    c.shape_key_clear() if c.data.shape_keys else None
    ids = {i for i, m in enumerate(c.data.materials) if m.name.split("_walk")[0] in keep}
    bm = bmesh.new()
    bm.from_mesh(c.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in ids], context="FACES")
    bm.to_mesh(c.data)
    bm.free()
    return c


meshes = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
if what == "lod1":
    for w in ("ride", "walk"):
        hard = split(meshes[w], ("strap_pad", "strap", "plastic", "button"))
        thin(hard, 1000)
        activate(meshes[w + "_lod1"])
        hard.select_set(True)
        bpy.ops.object.join()
        bpy.data.objects.remove(meshes[w])
        bpy.context.object.name = w
    for n, t in dict(body=2300, eyes=120, hair=2600, hair_nape=170, shoes=1300, helmet=1300, visor=260).items():
        thin(meshes[n], t)
elif what == "luca":
    for w in ("ride_lod1", "walk_lod1"):
        bpy.data.objects.remove(meshes[w])
elif what == "pack_lod1":
    for n, t in dict(backpack=1300, backpack_parts=1000, backpack_lining=200).items():
        thin(meshes[n], t)
rig = bpy.data.objects.get("rig")
if rig:
    rig.name = "luca"
    if rig.animation_data:
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    for n, at in (("socket_backpack", "backpack"),):
        b = rig.data.bones[at]
        e = bpy.data.objects.new(n, None)
        bpy.context.scene.collection.objects.link(e)
        e.empty_display_size = 0.05
        e.parent, e.parent_type, e.parent_bone = rig, "BONE", at
        e.matrix_parent_inverse = Matrix.Translation((0, -b.length, 0))  # the tail is where Blender hangs things: go back to the head
        # Blender adds its own turn from bone to world axes on export: undo it, so that the socket has the axes of the game.
        e.matrix_basis = Matrix.Rotation(math.radians(-90), 4, "X")
total = 0
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    c = o.data.color_attributes.get("ao")
    if c:
        # Only hard parts were given occlusion per vertex; the cloth has it in its texture and must stay white here.
        mat = np.empty(len(o.data.polygons), int)
        o.data.polygons.foreach_get("material_index", mat)
        soft = np.array([m.name.startswith(("denim", "knit")) for m in o.data.materials])
        if soft.any():
            v = np.empty(len(c.data) * 4, np.float32)
            c.data.foreach_get("color", v)
            v = v.reshape(-1, 4)
            if c.domain == "CORNER":
                lp = np.repeat(soft[mat], [p.loop_total for p in o.data.polygons])
                v[lp] = 1
            else:
                vi = np.empty(len(o.data.loops), int)
                o.data.loops.foreach_get("vertex_index", vi)
                lp = np.repeat(soft[mat], [p.loop_total for p in o.data.polygons])
                v[np.unique(vi[lp])] = 1
            c.data.foreach_set("color", v.ravel())
        k = [a.name for a in o.data.color_attributes].index("ao")
        o.data.color_attributes.active_color_index = o.data.color_attributes.render_color_index = k
    total += tris(o)
    print("MESH", o.name, tris(o), [m.name for m in o.data.materials], [u.name for u in o.data.uv_layers], "ao" if c else "")
print("TOTAL", what, total)
f = os.path.join(RAW, what + ".glb")
bpy.ops.export_scene.gltf(
    filepath=f,
    export_format="GLB",
    export_yup=True,
    export_apply=False,
    export_animations=bool(rig),
    export_animation_mode="ACTIONS",
    export_anim_slide_to_zero=True,
    export_optimize_animation_size=True,
    export_def_bones=False,
    export_rest_position_armature=True,
    export_all_influences=False,
    export_influence_nb=4,
    export_vertex_color="ACTIVE",
    export_all_vertex_colors=False,
    export_active_vertex_color_when_no_material=False,
    export_tangents=False,
    export_morph=True,
    export_morph_normal=False,
    export_morph_animation=False,
    export_image_format="AUTO",
    export_lights=False,
    export_cameras=False,
    export_force_sampling=True,
    export_frame_step=1,
    export_extras=False,
)
print("WROTE", what, os.path.getsize(f) // 1024, "KB")
