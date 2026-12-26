"""Put Luca together on one skeleton: skin, hair, helmet, shoes and both outfits, all brought back to the rest pose.
Writes 08_luca.blend and 08_pack.blend; textures come from maps.py."""

import sys, os, json

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import helmet as hm, pack
from parts import append, image, material, dress, clean, thin, on_rig

outfits = (opt("outfits") or "ride,walk").split(",")


bpy.ops.wm.read_factory_settings(use_empty=True)
plain = dict(
    strap=material("strap", (0.021, 0.021, 0.023), rough=0.78, uv="metric"),
    strap_pad=material("strap_pad", (0.024, 0.024, 0.026), rough=0.72, uv="metric"),
    plastic=material("plastic", (0.024, 0.024, 0.025), rough=0.42, uv="metric"),
    zip=material("zip", (0.045, 0.045, 0.047), rough=0.36, metal=0.5, uv="metric"),
    button=material("button", (0.035, 0.037, 0.050), rough=0.35, uv="metric"),
    reflective=material("reflective", (0.17, 0.175, 0.18), rough=0.55, uv="metric"),
    helmet_rubber=material("helmet_rubber", (0.022, 0.022, 0.022), rough=0.62, uv="metric"),
    liner=material("liner", (0.026, 0.026, 0.028), rough=0.95, uv="metric"),
    lining=material("lining", (0.030, 0.030, 0.033), rough=0.85, uv="UVMap"),
)
plain["helmet_shell"] = material("helmet_shell", alb="helmet_albedo", orm="helmet_orm", uv="metric")
v = plain["visor"] = material("visor", (0.80, 0.84, 0.86), rough=0.06, uv="metric", both=True)
v.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.16
v.surface_render_method = "BLENDED"

if opt("what", "luca") == "pack":
    P = append("05_pack_low", ["pack_low", "pack_parts", "pack_lining"])
    plain["backpack_fabric"] = material("backpack_fabric", alb="pack_albedo", nrm="pack_normal", orm="pack_orm", both=True)
    for n, o in P.items():
        dress(o, plain)
    clean(P["pack_low"], ["atlas", "metric"])
    clean(P["pack_parts"], ["metric"], True)
    thin(P["pack_low"], 5600)
    thin(P["pack_parts"], 5600)
    thin(P["pack_lining"], 1000)
    P["pack_low"].name, P["pack_parts"].name, P["pack_lining"].name = "backpack", "backpack_parts", "backpack_lining"
    rim = coords(P["pack_parts"])
    e = bpy.data.objects.new("socket_lulu", None)
    e.empty_display_size = 0.05
    e.location = (0, 0.088, -0.006)
    e.rotation_euler.z = math.pi  # +Z of the socket looks back, at whoever is playing
    bpy.context.scene.collection.objects.link(e)
    save_blend("08_pack")
    sys.exit()

first = append("06_" + outfits[0], ["rig"])
rig = first["rig"]
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
rig.animation_data_clear()
B = append("05_body", ["body", "eyes", "hair", "hair_nape"])
skin_m = dict(
    skin=material("skin", alb="skin_albedo", orm="skin_orm"),
    eye=material("eye", alb="eye_albedo", rough=0.12, uv="UVMap"),
    hair=material("hair", alb="strands", rough=0.48, uv="UVMap", alpha=True, both=True),
)
skin_m["hair"].surface_render_method = "DITHERED"
for n, o in B.items():
    dress(o, skin_m)
    if n == "body":
        thin(o, 7600)
    if n == "eyes":
        thin(o, 500)
    clean(o, ["atlas"] if n == "body" else ["UVMap"])
    on_rig(o, rig)
for o in [o for o in bpy.data.objects if o.type == "ARMATURE" and o is not rig]:
    bpy.data.objects.remove(o)  # came along with the body
sneaker = material("sneaker", alb="sneaker_albedo", nrm="sneaker_normal", orm="sneaker_orm", uv="UVMap", both=True)
S_ = append("05_shoe", ["shoe_low"])["shoe_low"]
thin(S_, 2600)
sh = []
for s, sg in (("l", 1), ("r", -1)):
    o = S_ if s == "l" else S_.copy()
    if s == "r":
        o.data = S_.data.copy()
        o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        o.data.flip_normals()
    sh.append(o)
bpy.context.scene.collection.objects.link(sh[1])
for o, s, sg in zip(sh, "lr", (1, -1)):
    o.data.transform(Matrix.Translation((sg * 0.2035, 0, 0)))
    x = coords(o)
    k = np.clip((-x[:, 1] - 0.118) / 0.05, 0, 1)  # the toes bend a little
    f, b = o.vertex_groups.new(name="foot_" + s), o.vertex_groups.new(name="ball_" + s)
    up = np.clip((x[:, 2] - 0.12) / 0.08, 0, 1)
    c = o.vertex_groups.new(name="calf_" + s)
    for i in range(len(x)):
        f.add([i], float((1 - k[i]) * (1 - up[i])), "REPLACE")
        if k[i] > 0:
            b.add([i], float(k[i]), "REPLACE")
        if up[i] > 0:
            c.add([i], float(up[i]), "REPLACE")
