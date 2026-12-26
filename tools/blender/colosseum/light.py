"""Night, one lamp at a time:  Blender -b --factory-startup -P light.py -- DIR samples px piece [piece ...] | ground
For each piece writes DIR/<piece>.light.npy, px*px*8: its own lamp, the bay to its left (-x), to its right, the
storey above, the storey below, then the light of the city in red, green and blue. Radiance without colour."""

import bpy, sys, time, pathlib, numpy as np
from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from plan import PIECES, FLOOR, W, W_IN

a = sys.argv[sys.argv.index("--") + 1 :]
D, SPP, PX, NAMES = pathlib.Path(a[0]), int(a[1]), int(a[2]), a[3:]
S = bpy.context.scene
COL = S.collection
data = {}


def load(n):
    if n not in data:
        z = np.load(D / f"{n}.mesh.npz")
        data[n] = {k: z[k] for k in z.files}
    return data[n]


def bent(P, off, f, K, w, squeeze=1.0):
    t = (P[:, 0] * squeeze + off * w) * K
    r = 1 / K + P[:, 2]
    return np.stack([r * np.sin(t), -(r * np.cos(t) - 1 / K), P[:, 1] + FLOOR[f]], 1)


def material(name, c):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    n.clear()
    d = n.new("ShaderNodeBsdfDiffuse")
    d.inputs[0].default_value = (*c, 1)
    o = n.new("ShaderNodeOutputMaterial")
    m.node_tree.links.new(d.outputs[0], o.inputs[0])
    return m


def mesh(name, P, F, mat, uv=None):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", P.astype("f4").ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.astype("i4").ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype="i4"))
    me.polygons.foreach_set("loop_total", np.full(len(F), 3, "i4"))
    if uv is not None:
        q = uv[F.ravel()].copy()
        q[:, 1] = 1 - q[:, 1]
        me.uv_layers.new(name="lm").data.foreach_set("uv", q.astype("f4").ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update(calc_edges=True)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    COL.objects.link(o)
    return o


def lamp(p, watts, group, r=0.1, c=(1, 1, 1), spot=None):
    L = bpy.data.lights.new("l", "SPOT" if spot else "POINT")
    L.energy = watts
    L.shadow_soft_size = r
    L.color = c
    o = bpy.data.objects.new("l", L)
    o.location = p
    COL.objects.link(o)
    groups.setdefault(group, []).append(o)
    if spot:
        L.spot_size = spot[1]
        L.spot_blend = 0.9
        o.rotation_euler = Vector(spot[0]).to_track_quat("-Z", "Y").to_euler()


def bays(kind, f):
    """What stands around: (piece, bay, storey)."""
    ring = [("s1a", "s2a", "s3a", "a1"), ("s1b", "s2b", "s3b", "a2")]
    out = []
    if kind == "inner":
        return [(["i1a", "i1b"][k % 2] if g == 0 else ["i2a", "i2b"][k % 2], k, g) for k in range(-3, 4) for g in (0, 1)] + [
            (["c1", "c2"][g], k, g) for k in range(-3, 4) for g in (0, 1)
        ]
    lo, hi = (-4, -1) if kind in ("wedge", "spur") else (-3, 3)
    for k in range(lo, hi + 1):
        for g in range(max(0, f - 1), min(3, f + 1) + 1):
            out += [(ring[k % 2][g], k, g)] + ([(f"c{g + 1}", k, g)] if g < 3 else [])
    return out


def have(n):
    return n if (D / f"{n}.mesh.npz").exists() else n.replace("b", "a").replace("a2", "a1")


LAMPZ, LAMPY = [-3.5, -2.95, -2.9], [0.6, 1.15, 1.1]


def lamps(kind, f, K, w):
    """A warm lamp on the floor of every corridor; floodlights lying on the third cornice wash the attic."""
    for k in range(-3, 4):
        for g in range(max(0, f - 1), min(3, f + 1) + 1):
            tag = f"{k},{g}"
            q = lambda x, y, z: bent(np.array([[x, y, z]]), k, g, K, w)[0].tolist()
            if g < 3:
                lamp(q(0, LAMPY[g], LAMPZ[g]), 1000, tag)
            elif kind != "inner":
                for x in (-1.7, 1.7):
                    lamp(q(x, 0.16, 0.74), 260, tag, 0.07)


def bake(o, mat, px):
    img = bpy.data.images.new("out", px[0], px[1], float_buffer=True, alpha=True)
    img.generated_color = (0, 0, 0, 0)
    n = mat.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = img
    mat.node_tree.nodes.active = n
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True)
    r = np.empty(px[0] * px[1] * 4, "f4")
    img.pixels.foreach_get(r)
    mat.node_tree.nodes.remove(n)
    bpy.data.images.remove(img)
    return r.reshape(px[1], px[0], 4)[::-1]


