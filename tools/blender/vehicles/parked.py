"""Scooters that only ever stand by the kerb: the sheet steel one of sixty years ago, and the big one with a windscreen
and a box that everybody rides to work on. Nobody gets on them, so they are one body and a stand that is down.

blender -b -P parked.py -- <old|maxi> [--lod 1] [--save out.blend] [--look out.png]

Drawn from the general proportions of their kind. No maker's shape is copied and nothing is written on them.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kernel as K
from kernel import *
import wheels

A = np.array
both = mirrored


def wheel(R, W, r, z, spokes=0, mat="rim_silver"):
    res = wheels.tyre(R, W, r, 30 if LEVEL[0] < 2 else 20)
    if spokes: res += wheels.rim(r, W, mat, spokes=spokes, spread=13)
    else:                                                    # pressed steel: a dish, a hub, five nuts
        w = W * .36
        for s in (1, -1):
            d = lathe([(r + .002, w), (r - .008, w + .003, .003), (r - .022, w * .5, .008), (r * .55, w * .62, .02), (r * .42, w * .95, .006), (.022, w * .95), (.018, w * 1.35, .004), (0, w * 1.35)], mat, n=26 if LEVEL[0] < 2 else 14); res += d if s > 0 else [c.mirror() for c in d]
        res += lathe([(r + .002, -w), (r - .02, -w * .5), (r - .02, w * .5), (r + .002, w)], mat, n=20)
    return xf(res, t=(0, R, z))


def skin(rows, out, mat, mirror=(True, True), a=8, hmax=.10):
    return both([grid(loft(rows, out=out, sym=mirror), mat, a=a, hmax=hmax)])


def fender(R, z, a0, a1, wide, crown, drop, mat, R0=0, nose=0.0):
    """Sheet bent over a wheel: `crown` above the tyre in the middle, reaching `drop` towards the hub at the sides."""
    def f(u, v):
        u, v = np.broadcast_arrays(u, v); a = np.radians(a0 + (a1 - a0) * u); t = v * math.pi - math.pi / 2; end = 1 - np.clip(np.abs(u - .5) * 2, 0, 1) ** 5
        q = np.sin(t); w = wide * (.62 + .38 * end); r = R + crown * np.cos(t) ** .6 * (.55 + .45 * end) - drop * np.abs(q) ** 3 + nose * np.exp(-((u - .28) / .2) ** 2) * np.cos(t)
        return np.stack([w * np.sign(q) * np.abs(q) ** .75, R0 + r * np.sin(a), z + r * np.cos(a)], -1)
    S = Surf(f, lambda p: A([p[0], p[1] - R0, p[2] - z])); S.seam = False
    return [grid(S, mat, a=4 if LEVEL[0] < 2 else 9, hmax=.045 if LEVEL[0] < 2 else .09)]       # its edge against the road is the line one sees first


def mirror_(x, y, z, stalk, big=.058):
    far = LEVEL[0] > 1; N = 12 if far else 20                     # from afar a stalk as thin as the real one is the first thing to be simplified away, and the mirror floats
    o = tube([stalk, (stalk[0] + (x - stalk[0]) * .55, y - .05, stalk[2] + .01), (x, y - .01, z + .012)], .0095 if far else .0052, "chrome", n=4 if far else 6)
    R = aim(A([.05, .05, -1])); return o + xf(lathe([(0, .030), (big * .8, .022, .012), (big, .004, .004), (big - .004, 0)], "plastic_black", axis="z", n=N)[::1], R @ np.diag([1., 1, -1.]), (x, y, z)) + xf(lathe([(big - .004, 0), (0, .0)], "mirror", axis="z", n=N), R, (x, y, z))


def grips(x, y, z, r=.0155, lever=True):
    o = lathe([(r, x - .115), (r + .003, x - .112, .002), (r + .001, x - .09), (r + .002, x - .01, .004), (r - .003, x), (0, x)], "rubber", c=(0, y, z), n=12)
    if lever: o += tube([(x - .13, y - .004, z + .02), (x - .09, y - .002, z + .058), (x + .012, y - .006, z + .062)], .0052, "metal_brushed", n=6)
    return both(o)


def plate(y, z, up):
    """The board behind the number: the game writes on it (world/plates.ts)."""
    return box((.180, .180, .006), "plastic_black", r=.002, R=rot("x", math.degrees(up)), t=(0, y, z + .005))


# ------------------------------------------------------------------ sheet steel
def old():
    o = []; R, zf, zr = .216, .625, -.575
    o += wheel(R, .092, .128, zf, mat="rim_silver") + wheel(R, .092, .128, zr, mat="rim_silver")
    # one back, like a loaf, that comes down in front to become the floor
    rows = []
    for z, top, w, low in ((-.885, .470, .050, .400), (-.860, .570, .100, .330), (-.780, .665, .140, .300), (-.640, .722, .150, .300), (-.460, .748, .152, .290), (-.290, .748, .146, .270), (-.175, .728, .134, .240), (-.115, .640, .120, .215), (-.085, .500, .108, .205), (-.055, .330, .118, .200), (.0, .262, .150, .205)):
        h = top - low; rows.append([(0, top, z), (w * .55, top - .004, z), (w * .93, top - h * .16, z), (w, top - h * .45, z), (w, low + h * .2, z), (w * .97, low, z)])
    o += skin(rows, lambda p: A([p[0], .25 * (p[1] - .45), 0]), "paint", (True, False), hmax=.075)
    # two cheeks: the engine is in one, the spare things of a life in the other
    def cheek(u, v):
        u, v = np.broadcast_arrays(u, v); s = np.sin(math.pi * np.clip(u, 0, 1)) ** .62; lean = .16 * (u - .5); b = v * math.pi
        z = -.880 + .690 * u; yc = .448 + lean * .3; hy = (.172 - .03 * u) * s; c, d = np.cos(b), np.sin(b) ** .8
        return np.stack([.112 + .128 * d * s ** .8 * (1 - .22 * (u - .42) ** 2 * 4), yc + hy * c, z - .02 * c], -1)
    C = Surf(cheek, (1, 0, 0)); C.seam = False; o += both([grid(C, "paint", a=8, hmax=.06)])
    o += both(tube([(.2375, .352, -.76), (.2520, .345, -.56), (.2370, .356, -.36)], .0055, "chrome", n=6))
    # slits for the air of the fan, on the right cheek only
    for i in range(6): o += box((.004, .070, .010), "black_hole", r=.001, R=rot("z", 8), t=(-.2405 + .0016 * abs(i - 2), .465, -.640 + i * .026))
    # the floor turns up and becomes the shield, as wide as two knees, rolled at the edge
    rows = []
    for y, z, w, back in ((.262, -.060, .150, 0), (.236, .000, .172, 0), (.226, .120, .176, 0), (.228, .240, .178, 0), (.262, .325, .182, .004), (.350, .372, .196, .018), (.500, .392, .222, .034), (.650, .384, .232, .044), (.790, .366, .222, .046), (.880, .352, .180, .036), (.925, .345, .110, .018), (.940, .342, .040, .004)):
        rows.append([(0, y, z), (w * .5, y, z - back * .12), (w * .86, y, z - back * .5), (w, y, z - back)])
    front = loft(rows, out=lambda p: A([0, -.4, 1]), sym=(True, False)); o += both([grid(front, "paint", a=8, hmax=.075)])
    e = np.linspace(.10, .93, 22); rim_ = front(np.ones(22), e); o += both(tube([tuple(p) for p in rim_], .0065, "chrome", n=6, smooth=False, ds=.05))
    # inside of it: a dark glove box, and four strips of rubber where the feet go
    o += both(skin_box((.150, .240, .120), (.108, .560, .322), "paint", .035)) + both(box((.055, .010, .004), "chrome", r=.001, t=(.108, .600, .260)))
    for x in (.055, .098, .141): o += both(tube([(x, .2385, .015), (x, .2320, .120), (x, .2335, .235), (x + .002, .262, .315)], .0062, "rubber", n=5, ry=.8))
    # the casting that hides the steering tube
    def nose(u, v):
        u, v = np.broadcast_arrays(u, v); y = .400 + .520 * u; s = np.sin(math.pi * (u * .86 + .09)) ** .5; b = v * math.pi; w = .040 + .012 * (1 - u)
        return np.stack([w * np.cos(b) * s, y, np.interp(y, [.35, .5, .65, .79, .92], [.366, .386, .378, .360, .340]) + .046 * np.sin(b) * s], -1)
    N = Surf(nose, (0, 0, 1)); N.seam = False; o += [grid(N, "paint", a=10, hmax=.08)]
    for i in range(3): o += box((.052 - i * .003, .007, .006), "black_hole", r=.001, t=(0, .775 - i * .021, .4085 + i * .002))
    o += fender(R, zf, 28, 172, .080, .034, .060, "paint", R0=R, nose=.010)
    # one arm, on one side only: that is how the wheel comes off in the rain
    o += tube([(0, .420, .470), (.010, .330, .520), (.066, .270, .560), (.068, .216, .615)], .020, "metal_cast", n=8) + lathe([(.034, .040), (.034, .078, .006), (.014, .086), (0, .086)], "metal_cast", c=(0, R, zf), n=16) + tube([(.078, .250, .575), (.074, .395, .515)], .016, "metal_dark", n=8, smooth=False)
    # headset: a pebble with a round eye, the speed on top
    def pebble(u, v):
        u, v = np.broadcast_arrays(u, v); a, b = u * 2 * math.pi, v * math.pi; r = np.sin(b) ** .8
        return np.stack([.082 * r * np.cos(a), .985 + .062 * r * np.sin(a), .350 - .125 * np.cos(b) + .012 * r * np.sin(a)], -1)
    P = Surf(pebble, lambda p: p - A([0, .985, .35]), wrap=True); P.seam = False; o += [grid(P, "paint", a=10, hmax=.06)]
    for s in (1, -1): o += tube([(s * .05, .985, .340), (s * .15, .990, .325), (s * .245, .988, .268)], lambda t: .031 - .013 * t, "paint", n=10, caps=False)
    R_ = rot("x", 6)
    o += xf(lathe([(.074, -.045), (.076, .0, .004), (.0765, .010, .003), (.069, .013, .003), (.068, .006)], "chrome", axis="z", n=26) + lathe([(.069, .007), (.055, .017, .02), (.030, .024, .02), (0, .026)], "lamp_white", axis="z", n=26), R_, (0, .985, .452))
    o += xf(lathe([(.040, 0), (.040, .008, .003), (.034, .010), (.034, .007)], "chrome", axis="z", n=20) + lathe([(.034, .007), (0, .008)], "glass_dark", axis="z", n=20), aim(A([0, 1, -.55])), (0, 1.036, .315))
    o += xf(grips(.345, 0, 0), None, (0, .982, .245)) + mirror_(.235, 1.190, .235, (.205, .995, .275)) + mirror_(-.235, 1.190, .235, (-.205, .995, .275))
    # a bench for two, stitched, with its strap
    rows = []
    for z, top, w, low in ((-.808, .800, .090, .752), (-.785, .826, .122, .746), (-.700, .838, .134, .744), (-.500, .838, .136, .744), (-.330, .826, .130, .744), (-.200, .818, .108, .740), (-.145, .800, .078, .740), (-.128, .768, .060, .738)):
        rows.append([(0, top, z), (w * .55, top + .002, z), (w * .92, top - .012, z), (w, top - .034, z), (w * .97, low, z)])
    o += skin(rows, lambda p: A([p[0], p[1] - .78, .2 * (p[2] + .46)]), "seat", (True, False), hmax=.07)
    o += both(tube([(.098, .748, -.79), (.136, .748, -.700), (.138, .748, -.500), (.132, .748, -.330), (.110, .746, -.200), (.060, .744, -.140)], .0055, "chrome", n=5)) + tube([(-.139, .756, -.47), (-.128, .834, -.47), (0, .842, -.47), (.128, .834, -.47), (.139, .756, -.47)], .013, "seat", n=6, ry=.3)
    # what is under it: engine, silencer, a stand with two feet
    o += box((.200, .165, .250), "metal_cast", r=.04, t=(-.050, .245, -.545)) + tube([(-.100, .200, -.45), (-.135, .165, -.55)], .018, "metal_heat", n=8) + xf(lathe([(0, -.130), (.045, -.125, .015), (.058, -.09, .02), (.058, .09, .02), (.040, .125, .015), (0, .130)], "metal_heat", axis="z", n=16), rot("x", 4), (-.095, .158, -.600)) + tube([(-.125, .140, -.72), (-.135, .120, -.80)], .013, "metal_heat", n=8)
    o += both(tube([(.030, .215, -.195), (.085, .110, -.215), (.130, .014, -.235), (.165, .010, -.236)], .0105, "metal_brushed", n=7)) + tube([(-.085, .110, -.215), (.085, .110, -.215)], .009, "metal_brushed", n=6, smooth=False)
    # tail: a small lamp with a chromed eyebrow
    o += xf(lathe([(.036, 0), (.036, .016, .004), (.030, .026, .008), (0, .030)], "lens_red", axis="z", n=16), rot("x", 180 - 14) @ np.diag([1.35, 1, 1]), (0, .612, -.846)) + box((.106, .008, .040), "chrome", r=.003, R=rot("x", -14), t=(0, .652, -.862)) + plate(.480, -.905, .16)
    return o


def skin_box(size, at, mat, r):
    return box(size, mat, r=r, t=at)


# ------------------------------------------------------------------ the big one
def maxi():
    o = []; Rf, Rr, zf, zr = .300, .290, .790, -.720
    o += wheel(Rf, .112, .190, zf, spokes=5, mat="rim_silver") + wheel(Rr, .140, .180, zr, spokes=5, mat="rim_silver")
    o += xf(wheels.disc(.130, .062), None, (0, Rf, zf)) + xf(wheels.disc(.120, -.075), None, (0, Rr, zr))
    # tail: high, sharp, wide at the hips
    rows = []
    for z, top, w, low in ((-1.105, .880, .050, .835), (-1.080, .892, .100, .775), (-.980, .892, .155, .700), (-.800, .855, .190, .600), (-.580, .770, .205, .470), (-.360, .715, .208, .350), (-.180, .690, .200, .270), (-.070, .600, .188, .225), (-.020, .440, .180, .215), (.030, .360, .185, .215)):
        h = top - low; rows.append([(0, top, z), (w * .6, top, z), (w * .92, top - h * .12, z), (w, top - h * .36, z, .02), (w * .93, low + h * .28, z), (w * .84, low, z)])
    B = loft(rows, out=lambda p: A([p[0], .2 * (p[1] - .5), 0]), sym=(True, False)); o += both([grid(B, "paint", a=8, hmax=.08)])
    # a dark waist, and lamps cut into the corner
    U, V = lambda a, b, n: np.linspace(a, b, n), None
    band = B.displaced(lambda P, u, v: np.full(P.shape[:-1], .003)); o += both([grid(band, "plastic_black", U(.72, .995, 5), U(.16, .93, 14))]) + both([grid(band, "lens_red", U(.30, .62, 6), U(.035, .115, 4))]) + both([grid(band, "lens_orange", U(.44, .60, 4), U(.118, .150, 2))])
    # floor and tunnel
    rows = [[(0, y, z), (.075, y, z), (.105, y - .02, z, .02), (.120, .268, z, .02), (.200, .262, z), (.214, .225, z)] for z, y in ((-.05, .430), (.10, .400), (.25, .420), (.40, .520))]
    o += skin(rows, lambda p: A([p[0] * .4, 1, 0]), "plastic_black", (True, False)) + both([grid(loft([[(.214, .245, z), (.222, .215, z), (.205, .160, z), (.120, .125, z)] for z in (-.12, .1, .3, .46)], out=(1, -.3, 0)), "paint", a=12, hmax=.2)])
    # face
    rows = []
    for y, zc, w, zs in ((1.100, .420, .100, .345), (1.050, .520, .160, .360), (.980, .610, .200, .385), (.900, .690, .222, .400), (.800, .755, .234, .400), (.700, .780, .236, .385), (.610, .745, .230, .365), (.500, .640, .222, .345), (.380, .560, .216, .335), (.240, .500, .200, .330)):
        d = zc - zs; rows.append([(0, y, zc), (w * .38, y, zc - d * .10), (w * .74, y, zc - d * .38), (w * .96, y, zc - d * .72, .015), (w, y, zs)])
    F = loft(rows, out=(.3, 0, 1), sym=(True, False)); o += both([grid(F, "paint", a=8, hmax=.08)])
    g = F.displaced(lambda P, u, v: np.full(P.shape[:-1], .0035)); h = F.displaced(lambda P, u, v: np.full(P.shape[:-1], .0060))
    slant = lambda S, mat, u0, u1, v0, v1, k: both([slanted(S, mat, u0, u1, v0, v1, k)])
    o += slant(g, "plastic_gloss", .22, .80, .33, .52, -.10) + slant(h, "lamp_white", .28, .70, .36, .47, -.10) + slant(h, "lens_orange", .72, .79, .335, .43, -.05) + both([grid(g, "plastic_black", U(0, .34, 4), U(.52, .62, 3))]) + both([grid(g, "plastic_black", U(0, .97, 8), U(.70, .99, 6))])
    # behind it: a black wall with two pockets
    o += skin([[(0, y, z), (w * .6, y, z + .01), (w, y, z + .035)] for y, z, w in ((.500, .395, .205), (.700, .345, .222), (.900, .320, .212), (1.020, .330, .170), (1.090, .372, .100))], (0, 0, -1), "plastic_black", (True, False)) + both(box((.125, .120, .02), "plastic_grey", r=.008, R=rot("x", 8), t=(.120, .800, .330)))
    # windscreen, tall enough for a coat and a tie
    rows = [[(0, y, z), (w * .5, y, z - w * .10), (w * .86, y, z - w * .38), (w, y, z - w * .72)] for y, z, w in ((1.020, .575, .165), (1.120, .505, .205), (1.260, .420, .222), (1.390, .345, .210), (1.465, .305, .165), (1.492, .292, .085))]
    W = loft(rows, out=(0, .3, 1), sym=(True, False)); o += both([grid(W, "glass_side" if LEVEL[0] < 2 else "screen_far", a=9, hmax=.09)]); o += both(tube([(.150, 1.02, .465), (.150, 1.150, .420), (.120, 1.215, .425)], .006, "metal_dark", n=6))
    # bars in their cover
    for s in (1, -1): o += tube([(0, 1.085, .235), (s * .12, 1.090, .235), (s * .24, 1.080, .185)], lambda t: .036 - .014 * t, "plastic_black", n=9, caps=False)
    o += box((.190, .060, .085), "plastic_black", r=.022, R=rot("x", -30), t=(0, 1.095, .270)) + box((.130, .005, .055), "glass_dark", r=.002, R=rot("x", -38), t=(0, 1.128, .250)) + xf(grips(.375, 0, 0, .017), None, (0, 1.068, .150)) + mirror_(.330, 1.265, .205, (.215, 1.090, .205), .066) + mirror_(-.330, 1.265, .205, (-.215, 1.090, .205), .066)
    o += fender(Rf, zf, 18, 165, .078, .026, .055, "paint", R0=Rf)
    o += both(tube([(.082, .300, .790), (.082, .420, .725), (.074, .640, .610)], .024, "metal_dark", n=8, smooth=False)) + xf(wheels.caliper("metal_dark", .06, .04, .045), rot("x", 60), (.068, Rf + .02, zf - .115))
    # a saddle in two steps
    rows = []
    for z, top, w, low in ((-1.000, .925, .090, .880), (-.960, .955, .130, .870), (-.820, .960, .150, .845), (-.640, .945, .158, .800), (-.585, .900, .162, .770), (-.540, .838, .166, .752), (-.420, .806, .168, .730), (-.250, .802, .150, .705), (-.130, .798, .105, .690), (-.075, .770, .060, .680)):
        rows.append([(0, top, z), (w * .6, top + .002, z), (w * .93, top - .014, z), (w, top - .040, z), (w * .95, low, z)])
    o += skin(rows, lambda p: A([p[0], p[1] - .82, 0]), "seat", (True, False), hmax=.07)
    # the box: helmet, waterproofs, shopping
    c = (0, 1.115, -1.115)
    rows = [[(0, c[1] + .165 * s ** .5, z), (.13 * s ** .5, c[1] + .162 * s ** .5, z), (.205 * s ** .5, c[1] + .125 * s, z, .03), (.222 * s ** .5, c[1] - .02, z), (.200 * s ** .5, c[1] - .115 * s, z, .03), (.10 * s, c[1] - .130 * s ** .5, z), (0, c[1] - .130 * s ** .5, z)] for z, s in ((c[2] - .208, .30), (c[2] - .195, .74), (c[2] - .130, .96), (c[2], 1), (c[2] + .130, .98), (c[2] + .185, .78), (c[2] + .198, .34))]
    X = loft(rows, out=lambda p: p - A(c)); X = loft(rows, out=lambda p: p - A(c), sym=(True, True)); o += both([grid(X, "plastic_black", a=9, hmax=.085)])
    xs = X.displaced(lambda P, u, v: np.full(P.shape[:-1], .003)); o += both([grid(xs, "lens_red", U(.02, .60, 6), U(.045, .075, 2))]) if False else both(box((.150, .034, .008), "lens_red", r=.003, t=(.100, 1.085, -1.326))) + both(tube([(.222, 1.090, -1.24), (.2265, 1.090, -1.115), (.222, 1.090, -.99)], .004, "plastic_grey", n=5))
    for s in (1, -1): o += tube([(s * .07, .885, -.93), (s * .085, .945, -1.02), (s * .085, .975, -1.12), (s * .07, .975, -1.25)], .012, "metal_dark", n=7)
    # engine, belt cover on the left, a silencer as big as a thigh on the right
    o += box((.105, .150, .460), "metal_cast", r=.045, R=rot("x", 4), t=(.130, .310, -.560)) + box((.240, .180, .260), "metal_dark", r=.03, t=(0, .330, -.330)) + xf(lathe([(0, -.225), (.050, -.222, .012), (.068, -.17, .02), (.074, .06, .03), (.055, .20, .02), (0, .215)], "metal_dark", axis="z", n=18), rot("x", 12), (-.170, .385, -.850)) + box((.012, .100, .260), "metal_brushed", r=.005, R=rot("x", 12), t=(-.243, .400, -.850)) + tube([(-.10, .22, -.35), (-.150, .260, -.52), (-.170, .335, -.66)], .021, "metal_heat", n=8)
    o += both(tube([(.145, .355, -.720), (.158, .640, -.640)], .021, "metal_dark", n=9, smooth=False)) + tube([(0, .74, -1.05), (0, .62, -1.10), (0, .48, -1.11)], .030, "plastic_black", n=6, ry=.5) + plate(.560, -1.140, .26)
    o += tube([(.120, .200, -.080), (.165, .110, -.060), (.200, .010, -.040)], .012, "metal_dark", n=7) + box((.045, .008, .040), "metal_dark", r=.003, t=(.205, .008, -.038))
    return o


def helmet():
    """An open one, from when the scooter was new, hung on the left mirror by whoever will be back in a minute."""
    R = rot("z", -14) @ rot("x", 16); at = (.243, 1.158, .228); o = lathe([(.112, -.105), (.128, -.075, .02), (.139, -.010, .05), (.128, .070, .05), (.078, .126, .04), (0, .142)], "helmet_old", axis="y", n=26) + lathe([(.106, -.104), (.120, -.050, .02), (.118, .040, .05), (.060, .108, .03), (0, .118)], "cloth", axis="y", n=20)
    o += tube([(.110 * math.cos(t), -.106, .110 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 33)], .0065, "rubber", n=6, caps=False, smooth=False) + tube([(.075, -.10, .06), (.050, -.215, .075), (.012, -.245, .060), (-.030, -.21, .03), (-.075, -.10, -.02)], .006, "cloth", n=5, ry=.35)
    a = np.linspace(-.95, .95, 9); P = np.stack([np.stack([r * np.sin(a), np.full(9, y) - .010 * (a / .95) ** 2, r * np.cos(a)], 1) for r, y in ((.136, .012), (.168, .000), (.192, -.018))], 1); N = np.tile([0, 1., .2], (9, 3, 1)); o.append(quads(P, N, "plastic_black"))
    return xf(o, R, at)


def slanted(S, mat, u0, u1, v0, v1, k):
    """A patch of a surface whose far end climbs: a lamp that frowns."""
    u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 5), indexing="ij"); a = u0 + (u1 - u0) * u; b = v0 + (v1 - v0) * (.5 + (v - .5) * np.sin(np.clip(u * 2.6 + .35, 0, math.pi / 2)) * (1 - .35 * u)) + k * u ** 1.4
    P, N, *_ = S.frame(a, b); return quads(P, N, mat)


SPECS = {"old": old, "maxi": maxi}
LODQ = {0: .30, 1: .10, 2: .020}


def assemble(name, lod):
    import bpy
    import materials
    LEVEL[0], Q[0] = max(1, lod), LODQ[lod]; by = {"body": SPECS[name]()}; by.update({"helmet": helmet()} if name == "old" else {}); full = K.tris(by["body"]); floor = min(c.P[:, 1].min() for c in by["body"]); assert -.02 < floor < .02, f"stands {floor:.3f} m off the road"
    materials.orient(by); by = {n: materials.slim(ch, max(1, lod)) for n, ch in by.items()}
    # each part on its own: most of these have no helmet, and what it hides has to be there when it is gone
    by = {n: materials.cull({n: ch}, need=.08 if lod < 2 else .15)[n] for n, ch in by.items()}; root = bpy.data.objects.new("root", None); bpy.context.scene.collection.objects.link(root)
    for n, ch in by.items(): x = bpy.data.objects.new(n, K.to_mesh(n, ch)); bpy.context.scene.collection.objects.link(x); x.parent = root
    materials.variant(name); bpy.context.scene["vehicle"] = name; P = np.concatenate([c.P for c in by["body"]]); print("TRIS", name, "lod", lod, full, "->", K.tris(by["body"]), "size", np.ptp(P, axis=0).round(2))


if __name__ == "__main__":
    import bpy
    import materials
    a = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module="cycles")
    assemble(a[0], int(opt("--lod", 1))); materials.apply()
    if "--save" in a: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--save")), compress=True)
