"""Finish one outfit in its own pose: untangle polo and jeans, sew collar and buttons, lay the straps, thin the
meshes, pack the shared atlas. --pose ride|walk|sit|pet|hoop_aim|hoop_free|hoop_end|hoop_rest:
who sits on the wall or throws a ball has left his backpack next to him"""

import sys, os, json

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, patterns, pack, straps, scene, bmesh, folds
import hardware as hw
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

which = opt("pose", "ride")
open_blend("02_patterns")
rig, body = obj("rig"), obj("body")
sk = fk.Skeleton(rig)
pose = fk.outfit_pose(sk, which)
seated, throws = which in ("sit", "pet"), which.startswith("hoop")
light = seated or throws  # no backpack on his shoulders

# ---- one more bone: the backpack hangs from the upper back and can sway on its own
PM = pack.matrix("walk" if light else which)
if "backpack" not in rig.data.bones:
    fk.stand_pose(sk).apply()
    pb = rig.pose.bones["spine_03"]
    back = pb.bone.matrix_local @ pb.matrix.inverted() @ pack.matrix("walk")
    activate(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    e = rig.data.edit_bones.new("backpack")
    e.head = back.translation
    e.tail = back.translation + Vector((0, 0, 0.12))
    e.roll = 0
    e.parent = rig.data.edit_bones["spine_03"]
    e.use_deform = True
    bpy.ops.object.mode_set(mode="OBJECT")
    sk = fk.Skeleton(rig)
    pose.sk = sk
if not light:
    pose.hold_pack(PM)
pose.apply()
names = deform_bones(rig)
mats = bone_matrices(rig, names)
info = json.load(open(os.path.join(BLEND, "patterns.json")))
jeans, polo = obj("jeans"), obj("polo")
for o in (jeans, polo):
    o.shape_key_clear()
    set_coords(o, np.load(os.path.join(BLEND, f"sim_{'sit' if (which, o.name) == ('pet', 'jeans') else which}_{o.name}.npy")))


def edges(o):
    e = np.empty(len(o.data.edges) * 2, int)
    o.data.edges.foreach_get("vertices", e)
    return e.reshape(-1, 2)


def average(o, x, rounds, k=0.5, free=None):
    e = edges(o)
    deg = np.bincount(e.ravel(), minlength=len(x)).astype(float)
    for _ in range(rounds):
        m = np.zeros_like(x)
        np.add.at(m, e[:, 0], x[e[:, 1]])
        np.add.at(m, e[:, 1], x[e[:, 0]])
        m /= np.maximum(deg, 1)[:, None]
        d = (m - x) * k
        if free is not None:
            d *= free[:, None]
        x = x + d
    return x


def tree_of(o):
    return BVHTree.FromPolygons([tuple(p) for p in coords(o)], [tuple(p.vertices) for p in o.data.polygons])


def lift_off(o, tree, gap, reach=0.035, rounds=4):
    """Push o out of whatever it wraps, spreading the push so that no dent shows."""
    n = 0
    for _ in range(rounds):
        x = coords(o)
        mv = np.zeros_like(x)
        for i, p in enumerate(x):
            co, no, _, d = tree.find_nearest(Vector(p), reach)
            if co is None:
                continue
            k = (Vector(p) - co).dot(no)
            if k < gap:
                mv[i] = np.array(no) * (gap - k)
                n += 1
        mag = np.linalg.norm(mv, axis=1)
        sm = average(o, mv, 3)
        x += np.where(mag[:, None] > np.linalg.norm(sm, axis=1)[:, None], mv, sm)
        set_coords(o, x)
    return n


# Where cloth is squeezed the simulation lets one vertex pop out and the next one in, a chessboard no fabric has, and a low
# sun finds it at once. Half a step towards the neighbours cancels exactly that and little else.
def chess(o, x):
    """How much each vertex disagrees with its neighbours: 1 when they all sit on the other side of the surface."""
    set_coords(o, x)
    nr = np.empty(len(x) * 3)
    o.data.vertices.foreach_get("normal", nr)
    h = ((average(o, x, 1, 1) - x) * nr.reshape(-1, 3)).sum(1)
    e = edges(o)
    alt = (h[e[:, 0]] * h[e[:, 1]] < 0) & (np.minimum(abs(h[e[:, 0]]), abs(h[e[:, 1]])) > 0.00012)
    return np.bincount(e[alt].ravel(), minlength=len(x)) / np.maximum(np.bincount(e.ravel(), minlength=len(x)), 1)


for o, times in ((jeans, 2), (polo, 1)):
    x = coords(o)
    was = int((chess(o, x) >= 0.75).sum())
    x = average(o, x, times, 0.5)
    # Where it is stubborn (the front of the thigh) the blobs are wider than one vertex: iron those patches, not the folds.
    for _ in range(8):
        c = average(o, np.repeat((chess(o, x) >= 0.75).astype(float)[:, None], 3, 1), 6)[:, 0]
        x = average(o, x, 3, 0.5, np.clip(c * 6, 0, 1))
    if o is jeans and (which == "ride" or seated):
        # behind a bent knee two layers of denim are pressed into each other and their corners come through: that hollow is ironed
        for s in "lr":
            hip, knee, foot = (np.array(rig.pose.bones[n + s].matrix.translation) for n in ("thigh_", "calf_", "foot_"))
            pit = (hip + foot) / 2 - knee
            pit /= np.linalg.norm(pit)
            ids = np.zeros(len(x), bool)
            ids[sorted({i for r in info["jeans"]["legs"][s] for i in r})] = True
            for _ in range(3):
                x = average(o, x, 14, 0.5, ids * np.clip(1.6 - np.linalg.norm(x - knee - pit * 0.075, axis=1) / 0.085, 0, 1))
    print("CHESS", o.name, was, "to", int((chess(o, x) >= 0.75).sum()), "vertices")
    set_coords(o, x)
if throws:
    # A raised sleeve is squeezed along its length, and what the simulation makes of that is a rope: beads as wide as two points of the cloth. The big folds are
    # right. So the beads go, the folds come back half as deep again, and there is a finger of air in the sleeve.
    x = coords(polo)
    bent = which in ("hoop_aim", "hoop_rest")
    low, mid_ = average(polo, x, 46), average(polo, x, 7 if bent else 15)
    slv = np.zeros(len(x))
    for s in "lr":
        n_ = len(info["polo"]["sleeves"][s])
        for i, r in enumerate(info["polo"]["sleeves"][s]):
            slv[r] = np.interp(i, [0, 5, n_ - info["polo"]["cuff"] - 5, n_ - info["polo"]["cuff"] - 1], [0, 1, 1, 0])
    slv = average(polo, np.repeat(slv[:, None], 3, 1), 6)[:, :1]
    x = low + (mid_ - low) * (1.35 + (0.75 if bent else -0.1) * slv)  # bent, an arm gathers wool; straight, it draws it out
    set_coords(polo, x)
    polo.data.update()
    nr = np.empty(len(x) * 3)
    polo.data.vertices.foreach_get("normal", nr)
    set_coords(polo, x + average(polo, nr.reshape(-1, 3), 5) * 0.0055 * slv)


def ring_fit(x, ids, waves, k):
    """Pull a closed ring of vertices onto its own smooth outline: only the first few waves survive."""
    p = x[ids]
    F = np.fft.rfft(p, axis=0)
    F[waves + 1 :] = 0
    q = np.fft.irfft(F, len(ids), axis=0)
    # equal steps along the outline, or the ribs would bunch
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1))]
    t = np.linspace(0, d[-1], len(ids), endpoint=False)
    q = np.stack([np.interp(t, d, np.r_[q[:, i], q[0, i]]) for i in range(3)], -1)
    x[ids] = p * (1 - k) + q * k


