"""Wheels and brakes. Everything is built around the axle at the origin, X is the axle."""

import math
import numpy as np
from kernel import *


def tyre(R, W, rim, pitches, rear=False):
    """Carcass from a splined profile; tread grooves are cut and have walls and a floor."""
    H = R - rim
    half = [
        (rim + 0.001, 0.36 * W),
        (rim + 0.16 * H, 0.455 * W),
        (rim + 0.42 * H, 0.5 * W),
        (rim + 0.66 * H, 0.465 * W),
        (rim + 0.845 * H, 0.345 * W),
        (rim + 0.96 * H, 0.17 * W),
        (R, 0),
    ]
    prof = np.array([(r, x) for r, x in half] + [(r, -x) for r, x in half[-2::-1]])
    t = chord(prof)

    def f(u, v):
        u, v = np.broadcast_arrays(u, v)
        q = spline_eval(t, prof, v.ravel()).reshape(v.shape + (2,))
        a = u * 2 * math.pi
        return np.stack([q[..., 1], q[..., 0] * np.cos(a), q[..., 0] * np.sin(a)], -1)

    S = Surf(f, lambda p: np.array([p[0], p[1], p[2]]), wrap=True)
    vv = np.linspace(0, 1, 400)
    X = f(np.zeros(400), vv)[:, 0]
    v_at = lambda x: np.interp(-x, -X, vv)  # x falls as v grows
    n = 72 if LEVEL[0] == 0 else (40 if LEVEL[0] == 1 else 18)
    xs = 0.455 * W  # tread ends here
    res = []
    if LEVEL[0]:
        k = 13 if LEVEL[0] == 1 else 7
        return [grid(S, "rubber", np.linspace(0, 1, n + 1), np.linspace(0, 1, k))]
    side = np.linspace(0, float(v_at(xs)), 6)
    res += [
        grid(S, "rubber", np.linspace(0, 1, pitches * 3 + 1), side),
        grid(S, "rubber", np.linspace(0, 1, pitches * 3 + 1), 1 - side[::-1]),
    ]
    # one pitch of one side, leaning back towards the shoulder; the other side is staggered by half a pitch
    p = 1 / pitches
    lean = 1.35 * p
    skew = lambda x: lean * (np.abs(x) / xs) ** 1.25
    dep = 0.0042 if rear else 0.0048

    def cell(sg):
        xl = np.linspace(0, xs, 7)
        to = lambda a, x: np.stack([a + skew(x), x], 1)
        left, right = to(np.zeros(7), xl), to(np.full(7, p), xl)
        top = to(np.linspace(0, p, 4), np.full(4, xs))[1:-1]
        bot = to(np.linspace(0, p, 4), np.zeros(4))[1:-1]
        outer = np.vstack([left, top, right[::-1], bot[::-1]])

        def groove(a, x0, x1, w0, w1):
            m = 6
            x = np.linspace(x0, x1, m)
            w = np.linspace(w0, w1, m) / (2 * math.pi * R)
            return np.vstack([to(a - w / 2, x), to(a + w / 2, x)[::-1]])

        hs = [groove(p * 0.30, 0.10 * W, 0.43 * W, 0.0025, 0.0062), groove(p * 0.78, 0.245 * W, 0.42 * W, 0.0025, 0.005)]
        if rear:
            hs[0] = groove(p * 0.30, 0.055 * W, 0.43 * W, 0.002, 0.0066)
        sc = np.array([2 * math.pi * R, 1.0])
        uvof = lambda q: (q[:, 0], v_at(q[:, 1] * sg))
        Xp, tri, *_ = cdt(outer * sc, [h * sc for h in hs], np.array([(a * p + skew(x), x) for x in xl[1:-1] for a in (0.55,)]) * sc)
        q = Xp / sc
        P, N, *_ = S.frame(*uvof(q))
        out = [Chunk(P, N, tri, Xp, "rubber")]
        for h in hs:
            P, N, *_ = S.frame(*uvof(h))
            m = len(h)
            T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
            o = unit(np.cross(T, N))
            c = P.mean(0)
            o = np.where(((c - P) * o).sum(1, keepdims=True) < 0, -o, o)
            D = P - N * dep + o * 0.0004
            out.append(
                quads(np.stack([np.vstack([P, P[:1]]), np.vstack([D, D[:1]])], 1), np.stack([np.vstack([o, o[:1]])] * 2, 1), "rubber")
            )
            _, tr, *_ = cdt(h * sc, [], np.zeros((0, 2)))
            out.append(Chunk(D, N, tr, h * sc, "rubber"))
        return out

    for sg, sh in ((1, 0), (-1, 0.5)):
        c = cell(sg)
        for i in range(pitches):
            res += xf(c, rot("x", 360 * (i + sh) * p))
    return res


