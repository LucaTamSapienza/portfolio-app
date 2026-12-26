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
        c = base * 2**o
        g = np.float32(r.standard_normal((max(2, int(c * shape[0] / shape[1])) + 2, c + 2)))
        out += amp * np.asarray(Image.fromarray(g).resize((shape[1], shape[0]), Image.BICUBIC))
        amp *= 0.55
    return out / out.std()


def blur(a, r):
    if r < 1:
        return a
    k = np.exp(-(np.arange(-3 * r, 3 * r + 1) ** 2) / (2 * r * r))
    k /= k.sum()
    p = np.pad(a, 3 * r, mode="edge")
    p = np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), 0, p)
    return np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), 1, p)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a < 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def dist_line(x, y, pts):
    """Distance from a polyline and arc length of the closest point."""
    best, arc, run = np.full(x.shape, 9.0, np.float32), np.zeros(x.shape, np.float32), 0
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
        self.wear = np.zeros(x.shape, np.float32)  # rubbed pale
        self.dark = np.zeros(x.shape, np.float32)  # caught dye, dirt
        self.thread = np.zeros(x.shape, np.float32)
        self.seed = seed

    def stitch(self, d, s, at=0.0, width=0.0011, pitch=0.0034):
        """A row of stitches at distance `at` from a line; d signed or not, s along it."""
        on = np.clip(1.2 - np.abs(d - at) / width, 0, 1) * (np.cos(s / pitch * 2 * np.pi) > -0.55)
        self.h += on * 0.00035
        self.h -= np.exp(-(((d - at) / 0.0022) ** 2)) * 0.00022
        self.thread = np.maximum(self.thread, on)

    def seam(self, d, s, width=0.011, raise_=0.0009, pucker=0.0007, side=None):
        """Folded, stitched seam: a step, little puckers across it, worn ridges and dyed valleys."""
        r = np.sin(s * 2 * np.pi / 0.017 + 2.2 * np.sin(s * 31 + self.seed)) * (0.6 + 0.4 * np.sin(s * 23 + 1.7 * self.seed))
        fall = np.exp(-((d / (width * 1.1)) ** 2))
        self.h += step(width / 2 - np.abs(d), -0.0008, 0.0008) * raise_ + r * fall * pucker
        self.wear += fall * np.clip(r, 0, 1) * 0.75
        self.dark += fall * np.clip(-r, 0, 1) * 0.35


