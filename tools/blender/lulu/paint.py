"""Paint Lulù's coat: her photographs where they can be trusted, a tabby drawn by rule elsewhere.

python paint.py <work dir> <photo dir> <out dir> [size]
The photographs are private: they are read from a local folder and only the finished coat leaves this script.
Out: coat_tip.png (colour of the hair tips), coat_data.png (R length, G root darkness, B stripe).
"""

import sys, json
from os.path import join
import numpy as np, trimesh
from PIL import Image
from scipy import ndimage as nd
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
import shape as sh

W, PHOTOS, OUT = sys.argv[1:4]
S = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
d = np.load(join(W, f"texels_{S}.npz"))
on, P, N, flow, L = d["on"], d["pos"], d["nor"], d["flow"], d["length"]
legs, tail, head, ear, inner = d["weights"].T
region = d["region"]
bleed = np.load(join(W, f"bleed_{S}.npy"))
skin = np.load(join(W, "skin.npz"))
LM = dict(zip([str(x) for x in skin["names"]], skin["landmarks"]))
eye, eye_r = skin["eye"], float(skin["eye_r"])
n = len(P)
x, y, z = P.T
ax = np.abs(x)
ramp = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1)
smooth = lambda t: t * t * (3 - 2 * t)
step = lambda t, a, b: smooth(ramp(t, a, b))
rng = np.random.default_rng(7)
mix = lambda a, b, t: a * (1 - t[:, None]) + b * t[:, None]
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
hexa = lambda h: lin(np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)]) / 255.0)


def noise(p, size, seed=0):
    """Smooth 3D noise in -1..1 with features of the given size in metres."""
    g = np.random.default_rng(seed).normal(size=(64, 64, 64)).astype(np.float32)
    q = (p / size + 100.0) % 64
    return nd.map_coordinates(g, q.T, order=1, mode="wrap")


def unpack(a):
    im = np.zeros((S, S) + a.shape[1:], np.float32)
    im[on] = a
    return im


def spread(im):
    return im[bleed[0], bleed[1]]


# ---- noise combed along the hair: what makes a flat colour read as fur
def strands(seed, length, width):
    a = np.random.default_rng(seed).normal(size=(S, S)).astype(np.float32)
    a = nd.gaussian_filter(a, width, mode="wrap")
    a /= a.std()
    F = spread(unpack(flow))
    Y, X = np.mgrid[0:S, 0:S].astype(np.float32)
    acc = np.zeros((S, S), np.float32)
    for sgn in (1, -1):
        px, py = X.copy(), Y.copy()
        for k in range(length):
            i, j = np.clip(py.round().astype(int), 0, S - 1), np.clip(px.round().astype(int), 0, S - 1)
            acc += a[i, j]
            px += sgn * F[i, j, 0]
            py += sgn * F[i, j, 1]
    acc /= acc.std()
    return acc[on]


k = S / 2048
fine = strands(1, round(5 * k) + 1, 0.55)
tuft = strands(2, round(12 * k) + 1, 1.6)

# ---- palette, measured on the photographs and brought down to albedo
STRAW, GREY, BLACK = hexa("ad9b7c"), hexa("a0968a"), hexa("241d1a")
ORANGE, CREAM, WHITE, BROWN = hexa("bd9464"), hexa("bda98a"), hexa("d8d0c5"), hexa("8a6440")
UNDER = hexa("3f342b")

wob = (
    np.c_[noise(P, 0.035, 3), noise(P, 0.035, 4), noise(P, 0.035, 5)] * 0.0035
    + np.c_[noise(P, 0.011, 6), noise(P, 0.011, 7), noise(P, 0.011, 8)] * 0.0012
)
Q = P + wob
qx, qy, qz = np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]
# hair ends carry the colour of their root a few millimetres downstream: ragged edges
rag = 0.16 * fine + 0.12 * tuft


def bars(t, period, duty, jitter=0.0):
    """Dark bars along t: 1 inside, soft ragged border."""
    c = np.abs(((t / period + jitter) % 1) - 0.5) * 2  # 0 in the middle of a bar
    return step(duty - c + rag, -0.10, 0.14)


tone = mix(np.tile(STRAW, (n, 1)), np.tile(GREY, (n, 1)), step(noise(P, 0.05, 11), -0.6, 1.2) * 0.7)
dark = np.zeros(n)

