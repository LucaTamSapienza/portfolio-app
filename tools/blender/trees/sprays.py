"""Paints the upper half of the leaf sheet: real little branches, needle by needle, photographed square on without any light.
Blender -b --factory-startup -P sprays.py -- OUTDIR [samples]   ->  spray_c.png (albedo, cut-out), spray_n.png (normal xy, translucency)"""
import bpy, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sheet import CELLS, SIZE
out = Path(sys.argv[sys.argv.index("--") + 1]); spp = int((sys.argv[sys.argv.index("--") + 2:] or [48])[0]); rng = np.random.default_rng(5)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
P, F, COL, NRM, count = [], [], [], [], 0       # x right, y up, z towards the eye; colour with translucency in the fourth, normal
def put(p, f, col, thin, n):
    global count
    p = np.asarray(p, float); k = len(p); P.append(p); F.append(np.asarray(f) + count); c = np.broadcast_to(np.asarray(col, float), (k, 3)); COL.append(np.c_[c, np.broadcast_to(thin, k)]); NRM.append(np.broadcast_to(n, (k, 3))); count += k
class Cell:
    """Local units: 0 to 1 across the longer side, origin in the middle of the bottom edge."""
    def __init__(s, name): x0, y0, x1, y1 = CELLS[name]; s.k = max(x1 - x0, y1 - y0); s.o = np.array([(x0 + x1) / 2, SIZE - y1, 0.]); s.w, s.h = (x1 - x0) / s.k, (y1 - y0) / s.k
    def __call__(s, p): return s.o + np.asarray(p) * s.k
def ribbon(cell, a, b, w0, w1, c0, c1, thin, n, bend=None):
    """Flat strips that face the eye. a, b: (m, 3)."""
    m = len(a); d = b - a; q = unit(np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1)); mid = (a + b) / 2 + (bend if bend is not None else 0); w0, w1 = np.broadcast_to(w0, m)[:, None], np.broadcast_to(w1, m)[:, None]
    v = np.stack([a - q * w0, a + q * w0, mid - q * w0, mid + q * w0, b - q * w1, b + q * w1], 1); c0, c1 = np.broadcast_to(c0, (m, 3)), np.broadcast_to(c1, (m, 3)); c = np.stack([c0, c0, (c0 + c1) / 2, (c0 + c1) / 2, c1, c1], 1); sg = np.array([-1, 1, -1, 1, -1, 1])[None, :, None]; N = unit(n[:, None] + q[:, None] * sg * .45)
    f = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]])[None] + np.arange(m)[:, None, None] * 6; put(cell(v.reshape(-1, 3)), f.reshape(-1, 3), c.reshape(-1, 3), np.repeat(np.broadcast_to(thin, m), 6), N.reshape(-1, 3))
def wood(cell, pts, w0, w1, col=(.105, .072, .05)):
    pts = np.asarray(pts, float); w = np.linspace(w0, w1, len(pts)); c = np.array(col) * rng.uniform(.8, 1.2, (len(pts) - 1, 1)); ribbon(cell, pts[:-1], pts[1:], (w[:-1] + w[1:]) / 2, w[1:], c, c, .0, np.tile([0, 0, 1.], (len(pts) - 1, 1)))
def arc(a, b, lift, n=8):
    t = np.linspace(0, 1, n)[:, None]; a, b = np.array(a, float), np.array(b, float); return a + (b - a) * t + np.array(lift) * (t * (1 - t) * 4) * .5
OLD, NEW = np.array([.036, .054, .024]), np.array([.078, .104, .044])      # olive, and dark: a stone pine is never the green of a leaf
def brush(cell, tip, axis, n, L, body, spread=(.35, 1.0), w=.0021, dry=.02):
    """The end of a shoot: needles in pairs all round the last centimetres, leaning forward, paler at the point."""
    axis = unit(np.array(axis, float)); e = unit(np.cross(axis, [.3, .2, 1.])); g = np.cross(axis, e); s = rng.random(n) ** .8; a = np.arange(n) * 2.399963; tilt = rng.uniform(*spread, n) * (1.12 - .62 * s); d = axis * np.cos(tilt)[:, None] + (e * np.cos(a)[:, None] + g * np.sin(a)[:, None]) * np.sin(tilt)[:, None]
    base = np.array(tip) - axis * ((1 - s) * body)[:, None]; l = L * rng.uniform(.78, 1.12, n) * (.82 + .18 * s); end = base + d * l[:, None]; young = np.clip(.15 + .75 * s * rng.random(n) + .1 * d[:, 1], 0, 1)[:, None]; deep = np.clip(.72 + d[:, 2] * .28, .4, 1)[:, None]; c = (OLD + (NEW - OLD) * young) * rng.uniform(.82, 1.18, (n, 1)) * deep
    c = np.where(rng.random((n, 1)) < dry, np.array([.19, .12, .05]), c); ribbon(cell, base, end, w, w * .45, c * .62, c * 1.12, .35 + .6 * rng.random(n) * (d[:, 2] * .5 + .5), unit(d * [.9, .9, .5] + [0, 0, .75]), bend=np.stack([0 * l, l * .05, 0 * l], 1))