# ---- the folds people can see: the simulated ones deeper, then a few laid by hand (see folds.py)
def deepen():
    x = coords(polo)
    low = average(polo, x, 40)
    rr, rings, cuff = info["polo"]["sleeves"], info["polo"]["rings"], info["polo"]["cuff"]
    gain = np.zeros(len(x))
    for s in "lr":
        for i, r in enumerate(rr[s]):
            gain[r] = (
                0 if throws else np.interp(i, [3, 9, 18, 28, 34, len(rr[s]) - cuff - 2, len(rr[s]) - cuff], [0, 0.5, 0.3, 0, 0.6, 0.6, 0])
            )
    for i, r in enumerate(rings):
        gain[r] = np.maximum(gain[r], 0 if throws else np.interp(i, [6, 9, 18, 26], [0, 0.7, 0.7, 0.3]))
    x += (x - low) * average(polo, np.repeat(gain[:, None], 3, 1), 4)
    set_coords(polo, x)
    nr = np.empty(len(x) * 3)
    set_coords(polo, low)
    polo.data.update()
    polo.data.vertices.foreach_get("normal", nr)
    nr = nr.reshape(-1, 3)
    tree = tree_of(polo)

    def cast(a, b):
        co, no, _, d = tree.ray_cast(Vector((a, 1.5, b)), Vector((0, -1, 0)))
        return None if co is None else np.array(co)

    J = lambda n: np.array(rig.pose.bones[n].matrix.translation)
    laid = []
    for s, seed in (("l", 11), ("r", 29)):
        sh, el, wr = (J(n + s) for n in ("upperarm_", "lowerarm_", "hand_"))
        R = rr[s]
        elbow = int(np.argmin(np.linalg.norm(np.array([low[r].mean(0) for r in R]) - el, axis=1)))
        if which in ("ride", "hoop_aim", "hoop_rest"):
            laid += folds.sleeve(low, R, elbow, len(R) - cuff, (sh, el, wr), seed)
        if which == "ride":
            pit = low[R[0]][np.argmin(low[R[0]][:, 2])]
            laid += folds.shoulder(cast, pit, seed)
    if which == "ride":
        laid += folds.trunk(cast, float(low[rings[6]][:, 2][low[rings[6]][:, 1] > low[rings[6]][:, 1].mean()].mean()), 5)
    hold = np.ones(len(x))
    for s in "lr":
        for i, r in enumerate(rr[s][-cuff - 2 :]):
            hold[r] = max(0, 0.5 - 0.5 * i)
    for r in rings[:6]:
        hold[r] = 0
    mv = np.zeros_like(x)
    for line, high, wide, lean in laid:
        a = folds.ridge(low, nr, line, high, wide, lean)
        big = np.linalg.norm(a, axis=1) > np.linalg.norm(mv, axis=1)  # where two folds meet the taller one wins: cloth does not add up
        mv = np.where(big[:, None], a, mv)
    x += average(polo, mv, 1, 0.35) * hold[:, None]
    set_coords(polo, x)
    print("FOLDS", len(laid), "by hand, up to", round(float(np.linalg.norm(mv, axis=1).max()) * 1000, 1), "mm")


