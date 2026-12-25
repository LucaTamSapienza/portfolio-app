"""What stands at the height of the hands: the fountain, the bollard, the bin, the no-parking sign, the traffic light."""
import math
import numpy as np
from shapes import *
from lamps import door, band

STONE = .062                                                                             # the kerb of the fountain above the pavement


def nasone(L):
    """The Roman fountain: a cast drum of 1.15 m on its stone, one bent pipe that never stops."""
    far = L > 0; n = 9 if far else 30; y = STONE; res = []; F = np.array([0, 0, -.16]); body = []
    if far:
        body += turn_smooth([(.166, y), (.166, y + .20), (.138, y + .30), (.145, y + .37), (.125, y + .41), (.121, y + .98), (.150, y + 1.02), (.150, y + 1.06)], "cast", n) + turn([(.150, y + 1.06), (.085, y + 1.075), (.06, y + 1.12), (0, y + 1.15)], "cast", n)
        body += bar([(0, y + .665, .12), (0, y + .66, .24), (0, y + .56, .30)], .015, "spout", n=4); res = xf(body, None, F)
        return res + slab((.92, STONE, 1.06), "stone", (0, STONE / 2, .05), skip=("-y",)) + slab((.24, .004, .24), "grate", (0, STONE, DRAIN)), SOCK
    body += turn([(.170, y - .01), (.170, y + .195, .012), (.158, y + .215, .01), (.139, y + .285, .03), (.137, y + .315)], "cast", n, a=22)                     # foot
    body += turn([(.137, y + .315), (.152, y + .330, .012), (.152, y + .368, .012), (.131, y + .390, .006), (.1275, y + .415)], "cast", n, a=22)
    body += turn([(.1275, y + .415), (.1235, y + .845)], "cast_body", n) + turn([(.1235, y + .845), (.138, y + .855, .008), (.138, y + .880, .008), (.1235, y + .890)], "cast", n, a=22) + turn([(.1235, y + .890), (.1235, y + .985)], "cast_body", n)
    body += turn([(.1235, y + .985), (.134, y + 1.000, .008), (.152, y + 1.018, .01), (.156, y + 1.045, .012), (.147, y + 1.062, .004), (.146, y + 1.066)], "cast", n, a=22) + turn([(.146, y + 1.066), (.140, y + 1.072, .004), (.084, y + 1.079), (.080, y + 1.083)], "cast", n)
    # the hat: a shell with sixteen petals
    pet = lambda A, Y: .0065 * np.abs(np.cos(8 * A)) * np.interp(Y, [y + 1.083, y + 1.10, y + 1.135, y + 1.150], [.4, 1, .8, 0])
    t = np.linspace(0, math.pi / 2, 7); body += turn_smooth(np.stack([.078 * np.cos(t) ** .8, y + 1.082 + .066 * np.sin(t)], 1), "cast", 48, wobble=pet) + ball((0, y + 1.150, 0), .013, "cast", 8, 5)
    # boss, spout, the plug behind, the plate with two screws, the arms of the city without a word on them
    ys = y + .665; body += turn([(.050, .118), (.050, .128, .004), (.040, .133), (.040, .141, .004), (.029, .146), (.029, .154, .004), (.019, .158)], "cast", 22, axis="z", c=(0, ys, 0), a=22)
    body += bar([(0, ys, .148), (0, ys + .010, .185), (0, ys + .004, .225), (0, ys - .030, .262), (0, ys - .075, .283), (0, ys - .118, .290)], lambda s: .0145 - .001 * s + .003 * math.exp(-((s - .97) / .03) ** 2), "spout", n=10, ds=.03, a=16, caps=False)
    body += turn([(.0115, 0), (.0150, .001), (.0150, .02)], "spout", 12, axis=(0, 1, -.07), c=(0, ys - .118, .290)) + [Chunk(c.P, -c.N, c.F, c.UV, "black_in") for c in turn([(.0112, 0), (.0112, .03), (0, .03)], "black_in", 10, axis=(0, 1, -.07), c=(0, ys - .118, .290))]
    body += xf(turn([(.013, .115), (.013, .150), (.018, .150), (.018, .163, .003), (.007, .166), (.007, .185), (0, .186)], "brass_old", 8, axis="z", c=(0, y + .935, 0)), rot("y", 98))
    body += wrap_plate(.1240, y + .935, .078, .058, "cast", .0035) + shield(.1246, y + .78, "cast")
    res += xf(body, None, F)
    # the stone: worn slab with a bowl where the water has been falling since before anybody was born
    w, d, cz = .47, .55, .05; us = np.linspace(-w, w, 17); vs = np.unique(np.concatenate([np.linspace(-d, d, 9), np.linspace(-.10, .32, 11)])); wear = lambda a, b: .004 * np.sin(a * 5 + 1) * np.cos(b * 4) + .0015 * np.sin(a * 17 + b * 13)
    def top(u, v):
        z = v + cz; q = np.maximum(np.abs(u) / .20, np.abs(z - DRAIN) / .20); bowl = np.clip(1 - np.hypot(u / .30, (z - DRAIN) / .30), 0, 1); e = np.minimum(w - np.abs(u), d - np.abs(v)); h = STONE - .003 + wear(u, z) * .55 - .036 * np.clip(bowl * 2.4, 0, 1) ** 1.2 - .012 * np.exp(-e / .014); r = 1 - .004 * (np.sin(u * 31) * np.sin(v * 27)) * (e < .001)
        return np.stack([u * r, h, z], -1)
    res += sheet(top, us, vs, "stone", (0, 1, 0)); rim = np.concatenate([[(u, -d) for u in us], [(w, v) for v in vs[1:]], [(u, d) for u in us[::-1][1:]], [(-w, v) for v in vs[::-1][1:]]]); E = top(rim[:, 0], rim[:, 1]); q = np.stack([E * [1, 0, 1] - [0, .03, 0], E], 1)
    c = skin(q, "stone"); s = np.sign((c.N * (c.P - [0, 0, cz])).sum()); res.append(Chunk(c.P, c.N * s, c.F, c.UV, "stone"))
    g = STONE - .036; bars = [(-.085 + .034 * i) for i in range(6)]; res += slab((.25, .010, .25), "black_in", (0, g - .010, DRAIN), skip=("-y", "-x", "+x", "-z", "+z"))
    for s in (-1, 1):
        res += cube((.25, .014, .030), "grate", .003, t=(0, g + .002, DRAIN + s * .110)) + cube((.030, .014, .19), "grate", .003, t=(s * .110, g + .002, DRAIN))
    for b in bars[1:-1] if len(bars) > 5 else bars:
        res += cube((.017, .012, .20), "grate", .003, skip=("-y", "-z", "+z"), t=(b, g + .001, DRAIN))
    return res, SOCK


