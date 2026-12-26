"""What they do: walking, waiting, talking, driving. Written once on Luca's skeleton, worn by every body of cast.py.
   blender -b --factory-startup -P tools/blender/folk/moves.py -- <luca.blend> <out dir> [names]
A move is a list of rotations in world axes, away from the pose the body is born in, plus where the pelvis is: no lengths in it, so a short
woman and a tall man can both use it. Walk and run are Luca's (Quaternius, CC0, calmed down); all the others are keyed here."""

import sys, os, math
import numpy as np

BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"] + [
    f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")
]
PARENT = [-1, 0, 1, 2, 3, 4] + [k for o in (6, 14) for k in (3, o, o + 1, o + 2, 0, o + 4, o + 5, o + 6)]
HIP = 0.995


def mats(H, clip, phase):
    """Rotation and place of every bone at a point of the loop, for a skeleton whose joints rest at H."""
    Q, P = clip["Q"], clip["P"]
    n = len(Q)
    x = (phase % 1) * n
    i = int(x) % n
    k = x - int(x)
    q = Q[i] * (1 - k) + Q[(i + 1) % n] * k
    q /= np.linalg.norm(q, axis=1)[:, None]
    w, a, b, c = q.T
    R = np.stack(
        [
            1 - 2 * (b * b + c * c),
            2 * (a * b - c * w),
            2 * (a * c + b * w),
            2 * (a * b + c * w),
            1 - 2 * (a * a + c * c),
            2 * (b * c - a * w),
            2 * (a * c - b * w),
            2 * (b * c + a * w),
            1 - 2 * (a * a + b * b),
        ],
        1,
    ).reshape(-1, 3, 3)
    pos = np.zeros((len(q), 3))
    off = P[i] * (1 - k) + P[(i + 1) % n] * k
    for j, p in enumerate(PARENT):
        pos[j] = H[0] + off * (H[0][2] / HIP) if p < 0 else pos[p] + R[p] @ (H[j] - H[p])
    return R, pos


