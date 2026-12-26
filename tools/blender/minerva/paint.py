# A hundred years of rain on marble: colour and roughness of the head, worked out from its own shape.
#   uv run --with numpy --with scipy --with pillow python paint.py <work>
import sys, numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage as nd
from PIL import Image
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan import *

W = sys.argv[1]
S = 2048
H = np.load(f"{W}/high.npz")
P, N = H["P"].astype("f8"), H["N"].astype("f8")
rng = np.random.default_rng(12259)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def noise(p, f, seed=0, octaves=4, gain=0.5):
    out, amp, tot = 0, 1, 0
    for o in range(octaves):
        q = p * f * 2**o + 17.3 * (seed + o)
        i = np.floor(q).astype(np.int64)
        t = (q - i).astype("f4")
        t = t * t * (3 - 2 * t)
        r = 0
        for c in range(8):
            d = (c & 1, c >> 1 & 1, c >> 2 & 1)
            h = (
                (i[..., 0] + d[0]) * 374761393 + (i[..., 1] + d[1]) * 668265263 + (i[..., 2] + d[2]) * 1274126177 + (seed + o) * 9176
            ) & 0xFFFFFFFF
            h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
            h = (((h ^ (h >> 16)) & 0xFFFFFFFF) / 0xFFFFFFFF).astype("f4")
            w = 1
            for k in range(3):
                w = w * (t[..., k] if d[k] else 1 - t[..., k])
            r = r + h * w
        out = out + amp * (r * 2 - 1)
        tot += amp
        amp *= gain
    return out / tot


# where every texel is
d = np.load(f"{W}/unfolded.npz")
V, F, U = d["P"], d["I"], d["U"]
V = np.c_[V[:, 0], V[:, 2], -V[:, 1]]
pos = np.full((S, S, 3), np.nan, "f4")
for t in F:
    q = U[t] * S
    q[:, 1] = S - q[:, 1]
    lo = np.floor(q.min(0)).astype(int)
    hi = np.ceil(q.max(0)).astype(int)
    lo = np.maximum(lo - 1, 0)
    hi = np.minimum(hi + 1, S)
    X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
    a, b, c = q
    D = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(D) < 1e-9:
        continue
    u = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / D
    v = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / D
    w = 1 - u - v
    e = -0.02
    k = (u >= e) & (v >= e) & (w >= e)
    if k.any():
        pos[Y[k].astype(int), X[k].astype(int)] = u[k, None] * V[t[0]] + v[k, None] * V[t[1]] + w[k, None] * V[t[2]]
full = ~np.isnan(pos[..., 0])
print("covered", round(full.mean(), 3))
at = pos[full].astype("f8")
tree = cKDTree(P)
near = tree.query(at, workers=6)[1]
n = N[near]

# rain: drops slide down the stone, pick up soot where the rain never beats, leave it where they slow down
lane = lambda q: np.c_[noise(q, 6, 7, 2), np.zeros(len(q)), noise(q, 6, 8, 2)] * 0.22


def slide(start):
    q = P[start].copy()
    run = np.zeros(len(P))
    alive = np.ones(len(q), bool)
    for step in range(560):
        i = tree.query(q[alive], workers=6)[1]
        m = N[i]
        g = np.array([0, -1.0, 0]) - m * (-m[:, 1:2])
        sl = np.linalg.norm(g, axis=1)
        g /= sl[:, None] + 1e-6
        g += lane(q[alive])
        np.add.at(run, i, 1.0)
        nx = P[i] + g * 0.012
        q[alive] = nx
        j = np.where(alive)[0]
        alive[j[(m[:, 1] < -0.72) | (nx[:, 1] < 0.02) | (sl < 0.06)]] = False
        if not alive.any():
            break
    # each track as wide as a trickle
    hot = np.where(run > 0)[0]
    T2 = cKDTree(P[hot])
    dist, k = T2.query(at, k=8, workers=6, distance_upper_bound=0.03)
    val = np.where(np.isfinite(dist), run[hot][np.minimum(k, len(hot) - 1)], 0)
    f = (val * np.exp(-((np.where(np.isfinite(dist), dist, 9) / 0.011) ** 2))).sum(1)
    return 1 - np.exp(-f / np.percentile(f[f > 0], 82))


flow = slide(rng.choice(np.where((N[:, 1] > 0.15) & (P[:, 1] > 0.5))[0], 9000))
print("trickles", round(flow.mean(), 3))
# what the crest and the shaft have been giving to the stone for a century: copper, washed down and dried green
B_ = np.load(f"{W}/bronze.npz")
crest = B_["P"][np.unique(B_["I"][B_["names"] == "crest"])]
crest = np.c_[crest[:, 0], crest[:, 2], -crest[:, 1]]
dc = cKDTree(crest).query(P, workers=6)[0]
A_ = np.array(SPEAR[0], float)
ax_ = spear_axis()
shaft = lambda p: np.linalg.norm(np.cross(np.c_[p[:, 0], -p[:, 2], p[:, 1]] - A_, ax_), axis=1)
ds = shaft(P)
green = np.maximum(
    slide(rng.choice(np.where((dc < 0.09) & (P[:, 1] > 3))[0], 1500)), slide(rng.choice(np.where(ds < SHAFT + 0.05)[0], 700))
)
stain = np.maximum(sm(0.17, 0.03, cKDTree(crest).query(at, workers=6)[0]), sm(SHAFT + 0.13, SHAFT + 0.01, shaft(at)))


