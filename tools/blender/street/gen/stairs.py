"""A hill of steps against a wall, open on three sides. Light is measured on a plain slope that lies under the edges of the
steps, and every stone reads it where it stands. Measured stone by stone, a riser was one texel high: no two of them agreed,
and from the road the stair looked like a wall of broken bricks."""

import numpy as np
from .mesh import LENT, UP, unit


def stairs(S, ch, o, m, foot, top, face, half, back, hole, rng, steps=14, run=0.40, out=1.9, tint=(0.74, 0.70, 0.61)):
    """Against the wall `o`, around `m` along it. The top step is `half` wide to each side and stands `out` in front of `face`;
    its floor goes in between the pillars, `hole` to each side, as far as `back`."""
    n, bag, z1, E = steps, S.bag, face + out, (steps - 1) * run
    rise, slope = (top - foot) / n, np.hypot(run, (top - foot) / n)
    NOSE = 0.012
    at = lambda u, y, z: o.at(m + u, y, z)
    chart = lambda w, h: bag.atlas.chart(w, h, 5) if bag.atlas else -1

    def piece(P, N, uv, tone, L, c):
        P, N = np.array(P), np.asarray(N, float)
        F = [(0, 1, 2), (0, 2, 3)] if np.cross(P[1] - P[0], P[2] - P[0]) @ N > 0 else [(0, 2, 1), (0, 3, 2)]
        bag.add(ch, "cement", P, N, F, uv, [(*(np.array(tint) * k), 0.3) for k in tone], (0, 0.1, 0, 0), L, c)

    # a side is a way of walking along it, `a`, and of going out, `e`: 0 at the edge of the top step, E at the foot
    for N, first, last, p in (
        (o.N, lambda e: -half - e, lambda e: half + e, lambda a, y, e: at(a, y, z1 + e)),
        (o.U, lambda e: 0, lambda e: z1 + e, lambda a, y, e: at(half + e, y, a)),
        (-o.U, lambda e: 0, lambda e: z1 + e, lambda a, y, e: at(-half - e, y, a)),
    ):
        zero, t = first(E), lambda e: (E - min(e, E)) / run * slope
        c = chart(last(E) - zero, slope * (n - 1))
        lent = c + LENT if c >= 0 else -1
        own = 1 if N is o.N else 0

        def band(e0, y0, e1, y1, N, k0, k1, u, c, sink=0.0):  # from one line along the side to another
            q = [(first(e0), y0, e0), (last(e0), y0, e0), (last(e1), y1, e1), (first(e1), y1, e1)]
            h = 0 if abs(y1 - y0) > 1e-6 else 1
            piece(
                [p(*v) - np.asarray(N) * sink for v in q],
                N,
                [(a + u, (y, e)[h]) for a, y, e in q],
                (k0, k0, k1, k1),
                [(a - zero, t(e)) for a, y, e in q],
                c,
            )

        band(E, foot, 0, foot + E / run * rise, unit(N * rise + UP * run), 0.8, 0.8, 0, c, 0.02)
        for k in range(n):
            e, y, g, u = (n - 1 - k) * run, foot + k * rise, rng.uniform(0.975, 1.025), rng.uniform(0, 9)
            # what is trodden on is pale, what is kicked looks at half of the sky, and under the edge there is a line of shade. Not too much of each: from across the square they are a pixel high, and strong lines break into dashes
            band(e, y, e, y + rise - 0.055, N, 0.52 * g, 0.66 * g, u, lent)
            band(e, y + rise - 0.055, e, y + rise - 0.035, N, 0.42, 0.42, u, lent)
            band(e + NOSE, y + rise - 0.035, e + NOSE, y + rise, unit(N + UP * 0.6), 0.88 * g, 0.94 * g, u, lent)
            if k < n - 1:
                band(e + NOSE, y + rise, e - run, y + rise, UP, g, 0.74 * g, u, lent)
    # the floor of the porch, and nothing of it inside the wall: what is measured in there is black
    c = chart(2 * half + 0.1, z1 - back + 0.1)
    for A, z, zz in ((hole, back, face), (half + NOSE, face, z1 + NOSE)):
        q = [(-A, z), (A, z), (A, zz), (-A, zz)]
        piece([at(a, top, v) for a, v in q], UP, q, (1, 1, 1, 1), [(a + half + 0.05, v - back) for a, v in q], c)
