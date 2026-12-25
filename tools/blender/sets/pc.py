"""A gaming computer of 2016, without a brand: every piece faces +Z, right is the front of the case.
Pieces are born in the place they have in the finished machine; the room says where they wait on the bench."""
import math, random
import pc_plan as P
from kit import *
ART = ROOT / os.environ.get("ROOM_WORK", ".lavoro/tmp/interni") / "art"
MM = .001; X0, Y0, Z0 = -.222, .148, -.0664      # bottom left corner of the board in the case, and the face of its lacquer
def art(n): return lambda k: ART / f"{n}_{k}.png"

def matter():
    b, g = art("board"), art("card"); k = dict(dirt=.35, dust=.10, uneven=.04, reach=.004)
    return dict(
        pcb=picture("pcb", b("c"), height=b("h"), bump=.0003, rough_map=b("r"), metal_map=b("m"), **k), card=picture("card", g("c"), height=g("h"), bump=.0003, rough_map=g("r"), metal_map=g("m"), **k), fibre=plain("fibre", "#3b3a30", .7, **k),
        black=plain("slot_black", "#141517", .42, grain=.00005, grain_scale=1500, **k), grey=plain("slot_grey", "#4b4d50", .45, **k), red=plain("slot_red", "#7e1512", .42, **k), white=plain("nylon", "#c9c4b4", .5, **k), gold=plain("gold", "#c79a4a", .28, 1.0, **k), tin=plain("tin", "#b9b9b6", .34, 1.0, **k), steel=plain("steel", "#a5a7a8", .32, 1.0, scratch=.3, **k), copper=plain("copper", "#b06a44", .25, 1.0, **k),
        fins=plain("fins", "#6f7275", .55, 1.0, grain=.00003, grain_scale=900, **k), alu=plain("alu", "#b4b6b8", .38, 1.0, grain=.00003, grain_scale=900, **k), dark=plain("anodised", "#232528", .42, 1.0, edge=dict(c="#8a8c90", r=.0006), grain=.00003, grain_scale=1800, **k), brush=plain("anodised_red", "#8c1712", .36, 1.0, edge=dict(c="#c9a19a", r=.0006), **k), chip=plain("epoxy", "#1b1b1c", .55, grain=.00004, grain_scale=2600, **k), ferrite=plain("ferrite", "#4a4b4d", .62, grain=.00008, grain_scale=1200, **k), tan=plain("ceramic", "#8c7350", .5, **k), resist=plain("resistor", "#101012", .3, **k), can=plain("can", "#c2c3c4", .22, 1.0, **k), purple=plain("can_mark", "#2d2a45", .4, **k),
        coat=plain("powder", "#1c1d1f", .56, edge=dict(c="#77797c", r=.0008), grain=.00006, grain_scale=1300, dirt=.6, dust=.35, uneven=.1), zinc=surface("galvanised", "concrete_floor_worn_001", .35, tint="#a4a8ab", mix=1, gain=1.9, rough=.62, bump=0, metal=.5, dirt=.6, dust=.3, uneven=.18), plastic=plain("abs", "#161719", .38, grain=.00004, grain_scale=1100, dirt=.4, dust=.3, uneven=.06), gloss=plain("abs_gloss", "#0f1012", .12, dirt=.3, dust=.45), fan=plain("fan", "#1b1c1f", .34, dirt=.5, dust=.35), blade=plain("blade", "#2a2c30", .3, dirt=.4, dust=.4), rubber=plain("rubber", "#121212", .8, dirt=.3, dust=.4), wire=plain("sleeve", "#17181a", .62, dust=.2), wire_y=plain("wire_yellow", "#b98a1c", .45), wire_o=plain("wire_orange", "#b4561d", .45), wire_r=plain("wire_red", "#8f1c18", .45), paper=plain("sticker", "#b9bab8", .5, dirt=.2, dust=.1), led=glow("light_led", "#a8d4ff"), key=glow("light_power", "#a8d4ff"))

def fan(size, thick, m, blades=9, dome=.38, frame=None, square=True):
    """Frame facing +Z around the origin, and its blades as another object with the pin in the middle."""
    r = size / 2; f = Solid("fan_frame"); inner = r * .955
    if square:
        out = rect(-r, -r, r, r, size * .06, 3); hole = ring(0, 0, inner, 32); c = r * .875
        for z in (thick / 2, -thick / 2 + .004): f.plate(out, frame or m["fan"], .004, [hole] + [ring(sx * c, sy * c, size * .018, 8) for sx in (-1, 1) for sy in (-1, 1)], to=lambda x, y, q, z=z: (x, y, z + q))
        f.lathe([(inner, -thick / 2), (inner, thick / 2)][::-1], frame or m["fan"], 32, axis="z", cap=False); f.lathe([(inner + .0016, -thick / 2 + .003), (inner + .0016, thick / 2 - .003)], frame or m["fan"], 32, axis="z", cap=False)
    for i in range(4 if square else 3): a = TAU * i / (4 if square else 3) + .5; f.box((math.cos(a) * r * .62, math.sin(a) * r * .62, -thick / 2 + .003), (r * .7, .004, .005), frame or m["fan"], rot=(0, 0, a))
    f.cyl((0, 0, -thick / 2 + .004), r * dome, .006, frame or m["fan"], 24, "z")
    b = Solid("fan"); h = r * dome; t = thick * .36; b.lathe([(h, -t), (h, t * .72), (h * .94, t * .95), (h * .7, t), (0, t)], m["blade"], 32, axis="z"); b.cyl((0, 0, t + .0002), h * .62, .0004, m["paper"], 24, "z")
    for i in range(blades):
        a0 = TAU * i / blades
        def fn(u, v, s_=0): rad = h * .97 + (inner * .965 - h * .97) * v; sweep = .32 * v; w = TAU / blades * (.94 + .1 * v); a = a0 + w * (u - .5) + sweep; pitch = math.tan(.72 - .3 * v) * rad * w * (u - .5) * .8; return rad * math.cos(a), rad * math.sin(a), max(-t, min(t, -pitch * .9 + .0025 * math.sin(math.pi * u))) + s_
        b.sheet(fn, 5, 4, m["blade"], uv=False); b.sheet(lambda u, v: fn(1 - u, v, -.0011), 5, 4, m["blade"], uv=False)
    return f, b

