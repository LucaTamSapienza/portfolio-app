"""From a room full of materials to a few pictures. One short step per call:
prep IN OUT        every modifier applied, every face numbered (CPU)
see BLEND          which faces the cameras of the game ever meet, and from how near (GPU, seconds)
pack BLEND         sharp where the eye goes: one unfolding for the room, one for the hero, one for the light (CPU)
join BLEND OUT     what never moves becomes one mesh, or two (CPU)
bake BLEND atlas colour,orm,normal samples 0/1    (GPU, about a minute for all three)
light BLEND bulb|day|screen samples seed          (GPU) one lamp alone, white, on everything that never moves
small BLEND bulb|day|screen samples               (GPU) the same on the pieces, in their three states, on six-sided probes, and the shade of each piece on the bench
geometry BLEND     faces that somebody can see, as plain numbers for pack.mjs (CPU)
clean BLEND        puts the seeds together and takes the grain away (CPU)"""

import json, math, os, random, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from kit import *
import look

a = sys.argv[sys.argv.index("--") + 1 :]
STEP = a[0]
T0 = time.time()
S = bpy.context.scene
SIZE = dict(room=3072, hero=2048)
LIGHT = dict(garage=(1024, 704), office=(1536, 1024))
FOCAL = 1080 / 2
WORK = ROOT / os.environ.get("ROOM_WORK", ".lavoro/tmp/interni") / S["room"]
WORK.mkdir(parents=True, exist_ok=True)
MESH = lambda: [o for o in S.objects if o.type == "MESH"]


def arr(c, k, n, t="f4"):
    v = np.empty(len(c) * n, t)
    c.foreach_get(k, v)
    return v.reshape(-1, n) if n > 1 else v


def sheet(g):
    return {("office", "hero"): 1024, ("office", "room"): 4096, ("garage", "room"): 2816}.get((S["room"], g), SIZE[g])


def group(o):
    return o.get("atlas", "room")


def moves(o):
    return o.name.startswith(("part_", "fan_")) or bool(o.get("node"))


def prep(out):
    dg = bpy.context.evaluated_depsgraph_get()
    done = {}
    for o in MESH():
        k = o.data.name if not o.modifiers else o.name
        if k not in done:
            q = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            q.name = o.name
            done[k] = q
    for o in MESH():
        k = o.data.name if not o.modifiers else o.name
        o["tmp"] = k
    for o in MESH():
        o.modifiers.clear()
        o.data = done[o["tmp"]]
        del o["tmp"]
    first = 0
    for o in MESH():
        o["first"] = first
        first += len(o.data.polygons)
    print("INFO faces", first, "unique", len({o.data.name for o in MESH()}))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)


def rest(on):
    """Moves the pieces to the bench and back."""
    parts = [o for o in S.objects if o.name.startswith("part_")]
    kids = [o for o in S.objects if str(o.get("under", "")).startswith("part_")]
    rel = {k.name: S.objects[k["under"]].matrix_world.inverted() @ k.matrix_world for k in kids}
    for o in parts:
        if on:
            o["home"] = [v for r in o.matrix_world for v in r]
            o.matrix_world = S.objects["rest_" + o.name[5:]].matrix_world
        else:
            h = o["home"]
            o.matrix_world = Matrix([h[i * 4 : i * 4 + 4] for i in range(4)])
    bpy.context.view_layer.update()
    for k in kids:
        k.matrix_world = S.objects[k["under"]].matrix_world @ rel[k.name]
    for n in ("cables",):
        if n in S.objects:
            S.objects[n].hide_render = on
    bpy.context.view_layer.update()


def views():
    """Where an eye can be: the cameras of the room, small steps around them, and the way from one to the other."""
    out = []
    E = {o.name: o for o in S.objects if o.type == "EMPTY" and "fov" in o}
    at = lambda o: np.array(CI @ o.matrix_world.translation)
    jig = [(0, 0, 0), (0.22, 0.10, 0.05), (-0.22, -0.08, 0.05), (0.0, 0.18, -0.25)]
    for n, o in E.items():
        out += [(at(o) + j, np.array(o["look"]), max(o["fov"] + 10, 50)) for j in jig[: 3 if n == "cam_door" else 4]]
    k = list(E.values())
    for t in (0.33, 0.66):
        out.append((at(k[0]) * (1 - t) + at(k[1]) * t, np.array(k[0]["look"]) * (1 - t) + np.array(k[1]["look"]) * t, 62))
    return out


def see():
    look.cycles(1, False)
    S.cycles.max_bounces = 0
    S.cycles.pixel_filter_type = "BOX"
    S.cycles.filter_width = 0.01
    S.cycles.transparent_max_bounces = 0
    S.render.use_persistent_data = True
    S.view_settings.view_transform = "Raw"
    S.render.resolution_x, S.render.resolution_y = 1600, 900
    S.render.resolution_percentage = 100
    S.render.image_settings.file_format = "OPEN_EXR"
    S.render.image_settings.color_depth = "32"
    S.render.image_settings.exr_codec = "NONE"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[1].default_value = 0
    S.world = w
    m = bpy.data.materials.new("id")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    at = N.new("ShaderNodeAttribute")
    at.attribute_name = "face_id"
    info = N.new("ShaderNodeAttribute")
    info.attribute_type = "OBJECT"
    info.attribute_name = '["first"]'
    sep = N.new("ShaderNodeSeparateXYZ")
    comb = N.new("ShaderNodeCombineXYZ")
    e = N.new("ShaderNodeEmission")
    out = N.new("ShaderNodeOutputMaterial")
    L.new(at.outputs["Fac"], comb.inputs[0])
    L.new(info.outputs["Fac"], comb.inputs[1])
    geo = N.new("ShaderNodeNewGeometry")
    one = N.new("ShaderNodeMath")
    one.inputs[1].default_value = 1
    L.new(geo.outputs["Backfacing"], one.inputs[0])
    L.new(one.outputs[0], comb.inputs[2])
    L.new(comb.outputs[0], e.inputs[0])
    L.new(e.outputs[0], out.inputs[0])
    total = sum(len(o.data.polygons) for o in MESH())
    near = np.zeros(total, "f4")
    hits = np.zeros(total, "i4")
    wrong = np.zeros(total, "i4")
    for me in {o.data for o in MESH()}:
        q = me.attributes.new("face_id", "FLOAT", "FACE")
        q.data.foreach_set("value", np.arange(len(me.polygons), dtype="f4"))
    keep = {o.name: [s.material for s in o.material_slots] for o in MESH()}
    bpy.context.view_layer.material_override = m
    for o in MESH():
        o.hide_render = group(o) == "none" and o.name not in ("screen",)
    P = {}
    for state in (False, True) if any(o.name.startswith("part_") for o in S.objects) else (False,):
        if state:
            rest(True)
        cen = np.zeros((total, 3), "f4")
        for o in MESH():
            c = arr(o.data.polygons, "center", 3)
            M = np.array(o.matrix_world)
            cen[o["first"] : o["first"] + len(c)] = c @ M[:3, :3].T + M[:3, 3]
        for i, (p, to, fov) in enumerate(views()):
            if state and np.linalg.norm(p - views()[0][0]) > 1.6:
                continue
            cam = look.camera(p, to, fov)
            f = str(WORK / "id.exr")
            S.render.filepath = f
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(f, check_existing=False)
            px = np.empty(len(im.pixels), "f4")
            im.pixels.foreach_get(px)
            bpy.data.images.remove(im)
            px = px.reshape(-1, 4)
            on = px[:, 2] > 0.5
            ids = (px[on, 0].round() + px[on, 1].round()).astype("i8")
            back = px[on, 2] > 1.5
            wrong += np.bincount(ids[back & (ids < total)], minlength=total).astype("i4")
            ids = ids[ids < total]
            n = np.bincount(ids, minlength=total)
            hits += n.astype("i4")
            d = np.linalg.norm(cen - np.array(C @ V(p.tolist())), axis=1)
            fpx = FOCAL / math.tan(math.radians(min(fov, 45)) / 2)
            near = np.maximum(near, np.where(n > 0, np.minimum(fpx / np.maximum(d, 0.25), 1e9 if i < len(views()) - 2 else 260), 0))
        if state:
            rest(False)
    np.savez(WORK / "seen.npz", near=near, hits=hits)
    rows = sorted(
        (
            (
                int(wrong[o["first"] : o["first"] + len(o.data.polygons)].sum()),
                int(hits[o["first"] : o["first"] + len(o.data.polygons)].sum()),
                o.name,
            )
            for o in MESH()
        ),
        reverse=True,
    )
    print("INFO seen from the wrong side", [q for q in rows if q[0] > 40][:24])
    print("SEEN", int((hits > 0).sum()), "of", total, "faces", f"{time.time() - T0:.1f}s")