deepen()


# A ribbed cuff is elastic: it sits round the wrist, while the sleeve behind it is free to crumple.
x = coords(polo)
firm = []
for s in "lr":
    rr = info["polo"]["sleeves"][s]
    m = info["polo"]["cuff"]
    for i in range(m + 3):
        r = rr[-1 - i]
        ring_fit(x, r, 3 if i < m else 6, 1.0 if i < m else (0.7, 0.45, 0.2)[i - m])
        if i <= m:
            firm += r
    c = np.array([x[r].mean(0) for r in rr[-m - 1 :]])
    line = np.linspace(0, 1, m + 1)[:, None] * (c[-1] - c[0]) + c[0]
    for i, r in enumerate(rr[-m - 1 :]):
        x[r] += line[i] - c[i]
    x[rr[-1]] += (x[rr[-1]].mean(0) - x[rr[-1]]) * 0.10  # the edge turns in a little
if throws:
    # The simulation let the sleeve slide off to one side of a raised arm. A sleeve has an arm in the middle of it: the rings below the elbow go back round
    # the bone, never tighter than a forearm in a shirt, and the ribs sit square on the wrist.
    for s in "lr":
        rr = info["polo"]["sleeves"][s]
        m = info["polo"]["cuff"]
        low_ = np.zeros(len(x))
        el, wr = (np.array(rig.pose.bones[n + s].matrix.translation) for n in ("lowerarm_", "hand_"))
        long_ = np.linalg.norm(wr - el)
        ax = (wr - el) / long_
        e1 = np.cross(ax, (0, 1.0, 0.2))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(ax, e1)
        first = len(rr) - m - 1
        ends = ((x[rr[-1]] - el) @ ax).mean()
        more = max(0, long_ - 0.028 - ends)
        mids = np.array([x[r].mean(0) for r in rr])
        near = int(np.argmin(np.linalg.norm(mids[4:first] - el, axis=1))) + 4  # a bent arm comes back past its own elbow: from there on
        if not bent:  # the same from the shoulder down, when the arm is up: a sleeve is wider there than below
            sh = np.array(rig.pose.bones["upperarm_" + s].matrix.translation)
            bone = np.linalg.norm(el - sh)
            a2 = (el - sh) / bone
            for i in range(9, near + 7):
                r = rr[i]
                q = x[r] - sh
                t_ = q @ a2
                on = float(np.clip((i - 9) / 9, 0, 1) * np.clip((near + 7 - i) / 7, 0, 1))
                p_ = q - np.outer(t_, a2)
                c_ = p_.mean(0)
                off_ = np.linalg.norm(c_)
                p_ -= c_ * max(0, 1 - 0.010 / max(off_, 1e-6))
                rad = np.linalg.norm(p_, axis=1)
                least = np.interp(t_.mean() / bone, [0.2, 1], [0.057, 0.047])
                x[r] += (sh + np.outer(t_, a2) + p_ * (np.clip(rad, least, least + 0.016) / np.maximum(rad, 1e-6))[:, None] - x[r]) * on
                low_[r] = max(low_[r].max(), on)
        below = list(range(near, len(rr)))
        go = 2 * np.pi * np.arange(len(rr[-1])) / len(rr[-1])
        polar = {}
        for i in below:
            q = x[rr[i]] - el
            q = q - np.outer(q @ ax, ax)
            q = q - q.mean(0)
            polar[i] = np.arctan2(q @ e2, q @ e1)
        way = max(
            (1, -1), key=lambda w_: sum(abs(np.exp(1j * (polar[i] - w_ * go)).mean()) for i in below)
        )  # crumpled rings lie about which way round they go: ask all of them
        turn_ = np.unwrap([np.angle(np.exp(1j * (polar[i] - way * go)).mean()) for i in below])
        turn_ = np.convolve(np.pad(turn_, 3, "edge"), np.ones(7) / 7, "valid")
        for n_, i in enumerate(below):
            r = rr[i]
            q = x[r] - el
            t_ = q @ ax
            at = t_.mean()
            on = float(np.clip((i - near) / 7, 0, 1))
            lean = float(np.clip((i - first + 7) / 7, 0, 1))
            p_ = q - np.outer(t_, ax)
            c_ = p_.mean(0)
            off_ = np.linalg.norm(c_)
            p_ = p_ - c_ * max(0, 1 - 0.006 * (1 - lean) / max(off_, 1e-6))
            rad = np.linalg.norm(p_, axis=1)
            fair = way * go + turn_[n_]
            a_ = fair + np.angle(np.exp(1j * (np.arctan2(p_ @ e2, p_ @ e1) - fair))) * 0.45 * (1 - lean)
            least = np.interp(at / long_, [0.1, 0.5, 1], [0.045, 0.041, 0.035])
            rad = np.clip(rad, least, least + 0.012) if i < first else np.full(len(r), 0.0335 if i < len(rr) - 1 else 0.0318)
            low_[r] = i < first
            new = (
                el
                + np.outer(at + more * np.clip(at / ends, 0, 1) + (t_ - at) * (1 - lean) * 0.6, ax)
                + (np.outer(np.cos(a_), e1) + np.outer(np.sin(a_), e2)) * rad[:, None]
            )
            x[r] += (new - x[r]) * on
        print("CUFF", which, s, "elbow at ring", near, "of", len(rr), "goes on by", round(more * 1000), "mm")
        x = average(polo, x, 3, 0.5, low_)