def paint_jeans(c, half, y_hem, inner):
    """x counts from the front centre line round the outside to the back centre; negative or beyond is the inner leg."""
    x, y = c.x, c.y
    out_s, back = 0.47 * half, half
    inseam_b, inseam_f = half + inner * 0.52, -inner * 0.48
    side = x - out_s
    c.seam(side, y, 0.012, 0.0008, 0.0008)
    c.stitch(np.abs(side), y, 0.0062)
    for xs in (inseam_b, inseam_f):
        d = x - xs
        c.seam(d, y, 0.012, 0.0010, 0.0009)
        c.stitch(np.abs(d), y, 0.0055)
        c.stitch(np.abs(d), y, 0.0105)
    top = step(y, -0.036, -0.0345)
    c.h += top * 0.0016
    for at in (-0.0035, -0.0325):
        c.stitch(y, x, at)
    seat = y > -0.30
    # centre seams, front and back, above the crotch
    for xc in (0, back):
        d = np.where(seat, x - xc, 9)
        c.seam(d, y, 0.012, 0.0010, 0.0008)
        c.stitch(np.abs(d), y, 0.0045)
        c.stitch(np.abs(d), y, 0.0098)
    # front pocket opening
    p = [(0.105 * half / 0.54, -0.036), (0.125 * half / 0.54, -0.085), (0.175 * half / 0.54, -0.120), (out_s, -0.132)]
    d, s = dist_line(x, y, p)
    c.seam(d, s, 0.004, 0.0008, 0.0004)
    c.stitch(d, s, 0.0055)
    c.stitch(d, s, 0.0115)
    # yoke
    d, s = dist_line(x, y, [(out_s, -0.062), (back, -0.104)])
    m = x > out_s
    d = np.where(m, d, 9)
    c.seam(d, s, 0.010, 0.0009, 0.0008)
    c.stitch(d, s, 0.0040)
    c.stitch(d, s, 0.0098)
    # back pocket: a slightly tapered pentagon, its edges rubbed white
    cx = out_s + (back - out_s) * 0.53
    poly = [
        (cx - 0.076, -0.128),
        (cx + 0.078, -0.136),
        (cx + 0.070, -0.268),
        (cx - 0.002, -0.296),
        (cx - 0.071, -0.262),
        (cx - 0.076, -0.128),
    ]
    d, s = dist_line(x, y, poly)
    inside = np.zeros(x.shape, bool)
    for (x0, y0), (x1, y1) in zip(poly[:-1], poly[1:]):
        cr = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-12) + x0)
        inside ^= cr
    sd = np.where(inside, d, -d)
    c.h += step(sd, -0.0006, 0.0008) * 0.0013
    c.stitch(np.where(inside, d, 9), s, 0.0030)
    c.stitch(np.where(inside, d, 9), s, 0.0092)
    c.wear += np.exp(-((d / 0.0035) ** 2)) * 0.8
    dt, st = dist_line(x, y, poly[:2])
    c.stitch(np.where(inside, dt, 9), st, 0.0145)
    c.wear += np.exp(-((x - cx) ** 2 / 0.055**2 + (y + 0.20) ** 2 / 0.06**2)) * 0.30  # phone and wallet
    # hem
    d = y - y_hem
    c.h += step(0.0150 - d, -0.0008, 0.0008) * 0.0014
    r = np.sin(x * 2 * np.pi / 0.019 + d * 210 + np.sin(x * 40 + c.seed))
    f = np.exp(-(((d - 0.008) / 0.011) ** 2))
    c.h += r * f * 0.0011
    c.wear += f * np.clip(r, 0, 1) * 0.9 + np.exp(-((d / 0.003) ** 2)) * 1.0
    c.stitch(d, x, 0.0135)
    c.dark += np.exp(-((d / 0.05) ** 2)) * 0.30 * step(x, back - 0.30, back)  # the back of the hem sweeps the road
    # washes: thigh and seat pale, knee paler, sides keep the blue
    L = -y_hem
    v = -y / L
    front = np.exp(-(((x - out_s * 0.42) / 0.075) ** 2))
    rear = np.exp(-(((x - (out_s + back) / 2 * 1.04) / 0.085) ** 2))
    c.wear += front * (0.50 * np.exp(-(((v - 0.28) / 0.16) ** 2)) + 0.62 * np.exp(-(((v - 0.56) / 0.07) ** 2)))
    c.wear += rear * (0.45 * np.exp(-(((v - 0.24) / 0.10) ** 2)) + 0.28 * np.exp(-(((v - 0.75) / 0.15) ** 2)))
    for k in range(7):  # whiskers from the crotch
        y0 = -0.195 - k * 0.020
        d, s = dist_line(x, y, [(0.0, y0 + 0.02), (0.11, y0 - 0.008), (0.19, y0 + 0.018 + 0.006 * k)])
        c.wear += np.exp(-((d / 0.0042) ** 2)) * 0.34 * np.exp(-(((x - 0.09) / 0.075) ** 2)) * (0.7 + 0.3 * np.sin(k * 2.4))
    for k in range(6):  # honeycomb behind the knee
        y0 = -(0.525 + k * 0.017) * L
        d, s = dist_line(x, y, [(cx - 0.10, y0 + 0.012 * (-1) ** k), (cx, y0 - 0.008), (cx + 0.10, y0 + 0.012 * (-1) ** (k + 1))])
        c.wear += np.exp(-((d / 0.0040) ** 2)) * 0.30


