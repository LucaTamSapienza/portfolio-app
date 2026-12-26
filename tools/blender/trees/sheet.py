"""Where things are on the leaf sheet, 2048 x 2048, pixels from the top left. Upper half: sprays. Lower half: whole trees seen from far."""

SIZE = 2048
CELLS = {  # x0, y0, x1, y1; every spray grows from the middle of the bottom edge
    "pine0": (0, 0, 512, 512),
    "pine1": (512, 0, 1024, 512),
    "pine2": (1024, 0, 1536, 512),
    "pine_top": (1536, 0, 2048, 512),
    "cypress0": (0, 512, 256, 1024),
    "cypress1": (256, 512, 512, 1024),
    "plane": (512, 512, 1024, 1024),
    "lemon": (1024, 512, 1408, 896),
    "lemon_skin": (1408, 512, 1536, 640),
    "pink": (1536, 512, 1792, 1024),
    "white": (1792, 512, 2048, 1024),
    "holm0": (1408, 640, 1536, 896),
    "holm1": (1024, 896, 1280, 1024),
    "holm2": (1280, 896, 1536, 1024),
}
PAD = 5


def uv(name, box=None):
    x0, y0, x1, y1 = box or CELLS[name]
    return ((x0 + PAD) / SIZE, (y0 + PAD) / SIZE, (x1 - PAD) / SIZE, (y1 - PAD) / SIZE)


UV = {k: uv(k) for k in CELLS}
