# The pages of closer.json, painted on the sheets of the room (pack.mjs does it):   python closer.py <folder with out_room_*.png and closer.json, where they were> <plywood folder>
# What the light and the dirt had written on the old, small pages is kept (blurred: it had only a quarter of a pixel every millimetre) and the grain comes back sharp.
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

D, PLY = map(Path, sys.argv[1:3])
PAGES = {g["name"]: g for g in json.load(open(Path(__file__).with_name("closer.json")))}
OLD = {g["name"]: g for g in json.load(open(D / "closer.json"))}
WAS = {k: np.array(g["was"]) for k, g in OLD.items() if "was" in g}
sheet = {k: np.asarray(Image.open(D / f"out_room_{k}.png").convert("RGB")).astype("f4") / 255 for k in ("colour", "orm", "normal")}
sheet = {k: v.copy() for k, v in sheet.items()}
TOP = 1012 / 2816  # nobody of the room lives above this line: whatever is there is an older painting of these pages
for v in sheet.values():
    v[: int(v.shape[0] * TOP)] = v[: int(v.shape[0] * TOP), :1].mean((0, 1))


def was(k, name, w, h, blur, T=None):
    """The same thing on its old page, whichever way it lay there, two pixels away from its neighbours."""
    a = sheet[k]
    n = a.shape[0]
    T = WAS[name] if T is None else np.array(T)
    sw, sh = [max(4, int(round(np.hypot(*T[:, i]) * n))) for i in (0, 1)]
    v, u = np.mgrid[:sh, :sw]
    u = np.clip((u + 0.5) / sw, 2.5 / sw, 1 - 2.5 / sw)
    v = np.clip((v + 0.5) / sh, 2.5 / sh, 1 - 2.5 / sh)
    x, y = [(t[0] * u + t[1] * v + t[2]) * n - 0.5 for t in T]
    c = np.stack([nd.map_coordinates(a[..., i], (y, x), order=1, mode="nearest") for i in range(3)], -1)
    c = nd.gaussian_filter(c, (blur, blur, 0), mode="nearest")
    return np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype("u1")).resize((w, h), Image.BICUBIC)).astype("f4") / 255


def lay(k, g, img, pad=24):
    a = sheet[k]
    f = a.shape[0] / g["sheet"]
    x, y, w, h = [int(round(v * f)) for v in g["page"]]
    p = int(pad * f)
    im = np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype("u1")).resize((w, h), Image.LANCZOS)).astype("f4") / 255
    a[y - p : y + h + p, x - p : x + w + p] = np.pad(im, ((p, p), (p, p), (0, 0)), mode="edge")


def slope(h, px, k=1.0):
    gy, gx = np.gradient(h, px)
    n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


rng = np.random.default_rng(3)
soft = lambda h, w, s, seed: (lambda a: (a - a.mean()) / a.std())(
    nd.gaussian_filter(np.random.default_rng(seed).normal(size=(h, w)), s, mode="wrap")
)

# the board: a sheet of plywood that has hung there for thirty years
g = PAGES["tool_board"]
x, y, w, h = g["page"]
px = (g["hi"][0] - g["lo"][0]) / w
tile = int(1.2 / px)
T = {
    k: np.asarray(Image.open(PLY / f"{k}.jpg").convert("RGB").resize((tile, tile), Image.LANCZOS)).astype("f4") / 255
    for k in ("c", "n", "r")
}
yy, xx = np.mgrid[:h, :w]
cut = {k: v[(yy + 130) % tile, (xx + 90) % tile] for k, v in T.items()}
low = nd.gaussian_filter(cut["c"], (60, 60, 0))
fine = np.clip(cut["c"] / np.maximum(low, 0.05), 0.5, 1.6)
c = was("colour", "tool_board", w, h, 2.2) * (1 + (fine - 1) * 0.95) * (1 + 0.035 * soft(h, w, (70, 160), 4))[..., None]
drops = np.zeros((h, w), "f4")
for i in range(26):
    a, b, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(2, 9)
    drops = np.maximum(drops, np.clip(1.4 - np.hypot(xx - a, (yy - b) * 0.8) / r, 0, 1) * rng.uniform(0.15, 0.5))