S.render.engine = "CYCLES"
c = S.cycles
pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "METAL"
pr.get_devices()
[setattr(d, "use", d.type == "METAL") for d in pr.devices]
c.device = "GPU"
c.samples = SPP
c.use_adaptive_sampling = False
c.max_bounces = c.diffuse_bounces = 5
c.sample_clamp_indirect = 30
S.render.use_persistent_data = True
w0 = bpy.data.worlds.new("w")
S.world = w0
w0.use_nodes = True
nt = w0.node_tree
bg = nt.nodes["Background"]
tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs[2], ramp.inputs[0])
nt.links.new(ramp.outputs[0], bg.inputs[0])
# the sky over a lit city: blue black above, sodium near the roofs
ramp.color_ramp.elements[0].color = (0.30, 0.17, 0.085, 1)
ramp.color_ramp.elements[1].position = 0.55
ramp.color_ramp.elements[1].color = (0.030, 0.042, 0.078, 1)
for name in NAMES:
    t0 = time.time()
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
    groups = {}
    stone, target, land = (
        material("stone", (0.34, 0.29, 0.22)),
        material("target", (0.34, 0.29, 0.22)),
        material("land", (0.09, 0.085, 0.08)),
    )
    p = PIECES.get(name, dict(kind="ground", f=0))
    kind, f = p["kind"], p["f"]
    inner = kind == "inner"
    K, w = (1 / 80.0, W_IN) if inner else (1 / 88.0, W)
    parts, base = [], 0
    for n, k, g in bays(kind, f):
        if k == 0 and g == f and kind != "ground" and (n[0] == name[0] or (kind in ("outer", "attic") and n[0] in "sa")):
            continue
        if name.endswith("x") and k == 0 and n[0] == "c":
            continue
        d = load(have(n))
        parts.append((bent(d["P"], k, g, K, w, w / W if inner and n[0] == "c" else 1.0), d["F"] + base))
        base += len(d["P"])
    mesh("around", np.concatenate([q[0] for q in parts]), np.concatenate([q[1] for q in parts]), stone)
    gx, gz = 48, 30
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -10, 0))
    o = bpy.context.object
    o.scale = (240, 200, 1)
    o.data.materials.append(land)
    o.location.z = -0.02 if kind == "ground" else 0
    lamps(kind, f, K, w)
    bg.inputs[1].default_value = 0
    if kind == "ground":
        # how the light of one arch lies on the ground: along the wall -20.31..20.31, outwards -2.5..23.5
        nx, nz_ = 160, 60
        u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz_ + 1))
        P = bent(np.stack([(u.ravel() - 0.5) * 6 * W, 0 * u.ravel(), -2.5 + 26 * v.ravel()], 1), 0, 0, K, W)
        i = np.arange(nx * nz_)
        i = i + i // nx
        F = np.concatenate([np.stack([i, i + nx + 1, i + 1], 1), np.stack([i + 1, i + nx + 1, i + nx + 2], 1)])
        T = mesh("t", P, F, target, np.stack([u.ravel(), v.ravel()], 1))
        px = (512, 320)
        for g, L in groups.items():
            [setattr(o, "hide_render", g != "0,0") for o in L]
        r = bake(T, target, px)
        np.save(D / "ground.light.npy", r[..., 0].astype("f4"))
        print(f"LIGHT ground {time.time() - t0:.1f}s mean {r[..., 0].mean():.3f} max {r[..., 0].max():.2f}", flush=True)
        continue
    d = load(name)
    T = mesh("t", bent(d["P"], 0, f, K, w), d["F"], target, d["uv"])
    out = np.zeros((PX, PX, 8), "f4")
    log = []
    names = [f"{x},{y}" for x, y in ((0, f), (-1, f), (1, f), (0, f + 1), (0, f - 1))]
    if inner:
        names[3] = names[3] if f == 0 else "none"
    for q, g in enumerate(names):
        if g not in groups or (name.endswith("x") and q == 0) or (kind == "wedge" and q in (0, 2, 3, 4)) or kind == "spur" and q != 1:
            continue
        for h, L in groups.items():
            [setattr(o, "hide_render", h != g) for o in L]
        r = bake(T, target, (PX, PX))
        out[..., q] = r[..., 0]
        log.append(f"{r[..., 0][r[..., 3] > 0].mean():.2f}")
    for L in groups.values():
        [setattr(o, "hide_render", True) for o in L]
    # the city: sky, street lamps across the ring, one every bay at a third of its strength
    bg.inputs[1].default_value = 1.0
    y0 = -bent(np.array([[0, 0, 22.0]]), 0, 0, K, w)[0][1]
    for k in range(-5, 6):
        lamp(bent(np.array([[0, 5.2, 22.0]]), k, 0, K, W)[0].tolist(), 420, "street", 0.25, (1.0, 0.62, 0.30))
    r = bake(T, target, (PX, PX))
    out[..., 5:] = r[..., :3]
    cov = r[..., 3] > 0
    np.save(D / f"{name}.light.npy", np.concatenate([out, cov[..., None]], -1).astype("f2"))
    print(f"LIGHT {name} {time.time() - t0:.1f}s own/left/right/above/below {log} city {out[cov][:, 5:].mean(0).round(3)}", flush=True)
