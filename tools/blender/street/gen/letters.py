"""Capitals as the architects of the thirties drew them: one stroke of one thickness, round letters perfectly round.
Drawn here, letter by letter, so that no typeface has to come along."""
import numpy as np
from shapely.geometry import LineString
from shapely.ops import unary_union
from .ground import earclip
from .mesh import UP, LENT

def arc(cx, cy, rx, ry, a, b, n=18): t = np.radians(np.linspace(a, b, n)); return list(zip(cx + rx * np.cos(t), cy + ry * np.sin(t)))
V_ = [(0, 1), (.36, 0), (.72, 1)]
# strokes in a cell one unit high, and how wide the letter is
LETTERS = {
    "A": ([[(0, 0), (.36, 1), (.72, 0)], [(.13, .32), (.59, .32)]], .72), "B": ([[(0, 0), (0, 1)], [(0, 1)] + arc(.22, .765, .235, .235, 90, -90) + [(0, .53)], [(0, .53)] + arc(.24, .265, .265, .265, 90, -90) + [(0, 0)]], .5),
    "C": ([arc(.5, .5, .5, .5, 48, 312, 36)], .84), "D": ([[(0, 0), (0, 1)], [(0, 1)] + arc(.2, .5, .5, .5, 90, -90, 26) + [(0, 0)]], .7), "E": ([[(.46, 1), (0, 1), (0, 0), (.46, 0)], [(0, .52), (.4, .52)]], .46), "F": ([[(.46, 1), (0, 1), (0, 0)], [(0, .52), (.4, .52)]], .46),
    "I": ([[(0, 0), (0, 1)]], 0), "L": ([[(0, 1), (0, 0), (.44, 0)]], .44), "M": ([[(0, 0), (.08, 1), (.44, .12), (.80, 1), (.88, 0)]], .88), "N": ([[(0, 0), (0, 1), (.66, 0), (.66, 1)]], .66), "O": ([arc(.5, .5, .5, .5, 0, 360, 44)], 1.0),
    "P": ([[(0, 0), (0, 1)], [(0, 1)] + arc(.22, .74, .26, .26, 90, -90) + [(0, .48)]], .48), "R": ([[(0, 0), (0, 1)], [(0, 1)] + arc(.22, .74, .26, .26, 90, -90) + [(0, .48)], [(.22, .48), (.52, 0)]], .52),
    "S": ([arc(.27, .745, .225, .255, 25, 270) + arc(.27, .245, .255, .245, 90, -150)], .53), "T": ([[(0, 1), (.62, 1)], [(.31, 1), (.31, 0)]], .62), "U": ([[(0, 1), (0, .3)] + arc(.3, .3, .3, .3, 180, 360, 20) + [(.6, 1)]], .6), "V": ([V_], .72), "X": ([[(0, 0), (.62, 1)], [(0, 1), (.62, 0)]], .62),
}
THICK, GAP, SPACE = .115, .24, .62

def measure(text, gap=GAP): return sum((LETTERS[c][1] + gap) if c != " " else SPACE for c in text) - gap
def write(bag, chunk, text, at, U, N, h, deep=.07, off=.03, tint=(.17, .125, .07, .5), mask=(.42, .75, 0, .35), dens=7, thick=THICK, gap=GAP, shadow=None, lend=None):
    """Raised letters centred on `at`, `h` metres tall, reading along U and standing out along N.
    `lend`: (chart of the wall, where `at` is on it). A stroke thinner than a texel cannot hold a light of its own, and one letter in four came out dark: it borrows the one of the wall."""
    x = -measure(text, gap) / 2
    for c in text:
        if c == " ": x += SPACE; continue
        strokes, w = LETTERS[c]; g = unary_union([LineString(s).buffer(thick / 2, cap_style="flat", join_style="mitre", mitre_limit=2.5) for s in strokes]).simplify(.002)
        for p in getattr(g, "geoms", [g]):
            q, F = earclip(p); a = q[F[:, 0]], q[F[:, 1]], q[F[:, 2]]; turn = (a[1][:, 0] - a[0][:, 0]) * (a[2][:, 1] - a[0][:, 1]) - (a[1][:, 1] - a[0][:, 1]) * (a[2][:, 0] - a[0][:, 0]); F = np.where((turn < 0)[:, None], F[:, ::-1], F)
            to = lambda v, o: np.asarray(at) + np.outer((v[:, 0] + x) * h, U) + np.outer((v[:, 1] - .5) * h, UP) + np.asarray(N) * o; chart = bag.atlas.chart(w * h + .3, h + .3, dens) if lend is None else lend[0] + LENT; L = (lambda v: np.asarray(v) * h + .15) if lend is None else (lambda v, x=x: (np.asarray(v, float) + (x, -.5)) * h + lend[1])
            bag.add(chunk, "prop", to(q, off + deep), N, F, q * h, tint, mask, L(q), chart)
            if shadow is not None: bag.add("rich_" + chunk, "prop", to(q, .004) + UP * deep * 1.15, N, F, q * h, shadow, mask, L(q), chart + LENT if lend is None else chart)      # light from below: finer than the lightmap can hold, and than a phone needs
            for i, ring in enumerate([p.exterior, *p.interiors]):
                r = np.array(ring.coords); sign = (1 if ring.is_ccw else -1) * (1 if i == 0 else -1)      # asked by position: shapely makes a new object every time, and `is` was never true
                for s, e in zip(r[:-1], r[1:]):
                    d = e - s; l = np.linalg.norm(d); n = np.array([d[1], -d[0]]) / l * sign if l > 1e-6 else None
                    if n is None: continue
                    P = np.concatenate([to(np.array([s, e]), off + deep), to(np.array([e, s]), off)]); out = U * n[0] + UP * n[1]; f = [(0, 1, 2), (0, 2, 3)]; f = f if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), out) > 0 else [t[::-1] for t in f]
                    k = 1 - .45 * n[1] if shadow is not None else 1 + .3 * n[1]      # they read the light of the face in front, which cannot know that one side looks at the lamps and the other away from them
                    bag.add(chunk, "prop", P, out, f, [(0, 0), (l * h, 0), (l * h, deep), (0, deep)], (*(np.array(tint[:3]) * k), *tint[3:]), mask, L(np.array([s, e, e, s])), chart)
        x += w + gap
