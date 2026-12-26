# Paints the boards of the computer: copper under lacquer, holes, white writing, gold. No brand, only the numbers of the parts.
#   uvrun.sh pc_art.py OUT      writes board_{c,h,r,m}.png and card_{c,h,r,m}.png
import random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).parent))
import pc_plan as P

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
FONT = lambda s: ImageFont.load_default(size=max(6, s))


class Board:
    def __init__(s, w, h, k, seed):
        s.w, s.h, s.k = w, h, k
        s.size = (int(w * k), int(h * k))
        s.R = random.Random(seed)
        new = lambda: Image.new("L", s.size, 0)
        s.copper, s.gold, s.ink, s.tin, s.hole = new(), new(), new(), new(), new()
        s.d = {n: ImageDraw.Draw(getattr(s, n)) for n in ("copper", "gold", "ink", "tin", "hole")}

    def p(s, x, y):
        return (x * s.k, (s.h - y) * s.k)

    def line(s, on, pts, w):
        s.d[on].line([s.p(*q) for q in pts], fill=255, width=max(1, round(w * s.k)), joint="curve")

    def dot(s, on, x, y, r, v=255):
        a, b = s.p(x, y)
        r *= s.k
        s.d[on].ellipse((a - r, b - r, a + r, b + r), fill=v)

    def box(s, on, x, y, w, h, fill=255, line=None):
        a, b = s.p(x - w / 2, y + h / 2), s.p(x + w / 2, y - h / 2)
        if line:
            s.d[on].rectangle((*a, *b), outline=255, width=max(1, round(line * s.k)))
        else:
            s.d[on].rectangle((*a, *b), fill=fill)

    def text(s, x, y, t, mm=1.6, turn=0):
        f = FONT(int(mm * s.k * 1.25))
        q = Image.new("L", (int(len(t) * mm * s.k) + 8, int(mm * s.k * 1.7) + 4), 0)
        ImageDraw.Draw(q).text((2, 1), t, font=f, fill=255)
        q = q.rotate(turn, expand=True)
        a, b = s.p(x, y)
        s.ink.paste(255, (int(a - q.width / 2), int(b - q.height / 2)), q)

    def bus(s, a, b, n, pitch, w=0.16, first="x", wiggle=0):
        """n lines side by side that leave together, turn at 45 degrees and arrive together."""
        for i in range(n):
            o = (i - (n - 1) / 2) * pitch
            (x0, y0), (x1, y1) = a, b
            if first == "x":
                x0, y0, x1, y1 = x0, y0 + o, x1, y1 + o
                dy = y1 - y0
                sg = 1 if x1 > x0 else -1
                m = (x0 + x1) / 2 - sg * abs(dy) / 2 - np.sign(dy) * o * 0.41 * sg
                q = [(x0, y0), (m, y0), (m + sg * abs(dy), y1), (x1, y1)]
            else:
                x0, y0, x1, y1 = x0 + o, y0, x1 + o, y1
                dx = x1 - x0
                sg = 1 if y1 > y0 else -1
                m = (y0 + y1) / 2 - sg * abs(dx) / 2 - np.sign(dx) * o * 0.41 * sg
                q = [(x0, y0), (x0, m), (x1, m + sg * abs(dx)), (x1, y1)]
            if wiggle and i % 3 == 1:  # lengthened so that all signals arrive at the same instant
                (xa, ya), (xb, yb) = q[2], q[3]
                m2 = []
                c = 9
                for j in range(c + 1):
                    t = 0.15 + 0.7 * j / c
                    e = (0.32 if j % 2 else -0.32) * (0 < j < c)
                    m2.append((xa + (xb - xa) * t + (e if first != "x" else 0), ya + (yb - ya) * t + (e if first == "x" else 0)))
                q = q[:3] + m2 + q[3:]
            s.line("copper", q, w)
            s.dot("gold", *q[0], 0.3)
            s.dot("hole", *q[0], 0.14)
            s.dot("gold", *q[-1], 0.3)
            s.dot("hole", *q[-1], 0.14)

    def walk(s, n):
        for _ in range(n):
            x, y = s.R.uniform(3, s.w - 3), s.R.uniform(3, s.h - 3)
            q = [(x, y)]
            a = s.R.randrange(8)
            for _ in range(s.R.randint(2, 6)):
                l = s.R.uniform(3, 26)
                a += s.R.choice((-1, 0, 1))
                x += np.cos(a * np.pi / 4) * l
                y += np.sin(a * np.pi / 4) * l
                x, y = np.clip(x, 2, s.w - 2), np.clip(y, 2, s.h - 2)
                q.append((x, y))
            m = s.R.choice((1, 1, 2, 3, 4))
            for i in range(m):
                s.line("copper", [(a_ + i * 0.42, b_ + i * 0.42) for a_, b_ in q], s.R.choice((0.14, 0.16, 0.2, 0.35)))
            for e in (q[0], q[-1]):
                s.dot("gold", *e, 0.32)
                s.dot("hole", *e, 0.15)

    def vias(s, n, stitch=True):
        for _ in range(n):
            x, y = s.R.uniform(3, s.w - 3), s.R.uniform(3, s.h - 3)
            s.dot("copper", x, y, 0.42)
            s.dot("hole", x, y, 0.13)
        if stitch:
            for i in range(int(s.w / 4)):
                [s.dot("hole", 2 + i * 4, y, 0.2) for y in (1.2, s.h - 1.2)]
            for i in range(int(s.h / 4)):
                [s.dot("hole", x, 2 + i * 4, 0.2) for x in (1.2, s.w - 1.2)]

    def save(s, name, base, light, seed=1):
        A = {
            n: np.asarray(getattr(s, n).filter(ImageFilter.GaussianBlur(0.6)), "f4") / 255 for n in ("copper", "gold", "ink", "tin", "hole")
        }
        rng = np.random.default_rng(seed)
        weave = np.zeros(s.size[::-1], "f4")
        y, x = np.mgrid[: s.size[1], : s.size[0]]
        weave = (np.sin(x * 0.9) * np.sin(y * 0.9)) * 0.5 + gaussian_filter(rng.normal(size=weave.shape), 14) * 6
        base, light = np.array(base), np.array(light)
        c = base * (1 + weave[..., None] * 0.06)
        c = c + (light - c) * (A["copper"][..., None] * 0.85)
        c = c + (np.array([196, 160, 92]) - c) * A["gold"][..., None] * 0.9
        c = c + (np.array([172, 174, 172]) - c) * A["tin"][..., None]
        ink = np.clip(A["ink"] * (1 - A["gold"]) * (0.86 + 0.1 * gaussian_filter(rng.normal(size=weave.shape), 3) * 6), 0, 1)[..., None]
        c = c + (np.array([206, 208, 204]) - c) * ink
        c = c * (1 - 0.9 * A["hole"][..., None]) + 8 * A["hole"][..., None]
        h = 0.45 + 0.25 * A["copper"] + 0.3 * A["gold"] + 0.12 * A["ink"] + 0.35 * A["tin"] - 0.45 * A["hole"]
        r = 0.42 - 0.06 * A["copper"] + 0.18 * A["ink"] - 0.14 * A["gold"] - 0.1 * A["tin"]
        m = np.clip(A["gold"] + A["tin"], 0, 1) * (1 - A["hole"])
        for n, v in (("c", c), ("h", h * 255), ("r", r * 255), ("m", m * 255)):
            Image.fromarray(np.clip(v, 0, 255).astype("u1")).save(OUT / f"{name}_{n}.png")


