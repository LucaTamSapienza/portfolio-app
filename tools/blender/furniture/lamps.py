"""What gives light: the zinc-coated curve of the suburbs, the lantern on the wall, the cast-iron post of the centre,
the low one of the campus. And the wooden pole that only carries wires."""
import math
import numpy as np
from shapes import *


def lamp(L):
    """Steel post in one piece bent over the road, 7.3 m, arm 1.2 m, old sodium head."""
    far = L > 0; n = 6 if far else 14; res = []
    y0, y1, reach = 5.75, 7.26, .92                                                     # where the bend starts, where the head sits
    t = np.linspace(0, 1, 5 if far else 13)[:, None]; a = np.array([0, y0, 0.]); b = np.array([0, y0 + 1.25, .02]); c = np.array([0, y1 - .02, .32]); d = np.array([0, y1 + .10, reach])
    arc = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d; low = np.array([[0, y, 0] for y in ((0, 2.3) if far else (0, 1.15, 2.3, 4.0))]); P = np.vstack([low, arc])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); R = np.interp(s, [0, 2.3, 5.75, s[-1]], [.082, .073, .056, .030])
    T, X, Y = frames(P, up=(0, 0, 1)); th = np.linspace(0, 2 * math.pi, n + 1)[:-1]; ring = P[:, None] + R[:, None, None] * (np.cos(th)[None, :, None] * X[:, None] + np.sin(th)[None, :, None] * Y[:, None])
    k = 2 if far else 3                                                                 # pieces, so that what is at eye height gets its pixels
    for i, j in ((0, k), (k - 1, len(P))):
        res += sweep(ring[i:j], "zinc_low" if i == 0 else "zinc", caps=(False, False))
    # head: a pressed shell with a bowl under it, tipped up a little
    tip = xf_at((0, y1 + .10, reach - .06), 9)
    prof = [(0, .030, .032, .030), (.05, .045, .045, .040), (.16, .095, .070, .045), (.30, .135, .082, .046), (.46, .140, .070, .044), (.58, .105, .046, .036), (.635, .050, .020, .022)]
    prof = prof[::2] if far else prof; m = 8 if far else 18; th = np.linspace(0, 2 * math.pi, m + 1)[:-1]
    shell = [[(w * math.copysign(abs(math.cos(q)) ** .8, math.cos(q)), (h if math.sin(q) > 0 else lo) * math.sin(q), z) for q in th] for z, w, h, lo in prof]
    res += xf(sweep(shell, "head"), *tip)
    bowl = [(z, w, dp) for z, w, dp in ((.20, .075, .012), (.27, .108, .050), (.38, .116, .072), (.49, .100, .050), (.55, .066, .012))]
    if far:
        res += xf([sheet_bowl(bowl[::2], 4, "bulb", 1.0)], *tip)
    else:
        res += xf([sheet_bowl(bowl, 8, "glass", 1.0)], *tip) + xf([sheet_bowl(bowl, 6, "bulb", .72)], *tip)
        res += xf(slab((.05, .018, .085), "head", (0, .082, .30)), *tip) + xf(turn([(.040, -.03), (.043, -.028), (.043, .05), (.038, .055)], "zinc", 14, axis="z", c=(0, 0, .02)), *tip)
        # ground: a ring of mortar, the little door, bands, a cable that somebody clipped on
        res += turn([(.215, 0), (.20, .022, .01), (.135, .060, .012), (.079, .085)], "mortar", 18, a=22)
        res += door(.0795, .82, .10, .30, "zinc_low") + [q for y in (2.32, 2.62, 5.2) for q in band(radius(y), y, "steel")]
        res += bar([(radius(y) * -.75, y, -radius(y) * .8) for y in (.09, 1.2, 2.4, 3.2)], .007, "black", n=4, a=36) + turn([(.0815, 2.27), (.0815, 2.33)], "zinc", 14)
    if far:
        res += turn([(.20, 0), (.082, .08)], "mortar", 6)
    return res, {"socket_light": (0, 7.3 - .02, 1.2)}


radius = lambda y: float(np.interp(y, [0, 2.3, 5.75], [.082, .073, .056]))
xf_at = lambda p, pitch: (rot("x", -pitch), np.array(p, float))


def sheet_bowl(prof, m, mat, k):
    """The belly of the lamp: rows across, going down in the middle."""
    a = np.linspace(-math.pi / 2, math.pi / 2, m + 1); P = np.array([[(w * k * math.sin(q), -.036 - dp * k * math.cos(q), .38 + (z - .38) * k) for q in a] for z, w, dp in prof]); return down(skin(P, mat))