def paint_polo(c, part, W, hem, H, cuff_y):
    x, y = c.x, c.y
    if part in ("front", "back"):
        rib = step(0.052 - (y - hem), -0.001, 0.001)
        c.h += rib * np.cos(x * 2 * np.pi / 0.0046) * 0.00075 + rib * 0.0004
        c.h -= np.exp(-(((y - hem - 0.052) / 0.0020) ** 2)) * 0.0012
        c.dark += np.exp(-(((y - hem - 0.053) / 0.004) ** 2)) * 0.8
        for e in (0, W):
            c.h -= np.exp(-(((x - e) / 0.0020) ** 2)) * 0.0008
            c.h += np.exp(-(((np.abs(x - e) - 0.005) / 0.003) ** 2)) * 0.0004
        if part == "front":
            d = np.abs(x - W / 2)
            pl = step(y, H - 0.215, H - 0.213)
            c.h += pl * step(0.0155 - d, -0.0008, 0.0008) * 0.0013
            c.stitch(np.where(pl > 0.5, d, 9), y, 0.0135)
            c.h -= pl * np.exp(-(((d - 0.0004) / 0.0010) ** 2)) * 0.0006
            c.stitch(np.where(d < 0.0145, np.abs(y - (H - 0.211)), 9), x, 0.0)
    else:
        rib = step(cuff_y - y, -0.001, 0.001)
        c.h += rib * np.cos(x * 2 * np.pi / 0.0040) * 0.00055
        c.h -= np.exp(-(((y - cuff_y) / 0.0018) ** 2)) * 0.0008
        d = -y  # armhole seam
        c.h -= np.exp(-((d / 0.0022) ** 2)) * 0.0010
        c.h += np.exp(-(((d - 0.006) / 0.0035) ** 2)) * 0.0006
        c.wear += np.exp(-(((y - cuff_y * 0.55) / 0.07) ** 2) - ((x - W * 0.62) / 0.05) ** 2) * 0.5  # elbow


