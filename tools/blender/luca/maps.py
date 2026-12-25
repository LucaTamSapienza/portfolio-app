"""Paint the cloth in pattern space: washes, seams, stitches, ribs. Then marry it with the baked folds.
   uv run --with numpy --with pillow python maps.py cloth <blend dir> <maps dir> <out dir> [ride walk]"""
import sys, os, json
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(shape, base, seed, octaves=4):
    """Soft noise by blowing up small random grids. base: cells across."""
    r = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    amp = 1
    for o in range(octaves):
        c = base * 2 ** o
        g = np.float32(r.standard_normal((max(2, int(c * shape[0] / shape[1])) + 2, c + 2)))
        out += amp * np.asarray(Image.fromarray(g).resize((shape[1], shape[0]), Image.BICUBIC))
        amp *= .55
    return out / out.std()


def blur(a, r):
    if r < 1:
        return a
    k = np.exp(-np.arange(-3 * r, 3 * r + 1) ** 2 / (2 * r * r))
    k /= k.sum()
    p = np.pad(a, 3 * r, mode='edge')
    p = np.apply_along_axis(lambda m: np.convolve(m, k, 'valid'), 0, p)
    return np.apply_along_axis(lambda m: np.convolve(m, k, 'valid'), 1, p)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a < .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def dist_line(x, y, pts):
    """Distance from a polyline and arc length of the closest point."""
    best, arc, run = np.full(x.shape, 9., np.float32), np.zeros(x.shape, np.float32), 0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = np.hypot(x1 - x0, y1 - y0)
        t = np.clip(((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / (L * L + 1e-12), 0, 1)
        d = np.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0))
        m = d < best
        best = np.where(m, d, best)
        arc = np.where(m, run + t * L, arc)
        run += L
    return best, arc


class Cloth:
    """Height in metres, albedo, roughness for one panel, in pattern metres."""

    def __init__(self, x, y, seed):
        self.x, self.y = x, y
        self.h = np.zeros(x.shape, np.float32)
        self.wear = np.zeros(x.shape, np.float32)       # rubbed pale
        self.dark = np.zeros(x.shape, np.float32)       # caught dye, dirt
        self.thread = np.zeros(x.shape, np.float32)
        self.seed = seed

    def stitch(self, d, s, at=0., width=.0011, pitch=.0034):
        """A row of stitches at distance `at` from a line; d signed or not, s along it."""
        on = np.clip(1.2 - np.abs(d - at) / width, 0, 1) * (np.cos(s / pitch * 2 * np.pi) > -.55)
        self.h += on * .00035
        self.h -= np.exp(-((d - at) / .0022) ** 2) * .00022
        self.thread = np.maximum(self.thread, on)

    def seam(self, d, s, width=.011, raise_=.0009, pucker=.0007, side=None):
        """Folded, stitched seam: a step, little puckers across it, worn ridges and dyed valleys."""
        r = np.sin(s * 2 * np.pi / .017 + 2.2 * np.sin(s * 31 + self.seed)) * (.6 + .4 * np.sin(s * 23 + 1.7 * self.seed))
        fall = np.exp(-(d / (width * 1.1)) ** 2)
        self.h += step(width / 2 - np.abs(d), -.0008, .0008) * raise_ + r * fall * pucker
        self.wear += fall * np.clip(r, 0, 1) * .75
        self.dark += fall * np.clip(-r, 0, 1) * .35


