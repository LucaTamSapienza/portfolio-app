"""The side of a palazzo that was never meant to be seen: the house next door was never built, or came down. No cornices, no
rows of windows: old plaster, a few small openings for the stairs, a flue, a gas pipe. Somebody painted a cat on it, and two
windows wider than the others are her eyes (tools/mural/giant.py draws her, src/play/giant.ts opens them)."""
import numpy as np
from .mesh import UP, hexrgb
from . import parts as K

EYES, WIDE, HIGH = ((5.95, 14.0), (11.85, 14.0)), 2.7, 1.8      # the same numbers as in giant.py

def side(S, o, T, rng):
    """`o` is the wall, u goes right as seen from the street; `T` is where the roof starts."""
    g = min(o.g0, o.g1); y0 = g - .5; o.tint = (.71, .66, .575); o.age = .86; ink = (.10, .10, .11, .4)
    for u, y in EYES: o.holes.append((u - WIDE / 2, u + WIDE / 2, g + y - HIGH / 2, g + y + HIGH / 2, .3, ink))
    for u, y, w, h, st in ((1.75, 18.1, .55, .8, "bars"), (1.6, 10.3, .55, .8, "bars"), (17.55, 19.2, .6, .9, "roll:0.4"), (15.4, 1.6, .9, .7, "bars")): o.hole(u, g + y, w, h, .24); o.part(f"win_stair{w}", K.window(w, h, st), u, g + y, 0, "#6d675c")
    c = S.bag.atlas.chart; made = []; S.bag.atlas.chart = lambda *a: (made.append(c(*a)), made[-1])[1]
    o.skin(y0, T, "plaster", foot=True, cap=True, dens=8); S.bag.atlas.chart = c      # the first chart is the wall itself: whoever hangs something there wants its light
    S.faces.setdefault("giant", []).append(dict(o=[float(v) for v in o.at(0, 0)], u=[float(v) for v in o.U], n=[float(v) for v in o.N], width=float(o.w), height=float(T - y0 - .5), ground=g, slope=0.0, chart=made[0]))
    o.band(T - .02, [(0, 0), (.09, .01), (.09, .14), (-.25, .2)], col="#a79c88", mask=(.5, 0, .5, 0), dens=4); o.band(y0, [(.05, 0), (.05, 1.35), (.02, 1.42), (0, 1.43)], mat="cement", col=(.60, .57, .52), mask=(0, .8, 0, 0), dens=6)
    # what the tenants added: a flue in steel that passes the roof, the gas in yellow, a drain
    P = lambda pts, r, col, n=8, **k: S.bag.tube(o.ch, "prop", [o.at(*p) for p in pts], r, n, tint=(*hexrgb(col), .5), mask=(.55, k.get("metal", 0), 0, .5))
    P([(18.45, g + 2.6, .02), (18.45, g + 2.6, .2), (18.45, T + 1.7, .2)], .13, "#a9a69d", 9, metal=.5); [o.box(18.45, y, .12, .34, .05, .24, "sill", "#7d7a72", bevel=0) for y in np.arange(g + 4, T, 3.3)]
    P([(.42, g + .3, .05), (.42, g + 19.6, .05), (.9, g + 19.9, .05)], .022, "#b9a23e", 5); P([(.75, g, .06), (.75, T - .4, .06)], .055, "#8d7f6c", 6)
    S.tags(o, g + .1, o.w, [], rng, 1.6)
