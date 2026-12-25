"""All of Luca's moves. In the saddle and on the wall they are written by hand; walk, jog come from the
Universal Animation Library by Quaternius (CC0), carried over to this body.  --only a,b"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, act, pack
from act import Ctl, play, record, mound, rot, X, Y, Z, FPS
open_blend(opt('from', '08_luca'))
S = bpy.context.scene
S.render.fps = FPS
rig = obj('rig')
sk = fk.Skeleton(rig)
only = (opt('only') or '').split(',') if opt('only') else None
want = lambda n: only is None or n in only
for a in list(bpy.data.actions):                         # a move made again takes the place of the old one
    if only and a.name in only:
        bpy.data.actions.remove(a)
W = 2 * math.pi
stand, ride = Ctl.of(fk.stand_pose(sk)), Ctl.of(fk.ride_pose(sk))
hip = np.array((sk.head['thigh_l'] + sk.head['thigh_r']) / 2)

# ---------------------------------------------------------------- in the saddle
if want('ride'):
    N = 180
    def f(i):
        t = i / N
        b = math.sin(W * 2 * t)                          # two breaths
        c = ride.copy()
        s = math.sin(W * t) * .6 + math.sin(W * 3 * t + 1) * .3
        c.move(x=.0035 * s, z=.0012 * b)
        c.bend('spine_03', pitch=-.9 * b, roll=.7 * s).bend('spine_01', roll=-.8 * s)
        c.bend('clavicle_l', roll=-.9 * b).bend('clavicle_r', roll=.9 * b)
        c.bend('head', pitch=.9 * b + 1.2 * math.sin(W * t + .8), yaw=2.6 * math.sin(W * t) + 1.1 * math.sin(W * 2 * t + 2), roll=-.7 * s)
        for sd, sg in (('l', 1), ('r', -1)):
            c.v['elbow_' + sd] = c.v['elbow_' + sd] + [0, .03 * math.sin(W * 2 * t + sg), .04 * math.sin(W * t + sg * 1.3)]
        c.bend('index_01_r', pitch=0)
        return c.pose()
    record(rig, 'ride', N, f, 3)

# ---------------------------------------------------------------- standing
if want('idle'):
    # The weight is on the right leg: that hip goes out and up, the shoulders lean back over it, the left knee gives and its heel is light.
    # The right hand holds the strap of the backpack where it leaves the shoulder, the other one hangs a little ahead.
    N = 210
    ease_ = stand.copy()
    ease_.foot('l', by=[.030, -.075, .012], yaw=17, pitch=7, toe=7, knee=[.30, -1, 0]).foot('r', by=[.012, .02, 0], yaw=-7)
    ease_.move(x=-.044, y=.006, z=-.014).bend('pelvis', roll=5.5, yaw=5, pitch=2)
    ease_.spine(roll=-9, yaw=-3, pitch=3).bend('clavicle_r', roll=-4).bend('clavicle_l', roll=2).bend('neck_01', roll=2, pitch=2).bend('head', roll=2.5, pitch=3)
    ease_.hand('l', by=[-.006, -.030, .006], fingers=[-.10, -.34, -1], palm=[-1, .42, .0], elbow=[.42, 1, 0]).fingers('l', .26, .35)
    for n, k in (('index', -5), ('ring', 5), ('pinky', 10)):   # no two fingers hang alike
        ease_.bend(f'{n}_01_l', pitch=-k * .8)
    def strap(c):
        """The middle of the right strap on the chest, wherever the back has taken it."""
        g, pos = c.pose().solve()
        return pos['spine_03'] + g['spine_03'] @ (Vector((-.128, -.150, 1.405)) - STRAP)
    g0, p0 = stand.pose().solve()
    STRAP = p0['spine_03'].copy()
    def f(i):
        t = i / N
        b, w = math.sin(W * 3 * t), math.sin(W * t)
        c = ease_.copy()
        c.move(x=.006 * w, z=.0015 * b)
        c.bend('pelvis', roll=.8 * w, yaw=.8 * w).spine(roll=-1.0 * w, pitch=-.9 * b)
        c.bend('head', yaw=5 * math.sin(W * t + .9) + 2 * math.sin(W * 2 * t), pitch=1.4 * math.sin(W * t * 2 + 1))
        for sd, sg in (('l', 1), ('r', -1)):
            c.bend('clavicle_' + sd, roll=-sg * .8 * b)
        c.hand('l', by=[.006 * w, .006 * math.sin(W * t + 1), .003 * b])
        at = strap(c)
        c.hand('r', pos=[at.x - .062, at.y - .030, at.z - .058], fingers=[.72, -.22, .66], palm=[.35, .93, -.10], elbow=[-.62, .30, -1]).fingers('r', .62, .35)
        return c.pose()
    record(rig, 'idle', N, f, 3)

# ---------------------------------------------------------------- getting on and off. Origin: the scooter's.
START = np.array([.56, .10, 0])                          # standing on the left side, by the saddle
def beside():
    c = stand.copy()
    c.v['pelvis'] = c.v['pelvis'] + START
    for s in 'lr':
        c.v['hand_' + s] += START
        c.v['foot_' + s] += START
    return c
if want('mount') or want('dismount'):
    a = beside()
    b = beside().move(x=-.05, y=-.03, z=-.02).spine(pitch=16, yaw=-8).bend('head', pitch=6)
    for s in 'lr':
        b.v['hand_' + s], b.r['hand_' + s], b.v['elbow_' + s] = ride.v['hand_' + s].copy(), ride.r['hand_' + s].copy(), ride.v['elbow_' + s].copy()
    b.v['hand_r'] = a.v['hand_r'] * .45 + ride.v['hand_r'] * .55 + [0, 0, .06]
    for n in act.FING:
        if n.endswith('_l'):
            b.r[n] = ride.r[n]
    c = b.copy().move(x=-.12, y=.0, z=-.01).spine(roll=4)
    c.foot('r', pos=[.16, -.10, .52], yaw=-4, pitch=16, toe=0, knee=[-.25, -1, .5])
    c.v['hand_r'], c.r['hand_r'], c.v['elbow_r'] = ride.v['hand_r'].copy(), ride.r['hand_r'].copy(), ride.v['elbow_r'].copy()
    for n in act.FING:
        c.r[n] = ride.r[n]
    d = c.copy()
    d.v['foot_r'], d.r['foot_r'], d.v['knee_r'] = ride.v['foot_r'].copy(), ride.r['foot_r'].copy(), ride.v['knee_r'].copy()
    d.v['pelvis'] = ride.v['pelvis'] * .62 + b.v['pelvis'] * .38 + [0, -.03, .07]
    e = ride.copy().move(z=.004)
    e.v['foot_l'] = b.v['foot_l'] * .75 + ride.v['foot_l'] * .25
    e.r['foot_l'] = act.q(rot(Z, 14) @ rot(X, 20))
    e.v['foot_l'][2] = .16
    e.bend('pelvis', roll=3)
    g = ride.copy()
    g.v['foot_l'] = ride.v['foot_l'] * .8 + b.v['foot_l'] * .2 + [0, 0, .09]
    g.r['foot_l'] = act.q(rot(Z, 10) @ rot(X, 8))
    keys = [(0, a, 'io'), (13, b, 'io'), (25, c, 'io'), (36, d, 'io'), (47, e, 'io'), (55, g, 'in'), (62, ride, 'out')]
    if want('mount'):
        record(rig, 'mount', 66, lambda i: play(keys, i).pose())
    if want('dismount'):
        T = 60
        back = [(int(round((62 - k) * T / 62)), c_, 'io') for k, c_, _ in keys[::-1]]
        record(rig, 'dismount', T + 4, lambda i: play(back, i).pose())

# ---------------------------------------------------------------- on the wall. Its top is 0.48 m up, its front edge 12 cm ahead of the hips.
WALL = .48
def wall():
    c = stand.copy()
    c.v['pelvis'] = np.array([0, .0, WALL + .096]) - hip
    c.r['pelvis'] = act.q(rot(X, -12))
    for n, p in (('spine_01', 12), ('spine_02', 11), ('spine_03', 9)):
        c.r[n] = act.q(rot(X, p))
    c.r['neck_01'], c.r['head'] = act.q(rot(X, -5)), act.q(rot(X, -8))
    for s, sg in (('l', 1), ('r', -1)):
        c.foot(s, pos=[sg * .150, -.455 + (.05 if s == 'l' else 0), .101], yaw=sg * 9, knee=[sg * .22, -1, .5])
        # forearms on the thighs, hands loose between the knees
        c.hand(s, pos=[sg * .085, -.400, WALL + .135], fingers=[-sg * .45, -.62, -.62], palm=[-sg * .55, .10, -.60], elbow=[sg * .9, .35, -.25])
        c.fingers(s, .22, .35)
    return c
if want('sit_wall') or want('pet'):
    w0 = wall()
    def sit(i, N):
        t = i / N
        b, s = math.sin(W * 3 * t), math.sin(W * t)
        c = w0.copy()
        c.spine(pitch=-1.0 * b, yaw=1.6 * s, roll=.8 * s)
        c.bend('head', yaw=9 * math.sin(W * t + .5), pitch=2.5 * math.sin(W * 2 * t) - 2)
        for sd, sg in (('l', 1), ('r', -1)):
            c.hand(sd, by=[.004 * s, .002 * b, .0015 * b])
        c.foot('r', by=[0, 0, 0], yaw=-9, pitch=max(0, math.sin(W * 4 * t)) * 5 * mound(t, .45, .85))
        return c
    if want('sit_wall'):
        record(rig, 'sit_wall', 240, lambda i: sit(i, 240).pose(), 3)
    if want('pet'):
        # The cat sits on his right, 36 cm away, looking the same way: head about 30 cm above the wall.
        N = 120
        def f(i):
            t = i / N
            c = sit(i, N)
            c.spine(yaw=-14, roll=-9, pitch=2).bend('head', yaw=-30, pitch=16)
            k = (t * 2) % 1                              # two strokes: head to lower back, then lift and return
            if k < .66:
                u = act.ease(k / .66)
                y, z, lift = -.10 + .27 * u, WALL + .305 - .115 * u ** 1.3, 0
            else:
                u = act.ease((k - .66) / .34)
                y, z, lift = .17 - .27 * u, WALL + .19 + .115 * u, .06 * math.sin(math.pi * u)
            sl = -.35 - .25 * math.sin(math.pi * min(k / .66, 1))
            c.hand('r', pos=[-.335, y + .085, z + .052 + lift], fingers=[-.12, -.9, sl + .15], palm=[0, sl * .5, -1], elbow=[-.42, .75, -.62])
            c.fingers('r', .16 + .05 * math.sin(W * k), .15)
            return c.pose()
        record(rig, 'pet', N, f, 2)

# ---------------------------------------------------------------- basketball. The ball is 24 cm wide; it leaves the hands at frame 17 of the throw.
if want('hoop_aim') or want('hoop_throw'):
    def ball(c, x, y, z, tilt=0., open_=0.):
        """Two hands on a ball: right hand under and behind, left hand on its side."""
        p = np.array([x, y, z])
        a = math.radians(tilt)
        up, fw = np.array([0, -math.sin(a), math.cos(a)]), np.array([0, -math.cos(a), -math.sin(a)])
        c.hand('r', pos=p - np.array([.035, 0, 0]) - fw * .115 - up * .115, fingers=up * .80 + fw * .10 + [0, .28, 0], palm=fw * .8 + up * .55, elbow=[-.35, -.35, -1])
        c.hand('l', pos=p + np.array([.128 + open_, 0, 0]) - up * .085 - fw * .04, fingers=up * .95 + fw * .15, palm=[-1, 0, 0], elbow=[.7, -.2, -1])
        c.fingers('r', .10, .0).fingers('l', .06, .0)
        return c
    base = stand.copy()
    base.foot('l', by=[.03, .07, 0], yaw=8).foot('r', by=[-.02, -.07, 0], yaw=-4)
    base.move(y=0, z=-.045).bend('pelvis', pitch=5).spine(pitch=4).bend('head', pitch=-12)
    aim = ball(base.copy(), -.055, -.36, 1.50, -8)
    if want('hoop_aim'):
        N = 90
        def f(i):
            t = i / N
            b = math.sin(W * t)
            c = base.copy().move(z=.006 * b).spine(pitch=-.8 * b)
            return ball(c, -.055, -.36 + .004 * b, 1.50 + .010 * b, -8 + 2 * b).pose()
        record(rig, 'hoop_aim', N, f, 3)
    if want('hoop_throw'):
        dip = base.copy().move(z=-.085, y=.02).bend('pelvis', pitch=10).spine(pitch=8).bend('head', pitch=-12)
        for s in 'lr':
            dip.v['knee_' + s] = stand.v['knee_' + s]
        ball(dip, -.055, -.32, 1.33, 4)
        up = stand.copy()
        up.foot('l', by=[.03, .07, .045], yaw=8, pitch=26, toe=26).foot('r', by=[-.02, -.07, .045], yaw=-4, pitch=26, toe=26)
        up.move(y=-.05, z=.048).spine(pitch=-5).bend('head', pitch=-16)
        rel = ball(up.copy(), -.075, -.40, 1.93, -22)
        end = up.copy()
        end.hand('r', pos=[-.15, -.44, 1.93], fingers=[0, -.75, -.72], palm=[0, .72, -.75], elbow=[-.5, -.3, -1]).fingers('r', .30, .3)
        end.hand('l', pos=[.15, -.33, 1.80], fingers=[-.05, -.25, 1], palm=[-1, 0, 0], elbow=[.7, 0, -1]).fingers('l', .10, .1)
        rest = stand.copy().bend('head', pitch=-10)
        rest.foot('l', by=[.03, .07, 0], yaw=8).foot('r', by=[-.02, -.07, 0], yaw=-4)
        keys = [(0, aim, 'io'), (9, dip, 'io'), (17, rel, 'in'), (21, end, 'out'), (34, end.copy().move(z=-.03, y=.02), 'io'), (56, rest, 'io')]
        record(rig, 'hoop_throw', 60, lambda i: play(keys, i).pose())

# ---------------------------------------------------------------- one hand on a table 74 cm high, 45 cm ahead
if want('reach'):
    a = stand.copy()
    b = stand.copy().move(y=-.03, z=-.012).bend('pelvis', pitch=10).spine(pitch=15, yaw=9, roll=-2).bend('head', pitch=8)
    b.hand('r', pos=[-.12, -.50, .80], fingers=[.12, -1, -.10], palm=[0, -.08, -1], elbow=[-.6, .7, .1]).fingers('r', .10, .2)
    b.hand('l', by=[.02, .05, .02]).foot('r', by=[0, -.06, 0], yaw=-6)
    mid = act.lerp(a, b, .55)
    mid.v['hand_r'] = np.array([-.20, -.33, .93])
    down = b.copy().hand('r', by=[0, 0, -.024])
    keys = [(0, a, 'io'), (12, mid, 'in'), (24, b, 'out'), (29, down, 'io'), (44, down, 'io'), (54, mid, 'in'), (68, a, 'out')]
    record(rig, 'reach', 72, lambda i: play(keys, i).pose())

# ---------------------------------------------------------------- walk and jog
if want('walk') or want('jog'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=UAL)
    new = [o for o in bpy.data.objects if o not in before]
    src = [o for o in new if o.type == 'ARMATURE'][0]
    NAME = {'pelvis': 'DEF-hips', 'spine_01': 'DEF-spine.001', 'spine_02': 'DEF-spine.002', 'spine_03': 'DEF-spine.003', 'neck_01': 'DEF-neck', 'head': 'DEF-head'}
    for s, u in (('l', 'L'), ('r', 'R')):
        NAME.update({f'clavicle_{s}': f'DEF-shoulder.{u}', f'upperarm_{s}': f'DEF-upper_arm.{u}', f'lowerarm_{s}': f'DEF-forearm.{u}', f'hand_{s}': f'DEF-hand.{u}',
                     f'thigh_{s}': f'DEF-thigh.{u}', f'calf_{s}': f'DEF-shin.{u}', f'foot_{s}': f'DEF-foot.{u}', f'ball_{s}': f'DEF-toe.{u}'})
    A = src.matrix_world.to_3x3().normalized()
    rest = {n: A @ src.data.bones[b].matrix_local.to_3x3() for n, b in NAME.items()}
    d_src = {n: (A @ (src.data.bones[b].tail_local - src.data.bones[b].head_local)).normalized() for n, b in NAME.items()}
    chain = {'upperarm': 'lowerarm', 'lowerarm': 'hand', 'thigh': 'calf', 'calf': 'foot'}
    Q = {}
    for n in NAME:
        k, _, s = n.rpartition('_')
        if k in chain:                                    # line up the two skeletons at rest, limb by limb
            mine = (sk.head[f'{chain[k]}_{s}'] - sk.head[n]).normalized()
            hs = src.data.bones
            theirs = (A @ (hs[NAME[f'{chain[k]}_{s}']].head_local - hs[NAME[n]].head_local)).normalized()
            Q[n] = mine.rotation_difference(theirs).to_matrix()
        elif k == 'hand':
            f, a_, nn = fk.hand_axes(sk, s)
            u = 'L' if s == 'l' else 'R'
            hs = src.data.bones
            tf = (A @ (hs[f'DEF-f_middle.01.{u}'].head_local - hs[f'DEF-hand.{u}'].head_local)).normalized()
            ta = (A @ (hs[f'DEF-f_index.01.{u}'].head_local - hs[f'DEF-f_pinky.01.{u}'].head_local)).normalized()
            Q[n] = fk.frame(tf, ta) @ fk.frame(f, a_).transposed()
        else:
            Q[n] = Matrix.Identity(3)
    def leg_len(get):
        return (get('thigh_l') - get('calf_l')).length + (get('calf_l') - get('foot_l')).length
    scale = leg_len(lambda n: sk.head[n]) / leg_len(lambda n: src.matrix_world @ src.data.bones[NAME[n]].head_local)
    hips0 = src.matrix_world @ src.data.bones['DEF-hips'].head_local
    print('SCALE', round(scale, 3))
    easy = stand.pose().solve()[0]
    for mine, theirs in (('walk', 'Walk_Loop'), ('jog', 'Jog_Fwd_Loop')):
        if not want(mine):
            continue
        ac = next(a for a in bpy.data.actions if a.name.split('.')[0] == theirs or a.name.startswith(theirs))
        src.animation_data.action = ac
        f0, f1 = ac.frame_range
        n = int(round((f1 - f0)))
        poses = []
        for i in range(n + 1):
            S.frame_set(int(f0) + i)
            bpy.context.view_layer.update()
            p = fk.Pose(sk)
            for b, u in NAME.items():
                R = (A @ src.pose.bones[u].matrix.to_3x3()) @ rest[b].transposed()
                R = R @ Q[b]
                # The library runs like an athlete and walks with the chin out: bring both back to somebody in no hurry.
                k = b.rsplit('_', 1)[0]
                calm = (dict(spine=.45, neck=.5, thigh=.10, upperarm=.15) if mine == 'walk' else dict(spine=.55, neck=.5, thigh=.26, calf=.14, upperarm=.30, lowerarm=.12)).get(k, .5 if b in ('head', 'pelvis') else 0)
                p.absolute[b] = R.to_quaternion().slerp(easy[b].to_quaternion(), calm).to_matrix() if calm else R
            h = src.matrix_world @ src.pose.bones['DEF-hips'].head
            p.offset = Vector(((h - hips0).x * scale, (h - hips0).y * scale, (h - hips0).z * scale))
            for s in 'lr':
                c = Ctl.of(stand.pose()); c.fingers(s, .30 if mine == 'walk' else .62, .4)
                for x in act.FING:
                    if x.endswith('_' + s):
                        p.local[x] = Quaternion(c.r[x]).to_matrix()
            poses.append(p)
        # Shoes on the ground. Some foot carries him most of the time, so the usual lowest point is the floor;
        # whatever would still sink below it (a heel landing, a toe leaving) is lifted by bending that leg.
        def lowest(p, s):
            x = sk.head['foot_' + s].x
            return min([p.tip('foot_' + s, Vector((x, y, 0))).z for y in (.055, -.10)] + [p.tip('ball_' + s, Vector((x, -.20, .01))).z])
        lows = sorted(min(lowest(p, 'l'), lowest(p, 'r')) for p in poses[:-1])
        low = lows[int(len(lows) * (.5 if mine == 'walk' else .3))]
        lifted = 0
        for p in poses:
            p.offset.z -= low
            for s in 'lr':
                d = lowest(p, s)
                if d < 0:
                    c = Ctl.of(p)
                    keep = p.absolute['foot_' + s]
                    p.leg(s, Vector(c.v['foot_' + s]) + Vector((0, 0, -d)), Vector(c.v['knee_' + s]))
                    p.absolute['foot_' + s] = keep
                    lifted = max(lifted, -d)
            p.hold_pack(act.hang(p))
        # Metres covered by one cycle: how fast the sole on the ground slides back under him.
        go = []
        for i in range(n):
            for s in 'lr':
                a, b = (poses[k].tip('foot_' + s, Vector((sk.head['foot_' + s].x, -.02, 0))) for k in (i, i + 1))
                if max(a.z, b.z) < (.012 if mine == "walk" else .035):
                    go.append(b.y - a.y)
        print('STRIDE', mine, 'metres per cycle', round(float(np.median(go)) * n, 3), len(go)) if go else print('STRIDE none')
        print('GROUND', mine, round(low, 4), 'lifted', round(lifted, 3), 'frames', n)
        record(rig, mine, n, lambda i: poses[i])
    for o in new:
        bpy.data.objects.remove(o)
    keep = {'ride', 'idle', 'mount', 'dismount', 'sit_wall', 'pet', 'hoop_aim', 'hoop_throw', 'reach', 'walk', 'jog'}
    for a in list(bpy.data.actions):
        if a.name not in keep:
            bpy.data.actions.remove(a)
save_blend('09_luca')
