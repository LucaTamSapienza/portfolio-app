# The pages of closer.json, painted on the sheets of the room (pack.mjs does it):   python closer.py <folder with out_room_*.png and closer.json, where they were> <plywood folder>
# What the light and the dirt had written on the old, small pages is kept (blurred: it had only a quarter of a pixel every millimetre) and the grain comes back sharp.
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
D, PLY = map(Path, sys.argv[1:3]); PAGES = {g["name"]: g for g in json.load(open(Path(__file__).with_name("closer.json")))}; WAS = {g["name"]: np.array(g["was"]) for g in json.load(open(D / "closer.json"))}
sheet = {k: np.asarray(Image.open(D / f"out_room_{k}.png").convert("RGB")).astype("f4") / 255 for k in ("colour", "orm", "normal")}; sheet = {k: v.copy() for k, v in sheet.items()}
def was(k, name, w, h, blur):
    """The same thing on its old page, whichever way it lay there, two pixels away from its neighbours."""
    a = sheet[k]; n = a.shape[0]; T = WAS[name]; sw, sh = [max(4, int(round(np.hypot(*T[:, i]) * n))) for i in (0, 1)]; v, u = np.mgrid[:sh, :sw]; u = np.clip((u + .5) / sw, 2.5 / sw, 1 - 2.5 / sw); v = np.clip((v + .5) / sh, 2.5 / sh, 1 - 2.5 / sh); x, y = [(t[0] * u + t[1] * v + t[2]) * n - .5 for t in T]
    c = np.stack([nd.map_coordinates(a[..., i], (y, x), order=1, mode="nearest") for i in range(3)], -1); c = nd.gaussian_filter(c, (blur, blur, 0), mode="nearest"); return np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("u1")).resize((w, h), Image.BICUBIC)).astype("f4") / 255
def lay(k, g, img, pad=24):
    a = sheet[k]; f = a.shape[0] / g["sheet"]; x, y, w, h = [int(round(v * f)) for v in g["page"]]; p = int(pad * f); im = np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("u1")).resize((w, h), Image.LANCZOS)).astype("f4") / 255; a[y - p:y + h + p, x - p:x + w + p] = np.pad(im, ((p, p), (p, p), (0, 0)), mode="edge")
def slope(h, px, k=1.0): gy, gx = np.gradient(h, px); n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
rng = np.random.default_rng(3); soft = lambda h, w, s, seed: (lambda a: (a - a.mean()) / a.std())(nd.gaussian_filter(np.random.default_rng(seed).normal(size=(h, w)), s, mode="wrap"))

# the board: a sheet of plywood that has hung there for thirty years
g = PAGES["tool_board"]; x, y, w, h = g["page"]; px = (g["hi"][0] - g["lo"][0]) / w; tile = int(1.2 / px); T = {k: np.asarray(Image.open(PLY / f"{k}.jpg").convert("RGB").resize((tile, tile), Image.LANCZOS)).astype("f4") / 255 for k in ("c", "n", "r")}
yy, xx = np.mgrid[:h, :w]; cut = {k: v[(yy + 130) % tile, (xx + 90) % tile] for k, v in T.items()}; low = nd.gaussian_filter(cut["c"], (60, 60, 0)); fine = np.clip(cut["c"] / np.maximum(low, .05), .5, 1.6)
c = was("colour", "tool_board", w, h, 2.2) * (1 + (fine - 1) * .95) * (1 + .035 * soft(h, w, (70, 160), 4))[..., None]
drops = np.zeros((h, w), "f4")
for i in range(26): a, b, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(2, 9); drops = np.maximum(drops, np.clip(1.4 - np.hypot(xx - a, (yy - b) * .8) / r, 0, 1) * rng.uniform(.15, .5))
holes = np.zeros((h, w), "f4")
for i in range(9):
    for j in range(4): a, b = (i + .5) * w / 9 + rng.uniform(-22, 22), (j + .5) * h / 4 + rng.uniform(-22, 22); holes = np.maximum(holes, np.clip(2.9 - np.hypot(xx - a, yy - b), 0, 1))
edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) * px; rub = np.clip(1 - edge / .012, 0, 1) * (.5 + .5 * np.clip(soft(h, w, 9, 8), -1, 1))
c = c * (1 - .45 * drops[..., None]) * (1 - .8 * holes[..., None]); c = c * (1 - rub[..., None] * .35)
o = was("orm", "tool_board", w, h, 1.4); o[..., 1] = np.clip(o[..., 1] + (cut["r"][..., 0] - cut["r"][..., 0].mean()) * .8 - .12 * drops, .35, 1); o[..., 0] *= 1 - .5 * holes; o[..., 2] = 0
n = np.stack([cut["n"][..., 0], cut["n"][..., 1], cut["n"][..., 2]], -1)
lay("colour", g, c); lay("orm", g, o); lay("normal", g, n)

# the bag: grey film with a grid of carbon, creased, with the glued edge and the sticker that nobody ever reads
g = PAGES["bag_antistatic"]; x, y, w, h = g["page"]; W, H = [g["hi"][k] - g["lo"][k] for k in g["of"]]; yy, xx = np.mgrid[:h, :w]; u, v = (xx + .5) / w * W, (yy + .5) / h * H; ca, sa = np.cos(.12), np.sin(.12); p, q = (u - W / 2) * ca - (v - H / 2) * sa, (u - W / 2) * sa + (v - H / 2) * ca          # along and across the bag itself
high = np.zeros((h, w), "f4")
for a, b, t, k, wide, long in g["folds"]: du, dv = u - a * W, v - b * H; high += k * np.exp(-((-du * np.sin(t) + dv * np.cos(t)) / wide) ** 2 - ((du * np.cos(t) + dv * np.sin(t)) / long) ** 2)
high *= g["ruffle"]; crease = np.zeros((h, w), "f4")
for i in range(70): a, b, t, l = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0, np.pi), rng.uniform(.015, .07); du, dv = u - a, v - b; bend = .15 * du; crease += rng.choice((-1, 1)) * rng.uniform(.3, 1) * np.exp(-np.abs(-du * np.sin(t) + dv * np.cos(t) + bend * du * 6) / .0011) * np.exp(-((du * np.cos(t) + dv * np.sin(t)) / l) ** 2)
grid = np.maximum(*(np.clip(1.6 - np.abs(((k / .0125) % 1) - .5) * .0125 / .00045, 0, 1) for k in (p + .3 * high, q + .3 * high))); seam = (np.abs(np.abs(p) - .170) < .006) | (np.abs(np.abs(q) - .140) < .005); film = np.array([.33, .325, .37]) * (1 + .10 * soft(h, w, 40, 11))[..., None] + .10 * np.clip(crease, 0, 1)[..., None]
c = film * (1 - .24 * grid[..., None]); c[seam] = c[seam] * .72 + .05; inside = (np.abs(p - .085) < .034) & (np.abs(q - .062) < .022); c[inside] = np.array([.78, .62, .16]); r_ = np.hypot(p - .085 + .020, q - .062); c[inside & (r_ < .011) & (r_ > .0085)] = .06
for k in range(4): c[inside & (np.abs(p - .085 - .011) < .016 - .003 * (k % 2)) & (np.abs(q - .062 + .012 - k * .008) < .0013)] = .08
o = np.zeros((h, w, 3), "f4"); o[..., 0] = np.clip(1 - .35 * np.clip(-crease, 0, 1), 0, 1); o[..., 1] = np.clip(.27 + .05 * soft(h, w, 25, 12) + .12 * np.abs(crease), .16, .7); o[..., 2] = .55; o[inside, 1], o[inside, 2] = .6, 0
lay("colour", g, c); lay("orm", g, o); lay("normal", g, slope(high * 1.0 + crease * .0009, W / w))
for k, v in sheet.items(): Image.fromarray((np.clip(v, 0, 1) * 255 + .5).astype("u1")).save(D / f"out_room_{k}.png", compress_level=1)