def paint_jeans(c, half, y_hem, inner):
    """x counts from the front centre line round the outside to the back centre; negative or beyond is the inner leg."""
    x, y = c.x, c.y
    out_s, back = .47 * half, half
    inseam_b, inseam_f = half + inner * .52, -inner * .48
    side = x - out_s
    c.seam(side, y, .012, .0008, .0008)
    c.stitch(np.abs(side), y, .0062)
    for xs in (inseam_b, inseam_f):
        d = x - xs
        c.seam(d, y, .012, .0010, .0009)
        c.stitch(np.abs(d), y, .0055); c.stitch(np.abs(d), y, .0105)
    top = step(y, -.036, -.0345)
    c.h += top * .0016
    for at in (-.0035, -.0325):
        c.stitch(y, x, at)
    seat = (y > -.30)
    # centre seams, front and back, above the crotch
    for xc in (0, back):
        d = np.where(seat, x - xc, 9)
        c.seam(d, y, .012, .0010, .0008)
        c.stitch(np.abs(d), y, .0045); c.stitch(np.abs(d), y, .0098)
    # front pocket opening
    p = [(.105 * half / .54, -.036), (.125 * half / .54, -.085), (.175 * half / .54, -.120), (out_s, -.132)]
    d, s = dist_line(x, y, p)
    c.seam(d, s, .004, .0008, .0004); c.stitch(d, s, .0055); c.stitch(d, s, .0115)
    # yoke
    d, s = dist_line(x, y, [(out_s, -.062), (back, -.104)])
    m = x > out_s
    d = np.where(m, d, 9)
    c.seam(d, s, .010, .0009, .0008); c.stitch(d, s, .0040); c.stitch(d, s, .0098)
    # back pocket: a slightly tapered pentagon, its edges rubbed white
    cx = out_s + (back - out_s) * .53
    poly = [(cx - .076, -.128), (cx + .078, -.136), (cx + .070, -.268), (cx - .002, -.296), (cx - .071, -.262), (cx - .076, -.128)]
    d, s = dist_line(x, y, poly)
    inside = np.zeros(x.shape, bool)
    for (x0, y0), (x1, y1) in zip(poly[:-1], poly[1:]):
        cr = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-12) + x0)
        inside ^= cr
    sd = np.where(inside, d, -d)
    c.h += step(sd, -.0006, .0008) * .0013
    c.stitch(np.where(inside, d, 9), s, .0030); c.stitch(np.where(inside, d, 9), s, .0092)
    c.wear += np.exp(-(d / .0035) ** 2) * .8
    dt, st = dist_line(x, y, poly[:2])
    c.stitch(np.where(inside, dt, 9), st, .0145)
    c.wear += np.exp(-((x - cx) ** 2 / .055 ** 2 + (y + .20) ** 2 / .06 ** 2)) * .30       # phone and wallet
    # hem
    d = y - y_hem
    c.h += step(.0150 - d, -.0008, .0008) * .0014
    r = np.sin(x * 2 * np.pi / .019 + d * 210 + np.sin(x * 40 + c.seed))
    f = np.exp(-((d - .008) / .011) ** 2)
    c.h += r * f * .0011
    c.wear += f * np.clip(r, 0, 1) * .9 + np.exp(-(d / .003) ** 2) * 1.0
    c.stitch(d, x, .0135)
    c.dark += np.exp(-(d / .05) ** 2) * .30 * step(x, back - .30, back)                 # the back of the hem sweeps the road
    # washes: thigh and seat pale, knee paler, sides keep the blue
    L = -y_hem
    v = -y / L
    front = np.exp(-((x - out_s * .42) / .075) ** 2)
    rear = np.exp(-((x - (out_s + back) / 2 * 1.04) / .085) ** 2)
    c.wear += front * (.50 * np.exp(-((v - .28) / .16) ** 2) + .62 * np.exp(-((v - .56) / .07) ** 2))
    c.wear += rear * (.45 * np.exp(-((v - .24) / .10) ** 2) + .28 * np.exp(-((v - .75) / .15) ** 2))
    for k in range(7):                                                                   # whiskers from the crotch
        y0 = -.195 - k * .020
        d, s = dist_line(x, y, [(.0, y0 + .02), (.11, y0 - .008), (.19, y0 + .018 + .006 * k)])
        c.wear += np.exp(-(d / .0042) ** 2) * .34 * np.exp(-((x - .09) / .075) ** 2) * (.7 + .3 * np.sin(k * 2.4))
    for k in range(6):                                                                   # honeycomb behind the knee
        y0 = -(.525 + k * .017) * L
        d, s = dist_line(x, y, [(cx - .10, y0 + .012 * (-1) ** k), (cx, y0 - .008), (cx + .10, y0 + .012 * (-1) ** (k + 1))])
        c.wear += np.exp(-(d / .0040) ** 2) * .30