activate(sh[0])
sh[1].select_set(True)
bpy.ops.object.join()
sho = bpy.context.object
sho.name = "shoes"
sho.data.materials.clear()
sho.data.materials.append(sneaker)
clean(sho, ["UVMap"])
on_rig(sho, rig)
H = append("05_helmet", ["helmet", "visor"])
for o in H.values():
    dress(o, plain)
    clean(o, ["metric"], True)
thin(H["helmet"], 4400)
thin(H["visor"], 1300)
h, vis = H["helmet"], H["visor"]
hb = rig.data.bones["head"]


def hang(o, world):
    o.parent, o.parent_type, o.parent_bone = rig, "BONE", "head"
    o.matrix_parent_inverse = (hb.matrix_local @ Matrix.Translation((0, hb.length, 0))).inverted()
    o.matrix_basis = world


hang(h, Matrix.Identity(4))
vis.parent = h
vis.matrix_parent_inverse = Matrix.Identity(4)
vis.location = (0, hm.PIVOT_Y, hm.PIVOT_Z)
vis.rotation_euler.x = math.radians(hm.VISOR_UP)

names = deform_bones(rig)
LEAN = dict(harness=5200, collar=1100, buttons=120)  # jeans and polo were thinned while dressing, hems spared
for w in outfits:
    # The pose this outfit was simulated in, to undo it.
    D = append("06_" + w, ["rig", "jeans", "polo", "collar", "buttons", "harness", "jeans_lod1", "polo_lod1"])
    r2 = D["rig"]
    bpy.context.view_layer.update()
    mats = bone_matrices(r2, names)
    M = dict(plain)
    for n in ("denim", "knit"):
        M[n] = material(n, alb="cloth_albedo", nrm=w + "_normal", orm=w + "_orm")
        M[n].name = "%s_%s" % (n, w)
    groups = {w: ["jeans", "polo", "collar", "buttons", "harness"], w + "_lod1": ["jeans_lod1", "polo_lod1", "collar_lod1"]}
    for o in D.values():
        if o.type != "MESH":
            continue
        if o.name.split(".")[0] in LEAN:
            thin(o, LEAN[o.name.split(".")[0]])
        o.parent = None
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        k = weights_array(o, names)
        k /= np.maximum(k.sum(1, keepdims=True), 1e-9)
        nr = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("normal", nr)
        nr = nr.reshape(-1, 3)
        m = np.linalg.inv(np.einsum("vb,bij->vij", k, mats))
        set_coords(o, skin(coords(o), k, mats, inverse=True))
        nr = np.einsum("vij,vj->vi", m[:, :3, :3], nr)  # three.js skins normals with the plain matrix: undo exactly that
        nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
        dress(o, M)
        hard = o.name.startswith(("harness", "buttons"))
        clean(o, ["metric"] if hard else ["atlas", "metric"], hard)
        shade_smooth(o)
        if not hard:
            o.data.normals_split_custom_set_from_vertices([tuple(q) for q in nr])
        else:
            o.data.set_sharp_from_angle(angle=math.radians(50))
    c = D["collar_lod1"] = D["collar"].copy()
    c.data = D["collar"].data.copy()
    bpy.context.scene.collection.objects.link(c)
    thin(c, 360)
    for target, parts in groups.items():
        ps = [D[p] for p in parts if p in D]
        for q in ps:
            if "atlas" not in q.data.uv_layers:  # joined meshes need the same layers
                q.data.uv_layers.new(name="atlas")
                q.data.uv_layers.active = q.data.uv_layers["atlas"]
        activate(ps[0])
        for q in ps[1:]:
            q.select_set(True)
        bpy.ops.object.join()
        o = bpy.context.object
        o.name = target
        on_rig(o, rig)
        print(
            "OUTFIT",
            target,
            sum(p.loop_total - 2 for p in o.data.polygons),
            [m.name for m in o.data.materials],
            [u.name for u in o.data.uv_layers],
        )
    bpy.data.objects.remove(r2)
    bpy.data.orphans_purge(do_recursive=True)
for n in ("denim", "knit"):  # the plain name goes to the outfit seen most, the one in the saddle
    for m in bpy.data.materials:
        if m.name == n:
            m.name = n + "_old"
    bpy.data.materials[f"{n}_{outfits[0]}"].name = n


