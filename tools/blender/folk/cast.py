"""The people who live round here: bodies, clothes and hair for about a dozen strangers, light enough to have twenty at once.
   BLENDER_USER_RESOURCES=<where MPFB lives> blender -b --factory-startup -P tools/blender/folk/cast.py -- <wardrobe> <out dir> [names]
<wardrobe> is the folder with `clothes/` and `hair/` of the MakeHuman system assets (CC0). Bodies come from MPFB (CC0), each with an age,
a weight and a sex of its own; nobody is anybody. Everything is written in the pose the body is born in, with its weights: the moves come
from moves.py, the colours are chosen in the game, so that one coat is worn by three different women."""

import sys, os, glob, math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../luca"))
import bpy, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import addon_utils

A = sys.argv[sys.argv.index("--") + 1 :]
WARD, OUT, ONLY = A[0], A[1], A[2:]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True)
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService
import fk

BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"] + [
    f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")
]
REG = dict(skin=0, hair=1, top=2, legs=3, shoe=4, second=5, eye=6, sole=7)
# What each piece of clothing is made of, and whether its picture says something about the folds (some only carry a drawing).
PIECES = dict(
    female_casualsuit01=("top", "legs"),
    female_casualsuit02=("legs", "top", "legs"),
    female_elegantsuit01=("top", "legs"),
    female_sportsuit01=("top", "legs"),
    male_casualsuit01=("shirt+jeans",),
    male_casualsuit02=("top", "legs"),
    male_casualsuit03=("top", "legs"),
    male_casualsuit04=("legs", "top"),
    male_casualsuit05=("top", "legs", "second", "top"),
    male_casualsuit06=("top", "legs"),
    male_elegantsuit01=("suit", "legs"),
    male_worksuit01=("legs", "second", "legs", "legs", "legs", "legs"),
)
FOLDS = {"male_casualsuit01": "diffuse", "male_casualsuit05": "diffuse", "male_worksuit01": "diffuse"}
CAST = {
    "man": dict(g=1, age=0.52, weight=0.52, muscle=0.5, suit="male_casualsuit01", hair="short02", shoes="shoes04"),
    "jacket": dict(g=1, age=0.66, weight=0.62, muscle=0.45, suit="male_casualsuit05", hair="short02", shoes="shoes05"),
    "big": dict(g=1, age=0.72, weight=1.0, muscle=0.42, suit="male_worksuit01", hair=None, shoes="shoes01", bald=True, beard=0.55),
    "elder": dict(g=1, age=0.96, weight=0.66, muscle=0.3, suit="male_casualsuit02", hair="short04", shoes="shoes02", cap=True, thick=0.012),
    "youth": dict(
        g=1, age=0.41, weight=0.36, muscle=0.45, suit="male_casualsuit02", hair="afro01", shoes="shoes06", hood=True, thick=0.013
    ),
    "suit": dict(g=1, age=0.6, weight=0.6, muscle=0.45, suit="male_elegantsuit01", hair="short01", shoes="shoes03"),
    "runner": dict(g=1, age=0.45, weight=0.34, muscle=0.68, suit="male_casualsuit06", hair="short04", shoes="shoes06", shorts=0.60),
    "woman": dict(
        g=0, age=0.55, weight=0.45, muscle=0.45, suit="female_elegantsuit01", hair="long01", shoes="shoes04", coat=0.56, tights=True
    ),
    "lady": dict(
        g=0,
        age=0.93,
        weight=0.92,
        muscle=0.35,
        suit="female_elegantsuit01",
        hair="short02",
        shoes="shoes04",
        bun=True,
        coat=0.50,
        bare=True,
    ),
    "girl": dict(
        g=0,
        age=0.38,
        weight=0.42,
        muscle=0.45,
        suit="female_casualsuit01",
        hair="ponytail01",
        shoes="shoes06",
        pack=True,
        sleeves=True,
        thick=0.010,
    ),
    "tourist": dict(g=0, age=0.5, weight=0.56, muscle=0.45, suit="female_casualsuit02", hair="bob02", shoes="shoes05", bare=True),
}
TRIS = dict(head=(760, 190), hand=(170, 34), limb=(300, 90), suit=(1700, 420), shoe=(220, 64), hair=(620, 130), extra=(1, 0.4))
_px = {}


def picture(path):
    if path not in _px:
        im = bpy.data.images.load(os.path.abspath(path))
        w, h = im.size
        p = np.empty(w * h * 4, "f4")
        im.pixels.foreach_get(p)
        _px[path] = np.nan_to_num(p).reshape(h, w, 4)[..., :3]
        bpy.data.images.remove(im)
    return _px[path]


def look_up(path, uv, blur=6):
    """The colour of a picture at each point, averaged over a few pixels because a vertex stands for a hand of cloth."""
    p = picture(path)
    h, w = p.shape[:2]
    s = 0
    for a in range(-1, 2):
        for b in range(-1, 2):
            s = (
                s
                + p[
                    (np.clip(uv[:, 1] % 1 * h + a * blur, 0, h - 1)).astype(int),
                    (np.clip(uv[:, 0] % 1 * w + b * blur, 0, w - 1)).astype(int),
                ]
            )
    return s / 9


