# Drawn things of the office: a panel of the open ceiling, a wall somebody thinks on with markers, labels.   uvrun.sh office_art.py OUT
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
def ceiling(n=12, px=1152):
    """Sixty centimetres of plastic lattice: twelve by twelve cells, three centimetres deep, with the dark of the void above."""
    y, x = np.mgrid[0:px, 0:px] / px; u, v = (x * n) % 1, (y * n) % 1; e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); bar = np.clip((e - .085) / .02, 0, 1); rng = np.random.default_rng(2); cell = rng.normal(0, .02, (n, n))[(y * n).astype(int), (x * n).astype(int)]
    wall = np.clip((e - .085) / .30, 0, 1) ** .8; c = 1 - bar * (.12 + .36 * wall + cell); edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) * 600; frame = edge < 11; c[frame] = 1.03; c[(edge > 10.4) & (edge < 12.4)] = .62; c[edge < .8] = .55; c = c * (1 + .03 * gaussian_filter(rng.normal(size=(px, px)), 60) / .005 * .05)
    rgb = np.clip(c[..., None] * np.array([226, 230, 232]), 0, 255); Image.fromarray(rgb.astype("u1")).save(OUT / "ceiling_c.png"); h = 1 - bar * (.5 + .5 * wall); h[frame] = 1; Image.fromarray((np.clip(gaussian_filter(h, .8), 0, 1) * 255).astype("u1")).save(OUT / "ceiling_h.png")
def thoughts(name, w, h, seed, ink=((26, 30, 52), (150, 30, 34), (24, 74, 140), (30, 104, 62)), paper=(226, 227, 224)):
    """What stays on a wall after a long afternoon: boxes, arrows, a curve that goes up, lines nobody else can read."""
    S = 2; im = Image.new("RGB", (w * S, h * S), paper); d = ImageDraw.Draw(im); R = random.Random(seed)
    def stroke(p, c, t=5): q = [(x * S + R.uniform(-1, 1) * S, y * S + R.uniform(-1, 1) * S) for x, y in p]; d.line(q, fill=c, width=int(t * S * .55), joint="curve")
    def word(x, y, L, s, c):      # a hand that writes fast, seen from too far
        p = []; k = 0; t = 0
        while t < L: a = s * R.choice((.35, .4, .45, 1.0, .9, -.4)); p += [(x + t, y), (x + t + s * .16, y - a), (x + t + s * .34, y + R.uniform(-.05, .05) * s)]; t += s * R.uniform(.32, .46); k += 1
        stroke(p, c, 3.2)
    def line(x, y, L, s, c):
        t = x
        while t < x + L: l = R.uniform(1.2, 4.2) * s; word(t, y + R.uniform(-2, 2), min(l, x + L - t), s, c); t += l + s * .9
    def box(x, y, a, b, c): stroke([(x, y), (x + a, y + 2), (x + a - 3, y + b), (x + 1, y + b - 2), (x - 2, y - 3)], c); line(x + 12, y + b * .62, a - 26, b * .30, c)
    def arrow(p, q, c): a = math.atan2(q[1] - p[1], q[0] - p[0]); m = ((p[0] + q[0]) / 2 + R.uniform(-9, 9), (p[1] + q[1]) / 2 + R.uniform(-9, 9)); stroke([p, m, q], c); [stroke([q, (q[0] - 15 * math.cos(a + e), q[1] - 15 * math.sin(a + e))], c) for e in (-.5, .5)]
    for lo, hi in ((.05, .12), (.50, .58)):
        x = 50
        while x < w - 260:
            k = R.choice((0, 0, 1, 2, 3, 0)); y = R.uniform(lo, hi) * h; c = ink[R.choice((0, 0, 0, 1, 2, 3))]
            if k == 0: line(x, y, 170, 24, c); [line(x + 8 + R.uniform(0, 14), y + 44 + i * 36, R.uniform(110, 230), 16, ink[0]) for i in range(R.randint(4, 8))]
            elif k == 1: box(x, y, 130, 58, c); box(x + 60, y + 130, 150, 60, ink[0]); box(x - 10, y + 260, 120, 54, c); arrow((x + 70, y + 62), (x + 120, y + 126), ink[0]); arrow((x + 110, y + 194), (x + 60, y + 256), ink[0])
            elif k == 2: stroke([(x, y), (x, y + 200), (x + 230, y + 202)], ink[0]); stroke([(x + 6 + t * 210, y + 185 - 165 * t ** 2.4 + 9 * math.sin(t * 19)) for t in np.linspace(0, 1, 26)], ink[1], 6); line(x + 20, y + 240, 160, 16, ink[0])
            else: [(stroke([(x, y + i * 46), (x + 20, y + i * 46), (x + 20, y + 20 + i * 46), (x, y + 20 + i * 46), (x, y + i * 46)], ink[0], 4), line(x + 36, y + 17 + i * 46, R.uniform(90, 190), 18, ink[0]), R.random() < .5 and stroke([(x + 2, y + 8 + i * 46), (x + 9, y + 17 + i * 46), (x + 30, y - 8 + i * 46)], ink[3], 5)) for i in range(R.randint(4, 6))]
            x += R.uniform(230, 420)
    im = im.resize((w, h), Image.LANCZOS); a = np.asarray(im).astype("f4"); smear = gaussian_filter(np.random.default_rng(seed).normal(size=(h, w)), (10, 34)); a -= np.clip(smear / smear.std(), 0, 2)[..., None] * 2.2; Image.fromarray(a.clip(0, 255).astype("u1")).save(OUT / name)
