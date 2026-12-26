"""Small pieces that repeat. Each is built once in its own axes (front +Z, foot or opening on y = 0, wall plane on z = 0)
and placed many times. Material `prop`: tint is its own colour, mask = (roughness, metal, takes the instance colour, grime)."""
import numpy as np
from .audit import reach
from .mesh import Bag, UP, v3, unit, hexrgb

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
WHITE = (1, 1, 1)
def col(h, a=.5): return (*hexrgb(h), a)

class Parts:
    def __init__(s): s.bag, s.names, s.items = Bag(), [], {}
    def place(s, name, build, pos, yaw=0.0, scale=1.0, color="#ffffff", seed=0.5, probe=None):
        if name not in s.items: s.names.append(name); s.items[name] = []; build(P(s.bag, name))
        sc = np.broadcast_to(np.asarray(scale, float), 3); n = v3(np.sin(yaw), 0, np.cos(yaw)); pos = np.asarray(pos, float)
        s.items[name].append((pos, yaw, sc, hexrgb(color) if isinstance(color, str) else color, seed, pos + (n * .25 + UP * .6 if probe is None else np.asarray(probe, float))))

class P:
    """Short names for building one part."""
    def __init__(s, bag, name): s.b, s.n = bag, name
    def box(s, c, size, tint=WHITE, rough=.6, metal=0, own=1, grime=.3, bevel=0, faces="udlrf", mat="prop", rot=None):
        U, V, W = (X, Y, Z) if rot is None else rot; s.b.box(s.n, mat, v3(*c), U, V, W, size, bevel=bevel, tint=tint if len(tint) == 4 else (*tint, .5), mask=(rough, metal, own, grime), faces=faces, lm=False)
    def quad(s, o, u, v, w, h, tint=WHITE, rough=.6, metal=0, own=1, grime=.3, mat="prop", uv0=(0, 0), N=None): s.b.quad(s.n, mat, v3(*o), unit(u), unit(v), w, h, tint=tint if len(tint) == 4 else (*tint, .5), mask=lambda a, b: (rough, metal, own, grime), uv0=uv0, N=N, lm=False)
    def tube(s, path, r, n=6, tint=WHITE, rough=.5, metal=0, own=1, grime=.3): s.b.tube(s.n, "prop", path, r, n, tint=tint if len(tint) == 4 else (*tint, .5), mask=(rough, metal, own, grime))
    def lathe(s, prof, n=12, c=(0, 0, 0), tint=WHITE, rough=.6, metal=0, own=1, grime=.3):
        prof = np.array(prof, float); k = len(prof); d = np.gradient(prof, axis=0); Pp, Nn, F = [], [], []
        for j in range(n + 1):
            a = 2 * np.pi * j / n; o = v3(np.cos(a), 0, np.sin(a))
            for (r, y), (dr, dy) in zip(prof, d): Pp.append(v3(*c) + o * r + UP * y); Nn.append(unit(o * dy - UP * dr))
            if j: b = (j - 1) * k; F += [t for i in range(k - 1) for t in ((b + i, b + i + 1, b + k + i + 1), (b + i, b + k + i + 1, b + k + i))]
        s.b.add(s.n, "prop", Pp, Nn, F, (0, 0), tint if len(tint) == 4 else (*tint, .5), (rough, metal, own, grime))

# ---- openings: origin at the middle of the sill, on the face of the wall; the reveal goes back `d` ----
def glass(p, w, h, d, cw=.055, bars=0, frame=col("#e9e4d8"), own=0, two=True):
    z = -d + .03; T = dict(tint=frame, rough=.45, own=own)
    for x in (-w / 2 + cw / 2, w / 2 - cw / 2): p.box((x, h / 2, z), (cw, h, .06), **T)
    for y in (cw / 2, h - cw / 2): p.box((0, y, z), (w - 2 * cw, cw, .06), **T)
    if two: p.box((0, h / 2, z + .008), (.07, h - 2 * cw, .06), **T)
    for k in range(bars): p.box((0, h * (k + 1) / (bars + 1), z), (w - 2 * cw, .028, .045), **T)
    p.quad((-w / 2 + cw, cw, z + .004), X, Y, w - 2 * cw, h - 2 * cw, mat="glass", rough=.06, uv0=(0, 0))
def leaf(p, x0, w, h, z, angle, side, pitch=.052):
    """One shutter leaf hinged at x0. side +1 opens to the right."""
    a = angle * side; U, W = v3(np.cos(a), 0, -np.sin(a)) * -side, None; W = np.cross(U, Y) if side < 0 else -np.cross(U, Y); U2 = U if side < 0 else -U; O = v3(x0, 0, z); rot = (U2, Y, W)
    at = lambda u, y, o=0: O + U * u + Y * y + W * o; f, t = .07, .036
    for u in (f / 2, w - f / 2): p.box(at(u, h / 2), (f, h, t), rough=.55, rot=rot, faces="lrfb")
    for y in (f / 2, h * .46, h - f / 2): p.box(at(w / 2, y), (w - 2 * f, f, t), rough=.55, rot=rot, faces="udfb")
    for y0, y1 in ((f, h * .46 - f / 2), (h * .46 + f / 2, h - f)):
        n = int((y1 - y0) / pitch); s = pitch / .052; gap = (y1 - y0) / n - .048 * s      # between two slats nothing shows, or from the street a shutter is a sieve
        for k in range(n):
            y = y0 + (k + .5) * (y1 - y0) / n; a0, a1 = at(f if side < 0 else w - f, y - .024 * s, .014), at(f if side < 0 else w - f, y + .024 * s, -.014)
            p.quad(a0, U2, a1 - a0, w - 2 * f, np.linalg.norm(a1 - a0), rough=.55, grime=.5); s == 1 and p.quad(at(w - f if side < 0 else f, y - .024, -.014), -U2, unit(Y * .048 + W * .028), w - 2 * f, .056, rough=.55, grime=.8)
            k < n - 1 and p.quad(a1, U2, unit(W * .028 + Y * gap), w - 2 * f, float(np.hypot(.028, gap)), rough=.9, grime=1)
BLINDS = ["#8f836a", "#57302a", "#4c534b", "#5d5447"]      # as the caretaker found them on offer, one decade after the other
def window(w, h, state, d=.2):
    def b(p):
        kind, _, v = state.partition(":"); v, _, ink = v.partition(":"); far = kind.endswith("~"); kind = kind.rstrip("~"); pitch = .13 if far else .052
        if kind == "shut": glass(p, w, h, d)
        elif kind == "roll":     # tapparella: v is how far down it is
            glass(p, w, h, d, own=0); v = float(v); n = int(h * v / .045)
            for k in range(n): p.quad((-w / 2 + .01, h - (k + 1) * .045, -d + .10), X, v3(0, .045, .012 if k % 1 == 0 else 0), w - .02, .044, rough=.5, grime=.25 + .3 * (k % 2)); 
            if n: p.box((0, h - n * .045 - .02, -d + .105), (w - .02, .04, .02), rough=.5)
        elif kind == "grid":     # iron frame in tall panes
            glass(p, w, h, d, cw=.045, bars=max(1, int(h / .75)), frame=(1, 1, 1, .5), own=1, two=False)
            for x in (-w / 6, w / 6): p.box((x, h / 2, -d + .035), (.045, h, .06), rough=.45)
            p.box((0, h * .68, -d + .04), (w, .09, .08), rough=.45); v = float(v or 0); n = int(h * v / .055); cloth = col(BLINDS[int(ink or 0)])
            for k in range(n): p.quad((-w / 2 + .02, h - (k + 1) * .055, -d + .085), X, v3(0, .055, .014), w - .04, .054, tint=cloth, own=0, rough=.55, grime=.3 + .25 * (k % 2))
            if n: p.box((0, h - n * .055 - .02, -d + .09), (w - .04, .05, .02), tint=cloth, own=0, rough=.55)
        else: glass(p, w, h, d)
        if kind == "shut":
            l, r = (float(q) for q in v.split(",")); hw = w / 2 + .005; leaf(p, -hw, hw - .004, h - .02, .02, l, -1, pitch); leaf(p, hw, hw - .004, h - .02, .02, r, 1, pitch)
            for sx in (-1, 1): p.box((sx * (hw + .02), h * .2, .02), (.05, .03, .03), tint=col("#3a3834"), own=0); p.box((sx * (hw + .02), h * .8, .02), (.05, .03, .03), tint=col("#3a3834"), own=0)
        if kind == "bars":
            for x in np.arange(-w / 2 + .06, w / 2 - .03, .115): p.box((x, h / 2, -.05), (.014, h, .014), rough=.6, metal=.0, faces="lrf")
            for y in (h * .12, h * .5, h * .88): p.box((0, y, -.045), (w, .03, .008), rough=.6)
            if v:      # whoever lives at the height of the street lets the roller down at dusk: laths of wood, a chink of light between two of them where the cord has given way
                for k in range(int(h / .048)): slip = .006 * (k % 9 == 4); p.quad((-w / 2 + .01, h - (k + 1) * .048 - slip, -d + .10), X, v3(0, .048, .013), w - .02, .046, tint=np.array(col("#6d5a41")) * (.86 + .14 * ((k * 7) % 5) / 4), own=0, rough=.62, grime=.25 + .3 * (k % 2))
    l, r = (float(q) if q else 0 for q in (state.partition(":")[2] + ",0").split(",")[:2]) if state.startswith("shut") else (0, 0); return reach(-w / 2 - (w / 2 + .06 if l > 1.2 else .06), w / 2 + (w / 2 + .06 if r > 1.2 else .06), 0, h, "trim")(b)      # an open leaf lies on the wall beside the window
