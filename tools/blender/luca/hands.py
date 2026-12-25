"""What a hand has and a glove has not: red knuckles and fingertips, creases over the joints, tendons, veins. Ears and nose take a little
red too, and the eyebrows are drawn hair by hair. Painted straight on the finished skin, where every texel knows its place on the body.
   uv run --with numpy --with pillow python tools/blender/luca/hands.py <body.json> <skin_albedo.png> <out dir>
<body.json> comes from tools/assets/dump.mjs. Writes skin_albedo.png and skin_normal.png."""
import sys, json, numpy as np
from PIL import Image, ImageFilter
B, SRC, OUT = sys.argv[1:4]; d = json.load(open(B)); im = Image.open(SRC).convert("RGB"); S = im.size[0]; lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, 1) ** (1 / 2.4) - .055)
C = lin(np.asarray(im, float) / 255); P, N, T = (np.array(d[k], float) for k in "PNT"); F = np.array(d["I"]).reshape(-1, 3); names = d["names"]
joint = {n: np.linalg.inv(np.array(m, float).reshape(4, 4).T)[:3, 3] for n, m in zip(names, d["bind"])}
# ---- where each texel is
pos, nor, tan, hit = np.zeros((S, S, 3)), np.zeros((S, S, 3)), np.zeros((S, S, 3)), np.zeros((S, S), bool); bit = np.zeros((S, S, 3))
for f in F:
    t = T[f] * S; lo, hi = np.floor(t.min(0) - 1).astype(int), np.ceil(t.max(0) + 1).astype(int); lo, hi = np.clip(lo, 0, S - 1), np.clip(hi, 1, S); x, y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5); a, b, c = t
    e1, e2 = b - a, c - a; D = e1[0] * e2[1] - e1[1] * e2[0]
    if abs(D) < 1e-9: continue
    u = ((x - a[0]) * e2[1] - (y - a[1]) * e2[0]) / D; v = (e1[0] * (y - a[1]) - e1[1] * (x - a[0])) / D; m = (u > -.08) & (v > -.08) & (u + v < 1.08); w = np.stack([1 - u - v, u, v], -1)[m]; Y, X = np.nonzero(m); Y += lo[1]; X += lo[0]
    q0, q1 = P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]; pos[Y, X] = w @ P[f]; nor[Y, X] = w @ N[f]; hit[Y, X] = True; tan[Y, X] = (q0 * e2[1] - q1 * e1[1]) / D; bit[Y, X] = (q1 * e1[0] - q0 * e2[0]) / D
nor /= np.maximum(np.linalg.norm(nor, axis=-1), 1e-9)[..., None]
rng = np.random.default_rng(4); noise = lambda k: (lambda a: (a - a.mean()) / a.std())(np.asarray(Image.fromarray((rng.random((S, S)) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(k)), float))
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); red, dark, high = np.zeros((S, S)), np.zeros((S, S)), np.zeros((S, S)); bend = noise(5)
for s, sx in (("l", 1), ("r", -1)):
    J = {k: joint[f"{k}_{s}"] for k in ["hand"] + [f"{f}_{i:02d}" for f in ("thumb", "index", "middle", "ring", "pinky") for i in (1, 2, 3)]}; near = hit & (np.linalg.norm(pos - J["middle_01"], axis=-1) < .125) & (pos[..., 0] * sx > .1)
    back = np.cross(J["index_01"] - J["hand"], J["pinky_01"] - J["hand"]); back /= np.linalg.norm(back); back *= np.sign(back @ np.array([sx, 1., 0])); up = sm(.05, .6, nor @ back)
    owner = np.full((S, S), 9.); which = np.zeros((S, S), int); fingers = ("thumb", "index", "middle", "ring", "pinky"); rays = {}
    for k, f in enumerate(fingers):
        a, b, c = (J[f"{f}_{i:02d}"] for i in (1, 2, 3)); tip = c + (c - b) * .95; r = np.full((S, S), 9.)
        for p, q in ((a, b), (b, c), (c, tip)): t = np.clip(((pos - p) @ (q - p)) / ((q - p) @ (q - p)), 0, 1); r = np.minimum(r, np.linalg.norm(pos - p - t[..., None] * (q - p), axis=-1))
        which = np.where(r < owner, k, which); owner = np.minimum(owner, r); rays[k] = (a, b, c, tip)
    for k, f in enumerate(fingers):
        a, b, c, tip = rays[k]; mine = near & (which == k) & (owner < .022); up_ = sm(-.05, .45, nor @ (back if k else (lambda v: v / np.linalg.norm(v))(back + np.array([-sx * .6, 0, .7]))))
        for p, q, big, lines in ((a, b, .0125, 0), (b, c, .0085, 4), (c, tip, .0065, 2)):
            ax = (q - p) / np.linalg.norm(q - p); x = (pos - p) @ ax + bend * .0005; g = np.exp(-(x / big) ** 2) * mine * up_; red += g * (.9 if lines else .75)
            for i in range(lines): o = (i - (lines - 1) / 2) * .0021; l = np.exp(-((x - o * (1 + .15 * i)) / .00042) ** 2) * np.exp(-(x / .0065) ** 2) * mine * up_; dark += l * .22 * np.clip(.8 + .5 * bend, .1, 1.4); high -= l * .8
            if lines: high += np.exp(-(x / .0055) ** 2) * mine * up_ * .55
        x = (pos - c) @ ((tip - c) / np.linalg.norm(tip - c)); red += sm(.006, .02, x) * mine * .55
        if k:   # the tendon of each finger, and what runs between two of them
            w = J["hand"] * .72 + a * .28; t = np.clip(((pos - w) @ (a - w)) / ((a - w) @ (a - w)), 0, 1); r = np.linalg.norm(np.cross(pos - w - t[..., None] * (a - w), back), axis=-1); on = near & (t > .02) & (t < .97) & (owner > .004); high += np.exp(-(r / .0021) ** 2) * on * up * .7 * np.sin(np.pi * t); dark += np.exp(-((r - .0055) / .003) ** 2) * on * up * .10
    for (p, q) in (((.35, .1), (.9, .25)), ((.4, .5), (.85, .62)), ((.55, .3), (.8, .55))):     # veins, a hint of blue under the skin
        e, g = J["index_01"] - J["hand"], J["pinky_01"] - J["hand"]; at = lambda z: J["hand"] + (e * (1 - z[1]) + g * z[1]) * z[0]; p, q = at(p), at(q); t = np.clip(((pos - p) @ (q - p)) / ((q - p) @ (q - p)), 0, 1); r = np.linalg.norm(np.cross(pos - p - t[..., None] * (q - p), back), axis=-1) + bend * .0006; v = np.exp(-(r / .0013) ** 2) * near * up * (owner > .003) * sm(0, .15, t) * sm(1, .85, t); high += v * .5; C[..., 0] *= 1 - .14 * v; C[..., 1] *= 1 - .05 * v
    creases = noise(1.1) * noise(2.2); high += np.where(near, creases * .10, 0); dark += np.where(near, np.clip(-creases, 0, 1) * .05, 0); C = np.where(near[..., None], C * (1 + .07 * noise(9))[..., None], C)
