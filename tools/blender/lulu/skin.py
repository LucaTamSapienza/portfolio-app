"""Give the mesh Lulù's face, bone weights and a closed mouth.

python skin.py <work dir> <mesh.npz> <out.npz>
Weights of the trunk come from the sphynx, everything on the head is worked out here.
"""

import sys
from os.path import join
import numpy as np, trimesh, scipy.sparse as sp, igl
from scipy.interpolate import RBFInterpolator
from scipy.sparse.csgraph import dijkstra
from scipy.spatial.transform import Rotation as Rot
import shape as sh

W, SRC, OUT = sys.argv[1:4]
JAW_CLOSE = np.radians(18.5)
JAW_SLIDE = np.array([0, -0.0052, 0.0012])  # the source chin is short: shut, it has to come forward too
JAW_PIVOT = sh.head([0, -0.665, 0.245])

d = np.load(SRC)
V, F, mirror = d["v"], d["f"].astype(np.int64), d["mirror"]
n = len(V)
ramp = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1)
smooth = lambda t: t * t * (3 - 2 * t)

# ---- her proportions: landmarks measured on four photographs, everything else pinned
fit = np.load(join(W, "fit.npz"))
L0, L1 = sh.head(fit["src"]), sh.head(fit["src"] + 0.9 * (fit["dst"] - fit["src"]))
names = [str(x) for x in fit["names"]]
pins = sh.head(
    np.array(
        [
            [0, -0.70, 0.45],
            [0, -0.80, 0.42],
            [0.13, -0.60, 0.42],
            [0.15, -0.66, 0.2],
            [0.1, -0.6, 0.1],
            [0, -0.6, 0.02],
            [0, -0.80, 0.10],
            [0.05, -0.80, 0.12],
            [0.176, -0.74, 0.30],
            [0.14, -0.76, 0.20],
            [0, -0.885, 0.36],
            [0.2, -0.45, 0.3],
            [0, -0.45, 0.5],
            [0, -0.45, -0.05],
        ]
    )
)
A = np.vstack([L0, L0 * [-1, 1, 1], pins, pins * [-1, 1, 1]])
D = np.vstack([L1 - L0, (L1 - L0) * [-1, 1, 1], np.zeros((2 * len(pins), 3))])
A, u = np.unique(A.round(6), axis=0, return_index=True)
warp = RBFInterpolator(A, D[u], kernel="linear", smoothing=1e-6)
fade = lambda p: smooth(ramp(-p[:, 1], 0.175, 0.200) * ramp(p[:, 2], 0.18, 0.21))
move = lambda p: p + warp(p) * fade(p)[:, None]
V = move(V)
LM = dict(zip(names, move(L0)))
eye = sh.head(sh.EYE_C)[None]
eye = eye + (np.mean([LM[k] - L0[names.index(k)] for k in ("eye_in", "eye_out", "eye_top", "eye_bot")], 0))
eye = eye[0]
eye_r = sh.EYE_R * sh.H

E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
G = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)).tocsr()
G = ((G + G.T) > 0).astype(float)
C = G.tocoo()
Gl = sp.coo_matrix((np.linalg.norm(V[C.row] - V[C.col], axis=1), (C.row, C.col)), (n, n)).tocsr()
P = sp.diags(1 / np.asarray(G.sum(1)).ravel()) @ G


def relax(w, steps, hold=0.4):
    for _ in range(steps):
        w = hold * w + (1 - hold) * (P @ w)
    return w


# ---- trunk and legs
s = np.load(join(W, "sphynx.npz"))
clean = lambda g: "_".join(g.split("_")[:-1]).replace(".L", "_l").replace(".R", "_r") if g[-1].isdigit() else g
groups = [clean(str(g)) for g in s["groups"]]
sv, sf, sw = sh.body(s["Sphinx_Cat_material_v"]), s["Sphinx_Cat_material_f"].astype(np.int64), s["weights"]
_, fi, cp = igl.signed_distance(V, sv, sf)[:3]
tri = sf[fi]
a, b, c = sv[tri[:, 0]], sv[tri[:, 1]], sv[tri[:, 2]]
bc = igl.barycentric_coordinates(cp, a, b, c)
raw = np.einsum("ij,ijk->ik", bc, sw[tri])
bones = []
cols = []


def put(name, w):
    if name in bones:
        cols[bones.index(name)] += w
    else:
        bones.append(name)
        cols.append(w.copy())


for g, w in zip(groups, raw.T):
    if "digit" in g:
        g = ("hand_" if g[0] == "f" else "foot_") + g[-1]
    elif g.startswith(("ear", "jaw", "eye", "tongue", "head")):
        g = "head"
    elif g.startswith("tail"):
        g = "hips"
    elif "root" in g.lower():
        g = "hips"
    put(g, w)
