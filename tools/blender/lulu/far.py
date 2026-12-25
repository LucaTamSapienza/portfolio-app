"""Lulù from the saddle. Three metres away her head is forty pixels wide and a painted hair is nothing: what is left has to be
drawn on purpose, the way a stage face is. This paints a second, small coat with fewer and larger marks (cap, M, eyeliner, pale
muzzle, bib, broad bars) and takes the gold out of the close one: in her photographs she is grey and brown.

blender -b -P far.py -- <blend with body> <coat_tip image> <out dir>"""
import bpy, sys, os
import numpy as np
SRC, COAT, OUT = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=SRC)
me = bpy.data.objects["body"].data
me.calc_loop_triangles()
n = len(me.vertices)
co, no = np.empty(n * 3), np.empty(n * 3)
me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no)
co, no = co.reshape(-1, 3), no.reshape(-1, 3)
T = len(me.loop_triangles)
tv, tl = np.empty(T * 3, int), np.empty(T * 3, int)
me.loop_triangles.foreach_get("vertices", tv); me.loop_triangles.foreach_get("loops", tl)
uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv)
tv, uv = tv.reshape(-1, 3), uv.reshape(-1, 2)[tl].reshape(-1, 3, 2)
bare = np.empty(n * 4, np.float32); me.color_attributes[0].data.foreach_get("color", bare); bare = bare.reshape(-1, 4)[:, 1]

M = 1024                                                    # where on the body every texel lies
P, N, B, on = np.zeros((M, M, 3)), np.zeros((M, M, 3)), np.zeros((M, M)), np.zeros((M, M), bool)
size = np.ceil(np.ptp(uv, 1).max(1) * M).astype(int)
for m in np.unique(size):
    q, c = size == m, int(m) * 2 + 2
    a, b = np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, c)); ok = a + b <= 1.0001
    w = np.stack([1 - a[ok] - b[ok], a[ok], b[ok]])
    at = np.einsum("tkc,kp->tpc", uv[q], w); i = np.clip((at * M).astype(int), 0, M - 1)
    y, x = i[..., 1], i[..., 0]
    P[y, x], N[y, x] = np.einsum("tkc,kp->tpc", co[tv[q]], w), np.einsum("tkc,kp->tpc", no[tv[q]], w)
    B[y, x], on[y, x] = np.einsum("tk,kp->tp", bare[tv[q]], w), True


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def soft(a, r, w=None):
    """Blur that never leaves the skin: empty texels weigh nothing."""
    w = on.astype(float) if w is None else w
    k = np.exp(-np.linspace(-2, 2, 2 * r + 1) ** 2); k /= k.sum()
    a = a if a.ndim == 3 else a[..., None]
    def go(z):
        for ax in (0, 1):
            pad = [(0, 0)] * z.ndim; pad[ax] = (r, r); e = np.pad(z, pad); o = np.zeros_like(z)
            for j, kk in enumerate(k):
                s = [slice(None)] * z.ndim; s[ax] = slice(j, j + M); o += kk * e[tuple(s)]
            z = o
        return z
    return np.squeeze(go(a * w[..., None]) / np.maximum(go(w)[..., None], 1e-4))


img = bpy.data.images.load(COAT); img.colorspace_settings.name = "Non-Color"
S = img.size[0]; px = np.empty(S * S * 4, np.float32); img.pixels.foreach_get(px)
srgb = px.reshape(S, S, 4)[..., :3].astype(np.float64); lin = np.where(srgb < .04045, srgb / 12.92, ((srgb + .055) / 1.055) ** 2.4)
LUM = np.array([.2126, .7152, .0722])


def grey(c, k, tint=(1.03, 1.0, .93)):
    """Less gold, same lightness."""
    l = (c @ LUM)[..., None]; return l * np.array(tint) * k + c * (1 - k)