def motherboard(m):
    s = Solid("part_board"); w, h = P.W * MM, P.H * MM; U = lambda x, y: (x / P.W, y / P.H); q = lambda x, y, z: (x * MM, y * MM, z * MM)
    pts = [(0, 0), (w, 0), (w, h), (0, h)]; s.raw([(x, y, 0) for x, y in pts], [(0, 1, 2, 3)], m["pcb"], False, [(0, 0), (1, 0), (1, 1), (0, 1)]); s.raw([(x, y, -.0016) for x, y in pts], [(3, 2, 1, 0)], m["fibre"], False); s.raw([(x, y, z) for z in (0, -.0016) for x, y in pts], [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)], m["fibre"], False)
    for x, y in P.HOLES: s.lathe([(3.4 * MM, 0), (3.4 * MM, .0006), (2.9 * MM, .0018), (1.2 * MM, .0021), (0, .0016)], m["steel"], 12, q(x, y, 0), "z")
    cx, cy = P.SOCKET[:2]       # the socket: steel frame, lever, the lid of the processor
    s.plate([((cx + a) * MM, (cy + b) * MM) for a, b in rect(-26, -30, 26, 30, 3)], m["steel"], .0012, [[((cx + a) * MM, (cy + b) * MM) for a, b in rect(-17, -18, 17, 18, 2)]], to=lambda x, y, z: (x, y, z + .0056)); s.box(q(cx, cy, 2.2), (.046, .05, .0044), m["black"], .0006); s.box(q(cx, cy, 5.2), (.031, .031, .003), m["tin"], .0012, seg=2); s.tube(bend([q(cx + 29, cy + 31, 3), q(cx + 29, cy - 30, 5), q(cx + 33, cy - 33, 6)], .003, 3), .0009, m["steel"], 6)
    for i, (x, y, l) in enumerate(P.DIMM):
        c = m["black"] if i % 2 == 0 else m["red"]
        for a in (0.9, 6.1): s.box(q(x + a, y + l / 2, 4.2), (.0018, l * MM, .0084), c, .0003)
        s.box(q(x + 3.5, y + l / 2, 1.5), (.0036, l * MM, .003), c); s.box(q(x + 3.5, y + l * .46, 4), (.004, .003, .0076), c)
        for e in (-1, 1): s.box(q(x + 3.5, y + l / 2 + e * (l / 2 + 2.6), 7), (.007, .0055, .014), m["white"] if i % 2 else m["grey"], .0008, rot=(e * -.12, 0, 0))
    for k, x, y in P.SLOTS:
        l = P.SLOT_L[k]; c = m["red"] if y == 105 else m["black"]
        for a in (-2.9, 2.9): s.box(q(x + l / 2, y + a, 5.5), (l * MM, .0017, .011), c, .0003)
        s.box(q(x + l / 2, y, 2), (l * MM, .0045, .004), c); s.box(q(x + 12.5, y, 5.4), (.0018, .006, .0106), c)
        for e in (0, l): s.box(q(x + e, y, 5.5), (.002, .0075, .011), c, .0003)
        if k == "x16": s.box(q(x + l + 5, y, 6), (.008, .005, .011), c, .0008)
    for n, x, y, a, b in P.SINKS:
        if n == "hub":
            s.box(q(x, y, 5), (a * MM, b * MM, .006), m["dark"], .0012, seg=2)
            for i in range(9): s.box(q(x - 21 + i * 5.2, y + (6 if i > 4 else 0), 9.5), (.0032, (b - 4 - (12 if i > 4 else 0)) * MM, .004), m["dark"], .0004)
            s.box(q(x + 11, y - 17, 8.4), (.022, .009, .0012), m["brush"], .0004)
        else:
            up = b > a; L_, n_ = (b, 11) if up else (a, 12); s.box(q(x, y, 4), (a * MM, b * MM, .007), m["dark"], .001)
            for i in range(n_): t = -L_ / 2 + 3 + i * (L_ - 6) / (n_ - 1); s.box(q(x + (0 if up else t), y + (t if up else 0), 14 + (i % 2) * 2), ((a - 1) * MM if up else .0026, .0026 if up else (b - 1) * MM, .02), m["dark"], .0004)
            s.box(q(x, y, 27), ((a * .34) * MM if up else a * .8 * MM, (b * .8) * MM if up else b * .34 * MM, .003), m["brush"], .0008)
            for e in (-1, 1): s.cyl(q(x + (0 if up else e * (a / 2 - 2)), y + (e * (b / 2 - 2) if up else 0), 8.2), .0024, .002, m["steel"], 8, "z")
    def shell(x, y, w_, h_, rows, cols, z, c, pins):
        s.plate([(a * MM, b * MM) for a, b in rect(x - w_ / 2, y - h_ / 2, x + w_ / 2, y + h_ / 2, .6, 1)], c, .010, [[(a * MM, b * MM) for a, b in rect(x - w_ / 2 + (i + .5) * w_ / cols - 1.55, y - h_ / 2 + (j + .5) * h_ / rows - 1.55, x - w_ / 2 + (i + .5) * w_ / cols + 1.55, y - h_ / 2 + (j + .5) * h_ / rows + 1.55)] for i in range(cols) for j in range(rows)], to=lambda a, b, c_: (a, b, c_ + z * MM))
        if pins: [s.box(q(x - w_ / 2 + (i + .5) * w_ / cols, y - h_ / 2 + (j + .5) * h_ / rows, z - 5), (.0009, .0009, .008), m["gold"], faces="lrf") for i in range(cols) for j in range(rows)]
    shell(P.ATX[0], P.ATX[1], 9.6, 52, 12, 2, 13, m["black"], True); s.box(q(P.ATX[0] + 5.4, P.ATX[1], 9), (.0016, .009, .007), m["black"], .0004); shell(P.EPS[0], P.EPS[1], 19, 10, 2, 4, 13, m["black"], True)
    s.cyl(q(P.BATTERY[0], P.BATTERY[1], 2), .0122, .004, m["black"], 28, "z"); s.cyl(q(P.BATTERY[0], P.BATTERY[1], 4.4), .01, .0032, m["steel"], 28, "z", .0004); s.box(q(P.BATTERY[0] + 9, P.BATTERY[1], 5.4), (.006, .005, .0008), m["tin"], .0002)
    for x, y in P.SATA: s.plate([(a * MM, b * MM) for a, b in rect(x - 7, y - 6.5, x + 7.5, y + 6.5, .6, 1)], m["red"], .009, [], to=lambda a, b, c: (a, b, c + .0095)); [s.box(q(x + 7.6, y + e * 3.2, 5), (.0012, .0048, .003), m["black"], .0002) for e in (-1, 1)]
    for k, x, y, w_, h_, z in P.IO:
        c = m["tin"]; s.box(q(x + w_ / 2 - 3.5, y, z / 2), (w_ * MM, h_ * MM, z * MM), c, .0005)
        if k == "audio": [s.lathe([(.0034, 0), (.0034, .0012), (.0019, .0012), (.0019, -.004)], [m["red"], m["grey"], m["wire_y"]][i], 12, q(x + w_ - 3.2, y - 5 + 0 * i, 7 + i * 10.5), "x") for i in range(3)]; s.box(q(x + w_ / 2 - 3.5, y, z / 2), (w_ * MM + .0004, h_ * MM + .0004, z * MM - .0002), m["black"], .0005)
        if k in ("usb", "dvi", "ps2"): s.box(q(x + w_ / 2 - 3, y, z + .2), (w_ * .5 * MM, h_ * .35 * MM, .0004), m["dark"])
    for d in P.plan():
        k, x, y, w_, h_, z = d["k"], d["x"], d["y"], d["w"], d["h"], d["z"]
        if k == "can": s.lathe([(w_ / 2 * MM, .0008), (w_ / 2 * MM, (z - .5) * MM), (w_ / 2 * .88 * MM, z * MM), (0, z * MM)], m["can"], 14, q(x, y, 0), "z"); s.box(q(x, y, .5), (w_ * MM, w_ * MM, .001), m["black"], .0004); s.lathe([(w_ / 2 * .8 * MM, 0), (0, .00005)], m["purple"], 8, q(x, y, z + .02), "z", arc=math.pi, cap=False)
        elif k == "choke": s.box(q(x, y, z / 2 + .3), (w_ * MM, h_ * MM, z * MM), m["ferrite"], .0009); [s.box(q(x + e * w_ * .5, y, .8), (.0008, h_ * .5 * MM, .0016), m["tin"]) for e in (-1, 1)]
        elif k in ("chip", "mos", "sot"):
            s.box(q(x, y, z / 2 + .1), (w_ * MM, h_ * MM, z * MM), m["chip"], .00015)
            if k == "chip" and w_ >= 6:
                n = int(h_ / 1.3); [s.box(q(x + e * (w_ / 2 + .5), y - h_ / 2 + (i + .5) * h_ / n, .35), (.0012, .0005, .0004), m["tin"], faces="fu") for e in (-1, 1) for i in range(n)]; n = int(w_ / 1.3); [s.box(q(x - w_ / 2 + (i + .5) * w_ / n, y + e * (h_ / 2 + .5), .35), (.0005, .0012, .0004), m["tin"], faces="fr") for e in (-1, 1) for i in range(n)]
        elif k == "pins":
            r_ = 2 if h_ > 4 else 1; n = round(w_ / 2.54); s.box(q(x, y, 1.2), (w_ * MM, (h_ if r_ == 2 else 2.5) * MM, .0024), m["black"], .0002)
            for i in range(n): [s.box(q(x - w_ / 2 + (i + .5) * 2.54, y + (j - (r_ - 1) / 2) * 2.54, 5.4), (.00064, .00064, .006), m["gold"], faces="lruf") for j in range(r_) if not (r_ == 2 and i == 0 and j == 0)]
        else:
            c = {"res": m["resist"], "cap": m["tan"], "diode": m["chip"]}[k]; s.box(q(x, y, z / 2), (w_ * MM, h_ * MM, z * MM), c, faces="lrudf")
            if k != "diode":
                for e in (-1, 1): t = d["t"]; s.box(q(x + (0 if t else e * w_ * .4), y + (e * h_ * .4 if t else 0), z / 2 + .02), ((w_ + .1 if t else w_ * .24) * MM, (h_ * .24 if t else h_ + .1) * MM, (z + .06) * MM), m["tin"], faces="ulrf" if t else "udf")
    return s