def surround(w, h, kind):
    """Stucco and stone around an opening. The instance colour is the colour of the stone."""
    def b(p):
        t, z = .17, .025; T = dict(rough=.85, grime=.55, mat="stone")
        if kind == "thin":
            for x in (-1, 1): p.box((x * (w / 2 + .05), h / 2, z), (.1, h + .2, .09), faces="lrfu", **T)
            for y in (-.05, h + .05): p.box((0, y, z), (w, .1, .09), faces="udf", **T)
            return
        if kind in ("portal", "shop"): t = .30 if kind == "portal" else .22
        for x in (-1, 1):
            p.box((x * (w / 2 + t / 2), h / 2, z), (t, h, .07), faces="lrf", **T); p.box((x * (w / 2 + t * .72), h / 2, z + .02), (t * .3, h, .07), faces="lrf", **T)
            if kind == "portal": p.box((x * (w / 2 + t / 2), .3, z + .03), (t + .06, .6, .12), faces="lrfu", **T); p.box((x * (w / 2 + t / 2), h - .02, z + .03), (t + .08, .14, .14), faces="lrfud", **T)
        p.box((0, h + t / 2, z), (w + 2 * t, t, .07), faces="lrfud", **T); p.box((0, h + t * .72, z + .02), (w + 2 * t, t * .3, .07), faces="lrfud", **T)
        if kind in ("flat", "hood", "ped"): p.box((0, -.05, .06), (w + .5, .09, .2), faces="lrfud", **T); [p.box((x * (w / 2 + .05), -.17, .04), (.12, .16, .1), faces="lrfd", **T) for x in (-1, 1)]
        if kind == "flat": p.box((0, h + t + .035, .06), (w + 2 * t + .1, .07, .16), faces="lrfud", **T); return
        if kind in ("hood", "ped", "portal", "shop"):
            y = h + t + (.16 if kind != "shop" else .03); W = w + 2 * t + .16; p.box((0, y - .08, .02), (w + 2 * t, .16, .05), faces="f", **T); p.box((0, y + .03, .09), (W - .06, .06, .22), faces="lrfud", **T); p.box((0, y + .09, .12), (W, .07, .28), faces="lrfud", **T)
            if kind != "shop": [p.box((x * (w / 2 + t / 2), y - .12, .08), (.13, .26, .16), faces="lrfd", **T) for x in (-1, 1)]
            if kind == "ped":
                a = np.arctan2(.42, W / 2); L = np.hypot(.42, W / 2)
                for x in (-1, 1): U = v3(np.cos(a), -x * np.sin(a), 0); V = v3(x * np.sin(a), np.cos(a), 0); p.box((x * W / 4, y + .12 + .21, .12), (L + .03, .09, .28), faces="lrfud", rot=(U, V, Z), **T)
                p.b.add(p.n, "stone", [v3(-W / 2 + .1, y + .12, .04), v3(W / 2 - .1, y + .12, .04), v3(0, y + .5, .04)], Z, [(0, 1, 2)], (0, 0), (.9, .9, .9, .5), (.85, 0, 1, .6))
    t = {"thin": .10, "portal": .38, "shop": .30}.get(kind, .25); return reach(-w / 2 - t, w / 2 + t, -.25 if kind in ("flat", "hood", "ped") else 0, h + t + (.5 if kind == "ped" else .2), "trim")(b)
def lantern():
    """The iron arm and glass box that light the narrow streets, five metres up on the wall."""
    @reach(-.05, .05, -.1, .4)
    def b(p):
        T = dict(tint=col("#23221f"), own=0, rough=.6, grime=.3); a = np.linspace(0, 1, 7); p.tube(np.stack([0 * a, .25 + .28 * np.sin(a * 1.57), a * .72], 1), .016, 5, **T); p.tube([(0, -.05, .02), (0, .20, .34), (0, .46, .60)], .011, 4, **T); p.box((0, .15, .015), (.09, .5, .03), **T)
        p.lathe([(.19, .30), (.20, .33), (.10, .43), (.03, .50), (.0, .52)], 6, c=(0, 0, .72), **T); p.lathe([(.0, -.13), (.05, -.12), (.10, -.08), (.11, -.06)], 6, c=(0, 0, .72), **T)
        for k in range(6):
            t0, t1 = k * np.pi / 3, (k + 1) * np.pi / 3; A, B, C, D = (v3(np.cos(t) * r, y, .72 + np.sin(t) * r) for t, r, y in ((t0, .105, -.06), (t1, .105, -.06), (t1, .185, .30), (t0, .185, .30))); n = unit(np.cross(D - A, B - A)); p.b.add(p.n, "glass", [A, B, C, D], n, [(0, 2, 1), (0, 3, 2)], [(0, 1.3), (.1, 1.3), (.1, 1.6), (0, 1.6)], (1, 1, 1, .5), (.06, 0, 0, 0)); p.tube([A, D], .007, 4, **T)
    return b
def uplight(p):
    """The lamp in the ground that washes a monument: a cast box on a bracket, its glass leaning back towards the wall. Its back looks at +z."""
    T = dict(tint=col("#2a2b2a"), own=0, rough=.55, grime=.6); a = np.radians(38); up, back = v3(0, np.cos(a), -np.sin(a)), v3(0, np.sin(a), np.cos(a)); c = v3(0, .165, 0)
    p.box(c, (.36, .13, .22), rot=(v3(1, 0, 0), up, back), bevel=.012, **T); p.box((0, .03, .02), (.30, .06, .16), **T)
    for x in (-.19, .19): p.box((x, .11, .0), (.012, .20, .05), **T)
    for k in range(5): p.box(c - up * .075 + v3(-.14 + .07 * k, 0, 0) + back * .02, (.008, .03, .18), rot=(v3(1, 0, 0), up, back), faces="lrdfb", **T)
    q = c + up * .067; p.b.add(p.n, "glass", [q - v3(.155, 0, 0) + back * .088, q + v3(.155, 0, 0) + back * .088, q + v3(.155, 0, 0) - back * .088, q - v3(.155, 0, 0) - back * .088], up, [(0, 1, 2), (0, 2, 3)], [(0, 1.3), (.1, 1.3), (.1, 1.6), (0, 1.6)], (1, 1, 1, .5), (.06, 0, 0, 0))