# trunk: thin vertical bars, broken, leaning back towards the rump, joined to a dark back
s = qy + 0.22 * (qz - 0.18) * step(qy, 0.0, 0.08) + 0.012 * noise(P, 0.05, 12)
flank = bars(s, 0.0225, 0.42 + 0.10 * noise(P, 0.03, 13)) * step(noise(P * [1, 1, 0.45], 0.013, 14), -1.5, -0.5)
back = step(z, 0.232, 0.252) * step(N[:, 2], 0.45, 0.9)
trunk = 1 - np.clip(legs + tail + head, 0, 1)
belly = step(-N[:, 2], 0.35, 0.85) * step(0.165 - z, 0, 0.02)
dark = np.maximum(dark, flank * trunk * (1 - belly))
dark = np.maximum(dark, trunk * back * step(0.62 - ax / 0.030 + 0.5 * rag + 0.25 * noise(P, 0.02, 15), 0, 0.5) * 0.92)
tone = mix(tone, np.tile(mix(CREAM[None], ORANGE[None], np.array([0.55]))[0], (n, 1)), belly * trunk)
dark = np.maximum(dark, belly * trunk * step(noise(P, 0.011, 16) + 0.5 * rag, 0.9, 1.5) * 0.85)
# chest: two wide faint necklaces
chest = step(-N[:, 1], 0.1, 0.6) * trunk
dark = np.where(chest > 0, np.maximum(dark * (1 - chest), chest * 0.75 * bars(qz + 0.9 * qx**2 / 0.05, 0.030, 0.40, 0.25)), dark)

# legs: bracelets, closed inside, broken in front
h = qz + 0.35 * np.where(y < 0, (y + 0.15), -(y - 0.09)) + 0.004 * noise(P, 0.02, 17)
ring = bars(h, 0.0205, 0.44 + 0.08 * noise(P, 0.02, 18)) * step(z, 0.028, 0.042)
inside = step(-N[:, 0] * np.sign(x), 0.2, 0.8)
dark = dark * (1 - legs) + legs * np.maximum(ring * step(0.9 - 0.35 * noise(P, 0.015, 19), 0.4, 0.9), 0)
dark = np.maximum(dark, legs * inside * step(noise(P, 0.03, 20) + 0.4 * rag, -0.2, 0.6) * step(z, 0.05, 0.08) * 0.8)
tone = mix(tone, np.tile(hexa("a88c66"), (n, 1)), legs * step(0.075 - z, 0, 0.05))
sole = step(0.0075 - z, 0, 0.003) * legs
dark = np.maximum(dark, sole * 0.9)
# the back of the hind feet is black
dark = np.maximum(dark, legs * step(y, 0.02, 0.03) * step(N[:, 1], 0.2, 0.7) * step(0.085 - z, 0, 0.015) * 0.92)

# tail: rings above, brown below, the last third black
ty = qy + 0.003 * noise(P, 0.02, 21)
grow = step(ty, 0.12, 0.30)
tr = bars(ty, 0.0195, 0.42 + 0.30 * grow, 0.3) * step(N[:, 2], -0.55, 0.15)
tip = step(ty + 0.004 * rag, 0.283, 0.300)
line = step(N[:, 2], 0.75, 0.97) * 0.8
dark = dark * (1 - tail) + tail * np.maximum(np.maximum(tr, line), tip)
tone = mix(tone, np.tile(hexa("a58a63"), (n, 1)), tail * step(-N[:, 2], -0.1, 0.6))