def cooler(m):
    """A tower: fins stacked away from the board, four pipes through them, a fan that blows to the back."""
    s = Solid("part_cooler"); f = .0005
    for i in range(44):
        z = .040 + i * .0024; e = .0012 * (i % 2); s.plate([(-.024 + e, -.060), (-.012, -.0585), (.012, -.0585), (.024 - e, -.060), (.024 - e, .060), (.012, .0585), (-.012, .0585), (-.024 + e, .060)], m["fins"], f, to=lambda x, y, q, z=z: (x, y, z + q))
    s.plate(rect(-.025, -.061, .025, .061, .003), m["dark"], .0012, [ring(x, y, .0034, 10) for x in (-.012, .012) for y in (-.042, -.016, .016, .042)], to=lambda x, y, q: (x, y, .1475 + q)); s.box((0, 0, .1478), (.014, .03, .0008), m["brush"], .0003)
    for x in (-.012, .012):
        for y in (-.042, -.016, .016, .042): t = .5 * y; s.tube(bend([(x * .55, t * .4, .010), (x * .75, t, .012), (x, y, .030), (x, y, .152)], .014, 6), .003, m["copper"], 10); s.lathe([(.003, .152), (.0028, .1545), (.0012, .157), (0, .1572)], m["copper"], 10, (x, y, 0), "z")
    s.box((0, 0, .0095), (.040, .040, .013), m["alu"], .001); s.box((0, 0, .0178), (.030, .030, .004), m["alu"], .0008)
    for e in (-1, 1): s.box((e * .034, 0, .009), (.012, .086, .0022), m["steel"], .0006); [s.cyl((e * .037, k * .039, .012), .0035, .012, m["steel"], 10, "z") for k in (-1, 1)]; s.box((e * .024, 0, .012), (.012, .012, .002), m["steel"], .0004)
    fr, bl = fan(.120, .025, m, 9)
    for e in (-1, 1): s.tube(bend([(.052, e * .052, .046), (.054, e * .058, .050), (-.018, e * .0615, .07), (-.018, e * .0615, .12), (.054, e * .058, .145), (.052, e * .052, .148)], .004, 3), .0008, m["steel"], 5)
    s.tube(lay([(.045, .02), (.050, .035), (.040, .06)], 0, 5) and [(.050, -.050, .046), (.056, -.052, .036), (.060, -.040, .022), (.058, -.02, .012)], .0014, m["wire"], 5); return s, fr, bl, ((.0385, 0, .0965), (0, math.pi / 2, 0))