def ashlar(w, h):
    """The frame of a street door in real blocks: joints of four millimetres, worn edges, a sill hollowed by a century of shoes."""
    @reach(-w / 2 - .39, w / 2 + .39, 0, h + .7, "trim")
    def b(p):
        rng = np.random.default_rng(12); T = dict(rough=.86, grime=.55, mat="stone"); t = .32; tone = lambda: (*np.full(3, rng.uniform(.86, 1.05)), rng.random()); dark = dict(tint=(.35, .33, .30), rough=.95, grime=.9, mat="stone")
        for x in (-1, 1):
            c = x * (w / 2 + t / 2); p.box((c, h / 2, .015), (t - .02, h, .07), faces="lrf", **dark); y = 0.0
            for k, q in enumerate((.62, .46, .40, .46, .40, .46, h - 2.8)):
                base = k == 0; wide = t + (.07 if base else .035 * (k % 2)); p.box((x * (w / 2 + wide / 2), y + q / 2, .045 if base else .03), (wide, q - .005, .17 if base else .12), tint=tone(), bevel=.014, faces="lrfud", **T); y += q
            p.box((x * (w / 2 + t / 2 + .02), h + .05, .05), (t + .10, .10, .18), tint=tone(), bevel=.014, faces="lrfud", **T)
        n = 5; W = w + 2 * t
        for k in range(n): x = (k + .5) / n - .5; mid = k == n // 2; p.box((x * W, h + .10 + t / 2, .06 if mid else .03), (W / n - .005, t + (.06 if mid else 0), .18 if mid else .12), tint=tone(), bevel=.014, faces="lrfud", **T)
        p.box((0, h + .10 + t / 2, .015), (W - .02, t, .06), faces="f", **dark); y = h + .10 + t
        for d, q, z in ((.06, .06, .20), (.12, .08, .28), (.16, .05, .33)): p.box((0, y + q / 2, z / 2 - .02), (W + d, q, z), bevel=.012, faces="lrfud", **T); y += q
        # the sill: hollow in the middle, where everybody steps
        U, V = np.linspace(-1.05, 1.05, 15), np.linspace(-.38, .38, 7); P = [v3(u, .08 - .012 * np.exp(-(u / .5) ** 2) * (1 + 1.1 * (v > -.05)) - (.012 if abs(v) > .37 else 0), v) for v in V for u in U]; m = len(U)
        F = [q for j in range(len(V) - 1) for i in range(m - 1) for q in ((j * m + i, (j + 1) * m + i, (j + 1) * m + i + 1), (j * m + i, (j + 1) * m + i + 1, j * m + i + 1))]; N = [unit(v3(-.05 * q[0] * np.exp(-(q[0] / .5) ** 2), 1, .5 if q[2] > .36 else 0)) for q in P]; p.b.add(p.n, "stone", P, N, F, [(q[0], q[2]) for q in P], (.92, .90, .86, .6), (.55, 0, 1, .5)); p.box((0, -.184, 0), (2.1, .5, .76), faces="lrf", **T)
    return b
def knobs(p):
    """Brass the size of a fist, polished by every hand that has pulled the door shut."""
    for sx in (-1, 1):
        q = dict(c=(0, 0, 0), tint=col("#d2ab58"), rough=.16, metal=1, own=0, grime=.1); a = np.linspace(0, np.pi, 9); prof = [(.05, -.10), (.05, -.092), (.022, -.085), (.02, -.05)] + [(max(.001, np.sin(t) * .047), -np.cos(t) * .047) for t in a[1:]]
        n = 16; prof = np.array(prof); d = np.gradient(prof, axis=0); k = len(prof); Pp, Nn, F = [], [], []
        for j in range(n + 1):
            t = 2 * np.pi * j / n; o = v3(np.cos(t), np.sin(t), 0)
            for (r, z), (dr, dz) in zip(prof, d): Pp.append(v3(sx * .13, 1.12, .02) + o * r + v3(0, 0, z)); Nn.append(unit(o * dz - v3(0, 0, 1) * dr))
            if j: b = (j - 1) * k; F += [f for i in range(k - 1) for f in ((b + i, b + k + i + 1, b + i + 1), (b + i, b + k + i, b + k + i + 1))]
        p.b.add(p.n, "prop", Pp, Nn, F, (0, 0), (*q["tint"][:3], .5), (.24, .3, 0, .1))
def portone(w, h):
    """The street door of a Roman block: two leaves of old wood, a glazed fanlight with iron bars, brass worn by hands."""
    def b(p):
        z = -.2; hd = h - .72; T = dict(rough=.91, grime=.55)
        for sx in (-1, 1):
            p.box((sx * w / 4, hd / 2, z), (w / 2 - .008, hd, .07), **T)
            for y0, y1 in ((.10, .62), (.72, 1.62), (1.72, hd - .1)): p.box((sx * w / 4, (y0 + y1) / 2, z + .045), (w / 2 - .22, y1 - y0, .04), bevel=.016, **T); p.box((sx * w / 4, (y0 + y1) / 2, z + .07), (w / 2 - .40, y1 - y0 - .18, .03), bevel=.012, **T)
            p.lathe([(0, 0), (.035, .0), (.045, .02), (.02, .04), (0, .045)], 12, c=(sx * .13, 1.12, z + .10), tint=col("#a8843f"), rough=.28, metal=1, own=0); a = np.linspace(0, 2 * np.pi, 13); p.tube(np.stack([sx * .13 + np.cos(a) * .05, 1.05 + np.sin(a) * .05, 0 * a + z + .115], 1), .009, 5, tint=col("#a8843f"), rough=.28, metal=1, own=0)
        p.box((0, hd / 2, z + .045), (.07, hd, .05), **T); p.box((0, hd + .05, z + .02), (w, .12, .12), **T); p.quad((-w / 2, hd + .1, z - .01), X, Y, w, h - hd - .1, mat="glass", rough=.06)
        for x in np.arange(-w / 2 + .12, w / 2, .16): p.box((x, hd + .1 + (h - hd - .1) / 2, z + .04), (.018, h - hd - .1, .018), tint=col("#2d2c2a"), own=0, faces="lrf")
        p.box((0, h - .02, z + .03), (w, .05, .08), **T)
    return b
def shop(w, h, state):
    """A shop on the street: roller shutter down, half way, or the window behind it."""
    def b(p):
        z = -.26; y0 = {"shut": 0, "half": h * .52, "open": h - .42}[state]; r = .078; n = int((h - .34 - y0) / r); Q, Nn, F = [], [], []; xs = np.array((-.5, -.17, .2, .5)) * (w - .06); c = len(xs)
        for k in range(n + 1):
            y = h - .34 - k * r
            for q in range(4): a = q / 4; Q += [v3(x, y - a * r, z + .016 * np.sin(a * 2 * np.pi)) for x in xs]; m = unit(v3(0, .016 * 2 * np.pi / r * np.cos(a * 2 * np.pi), 1)); Nn += [m] * c
        m = (4 * n + 1) * c; F = [t for i in range(4 * n) for j in range(c - 1) for o in [i * c + j] for t in ((o, o + c, o + c + 1), (o, o + c + 1, o + 1))]
        # nobody washes a shutter: mud thrown up from the street at the foot, black where the hands and the rain come down, one side worse than the other
        T = np.array([(*[1 - .42 * np.clip(1 - q[1] / .95, 0, 1) ** 1.5 - .20 * d - .10 * np.clip((q[1] - h + .9) / .6, 0, 1)] * 3, .5) for i, q in enumerate(Q[:m]) for d in [(.15, 1, .2, .7)[i % c]]]); T[:, 2] *= .955; T[:, 1] *= .985
        if n > 0: p.b.add(p.n, "prop", Q[:m], Nn[:m], F, [(q[0], q[1]) for q in Q[:m]], T, (.5, .35, 1, .75)); p.box((0, y0 + .04, z + .01), (w - .06, .09, .05), rough=.5, metal=.3, grime=.8, faces="fdu")
        for x in (-1, 1): p.box((x * (w / 2 - .02), h / 2, z + .02), (.05, h, .07), rough=.5, metal=.3, faces="lrf")
        p.box((0, h - .18, z + .04), (w, .36, .1), rough=.6, tint=(.6, .6, .6), faces="fd")
        if state != "shut":
            zz = z - .06; F2 = dict(tint=col("#4a4238"), own=0, rough=.45); p.quad((-w / 2, .55, zz), X, Y, w, h - .9, mat="glass", rough=.05); p.box((-w * .22, .27, zz + .02), (w * .56, .54, .06), **F2)
            for x in (-w / 2 + .04, w * .06, w * .5 - .04, w * .06 + .04): p.box((x, h / 2 - .1, zz + .02), (.07, h - .3, .07), **F2)
            p.quad((w * .06, .02, zz), X, Y, w * .44, .6, mat="glass", rough=.05); p.box((w * .28, 1.05, zz + .05), (.35, .04, .04), tint=col("#b9b5aa"), metal=1, rough=.3, own=0)
    return b