# ---- head by rule: a black cap, cream face; her photographs do the drawing
nb, ei, eo, et = LM["nose_b"], LM["eye_in"], LM["eye_out"], LM["eye_top"]
cap = step(z + 0.45 * (y + 0.19) + 0.004 * rag, 0.312, 0.328) * step(y, -0.234, -0.212)
cap = np.maximum(
    cap, 0.85 * step(y, -0.205, -0.180) * step(N[:, 2], 0.2, 0.7) * step(0.020 + 0.004 * tuft - ax, -0.004, 0.006)
)  # and down the nape
muzzle = np.exp(-(((np.c_[ax, y, z] - [0.012, nb[1] + 0.010, nb[2] - 0.004]) / [0.018, 0.018, 0.013]) ** 2).sum(1))
htone = mix(tone, np.tile(CREAM, (n, 1)), np.clip(muzzle * 1.3, 0, 1))
chin = step(nb[2] - 0.008 - z, 0, 0.007) * step(-y, 0.212, 0.226)
htone = mix(htone, np.tile(WHITE, (n, 1)), chin)
hdark = np.maximum(
    cap, bars(qy + 0.5 * qz, 0.026, 0.35) * step(-y, 0.17, 0.19) * step(0.235 - y * 0 + y, 0.02, 0.05) * step(ax, 0.02, 0.035) * 0.85
)
hdark *= 1 - chin
# black behind, light in front up to a thin golden rim, a black brush at the very tip
et_ = LM["ear_tip"]
inn_ = np.where(region == 2)[0][::7]
to_inner, ii_ = cKDTree(P[inn_]).query(P)
other_side = step(-(N * N[inn_[ii_]]).sum(1), -0.45, 0.05) * step(
    to_inner, 0.0008, 0.0022
)  # the back of the ear looks away from the hollow
earback = (
    ear
    * (region != 2)
    * step(ear, 0.3, 0.7)
    * np.maximum(other_side, step(0.005 - np.linalg.norm(np.c_[ax, y, z] - et_, axis=1), 0, 0.003))
)
gold = ear * (region != 2) * step(ear, 0.3, 0.7) * (1 - other_side)
hdark = np.maximum(hdark, earback * 0.97)
tone = mix(tone, htone, head)
dark = dark * (1 - head) + head * hdark
tone = mix(tone, np.tile(hexa("d9c0a8"), (n, 1)), inner)
tone = mix(tone, np.tile(hexa("b99c6c"), (n, 1)), gold)
dark *= 1 - gold
dark *= 1 - inner

pale = step(0.85 * fine + 0.35 * tuft, -0.75, 0.95)  # share of pale tips over dark hair, texel by texel
pale = np.maximum(pale, 0.85 * np.maximum(inner, gold))
pale = np.maximum(pale, 0.55 * belly * trunk + 0.8 * chin * head + 0.35 * legs * step(0.05 - z, 0, 0.03))
rule = mix(np.tile(UNDER, (n, 1)), tone * (1 + 0.12 * fine)[:, None], pale)
rule = mix(rule, np.tile(BLACK, (n, 1)) * (1 + 0.25 * fine)[:, None], np.clip(dark, 0, 1))

# ---- photographs
photo = lambda f: np.asarray(Image.open(join(PHOTOS, f)).convert("RGB"), np.float32) / 255


def sample(im, uvp, blur):
    im = nd.gaussian_filter(im, (blur, blur, 0))
    return lin(np.stack([nd.map_coordinates(im[..., c], [uvp[:, 1], uvp[:, 0]], order=1, mode="nearest") for c in range(3)], 1))


cams = json.load(open(join(W, "cams.json")))
hs = sh.head_inv(P)


def project(name):
    c = cams[name]
    q = np.array(c["q"])
    th = np.linalg.norm(q[:3])
    k_ = q[:3] / th
    K = np.array([[0, -k_[2], k_[1]], [k_[2], 0, -k_[0]], [-k_[1], k_[0], 0]])
    R = np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K
    C = hs @ R.T + [q[3], q[4], np.exp(q[5])]
    f = c["f"] * np.exp(q[6])
    uvp = C[:, :2] / C[:, 2:] * f + np.array(c["c"])
    nn = (N @ sh.RH) @ R.T
    facing = -(nn * C).sum(1) / np.linalg.norm(C, axis=1)
    # what stands in front hides what is behind
    cell = 6
    b = np.full((400, 400), 9e9)
    i, j = (uvp[:, 1] / cell).astype(int), (uvp[:, 0] / cell).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < 400) & (j < 400) & (hs[:, 1] < -0.4)
    np.minimum.at(b, (i[ok], j[ok]), C[ok, 2])
    b = nd.minimum_filter(b, 3)
    vis = np.zeros(n, bool)
    vis[ok] = C[ok, 2] < b[i[ok], j[ok]] + 0.022
    return uvp, facing, vis


lum = lambda c: c @ np.array([0.2126, 0.7152, 0.0722])
acc, wsum = np.zeros((n, 3)), np.zeros(n)
r_eye = np.linalg.norm(np.c_[ax, y, z] - eye, axis=1)
notball = step(r_eye, eye_r + 0.0002, eye_r + 0.0009)
front = step(-y, 0.175, 0.195)
for name, file, gain, side, power in (("bed", "face_bed.jpg", 1.0, 0, 1.0), ("parquet", "face_parquet.jpg", 2.1, 1, 0.35)):
    uvp, facing, vis = project(name)
    im = photo(file)
    c = sample(im, uvp, 1.1) * gain
    w = (
        step(facing, 0.16, 0.55)
        * vis
        * head
        * notball
        * front
        * power
        * step(z, LM["nose_b"][2] - 0.024, LM["nose_b"][2] - 0.016)
        * step(0.108 - np.linalg.norm(P - LM["nose_b"], axis=1), 0, 0.02)
    )
    m = 14
    w *= (uvp[:, 0] > m) & (uvp[:, 1] > m) & (uvp[:, 0] < im.shape[1] - m) & (uvp[:, 1] < im.shape[0] - m)
    if side:
        w *= step(x, 0.018, 0.034)
    if name == "bed":  # past the outline of the head there is only the bedspread
        blue = c[:, 2] > c[:, 0] * 1.05
        w *= 1 - nd.maximum_filter(unpack((blue & (w > 0)).astype(np.float32)), 5)[on]
    acc += c * w[:, None]
    wsum += w
    np.save(join(W, f"face_{name}.npy"), w.astype(np.float32))
