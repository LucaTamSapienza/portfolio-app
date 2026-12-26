"""Let the clothes fall. The body moves from the fitting pose to the real one, the cloth follows and settles.
--pose ride|walk|sit|pet|hoop  --end frames  --only jeans|polo
Run the jeans first: every frame is kept, and the polo then falls over them. CPU only, no queue needed."""

import sys, os, json, time

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, scene, straps, pack, patterns, seat

which = opt("pose", "ride")
END = int(opt("end", 110))
open_blend("02_patterns")
S = bpy.context.scene
S.frame_start, S.frame_end = 1, END
S.render.fps = 24
rig, body = obj("rig"), obj("body")
sk = fk.Skeleton(rig)
info = json.load(open(os.path.join(BLEND, "patterns.json")))
start = fk.fitting_pose(sk)
seated = which in ("ride", "sit", "pet")
final = fk.outfit_pose(sk, "sit" if which == "pet" else which)
HOOP = ()
if which == "hoop":
    # One fall for the whole throw, slower than he is: the cloth of one pose is still the cloth of the one before, pulled somewhere else. Frame he gets there, frame its picture is taken.
    import shot

    SH = shot.poses(sk)
    HOOP = (
        ("aim", SH.aim, 46, 66),
        ("low", SH.low, 76, 0),
        ("free", SH.free, 86, 98),
        ("end", SH.end, 104, 122),
        ("rest", SH.rest, 140, 152),
    )
    final, END = SH.aim.pose(), 152
    S.frame_end = END

ARRIVE = 46
start.apply(1)
start.apply(4)
if seated:
    # Sit in the air first, then come down onto the seat like anybody does.
    up = final.copy()
    up.offset = final.offset + Vector((0, 0, 0.16))
    up.absolute = dict(final.absolute)
    up.apply(34)
    final.apply(ARRIVE)
else:
    final.apply(ARRIVE - 8)
if which == "pet":  # he was sitting already: then he turns to her and stays there
    final.apply(ARRIVE + 6)
    final = fk.outfit_pose(sk, "pet")
    final.apply(ARRIVE + 26)
final.apply(END) if not HOOP else None
for n_, c_, f0, f1 in HOOP:
    c_.pose().apply(f0)
    c_.pose().apply(max(f0 + 4, f1))
if which in ("ride", "sit") and opt("only") == "polo":
    # Nobody sits like a statue. He turns a little, reaches, settles: the folds find their place and the two sides stop matching.
    for f, yaw, roll, y, z in (
        (ARRIVE + 10, 5, 2, 0.02, 0.02),
        (ARRIVE + 20, -4, -2.5, -0.015, -0.012),
        (ARRIVE + 28, 1.5, 0.6, 0.004, 0.004),
    ):
        q = final.copy()
        q.local["spine_01"] = final.local["spine_01"] @ fk.rot(fk.Z, yaw) @ fk.rot(fk.Y, roll)
        for s_ in "lr" if which == "ride" else "":
            q.arm(
                s_,
                final.joint("hand_" + s_),
                Vector(((0.36 if s_ == "l" else -0.36) * (1 + (yaw * 0.04 if s_ == "l" else -yaw * 0.04)), 0.36 + y * 6, -0.86 + z * 6)),
            )
        q.apply(f)
    final.apply(ARRIVE + 36)
act = rig.animation_data.action
for fc in act.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = "BEZIER"
        k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"


def collider(o, outer=0.004, friction=8.0, damp=0.6):
    m = o.modifiers.new("hit", "COLLISION")
    c = o.collision
    c.thickness_outer, c.thickness_inner = outer, 0.02
    c.cloth_friction, c.damping = friction, damp
    c.use_culling = True


only = opt("only", "jeans")

S.frame_set(1)
# Only the part of the body the garment can touch: fewer triangles, faster nights.
import bmesh

