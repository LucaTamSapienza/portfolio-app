"""Turns baked position, normal, occlusion and material into colour and ORM: the wear of a scooter used every day in Rome.
Everything is a function of where a point is, so it can be tuned without the GPU."""

import math
import os
import bpy
import numpy as np
import materials

DUST = np.array([0.30, 0.262, 0.212])
RUBBED = np.array([0.20, 0.192, 0.182])
RUST = np.array([0.16, 0.066, 0.026])
OIL = np.array([0.018, 0.015, 0.012])


def hash3(i, seed):
    n = (i[..., 0] * 73856093) ^ (i[..., 1] * 19349663) ^ (i[..., 2] * 83492791) ^ (seed * 2654435)
    n = (n ^ (n >> 13)) * 1274126177 & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise(P, f, seed=0):
    Q = P * f
    i = np.floor(Q).astype(np.int64)
    t = Q - i
    t = t * t * (3 - 2 * t)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[..., 0] if dx else 1 - t[..., 0]) * (t[..., 1] if dy else 1 - t[..., 1]) * (t[..., 2] if dz else 1 - t[..., 2])
                r = r + w * hash3(i + np.array([dx, dy, dz]), seed)
    return r.astype(np.float32)


def fbm(P, f, n=3, seed=0):
    return sum(noise(P, f * 2.03**k, seed + k) * 0.5**k for k in range(n)) / sum(0.5**k for k in range(n))


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def compose(src, out, size, plain, meshes, seed=1):
    L = lambda n: np.load(os.path.join(src, n + ".npy")).astype(np.float32)
    idm = L("id")[..., 0]
    mask = idm > 0.003
    ids = np.rint(idm[mask] * 128).astype(int) - 1
    names = open(os.path.join(src, "ids.txt")).read().split("\n")
    pb = L("pos")[mask]
    P = np.stack([pb[:, 0], pb[:, 2], -pb[:, 1]], 1)  # game axes
    nb = L("nor")[mask] * 2 - 1
    N = np.stack([nb[:, 0], nb[:, 2], -nb[:, 1]], 1)
    ao = np.clip(L("ao")[mask][:, 0], 0, 1)
    is_ = lambda *k: np.isin(ids, [i for i, n in enumerate(names) if n.split(".")[0] in k])
    col = np.zeros((len(ids), 3), np.float32)
    met = np.zeros(len(ids), np.float32)
    rou = np.full(len(ids), 0.5, np.float32)
    for i, n in enumerate(names):
        t = materials.TABLE.get(n.split(".")[0])
        if t is not None:
            k = ids == i
            col[k], met[k], rou[k] = t[0], t[1], t[2]
    bike = bpy.context.scene.get("vehicle") in ("symphony", "tweet")
    if not bike:
        return finish(out, size, plain, seed, mask, *car(P, N, ao, is_, col, met, rou, seed), ao)
    x, y, z = P.T
    up = np.clip(N[:, 1], 0, 1)
    big = fbm(P, 7, 3, seed)
    mid = fbm(P, 38, 3, seed + 9)
    fine = fbm(P, 210, 2, seed + 21)

    # sun and age: black plastic goes grey and patchy where it looks up
    pl = is_("plastic_black")
    f = step(0.1, 0.9, up) * (0.55 + 0.6 * big)
    col[pl] *= (1 + (0.55 * f + 0.30 * (mid - 0.5))[pl])[:, None]
    rou[pl] += 0.10 * f[pl] + 0.08 * (mid[pl] - 0.5)
    # rubber: the middle of the tread is polished grey by the road, the walls hold a little grey dust. Never earth: this one lives on asphalt
    ru = is_("rubber")
    rf = np.hypot(y - 0.283, z - 0.667)
    rr = np.hypot(y - 0.300, z + 0.667)
    tread = np.maximum(step(0.2795, 0.2822, rf) * (rf < 0.29), step(0.2962, 0.2992, rr) * (rr < 0.31)) * step(0.036, 0.012, np.abs(x))
    wheel = (rf < 0.29) | (rr < 0.306)
    col[ru & wheel] = np.array([0.034, 0.033, 0.032]) * (1 + 0.9 * tread + 0.35 * (mid - 0.5))[ru & wheel][:, None]
    rou[ru & wheel] = (0.86 - 0.16 * tread + 0.06 * (fine - 0.5))[ru & wheel]
    # bare metal: cast skin is mottled, turned faces are streaky
    mc = is_("metal_cast")
    col[mc] *= (0.74 + 0.34 * mid + 0.16 * (fine - 0.5))[mc][:, None]
    rou[mc] += (0.16 * (mid - 0.3))[mc]
    mb = is_("metal_brushed", "chrome")
    rou[mb] += (0.16 * mid)[mb]
    col[mb] *= (0.80 + 0.22 * big)[mb][:, None]
    di = is_("metal_disc")
    rad = np.where(z > 0, rf, rr)
    ring = noise(np.stack([rad * 900, rad * 0, rad * 0], 1), 1.0, seed)
    col[di] *= (0.80 + 0.24 * ring)[di][:, None]
    rou[di] += (0.14 * ring - 0.04)[di]
    # heat: brown at the engine end of the exhaust, dry grey further back
    he = is_("metal_heat")
    t = np.clip((-0.30 - z) / 0.30, 0, 1)
    k = (1 - t) * (0.35 + 0.65 * step(0.35, 0.65, mid))
    col[he] = col[he] * (1 - k[he])[:, None] + RUST * k[he][:, None]
    met[he] *= 1 - 0.8 * k[he]
    rou[he] = np.clip(0.52 + 0.3 * k[he], 0, 1)
    # seat: shiny where people sit
    se = is_("seat")
    sit = step(0.75, 0.95, up) * np.exp(-(((z + 0.26) / 0.16) ** 2) - (x / 0.10) ** 2) * (0.6 + 0.5 * big)
    rou[se] = np.clip(0.56 - 0.17 * sit + 0.08 * (mid - 0.5), 0, 1)[se]
    col[se] *= (1 + 0.5 * step(0.4, 1, up) * (big - 0.2))[se][:, None]
    # oil weeping under the engine cases
    en = is_("metal_cast", "metal_dark") & (z < -0.15) & (y < 0.42)
    run = fbm(P * [1, 0.16, 1], 95, 2, seed + 3)
    o = 0.75 * step(0.25, 0.8, 1 - ao) * step(0.30, 0.62, mid) + 0.42 * step(0.62, 0.80, run) * step(0.33, 0.22, y) * (N[:, 1] < 0.3)
    k = np.clip(o, 0, 0.75) * en
    col = col * (1 - k)[:, None] + OIL * k[:, None]
    rou = rou * (1 - 0.35 * k)

    # dust: film on what looks up, thrown up low down, caught in corners
    low = step(0.55, 0.12, y)
    cav = np.clip(1 - ao, 0, 1)
    d = (
        0.10 * step(0.35, 0.95, up) * (0.4 + big)
        + 0.34 * low * (0.35 + 0.9 * mid) * (0.55 + 0.45 * step(0.35, 0.7, big))
        + 0.30 * cav**1.5 * step(0.9, 0.25, y) * (0.4 + 0.8 * mid)
    )
    behind = step(0.16, 0.02, np.abs(np.abs(x) - 0) - 0.06) * step(-0.35, -0.75, z) * step(0.75, 0.3, y)
    d += 0.16 * behind * (0.3 + mid)
    drops = step(0.80, 0.90, noise(P, 330, seed + 40)) * step(0.45, 0.75, fbm(P, 16, 2, seed + 41)) * step(0.60, 0.12, y)
    d += 0.22 * drops * (0.4 + big)
    # soles: the mat is trodden pale, with drag marks along the bike
    fl = (np.abs(y - 0.302) < 0.012) & (up > 0.8) & (np.abs(z - 0.13) < 0.19) & (np.abs(x) < 0.16)
    streak = fbm(P * [1, 1, 0.16], 120, 2, seed + 50)
    d += fl * (0.26 * np.exp(-(((np.abs(x) - 0.085) / 0.045) ** 2)) * (0.45 + 0.9 * streak) + 0.08)
    pa = is_("paint", "paint_tweet")
    d[pa] *= 0.55
    d[is_("seat")] *= 0.5
    d[is_("metal_disc")] *= 0.15
    d[ru & wheel] *= 0.5 * (1 - 0.75 * tread[ru & wheel])
    d[is_("plate", "plate_blue")] *= 0.9
    d = np.clip(d, 0, 0.62)
    d[is_("mirror", "needle", "dash_marks", "tell_turn", "tell_beam", "light_plate")] = 0.01
    col = col * (1 - d)[:, None] + np.where((ru & wheel)[:, None], RUBBED, DUST) * (0.85 + 0.3 * fine)[:, None] * d[:, None]
    rou = rou + (0.92 - rou) * np.clip(d * 1.5, 0, 1)
    met = met * (1 - 0.85 * d)
    # hairline scratches on what gets rubbed: tail, cowl edges, exhaust shield, mirrors
    for j in range(5):
        a = np.array([math.sin(j * 2.4 + seed), math.cos(j * 1.7), math.sin(j * 3.1 + 1)])
        a /= np.linalg.norm(a)
        b = np.cross(a, [0.3, 0.8, 0.5])
        b /= np.linalg.norm(b)
        u, v = P @ b * 260, P @ a * 9
        q = np.stack([u, v, v * 0 + j], 1)
        s = (
            step(0.93, 0.985, noise(q, 1.0, seed + 60 + j))
            * step(0.52, 0.72, fbm(P, 5.5, 2, seed + 80 + j))
            * (pa | pl | is_("plastic_gloss", "metal_dark"))
        )
        k = 0.20 * s
        col = col * (1 - k)[:, None] + 0.30 * k[:, None]
        rou = np.clip(rou + 0.25 * s, 0, 1)
    finish(out, size, plain, seed, mask, rinse(col, pa | (met > 0.6)), met, rou, ao)