def memory(m):
    s = Solid("part_memory")
    for k in (-1, 1):
        x = k * .0096; s.box((x, 0, .019), (.0013, .1333, .030), m["fibre"]); s.box((x, 0, .0052), (.0015, .127, .0045), m["gold"], faces="lrf")
        for e in (-1, 1):
            t = lambda a, b, q, e=e, x=x: (x + e * (.0033 + q), a, b); o = [(-.0665, .009), (.0665, .009), (.0665, .034), (.052, .036), (.046, .0415), (.012, .0415), (.008, .038), (-.008, .038), (-.012, .0415), (-.046, .0415), (-.052, .036), (-.0665, .034)]
            s.plate(o, m["brush"], .0012, to=t); s.box((x + e * .0040, 0, .022), (.0008, .07, .012), m["dark"], .0002)
            for j in range(5): s.box((x + e * .0038, -.055 + j * .0045, .021), (.0007, .002, .018), m["brush"], rot=(.35, 0, 0)); s.box((x + e * .0038, .037 + j * .0045, .021), (.0007, .002, .018), m["brush"], rot=(.35, 0, 0))
        s.box((x, 0, .0385), (.005, .1, .002), m["brush"], .0005)
    return s

def disk(m):
    s = Solid("part_disk"); s.box((0, 0, 0), (.100, .070, .0068), m["dark"], .0012, seg=2); s.plate(rect(-.040, -.027, .030, .027, .002), m["label_disk"], .0002, to=lambda x, y, q: (x, y, .0037 + q)); [f.__setattr__("material_index", f.material_index) for f in ()]
    for sx in (-1, 1): [s.cyl((sx * .045, sy * .031, .0035), .0017, .0006, m["steel"], 8, "z") for sy in (-1, 1)]
    s.box((.0495, -.008, 0), (.0025, .042, .0045), m["black"], .0003); return s

def graphics(m):
    """In the machine it lies flat: back plate to the sky, two fans towards the ground. Origin in the middle of the card."""
    s = Solid("part_graphics"); L, D = .266, .100; to = lambda y: (lambda a, b, q: (a, y + q, -b)); u = lambda p: p
    s.raw([(-L / 2, 0, D / 2), (L / 2, 0, D / 2), (L / 2, 0, -D / 2), (-L / 2, 0, -D / 2)], [(3, 2, 1, 0)], m["card"], False, [(0, 1), (1, 1), (1, 0), (0, 0)]); s.box((0, .0008, 0), (L, .0014, D), m["fibre"]); s.box((-L / 2 + .086 + .0, .0002, -D / 2 - .0036), (.084, .0012, .0075), m["gold"])
    s.plate(rect(-L / 2 + .004, -.047, L / 2 - .002, .048, .004), m["dark"], .0014, [rect(-.02 + i * .021, -.028, -.008 + i * .021, .03, .003) for i in range(5)], to=to(.0050)); s.plate([(-.105, -.02), (-.050, -.02), (-.04, .02), (-.095, .02)], m["brush"], .0005, to=to(.0056)); [s.cyl((x, .0054, z), .0026, .0012, m["steel"], 8) for x in (-.12, .0, .12) for z in (-.04, .04)]
    fins = 74       # the radiator, seen between shroud and board
    for i in range(fins): s.box((-L / 2 + .012 + i * (L - .02) / fins, -.0125, .001), (.0006, .019, D - .006), m["alu"])
    for z in (-.028, -.01, .012, .03): s.tube([(-L / 2 + .02, -.006, z), (L / 2 - .006, -.006, z), ], .003, m["copper"], 8); s.tube(bend([(L / 2 - .02, -.006, z), (L / 2 + .004, -.006, z), (L / 2 + .004, -.018, z), (L / 2 - .02, -.018, z)], .005, 4), .003, m["copper"], 8)
    r, holes = .0455, [ring(x, 0, .0455, 36) for x in (-.062, .062)]; out = [(-L / 2, -.052), (L / 2 - .03, -.052), (L / 2 - .004, -.038), (L / 2 + .002, -.01), (L / 2 + .002, .012), (L / 2 - .008, .044), (L / 2 - .022, .052), (.022, .052), (.012, .047), (-.012, .047), (-.022, .052), (-L / 2, .052)]
    low = lambda a, b, q: (a, -.0385 - q, b); s.plate(out, m["plastic"], .0022, holes, to=low)
    n = len(out)
    for i in range(n): a, b = out[i], out[(i + 1) % n]; s.raw([(a[0], -.0385, a[1]), (b[0], -.0385, b[1]), (b[0], -.0385 + .021 - .006 * (i % 3), b[1]), (a[0], -.0385 + .021 - .006 * (i % 3), a[1])], [(0, 1, 2, 3)], m["plastic"], False)
    for x in (-.062, .062): s.lathe([(r, -.0385), (r + .0025, -.0402), (r + .004, -.0402), (r + .005, -.0385)], m["brush"], 36, (x, 0, 0), "y", cap=False); s.lathe([(r, -.0385), (r, -.024)], m["plastic"], 36, (x, 0, 0), "y", cap=False)
    for x0, x1, z in ((-.128, -.1, -.03), (-.128, -.1, .03), (.1, .126, -.024), (.1, .126, .026)): s.box(((x0 + x1) / 2, -.0408, z), (x1 - x0, .0014, .007), m["brush"], .0005, rot=(0, .3 if z * x0 > 0 else -.3, 0))
    s.plate(rect(-.112, -.0385, .02, .0, .002), m["steel"], .0011, [rect(-.10 + i * .013, -.034, -.092 + i * .013, -.018, .002) for i in range(8)], to=lambda a, b, q: (-L / 2 - .003 + q, b, -a - .046)); [s.box((-L / 2 - .001, -.007 - 0 * i, -.03 + i * .024), (.008, .0075, .018), m["tin"], .0005) for i in range(3)]; s.box((-L / 2 - .003, -.018, -.058), (.0011, .04, .012), m["steel"], .0002)
    for i in range(2): s.box((.052 + i * .021, -.006, D / 2 - .003), (.019, .0095, .013), m["black"], .0004); [s.box((.052 + i * .021 + (j - 1.5) * .0045, -.006 + k * .0021, D / 2 + .0036), (.0032, .0032, .0006), m["resist"]) for j in range(4) for k in (-1, 1)]
    fans = []
    for x in (-.062, .062): fr, bl = fan(.090, .013, m, 11, dome=.34, square=False); fans.append((bl, fr, ((x, -.0315, 0), (math.pi / 2, 0, 0))))
    return s, fans

