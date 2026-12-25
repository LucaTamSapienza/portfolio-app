"""What they carry, eat, ride and plug in."""
import numpy as np
from figures import DRAW, FACE, PAINT, SKINS, draw_hand, head, shaded
from paint import BONE, BRICK, CELADON, INK, NIGHT, PETROL, ROSE, SAFFRON, SHADE, UMBER
from pen import Move, box, even, limb, melt, oval, poly, sharp, smooth, solid
from shapely import affinity
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

LATE = (0.62, 0.74)
arc = lambda x, y, r, a, b, n=40, ry=None: np.c_[x + np.cos(np.linspace(a, b, n)) * r, y + np.sin(np.linspace(a, b, n)) * (ry or r)]


# --------------------------------------------------------------------------------------------------------- on the table
def plate(w, x, y, r=0.42, rim=BRICK, food=None, seed=0):
    w.fill(oval(x + .03, y - .05, r * 1.02), SHADE, (.36, .42), dry=0); w.shape(oval(x, y, r), "#f1e8d3", .042); w.edge(oval(x, y, r * .9), .028, rim, LATE); w.edge(oval(x, y, r * .68), .016, INK, LATE); R = np.random.default_rng(seed + 3)
    if food == "pasta":
        w.fill(oval(x, y, r * .56), "#e2ab45", FACE)
        for i in range(9): a = R.uniform(0, 6.28); w.line(arc(x + np.cos(a) * r * .18, y + np.sin(a) * r * .18, r * R.uniform(.2, .36), a, a + 4.6), .03, BONE if i % 3 == 0 else INK, LATE, load=.85) if i % 3 != 1 else w.line(arc(x + np.cos(a) * r * .2, y + np.sin(a) * r * .2, r * .3, a, a + 4), .035, "#c4812a", LATE)
        for i in range(4): a = i * 1.7 + .4; w.fill(oval(x + np.cos(a) * r * .28, y + np.sin(a) * r * .28, r * .11, r * .09, a), BRICK, LATE)
    elif food == "olives":
        for i in range(7): a = i * .9; q = r * (.38 if i else 0); w.shape(oval(x + np.cos(a) * q, y + np.sin(a) * q, r * .15, r * .12, a), "#5f7046", .02, fill=FACE, draw=LATE); w.fill(oval(x + np.cos(a) * q - .01, y + np.sin(a) * q + .012, r * .035), BONE, LATE)
    elif food == "gear": gear(w, x, y, r * .52, PETROL)
    elif food == "artichoke": artichoke(w, x, y - r * .1, r * 1.0)


def gear(w, x, y, r, colour, teeth=9, turn=0.2, ink=.034):
    a = np.linspace(0, 2 * np.pi, teeth * 4, endpoint=False) + turn; q = np.where(np.arange(teeth * 4) % 4 < 2, r, r * .76); w.shape(sharp(np.c_[x + np.cos(a) * q, y + np.sin(a) * q]).buffer(-.01).buffer(.01).difference(oval(x, y, r * .28)), colour, ink, fill=FACE, draw=LATE); w.edge(oval(x, y, r * .5), ink * .6, INK, LATE)


def artichoke(w, x, y, k):
    """The Roman kind, round, with the stalk on."""
    shaded(w, limb([(x, y - k * .75), (x + .02, y - k * .3)], [.075 * k / .4, .08 * k / .4]), "#7f8b58", None, w=.034); g = poly([(x - .42 * k, y - .28 * k), (x - .56 * k, y + .1 * k), (x - .3 * k, y + .52 * k), (x, y + .66 * k), (x + .3 * k, y + .52 * k), (x + .56 * k, y + .1 * k), (x + .42 * k, y - .28 * k), (x, y - .42 * k)]); shaded(w, g, "#6f7f4e", "#4f5d3c", (-.07 * k, .05 * k), w=.042)
    for row, n in ((.34, 3), (.12, 4), (-.12, 3)):
        for i in range(n): u = (i - (n - 1) / 2) * .27 * k; w.line(smooth([(x + u - .13 * k, y + (row - .16) * k), (x + u - .09 * k, y + (row + .04) * k), (x + u, y + (row + .16) * k, "c"), (x + u + .09 * k, y + (row + .04) * k), (x + u + .13 * k, y + (row - .16) * k)]), .026, INK, LATE); w.line([(x + u, y + (row + .1) * k), (x + u, y + row * k)], .03, "#a9749a" if row > 0 else "#8d9c67", LATE)