holes = np.zeros((h, w), "f4")
for i in range(9):
    for j in range(4):
        a, b = (i + 0.5) * w / 9 + rng.uniform(-22, 22), (j + 0.5) * h / 4 + rng.uniform(-22, 22)
        holes = np.maximum(holes, np.clip(2.9 - np.hypot(xx - a, yy - b), 0, 1))
edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) * px
rub = np.clip(1 - edge / 0.012, 0, 1) * (0.5 + 0.5 * np.clip(soft(h, w, 9, 8), -1, 1))
c = c * (1 - 0.45 * drops[..., None]) * (1 - 0.8 * holes[..., None])
c = c * (1 - rub[..., None] * 0.35)
o = was("orm", "tool_board", w, h, 1.4)
o[..., 1] = np.clip(o[..., 1] + (cut["r"][..., 0] - cut["r"][..., 0].mean()) * 0.8 - 0.12 * drops, 0.35, 1)
o[..., 0] *= 1 - 0.5 * holes
o[..., 2] = 0
n = np.stack([cut["n"][..., 0], cut["n"][..., 1], cut["n"][..., 2]], -1)
# what one looks at is on the bench: the wall behind it is a little out of the focus of the eye, board and all
soft_ = lambda a, s: nd.gaussian_filter(a, (s, s, 0), mode="nearest")
n = soft_(n, 1.6)
lay("colour", g, soft_(c, 1.3))
lay("orm", g, soft_(o, 1.3))
lay("normal", g, n)

# the bag: grey film with a grid of carbon, creased, with the glued edge and the sticker that nobody ever reads
g = PAGES["bag_antistatic"]
x, y, w, h = g["page"]
W, H = [g["hi"][k] - g["lo"][k] for k in g["of"]]
yy, xx = np.mgrid[:h, :w]
u, v = (xx + 0.5) / w * W, (yy + 0.5) / h * H
ca, sa = np.cos(0.12), np.sin(0.12)
p, q = (u - W / 2) * ca - (v - H / 2) * sa, (u - W / 2) * sa + (v - H / 2) * ca  # along and across the bag itself
high = np.zeros((h, w), "f4")
for a, b, t, k, wide, long in g["folds"]:
    du, dv = u - a * W, v - b * H
    high += k * np.exp(-(((-du * np.sin(t) + dv * np.cos(t)) / wide) ** 2) - ((du * np.cos(t) + dv * np.sin(t)) / long) ** 2)
high *= g["ruffle"]
crease = np.zeros((h, w), "f4")
for i in range(70):
    a, b, t, l = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0, np.pi), rng.uniform(0.015, 0.07)
    du, dv = u - a, v - b
    bend = 0.15 * du
    crease += (
        rng.choice((-1, 1))
        * rng.uniform(0.3, 1)
        * np.exp(-np.abs(-du * np.sin(t) + dv * np.cos(t) + bend * du * 6) / 0.0011)
        * np.exp(-(((du * np.cos(t) + dv * np.sin(t)) / l) ** 2))
    )
grid = np.maximum(*(np.clip(1.6 - np.abs(((k / 0.0125) % 1) - 0.5) * 0.0125 / 0.00045, 0, 1) for k in (p + 0.3 * high, q + 0.3 * high)))
seam = (np.abs(np.abs(p) - 0.170) < 0.006) | (np.abs(np.abs(q) - 0.140) < 0.005)
film = np.array([0.33, 0.325, 0.37]) * (1 + 0.10 * soft(h, w, 40, 11))[..., None] + 0.10 * np.clip(crease, 0, 1)[..., None]
c = film * (1 - 0.24 * grid[..., None])
c[seam] = c[seam] * 0.72 + 0.05
inside = (np.abs(p - 0.085) < 0.034) & (np.abs(q - 0.062) < 0.022)
c[inside] = np.array([0.78, 0.62, 0.16])
r_ = np.hypot(p - 0.085 + 0.020, q - 0.062)
c[inside & (r_ < 0.011) & (r_ > 0.0085)] = 0.06
for k in range(4):
    c[inside & (np.abs(p - 0.085 - 0.011) < 0.016 - 0.003 * (k % 2)) & (np.abs(q - 0.062 + 0.012 - k * 0.008) < 0.0013)] = 0.08
