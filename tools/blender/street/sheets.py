# Pictures made here: the leaf sheet (single CC0 leaves gathered into twigs), the wide noise that dirties everything,
# and the skies with the sun taken out (the sun is a lamp, in the bake and in the game).
#   uvrun.sh tools/blender/street/sheets.py leaves|macro|sky:<place> ...
import json, os, subprocess, sys, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label, find_objects, map_coordinates

ROOT = Path(__file__).resolve().parents[3]; OUT, TMP = (Path(os.environ.get(k, ROOT / d)) for k, d in (("TEX_OUT", ".lavoro/assets/tex"), ("TEX_TMP", ".lavoro/tmp/strade/tex"))); LEAF = ROOT / ".lavoro/scarichi/strade-foglie"; SKY = ROOT / ".lavoro/scarichi/strade-cieli"
for d in (OUT, TMP, SKY): d.mkdir(parents=True, exist_ok=True)
def basis(*a): subprocess.run(["nice", "basisu", *map(str, a)], check=True, stdout=subprocess.DEVNULL)

def singles(name):
    d = LEAF / name; c = np.asarray(Image.open(next(d.glob("*_Color.jpg"))).convert("RGB")); a = np.asarray(Image.open(next(d.glob("*_Opacity.jpg"))).convert("L")); lab, _ = label(gaussian_filter(a.astype(float), 1) > 90); out = []
    for s in find_objects(lab):
        if (s[0].stop - s[0].start) * (s[1].stop - s[1].start) > 1500: out.append(Image.fromarray(np.dstack([c[s], a[s]])))
    return out
