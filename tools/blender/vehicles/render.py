"""Render a saved build: blender -b file.blend -P render.py -- out.png --views a,b [--px 700]. Kept apart so building never waits for the GPU."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import look

a = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
bpy.ops.preferences.addon_enable(module="cycles")
if opt("--glb"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(opt("--glb")))
    for k in ("steer", "wheel_front", "wheel_rear", "stand_side"):  # --steer 25 turns the bars, to prove that the pivots work
        if opt("--" + k):
            import math

            o = bpy.data.objects[k]
            q = o.rotation_quaternion.copy()
            o.rotation_mode = "QUATERNION"
            from mathutils import Quaternion

            o.rotation_quaternion = q @ Quaternion((0, 0, 1) if k == "steer" else (1, 0, 0), math.radians(float(opt("--" + k))))
    if opt("--lean"):  # leaning on its side stand: root rotation.z in the game, positive here is to its left
        import math
        from mathutils import Matrix

        o = bpy.data.objects["root"]
        o.matrix_world = Matrix.Rotation(math.radians(float(opt("--lean"))), 4, (0, 1, 0)) @ o.matrix_world
if "--back" in a:  # back faces in magenta: the game would show a hole there
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        clear = m.name.startswith("glass_") and m.name != "glass_dark"
        nt.nodes.clear()
        N = nt.nodes.new
        o, g = N("ShaderNodeOutputMaterial"), N("ShaderNodeNewGeometry")
        mx, d, e = (
            N("ShaderNodeMixShader"),
            N("ShaderNodeBsdfTransparent" if clear else "ShaderNodeBsdfDiffuse"),
            N("ShaderNodeBsdfTransparent" if clear else "ShaderNodeEmission"),
        )
        if not clear:
            e.inputs[0].default_value = (1, 0, 0.6, 1)
            e.inputs[1].default_value = 2
        nt.links.new(g.outputs["Backfacing"], mx.inputs[0])
        nt.links.new(d.outputs[0], mx.inputs[1])
        nt.links.new(e.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], o.inputs[0])
look.stage(hdr=opt("--hdr", "urban.hdr"), sun=float(opt("--sun", 2.5)))
look.shoot(
    a[0],
    opt("--views", "side_l,back34_l").split(","),
    px=int(opt("--px", 700)),
    samples=int(opt("--samples", 24)),
    aspect=float(opt("--aspect", 1)),
    engine=opt("--engine", "cycles"),
)
print("LOOK", a[0])
