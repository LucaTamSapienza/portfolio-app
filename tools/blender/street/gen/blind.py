"""The side of a palazzo that was never meant to be seen: the house next door was never built, or came down. No cornices, no
rows of windows: old plaster, a few small openings for the stairs, a flue, a gas pipe. Somebody painted a cat on it, and two
windows wider than the others are her eyes (tools/mural/giant.py draws her, src/play/giant.ts opens them)."""

import numpy as np
from .mesh import UP, hexrgb
from . import parts as K

GAS = "#a18c58"  # yellow once

EYES, WIDE, HIGH = ((5.95, 14.0), (11.85, 14.0)), 2.7, 1.8  # the same numbers as in giant.py


def side(S, o, T, rng):
    """`o` is the wall, u goes right as seen from the street; `T` is where the roof starts."""
    g = min(o.g0, o.g1)
    y0 = g - 0.5
    o.tint = (0.71, 0.66, 0.575)
    o.age = 0.86
    ink = (0.10, 0.10, 0.11, 0.4)
    for u, y in EYES:
        o.holes.append((u - WIDE / 2, u + WIDE / 2, g + y - HIGH / 2, g + y + HIGH / 2, 0.3, ink))
    for u, y, w, h, st in (
        (1.75, 18.1, 0.55, 0.8, "bars"),
        (1.6, 10.3, 0.55, 0.8, "bars"),
        (17.55, 19.2, 0.6, 0.9, "roll:0.4"),
        (15.4, 1.6, 0.9, 0.7, "bars"),
    ):
        o.hole(u, g + y, w, h, 0.24)
        o.part(f"win_stair{w}", K.window(w, h, st), u, g + y, 0, "#6d675c")
    c = S.bag.atlas.chart
    made = []
    S.bag.atlas.chart = lambda *a: (made.append(c(*a)), made[-1])[1]
    o.skin(y0, T, "plaster", foot=True, cap=True, dens=8)
    S.bag.atlas.chart = c  # the first chart is the wall itself: whoever hangs something there wants its light
    S.faces.setdefault("giant", []).append(
        dict(
            o=[float(v) for v in o.at(0, 0)],
            u=[float(v) for v in o.U],
            n=[float(v) for v in o.N],
            width=float(o.w),
            height=float(T - y0 - 0.5),
            ground=g,
            slope=0.0,
            chart=made[0],
        )
    )
    o.band(T - 0.02, [(0, 0), (0.09, 0.01), (0.09, 0.14), (-0.25, 0.2)], col="#a79c88", mask=(0.5, 0, 0.5, 0), dens=4)
    o.band(y0, [(0.05, 0), (0.05, 1.35), (0.02, 1.42), (0, 1.43)], mat="cement", col=(0.60, 0.57, 0.52), mask=(0, 0.8, 0, 0), dens=6)
    # what the tenants added: a flue in steel that passes the roof, the gas in yellow, a drain
    P = lambda pts, r, col, n=8, **k: S.bag.tube(
        o.ch, "prop", [o.at(*p) for p in pts], r, n, tint=(*hexrgb(col), 0.5), mask=(0.55, k.get("metal", 0), 0, 0.5)
    )
    P([(18.45, g + 2.6, 0.02), (18.45, g + 2.6, 0.2), (18.45, T + 1.7, 0.2)], 0.13, "#a9a69d", 9, metal=0.5)
    [o.box(18.45, y, 0.12, 0.34, 0.05, 0.24, "sill", "#7d7a72", bevel=0) for y in np.arange(g + 4, T, 3.3)]
    # the gas: out of its box at the height of a knee, up the wall in brackets, round an elbow and in
    P(
        [
            (0.42, g + 0.95, 0.06),
            (0.42, g + 19.45, 0.06),
            (0.45, g + 19.56, 0.06),
            (0.54, g + 19.60, 0.06),
            (1.05, g + 19.60, 0.06),
            (1.12, g + 19.60, 0.04),
            (1.14, g + 19.60, -0.05),
        ],
        0.015,
        GAS,
        8,
    )
    for y in np.arange(g + 1.35, g + 19, 2.2):
        o.box(0.42, y, 0.032, 0.075, 0.028, 0.07, "sill", "#77736a", bevel=0, faces="udlrf")
    o.box(0.42, g + 0.70, 0.085, 0.36, 0.52, 0.17, "sill", "#8b887c", bevel=0.008)
    o.box(0.42, g + 0.70, 0.173, 0.31, 0.46, 0.012, "sill", "#7f7c71", bevel=0, faces="udlrf")
    [o.box(0.42, g + 0.80 + 0.035 * k, 0.181, 0.20, 0.010, 0.004, "sill", "#3a3935", bevel=0, faces="uf") for k in range(3)]
    P([(0.75, g, 0.06), (0.75, T - 0.4, 0.06)], 0.055, "#8d7f6c", 6)
    S.tags(o, g + 0.1, o.w, [], rng, 1.6)
