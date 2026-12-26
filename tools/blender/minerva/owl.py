# The little owl of the coins of Athens, with her sprig of olive, as a height: 1 is as far as she comes out of the bronze.
# u runs to the right and v up, in heights of the bird; she stands on v = 0 and looks at whoever holds the coin.
import numpy as np

sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def turned(u, v, c, deg):
    a = np.radians(deg)
    x, y = u - c[0], v - c[1]
    return x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a)


def dome(d, step=0.30):
    """From the edge of a shape (d = 1) to its middle: a wall that stands up from the ground, then a round back."""
    return np.where(d < 1, step * sm(1, 0.93, d) + (1 - step) * np.sqrt(np.clip(1 - d * d, 0, 1)), 0)


def bar(u, v, a, b, ra, rb):
    a, b = np.array(a), np.array(b)
    w = b - a
    t = np.clip(((u - a[0]) * w[0] + (v - a[1]) * w[1]) / (w @ w), 0, 1)
    return np.hypot(u - a[0] - t * w[0], v - a[1] - t * w[1]) / (ra + (rb - ra) * t)


def leaf(u, v, a, b, wide, seed=0):
    a, b = np.array(a), np.array(b)
    w = b - a
    L = np.hypot(*w)
    w = w / L
    x, y = (u - a[0]) * w[0] + (v - a[1]) * w[1], (v - a[1]) * w[0] - (u - a[0]) * w[1]
    t = np.clip(x / L, 0, 1)
    y = y - 0.06 * L * np.sin(np.pi * t) * (1 if seed % 2 else -1)
    e = np.abs(y) / (wide * np.sin(np.pi * t**0.85) ** 0.8 + 1e-4)
    inside = (x > 0) & (x < L)
    return np.where(inside, dome(e, 0.45) * (1 - 0.55 * sm(0.16, 0.04, e)), 0) * sm(0, 0.06, t) * sm(1, 0.95, t)


