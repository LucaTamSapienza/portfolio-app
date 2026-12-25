# What is behind the three shop windows that are open in San Lorenzo: a bakery, a bar, somebody who mends bicycles.
#   blender -b --factory-startup -P tools/blender/volsci/shops.py -- <out.glb>
# Real rooms, three metres deep. Nothing has a texture: colour on the points, and in the second UV set how much of the light
# of the street (v, upside down) and how much of the lamps (u) each point sees, so the storm can take one and leave the other.
import bpy, sys, os, subprocess
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "street"))
from gen.mesh import Bag, UP, v3, unit, srgb2lin
from gen.parts import P, X, Y, Z, col
from gen.campus import bike
OUT = sys.argv[sys.argv.index("--") + 1]; W, H, D, FL = 2.35, 3.0, 3.3, .03; rng = np.random.default_rng(12)
class Room(P):
    """The hole in the wall is W by H, its foot in the middle at the origin, the street towards +Z."""
    def __init__(s, name): super().__init__(Bag(), name); s.lamps = []; s.glow = []; s.panes = []
    def sheet(s, o, u, v, w, h, c, cell=.3): u, v = unit(u), unit(v); s.b.panel(s.n, "prop", v3(*o), u, v, np.linspace(0, w, max(2, round(w / cell) + 1)), np.linspace(0, h, max(2, round(h / cell) + 1)), tint=(*hexc(c), .5), lm=False)
    def shell(s, wall, low, floor, wide=1.46, dado=1.35):
        x0, x1 = -wide, wide; tiles = lambda o, u, n: [s.tiled(o, u, n, dado, low), s.sheet(v3(*o) + Y * dado, u, Y, n, H - dado, wall)]; tiles((x0, 0, -D), X, 2 * wide); tiles((x0, 0, -.24), -Z, D - .24); tiles((x1, 0, -D), Z, D - .24); s.sheet((x0, FL, -.24), X, -Z, 2 * wide, D - .24, floor); s.sheet((x0, H, -D), X, Z, 2 * wide, D - .24, "#d8d2c4"); s.sheet((-W / 2, 0, -.24), -X, Y, wide - W / 2, H, wall); s.sheet((wide, 0, -.24), -X, Y, wide - W / 2, H, wall)
        s.quad((-W / 2, FL - .002, 0), X, -Z, W, .25, tint=hexc(floor))
    def tiled(s, o, u, w, h, c, a=.20):
        """Tiles by hand: no two took the glaze in the same way, and the joints have gone dark."""
        s.sheet(o, u, Y, w, h, np.array(hexc(c)) * .62, .5); n = np.cross(unit(u), Y); nx, ny = max(1, round(w / a)), max(1, round(h / a)); x, y = w / nx, h / ny
        for i in range(nx):
            for j in range(ny): s.quad(v3(*o) + n * .004 + unit(u) * (i * x + .006) + Y * (j * y + .006), u, Y, x - .012, y - .012, tint=np.clip(np.array(hexc(c)) * rng.normal(1, .045), 0, 1))
    def lamp(s, x, y, z, c="#ffe2b0", r=.085, cord=True):
        s.lamps.append(v3(x, y - .03, z)); a = len(s.b.items.get((s.n, "prop"), [])); s.lathe([(0, -.10), (r * .8, -.07), (r, 0), (r * .7, .07), (0, .10)], 10, c=(x, y, z), tint=hexc(c)); s.glow.append(a)
        if cord: s.tube([(x, y + .08, z), (x, H, z)], .006, 4, tint=hexc("#2a2724")); s.lathe([(r * 1.7, .02), (r * .9, .13), (.02, .16)], 10, c=(x, y, z), tint=hexc("#3f5a50"))
    def tube_light(s, x, z, l): a = len(s.b.items.get((s.n, "prop"), [])); s.box((x, H - .12, z), (l, .05, .05), tint=hexc("#f4f8ff"), faces="udlrfb"); s.glow.append(a); s.box((x, H - .07, z), (l + .1, .05, .10), tint=hexc("#c9c9c4")); [s.lamps.append(v3(x + q * l, H - .20, z)) for q in (-.3, .3)]
    def pane(s, x0, x1, y0, y1, z): s.panes.append([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
def hexc(h): return tuple(int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)) if isinstance(h, str) else tuple(h)
def frame(r, x0, x1, y0, y1, c, z=-.17, t=.055, faces="udlrfb"):
    for x in (x0 + t / 2, x1 - t / 2): r.box((x, (y0 + y1) / 2, z), (t, y1 - y0, .06), tint=hexc(c), faces="lrfb")
    for y in (y0 + t / 2, y1 - t / 2): r.box(((x0 + x1) / 2, y, z), (x1 - x0 - 2 * t, t, .06), tint=hexc(c), faces="udfb")
def leafdoor(r, hx, side, w, h, angle, c, z=-.17):
    """A glazed door left open towards the room, hinged at hx."""
    a = np.radians(angle); U = v3(np.cos(a) * -side, 0, -np.sin(a)); N = np.cross(U, Y); o = v3(hx, FL, z); rot = (U, Y, N); B = lambda u, y, s: r.box(o + U * u + Y * y, s, tint=hexc(c), faces="udlrfb", rot=rot)
    B(.035, h / 2, (.07, h, .045)); B(w - .035, h / 2, (.07, h, .045)); B(w / 2, .17, (w - .14, .34, .045)); B(w / 2, h - .045, (w - .14, .09, .045)); B(w / 2, 1.02, (w - .14, .05, .03)); q = [o + U * .07 + Y * .34, o + U * (w - .07) + Y * .34, o + U * (w - .07) + Y * (h - .09), o + U * .07 + Y * (h - .09)]; r.panes.append([tuple(k) for k in q])
CRUST = np.array([(.72, .46, .20), (.62, .36, .14), (.50, .27, .10), (.78, .55, .28)])
def loaf(r, c, l, w, h, yaw=0, cuts=3, tone=None, n=(9, 7), flour=.25):
    """A loaf is a stone that was soft: darker on the ridge, pale where the blade went, flour on its shoulders."""
    a, b = n; t = np.linspace(-1, 1, a); q = np.linspace(0, np.pi, b); Pp, C = [], []; base = CRUST[rng.integers(4)] if tone is None else np.array(tone); k = rng.uniform(.8, 1.12); ph = rng.uniform(0, 6)
    for i in t:
        s = np.sqrt(max(0, 1 - abs(i) ** 2.6)); 
        for g in q: x, y = -np.cos(g) * s * w / 2 * (1 + .06 * np.sin(i * 7 + ph)), np.sin(g) * (.35 + .65 * s) * h * (s > .02); Pp.append((i * l / 2, y, x)); cut = cuts and np.sin((i * cuts + .3 * np.cos(g)) * np.pi) > .80 and .5 < g < 2.6; C.append(np.clip(np.array((.86, .68, .42)) if cut else base * k * (1.08 - .35 * np.sin(g) ** 4) + flour * max(0, np.sin(g) - .5) * rng.random() * .5, 0, .9))
    F = [f for i in range(a - 1) for j in range(b - 1) for f in ((i * b + j, i * b + j + 1, (i + 1) * b + j + 1), (i * b + j, (i + 1) * b + j + 1, (i + 1) * b + j))]; Pp = np.array(Pp); cs, sn = np.cos(yaw), np.sin(yaw); R = np.array([[cs, 0, sn], [0, 1, 0], [-sn, 0, cs]]); N = Pp / np.array([l / 2, h, w / 2]) ** 2; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]; g = np.cross(Pp[F[len(F) // 2][1]] - Pp[F[len(F) // 2][0]], Pp[F[len(F) // 2][2]] - Pp[F[len(F) // 2][0]]); F = F if g @ N[F[len(F) // 2][0]] > 0 else [f[::-1] for f in F]
    r.b.add(r.n, "prop", Pp @ R.T + v3(*c), N @ R.T, F, (0, 0), np.column_stack([C, np.full(len(C), .5)]))
def slab(r, c, l, w, tone=(.80, .58, .28), h=.035, red=0.0):
    """Pizza by the metre: dimples, blisters, one side always more cooked than the other."""
    a, b = 16, 8; us, vs = np.linspace(-1, 1, a), np.linspace(-1, 1, b); A, B = np.meshgrid(us, vs); e = np.clip(np.minimum(1 - np.abs(A), 1 - np.abs(B)) / .12, 0, 1); hh = h * (.35 + .65 * e) + rng.normal(0, .005, A.shape) * e; Pp = np.stack([A * l / 2, hh, B * w / 2], 2).reshape(-1, 3); dark = rng.random(A.shape); C = np.array(tone) * (1.05 - .55 * (dark > .8) * rng.random(A.shape) - .25 * (1 - e))[..., None]
    if red: C = np.where((e > .6)[..., None], np.array((.62, .16, .06)) * (1 + .5 * rng.random(A.shape))[..., None] * red + C * (1 - red), C)
    F = [f for j in range(b - 1) for i in range(a - 1) for f in ((j * a + i, (j + 1) * a + i, (j + 1) * a + i + 1), (j * a + i, (j + 1) * a + i + 1, j * a + i + 1))]; r.b.add(r.n, "prop", Pp + v3(*c), Y, F, (0, 0), np.column_stack([np.clip(C.reshape(-1, 3), 0, .9), np.full(a * b, .5)]))
def basket(r, c, w, d, h): 
    for k in range(4): y = h * (k + .5) / 4; t = .9 + .1 * k / 3; r.box((c[0], c[1] + y, c[2] + d / 2 * t), (w * t, h / 4 - .006, .014), tint=np.array(hexc("#9c7440")) * rng.uniform(.8, 1.1), faces="udf"); [r.box((c[0] + sx * w / 2 * t, c[1] + y, c[2]), (.014, h / 4 - .006, d * t), tint=np.array(hexc("#9c7440")) * rng.uniform(.8, 1.1), faces="udlr") for sx in (-1, 1)]
    r.quad((c[0] - w / 2, c[1] + h * .5, c[2] + d / 2), X, -Z, w, d, tint=hexc("#5a3f22"))

def forno():
    r = Room("forno"); r.shell("#c2b08f", "#c4bba6", "#7d6e5b"); wood = "#6b4a2e"; dx = .30      # window on the left, door on the right
    r.box((-.44, .30, -.17), (1.47, .54, .10), tint=hexc("#4e3524"), faces="udf"); r.box((-.44, .30, -.118), (1.25, .36, .02), tint=hexc("#5a3e2b"), bevel=.01); frame(r, -W / 2, dx, .57, 2.62, wood); frame(r, dx, W / 2, FL, 2.62, wood); r.pane(-W / 2 + .05, dx - .05, .62, 2.56, -.17); leafdoor(r, W / 2 - .06, 1, .76, 2.5, 74, wood)
    r.box((-.44, .60, -.46), (1.42, .03, .52), tint=hexc("#c9c2b2"), faces="udf"); r.box((-.44, 1.16, -.52), (1.38, .02, .34), tint=hexc("#a8c0b8"), faces="udf"); [r.box((x, .89, -.52), (.02, .55, .02), tint=hexc("#b9b5aa")) for x in (-1.10, .22)]      # the sill, and a shelf of glass
    basket(r, (-.86, .615, -.44), .46, .34, .13); [loaf(r, (-.86 + a, .70 + b, -.44 + c), .30, .17, .12, y, 3) for a, b, c, y in ((-.08, 0, .06, .3), (.10, .0, -.02, 1.2), (-.02, .08, -.02, -.5))]; slab(r, (-.10, .625, -.42), .52, .24, (.82, .62, .34)); slab(r, (-.13, .655, -.45), .46, .22, (.78, .55, .26)); [loaf(r, (.12 - k * .10, .615, -.62), .10, .09, .065, k, 0, flour=.4) for k in range(3)]
    [loaf(r, (-.92 + k * .13, 1.17, -.50 + rng.uniform(-.03, .03)), .11, .10, .07, rng.uniform(0, 3), 1, flour=.35) for k in range(4)]; [r.lathe([(0, 0), (.055, 0), (.06, .09), (.05, .10), (0, .11)], 9, c=(-.20 + k * .15, 1.17, -.52), tint=c) for k, c in enumerate([(.55, .30, .13), (.80, .62, .33)])]
    z = -2.05; r.box((-.42, .52, z), (2.0, .98, .60), tint=hexc("#cdc4b0"), faces="udlrf"); r.box((-.42, .30, z + .305), (1.9, .42, .02), tint=hexc("#8a5f3a"), bevel=.008); r.box((-.42, 1.035, z), (2.06, .05, .70), tint=hexc("#d9d5c9"), faces="udlrf")      # counter
    for x, l, red in ((-1.12, .50, 0), (-.56, .50, .85), (-.04, .44, 0)): r.box((x, 1.07, z + .02), (l + .06, .02, .40), tint=hexc("#4a4a48")); slab(r, (x, 1.08, z + .02), l, .34, red=red)
    r.box((.38, 1.17, z), (.26, .24, .30), tint=hexc("#d8d6cf"), bevel=.02); r.box((.38, 1.33, z + .02), (.22, .10, .03), tint=hexc("#2c332f"))      # scales
    for x in (-1.40, -.46, .48, 1.42): r.box((x, 1.5, -3.08), (.05, 2.2, .40), tint=hexc(wood), faces="lrf")
    for y in (1.12, 1.52, 1.92, 2.32):      # bread stands in groups, and by noon half of it has gone
        r.box((0, y, -3.08), (2.84, .03, .40), tint=hexc(wood), faces="udf"); r.box((0, y + .06, -2.89), (2.84, .025, .015), tint=hexc(wood))
        for b0 in (-1.36, -.42, .52):
            kind = rng.integers(5)
            if kind == 0 and y > 1.2: continue
            m = int(rng.integers(2, 6)); s = b0 + rng.uniform(.03, .20)
            for k in range(m):
                if kind == 1: loaf(r, (s + .10 + k * .19, y + .015, -3.02), .32, .17, .13, 1.45 + rng.normal(0, .08), 3)
                elif kind == 2: loaf(r, (s + .13 + k * .25, y + .015, -3.05), .24, .24, .14, rng.uniform(0, 3), 2, flour=.5)
                elif kind == 3: k < 3 and [loaf(r, (s + .20 + k * .33, y + .015 + j * .08, -3.04), .30, .13, .09, rng.normal(0, .06), 4) for j in range(2 if k < 2 else 1)]
                else: [loaf(r, (s + .06 + k * .13, y + .015 + j * .06, -3.0 - .06 * j), .11, .11, .07, rng.uniform(0, 3), 1, flour=.4, n=(7, 6)) for j in range(1 + (k % 2))]
                if s + .3 + k * .25 > b0 + .84: break
    r.box((1.20, .55, -1.2), (.50, 1.05, .9), tint=hexc("#a9aaa4"), bevel=.02); r.box((.94, .55, -1.2), (.02, .9, .8), tint=hexc("#1f2a2c")); board(r, 1.45, 1.62, -2.15, .95, .70, 9); r.sheet((1.45, 1.55, -1.45), Z, Y, .62, .8, "#7d6a4c"); r.lamp(-.75, 2.18, -1.85); r.lamp(.45, 2.18, -1.85); r.lamps.append(v3(-.4, 2.4, -.75)); return r
def board(r, x, y, z, w, h, lines):
    """Prices in chalk on a slate, on the wall to the right: from the saddle they are only lines, and they only have to be."""
    r.box((x, y + h / 2, z), (.03, h + .07, w + .07), tint=hexc("#6b4a2e"), faces="udlf"); r.box((x - .018, y + h / 2, z), (.004, h, w), tint=hexc("#262b28"), faces="l")
    for k in range(lines): q = y + h - .07 - k * (h - .1) / lines; l = rng.uniform(.30, .62) * w; r.box((x - .022, q, z - w / 2 + .06 + l / 2), (.002, .022, l), tint=hexc("#cfcbbd"), faces="l"); r.box((x - .022, q, z + w / 2 - .09), (.002, .022, .09), tint=hexc("#e2c98a"), faces="l")
def bar():
    r = Room("bar"); r.shell("#a98458", "#5a3f2c", "#6d5c4c"); al = "#8d7a55"; dx = -.36
    r.box((.41, .27, -.17), (1.48, .48, .08), tint=hexc("#5b3a2a"), faces="udf"); frame(r, dx, W / 2, .50, 2.62, al, t=.05); frame(r, -W / 2, dx, FL, 2.62, al, t=.05); r.pane(dx + .05, W / 2 - .05, .55, 2.57, -.17); leafdoor(r, -W / 2 + .05, -1, .72, 2.5, 80, al); r.box((.41, 1.05, -.30), (1.4, .035, .28), tint=hexc("#7c5636"))
    [r.lathe([(0, 0), (.03, 0), (.035, .06), (.036, .075), (0, .075)], 8, c=(x, 1.07, -.28), tint=hexc("#e6e1d4")) for x in (.05, .16)]; r.box((.75, 1.075, -.29), (.30, .012, .21), tint=hexc("#cfc8b4"))      # yesterday's paper
    x, z0, z1 = .95, -2.9, -.85; r.box((x, .55, (z0 + z1) / 2), (.62, 1.04, z1 - z0), tint=hexc("#6e4a33"), faces="udlrf"); r.box((x - .02, 1.09, (z0 + z1) / 2), (.74, .05, z1 - z0 + .08), tint=hexc("#c9c4b8"), faces="udlrf"); r.box((x - .33, .18, (z0 + z1) / 2), (.05, .03, z1 - z0), tint=hexc("#a8976a"))
    m = (x + .06, 1.12, -1.65); r.box((m[0], m[1] + .20, m[2]), (.46, .32, .74), tint=hexc("#b8b9b6"), bevel=.03); r.box((m[0] - .02, m[1] + .40, m[2]), (.50, .07, .78), tint=hexc("#a3312a"), bevel=.02); [r.tube([(m[0] - .24, m[1] + .17, m[2] + q), (m[0] - .40, m[1] + .15, m[2] + q)], .016, 6, tint=hexc("#2a2725")) for q in (-.18, .18)]; [r.lathe([(0, 0), (.032, 0), (.04, .055), (0, .055)], 8, c=(m[0] - .13 + .09 * (k % 3), m[1] + .435, m[2] - .28 + .09 * (k // 3)), tint=hexc("#ece8dc")) for k in range(14)]
    r.box((x, 1.24, -1.0), (.44, .30, .22), tint=hexc("#cfd3cf"), faces="udlrf"); [loaf(r, (x - .1 + .11 * k, 1.12, -.93), .12, .07, .05, .3 * k, 0, (.70, .42, .16), (7, 5), .1) for k in range(3)]
    r.sheet((1.0 - .2, 1.35, -3.22), X, Y, 1.2, 1.35, "#54636a"); glassy = ["#2f5a3c", "#6d3a1c", "#b98a3a", "#7f8f92", "#5a1f22", "#c9c3a8", "#24403a"]
    for y in (1.38, 1.76, 2.14):
        r.box((.34, y, -3.10), (2.2, .025, .24), tint=hexc("#7c5636"), faces="udf"); q = -.70
        while q < 1.34:
            c, k = glassy[rng.integers(7)], int(rng.integers(1, 5)); hh = rng.uniform(.19, .25)
            for j in range(k): r.lathe([(0, 0), (.034, 0), (.034, hh * .62), (.013, hh * .8), (.013, hh), (0, hh)], 7, c=(q, y + .013, -3.08 + rng.normal(0, .012)), tint=np.array(hexc(c)) * rng.uniform(.85, 1.1)); r.box((q, y + .013 + hh * .32, -3.044), (.045, hh * .26, .004), tint=hexc("#d9cfb4") if k % 2 else hexc("#a33a2e"), faces="f"); q += .078
            q += rng.uniform(.04, .28)
    for y in (1.62, 2.0):      # and the good ones along the counter, where the street can see them
        r.box((1.34, y, -1.95), (.22, .025, 1.7), tint=hexc("#7c5636"), faces="udlb"); q = -2.72
        while q < -1.2:
            c, k = glassy[rng.integers(7)], int(rng.integers(1, 4)); hh = rng.uniform(.19, .26)
            for j in range(k): r.lathe([(0, 0), (.034, 0), (.034, hh * .62), (.013, hh * .8), (.013, hh), (0, hh)], 7, c=(1.33 + rng.normal(0, .012), y + .013, q), tint=np.array(hexc(c)) * rng.uniform(.85, 1.1)); r.box((1.294, y + .013 + hh * .32, q), (.004, hh * .26, .045), tint=hexc("#d9cfb4") if k % 2 else hexc("#a33a2e"), faces="l"); q += .078
            q += rng.uniform(.05, .26)
    r.box((-1.10, .95, -2.7), (.70, 1.85, .60), tint=hexc("#b9b8b2"), bevel=.02); r.box((-.74, 1.0, -2.7), (.02, 1.45, .48), tint=hexc("#27343a")); [r.box((-.725, .5 + k * .33, -2.7 + j * .11), (.01, .20, .07), tint=hexc(glassy[(k * 3 + j) % 7])) for k in range(4) for j in (-1, 0, 1)]
    for zz in (-1.15, -1.75, -2.35): r.lathe([(.16, .72), (.165, .75), (0, .76)], 12, c=(.35, 0, zz), tint=hexc("#7a2f26")); r.tube([(.35, FL, zz), (.35, .74, zz)], .02, 6, tint=hexc("#8f8f8a")); r.lathe([(.17, .0), (.15, .02), (.02, .04)], 12, c=(.35, FL, zz), tint=hexc("#8f8f8a"))
    r.box((-1.445, 1.75, -1.5), (.02, .62, .46), tint=hexc("#d8cfb8")); r.box((-1.43, 1.78, -1.5), (.01, .42, .36), tint=hexc("#4d6a78")); [r.lamp(.55, 2.12, zz, "#ffd79a", .075) for zz in (-1.2, -2.3)]; r.lamps.append(v3(-1.0, 2.3, -1.6)); return r
def bici():
    r = Room("bici"); r.shell("#35322b", "#2d3532", "#2d2a25", 1.62, 1.2); st = "#29312e"; dx = .38      # pale walls a step from the street came out as a white sheet: grease and thirty years of tyres made them dark
    r.box((-.40, .24, -.17), (1.56, .42, .08), tint=hexc("#3c4541"), faces="udf"); frame(r, -W / 2, dx, .45, 2.62, st, t=.05); frame(r, dx, W / 2, FL, 2.62, st, t=.05); r.pane(-W / 2 + .05, dx - .05, .50, 2.57, -.17); leafdoor(r, W / 2 - .05, 1, .70, 2.5, 78, st); r.box((-.40, .47, -.50), (1.50, .05, .60), tint=hexc("#4f4334"), faces="udf")
    r.box((.42, .45, -2.85), (2.2, .86, .62), tint=hexc("#5a4632"), faces="udlrf"); r.box((.42, .90, -2.85), (2.3, .05, .70), tint=hexc("#7a5f42")); r.sheet((-.6, 1.15, -3.27), X, Y, 2.1, 1.15, "#a98a5a", .4)
    for k in range(26): x, y = -.46 + (k % 9) * .225 + rng.normal(0, .02), 1.35 + (k // 9) * .32; l = rng.uniform(.12, .24); r.box((x, y + .05, -3.24), (.022, l, .02), tint=hexc(["#a9aaa6", "#8f3a2c", "#3d5a78", "#a9aaa6"][k % 4])); k % 3 == 0 and r.box((x, y + .05 + l / 2, -3.24), (.06, .035, .02), tint=hexc("#9a9b97"))
    for k in range(9): r.box((-.55 + k * .24 + rng.uniform(-.03, .03), .925 + .05, -2.80 + rng.uniform(-.15, .15)), (rng.uniform(.06, .2), .10, .12), tint=hexc(["#8a3b2f", "#c2a24a", "#3b4f5c", "#7f7a6e", "#2c2b29"][k % 5]), faces="udlrf")
    ring = lambda c, R, t, n=22, ax=(X, Y): [v3(*c) + v3(*ax[0]) * np.cos(a) * t + v3(*ax[1]) * np.sin(a) * t for a in np.linspace(0, 2 * np.pi, n + 1)]
    for k in range(7): z = -.75 - k * .24; R = .335 if k % 3 else .30; r.tube(ring((-1.50 + .02 * (k % 2), 2.15 + .05 * (k % 2), z), 0, R, 20, (Z, Y)), .019, 5, tint=hexc("#1d1c1b"))      # tyres on a rail
    for k in range(2): z = -2.2 - k * .5; c = (1.54, 1.95, z); r.tube(ring(c, 0, .31, 20, (Z, Y)), .012, 5, tint=hexc("#a9a9a4")); [r.tube([v3(*c), v3(*c) + (Z * np.cos(a) + Y * np.sin(a)) * .3], .003, 3, tint=hexc("#8f8f8c")) for a in np.linspace(0, 2 * np.pi, 13)[:-1]]
    for kind, c, yaw, lift, tint in ((0, (-.36, 0, -.50), np.pi / 2 - .06, .495, "#b8402f"), (1, (-.30, 0, -.86), -np.pi / 2 + .10, 1.42, "#c9b04a"), (1, (1.12, 0, -1.95), -.12, FL, "#3f7488"), (0, (1.46, 0, -1.02), .02, 1.05, "#8f8a78")):      # one stands in the window, one hangs behind it: side on, that is how a bicycle is recognised
        q = P(Bag(), "b"); bike(kind)(q); cs, sn = np.cos(yaw), np.sin(yaw); R = np.array([[cs, 0, sn], [0, 1, 0], [-sn, 0, cs]])
        for it in q.b.items[("b", "prop")]: own = it[5][:, 2:3]; r.b.add(r.n, "prop", it[0] @ R.T + v3(c[0], lift, c[2]), it[1] @ R.T, it[2], (0, 0), np.column_stack([it[4][:, :3] * (1 - own) + it[4][:, :3] * np.array(hexc(tint)) * own, np.full(len(it[0]), .5)]))
    for x, z in ((-.72, -.84), (.14, -.88)): r.tube([(x, 2.0, z), (x, H, z)], .008, 4, tint=hexc("#3a3835"))
    r.tube_light(-.3, -1.7, 1.2); r.lamps.append(v3(0, 2.4, -.9)); return r

def light(r):
    """What each point sees of the street through the hole, and of the lamps."""
    it = list(r.b.items[(r.n, "prop")]); own = np.concatenate([np.full(len(q[0]), k in r.glow) for k, q in enumerate(it)]); k = np.cumsum([0] + [len(q[0]) for q in it]); V, N, F, T = np.vstack([q[0] for q in it]), np.vstack([q[1] for q in it]), np.vstack([q[2] + o for q, o in zip(it, k)]), np.vstack([q[4][:, :3] for q in it]); lampf = np.array([own[f[0]] for f in F]); tree = BVHTree.FromPolygons([Vector(v) for v in V], F[~lampf].tolist()); d = rng.normal(size=(56, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; day, lamp = np.zeros(len(V)), np.zeros(len(V)); T_ = np.maximum(np.linalg.norm(N, axis=1), 1e-9); N = N / T_[:, None]
    for i in range(len(V)):
        n = N[i]; o = V[i] + n * .008
        if own[i]: lamp[i] = 1e3; continue
        q = np.where((d @ n)[:, None] < 0, -d, d); w = q @ n; open_ = q[:, 2] > .02; t = np.where(open_, (.02 - o[2]) / np.where(open_, q[:, 2], 1), 0); hit = o + q * t[:, None]; through = open_ & (np.abs(hit[:, 0]) < W / 2) & (hit[:, 1] > 0) & (hit[:, 1] < H - .35) if o[2] < .02 else q[:, 1] > -.1
        for j in np.nonzero(through)[0]: day[i] += w[j] * (.55 + .45 * max(0, q[j, 1])) * (tree.ray_cast(Vector(o), Vector(q[j]), float(min(t[j], 9) if o[2] < .02 else 9))[0] is None)
        day[i] /= w.sum()
        for s in r.lamps: e = s - o; l = np.linalg.norm(e); e /= l; a = max(0, e @ n); a > 0 and tree.ray_cast(Vector(o), Vector(e), l - .02)[0] is None and lamp.__setitem__(i, lamp[i] + a / (l * l + .12))
    day = day + .035 * np.clip(1 + V[:, 2] / D, 0, 1); lamp = np.where(own, 1e3, lamp / len(r.lamps) + .10); x, y, z = V.T; age = .5 * np.sin(x * 2.9 + z * 2.1 + 1) * np.sin(y * 2.6 - z * 1.7) + .3 * np.sin(x * 7.3 - y * 5.1 + z * 6.1) + .2 * np.sin(y * 13 + x * 11 + z * 9); T = np.clip(T * (.93 + .11 * age - .16 * np.exp(-np.maximum(y, 0) / .22) - .10 * np.exp(-np.maximum(H - y, 0) / .30))[:, None], 0, 1)      # walls that people lean on, and a ceiling over an oven
    return V, N, F, T, day, lamp
S = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; mat, glass = bpy.data.materials.new("shop"), bpy.data.materials.new("glass")
def make(name, V, F, T, uv, m, N=None):
    me = bpy.data.meshes.new(name); me.from_pydata([(v[0], -v[2], v[1]) for v in V], [], [list(map(int, f)) for f in F]); me.update(); idx = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", idx); a, b = me.uv_layers.new(name="UVMap"), me.uv_layers.new(name="light"); a.data.foreach_set("uv", np.zeros(len(idx) * 2)); b.data.foreach_set("uv", uv[idx].astype("f4").ravel()); ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[T, np.ones(len(T))].astype("f4").ravel()); me.color_attributes.active_color = ca; me.materials.append(m)
    if N is not None: me.shade_smooth(); me.normals_split_custom_set_from_vertices([(n[0], -n[2], n[1]) for n in N])
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
for f in (forno, bar, bici):
    r = f(); V, N, F, T, day, lamp = light(r); FULL = .55; uv = np.stack([np.clip(lamp / FULL, 0, 1) ** .5, 1 - np.clip(day / .6, 0, 1)], 1); print(r.n, len(F), "triangles, street", np.percentile(day, [10, 50, 90]).round(3), "lamps", np.percentile(lamp, [10, 50, 90]).round(3)); make(r.n, V, F, np.clip(srgb2lin(T), .02, .85), np.stack([uv[:, 0], 1 - uv[:, 1]], 1) * [1, 1], mat, N); G = np.vstack([np.array(p) for p in r.panes]); make(r.n + "_glass", G, [t for k in range(len(r.panes)) for t in ((4 * k, 4 * k + 1, 4 * k + 2), (4 * k, 4 * k + 2, 4 * k + 3))], np.ones((len(G), 3)), np.zeros((len(G), 2)), glass)
raw = OUT + ".raw.glb"; bpy.ops.export_scene.gltf(filepath=raw, export_format="GLB", export_yup=True, export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_active_vertex_color_when_no_material=True); q = subprocess.run(["npx", "-y", "gltfpack@0.24", "-i", raw, "-o", OUT, "-kn", "-km", "-kv", "-cc", "-vpf", "-vtf"], capture_output=True, text=True); os.remove(raw); print(q.stdout[-200:], q.stderr[-300:], os.path.getsize(OUT) // 1024, "KB")
