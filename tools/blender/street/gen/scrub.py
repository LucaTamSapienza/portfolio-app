"""What grows on a hill that nobody mows. A photograph of any tunnel in Rome has no bare slope over it: a dark mass of bushes that leans over the
wall, holm oaks as round as clouds, and pines that came up together and share the light, never one here and one there."""
import numpy as np
from .mesh import UP, v3, unit
from .green import BODY, CELL, WHOLE, body, leaves, turned

def lobe(it, p, c, r, heart, cell, n, size, rng):
    """One round part of a plant: dark inside, leaves on the skin, none underneath where nobody looks. `heart`: middle of the whole plant, which the light goes round."""
    r = np.asarray(r, float); a = np.linspace(0, 2 * np.pi, 7)[:-1]; turn = rng.uniform(0, 6)
    body(p, cell, np.array([[c + UP * y * r[1] + v3(np.cos(t + turn) * r[0], 0, np.sin(t + turn) * r[2]) * w * rng.uniform(.85, 1.1) for t in a] for y, w in ((-.92, .42), (-.1, .72), (.66, .34))]))
    look = lambda q: unit((q - c) / r) * .55 + unit(q - heart) * .55 + UP * .22
    for i in range(n):
        z = 1 - (i + .5) / n * 1.5; t = i * 2.399963 + turn; k = np.sqrt(max(0, 1 - z * z)); d = unit(v3(np.cos(t) * k, z, np.sin(t) * k) + rng.normal(0, .14, 3)); q = c + d * r * rng.uniform(.72, 1.06); right, up = turned(d, rng, .42, .25); s = size * rng.uniform(.65, 1.15)
        it.append((q - up * s / 2, right, up, s, s, CELL[cell], WHOLE, .34 * (z < -.15) + .2 * float((q - heart) @ d < 0), look))

def bramble(seed):
    """As tall as a man and wider: three plants that grew into each other."""
    cell = ("shrub", "hedge", "shrub", "hedge")[seed]
    def b(p):
        rng = np.random.default_rng(700 + seed); it = []; heart = UP * .35
        for c, r, n in (((0, .78, 0), (1.05, .88, 1.0), 20), ((rng.uniform(.7, 1.1), .48, rng.uniform(-.4, .4)), (.80, .60, .74), 13), ((-rng.uniform(.6, 1.0), .56, rng.uniform(-.4, .4)), (.84, .66, .80), 13)): lobe(it, p, v3(*c), r, heart, cell, n, .72, rng)
        for _ in range(4): t = rng.uniform(0, 6.28); u = unit(v3(np.cos(t) * .5, 1, np.sin(t) * .5)); it.append((v3(np.cos(t) * .5, 1.05, np.sin(t) * .5), unit(np.cross(UP, u) + v3(.01, 0, 0)), u, .5, rng.uniform(.6, 1.0), CELL[cell], WHOLE, 0., u + UP * .3))      # what this year added
        leaves(p, it)
    return b

def holm(seed):
    """A holm oak: a trunk one hardly sees, and over it a cloud that never loses its leaves."""
    cell = ("hedge", "shrub", "hedge")[seed]
    def b(p):
        rng = np.random.default_rng(740 + seed); it = []; heart = v3(0, 3.5, 0); T = dict(tint=(.20, .17, .135, .6), own=0, rough=.95, grime=.4)
        p.tube([(0, -.4, 0), (.10, 1.1, .05), (rng.uniform(-.2, .2), 2.6, 0)], .16, 6, **T); L = [((0, 4.05, 0), (1.55, 1.25, 1.5), 26)]; n = 5
        for k in range(n):
            t = k * 6.283 / n + rng.uniform(-.35, .35); q = rng.uniform(1.15, 1.55); c = (np.cos(t) * q, rng.uniform(2.75, 3.7), np.sin(t) * q); L.append((c, (rng.uniform(1.0, 1.35), rng.uniform(.82, 1.1), rng.uniform(1.0, 1.35)), 18)); p.tube([(0, 1.9, 0), (c[0] * .6, c[1] - .5, c[2] * .6)], .07, 4, **T)
        for c, r, m in L: lobe(it, p, v3(*c), r, heart, cell, m, .92, rng)
        leaves(p, it)
    return b

