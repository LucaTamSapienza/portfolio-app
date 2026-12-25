# Pictures made here: the leaf sheet (single CC0 leaves gathered into twigs), the wide noise that dirties everything,
# and the skies with the sun taken out (the sun is a lamp, in the bake and in the game).
#   uvrun.sh tools/blender/street/sheets.py leaves|macro|sky:<place> ...
import json, subprocess, sys, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label, find_objects, map_coordinates

ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT / ".lavoro/assets/tex"; TMP = ROOT / ".lavoro/tmp/strade/tex"; LEAF = ROOT / ".lavoro/scarichi/strade-foglie"; SKY = ROOT / ".lavoro/scarichi/strade-cieli"
for d in (OUT, TMP, SKY): d.mkdir(parents=True, exist_ok=True)
def basis(*a): subprocess.run(["nice", "basisu", *map(str, a)], check=True, stdout=subprocess.DEVNULL)

def singles(name):
    d = LEAF / name; c = np.asarray(Image.open(next(d.glob("*_Color.jpg"))).convert("RGB")); a = np.asarray(Image.open(next(d.glob("*_Opacity.jpg"))).convert("L")); lab, _ = label(gaussian_filter(a.astype(float), 1) > 90); out = []
    for s in find_objects(lab):
        if (s[0].stop - s[0].start) * (s[1].stop - s[1].start) > 1500: out.append(Image.fromarray(np.dstack([c[s], a[s]])))
    return out