def cloth(blend, maps, out, outfits):
    panels = json.load(open(os.path.join(blend, "atlas_panels.json")))
    info = json.load(open(os.path.join(blend, "patterns.json")))
    N = 2048
    H = np.zeros((N, N), np.float32)
    alb = np.zeros((N, N, 3), np.float32) + np.array([0.0150, 0.0190, 0.0360])
    rough = np.full((N, N), 0.9, np.float32)
    waist = np.zeros((N, N), np.float32)  # where the shirt piles up on its band when he sits
    ji, pi = info["jeans"], info["polo"]
    cell = ji["cell"]
    pnames = {"jeans": ["front_l", "back_l", "front_r", "back_r"], "polo": ["front", "back", "sleeve_l", "sleeve_r"], "collar": ["collar"]}
    for key, p in panels.items():
        name, q = key.split("_")
        part = pnames[name][int(q)]
        lo, hi, s = np.array(p["lo"]), np.array(p["hi"]), p["scale"]
        w, h = (hi - lo) if not p["turn"] else (hi - lo)[::-1]
        pad = 8
        x0, y0 = int(p["at"][0] * s * N) - pad, int(p["at"][1] * s * N) - pad
        x1, y1 = int((p["at"][0] + w) * s * N) + pad, int((p["at"][1] + h) * s * N) + pad
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, N), min(y1, N)
        gx, gy = np.meshgrid((np.arange(x0, x1) + 0.5) / N / s - p["at"][0], (np.arange(y0, y1) + 0.5) / N / s - p["at"][1])
        if p["turn"]:
            mx, my = gy, (hi - lo)[1] - gx
        else:
            mx, my = gx, gy
        mx, my = (mx + lo[0]).astype(np.float32), (my + lo[1]).astype(np.float32)
        c = Cloth(mx, my, len(key) + int(q) * 3.1)
        sh = mx.shape
        n1, n2 = fbm(sh, 5, int(q) + 3), fbm(sh, 60, int(q) + 11)
        if name == "jeans":
            half, inner = ji["half"] * cell, ji["inner"] * cell
            if part.endswith("_r"):
                c.x = 2 * half - mx
            y_hem = -(ji["rows"] - 1 + len(ji["legs"]["l"]) - 1) * cell
            paint_jeans(c, half, y_hem, inner)
            wear = np.clip(c.wear * (0.85 + 0.18 * n2) + 0.10 * n1, -0.4, 1.6)
            dark = np.clip(c.dark + 0.06 * n2, 0, 1)
            base, pale, deep = np.array([0.215, 0.285, 0.345]), np.array([0.470, 0.520, 0.545]), np.array([0.120, 0.160, 0.205])
            k = np.clip(wear * 0.62 + 0.16, 0, 1)[..., None]
            col = base * (1 - k) + pale * k
            col = col * (1 - dark[..., None] * 0.7) + deep * dark[..., None] * 0.7
            slub = (
                fbm(sh, 160, 5, 1) if False else np.repeat(np.random.default_rng(9).normal(0, 1, (1, sh[1])), sh[0], 0).astype(np.float32)
            )
            col *= (1 + 0.035 * slub + 0.03 * n2)[..., None]
            th = np.clip(c.thread, 0, 1)[..., None] * 0.75
            col = col * (1 - th) + np.array([0.40, 0.335, 0.24]) * th
            grime = np.exp(-(((my - y_hem) / 0.035) ** 2)) * (0.35 + 0.25 * np.clip(n1, 0, 1))
            col = col * (1 - grime[..., None] * 0.5) + np.array([0.16, 0.14, 0.115]) * grime[..., None] * 0.5
            r = 0.88 - 0.05 * np.clip(wear, 0, 1)
        else:
            W = pi["half"] * cell
            if name == "collar":
                y = my % 0.12
                c.h += np.cos(mx * 2 * np.pi / 0.0036) * 0.00030
                edge = np.minimum(np.abs(y - (nrow_y := 0.102)), 9)
                c.h += np.exp(-(((edge - 0.004) / 0.003) ** 2)) * 0.0005
            else:
                cuff_y = -(len(pi["sleeves"]["l"]) - 1 - pi["cuff"]) * cell
                paint_polo(c, part, W, 0, (pi["rows"] - 1 + pi["up"]) * cell, cuff_y)
            fuzz = fbm(sh, 220, int(q) + 21, 2)
            col = np.array([0.0150, 0.0190, 0.0360]) * (1 + 0.08 * n1 + 0.07 * fuzz + 0.22 * np.clip(c.wear, 0, 1))[..., None]
            lint = (fbm(sh, 330, int(q) + 31, 1) > 3.3)[..., None]
            col = np.where(lint, col * 1.5, col)
            col = np.maximum(col, 0.012)
            r = 0.93 - 0.05 * np.clip(c.wear, 0, 1)
        c.h += n2 * (0.00010 if name == "jeans" else 0.00006)
        if name == "polo" and part in ("front", "back"):
            waist[y0:y1, x0:x1] = step(my - lo[1], 0.25, 0.10)
        H[y0:y1, x0:x1], alb[y0:y1, x0:x1], rough[y0:y1, x0:x1] = c.h, col, r
    # Rows run up the texture here; flip when writing.
    px = 1 / (N * list(panels.values())[0]["scale"])  # metres per texel
    gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * px)
    gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * px)
    gx, gy = np.clip(gx, -1.1, 1.1), np.clip(gy, -1.1, 1.1)
    cav = np.clip(1 + (H - blur(H, 3)) * 900, 0.55, 1.12)
    os.makedirs(out, exist_ok=True)
    Image.fromarray(np.uint8(srgb(np.clip(alb, 0.012, 0.85))[::-1] * 255 + 0.5)).save(f"{out}/cloth_albedo.png")
    for o in outfits:
        raw = load(f"{maps}/{o}_normal.npy")
        nb = heal(unpack(raw), raw)
        calm = 1 - 0.55 * waist if o == "sit" else 1.0  # two shapes share these folds, and there they agree the least
        nb = nb * np.stack([calm, calm, np.ones((N, N))], -1) if o == "sit" else nb
        n = np.stack([nb[..., 0] / np.maximum(nb[..., 2], 0.15) - gx, nb[..., 1] / np.maximum(nb[..., 2], 0.15) - gy, np.ones((N, N))], -1)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        Image.fromarray(np.uint8((n * 0.5 + 0.5)[::-1] * 255 + 0.5)).save(f"{out}/{o}_normal.png")
        ao = load(f"{maps}/{o}_ao.npy")[..., 0]
        ao = np.clip((0.35 + 0.65 * blur(ao, 2)) * cav, 0.35, 1)  # cloth is thin and moves: never a black hole
        if o == "sit":
            ao = ao + (np.maximum(blur(ao, 9), 0.72) - ao) * 0.75 * waist
        orm = np.stack([ao, np.clip(rough, 0, 1), np.zeros((N, N))], -1)
        Image.fromarray(np.uint8(orm[::-1] * 255 + 0.5)).save(f"{out}/{o}_orm.png")
        print("CLOTH", o, "ao", ao.mean().round(3))