def pine(name, tilt, seed):
    """The end of a bough: a spine, some fifteen shoots of every length on both sides of it, and on each a handful of small tufts. There is sky between one shoot and the next and none
    between the tufts of one: with few big tufts a whole picture was a hand with its fingers open, and from forty metres every pine had the leaves of a fig."""
    global rng; rng = np.random.default_rng(seed); c = Cell(name); main = arc((0, -.01, 0), (tilt * .16, .80, 0), (rng.normal(0, .08), 0, 0), 17); wood(c, main, .008, .003); tufts = []
    for i in range(17):
        q = .10 + .84 * (i + rng.uniform(-.3, .3)) / 16; s = main[int(np.clip(q * 16, 0, 16))]; sg = 1 if i % 2 else -1; a = sg * (1.25 - .85 * q) + rng.normal(0, .13) + tilt * .12; l = (.44 * np.sin(np.pi * min(1, .22 + q * .72)) ** .7 + .05) * rng.uniform(.62, 1.12); e = s + np.array([np.sin(a) * l, np.cos(a) * l * .92, rng.uniform(-.14, .14)]); e[0] = np.clip(e[0], -.44, .44); e[1] = min(e[1], .93)
        p = arc(s, e, (0, .10 * l / .4, 0), 9); wood(c, p, .0036, .002); n = max(3, int(l / .042))
        for j in range(n):
            t = .24 + .76 * (j + 1) / n; b = p[int(np.clip(t * 8, 0, 8))]; d = unit(p[min(8, int(t * 8) + 1)] - p[max(0, int(t * 8) - 2)]); w = (1 if j % 2 else -1) * (0 if j == n - 1 else rng.uniform(.5, 1.15)); r = 0 if j == n - 1 else rng.uniform(.018, .060); o = np.array([d[0] * np.cos(w) - d[1] * np.sin(w), d[0] * np.sin(w) + d[1] * np.cos(w), rng.normal(0, .3)]); tufts.append((b + o * r, unit(o * .6 + d * .4 + [0, .45, 0]), b))
    for t, ax, b in sorted(tufts, key=lambda q: q[0][2]): wood(c, [b, t], .002, .0014); brush(c, t, ax, 46, .052 * rng.uniform(.8, 1.2), .034, spread=(.4, 1.45), w=.00125)
def pine_top():
    """The same bough seen from the end of its shoots: stars of needles in loose families, the ones at the rim on their own."""
    global rng; rng = np.random.default_rng(31); c = Cell("pine_top"); o = np.array([0, .5, 0]); pts = []
    for i in range(23):
        q = np.sqrt((i + .4) / 23) * .37; a = i * 2.399963 + rng.normal(0, .25); m = o + [np.cos(a) * q, np.sin(a) * q, rng.uniform(-.1, .1)]
        for j in range(int(rng.integers(5, 11))): r = .072 * np.sqrt(j / 7); b = j * 2.4 + i; p = m + [np.cos(b) * r, np.sin(b) * r, rng.uniform(-.03, .03)]; np.hypot(*(p - o)[:2]) < .445 and pts.append((p, m))
    for p, m in sorted(pts, key=lambda p: p[0][2]): wood(c, arc(o + [0, 0, -.2], m + [0, 0, -.14], (rng.normal(0, .05), rng.normal(0, .05), 0), 6), .004, .002); wood(c, [m + [0, 0, -.13], p + [0, 0, -.04]], .002, .0014); out_ = (p - m) * [6, 6, 0] + (p - o) * [1.2, 1.2, 0] + [0, 0, .7]; brush(c, p, out_ + rng.normal(0, .12, 3), 48, .054, .026, spread=(.5, 1.5), w=.00125)
