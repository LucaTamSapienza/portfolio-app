"""Triangles by chunk and material, in the game's own axes (Y up, metres), plus the charts of the lightmap.

Per vertex: position, normal, uv in metres, tint (sRGB + age), mask (see each material), chart coordinates in metres."""

import re
import numpy as np
from shapely.geometry import Polygon

ROWS = 7  # of the sheet of decals, four cells wide (sheets.py)
UP = np.array([0.0, 1.0, 0.0])
# added to the number of a chart: this face reads light that was measured on another one, and is not measured itself
LENT = 1 << 24


def v3(*a):
    return np.array(a, float)


def unit(a):
    a = np.asarray(a, float)
    return a / max(1e-9, np.linalg.norm(a))


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))


def srgb2lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


class Atlas:
    """Rectangles in metres with a texel density, shelf-packed into one lightmap."""

    def __init__(s):
        s.w, s.h, s.d = [], [], []

    def chart(s, w, h, dens):
        s.w.append(max(w, 1e-3))
        s.h.append(max(h, 1e-3))
        s.d.append(dens)
        return len(s.w) - 1

    def pack(s, width, pad=2, scale=1.0):
        # slivers (edges of sills, kerbs, steps) get one texel of margin, not two: there are thousands of them
        d = np.array(s.d) * scale
        w, h = np.array(s.w), np.array(s.h)
        pad = np.where(np.minimum(w, h) * d < 5, 1, pad)
        pw = np.ceil(w * d).astype(int) + 1 + 2 * pad
        ph = np.ceil(h * d).astype(int) + 1 + 2 * pad
        rot = ph > pw
        W, H = np.where(rot, ph, pw), np.where(rot, pw, ph)
        if W.max() > width:
            raise ValueError(f"chart of {W.max()} texels does not fit {width}")
        x = np.zeros(len(W), int)
        y = np.zeros(len(W), int)
        free = []
        top = 0
        for i in sorted(range(len(W)), key=lambda i: (-H[i], -W[i])):
            # first shelf with room wins; later, smaller charts fill what tall ones left
            for sh in free:
                if sh[1] + W[i] <= width and H[i] <= sh[2]:
                    x[i], y[i] = sh[1], sh[0]
                    sh[1] += W[i]
                    break
            else:
                x[i], y[i] = 0, top
                free.append([top, W[i], H[i]])
                top += H[i]
        s.rot, s.x, s.y, s.k, s.pad, s.size = rot, x, y, d, pad, (width, int(np.ceil(top / 4) * 4))
        return s.size

    def uv(s, ch, L, bake=False):
        """Lightmap coordinates (origin top left) of chart-local metres. The game reads from the middle of the first texel to
        the middle of the last; the bake stretches the same face over the whole of them, so a face thinner than a texel is
        still measured, and no neighbour's light leaks in."""
        size = np.stack([np.array(s.w)[ch], np.array(s.h)[ch]], 1)
        n = np.ceil(size * s.k[ch][:, None]) + 1
        t = np.clip(L / size, 0, 1)
        p = s.pad[ch][:, None] + (0.01 + t * (n - 0.02) if bake else 0.5 + t * (n - 1))
        r = s.rot[ch][:, None]
        p = np.where(r, p[:, ::-1], p)
        return (p + np.stack([s.x[ch], s.y[ch]], 1)) / np.array(s.size)


