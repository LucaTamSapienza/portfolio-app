"""Cut both halves on the same plane and on the midline, sew them together, smooth the seam."""

import sys
from os.path import join
import numpy as np, trimesh, scipy.sparse as sp

W = sys.argv[1]
d = np.load(join(W, "halves.npz"))
n, o = d["n"], d["o"]


def biggest(m):
    m.merge_vertices()
    return max(m.split(only_watertight=False), key=lambda c: len(c.faces))


def cut(v, f, side):
    m = trimesh.Trimesh(v, f, process=False)
    m = m.slice_plane([0, 0, 0], [1, 0, 0]).slice_plane(o, n * side)
    return biggest(m)


a, b = cut(d["vh"], d["th"], 1), cut(d["vb"], d["tb"], -1)


def seam(m):
    e = m.edges[trimesh.grouping.group_rows(m.edges_sorted, require_count=1)]
    on = np.abs((m.vertices - o) @ n) < 1e-7
    nxt = {i: j for i, j in e if on[i] and on[j]}
    start = next(i for i in nxt if i not in set(nxt.values()))
    L = [start]
    while L[-1] in nxt:
        L.append(nxt[L[-1]])
    return L


A, C = seam(a), seam(b)[::-1]
va, vb = np.array(a.vertices), np.array(b.vertices)
if np.linalg.norm(va[A[0]] - vb[C[0]]) > np.linalg.norm(va[A[0]] - vb[C[-1]]):
    raise SystemExit("seams run in opposite directions")
print("seam", len(A), len(C), "gap mm", 1000 * np.linalg.norm(va[A[0]] - vb[C[0]]), 1000 * np.linalg.norm(va[A[-1]] - vb[C[-1]]))
k = len(va)
V = np.vstack([va, vb])
arc = lambda P: np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] / np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
sa, sc = arc(va[A]), arc(vb[C])
i = j = 0
Z = []
while i < len(A) - 1 or j < len(C) - 1:
    if j == len(C) - 1 or (i < len(A) - 1 and sa[i + 1] <= sc[j + 1]):
        Z.append([A[i + 1], A[i], C[j] + k])
        i += 1
    else:
        Z.append([A[i], C[j] + k, C[j + 1] + k])
        j += 1
F = np.vstack([a.faces, b.faces + k, Z])
m = trimesh.Trimesh(V, F, process=False)
V, F = np.array(m.vertices), np.array(m.faces)
V[np.abs(V[:, 0]) < 2e-4, 0] = 0
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
G = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(V),) * 2).tocsr()
G = ((G + G.T) > 0).astype(float)
G = sp.diags(1 / np.maximum(np.asarray(G.sum(1)).ravel(), 1)) @ G


def knead(V, w, steps, lam=0.6, mu=0.0):
    """Relax only where w > 0 (mu > 0 gives the volume back)."""
    I = np.where(w > 0)[0]
    g, w = G[I], w[I, None]
    for _ in range(steps):
        for l in (lam, -mu) if mu else (lam,):
            D = g @ V - V[I]
            D[V[I, 0] == 0, 0] = 0
            V[I] += l * w * D
    return V


ramp = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1)
f = (V - o) @ n
V = knead(V, ramp(V[:, 2], 0.12, 0.15) * ramp(f, -0.045, -0.015) * (1 - ramp(f, 0.004, 0.016)), 260)
hind = V[:, 1] > 0
top = np.where(hind, 0.085, 0.115)
V = knead(V, ramp(V[:, 2], 0.027, 0.038) * (1 - ramp(V[:, 2], top - 0.02, top)), 110)
print("faces", len(F), "consistent winding", m.is_winding_consistent)
np.savez(join(W, "half.npz"), v=V, f=F)
v2 = V * [-1, 1, 1]
np.savez(join(W, "whole.npz"), v=np.vstack([V, v2]), f=np.vstack([F, F[:, ::-1] + len(V)]))
