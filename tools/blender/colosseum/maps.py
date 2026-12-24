"""Unfolds carved pieces and reads their pictures out of the stone itself: no rays, the field knows.
uvrun.sh maps.py DIR piece [...] [--px 1024]   adds uv, normals, mask to DIR/<piece>.mesh.npz and writes _c.png, _n.png"""
import sys, time, pathlib, numpy as np, xatlas
from numba import njit, prange
from scipy.ndimage import distance_transform_edt
from PIL import Image
import stone; from maps_raster import raster; from plan import PIECES
a = sys.argv[1:]; D = pathlib.Path(a[0]); PX = int(a[a.index("--px") + 1]) if "--px" in a else 1024

@njit(parallel=True, fastmath=True)
def shelter(G, X, N, h):
    """How far up the first stone overhead is, and how open the place is around."""
    R = np.empty((len(X), 2), np.float32); nx, ny, nz = G.shape
    for i in prange(len(X)):
        hit = 9.
        for k in range(28):
            t = .08 + .11 * k; a, b, c = int(X[i, 0] + N[i, 0] * .07 / h), int(X[i, 1] + (N[i, 1] * .07 + t) / h), int(X[i, 2] + (N[i, 2] * .07 + .05 * t) / h)
            if b >= ny - 1: break
            if G[min(max(a, 0), nx - 1), max(b, 0), min(max(c, 0), nz - 1)] < 0: hit = t; break
        o = 0.
        for r in (.05, .12, .28, .6):
            a = min(max(int(X[i, 0] + N[i, 0] * r / h), 0), nx - 1); b = min(max(int(X[i, 1] + N[i, 1] * r / h), 0), ny - 1); c = min(max(int(X[i, 2] + N[i, 2] * r / h), 0), nz - 1); o += min(1., max(0., G[a, b, c] / r)) * .25
        R[i, 0] = hit; R[i, 1] = o
    return R
x2 = lambda a, b: a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def noise(X, s, k): return np.array(_fb(X.astype("f8"), s, np.array(k, "f8")))
@njit(parallel=True)
def _fb(X, s, k):
    R = np.empty(len(X), np.float32)
    for i in prange(len(X)): R[i] = stone.fbm(X[i, 0] * k[0], X[i, 1] * k[1], X[i, 2] * k[2], s)
    return R
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def srgb(c): c = np.clip(c, 0, 1); return np.where(c < .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)

