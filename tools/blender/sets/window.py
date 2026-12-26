"""The lit window of the office, as somebody across the road sees it: a photograph of the room there is upstairs, with him in it, taken from where the eye of the
game stands. Three plates, because an eye that moves sees one thing slide behind another: the room, him with his desk, the blind.

    blender -b office.blend -P window.py -- OUT_DIR [--look W SPP]      LUCA_DESK: where 09_luca.blend is
--look: one small picture of all three. Without it: room.png, him.png, blind.png, for window_pack.py."""

import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../luca")]
import bpy, numpy as np
from mathutils import Matrix, Vector
from kit import *
import lamps, look
import common, fk
from act import Ctl

a = sys.argv[sys.argv.index("--") + 1 :]
out = os.path.abspath(a[0])
os.makedirs(out, exist_ok=True)
S = bpy.context.scene
# In the axes of the room: the middle of the opening, half of it, and the eye from there (src/play/glimpse.ts has the same numbers)
O = (-3.0, 1.50, 0.0)
W, H = 0.55, 0.725
EYE = (-3.83, -6.3, -13.7)
MARGIN = 1.24
c2 = lambda x, y, z: Vector((x, -z, y))
for n in ("blinds", "frames", "window_glass", "radiators", "hoodie", "rim", "net"):
    bpy.data.objects[n].hide_render = True


