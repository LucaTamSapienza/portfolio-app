"""What people write and glue on the walls of Rome, all drawn here: sixteen signatures by sixteen hands, one large piece, the paint
that covered other signatures, six posters. Every name, date and band is invented.
   uvrun.sh tools/blender/street/scrawls.py <preview.png>"""

import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates

# ---- letters as strokes, y down, one unit tall. `|` in a name: another way to write the same letter
A = {
    "A": [[(0, 1), (0.36, 0), (0.70, 1.02)], [(0.12, 0.66), (0.66, 0.58)]],
    "A|": [[(0, 1), (0.10, 0.25), (0.38, 0), (0.62, 0.3), (0.66, 1.04)], [(0.04, 0.6), (0.72, 0.55)]],
    "B": [[(0.06, 1), (0.08, 0), (0.55, 0.12), (0.48, 0.44), (0.1, 0.5), (0.62, 0.62), (0.5, 0.98), (0, 1)]],
    "C": [[(0.62, 0.12), (0.3, 0), (0.02, 0.45), (0.22, 0.98), (0.68, 0.86)]],
    "D": [[(0.06, 0), (0.04, 1)], [(-0.05, 0.04), (0.5, 0.1), (0.68, 0.5), (0.44, 0.94), (-0.04, 1)]],
    "E": [[(0.6, 0.02), (0.08, 0.06), (0.12, 0.48), (0.5, 0.46), (0.1, 0.52), (0.04, 0.96), (0.66, 0.92)]],
    "E|": [[(0.6, 0.1), (0.2, 0.0), (0.1, 0.3), (0.42, 0.46), (0.08, 0.62), (0.14, 0.98), (0.64, 0.88)]],
    "F": [[(0.62, 0), (0.08, 0.06), (0.04, 1.04)], [(0.06, 0.5), (0.5, 0.44)]],
    "G": [[(0.62, 0.14), (0.28, 0), (0.0, 0.5), (0.24, 1), (0.62, 0.82), (0.62, 0.54), (0.34, 0.56)]],
    "H": [[(0.04, 0), (0.0, 1)], [(0.0, 0.54), (0.6, 0.46)], [(0.64, -0.02), (0.60, 1.02)]],
    "I": [[(0.06, 0), (0.0, 1)]],
    "K": [[(0.06, -0.02), (0.02, 1)], [(0.62, 0.0), (0.08, 0.54), (0.68, 1.06)]],
    "L": [[(0.08, 0), (0.02, 0.92), (0.58, 0.98)]],
    "M": [[(0, 1.02), (0.12, 0), (0.40, 0.62), (0.70, -0.02), (0.82, 1.04)]],
    "N": [[(0, 1), (0.08, 0), (0.56, 1), (0.62, -0.04)]],
    "O": [[(0.36, 0.0), (0.02, 0.4), (0.26, 1), (0.66, 0.62), (0.42, 0.02), (0.24, 0.1)]],
    "P": [[(0.02, 1.04), (0.08, 0), (0.62, 0.14), (0.5, 0.5), (0.06, 0.56)]],
    "R": [[(0.0, 1), (0.06, 0), (0.6, 0.14), (0.46, 0.46), (0.06, 0.52), (0.68, 1.06)]],
    "S": [[(0.62, 0.1), (0.26, 0.0), (0.06, 0.26), (0.56, 0.62), (0.44, 0.98), (-0.02, 0.88)]],
    "S|": [[(0.66, 0.0), (0.06, 0.3), (0.58, 0.6), (-0.04, 1.04)]],
    "T": [[(-0.04, 0.06), (0.72, 0.0)], [(0.36, 0.02), (0.30, 1.04)]],
    "U": [[(0.04, 0), (0.04, 0.7), (0.3, 1), (0.56, 0.7), (0.62, -0.02)]],
    "V": [[(0, 0), (0.28, 1.02), (0.66, -0.06)]],
    "Z": [[(0.02, 0.06), (0.64, 0.0), (0.02, 0.96), (0.74, 0.92)]],
    "X": [[(0.02, 0), (0.66, 1)], [(0.64, -0.04), (0.0, 1.04)]],
    "Y": [[(0.0, 0), (0.32, 0.5)], [(0.68, -0.04), (0.2, 1.08)]],
    "0": [[(0.32, 0), (0.0, 0.5), (0.3, 1), (0.6, 0.5), (0.32, 0)]],
    "1": [[(0.0, 0.22), (0.24, 0), (0.2, 1)]],
    "2": [[(0.04, 0.2), (0.34, 0), (0.56, 0.3), (0.0, 0.98), (0.62, 0.94)]],
    "3": [[(0.04, 0.06), (0.56, 0.04), (0.24, 0.42), (0.6, 0.68), (0.3, 1.02), (-0.02, 0.88)]],
    "7": [[(0.0, 0.04), (0.62, 0.0), (0.2, 1.04)]],
    # and for who writes as at school
    "a": [[(0.44, 0.52), (0.2, 0.46), (0.02, 0.74), (0.18, 1), (0.42, 0.8), (0.46, 0.5), (0.46, 0.92), (0.62, 0.96)]],
    "b": [[(0.06, 0.62), (0.3, 0.1), (0.14, 0.0), (0.04, 0.6), (0.1, 0.98), (0.38, 0.92), (0.36, 0.6), (0.12, 0.66)]],
    "c": [[(0.42, 0.56), (0.2, 0.48), (0.02, 0.76), (0.2, 1.0), (0.5, 0.9)]],
    "e": [[(0.04, 0.78), (0.38, 0.66), (0.24, 0.48), (0.02, 0.74), (0.18, 1.0), (0.54, 0.88)]],
    "h": [[(0.02, 0.7), (0.26, 0.1), (0.1, 0.02), (0.06, 1), (0.2, 0.6), (0.38, 0.56), (0.38, 0.92), (0.56, 0.96)]],
    "i": [[(0.02, 0.7), (0.12, 0.5), (0.12, 0.92), (0.3, 0.94)], [(0.15, 0.26), (0.17, 0.28)]],
    "l": [[(0.0, 0.74), (0.26, 0.14), (0.1, 0.0), (0.06, 0.8), (0.2, 1), (0.38, 0.88)]],
    "m": [
        [(0.0, 0.56), (0.06, 0.52), (0.06, 1), (0.2, 0.56), (0.32, 0.58), (0.3, 1), (0.46, 0.56), (0.58, 0.6), (0.56, 0.94), (0.72, 0.94)]
    ],
    "n": [[(0.0, 0.56), (0.06, 0.52), (0.06, 1), (0.22, 0.56), (0.38, 0.58), (0.36, 0.94), (0.54, 0.94)]],
    "o": [[(0.26, 0.5), (0.02, 0.74), (0.2, 1), (0.44, 0.76), (0.26, 0.5), (0.34, 0.6), (0.6, 0.56)]],
    "p": [[(0.04, 0.54), (0.04, 1.42), (0.06, 0.7), (0.28, 0.5), (0.44, 0.74), (0.24, 0.98), (0.06, 0.9)]],
    "r": [[(0.0, 0.6), (0.08, 0.5), (0.08, 1), (0.14, 0.62), (0.4, 0.52)]],
    "s": [[(0.0, 0.8), (0.26, 0.46), (0.36, 0.86), (0.16, 1.0), (0.0, 0.94)]],
    "t": [[(0.16, 0.1), (0.1, 0.9), (0.36, 0.94)], [(-0.04, 0.46), (0.36, 0.4)]],
    "u": [[(0.02, 0.54), (0.04, 0.9), (0.2, 1), (0.38, 0.56), (0.38, 0.9), (0.56, 0.96)]],
    "v": [[(0.0, 0.54), (0.18, 1), (0.38, 0.52), (0.54, 0.54)]],
}
INK, BLUE, WHITE, RED, GREEN, VIOLET, BROWN, SILVER = (
    (0.013, 0.013, 0.015),
    (0.018, 0.045, 0.24),
    (0.62, 0.61, 0.58),
    (0.30, 0.018, 0.024),
    (0.018, 0.12, 0.07),
    (0.10, 0.03, 0.19),
    (0.10, 0.065, 0.045),
    (0.40, 0.41, 0.42),
)
# the word, the colour, and the hand: how tall and wide it writes, how much it leans, how fat the tip is, `nib` a chisel held at that angle, `bend` 0 all corners, 1 all curves,
# `tie` how often it does not lift the pen, `hop` how much the line jumps, `soft` spray held far from the wall, `drip`, what it draws around
HANDS = [
    dict(word="ZUTO", ink=INK, w=1.05, lean=0.10, pen=0.050, nib=0.7, bend=0.15, tie=0, hop=0.05, drip=3, under="arrow"),
    dict(word="plinio", ink=BLUE, w=0.95, lean=0.32, pen=0.020, bend=1, tie=1, hop=0.02, under="loop"),
    dict(word="KRAS", ink=WHITE, w=1.15, lean=-0.10, pen=0.058, bend=0.5, tie=0, hop=0.09, soft=0.6, drip=5, under="none"),
    dict(word="E|MO", ink=RED, w=1.35, lean=0.18, pen=0.034, bend=1, tie=0.8, hop=0.04, drip=2, under="halo"),
    dict(word="SBAM", ink=INK, w=0.80, lean=0.02, pen=0.030, bend=0, tie=0.2, hop=0.12, under="double"),
    dict(word="nove", ink=GREEN, w=1.3, lean=0.12, pen=0.042, nib=0.2, bend=1, tie=1, hop=0, under="line"),
    dict(word="TIFO", ink=BROWN, w=0.72, lean=0.25, pen=0.024, bend=0.6, tie=0, hop=0.03, soft=0.2, under="stars"),
    dict(word="G|RIGIO", ink=SILVER, w=0.86, lean=0.06, pen=0.040, bend=0.8, tie=0.4, hop=0.06, drip=6, under="none"),
    dict(word="VESPRO", ink=VIOLET, w=0.92, lean=0.42, pen=0.026, bend=0.3, tie=0.6, hop=0.03, under="long"),
    dict(word="ciao", ink=INK, w=1.5, lean=0.05, pen=0.060, bend=1, tie=1, hop=0.03, soft=1.0, drip=4, under="none"),
    dict(word="NUN CE STO", ink=BLUE, w=0.80, lean=0.04, pen=0.028, bend=0.35, tie=0, hop=0.05, drip=1, under="none", tall=0.30),
    dict(word="PX|7", ink=INK, w=1.5, lean=0.02, pen=0.032, nib=1.3, bend=0, tie=0, hop=0.10, under="crown"),
    dict(word="luna", ink=WHITE, w=1.25, lean=0.22, pen=0.030, bend=1, tie=1, hop=0.02, under="moon"),
    dict(word="ORDE|", ink=RED, w=1.0, lean=-0.22, pen=0.026, nib=2.2, bend=0.9, tie=0.3, hop=0.07, under="double"),
    dict(word="CHI HA SPENTO", ink=INK, w=0.74, lean=0.0, pen=0.022, bend=0.2, tie=0, hop=0.03, under="none", tall=0.24, two="IL SOLE"),
    dict(word="FAMAX", ink=GREEN, w=1.0, lean=0.30, pen=0.046, bend=0.7, tie=0.5, hop=0.05, soft=0.35, drip=3, under="arrow"),
]