def load(f):
    return np.load(f).astype(np.float32)


def write(out, name, alb=None, nrm=None, orm=None):
    os.makedirs(out, exist_ok=True)
    if alb is not None:
        Image.fromarray(np.uint8(srgb(np.clip(alb, 0.02, 0.85))[::-1] * 255 + 0.5)).save(f"{out}/{name}_albedo.png")
    if nrm is not None:
        Image.fromarray(np.uint8(np.clip(nrm * 0.5 + 0.5, 0, 1)[::-1] * 255 + 0.5)).save(f"{out}/{name}_normal.png")
    if orm is not None:
        Image.fromarray(np.uint8(np.clip(orm, 0, 1)[::-1] * 255 + 0.5)).save(f"{out}/{name}_orm.png")
    print("PAINTED", name)


def unpack(n):
    n = n[..., :3] * 2 - 1
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)


def heal(n, raw):
    """Where the bake found nothing, or shimmers from one texel to the next, take the direction of the healthy cloth around."""
    flat = (n[..., 2] < 0.42) | (np.linalg.norm(raw[..., :3] * 2 - 1, axis=2) < 0.55)
    mean = np.stack([blur(n[..., i], 4) for i in range(3)], -1)
    shake = blur(((n - mean) ** 2).sum(-1), 4)
    ok = (~flat & (shake < 0.055)).astype(np.float32)
    out, left = n * ok[..., None], ok.copy()
    done = np.where(ok[..., None] > 0, n, 0)
    for r in (3, 6, 12, 24, 48):
        w = blur(ok, r)
        fill = np.stack([blur(out[..., i], r) for i in range(3)], -1) / np.maximum(w, 1e-4)[..., None]
        take = (left < 0.5) & (w > 0.12)
        done[take] = fill[take]
        left[take] = 1
    done[left < 0.5] = [0, 0, 1]
    # no visible border between what was kept and what was filled
    soft = blur(ok, 2)[..., None]
    calm = np.stack([blur(done[..., i], 2) for i in range(3)], -1)
    done = done * soft + calm * (1 - soft)
    print("HEALED", round(float(1 - ok.mean()), 3))
    return done / np.maximum(np.linalg.norm(done, axis=2, keepdims=True), 1e-6)