T = np.array(cols).T
T = relax(T, 14)
# legs belong to their own side
side = V[:, 0]
for i, g in enumerate(bones):
    if g.endswith("_l"):
        T[:, i] *= ramp(side, -0.006, 0.006)
    if g.endswith("_r"):
        T[:, i] *= ramp(-side, -0.006, 0.006)


def over(name, w):
    """Lay a bone over what is there."""
    global T
    T = T * (1 - w)[:, None]
    if name not in bones:
        bones.append(name)
        T = np.c_[T, np.zeros(n)]
    T[:, bones.index(name)] += w


# ---- paws: one bone for all toes
for sgn, q in ((1, "l"), (-1, "r")):
    on = side * sgn > 0
    over(
        f"toes_f_{q}",
        on * (V[:, 1] < -0.1) * (V[:, 1] > -0.215) * smooth(ramp(-V[:, 1] - 0.55 * (V[:, 2] - 0.014), 0.156, 0.176)) * (V[:, 2] < 0.05),
    )
    over(f"toes_h_{q}", on * (V[:, 1] > 0.03) * smooth(ramp(-V[:, 1] - 0.55 * (V[:, 2] - 0.014), -0.096, -0.076)) * (V[:, 2] < 0.045))

# ---- the breast between the arms belongs to the chest, or a raised paw pulls it out like a beak
k_ = (1 - smooth(ramp(np.abs(V[:, 0]), 0.008, 0.030))) * smooth(ramp(V[:, 2], 0.105, 0.135)) * (V[:, 1] < 0)
for i, b in enumerate(list(bones)):
    if str(b).startswith(("upperarm", "forearm", "scapula", "jnt_shoulder", "jnt_elbow")):
        T[:, bones.index("chest")] += T[:, i] * k_
        T[:, i] *= 1 - k_

# neck and breast fold over a long way, like loose skin does
m_ = (smooth(ramp(-V[:, 1], 0.10, 0.15)) * smooth(ramp(V[:, 2], 0.135, 0.175)))[:, None]
T = T * (1 - m_) + relax(T, 22) * m_

# ---- tail
t = s["bones"].tolist()
tb = [next(i for i, x in enumerate(t) if str(x).startswith(f"tail_0{k}")) for k in range(1, 10)]
ty = sh.tail(sh.body(s["heads"][tb]))[:, 1]
te = sh.tail(sh.body(s["tails"][tb[-1:]]))[:, 1]
mid = np.r_[(ty + np.r_[ty[1:], te]) / 2]
on = smooth(ramp(V[:, 1], 0.098, 0.128)) * smooth(ramp(V[:, 2], 0.195, 0.212))
tail = np.array([np.interp(V[:, 1], mid, np.eye(9)[k]) for k in range(9)]).T
for k in range(9):
    pass
rest = 1 - on
T *= rest[:, None]
for k in range(9):
    bones.append(f"tail_0{k + 1}")
    T = np.c_[T, on * tail[:, k]]

# ---- head: rigid from behind the ears on, soft on the neck
f = (-(V[:, 1] + 0.183) + 0.25 * (V[:, 2] - 0.285)) / np.hypot(1, 0.25)
hw = smooth(ramp(f, -0.034, 0.014)) * smooth(ramp(V[:, 2], 0.212, 0.250))  # the throat is neck, not head


over("head", relax(hw, 8))


def nearest(p):
    return int(np.argmin(np.linalg.norm(V - p, axis=1)))


def geo(points):
    return dijkstra(Gl, indices=[nearest(p) for p in points], min_only=True)


def both(p):
    p = np.atleast_2d(p)
    return np.vstack([p, p * [-1, 1, 1]])


# ---- jaw, while the mouth is still open: who is nearer along the skin, the chin or the skull
chin = geo(both(sh.head([[0.0, -0.80, 0.105], [0.02, -0.825, 0.125], [0.0, -0.80, 0.150], [0.03, -0.76, 0.13]])))
skull = geo(
    both(
        sh.head(
            [
                [0.0, -0.90, 0.165],
                [0.05, -0.87, 0.155],
                [0.085, -0.83, 0.18],
                [0.12, -0.74, 0.22],
                [0.09, -0.62, 0.10],
                [0.0, -0.63, 0.09],
                [0.0, -0.80, 0.20],
            ]
        )
    )
)
jaw = smooth(ramp(skull / (skull + chin), 0.36, 0.64)) * (V[:, 1] < -0.17) * (V[:, 2] > 0.215)
jaw = relax(jaw, 4)
over("jaw", jaw)

