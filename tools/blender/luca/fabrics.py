"""Tileable cloth details at real scale, made from scratch (no photographs). Run with: uv run --with numpy --with pillow python fabrics.py <out dir>
Each tile: <name>_normal.png (OpenGL, +Y up) and <name>_detail.png (R = albedo multiplier around 0.5, G = roughness, B = cavity)."""
import sys, os
import numpy as np
from PIL import Image

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def coords(n):
    a = (np.arange(n) + .5) / n
    return np.meshgrid(a, a)


def tile_noise(n, cells, seed):
    """Smooth periodic noise."""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f, f)
    k = np.hypot(fx, fy)
    amp = np.exp(-((k - cells) / (cells * .5)) ** 2)
    s = np.fft.ifft2(np.fft.fft2(r.standard_normal((n, n))) * amp).real
    return s / s.std()


def save(name, height, depth_over_width, albedo, rough):
    """depth_over_width: how deep height 1 is, compared with the side of the tile."""
    n = height.shape[0]
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * .5 * n * depth_over_width
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * .5 * n * depth_over_width
    nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    nrm = np.stack([-gx * nz, gy * nz, nz], -1)             # image rows go down, texture V goes up
    Image.fromarray(np.uint8(np.clip(nrm * .5 + .5, 0, 1) * 255 + .5)).save(f'{OUT}/{name}_normal.png')
    lo = height
    for s in (1, 2, 4, 8):
        lo = (lo + np.roll(lo, s, 0) + np.roll(lo, -s, 0) + np.roll(lo, s, 1) + np.roll(lo, -s, 1)) / 5
    cav = np.clip(.75 + (height - lo) * 1.4, 0, 1)
    a = albedo / albedo.mean() * .5
    Image.fromarray(np.uint8(np.clip(np.stack([a, rough, cav], -1), 0, 1) * 255 + .5)).save(f'{OUT}/{name}_detail.png')
    print(name, n)


def yarn(d):
    """Round section of a thread, d in -1..1 across it."""
    return np.sqrt(np.clip(1 - d ** 2, 0, 1))


def knit(n=512, wales=16, courses=22):
    """Fine jersey, 3.2 cm square: five wales per centimetre, two leaning legs in every stitch."""
    x, y = coords(n)
    wob = tile_noise(n, 5, 1) * .04
    u = (x * wales + wob) % 1
    v = y * courses
    h = np.zeros((n, n))
    fib = np.zeros((n, n))
    for sg in (-1, 1):
        for k in (-1, 0, 1):
            t = ((v + sg * 0 + k) % courses)
            q = (v % 1) + k                                   # along the stitch
            c = .5 + sg * (.235 + .10 * np.cos(np.pi * np.clip(q, -.35, 1.35)))
            w = .205
            d = (u - c) / w
            along = np.clip(1 - ((q - .5) / .95) ** 2, 0, 1) ** .5
            z = yarn(d) * along * (.75 + .25 * (1 - q))
            m = z > h
            h = np.where(m, z, h)
            fib = np.where(m, np.sin((d * 5 + q * 7 * sg) * 3.1) * .05, fib)
    fuzz = tile_noise(n, 90, 2) * .035
    h = h + fib + fuzz
    save('knit', h, .010, .72 + .28 * np.clip(h, 0, 1) + tile_noise(n, 40, 3) * .02, .90 - .06 * np.clip(h, 0, 1))


def denim(n=1024, ends=48):
    """Right hand 3x1 twill, 2 cm square. Washed: the diagonal is there, the contrast is not."""
    x, y = coords(n)
    slub_w = 1 + tile_noise(n, 6, 4).mean(0, keepdims=True) * 0
    warp_var = np.repeat(rng.normal(0, 1, ends), n // ends + 1)[:n]
    jx = tile_noise(n, 9, 5) * .10
    u, v = x * ends + jx, y * ends + tile_noise(n, 9, 6) * .10
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    over = ((i - j) % 4) != 0                                  # warp on top three times out of four
    du, dv = (u % 1) * 2 - 1, (v % 1) * 2 - 1
    ph = ((i - j) % 4 - 2 + (dv * .5)) / 2.0
    warp = yarn(du * .92) * (.75 + .35 * np.cos(np.clip(ph, -1, 1) * np.pi / 2))
    weft = yarn(dv * .92) * (.45 + .2 * np.cos(du * np.pi / 2))
    h = np.where(over, warp, weft)
    fib = np.sin((du * 2.2 + v * 1.3) * 5) * .05 + tile_noise(n, 160, 8) * .05
    h = h + fib
    wv = np.random.default_rng(3).normal(0, 1, ends)[i % ends] * .05
    fv = np.random.default_rng(4).normal(0, 1, ends)[j % ends] * .03
    al = np.where(over, .50 + wv, .70 + fv) + (h - .7) * .10 + tile_noise(n, 30, 9) * .025
    save('denim', h, .0085, al, .86 + .06 * np.clip(1 - h, 0, 1))


def ballistic(n=512, yarns=24):
    """Ballistic nylon, 2x2 basket weave of fat shiny yarns, 2.4 cm square."""
    x, y = coords(n)
    u, v = x * yarns + tile_noise(n, 6, 11) * .06, y * yarns + tile_noise(n, 6, 12) * .06
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    over = ((i // 2 + j // 2) % 2) == 0
    du, dv = (u % 1) * 2 - 1, (v % 1) * 2 - 1
    lu, lv = ((v / 2) % 1) * 2 - 1, ((u / 2) % 1) * 2 - 1      # along each float
    a = yarn(du * .95) * (.55 + .5 * np.cos(lu * np.pi / 2))
    b = yarn(dv * .95) * (.55 + .5 * np.cos(lv * np.pi / 2))
    h = np.where(over, a, b)
    fil = np.where(over, np.sin(du * 14), np.sin(dv * 14)) * .035
    h = h + fil + tile_noise(n, 120, 13) * .02
    save('ballistic', h, .012, .62 + .38 * np.clip(h, 0, 1), .66 - .16 * np.clip(h, 0, 1))


def webbing(n=256):
    """Nylon webbing, 2 cm across, chevron ribs."""
    x, y = coords(n)
    k = 10
    u = x * k
    du = (u % 1) * 2 - 1
    v = y * 14 + np.where(np.floor(u).astype(int) % 2 == 0, du * .5, -du * .5)
    h = yarn(du * .9) * (.7 + .3 * np.cos(v * 2 * np.pi)) + tile_noise(n, 60, 21) * .03
    save('webbing', h, .016, .6 + .4 * np.clip(h, 0, 1), .75 - .1 * np.clip(h, 0, 1))


def leather(n=512):
    """Smooth coated leather, 4 cm square: tiny pebbles and a few hairline cracks."""
    r = np.random.default_rng(31)
    pts = r.random((900, 2))
    x, y = coords(n)
    d1 = np.full((n, n), 9.)
    d2 = np.full((n, n), 9.)
    for p in pts:
        dx = np.abs(x - p[0]); dx = np.minimum(dx, 1 - dx)
        dy = np.abs(y - p[1]); dy = np.minimum(dy, 1 - dy)
        d = np.hypot(dx, dy)
        m = d < d1
        d2 = np.where(m, d1, np.minimum(d2, d))
        d1 = np.where(m, d, d1)
    h = np.clip((d2 - d1) * 60, 0, 1) ** .5 + tile_noise(n, 30, 32) * .10
    save('leather', h, .0022, .9 + .1 * h, .52 + .10 * (1 - h))


knit(); denim(); ballistic(); webbing(); leather()
