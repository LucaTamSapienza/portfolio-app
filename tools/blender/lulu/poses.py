"""The clips nobody else could give her: sit, look, lick, backpack, and the small ones to add on top.

blender -b -P poses.py -- <dressed.blend> <out.blend>
Angles are absolute turns of a bone away from its rest, around the axes of the world: X minus = nose up, Z plus = towards her left.
Paws are placed in space and the legs find their way there.
"""

import bpy, sys, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion, Euler

SRC, OUT = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.open_mainfile(filepath=SRC)
S = bpy.context.scene
arm = bpy.data.objects["lulu"]
FPS = 30
S.render.fps = FPS
rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
parent = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
order = [b.name for b in arm.data.bones]  # parents come first
local = {b: (rest[parent[b]].inverted() @ rest[b]) if parent[b] else rest[b].copy() for b in order}
HEAD = {b: rest[b].translation for b in order}
JNT = {
    f"jnt_{j}_{q}": f"{b}_{q}"
    for q in "lr"
    for j, b in (("shoulder", "upperarm"), ("elbow", "forearm"), ("wrist", "hand"), ("hip", "thigh"), ("knee", "shin"), ("hock", "foot"))
}
deg = math.radians
wave = lambda t, n=1, p=0.0: math.sin(2 * math.pi * (t * n + p))
ease = lambda t: max(0.0, min(1.0, t)) ** 2 * (3 - 2 * max(0.0, min(1.0, t)))


def pulse(t, a, b, soft=0.06):
    """0, then 1 between a and b, then 0 again. t, a, b in seconds."""
    return ease((t - a) / soft) * (1 - ease((t - b) / soft))


def turn(x=0, y=0, z=0):
    return Euler((deg(x), deg(y), deg(z)), "XYZ").to_matrix()


def frame(d, n):
    d = d.normalized()
    n = (n - d * n.dot(d)).normalized()
    return Matrix((n, d, n.cross(d))).transposed()


class Pose:
    def __init__(self):
        self.rot, self.hips, self.basis = {}, HEAD["hips"].copy(), {}  # absolute rotations, position of the pelvis, local extras

    def set(self, **k):
        for b, a in k.items():
            self.rot[b] = turn(*a) if isinstance(a, tuple) else turn(a)
        return self

    def solve(self, legs, tail=None):
        G, B = {}, {}
        self.G = G

        def put(b):
            base = G[parent[b]] @ local[b] if parent[b] else local[b].copy()
            if b == "hips":
                base.translation = self.hips
            if b in self.rot:
                R = self.rot[b] @ rest[b].to_3x3()
            elif b in self.basis:
                R = base.to_3x3() @ self.basis[b].to_matrix()
            else:
                R = base.to_3x3()
            B[b] = (base.to_3x3().inverted() @ R).to_quaternion()
            G[b] = Matrix.Translation(base.translation) @ R.to_4x4()

        def aim(b, d, n):
            """Point a bone along d, its hinge along n."""
            kid = {"upperarm": "forearm", "forearm": "hand", "hand": "toes_f", "thigh": "shin", "shin": "foot", "foot": "toes_h"}[
                b[:-2]
            ] + b[-2:]
            d0 = HEAD[kid] - HEAD[b]
            self.rot[b] = frame(d, n) @ frame(d0, Vector((1, 0, 0))).inverted()

        leg = {
            b
            for q in "lr"
            for b in (f"upperarm_{q}", f"forearm_{q}", f"hand_{q}", f"toes_f_{q}", f"thigh_{q}", f"shin_{q}", f"foot_{q}", f"toes_h_{q}")
        }
        for b in order:
            if b not in leg and b not in JNT and not b.startswith("tail"):
                put(b)
        for key, (ball, along, hint) in legs.items():
            kind, q = key.split("_")
            up, lo, end, toe, base = (
                ("upperarm", "forearm", "hand", "toes_f", "scapula") if kind == "f" else ("thigh", "shin", "foot", "toes_h", "hips")
            )
            up, lo, end, toe = (f"{x}_{q}" for x in (up, lo, end, toe))
            base = base if base == "hips" else f"{base}_{q}"
            m = Vector((1 if q == "l" else -1, 1, 1))
            sx = lambda v: Vector((v[0] * m[0], v[1], v[2]))
            ball, along, hint = sx(ball), sx(along).normalized(), sx(hint)
            root = (G[base] @ local[up]).translation
            l1, l2, l3 = (HEAD[lo] - HEAD[up]).length, (HEAD[end] - HEAD[lo]).length, (HEAD[toe] - HEAD[end]).length
            wrist = ball - along * l3
            v = wrist - root
            D = v.length
            if not abs(l1 - l2) * 1.02 < D < (l1 + l2) * 0.998:
                D_ = min(max(D, abs(l1 - l2) * 1.02), (l1 + l2) * 0.998)
                self.miss = max(getattr(self, "miss", 0), abs(D - D_))
                D = D_
            v = v.normalized()
            h = (hint - v * hint.dot(v)).normalized()
            c = (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D)
            s = math.sqrt(max(0, 1 - c * c))
            mid = root + (v * c + h * s) * l1
            # the hinge must keep pointing to her left whichever way the joint folds
            n = v.cross(h)
            n = n if n.x > 0 else -n
            aim(up, mid - root, n)
            aim(lo, root + v * D - mid, n)
            aim(end, along, n if abs(along.normalized().dot(n)) < 0.9 else Vector((1, 0, 0)))
            for b in (up, lo, end):
                put(b)
            if toe not in self.rot:
                self.rot[toe] = turn(0, 0, 0) if key not in getattr(self, "soft", {}) else self.soft[key]
            put(toe)
        # tail: a direction for every bone, carried along without twisting
        if tail:
            prev = None
            for k, d in enumerate(tail, 1):
                b = f"tail_0{k}"
                d0 = (HEAD[f"tail_0{k + 1}"] - HEAD[b]) if k < 9 else (HEAD[b] - HEAD["tail_08"])
                now = (G[parent[b]].to_3x3() @ rest[parent[b]].to_3x3().inverted()) @ d0
                self.rot[b] = now.rotation_difference(Vector(d)).to_matrix() @ G[parent[b]].to_3x3() @ rest[parent[b]].to_3x3().inverted()
                put(b)
        else:
            for k in range(1, 10):
                put(f"tail_0{k}")
        for j, b in JNT.items():
            B[j] = Quaternion().slerp(B[b] if B[b].w >= 0 else -B[b], 0.5)  # the short way round
        return B


