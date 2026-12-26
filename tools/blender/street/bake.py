# Light, and only light. One short pass per call, so the queue stays free for others:
#   Blender -b --factory-startup -P bake.py -- DIR sky|sun|lamps|inside|probes_sky|probes_sun|probes_inside [samples] [tile/of]
# DIR holds scene.npz and scene.json from gen.scene. Writes DIR/<pass>.npy: diffuse radiance without colour,
# to be multiplied by pi. The sun's own light is left out of `sun`: only what it bounces is kept.
# `inside` is not light: it is how much of what a point sees is the wrong side of things. In a wall, or under the road, it is
# nearly all of it, and whatever was measured there is worth nothing. It also writes where each texel is and which way it looks.
import bpy, json, os, sys, time
import numpy as np
from pathlib import Path

args = sys.argv[sys.argv.index("--") + 1 :]
DIR, PASS = Path(args[0]), args[1]
SPP = int(args[2]) if len(args) > 2 else 32
ROOT = Path(__file__).resolve().parents[3]
T0 = time.time()
Z = np.load(DIR / "scene.npz")
meta = json.loads((DIR / "scene.json").read_text())
reg = json.loads((ROOT / "src/world/materials.json").read_text())
skyinfo = json.loads((ROOT / f".lavoro/tmp/strade/tex/sky_{meta['place']}.json").read_text())
scene = bpy.context.scene
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def B(p):
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)


def albedo(mat, tint, mask):
    """Average colour of a surface, as the game will show it."""
    m = reg["materials"].get(mat, {})
    t = lin(tint[:, :3].astype("f4") / 255)
    s = reg["sets"].get(m.get("set", ""), None)
    if mat == "leaf":
        return np.tile(np.array([0.07, 0.095, 0.035], "f4"), (len(t), 1))
    if mat in ("glass", "water"):
        return np.full_like(t, 0.04)
    if s and not s.get("neutral") and (m.get("own") or not m.get("tinted")):
        t = np.tile(np.array(s["mean"], "f4") * m.get("gain", 1), (len(t), 1)) * (t if m.get("tinted") else 1)
    return np.clip(t * 0.92, 0.02, 0.85)


def mesh(name, P, F, A, uv=None, N=None):
    """`N`: the way each point looks, as the game has it. Left to itself Blender works it out from the triangles around, and one splinter turned upside down is enough to point a piece of pavement at the earth."""
    me = bpy.data.meshes.new(name)
    P, F = B(P), F.astype("i4")
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", P.astype("f4").ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype="i4"))
    me.polygons.foreach_set("loop_total", np.full(len(F), 3, "i4"))
    a = me.color_attributes.new("alb", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([A, np.ones((len(A), 1))], 1).astype("f4").ravel())
    if uv is not None:
        l = me.uv_layers.new(name="lm")
        q = uv[F.ravel()].copy()
        q[:, 1] = 1 - q[:, 1]
        l.data.foreach_set("uv", q.astype("f4").ravel())
    me.update(calc_edges=True)
    me.shade_flat() if N is None else me.normals_split_custom_set_from_vertices(B(N.astype("f4")))
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