class Piece:
    """A mesh in numpy: points, triangles, region, shade (three numbers round 1), weights on the 22 bones."""

    def __init__(s, V, F, reg, sh=None, W=None):
        s.V, s.F = np.asarray(V, float), np.asarray(F, int).reshape(-1, 3)
        n = len(s.V)
        s.reg = np.broadcast_to(np.asarray(reg, int), n).copy()
        s.sh = (
            np.ones((n, 3))
            if sh is None
            else np.broadcast_to(np.asarray(sh, float).reshape(-1, 1) if np.ndim(sh) == 1 else sh, (n, 3)).copy()
        )
        s.W = np.zeros((n, 22)) if W is None else W

    def keep(s, f):
        F = s.F[f]
        u = np.unique(F)
        m = np.full(len(s.V), -1)
        m[u] = np.arange(len(u))
        return Piece(s.V[u], m[F], s.reg[u], s.sh[u], s.W[u])

    def hang(s, bone):
        s.W[:] = 0
        s.W[:, BONES.index(bone)] = 1
        return s

    def tris(s):
        return len(s.F)

    def normals(s):
        n = np.zeros_like(s.V)
        g = np.cross(s.V[s.F[:, 1]] - s.V[s.F[:, 0]], s.V[s.F[:, 2]] - s.V[s.F[:, 0]])
        [np.add.at(n, s.F[:, i], g) for i in range(3)]
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


def join(ps):
    ps = [p for p in ps if p is not None and len(p.F)]
    o = np.cumsum([0] + [len(p.V) for p in ps])
    return Piece(
        np.vstack([p.V for p in ps]),
        np.vstack([p.F + k for p, k in zip(ps, o)]),
        np.concatenate([p.reg for p in ps]),
        np.vstack([p.sh for p in ps]),
        np.vstack([p.W for p in ps]),
    )


def thin(p, tris, voxel=0.0):
    """Fewer triangles, same shape: Blender does the shape, what was painted is read again from the closest points."""
    if p.tris() <= tris and not voxel:
        return p
    me = bpy.data.meshes.new("t")
    me.from_pydata(p.V.tolist(), [], p.F.tolist())
    o = bpy.data.objects.new("t", me)
    bpy.context.scene.collection.objects.link(o)
    if voxel:
        m = o.modifiers.new("r", "REMESH")
        m.mode = "VOXEL"
        m.voxel_size = voxel
        m = o.modifiers.new("s", "SMOOTH")
        m.iterations = 5
        m.factor = 0.5
    else:
        m = o.modifiers.new("w", "WELD")
        m.merge_threshold = 1e-5
    bpy.context.view_layer.update()
    n = len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh().loop_triangles) or 1
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = min(1, tris / n)
    d.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles()
    V = np.array([v.co for v in e.vertices])
    F = np.array([t.vertices for t in e.loop_triangles])
    bpy.data.objects.remove(o)
    k = KDTree(len(p.V))
    [k.insert(v, i) for i, v in enumerate(p.V)]
    k.balance()
    q = Piece(V, F, 0)
    r = max(0.006, 0.35 * float(np.median(np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1))))
    for i, v in enumerate(V):
        c, j, dist = k.find(v)
        near = [x[1] for x in k.find_range(v, dist + r)] or [j]
        near = [x for x in near if p.reg[x] == p.reg[j]]
        q.reg[i] = p.reg[j]
        q.sh[i] = p.sh[near].mean(0)
        q.W[i] = p.W[near].mean(0)
    return q


def read(o, names=None, only=None):
    """A Blender object as a Piece, with the fingers' share given to the hand."""
    me = o.data
    me.calc_loop_triangles()
    M = np.array(o.matrix_world)
    V = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
    F = np.array([t.vertices for t in me.loop_triangles])
    p = Piece(V, F, 0)
    raw = {}
    for g in o.vertex_groups:
        n = g.name
        b = (
            n
            if n in BONES
            else "pelvis"
            if n == "root"
            else "spine_03"
            if n == "backpack"
            else f"hand_{n[-1]}"
            if any(n.startswith(f) for f in fk.FINGERS + ("thumb",))
            else None
        )
        if b:
            raw[g.index] = (BONES.index(b), n)
    full = {}
    for v in me.vertices:
        for g in v.groups:
            if g.group in raw:
                p.W[v.index, raw[g.group][0]] += g.weight
                full.setdefault(raw[g.group][1], []).append((v.index, g.weight))
    p.W /= np.maximum(p.W.sum(1, keepdims=True), 1e-9)
    uv = np.zeros((len(V), 2))
    if me.uv_layers:
        a = np.empty(len(me.loops) * 2, "f4")
        me.uv_layers[0].data.foreach_get("uv", a)
        i = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", i)
        uv[i] = a.reshape(-1, 2)
    return p, uv, full


def loose(p):
    r = np.arange(len(p.V))
    while True:
        m = r[p.F].min(1)
        q = r.copy()
        [np.minimum.at(q, p.F[:, i], m) for i in range(3)]
        if (q == r).all():
            return r
        r = q


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ball(n=2):
    import bmesh

    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=n, radius=1)
    V = np.array([v.co for v in b.verts])
    F = np.array([[v.index for v in f.verts] for f in b.faces])
    b.free()
    return V, F