def bend_(P, k, r):
    """A stroke between corners and curves, as points close together, thinner where the wrist runs."""
    P = np.asarray(P, float)
    d = np.maximum(np.hypot(*np.diff(P, axis=0).T), 1e-4)
    s = np.r_[0, np.cumsum(d)]
    n = max(12, int(s[-1] * r))
    t = np.linspace(0, s[-1], n)
    hard = np.stack([np.interp(t, s, P[:, i]) for i in (0, 1)], 1)
    if len(P) < 3 or k <= 0:
        return hard
    return hard * (1 - k) + np.stack([CubicSpline(s, P[:, i], bc_type="natural")(t) for i in (0, 1)], 1) * k


def tokens(w):
    out = []
    for c in w:
        if c == "|":
            out[-1] += "|"
        else:
            out.append(c)
    return [t if t in A or t == " " else t[0] for t in out]


def signature(k, W=512, H=256, z=3):
    """Colour, alpha of one of the sixteen."""
    h = HANDS[k]
    rng = np.random.default_rng(900 + k)
    tall = h.get("tall", 0.52)
    lines = [h["word"]] + ([h["two"]] if "two" in h else [])
    R = np.random.default_rng(50 + k)
    strokes = []
    y0 = 0.0
    for ln in lines:
        x = 0.0
        j = 0
        prev = None
        for c in tokens(ln):
            if c == " ":
                x += 0.5 * tall * h["w"]
                prev = None
                continue
            up = R.normal(0, h["hop"]) * tall
            grow = 1 + R.normal(0, 0.07) + (0.22 if j == 0 and c.isupper() else 0)
            wide = 0
            j += 1
            for i, st in enumerate(A[c]):
                p = np.array(st, float) + R.normal(0, 0.022, (len(st), 2))
                wide = max(wide, p[:, 0].max())
                q = np.stack(
                    [x + p[:, 0] * tall * h["w"] * grow + (1 - p[:, 1]) * tall * h["lean"], y0 + up + (p[:, 1] - 1) * tall * grow], 1
                )
                if i == 0 and prev is not None and (c.islower() or R.random() < h["tie"]):
                    prev.extend(q.tolist())
                else:
                    strokes.append(q.tolist())
                if i == 0:
                    prev = strokes[-1]
            x += (wide + (0.06 if c.islower() else 0.17)) * tall * h["w"] * grow
        y0 += tall * 1.5
    a = np.concatenate([np.array(s) for s in strokes])
    lo, hi = a.min(0), a.max(0)
    u = h["under"]
    L, T, B = hi[0] - lo[0], lo[1], hi[1]
    n0 = len(strokes)
    P = lambda *q: strokes.append([(lo[0] + p[0] * L, p[1]) for p in q])
    if u in ("line", "double", "long"):
        P((-0.03, B + 0.10), (0.5, B + 0.07), (1.05, B + 0.13))
    if u == "double":
        P((0.1, B + 0.19), (0.6, B + 0.16), (0.98, B + 0.2))
    if u == "long":
        P((1.05, B + 0.13), (0.3, B + 0.22), (1.0, B + 0.24))
    if u == "arrow":
        P((0.02, B + 0.13), (0.5, B + 0.10), (1.12, B + 0.10))
        P((1.03, B + 0.02), (1.14, B + 0.10), (1.02, B + 0.19))
    if u == "loop":
        P((1.02, B - 0.06), (1.12, B + 0.10), (0.6, B + 0.12), (0.05, B + 0.10), (0.0, B + 0.18), (0.4, B + 0.19), (0.9, B + 0.16))
    if u == "halo":
        P((0.2, T - 0.13), (0.5, T - 0.19), (0.8, T - 0.14), (0.5, T - 0.08), (0.2, T - 0.13))
    if u == "crown":
        P(
            (0.3, T - 0.06),
            (0.27, T - 0.24),
            (0.4, T - 0.13),
            (0.5, T - 0.27),
            (0.6, T - 0.13),
            (0.74, T - 0.24),
            (0.7, T - 0.06),
            (0.3, T - 0.06),
        )
    if u == "stars":
        for sx, sy in ((-0.09, T + 0.1), (1.1, B - 0.08)):
            P(
                (sx - 0.035, sy + 0.05),
                (sx, sy - 0.06),
                (sx + 0.035, sy + 0.05),
                (sx - 0.05, sy - 0.015),
                (sx + 0.05, sy - 0.015),
                (sx - 0.035, sy + 0.05),
            )
    if u == "moon":
        P((1.13, T + 0.0), (1.04, T + 0.10), (1.13, T + 0.21), (1.19, T + 0.18), (1.11, T + 0.10), (1.18, T + 0.02), (1.13, T))
    a = np.concatenate([np.array(s) for s in strokes])
    lo, hi = a.min(0) - h["pen"] * 1.4, a.max(0) + [h["pen"] * 1.4, h["pen"] * 1.4 + (0.14 if h.get("drip") else 0)]
    f = min(W * z * 0.95 / (hi[0] - lo[0]), H * z * 0.95 / (hi[1] - lo[1]))
    off = (np.array([W * z, H * z]) - (hi - lo) * f) / 2
    im = Image.new("L", (W * z, H * z))
    d = ImageDraw.Draw(im)
    slow = []
    for i, s in enumerate(strokes):
        p = bend_(s, h["bend"], 420)
        q = (p - lo) * f + off
        v = np.gradient(p, axis=0)
        way = np.arctan2(v[:, 1], v[:, 0])
        n = len(q)
        t = np.linspace(0, 1, n)
        r = (
            h["pen"]
            * f
            * (
                0.5 + 0.5 * np.abs(np.sin(way - h["nib"]))
                if "nib" in h
                else 0.82 + 0.10 * np.sin(t * 9 + k) + 0.12 * np.exp(-(((t - 0) / 0.06) ** 2))
            )
            * (1 - 0.55 * np.clip((t - 0.88) / 0.12, 0, 1) * (0 if "nib" in h else 1))
            * (0.8 if i >= n0 else 1)
        )
        for (X, Y), rr in zip(q, r):
            d.ellipse([X - rr, Y - rr, X + rr, Y + rr], fill=255)
        slow += [q[0], q[int(n * 0.5)], q[-1]]
    for _ in range(h.get("drip", 0)):
        X, Y = slow[R.integers(len(slow))]
        l = R.uniform(0.04, 0.16) * f
        wd = h["pen"] * f * 0.20
        d.line([X, Y, X + R.normal(0, 2), Y + l], fill=235, width=max(3, int(wd * 2)))
        d.ellipse([X - wd * 1.25, Y + l - wd, X + wd * 1.25, Y + l + wd * 1.8], fill=240)
    b = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(float) / 255
    soft = h.get("soft", 0)
    rough = gaussian_filter(rng.normal(size=(H, W)), 1.1)
    rough /= rough.std()
    wide = gaussian_filter(rng.normal(size=(H, W)), 7)
    wide /= wide.std()
    if soft:
        mist = gaussian_filter(b, 5 + 6 * soft)
        b = np.clip(gaussian_filter(b, 0.8 + 1.6 * soft) * 1.06 + mist * 0.55 * soft * (rng.random((H, W)) < 0.33 * mist + 0.02), 0, 1)
    else:
        b = np.clip(b - 0.16 * np.clip(rough - 0.6, 0, 1) - 0.10 * np.clip(wide, 0, 1), 0, 1)  # a marker skips on plaster
    return np.ones((H, W, 3)) * h["ink"] * (1 + 0.10 * wide)[..., None], b * (0.95 if h["ink"] != BROWN else 0.72)