for i, r in enumerate(info["polo"]["rings"][:6]):  # and so does the band at the bottom
    ring_fit(x, r, 22, 0.75 - 0.08 * i)
    if i < 2:
        firm += r
set_coords(polo, x)
if throws:
    # Both arms up and the shirt goes up with them, as far as the simulation lets it: farther than his trousers. Wool gives. The tilt of the hem stays as it
    # fell, but it covers the waist all the way round, and the cloth in between is longer by as much.
    y = coords(jeans)
    waist = y[info["jeans"]["top"][0]]
    R_ = info["polo"]["rings"]
    mid = waist.mean(0)
    turn_ = lambda p: np.arctan2(p[:, 0] - mid[0], p[:, 1] - mid[1])
    o_ = np.argsort(turn_(waist))
    hem = x[R_[0]]
    lack = hem[:, 2] - (np.interp(turn_(hem), turn_(waist)[o_], waist[o_, 2], period=2 * np.pi) - 0.055)
    down = np.maximum(0, lack + 0.3 * (lack.max() - lack))  # what is left of the tilt
    w_ = np.argsort(turn_(hem))
    down = down[w_]
    side_ = turn_(hem)[w_]
    all_ = sorted({i for r in R_ for i in r} | {i for k_ in ("front_ids", "back_ids") for r in info["polo"][k_] for i in r})
    z = x[all_, 2]
    low_ = hem[:, 2].mean()
    at_ = np.interp(turn_(x[all_]), side_, np.convolve(np.r_[down[-6:], down, down[:6]], np.ones(13) / 13, "valid"), period=2 * np.pi)
    x[all_, 2] -= at_ * np.clip(1 - (z - low_) / 0.46, 0, 1) ** 1.3
    flat_ = np.zeros(len(x))  # what bunched up over the waist is pulled smooth by the same hand
    for i, r in enumerate(R_):
        flat_[r] = np.interp(i, [0, 9, 18], [1, 1, 0]) * min(1, down.max() / 0.1)
    x = average(polo, x, 26, 0.5, flat_)
    print("HEM", which, "down", down.min().round(3), down.max().round(3), "behind", float(np.interp(0, side_, down).round(3)))
    set_coords(polo, x)
xj = coords(jeans)
for s in "lr":
    for i, r in enumerate(info["jeans"]["legs"][s][::-1][:4]):
        ring_fit(xj, r, 9, 0.8 - 0.2 * i)
if throws:
    # Between one fall and the next the hem is a mean of two, and a mean of two cuts corners. Under it the trousers draw in, and the band stands a little off
    # them, so that there is always air between the two.
    top_ = xj[info["jeans"]["top"][0]]
    mid = top_.mean(0)
    turn_ = lambda p: np.arctan2(p[:, 0] - mid[0], p[:, 1] - mid[1])
    o_ = np.argsort(turn_(top_))
    under = np.interp(turn_(xj), turn_(top_)[o_], top_[o_, 2], period=2 * np.pi) - xj[:, 2]  # metres below the waist
    rad_ = xj - mid
    rad_[:, 2] = 0
    xj -= (
        rad_
        / np.maximum(np.linalg.norm(rad_, axis=1, keepdims=True), 1e-6)
        * (0.012 * np.clip((0.062 - under) / 0.034, 0, 1) ** 1)[:, None]
    )
    z_ = coords(polo)
    R_ = info["polo"]["rings"]
    c_ = z_[R_[0]].mean(0)
    for i, r in enumerate(R_[:12]):
        q_ = z_[r] - c_
        q_[:, 2] = 0
        z_[r] += q_ / np.linalg.norm(q_, axis=1, keepdims=True) * 0.006 * (1 - i / 12)
    set_coords(polo, z_)