b = Board(P.W, P.H, 8.2, 3)
small = P.plan()
cx, cy = P.SOCKET[:2]
cnt = {}
for x, y, w, h in ((60, 230, 34, 80), (100, 268, 90, 14), (222, 215, 30, 70), (30, 60, 44, 90)):
    b.box("copper", x, y, w, h, 120)  # wide pours of copper that carry the power
b.bus((cx + 24, cy + 14), (157, cy + 22), 22, 0.62, wiggle=1)
b.bus((cx + 24, cy - 14), (157, cy - 30), 22, 0.62, wiggle=1)
b.bus((cx - 4, cy - 26), (92, 112), 18, 0.7, first="y")
b.bus((cx + 14, cy - 26), (182, 108), 14, 0.6, first="y")
b.bus((162, 78), (138, 46), 16, 0.6)
b.bus((164, 92), (76, 66), 4, 0.6)
b.bus((164, 70), (76, 85), 4, 0.6)
b.bus((214, 78), (228, 75), 12, 0.7)
b.bus((180, 56), (140, 8), 12, 0.7, first="y")
b.bus((196, 56), (205, 9), 10, 0.6, first="y")
b.bus((20, 175), (30, 122), 8, 0.6, first="y")
for i in range(3):
    b.bus((194 + i * 3, 142), (192 + i * 6, 108), 5, 0.5, first="y")