def with_height(n, H, px, limit=1.1):
    gx = np.clip((np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * px), -limit, limit)
    gy = np.clip((np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * px), -limit, limit)
    z = np.maximum(n[..., 2], 0.15)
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
    panels = json.load(open(os.path.join(blend, "atlas_pack.json")))
    n, ao = unpack(load(f"{maps}/pack_normal.npy")), load(f"{maps}/pack_ao.npy")[..., 0]
    N = n.shape[0]
    H = np.zeros((N, N), np.float32)
    alb = np.zeros((N, N, 3), np.float32) + 0.026
    rough = np.full((N, N), 0.62, np.float32)
    r = np.random.default_rng(4)
    for q, p in panels.items():
        s = p["scale"]
        lo, hi = np.array(p["lo"]), np.array(p["hi"])
        w, h = hi - lo
        x0, y0 = max(int(p["at"][0] * s * N) - 8, 0), max(int(p["at"][1] * s * N) - 8, 0)
        x1, y1 = min(int((p["at"][0] + w) * s * N) + 8, N), min(int((p["at"][1] + h) * s * N) + 8, N)
        x, y = np.meshgrid((np.arange(x0, x1) + 0.5) / N / s - p["at"][0], (np.arange(y0, y1) + 0.5) / N / s - p["at"][1])
        c = Cloth(x.astype(np.float32), y.astype(np.float32), int(q))
        sh = x.shape
        big, fine = fbm(sh, 4, 40 + int(q)), fbm(sh, 70, 50 + int(q))
        if q == "0":
            c.stitch(y, x, h - 0.0135)
            c.stitch(y, x, h - 0.0185)
            c.stitch(y, x, 4 * 0.0085 + 0.0060)
            c.stitch(y, x, 4 * 0.0085 + 0.0105)
            dust = np.exp(-y / 0.06) * 0.55
            c.h += step(4 * 0.0085 - y, -0.0006, 0.0006) * 0.0006
        elif q == "2":
            e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
            al = np.where(np.minimum(x, w - x) < np.minimum(y, h - y), y, x)
            c.stitch(e, al, 0.0050)
            c.stitch(e, al, 0.0088)
            ru = np.sin(al * 2 * np.pi / 0.021 + np.sin(al * 50)) * np.exp(-(((e - 0.002) / 0.008) ** 2))
            c.h += ru * 0.0006
            dust = np.exp(-y / 0.05) * 0.50
        else:
            dust = np.full(sh, 0.45)
        rub = np.clip(ridges(n[y0:y1, x0:x1], 3), -1, 1.5)
        dust = np.clip(dust * (0.7 + 0.5 * big) + 0.05 * fine + 0.05, 0, 1)
        col = np.zeros((*sh, 3)) + np.array([0.0205, 0.0208, 0.0222])
        col = mix(col, [0.050, 0.050, 0.052], np.clip(rub, 0, 1) * 0.22 + np.clip(big, 0, 1) * 0.03)
        col = mix(col, [0.095, 0.083, 0.068], dust * dust * 0.22)  # street dust, only where it settles
        col = mix(col, [0.050, 0.050, 0.052], np.clip(c.thread, 0, 1) * 0.8)
        for _ in range(int(70 if q == "0" else 22)):  # somebody sheds in here: pale cat hairs
            cx = r.uniform(0.22, 0.68) if q == "0" else r.uniform(0, w)
            cy = h - abs(r.normal(0, 0.055)) if q == "0" else h - abs(r.normal(0, 0.09))
            a, L, k = r.uniform(0, 6.28), r.uniform(0.004, 0.012), r.normal(0, 90)
            t = np.linspace(0, L, 60)
            hx = cx + np.cumsum(np.cos(a + k * t)) * L / 60
            hy = cy + np.cumsum(np.sin(a + k * t)) * L / 60
            i, j = np.int32((hx + p["at"][0]) * s * N) - x0, np.int32((hy + p["at"][1]) * s * N) - y0
            ok = (i >= 0) & (i < sh[1]) & (j >= 0) & (j < sh[0])
            col[j[ok], i[ok]] = col[j[ok], i[ok]] * 0.72 + np.array([0.30, 0.27, 0.23]) * 0.28 * r.uniform(0.3, 1)
        if name == "polo" and part in ("front", "back"):
            waist[y0:y1, x0:x1] = step(my - lo[1], 0.25, 0.10)
        H[y0:y1, x0:x1], alb[y0:y1, x0:x1] = c.h + fine * 0.00005, col
        rough[y0:y1, x0:x1] = 0.56 + dust * 0.22 - np.clip(rub, 0, 1) * 0.06
    px = 1 / (N * panels["0"]["scale"])
    write(out, "pack", alb, with_height(n, H, px), np.stack([np.clip(ao, 0, 1), rough, np.zeros((N, N))], -1))


