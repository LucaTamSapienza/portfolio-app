"""The lit window of the office, as somebody across the road sees it: a photograph of the room there is upstairs, with him in it, taken from where the eye of the
game stands. Three plates, because an eye that moves sees one thing slide behind another: the room, him with his desk, the blind.

    blender -b office.blend -P window.py -- OUT_DIR [--look W SPP]      LUCA_DESK: where 09_luca.blend is
--look: one small picture of all three. Without it: room.png, him.png, blind.png, for window_pack.py."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../luca")]
import bpy, numpy as np
from mathutils import Matrix, Vector
from kit import *
import lamps, look
import common, fk
from act import Ctl
a = sys.argv[sys.argv.index("--") + 1:]; out = os.path.abspath(a[0]); os.makedirs(out, exist_ok=True); S = bpy.context.scene
# In the axes of the room: the middle of the opening, half of it, and the eye from there (src/play/glimpse.ts has the same numbers)
O = (-3.0, 1.50, 0.0); W, H = .55, .725; EYE = (-3.83, -6.3, -13.7); MARGIN = 1.24
c2 = lambda x, y, z: Vector((x, -z, y))
for n in ("blinds", "frames", "window_glass", "radiators", "hoodie", "rim", "net"): bpy.data.objects[n].hide_render = True
# the wall with the street window is the game's: here only its light is missing
def matter(name, rgb, rough=.6, metal=0, emit=None, power=1, image=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal
    if emit: p.inputs["Emission Color"].default_value = (*emit, 1); p.inputs["Emission Strength"].default_value = power
    if image: t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = image; m.node_tree.links.new(t.outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = power
    return m
def box(name, at, size, m, yaw=0, bevel=.003):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name; o.scale = (size[0], size[2], size[1]); o.location = c2(*at); o.rotation_euler.z = yaw; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 2
    o.data.materials.append(m); return o
def code(w=640, h=360):
    """Somebody's work: a tree of files, lines in few colours."""
    R = np.random.default_rng(5); im = np.zeros((h, w, 3)); im[:] = (.011, .014, .021); im[:, :110] = (.007, .009, .014); im[:14] = (.006, .007, .011); ink = [(.55, .60, .68), (.25, .50, .75), (.60, .36, .60), (.44, .58, .32), (.62, .45, .25)]
    for y in range(24, h - 8, 11):
        if R.random() > .15: x = 10 + 10 * R.integers(0, 3); im[y:y + 4, x:x + R.integers(24, 64)] = (.28, .31, .36)
    deep = 0
    for y in range(22, h - 10, 10):
        im[y:y + 4, 118:126] = (.18, .20, .24)
        if R.random() < .13: deep = max(0, deep - 1); continue
        x = 140 + 18 * deep
        for k in range(R.integers(2, 6)):
            l = R.integers(10, 60)
            if x + l > w - 60: break
            im[y:y + 4, x:x + l] = ink[R.integers(0, 5)]; x += l + 7
        deep = min(4, max(0, deep + R.integers(-1, 2)))
    i = bpy.data.images.new("code", w, h, float_buffer=True); px = np.ones((h, w, 4), np.float32); px[..., :3] = im[::-1]; i.pixels.foreach_set(px.ravel()); return i
