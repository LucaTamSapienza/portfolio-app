"""Where every texel of the coat sits on the body at rest, plus how the hair lies and how long it is.

python texels.py <uv.npz> <skin.npz> <out dir> [size]
"""

import sys
from os.path import join
import numpy as np, igl, scipy.sparse as sp
from scipy import ndimage as nd

UV, SKIN, OUT = sys.argv[1:4]
S = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
d, u = np.load(SKIN), np.load(UV)
V, F = d["v"], d["f"].astype(np.int64)
uv, region = u["uv"], u["region"]
LM = dict(zip([str(x) for x in d["names"]], d["landmarks"]))
B = [str(b) for b in d["bones"]]
T = d["weights"]
n = len(V)
N = igl.per_vertex_normals(V, F)
ramp = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1)
smooth = lambda t: t * t * (3 - 2 * t)

E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
G = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)).tocsr()
G = ((G + G.T) > 0).astype(float)
P = sp.diags(1 / np.asarray(G.sum(1)).ravel()) @ G

# the coat runs away from the nose, all the way to the tip of the tail and down the legs
nose = int(np.argmin(np.linalg.norm(V - LM["nose_b"], axis=1)))
from scipy.sparse.csgraph import dijkstra

C = G.tocoo()
Gl = sp.coo_matrix((np.linalg.norm(V[C.row] - V[C.col], axis=1), (C.row, C.col)), (n, n)).tocsr()
D = dijkstra(Gl, indices=nose)
for _ in range(12):
    D = 0.5 * D + 0.5 * (P @ D)
grad = (igl.grad(V, F) @ D).reshape(3, -1).T
A = igl.doublearea(V, F) / 2
comb = np.zeros((n, 3))
for k in range(3):
    np.add.at(comb, F[:, k], grad * A[:, None])
w = lambda *names: sum(T[:, B.index(b)] for b in names if b in B)
legs = w(*[b for b in B if b.startswith(("upperarm", "forearm", "hand", "toes", "thigh", "shin", "foot", "jnt"))])
tail = w(*[b for b in B if b.startswith("tail")])
head = w("head", "jaw", *[b for b in B if b.startswith(("ear", "lid"))])
trunk = 1 - np.clip(legs + tail + head, 0, 1)
comb /= np.linalg.norm(comb, axis=1)[:, None] + 1e-9
comb += trunk[:, None] * np.array([0, 0.45, -0.35]) + legs[:, None] * np.array([0, 0.25, -0.5]) + tail[:, None] * np.array([0, 1.0, 0.0])
for _ in range(6):
    comb = 0.5 * comb + 0.5 * (P @ comb)
comb -= (comb * N).sum(1)[:, None] * N
comb /= np.linalg.norm(comb, axis=1)[:, None] + 1e-9

# ---- length of the hair in millimetres
x, y, z = V.T
ax = np.abs(x)


def bump(c, r):
    q = (np.c_[ax, y, z] - np.asarray(c)) / np.asarray(r)
    return np.exp(-(q**2).sum(1))


dn = np.linalg.norm(np.c_[ax, y, z] - LM["nose_b"], axis=1)
belly = smooth(ramp(-N[:, 2], 0.25, 0.8)) * trunk
L = np.full(n, 15.0)
L += 9 * belly
L += 4 * smooth(ramp(-y, 0.10, 0.16)) * trunk * smooth(ramp(-N[:, 1], 0.1, 0.7))  # chest
L = L * (1 - legs) + legs * (4.0 + 9 * smooth(ramp(z, 0.03, 0.13)))
L = L * (1 - tail) + tail * (17 - 11 * smooth(ramp(y, y.max() - 0.035, y.max())))  # the tip closes like a brush
face = 2.4 + 4.6 * smooth(ramp(dn, 0.030, 0.062)) + 6.0 * smooth(ramp(dn, 0.062, 0.095))
L = L * (1 - head) + head * face
ear = w(*[b for b in B if b.startswith("ear")])
L = L * (1 - smooth(ramp(ear, 0.2, 0.8))) + 1.7 * smooth(ramp(ear, 0.2, 0.8))
for _ in range(5):
    L = 0.5 * L + 0.5 * (P @ L)
