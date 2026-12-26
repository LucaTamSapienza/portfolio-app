"""Models every piece in both levels of detail, unfolds all of them into one atlas and writes what the next steps need.
  blender -b --factory-startup -P build.py -- WORK [--size 2048]
WORK/geo.npz   the pieces as the game gets them        WORK/texels.npz  place, normal and stuff of every texel
WORK/scene.blend  the same pieces set apart on a floor, for the occlusion"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1 :]
WORK = a[0]
SIZE = int(a[a.index("--size") + 1]) if "--size" in a else 2048
os.environ["WORK"] = WORK
import shapes
from shapes import KIND, fine
import dumpster, iron, lamps, life

T0 = time.time()
MAKE = {
    "lamp": lamps.lamp,
    "pole": lamps.pole,
    "lamp_wall": lamps.lamp_wall,
    "lamp_roman": lamps.lamp_roman,
    "lamp_low": lamps.lamp_low,
    "bollard": iron.bollard,
    "dumpster": dumpster.dumpster,
    "nasone": iron.nasone,
    "traffic_light": iron.traffic_light,
    "bin": iron.bin_,
    "sign_no": iron.sign_no,
    "scooter_cover": life.cover,
    "chair": life.chair,
    "crate": life.crate,
    "bag": life.bag,
}
# pixels per metre against the average: what is at eye height gets more, what is eight metres up gets less
SHARP = {
    "zinc": 0.36,
    "wood": 0.34,
    "wood_low": 0.95,
    "zinc_low": 0.95,
    "head": 0.5,
    "iron": 0.85,
    "iron_leaf": 0.9,
    "iron_flute": 0.62,
    "cast": 1.45,
    "cast_body": 1.45,
    "stone": 0.8,
    "grate": 0.8,
    "shell": 0.74,
    "iron_post": 1.5,
    "bin": 1.0,
    "bin_rib": 1.0,
    "bag": 0.8,
    "bag_black": 0.8,
    "sheet": 0.52,
    "sheet_far": 0.52,
    "plastic_white": 0.62,
    "poplar": 0.75,
    "green": 0.6,
    "signal": 0.6,
    "black": 0.25,
    "black_in": 0.3,
    "brass": 0.8,
    "iron_blue": 0.8,
    "alu": 0.5,
    "sign_blue": 1.5,
    "sign_white": 1.4,
    "chevron_l": 0.9,
    "chevron_r": 0.9,
    "label": 1.5,
    "rust": 0.6,
    "steel": 0.7,
    "orange": 0.6,
    "wheel": 0.5,
    "pipe": 0.4,
    "china": 0.5,
    "enamel": 0.3,
    "mortar": 0.6,
}
SHARP.update({f"paper_{i}": 1.35 for i in range(6)})


def model():
    out = []
    for name, f in MAKE.items():
        for l in (0, 1):
            fine(l == 0)
            ch, so = f(l)
            ch = [c for c in ch if len(c.F)]
            out.append((name, l, ch, so if l == 0 else {}))
            print("TRIS", name, "lod" + str(l), sum(len(c.F) for c in ch), "pieces", len(ch))
    return out


def pack(parts):
    isl = []
    for ip, (_, l, ch, _) in enumerate(parts):
        for ic, c in enumerate(ch):
            q = c.UV - c.UV.min(0)
            k = SHARP.get(c.mat, 1.0) * (0.30 if l else 1)
            if c.mat in KIND and KIND[c.mat] != "tint":
                k = 0.004
            q = q * k
            w, h = np.maximum(q.max(0), 1e-5)
            r = h > w
            isl.append([ip, ic, q[:, ::-1] if r else q, max(w, h), min(w, h), k])
    isl.sort(key=lambda s: -s[4])
    pad = 2.6 / SIZE

    def place(sc):
        """Shelves, and the space left over at the end of each shelf is filled by whatever still fits."""
        pos = [None] * len(isl)
        todo = list(range(len(isl)))
        y = pad
        while todo:
            H = isl[todo[0]][4] * sc
            if y + H + pad > 1:
                return None
            cols = [[pad, y, H]]
            rest = []
            x = pad
            for n, i in enumerate(todo):
                w, h = isl[i][3] * sc, isl[i][4] * sc
                if w + 2 * pad > 1:
                    return None
                if x + w + pad <= 1:
                    pos[i] = (x, y)
                    top = y + h + pad
                    end = x + w
                    x2 = x
                    x = end + pad
                    cols.append([x2, top, y + H - top, end])
                else:
                    rest.append(i)
            # second storey above the shorter ones
            left = []
            for i in rest:
                w, h = isl[i][3] * sc, isl[i][4] * sc
                for c in cols[1:]:
                    if c[0] + w <= c[3] + 1e-9 and h <= c[2]:
                        pos[i] = (c[0], c[1])
                        c[1] += h + pad
                        c[2] -= h + pad
                        break
                else:
                    left.append(i)
            todo = left
            y += H + pad
        return pos

    lo, hi = 0.02, 3.0
    for _ in range(18):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if place(m) else (lo, m)
    pos = place(lo)
    used = sum(s[3] * s[4] for s in isl) * lo * lo
    print("PACK", len(isl), "islands", round(lo * SIZE), "px/m", f"full {used:.0%}")
    place_ = {}
    for s, p in zip(isl, pos):
        place_[s[0], s[1]] = (s[2] * lo + p, s[5] * lo * SIZE)
    return place_


def raster(parts, where, mats):
    """Every triangle drawn into the atlas, a pixel fatter than it is so that nothing leaks in the mipmaps."""
    n = SIZE
    P = np.zeros((n, n, 3), "f4")
    N = np.zeros((n, n, 3), "f4")
    U = np.zeros((n, n, 2), "f4")
    M = np.zeros((n, n), "i2") - 1
    T = M.copy()
    K_ = np.zeros((n, n), "f4")
    best = np.full((n, n), -9e9, "f4")
    for ip, (_, l, ch, _) in enumerate(parts):
        for ic, c in enumerate(ch):
            uv, ppm = where[ip, ic]
            X = uv * n - 0.5
            mi = mats.index(c.mat)
            if c.mat in KIND and KIND[c.mat] != "tint":
                continue
            for f in c.F:
                t = X[f]
                x0, y0 = np.floor(t.min(0) - 1).astype(int)
                x1, y1 = np.ceil(t.max(0) + 1).astype(int)
                x0, y0 = max(x0, 0), max(y0, 0)
                x1, y1 = min(x1, n - 1), min(y1, n - 1)
                d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
                if abs(d) < 1e-9 or x1 < x0 or y1 < y0:
                    continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
                w1 = ((gx - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (gy - t[0, 1])) / d
                w2 = ((t[1, 0] - t[0, 0]) * (gy - t[0, 1]) - (gx - t[0, 0]) * (t[1, 1] - t[0, 1])) / d
                w = np.stack([1 - w1 - w2, w1, w2], -1)
                size = np.array([np.linalg.norm(t[2] - t[1]), np.linalg.norm(t[0] - t[2]), np.linalg.norm(t[1] - t[0])])
                far = (w * abs(d) / np.maximum(size, 1e-6)).min(-1)
                s = np.s_[y0 : y1 + 1, x0 : x1 + 1]
                ok = (far > -1.1) & (far.clip(max=0) > best[s])
                if not ok.any():
                    continue
                v = w[ok].clip(-0.5, 1.5)
                best[s][ok] = far.clip(max=0)[ok]
                P[s][ok] = v @ c.P[f]
                N[s][ok] = v @ c.N[f]
                U[s][ok] = v @ c.UV[f]
                M[s][ok] = mi
                T[s][ok] = ip
                K_[s][ok] = ppm
    return dict(P=P, N=N, U=U, M=M, T=T, K=K_)


def scene(parts, where):
    """The pieces far from each other, each on its own floor; the wall lantern has its wall."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    mt = bpy.data.materials.new("m")
    mt.use_nodes = True
    for ip, (name, l, ch, _) in enumerate(parts):
        off = np.array([(ip % 6) * 14.0, 0, (ip // 6) * 14.0])
        V, F, UV, b = [], [], [], 0
        for ic, c in enumerate(ch):
            if c.mat in KIND and KIND[c.mat] != "tint":
                continue
            V.append(c.P + off)
            F.append(c.F + b)
            b += len(c.P)
            UV.append(where[ip, ic][0])
        V, F, UV = map(np.concatenate, (V, F, UV))
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).ravel())
        me.loops.add(F.size)
        me.loops.foreach_set("vertex_index", F.ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3))
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[F.ravel()].ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        me.update()
        o = bpy.data.objects.new(f"piece_{name}_{l}", me)
        me.materials.append(mt)
        S.collection.objects.link(o)
        bpy.ops.mesh.primitive_plane_add(size=9, location=(off[0], -off[2], 0.004 if name == "nasone" else 0))
        bpy.context.object.name = "floor"
        if name == "lamp_wall":
            bpy.ops.mesh.primitive_plane_add(size=8, location=(off[0], -off[2] + lamps.WALL, 4), rotation=(np.pi / 2, 0, 0))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f"{WORK}/scene.blend"), compress=True)


