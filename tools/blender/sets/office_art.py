# Drawn things of the office: a panel of the open ceiling, a wall somebody thinks on with markers, labels.   uvrun.sh office_art.py OUT
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def ceiling(n=12, px=1152):
    """Sixty centimetres of plastic lattice: twelve by twelve cells, three centimetres deep, with the dark of the void above."""
    y, x = np.mgrid[0:px, 0:px] / px
    u, v = (x * n) % 1, (y * n) % 1
    e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    bar = np.clip((e - 0.085) / 0.02, 0, 1)
    rng = np.random.default_rng(2)
    cell = rng.normal(0, 0.02, (n, n))[(y * n).astype(int), (x * n).astype(int)]
    wall = np.clip((e - 0.085) / 0.30, 0, 1) ** 0.8
    c = 1 - bar * (0.12 + 0.36 * wall + cell)
    edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) * 600
    frame = edge < 11
    c[frame] = 1.03
    c[(edge > 10.4) & (edge < 12.4)] = 0.62
    c[edge < 0.8] = 0.55
    c = c * (1 + 0.03 * gaussian_filter(rng.normal(size=(px, px)), 60) / 0.005 * 0.05)
    rgb = np.clip(c[..., None] * np.array([226, 230, 232]), 0, 255)
    Image.fromarray(rgb.astype("u1")).save(OUT / "ceiling_c.png")
    h = 1 - bar * (0.5 + 0.5 * wall)
    h[frame] = 1
    Image.fromarray((np.clip(gaussian_filter(h, 0.8), 0, 1) * 255).astype("u1")).save(OUT / "ceiling_h.png")