# the wall with the street window is the game's: here only its light is missing
def matter(name, rgb, rough=0.6, metal=0, emit=None, power=1, image=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = power
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = image
        m.node_tree.links.new(t.outputs[0], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = power
    return m


def box(name, at, size, m, yaw=0, bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0], size[2], size[1])
    o.location = c2(*at)
    o.rotation_euler.z = yaw
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width = bevel
        b.segments = 2
    o.data.materials.append(m)
    return o


def code(w=640, h=360):
    """Somebody's work: a tree of files, lines in few colours."""
    R = np.random.default_rng(5)
    im = np.zeros((h, w, 3))
    im[:] = (0.011, 0.014, 0.021)
    im[:, :110] = (0.007, 0.009, 0.014)
    im[:14] = (0.006, 0.007, 0.011)
    ink = [(0.55, 0.60, 0.68), (0.25, 0.50, 0.75), (0.60, 0.36, 0.60), (0.44, 0.58, 0.32), (0.62, 0.45, 0.25)]
    for y in range(24, h - 8, 11):
        if R.random() > 0.15:
            x = 10 + 10 * R.integers(0, 3)
            im[y : y + 4, x : x + R.integers(24, 64)] = (0.28, 0.31, 0.36)
    deep = 0
    for y in range(22, h - 10, 10):
        im[y : y + 4, 118:126] = (0.18, 0.20, 0.24)
        if R.random() < 0.13:
            deep = max(0, deep - 1)
            continue
        x = 140 + 18 * deep
        for k in range(R.integers(2, 6)):
            l = R.integers(10, 60)
            if x + l > w - 60:
                break
            im[y : y + 4, x : x + l] = ink[R.integers(0, 5)]
            x += l + 7
        deep = min(4, max(0, deep + R.integers(-1, 2)))
    i = bpy.data.images.new("code", w, h, float_buffer=True)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = im[::-1]
    i.pixels.foreach_set(px.ravel())
    return i


him, near = [], []
# ---- a desk one can stand at, by the window, a screen of twenty-seven inches on it
DX, DZ, TOP = O[0] + 0.27, 0.92, 1.03
white = matter("desk_top", (0.72, 0.71, 0.68), 0.45)
dark = matter("dark", (0.018, 0.018, 0.020), 0.5)
steel = matter("legs", (0.55, 0.55, 0.56), 0.4, 0.6)
near += [
    box("top", (DX, TOP, DZ), (0.72, 0.026, 0.86), white),
    box("leg", (DX, TOP / 2, DZ + 0.30), (0.07, TOP, 0.07), steel),
    box("leg2", (DX, TOP / 2, DZ - 0.30), (0.07, TOP, 0.07), steel),
]
yaw = math.radians(38)
n = Vector((-math.cos(yaw), 0, -math.sin(yaw)))
at = np.array([DX + 0.06, TOP + 0.415, DZ + 0.02])
face = at + np.array([n.x, 0, n.z]) * 0.0125  # it looks at him, and a little at the street
near += [
    box("screen_back", tuple(at), (0.022, 0.365, 0.612), dark, -yaw, 0.006),
    box("stem", (at[0] + 0.05, TOP + 0.19, at[2] + 0.02), (0.03, 0.38, 0.05), dark, -yaw),
    box("foot", (at[0] + 0.03, TOP + 0.02, at[2]), (0.18, 0.012, 0.22), dark, -yaw),
]
glow = matter("work", (0, 0, 0), 0.3, image=code(), power=2.6)
glow.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
u = Vector((math.sin(yaw), 0, -math.cos(yaw)))
hw, hh = 0.298, 0.1675
P = [face + np.array([u.x * sx * hw, sy * hh, u.z * sx * hw]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
me = bpy.data.meshes.new("work")
me.from_pydata([c2(*p) for p in P], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new(name="u")
for l, q in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
    l.uv = q
me.materials.append(glow)
o = bpy.data.objects.new("work", me)
S.collection.objects.link(o)
near.append(o)
near += [box("keys", (DX - 0.22, TOP + 0.024, DZ - 0.06), (0.14, 0.018, 0.43), dark, -0.25)]
# ---- him
with bpy.data.libraries.load(os.path.join(common.BLEND, "09_luca.blend")) as (f, t):
    t.objects = ["rig", "body", "eyes", "hair", "walk", "shoes"]
L = {o.name.split(".")[0]: o for o in t.objects}
[S.collection.objects.link(o) for o in t.objects]
rig = L["rig"]
rig.animation_data_clear()
sk = fk.Skeleton(rig)
for i in bpy.data.images:
    if "sarto" in i.filepath:
        i.filepath = os.path.join(common.WORK, "tmp/sarto/tex", os.path.basename(i.filepath))
c = Ctl.of(fk.stand_pose(sk))
c.bend("pelvis", pitch=2).spine(pitch=9, yaw=0).bend("neck_01", pitch=8).bend("head", pitch=1, yaw=4)
for s, g in (("l", 1), ("r", -1)):
    c.hand(
        s, pos=[g * 0.125, -0.36, TOP + 0.10], fingers=[-g * 0.22, -0.96, -0.12], palm=[0, -0.2, -1], elbow=[g * 0.55, 0.55, -0.9]
    ).fingers(s, 0.18, 0.2)
    c.bend("clavicle_" + s, roll=g * 2)
c.pose().apply()
keep = [i for i, m in enumerate(L["walk"].data.materials) if m.name.split(".")[0] in ("denim_walk", "knit_walk", "button")]
import bmesh

bm = bmesh.new()
bm.from_mesh(L["walk"].data)
bmesh.ops.delete(bm, geom=[q for q in bm.faces if q.material_index not in keep], context="FACES")
bm.to_mesh(L["walk"].data)
bm.free()
WHERE, TURN = (O[0] - 0.29, 0, 0.74), math.radians(90 + 20)
rig.matrix_world = Matrix.Translation(c2(*WHERE)) @ Matrix.Rotation(TURN, 4, "Z") @ rig.matrix_world
him = [L[k] for k in ("body", "eyes", "hair", "walk", "shoes")]
for m in bpy.data.materials:  # navy wool in a lit room is still blue
    if m.name.startswith("skin") and m.node_tree:
        m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.12
        m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (0.012, 0.005, 0.003)
# ---- the blind, pulled up to here
slat = matter("slat_w", (0.62, 0.57, 0.49), 0.55)
blind = [box("rail", (O[0], O[1] + H + 0.10, 0.115), (1.24, 0.05, 0.055), slat, 0, 0)]
y = O[1] + H + 0.07 - 0.16
R = np.random.default_rng(3)
for i in range(9):
    o = box(f"s{i}", (O[0], y - i * 0.044, 0.115), (1.22, 0.0022, 0.048), slat, 0, 0)
    o.rotation_euler.x = math.radians(30 + R.uniform(-5, 5))
    blind.append(o)
low = y - 9 * 0.044
for i in range(7):
    blind.append(box(f"p{i}", (O[0], low - i * 0.0052, 0.115), (1.22, 0.0026, 0.048), slat, 0, 0))
blind.append(box("bar", (O[0], low - 0.046, 0.115), (1.225, 0.016, 0.05), slat))
blind += [
    box(f"cord{k}", (O[0] + k * 0.40, (O[1] + H + 0.08 + low) / 2, 0.09), (0.0025, O[1] + H + 0.08 - low, 0.0025), slat, 0, 0)
    for k in (-1, 1)
]
blind.append(box("pull", (O[0] - 0.46, O[1] + 0.02, 0.09), (0.004, 1.3, 0.004), slat, 0, 0))
# ---- light: the ceiling is on, the street is blue and gold
lamps.light("office", dict(bulb=1.0), colour=True)
bpy.data.materials["light_ceiling"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.2


def area(name, at, to, size, power, rgb):
    l = bpy.data.lights.new(name, "AREA")
    l.shape = "RECTANGLE"
    l.size, l.size_y = size
    l.energy = power
    l.color = rgb
    o = bpy.data.objects.new(name, l)
    S.collection.objects.link(o)
    o.location = c2(*at)
    o.rotation_euler = (c2(*to) - c2(*at)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


area("dusk", (O[0], O[1] + 0.2, -0.9), (O[0], O[1], 1), (1.5, 1.6), 3, (0.80, 0.68, 0.78))
area("face", tuple(face + np.array([n.x, 0, n.z]) * 0.02), tuple(face + np.array([n.x, 0, n.z])), (0.58, 0.32), 5.5, (0.55, 0.74, 1))
area("desk_lamp", (O[0] - 0.95, 1.95, 1.25), (O[0] - 0.2, 1.5, 0.75), (0.16, 0.16), 15, (1, 0.66, 0.34))
for n in ("shell",):  # whatever is between the eye and the opening is not there for the eye
    o = bpy.data.objects[n]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    M = o.matrix_world
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if all((M @ v.co).y > -0.03 and True for v in q.verts)], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
# ---- the eye: its plate is parallel to the wall, so that any plane parallel to the wall is a rectangle of the picture
E = np.array(O) + EYE
cam = bpy.data.cameras.new("eye")
eye = bpy.data.objects.new("eye", cam)
S.collection.objects.link(eye)
S.camera = eye
eye.location = c2(*E)
eye.rotation_euler = (Vector((0, -1, 0))).to_track_quat("-Z", "Y").to_euler()
D = -EYE[2]
w, h = 2 * W * MARGIN, 2 * H * MARGIN
cam.sensor_fit = "HORIZONTAL"
cam.sensor_width = 36
cam.lens = 36 * D / w
right = eye.matrix_basis.to_3x3() @ Vector((1, 0, 0))
d = c2(*O) - c2(*E)
cam.shift_x = d.dot(right) / w
cam.shift_y = -EYE[1] / w
cam.clip_start = 5
cam.clip_end = 40


def shoot(name, px, spp, clear=False):
    look.cycles(spp)
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = px, round(px * h / w), 100
    S.render.film_transparent = clear
    S.render.image_settings.file_format = "PNG"
    S.render.image_settings.color_mode = "RGBA" if clear else "RGB"
    S.view_settings.view_transform = "Standard"
    S.view_settings.exposure = float(os.environ.get("EV", "0.75"))
    S.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)


plates = dict(him=him + near, blind=blind)
if "--look" in a:
    i = a.index("--look")
    shoot("look", int(a[i + 1]), int(a[i + 2]))
    sys.exit()
for which in a[a.index("--only") + 1].split(",") if "--only" in a else ("room", "him", "blind"):
    mine = plates.get(which)
    every = [o for o in S.objects if o.type == "MESH"]
    was = {o: o.visible_camera for o in every}
    for o in every:
        o.visible_camera = (o in mine) if mine else not any(o in p for p in plates.values())
    shoot(which, 640, 96, bool(mine))
    [setattr(o, "visible_camera", v) for o, v in was.items()]