set_coords(jeans, xj)
print("UNTANGLED", lift_off(polo, tree_of(jeans), 0.0035, rounds=8 if throws else 4))

# ---- collar: a stand that hugs the neck, a leaf that falls over the shoulders
P = coords(polo)
ptree = tree_of(polo)
loop = info["polo"]["neck"]
L0 = P[loop]
k = (
    int(np.argmin(L0[:, 1] + np.abs(L0[:, 0]) * 0.5))
    if which == "walk" or throws
    else int(np.argmin(np.abs(L0[:, 0]) + (L0[:, 1] > L0[:, 1].mean()) * 9))
)
L0 = np.roll(L0, -k, 0)
L0 = np.vstack([L0, L0[:1]])
if L0[5][0] < L0[0][0]:
    L0 = L0[::-1]
nb = rig.pose.bones["neck_01"]
axis = np.array((nb.matrix.to_3x3() @ nb.bone.matrix_local.to_3x3().inverted()) @ Vector((0, -0.30, 1)).normalized())
n = 76
L1 = hw.smooth_path(L0, n, 6)
c = L1[:-1].mean(0)
t = np.linspace(0, 1, n)
front = np.minimum(t, 1 - t) * 2  # 0 at the opening, 1 at the back of the neck
open_ = np.clip(1 - front / 0.16, 0, 1)
sgn = np.where(t < 0.5, 1, -1)
out = L1 - c
out -= np.outer(out @ axis, axis)
out /= np.linalg.norm(out, axis=1, keepdims=True)
rows = []
stand = 0.030 + 0.004 * front
top = L1 + axis * stand[:, None] - out * 0.004 + np.outer(sgn * open_ * 0.012, [1, 0, 0]) + np.outer(open_ * 0.012, -axis)
leaf = np.interp(front, [0, 0.10, 0.22, 0.5, 1], [0.074, 0.078, 0.066, 0.058, 0.056])
for q in (0, 0.35, 0.7, 1):
    rows.append(L1 * (1 - q) + top * q - out * 0.002 * math.sin(q * math.pi))
for q in np.linspace(0, 1, 9):
    r = math.sin(min(q * 2.2, 1) * math.pi / 2)
    p = top + out * (0.0065 * r + 0.020 * q)[..., None] + axis * (0.0035 * math.sin(min(q * 5, 1) * math.pi)) - axis * (leaf * q)[:, None]
    p += np.outer(sgn * open_ * 0.018 * q, [1, 0, 0])
    rows.append(p)
C = np.array(rows)
for _ in range(6):
    for i in range(5, len(C)):
        for j in range(n):
            co, no, _, d = ptree.find_nearest(Vector(C[i, j]), 0.05)
            if co is not None:
                h = (Vector(C[i, j]) - co).dot(no)
                if h < 0.0042:
                    C[i, j] += np.array(no) * (0.0042 - h)
                elif i > 8 and h > 0.0075:
                    C[i, j] -= np.array(no) * (h - 0.0075) * 0.5
    C[5:, 1:-1] = C[5:, 1:-1] * 0.7 + (C[5:, :-2] + C[5:, 2:]) * 0.15
cv, cf, cuv = [], [], []
nrow = len(C)
for i in range(nrow):
    cv += list(C[i])
d_out = np.zeros_like(C)
back_side = C.copy()
sheet = np.gradient(C, axis=1)
fall = np.gradient(C, axis=0)
nn = np.cross(sheet, fall)
nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-9)
cv += list((C + nn * 0.0022).reshape(-1, 3))
off = nrow * n
cell = 0.0095
for i in range(nrow - 1):
    for j in range(n - 1):
        a = i * n + j
        u = (
            (j * 0.0062, i * 0.0085),
            (j * 0.0062 + 0.0062, i * 0.0085),
            (j * 0.0062 + 0.0062, i * 0.0085 + 0.0085),
            (j * 0.0062, i * 0.0085 + 0.0085),
        )
        cf.append((a, a + 1, a + n + 1, a + n))
        cuv.append(u)
        cf.append((a + off + n, a + off + n + 1, a + off + 1, a + off))
        cuv.append(((u[3][0], u[3][1] + 0.12), (u[2][0], u[2][1] + 0.12), (u[1][0], u[1][1] + 0.12), (u[0][0], u[0][1] + 0.12)))
rim = [(nrow - 1) * n + j for j in range(n)]
for path in (rim, [i * n for i in range(nrow)][::-1], [i * n + n - 1 for i in range(nrow)]):
    for a, b in zip(path[:-1], path[1:]):
        cf.append((a, b, b + off, a + off))
        cuv.append(((0, 0.25), (0.006, 0.25), (0.006, 0.252), (0, 0.252)))