def mirror_legs(**k):
    """fl, fr, hl, hr -> keys of solve(). A tuple is (ball of the paw, direction of the paw, where the joint in the middle points)."""
    return {f"{a[0]}_{a[1]}": v for a, v in k.items()}


def write(name, seconds, fn, only=None):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data_create()
    arm.animation_data.action = act
    n = round(seconds * FPS)
    last = {}
    miss = 0
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.matrix_basis = Matrix()
    for i in range(n + 1):
        B, hips, m = fn(i / FPS)
        miss = max(miss, m)
        for b, q in B.items():
            if only and b not in only:
                continue
            if b in last and last[b].dot(q) < 0:
                q = -q
            last[b] = q.copy()
            pb = arm.pose.bones[b]
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=i)
        if hips is not None:
            pb = arm.pose.bones["hips"]
            pb.location = rest["hips"].to_3x3().inverted() @ (hips - HEAD["hips"])
            pb.keyframe_insert("location", frame=i)
    arm.animation_data.action = None
    print("POSE", name, n, "frames, paws short by mm", round(miss * 1000, 1))


ear_axis = {q: Vector((1, 0, 0)) for q in "lr"}


def ear(q, back=0.0, out=0.0):
    """Turn an ear backwards and outwards, degrees."""
    s = 1 if q == "l" else -1
    return Quaternion((0, 1, 0), deg(s * back)) @ Quaternion((0, 0, 1), deg(-s * out))


def lids(close):
    """1 is a shut eye."""
    return {f"lid_{l}_{q}": Quaternion((1, 0, 0), deg((34 if l == "up" else -17) * close)) for l in ("up", "lo") for q in "lr"}


HIND = lambda y: ((0.047, y, 0.012), (0.10, -1.0, -0.16), (0.35, -1.0, 1.0))
FORE = lambda y, x=0.026, lift=0.0: ((x, y, 0.014 + lift), (0.04, -0.62, -0.78), (0.10, 1.0, 0.0))