def islands(me, uv):
    """Number of the UV island of every polygon: neighbours share an edge with the same coordinates on both sides."""
    ev = arr(me.loops, "edge_index", 1, "i4")
    vi = arr(me.loops, "vertex_index", 1, "i4")
    st = arr(me.polygons, "loop_start", 1, "i4")
    tot = arr(me.polygons, "loop_total", 1, "i4")
    n = len(st)
    pol = np.repeat(np.arange(n), tot)
    nxt = np.arange(len(vi)) + 1
    last = st + tot - 1
    nxt[last] = st
    q = np.round(uv * 8192).astype("i8")
    a_, b_ = np.arange(len(vi)), nxt
    sw = vi[a_] > vi[b_]
    a2, b2 = np.where(sw, b_, a_), np.where(sw, a_, b_)
    key = np.stack([ev, q[a2, 0], q[a2, 1], q[b2, 0], q[b2, 1]], 1)
    o = np.lexsort(key.T[::-1])
    k = key[o]
    same = (k[1:] == k[:-1]).all(1)
    A, B = pol[o[1:][same]], pol[o[:-1][same]]
    lab = np.arange(n)
    while True:
        m = np.minimum(lab[A], lab[B])
        new = lab.copy()
        np.minimum.at(new, A, m)
        np.minimum.at(new, B, m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    return np.unique(lab, return_inverse=True)[1]


def shelf(w, h, W, H, pad):
    """Rectangles in rows, highest first; what is left over each row's shorter pieces is filled before opening another."""
    n = len(w)
    x, y = np.zeros(n), np.zeros(n)
    order = np.argsort(-h, kind="stable")
    free = []
    top = 0.0
    for i in order:
        a_, b_ = w[i] + pad[i] * 2, h[i] + pad[i] * 2
        best = None
        for j, f in enumerate(free):
            if f[2] >= a_ and f[3] >= b_ and (best is None or f[3] < free[best][3]):
                best = j
        if best is None:
            if top + b_ > H:
                return None
            free.append([0.0, top, W, b_])
            top += b_
            best = len(free) - 1
        f = free[best]
        x[i], y[i] = f[0] + pad[i], f[1] + pad[i]
        over = f[3] - b_
        if over > 4:
            free.append([f[0], f[1] + b_, a_, over])
        f[0] += a_
        f[2] -= a_
        if f[2] < 3:
            free.pop(best)
        if len(free) > 400:
            free.sort(key=lambda q: -q[2] * q[3])
            del free[300:]
    return x, y


def kept(me, seen):
    """Faces that go into the game: what an eye met, and one ring more."""
    pol = np.repeat(np.arange(len(me.polygons)), arr(me.polygons, "loop_total", 1, "i4"))
    vi = arr(me.loops, "vertex_index", 1, "i4")
    touch = np.zeros(len(me.vertices), bool)
    touch[vi[seen[pol]]] = True
    near = np.zeros(len(me.polygons), "i4")
    np.add.at(near, pol, touch[vi])
    return seen | (near >= 2)


def whole(o):
    """What keeps all its faces: the things that move, and the shell, or a step to the side opens a hole in the floor."""
    return (
        bool(o.get("shell"))
        or o.name.startswith(("part_", "fan_"))
        and not o.name.startswith("part_board")
        or str(o.get("under", "")).startswith("part_")
        or bool(o.get("node"))
    )


def pack():
    Z = np.load(WORK / "seen.npz")
    near, hits = Z["near"], Z["hits"]
    room = S["room"]
    first = {}
    if any("light" in o.data.uv_layers for o in MESH()):
        raise SystemExit("Error: laid out already, the copies no longer share a mesh. Start again from prep.")
    for o in MESH():
        first.setdefault(o.data.name, []).append(o)
    data = {}
    for name, users in first.items():
        me = users[0].data
        g = group(users[0])
        own = me.uv_layers.get("UVMap")
        foreign = any(m and m.get("aged") for m in me.materials)
        for n_ in ("atlas", "light"):
            if n_ in me.uv_layers:
                me.uv_layers.remove(me.uv_layers[n_])
        if not own:
            own = me.uv_layers.new(name="UVMap")
        me.uv_layers.new(name="atlas")
        if not foreign:  # my own solids: flat faces unfold by themselves
            o = users[0]
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            me.uv_layers.active = me.uv_layers["atlas"]
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode="OBJECT")
            uv = arr(me.uv_layers["atlas"].uv, "vector", 2)
        else:
            uv = arr(me.uv_layers["UVMap"].uv, "vector", 2)
        data[name] = dict(uv=uv, isl=islands(me, uv), users=users, g=g, me=me)
    print("INFO unfolded", f"{time.time() - T0:.1f}s")
    boxes = []
    lights = []
    for name, d in data.items():
        me, uv, isl = d["me"], d["uv"], d["isl"]
        st, tot = arr(me.polygons, "loop_start", 1, "i4"), arr(me.polygons, "loop_total", 1, "i4")
        area = arr(me.polygons, "area", 1)
        li = np.repeat(isl, tot)
        n = isl.max() + 1
        scale = max(abs(v) for v in d["users"][0].matrix_world.to_scale())
        me.calc_loop_triangles()
        tr = arr(me.loop_triangles, "loops", 3, "i4")
        tp = arr(me.loop_triangles, "polygon_index", 1, "i4")
        u = uv[tr]
        ua = np.abs((u[:, 1, 0] - u[:, 0, 0]) * (u[:, 2, 1] - u[:, 0, 1]) - (u[:, 2, 0] - u[:, 0, 0]) * (u[:, 1, 1] - u[:, 0, 1])) / 2
        A3 = np.bincount(isl, area, n) * scale**2
        AU = np.bincount(isl[tp], ua, n)
        k = np.sqrt(A3 / np.maximum(AU, 1e-14))
        k = np.where(AU < 1e-13, 0, k)
        use = np.zeros(n, bool)
        for o in d["users"]:
            ok = np.ones(len(isl), bool) if whole(o) else kept(me, hits[o["first"] : o["first"] + len(isl)] > 0)
            w = np.bincount(isl[ok], minlength=n) > 0
            d.setdefault("use", []).append(w)
            use |= w
        k = np.where(use, k, 0)
        lo = np.full((n, 2), 1e9)
        hi = np.full((n, 2), -1e9)
        np.minimum.at(lo, li, uv)
        np.maximum.at(hi, li, uv)
        d.update(li=li, lo=lo, k=k, wh=(hi - lo) * k[:, None])
        dens = np.zeros(n)
        per = []
        for o in d["users"]:
            f = o["first"]
            ne, hi_ = near[f : f + len(isl)], hits[f : f + len(isl)]
            best = np.zeros(n)
            np.maximum.at(best, isl, np.where(hi_ > 0, ne, 0))
            per.append(best)
            dens = np.maximum(dens, best)
        boost = d["users"][0].get("sharp", 1.0)
        d["dens"] = np.where(dens > 0, np.maximum(dens * boost, 60), d["users"][0].get("least", 10))
        d["per"] = per
    fit = {}
    for g in ("room", "hero"):
        L = [(n, i) for n, d in data.items() if d["g"] == g for i in range(len(d["k"])) if d["k"][i] > 0]
        if not L:
            continue
        w = np.array([data[n]["wh"][i][0] * data[n]["dens"][i] for n, i in L])
        h = np.array([data[n]["wh"][i][1] * data[n]["dens"][i] for n, i in L])
        rot = h > w
        w, h = np.where(rot, h, w), np.where(rot, w, h)
        sz = sheet(g)
        lo, hi = 0.05, 3.0
        got = None
        for _ in range(9):
            mid = (lo + hi) / 2
            pad = np.where(h * mid < 6, 1.0, np.where(h * mid < 40, 1.6, 4.0))
            q = shelf(np.ceil(w * mid), np.ceil(h * mid), sz, sz, pad) if (w * mid).max() < sz - 8 else None
            if q:
                lo, got = mid, (mid, q)
            else:
                hi = mid
        s_, (x, y) = got
        use = {}
        for j, (n, i) in enumerate(L):
            use[n] = use.get(n, 0) + w[j] * h[j] * s_ * s_ / sz / sz
        print(
            "INFO share",
            g,
            " ".join(f"{k}:{v:.3f}" for k, v in sorted(use.items(), key=lambda q: -q[1])[:26]),
            "sum",
            round(sum(use.values()), 2),
        )
        print("ATLAS", g, len(L), "islands, scale", round(s_, 3), "of screen pixels", f"{time.time() - T0:.1f}s")
        fit[g] = s_
        for j, (n, i) in enumerate(L):
            data[n]["size"] = sz
            data[n].setdefault("at", {})[i] = (x[j], y[j], rot[j], s_ * data[n]["dens"][i], sz)
    for name, d in data.items():
        if "at" not in d:  # nobody sees it: folded into a point, or its raw unfolding would paint over everybody else
            d["me"].uv_layers["atlas"].uv.foreach_set("vector", np.zeros(len(d["me"].loops) * 2, "f4"))
            print("INFO never seen", name)
            continue
        n = len(d["k"])
        at = np.array([d["at"].get(i, (0, 0, 0, 0, d["size"])) for i in range(n)], "f8")
        q = (d["uv"] - d["lo"][d["li"]]) * (d["k"] * at[:, 3])[d["li"]][:, None]
        r = at[:, 2].astype(bool)[d["li"]]
        q = np.where(r[:, None], q[:, ::-1], q)
        q = (q + at[d["li"], :2] + 0.5) / at[0, 4]
        d["me"].uv_layers["atlas"].uv.foreach_set("vector", q.astype("f4").ravel())
    # light: every copy has its own, coarser and never mirrored
    LW, LH = LIGHT[room]
    L = []
    for name, d in data.items():
        for c, o in enumerate(d["users"]):
            if group(o) == "none" or moves(o) or o.get("under"):
                continue
            for i in range(len(d["k"])):
                if not d["use"][c][i] or d["k"][i] <= 0:
                    continue
                v = d["per"][c][i] * o.get("sharp", 1.0) * o.get("sharp_light", 1.0)
                L.append((name, c, i, max(v, 5 if v == 0 else 120)))
    w = np.array([data[n]["wh"][i][0] * v for n, c, i, v in L])
    h = np.array([data[n]["wh"][i][1] * v for n, c, i, v in L])
    rot = h > w
    w, h = np.where(rot, h, w), np.where(rot, w, h)
    lo, hi = 0.005, 1.0
    got = None
    for _ in range(9):
        mid = (lo + hi) / 2
        q = shelf(np.ceil(w * mid) + 1, np.ceil(h * mid) + 1, LW, LH, np.where(h * mid < 5, 0.5, 1.0)) if (w * mid).max() < LW - 4 else None
        if q:
            lo, got = mid, (mid, q)
        else:
            hi = mid
    s_, (x, y) = got
    print("ATLAS light", len(L), "islands, scale", round(s_, 4), f"{time.time() - T0:.1f}s")
    place = {}
    for j, (n, c, i, v) in enumerate(L):
        place.setdefault((n, c), {})[i] = (x[j], y[j], rot[j], v * s_, np.ceil(w[j] * s_), np.ceil(h[j] * s_))
    for (n, c), p in place.items():
        d = data[n]
        o = d["users"][c]
        me = o.data
        if len(d["users"]) > 1:
            me = o.data = d["me"].copy()
        at = np.array([p.get(i, (0, 0, 0, 0, 0, 0)) for i in range(len(d["k"]))], "f8")
        size = d["wh"] * at[:, 3:4]
        size = np.where(at[:, 2:3] > 0, size[:, ::-1], size)
        q = (d["uv"] - d["lo"][d["li"]]) * (d["k"] * at[:, 3])[d["li"]][:, None]
        q = np.where(at[d["li"], 2:3] > 0, q[:, ::-1], q)
        q = q / np.maximum(size, 1e-6)[d["li"]]
        q = np.clip(q, 0, 1) * at[d["li"], 4:6] + at[d["li"], :2] + 0.5
        me.uv_layers.new(name="light").uv.foreach_set("vector", (q / (LW, LH)).astype("f4").ravel())
    # what moves carries its own small picture of light
    M = [
        o
        for o in MESH()
        if o.name.startswith(("part_", "fan_", "cables"))
        and group(o) != "none"
        and "fan" not in str(o.get("under", ""))
        and (o.name in ("cables",) or o.name.startswith("part_") or str(o.get("under", "")).startswith("part_"))
    ] + [o for o in MESH() if o.get("node") and group(o) != "none"]
    L = []
    for o in M:
        d = next(d for d in data.values() if o in d["users"])
        [L.append((o.name, i, d)) for i in range(len(d["k"]))]
    if L:
        w = np.array([d["wh"][i][0] * d["dens"][i] for _, i, d in L])
        h = np.array([d["wh"][i][1] * d["dens"][i] for _, i, d in L])
        rot = h > w
        w, h = np.where(rot, h, w), np.where(rot, w, h)
        lo, hi = 0.005, 1.0
        for _ in range(9):
            mid = (lo + hi) / 2
            q = shelf(np.ceil(w * mid) + 1, np.ceil(h * mid) + 1, 768, 768, np.full(len(w), 0.5)) if (w * mid).max() < 760 else None
            if q:
                lo, got = mid, (mid, q)
            else:
                hi = mid
        s_, (x, y) = got
        print("ATLAS moving light", len(L), "islands, scale", round(s_, 4))
        by = {}
        for j, (n, i, d) in enumerate(L):
            by.setdefault(n, (d, {}))[1][i] = (x[j], y[j], rot[j], d["dens"][i] * s_, np.ceil(w[j] * s_), np.ceil(h[j] * s_))
        for n, (d, p) in by.items():
            at = np.array([p[i] for i in range(len(d["k"]))], "f8")
            size = d["wh"] * at[:, 3:4]
            size = np.where(at[:, 2:3] > 0, size[:, ::-1], size)
            q = (d["uv"] - d["lo"][d["li"]]) * (d["k"] * at[:, 3])[d["li"]][:, None]
            q = np.where(at[d["li"], 2:3] > 0, q[:, ::-1], q)
            q = np.clip(q / np.maximum(size, 1e-6)[d["li"]], 0, 1) * at[d["li"], 4:6] + at[d["li"], :2] + 0.5
            me = S.objects[n].data
            me.uv_layers.new(name="light").uv.foreach_set("vector", (q / 768).astype("f4").ravel())
    for o in MESH():
        o["lead"] = int(o in [u[0] for u in first.values()])
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True)


