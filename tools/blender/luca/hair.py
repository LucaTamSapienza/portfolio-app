"""Short dark hair, longer on top, clipped at the nape: a cap of overlapping strand cards on the scalp."""
from common import *
from mathutils.bvhtree import BVHTree

CROWN = np.array([.012, .012, 1.800])


def hairline(p):
    """True where hair grows (rest pose, metres). Front line, temples, round the ears, nape."""
    x, y, z = abs(p[0]), p[1], p[2]
    front = np.interp(y, [-.165, -.150, -.120, -.085, -.070, -.040, -.025, .0, .03], [1.772, 1.768, 1.752, 1.735, 1.690, 1.716, 1.690, 1.640, 1.622])
    if y < -.12:
        front += .10 * max(0, x - .045) ** 1.0 * .0
    return z > front


def scalp(p):
    """0..1: how much hair colour shows through on the skin, fading out at the clipped edge."""
    k = 0.
    for dz in np.linspace(-.012, .012, 9):
        k += hairline((p[0], p[1], p[2] + dz)) / 9.
    return k * (p[2] > 1.60) * (p[1] > -.16)


def flow(p):
    """Which way a strand lies: away from the crown, swept forward and a little to the side on top."""
    d = p - CROWN
    out = np.array([d[0], d[1], -.4 * np.hypot(d[0], d[1])])
    if p[2] > 1.755 and p[1] < 0.0:
        out = np.array([.35 + d[0] * 2, -1.0, .15])
    elif p[2] < 1.76:
        out = np.array([d[0] * 1.0, .035 + d[1] * .25, -.10])
    return out / np.linalg.norm(out)


def length(p):
    k = np.clip((p[2] - 1.70) / .07, 0, 1)
    top = .034 if p[1] < .0 else .026
    s = .010 + (top - .010) * k
    if p[1] < -.120 and p[2] > 1.755:
        s = .036
    return s


def build(body, seed=5, spacing=.0062, nape=False, eyes=None):
    me = body.data
    pts = coords(body)
    faces = [tuple(p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons([tuple(p) for p in pts], faces)
    r = np.random.default_rng(seed)
    roots = []
    ears = body.vertex_groups['ears'].index
    ear = np.array([any(g.group == ears and g.weight > .3 for g in v.groups) for v in me.vertices])
    for q in me.polygons:
        ids = list(q.vertices)
        c = pts[ids].mean(0)
        if nape and (c[2] > 1.655 or c[1] < -.05):
            continue
        if c[2] < 1.61 or ear[ids].any() or not hairline(c):
            continue
        tri = [(0, 1, 2), (0, 2, 3)][: len(ids) - 2]
        for t in tri:
            a, b, d = pts[ids[t[0]]], pts[ids[t[1]]], pts[ids[t[2]]]
            n = np.linalg.norm(np.cross(b - a, d - a)) / 2 / (spacing * np.interp(c[2], [1.66, 1.72], [.72, 1.0])) ** 2
            for _ in range(int(n) + (r.random() < n % 1)):
                u, v = r.random(2)
                if u + v > 1:
                    u, v = 1 - u, 1 - v
                roots.append(a + (b - a) * u + (d - a) * v)
    brows = 0
    if eyes is not None:                                # eyebrows: small strands leaning outwards along the arch
        for s, sg in (('l', 1), ('r', -1)):
            e = eyes[s]
            for _ in range(46):
                t = r.random()
                x = sg * (.0135 + .040 * t)
                z = e[2] + .0185 + .0060 * math.sin(math.pi * min(1, t * 1.15) * .72) - .004 * t ** 3 + r.normal(0, .0016) * (1 - .5 * t)
                h = tree.ray_cast(Vector((x, -.4, z)), Vector((0, 1, 0)))
                if h[0]:
                    roots.append(np.array(h[0]))
                    brows += 1
    is_brow = lambda p: eyes is not None and p[1] < -.10 and p[2] < 1.755
    # Short hair first, so that the long top lies over it.
    roots.sort(key=lambda p: length(p))
    V, F, UV, S = [], [], [], []
    seg = 3
    for p in roots:
        co, no, _, _ = tree.find_nearest(Vector(p))
        n = np.array(no)
        f = flow(p) + r.normal(0, .16, 3)
        L = length(p) * r.uniform(.8, 1.25)
        w = .0085 * r.uniform(.8, 1.3) * (1 if L > .02 else .8)
        if is_brow(p):
            f, L, w = np.array([np.sign(p[0]) * 1.0, .2, .30 - 6 * max(0, abs(p[0]) - .03)]) + r.normal(0, .12, 3), .0085, .0042
        short = L < .017
        lift = .0012 if short else r.uniform(.003, .0075)
        row = r.integers(0, 4)                          # which strip of the strand texture
        cur = p + n * .0006
        first = len(V)
        for i in range(seg + 1):
            t = i / seg
            co, no, _, _ = tree.find_nearest(Vector(cur))
            nn = np.array(no)
            h = (cur - np.array(co)) @ nn
            want = lift * np.sin(np.pi * min(t * .8 + .12, 1)) + .0016
            cur = cur + nn * (want - h)
            d = f - nn * (f @ nn)
            d /= np.linalg.norm(d)
            side = np.cross(d, nn)
            tw = side * math.cos(.35) + nn * math.sin(.35) * (1 if row % 2 else -1)
            k = w * (1 - .55 * t ** 2)
            V += [cur - tw * k / 2, cur + tw * k / 2]
            S += [length(p)] * 2
            cur = cur + d * L / seg
        for i in range(seg):
            a = first + i * 2
            F.append((a, a + 1, a + 3, a + 2))
            x0, x1 = row / 4 + .01, row / 4 + .24
            y0, y1 = 1 - i / seg, 1 - (i + 1) / seg
            UV += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    o = new_mesh('hair_nape' if nape else 'hair', V, F)
    u = o.data.uv_layers.new(name='UVMap')
    u.data.foreach_set('uv', np.array(UV, np.float32).ravel())
    # Normals taken from the head, not from the cards: soft light, no paper look.
    nn = []
    for v in V:
        co, no, _, _ = tree.find_nearest(Vector(v))
        n = np.array(no) + r.normal(0, .10, 3)
        nn.append(n / np.linalg.norm(n))
    shade_smooth(o)
    o.data.normals_split_custom_set_from_vertices([tuple(n) for n in nn])
    print('HAIR', len(roots), 'cards', len(F) * 2, 'triangles')
    return o