def glass(w, x, y, k=1.0, wine=BRICK):
    """An osteria tumbler, seen from the side."""
    g = sharp([(x - .15 * k, y + .46 * k), (x - .115 * k, y), (x + .115 * k, y), (x + .15 * k, y + .46 * k)]).buffer(.012); w.fill(g, "#dfe3cf", PAINT, dry=0, op=.85); w.fill(sharp([(x - .135 * k, y + .3 * k), (x - .115 * k, y + .05 * k), (x + .115 * k, y + .05 * k), (x + .135 * k, y + .3 * k)]), wine, FACE, dry=0); w.edge(g, .034, INK, DRAW)
    for u in (-.05, .03): w.line([(x + u * k, y + .06 * k), (x + u * 1.2 * k, y + .27 * k)], .018, BONE, LATE, load=.8)


def carafe(w, x, y, k=1.0):
    g = poly([(x - .1 * k, y + 1.0 * k, "c"), (x - .08 * k, y + .72 * k), (x - .22 * k, y + .45 * k), (x - .22 * k, y + .08 * k), (x - .17 * k, y, "c"), (x + .17 * k, y, "c"), (x + .22 * k, y + .08 * k), (x + .22 * k, y + .45 * k), (x + .08 * k, y + .72 * k), (x + .1 * k, y + 1.0 * k, "c")]); w.fill(g, "#dfe3cf", PAINT, dry=0, op=.85); w.fill(g.buffer(-.02).intersection(box(x - 1, y - 1, x + 1, y + .52 * k)), SAFFRON, FACE, dry=0); w.edge(g, .042); w.line([(x - .13 * k, y + .1 * k), (x - .13 * k, y + .42 * k)], .03, BONE, LATE, load=.8)


def bread(w, x, y, k=1.0):
    g = poly([(x - .5 * k, y), (x - .46 * k, y + .2 * k), (x - .15 * k, y + .34 * k), (x + .22 * k, y + .32 * k), (x + .5 * k, y + .16 * k), (x + .48 * k, y - .03 * k), (x, y - .09 * k)]); shaded(w, g, "#c98a45", "#94592e", (-.03, .08), w=.042)
    for i in range(3): u = x + (-.24 + i * .24) * k; w.line(smooth([(u - .07 * k, y + .08 * k), (u, y + .2 * k), (u + .1 * k, y + .28 * k)]), .05, BONE, LATE, load=.85)


def fork(w, m, colour="#d8d6c8"):
    g = unary_union([m(box(-.9, -.03, .1, .03, .02)), m(poly([(.06, -.04), (.16, -.1), (.3, -.105), (.3, .105), (.16, .1), (.06, .04)])), *[m(box(.27, u - .016, .56, u + .016, .01)) for u in (-.085, -.028, .028, .085)]]); w.shape(solid(g), colour, .026, draw=DRAW)


def laptop(w, m, screen=PETROL, lid="#c9ccc0", busy=True):
    """Open, seen from the front. The origin is the middle of the hinge, two units wide."""
    top = m(box(-1.0, .06, 1.0, 1.36, .08)); shaded(w, top, lid, None, w=.045); s = m(box(-.9, .16, .9, 1.26, .03)); w.fill(s, screen, FACE, dry=.05); w.edge(s, .022, INK, LATE); base = m(sharp([(-1.0, .02), (1.0, .02), (1.22, -.44), (-1.22, -.44)]).buffer(.03)); shaded(w, base, lid, None, w=.045); k = m.k
    for r in range(3): y = -.08 - r * .085; [w.fill(m(box(-.88 + i * .15 - r * .02, y - .03, -.77 + i * .15 - r * .02 + .012, y + .025)), INK, LATE, dry=0, rough=.4) for i in range(12)]
    w.edge(m(sharp([(-.24, -.35), (.24, -.35), (.26, -.42), (-.26, -.42)])), .016, INK, LATE)
    if busy:      # lines of code, as far as a brush can write them
        R = np.random.default_rng(5)
        for r, ind in enumerate((0, 1, 1, 2, 2, 1, 0)):
            x = -.78 + ind * .14
            while x < .55: l = R.uniform(.1, .38); w.line(m([(x, 1.12 - r * .135), (x + l, 1.12 - r * .135)]), .058 * k, [BONE, SAFFRON, CELADON, ROSE][R.integers(4)], (.66, .8), load=1.1, ends=(.9, .8), shake=.4); x += l + .09; x += 9 if R.random() < .26 else 0