def paint_polo(c, part, W, hem, H, cuff_y):
    x, y = c.x, c.y
    if part in ('front', 'back'):
        rib = step(.052 - (y - hem), -.001, .001)
        c.h += rib * np.cos(x * 2 * np.pi / .0046) * .00075 + rib * .0004
        c.h -= np.exp(-((y - hem - .052) / .0020) ** 2) * .0012
        c.dark += np.exp(-((y - hem - .053) / .004) ** 2) * .8
        for e in (0, W):
            c.h -= np.exp(-((x - e) / .0020) ** 2) * .0008
            c.h += np.exp(-((np.abs(x - e) - .005) / .003) ** 2) * .0004
        if part == 'front':
            d = np.abs(x - W / 2)
            pl = step(y, H - .215, H - .213)
            c.h += pl * step(.0155 - d, -.0008, .0008) * .0013
            c.stitch(np.where(pl > .5, d, 9), y, .0135)
            c.h -= pl * np.exp(-((d - .0004) / .0010) ** 2) * .0006
            c.stitch(np.where(d < .0145, np.abs(y - (H - .211)), 9), x, .0)
    else:
        rib = step(cuff_y - y, -.001, .001)
        c.h += rib * np.cos(x * 2 * np.pi / .0040) * .00055
        c.h -= np.exp(-((y - cuff_y) / .0018) ** 2) * .0008
        d = -y                                                                          # armhole seam
        c.h -= np.exp(-(d / .0022) ** 2) * .0010
        c.h += np.exp(-((d - .006) / .0035) ** 2) * .0006
        c.wear += np.exp(-((y - cuff_y * .55) / .07) ** 2 - ((x - W * .62) / .05) ** 2) * .5    # elbow