# ---- `leg_l`: when the left foot goes down at the lights the leg straightens, and cloth that fell on a bent knee would
# blow up like a balloon. This key moves it to how the standing pair hangs, matching the two by their place on the pattern.
def grid(w):
    D = append("06_" + w, ["rig", "jeans_high"])
    o, r2 = D["jeans_high"], D["rig"]
    o.modifiers.clear()
    bpy.context.view_layer.update()
    k = weights_array(o, names)
    k /= np.maximum(k.sum(1, keepdims=True), 1e-9)
    x = skin(coords(o), k, bone_matrices(r2, names), inverse=True)
    vi = np.empty(len(o.data.loops), int)
    o.data.loops.foreach_get("vertex_index", vi)
    uv = np.empty(len(vi) * 2, np.float32)
    o.data.uv_layers["atlas"].data.foreach_get("uv", uv)
    e = np.empty(len(o.data.edges) * 2, int)
    o.data.edges.foreach_get("vertices", e)
    bpy.data.objects.remove(o)
    bpy.data.objects.remove(r2)
    return x, vi, uv.reshape(-1, 2), e.reshape(-1, 2)


def calm(d, x, e, times):
    # only the broad shape may travel: small folds of one drape on top of those of the other tear the cloth.
    # Vertices in the same place (the two sides of a seam) count as one, so seams stay shut.
    _, one = np.unique(np.round(x, 4), axis=0, return_inverse=True)
    one = one.ravel()
    n = one.max() + 1
    q = np.zeros((n, 3))
    np.add.at(q, one, d)
    q /= np.bincount(one, minlength=n)[:, None]
    a, b = one[e[:, 0]], one[e[:, 1]]
    a, b = a[a != b], b[a != b]
    deg = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)[:, None]
    for _ in range(times):
        t = np.stack([np.bincount(a, q[b, c], n) + np.bincount(b, q[a, c], n) for c in range(3)], 1)
        q = 0.5 * q + 0.5 * t / deg
    return q[one]


if set(outfits) == {"ride", "walk"}:
    from mathutils.kdtree import KDTree

    (Rx, vi, uv, ed), (Wx, _, _, _) = grid("ride"), grid("walk")
    Dx = calm(Wx - Rx, Rx, ed, 32)
    # what is left of the pouch behind the knee: no point may stand further from the bone than the standing pair does there
    B = [np.array(rig.data.bones[b].head_local) for b in ("thigh_l", "calf_l", "foot_l")]

    def off(p):
        best = None
        for a, b in zip(B, B[1:]):
            t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None]
            v = p - (a + t * (b - a))
            r = np.linalg.norm(v, axis=1)
            best = (v, r) if best is None else (np.where((r < best[1])[:, None], v, best[0]), np.minimum(r, best[1]))
        return best

    v, r = off(Rx + Dx)
    cap = calm(np.repeat(off(Wx)[1][:, None], 3, 1), Rx, ed, 24)[:, 0] * 1.06
    low = np.clip((B[0][2] - 0.16 - (Rx + Dx)[:, 2]) / 0.10, 0, 1)  # the seat of the trousers is not a leg
    over = np.maximum(r - cap, 0) * low
    print("POUCH", int((over > 0.01).sum()), "most", round(float(over.max()), 3))
    Dx = Dx + calm(-v * (over / np.maximum(r, 1e-6))[:, None], Rx, ed, 6)
    kd = KDTree(len(vi))
    for i, q in enumerate(uv):
        kd.insert((q[0], q[1], 0), i)
    kd.balance()
    for n in ("ride", "ride_lod1"):
        o = obj(n)
        x = coords(o)
        lv = np.empty(len(o.data.loops), int)
        o.data.loops.foreach_get("vertex_index", lv)
        lu = np.empty(len(lv) * 2, np.float32)
        o.data.uv_layers["atlas"].data.foreach_get("uv", lu)
        lu = lu.reshape(-1, 2)
        mt = np.empty(len(o.data.polygons), int)
        o.data.polygons.foreach_get("material_index", mt)
        cloth = np.repeat(np.array([m.name.startswith("denim") for m in o.data.materials])[mt], [p.loop_total for p in o.data.polygons])
        w = weights_array(o, names)
        w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        leg = w[:, [names.index(b) for b in ("thigh_l", "calf_l", "foot_l", "ball_l") if b in names]].sum(1)
        leg = np.clip((leg - 0.35) / 0.6, 0, 1)
        leg = leg * leg * (3 - 2 * leg)
        d = np.zeros_like(x)
        for l in np.flatnonzero(cloth):
            v = lv[l]
            if leg[v] <= 0:
                continue
            a = [(j, 1 / (h + 1e-5)) for _, j, h in kd.find_n((lu[l][0], lu[l][1], 0), 4)]
            t = sum(b for _, b in a)
            d[v] = sum(Dx[vi[j]] * (b / t) for j, b in a) * leg[v]
        o.shape_key_add(name="Basis")
        o.shape_key_add(name="leg_l")
        set_coords(o, x + d, "leg_l")
        o.data.shape_keys.key_blocks["leg_l"].value = 0
        print("LEG", n, "moved", int((np.abs(d).sum(1) > 1e-4).sum()), "most", round(float(np.linalg.norm(d, axis=1).max()), 3))
save_blend("08_luca")