def cheese(w, x, y, k=1.0):
    shaded(w, sharp([(x - .4 * k, y), (x + .36 * k, y - .06 * k), (x + .4 * k, y + .2 * k), (x - .4 * k, y + .3 * k)]).buffer(.015), "#ecd9a0", None, w=.04); w.fill(sharp([(x + .3 * k, y - .05 * k), (x + .36 * k, y - .055 * k), (x + .4 * k, y + .19 * k), (x + .34 * k, y + .2 * k)]), INK, LATE); w.dots(sharp([(x - .38 * k, y + .02), (x + .3 * k, y - .03), (x + .33 * k, y + .19 * k), (x - .38 * k, y + .28 * k)]), INK, .075, .012, .008, (1, 0), .6, LATE)


def lemon(w, x, y, r=.17): w.shape(oval(x, y, r), SAFFRON, .034); w.fill(oval(x, y, r * .74), "#f3e6b0", FACE); [w.line([(x, y), (x + np.cos(a) * r * .7, y + np.sin(a) * r * .7)], .018, SAFFRON, LATE) for a in np.arange(8) * np.pi / 4]


def braces(w, x, y, k=.5, colour="#c98a45"):
    """Biscuits, for those who miss them."""
    for s in (-1, 1): shaded(w, limb([(x + s * .16 * k, y + .5 * k), (x + s * .32 * k, y + .42 * k), (x + s * .32 * k, y + .14 * k), (x + s * .46 * k, y), (x + s * .32 * k, y - .14 * k), (x + s * .32 * k, y - .42 * k), (x + s * .16 * k, y - .5 * k)], [.075 * k] * 7), colour, None, w=.03)


def driver(w, m):
    shaded(w, m(box(0, -.03, .52, .03, .01)), "#d8d6c8", None, w=.026); shaded(w, m(box(-.42, -.08, .02, .08, .05)), BRICK, "#8a2f20", (-.0, .04), w=.036); w.line(m([(-.34, .02), (-.06, .02)]), .02, BONE, LATE)


def cable(w, pts, colour=INK, thick=.07, when=(.6, .84), light=BONE):
    """The one line that crosses the whole wall."""
    P = smooth(pts); w.line(P, thick + .035, INK if colour != INK else BONE, when, load=1.35, ends=(1, 1), shake=.3); w.line(P, thick, colour, (when[0] + .02, when[1] + .03), load=1.35, ends=(1, 1), shake=.3); w.line(P + [0, thick * .22], thick * .2, light, (when[0] + .06, when[1] + .06), load=.75, shake=.5) if light else None


