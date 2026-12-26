"""Eyes, whiskers, brows, ear tufts, collar and bell, then the materials. Everything follows the skeleton.

blender -b -P dress.py -- <uv.blend> <skin.npz> <coat.npz> <coat dir> <out.blend>
"""

import bpy, sys, math, numpy as np
from os.path import join, abspath
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

SRC, SKIN, COAT_NPZ, COAT, OUT = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.open_mainfile(filepath=SRC)
S = bpy.context.scene
arm, body = bpy.data.objects["lulu"], bpy.data.objects["body"]
d = np.load(SKIN)
LM = dict(zip([str(x) for x in d["names"]], d["landmarks"]))
eye, R = d["eye"], float(d["eye_r"])
tree = BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons])
rng = np.random.default_rng(11)


def add(name, v, f, bone, uv=None, smooth=True):
    """A mesh hanging from one bone (or one bone per vertex)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], [tuple(p) for p in f])
    if smooth:
        me.shade_smooth()
    if uv is not None:
        l = me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            for li, vi in zip(p.loop_indices, p.vertices):
                l.data[li].uv = uv[vi]
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    names = [bone] * len(v) if isinstance(bone, str) else bone
    for b in sorted(set(names)):
        g = o.vertex_groups.new(name=b)
        g.add([i for i, x in enumerate(names) if x == b], 1.0, "REPLACE")
    o.parent = arm
    o.modifiers.new("skin", "ARMATURE").object = arm
    return o


def material(name, color, rough, metal=0.0, alpha=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*color, 1)
    return m


# ---- eyes: a ball whose UV are polar around the gaze (u angle, v 0 at the pupil centre), and a clear cornea
def ball(rings, seg, fn):
    v, f, uv = [], [], []
    for i in range(rings + 1):
        for j in range(seg + 1):
            a, t = 2 * math.pi * j / seg, i / rings
            p, w = fn(t)
            v.append((p * math.cos(a), p * math.sin(a), w))
            uv.append((0.5 + 0.5 * t * math.cos(a), 0.5 + 0.5 * t * math.sin(a)))
    for i in range(rings):
        for j in range(seg):
            a, b = i * (seg + 1) + j, (i + 1) * (seg + 1) + j
            f.append((a, b, b + 1, a + 1))
    return np.array(v), f, uv


IRIS = 0.80  # radius of the iris over the radius of the ball: cats show almost no white
REACH = math.radians(100)


def globe(t):
    a = t * REACH
    r, w = math.sin(a), math.cos(a)
    if r < IRIS and a < math.pi / 2:  # the iris is a shallow dish behind the cornea
        w = math.sqrt(1 - IRIS**2) + 0.10 * (1 - (r / IRIS) ** 2) - 0.02
    return r * R, w * R


def cornea(t):
    a = t * math.radians(62)
    k = max(0.0, 1 - (math.sin(a) / (IRIS + 0.04)) ** 2)
    e = 1.004 + 0.085 * k**1.2
    return math.sin(a) * R * e, math.cos(a) * R * e


for sx, q in ((1, "l"), (-1, "r")):
    m = np.array([sx, 1, 1])
    c = eye * m
    look = np.array(d[f"lids_{q}"][2])
    look = look * [0.72, 1, 0.5]
    look /= np.linalg.norm(look)  # the gaze is straighter than the socket
    up = np.array([0, 0, 1.0])
    xv = np.cross(up, look)
    xv /= np.linalg.norm(xv)
    up = np.cross(look, xv)
    M = np.stack([xv, up, look], 1)
    v, f, uv = ball(14, 28, globe)
    o = add(f"eyeball_{q}", v @ M.T + c, f, f"eye_{q}", uv)
    v, f, uv = ball(8, 28, cornea)
    o2 = add(f"cornea_{q}", v @ M.T + c, f, f"eye_{q}", uv)

# ---- fine hairs as thin three sided tubes
hv, hf, hb, hc = [], [], [], []


def hair(root, way, length, r0, bend, bone, seg=6, tone=1.0, sides=3):
    root, way, bend = np.array(root, float), np.array(way, float), np.array(bend, float)
    way /= np.linalg.norm(way)
    base = len(hv)
    side = np.cross(way, [0.3, 0.2, 1])
    side /= np.linalg.norm(side)
    oth = np.cross(way, side)
    for i in range(seg + 1):
        t = i / seg
        p = root + way * length * t + bend * length * t * t
        r = r0 * (1 - t) ** 0.75 + 0.00002
        for k in range(sides):
            a = 2 * math.pi * k / sides
            hv.append(p + (side * math.cos(a) + oth * math.sin(a)) * r)
            hb.append(bone)
            hc.append((tone, t))
    for i in range(seg):
        for k in range(sides):
            a, b = base + i * sides + k, base + i * sides + (k + 1) % sides
            hf.append((a, b, b + sides, a + sides))


def skin_at(p, u):
    hit = tree.ray_cast(Vector(p), Vector(u).normalized(), 0.2)
    return (np.array(hit[0]), np.array(hit[1])) if hit[0] else (None, None)


nb = LM["nose_b"]
for sx in (1, -1):
    # four rows on the muzzle, the longest behind
    for row in range(4):
        for col in range(5 if row in (1, 2) else 3):
            z = nb[2] + 0.0035 - row * 0.0032 + rng.normal(0, 0.0004)
            y = nb[1] + 0.0070 + col * 0.0036 + rng.normal(0, 0.0004)
            p, n = skin_at((sx * 0.08, y, z), (-sx, 0, 0))
            if p is None or abs(p[0]) < 0.004:
                continue
            L = (0.030 + 0.012 * col + rng.uniform(-0.006, 0.006)) * (0.9 if row in (0, 3) else 1.1)
            way = np.array([sx * 1.0, 0.25 + 0.10 * col, 0.16 - 0.17 * row]) + rng.normal(0, 0.05, 3)
            hair(p - n * 0.0006, way, L, 0.00016, [0, 0.22, -0.20 + rng.normal(0, 0.05)], "head", 7)
    # brows and cheek
    for k in range(5):
        p, n = skin_at((sx * (0.0145 + 0.0022 * k), -0.35, LM["eye_top"][2] + 0.0075 + 0.0008 * k), (0, 1, 0))
        if p is not None:
            hair(p, [sx * (0.25 + 0.16 * k), -0.35, 0.9], 0.024 + rng.uniform(-0.006, 0.007), 0.00014, [sx * 0.25, 0.35, 0.05], "head", 5)
    # tufts that spill out of the inner edge of the ear
    m = np.array([sx, 1, 1])
    a, t, b = LM["ear_in"] * m, LM["ear_tip"] * m, LM["ear_out"] * m
    for k in range(46):
        s = rng.uniform(0.02, 0.62) ** 1.2
        e = a + (t - a) * s + np.array([sx * 0.0025, 0.0005, -0.0008])
        way = (b - a) * rng.uniform(0.5, 1.0) + (t - a) * rng.uniform(0.15, 0.55) + np.array([0, -0.010, 0]) + rng.normal(0, 0.006, 3)
        hair(
            e + rng.normal(0, 0.0006, 3),
            way,
            rng.uniform(0.007, 0.015) * (1 - 0.5 * s),
            0.00008,
            [0, -0.05, 0.10],
            f"ear_01_{'l' if sx > 0 else 'r'}",
            3,
            rng.uniform(0.75, 1.0),
        )
hairs = add("whiskers", hv, hf, hb, hc)

# ---- collar: a flat dark strap that follows the neck under the fur, with a small silver bell
O, Nn = np.array([0, -0.176, 0.236]), np.array([0, -0.80, 0.60])
Nn /= np.linalg.norm(Nn)
ex, ey = np.array([1.0, 0, 0]), np.cross(Nn, [1.0, 0, 0])
if ey[2] > 0:
    ey = -ey  # angle 0 to the left, 90 degrees at the throat
seg, ring = 64, []
for j in range(seg):
    a = 2 * math.pi * j / seg
    u = ex * math.cos(a) + ey * math.sin(a)
    hit = tree.ray_cast(Vector(O), Vector(u), 0.12)
    ring.append(np.linalg.norm(np.array(hit[0]) - O))
ring = np.array(ring)
F = np.fft.rfft(ring)
F[6:] = 0
ring = np.fft.irfft(F, seg)
v, f, uv, wb = [], [], [], []
wide, thick, lift = 0.0045, 0.0013, -0.0022
prof = [(-wide, 0), (-wide, thick), (-wide * 0.8, thick * 1.35), (wide * 0.8, thick * 1.35), (wide, thick), (wide, 0)]
for j in range(seg + 1):
    a = 2 * math.pi * j / seg
    u = ex * math.cos(a) + ey * math.sin(a)
    for k, (w, h) in enumerate(prof):
        v.append(O + u * (ring[j % seg] + lift + 0.0040 * max(0.0, math.sin(a)) ** 2 + h) + Nn * w)
        uv.append((j / seg * 12, k / 5))
for j in range(seg):
    for k in range(len(prof) - 1):
        a, b = j * 6 + k, (j + 1) * 6 + k
        f.append((a, a + 1, b + 1, b))
collar = add("collar", v, f, "neck_02", uv)
# the strap moves with the skin under it, or it cuts the nape when she sits
W_ = d["weights"]
names_ = [str(x) for x in d["bones"]]
near_ring = [int(np.argmin(np.linalg.norm(d["v"] - v[j * 6], axis=1))) for j in range(seg)]
CORE = ("chest", "neck_01", "neck_02", "head")
wr = np.array([W_[i] for i in near_ring]) * np.array([n_ in CORE for n_ in names_]) + 1e-6 * np.array([n_ == "neck_01" for n_ in names_])
wr /= wr.sum(1)[:, None]
wr = (wr + wr[(seg // 2 - np.arange(seg)) % seg]) / 2  # the same on both sides
Fw = np.fft.rfft(wr, axis=0)
Fw[4:] = 0
wr = np.clip(np.fft.irfft(Fw, seg, axis=0), 0, None)
# at the throat it hangs from one bone, the same that carries the bell
hang = np.clip(np.sin(2 * np.pi * np.arange(seg) / seg) * 1.6 - 0.5, 0, 1)[:, None]
wr = wr * (1 - hang) + hang * np.array([n_ == "neck_01" for n_ in names_])
wr /= wr.sum(1)[:, None]
collar.vertex_groups.clear()
for b_ in np.where(wr.max(0) > 0.01)[0]:
    g = collar.vertex_groups.new(name=names_[b_])
    for j in range(seg + 1):
        g.add([j * 6 + k for k in range(6)], float(wr[j % seg, b_]), "REPLACE")

front = O + ey * (ring[seg // 4] + lift + 0.0040 + thick)
bc = front + ey * 0.0015 + np.array([0, -0.0030, -0.0125])  # centre of the bell
r = 0.0072
v, f = [], []


def lathe(rows, centre, seg=20):
    base = len(v)
    for rad, h in rows:
        for j in range(seg):
            a = 2 * math.pi * j / seg
            v.append(centre + np.array([rad * math.cos(a), rad * math.sin(a), h]))
    for i in range(len(rows) - 1):
        for j in range(seg):
            a, b = base + i * seg + j, base + i * seg + (j + 1) % seg
            f.append((a, b, b + seg, a + seg))


prof = [(r * math.sin(math.radians(t)), -r * math.cos(math.radians(t))) for t in np.linspace(2, 84, 9)]
prof += [(r * 1.07, -r * 0.05), (r * 1.09, 0.0), (r * 1.07, r * 0.05)] + [
    (r * math.sin(math.radians(t)), -r * math.cos(math.radians(t))) for t in np.linspace(96, 172, 8)
]
lathe(prof, bc)
# the little ring it hangs from
base = len(v)
a0 = bc + np.array([0, 0, r + 0.0022])
for i in range(16):
    a = 2 * math.pi * i / 16
    c = a0 + np.array([0, 0.0030 * math.cos(a), 0.0030 * math.sin(a)])
    for j in range(6):
        b = 2 * math.pi * j / 6
        v.append(c + 0.00055 * (np.array([0, math.cos(a), math.sin(a)]) * math.cos(b) + np.array([1.0, 0, 0]) * math.sin(b)))
for i in range(16):
    for j in range(6):
        a, b = base + i * 6 + j, base + i * 6 + (j + 1) % 6
        c, e = base + (i + 1) % 16 * 6 + j, base + (i + 1) % 16 * 6 + (j + 1) % 6
        f.append((a, b, e, c))
bell = add("bell_silver", v, f, "bell")
# the bone of the bell starts at the ring, so that it swings
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
e = arm.data.edit_bones["bell"]
e.head = a0 + np.array([0, 0, 0.0025])
e.tail = e.head + Vector((0, 0, -0.018))
e.roll = 0
e.parent = arm.data.edit_bones["neck_01"]
bpy.ops.object.mode_set(mode="OBJECT")
for o in (collar, bell, hairs, *[bpy.data.objects[f"{k}_{q}"] for k in ("eyeball", "cornea") for q in "lr"]):
    me = o.data
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")

# ---- the coat travels with the vertices: where the hair points (later the tangent) and how long it is
coat = np.load(COAT_NPZ)
at = body.data.attributes.new("_comb", "FLOAT_VECTOR", "POINT")
at.data.foreach_set("vector", coat["comb"].astype(np.float32).ravel())
P = np.array([v.co for v in body.data.vertices])
L = coat["length"].copy()
press = np.abs((P - O) @ Nn) / 0.005  # the strap flattens the fur it sits on
near_ = np.linalg.norm(P - O, axis=1) < 0.09
L = np.where(near_, L * np.clip(0.18 + 0.82 * (press - 0.7) / 1.3, 0.18, 1), L)
c = body.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
c.data.foreach_set("color", np.c_[L / 26.0, coat["bare"], np.zeros(len(L)), np.ones(len(L))].astype(np.float32).ravel())

# ---- materials
fur = material("fur", (0.2, 0.17, 0.13), 0.85)
t = fur.node_tree
im = t.nodes.new("ShaderNodeTexImage")
im.image = bpy.data.images.load(abspath(join(COAT, "coat_tip.png")))
t.links.new(im.outputs["Color"], t.nodes["Principled BSDF"].inputs["Base Color"])
t.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.15
body.data.materials.clear()
body.data.materials.append(fur)
iris = material("eye", (0.3, 0.4, 0.2), 0.35)
import os

if os.path.exists(join(COAT, "iris.png")):
    t = iris.node_tree
    im = t.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(abspath(join(COAT, "iris.png")))
    t.links.new(im.outputs["Color"], t.nodes["Principled BSDF"].inputs["Base Color"])
clear = material("cornea", (1, 1, 1), 0.02)
b = clear.node_tree.nodes["Principled BSDF"]
b.inputs["Alpha"].default_value = 0.08
b.inputs["IOR"].default_value = 1.376
clear.surface_render_method = "BLENDED"
for q in "lr":
    bpy.data.objects[f"eyeball_{q}"].data.materials.append(iris)
    bpy.data.objects[f"cornea_{q}"].data.materials.append(clear)
hairs.data.materials.append(material("whisker", (0.80, 0.78, 0.74), 0.35))
collar.data.materials.append(material("collar", (0.022, 0.021, 0.024), 0.62))
bell.data.materials.append(material("bell", (0.80, 0.79, 0.77), 0.22, 1.0))
print("DRESS", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in S.objects if o.type == "MESH"})
bpy.ops.wm.save_as_mainfile(filepath=OUT)
