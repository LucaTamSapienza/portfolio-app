# The few printed things: stickers of the parts, letters of the keys. Invented, with no brand.   uvrun.sh labels.py OUT
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import re

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
F = lambda s: ImageFont.load_default(size=s)
src = (Path(__file__).parent / "pc.py").read_text()
ns = {}
exec(src[src.index("ROWS =") : src.index("def keyboard")], ns)
names = ns["key_names"]()
im = Image.new("RGB", (1280, 1280), (20, 21, 23))
d = ImageDraw.Draw(im)
for i, k in enumerate(names):
    x, y = i % 10 * 128, i // 10 * 128
    n = len(k)
    d.text((x + (16 if n == 1 else 8), y + 6), k, font=F(62 if n == 1 else 40 if n < 4 else 28), fill=(196, 198, 200))
im.save(OUT / "keys.png")


def sticker(name, w, h, bg, fg, rows, bars=True):
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    y = int(h * 0.06)
    for t, s in rows:
        d.text((int(w * 0.05), y), t, font=F(int(h * s)), fill=fg)
        y += int(h * s * 1.35)
    if bars:
        x = int(w * 0.60)
        for i in range(38):
            q = 2 + (i * 7919 % 5)
            d.rectangle((x, int(h * 0.78), x + q, int(h * 0.93)), fill=fg if i % 2 == 0 else bg)
            x += q
        [d.line((int(w * 0.05), int(h * v), int(w * 0.95), int(h * v)), fill=fg, width=2) for v in (0.42, 0.74)]
    im.save(OUT / name)


sticker(
    "label_power.png",
    1240,
    660,
    (30, 31, 33),
    (190, 190, 186),
    [
        ("550 W", 0.17),
        ("AC INPUT 200-240V 5A 50Hz", 0.055),
        ("+12V 45A   +5V 20A   +3.3V 20A", 0.075),
        ("-12V 0.3A   +5VSB 3A", 0.06),
        ("NO SERVICEABLE PARTS INSIDE", 0.05),
    ],
)
sticker("label_disk.png", 700, 540, (36, 39, 44), (186, 190, 194), [("SSD", 0.2), ("240 GB  SATA III", 0.1), ("DC 5V 1.2A", 0.07)])
# the booklet that came with the board, open on the page everybody gets wrong, and a list on squared paper with things ticked off
import random


def booklet():
    im = Image.new("RGB", (1500, 1050), (196, 193, 184))
    d = ImageDraw.Draw(im)
    ink = (44, 45, 48)
    R = random.Random(3)
    for x0 in (70, 820):
        d.text((x0, 60), "2.3  Installing the memory" if x0 < 100 else "2.4  Front panel connector", font=F(38), fill=ink)
        y = 130
        for k in range(5):
            d.rectangle((x0, y, x0 + R.randint(420, 600), y + 7), fill=(112, 112, 112))
            y += 22
        for k in range(4):
            d.rectangle((x0, 640 + k * 24, x0 + R.randint(380, 600), 647 + k * 24), fill=(112, 112, 112))
        d.text((x0 + (0 if x0 < 100 else 580), 985), "18" if x0 < 100 else "19", font=F(26), fill=ink)
    d.rectangle((110, 270, 620, 600), outline=ink, width=4)  # the board, seen flat
    for k in range(4):
        d.rectangle((470 + k * 28, 300, 484 + k * 28, 520), outline=ink, width=3)
    d.rectangle((270, 320, 390, 440), outline=ink, width=4)
    d.ellipse((300, 350, 360, 410), outline=ink, width=3)
    [d.rectangle((150, 470 + k * 36, 400, 484 + k * 36), outline=ink, width=3) for k in range(3)]
    d.line((560, 200, 520, 292), fill=ink, width=6)
    d.polygon(((506, 278), (534, 288), (512, 306)), fill=ink)
    for r in range(2):
        for c in range(5):
            d.rectangle((900 + c * 90, 330 + r * 90, 940 + c * 90, 370 + r * 90), outline=ink, width=4)
            d.text((896 + c * 90, 290 if r == 0 else 470), ["PW+", "PW-", "RST", "LED+", "LED-"][c], font=F(20), fill=ink)
    d.rectangle((820, 780, 1430, 930), outline=ink, width=3)
    d.text((850, 800), "!", font=F(90), fill=ink)
    [d.rectangle((920, 815 + k * 26, 920 + R.randint(330, 480), 822 + k * 26), fill=(112, 112, 112)) for k in range(4)]
    for q in range(26):
        d.line((750 + q - 13, 0, 750 + q - 13, 1050), fill=tuple(int(196 - 5 * (13 - abs(q - 13)) * 0.8) for _ in range(3)))
    im.save(OUT / "manual.png")


def todo():
    im = Image.new("RGB", (740, 1050), (203, 201, 192))
    d = ImageDraw.Draw(im)
    [d.line((x, 0, x, 1050), fill=(158, 172, 190), width=2) for x in range(12, 740, 25)]
    [d.line((0, y, 740, y), fill=(158, 172, 190), width=2) for y in range(8, 1050, 25)]
    pen = (28, 40, 104)
    try:
        H = lambda s: ImageFont.truetype("/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf", s)
    except OSError:
        H = F
    R = random.Random(6)
    d.text((60, 40), "PEZZI", font=H(76), fill=pen)
    d.line((58, 128, 290, 122), fill=pen, width=5)
    for i, t in enumerate(("case", "alimentatore", "scheda madre", "processore", "dissipatore", "RAM 2x4", "SSD", "scheda video")):
        y = 165 + i * 88
        d.text((130 + R.randint(-6, 6), y + R.randint(-5, 5)), t, font=H(60), fill=pen)
        d.rectangle((62, y + 14, 100, y + 52), outline=pen, width=4)
        d.line((66, y + 34, 80, y + 50, 116, y - 2), fill=pen, width=6, joint="curve")
    d.text((90, 900), "pasta termica!!", font=H(62), fill=(150, 26, 24))
    d.line((88, 972, 480, 966), fill=(150, 26, 24), width=5)
    im.save(OUT / "todo.png")


booklet()
todo()