def cat(w, m, coat="#a3825a", dark="#4a382c", w_=.05):
    """A tabby who walks off with a fish and looks straight at you."""
    k = m.k; tail = limb([(-.92, .86), (-1.2, 1.0), (-1.38, 1.32), (-1.3, 1.68), (-1.05, 1.82)], [.1, .1, .105, .11, .1])
    far = [limb([(.55, .62), (.72, .32), (.86, .08)], [.15, .1, .085]), limb([(-.62, .6), (-.52, .32), (-.62, .08)], [.2, .1, .085])]; near = [limb([(.38, .66), (.3, .34), (.22, .07)], [.17, .115, .09]), limb([(-.74, .68), (-.98, .36), (-1.02, .07)], [.24, .115, .09])]
    paws = [poly([(x - .1, y - .02), (x - .09, y + .1), (x + .08, y + .11), (x + .2, y + .04), (x + .2, y - .04), (x, y - .055)]) for x, y in ((.88, .04), (-.6, .04), (.24, .03), (-1.0, .03))]
    for g, p in zip(far, paws[:2]): shaded(w, m(solid(unary_union([g, p]))), "#7c6144", None, w=w_)
    body = poly([(-1.0, .78), (-.98, 1.02), (-.72, 1.13), (-.2, 1.07), (.25, 1.12), (.62, 1.24), (.84, 1.1), (.8, .78), (.6, .56), (.1, .52), (-.4, .56), (-.8, .5)]); whole = melt(unary_union([body, tail, *near, *paws[2:]]), .05); G = m(whole); shaded(w, G, coat, "#7c6144", (-.05 * k, .09 * k), w=w_); w.fill(m(poly([(.7, .6), (.1, .535), (-.4, .575), (-.1, .66), (.4, .7), (.72, .82)])), BONE, FACE, dry=.1, op=.9)
    inside = G.buffer(-w_ * .5); cut = lambda pts, r: w.fill(m(limb(pts, r)).intersection(inside), dark, LATE, dry=.1)
    for x, l, s in ((-.78, .36, -.06), (-.58, .34, -.03), (-.37, .32, 0), (-.16, .32, .02), (.05, .33, .04), (.25, .34, .05)): cut([(x, 1.2), (x + s, 1.0), (x + s * 2.4 - .02, 1.12 - l - .06)], [.05, .042, .008])
    for i, (x, y, dx, dy) in enumerate(((-1.12, .95, .07, .12), (-1.28, 1.1, .13, .06), (-1.36, 1.28, .14, 0), (-1.35, 1.47, .14, -.03), (-1.26, 1.66, .1, -.11))): cut([(x - dx, y + dy * -1), (x + dx, y + dy)], [.036, .036])
    cut([(-1.12, 1.92), (-1.0, 1.8), (-1.06, 1.7)], [.12, .1, .1])
    for a, b in (((.16, .4), (.42, .44)), ((.14, .27), (.38, .3)), ((-1.12, .46), (-.8, .5)), ((-1.12, .3), (-.86, .34)), ((-1.02, .62), (-.62, .7))): cut([a, b], [.032, .024])
    for x in (.18, .25, -1.06, -.99): w.line(m([(x + .06, .0), (x + .05, .06)]), .022, INK, LATE)
    # the head, turned to whoever rides past
    h = lambda P: P + np.array([.98, 1.36]) if isinstance(P, np.ndarray) else affinity.translate(P, .98, 1.36); skull = poly([(-.36, .02), (-.35, .2), (-.375, .5, "c"), (-.17, .345), (0, .365), (.17, .345), (.375, .5, "c"), (.35, .2), (.36, .02), (.27, -.17), (.12, -.27), (-.12, -.27), (-.27, -.17)]); S = m(h(skull)); shaded(w, S, coat, "#7c6144", (-.04 * k, .05 * k), w=w_, fill=FACE, draw=LATE)
    w.fill(m(h(poly([(0, .03), (-.13, -.05), (-.2, -.17), (-.1, -.25), (.1, -.25), (.2, -.17), (.13, -.05)]))), BONE, LATE, dry=0)
    for s in (-1, 1):
        q = lambda pts: m(h(np.array(pts, float) * [s, 1])); w.fill(m(h(affinity.scale(sharp([(-.33, .4), (-.31, .25), (-.2, .32)]), s, 1, origin=(0, 0)))), ROSE, LATE, dry=0); e = m(h(affinity.scale(poly([(-.255, .1, "c"), (-.17, .165), (-.075, .085, "c"), (-.15, .035)]), s, 1, origin=(0, 0)))); w.shape(e, "#d7c14b", .03 * k / .9, fill=LATE, draw=(.68, .8)); w.fill(m(h(oval(-.155 * s, .1, .024, .052))), INK, (.7, .8), dry=0)
        w.line(q([(-.1, .2), (-.085, .34)]), .036 * k, dark, (.7, .8)); w.line(q([(-.2, .23), (-.2, .33)]), .034 * k, dark, (.7, .8)); w.line(q([(-.35, .08), (-.24, .045)]), .032 * k, dark, (.7, .8)); w.line(q([(-.34, -.03), (-.22, -.035)]), .03 * k, dark, (.7, .8))
        for j in range(3): w.line(q([(-.17, -.1 - j * .025), (-.36, -.06 - j * .06), (-.52, -.05 - j * .09)]), .013 * k, BONE, (.76, .86), load=1.1)
    w.fill(m(h(poly([(-.045, .012), (.045, .012), (0, -.045)]))), ROSE, (.7, .8), dry=0); w.line(m(h(np.array([(0, .2), (0, .35)]))), .034 * k, dark, (.7, .8))
    fish(w, Move(*m(h(np.array([[.0, -.2]])))[0], .62 * k, .1))
    w.line(m(h(smooth([(-.13, -.12), (-.05, -.1), (0, -.06), (.05, -.1), (.13, -.12)]))), .026 * k, INK, (.76, .86))
    return G