DRAIN = -.16 + .312
SOCK = {"socket_water": (0, STONE + .665 - .120, -.16 + .290), "socket_drain": (0, STONE - .030, DRAIN)}


def wrap_plate(r, y, w, h, mat, th, face=0.0):
    k = w / 2 / r; res = []
    for a0, a1 in ((-k, k),):
        A = np.linspace(a0, a1, 5); at = lambda a, q, d: (np.sin(a + face) * (r + d), y + q, np.cos(a + face) * (r + d)); P = np.array([[at(a, q, th) for a in A] for q in (-h / 2, h / 2)]); N = np.array([[(math.sin(a + face), 0, math.cos(a + face)) for a in A]] * 2); res += [quads(P, N, mat)]
        loop = [(a, -h / 2) for a in A] + [(a, h / 2) for a in A[::-1]]; q = np.array([[at(a, b, d) for d in (0, th)] for a, b in loop + loop[:1]]); c = skin(q, mat); s = np.sign(((c.P - q[:, 1].mean(0)) * c.N).sum()); res.append(Chunk(c.P, c.N * s, c.F, c.UV, mat))
    for s in (-1, 1):
        a = s * k * .72; res += turn([(.004, 0), (.004, .0025), (0, .0025)], "rust", 6, axis=(math.sin(a), 0, math.cos(a)), c=at(a, 0, th))
    return res


