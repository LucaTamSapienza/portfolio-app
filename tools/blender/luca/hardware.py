"""Small parts shared by the backpack: piping, webbing, zips, sliders, buckles. All in metres, all generic."""

from common import *
from shoes import grid_faces
from patterns import resample_open


class Parts:
    """Gathers many small pieces into one mesh with a material per piece and UVs in metres."""

    def __init__(self):
        self.v, self.f, self.uv, self.m, self.names = [], [], [], [], []

    def add(self, v, f, uv, mat=None):
        if isinstance(uv, str):  # pieces without UVs of their own
            uv, mat = None, uv
        n = sum(len(x) for x in self.v)
        v = np.asarray(v, float)
        self.v.append(v)
        if mat not in self.names:
            self.names.append(mat)
        for k, q in enumerate(f):
            self.f.append(tuple(int(i) + n for i in q))
            self.uv += list(uv[k]) if uv is not None else [(0, 0)] * len(q)
            self.m.append(self.names.index(mat))

    def build(self, name):
        o = new_mesh(name, np.vstack(self.v), self.f)
        u = o.data.uv_layers.new(name="metric")
        u.data.foreach_set("uv", np.asarray(self.uv, np.float32).ravel())
        for n in self.names:
            o.data.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
        o.data.polygons.foreach_set("material_index", self.m)
        o.data.set_sharp_from_angle(angle=math.radians(48))
        return o


def frames(p, up, closed=False):
    d = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    up = np.broadcast_to(up, p.shape)
    s = np.cross(d, up)
    s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
    n = np.cross(s, d)
    return d, s, n


def sweep(p, up, profile, closed=False, scale=None):
    """Carry a closed 2D profile (side, normal) along a path. UVs: around, along."""
    d, s, n = frames(p, up, closed)
    k = len(profile)
    sc = np.ones(len(p)) if scale is None else scale
    v = np.array([[p[i] + (s[i] * a + n[i] * b) * sc[i] for a, b in profile] for i in range(len(p))])
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    w = np.r_[0, np.cumsum([math.dist(profile[i], profile[(i + 1) % k]) for i in range(k)])]
    f, uv = [], []
    m = len(p) if closed else len(p) - 1
    for i in range(m):
        i2 = (i + 1) % len(p)
        l1 = l[i + 1] if i + 1 < len(l) else l[-1] + math.dist(p[-1], p[0])
        for j in range(k):
            j2 = (j + 1) % k
            f.append((i * k + j, i2 * k + j, i2 * k + j2, i * k + j2))
            uv.append(((w[j], l[i]), (w[j], l1), (w[j + 1], l1), (w[j + 1], l[i])))
    if not closed:
        f += [tuple(range(k)), tuple(range((len(p) - 1) * k, len(p) * k))[::-1]]
        uv += [[(0, 0)] * k, [(0, 0)] * k]
    return v.reshape(-1, 3), f, uv


def tube(p, r, up=(0, 0, 1), k=8, closed=False):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return sweep(p, np.array(up, float), [(math.cos(t) * r, math.sin(t) * r) for t in a], closed)


def webbing(p, up, width=0.02, thick=0.0016, closed=False):
    w, t = width / 2, thick / 2
    return sweep(p, up, [(-w, -t), (w * 0.0, -t * 1.1), (w, -t), (w, t), (0, t * 1.2), (-w, t)], closed)


def smooth_path(p, n, rounds=6):
    p = resample_open(np.asarray(p, float), n)
    for _ in range(rounds):
        p[1:-1] = (p[:-2] + p[2:] + 2 * p[1:-1]) / 4
    return p


def block(center, axes, size, bevel=0.25):
    """A small moulded part: a box with soft edges, oriented by three axes."""
    c = np.asarray(center, float)
    A = np.asarray(axes, float)
    s = np.asarray(size, float) / 2
    b = min(s) * bevel * 2
    v, f = [], []
    rings = []
    for z, inset in ((-s[2], b), (-s[2] + b, 0), (s[2] - b, 0), (s[2], b)):
        x, y = s[0] - inset, s[1] - inset
        r = b if inset == 0 else b * 0.6
        pts = [(x - r, -y), (x, -y + r), (x, y - r), (x - r, y), (-x + r, y), (-x, y - r), (-x, -y + r), (-x + r, -y)]
        rings.append([c + A[0] * px + A[1] * py + A[2] * z for px, py in pts])
    v = np.array(rings).reshape(-1, 3)
    f = grid_faces(8, 4)
    f += [tuple(range(8))[::-1], tuple(range(24, 32))]
    return v, f


def slider(parts, pos, along, normal, cord=0.030, sag=(0, 0, -1)):
    """Zip slider with a little cord puller hanging from it."""
    a = np.asarray(along, float) / np.linalg.norm(along)
    n = np.asarray(normal, float)
    n = n - a * (a @ n)
    n /= np.linalg.norm(n)
    s = np.cross(n, a)
    pos = np.asarray(pos, float)
    parts.add(*block(pos + n * 0.0022, (s, a, n), (0.0085, 0.0115, 0.0045)), "zip")
    parts.add(*block(pos + n * 0.0052, (s, a, n), (0.0028, 0.0085, 0.0024)), "zip")
    g = np.asarray(sag, float)
    t = np.linspace(0, 1, 9)[:, None]
    p0 = pos + n * 0.0060 + a * 0.003
    loop = p0 + n * 0.0045 * np.sin(np.pi * np.minimum(t * 1.4, 1)) + g * cord * t
    parts.add(*tube(loop, 0.0011, up=s, k=6), "strap")
    parts.add(*tube(loop + s * 0.0022, 0.0011, up=s, k=6), "strap")
    parts.add(*block(loop[-1] + s * 0.0011 + g * 0.009, (s, g, np.cross(s, g)), (0.0066, 0.021, 0.0042), 0.4), "plastic")


def buckle(parts, pos, along, normal, width=0.022):
    """Ladder lock: a frame with two bars, webbing goes through."""
    a = np.asarray(along, float) / np.linalg.norm(along)
    n = np.asarray(normal, float)
    n = n - a * (a @ n)
    n /= np.linalg.norm(n)
    s = np.cross(n, a)
    pos = np.asarray(pos, float)
    w = width + 0.008
    for sg in (-1, 1):
        parts.add(*block(pos + s * sg * (w / 2 - 0.002), (s, a, n), (0.0044, 0.026, 0.0046), 0.35), "plastic")
    for k, h in ((-0.0115, 0.0042), (-0.002, 0.0030), (0.0105, 0.0050)):
        parts.add(*block(pos + a * k + n * 0.0006, (s, a, n), (w - 0.004, 0.0040, h), 0.35), "plastic")