names = deform_bones(rig)
dom, _ = patterns.dominant(body, names)
full = body
near = (
    ["pelvis", "spine_01", "spine_02", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r"]
    if only == "jeans"
    else [
        "pelvis",
        "spine_01",
        "spine_02",
        "spine_03",
        "clavicle_l",
        "clavicle_r",
        "upperarm_l",
        "upperarm_r",
        "lowerarm_l",
        "lowerarm_r",
        "hand_l",
        "hand_r",
        "neck_01",
        "thigh_l",
        "thigh_r",
    ]
)
hit = body.copy()
hit.data = body.data.copy()
hit.name = "body_hit"
S.collection.objects.link(hit)
bm = bmesh.new()
bm.from_mesh(hit.data)
bm.verts.ensure_lookup_table()
# What he sits on is hidden between him and the stone: cloth caught there would shake for ever, so only the stone stays.
low = np.zeros(len(dom), bool)
if which in ("sit", "pet"):
    S.frame_set(END)
    w_ = weights_array(body, names)
    low = skin(coords(body), w_ / np.maximum(w_.sum(1, keepdims=True), 1e-9), bone_matrices(rig, names))
    low = (low[:, 2] < seat.WALL + 0.016) & (low[:, 1] > seat.STONE[0] - 0.01)
    S.frame_set(1)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if dom[v.index] not in near or low[v.index]], context="VERTS")
bm.to_mesh(hit.data)
bm.free()
cs = hit.modifiers.new("volume", "CORRECTIVE_SMOOTH")
cs.factor, cs.iterations, cs.use_only_smooth = 0.5, 12, True
collider(hit)
for s in "lr":
    collider(obj("shoe_" + s), 0.003)
if which == "ride":  # the saddle holds up the trousers, and the hem of the polo
    parts = scene.mannequin()
    for p in parts:
        if p.name.startswith(("moto_seat", "moto_floor")):
            collider(p, 0.003, 12)
if which in ("sit", "pet"):
    collider(
        scene.box("wall", (-1.2, seat.STONE[0], 0), (1.2, seat.STONE[1], seat.WALL), scene.material("m_wall", (0.5, 0.5, 0.5)), 0.012),
        0.003,
        14,
    )
# The backpack goes on last: its back panel and the straps come down on the polo and press it.
if not opt("nopack") and only == "polo" and which not in ("sit", "pet", "hoop"):
    names = deform_bones(rig)
    S.frame_set(END)
    w = weights_array(body, names)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    posed = skin(coords(body), w, bone_matrices(rig, names))
    dom, _ = patterns.dominant(body, names)
    tree = straps.torso_tree(posed, [tuple(p.vertices) for p in body.data.polygons], dom)
    PM = pack.matrix(which)
    paths = straps.both(tree, PM)
    np.save(os.path.join(BLEND, f"straps_{which}.npy"), paths, allow_pickle=True)
    ON, OFF = 50, 72
    for s in "lr":
        P, N, _ = straps.cut(paths[s], 0.03, paths[s]["l"][-1] - 0.02, 70)
        wd = np.interp(np.arange(70), [0, 6, 40, 48, 69], [0.05, 0.064, 0.062, 0.026, 0.026])
        v, f, _ = straps.ribbon(tree, P, N, wd, 0.012, 0.0095)
        o = new_mesh("straps_proxy_" + s, v, f)
        o.shape_key_add(name="on")
        k = o.shape_key_add(name="off")
        M = len(v) // 70
        set_coords(o, v + np.repeat(N, M, 0) * 0.075, "off")
        k.value = 1
        for fr, val in ((ON, 1), (OFF, 0)):
            k.value = val
            k.keyframe_insert("value", frame=fr)
        collider(o, 0.002, 14)
    bpy.ops.mesh.primitive_grid_add(size=1, x_subdivisions=14, y_subdivisions=18)
    o = bpy.context.object
    o.name = "backpack_proxy"
    g = coords(o)
    x, z = g[:, 0] * 0.26, (g[:, 1] - 0.5) * 0.40 - 0.015
    loc = np.c_[x, -0.010 + 3.0 * (np.abs(x) ** 2.4), z]
    m4 = np.array(PM)
    back = loc @ m4[:3, :3].T + m4[:3, 3]
    # Never closer to the skin than two layers of cloth, or the knit is squeezed through the back.
    for i, q in enumerate(back):
        co, no, _, d = tree.find_nearest(Vector(q))
        h = (Vector(q) - co).dot(no)
        if h < 0.016:
            back[i, 1] += (0.016 - h) / max(no.y, 0.5)
    set_coords(o, back)
    o.shape_key_add(name="on")
    k = o.shape_key_add(name="off")
    set_coords(o, back + [0, 0.09, 0.03], "off")
    for fr, val in ((ON, 1), (OFF, 0)):
        k.value = val
        k.keyframe_insert("value", frame=fr)
    sol = o.modifiers.new("t", "SOLIDIFY")
    sol.thickness, sol.offset = 0.02, 1 if o.data.polygons[0].normal.y > 0 else -1
    collider(o, 0.002, 14)

