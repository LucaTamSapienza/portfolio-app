"""Carves one or more pieces:  uvrun.sh sculpt.py OUTDIR piece [piece ...] [--h 0.025] [--tris 9000]
Writes OUTDIR/<piece>.npz (field, mesh) and a grey preview is up to look.py."""

import sys, time, pathlib, numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
import fast_simplification as fs
import stone
from plan import PIECES

TRIS = dict(outer=9000, attic=5000, hall=2600, inner=8000, wedge=1200, spur=7000)


def carve(name, h):
    p = PIECES[name]
    P, T, ys, J, HO, (lo, hi) = stone.setup(p)
    h = h * dict(hall=2, wedge=2, spur=2.4).get(p["kind"], 1)
    lo, hi = np.array(lo), np.array(hi)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    G = np.empty(n, np.float32)
    stone.grid(G, lo, h, P, *T, ys, J, HO)
    S = gaussian_filter(G, 0.055 / h, truncate=2.5)
    stone.mixwear(G, S, lo, h, p["seed"], min(1.0, 0.6 * P[8]), P[2])
    return P, G, lo, h


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    out = pathlib.Path(a[0])
    out.mkdir(parents=True, exist_ok=True)
    for name in [x for x in a[1:] if x in PIECES]:
        t = time.time()
        P, G, lo, h = carve(name, opt("--h", 0.025))
        t1 = time.time()
        V, F, _, _ = marching_cubes(G, 0.0)
        t2 = time.time()
        # small loose crumbs inside the stone are not worth a triangle
        n = opt("--tris", TRIS[PIECES[name]["kind"]])
        v, f = V.astype("f4"), F.astype("i4")
        for c in (max(n * 12, 60000), n):
            if len(f) > c:
                v, f = fs.simplify(v, f, target_count=c, agg=6)
        np.savez_compressed(out / f"{name}.npz", G=G.astype(np.float16), lo=lo, h=h, V=(v * h + lo).astype("f4"), F=f.astype("i4"))
        print(
            f"{name}: grid {G.shape} {t1 - t:.1f}s, mesh {len(F)} {t2 - t1:.1f}s, kept {len(f)} {time.time() - t2:.1f}s, z {(v[:, 2] * h + lo[2]).min():.2f}..{(v[:, 2] * h + lo[2]).max():.2f}",
            flush=True,
        )