def leaves():
    rng = np.random.default_rng(4); S = 512; src = {k: singles(v) for k, v in {"ivy": "LeafSet029", "vine": "LeafSet017", "oval": "LeafSet009"}.items()}
    def recolor(im, hue, sat, val):
        a = np.asarray(im).astype(float); l = a[..., :3].mean(2); l = l / max(1, np.percentile(l[a[..., 3] > 128], 60)) if (a[..., 3] > 128).any() else l; c = np.array(hue, float) * np.clip(l, .35, 1.7)[..., None] ** .8 * val; g = c.mean(2, keepdims=True); c = g + (c - g) * sat; return Image.fromarray(np.dstack([np.clip(c, 0, 255), a[..., 3:]]).astype("u1"))
    def put(cell, im, x, y, size, ang):
        k = size / max(im.size); q = im.resize((max(2, int(im.width * k)), max(2, int(im.height * k))), Image.LANCZOS).rotate(ang, expand=True, resample=Image.BICUBIC); cell.alpha_composite(q, (int(np.clip(x - q.width / 2, 0, S - q.width)), int(np.clip(y - q.height / 2, 0, S - q.height))))
    def cluster(kinds, hues, n, size, r=.40):
        cell = Image.new("RGBA", (S, S))
        for i in range(n):
            t = i / n; a = rng.uniform(0, 2 * np.pi); d = np.sqrt(rng.random()) * r * S * (1 - .25 * t); im = src[kinds[rng.integers(len(kinds))]]; im = im[rng.integers(len(im))]; h = hues[rng.integers(len(hues))]; put(cell, recolor(im, h, rng.uniform(.8, 1.1), .42 + .6 * t + rng.normal(0, .06)), S / 2 + np.cos(a) * d, S / 2 + np.sin(a) * d, size * S * rng.uniform(.7, 1.25), rng.uniform(0, 360))
        return cell
    Z = 3
    def stem(d, x0, h, lean, droop, w, c, tip=.8, edge=.035, m=22, base=.45):
        """One blade: it leaves the earth leaning, then its own weight bends it, more towards the tip. Half of it is always in the shade of its rib.
        Whatever would leave the picture grows shorter instead: a blade cut by a straight line is what gives a card away."""
        R = S * Z; t = np.linspace(0, 1, m)
        for _ in range(14):
            q = lean + droop * t ** 1.7; X = x0 * R + np.concatenate([[0], np.cumsum(np.sin(q[1:]))]) * h * R / (m - 1); Y = R - np.concatenate([[0], np.cumsum(np.cos(q[1:]))]) * h * R / (m - 1)
            if X.min() > edge * R and X.max() < (1 - edge) * R and Y.min() > edge * R: break
            h *= .88; droop *= .9; lean *= .85
        W = w * Z * np.clip(1.15 - t, 0, 1) ** tip * np.clip(1 - t ** 7, 0, 1) + .5; nx, ny = np.gradient(Y), -np.gradient(X); l = np.hypot(nx, ny) + 1e-6; nx, ny = nx / l, ny / l; k = np.clip(base + (1.12 - base) * t ** .7, 0, 1.2)
        for i in range(m - 1):
            for sg, g in ((-1, .80), (1, 1.06)): d.polygon([(X[i], Y[i]), (X[i] + sg * nx[i] * W[i] / 2, Y[i] + sg * ny[i] * W[i] / 2), (X[i + 1] + sg * nx[i + 1] * W[i + 1] / 2, Y[i + 1] + sg * ny[i + 1] * W[i + 1] / 2), (X[i + 1], Y[i + 1])], fill=(*np.clip(c * k[i] * g, 0, 255).astype(int), 255))
        return X, Y
    def seed(d, x, y, a, l, w, c):
        """A husk with its awn."""
        u, v = np.array([np.sin(a), -np.cos(a)]), np.array([np.cos(a), np.sin(a)]); q = np.array([x, y]); t = np.linspace(0, 1, 7); e = np.sin(np.pi * t ** .75) * w / 2; P = [q + u * l * i + v * j for i, j in zip(t, e)] + [q + u * l * i - v * j for i, j in zip(t[::-1], e[::-1])]
        d.polygon([tuple(p) for p in P], fill=(*np.clip(c, 0, 255).astype(int), 255)); d.line([*(q + u * l * .8), *(q + u * l * 1.9 + v * l * .25)], fill=(*np.clip(c * .9, 0, 255).astype(int), 255), width=max(1, Z // 2))
    def oats(d, X, Y, c):
        """Wild oats: from the last third of the stem thin arms on both sides, a husk hanging from each."""
        m = len(X)
        for i in range(int(m * .62), m):
            for sg in (-1, 1):
                if rng.random() < .25: continue
                l = S * Z * rng.uniform(.02, .055) * (1.25 - (i / m - .6) * 1.6); a = sg * rng.uniform(.6, 1.2); ex, ey = X[i] + np.sin(a) * l, Y[i] - np.cos(a) * l * .5; d.line([X[i], Y[i], ex, ey], fill=(*np.clip(c * .8, 0, 255).astype(int), 255), width=Z // 2 + 1); seed(d, ex, ey, np.pi - sg * rng.uniform(.0, .5), rng.uniform(9, 14) * Z, rng.uniform(3.2, 4.6) * Z, c * rng.uniform(.95, 1.25))
    def foxtail(d, X, Y, c):
        """Wall barley: a dense ear with a brush of hairs."""
        m = len(X); j = np.linspace(m * .78, m - 1, 26); ax, ay = np.interp(j, np.arange(m), X), np.interp(j, np.arange(m), Y); a = np.arctan2(ax[-1] - ax[0], ay[0] - ay[-1])
        for x, y, k in zip(ax, ay, np.linspace(1, .35, 26)):
            for sg in (-1, 1): b = a + sg * rng.uniform(.25, .6); seed(d, x, y, b, rng.uniform(6, 9) * Z * k, 3 * Z * k, c * rng.uniform(.9, 1.2)); l = rng.uniform(14, 26) * Z * k; d.line([x, y, x + np.sin(b) * l, y - np.cos(b) * l], fill=(*np.clip(c * 1.1, 0, 255).astype(int), 255), width=Z // 2)
    def meadow(greens, straws, n, tall, straw, ears, wide=(4.5, 9)):
        """Grass as it grows: fresh and dry blades from the same foot, a low crowd of new ones at the bottom, ears at every height."""
        im = Image.new("RGBA", (S * Z, S * Z)); d = ImageDraw.Draw(im); pick = lambda: np.array((straws if rng.random() < straw else greens)[rng.integers(4)], float) * rng.uniform(.8, 1.15); foot = lambda k: float(np.clip(.5 + rng.normal(0, k), .08, .92))
        for i in range(n): x = foot(.17); stem(d, x, tall * rng.beta(2.2, 1.6) * (1 - .55 * abs(x - .5)), rng.normal(0, .16) + (x - .5) * .9, rng.normal(0, .55) + (x - .5) * 1.1, rng.uniform(*wide), pick() * (.62 + .55 * i / n))
        for i in range(ears):
            c = np.array(straws[rng.integers(4)], float) * rng.uniform(.9, 1.15); x = foot(.15); X, Y = stem(d, x, tall * rng.uniform(.62, 1.12), rng.normal(0, .10) + (x - .5) * .5, rng.normal(0, .5) + (x - .5) * .8, 3.4, c, .35); (oats if rng.random() < .7 else foxtail)(d, X, Y, c)
        for i in range(int(n * .8)): x = foot(.22); stem(d, x, rng.uniform(.06, .24) * (1 - .8 * abs(x - .5)), rng.normal(0, .45), rng.normal(0, .8), rng.uniform(4, 8), pick() * rng.uniform(.5, .9), m=9)
        return im.resize((S, S), Image.LANCZOS)
    def herbs(greens):
        """What comes up where nobody weeds: a rosette of toothed leaves, a few flat blades, two flowers the colour of an egg."""
        im = Image.new("RGBA", (S * Z, S * Z)); d = ImageDraw.Draw(im); R = S * Z
        for i in range(34): x = float(np.clip(.5 + rng.normal(0, .13), .1, .9)); stem(d, x, rng.uniform(.3, .82), rng.normal(0, .3) + (x - .5), rng.normal(0, .9), rng.uniform(6, 13), np.array(greens[rng.integers(4)], float) * (.8 + .5 * i / 34))
        for i in range(26):
            c = np.array(greens[rng.integers(4)], float) * (.75 + .6 * i / 26); a = rng.uniform(-1.05, 1.05); l = R * rng.uniform(.26, .48) * (1 - .1 * abs(a)); x, y = R * (.5 + rng.normal(0, .04)), R * .985; t = np.linspace(0, 1, 30); q = a * (.45 + 1.15 * t ** 1.4); X, Y = x + np.cumsum(np.sin(q)) * l / 30, y - np.cumsum(np.cos(q)) * l / 30; w = l * .062 * np.sin(np.pi * np.clip(t, .02, 1) ** 1.25) * (1 + .22 * (np.arange(30) % 4 - 1.5) / 1.5) + Z
            nx, ny = np.cos(q), np.sin(q); X, Y = np.clip(X, R * .05, R * .95), np.clip(Y, R * .05, R * .995)
            for sg, g in ((-1, .82), (1, 1.05)): d.polygon([*zip(X, Y), *zip((X + sg * nx * w)[::-1], (Y + sg * ny * w)[::-1])], fill=(*np.clip(c * g, 0, 255).astype(int), 255))
            d.line([*zip(X, Y)], fill=(*np.clip(c * 1.3, 0, 255).astype(int), 255), width=Z)
        for _ in range(3):
            X, Y = stem(d, .5 + rng.normal(0, .05), rng.uniform(.55, .9), rng.normal(0, .15), rng.normal(0, .3), 3.6, np.array([104, 108, 60.]), .3)
            for r, c in ((9, (186, 140, 34)), (5, (214, 172, 58))): d.ellipse([X[-1] - r * Z, Y[-1] - r * Z * .6, X[-1] + r * Z, Y[-1] + r * Z * .6], fill=(*c, 255))
        return im.resize((S, S), Image.LANCZOS)
    def sprig(seed, tips, whorl, l, w, hues, r=.36, belly=1.5, along=(1.,), petals=None, rough=1.):
        """A branch as the shears leave it: stems that fan out from the foot, each with its whorls of leaves, seen from the side at the rim and from above in the middle.
        Every tip goes where there is the most room, so no hole opens in the middle; what is behind is darker. `petals`: colours of the tips that are in bloom."""
        q = np.random.default_rng(seed); im = Image.new("RGBA", (S * Z, S * Z)); d = ImageDraw.Draw(im); R = S * Z; f = q.uniform(0, 2 * np.pi, 3); P = []; edge = lambda a: r * (1 + rough * (.10 * np.sin(2 * a + f[0]) + .09 * np.sin(3 * a + f[1]) + .08 * np.sin(5 * a + f[2]) + (rough - 1) * .09 * np.sin(11 * a + f[0]))) / (1 + .12 * (rough - 1))
        ink = lambda c: (*np.clip(c, 0, 255).astype(int), 255)
        def blade(o, v, L, W, c, bend, rib=1.32, k=belly):
            t = np.linspace(0, 1, 13); n = np.array([-v[1], v[0]]); X = o + np.outer(t, v) * L + np.outer(t ** 2, n) * bend * L + np.outer(t ** 2, (0, 1)) * .10 * L; e = np.maximum(np.sin(np.pi * np.clip(t, .015, 1) ** k), 0) ** .8 * W / 2; e[0] = max(e[0], Z * .5)
            for sg in (-1, 1): d.polygon([*map(tuple, X), *map(tuple, (X + n * sg * e[:, None])[::-1])], fill=ink(c * (1.10 if (n * sg) @ (-.5, -.86) > 0 else .80)))
            d.line([tuple(x) for x in X[:-2]], fill=ink(c * rib), width=max(1, int(Z * .7)))
        while len(P) < tips: a = q.uniform(0, 2 * np.pi, 30); c = np.c_[np.cos(a), np.sin(a)] * (np.sqrt(q.random(30)) * edge(a))[:, None]; P.append(c[np.argmax([min([np.hypot(*(p - o)) for o in P], default=1) for p in c])])
        for i, j in enumerate(q.permutation(tips)):
            p, t = P[j], i / tips; far = np.hypot(*p) / r; u = p / max(np.hypot(*p), 1e-6); foot = np.array([.5 + q.normal(0, .03), .70]) * R; tip = np.clip(np.array([.5, .47]) + p, l * 1.3, 1 - l * 1.3) * R; mid = (foot + tip) / 2 + np.array([-u[1], u[0]]) * R * q.normal(0, .03); s = np.linspace(0, 1, 14)[:, None]; C = foot * (1 - s) ** 2 + 2 * mid * s * (1 - s) + tip * s ** 2; dim = .46 + .62 * t + q.normal(0, .04)
            d.line([tuple(x) for x in C], fill=ink(np.array([88, 76, 48.]) * dim), width=int(Z * 2.2)); bloom = petals and q.random() < .55
            for a in sorted(along):
                o = C[int(round(a * 13))]; m = int(q.integers(*whorl)); b0 = q.uniform(0, 6.28); size = (.72 + .28 * a) * q.uniform(.85, 1.15)
                for g in q.permutation(m):
                    b = b0 + 2 * np.pi * g / m + q.normal(0, .16); v = u * (np.cos(b) * (1 - .55 * min(far, 1)) + .85 * min(far, 1)) + np.array([-u[1], u[0]]) * np.sin(b); L = np.hypot(*v); L_ = l * R * size * np.clip(L, .35, 1.15) * q.uniform(.85, 1.1); c = np.array(hues[q.integers(len(hues))], float) * dim * q.uniform(.86, 1.16); blade(o, v / max(L, 1e-6), L_, w * R * size * q.uniform(.85, 1.15), c, q.normal(0, .12))
                if bloom and a == 1:
                    for _ in range(int(q.integers(5, 9))):      # papery bracts, three by three
                        k = o + q.normal(0, .030, 2) * R; c = np.array(petals[q.integers(len(petals))], float) * (dim * .5 + .55) * q.uniform(.9, 1.1); b0 = q.uniform(0, 6.28); [blade(k, np.array([np.cos(b0 + 2.09 * z), np.sin(b0 + 2.09 * z)]), .036 * R * q.uniform(.8, 1.15), .030 * R, c, q.normal(0, .1), 1.12, .85) for z in range(3)]
        return im.resize((S, S), Image.LANCZOS)
    def canes(greens, straws):
        """A brake of giant reed seen from its foot to its plumes: culms with a knot every hand, ribbons of leaves that hang on both sides."""
        im = Image.new("RGBA", (S * Z, S * Z)); d = ImageDraw.Draw(im); R = S * Z; T = np.linspace(0, 1, 40)
        for i in range(15):
            dry = rng.random() < .35; dim = .42 + .66 * i / 15; c = np.array((straws if dry else greens)[rng.integers(4)], float) * dim; x0, h = rng.uniform(.18, .82), rng.uniform(.50, .95); q = rng.normal(0, .05) + (x0 - .5) * .25 + rng.normal(0, .16) * T ** 2; X, Y = R * x0 + np.cumsum(np.sin(q)) * h * R / 40, R - np.cumsum(np.cos(q)) * h * R / 40; ok = (X > R * .04) & (X < R * .96); X, Y = X[ok], Y[ok]; m = len(X)
            for k in range(m - 1): w = Z * (6.5 - 4.6 * k / m); d.line([X[k], Y[k], X[k + 1], Y[k + 1]], fill=(*np.clip(c * (.72 if k % 4 else .5) * 1.1, 0, 255).astype(int), 255), width=max(1, int(w)))
            for k in range(4, m - 1):
                if rng.random() < .22: continue
                sg = (1 if k % 2 else -1) * (1 if rng.random() < .85 else -1); turn = abs(np.cos(rng.uniform(0, 3.14))); old = rng.random() < .30 * (1.3 - k / m); l = R * rng.uniform(.10, .25) * (1.1 - .4 * k / m) * (.35 + .65 * turn); t = np.linspace(0, 1, 16); fold = rng.uniform(.35, .8); a = sg * (rng.uniform(.2, .8) + rng.uniform(.2, 1.3) * t ** 1.3 + (t > fold) * (rng.uniform(.5, 1.4) if rng.random() < .45 or old else 0)); x, y = X[k] + np.cumsum(np.sin(a)) * l / 16, Y[k] - np.cumsum(np.cos(a)) * l / 16; x = np.clip(x, R * .03, R * .97); w = Z * rng.uniform(3.2, 6) * (.4 + .6 * turn) * np.sin(np.pi * np.clip(t * .92 + .08, 0, 1) ** .55); nx, ny = np.cos(a), np.sin(a); g = (np.array(straws[rng.integers(4)], float) * .72 if old else c) * rng.uniform(.62, 1.25)
                for s_, e in ((-1, .82), (1, 1.05)): d.polygon([*zip(x, y), *zip((x + s_ * nx * w / 2)[::-1], (y + s_ * ny * w / 2)[::-1])], fill=(*np.clip(g * e, 0, 255).astype(int), 255))
            if rng.random() < .6:
                a0 = q[ok][-1]; pc = np.array([176, 160, 122.]) * dim * 1.1
                for _ in range(90): u = rng.random(); x, y = X[-1] + np.sin(a0) * u * R * .11, Y[-1] - np.cos(a0) * u * R * .11 + R * .03; b = a0 + rng.normal(0, .5); l = R * .035 * (1.1 - u); d.line([x, y, x + np.sin(b) * l, y - np.cos(b) * l], fill=(*np.clip(pc * rng.uniform(.7, 1.2), 0, 255).astype(int), 255), width=Z)
        return im.resize((S, S), Image.LANCZOS)
    def stamp(C, A, leaf, x, y, shade=.5, blur=5, drop=(2, 5)):
        """Lays one leaf on the others, with the shadow it throws on them: without it a hundred leaves are one flat stain."""
        a = np.asarray(leaf).astype(float); h, w = a.shape[:2]; m = 3 * blur; k = np.pad(a[..., 3] / 255, m); x0, y0 = int(x - w / 2) - m, int(y - h / 2) - m; s = gaussian_filter(k, blur); s = np.roll(s, drop[::-1], (0, 1)); rgb = np.pad(a[..., :3], ((m, m), (m, m), (0, 0)))
        cut = lambda n, o, t_: (slice(max(0, o), min(n, o + t_)), slice(max(0, -o), min(t_, n - o))); (Y, y_), (X, x_) = cut(C.shape[0], y0, h + 2 * m), cut(C.shape[1], x0, w + 2 * m)
        if Y.stop <= Y.start or X.stop <= X.start: return
        k, s, rgb = k[y_, x_][..., None], s[y_, x_][..., None], rgb[y_, x_]; C[Y, X] = C[Y, X] * (1 - shade * s) * (1 - k) + rgb * k; A[Y, X] = np.maximum(A[Y, X], k[..., 0])
    def ivy(greens):
        """Two pictures in one cell. On the left a curtain: leaves like tiles, all the tips down, the outline eaten and shoots that come out of it. On the right a shoot alone, a leaf on each side in turn."""
        q = np.random.default_rng(29); R = S * 2; C, A = np.zeros((R, R, 3)), np.zeros((R, R)); L = [im.rotate(-90, expand=True) for im in src["ivy"]] + [im.rotate(180, expand=True) for im in src["vine"][:4]]; d_ = lambda im, k, sq: im.resize((max(3, int(im.width * k / max(im.size) * sq)), max(3, int(im.height * k / max(im.size)))), Image.LANCZOS)
        def leaf(x, y, k, val, ang, sq=1.): im = recolor(L[q.integers(len(L))], greens[q.integers(len(greens))], q.uniform(.75, 1.05), val); stamp(C, A, d_(im, k, sq).rotate(ang, expand=True, resample=Image.BICUBIC), x, y, .55)
        def stalk(P, w, c):
            im = Image.new("RGBA", (R, R)); ImageDraw.Draw(im).line([tuple(p) for p in P], fill=(*c, 255), width=w); a = np.asarray(im).astype(float); k = a[..., 3:] / 255; C[:] = C * (1 - k) + a[..., :3] * k; A[:] = np.maximum(A, k[..., 0])
        W = .64 * R; X = np.arange(0, 1.001, .02); low = .60 + .17 * np.sin(X * 9 + 1) + .11 * np.sin(X * 23 + 2) + .05 * np.sin(X * 47); low = np.where((X < .10) | (X > .90), low * .55, low); floor = lambda x: np.interp(x / W, X, low) * R
        for x0 in (.18, .34, .55, .74, .86):      # the shoots that hang out of it
            y1 = min(.95 * R, floor(x0 * W) + q.uniform(.08, .24) * R); n = 12; ys = np.linspace(.3 * R, y1, n); xs = np.clip(x0 * W + np.cumsum(q.normal(0, .006 * R, n)), .05 * R, W - .03 * R); stalk(list(zip(xs, ys)), 4, (74, 58, 40))
            for i in range(4, n): leaf(xs[i] + (-1) ** i * .020 * R, ys[i], R * q.uniform(.045, .066) * (1.15 - .5 * i / n), q.uniform(.6, .95), (-1) ** i * -38 + q.normal(0, 14), q.uniform(.7, 1))
        for layer, (lo, hi) in enumerate(((.26, .40), (.45, .70), (.78, 1.12))):
            pts = [(x + q.normal(0, .016 * R), y + q.normal(0, .014 * R)) for y in np.arange(.99, .03, -.052) * R for x in np.arange(.055 * R, W - .03 * R, .062 * R)]
            for x, y in pts:
                if y > floor(np.clip(x, 0, W)) * (1.0, .97, .92)[layer] or q.random() < (.0, .12, .38)[layer] or y < .045 * R or x < .045 * R or x > W - .035 * R: continue
                leaf(x, y, R * q.uniform(.070, .108), q.uniform(lo, hi), q.normal(0, 26), q.uniform(.62, 1.))
        n = 17; ys = np.linspace(.02, .93, n) * R; xs = (.85 + .018 * np.sin(np.linspace(0, 7, n)) + np.cumsum(q.normal(0, .0022, n))) * R; stalk(list(zip(xs, ys)), 6, (88, 66, 46))
        for i in list(range(n)) * 2: sg = (-1) ** i if q.random() < .8 else -(-1) ** i; k = R * q.uniform(.075, .104) * (1.1 - .62 * i / n); leaf(xs[i] + sg * k * .48, ys[i] + k * .2, k, q.uniform(.55, 1.08), sg * -42 + q.normal(0, 16), q.uniform(.6, 1.))
        return Image.fromarray(np.dstack([np.clip(C, 0, 255), A * 255]).astype("u1")).resize((S, S), Image.LANCZOS)
    from PIL import ImageDraw
    G = [(74, 96, 40), (92, 110, 48), (60, 84, 38), (104, 112, 56)]; FRESH = [(92, 108, 50), (112, 118, 62), (80, 98, 46), (124, 122, 68)]; STRAW = [(204, 178, 118), (184, 158, 102), (216, 192, 136), (160, 142, 90)]
    cells = [sprig(5, 74, (7, 10), .068, .026, G, .405, rough=1.7), ivy([(58, 78, 38), (70, 90, 44), (86, 98, 50), (52, 70, 40), (96, 100, 56)]), sprig(8, 34, (6, 9), .112, .020, [(96, 112, 66), (112, 124, 78), (82, 100, 58), (122, 128, 84)], .34, 1.05, (1., .72, .46)), herbs([(92, 108, 50), (78, 98, 46), (108, 116, 62), (84, 92, 44)]), meadow(FRESH, STRAW, 105, .92, .30, 5), meadow(FRESH, STRAW, 80, .94, .82, 15, (3.6, 7)), sprig(12, 30, (6, 9), .075, .034, G, .35, 1.1, (1., .7), [(176, 52, 96), (196, 70, 116), (160, 44, 90)]), canes([(104, 118, 58), (122, 128, 70), (88, 104, 52), (142, 136, 82)], [(172, 156, 98), (150, 138, 84), (188, 168, 112), (126, 126, 70)])]
    sheet = Image.new("RGBA", (4 * S, 2 * S)); [sheet.paste(c, ((i % 4) * S, (i // 4) * S)) for i, c in enumerate(cells)]
    # colour bleeds past the edges, so distant leaves do not go black
    a = np.asarray(sheet).astype(float); solid = [(c, b) for c, b in ((0, (.34, .32, .66, .64)), (1, (.18, .12, .48, .48)), (2, (.36, .34, .64, .62)), (6, (.36, .34, .64, .62)))]; w = a[..., 3:] / 255
    # the leaf shader cools every leaf, because the scans are too red: what was painted here is not, and asks for that back
    for c in (0, 2, 3, 4, 5, 6, 7): a[(c // 4) * S:(c // 4 + 1) * S, (c % 4) * S:(c % 4 + 1) * S, :3] *= (1.0, .91, .80)
    blur, k = a[..., :3] * w, w
    for s in (2, 6, 18, 40): b, q = (gaussian_filter(v, (s, s, 0)) for v in (a[..., :3] * w, w)); blur = np.where(k > .02, blur, b); k = np.where(k > .02, k, q)
    a[..., :3] = np.where(w > .5, a[..., :3], blur / np.maximum(k, 1e-3)); 
    for c, (x0, y0, x1, y1) in solid: q = np.s_[int((c // 4 + y0) * S):int((c // 4 + y1) * S), int((c % 4 + x0) * S):int((c % 4 + x1) * S)]; h = a[q][..., 3:] / 255; a[q] = np.dstack([a[q][..., :3] * (.45 + .55 * h), np.full(h.shape, 255)])      # the middle of a plant lets nothing through: the dark bodies of hedges wear it, see BODY in gen/green.py
    # the scans were lit by a studio and are darker than leaves are outside: ivy at four parts in a hundred is a black stain on a pale wall
    for i, k in ((0, 1.15), (1, 1.80), (2, 1.10)): q = np.s_[(i // 4) * S:(i // 4 + 1) * S, (i % 4) * S:(i % 4 + 1) * S, :3]; a[q] = a[q] * k ** (1 / 2.2)
    Image.fromarray(np.clip(a, 0, 255).astype("u1")).save(TMP / "leaves.png")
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
    four quarters of fallen leaves, four of dust and drifts, two words, four tags, two posters, eight shop boards. Colour + alpha, and a normal from the same heights."""
    from PIL import ImageDraw, ImageFont
    S = 512; rng = np.random.default_rng(21); y, x = (np.mgrid[:S, :S] + .5) / S * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); H, C, A = np.zeros((4 * S, 4 * S)), np.zeros((4 * S, 4 * S, 3)), np.zeros((4 * S, 4 * S))
    def noise(p, hi=200): f = np.hypot(np.fft.fftfreq(S)[:, None], np.fft.fftfreq(S)[None]) * S; q = np.fft.ifft2(np.fft.fft2(rng.normal(size=(S, S))) * np.where((f > 0) & (f < hi), np.maximum(f, 1) ** -p, 0)).real; return q / q.std()
    def ring_text(t, rad, size, turn=0):
        im = Image.new("L", (S, S)); f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", size); n = len(t)
        for i, ch in enumerate(t): b = turn + (i - (n - 1) / 2) * size * .8 / (rad * S / 2); g = Image.new("L", (size * 2, size * 2)); ImageDraw.Draw(g).text((size, size), ch, 255, font=f, anchor="mm"); g = g.rotate(-np.degrees(b), resample=Image.BICUBIC); im.paste(255, (int(S / 2 + np.sin(b) * rad * S / 2 - size), int(S / 2 - np.cos(b) * rad * S / 2 - size)), g)
        return np.asarray(im) / 255.
    def iron(i, h, alpha, patch=None):
        """Cast iron: dark in the recesses, polished on top, rust where tyres do not pass."""
        n, m = noise(1.4), noise(.6); rust = np.clip(.30 + n * .30 - h * .35, 0, 1)[..., None]; c = np.array([.088, .088, .090]) * (.50 + .8 * h[..., None]) * (1 + .12 * m[..., None]); c = c * (1 - rust * .6) + np.array([.105, .066, .046]) * rust * .6 * (.5 + .6 * h[..., None]); dust = np.clip((.35 - h) * 1.4 + n * .1, 0, .7)[..., None]; c = c * (1 - dust) + np.array([.13, .122, .108]) * dust; tar = np.array([.050, .050, .053]) * (1 + .22 * m + .2 * n)[..., None]
        if patch is None: put(i, c, alpha, h * 5 + m * .12)
        else: k = alpha[..., None]; put(i, c * k + tar * (1 - k), np.maximum(alpha, patch), h * 2.6 * alpha + m * (.12 * alpha + .55 * (1 - alpha)))
    def put(i, c, al, h): s = np.s_[(i // 4) * S:(i // 4 + 1) * S, (i % 4) * S:(i % 4 + 1) * S]; C[s], A[s], H[s] = np.clip(c, 0, 1), np.clip(al, 0, 1), h
    st = lambda v, e=.012: np.clip(v / e + .5, 0, 1); edge = noise(1.5) * .012
    # the men who set it cut the asphalt with a hammer and filled the hole by hand: a ring darker than the road, never round
    K = .74; wob = noise(2.1, 9) * .034 + noise(1.2, 60) * .010; big = (x, y, r); x, y, r = x / K, y / K, r / K; ring = st(.90 + wob - big[2], .03); block = st(.86 + wob - np.maximum(abs(big[0] * .97 + big[1] * .06), abs(big[1])), .03)
    # round sewer cover: frame, gap, studs in rings and the words
    lid = st(.80 - r); frame = st(.93 - r) * st(r - .825); studs = st(.35 - np.hypot((r / .085) % 1 - .5, ((a / (2 * np.pi) * np.round(r / .085) * 6) % 1 - .5) * 1.1), .08) * st(.46 - r); word = np.maximum(ring_text("FOGNATURA", .62 * K, 38), ring_text("ROMA", .62 * K, 38, np.pi)); rings = st(.012 - abs(r - .50)) + st(.012 - abs(r - .765)); hole = st(.045 - np.hypot(abs(x) - .30, y)); h = np.clip(lid * .45 + frame * .7 + studs * .5 + word * .5 + rings * .5, 0, 1) * (1 - hole); iron(0, h, st(.955 - r + edge), ring)
    # square cover with a raised grid
    q = np.maximum(abs(x), abs(y)); g = st(.30 - abs(((x + y) * 6) % 1 - .5), .1) * st(.30 - abs(((x - y) * 6) % 1 - .5), .1); lab = np.zeros((S, S)); im = Image.new("L", (S, S)); ImageDraw.Draw(im).text((S / 2, S / 2), "ACQUA", 255, font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 44), anchor="mm"); lab = np.asarray(im) / 255.; plate = st(.42 - abs(x)) * st(.13 - abs(y)); h = np.clip(st(.78 - q) * (.4 + .45 * g * (1 - plate) + .5 * lab) + st(.93 - q) * st(q - .805) * .75, 0, 1); iron(1, h, st(.955 - q + edge), block); x, y, r = big
    # drain by the kerb, bars across, black below
    bars = st(.20 - abs((y * 5.5) % 1 - .5), .06) * st(.80 - abs(x)); mid = st(.05 - abs(x)); h = np.clip(st(.94 - q) * st(q - .80) * .8 + st(.80 - q) * np.maximum(bars, mid) * .75, 0, 1); iron(2, h, st(.96 - q + edge)); s = np.s_[:S, 2 * S:3 * S]; C[s] *= np.where((q < .80) & (h < .3), .08, 1)[..., None]
    h = np.clip(st(.72 - r) * (.5 + .4 * st(.03 - abs(r - .45)) + .4 * st(.3 - abs((a * 8 / np.pi) % 1 - .5), .1) * st(r - .5) * st(.66 - r)) + st(.93 - r) * st(r - .75) * .7, 0, 1); iron(3, h, st(.95 - r + edge))
    # what the trees let fall and the wind gathers: eight pictures, a quarter of a cell each, about eighty centimetres across. The foot of each is the side against the kerb
    Q = S; qr = np.random.default_rng(77); dry = [(104, 84, 58), (86, 68, 48), (122, 102, 72), (74, 62, 48), (112, 96, 60), (96, 92, 58)]
    def withered(im, k):
        """A dead leaf: rolled up on one side, torn on another, brown in patches."""
        a = np.asarray(im.resize((max(4, int(im.width * k / max(im.size))), max(4, int(im.height * k / max(im.size)))), Image.LANCZOS)).astype(float); h, w = a.shape[:2]; yy, xx = np.mgrid[:h, :w] / max(h, w); l = a[..., :3].mean(2); l = l / max(1, np.percentile(l[a[..., 3] > 128], 60)) if (a[..., 3] > 128).any() else l; t_ = qr.uniform(0, 6.28); s_ = (xx - .5) * np.cos(t_) + (yy - .5) * np.sin(t_); roll = np.clip(1 - .50 * np.clip(abs(s_) * 2.2 - .15, 0, 1) ** 1.5, 0, 1); spot_ = 1 - .16 * np.clip(np.sin(xx * qr.uniform(9, 17) + yy * qr.uniform(-15, 15) + qr.uniform(0, 6)), 0, 1)
        a[..., :3] = np.array(dry[qr.integers(6)], float) * (np.clip(l, .55, 1.4) * roll * spot_ * qr.uniform(.92, 1.45))[..., None]
        if qr.random() < .5: n_ = qr.uniform(0, 6.28); cut = (xx - .5) * np.cos(n_) + (yy - .5) * np.sin(n_) + .06 * np.sin(yy * 40) > qr.uniform(.08, .3); a[..., 3] *= ~cut
        im = Image.fromarray(np.clip(a, 0, 255).astype("u1")); return im.resize((max(3, int(w * qr.uniform(.45, 1))), h), Image.BICUBIC).rotate(qr.uniform(0, 360), expand=True, resample=Image.BICUBIC)
    plane_, small, oak = singles("LeafSet010"), singles("LeafSet009"), singles("LeafSet030"); place = lambda sx=.19, down=.24: (np.clip(qr.normal(.5, sx), .06, .94) * Q, (1 - np.clip(abs(qr.normal(0, down)) + .07, .05, .93)) * Q)
    class Ground_:
        def __init__(s): s.im = Image.new("RGBA", (Q, Q)); s.d = ImageDraw.Draw(s.im)
        def leaf(s, src_, k, n, **w):
            for _ in range(n): x_, y_ = place(**w); q_ = withered(src_[qr.integers(len(src_))], k * qr.uniform(.7, 1.2)); sh = Image.new("RGBA", q_.size, (20, 17, 14, 0)); sh.putalpha(q_.getchannel("A").point(lambda v: v * .55)); [s.im.alpha_composite(z, (int(np.clip(x_ - z.width / 2 + o, 0, Q - z.width)), int(np.clip(y_ - z.height / 2 + o, 0, Q - z.height)))) for z, o in ((sh, 4), (q_, 0))]
            s.d = ImageDraw.Draw(s.im); return s
        def needles(s, n, comb, spread=.5, **w):
            for _ in range(n):
                x_, y_ = place(**w); a_ = comb + qr.normal(0, spread); l_ = Q * qr.uniform(.075, .15); b_ = qr.normal(0, .16); c = np.array([(124, 94, 62), (104, 78, 54), (142, 112, 76), (84, 66, 50)][qr.integers(4)]) * qr.uniform(.7, 1.15)
                for f_ in (-.05, .05): P = [(x_ + np.cos(a_ + f_ * 1.6 + b_ * v) * l_ * v, y_ + np.sin(a_ + f_ * 1.6 + b_ * v) * l_ * v) for v in np.linspace(0, 1, 6)]; s.d.line(P, fill=(*c.astype(int), 255), width=2 if qr.random() < .7 else 3)
            return s
        def bits(s, n, lo, hi, cols, **w):
            for _ in range(n): x_, y_ = place(**w); k = qr.uniform(lo, hi); t_ = qr.uniform(0, 6.28); c = np.array(cols[qr.integers(len(cols))]) * qr.uniform(.7, 1.2); s.d.polygon([(x_ + np.cos(t_ + v * 1.26) * k * qr.uniform(.5, 1.1), y_ + np.sin(t_ + v * 1.26) * k * qr.uniform(.35, .9)) for v in range(5)], fill=(*np.clip(c, 0, 255).astype(int), 255))
            return s
        def leaflets(s, n, **w):
            for _ in range(n): x_, y_ = place(**w); L_ = Q * qr.uniform(.026, .048); W_ = L_ * qr.uniform(.22, .55); t_ = qr.uniform(0, 6.28); u_, v_ = np.array([np.cos(t_), np.sin(t_)]), np.array([-np.sin(t_), np.cos(t_)]); c = np.array([(124, 106, 72), (110, 92, 66), (92, 76, 56), (116, 108, 72)][qr.integers(4)]) * qr.uniform(.72, 1.08); e_ = np.linspace(0, np.pi, 8); [s.d.polygon([tuple(np.array([x_, y_]) - u_ * np.cos(z) * L_ + v_ * g * np.sin(z) * W_) for z in e_], fill=(*np.clip(c * k_, 0, 255).astype(int), 255)) for g, k_ in ((-1, .8), (1, 1.08))]
            for _ in range(n // 9): x_, y_ = place(**w); t_ = qr.uniform(0, 6.28); l_ = Q * qr.uniform(.1, .2); s.d.line([(x_, y_), (x_ + np.cos(t_) * l_, y_ + np.sin(t_) * l_)], fill=(96, 78, 54, 255), width=3)
            return s
        def silt(s, k):
            """Fine earth that the last rain left where it stopped."""
            n_ = noise(1.7, 60); y2, x2 = (np.mgrid[:Q, :Q] + .5) / Q; m = np.clip((np.clip(1.15 - (x2 * 2 - 1) ** 2 * 1.5 - (1 - y2) * 1.5, -1, 1) + n_ * .28) * 1.4, 0, 1) * np.clip(np.minimum(np.minimum(x2, 1 - x2), np.minimum(y2, (1 - y2) * 1.6 + .02 * n_)) / .08, 0, 1); a = np.dstack([np.ones((Q, Q, 3)) * (80, 73, 63) * (1 + .12 * noise(.7))[..., None], m * k * 255]); s.im = Image.alpha_composite(Image.fromarray(np.clip(a, 0, 255).astype("u1")), s.im); s.d = ImageDraw.Draw(s.im); return s
    GREY, WOOD_ = [(128, 122, 110), (156, 150, 138), (104, 98, 90), (176, 166, 148)], [(96, 76, 54), (78, 62, 46), (118, 98, 70)]; few = dict(sx=.24, down=.42)
    pics = {(4, 0, 0): Ground_().silt(.12).bits(60, 2, 7, WOOD_).leaf(plane_, .22 * Q, 13, sx=.21, down=.34).leaf(plane_, .15 * Q, 6, **few), (4, 1, 0): Ground_().silt(.12).leaflets(120).leaflets(34, **few).bits(40, 2, 5, WOOD_),
            (4, 0, 1): Ground_().silt(.12).needles(210, .1).needles(60, .5, 1.2, **few).bits(30, 2, 6, WOOD_), (4, 1, 1): Ground_().silt(.12).bits(130, 3, 12, WOOD_ + dry).leaf(small, .08 * Q, 9).leaf(oak, .11 * Q, 6, **few).needles(30, 1., 1.5),
            (5, 0, 0): Ground_().bits(170, 2, 8, GREY, **few).bits(26, 2, 5, WOOD_), (5, 1, 0): Ground_().needles(70, 0., .35, sx=.26, down=.10).needles(90, .2, .9, sx=.24, down=.34).leaf(small, .07 * Q, 4, **few),
            (5, 0, 1): Ground_().silt(.6).bits(80, 2, 5, GREY).leaflets(12, **few), (5, 1, 1): Ground_().silt(.35).needles(60, 0., .3, sx=.27, down=.08).leaflets(50, sx=.27, down=.09).leaf(small + plane_, .11 * Q, 9, sx=.27, down=.12).bits(60, 2, 6, WOOD_ + GREY, sx=.27, down=.1)}
    for c in (4, 5):
        sheet_ = Image.new("RGBA", (2 * Q, 2 * Q)); [sheet_.paste(g.im, (a_ * Q, b_ * Q)) for (c_, a_, b_), g in pics.items() if c_ == c]; b = np.asarray(sheet_).astype(float) / 255; w = b[..., 3:]; b = np.dstack([gaussian_filter(b[..., i] * w[..., 0], .6) / np.maximum(gaussian_filter(w[..., 0], .6), 1e-3) for i in range(3)] + [w[..., 0]]); b = b.reshape(S, 2, S, 2, 4).mean((1, 3)); put(c, b[..., :3] ** 2.2, b[..., 3], gaussian_filter(b[..., 3], .7) * 1.6)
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
    # signatures: nobody signs a clean wall alone. Each cell is a corner of one: four or five hands, one over the other, the oldest almost gone. Letters as a wrist makes them, hooks, loops and lightning, and no name that can be read
    hand = [[(.75, .12), (.3, 0), (.05, .3), (.45, .5), (.72, .75), (.3, 1.02), (-.02, .86)], [(.1, 1), (.18, 0), (.62, .95), (.74, -.04)], [(.62, .1), (.18, .02), (0, .5), (.2, 1), (.66, .86), (.62, .52), (.3, .56)], [(.02, .05), (.7, 0), (.08, .97), (.76, .95)], [(.4, 0), (.04, .3), (.12, .92), (.58, .94), (.68, .3), (.34, .02), (.7, -.08)], [(.05, -.05), (.1, 1.04), (.12, .5), (.55, .1), (.2, .5), (.68, 1.06)], [(0, .1), (.32, 1), (.45, .3), (.62, 1), (.86, -.02)], [(.08, 1.05), (.34, -.04), (.62, 1.05), (.5, .62), (.08, .6)], [(.66, .04), (.1, .06), (.06, .48), (.5, .46), (.07, .52), (.06, .95), (.72, .98)], [(.04, 1), (.08, .02), (.6, .16), (.5, .5), (.1, .52), (.5, .56), (.66, .86), (.06, 1.0)]]
    INK, BLUE_, SILVER, RED, FADED, GREEN_ = (.012, .012, .014), (.02, .05, .22), (.36, .37, .39), (.25, .02, .03), (.10, .095, .09), (.02, .13, .09)
    kr = np.random.default_rng(64)
    def signed(x_, y_, tall, n, pen, lean=.16, up=0.0):
        """`n` letters from (x_, y_), `tall` high; the pen lifts now and then."""
        im = Image.new("L", (S * 2, S * 2)); d = ImageDraw.Draw(im); pts = []; X0 = x_; last = -1
        def stroke(P, r0):
            P = np.array(P); seg = np.concatenate([[0], np.cumsum(np.maximum(np.hypot(*np.diff(P, axis=0).T), 1e-4))]); fx, fy = CubicSpline(seg, P[:, 0], bc_type="natural"), CubicSpline(seg, P[:, 1], bc_type="natural")
            for u in np.linspace(0, seg[-1], int(seg[-1] * 1500) + 20): q = r0 * (1 + .22 * np.sin(u * 31 + X0 * 40)) * (1 - .45 * np.clip((u / seg[-1] - .85) / .15, 0, 1)) * 2 * S; a_, b_ = fx(u) * 2 * S, fy(u) * 2 * S; d.ellipse([a_ - q, b_ - q, a_ + q, b_ + q], fill=255)
            return P
        for j in range(n):
            k = int(kr.integers(len(hand))); k = (k + 1) % len(hand) if k == last else k; last = k; g = np.array(hand[k]) + kr.normal(0, .035, (len(hand[k]), 2)); wd = tall * kr.uniform(.62, .86); hh = tall * kr.uniform(.88, 1.12); P = np.stack([x_ + g[:, 0] * wd + (1 - g[:, 1]) * tall * lean, y_ + up * j + g[:, 1] * hh], 1)
            pts = [*pts, *P] if j and kr.random() < .45 else [*P]
            if j == n - 1 or kr.random() < .6: stroke(pts, pen); pts = []
            x_ += wd * kr.uniform(.72, .92)
        if len(pts) > 2: stroke(pts, pen)
        if kr.random() < .7: stroke([(X0 - .02, y_ + tall * 1.20), (X0 + (x_ - X0) * .5, y_ + tall * 1.14 + up * n), (x_ + .05, y_ + tall * 1.22 + up * n), (X0 + (x_ - X0) * .7, y_ + tall * 1.30 + up * n)], pen * .8)      # and the flourish under it
        for _ in range(int(kr.integers(0, 4))): a_ = kr.uniform(X0, x_) * 2 * S; b_ = (y_ + tall * kr.uniform(.8, 1.05)) * 2 * S; d.line([a_, b_, a_, b_ + kr.uniform(.03, .11) * 2 * S], fill=225, width=5)
        return np.asarray(im.resize((S, S), Image.LANCZOS)) / 255.
    crowds = {8: [((.06, .10, .15, 4, .0065, .1), FADED, .5), ((.48, .66, .15, 4, .0055), BLUE_, .75), ((.05, .74, .11, 5, .0045), RED, .7), ((.08, .30, .32, 4, .0135), INK, .95), ((.66, .12, .10, 3, .0045), INK, .85)],
              9: [((.10, .55, .20, 5, .0075), FADED, .45), ((.05, .10, .13, 5, .0050), INK, .85), ((.10, .28, .30, 4, .0125, .22), BLUE_, .93), ((.50, .74, .12, 4, .0050), INK, .9), ((.60, .07, .12, 3, .0050), GREEN_, .7)],
              10: [((.08, .60, .22, 4, .0080), INK, .55), ((.06, .16, .34, 4, .0190, .10), SILVER, .92), ((.10, .19, .30, 4, .0050, .10), INK, .88), ((.45, .70, .15, 4, .0060), BLUE_, .85), ((.08, .82, .09, 5, .0040), RED, .75)],
              11: [((.48, .10, .16, 4, .0065), FADED, .5), ((.06, .08, .13, 4, .0055), BLUE_, .65), ((.07, .34, .30, 4, .0120, .2), RED, .92), ((.40, .30, .24, 4, .0070, .05), INK, .85), ((.12, .77, .11, 6, .0045), INK, .9)]}
    for i, crowd in crowds.items():
        c, al = np.zeros((S, S, 3)), np.zeros((S, S))
        for (x_, y_, tall, n_, pen, *lean), ink, dens in crowd:
            b = signed(x_, y_, tall, n_, pen, *lean); mist = gaussian_filter(b, 5); b = np.clip(b * (.90 + .08 * noise(.8)) + mist * .45 * (rng.random((S, S)) < .30), 0, 1) * dens; o = b + al * (1 - b); c = np.where(o[..., None] > 1e-3, (np.array(ink) * b[..., None] + c * (al * (1 - b))[..., None]) / np.maximum(o, 1e-3)[..., None], np.array(ink)); al = o
        rim = np.clip(np.minimum(np.minimum(x + 1, 1 - x), np.minimum(y + 1, 1 - y)) / .05, 0, 1); put(i, c, al * rim, al * 0)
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
SKIES = {"borgata": ("umhlanga_sunrise", 1.0), "sanlorenzo": ("kloofendal_43d_clear_puresky", 1.0), "martes": ("the_sky_is_on_fire", 1.0), "minerva": ("overcast_soil_puresky", 1.0), "colosseo": ("qwantani_night_puresky", 1.0)}
def sky(place, w=2048):
    """Turns the picture so its sun stands where the plan says, takes the disc out and measures it."""
    # pictures of the sky keep less sun than there was: on a clear afternoon it gives five or six times the light of the sky, and it is warm
    name, gain = SKIES[place]; strong = {"sanlorenzo": np.array([1.5, 1.33, 1.06])}.get(place, 1.0); f = SKY / f"{name}.hdr"
    # here the sun is behind a cloud in the picture, or cut by the camera: its light, as a share of what the whole sky gives
    given = {"martes": (1.75, (1, .36, .085)), "borgata": (2.5, (1, .56, .25))}.get(place)
    if not f.exists(): f.write_bytes(urllib.request.urlopen(urllib.request.Request(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/{name}_2k.hdr", headers={"User-Agent": "asset-fetch/1.0"}), timeout=90).read())
    a = read_hdr(f); h, w = a.shape[:2]; L = a @ np.array([.2126, .7152, .0722], np.float32); up = L.copy(); up[h // 2:] = 0; y, x = np.unravel_index(gaussian_filter(up, 2).argmax(), L.shape); el = 90 - (y + .5) / h * 180
    a = bare(a, name, x)
    if place == "minerva":       # the blue hour after a storm, as in a photo of Saint Peter's square: swollen clouds, slate where they are thick, paler blue where the day still comes through. From an overcast noon come their shapes, and only those: the heaviest stand behind the palace
        x = 1889; el_ = 90 - (np.arange(h) + .5) / h * 180; az_ = np.abs((np.arange(w) - x + w / 2) % w - w / 2) / w * 360; l = np.log(a @ np.array([.2126, .7152, .0722], np.float32) + 1e-4); l = gaussian_filter(l, 1.2, mode=("nearest", "wrap")); level_ = gaussian_filter(l, (70, 330), mode=("nearest", "wrap")); d_ = l - level_; d_ = d_ / np.sqrt(gaussian_filter(d_ ** 2, (110, 700), mode=("nearest", "wrap")) + 4e-3)
        t = (.5 + .5 * np.tanh(d_ * .62 - .12))[..., None]; low = np.exp(-(np.maximum(el_, 0) / 24) ** 1.4)[:, None]; west = np.exp(-(az_ / 75) ** 2)[None]; day = (.74 + .40 * low + .60 * low * west)[..., None]      # paler along the roofs, most of all where the sun went
        a = ((np.array([.058, .062, .118]) * (1 - t) + np.array([.330, .352, .560]) * t) * day * (1 + low * west * .55)[..., None] ** np.array([1, .45, 0])).astype(np.float32)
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
    # the picture says that around a low sun the air is as red as a coal. On a road it would draw red stripes beside the golden ones of the sun itself: what lights the street has the colour of who lit it
    lit = a
    if given: lum = np.array([.2126, .7152, .0722]); c = np.array(given[1]); red = np.clip((a[..., 0] / np.maximum(a[..., 1], 1e-6) - 1.35) / 1.3, 0, 1)[..., None] * .88; lit = a * (1 - red) + (a @ lum)[..., None] * (c / (c @ lum)) * red
    # and it is as narrow as a lamp: where a hill hides the sun it would still throw hard stripes. The game has the sun: here its glow is only glow
    if given: s = h / 180 * 5.5; lit = lit.copy(); lit[:h // 2] = gaussian_filter(lit[:h // 2], (s, s, 0), mode=("nearest", "wrap", "nearest"))
    half = lambda q: q.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)); write_hdr(TMP / f"sky_{place}.hdr", a); write_hdr(TMP / f"sky_{place}_lit.hdr", half(lit)); small = half(a); write_hdr(TMP / f"sky_{place}_1k.hdr", small); basis("-file", TMP / f"sky_{place}_1k.hdr", "-hdr", "-uastc_level", 1, "-mipmap", "-mip_filter", "gaussian", "-mip_scale", 1.3, "-mip_slow", "-ktx2", "-output_file", OUT / f"sky_{place}.ktx2")  # rough surfaces reflect the smaller pictures
    up = np.sin(np.radians(90 - (np.arange(h) + .5) / h * 180)).clip(0)[:, None, None]; open_ = float(((a * up * dw).sum((0, 1))) @ np.array([.2126, .7152, .0722]))
    # the air takes the colour of the sky it stands in front of: away from the sun, and towards it
    band = (np.arange(h) > h * .40) & (np.arange(h) < h * .485); turn = np.abs((np.arange(w) - u * w + w / 2) % w - w / 2) / w * 360; haze = [[round(float(v), 4) for v in np.median(a[band][:, sel], (0, 1))] for sel in (turn > 90, turn < 40)]; haze[1] = [round(float(v * (1.05 * (.5 + .5 * c / max(E.max(), 1e-6)) if E.max() > 0 else .75)), 4) for v, c in zip(haze[1], E)]
    info = {"haze": haze, "hdri": name, "skyE": round(open_, 3), "sunE": [round(float(v) * gain, 3) for v in E], "hdriElevation": round(float(el), 1)}; (TMP / f"sky_{place}.json").write_text(json.dumps(info)); print(place, info, (OUT / f"sky_{place}.ktx2").stat().st_size // 1024, "KB")
if __name__ == "__main__":
    for a in sys.argv[1:]: {"leaves": leaves, "macro": macro, "decals": decals}[a]() if ":" not in a else sky(a.split(":")[1])