def cloth(blend, maps, out, outfits):
    panels = json.load(open(os.path.join(blend, 'atlas_panels.json')))
    info = json.load(open(os.path.join(blend, 'patterns.json')))
    N = 2048
    H = np.zeros((N, N), np.float32)
    alb = np.zeros((N, N, 3), np.float32) + np.array([.0150, .0190, .0360])
    rough = np.full((N, N), .9, np.float32)
    waist = np.zeros((N, N), np.float32)                                  # where the shirt piles up on its band when he sits
    ji, pi = info['jeans'], info['polo']
    cell = ji['cell']
    pnames = {'jeans': ['front_l', 'back_l', 'front_r', 'back_r'], 'polo': ['front', 'back', 'sleeve_l', 'sleeve_r'], 'collar': ['collar']}
    for key, p in panels.items():
        name, q = key.split('_')
        part = pnames[name][int(q)]
        lo, hi, s = np.array(p['lo']), np.array(p['hi']), p['scale']
        w, h = (hi - lo) if not p['turn'] else (hi - lo)[::-1]
        pad = 8
        x0, y0 = int(p['at'][0] * s * N) - pad, int(p['at'][1] * s * N) - pad
        x1, y1 = int((p['at'][0] + w) * s * N) + pad, int((p['at'][1] + h) * s * N) + pad
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, N), min(y1, N)
        gx, gy = np.meshgrid((np.arange(x0, x1) + .5) / N / s - p['at'][0], (np.arange(y0, y1) + .5) / N / s - p['at'][1])
        if p['turn']:
            mx, my = gy, (hi - lo)[1] - gx
        else:
            mx, my = gx, gy
        mx, my = (mx + lo[0]).astype(np.float32), (my + lo[1]).astype(np.float32)
        c = Cloth(mx, my, len(key) + int(q) * 3.1)
        sh = mx.shape
        n1, n2 = fbm(sh, 5, int(q) + 3), fbm(sh, 60, int(q) + 11)
        if name == 'jeans':
            half, inner = ji['half'] * cell, ji['inner'] * cell
            if part.endswith('_r'):
                c.x = 2 * half - mx
            y_hem = -(ji['rows'] - 1 + len(ji['legs']['l']) - 1) * cell
            paint_jeans(c, half, y_hem, inner)
            wear = np.clip(c.wear * (.85 + .18 * n2) + .10 * n1, -.4, 1.6)
            dark = np.clip(c.dark + .06 * n2, 0, 1)
            base, pale, deep = np.array([.215, .285, .345]), np.array([.470, .520, .545]), np.array([.120, .160, .205])
            k = np.clip(wear * .62 + .16, 0, 1)[..., None]
            col = base * (1 - k) + pale * k
            col = col * (1 - dark[..., None] * .7) + deep * dark[..., None] * .7
            slub = fbm(sh, 160, 5, 1) if False else np.repeat(np.random.default_rng(9).normal(0, 1, (1, sh[1])), sh[0], 0).astype(np.float32)
            col *= (1 + .035 * slub + .03 * n2)[..., None]
            th = np.clip(c.thread, 0, 1)[..., None] * .75
            col = col * (1 - th) + np.array([.40, .335, .24]) * th
            grime = np.exp(-((my - y_hem) / .035) ** 2) * (.35 + .25 * np.clip(n1, 0, 1))
            col = col * (1 - grime[..., None] * .5) + np.array([.16, .14, .115]) * grime[..., None] * .5
            r = .88 - .05 * np.clip(wear, 0, 1)
        else:
            W = pi['half'] * cell
            if name == 'collar':
                y = my % .12
                c.h += np.cos(mx * 2 * np.pi / .0036) * .00030
                edge = np.minimum(np.abs(y - (nrow_y := .102)), 9)
                c.h += np.exp(-((edge - .004) / .003) ** 2) * .0005
            else:
                cuff_y = -(len(pi['sleeves']['l']) - 1 - pi['cuff']) * cell
                paint_polo(c, part, W, 0, (pi['rows'] - 1 + pi['up']) * cell, cuff_y)
            fuzz = fbm(sh, 220, int(q) + 21, 2)
            col = np.array([.0150, .0190, .0360]) * (1 + .08 * n1 + .07 * fuzz + .22 * np.clip(c.wear, 0, 1))[..., None]
            lint = (fbm(sh, 330, int(q) + 31, 1) > 3.3)[..., None]
            col = np.where(lint, col * 1.5, col)
            col = np.maximum(col, .012)
            r = .93 - .05 * np.clip(c.wear, 0, 1)
        c.h += n2 * (.00010 if name == 'jeans' else .00006)
        if name == 'polo' and part in ('front', 'back'):
            waist[y0:y1, x0:x1] = step(my - lo[1], .16, .09)
        H[y0:y1, x0:x1], alb[y0:y1, x0:x1], rough[y0:y1, x0:x1] = c.h, col, r
    # Rows run up the texture here; flip when writing.
    px = 1 / (N * list(panels.values())[0]['scale'])          # metres per texel
    gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * px)
    gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * px)
    gx, gy = np.clip(gx, -1.1, 1.1), np.clip(gy, -1.1, 1.1)
    cav = np.clip(1 + (H - blur(H, 3)) * 900, .55, 1.12)
    os.makedirs(out, exist_ok=True)
    Image.fromarray(np.uint8(srgb(np.clip(alb, .012, .85))[::-1] * 255 + .5)).save(f'{out}/cloth_albedo.png')
    for o in outfits:
        raw = load(f'{maps}/{o}_normal.npy')
        nb = heal(unpack(raw), raw)
        calm = 1 - .55 * waist if o == 'sit' else 1.                      # two shapes share these folds, and there they agree the least
        nb = nb * np.stack([calm, calm, np.ones((N, N))], -1) if o == 'sit' else nb
        n = np.stack([nb[..., 0] / np.maximum(nb[..., 2], .15) - gx, nb[..., 1] / np.maximum(nb[..., 2], .15) - gy, np.ones((N, N))], -1)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        Image.fromarray(np.uint8((n * .5 + .5)[::-1] * 255 + .5)).save(f'{out}/{o}_normal.png')
        ao = load(f'{maps}/{o}_ao.npy')[..., 0]
        ao = np.clip((.35 + .65 * blur(ao, 2)) * cav, .35, 1)            # cloth is thin and moves: never a black hole
        if o == 'sit':
            ao = ao + (np.maximum(blur(ao, 9), .72) - ao) * .75 * waist
        orm = np.stack([ao, np.clip(rough, 0, 1), np.zeros((N, N))], -1)
        Image.fromarray(np.uint8(orm[::-1] * 255 + .5)).save(f'{out}/{o}_orm.png')
        print('CLOTH', o, 'ao', ao.mean().round(3))


