"""Shoulder straps: a taut string over the shoulder, then a padded ribbon laid along it."""
from common import *
from shoes import grid_faces, step


def torso_tree(pts, faces, dom):
    from mathutils.bvhtree import BVHTree
    ok = np.isin(dom, ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r', 'neck_01'])
    f = [q for q in faces if all(ok[list(q)])]
    return BVHTree.FromPolygons([tuple(p) for p in pts], f)


def push(tree, p, gap):
    co, no, _, d = tree.find_nearest(Vector(p))
    k = (Vector(p) - co).dot(no)
    # Past an open border the sign means nothing: only act close to the surface.
    if d < .08 and k < gap:
        return p + np.array(no) * (gap - k), np.array(no)
    return p, np.array(no)


def route(tree, pack_m, sg, gap=.0105, n=90):
    """From the top of the pack, over the shoulder, down the chest, under the arm, to the bottom of the pack."""
    a = np.array(pack_m @ Vector((sg * .056, -.004, -.030)))
    z = np.array(pack_m @ Vector((sg * .150, .020, -.375)))
    down = None
    hit = None
    for y in np.arange(a[1], a[1] - .25, -.01):        # top of the shoulder
        h = tree.ray_cast(Vector((sg * .098, y, a[2] + .25)), Vector((0, 0, -1)))
        if h[0] and (hit is None or h[0].z > hit.z):
            hit = h[0]
    top = np.array(hit) + [0, 0, gap]
    front = tree.ray_cast(Vector((sg * .112, top[1] - .6, top[2] - .12)), Vector((0, 1, 0)))[0]
    low = tree.ray_cast(Vector((sg * .135, top[1] - .6, top[2] - .25)), Vector((0, 1, 0)))[0]
    front, low = np.array(front) - [0, gap, 0], np.array(low) - [0, gap, 0]
    side = tree.ray_cast(Vector((sg * .6, (low[1] + z[1]) / 2, top[2] - .32)), Vector((-sg, 0, 0)))[0]
    side = np.array(side) + [sg * gap, 0, 0]
    ctrl = np.array([a, a * .5 + top * .5 + [0, 0, .02], top, front, low, side, z])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ctrl, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    p = np.stack([np.interp(t, s, ctrl[:, i]) for i in range(3)], 1)
    goal = p[:, 0].copy()
    N = np.zeros_like(p)
    for it in range(260):
        q = p.copy()
        q[1:-1] += .5 * ((p[:-2] + p[2:]) / 2 - p[1:-1])
        q[1:-1, 0] += .06 * (goal - p[:, 0])[1:-1]
        for i in range(1, n - 1):
            q[i], N[i] = push(tree, q[i], gap)
        p = q
        if it % 40 == 39:                              # keep the points evenly spread
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            t = np.linspace(0, s[-1], n)
            goal = np.interp(t, s, goal)
            p = np.stack([np.interp(t, s, p[:, i]) for i in range(3)], 1)
    N[0], N[-1] = N[1], N[-2]
    for _ in range(14):
        N[1:-1] = (N[:-2] + N[2:] + 2 * N[1:-1]) / 4
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    return p, N


def ribbon(tree, p, N, width, thick, gap, cols=9, lift=0.0, crown=0.0):
    """Closed ribbon along p: underside on the cloth, top side padded. Returns verts, faces, uv in metres."""
    n = len(p)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.cross(d, N)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    width = np.broadcast_to(width, n)
    thick = np.broadcast_to(thick, n)
    k = np.linspace(-1, 1, cols)
    under = np.zeros((n, cols, 3))
    for i in range(n):
        for j in range(cols):
            q = p[i] + side[i] * k[j] * width[i] / 2 + N[i] * lift
            under[i, j], _ = push(tree, q, gap + lift) if tree else (q, None)
    up = np.repeat(N[:, None], cols, 1)
    prof = (1 - np.abs(k) ** 3.2) * (1 + crown) * .75 + .25
    upper = under + up * (thick[:, None] * prof[None])[..., None]
    ring = np.concatenate([under[:, ::-1], upper], 1)                 # around the section
    M = ring.shape[1]
    f = grid_faces(M, n)
    f += [tuple(range(M))[::-1], tuple((n - 1) * M + j for j in range(M))]
    return ring.reshape(-1, 3), f, M


def both(tree, pack_m, gap=.0105):
    """Paths for the two sides plus where the padding ends and the webbing begins."""
    out = {}
    for s, sg in (('l', 1), ('r', -1)):
        p, N = route(tree, pack_m, sg, gap)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        out[s] = dict(p=p, N=N, l=l, pad_end=.405)
    return out


def cut(path, a, b, n):
    l = path['l']
    t = np.linspace(a, b, n)
    P = np.stack([np.interp(t, l, path['p'][:, i]) for i in range(3)], 1)
    N = np.stack([np.interp(t, l, path['N'][:, i]) for i in range(3)], 1)
    return P, N / np.linalg.norm(N, axis=1, keepdims=True), t
