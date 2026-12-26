"""Unfolds carved pieces and reads their pictures out of the stone itself: no rays, the field knows.
uvrun.sh maps.py DIR piece [...] [--px 1024]   adds uv, normals, mask to DIR/<piece>.mesh.npz and writes _c.png, _n.png"""

import sys, time, pathlib, numpy as np, xatlas
from numba import njit, prange
from scipy.ndimage import distance_transform_edt
from PIL import Image
import stone
from maps_raster import raster
from plan import PIECES

a = sys.argv[1:]
D = pathlib.Path(a[0])
PX = int(a[a.index("--px") + 1]) if "--px" in a else 1024


@njit(parallel=True, fastmath=True)
def shelter(G, X, N, h):
    """How far up the first stone overhead is, and how open the place is around."""
    R = np.empty((len(X), 2), np.float32)
    nx, ny, nz = G.shape
    for i in prange(len(X)):
        hit = 0.0
        for r in range(7):  # rain comes in at many angles: seven of them, so its edge is soft
            lean = (0.02, 0.06, 0.11, 0.17, 0.25, 0.34, 0.45)[r]
            side = ((r * 37) % 7 - 3) * 0.035
            for k in range(26):
                t = 0.06 + 0.12 * k + 0.017 * r
                a, b, c = (
                    int(X[i, 0] + (N[i, 0] * 0.07 + side * t) / h),
                    int(X[i, 1] + (N[i, 1] * 0.07 + t) / h),
                    int(X[i, 2] + (N[i, 2] * 0.07 + lean * t) / h),
                )
                if b >= ny - 1:
                    break
                if G[min(max(a, 0), nx - 1), max(b, 0), min(max(c, 0), nz - 1)] < 0:
                    hit += np.exp(-t / 1.1) / 7
                    break
        o = 0.0
        for r in (0.05, 0.12, 0.28, 0.6):
            a = min(max(int(X[i, 0] + N[i, 0] * r / h), 0), nx - 1)
            b = min(max(int(X[i, 1] + N[i, 1] * r / h), 0), ny - 1)
            c = min(max(int(X[i, 2] + N[i, 2] * r / h), 0), nz - 1)
            o += min(1.0, max(0.0, G[a, b, c] / r)) * 0.25
        R[i, 0] = hit
        R[i, 1] = o
    return R


x2 = lambda a, b: a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def noise(X, s, k):
    return np.array(_fb(X.astype("f8"), s, np.array(k, "f8")))


@njit(parallel=True)
def _fb(X, s, k):
    R = np.empty(len(X), np.float32)
    for i in prange(len(X)):
        R[i] = stone.fbm(X[i, 0] * k[0], X[i, 1] * k[1], X[i, 2] * k[2], s)
    return R


sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


R2 = np.sqrt(0.5)
AXES = np.array(
    [
        [1, 0, 0],
        [-1, 0, 0],
        [0, 1, 0],
        [0, -1, 0],
        [0, 0, 1],
        [0, 0, -1],
        [R2, R2, 0],
        [-R2, R2, 0],
        [R2, -R2, 0],
        [-R2, -R2, 0],
        [R2, 0, R2],
        [-R2, 0, R2],
    ]
)


@njit(fastmath=True)
def twice_covered(uv, F, n):
    C = np.zeros((n, n), np.int32)
    for t in range(len(F)):
        ax, ay = uv[F[t, 0]]
        bx, by = uv[F[t, 1]]
        cx, cy = uv[F[t, 2]]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        for j in range(max(0, int(min(ay, by, cy) - 1)), min(n, int(max(ay, by, cy) + 2))):
            for i in range(max(0, int(min(ax, bx, cx) - 1)), min(n, int(max(ax, bx, cx) + 2))):
                x, y = i + 0.5, j + 0.5
                u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / den
                v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / den
                if u > 0 and v > 0 and u + v < 1:
                    C[j, i] += 1
    s = 0
    for j in range(n):
        for i in range(n):
            s += max(0, C[j, i] - 1)
    return s


def over(V, F, ax, cell=0.03):
    """Square metres of a chart that would lie on top of itself."""
    t = nz(np.cross([0, 0, -1.0] if abs(ax[1]) > 0.9 else [0, 1.0, 0], ax))
    b = np.cross(ax, t)
    uv = np.stack([V @ t, V @ b], 1)
    uv = (uv - uv[F].reshape(-1, 2).min(0)) / cell + 1
    return twice_covered(uv, F.astype("i4"), int(np.ceil(uv[F].max())) + 2) * cell**2