def shield(r, y, mat):
    """A crowned shield in relief, worn by a hundred coats of paint."""
    on = lambda q, d: (np.stack([np.sin(q[:, 0] / r) * (r + d), y + q[:, 1], np.cos(q[:, 0] / r) * (r + d)], 1), np.stack([np.sin(q[:, 0] / r), 0 * q[:, 0], np.cos(q[:, 0] / r)], 1)); res = []
    out = np.array([(-.030, .034), (-.012, .028), (0, .033), (.012, .028), (.030, .034), (.028, .010), (.031, -.006), (.020, -.026), (0, -.042), (-.020, -.026), (-.031, -.006), (-.028, .010)]); cr = np.array([(-.026, .040), (.026, .040), (.029, .046), (.033, .062), (.019, .054), (.011, .066), (0, .055), (-.011, .066), (-.019, .054), (-.033, .062), (-.029, .046)])
    for lp, d in ((out, .0055), (out * .78, .0075), (cr, .0065)):
        for a, k in ((1.0, d - .002), (.93, d)):
            c = lp.mean(0); X = c + (lp - c) * a; res += patch(X, lambda q: on(q, k), mat)
        P0, N0 = on(lp * 1.0, 0); P1, _ = on(lp, d - .002); q = np.stack([P0, P1], 1); q = np.concatenate([q, q[:1]]); c = skin(q, mat); s = np.sign(((c.P - P1.mean(0)) * c.N).sum()); res.append(Chunk(c.P, c.N * s, c.F, c.UV, mat))
    return res


def bollard(L):
    """The "parigino" of San Lorenzo: cast iron, a neck, a ball. Somebody parked into this one, and it never stood straight again."""
    far = L > 0; hit = lambda P: P + np.stack([.030 * np.clip(P[:, 1] / .8, 0, 1) ** 1.6 + 0 * P[:, 0], 0 * P[:, 0], -.018 * np.clip(P[:, 1] / .8, 0, 1) ** 1.3], 1)
    if far:
        return moved(turn_smooth([(.055, 0), (.040, .05), (.036, .66)], "iron_post", 5) + turn([(.036, .66), (.046, .69), (.043, .765), (0, .80)], "iron_post", 5), hit), {}
    n = 18; dent = lambda A, Y: -.0075 * np.exp(-((Y - .37) / .035) ** 2) * np.exp(-((A - 2.1) / .55) ** 2) - .004 * np.exp(-((Y - .52) / .02) ** 2) * np.exp(-((A - 4.4) / .4) ** 2)
    res = turn([(.066, 0), (.064, .012, .004), (.056, .020, .004), (.050, .052, .006), (.0415, .062)], "iron_post", n) + turn_smooth([(.0415, .062), (.0405, .20), (.040, .31), (.0398, .345), (.0396, .38), (.0393, .42), (.039, .49), (.0388, .52), (.0385, .55), (.0378, .640)], "iron_post", n, wobble=dent)
    res += turn([(.0378, .640), (.0465, .646, .003), (.0465, .664, .003), (.030, .674, .004), (.0265, .690), (.0265, .712)], "iron_post", n, a=24)
    t = np.linspace(-1.02, math.pi / 2, 9); res += turn_smooth(np.stack([.0455 * np.cos(t), .744 + .0455 * np.sin(t) * 1.06], 1), "iron_post", n) + turn([(.012, .790), (.009, .7975, .002), (0, .800)], "iron_post", 8)
    return moved(res, hit), {}


