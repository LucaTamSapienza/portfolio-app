"""An alphabet made for this wall: Roman stone letters done with a wide flat brush. Every stroke swells at both ends, bars are
thinner than stems, bowls are a little lopsided. No two copies of a letter are the same."""
import numpy as np
from pen import Move, even, normals, sharp, smooth, solid
from shapely.geometry import Point
from shapely.ops import unary_union

H, L_, X_ = 0.905, 0.095, 0.66      # centre of a top bar, of a bottom bar, height of the small letters
def ring(cx, cy, rx, ry, a0=100, a1=462): t = np.radians(np.linspace(a0, a1, 22)); return [(cx + np.cos(v) * rx, cy + np.sin(v) * ry) for v in t]
C = [(.66, .74), (.55, .86), (.38, .91), (.17, .82), (.04, .5), (.16, .19), (.38, .09), (.56, .13), (.68, .25)]
BOWL = [(0, H), (.26, H), (.47, .85), (.53, .69), (.45, .52), (.25, .455), (0, .455)]
# glyph: width, then strokes as (points, thickness). Two points make a straight stroke, more make a curve.
G = {
    "A": (.70, [([(.03, 0), (.36, 1)], .82), ([(.33, 1), (.68, 0)], 1.05), ([(.16, .3), (.55, .3)], .72)]), "B": (.56, [([(.05, 0), (.05, 1)], 1), ([(0, H), (.25, H), (.44, .84), (.46, .68), (.38, .56), (.2, .53), (0, .53)], .85), ([(.1, .53), (.32, .52), (.51, .43), (.53, .26), (.43, .13), (.24, L_), (0, L_)], .88)]),
    "C": (.68, [(C, .95)]), "D": (.64, [([(.05, 0), (.05, 1)], 1), ([(0, H), (.24, H), (.49, .8), (.59, .5), (.5, .21), (.25, L_), (0, L_)], .95)]), "E": (.52, [([(.05, 0), (.05, 1)], 1), ([(0, H), (.52, H)], .74), ([(.03, .5), (.43, .5)], .7), ([(0, L_), (.55, L_)], .76)]),
    "F": (.50, [([(.05, 0), (.05, 1)], 1), ([(0, H), (.52, H)], .76), ([(.03, .49), (.42, .49)], .7)]), "G": (.70, [(C[:-1] + [(.64, .2)], .95), ([(.64, .03), (.64, .47)], .92), ([(.42, .43), (.72, .43)], .68)]), "H": (.62, [([(.05, 0), (.05, 1)], 1), ([(.59, 0), (.59, 1)], 1), ([(.04, .52), (.6, .52)], .7)]),
    "I": (.10, [([(.05, 0), (.05, 1)], 1)]), "K": (.6, [([(.05, 0), (.05, 1)], 1), ([(.55, 1), (.08, .44)], .78), ([(.2, .56), (.6, 0)], 1)]), "L": (.48, [([(.05, 0), (.05, 1)], 1), ([(0, L_), (.51, L_)], .76)]), "M": (.84, [([(.07, 0), (.12, 1)], .82), ([(.11, 1), (.44, .16)], 1), ([(.42, .16), (.74, 1)], .78), ([(.73, 1), (.8, 0)], 1)]),
    "N": (.66, [([(.05, 0), (.05, 1)], .84), ([(.04, .98), (.62, .02)], 1), ([(.61, 0), (.61, 1)], .84)]), "O": (.80, [(ring(.4, .5, .355, .405), .95)]), "P": (.54, [([(.05, 0), (.05, 1)], 1), (BOWL, .86)]), "R": (.60, [([(.05, 0), (.05, 1)], 1), (BOWL, .86), ([(.24, .47), (.6, 0)], 1)]),
    "S": (.56, [([(.53, .77), (.43, .88), (.28, .915), (.11, .84), (.06, .69), (.15, .57), (.31, .5), (.46, .42), (.52, .28), (.44, .13), (.27, .085), (.11, .115), (.01, .24)], .95)]), "T": (.64, [([(.32, 0), (.32, .98)], 1), ([(0, H), (.64, H)], .78)]), "U": (.62, [([(.05, 1), (.05, .36), (.12, .16), (.31, .085), (.5, .16), (.57, .36), (.57, 1)], .95)]),
    "V": (.68, [([(.02, 1), (.36, 0)], 1.05), ([(.33, 0), (.66, 1)], .8)]), "W": (.94, [([(.02, 1), (.26, 0)], 1), ([(.24, 0), (.47, .86)], .78), ([(.46, .86), (.7, 0)], 1), ([(.68, 0), (.92, 1)], .78)]), "Y": (.64, [([(.02, 1), (.34, .46)], 1), ([(.63, 1), (.31, .46)], .8), ([(.32, .52), (.32, 0)], 1)]),
    "i": (.10, [([(.05, 0), (.05, X_)], 1), ([(.05, .83), (.05, .985)], 1.1)]), "m": (.78, [([(.05, 0), (.05, X_)], 1), ([(.05, .4), (.14, .57), (.26, .6), (.38, .52), (.4, .36), (.4, 0)], .9), ([(.4, .4), (.5, .57), (.61, .6), (.72, .52), (.74, .36), (.74, 0)], .9)]), "p": (.50, [([(.05, -.3), (.05, X_)], 1), ([(.05, .46), (.18, .59), (.34, .57), (.46, .33), (.34, .09), (.18, .07), (.05, .19)], .88)]),
    "o": (.54, [(ring(.27, .33, .225, .27), .92)]), "r": (.34, [([(.05, 0), (.05, X_)], 1), ([(.06, .36), (.14, .54), (.25, .6), (.36, .57)], .88)]), "t": (.36, [([(.14, .92), (.14, .2), (.2, .1), (.36, .09)], .95), ([(0, .585), (.35, .585)], .72)]), "c": (.46, [([(.45, .49), (.34, .59), (.2, .58), (.05, .33), (.18, .09), (.34, .075), (.46, .17)], .92)]),
    "h": (.50, [([(.05, 0), (.05, 1.02)], 1), ([(.05, .4), (.14, .57), (.28, .6), (.42, .52), (.45, .36), (.45, 0)], .9)]), "_": (.50, [([(0, -.09), (.5, -.09)], .68)]), "a": (.50, [([(.06, .52), (.2, .605), (.36, .57), (.44, .42), (.44, 0)], .9), ([(.44, .37), (.22, .36), (.06, .25), (.08, .1), (.24, .075), (.44, .2)], .82)]),
    "d": (.50, [([(.45, 0), (.45, 1.02)], 1), ([(.45, .46), (.32, .59), (.16, .57), (.04, .33), (.16, .09), (.32, .07), (.45, .19)], .88)]), "e": (.50, [([(.06, .335), (.45, .335), (.41, .51), (.26, .6), (.1, .52), (.045, .33), (.13, .12), (.3, .07), (.46, .15)], .84)]), "s": (.42, [([(.39, .5), (.28, .595), (.14, .58), (.07, .47), (.16, .37), (.32, .3), (.37, .18), (.27, .075), (.12, .075), (.01, .17)], .84)]),
    "2": (.56, [([(.05, .72), (.12, .87), (.29, .92), (.46, .82), (.47, .64), (.34, .42), (.05, .1)], .95), ([(0, L_), (.57, L_)], .78)]), "0": (.60, [(ring(.3, .5, .25, .405), .95)]), "4": (.60, [([(.43, 0), (.43, 1)], .95), ([(.45, .99), (.03, .31)], .76), ([(0, .3), (.62, .3)], .74)]),
    "'": (.10, [([(.06, .98), (.03, .7)], .95)]), ".": (.12, [([(.03, .09), (.13, .09)], 1.15)]), ",": (.12, [([(.08, .13), (.0, -.15)], 1)]), "-": (.4, [([(.02, .4), (.38, .4)], .8)]),
}



