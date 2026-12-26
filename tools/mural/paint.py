"""Paint on a wall. Collects rolled grounds, flat shapes, brush lines, spray and drips, then lays them down in order on any
stretch of the wall at any size. Next to the colour it writes when each drop arrives, which is what the game plays back.

Three pictures come out: `art` (colour, linear), `under` (only the rolled grounds) and `when`:
  red    when the ground arrives, 0 to 1
  green  when the last coat arrives (the same as red where there is only ground)
  blue   how much of the wall is covered"""

import cv2
import numpy as np
import skia
from pen import A, even, normals, rings
from shapely import affinity
from scipy.ndimage import gaussian_filter

LONG, TALL = 106.0, 4.52


def lin(h):
    """A colour written for the screen, as amounts of light."""
    v = np.array([int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32)


srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
step_ = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# Eight pots of paint, and what comes from thinning or mixing two of them.
INK, BONE, BRICK, SAFFRON, PETROL, CELADON, ROSE, NIGHT = (
    "#23262f",
    "#eadfc6",
    "#b8432b",
    "#dd9c30",
    "#1f6468",
    "#96b9a6",
    "#d98d72",
    "#26406a",
)
UMBER, SHADE = "#6d3f2b", "#c9bb9d"


class Bank:
    """Noise that repeats every ten metres, looked up by place, so a shape cut by the edge of a picture goes on in the next."""

    M = 10.24

    def __init__(self, ppm):
        self.w = w = int(round(self.M * ppm))
        r = np.random.default_rng(4)
        f = ppm / 200

        def n(sx, sy, seed):
            a = gaussian_filter(
                np.random.default_rng(seed).standard_normal((w, w)).astype(np.float32), (max(sy * f, 0.4), max(sx * f, 0.4)), mode="wrap"
            )
            return a / a.std()

        self.slow, self.mid, self.grain, self.fine = n(130, 130, 1), n(22, 22, 2), n(2.6, 2.6, 3), n(1.0, 1.0, 4)
        self.roll = n(5, 160, 5) * 0.6 + n(16, 90, 6) * 0.7
        self.pits = self.grain * 0.62 + self.fine * 0.42 + self.mid * 0.32
        del r

    def at(self, k, x, y, w, h, shift=0):
        f = getattr(self, k)
        return f[np.ix_((np.arange(y, y + h) + shift * 37) % self.w, (np.arange(x, x + w) + shift * 91) % self.w)]


def bristles(seed=3):
    """One long brush mark: across the hairs, along the stroke. High where the brush leaves a lot of paint."""
    r = np.random.default_rng(seed)
    a = gaussian_filter(r.standard_normal((64, 2048)), (1.1, 130), mode="wrap")
    b = gaussian_filter(r.standard_normal((64, 2048)), (0.7, 22), mode="wrap")
    a = a / a.std() * 0.75 + b / b.std() * 0.45
    return np.clip(0.5 + a * 0.2, 0, 1).astype(np.float32)


class Wall:
    """Scenes are drawn in metres of ride. The wall is on the right of whoever rides, so what comes later is on the left of the
    picture: with `flip` on, everything is mirrored on its way to the wall. Writing turns it off."""

    def __init__(self, long=LONG, tall=TALL):
        self.jobs = []
        self.kept = []
        self.n = 0
        self.flip = True
        self.long, self.tall = long, tall

    def _add(self, kind, **k):
        self.n += 1
        if self.flip:
            if "shape" in k:
                k["shape"] = affinity.affine_transform(k["shape"], [-1, 0, 0, 1, self.long, 0])
            if "pts" in k:
                k["pts"] = np.c_[self.long - k["pts"][:, 0], k["pts"][:, 1]]
            if k.get("sweep") is not None:
                k["sweep"] = np.pi - k["sweep"]
            if "toward" in k:
                k["toward"] = (-k["toward"][0], k["toward"][1])
                k["turn"] = -k["turn"]
        self.jobs.append((kind, self.n, k))

    def roll(self, shape, colour, when=(0.0, 0.26), dry=0.35, wide=0.62, fade=None):
        """A ground: tall strips of roller."""
        self._add("roll", shape=shape, colour=colour, when=when, dry=dry, wide=wide, fade=fade)

    def fill(self, shape, colour, when=(0.3, 0.46), dry=0.2, rough=1.0, sweep=None, op=1.0):
        """A flat shape, swept in one direction."""
        self._add("fill", shape=shape, colour=colour, when=when, dry=dry, rough=rough, sweep=sweep, op=op)

    def line(self, pts, w=0.05, colour=INK, when=(0.5, 0.66), load=1.0, ends=(0.6, 0.35), shake=1.0):
        """A brush line that starts full and ends dry."""
        self._add("line", pts=A(pts), w=w, colour=colour, when=when, load=load, ends=ends, shake=shake)

    def edge(self, shape, w=0.05, colour=INK, when=(0.5, 0.66), **k):
        """The contour of a shape, in one go, from a point that changes each time."""
        for r in rings(shape):
            r = even(r, 0.02)
            i = (self.n * 977) % len(r)
            r = np.vstack([r[i:], r[1 : i + 1]])
            lap = max(2, int(0.06 / 0.02))
            self.line(np.vstack([r, r[:lap]]), w, colour, when, **k)

    def shape(self, shape, colour, w=0.05, ink=INK, fill=(0.3, 0.46), draw=(0.5, 0.66), **k):
        self.fill(shape, colour, fill, **k)
        self.edge(shape, w, ink, draw)

    def dots(self, shape, colour, pitch=0.09, big=0.036, small=0.0, toward=(0, 1), turn=0.4, when=(0.46, 0.58)):
        """A screen of dots that shrink in one direction, through a stencil."""
        self._add("dots", shape=shape, colour=colour, pitch=pitch, big=big, small=small, toward=toward, turn=turn, when=when)

    def hatch(self, shape, colour=INK, pitch=0.09, w=0.02, turn=0.9, when=(0.56, 0.7)):
        """Quick strokes side by side, cut by the shape."""
        from shapely.geometry import LineString

        c = np.array(shape.centroid.coords[0])
        R = np.hypot(shape.bounds[2] - shape.bounds[0], shape.bounds[3] - shape.bounds[1]) / 2 + 0.05
        d, n = np.array([np.cos(turn), np.sin(turn)]), np.array([-np.sin(turn), np.cos(turn)])
        r = np.random.default_rng(self.n)
        for o in np.arange(-R, R, pitch):
            o += r.normal(0, pitch * 0.09)
            g = LineString([c + n * o - d * R, c + n * o + d * R]).intersection(shape)
            for q in g.geoms if hasattr(g, "geoms") else [g]:
                if q.geom_type == "LineString" and q.length > pitch * 0.5:
                    self.line(even(np.array(q.coords), 0.03), w * r.uniform(0.8, 1.15), colour, when, load=0.8)

    def spray(self, pts, r, colour, when=(0.28, 0.5), op=0.5):
        """A can held at a distance: a soft line with grains around it."""
        self._add("spray", pts=A(pts), r=r, colour=colour, when=when, op=op)

    def lose(self, shape):
        """Paint that came off with the plaster."""
        self._add("lose", shape=shape)

    def keep(self, shape):
        """Words last: whatever is written stays whole, and only the ground around it comes off. A letter with a hole in it is another letter."""
        self.kept.append(affinity.affine_transform(shape, [-1, 0, 0, 1, self.long, 0]) if self.flip else shape)

    def drip(self, x, y, long, colour, w=0.016, when=(0.86, 1.0)):
        s = np.linspace(0, 1, max(4, int(long / 0.03)))
        r = np.random.default_rng(self.n)
        X = x + np.cumsum(r.normal(0, 0.0012, len(s)))
        self.line(np.c_[X, y - s * long], w, colour, when, load=1.3, ends=(1.0, 1.15), shake=0.3)

    # ------------------------------------------------------------------------------------------------------------------
    def render(self, x0, x1, ppm, tall=None):
        """The wall from x0 to x1 metres. `ppm` pixels per metre along; `tall` pixels in height if the picture is stretched."""
        TALL, LONG = self.tall, self.long
        W = int(round((x1 - x0) * ppm))
        H = tall or int(round(TALL * ppm))
        kx, ky = ppm, H / TALL
        bank = Bank(ppm)
        hair = bristles()
        f = ppm / 200
        art = np.empty((H, W, 3), np.float32)
        art[:] = lin("#a89f90")
        under = art.copy()
        cover = np.zeros((H, W), np.float32)
        t1 = np.ones((H, W), np.float32)
        t2 = np.ones((H, W), np.float32)
        px = lambda P: np.c_[(P[:, 0] - x0) * kx, (TALL - P[:, 1]) * ky]
        hair_img = skia.Image.fromarray(
            np.dstack([(hair * 255).astype(np.uint8)] * 3 + [np.full(hair.shape, 255, np.uint8)]).copy(),
            colorType=skia.kRGBA_8888_ColorType,
        )

        def area(P, pad):  # the window of pixels a shape needs
            a, b = px(np.array(P)).min(0) - pad, px(np.array(P)).max(0) + pad
            X0, Y0, X1, Y1 = max(0, int(a[0])), max(0, int(a[1])), min(W, int(b[0]) + 1), min(H, int(b[1]) + 1)
            return (X0, Y0, X1 - X0, Y1 - Y0) if X1 > X0 and Y1 > Y0 else None

        def mask(shape, box):
            X, Y, w, h = box
            s = skia.Surface(w, h)
            path = skia.Path()
            path.setFillType(skia.PathFillType.kEvenOdd)
            for r in rings(shape):
                q = px(r) - [X, Y]
                path.addPoly([skia.Point(float(a), float(b)) for a, b in q], True)
            s.getCanvas().drawPath(path, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
            return s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 3].astype(np.float32) / 255

        def put(box, m, colour, when, op=1.0, ground=False, streak=0.0, shift=0):
            X, Y, w, h = box
            s = np.s_[Y : Y + h, X : X + w]
            ax = X + int(round(x0 * ppm))
            n = lambda k: bank.at(k, ax, Y, w, h, shift)
            c = lin(colour) * np.clip(1 + n("slow") * 0.035 + n("mid") * 0.02 + n("roll") * (0.028 + streak), 0.6, 1.5)[..., None]
            k = (m * op)[..., None]
            art[s] += (c - art[s]) * k
            cover[s] = np.maximum(cover[s], np.minimum(1, cover[s] * (1 - m * op) + m * op))
            on = m * op > 0.3
            t2[s] = np.where(on, when, t2[s])
            if ground:
                under[s] += (c - under[s]) * k
                t1[s] = np.where(on, when, t1[s])

        def worn(m, box, dry, shift, rough=1.0):  # an uneven edge, and pits of the plaster that the paint never reached
            X, Y, w, h = box
            ax = X + int(round(x0 * ppm))
            g = cv2.GaussianBlur(m, (0, 0), max(1.5 * f, 0.5))
            e = bank.at("grain", ax, Y, w, h, shift)
            m = step_(0.34, 0.66, g + e * 0.075 * rough * (g > 0.02) * (g < 0.98))
            p = bank.at("pits", ax, Y, w, h, 0)
            s = bank.at("slow", ax, Y, w, h, shift)
            return m * (1 - step_(2.15, 2.6, p + s * 0.28 + dry * 0.9) * 0.85)

        for kind, i, a in self.jobs:
            r = np.random.default_rng(i * 7919)
            if kind in ("roll", "fill", "dots", "lose"):
                R = rings(a["shape"])
                if not R:
                    continue
                b = area(np.vstack(R), 4)
                if not b:
                    continue
                X, Y, w, h = b
                m = mask(a["shape"], b)
                xs = (np.arange(X, X + w) / kx + x0)[None]
                ys = (TALL - np.arange(Y, Y + h) / ky)[:, None]
                t0, t9 = a.get("when", (0, 1))
                if kind == "lose":
                    cover[Y : Y + h, X : X + w] *= 1 - worn(m, b, 0, i % 50, 3.0)
                    continue
                if kind == "roll":
                    # strips of roller, one up and one down, each a little darker or lighter, with ridges where two of them meet
                    q = xs / a["wide"] + 0.08 * np.sin(ys * 1.7 + i)
                    n = np.floor(q)
                    u = q - n
                    lo, hi = a["shape"].bounds[1], a["shape"].bounds[3]
                    v = np.clip((ys - lo) / max(hi - lo, 0.1), 0, 1)
                    up = (n % 2).astype(bool)
                    jit = np.mod(np.sin(n * 12.9898 + i) * 43758.5453, 1)
                    when = t0 + (t9 - t0) * (np.where(up, 1 - v, v) * 0.62 + jit * 0.38)
                    m = worn(m, b, a["dry"], i % 50, 1.6)
                    tone = 1 + (jit - 0.5) * 0.075 - np.exp(-(((np.minimum(u, 1 - u) * a["wide"]) / 0.012) ** 2)) * 0.05
                    put(b, m, a["colour"], when, ground=True, streak=0.022, shift=i % 50)
                    art[Y : Y + h, X : X + w] *= 1 + (tone - 1)[..., None] * m[..., None]
                elif kind == "fill":
                    d = a["sweep"] if a["sweep"] is not None else np.pi + r.uniform(-0.5, 0.5)
                    q = xs * np.cos(d) + ys * np.sin(d)
                    q = (q - q.min()) / max(np.ptp(q), 1e-6)
                    when = t0 + (t9 - t0) * np.clip(q * 0.8 + 0.1 * np.sin(ys * 23 + i), 0, 1)
                    put(b, worn(m, b, a["dry"], i % 50, a["rough"]), a["colour"], when, a["op"], shift=i % 50)
                else:
                    c, s_ = np.cos(a["turn"]), np.sin(a["turn"])
                    p, q = (xs * c + ys * s_) / a["pitch"], (-xs * s_ + ys * c) / a["pitch"]
                    row = np.floor(q)
                    p = p + (row % 2) * 0.5
                    dx, dy = (p - np.floor(p) - 0.5) * a["pitch"], (q - row - 0.5) * a["pitch"]
                    g = xs * a["toward"][0] + ys * a["toward"][1]
                    P = np.vstack(R) @ np.array(a["toward"], float)
                    g = np.clip((g - P.min()) / max(np.ptp(P), 1e-6), 0, 1)
                    rad = a["big"] + (a["small"] - a["big"]) * g
                    aa = 0.8 / kx
                    dot = np.clip((rad - np.hypot(dx, dy)) / aa + 0.5, 0, 1) * (rad > 0.004)
                    put(
                        b,
                        worn((m * dot).astype(np.float32), b, 0.3, i % 50, 0.6),
                        a["colour"],
                        np.broadcast_to(t0 + (t9 - t0) * g, m.shape),
                        0.95,
                    )
            elif kind == "line":
                P = even(a["pts"], 0.02)
                L = len(P) * 0.02
                k = a["shake"]
                s = np.linspace(0, 1, len(P))
                wob = np.interp(np.arange(len(P)), np.arange(0, len(P) + 14, 14), r.normal(0, 1, len(np.arange(0, len(P) + 14, 14))))
                wid = np.interp(np.arange(len(P)), np.arange(0, len(P) + 22, 22), r.normal(0, 1, len(np.arange(0, len(P) + 22, 22))))
                w0, w1 = a["ends"]
                lead = min(0.35, 0.10 / max(L, 1e-3))
                press = np.interp(s, [0, lead, 1 - min(0.45, 0.22 / max(L, 1e-3)), 1], [w0, 1, 1, w1])
                half = a["w"] / 2 * press * (1 + 0.11 * k * wid)
                N = normals(P)
                P = P + N * (wob * 0.0035 * k * min(1, a["w"] / 0.04))[:, None]
                b = area(np.vstack([P - half.max() * 1.3, P + half.max() * 1.3]), 3)
                if not b:
                    continue
                X, Y, w, h = b
                l, q = px(P + N * (half * 1.12)[:, None]) - [X, Y], px(P - N * (half * 1.12)[:, None]) - [X, Y]
                V = np.empty((len(P) * 2, 2))
                V[::2], V[1::2] = l, q
                along = np.arange(len(P)) * 0.02 * 420 + r.uniform(0, 2048)
                T = np.empty_like(V)
                T[::2], T[1::2] = np.c_[along, np.full(len(P), 1.0)], np.c_[along, np.full(len(P), 63.0)]
                pts = [skia.Point(float(x), float(y)) for x, y in V]
                tex = [skia.Point(float(x), float(y)) for x, y in T]
                load = a["load"] * np.interp(s, [0, 0.55, 1], [1, 0.92, 0.62]) - 0.0
                cols = []
                for t, o in zip(s, load):
                    cols += [
                        skia.Color4f(float(t), float(np.clip(o / 1.5, 0, 1)), 0.0, 1.0).toColor(),
                        skia.Color4f(float(t), float(np.clip(o / 1.5, 0, 1)), 1.0, 1.0).toColor(),
                    ]
                one, two = skia.Surface(w, h), skia.Surface(w, h)
                mode = skia.Vertices.kTriangleStrip_VertexMode
                one.getCanvas().drawVertices(
                    skia.Vertices(mode, pts, tex, None),
                    skia.Paint(
                        Shader=hair_img.makeShader(
                            skia.TileMode.kRepeat, skia.TileMode.kClamp, skia.SamplingOptions(skia.FilterMode.kLinear)
                        )
                    ),
                    skia.BlendMode.kSrcOver,
                )
                two.getCanvas().drawVertices(skia.Vertices(mode, pts, None, cols), skia.Paint(), skia.BlendMode.kDst)
                H1, H2 = (
                    one.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32) / 255,
                    two.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32) / 255,
                )
                inside = H1[..., 3]
                side = np.abs(H2[..., 2] * 2 - 1)
                hp = max(a["w"] / 2 * kx, 0.6)
                edge = np.clip((1 / 1.12 + 0.02 - side) * hp * 1.12 + 0.5, 0, 1)
                full = H2[..., 1] * 1.5
                m = inside * edge * step_(0.0, 0.16, H1[..., 0] + (full - 0.72) * 1.35 - side**4 * 0.12)
                put(
                    b,
                    worn(m, b, 0.25, i % 50, 0.5),
                    a["colour"],
                    a["when"][0] + (a["when"][1] - a["when"][0]) * H2[..., 0],
                    0.97,
                    shift=i % 50,
                )
            elif kind == "spray":
                P = a["pts"]
                b = area(np.vstack([P - a["r"] * 2.2, P + a["r"] * 2.2]), 2)
                if not b:
                    continue
                X, Y, w, h = b
                s = skia.Surface(w, h)
                q = px(P) - [X, Y]
                path = skia.Path()
                path.moveTo(*map(float, q[0]))
                [path.lineTo(*map(float, z)) for z in q[1:]]
                if len(q) == 1:
                    path.lineTo(float(q[0][0]) + 0.1, float(q[0][1]))
                s.getCanvas().drawPath(
                    path,
                    skia.Paint(
                        AntiAlias=True,
                        Color=skia.ColorWHITE,
                        Style=skia.Paint.kStroke_Style,
                        StrokeWidth=a["r"] * kx,
                        StrokeCap=skia.Paint.kRound_Cap,
                    ),
                )
                m = cv2.GaussianBlur(
                    s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 3].astype(np.float32) / 255, (0, 0), a["r"] * 0.42 * kx
                )
                fog = bank.at("fine", X + int(round(x0 * ppm)), Y, w, h, i % 50)
                m = np.clip(m * 0.75 + step_(0.9, 1.5, fog + m * 1.6 - 0.35) * m * 0.7, 0, 1)
                put(b, m, a["colour"], np.full(m.shape, sum(a["when"]) / 2), a["op"])
        # damp climbs from the ground and lifts the paint; under the coping it only thins
        # two coats hold longer than one: the wall comes through the grounds, much less through figures and letters
        coats = cv2.GaussianBlur(((t2 - np.minimum(t1, t2) > 0.05) & (t2 < 1)).astype(np.float32), (0, 0), max(6 * f, 0.6))
        n = lambda k: bank.at(k, int(round(x0 * ppm)), 0, W, H)
        xs = np.arange(W) / kx + x0
        far = n("slow") * 0.7 + (np.interp(xs, np.arange(0, 109, 1.7), np.random.default_rng(77).normal(0, 0.8, 65)))[None]
        Y_ = (TALL - np.arange(H) / ky)[:, None]
        kept = np.zeros((H, W), np.float32)
        for g in self.kept:
            R = rings(g)
            b = area(np.vstack(R), 6) if R else None
            if b:
                X, Y, w, h = b
                kept[Y : Y + h, X : X + w] = np.maximum(kept[Y : Y + h, X : X + w], mask(g.buffer(0.035), b))
        kept = cv2.GaussianBlur(kept, (0, 0), max(1.2 * f, 0.5))
        cover = np.maximum(cover, kept * 0.97)
        cover *= (
            1
            - (1 - kept * 0.97)
            * step_(
                1.7,
                2.5,
                far * 0.8 + n("mid") * 0.5 + n("grain") * 0.26 + np.exp(-Y_ / 0.2) * 1.2 + np.exp(-(TALL - Y_) / 0.12) * 0.5 - coats * 1.5,
            )
            * 0.95
        )
        t1 = np.where(t1 >= 1, t2, np.minimum(t1, t2))
        return dict(art=np.clip(art, 0.021, 0.84), under=np.clip(under, 0.021, 0.84), when=np.dstack([t1, t2, cover]))


def picture(r, wall="#b5ab9b"):
    """How it looks on a plain wall, for the eye."""
    c = r["when"][..., 2:]
    return (srgb(np.clip(r["art"] * c + lin(wall) * (1 - c), 0, 1)) * 255 + 0.5).astype(np.uint8)
