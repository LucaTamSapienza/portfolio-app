# Crest, shield and spear: their shapes, their one sheet, and what a hundred and fifty winters did to the metal.
#   uv run --with numpy --with scipy --with pillow python bronze.py <work>
# bronze_fine.png is the same relief at twice the size, for whoever stands under her chin; phones never load it.
import sys, json, numpy as np
from pathlib import Path
from scipy import ndimage as nd
from scipy.interpolate import griddata, NearestNDInterpolator
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from plan import *
from owl import owl

W = Path(sys.argv[1])
S = 2048
rng = np.random.default_rng(1935)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, "f8") - a) / (b - a), 0, 1))


def grain(h, w, cell, seed, oct=4, gain=0.55, wrap=False, order=1):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), "f4")
    a = 1.0
    t = 0
    for o in range(oct):
        cy, cx = cell if isinstance(cell, tuple) else (cell, cell)
        cy, cx = max(1.5, cy / 2**o), max(1.5, cx / 2**o)
        g = r.normal(size=(int(h / cy) + 4, int(w / cx) + 4)).astype("f4")
        yy, xx = np.meshgrid(np.arange(h) / cy + 1, np.arange(w) / cx + 1, indexing="ij")
        out += a * nd.map_coordinates(g, [yy, xx], order=order, mode="nearest")
        t += a * a
        a *= gain
    return out / np.sqrt(t)


H = np.zeros((S, S), "f4")
PX = np.ones((S, S), "f4")
COL = np.zeros((S, S, 3), "f4")
RGH = np.zeros((S, S), "f4")
MET = np.zeros((S, S), "f4")
USED = np.zeros((S, S), bool)  # height in metres, metres of a pixel
parts = {}
V, N, U, F, G = [], [], [], [], []
count = 0


def add(name, P, uv, tris, flip=False):
    global count
    P, uv, tris = np.asarray(P, float), np.asarray(uv, float), np.asarray(tris, int)
    tris = tris[:, ::-1] if flip else tris
    a = P[tris]
    n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    nn = np.zeros_like(P)
    [np.add.at(nn, tris[:, k], n) for k in range(3)]
    nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
    V.append(P)
    N.append(nn)
    U.append(np.stack([uv[:, 0] / S, 1 - uv[:, 1] / S], 1))
    F.append(tris + count)
    G.extend([name] * len(tris))
    count += len(P)


def grid(m, n, wrap=False):
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")
    k = (i * n + j).ravel()
    return np.concatenate([np.stack([k, k + n, k + n + 1], 1), np.stack([k, k + n + 1, k + 1], 1)])


# ---- the shield. Upper half and a hand below the water. Its plan is flat, so its picture is a photograph from the front
R = SHIELD["r"]
LOW = -0.45
SC = 2044 / (2 * R * 1.0)
HH = int((R - LOW) * SC) + 2
GONE = np.array([(2.300, 0), (2.306, 0.050), (2.345, 0.098), (2.392, 0.078), (2.420, 0.128), (2.462, 0.118), (2.478, 0.040), (2.500, 0)])
bite = lambda a: np.interp(a, *GONE.T, left=0, right=0)  # cast round, and round it stayed, but for one piece that broke off the edge
bowl = lambda q: (
    np.where(q < 0.90, 0.150 * np.sqrt(np.clip(1 - (q / 0.90) ** 2.4, 0, 1)) ** 1.0, 0)
    + 0.012 * np.exp(-(((q - 0.955) / 0.018) ** 2))
    + 0.010 * np.exp(-(((q - 0.905) / 0.012) ** 2))
)  # of the radius, towards who looks
q = np.concatenate([np.linspace(0, 0.86, 13), [0.885, 0.905, 0.93, 0.955, 0.975, 0.992, 1.0]])
th = np.unique(np.concatenate([np.radians(np.linspace(-6, 186, 97)), GONE[:, 0], GONE[1:-1, 0] + 0.004]))
Q, T = np.meshgrid(q, th, indexing="ij")
rr = Q * (1 - bite(T) * sm(0.86, 1, Q)) * R
X, Z = rr * np.cos(T), rr * np.sin(T)
Z = np.maximum(Z, LOW)


def stand(P):
    c = SHIELD
    M = rz(c["yaw"]) @ rx(-c["lean"])
    return P @ M.T + np.array(c["at"])


f = lambda s, off: stand(np.stack([X, -bowl(Q) * R * s + off, Z], -1).reshape(-1, 3))
tri = grid(len(q), len(th))
add("front", f(1, 0), np.stack([1024 + X * SC, (R - Z) * SC + 1], -1).reshape(-1, 2), tri)
s2 = 0.5
by = HH + 6
add("back", f(1, 0.055), np.stack([512 - X * SC * s2, by + (R - Z) * SC * s2], -1).reshape(-1, 2), tri, True)
rim = np.arange((len(q) - 1) * len(th), len(q) * len(th))
a, b = f(1, 0)[rim], f(1, 0.055)[rim]
uv = np.stack([1024 + X[-1] * SC * 0.996, (R - Z[-1] * 0.996) * SC + 1], -1)
add("rim", np.vstack([a, b]), np.vstack([uv, uv]), grid(2, len(th)), True)
# relief: rings, a rim like a rope, waves, and in the field, one on each side of her neck because her head hides the middle, the owl of the coins of Athens
DENTS = [(rng.uniform(0, np.pi), rng.uniform(0.2, 0.78), rng.uniform(0.008, 0.030)) for _ in range(34)][:20]
OWL = 0.435  # how tall the bird is, of the radius


