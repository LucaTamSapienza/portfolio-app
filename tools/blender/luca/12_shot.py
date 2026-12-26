"""A jump shot nobody jumps for, with a ball of fourteen centimetres: it rests on the fingers of the right hand, beside the
head, where whoever stands behind him sees it. The left hand keeps it company and lets it go first.

Two clips and no meshes, for src/play/office.ts: --out <raw.glb>   --look <folder> takes pictures instead."""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk
from act import play, FPS

open_blend("09_luca")
S = bpy.context.scene
S.render.fps = FPS
rig = obj("rig")
sk = fk.Skeleton(rig)
import shot
from shot import R, ALONG, OUT

SH = shot.poses(sk)
KEYS = SH.keys
LOOK = opt("look")
if LOOK:
    import scene

    S.render.engine = "BLENDER_WORKBENCH"
    S.display.shading.light, S.display.shading.color_type, S.display.shading.show_cavity = "STUDIO", "MATERIAL", True
    S.render.resolution_x, S.render.resolution_y = 420, 560
    S.world = bpy.data.worlds.new("w")
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    S.collection.objects.link(cam)
    S.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.35
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=32, ring_count=20)
    ball = bpy.context.object
    m = bpy.data.materials.new("b")
    m.diffuse_color = (0.8, 0.25, 0.05, 1)
    ball.data.materials.append(m)
    for o in bpy.data.objects:
        if o.name in ("ride", "helmet", "visor", "hair_nape", "backpack", "pack") or o.name.endswith("_lod1"):
            o.hide_render = True
    for frame in (0, 9, 17, 21, 40, 74) if opt("all") else (17, 26):
        p = play(KEYS, frame).pose()
        p.apply()
        g, pos = p.solve()
        f, a, n = fk.hand_axes(sk, "r")
        ball.location = pos["hand_r"] + g["hand_r"] @ (f * ALONG + n * OUT)
        ball.hide_render = frame > 17
        print(
            "FRAME",
            frame,
            "elbow",
            [round(v, 2) for v in pos["lowerarm_r"]],
            "wrist",
            [round(v, 2) for v in pos["hand_r"]],
            "eyes",
            round((pos["head"] + g["head"] @ Vector((0, 0, 0.08))).z, 2),
            "ball",
            [round(v, 3) for v in ball.location],
        )
        for az in (0, 100):
            t = math.radians(az + 8)
            d = Vector((math.sin(t) * -1, math.cos(t), 0.10))
            cam.location = Vector((-0.05, -0.05, 1.45)) + d * 6
            cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            S.render.filepath = os.path.join(LOOK, f"shot_{frame:02d}_{az}.png")
            bpy.ops.render.render(write_still=True)
else:
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    shot.clips(rig)
    for o in list(bpy.data.objects):
        if o != rig:
            bpy.data.objects.remove(o)
    rig.name = "luca"
    bpy.ops.export_scene.gltf(
        filepath=opt("out"),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_anim_slide_to_zero=True,
        export_optimize_animation_size=True,
        export_def_bones=False,
        export_rest_position_armature=True,
        export_lights=False,
        export_cameras=False,
        export_force_sampling=True,
        export_frame_step=1,
        export_extras=False,
    )
    print("WROTE", opt("out"), os.path.getsize(opt("out")) // 1024, "KB")