def cypress(name, seed):
    """Flat plumes of scales that all point up, split again and again."""
    global rng; rng = np.random.default_rng(seed); c = Cell(name); dark, pale = np.array([.038, .060, .029]), np.array([.092, .122, .053])
    def plume(p, d, L, lev, z):
        q = arc(p, p + d * L, (rng.normal(0, .1) * L, 0, 0), 7); w = [.006, .0046, .0036][lev]; t = np.linspace(0, 1, 7); col = dark + (pale - dark) * (t[:-1, None] * .6 + .15 * lev + rng.uniform(-.1, .2)); ribbon(c, q[:-1], q[1:], w, w * .8, col, col * 1.1, .25 + .2 * lev, unit(np.tile([d[0] * .7, .25, .8], (6, 1)) + rng.normal(0, .2, (6, 3))))
        if lev < 2:
            n = 13 if lev == 0 else 9
            for i in range(n): s = (i + .7) / n; b = q[min(6, int(s * 6.99))]; sg = 1 if i % 2 else -1; a = sg * rng.uniform(.32, .62); dd = unit(np.array([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a), 0]) + [0, .25, 0]); plume(b + [0, 0, .01 * lev], dd, L * (.46 - .22 * s) * rng.uniform(.8, 1.2), lev + 1, z)
    for i in range(9): x = rng.uniform(-.08, .08); a = x * 1.9 + rng.normal(0, .06); d = unit(np.array([np.sin(a), np.cos(a), 0])); plume(np.array([x * .7, rng.uniform(-.02, .36), -.1 + i * .025]), d, rng.uniform(.36, .5), 0, i)
def blade(cell, base, d, L, W, face, col, back, thin, shape, vein=.0, curl=.12, n=7):
    """One real leaf: outline from `shape`, folded along the middle, veins a little paler."""
    d = unit(np.array(d, float)); face = np.array(face, float); face = unit(face - d * face.dot(d)); r = np.cross(d, face); t = np.linspace(0, 1, n); w = shape(t) * W; mid = np.array(base) + d * (t * L)[:, None] - face * (curl * L * t * t)[:, None]; l = mid - r * w[:, None] + face * (w * .28)[:, None]; q = mid + r * w[:, None] + face * (w * .28)[:, None]; v = np.concatenate([l, mid, q]); f = []
    for i in range(n - 1):
        for a, b in ((0, n), (n, 2 * n)): f += [[a + i, b + i, b + i + 1], [a + i, b + i + 1, a + i + 1]]
    seen = face[2] > 0; c = np.array(col if seen else back) * rng.uniform(.78, 1.22); C = np.concatenate([np.tile(c, (n, 1)), np.tile(c * (1 + vein), (n, 1)), np.tile(c * .94, (n, 1))]); N = face if seen else -face; nn = np.concatenate([np.tile(unit(N - r * .3), (n, 1)), np.tile(N, (n, 1)), np.tile(unit(N + r * .3), (n, 1))]); put(cell(v), f, C, thin, nn)
lance = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .8) ** .9
egg = lambda t: np.sin(np.pi * np.clip(t, 0.02, 1) ** .72) ** .75
def palm(cell, base, d, L, face, col, back, thin):
    """Plane leaf: five pointed lobes, cut a third of the way in."""
    d = unit(np.array(d, float)); face = np.array(face, float); face = unit(face - d * face.dot(d)); r = np.cross(d, face); A = np.array([-2.5, -1.95, -1.55, -1.15, -.78, -.42, 0, .42, .78, 1.15, 1.55, 1.95, 2.5]); R = np.array([.30, .52, .34, .80, .50, .62, 1.0, .62, .50, .80, .34, .52, .30]) * rng.uniform(.92, 1.08, 13); o = np.array(base) + d * L * .3; v = [np.array(base), o] + [o + (d * np.cos(a) + r * np.sin(a)) * L * .72 * q - face * L * .22 * q * q * abs(np.sin(a * 1.3)) for a, q in zip(A, R)]; seen = face[2] > 0; c = np.array(col if seen else back) * rng.uniform(.75, 1.25); C = np.array([c * 1.1, c * 1.25] + [c * (.92 + .1 * (i % 2)) for i in range(13)]); N = face if seen else -face; nn = np.array([N, N] + [unit(N + (d * np.cos(a) + r * np.sin(a)) * .25) for a in A]); put(cell(v), [[1, i, i + 1] for i in range(2, 14)] + [[0, 1, 2], [0, 14, 1]], C, thin, nn)
