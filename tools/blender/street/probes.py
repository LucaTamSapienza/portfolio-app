# Where light is measured for things without a lightmap: a grid over the roads (two heights) and one point per placed piece.
#   uvrun.sh probes.py DIR points | uvrun.sh probes.py DIR gather
import json, sys
from pathlib import Path
import numpy as np
from shapely import contains_xy
from shapely.geometry import Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
from gen.plan import Plan

DIR = Path(sys.argv[1])
meta = json.loads((DIR / "scene.json").read_text())
Z = np.load(DIR / "scene.npz")
STEP, HEIGHTS = 2.0, (0.6, 3.0)


def grid():
    p = Plan(meta["place"])
    x0, z0, x1, z1 = meta["clip"] or p.d["bounds"]
    near = unary_union(
        [r.ribbon(-r.width / 2 - 5, r.width / 2 + 5) for r in p.roads.values()]
        + [g for k, g in p.areas.items() if k in ("travertine", "dirt", "sampietrini")]
    )
    solid = unary_union([Polygon(b["poly"]).buffer(0.25) for b in p.d["buildings"] if b.get("solid", True)])
    nx, nz = int((x1 - x0) / STEP) + 1, int((z1 - z0) / STEP) + 1
    X, Zz = np.meshgrid(x0 + np.arange(nx) * STEP, z0 + np.arange(nz) * STEP)
    ok = contains_xy(near, X, Zz) & ~contains_xy(solid, X, Zz)
    return p, X, Zz, ok, (x0, z0, nx, nz)


p, X, Zz, ok, G = grid()
pts = [np.stack([X[ok], p.y(X[ok], Zz[ok]) + h, Zz[ok]], 1) for h in HEIGHTS]
inst = [Z[f"i/{n}/probe"] for n in meta["parts"]]
if sys.argv[2] == "points":
    C = np.concatenate(pts + inst).astype("f4")
    np.save(DIR / "probes.npy", C)
    print("PROBES", int(ok.sum()) * 2, "grid", sum(map(len, inst)), "pieces")
else:
    n = len(np.load(DIR / "probes.npy"))
    per = 64
    tot = 0
    for k in ("sky", "sun", "lamps"):
        f = DIR / f"probes_{k}.npy"
        if f.exists():
            a = np.load(f).astype("f4")[..., :3] * np.array(meta["sky"].get("grade", {}).get(k, (1, 1, 1)), "f4")
            h = a.shape[0] // 2
            tot = tot + a.reshape(h, 2, per, 6, 2, 3).mean((1, 4)).reshape(-1, 6, 3)[:n]
    # a point that ended up inside a wall is black: it reads what the nearest one in the open reads
    if (DIR / "probes_inside.npy").exists():
        from scipy.spatial import cKDTree

        a = np.load(DIR / "probes_inside.npy").astype("f4")[..., :1]
        h = a.shape[0] // 2
        f = a.reshape(h, 2, per, 6, 2, 1).mean((1, 4)).reshape(-1, 6)[:n].mean(1)
        bad = f > 0.3
        C = np.load(DIR / "probes.npy")
        tot[bad] = tot[~bad][cKDTree(C[~bad]).query(C[bad])[1]]
        print("PROBES in a wall", int(bad.sum()), "of", n)
    E = np.maximum(tot, 0) * np.pi
    m = int(ok.sum())
    g = np.zeros((2, 6, G[3], G[2], 3), "f4")
    from scipy.ndimage import distance_transform_edt

    near = distance_transform_edt(~ok, return_distances=False, return_indices=True)
    for h in range(2):
        for f in range(6):
            q = np.zeros((G[3], G[2], 3), "f4")
            q[ok] = E[h * m : (h + 1) * m, f]
            g[h, f] = q[near[0], near[1]]
    np.savez(DIR / "light.npz", grid=g, inst=E[2 * m :])
    (DIR / "probes.json").write_text(json.dumps({"x0": G[0], "z0": G[1], "nx": G[2], "nz": G[3], "step": STEP, "heights": HEIGHTS}))
    print("GATHER up", g[0, 2].mean((0, 1)).round(2), "down", g[0, 3].mean((0, 1)).round(2))