def down(c):
    return c if c.N[:, 1].mean() < 0 else Chunk(c.P, -c.N, c.F, c.UV, c.mat)


def door(r, y, w, h, mat, face=0.0, th=.004):
    """Inspection door on a round post: a curved plate with an edge, one triangular lock."""
    k = w / 2 / r; A = np.linspace(-k, k, 5); at = lambda a, q, d: (np.sin(a + face) * (r + d), y + q, np.cos(a + face) * (r + d)); res = []
    P = np.array([[at(a, q, th) for a in A] for q in (0, h)]); N = np.array([[at(a, 0, 1 - r) for a in A]] * 2) * [1, 0, 1]; res += [quads(P, unit(N), mat)]
    rim = [(a, 0) for a in A] + [(a, h) for a in A[::-1]]; q = np.array([[at(a, b, d) for d in (-.002, th)] for a, b in rim + rim[:1]]); res += [skin(q, mat)]; o = q[:, 1].mean(0); c = res[-1]; s = np.sign(((c.P - o) * c.N).sum()); res[-1] = Chunk(c.P, c.N * s, c.F, c.UV, mat)
    return res + turn([(.011, 0), (.011, .006), (.006, .006), (.0055, .002), (0, .002)], "steel", 8, axis=(math.sin(face), 0, math.cos(face)), c=at(0, h * .82, th))


def band(r, y, mat, h=.019, face=2.4):
    return turn([(r, y), (r + .0035, y), (r + .0035, y + h), (r, y + h)], mat, 14) + xf(slab((.034, h + .008, .012), mat, (0, y + h / 2, r + .006), skip=("-z",)), rot("y", math.degrees(face)))


def pole(L):
    """Chestnut trunk that has leaned away from its own wires. The wires pass over the origin; the wood stands behind them."""
    far = L > 0; n = 6 if far else 14; rng = np.random.default_rng(3); H = 8.5; top = -.165                    # how far the top has gone sideways at the height of the first wire
    Y = np.array([0, 2.4, H]) if far else np.array([0, .5, 1.2, 2.3, 3.6, 5.0, 6.4, 7.6, H]); bow = lambda y: np.array([top * (y / 7.9) ** 1.35, 0, .035 * math.sin(y * .55)])
    th = np.linspace(0, 2 * math.pi, n + 1)[:-1]; ph = rng.uniform(0, 6, 3)
    def ring(y):
        r = np.interp(y, [0, .35, 2, H], [.150, .134, .124, .086]); q = r * (1 + .025 * np.sin(2 * th + ph[0] + y * .5) + .015 * np.sin(5 * th + ph[1] - y * .9)); c = bow(y); return np.stack([c[0] + q * np.sin(th), np.full(n, y), c[2] + q * np.cos(th)], 1)
    R = [ring(y) for y in Y]; k = 2 if far else 4; res = sweep(R[:k], "wood_low", (False, False)) + sweep(R[k - 1:], "wood", (False, True)); at = lambda y, x=0, z=0: bow(y) + (x, y, z)
    # zinc hat, three spools on their irons, a box, straps, the pipe that takes the wire underground
    for y in (7.9, 7.55, 7.2):
        c = np.array([0, y, 0.]); w = at(y)
        if far:
            res += turn([(.04, y - .045), (.04, y + .045)], "china", 5)
            continue
        res += turn([(.022, y - .046), (.040, y - .044, .006), (.043, y - .022, .008), (.024, y - .004, .006), (.024, y + .004, .006), (.043, y + .022, .008), (.040, y + .044, .006), (.022, y + .046)], "china", 10, a=30)
        for s in (-1, 1):
            res += slab((abs(w[0]) + .02, .006, .034), "rust", (w[0] / 2 + .005, y + s * .056, bow(y)[2] * .5))
        res += bar([(0, y - .085, 0), (0, y + .075, 0)], .008, "rust", n=5, smooth=False)
    if not far:
        r = lambda y: float(np.interp(y, [0, .35, 2, H], [.150, .134, .124, .086])) * 1.02
        res += turn([(.105, 8.50), (.106, 8.525), (.05, 8.56), (0, 8.575)], "zinc", 12, c=bow(8.5)) + slab((.05, .95, .008), "rust", at(7.55, .088, 0), R=rot("y", 90))
        res += [q for y in (7.02, 6.2, 3.05, 2.72) for q in xf(band(r(y), 0, "steel", face=-1.0), None, at(y))]
        b = at(2.88, 0, r(2.9) + .055); res += cube((.20, .29, .10), "box_grey", .008, t=b) + slab((.17, .012, .004), "black", b + (0, -.10, .051)) + bar([b + (.05, -.14, 0), at(2.4, .05, r(2.4) + .02), at(1.2, .055, r(1.2) + .018), at(.0, .06, r(0) + .012)], .016, "pipe", n=7, a=34)
        res += bar([b + (-.05, .14, 0), at(3.6, -.05, r(3.6) + .008), at(5.5, -.03, r(5.5) + .008), at(6.9, .05, r(6.9) + .01), at(7.18, .10, .04), at(7.2, .16, .02)], .008, "black", n=4, a=36) + bar([at(7.2, .15, .02), at(7.05, .11, .09), at(7.3, .10, .08), at(7.55, .15, .02)], .006, "black", n=4, a=36)
        res += slab((.085, .115, .003), "plate", at(2.05, 0, r(2.05) + .003))
    return res, {f"socket_wire_{i + 1}": (0, y, 0) for i, y in enumerate((7.9, 7.55, 7.2))}


