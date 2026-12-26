"""Lulù from the saddle. Three metres away her head is forty pixels wide and a painted hair is nothing: what is left has to be
drawn on purpose, the way a stage face is. This paints a second, small coat with fewer and larger marks (cap, M, eyeliner, pale
muzzle, bib, broad bars) and takes the gold out of the close one: in her photographs she is grey and brown.

blender -b -P far.py -- <blend with body> <coat_tip image> <out dir>"""

import bpy, sys, os
import numpy as np

SRC, COAT, OUT = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.open_mainfile(filepath=SRC)
me = bpy.data.objects["body"].data
me.calc_loop_triangles()
n = len(me.vertices)
co, no = np.empty(n * 3), np.empty(n * 3)
me.vertices.foreach_get("co", co)
me.vertices.foreach_get("normal", no)
co, no = co.reshape(-1, 3), no.reshape(-1, 3)
T = len(me.loop_triangles)
tv, tl = np.empty(T * 3, int), np.empty(T * 3, int)
me.loop_triangles.foreach_get("vertices", tv)
me.loop_triangles.foreach_get("loops", tl)
uv = np.empty(len(me.loops) * 2)
me.uv_layers[0].data.foreach_get("uv", uv)
tv, uv = tv.reshape(-1, 3), uv.reshape(-1, 2)[tl].reshape(-1, 3, 2)
bare = np.empty(n * 4, np.float32)
me.color_attributes[0].data.foreach_get("color", bare)
bare = bare.reshape(-1, 4)[:, 1]

M = 1024  # where on the body every texel lies
P, N, B, on = np.zeros((M, M, 3)), np.zeros((M, M, 3)), np.zeros((M, M)), np.zeros((M, M), bool)
size = np.ceil(np.ptp(uv, 1).max(1) * M).astype(int)
for m in np.unique(size):
    q, c = size == m, int(m) * 2 + 2
    a, b = np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, c))
    ok = a + b <= 1.0001
    w = np.stack([1 - a[ok] - b[ok], a[ok], b[ok]])
    at = np.einsum("tkc,kp->tpc", uv[q], w)
    i = np.clip((at * M).astype(int), 0, M - 1)
    y, x = i[..., 1], i[..., 0]
    P[y, x], N[y, x] = np.einsum("tkc,kp->tpc", co[tv[q]], w), np.einsum("tkc,kp->tpc", no[tv[q]], w)
    B[y, x], on[y, x] = np.einsum("tk,kp->tp", bare[tv[q]], w), True


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def soft(a, r, w=None):
    """Blur that never leaves the skin: empty texels weigh nothing."""
    w = on.astype(float) if w is None else w
    k = np.exp(-(np.linspace(-2, 2, 2 * r + 1) ** 2))
    k /= k.sum()
    a = a if a.ndim == 3 else a[..., None]

    def go(z):
        for ax in (0, 1):
            pad = [(0, 0)] * z.ndim
            pad[ax] = (r, r)
            e = np.pad(z, pad)
            o = np.zeros_like(z)
            for j, kk in enumerate(k):
                s = [slice(None)] * z.ndim
                s[ax] = slice(j, j + M)
                o += kk * e[tuple(s)]
            z = o
        return z

    return np.squeeze(go(a * w[..., None]) / np.maximum(go(w)[..., None], 1e-4))


