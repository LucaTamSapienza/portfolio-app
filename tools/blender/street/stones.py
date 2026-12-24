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
    """Leucitite cubes of 12 cm, in courses that a kneeling man kept straight by eye. Dark joints of sand and dirt,
    heads worn round and smooth by a century of wheels."""
    rng = np.random.default_rng(7); N = round(size / .12); c = size / N; P, info = [], []
    bow = lambda x, r: np.sin(x / size * 2 * np.pi + r) * .010        # courses are never dead straight
    for r in range(N):
        off = .5 * (r % 2) + rng.normal(0, .05); wd = rng.uniform(.88, 1.12, N); wd *= N / wd.sum(); x = np.cumsum(wd) - wd / 2
        for q in range(N): X = ((x[q] + off) * c) % size; P.append((X, (r + .5) * c + bow(X, 1.3) + rng.normal(0, .0025))); info.append((wd[q] * c / 2, c / 2 * rng.uniform(.93, 1.0), rng.normal(0, .045), rng.normal(), rng.normal(), rng.normal(0, 1, 2), rng.random()))
    P = np.array(P); big = np.concatenate([P + [i * size, j * size] for i in (-1, 0, 1) for j in (-1, 0, 1)]); hw, hh, rot, tone, lift, tilt, wear = (np.array([q[k] for q in info]) for k in range(7))
    g = (np.arange(n) + .5) * size / n; wob = np.dstack([noise(n, rng, 1.1, 12, 300), noise(n, rng, 1.1, 12, 300)]) * .0014; yy, xx = np.meshgrid(g, g, indexing="ij"); Q = np.dstack([xx, yy]) + wob; _, k = cKDTree(big).query(Q.reshape(-1, 2), k=4, workers=4)
    best = np.full(n * n, 9.0); who = np.zeros(n * n, int); loc = np.zeros((n * n, 2))
    for j in range(4):       # a pixel belongs to the stone it is deepest in
        i = k[:, j] % len(P); d = Q.reshape(-1, 2) - big[k[:, j]]; cs, sn = np.cos(rot[i]), np.sin(rot[i]); u, v = d[:, 0] * cs + d[:, 1] * sn, -d[:, 0] * sn + d[:, 1] * cs; a, b = hw[i] - .0032, hh[i] - .0032; rad = .016; qx, qy = np.abs(u) - a + rad, np.abs(v) - b + rad; sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad; m = sd < best; best = np.where(m, sd, best); who = np.where(m, i, who); loc[m] = np.stack([u / a, v / b], 1)[m]
    sd = best.reshape(n, n); w = who.reshape(n, n); u, v = loc[:, 0].reshape(n, n), loc[:, 1].reshape(n, n); fine, grit, mid = noise(n, rng, .6, 60), noise(n, rng, .2, 200), noise(n, rng, 1.6, 8, 200)
    ins = np.clip(-sd / .015, 0, 1); dome = 1 - (1 - ins) ** 2.4; head = .012 * dome + .0016 * lift[w] + .0014 * (tilt[w, 0] * u + tilt[w, 1] * v) + .0011 * mid * (.4 + wear[w]) + .00025 * fine; joint = .0016 * mid + .0006 * grit - .001; st = np.clip(-sd / .0022 + .3, 0, 1); h = joint * (1 - st) + np.maximum(head, joint) * st
    base = np.array([.098, .098, .103]) * (1 + .20 * tone[w])[..., None]; warm = np.clip(wear[w] - .80, 0, 1)[..., None] * 4; base = base * (1 - warm * .5) + np.array([.125, .105, .085]) * warm * .5; polish = np.clip(1.2 - np.hypot(u, v), 0, 1); col = base * (1 + .16 * fine + .10 * mid + .30 * polish)[..., None]
    speck = np.clip(noise(n, rng, .1, 250) - 2.1, 0, 1)[..., None]; col = col + speck * .10; dirt = np.array([.050, .043, .034]) * (1 + .25 * grit)[..., None]; rim = np.clip(1 - ins * 1.6, 0, 1)[..., None] * .55
    col = (col * (1 - rim) + dirt * rim) * st[..., None] + dirt * (1 - st[..., None]); rough = np.clip(.93 - st * (.34 * polish + .12 * ins) + .03 * fine, .3, 1); return np.clip(col, .02, .6).astype("f4"), normal(gaussian_filter(h, .6, mode="wrap"), size).astype("f4"), rough.astype("f4"), h.astype("f4")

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