for name in [x for x in a[1:] if x in PIECES]:
    t0 = time.time(); p = PIECES[name]; P, T, ys, J, HO, _ = stone.setup(p); Z = np.load(D / f"{name}.npz"); G = Z["G"].astype("f4"); lo, h, V, Fc = Z["lo"], float(Z["h"]), Z["V"], Z["F"]
    at = lambda X: stone.sample(G, ((X - lo) / h).astype("f4"))
    # ---- charts, scaled by how much anybody will look at them
    A = xatlas.Atlas(); A.add_mesh(V, Fc.astype("u4")); co = xatlas.ChartOptions(); co.max_cost = 6.; co.normal_deviation_weight = 1.; co.max_iterations = 2; po = xatlas.PackOptions(); po.create_image = False; po.bruteForce = False; A.generate(co, po); vm, F, uv = A[0]
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = np.concatenate([F[:, :2], F[:, 1:]]).astype("i8"); nc, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(vm),) * 2), directed=False); X = V[vm]
    fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); area = np.linalg.norm(fn, axis=1) / 2; ua = np.abs(x2(uv[F[:, 1]] - uv[F[:, 0]], uv[F[:, 2]] - uv[F[:, 0]])) / 2; fl = lab[F[:, 0]]; S = lambda w: np.bincount(fl, w, nc)
    m = [S(fn[:, k] / 2) / np.maximum(S(area), 1e-9) for k in range(3)]; cz = S(X[F].mean(1)[:, 2] * area) / np.maximum(S(area), 1e-9); w = np.ones(nc)
    if p["kind"] in ("outer", "inner", "attic"): w = np.where((m[2] < -.5) & (cz < -1.5), .3, np.where(m[1] > .8, .6, np.where(cz < -1., .75, 1.)))
    k = np.sqrt(S(area) / np.maximum(S(ua), 1e-12)); med = np.median(np.repeat(k, np.maximum(1, np.bincount(fl, minlength=nc)))); k = np.clip(k, med * .75, med * 1.3) * w; quv = uv * k[lab][:, None]
    for tries in range(9):
        q = quv * (PX * (.84 - .06 * tries) / np.sqrt((np.abs(x2(quv[F[:, 1]] - quv[F[:, 0]], quv[F[:, 2]] - quv[F[:, 0]])) / 2).sum())); B = xatlas.Atlas(); B.add_uv_mesh(q.astype("f4"), F.astype("u4")); po = xatlas.PackOptions(); po.padding = 3; po.resolution = PX; po.texels_per_unit = 1.; po.bilinear = True; po.rotate_charts = True; po.create_image = False; B.pack(po) if hasattr(B, "pack") else B.generate(xatlas.ChartOptions(), po)
        if B.atlas_count == 1: break
    if B.atlas_count > 1: print(name, 'still', B.atlas_count, 'atlases', B.width, B.height, B.utilization, (q.max(0) - q.min(0)))
    vm2, F, uv = B[0]; X = X[vm2]; uv = uv * np.array([B.width, B.height]) / PX; F = F.astype("i4"); dens = PX * (.84 - .06 * tries) / np.sqrt((area * w[fl] ** 2).sum())
    # ---- normals of the mesh come from a wide look at the field, the fine ones go in the picture
    s = at(X); N = nz(s[:, 1:]); g = nz(np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])); acc = np.zeros_like(X)
    key = np.unique(np.round(X, 4), axis=0, return_inverse=True)[1].ravel(); acc = np.zeros((key.max() + 1, 3)); fa = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
    for c in range(3): np.add.at(acc, key[F[:, c]], fa)
    N = nz(acc[key]).astype("f4")
    Ti, L = raster(uv.astype("f4"), F, PX); ok = Ti >= 0; t = Ti[ok]; b = np.stack([L[ok][:, 0], L[ok][:, 1], 1 - L[ok].sum(1)], 1); f = F[t]; Q = (X[f] * b[..., None]).sum(1); n = nz((N[f] * b[..., None]).sum(1))
    Y = Q.copy(); d = at(Y)[:, 0]
    for _ in range(4): Y = Y - n * np.clip(d, -.05, .05)[:, None]; d = at(Y)[:, 0]
    bad = np.linalg.norm(Y - Q, axis=1) > .14; Y[bad] = Q[bad]; hi = nz(at(Y)[:, 1:]); hi = nz(np.where((hi * n).sum(1, keepdims=True) < .05, n, hi))
    e1, e2 = X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]]; d1, d2 = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]; c1, c2 = np.cross(e2, n), np.cross(n, e1); det = np.sign((n * np.cross(e1, e2)).sum(1))[:, None]
    tx = nz((c1 * d1[:, :1] + c2 * d2[:, :1]) * det); ty = nz((c1 * d1[:, 1:] + c2 * d2[:, 1:]) * det); nm = np.stack([(hi * tx).sum(1), (hi * ty).sum(1)], 1)
    # ---- colour: beds, blocks, the black where rain never washes, the ochre where nothing ever happened
    K = stone.look(Y.astype("f8"), P, *T, ys, J, HO); part, blk, joint = K.T; sh, op = shelter(G, ((Y - lo) / h).astype("f4"), hi.astype("f4"), h).T
    edge = sm(.02, .34, P[2] / 2 - np.abs(Y[:, 0])); Yc = np.where(edge[:, None] > .5, Y, Y * [1, 1, 1]); sd = p["seed"]
    lum = 1 + (blk - .5) * .34 * edge + .10 * noise(Y, sd, (1.1, 1.6, 1.1)) * edge + .07 * noise(Y, 5, (3, 19, 3)); warm = np.clip(.5 + (np.modf(blk * 7.31)[0] - .5) * .8 * edge + .35 * noise(Y, sd + 3, (.8, .8, .8)) * edge, 0, 1)[:, None]
    col = (np.array([.47, .425, .355]) * (1 - warm) + np.array([.50, .415, .295]) * warm) * lum[:, None]
    run = noise(Y, 8, (5.5, .45, 5.5)); up = np.clip(hi[:, 1], -1, 1); under = np.where(sh < 9, np.exp(-sh / 1.1), 0); crust = np.clip(under * 1.15 + .35 * run + .28 * noise(Y, sd + 6, (.7, .5, .7)) * edge - .12 - .55 * np.clip(up, 0, 1) + .25 * np.clip(-up, 0, 1) - .2 * (part == 5), 0, 1); crust = sm(.12, .75, crust) * sm(-1.6, -.2, Y[:, 2])
    col *= (1 - crust[:, None] * np.array([.70, .69, .66])); inside = sm(-.3, -1.4, Y[:, 2])[:, None]; col *= 1 - inside * (1 - np.array([.92, .82, .66]))
    if p["kind"] == "hall": col = np.where((part == 6)[:, None], np.array([.30, .235, .165]) * lum[:, None], col * [.86, .8, .7])
    brick = (part == 8); bc = np.array([.30, .165, .10]) * (1 + .25 * noise(Y, 4, (1.2, 1.2, 1.2)) + .16 * noise(Y, 6, (6, 14, 6)))[:, None] * (1 - .4 * crust[:, None]); col = np.where(brick[:, None], bc, col)
    col *= (.42 + .58 * sm(.15, .85, op))[:, None] * (1 - .35 * sm(.02, .0, joint) * (part < 6))[:, None]
    img = np.zeros((PX, PX, 3), "f4"); img[ok] = srgb(np.clip(col, .02, .85)); nim = np.full((PX, PX, 2), .5, "f4"); nim[ok] = nm * .5 + .5; ix = distance_transform_edt(~ok, return_distances=False, return_indices=True); img, nim = img[tuple(ix)], nim[tuple(ix)]
    q8 = lambda v: np.round(np.clip(v, 0, 1) * 255).astype("u1"); Image.fromarray(q8(img)).save(D / f"{name}_c.png"); Image.fromarray(np.dstack([q8(nim[..., 0])] * 3 + [q8(nim[..., 1])]), "RGBA").save(D / f"{name}_n.png")
    vk = stone.look((X - N * 0).astype("f8"), P, *T, ys, J, HO); mask = np.stack([(vk[:, 0] == 8) * 1., (vk[:, 0] == 6) * 1., vk[:, 1], np.ones(len(X))], 1).astype("f4")
    np.savez(D / f"{name}.mesh.npz", P=X.astype("f4"), N=N, uv=uv.astype("f4"), F=F, mask=mask); print(f"{name}: {len(F)} tris {len(X)} verts {nc} charts, {1 / dens * 100 if dens else 0:.1f} cm/texel, filled {ok.mean():.2f}, off {bad.mean():.3f}, mean {col.mean(0).round(2)}, {time.time() - t0:.1f}s", flush=True)