def leaves():
    rng = np.random.default_rng(4); S = 512; src = {k: singles(v) for k, v in {"ivy": "LeafSet029", "vine": "LeafSet017", "oval": "LeafSet009", "maple": "LeafSet010", "blade": "Foliage001", "thin": "Foliage007", "seed": "Foliage003", "ear": "Foliage002"}.items()}
    def recolor(im, hue, sat, val):
        a = np.asarray(im).astype(float); l = a[..., :3].mean(2); l = l / max(1, np.percentile(l[a[..., 3] > 128], 60)) if (a[..., 3] > 128).any() else l; c = np.array(hue, float) * np.clip(l, .35, 1.7)[..., None] ** .8 * val; g = c.mean(2, keepdims=True); c = g + (c - g) * sat; return Image.fromarray(np.dstack([np.clip(c, 0, 255), a[..., 3:]]).astype("u1"))
    def put(cell, im, x, y, size, ang):
        k = size / max(im.size); q = im.resize((max(2, int(im.width * k)), max(2, int(im.height * k))), Image.LANCZOS).rotate(ang, expand=True, resample=Image.BICUBIC); cell.alpha_composite(q, (int(np.clip(x - q.width / 2, 0, S - q.width)), int(np.clip(y - q.height / 2, 0, S - q.height))))
    def cluster(kinds, hues, n, size, r=.40):
        cell = Image.new("RGBA", (S, S))
        for i in range(n):
            t = i / n; a = rng.uniform(0, 2 * np.pi); d = np.sqrt(rng.random()) * r * S * (1 - .25 * t); im = src[kinds[rng.integers(len(kinds))]]; im = im[rng.integers(len(im))]; h = hues[rng.integers(len(hues))]; put(cell, recolor(im, h, rng.uniform(.8, 1.1), .42 + .6 * t + rng.normal(0, .06)), S / 2 + np.cos(a) * d, S / 2 + np.sin(a) * d, size * S * rng.uniform(.7, 1.25), rng.uniform(0, 360))
        return cell
    def blades(kinds, hues, n, h):
        cell = Image.new("RGBA", (S, S))
        for i in range(n):
            im = src[kinds[rng.integers(len(kinds))]]; im = im[rng.integers(len(im))]; im = im.rotate(90, expand=True) if im.width > im.height else im; hh = h * S * rng.uniform(.55, 1.05); lean = rng.normal(0, 16); q = recolor(im, hues[rng.integers(len(hues))], 1, .5 + .55 * i / n); k = hh / q.height; q = q.resize((max(3, int(q.width * k * .8)), int(hh)), Image.LANCZOS).rotate(lean, expand=True, resample=Image.BICUBIC); x = S / 2 + rng.normal(0, S * .07) - np.sin(np.radians(lean)) * hh / 2 - q.width / 2; cell.alpha_composite(q, (int(np.clip(x, 0, max(0, S - q.width))), max(0, S - q.height)))
        return cell
    def meadow(hues, n, tall, ears):
        """Grass as it grows: a hundred thin blades from a wide foot, each bending its own way, some with an ear."""
        Z = 2; im = Image.new("RGBA", (S * Z, S * Z)); d = ImageDraw.Draw(im)
        for i in range(n):
            x0 = S * Z * (.5 + np.clip(rng.normal(0, .19), -.4, .4)); h = tall * S * Z * rng.uniform(.45, 1.0) * (1 - .5 * abs(x0 / S / Z - .5)); lean = rng.normal(0, .22) + (x0 / S / Z - .5) * .5; bend = rng.normal(0, .25); w = rng.uniform(5, 9.5); c = np.array(hues[rng.integers(len(hues))]) * (.45 + .6 * i / n) * rng.uniform(.85, 1.15); t = np.linspace(0, 1, 16); X = x0 + h * (lean * t + bend * t * t); Y = S * Z - h * t; W = w * (1 - t) ** .7 + 1.2; L = [(a - b / 2, y) for a, b, y in zip(X, W, Y)] + [(a + b / 2, y) for a, b, y in zip(X[::-1], W[::-1], Y[::-1])]; d.polygon(L, fill=(*np.clip(c, 0, 255).astype(int), 255))
            if rng.random() < ears:
                for q in np.linspace(.80, 1, 9): k = int(q * 15); r = 7.5 * np.sin((q - .76) / .28 * np.pi) + 2.5; e = np.clip(c * 1.18, 0, 255).astype(int); d.ellipse([X[k] - r * .8, Y[k] - r * 1.7, X[k] + r * .8, Y[k] + r * 1.7], fill=(*e, 255))
        return im.resize((S, S), Image.LANCZOS)
    from PIL import ImageDraw
    G = [(74, 96, 40), (92, 110, 48), (60, 84, 38), (104, 112, 56)]
    cells = [cluster(["oval"], G, 90, .15), cluster(["ivy", "vine"], [(56, 82, 36), (70, 94, 42), (88, 100, 48)], 60, .21), cluster(["oval", "vine"], [(88, 104, 58), (110, 118, 66), (76, 96, 50)], 46, .2), blades(["seed", "thin", "blade"], [(98, 112, 54), (120, 120, 62)], 30, .85), meadow([(92, 108, 50), (128, 124, 66), (80, 100, 44), (150, 138, 84)], 120, .88, .08), meadow([(172, 148, 94), (152, 130, 80), (190, 168, 114), (134, 126, 74)], 120, .95, .30), cluster(["oval"], G + [(170, 48, 78), (190, 66, 96), (176, 52, 84)], 70, .13), cluster(["maple", "oval"], [(150, 104, 56), (128, 84, 44), (168, 130, 70)], 9, .26, .42)]
    sheet = Image.new("RGBA", (4 * S, 2 * S)); [sheet.paste(c, ((i % 4) * S, (i // 4) * S)) for i, c in enumerate(cells)]
    # colour bleeds past the edges, so distant leaves do not go black
    a = np.asarray(sheet).astype(float); w = a[..., 3:] / 255; blur, k = a[..., :3] * w, w
    for s in (2, 6, 18, 40): b, q = (gaussian_filter(v, (s, s, 0)) for v in (a[..., :3] * w, w)); blur = np.where(k > .02, blur, b); k = np.where(k > .02, k, q)
    a[..., :3] = np.where(w > .5, a[..., :3], blur / np.maximum(k, 1e-3)); Image.fromarray(np.clip(a, 0, 255).astype("u1")).save(TMP / "leaves.png")
    basis("-file", TMP / "leaves.png", "-etc1s", "-q", 235, "-comp_level", 1, "-mipmap", "-ktx2", "-output_file", OUT / "leaves.ktx2")

def macro(n=1024):
    """R wide blotches, G water running down, B stains with an edge, A fine cracks. All tile."""
    rng = np.random.default_rng(11); F = np.fft.fftfreq(n)[:, None] * n, np.fft.fftfreq(n)[None] * n
    def noise(p, lo, hi, sx=1.0, sy=1.0):
        r = np.hypot(F[1] * sx, F[0] * sy); s = np.where((r >= lo) & (r <= hi), np.maximum(r, 1e-6) ** -p, 0); x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * s).real; return x / x.std()
    u = lambda x, k=.18: np.clip(.5 + x * k, 0, 1); R = u(noise(1.5, 1, 200)); G = np.clip(.45 + noise(1.0, 3, 400, 1, 14) * .2 + noise(1.3, 1, 30) * .1, 0, 1); b = noise(1.7, 2, 260); B = np.clip((b + .25) * 1.4 + .5, 0, 1)
    pts = rng.random((420, 2)) * n; from_ = np.concatenate([pts + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)]); from scipy.spatial import cKDTree
    y, x = np.mgrid[:n, :n]; q = np.stack([y + noise(1.6, 2, 120) * 9, x + noise(1.6, 2, 120) * 9], -1).reshape(-1, 2); d, _ = cKDTree(from_).query(q, k=2); A = np.clip(1 - (d[:, 1] - d[:, 0]).reshape(n, n) / 2.2, 0, 1) * np.clip(noise(1.6, 1, 14) * .8, 0, 1)
    Image.fromarray((np.dstack([R, G, B, A]) * 255 + .5).astype("u1")).save(TMP / "macro.png"); basis("-file", TMP / "macro.png", "-resample", 512, 512, "-uastc", "-uastc_level", 1, "-uastc_rdo_l", 2, "-linear", "-mipmap", "-ktx2", "-output_file", OUT / "macro.ktx2")

def decals():
    """Things lying on the street or written on it, all drawn here. 4 x 4 cells: round cover, square cover, grate, small cover,
    fallen leaves, scraps, two words, four tags, two posters, eight shop boards. Colour + alpha, and a normal from the same heights."""
    from PIL import ImageDraw, ImageFont
    S = 512; rng = np.random.default_rng(21); y, x = (np.mgrid[:S, :S] + .5) / S * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); H, C, A = np.zeros((4 * S, 4 * S)), np.zeros((4 * S, 4 * S, 3)), np.zeros((4 * S, 4 * S))
    def noise(p, hi=200): f = np.hypot(np.fft.fftfreq(S)[:, None], np.fft.fftfreq(S)[None]) * S; q = np.fft.ifft2(np.fft.fft2(rng.normal(size=(S, S))) * np.where((f > 0) & (f < hi), np.maximum(f, 1) ** -p, 0)).real; return q / q.std()
    def ring_text(t, rad, size, turn=0):
        im = Image.new("L", (S, S)); f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", size); n = len(t)
        for i, ch in enumerate(t): b = turn + (i - (n - 1) / 2) * size * .8 / (rad * S / 2); g = Image.new("L", (size * 2, size * 2)); ImageDraw.Draw(g).text((size, size), ch, 255, font=f, anchor="mm"); g = g.rotate(-np.degrees(b), resample=Image.BICUBIC); im.paste(255, (int(S / 2 + np.sin(b) * rad * S / 2 - size), int(S / 2 - np.cos(b) * rad * S / 2 - size)), g)
        return np.asarray(im) / 255.
    def iron(i, h, alpha):
        """Cast iron: dark in the recesses, polished on top, rust where tyres do not pass."""
        n, m = noise(1.4), noise(.6); rust = np.clip(.45 + n * .28 - h * .35, 0, 1)[..., None]; c = np.array([.115, .108, .10]) * (.55 + .8 * h[..., None]) * (1 + .12 * m[..., None]); c = c * (1 - rust * .6) + np.array([.17, .085, .045]) * rust * .6 * (.5 + .6 * h[..., None]); dust = np.clip((.35 - h) * 1.4 + n * .1, 0, .7)[..., None]; put(i, c * (1 - dust) + np.array([.15, .135, .11]) * dust, alpha, h * 5 + m * .12)
    def put(i, c, al, h): s = np.s_[(i // 4) * S:(i // 4 + 1) * S, (i % 4) * S:(i % 4 + 1) * S]; C[s], A[s], H[s] = np.clip(c, 0, 1), np.clip(al, 0, 1), h
    st = lambda v, e=.012: np.clip(v / e + .5, 0, 1); edge = noise(1.5) * .012
    # round sewer cover: frame, gap, studs in rings and the words
    lid = st(.80 - r); frame = st(.93 - r) * st(r - .825); studs = st(.35 - np.hypot((r / .085) % 1 - .5, ((a / (2 * np.pi) * np.round(r / .085) * 6) % 1 - .5) * 1.1), .08) * st(.46 - r); word = np.maximum(ring_text("FOGNATURA", .62, 52), ring_text("ROMA", .62, 52, np.pi)); rings = st(.012 - abs(r - .50)) + st(.012 - abs(r - .765)); hole = st(.045 - np.hypot(abs(x) - .30, y)); h = np.clip(lid * .45 + frame * .7 + studs * .5 + word * .5 + rings * .5, 0, 1) * (1 - hole); iron(0, h, st(.955 - r + edge))
    # square cover with a raised grid
    q = np.maximum(abs(x), abs(y)); g = st(.30 - abs(((x + y) * 6) % 1 - .5), .1) * st(.30 - abs(((x - y) * 6) % 1 - .5), .1); lab = np.zeros((S, S)); im = Image.new("L", (S, S)); ImageDraw.Draw(im).text((S / 2, S / 2), "ACQUA", 255, font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 60), anchor="mm"); lab = np.asarray(im) / 255.; plate = st(.42 - abs(x)) * st(.13 - abs(y)); h = np.clip(st(.78 - q) * (.4 + .45 * g * (1 - plate) + .5 * lab) + st(.93 - q) * st(q - .805) * .75, 0, 1); iron(1, h, st(.955 - q + edge))
    # drain by the kerb, bars across, black below
    bars = st(.20 - abs((y * 5.5) % 1 - .5), .06) * st(.80 - abs(x)); mid = st(.05 - abs(x)); h = np.clip(st(.94 - q) * st(q - .80) * .8 + st(.80 - q) * np.maximum(bars, mid) * .75, 0, 1); iron(2, h, st(.96 - q + edge)); s = np.s_[:S, 2 * S:3 * S]; C[s] *= np.where((q < .80) & (h < .3), .08, 1)[..., None]
    h = np.clip(st(.72 - r) * (.5 + .4 * st(.03 - abs(r - .45)) + .4 * st(.3 - abs((a * 8 / np.pi) % 1 - .5), .1) * st(r - .5) * st(.66 - r)) + st(.93 - r) * st(r - .75) * .7, 0, 1); iron(3, h, st(.95 - r + edge))
    # leaves the wind gathers along the kerb
    cell = Image.new("RGBA", (S, S)); L = [recolour_dry(im, rng) for n in ("LeafSet010", "LeafSet009") for im in singles(n)]
    for _ in range(46): im = L[rng.integers(len(L))]; k = S * rng.uniform(.05, .10) / max(im.size); q2 = im.resize((max(3, int(im.width * k)), max(3, int(im.height * k))), Image.LANCZOS).rotate(rng.uniform(0, 360), expand=True); cell.alpha_composite(q2, (int(np.clip(rng.normal(.5, .2), .02, .86) * S), int(np.clip(rng.normal(.5, .16), .02, .86) * S)))
    b = np.asarray(cell) / 255.; put(4, b[..., :3] ** 2.2, b[..., 3], b[..., 3] * 1.5)
    # crumbs of plaster, gravel and paper
    im = Image.new("RGBA", (S, S)); d = ImageDraw.Draw(im)
    for _ in range(170): px, py, w = *(np.clip(rng.normal(.5, .2, 2), .03, .95) * S), rng.uniform(1.5, 6); g = int(rng.uniform(95, 190)); t = rng.uniform(0, 6.28); d.polygon([(px + np.cos(t + k * 1.3) * w * rng.uniform(.6, 1.1), py + np.sin(t + k * 1.3) * w * rng.uniform(.6, 1.1)) for k in range(5)], fill=(g, int(g * .95), int(g * .86), 255))
    b = np.asarray(im) / 255.; put(5, b[..., :3] ** 2.2, b[..., 3], gaussian_filter(b[..., 3], 1.2) * 3)
    # words sprayed in one go: letters as a few strokes, a slant, a wrist that speeds up, paint that runs where it slowed down
    G = {"D": [[(0, 0), (0, 1)], [(0, .02), (.55, .15), (.7, .5), (.5, .9), (-.05, 1)]], "A": [[(0, 1), (.33, 0), (.68, 1.02)], [(.1, .62), (.62, .58)]], "J": [[(.1, .02), (.75, 0)], [(.48, 0), (.5, .75), (.3, 1), (.02, .85)]], "E": [[(.62, .02), (.05, .05), (.04, .5), (.02, .98), (.66, .96)], [(.05, .5), (.5, .47)]], "M": [[(0, 1), (.1, 0), (.4, .6), (.72, 0), (.84, 1)]], "R": [[(0, 1), (.03, 0)], [(.02, .03), (.6, .12), (.55, .45), (.05, .52), (.66, 1.02)]], " ": []}
    from scipy.interpolate import CubicSpline
    for i, word, col in ((6, "DAJE", (.02, .03, .09)), (7, "A MARE", (.10, .012, .012))):
        im = Image.new("L", (S * 2, S * 2)); d = ImageDraw.Draw(im); wd = .84 / (len(word) * .95); hh = min(.5, wd * 1.7); px0 = .08
        for ch in word:
            up = rng.normal(0, .03); k = rng.uniform(.92, 1.15)
            for st_ in G[ch]:
                q = np.array(st_, float) + rng.normal(0, .035, (len(st_), 2)); X = px0 + q[:, 0] * wd * k + (1 - q[:, 1]) * .05; Y = .5 + up + (q[:, 1] - .5) * hh * k; seg = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]); t = np.linspace(0, seg[-1], max(60, int(seg[-1] * 1400))); fx, fy = CubicSpline(seg, X, bc_type="natural"), CubicSpline(seg, Y, bc_type="natural")
                for u in t: r_ = S * 2 * (.0115 + .004 * np.sin(u * 23 + up * 99)); d.ellipse([fx(u) * 2 * S - r_, fy(u) * 2 * S - r_, fx(u) * 2 * S + r_, fy(u) * 2 * S + r_], fill=255)
                if rng.random() < .45: x_, y_ = float(fx(seg[-1])) * 2 * S, float(fy(seg[-1])) * 2 * S; d.line([x_, y_, x_, y_ + rng.uniform(.03, .13) * 2 * S], fill=240, width=6)
            px0 += wd * (.55 if ch == " " else .98)
        b = np.asarray(im.resize((S, S), Image.LANCZOS)) / 255.; mist = gaussian_filter(b, 7); b = np.clip(b * (.86 + .1 * noise(.8)) + mist * .5 * (rng.random((S, S)) < .28), 0, 1); put(i, np.ones((S, S, 3)) * np.array(col), b * .9, b * 0)
    # signatures: one wrist, three seconds, no legible name
    for i, col in ((8, (.012, .012, .014)), (9, (.02, .05, .22)), (10, (.33, .34, .36)), (11, (.25, .02, .03))):
        im = Image.new("L", (S * 2, S * 2)); d = ImageDraw.Draw(im); x0 = .1
        for s_ in range(rng.integers(2, 4)):
            m = rng.integers(7, 12); X = x0 + np.cumsum(np.abs(rng.normal(.055, .04, m)) * np.where(rng.random(m) < .25, -1, 1)); Y = .5 + np.where(np.arange(m) % 2, 1, -1) * rng.uniform(.06, .27, m); X = (X - X.min()) / max(np.ptp(X), .1) * rng.uniform(.35, .72) + .1 + .08 * s_; t = np.linspace(0, m - 1, 900); fx, fy = CubicSpline(np.arange(m), X), CubicSpline(np.arange(m), Y)
            for u in t: r_ = S * 2 * (.0085 + .003 * np.sin(u * 3)); a_, b_ = float(fx(u)) * 2 * S, float(fy(u)) * 2 * S; d.ellipse([a_ - r_, b_ - r_, a_ + r_, b_ + r_], fill=255)
            if rng.random() < .7: e = float(fx(m - 1)) * 2 * S, float(fy(m - 1)) * 2 * S; d.line([*e, e[0], e[1] + rng.uniform(.05, .2) * S], fill=230, width=6)
        d.line([.12 * 2 * S, .83 * 2 * S, .85 * 2 * S, .78 * 2 * S], fill=235, width=16); b = np.asarray(im.resize((S, S), Image.LANCZOS)) / 255.; put(i, np.ones((S, S, 3)) * np.array(col), b * .93, b * 0)
    # paper glued on paper: the top sheet torn, the older one showing
    F = lambda z: ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Black.ttf", z)
    for i, rows, bg, ink in ((12, ["FESTA", "IN CORTILE", "SABATO", "PORTA UNA SEDIA"], (222, 190, 60), (30, 26, 22)), (13, ["AFFITTASI", "STANZA", "LUMINOSA", "NO PERDITEMPO"], (226, 222, 210), (28, 30, 40))):
        im = Image.new("RGB", (S, S), bg); d = ImageDraw.Draw(im); y_ = 40
        for t_ in rows:
            z = 20
            while d.textlength(t_, F(z + 2)) < S * .84 and z < 118: z += 2
            d.text((S / 2, y_), t_, ink, font=F(z), anchor="ma"); y_ += z * 1.25 + 14
        d.rectangle([20, S - 60, S - 20, S - 54], fill=ink); n_ = noise(1.6, 60); tear = st(.93 - np.maximum(abs(x), abs(y)) + n_ * .012, .01); lost = np.clip((n_ - 1.25) * 8, 0, 1) * np.clip(np.hypot(x, y) * 1.3, 0, 1); c = (np.asarray(im) / 255.) ** 2.2 * (.80 + .07 * noise(1.2))[..., None]; under = np.array([.36, .33, .28]) * (1 + .2 * noise(1.2))[..., None]; put(i, c * (1 - lost[..., None]) + under * lost[..., None], tear, tear + n_ * .12 * tear)
    for i, words in ((14, ["FARMACIA", "BAR", "FORNO", "FERRAMENTA"]), (15, ["TIPOGRAFIA", "TRATTORIA", "BICICLETTE", "MERCERIA"])):
        im = Image.new("L", (S, S)); d = ImageDraw.Draw(im); face = ["/System/Library/Fonts/Supplemental/Futura.ttc", "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"]
        for k, t_ in enumerate(words):
            z = 92; f_ = lambda q: ImageFont.truetype(face[(k + i) % 2], q)
            while d.textlength(t_, f_(z)) > S * .84: z -= 2
            d.text((S / 2, (k + .5) * S / 4), t_, 255, font=f_(z), anchor="mm")
        b = np.asarray(im) / 255.; c = np.ones((S, S, 3)) * np.array([.62, .54, .36]); c[:S // 4] = (.02, .22, .08) if i == 14 else c[:S // 4]; put(i, c * (1 + .1 * noise(1.2))[..., None], b * np.clip(.98 - .25 * np.clip(noise(1.3) - .9, 0, 1), 0, 1), b)
    for i in (4, 5): q = np.s_[(i // 4) * S:(i // 4 + 1) * S, (i % 4) * S:(i % 4 + 1) * S]; w = A[q][..., None] > .5; C[q] = np.where(w, C[q], (C[q] * w).sum((0, 1)) / w.sum())      # empty ground between leaves keeps their colour, or it shows as a dark halo
    w = A[..., None]; f = gaussian_filter(C * w, (6, 6, 0)) / np.maximum(gaussian_filter(w, (6, 6, 0)), 1e-3); loose = np.zeros(A.shape, bool); loose[S:2 * S, :2 * S] = True; C = np.where((w > .3) | loose[..., None], C, f); sr = np.where(C <= .0031308, C * 12.92, 1.055 * np.maximum(C, 1e-6) ** (1 / 2.4) - .055)
    Image.fromarray((np.clip(np.dstack([sr, A]), 0, 1) * 255 + .5).astype("u1")).save(TMP / "decals_c.png"); H = gaussian_filter(H, .8); gy, gx = np.gradient(H); n = np.dstack([-gx, gy, np.ones_like(H)]); n /= np.linalg.norm(n, axis=2)[..., None]; e = ((n[..., :2] * .5 + .5) * 255 + .5).astype("u1"); Image.fromarray(np.dstack([e[..., 0]] * 3 + [e[..., 1]])).resize((2 * S, 2 * S), Image.LANCZOS).save(TMP / "decals_n.png")
    basis("-file", TMP / "decals_c.png", "-etc1s", "-q", 230, "-comp_level", 1, "-mipmap", "-ktx2", "-output_file", OUT / "decals_c.ktx2"); basis("-file", TMP / "decals_n.png", "-uastc", "-uastc_level", 1, "-uastc_rdo_l", 3, "-linear", "-mipmap", "-ktx2", "-output_file", OUT / "decals_n.ktx2")
def recolour_dry(im, rng):
    a = np.asarray(im).astype(float); l = a[..., :3].mean(2, keepdims=True); l = l / max(1, np.percentile(l[a[..., 3] > 128], 60)); c = np.array([(146, 106, 58), (118, 80, 42), (160, 128, 70), (96, 70, 44)][rng.integers(4)]) * np.clip(l, .4, 1.5); return Image.fromarray(np.dstack([np.clip(c, 0, 255), a[..., 3:]]).astype("u1"))

def read_hdr(p):
    b = Path(p).read_bytes(); i = b.index(b"\n\n") + 2; j = b.index(b"\n", i); _, h, _, w = b[i:j].split(); h, w = int(h), int(w); d = memoryview(b)[j + 1:]; o = np.zeros((h, w, 4), "u1"); k = 0
    for y in range(h):
        k += 4
        for c in range(4):
            x = 0
            while x < w:
                n = d[k]; k += 1
                if n > 128: o[y, x:x + n - 128, c] = d[k]; k += 1; x += n - 128
                else: o[y, x:x + n, c] = np.frombuffer(d[k:k + n], "u1"); k += n; x += n
    return (o[..., :3] * np.exp2(o[..., 3:].astype(np.float32) - 136)).astype(np.float32)
def write_hdr(p, a):
    m = a.max(2); e = np.where(m > 1e-32, np.floor(np.log2(np.maximum(m, 1e-32))) + 1, -128); q = np.dstack([np.clip(a * np.exp2(8 - e)[..., None], 0, 255), e + 128]).astype("u1"); h, w = m.shape
    Path(p).write_bytes(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n" + f"-Y {h} +X {w}\n".encode() + q.tobytes())
# Some of the best skies were taken over a beach with a town on it. What stands on their horizon, in degrees from the sun: how high
# it reaches. The sky above is pulled down over it. `posts` are thin things: the sky on their two sides closes over them.
LAND = {
    "the_sky_is_on_fire": dict(top=[(-180, 13), (-172, 13), (-171, 17), (-152, 17), (-148, 14), (-122, 14), (-112, 10), (-105, 12), (-98, 11), (-92, 8), (-86, 4.5), (-75, 2.4), (-62, 1.2), (-45, .8), (60, .8), (74, 1.6), (86, 3), (93, 5), (100, 11.5), (116, 11), (128, 9), (131, 17), (146, 17), (156, 14), (163, 14), (172, 14), (180, 13)], posts=[(-161.5, -153.8, 36), (96, 100.5, 14)]),
    "umhlanga_sunrise": dict(top=[(-180, 9.5), (-150, 10.5), (-128, 10), (-105, 8.6), (-97, 11), (-84, 11), (-80, 7.5), (-68, 6), (-60, 2), (-50, 1), (108, 1), (120, 2), (132, 4.5), (150, 6.5), (165, 9), (180, 9.5)], posts=[]),
}
def bare(a, name, x):
    """The same sky with nothing on its horizon. `x` is the column of the sun."""
    if name not in LAND: return a
    h, w = a.shape[:2]; o = a.copy(); az = ((np.arange(w) - x + w / 2) % w - w / 2) / w * 360; row = lambda e: (90 - e) / 180 * h - .5
    for a0, a1, up in LAND[name]["posts"]:
        i = np.where((az >= a0) & (az <= a1))[0]; i = i[np.argsort(az[i])]; t = np.linspace(0, 1, len(i))[None, :, None]; r0, r1 = int(row(up)), h // 2; o[r0:r1, i] = o[r0:r1, [(i[0] - 3) % w]] * (1 - t) + o[r0:r1, [(i[-1] + 3) % w]] * t
    top = np.interp(az, *np.array(LAND[name]["top"]).T); top = gaussian_filter(np.maximum(top, np.roll(top, 6)), 5, mode="wrap"); e = 90 - (np.arange(h) + .5) / h * 180; T = top + 9 + top * .8; src = np.where(e[:, None] < T, top + np.maximum(e[:, None], 0) / T * (T - top), e[:, None]); rows = np.broadcast_to(row(src), (h, w)); cols = np.broadcast_to(np.arange(w), (h, w))
    out = np.dstack([map_coordinates(o[..., c], [rows, cols], order=1, mode="nearest") for c in range(3)]); out[h // 2:] = a[h // 2:]; return out.astype(np.float32)
SKIES = {"borgata": ("umhlanga_sunrise", 1.0), "sanlorenzo": ("kloofendal_43d_clear_puresky", 1.0), "martes": ("the_sky_is_on_fire", 1.0), "minerva": ("qwantani_dusk_2_puresky", .16), "colosseo": ("qwantani_night_puresky", 1.0)}
def sky(place, w=2048):
    """Turns the picture so its sun stands where the plan says, takes the disc out and measures it."""
    # pictures of the sky keep less sun than there was: on a clear afternoon it gives five or six times the light of the sky, and it is warm
    name, gain = SKIES[place]; strong = {"sanlorenzo": np.array([1.5, 1.33, 1.06])}.get(place, 1.0); f = SKY / f"{name}.hdr"
    # here the sun is behind a cloud in the picture, or cut by the camera: its light, as a share of what the whole sky gives
    given = {"martes": (1.75, (1, .36, .085)), "borgata": (2.5, (1, .56, .25))}.get(place)
    if not f.exists(): f.write_bytes(urllib.request.urlopen(urllib.request.Request(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/{name}_2k.hdr", headers={"User-Agent": "asset-fetch/1.0"}), timeout=90).read())
    a = read_hdr(f) * np.array({"minerva": [.74, .86, 1.28]}.get(place, [1, 1, 1]), np.float32); h, w = a.shape[:2]; L = a @ np.array([.2126, .7152, .0722], np.float32); up = L.copy(); up[h // 2:] = 0; y, x = np.unravel_index(gaussian_filter(up, 2).argmax(), L.shape); el = 90 - (y + .5) / h * 180
    a = bare(a, name, x)
    if place == "borgata":       # clouds a little darker, and the dust that the first light sets on fire along the horizon
        el_ = 90 - (np.arange(h) + .5) / h * 180; az_ = np.abs((np.arange(w) - x + w / 2) % w - w / 2) / w * 360; t = np.clip((el_ - 7) / 26, 0, 1); warm = np.exp(-(np.maximum(el_, 0) / 9) ** 1.25)[:, None] * (.18 + .82 * np.exp(-(az_ / 62) ** 2))[None]
        a = a * (1 - .42 * t * t * (3 - 2 * t))[:, None, None] * (1 + warm[..., None] * np.array([2.3, 1.1, .12], np.float32))
    if place == "colosseo":      # a summer night over the Forum: deep blue above, colder and paler towards the west, the glow of the city only along the roofs. Stars are drawn by the game (`stars` in level.ts): a texel here is as wide as the moon
        lat = np.radians(90 - (np.arange(h) + .5) / h * 180)[:, None, None]; up_ = np.maximum(lat, 0); g = np.exp(-up_ / .32); city = np.exp(-(up_ / .045) ** 1.3); turn_ = 1 + .35 * np.cos((np.arange(w) / w * 2 * np.pi))[None, :, None]
        a = (np.array([.004, .008, .022]) * (1 - g) + np.array([.0185, .0235, .0365]) * g * (.75 + .25 * turn_) + np.array([.050, .024, .008]) * city * (1.6 - .6 * turn_)).astype(np.float32); a *= 1 + .06 * (gaussian_filter(np.random.default_rng(3).normal(size=(h, w, 1)), (22, 60, 0), mode="wrap") * 90).clip(-1.5, 1.5) * (.3 + g)
    dw = (np.cos(np.radians(90 - (np.arange(h) + .5) / h * 180)) * (2 * np.pi / w) * (np.pi / h))[:, None, None]; yy, xx = np.mgrid[:h, :w]; dx = (xx - x + w / 2) % w - w / 2; ang = np.hypot(yy - y, dx * np.cos(np.radians(el))) / h * 180; plan = json.loads((ROOT / f"src/world/layouts/{place}.json").read_text())["sky"]; E = np.zeros(3)
    if plan["sunElevation"] > 0:
        ring = (ang > 3.2) & (ang < 4.2); base = np.median(a[ring], 0); hot = (ang < 3.2) & (L > base @ np.array([.2126, .7152, .0722]) * (1.02 if not given else 9)); E = ((a - base) * hot[..., None] * dw).sum((0, 1)); E = E * strong; a = np.where(hot[..., None], base * (1 if not given else 9), a)
        if given: lum = np.array([.2126, .7152, .0722]); all_ = float((a[:h // 2] * np.sin(np.radians(90 - (np.arange(h // 2) + .5) / h * 180))[:, None, None] * dw[:h // 2]).sum((0, 1)) @ lum); c = np.array(given[1]); E = c / (c @ lum) * all_ * given[0]
    # game heading = atan2(x, z); three reads equirectangular u = atan2(z, x) / 2pi + 0.5
    sx, sz = plan.get("seen", {}).get("toward", plan["sunToward"]); u = np.arctan2(sz, sx) / (2 * np.pi) + .5; a = np.roll(a, int(round(u * w)) - x, 1) * gain; a[h // 2:] = np.minimum(a[h // 2:], a[h // 2 - 1:h // 2] * .5) if name not in LAND else gaussian_filter(a[h // 2 - 8:h // 2].mean(0), (90, 0), mode="wrap")[None] * np.linspace(.42, .2, h - h // 2)[:, None, None]  # no beach under a city: earth, as bright as the sky above it makes it
    write_hdr(TMP / f"sky_{place}.hdr", a); small = a.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)); write_hdr(TMP / f"sky_{place}_1k.hdr", small); basis("-file", TMP / f"sky_{place}_1k.hdr", "-hdr", "-uastc_level", 1, "-mipmap", "-mip_filter", "gaussian", "-mip_scale", 1.3, "-mip_slow", "-ktx2", "-output_file", OUT / f"sky_{place}.ktx2")  # rough surfaces reflect the smaller pictures
    up = np.sin(np.radians(90 - (np.arange(h) + .5) / h * 180)).clip(0)[:, None, None]; open_ = float(((a * up * dw).sum((0, 1))) @ np.array([.2126, .7152, .0722]))
    # the air takes the colour of the sky it stands in front of: away from the sun, and towards it
    band = (np.arange(h) > h * .40) & (np.arange(h) < h * .485); turn = np.abs((np.arange(w) - u * w + w / 2) % w - w / 2) / w * 360; haze = [[round(float(v), 4) for v in np.median(a[band][:, sel], (0, 1))] for sel in (turn > 90, turn < 40)]; haze[1] = [round(float(v * (1.05 * (.5 + .5 * c / max(E.max(), 1e-6)) if E.max() > 0 else .75)), 4) for v, c in zip(haze[1], E)]
    info = {"haze": haze, "hdri": name, "skyE": round(open_, 3), "sunE": [round(float(v) * gain, 3) for v in E], "hdriElevation": round(float(el), 1)}; (TMP / f"sky_{place}.json").write_text(json.dumps(info)); print(place, info, (OUT / f"sky_{place}.ktx2").stat().st_size // 1024, "KB")
if __name__ == "__main__":
    for a in sys.argv[1:]: {"leaves": leaves, "macro": macro, "decals": decals}[a]() if ":" not in a else sky(a.split(":")[1])