def label(name, w, h, a, b):
    im = Image.new("RGB", (w, h), a); d = ImageDraw.Draw(im); [d.arc((x - 60, h * .3, x + 60, h * .9), 180, 360, fill=b, width=9) for x in range(0, w + 60, 90)]; d.rectangle((0, 0, w, h * .10), fill=b); d.rectangle((0, h * .9, w, h), fill=b); d.rectangle((w * .62, h * .2, w * .9, h * .8), fill=(214, 214, 210)); [d.rectangle((w * .64 + i * 7, h * .25, w * .64 + i * 7 + 2 + i % 3, h * .75), fill=(20, 20, 24)) for i in range(int(w * .24 / 7))]; im.save(OUT / name)
def tote(px=768):
    """Bottle green canvas, and the back of a cat who has better things to do. One picture for the whole front."""
    S = 3; w, h = px, int(px * 1.12); im = Image.new("L", (w * S, h * S), 0); d = ImageDraw.Draw(im); u, cx, by = .56 * h * S, w * S / 2, h * S * .80; q = lambda P: [(cx + x * u, by - y * u) for x, y in P]
    d.ellipse([*q([(-.205, .92)])[0], *q([(.205, .60)])[0]], fill=255); [d.polygon(q([(e * .19, .79), (e * .185, 1.0), (e * .05, .89)]), fill=255) for e in (-1, 1)]      # head and ears
    body = [(math.copysign(r, e), y) for e in (-1, 1) for y, r in (((.70, .11), (.60, .15), (.50, .20), (.38, .26), (.25, .30), (.12, .315), (.04, .295), (.0, .25)) if e < 0 else ((.0, .25), (.04, .295), (.12, .315), (.25, .30), (.38, .26), (.50, .20), (.60, .15), (.70, .11)))]; d.polygon(q(body), fill=255)
    tail = [(.20 + .34 * math.sin(t * 1.9), .053 + .34 * max(0, t - .45) ** 1.5) for t in np.linspace(0, 1.25, 40)]; [d.ellipse([*q([(x - r, y + r)])[0], *q([(x + r, y - r)])[0]], fill=255) for (x, y), r in zip(tail, np.linspace(.052, .030, 40))]
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(5 * S)).point(lambda v: 255 if v > 127 else 0).resize((w, h), Image.LANCZOS)).astype("f4") / 255; rng = np.random.default_rng(5); y, x = np.mgrid[0:h, 0:w]
    weave = .5 + .25 * np.sin(x * math.pi / 1.5) * np.cos(y * math.pi / 1.5) + .10 * gaussian_filter(rng.normal(size=(h, w)), (0, 9)) * 3 + .10 * gaussian_filter(rng.normal(size=(h, w)), (9, 0)) * 3; worn = gaussian_filter(rng.normal(size=(h, w)), 1.2); worn = np.clip(1.12 - .30 * (worn / worn.std() > 2.0) - .25 * (1 - weave), 0, 1) * a      # printed by hand: the ink stays on top of the threads
    rgb = np.array([58, 74, 60])[None, None] * (.80 + .40 * weave[..., None]); rgb = rgb * (1 - .93 * worn[..., None]) + np.array([212, 203, 178]) * .93 * worn[..., None] * (.92 + .12 * weave[..., None]); Image.fromarray(rgb.clip(0, 255).astype("u1")).save(OUT / "tote.png")
def page(name, seed, charts=.12, table=False):
    """A printed page nobody will read again."""
    R = random.Random(seed); im = Image.new("RGB", (840, 1188), (226, 225, 220)); d = ImageDraw.Draw(im); d.rectangle((80, 80, 420, 108), fill=(40, 42, 48)); y = 160
    while y < 1080:
        if R.random() < charts: d.rectangle((80, y, 760, y + 150), outline=(90, 94, 104), width=3); [d.rectangle((110 + i * 90, y + 140 - h, 160 + i * 90, y + 140), fill=(96, 120, 150)) for i, h in enumerate(R.choices(range(20, 120), k=7))]; y += 180
        else: d.rectangle((80, y, 80 + R.randint(420, 680), y + 9), fill=(120, 121, 124)); y += 24 if R.random() < .85 else 52
    if table: d.rectangle((60, 140, 780, 900), fill=(226, 225, 220)); [(d.line((80, 170 + i * 44, 760, 170 + i * 44), fill=(150, 152, 156), width=3 if i in (0, 1) else 1), i < 16 and [d.rectangle((90 + (k > 0) * (150 + k * 110), 186 + i * 44, 90 + (k > 0) * (150 + k * 110) + R.randint(40, 170 if k == 0 else 84), 196 + i * 44), fill=(60, 62, 70) if i == 0 else (126, 127, 130)) for k in range(5)]) for i in range(17)]; pen = [(520 + t * 150, 850 + 34 * math.sin(t * 17) * (1 - t) - 20 * t) for t in np.linspace(0, 1, 40)]; d.line(pen, fill=(28, 40, 120), width=5, joint="curve")
    im.save(OUT / name)
page("page.png", 5, .1); page("page_text.png", 8, 0); page("page_table.png", 3, 0, True); ceiling(); thoughts("wall_a.png", 1700, 1100, 4); thoughts("wall_b.png", 1500, 1000, 11); label("water.png", 640, 200, (54, 116, 160), (208, 214, 218)); label("green.png", 640, 200, (150, 32, 34), (214, 206, 186)); tote()
