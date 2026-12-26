# The little owl of the coins of Athens, with her sprig of olive, as a height: 1 is as far as she comes out of the bronze.
# u runs to the right and v up, in heights of the bird; she stands on v = 0 and looks at whoever holds the coin.
import numpy as np
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def turned(u, v, c, deg): a = np.radians(deg); x, y = u - c[0], v - c[1]; return x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a)
def dome(d, step=.30): """From the edge of a shape (d = 1) to its middle: a wall that stands up from the ground, then a round back."""; return np.where(d < 1, step * sm(1, .93, d) + (1 - step) * np.sqrt(np.clip(1 - d * d, 0, 1)), 0)
def bar(u, v, a, b, ra, rb): a, b = np.array(a), np.array(b); w = b - a; t = np.clip(((u - a[0]) * w[0] + (v - a[1]) * w[1]) / (w @ w), 0, 1); return np.hypot(u - a[0] - t * w[0], v - a[1] - t * w[1]) / (ra + (rb - ra) * t)
def leaf(u, v, a, b, wide, seed=0):
    a, b = np.array(a), np.array(b); w = b - a; L = np.hypot(*w); w = w / L; x, y = (u - a[0]) * w[0] + (v - a[1]) * w[1], (v - a[1]) * w[0] - (u - a[0]) * w[1]; t = np.clip(x / L, 0, 1); y = y - .06 * L * np.sin(np.pi * t) * (1 if seed % 2 else -1); e = np.abs(y) / (wide * np.sin(np.pi * t ** .85) ** .8 + 1e-4); inside = (x > 0) & (x < L)
    return np.where(inside, dome(e, .45) * (1 - .55 * sm(.16, .04, e)), 0) * sm(0, .06, t) * sm(1, .95, t)
def owl(u, v, detail=1.0):
    h = np.zeros_like(u, "f4"); up = lambda new: np.maximum(h, new)
    # what she stands on, legs, claws
    h = up(.20 * sm(.016, .008, np.abs(v + .012)) * sm(.40, .37, np.abs(u + .02)))
    for x in (.015, .125):
        h = up(.42 * dome(bar(u, v, (x - .02, .20), (x + .015, .035), .044, .024))); 
        for dx in (-.055, .012, .072): h = up(.40 * dome(bar(u, v, (x + .012, .035), (x + .012 + dx, .008), .019, .012)))
    # tail: long feathers under the wing
    x, y = turned(u, v, (-.150, .165), -24); d = np.maximum(np.abs(x) / (.062 + .10 * (.16 - y)), np.abs(y + .02) / .185); h = up(.40 * dome(d ** 2, .7) * (1 - .30 * sm(.30, .10, np.abs(((x / .034) % 1) - .5) * 2) * detail))
    # body, leaning forward on its legs
    x, y = turned(u, v, (.015, .425), -17); d = np.hypot(x / (.205 - .05 * y), y / .325); b = .92 * dome(d, .28); row = y / .052; col = x / .046 + .5 * (np.floor(row) % 2); tuft = np.hypot((col % 1) - .5, ((row % 1) - .62) * .9); b = b - np.where((d < .9) & (y > -.24), .085 * sm(.30, .46, tuft), 0) * detail; h = up(b)
    # wing: small feathers on the shoulder in rows, then a line, then the long ones
    x, y = turned(u, v, (-.085, .395), -20); d = np.hypot(x / (.125 + .06 * y), y / .30); w = .80 * dome(d, .20) + .20 * (d < 1) * sm(1, .9, d); r_ = (y - .02) / .050; c_ = x / .042 + .5 * (np.floor(r_) % 2); scale = np.hypot((c_ % 1) - .5, ((r_ % 1) - .55)); long_ = np.abs((((x + .10 * y) / .038) % 1) - .5) * 2
    w = w - np.where(y > .02, .16 * sm(.26, .44, scale), .20 * sm(.34, .08, 1 - long_) + .10 * sm(.014, .004, np.abs(y + .012))) * sm(1, .9, d) * detail; h = np.where(d < 1, np.maximum(w, h * .75), h * (1 - .45 * sm(1.10, 1.0, d) * (h > .3)))
    # head, as wide as two hands and flat on top, turned to us
    x, y = u - .055, v - .800; d = (np.abs(x / .225) ** 2.5 + np.abs((y - .012 * np.cos(x * 9)) / np.where(y > 0, .150, .178)) ** 2.3) ** (1 / 2.4); hd = 1.0 * dome(d, .30); rad = np.hypot(x / .9, y); hd = hd - .05 * sm(.35, .05, np.abs(((np.arctan2(y + .05, x) * 9 / np.pi) % 1) - .5) * 2) * sm(.13, .19, rad) * detail
    for s in (-1, 1):
        q = np.hypot((x - s * .098), (y - .002)); hd = np.where(d < 1, hd - .20 * sm(.098, .080, q), hd); hd = hd + .16 * np.exp(-((q - .096) / .012) ** 2) * (d < 1.0) + .40 * np.sqrt(np.clip(1 - (q / .050) ** 2, 0, 1)) - .24 * np.sqrt(np.clip(1 - (q / .020) ** 2, 0, 1))
        hd = hd + .20 * dome(bar(x, y, (s * .012, -.018), (s * .150, .105), .017, .010), .5) * (d < 1)
    hd = hd + .34 * dome(bar(x, y, (0, -.005), (0, -.088), .027, .006), .4); h = np.where(d < 1.0, np.maximum(hd, h * .5), h * (1 - .5 * sm(1.10, 1.0, d) * (h > .3)))
    # the sprig, behind her: a stem, leaves in pairs, two olives
    u, v = (u + .235) / .86 - .25, (v - .27) / .86 + .60
    st = [(-.250, .600), (-.330, .720), (-.375, .850), (-.380, .985)]; S = np.zeros_like(h)
    for a, b in zip(st, st[1:]): S = np.maximum(S, .30 * dome(bar(u, v, a, b, .013, .011), .5))
    for i, (a, b) in enumerate([((-.275, .640), (-.440, .655)), ((-.300, .680), (-.215, .800)), ((-.340, .750), (-.520, .800)), ((-.360, .800), (-.235, .930)), ((-.377, .880), (-.545, .960)), ((-.380, .950), (-.270, 1.075)), ((-.380, .980), (-.420, 1.120))]): S = np.maximum(S, .46 * leaf(u, v, a, b, .034, i))
    for c, k in (((-.440, .725), .036), ((-.462, .880), .034)): q = np.hypot(u - c[0], (v - c[1]) / 1.25) / k; S = np.maximum(S, .60 * dome(q, .35))
    return np.maximum(h, S)
if __name__ == "__main__":
    from PIL import Image; import sys
    u, v = np.meshgrid(np.linspace(-.65, .45, 700), np.linspace(1.18, -.08, 800)); h = owl(u, v) * .055; gy, gx = np.gradient(h, 1.26 / 800); n = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); l = np.clip((-gx * -.45 + gy * .55 + .70) * n, 0, 1); Image.fromarray((l * 235).astype("u1")).save(sys.argv[1])
