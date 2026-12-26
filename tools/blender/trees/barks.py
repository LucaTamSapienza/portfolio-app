"""The bark sheet, 2048 x 1024: stone pine on the left half, plane and cypress a quarter each. All three repeat upwards.
uv run --with numpy --with scipy --with pillow python barks.py SOURCES OUTDIR"""

import sys
import numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd

S, D = Path(sys.argv[1]), Path(sys.argv[2])
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)


def read(n, k, w, h):
    return np.asarray(Image.open(S / f"{n}_{k}.jpg").convert("RGB").resize((w, h), Image.LANCZOS), float) / 255


blur = lambda x, s: nd.gaussian_filter(x, s, mode="wrap")


def sheet(n, w, h):
    return lin(read(n, "c", w, h)), read(n, "n", w, h)[..., :2] * 2 - 1, read(n, "r", w, h)[..., 0], read(n, "h", w, h)[..., 0]


def level(H, s):
    H = H - blur(H, s)
    return np.clip((H - np.percentile(H, 2)) / (np.percentile(H, 98) - np.percentile(H, 2)), 0, 1)


def pine():
    """Big plates, grey where they are old and pink-orange where a flake has just gone, black-brown cracks between them."""
    c, n, r, H = sheet("pine_bark", 1024, 1024)
    h = level(H, 60)
    warm = c[..., 0] / np.maximum(c[..., 2], 0.01)
    warm = np.clip((warm - np.percentile(warm, 35)) / (np.percentile(warm, 97) - np.percentile(warm, 35)), 0, 1)
    l = c.mean(-1)
    l = np.clip(l / blur(l, 40), 0.45, 1.7)
    plate = np.clip((h - 0.22) / 0.3, 0, 1)
    grey, pink, crack = np.array([0.235, 0.200, 0.178]), np.array([0.330, 0.185, 0.115]), np.array([0.060, 0.047, 0.039])
    col = grey + (pink - grey) * (warm * 0.85)[..., None]
    col = (crack + (col - crack) * plate[..., None]) * (l**0.8)[..., None]
    return col, n * 1.25, np.clip(r * 0.25 + 0.68, 0, 1)


def plane():
    """Camouflage: olive and grey skin that drops in patches and leaves cream underneath."""
    c, n, r, H = sheet("bark_platanus", 512, 512)
    c, n, r = (np.concatenate([x, x], 0) for x in (c, n, r))
    rng = np.random.default_rng(3)
    noise = lambda s: (lambda x: (x - x.mean()) / x.std())(blur(rng.normal(size=(1024, 512)), s))
    base = noise((17, 11)) + 0.45 * noise((6, 4)) + 0.12 * noise(1.6)
    cut = lambda t: np.clip((base - t) * 5 + 0.5, 0, 1)[..., None]
    b2 = noise((23, 14)) + 0.4 * noise((5, 4))
    two = np.clip((b2 - 0.35) * 5 + 0.5, 0, 1)[..., None]
    l = c.mean(-1)
    l = np.clip(l / blur(l, 25), 0.6, 1.5)[..., None]
    col = np.array([0.205, 0.200, 0.135]) * (1 - cut(0.25)) + np.array([0.520, 0.490, 0.345]) * cut(0.25)
    col = col * (1 - two * 0.75) + np.array([0.270, 0.240, 0.190]) * two * 0.75
    e = np.stack([np.gradient(blur(base, 1), axis=1), -np.gradient(blur(base, 1), axis=0)], -1)
    return col * l**0.7, n * 0.45 - e * 0.9, np.clip(r * 0.3 + 0.55, 0, 1)


def cypress():
    c, n, r, H = sheet("chinese_cedar_bark", 512, 512)
    c, n, r = (np.concatenate([x, x], 0) for x in (c, n, r))
    l = c.mean(-1)
    l = np.clip(l / blur(l, 40), 0.4, 1.8)[..., None]
    return np.array([0.205, 0.165, 0.130]) * l, n, np.clip(r * 0.2 + 0.75, 0, 1)


parts = [pine(), plane(), cypress()]
col = np.concatenate([p[0] for p in parts], 1)
nrm = np.concatenate([p[1] for p in parts], 1)
rough = np.concatenate([p[2] for p in parts], 1)
Image.fromarray((srgb(np.clip(col, 0.02, 0.85)) * 255 + 0.5).astype("u1")).save(D / "bark_c.png")
Image.fromarray((np.clip(np.dstack([nrm * 0.5 + 0.5, rough]), 0, 1) * 255 + 0.5).astype("u1")).save(D / "bark_n.png")
print("bark", col.reshape(-1, 3).mean(0).round(3))