def owl(u, v, detail=1.0):
    h = np.zeros_like(u, "f4")
    up = lambda new: np.maximum(h, new)
    # what she stands on, legs, claws
    h = up(0.20 * sm(0.016, 0.008, np.abs(v + 0.012)) * sm(0.40, 0.37, np.abs(u + 0.02)))
    for x in (0.015, 0.125):
        h = up(0.42 * dome(bar(u, v, (x - 0.02, 0.20), (x + 0.015, 0.035), 0.044, 0.024)))
        for dx in (-0.055, 0.012, 0.072):
            h = up(0.40 * dome(bar(u, v, (x + 0.012, 0.035), (x + 0.012 + dx, 0.008), 0.019, 0.012)))
    # tail: long feathers under the wing
    x, y = turned(u, v, (-0.150, 0.165), -24)
    d = np.maximum(np.abs(x) / (0.062 + 0.10 * (0.16 - y)), np.abs(y + 0.02) / 0.185)
    h = up(0.40 * dome(d**2, 0.7) * (1 - 0.30 * sm(0.30, 0.10, np.abs(((x / 0.034) % 1) - 0.5) * 2) * detail))
    # body, leaning forward on its legs
    x, y = turned(u, v, (0.015, 0.425), -17)
    d = np.hypot(x / (0.205 - 0.05 * y), y / 0.325)
    b = 0.92 * dome(d, 0.28)
    row = y / 0.052
    col = x / 0.046 + 0.5 * (np.floor(row) % 2)
    tuft = np.hypot((col % 1) - 0.5, ((row % 1) - 0.62) * 0.9)
    b = b - np.where((d < 0.9) & (y > -0.24), 0.085 * sm(0.30, 0.46, tuft), 0) * detail
    h = up(b)
    # wing: small feathers on the shoulder in rows, then a line, then the long ones
    x, y = turned(u, v, (-0.085, 0.395), -20)
    d = np.hypot(x / (0.125 + 0.06 * y), y / 0.30)
    w = 0.80 * dome(d, 0.20) + 0.20 * (d < 1) * sm(1, 0.9, d)
    r_ = (y - 0.02) / 0.050
    c_ = x / 0.042 + 0.5 * (np.floor(r_) % 2)
    scale = np.hypot((c_ % 1) - 0.5, ((r_ % 1) - 0.55))
    long_ = np.abs((((x + 0.10 * y) / 0.038) % 1) - 0.5) * 2
    w = (
        w
        - np.where(y > 0.02, 0.16 * sm(0.26, 0.44, scale), 0.20 * sm(0.34, 0.08, 1 - long_) + 0.10 * sm(0.014, 0.004, np.abs(y + 0.012)))
        * sm(1, 0.9, d)
        * detail
    )
    h = np.where(d < 1, np.maximum(w, h * 0.75), h * (1 - 0.45 * sm(1.10, 1.0, d) * (h > 0.3)))
    # head, as wide as two hands and flat on top, turned to us
    x, y = u - 0.055, v - 0.800
    d = (np.abs(x / 0.225) ** 2.5 + np.abs((y - 0.012 * np.cos(x * 9)) / np.where(y > 0, 0.150, 0.178)) ** 2.3) ** (1 / 2.4)
    hd = 1.0 * dome(d, 0.30)
    rad = np.hypot(x / 0.9, y)
    hd = hd - 0.05 * sm(0.35, 0.05, np.abs(((np.arctan2(y + 0.05, x) * 9 / np.pi) % 1) - 0.5) * 2) * sm(0.13, 0.19, rad) * detail
    for s in (-1, 1):
        q = np.hypot((x - s * 0.098), (y - 0.002))
        hd = np.where(d < 1, hd - 0.20 * sm(0.098, 0.080, q), hd)
        hd = (
            hd
            + 0.16 * np.exp(-(((q - 0.096) / 0.012) ** 2)) * (d < 1.0)
            + 0.40 * np.sqrt(np.clip(1 - (q / 0.050) ** 2, 0, 1))
            - 0.24 * np.sqrt(np.clip(1 - (q / 0.020) ** 2, 0, 1))
        )
        hd = hd + 0.20 * dome(bar(x, y, (s * 0.012, -0.018), (s * 0.150, 0.105), 0.017, 0.010), 0.5) * (d < 1)
    hd = hd + 0.34 * dome(bar(x, y, (0, -0.005), (0, -0.088), 0.027, 0.006), 0.4)
    h = np.where(d < 1.0, np.maximum(hd, h * 0.5), h * (1 - 0.5 * sm(1.10, 1.0, d) * (h > 0.3)))
    # the sprig, behind her: a stem, leaves in pairs, two olives
    u, v = (u + 0.235) / 0.86 - 0.25, (v - 0.27) / 0.86 + 0.60
    st = [(-0.250, 0.600), (-0.330, 0.720), (-0.375, 0.850), (-0.380, 0.985)]
    S = np.zeros_like(h)
    for a, b in zip(st, st[1:]):
        S = np.maximum(S, 0.30 * dome(bar(u, v, a, b, 0.013, 0.011), 0.5))
    for i, (a, b) in enumerate(
        [
            ((-0.275, 0.640), (-0.440, 0.655)),
            ((-0.300, 0.680), (-0.215, 0.800)),
            ((-0.340, 0.750), (-0.520, 0.800)),
            ((-0.360, 0.800), (-0.235, 0.930)),
            ((-0.377, 0.880), (-0.545, 0.960)),
            ((-0.380, 0.950), (-0.270, 1.075)),
            ((-0.380, 0.980), (-0.420, 1.120)),
        ]
    ):
        S = np.maximum(S, 0.46 * leaf(u, v, a, b, 0.034, i))
    for c, k in (((-0.440, 0.725), 0.036), ((-0.462, 0.880), 0.034)):
        q = np.hypot(u - c[0], (v - c[1]) / 1.25) / k
        S = np.maximum(S, 0.60 * dome(q, 0.35))
    return np.maximum(h, S)


if __name__ == "__main__":
    from PIL import Image
    import sys

    u, v = np.meshgrid(np.linspace(-0.65, 0.45, 700), np.linspace(1.18, -0.08, 800))
    h = owl(u, v) * 0.055
    gy, gx = np.gradient(h, 1.26 / 800)
    n = 1 / np.sqrt(gx**2 + gy**2 + 1)
    l = np.clip((-gx * -0.45 + gy * 0.55 + 0.70) * n, 0, 1)
    Image.fromarray((l * 235).astype("u1")).save(sys.argv[1])