def fish(w, m, colour="#8fb0b4", back=PETROL):
    k = m.k; g = poly([(.78, .02), (.6, .17), (.2, .24), (-.25, .16), (-.55, .045), (-.86, .26, "c"), (-.79, .0), (-.88, -.24, "c"), (-.55, -.05), (-.2, -.16), (.25, -.2), (.6, -.12)]); shaded(w, m(g), colour, None, w=.042, fill=(.64, .7), draw=(.7, .8)); w.fill(m(g.buffer(-.02).intersection(poly([(.75, .06), (.5, .07), (0, .06), (-.6, .04), (-.6, .4), (.8, .4)]))), back, (.68, .74), dry=.1); w.shape(m(oval(.55, .05, .055)), BONE, .022, fill=(.72, .76), draw=(.74, .8)); w.fill(m(oval(.555, .05, .022)), INK, (.76, .8), dry=0)
    w.line(m(smooth([(.4, .17), (.34, .0), (.4, -.15)])), .028, INK, (.72, .82))
    for i in range(3): x = .2 - i * .19; w.line(m(smooth([(x, .09), (x - .05, 0), (x, -.09)])), .02, INK, (.74, .84), load=.8)


# ----------------------------------------------------------------------------------------------------------- the riders
def wheel(w, x, y, r, tyre=INK, spokes=14, rim=BONE):
    w.fill(oval(x, y, r), tyre, PAINT, dry=.05); w.fill(oval(x, y, r * .74), SAFFRON, FACE); w.edge(oval(x, y, r * .74), .03, rim, DRAW); w.edge(oval(x, y, r * .97), .02, "#4a4d57", LATE)
    for i in range(spokes): a = i / spokes * 2 * np.pi + .1; w.line([(x + np.cos(a) * r * .16, y + np.sin(a) * r * .16), (x + np.cos(a + .32) * r * .7, y + np.sin(a + .32) * r * .7)], .03, INK, LATE, ends=(1, .7))
    w.shape(oval(x, y, r * .2), BRICK, .032, fill=LATE, draw=LATE)


def side_laptop(w, x, y, k=1.0, glow=CELADON):
    """From the side: a thin wedge and the light it throws on a face."""
    hinge = np.array([x + .46 * k, y]); w.shape(solid(LineString([(x, y), tuple(hinge)]).buffer(.036 * k + .01, cap_style=2)), "#c9ccc0", .026, fill=FACE, draw=LATE); w.shape(solid(LineString([tuple(hinge), tuple(hinge + [.13 * k, .5 * k])]).buffer(.03 * k + .01, cap_style=2)), "#c9ccc0", .026, fill=FACE, draw=LATE)


def rider(w, x, y, k, cloth, trousers, face, bars=None, lap=True, lean=.12):
    """Sits at x, y. Looks ahead, works on the back of whoever sits in front."""
    c, cd = cloth; P = lambda *a: [(x + p[0] * k, y + p[1] * k, *p[2:]) for p in a]; F = (.34, .46)
    if lap and bars is None: w.fill(sharp(P((1.15, .56), (1.27, 1.0), (.2, 1.86), (.2, 1.1))), CELADON, (.3, .4), dry=.3, op=.5)
    leg = limb(P((0, .14), (.52, .16), (.62, -.12), (.56, -.62)), [.19 * k, .165 * k, .14 * k, .1 * k]); shaded(w, leg, trousers[0], trousers[1], (-.03, .07), w=.042, fill=F); shoe = poly(P((.44, -.62), (.45, -.8), (.66, -.82), (.9, -.8), (.86, -.7), (.68, -.6))); shaded(w, shoe, BONE, None, w=.036, fill=F)
    top = np.array([x + (lean + .02) * k, y + .98 * k]); body = poly(P((-.27, .0), (-.25, .4), (-.17 + lean * .7, .82), (-.02 + lean, 1.02), (.14 + lean, .98), (.27 + lean * .8, .74), (.27, .4), (.24, .0), (0, -.06))); shaded(w, body, c, cd, (-.06, .05), w=.045, fill=F)
    head(w, Move(top[0] - .12 * k, top[1] - .02 * k, .86 * k, -.05), w=.036, **face); collar = limb(P((-.1 + lean, .95), (.05 + lean, .9), (.2 + lean, .97)), [.075 * k] * 3); shaded(w, collar, c, None, w=.034, fill=LATE, draw=(.7, .78))
    sh = P((.03 + lean, .8))[0]; to = bars if bars is not None else (x + .86 * k, y + .60 * k); mid = ((sh[0] + to[0]) / 2 - .02 * k, (sh[1] + to[1]) / 2 - .2 * k)
    if lap and bars is None: side_laptop(w, x + .72 * k, y + .5 * k, k)
    v = np.array(to) - np.array(mid); L = np.linalg.norm(v); wrist = np.array(mid) + v * (1 - .2 * k / L) if L > .2 * k else np.array(mid); draw_hand(w, Move(*wrist, .15 * k, np.arctan2(v[1], v[0]) + (.25 if bars is None else 0)), face.get("skin", "olive"), "type" if bars is None else "fist", w=.028, nails=False, fill=(.5, .6), draw=(.66, .78)); arm = limb([sh, mid, tuple(np.array(wrist) + v / L * .02)], [.14 * k, .125 * k, .09 * k]); shaded(w, arm, c, cd, (-.03, .05), w=.042, fill=(.48, .58), draw=(.64, .76))


