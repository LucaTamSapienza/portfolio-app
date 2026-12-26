# Adds the passes, fills the gaps between charts and writes the lightmap as Radiance.   uvrun.sh light.py DIR
import json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, label

sys.path.insert(0, str(Path(__file__).parent))
from sheets import write_hdr

D = Path(sys.argv[1])
grade = json.loads((D / "scene.json").read_text())["sky"].get(
    "grade", {}
)  # who lights what, and in which colour, is decided here: no need to bake again to turn a lamp from straw to gold
A = [
    np.load(D / f"{k}.npy").astype("f4") * np.array([*grade.get(k, (1, 1, 1)), 1], "f4")
    for k in ("sky", "sun", "lamps")
    if (D / f"{k}.npy").exists()
]
a = sum(x[..., :3] for x in A)
ok = A[0][..., 3] > 0


def whole(ok):
    """Every face that owns its light has been measured. One mesh left out of the bake is a black cornice on every house, and nobody finds it before standing under it."""
    Z, H, W, gone = np.load(D / "scene.npz"), *ok.shape, []
    for m in json.loads((D / "scene.json").read_text())["meshes"]:
        if m["kind"] != "still" or not m["lm"]:
            continue
        k = m["key"]
        uv = Z[f"{k}/lb"][Z[f"{k}/F"][: m.get("own")]] * (W, H)
        a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        size = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
        c = uv.mean(1)[size > 6].astype(int)
        n = int((~ok[np.clip(c[:, 1], 0, H - 1), np.clip(c[:, 0], 0, W - 1)]).sum())
        if n > 0.1 * len(c) + 2:
            gone.append(f"{m['chunk']}/{m['mat']}: {n} faces of {len(c)}")
    if gone:
        sys.exit("NOT MEASURED " + "; ".join(gone))


whole(ok)
# texels cut by the edge of a window were half measured inside the wall, in the dark: they take the light of the wall next to them
lab, k = label(~ok)
size = np.bincount(lab.ravel())
hole = (lab > 0) & (size[lab] < 6000) & (lab != np.argmax(np.r_[0, size[1:]]))
near = binary_dilation(hole, np.ones((3, 3))) & ok
good = ok & ~near
i = distance_transform_edt(~good, return_distances=False, return_indices=True)
a = np.where((near & (a.sum(2) < 0.8 * a[i[0], i[1]].sum(2)))[..., None], a[i[0], i[1]], a)


