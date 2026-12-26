"""Small pictures made here, for whatever the city glues, writes and sprays on things. Nothing can be read, nothing belongs to anybody."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def words(d, box, rng, ink, heavy=1.0):
    """Lines of marks that look like print from a metre away."""
    x0, y0, x1, y1 = box
    h = y1 - y0
    x = x0
    while x < x1 - h * 0.4:
        for _ in range(int(rng.integers(2, 8))):
            w = h * rng.uniform(0.32, 0.62)
            k = max(1, int(h * 0.16 * heavy))
            if x + w > x1:
                break
            for _ in range(int(rng.integers(2, 4))):
                q = rng.integers(0, 5)
                m = y0 + h * rng.choice([0, 0.5, 1])
                if q < 2:
                    d.line([(x + w * (0.1 if q else 0.8), y0), (x + w * (0.1 if q else 0.8), y1)], fill=ink, width=k)
                elif q == 2:
                    d.line([(x, m), (x + w * 0.8, m)], fill=ink, width=k)
                elif q == 3:
                    d.arc([x, y0, x + w * 0.85, y1], rng.uniform(0, 180), rng.uniform(200, 360), fill=ink, width=k)
                else:
                    d.line([(x, y1), (x + w * 0.8, y0)], fill=ink, width=k)
            x += w * 1.12
        x += h * 0.5


def leaflet(i, n=512):
    """Removals, rooms for students, a lost cat, a concert: six kinds. Colour in 0..1, the paper fills the square."""
    rng = np.random.default_rng(40 + i)
    ink = [(28, 44, 120), (20, 20, 22), (150, 24, 26), (24, 24, 26), (30, 70, 60), (20, 20, 22)][i]
    paper = [(236, 236, 230), (232, 226, 206), (238, 238, 234), (226, 200, 60), (228, 228, 224), (214, 120, 60)][i]
    im = Image.new("RGB", (n, n), paper)
    d = ImageDraw.Draw(im)
    m = n * 0.07
    if i in (0, 2, 5):
        d.rectangle([m, m, n - m, n * 0.36], fill=ink)
        words(d, (m * 1.5, n * 0.13, n - m * 1.5, n * 0.29), rng, paper, 1.5)
        y = n * 0.43
    elif i == 1:
        words(d, (m, m, n - m, n * 0.18), rng, ink, 1.4)
        d.rectangle([n * 0.2, n * 0.24, n * 0.8, n * 0.66], fill=(120, 112, 100))
        d.ellipse([n * 0.36, n * 0.30, n * 0.64, n * 0.62], fill=(70, 62, 54))
        d.polygon([(n * 0.38, n * 0.38), (n * 0.40, n * 0.26), (n * 0.48, n * 0.32)], fill=(70, 62, 54))
        d.polygon([(n * 0.62, n * 0.38), (n * 0.60, n * 0.26), (n * 0.52, n * 0.32)], fill=(70, 62, 54))
        y = n * 0.72
    else:
        words(d, (m, m, n - m, n * 0.22), rng, ink, 1.6)
        words(d, (m, n * 0.27, n * 0.8, n * 0.38), rng, ink, 1.3)
        y = n * 0.47
    while y < n * 0.88:
        h = n * rng.choice([0.045, 0.055, 0.09])
        words(d, (m, y, n - m * rng.uniform(1, 4), y + h), rng, ink, 1 + (h > n * 0.08) * 0.5)
        y += h * 1.65
    return np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), "f4") / 255


GLYPHS = [
    [(0.9, 0.15), (0.35, 0.03), (0.1, 0.28), (0.75, 0.58), (0.65, 0.95), (0.05, 0.88)],
    [(0.6, 0.05), (0.15, 0.25), (0.1, 0.75), (0.5, 1), (0.9, 0.7), (0.85, 0.25), (0.45, 0.02)],
    [(0.1, 1), (0.14, 0.0), (0.75, 0.08), (0.62, 0.46), (0.2, 0.5), (0.95, 1.08)],
    [(0.1, 0.0), (0.12, 1), (0.16, 0.55), (0.9, -0.02), (0.34, 0.5), (1, 1.05)],
    [(0.9, 0.1), (0.22, 0.04), (0.34, 0.45), (0.7, 0.48), (0.2, 0.53), (0.12, 0.95), (0.95, 0.86)],
    [(0, 0.1), (0.9, 0.04), (0.1, 0.95), (1, 0.9)],
    [(0, 1), (0.48, -0.12), (0.95, 1.05), (0.72, 0.62), (0.12, 0.64)],
    [(0.05, 0.1), (0.35, 0.98), (0.6, 0.3), (0.8, 0.95), (1.05, -0.05)],
]


def scrawl(seed, n=512, width=0.030, letters=5):
    """A tag nobody can read, not even who wrote it: capitals that lean on each other, drawn in one breath. White on black, 0..1."""
    rng = np.random.default_rng(seed)
    im = Image.new("L", (n * 2, n))
    d = ImageDraw.Draw(im)
    w = n * 1.5 / letters
    x = n * 0.22
    slant = rng.uniform(-0.05, 0.30)
    lines = []
    for k in range(letters):
        g = np.array(GLYPHS[int(rng.integers(0, len(GLYPHS)))]) + rng.normal(0, 0.06, (1, 2))
        big = rng.uniform(0.52, 0.70) * (1.25 if k == 0 else 1)
        y = g[:, 1] * n * big + n * (0.80 - big) + rng.normal(0, n * 0.02)
        lines.append(np.stack([x + g[:, 0] * w * 1.12 - (y - n * 0.5) * slant, y], 1))
        x += w * rng.uniform(0.80, 0.98)
    if rng.random() < 0.7:
        lines.append(np.array([(n * 0.25, n * 0.93), (n * 0.9, n * 0.88), (n * 1.7, n * 0.90), (n * 1.5, n * 0.955), (n * 1.1, n * 0.97)]))
    for P in lines:
        t = np.linspace(0, len(P) - 1.001, len(P) * 40)
        i = t.astype(int)
        f = (t - i)[:, None]
        g = lambda k: P[np.clip(i + k, 0, len(P) - 1)]
        C = 0.5 * (
            (2 * g(0)) + (g(1) - g(-1)) * f + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * f**2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * f**3
        )
        r = n * width * (0.8 + 0.3 * np.sin(t * 1.7 + seed)) * np.minimum(1, 0.55 + 3 * (1 - t / t[-1]))
        for (a, b), q in zip(C, r):
            d.ellipse([a - q, b - q, a + q, b + q], fill=255)
        if rng.random() < 0.35:
            a, b = C[int(rng.integers(20, len(C)))]
            d.line([(a, b), (a, min(n * 0.99, b + n * rng.uniform(0.1, 0.3)))], fill=235, width=int(n * width * 0.6))  # it ran
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)), "f4") / 255


def sticker(seed, n=256):
    """Round or square stickers: bands, dots, a face, a star. Returns colour and shape."""
    rng = np.random.default_rng(seed)
    pal = [(200, 40, 34), (24, 24, 26), (238, 236, 228), (30, 80, 150), (236, 190, 40), (40, 120, 80), (230, 110, 150)]
    a, b, c = (pal[i] for i in rng.permutation(7)[:3])
    im = Image.new("RGB", (n, n), a)
    d = ImageDraw.Draw(im)
    m = Image.new("L", (n, n))
    e = ImageDraw.Draw(m)
    kind = int(rng.integers(0, 5))
    e.ellipse([4, 4, n - 4, n - 4], fill=255) if kind in (1, 3) else e.rounded_rectangle([4, 4, n - 4, n - 4], 18, fill=255)
    if kind == 0:
        d.rectangle([0, n * 0.3, n, n * 0.7], fill=b)
        words(d, (n * 0.1, n * 0.38, n * 0.9, n * 0.62), rng, c, 1.6)
    elif kind == 1:
        d.ellipse([n * 0.12, n * 0.12, n * 0.88, n * 0.88], fill=b)
        d.ellipse([n * 0.3, n * 0.34, n * 0.42, n * 0.5], fill=c)
        d.ellipse([n * 0.58, n * 0.34, n * 0.7, n * 0.5], fill=c)
        d.arc([n * 0.28, n * 0.4, n * 0.72, n * 0.74], 10, 170, fill=c, width=9)
    elif kind == 2:
        [
            d.polygon([(n * k / 5, 0), (n * (k + 0.5) / 5, 0), (n * (k + 0.5) / 5 - n * 0.3, n), (n * k / 5 - n * 0.3, n)], fill=b)
            for k in range(8)
        ]
        d.rectangle([n * 0.15, n * 0.35, n * 0.85, n * 0.65], fill=c)
    elif kind == 3:
        q = [
            (n / 2 + n * r * np.sin(t), n / 2 - n * r * np.cos(t))
            for k in range(5)
            for r, t in ((0.36, k * 1.2566), (0.15, k * 1.2566 + 0.628))
        ]
        d.polygon(q, fill=b)
    else:
        words(d, (n * 0.08, n * 0.14, n * 0.92, n * 0.44), rng, b, 1.8)
        words(d, (n * 0.08, n * 0.56, n * 0.92, n * 0.84), rng, c, 1.8)
    return np.asarray(im, "f4") / 255, np.asarray(m, "f4") / 255
