"""blender -b -P export.py -- <lulu.blend> <out.glb>"""
import bpy, sys
SRC, OUT = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=SRC)
arm = bpy.data.objects["lulu"]
arm.animation_data_create()
for a in bpy.data.actions:                      # one NLA strip per action: that is what the exporter turns into clips
    t = arm.animation_data.nla_tracks.new(); t.name = a.name
    t.strips.new(a.name, int(a.frame_range[0]), a)
arm.animation_data.action = None
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_yup=True, export_apply=False, export_attributes=True, export_tangents=False,
                          export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True,
                          export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=True,
                          export_def_bones=False, export_skins=True, export_influence_nb=4, export_image_format="AUTO", export_lights=False, export_cameras=False)