def seated(t, breath, head=(0, 0, 0), paw=None):
    p = Pose()
    p.hips = Vector((0, -0.020, 0.092 + 0.0008 * breath))
    b = 0.8 * breath
    p.set(hips=-62, spine_01=-60, spine_02=-58 - b, spine_03=-49 - b, chest=-29 + b * 0.6)
    p.set(
        neck_01=(-38 + b * 0.5 + head[0] * 0.3, 0, head[2] * 0.3),
        neck_02=(-28 + head[0] * 0.6, 0, head[2] * 0.65),
        head=(4 + head[0], head[1], head[2]),
    )
    for q in "lr":
        p.set(**{f"scapula_{q}": (-14, 0, 0)})
    legs = mirror_legs(fl=FORE(-0.148), fr=FORE(-0.152), hl=HIND(-0.100), hr=HIND(-0.096))
    if paw:
        legs["f_l"] = paw
    # the tail lies on the ground and closes around her left side, the tip on the paws
    a = [
        (0.55, 0.70, -0.40),
        (0.95, 0.10, -0.30),
        (0.78, -0.62, -0.10),
        (0.30, -0.95, -0.02),
        (0.02, -1.0, 0),
        (-0.05, -1.0, 0),
        (-0.22, -0.97, 0),
        (-0.72, -0.69, 0.02),
        (-0.97, -0.10, 0.05 + 0.10 * max(0, wave(t, 1 / 4))),
    ]
    return p, legs, a


def sit(t):
    p, legs, tail = seated(t, wave(t, 1 / 3))
    k = pulse(t, 2.2, 2.32)
    p.basis.update(lids(k))
    p.basis["ear_01_r"] = ear("r", 22 * pulse(t, 4.0, 4.12))
    return p.solve(legs, tail), p.hips, getattr(p, "miss", 0)


def lick(t):
    """She lifts the left paw to the mouth and works on it, five strokes, eyes half shut."""
    up = ease((t - 0.1) / 0.7) * (1 - ease((t - 4.2) / 0.7))
    beat = max(0.0, wave(t, 1 / 0.62)) * pulse(t, 0.9, 4.0, 0.2)
    rock = wave(t, 1 / 0.62, -0.18) * pulse(t, 0.9, 4.0, 0.2)
    ground, high = FORE(-0.148), ((0.008, -0.212, 0.222), (-0.40, -0.35, 0.75), (0.75, 0.15, -1.0))
    mixv = lambda a, b: tuple(x + (y - x) * up for x, y in zip(a, b))
    arc = up * (1 - up) * 4
    ball = Vector(mixv(ground[0], high[0])) + Vector((0.012, -0.022, 0.004)) * arc + Vector((0, 0, 0.004)) * beat
    paw = (tuple(ball), mixv(ground[1], high[1]), mixv(ground[2], high[2]))
    p, legs, tail = seated(t, wave(t, 1 / 2.5), ((33 + 7 * rock) * up, 6 * up, 8 * up), paw)
    p.soft = {"f_l": turn(-50 * up)}
    p.basis.update(lids(0.55 * up))
    p.basis["jaw"] = Quaternion((1, 0, 0), deg(-9 * beat * up))
    return p.solve(legs, tail), p.hips, getattr(p, "miss", 0)


def backpack(t):
    """Origin in the middle of the opening. Trunk upright in the bag, paws on the rim, chin just above them."""
    br = wave(t, 1 / 2.6667)
    p = Pose()
    p.hips = Vector((0, 0.052, -0.142))
    p.set(hips=-78, spine_01=-92, spine_02=-92, spine_03=-76 - 0.6 * br, chest=-46 + 0.5 * br)
    sway = 1.3 * wave(t, 1 / 8)
    p.set(neck_01=(-44, 0, sway * 0.4), neck_02=(-30, 0, sway * 0.7), head=(3 + 0.7 * br, 0.8 * sway, sway))
    for q in "lr":
        p.set(**{f"scapula_{q}": (6, 0, 0)})
        p.soft = {"f_l": turn(10), "f_r": turn(10)}  # toes hang over the rim
    p.hips.z += 0.0010 * br
    grip = lambda s: ((0.067 + s, -0.103, 0.009), (0.02, -0.93, -0.36), (0.25, 0.60, -1.0))
    legs = {
        "f_l": grip(0.0),
        "f_r": grip(-0.004),
        "h_l": ((0.045, -0.018, -0.215), (0.05, -1, -0.2), (0.3, -1, 1)),
        "h_r": ((0.045, -0.018, -0.215), (0.05, -1, -0.2), (0.3, -1, 1)),
    }
    tail = [
        (0.50, -0.20, -0.80),
        (0.90, -0.40, -0.20),
        (0.40, -0.90, 0),
        (-0.50, -0.85, 0),
        (-1, -0.10, 0),
        (-0.80, 0.60, 0),
        (0, 1, 0),
        (0.80, 0.60, 0),
        (1, 0, 0),
    ]
    p.basis.update(lids(max(pulse(t, 1.9, 2.0), pulse(t, 5.6, 5.7), pulse(t, 5.95, 6.05))))
    p.basis["ear_01_l"] = ear("l", 30 * pulse(t, 3.2, 3.3, 0.07) + 18 * pulse(t, 3.5, 3.56, 0.06), 6 * pulse(t, 3.2, 3.6))
    p.basis["ear_01_r"] = ear("r", 26 * pulse(t, 6.7, 6.8, 0.07))
    return p.solve(legs, tail), p.hips, getattr(p, "miss", 0)