def load(f):
    return np.load(f).astype(np.float32)


def write(out, name, alb=None, nrm=None, orm=None):
    os.makedirs(out, exist_ok=True)
    if alb is not None:
        Image.fromarray(np.uint8(srgb(np.clip(alb, .02, .85))[::-1] * 255 + .5)).save(f'{out}/{name}_albedo.png')
    if nrm is not None:
        Image.fromarray(np.uint8(np.clip(nrm * .5 + .5, 0, 1)[::-1] * 255 + .5)).save(f'{out}/{name}_normal.png')
    if orm is not None:
        Image.fromarray(np.uint8(np.clip(orm, 0, 1)[::-1] * 255 + .5)).save(f'{out}/{name}_orm.png')
    print('PAINTED', name)


def unpack(n):
    n = n[..., :3] * 2 - 1
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)


def heal(n, raw):
    """Where the bake found nothing, or shimmers from one texel to the next, take the direction of the healthy cloth around."""
    flat = (n[..., 2] < .42) | (np.linalg.norm(raw[..., :3] * 2 - 1, axis=2) < .55)
    mean = np.stack([blur(n[..., i], 4) for i in range(3)], -1)
    shake = blur(((n - mean) ** 2).sum(-1), 4)
    ok = (~flat & (shake < .055)).astype(np.float32)
    out, left = n * ok[..., None], ok.copy()
    done = np.where(ok[..., None] > 0, n, 0)
    for r in (3, 6, 12, 24, 48):
        w = blur(ok, r)
        fill = np.stack([blur(out[..., i], r) for i in range(3)], -1) / np.maximum(w, 1e-4)[..., None]
        take = (left < .5) & (w > .12)
        done[take] = fill[take]
        left[take] = 1
    done[left < .5] = [0, 0, 1]
    # no visible border between what was kept and what was filled
    soft = blur(ok, 2)[..., None]
    calm = np.stack([blur(done[..., i], 2) for i in range(3)], -1)
    done = done * soft + calm * (1 - soft)
    print('HEALED', round(float(1 - ok.mean()), 3))
    return done / np.maximum(np.linalg.norm(done, axis=2, keepdims=True), 1e-6)


def with_height(n, H, px, limit=1.1):
    gx = np.clip((np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * px), -limit, limit)
    gy = np.clip((np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * px), -limit, limit)
    z = np.maximum(n[..., 2], .15)
    m = np.stack([n[..., 0] / z - gx, n[..., 1] / z - gy, np.ones(H.shape)], -1)
    return m / np.linalg.norm(m, axis=2, keepdims=True)


def ridges(n, r):
    """Convex places rub first: divergence of the normal, blurred. Positive on ridges."""
    d = (np.roll(n[..., 0], -1, 1) - np.roll(n[..., 0], 1, 1)) + (np.roll(n[..., 1], -1, 0) - np.roll(n[..., 1], 1, 0))
    d = blur(d, r)
    return d / (np.abs(d).std() * 3 + 1e-6)


def mix(a, b, k):
    k = np.clip(k, 0, 1)[..., None]
    return a * (1 - k) + np.array(b) * k