face = acc / np.maximum(wsum, 1e-6)[:, None]
FACE_GAIN = 0.70  # lit photograph to albedo
wf = np.clip(wsum * 1.6, 0, 1)
# where the photograph fades out it hands its colour over: the rule is tuned on its border
band = (wf > 0.15) & (wf < 0.9) & (dark < 0.3) & (inner < 0.5)
print("face", (lum(face[band]) * FACE_GAIN).mean().round(3), "rule", lum(rule[band]).mean().round(3))
wf = wf * (1 - np.clip(ear * 1.5, 0, 1)) * (1 - 0.75 * chin)  # the bedspread shows between the ears
col = mix(rule, np.clip(face * FACE_GAIN, 0, 1), wf)

# her left flank, spread on the body with hand picked correspondences: pixel <-> (side, y, z)
body = trimesh.Trimesh(skin["v"], skin["f"], process=False)
PAIRS = [
    ((870, 380), "s", -0.112, 0.140),
    ((1130, 260), "s", -0.115, 0.238),
    ((1190, 620), "s", -0.045, 0.236),
    ((1190, 800), "s", -0.010, 0.238),
    ((1130, 1000), "s", 0.030, 0.242),
    ((1050, 1200), "s", 0.065, 0.240),
    ((950, 1400), "s", 0.097, 0.225),
    ((800, 1505), "s", 0.110, 0.200),
    ((900, 640), "s", -0.055, 0.178),
    ((880, 900), "s", -0.002, 0.180),
    ((760, 720), "s", -0.040, 0.152),
    ((760, 960), "s", 0.012, 0.158),
    ((620, 650), "b", -0.062, 0.002),
    ((570, 900), "b", -0.005, 0.002),
    ((470, 1010), "b", 0.028, 0.010),
    ((365, 1245), "s", 0.034, 0.143),
    ((700, 1300), "s", 0.075, 0.190),
    ((560, 1330), "s", 0.066, 0.168),
    ((430, 1420), "s", 0.074, 0.130),
    ((640, 1470), "s", 0.104, 0.170),
    ((950, 1130), "s", 0.045, 0.212),
    ((1050, 450), "s", -0.080, 0.205),
]
px, at = [], []
for p, kind, a, b in PAIRS:
    o, u = ([0.3, a, b], [-1, 0, 0]) if kind == "s" else ([b, a, -0.2], [0, 0, 1])
    hit = body.ray.intersects_location([o], [u])[0]
    if len(hit):
        q = hit[np.argmin(np.linalg.norm(hit - o, axis=1))]
    else:  # just past the outline: the closest skin will do
        v = skin["v"][skin["v"][:, 0] >= 0]
        q = v[np.argmin(np.linalg.norm(np.cross(v - o, u), axis=1))]
        print("missed", kind, a, b, "->", q.round(3))
    at.append(q)
    px.append(p)
at, px = np.array(at), np.array(px, float) / 1.5 + [180, 380]
full = Image.open(join(PHOTOS, "letto-dall-alto.jpg"))
px *= np.array(full.size) / [1200, 1600]
tps = RBFInterpolator(at, px, kernel="thin_plate_spline", smoothing=2e-7)
hull = cKDTree(at)
# the other flank is the same cat seen from the other side: same drawing, bent, never a mirror
other = x < 0
M = (
    np.c_[ax, y, z]
    + other[:, None] * np.c_[noise(P, 0.06, 31), noise(P, 0.06, 32), noise(P, 0.06, 33)] * 0.006
    + other[:, None] * [0, 0.007, 0]
)
cand = trunk + legs * step(z, 0.10, 0.13) * (y > 0) > 0.02
uvp = np.zeros((n, 2))
I = np.where(cand)[0]
for c in np.array_split(I, 24):
    uvp[c] = tps(M[c])
