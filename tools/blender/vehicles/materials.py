"""Materials by name. Base colours are linear albedo."""
import bpy
import numpy as np

#            base colour                 metal rough  extra
TABLE = {
    "paint":          ((.080, .082, .087), .82, .36, dict(coat=1.0)),
    "paint_tweet":    ((.020, .020, .021), .0, .28, dict(coat=1.0)),
    "plastic_black":  ((.030, .030, .031), 0, .55, {}),
    "plastic_gloss":  ((.022, .022, .023), 0, .16, {}),
    "plastic_grey":   ((.105, .108, .112), 0, .42, {}),
    "rubber":         ((.026, .026, .026), 0, .78, {}),
    "seat":           ((.028, .027, .027), 0, .52, {}),
    "thread":         ((.24, .235, .225), 0, .8, {}),
    "metal_cast":     ((.52, .52, .51), 1, .46, {}),
    "metal_dark":     ((.030, .030, .031), .0, .38, {}),
    "metal_brushed":  ((.60, .60, .59), 1, .30, {}),
    "metal_disc":     ((.55, .54, .53), 1, .27, {}),
    "metal_heat":     ((.055, .052, .050), .4, .5, {}),
    "chrome":         ((.80, .80, .80), 1, .07, {}),
    "rim":            ((.022, .022, .023), 0, .25, {}),
    "rim_silver":     ((.50, .51, .52), .7, .34, {}),
    "mirror":         ((.85, .86, .86), 1, .02, {}),
    "glass_clear":    ((.40, .42, .43), 0, .04, dict(alpha=.10)),
    "glass_red":      ((.42, .006, .008), 0, .06, dict(alpha=.42)),
    "glass_orange":   ((.70, .20, .012), 0, .10, dict(alpha=.85)),
    "glass_dash":     ((.02, .02, .02), 0, .03, dict(alpha=.12)),
    "reflector":      ((.74, .74, .75), 1, .20, {}),
    "reflector_red":  ((.78, .020, .022), .45, .16, {}),
    "reflector_orange": ((.75, .22, .015), .3, .22, {}),
    "light_tail":     ((.60, .02, .02), 0, .4, {}),
    "light_brake":    ((.60, .02, .02), 0, .4, {}),
    "light_turn_l":   ((.80, .30, .03), 0, .3, {}),
    "light_turn_r":   ((.80, .30, .03), 0, .3, {}),
    "light_head":     ((.80, .80, .78), 0, .25, {}),
    "light_plate":    ((.80, .80, .75), 0, .4, {}),
    "emissive_dash":  ((.10, .13, .12), 0, .35, {}),
    "dash_trim":      ((.34, .345, .35), .5, .30, {}),
    "plate":          ((.72, .72, .70), 0, .45, {}),
    "plate_blue":     ((.020, .070, .36), 0, .45, {}),
    "paint_panda":    ((.245, .420, .560), .0, .30, dict(coat=1.0)),
    "paint_hatch":    ((.42, .43, .44), .55, .30, dict(coat=1.0)),
    "paint_city":     ((.62, .60, .53), .0, .28, dict(coat=1.0)),
    "paint_van":      ((.72, .72, .70), .0, .34, dict(coat=1.0)),
    "paint_ape":      ((.075, .155, .110), .0, .34, dict(coat=1.0)),
    "paint_old":      ((.300, .420, .330), .0, .36, dict(coat=1.0)),
    "helmet_old":     ((.62, .56, .44), 0, .22, {}),
    "screen_far":     ((.20, .22, .23), 0, .12, {}),                       # a clear windscreen from across the road is a piece of grey sky
    "paint_maxi":     ((.100, .105, .112), .4, .32, dict(coat=1.0)),
    "wood":           ((.42, .29, .17), 0, .85, {}),
    "fruit_orange":   ((.78, .27, .03), 0, .45, {}),
    "fruit_green":    ((.22, .36, .06), 0, .40, {}),
    "glass_smoke":    ((.030, .036, .038), 0, .03, dict(alpha=.62)),      # a rear window: dust, reflections, a dark cabin behind it
    "glass_side":     ((.10, .13, .13), 0, .03, dict(alpha=.30)),
    "trim_dark":      ((.028, .028, .030), 0, .70, {}),
    "trim_light":     ((.17, .165, .155), 0, .85, {}),
    "cloth":          ((.045, .047, .052), 0, .92, {}),
    "underbody":      ((.022, .021, .020), 0, .90, {}),
    "lens_red":       ((.40, .012, .014), 0, .12, {}),
    "lens_orange":    ((.62, .16, .012), 0, .12, {}),
    "lamp_shell":     ((.42, .42, .43), .75, .30, {}),
    "lamp_white":     ((.62, .63, .62), .3, .15, {}),
    "glass_dark":     ((.018, .022, .024), 0, .05, {}),
    "sign_card":      ((.80, .76, .66), 0, .85, {}),
    "black_hole":     ((.004, .004, .004), 0, .9, {}),
    "dash_marks":     ((.02, .02, .02), 0, .5, {}),
    "needle":         ((.70, .03, .02), 0, .4, {}),
    "tell_turn":      ((.02, .30, .06), 0, .3, {}),
    "tell_beam":      ((.02, .10, .50), 0, .3, {}),
    "light_turn":     ((.80, .30, .03), 0, .3, {}),
    "light_high":     ((.80, .80, .78), 0, .25, {}),
    "light_position": ((.85, .88, .90), 0, .3, {}),
    "wire":           ((.022, .022, .022), 0, .6, {}),
}