o = np.zeros((h, w, 3), "f4")
o[..., 0] = np.clip(1 - 0.35 * np.clip(-crease, 0, 1), 0, 1)
o[..., 1] = np.clip(0.27 + 0.05 * soft(h, w, 25, 12) + 0.12 * np.abs(crease), 0.16, 0.7)
o[..., 2] = 0.55
o[inside, 1], o[inside, 2] = 0.6, 0
lay("colour", g, c)
lay("orm", g, o)
lay("normal", g, slope(high * 1.0 + crease * 0.0009, W / w))

# the wall under the board: four squares of plaster a row, each from the place it had, and no seam between one and the other
for name in ("wall_low", "wall_high"):
    g = PAGES[name]
    x, y, w, h = g["page"]
    for k in ("colour", "orm", "normal"):
        a = np.zeros((h, w, 3), "f4")
        for q in OLD[name]["parts"]:
            u0, v0, u1, v1 = q["on"]
            X0, X1, Y0, Y1 = round(u0 * w), round(u1 * w), round(v0 * h), round(v1 * h)
            T = np.array(q["was"])
            T = np.stack([T[:, 0] * (u1 - u0), T[:, 1] * (v1 - v0), T[:, 0] * u0 + T[:, 1] * v0 + T[:, 2]], 1)
            a[Y0:Y1, X0:X1] = was(k, name, X1 - X0, Y1 - Y0, 0.8, T)
        a = soft_(a, 5)
        if k == "colour":
            a = a * (1 + 0.022 * soft(h, w, (9, 14), 21) + 0.016 * soft(h, w, 3, 22))[..., None]
        lay(k, g, np.array([0.5, 0.5, 1.0]) * 0.8 + a * 0.2 if k == "normal" else a)


# the papers: what one has to be able to read from the other side of the bench, and nothing else
def font(px, *names):
    for n in names:
        try:
            return ImageFont.truetype(f"/System/Library/Fonts/Supplemental/{n}.ttf", px)
        except OSError:
            pass
    return ImageFont.load_default(px)


hand, print_ = (lambda s: font(s, "Bradley Hand Bold", "Arial")), (lambda s, b=True: font(s, "Arial Bold" if b else "Arial"))


def paper(name, im):
    g = PAGES[name]
    x, y, w, h = g["page"]
    a = np.asarray(im.convert("RGB")).astype("f4") / 255
    H, W = a.shape[:2]
    yy, xx = np.mgrid[:H, :W]
    a = (
        a
        * (1 + 0.018 * soft(H, W, 90, 31) + 0.008 * soft(H, W, 1.5, 32))[..., None]
        * (1 - 0.10 * np.clip(1 - np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / (W * 0.02), 0, 1))[..., None]
    )
    if g["flat"].get("quarter"):
        a = np.rot90(a, -1)
    lay("colour", g, a)
    o = np.zeros(a.shape, "f4")
    o[..., 0] = 1
    o[..., 1] = 0.82
    lay("orm", g, o)
    lay("normal", g, np.broadcast_to(np.array([0.5, 0.5, 1.0], "f4"), a.shape))


W, H = 1184, 1680
im = Image.new("RGB", (W, H), (206, 204, 195))
d = ImageDraw.Draw(im)
pen = (24, 34, 96)
[d.line((q, 0, q, H), fill=(178, 189, 203), width=3) for q in range(20, W, 80)]
[d.line((0, q, W, q), fill=(178, 189, 203), width=3) for q in range(12, H, 80)]
for i, t in enumerate(("CPU", "motherboard", "RAM", "SSD", "cooler", "power", "graphics")):
    q = 70 + i * 222
    d.text(
        (236 + (i * 37) % 23, q - 14 + (i * 53) % 17), t, font=hand(172 if len(t) > 9 else 190), fill=pen, stroke_width=4, stroke_fill=pen
    )
    d.rectangle((72, q + 30, 182, q + 140), outline=pen, width=11)
    d.line((88, q + 86, 126, q + 128, 222, q - 6), fill=pen, width=15, joint="curve")