def boxed(o):
    """True if a photographed surface is laid on this object by its own axes, which a join would turn."""
    r = o.matrix_world.to_3x3()
    r.normalize()
    q = CI.to_3x3() @ r @ C.to_3x3()
    same = all(abs(q[i][j] - (i == j)) < 1e-4 for i in range(3) for j in range(3))
    return not same and any(
        m and m.use_nodes and any(n.type == "TEX_IMAGE" and n.projection == "BOX" for n in m.node_tree.nodes) for m in o.data.materials
    )


def join(out):
    """The materials of an object read its own axes and its own chance: both are written on the points before the join."""
    hits = np.load(WORK / "seen.npz")["hits"]
    for t in [m.node_tree for m in bpy.data.materials if m.use_nodes] + list(bpy.data.node_groups):
        for n in list(t.nodes):
            if n.type not in ("TEX_COORD", "OBJECT_INFO"):
                continue
            q = t.nodes.new("ShaderNodeAttribute")
            q.attribute_name = "own_co" if n.type == "TEX_COORD" else "own_chance"
            k, w = ("Object", "Vector") if n.type == "TEX_COORD" else ("Random", "Fac")
            for l in list(n.outputs[k].links):
                t.links.new(q.outputs[w], l.to_socket)
    R = random.Random(1)
    still = {"room": [], "desk": [], "boxed": []}
    for o in MESH():
        me = o.data
        fixed = not (moves(o) or o.get("under") or o.name in ("cables", "screen") or group(o) == "none")
        if me.users > 1:
            f, l = o["first"], o.get("lead")
            me = o.data = me.copy()
        n = len(me.vertices)
        q = me.attributes.new("own_co", "FLOAT_VECTOR", "POINT")
        q.data.foreach_set("vector", arr(me.vertices, "co", 3).ravel())
        q = me.attributes.new("own_chance", "FLOAT", "POINT")
        q.data.foreach_set("value", np.full(n, R.random(), "f4"))
        f = o["first"]
        q = me.attributes.new("seen", "INT", "FACE")
        q.data.foreach_set("value", ((hits[f : f + len(me.polygons)] > 0) | whole(o)).astype("i4"))
        for a_ in ("face_id",):
            if a_ in me.attributes:
                me.attributes.remove(me.attributes[a_])
        if fixed:
            still["desk" if group(o) == "hero" else "boxed" if boxed(o) else "room"].append(o)
    for k in ("room", "desk"):
        if not still[k]:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        [o.select_set(True) for o in still[k]]
        base = next((o for o in still[k] if boxed(o) is False and all(abs(v) < 1e-6 for v in o.matrix_world.translation)), still[k][0])
        bpy.context.view_layer.objects.active = base
        bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.name = k
        o["still"] = 1
        o["lead"] = 1
        o["atlas"] = "hero" if k == "desk" else "room"
    clear_ = [
        o for o in MESH() if group(o) == "none" and all(m and m.name.startswith("glass_") for m in o.data.materials)
    ]  # everything one sees through, in one piece
    if clear_:
        bpy.ops.object.select_all(action="DESELECT")
        [o.select_set(True) for o in clear_]
        bpy.context.view_layer.objects.active = clear_[0]
        len(clear_) > 1 and bpy.ops.object.join()
        bpy.context.view_layer.objects.active.name = "glasses"
    for o in still["boxed"]:
        o["still"] = 1
    print("INFO still", {k: len(v) for k, v in still.items()}, "left", [o.name for o in MESH()][:60])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)
    print("DONE", f"{time.time() - T0:.1f}s")