def relief(z):
    """The front of the shield, `z` texels for one of the sheet: its height in metres, and the masks that the colour needs."""
    yy, xx = np.meshgrid((np.arange(HH * z) + 0.5) / z - 0.5, (np.arange(S * z) + 0.5) / z - 0.5, indexing="ij")
    gx, gz = (xx + 0.5 - 1024) / SC / R, 1 - (yy - 0.5) / SC / R
    gr = np.hypot(gx, gz)
    ga = np.arctan2(gz, gx)
    g_ = lambda cell, seed, o=4: grain(
        HH * z, S * z, cell * z, seed, o, order=3
    )  # round, not faceted: light from below draws every facet as a line
    dents = np.zeros_like(gr, "f4")
    warp = 0.0007 * g_(190, 91, 2), 0.0007 * g_(190, 92, 2)  # a mould is made by hand
    for a_, r_, w_ in DENTS:
        d_ = np.hypot(gx - r_ * np.cos(a_), gz - r_ * np.sin(a_)) / w_
        dents += np.where(d_ < 3, -np.exp(-(d_**2)) + 0.35 * np.exp(-(((d_ - 1.35) / 0.3) ** 2)), 0) * w_ * 0.22
    round_ = lambda x: np.sqrt(np.clip(1 - x * x, 0, 1))
    q_ = gr + warp[0]
    # from the edge inwards: a rope, a step, waves between two threads, nails, and a double thread that shuts the field
    ropes = np.pi / 78
    tw = (ga / ropes + (q_ - 0.972) / 0.046 * 1.15) % 1
    rope = 0.0135 * round_((q_ - 0.972) / 0.023) * (0.40 + 0.60 * round_((tw - 0.5) / 0.56))
    step = 0.0050 * sm(0.946, 0.940, q_) * sm(0.915, 0.921, q_)
    band = (q_ > 0.850) & (q_ < 0.922)
    n_ = 40
    u, v = (ga / (np.pi / n_)) % 1, (q_ - 0.850) / 0.072
    wave = np.zeros_like(gr, "f4")
    for k in (-1, 0, 1):  # each one curls over the next, like water
        cx, cy = (u - 0.5 + k) * 1.28, v - 0.52
        rad = np.hypot(cx, cy)
        ang = np.arctan2(cy, cx)
        arm = np.abs(((rad * 3.6 - ang / (2 * np.pi) + 0.1) % 1) - 0.5)
        wave = np.maximum(wave, sm(0.16, 0.30, arm) * sm(0.44, 0.37, rad))
        wave = np.maximum(wave, sm(0.075, 0.04, np.abs(cy + 0.43 - 0.12 * np.sin(np.pi * np.clip(cx + 0.5, 0, 1)))) * (np.abs(cx) < 0.66))
    wave = wave * band
    threads = sum(
        k * round_((q_ - c) / w)
        for c, w, k in (
            (0.846, 0.0046, 0.0050),
            (0.812, 0.0058, 0.0058),
            (0.799, 0.0032, 0.0036),
            (0.300, 0.008, 0.006),
            (0.275, 0.004, 0.004),
        )
    )
    na = np.round(ga / (np.pi / 58)) * np.pi / 58
    nails = 0.0056 * round_(np.hypot(gx - 0.8290 * np.cos(na), gz - 0.8290 * np.sin(na)) / 0.0078)
    birds = np.zeros_like(gr, "f4")
    for s_, x_, z_, k_ in ((-1, -0.492, 0.108, 1.0), (1, 0.505, 0.100, 0.97)):
        a_ = np.radians(-4 * s_)
        U_, V_ = -s_ * (gx - x_) + warp[0] * 1.2, gz - z_ + warp[1] * 1.2
        U_, V_ = (U_ * np.cos(a_) + V_ * np.sin(a_)) / (OWL * k_), (V_ * np.cos(a_) - U_ * np.sin(a_)) / (OWL * k_)
        birds = np.maximum(birds, np.where((np.abs(U_) < 0.7) & (V_ > -0.1) & (V_ < 1.2), owl(U_, V_), 0))
    birds = birds * sm(0.790, 0.782, gr)
    # what stands out has been touched, rained on and polished flat; it was beaten on an anvil, and cast bronze has pores: only the fine sheet has room for them
    tired = 0.82 + 0.18 * sm(-1, 0.8, g_(40, 95, 2))
    beat = np.abs(g_(13, 61, 1)) * 0.0003 + (g_(2.2, 62, 2) * 0.00010 - 0.0011 * sm(1.7, 2.6, g_(3.1, 63, 1)) if z > 1 else 0)
    return (
        (
            birds * 0.0240 * tired
            + dents * 0.8
            + nails
            + rope
            + step
            + threads
            + wave * 0.0066 * tired
            + 0.0005 * g_(26, 3)
            + 0.00012 * g_(7, 4)
            + beat
        )
        * R,
        gx,
        gz,
        gr,
        ga,
        wave,
        nails,
    )