def mend(img, ok):
    """Where a wall goes into a pillar or a pavement under a wall, light was measured inside the stone: black, and it bleeds out as a
    sooty rim. Those texels take the light of the nearest points in the open that look the same way."""
    if not (D / "inside.npy").exists():
        return img
    from scipy.spatial import cKDTree

    f = np.load(D / "inside.npy").astype("f4")[..., 0]
    P, N = np.load(D / "where.npy"), np.load(D / "facing.npy") * 2 - 1
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-6)
    X = np.concatenate([P, N * 0.5], 2)
    good, bad = ok & (f < 0.1), ok & (f > 0.2)
    d, i = cKDTree(X[good]).query(X[bad], k=6, workers=-1)
    w = 1 / (d + 0.02) ** 2
    new = (img[good][i] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
    old = img[bad]
    sure = (f[bad] > 0.5) | (new.sum(1) > old.sum(1))
    img = img.copy()
    img[bad] = np.where(sure[:, None], new, old)
    print("MENDED", round(float(bad.sum() / ok.sum()), 3), "of the texels, reach p50/p99", np.percentile(d[:, 0], [50, 99]).round(2))
    return img


def sane(img, ok):
    """Once in a while a single sample comes back from a lamp a thousand times too bright, and one texel of a dark wall glows like a moth:
    spread by what follows, it is a pale spot as large as a hand. Light has no such points: a texel four times brighter than all its
    neighbours but one takes the middle value of theirs."""
    L = img @ np.array([0.2126, 0.7152, 0.0722], "f4")
    own = label(ok)[0]
    near = [(y, x) for y in (-1, 0, 1) for x in (-1, 0, 1) if y or x]
    with np.errstate(all="ignore"):
        V = np.sort(np.stack([np.where(ok & (np.roll(own, q, (0, 1)) == own), np.roll(L, q, (0, 1)), -1) for q in near]), 0)
    n = (V >= 0).sum(0)
    mad = ok & (n >= 4) & (L > 4 * np.maximum(V[-2], 0) + 0.01)
    y, x = np.nonzero(mad)
    mid = V[8 - n[y, x] + n[y, x] // 2, y, x]
    out = img.copy()
    out[y, x] = img[y, x] * (mid / L[y, x])[:, None]
    print("SANE", int(mad.sum()), "texels", "of", int(ok.sum()))
    return out


def nlm(img, ok, r=2, sig=0.35):
    """Small bilateral in log space over valid texels only: takes the grain, leaves the edges of the light. Charts lie one or two texels
    apart, and the next one may be the back of a house: every texel listens to its own chart only, or a pavement ends in a black smear."""
    L = np.log(np.maximum(img, 1e-4))
    acc, wt = np.zeros_like(L), np.zeros(L.shape[:2] + (1,), "f4")
    own = label(ok)[0]
    near = [(y, x) for y in range(-r, r + 1) for x in range(-r, r + 1)]

    def over(y, x):
        return (ok & (np.roll(own, (y, x), (0, 1)) == own))[..., None]

    g, k = np.zeros_like(L), np.zeros_like(wt)
    for y, x in near:
        w = np.exp(-(x * x + y * y) / 2) * over(y, x)
        g += np.roll(L, (y, x), (0, 1)) * w
        k += w
    g /= np.maximum(k, 1e-6)
    for y, x in near:
        w = np.exp(-((g - np.roll(g, (y, x), (0, 1))) ** 2).sum(2) / (2 * sig**2) - (x * x + y * y) / (2 * r * r / 2))[..., None] * over(
            y, x
        )
        acc += np.roll(L, (y, x), (0, 1)) * w
        wt += w
    return np.where(ok[..., None], np.exp(acc / np.maximum(wt, 1e-6)), 0)


def calm(img, ok, n=60, edge=0.09):
    """In the dark a few hundred samples get the amount of light right but not its colour: walls broke out in rainbows. The colour of bounced light
    changes slowly, so it is let to spread from texel to texel, bright ones speaking louder, never across the gap between two charts and
    hardly where the colour really turns, as at the edge of the sun."""
    L = np.maximum(img @ np.array([0.2126, 0.7152, 0.0722], "f4"), 1e-5)
    w = (np.sqrt(L) * ok)[..., None]
    k = np.concatenate([np.where(ok[..., None], img / L[..., None], 0) * w, w], 2)
    four = [(1, 0), (-1, 0), (1, 1), (-1, 1)]
    for _ in range(4):
        k = (0.5 * k + 0.125 * sum(np.roll(k, *q) for q in four)) * ok[..., None]
    c = k[..., :3] / np.maximum(k[..., 3:], 1e-6)
    pass_ = [(np.exp(-((c - np.roll(c, *q)) ** 2).sum(2) / (2 * edge**2)) * (ok & np.roll(ok, *q)))[..., None] * 0.2 for q in four]
    stay = 1 - sum(pass_)
    for _ in range(n):
        k = stay * k + sum(g * np.roll(k, *q) for g, q in zip(pass_, four))
    return np.where(ok[..., None], k[..., :3] / np.maximum(k[..., 3:], 1e-6) * L[..., None], 0)


a = calm(nlm(sane(mend(a, ok), ok), ok), ok)
i = distance_transform_edt(~ok, return_distances=False, return_indices=True)
a = a[i[0], i[1]] * np.pi
write_hdr(D / "lightmap.hdr", np.maximum(a, 0))
print("LIGHTMAP", a.shape, "irradiance p5/p50/p95", np.percentile(a.mean(2), [5, 50, 95]).round(2))