WALL = .72                                                                               # from the light to the plaster


def square(h0, h1, w0, w1):
    return np.array([[(sx * w, y, sz * w) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, w in ((h0, w0), (h1, w1))])


def panes(h0, h1, w0, w1, mat):
    q = square(h0, h1, w0, w1); res = []
    for i in range(4):
        P = np.array([q[0, i], q[0, (i + 1) % 4], q[1, (i + 1) % 4], q[1, i]]); n = unit(np.cross(P[1] - P[0], P[3] - P[0])); n = n if n @ (P.mean(0) * [1, 0, 1]) > 0 else -n; x = unit(P[1] - P[0]); y = np.cross(n, x); res.append(Chunk(P, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], np.stack([(P - P[0]) @ x, (P - P[0]) @ y], 1), mat))
    return res


def edges(h0, h1, w0, w1, r, mat):
    q = square(h0, h1, w0, w1); return [c for i in range(4) for c in bar([q[0, i], q[1, i]], r, mat, n=4, smooth=False, caps=False)]


def lamp_wall(L):
    """Square lantern on a cast bracket, as in any lane of the centre: brass that went brown, frosted panes."""
    far = L > 0; y0, y1, y2 = 4.40, 4.79, 4.935; b, w, e = .098, .192, .222; res = []
    hoop = lambda y, w_, t, h, m: [c for s in (-1, 1) for c in slab((2 * w_ + t, h, t), m, (0, y, s * w_)) + slab((t, h, 2 * w_ - t), m, (s * w_, y, 0), skip=("-z", "+z"))]
    if far:
        res += panes(y0, y1, b, w, "bulb") + sweep(square(y1, y2, e, .10), "brass", (True, True)) + turn([(.05, y2), (.0, y2 + .09)], "brass", 5) + sweep(square(y0 - .10, y0, .03, b), "brass", (True, False))
        res += slab((.03, .035, WALL), "iron_blue", (0, y0 - .115, -WALL / 2)) + slab((.012, .20, .42), "iron_blue", (0, y0 - .24, -WALL + .21)); return res, {"socket_light": (0, 4.6, 0)}
    res += panes(y0, y1, b, w, "glass") + edges(y0, y1, b, w, .0095, "brass") + hoop(y0, b, .022, .024, "brass") + hoop(y1 - .004, w, .022, .020, "brass")
    res += sweep([sq for sq in square(y1 + .004, y1 + .022, e, e)] + [square(0, y1 + .030, 1, e - .03)[1]], "brass", (True, False)) + panes(y1 + .030, y2, e - .035, .108, "glass") + edges(y1 + .026, y2, e - .030, .112, .009, "brass") + hoop(y2, .106, .020, .018, "brass")
    res += turn([(.112, y2 + .008), (.080, y2 + .028, .01), (.060, y2 + .045), (.060, y2 + .066), (.076, y2 + .070), (.040, y2 + .092, .01), (.012, y2 + .100), (.012, y2 + .112)], "brass", 14, a=24) + ball((0, y2 + .128, 0), .020, "brass", 8, 5)
    res += turn_smooth([(.012, 4.445), (.034, 4.47), (.050, 4.54), (.052, 4.60), (.040, 4.68), (.012, 4.72)], "bulb", 10) + turn([(.024, y0), (.024, y0 + .05)], "china", 8)
    res += sweep(square(y0 - .006, y0, b + .008, b + .008), "brass", (True, True)) + turn([(.016, y0 - .125), (.034, y0 - .118, .006), (.034, y0 - .096, .006), (.018, y0 - .080, .006), (.018, y0 - .040, .006), (.052, y0 - .006)], "iron_blue", 12, a=24)
    # the bracket: a round bar, and under it what the foundry liked best
    yb = y0 - .108; wall = -WALL; res += bar([(0, yb + .005, .01), (0, yb, -.35), (0, yb - .012, wall)], .0135, "iron_blue", n=8) + ball((0, yb + .004, .022), .020, "iron_blue", 8, 5)
    res += slab((.052, .40, .014), "iron_blue", (0, yb - .175, wall + .007), skip=("-z",)) + [c for y in (yb - .02, yb - .33) for c in turn([(.011, 0), (.011, .007), (.004, .010), (0, .010)], "rust", 6, axis="z", c=(.0, y, wall + .014))]
    res += strap([(0, yb - .345, wall + .014), (0, yb - .335, wall + .10), (0, yb - .24, wall + .26), (0, yb - .13, wall + .38), (0, yb - .055, wall + .50), (0, yb - .03, wall + .56)], .022, .009, "iron_blue")
    for cz, cy, r, a0, turns in ((.105, -.105, .088, -90, 1.7), (.245, -.105, .066, 200, -1.5), (.115, -.265, .062, 90, 1.4), (.362, -.066, .045, 230, -1.4), (.462, -.036, .026, 230, -1.2)):
        res += strap(spiral((0, yb + cy, wall + cz), r, r * .20, a0, turns, n=30), .016, .007, "iron_blue", a=36) + ball((0, yb + cy, wall + cz), r * .22, "iron_blue", 6, 4)
    res += bar([(0, yb + .015, -.03), (.02, yb + .02, -.3), (.018, yb + .012, wall + .03), (.02, yb + .30, wall + .012), (.02, yb + .75, wall + .010)], .006, "black", n=4, a=36)
    return res, {"socket_light": (0, 4.6, 0)}