def material(name, clear=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    d = n.new("ShaderNodeBsdfDiffuse")
    c = n.new("ShaderNodeVertexColor")
    c.layer_name = "alb"
    l.new(c.outputs[0], d.inputs[0])
    s = d.outputs[0]
    if clear:
        t = n.new("ShaderNodeBsdfTransparent")
        x = n.new("ShaderNodeMixShader")
        x.inputs[0].default_value = clear
        l.new(s, x.inputs[1])
        l.new(t.outputs[0], x.inputs[2])
        s = x.outputs[0]
    l.new(s, out.inputs[0])
    return m


def foliage():
    """Leaves with their real outline: as half clear boards, three tufts of grass in a row made a black hole in the pavement."""
    m = material("foliage", 0.5)
    n, l = m.node_tree.nodes, m.node_tree.links
    x = next(q for q in n if q.bl_idname == "ShaderNodeMixShader")
    p = n.new("ShaderNodeTexImage")
    p.image = bpy.data.images.load(str(ROOT / os.environ.get("TEX_TMP", ".lavoro/tmp/strade/tex") / "leaves.png"))
    p.image.alpha_mode = "CHANNEL_PACKED"
    k = n.new("ShaderNodeMath")
    k.operation = "SUBTRACT"
    k.inputs[0].default_value = 1
    l.new(p.outputs["Alpha"], k.inputs[1])
    l.new(k.outputs[0], x.inputs[0])
    return m


def join(parts):
    k = np.cumsum([0] + [len(p[0]) for p in parts])
    return [np.concatenate([p[0] for p in parts]), np.concatenate([p[1] + o for p, o in zip(parts, k)])] + [
        np.concatenate([p[i] for p in parts]) for i in range(2, len(parts[0]))
    ]


solid = material("solid")
target, loose, extra, leafy, ruin = [], [], [], [], []
g = lambda k, a: Z[f"{k}/{a}"]
near = {m["chunk"][5:] for m in meta["meshes"] if m["chunk"].startswith("rich_")}
for m in meta["meshes"]:
    if m["chunk"].startswith("lite_") and m["chunk"][5:] in near and not m["lm"]:
        continue  # the same ruin again, coarser, for phones: its foot is a hand wider, and the pavement in between was measured inside the bricks. The plain copy of a wall stays: some of its light is its own
    k = m["key"]
    g = lambda k, a, own=m.get("own"): (
        Z[f"{k}/{a}"][:own] if a == "F" else Z[f"{k}/{a}"]
    )  # faces that read the light of another are not measured
    A = albedo(m["mat"], g(k, "tint"), g(k, "mask"))
    if m["mat"] == "net" or m["chunk"].startswith(("drift", "litter")):
        continue  # as thin as a carpet: its baked shade would show as a black rim
    if m["kind"] == "part" and m["chunk"].startswith(
        ("aircon", "meter", "letterbox", "buzzer", "yard_gas", "yard_planter", "yard_wash", "yard_tap")
    ):
        continue  # the game hides them from seventy metres, and always on a phone: their shade would stay on the wall like a burn
    if m["mat"] == "decal":
        A = np.full_like(A, 0.12)
    if m["kind"] == "still":
        if m["lm"]:
            (loose if m["mat"] == "decal" or m["chunk"].endswith("patch") else target).append(
                (g(k, "P"), g(k, "F"), A, g(k, "lb"), g(k, "N"))
            )
        elif m["mat"] == "leaf":
            leafy.append((g(k, "P"), g(k, "F"), A, g(k, "uv")))
        else:
            (ruin if "aqueduct" in m["chunk"] else extra).append((g(k, "P"), g(k, "F"), A))
    else:  # every placed copy becomes real geometry: small, and it shades like the thing itself
        n = m["chunk"]
        pos, yaw, sc, col = (Z[f"i/{n}/{a}"] for a in ("pos", "yaw", "scale", "color"))
        P, F = g(k, "P"), g(k, "F")
        own = g(k, "mask")[:, 2:3] / 255 if m["mat"] in ("prop", "stone") else 0
        c, s = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
        q = P[None] * sc[:, None]
        W = np.stack([q[..., 0] * c + q[..., 2] * s, q[..., 1], -q[..., 0] * s + q[..., 2] * c], -1) + pos[:, None]
        AA = A[None] * (1 - own + own * lin(col)[:, None])
        W, F, AA = (
            W.reshape(-1, 3),
            (F[None] + np.arange(len(yaw))[:, None, None] * len(P)).reshape(-1, 3),
            np.broadcast_to(AA, W.shape).reshape(-1, 3),
        )
        leafy.append((W, F, AA, np.tile(g(k, "uv"), (len(yaw), 1)))) if m["mat"] == "leaf" else extra.append((W, F, AA))
world = mesh("target", *join(target))
world.data.materials.append(solid)
lying = None
if loose:  # what is stuck on the ground must not darken the ground under it
    lying = mesh("loose", *join(loose))
    lying.data.materials.append(solid)
    for v in ("diffuse", "glossy", "shadow", "transmission", "camera"):
        setattr(lying, "visible_" + v, False)
if extra:
    mesh("extra", *join(extra)).data.materials.append(solid)
if ruin:
    ruin = mesh("ruin", *join(ruin))
    ruin.data.materials.append(solid)  # it stands in the pavement with nothing under its feet: it has a wrong side, like a house
if leafy:
    mesh("leafy", *join(leafy)).data.materials.append(foliage())
plan = json.loads((ROOT / f"src/world/layouts/{meta['place']}.json").read_text())
# the trees belong to the game, their shade does not: a trunk and a cloud of leaves each. Trunk radius and height, middle of the crown, its radius and half its height
WOODS = {
    "pine": (0.28, 11, 12.7, 5.9, 2.3),
    "cypress": (0.25, 2, 6.8, 1.5, 6.5),
    "tree_plane": (0.26, 6, 8.6, 4.4, 4.0),
    "oleander": (0.05, 0.6, 1.2, 1.3, 1.05),
    "lemon": (0.07, 1.2, 1.9, 1.35, 0.95),
}
crowns, trunks = [], []
for q in plan["props"]:
    if q["type"] not in WOODS:
        continue
    r, h, mid, R, H = (v * q.get("scale", 1) for v in WOODS[q["type"]])
    at = np.array([q["x"], q.get("y", 0), q["z"]], "f4")
    a, b = np.meshgrid(np.arange(13) / 12 * 2 * np.pi, np.linspace(-0.5, 0.5, 8) * np.pi, indexing="ij")
    a, b = a.ravel(), b.ravel()
    ring = lambda n, m: np.array(
        [
            (i * m + j + d, i * m + j + e, i * m + j + f)
            for i in range(n - 1)
            for j in range(m - 1)
            for d, e, f in ((0, 1, m), (1, m + 1, m))
        ]
    )
    P = np.stack([np.cos(a) * np.cos(b) * R, mid + np.sin(b) * H, np.sin(a) * np.cos(b) * R], 1) + at
    crowns.append((P, ring(13, 8), np.tile(np.array([0.05, 0.066, 0.03], "f4"), (len(P), 1))))
    P = np.stack([np.cos(a) * r, np.where(b < 0, -0.2, h), np.sin(a) * r], 1) + at
    trunks.append((P, ring(13, 8), np.tile(np.array([0.16, 0.11, 0.08], "f4"), (len(P), 1))))
if crowns:
    mesh("crowns", *join(crowns)).data.materials.append(material("crowns", 0.4))
    mesh("trunks", *join(trunks)).data.materials.append(solid)
# a house has no earth under it (gen/ground.py): without a lid the sky below the horizon would shine up through its open doors
lids = [b for b in plan["buildings"] if b.get("solid", True) and not b.get("pilotis") and not b.get("portico") and len(b["poly"]) > 2]
if lids:
    P, F = [], []
    for b in lids:
        q = np.array(b["poly"], "f4")
        k = sum(map(len, P))
        P.append(np.stack([q[:, 0], np.full(len(q), b.get("y", 0) - 0.45, "f4"), q[:, 1]], 1))
        F += [[k, k + i, k + i + 1] for i in range(1, len(q) - 1)]
    P = np.concatenate(P)
    mesh("lids", P, np.array(F), np.full_like(P, 0.03)).data.materials.append(solid)
# behind every mouth the tunnel is drawn by the game: here it is a dark sack, or the sun would come in from under the hill and set the arch on fire
if plan["portals"]:
    P, F = [], []
    for q in plan["portals"].values():
        s, c = np.sin(q["yaw"]), np.cos(q["yaw"])
        k = sum(map(len, P))
        at = lambda u, y, d: (q["x"] + u * c + d * s, q["y"] + y, q["z"] - u * s + d * c)
        P.append(np.array([at(u, y, d) for d in (0.09, 40) for u, y in ((-6, -0.6), (6, -0.6), (6, 7.6), (-6, 7.6))], "f4"))
        F += (
            [[k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4] for i in range(4)]
            + [[k + i, k + 4 + (i + 1) % 4, k + 4 + i] for i in range(4)]
            + [[k + 4, k + 5, k + 6], [k + 4, k + 6, k + 7]]
        )
    P = np.concatenate(P)
    mesh("sacks", P, np.array(F), np.full_like(P, 0.06)).data.materials.append(solid)
if "colosseum" in plan:  # the monument is not mine, its shadow and its light are: a shell that hides the sky, and gold in the arches
    q = plan["colosseum"]
    n = q["arches"]
    t = np.arange(n + 1) / n * 2 * np.pi
    ring = lambda r, y: np.stack([np.cos(t) * (q["a"] - r), np.full(n + 1, y), np.sin(t) * (q["b"] - r)], 1)
    high = np.where((np.degrees(t) >= q["outerFrom"]) & (np.degrees(t) <= q["outerTo"]), q["height"], 32.0)
    lo, hi = ring(0, -1), ring(0, 0)
    hi[:, 1] = high
    i = np.arange(n)
    F = np.concatenate([np.stack([i, i + 1, i + n + 2], 1), np.stack([i, i + n + 2, i + n + 1], 1)])
    P = np.concatenate([lo, hi])
    mesh("shell", P, F, np.full_like(P, 0.4)).data.materials.append(solid)
    if PASS.endswith("lamps"):
        t = (np.arange(n)[:, None] + np.array([0.24, 0.76])) / n * 2 * np.pi
        P, F = [], []
        for y0, y1 in ((1.2, 7.0), (12.5, 18.4), (24.2, 29.8)):
            k = sum(map(len, P))
            e = np.stack([np.cos(t) * (q["a"] + 0.1), np.zeros_like(t), np.sin(t) * (q["b"] + 0.1)], -1)
            a, b = e.copy(), e.copy()
            a[..., 1], b[..., 1] = y0, y1
            P.append(np.concatenate([a, b], 1).reshape(-1, 3))
            j = np.arange(n)[:, None] * 4 + k
            F += [j + np.array([0, 1, 3]), j + np.array([0, 3, 2])]
        gold = bpy.data.materials.new("gold")
        gold.use_nodes = True
        N_ = gold.node_tree
        N_.nodes.clear()
        em, o_ = N_.nodes.new("ShaderNodeEmission"), N_.nodes.new("ShaderNodeOutputMaterial")
        em.inputs[0].default_value = (1, 0.57, 0.22, 1)
        em.inputs[1].default_value = 1.05
        N_.links.new(em.outputs[0], o_.inputs[0])
        P = np.concatenate(P)
        mesh("arches", P, np.concatenate(F), np.full_like(P, 0.4)).data.materials.append(gold)
obj, size = world, tuple(meta["atlas"])
if PASS.startswith("probes"):
    C = np.load(DIR / "probes.npy")
    n = len(C)
    W = 768
    per = W // 12
    rows = -(-n // per)
    size = (W, max(4, rows * 2))
    r = 0.01
    D = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], "f4")
    P, F, uv = [], [], []
    for f, d in enumerate(D):
        a = np.roll(np.abs(d), 1)
        b = np.cross(d, a)
        quad = np.stack([d * r + (-a - b) * r, d * r + (a - b) * r, d * r + (a + b) * r, d * r + (-a + b) * r])
        P.append(C[:, None] + quad[None])
        x, y = (np.arange(n) % per) * 12 + f * 2, (np.arange(n) // per) * 2
        uv.append(np.stack([np.stack([x + u, y + v], 1) for u, v in ((0, 0), (2, 0), (2, 2), (0, 2))], 1))
        F.append(np.array([[0, 1, 2], [0, 2, 3]])[None] + (np.arange(n) * 4 + f * n * 4)[:, None, None])
    P, uv, F = np.concatenate(P).reshape(-1, 3), np.concatenate(uv).reshape(-1, 2) / size, np.concatenate(F).reshape(-1, 3)
    obj = mesh("probes", P, F, np.full_like(P, 0.5), uv)
    obj.data.materials.append(solid)
    for v in ("diffuse", "glossy", "shadow", "transmission", "camera"):
        setattr(obj, "visible_" + v, False)
kind = PASS.replace("probes_", "")
w = bpy.data.worlds.new("w")
scene.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
if kind == "sky":
    e = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(str(ROOT / f".lavoro/tmp/strade/tex/sky_{meta['place']}_lit.hdr"))
    w.node_tree.links.new(e.outputs[0], bg.inputs[0])
else:
    bg.inputs[1].default_value = 0
if kind == "sun":
    from mathutils import Vector

    E = np.array(skyinfo["sunE"])
    L = bpy.data.lights.new("sun", "SUN")
    L.energy = float(E.max())
    L.color = E / E.max()
    L.angle = 0.012
    o = bpy.data.objects.new("sun", L)
    s = meta["sky"]
    el = np.radians(s["sunElevation"])
    h = np.array(s["sunToward"]) / np.linalg.norm(s["sunToward"])
    o.rotation_euler = Vector((h[0] * np.cos(el), -h[1] * np.cos(el), np.sin(el))).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(o)
if (
    kind == "sun"
):  # under a porch it is evening an hour before it is outside: its lamps are already on, and they are the only lamps of a place in daylight
    for n, i, *c in meta["lit"]:
        if n != "lamp_porch":
            continue
        x, y, z = map(float, Z[f"i/{n}/pos"][i])
        col = np.array(c)
        L = bpy.data.lights.new("porch", "POINT")
        L.energy = 0.8 * 4 * np.pi * 2.8**2
        L.color = col / col.max()
        L.shadow_soft_size = 0.15
        o = bpy.data.objects.new("porch", L)
        o.location = (x, -z, y - 0.22)
        scene.collection.objects.link(o)
if kind == "lamps":
    # head of each lamp: height, reach over the road, irradiance wanted on the ground under it, colour
    HEAD = {
        "lamp": (7.3, 1.2, 1.6, (1, 0.66, 0.36)),
        "lamp_low": (3.7, 0, 2.5, (1, 0.70, 0.40)),
        "lamp_roman": (5.0, 0, 3.8, (1, 0.49, 0.15)),
        "lantern": (0, 0, 1.5, (1, 0.60, 0.27)),
        "lamp_wall": (4.6, 0.3, 1.6, (1, 0.60, 0.30)),
    }
    for t, x, y, z, yaw, *more in meta["lamps"]:
        if t == "flood":  # sunk in the ground, washes the wall it faces
            from mathutils import Vector

            L = bpy.data.lights.new("flood", "SPOT")
            e, r, lean, wide = more
            L.energy = e * 4 * np.pi * r**2
            L.color = (1, 0.85, 0.67) if meta["place"] == "minerva" else (1, 0.68, 0.37)
            L.shadow_soft_size = 0.12
            L.spot_size = np.radians(wide)
            L.spot_blend = 1
            o = bpy.data.objects.new("flood", L)
            o.location = (x, -z, y)
            tilt = np.radians(lean)
            o.rotation_euler = (
                Vector((-np.sin(yaw) * np.sin(tilt), np.cos(yaw) * np.sin(tilt), -np.cos(tilt))).to_track_quat("Z", "Y").to_euler()
            )
            scene.collection.objects.link(o)
            continue
        h, reach, e, col = HEAD.get(t, HEAD["lamp"])
        at = (x + np.sin(yaw) * reach, -(z + np.cos(yaw) * reach), y + h)
        for typ, k in (("SPOT", 1.0), ("POINT", 0.35)) if t == "lantern" else (("SPOT", 1.0), ("POINT", 0.12)):
            L = bpy.data.lights.new("lamp", typ)
            L.energy = k * e * 4 * np.pi * (h or 4.0) ** 2
            L.color = col
            L.shadow_soft_size = 0.16
            o = bpy.data.objects.new("lamp", L)
            o.location = at
            scene.collection.objects.link(o)
            if typ == "SPOT":
                L.spot_size = np.radians(150 if t == "lamp_roman" else 165)
                L.spot_blend = 0.6
    for n, i, *c in meta["lit"]:
        if n in ("lantern", "uplight"):
            continue  # a window lights the pavement in front of it
        pos, yaw, col = Z[f"i/{n}/pos"][i], float(Z[f"i/{n}/yaw"][i]), np.array(c)
        L = bpy.data.lights.new("pane", "AREA")
        L.shape = "RECTANGLE"
        L.size, L.size_y = 1.0, 1.6
        L.energy = float(col.max() * 0.45 * np.pi * 1.6)
        L.color = col / col.max()
        o = bpy.data.objects.new("pane", L)
        o.location = (pos[0] + np.sin(yaw) * 0.12, -(pos[2] + np.cos(yaw) * 0.12), pos[1] + 1.0)
        o.rotation_euler = (np.pi / 2, 0, yaw)
        scene.collection.objects.link(o)
if kind == "inside":
    n, l = solid.node_tree.nodes, solid.node_tree.links
    d = next(q for q in n if q.bl_idname == "ShaderNodeBsdfDiffuse")
    [l.remove(q) for q in list(d.inputs[0].links)]
    d.inputs[0].default_value = (0.02, 0.02, 0.02, 1)
    e, back, both, end = (
        n.new("ShaderNodeEmission"),
        n.new("ShaderNodeNewGeometry"),
        n.new("ShaderNodeAddShader"),
        next(q for q in n if q.bl_idname == "ShaderNodeOutputMaterial"),
    )
    # a wall under its own coping, or the pavement under a step, touches something: that is not a place where light is measured either
    way, near, most = n.new("ShaderNodeLightPath"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
    near.operation, most.operation = "LESS_THAN", "MAXIMUM"
    near.inputs[1].default_value = 0.015
    l.new(way.outputs["Ray Length"], near.inputs[0])
    l.new(near.outputs[0], most.inputs[0])
    l.new(back.outputs["Backfacing"], most.inputs[1])
    l.new(most.outputs[0], e.inputs[1])
    l.new(d.outputs[0], both.inputs[0])
    l.new(e.outputs[0], both.inputs[1])
    l.new(both.outputs[0], end.inputs[0])
    solid.cycles.emission_sampling = "NONE"
    plain = material("plain")
    for o in list(
        scene.collection.objects
    ):  # only what the street is made of has a wrong side: a bin or a sheet of leaves is seen from both
        if o.type == "MESH" and o not in (world, obj, ruin) and o.data.materials[0] is solid:
            o.data.materials[0] = plain
scene.render.engine = "CYCLES"
c = scene.cycles
pref = bpy.context.preferences.addons["cycles"].preferences
pref.compute_device_type = "METAL"
pref.get_devices()
[setattr(d, "use", d.type == "METAL") for d in pref.devices]
c.device = "GPU"
c.samples = SPP
c.use_adaptive_sampling = False
c.max_bounces = c.diffuse_bounces = 5
c.transparent_max_bounces = 48
c.use_denoising = False
c.sample_clamp_indirect = 20
img = bpy.data.images.new("out", *size, float_buffer=True, alpha=True)
img.generated_color = (0, 0, 0, 0)
t = solid.node_tree.nodes.new("ShaderNodeTexImage")
t.image = img
solid.node_tree.nodes.active = t
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
(lying and obj is world) and lying.select_set(True)
bpy.context.view_layer.objects.active = obj
T1 = time.time()
if PASS == "inside":
    for what, how in (("where", {"type": "POSITION"}), ("facing", {"type": "NORMAL", "normal_space": "OBJECT"})):
        c.samples = 1
        bpy.ops.object.bake(**how, margin=0, use_clear=True)
        q = np.empty(size[0] * size[1] * 4, "f4")
        img.pixels.foreach_get(q)
        np.save(DIR / f"{what}.npy", q.reshape(size[1], size[0], 4)[::-1, :, :3])
    c.samples = SPP
bpy.ops.object.bake(type="DIFFUSE", pass_filter={"INDIRECT"} if kind == "sun" else {"DIRECT", "INDIRECT"}, margin=0, use_clear=True)
a = np.empty(size[0] * size[1] * 4, "f4")
img.pixels.foreach_get(a)
a = a.reshape(size[1], size[0], 4)[::-1]
np.save(DIR / f"{PASS}.npy", a.astype("f2"))
print(
    f"BAKE {PASS} {size} {SPP} spp: load {T1 - T0:.1f}s bake {time.time() - T1:.1f}s, covered {(a[..., 3] > 0).mean():.2f}, mean {a[a[..., 3] > 0][:, :3].mean(0).round(3)}, bad {int((~np.isfinite(a)).sum())}"
)