# for who looks at the mouth from outside, left is plus. Pines: how far in, how far to a side, which one, how tall. They stand in families: two or three from the same
# stretch of ground, each where the others leave it light, and somebody on their own on the other side
PINES = {
    "borgata": [(14.0, 5.4, 0, 1.02), (17.5, 8.3, 1, .84), (13.2, 9.9, 1, .66), (21.0, 3.2, 0, .92), (24.0, 11.6, 0, 1.06), (15.5, -6.6, 0, .90), (20.0, -9.4, 1, .70)],
    "martes": [(14.5, -4.6, 0, .96), (17.0, -7.8, 1, .82), (13.4, -9.7, 0, .66), (21.0, -2.0, 1, .90), (25.0, -11.0, 0, 1.0), (16.5, 5.6, 1, .74)],
    "minerva": [(13.5, 5.6, 0, .98), (15.8, 8.5, 1, .80), (12.6, 11.0, 1, .66), (19.0, 2.8, 0, .88), (22.0, 10.5, 0, .94), (14.8, -7.2, 0, .80)],
    "colosseo": [(12.0, -7.4, 0, 1.08), (15.6, -10.0, 1, .82), (18.0, -3.6, 1, .74), (14.0, 7.9, 0, .92), (18.6, 5.4, 1, .72)]}
HOLMS = {
    "borgata": [(10.6, 1.0, 1.0), (9.0, -3.9, .84), (8.4, 13.4, 1.05), (10.4, -11.4, 1.1), (12.6, 7.4, .8), (11.8, 15.6, 1.2)],
    "martes": [(9.8, -13.2, 1.1), (11.0, .8, .86), (8.8, 7.8, .9), (11.6, -6.8, .8), (9.2, -16.4, .95)],
    "minerva": [(9.2, 14.2, 1.1), (10.6, .4, .92), (9.4, -4.9, 1.0), (8.2, -10.4, .9), (10.8, 8.0, .8)],
    "colosseo": [(9.4, 1.6, .9), (8.8, -11.6, 1.0), (9.8, 10.8, 1.0)]}
# along the railway they cut everything once a year: what is left stays low, and near the edge
THICK, ROWS = {"sanlorenzo": (.30, .52)}, {"sanlorenzo": 3}

def clothe(S, plant, name, reach, rng):
    """`plant(d, l, name, build, scale, light)` puts a thing on the hill, `d` metres behind the wall and `l` to the left of who looks at it."""
    many, tall = THICK.get(name, (.62, 1.0)); luck = rng.uniform(0, 9)
    for i in range(ROWS.get(name, 7)):
        d = 1.15 + i * 1.55
        for l in np.arange(-reach[1] + .8, reach[-1] - .8, 1.75):
            u, w = d + rng.uniform(-.5, .5), l + rng.uniform(-.6, .6) + (i % 2) * .85; thick = many + .34 * np.sin(w * .55 + luck) + .2 * np.sin(w * 1.7 - u * .6 + luck * 2); k = int(rng.integers(4)); size = rng.uniform(.62, 1.0) * (.72 if i == 0 else 1 + .05 * i) * tall; go = rng.random() < thick
            if go: plant(u, w, f"scrub{k}", bramble(k), (size * rng.uniform(.9, 1.25), size * rng.uniform(.8, 1.2), size * rng.uniform(.9, 1.25)), UP * 2.4 * size)
    for d, l, w in HOLMS.get(name, []): k = int(rng.integers(3)); plant(d, l, f"holm{k}", holm(k), (w * rng.uniform(.95, 1.15), w * rng.uniform(.9, 1.1), w * rng.uniform(.95, 1.15)), UP * 5.6 * w)