collar = new_mesh("collar", cv, cf)
u = collar.data.uv_layers.new(name="metric")
u.data.foreach_set("uv", np.array([q for f in cuv for q in f], np.float32).ravel())
activate(collar)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
shade_smooth(collar)

# ---- buttons on the placket
B = hw.Parts()
fi = info["polo"]["front_ids"]
mid = info["polo"]["placket_col"]
nrm = np.empty(len(P) * 3)
polo.data.vertices.foreach_get("normal", nrm)
nrm = nrm.reshape(-1, 3)
for r in (-5, -9):
    q = fi[r][mid]
    no = nrm[q] / np.linalg.norm(nrm[q])
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    s1 = np.cross(no, [0, 0, 1.0])
    s1 /= np.linalg.norm(s1)
    s2 = np.cross(no, s1)
    ring = lambda rr, h: P[q] + no * h + (np.cos(a)[:, None] * s1 + np.sin(a)[:, None] * s2) * rr
    v = np.vstack([ring(0.0052, 0), ring(0.0052, 0.0022), ring(0.0044, 0.0028), ring(0.0035, 0.0020)])
    B.add(v, patterns_faces(14, 4) if False else __import__("shoes").grid_faces(14, 4) + [tuple(range(42, 56))], "button")
buttons = B.build("buttons")

