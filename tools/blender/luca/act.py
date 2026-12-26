"""Animation by control points: where hands and feet are, how the back bends. Limbs are solved again on every frame,
so hands stay on grips and soles stay on the ground whatever the body does in between."""

from common import *
import fk, pack
from fk import X, Y, Z, rot, Pose, Skeleton

FPS = 30
TRUNK = ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head", "clavicle_l", "clavicle_r")
FING = [f"{f}_0{i}_{s}" for s in "lr" for f in ("index", "middle", "ring", "pinky", "thumb") for i in (1, 2, 3)]


def q(m):
    return np.array(m.to_quaternion())


def slerp(a, b, t):
    a, b = Quaternion(a), Quaternion(b)
    if a.dot(b) < 0:
        b = -b
    return np.array(a.slerp(b, t))


class Ctl:
    """One key pose, as a list of vectors (v) and rotations (r)."""

    def __init__(self, sk):
        self.sk, self.v, self.r = sk, {}, {}

    @staticmethod
    def of(p):
        c = Ctl(p.sk)
        g, pos = p.solve()
        c.v["pelvis"] = np.array(p.offset)
        for n in TRUNK:
            c.r[n] = q(p.local.get(n, Matrix.Identity(3)))
        for n in FING:
            c.r[n] = q(p.local.get(n, Matrix.Identity(3)))
        for s in "lr":
            c.v["hand_" + s], c.v["foot_" + s] = np.array(pos["hand_" + s]), np.array(pos["foot_" + s])
            c.r["hand_" + s], c.r["foot_" + s] = q(g["hand_" + s]), q(g["foot_" + s])
            c.r["ball_" + s] = q(p.local.get("ball_" + s, Matrix.Identity(3)))
            for up, lo, en, k in (("upperarm_", "lowerarm_", "hand_", "elbow_"), ("thigh_", "calf_", "foot_", "knee_")):
                a, b, e = pos[up + s], pos[lo + s], pos[en + s]
                d = (e - a).normalized()
                w = (b - a) - d * (b - a).dot(d)
                c.v[k + s] = np.array(w.normalized()) if w.length > 1e-4 else np.array((0, 1, 0) if k == "elbow_" else (0, -1, 0))
        return c

    def copy(self):
        c = Ctl(self.sk)
        c.v = {k: x.copy() for k, x in self.v.items()}
        c.r = {k: x.copy() for k, x in self.r.items()}
        return c

    # ---- stage directions
    def move(self, x=0, y=0, z=0):
        self.v["pelvis"] = self.v["pelvis"] + [x, y, z]
        return self

    def bend(self, n, pitch=0, yaw=0, roll=0, add=True):
        m = rot(Z, yaw) @ rot(X, pitch) @ rot(Y, roll)
        self.r[n] = q((Quaternion(self.r[n]).to_matrix() if add else Matrix.Identity(3)) @ m)
        return self

    def spine(self, pitch=0, yaw=0, roll=0):
        for n in ("spine_01", "spine_02", "spine_03"):
            self.bend(n, pitch / 3, yaw / 3, roll / 3)
        return self

    def hand(self, s, pos=None, fingers=None, palm=None, elbow=None, by=None):
        if pos is not None:
            self.v["hand_" + s] = np.array(pos, float)
        if by is not None:
            self.v["hand_" + s] = self.v["hand_" + s] + by
        if fingers is not None:
            f, a, n = fk.hand_axes(self.sk, s)
            self.r["hand_" + s] = q(fk.frame(Vector(fingers), Vector(palm)) @ fk.frame(f, n).transposed())
        if elbow is not None:
            self.v["elbow_" + s] = np.array(elbow, float)
        return self

    def foot(self, s, pos=None, yaw=None, pitch=0, toe=0, knee=None, by=None):
        """pitch: heel up is positive. toe: bend of the front of the shoe."""
        if pos is not None:
            self.v["foot_" + s] = np.array(pos, float)
        if by is not None:
            self.v["foot_" + s] = self.v["foot_" + s] + by
        if yaw is not None:
            self.r["foot_" + s] = q(rot(Z, yaw) @ rot(X, pitch))
        self.r["ball_" + s] = q(rot(X, -toe))
        if knee is not None:
            self.v["knee_" + s] = np.array(knee, float)
        return self

    def fingers(self, s, k, thumb=0.5):
        """k = 0 open hand, 1 fist."""
        p = Pose(self.sk)
        fk.curl(p, s, (8 + 60 * k, 12 + 75 * k, 6 + 45 * k))
        fk.thumb(p, s, (8 + 30 * thumb, 6 + 26 * thumb, 6 + 26 * thumb), 8)
        for n in FING:
            if n.endswith("_" + s):
                self.r[n] = q(p.local[n])
        return self

    def pose(self):
        p = Pose(self.sk)
        p.offset = Vector(self.v["pelvis"])
        for n in TRUNK + tuple(FING):
            p.local[n] = Quaternion(self.r[n]).to_matrix()
        for s in "lr":
            p.arm(s, Vector(self.v["hand_" + s]), Vector(self.v["elbow_" + s]))
            p.absolute["hand_" + s] = Quaternion(self.r["hand_" + s]).to_matrix()
            p.leg(s, Vector(self.v["foot_" + s]), Vector(self.v["knee_" + s]))
            p.absolute["foot_" + s] = Quaternion(self.r["foot_" + s]).to_matrix()
            p.local["ball_" + s] = Quaternion(self.r["ball_" + s]).to_matrix()
        p.hold_pack(hang(p))
        return p