def shoes(maps, out):
    n, ao = unpack(load(f"{maps}/shoe_normal.npy")), load(f"{maps}/shoe_ao.npy")[..., 0]
    N = n.shape[0]
    n[: int(0.459 * N)] = np.where(
        (np.arange(int(0.459 * N)) / N > 0.22)[:, None, None] & (np.arange(int(0.459 * N)) / N < 0.399)[:, None, None],
        n[: int(0.459 * N)],
        [0, 0, 1],
    )
    u, v = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N)
    rub = np.clip(ridges(n, 2), -1.5, 1.5)
    big, fine = fbm((N, N), 7, 1), fbm((N, N), 90, 2)
    alb = np.zeros((N, N, 3)) + np.array([0.615, 0.598, 0.555])
    rough = np.full((N, N), 0.50)
    H = np.zeros((N, N), np.float32)
    up = v > 0.459
    t = np.clip((v - 0.462) / 0.536, 0, 1)
    crease = np.clip(-rub, 0, 1)
    alb = np.where(up[..., None], mix(alb, [0.42, 0.38, 0.32], crease * 0.55), alb)
    grime = (
        np.clip(
            np.exp(-t / 0.10) * 0.55
            + np.clip(big + 0.3, 0, 1) * 0.16
            + np.clip(fbm((N, N), 30, 8), 0, 1) * 0.14
            + np.clip(0.85 - ao, 0, 1) * 0.8,
            0,
            1,
        )
        * up
    )
    alb = mix(alb, [0.33, 0.295, 0.245], grime * 0.75)
    toe = np.exp(-((np.minimum(u, 1 - u) / 0.06) ** 2)) * up
    for k in range(3):  # perforations on the toe box
        for i in range(-5, 6):
            hx, hy = (i * 0.0085 * (1 + k * 0.1)) % 1, 0.462 + 0.536 * (0.60 + 0.045 * k)
            d = np.hypot(np.minimum(np.abs(u - hx), 1 - np.abs(u - hx)) * 1.0, (v - hy) * 0.55)
            m = np.clip(1.5 - d / 0.0014, 0, 1)
            alb = mix(alb, [0.10, 0.09, 0.08], m * 0.8)
    sole = (v > 0.22) & (v < 0.399)
    q = np.clip((v - 0.222) / 0.174, 0, 1)
    scuff = np.clip(fbm((N, N), 24, 5) - 0.9, 0, 1) * 1.1 + np.clip(fine - 1.4, 0, 1) * 0.6
    alb = np.where(
        sole[..., None],
        mix(
            mix(np.zeros((N, N, 3)) + np.array([0.60, 0.575, 0.515]), [0.24, 0.215, 0.185], scuff * 0.8),
            [0.20, 0.18, 0.155],
            np.exp(-q / 0.30) * 0.7,
        ),
        alb,
    )
    rough = np.where(sole, 0.62, rough)
    bottom = (v < 0.218) & (u < 0.51)
    alb = np.where(bottom[..., None], np.array([0.23, 0.215, 0.19]) * (1 + 0.15 * fine[..., None]), alb)
    H += bottom * (np.sin(u * 420) > 0.2) * 0.0012
    lin = (v > 0.40) & (v < 0.459)
    alb = np.where(lin[..., None], np.array([0.50, 0.49, 0.465]), alb)
    small = (v < 0.218) & (u > 0.51)
    lace = small & (u > 0.69) & (u < 0.85)
    H += lace * np.sin((u + v) * 900) * 0.00012
    alb = np.where(small[..., None], np.array([0.64, 0.625, 0.59]) * (1 + 0.05 * fine[..., None]), alb)
    sock = small & (u > 0.85)
    H += sock * np.cos((u - 0.86) / 0.136 * 2 * np.pi * 48) * 0.0004
    rough = np.where(small | lin, 0.88, rough) + grime * 0.25 + scuff * 0.1 * sole
    write(out, "sneaker", alb, with_height(n, H, 0.0006, 0.5), np.stack([ao, rough, np.zeros((N, N))], -1))