def shell(p, c, skull, brow, short=False, reach=0.17):
    """Hair as one skin: seen from the middle of the head, how far it goes in each direction. Cards one sees through become a mass.
    It is one mass: whatever hole the cards leave is closed, bone never shows through, and the rim lies down on the head
    instead of ending in splinters. `skull(direction)`: how far the bone is that way, or None; `brow`: how high above `c` the forehead begins; `short`: ears and nape are out."""
    V, F = ball(5)
    d = p.V - c
    l = np.linalg.norm(d, axis=1)
    d /= l[:, None]
    r, seen, sh = np.zeros(len(V)), np.zeros(len(V), bool), np.ones(len(V))
    near = [set() for _ in V]
    for a, b, e in F:
        near[a].update((b, e))
        near[b].update((a, e))
        near[e].update((a, b))
    near = [np.array(sorted(x)) for x in near]
    even = lambda q, n: [q := np.array([0.4 * q[i] + 0.6 * q[k].mean(0) for i, k in enumerate(near)]) for _ in range(n)][-1]
    for i, v in enumerate(V):
        k = d @ v
        on = k > math.cos(reach)
        if on.sum() < 3:
            continue
        w = np.exp((k[on] - k.max()) * 260)
        far = l[on]
        q = np.quantile(far, 0.8)
        r[i] = (w * np.minimum(far, q)).sum() / w.sum() * 0.35 + q * 0.65 + 0.004
        sh[i] = (w * p.sh[on, 0]).sum() / w.sum()
        seen[i] = k.max() > math.cos(reach * 0.55)
    bone = np.array([skull(v) or 0 for v in V])
    up = V[:, 2] * np.where(bone > 0, bone, 0.1)
    front = np.abs(np.arctan2(V[:, 0], -V[:, 1]))
    seen = even(seen.astype(float), 5) > 0.5
    seen[(front < 0.98 - 0.25 * smooth(0, brow, up)) & (up < brow)] = False
    if short:
        seen[((front < 1.95) & (up < brow - 0.034 + 0.02 * smooth(1.2, 0.98, front))) | (up < brow - 0.105)] = False
    left = set(np.nonzero(~seen)[0])
    face = int(np.argmax(-V[:, 1] - 0.2 * V[:, 2]))  # the only way out is the one for the face: every other gap is a hole
    while left:
        a = left.pop()
        one, todo = [a], [a]
        while todo:
            for k in near[todo.pop()]:
                if k in left:
                    left.remove(k)
                    one.append(k)
                    todo.append(k)
        if face not in one:
            seen[one] = True
    known = r > 0
    for _ in range(40):
        r = np.where(known, r, [(r[k].sum() / max((r[k] > 0).sum(), 1)) for k in near])
    r = even(r, 4)
    deep = even(seen.astype(float), 6)
    r = np.maximum(r, bone + 0.009)
    lie = smooth(0.80, 0.50, deep) * (bone > 0)
    r = r * (1 - lie) + (bone + 0.003) * lie
    f = F[seen[F].all(1)]
    q = Piece(c + V * r[:, None], f, REG["hair"], sh).keep(np.ones(len(f), bool))
    e = np.sort(np.vstack([q.F[:, [0, 1]], q.F[:, [1, 2]], q.F[:, [2, 0]]]), 1)
    e, n = np.unique(e, axis=0, return_counts=True)
    e = e[n == 1]  # the rim is cut by a barber, not by the triangles
    for _ in range(14):
        m, n = np.zeros_like(q.V), np.zeros(len(q.V))
        [(np.add.at(m, e[:, i], q.V[e[:, 1 - i]]), np.add.at(n, e[:, i], 1)) for i in (0, 1)]
        on = n > 0
        q.V[on] = 0.5 * q.V[on] + 0.5 * m[on] / n[on][:, None]
    return q


def cloth_map(p, H, floor):
    """Where each point of the clothes lies on the one picture of folds every stranger shares (folds.py): a sleeve, a trouser leg, a
    chest. From the front to the back and no further, the other side is its mirror, so there is no seam to hide. A point between two
    pieces, or two colours, becomes two points: a shirt ends where the trousers begin. Returns the piece and the picture coordinates."""
    b = BONES.index
    lim = {
        0: [f"{k}_l" for k in ("upperarm", "lowerarm", "hand")],
        1: [f"{k}_r" for k in ("upperarm", "lowerarm", "hand")],
        2: [f"{k}_l" for k in ("thigh", "calf", "foot", "ball")],
        3: [f"{k}_r" for k in ("thigh", "calf", "foot", "ball")],
    }
    w = np.stack([p.W[:, [b(k) for k in v]].sum(1) for v in lim.values()], 1)
    own = np.where(w.max(1) > 0.5, w.argmax(1), 4)
    cloth = np.isin(p.reg, [REG["top"], REG["legs"], REG["second"]]) & (p.W[:, b("head")] < 0.4)
    own = np.where((own >= 2) & (own < 4) & (p.reg != REG["legs"]), 4, own)
    own[~cloth] = 5
    k = own[p.F]
    part = np.where(k[:, 1] == k[:, 2], k[:, 1], k[:, 0])
    g = p.reg[p.F]
    g = np.where(g[:, 1] == g[:, 2], g[:, 1], g[:, 0])
    # a hem is a line, not the teeth of the triangles it runs through: the points between two colours are pulled into line with their neighbours
    e = np.sort(np.vstack([p.F[:, [0, 1]], p.F[:, [1, 2]], p.F[:, [2, 0]]]), 1)
    c = np.tile(np.where(np.isin(g, [REG["top"], REG["legs"], REG["second"]]), g, -1), 3)
    o = np.lexsort((e[:, 1], e[:, 0]))
    e, c = e[o], c[o]
    same = (e[1:] == e[:-1]).all(1) & (c[1:] != c[:-1]) & (c[1:] >= 0) & (c[:-1] >= 0)
    e = e[1:][same]
    for _ in range(10):
        if not len(e):
            break
        m, n = np.zeros_like(p.V), np.zeros(len(p.V))
        [(np.add.at(m, e[:, i], p.V[e[:, 1 - i]]), np.add.at(n, e[:, i], 1)) for i in (0, 1)]
        on = n > 1
        p.V[on] = 0.5 * p.V[on] + 0.5 * m[on] / n[on][:, None]
    key = p.F * 48 + part[:, None] * 8 + g[:, None]
    u, inv = np.unique(key, return_inverse=True)
    at, cls = u // 48, u % 48 // 8
    q = Piece(p.V[at], inv.reshape(-1, 3), u % 8, p.sh[at], p.W[at])
    uv = np.zeros((len(at), 2))
    uv[:] = (0.97, 0.5)
    for c, (a, e, u0, u1) in {
        0: ("upperarm_l", "hand_l", 0.01, 0.24),
        1: ("upperarm_r", "hand_r", 0.01, 0.24),
        2: ("thigh_l", "foot_l", 0.26, 0.49),
        3: ("thigh_r", "foot_r", 0.26, 0.49),
    }.items():
        on = cls == c
        A, m, E = H[a], H[a.replace("upperarm", "lowerarm").replace("thigh", "calf")], H[e]
        v = q.V[on]
        t0 = ((v - A) @ (m - A)) / ((m - A) @ (m - A))
        t1 = ((v - m) @ (E - m)) / ((E - m) @ (E - m))
        t = np.where(t0 < 1, t0 * 0.5, 0.5 + np.clip(t1, 0, 2) * 0.5)
        axis = np.where((t0 < 1)[:, None], A + (m - A) * t0[:, None], m + (E - m) * t1[:, None])
        d = v - axis
        k = (E - A) / np.linalg.norm(E - A)
        front = np.array([0, -1.0, 0]) - k * -k[1]
        front /= np.linalg.norm(front)
        side = np.cross(k, front)
        a_ = np.abs(np.arctan2(d @ side, d @ front)) / math.pi
        uv[on] = np.stack([u0 + (u1 - u0) * a_, 0.02 + 0.96 * np.clip((t + 0.08) / 1.14, 0, 1)], 1)
    on = cls == 4
    v = q.V[on]
    mid = H["spine_02"][1]
    a_ = np.abs(np.arctan2(v[:, 0] * 0.72, -(v[:, 1] - mid))) / math.pi
    uv[on] = np.stack([0.51 + 0.38 * a_, 0.02 + 0.96 * np.clip((H["neck_01"][2] + 0.06 - v[:, 2]) / 0.95, 0, 1)], 1)
    return q, uv, at