def apply(gloss_paint=None):
    for m in bpy.data.materials:
        key = m.name.split(".")[0]
        if key not in TABLE:
            continue
        c, me, ro, ex = TABLE[key]
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*(gloss_paint if key == "paint" and gloss_paint else c), 1)
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = me, ro
        if ex.get("coat"):
            b.inputs["Coat Weight"].default_value = ex["coat"]; b.inputs["Coat Roughness"].default_value = .03
        if ex.get("alpha"):
            b.inputs["Alpha"].default_value = ex["alpha"]; m.surface_render_method = "BLENDED"
        if key == "sign_card":
            t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = card(); m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
        m.use_backface_culling = key.startswith(("light_", "sign"))      # everything else has thin shells seen from inside: cabins, lamp bowls, fenders
        m.diffuse_color = (*c, 1)


def slim(chunks, lod):
    """Fewer materials for the far levels: lenses become opaque, small lamps are just coloured, clear glass goes."""
    swap = {"glass_red": "light_tail" if lod == 1 else "lens_red", "glass_orange": "lens_orange", "light_brake": None, "light_tail": None, "glass_clear": None, "glass_smoke": "glass_side" if lod == 1 else "glass_dark", "glass_dash": None, "emissive_dash": "glass_dark", "dash_marks": None, "needle": None, "mirror": "chrome", "reflector": "lamp_white"}
    if lod == 2:
        swap["glass_side"] = "glass_dark"
    screens = any(c.mat == "glass_side" for c in chunks); res = []
    for c in chunks:
        m = c.mat; big = np.ptp(c.P, axis=0).max()
        m = (("glass_side" if lod == 1 else "glass_dark") if m == "glass_clear" and screens and big > .42 else swap.get(m, m))
        if m and m.startswith("light_") and m != "light_tail":
            m = "lamp_white" if any(k in m for k in ("head", "high", "position", "plate")) else "lens_orange"
        if m is None or big < (.012 if lod == 1 else .07):
            continue
        q = c.xf(); q.mat = m; res.append(q)
    return res


def sky(dirs, low, bottom=-.10):
    """Directions towards the cameras, spread evenly; low > 1 gathers them near eye level, where they really are."""
    import math
    i = np.arange(dirs); h = bottom + (.98 - bottom) * ((i + .5) / dirs) ** low; r = np.sqrt(np.clip(1 - h * h, 0, 1)); a = i * math.pi * (3 - 5 ** .5); return np.stack([r * np.cos(a), h, r * np.sin(a)], 1)


def solid(chunks):
    from mathutils.bvhtree import BVHTree
    V, F, b = [], [], 0
    for c in chunks:
        if len(c.F) and (not c.mat.startswith("glass_") or c.mat == "glass_dark"):
            V.append(c.P); F.append(c.F + b); b += len(c.P)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist(), all_triangles=True)


