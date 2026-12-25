"""Forward and inverse kinematics on the game skeleton, without Blender constraints.

A pose is a set of rotations expressed in world axes ("take the bone from how it is at rest to here").
Children inherit their parent's rotation unless told otherwise, so poses read like stage directions:
pitch the pelvis back, round the spine, put the left hand on the grip."""
from common import *

PALM = .034               # from the bones of the hand to the middle of the grip
DROP = 14                 # degrees the hand bends down from the line of the forearm
LEVER = (-.066, -.014)    # brake lever, from the middle of the grip: forward and down

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def frame(primary, secondary):
    """Orthonormal basis with the first axis on primary and the second as close as possible to secondary."""
    a = primary.normalized()
    b = (secondary - a * secondary.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


class Skeleton:
    def __init__(self, rig):
        self.rig = rig
        self.bones = [b.name for b in rig.data.bones]
        self.parent = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
        self.head = {b.name: b.head_local.copy() for b in rig.data.bones}
        self.tail = {b.name: b.tail_local.copy() for b in rig.data.bones}
        self.rest = {b.name: b.matrix_local.to_3x3() for b in rig.data.bones}
        self.order = []
        todo = [n for n in self.bones if not self.parent[n]]
        while todo:
            n = todo.pop(0)
            self.order.append(n)
            todo += [c for c in self.bones if self.parent[c] == n]


class Pose:
    def __init__(self, sk):
        self.sk = sk
        self.local = {}      # extra rotation in world axes, applied on top of the parent's rotation
        self.absolute = {}   # full rotation, ignoring the parent
        self.offset = Vector((0, 0, 0))   # pelvis translation
        self.root = (Vector((0, 0, 0)), 0.0)

    def copy(self):
        p = Pose(self.sk)
        p.local, p.absolute, p.offset, p.root = dict(self.local), dict(self.absolute), self.offset.copy(), self.root
        return p

    def solve(self):
        g, pos = {}, {}
        for n in self.sk.order:
            par = self.sk.parent[n]
            if par is None:
                g[n], pos[n] = Matrix.Identity(3), self.sk.head[n].copy()
                continue
            pg = g[par]
            pos[n] = pos[par] + pg @ (self.sk.head[n] - self.sk.head[par])
            if n == 'pelvis':
                pos[n] = pos[n] + self.offset
            if n in self.absolute:
                g[n] = self.absolute[n]
            else:
                # The extra rotation is written in the bone's rest axes seen from the world, then carried by the parent.
                g[n] = pg @ self.local.get(n, Matrix.Identity(3))
        return g, pos

    def joint(self, n):
        return self.solve()[1][n]

    def tip(self, n, point):
        """Where a rest-pose point attached to bone n goes."""
        g, pos = self.solve()
        return pos[n] + g[n] @ (point - self.sk.head[n])

    def two_bone(self, upper, lower, end, target, pole, hinge_rest, twist=0.0):
        """Bend upper and lower so that the head of `end` lands on target, joint pointing towards pole."""
        sk = self.sk
        a = self.joint(upper)
        l1 = (sk.head[lower] - sk.head[upper]).length
        l2 = (sk.head[end] - sk.head[lower]).length
        d = target - a
        reach = min(d.length, (l1 + l2) * 0.9985)
        d.normalize()
        self.stretch = (target - a).length - reach
        ca = max(-1, min(1, (l1 * l1 + reach * reach - l2 * l2) / (2 * l1 * reach)))
        p = (pole - d * pole.dot(d)).normalized()
        joint = a + d * (l1 * ca) + p * (l1 * math.sqrt(1 - ca * ca))
        wrist = a + d * reach
        u, v = (joint - a).normalized(), (wrist - joint).normalized()
        hinge = d.cross(p).normalized()
        r1 = (sk.head[lower] - sk.head[upper]).normalized()
        r2 = (sk.head[end] - sk.head[lower]).normalized()
        self.absolute[upper] = frame(u, hinge) @ frame(r1, hinge_rest).transposed()
        self.absolute[lower] = frame(v, hinge) @ frame(r2, hinge_rest).transposed()
        return joint

    def arm(self, s, target, pole):
        sk = self.sk
        a = sk.head['lowerarm_' + s] - sk.head['upperarm_' + s]
        b = sk.head['hand_' + s] - sk.head['lowerarm_' + s]
        straight = (a + b).normalized()
        bend = a - straight * a.dot(straight)
        return self.two_bone('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, target, pole, straight.cross(bend).normalized())

    def leg(self, s, target, pole):
        return self.two_bone('thigh_' + s, 'calf_' + s, 'foot_' + s, target, pole, Vector((-1, 0, 0)))

    def hold_pack(self, matrix):
        """Put the backpack bone exactly where the matrix says, whatever the back is doing."""
        self.pack = matrix.copy()

    def apply(self, key_frame=None):
        rig = self.sk.rig
        g, pos = self.solve()
        mats = {n: Matrix.Translation(pos[n]) @ (g[n] @ self.sk.rest[n]).to_4x4() for n in self.sk.order}
        if getattr(self, 'pack', None) is not None and 'backpack' in mats:
            # The bone stands upright, so its own axes at rest are the ones of the game: Y up, Z forward.
            mats['backpack'] = self.pack @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        for n in self.sk.order:
            pb = rig.pose.bones[n]
            pb.rotation_mode = 'QUATERNION'
            par = self.sk.parent[n]
            rest = pb.bone.matrix_local
            if par:
                basis = (mats[par] @ pb.parent.bone.matrix_local.inverted() @ rest).inverted() @ mats[n]
            else:
                basis = rest.inverted() @ mats[n]
            q = basis.to_quaternion()
            if key_frame is not None and q.dot(pb.rotation_quaternion) < 0:
                q.negate()
            pb.rotation_quaternion = q
            pb.location = basis.to_translation() if n in ('root', 'pelvis', 'backpack') else (0, 0, 0)
            if key_frame is not None:
                pb.keyframe_insert('rotation_quaternion', frame=key_frame)
                if n in ('root', 'pelvis', 'backpack'):
                    pb.keyframe_insert('location', frame=key_frame)
        bpy.context.view_layer.update()


FINGERS = ('index', 'middle', 'ring', 'pinky')


def hand_axes(sk, s):
    """Rest directions of a hand: where the fingers point, and the palm normal (out of the palm)."""
    f = (sk.head['middle_01_' + s] - sk.head['hand_' + s]).normalized()
    across = (sk.head['index_01_' + s] - sk.head['pinky_01_' + s])
    across = (across - f * across.dot(f)).normalized()       # towards the thumb side
    n = f.cross(across) if s == 'l' else across.cross(f)     # out of the palm
    return f, across, n.normalized()


def curl(pose, s, angles, around=None, fingers=FINGERS):
    """Close the fingers: three joint angles, in degrees, for each finger. `around` is a bar in world space."""
    f, across, n = hand_axes(pose.sk, s)
    axis = f.cross(n)
    if around is not None:
        bar = pose.solve()[0]['hand_' + s].transposed() @ around
        axis = (axis * 0.25 + (bar if bar.dot(axis) > 0 else -bar)).normalized()
    for i, name in enumerate(fingers):
        a = angles[name] if isinstance(angles, dict) else angles
        for j, deg in enumerate(a):
            pose.local[f'{name}_0{j + 1}_{s}'] = Matrix.Rotation(math.radians(deg), 3, axis)


def thumb(pose, s, angles, forward=0.0):
    """Bring the thumb under the palm: angles per joint about the finger axis, forward swings the base."""
    f, across, n = hand_axes(pose.sk, s)
    for j, deg in enumerate(angles):
        m = Matrix.Rotation(math.radians(deg), 3, across.cross(n))
        if j == 0:
            m = m @ Matrix.Rotation(math.radians(forward), 3, across.cross(f))
        pose.local[f'thumb_0{j + 1}_{s}'] = m


def set_hand(pose, s, fingers_dir, palm_dir):
    f, across, n = hand_axes(pose.sk, s)
    pose.absolute['hand_' + s] = frame(fingers_dir, palm_dir) @ frame(f, n).transposed()


def wrap(pose, s, name, bar, radius, close=(80, 95, 70), start=(0, 0, 0)):
    """Close one finger until every bone of it touches a bar that runs along X. bar: (y, z) of its middle."""
    names = [f'{name}_0{j}_{s}' for j in (1, 2, 3)]
    sk = pose.sk
    g = pose.solve()[0]['hand_' + s]
    f, across, n = hand_axes(sk, s)
    axis = g.transposed() @ X
    if axis.dot(f.cross(n)) < 0:
        axis = -axis
    def gap(j):
        """How far the middle line of bone j stays from the bar."""
        G, P = pose.solve()
        a = P[names[j]]
        e = P[names[j + 1]] if j < 2 else a + G[names[2]] @ (sk.tail[names[2]] - sk.head[names[2]])
        a, e, c = Vector((a.y, a.z)), Vector((e.y, e.z)), Vector(bar)
        d = e - a
        t = max(0, min(1, (c - a).dot(d) / max(d.length_squared, 1e-9)))
        return (a + d * t - c).length
    for n_, k in zip(names, start):
        pose.local[n_] = Matrix.Rotation(math.radians(k), 3, axis)
    out = []
    for j in range(3):
        best, was = start[j], gap(j)
        for deg in range(int(start[j]), close[j] + 1, 2):
            pose.local[names[j]] = Matrix.Rotation(math.radians(deg), 3, axis)
            d = gap(j)
            if d < radius and d < was - 1e-5:      # touching, and getting closer
                break
            best, was = deg, d
        pose.local[names[j]] = Matrix.Rotation(math.radians(best), 3, axis)
        out.append(best)
    return out


def hold_thumb(pose, s, bar):
    """The thumb goes round the other side: down behind the grip, then forward under it."""
    sg = 1 if s == 'l' else -1
    names = [f'thumb_0{j}_{s}' for j in (1, 2, 3)]
    sk = pose.sk
    y, z = bar
    # Where each bone should point, seen from the side of the scooter; x leans towards the middle of the bars.
    for n, d in zip(names, (Vector((-sg * .50, -.24, -.83)), Vector((-sg * .34, -.30, -.89)), Vector((-sg * .02, -.97, -.20)))):
        rest = ((sk.head[names[names.index(n) + 1]] if n != names[2] else sk.tail[n]) - sk.head[n]).normalized()
        G = pose.solve()[0][sk.parent[n]]
        pose.local[n] = rest.rotation_difference(G.transposed() @ d.normalized()).to_matrix()


_grip = {}


def ride_pose(sk, lean=0.0, breath=0.0, look=0.0, sway=0.0):
    """Relaxed city riding: pelvis rolled back on the seat, soft back, elbows loose, two fingers on each brake."""
    p = Pose(sk)
    hip = (sk.head['thigh_l'] + sk.head['thigh_r']) / 2
    # The seat contact is under the sit bones, about 9 cm below the hip joints on a soft saddle.
    p.offset = Vector((0, SEAT.y - 0.015, SEAT.z + 0.092)) - hip
    p.local['pelvis'] = rot(X, -14)                 # tucked under
    p.local['spine_01'] = rot(X, 13)
    p.local['spine_02'] = rot(X, 12)
    p.local['spine_03'] = rot(X, 11 + breath)
    p.local['neck_01'] = rot(X, -7)
    p.local['head'] = rot(X, -8) @ rot(Z, look)
    for s, sg in (('l', 1), ('r', -1)):
        p.local['clavicle_' + s] = rot(Z, -sg * 10) @ rot(Y, sg * 3)
        fr, ar, nr = hand_axes(sk, s)
        knuckle = (sk.head['middle_01_' + s] - sk.head['hand_' + s]).length
        # On a flat floor scooter the arms hang: elbows low, just behind the shoulders and hardly wider than the grips.
        grip, pole = GRIP[s], Vector((sg * (.24 if s == 'l' else .30), 0.36, -0.88))
        f = Vector((-sg * 0.12, -0.96, -0.10)).normalized()
        for _ in range(4):
            # The hand carries on from the forearm; only the knuckles drop a little over the grip.
            palm = (Vector((0, f.z, -f.y)) if f.y > 0 else Vector((0, -f.z, f.y))).normalized()
            set_hand(p, s, f, palm)
            fd, pn = p.absolute['hand_' + s] @ fr, p.absolute['hand_' + s] @ nr
            wrist = grip - fd * (knuckle * 0.80) - pn * PALM
            p.arm(s, wrist, pole)
            fore = (wrist - p.joint('lowerarm_' + s)).normalized()
            up = math.degrees(math.asin(fore.z)) - DROP
            f = Vector((-sg * 0.10 + fore.x * .45, -math.cos(math.radians(up)), math.sin(math.radians(up)))).normalized()
        if s not in _grip:
            c = (grip.y, grip.z)
            lever = (grip.y + LEVER[0], grip.z + LEVER[1])
            for name in ('middle', 'ring', 'pinky'):
                wrap(p, s, name, c, .0165 + dict(middle=.0095, ring=.0090, pinky=.0080)[name])
            for name, first in (('index', -10), ('middle', -4)):      # reach over the lever first, then curl onto it
                wrap(p, s, name, lever, .0065 + .0085, close=(first, 80, 62), start=(first, 0, 34 if name == 'index' else 0))
            hold_thumb(p, s, c)
            _grip[s] = {k: v for k, v in p.local.items() if k.endswith('_' + s) and k.split('_')[0] in FINGERS + ('thumb',)}
        p.local.update(_grip[s])
        ankle = HEEL[s] + Vector((sg * 0.012, -0.045, 0.122))
        p.leg(s, ankle, Vector((sg * 0.16, -1, 0.35)))
        p.absolute['foot_' + s] = rot(Z, sg * 9)
    return p


def fitting_pose(sk):
    """How the clothes are cut: legs a little open, arms straight and out, everything away from everything."""
    p = Pose(sk)
    for s, sg in (('l', 1), ('r', -1)):
        a = p.joint('upperarm_' + s)
        d = Vector((sg * 0.80, 0.02, -0.60)).normalized()
        l = (sk.head['lowerarm_' + s] - sk.head['upperarm_' + s]).length + (sk.head['hand_' + s] - sk.head['lowerarm_' + s]).length
        p.arm(s, a + d * l * 0.997, Vector((0, 1, -0.3)))
        p.absolute['hand_' + s] = p.absolute['lowerarm_' + s]
        a = p.joint('thigh_' + s)
        d = Vector((sg * 0.20, 0.0, -1)).normalized()
        l = (sk.head['calf_' + s] - sk.head['thigh_' + s]).length + (sk.head['foot_' + s] - sk.head['calf_' + s]).length
        p.leg(s, a + d * l * 0.998, Vector((0, -1, 0)))
        p.absolute['foot_' + s] = Matrix.Identity(3)
    return p


def stand_pose(sk, breath=0.0):
    """Standing at ease, weight even, arms hanging a little forward."""
    p = Pose(sk)
    p.offset = Vector((0, 0.004, -0.004))
    p.local['pelvis'] = rot(X, 2)
    p.local['spine_01'] = rot(X, -1)
    p.local['spine_02'] = rot(X, 1)
    p.local['spine_03'] = rot(X, 4 + breath)
    p.local['neck_01'] = rot(X, -1)
    p.local['head'] = rot(X, -4)
    for s, sg in (('l', 1), ('r', -1)):
        p.local['clavicle_' + s] = rot(Y, sg * 5)
        a = p.joint('upperarm_' + s)
        p.arm(s, a + Vector((sg * 0.045, -0.075, -0.512)), Vector((sg * 0.25, 1, 0)))
        lo = p.absolute['lowerarm_' + s]
        set_hand(p, s, Vector((-sg * 0.02, -0.22, -1)), Vector((-sg, 0.25, 0)))
        curl(p, s, (14, 18, 10))
        p.leg(s, Vector((sg * 0.125, 0.0, 0.101)), Vector((sg * 0.12, -1, 0)))
        p.absolute['foot_' + s] = rot(Z, sg * 6)
    return p


def outfit_pose(sk, which):
    """The pose a set of clothes falls in."""
    if which in ('sit', 'pet'):
        import seat
        return seat.poses(sk)[which]
    return ride_pose(sk) if which == 'ride' else stand_pose(sk)