Hs, gx, gz, gr, ga, wave, nails = relief(1)
H[:HH] = Hs
PX[:HH] = 1 / SC
USED[:HH] |= gr <= 1.004
bh, bw = int(HH * s2), 1024
yy, xx = np.meshgrid(np.arange(bh), np.arange(bw), indexing="ij")
bx, bz = (512 - xx) / (SC * s2) / R, 1 - yy / (SC * s2) / R
br = np.hypot(bx, bz)
ba = np.arctan2(bz, bx)
Hb = (
    0.010 * np.exp(-(((br - 0.9) / 0.012) ** 2)) * R * 0.3
    + 0.012 * grain(bh, bw, 60, 8) * 0.4
    + 0.02 * sm(0.02, 0.008, np.abs((ba * 9 / np.pi) % 1 - 0.5)) * sm(0.2, 0.3, br) * sm(0.9, 0.85, br)
)
H[by : by + bh, :bw] = Hb
PX[by : by + bh, :bw] = 1 / (SC * s2)
USED[by : by + bh, :bw] |= br <= 1.01

# ---- the crest: horsehair in bronze, from her brow to the nape, on a rail that follows the scan
M = head_matrix()
C0 = np.array([0.05, 0.52])
PH0, PH1 = 148.0, -26.0
n = 150
ph = np.linspace(PH0, PH1, n)
if (W / "mid.npy").exists():
    mid = np.load(W / "mid.npy")
    d = mid[:, 1:] - C0
    phi = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    r = np.hypot(*d.T)
    base = np.array([np.percentile(r[np.abs(phi - p) < 2.0], 96) if (np.abs(phi - p) < 2.0).any() else np.nan for p in ph])
    ok = np.isfinite(base)
    base = np.interp(np.arange(n), np.flatnonzero(ok), base[ok])
    base = nd.gaussian_filter1d(nd.median_filter(base, 11), 4)
else:
    base = np.array(
        json.loads((Path(__file__).parent / "brow.json").read_text())
    )  # the line of her helmet, already measured: new metal does not need the scan of the head again
t = np.linspace(0, 1, n)
tall = 0.155 + 0.25 * np.sin(np.pi * np.clip(t * 0.92 + 0.06, 0, 1)) ** 0.8 + 0.10 * np.exp(-(((t - 0.10) / 0.10) ** 2))
clump = nd.gaussian_filter1d(
    np.interp(t, np.linspace(0, 1, 46), rng.normal(size=46)) * 0.013 + np.interp(t, np.linspace(0, 1, 120), rng.normal(size=120)) * 0.002,
    1.2,
)
tall = tall + clump
tall *= 1 - 0.20 * np.exp(-(((t - 0.565) / 0.020) ** 2)) - 0.09 * np.exp(-(((t - 0.605) / 0.018) ** 2))  # something hit it once
lean = -10 * np.exp(-(((t - 0.05) / 0.12) ** 2)) * 1.0 + 16 * sm(0.72, 1, t)  # the hair falls forward over her brow, and back over the nape
# One solid casting. From the helmet up: the bead of the weld, the rail, the hair that swells and closes over the top. Both ends are round and shut: it was two sheets with the night between them, and everybody who asks her something looks at it from the front
lv = np.array([-0.02, 0.035, 0.075, 0.10, 0.125, 0.18, 0.30, 0.46, 0.63, 0.79, 0.91, 0.975, 1.0])
half = np.array([0.086, 0.076, 0.056, 0.052, 0.036, 0.040, 0.050, 0.057, 0.060, 0.056, 0.043, 0.024, 0.0])
m_ = len(lv)
NOSE = 7
ENDS = np.sin(np.linspace(0, np.pi / 2, NOSE + 1))[1:]
LOCK = 1010 / 41 * 2 * np.pi  # as many locks as the sheet draws, in the same places


def crest():
    """Rings round the hair, from its front end to its back end: up one side, over the top, down the other."""
    P, uv, a, step = [], [], np.radians(ph), np.radians(PH0 - PH1) / (n - 1)
    st = [(0, -e) for e in ENDS[::-1]] + [(i, 0.0) for i in range(n)] + [(n - 1, e) for e in ENDS]
    for i, e in st:
        thin = np.sqrt(max(0, 1 - e * e))
        u = 0.016 + 0.968 * i / (n - 1) + e * 0.015
        for side in (1, -1):
            for j in range(m_) if side > 0 else range(m_ - 2, -1, -1):
                v = max(lv[j], 0)
                hair_ = sm(0.13, 0.22, v) * sm(1.02, 0.80, v)
                wave_ = np.sin(u * LOCK + 0.9 * v) + 0.35 * np.sin(u * LOCK * 2.03 + 1.3 + 2 * v)
                w = half[j] * (1 + hair_ * 0.17 * wave_) * thin * (1 - 0.42 * abs(e) * sm(0.6, 1, v))
                top_ = tall[i] * (1 - 0.16 * e * e) + 0.006 * np.sin(u * LOCK + 0.9) * (abs(e) < 0.99)
                h = base[i] - 0.02 + lv[j] * top_
                aa = a[i] - np.radians(lean[i]) * v**1.6 - e * half[7] / max(h, 0.3)
                P.append((MIDX + side * w, C0[0] + np.cos(aa) * h, C0[1] + np.sin(aa) * h))
                uv.append((u, np.clip(lv[j], 0.004, 0.996), side))
    P = np.array(P)
    return (np.c_[P, np.ones(len(P))] @ M.T)[:, :3], np.array(uv), len(st), 2 * m_ - 1