pink = np.clip((lin[..., 0] / np.maximum(lin[..., 1], 1e-3) - 2.1) / .5, 0, 1)[..., None]      # nose and pads keep their colour
near = lin * pink + grey(lin, .62) * (1 - pink)
half = near.reshape(M, S // M, M, S // M, 3).mean((1, 3)) if S > M else near

x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
side = P[..., 0]
near_to = lambda c, s=(1, 1, 1): np.sqrt(((x - c[0]) * s[0]) ** 2 + ((y - c[1]) * s[1]) ** 2 + ((z - c[2]) * s[2]) ** 2)
over = lambda col, c, k: col * (1 - k[..., None]) + np.array(c) * k[..., None]
STRAW, DARK, CREAM = (.250, .222, .182), (.030, .027, .025), (.62, .57, .49)

col = soft(half, 9); l = (col @ LUM)[..., None]
col = col / np.maximum(l, .01) * (np.clip(l, .06, .3) * .9 + .045)       # the body as a calm middle tone, its own drawing underneath
wob = .004 * np.sin(z * 95 + side * 40) + .003 * np.sin(side * 160 + y * 50)
head = step(-y, .195, .215) * step(z, .235, .262)
trunk = (1 - head) * step(z, .13, .17)
bars = lambda t, per, duty: step(np.cos(2 * np.pi * t / per), duty - .35, duty + .35)
flank = trunk * step(np.abs(N[..., 0]), .1, .5) * (1 - step(-y, .13, .16))
col = over(col, DARK, flank * bars(y + wob, .040, .15) * .72)
col = over(col, DARK, trunk * step(N[..., 2], .5, .85) * step(.016 - x, -.004, .004) * .8)       # line down the back
leg = (1 - trunk) * (1 - head) * step(z, .035, .055) * (y < .2)
col = over(col, STRAW, leg * .7); col = over(col, DARK, leg * bars(z + wob, .034, .05) * .82)
paw = step(.036 - z, -.006, .006) * (y < .2); col = over(col, (.36, .32, .265), paw * .85)
# bib and throat: the pale patch under the face that says which way she is turned
bib = step(-y, .150, .178) * step(z, .105, .15) * (1 - step(z, .262, .272)) * step(-N[..., 1], -.15, .45) * (1 - leg)
col = over(col, (.50, .455, .385), bib * .85)
for h, k in ((.205, .55), (.163, .45)):                                                          # two necklaces, open at the front
    col = over(col, DARK, bib * np.exp(-((z - h - 6 * x * x + wob * .5) / .0055) ** 2) * k * step(x, .004, .016))
# the face
E_ = (.0155, -.2435, .2925)
de = near_to(E_)
face = head * step(-y, .222, .238)
col = over(col, STRAW, head * .75)
cap = head * step(z, .306, .318) * (1 - face * .6); col = over(col, DARK, cap * .80)
brow = head * step(z, .299, .305) * step(-N[..., 1] + N[..., 2], .2, .7) * step(.030 - x, -.004, .004)
col = over(col, DARK, brow * bars(side + 0.0, .0150, .15) * .85)                                    # the M, as four strokes
for a, b in (((.026, -.236, .290), (.046, -.205, .277)), ((.021, -.238, .279), (.043, -.205, .259))):   # two lines across each cheek
    a, b = np.array(a), np.array(b); Q = np.stack([x, y, z], -1); t = np.clip(((Q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    col = over(col, DARK, head * np.exp(-(np.linalg.norm(Q - a - t[..., None] * (b - a), axis=-1) / .0036) ** 2) * .85)
col = over(col, CREAM, head * step(.0205 - de, -.003, .003) * .75)
col = over(col, DARK, head * step(.0132 - de, -.0012, .0012))
col = over(col, (.20, .13, .085), head * np.exp(-(x / .0065) ** 2) * step(-y, .244, .250) * step(z, .278, .284) * .8)       # warm bridge of the nose
muz = head * step(-y, .246, .254) * step(.279 - z, -.003, .003); col = over(col, (.74, .69, .61), muz * .95)
chin = step(-y, .222, .24) * step(.268 - z, -.004, .004) * step(z, .238, .250); col = over(col, (.70, .65, .57), chin * .8)
ear = step(z, .318, .328) * step(x, .022, .029)
inside = ear * step(-N[..., 1], -.05, .35)
col = over(col, (.022, .020, .020), ear * (1 - inside)); col = over(col, (.52, .42, .36), inside * .9)
raw = soft(half, 2); red = np.clip((raw[..., 0] / np.maximum(raw[..., 1], 1e-3) - 1.75) / .5, 0, 1) * step(B, .3, .6); col = over(col, (.34, .13, .10), red)
col = np.clip(soft(col, 2), .02, .85)
for _ in range(14):                                          # bleed over the empty paper, or the small pictures of it go grey
    e = soft(col, 3, on.astype(float)); f = np.zeros((M, M)); f[:] = on
    grown = soft(np.ones((M, M)), 3) > .05; new = grown & ~on; col[new] = e[new]; on |= new


def write(c, name, px):
    k = c.shape[0] // px; c = c.reshape(px, k, px, k, 3).mean((1, 3)) if k > 1 else c
    s = np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)
    i = bpy.data.images.new(name, px, px); i.colorspace_settings.name = "Non-Color"
    i.pixels.foreach_set(np.dstack([s, np.ones((px, px))]).astype(np.float32).ravel()); i.filepath_raw, i.file_format = os.path.join(OUT, name + ".png"), "PNG"; i.save(); print("COAT", name, px)


write(col, "coat_far", 512); write(np.clip(near, .012, .85), "coat_near", S)