class Bag:
    def __init__(s, atlas=None):
        s.items, s.atlas = {}, atlas

    def add(s, chunk, mat, P, N, F, uv, tint=(1, 1, 1, 0.5), mask=(0, 0, 0, 0), L=None, chart=-1):
        P = np.asarray(P, float).reshape(-1, 3)
        n = len(P)
        full = lambda a, k: np.broadcast_to(np.asarray(a, float), (n, k)).copy()
        t = np.asarray(tint, float)
        t = np.concatenate([t, [0.5]]) if t.ndim == 1 and len(t) == 3 else t
        s.items.setdefault((chunk, mat), []).append(
            (
                P,
                full(N, 3),
                np.asarray(F, int).reshape(-1, 3),
                full(uv, 2),
                full(t, 4),
                full(mask, 4),
                full(L if L is not None else (0, 0), 2),
                np.full(n, chart),
            )
        )

    def coarse(s, mats, by=3):
        """Blocks of a street are kept apart so that what is behind the rider is not drawn. For a material with few triangles that costs more than it saves: join them, `by` blocks at a time."""
        for c, m in list(s.items):
            k = re.fullmatch(r"(b|land)(-?\d+)_(-?\d+)", c)
            if m in mats and k:
                s.items.setdefault((f"{k[1]}{int(k[2]) // by}_{int(k[3]) // by}w", m), []).extend(s.items.pop((c, m)))

    def merged(s):
        for key, parts in s.items.items():
            k = np.cumsum([0] + [len(p[0]) for p in parts])
            F = np.concatenate([p[2] + o for p, o in zip(parts, k)])
            yield (
                key,
                [np.concatenate([p[i] for p in parts]) for i in (0, 1)]
                + [F]
                + [np.concatenate([p[i] for p in parts]) for i in (3, 4, 5, 6, 7)],
            )

    def triangles(s):
        return sum(len(p[2]) for q in s.items.values() for p in q)

    # ---- shapes ----
    def panel(
        s, chunk, mat, O, U, V, us, vs, skip=None, tint=(1, 1, 1), mask=None, dens=8, uv0=(0, 0), N=None, lm=True, sunk=0.0, chart=None
    ):
        """Flat grid seen from U x V. `skip(u, v)` removes cells by their centre, `mask(u, v)` paints vertices. The first `sunk` metres are under ground: they borrow the light of the line above, because light measured down there is black and bleeds upwards."""
        U, V = unit(U), unit(V)
        us, vs = np.asarray(us, float), np.asarray(vs, float)
        a, b = np.meshgrid(us, vs)
        a, b = a.ravel(), b.ravel()
        nu = len(us)
        P = np.asarray(O, float) + a[:, None] * U + b[:, None] * V
        F = []
        for j in range(len(vs) - 1):
            for i in range(nu - 1):
                if skip is not None and skip((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2):
                    continue
                k = j * nu + i
                F += [(k, k + 1, k + nu + 1), (k, k + nu + 1, k + nu)]
        if not F:
            return
        M = np.array([mask(x, y) for x, y in zip(a, b)]) if mask else (0, 0, 0, 0)
        L = np.stack([a - us[0], np.maximum(0, b - vs[0] - sunk)], 1)
        ch = (
            s.atlas.chart(us[-1] - us[0], vs[-1] - vs[0] - sunk, dens)
            if s.atlas and lm and chart is None
            else -1
            if chart is None
            else chart
        )
        s.add(chunk, mat, P, unit(np.cross(U, V)) if N is None else N, F, np.stack([a + uv0[0], b + uv0[1]], 1), tint, M, L, ch)

    def quad(s, chunk, mat, O, U, V, w, h, **k):
        s.panel(chunk, mat, O, U, V, [0, w], [0, h], **k)

    def box(s, chunk, mat, O, U, V, W, size, bevel=0.0, tint=(1, 1, 1), mask=(0, 0, 0, 0), dens=6, faces="udlrfb", uv0=(0, 0), lm=True):
        """Block centred on O along U (right), V (up), W (front), with rounded shading on its bevels."""
        U, V, W = map(unit, (U, V, W))
        hx, hy, hz = np.array(size) / 2
        b = min(bevel, hx * 0.45, hy * 0.45, hz * 0.45)
        A = {
            "f": (U, V, W, hx, hy, hz),
            "b": (-U, V, -W, hx, hy, hz),
            "r": (-W, V, U, hz, hy, hx),
            "l": (W, V, -U, hz, hy, hx),
            "u": (U, -W, V, hx, hz, hy),
            "d": (U, W, -V, hx, hz, hy),
        }
        O = np.asarray(O, float)
        for f in faces:
            u, v, n, a, c, d = A[f]
            q = O + n * d
            if b <= 0:
                s.panel(
                    chunk,
                    mat,
                    q - u * a - v * c,
                    u,
                    v,
                    [0, 2 * a],
                    [0, 2 * c],
                    tint=tint,
                    mask=lambda x, y: mask,
                    dens=dens,
                    uv0=uv0,
                    lm=lm,
                )
                continue
            # a flat face inside a slanted frame: neighbours meet half way round the corner
            P, Nn, uvs = [], [], []
            k = 0.29 * b
            for ex, ey in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                for x, y, o, nn in ((ex * (a - b), ey * (c - b), 0, n), (ex * (a - k), ey * (c - k), k, unit(n + u * ex + v * ey))):
                    P.append(q + u * x + v * y - n * o)
                    Nn.append(nn)
                    uvs.append((x + a + uv0[0], y + c + uv0[1]))
            F = [(0, 2, 4), (0, 4, 6)] + [
                t for i in range(4) for j in [(i + 1) % 4] for t in ((i * 2, i * 2 + 1, j * 2 + 1), (i * 2, j * 2 + 1, j * 2))
            ]
            ch = s.atlas.chart(2 * a, 2 * c, dens) if s.atlas and lm else -1
            s.add(chunk, mat, P, Nn, F, uvs, tint, mask, np.array(uvs) - uv0, ch)

    def sweep(
        s,
        chunk,
        mat,
        path,
        profile,
        side=None,
        smooth=False,
        tint=(1, 1, 1),
        mask=(0, 0, 0, 0),
        dens=6,
        caps=False,
        lm=True,
        maxlen=24.0,
        uv0=(0, 0),
        closed=False,
        mitre=(False, False),
    ):
        """Pushes a profile [(out, up), ...] along a polyline. `out` points to the right of travel seen from above
        (or along `side`), corners are mitred. Profile order: bottom to top on the outer face."""
        path = np.asarray(path, float)
        n = len(path)
        prof = np.asarray(profile, float)
        d = np.diff(path, axis=0)
        d = d / np.maximum(1e-9, np.linalg.norm(d, axis=1))[:, None]

        def out(t):
            r = np.cross(t, UP)
            return r / max(1e-9, np.linalg.norm(r))

        seg = [out(t) if side is None else np.asarray(side, float) for t in d]
        miter = []
        for i in range(n):
            if closed and i in (0, n - 1):
                a, b = seg[-1], seg[0]
            else:
                a, b = seg[max(0, i - 1)], seg[min(n - 2, i)]
            m = a + b
            l = np.linalg.norm(m)
            m = m / l if l > 1e-6 else a
            miter.append(m / max(0.35, m @ a))
        if mitre[0]:
            miter[0] = seg[0] - d[0]  # the end runs out at 45 degrees and meets what comes round the corner
        if mitre[1]:
            miter[-1] = seg[-1] + d[-1]
        dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        pl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        k = len(prof)
        M = np.asarray(mask, float)
        M = np.broadcast_to(M, (k, 4)) if M.ndim == 1 else M
        i0 = 0
        while i0 < n - 1:
            i1 = i0 + 1
            while i1 < n - 1 and dist[i1 + 1] - dist[i0] <= maxlen and smooth:
                i1 += 1
            P, Nn, uvs, Ls, Ms, F = [], [], [], [], [], []
            pn = np.diff(prof, axis=0)
            pn = np.stack([pn[:, 1], -pn[:, 0]], 1)
            pn = pn / np.maximum(1e-9, np.linalg.norm(pn, axis=1))[:, None]
            for e in range(k - 1):
                for c, i in enumerate(range(i0, i1 + 1)):
                    o = seg[min(i, n - 2)] if smooth else seg[i0]
                    if smooth and 0 < i < n - 1:
                        o = unit(seg[i - 1] + seg[i])
                    for q in (e, e + 1):
                        P.append(path[i] + miter[i] * prof[q, 0] + UP * prof[q, 1])
                        Nn.append(unit(o * pn[e, 0] + UP * pn[e, 1]))
                        uvs.append((dist[i] + uv0[0], pl[q] + uv0[1]))
                        Ls.append((dist[i] - dist[i0], pl[q]))
                        Ms.append(M[q])
                    if i > i0:
                        b = len(P) - 4
                        F += [(b, b + 2, b + 3), (b, b + 3, b + 1)]
            F = np.array(F)
            # outer face must look outwards: check one triangle against its normal
            t = np.array(P)[F[0]]
            g = np.cross(t[1] - t[0], t[2] - t[0])
            if g @ Nn[F[0][0]] < 0:
                F = F[:, ::-1]
            ch = s.atlas.chart(dist[i1] - dist[i0], pl[-1], dens) if s.atlas and lm else -1
            s.add(chunk, mat, P, Nn, F, uvs, tint, Ms, Ls, ch)
            i0 = i1
        if caps:
            for i, t in ((0, -d[0]), (n - 1, d[-1])):
                if mitre[0 if i == 0 else 1]:
                    continue
                o = seg[0] if i == 0 else seg[-1]
                P = path[i] + prof[:, :1] * o + prof[:, 1:] * UP
                c = P.mean(0)
                Q = np.vstack([P, c])
                F = [(q, (q + 1) % k, k) for q in range(k)]
                g = np.cross(Q[F[0][1]] - Q[F[0][0]], Q[k] - Q[F[0][0]])
                L = np.vstack([prof, prof.mean(0)])
                if g @ t < 0:
                    F = [f[::-1] for f in F]
                area = Polygon(prof)
                if (
                    area.is_valid and area.area > 1e-7
                ):  # the profile of a cornice is hollow: a fan from its middle turns some of its slices inside out
                    from .ground import earclip

                    L, F = earclip(area)
                    L = np.asarray(L, float)
                    Q = path[i] + L[:, :1] * o + L[:, 1:] * UP
                    F = [f if np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]]) @ t > 0 else f[::-1] for f in F]
                lo = prof.min(0)
                L = L - lo
                ch = s.atlas.chart(*(prof.max(0) - lo), dens) if s.atlas and lm else -1
                s.add(chunk, mat, Q, t, F, L, tint, M[0], L, ch)

    def tube(s, chunk, mat, path, r, n=6, tint=(1, 1, 1), mask=(0, 0, 0, 0)):
        path = np.asarray(path, float)
        P, Nn, uvs, F = [], [], [], []
        dist = 0
        for i, p in enumerate(path):
            t = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
            a = unit(np.cross(t, UP if abs(t[1]) < 0.95 else v3(1, 0, 0)))
            b = np.cross(t, a)
            dist += np.linalg.norm(p - path[i - 1]) if i else 0
            for j in range(n + 1):
                w = 2 * np.pi * j / n
                o = a * np.cos(w) + b * np.sin(w)
                P.append(p + o * r)
                Nn.append(o)
                uvs.append((r * w, dist))
            if i:
                for j in range(n):
                    q = (i - 1) * (n + 1) + j
                    F += [(q, q + 1, q + n + 2), (q, q + n + 2, q + n + 1)]
        t = np.array(P)[list(F[0])]
        if np.cross(t[1] - t[0], t[2] - t[0]) @ Nn[0] < 0:
            F = [f[::-1] for f in F]
        s.add(chunk, mat, P, Nn, F, uvs, tint, mask)