b.walk(230)
b.vias(1500)
b.d["copper"].line([b.p(29, 4), b.p(29, 88), b.p(18, 100), b.p(18, 140)], fill=0, width=9)  # the quiet corner of the sound
for x, y in P.HOLES:
    b.dot("tin", x, y, 4.4)
    [b.dot("hole", x + 3.4 * np.cos(a), y + 3.4 * np.sin(a), 0.35) for a in np.arange(8) * np.pi / 4]
    b.dot("hole", x, y, 2.0)
b.box("ink", cx, cy, 60, 76, line=0.25)
for x, y, l in P.DIMM:
    b.box("ink", x + 3.5, y + l / 2, 8, l + 5, line=0.2)
for i, (x, y, l) in enumerate(P.DIMM):
    b.text(x + 3.5, y - 5.5, f"DIMM{'A' if i < 2 else 'B'}{i % 2 + 1}", 1.5, 90)
for i, (k, x, y) in enumerate(P.SLOTS):
    b.box("ink", x + P.SLOT_L[k] / 2, y, P.SLOT_L[k] + 5, 9, line=0.2)
    b.text(x + P.SLOT_L[k] + 12, y + 3, f"PCIE{i + 1}", 1.7)
for _, x, y, w, h in P.SINKS:
    b.box("ink", x, y, w + 2, h + 2, line=0.2)
b.text(224, 236, "ATX_PWR1", 1.6, 90)
b.text(62, 299, "CPU_PWR1", 1.6)
b.text(152, 107, "BAT1", 1.5)
b.text(228, 104, "SATA1  2  3", 1.4, 90)
for t, x in (("JAUD1", 62), ("JCOM1", 100), ("JUSB1", 134), ("JUSB2", 172), ("JFP1", 205)):
    b.text(x, 10.5, t, 1.6)
for q in small:
    k, x, y, w, h = q["k"], q["x"], q["y"], q["w"], q["h"]
    ref = {"can": "EC", "choke": "L", "chip": "U", "res": "R", "cap": "C", "mos": "Q", "sot": "Q", "diode": "D", "pins": "J"}[k]
    cnt[ref] = cnt.get(ref, 0) + 1
    if k == "can":
        b.dot("ink", x, y, w / 2 + 0.9)
        b.dot("copper", x, y, w / 2 + 0.6)
        a, c = b.p(x, y)
        r = (w / 2 + 0.9) * b.k
        b.d["ink"].ellipse((a - r + 2, c - r + 2, a + r - 2, c + r - 2), fill=0)
        b.d["ink"].pieslice((a - r, c - r, a + r, c + r), 0, 180, fill=255)
    elif k in ("res", "cap"):
        t = q["t"]
        e = 0.55
        [
            b.box("tin", x + (0 if t else s_ * (w / 2)), y + (s_ * (h / 2) if t else 0), w + 0.3 if t else e, e if t else h + 0.3)
            for s_ in (-1, 1)
        ]
    else:
        b.box("ink", x, y, w + 1, h + 1, line=0.16)
    if k not in ("res", "cap", "pins") or cnt[ref] % 3 == 0:
        b.text(
            x + (w / 2 + 1.3 if q["t"] else 0),
            y + (0 if q["t"] else h / 2 + 1.2),
            f"{ref}{cnt[ref]}",
            1.05 if k in ("res", "cap") else 1.3,
            90 if q["t"] else 0,
        )
b.save("board", (22, 24, 27), (50, 53, 57))

g = Board(266, 100, 6, 8)
g.box("copper", 133, 60, 240, 50, 110)
g.walk(120)
g.vias(900)
for i in range(82):
    if not 11 <= i < 13:
        g.box("gold", 45 + i * 1.0 + (1.5 if i > 11 else 0), 3.6, 0.72, 7)
for i in range(6):
    g.bus((30 + i * 30, 48), (40 + i * 30, 72), 8, 0.6, first="y")
for x, y in ((95, 28), (95, 78), (150, 28), (150, 78), (8, 50), (258, 50)):
    g.dot("tin", x, y, 3.2)
    g.dot("hole", x, y, 1.4)
for _ in range(260):
    x, y = g.R.uniform(8, 258), g.R.uniform(12, 94)
    [g.box("tin", x + s_ * 0.7, y, 0.5, 0.9) for s_ in (-1, 1)]
for i in range(8):
    g.box("ink", 78 + (i % 4) * 27, 24 if i < 4 else 84, 13, 10, line=0.2)
g.save("card", (20, 21, 23), (44, 46, 50))
print("ART", OUT)