@reach(-.36, .36, 0, .36, "trim")
def cellar(p):
    p.quad((-.35, 0, -.16), X, Y, .7, .36, tint=(.05, .05, .05, .5), rough=.95, own=0)
    for x in np.arange(-.28, .33, .11): p.box((x, .18, -.04), (.016, .36, .016), faces="lrf", grime=.9)
    p.box((0, .18, -.035), (.7, .02, .01), faces="fud", grime=.9)
def cellar_back(o, u, y):
    """The dark behind the grate belongs to the house, not to the grate: seventy metres away the grate is no longer drawn, and a hole without a back is a white dot at the foot of the wall."""
    o.S.bag.quad(o.ch, "plaster", o.at(u - .37, y - .02, -.20), o.U, UP, .74, .40, tint=(.17, .165, .16, .6), dens=3)
def modillion(p): p.box((0, -.05, .22), (.17, .16, .42), rough=.85, grime=.6, faces="lrfd", mat="stone"); p.box((0, .05, .27), (.22, .05, .5), rough=.85, grime=.6, faces="lrfd", mat="stone")
def bracket(p): p.box((0, -.07, .30), (.15, .14, .6), rough=.85, grime=.7, faces="lrfd", mat="stone"); p.box((0, -.21, .17), (.13, .16, .34), rough=.85, grime=.7, faces="lrfd", mat="stone"); p.box((0, -.34, .08), (.11, .12, .16), rough=.85, grime=.7, faces="lrfd", mat="stone")
def awning(p):
    w, d, dr = 3.1, 1.75, .95; n = 7; P, N, F, uv = [], [], [], []
    for i in range(n):
        x = -w / 2 + w * i / (n - 1)
        for y, z in ((0, .05), (-dr * .55 - .025 * np.sin(i * 1.7), d * .55), (-dr, d), (-dr - .2 - .02 * (i % 2), d + .01)): P.append(v3(x, y, z)); N.append(unit(v3(0, d, dr)) if z < d else Z); uv.append((x, z))
        if i: b = (i - 1) * 4; F += [t for q in range(3) for t in ((b + q, b + q + 1, b + q + 5), (b + q, b + q + 5, b + q + 4))]
    for sg in (1, -1): p.b.add(p.n, "prop", P, [m * sg for m in N], F if sg > 0 else [f[::-1] for f in F], uv, (1, 1, 1, .5), (.95, 0, 1, .55))
    for x in (-w / 2, w / 2): p.tube([(x, -.5, .04), (x, -dr, d)], .012, 4, tint=col("#c9c6bd"), own=0); 
    p.tube([(-w / 2, -dr, d), (w / 2, -dr, d)], .02, 5, tint=col("#c9c6bd"), own=0); p.box((0, .03, .06), (w + .05, .12, .12), tint=col("#c9c6bd"), own=0, faces="lrfud")