fl = np.zeros((n, 3))
fl[I] = sample(np.asarray(full, np.float32) / 255, uvp[I], 0.9)
reach = np.zeros(n)
reach[I] = 1 - step(hull.query(M[I])[0], 0.035, 0.055)
wb = np.clip(trunk + legs * step(y, 0.0, 0.02) * step(z, 0.115, 0.140), 0, 1) * reach
wb *= (
    step(y, -0.112, -0.095)
    * (1 - step(y, 0.103, 0.115))
    * (1 - step(z, 0.236, 0.246))
    * step(N[:, 0] * np.sign(x) + 0.9 * (-N[:, 2]) * (np.abs(N[:, 2]) > 0.3), -0.05, 0.3)
)
wb *= np.where(z < 0.15, 1, 1)
sheet = (lum(nd.gaussian_filter1d(fl, 1, axis=0)) > 0.27) & (fl[:, 2] > fl[:, 0] * 0.80)
sheet = nd.maximum_filter(nd.uniform_filter(unpack((sheet & (wb > 0)).astype(np.float32)), 9) > 0.35, 25)[on]
wb *= 1 - nd.gaussian_filter(unpack(sheet.astype(np.float32)), 6)[on]
# take the slow light of the window out of it
raw = np.log(np.maximum(lum(fl), 1e-3))
im, ma = unpack(raw * wb), unpack(wb.astype(np.float32))
sg = 70 * k
slow = (nd.gaussian_filter(im, sg) / np.maximum(nd.gaussian_filter(ma, sg), 1e-3))[on]
target = np.log(0.105)
fl = fl * np.exp((target - slow) * 0.55)[:, None]
FLANK_GAIN = 0.95
band = wb > 0.6
print("flank", lum(fl[band]).mean().round(3), "rule", lum(rule[band]).mean().round(3))
col = mix(col, np.clip(fl * FLANK_GAIN, 0, 1), wb)
np.savez(join(W, "masks.npz"), wf=wf, wb=wb)

# nose leather, mouth, lids
leather = np.zeros(n)
u = np.c_[ax, y, z]
ny = LM["nose"]
in_nose = (z < ny[2] - 0.0002 + 0.12 * (ny[0] - ax)) & (z > nb[2] + 0.0004 + 0.80 * ax) & (y < ny[1] + 0.0035) & (ax < ny[0] - 0.0006)
leather = nd.gaussian_filter(unpack(in_nose.astype(np.float32)), 1.3 * k)[on]
col = mix(col, np.tile(hexa("b0603c"), (n, 1)) * (1 + 0.10 * noise(P, 0.0012, 41))[:, None], leather)
edge = np.clip(4 * leather * (1 - leather), 0, 1)
col = mix(col, np.tile(hexa("3a221b"), (n, 1)), edge * 0.7)
mouth = (region == 3).astype(float)
deep = step(y - nb[1], 0.010, 0.020)[:, None]  # lips are dark, the pink starts behind the teeth
col = mix(col, hexa("2c1d19") * (1 - deep) + hexa("a35a55") * deep, mouth)
rim = step(eye_r + 0.0030 - r_eye + 0.0003 * noise(P, 0.004, 42), 0, 0.0012) * head
col = mix(col, np.tile(hexa("17110f"), (n, 1)), rim)

# her light hair is straw, not grey: the bedroom window and the phone cooled it down
straw = step(lum(col), 0.05, 0.16) * (1 - 0.65 * step(lum(col), 0.40, 0.60)) * (1 - leather) * (1 - mouth) * (1 - inner)
col = mix(col, col * [0.99, 0.935, 0.74], straw)
col = mix(col, col * [1.05, 0.97, 0.80], straw * wf)
col = np.clip(col, 0.010, 0.80)
stripe = 1 - step(lum(col), 0.022, 0.085)
light = step(lum(col), 0.26, 0.45)
root = np.clip(0.80 * (1 - light) - 0.35 * belly * trunk, 0.05, 1)
length = np.clip(L / 26.0, 0, 1) * (1 - leather)
to8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
Image.fromarray(to8(spread(unpack(srgb(col).astype(np.float32))))[::-1]).save(join(OUT, "coat_tip.png"))
Image.fromarray(to8(spread(unpack(np.c_[length, root, stripe].astype(np.float32))))[::-1]).save(join(OUT, "coat_data.png"))
print("face from photographs", round(float((wf * head).sum() / head.sum()), 2), "flank", round(float(wb.sum() / trunk.sum()), 2))
