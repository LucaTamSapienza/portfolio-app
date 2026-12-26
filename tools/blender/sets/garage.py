"""The garage of a small Roman house: twenty years of things that may still be useful, and a bench cleared for one evening."""
import math, random
import pc, pc_plan as P
from kit import *
W, D, H, T = 4.2, 5.2, 2.6, .2      # inside: x from -2.1 to 2.1, z from the wall (.2) to 5.4
BACK = T + D; TOP = .86; OPEN_W, OPEN_H = 2.5, 2.4

def lime(name, **k):
    """Plaster given by hand in layers: white over an older green, bare where the damp climbs, dirty where shoulders pass."""
    def more(s, c, r):
        w = s.n("ShaderNodeNewGeometry").outputs["Position"]; sep = s.n("ShaderNodeSeparateXYZ"); s.L.new(w, sep.inputs[0]); y = sep.outputs["Z"]; big, mid, fine = s.noise(.9, 5, .6, w), s.noise(3.2, 9, .68, w), s.noise(30, 6, .7, w)
        paint = s.mix(s.ramp(big, .38, .62), lin("#b9b2a0"), lin("#a39c88")); paint = s.mix(.35, paint, c, "SOFT_LIGHT"); low = s.ramp(y, 1.45, .0)       # the lower part gave up first
        gone = s.ramp(s.math("ADD", s.math("ADD", mid, s.math("MULTIPLY", low, .21)), s.math("MULTIPLY", s.math("SUBTRACT", big, .5), .3)), .635, .655); edge = s.ramp(s.math("ADD", s.math("ADD", mid, s.math("MULTIPLY", low, .21)), s.math("MULTIPLY", s.math("SUBTRACT", big, .5), .3)), .60, .637); green = lin("#7f8f7c")
        under = s.mix(s.ramp(s.noise(6, 7, .7, w), .46, .54), c, green); out = s.mix(gone, paint, under); rim = s.math("SUBTRACT", edge, gone, True); out = s.mix(s.math("MULTIPLY", rim, .5), out, lin("#d6d0c0")); damp = s.math("MULTIPLY", s.ramp(y, .55, .02), s.ramp(s.math("ADD", big, s.math("MULTIPLY", fine, .3)), .5, .8)); out = s.mix(s.math("MULTIPLY", damp, .62), out, lin("#4d463b")); hand = s.math("MULTIPLY", s.ramp(s.noise(1.7, 6, .7, w), .52, .74), .32); out = s.mix(hand, out, lin("#6b5f4c"))
        h = s.math("ADD", s.math("MULTIPLY", gone, -1.0), s.math("MULTIPLY", s.noise(55, 6, .7, w), .22)); s.bump(h, .004); return out, s.math("ADD", s.math("MULTIPLY", r, .3), .58, True)
    return surface(name, "grey_plaster_02", 2.0, world=True, extra=more, **k)
def slab(name):
    def more(s, c, r):
        w = s.n("ShaderNodeNewGeometry").outputs["Position"]; big, mid = s.noise(.7, 6, .6, w), s.noise(2.6, 8, .65, w)
        def stain(x, z, rad, seed): d = s.n("ShaderNodeVectorMath", operation="DISTANCE"); s.L.new(w, d.inputs[0]); d.inputs[1].default_value = (x, -z, 0); return s.ramp(s.math("ADD", s.math("DIVIDE", d.outputs["Value"], rad), s.math("MULTIPLY", s.math("SUBTRACT", s.noise(4 + seed, 6, .6, w), .5), 1.7)), 1.12, .22)
        oil = 0.0
        for i, (x, z, q) in enumerate(((.30, 1.75, .62), (-.45, 2.35, .40), (.75, 2.95, .20), (-1.0, 1.15, .30), (.05, 3.35, .15), (1.05, .8, .34), (-.10, 1.05, .16), (-.75, 3.0, .12))): v = stain(x, z, q, i); oil = v if i == 0 else s.math("MAXIMUM", oil, v)
        c = s.mix(s.math("MULTIPLY", s.ramp(big, .4, .7), .35), c, lin("#5a5348")); halo = s.ramp(oil, .0, .45); c = s.mix(s.math("MULTIPLY", halo, .40), c, lin("#453a2b")); c = s.mix(s.math("MULTIPLY", oil, .72), c, lin("#1f1810"));      # old oil is brown and concrete drinks it: no edge, and no shine that would give back the sky
        return c, s.math("MAXIMUM", s.math("MULTIPLY", r, .95), .66)
    return surface(name, "garage_floor", 2.6, gain=.92, world=True, extra=more, bump=.012, dirt=.8, dust=.14, reach=.16)