def rim(R, W, mat, hub_w=0.05, spokes=5, spread=15.5, style="y", rear=False):
    """Cast wheel: barrel with lips, twin spokes, hub."""
    w = W * 0.36
    prof = [
        (R + 0.001, -w),
        (R + 0.004, -w - 0.004, 0.002),
        (R - 0.004, -w - 0.006, 0.003),
        (R - 0.010, -w + 0.004, 0.004),
        (R - 0.017, -w + 0.014, 0.006),
        (R - 0.020, 0, 0.02),
        (R - 0.017, w - 0.014, 0.006),
        (R - 0.010, w - 0.004, 0.004),
        (R - 0.004, w + 0.006, 0.003),
        (R + 0.004, w + 0.004, 0.002),
        (R + 0.001, w),
    ]
    inner = lathe(prof[::-1], mat, n={0: 50, 1: 30, 2: 16}[LEVEL[0]])
    if LEVEL[0] == 2:
        inner = lathe([(R, w), (R - 0.016, w * 0.6), (R - 0.016, -w * 0.6), (R, -w)], mat, n=18)
    res = inner
    r0, r1 = (0.040, R - 0.016)
    for i in range(spokes):
        for sg in (-1, 1):
            a0, a1 = sg * (8 if style == "y" else 9), sg * spread
            st = []
            fat = 1.0 if style == "y" else 1.55
            for t, wd, dp in (
                (0, 0.021, 0.040),
                (0.12, 0.0165, 0.036),
                (0.45, 0.0125, 0.026),
                (0.8, 0.0125, 0.022),
                (0.95, 0.0165, 0.024),
                (1, 0.023, 0.028),
            ):
                r = r0 + (r1 - r0) * t
                a = math.radians(a0 + (a1 - a0) * t**0.8)
                er, et = np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)])
                c = er * r
                b = 0.0045
                e = np.array([1.0, 0, 0])
                st.append([tuple(c + et * s * fat * wd / 2 + e * d * dp / 2) + (b,) for s, d in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
            S = loft(st, lambda p, c=np.mean([q[:3] for q in st[2] + st[3]], 0): p - c, closed=True)
            nu, nv = {0: (12, 5), 1: (8, 3), 2: (4, 1)}[LEVEL[0]]
            res += xf([grid(S, mat, np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))], rot("x", i * 360 / spokes + 90))
    h = hub_w / 2
    res += lathe(
        [
            (0, -h - 0.004),
            (0.026, -h - 0.004),
            (0.030, -h, 0.003),
            (0.046, -h + 0.008, 0.008),
            (0.050, -0.012, 0.006),
            (0.050, 0.012, 0.006),
            (0.046, h - 0.008, 0.008),
            (0.030, h, 0.003),
            (0.026, h + 0.004),
            (0, h + 0.004),
        ],
        mat,
        n=24 if LEVEL[0] == 0 else 14 if LEVEL[0] == 1 else 8,
    )
    if LEVEL[0] == 0:  # valve
        a = math.radians(24)
        er = np.array([0, math.cos(a), math.sin(a)])
        c = er * (R - 0.017)
        res += tube(
            [c, c - er * 0.012, c - er * 0.02 + np.array([0.004, 0, 0]), c - er * 0.034 + np.array([0.012, 0, 0])], 0.0035, "rubber", n=8
        )
        c2 = c - er * 0.034 + np.array([0.012, 0, 0])
        res += tube([c2, c2 - er * 0.008 + np.array([0.004, 0, 0])], 0.0042, "metal_brushed", n=8, smooth=False)
    return res


def disc(R, x, mat="metal_disc", waves=10, slots=10, inner=0.062):
    a = np.linspace(0, 2 * math.pi, 100, endpoint=False)
    w = R - 0.0045 * (0.5 + 0.5 * np.sign(np.sin(a * waves)) * np.abs(np.sin(a * waves)) ** 0.5)
    o = np.stack([w * np.cos(a), w * np.sin(a)], 1)
    if LEVEL[0]:
        return lathe(
            [(inner, x - 0.0018), (R, x - 0.0018), (R, x + 0.0018), (inner, x + 0.0018), (inner, x - 0.0018)],
            mat,
            n=24 if LEVEL[0] == 1 else 12,
        )
    hs = [ellipse(0, 0, inner, n=40)]
    for i in range(slots):
        for k, (r0, r1, dt) in enumerate(((R * 0.70, R * 0.92, 0), (R * 0.74, R * 0.88, 18))):
            t = math.radians(i * 360 / slots + dt)
            tw = math.radians(13)
            p0, p1 = np.array([r0 * math.cos(t), r0 * math.sin(t)]), np.array([r1 * math.cos(t + tw), r1 * math.sin(t + tw)])
            d = unit(p1 - p0)
            nn = np.array([-d[1], d[0]])
            q = 0.0031
            b = np.linspace(-math.pi / 2, math.pi / 2, 4)
            hs.append(
                np.vstack(
                    [[p1 + q * (d * math.cos(z) + nn * math.sin(z)) for z in b], [p0 - q * (d * math.cos(z) + nn * math.sin(z)) for z in b]]
                )
            )
    return extrude(o, x - 0.0018, x + 0.0018, mat, holes=hs, r=0, ds=0.05)


def caliper(mat="metal_dark", w=0.075, h=0.046, d=0.050):
    """Floating two-piston caliper, wheel disc passing through its middle (x = 0). Radial direction is +Y."""
    lp = poly_r(
        [
            (-w / 2, -h * 0.45, 0.008),
            (w / 2, -h * 0.45, 0.008),
            (w / 2 + 0.004, h * 0.1, 0.012),
            (w * 0.30, h * 0.55, 0.012),
            (-w * 0.30, h * 0.55, 0.012),
            (-w / 2 - 0.004, h * 0.1, 0.012),
        ]
    )
    res = extrude(lp, 0.004, d / 2, mat, r=0.004, r0=0.001) + extrude(lp, 0.004, d * 0.42, mat, r=0.004, r0=0.001, R=np.diag([-1.0, 1, 1]))
    res += extrude(
        poly_r([(-w * 0.28, h * 0.30, 0.004), (w * 0.28, h * 0.30, 0.004), (w * 0.28, h * 0.58, 0.006), (-w * 0.28, h * 0.58, 0.006)]),
        -0.012,
        0.012,
        mat,
        r=0.002,
    )
    for s in (-1, 1):
        res += lathe(
            [(0.0135, 0), (0.0135, 0.004, 0.001), (0.009, 0.004), (0.009, 0.0025), (0, 0.0025)], mat, c=(d / 2, -0.002, s * w * 0.22), n=18
        )
        res += bolt((d / 2, h * 0.33, s * w * 0.34), (1, 0, 0), "metal_brushed", r=0.0042)
    res += lathe(
        [(0.0045, 0), (0.0045, 0.008), (0.0030, 0.009), (0.0030, 0.016), (0, 0.016)],
        "rubber",
        axis=(0.3, 1, 0),
        c=(d * 0.25, h * 0.5, 0),
        n=8,
    )
    return res