ear = hit & (np.abs(pos[..., 0]) > .066) & (pos[..., 1] > 1.655) & (pos[..., 1] < 1.745) & (np.abs(pos[..., 2] - .025) < .035); red += ear * .75 * sm(.066, .08, np.abs(pos[..., 0])); nose = hit & (pos[..., 2] > .155) & (pos[..., 1] > 1.63) & (pos[..., 1] < 1.74); red += nose * .35
red = np.clip(np.asarray(Image.fromarray((np.clip(red, 0, 1.3) / 1.3 * 255).astype("u1")).filter(ImageFilter.GaussianBlur(1.6)), float) / 255 * 1.3, 0, 1.2) * (1 + .12 * noise(3))
C = C * (1 - red[..., None] * np.array([.06, .30, .27])) * (1 - np.clip(dark, 0, .6))[..., None] * np.array([1, 1, 1])
# ---- eyebrows: they were cards with everything else that grew on his head
if d["brows"]:
    E = np.array(d["brows"]); on = np.argwhere(hit & (pos[..., 2] > .09) & (pos[..., 1] > 1.70) & (pos[..., 1] < 1.765)); q = pos[on[:, 0], on[:, 1]]; r = np.sqrt(((q[:, None] - E[None]) ** 2).sum(-1).min(1)) if len(on) < 60000 else np.ones(len(on)); lines = .5 + .5 * np.sin((q[:, 1] * 1.6 - np.abs(q[:, 0]) * .55) * 5200 + rng.normal(0, .5, len(on))); k = sm(.0042, .0010, r) * (.62 + .38 * lines) * .86; C[on[:, 0], on[:, 1]] = C[on[:, 0], on[:, 1]] * (1 - k[:, None]) + np.array([.045, .030, .021]) * k[:, None]; print("BROWS", len(E), int((k > .3).sum()), "texels")
Image.fromarray((np.clip(srgb(np.clip(C, .02, .85)), 0, 1) * 255 + .5).astype("u1")).save(f"{OUT}/skin_albedo.png")
# ---- the same creases for the light: height in millimetres, slopes measured in metres on the skin
H = np.clip(high, -2, 2); H = (4 * H + 2 * sum(np.roll(H, k, a) for a in (0, 1) for k in (1, -1)) + sum(np.roll(np.roll(H, k, 0), l, 1) for k in (1, -1) for l in (1, -1))) / 16; H = H * .0010 * hit; gu, gv = np.gradient(H, axis=1), np.gradient(H, axis=0); mu, mv = (np.maximum(np.linalg.norm(t, axis=-1), 1e-4) * (1. if S else 1) for t in (tan, bit)); su, sv = np.where(hit, gu / mu, 0), np.where(hit, gv / mv, 0)
n = np.stack([-su, sv, np.ones((S, S))], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray((np.clip(n * .5 + .5, 0, 1) * 255 + .5).astype("u1")).save(f"{OUT}/skin_normal.png"); print("SKIN", S, "red", round(float(red[hit].mean()), 3), "slope", round(float(np.abs(su[hit]).max()), 2))
