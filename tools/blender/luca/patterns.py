"""Garments as woven grids: columns run around the body, rows along it, exactly like cut cloth.

Working with grids instead of a remeshed body offset keeps seams, hems, cuffs and UVs where a tailor
would put them, and lets us thin the mesh later by dropping whole rows and columns."""
from common import *
from mathutils.bvhtree import BVHTree


def smooth_periodic(h, keep):
    f = np.fft.rfft(h)
    f[keep:] = 0
    return np.fft.irfft(f, len(h))


def hull_ring(pts, center, u, v, ease, n=180, keep=9):
    """Drape a ring over a slice of points: support function, softened, then pushed out by the ease.
    Returns a function angle -> 3D point; angle 0 is along u, growing towards v."""
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v
    h = ((pts - center) @ d.T).max(0)
    h = np.maximum(smooth_periodic(h, keep), h * 0.98)
    h = smooth_periodic(h, keep + 6) + ease
    dh = (np.roll(h, -1) - np.roll(h, 1)) / (2 * ang[1])
    t = -np.sin(ang)[:, None] * u + np.cos(ang)[:, None] * v
    p = center + h[:, None] * d + dh[:, None] * t
    return p


def resample_closed(p, start_dir, count, center):
    """Points evenly spaced along a closed curve, the first one in direction start_dir."""
    k = np.argmax((p - center) @ start_dir)
    p = np.roll(p, -k, 0)
    q = np.vstack([p, p[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    t = np.linspace(0, s[-1], count, endpoint=False)
    return np.stack([np.interp(t, s, q[:, i]) for i in range(3)], 1)


def resample_open(p, count):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, s[-1], count)
    return np.stack([np.interp(t, s, p[:, i]) for i in range(3)], 1)


def length_closed(p):
    return np.linalg.norm(p - np.roll(p, -1, 0), axis=1).sum()


def fit_circumference(p, target, center=None):
    """Scale a ring about its middle until it measures what the pattern says, never smaller than it already is."""
    c = p.mean(0) if center is None else center
    k = max(1.0, target / length_closed(p))
    return c + (p - c) * k


class Grid:
    """Collects vertices, faces and the pattern coordinates that later become UVs."""

    def __init__(self):
        self.v, self.r, self.f, self.uv, self.tag = [], [], [], [], []

    def add(self, p, rest=None):
        self.v.append(np.asarray(p, float))
        self.r.append(np.asarray(p if rest is None else rest, float))
        return len(self.v) - 1

    def ring(self, pts, rest=None):
        return [self.add(p, None if rest is None else rest[i]) for i, p in enumerate(pts)]

    def quad(self, a, b, c, d, uv, tag):
        """uv: four pattern coordinates in metres. tag: the panel this face belongs to."""
        self.f.append((a, b, c, d))
        self.uv.append(uv)
        self.tag.append(tag)

    def relax(self, tree, keep, clear=0.008, rounds=14, strength=0.5):
        """Iron out the steps between rings and lift the cloth off the skin. `keep` vertices do not slide."""
        v = np.array(self.v)
        e = set()
        for q in self.f:
            for a, b in zip(q, q[1:] + q[:1]):
                e.add((min(a, b), max(a, b)))
        e = np.array(sorted(e))
        deg = np.zeros(len(v))
        np.add.at(deg, e.ravel(), 1)
        free = np.ones(len(v), bool)
        free[list(keep)] = False
        for r in range(rounds + 4):
            if r < rounds:
                m = np.zeros_like(v)
                np.add.at(m, e[:, 0], v[e[:, 1]])
                np.add.at(m, e[:, 1], v[e[:, 0]])
                m /= deg[:, None]
                v[free] += (m - v)[free] * strength
            for i in range(len(v)):
                co, no, _, dist = tree.find_nearest(Vector(v[i]), 0.06)
                if co is None:
                    continue
                d = (Vector(v[i]) - co).dot(no)
                if d < clear and dist < 0.05:
                    v[i] += np.array(no) * (clear - d)
        self.v = [x for x in v]
        self.r = [x.copy() for x in v]

    def lengthen(self, ids, origin, axis, k):
        """The cloth is longer than the room it starts in: stretch the cut, not the starting shape."""
        for i in ids:
            d = (self.v[i] - origin) @ axis
            if d > 0:
                self.r[i] = self.v[i] + axis * d * (k - 1)

    def build(self, name, panels):
        o = new_mesh(name, self.v, self.f)
        uv = o.data.uv_layers.new(name='metric')
        uv.data.foreach_set('uv', np.asarray(self.uv, np.float32).ravel())
        at = o.data.attributes.new('panel', 'INT', 'FACE')
        at.data.foreach_set('value', [panels.index(t) for t in self.tag])
        o['panels'] = ','.join(panels)
        o.shape_key_add(name='start')
        o.shape_key_add(name='cut')
        set_coords(o, np.array(self.r), 'cut')
        shade_smooth(o)
        return o


def dominant(body, names):
    w = weights_array(body, names)
    return np.array(names)[w.argmax(1)], w


# ---------------------------------------------------------------- jeans

def jeans(body_pts, body_faces, dom, joints, cell=0.0105, hem_z=0.128, full_z=-0.004):
    """Wide straight jeans, light and heavy, cut on the measures of the reference: hem about 25 cm flat."""
    g = Grid()
    info = {}
    torso = np.isin(dom, ['pelvis', 'spine_01', 'spine_02', 'thigh_l', 'thigh_r'])
    P = body_pts[torso]
    X, Y = np.array([1., 0, 0]), np.array([0, 1., 0])
    waist_z, split_z, crotch_z = joints['waist_z'], joints['split_z'], joints['crotch_z']
    half = int(round(0.545 / cell))            # columns from front centre, round the side, to back centre
    inner = int(round(0.235 / cell))           # columns along the rise, under the body
    rows = int(round((waist_z - split_z) / cell)) + 1
    # Pelvis: closed rings, column 0 at front centre, going to the wearer's left (+X).
    prev = None
    top_rings = []
    for i in range(rows):
        z = waist_z + (split_z - waist_z) * i / (rows - 1)
        k = i / (rows - 1)
        s = P[np.abs(P[:, 2] - z) < 0.02]
        c = np.array([0, s[:, 1].min() / 2 + s[:, 1].max() / 2, z])
        ease = np.interp(k, [0, 0.15, 0.6, 1], [0.004, 0.008, 0.02, 0.026])
        ring = hull_ring(s * [1, 1, 0] + [0, 0, z], c, X, Y, ease)
        ring = resample_closed(ring, -Y, 2 * half, c)
        if (ring[1] - ring[0])[0] < 0:
            ring = np.roll(ring[::-1], 1, 0)
        ring = (ring + np.roll(ring[::-1], 1, 0) * [-1, 1, 1]) / 2    # perfectly symmetric
        ids = g.ring(ring)
        top_rings.append(ids)
        if prev:
            for j in range(2 * half):
                a = (j + 1) % (2 * half)
                left = j < half
                jj = j if left else 2 * half - j - 1
                front = jj < half * 0.47
                x0, x1 = j * cell, (j + 1) * cell
                y0, y1 = -(i - 1) * cell, -i * cell
                tag = ('front_' if front else 'back_') + ('l' if left else 'r')
                g.quad(prev[j], prev[a], ids[a], ids[j], ((x0, y0), (x1, y0), (x1, y1), (x0, y1)), tag)
        prev = ids
    last = np.array([g.v[i] for i in prev])
    fc, bc = last[0], last[half]
    # The rise: front centre, down between the legs, up to back centre.
    low = np.array([0, (fc[1] + bc[1]) / 2 + 0.005, crotch_z - 0.012])
    t = np.linspace(0, 1, 60)[:, None]
    ctrl = [fc, np.array([0, fc[1] * 0.92, low[2] + 0.005]), low, np.array([0, bc[1] * 0.95, low[2] + 0.012]), bc]
    pts = np.array(ctrl)
    for _ in range(4):     # corner cutting, keeps the ends
        q = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            q += [a * .75 + b * .25, a * .25 + b * .75]
        q.append(pts[-1])
        pts = np.array(q)
    rise = resample_open(pts, inner + 1)
    rise_ids = [prev[0]] + g.ring(rise[1:-1]) + [prev[half]]
    info['waist'] = top_rings[0]
    info['rise'] = rise_ids
    info['legs'] = {}
    N = half + inner
    for s, sg in (('l', 1), ('r', -1)):
        outer = [prev[j] for j in range(half + 1)] if s == 'l' else [prev[(-j) % (2 * half)] for j in range(half + 1)]
        ring0 = outer + rise_ids[1:-1][::-1]        # front centre, round the outside, back centre, back under the crotch
        assert len(ring0) == N
        leg = np.isin(dom, ['thigh_' + s, 'calf_' + s, 'foot_' + s])
        L = body_pts[leg]
        hip, knee, ankle = joints['thigh_' + s], joints['calf_' + s], joints['foot_' + s]
        end = ankle + (ankle - knee) / np.linalg.norm(ankle - knee) * max(0.0, (ankle[2] - hem_z) / abs((ankle - knee)[2]) * np.linalg.norm(ankle - knee))
        c0 = np.array([g.v[i] for i in ring0])
        start = c0.mean(0)
        path = resample_open(np.array([start, hip * .25 + knee * .75, knee, end]), 200)
        total = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        nrow = int(round(total / cell))
        path = resample_open(path, nrow + 1)
        # A straight trouser leg has no memory of the knee: soften the axis.
        for _ in range(30):
            path[1:-1] = (path[:-2] + path[2:] + 2 * path[1:-1]) / 4
        prev_ids, prev_c = ring0, c0
        rings = [ring0]
        for i in range(1, nrow + 1):
            c = path[i]
            a = path[min(i + 1, nrow)] - path[i - 1]
            a /= np.linalg.norm(a)
            u = X - a * a.dot(X)
            u /= np.linalg.norm(u)
            v = np.cross(a, u)
            v = -v if v[1] < 0 else v              # v points backwards (+Y)
            k = i / nrow
            d = (L - c) @ a
            sl = L[np.abs(d) < 0.03]
            # Under the ankle keep a plain circle so that the hem does not copy the foot.
            girth = np.interp(k, [0, .08, .2, .5, .75, 1], [.77, .755, .725, .645, .61, .585])
            ang = np.linspace(0, 2 * np.pi, 180, endpoint=False)
            circle = c + (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v) * girth / (2 * np.pi)
            if k < 0.86 and len(sl) > 8:
                p = hull_ring(sl - ((sl - c) @ a)[:, None] * a, c, u, v, 0.006)
                p = fit_circumference(p, girth)
                cen = p.mean(0)
                circ = cen + (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v) * length_closed(p) / (2 * np.pi)
                p = p * .6 + circ * .4
            else:
                p = circle
            # Column 0 is front centre in the top ring; on the leg that is front, a little inside.
            sd = -v * 0.93 - u * sg * 0.37
            p = resample_closed(p, sd, N, p.mean(0))
            if (p[1] - p[0]) @ (u * sg) < 0:
                p = np.roll(p[::-1], 1, 0)
            blend = np.clip(i * cell / 0.15, 0, 1)
            blend = blend * blend * (3 - 2 * blend)
            if blend < 1:
                carried = prev_c + (p.mean(0) - prev_c.mean(0)) * 0.5 + a * 0
                drop = c0 + (c - start)
                p = p * blend + (drop * .5 + carried * .5) * (1 - blend)
            ids = g.ring(p)
            for j in range(N):
                b = (j + 1) % N
                frac = j / N
                front = j < half * 0.47 or j >= half + inner * 0.52
                # Pattern coordinates: outer side counts from the outseam, the inner part wraps past the centre line.
                off = 0 if s == 'l' else 2.0
                jj = j if j < half + inner * 0.52 else j - N
                x0, x1 = jj * cell, (jj + 1) * cell
                y0, y1 = -(rows - 1 + i - 1) * cell, -(rows - 1 + i) * cell
                if s == 'l':
                    uv = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
                    g.quad(prev_ids[j], prev_ids[b], ids[b], ids[j], uv, ('front_' if front else 'back_') + s)
                else:
                    W = 2 * half * cell
                    uv = ((W - x1, y0), (W - x0, y0), (W - x0, y1), (W - x1, y1))
                    g.quad(prev_ids[b], prev_ids[j], ids[j], ids[b], uv, ('front_' if front else 'back_') + s)
            prev_ids, prev_c = ids, p
            rings.append(ids)
        info['legs'][s] = rings
    info.update(half=half, inner=inner, rows=rows, cell=cell, top=top_rings)
    tree = BVHTree.FromPolygons([tuple(p) for p in body_pts], body_faces)
    g.relax(tree, top_rings[0] + [i for r in info['legs'].values() for i in r[-1]], 0.006)
    for s in 'lr':
        knee, ankle = joints['calf_' + s], joints['foot_' + s]
        a = (ankle - knee) / np.linalg.norm(ankle - knee)
        ids = sorted({i for r in info['legs'][s][10:] for i in r})
        g.lengthen(ids, knee, a, (knee[2] - full_z) / (knee[2] - hem_z))
    # The rings run the other way round here: turn every face outwards, or the polo is pulled in instead of kept out.
    g.f, g.uv = [q[::-1] for q in g.f], [q[::-1] for q in g.uv]
    o = g.build('jeans', ['front_l', 'back_l', 'front_r', 'back_r'])
    return o, info


# ---------------------------------------------------------------- polo

RIB = .052               # height of the band at the bottom


def polo(body_pts, body_faces, dom, joints, cell=0.010, under=None, spare=(1.27, 1.24, 1.24)):
    """Long sleeve knit polo, regular fit: straight stitched hem, ribbed cuffs, soft shoulders.
    spare: how much longer than the body the cloth is, over the upper arm, over the forearm, over the back. All folds come from it."""
    g = Grid()
    X, Y, Z = np.eye(3)
    T = body_pts[np.isin(dom, ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r', 'thigh_l', 'thigh_r'])]
    tree = BVHTree.FromPolygons([tuple(p) for p in body_pts], body_faces)
    hem_z, arm_z = joints['hem_z'], joints['underarm_z']
    half = int(round(0.545 / cell))        # columns across the front, side seam to side seam; the same for the back
    half += half % 2
    rows = int(round((arm_z - hem_z) / cell)) + 1
    rings = []
    N = 2 * half
    # Column 0 at the wearer's right side seam, across the front to the left side seam, then across the back.
    for i in range(rows):
        z = hem_z + (arm_z - hem_z) * i / (rows - 1)
        k = i / (rows - 1)
        s = T[(np.abs(T[:, 2] - z) < 0.022) & (np.abs(T[:, 0]) < 0.205)]
        if under is not None:                  # worn over the jeans, so it has to clear them
            s = np.vstack([s, under[(np.abs(under[:, 2] - z) < 0.022) & (np.abs(under[:, 0]) < 0.3)]])
        c = np.array([0, s[:, 1].min() / 2 + s[:, 1].max() / 2, z])
        ring = hull_ring(s * [1, 1, 0] + [0, 0, z], c, X, Y, 0.012)
        ring = fit_circumference(ring, np.interp(k, [0, .10, .16, .5, 1], [1.06, 1.08, 1.12, 1.10, 1.10]))
        ring = resample_closed(ring, -X, N, c)
        if (ring[1] - ring[0])[1] > 0:
            ring = np.roll(ring[::-1], 1, 0)
        m = np.roll(ring[::-1], half + 1, 0) * [-1, 1, 1]
        ring = (ring + m) / 2
        ids = g.ring(ring)
        if rings:
            for j in range(N):
                a = (j + 1) % N
                fr = j < half
                x0 = (j if fr else j - half) * cell
                y0 = (i - 1) * cell
                uv = ((x0, y0), (x0 + cell, y0), (x0 + cell, y0 + cell), (x0, y0 + cell))
                g.quad(rings[-1][j], rings[-1][a], ids[a], ids[j], uv, 'front' if fr else 'back')
        rings.append(ids)
    under = np.array([g.v[i] for i in rings[-1]])
    # Panels above the underarm. Shoulder line: from the neck point down to the shoulder tip.
    neck_w, tip = joints['neck_half'], joints['shoulder_tip']
    up = int(round(joints['panel_h'] / cell))
    ncol = half + 1
    inset = int(round(0.045 / cell))       # the armhole curves in from the side seam
    cols = np.arange(inset, ncol - inset)
    ws = tip[0]
    xs_top = np.linspace(-ws, ws, len(cols))
    neck_cols = np.abs(xs_top) < neck_w - 1e-6
    panels = {}
    shoulder = {}
    for side in ('front', 'back'):
        base = [rings[-1][j] for j in range(half + 1)] if side == 'front' else [rings[-1][(-j) % N] for j in range(half + 1)]
        # base runs from the right seam to the left seam for both panels
        sy = -1 if side == 'front' else 1
        grid = {}
        for q, j in enumerate(cols):
            b = np.array(g.v[base[j]])
            x = xs_top[q]
            ax = abs(x)
            if ax < neck_w:
                f = 1 - (ax / neck_w) ** 2
                drop = (0.075 if side == 'front' else 0.012) * math.sqrt(max(f, 0))
                zt = joints['neck_z'] - drop
                yt = joints['neck_y'] + sy * (0.062 if side == 'front' else 0.058) * math.sqrt(max(f, 0))
            else:
                e = (ax - neck_w) / (ws - neck_w)
                zt = joints['neck_z'] + (tip[2] - joints['neck_z']) * e
                yt = joints['neck_y'] + (tip[1] - joints['neck_y']) * e
            end = np.array([x, yt, zt])
            line = []
            for i in range(up + 1):
                t = i / up
                p = b + (end - b) * t
                p[1] += sy * 0.09 * math.sin(math.pi * min(1, t ** 1.35))
                co, no, _, _ = tree.find_nearest(Vector(p))
                n = np.array(no)
                on = np.array(co) + n * 0.011
                k = min(1, t * 4)
                line.append(p * (1 - k) + on * k if i else p)
            line = np.array(line)
            line[-1] = end if ax < neck_w else line[-1]
            grid[j] = resample_open(line, up + 1)
        A = np.stack([grid[j] for j in cols], 1)      # rows, cols, 3
        for _ in range(12):
            A[1:-1, 1:-1] = (A[:-2, 1:-1] + A[2:, 1:-1] + A[1:-1, :-2] + A[1:-1, 2:]) / 4 * .5 + A[1:-1, 1:-1] * .5
            for q in range(A.shape[1]):               # stay outside the body
                for i in range(1, up + 1):
                    co, no, _, _ = tree.find_nearest(Vector(A[i, q]))
                    dd = (Vector(A[i, q]) - co).dot(no)
                    if dd < 0.009:
                        A[i, q] += np.array(no) * (0.009 - dd)
        panels[side] = (base, A)
    # Weld the shoulder seams: both panels end on the mean line, except at the neck opening.
    fa, ba = panels['front'][1], panels['back'][1]
    for q in range(len(cols)):
        if not neck_cols[q]:
            m = (fa[-1, q] + ba[-1, q]) / 2
            co, no, _, _ = tree.find_nearest(Vector(m))
            m = np.array(co) + np.array(no) * 0.011
            fa[-1, q] = ba[-1, q] = m
    ids = {}
    for side in ('front', 'back'):
        base, A = panels[side]
        idm = [[base[j] for j in cols]]
        for i in range(1, up + 1):
            row = []
            for q in range(len(cols)):
                if side == 'back' and i == up and not neck_cols[q]:
                    row.append(ids['front'][up][q])
                else:
                    row.append(g.add(A[i, q]))
            idm.append(row)
        ids[side] = idm
        for i in range(1, up + 1):
            for q in range(len(cols) - 1):
                x0, y0 = cols[q] * cell, (rows - 1 + i - 1) * cell
                a, b, c, d = idm[i - 1][q], idm[i - 1][q + 1], idm[i][q + 1], idm[i][q]
                uv = ((x0, y0), (x0 + cell, y0), (x0 + cell, y0 + cell), (x0, y0 + cell))
                if side == 'front':
                    g.quad(a, b, c, d, uv, 'front')
                else:
                    W = half * cell
                    uv = tuple((W - u, v) for u, v in uv)
                    g.quad(b, a, d, c, (uv[1], uv[0], uv[3], uv[2]), 'back')
    # Armhole loops: along the underarm ledge, up the front edge, over the shoulder, down the back edge.
    info = dict(rings=rings, sleeves={}, cell=cell, half=half, rows=rows, up=up)
    fbase, bbase = panels['front'][0], panels['back'][0]
    for s, sg in (('l', 1), ('r', -1)):
        if s == 'l':
            ledge_f = [fbase[j] for j in range(ncol - 1, ncol - 1 - inset, -1)]    # side seam, moving in along the front
            ledge_b = [bbase[j] for j in range(ncol - 2, ncol - 1 - inset, -1)]
            q = len(cols) - 1
        else:
            ledge_f = [fbase[j] for j in range(0, inset)]
            ledge_b = [bbase[j] for j in range(1, inset)]
            q = 0
        fe = [ids['front'][i][q] for i in range(0, up + 1)]
        be = [ids['back'][i][q] for i in range(up - 1, -1, -1)]
        loop = ledge_f + fe + be + ledge_b[::-1]
        M = len(loop)
        C0 = np.array([g.v[i] for i in loop])
        sh, el, wr = joints['upperarm_' + s], joints['lowerarm_' + s], joints['hand_' + s]
        start = C0.mean(0)
        axis_end = wr + (wr - el) / np.linalg.norm(wr - el) * 0.004
        path = resample_open(np.array([start, sh * .35 + el * .65, el, axis_end]), 200)
        total = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        nrow = int(round(total / cell))
        path = resample_open(path, nrow + 1)
        for _ in range(12):
            path[1:-1] = (path[:-2] + path[2:] + 2 * path[1:-1]) / 4
        arm = body_pts[np.isin(dom, ['upperarm_' + s, 'lowerarm_' + s, 'hand_' + s])]
        prev_ids, prev_c = loop, C0
        rr = [loop]
        cuff = int(round(0.055 / cell))
        for i in range(1, nrow + 1):
            c = path[i]
            a = path[min(i + 1, nrow)] - path[i - 1]
            a /= np.linalg.norm(a)
            # Columns start at the underarm (side seam): find it on the ring as the direction towards the body, down.
            down = np.array([-sg * 0.6, 0, -0.8])
            u = down - a * a.dot(down)
            u /= np.linalg.norm(u)
            v = np.cross(a, u)
            v = -v if v[1] > 0 else v              # v towards the front (-Y): the loop goes up the front first
            sl = arm[np.abs((arm - c) @ a) < 0.02]
            k = i / nrow
            in_cuff = i > nrow - cuff
            girth = np.interp(k, [0, .15, .5, .86, 1], [.44, .405, .345, .295, .27]) if not in_cuff else 0.190
            if in_cuff:
                ang = np.linspace(0, 2 * np.pi, 180, endpoint=False)
                p = c + (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v) * girth / (2 * np.pi)
            else:
                p = hull_ring(sl - ((sl - c) @ a)[:, None] * a, c, u, v, 0.009)
            p = fit_circumference(p, girth)
            p = resample_closed(p, u, M, p.mean(0))
            if (p[1] - p[0]) @ v < 0:
                p = np.roll(p[::-1], 1, 0)
            blend = np.clip(i * cell / 0.10, 0, 1)
            blend = blend * blend * (3 - 2 * blend)
            if blend < 1:
                p = p * blend + (C0 + (c - start)) * (1 - blend)
            nid = g.ring(p)
            for j in range(M):
                b = (j + 1) % M
                x0, y0 = j * cell, -(i - 1) * cell
                uv = ((x0, y0), (x0 + cell, y0), (x0 + cell, y0 - cell), (x0, y0 - cell))
                q4 = (prev_ids[j], prev_ids[b], nid[b], nid[j])
                if s == 'l':
                    q4, uv = q4[::-1], uv[::-1]
                g.quad(*q4, uv, 'sleeve_' + s)
            prev_ids, prev_c = nid, p
            rr.append(nid)
        info['sleeves'][s] = rr
        info['cuff'] = cuff
    nf = [ids['front'][up][q] for q in range(len(cols)) if neck_cols[q]]
    nb = [ids['back'][up][q] for q in range(len(cols)) if neck_cols[q]]
    q0 = np.nonzero(neck_cols)[0]
    left_pt, right_pt = ids['front'][up][q0[-1] + 1], ids['front'][up][q0[0] - 1]
    info['neck'] = [right_pt] + nf + [left_pt] + nb[::-1]
    info['placket_col'] = len(cols) // 2
    info['front_ids'], info['back_ids'] = ids['front'], ids['back']
    keep = rings[0] + info['neck'] + [i for r in info['sleeves'].values() for q in r[-info['cuff']:] for i in q]
    g.relax(tree, keep, 0.009)
    # Sleeves are cut longer than the arms and no two sleeves hang alike: upper arm and forearm get their own spare length,
    # row after row along the axis, and the cuff keeps its size and only moves down.
    for s, more in (('l', 1.0), ('r', 1.12)):
        rr = info['sleeves'][s]
        mid = np.array([np.mean([g.v[i] for i in r], 0) for r in rr])
        el = joints['lowerarm_' + s]
        elbow = int(np.argmin(np.linalg.norm(mid - el, axis=1)))
        run = np.zeros(3)
        last = len(rr) - info['cuff']
        for i in range(1, len(rr)):
            k = (spare[0] if i <= elbow else spare[1]) - 1
            k = 0 if i >= last else k * more * min(1, max(0, (i - 5) / 5))
            run = run + (mid[i] - mid[i - 1]) * k
            for v in rr[i]:
                g.r[v] = g.v[v] + run
    # The back is a little longer than Luca: the pack pushes it down and the rest gathers above the saddle.
    top = rows - 1
    for i, r in enumerate(rings):
        for v in r:
            g.r[v] = g.v[v] - Z * (g.v[rings[top][0]][2] - max(g.v[r[0]][2], hem_z + RIB)) * (spare[2] - 1)
        # a ribbed band at the bottom: elastic, it grips the hips and everything above it blouses over
        k = np.interp(i * cell, [0, RIB, RIB + .012], [.86, .86, 1])
        c = np.mean([g.r[v] for v in r], 0)
        for v in r:
            g.r[v] = c + (g.r[v] - c) * [k, k, 1]
    o = g.build('polo', ['front', 'back', 'sleeve_l', 'sleeve_r'])
    return o, info