def rinse(col, keep):
    """It is ridden every day and it rains on it: black plastic as pale as the road is a museum piece, not a scooter. What is light stays light."""
    l = (col @ np.array([0.2126, 0.7152, 0.0722]))[:, None]
    w = (col.max(1) - col.min(1))[:, None]
    k = 0.5 + 0.5 * np.maximum(np.maximum(step(0.13, 0.34, l), step(0.12, 0.3, w)), 0.5 * keep[:, None])
    g = (1 - k) * 0.7
    return (col * (1 - g) + l * g) * k


NEUTRAL = 0.80  # cars are painted in neutral grey, the colour is a factor of the material


def car(P, N, ao, is_, col, met, rou, seed):
    """A parked car in Rome: dust on what looks up, road film low down, chalky bumpers, rain runs, brake dust."""
    x, y, z = P.T
    up = np.clip(N[:, 1], 0, 1)
    big = fbm(P, 2.6, 3, seed)
    mid = fbm(P, 21, 3, seed + 9)
    fine = fbm(P, 160, 2, seed + 21)
    cav = np.clip(1 - ao, 0, 1)
    pa = is_("paint")
    col[pa] = NEUTRAL
    old = step(0.3, 1, up) * (0.4 + 0.8 * big)
    rou[pa] += (0.10 * old + 0.05 * (mid - 0.5))[pa]
    pl = is_("plastic_black")
    f = (0.35 + 0.65 * step(-0.2, 0.8, N[:, 1])) * (0.45 + 0.8 * big)
    col[pl] *= (1 + (1.1 * f + 0.35 * (mid - 0.5))[pl])[:, None]
    rou[pl] += (0.14 * f)[pl]
    ru = is_("rubber")
    two = bpy.context.scene.get("vehicle") in ("old", "maxi")
    tyre = ru & (y < 0.60) & (np.abs(x) < 0.1 if two else np.abs(x) > 0.5)
    col[tyre] = np.array([0.036, 0.034, 0.032]) * (1 + 0.5 * (mid - 0.5))[tyre][:, None]
    rou[tyre] = 0.86
    al = is_("rim_silver")
    col[al] *= (0.62 + 0.30 * mid)[al][:, None]
    met[al] *= 0.55
    he = is_("metal_heat")
    col[he] = RUST * (0.6 + 0.6 * mid[he])[:, None]
    met[he] = 0
    rou[he] = 0.8
    low = step(0.62, 0.16, y)
    run_ = fbm(P * [1, 0.05, 1], 46, 2, seed + 3)
    vert = 1 - np.clip(np.abs(N[:, 1]) * 1.6, 0, 1)
    d = (
        0.10 * step(0.45, 0.95, up) * (0.35 + 1.1 * big)
        + 0.40 * low**1.4 * (0.35 + 0.9 * mid) * (0.6 + 0.4 * big)
        + 0.30 * cav**1.6 * (0.3 + 0.8 * mid)
        + 0.11 * vert * step(0.52, 0.80, run_) * step(0.35, 0.7, big)
    )
    drops = step(0.80, 0.90, noise(P, 230, seed + 40)) * step(0.45, 0.75, fbm(P, 9, 2, seed + 41))
    d += 0.12 * drops * (low + step(0.6, 0.95, up)) * (0.4 + big)
    if two:
        d *= 0.6  # half the height of a car: the same road film would drown it
    d[al] += 0.22 * mid[al]
    d[tyre] = 0.5 * (d[tyre] + 0.10 * mid[tyre])
    d[is_("plate", "plate_blue")] *= 0.7
    d = np.clip(d, 0, 0.62)
    d[is_("mirror")] = 0.02
    tone = np.where(pa[:, None], np.array([0.46, 0.43, 0.38]), np.where(tyre[:, None], RUBBED, DUST)) * (0.85 + 0.3 * fine)[:, None]
    # a city car has at least one bird above it
    for i in range(3):
        r = np.random.default_rng(seed + i)
        c = np.array([r.uniform(-0.5, 0.5), r.uniform(-1.2, 1.4)])
        q = np.hypot(x - c[0], z - c[1]) + 0.012 * (mid - 0.5) + 0.010 * (fine - 0.5)
        k = (up > 0.7) * (y > 0.7) * step(0.013, 0.010, q)
        col = col * (1 - k)[:, None] + 0.74 * k[:, None]
        rou = rou + (0.8 - rou) * k
    col = col * (1 - d)[:, None] + tone * d[:, None]
    rou = rou + (0.92 - rou) * np.clip(d * 1.5, 0, 1)
    met = met * (1 - 0.85 * d)
    return col, met, rou