img = bpy.data.images.load(COAT)
img.colorspace_settings.name = "Non-Color"
S = img.size[0]
px = np.empty(S * S * 4, np.float32)
img.pixels.foreach_get(px)
srgb = px.reshape(S, S, 4)[..., :3].astype(np.float64)
lin = np.where(srgb < 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
LUM = np.array([0.2126, 0.7152, 0.0722])


def grey(c, k, tint=(1.075, 1.0, 0.885)):
    """Less gold, same lightness."""
    l = (c @ LUM)[..., None]
    return l * np.array(tint) * k + c * (1 - k)


x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
large = lambda a: np.repeat(np.repeat(a, S // M, 0), S // M, 1) if S > M else a
pink = np.clip((lin[..., 0] / np.maximum(lin[..., 1], 1e-3) - 2.1) / 0.5, 0, 1)[..., None]  # nose and pads keep their colour
near = lin * pink + grey(lin, 0.62) * (1 - pink)
# White paper has no ceiling, fur has: the tips are lifted again when they are drawn, and her pale muzzle came out as cotton wool
head_ = large(step(-y, 0.195, 0.225) * step(z, 0.235, 0.262))[..., None]
l = (near @ LUM)[..., None]
cap_ = 0.40 - 0.14 * large(np.exp(-((np.sqrt((x - 0.0176) ** 2 + (z - 0.292) ** 2) / 0.013) ** 4)) * step(-y, 0.225, 0.235))[..., None]
near = near * (1 - head_ * (1 - pink)) + near / np.sqrt(1 + (l / cap_) ** 2) * head_ * (1 - pink)
# The nose is brick, not a carrot: dark along its edge, with two dark commas for nostrils
pad = np.sqrt((x / 0.0064) ** 2 + ((z - 0.2702) / 0.0044) ** 2)
on_nose = step(-y, 0.2635, 0.2662) * step(z, 0.2622, 0.2632) * (1 - step(z, 0.2748, 0.2756)) * (1 - step(x, 0.0068, 0.0078))
edge = step(pad, 0.66, 0.98)
nose = np.array((0.225, 0.098, 0.072)) * (1 - edge[..., None]) + np.array((0.045, 0.026, 0.022)) * edge[..., None]
comma = np.exp(-(((x - 0.0034) / 0.0014) ** 2 + ((z - 0.2684 + 0.35 * (x - 0.0034)) / 0.0010) ** 2))
nose = nose * (1 - 0.85 * comma[..., None])
k = large(on_nose)[..., None] * pink
near = near * (1 - k) + large(nose) * k
half = near.reshape(M, S // M, M, S // M, 3).mean((1, 3)) if S > M else near

side = P[..., 0]
near_to = lambda c, s=(1, 1, 1): np.sqrt(((x - c[0]) * s[0]) ** 2 + ((y - c[1]) * s[1]) ** 2 + ((z - c[2]) * s[2]) ** 2)
over = lambda col, c, k: col * (1 - k[..., None]) + np.array(c) * k[..., None]
STRAW, DARK, CREAM = (
    (0.150, 0.128, 0.098),
    (0.040, 0.030, 0.022),
    (0.34, 0.30, 0.245),
)  # her stripes are brown: in no photograph of her, not even under a lamp, is there a black

col = soft(half, 9)
l = (col @ LUM)[..., None]
col = col / np.maximum(l, 0.01) * (np.clip(l, 0.04, 0.24) * 0.66 + 0.014)  # the body as a calm middle tone, its own drawing underneath
wob = (
    0.0045 * np.sin(z * 95 + side * 40)
    + 0.0035 * np.sin(side * 160 + y * 50)
    + 0.0022 * np.sin(z * 310 + side * 170 + 40 * y)
    + 0.0018 * np.sin(y * 420 - z * 230 + 2)
)
# no stripe is as strong at one end as at the other
faint = 0.62 + 0.38 * np.sin(z * 130 + side * 95 + 1.7 * np.sin(y * 85)) * np.sin(y * 74 + 2.1 * np.sin(z * 60))
head = step(-y, 0.195, 0.215) * step(z, 0.235, 0.262)
trunk = (1 - head) * step(z, 0.13, 0.17)
bars = lambda t, per, duty: step(np.cos(2 * np.pi * t / per), duty - 0.35, duty + 0.35)
flank = trunk * step(np.abs(N[..., 0]), 0.1, 0.5) * (1 - step(-y, 0.13, 0.16))
col = over(col, DARK, flank * bars(y + wob, 0.0315, 0.42) * 0.85 * faint)
col = over(col, DARK, trunk * step(N[..., 2], 0.5, 0.85) * step(0.016 - x, -0.004, 0.004) * 0.8)  # line down the back
leg = (1 - trunk) * (1 - head) * step(z, 0.035, 0.055) * (y < 0.2)
col = over(col, STRAW, leg * 0.7)
col = over(
    col, DARK, leg * bars(z + wob, 0.0235, 0.30) * (0.82 - 0.5 * step(z, 0.085, 0.125)) * faint
)  # the bars fade out towards the elbow, where leg becomes chest
paw = step(0.036 - z, -0.006, 0.006) * (y < 0.2)
col = over(col, (0.175, 0.150, 0.116), paw * 0.6)
# between one toe and the next, behind the heel and round the pads there is no light, and a speckle of dark hairs goes on down to the claws
paws = step(0.075 - z, -0.012, 0.012) * (y < 0.2) * (z > -1)
dip = np.zeros((M, M))
for r_ in (3, 7):
    dip = np.maximum(dip, step(((soft(P, r_) - P) * N).sum(-1), 0.0003 * r_ / 3, 0.0014 * r_ / 3))
speck = np.sin(side * 900 + 3 * np.sin(z * 500)) * np.sin(y * 800 + 3 * np.sin(side * 600)) * np.sin(z * 700 + 2 * np.sin(y * 450))
col = over(col, DARK, paws * np.clip(0.85 * dip + 0.4 * step(speck, 0.1, 0.6), 0, 0.9))
# throat and chest: tawny, a shade above the flanks, and it fades out everywhere: an edge here is a shawl around her neck
bib = (
    step(-y, 0.135, 0.20)
    * step(z, 0.09, 0.19)
    * (1 - step(z, 0.255, 0.275))
    * step(-N[..., 1], -0.35, 0.75)
    * (1 - step(x, 0.012, 0.052))
    * (1 - leg)
)
col = over(col, (0.175, 0.150, 0.116), bib * 0.7)
front = step(-y, 0.11, 0.16) * step(z, 0.13, 0.17) * (1 - step(z, 0.255, 0.27)) * (1 - leg)
for h, k in ((0.236, 0.75), (0.208, 0.95), (0.180, 0.95), (0.153, 0.85)):  # necklaces, broken at the front
    col = over(
        col, DARK, front * np.exp(-(((z - h - 5 * x * x + wob * 0.7) / 0.0056) ** 2)) * k * faint * (0.7 + 0.3 * step(x, 0.003, 0.018))
    )
# Out of the bag she shows whoever follows her the breast and the belly: the same bars go on down there, each broken in the
# middle and out of step with its other half. Plain, she was a statuette in the sun
under = (
    (1 - head)
    * step(-0.75 * N[..., 1] - 0.66 * N[..., 2], 0.1, 0.5)
    * step(z, 0.092, 0.112)
    * (1 - step(z, 0.150, 0.166))
    * (1 - step(x, 0.062, 0.075))
)
col = over(
    col,
    DARK,
    under * bars(y - z + wob * 1.3 + 0.0045 * np.sign(side) + 3 * x * x, 0.026, 0.38) * 0.8 * (0.25 + 0.75 * step(x, 0.003, 0.012)),
)
# the tail lies along her side when she sits: of one colour it was a slab she had been put on. Rings, open underneath, closer and darker towards a dark tip
tail = step(y, 0.118, 0.142) * step(z, 0.185, 0.200) * step(0.034 - x, -0.003, 0.003)
col = over(col, STRAW, tail * 0.85)
col = over(
    col,
    DARK,
    tail
    * np.maximum(
        bars(y + 0.5 * wob + 1.1 * (y - 0.14) ** 2, 0.0335, 0.40)
        * (0.70 + 0.28 * step(y, 0.16, 0.30))
        * (0.55 + 0.45 * step(N[..., 2], -0.8, 0.1)),
        step(y, 0.326, 0.338),
    ),
)
# the face. Her eye is an almond that climbs outwards: a thin dark line around it, a pale crescent above and one below, never a ring. With
# a ring of cream around a round black patch she was an owl
face = head * step(-y, 0.222, 0.238)
col = over(col, STRAW, head * 0.75)
cap = head * step(z, 0.309, 0.319)
col = over(col, DARK, cap * 0.55)
brow = head * step(z, 0.2990, 0.3030) * step(-N[..., 1] + N[..., 2], 0.2, 0.7) * step(0.026 - x, -0.004, 0.004)
col = over(col, DARK, brow * bars(side, 0.0125, 0.30) * 0.85)  # the M, as four strokes
for a, b in (
    ((0.027, -0.236, 0.2925), (0.046, -0.205, 0.279)),
    ((0.021, -0.238, 0.2775), (0.043, -0.205, 0.259)),
):  # two lines across each cheek
    a, b = np.array(a)[1:], np.array(b)[1:]
    Q = np.stack([y, z], -1)
    t = np.clip(((Q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    col = over(
        col, DARK, head * step(x, 0.018, 0.024) * np.exp(-((np.linalg.norm(Q - a - t[..., None] * (b - a), axis=-1) / 0.0036) ** 2)) * 0.85
    )
ca, sa = np.cos(np.radians(24)), np.sin(np.radians(24))
eu, ev = (x - 0.0176) * ca + (z - 0.2920) * sa, -(x - 0.0176) * sa + (z - 0.2920) * ca
ring = np.hypot(eu / (0.0083 + 0.0008 * np.sign(eu)), ev / 0.0050)
away = (ring - 1) * 0.0056  # metres outside the lids, more or less
col = over(
    col,
    (0.235, 0.200, 0.158),
    face * np.exp(-(((away - 0.0033) / 0.0016) ** 2)) * (0.25 + 0.75 * step(np.abs(ev), 0.0025, 0.0055)) * np.where(ev > 0, 0.75, 0.95),
)
col = over(
    col,
    (0.052, 0.038, 0.029),
    head
    * np.exp(-((x / (0.0052 + 0.0045 * step(z, 0.272, 0.290))) ** 2))
    * step(-y, 0.240, 0.250)
    * step(z, 0.2745, 0.279)
    * (1 - step(z, 0.293, 0.301))
    * 0.9,
)  # the dark bridge of the nose, broad between the eyes
q = np.stack([x, y, z], -1)
a, b = np.array((0.0095, -0.2525, 0.286)), np.array((0.0068, -0.2640, 0.2725))
t = np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
col = over(
    col, DARK, head * np.exp(-((np.linalg.norm(q - a - t[..., None] * (b - a), axis=-1) / 0.0024) ** 2)) * 0.8
)  # from the corner of the eye down to the nose
muz = head * step(-y, 0.243, 0.256) * step(0.273 - z + 0.25 * np.minimum(0.010 - x, 0), -0.003, 0.003) * (1 - 0.85 * step(x, 0.011, 0.021))
col = over(col, (0.285, 0.245, 0.195), muz * 0.85)
for dz in (0.0, -0.0032, -0.0062):
    col = over(
        col, DARK, muz * np.exp(-(((z - 0.2672 - dz + 0.22 * (x - 0.010)) / 0.0007) ** 2)) * step(x, 0.008, 0.011) * 0.5
    )  # the rows her whiskers grow from
chin = step(-y, 0.222, 0.24) * step(0.264 - z, -0.004, 0.004) * step(z, 0.238, 0.250)
col = over(col, (0.33, 0.29, 0.235), chin * 0.8)
col = over(col, DARK, head * step(0.0012 - away, -0.0006, 0.0006))
ear = step(z, 0.318, 0.328) * step(x, 0.022, 0.029)
inside = ear * step(-N[..., 1], -0.05, 0.35)
col = over(col, (0.022, 0.020, 0.020), ear * (1 - inside))
col = over(col, (0.27, 0.205, 0.165), inside * 0.9)
raw = soft(half, 2)
red = np.clip((raw[..., 0] / np.maximum(raw[..., 1], 1e-3) - 1.75) / 0.5, 0, 1) * step(B, 0.3, 0.6)
col = over(col, (0.20, 0.092, 0.070), red)
col = np.clip(soft(col, 1), 0.02, 0.85)
seen = on.ravel().copy()
P0 = P.reshape(-1, 3)[seen]
for _ in range(14):  # bleed over the empty paper, or the small pictures of it go grey
    e = soft(col, 3, on.astype(float))
    f = np.zeros((M, M))
    f[:] = on
    grown = soft(np.ones((M, M)), 3) > 0.05
    new = grown & ~on
    col[new] = e[new]
    on |= new


def write(c, name, px):
    k = c.shape[0] // px
    c = c.reshape(px, k, px, k, 3).mean((1, 3)) if k > 1 else c
    s = np.where(c < 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
    i = bpy.data.images.new(name, px, px)
    i.colorspace_settings.name = "Non-Color"
    i.pixels.foreach_set(np.dstack([s, np.ones((px, px))]).astype(np.float32).ravel())
    i.filepath_raw, i.file_format = os.path.join(OUT, name + ".png"), "PNG"
    i.save()
    print("COAT", name, px)


def look(c, name, back=0, w=420):
    """Seen from the front and from three quarters, in plain colour: enough to judge a drawing."""
    q = c.reshape(-1, 3)[seen]
    out = []
    for a in (0, 0.7, -1.57):
        X, Y = P0[:, 0] * np.cos(a) + P0[:, 1] * np.sin(a), -P0[:, 0] * np.sin(a) + P0[:, 1] * np.cos(a)
        for x0, z0, s_ in ((0, 0.27, 0.16), (0, 0.19, 0.32)):
            cx = -(0.21 if a else 0) * np.sin(a)
            u, v = ((X - cx - x0) / s_ + 0.5) * w, (0.5 - (P0[:, 2] - z0) / s_) * w
            ok = (u >= 1) & (u < w - 1) & (v >= 1) & (v < w - 1)
            o = np.argsort(-Y[ok])
            im = np.full((w, w, 3), 0.18)
            for dx in (0, 1):
                im[v[ok][o].astype(int), u[ok][o].astype(int) + dx - 1 + 1 - dx] = q[ok][o]
            im[v[ok][o].astype(int), u[ok][o].astype(int)] = q[ok][o]
            out.append(im)
    im = np.vstack([np.hstack(out[::2]), np.hstack(out[1::2])])
    write(np.pad(im, ((0, 3 * w - 2 * w), (0, 0), (0, 0)))[::-1], name, 3 * w)


look(col, "look_far")
write(col, "coat_far", 512)
deep = large(paws * dip)[..., None]
bar = large(paws * bars(z + wob, 0.0235, 0.36) * faint)[..., None]
near = near * (1 - 0.72 * deep) * (1 - 0.5 * bar * (1 - deep))
write(np.clip(near, 0.012, 0.85), "coat_near", S)