# standing clips start from the first frame of the walk-around idle
arm.animation_data_create()
arm.animation_data.action = bpy.data.actions["idle"]
S.frame_set(0)
STAND = {b: arm.pose.bones[b].matrix_basis.to_quaternion() for b in order}
STAND_HIPS = arm.pose.bones["hips"].head.copy()


def look(t):
    """Standing, she looks to one side, up at a roof, to the other side. The ears get there first."""
    B = {b: q.copy() for b, q in STAND.items()}
    L = lambda a, b, s=0.35: ease((t - a) / s) * (1 - ease((t - b) / s))
    yaw = 48 * L(0.5, 1.8) - 42 * L(3.3, 4.6)
    pitch = -14 * L(1.0, 1.8, 0.3) - 6 * L(3.3, 4.6)
    for b, k in (("neck_01", 0.25), ("neck_02", 0.30), ("head", 0.45)):
        R = rest[b].to_3x3()
        B[b] = B[b] @ (R.inverted() @ turn(pitch * k, 0, yaw * k) @ R).to_quaternion()
    early = 14 * L(0.35, 1.7, 0.15) - 12 * L(3.15, 4.5, 0.15)
    B["ear_01_l"], B["ear_01_r"] = ear("l", max(0, early)), ear("r", max(0, -early))
    B.update(lids(max(pulse(t, 0.55, 0.65), pulse(t, 3.35, 3.45))))
    br = 0.5 * wave(t, 1 / 3)
    B["spine_03"] = B["spine_03"] @ Quaternion((1, 0, 0), deg(br))
    B["chest"] = B["chest"] @ Quaternion((1, 0, 0), deg(-br))
    return B, STAND_HIPS, 0


write("sit", 6, sit)
if bpy.data.actions.get("lick"):  # the borrowed one bends the paw like a plank
    bpy.data.actions.remove(bpy.data.actions["lick"])
write("lick", 5, lick)
write("look", 6, look)
write("backpack", 8, backpack)

# ---- to add on top of anything: they start and end at rest and touch only these bones
arc = lambda t, T, k=1.0: math.sin(math.pi * max(0, min(1, t / T))) ** k
write("blink", 0.24, lambda t: (lids(ease(t / 0.08) * (1 - ease((t - 0.10) / 0.14))), None, 0))
for q in "lr":
    write(
        f"ear_{q}",
        0.5,
        lambda t, q=q: (
            {
                f"ear_01_{q}": ear(q, 34 * pulse(t, 0.0, 0.10, 0.08) + 20 * pulse(t, 0.24, 0.30, 0.07)),
                f"ear_02_{q}": ear(q, 12 * pulse(t, 0.02, 0.14, 0.08)),
            },
            None,
            0,
        ),
    )


def meow(t):
    o = ease(t / 0.16) * (1 - ease((t - 0.42) / 0.33))
    f = 0.88 + 0.12 * wave(t, 5)
    X = lambda a: Quaternion((1, 0, 0), deg(a))
    return (
        {
            "jaw": X(-19 * o * f),
            "head": X(7 * o),
            "neck_02": X(3 * o),
            **{f"ear_01_{q}": ear(q, 7 * o, 4 * o) for q in "lr"},
            **lids(0.30 * o),
        },
        None,
        0,
    )


write("meow", 0.8, meow)
for pb in arm.pose.bones:
    pb.matrix_basis = Matrix()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