def grid(P, close=True):
    """Rings of points, one under the other, stitched."""
    n, m = P.shape[:2]
    F = []
    for i in range(n - 1):
        for j in range(m if close else m - 1):
            a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j
            F += [(a, d, c), (a, c, b)]
    return P.reshape(-1, 3), np.array(F)


def build(name, c, seed):
    rng = np.random.default_rng(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True)
    m = TargetService.get_default_macro_info_dict()
    m.update(gender=float(c["g"]), age=c["age"], muscle=c["muscle"], weight=c["weight"], proportions=0.55, height=0.5)
    m["race"] = dict(asian=0.0, caucasian=1.0, african=0.0)
    human = HumanService.create_human(macro_detail_dict=m, scale=0.1)
    TargetService.bake_targets(human)
    rig = HumanService.add_builtin_rig(human, "game_engine")
    rig.data.bones["Root"].name = "root"
    wear = lambda kind, n, t: HumanService.add_mhclo_asset(
        glob.glob(f"{WARD}/{kind}/{n}/*.mhclo")[0], human, asset_type=t, subdiv_levels=0, material_type="MAKESKIN"
    )
    suit = wear("clothes", c["suit"], "Clothes")
    shoes = wear("clothes", c["shoes"], "Clothes")
    hair = wear("hair", c["hair"], "Hair") if c["hair"] else None
    eyes = wear("eyes", "low-poly", "Eyes")
    bpy.context.view_layer.update()
    sk = fk.Skeleton(rig)
    H = {b: np.array(rig.matrix_world @ v) for b, v in sk.head.items()}
    T = {b: np.array(rig.matrix_world @ v) for b, v in sk.tail.items()}
    body, uv, full = read(human)
    g = human.vertex_groups["body"].index
    inside = np.array([any(x.group == g for x in v.groups) for v in human.data.vertices])
    keep = inside[body.F].all(1)
    # hands half closed, as hands are when nobody thinks about them
    pose = fk.Pose(sk)
    for s in "lr":
        fk.curl(pose, s, dict(index=(20, 30, 18), middle=(28, 38, 24), ring=(34, 44, 28), pinky=(40, 48, 30)))
        fk.thumb(pose, s, (14, 14, 14), 8)
    G, P = pose.solve()
    V = body.V.copy()
    for s in "lr":
        fing = [b for b in full if b.endswith("_" + s) and b.split("_")[0] in fk.FINGERS + ("thumb",)]
        w = {}
        d = np.zeros_like(V)
        for b in fing:
            R = np.array(G[b])
            h, q = np.array(sk.head[b]), np.array(P[b])
            for i, k in full[b]:
                d[i] += k * (R @ (body.V[i] - h) + q - body.V[i])
        V += d
    body.V = V
    skin = os.path.join(os.path.dirname(WARD.rstrip("/")), "mh-assets/skins/young_caucasian_male/young_lightskinned_male_diffuse.png")
    tone = look_up(skin, uv, 4)
    mean = tone[inside].mean(0)
    body.sh = np.clip((tone / mean) ** 1.25, 0.35, 1.6)
    # clothes: which piece is what
    S, uv, _ = read(suit)
    parts = loose(S)
    order = sorted(set(parts), key=lambda k: -(parts == k).sum())
    kinds = PIECES[c["suit"]]
    pic = glob.glob(f"{WARD}/clothes/{c['suit']}/*{FOLDS.get(c['suit'], 'ao')}.png")
    tone = look_up(pic[0], uv, 5).mean(1) if pic else np.ones(len(S.V))
    waist = H["spine_01"][2]
    for k, r in enumerate(order):
        on = parts == r
        what = kinds[min(k, len(kinds) - 1)]
        t = tone[on] / max(tone[on].mean(), 1e-3)
        S.sh[on] = np.clip(t ** (0.8 if FOLDS.get(c["suit"]) else 1.1), 0.5, 1.45)[:, None]
        if what == "shirt+jeans":
            S.reg[on] = np.where(S.V[on][:, 2] > waist - 0.055, REG["top"], REG["legs"])
        elif what == "suit":
            b = look_up(glob.glob(f"{WARD}/clothes/{c['suit']}/*diffuse.png")[0], uv, 2).mean(1)[on]
            S.reg[on] = np.where(b > 0.42, REG["second"], REG["top"])
            S.sh[on] = np.clip(np.where(b > 0.42, b / 0.75, b / 0.17) ** 0.6, 0.55, 1.3)[:, None]
        else:
            S.reg[on] = REG[what]
    if c.get("shorts"):
        cut = H["calf_l"][2] + (H["thigh_l"][2] - H["calf_l"][2]) * (1 - c["shorts"])
        S = S.keep(~((S.reg == REG["legs"]) & (S.V[:, 2] < cut))[S.F].any(1))
        low = (S.reg == REG["legs"]) & (S.V[:, 2] < cut + 0.05)
        S.V[low, 2] = np.where(S.V[low, 2] < cut + 0.018, cut, S.V[low, 2])
        low = (S.reg == REG["legs"]) & (S.V[:, 2] < cut + 0.22)
        ax = np.where(S.V[:, 0] > 0, 1, -1) * abs(H["thigh_l"][0] * 0.6 + H["calf_l"][0] * 0.4)
        d = np.stack([S.V[:, 0] - ax, S.V[:, 1] - H["thigh_l"][1], 0 * ax], 1)
        d /= np.maximum(np.linalg.norm(d, axis=1), 0.02)[:, None]
        S.V[low] += (d * smooth(cut + 0.22, cut, S.V[:, 2])[:, None] * 0.020)[low]
    if c.get("thick"):
        N = S.normals()
        on = S.reg == REG["top"]
        S.V[on] += N[on] * c["thick"]
    # everything the cloth hides goes: a ray from the skin outwards meets it
    N = body.normals()
    tree = BVHTree.FromPolygons(S.V.tolist(), S.F.tolist())
    hid = np.zeros(len(body.V), bool)
    for i in np.nonzero(inside)[0]:
        hid[i] = any(tree.ray_cast(Vector(body.V[i]), Vector(N[i] * k), r)[0] is not None for k, r in ((1, 0.10), (-1, 0.035)))
    gone = {g.index for g in human.vertex_groups if g.name.lower().startswith("delete")}
    hid |= np.array([any(x.group in gone for x in v.groups) for v in human.data.vertices]) & (
        (body.V[:, 2] > cut + 0.03) if c.get("shorts") else True
    )
    feet = body.V[:, 2] < H["foot_l"][2] - (0.01 if not c.get("bare") else 0.05)
    hid &= ~((body.V[:, 2] < H["foot_l"][2] + 0.16) & bool(c.get("bare")))
    hid |= feet
    headz = H["neck_01"][2] + 0.02
    hid &= ~(body.V[:, 2] > H["head"][2] - 0.02)
    keep &= ~hid[body.F].all(1)
    q = body.V - H["head"]
    h, f_, s_ = q[:, 2], -q[:, 1], q[:, 0]
    near = body.V[:, 2] > H["head"][2] - 0.12
    top = body.V[inside][:, 2].max() - H["head"][2]
    eye = read(eyes)[0].V[:, 2].mean() - H["head"][2]
    brow = near & (np.abs(h - eye - 0.021) < 0.007) & (f_ > 0.05) & (np.abs(np.abs(s_) - 0.033) < 0.024)
    body.sh[brow] *= 0.42
    if c.get("beard"):
        chin = (
            near
            & (h < eye - 0.050 + 0.35 * np.maximum(np.abs(s_) - 0.02, 0))
            & (h > eye - 0.135)
            & (f_ > 0.005)
            & ~((np.abs(h - eye + 0.072) < 0.008) & (np.abs(s_) < 0.022))
        )
        body.reg[chin] = REG["hair"]
        body.sh[chin] = 0.9
        body.V[chin] += N[chin] * 0.007
    if c.get("bald"):
        crown = near & (h > eye - 0.045) & (h < eye + 0.055) & (f_ < 0.02) & (h - 1.2 * f_ > eye + 0.01)
        body.reg[crown] = REG["hair"]
        body.sh[crown] = 1.0
        body.V[crown] += N[crown] * 0.006
    if hair:
        K, uv, _ = read(hair)
        K.reg[:] = REG["hair"]
        t = look_up(glob.glob(f"{WARD}/hair/{c['hair']}/*diffuse.png")[0], uv, 3).mean(1)
        K.sh = np.clip(t / max(t.mean(), 1e-3), 0.5, 1.5)[:, None] * np.ones(3)
        K0 = K.V.copy()
        o = np.array([0, H["head"][1] + 0.012, H["head"][2] + 0.09])
        bone = BVHTree.FromPolygons(body.V.tolist(), body.F[inside[body.F].all(1)].tolist())
        K = shell(
            K,
            o,
            lambda v: bone.ray_cast(Vector(o), Vector(v), 0.3)[3] if v[2] > -0.55 else None,
            eye - 0.09 + 0.040,
            short=c["g"] == 1 and c["hair"].startswith("short"),
        )
        if c["hair"] == "long01":
            end = H["neck_01"][2] - 0.11
            low = K.V[:, 2] < end
            K.V[low, 2] = end - 0.10 * (end - K.V[low, 2]) - 0.012 * np.cos(K.V[low, 0] * 40)
            K = K.keep((K.V[K.F][:, :, 2] > end - 0.020).any(1))
        low = smooth(H["neck_01"][2] + 0.03, H["neck_01"][2] - 0.10, K.V[:, 2])
        K.hang("head")
        K.W[:, BONES.index("head")] = 1 - low
        K.W[:, BONES.index("spine_03")] = low
        o = np.array([0, H["head"][1] + 0.012, H["head"][2] + 0.09])
        tr = BVHTree.FromPolygons(K.V.tolist(), K.F.tolist())
        cards = KDTree(len(K0))
        [cards.insert(v, i) for i, v in enumerate(K0)]
        cards.balance()
        for i in np.nonzero(near & inside)[0]:
            d = body.V[i] - o
            l = np.linalg.norm(d)
            g_ = tr.ray_cast(Vector(o), Vector(d / l), 0.4)
            close = cards.find(body.V[i])[2] < 0.022 and (h[i] > eye + 0.042 or f_[i] < 0.015) and h[i] > eye - 0.09
            if g_[0] is not None:
                body.V[i] = o + d / l * min(l, max(g_[3] - 0.004, l - 0.012))
            if close:
                body.reg[i] = REG["hair"]
                body.sh[i] = 0.85
    more = []
    crown = body.V[inside][:, 2].max()
    hc = np.array([0, body.V[near & inside][:, 1].mean() + 0.0, 0])
    R = lambda P, reg, sh=None, bone="head": Piece(P[0], P[1], REG[reg], sh).hang(bone)
    if c.get("cap"):
        K.V[:, 2] = np.minimum(K.V[:, 2], crown - 0.050)
        K.V *= np.where(K.V[:, 2:] > crown - 0.085, [0.90, 0.97, 1], 1)
        for i in np.nonzero(near & inside & (body.V[:, 2] > crown - 0.075))[0]:
            body.V[i] = body.V[i] * [0.93, 0.93, 1] - [0, 0, 0.010 + 0.1 * max(0, body.V[i][2] - crown + 0.06)]
        b = ball(3)
        V, F = b
        F = F[(V[F][:, :, 2] > -0.12).all(1)]
        yb, yf = body.V[near & inside][:, 1].max(), body.V[near & inside & (body.V[:, 2] > crown - 0.09)][:, 1].min()
        cy = (yb + yf) / 2
        ry = (yb - yf) / 2 + 0.020
        w = V * [0.098, ry, 0.062] + [0, cy - 0.006, crown - 0.052]
        w[:, 2] += -0.16 * np.maximum(cy - w[:, 1], 0)
        more.append(R((w, F), "second", 1 - 0.3 * smooth(0.1, -0.1, V[:, 2])))
        a = np.linspace(-1.15, 1.15, 9)
        rim = np.stack([np.sin(a) * 0.088, cy - np.cos(a) * (ry - 0.012), np.full(9, crown - 0.062)], 1)
        out = np.stack([np.sin(a) * 0.086, cy - np.cos(a) * (ry + 0.042) - 0.004, np.full(9, crown - 0.083)], 1)
        more += [R(grid(np.stack(x), False), "second", 0.8) for x in ((rim, out), (out - [0, 0, 0.004], rim - [0, 0, 0.004]))]
    face = body.keep(keep)
    isH = near[np.nonzero(np.isin(np.arange(len(body.V)), np.unique(body.F[keep])))[0]]
    hands = (
        np.minimum(
            np.linalg.norm(face.V - (H["hand_l"] * 0.3 + H["middle_01_l"] * 0.7), axis=1),
            np.linalg.norm(face.V - (H["hand_r"] * 0.3 + H["middle_01_r"] * 0.7), axis=1),
        )
        < 0.13
    )
    fh, fa = isH[face.F].all(1), hands[face.F].all(1) & ~isH[face.F].all(1)
    side = face.V[:, 0] > 0
    parts0 = (
        [("head", face.keep(fh))]
        + [("hand", face.keep(fa & (side[face.F].all(1) == b))) for b in (True, False)]
        + ([("limb", face.keep(~fh & ~fa))] if (~fh & ~fa).any() else [])
    )
    if not (c.get("tights") or c.get("bare") or c.get("shorts")):  # whatever skin still shows below a jacket is trousers
        for k, p in parts0:
            if k != "head":
                on = p.W[:, [BONES.index(b) for b in ("pelvis", "spine_01", "thigh_l", "thigh_r", "calf_l", "calf_r")]].sum(1) > 0.5
                p.reg[on] = REG["legs"]
                p.sh[on] = 0.8
    if c.get("tights"):
        for k, p in parts0:
            if k == "limb":
                on = p.V[:, 2] < H["pelvis"][2]
                p.reg[on] = REG["sole"]
                p.sh[on] = 1
    B, uv, _ = read(shoes)
    B.sh = np.clip(look_up(glob.glob(f"{WARD}/clothes/{c['shoes']}/*diffuse.png")[0], uv, 2).mean(1) / 0.32, 0.4, 1.8)[:, None] * np.ones(3)
    B.reg[:] = REG["shoe"]
    B = B if c.get("shorts") else B.keep(np.isin(loose(B), np.unique(loose(B)[B.V[:, 2] < B.V[:, 2].min() + 0.03]))[B.F].all(1))
    floor = B.V[:, 2].min()
    B.sh[B.V[:, 2] < floor + 0.012] *= 0.5
    parts0.append(("shoe", B))
    E, uv, _ = read(eyes)
    r = np.minimum(
        np.linalg.norm(E.V - E.V[E.V[:, 0] > 0][np.argmin(E.V[E.V[:, 0] > 0][:, 1])], axis=1),
        np.linalg.norm(E.V - E.V[E.V[:, 0] < 0][np.argmin(E.V[E.V[:, 0] < 0][:, 1])], axis=1),
    )
    E.reg[:] = REG["eye"]
    E.sh = np.where(r < 0.0065, 0.12, 1.0)[:, None] * np.ones(3)
    E.hang("head")
    lod0 = [E.keep((E.V[:, 1] < E.V[:, 1].min() + 0.012)[E.F].all(1))]
    parts0.append(("suit", S))
    if hair:
        parts0.append(("hair", K))
    if c.get("bun"):
        b = ball(2)
        more.append(
            R(
                (b[0] * [0.046, 0.038, 0.044] + [0, body.V[near & inside][:, 1].max() + 0.018, crown - 0.075], b[1]),
                "hair",
                1 - 0.25 * np.abs(np.sin(b[0][:, 2] * 7 + b[0][:, 0] * 5)),
                "head",
            )
        )
    if c.get("hood"):
        b = ball(3)
        V, F = b
        w = V * [0.112, 0.070, 0.080]
        w[:, 2] -= 0.5 * np.maximum(w[:, 1], 0)
        w[:, 1] += -0.35 * np.abs(w[:, 0])
        w += [0, H["neck_01"][1] + 0.085, H["neck_01"][2] - 0.035]
        more.append(R((w, F), "top", 1 - 0.35 * smooth(0.2, 0.9, V[:, 2]) * smooth(0.8, 0.2, np.abs(V[:, 0])), "spine_03"))
    if c.get("pack"):
        b = ball(3)
        V, F = b
        w = np.sign(V) * np.abs(V) ** 0.55
        back = S.V[(np.abs(S.V[:, 0]) < 0.1) & (S.V[:, 2] > H["spine_02"][2]) & (S.V[:, 2] < H["neck_01"][2] - 0.06)][:, 1].max()
        w = w * [0.135, 0.062, 0.19]
        w[:, 0] *= 1 - 0.12 * smooth(0, 0.19, w[:, 2])
        more.append(
            R(
                (w + [0, back + 0.050, H["spine_03"][2] + 0.055], F),
                "second",
                1 - 0.3 * smooth(0.02, 0.0, np.abs(w[:, 2] - 0.03)),
                "spine_03",
            )
        )
        for s in (1, -1):
            z = np.linspace(-0.13, 0.24, 9)
            tr = BVHTree.FromPolygons(S.V.tolist(), S.F.tolist())
            P = []
            for k in z:
                x = s * (0.088 + 0.02 * smooth(0.1, -0.13, k))
                h_ = tr.ray_cast(Vector((x, -1, H["spine_03"][2] + k)), Vector((0, 1, 0)))
                y = h_[0].y if h_[0] else -0.1
                P.append([(x - 0.017, y - 0.006, H["spine_03"][2] + k), (x + 0.017, y - 0.006, H["spine_03"][2] + k)])
            V, F = grid(np.array(P), False)
            more.append(R((V, F[:, ::-1]), "second", 0.8, "spine_03"))
            more.append(R((V, F), "second", 0.8, "spine_03"))
    if c.get("sleeves"):  # a tee becomes a jumper: the arms get a sleeve of their own
        for s in "lr":
            a, b = H[f"upperarm_{s}"], H[f"lowerarm_{s}"]
            w = H[f"hand_{s}"]
            P, WW = [], []
            for t in np.linspace(0.35, 1.93, 8):
                q0, q1, k = (a, b, t) if t < 1 else (b, w, t - 1)
                o = q0 + (q1 - q0) * k
                d = (b - a) / np.linalg.norm(b - a) * (1 - smooth(0.8, 1.2, t)) + (w - b) / np.linalg.norm(w - b) * smooth(0.8, 1.2, t)
                d /= np.linalg.norm(d)
                u = np.cross(d, [0, 1, 0])
                u /= np.linalg.norm(u)
                v = np.cross(d, u)
                r = 0.062 - 0.014 * t + 0.004 * math.sin(t * 9)
                P.append([o + (u * math.cos(x) + v * math.sin(x)) * r for x in np.linspace(0, 2 * math.pi, 9)[:-1]])
                k = smooth(0.8, 1.2, t)
                WW += [(1 - k, k)] * 8
            V, F = grid(np.array(P))
            c0 = np.array(P).mean(1).repeat(8, 0)
            n0 = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
            F = F if ((n0 * (V[F[:, 0]] - c0[F[:, 0]])).sum(1).mean() > 0) else F[:, ::-1]
            p = Piece(V, F, REG["top"], 0.9 + 0.12 * np.sin(np.arange(len(V)) * 1.7))
            p.W[:, BONES.index(f"upperarm_{s}")] = [x[0] for x in WW]
            p.W[:, BONES.index(f"lowerarm_{s}")] = [x[1] for x in WW]
            more.append(p)
    if c.get("coat"):
        # from the waist down a coat is a bell round both legs, that follows whichever leg goes
        z1 = H["calf_l"][2] + (H["pelvis"][2] - H["calf_l"][2]) * (0.56 - c["coat"]) * 1.2
        z0 = H["spine_02"][2] + 0.045
        on = S.reg == REG["top"]
        Nn = S.normals()
        S.V[on] += Nn[on] * 0.011
        arm = [BONES.index(f"{k}_{s}") for k in ("upperarm", "lowerarm", "hand") for s in "lr"]
        allv = np.vstack([S.V[S.W[:, arm].sum(1) < 0.2], body.V[inside & (body.V[:, 2] < z0) & (body.W[:, arm].sum(1) < 0.2)]])
        a = np.linspace(0, 2 * math.pi, 21)[:-1]
        prev = None
        P = []
        cy = H["pelvis"][1] + 0.01
        for z in np.linspace(z0, z1, 7):
            first = z == z0
            q = allv[np.abs(allv[:, 2] - z) < (0.012 if first else 0.035)]
            q = q[np.abs(q[:, 0]) < 0.30] if len(q) else q
            dirs = np.stack([np.cos(a), np.sin(a)], 1)
            sup = ((q[:, :2] - [0, cy]) @ dirs.T).max(0) if len(q) else prev
            x, y = np.abs(sup[0] + sup[10]) / 2, np.abs(sup[5] + sup[15]) / 2
            r = 1 / np.sqrt((np.cos(a) / x) ** 2 + (np.sin(a) / y) ** 2) + (0.004 if first else 0.014)
            r = np.maximum(r, 0.82 * sup)
            prev = r if prev is None else np.maximum(r, prev * 0.995)
            P.append(np.stack([np.cos(a) * prev, cy + np.sin(a) * prev, np.full(20, z)], 1))
        P = np.array(P)
        t = np.linspace(0, 1, 7)[:, None]
        P[..., :2] += (P[..., :2] - [0, cy]) * (0.10 * t + 0.035 * np.sin(a * 5 + 1) * t)[..., None]
        V, F = grid(P)
        p = Piece(V, F, REG["top"], np.clip(1 + 0.13 * np.sin(np.tile(a, 7) * 5 + 1) * t.repeat(20), 0.6, 1.3))
        l = smooth(-0.10, 0.10, V[:, 0])
        k = smooth(z0 - 0.04, z1, V[:, 2]) * 0.92
        p.W[:, BONES.index("pelvis")] = 1 - k
        p.W[:, BONES.index("thigh_l")] = k * l
        p.W[:, BONES.index("thigh_r")] = k * (1 - l)
        n0 = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        p.F = F if (n0[:, :2] * (V[F[:, 0]][:, :2] - [0, cy])).sum(1).mean() > 0 else F[:, ::-1]
        back = Piece(p.V * [0.97, 0.97, 1] + [0, cy * 0.03, 0], p.F[:, ::-1], p.reg, p.sh * 0.45, p.W)
        more += [p, back]
        parts0[-2 if hair else -1] = ("suit", S.keep(~((S.reg == REG["legs"]) | (S.V[:, 2] < z0 - 0.045))[S.F].any(1)))
    lift = np.array([0, 0, floor])
    out = {}
    for L in (0, 1):
        done = [thin(p, TRIS[k][L]) for k, p in parts0]
        if c.get("shorts"):
            q = done[[k for k, _ in parts0].index("suit")]
            q.V[(q.reg == REG["legs"]) & (q.V[:, 2] < cut), 2] = cut
        done += (lod0 if L == 0 else []) + [thin(p, max(24, int(p.tris() * TRIS["extra"][L]))) if L else p for p in more]
        p = join(done)
        if c.get("coat"):  # a leg under a skirt is thinner than a leg: the thigh that goes forward came out through the cloth above the hem
            for s in "lr":
                o, e = H[f"thigh_{s}"], H[f"calf_{s}"]
                on = (
                    (p.reg != REG["top"])
                    & (p.W[:, [BONES.index(f"thigh_{s}"), BONES.index(f"calf_{s}")]].sum(1) > 0.5)
                    & (p.V[:, 2] > z1 - 0.02)
                )
                t = np.clip((p.V[on][:, 2] - e[2]) / (o[2] - e[2]), 0, 1)[:, None]
                axis = e + (o - e) * t
                p.V[on] = axis + (p.V[on] - axis) * (1 - 0.42 * smooth(z1 - 0.02, z1 + 0.05, p.V[on][:, 2]))[:, None]
        N = p.normals()
        # the light that does not get into the armpits, under the chin, between the legs
        tr = BVHTree.FromPolygons(p.V.tolist(), p.F.tolist())
        r0 = np.random.default_rng(3)
        D = r0.normal(size=(40, 3))
        D /= np.linalg.norm(D, axis=1)[:, None]
        ao = np.ones(len(p.V))
        for i in range(len(p.V)):
            n = N[i]
            d = D * np.sign(D @ n)[:, None]
            c_ = np.abs(D @ n)
            o = Vector(p.V[i] + n * 0.004)
            ao[i] = 1 - sum(
                k * (1 - (h[3] / 0.30)) for q, k in zip(d, c_) for h in [tr.ray_cast(o, Vector(q), 0.30)] if h[0] is not None
            ) / max(c_.sum(), 1e-9)
        p.sh = np.clip(p.sh * (0.30 + 0.70 * ao)[:, None] * (1 + 0.035 * rng.normal(size=(len(p.V), 1))), 0.06, 1.95)
        p, uv, at = cloth_map(p, H, floor)
        N = N[at]
        W = p.W.copy()
        o = np.argsort(-W, axis=1)[:, :4]
        w = np.take_along_axis(W, o, 1)
        w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        out.update({f"V{L}": p.V - lift, f"N{L}": N, f"F{L}": p.F, f"R{L}": p.reg, f"S{L}": p.sh, f"U{L}": uv, f"J{L}": o, f"W{L}": w})
        print("CAST", name, "lod", L, len(p.F), "triangles", len(p.V), "points")
    hd = {s: fk.hand_axes(sk, s) for s in "lr"}
    np.savez_compressed(
        f"{OUT}/{name}.npz",
        H=np.array([H[b] - lift for b in BONES]),
        hand=np.array([[(H["hand_" + s] - lift), *[np.array(x) for x in hd[s]], (H["middle_01_" + s] - lift)] for s in "lr"]),
        tall=crown - floor,
        **out,
    )


if __name__ == "__main__":
    for i, (n, c) in enumerate(CAST.items()):
        if not ONLY or n in ONLY:
            build(n, c, 10 + i)
