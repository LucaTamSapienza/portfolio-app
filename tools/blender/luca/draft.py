"""A quick look at a piece of cloth without waiting for a renderer: grey clay, one lamp from above, drawn in numpy."""
from common import *


def view(tris, nrm, loc, look, lens, px, sun):
    w, h = px
    f = np.array(look, float) - np.array(loc, float)
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    k = lens / 36 * w
    P = tris - np.array(loc)
    z = P @ f
    x, y = P @ r / z * k + w / 2, h / 2 - P @ u / z * k
    buf, img = np.full(h * w, 1e9), np.full(h * w, 1.0)
    n = nrm * np.sign((nrm * (np.array(loc) - tris)).sum(-1, keepdims=True))
    sh = .10 + .62 * np.clip(n @ (np.array(sun) / np.linalg.norm(sun)), 0, 1) + .22 * (n[..., 2] * .5 + .5)
    size = np.maximum(np.ptp(x, 1), np.ptp(y, 1)).clip(1, 60)
    for m in np.unique(np.ceil(size).astype(int)):          # triangles of a size are filled together, by points
        q = np.ceil(size).astype(int) == m
        c = int(m) + 1
        a, b = np.meshgrid(np.linspace(0, 1, c + 1), np.linspace(0, 1, c + 1))
        ok = a + b <= 1.0001
        bc = np.stack([1 - a[ok] - b[ok], a[ok], b[ok]])
        X, Y, Zz, S_ = (v[q] @ bc for v in (x, y, z, sh))
        i = (np.round(Y).astype(int) * w + np.round(X).astype(int)).ravel()
        good = ((X >= 0) & (X < w - 1) & (Y >= 0) & (Y < h - 1)).ravel()
        i, zz, s = i[good], Zz.ravel()[good], S_.ravel()[good]
        o = np.argsort(-zz)
        i, zz, s = i[o], zz[o], s[o]
        near = zz < buf[i]
        i, zz, s = i[near], zz[near], s[near]
        buf[i], img[i] = zz, s                              # the closest is written last
    return img.reshape(h, w)


def triangles(o):
    c = coords(o, evaluated=True)
    f = np.array([(p.vertices[0], p.vertices[j], p.vertices[j + 1]) for p in o.data.polygons for j in range(1, len(p.vertices) - 1)])
    n = np.cross(c[f[:, 1]] - c[f[:, 0]], c[f[:, 2]] - c[f[:, 0]])
    v = np.zeros_like(c)
    for k in range(3):
        np.add.at(v, f[:, k], n)
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
    return c[f], v[f]


def sheet(o, out, extra=(), views=None, px=(520, 560)):
    T = [triangles(q) for q in [o, *extra]]
    t, n = np.concatenate([a for a, _ in T]), np.concatenate([b for _, b in T])
    cols = [view(t, n, a, b, l, px, s) for a, b, l, s in views or (
        ((0, 3.4, 1.62), (0, .1, 1.08), 66, (-.7, .5, .9)), ((-1.9, 2.4, 1.5), (0, 0, 1.08), 66, (.8, .6, .8)), ((2.9, .3, 1.2), (0, 0, 1.08), 62, (.3, .9, .7)))]
    a = np.concatenate(cols, 1) ** (1 / 1.8)
    img = bpy.data.images.new('draft', a.shape[1], a.shape[0])
    img.pixels.foreach_set(np.dstack([a[::-1]] * 3 + [np.ones_like(a)]).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = out, 'PNG'
    img.save()
    print('PICTURE', out)