def unfold(V, F):
    """Few large flat charts: every face looks one of twelve ways, neighbours agree by vote, crumbs join whoever they touch most."""
    from scipy.sparse import coo_matrix, csr_matrix
    from scipy.sparse.csgraph import connected_components

    n = len(F)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    ar = np.linalg.norm(fn, axis=1) / 2
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    who = np.tile(np.arange(n), 3)
    o = np.lexsort((e[:, 1], e[:, 0]))
    e, who = e[o], who[o]
    same = (e[1:] == e[:-1]).all(1)
    A, B = who[:-1][same], who[1:][same]
    L = np.linalg.norm(V[e[1:][same][:, 0]] - V[e[1:][same][:, 1]], axis=1)
    G = coo_matrix((np.r_[L, L], (np.r_[A, B], np.r_[B, A])), shape=(n, n)).tocsr()
    own = fn / 2
    m = own.copy()
    deg = np.maximum(np.asarray(G.sum(1)).ravel(), 1e-9)[:, None]
    for _ in range(4):
        m = 0.5 * m + 0.5 * (G @ m) / deg
    c = (nz(m) @ AXES.T * np.r_[np.ones(6) * 1.06, np.ones(6)]).argmax(1)
    flat = nz(own)
    for _ in range(14):
        H = csr_matrix((np.ones(n), (np.arange(n), c)), shape=(n, 12))
        vote = np.asarray((G @ H).todense()) / deg + 1.1 * (flat @ AXES.T)
        vote[(flat @ AXES.T) < 0.3] -= 5
        c = vote.argmax(1)
    for _ in range(12):
        k = c[A] == c[B]
        nc, lab = connected_components(coo_matrix((np.ones(k.sum()), (A[k], B[k])), shape=(n, n)), directed=False)
        size = np.bincount(lab, ar, nc)
        cut = ~k
        small = size < 0.16
        if not cut.any() or not small.any():
            break
        la, lb = np.r_[lab[A[cut]], lab[B[cut]]], np.r_[lab[B[cut]], lab[A[cut]]]
        w = coo_matrix((np.r_[L[cut], L[cut]], (la, lb)), shape=(nc, nc)).tocsr()
        sm_n = np.stack([np.bincount(lab, own[:, q], nc) for q in range(3)], 1)
        fit = nz(sm_n) @ AXES.T
        cl = np.zeros(nc, int)
        cl[lab] = c
        new = cl.copy()
        for i in np.where(small)[0]:
            r = w.indices[w.indptr[i] : w.indptr[i + 1]]
            q = w.data[w.indptr[i] : w.indptr[i + 1]]
            if len(r):
                g = q * (0.02 + np.clip(fit[i, cl[r]], 0, 1)) * (size[r] > size[i])
                new[i] = cl[r[g.argmax()]] if g.max() > 0 else cl[i]
        if (new == cl).all():
            break
        c = new[lab]
    # two walls that look the same way, one behind the other, would lie on the same spot of the picture: part them by depth
    deep = np.zeros(n, int)
    mid = V[F].mean(1)
    for turn in range(9):
        k = (c[A] == c[B]) & (deep[A] == deep[B])
        nc, lab = connected_components(coo_matrix((np.ones(k.sum()), (A[k], B[k])), shape=(n, n)), directed=False)
        twice = 0
        for i in np.where(np.bincount(lab, ar, nc) > 0.1)[0]:
            f = np.where(lab == i)[0]
            q = over(V, F[f], AXES[c[f[0]]])
            if q < 0.1:
                continue
            z = mid[f] @ AXES[c[f[0]]]
            o = np.argsort(z)
            w = ar[f][o].cumsum()
            zz = z[o]
            m1 = (zz * ar[f][o]).cumsum()
            t = w[-1]
            gain = np.where((w > 0.01 * t) & (w < 0.99 * t), (m1 / w - (m1[-1] - m1) / np.maximum(t - w, 1e-9)) ** 2 * w * (t - w), 0)
            far = (z > zz[gain.argmax()]).astype(float)
            g = G[f][:, f]
            dg = np.maximum(np.asarray(g.sum(1)).ravel(), 1e-9)
            for _ in range(8):
                far = ((g @ far) / dg + 0.5 * far > 0.75).astype(float)
            # crumbs of the cut go back to the side that holds them
            for _ in range(3):
                e = g.tocoo()
                j = far[e.row] == far[e.col]
                m, l2 = connected_components(coo_matrix((np.ones(j.sum()), (e.row[j], e.col[j])), shape=g.shape), directed=False)
                tiny = np.bincount(l2, ar[f], m)[l2] < 0.12
                far = np.where(tiny, 1 - far, far)
                if not tiny.any():
                    break
            if far.min() == far.max():
                continue
            deep[f] += 2**turn * far.astype(int)
            twice += q
        if not twice:
            break
    if turn:
        print(f"  parted {turn} times, {len(np.unique(deep))} depths, still double {twice:.2f} m2", flush=True)
    key, inv = np.unique(np.stack([F.ravel(), np.repeat(lab, 3)], 1), axis=0, return_inverse=True)
    X = V[key[:, 0]]
    F2 = inv.reshape(-1, 3)
    ax = np.zeros(nc, int)
    ax[lab] = c
    N = AXES[ax[key[:, 1]]]
    # lay each chart on its plane, up stays up where it can
    up = np.where(np.abs(N[:, 1:2]) > 0.9, [[0, 0, -1.0]], [[0, 1.0, 0]])
    t = nz(np.cross(up, N))
    b = np.cross(N, t)
    return X, F2.astype("i4"), np.stack([(X * t).sum(1), -(X * b).sum(1)], 1), lab, nc