def bin_(L):
    """Street bin of dark cast iron: ribbed drum, a hood on four feet, the bag folded over the mouth."""
    far = L > 0; res = []; R = .205
    if far:
        return turn([(.225, 0), (R, .06), (R, .74)], "bin", 8) + turn([(R - .02, .74), (R - .02, .86)], "bag", 8) + turn([(.23, .86), (.225, .90), (.10, .965), (0, .975)], "bin", 8), {}
    res += turn([(.232, 0), (.232, .040, .006), (.214, .058, .008), (R, .075)], "bin", 32) + turn([(R, .075), (R, .690)], "bin_rib", 32) + turn([(R, .690), (.222, .700, .006), (.222, .728, .006), (.206, .742, .004), (.186, .742), (.186, .70)], "bin", 32, a=20)
    rng = np.random.default_rng(8); f = rng.uniform(0, 6, 4); fold = lambda A, Y: .004 * np.sin(5 * A + f[0]) * np.interp(Y, [.60, .69, .74, .80], [1, .1, .1, .6]) + .0022 * np.sin(13 * A + f[1] + Y * 30)
    res += turn_smooth([(.214, .640), (.2165, .690), (.2275, .702), (.2285, .730), (.212, .764), (.190, .768), (.172, .745), (.160, .66), (.10, .58), (.0, .57)], "bag", 34, wobble=lambda A, Y: fold(A, Y) + .003 * (Y < .69) * np.sin(9 * A + f[2]))
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; q = lambda r, y: (r * math.sin(a), y, r * math.cos(a)); res += strap([q(.200, .735), q(.205, .81), q(.200, .885)], .052, .010, "bin", side=(math.cos(a), 0, -math.sin(a)))
    res += turn([(.186, .872), (.236, .872), (.241, .880, .004), (.241, .905, .006), (.226, .918, .006), (.150, .958, .05), (.050, .982, .03), (.032, .985), (.028, .997, .004), (0, .999)], "bin", 32, a=18) + turn([(.19, .874), (0, .874)][::1], "bin", 20)
    res += wrap_plate(R + .008, .50, .10, .13, "brass_old", .003) + door(R + .006, .16, .05, .035, "bin", 1.2)
    return moved(res, lambda P: P + np.stack([.022 * P[:, 1], 0 * P[:, 0], -.012 * P[:, 1]], 1)), {}


def sign_no(L):
    """No parking: a disc that lost its colours to the sun, on a zinc pole that took a mirror or two."""
    far = L > 0; res = []; n = 5 if far else 12; tilt = lambda P: P + np.stack([.020 * P[:, 1], 0 * P[:, 0], .004 * P[:, 1]], 1); Rd = .205; y = 2.16
    res += turn([(.030, 0), (.030, 1.2)], "zinc_low", n) + turn([(.030, 1.2), (.030, 2.46)], "zinc", n) + turn([(.032, 2.455), (.030, 2.475), (0, 2.48)], "black", n)
    face = turn([(Rd, .0), (Rd, .012, .003), (Rd - .006, .012), (Rd - .006, .009)], "alu", 10 if far else 32, axis="z", c=(0, y, .040)) if not far else []; k = 10 if far else 32
    ring = ellipse(0, 0, Rd - .004, n=k); res += face + patch(ring, lambda q: (np.stack([q[:, 0], y + q[:, 1], 0 * q[:, 0] + .049], 1), np.tile([0, 0, 1.], (len(q), 1))), "sign_blue") + patch(ring, lambda q: (np.stack([q[:, 0], y + q[:, 1], 0 * q[:, 0] + .040], 1), np.tile([0, 0, -1.], (len(q), 1))), "alu")
    if not far:
        res += turn([(.075, 0), (.060, .012, .004), (.032, .022)], "mortar", 14) + [c for s in (-.09, .09) for c in slab((.24, .030, .008), "zinc", (0, y + s, .035)) + turn([(.0305, y + s - .015), (.034, y + s - .015), (.034, y + s + .015), (.0305, y + s + .015)], "zinc", 12)]
        res += slab((.20, .095, .003), "sign_white", (0, 1.80, .034)) + slab((.05, .02, .006), "zinc", (0, 1.80, .030)) + [c for q in (1.02, 1.10) for c in band(.030, q, "steel", .010, 1.0)]
    return moved(res, tilt), {}


