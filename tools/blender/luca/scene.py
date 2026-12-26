"""The judging bench: a box scooter at the agreed measures, the game camera, two lights of the day."""

from common import *


def material(name, color, rough=0.6, metal=0.0, **kw):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def box(name, lo, hi, mat, bevel=0.03, rot_x=0):
    lo, hi = Vector(lo), Vector(hi)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(lo + hi) / 2, rotation=(math.radians(rot_x), 0, 0))
    o = bpy.context.object
    o.name = "moto_" + name
    o.scale = hi - lo
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 4
    shade_smooth(o)
    o.data.materials.append(mat)
    return o


def tube(name, a, b, r, mat, seg=24):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b - a).length, location=(a + b) / 2, vertices=seg)
    o = bpy.context.object
    o.name = "moto_" + name
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    shade_smooth(o)
    o.data.materials.append(mat)
    return o


def mannequin():
    """Boxes at the shared measures: enough to judge the pose and the silhouette, nothing more."""
    paint = material("m_paint", (0.05, 0.055, 0.06), 0.25, 0.3)
    dark = material("m_dark", (0.02, 0.02, 0.02), 0.55)
    seat = material("m_seat", (0.018, 0.018, 0.02), 0.5)
    red = material("m_red", (0.4, 0.01, 0.01), 0.2)
    parts = []
    parts.append(box("seat", (-0.135, -0.02, 0.70), (0.135, 0.66, 0.79), seat, 0.045))
    parts.append(box("tail", (-0.13, 0.05, 0.46), (0.13, 0.80, 0.72), paint, 0.06))
    parts.append(box("floor", (-0.17, -0.42, 0.24), (0.17, 0.12, 0.30), dark, 0.02))
    parts.append(box("shield", (-0.21, -0.52, 0.30), (0.21, -0.42, 0.92), paint, 0.045, rot_x=-12))
    parts.append(box("light", (-0.09, 0.79, 0.58), (0.09, 0.83, 0.68), red, 0.012))
    parts.append(box("plate", (-0.09, 0.90, 0.40), (0.09, 0.905, 0.58), material("m_plate", (0.5, 0.5, 0.5)), 0.002, rot_x=15))
    for y, r in ((-0.667, 0.283), (0.667, 0.300)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=r - 0.045, minor_radius=0.045, location=(0, y, r), rotation=(0, math.pi / 2, 0), major_segments=64
        )
        o = bpy.context.object
        o.name = "moto_wheel"
        o.data.materials.append(dark)
        shade_smooth(o)
        parts.append(o)
    for s, sg in (("l", 1), ("r", -1)):
        parts.append(tube("grip_" + s, GRIP[s] - Vector((sg * 0.06, 0, 0)), GRIP[s] + Vector((sg * 0.06, 0, 0)), 0.0165, dark))
        parts.append(
            tube(
                "lever_" + s,
                GRIP[s] + Vector((-sg * 0.06, -0.066, -0.010)),
                GRIP[s] + Vector((sg * 0.09, -0.066, -0.022)),
                0.006,
                material("m_metal", (0.5, 0.5, 0.5), 0.3, 1),
            )
        )
        parts.append(tube("bar_" + s, (sg * 0.05, -0.26, 1.02), GRIP[s] - Vector((sg * 0.05, 0, 0)), 0.03, dark))
        parts.append(tube("mirror_" + s, (sg * 0.17, -0.24, 1.05), (sg * 0.27, -0.27, 1.24), 0.005, dark))
        parts.append(box("glass_" + s, (sg * 0.30 - 0.06, -0.29, 1.21), (sg * 0.30 + 0.06, -0.26, 1.31), dark, 0.03))
    return parts


CAMS = {
    # location, look-at, lens
    "game": ((0.0, 3.55, 1.62), (0, 0.1, 0.98), 35),
    "near": ((0.55, 2.35, 1.72), (0, 0.2, 1.15), 50),
    "q3": ((-1.9, 2.5, 1.55), (0, 0.0, 0.92), 42),
    "q3l": ((2.0, 2.2, 1.45), (0, 0.0, 0.92), 42),
    "side": ((-3.6, 0.1, 1.15), (0, 0.0, 0.92), 45),
    "front": ((1.4, -3.1, 1.45), (0, 0.0, 0.95), 45),
    "back": ((0, 4, 1.0), (0, 0, 0.92), 50),
    "fronts": ((0.9, -4, 1.1), (0, 0, 0.92), 50),
    "hand": ((0.75, 0.35, 1.45), (0.29, -0.2, 1.04), 60),
    "hand2": ((0.30, -0.62, 1.25), (0.30, -0.2, 1.06), 60),
    "hand3": ((0.62, -0.25, 1.08), (0.30, -0.2, 1.06), 50),
    "head": ((-0.35, 1.35, 1.66), (0, 0.1, 1.55), 60),
    "face": ((0.45, -1.1, 1.62), (0, 0.1, 1.55), 60),
    "foot": ((-0.9, 0.75, 0.75), (-0.1, -0.1, 0.42), 45),
    "pack": ((0.42, 1.55, 1.75), (0, 0.3, 1.2), 50),
}


def camera(name):
    loc, look, lens = CAMS[name]
    s = bpy.context.scene
    c = bpy.data.objects.get("cam")
    if not c:
        c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        s.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens
    s.camera = c


def light(kind="dawn"):
    """dawn: low warm sun from ahead, raking. dusk: soft blue sky. day: high sun, like the reference photo."""
    s = bpy.context.scene
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = False
    el, az, e, col, sky_k, ex = {
        "dawn": (9, 158, 5.0, (1, 0.72, 0.46), 0.34, 0.0),
        "dusk": (12, 40, 0.0, (1, 0.8, 0.6), 0.50, 0.3),
        "day": (52, 28, 4.2, (1, 0.95, 0.88), 0.16, 0.0),
    }[kind]
    sky.sun_elevation = math.radians(max(el, 4))
    sky.sun_rotation = math.radians(az)
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = sky_k
    if e:
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.color, sun.data.angle = e, col, 0.01
        a, b = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)))  # az 0 = behind the rider, 180 = ahead
        sun.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        s.collection.objects.link(sun)
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = ex
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.name = "moto_ground"
    bpy.context.object.data.materials.append(material("m_ground", (0.16, 0.155, 0.15), 0.8))


def render(cams, out, px=(480, 640), samples=32, engine="CYCLES"):
    s = bpy.context.scene
    if engine == "CYCLES":
        gpu()
        s.cycles.samples = samples
        s.cycles.use_denoising = True
        s.cycles.max_bounces = 6
    else:
        s.render.engine = engine
    s.render.resolution_x, s.render.resolution_y = px
    files = []
    for c in cams:
        camera(c)
        f = f"{out}.{c}.png"
        s.render.filepath = f
        bpy.ops.render.render(write_still=True)
        files.append(f)
    subprocess.run(["/opt/homebrew/bin/magick", *files, "+append", out + ".png"], check=True)
    for f in files:
        os.remove(f)
    print("PICTURE", out + ".png")