cx0, cw, ch = 1032, 1010, 250
P, uv, k_, w_ = crest()
add("crest", P, np.stack([cx0 + uv[:, 0] * cw, by + np.where(uv[:, 2] > 0, 0, ch + 6) + (1 - uv[:, 1]) * (ch - 1)], 1), grid(k_, w_))
# shut, and the right way out: what looks away from the middle of it is its skin
e_ = np.sort(np.concatenate([F[-1][:, [0, 1]], F[-1][:, [1, 2]], F[-1][:, [2, 0]]]) - (count - len(P)), 1)
lone = np.unique(e_, axis=0, return_counts=True)
lone = lone[0][lone[1] == 1]
foot_ = np.isin(lone % w_, (0, w_ - 1)).all(1)
nose_ = np.isin(lone // w_, (0, k_ - 1)).all(1)
assert (foot_ | nose_).all(), "the crest is open somewhere above the helmet"
ends_ = P.reshape(k_, w_, 3)[[0, -1]]
assert np.ptp(ends_[..., 0] - ends_[..., m_ - 1 : m_, 0], 1).max() < 0.16, "an end of the crest is not shut"
c_ = P.reshape(k_, w_, 3)[NOSE:-NOSE]
out_ = c_ - c_.mean(1, keepdims=True)
sk = (N[-1].reshape(k_, w_, 3)[NOSE:-NOSE] * out_).sum(-1)[:, 5:-5]
if (sk > 0).mean() < 0.5:
    F[-1] = F[-1][:, ::-1]
    N[-1] = -N[-1]
    sk = -sk
assert (sk > 0).mean() > 0.9, "the crest is inside out"
yy, xx = np.meshgrid(np.arange(ch), np.arange(cw), indexing="ij")
cv, cu = 1 - yy / ch, xx / cw
length = 9.0
warp = grain(ch, cw, (180, 40), 21, 3) * 2.6
stripes = np.sin((xx + warp * sm(0.1, 0.6, cv) * 1.6 + 6 * sm(0.2, 1, cv) * np.sin(xx * 0.045)) * 2 * np.pi / 8.5)
lock = np.sin((xx + warp * 2) * 2 * np.pi / 41)
hair = sm(0.13, 0.17, cv)
Hc = hair * (0.017 * stripes + 0.022 * lock) + (1 - hair) * (
    0.03 * sm(0.10, 0.085, cv) + 0.012 * sm(0.35, 0.2, np.abs((xx / 21) % 1 - 0.5)) * sm(0.05, 0.02, np.abs(cv - 0.055))
)
for s_ in (0, 1):
    y0 = by + s_ * (ch + 6)
    H[y0 : y0 + ch, cx0 : cx0 + cw] = Hc
    PX[y0 : y0 + ch, cx0 : cx0 + cw] = 0.0088
    USED[y0 : y0 + ch, cx0 : cx0 + cw] = True

# ---- the spear
A, B = map(np.array, SPEAR)
ax_ = spear_axis()
e1 = np.cross(ax_, [0, 1.0, 0])
e1 /= np.linalg.norm(e1)
e2 = np.cross(ax_, e1)
L = np.linalg.norm(B - A) - BLADE
sy = by + max(bh, 2 * ch + 6) + 6
K = 20
# where the two lengths of the shaft are joined the founder put a collar, turned like the foot of a column: a fat ring, a hollow, a thinner ring. A plain step there looked like a mistake
COLLAR = [
    (2.585, 1.02),
    (2.59, 1.24),
    (2.615, 1.40),
    (2.655, 1.47),
    (2.695, 1.40),
    (2.72, 1.26),
    (2.725, 1.20),
    (2.76, 1.14),
    (2.80, 1.15),
    (2.83, 1.20),
    (2.835, 1.27),
    (2.86, 1.33),
    (2.885, 1.27),
    (2.89, 1.10),
    (2.92, 1.0),
]
prof = [
    (-0.45, 1),
    *COLLAR,
    (6.3, 0.97),
    (L - 1.0, 0.93),
    (L - 0.98, 1.30),
    (L - 0.80, 1.30),
    (L - 0.78, 1.12),
    (L - 0.1, 0.92),
    (L + 0.05, 0.60),
]
prof = sorted(
    prof
    + [
        (z, float(np.interp(z, *np.array(prof).T)))
        for z in np.r_[np.linspace(3.02, 3.62, 7), np.linspace(4.42, 5.22, 8), 1.0, 2.3, 3.9, 5.8]
    ]
)
# somebody hit it twice: a dent is a side that went in, and a shaft that is no longer quite straight there
hit = lambda z, g: (
    1
    - 0.17 * np.exp(-(((z - 3.32) / 0.13) ** 2)) * np.exp(-(((((g - 3.6 + np.pi) % (2 * np.pi)) - np.pi) / 0.75) ** 2))
    - 0.15 * np.exp(-(((z - 4.82) / 0.17) ** 2)) * np.exp(-(((((g - 2.7 + np.pi) % (2 * np.pi)) - np.pi) / 0.7) ** 2))
)
P, uv = [], []
ang = np.linspace(0, 2 * np.pi, K + 1)
wob = lambda z: (
    0.035 * np.sin(z * 0.55) + 0.012 * np.sin(z * 1.7) - 0.022 * np.exp(-(((z - 4.82) / 0.35) ** 2))
)  # nothing this long is straight
for z, k in prof:
    for i, g_ in enumerate(ang):
        P.append(A + ax_ * z + e1 * (SHAFT * k * hit(z, g_) * np.cos(g_) + wob(z)) + e2 * SHAFT * k * hit(z, g_) * np.sin(g_))
        uv.append((2 + (z + 0.45) / (L + 0.5) * 2040, sy + i / K * 158))
add("spear", P, uv, grid(len(prof), K + 1), True)
# for a week it was a black tube with a blue edge: it had been sewn inside out, and no lamp ever reached it
r_ = V[-1] - A
r_ -= np.outer(r_ @ ax_, ax_)
assert (np.einsum("ij,ij->i", r_, N[-1]) > 0).mean() > 0.95, "the shaft is inside out"
yy, xx = np.meshgrid(np.arange(160), np.arange(S), indexing="ij")
H[sy : sy + 160] = (
    0.004 * grain(160, S, 30, 31)
    + 0.002 * grain(160, S, 8, 32)
    - 0.004 * sm(0.06, 0.02, np.abs(yy / 160 * 6 % 1 - 0.5)) * sm(1.2, 1.5, np.abs(grain(160, S, (400, 60), 33)))
)
PX[sy : sy + 160] = 0.0058
USED[sy : sy + 160] = True
by2 = sy + 164
bl = np.linspace(0, 1, 17)
wide = 0.30 * np.interp(bl, [0, 0.05, 0.12, 0.22, 0.34, 0.55, 0.78, 0.93, 1], [0.36, 0.34, 0.55, 0.93, 1, 0.80, 0.42, 0.13, 0])
mid_ = 0.075 * (1 - bl) ** 0.7 + 0.004
mid_[-1] = 0
notch = rng.normal(size=17) * 0.012
notch[[0, 1, -1]] = 0
notch[9] = -0.045
WB = 620
for s_, side in enumerate((1, -1)):
    P, uv = [], []
    e_ = np.array([-1, -0.75, -0.28, 0, 0.28, 0.75, 1])
    dep = np.array([0.0, 0.16, 0.38, 1, 0.38, 0.16, 0.0])
    for i, z in enumerate(bl):
        for j, k in enumerate(e_):
            P.append(
                A
                + ax_ * (L + z * BLADE)
                + e1 * ((wide[i] + (notch[i] if k > 0.5 else -notch[(i * 5) % 17] * 0.5 if k < -0.5 else 0)) * k + wob(L))
                + e2 * side * mid_[i] * dep[j]
            )
            uv.append((2 + s_ * (WB + 8) + z * WB, by2 + 75 + k * 72))
    add("blade", P, uv, grid(17, 7), side < 0)
H[by2 : by2 + 150, : 2 * WB + 20] = 0.004 * grain(150, 2 * WB + 20, 22, 41) + 0.003 * grain(150, 2 * WB + 20, 5, 42)
PX[by2 : by2 + 150, : 2 * WB + 20] = BLADE / WB
USED[by2 : by2 + 150, : 2 * WB + 20] = True
print("sheet used to line", by2 + 150, "of", S)

# ---- colour. Dark metal, rubbed bright on what sticks out; green where water stands and under what it runs from
hi = H - nd.gaussian_filter(H, 9)
hi /= np.sqrt(nd.gaussian_filter(hi**2, 60)) + 1e-5
lo = sm(0.1, -1.6, hi)
up = sm(0.6, 2.2, hi)
g1, g2, g3 = grain(S, S, 150, 51), grain(S, S, 34, 52), grain(S, S, 7, 53, 3)
run = grain(S, S, (260, 9), 54, 4) * 0.8 + grain(S, S, (500, 26), 55, 3) * 0.7  # what rain draws, down the sheet
# rain stops under every edge that sticks out, and starts again from there: a streak has a beginning, always the same one
drop = nd.gaussian_filter(Hs, 1.2)
ledge = sm(0.006, 0.022, np.maximum(np.roll(drop, 5, 0) - drop, 0)) * (gr < 0.985)
ledge[:6] = 0
pick = sm(0.35, 1.5, grain(1, S, (1, 7), 71, 3)[0] + 0.5 * grain(1, S, (1, 60), 72, 2)[0])
long = np.exp(
    -1
    / np.exp(np.interp(np.arange(S), np.arange(0, S, 5), np.random.default_rng(73).uniform(np.log(14), np.log(150), len(range(0, S, 5)))))
)
drip = np.zeros((HH, S))
wet = np.zeros(S)
for y in range(HH):
    wet = np.maximum(wet * long, ledge[y] * pick)
    drip[y] = wet
drip = nd.gaussian_filter(drip, (3, 0.8))
pool = nd.gaussian_filter(ledge, (2.2, 1.6))  # what runs down, and what stays under the edge
streak = np.zeros((S, S))
streak[:HH] = np.clip(1.25 * drip + 0.35 * pool, 0, 1) * sm(0.995, 0.9, gr) + 0.16 * sm(0.6, 1.9, run[:HH]) * sm(0.99, 0.5, gr)
under = np.zeros((S, S))
under[:HH] = pool
streak[by : by + 2 * ch + 6, cx0:] = sm(0.0, 1.5, grain(2 * ch + 6, S - cx0, (90, 5), 56))
streak[sy : sy + 160] = sm(0.4, 1.6, grain(160, S, (6, 300), 57))
streak[by : by + bh, :bw] = sm(0.3, 1.6, run[by : by + bh, :bw])
# from far away it has to be one dark disc with a worn edge: green only where water has been running or standing
deep = np.zeros((S, S))
hh_ = nd.gaussian_filter(Hs, 1.0)
deep[:HH] = sm(0.006, 0.034, nd.grey_closing(nd.gaussian_filter(Hs, 1.2), size=(9, 9)) - hh_) * (
    gr < 0.99
)  # the bottom of every groove, and nothing else: there the rain stays
plain_ = np.zeros((S, S))
plain_[:HH] = 1
patina = np.clip(
    0.10 + 0.10 * g1 + 0.12 * g2 + 0.42 * lo * sm(-1.6, 0.4, g2) + 0.34 * under + 0.78 * streak * sm(-1.6, 0.4, g1 + 0.4 * g2) - 0.30 * up,
    0,
    1,
)
patina = np.where(
    plain_ > 0,
    np.clip(
        0.10
        + 0.05 * g1
        + 0.05 * g2
        + 0.85 * deep * sm(-1.4, 0.2, g2 + 0.5 * g1)
        + 0.22 * under
        + 0.80 * streak * sm(-1.0, 0.7, g1 + 0.4 * g2),
        0,
        1,
    ),
    patina,
)
metal = np.array([0.088, 0.060, 0.037])
black = np.array([0.036, 0.033, 0.030])
olive = np.array([0.070, 0.078, 0.056])
green = np.array([0.076, 0.108, 0.086])
pale = np.array(
    [0.112, 0.148, 0.120]
)  # verdigris in the evening is a grey green, darker than one thinks: brighter than this and under her lamps it is neon
c = metal * (1 + 0.16 * g2[..., None])
k = sm(-0.2, 1.6, g1 + 0.5 * g2)[..., None]
c = c * (1 - k * 0.55) + black * k * 0.55
k = sm(0.12, 0.45, patina)[..., None] * 0.7
c = c * (1 - k) + olive * k
k = sm(0.42, 0.90, patina)[..., None]
c = c * (1 - k) + green * (1 + 0.18 * g2 + 0.12 * g3)[..., None] * k
k = (sm(0.78, 1.0, patina) * sm(-0.4, 0.9, g3 + g2 * 0.5))[..., None] * 0.7
c = c * (1 - k) + pale * k
# no light in the colour, only metal: bare and bright on the few edges that stand highest, where hands and weather go
crest_ = np.zeros((S, S))
c1, c2 = nd.gaussian_filter(Hs, 1.1), nd.gaussian_filter(Hs, 5.0)
edge_ = c1 - c2
crest_[:HH] = sm(0.0045, 0.017, edge_) * sm(-1.5, 0.6, g2[:HH] + 0.6 * g1[:HH]) * (gr < 1.0)
crest_[:HH] = np.maximum(crest_[:HH], 0.8 * sm(0.990, 0.998, gr) * (gr < 1.002))
worn = np.zeros((S, S))
worn[sy : by2 + 150] = 0.25
worn[by : by + 2 * ch + 6, cx0:] = sm(1.4, 3.6, (hi + 0.3 * g2)[by : by + 2 * ch + 6, cx0:]) * 0.55
c = c * (1 - 0.50 * deep)[..., None]
gold = (np.maximum(worn, crest_ * 0.85) * (1 - 0.7 * streak))[..., None] * 0.62
c = c * (1 - gold) + np.array([0.255, 0.175, 0.095]) * gold
lip = 0 * hi
# where a piece broke off, the metal inside is lighter and has had less time to turn
frac = np.zeros((S, S))
frac[:HH] = sm(0.020, 0.004, np.abs((1 - bite(ga)) - gr)) * (bite(ga) > 0.001)
frac = frac[..., None] * 0.6
c = c * (1 - frac) + np.array([0.115, 0.120, 0.085]) * frac
# the shaft is what passed through most hands and most rain: brown under a green that is thick in the hollows, washed off in lines
sp_ = np.s_[sy : by2 + 150]
a_ = (0.55 + 0.30 * g2 + 0.25 * g1)[sp_]
k = sm(0.35, 1.1, a_)[..., None]
q = np.array([0.138, 0.104, 0.060]) * (1 + 0.16 * g2[sp_] + 0.08 * g3[sp_])[..., None]
q = q * (1 - k) + np.array([0.100, 0.146, 0.104]) * (1 + 0.12 * g3[sp_])[..., None] * k
k = np.clip(streak[sp_] * 1.1, 0, 1)[..., None] * 0.75
q = q * (1 - k) + np.array([0.135, 0.180, 0.142]) * k
k = (sm(0.5, 1.6, (g3 + 0.6 * g2)[sp_]) * 0.5)[..., None]
q = q * (1 - k) + np.array([0.062, 0.056, 0.044]) * k
c[sp_] = q
rough = 0.62 + 0.26 * sm(0.3, 0.8, patina) - 0.16 * gold[..., 0] + 0.06 * g3
met = np.clip(0.85 - 0.95 * sm(0.25, 0.6, patina), 0, 1)
rough = rough - 0.10 * lip
rough[sp_] = 0.62 + 0.10 * k[..., 0] + 0.05 * g3[sp_]
met[sp_] = 0.22
zfront = np.zeros((S, S)) + 9
zfront[:HH] = gz * R
zfront[by : by + bh, :bw] = bz * R
sp = (np.arange(S) - 2) / 2040 * (L + 0.5) - 0.45
zfront[sy : sy + 160] = sp[None]
# the water comes up and goes down: a hand and a half of wet metal, darker and shining, with an edge as level as water is; along it one thin line of lime that comes and goes, and at the foot the weed, a film and no tufts: teeth here looked like a mask badly cut out
level = 0.012 * grain(1, S, (1, 420), 81, 2)[0] + 0.004 * grain(1, S, (1, 70), 82, 2)[0]
w = zfront - level[None] - 0.0025 * g2 - 0.0012 * g3
soak = sm(0.200, 0.168, w)
there = sm(-0.15, 0.75, grain(1, S, (1, 85), 83, 3)[0])[None] * sm(-1.1, 0.3, g3 + 0.5 * g2)
lime = sm(0.176, 0.186, w) * sm(0.203, 0.189, w) * there + 0.30 * sm(0.262, 0.270, w) * sm(0.284, 0.274, w) * sm(
    0.3, 1.2, grain(1, S, (1, 130), 84, 3)[0]
)[None] * sm(-0.6, 0.5, g3)
slime = sm(0.085, -0.02, w + 0.010 * g2)
c = c * (1 - 0.60 * soak - 0.16 * sm(0.42, 0.18, w) * (1 - soak))[..., None]
c = c + (np.array([0.30, 0.30, 0.25]) - c) * np.clip(lime * 0.62, 0, 1)[..., None]
c = c + (np.array([0.026, 0.036, 0.017]) - c) * (slime * 0.72)[..., None]
rough = np.clip(rough + 0.12 * lime, 0.22, 0.95)
rough = rough + (0.42 + 0.04 * g2 - rough) * soak * (1 - 0.35 * slime) * (1 - np.clip(lime, 0, 1))
met = met * (1 - np.clip(lime + slime, 0, 1))
# the collar: green in the hollow and under the rings, bare where they stand out
zc = sp[None]
ring_ = np.exp(-(((zc - 2.655) / 0.030) ** 2)) + 0.8 * np.exp(-(((zc - 2.86) / 0.016) ** 2))
foot = sum(np.exp(-(((zc - q) / 0.010) ** 2)) for q in (2.583, 2.727, 2.832, 2.897)) + 0.6 * np.exp(-(((zc - 2.775) / 0.035) ** 2))
row = np.s_[sy : sy + 160]
c[row] = c[row] * (1 - 0.62 * np.clip(foot, 0, 1))[..., None]
c[row] = (
    c[row] + (np.array([0.215, 0.150, 0.083]) - c[row]) * (np.clip(ring_, 0, 1) * 0.55 * sm(-1.2, 0.8, g2[row] + g3[row] * 0.5))[..., None]
)
rough[row] = rough[row] - 0.14 * np.clip(ring_, 0, 1)
met[row] = np.maximum(met[row], 0.55 * np.clip(ring_, 0, 1))
gyy, gxx = np.gradient(nd.gaussian_filter(H, 0.6))
nx, ny = -gxx / PX, gyy / PX
k = 1 / np.sqrt(nx**2 + ny**2 + 1)
nm = np.stack([nx * k, ny * k, k], -1) * 0.5 + 0.5
cav = np.clip(1 + 0.22 * np.clip(hi, -2.5, 0), 0, 1)
# her lamps are in the water and their light was baked on a smooth disc: what the hammer did shows only if it is shaded from below here. Flat is FLAT, so that a lit edge has somewhere to go; the game gives it back (BRONZE in goddess.ts)
# Mostly what was modelled, little of what is only rough: grain that casts a shade looks like combed hair.
sy_, sx_ = np.gradient(nd.gaussian_filter(H, 2.4))
ny_ = 0.72 * sy_ / PX + 0.28 * ny
k_ = 1 / np.sqrt((sx_ / PX) ** 2 + ny_**2 + 1)
cav[:HH] = 1 - 0.45 * deep[:HH]
FLAT = 0.66
graze = np.clip(k_ - 1.25 * ny_ * k_, 0.25, 1.5)
own_ = nd.gaussian_filter(Hs, 1.4)
graze[:HH] = (
    np.clip(k_ - 1.9 * ny_ * k_, 0.12, 1.5)[:HH]
    * (1 - 0.55 * sm(0.004, 0.045, nd.gaussian_filter(Hs, 11) - own_))
    * (1 + 0.22 * sm(0.01, 0.06, own_ - nd.gaussian_filter(Hs, 30)))
)  # what stands out is what one sees: the ground next to a figure is in its shade
cav = np.clip(FLAT * cav * graze, 0, 1)
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
save = lambda a, f, s=S: (
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype("u1")).resize((s, s), Image.LANCZOS).save(W / f"bronze_{f}.png")
)
save(srgb(np.clip(c, 0.02, 0.8)), "color")
save(nm, "normal")
save(np.stack([cav, rough, met], -1), "orm")
np.savez(
    W / "bronze.npz",
    P=np.vstack(V).astype("f4"),
    N=np.vstack(N).astype("f4"),
    U=np.vstack(U).astype("f4"),
    I=np.vstack(F).astype("u4"),
    names=np.array(G),
)
np.save(W / "bronze_used.npy", USED)
zoom = lambda a: nd.zoom(a, 2, order=1, grid_mode=True, mode="nearest")
H2, P2 = zoom(H), zoom(PX) / 2
H2[: HH * 2] = relief(2)[0]
gyy, gxx = np.gradient(nd.gaussian_filter(H2, 0.7))
nx, ny = -gxx / P2, gyy / P2
k = 1 / np.sqrt(nx**2 + ny**2 + 1)
save(np.stack([nx * k, ny * k, k], -1) * 0.5 + 0.5, "fine", 2 * S)
# The grain of the metal, for whoever stands a step away: one tile of ninety centimetres, laid over the sheet by the game. Dents of a hammer, each with its own place and size, the scratches of who polished it, pores.
# Red and green lean the light, blue is light and dark: her lamps are baked, so what they would do to a dent is drawn here
T = 1024
g = np.random.default_rng(7)
wrap = lambda a: (a + 0.5) % 1 - 0.5
yy, xx = np.meshgrid((np.arange(T) + 0.5) / T, (np.arange(T) + 0.5) / T, indexing="ij")
h = np.zeros((T, T), "f4")
for _ in range(1500):
    cy, cx, rad = *g.random(2), g.uniform(0.011, 0.030)
    a = g.uniform(0, 3.14)
    i0, j0, n_ = int(cy * T), int(cx * T), int(rad * T * 1.5) + 2
    I_, J_ = np.meshgrid(np.arange(i0 - n_, i0 + n_) % T, np.arange(j0 - n_, j0 + n_) % T, indexing="ij")
    u, v = wrap(xx[I_, J_] - cx), wrap(yy[I_, J_] - cy)
    q = np.hypot(u * np.cos(a) + v * np.sin(a), (v * np.cos(a) - u * np.sin(a)) * g.uniform(1, 1.35)) / rad
    h[I_, J_] = np.minimum(
        h[I_, J_] + 0,
        h[I_, J_] * 0.35 + np.where(q < 1, -(1 - q**2) * rad * g.uniform(0.045, 0.10), 0) + np.where(q < 1, 0, h[I_, J_] * 0.65),
    )