def thoughts(name, w, h, seed, ink=((26, 30, 52), (150, 30, 34), (24, 74, 140), (30, 104, 62)), paper=(226, 227, 224)):
    """What stays on a wall after a long afternoon: boxes, arrows, a curve that goes up, lines nobody else can read."""
    S = 2
    im = Image.new("RGB", (w * S, h * S), paper)
    d = ImageDraw.Draw(im)
    R = random.Random(seed)

    def stroke(p, c, t=5):
        q = [(x * S + R.uniform(-1, 1) * S, y * S + R.uniform(-1, 1) * S) for x, y in p]
        d.line(q, fill=c, width=int(t * S * 0.55), joint="curve")

    def word(x, y, L, s, c):  # a hand that writes fast, seen from too far
        p = []
        k = 0
        t = 0
        while t < L:
            a = s * R.choice((0.35, 0.4, 0.45, 1.0, 0.9, -0.4))
            p += [(x + t, y), (x + t + s * 0.16, y - a), (x + t + s * 0.34, y + R.uniform(-0.05, 0.05) * s)]
            t += s * R.uniform(0.32, 0.46)
            k += 1
        stroke(p, c, 3.2)

    def line(x, y, L, s, c):
        t = x
        while t < x + L:
            l = R.uniform(1.2, 4.2) * s
            word(t, y + R.uniform(-2, 2), min(l, x + L - t), s, c)
            t += l + s * 0.9

    def box(x, y, a, b, c):
        stroke([(x, y), (x + a, y + 2), (x + a - 3, y + b), (x + 1, y + b - 2), (x - 2, y - 3)], c)
        line(x + 12, y + b * 0.62, a - 26, b * 0.30, c)

    def arrow(p, q, c):
        a = math.atan2(q[1] - p[1], q[0] - p[0])
        m = ((p[0] + q[0]) / 2 + R.uniform(-9, 9), (p[1] + q[1]) / 2 + R.uniform(-9, 9))
        stroke([p, m, q], c)
        [stroke([q, (q[0] - 15 * math.cos(a + e), q[1] - 15 * math.sin(a + e))], c) for e in (-0.5, 0.5)]

    # one drawing, as big as whoever made it could reach, so that it reads from the other side of the glass: who asks, what thinks, what it can use, and somebody who checks
    from PIL import ImageFont

    pen = lambda px: ImageFont.truetype("/System/Library/Fonts/MarkerFelt.ttc", int(px * S))
    k = min(w / 1700, h / 1100)
    X = lambda x: x * k
    T = 11 * k

    def say(x, y, t, px, c):
        d.text((X(x) * S, X(y) * S), t, fill=c, font=pen(px * k), anchor="mm")

    def frame(x, y, a, b, t, c, px=70):
        x0, y0, x1, y1 = X(x - a / 2), X(y - b / 2), X(x + a / 2), X(y + b / 2)
        stroke([(x0, y0 + 3), (x1 + 4, y0 - 3), (x1, y1 + 3), (x0 - 3, y1 - 2), (x0 + 2, y0 - 8)], c, T)
        say(x, y, t, px, c)

    def go(p, q, c, bend=0):
        p, q = np.array(p) * k, np.array(q) * k
        n = np.array([p[1] - q[1], q[0] - p[0]])
        n = n / np.linalg.norm(n) * bend * k
        g = [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * ((p + q) / 2 + n) + t * t * q) for t in np.linspace(0, 1, 9)]
        a_ = math.atan2(g[-1][1] - g[-2][1], g[-1][0] - g[-2][0])
        stroke(g, c, T)
        [stroke([g[-1], (g[-1][0] - 36 * k * math.cos(a_ + e), g[-1][1] - 36 * k * math.sin(a_ + e))], c, T) for e in (-0.5, 0.5)]

    def store(x, y, a, b, t, c):
        e = [(X(x + a / 2 * math.cos(u)), X(y - b / 2 + 26 * math.sin(u))) for u in np.linspace(0, 2 * math.pi, 22)]
        stroke(e, c, T)
        stroke(
            [(X(x - a / 2), X(y - b / 2)), (X(x - a / 2), X(y + b / 2))]
            + [(X(x + a / 2 * math.cos(u)), X(y + b / 2 + 26 * math.sin(u))) for u in np.linspace(math.pi, 0, 12)]
            + [(X(x + a / 2), X(y - b / 2))],
            c,
            T,
        )
        say(x, y + 12, t, 62, c)

    black, red, blue, green = ink
    if seed == 4:
        stroke([(X(190 + 46 * math.cos(u)), X(330 + 46 * math.sin(u))) for u in np.linspace(0, 6.5, 20)], black, T)
        stroke([(X(190), X(378)), (X(190), X(500)), (X(140), X(590))], black, T)
        stroke([(X(190), X(500)), (X(240), X(590))], black, T)
        stroke([(X(120), X(440)), (X(260), X(425))], black, T)
        go((300, 440), (540, 440), black)
        frame(760, 440, 400, 210, "agent", black, 104)
        go((770, 325), (650, 200), blue, 40)
        go((790, 200), (840, 322), blue, 40)
        frame(720, 130, 260, 120, "plan", blue)
        go((965, 440), (1230, 440), black)
        frame(1420, 440, 350, 180, "tools", black, 92)
        go((760, 550), (760, 740), black)
        store(760, 860, 300, 190, "memory", black)
        go((1420, 540), (1420, 760), red)
        frame(1420, 850, 330, 160, "check", red, 92)
        go((1250, 860), (900, 560), red, -70)
        say(1150, 640, "again", 58, red)
        stroke([(X(1610), X(830)), (X(1636), X(864)), (X(1690), X(770))], green, T * 1.3)
    else:
        stroke([(X(140), X(120)), (X(140), X(800)), (X(1000), X(806))], black, T)
        stroke([(X(160 + 780 * t), X(770 - 560 * t**2.2 + 26 * math.sin(t * 16) * (1 - t))) for t in np.linspace(0, 1, 34)], red, T * 1.3)
        stroke([(X(160), X(330)), (X(960), X(322))], blue, T * 0.8)
        say(560, 270, "good enough", 66, blue)
        [
            stroke([(X(1130), X(y)), (X(1190), X(y)), (X(1190), X(y + 60)), (X(1130), X(y + 60)), (X(1130), X(y - 4))], black, T)
            for y in (220, 380, 540, 700)
        ]
        [line(X(1240), X(y + 48), X(300), 52 * k, black) for y in (220, 380, 540, 700)]
        [stroke([(X(1136), X(y + 26)), (X(1158), X(y + 52)), (X(1214), X(y - 14))], green, T * 1.2) for y in (220, 380)]
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype("f4")
    smear = gaussian_filter(np.random.default_rng(seed).normal(size=(h, w)), (10, 34))
    a -= np.clip(smear / smear.std(), 0, 2)[..., None] * 2.2
    Image.fromarray(a.clip(0, 255).astype("u1")).save(OUT / name)


def label(name, w, h, a, b):
    im = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(im)
    [d.arc((x - 60, h * 0.3, x + 60, h * 0.9), 180, 360, fill=b, width=9) for x in range(0, w + 60, 90)]
    d.rectangle((0, 0, w, h * 0.10), fill=b)
    d.rectangle((0, h * 0.9, w, h), fill=b)
    d.rectangle((w * 0.62, h * 0.2, w * 0.9, h * 0.8), fill=(214, 214, 210))
    [d.rectangle((w * 0.64 + i * 7, h * 0.25, w * 0.64 + i * 7 + 2 + i % 3, h * 0.75), fill=(20, 20, 24)) for i in range(int(w * 0.24 / 7))]
    im.save(OUT / name)