def scooter(w, x0, x1, y, colour=BRICK, dark="#8a2f20", r=.56):
    """As long as it takes. `x0`, `x1`: the axles."""
    seat = y + 1.02; wheel(w, x0, y + r, r); wheel(w, x1, y + r, r); fork_ = limb([(x1, y + r), (x1 - .34, y + 1.3), (x1 - .62, y + 2.02)], [.07, .08, .07]); shaded(w, fork_, "#c9ccc0", None, w=.04)
    body = poly([(x0 - .95, y + 1.0), (x0 - .8, y + 1.18), (x0 - .2, y + 1.16), (x1 - 2.6, y + 1.1), (x1 - 2.2, y + .92), (x1 - 2.0, y + .62), (x1 - 1.72, y + .5), (x1 - 1.1, y + .52), (x1 - .92, y + .8), (x1 - .84, y + 1.5), (x1 - .8, y + 1.98), (x1 - .5, y + 2.02), (x1 - .42, y + 1.5), (x1 - .3, y + 1.14), (x1 - .66, y + .5), (x1 - 1.0, y + .27), (x1 - 2.4, y + .27), (x1 - 2.75, y + .55), (x0 + .85, y + .5), (x0 + .62, y + .82), (x0, y + 1.0), (x0 - .55, y + .86)]); shaded(w, body, colour, dark, (-.03, .11), w=.055); w.fill(limb([(x0 - .5, y + 1.05), (x1 - 2.7, y + .99)], [.022, .022]), BONE, LATE)
    guard = poly([(x1 - .64, y + .86), (x1 - .42, y + 1.2), (x1, y + 1.27), (x1 + .4, y + 1.12), (x1 + .6, y + .78), (x1 + .34, y + .98), (x1, y + 1.08), (x1 - .36, y + 1.0)]); shaded(w, guard, colour, None, w=.045); s = poly([(x0 - .7, y + 1.17), (x0 - .55, y + 1.33), (x0, y + 1.34), (x1 - 2.7, y + 1.27), (x1 - 2.45, y + 1.14), (x1 - 2.7, y + 1.07), (x0 - .2, y + 1.12)]); shaded(w, s, INK, None, w=.03); w.line([(x0 - .4, y + 1.28), (x1 - 2.9, y + 1.215)], .022, "#5b5e68", LATE)
    lamp = poly([(x1 - .55, y + 1.78), (x1 - .28, y + 1.84), (x1 - .2, y + 2.02), (x1 - .3, y + 2.18), (x1 - .62, y + 2.2)]); shaded(w, lamp, SAFFRON, None, w=.042, fill=FACE); w.line(smooth([(x1 - .62, y + 2.12), (x1 - .8, y + 2.24), (x1 - 1.06, y + 2.2)]), .085, INK, LATE, ends=(1, 1)); w.shape(oval(x0 - .93, y + 1.06, .075, .1), "#e4573a", .03, fill=FACE); return seat


