"""How cloth lies on somebody who has worn it all day: one picture for every stranger, half round from the front (left) to the back (right).
   uv run --with numpy --with pillow python tools/blender/folk/folds.py [picture.png]
Columns: a sleeve, a trouser leg, a chest with what hangs below it, then nothing for skin, hair and shoes. From the shoulder down.
Red and green: the slope, as in a normal map; blue: light and dark, half is none. Folds gather where a joint bends and where cloth lands."""
import io, sys, numpy as np
W, H = 512, 1024
# Metres of half a turn and of the whole height, for each column.
COLS = dict(sleeve=(0, 128, .20, .66), leg=(128, 256, .27, .94), chest=(256, 460, .50, .95))


def noise(rng, h, w, y, x):
    """Smooth noise of h by w cells read at y, x (0 to 1)."""
    g = rng.normal(size=(h + 2, w + 2)); a, b = np.clip(y, 0, .9999) * h, np.clip(x, 0, .9999) * w; i, j = a.astype(int), b.astype(int); f = lambda t: t * t * (3 - 2 * t); u, v = f(a - i), f(b - j)
    return (g[i, j] * (1 - v) + g[i, j + 1] * v) * (1 - u) + (g[i + 1, j] * (1 - v) + g[i + 1, j + 1] * v) * u


def ridge(t, sharp=1.7): return (.5 + .5 * np.cos(t)) ** sharp            # round on top, tight in the valley: cloth, not water
def bell(x, m, s): return np.exp(-((x - m) / s) ** 2)
def line(x, m, s): return np.exp(-((x - m) / s) ** 2)


def piece(kind, w, h, wide, tall, rng):
    v, u = np.mgrid[0:h, 0:w].astype(float); v, u = (v + .5) / h, (u + .5) / w; x, y = u * wide, v * tall; n = lambda a, b: noise(rng, a, b, v, u); warp = n(9, 3) * .9 + n(22, 6) * .35; z = np.zeros((h, w)); sew = np.zeros((h, w))
    if kind == "sleeve":
        inner = .35 + .65 * bell(u, 0, .45)
        z += .0060 * ridge(2 * np.pi * (y / .040 + .9 * u) + warp * 2.2) * bell(v, .50, .085) * inner; z += .0040 * ridge(2 * np.pi * (y / .055 - 1.1 * u) + warp * 2.6) * bell(v, .40, .12) * (.4 + .6 * u)
        z += .0036 * ridge(2 * np.pi * (y / .040 + .7 * np.sin(u * 5)) + warp * 2.8) * bell(v, .90, .055); z += .0050 * ridge(2 * np.pi * (x / .085 + y / .20) + warp * 1.6) * bell(v, .12, .15) * .8; hem = .955
    elif kind == "leg":
        z += .0036 * ridge(2 * np.pi * (y / .064 + 1.5 * u) + warp * 3.4) * bell(v, .515, .060) * (.25 + .75 * bell(u, 1, .5)); z += .0050 * ridge(2 * np.pi * (y / .062 - 1.5 * u) + warp * 2.0) * bell(v, .11, .055) * (.35 + .65 * bell(u, 0, .4))
        z += .0040 * ridge(2 * np.pi * (y / .058 + .9 * np.sin(u * 4 + 1)) + warp * 3.2) * bell(v, .895, .055); z += .0040 * ridge(2 * np.pi * (x / .11 + y / .5) + warp * 1.5, 1.2) * bell(v, .30, .16) + .0035 * ridge(2 * np.pi * (x / .10 - y / .45) + warp * 1.6, 1.2) * bell(v, .70, .13); hem = .952
        box = (np.abs(u - .74) < .15) & (v > .115) & (v < .235); edge = np.maximum(np.abs(u - .74) / .15, np.abs(v - .175) / .06); sew += line(edge, 1, .035) * (edge < 1.15); z += .0016 * box
    else:
        z += .0042 * ridge(2 * np.pi * (y / .074 + 1.4 * np.abs(u - .5)) + warp * 3.4) * bell(v, .50, .085) * (.4 + .6 * bell(u, .5, .35)); z += .0060 * ridge(2 * np.pi * (y / .11 + 1.6 * u) + warp * 2.0) * bell(v, .30, .11) * bell(u, .5, .26)
        z += .0050 * ridge(2 * np.pi * (x / .16 - y / .30) + warp * 1.8, 1.2) * bell(v, .22, .10) * bell(u, .85, .25); z += .0055 * ridge(2 * np.pi * (x / .10) + warp * 1.3, 1.1) * np.clip((v - .56) / .2, 0, 1); hem = 2; sew += line(u, 0, .008) * (v > .1) * 1.2 + .8 * line(v, .135 + .02 * u, .003) * (u > .55)
    z += .0007 * n(34, 9) + .00012 * n(110, 28); sew += line(u, .5, .012) * .8 + line(v, hem, .0045); z -= .0014 * np.clip(sew, 0, 1.3)
    sy, sx = np.gradient(z, tall / h, wide / w); from_ = z.copy()
    for _ in range(3): from_ = blur(from_, 9)
    light = .5 + np.clip((z - from_) * 50, -.20, .07) + .018 * n(40, 10) - .05 * np.clip(sew, 0, 1)
    if kind == "leg": light += .075 * bell(v, .30, .17) * bell(u, .1, .35) + .05 * bell(v, .55, .06) * bell(u, 0, .4)
    return sx, sy, light


def blur(a, k):
    for ax in (0, 1): p = np.pad(a, [(k, k) if i == ax else (0, 0) for i in (0, 1)], mode="edge"); c = np.cumsum(p, axis=ax); c = np.concatenate([np.zeros_like(c.take([0], ax)), c], ax); a = (c.take(range(2 * k + 1, c.shape[ax]), ax) - c.take(range(0, c.shape[ax] - 2 * k - 1), ax)) / (2 * k + 1)
    return a


def picture(path=None):
    from PIL import Image
    rng = np.random.default_rng(11); im = np.full((H, W, 3), .5)
    for kind, (a, b, wide, tall) in COLS.items(): sx, sy, light = piece(kind, b - a, H, wide, tall, rng); im[:, a:b] = np.stack([.5 - np.clip(sx, -1, 1) * .5, .5 + np.clip(sy, -1, 1) * .5, light], -1)
    b = io.BytesIO(); p = Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype("u1")); p.save(b, "WEBP", quality=90, method=6)
    if path: p.save(path)
    return b.getvalue()


if __name__ == "__main__": print(len(picture(sys.argv[1] if len(sys.argv) > 1 else None)) // 1024, "KB")