parts = model()
where = pack(parts)
mats = sorted({c.mat for _, _, ch, _ in parts for c in ch})
print("MODEL", round(time.time() - T0, 1), "s")
if "--shapes" not in a:
    tex = raster(parts, where, mats)
    m = tex["M"] >= 0
    np.savez(f"{WORK}/texels.npz", mask=m, **{k: v[m] for k, v in tex.items()})
    print("RASTER", round(time.time() - T0, 1), "s", f"{m.mean():.0%} of the sheet")
    scene(parts, where)
geo = {}
info = {"names": [p[0] for p in parts], "lods": [p[1] for p in parts], "mats": mats, "size": SIZE, "nodes": []}
for ip, (name, l, ch, so) in enumerate(parts):
    by = {}
    for ic, c in enumerate(ch):
        by.setdefault(KIND.get(c.mat, "solid"), []).append((c, where[ip, ic][0]))
    node = {"name": name + ("_lod1" if l else ""), "sockets": {k: list(map(float, v)) for k, v in so.items()}, "prims": []}
    for k, l_ in by.items():
        b = np.cumsum([0] + [len(c.P) for c, _ in l_])
        key = f"{ip}_{k}"
        geo[key + "_P"] = np.concatenate([c.P for c, _ in l_]).astype("f4")
        geo[key + "_N"] = shapes.unit(np.concatenate([c.N for c, _ in l_])).astype("f4")
        geo[key + "_U"] = np.concatenate([u for _, u in l_]).astype("f4")
        geo[key + "_F"] = np.concatenate([c.F + o for (c, _), o in zip(l_, b)]).astype("u4")
        node["prims"].append([key, k])
    info["nodes"].append(node)
np.savez(f"{WORK}/geo.npz", **geo)
json.dump(info, open(f"{WORK}/info.json", "w"))
print("BUILT", round(time.time() - T0, 1), "s")