def lerp(a, b, t):
    c = Ctl(a.sk)
    for k in a.v:
        c.v[k] = a.v[k] * (1 - t) + b.v[k] * t
    for k in a.r:
        c.r[k] = slerp(a.r[k], b.r[k], t)
    return c


_hang = {}


def hang(p):
    """Where the backpack hangs for any bend of the back, learnt from the two poses the straps were fitted in."""
    if not _hang:
        for w, f in (("ride", fk.ride_pose), ("walk", fk.stand_pose)):
            g, pos = f(p.sk).solve()
            m = Matrix.Translation(pos["spine_03"]) @ g["spine_03"].to_4x4()
            rel = m.inverted() @ pack.matrix(w)
            _hang[w] = (g["spine_03"].to_euler("XYZ").x, rel.to_translation(), rel.to_quaternion())
    g, pos = p.solve()
    x = g["spine_03"].to_euler("XYZ").x
    (x0, t0, q0), (x1, t1, q1) = _hang["walk"], _hang["ride"]
    k = max(0.0, min(1.0, (x - x0) / (x1 - x0)))
    rel = Matrix.Translation(t0.lerp(t1, k)) @ q0.slerp(q1, k).to_matrix().to_4x4()
    return Matrix.Translation(pos["spine_03"]) @ g["spine_03"].to_4x4() @ rel


def ease(t, kind="io"):
    if kind == "io":
        return t * t * (3 - 2 * t)
    if kind == "in":
        return t * t
    if kind == "out":
        return 1 - (1 - t) ** 2
    return t


def play(keys, frame):
    """keys: [(frame, Ctl, easing)], easing into that key. Limbs can be split in time with `overlay`."""
    if frame <= keys[0][0]:
        return keys[0][1]
    for (f0, a, _), (f1, b, e) in zip(keys[:-1], keys[1:]):
        if frame <= f1:
            return lerp(a, b, ease((frame - f0) / (f1 - f0), e))
    return keys[-1][1]


def record(rig, name, length, fn, step=1):
    """Bake one action: fn(frame) -> Pose."""
    a = bpy.data.actions.new(name)
    a.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = a
    f = 0
    while f <= length:
        fn(f).apply(f)
        f += step
    for fc in a.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    print("ACTION", name, length, round(length / FPS, 2), "s")
    return a


def mound(t, a, b):
    """0 before a, 1 at the middle, 0 after b."""
    if t <= a or t >= b:
        return 0.0
    return math.sin(math.pi * (t - a) / (b - a))