def crown(r, y, k, mat, h=.032):
    """The little palmettes around the hat of a Roman lantern."""
    return [c for i in range(k) for c in xf([Chunk([(-.4 * h, 0, 0), (.4 * h, 0, 0), (.34 * h, .55 * h, .004), (0, h, .008), (-.34 * h, .55 * h, .004)], [(0, 0, 1)] * 5, [(0, 1, 2), (0, 2, 4), (4, 2, 3)], np.array([(-.4, 0), (.4, 0), (.34, .55), (0, 1), (-.34, .55)]) * h, mat)], rot("y", 360 * i / k), rot("y", 360 * i / k) @ (0, y, r))]


def lamp_roman(L):
    """Cast-iron post of the centre with a round lantern. The light sits at five metres."""
    far = L > 0; res = []; y = 4.66
    if far:
        res += turn_smooth([(.24, 0), (.20, .16), (.12, .5), (.085, .95), (.062, 1.2), (.040, y - .22), (.06, y - .1), (.10, y)], "iron", 7) + turn_smooth([(.112, y), (.178, y + .40)], "bulb", 7)
        return res + turn([(.235, y + .40), (.235, y + .45), (.12, y + .57), (.03, y + .70)], "iron", 7), {"socket_light": (0, 5.0 - .13, 0)}
    # plinth and first drum
    res += turn([(.262, 0), (.262, .055, .008), (.232, .075, .006), (.232, .115, .006), (.205, .135, .01), (.186, .175, .012), (.186, .20)], "iron", 18)
    leaf = lambda A, Y: .013 * np.abs(np.cos(4 * A)) * np.interp(Y, [.2, .3, .62, .70], [.2, 1, 1, 0]); res += turn_smooth([(.186, .20), (.178, .30), (.146, .46), (.112, .62), (.104, .70)], "iron_leaf", 32, wobble=leaf)
    res += turn([(.104, .70), (.128, .715, .006), (.128, .745, .006), (.100, .765, .006), (.092, .80)], "iron", 18) + turn([(.088, .80), (.083, 1.38)], "iron_flute", 20)
    res += turn([(.083, 1.38), (.104, 1.395, .008), (.108, 1.425, .008), (.086, 1.445, .006), (.070, 1.49, .02), (.066, 1.52)], "iron", 18)
    res += turn([(.064, 1.52), (.052, 3.35)], "iron_flute", 16) + turn([(.052, 3.35), (.070, 3.365, .006), (.070, 3.40, .006), (.050, 3.42, .005), (.048, 3.46)], "iron", 16) + turn([(.047, 3.46), (.041, y - .30)], "iron", 14)
    res += turn([(.041, y - .30), (.066, y - .285, .006), (.066, y - .262, .006), (.040, y - .235, .01), (.036, y - .19, .02), (.052, y - .14, .02), (.090, y - .075, .02), (.112, y - .03, .008), (.122, y - .012), (.122, y + .012), (.104, y + .016)], "iron", 18)
    # lantern
    g0, g1 = .108, .176; h = .41; res += turn_smooth([(g0, y + .014), (g1, y + h)], "glass", 18); ribs = 6
    for i in range(ribs):
        a = 2 * math.pi * i / ribs; q = lambda r, yy: (r * math.sin(a), yy, r * math.cos(a)); res += bar([q(g0 + .004, y + .01), q(g1 + .004, y + h)], .0068, "iron", n=4, smooth=False, caps=False)
    res += turn([(.150, y + h - .010), (.186, y + h - .010), (.190, y + h + .012), (.232, y + h + .022, .006), (.236, y + h + .044, .006), (.206, y + h + .058)], "iron", 18) + crown(.224, y + h + .044, 18, "iron", .040)
    res += turn([(.206, y + h + .058), (.190, y + h + .085, .02), (.120, y + h + .150, .05), (.074, y + h + .172), (.074, y + h + .205), (.096, y + h + .212, .004), (.070, y + h + .240, .02), (.022, y + h + .262, .01), (.014, y + h + .280)], "iron", 18) + ball((0, y + h + .298, 0), .021, "iron", 8, 6, 1.25)
    res += turn_smooth([(.014, y + .06), (.036, y + .09), (.050, y + .17), (.050, y + .24), (.038, y + .31), (.012, y + .345)], "bulb", 10) + turn([(.028, y + .016), (.028, y + .07)], "china", 8) + turn([(.17, y + h - .012), (.03, y + h - .03), (0, y + h - .03)], "enamel", 12)
    # door for the electrician, low on the drum
    res += door(.0862, .86, .085, .24, "iron", face=2.6)
    return res, {"socket_light": (0, y + .21, 0)}


