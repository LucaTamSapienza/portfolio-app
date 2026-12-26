"""Sitting on the wall of the last picture, seen from behind. Two poses: at rest, and with a hand on the cat.
One hand is planted on the stone, so that an arm carries something and the air between it and the back shows; the other
forearm lies on its thigh. When he strokes her the whole back goes to her, and the far shoulder drops: an arm alone never does it."""

from common import *
import fk, act
from act import Ctl, mound, ease, rot, X, Y, Z

WALL = 0.48  # top of the stone in these clips
STONE = (-0.29, 0.29)  # its front and back edges, from the hips
HIPS = 0.088  # hip joints above the stone, flesh pressed under them
HAND = [0.372, 0.125, WALL + 0.0595]  # the wrist of the arm he leans on
CAT = np.array([-0.56, -0.02])  # where she sits: his right, and her tail towards whoever looks
W = 2 * math.pi

# The line of her back at the size she has in the game, from the brow to the rump: distance behind her origin, height.
SPINE = np.array(
    [(-0.205, 0.412), (-0.165, 0.392), (-0.130, 0.355), (-0.100, 0.300), (-0.075, 0.245), (-0.045, 0.200), (-0.020, 0.165), (0.000, 0.135)]
)


def rest(sk):
    c = Ctl.of(fk.stand_pose(sk))
    hip = np.array((sk.head["thigh_l"] + sk.head["thigh_r"]) / 2)
    c.v["pelvis"] = np.array([0, 0.015, WALL + HIPS]) - hip
    # weight on the left hand and a little on that side: hips go one way, shoulders come back the other
    c.r["pelvis"] = act.q(rot(X, -15) @ rot(Y, 1.5))
    for n, p, r in (("spine_01", 15, -1), ("spine_02", 15, 0), ("spine_03", 13, 0)):
        c.r[n] = act.q(rot(X, p) @ rot(Y, r) @ rot(Z, -1.5))
    c.r["neck_01"], c.r["head"] = act.q(rot(X, -6) @ rot(Y, -1)), act.q(rot(X, -13) @ rot(Z, -4) @ rot(Y, -2.5))
    c.bend("clavicle_l", roll=-3).bend("clavicle_r", roll=2)
    for s, sg in (("l", 1), ("r", -1)):
        # legs hang over the edge, one shoe a little further in
        c.foot(
            s,
            pos=[sg * (0.165 if s == "l" else 0.150), -0.452 + (0.045 if s == "l" else -0.02), 0.092],
            yaw=sg * 11,
            pitch=12,
            toe=0,
            knee=[sg * 0.26, -1, 0.5],
        )
    # The arm stands a little outside the hip and the whole palm is on the stone: heel of the hand, pads and fingertips. What does not fit in the wrist is in the lean of the arm.
    c.hand("l", pos=HAND, fingers=[0.86, 0.50, -0.03], palm=[-0.03, -0.02, -1], elbow=[0.75, 0.75, 0.1]).fingers("l", -0.15, -0.9)
    for i, (n, side) in enumerate(
        (("index", 9), ("middle", 2), ("ring", -5), ("pinky", -13))
    ):  # and they are spread, as they are when they carry something
        j = f"{n}_01_l"
        c.r[j] = act.q(Quaternion(c.r[j]).to_matrix() @ rot(Z, side))
    c.hand(
        "r", pos=[-0.125, -0.330, WALL + 0.185], fingers=[0.42, -0.80, -0.42], palm=[0.25, -0.30, -0.92], elbow=[-0.62, 0.55, -0.55]
    ).fingers("r", 0.30, 0.35)
    return c


def sitting(c0, t):
    """t from 0 to 1 and round again: three breaths, eyes along the wall."""
    b, s = math.sin(W * 3 * t), math.sin(W * t)
    c = c0.copy()
    c.spine(pitch=-1.0 * b, yaw=1.2 * s, roll=0.6 * s)
    c.bend("head", yaw=8 * math.sin(W * t + 0.5), pitch=2.5 * math.sin(W * 2 * t) - 2)
    c.hand("r", by=[0.004 * s, 0.002 * b, 0.0015 * b])
    c.foot("r", by=[0, 0, 0.004 * s], yaw=-11, pitch=12 + max(0, math.sin(W * 4 * t)) * 6 * mound(t, 0.45, 0.85))
    c.foot("l", by=[0, 0.010 * math.sin(W * t + 1), 0], yaw=11, pitch=12 + 3 * math.sin(W * 2 * t))
    return c


def stroke(k):
    """Where the palm is on her: k from 0 to 1, down from the brow and back through the air."""
    if k < 0.66:
        u, lift = ease(k / 0.66), 0.0
    else:
        u, lift = 1 - ease((k - 0.66) / 0.34), 0.055 * math.sin(math.pi * (k - 0.66) / 0.34)
    a = np.interp(u, [0, 0.12, 0.5, 1], [1.3, 1.8, 3.2, 4.7])  # along the points of SPINE
    i = np.arange(len(SPINE))
    p = np.array([np.interp(a, i, SPINE[:, 0]), np.interp(a, i, SPINE[:, 1])])
    q = np.array([np.interp(a + 0.6, i, SPINE[:, 0]), np.interp(a + 0.6, i, SPINE[:, 1])]) - np.array(
        [np.interp(a - 0.6, i, SPINE[:, 0]), np.interp(a - 0.6, i, SPINE[:, 1])]
    )
    return p, q / np.linalg.norm(q), lift, u


def petting(c0, t):
    """Two strokes for a turn."""
    k = (t * 2) % 1
    p, run, lift, u = stroke(k)
    c = sitting(c0, t)
    c.spine(yaw=-12, roll=-9 - 2.5 * u, pitch=2 + 2 * u).bend("neck_01", yaw=-8, roll=-1).bend("head", yaw=-28, pitch=14, roll=-2)
    c.bend("clavicle_r", roll=5, yaw=-4)
    # the hand comes from his side and lies across her back: fingers over the far flank, heel of the hand towards him
    n = np.array([0, -run[1], run[0]])
    n = n if n[2] > 0 else -n  # out of her back
    away = np.array([0, *run])
    fing = np.array([-0.80, 0, 0]) - away * 0.55 - n * 0.22
    at = np.array([CAT[0], CAT[1] + p[0], WALL + p[1]])
    f = fing / np.linalg.norm(fing)
    # the palm rests on her and the fingers close on what is under them, one after the other: held straight they were a rake over a cat
    c.hand("r", pos=at - f * 0.098 + n * (0.022 + lift), fingers=f, palm=-n, elbow=[-0.10, 0.50, -0.86])
    soft = 0.05 * math.sin(W * k) - 0.12 * lift / 0.055
    c.fingers("r", 0.27 + soft, 0.16)
    for i, (name, side, more) in enumerate((("index", -6, 5), ("middle", -2, 1), ("ring", 3, -2), ("pinky", 8, -5))):
        j = f"{name}_01_r"
        c.r[j] = act.q(Quaternion(c.r[j]).to_matrix() @ rot(X, more) @ rot(Z, side))
    return c


def poses(sk):
    """What the clothes are simulated in: at rest, and halfway down a stroke."""
    c = rest(sk)
    return dict(sit=sitting(c, 0).pose(), pet=petting(c, 0.13).pose())