# ---------------------------------------------------------------------------------------------------------- the relay
def flame(w, x, y, k=1.0, turn=.5):
    m = Move(x, y, k, turn); f = lambda s: m(affinity.scale(poly([(0, -.05), (.24, .1), (.29, .38), (.15, .62), (.16, .86), (.02, 1.16, "c"), (-.05, .86), (-.2, .7), (-.19, .5), (-.3, .62, "c"), (-.31, .3), (-.2, .06)]), s, s, origin=(0, 0))); shaded(w, f(1), BRICK, None, w=.045, fill=(.5, .6), draw=(.66, .78)); w.fill(f(.68), SAFFRON, (.58, .68)); w.fill(f(.36), BONE, (.64, .74))


def torch(w, x, y, turn, k=1.0, fire=True):
    """Held at the origin, the cup is .62 away."""
    m = Move(x, y, k, turn); shaded(w, m(sharp([(-.42, -.045), (.5, -.085), (.5, .085), (-.42, .045)]).buffer(.01)), UMBER, None, w=.036, fill=(.5, .58), draw=(.64, .74)); shaded(w, m(sharp([(.44, -.12), (.68, -.17), (.68, .17), (.44, .12)]).buffer(.012)), "#c9ccc0", None, w=.036, fill=(.52, .6), draw=(.64, .76)); [w.line(m([(q, -.06), (q, .06)]), .028, SAFFRON, (.66, .76)) for q in (-.32, .1, .2)]
    if fire: q = m([(.68, 0)])[0]; flame(w, *q, k * .82, turn - np.pi / 2 + .45)
    return m([(-.42, 0)])[0]


def runner(w, x, y, k, face, shirt, shorts, phase=0, back=None, front=None):
    """Hips at x, y. `back`, `front`: where the two hands go, relative to the hips."""
    skin = SKINS[face["skin"]]; P = lambda *a: [(x + p[0] * k, y + p[1] * k, *p[2:]) for p in a]; F = (.34, .48)
    legs = [[(.06, .0), (.64, -.02), (.60, -.66)], [(-.02, .0), (-.34, -.58), (-1.0, -.52)]] if phase % 2 == 0 else [[(.06, .0), (.52, -.34), (.84, -.88)], [(-.02, .0), (-.30, -.60), (-.92, -.86)]]
    def foot(a, turn): m = Move(x + a[0] * k, y + a[1] * k, k, turn); g = m(poly([(-.1, .06), (-.11, -.13), (.05, -.15), (.33, -.14), (.35, -.05), (.16, .02), (.09, .08)])); shaded(w, g, BONE, None, w=.036, fill=F); w.line(m([(-.1, -.115), (.33, -.11)]), .04, BRICK, LATE, ends=(1, 1))
    def leg(L, turn, far): g = limb(P(*L), [.19 * k, .145 * k, .08 * k]); foot(L[-1], turn); shaded(w, g, skin[1] if far else skin[0], None if far else skin[1], (-.03, .06), w=.045, fill=F); s = limb(P(L[0], tuple(np.array(L[0]) * .42 + np.array(L[1]) * .58)), [.225 * k, .2 * k]); shaded(w, s, shorts[1] if far else shorts[0], None, w=.042, fill=F)
    def arm(to, far):
        sh = np.array([.30, .84]); to = np.array(to, float); v = to - sh; n = np.array([v[1], -v[0]]) / max(np.linalg.norm(v), .1); mid = sh + v * .48 + n * .15 * (1 if v[0] > 0 else -1); pts = P(sh, mid, to); g = limb(pts, [.105 * k, .09 * k, .062 * k]); shaded(w, g, skin[1] if far else skin[0], None if far else skin[1], (-.02, .05), w=.042, fill=F if far else (.46, .56), draw=DRAW if far else (.62, .74)); s = limb(P(sh, sh + (mid - sh) * .6), [.15 * k, .13 * k]); shaded(w, s, shirt[1] if far else shirt[0], None, w=.042, fill=F if far else (.48, .58), draw=DRAW if far else (.64, .76)); return np.array(pts[-1][:2]), np.array(pts[-1][:2]) - np.array(pts[1][:2])
    ends = {}
    if back is not None: ends["back"] = arm(back, True)
    leg(legs[1], -1.15 if phase % 2 == 0 else -.75, True); body = poly(P((-.2, -.04), (-.13, .34), (.0, .78), (.16, .98), (.38, .98), (.48, .78), (.42, .4), (.26, .0), (.02, -.1))); shaded(w, body, shirt[0], shirt[1], (-.07, .05), w=.048, fill=F); leg(legs[0], .22 if phase % 2 == 0 else .42, False); w.fill(body.buffer(-.035).intersection(sharp(P((-.5, .42), (.9, .3), (.9, .44), (-.5, .56)))), BONE, LATE)
    head(w, Move(x + .13 * k, y + .92 * k, .8 * k, -.1), w=.036, **face)
    if front is not None: ends["front"] = arm(front, False)
    return ends