def lamp_low(L):
    """The post of the campus lawns: plain steel, a milky cone, a flat hat. The light sits at 3.7 m."""
    far = L > 0; res = []; y = 3.50
    if far:
        return turn_smooth([(.10, 0), (.052, .06), (.045, 1.2), (.036, y - .06), (.05, y)], "green", 6) + turn_smooth([(.085, y), (.150, y + .34)], "bulb", 7) + turn([(.255, y + .34), (.25, y + .37), (.05, y + .455), (0, y + .47)], "green", 7), {"socket_light": (0, 3.7, 0)}
    res += turn([(.150, 0), (.150, .014, .003), (.070, .016), (.070, .07, .006), (.0585, .078)], "green", 20) + [c for i in range(4) for c in xf(nut((0, .014, .118), (0, 1, 0), .0125, .014), rot("y", 45 + 90 * i))]
    res += turn([(.0575, .07), (.0575, 1.10)], "green", 16) + turn([(.0575, 1.10), (.064, 1.105, .003), (.064, 1.135, .003), (.046, 1.165)], "green", 16) + turn([(.045, 1.16), (.038, y - .09)], "green", 14) + door(.0575, .42, .075, .22, "green", face=.4)
    res += turn([(.038, y - .09), (.052, y - .085, .004), (.052, y - .060, .004), (.044, y - .05), (.060, y - .03, .01), (.100, y - .012), (.104, y + .004), (.088, y + .006)], "green", 18)
    res += turn_smooth([(.086, y + .004), (.120, y + .17), (.150, y + .335)], "glass", 18) + turn_smooth([(.014, y + .08), (.034, y + .10), (.042, y + .17), (.034, y + .24), (.010, y + .265)], "bulb", 12) + turn([(.030, y + .004), (.030, y + .08)], "china", 8)
    for i in range(4):
        a = math.pi * (.25 + .5 * i); q = lambda r, yy: (r * math.sin(a), yy, r * math.cos(a)); res += bar([q(.098, y), q(.160, y + .34)], .0055, "green", n=5, smooth=False, caps=False)
    res += turn([(.145, y + .334), (.262, y + .334), (.268, y + .346, .004), (.250, y + .362, .01), (.070, y + .425, .02), (.060, y + .452, .01), (.012, y + .466), (0, y + .468)], "green", 24)
    return res, {"socket_light": (0, 3.7, 0)}
