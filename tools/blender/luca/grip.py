"""A hand that closes on a handlebar until its own skin touches the rubber. Measured on the bones alone, with a guess of how thick a
finger is, it stayed a centimetre away all around: an eagle's claw over a stick."""
from common import *
import fk

RUBBER, LEVER_R = .0176, .0060
PRESS = .0012                    # skin gives a little
LEVER = (-.0655, -.0185)         # its middle, from the middle of the grip: forward and down


class Flesh:
    """The skin of one hand at rest, and where a pose takes it."""

    def __init__(self, sk, s):
        body = bpy.data.objects['body']
        names = [g.name for g in body.vertex_groups]
        mine = lambda n: n.endswith('_' + s) and n.split('_')[0] in fk.FINGERS + ('thumb', 'hand')
        co, idx, wei, own = coords(body), [], [], []
        self.sk, self.bones = sk, sk.bones
        num, rows = {n: i for i, n in enumerate(sk.bones)}, []
        for v in body.data.vertices:
            g = [(names[e.group], e.weight) for e in v.groups if e.weight > .01 and names[e.group] in num]
            if not g:
                continue
            top = max(g, key=lambda e: e[1])[0]
            if not mine(top):
                continue
            g = sorted(g, key=lambda e: -e[1])[:4] + [(top, 0.)] * 4
            rows.append(v.index); own.append(top)
            idx.append([num[n] for n, _ in g[:4]]); w = np.array([k for _, k in g[:4]]); wei.append(w / w.sum())
        self.co, self.idx, self.w, self.own = co[rows], np.array(idx), np.array(wei), np.array(own)
        self.head = np.array([sk.head[n] for n in sk.bones])
        self.of = {n: np.nonzero(self.own == n)[0] for n in set(own)}

    def at(self, pose, names):
        g, pos = pose.solve()
        G, P = np.array([np.array(g[n]) for n in self.bones]), np.array([pos[n] for n in self.bones])
        i = np.concatenate([self.of[n] for n in names if n in self.of])
        b = self.idx[i]
        d = self.co[i][:, None, :] - self.head[b]
        return ((np.einsum('nkij,nkj->nki', G[b], d) + P[b]) * self.w[i][..., None]).sum(1)

    def gap(self, pose, names, bar, r):
        """From the skin of these bones to a bar along X; under zero it is inside."""
        p = self.at(pose, names)
        return float(np.hypot(p[:, 1] - bar[0], p[:, 2] - bar[1]).min()) - r


def close(pose, flesh, s, name, bar, r, most=(88, 100, 70), together=0.):
    """One finger, from the knuckle out: every joint bends until its own bone lies on the bar."""
    names = [f'{name}_0{j}_{s}' for j in (1, 2, 3)]
    f, _, n = fk.hand_axes(pose.sk, s)
    axis = pose.solve()[0]['hand_' + s].transposed() @ fk.X
    if axis.dot(f.cross(n)) < 0:
        axis = -axis
    side = Matrix.Rotation(math.radians(together * (1 if s == 'l' else -1)), 3, n)
    turn = lambda j, deg: pose.local.__setitem__(names[j], Matrix.Rotation(math.radians(deg), 3, axis) @ (side if j == 0 else Matrix.Identity(3)))
    for j in range(3):
        turn(j, 0)
    out = []
    for j in range(3):
        deg, was = 0, flesh.gap(pose, [names[j]], bar, r)
        while deg < most[j]:
            turn(j, deg + 1.5)
            g = flesh.gap(pose, [names[j]], bar, r)
            if g < -PRESS * (1 + j) and g < was:
                break
            deg, was = deg + 1.5, g
        turn(j, deg)
        out.append((round(deg), round(flesh.gap(pose, [names[j]], bar, r) * 1000, 1)))
    return out


def drape(pose, flesh, s, name, bar, r, shape):
    """A finger that keeps its bend and comes down on a bar as a whole: two of them wait on the brake like that."""
    names = [f'{name}_0{j}_{s}' for j in (1, 2, 3)]
    f, _, n = fk.hand_axes(pose.sk, s)
    axis = pose.solve()[0]['hand_' + s].transposed() @ fk.X
    if axis.dot(f.cross(n)) < 0:
        axis = -axis
    for j in (1, 2):
        pose.local[names[j]] = Matrix.Rotation(math.radians(shape[j - 1]), 3, axis)
    for deg in np.arange(-25, 70, 1.):
        pose.local[names[0]] = Matrix.Rotation(math.radians(deg), 3, axis)
        g = flesh.gap(pose, names[1:], bar, r)
        if g < -PRESS:
            break
    return deg, round(g * 1000, 1)


def thumb(pose, flesh, s, bar, r):
    """Behind the rubber and then under it, pointing ahead, with the last bone lying on it. Found by trying."""
    sg = 1 if s == 'l' else -1
    names = [f'thumb_0{j}_{s}' for j in (1, 2, 3)]
    sk, rng = pose.sk, np.random.default_rng(3)
    long = [((sk.head[names[j + 1]] if j < 2 else sk.tail[names[2]]) - sk.head[names[j]]).normalized() for j in range(3)]

    def put(a):
        for j in range(3):
            t, lean = a[j * 2], a[j * 2 + 1]                     # around X: 0 ahead, 90 down. lean: towards the middle of the bars
            d = Vector((-sg * math.sin(lean), -math.cos(t) * math.cos(lean), -math.sin(t) * math.cos(lean)))
            G = pose.solve()[0][sk.parent[names[j]]]
            pose.local[names[j]] = long[j].rotation_difference(G.transposed() @ d).to_matrix()

    natural = np.radians([72, 38, 58, 24, 8, 6])

    def cost(a):
        put(a)
        g1, g2, g3 = (flesh.gap(pose, [n], bar, r) for n in names)
        c = 4e4 * (g3 + PRESS) ** 2 + 2e4 * (g2 + PRESS * .5) ** 2 + 4e5 * min(0, g1 + PRESS) ** 2 + 4e5 * (min(0, g2 + 2 * PRESS) ** 2 + min(0, g3 + 2 * PRESS) ** 2)
        k = [pose.local[n].to_quaternion().angle for n in names]
        return c + .10 * float(((a - natural) ** 2).sum()) + .3 * max(0, k[1] - 1.0) ** 2 + .3 * max(0, k[2] - 1.2) ** 2, (g1, g2, g3)

    best = natural.copy(); score = cost(best)[0]; step = .30
    for i in range(420):
        a = best + rng.normal(0, step, 6) * (rng.random(6) < .5)
        c = cost(a)[0]
        if c < score:
            best, score = a, c
        step = max(.02, step * .993)
    put(best)
    return [round(math.degrees(v)) for v in best], [round(g * 1000, 1) for g in cost(best)[1]]


def grasp(pose, s, grip):
    """The whole hand on a grip whose middle is `grip`: two fingers on the lever, two around the rubber, the thumb under it."""
    fl = Flesh(pose.sk, s)
    bar, lever = (grip.y, grip.z), (grip.y + LEVER[0], grip.z + LEVER[1])
    print('PALM', s, round(fl.gap(pose, ['hand_' + s], bar, RUBBER) * 1000, 1), 'mm')
    for n, k in (('ring', 5), ('pinky', 12)):
        print('GRIP', s, n, close(pose, fl, s, n, bar, RUBBER, together=k))
    for n, shape in (('index', (34, 30)), ('middle', (46, 34))):
        print('LEVER', s, n, drape(pose, fl, s, n, lever, LEVER_R, shape))
    print('THUMB', s, thumb(pose, fl, s, bar, RUBBER))