def backpack(blend, maps, out):
    panels = json.load(open(os.path.join(blend, 'atlas_pack.json')))
    n, ao = unpack(load(f'{maps}/pack_normal.npy')), load(f'{maps}/pack_ao.npy')[..., 0]
    N = n.shape[0]
    H = np.zeros((N, N), np.float32)
    alb = np.zeros((N, N, 3), np.float32) + .026
    rough = np.full((N, N), .62, np.float32)
    r = np.random.default_rng(4)
    for q, p in panels.items():
        s = p['scale']
        lo, hi = np.array(p['lo']), np.array(p['hi'])
        w, h = hi - lo
        x0, y0 = max(int(p['at'][0] * s * N) - 8, 0), max(int(p['at'][1] * s * N) - 8, 0)
        x1, y1 = min(int((p['at'][0] + w) * s * N) + 8, N), min(int((p['at'][1] + h) * s * N) + 8, N)
        x, y = np.meshgrid((np.arange(x0, x1) + .5) / N / s - p['at'][0], (np.arange(y0, y1) + .5) / N / s - p['at'][1])
        c = Cloth(x.astype(np.float32), y.astype(np.float32), int(q))
        sh = x.shape
        big, fine = fbm(sh, 4, 40 + int(q)), fbm(sh, 70, 50 + int(q))
        if q == '0':
            c.stitch(y, x, h - .0135); c.stitch(y, x, h - .0185)
            c.stitch(y, x, 4 * .0085 + .0060); c.stitch(y, x, 4 * .0085 + .0105)
            dust = np.exp(-y / .06) * .55
            c.h += step(4 * .0085 - y, -.0006, .0006) * .0006
        elif q == '2':
            e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
            al = np.where(np.minimum(x, w - x) < np.minimum(y, h - y), y, x)
            c.stitch(e, al, .0050); c.stitch(e, al, .0088)
            ru = np.sin(al * 2 * np.pi / .021 + np.sin(al * 50)) * np.exp(-((e - .002) / .008) ** 2)
            c.h += ru * .0006
            dust = np.exp(-y / .05) * .50
        else:
            dust = np.full(sh, .45)
        rub = np.clip(ridges(n[y0:y1, x0:x1], 3), -1, 1.5)
        dust = np.clip(dust * (.7 + .5 * big) + .05 * fine + .05, 0, 1)
        col = np.zeros((*sh, 3)) + np.array([.0205, .0208, .0222])
        col = mix(col, [.050, .050, .052], np.clip(rub, 0, 1) * .22 + np.clip(big, 0, 1) * .03)
        col = mix(col, [.095, .083, .068], dust * dust * .22)            # street dust, only where it settles
        col = mix(col, [.050, .050, .052], np.clip(c.thread, 0, 1) * .8)
        for _ in range(int(70 if q == '0' else 22)):                # somebody sheds in here: pale cat hairs
            cx = r.uniform(.22, .68) if q == '0' else r.uniform(0, w)
            cy = h - abs(r.normal(0, .055)) if q == '0' else h - abs(r.normal(0, .09))
            a, L, k = r.uniform(0, 6.28), r.uniform(.004, .012), r.normal(0, 90)
            t = np.linspace(0, L, 60)
            hx = cx + np.cumsum(np.cos(a + k * t)) * L / 60
            hy = cy + np.cumsum(np.sin(a + k * t)) * L / 60
            i, j = np.int32((hx + p['at'][0]) * s * N) - x0, np.int32((hy + p['at'][1]) * s * N) - y0
            ok = (i >= 0) & (i < sh[1]) & (j >= 0) & (j < sh[0])
            col[j[ok], i[ok]] = col[j[ok], i[ok]] * .72 + np.array([.30, .27, .23]) * .28 * r.uniform(.3, 1)
        if name == 'polo' and part in ('front', 'back'):
            waist[y0:y1, x0:x1] = step(my - lo[1], .16, .09)
        H[y0:y1, x0:x1], alb[y0:y1, x0:x1] = c.h + fine * .00005, col
        rough[y0:y1, x0:x1] = .56 + dust * .22 - np.clip(rub, 0, 1) * .06
    px = 1 / (N * panels['0']['scale'])
    write(out, 'pack', alb, with_height(n, H, px), np.stack([np.clip(ao, 0, 1), rough, np.zeros((N, N))], -1))