def traffic_light(L):
    """Three lamps on a dark green post, dusty hoods, a box for whoever walks."""
    far = L > 0; res = []; n = 5 if far else 14; W, D, y0, h = .285, .175, 2.42, .295; z = .165
    res += turn([(.060, 0), (.060, 1.3)], "green", n) + turn([(.060, 1.3), (.052, 1.36), (.050, 3.42)], "green", n) + turn([(.052, 3.42), (.03, 3.45), (0, 3.455)], "green", n)
    names = ("lens_green", "lens_amber", "lens_red")
    if far:
        res += slab((W, 3 * h, D), "signal", (0, y0 + 1.5 * h, z)) + slab((.24, .25, .12), "signal", (.17, 2.05, 0))
        for i, m in enumerate(names):
            res += patch(ellipse(0, 0, .10, n=7), lambda q: (np.stack([q[:, 0], y0 + (i + .5) * h + q[:, 1], 0 * q[:, 0] + z + D / 2 + .004], 1), np.tile([0, 0, 1.], (len(q), 1))), m)
        return res, {"socket_red": (0, y0 + 2.5 * h, z + D / 2), "socket_green": (0, y0 + .5 * h, z + D / 2)}
    res += turn([(.105, 0), (.105, .012, .003), (.066, .02), (.066, .10, .005), (.0605, .11)], "green", 18) + door(.060, .55, .078, .26, "green", face=.5) + [c for y in (y0 + .12, y0 + .76) for c in cube((.05, .035, .12), "signal", .004, t=(0, y, .06)) + turn([(.051, y - .02), (.057, y - .02), (.057, y + .02), (.051, y + .02)], "signal", 14)]
    for i, m in enumerate(names):
        c = np.array([0, y0 + (i + .5) * h, z]); res += cube((W, h - .006, D), "signal", .022, t=c) + slab((W - .03, .010, D - .03), "black", c + (0, h / 2, 0), skip=("-y", "+y"))
        f = z + D / 2; res += turn([(.118, -.002), (.118, .012, .003), (.104, .014), (.102, .002)], "signal", 18, axis="z", c=(0, c[1], f))
        a = np.linspace(-.16, math.pi + .16, 13); hood = lambda r, k: np.array([[(r * math.cos(q), c[1] + r * math.sin(q), f + (.012 if j == 0 else .035 + .165 * max(0, math.sin(q)) ** .6)) for q in a] for j in (0, 1)]); H = skin(hood(.112, 0), "signal"); s = np.sign(((H.P - (0, c[1], f)) * H.N * [1, 1, 0]).sum()); res += [Chunk(H.P, H.N * s, H.F, H.UV, "signal")]; H = skin(hood(.109, 0), "black"); s = np.sign(((H.P - (0, c[1], f)) * H.N * [1, 1, 0]).sum()); res += [Chunk(H.P, -H.N * s, H.F, H.UV, "black")]
        t = np.linspace(0, math.pi / 2, 5)[::-1]; dome = turn_smooth(np.stack([.101 * np.sin(t[::-1]), .022 * np.cos(t[::-1])], 1)[::-1], m, 18); res += xf(dome, rot("x", 90), (0, c[1], f + .002))
    p = np.array([.175, 2.06, .0]); res += cube((.225, .25, .115), "signal", .014, t=p) + slab((.08, .04, .04), "signal", (.075, 2.06, 0)) + cube((.17, .19, .012), "black", .004, t=p + (0, 0, .058)) + bar([(.09, 1.98, .02), (.07, 1.90, .03), (.055, 1.80, .03)], .009, "black", n=6)
    res += cube((.085, .135, .062), "box_yellow", .010, t=(0, 1.10, .086)) + turn([(.024, 0), (.024, .006, .002), (0, .010)], "black", 12, axis="z", c=(0, 1.085, .117))
    return res, {"socket_red": (0, y0 + 2.5 * h, z + D / 2 + .02), "socket_amber": (0, y0 + 1.5 * h, z + D / 2 + .02), "socket_green": (0, y0 + .5 * h, z + D / 2 + .02)}