def piece(W=1024, H=512, z=2):
    """One large thing that took somebody a whole night: three fat letters in silver, a black line, a second line, a shadow."""
    im = Image.new("L", (W * z, H * z))
    fat = 47 * z
    F = {
        "B": [
            [(0.10, 0.06), (0.08, 0.95)],
            [(0.10, 0.08), (0.62, 0.16), (0.56, 0.44), (0.16, 0.48)],
            [(0.16, 0.5), (0.74, 0.60), (0.64, 0.92), (0.08, 0.95)],
        ],
        "O": [[(0.42, 0.06), (0.06, 0.42), (0.36, 0.96), (0.78, 0.56), (0.42, 0.06)]],
        "H": [[(0.10, 0.0), (0.06, 0.98)], [(0.08, 0.52), (0.70, 0.46)], [(0.72, 0.04), (0.70, 1.0)]],
    }
    order = []
    place = {"B": (0.115, 0.23, 0.30, 0.56), "O": (0.395, 0.27, 0.30, 0.50), "H": (0.655, 0.22, 0.29, 0.56)}
    for c, (x, y, w, h) in place.items():
        m = Image.new("L", im.size)
        d = ImageDraw.Draw(m)
        for st in F[c]:
            p = bend_(st, 0.85 if c != "H" else 0.15, 500)
            q = (p * [w, h] + [x, y]) * [W * z, H * z]
            for X, Y in q[::2]:
                d.ellipse([X - fat, Y - fat, X + fat, Y + fat], fill=255)
        order.append(np.asarray(m.resize((W, H), Image.LANCZOS)) / 255.0)
    C, a = np.zeros((H, W, 3)), np.zeros((H, W))
    rng = np.random.default_rng(31)
    n = lambda s: (lambda q: q / q.std())(gaussian_filter(rng.normal(size=(H, W)), s))
    yy, xx = np.mgrid[:H, :W]

    def over(col, al):
        nonlocal C, a
        al = np.clip(al, 0, 1)
        o = al + a * (1 - al)
        C = np.where(
            o[..., None] > 1e-3,
            (np.asarray(col) * al[..., None] + C * (a * (1 - al))[..., None]) / np.maximum(o, 1e-3)[..., None],
            np.asarray(col),
        )
        a = o

    whole = np.max(order, 0)
    out = distance_transform_edt(whole < 0.5)
    jag = n(9) * 1.1
    far = np.roll(np.roll(out, 13, 0), 11, 1)
    over(np.array([0.20, 0.02, 0.03]) * (1 + 0.1 * n(4))[..., None], np.clip(18 + jag - far, 0, 1) * 0.94)
    over(WHITE, np.clip(17.5 + jag - out, 0, 1) * 0.92)
    for i in (0, 2, 1):
        o = distance_transform_edt(order[i] < 0.5)
        inn = distance_transform_edt(order[i] >= 0.5)
        over(INK, np.clip(8.5 + jag * 0.7 - o, 0, 1))
        g = np.clip((yy / H - 0.2) / 0.6, 0, 1)
        chrome = np.array(SILVER) * (1.18 - 0.42 * g + 0.06 * n(14) + 0.05 * n(2))[..., None]
        over(chrome, np.clip(inn - 1.5, 0, 1) * (0.97 - 0.10 * np.clip(n(3) - 0.8, 0, 1)))
        lit = (
            np.clip(1.4 - np.abs(inn - 13 - jag) / 2.6, 0, 1) * (np.roll(np.roll(order[i], 9, 0), 9, 1) < 0.5) * np.clip(n(16) + 0.4, 0, 1)
        )
        over((0.72, 0.72, 0.70), lit * 0.85)
    m = Image.new("L", (W, H))
    d = ImageDraw.Draw(m)
    for _ in range(13):
        X = rng.integers(W)
        col = np.flatnonzero(a[:, X] > 0.8)
        len(col) and d.line([X, col[-1] - 3, X, min(H - 6, col[-1] + rng.integers(14, 70))], fill=230, width=int(rng.integers(3, 6)))
    dr = np.asarray(m.filter(ImageFilter.GaussianBlur(0.7))) / 255.0
    over(INK, dr * (a < 0.5))
    mist = gaussian_filter(whole, 16)
    over(SILVER, np.where(a < 0.1, mist * 0.5 * (rng.random((H, W)) < 0.22), 0))
    e = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    return C, a * np.clip(e / 5, 0, 1) * 0.97