def target(img):
    for m in bpy.data.materials:
        if not m.use_nodes:
            m.use_nodes = True
        N = m.node_tree.nodes
        n = N.get("__bake") or N.new("ShaderNodeTexImage")
        n.name = "__bake"
        n.image = img
        [x.select and setattr(x, "select", False) for x in N]
        n.select = True
        N.active = n


def covers(o):
    """Share of the atlas that an object fills: the measure of how long its bake takes."""
    me = o.data
    me.calc_loop_triangles()
    u = arr(me.uv_layers["atlas"].uv, "vector", 2)[arr(me.loop_triangles, "loops", 3, "i4")]
    return float(
        np.abs((u[:, 1, 0] - u[:, 0, 0]) * (u[:, 2, 1] - u[:, 0, 1]) - (u[:, 2, 0] - u[:, 0, 0]) * (u[:, 1, 1] - u[:, 0, 1])).sum() / 2
    )


def bake(g, what, spp, part="0/1", draft=False):
    look.cycles(spp, False)
    S.cycles.use_adaptive_sampling = False
    sz = sheet(g) // (2 if draft else 1)
    i, n = map(int, part.split("/"))
    piles = [[0.0, []] for _ in range(n)]
    for c, o in sorted(
        ((covers(o), o) for o in MESH() if group(o) == g and o.get("lead") and "atlas" in o.data.uv_layers), key=lambda q: -q[0]
    ):
        p = min(piles, key=lambda q: q[0])
        p[0] += c
        p[1].append(o)
    objs = piles[i][1]
    for t in bpy.data.node_groups:
        for q in t.nodes:
            if q.type == "AMBIENT_OCCLUSION":
                q.samples = 5
    if what != "normal":
        for m in bpy.data.materials:
            T = m.node_tree
            p = next((n for n in T.nodes if n.type == "BSDF_PRINCIPLED"), None) if T else None
            if not p:
                continue
            e = T.nodes.new("ShaderNodeEmission")
            out = next(n for n in T.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
            src = lambda k: p.inputs[k].links[0].from_socket if p.inputs[k].links else p.inputs[k].default_value

            def give(sock, v):
                T.links.new(v, sock) if isinstance(v, bpy.types.NodeSocket) else setattr(sock, "default_value", v)

            if what == "colour":
                give(e.inputs[0], src("Base Color"))
            else:
                c = T.nodes.new("ShaderNodeCombineXYZ")
                ao = T.nodes.new("ShaderNodeAmbientOcclusion")
                ao.samples = 6
                ao.only_local = True
                ao.inputs["Distance"].default_value = 0.05 if g == "room" else 0.014
                nrm = p.inputs["Normal"]
                nrm.links and T.links.new(nrm.links[0].from_socket, ao.inputs["Normal"])
                T.links.new(ao.outputs["AO"], c.inputs[0])
                give(c.inputs[1], src("Roughness"))
                give(c.inputs[2], src("Metallic"))
                T.links.new(c.outputs[0], e.inputs[0])
            T.links.new(e.outputs[0], out.inputs["Surface"])
    img = bpy.data.images.new("out", sz, sz, float_buffer=True, alpha=True, is_data=True)
    target(img)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_render = False
        o.select_set(True)
        o.data.uv_layers.active = o.data.uv_layers["atlas"]
    bpy.context.view_layer.objects.active = objs[0]
    k = dict(margin=0, use_clear=True)
    t = time.time()
    if what == "normal":
        bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", uv_layer="atlas", **k)
    else:
        bpy.ops.object.bake(type="EMIT", uv_layer="atlas", **k)
    v = np.empty(sz * sz * 4, "f4")
    img.pixels.foreach_get(v)
    v = v.reshape(sz, sz, 4)[::-1]
    on = v[..., 3:] > 0.5
    v = v[..., :3]
    if what == "colour":
        v = np.clip(v, 0.02, 0.85)
        v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    np.save(WORK / f"{g}_{what}_{i}.npy", np.dstack([(np.clip(v, 0, 1) * 255 + 0.5).astype("u1"), on.astype("u1") * 255]))
    print("BAKE", g, what, part, f"{time.time() - t:.1f}s of {time.time() - T0:.1f}")


# ---------------------------------------------------------------- light
def lamp_only(which):
    """Irradiance: bare geometry, true colours for the bounces, no metal (which has no diffuse light to show)."""
    import lamps

    lamps.light(S["room"], {which: 1.0})
    S.cycles.max_bounces = 8
    S.cycles.diffuse_bounces = 6
    S.cycles.use_adaptive_sampling = False
    S.cycles.sample_clamp_indirect = 4
    S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
    for m in bpy.data.materials:
        p = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
        if not p:
            continue
        for k in ("Metallic", "Normal", "Specular IOR Level"):
            [m.node_tree.links.remove(l) for l in list(p.inputs[k].links)]
        p.inputs["Metallic"].default_value = 0
        p.inputs["Specular IOR Level"].default_value = 0.2


def shine(objs, w, h, uv="light", what={"DIRECT", "INDIRECT"}):
    """Irradiance / pi of these objects on one sheet: h x w x 4, the last is where something is."""
    img = bpy.data.images.new("light", w, h, float_buffer=True, alpha=True, is_data=True)
    target(img)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_render = False
        o.select_set(True)
        o.data.uv_layers.active = o.data.uv_layers[uv]
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type="DIFFUSE", pass_filter=set(what), uv_layer=uv, margin=0, use_clear=True)
    v = np.empty(w * h * 4, "f4")
    img.pixels.foreach_get(v)
    bpy.data.images.remove(img)
    return v.reshape(h, w, 4)[::-1].copy()