def sheet(f):
    """A bake is empty, or half empty, along the border of every island: there it takes what its neighbours have, or the paint would find dirt on every seam."""
    a = np.load(f"{W}/{f}.npy").astype("f4")
    got = nd.zoom(full, a.shape[0] / S, order=0) & (
        nd.uniform_filter((np.load(f"{W}/normal.npy").astype("f4").sum(2) > 0.05).astype("f4"), 3)[:: S // a.shape[0], :: S // a.shape[0]]
        > 0.999
    )
    got = nd.binary_erosion(got, iterations=1)
    i = nd.distance_transform_edt(~got, return_distances=False, return_indices=True)
    return a[i[0], i[1]]


shade = sheet("shade")[..., 0]
shade = nd.zoom(shade, S / shade.shape[0], order=1)[full]
mk = sheet("marks")[full]
FACE = np.array([0.17, 1.95, 1.10])
face_ = np.exp(-((np.linalg.norm((at - FACE) / [0.74, 0.92, 0.75], axis=1)) ** 4))
mk[:, 2] *= 1 - 0.9 * face_  # no crack crosses her face
nm = sheet("normal")
y = at[:, 1]
up = n[:, 1]
hide = 1 - sm(0.25, 0.85, shade)
big = noise(at, 0.9, 1)
mid = noise(at, 3.5, 2)
fine = noise(at, 22, 3)
grit = noise(at, 90, 4, 2)
warp = np.stack([noise(at, 1.3, 50 + k) for k in range(3)], 1)
vein = 1 - np.abs(noise(at * [1, 1.7, 1] + warp * 0.5, 1.1, 5, 5))
vein = sm(0.93, 0.99, vein)
C = np.array([0.60, 0.555, 0.475]) * (1 + 0.09 * big + 0.08 * mid + 0.05 * fine + 0.05 * grit)[:, None]
mix = lambda C, c, k: C + (np.asarray(c) * (1 + 0.16 * fine + 0.1 * grit)[:, None] - C) * np.clip(k, 0, 1)[:, None]
C = mix(C, [0.36, 0.34, 0.32], vein * 0.42)
C = mix(C, [0.50, 0.40, 0.27], sm(0.05, 0.55, mid + big * 0.6) * 0.34)  # iron in the marble, ochre after a century
# where rain never beats soot turns to crust; where it runs the stone is washed, and its edges are black
beat = sm(-0.25, 0.45, up)
crust = np.clip(hide * 1.15 + sm(0.25, -0.55, up) * 0.40 + 0.35 * mid + 0.15 * fine, 0, 1) * sm(0.25, 0.75, 1 - beat * 0.65)
C = mix(C, [0.105, 0.095, 0.083], crust * 0.80 * (1 - 0.72 * face_))
drip = flow * sm(0.75, 0.05, up)
soil = drip * sm(-0.15, 0.35, noise(at * [1, 0.12, 1], 5.5, 9, 3) + 0.10)
C = mix(C, [0.135, 0.125, 0.108], soil * 0.78 * (1 - 0.68 * face_))
wash = drip * sm(0.0, 0.4, noise(at * [1, 0.15, 1], 4.1, 11, 3))
C = mix(C, [0.67, 0.64, 0.57], wash * 0.42 * (1 - soil))
C = mix(C, [0.085, 0.078, 0.066], mk[:, 0] * 0.30 + mk[:, 2] * 0.80)
C = mix(C, [0.68, 0.65, 0.585], mk[:, 1] * 0.55 * (1 - crust))
# what lives on it: grey, sage and orange lichens, round and with a clear edge, where it stays damp and sees the sky
face = lambda p: np.linalg.norm((p - FACE) / [0.80, 1.0, 0.85], axis=1) < 1  # her face has always been kept clean by somebody


def colonies(count, r, seed, ok):
    pick = np.where((N[:, 1] > -0.1) & ok(P) & ~face(P))[0]
    c = P[rng.choice(pick, count)]
    t = cKDTree(c)
    rr = r * (0.4 + rng.random(count) ** 2 * 1.4)
    dd, i = t.query(at, workers=6)
    return sm(0.10, -0.06, dd / rr[i] - 1 + 0.55 * noise(at, 26, seed, 3) + 0.25 * noise(at, 7, seed + 5, 2)), dd / rr[i]


damp = lambda p: noise(p, 1.4, 21, 3) + 0.25 * (p[:, 2] < 0) > 0.05
for count, r, col, k, sd in (
    (620, 0.052, [0.33, 0.34, 0.27], 0.72, 31),
    (260, 0.045, [0.44, 0.44, 0.38], 0.75, 33),
    (170, 0.030, [0.42, 0.235, 0.045], 0.80, 35),
):
    m, rad = colonies(count, r, sd, damp)
    C = mix(C, col, m * k * (0.72 + 0.28 * sm(0.3, 0.95, rad)) * sm(0.15, 0.5, shade))
moss = sm(0.12, 0.5, noise(at, 2.2, 60) + hide * 0.55 + np.clip(up, 0, 1) * 0.35 - 0.36) * sm(0.05, 0.5, up + 0.25) * sm(0.2, 0.5, shade)
C = mix(C, [0.075, 0.095, 0.032], moss * 0.75)
# pigeons
white = 0
for x0, z0 in ((0.42, -0.30), (-0.05, -0.75), (0.62, 0.10), (2.6, -0.9), (3.4, -0.6), (5.55, 0.25)):
    w = (
        np.exp(-(((at[:, 0] - x0 + 0.05 * noise(at, 3, 70)) / 0.035) ** 2))
        * sm(0.55, 0.0, np.abs(at[:, 2] - z0))
        * sm(-0.2, 0.4, up)
        * sm(0.0, 0.5, noise(at * [1, 0.25, 1], 13, 71, 3) + 0.15)
    )
    white = np.maximum(white, w)
C = mix(C, [0.74, 0.73, 0.68], white * 0.8)
C = mix(
    C,
    [0.150, 0.285, 0.225],
    np.clip(green * sm(-0.35, 0.3, noise(at * [1, 0.15, 1], 7, 91, 3) + 0.15) * 0.80 + stain * 0.75 * sm(-0.6, 0.3, mid + fine), 0, 0.88)
    * (1 - 0.75 * face_),
)
C = mix(C, [0.33, 0.47, 0.39], green * sm(0.25, 0.6, noise(at * [1, 0.3, 1], 11, 93, 3)) * 0.5 * (1 - face_))
# hands: chin, lips and nose, as far up as somebody standing in the water can reach
touch = np.zeros(len(at))
for c, r in (((0.10, 1.18, 1.05), 0.30), ((0.18, 1.62, 1.30), 0.16)):
    touch = np.maximum(touch, sm(1.0, 0.25, np.linalg.norm((at - c), axis=1) / r + 0.18 * mid))
touch *= sm(0.35, 0.8, shade) * sm(-0.2, 0.3, n[:, 2])
C = mix(C, [0.62, 0.535, 0.42], touch * 0.62)
# the line of the water: algae, then lime left by every summer, then stone that drinks
wob = 0.035 * noise(at, 4, 80, 3) + 0.018 * noise(at, 17, 81, 2)
h = y + wob
drink = sm(0.62, 0.10, h + 0.14 * noise(at, 2, 82))
C = C * (1 - 0.42 * drink[:, None] * np.array([0.9, 0.95, 1.05]))
lime = sm(0.075, 0.10, h) * sm(0.20, 0.135, h) + 0.45 * sm(0.24, 0.25, h) * sm(0.285, 0.262, h)
C = mix(C, [0.58, 0.56, 0.49], lime * 0.72 * sm(-0.5, 0.2, fine + mid))
slime = sm(0.11, 0.045, h)
C = mix(C, [0.040, 0.058, 0.020], slime * 0.9)
C = np.clip(C, 0.022, 0.80)
R = 0.80 + 0.10 * fine + 0.12 * crust - 0.30 * touch - 0.10 * wash - 0.38 * drink - 0.22 * slime
R = np.clip(R, 0.16, 0.97)


def spread(x):
    """Colour runs past the edge of every island, so that smaller pictures do not bleed."""
    i = nd.distance_transform_edt(~full, return_distances=False, return_indices=True)
    return x[i[0], i[1]]


def sheetof(v):
    a = np.zeros((S, S) + v.shape[1:], "f4")
    a[full] = v
    return spread(a)


srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
save = lambda a, f, s=S: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype("u1")).resize((s, s), Image.LANCZOS).save(f"{W}/{f}.png")
# marble in the open is never polished: with less than this every crack held a spark of the lamps
save(srgb(sheetof(C.astype("f4"))), "color")
orm = np.stack([sheetof(shade.astype("f4")), sheetof(np.maximum(R, 0.62).astype("f4")), np.zeros((S, S), "f4")], 2)
save(orm, "orm", 1024)
nm = np.where(full[..., None], nm, [0.5, 0.5, 1])
save(spread(nm), "normal")
np.save(f"{W}/full.npy", full)
print("mean colour", C.mean(0).round(3))