CLOTH = {
    # light heavy cotton: holds its folds, does not stretch
    "jeans": dict(mass=0.45, tension=40, compression=40, shear=22, bend=11, damp=8, air=1.2),
    # fine merino knit: soft, a bit elastic, hugs the shoulders
    # It gives when pulled but does not shrink when pushed: that is what turns spare length into folds.
    "polo": dict(
        mass=0.26,
        tension=float(opt("tension", 26)),
        compression=float(opt("compression", 34)),
        shear=float(opt("shear", 5)),
        bend=float(opt("bend", 1.8)),
        damp=float(opt("damp", 2)),
        air=1.0,
    ),
}
if only == "jeans":
    bpy.data.objects.remove(obj("polo"))
else:
    under = obj("jeans")
    under.shape_key_clear()
    frames = np.load(os.path.join(TMP, f"frames_{'sit' if which == 'pet' else which}_jeans.npy"), mmap_mode="r")
    # Keep the seat and the thighs: the polo never reaches the hem.
    keep_z = frames[0][:, 2] > (0.50 if which in ("sit", "pet") else 0.70)  # lying flat, half a thigh is under the shirt
    bm = bmesh.new()
    bm.from_mesh(under.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep_z[v.index]], context="VERTS")
    bm.to_mesh(under.data)
    bm.free()
    for s in "lr":
        bpy.data.objects.remove(obj("shoe_" + s))
    set_coords(under, frames[0][keep_z])
    collider(under, 0.003, 6)