def sheet(p):
    """A metre of the fence round a building site: ribbed steel, painted once."""
    Q, N = [], []; prof = [(0, 0), (.05, 0), (.075, .03), (.125, .03), (.15, 0), (.2, 0)]
    for k in range(5):
        for x, z in prof[:-1] if k < 4 else prof: Q += [v3(k * .2 + x - .5, 0, z), v3(k * .2 + x - .5, 1, z)]
    for i in range(len(Q) // 2): a, b = Q[max(0, 2 * i - 2)], Q[min(len(Q) - 2, 2 * i + 2)]; t = unit(b - a); m = v3(-t[2], 0, t[0]); N += [m, m]
    F = [t for i in range(len(Q) // 2 - 1) for t in ((2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1))]
    for sg in (1, -1): p.b.add(p.n, "prop", Q, [m * sg for m in N], F if sg > 0 else [f[::-1] for f in F], [(q[0], q[1] * 2.4) for q in Q], (1, 1, 1, .5), (.55, .15, 1, .8))
def sill(w):
    return lambda p: p.box((0, -.02, .0), (w + .16, .045, .24), rough=.75, bevel=.008, faces="udlrf", grime=.6, tint=(1, 1, 1), mat="stone")
def ledge(w):
    """A sill cut out of one slab, a hand out of the wall."""
    return lambda p: p.box((0, -.045, -.10), (w + .26, .11, .58), rough=.8, faces="udlrf", grime=.7, tint=(1, 1, 1), mat="stone")
def door(w, h, style, d=.2):
    def b(p):
        z = -d + .04
        if style == "wood":
            for sx in (-1, 1):
                p.box((sx * w / 4, h / 2, z), (w / 2 - .006, h, .05), rough=.5)
                for y0, y1 in ((.12, .42), (.47, h * .66), (h * .69, h - .1)): p.box((sx * w / 4, (y0 + y1) / 2, z + .03), (w / 2 - .2, y1 - y0, .025), rough=.45, bevel=.012, grime=.5)
            p.box((.05, 1.02, z + .06), (.035, .035, .05), tint=col("#b08d4a"), rough=.3, metal=1, own=0, bevel=.01); p.box((-.05, 1.02, z + .06), (.035, .035, .05), tint=col("#b08d4a"), rough=.3, metal=1, own=0, bevel=.01)
        elif style == "hall":        # two leaves of iron and clear glass, a pane over them; the hall behind is drawn by the pane itself (`hall_` in street/wall.ts)
            F = dict(tint=(1, 1, 1, .5), own=1, rough=.5); hd = min(h - .62, 2.55)
            for x in (-w / 2 + .05, w / 2 - .05): p.box((x, h / 2, z), (.10, h, .09), faces="lrf", **F)
            for y in (h - .05, hd + .05): p.box((0, y, z), (w - .2, .10, .09), faces="udf", **F)
            for sx in (-1, 1):
                lw = w / 2 - .10
                for x in (.045, lw - .04): p.box((sx * x, hd / 2, z + .01), (.075, hd, .06), faces="lrf", **F)
                for y, t in ((.16, .32), (hd - .04, .08), (1.02, .05)): p.box((sx * lw / 2, y, z + .01), (lw - .1, t, .055), faces="udf", **F)
                p.tube([(sx * .14, .80, z + .10), (sx * .14, 1.55, z + .10)], .014, 4, tint=col("#b08d4a"), rough=.3, metal=1, own=0); [p.box((sx * .14, y, z + .07), (.02, .02, .07), faces="ud", tint=col("#b08d4a"), rough=.3, metal=1, own=0) for y in (.84, 1.51)]
            for x in (-w / 6, w / 6): p.box((x, (h + hd) / 2, z), (.035, h - hd - .1, .05), faces="lrf", **F)
            p.quad((-w / 2 + .08, .02, z + .004), X, Y, w - .16, h - .06, mat="glass", rough=.04, uv0=(-w / 2 + .08, .02))
        elif style == "glass":       # iron and frosted glass, as in any landing of the fifties
            glass(p, w, h, d, cw=.08, bars=2, frame=(1, 1, 1, .5), own=1); p.box((0, .2, z), (w, .4, .05), rough=.5)
            for k in range(5): x = (k - 2) * w / 5.4; p.box((x, h / 2 + .2, z + .05), (.014, h - .5, .014), rough=.5, faces="lrf")
        p.box((0, .01, -.04), (w, .03, .3), tint=col("#b7b0a2"), rough=.7, own=0, bevel=.006)
    return b
# ---- on the street ----
GRIME = .2      # iron under paint: more than this and all of it turns the colour of rust, not the patches where water stands
def gate(w, h, style):
    def b(p):
        for sx in (-1, 1): p.box((sx * (w / 2 - .02), h / 2, 0), (.04, h, .04), rough=.55, grime=GRIME, faces="lrfbu")
        if w > 1.6: p.box((0, h / 2, 0), (.07, h, .04), rough=.55, grime=GRIME, faces="lrfbu")
        for y in (.1, h * .45, h - .06): p.box((0, y, 0), (w, .04, .025), rough=.55, grime=GRIME, faces="udfb")
        if style == "sheet": p.box((0, h * .275, -.005), (w - .04, h * .35, .006), rough=.6, faces="fb"); 
        if style == "full": p.box((0, h * .5, -.005), (w - .04, h * .9, .006), rough=.6, faces="fb")
        for x in np.arange(-w / 2 + .11, w / 2 - .05, .115): p.box((x, h * .51 + .045, 0), (.014, h * 1.02 - .09, .014), rough=.55, grime=GRIME, faces="lrfb"); p.b.add(p.n, "prop", [v3(x - .012, h * 1.02, 0), v3(x + .012, h * 1.02, 0), v3(x, h * 1.07, 0)], Z, [(0, 1, 2), (0, 2, 1)], (0, 0), (1, 1, 1, .5), (.55, 0, 1, GRIME))
    return b
def rail(w, h, step=.115, top=.03):
    """Straight iron railing from x = 0 to w."""
    def b(p):
        for y in (.05, h - .02): p.box((w / 2, y, 0), (w, top, .022), rough=.55, grime=GRIME, faces="udfb")
        for x in np.arange(step / 2, w, step): p.box((x, h / 2 + .02, 0), (.013, h - .04, .013), rough=.55, grime=GRIME, faces="lrfb")
        p.box((0, h / 2, 0), (.035, h + .06, .035), rough=.55, grime=GRIME, faces="lrfbu")
    return b
def flat(p, pts, z, tint, rough=.5):
    """A cut plate that looks at +z: `pts` turn anticlockwise."""
    c = np.mean(pts, 0); n = len(pts); p.b.add(p.n, "prop", [v3(*c, z)] + [v3(x, y, z) for x, y in pts], Z, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], (0, 0), tint if len(tint) == 4 else (*tint, .5), (rough, 0, 0, .45))
def plate(p, pts, z, tint):
    """Its front, a back of bare steel and an edge as thick as a coin."""
    flat(p, pts, z, tint); c = np.mean(pts, 0); n = len(pts); p.b.add(p.n, "prop", [v3(*c, z - .004)] + [v3(x, y, z - .004) for x, y in pts], -Z, [(0, (i + 1) % n + 1, i + 1) for i in range(n)], (0, 0), (.30, .31, .32, .5), (.55, .4, 0, .6))
def ring_(r, n=24, c=(0, 0)): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return [(c[0] + np.cos(t) * r, c[1] + np.sin(t) * r) for t in a]
def triangle(r, y, soft=.16):
    """A triangle with its corners cut round, point up."""
    V = [np.array((np.cos(t), np.sin(t))) * r for t in (np.pi / 2, np.pi / 2 + 2.0944, np.pi / 2 + 4.1888)]; out = []
    for i in range(3): a, b, c = V[i - 1], V[i], V[(i + 1) % 3]; p0, p1 = b + (a - b) * soft, b + (c - b) * soft; out += [tuple((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1 + (0, y)) for t in (0, .35, .65, 1)]
    return out
STEEL = dict(tint=(.34, .35, .35), own=0, rough=.5, metal=.5, grime=.6)
def sign_school(p):
    """Children ahead, and thirty an hour. The sun of ten summers has eaten the red."""
    p.tube([(0, 0, 0), (0, 3.05, 0)], .03, 8, **STEEL); red, white, black = (.50, .06, .05), (.70, .69, .65), (.05, .05, .05); y = 2.72; plate(p, triangle(.46, y - .06), .040, red); flat(p, triangle(.335, y - .06), .048, white)
    for x, k, lean in ((-.055, 1.0, .02), (.07, .82, .03)):      # a big one and a small one, hand in hand, running
        b = y - .20; g = lambda q: [(x + a * k, b + c * k) for a, c in q]; flat(p, ring_(.026 * k, 10, (x + lean, b + .235 * k)), .056, black); flat(p, g([(-.035, .09), (.030, .08), (.045, .20), (-.010, .205)]), .056, black); flat(p, g([(-.03, .095), (-.065, .005), (-.045, .0), (0, .09)]), .056, black); flat(p, g([(.005, .09), (.045, .0), (.065, .008), (.030, .095)]), .056, black)
    flat(p, [(-.04, y - .06), (.05, y - .085), (.05, y - .065), (-.04, y - .04)], .057, black)
    c = (0, 1.98); plate(p, ring_(.30, 28, c), .040, red); flat(p, ring_(.225, 28, c), .048, white)
    stroke = lambda l, w=.034: [flat(p, [tuple(np.array(a) + m * s_ + c) for a, s_ in ((A, -1), (B, -1), (B, 1), (A, 1))], .056, black) for A, B in zip(l, l[1:]) for m in [np.array([-(B[1] - A[1]), B[0] - A[0]]) / np.hypot(B[0] - A[0], B[1] - A[1]) * w / 2]]
    stroke([(-.135, .085), (-.045, .085), (-.045, .0), (-.105, .0)]); stroke([(-.045, .017), (-.045, -.085), (-.135, -.085)]); stroke([(.035, -.102), (.035, .102)]); stroke([(.125, .102), (.125, -.102)]); stroke([(.035, .085), (.125, .085)]); stroke([(.035, -.085), (.125, -.085)])
    for h in (1.88, 2.08, 2.55, 2.78): p.box((0, h, .012), (.10, .03, .05), **STEEL)
def bus_stop(p):
    """A pole, a panel with the lines nobody waits for in vain, a timetable under plastic. No company's name on it."""
    p.tube([(0, 0, 0), (0, 2.95, 0)], .036, 8, **STEEL); box = lambda x, y, w, h, z, t: flat(p, [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)], z, t); plate(p, [(-.26, 2.08), (.26, 2.08), (.26, 2.90), (-.26, 2.90)], .045, (.60, .59, .55)); box(0, 2.80, .52, .20, .053, (.42, .28, .05)); box(0, 2.805, .30, .035, .060, (.06, .06, .06)); box(0, 2.765, .20, .018, .060, (.06, .06, .06))
    for i in range(3): y = 2.60 - i * .15; box(-.15, y, .13, .09, .060, (.10, .17, .30)); box(.09, y + .018, .26 - .05 * i, .016, .060, (.12, .12, .12)); box(.07, y - .018, .20 + .03 * i, .012, .060, (.25, .25, .24))
    plate(p, [(-.15, 1.22), (.15, 1.22), (.15, 1.68), (-.15, 1.68)], .045, (.52, .51, .47)); [box(0, 1.63 - k * .032, .24 - .03 * (k % 3), .008, .053, (.2, .2, .2)) for k in range(12)]
    for h in (1.3, 1.6, 2.2, 2.75): p.box((0, h, .014), (.11, .03, .055), **STEEL)
POSTS = {"sign_school": sign_school, "bus_stop": bus_stop}
def bag(p):
    """A shopping bag knotted by its handles: it sags on the side it rests on, its folds all run to the knot, and two ears stand up. With a die thrown for every corner it was a white gem."""
    n, m = 22, 12; a = np.linspace(0, 2 * np.pi, n, endpoint=False); G = np.zeros((m, n, 3))
    for j in range(m):
        t = j / (m - 1); r = float(np.interp(t, [0, .06, .22, .45, .64, .76, .82, .90, 1], [.055, .125, .172, .160, .095, .040, .026, .046, .062])); y = float(np.interp(t, [0, .06, .22, .45, .64, .76, .82, .90, 1], [.004, .006, .050, .130, .190, .212, .222, .250, .285]))
        pull = float(np.interp(t, [0, .3, .7, 1], [.03, .06, .30, .12])); fold = np.sin(a * 7 + 1.1 * np.sin(a * 2) + t * 1.6) * .62 + np.sin(a * 11 + 2.1 - t * 2) * .38
        ear = 1 + (.85 * np.cos(2 * a) if t > .85 else 0); q = r * (1 + pull * fold) * ear; q = q * (1 + .16 * np.cos(a - .7) * (1 - t)); lean = .05 * t * t
        G[j] = np.stack([np.cos(a) * q + lean, y + (.012 * np.sin(a * 3 + .5) * (t > .3) + (.05 * np.abs(np.cos(a)) if t > .95 else 0)) * np.ones(n), np.sin(a) * q * .92], 1)
    du = np.roll(G, -1, 1) - np.roll(G, 1, 1); dv = np.gradient(G, axis=0); N = np.cross(dv, du); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    F = [t for j in range(1, m) for i in range(n) for t in (((j - 1) * n + i, j * n + i, j * n + (i + 1) % n), ((j - 1) * n + i, j * n + (i + 1) % n, (j - 1) * n + (i + 1) % n))]
    p.b.add(p.n, "prop", list(G.reshape(-1, 3)), list(N.reshape(-1, 3)), F, (0, 0), (1, 1, 1, .5), (.38, 0, 1, .35))
def tyre(p):
    a = np.linspace(0, 2 * np.pi, 11); p.lathe([(.235 + .065 * np.cos(t), .09 + .085 * np.sin(t)) for t in a[::-1]], 18, tint=col("#262523"), rough=.85, own=0, grime=.8)
def crate(p):
    for k in range(3):
        for sg in (-1, 1): p.box((0, .05 + k * .1, sg * .17), (.5, .07, .012), tint=col("#8b6d45"), own=0, rough=.9, faces="fbud"); p.box((sg * .25, .05 + k * .1, 0), (.012, .07, .34), tint=col("#81643f"), own=0, rough=.9, faces="lrud")
    p.box((0, .01, 0), (.5, .015, .34), tint=col("#75593a"), own=0, rough=.9, faces="ud")
def bottle(p):
    """A beer somebody finished, lying where it rolled: shoulders, neck and lip, thick dark glass (the colour is the piece's own), what the rain has left of the label."""
    L = [(0, -.138), (.024, -.145), (.033, -.142), (.0365, -.134), (.0365, .012), (.0352, .030), (.0296, .058), (.0212, .084), (.0163, .102), (.0140, .127), (.0137, .131), (.0166, .133), (.0166, .142), (.0128, .1455), (.0098, .1440), (.0088, .120)]
    def turn(prof, a0, a1, n, **k):
        prof = np.array(prof, float); d = np.gradient(prof, axis=0); m, Q, N, F = len(prof), [], [], []
        for j in range(n + 1):
            a = a0 + (a1 - a0) * j / n; o = v3(0, np.sin(a), np.cos(a))
            for (r, x), (dr, dx) in zip(prof, d): Q.append(v3(x, .0365, 0) + o * r); N.append(unit(o * dx - X * dr))
            if j: c = (j - 1) * m; F += [t for i in range(m - 1) for t in ((c + i, c + i + 1, c + m + i + 1), (c + i, c + m + i + 1, c + m + i))]
        p.b.add(p.n, "prop", Q, N, F, (0, 0), (*k.get("tint", WHITE)[:3], .5), (k["rough"], 0, k["own"], k["grime"]))
    turn(L, 0, 2 * np.pi, 12, rough=.09, own=1, grime=.25); turn([(.0368, -.098), (.0368, -.018)], .35, 4.1, 8, tint=col("#a39678"), rough=.85, own=0, grime=.7); turn([(.0370, -.070), (.0370, -.046)], .9, 3.3, 6, tint=col("#74302a"), rough=.85, own=0, grime=.7)
GLASS = ("#2f5237", "#40291a")      # green or brown, by where it lies: no die is thrown, or everything placed after it would move
def spent(q): return GLASS[int(abs(q[0] * 7.3 + q[1] * 3.1)) % 2]
def flagpole(p):
    p.tube([(0, 0, 0), (0, .9, 1.5)], .022, 6, tint=col("#b9b5a8"), own=0, rough=.4); n = 7; Q, N = [], []
    for i in range(n): t = i / (n - 1); x = .05 * np.sin(t * 9); [(Q.append(v3(x * (1 - k * .3) + .04 * k * np.sin(t * 5), .9 - (1 - t) * .55 - k * .72, 1.5 - (1 - t) * .9)), N.append(unit(v3(1, 0, -np.cos(t * 9) * .5)))) for k in (0, 1)]
    F = [t for i in range(n - 1) for t in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))]
    for sg in (1, -1): p.b.add(p.n, "prop", Q, [m * sg for m in N], F if sg > 0 else [f[::-1] for f in F], (0, 0), (1, 1, 1, .5), (.95, 0, 1, .3))
