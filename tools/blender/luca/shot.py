"""The poses of the shot in the office, for whoever has to stand in them: the clips (12_shot.py) and the cloth that falls on him (03_sim.py)."""
from common import *
import fk, act
from act import Ctl, play

R = .070
# Where the ball is in the right hand, along the fingers and out of the palm. src/actors/luca/body.ts (`palms`) has the same two numbers.
ALONG, OUT = .118, .024 + R
n1 = lambda v: np.array(v, float) / np.linalg.norm(v)


def hold(c, ball, fingers, palm, elbow=(-.10, -1, -.55), guide=1., left=None):
    """Right hand under the ball: the wrist goes where the ball wants it. `guide`: 1 the left hand is on its side, 0 it has gone."""
    p, f = np.array(ball, float), n1(fingers)
    n = np.array(palm, float); n = n1(n - f * n.dot(f))
    c.hand('r', pos=p - f * ALONG - n * OUT, fingers=f, palm=n, elbow=elbow)
    c.fingers('r', .16, .10)
    lf = n1([-.10, -.30, 1]); ln = n1([-1, 0, -.10])
    at = p + np.array([R + .026, .005, 0]) - lf * .10
    if left is not None:
        at = at * guide + np.array(left, float) * (1 - guide)
    c.hand('l', pos=at, fingers=lf, palm=ln, elbow=[.75, -.55, -.8]).fingers('l', .06, .0)
    return c


from types import SimpleNamespace
UP, FW, IN = np.array([0, 0, 1.]), np.array([0, -1., 0]), np.array([1., 0, 0])
SET = ([-.205, -.225, 1.735], UP * .75 - FW * .62, UP * .72 + FW * .70)     # the wrist is cocked back, the ball lies on it like on a tray
LEFT, AWAY = [.150, -.355, 1.60], [.300, -.330, 1.400]       # the other hand while it still keeps the ball company, and once it has let go


def bend(c, s, **deg):
    """More or less curl for single fingers: degrees at the knuckle, a little less further on."""
    f, a, n = fk.hand_axes(c.sk, s)
    for name, d in deg.items():
        for j, k in ((1, 1), (2, .8), (3, .5)):
            m = Matrix.Rotation(math.radians(d * k), 3, f.cross(n))
            c.r[f'{name}_0{j}_{s}'] = act.q(Quaternion(c.r[f'{name}_0{j}_{s}']).to_matrix() @ m)
    return c


def spread(c, s, k):
    """Fingers apart, as they are when a ball has just rolled off them."""
    f, a, n = fk.hand_axes(c.sk, s)
    for name, deg in (('index', 7), ('middle', 1), ('ring', -6), ('pinky', -13)):
        m = Matrix.Rotation(math.radians(deg * k * (1 if s == 'l' else -1)), 3, n)
        c.r[f'{name}_01_{s}'] = act.q(Quaternion(c.r[f'{name}_01_{s}']).to_matrix() @ m)
    return c


def reach(c, s, way, share):
    """Where the wrist is if the arm goes that way from its shoulder and is not quite straight: a share of its length. An arm at the end of its reach is a tube."""
    p = c.pose(); a = np.array(p.joint('upperarm_' + s)); h = c.sk.head
    long = (h['lowerarm_' + s] - h['upperarm_' + s]).length + (h['hand_' + s] - h['lowerarm_' + s]).length
    return a + n1(way) * long * share


def poses(sk):
    stand = Ctl.of(fk.stand_pose(sk))
    base = stand.copy()
    base.foot('l', by=[.03, .09, 0], yaw=12).foot('r', by=[-.01, -.08, 0], yaw=0)
    base.move(y=-.01, z=-.040).bend('pelvis', pitch=5, yaw=8).spine(pitch=3, yaw=-2).bend('neck_01', pitch=-3).bend('head', pitch=-9, yaw=-4)
    base.bend('clavicle_r', roll=8)
    aim = hold(base.copy(), *SET)
    low = base.copy().move(z=-.090, y=.012).bend('pelvis', pitch=6).spine(pitch=5).bend('head', pitch=-9)
    for s in 'lr':
        low.v['knee_' + s] = stand.v['knee_' + s]
    hold(low, [-.200, -.275, 1.520], UP * .70 - FW * .66, UP * .78 + FW * .62)
    tall = stand.copy()
    tall.foot('l', by=[.03, .09, .045], yaw=12, pitch=26, toe=26).foot('r', by=[-.01, -.08, .045], yaw=0, pitch=26, toe=26)
    tall.move(y=-.055, z=.046).bend('pelvis', yaw=6).spine(pitch=-4, roll=3).bend('head', pitch=-12, yaw=-3).bend('clavicle_r', roll=20).bend('clavicle_l', roll=-8)
    free = hold(tall.copy(), [-.185, -.440, 2.010], UP * .93 + FW * .30, FW * .95 - UP * .25, elbow=(-.25, -.6, -1), guide=.55, left=LEFT)
    # The follow-through everybody has seen, a goose neck: the forearm goes on up, the hand falls over from the wrist towards the rim, the back of it to the
    # ceiling, and the fingers hang from it, loose, the first two lower. The elbow stays bent by twenty-five degrees and points out, or the sleeve is a tube.
    end = tall.copy()
    wrist = reach(end, 'r', UP * .86 + FW * .50 - IN * .13, .972)
    end.hand('r', pos=wrist, fingers=n1(FW * .80 - UP * .22 - IN * .42), palm=n1(-UP * .92 - FW * .36 - IN * .06), elbow=(-1, .15, -.45)).fingers('r', .05, -.1)
    spread(bend(end, 'r', index=9, middle=11, ring=2, pinky=-5), 'r', 1.1)
    end.hand('l', pos=AWAY, fingers=n1([.06, -.70, .70]), palm=n1([-.78, -.40, -.25]), elbow=[.9, .25, -1]).fingers('l', .20, .1)
    spread(end, 'l', .7)
    stay = end.copy().move(z=-.030, y=.015)
    for s in 'lr':
        stay.foot(s, by=[0, 0, -.045], yaw=12 if s == 'l' else 0)
    # and nobody drops his arms at once: they come down to where the ball will come back to
    rest = base.copy()
    rest.hand('r', pos=[-.235, -.330, 1.245], fingers=n1([.10, -.85, .42]), palm=n1([.55, .25, .70]), elbow=[-.75, .5, -.9]).fingers('r', .28, .2)
    rest.hand('l', pos=[.235, -.345, 1.225], fingers=n1([-.10, -.86, .40]), palm=n1([-.55, .25, .70]), elbow=[.75, .5, -.9]).fingers('l', .30, .2)
    keys = [(0, aim, 'io'), (9, low, 'io'), (17, free, 'in'), (21, end, 'out'), (32, stay, 'io'), (52, stay, 'io'), (74, rest, 'io')]
    return SimpleNamespace(stand=stand, base=base, aim=aim, low=low, free=free, end=stay, rest=rest, keys=keys)


def clips(rig):
    """hoop_aim breathes with the ball on its fingers, three seconds round; hoop_throw is the rest."""
    sk = fk.Skeleton(rig); sh = poses(sk)
    def breathe(i):
        b = math.sin(2 * math.pi * i / 90)
        c = sh.base.copy().move(z=.005 * b).spine(pitch=-.7 * b)
        return hold(c, np.array(SET[0]) + [0, .003 * b, .008 * b], *SET[1:]).pose()
    act.record(rig, 'hoop_aim', 90, breathe, 3)
    act.record(rig, 'hoop_throw', 74, lambda i: play(sh.keys, i).pose())
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
