"""Builds one place from its plan and writes what the bake and the packer need.
   uv run ... python -m gen.scene <place> --out DIR [--clip x0,z0,x1,z1] [--texels N] [--width W]"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from shapely.geometry import box as sbox, Point
from .mesh import Atlas, Bag, UP, v3, unit, srgb2lin
from .plan import Plan, ROOT
from .ground import Ground, painting
from .parts import Parts
from . import borgata, walls, parts as K, green

class Scene:
    def __init__(s, name, clip=None):
        s.plan = Plan(name); s.only = sbox(*clip) if clip else None; s.bag = Bag(Atlas()); s.parts = Parts(); s.anchors = {}; s.lots = []; s.g = Ground(s.plan, s.bag, s.only); s.G = green.Green(s)
    def near(s, q, r=0): return s.only is None or s.only.distance(Point(*q)) <= r
    def chunk(s, pts, size=48): c = np.mean(np.asarray(pts, float), 0); return f"b{int(c[0] // size)}_{int(c[1] // size)}"
    def green(s, *a): s.G.tuft(*a)
    def hedge(s, *a): s.G.hedge(*a)
    def over(s, *a): s.G.over(*a)
    def build(s):
        s.g.roads(); s.g.kerbs(); s.g.land()
        for b in s.plan.d["buildings"]:
            if not s.near(np.mean(b["poly"], 0), 12): continue
            if b["style"] in ("borgata", "school"): borgata.house(s, b)
        for i, w in enumerate(s.plan.d["walls"]):
            if w["style"] == "garden": walls.garden(s, w, i)
        s.cables(); s.G.wild(); return s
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
        if lm: g["lm"] = S.bag.atlas.uv(ch, L).astype("f4")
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
        ims = painting(S.plan, rows, res=(1024, 216)); cols = 4 if len(rows) > 12 else 2; R = -(-len(ims) // cols); sheet = np.zeros((R * 224, cols * 1024, 4), "u1")
        for k, (T, C) in enumerate(ims): r, c = divmod(k, cols); q = np.pad(np.dstack([T, T, T, C]), ((4, 4), (0, 0), (0, 0)), mode="edge"); sheet[r * 224:(r + 1) * 224, c * 1024:(c + 1) * 1024] = (q * 255 + .5).astype("u1")
        Image.fromarray(sheet).save(out / "road.png")
    tri = sum(m["tris"] for m in meshes if m["kind"] == "still"); per = {}; [per.__setitem__(m["chunk"], per.get(m["chunk"], 0) + m["tris"]) for m in meshes if m["kind"] == "part"]; it = sum(per[n] * len(v["yaw"]) for n, v in inst.items())
    meta = {"place": o.place, "atlas": size, "meshes": meshes, "parts": list(inst), "rows": [[r, k, len(S.g.rows)] for r, k in rows], "roadSheet": [cols, R] if rows else None, "roads": {r.id: {"width": r.width, "length": r.length} for r in S.plan.roads.values()}, "anchors": S.anchors, "clip": clip, "sky": S.plan.sky}
    (out / "scene.json").write_text(json.dumps(meta)); print(f"{o.place}: {len(meshes)} meshes, {tri} still tris, {it} in {sum(len(v['yaw']) for v in inst.values())} instances of {len(inst)} parts, lightmap {size}, {time.time() - t:.1f}s"); print("heaviest:", sorted(((per[n] * len(v["yaw"]), n) for n, v in inst.items()), reverse=True)[:8])
if __name__ == "__main__": main()