# ---- ears
for sgn, q in ((1, "l"), (-1, "r")):
    m = [sgn, 1, 1]
    tip, inn, out = LM["ear_tip"] * m, LM["ear_in"] * m, LM["ear_out"] * m
    base = (inn + out) / 2
    ax = (tip - base) / np.linalg.norm(tip - base)
    h = (V - base) @ ax / np.linalg.norm(tip - base)
    near = geo([tip])
    on = (side * sgn > 0) * (near < 0.085) * (V[:, 1] < -0.15)
    w1 = smooth(ramp(h, -0.12, 0.30)) * on
    w2 = smooth(ramp(h, 0.35, 0.85)) * on
    over(f"ear_01_{q}", relax(w1, 3))
    over(f"ear_02_{q}", relax(w2, 2))

# ---- lids: they slide over the ball, turning around the line between the two corners
lids, droop = {}, []
for sgn, q in ((1, "l"), (-1, "r")):
    m = np.array([sgn, 1, 1])
    c0 = eye * m
    ci, co, top, bot = (LM[k] * m for k in ("eye_in", "eye_out", "eye_top", "eye_bot"))
    axis = (co - ci) / np.linalg.norm(co - ci)
    look = np.cross(axis, top - bot)
    look *= np.sign(look @ (np.mean([ci, co, top, bot], 0) - c0))
    look /= np.linalg.norm(look)
    upv = np.cross(look, axis)
    upv *= np.sign(upv[2])
    r = V - c0
    rho = np.linalg.norm(r, axis=1)
    ang = np.degrees(np.arctan2(r @ upv, r @ look))  # 0 at the line of the corners
    across = np.degrees(np.arctan2(r @ axis, np.hypot(r @ look, r @ upv)))
    a_top = np.degrees(np.arctan2((top - c0) @ upv, (top - c0) @ look))
    a_bot = np.degrees(np.arctan2((bot - c0) @ upv, (bot - c0) @ look))
    on = (side * sgn > 0) * (r @ look > -0.001) * (1 - ramp(rho, eye_r + 0.0045, eye_r + 0.0075))
    wide = np.clip(1 - (np.abs(across) / 62) ** 4, 0, 1)
    up = on * wide * (ang > (a_top + a_bot) / 2) * (1 - smooth(ramp(ang, a_top + 10, a_top + 34)))
    lo = on * wide * (ang <= (a_top + a_bot) / 2) * (1 - smooth(ramp(-ang, -a_bot + 8, -a_bot + 28)))
    over(f"lid_up_{q}", up)
    over(f"lid_lo_{q}", lo)
    lids[q] = np.array([c0, axis, look, upv])
    # at rest she is calm, not startled: the upper lid cuts the top of the iris
    droop.append((up, sgn * axis, 6.0, c0))
    droop.append((lo, sgn * axis, -2.0, c0))
    print("lids", q, "open from", round(a_bot), "to", round(a_top), "verts", (up > 0.5).sum(), (lo > 0.5).sum())

for w_, ax_, deg, c_ in droop:
    ax_ = ax_ / np.linalg.norm(ax_)
    t_ = np.radians(deg) * np.clip(w_, 0, 1)[:, None]
    r_ = V - c_
    V = c_ + r_ * np.cos(t_) + np.cross(ax_, r_) * np.sin(t_) + ax_ * (r_ @ ax_)[:, None] * (1 - np.cos(t_))
T = np.clip(T, 0, None)
# four bones per vertex, as every engine wants
k = np.argsort(-T, axis=1)[:, 4:]
np.put_along_axis(T, k, 0, axis=1)
T[T < 0.004] = 0
T /= T.sum(1, keepdims=True)
# close the mouth
wj = T[:, bones.index("jaw")][:, None]
R = Rot.from_euler("x", -JAW_CLOSE)
open_ = V.copy()
V = V * (1 - wj) + (R.apply(V - JAW_PIVOT) + JAW_PIVOT + JAW_SLIDE) * wj
print("bones", len(bones), "empty", [b for b, x in zip(bones, T.sum(0)) if x < 1e-3])
np.savez(
    OUT,
    v=V,
    f=F,
    mirror=mirror,
    open=open_,
    weights=T.astype(np.float32),
    bones=np.array(bones),
    jaw_pivot=JAW_PIVOT + JAW_SLIDE,
    eye=eye,
    eye_r=eye_r,
    lids_l=lids["l"],
    lids_r=lids["r"],
    names=np.array(names),
    landmarks=np.array([LM[k] for k in names]),
)