# ---- the straps, now for real: padding, binding, webbing, buckle, loose end
w = weights_array(body, names)
w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
posed = skin(coords(body), w, mats)
if not light:
    wrap = BVHTree.FromPolygons([tuple(p) for p in np.vstack([coords(polo)])], [tuple(p.vertices) for p in polo.data.polygons])
    paths = np.load(os.path.join(BLEND, f"straps_{which}.npy"), allow_pickle=True).item()
    A = hw.Parts()
    along = []  # distance along the strap for every vertex, for the weights
    for s, sg in (("l", 1), ("r", -1)):
        path = paths[s]
        end = path["l"][-1]
        pe = min(0.41, end * 0.55)

        def lay(a, b, m, width, thick, gap, mat, crown=0.0, cols=9):
            pts, N, tt = straps.cut(path, a, b, m)
            for _ in range(4):
                pts = np.array([straps.push(wrap, q, gap)[0] for q in pts])
                pts[1:-1] = (pts[:-2] + pts[2:] + 2 * pts[1:-1]) / 4
            v, f, M = straps.ribbon(wrap, pts, N, width, thick, gap, cols, crown=crown)
            f = [q[::-1] for q in f] if False else f
            uv = []
            W = float(np.max(width))
            for i in range(m - 1):
                for j in range(M):
                    x0, x1 = j * W / cols, (j + 1) * W / cols
                    uv.append(((x0, tt[i]), (x1, tt[i]), (x1, tt[i + 1]), (x0, tt[i + 1])))
            uv += [[(0, 0)] * M] * 2
            A.add(v, f, uv, mat)
            along.extend([(s, tt[i], end) for i in range(m) for _ in range(M)])
            return pts, N, tt

        m = 44
        wd = np.interp(np.linspace(0, 1, m), [0, 0.06, 0.2, 0.85, 0.96, 1], [0.050, 0.060, 0.066, 0.062, 0.050, 0.034])
        th = np.interp(np.linspace(0, 1, m), [0, 0.05, 0.92, 1], [0.007, 0.0125, 0.0125, 0.005])
        pts, N, tt = lay(0.0, pe, m, wd, th, 0.0030, "strap_pad")
        # binding tape on both edges
        d = np.gradient(pts, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        side = np.cross(d, N)
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        for e in (-1, 1):
            q = np.array([straps.push(wrap, x, 0.0062)[0] for x in pts + side * (wd / 2)[:, None] * e])
            v, f, uv = hw.tube(hw.smooth_path(q, m, 1), 0.0027, up=(sg, 0.1, 0), k=6)
            A.add(v, f, uv, "strap")
            along.extend([(s, tt[i], end) for i in range(m) for _ in range(6)])
        # a webbing line runs down the pad and through the buckle
        q = pts + N * (th * 1.0 + 0.0012)[:, None]
        v, f, uv = hw.webbing(q[3:], N[3:], 0.020, 0.0015)
        A.add(v, f, uv, "strap")
        along.extend([(s, tt[i], end) for i in range(3, m) for _ in range(6)])
        p2, N2, t2 = lay(pe - 0.012, end, 40, 0.023, 0.0018, 0.0022, "strap", cols=5)
        before = sum(len(x) for x in A.v)
        hw.buckle(A, pts[-1] + N[-1] * 0.0065, d[-1], N[-1], 0.024)
        tail = np.linspace(0, 1, 14)[:, None]
        q = pts[-1] + N[-1] * 0.010 + d[-1] * 0.006 + np.array([sg * 0.010, -0.004, -0.095]) * tail + N[-1] * 0.010 * np.sin(tail * 2.6)
        v, f, uv = hw.webbing(q, N[-1], 0.021, 0.0015)
        A.add(v, f, uv, "strap")
        along.extend([(s, tt[-1], end)] * (sum(len(x) for x in A.v) - before))
    harness = A.build("harness")
    activate(harness)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    assert len(along) == len(harness.data.vertices)

# ---- weights, taken from the body as it stands in this pose
kd = KDTree(len(posed))
hidden = np.array([names[i].startswith(("index", "middle", "ring", "pinky", "thumb")) for i in w.argmax(1)])
for i, p in enumerate(posed):
    if not hidden[i]:
        kd.insert(p, i)
kd.balance()


def borrow(o, rounds, allow=None, near=8):
    x = coords(o)
    g = np.zeros((len(x), len(names)))
    for i, p in enumerate(x):
        for co, j, d in kd.find_n(p, near):
            g[i] += w[j] / (d * d + 2e-5)
    if allow is not None:
        g *= allow(x)
    g /= np.maximum(g.sum(1, keepdims=True), 1e-9)
    return average(o, g, rounds)


rest_side = {}


def leg_side(x):
    """A trouser leg never listens to the other leg."""
    m = np.ones((len(x), len(names)))
    for s in "lr":
        ids = sorted({i for r in info["jeans"]["legs"][s][8:] for i in r})
        other = [names.index(n + ("_r" if s == "l" else "_l")) for n in ("thigh", "calf", "foot", "ball")]
        m[np.ix_(ids, other)] = 0
    if light:  # a forearm lies on the thigh: when it leaves, the trousers stay
        m[:, [i for i, n in enumerate(names) if not n.startswith(("pelvis", "thigh", "calf", "foot", "ball", "spine_01"))]] = 0
    return m


def torso(x):
    """With an arm in front of the chin the nearest skin to a collar is that of the arm: it asks only the back and the neck."""
    m = np.zeros((len(x), len(names)))
    for n in ("spine_02", "spine_03", "neck_01", "clavicle_l", "clavicle_r"):
        m[:, names.index(n)] = 1
    return m


def trunk(x):
    m = np.ones((len(x), len(names)))
    if throws:
        pos = {n: np.array(rig.pose.bones[n].matrix.translation) for n in ("upperarm_l", "upperarm_r")}
        own = {s: sorted({i for r in info["polo"]["sleeves"][s] for i in r}) for s in "lr"}
        body_ = np.ones(len(x), bool)
        for s, o_ in (("l", "r"), ("r", "l")):
            body_[own[s]] = False
        for s, o_ in (("l", "r"), ("r", "l")):
            for n in [n for n in names if n.endswith("_" + o_)] + ["neck_01", "head"]:
                m[own[s], names.index(n)] = 0
            far = np.linalg.norm(x - pos["upperarm_" + s], axis=1)
            for n in [n for n in names if n.startswith(("lowerarm_", "hand_")) and n.endswith("_" + s)]:
                m[body_, names.index(n)] = 0
            m[body_, names.index("upperarm_" + s)] = np.clip((0.19 - far[body_]) / 0.10, 0, 1)
    for n in ("hand_l", "hand_r", "head", "calf_l", "calf_r"):
        m[:, names.index(n)] = 0
    ids = sorted({i for r in info["polo"]["rings"][:-4] for i in r})
    for n in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"):
        m[ids, names.index(n)] = 0
    for s in "lr":
        ids = sorted({i for r in info["polo"]["sleeves"][s][6:] for i in r})
        for n in ("pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r"):
            m[ids, names.index(n)] = 0
    m[:, names.index("neck_01")] *= 0.3
    return m


W = {}
W["jeans"] = borrow(jeans, 10, leg_side)
W["polo"] = borrow(polo, 8, trunk)
W["collar"] = borrow(collar, 12, torso if throws else None)
W["collar"][:, names.index("head")] = 0
W["buttons"] = borrow(buttons, 2, torso if throws else None)
hg = np.zeros((0, len(names))) if light else borrow(harness, 6, None)
for n in names:
    if n.startswith(("upperarm", "lowerarm", "hand", "thigh", "calf")):
        hg[:, names.index(n)] *= 0.15
hg /= np.maximum(hg.sum(1, keepdims=True), 1e-9)
bk = names.index("backpack")
for i, (s, t_, e_) in enumerate([] if light else along):
    k = max(np.interp(t_, [0.02, 0.09], [1, 0]), np.interp(t_, [e_ - 0.20, e_ - 0.03], [0, 1]))
    hg[i] *= 1 - k
    hg[i, bk] += k
W["harness"] = hg
for o in (jeans, polo, collar, buttons) if light else (jeans, polo, collar, buttons, harness):
    write_weights(o, names, W[o.name])

# ---- shared atlas: jeans, polo and collar panels, same layout for both outfits
panels = {}
for o in (jeans, polo, collar):
    o.data.uv_layers.new(name="atlas")  # creating a layer moves the others in memory: look them up after
    m, a = o.data.uv_layers["metric"], o.data.uv_layers["atlas"]
    v = np.empty(len(m.data) * 2, np.float32)
    m.data.foreach_get("uv", v)
    v = v.reshape(-1, 2)
    if o is not collar:
        pn = np.empty(len(o.data.polygons), int)
        o.data.attributes["panel"].data.foreach_get("value", pn)
        lp = np.repeat(pn, [p.loop_total for p in o.data.polygons])
        layout = {}
        for q in range(lp.max() + 1):
            x = v[lp == q]
            layout[q] = (x.min(0), x.max(0), lp == q)
    else:
        layout = {0: (v.min(0), v.max(0), np.ones(len(v), bool))}
    place = json.load(open(os.path.join(os.path.dirname(__file__), "atlas.json")))
    S_ = place["scale"]
    for q, (lo, hi, mk) in layout.items():
        X, Y, turn = place[o.name][q]
        z = v[mk] - lo
        panels[f"{o.name}_{q}"] = dict(lo=lo.tolist(), hi=hi.tolist(), at=[X, Y], turn=turn, scale=S_)
        if turn:
            z = np.c_[hi[1] - lo[1] - z[:, 1], z[:, 0]]
        v[mk] = (z + [X, Y]) * S_
        print("PANEL", which, o.name, q, "size", (hi - lo).round(3).tolist(), "at", X, Y)
    a.data.foreach_set("uv", v.ravel())
    if v.max() > 1 or v.min() < 0:
        print("Error: atlas overflow", o.name, v.min(0), v.max(0))
json.dump(panels, open(os.path.join(BLEND, "atlas_panels.json"), "w"))
for n in ("knit", "denim", "strap", "strap_pad", "button", "plastic"):
    if n not in bpy.data.materials:
        bpy.data.materials.new(n)
for o, n in ((jeans, "denim"), (polo, "knit"), (collar, "knit")):
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[n])