def orient(by, outer=False, dirs=36, probe=14):
    """Turn round the parts whose back is what one sees. Cycles draws and lights both sides, a game takes the normal at its word.
    outer: only look from +X, for a wheel on its own."""
    from mathutils import Vector
    chunks = [c for ch in by.values() for c in ch]; tree = solid(chunks); D = sky(dirs * 2 if outer else dirs, 1.8); D = D[D[:, 0] > .15] if outer else D; DV = [Vector(q) for q in D.tolist()]; turned = 0
    for c in chunks:
        if not len(c.F) or c.mat.startswith("glass_") and c.mat != "glass_dark":
            continue
        T = c.P[c.F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(n, axis=1); n = n / np.maximum(ar, 1e-14)[:, None]
        w = np.cumsum(ar); pick = np.unique(np.searchsorted(w, (np.arange(probe) + .5) / probe * w[-1]).clip(0, len(T) - 1)); seen = [0, 0]
        for t in pick:
            q = T[t].mean(0); f = D @ n[t]
            for j in np.where(np.abs(f) > .08)[0].tolist():
                k = f[j] < 0; seen[k] += tree.ray_cast(Vector((q + n[t] * (-5e-4 if k else 5e-4)).tolist()), DV[j], 9)[0] is None
        if seen[1] > 1.5 * seen[0] + 1:
            c.N = -c.N; c.F = c.F[:, ::-1]; turned += 1
    print("TRIS orient", turned, "of", len(chunks)); return by


def cull(by, dirs=70, need=0.0, low=1.0):
    """Drop every triangle no camera above the road can see, so far levels spend their budget on the outline.
    low > 1 gathers the cameras near eye level, where they really are: what hides under an overhang counts again."""
    from mathutils import Vector
    clear = lambda m: m.startswith("glass_") and m != "glass_dark"
    tree = solid([c for ch in by.values() for c in ch]); D = sky(dirs, low); DV = [Vector(q) for q in D.tolist()]
    before = after = 0
    for ch in by.values():
        for c in ch:
            if clear(c.mat):
                continue
            T = c.P[c.F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; mid = T.mean(1); keep = np.zeros(len(T), bool); face = n @ D.T
            for t in range(len(T)):
                spots = [mid[t]] + [mid[t] * .3 + T[t, k] * .7 for k in range(3)] if np.linalg.norm(T[t] - mid[t], axis=1).max() > .03 else [mid[t]]
                for q in spots:
                    o = [Vector((q + n[t] * e).tolist()) for e in (4e-4, -4e-4)]          # thin shells count from both sides
                    js = np.where(np.abs(face[t]) > .03)[0].tolist(); left = max(1, int(need * len(js) / 2))
                    for j in js:
                        left -= tree.ray_cast(o[int(face[t, j] < 0)], DV[j], 6)[0] is None
                        if left <= 0:
                            break
                    if js and left <= 0:
                        keep[t] = True; break
            before += len(T); after += keep.sum(); c.F = c.F[keep]
    print("TRIS cull", before, "->", after)
    return {n: [compact(c) for c in ch if len(c.F)] for n, ch in by.items()}


def compact(c):
    u, i = np.unique(c.F, return_inverse=True); c.P, c.N, c.UV, c.F = c.P[u], c.N[u], c.UV[u], i.reshape(-1, 3); return c


def card():
    """FOR SALE, written with a marker on a piece of cardboard: strokes drawn here, no font."""
    import numpy as np
    from kernel import curve
    L = {"F": [[(.78, .98), (.05, 1), (.08, .5), (.04, 0)], [(.07, .52), (.6, .55)]], "O": [[(.5, 1), (.1, .75), (.06, .3), (.45, 0), (.85, .25), (.88, .72), (.48, 1.01)]], "R": [[(.08, 0), (.1, .5), (.06, 1)], [(.05, .98), (.65, .95), (.7, .6), (.1, .47)], [(.3, .48), (.85, -.03)]],
         "S": [[(.82, .85), (.45, 1.02), (.12, .8), (.4, .54), (.8, .3), (.5, -.02), (.06, .14)]], "A": [[(.02, 0), (.3, .55), (.46, 1.02)], [(.46, 1.02), (.66, .5), (.92, -.02)], [(.18, .34), (.76, .38)]], "L": [[(.1, 1), (.08, .5), (.1, .02)], [(.1, .02), (.75, .05)]], "E": [[(.75, 1), (.08, .97), (.1, .5), (.06, 0), (.8, .04)], [(.1, .51), (.62, .54)]]}
    W, H = 512, 288; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); ink = np.zeros((H, W)); r = np.random.default_rng(4)
    for word, x0, y0, s in (("FOR", 125, 160, 92), ("SALE", 62, 36, 100)):
        for i, ch in enumerate(word):
            ox, oy = x0 + i * s * 1.03 + r.normal() * 3, y0 + r.normal() * 5; k = r.normal() * .05
            for st in L[ch]:
                q = curve(st, 40) if len(st) > 2 else np.linspace(st[0], st[1], 16); q = np.stack([ox + q[:, 0] * s * .84 + q[:, 1] * k * s, oy + q[:, 1] * s * .98 + q[:, 0] * k * s], 1); w = 6.6 + 1.0 * np.sin(np.linspace(0, 4, len(q)) + r.random() * 6)
                for (a, b), ww in zip(q, w):
                    ink = np.maximum(ink, np.clip(ww + .8 - np.hypot(xx - a, yy - b), 0, 1))
    n = r.random((H // 8, W // 8)).repeat(8, 0).repeat(8, 1); fib = r.random((H, W)); base = np.array([.70, .62, .47]) * (.92 + .10 * n + .08 * fib)[..., None]; ink = ink * (.86 + .12 * fib)
    px = np.ones((H, W, 4), np.float32); px[..., :3] = base * (1 - ink[..., None]) + np.array([.02, .022, .03]) * ink[..., None]; px[..., :3] = np.where(px[..., :3] < .0031, px[..., :3] * 12.92, 1.055 * px[..., :3] ** (1 / 2.4) - .055)
    im = bpy.data.images.new("sign_card", W, H); im.pixels.foreach_set(px.ravel()); im.pack(); return im


def variant(name):
    """The found scooter wears black: same material name, so the game does not care which body it has."""
    if "paint_" + name in TABLE:
        TABLE["paint"] = TABLE["paint_" + name]
    TABLE["paint_flat"] = TABLE["paint"]                          # small painted parts that go with the atlas on far levels