for name in [x for x in a[1:] if x in PIECES]:
    t0 = time.time()
    p = PIECES[name]
    P, T, ys, J, HO, _ = stone.setup(p)
    Z = np.load(D / f"{name}.npz")
    G = Z["G"].astype("f4")
    lo, h, V, Fc = Z["lo"], float(Z["h"]), Z["V"], Z["F"]
    at = lambda X: stone.sample(G, ((X - lo) / h).astype("f4"))
    # each chart goes to the packer from a place of its own: it glues together whatever shares a corner
    # ---- charts, scaled by how much anybody will look at them
    X, F, uv, fl, nc = unfold(V, Fc)
    fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
    area = np.linalg.norm(fn, axis=1) / 2
    ua = np.abs(x2(uv[F[:, 1]] - uv[F[:, 0]], uv[F[:, 2]] - uv[F[:, 0]])) / 2
    lab = np.zeros(len(X), int)
    lab[F.ravel()] = np.repeat(fl, 3)
    S = lambda w: np.bincount(fl, w, nc)
    m = [S(fn[:, k] / 2) / np.maximum(S(area), 1e-9) for k in range(3)]
    cz = S(X[F].mean(1)[:, 2] * area) / np.maximum(S(area), 1e-9)
    w = np.ones(nc)
    if p["kind"] in ("outer", "inner", "attic"):
        w = np.where((m[2] < -0.5) & (cz < -1.5), 0.3, np.where(m[1] > 0.8, 0.6, np.where(cz < -1.0, 0.75, 1.0)))
    quv = uv * w[lab][:, None]
    for tries in range(24):
        q = quv * (PX * (0.88 - 0.02 * tries) / np.sqrt((np.abs(x2(quv[F[:, 1]] - quv[F[:, 0]], quv[F[:, 2]] - quv[F[:, 0]])) / 2).sum()))
        q = q + np.stack([lab % 16, lab // 16], 1) * 1500.0
        B = xatlas.Atlas()
        B.add_uv_mesh(q.astype("f4"), F.astype("u4"))
        po = xatlas.PackOptions()
        po.padding = 7
        po.resolution = PX
        po.texels_per_unit = 1.0
        po.bilinear = True
        po.rotate_charts = True
        po.create_image = False
        B.pack(po) if hasattr(B, "pack") else B.generate(xatlas.ChartOptions(), po)
        if B.atlas_count == 1:
            break
    if B.atlas_count > 1:
        print(name, "still", B.atlas_count, "atlases", B.width, B.height, B.utilization, (q.max(0) - q.min(0)))
    vm2, F, uv = B[0]
    X = X[vm2]
    uv = uv * np.array([B.width, B.height]) / PX
    F = F.astype("i4")
    dens = PX * (0.88 - 0.02 * tries) / np.sqrt((area * w[fl] ** 2).sum())
    # ---- normals of the mesh come from a wide look at the field, the fine ones go in the picture
    s = at(X)
    N = nz(s[:, 1:])
    g = nz(np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]))
    acc = np.zeros_like(X)
    key = np.unique(np.round(X, 4), axis=0, return_inverse=True)[1].ravel()
    acc = np.zeros((key.max() + 1, 3))
    fa = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
    for c in range(3):
        np.add.at(acc, key[F[:, c]], fa)
    N = nz(acc[key]).astype("f4")
    Ti, L = raster(uv.astype("f4"), F, PX)
    ok = Ti >= 0
    t = Ti[ok]
    b = np.stack([L[ok][:, 0], L[ok][:, 1], 1 - L[ok].sum(1)], 1)
    f = F[t]
    Q = (X[f] * b[..., None]).sum(1)
    n = nz((N[f] * b[..., None]).sum(1))
    Y = Q.copy()
    d = at(Y)[:, 0]
    for _ in range(4):
        Y = Y - n * np.clip(d, -0.05, 0.05)[:, None]
        d = at(Y)[:, 0]
    bad = np.linalg.norm(Y - Q, axis=1) > 0.14
    Y[bad] = Q[bad]
    hi = nz(at(Y)[:, 1:])
    hi = nz(np.where((hi * n).sum(1, keepdims=True) < 0.05, n, hi))
    e1, e2 = X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]]
    d1, d2 = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]
    c1, c2 = np.cross(e2, n), np.cross(n, e1)
    det = np.sign((n * np.cross(e1, e2)).sum(1))[:, None]
    tx = nz((c1 * d1[:, :1] + c2 * d2[:, :1]) * det)
    ty = nz((c1 * d1[:, 1:] + c2 * d2[:, 1:]) * det)
    nm = np.stack([(hi * tx).sum(1), (hi * ty).sum(1)], 1)
    # ---- colour: beds, blocks, the black where rain never washes, the ochre where nothing ever happened
    K = stone.look(Y.astype("f8"), P, *T, ys, J, HO)
    part, blk, joint = K.T
    sh, op = shelter(G, ((Y - lo) / h).astype("f4"), hi.astype("f4"), h).T
    edge = sm(0.02, 0.34, P[2] / 2 - np.abs(Y[:, 0]))
    Yc = np.where(edge[:, None] > 0.5, Y, Y * [1, 1, 1])
    sd = p["seed"]
    lum = 1 + (blk - 0.5) * 0.34 * edge + 0.10 * noise(Y, sd, (1.1, 1.6, 1.1)) * edge + 0.07 * noise(Y, 5, (3, 19, 3))
    warm = np.clip(0.5 + (np.modf(blk * 7.31)[0] - 0.5) * 0.8 * edge + 0.35 * noise(Y, sd + 3, (0.8, 0.8, 0.8)) * edge, 0, 1)[:, None]
    col = (np.array([0.47, 0.425, 0.355]) * (1 - warm) + np.array([0.50, 0.415, 0.295]) * warm) * lum[:, None]
    run = noise(Y, 8, (5.5, 0.45, 5.5))
    up = np.clip(hi[:, 1], -1, 1)
    under = sh
    crust = np.clip(
        under * 1.5
        + 0.30 * run
        + 0.28 * noise(Y, sd + 6, (0.7, 0.5, 0.7)) * edge
        - 0.12
        - 0.55 * np.clip(up, 0, 1)
        + 0.25 * np.clip(-up, 0, 1)
        - 0.2 * (part == 5),
        0,
        1,
    )
    crust = sm(0.12, 0.75, crust) * sm(-1.6, -0.2, Y[:, 2])
    col *= 1 - crust[:, None] * np.array([0.70, 0.69, 0.66])
    inside = sm(-0.3, -1.4, Y[:, 2])[:, None]
    col *= 1 - inside * (1 - np.array([0.92, 0.82, 0.66]))
    if p["kind"] == "hall":
        col = np.where((part == 6)[:, None], np.array([0.30, 0.235, 0.165]) * lum[:, None], col * [0.86, 0.8, 0.7])
    brick = part == 8
    bc = (
        np.array([0.30, 0.165, 0.10])
        * (1 + 0.25 * noise(Y, 4, (1.2, 1.2, 1.2)) + 0.16 * noise(Y, 6, (6, 14, 6)))[:, None]
        * (1 - 0.4 * crust[:, None])
    )
    col = np.where(brick[:, None], bc, col)
    col *= (0.42 + 0.58 * sm(0.15, 0.85, op))[:, None] * (1 - 0.35 * sm(0.02, 0.0, joint) * (part < 6))[:, None]
    img = np.zeros((PX, PX, 3), "f4")
    img[ok] = srgb(np.clip(col, 0.02, 0.85))
    nim = np.full((PX, PX, 2), 0.5, "f4")
    nim[ok] = nm * 0.5 + 0.5
    ix = distance_transform_edt(~ok, return_distances=False, return_indices=True)
    img, nim = img[tuple(ix)], nim[tuple(ix)]
    q8 = lambda v: np.round(np.clip(v, 0, 1) * 255).astype("u1")
    Image.fromarray(q8(img)).save(D / f"{name}_c.png")
    Image.fromarray(np.dstack([q8(nim[..., 0])] * 3 + [q8(nim[..., 1])]), "RGBA").save(D / f"{name}_n.png")
    vk = stone.look((X - N * 0).astype("f8"), P, *T, ys, J, HO)
    mask = np.stack([(vk[:, 0] == 8) * 1.0, (vk[:, 0] == 6) * 1.0, vk[:, 1], np.ones(len(X))], 1).astype("f4")
    np.savez(D / f"{name}.mesh.npz", P=X.astype("f4"), N=N, uv=uv.astype("f4"), F=F, mask=mask)
    print(
        f"{name}: {len(F)} tris {len(X)} verts {nc} charts, {1 / dens * 100 if dens else 0:.1f} cm/texel, filled {ok.mean():.2f}, off {bad.mean():.3f}, mean {col.mean(0).round(2)}, {time.time() - t0:.1f}s",
        flush=True,
    )
