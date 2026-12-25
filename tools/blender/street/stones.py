"""Stone surfaces drawn here, because nobody photographs them the way Rome lays them.
Each function returns linear colour, normal (0..1, green up), roughness and height for a square tile of `size` metres."""
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

def noise(n, rng, p, lo=1, hi=1e9):
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]) * n; s = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** -p, 0); x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * s).real; return x / x.std()
def normal(h, size):
    """h in metres."""
    k = h.shape[0] / size / 2; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([-gx, gy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2)[..., None] * .5 + .5

def sampietrini(n, size):
    """Leucitite cubes of 12 cm, in courses that a kneeling man kept straight by eye. Each was split by hand and sat down in the sand on its own:
    no two are as wide, hardly one lies flat, and a century of wheels has worn the heads smooth and the edges round.
    Four courses make a hand of cards, with a straight joint between two hands: the game deals them in any order (street/ground.ts)."""
    rng = np.random.default_rng(7); N = round(size / .12); c = size / N; H = 4; P, info, last = [], [], None
    tall = rng.uniform(.88, 1.12, (N // H, H)); tall = (tall * H / tall.sum(1, keepdims=True)).ravel() * c; y = np.cumsum(tall) - tall / 2
    for r in range(N):
        # of many ways to cut a course, the one whose joints fall furthest from the joints of the course before
        best = -1
        for _ in range(60):
            wd = np.clip(rng.normal(1, .13, N), .74, 1.32); wd *= N / wd.sum(); x = np.cumsum(wd) + rng.random(); far = 9 if last is None else np.abs((x[:, None] - last[None] + N / 2) % N - N / 2).min(1); score = np.minimum(far, .3).mean()
            if score > best: best, keep = score, (wd, x)
        wd, last = keep
        for q in range(N): P.append((((last[q] - wd[q] / 2) * c) % size, y[r])); info.append((wd[q] * c / 2, tall[r] / 2, np.clip(rng.normal(0, .028), -.06, .06), *rng.normal(size=2), *np.clip(rng.standard_t(4, 2), -3, 3), rng.random(), *np.clip(rng.normal(0, .055, 2), -.12, .12), rng.random(), rng.integers(4), rng.uniform(.009, .021)))
    P = np.array(P); big = np.concatenate([P + [i * size, j * size] for i in (-1, 0, 1) for j in (-1, 0, 1)]); hw, hh, rot, tone, lift, tu, tv, wear, ku, kv, luck, side, rad = np.array(info).T
    g = (np.arange(n) + .5) * size / n; wob = np.dstack([noise(n, rng, 1.1, 14, 420), noise(n, rng, 1.1, 14, 420)]) * .0013; yy, xx = np.meshgrid(g, g, indexing="ij"); Q = (np.dstack([xx, yy]) + wob).reshape(-1, 2); _, k = cKDTree(big).query(Q, k=6, workers=4)
    deep = np.full(n * n, 9.0); who = np.zeros(n * n, int); loc = np.zeros((n * n, 2))
    for j in range(6):       # a pixel belongs to the stone it is deepest in
        i = k[:, j] % len(P); d = Q - big[k[:, j]]; cs, sn = np.cos(rot[i]), np.sin(rot[i]); u, v = d[:, 0] * cs + d[:, 1] * sn, -d[:, 0] * sn + d[:, 1] * cs; U, V = u / hw[i], v / hh[i]
        a, b = hw[i] * (1 + kv[i] * V) - .0036, hh[i] * (1 + ku[i] * U) - .0036; b = np.minimum(b, tall[i // N] / 2 - .0022); e = rad[i]; qx, qy = np.abs(u) - a + e, np.abs(v) - b + e; sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - e
        m = sd < deep; deep[m], who[m], loc[m] = sd[m], i[m], np.stack([U, V], 1)[m]
    sd, w = deep.reshape(n, n), who.reshape(n, n); U, V = np.clip(loc[:, 0], -1, 1).reshape(n, n), np.clip(loc[:, 1], -1, 1).reshape(n, n); fine, grit, mid, slow = noise(n, rng, .6, 60), noise(n, rng, .2, 200), noise(n, rng, 1.5, 24, 300), noise(n, rng, 1.8, 2, 40)
    ins = np.clip(-sd / .011, 0, 1); round_ = 1 - (1 - ins) ** 2.3; su, sv = np.array([1, 1, -1, -1])[side.astype(int)], np.array([1, -1, 1, -1])[side.astype(int)]
    broken = np.where(luck[w] < .22, np.clip((su[w] * U + sv[w] * V - 1.12 + .16 * mid) / .35, 0, 1), 0); pits = np.clip(noise(n, rng, .5, 90) - 1.7, 0, 1) * (wear[w] < .4)
    head = .0098 * round_ + .0020 * (1 - U * U) * (1 - V * V) + .0014 * lift[w] + .0021 * (tu[w] * U + tv[w] * V) + .0006 * mid * (.4 + 1.6 * wear[w] ** 2) + .00012 * fine - .0055 * broken - .0014 * pits
    joint = -.0026 + .0016 * slow + .0010 * mid + .0004 * grit; st = np.clip(-sd / .0022 + .3, 0, 1); h = joint * (1 - st) + np.maximum(head, joint) * st
    base = np.array([.098, .098, .103]) * np.exp(.17 * tone[w])[..., None]; kin = rng.random(len(P))[w][..., None]; base = np.where(kin < .06, base * 1.32, np.where(kin < .18, base * [1.09, 1.0, .89], np.where(kin < .28, base * [.80, .81, .85], base)))
    top = np.clip(1.15 - np.hypot(U, V), 0, 1); col = base * (1 + .13 * fine + .11 * mid + .09 * slow + .22 * top + .25 * broken)[..., None] * (1 - .35 * pits)[..., None]
    speck = np.clip(noise(n, rng, .1, 250) - 2.1, 0, 1)[..., None]; col = col + speck * .09; dirt = np.array([.047, .041, .033]) * (1 + .22 * grit + .12 * slow)[..., None]; rim = np.clip(1 - ins * 1.5, 0, 1)[..., None] * .5
    col = (col * (1 - rim) + dirt * rim) * st[..., None] + dirt * (1 - st[..., None]); rough = np.clip(.93 - st * (.34 * top + .12 * ins) + .03 * fine, .3, 1); print("stones", np.percentile(h, [.5, 5, 25, 50, 95, 99.5]).round(4))
    return np.clip(col, .02, .6).astype("f4"), normal(gaussian_filter(h, .6, mode="wrap"), size).astype("f4"), rough.astype("f4"), h.astype("f4")

def courses(n, size, rows, cols, gap, rad, rng, jit=.06, hand=.0012, vary=.0):
    """Blocks in straight courses: distance inside the block (metres, negative inside), number of the block, place in it."""
    ch, cw = size / rows, size / cols; g = (np.arange(n) + .5) * size / n; xx, yy = np.meshgrid(g, g); xx = xx + noise(n, rng, 1.2, 6, 250) * hand; yy = yy + noise(n, rng, 1.2, 4, 250) * hand; r = np.floor(yy / ch).astype(int) % rows; off = (np.arange(rows) % 2) * .5 + rng.normal(0, jit, rows)
    cut = np.cumsum(np.clip(rng.normal(1, vary, (rows, cols)), .5, 1.6), 1); cut = np.concatenate([np.zeros((rows, 1)), cut / cut[:, -1:] * cols], 1); t = (xx / cw - off[r]) % cols; c = np.clip((t[..., None] >= cut[r][..., 1:]).sum(-1), 0, cols - 1); a, b = np.take_along_axis(cut[r], c[..., None], -1)[..., 0], np.take_along_axis(cut[r], c[..., None] + 1, -1)[..., 0]
    u, v = (t - (a + b) / 2) * cw, (yy / ch - np.floor(yy / ch) - .5) * ch; hx, hy = (b - a) * cw / 2 - gap / 2, ch / 2 - gap / 2; qx, qy = np.abs(u) - hx + rad, np.abs(v) - hy + rad; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad, r * cols + c, u / hx, v / hy

def laterizio(n, size):
    """Thin Roman bricks, 5.5 cm with a centimetre of lime between them, some burnt, some pale."""
    rng = np.random.default_rng(3); rows = round(size / .066); cols = round(size / .27); sd, w, u, v = courses(n, size, rows, cols, .010, .003, rng, .05, .0011); m = rows * cols; tone, hue, lift = rng.normal(size=m), rng.random(m), rng.normal(size=m); fine, mid = noise(n, rng, .7, 40), noise(n, rng, 1.5, 6, 200); st = np.clip(-sd / .0016 + .4, 0, 1)
    A, B, D = np.array([.36, .165, .085]), np.array([.46, .27, .15]), np.array([.20, .085, .055]); k = hue[w][..., None]; col = np.where(k < .55, A, np.where(k < .88, B, D)) * (1 + .13 * tone[w] + .10 * fine + .10 * mid)[..., None]; lime = np.array([.36, .325, .265]) * (1 + .12 * fine + .14 * mid)[..., None]; col = col * st[..., None] + lime * (1 - st[..., None])
    h = np.where(st > .5, .0035 + .0007 * lift[w] + .0005 * mid + .0002 * fine, 0) * st + (1 - st) * (.0004 * mid + .0003 * fine); return np.clip(col, .02, .8).astype("f4"), normal(gaussian_filter(h, .7, mode="wrap"), size).astype("f4"), np.clip(.9 + .03 * fine, 0, 1).astype("f4"), h.astype("f4")

def tufo(n, size):
    """Blocks of yellow and brown tuff, soft enough that a century rounds every edge and pits every face."""
    rng = np.random.default_rng(9); rows = round(size / .28); cols = round(size / .54); sd, w, u, v = courses(n, size, rows, cols, .016, .022, rng, .12, .004, .16); m = rows * cols; tone, hue, lift = rng.normal(size=m), rng.random(m), rng.normal(size=m); fine, mid = noise(n, rng, .7, 30), noise(n, rng, 1.6, 4, 200); pits = np.clip(noise(n, rng, .7, 30, 160) - 1.35, 0, 1); st = np.clip(-sd / .006 + .3, 0, 1); ins = np.clip(-sd / .05, 0, 1)
    A, B = np.array([.35, .235, .115]), np.array([.235, .145, .080]); k = np.clip(hue[w] + .12 * mid, 0, 1)[..., None]; col = (A * (1 - k) + B * k) * (1 + .13 * tone[w] + .09 * fine + .13 * mid)[..., None] * (1 - .45 * pits)[..., None]; lime = np.array([.29, .25, .19]) * (1 + .14 * fine + .16 * mid)[..., None]; col = col * st[..., None] + lime * (1 - st[..., None])
    h = st * (.012 * (1 - (1 - ins) ** 2) + .003 * lift[w] + .0022 * mid + .0005 * fine - .006 * pits) + (1 - st) * (.001 * mid); return np.clip(col, .02, .8).astype("f4"), normal(gaussian_filter(h, .7, mode="wrap"), size).astype("f4"), np.clip(.93 + .02 * fine, 0, 1).astype("f4"), h.astype("f4")

def travertino(n, size):
    """The travertine of Tivoli, sawn along its layers as they put it on every public building of Rome: beds as straight as shelves laid down by hot springs,
    a finger or two each, and in some of them the rows of holes that reeds left when they rotted. Not the wavy one of kitchens."""
    from scipy.ndimage import map_coordinates
    rng = np.random.default_rng(21); fx = np.fft.fftfreq(n, size / n)[None]; fy = np.fft.fftfreq(n, size / n)[:, None]
    def beds(sx, sy):        # noise as long as `sx` and as tall as `sy`, in metres
        s = np.exp(-19.7 * ((fx * sx) ** 2 + (fy * sy) ** 2)); s[0, 0] = 0; x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * s).real; return x / x.std()
    fine, grit, mid, slow = noise(n, rng, .5, 60), noise(n, rng, .15, 160), noise(n, rng, 1.15, 14, 260), noise(n, rng, 1.7, 1, 16)
    lay = .60 * beds(.085, .0062) + .50 * beds(.17, .015) + .42 * beds(.30, .040) + .40 * beds(.034, .0032); lay = lay / lay.std() + .55 * mid; lay /= lay.std()
    small, big = beds(.0085, .0024) + .32 * beds(.0034, .0026), beds(.021, .0044) + .30 * beds(.0062, .0040); small /= small.std(); big /= big.std(); rich = beds(.24, .013) * .75 + beds(.45, .045) * .75; rich /= rich.std(); few = beds(.16, .10)
    cut = lambda q, t, w: (lambda k: k * k * (3 - 2 * k))(np.clip((q - t) / w, 0, 1)); hole = np.maximum(cut(small + .60 * rich + .2 * few, 2.12, .55), cut(big + .46 * rich + .15 * few, 2.52, .6)); shut = np.clip((beds(.05, .03) - .55) / .3, 0, 1)      # some were filled with lime by the mason
    bend = (beds(.30, .22) * .0026 + beds(.055, .045) * .0011 + beds(.012, .012) * .0005) * n / size; yy, xx = np.mgrid[:n, :n].astype(float); warp = lambda a: map_coordinates(a, [yy + bend, xx], order=1, mode="grid-wrap"); lay, hole, shut = warp(lay), warp(hole), warp(shut); open_ = hole * (1 - .85 * shut); near = gaussian_filter(open_, 3.2, mode="wrap")
    col = np.array([.66, .592, .488]) * np.exp(-np.clip(lay, -1.8, 2.6)[..., None] * np.array([.046, .057, .078])) * (1 + .030 * fine + .022 * grit + .035 * slow + .028 * mid)[..., None] * (1 - .5 * near)[..., None]
    col = col * (1 - open_[..., None]) + np.array([.125, .098, .066]) * (1 + .25 * fine)[..., None] * open_[..., None]; lime = np.clip(hole * shut * 1.4, 0, 1)[..., None] * .7; col = col * (1 - lime) + np.array([.69, .65, .57]) * lime
    h = -.00016 * lay + .00009 * fine + .00005 * grit - .0042 * open_; print("travertino: holes", round(float((open_ > .5).mean()) * 100, 2), "%"); rough = np.clip(.68 + .26 * open_ + .03 * fine + .02 * lay, .4, 1)
    return np.clip(col, .02, .85).astype("f4"), normal(gaussian_filter(h, .55, mode="wrap"), size).astype("f4"), rough.astype("f4"), h.astype("f4")