# ---- high and low
for o in (jeans, polo):
    hi = o.copy()
    hi.data = o.data.copy()
    hi.name = o.name + "_high"
    bpy.context.scene.collection.objects.link(hi)
    s = hi.modifiers.new("s", "SUBSURF")
    s.levels = s.render_levels = 2
if which == "pet" or throws and which != "hoop_aim":  # another shape of the same clothes: only their vertices matter
    save_blend("06_" + which)
    sys.exit()


def thin(o, target, keep=None, spend=None):
    """spend: per vertex, 1 where triangles can go, less where people look."""
    activate(o)
    tri = sum(p.loop_total - 2 for p in o.data.polygons)
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = target / tri
    m.use_symmetry = False
    if keep:  # edges people look at stay whole
        g = o.vertex_groups.new(name="thin")
        for i in range(len(o.data.vertices)):
            if i not in keep:
                g.add([i], 1.0 if spend is None else float(spend[i]), "REPLACE")
        m.vertex_group = "thin"
    bpy.ops.object.modifier_apply(modifier="d")
    print("THIN", o.name, tri, "->", sum(p.loop_total - 2 for p in o.data.polygons))


for o in (jeans, polo):
    lod = o.copy()
    lod.data = o.data.copy()
    lod.name = o.name + "_lod1"
    bpy.context.scene.collection.objects.link(lod)
# What the backpack covers and the front of the shirt can be coarse: sleeves, shoulders and the small of the back cannot.
x = coords(polo)
spend = np.full(len(x), 0.45)
inside = np.c_[x, np.ones(len(x))] @ np.linalg.inv(np.array(PM)).T
under = (
    np.zeros(len(x), bool)
    if light
    else (np.abs(inside[:, 0]) < 0.125) & (inside[:, 2] > -0.40) & (inside[:, 2] < -0.02) & (inside[:, 1] < 0.05) & (inside[:, 1] > -0.10)
)
trunk_ids = np.zeros(len(x), bool)
trunk_ids[
    sorted({i for r in info["polo"]["rings"] for i in r} | {i for k in ("front_ids", "back_ids") for r in info["polo"][k] for i in r})
] = True
chest = trunk_ids & (x[:, 1] < x[trunk_ids, 1].mean())
spend[~trunk_ids] = 0.3
spend[under & trunk_ids] = 1
spend[chest] = 0.85
if throws:  # everything he wears is looked at from two metres, and from behind
    spend[:] = np.where(chest, 0.8, 0.3)
hems = {i for s in "lr" for r in info["jeans"]["legs"][s][-2:] for i in r}
if seated:  # below the knee he is behind the wall, and nobody stands in front of him
    y = coords(jeans)
    thin(jeans, 8000, hems, np.where(y[:, 2] < 0.40, 1, np.where((y[:, 1] < -0.25) | (y[:, 2] < 0.488), 0.8, 0.15)))
else:
    thin(jeans, 9000, hems)
thin(polo, 17000 if throws else 13000, set(firm), spend)
for o in (jeans, polo):
    o.vertex_groups.remove(o.vertex_groups["thin"])
thin(obj("jeans_lod1"), 3600)
thin(obj("polo_lod1"), 3000)
save_blend("06_" + which)