def stroke(points, w, r):
    """One mark of the flat brush: butt ends, wider at the ends than in the middle."""
    P = even(np.array(points, float) if len(points) == 2 else smooth(points), 0.012); t = np.linspace(-1, 1, len(P)); half = w / 2 * (0.93 + 0.2 * np.abs(t) ** 5 + 0.022 * np.sin(np.linspace(0, r.uniform(2, 5), len(P)) + r.uniform(0, 6))); N = normals(P); a, b = r.normal(0, 0.05, 2) * w; T = np.c_[N[:, 1], -N[:, 0]]
    l, q = P + N * half[:, None], P - N * half[:, None]; l[0] += T[0] * a; q[0] -= T[0] * a; l[-1] += T[-1] * b; q[-1] -= T[-1] * b; bits = [sharp([l[i], l[i + 1], q[i + 1], q[i]]).buffer(4e-4) for i in range(len(P) - 1) if np.linalg.norm(l[i + 1] - q[i + 1]) > 0]; return solid(unary_union(bits)), P


def write(text, x, y, size, seed=1, weight=0.215, gap=0.1, word=0.4, wide=1.0, bounce=0.012):
    """Letters as (character, shape, centre lines, Move), set by eye: each one slides left until the air next to it is right.
    Returns them and the x where the line ends. `gap` and `word` in units of `size`."""
    r = np.random.default_rng(seed); out = []; at = x; last = None; blank = False
    for ch in text:
        if ch == " ": blank = True; continue
        w, S = G[ch]; bits = [stroke([(p[0] * wide, p[1]) for p in P], weight * k, r) for P, k in S]; shape = unary_union([b[0] for b in bits]).buffer(0.008).buffer(-0.008); k, turn, up = size * r.normal(1, 0.01), r.normal(0, 0.012), y + r.normal(0, bounce) * size
        if last is None: at = x - shape.bounds[0] * size
        else:
            # two stems need air, two open letters eat into each other a little; a comma is measured against the whole height
            tall = lambda g: g.buffer(size * 0.16); lo, hi = last.bounds[0], last.bounds[2] + size
            for _ in range(22):
                at = (lo + hi) / 2; g = Move(at, up, k, turn)(shape); near = tall(last).distance(g) + size * 0.16 if tall(last).distance(g) > 0 else last.distance(g); body = g.bounds[0] - last.bounds[2]
                if near * 0.62 + max(body, -0.12 * size) * 0.38 > gap * size + (word * size if blank else 0): hi = at
                else: lo = at
        m = Move(at, up, k, turn); last = m(shape); out.append((ch, last, [m(b[1]) for b in bits], m)); blank = False
    return out, last.bounds[2]


def letter(wall, item, colour, ink="#23262f", when=(0.66, 0.84), shadow=(-0.045, -0.055), edge=0.022, inside=None, shade=None):
    """Paints one letter: a dropped shadow in ink, the body, then a thin contour that does not quite follow it."""
    from shapely import affinity
    _, g, spine, m = item; a, b = when; k = m.k
    if shadow:
        n = 7; wall.fill(unary_union([affinity.translate(g, shadow[0] * k * j / n, shadow[1] * k * j / n) for j in range(1, n + 1)]), shade or ink, (a, a + (b - a) * 0.5), dry=-0.6)
    wall.fill(g, colour, (a + (b - a) * 0.25, b), dry=-0.6); wall.keep(g)      # dry below zero: the paint is thick, no pits
    if edge: wall.edge(g, edge * max(k, 0.7), ink, (b - 0.06, b + 0.05))
    if inside:      # the light line a sign painter leaves in the middle of a stroke
        for s in spine: q = even(s, 0.02); n = len(q); wall.line(q[int(n * 0.12):int(n * 0.72)], 0.05 * k, inside, (b, b + 0.08), load=0.75)
