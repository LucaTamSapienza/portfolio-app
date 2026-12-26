"""Hang the backpack, let gravity and what is inside do the modelling."""

import sys, os, json, time

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import scene, pack

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
END = int(opt("end", 60))
S.frame_start, S.frame_end, S.render.fps = 1, END, 24
o, info = pack.build(float(opt("cell", pack.CELL)))
N, R, rings = info["N"], info["R"], info["rings"]
# Gravity as the pack feels it, leaning forward with Luca's back.
g = Vector((0, 0, -9.81))
g.rotate(Matrix.Rotation(math.radians(-10), 3, "X"))
S.gravity = g
for c in pack.contents():
    c.modifiers.new("hit", "COLLISION")
    c.collision.thickness_outer = 0.003
    c.collision.cloth_friction = 4
v = coords(o)
pin = o.vertex_groups.new(name="pin")
soft = o.vertex_groups.new(name="bend")
# Seams are what keeps a backpack a backpack: piping and foam hold the lines, the panels between them give way.
cut = np.array(v)
corner = [min(range(N), key=lambda j: abs(cut[rings[R // 2][j]][0] - sg * 0.138) + abs(cut[rings[R // 2][j]][1] - 0.160)) for sg in (1, -1)]
weight = np.full(len(v), 0.035)
stiff = np.full(len(v), 0.12)
for i, r in enumerate(rings):
    for j, q in enumerate(r):
        x, y, z = v[q]
        w = weight[q]
        if y < 0.012:
            w = 1.0 if abs(x) < 0.118 else 0.6
        for c in corner:  # piping between front panel and sides
            d = abs(j - c)
            if d <= 1:
                w, stiff[q] = max(w, 0.30 if d == 0 else 0.16), 0.8
        if i <= 4:
            w, stiff[q] = max(w, 0.42 - 0.07 * i), 0.9  # reinforced base
        if i >= R - 2:
            w, stiff[q] = max(w, 0.42 if i == R else 0.25), 0.9
        weight[q] = w
for q in range(len(v)):
    if v[q][2] < -pack.H + 0.001:
        weight[q], stiff[q] = max(weight[q], 0.35), 0.9
P = info["pocket"]
for i, row in enumerate(P):
    for k, q in enumerate(row):
        if i in (0, len(P) - 1) or k in (0, len(row) - 1):
            weight[q], stiff[q] = max(weight[q], 0.22), 0.7
        elif i >= len(P) - 3:
            stiff[q] = 0.7  # zip tape along the top of the pocket
            weight[q] = max(weight[q], 0.10)
for q in range(len(v)):
    pin.add([q], float(weight[q]), "REPLACE")
    soft.add([q], float(stiff[q]), "REPLACE")
m = o.modifiers.new("cloth", "CLOTH")
st, co = m.settings, m.collision_settings
st.quality, st.mass, st.air_damping = 10, 0.42, 1.0
st.tension_stiffness = st.compression_stiffness = 45
st.shear_stiffness = 22
st.bending_stiffness, st.bending_stiffness_max = 1.6, 24
st.vertex_group_bending = "bend"
st.tension_damping = st.compression_damping = st.shear_damping = 10
st.vertex_group_mass, st.pin_stiffness = "pin", 1.0
st.shrink_min = -0.022  # cut a little generous: that is where creases come from
st.use_pressure, st.uniform_pressure_force = False, 0
co.collision_quality, co.distance_min = 4, 0.003
co.use_self_collision, co.self_distance_min = True, 0.003
o.modifiers["cloth"].point_cache.frame_end = END
t = time.time()
for f in range(1, END + 1):
    S.frame_set(f)
c = coords(o, evaluated=True)
print("PACK", len(c), round(time.time() - t), "s", c.min(0).round(3), c.max(0).round(3), "moved", np.abs(c - v).max().round(3))
o.modifiers.remove(m)
o.shape_key_add(name="cut")
set_coords(o, c)
for s in [x for x in bpy.data.objects if x.name.startswith("stuff")]:
    bpy.data.objects.remove(s)
o.shape_key_clear()
set_coords(o, c)
json.dump(info, open(os.path.join(BLEND, "pack.json"), "w"))
save_blend("04_pack")
if opt("look"):
    o.data.materials.append(scene.material("n", (0.03, 0.03, 0.033), 0.5))
    s = o.modifiers.new("s", "SUBSURF")
    s.levels = s.render_levels = 1
    scene.light("day")
    bpy.data.objects["moto_ground"].location.z = -0.6
    scene.CAMS.update(
        a=((0, 1.6, 0.25), (0, 0.1, -0.2), 60),
        b=((-0.9, 1.1, 0.35), (0, 0.08, -0.2), 55),
        c=((1.4, 0.1, 0.1), (0, 0.08, -0.2), 60),
        d=((0.1, 0.8, 1.1), (0, 0.08, -0.12), 55),
    )
    scene.render(["a", "b", "c", "d"], os.path.join(PICS, "pack_sim"), px=(520, 640), engine="BLENDER_EEVEE_NEXT")