eye = d["eye"]
de = np.linalg.norm(np.c_[ax, y, z] - eye, axis=1) - float(d["eye_r"])
L *= 0.25 + 0.75 * smooth(ramp(de, 0.0012, 0.009))
paws = smooth(ramp(0.030 - z, 0, 0.015))
L = L * (1 - paws) + 3.4 * paws
# bare skin: nose leather, pads, mouth, inside of the lids
bare = np.zeros(n)
vr = np.zeros((n, 6))
for k in range(3):
    np.add.at(vr, (F[:, k], region), 1)
bare = np.maximum(bare, vr[:, 3] / vr.sum(1))
nose_ = (
    (z < LM["nose"][2] - 0.0002 + 0.12 * (LM["nose"][0] - ax))
    & (z > LM["nose_b"][2] + 0.0004 + 0.80 * ax)
    & (y < LM["nose"][1] + 0.0035)
    & (ax < LM["nose"][0] - 0.0002)
)
bare = np.maximum(bare, nose_)
L *= 1 - smooth(ramp(bare, 0.3, 0.9))
inner = vr[:, 2] / vr.sum(1)
L = L * (1 - inner) + inner * 2.2
print("length mm", L.min().round(2), L.max().round(2), "mean", L.mean().round(2))

# ---- raster
ids = np.full((S, S), -1, np.int32)
bc = np.zeros((S, S, 3), np.float32)
q = uv * S - 0.5
for i, t in enumerate(q):
    lo = np.maximum(np.floor(t.min(0) - 0.7).astype(int), 0)
    hi = np.minimum(np.ceil(t.max(0) + 0.7).astype(int), S - 1)
    X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
    a, b, c = t
    den = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(den) < 1e-9:
        continue
    w1 = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / den
    w2 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / den
    w0 = 1 - w1 - w2
    m = np.minimum(np.minimum(w0, w1), w2) > -0.02
    ids[Y[m], X[m]] = i
    bc[Y[m], X[m]] = np.stack([w0[m], w1[m], w2[m]], -1)
on = ids >= 0
pull = lambda a: np.einsum("ij,ijk->ik", bc[on], a[F[ids[on]]].reshape(on.sum(), 3, -1)).astype(np.float32)
out = dict(
    on=on,
    pos=pull(V),
    nor=pull(N),
    comb=pull(comb),
    length=pull(L[:, None])[:, 0],
    region=region[ids[on]].astype(np.int8),
    weights=pull(np.c_[legs, tail, head, ear, inner]),
)
# bitangent frame: which way the hair lies in the texture
e1, e2 = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]
a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
r = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
r = np.where(np.abs(r) < 1e-12, 1e-12, r)
Tu = (e1 * b[:, 1:2] - e2 * a[:, 1:2]) / r[:, None]
Tv = (e2 * a[:, 0:1] - e1 * b[:, 0:1]) / r[:, None]
c = out["comb"]
fu, fv = (c * Tu[ids[on]]).sum(1), (c * Tv[ids[on]]).sum(1)
flow = np.c_[fu, fv]
flow /= np.linalg.norm(flow, axis=1)[:, None] + 1e-9
out["flow"] = flow.astype(np.float32)
np.savez(join(OUT, f"texels_{S}.npz"), **out)
np.savez(join(OUT, "coat.npz"), comb=comb, length=L, nor=N, bare=bare)
# nearest covered texel, to bleed colours past the borders
idx = nd.distance_transform_edt(~on, return_distances=False, return_indices=True)
np.save(join(OUT, f"bleed_{S}.npy"), idx.astype(np.int16))
print("texels", on.mean().round(3))