def shoes(maps, out):
    n, ao = unpack(load(f'{maps}/shoe_normal.npy')), load(f'{maps}/shoe_ao.npy')[..., 0]
    N = n.shape[0]
    n[: int(.459 * N)] = np.where((np.arange(int(.459 * N)) / N > .22)[:, None, None] & (np.arange(int(.459 * N)) / N < .399)[:, None, None], n[: int(.459 * N)], [0, 0, 1])
    u, v = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N)
    rub = np.clip(ridges(n, 2), -1.5, 1.5)
    big, fine = fbm((N, N), 7, 1), fbm((N, N), 90, 2)
    alb = np.zeros((N, N, 3)) + np.array([.615, .598, .555])
    rough = np.full((N, N), .50)
    H = np.zeros((N, N), np.float32)
    up = v > .459
    t = np.clip((v - .462) / .536, 0, 1)
    crease = np.clip(-rub, 0, 1)
    alb = np.where(up[..., None], mix(alb, [.42, .38, .32], crease * .55), alb)
    grime = np.clip(np.exp(-t / .10) * .55 + np.clip(big + .3, 0, 1) * .16 + np.clip(fbm((N, N), 30, 8), 0, 1) * .14 + np.clip(.85 - ao, 0, 1) * .8, 0, 1) * up
    alb = mix(alb, [.33, .295, .245], grime * .75)
    toe = np.exp(-(np.minimum(u, 1 - u) / .06) ** 2) * up
    for k in range(3):                                                        # perforations on the toe box
        for i in range(-5, 6):
            hx, hy = (i * .0085 * (1 + k * .1)) % 1, .462 + .536 * (.60 + .045 * k)
            d = np.hypot(np.minimum(np.abs(u - hx), 1 - np.abs(u - hx)) * 1.0, (v - hy) * .55)
            m = np.clip(1.5 - d / .0014, 0, 1)
            alb = mix(alb, [.10, .09, .08], m * .8)
    sole = (v > .22) & (v < .399)
    q = np.clip((v - .222) / .174, 0, 1)
    scuff = np.clip(fbm((N, N), 24, 5) - .9, 0, 1) * 1.1 + np.clip(fine - 1.4, 0, 1) * .6
    alb = np.where(sole[..., None], mix(mix(np.zeros((N, N, 3)) + np.array([.60, .575, .515]), [.24, .215, .185], scuff * .8), [.20, .18, .155], np.exp(-q / .30) * .7), alb)
    rough = np.where(sole, .62, rough)
    bottom = (v < .218) & (u < .51)
    alb = np.where(bottom[..., None], np.array([.23, .215, .19]) * (1 + .15 * fine[..., None]), alb)
    H += bottom * (np.sin(u * 420) > .2) * .0012
    lin = (v > .40) & (v < .459)
    alb = np.where(lin[..., None], np.array([.50, .49, .465]), alb)
    small = (v < .218) & (u > .51)
    lace = small & (u > .69) & (u < .85)
    H += lace * np.sin((u + v) * 900) * .00012
    alb = np.where(small[..., None], np.array([.64, .625, .59]) * (1 + .05 * fine[..., None]), alb)
    sock = small & (u > .85)
    H += sock * np.cos((u - .86) / .136 * 2 * np.pi * 48) * .0004
    rough = np.where(small | lin, .88, rough) + grime * .25 + scuff * .1 * sole
    write(out, 'sneaker', alb, with_height(n, H, .0006, .5), np.stack([ao, rough, np.zeros((N, N))], -1))