def used(s, c, r):
    """The top of a bench keeps a diary: rings of tins, burns, drops of every colour the house has had."""
    w = s.n("ShaderNodeNewGeometry").outputs["Position"]; big, mid = s.noise(1.3, 6, .65, w), s.noise(7, 8, .7, w); c = s.mix(s.math("MULTIPLY", s.ramp(big, .38, .62), .55), c, s.mix(1.0, c, lin("#8a6a48"), "MULTIPLY")); c = s.mix(s.math("MULTIPLY", s.ramp(mid, .60, .70), .5), c, lin("#2a1f17"))
    def spot(x, z, rad, thick): d = s.n("ShaderNodeVectorMath", operation="DISTANCE"); s.L.new(w, d.inputs[0]); d.inputs[1].default_value = (x, -z, TOP); v = d.outputs["Value"]; return s.math("MULTIPLY", s.math("SUBTRACT", s.ramp(v, rad + .003, rad), s.ramp(v, rad - thick, rad - thick - .004), True), s.ramp(s.noise(14, 5, .6, w), .36, .52))
    for x, z, q, t, col, a in ((-.30, 4.93, .062, .005, "#33506b", .75), (.98, 4.93, .085, .005, "#2a1f17", .8), (-.15, 4.67, .040, .004, "#2a1f17", .6), (.70, 4.98, .035, .036, "#1c1611", .55)): c = s.mix(s.math("MULTIPLY", spot(x, z, q, t), a), c, lin(col))
    # the photograph is a metre wide and an eye comes to forty centimetres: fibres as thin as a pencil line, and pores, on top of it
    thin = s.n("ShaderNodeMapping"); thin.inputs["Scale"].default_value = (1, 26, 26); s.L.new(w, thin.inputs["Vector"]); fibre = s.noise(21, 4, .72, thin.outputs[0]); pore = s.ramp(s.noise(46, 3, .6, thin.outputs[0]), .60, .70)
    c = s.mix(s.math("MULTIPLY", s.ramp(fibre, .56, .40), .42), c, s.mix(1.0, c, lin("#6e5136"), "MULTIPLY")); c = s.mix(s.math("MULTIPLY", s.ramp(fibre, .55, .72), .22), c, lin("#c3a67c")); c = s.mix(s.math("MULTIPLY", pore, .5), c, lin("#241912"))
    v = s.n("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 11; s.L.new(w, v.inputs["Vector"]); drop = s.math("MULTIPLY", s.ramp(v.outputs["Distance"], .075, .055), s.ramp(s.noise(2.2, 3, .5, w), .52, .58)); return s.mix(s.math("MULTIPLY", drop, .85), c, lin("#b9b4a4")), r
def shell(m):
    s = Solid("shell"); wall, x = m["wall"], W / 2
    # loose tiles: each gets the sharpness that its own distance from the eye deserves
    def wallpaper(O, U, V_, w, h, mat, step=.52):
        nu, nv = max(1, round(w / step)), max(1, round(h / step)); O, U, V_ = V(O), V(U), V(V_)
        for i in range(nu):
            for j in range(nv): a, b, c, d = w * i / nu, w * (i + 1) / nu, h * j / nv, h * (j + 1) / nv; s.raw([O + U * a + V_ * c, O + U * b + V_ * c, O + U * b + V_ * d, O + U * a + V_ * d], [(0, 1, 2, 3)], mat, False)
    wallpaper((-x, 0, BACK), (1, 0, 0), (0, 0, -1), W, D, m["floor"]); wallpaper((-OPEN_W / 2, 0, T), (1, 0, 0), (0, 0, -1), OPEN_W, T + .02, m["floor"]); wallpaper((-x, H, T), (1, 0, 0), (0, 0, 1), W, D, m["ceil"], .9)
    wallpaper((x, 0, BACK), (-1, 0, 0), (0, 1, 0), W, H, wall); wallpaper((x, 0, T), (0, 0, 1), (0, 1, 0), D, H, wall, .65); wallpaper((-x, 0, BACK), (0, 0, -1), (0, 1, 0), D, H, wall, .65)
    for x0, x1, y0 in ((-x, -OPEN_W / 2, 0), (OPEN_W / 2, x, 0), (-OPEN_W / 2, OPEN_W / 2, OPEN_H)): wallpaper((x0, y0, T), (1, 0, 0), (0, 1, 0), x1 - x0, H - y0, wall, .9)
    s.box((0, H - .09, 2.75), (W, .18, .24), m["ceil"], .012); o = s.make(sharp=20, weld=False); o["atlas"] = "room"; o["shell"] = 1
    f = Solid("frame"); k = m["door_iron"]       # the iron of the door, that stays
    for e in (-1, 1): f.box((e * (OPEN_W / 2 - .02), OPEN_H / 2, .13), (.04, OPEN_H, .05), k, .003); f.box((e * (OPEN_W / 2 - .045), 1.35, .185), (.012, 2.1, .03), k, .002); f.box((e * (OPEN_W / 2 + .06), 1.0 - e * .2, .26), (.09, .62, .09), k, .006); f.tube([(e * (OPEN_W / 2 + .06), 1.3 - e * .2, .26), (e * (OPEN_W / 2 + .06), 2.36, .26)], .003, m["steel"], 5); f.cyl((e * (OPEN_W / 2 + .06), 2.36, .24), .045, .02, k, 18, "x"); f.box((e * (OPEN_W / 2 - .05), 2.375, .72), (.035, .03, 1.1), k, .003)
    f.box((0, OPEN_H - .015, .13), (OPEN_W, .03, .05), k, .003); f.box((0, .006, .1), (OPEN_W, .012, .05), k, .003); f.make(sharp_=.6)["atlas"] = "room"
def door(m):
    """Up and over: the middle climbs in the rails while the top slides in under the ceiling. Origin in its middle, faces the street (-Z)."""
    s = Solid("door"); w, h = OPEN_W - .10, OPEN_H - .06; n = 21; k = m["door_paint"]; pr = []
    for i in range(n): x0 = -w / 2 + w * i / n; u = w / n; pr += [(x0, -.012), (x0 + u * .30, -.012), (x0 + u * .42, 0), (x0 + u * .88, 0)]
    pr.append((w / 2, -.012)); s.raw([(x, y, z) for y in (-h / 2 + .03, h / 2 - .03) for x, z in pr], [(i, i + len(pr), i + 1 + len(pr), i + 1) for i in range(len(pr) - 1)], k, False); s.raw([(x, y, z + .0012) for y in (-h / 2 + .03, h / 2 - .03) for x, z in pr], [(i, i + 1, i + 1 + len(pr), i + len(pr)) for i in range(len(pr) - 1)], k, False)
    for y in (-h / 2 + .02, h / 2 - .02, 0): s.box((0, y, .016), (w, .04, .03), k, .002)
    for x in (-w / 2 + .02, w / 2 - .02, 0): s.box((x, 0, .016), (.04, h, .03), k, .002)
    for e in (-1, 1): s.box((e * w * .25, 0, .02), (.012, h * 1.0, .012), k, .001, rot=(0, 0, e * .44))
    s.lathe([(.0, -.05), (.010, -.05), (.010, -.024), (.024, -.022), (.026, -.012)], m["steel"], 14, (.0, -.12, 0), "z"); s.box((0, -.12, -.052), (.11, .018, .012), m["steel"], .005, seg=2); s.cyl((0, -.20, -.013), .011, .006, m["brass"], 14, "z")
    s.box((0, -h / 2 + .012, -.004), (w, .03, .006), m["rubber"], .001); return s.make((0, OPEN_H - .04 - 1.2 * math.cos(OPENED), .1), (OPENED, 0, 0), sharp_=.6, least=130)       # its outside is met in the street, where no camera of the room is
OPENED = math.radians(86)

def bench(m):
    s = Solid("bench"); z0, z1, L = 4.60, 5.33, 2.36; R = random.Random(2); d = (z1 - z0) / 4; k = m["wood_top"]
    for i in range(4): s.box((R.uniform(-.012, .012), TOP - .024 + R.uniform(-.0012, .0012), z0 + d * (i + .5)), (L + R.uniform(-.02, .02), .048, d - .004 - R.random() * .003), k, .004, seg=2, rot=(0, R.uniform(-.002, .002), 0))
    s.make(sharp_=2.5)["atlas"] = "room"; s = Solid("bench_edge"); s.box((0, TOP - .0238, z0 - .003), (L + .022, .0496, .012), k, .003, seg=2); s.make(sharp_=3.0)["atlas"] = "room"      # the strip nailed along the front: whoever sits down has it a hand from the eyes, and it needs three times the pixels of the planks behind it
    s = Solid("bench_frame")
    for x in (-L / 2 + .10, L / 2 - .10):
        for z in (z0 + .08, z1 - .06): s.box((x, (TOP - .05) / 2, z), (.088, TOP - .05, .088), m["wood_leg"], .005)
        s.box((x, .20, (z0 + z1) / 2), (.045, .09, z1 - z0 - .1), m["wood_leg"], .004)
    s.box((0, TOP - .11, z0 + .055), (L - .12, .12, .032), m["wood_leg"], .004); s.box((0, TOP - .11, z1 - .05), (L - .12, .12, .032), m["wood_leg"], .004)
    for i in range(3): s.box((R.uniform(-.02, .02), .255, z0 + .15 + i * .2), (L - .1, .022, .17), m["wood_top"], .003)
    for x in (-L / 2 + .2, -.4, .5, L / 2 - .2): [s.cyl((x + R.uniform(-.02, .02), TOP + .0004, z0 + d * (i + .5)), .0045, .0016, m["rust"], 8) for i in range(4)]
    s.make(sharp_=1.6)["atlas"] = "room"

def jar(name, prof, m, seg=20): s = Solid(name); s.lathe(prof, m, seg); return s
def passata(m, fill="sauce"):
    """Beer bottles and jars kept all winter to be filled with tomato in August."""
    s = Solid("bottle"); R = .031; s.lathe([(.0, .004), (.022, .0), (R - .002, .002), (R, .006), (R, .150), (R * .95, .165), (R * .70, .186)], m[fill], 18, cap=False); s.lathe([(R * .70, .186), (.0145, .206), (.0128, .222), (.0128, .238)], m["glass_dark"], 18, cap=False); s.lathe([(.0128, .236), (.0162, .237), (.0168, .240), (.0165, .2445), (.0135, .2465), (0, .2468)], m["cap_gold"], 18); return s.make()
def vaso(m, fill, lid):
    s = Solid("jar"); R = .043; s.lathe([(0, .004), (R - .006, 0), (R, .006), (R, .085), (R - .004, .096), (R - .008, .102)], m[fill], 20, cap=False); s.lathe([(R - .004, .100), (R - .003, .102), (R - .003, .113), (R - .005, .1152), (0, .1145)], m[lid], 24); return s.make()
def damigiana(m, dressed=True, seed=0):
    s = Solid("demijohn"); R = .205; g = m["glass_green"]; body = [(0, .012), (.12, .006), (.175, .03), (.203, .11), (.206, .19), (.192, .28), (.155, .355), (.10, .41), (.058, .438), (.040, .465), (.034, .52), (.034, .555), (.043, .558), (.044, .575), (.036, .580), (.0, .578)]; s.lathe(body, g, 28); s.cyl((0, .592, 0), .029, .04, m["cork"], 12, bevel=.004)
    if dressed:      # the basket: staves and hoops of plastic, as every cellar has them
        n = 22
        for i in range(n):
            a = TAU * i / n; f = lambda r: (r * math.cos(a), r * math.sin(a)); s.tube([(f(.17)[0], .004, f(.17)[1]), (f(.196)[0], .04, f(.196)[1]), (f(.212)[0], .13, f(.212)[1]), (f(.217)[0], .245, f(.217)[1]), (f(.218)[0], .33, f(.218)[1])], .0052, m["straw"], 5)
        for j in range(17): y = .012 + j * .0195; r = np.interp(y, [0, .04, .13, .25, .34], [.172, .198, .214, .219, .220]); s.tube([((r + .0028 * (-1) ** (i + j)) * math.cos(TAU * i / (n * 1)), y + .0015 * math.sin(i * 2.3 + j), (r + .0028 * (-1) ** (i + j)) * math.sin(TAU * i / (n * 1))) for i in range(n)], .0060, m["straw"], 4, closed=True)
        for e in (0, math.pi): s.tube([(.222 * math.cos(e + t), .325 + .06 * math.cos(t / .30 * math.pi / 2), .222 * math.sin(e + t)) for t in np.linspace(-.30, .30, 9)], .009, m["straw"], 6)
    return s.make()
def tin(m, body, r=.085, h=.19, open_=False, run="white_paint"):
    s = Solid("tin"); s.lathe([(0, .004), (r - .004, .004), (r - .001, .0), (r + .0012, .002), (r, .006), (r, h * .33), (r + .001, h * .335), (r, h * .34), (r, h - .006), (r + .0014, h - .002), (r - .001, h), (r - .006, h - .003)] + ([(r - .008, h * .55), (0, h * .55)] if open_ else [(r - .010, h - .007), (r - .018, h - .004), (r - .020, h - .009), (0, h - .009)]), m[body], 28); R = random.Random(hash(body) % 97)
    for i in range(5): a = R.uniform(0, TAU); l = R.uniform(.02, .11); s.sheet(lambda u, v, a=a, l=l: ((r + .0010 * math.sin(u * math.pi)) * math.cos(a + (u - .5) * (.13 if v < .85 else .09)), h - .003 - l * v, (r + .0012 * math.sin(u * math.pi)) * math.sin(a + (u - .5) * .13)), 4, 4, m[run], uv=False)
    s.tube([(r * 1.01 * math.cos(t), h - .02 - .10 * math.sin(t), r * 1.01 + .004) for t in np.linspace(0, math.pi, 14)], .0014, m["steel"], 5); return s.make()
def carton(m, w, h, d, open_=(1.9, 2.2, 1.6, 2.4), mat="card_box", tape=True, seed=0, inside=True):
    """Corrugated board: flaps that stayed where the hand left them."""
    s = Solid("carton"); t = .004; R = random.Random(seed); k = m[mat]; bx, bz = w / 2, d / 2
    for sg, ax in ((1, "x"), (-1, "x"), (1, "z"), (-1, "z")):
        if ax == "x": s.box((sg * bx, h / 2, 0), (t, h, d), k)
        else: s.box((0, h / 2, sg * bz), (w, h, t), k)
    s.box((0, t / 2, 0), (w, t, d), k)
    if open_ is None: s.box((0, h, 0), (w + .001, t, d + .001), k, .0012); tape and s.box((0, h + .0024, 0), (w + .003, .0006, .05), m["tape"]); tape and [s.box((e * (bx + .0024), h - .03, 0), (.0006, .06, .05), m["tape"]) for e in (-1, 1)]
    else:
        l = d / 2
        for sg, a, ax in ((1, open_[0], "z"), (-1, open_[1], "z"), (1, open_[2], "x"), (-1, open_[3], "x")):
            q = l if ax == "z" else min(l, w / 2); n = 4; bow = R.uniform(.03, .12)
            def fn(u, v, sg=sg, a=a, ax=ax, q=q, bow=bow): e = q * v; b = a + bow * v; o, y = math.sin(b) * e, math.cos(b) * e; return ((u - .5) * (w - .004), h + y, sg * (bz + o)) if ax == "z" else (sg * (bx + o), h + y, (u - .5) * (d - .004))
            s.sheet(fn, 1, n, k, uv=False); s.sheet(lambda u, v, f=fn, up=.003 if (ax == "z") == (sg > 0) else -.003: tuple(np.array(f(1 - u, v)) + (0, up, 0)), 1, n, k, uv=False)
    return s.make()

def tools_board(m):
    x0, y0, w, h = .28, 1.12, 1.66, .84; z = BACK - .022; s = Solid("tool_board"); s.box((x0, y0 + h / 2, z + .008), (w, h, .016), m["ply"], .001)
    R = random.Random(9)
    for i in range(16): s.cyl((x0 - w / 2 + .05 + i * w / 16 * 1.0, y0 + h - .07 - .24 * (i % 3 == 1), z - .012), .0016, .03, m["steel"], 6, "z")
    s.box((x0 - .36, y0 + .045, z - .030), (.50, .018, .06), m["wood_leg"], .002); s.box((x0 - .36, y0 + .07, z - .058), (.50, .05, .006), m["wood_leg"], .001); s.make()["atlas"] = "room"; w_ = z - .010
    def h_(name, x, y, rot, tris, pick=None, scale=1, off=.0, base="centre", **k): return put(model(name, pick, tris, base=base, age=(.45, .3), **k), (x, y, w_ - off), rot, scale, atlas="room")
    q = math.pi / 2
    h_("handsaw_wood", x0 + .42, y0 + .60, (q * 0, q, .10), 900, off=.014); h_("rusted_hacksaw", x0 + .40, y0 + .34, (0, math.pi, -.05), 1300, off=.014); h_("cross_pein_hammer", x0 + .115, y0 + .44, (0, 0, .04), 800, off=.012); h_("wooden_hammer_01", x0 - .015, y0 + .47, (0, math.pi, -.05), 900, off=.012); h_("adjustable_wrench", x0 - .15, y0 + .47, (0, 0, .03), 900, off=.012); h_("pipe_wrench", x0 - .28, y0 + .46, (0, math.pi, .03), 1500, off=.016)
    h_("pliers", x0 - .42, y0 + .42, (0, 0, math.pi + .08), 1100, off=.010); h_("tongue_groove_pliers", x0 - .53, y0 + .43, (q, 0, math.pi), 900, off=.010); h_("combination_wrench", x0 - .64, y0 + .44, (q, 0, .05), 700, off=.010); h_("combination_wrench", x0 - .71, y0 + .47, (q, 0, -.04), 700, scale=.8, off=.010); h_("trowel_01", x0 + .74, y0 + .42, (q, 0, .06), 900, off=.03)
    for i, (n, p) in enumerate((("flathead_screwdriver", None), ("screwdriver", None), ("flathead_screwdriver", None), ("screwdriver", None))): put(model(n, p, 500, base="centre", age=(.4, .3)), (x0 - .55 + i * .085, y0 + .10, z - .032), (math.pi, i * 1.3, .06 * (-1) ** i), .9, atlas="room")
    h_("vintage_hand_drill", x0 + .22, y0 + .34, (0, .5, .03), 1800, off=.05); h_("measuring_tape_01", x0 - .20, y0 + .11, (0, .5, 0), 700, off=.025); s = Solid("coil"); [s.tube([((.10 + .004 * k) * math.cos(t) + x0 + .56, y0 + .19 + (.12 + .003 * k) * math.sin(t), w_ - .012 - .007 * (k % 3)) for t in np.linspace(0, TAU, 28, endpoint=False)], .0036, m["cable_orange"], 5, closed=True) for k in range(5)]; s.make()["atlas"] = "room"

def left_side(m):
    """The shelves (+x): August in bottles, paint of rooms that changed colour, wine from an uncle."""
    R = random.Random(12); x = 1.86; rack = model("worn_metal_rack", None, 1500, age=(.5, .4)); b = passata(m); b2 = passata(m, "sauce2"); j = [vaso(m, *q) for q in (("peach", "lid_gold"), ("olive", "lid_green"), ("sauce", "lid_gold"), ("pickle", "lid_white"))]; tins = [tin(m, *q) for q in (("tin_white", .085, .19), ("tin_blue", .085, .19), ("tin_green", .062, .13), ("tin_grey", .11, .24))]
    for o in [b, b2, *j, *tins]: o.hide_render = True; o["proto"] = 1
    def again(o, at, rot=0, scale=1): return put(o.data, at, (0, rot, 0), scale, name=o.name + "_", atlas="room")
    for zc, k in ((3.62, 0), (2.66, 1)):
        put(rack, (x, 0, zc), (0, math.pi / 2, 0), (1, 1, .72), atlas="room"); ys = [y + .003 for y in levels(rack)]
        for sh, y in enumerate(ys):
            for row in range(3):
                for i in range(11):
                    px, pz = x - .145 + row * .083 + R.uniform(-.006, .006), zc - .385 + i * .077 + R.uniform(-.006, .006)
                    if (k, sh) in ((0, 1), (0, 2), (1, 2)) and R.random() < (.93 if row else .8): again(b if R.random() < .7 else b2, (px, y, pz), R.uniform(0, 6))
            if (k, sh) == (0, 3): [again(j[R.randrange(4)], (x - .13 + (i % 2) * .11 + R.uniform(-.01, .01), y, zc - .38 + i * .058), R.uniform(0, 6)) for i in range(13)]
            if (k, sh) == (1, 1): [again(tins[q], (x + dx, y, zc + dz), a) for q, dx, dz, a in ((0, -.09, -.33, 1), (1, -.07, -.12, 2.4), (0, -.10, .10, 4), (2, -.12, .27, 0), (3, .02, .33, 5), (0, .11, -.25, 3))]; again(tins[1], (x - .02, y + .191, zc - .12), 5); again(tins[2], (x - .10, y + .191, zc + .10), 2)
            if (k, sh) == (1, 3): put(model("cardboard_box_01", None, 1200, age=(.4, .5)), (x - .02, y, zc - .18), (0, .1, 0), .85, atlas="room"); put(model("wicker_basket_01", None, 2000, age=(.4, .5)), (x - .02, y, zc + .22), (0, 1.5, 0), .95, atlas="room")
            if (k, sh) == (0, 0): put(model("plastic_crate_02", None, 1500, age=(.5, .4)), (x - .01, y, zc + .16), (0, 1.57, 0), .8, atlas="room"); put(model("metal_jerrycan", None, 1500, age=(.4, .4)), (x - .02, y, zc - .26), (0, 1.4, 0), .82, atlas="room")
            if (k, sh) == (1, 0): put(model("oil_tin", None, 900, age=(.4, .4)), (x - .07, y, zc - .30), (0, 1.2, 0), atlas="room"); put(model("can_rusted", None, 1100, age=(.3, .3)), (x - .06, y, zc - .10), (0, 2, 0), atlas="room"); put(model("small_oil_can_01", None, 1400, age=(.3, .3)), (x - .05, y, zc + .12), (0, .7, 0), atlas="room"); put(model("cleaner_tin_01", None, 900, age=(.3, .3), recolour=dict(tint="#c98a5a", Saturation=.6)), (x - .10, y, zc + .33), (0, 4.2, 0), atlas="room")
    d = damigiana(m); d.matrix_world = pose((1.60, 0, 1.92), (0, .4, 0)); d["atlas"] = "room"; put(d.data, (1.80, 0, 1.48), (0, 1.9, 0), .86, name="demijohn", atlas="room"); e = damigiana(m, False); e.matrix_world = pose((1.30, 0, 1.55), (0, 0, 0), .55); e["atlas"] = "room"
    put(model("old_tyre", None, 1500, base="centre", age=(.4, .5)), (1.93, .295, .78), (0, math.pi / 2, .2, )[:3], atlas="room"); put(model("old_tyre", None, 1500, base="centre", age=(.4, .5)), (1.80, .29, .82), (0.0, math.pi / 2 + .12, .9), atlas="room")
def levels(me, least=.05):
    """Heights of the shelves of a rack, read from the model itself."""
    h = {}
    for f in me.polygons:
        if f.normal.z > .9 and f.area > 0: k = round(f.center.z, 2); h[k] = h.get(k, 0) + f.area
    out = []
    for k in sorted(h):
        if h[k] > least: (out.append(k) if not out or k - out[-1] > .1 else out.__setitem__(-1, k))
    return out

def right_side(m):
    """The other wall (-x): a boy's bicycle, a ladder, the hose, whatever stands up by itself."""
    q = math.pi / 2; bike = model("bike", None, 7000, path=STORE / "interni-bici/model.glb", age=(.45, .35), recolour=dict(Hue=.52, Saturation=1.6, Value=.62)); s = .0078
    put(bike, (-1.72, 0, 2.30), (0, q + math.pi, .0), s, name="bike", atlas="room")
    put(model("wooden_ladder_02", None, 1300, age=(.5, .4)), (-1.86, 0, 3.86), (0, q, 0), (1, 1.12, .55), atlas="room"); put(model("garden_hose_wall_mounted_01", None, 2400, base="centre", age=(.35, .4)), (-1.965, 1.52, 3.05), (0, q, 0), atlas="room")
    put(model("plastic_broom", None, 1100, base="ground", age=(.4, .3)), (-1.83, .02, 1.28), (0, q, 0), atlas="room"); put(model("rusted_spade_01", None, 900, age=(.4, .4)), (-1.98, .0, 1.02), (0, q, .0), atlas="room"); put(model("small_lpg_tank", None, 1200, age=(.5, .4)), (-1.78, 0, .62), (0, .8, 0), .9, atlas="room"); put(model("rubber_boots", "rubber_boots_dirty_l|rubber_boots_dirt_r", 1500, age=(.4, .4)), (-1.42, 0, .55), (0, 1.0, 0), atlas="room"); put(model("dirty_football", None, 1200, base="ground", age=(.3, .2)), (-1.30, 0, 3.95), (0, 1, 0), atlas="room"); put(model("tire_pump", None, 1000, age=(.4, .4)), (-1.93, 0, 3.30), (0, 1.2, .0), atlas="room")
    put(model("cement_bag", None, 700, age=(.5, .5), recolour=dict(Saturation=.45, Value=.8)), (-1.78, 0, 4.72), (0, .2, 0), atlas="room"); put(model("plastic_crate_01", None, 1900, age=(.5, .4), recolour=dict(Hue=.18, Saturation=.8)), (-1.62, .17, 4.70), (0, .35, 0), atlas="room")

def shelf(m):
    """A board on two brackets, over the screen, where small things go to be forgotten."""
    s = Solid("shelf"); y, z = 1.475, BACK - .11; s.box((-1.02, y, z), (1.16, .026, .20), m["wood_top"], .003); [s.box((x, y - .07, BACK - .006), (.028, .16, .006), m["door_iron"], .001) or s.box((x, y - .018, z), (.028, .006, .18), m["door_iron"], .001) or s.tube([(x, y - .13, BACK - .008), (x, y - .02, z - .06)], .005, m["door_iron"], 6) for x in (-.56, -1.46)]; s.make()["atlas"] = "room"; t = y + .013; R = random.Random(8)
    put(model("boombox", None, 2000, age=(.45, .5)), (-1.22, t, z + .01), (0, math.pi + .05, 0), .86, atlas="room"); put(model("propane_torch", None, 1400, age=(.4, .4)), (-.80, t, z), (0, 2, 0), .95, atlas="room")
    for i, x in enumerate((-.49, -.575, -.665)):      # jars of screws, one full, one almost
        g = Solid("screws"); r = .037; h = (.052, .070, .034)[i]; g.lathe([(0, .003), (r - .004, .002), (r, .006), (r, h), (r * .5, h + .004), (0, h + .002)], m["screws"], 16); g.lathe([(r + .001, h), (r + .001, .078), (r - .004, .088)], m["jar_glass"], 18, cap=False); g.lathe([(r - .003, .086), (r - .002, .103), (r - .004, .105), (0, .1045)], m[("lid_gold", "lid_white", "lid_green")[i]], 20); g.make((x, t, z - .02 + .02 * (i % 2)))["atlas"] = "room"
def on_bench(m):
    shelf(m); put(model("food_apple_01", None, 700, age=(.1, .0)), (-.34, TOP, 5.17), (.1, 1, 0), .82, atlas="room"); put(model("television_02", None, 1500, age=(.45, .6)), (-1.78, 0, 5.12 - .02), (0, math.pi * .5 + .5, 0), .95, atlas="room")
    s = Solid("tape_roll"); s.lathe([(.030, 0), (.047, 0), (.0475, .001), (.0475, .018), (.047, .019), (.030, .019), (.0295, .018), (.0295, .001), (.030, 0)], m["insulating"], 28); s.make((-.332, TOP, 4.978))["atlas"] = "room"
    s = Solid("syringe"); s.cyl((0, .006, 0), .0055, .062, m["lid_white"], 12, "x"); s.cyl((.040, .006, 0), .0022, .016, m["resist"], 8, "x"); s.cyl((-.045, .006, 0), .0035, .034, m["resist"], 8, "x"); s.cyl((-.063, .006, 0), .0075, .002, m["resist"], 10, "x"); s.box((-.028, .006, 0), (.003, .004, .022), m["lid_white"], .001); s.make((.10, TOP, 4.625), (0, .5, 0))["atlas"] = "room"
    s = Solid("ties"); Rr = random.Random(5); [s.tube([(x + .0012 * i, .0012 + i * .0010, z_) for x, z_ in ((-.06 + .012 * k, .004 * math.sin(k * .8 + i) + i * .003) for k in range(11))], .0011, m["nylon_ties"], 4) for i in range(7)]; s.make((-.30, TOP, 4.885), (0, .3, 0))["atlas"] = "room"
    s = Solid("rag"); s.sheet(lambda u, v: ((u - .5) * .27 + .03 * noise.noise(Vector((v * 3, 1, 5))), .004 + .040 * abs(noise.noise(Vector((u * 3.1, v * 2.6, 3)))) + .014 * abs(noise.noise(Vector((u * 9, v * 8, 4)))), (v - .5) * .21 + .03 * noise.noise(Vector((u * 3, 2, 5)))), 30, 24, m["rag"], up=True); s.make((1.02, TOP + .001, 4.71), (0, .7, 0))["atlas"] = "room"
    put(model("spray_paint_bottles", None, 1300, age=(.3, .3), recolour=dict(Saturation=.8)), (-1.05, TOP, 5.20), (0, .3, 0), atlas="room"); put(model("small_plastic_torch", None, 1100, age=(.4, .3)), (1.02, TOP + .027, 5.05), (0, 2.1, 0), atlas="room"); put(model("screwdrivers_02", "02_a", 700, base="centre", age=(.3, .2)), (.03, TOP + .0135, 4.655), (0, 1.25, 0), atlas="room"); put(model("screwdriver", None, 800, base="centre", age=(.3, .2)), (-.20, TOP + .0135, 4.70), (q90, 0, 1.2), atlas="room")
    s = Solid("dish"); s.lathe([(0, .0025), (.052, .0025), (.058, .006), (.064, .018), (.0665, .0185), (.060, .003), (.054, 0)][::-1], m["enamel"], 28); R = random.Random(3)
    for i in range(16): a, r = R.uniform(0, TAU), R.uniform(0, .042); s.cyl((r * math.cos(a), .0050, r * math.sin(a)), .0030, .0030, m["steel"] if i % 3 else m["brass"], 7)
    s.make((-.06, TOP, 4.78))["atlas"] = "room"
    s = Solid("manual"); s.sheet(lambda u, v: ((u - .5) * .30, .0025 + .010 * math.exp(-((u - .5) / .06) ** 2) * 1 + .012 * abs(u - .5) ** 1.5, (v - .5) * .21), 20, 2, m["manual"], up=True); s.make((-.36, TOP + .001, 4.72), (0, math.pi + .22, 0))["atlas"] = "room"
    s = Solid("list"); s.sheet(lambda u, v: ((u - .5) * .148, .0012 + .009 * max(0, v - .7) ** 1.5 * 6 + .004 * (u - .5) ** 2 * 4, (v - .5) * .21), 6, 10, m["todo"], up=True); s.make((-.62, TOP + .001, 4.665), (0, math.pi - .35, 0), sharp_=1.3)["atlas"] = "room"
    g = Solid("glass_of_water"); g.lathe([(0, .004), (.026, 0), (.028, .003), (.035, .095), (.0335, .095), (.027, .008), (0, .008)], m["glass_cup"], 24); g.make((.985, TOP, 4.80))["atlas"] = "none"
    s = Solid("biscuits"); [s.box((R.uniform(-.004, .004), .004 + i * .0072, 0), (.062, .0066, .036), m["biscuit"], .0015, rot=(0, R.uniform(-.2, .2), 0)) for i in range(4)]; s.make((.93, TOP + .001, 4.86), (0, .5, 0))["atlas"] = "room"
q90 = math.pi / 2

def boxes(m):
    """The boxes of the pieces: opened an hour ago."""
    for w, h, d, at, r, mat, op, sd in ((.40, .30, .30, (.72, 0, 4.30), .35, "card_box", (2.3, 1.9, 2.0, 2.6), 1), (.56, .24, .52, (1.10, 0, 3.55 + 1.35), .1, "card_box", None, 2), (.34, .09, .30, (1.12, .245, 4.86), .25, "box_red", None, 3), (.36, .10, .26, (-.62, 0, 4.36), -.5, "box_dark", (2.7, 2.5, 2.2, 2.4), 4), (.30, .32, .24, (-1.02, 0, 4.98), .1, "card_box", (1.2, 2.4, 2.0, 1.4), 5)): o = carton(m, w, h, d, op, mat, mat == "card_box", sd); o.matrix_world = pose(at, (0, r, 0)); o["atlas"] = "room"
    s = Solid("foam"); [s.box((.72 + a, .20 + b, 4.30 + c), (.10, .08, .12), m["foam"], .01, rot=(.3 * a * 9, .4, .5 * c * 9)) for a, b, c in ((-.10, .06, .02), (.07, .08, -.05), (.02, .04, .08))]; s.make()["atlas"] = "room"
    s = Solid("bag_antistatic"); s.sheet(lambda u, v: ((u - .5) * .34, .002 + .003 * abs(noise.noise(Vector((u * 5, v * 4, 1)))) + .002 * abs(noise.noise(Vector((u * 14, v * 11, 2)))), (v - .5) * .28), 22, 18, m["antistatic"], uv=False, up=True); s.make((.40, TOP + .001, 4.75), (0, .12, 0))["atlas"] = "room"
    put(model("plastic_monobloc_chair_01", None, 1700, age=(.5, .45)), (.95, 0, 3.72), (0, math.pi + .75, 0), atlas="room"); put(model("folding_wooden_stool", None, 1100, age=(.4, .4)), (-.42, 0, 3.92), (0, .4, 0), (.8, 1.05, .8), atlas="room")

def wires(m):
    s = Solid("conduit"); k = m["conduit"]; y = 2.18
    s.tube(bend([(-.30, 1.02, BACK - .012), (-.30, y, BACK - .012), (-W / 2 + .013, y, BACK - .012), (-W / 2 + .013, y, 1.0), (-W / 2 + .013, 1.25, 1.0)], .05, 5), .0095, k, 8); s.tube(bend([(-.30, y, BACK - .012), (-.30, H - .012, BACK - .012), (-.30, H - .012, 4.35), (.26, H - .012, 4.35)], .05, 5), .0095, k, 8)
    for x, z in ((-.30, BACK - .026),): s.box((x, 1.04, z), (.12, .080, .05), m["switch"], .006); s.box((x, 1.04, z - .027), (.095, .055, .004), m["switch"], .002); [s.cyl((x - .024 + (i // 3) * .048, 1.04 + (i % 3 - 1) * .0125, z - .0295), .0024, .001, m["resist"], 8, "z") for i in range(6)]
    s.box((-W / 2 + .024, 1.22, 1.0), (.045, .08, .08), m["switch"], .006); s.box((-W / 2 + .05, 1.22, 1.0), (.008, .03, .02), m["switch"], .003, rot=(0, 0, .15)); s.box((-.30, y, BACK - .02), (.08, .08, .04), k, .005); s.cyl((.26, H - .018, 4.35), .045, .036, m["switch"], 20, bevel=.004); s.make(sharp_=.45)["atlas"] = "room"
    put(model("power_box_01", None, 1300, base="centre", age=(.4, .4)), (-2.02, 1.62, 1.55), (0, q90, 0), .62, atlas="room")
    s = Solid("bulb_cord"); s.tube(hang((.26, H - .03, 4.35), (.30, 2.13, 4.12), -.0, 10), .0032, m["cord"], 6); s.cyl((.30, 2.10, 4.12), .019, .055, m["bakelite"], 16, bevel=.003, r2=.017); s.cyl((.30, 2.070, 4.12), .0145, .02, m["brass"], 14); s.make()["atlas"] = "room"
    s = Solid("bulb"); s.lathe([(.0132, .010), (.0145, -.004), (.022, -.026), (.0295, -.046), (.0305, -.060), (.0265, -.077), (.016, -.0885), (0, -.092)][::-1], m["light_bulb"], 24); o = s.make((.30, 2.055, 4.12)); o["atlas"] = "none"
    return (.30, 1.995, 4.12)

def desk_things(m, p):
    """Screen, keys and mouse on the right, with their tails."""
    a, scr = pc.monitor(p, .4765, .268); at, r = (-.66, TOP, 5.10), (0, math.pi - .24, 0); o = a.make(at, r); o["atlas"] = "hero"; o = scr.make(at, r); o.name = "screen"; o["atlas"] = "none"
    k = pc.keyboard(p).make((-.66, TOP, 4.80), (0, math.pi - .12, 0)); k["atlas"] = "hero"; ms = pc.mouse(p).make((-.98, TOP, 4.80), (0, math.pi + .15, 0)); ms["atlas"] = "hero"
    s = Solid("tails"); c = p["wire"]; s.tube(lay([(-.69, 4.88), (-.60, 4.95), (-.43, 4.97), (-.36, 5.06), (-.34, 5.22), (-.10, 5.28)], TOP, 6, .0022), .0022, c, 6); s.tube(lay([(-.985, 4.745), (-1.02, 4.88), (-.98, 5.0), (-.93, 5.16), (-.62, 5.27), (-.2, 5.26)], TOP, 6, .0018), .0018, c, 6); s.tube(bend([(-.70, TOP + .20, 5.175), (-.69, TOP + .08, 5.26), (-.55, TOP + .004, 5.28), (-.2, TOP + .004, 5.24)], .06, 6), .0032, c, 6); s.tube(bend([(-.72, TOP + .20, 5.175), (-.74, TOP + .10, 5.27), (-.50, 1.0, BACK - .03), (-.325, 1.05, BACK - .055)], .06, 6), .0032, c, 6); s.tube(bend([(-.05, TOP + .07, 5.26), (-.12, TOP + .02, 5.31), (-.22, .95, BACK - .03), (-.276, 1.04, BACK - .055)], .05, 6), .0036, c, 6); [s.cyl((x, 1.04 + .0, BACK - .068), .017, .034, m["bakelite"], 14, "z", .003) for x in (-.324, -.276)]; s.make(sharp_=.4)["atlas"] = "hero"

# the cooler lies on its side, the fan to the ceiling: it touches with its bracket and with the last fin, six degrees between the two. As yaw, pitch and roll of `pose`
LYING = (0.1103, -1.9208, 1.5708)
REST = {"part_board": ((.475, TOP + .0125, 4.625), (-math.pi / 2, math.pi + .12, 0)), "part_cooler": ((.205, TOP + .0420, 4.70), LYING), "part_memory": ((-.085, TOP + .0045, 4.935), (-math.pi / 2, math.pi + .35, 0)), "part_disk": ((.625, TOP + .0045, 4.905), (-math.pi / 2, math.pi - .35, 0)), "part_graphics": ((.735, TOP + .0068, 4.70), (math.pi, .28, 0)), "part_power": ((.86, TOP + .0445, 5.02), (0, math.pi - .45, 0))}
PC_AT, PC_ROT = (.02, TOP, 5.10), (0, math.pi - .06, 0)

def build():
    m = matter(); p = pc.assemble_matter(); m.update({k: p[k] for k in ("steel", "resist", "rubber")}); shell(m); dr = door(m); dr["atlas"] = "room"; dr["node"] = 1; bench(m); tools_board(m); left_side(m); right_side(m); on_bench(m); boxes(m); lamp = wires(m); desk_things(m, p); pcs = pc.machine(p, PC_AT, PC_ROT)
    side = Solid("side_panel"); side.box((0, .239, 0), (.46, .478, .004), p["coat"], .001, faces=None); side.box((0, .239, .004), (.40, .42, .003), p["coat"], .0015); [side.cyl((.222, y, .004), .004, .008, m["steel"], 10, "z") for y in (.04, .438)]; side.make((.10, .001, 4.50), (.17, math.pi + .08, .0))["atlas"] = "hero"
    for k, (at, r) in REST.items(): empty("rest_" + k[5:], at, r)
    empty("cam_bench", (.03, 1.55, 3.56), look=(.01, 1.085, 4.98), fov=43); empty("cam_door", (.35, 1.55, -3.4), look=(-.02, 1.12, 3.4), fov=42); empty("stand_luca", (-.62, 0, 3.30), (0, .35, 0)); empty("sit_lulu", (.42, TOP, 5.08), (0, math.pi - .1, 0)); empty("soft_bench", (-.10, TOP, 4.56)); empty("soft_door", (0, 0, .8))
    return dict(bulb=lamp, pcs=pcs)
def matter():
    k = dict(dirt=.5, dust=.35)
    def glassy(n, c, r=.10): return plain(n, c, r, dirt=.25, dust=.4, uneven=.3)
    return dict(wall=lime("plaster", dirt=.5, dust=.0, reach=.22), ceil=surface("ceiling", "grey_plaster_02", 2.2, tint="#b5ae9f", mix=.7, gain=1.15, world=True, dirt=.4, dust=0, reach=.3), floor=slab("floor"),
        door_iron=plain("door_iron", "#55605a", .5, edge=dict(c="#6b4a34", metal=.2, r=.004), **k), door_paint=plain("door_paint", "#6b776f", .46, edge=dict(c="#7a5238", metal=.15, r=.003), scratch=.3, uneven=.25, dirt=.5, dust=.2), brass=plain("brass", "#a8854a", .3, 1.0, **k),
        wood_top=surface("wood_top", "wood_table_worn", 1.15, gain=2.1, sat=.62, rough=1.0, bump=.005, extra=used, edge=dict(c="#a98a62", r=.004), dirt=.6, dust=.35), wood_leg=surface("wood_leg", "raw_wooden_floor_01", 1.1, gain=.72, sat=.7, bump=.006, dirt=.7, dust=.4, stretch=(1, 1, 1)), ply=surface("ply", "plywood", 1.2, gain=1.1, sat=.75, bump=.002, dirt=.5, dust=.1), rust=plain("rust", "#5a3420", .8, .4, **k),
        sauce=glassy("sauce", "#7a1408"), sauce2=glassy("sauce_old", "#8f2409"), peach=glassy("peach", "#b8661a"), olive=glassy("olive", "#4d4a1c"), pickle=glassy("pickle", "#77773a"), glass_dark=glassy("bottle_neck", "#2a1408", .08), glass_green=plain("bottle_green", "#345838", .34, dirt=.4, dust=.6, uneven=.5), cap_gold=plain("cap_gold", "#a88a4e", .34, .9, edge=dict(c="#6b4a34", metal=.3, r=.001), **k), lid_gold=plain("lid_gold", "#a5803c", .34, .9, **k), lid_green=plain("lid_green", "#3d5a35", .4, **k), lid_white=plain("lid_white", "#b9b5a8", .4, **k), cork=plain("cork", "#8f6a45", .85, **k), straw=surface("straw", "raw_wooden_floor_01", .5, gain=.8, sat=.9, bump=.002, dirt=.8, dust=.5, reach=.03),
        tin_white=plain("tin_white", "#b8b5aa", .4, scratch=.5, edge=dict(c="#6b4a34", metal=.3, r=.002), **k), tin_blue=plain("tin_blue", "#33506b", .4, scratch=.5, edge=dict(c="#6b4a34", metal=.3, r=.002), **k), tin_green=plain("tin_green", "#4a6a4a", .4, scratch=.5, edge=dict(c="#6b4a34", metal=.3, r=.002), **k), tin_grey=plain("tin_grey", "#8b8d8c", .36, .85, scratch=.5, **k), white_paint=plain("white_paint", "#c4bfb0", .5, dirt=.2),
        card_box=surface("card_box", "plywood", .9, tint="#a17a50", mix=.94, gain=1.0, rough=1.2, bump=.0006, dirt=.35, dust=.25), box_red=plain("box_red", "#6d1613", .34, edge=dict(c="#b7a892", metal=0, r=.002), **k), box_dark=plain("box_dark", "#1c2126", .36, edge=dict(c="#a89a86", metal=0, r=.002), **k), tape=plain("tape", "#a88b5c", .22, dirt=.2), foam=plain("foam", "#b9bab8", .8, grain=.0006, grain_scale=500, dirt=.3), antistatic=plain("antistatic", "#5b5a66", .2, .75, dirt=.1, dust=.1),
        enamel=plain("enamel", "#c2c1b8", .2, edge=dict(c="#1a1d2a", metal=0, r=.002), **k), manual=picture("manual", pc.ART / "manual.png", .55, dirt=.2, dust=.05), todo=picture("todo", pc.ART / "todo.png", .7, dirt=.15, dust=.0), biscuit=plain("biscuit", "#a8743a", .8, grain=.0008, grain_scale=300, dirt=.2, dust=0), glass_cup=glass("glass_cup", "#dfe8e6", .16), cable_orange=plain("cable_orange", "#b4501c", .5, **k), conduit=plain("conduit", "#8f8f88", .5, **k), switch=plain("switch", "#b3ab95", .42, **k), cord=plain("cord", "#8a857a", .6, **k), bakelite=plain("bakelite", "#201a16", .3, **k), screws=surface("screws", "rusty_metal_02", .12, tint="#77736a", mix=.8, gain=1.2, bump=.004, metal=.7, dirt=.5, dust=0), jar_glass=plain("jar_glass", "#4d5650", .07, dirt=.2, dust=.4), insulating=plain("insulating", "#101113", .28, dust=.2), nylon_ties=plain("nylon_ties", "#14151a", .4), rag=surface("rag", "denim_fabric", .5, tint="#8d8574", mix=.7, bump=.001, dirt=.4, dust=0, uneven=.5), light_bulb=glow("light_bulb", "#ffb45e", 60), acrylic=plain("acrylic", "#0c0d10", .06, dirt=.1, dust=.5))