def grip(w, end, skin, k, pose="fist", turn=0.0, far=False):
    """The hand at the end of an arm drawn by `runner`."""
    p, d = end; a = np.arctan2(d[1], d[0]) + turn; draw_hand(w, Move(*(p - np.array([np.cos(a), np.sin(a)]) * .03 * k), .2 * k, a), skin, pose, w=.03, nails=False, fill=(.58, .66) if not far else (.4, .5), draw=(.7, .8) if not far else DRAW); return p + np.array([np.cos(a), np.sin(a)]) * .17 * k


def diner(w, x, y, k, cloth, face, flip=False):
    """Somebody behind the table: shoulders and a profile."""
    m = Move(x, y, k, 0, flip); shaded(w, m(poly([(-.62, -.95, "c"), (-.66, -.35), (-.5, -.05), (-.16, .08), (.24, .08), (.5, -.06), (.66, -.36), (.62, -.95, "c")])), cloth[0], cloth[1], ((-.09 if not flip else .09) * k, .05 * k), w=.05, fill=(.34, .46)); head(w, Move(x + (-.16 if not flip else .16) * k, y - .02 * k, 1.02 * k, 0, flip), w=.042, **face); shaded(w, m(limb([(-.16, .04), (.06, -.04), (.27, .05)], [.07] * 3)), cloth[0], None, w=.036, fill=LATE, draw=(.7, .78))


# --------------------------------------------------------------------------------------------------------- the last yard
def plug(w, m, shell=BONE, dark=SHADE):
    """Three pins in a line, the Italian way. The pins point along +x and end at the origin."""
    for y in (-.38, 0, .38): shaded(w, m(box(-.62, y - .075, 0, y + .075, .07)), "#d9b25a", "#a77a2c", (-.0, .06 * m.k), w=.042); w.fill(m(box(-.62, y - .075, -.38, y + .075)), INK, FACE, dry=0)
    g = m(poly([(-.6, .62, "c"), (-.6, -.62, "c"), (-1.0, -.66), (-1.5, -.5), (-1.9, -.2), (-2.05, -.13, "c"), (-2.05, .13, "c"), (-1.9, .2), (-1.5, .5), (-1.0, .66)])); shaded(w, g, shell, dark, (-.05, .16), w=.062)
    for i in range(4): x = -1.02 - i * .15; h = .44 - i * .07; w.line(m(smooth([(x, h), (x - .05, 0), (x, -h)])), .045, INK, LATE)
    for i in range(3): w.shape(m(box(-2.32 + i * .1, -.11, -2.25 + i * .1, .11, .02)), INK, .0, fill=FACE)


def socket(w, x, y, k=1.0, face="#f1e8d3"):
    g = box(x - .82 * k, y - 1.3 * k, x + .82 * k, y + 1.3 * k, .16 * k); w.fill(affinity.translate(g, .1, -.12), INK, (.34, .42), dry=.05); shaded(w, g, face, SHADE, (-.09, .1), w=.065); i = box(x - .52 * k, y - .98 * k, x + .52 * k, y + .98 * k, .1 * k); w.edge(i, .036, INK, LATE)
    for d in (-.58, 0, .58): w.shape(oval(x, y + d * k, .15 * k), INK, .03, fill=FACE, draw=LATE); w.line(arc(x, y + d * k, .19 * k, -.6, 1.9), .03, SAFFRON, (.72, .82))
    for d in (-1.13, 1.13): w.shape(oval(x, y + d * k, .06 * k), "#c9ccc0", .026, fill=FACE, draw=LATE); w.line([(x - .04 * k, y + d * k - .03), (x + .04 * k, y + d * k + .03)], .02, INK, LATE)