def parted(objs, w, h):
    """Everything a lamp does, and the same without what comes straight from the sun: where somebody stands in its way the second one is what is left. None where there is no sun."""
    L = [o for o in S.objects if o.type == "LIGHT"]
    suns = [o for o in L if o.data.type == "SUN"]
    if not suns:
        return shine(objs, w, h), None
    rest = shine(objs, w, h, what={"INDIRECT"})
    only(suns, False)
    sky = shine(objs, w, h, what={"DIRECT"})
    only(suns, True)
    only([o for o in L if o not in suns], False)
    sun = shine(objs, w, h, what={"DIRECT"})
    only(L, True)
    rest[..., :3] += sky[..., :3]
    full = rest.copy()
    full[..., :3] += sun[..., :3]
    return full, rest


def pieces():
    return [o for o in MESH() if o.name.startswith("part_") or str(o.get("under", "")).startswith("part_")]


def only(objs, on):
    for o in objs:
        o.hide_render = not on


def light(which, spp, seed):
    look.cycles(spp, False)
    S.cycles.seed = seed
    lamp_only(which)
    only(pieces() + [o for o in MESH() if o.name in ("cables", "ball")], False)
    objs = [o for o in MESH() if o.get("still")]
    W, H = LIGHT[S["room"]]
    t = time.time()
    v, dim = parted(objs, W, H)
    np.save(WORK / f"light_{which}_{seed}.npy", v.astype("f2"))
    dim is not None and np.save(WORK / f"light_{which}shade_{seed}.npy", dim.astype("f2"))
    print("BAKE light", which, seed, f"{time.time() - t:.1f}s of {time.time() - T0:.1f}", "mean", float(v[..., :3][v[..., 3] > 0.5].mean()))