def finish(out, size, plain, seed, mask, col, met, rou, ao):
    img = np.zeros((size, size, 3), np.float32)
    orm = np.zeros((size, size, 3), np.float32)
    img[:] = 0.05
    orm[:] = (1, 0.6, 0)
    img[mask] = np.clip(col, 0.012, 0.85)
    orm[mask] = np.stack([0.25 + 0.75 * ao, np.clip(rou, 0.04, 1), np.clip(met, 0, 1)], 1)

    def image(name, arr, space):
        im = bpy.data.images.new(name, size, size)
        im.colorspace_settings.name = space
        px = np.ones((size, size, 4), np.float32)
        px[..., :3] = arr
        im.pixels.foreach_set(px.ravel())
        im.pack()
        return im

    wire(image("vehicle_color", srgb(img), "sRGB"), image("vehicle_orm", orm, "Non-Color"), plain)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)


# ------------------------------------------------------------------ grain that repeats, on the metric UV set
def tile_noise(n, cell, seed):
    r = np.random.default_rng(seed)
    k = n // cell
    g = r.random((k, k))
    yy, xx = np.mgrid[0:n, 0:n] / cell
    i, j = yy.astype(int), xx.astype(int)
    a, b = yy - i, xx - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    G = lambda p, q: g[p % k, q % k]
    return (G(i, j) * (1 - b) + G(i, j + 1) * b) * (1 - a) + (G(i + 1, j) * (1 - b) + G(i + 1, j + 1) * b) * a