def tote(px=768):
    """Bottle green canvas, and the back of a cat who has better things to do. One picture for the whole front."""
    S = 3
    w, h = px, int(px * 1.12)
    im = Image.new("L", (w * S, h * S), 0)
    d = ImageDraw.Draw(im)
    u, cx, by = 0.56 * h * S, w * S / 2, h * S * 0.80
    q = lambda P: [(cx + x * u, by - y * u) for x, y in P]
    d.ellipse([*q([(-0.205, 0.92)])[0], *q([(0.205, 0.60)])[0]], fill=255)
    [d.polygon(q([(e * 0.19, 0.79), (e * 0.185, 1.0), (e * 0.05, 0.89)]), fill=255) for e in (-1, 1)]  # head and ears
    body = [
        (math.copysign(r, e), y)
        for e in (-1, 1)
        for y, r in (
            ((0.70, 0.11), (0.60, 0.15), (0.50, 0.20), (0.38, 0.26), (0.25, 0.30), (0.12, 0.315), (0.04, 0.295), (0.0, 0.25))
            if e < 0
            else ((0.0, 0.25), (0.04, 0.295), (0.12, 0.315), (0.25, 0.30), (0.38, 0.26), (0.50, 0.20), (0.60, 0.15), (0.70, 0.11))
        )
    ]
    d.polygon(q(body), fill=255)
    tail = [(0.20 + 0.34 * math.sin(t * 1.9), 0.053 + 0.34 * max(0, t - 0.45) ** 1.5) for t in np.linspace(0, 1.25, 40)]
    [d.ellipse([*q([(x - r, y + r)])[0], *q([(x + r, y - r)])[0]], fill=255) for (x, y), r in zip(tail, np.linspace(0.052, 0.030, 40))]
    a = (
        np.asarray(im.filter(ImageFilter.GaussianBlur(5 * S)).point(lambda v: 255 if v > 127 else 0).resize((w, h), Image.LANCZOS)).astype(
            "f4"
        )
        / 255
    )
    rng = np.random.default_rng(5)
    y, x = np.mgrid[0:h, 0:w]
    weave = (
        0.5
        + 0.25 * np.sin(x * math.pi / 1.5) * np.cos(y * math.pi / 1.5)
        + 0.10 * gaussian_filter(rng.normal(size=(h, w)), (0, 9)) * 3
        + 0.10 * gaussian_filter(rng.normal(size=(h, w)), (9, 0)) * 3
    )
    worn = gaussian_filter(rng.normal(size=(h, w)), 1.2)
    worn = (
        np.clip(1.12 - 0.30 * (worn / worn.std() > 2.0) - 0.25 * (1 - weave), 0, 1) * a
    )  # printed by hand: the ink stays on top of the threads
    rgb = np.array([58, 74, 60])[None, None] * (0.80 + 0.40 * weave[..., None])
    rgb = rgb * (1 - 0.93 * worn[..., None]) + np.array([212, 203, 178]) * 0.93 * worn[..., None] * (0.92 + 0.12 * weave[..., None])
    Image.fromarray(rgb.clip(0, 255).astype("u1")).save(OUT / "tote.png")


def page(name, seed, charts=0.12, table=False):
    """A printed page nobody will read again."""
    R = random.Random(seed)
    im = Image.new("RGB", (840, 1188), (226, 225, 220))
    d = ImageDraw.Draw(im)
    d.rectangle((80, 80, 420, 108), fill=(40, 42, 48))
    y = 160
    while y < 1080:
        if R.random() < charts:
            d.rectangle((80, y, 760, y + 150), outline=(90, 94, 104), width=3)
            [
                d.rectangle((110 + i * 90, y + 140 - h, 160 + i * 90, y + 140), fill=(96, 120, 150))
                for i, h in enumerate(R.choices(range(20, 120), k=7))
            ]
            y += 180
        else:
            d.rectangle((80, y, 80 + R.randint(420, 680), y + 9), fill=(120, 121, 124))
            y += 24 if R.random() < 0.85 else 52
    if table:
        d.rectangle((60, 140, 780, 900), fill=(226, 225, 220))
        [
            (
                d.line((80, 170 + i * 44, 760, 170 + i * 44), fill=(150, 152, 156), width=3 if i in (0, 1) else 1),
                i < 16
                and [
                    d.rectangle(
                        (
                            90 + (k > 0) * (150 + k * 110),
                            186 + i * 44,
                            90 + (k > 0) * (150 + k * 110) + R.randint(40, 170 if k == 0 else 84),
                            196 + i * 44,
                        ),
                        fill=(60, 62, 70) if i == 0 else (126, 127, 130),
                    )
                    for k in range(5)
                ],
            )
            for i in range(17)
        ]
        pen = [(520 + t * 150, 850 + 34 * math.sin(t * 17) * (1 - t) - 20 * t) for t in np.linspace(0, 1, 40)]
        d.line(pen, fill=(28, 40, 120), width=5, joint="curve")
    im.save(OUT / name)


page("page.png", 5, 0.1)
page("page_text.png", 8, 0)
page("page_table.png", 3, 0, True)
ceiling()
thoughts("wall_a.png", 1700, 1100, 4)
thoughts("wall_b.png", 1500, 1000, 11)
label("water.png", 640, 200, (54, 116, 160), (208, 214, 218))
label("green.png", 640, 200, (150, 32, 34), (214, 206, 186))
tote()