def netpost(h):
    def b(p):
        p.tube([(0, -.1, 0), (0, h + .05, 0)], .024, 7, rough=.55, grime=.6); p.lathe([(.026, h + .05), (.02, h + .065), (0, h + .07)], 7, rough=.5)
        for y in (.06, h * .5, h - .03): p.tube([(0, y, .02), (1.2, y, .012), (2.4, y, .02)], .0022, 3, rough=.4)
    return b
def pipe(l):
    @reach(-.06, .06, 0, l, "pipe")
    def b(p):
        p.tube([(0, 0, .07), (0, l, .07)], .045, 7, rough=.5)
        for y in (.3, l - .3): p.tube([(0, y - .02, .07), (0, y + .02, .07)], .053, 6, rough=.5, grime=.6); p.box((0, y, .02), (.02, .03, .06), rough=.6)
        p.tube([(0, l - .06, .07), (0, l, .07)], .052, 6, rough=.5)
    return b
@reach(-.41, .53, 0, .6)
def aircon(p):
    p.box((0, .3, .2), (.82, .56, .28), tint=col("#dcd8cd"), rough=.45, own=0, bevel=.02, faces="udlrf", grime=.6)
    p.lathe([(.0, .0), (.23, .0), (.235, .012), (.24, 0)], 18, tint=col("#4a4a47"), own=0) if False else None
    c = v3(-.12, .3, .345)
    for r in (.10, .19):      # wire seen from the street: flat, for a third of the triangles of a round one
        a = np.linspace(0, 2 * np.pi, 11)[:-1]; d = np.stack([np.cos(a), np.sin(a), 0 * a], 1); p.b.add(p.n, "prop", np.vstack([c + d * (r - .006), c + d * (r + .006)]) + Z * .006, Z, [q for i in range(10) for q in ((i, 10 + i, 10 + (i + 1) % 10), (i, 10 + (i + 1) % 10, (i + 1) % 10))], (0, 0), col("#8d8b84"), (.8, 0, 0, .3))
    a = np.linspace(0, 2 * np.pi, 19)[:-1]; p.b.add(p.n, "prop", np.vstack([c - Z * .003, c - Z * .003 + np.stack([np.cos(a) * .225, np.sin(a) * .225, 0 * a], 1)]), Z, [(0, i + 1, (i + 1) % 18 + 1) for i in range(18)], (0, 0), col("#2b2b2a"), (.8, 0, 0, .3))
    for x in (-.3, .3): p.box((x, 0, .17), (.035, .04, .34), tint=col("#c9c5bb"), own=0, faces="udlrf")
    p.tube([(.41, .2, .15), (.5, .1, .06), (.52, -.4, .02), (.52, -1.1, .02)], .016, 4, tint=col("#e4e0d5"), own=0)
def hook(p):
    """An iron arm in the wall and two porcelain bells: what holds a wire."""
    T = dict(tint=col("#3a3532"), own=0, rough=.7, grime=.6); p.box((0, 0, .012), (.07, .20, .024), faces="lrfud", **T); p.tube([(0, 0, 0), (0, 0, .24), (0, .06, .24)], .011, 5, **T); p.tube([(0, -.07, .01), (0, 0, .19)], .007, 4, **T)
    p.lathe([(.012, .035), (.036, .045), (.030, .070), (.020, .080), (.026, .100), (.010, .118)], 7, c=(0, 0, .24), tint=col("#c9c2b2"), own=0, rough=.25, grime=.5)