def cells(n, k, seed):
    r = np.random.default_rng(seed)
    p = (np.stack(np.meshgrid(np.arange(k), np.arange(k), indexing="ij"), -1) + r.random((k, k, 2)) * 0.9) / k
    q = p.reshape(-1, 2)
    yy, xx = np.mgrid[0:n, 0:n] / n
    d1 = np.full((n, n), 9.0)
    d2 = d1.copy()
    for a, b in q:
        dy = np.abs(yy - a)
        dx = np.abs(xx - b)
        d = np.hypot(np.minimum(dy, 1 - dy), np.minimum(dx, 1 - dx))
        d2 = np.where(d < d1, d1, np.minimum(d2, d))
        d1 = np.minimum(d1, d)
    return np.clip((d2 - d1) * k, 0, 1)


def grain(name, h, strength):
    n = len(h)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    v = np.stack([-gx, -gy, np.ones_like(h)], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    im = bpy.data.images.new(name, n, n)
    im.colorspace_settings.name = "Non-Color"
    v[:6, :6] = (0, 0, 1)  # a flat corner for whatever has no grain
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = v * 0.5 + 0.5
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def wire(color, orm, plain):
    leather = np.minimum(cells(256, 22, 5) * 2.2, 1) + 0.25 * tile_noise(256, 32, 2)
    spark = tile_noise(256, 4, 3) * 0.7 + tile_noise(256, 8, 4) * 0.5
    G = {"seat": (grain("grain_seat", leather, 1.1), 1 / 0.030), "plastic_black": (grain("grain_plastic", spark, 1.0), 1 / 0.040)}
    grp = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    if not grp.interface.items_tree:
        grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    for m in bpy.data.materials:
        if m.name in plain or m.name.split(".")[0] not in materials.TABLE:
            continue
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        c = nt.nodes.new("ShaderNodeTexImage")
        c.image = color
        o = nt.nodes.new("ShaderNodeTexImage")
        o.image = orm
        s = nt.nodes.new("ShaderNodeSeparateColor")
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        nt.links.new(uv.outputs[0], c.inputs[0])
        nt.links.new(uv.outputs[0], o.inputs[0])
        g = nt.nodes.new("ShaderNodeGroup")
        g.node_tree = grp
        nt.links.new(o.outputs[0], s.inputs[0])
        if m.name == "paint" and bpy.context.scene.get("vehicle") not in (
            "symphony",
            "tweet",
        ):  # texture times colour: one file, any colour
            x = nt.nodes.new("ShaderNodeMix")
            x.data_type = "RGBA"
            x.blend_type = "MULTIPLY"
            x.inputs[0].default_value = 1
            x.inputs[7].default_value = (*[k / NEUTRAL for k in materials.TABLE["paint"][0]], 1)
            nt.links.new(c.outputs[0], x.inputs[6])
            nt.links.new(x.outputs[2], b.inputs["Base Color"])
        else:
            nt.links.new(c.outputs[0], b.inputs["Base Color"])
        nt.links.new(s.outputs[1], b.inputs["Roughness"])
        nt.links.new(s.outputs[2], b.inputs["Metallic"])
        nt.links.new(s.outputs[0], g.inputs[0])
        k = m.name.split(".")[0]
        if k in G:
            im, sc = G[k]
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = im
            u2 = nt.nodes.new("ShaderNodeUVMap")
            u2.uv_map = "metric"
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.vector_type = "POINT"
            mp.inputs["Scale"].default_value = (sc, sc, 1)
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.uv_map = "metric"
            nm.inputs[0].default_value = 0.55 if k == "seat" else 0.40
            nt.links.new(u2.outputs[0], mp.inputs[0])
            nt.links.new(mp.outputs[0], t.inputs[0])
            nt.links.new(t.outputs[0], nm.inputs[1])
            nt.links.new(nm.outputs[0], b.inputs["Normal"])
