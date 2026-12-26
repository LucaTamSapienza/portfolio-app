"""The coat of the other cat. Dyeing hers in the shader kept her drawing and nothing else: a plush toy, one orange from the nose to the tail.
Burnt orange with soft stripes, cream where such a cat is cream (muzzle, throat, chest, belly, inside of the legs, feet, tip of the tail), pink skin.
   uv run --with numpy --with pillow --with scipy python tools/blender/lulu/ginger.py <body.json> <coat_tip> <coat_far> <out dir>
<body.json> is the body of lulu_lod1.glb: P, N, T, C and I. Writes ginger.webp and ginger_far.webp, sRGB, no channel at either end."""

import json, sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter as blur

B, NEAR, FAR, OUT = sys.argv[1:5]
d = json.load(open(B))
d = next(p for p in d["prims"] if p["node"] == "body") if "prims" in d else d
P, N, T, C = (np.array(d[k], float) for k in "PNTC")
F = np.array(d["I"]).reshape(-1, 3)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, 1) ** (1 / 2.4) - 0.055)
rng = np.random.default_rng(11)
STRIPE, COAT, CREAM = np.array([0.330, 0.122, 0.036]), np.array([0.500, 0.245, 0.088]), np.array([0.690, 0.520, 0.335])
NOSE, LIP = np.array([0.500, 0.235, 0.205]), np.array([0.230, 0.105, 0.085])


def laid(S):
    """Place, direction and bareness of the skin under every texel, spread past the seams."""
    hit, at = np.zeros((S, S), bool), np.zeros((S, S, 7))
    A = np.concatenate([P, N, C[:, 1:2]], 1)
    for f in F:
        t = T[f] * S
        lo = np.clip(np.floor(t.min(0)).astype(int), 0, S - 1)
        hi = np.clip(np.ceil(t.max(0)).astype(int) + 1, 1, S)
        x, y = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
        a, b, c = t
        e, g = b - a, c - a
        D = e[0] * g[1] - e[1] * g[0]
        if abs(D) < 1e-9:
            continue
        u = ((x - a[0]) * g[1] - (y - a[1]) * g[0]) / D
        v = (e[0] * (y - a[1]) - e[1] * (x - a[0])) / D
        m = (u > -0.05) & (v > -0.05) & (u + v < 1.05)
        Y, X = np.nonzero(m)
        at[Y + lo[1], X + lo[0]] = np.stack([1 - u - v, u, v], -1)[m] @ A[f]
        hit[Y + lo[1], X + lo[0]] = True
    i = distance_transform_edt(~hit, return_distances=False, return_indices=True)
    return at[i[0], i[1]]


def paint(src, S, near):
    im = lin(np.asarray(Image.open(src).convert("RGB").resize((S, S), Image.LANCZOS), float) / 255)
    L = im @ [0.2126, 0.7152, 0.0722]
    q = laid(S)
    x, y, z, nx, ny, nz, bare = np.moveaxis(q, -1, 0)
    k = S / 1024
    cloud = blur(rng.standard_normal((S, S)), 26 * k)
    cloud /= cloud.std()
    fuzz = blur(rng.standard_normal((S, S)), 5 * k)
    fuzz /= fuzz.std()
    # her stripes, without the hairs: a red tabby has no black, only more red
    wide, soft = blur(L, 34 * k), blur(L, (3.2 if near else 1.2) * k)
    mark = sm(0.80, 1.22, soft / np.maximum(wide, 1e-3) + 0.03 * fuzz) if near else sm(0.035, 0.115, soft)
    out = STRIPE + (COAT - STRIPE) * (0.20 + 0.80 * mark)[..., None]
    out = out * (1 + 0.07 * cloud)[..., None]
    # cream, with an edge that hairs of both colours cross
    nose = np.array([0, y[(bare > 0.6) & (z > z.max() - 0.02)].mean(), z.max()])
    m = np.sqrt((x / 1.25) ** 2 + (y - nose[1] + 0.010) ** 2 + (z - nose[2]) ** 2)
    pale = sm(0.040, 0.020, m + 0.003 * cloud)
    pale = np.maximum(pale, sm(0.10, 0.55, -ny + 0.10 * cloud) * sm(0.02, 0.10, z) * sm(0.046, 0.024, abs(x)) * 0.65)  # chin and throat
    pale = np.maximum(
        pale, sm(0.15, 0.62, nz + 0.12 * cloud) * sm(0.085, 0.125, z) * sm(0.265, 0.215, y) * sm(0.044, 0.020, abs(x)) * 0.5
    )  # chest: a bib, not a front. Any wider, and from behind it is a white line along his shoulder
    # the belly, and only that: under the tail and up the flanks the same light hair drew white flakes along his outline from behind
    pale = np.maximum(pale, sm(0.62, 0.95, -ny + 0.10 * cloud) * sm(0.07, 0.11, y) * sm(-0.19, -0.13, z) * 0.9)
    pale = np.maximum(pale, sm(0.040, 0.022, y + 0.004 * cloud) * 0.85)  # feet
    pale = np.maximum(pale, sm(z.min() + 0.055, z.min() + 0.020, z + 0.004 * cloud) * 0.8)  # the tip of the tail
    if near:
        pale = np.clip(pale + (pale * (1 - pale)) * 1.3 * np.clip(L / np.maximum(blur(L, 4 * k), 1e-3) - 1, -1, 1), 0, 1)
    out = out * (1 - pale[..., None]) + (CREAM * (0.86 + 0.14 * mark)[..., None]) * pale[..., None]
    if near:
        out = out * np.clip(L / np.maximum(blur(L, 3.2 * k), 1e-3), 0.62, 1.42)[..., None] ** 0.8  # every hair of hers is still a hair
    raw = sm(0.45, 0.7, bare)
    skin = LIP + (NOSE - LIP) * sm(0.03, 0.10, soft)[..., None]
    out = out * (1 - raw[..., None]) + skin * raw[..., None]
    return np.clip(out, 0.021, 0.84)


for src, S, near, name in ((NEAR, 1024, True, "ginger"), (FAR, 512, False, "ginger_far")):
    out = paint(src, S, near)
    Image.fromarray((srgb(out) * 255 + 0.5).astype(np.uint8)).save(f"{OUT}/{name}.webp", quality=84, method=6)
    Image.fromarray((srgb(out) * 255 + 0.5).astype(np.uint8)).save(f"{OUT}/{name}.png")
    print(name, S, "mean", out.mean((0, 1)).round(3), "max", out.max((0, 1)).round(3))