def leafy(name, kind, n, seed, col, back, L, W=.3):
    global rng; rng = np.random.default_rng(seed); c = Cell(name); hw = c.w / 2; stems = [arc((0, -.01, 0), (x, y, z), (x * .4, 0, 0), 9) for x, y, z in ((0, .8 * c.h, 0), (-.27 * c.w / .5 * .5, .62 * c.h, -.08), (.28 * c.w / .5 * .5, .58 * c.h, .08), (-.14 * c.w, .72 * c.h, .1), (.15 * c.w, .75 * c.h, -.1))]
    for s in stems: wood(c, s, .006, .0025, (.10, .085, .05))
    items = []
    for i in range(n): s = stems[i % len(stems)]; t = rng.uniform(.22, 1); p = s[min(8, int(t * 8.99))]; a = rng.normal(0, .95); d = np.array([np.sin(a), np.cos(a) * .75 - .12, rng.uniform(-.7, .7)]); items.append((p, d))
    for p, d in sorted(items, key=lambda q: q[0][2] + q[1][2]):
        l = L * rng.uniform(.7, 1.15); room = hw - .02 - abs(p[0]); d = unit(d); d[0] = np.clip(d[0], -room / l, room / l) if room > 0 else 0; face = np.array([rng.normal(0, .45), .45, rng.uniform(.25, 1.1) * (1 if rng.random() < .82 else -1)]); deep = np.clip(.8 + (p[2] + d[2] * l) * 1.6, .55, 1.05); args = (np.array(col) * deep, np.array(back) * deep, rng.uniform(.45, .9)); q = p + d * l * .12; wood(c, [p, q], .002, .0016, (.12, .14, .05))
        if kind == "palm": palm(c, q, d, l, face, *args)
        else: blade(c, q, d, l, l * W, face, args[0], args[1], args[2], egg, .25)
def oleander(name, petal, eye, seed):
    """Long leaves in threes up a straight stem, and a loose bunch of flowers on top."""
    global rng; rng = np.random.default_rng(seed); c = Cell(name)
    for x, y, z in ((-.1, .56, -.12), (.11, .52, -.1), (0, .72, 0)):
        s = arc((x * .15, -.01, z), (x, y, z), (x * .3, 0, 0), 12); wood(c, s, .006, .003, (.11, .12, .06))
        for i in range(2, 12):
            for j in range(3):
                a = j * 2.09 + i * 1.05 + rng.normal(0, .2); d = np.array([np.cos(a) * .62, .62 + rng.normal(0, .1), np.sin(a) * .6])
                if s[i][1] + .16 > .585: continue      # the lower part is also used alone, as a spray without flowers: nothing may cross the cut
                blade(c, s[i], d, .2 * rng.uniform(.75, 1.1), .021, (rng.normal(0, .3), .3, 1 if rng.random() < .85 else -1), (.060, .100, .040), (.105, .135, .075), .5, lance, .45, .08)
    fl = [np.array([np.cos(i * 2.4) * np.sqrt(i / 24) * .18, .80 + np.sin(i * 2.4) * np.sqrt(i / 24) * .15, .1 + .07 * (1 - i / 24) + rng.uniform(-.04, .04)]) for i in range(24)]
    for p in fl: wood(c, arc((0, .68, .02), p, (0, -.03, 0), 5), .0028, .0018, (.13, .15, .07))
    for p in sorted(fl, key=lambda p: p[2]):
        if rng.random() < .3:       # still closed
            blade(c, p, (rng.normal(0, .4), 1, .1), .055, .011, (0, 0, 1), np.array(petal) * .8, petal, .7, lance, 0, 0); continue
        f = unit(np.array([p[0] * 2.4, (p[1] - .76) * 2.2, .8]) + rng.normal(0, .2, 3)); e = unit(np.cross(f, [0, 1, .1])); g = np.cross(f, e); a0 = rng.uniform(0, 6); R = rng.uniform(.034, .046); petal_ = np.array(petal) * rng.uniform(.8, 1.04)
        for j in range(5): a = a0 + j * 1.2566; d = e * np.cos(a) + g * np.sin(a) + f * .18; blade(c, p, d, R, R * .47, f + (e * np.sin(a) - g * np.cos(a)) * .3, petal_, petal_ * .9, .85, lambda t: np.sin(np.pi * np.clip(t, .06, 1) ** 1.35 * .93 + .08) ** .6, -.12, -.1, 6)
        k = 9; a = np.linspace(0, 2 * np.pi, k + 1)[:-1]; put(c(np.concatenate([[p + f * .012], p + f * .01 + (e * np.cos(a)[:, None] + g * np.sin(a)[:, None]) * R * .2])), [[0, i + 1, (i + 1) % k + 1] for i in range(k)], eye, .4, f)