for name, k in CLOTH.items():
    if only != name:
        continue
    o = obj(name)
    n = len(o.data.vertices)
    m = o.modifiers.new("cloth", "CLOTH")
    st, co = m.settings, m.collision_settings
    st.quality = int(opt("quality", 7))
    st.mass = k["mass"]
    st.air_damping = k["air"]
    st.tension_stiffness, st.compression_stiffness, st.shear_stiffness, st.bending_stiffness = (
        k["tension"],
        k["compression"],
        k["shear"],
        k["bend"],
    )
    st.tension_damping = st.compression_damping = k["damp"]
    st.shear_damping = k["damp"]
    st.bending_damping = 0.6
    co.collision_quality = 3
    co.distance_min = 0.004
    co.use_self_collision = True
    co.self_distance_min = 0.0025
    co.self_friction = 5
    # Waistbands and cuffs are held by the body, not by magic: pin softly, let the rest go.
    pin = o.vertex_groups.new(name="pin")
    if name == "jeans":
        for r, w in ((0, 1.0), (1, 0.9), (2, 0.7), (3, 0.35)):
            pin.add(info["jeans"]["top"][r], w, "REPLACE")
    else:
        pin.add(info["polo"]["neck"], 0.9, "REPLACE")
        for r, w in (
            () if not opt("hem") else ((0, 0.5), (1, 0.4), (2, 0.2))
        ):  # the hem is held by the pockets under it: the back piles up above it
            pin.add(info["polo"]["rings"][r], w * float(opt("hem", 0)), "REPLACE")
        for s in "lr":
            pin.add(info["polo"]["sleeves"][s][-2], 0.6, "REPLACE")
    st.vertex_group_mass = "pin"
    if name == "polo" and which == "hoop":
        # the band at the hem is elastic: it holds on to the hips, and when an arm goes up it climbs on that side
        band = o.vertex_groups.new(name="band")
        for r in range(7):
            band.add(info["polo"]["rings"][r], 1.0 if r < 5 else 0.5, "REPLACE")
        st.vertex_group_shrink, st.shrink_min, st.shrink_max = "band", 0, float(opt("band", 0.16))
    st.pin_stiffness = 1.0
    # Pinned vertices must travel with the body: skin the garment, the cloth starts from there.
    names = deform_bones(rig)
    w = weights_array(body, names)
    from mathutils.kdtree import KDTree

    bp = coords(body, evaluated=False)
    mats = bone_matrices(rig, names)
    S.frame_set(1)
    mats = bone_matrices(rig, names)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    posed = skin(coords(body), w, mats)
    kd = KDTree(len(posed))
    for i, p in enumerate(posed):
        kd.insert(p, i)
    kd.balance()
    gp = coords(o)
    gw = np.zeros((n, len(names)))
    for i, p in enumerate(gp):
        for c, j, d in kd.find_n(p, 6):
            gw[i] += w[j] / (d + 0.004)
    gw /= gw.sum(1, keepdims=True)
    write_weights(o, names, gw)
    # The garment was cut on the fitting pose: bring it back to rest so that the rig puts it right there.
    kept = weights_array(o, names)
    back = skin(coords(o), kept, mats, inverse=True)
    set_coords(o, back)
    set_coords(o, back, "start")
    st.rest_shape_key = o.data.shape_keys.key_blocks["cut"]
    a = o.modifiers.new("rig", "ARMATURE")
    a.object = rig
    activate(o)
    bpy.ops.object.modifier_move_to_index(modifier="rig", index=0)
    o.modifiers["cloth"].point_cache.frame_start, o.modifiers["cloth"].point_cache.frame_end = 1, END

t = time.time()
kept_frames = []
for f in range(1, END + 1):
    if only == "polo":
        set_coords(under, frames[min(f, len(frames)) - 1][keep_z])
    S.frame_set(f)
    if only == "jeans":
        kept_frames.append(coords(obj("jeans"), evaluated=True).astype(np.float32))
    for n_, _, _, f1 in HOOP:
        if f == f1:
            np.save(os.path.join(BLEND, f"sim_hoop_{n_}_{only}.npy"), coords(obj(only), evaluated=True))
            import draft

            draft.sheet(obj(only), os.path.join(PICS, f"sim_hoop_{n_}_{only}.png"), extra=[obj("jeans")] if only == "polo" else [])
    if f % int(opt("every", 20)) == 0:
        dg = bpy.context.evaluated_depsgraph_get()
        r = []
        for n in (only,):
            if True:
                c = coords(obj(n), evaluated=True)
                r.append((n, np.round(c.min(0), 2).tolist(), np.round(c.max(0), 2).tolist()))
        hem = c[info["polo"]["rings"][0]] if only == "polo" else c[info["jeans"]["top"][0]]
        print(
            "FRAME",
            f,
            round(time.time() - t),
            "s",
            "hem back",
            hem[hem[:, 1].argmax()].round(3).tolist(),
            "under it",
            coords(under)[np.abs(coords(under)[:, 0]) < 0.05][:, 1].max().round(3) if only == "polo" else "",
            r,
            flush=True,
        )
if opt("dry"):
    sys.exit()
if kept_frames:
    np.save(os.path.join(TMP, f"frames_{which}_jeans.npy"), np.array(kept_frames))
np.save(os.path.join(BLEND, f"sim_{which}_{only}.npy"), coords(obj(only), evaluated=True))
print("DONE", only, which, round(time.time() - t), "s")
import draft

draft.sheet(
    obj(only),
    os.path.join(PICS, opt("out", f"sim_{which}_{only}") + ".png"),
    extra=[o for o in (bpy.data.objects.get("jeans"),) if o and only == "polo"],
    views=draft.SEAT if which in ("sit", "pet") else None,
)
