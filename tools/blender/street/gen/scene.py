"""Builds one place from its plan and writes what the bake and the packer need.
   uv run ... python -m gen.scene <place> --out DIR [--clip x0,z0,x1,z1] [--texels N] [--width W]"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from shapely import contains_xy
from shapely.geometry import box as sbox, Point
from .mesh import Atlas, Bag, UP, v3, unit, srgb2lin
from .plan import Plan, ROOT
from .ground import Ground, painting
from .parts import Parts
from . import borgata, far, walls, parts as K, green

class Scene:
    def __init__(s, name, clip=None):
        s.plan = Plan(name); s.only = sbox(*clip) if clip else None; s.bag = Bag(Atlas()); s.parts = Parts(); s.anchors = {}; s.lots = []; s.g = Ground(s.plan, s.bag, s.only); s.G = green.Green(s)
    def near(s, q, r=0): return s.only is None or s.only.distance(Point(*q)) <= r
    def chunk(s, pts, size=48): c = np.mean(np.asarray(pts, float), 0); return f"b{int(c[0] // size)}_{int(c[1] // size)}"
    def green(s, *a): s.G.tuft(*a)
    def decal(s, cell, c, U, V, w, h, dens=5):
        """A flat picture stuck on a surface; its cell of the sheet travels in the uv."""
        U, V = unit(U), unit(V); c = np.asarray(c, float); P = [c + U * x * w + V * y * h for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]; uv = [((cell % 4 + x) / 4, (cell // 4 + 1 - y) / 2) for x, y in ((.004, .004), (.996, .004), (.996, .996), (.004, .996))]
        s.bag.add(s.chunk([P[0][[0, 2]]]), "decal", P, unit(np.cross(U, V)), [(0, 1, 2), (0, 2, 3)], uv, (1, 1, 1, .5), (cell / 255, 0, 0, 0), [(0, 0), (w, 0), (w, h), (0, h)], s.bag.atlas.chart(w, h, dens))
    def lay(s, cell, x, z, yaw, w, h, lift=.006):
        """The same on the ground, following its slope."""
        y = lambda a, b: float(s.plan.y(a, b)); e = .3; n = unit(v3(-(y(x + e, z) - y(x - e, z)) / (2 * e), 1, -(y(x, z + e) - y(x, z - e)) / (2 * e))); f = v3(np.sin(yaw), 0, np.cos(yaw)); U = unit(np.cross(f, n)); s.decal(cell, v3(x, y(x, z) + lift, z), U, unit(np.cross(n, U)), w, h)
    def litter(s):
        rng = np.random.default_rng(31)
        for r in s.plan.roads.values():
            if r.surface not in ("asphalt", "sampietrini"): continue
            hw = r.width / 2
            def ok(q): return s.near(q) and contains_xy(s.g.paved, *q)
            for d in np.arange(rng.uniform(4, 14), r.length, 23): q = r.at(d + rng.uniform(-4, 4), rng.choice([-1, 1]) * hw * rng.uniform(.15, .55))[0]; ok(q) and s.lay(int(rng.choice([0, 0, 1])), *q, rng.uniform(0, 3), .74, .74)
            for d in np.arange(rng.uniform(3, 9), r.length, 17): q = r.at(d, rng.choice([-1, 1]) * hw * rng.uniform(.6, .85))[0]; ok(q) and s.lay(3, *q, rng.uniform(0, 3), .24, .24)
            for d in np.arange(rng.uniform(5, 15), r.length, 31):
                for sg in (1, -1): q = r.at(d, sg * (hw - .27))[0]; t = r.at(d + .5, sg * (hw - .27))[0] - q; ok(q) and s.lay(2, *q, float(np.arctan2(t[0], t[1])), .48, .48)
            for _ in range(int(r.length * .55)): d, sg = rng.uniform(0, r.length), rng.choice([-1, 1]); q = r.at(d, sg * (hw - rng.uniform(.12, .5)))[0]; t = r.at(d + .5, sg * (hw - .3))[0] - r.at(d, sg * (hw - .3))[0]; w = rng.uniform(.5, 1.1); ok(q) and s.lay(int(rng.choice([4, 5], p=[.6, .4])), *q, float(np.arctan2(t[0], t[1])) + np.pi / 2, w, w * .8, .005 + rng.random() * .004)
    def hedge(s, *a): s.G.hedge(*a)
    def over(s, *a): s.G.over(*a)
    def build(s):
        s.g.roads(); s.g.kerbs(); s.g.land()
        for b in s.plan.d["buildings"]:
            if not s.near(np.mean(b["poly"], 0), 12): continue
            if b["style"] in ("borgata", "school"): borgata.house(s, b)
        for i, w in enumerate(s.plan.d["walls"]):
            if w["style"] in ("garden", "railing", "mesh", "hedge"): walls.garden(s, w, i)
        s.cables(); s.G.wild(); s.litter(); far.build(s); return s
    def cables(s):
        rng = np.random.default_rng(9); P = [v3(p["x"], p["y"] + 7.9, p["z"]) for p in s.plan.d["props"] if p["type"] == "pole"]; T = dict(tint=(.07, .07, .07), mask=(.8, 0, 0, 0))
        def hang(a, b, sag, r=.011): t = np.linspace(0, 1, 13)[:, None]; s.bag.tube("cables", "prop", a + (b - a) * t - UP * (4 * sag * t * (1 - t)), r, 4, **T)
        for a, b in zip(P, P[1:]):
            if np.linalg.norm(a - b) < 70 and s.near((a + b)[[0, 2]] / 2, 40):
                for dy, dx in ((0, 0), (-.35, .06), (-.7, 0)): hang(a + UP * dy + v3(dx, 0, 0), b + UP * dy + v3(dx, 0, 0), rng.uniform(.5, .9))
        for b in s.plan.d["buildings"]:
            if b["style"] != "borgata" or not P: continue
            m = np.mean(b["poly"][:2], 0); q = min(P, key=lambda p: np.linalg.norm(p[[0, 2]] - m)); e = v3(m[0], b["y"] + b["floors"] * 3.1 - .1, m[1])
            if np.linalg.norm(e - q) < 32 and s.near(m, 12): hang(q - UP * .5, e, rng.uniform(.3, .7), .009)

def main():
    a = argparse.ArgumentParser(); a.add_argument("place"); a.add_argument("--out", required=True); a.add_argument("--clip"); a.add_argument("--scale", type=float, default=1); a.add_argument("--width", type=int, default=2048); o = a.parse_args(); t = time.time()
    clip = [float(x) for x in o.clip.split(",")] if o.clip else None; S = Scene(o.place, clip).build(); size = S.bag.atlas.pack(o.width, scale=o.scale); out = Path(o.out); out.mkdir(parents=True, exist_ok=True)
    reg = json.loads((ROOT / "src/world/materials.json").read_text()); arrays, meshes = {}, []
    def store(key, kind, chunk, mat, D, lm):
        P, N, F, uv, tint, mask, L, ch = D; g = {"P": P.astype("f4"), "N": N.astype("f4"), "F": F.astype("u4"), "uv": uv.astype("f4"), "tint": (np.clip(tint, 0, 1) * 255 + .5).astype("u1"), "mask": (np.clip(mask, 0, 1) * 255 + .5).astype("u1")}
        if lm: g["lm"] = S.bag.atlas.uv(ch, L).astype("f4"); g["lb"] = S.bag.atlas.uv(ch, L, True).astype("f4")
        for k, v in g.items(): arrays[f"{key}/{k}"] = v
        meshes.append({"key": key, "kind": kind, "chunk": chunk, "mat": mat, "lm": lm, "tris": len(F)})
    for i, ((c, m), D) in enumerate(S.bag.merged()): store(f"m{i}", "still", c, m, D, bool((D[7] >= 0).all()))
    for i, ((c, m), D) in enumerate(S.parts.bag.merged()): store(f"p{i}", "part", c, m, D, False)
    inst = {n: {"pos": np.array([q[0] for q in v], "f4"), "yaw": np.array([q[1] for q in v], "f4"), "scale": np.array([q[2] for q in v], "f4"), "color": np.array([q[3] for q in v], "f4"), "seed": np.array([q[4] for q in v], "f4"), "probe": np.array([q[5] for q in v], "f4")} for n, v in S.parts.items.items()}
    for n, v in inst.items():
        for k, x in v.items(): arrays[f"i/{n}/{k}"] = x
    np.savez(out / "scene.npz", **arrays); rows = S.g.rows
    if rows:
        from PIL import Image
        ims = painting(S.plan, rows, res=(1024, 216)); cols = 4 if len(rows) > 12 else 2; R = -(-len(ims) // cols); sheet = np.zeros((R * 224, cols * 1024, 3), "u1"); sheet[..., 0] = 128
        for k, (T, C, M) in enumerate(ims): r, c = divmod(k, cols); q = np.pad(np.dstack([T, C, M]), ((4, 4), (0, 0), (0, 0)), mode="edge"); sheet[r * 224:(r + 1) * 224, c * 1024:(c + 1) * 1024] = (q * 255 + .5).astype("u1")
        Image.fromarray(sheet[..., 0]).resize((cols * 512, R * 112), Image.BOX).convert("RGB").save(out / "road.png"); Image.fromarray(sheet[..., [1, 1, 1, 2]]).save(out / "marks.png")
    tri = sum(m["tris"] for m in meshes if m["kind"] == "still"); per = {}; [per.__setitem__(m["chunk"], per.get(m["chunk"], 0) + m["tris"]) for m in meshes if m["kind"] == "part"]; it = sum(per[n] * len(v["yaw"]) for n, v in inst.items())
    meta = {"place": o.place, "atlas": size, "meshes": meshes, "parts": list(inst), "rows": [[r, k, len(S.g.rows)] for r, k in rows], "roadSheet": [cols, R] if rows else None, "roads": {r.id: {"width": r.width, "length": r.length} for r in S.plan.roads.values()}, "anchors": S.anchors, "clip": clip, "sky": S.plan.sky}
    (out / "scene.json").write_text(json.dumps(meta)); print(f"{o.place}: {len(meshes)} meshes, {tri} still tris, {it} in {sum(len(v['yaw']) for v in inst.values())} instances of {len(inst)} parts, lightmap {size}, {time.time() - t:.1f}s"); print("heaviest:", sorted(((per[n] * len(v["yaw"]), n) for n, v in inst.items()), reverse=True)[:8])
if __name__ == "__main__": main()
