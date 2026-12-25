# The fist that has not let go of the spear, made bone by bone: a hand closed on a pole is where people look for the mistake.
#   uv run --with numpy --with scipy --with scikit-image python hand.py <work> [voxel]
# Everything is measured around the shaft: how far from its middle, at what angle (0 is her left, -90 is the front), how high. Writes hand_high.npz.
import sys, numpy as np
from pathlib import Path
from scipy import ndimage as nd
from skimage.measure import marching_cubes
sys.path.insert(0, str(Path(__file__).parent)); from plan import *
W = Path(sys.argv[1]); VOX = float(sys.argv[2]) if len(sys.argv) > 2 else .009; ax = spear_axis(); O = spear_at(HAND_AT); e1 = np.array([1., 0, 0]); e1 -= ax * (e1 @ ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
at = lambda r, a, z: np.array([r * np.cos(np.radians(a)), r * np.sin(np.radians(a)), z]); world = lambda p: O + np.outer(p[:, 0], e1) + np.outer(p[:, 1], e2) + np.outer(p[:, 2], ax); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
LO, HI = np.array([-.62, -.62, -2.35]), np.array([1.15, 2.25, 1.02]); N = np.ceil((HI - LO) / VOX).astype(int); D = np.full(N, 9., "f4"); axes = [LO[k] + VOX * np.arange(N[k]) for k in range(3)]
def block(c, r):
    """Only the voxels that a piece can reach."""
    a = np.clip(((np.asarray(c) - r - LO) / VOX).astype(int), 0, N); b = np.clip(((np.asarray(c) + r - LO) / VOX).astype(int) + 2, 0, N); s = tuple(slice(i, j) for i, j in zip(a, b)); return s, np.stack(np.meshgrid(*[axes[k][s[k]] for k in range(3)], indexing="ij"), -1).astype("f4")
def melt(a, b, k): h = np.clip(k - np.abs(a - b), 0, None) / k; return np.minimum(a, b) - h * h * k * .25
def cone(P, a, b, ra, rb, flat=None, thin=1.0):
    """A bone with its flesh: thicker at one end. `flat` is a direction in which it is thinner."""
    a, b = np.asarray(a, "f4"), np.asarray(b, "f4"); d = b - a; q = P - a; t = np.clip((q @ d) / (d @ d), 0, 1)[..., None]; q = q - t * d
    if flat is not None: q = q + np.asarray(flat, "f4") * ((q @ np.asarray(flat, "f4")) * (1 / thin - 1))[..., None]
    return np.linalg.norm(q, axis=-1) - (ra + (rb - ra) * t[..., 0])
def ball(P, c, r): q = (P - np.asarray(c, "f4")) / np.asarray(r, "f4"); k = np.linalg.norm(q, axis=-1); return (k - 1) * min(np.atleast_1d(r))
def put(a, b, ra, rb, k=.06, **o): c = (np.asarray(a) + b) / 2; s, P = block(c, np.linalg.norm(np.asarray(b) - a) / 2 + max(ra, rb) * 1.6 + .12); D[s] = melt(D[s], cone(P, a, b, ra, rb, **o), k)
unit = lambda v: v / np.linalg.norm(v)

# ---- the forearm, out of the water and up to the wrist; then the back of the hand, one bone for each finger
WR = at(1.02, 86, -.20); el = [WR, WR + [.05, .34, -.26], WR + [.08, .56, -.85], WR + [.08, .66, -1.95]]; rr = [.225, .235, .31, .37]
for i in range(3):
    for s in (-1, 1): put(el[i] + np.array([.05, 0, .02]) * s, el[i + 1] + np.array([.07, 0, .02]) * s, rr[i], rr[i + 1], .16)
put(WR + [.17, .04, .04], WR + [.17, .06, .05], .085, .085, .14)        # the bone that sticks out of a wrist
# height, thickness; then knuckle, middle joint, last joint and tip, as distance and angle: no two fingers hold in the same way
F = {"index": (.372, .109, (.500, -1), (.302, -56), (.298, -113), (.292, -164), .10), "middle": (.140, .113, (.545, -5), (.306, -61), (.296, -122), (.287, -177), .015), "ring": (-.095, .107, (.525, -8), (.300, -55), (.290, -117), (.282, -170), -.035), "pinky": (-.312, .092, (.455, -9), (.283, -47), (.268, -98), (.262, -146), -.075)}
fingers = {}
for name, (z, r, m, p, d, t, slope) in F.items():
    J = [at(*m, z + slope * .5), at(*p, z + slope * .1), at(*d, z - slope * .35), at(*t, z - slope * .8 - .012)]; fingers[name] = (J, r)
    put(WR + [.06, -.08, .55 * z], J[0] + [0, .03, 0], .15, r * 1.12, .16)
put(WR + [-.10, -.12, .03], at(.52, 66, .30), .20, .15, .16); put(WR + [-.02, -.10, -.10], at(.44, 45, -.22), .19, .15, .16); put(at(.62, 60, .02), at(.40, 40, .02), .22, .16, .16)      # ball of the thumb, heel of the hand, palm
put(at(.50, 70, .33), at(.50, 22, .33), .115, .10, .12)        # the web between thumb and first finger
for name, (J, r) in fingers.items(): a = WR + [.12, -.05, .30 * F[name][0]]; b = J[0] + unit(np.array([*J[0][:2], 0])) * r * .55; m = (a + b) / 2 + [.105, .035, 0]; put(a + [.03, .03, 0], m, .035, .032, .07); put(m, b, .032, .034, .07)        # the cords on the back of a hand that holds tight
hand = D.copy(); D[:] = 9
for name, (J, r) in fingers.items():
    keep = D.copy(); D[:] = 9; out = [unit(np.array([q[0], q[1], 0])) for q in J]; up = np.array([0, 0, 1.])
    put(J[0], J[1], r * 1.10, r * .97, .03); put(J[0] * .35 + J[1] * .65, J[0] * .7 + J[1] * .3, r * .98, r * 1.10, .05)        # flesh between two joints swells and is squeezed at the folds
    put(J[1], J[2], r * .96, r * .87, .03); put(J[1] * .65 + J[2] * .35, J[1] * .4 + J[2] * .6, r * .985, r * .95, .04); put(J[2], J[3], r * .87, r * .74, .03); put(J[2] * .45 + J[3] * .55, J[3], r * .88, r * .78, .05)
    for q, o, k in ((J[0], out[0], 1.0), (J[1], out[1], .74), (J[2], out[2], .56)): put(q + o * r * .34 - up * r * .22, q + o * r * .34 + up * r * .22, r * k * .84, r * k * .84, .06)      # knuckles
    for j, (q, o) in enumerate(zip(J[1:3], out[1:3])):            # skin folded over the joints: two or three short lines across the back, one deep one inside
        along = unit(J[j + 2] - J[j])
        for w, deep in ((-.26, .0035), (.02, .0065), (.24, .003)): s, P = block(q + o * r * .8, r * 1.3); c = q + along * r * w; h = (P - c) @ along.astype("f4") + .10 * r * np.sin(((P - c) @ up.astype("f4")) / r * 2.2 + w * 9); D[s] += deep * np.exp(-(h / .0125) ** 2) * sm(.55 * r, 1.05 * r, (P - q) @ o.astype("f4"))
    # the nail: a plate that sits in the flesh, with a groove round it and a free edge
    a, o = unit(J[3] - J[2]), out[3]; o = unit(o - a * (o @ a) + a * .10); w = np.cross(a, o); c = J[3] + a * r * .10 + o * r * .62; s, P = block(c, r * 1.8); q = P - c.astype("f4"); x, y, h = q @ w.astype("f4"), q @ a.astype("f4"), q @ o.astype("f4"); e = np.abs(x / (r * .58)) ** 3 + np.abs(y / (r * .70)) ** 3.2
    curve = h + x * x / (r * 1.25) - r * .085; D[s] += .016 * np.exp(-((e - 1.12) / .20) ** 2) * sm(-.4 * r, 0, h); D[s] = np.minimum(D[s], np.maximum(np.maximum(curve, -h - r * .5 - x * x / r), (e ** (1 / 3) - 1) * r * .58))
    D[:] = np.minimum(keep, D) if name == "index" else melt(keep, D, .026)           # finger against finger: they touch, they do not melt
fing = D.copy(); D[:] = 9
# ---- the thumb closes over the other side, on top of the first finger
T = [at(.72, 74, .20), at(.46, 98, .43), at(.322, 163, .575), at(.306, 229, .528)]; r = .132; put(WR + [-.10, -.10, .05], T[0], .19, .175, .1); put(T[0], T[1], .175, r * 1.10, .1); put(T[1], T[2], r * 1.05, r * .92, .04); put(T[1] * .6 + T[2] * .4, T[1] * .3 + T[2] * .7, r * 1.02, r * .98, .05); put(T[2], T[3], r * .93, r * .80, .04); put(T[2] * .4 + T[3] * .6, T[3], r * 1.0, r * .84, .05); o = unit(np.array([*T[2][:2], .25])); put(T[2] + o * r * .3 - [0, 0, .03], T[2] + o * r * .3 + [0, 0, .03], r * .74, r * .74, .06); put(T[1] + unit(np.array([*T[1][:2], 0])) * .03, T[1], r * 1.0, r * 1.0, .07)
for w, deep in ((-.28, .004), (.0, .007), (.3, .0035)): al = unit(T[3] - T[1]); s, P = block(T[2] + o * r * .8, r * 1.3); c = T[2] + al * r * w; h = (P - c) @ al.astype("f4"); D[s] += deep * np.exp(-(h / .0125) ** 2) * sm(.5 * r, 1.0 * r, (P - T[2]) @ o.astype("f4"))
a = unit(T[3] - T[2]); o = unit(np.array([*unit(T[3][:2]) * .8, .60])); o = unit(o - a * (o @ a) + a * .08); w = np.cross(a, o); c = T[3] + a * r * .12 + o * r * .66; s, P = block(c, r * 1.8); q = P - c.astype("f4"); x, y, h = q @ w.astype("f4"), q @ a.astype("f4"), q @ o.astype("f4"); e = np.abs(x / (r * .60)) ** 3 + np.abs(y / (r * .72)) ** 3.2; D[s] += .018 * np.exp(-((e - 1.12) / .20) ** 2) * sm(-.4 * r, 0, h); D[s] = np.minimum(D[s], np.maximum(np.maximum(h + x * x / (r * 1.25) - r * .09, -h - r * .5 - x * x / r), (e ** (1 / 3) - 1) * r * .60))
D = np.minimum(melt(hand, fing, .055), melt(D, hand, .10)); D = melt(D, np.full_like(D, 9), .01)
# ---- what a few centuries took: the tip of the little finger, a corner of the third, a flake off the back of the hand
def broken(c, n, seed, r):
    s, P = block(c, r); q = P - np.asarray(c, "f4"); g = np.random.default_rng(seed); n = unit(np.array(n, float)).astype("f4"); shape = q.shape[:3]; rough = nd.gaussian_filter(g.normal(size=shape), 3); rough = rough / rough.std() * .009 + nd.gaussian_filter(g.normal(size=shape), 9) * .6; D[s] = np.maximum(D[s], np.where(np.linalg.norm(q, axis=-1) < r * .97, q @ n + rough, -9))
J = fingers["pinky"][0]; broken(J[3] + unit(J[3] - J[2]) * .012, J[3] - J[2] + [0, 0, -.06], 5, .15); J = fingers["ring"][0]; broken(J[1] + unit(np.array([*J[1][:2], 0])) * .112 + [0, 0, -.055], [*unit(J[1][:2]), -1.1], 8, .10)
s, P = block([0, 0, 0], .9); D[s] = np.maximum(D[s], SHAFT * .94 - np.hypot(P[..., 0], P[..., 1]))        # the shaft goes through
D = nd.gaussian_filter(D, .55); V, I, _, _ = marching_cubes(np.pad(D, 1, constant_values=9), 0, spacing=(VOX,) * 3); V = V + LO - VOX; V = V.astype("f4"); I = I[:, ::-1]
# one piece only: voxels leave crumbs
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
_, lab = connected_components(coo_matrix((np.ones(len(I) * 2), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), shape=(len(V),) * 2)); I = I[lab[I[:, 0]] == np.bincount(lab).argmax()]; k, inv = np.unique(I, return_inverse=True); V, I = V[k], inv.reshape(-1, 3)
f = V[I]; n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); vol = (f[:, 0] * n).sum() / 6; I = I[:, ::-1] if vol < 0 else I
np.savez(W / "hand_high.npz", P=world(V).astype("f4"), I=I.astype("i4")); print("hand", len(V), "points", len(I), "triangles", world(V).min(0).round(2), world(V).max(0).round(2), "volume", abs(vol).round(3))
