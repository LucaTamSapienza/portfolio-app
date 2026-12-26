"""Where everything sits on the motherboard, in millimetres from its bottom left corner as seen from the side of the
components (the sockets for the outside world are on the left). Read by the painter of the board and by its modeller."""

import random

W, H = 244.0, 305.0
HOLES = [(6.3, 298.5), (6.3, 141), (6.3, 12), (163, 298.5), (163, 141), (163, 12), (237.5, 298.5), (237.5, 141), (237.5, 12)]
SOCKET = (96, 226, 46, 46)
DIMM = [(158 + 9.6 * i, 146, 140) for i in range(4)]  # left of slot, bottom, length
SLOTS = [("x1", 47, 126), ("x16", 47, 105), ("x1", 47, 84), ("x1", 47, 64), ("x16", 47, 44), ("x1", 47, 24)]
SLOT_L = {"x1": 25, "x16": 89}
SINKS = [("vrm", 33, 224, 22, 78), ("top", 94, 282, 74, 20), ("hub", 188, 82, 52, 48)]
ATX, EPS, BATTERY = (238, 205, 9.5, 52), (44, 297, 19, 11), (152, 121, 20)
SATA = [(236, 60 + 15 * i) for i in range(3)]
IO = [
    ("ps2", 3, 288, 15, 14, 24),
    ("usb", 3, 268, 15, 14, 16),
    ("dvi", 3, 243, 14, 38, 15),
    ("hdmi", 3, 215, 12, 16, 7),
    ("usb", 3, 195, 15, 14, 16),
    ("lan", 3, 176, 17, 16, 28),
    ("audio", 3, 154, 14, 17, 34),
]


def _rects():
    r = (
        [(SOCKET[0], SOCKET[1], 62, 78), (ATX[0], ATX[1], 14, 58), (EPS[0], EPS[1], 24, 16), (BATTERY[0], BATTERY[1], 24, 24)]
        + [(x, y, w + 3, h + 3) for _, x, y, w, h in SINKS]
        + [(x + 3.5, y + l / 2, 9.6, l + 6) for x, y, l in DIMM]
    )
    r += (
        [(x + SLOT_L[k] / 2, y, SLOT_L[k] + 8, 10) for k, x, y in SLOTS]
        + [(x - 2, y, 20, 16) for x, y in SATA]
        + [(x + w / 2, y, w + 6, h + 3) for _, x, y, w, h, _ in IO]
        + [(x, y, 12, 12) for x, y in HOLES]
    )
    return r


def plan(seed=5):
    """The small ones: electrolytic cans, chokes, chips and the dust of resistors."""
    R = random.Random(seed)
    used = _rects()
    out = []
    clear = lambda x, y, w, h, m: (
        x - w / 2 > 2
        and x + w / 2 < W - 2
        and y - h / 2 > 2
        and y + h / 2 < H - 2
        and all(abs(x - a) * 2 >= w + c + m or abs(y - b) * 2 >= h + d + m for a, b, c, d in used)
    )

    def add(kind, x, y, w, h, z, turn=0, m=0.8, force=False):
        if force or clear(x, y, w, h, m):
            used.append((x, y, w, h))
            out.append(dict(k=kind, x=x, y=y, w=w, h=h, z=z, t=turn))
            return True

    for i in range(7):
        add("choke", 52.5, 192 + i * 10.6, 8.6, 9, 5, force=True)
    for i in range(6):
        add("choke", 66 + i * 11.2, 267.5, 9.6, 8, 5, force=True)
    for i in range(8):
        add("can", 61.5, 189 + i * 9.4, 6.3, 6.3, 8.2, force=True)
    for i in range(6):
        add("can", 134.5, 196 + i * 10, 6.3, 6.3, 8.2, force=True)
    for i in range(5):
        add("can", 14 + (i % 2) * 9, 30 + i * 11, 6.3, 6.3, 9.5)
    for x, y in ((222, 130), (212, 128), (146, 138), (146, 100), (120, 134), (226, 24), (90, 12), (206, 20)):
        add("can", x, y, 6.3, 6.3, 8.2)
    for x, y, w, h in (
        (17, 96, 9, 9),
        (38, 142, 10, 10),
        (30, 116, 7, 7),
        (208, 122, 6, 5),
        (168, 42, 14, 14),
        (222, 44, 7, 5),
        (150, 60, 5, 6),
        (122, 142, 6, 5),
        (188, 30, 8, 8),
        (150, 82, 5, 8),
        (200, 298, 6, 5),
        (216, 292, 5, 4),
    ):
        add("chip", x, y, w, h, 1.1)
    for x, y, n in ((70, 5, 10), (104, 5, 10), (138, 5, 9), (178, 5, 9), (205, 6, 8)):
        add("pins", x, y, n * 2.54, 5.1, 8.5, force=True)
    for x, y, n in ((150, 296, 4), (128, 296, 4), (232, 168, 4), (214, 5, 4)):
        add("pins", x, y, n * 2.54, 3, 8.5)
    n = 0
    for _ in range(20000):  # they come in families: rows of the same piece, never one alone
        k, w, h, z = R.choice(
            [("res", 1.6, 0.8, 0.45)] * 3
            + [("cap", 1.6, 0.8, 0.8)] * 4
            + [("cap", 2.0, 1.25, 1.1), ("res", 1.0, 0.5, 0.35), ("mos", 5.2, 6.1, 1.1), ("sot", 2.9, 1.6, 1.0), ("diode", 4.2, 2.6, 2)]
        )
        up = R.random() < 0.5
        w, h = (h, w) if up else (w, h)
        x, y = R.uniform(4, W - 4), R.uniform(4, H - 4)
        m = R.choice([1, 2, 3, 3, 4, 6]) if w * h < 4 else R.choice([1, 1, 2, 3])
        for i in range(m):
            if add(k, x + (i * (w + 0.9) if up else 0), y + (0 if up else i * (h + 0.9)), w, h, z, int(up), 0.5):
                n += 1
        if n > 430:
            break
    return out