def helmet(out):
    """Ivory shell gone a little yellow, polar layout (crown in the middle, rim outside): hairline scratches that hold dirt,
    a few chips near the rim, road film thicker towards the bottom, duller where hands and the top case rub."""
    N = 1024
    r = np.random.default_rng(12)
    u, v = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N)
    big, mid, fine = fbm((N, N), 6, 1), fbm((N, N), 26, 3), fbm((N, N), 140, 2)
    rad = np.hypot(u - .5, v - .5) * 2
    scr = np.zeros((N, N), np.float32)
    for _ in range(210):
        x, y, a, L = r.uniform(.05, .95), r.uniform(.05, .95), r.uniform(0, 6.28), r.exponential(.026) + .004
        t = np.linspace(0, 1, int(L * N * 2) + 2)
        i, j = np.int32((x + np.cos(a) * L * t) * N) % N, np.int32((y + np.sin(a) * L * t + .15 * L * t * t) * N) % N
        scr[j, i] = np.maximum(scr[j, i], r.uniform(.10, .75) * np.sin(np.pi * t) ** .5)
    chip = np.zeros((N, N))
    for _ in range(16):
        a, d, w = r.uniform(0, 6.28), r.uniform(.80, .97), r.uniform(.0018, .0050)
        x, y = .5 + np.cos(a) * d / 2, .5 + np.sin(a) * d / 2
        chip = np.maximum(chip, step(-np.hypot((u - x) * r.uniform(.6, 1.4), v - y) - .0035 * (fine - .5), -w, -w * .7))
    film = np.clip(.10 + .20 * big * mid * 2 + .42 * step(rad, .70, 1.02) * (.5 + .8 * mid), 0, 1)
    col = np.zeros((N, N, 3)) + np.array([.700, .632, .498])
    col = mix(col, [.640, .545, .385], .35 * big)                       # the sun yellows it unevenly
    col = mix(col, [.250, .215, .165], film * .42)
    col = mix(col, [.210, .185, .150], scr * .45)
    col = mix(col, [.075, .072, .070], chip)
    rough = np.clip(.27 + film * .32 + .05 * big + .02 * fine + scr * .12 + chip * .3, 0, 1)
    write(out, 'helmet', col, None, np.stack([np.ones((N, N)), rough, np.zeros((N, N))], -1))


def skin(maps, out):
    c = load(f'{maps}/body_skin.npy')
    N = c.shape[0]
    pores = fbm((N, N), 300, 3, 2)
    lum = c.mean(2, keepdims=True)
    c = lum + (c - lum) * .92
    c = c * np.array([.86, .84, .86]) * (1 + .03 * pores[..., None])       # a bit of sun, less studio peach
    hair_ = np.clip(1 - lum[..., 0] / .06, 0, 1)
    write(out, 'skin', c, None, np.stack([np.ones((N, N)), .50 + .05 * pores + .25 * hair_, np.zeros((N, N))], -1))


def eye(out):
    N = 256
    u, v = np.meshgrid((np.arange(N) + .5) / N * 2 - 1, (np.arange(N) + .5) / N * 2 - 1)
    r, a = np.hypot(u, v), np.arctan2(v, u)
    col = np.zeros((N, N, 3)) + np.array([.52, .47, .43])
    col = mix(col, [.50, .25, .20], np.clip((r - .42) / .5, 0, 1) * .5)
    iris = step(.31 - r, 0, .02)
    fib = .75 + .25 * np.sin(a * 41 + np.sin(a * 13) * 2)
    ic = np.array([.105, .055, .026]) * (fib * (.6 + .9 * step(.26 - r, 0, .16)))[..., None]
    ic = ic * (1 - .7 * step(r, .25, .31)[..., None])
    col = col * (1 - iris[..., None]) + ic * iris[..., None]
    col = mix(col, [.02, .02, .02], step(.125 - r, 0, .02))
    write(out, 'eye', col)


if __name__ == '__main__':
    kind = sys.argv[1]
    if kind == 'cloth':
        cloth(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:] or ['ride', 'walk'])
    if kind == 'pack':
        backpack(sys.argv[2], sys.argv[3], sys.argv[4])
    if kind == 'props':
        backpack(sys.argv[2], sys.argv[3], sys.argv[4])
        shoes(sys.argv[3], sys.argv[4])
        helmet(sys.argv[4])
        eye(sys.argv[4])
        skin(sys.argv[3], sys.argv[4])