def power(m):
    s = Solid("part_power"); a, b, c = .150, .086, .150; R = .062
    s.plate(rect(-a / 2, -c / 2, a / 2, c / 2, .002, 1), m["coat"], .001, [ring(0, 0, R, 36)], to=lambda x, y, q: (x, b / 2 + q, -y)); s.box((0, 0, 0), (a, b, c), m["coat"], faces="lrdbf"); s.box((0, b / 2 - .03, 0), (a - .004, .001, c - .004), m["black"])
    for i in range(8): s.tube([(R * (.16 + .84 * i / 7) * math.cos(t), b / 2 + .002, R * (.16 + .84 * i / 7) * math.sin(t)) for t in (TAU * j / 28 for j in range(28))], .0009, m["steel"], 5, closed=True)
    for t in (0, math.pi / 2): s.box((0, b / 2 + .0012, 0), (R * 2.04, .0016, .0024), m["steel"], rot=(0, t + .785, 0))
    s.cyl((0, b / 2 + .003, 0), .012, .0012, m["dark"], 20); s.plate(rect(-.062, -.034, .062, .032, .002), m["label_power"], .0002, to=lambda x, y, q: (x, y, c / 2 + .0004 + q)); [s.cyl((sx * .069, sy * .036, c / 2 + .0004), .0026, .0012, m["steel"], 8, "z") for sx in (-1, 1) for sy in (-1, 1)]
    for i in range(6): s.box((a / 2 + .001, .018 - (i // 3) * .024, -.045 + (i % 3) * .034), (.004, .013, .026), m["black"], .0004); [s.box((a / 2 + .0032, .018 - (i // 3) * .024 + e * .0026, -.045 + (i % 3) * .034 + (j - 2) * .0046), (.0006, .0034, .0034), m["resist"]) for j in range(5) for e in (-1, 1)]
    fr, bl = fan(.120, .020, m, 9, dome=.3, square=False); return s, fr, bl, ((0, b / 2 - .014, 0), (-math.pi / 2, 0, 0))

CW, CH, CD = .462, .478, .205      # length, height and width of the case, without its bezel
def case(m):
    s = Solid("pc_case"); x0, x1, z0, z1, y0 = -CW / 2, CW / 2, -CD / 2, CD / 2, .014; y1 = y0 + CH; t = .0012; k = m["zinc"]; o_ = m["coat"]; tray = -.0745
    grom = [rect(.036, .19, .056, .27, .009), rect(.036, .31, .056, .40, .009), rect(-.20, .462, -.13, .478, .006), rect(-.05, .085, .03, .118, .009), rect(-.162, .32, -.092, .42, .01)]
    s.plate(rect(x0, y0, x1 - .03, y1), k, t, grom, to=lambda x, y, q: (x, y, tray + q))
    for h in grom[:4]: s.tube([(x, y, tray) for x, y in h], .0022, m["rubber"], 6, closed=True)
    for x, y in P.HOLES: s.cyl((X0 + x * MM, Y0 + y * MM, tray + .0032), .003, .0064, m["gold"], 6, "z")
    s.box((0, y1 - t / 2, 0), (CW, t, CD), k, faces="d"); s.box((0, y1 - t / 2, 0), (CW, t, CD), o_, faces="lrufb"); s.box((0, y0 + t / 2, 0), (CW, t, CD), k, faces="u"); s.box((0, y0 + t / 2, 0), (CW, t, CD), o_, faces="lrdfb"); s.box((0, (y0 + y1) / 2, z0), (CW, CH, t), o_)
    for y, e in ((y1 - .006, 1), (y0 + .006, -1)): s.box((0, y, z1 - .008), (CW, .012, t), o_); s.box((0, y - e * .006, z1 - .013), (CW, t, .010), k)
    s.box((x1 - .006, (y0 + y1) / 2, z1 - .008), (.012, CH, t), o_); s.box((x0 + .006, (y0 + y1) / 2, z1 - .008), (.012, CH, t), o_)
    # back: window of the connectors, the fan, seven covers, the mouth of the power supply
    back = lambda a, b, q: (x0 - q, b, -a); fy, fz = Y0 + .235, .035; s.plate(rect(z0 * -1 * -1, y0, z1, y1), k, t, [rect(.025, Y0 + .147, .069, Y0 + .3, .001), ring(-fz, fy, .056, 32), rect(-.066, .024, .082, .108, .002)] + [rect(-.035, Y0 + .018 + i * .0203, .062, Y0 + .018 + i * .0203 + .013, .002) for i in range(5)], to=back)
    for i in range(5):
        if i != 4: s.box((x0 + .001, Y0 + .0245 + i * .0203, -.0135), (.0008, .0135, .1), m["steel"], .0002)
    fr, bl = fan(.120, .025, m, 7, frame=m["fan"]); fans = [(fr, bl, ((x0 + .015, fy, fz), (0, math.pi / 2, 0)))]
    # front: a fan behind the mesh, and the cage of the disks
    fr, bl = fan(.120, .025, m, 7, frame=m["fan"]); fans.append((fr, bl, ((x1 - .018, .335, .01), (0, math.pi / 2, 0)))); front = lambda a, b, q: (x1 - .003 - q, b, a); s.plate(rect(z0, y0, z1 - .008, y1), k, t, [ring(.01, .335, .057, 32), ring(.01, .205, .057, 32)], to=front)
    for y in (.026, .058, .090, .122):
        s.box((.147, y, -.004), (.108, t, .115), k); s.box((.147, y + .004, .053), (.108, .008, t), k)
    for x in (.094, .2): s.box((x, .072, -.004), (t, .096, .115), k)
    s.box((.147, .043, 0), (.1005, .021, .142 - .03), m["alu"], .001); s.box((.147, .043, .0505 + .0055), (.09, .0165, .0006), m["paper"]); s.box((.1, .036, .058), (.022, .010, .004), m["black"], .0004)      # an old hard disk, saved from another computer
    # bezel, feet, the key
    s.box((x1 + .016, (y0 + y1) / 2, 0), (.032, CH + .004, CD + .004), m["plastic"], .006, seg=2)
    # the front is plain: slats a millimetre thick only caught the bulb along the edge of the case, like light through a crack
    for a in (-1, 1): s.box((x1 + .031, (y0 + y1) / 2, a * (CD / 2 - .005)), (.004, CH - .02, .006), m["brush"], .001)
    s.box((x1 + .016, y1 + .0025, 0), (.024, .003, .11), m["gloss"], .001); s.lathe([(.0085, 0), (.0085, .0022), (.0072, .003), (0, .003)], m["steel"], 24, (x1 + .016, y1 + .0035, 0)); [s.box((x1 + .016, y1 + .0042, z), (.0065, .001, .0135), m["resist"]) for z in (.026, .044)]; [s.lathe([(.0032, 0), (.0032, .0008), (.0018, .0008)], m["steel"], 12, (x1 + .016, y1 + .0038, z)) for z in (-.024, -.036)]
    for x in (x0 + .05, x1 - .05): [s.cyl((x, .007, z), .017, .014, m["rubber"], 18, r2=.019) for z in (-.07, .07)]
    s.box((x0 + .0006 - .0012, Y0 + .224, -.047), (.0008, .155, .045), m["steel"]); return s, fans
def power_key(m): s = Solid("key"); s.lathe([(.0115, 0), (.0115, .0014), (.009, .0014)], m["key"], 32, (CW / 2 + .016, .014 + CH + .0036, 0)); return s
def lights(m):
    s = Solid("led")
    for x, y, z in ((CW / 2 - .018, .335, .01), (-CW / 2 + .015, Y0 + .235, .035)): s.lathe([(.0565, -.0135), (.0545, -.0135)], m["led"], 40, (x, y, z), "x", cap=False); s.lathe([(.0545, .0135), (.0565, .0135)], m["led"], 40, (x, y, z), "x", cap=False)
    s.box((-.01, .014 + CH - .0035, -.02), (.36, .003, .006), m["led"]); return s

def cables(m):
    """What makes it real: nobody of twelve hides them well."""
    s = Solid("cables"); R = random.Random(4); tray = -.0745; q = lambda x, y, z=0: (X0 + x * MM, Y0 + y * MM, Z0 + z * MM)
    def bunch(path, n, cols, r, mat, gap=2.1):
        base = [V(p) for p in bend(path, .03, 5)]
        for i in range(n):
            a, b = (i % cols - (cols - 1) / 2), (i // cols - (n // cols - 1) / 2); w = [R.uniform(-.0012, .0012) for _ in range(3)]; P_ = []
            for j, p in enumerate(base): t = (base[min(j + 1, len(base) - 1)] - base[max(j - 1, 0)]).normalized(); u = t.cross(Vector((0, 0, 1))); u = u.normalized() if u.length > .1 else Vector((0, 1, 0)); v = t.cross(u); k = math.sin(math.pi * j / (len(base) - 1)); P_.append(tuple(p + (u * a + v * b) * r * gap + Vector(w) * k * 2))
            s.tube(P_, r, mat[i % len(mat)] if isinstance(mat, list) else mat, 5)
    ax, ay = P.ATX[:2]; c = q(ax, ay, 0); pc = (X0 + .150, .062)
    s.box((c[0], c[1], Z0 + .020), (.0105, .054, .016), m["black"], .0006)
    for i in range(12):       # flat comb of 24 wires that bends over the edge of the board into the wall
        for j in (-1, 1): y = c[1] + (i - 5.5) * .0042; e = R.uniform(-.001, .001); s.tube(bend([(c[0] + j * .0022, y, Z0 + .027), (c[0] + j * .0022 + e, y, Z0 + .036 + j * -.001), (c[0] + .018, y - .002 + e, Z0 + .040 - j * .002), (.045 + e, y * .8 + .2 * .345 - .004, Z0 + .012), (.046, y * .8 + .2 * .345 - .004, tray - .01)], .012, 4), .0012, [m["wire"], m["wire_r"], m["wire_y"], m["wire"], m["wire_o"], m["wire_r"], m["wire"], m["wire_y"], m["wire_o"]][(i * 5 + j) % 9], 4)
    gx, gy, gz = X0 + .136 + .052, Y0 + .105 - .006, Z0 + .011 + .100       # to the card
    for k in range(2): s.box((gx + k * .021, gy, gz + .006), (.018, .009, .016), m["black"], .0006)
    for k in range(2):
        for i in range(8): x = gx + k * .021 + (i % 4 - 1.5) * .0044; y = gy + (i // 4 - .5) * .0044; e = R.uniform(-.0015, .0015); s.tube(bend([(x, y, gz + .013), (x + e, y - .001, gz + .024), (x * .7 + .01 + e, y - .04, gz + .020), (.012 + (i % 4) * .0034 + e, .125, .030), (.010 + (i % 4) * .0034, .102, -.02 + k * .01), (.012, .098, tray - .006)], .024, 4), .0011, m["wire_y"] if i < 3 else m["wire"], 4)
    ex, ey = X0 + P.EPS[0] * MM, Y0 + P.EPS[1] * MM; s.box((ex, ey, Z0 + .019), (.0195, .0105, .015), m["black"], .0006)
    for i in range(8): x = ex + (i % 4 - 1.5) * .0044; y = ey + (i // 4 - .5) * .0044; s.tube(bend([(x, y, Z0 + .026), (x, y + .002, Z0 + .034), (x - .004, .468, Z0 + .030), (x - .008, .472, tray - .008)], .01, 4), .0011, m["wire_y"] if i > 3 else m["wire"], 4)
    s.tube(bend([(X0 + .238, Y0 + .075, Z0 + .005), (X0 + .262, Y0 + .075, Z0 + .008), (.075, .190, -.03), (.085, .215, -.050), (.110, .222, -.058)], .02, 5), .0028, m["wire_r"], 6); s.tube(bend([(X0 + .238, Y0 + .060, Z0 + .005), (X0 + .266, Y0 + .058, Z0 + .012), (.082, .12, .02), (.095, .045, .064), (.105, .036, .062)], .02, 5), .0028, m["wire_r"], 6)      # two data cables
    for i, c_ in enumerate((m["wire_y"], m["wire"], m["wire_r"], m["wire"])): s.tube(bend([(.052, .104, tray + .002), (.06 + i * .002, .12, -.05), (.088, .165 + i * .003, -.045 + i * .002), (.108, .205 + i * .0026, -.056)], .02, 4), .0010, c_, 5)
    for i in range(7): s.tube(bend([(X0 + .203 + i * .0026, Y0 + .005, Z0 + .012), (X0 + .204 + i * .003, Y0 - .006, Z0 + .022), (.03 + i * .002, Y0 - .02 - i * .001, -.03), (.09 + i * .001, .138 - i * .001, -.055), (.21, .134 - i * .001, -.066)], .014, 4), .0007, [m["wire"], m["wire_r"], m["paper"], m["wire_y"]][i % 4], 4)
    s.tube(bend([(CW / 2 - .03, .39, -.045), (.16, .40, -.05), (.10, .43, -.06), (X0 + .218, Y0 + .291, Z0 + .012)], .03, 5), .0013, m["wire"], 5); s.tube(bend([(-CW / 2 + .03, Y0 + .18, -.02), (-.18, Y0 + .175, -.03), (X0 + .06, Y0 + .150, Z0 + .012)], .02, 4), .0013, m["wire"], 5); return s

# ---------------------------------------------------------------- what stands around it
def monitor(m, w=.5313, h=.2988, base=True, back=False):
    """Flat screen of 24 inches; the picture is another object. Stands on its foot, faces +Z."""
    s = Solid("monitor"); b, c = .014, .022; y = .118 + h / 2 + c; W2, H2 = w / 2 + b, h / 2 + b; lo = -h / 2 - c
    s.plate([(x, y + q) for x, q in rect(-W2, lo, W2, H2, .004)], m["gloss"], .010, [[(x, y + q) for x, q in rect(-w / 2, -h / 2, w / 2, h / 2)]], to=lambda a, q, z: (a, q, z + .010)); s.box((0, y - .004, -.004), (W2 * 2 - .004, (H2 - lo) - .004, .022), m["plastic"], .004); s.box((0, y - .02, -.026), (w * .62, h * .56, .030), m["plastic"], .012, seg=2)
    for i in range(22): s.box((-w * .24 + i * w * .48 / 21, y + .035, -.0415), (.004, .05, .0012), m["resist"])
    s.box((0, y - .035, -.0415), (.105, .105, .004), m["plastic"], .002); s.box((0, (y + .034) / 2, -.052), (.05, y - .024, .022), m["plastic"], .008, seg=2); s.box((0, .0165, -.048), (.074, .013, .046), m["plastic"], .004)      # the neck goes all the way down, into a shoe on the foot; s.lathe([(.0, 0), (.118, 0), (.12, .003), (.119, .007), (.10, .0105), (0, .012)], m["gloss"], 44, (0, 0, -.015)); s.box((w * .5 - .03, y + lo + .010, .0102), (.012, .0014, .0006), m["paper"])
    p = Solid("screen"); p.raw([(-w / 2, y - h / 2, .0085), (w / 2, y - h / 2, .0085), (w / 2, y + h / 2, .0085), (-w / 2, y + h / 2, .0085)], [(0, 1, 2, 3)], m["screen"], False, [(0, 0), (1, 0), (1, 1), (0, 1)]); return s, p
ROWS = [([("ESC", 1), (None, 1), ("F1", 1), ("F2", 1), ("F3", 1), ("F4", 1), (None, .5), ("F5", 1), ("F6", 1), ("F7", 1), ("F8", 1), (None, .5), ("F9", 1), ("F10", 1), ("F11", 1), ("F12", 1), (None, .25), ("PRT", 1), ("SCR", 1), ("BRK", 1)], 5.4),
        ([(c, 1) for c in "\\1234567890'ì"] + [("BACK", 2), (None, .25), ("INS", 1), ("HOME", 1), ("PGUP", 1), (None, .25), ("NUM", 1), ("/", 1), ("*", 1), ("-", 1)], 4), ([("TAB", 1.5)] + [(c, 1) for c in "QWERTYUIOPè+"] + [("", 1.5), (None, .25), ("DEL", 1), ("END", 1), ("PGDN", 1), (None, .25), ("7", 1), ("8", 1), ("9", 1), ("+", 1)], 3),
        ([("CAPS", 1.75)] + [(c, 1) for c in "ASDFGHJKLòàù"] + [("ENTER", 1.25), (None, 3.5), ("4", 1), ("5", 1), ("6", 1), ("", 1)], 2), ([("SHIFT", 1.25), ("<", 1)] + [(c, 1) for c in "ZXCVBNM,.-"] + [("SHIFT", 2.75), (None, 1.25), ("^", 1), (None, 1.25), ("1", 1), ("2", 1), ("3", 1), ("ENT", 1)], 1),
        ([("CTRL", 1.25), ("", 1.25), ("ALT", 1.25), ("", 6.25), ("ALTGR", 1.25), ("", 1.25), ("", 1.25), ("CTRL", 1.25), (None, .25), ("<", 1), ("v", 1), (">", 1), (None, .25), ("0", 2), (".", 1), ("", 1)], 0)]
def key_names(): return sorted({k for r, _ in ROWS for k, _ in r if k})
def keyboard(m):
    s = Solid("keyboard"); u = .019; W2 = 22.5 * u; names = key_names(); g = 10; s.box((0, .009, 0), (W2 + .022, .014, .150), m["plastic"], .004, seg=2, rot=(.05, 0, 0)); s.box((0, .0155, -.006), (W2 + .004, .003, .124), m["resist"], rot=(.05, 0, 0))
    for r, row in ROWS:
        x = -W2 / 2
        for k, w in r:
            if k is not None:
                a, b, h = w * u / 2 - .0008, u / 2 - .0008, .0085; z = -(row - 2.62) * u + .0; y = .0165 + (-z) * .05 + (.0008 if row in (0, 5.4) else 0); i, d = (a - .0024, b - .0032) , .0008; cx = x + w * u / 2; q = [(cx - a, y, z - b), (cx + a, y, z - b), (cx + a, y, z + b), (cx - a, y, z + b), (cx - i[0], y + h, z - i[1] - d), (cx + i[0], y + h, z - i[1] - d), (cx + i[0], y + h - .0008, z + i[1] - d), (cx - i[0], y + h - .0008, z + i[1] - d)]
                s.raw(q, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m["key_side"], False); n = names.index(k) if k else None; uv = [(.995, .005)] * 4
                if n is not None: c0, r0 = n % g, n // g; half = min(.5, .5 * i[0] / i[1]); uv = [((c0 + a_) / g, 1 - (r0 + b_) / g) for a_, b_ in ((.5 - half, 0), (.5 + half, 0), (.5 + half, 1), (.5 - half, 1))]
                s.raw(q[4:], [(3, 2, 1, 0)], m["keys"], False, uv)
            x += w * u
    return s
def mouse(m):
    s = Solid("mouse"); L, W2, H = .058, .031, .037
    def fn(u, v): a = TAU * u; b = math.pi / 2 * v; r = math.cos(b) ** .55; x = math.cos(a) * W2 * r * (1 - .12 * math.sin(a) ** 2); z = math.sin(a) * L * r; return x, .003 + H * math.sin(b) ** .8 * (1 - .28 * (z / L + .25) ** 2), z
    s.sheet(lambda u, v: fn(1 - u, v), 32, 9, m["plastic"], uv=False); s.cyl((0, .030, -.030), .0095, .006, m["rubber"], 16, "x"); s.box((0, .0325, -.040), (.0012, .004, .034), m["resist"]); return s

def assemble_matter():
    m = matter(); k = dict(dirt=.2, dust=.1, uneven=.03, reach=.004); m["label_disk"] = plain("label_disk", "#2a2d32", .45, **k); m["label_power"] = plain("label_power", "#222325", .5, **k); m["screen"] = glow("light_screen", "#05070a", 1); m["keys"] = picture("keys", ART / "keys.png", .42, dirt=.3, dust=.2); m["key_side"] = plain("key_side", "#141517", .45, dirt=.8, dust=.3, reach=.01); m["print_disk"] = picture("print_disk", ART / "label_disk.png", .42, **k); m["print_power"] = picture("print_power", ART / "label_power.png", .48, **k); return m
def sticker(m, name, w, h, at): s = Solid(name); s.raw([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)], m, False, [(0, 0), (1, 0), (1, 1), (0, 1)]); return s.make(at)
def machine(m, at, rot, scale=1):
    """The whole computer, assembled, standing on `at`. Returns the pieces by name; children carry `under`."""
    W = CI @ pose(at, rot) @ C; out = {}; fan_n = [0]
    def set_(o, p, r=(0, 0, 0), under=None, name=None, atlas="hero"):
        o = o.make() if isinstance(o, Solid) else o; o.matrix_world = C @ W @ (CI @ pose(p, r) @ C) @ CI; o["atlas"] = atlas
        if name: o.name = name
        if under: o["under"] = under
        out[o.name] = o; return o
    def join(a, others):
        bpy.context.view_layer.update(); bpy.ops.object.select_all(action="DESELECT")
        for o in [a] + others: o.select_set(True)
        bpy.context.view_layer.objects.active = a; bpy.ops.object.join(); return a
    def spin(bl, p, r, parent): fan_n[0] += 1; return set_(bl, p, r, parent, f"fan_{fan_n[0]}")
    add = lambda p, q: tuple(a + b for a, b in zip(p, q))
    c, fans = case(m); c = set_(c, (0, 0, 0), name="pc_case")
    for fr, bl, (p, r) in fans: f = set_(fr, p, r); del out[f.name]; join(c, [f]); spin(bl, p, r, "pc_case")
    set_(lights(m), (0, 0, 0), name="led", under="pc_case"); set_(power_key(m), (0, 0, 0), name="key", under="pc_case"); set_(cables(m), (0, 0, 0), name="cables")
    b = motherboard(m); set_(b, (X0, Y0, Z0), name="part_board")
    p = (X0 + P.SOCKET[0] * MM, Y0 + P.SOCKET[1] * MM, Z0 + .0066); s, fr, bl, (q, r) = cooler(m); c = set_(s, p, name="part_cooler"); f = set_(fr, add(p, q), r); del out[f.name]; join(c, [f]); spin(bl, add(p, q), r, "part_cooler")
    set_(memory(m), (X0 + (P.DIMM[1][0] + 3.5 + 9.6) * MM, Y0 + (P.DIMM[0][1] + 70) * MM, Z0 + .001), name="part_memory")
    d = (.145, .235, -.0745 + .0055); o = set_(disk(m), d, name="part_disk"); l = sticker(m["print_disk"], "l", .068, .052, (0, 0, 0)); l.matrix_world = C @ W @ (CI @ pose(add(d, (-.005, 0, .0041))) @ C) @ CI; join(o, [l])
    g = (X0 + .136, Y0 + .105, Z0 + .011 + .054); s, fs = graphics(m); o = set_(s, g, name="part_graphics")
    for bl, fr, (p, r) in fs: f = set_(fr, add(g, p), r); del out[f.name]; join(o, [f]); spin(bl, add(g, p), r, "part_graphics")
    w = (X0 + .077, .0165 + .043, -.004); s, fr, bl, (p, r) = power(m); o = set_(s, w, name="part_power"); f = set_(fr, add(w, p), r); del out[f.name]; l = sticker(m["print_power"], "l", .122, .064, (0, 0, 0)); l.matrix_world = C @ W @ (CI @ pose(add(w, (0, -.001, .0757))) @ C) @ CI; join(o, [f, l]); spin(bl, add(w, p), r, "part_power")
    return out