SMALL = 512
DIRS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def probes(points):
    """A speck of six white faces for every point: what falls on each is what a body there would get from that side."""
    P, F, U = [], [], []
    n = len(points)
    for i, p in enumerate(points):
        for j, d in enumerate(DIRS):
            d = V(d)
            a = d.orthogonal().normalized()
            b = d.cross(a)
            k = len(P)
            h = 0.004
            P += [C @ (V(p) + (d + a * x + b * y) * h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            F.append((k, k + 1, k + 2, k + 3))
            U += [((j * 4 + x) / 24, (i * 4 + y) / (n * 4)) for x, y in ((0, 0), (4, 0), (4, 4), (0, 4))]
    me = bpy.data.meshes.new("probes")
    me.from_pydata(P, [], F)
    me.uv_layers.new(name="light").uv.foreach_set("vector", np.array(U, "f4").ravel())
    m = bpy.data.materials.new("white")
    m.use_nodes = True
    me.materials.append(m)
    o = bpy.data.objects.new("probes", me)
    S.collection.objects.link(o)
    return o


def soft_points():
    """Two heights over every useful point; a point on a table keeps its own, close to it."""
    E = {o.name: o for o in S.objects if o.type == "EMPTY"}
    out = []
    for n in sorted(k for k in E if k.startswith(("stand_", "sit_", "soft_"))):
        p = CI @ E[n].matrix_world.translation
        out.append((n, [p.x, 0, p.z], (max(0.6, p.y + 0.12), 1.8)))
    return out


def outside(o, w, h):
    """Texels of the light sheet that belong to the outside of the door, with the door down."""
    was = o.matrix_world.copy()
    o.matrix_world = pose((0, 1.16, 0.1))
    bpy.context.view_layer.update()
    me = o.data
    me.calc_loop_triangles()
    n = arr(me.polygons, "normal", 3) @ np.array((CI @ o.matrix_world).to_3x3()).T
    o.matrix_world = was
    bpy.context.view_layer.update()
    tri = arr(me.loop_triangles, "loops", 3, "i4")
    out = n[arr(me.loop_triangles, "polygon_index", 1, "i4")][:, 2] < -0.3
    uv = arr(me.uv_layers["light"].uv, "vector", 2)[tri[out]] * (w, h)
    uv[..., 1] = h - uv[..., 1]
    mask = np.zeros((h, w), bool)
    for t in uv:
        lo, hi = np.floor(t.min(0) - 1).astype(int).clip(0), np.ceil(t.max(0) + 1).astype(int)
        x, y = np.meshgrid(np.arange(lo[0], min(hi[0], w)) + 0.5, np.arange(lo[1], min(hi[1], h)) + 0.5)
        a, b, c = t
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9 or not x.size:
            continue
        e = lambda p, q: ((q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0])) / d
        mask[lo[1] : lo[1] + x.shape[0], lo[0] : lo[0] + x.shape[1]] |= (e(a, b) > -0.02) & (e(b, c) > -0.02) & (e(c, a) > -0.02)
    return mask


STREET = 0.3  # the lamp that plays the sky is made for the room: on the wall outside there is about a third of it


def shut(o, light, w, h):
    """The outside of the up-and-over door is seen only while it is down: its light is taken there, the inside keeps that of the open door."""
    mask = outside(o, w, h)
    was = o.matrix_world.copy()
    o.matrix_world = pose((0, 1.16, 0.1))
    bpy.context.view_layer.update()
    v = shine([o], w, h)
    o.matrix_world = was
    bpy.context.view_layer.update()
    mask &= v[..., 3] > 0.5
    light[mask] = v[mask] * (STREET, STREET, STREET, 1)
    print("INFO door shut", int(mask.sum()), "texels", float(light[mask][:, :3].mean()) if mask.any() else None)
    return light


def small(which, spp):
    look.cycles(spp, False)
    lamp_only(which)
    P = pieces()
    wires = [o for o in MESH() if o.name == "cables"]
    lit = [o for o in P + wires + [o for o in MESH() if o.get("node")] if "light" in o.data.uv_layers]
    t = time.time()
    out = {}
    if P:
        late = ("part_cooler", "part_memory", "part_graphics")
        first = [o for o in P if not (o.name.startswith(late) or str(o.get("under", "")).startswith(late))]
        second = [o for o in P if o not in first]
        out["all"] = shine(lit, SMALL, SMALL)
        [shut(o, out["all"], SMALL, SMALL) for o in lit if o.name == "door"]
        only(second + wires, False)
        out["alone"] = shine([o for o in lit if o in first], SMALL, SMALL)
        only(second, True)
        rest(True)
        out["rest"] = shine([o for o in lit if o in P], SMALL, SMALL)
        # the shade of each piece: the same sheet of air just over the bench, with the piece and without
        only(P, False)
        S.view_layers[0].update()
        boxes = {}
        q = pad(P)
        out["bare"] = shine([q], 384, 256)
        for i, n in enumerate(sorted({o.name for o in P if o.name.startswith("part_") and not o.get("under")})):
            mine = [o for o in P if o.name == n or str(o.get("under", "")) == n]
            only(mine, True)
            v = shine([q], 384, 256)
            out["shade_" + n[5:]] = v[(i // 3) * 128 : (i // 3) * 128 + 128, (i % 3) * 128 : (i % 3) * 128 + 128]
            only(mine, False)
        bpy.data.objects.remove(q)
        only(P, False)
        rest(False)
    elif lit:
        out["all"], dim = parted(lit, SMALL, SMALL)
        if dim is not None:
            out["allshade"] = dim
    pts = soft_points()
    q = probes([(p[0], y, p[2]) for _, p, hs in pts for y in hs])
    n = len(pts) * 2
    S.cycles.samples = max(spp, 512)
    v = shine([q], 24, n * 4)[::-1, :, 0].reshape(n, 4, 6, 4)[:, 1:3, :, 1:3].mean((1, 3)) * math.pi
    out["soft"] = v
    np.savez(WORK / f"small_{which}.npz", **out)
    json.dump([[n, p, list(h)] for n, p, h in pts], open(WORK / "soft.json", "w"))
    print("BAKE small", which, f"{time.time() - t:.1f}s of {time.time() - T0:.1f}")
    [print("INFO soft", which, p[0], np.round(v[i * 2], 3).tolist(), np.round(v[i * 2 + 1], 3).tolist()) for i, p in enumerate(pts)]


def pad(P):
    """One patch of air for every piece at rest, a hair over what lies under it, all on one sheet of 3 x 2."""
    names = sorted({o.name for o in P if o.name.startswith("part_") and not o.get("under")})
    V_, F, U, info = [], [], [], {}
    for i, n in enumerate(names):
        co = np.concatenate(
            [
                (lambda M, c: c @ M[:3, :3].T + M[:3, 3])(np.array(CI @ o.matrix_world), arr(o.data.vertices, "co", 3))
                for o in P
                if o.name == n or str(o.get("under", "")) == n
            ]
        )
        lo, hi = co.min(0), co.max(0)
        c = (lo + hi) / 2
        r = max(hi[0] - lo[0], hi[2] - lo[2]) / 2 + 0.10
        y = S.get("top", 0.86) + 0.0022
        k = len(V_)
        V_ += [C @ V(c[0] + a * r, y, c[2] + b * r) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        F.append((k, k + 1, k + 2, k + 3))
        cx, cy = i % 3, i // 3
        U += [((cx + a) / 3, 1 - (cy + b) / 2) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))]
        info[n[5:]] = [float(c[0]), float(y), float(c[2]), float(r)]
    me = bpy.data.meshes.new("pad")
    me.from_pydata(V_, [], F)
    me.uv_layers.new(name="light").uv.foreach_set("vector", np.array(U, "f4").ravel())
    m = bpy.data.materials.new("white")
    m.use_nodes = True
    me.materials.append(m)
    o = bpy.data.objects.new("pad", me)
    S.collection.objects.link(o)
    json.dump(info, open(WORK / "pad.json", "w"))
    return o


def grow(v, on, n=6):
    """Lets the light run over the edges of its island."""
    v, on = v.copy(), on.copy()
    for _ in range(n):
        acc, cnt = np.zeros_like(v), np.zeros(on.shape, "f4")
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            q, m = np.roll(v, (dy, dx), (0, 1)), np.roll(on, (dy, dx), (0, 1))
            acc += q * m[..., None]
            cnt += m
        new = ~on & (cnt > 0)
        v[new] = acc[new] / cnt[new][:, None]
        on |= new
    return v


def denoise(v):
    """Open Image Denoise, through the compositor."""
    h, w = v.shape[:2]
    im = bpy.data.images.new("noisy", w, h, float_buffer=True, alpha=True, is_data=True)
    im.pixels.foreach_set(np.dstack([v, np.ones((h, w), "f4")])[::-1].astype("f4").ravel())
    s = bpy.data.scenes.new("comp")
    s.use_nodes = True
    T = s.node_tree
    T.nodes.clear()
    a_, d, c = T.nodes.new("CompositorNodeImage"), T.nodes.new("CompositorNodeDenoise"), T.nodes.new("CompositorNodeComposite")
    a_.image = im
    d.use_hdr = True
    T.links.new(a_.outputs[0], d.inputs[0])
    T.links.new(d.outputs[0], c.inputs[0])
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = "Raw"
    s.render.engine = "BLENDER_WORKBENCH"
    s.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(s.camera)
    f = str(WORK / "clean.exr")
    s.render.filepath = f
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_depth = "32"
    s.render.image_settings.exr_codec = "NONE"
    bpy.ops.render.render(write_still=True, scene=s.name)
    q = bpy.data.images.load(f, check_existing=False)
    out = np.empty(w * h * 4, "f4")
    q.pixels.foreach_get(out)
    bpy.data.images.remove(q)
    bpy.data.scenes.remove(s)
    return out.reshape(h, w, 4)[::-1, :, :3].copy()


def exr(path, v):
    h, w = v.shape[:2]
    im = bpy.data.images.new("x", w, h, float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.dstack([v, np.ones((h, w))])[::-1].astype("f4").ravel())
    im.file_format = "OPEN_EXR"
    im.filepath_raw = str(path)
    im.save()
    bpy.data.images.remove(im)


def clean():
    """Three lamps in three channels, times pi."""
    out, K = {}, ("bulb", "screen", "day")
    parts = [sorted(WORK.glob(f"light_{k}_*.npy")) for k in K]
    sheets = [np.mean([np.load(f).astype("f4") for f in p], 0) for p in parts]
    on = sheets[0][..., 3] > 0.5
    for v in sheets:
        v[~np.isfinite(v)] = 0
    v = np.dstack([q[..., 0] for q in sheets]) * math.pi
    v = grow(v, on, 5)
    v = np.dstack([denoise(np.repeat(v[..., i : i + 1], 3, 2))[..., 0] for i in range(3)])
    out["still"] = np.maximum(v, 0)
    Z = [np.load(WORK / f"small_{k}.npz") for k in K]
    for k in ("all", "alone", "rest"):
        if k in Z[0].files:
            q = np.dstack([z[k][..., 0] for z in Z]) * math.pi
            q = grow(q, Z[0][k][..., 3] > 0.5, 5)
            out[k] = np.maximum(np.dstack([denoise(np.repeat(q[..., i : i + 1], 3, 2))[..., 0] for i in range(3)]), 0)
    # the light of day without the sun is all bounces: half as many points hold it
    half = lambda v: v.reshape(v.shape[0] // 2, 2, v.shape[1] // 2, 2).mean((1, 3))
    dim = lambda q, on: half(np.maximum(denoise(grow(np.repeat(np.nan_to_num(q[..., :1]), 3, 2) * math.pi, on, 5)), 0)[..., 0])
    p = [np.load(f).astype("f4") for f in sorted(WORK.glob("light_dayshade_*.npy"))]
    if p:
        q = np.mean(p, 0)
        out["shade_still"] = dim(q, q[..., 3] > 0.5)
    if "allshade" in Z[2].files:
        q = Z[2]["allshade"]
        out["shade_all"] = dim(q, q[..., 3] > 0.5)
    for k in ("shade_still", "shade_all"):
        k in out and exr(WORK / f"{k}.exr", np.repeat(out[k][..., None], 3, 2))
    if "bare" in Z[0].files:
        w = S["weights"] if "weights" in S else (1, 0.3, 0.6)
        for i, k in enumerate(sorted(k for k in Z[0].files if k.startswith("shade_"))):
            full = sum(a_ * z["bare"][(i // 3) * 128 : (i // 3) * 128 + 128, (i % 3) * 128 : (i % 3) * 128 + 128, 0] for a_, z in zip(w, Z))
            less = sum(a_ * z[k][..., 0] for a_, z in zip(w, Z))
            q = np.where(full > np.percentile(full, 90) * 0.06, 1 - less / np.maximum(full, 1e-5), 0)
            q = np.clip(denoise(np.repeat(np.clip(q, 0, 1)[..., None], 3, 2))[..., 0], 0, 1)
            e = np.minimum(np.arange(128), np.arange(128)[::-1]) / 10
            out[k] = q * np.clip(np.minimum.outer(e, e), 0, 1)
    [out.pop(k, None) for k in ("shade_still", "shade_all")]
    out["soft"] = np.stack([z["soft"] for z in Z], -1)
    np.savez(WORK / "light.npz", **{k: v.astype("f4") for k, v in out.items()})
    for k in ("still", "all", "alone", "rest"):
        k in out and exr(WORK / f"light_{k}.exr", out[k])
    json.dump(
        dict(
            points=[
                [n, p, h, out["soft"][i * 2 : i * 2 + 2].round(4).tolist()]
                for i, (n, p, h) in enumerate(json.load(open(WORK / "soft.json")))
            ]
        ),
        open(WORK / "soft_all.json", "w"),
    )
    print("DONE", {k: v.shape for k, v in out.items()}, "p99", np.percentile(out["still"], 99, axis=(0, 1)).round(2).tolist())


# ---------------------------------------------------------------- out
def faces_out(o, all_=False):
    """Triangles of one object with one vertex for every different corner."""
    me = o.data
    me.calc_loop_triangles()
    tl, tp, tm = (
        arr(me.loop_triangles, "loops", 3, "i4"),
        arr(me.loop_triangles, "polygon_index", 1, "i4"),
        arr(me.loop_triangles, "material_index", 1, "i4"),
    )
    vi = arr(me.loops, "vertex_index", 1, "i4")
    co = arr(me.vertices, "co", 3)
    nr = arr(me.corner_normals, "vector", 3)
    uv = lambda n: arr(me.uv_layers[n].uv, "vector", 2) if n in me.uv_layers else np.zeros((len(vi), 2), "f4")
    if not all_ and "seen" in me.attributes:  # what the eye met, and one ring more
        keep = kept(me, arr(me.attributes["seen"].data, "value", 1, "i4") > 0)
        tl, tm = tl[keep[tp]], tm[keep[tp]]
    if not len(tl):
        return None
    M = (
        np.array(CI @ (o.matrix_world if o.get("still") else Matrix()) @ (Matrix() if o.get("still") else C))
        if o.get("still")
        else np.array(CI.to_4x4())
    )
    R = np.linalg.inv(M[:3, :3]).T
    at = np.array(o.scale) if not o.get("still") else np.ones(3)
    P, N = co * at, nr / at
    P = P @ M[:3, :3].T + M[:3, 3]
    N = N @ R.T
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    first = "UVMap" if group(o) == "none" else "atlas"
    U, L = uv(first), uv("light")
    L = L if group(o) != "none" else L * 0
    c = tl.ravel()
    K = np.column_stack([np.round(P[vi[c]] * 20000), np.round(N[c] * 300), np.round(U[c] * 32768), np.round(L[c] * 32768)]).astype("i4")
    _, ix, inv = np.unique(K, axis=0, return_index=True, return_inverse=True)
    c = c[ix]
    U, L = U[c].copy(), L[c].copy()
    U[:, 1] = 1 - U[:, 1]
    L[:, 1] = 1 - L[:, 1]
    F = inv.reshape(-1, 3).astype("u4")
    flip = np.linalg.det(M[:3, :3]) * np.prod(at) < 0
    col = me.color_attributes.get("Col")
    W = arr(col.data, "color", 4)[c] if col else None
    return dict(
        W=None if W is None else W.astype("f4"),
        P=P[vi[c]].astype("f4"),
        N=N[c].astype("f4"),
        U=U.astype("f4"),
        L=L.astype("f4"),
        F=F[:, ::-1] if flip else F,
        m=tm,
    )


def geometry():
    out, meta = {}, dict(room=S["room"], meshes=[], nodes=[])
    tot = {}
    for o in sorted(MESH(), key=lambda o: o.name):
        q = faces_out(o, group(o) == "none" or (whole(o) and not o.get("still")))  # what was joined already knows which faces it keeps
        if not q:
            print("INFO nobody sees", o.name)
            continue
        lamp = any(m and m.name.startswith("light_") for m in o.data.materials)
        g = "none" if lamp else group(o)
        mats = [m.name.split(".")[0] if m else "solid" for m in o.data.materials] or ["solid"]
        kinds = sorted(set(q["m"].tolist())) if g == "none" else [None]
        for j, k in enumerate(kinds):
            f = q["F"] if k is None else q["F"][q["m"] == k]
            used, inv = np.unique(f, return_inverse=True)
            key = f"m{len(meta['meshes'])}"
            [out.__setitem__(f"{key}/{a_}", np.ascontiguousarray(q[a_][used])) for a_ in "PNULW" if q[a_] is not None]
            out[f"{key}/F"] = inv.astype("u4").reshape(-1, 3)
            m = "solid_" + g if k is None else mats[k]
            b = None
            if k is not None:
                p = o.data.materials[k].node_tree.nodes.get("Principled BSDF")
                b = (
                    [float(v) for v in (p.inputs["Base Color"].default_value[:3])]
                    + [float(p.inputs["Alpha"].default_value), float(p.inputs["Roughness"].default_value)]
                    if p
                    else None
                )
                b = [1, 1, 1, 1, 0.8] if q["W"] is not None else b
            meta["meshes"].append(
                dict(
                    key=key,
                    node=("room" if g == "room" else "desk") if o.get("still") else o.name,
                    mat=m,
                    base=b,
                    still=bool(o.get("still")),
                )
            )
            tot[g] = tot.get(g, 0) + len(f)
        if not o.get("still"):
            up = o.get("under")
            up = up if up and up in S.objects and up != "room" else None
            M = o.matrix_world.copy() if not up else S.objects[up].matrix_world.inverted() @ o.matrix_world
            t, r, _ = (CI @ M @ C).decompose()
            meta["nodes"].append(dict(name=o.name, parent=up, t=list(t), r=[r.x, r.y, r.z, r.w]))
    for o in S.objects:
        if o.type == "EMPTY" and not o.name.startswith("tmp"):
            t, r, _ = (CI @ o.matrix_world @ C).decompose()
            meta["nodes"].append(
                dict(
                    name=o.name,
                    parent=None,
                    t=list(t),
                    r=[r.x, r.y, r.z, r.w],
                    look=list(o["look"]) if "look" in o else None,
                    fov=o.get("fov"),
                )
            )
    raw, at = [], 0  # one file of numbers, and where each of them starts
    for k, v in out.items():
        meta.setdefault("arrays", {})[k] = [at, list(v.shape), v.dtype.str]
        b = v.tobytes()
        raw.append(b)
        at += len(b)
    (WORK / "geometry.bin").write_bytes(b"".join(raw))
    json.dump(meta, open(WORK / "geometry.json", "w"))
    print("INFO triangles", tot, sum(tot.values()))
    print("DONE geometry")


if STEP == "prep":
    prep(a[1])
elif STEP == "see":
    see()
elif STEP == "pack":
    pack()
elif STEP == "join":
    join(a[1])
elif STEP == "bake":
    for i, w in enumerate(a[2].split(",")):
        i and bpy.ops.wm.revert_mainfile()
        S = bpy.context.scene
        bake(a[1], w, int(a[3]) if w != "normal" else 2, a[4], "draft" in a)
elif STEP == "light":
    light(a[1], int(a[2]), int(a[3]))
elif STEP == "small":
    for i, w in enumerate(a[1].split(",")):
        i and bpy.ops.wm.revert_mainfile()
        S = bpy.context.scene
        small(w, int(a[2]))
elif STEP == "clean":
    clean()
elif STEP == "geometry":
    geometry()
