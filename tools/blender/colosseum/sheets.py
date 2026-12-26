"""Light of every piece as pictures the browser can open:  uvrun.sh sheets.py DIR OUT [px]
Each piece has two layers of four numbers: own, left, right, above  and  city red, green, blue, below.
They are stored as square roots, divided by a scale that is written in light.json. Holes between charts are filled."""

import sys, json, pathlib, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, median_filter
from plan import PIECES, W, W_IN

D, O = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
names = [n for n in PIECES if (D / f"{n}.light.npy").exists() and (D / f"{n}.mesh.npz").exists()]
L = {n: np.load(D / f"{n}.light.npy").astype("f4") for n in names}
px = L[names[0]].shape[0]


def heal(n, a, cov):
    """Chips smaller than a few texels catch light that is not theirs: they borrow it from the nearest stone that faces the same way."""
    from maps_raster import raster
    from scipy.spatial import cKDTree
    from scipy.ndimage import label

    z = np.load(D / f"{n}.mesh.npz")
    T, L3 = raster(z["uv"].astype("f4"), z["F"].astype("i4"), px)
    ok = (T >= 0) & cov
    f = z["F"][T[ok]]
    b = np.stack([L3[ok][:, 0], L3[ok][:, 1], 1 - L3[ok].sum(1)], 1)[..., None]
    P, N = (z["P"][f] * b).sum(1), (z["N"][f] * b).sum(1)
    # a chart is an island of the unfolding, not of the picture
    F = z["F"]
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    e = np.concatenate([F[:, :2], F[:, 1:]])
    lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(z["P"]),) * 2), directed=False)[1]
    isl = lab[f[:, 0]]
    size = np.bincount(isl, minlength=lab.max() + 1)[isl]
    # and where two pieces overlap each sits in the dark of the other: the edge borrows from the stone just inside
    half = (W_IN if PIECES[n]["kind"] == "inner" else W) / 2
    good = (size > 12) & (np.abs(P[:, 0]) < half - 0.07)
    tree = cKDTree(np.concatenate([P[good], N[good] * 0.22], 1))
    v = a[ok]
    bad = ~good
    if bad.any():
        d, i = tree.query(np.concatenate([P[bad], N[bad] * 0.22], 1), k=6)
        w = 1 / (d + 0.02) ** 2
        v[bad] = (v[good][i] * w[..., None]).sum(1) / w.sum(1)[:, None]
    a = a.copy()
    a[ok] = v
    return a, ok


def clean(a, cov):
    """Lone bright texels are noise of the lamps, not light: pull them to what stands around them, inside the chart."""
    i = distance_transform_edt(~cov, return_distances=False, return_indices=True)
    f = a[tuple(i)]
    m = np.stack([median_filter(f[..., k], 5) for k in range(a.shape[-1])], -1)
    a = np.where(a > m * 1.8 + 0.004, m, a)
    w = gaussian_filter(cov.astype("f4"), 0.7)
    m = np.stack([gaussian_filter(a[..., k] * cov, 0.7) for k in range(a.shape[-1])], -1) / np.maximum(w, 1e-4)[..., None]
    a = np.where(cov[..., None], np.minimum(a * 0.35 + m * 0.65, m * 1.6), 0)
    i = distance_transform_edt(~cov, return_distances=False, return_indices=True)
    return a[tuple(i)]


C = {n: clean(*heal(n, v[..., :8], v[..., 8] > 0)) for n, v in L.items()}
top = lambda k: float(max(np.percentile(C[n][..., k][L[n][..., 8] > 0], 99.6) for n in names)) or 1.0
scale = [min(top(0), 9.0)] + [max(top(1), top(2))] * 2 + [top(3)] + [max(top(5), top(6), top(7))] * 3 + [top(4)]
q = lambda a, s: np.round(np.sqrt(np.clip(a / s, 0, 1)) * 255).astype("u1")
A = [np.dstack([q(C[n][..., k], scale[k]) for k in range(4)]) for n in names]
B = [np.dstack([q(C[n][..., k], s) for k, s in zip((5, 6, 7, 4), scale[4:])]) for n in names]
# channels never share a picture: a codec would mix lamps that have nothing to do with each other
cols = 8
rows = -(-len(names) // cols)
files = []
for t, S in (("a", A), ("b", B)):
    for k in range(4):
        I = np.zeros((rows * px, cols * px), "u1")
        for i, s in enumerate(S):
            I[(i // cols) * px : (i // cols + 1) * px, (i % cols) * px : (i % cols + 1) * px] = s[..., k]
        f = f"light_{t}{k}.webp"
        Image.fromarray(I).save(O / f, quality=78, method=5)
        files.append(f)
g = np.load(D / "ground.light.npy")
g = np.minimum(g, gaussian_filter(g, 1.2) * 1.5)
g = (g + g[:, ::-1]) / 2
g = gaussian_filter(g, 0.8)
gs = float(np.percentile(g, 99.8))
Image.fromarray(q(g, gs)).save(O / "ground.webp", quality=88, method=5)
json.dump(
    dict(
        names=names,
        px=px,
        cols=cols,
        rows=rows,
        scale=[round(s, 5) for s in scale],
        ground=dict(file="ground.webp", scale=gs, bays=6, near=-2.5, depth=26),
    ),
    open(O / "light.json", "w"),
)
print(
    "SHEETS",
    len(names),
    "pieces",
    "scale",
    np.round(scale, 3),
    "ground",
    round(gs, 3),
    sum((O / f).stat().st_size for f in files) // 1024,
    "KB",
)