him, near = [], []
# ---- a desk one can stand at, by the window, a screen of twenty-seven inches on it
DX, DZ, TOP = O[0] + .27, .92, 1.03; white = matter("desk_top", (.72, .71, .68), .45); dark = matter("dark", (.018, .018, .020), .5); steel = matter("legs", (.55, .55, .56), .4, .6)
near += [box("top", (DX, TOP, DZ), (.72, .026, .86), white), box("leg", (DX, TOP / 2, DZ + .30), (.07, TOP, .07), steel), box("leg2", (DX, TOP / 2, DZ - .30), (.07, TOP, .07), steel)]
yaw = math.radians(38); n = Vector((-math.cos(yaw), 0, -math.sin(yaw))); at = np.array([DX + .06, TOP + .415, DZ + .02]); face = at + np.array([n.x, 0, n.z]) * .0125     # it looks at him, and a little at the street
near += [box("screen_back", tuple(at), (.022, .365, .612), dark, -yaw, .006), box("stem", (at[0] + .05, TOP + .19, at[2] + .02), (.03, .38, .05), dark, -yaw), box("foot", (at[0] + .03, TOP + .02, at[2]), (.18, .012, .22), dark, -yaw)]
glow = matter("work", (0, 0, 0), .3, image=code(), power=2.6); glow.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0; u = Vector((math.sin(yaw), 0, -math.cos(yaw))); hw, hh = .298, .1675
P = [face + np.array([u.x * sx * hw, sy * hh, u.z * sx * hw]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; me = bpy.data.meshes.new("work"); me.from_pydata([c2(*p) for p in P], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="u")
for l, q in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = q
me.materials.append(glow); o = bpy.data.objects.new("work", me); S.collection.objects.link(o); near.append(o)
near += [box("keys", (DX - .22, TOP + .024, DZ - .06), (.14, .018, .43), dark, -.25)]
# ---- him
with bpy.data.libraries.load(os.path.join(common.BLEND, "09_luca.blend")) as (f, t): t.objects = ["rig", "body", "eyes", "hair", "walk", "shoes"]
L = {o.name.split(".")[0]: o for o in t.objects}; [S.collection.objects.link(o) for o in t.objects]; rig = L["rig"]; rig.animation_data_clear(); sk = fk.Skeleton(rig)
for i in bpy.data.images:
    if "sarto" in i.filepath: i.filepath = os.path.join(common.WORK, "tmp/sarto/tex", os.path.basename(i.filepath))
c = Ctl.of(fk.stand_pose(sk)); c.bend("pelvis", pitch=2).spine(pitch=9, yaw=0).bend("neck_01", pitch=8).bend("head", pitch=1, yaw=4)
for s, g in (("l", 1), ("r", -1)): c.hand(s, pos=[g * .125, -.36, TOP + .10], fingers=[-g * .22, -.96, -.12], palm=[0, -.2, -1], elbow=[g * .55, .55, -.9]).fingers(s, .18, .2); c.bend("clavicle_" + s, roll=g * 2)
c.pose().apply(); keep = [i for i, m in enumerate(L["walk"].data.materials) if m.name.split(".")[0] in ("denim_walk", "knit_walk", "button")]
import bmesh
bm = bmesh.new(); bm.from_mesh(L["walk"].data); bmesh.ops.delete(bm, geom=[q for q in bm.faces if q.material_index not in keep], context="FACES"); bm.to_mesh(L["walk"].data); bm.free()
WHERE, TURN = (O[0] - .29, 0, .74), math.radians(90 + 20); rig.matrix_world = Matrix.Translation(c2(*WHERE)) @ Matrix.Rotation(TURN, 4, "Z") @ rig.matrix_world; him = [L[k] for k in ("body", "eyes", "hair", "walk", "shoes")]
for m in bpy.data.materials:      # navy wool in a lit room is still blue
    if m.name.startswith("skin") and m.node_tree: m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .12; m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (.012, .005, .003)
# ---- the blind, pulled up to here
slat = matter("slat_w", (.62, .57, .49), .55); blind = [box("rail", (O[0], O[1] + H + .10, .115), (1.24, .05, .055), slat, 0, 0)]; y = O[1] + H + .07 - .16; R = np.random.default_rng(3)
for i in range(9): o = box(f"s{i}", (O[0], y - i * .044, .115), (1.22, .0022, .048), slat, 0, 0); o.rotation_euler.x = math.radians(30 + R.uniform(-5, 5)); blind.append(o)
low = y - 9 * .044
for i in range(7): blind.append(box(f"p{i}", (O[0], low - i * .0052, .115), (1.22, .0026, .048), slat, 0, 0))
blind.append(box("bar", (O[0], low - .046, .115), (1.225, .016, .05), slat)); blind += [box(f"cord{k}", (O[0] + k * .40, (O[1] + H + .08 + low) / 2, .09), (.0025, O[1] + H + .08 - low, .0025), slat, 0, 0) for k in (-1, 1)]; blind.append(box("pull", (O[0] - .46, O[1] + .02, .09), (.004, 1.3, .004), slat, 0, 0))
# ---- light: the ceiling is on, the street is blue and gold
lamps.light("office", dict(bulb=1.0), colour=True)
bpy.data.materials["light_ceiling"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.2
def area(name, at, to, size, power, rgb):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = rgb; o = bpy.data.objects.new(name, l); S.collection.objects.link(o); o.location = c2(*at); o.rotation_euler = (c2(*to) - c2(*at)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o
area("dusk", (O[0], O[1] + .2, -.9), (O[0], O[1], 1), (1.5, 1.6), 3, (.80, .68, .78)); area("face", tuple(face + np.array([n.x, 0, n.z]) * .02), tuple(face + np.array([n.x, 0, n.z])), (.58, .32), 5.5, (.55, .74, 1)); area("desk_lamp", (O[0] - .95, 1.95, 1.25), (O[0] - .2, 1.5, .75), (.16, .16), 15, (1, .66, .34))
for n in ("shell",):      # whatever is between the eye and the opening is not there for the eye
    o = bpy.data.objects[n]; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); M = o.matrix_world; bmesh.ops.delete(bm, geom=[q for q in bm.faces if all((M @ v.co).y > -.03 and True for v in q.verts)], context="FACES"); bm.to_mesh(o.data); bm.free()
# ---- the eye: its plate is parallel to the wall, so that any plane parallel to the wall is a rectangle of the picture
E = np.array(O) + EYE; cam = bpy.data.cameras.new("eye"); eye = bpy.data.objects.new("eye", cam); S.collection.objects.link(eye); S.camera = eye; eye.location = c2(*E); eye.rotation_euler = (Vector((0, -1, 0))).to_track_quat("-Z", "Y").to_euler(); D = -EYE[2]; w, h = 2 * W * MARGIN, 2 * H * MARGIN
cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36; cam.lens = 36 * D / w; right = eye.matrix_basis.to_3x3() @ Vector((1, 0, 0)); d = c2(*O) - c2(*E); cam.shift_x = d.dot(right) / w; cam.shift_y = -EYE[1] / w; cam.clip_start = 5; cam.clip_end = 40
def shoot(name, px, spp, clear=False):
    look.cycles(spp); S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = px, round(px * h / w), 100; S.render.film_transparent = clear; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA" if clear else "RGB"; S.view_settings.view_transform = "Standard"; S.view_settings.exposure = float(os.environ.get("EV", "0.75")); S.render.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True); print("SHOT", name)
plates = dict(him=him + near, blind=blind)
if "--look" in a: i = a.index("--look"); shoot("look", int(a[i + 1]), int(a[i + 2])); sys.exit()
for which in (a[a.index("--only") + 1].split(",") if "--only" in a else ("room", "him", "blind")):
    mine = plates.get(which); every = [o for o in S.objects if o.type == "MESH"]; was = {o: o.visible_camera for o in every}
    for o in every: o.visible_camera = (o in mine) if mine else not any(o in p for p in plates.values())
    shoot(which, 640, 96, bool(mine)); [setattr(o, "visible_camera", v) for o, v in was.items()]