pine("pine0", 0, 1); pine("pine1", .5, 2); pine("pine2", -.5, 3)
pine_top(); cypress("cypress0", 4); cypress("cypress1", 6)
leafy("plane", "palm", 190, 7, (.072, .104, .036), (.11, .135, .070), .135); leafy("lemon", "egg", 95, 8, (.050, .092, .024), (.105, .14, .055), .2, .25)
for i in range(3): leafy(f"holm{i}", "egg", (74, 86, 86)[i], 21 + i, (.030, .043, .020), (.085, .092, .066), .115, .42)      # holm oak: leaves as long as a thumb, black-green above, felt underneath
oleander("pink", (.66, .155, .24), (.55, .08, .16), 9); oleander("white", (.74, .72, .66), (.62, .60, .34), 10)
# lemon skin: a full swatch, pitted
c = Cell("lemon_skin"); g = 64; x, y = np.meshgrid(np.linspace(-.5, .5, g), np.linspace(0, 1, g)); h = rng.normal(0, 1, (g, g)); col = np.array([.68, .47, .045]) * (1 + .10 * np.clip(h, -2, 1))[..., None]; nn = unit(np.stack([np.gradient(h, axis=1) * .16, np.gradient(h, axis=0) * .16, np.ones((g, g))], -1)); i, j = np.meshgrid(np.arange(g - 1), np.arange(g - 1), indexing="ij"); q = (i * g + j).ravel(); f = np.concatenate([np.stack([q, q + 1, q + g + 1], 1), np.stack([q, q + g + 1, q + g], 1)]); k = count; put(c(np.stack([x, y, 0 * x], -1).reshape(-1, 3)), f, col.reshape(-1, 3), .3, [0, 0, 1.]); NRM[-1] = nn.reshape(-1, 3)

# ------------------------------------------------ photograph
P, F, COL, NRM = np.concatenate(P), np.concatenate(F).astype("i4"), np.concatenate(COL), np.concatenate(NRM); print("triangles", len(F))
s = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; me = bpy.data.meshes.new("s"); me.vertices.add(len(P)); me.vertices.foreach_set("co", np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype("f4").ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype="i4")); me.polygons.foreach_set("loop_total", np.full(len(F), 3, "i4"))
for n, a in (("col", np.c_[COL[:, :3], np.ones(len(P))]), ("aux", np.c_[NRM[:, 0] * .5 + .5, NRM[:, 1] * .5 + .5, COL[:, 3], np.ones(len(P))])): me.color_attributes.new(n, "FLOAT_COLOR", "POINT").data.foreach_set("color", a.astype("f4").ravel())
me.update(calc_edges=True); o = bpy.data.objects.new("s", me); s.collection.objects.link(o); m = bpy.data.materials.new("m"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); mo = t.nodes.new("ShaderNodeOutputMaterial"); em = t.nodes.new("ShaderNodeEmission"); a = t.nodes.new("ShaderNodeVertexColor"); t.links.new(a.outputs[0], em.inputs[0]); t.links.new(em.outputs[0], mo.inputs[0]); me.materials.append(m)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = SIZE; cam.data.clip_end = 5000; cam.location = (SIZE / 2, -2000, SIZE * .75); cam.rotation_euler = (np.pi / 2, 0, 0)
s.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(d, "use", d.type == "METAL") for d in pr.devices]; s.cycles.device = "GPU"; s.cycles.samples = spp; s.cycles.use_adaptive_sampling = False; s.cycles.use_denoising = False; s.cycles.max_bounces = 0; s.cycles.filter_width = 1.1
s.render.film_transparent = True; s.render.resolution_x, s.render.resolution_y = SIZE, SIZE // 2; s.view_settings.view_transform = "Raw"; s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "16"
for n in ("col", "aux"): a.layer_name = n; s.render.filepath = str(out / f"spray_{n}.exr"); bpy.ops.render.render(write_still=True); i = bpy.data.images.load(s.render.filepath); q = np.empty(SIZE * SIZE // 2 * 4, "f4"); i.pixels.foreach_get(q); np.save(out / f"spray_{n}.npy", q.reshape(SIZE // 2, SIZE, 4)[::-1].astype("f2"))