def skin(z, L, clip, phase):
    global PARENT
    if "parent" in z:
        PARENT = list(z["parent"])
    H = z["H"]
    R, pos = mats(H, clip, phase)
    V, J, W = z[f"V{L}"], z[f"J{L}"], z[f"W{L}"]
    out = np.zeros_like(V)
    for k in range(4):
        j = J[:, k]
        out += W[:, k : k + 1] * (np.einsum("nij,nj->ni", R[j], V - H[j]) + pos[j])
    return out


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1 :]
    SRC, OUT, ONLY = A[0], A[1], A[2:]
    sys.argv = sys.argv[: sys.argv.index("--")]
    os.makedirs(OUT, exist_ok=True)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../luca"))
    import bpy
    from mathutils import Matrix, Vector, Quaternion
    import fk, act
    from act import Ctl, rot, X, Y, Z

    act.hang = lambda p: Matrix.Identity(4)
    bpy.ops.wm.open_mainfile(filepath=SRC)
    rig = bpy.data.objects["rig"]
    sk = fk.Skeleton(rig)
    S = bpy.context.scene
    tau = 2 * math.pi

    def save(name, frames, fps, stride=0.0, loop=True):
        """frames: (rotations by bone, pelvis offset)."""
        if ONLY and name not in ONLY:
            return
        Q = np.array([[list(Matrix(g[b]).to_quaternion()) for b in BONES] for g, _ in frames])
        P = np.array([o for _, o in frames])
        for i in range(1, len(Q)):
            Q[i][(Q[i] * Q[i - 1]).sum(1) < 0] *= -1
        np.savez_compressed(f"{OUT}/{name}.npz", Q=Q, P=P, fps=fps, stride=stride)
        print("MOVE", name, len(frames), "frames", round(len(frames) / fps, 2), "s")

    def of(p):
        g, pos = p.solve()
        return g, np.array(pos["pelvis"] - sk.head["pelvis"])

    def loop(name, seconds, fps, f):
        n = int(round(seconds * fps))
        save(name, [of(f(i / n).pose()) for i in range(n)], fps)

    def bump(t, a, b, soft=0.25):
        """Up, stay, down: 0 outside a..b, 1 in the middle."""
        x = (t - a) / (b - a)
        return 0.0 if x <= 0 or x >= 1 else act.ease(min(1, min(x, 1 - x) / soft))

    # ---- from the library: read what the rig does, frame by frame
    def played(action, step):
        a = bpy.data.actions[action]
        rig.animation_data_create()
        rig.animation_data.action = a
        if getattr(a, "slots", None):
            rig.animation_data.action_slot = a.slots[0]
        out = []
        for f in range(0, int(a.frame_range[1]), step):
            S.frame_set(f)
            g = {b.name: b.matrix.to_3x3() @ rig.data.bones[b.name].matrix_local.to_3x3().inverted() for b in rig.pose.bones}
            out.append((g, np.array(rig.pose.bones["pelvis"].head - sk.head["pelvis"])))
        return out

    def ctl(g, off):
        """The same moment as something one can still direct."""
        p = fk.Pose(sk)
        p.offset = Vector(off)
        for n in sk.order:
            par = sk.parent[n]
            if par:
                p.local[n] = Matrix(g[par]).transposed() @ Matrix(g[n])
        return Ctl.of(p)

    walk = played("walk", 2)
    save("walk", walk, 15, 1.54)
    jog = played("jog", 2)

    def gait(name, f):
        out = []
        [out.append(of(f(ctl(*w), i / len(walk)).pose())) for i, w in enumerate(walk)]
        save(name, out, 15, 1.54)

    sh = {s: np.array(sk.head["upperarm_" + s]) for s in "lr"}
    hip = np.array(sk.head["pelvis"])

    def at(c, s, d, frm="chest"):  # a hand, from the shoulder it hangs from, carried by the body
        g, pos = c.pose().solve()
        return np.array(pos["upperarm_" + s] if frm == "chest" else pos["pelvis"]) + np.array(d, float)

    def stroll(c, t):  # hands behind the back, like everybody's grandfather
        c.spine(5)
        c.bend("head", -3)
        c.hand("r", at(c, "r", (0.05, 0.165, 0.03), "hip"), (0.75, 0.15, -0.55), (0, 1, 0.1), (-1, 0.55, 0))
        c.hand("l", at(c, "l", (-0.06, 0.185, 0.00), "hip"), (-0.75, 0.15, -0.6), (0, 1, 0.1), (1, 0.55, 0))
        return c

    gait("stroll", stroll)

    def run():  # the library runs with straight arms, a runner carries his folded: from the hip to the chin
        cs = [ctl(*w) for w in jog]
        sw = {s: np.array([-(c.v["hand_" + s][1] - c.pose().solve()[1]["upperarm_" + s][1]) for c in cs]) for s in "lr"}
        out = []
        for i, c in enumerate(cs):
            for s, sg in (("l", 1), ("r", -1)):
                k = (sw[s][i] - sw[s].min()) / np.ptp(sw[s])
                a, b = np.array((sg * 0.10, 0.03, -0.335)), np.array((-sg * 0.07, -0.335, -0.115))
                c.hand(
                    s,
                    at(c, s, a * (1 - k) + b * k + [sg * 0.02 * math.sin(math.pi * k), 0, -0.03 * math.sin(math.pi * k)]),
                    (-sg * (0.1 + 0.4 * k), -1 + 0.3 * k, -0.1 + 1.0 * k),
                    (-sg, 0, 0),
                    (sg * 0.35, 1, -0.25),
                )
                c.fingers(s, 0.75)
            out.append(of(c.pose()))
        save("run", out, 15, 2.75)

    run()

    def bags(c, t):
        for s, sg in (("l", 1), ("r", -1)):
            a = math.cos(tau * t) * sg
            c.hand(s, at(c, s, (sg * 0.075, -0.02 + 0.045 * a, -0.505)), (0, -0.12, -1), (-sg, 0.1, 0), (sg * 0.4, 1, 0))
            c.fingers(s, 0.7)
        return c.spine(2)

    gait("bags", bags)

    def lead(c, t):
        c.hand("r", at(c, "r", (-0.02, -0.25 + 0.015 * math.sin(tau * 2 * t), -0.36)), (0.05, -1, -0.12), (0.3, 0, -1), (-0.6, 0.9, -0.4))
        return c

    gait("lead", lead)

    # ---- standing: the weight is always on one leg, and now and then it changes
    def stand(load=0.8, out=0.0, step=0.06):
        """load: 1 all on the left leg, -1 all on the right one."""
        c = Ctl.of(fk.stand_pose(sk))
        c.move(0.052 * load, 0, -0.010 * abs(load))
        c.bend("pelvis", roll=-4.5 * load)
        c.spine(roll=6 * load)
        c.bend("neck_01", roll=-1.5 * load)
        for s, sg in (("l", 1), ("r", -1)):
            free = max(0, -load * sg)
            c.foot(
                s, by=[sg * (0.012 + out + 0.02 * free), -step * free, 0], yaw=sg * (9 + 13 * free), knee=(sg * (0.12 + 0.3 * free), -1, 0)
            )
        return c

    def breathe(c, t, n=2):
        b = math.sin(tau * t * n)
        c.bend("spine_03", -0.7 * b)
        [c.bend(f"clavicle_{s}", roll=-0.5 * b * (1 if s == "l" else -1)) for s in "lr"]
        return c

    def pocket(c, s):
        sg = 1 if s == "l" else -1
        c.hand(s, at(c, s, (sg * 0.132, -0.055, -0.005), "hip"), (-sg * 0.25, -0.35, -1), (-sg, 0.25, 0), (sg * 1, 0.75, 0))
        return c.fingers(s, 0.2)

    def on_hip(c, s):
        sg = 1 if s == "l" else -1
        c.hand(s, at(c, s, (sg * 0.185, -0.03, 0.085), "hip"), (-sg * 0.55, -0.9, -0.45), (-sg * 0.9, 0.4, 0.2), (sg * 1, 0.45, 0))
        return c.fingers(s, 0.25)

    def phone(t):  # reading a phone, thumb going
        c = breathe(stand(0.8 + 0.12 * math.sin(tau * t)), t)
        c.spine(5)
        c.bend("neck_01", 9)
        c.bend("head", 13 + 1.5 * math.sin(tau * 2 * t), 5 + 2 * math.sin(tau * t))
        c.hand(
            "r", at(c, "r", (0.13, -0.285 + 0.004 * math.sin(tau * 9 * t), -0.135)), (0.35, -0.75, 0.55), (0.1, 0.55, 0.8), (-0.8, 0.4, -1)
        )
        c.fingers("r", 0.45)
        return pocket(c, "l")

    loop("phone", 8, 10, phone)

    def lookup(t):  # hands in the pockets, all that stone overhead
        c = breathe(stand(-0.7 + 0.2 * math.sin(tau * t)), t)
        c.spine(-7)
        c.bend("neck_01", -9)
        c.bend("head", -12 + 3 * math.sin(tau * t), 11 * math.sin(tau * t + 0.8))
        return pocket(pocket(c, "l"), "r")

    loop("lookup", 9, 8, lookup)

    def wait(t):  # is it coming? a look down the road, a look at nothing
        g = bump(t, 0.08, 0.42) - 0.7 * bump(t, 0.58, 0.86)
        c = breathe(stand(0.75 * math.cos(tau * t) if False else 0.7), t)
        c.spine(1, 9 * g)
        c.bend("neck_01", 0, 14 * g)
        c.bend("head", 1, 30 * g)
        c.move(0, -0.012 * abs(g), 0)
        return pocket(pocket(c, "l"), "r")

    loop("wait", 11, 10, wait)

    def folded(c):
        g, pos = c.pose().solve()
        k = np.array(pos["spine_03"]) + np.array(g["spine_03"] @ Vector((0, -0.215, 0.035)))
        c.hand("l", k + [-0.115, -0.035, 0.030], (-0.9, 0.2, 0.35), (0, 1, 0.15), (0.6, -0.15, -1))
        c.hand("r", k + [0.125, 0.0, -0.035], (0.9, 0.25, 0.25), (0, 1, 0.1), (-0.6, -0.15, -1))
        return c.fingers("l", 0.3).fingers("r", 0.3)

    def arms(t):  # arms folded on the door of his own shop
        g = bump(t, 0.3, 0.6)
        c = breathe(stand(-0.75), t)
        c.spine(-3)
        c.bend("head", 2 - 4 * g, 16 * g - 5)
        return folded(c)

    loop("arms", 10, 8, arms)

    def cup(t):  # a coffee, one sip in the middle of nothing
        g = bump(t, 0.35, 0.62, 0.34)
        c = breathe(stand(0.75), t)
        c.spine(2 - 5 * g)
        c.bend("head", 6 - 15 * g, 8 * (1 - g))
        a, b = np.array(at(c, "r", (0.09, -0.27, -0.23))), np.array(c.pose().solve()[1]["head"]) + [-0.035, -0.165, -0.035]
        k = a * (1 - g) + b * g + [-0.03 * math.sin(math.pi * g), -0.03 * math.sin(math.pi * g), 0]
        c.hand(
            "r",
            k,
            np.array((0.55, -0.8, 0.15)) * (1 - g) + np.array((0.8, 0.1, 0.6)) * g,
            np.array((0.75, 0.6, 0)) * (1 - g) + np.array((0.2, 0.95, -0.2)) * g,
            (-0.8, 0.3, -1),
        )
        c.fingers("r", 0.55)
        return pocket(c, "l")

    loop("cup", 9, 10, cup)

    def chat(t):  # somebody who talks with his hands, that is, somebody
        a, b, e = bump(t, 0.04, 0.40), bump(t, 0.30, 0.66), bump(t, 0.68, 0.97)
        w = math.sin(tau * 8 * t)
        c = breathe(stand(0.8 - 0.5 * b), t)
        c.spine(4 * a - 2 * b, 6 * (a - e))
        c.bend("head", 3 * w * (a + e) * 0.8, 9 * (b - a), 4 * (a - b))
        r0, r1 = np.array(at(c, "r", (0.02, -0.12, -0.43))), np.array(at(c, "r", (-0.03, -0.33, -0.13 + 0.045 * w)))
        l0, l1 = np.array(at(c, "l", (-0.02, -0.12, -0.43))), np.array(at(c, "l", (0.04, -0.33, -0.15 - 0.045 * w)))
        kr, kl = max(a, 0.9 * e), max(b, 0.95 * e)
        c.hand(
            "r",
            r0 * (1 - kr) + r1 * kr,
            (0.15, -0.75 - 0.2 * kr, -0.9 + 1.2 * kr),
            (0.7, 0.1 + 0.3 * kr, 0.55 * kr + 0.05),
            (-0.7, 0.6, -0.8),
        )
        c.hand(
            "l",
            l0 * (1 - kl) + l1 * kl,
            (-0.15, -0.75 - 0.2 * kl, -0.9 + 1.2 * kl),
            (-0.7, 0.1 + 0.3 * kl, 0.55 * kl + 0.05),
            (0.7, 0.6, -0.8),
        )
        c.fingers("r", 0.35 - 0.2 * kr)
        return c.fingers("l", 0.35 - 0.2 * kl)

    loop("chat", 8, 12, chat)

    def listen(t):  # one hand on the hip; he nods, he has heard it before
        n = bump(t, 0.30, 0.44) * math.sin(tau * 14 * t) + bump(t, 0.74, 0.86) * math.sin(tau * 14 * t)
        c = breathe(stand(-0.85), t)
        c.spine(-2, -4)
        c.bend("head", 2 + 6 * n, 5 * math.sin(tau * t), 5)
        c.hand("l", at(c, "l", (-0.01, -0.09, -0.48)), (-0.05, -0.25, -1), (-1, 0.25, 0), (0.4, 1, 0))
        return on_hip(c, "r")

    loop("listen", 8, 10, listen)

    def photo(t):  # both hands on the phone, elbows in, one step back in the mind
        p = 7 * math.sin(tau * t)
        c = breathe(stand(0.35, 0.02), t)
        c.spine(-4, p * 0.6)
        c.bend("head", -7 + 2 * math.sin(tau * 2 * t), p * 0.3)
        g, pos = c.pose().solve()
        R = Matrix(g["spine_03"])
        h = np.array(pos["head"])
        f = R @ Vector((0, -0.345, 0.055))
        s_ = R @ Vector((0.062, 0, 0))
        c.hand("r", h + np.array(f) - np.array(s_) + [0, 0, 0.004], (0.35, -0.45, 0.85), (0.75, 0.3, 0.1), (-0.55, -0.1, -1))
        c.hand("l", h + np.array(f) + np.array(s_), (-0.35, -0.45, 0.85), (-0.75, 0.3, 0.1), (0.55, -0.1, -1))
        return c.fingers("r", 0.5).fingers("l", 0.5)

    loop("photo", 8, 8, photo)

    def point(t):  # up there, no, higher
        g = bump(t, 0.06, 0.62, 0.22)
        w = math.sin(tau * 5 * t) * g
        c = breathe(stand(-0.7), t)
        c.spine(-3 * g, 12 * g)
        c.bend("neck_01", -5 * g)
        c.bend("head", -9 * g, 9 * g - 14 * bump(t, 0.66, 0.96))
        a, b = np.array(at(c, "l", (0.0, -0.07, -0.49))), np.array(at(c, "l", (0.16, -0.40 + 0.02 * w, 0.26 + 0.03 * w)))
        k = a * (1 - g) + b * g + np.array([0.06, -0.12, 0]) * math.sin(math.pi * g)
        c.hand(
            "l",
            k,
            np.array((0, -0.25, -1)) * (1 - g) + np.array((0.3, -0.8, 0.55)) * g,
            np.array((-1, 0.2, 0)) * (1 - g) + np.array((-0.6, 0, -0.7)) * g,
            (0.6, 0.8, -0.6),
        )
        c.fingers("l", 0.3 + 0.1 * g)
        return pocket(c, "r")

    loop("point", 9, 10, point)

    def sell(t):  # a bunch in the crook of the arm, one flower always on its way to somebody
        g = bump(t, 0.10, 0.46) + bump(t, 0.60, 0.92) * 0.8
        c = breathe(stand(0.6 * math.cos(tau * t)), t)
        c.spine(3 + 4 * g, -8 * g)
        c.bend("head", 1, 14 * math.sin(tau * t) - 6 * g)
        c.hand("l", at(c, "l", (-0.10, -0.235, -0.21)), (-0.75, -0.55, 0.30), (-0.2, 0.8, 0.3), (0.8, 0.3, -1))
        c.fingers("l", 0.6)
        a, b = np.array(at(c, "r", (0.10, -0.25, -0.22))), np.array(at(c, "r", (-0.02, -0.43, -0.10)))
        c.hand("r", a * (1 - g) + b * g, (0.1, -0.9, 0.25), (0.8, 0.1, 0.1), (-0.7, 0.5, -0.9))
        return c.fingers("r", 0.75)

    loop("sell", 9, 10, sell)

    def beat(t):  # a carpet over the railing: back, wait, and down it comes
        k = t * 5 % 1
        up = act.ease(min(1, k / 0.55)) if k < 0.55 else max(0, 1 - ((k - 0.55) / 0.17) ** 2) if k < 0.72 else 0
        c = stand(0.2, 0.03)
        c.spine(13 - 13 * up, 8 - 24 * up)
        c.bend("head", 10 - 4 * up, 4 + 10 * up)
        a, b = np.array(at(c, "r", (0.08, -0.47, -0.13))), np.array(at(c, "r", (-0.15, -0.03, 0.27)))
        q = a * (1 - up) + b * up
        c.hand("r", q, np.array((0.1, -1, -0.5)) * (1 - up) + np.array((0.0, 0.1, 1)) * up, (0.95, 0, 0.1), (-1, 0.2, -0.3))
        c.fingers("r", 0.9)
        c.hand("l", at(c, "l", (-0.02, -0.36, -0.40)), (-0.1, -1, -0.2), (0, 0.1, -1), (0.9, 0.3, -0.6))
        return c.fingers("l", 0.6)

    loop("beat", 5.2, 15, beat)

    def sweep(t):  # the piece of pavement in front of one's own door
        a = math.sin(tau * 3 * t)
        c = stand(0.25 * a, 0.03)
        c.spine(15, 9 * a)
        c.bend("head", 9, -6 * a)
        c.hand("r", at(c, "r", (0.10 + 0.05 * a, -0.24, -0.12)), (0.5, -0.8, 0.1), (0.5, 0.5, -0.4), (-1, 0.3, -0.4))
        c.hand("l", at(c, "l", (-0.10 + 0.16 * a, -0.33, -0.38)), (-0.5, -0.8, -0.2), (-0.5, 0.5, -0.4), (1, 0.3, -0.4))
        return c.fingers("l", 0.85).fingers("r", 0.85)

    loop("sweep", 5.4, 15, sweep)

    # ---- sitting
    def sit(h, feet=-0.42, open_=0.12, lean=8, back=0.0):
        c = Ctl.of(fk.stand_pose(sk))
        c.move(0, back, h - hip[2])
        c.bend("pelvis", -14)
        c.spine(lean)
        c.bend("neck_01", -2)
        c.bend("head", 6 - lean * 0.35)
        for s, sg in (("l", 1), ("r", -1)):
            c.foot(s, pos=(sg * open_, feet + (0.05 if s == "r" else 0), 0.10), yaw=sg * 8, knee=(sg * 0.15, -1, 0.7))
        return c

    def joints(c):
        g, pos = c.pose().solve()
        return {k: np.array(v) for k, v in pos.items()}

    J0 = {k: np.array(v) for k, v in sk.head.items()}
    UP, FORE = np.linalg.norm(J0["upperarm_l"] - J0["lowerarm_l"]), np.linalg.norm(J0["lowerarm_l"] - J0["hand_l"])

    def slump(h, feet, open_, elbows, lo, hi, tilt=-16):
        """Somebody whose weight goes through his elbows: the back bends, most of it between the shoulder blades, until they rest on something."""

        def at_(k):
            c = sit(h, feet, open_, 0)
            c.bend("pelvis", tilt + 14)
            c.bend("spine_01", 0.24 * k)
            c.bend("spine_02", 0.36 * k)
            c.bend("spine_03", 0.40 * k)
            return c

        def off(k):
            j = joints(at_(k))
            return np.linalg.norm(elbows(j, "l", 1) - j["upperarm_l"]) - UP

        ks = np.linspace(lo, hi, 25)
        k = min(ks, key=lambda k: abs(off(k)))
        print("SLUMP", round(float(k)), "deg, misses by", round(float(off(k)) * 1000), "mm")
        return at_(k), k

    def rest(c, s, elbow, along, palm=(0, 0, -1), curl=0.25):
        """Elbow there, forearm that way."""
        j = joints(c)
        a = np.array(along, float)
        a /= np.linalg.norm(a)
        u = j["upperarm_" + s]
        d = elbow - u
        e = u + d / np.linalg.norm(d) * UP
        h = e + a * FORE
        w = h - u
        w /= np.linalg.norm(w)
        c.hand(s, h, tuple(a + [0, 0, -0.25]), palm, tuple((e - u) - w * ((e - u) @ w)))
        return c.fingers(s, curl)

    knee = lambda j, s, sg: j["thigh_" + s] * 0.30 + j["calf_" + s] * 0.70 + [0, 0, 0.082]

    def telling(name, h, feet):  # forearms on the thighs, hands between the knees; one of them has something to say and goes up with it
        base, k = slump(h, feet, 0.16, knee, 20, 95)

        def f(t):
            g = bump(t, 0.1, 0.6)
            w = math.sin(tau * 6 * t) * g
            c = breathe(base.copy(), t)
            c.bend("neck_01", -0.16 * k)
            c.bend("head", -0.34 * k + 2 * w, 13 + 9 * math.sin(tau * t))
            j = joints(c)
            rest(c, "r", knee(j, "r", -1), (0.42, -0.86, -0.30), (0.75, 0.25, -0.6), 0.3)
            d = np.array((-0.42, -0.86, -0.27)) * (1 - g) + np.array((-0.12 + 0.10 * w, -0.80, 0.62 + 0.12 * w)) * g
            return rest(
                c, "l", knee(j, "l", 1), d, tuple(np.array((-0.75, 0.25, -0.6)) * (1 - g) + np.array((-0.7, 0.1, 0.7)) * g), 0.3 - 0.12 * g
            )

        loop(name, 8, 10, f)

    def idle(name, h, feet):  # both hands flat on the edge, shoulders up by the ears: looking at whoever goes by
        def f(t):
            c = breathe(sit(h, feet=feet, open_=0.10, lean=0), t)
            c.bend("pelvis", -5)
            c.bend("spine_01", 7)
            c.bend("spine_02", 9)
            c.bend("spine_03", 5)
            c.bend("neck_01", -4)
            c.bend("head", -7 + 3 * math.sin(tau * t), -15 + 14 * math.sin(tau * t + 1))
            for s, sg in (("l", 1), ("r", -1)):
                c.bend("clavicle_" + s, roll=-7 * sg)
                c.hand(s, (sg * 0.25, 0.165, h - 0.052), (sg * 0.55, -0.8, -0.12), (0, 0, -1), (sg * 0.35, 1, 0))
                c.fingers(s, -0.12)
            return c

        loop(name, 9, 8, f)

    telling("seat_a", 0.535, -0.44)
    idle("seat_b", 0.535, -0.50)  # on a bench
    telling("perch_a", 0.63, -0.42)
    idle("perch_b", 0.63, -0.46)  # on a rim a hand higher: the feet still reach the ground
    # on a flight of steps, feet two steps below: the origin is on the step where the feet are, the seat .32 above it
    telling("step_a", 0.405, -0.62)

    def lounge():  # elbows on the step above
        el = lambda j, s, sg: np.array((sg * 0.27, 0.27, 0.525))
        base, k = slump(0.405, -0.72, 0.11, el, -40, 20, -24)

        def f(t):
            c = breathe(base.copy(), t)
            c.bend("neck_01", 6)
            c.bend("head", 2 + 3 * math.sin(tau * t), -18 + 12 * math.sin(tau * t + 1))
            for s, sg in (("l", 1), ("r", -1)):
                rest(c, s, el(None, s, sg), (-sg * 0.42, -0.9, -0.06), (-sg * 0.2, 0, -1), 0.2)
            return c

        loop("step_b", 9, 8, f)

    lounge()

    def drive(t, wheel=(0, -0.47, 0.905), pelvis=0.665, r=0.180, ape=False):
        """The root is under the seat; the wheel is where the car keeps it."""
        c = Ctl.of(fk.stand_pose(sk))
        c.move(0, 0.02 if not ape else 0.0, pelvis - hip[2])
        c.bend("pelvis", -24 if not ape else -8)
        c.spine(12 if not ape else 14)
        c.bend("neck_01", 7 if not ape else -2)
        c.bend("head", 3 + 1.2 * math.sin(tau * t), 5 * math.sin(tau * t + 1) + 9 * bump(t, 0.55, 0.72))
        a = 3.5 * math.sin(tau * t) + 2 * math.sin(tau * 3 * t)
        for s, sg in (("l", 1), ("r", -1)):
            k = math.radians(sg * a + 14)
            w = np.array(wheel, float) + (
                np.array([sg * r * math.cos(k), 0.42 * r * math.sin(k) * sg * sg, 0.9 * r * math.sin(k)])
                if not ape
                else np.array([sg * 0.262, 0.012 * sg * a / 4, 0.0])
            )
            c.hand(
                s,
                w + ([sg * 0.015, 0.085, -0.015] if not ape else [0, 0.085, 0.030]),
                (-sg * 0.35, -0.85, 0.30) if not ape else (-sg * 0.1, -1, -0.15),
                (-sg * 0.55, -0.35, -0.75) if not ape else (0, 0.1, -1),
                (sg * 0.8, 0.5, -0.75),
            )
            c.fingers(s, 0.8)
            c.foot(
                s,
                pos=(sg * (0.12 if not ape else 0.17), -0.62 if not ape else -0.30, 0.37 if not ape else 0.50),
                yaw=sg * 6,
                pitch=-32 if not ape else -6,
                knee=(sg * 0.35, -0.6, 1),
            )
        return c

    loop("drive", 8, 8, drive)
    loop("drive_ape", 8, 8, lambda t: drive(t, (0, -0.36, 1.0), 0.755, ape=True))