def buff(k, S=512):
    """What the owner of the wall did about it: a roller, whatever paint was left in the shed, and under it the signature that still shows."""
    rng = np.random.default_rng(70 + k)
    m = Image.new("L", (S * 2, S * 2))
    d = ImageDraw.Draw(m)
    rows = 5 if k else 4
    tilt = rng.normal(0, 0.02)
    for i in range(rows):
        y = (0.14 + 0.72 * (i + 0.5) / rows) * S * 2
        h = 0.72 / rows * S * 1.13
        x0, x1 = rng.uniform(0.04, 0.12) * S * 2, rng.uniform(0.86, 0.96) * S * 2
        d.polygon(
            [
                (x0, y - h + x0 * tilt),
                (x1, y - h + x1 * tilt),
                (x1 + rng.uniform(-9, 9), y + h + x1 * tilt),
                (x0 + rng.uniform(-9, 9), y + h + x0 * tilt),
            ],
            fill=255,
        )
    b = np.asarray(m.resize((S, S), Image.LANCZOS)) / 255.0
    n = lambda s: (lambda q: q / q.std())(gaussian_filter(rng.normal(size=(S, S)), s))
    y, x = np.mgrid[:S, :S]
    dry = n((0.8, 16))
    edge = np.minimum(x, S - x) / S
    b = np.clip(b - np.clip(dry * 0.5 + 0.45 - edge * 5.5, 0, 1) * 0.9, 0, 1)
    lap = 0.035 * np.sin((y / S - 0.14) / 0.72 * rows * 2 * np.pi)
    _, ghost = signature((4, 13)[k], S, S // 2)
    g = np.zeros((S, S))
    g[S // 4 : S // 4 + S // 2] = ghost
    base = np.array([(0.40, 0.345, 0.27), (0.36, 0.33, 0.30)][k])
    c = base * (1 + 0.04 * n(24) + 0.03 * dry + lap)[..., None] * (1 - 0.20 * gaussian_filter(g, 1.6))[..., None]
    return c, b * 0.93


# ---- posters, on a sheet 1000 by 1420
PW, PH = 1000, 1420
FONTS = "/System/Library/Fonts/Supplemental/"


def face(name, px):
    return ImageFont.truetype(
        FONTS
        + {
            "black": "Arial Black.ttf",
            "bold": "Arial Bold.ttf",
            "narrow": "Arial Narrow Bold.ttf",
            "impact": "Impact.ttf",
            "deco": "Futura.ttc",
            "serif": "Georgia Bold.ttf",
            "thin": "Georgia Italic.ttf",
            "book": "Georgia.ttf",
            "type": "Courier New Bold.ttf",
        }[name],
        px,
        index=2 if name == "deco" else 0,
    )


def put(d, t, f, y, ink, x=PW / 2, wide=None, px=None, anchor="ma", most=400):
    """A line of type, as large as `wide` allows. Returns where the next one may start."""
    z = px or 20
    if wide:
        while z < most and d.textlength(t, face(f, z + 4)) < wide:
            z += 4
    d.text((x, y), t, ink, font=face(f, z), anchor=anchor)
    b = d.textbbox((x, y), t, font=face(f, z), anchor=anchor)
    return b[3]


def sheet(bg):
    im = Image.new("RGB", (PW, PH), bg)
    return im, ImageDraw.Draw(im)


def concert():
    im, d = sheet((203, 60, 38))
    cream, black = (238, 222, 188), (26, 20, 22)
    d.ellipse([190, 330, 990, 1130], fill=cream)
    # a double bass and whoever plays it, cut out of black paper
    body = [
        (500, 640),
        (560, 610),
        (628, 628),
        (650, 690),
        (622, 750),
        (628, 800),
        (690, 868),
        (700, 960),
        (640, 1040),
        (540, 1062),
        (440, 1040),
        (384, 960),
        (396, 868),
        (452, 800),
        (458, 750),
        (430, 690),
        (448, 632),
    ]
    s = np.array(body, float)
    c = s.mean(0)
    a = np.radians(12)
    s = (s - c) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + c
    q = bend_(np.r_[s, s[:1]], 1, 0.8)
    d.polygon([tuple(p) for p in q], fill=black)
    ax = np.array([np.sin(a), -np.cos(a)])
    nx = np.array([np.cos(a), np.sin(a)])
    for w, u, v in ((30, 150, 640),):
        d.polygon(
            [tuple(c + ax * u - nx * w), tuple(c + ax * u + nx * w), tuple(c + ax * v + nx * w * 0.62), tuple(c + ax * v - nx * w * 0.62)],
            fill=black,
        )
    t = c + ax * 650
    d.ellipse([t[0] - 44, t[1] - 44, t[0] + 34, t[1] + 34], fill=black)
    for k in (-13, -4, 5, 14):
        d.line([tuple(c + ax * 600 + nx * k * 0.7), tuple(c - ax * 130 + nx * k * 1.4)], fill=cream, width=3)
    for sg in (-1, 1):
        d.line(
            [tuple(p) for p in bend_([c + nx * sg * 62 + ax * 40, c + nx * sg * 46, c + nx * sg * 66 - ax * 60], 1, 3)], fill=cream, width=9
        )
    d.polygon([(700, 560), (800, 520), (905, 600), (930, 860), (900, 1130), (760, 1130), (752, 860), (690, 760)], fill=black)
    d.ellipse([740, 372, 868, 524], fill=black)
    d.polygon([(700, 380), (900, 356), (890, 398), (720, 420)], fill=black)
    d.line([(740, 600), (600, 560), (628, 470)], fill=black, width=54, joint="curve")
    d.line([(790, 640), (700, 830), (560, 838)], fill=black, width=52, joint="curve")
    d.ellipse([592, 420, 660, 500], fill=black)
    d.ellipse([520, 806, 592, 872], fill=black)
    put(d, "JAZZ", "impact", 60, cream, 60, px=330, anchor="la")
    y = put(d, "IN CORTILE", "impact", 1128, cream, 60, wide=880, most=190, anchor="la")
    put(d, "ogni giovedì, quando fa buio. portate una sedia.", "thin", y + 22, black, 60, wide=870, anchor="la")
    return im


def lost_cat():
    im, d = sheet((226, 224, 216))
    ink = (24, 24, 26)
    put(d, "SMARRITO", "black", 26, ink, wide=880)
    L = Image.new("L", (PW, PH), 0)
    g = ImageDraw.Draw(L)
    g.rectangle([130, 252, 870, 850], fill=70)
    g.polygon([(300, 420), (300, 270), (430, 356)], fill=205)
    g.polygon([(700, 420), (712, 268), (578, 352)], fill=205)
    g.ellipse([270, 330, 732, 760], fill=205)
    g.ellipse([210, 700, 800, 1100], fill=190)
    g.polygon([(324, 398), (322, 308), (398, 360)], fill=120)
    g.polygon([(676, 396), (684, 306), (606, 358)], fill=120)
    for x in (398, 604):
        g.ellipse([x - 52, 500, x + 52, 586], fill=245)
        g.ellipse([x - 17, 502, x + 17, 584], fill=8)
        g.ellipse([x - 6, 516, x + 10, 536], fill=255)
    g.ellipse([420, 604, 582, 716], fill=236)
    g.polygon([(472, 612), (530, 612), (501, 646)], fill=60)
    g.line([(501, 646), (501, 672), (462, 690)], fill=40, width=6)
    g.line([(501, 672), (540, 690)], fill=40, width=6)
    for sg in (-1, 1):
        for k in range(3):
            g.line([(501 + sg * 74, 648 + k * 16), (501 + sg * 330, 610 + k * 46)], fill=250, width=4)
        for k in range(4):
            g.line([(501 + sg * (150 + k * 8), 400 + k * 62), (501 + sg * (232 - k * 4), 420 + k * 60)], fill=96, width=20)
    for x in (440, 501, 562):
        g.line([(x, 344 + abs(x - 501) * 0.2), (501 + (x - 501) * 0.7, 456)], fill=96, width=20)
    g.rectangle([0, 850, PW, PH], fill=0)
    g.rectangle([0, 0, 129, PH], fill=0)
    g.rectangle([871, 0, PW, PH], fill=0)
    y, x = np.mgrid[:PH, :PW]
    v = gaussian_filter(np.asarray(L).astype(float), 3) / 255
    v = np.clip((v - 0.5) * 1.5 + 0.52 + np.random.default_rng(3).normal(0, 0.10, v.shape), 0, 1)
    u, w = (x + y) / 9.0, (x - y) / 9.0
    dots = (np.sin(u * np.pi) * np.sin(w * np.pi) * 0.5 + 0.5) < v**0.8
    pic = Image.fromarray(np.where(dots[..., None], np.array([222, 220, 212]), np.array([30, 30, 33])).astype("u1"))
    im.paste(pic.crop((130, 252, 870, 850)), (130, 252))
    d = ImageDraw.Draw(im)
    d.rectangle([130, 252, 870, 850], outline=ink, width=5)
    y = put(d, "GATTO ROSSO", "black", 868, ink, wide=740)
    y = put(d, "Si chiama Cesare. Non risponde,", "bold", y + 20, ink, wide=800)
    y = put(d, "ma non rispondeva neanche prima.", "bold", y + 14, ink, wide=800)
    rng = np.random.default_rng(8)
    for k in range(11):  # the strips to tear off, and nobody's number on them
        x0 = k * PW / 11
        d.line([(x0, 1235), (x0, PH)], fill=(120, 118, 112), width=3)
        if k in (2, 3, 7):
            d.rectangle([x0 + 2, 1240, x0 + PW / 11 - 1, PH], fill=(1, 2, 3))
            continue
        s = Image.new("L", (185, 60))
        ImageDraw.Draw(s).text((92, 30), "CESARE", 255, font=face("bold", 36), anchor="mm")
        s = s.rotate(90, expand=True)
        im.paste(ink, (int(x0 + 16), 1238), s)
    return im


def pottery():
    im, d = sheet((236, 226, 202))
    clay, dark, blue = (184, 82, 44), (58, 34, 26), (36, 66, 92)
    y = put(d, "CORSO DI", "deco", 60, dark, 70, px=92, anchor="la")
    put(d, "CERAMICA", "deco", y + 14, clay, 64, wide=870, anchor="la")
    d.rectangle([0, 1046, PW, 1200], fill=blue)

    def pot(cx, by, h, prof, col, bands=()):
        t = np.linspace(0, 1, 90)
        w = CubicSpline(*np.array(prof).T)(t)
        L = [(cx - a, by - h * b) for a, b in zip(w, t)]
        R_ = [(cx + a, by - h * b) for a, b in zip(w, t)]
        d.polygon(L + R_[::-1], fill=col)
        d.polygon([(cx + a * 0.42, by - h * b) for a, b in zip(w, t)] + R_[::-1], fill=tuple(int(v * 0.78) for v in col))
        d.ellipse([cx - w[-1], by - h - w[-1] * 0.2, cx + w[-1], by - h + w[-1] * 0.2], fill=tuple(int(v * 0.5) for v in col))
        for b0, b1, c in bands:
            i = (t >= b0) & (t <= b1)
            d.polygon([p for p, k in zip(L, i) if k] + [p for p, k in zip(R_, i) if k][::-1], fill=c)

    pot(
        330,
        1110,
        640,
        [(0, 96), (0.12, 120), (0.45, 205), (0.72, 120), (0.86, 74), (1, 112)],
        clay,
        ((0.40, 0.44, dark), (0.47, 0.49, dark), (0.60, 0.61, dark)),
    )
    d.line([tuple(p) for p in bend_([(420, 600), (540, 640), (520, 800), (500, 830)], 1, 2)], fill=clay, width=30)
    pot(668, 1120, 340, [(0, 70), (0.2, 132), (0.6, 168), (0.9, 120), (1, 132)], (214, 178, 122), ((0.5, 0.7, clay),))
    pot(868, 1112, 210, [(0, 46), (0.5, 74), (1, 88)], dark, ((0.7, 0.78, (214, 178, 122)),))
    y = put(d, "Il martedì sera, in fondo al cortile.", "book", 1228, dark, 70, wide=820, anchor="la")
    put(d, "Mani sporche garantite.", "thin", y + 20, clay, 70, px=66, anchor="la")
    return im


def cinema():
    im, d = sheet((18, 30, 58))
    gold, pale = (240, 186, 66), (232, 226, 206)
    rng = np.random.default_rng(5)
    [
        d.ellipse([x, y, x + r, y + r], fill=pale)
        for x, y, r in zip(rng.uniform(20, 980, 70), rng.uniform(20, 760, 70), rng.uniform(2, 7, 70))
    ]
    d.polygon([(500, 1010), (120, 330), (880, 330)], fill=(62, 74, 98))
    d.rectangle([110, 300, 890, 700], fill=pale)
    d.ellipse([392, 372, 632, 612], fill=gold)
    d.ellipse([462, 350, 690, 578], fill=pale)
    d.polygon(
        [(110, 700), (110, 620), (250, 560), (380, 640), (520, 580), (690, 660), (800, 600), (890, 640), (890, 700)], fill=(18, 30, 58)
    )
    for row, (y, r, n) in enumerate(((900, 40, 11), (1000, 52, 9), (1120, 70, 7))):
        for k in range(n):
            x = PW * (k + 0.5 + 0.25 * (row % 2)) / n + rng.normal(0, 9)
            c = tuple(int(v * (1 - 0.28 * row)) for v in (12, 18, 34))
            d.ellipse([x - r, y - r * 1.2, x + r, y + r], fill=c)
            d.rounded_rectangle([x - r * 1.75, y + r * 0.8, x + r * 1.75, y + r * 5], r, fill=c)
    y = put(d, "CINEMA", "impact", 30, gold, wide=880, most=250)
    put(d, "SUL TETTO", "impact", 1140, gold, wide=860, most=180)
    put(d, "solo film che finiscono prima del freddo", "thin", 1330, pale, wide=860)
    return im


def noise_():
    im, d = sheet((225, 221, 209))
    k = (18, 17, 19)
    red = (196, 30, 34)
    rng = np.random.default_rng(17)
    d.rectangle([0, 0, PW, 1010], fill=red)
    for i, (x, h) in enumerate(((160, 640), (420, 760), (700, 690), (900, 540))):
        d.line([(x, 1010), (x, 1010 - h)], fill=k, width=20)
        d.line([tuple(p) for p in bend_([(x, 1010 - h), (x + 20, 950 - h), (x + 90, 930 - h)], 1, 2)], fill=k, width=16)
        d.polygon([(x + 60, 930 - h), (x + 170, 930 - h), (x + 142, 890 - h), (x + 86, 890 - h)], fill=k)
        d.polygon(
            [(x + 70, 936 - h), (x + 160, 936 - h), (x + 330, 1010), (x - 60, 1010)], fill=(232, 196, 92) if i % 2 else (225, 221, 209)
        )
        d.line([(x, 1010), (x, 1010 - h)], fill=k, width=20)
    d.rectangle([0, 985, PW, 1010], fill=k)
    y = put(d, "I LAMPIONI", "impact", 1024, k, wide=930, most=230)
    d.rectangle([40, y + 16, 960, y + 84], fill=k)
    put(d, "DAL VIVO  +  CHI C'È, C'È", "narrow", y + 22, (225, 221, 209), wide=860, most=58)
    put(d, "sabato, finché non chiamano i vigili", "type", y + 100, k, wide=900)
    return im


def guitar():
    im, d = sheet((244, 200, 52))
    k, w = (28, 26, 30), (250, 244, 226)
    g = Image.new("RGBA", (PW, PW))
    e = ImageDraw.Draw(g)
    wood = (176, 84, 36, 255)
    q = bend_(
        [
            (500, 420),
            (590, 420),
            (640, 500),
            (608, 590),
            (660, 660),
            (690, 780),
            (620, 890),
            (500, 916),
            (380, 890),
            (310, 780),
            (340, 660),
            (392, 590),
            (360, 500),
            (410, 420),
            (500, 420),
        ],
        1,
        1.0,
    )
    e.polygon([tuple(p) for p in q], fill=(110, 48, 22, 255))
    e.polygon([tuple((p - [500, 670]) * 0.94 + [500, 670]) for p in q], fill=wood)
    e.ellipse([436, 560, 564, 688], fill=(30, 18, 14, 255))
    e.rectangle([468, 60, 532, 600], fill=(52, 30, 22, 255))
    e.polygon([(456, 60), (544, 60), (556, -60), (444, -60)], fill=(52, 30, 22, 255))
    e.rectangle([420, 768, 580, 796], fill=(40, 24, 18, 255))
    [e.line([(468, y), (532, y)], fill=(210, 196, 160, 255), width=4) for y in (110, 160, 214, 262, 310, 354, 396, 436, 474, 510)]
    [e.line([(474 + i * 10.4, -40), (470 + i * 12, 780)], fill=(236, 228, 206, 255), width=2) for i in range(6)]
    g = g.rotate(-24, resample=Image.BICUBIC, center=(500, 620))
    im.paste(g, (70, 250), g)
    d = ImageDraw.Draw(im)
    y = put(d, "LEZIONI DI", "black", 40, k, 60, wide=620, anchor="la")
    put(d, "CHITARRA", "black", y + 10, k, 56, wide=880, anchor="la")
    y = put(d, "anche per chi", "serif", 640, k, 60, px=54, anchor="la")
    y = put(d, "ha i vicini", "serif", y + 6, k, 60, px=54, anchor="la")
    put(d, "Tre accordi la prima settimana.", "bold", 1240, k, wide=860)
    put(d, "Il quarto è a parte.", "bold", 1316, k, wide=520)
    return im


POSTERS = [concert, lost_cat, pottery, cinema, noise_, guitar]


def poster(i, S=512):
    """One of the six as it is after a winter: glued with a brush, creased, torn at the edges by who had nothing else to do. The last one has come half off."""
    z = 2
    im = POSTERS[i]().resize((S * z, S * z), Image.LANCZOS)
    a = np.asarray(im).astype(float) / 255
    tornoff = (a.max(2) < 0.013) & (a[..., 2] > a[..., 0]) if i == 1 else np.zeros(a.shape[:2], bool)
    c = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    N = S * z
    rng = np.random.default_rng(40 + i)
    n = lambda s, *q: (lambda v: v / v.std())(gaussian_filter(rng.normal(size=(N, N)), s, *q))
    y, x = (np.mgrid[:N, :N] + 0.5) / N
    fold = n((60, 26))
    crease = np.clip(1 - np.abs(fold) / 0.06, 0, 1) * (n(70) > 0.1)
    light = np.gradient(n((90, 30)), axis=1)
    light = light / light.std()
    c = c * (0.80 + 0.045 * light + 0.03 * n(40))[..., None] * (1 - 0.16 * crease)[..., None]
    run = np.clip(n((90, 5)) - 1.0, 0, 1)
    c = c * (1 - 0.28 * run * np.clip(y * 1.3, 0, 1))[..., None]
    pale = np.array([0.52, 0.49, 0.43])
    c = c * 0.94 + pale * 0.06 * (1 + 0.3 * n(20))[..., None]
    e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    jag = 0.006 * n(3) + 0.012 * n(14)
    bite = np.zeros_like(e)
    for _ in range(4 + i % 3):
        s_, t = rng.integers(4), rng.uniform(0.05, 0.95)
        p = [(0, t), (1, t), (t, 0), (t, 1)][s_]
        rx, ry = rng.uniform(0.03, 0.15), rng.uniform(0.03, 0.10)
        q = 1 - np.hypot((x - p[0]) / (rx if s_ > 1 else ry), (y - p[1]) / (ry if s_ > 1 else rx))
        bite = np.maximum(bite, q * 0.10)
    keep = e - 0.012 + np.minimum(jag, 0.02) - np.clip(bite + 0.2 * jag, 0, 1)
    al = np.clip(keep / 0.004, 0, 1)
    fibre = np.clip(1 - keep / (0.012 + 0.006 * np.abs(n(5))), 0, 1) * (keep > 0) * (bite > 0.002)
    c = c * (1 - fibre[..., None]) + np.array([0.60, 0.58, 0.53]) * fibre[..., None]  # torn paper shows its white
    hole = np.clip((n(26) - 2.25) * 6, 0, 1)
    al = al * (1 - hole * 0.96)
    al = np.where(tornoff, 0, al)
    if (
        i == 5
    ):  # glue gave up at one corner: the sheet hangs forward, its back is grey, and behind it there is wall with some paper left on it
        A_, B_ = np.array([0.30, 0.0]), np.array([1.0, 0.50])
        t = (B_ - A_) / np.linalg.norm(B_ - A_)
        nn = np.array([t[1], -t[0]])
        s = (x - A_[0]) * nn[0] + (y - A_[1]) * nn[1]
        s = s + 0.010 * np.sin(((x - A_[0]) * t[0] + (y - A_[1]) * t[1]) * 9)
        gone = s > 0
        mx, my = x - 2 * s * nn[0], y - 2 * s * nn[1]
        back = (s <= 0) & (mx > 0.02) & (mx < 0.985) & (my > 0.015) & (my < 0.98) & (s > -0.34)
        scraps = np.clip((n(9) - 0.75) * 3, 0, 1) * gone * al * 0.75
        shade = np.clip(1 + s / 0.5, 0, 1)
        near = gaussian_filter(back.astype(float), 14)
        c = c * (1 - 0.55 * near * ~back)[..., None]
        roll = np.clip(-s / 0.09, 0, 1)
        paper = np.array([0.50, 0.475, 0.42]) * (0.52 + 0.55 * np.sin(np.clip(roll, 0, 1) * np.pi * 0.5) + 0.03 * n(18))[..., None]
        c = np.where(back[..., None], paper, np.where(gone[..., None], np.array([0.50, 0.47, 0.41]) * (1 + 0.1 * n(6))[..., None], c))
        al = np.where(back, 1, np.where(gone, scraps, al))
        sh = np.clip(1 - s / 0.05, 0, 1) * gone * (al < 0.3)
        c = np.where((sh > 0.02)[..., None] & (al < 0.3)[..., None], 0.02, c)
        al = np.maximum(al, sh * 0.55 * ((mx > 0.02) & (my > 0.015)))
    half = lambda v: v.reshape(S, z, S, z, -1).mean((1, 3))
    a_ = half(al)[..., 0]
    return half(c * al[..., None]) / np.maximum(a_, 1e-3)[..., None], a_


if __name__ == "__main__":
    wall = np.array([0.42, 0.32, 0.21])
    H = Image.new("RGB", (2048, 512 * 5))
    show = lambda c, a: Image.fromarray((np.clip(c * a[..., None] + wall * (1 - a[..., None]), 0, 1) ** (1 / 2.2) * 255).astype("u1"))
    for k in range(16):
        H.paste(show(*signature(k)), ((k % 4) * 512, (k // 4) * 256))
    H.paste(show(*piece()), (0, 1024))
    [H.paste(show(*buff(k)), (1024 + k * 512, 1024)) for k in (0, 1)]
    [H.paste(show(*poster(k)).resize((362, 512)), (k * 341, 1536 if k < 6 else 2048)) for k in range(6)]
    H.crop((0, 0, 2048, 2048)).save(sys.argv[1])