h = nd.gaussian_filter(h, 1.3, mode="wrap")
cut_ = np.zeros((T, T), "f4")
for _ in range(210):
    p, a, l_, k = g.random(2) * T, g.choice([g.normal(0.4, 0.35), g.uniform(0, 3.14)]), g.uniform(20, 190), g.uniform(0.3, 1)
    n_ = int(l_ * 2)
    s_ = np.linspace(-0.5, 0.5, n_)
    b_ = g.normal(0, 14)
    yi, xi = (
        (p[0] + np.sin(a) * l_ * s_ + b_ * s_**2 * np.cos(a)).astype(int) % T,
        (p[1] + np.cos(a) * l_ * s_ - b_ * s_**2 * np.sin(a)).astype(int) % T,
    )
    cut_[yi, xi] = np.maximum(cut_[yi, xi], k * (1 - (2 * s_) ** 4))
pits = nd.gaussian_filter(g.normal(size=(T, T)), 1.1, mode="wrap")
pits = sm(2.0, 3.4, pits / pits.std())
sand = nd.gaussian_filter(g.normal(size=(T, T)), 0.8, mode="wrap")
sand /= sand.std()
cloud = nd.gaussian_filter(g.normal(size=(T, T)), 9, mode="wrap")
cloud /= cloud.std()
cut_ = nd.gaussian_filter(cut_, 0.55, mode="wrap")
h = h - 0.0011 * cut_ - 0.0016 * pits + 0.00016 * sand
gy_, gx_ = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * T / 2, (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * T / 2
tone = 0.5 - np.clip(gy_, -0.4, 0.4) * 0.62 + 0.030 * sand + 0.035 * cloud - 0.22 * pits + 0.10 * cut_
tone += 0.5 - tone.mean()
Image.fromarray((np.clip(np.stack([0.5 - gx_ * 0.9, 0.5 + gy_ * 0.9, tone], -1), 0, 1) * 255 + 0.5).astype("u1")).save(
    W / "bronze_grain.png"
)
print(
    {k: G.count(k) for k in dict.fromkeys(G)},
    "triangles",
    len(G),
    "crest top",
    max(p[:, 2].max() for p, g_ in zip(V, dict.fromkeys(range(len(V))))).round(2),
)