def aerial(p):
    """An antenna as one sees it from the end of the street: flat, eighteen triangles."""
    T = dict(tint=col("#6f6f6c"), own=0, rough=.6)
    for a, b, w in (((0, 0, 0), (0, 2.6, 0), .035), ((0, 2.42, -.5), (0, 2.45, .7), .028), ((-.3, 1.9, 0), (.45, 1.9, 0), .028), *(((-l, 2.43, z), (l, 2.43, z), .022) for z, l in ((-.42, .34), (-.1, .28), (.25, .22), (.6, .16))), ((-.2, 1.62, 0), (-.2, 2.2, 0), .022), ((.35, 1.62, 0), (.35, 2.2, 0), .022)):
        a, b = v3(*a), v3(*b); d = b - a; n = v3(1, 0, 0) if abs(d[0]) < .01 and abs(d[2]) > .01 else v3(0, 0, 1); s = unit(np.cross(n, d)) * w; p.quad(a - s / 2, d, s, np.linalg.norm(d), w, **T)
def antenna(p):
    p.tube([(0, 0, 0), (0, 2.6, 0)], .018, 3, tint=col("#8f908d"), rough=.4, metal=.7, own=0); p.tube([(0, 2.4, -.5), (0, 2.45, .7)], .009, 3, tint=col("#a5a6a3"), metal=.7, own=0)
    for k in range(7): z = -.45 + k * .17; l = .34 - k * .028; p.tube([(-l, 2.41 + z * .04, z), (l, 2.41 + z * .04, z)], .005, 3, tint=col("#a5a6a3"), metal=.7, own=0)
    p.tube([(-.2, 1.9, 0), (.5, 1.9, 0)], .009, 3, tint=col("#a5a6a3"), metal=.7, own=0)
    for k in range(4): x = -.15 + k * .2; p.tube([(x, 1.5 + k * .04, 0), (x, 2.3 - k * .04, 0)], .005, 3, tint=col("#a5a6a3"), metal=.7, own=0)
def dish(p):
    c = v3(0, .55, .32); ax = unit(v3(.25, .5, 1)); u = unit(np.cross(Y, ax)); v = np.cross(ax, u); n = 12; Pp, Nn, F = [], [], []
    for j in range(3):
        r = .4 * j / 2
        for i in range(n): a = 2 * np.pi * i / n; Pp.append(c + (u * np.cos(a) + v * np.sin(a) * 1.08) * r + ax * (r * r * .5)); Nn.append(unit(ax - (u * np.cos(a) + v * np.sin(a)) * r))
    for j in range(2):
        for i in range(n): a, b2 = j * n + i, j * n + (i + 1) % n; F += [(a, a + n, b2 + n), (a, b2 + n, b2), (a, b2 + n, a + n), (a, b2, b2 + n)]
    p.b.add(p.n, "prop", Pp, Nn, F, (0, 0), col("#cfccc4"), (.5, 0, 0, .7)); p.tube([(0, .1, 0), (0, .4, .1), c - ax * .02], .02, 4, tint=col("#777672"), own=0); p.tube([c - v * .36 + ax * .05, c + ax * .42], .009, 3, tint=col("#777672"), own=0); p.box(c + ax * .44, (.05, .05, .1), tint=col("#b9b6ac"), own=0, faces="udlrfb")
def chimney(p):
    p.box((0, .55, 0), (.45, 1.1, .45), rough=.9, faces="lrfb", bevel=.015, mat="stone"); p.box((0, 1.13, 0), (.56, .06, .56), tint=col("#a49c8c"), rough=.9, own=0, faces="udlrfb", bevel=.01, mat="stone")
    for x in (-.17, .17):
        for z in (-.17, .17): p.box((x, 1.24, z), (.09, .17, .09), tint=col("#a4624a"), own=0, rough=.9, faces="lrfb", mat="stone")
    p.box((0, 1.36, 0), (.6, .06, .6), tint=col("#a4624a"), own=0, rough=.9, faces="udlrfb", bevel=.01, mat="stone")
@reach(-.21, .21, 0, .6)
def meter(p):
    p.box((0, .3, .0), (.42, .6, .05), tint=col("#b9b7ae"), rough=.5, own=0, bevel=.006, grime=.7); p.box((.15, .3, .03), (.02, .05, .015), tint=col("#33322f"), own=0); p.box((0, .42, .027), (.12, .05, .004), tint=col("#d9d5c6"), own=0)
@reach(-.12, .12, 0, .34)
def letterbox(p): p.box((0, .17, .05), (.24, .34, .1), rough=.45, bevel=.01, metal=0); p.box((0, .28, .103), (.17, .025, .006), tint=col("#1d1c1a"), own=0)
@reach(-.05, .05, 0, .18)
def buzzer(p):
    p.box((0, .09, .012), (.1, .18, .025), tint=col("#a7a49a"), rough=.35, metal=.8, own=0, bevel=.005)
    for k in range(2): p.box((.02, .05 + k * .07, .028), (.02, .02, .01), tint=col("#e8e4d6"), own=0); p.box((-.02, .05 + k * .07, .026), (.035, .02, .004), tint=col("#efeadb"), own=0)
def lamp(p):
    p.box((0, .06, .02), (.09, .14, .04), tint=col("#2f2d2a"), own=0, rough=.5); p.tube([(0, .1, .03), (0, .22, .1), (0, .22, .2)], .012, 5, tint=col("#2f2d2a"), own=0); p.lathe([(.0, .1), (.055, .1), (.07, .16), (.05, .22), (0, .235)], 10, c=(0, -.03, .2), tint=col("#e9dfc4"), rough=.2, own=0); p.lathe([(.12, .19), (.05, .235), (0, .245)], 10, c=(0, -.03, .2), tint=col("#2f2d2a"), own=0)
def tank(p):
    p.lathe([(0, 0), (.45, 0), (.46, .05), (.46, .95), (.42, 1.0), (0, 1.06)], 18, tint=col("#9fa09a"), rough=.4, metal=.6, own=0)
    for y in (.3, .6): p.lathe([(.462, y - .015), (.475, y), (.462, y + .015)], 18, tint=col("#9fa09a"), rough=.4, metal=.6, own=0)
def hung(p, shape, x, y, z, tint, seed, pegs=2, dip=.022, stripe=None):
    """A thing on a line. `shape`: rows of (depth, left, right). The hem sags between one peg and the next, every fold starts from a peg and opens going
    down, and what is wet and heavy pulls the middle lower than the corners."""
    rng = np.random.default_rng(seed); w = shape[0][2] - shape[0][1]; n = max(5, int(round(w / .09)) + 1); t = np.linspace(0, 1, n); f, g = rng.uniform(15, 23), rng.uniform(0, 6); deep = shape[-1][0]; P, T = [], []
    away = np.abs(((t * (pegs - 1)) % 1) - .5) * 2      # 1 at a peg, 0 half way between two
    for d, a, b in shape:
        u = a + (b - a) * t; k = d / deep; fold = .62 * np.sin(u * f + g + 1.1 * k) + .38 * np.sin(u * f * 1.9 + g * 2 + .5 * k); wide = .004 + .034 * k ** .7 * (1 - .35 * away * (1 - k))
        low = dip * (1 - away) * (1 - .55 * k) + .018 * k * np.sin(t * 5 + g); c = np.array(tint) * (1 + .20 * fold[:, None] * (.35 + .65 * k)) * (.93 + .07 * k); c = c if stripe is None or not stripe[0] < d < stripe[1] else c * np.array(stripe[2])
        P += [v3(x + q, y - d - l, z + o + .03 * k * k) for q, l, o in zip(u, low, wide * fold)]; T += [(*np.clip(e, .03, .84), .5) for e in c]
    F = [q for r in range(len(shape) - 1) for i in range(n - 1) for m in [r * n + i] for q in ((m, m + n, m + n + 1), (m, m + n + 1, m + 1))]; P = np.array(P); N = np.zeros_like(P)
    for q in F:
        m = np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]])
        for i in q: N[i] += m
    N = np.array([unit(q) for q in N])
    for sg in (1, -1): p.b.add(p.n, "prop", P, N * sg, F if sg > 0 else [q[::-1] for q in F], (0, 0), T, (.95, 0, 0, .1))
    for q in np.linspace(shape[0][1] + .02, shape[0][2] - .02, pegs): p.box((x + q, y + .006, z), (.011, .048, .015), tint=((.55, .42, .28), (.30, .45, .60), (.75, .35, .30))[int(rng.integers(3))], own=0, rough=.8, faces="lrf")