paper("list", im)
W, H = 2400, 1680
im = Image.new("RGB", (W, H), (201, 199, 191))
d = ImageDraw.Draw(im)
ink = (38, 39, 43)
for x0, t, L in (
    (110, "Memory", ("1. Open the clips.", "2. Mind the notch.", "3. Press. It clicks.")),
    (1310, "Front panel", ("PWR   power button", "RST   reset button", "LED   lights")),
):
    d.text((x0, 90), t, font=print_(172), fill=ink)
    d.rectangle((x0, 300, x0 + 960, 310), fill=ink)
    for i, l in enumerate(L):
        d.text((x0, 1110 + i * 160), l, font=print_(112), fill=ink)
d.rounded_rectangle((110, 390, 1070, 1010), 20, outline=ink, width=16)
d.rectangle((300, 480, 560, 720), outline=ink, width=16)
[d.rectangle((690 + i * 85, 440, 730 + i * 85, 890), outline=ink, width=14) for i in range(4)]
[d.rectangle((180, 800 + i * 80, 600, 838 + i * 80), outline=ink, width=12) for i in range(2)]
for r_ in range(2):
    for i in range(5):
        d.rectangle((1370 + i * 180, 520 + r_ * 210, 1470 + i * 180, 620 + r_ * 210), outline=ink, width=16, fill=ink if i < 2 else None)
a = np.asarray(im).astype("f4")
fold = np.exp(-(((np.arange(W) - W / 2) / 26) ** 2))
paper("manual", Image.fromarray((a * (1 - 0.13 * fold)[None, :, None]).astype("u1")))

# the two labels of the machine, on the sheet where they already are: three things to read instead of nine too small to be anything
hero = np.asarray(Image.open(D / "out_hero_colour.png").convert("RGB")).astype("f4") / 255
hero = hero.copy()
N = hero.shape[0]


def label(name, w, h, bg, fg, rows, bars):
    k = 16
    im = Image.new("RGB", (int(w * k), int(h * k)), bg)
    d = ImageDraw.Draw(im)
    d.rectangle((k, k, w * k - k, h * k - k), outline=tuple(int(a * 0.6 + b * 0.4) for a, b in zip(bg, fg)), width=k // 2)
    for t, y, s in rows:
        d.text((w * k * 0.07, h * k * y), t, font=print_(int(h * k * s)), fill=fg)
    for y, l in bars:
        d.rectangle((w * k * 0.07, h * k * y, w * k * l, h * k * (y + 0.035)), fill=tuple(int(a * 0.45 + b * 0.55) for a, b in zip(bg, fg)))
    a = np.asarray(im).astype("f4") / 255
    T = WAS[name]
    c = T @ np.array([[0, 1, 0, 1], [0, 0, 1, 1], [1, 1, 1, 1]]) * N
    x0, y0, x1, y1 = int(np.floor(c[0].min())), int(np.floor(c[1].min())), int(np.ceil(c[0].max())), int(np.ceil(c[1].max()))
    S = 6
    v, u = np.mgrid[y0 * S : y1 * S, x0 * S : x1 * S]
    q = np.linalg.solve(T[:, :2], np.stack([((u + 0.5) / S / N).ravel() - T[0, 2], ((v + 0.5) / S / N).ravel() - T[1, 2]]))
    f = lambda i, n: np.clip(q[i] * n - 0.5, 0, n - 1)
    p = np.stack([nd.map_coordinates(a[..., i], (f(1, a.shape[0]), f(0, a.shape[1])), order=1) for i in range(3)], -1).reshape(
        v.shape + (3,)
    )
    hero[y0:y1, x0:x1] = p.reshape(y1 - y0, S, x1 - x0, S, 3).mean((1, 3))
    print(name, "pixels", x1 - x0, y1 - y0)


label(
    "label_power",
    122,
    64,
    (30, 31, 33),
    (205, 205, 200),
    [("550 W", 0.06, 0.40), ("+12 V   45 A", 0.50, 0.20)],
    [(0.78, 0.92), (0.87, 0.70)],
)
label("label_disk", 68, 52, (36, 39, 44), (205, 208, 212), [("SSD", 0.06, 0.44), ("240 GB", 0.52, 0.24)], [(0.84, 0.90)])
Image.fromarray((np.clip(hero, 0, 1) * 255 + 0.5).astype("u1")).save(D / "out_hero_colour.png", compress_level=1)
for k, v in sheet.items():
    Image.fromarray((np.clip(v, 0, 1) * 255 + 0.5).astype("u1")).save(D / f"out_room_{k}.png", compress_level=1)