def helmet(out):
    """Ivory shell gone a little yellow, polar layout (crown in the middle, rim outside): hairline scratches that hold dirt,
    a few chips near the rim, road film thicker towards the bottom, duller where hands and the top case rub."""
    N = 1024
    r = np.random.default_rng(12)
    u, v = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N)
    big, mid, fine = fbm((N, N), 6, 1), fbm((N, N), 26, 3), fbm((N, N), 140, 2)
    rad = np.hypot(u - 0.5, v - 0.5) * 2
    scr = np.zeros((N, N), np.float32)
    for _ in range(210):
        x, y, a, L = r.uniform(0.05, 0.95), r.uniform(0.05, 0.95), r.uniform(0, 6.28), r.exponential(0.026) + 0.004
        t = np.linspace(0, 1, int(L * N * 2) + 2)
        i, j = np.int32((x + np.cos(a) * L * t) * N) % N, np.int32((y + np.sin(a) * L * t + 0.15 * L * t * t) * N) % N
        scr[j, i] = np.maximum(scr[j, i], r.uniform(0.10, 0.75) * np.sin(np.pi * t) ** 0.5)
    chip = np.zeros((N, N))
    for _ in range(16):
        a, d, w = r.uniform(0, 6.28), r.uniform(0.80, 0.97), r.uniform(0.0018, 0.0050)
        x, y = 0.5 + np.cos(a) * d / 2, 0.5 + np.sin(a) * d / 2
        chip = np.maximum(chip, step(-np.hypot((u - x) * r.uniform(0.6, 1.4), v - y) - 0.0035 * (fine - 0.5), -w, -w * 0.7))
    film = np.clip(0.10 + 0.20 * big * mid * 2 + 0.42 * step(rad, 0.70, 1.02) * (0.5 + 0.8 * mid), 0, 1)
    col = np.zeros((N, N, 3)) + np.array([0.700, 0.632, 0.498])
    col = mix(col, [0.640, 0.545, 0.385], 0.35 * big)  # the sun yellows it unevenly
    col = mix(col, [0.250, 0.215, 0.165], film * 0.42)
    col = mix(col, [0.210, 0.185, 0.150], scr * 0.45)
    col = mix(col, [0.075, 0.072, 0.070], chip)
    rough = np.clip(0.27 + film * 0.32 + 0.05 * big + 0.02 * fine + scr * 0.12 + chip * 0.3, 0, 1)
    write(out, "helmet", col, None, np.stack([np.ones((N, N)), rough, np.zeros((N, N))], -1))


def skin(maps, out):
    c = load(f"{maps}/body_skin.npy")
    N = c.shape[0]
    pores = fbm((N, N), 300, 3, 2)
    lum = c.mean(2, keepdims=True)
    c = lum + (c - lum) * 0.92
    c = c * np.array([0.86, 0.84, 0.86]) * (1 + 0.03 * pores[..., None])  # a bit of sun, less studio peach
    hair_ = np.clip(1 - lum[..., 0] / 0.06, 0, 1)
    write(out, "skin", c, None, np.stack([np.ones((N, N)), 0.50 + 0.05 * pores + 0.25 * hair_, np.zeros((N, N))], -1))


def eye(out):
    N = 256
    u, v = np.meshgrid((np.arange(N) + 0.5) / N * 2 - 1, (np.arange(N) + 0.5) / N * 2 - 1)
    r, a = np.hypot(u, v), np.arctan2(v, u)
    col = np.zeros((N, N, 3)) + np.array([0.52, 0.47, 0.43])
    col = mix(col, [0.50, 0.25, 0.20], np.clip((r - 0.42) / 0.5, 0, 1) * 0.5)
    iris = step(0.31 - r, 0, 0.02)
    fib = 0.75 + 0.25 * np.sin(a * 41 + np.sin(a * 13) * 2)
    ic = np.array([0.105, 0.055, 0.026]) * (fib * (0.6 + 0.9 * step(0.26 - r, 0, 0.16)))[..., None]
    ic = ic * (1 - 0.7 * step(r, 0.25, 0.31)[..., None])
    col = col * (1 - iris[..., None]) + ic * iris[..., None]
    col = mix(col, [0.02, 0.02, 0.02], step(0.125 - r, 0, 0.02))
    write(out, "eye", col)


if __name__ == "__main__":
    kind = sys.argv[1]
    if kind == "cloth":
        cloth(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:] or ["ride", "walk"])
    if kind == "pack":
        backpack(sys.argv[2], sys.argv[3], sys.argv[4])
    if kind == "props":
        backpack(sys.argv[2], sys.argv[3], sys.argv[4])
        shoes(sys.argv[3], sys.argv[4])
        helmet(sys.argv[4])
        eye(sys.argv[4])
        skin(sys.argv[3], sys.argv[4])