def shirt(k): return [(0, -.20 * k, .20 * k), (.05, -.30 * k, .30 * k), (.16, -.30 * k, .30 * k), (.165, -.19 * k, .19 * k), (.40 * k, -.19 * k, .19 * k), (.58 * k, -.20 * k, .20 * k)]
def leg(a, b): return [(0, a, b), (.25, a, b - .01), (.5, a + .01, b - .02), (.78, a + .015, b - .03)]
def spread(w, h): return [(0, -w / 2, w / 2), (h * .2, -w / 2, w / 2), (h * .65, -w / 2 + .008, w / 2 - .006), (h, -w / 2 + .006, w / 2 - .012)]
LINEN, CREAM, SKY, NAVY, BRICK, SAND, SAGE = (.80, .785, .74), (.76, .71, .61), (.50, .60, .70), (.20, .24, .32), (.58, .28, .23), (.70, .58, .40), (.52, .60, .53)
SOCK = [(0, -.035, .035), (.15, -.035, .035), (.17, -.040, .060), (.23, -.030, .095)]
TOWEL, ROSE, OLIVE, INK, WHITE_ = (.62, .66, .68), (.70, .46, .42), (.38, .40, .30), (.13, .14, .17), (.82, .81, .78)
# what is on the line: (shape, where along it, colour, line: 0 the far one and 1 the near one, pegs, stripe). Nobody hangs what the neighbour hangs: `laundry` sees to it
LOADS = {
    "sheet": [(spread(1.72, .98), -.30, LINEN, 0, 6, (.66, .98, (.80, .88, 1.0))), (spread(.46, .62), 1.00, LINEN, 0, 2, None)],
    "shirts": [(shirt(1.0), -.95, WHITE_, 0, 2, None), (shirt(.95), -.28, NAVY, 0, 2, None), (shirt(1.0), .40, TOWEL, 0, 2, (.20, .28, (.5, .45, .45))), (shirt(.62), .98, SAND, 0, 2, None)],
    "socks": [(SOCK, -.18, INK, 1, 1, None), (SOCK, .02, INK, 1, 1, None), (SOCK, .27, (.52, .20, .18), 1, 1, None)],
    "week": [(leg(-.17, 0), -.98, (.30, .31, .30), 0, 2, None), (leg(-.005, .17), -.98, (.30, .31, .30), 0, 2, None), (shirt(1), -.44, SKY, 0, 2, None), (spread(.40, .62), .06, LINEN, 0, 2, None), (spread(.36, .58), 1.03, BRICK, 0, 2, None), (spread(.5, .5), -.70, CREAM, 1, 2, None)],
    "jeans": [(leg(-.18, -.01), -.75, NAVY, 0, 2, None), (leg(0, .17), -.75, NAVY, 0, 2, None), (leg(-.15, -.01), -.20, (.33, .40, .50), 0, 2, None), (leg(0, .14), -.20, (.33, .40, .50), 0, 2, None), (SOCK, .55, WHITE_, 1, 1, None), (SOCK, .70, WHITE_, 1, 1, None)],
    "kitchen": [(spread(1.05, .80), .55, ROSE, 0, 4, (.10, .70, (1.12, 1.25, 1.25))), (spread(.42, .44), -.42, CREAM, 0, 2, (.08, .14, (.7, .8, 1.0))), (spread(.42, .47), -.98, CREAM, 0, 2, (.08, .14, (1.0, .7, .65)))],
    "small": [(shirt(.48), -.62, (.78, .70, .45), 0, 2, None), (shirt(.45), -.12, SAGE, 0, 2, None), (leg(-.10, .0), .32, SKY, 0, 1, None), (leg(.0, .10), .32, SKY, 0, 1, None), (spread(.30, .34), .80, WHITE_, 0, 2, None)],
    "towels": [(spread(.70, 1.02), -.72, OLIVE, 0, 3, (.84, .90, (1.5, 1.5, 1.6))), (spread(.44, .66), .10, OLIVE, 0, 2, (.52, .57, (1.5, 1.5, 1.6)))],
    "bed": [(spread(1.10, .90), -.72, SKY, 0, 4, None), (spread(1.10, .66), .60, WHITE_, 0, 4, (.0, .12, (.75, .82, .95)))],
}
def washing(kind):
    """Two lines out of a window or over a railing, and on them one of the loads above."""
    def b(p):
        L = 2.6; far, near = .34, .12; seed = sum(map(ord, kind))
        for z in (near, far): p.tube([(q, .12 - .022 * (1 - (q / (L / 2)) ** 2) - .12, z) for q in np.linspace(-L / 2, L / 2, 5)], .003, 3, tint=col("#e5e2d8"), own=0)
        for q in (-L / 2, L / 2): p.tube([(q, 0, near - .10), (q, 0, far + .03)], .008, 3, tint=(.36, .34, .31), own=0, rough=.6, metal=.4)
        for i, (shape, x, tint, line, pegs, stripe) in enumerate(LOADS[kind]): hung(p, shape, x, -.012, near if line else far, tint, seed + 37 * i, pegs, stripe=stripe)
    return b
def airer(p):
    """The folding rack that lives on a balcony, for who has no line: low, on its crossed legs, half of it empty."""
    T = dict(tint=(.72, .72, .70), own=0, rough=.4, metal=.3, grime=.4)
    for x in (-.62, .62): p.tube([(x, 0, -.24), (x, .90, .24)], .010, 4, **T); p.tube([(x, 0, .24), (x, .90, -.24)], .010, 4, **T)
    for z in np.linspace(-.24, .24, 5): p.tube([(-.62, .90, z), (.62, .90, z)], .006, 3, **T)
    for shape, x, z, tint, k in ((spread(.52, .52), -.30, .24, (.50, .60, .70), 1), (shirt(.62), .33, .24, WHITE_, 2), (spread(.34, .40), -.38, .0, ROSE, 3), (SOCK, .10, .12, INK, 4), (SOCK, .22, .12, INK, 5)): hung(p, shape, x, .905, z, tint, 700 + k, 2)
def laundry(S, house, at, yaw, u, y, out, floor=None, kind=None, **k):
    """Somebody has washed. `y`: the height of the rail or of the sill, `out` how far from the wall it stands, `floor`: that of the balcony, where a rack can stand.
    One front in two hangs nothing where the dice would have it; nobody hangs under somebody else's washing, and no load is seen twice on one house or within thirty metres."""
    done = S.__dict__.setdefault("linen", []); q = at(u, y, out)
    if any(h == house and np.linalg.norm(q - p) < 6.5 for h, _, p in done) or sum(h == house for h, *_ in done) >= 3: return
    if kind is None:
        luck = np.abs(np.sin(q @ v3(12.9, 78.2, 37.7)) * 43758.5) % 1
        if luck < .30: return
        free = [n for n in (*LOADS, *(("rack",) if floor is not None else ())) if not any(n == w and (h == house or np.linalg.norm(q - p) < 30) for h, w, p in done)]
        if not free: return
        kind = free[int(luck * 9973) % len(free)]
    done.append((house, kind, q))
    if kind == "rack": S.parts.place("washing_rack", airer, at(u, floor + .01, out - .42), yaw, 1, "#ffffff", .5)
    else: S.parts.place(f"washing_{kind}", washing(kind), q, yaw, 1, "#ffffff", .5)
