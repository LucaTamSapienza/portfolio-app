"""City buildings: the Umbertine blocks of 1890, the palazzine of the sixties, the travertine of the university.
They share one idea of wall: openings first, then the skin around them, then what sticks out."""
import numpy as np
from shapely.geometry import Point, Polygon
from .mesh import UP, v3, unit, hexrgb
from . import blind, parts as K
from .borgata import SHUTTER, IRON, shade

COLORS = {"ochre": "#c58d4e", "salmon": "#cb8f72", "cream": "#d3bf97", "red": "#a9573f", "grey": "#b3aa9b", "yellow": "#d3ab66", "travertine": "#c9bfa9", "brick": "#a2664c", "white": "#d3ccbd", "pink": "#cb967a"}
STONES = ["#aea48f", "#a69a82", "#b3a88f", "#9f9581"]

class Wall:
    """One side of a building. `at(u, y, o)`: metres to the right, height, metres out of the wall."""
    def __init__(s, S, ch, a, U, w, N, tint, age, uvo, dens):
        s.S, s.ch, s.U, s.w, s.N, s.tint, s.age, s.uvo, s.dens = S, ch, U, w, N, tint, age, uvo, dens; s.O = v3(a[0], 0, a[1]); s.yaw = float(np.arctan2(N[0], N[2])); s.holes = []; s.g0, s.g1 = float(S.plan.y(*a)), float(S.plan.y(*(a + U[[0, 2]] * w)))
    def at(s, u, y, o=0.0): return s.O + s.U * u + UP * y + s.N * o
    def hole(s, u, y, wd, hg, d=.22): s.holes.append((u - wd / 2, u + wd / 2, y, y + hg, d))
    def part(s, name, build, u, y, o=0.0, color="#ffffff", scale=1, seed=None): s.S.parts.place(name, build, s.at(u, y, o), s.yaw, scale, color, float(s.S.rng.random()) if seed is None else seed)
    def box(s, u, y, o, w, h, d, mat="sill", col="#c4bba8", age=.6, bevel=.012, mask=(.2, 0, .2, 0), dens=6, faces="ulrfd"): s.S.bag.box(s.ch, mat, s.at(u, y, o), s.U, UP, s.N, (w, h, d), bevel=bevel, tint=(*(hexrgb(col) if isinstance(col, str) else col), age), mask=mask, dens=dens, faces=faces, uv0=s.uvo)
    def band(s, y, prof, u0=0.0, u1=None, col="#c4bba8", mat="sill", age=.6, mask=(0, 0, 0, 0), dens=6): u1 = s.w if u1 is None else u1; s.S.bag.sweep(s.ch, mat, [s.at(u0, y), s.at(u1, y)], prof, side=s.N, tint=(*(hexrgb(col) if isinstance(col, str) else col), age), mask=mask, dens=dens, caps=True, uv0=s.uvo)
    def skin(s, y0, y1, mat="plaster", tint=None, courses=None, u0=0.0, u1=None, foot=True, cap=True, dens=None, reveal=None):
        """The wall between two heights, cut by its openings. `courses` = (height of a course, depth) cuts horizontal channels in it."""
        u1 = s.w if u1 is None else u1; tint = (*(tint if tint is not None else s.tint), s.age); H = [h for h in s.holes if h[3] > y0 + .01 and h[2] < y1 - .01 and h[1] > u0 and h[0] < u1]; g = max(s.g0, s.g1); dens = max(dens or s.dens, 5 if H else 2); us, vs = {u0, u1}, {y0, y1}
        if foot and y0 < g + .9 < y1: vs.add(g + .9)
        if cap and y1 - .6 > y0: vs.add(y1 - .6)
        for h in H: us |= {h[0], h[1], h[0] - .2, h[1] + .2}; vs |= {h[2], h[3], h[2] - 1.2}
        
        def clean(q, lo, hi): q = sorted(x for x in q if lo - 1e-6 <= x <= hi + 1e-6); return [x for i, x in enumerate(q) if i == 0 or x - q[i - 1] > .004]
        joints = np.arange(y0 + courses[0], y1 - .1, courses[0]) if courses else []; cut = {}
        for y in joints:
            vs = {v for v in vs if abs(v - y) > .03 or any(abs(v - e) < 1e-6 for h in H for e in h[2:4])}
            for dy, dp in ((-.022, 0), (-.010, 1), (.010, 1), (.022, 0)): vs.add(y + dy); cut[round(y + dy, 5)] = (dp, dy)
        us, vs = clean(us, u0, u1), clean(vs, y0, y1); a, b = np.meshgrid(us, vs); a, b = a.ravel(), b.ravel(); nu = len(us); F = []
        for j in range(len(vs) - 1):
            for i in range(nu - 1):
                cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
                if not any(h[0] < cu < h[1] and h[2] < cv < h[3] for h in H): k = j * nu + i; F += [(k, k + 1, k + nu + 1), (k, k + nu + 1, k + nu)]
        if not F: return
        off = np.array([courses[1] * cut.get(round(v, 5), (0, 0))[0] if courses else 0 for v in vs]); tilt = np.array([-np.sign(cut[round(v, 5)][1]) * cut[round(v, 5)][0] if courses and round(v, 5) in cut else 0 for v in vs]); oj, tj = np.repeat(off, nu), np.repeat(tilt, nu); P = s.O + a[:, None] * s.U + (b)[:, None] * UP - oj[:, None] * s.N; Nn = s.N + tj[:, None] * UP * .9; Nn /= np.linalg.norm(Nn, axis=1)[:, None]
        gy = s.g0 + (s.g1 - s.g0) * a / s.w; M = np.zeros((len(a), 4)); M[:, 3] = oj > 0
        for h in H:
            if h[2] > g + .4: M[:, 0] = np.where((a >= h[0] - .03) & (a <= h[1] + .03) & (np.abs(b - h[2]) < .012), 1, M[:, 0])
        if foot: M[:, 1] = np.clip(1 - (b - gy) / .9, 0, 1)
        if cap: M[:, 2] = np.clip(1 - (y1 - b) / .6, 0, 1); M[:, 0] = np.maximum(M[:, 0], M[:, 2] * .35)
        s.S.bag.add(s.ch, mat, P, Nn, F, np.stack([a + s.uvo[0], b + s.uvo[1]], 1), tint, M, np.stack([a - us[0], b - vs[0]], 1), s.S.bag.atlas.chart(us[-1] - us[0], vs[-1] - vs[0], dens))
        for h in H:
            lo, hi = max(h[2], y0), min(h[3], y1); d = h[4]; r = dict(tint=h[5] if len(h) > 5 else tint, dens=8 if dens > 5 else 4, uv0=s.uvo); m = reveal or mat; q = s.S.bag.quad
            q(s.ch, m, s.at(h[0], lo), -s.N, UP, d, hi - lo, **r); q(s.ch, m, s.at(h[1], lo, -d), s.N, UP, d, hi - lo, **r)
            if hi == h[3]: q(s.ch, m, s.at(h[0], hi, -d), s.U, s.N, h[1] - h[0], d, **r)
            if lo == h[2]: q(s.ch, "sill", s.at(h[0], lo), s.U, -s.N, h[1] - h[0], d, tint=(*hexrgb("#b9b09d"), .7), dens=6)

def sides(S, b):
    """Every side seen from outside, and what stands against it: (index, start, direction, width, outward, kind, height of the neighbour)."""
    poly = np.array(b["poly"], float); c = poly.mean(0); k = len(poly); out = []; roads = S.plan.roads.values()
    for i in range(k):
        a, e = poly[i], poly[(i + 1) % k]; U = e - a; w = np.linalg.norm(U); U = U / w; n = np.array([-U[1], U[0]]); m = (a + e) / 2
        if (m - c) @ n < 0: n = -n
        if np.cross(v3(U[0], 0, U[1]), UP) @ v3(n[0], 0, n[1]) < 0: a, e, U = e, a, -U
        by = 0.0; ends = [Point(a + (e - a) * t + n * .7) for t in (.12, .5, .88)]
        for o in S.plan.d["buildings"]:      # a neighbour that hides only a piece of this side does not hide it
            if o is not b and o["floors"] and all(Polygon(o["poly"]).contains(t) for t in ends): by = max(by, o["y"] + .12 + HEIGHT.get(o["style"], lambda f: f * 3.2)(o["floors"]))
        d = min(abs(r.project(m[None])[1][0]) - r.width / 2 for r in roads); kind = "front" if i in b["fronts"] else "party" if by else "side" if d < 12 else "back"; out.append((i, a, v3(U[0], 0, U[1]), w, v3(n[0], 0, n[1]), kind, by))
    return poly, out
HEIGHT = {"umbertino": lambda f: 4.7 + (f - 1) * 3.85, "palazzina": lambda f: f * 3.2 + .6, "rationalist": lambda f: f * 4.1, "rettorato": lambda f: 16.7}

def top(S, ch, poly, y, rng, kind="flat"):
    """Terraces nobody sees from the street, and what shows above the cornice."""
    c = poly.mean(0); P = np.array([v3(p[0], y, p[1]) for p in poly]); F = [(0, i, i + 1) for i in range(1, len(P) - 1)]; g = np.cross(P[1] - P[0], P[2] - P[0]); F = F if g[1] > 0 else [f[::-1] for f in F]; lo, hi = poly.min(0), poly.max(0); S.bag.add(ch, "cement", P, UP, F, poly, (.6, .57, .53, .7), (0, 0, 0, 0), poly - lo, S.bag.atlas.chart(*(hi - lo), 1.5)); q = lambda r=.7: (lambda p: v3(p[0], y, p[1]))(c + (poly[rng.integers(len(poly))] - c) * rng.uniform(.1, r))
    for _ in range(rng.integers(2, 6)): S.parts.place("antenna", K.antenna, q(.92), rng.uniform(0, 6), rng.uniform(1, 1.6))
    for _ in range(rng.integers(1, 4)): S.parts.place("dish", K.dish, q(.92) + UP * .3, 2.4)
    for _ in range(rng.integers(1, 4)): S.parts.place("chimney", K.chimney, q(.9), rng.uniform(0, 3), rng.uniform(1.1, 1.5), "#b9a98e")

def shutters(rng, f): 
    v = [("0", "0"), ("2.95", "2.95"), ("2.7", "3.0"), ("0", "2.9"), ("0.35", "0.2"), ("1.9", "2.6"), ("0.0", "0.35")][rng.choice(7, p=[.36, .22, .12, .07, .11, .06, .06])]; return v[0], v[1]

PAINTS = ["#c7a07a", "#b98a63", "#d8c39c", "#9c6750", "#c8b39e", "#b9a98c", "#d09a66", "#a98b72", "#c9a184", "#b7785a"]
def hue(c, rng):
    """The colour in the plan, as each owner mixed it: no two houses on a street are painted the same."""
    k = rng.uniform(0, .6); q = np.array(hexrgb(c)) * (1 - k) + np.array(hexrgb(rng.choice(PAINTS))) * k; q = q * .72 + q.mean() * np.array([1.04, 1.0, .95]) * .28      # forty years of traffic take the orange out
    return tuple(np.clip(q * rng.uniform(.80, 1.08) + rng.normal(0, .012, 3), .05, .92))
def umbertino(S, b):
    rng = np.random.default_rng(4000 + b["seed"] * 11 + sum(map(ord, b["id"]))); S.rng = rng; poly, W = sides(S, b); ch = S.chunk(b["poly"], 40); n = b["floors"]; fl = max(float(S.plan.y(*p)) for p in poly) + .12; H0, H = 4.7, 3.85; T = fl + H0 + (n - 1) * H; y1 = fl + H0
    tint = hue(COLORS[b.get("color", "ochre")], rng); base = np.array(hexrgb(rng.choice(["#b9ae99", "#c2b190", "#ad9f8b", "#c9b591"]))) if rng.random() < .75 else np.array(tint) * .92; age = float(np.clip(rng.beta(2.6, 2), .2, .95)); stone = rng.choice(STONES); shut = ["#38523c", "#3f5a45", "#4b3a2c", "#54402f", "#2f4a3a", "#5b5142"][rng.integers(6)]; iron = IRON[rng.integers(len(IRON))]; hood = rng.permutation(["ped", "hood", "flat"]); quoin = rng.random() < .6; door = SHUTTER[rng.integers(1, 5)]; ww, pitch = rng.uniform(1.08, 1.2), rng.uniform(2.85, 3.3); ww = round(ww, 1) + .05
    for i, a, U, w, N, kind, by in W:
        o = Wall(S, ch, a, U, w, N, tint, age, rng.uniform(0, 40, 2), 7 if kind in ("front", "side") else 2.5); y0 = min(o.g0, o.g1) - .4
        if i == b.get("blind"): blind.side(S, o, T, rng); continue
        if kind == "party":
            if T + .5 > by + .2: o.skin(by - .3, T + .5, foot=False, tint=shade("#a99f8f", rng))
            continue
        if kind == "back":
            for f in range(n):
                for u in np.arange(1.8, w - 1.2, 3.6): y = fl + (0 if f == 0 else H0 + (f - 1) * H) + 1; o.hole(u, y, 1.0, 1.7); o.part("win_back", K.window(1.0, 1.7, "roll:0.4"), u, y, color=shut)
            o.skin(y0, T + .3); continue
        nb = max(2, round((w - .6) / pitch)); m = (w - (nb - 1) * w / nb) / 2; us = [m + k * w / nb for k in range(nb)]; front = kind == "front"; di = nb // 2 if rng.random() < .6 else rng.integers(1, max(2, nb - 1)); shops = set()
        if front and b.get("shop"):
            free = [k for k in range(nb) if k != di or not b.get("door")]; rng.shuffle(free); shops = set(free[:int(b["shop"])])
        if front and not b.get("shop") and rng.random() < .5: shops = {k for k in rng.permutation(nb)[:1] if k != di}
        # ground floor
        for k, u in enumerate(us):
            if front and k == di and k not in shops: o.hole(u, fl - .1, 1.75, 3.35, .42); o.part("portone", K.portone(1.75, 3.35), u, fl - .1, -.18, door); fine = S.plan.name == "colosseo"; o.part("portal", K.ashlar(1.75, 3.35) if fine else K.surround(1.75, 3.35, "portal"), u, fl - .1, 0, stone); fine and o.part("knobs", K.knobs, u, fl - .1, 0, "#ffffff"); fine or o.box(u, fl - .27, .02, 2.1, .52, .72, col="#a39a87", mask=(.1, .5, 0, 0), faces="ulrf"); o.part("buzzer", K.buzzer, u + 1.32, fl + 1.35, .06); continue
            if k in shops:
                sw = 2.35; st = "shut" if rng.random() < .55 else "half" if rng.random() < .3 else "open"; o.hole(u, fl - .1, sw, 3.0, .34); o.part(f"shop_{st}", K.shop(sw, 3.0, st), u, fl - .1, 0, rng.choice(["#8a8d8a", "#6d7a72", "#7a6a58", "#5f6d78", "#8f8a80"])); o.part("shopframe", K.surround(sw, 3.0, "shop"), u, fl - .1, 0, stone); o.box(u, fl - .33, -.10, sw + .06, .5, .42, col="#9c9482", mask=(.1, .5, 0, 0), faces="ulrf"); S.shop(o, u, fl - .1, sw, 3.0, st, rng, bool(b.get("pharmacy")) and k == min(shops)); continue
            o.hole(u, fl + 1.55, 1.0, 1.65); o.part("win_g", K.window(1.0, 1.65, "bars"), u, fl + 1.55, 0, iron); o.part("sur_g", K.surround(1.0, 1.65, "flat"), u, fl + 1.55, 0, stone)
            if rng.random() < .7: o.hole(u, fl + .16, .7, .36, .2); o.part("cellar", K.cellar, u, fl + .16, 0, iron)
        c = (.44, .026); dcol = np.array(hexrgb(stone)) * .8; pl = fl + .92; xs = sorted((h[0] - .2, h[1] + .2) for h in o.holes if h[2] < fl); x = 0.0      # plinth between the doors
        o.skin(y0, y1 - .12, "plaster", base, c)
        for x0, x1 in xs + [(w, w)]:
            if x0 - x > .1: S.bag.sweep(ch, "sill", [o.at(x, 0), o.at(min(x0, w), 0)], [(.05, y0), (.05, pl - .05), (.025, pl), (0, pl + .005)], side=N, tint=(*dcol, .9), mask=[(0, 1, 0, 0), (0, .2, 0, 0), (.2, 0, 0, 0), (0, 0, 0, 0)], dens=7, uv0=o.uvo, caps=True)
            x = x1
        # above
        for f in range(1, n):
            yf = fl + H0 + (f - 1) * H; hg = 2.15 if f < n - 1 or n < 4 else 1.75; hg = 2.3 if f == 1 else hg; kindw = hood[0] if f == 1 else hood[1] if f == 2 else "flat"; lod = "" if f < 2 else "~"
            for k, u in enumerate(us):
                if front and f == 1 and k == di and rng.random() < .75: o.hole(u, yf + .06, ww, 2.95); p, q = shutters(rng, f); o.part(f"wF_{ww}_{p}_{q}", K.window(ww, 2.95, f"shut:{p},{q}"), u, yf + .06, 0, shut); o.part(f"sF_{ww}_{kindw}", K.surround(ww, 2.95, kindw), u, yf + .06, 0, stone); balcony(o, u, yf, 2.6, rng, iron, stone); continue
                p, q = shutters(rng, f); o.hole(u, yf + .95, ww, hg); o.part(f"w_{ww}_{hg}_{p}_{q}{lod}", K.window(ww, hg, f"shut{lod}:{p},{q}"), u, yf + .95, 0, shut); o.part(f"s_{ww}_{hg}_{kindw}", K.surround(ww, hg, kindw), u, yf + .95, 0, stone)
                if rng.random() < .19: s = int(rng.integers(1, 5)); o.part(f"washing{s}", K.washing(s), u, yf + .85, .16)
                elif rng.random() < .10: [o.part("pot", K.pot, u + q, yf + .97, .02, seed=.5, scale=.8) for q in (-.3, .05, .32)]; S.green(o.at(u, yf + 1.17, .05), .3, rng)
        o.skin(y1 - .12, T, "plaster")
        o.band(y1 - .16, [(0, 0), (.05, .02), (.07, .12), (.16, .17), (.17, .27), (.03, .31), (0, .32)], col=stone, mask=(.25, 0, .3, 0)); o.band(y1 + .82, [(0, 0), (.05, .015), (.055, .09), (0, .11)], col=stone, mask=(.2, 0, 0, 0))
        for f in range(2, n): o.band(fl + H0 + (f - 1) * H - .03, [(0, 0), (.045, .015), (.05, .12), (0, .14)], col=stone if rng.random() < .6 else tint, mask=(.2, 0, 0, 0), dens=4)
        o.band(T - .62, [(0, 0), (.05, .01), (.055, .22), (.10, .25), (.11, .40), (.16, .44), (.56, .50), (.60, .62), (.68, .74), (.69, .84), (.62, .87), (0, .98)], col=stone, mask=(.35, 0, .4, 0), dens=5)
        mo = max(3, round(w / .62)); [o.part("modillion", K.modillion, (k + .5) * w / mo, T - .16, 0, stone) for k in range(mo)]
        if quoin:
            for x, sg in ((0, 1), (w, -1)):
                for q in range(int((T - .7 - y1 - .2) / .46)): l = .62 if q % 2 else .4; o.box(x + sg * l / 2, y1 + .4 + q * .46, .012, l, .42, .05, col=stone, bevel=0, faces="fudlr", dens=4)
        # added in a hundred and thirty years
        for u in (.22, w - .22):
            if rng.random() < .75:
                y = y1 + .1
                while y < T - .9: l = min(3.0, T - .75 - y); o.part(f"pipe_{l:.1f}", K.pipe(round(l, 1)), u, y, .02, "#8d7f6c"); y += l
                o.part("pipe_iron", K.pipe(4.4), u, o.g0 + .05, .05, "#4a4640")
        if rng.random() < .8: y = y1 + .55 + rng.uniform(-.1, .1); S.bag.tube(ch, "prop", [o.at(u, y + .02 * np.sin(u * 2.1), .025) for u in np.linspace(.1, w - .1, 9)], .012, 4, tint=(.10, .10, .10), mask=(.7, 0, 0, 0)); S.bag.tube(ch, "prop", [o.at(u, y - .06 + .015 * np.sin(u * 1.3 + 1), .02) for u in np.linspace(.1, w - .1, 9)], .007, 4, tint=(.75, .72, .66), mask=(.7, 0, 0, 0))
        if rng.random() < .6: u = rng.choice(us) + w / nb / 2; u < w - .5 and S.bag.tube(ch, "prop", [o.at(u, fl + 1.2, .04), o.at(u, T - 1.4, .04)], .014, 5, tint=hexrgb("#b9a23e"), mask=(.5, 0, 0, .5))
        for u in us[:-1]:
            if rng.random() < .13: o.part("aircon", K.aircon, u + w / nb / 2, fl + H0 + rng.integers(0, n - 1) * H + 1.1)
        S.tags(o, fl, w, [h for h in o.holes if h[2] < fl + 2.6], rng, 1.0 if front else 1.4)
        if S.night:
            for u in np.arange(min(w / 2, 5.0), w - 2, 15.0):
                u = min(us, key=lambda q: abs(q - u)) + w / nb / 2 if nb > 1 else u; u = min(u, w - .6); q = o.at(u, fl + 4.0, .02); o.part("lantern", K.lantern(), u, fl + 4.0, .02); S.lit.append(["lantern", len(S.parts.items["lantern"]) - 1, 5.2, 2.7, 0.95]); S.lamps.append(["lantern", *map(float, q + N * .72 - UP * .05), 0])
    top(S, ch, poly, T + .3, rng)

def balcony(o, u, y, w, rng, iron, stone, d=.95):
    o.box(u, y - .02, d / 2, w, .13, d, col=stone, mask=(.6, 0, 1, 0), dens=8)
    for q in (-1, 1): o.part("bracket", K.bracket, u + q * (w / 2 - .35), y - .09, 0, stone)
    r = round(w, 1); o.part(f"rail_{r}", K.rail(r, 1.0, .12), u - w / 2, y + .04, d - .05, iron); r = round(d - .05, 1)
    for q in (-1, 1): S = o.S; S.parts.place(f"rail_{r}", K.rail(r, 1.0, .12), o.at(u + q * (w / 2 - .02), y + .04, d - .05), o.yaw + np.pi / 2, ((d - .05) / r, 1, 1), iron, rng.random())
    for _ in range(rng.integers(0, 4)): x = u + rng.uniform(-w / 2 + .25, w / 2 - .25); o.part("pot", K.pot, x, y + .05, d - .25, scale=rng.uniform(.8, 1.1)); o.S.green(o.at(x, y + .3, d - .25), .35, rng)

def palazzina(S, b):
    """Four to six storeys of the building boom: ribbons of balcony, roller shutters, travertine at the foot, awnings in the sun."""
    rng = np.random.default_rng(7000 + b["seed"] * 13 + sum(map(ord, b["id"]))); S.rng = rng; poly, W = sides(S, b); ch = S.chunk(b["poly"], 40); n = b["floors"]; H = 3.2; fl = max(float(S.plan.y(*p)) for p in poly) + .1; T = fl + n * H; tint = shade(COLORS[b.get("color", "cream")], rng, .04); age = float(np.clip(rng.beta(2, 3), .1, .7)); pil = b.get("pilotis"); office = b["id"] == "office"; brick = rng.random() < .35; trav = (.80, .75, .65); solid = rng.random() < .45; iron = rng.choice(["#5d6660", "#d3cfc4", "#3c4a3e", "#7c8078"]); roll = rng.choice(["#b7ab8f", "#8f9d86", "#a68f6c", "#c7bfae", "#6f8574"]); awn = rng.choice(["#3f6b4e", "#b5612f", "#c9a24a", "#4d6f86"]); D = 1.35; bal = (.74, .71, .66) if rng.random() < .6 else tint; back = 5.2 if pil else 0
    for i, a, U, w, N, kind, by in W:
        front = kind == "front"; o = Wall(S, ch, a, U, w, N, tint, age, rng.uniform(0, 40, 2), 7 if front else 4 if kind == "side" else 2.5); y0 = min(o.g0, o.g1) - .4; nb = max(2, round(w / 3.7)); us = [(k + .5) * w / nb for k in range(nb)]
        if kind == "party":
            if T + .5 > by + .2: o.skin(by - .3, T + .5, foot=False)
            continue
        di = nb // 2
        if front and pil:       # open ground floor on square pillars, the glass door set back in the shade
            r = Wall(S, ch, a - N[[0, 2]] * back, U, w, N, trav, age, o.uvo, 5); r.hole(us[di], fl, 2.4, 2.6, .15); r.part("door_hall", K.door(2.4, 2.6, "glass"), us[di], fl, 0, "#6b5a3e"); r.skin(y0, fl + H - .3, "slab", trav, foot=True); S.bag.quad(ch, "cement", o.at(0, fl + H - .3, -back), U, N, w, back, tint=(.70, .67, .62, .4), dens=4); S.bag.quad(ch, "slab", o.at(0, fl, .0), U, -N, w, back, tint=(*trav, .6), dens=5); S.bag.quad(ch, "sill", o.at(0, y0, 0), U, UP, w, fl - y0, tint=(*trav, .7), dens=5)
            for k in range(nb + 1): u = np.clip(k * w / nb, .3, w - .3); o.box(u, fl + (H - .3) / 2, -.3, .5, H - .3, .5, "slab", trav, bevel=.01, mask=(0, .2, .2, 0), dens=6, faces="fblr")
        for f in range(n):
            y = fl + f * H
            if f == 0 and (pil and front): continue
            for k, u in enumerate(us):
                if f == 0 and front and k == di: o.hole(u, fl, 2.0, 2.5, .3); o.part("door_pal", K.door(2.0, 2.5, "glass"), u, fl, 0, "#7a5f38"); o.box(u, fl + 2.75, .55, 3.0, .14, 1.1, "cement", (.7, .67, .62), mask=(.4, 0, .6, 0)); continue
                if front and f > 0:      # room with a french window and a window, on the ribbon
                    for du, wd, hg, dy in ((-.75, 1.5, 2.4, .06), (.95, 1.1, 1.45, 1.0)):
                        v = 0.0 if office else rng.choice([0., .25, .5, .75, 1.], p=[.24, .26, .2, .12, .18]); o.hole(u + du, y + dy, wd, hg, .18); name = f"{'office_' if office else ''}wp_{wd}_r{v}"; o.part(name, K.window(wd, hg, f"roll:{v}"), u + du, y + dy, 0, roll)
                        if office: S.anchors.setdefault("office", []).append([name, len(S.parts.items[name]) - 1, f, *map(lambda q: round(float(q), 2), o.at(u + du, y + dy + hg / 2))])
                    continue
                v = rng.choice([0., .25, .5, .75, 1.], p=[.2, .25, .2, .15, .2]); wd, hg = (1.3, 1.45) if kind != "back" else (1.1, 1.4); o.hole(u, y + 1.0, wd, hg, .18); o.part(f"wq_{wd}_r{v}", K.window(wd, hg, f"roll:{v}"), u, y + 1.0, 0, roll); o.part(f"sill_{wd}", K.sill(wd), u, y + 1.0, 0, "#c9c0ae")
                if rng.random() < .10: o.part("aircon", K.aircon, u + 1.25, y + 1.5)
        gy = fl + H - .3; low = (front or kind == "side") and not pil
        if low: o.skin(y0, gy, "slab", trav, cap=False)
        o.skin(gy if low or (pil and front) else y0, T, "brick" if brick and kind != "back" else "plaster", (.95, .93, .9) if brick and kind != "back" else None, foot=not low)
        for f in range(1, n + 1): (kind != "back") and o.band(fl + f * H - .3, [(0, 0), (.03, .0), (.03, .26), (0, .27)], mat="cement", col=(.72, .69, .63), mask=(.4, 0, .2, 0), dens=4)
        if front:
            for f in range(1, n):
                y = fl + f * H; seg = [(0.35, w - .35)] if rng.random() < .6 else [(.35, w * .46), (w * .54, w - .35)]
                for u0, u1 in seg:
                    l = u1 - u0; S.bag.box(ch, "cement", o.at((u0 + u1) / 2, y - .08, D / 2), U, UP, N, (l, .18, D), bevel=.012, tint=(.70, .67, .62, .6), mask=(.6, 0, 1, 0), dens=7)
                    if solid: S.bag.box(ch, "plaster", o.at((u0 + u1) / 2, y + .4, D - .05), U, UP, N, (l, .8, .1), bevel=.012, tint=(*bal, age), mask=(.55, 0, .5, 0), dens=7, uv0=o.uvo); [S.bag.box(ch, "plaster", o.at(x, y + .4, D / 2), U, UP, N, (.1, .8, D), bevel=.012, tint=(*bal, age), mask=(.55, 0, .5, 0), dens=6, uv0=o.uvo) for x in (u0 + .05, u1 - .05)]; S.bag.tube(ch, "prop", [o.at(u0, y + 1.0, D - .05), o.at(u1, y + 1.0, D - .05)], .022, 6, tint=hexrgb(iron), mask=(.5, .2, 0, .4))
                    else:
                        k = max(1, round(l / 2.2)); r = round(l / k, 1)
                        for q in range(k): S.parts.place(f"rail_{r}", K.rail(r, 1.0, .12), o.at(u0 + q * l / k, y, D - .05), o.yaw, (l / k / r, 1, 1), iron, rng.random())
                        for x in (u0 + .02, u1 - .02): S.parts.place("rail_1.3", K.rail(1.3, 1.0, .12), o.at(x, y, D - .05), o.yaw + np.pi / 2, 1, iron, rng.random())
                    for u in us:
                        if not (u0 < u < u1) or office: continue
                        if rng.random() < .3: o.part("awning", K.awning, u, y + 2.75, .02, awn, scale=(1, 1, 1))
                        if rng.random() < .3: s = int(rng.integers(1, 5)); o.part(f"washing{s}", K.washing(s), u, y + .95, D + .02)
                        for _ in range(rng.integers(0, 3)): x = u + rng.uniform(-1.6, 1.6); u0 + .2 < x < u1 - .2 and (o.part("pot", K.pot, x, y + .01, D - .3, scale=rng.uniform(.8, 1.3)), S.green(o.at(x, y + .28, D - .3), rng.uniform(.3, .55), rng))
        o.band(T - .02, [(0, 0), (.12, .02), (.12, .5), (-.1, .52)], mat="cement", col=(.72, .69, .63), mask=(.5, 0, .3, 0), dens=4)
        if kind != "back": S.tags(o, fl, w, [h for h in o.holes if h[2] < fl + 2], rng, .25)
    top(S, ch, poly, T + .1, rng); c = poly.mean(0); ax = v3(*(lambda q: (q[0], 0, q[1]))(unit(poly[1] - poly[0]))); S.bag.box(ch, "plaster", v3(c[0], T + 1.6, c[1]), ax, UP, np.cross(ax, UP), (np.linalg.norm(poly[1] - poly[0]) * .55, 3.0, np.linalg.norm(poly[2] - poly[1]) * .5), tint=(*tint, .3), dens=2, faces="lrfbu")

def rationalist(S, b):
    """The university of the thirties: travertine or brick, tall windows in a grid that never moves, no ornament at all."""
    rng = np.random.default_rng(9000 + b["seed"] * 17 + sum(map(ord, b["id"]))); S.rng = rng; poly, W = sides(S, b); ch = S.chunk(b["poly"], 40); n = b["floors"]; frame = rng.choice(["#d6d0c2", "#bfb8a6", "#a59f8e"]); H = 4.1; fl = max(float(S.plan.y(*p)) for p in poly) + .15; T = fl + n * H; col = b.get("color", "travertine"); skin, tint = ("slab", (.80, .755, .655)) if col == "travertine" else ("brick", (.95, .92, .88)) if col in ("brick", "red", "ochre") else ("plaster", shade(COLORS[col], rng, .03)); trav = (.80, .755, .655); age = .72; port = b.get("portico"); deep = b.get("deep"); ww = 1.5
    for i, a, U, w, N, kind, by in W:
        front = kind == "front"; o = Wall(S, ch, a, U, w, N, tint, age, rng.uniform(0, 40, 2), 6 if front else 4 if kind == "side" else 2.5); y0 = min(o.g0, o.g1) - .4; nb = max(2, round(w / 3.4)); us = [(k + .5) * w / nb for k in range(nb)]; mid = nb // 2; P = 3 * H - .6 if n > 3 else 2 * H - .6
        if kind == "party":
            if T > by + .2: o.skin(by - .3, T, foot=False)
            continue
        bays = range(mid - 2, mid + 3) if front and port and nb > 6 else ()
        for f in range(n):
            y = fl + f * H
            for k, u in enumerate(us):
                if k in bays and y < fl + P: continue
                if f == 0 and front and k == mid: o.hole(u, fl, 2.2, 3.2, .4); o.part("door_uni", K.door(2.2, 3.2, "glass"), u, fl, -.1, "#5b4a34"); o.part("door_frame", K.surround(2.2, 3.2, "flat"), u, fl, 0, "#cfc6b2"); continue
                hg = 2.75 if f else 2.2
                if deep:      # walls half a metre thick: the glass is far back, the sill is a slab, the blinds stop where somebody left them
                    o.hole(u, y + .85, ww, hg, .46); v = rng.choice([0., .3, .55, .9], p=[.46, .22, .20, .12]); o.part(f"wr_d{hg}_{v}", K.window(ww, hg, f"grid:{v}", .40), u, y + .85, 0, frame); o.part("sill_d", K.ledge(ww), u, y + .85, 0, "#c3b9a4"); (rng.random() < .07) and o.part("aircon", K.aircon, u + ww / 2 + .55, y + 1.5); o.part(f"fr_{hg}", K.surround(ww, hg, "thin"), u, y + .85, 0, "#cfc6b2"); continue
                o.hole(u, y + .85, ww, hg, .28); v = rng.choice([0., .2, .45, .7, 1.], p=[.38, .24, .18, .1, .1]); o.part(f"wr_{hg}_{v}", K.window(ww, hg, f"grid:{v}"), u, y + .85, 0, frame); o.part("sill_u", K.sill(ww + .16), u, y + .85, .02, "#b9b09c"); (rng.random() < .07) and o.part("aircon", K.aircon, u + ww / 2 + .55, y + 1.5); o.part(f"fr_{hg}", K.surround(ww, hg, "thin"), u, y + .85, 0, "#cfc6b2")
        if bays:        # tall portico: the wall goes back, square pillars stay in front
            x0, x1 = us[bays[0]] - w / nb / 2, us[bays[-1]] + w / nb / 2; o.holes.append((x0, x1, y0 - 1, fl + P, 0.01)); d = 4.6; r = Wall(S, ch, a + U[[0, 2]] * x0 - N[[0, 2]] * d, U, x1 - x0, N, trav, age, o.uvo, 5); m = (x1 - x0) / 5
            for k in range(5): r.hole((k + .5) * m, fl, 1.9, 3.4, .3); r.part("door_por", K.door(1.9, 3.4, "glass"), (k + .5) * m, fl, 0, "#5b4a34"); r.hole((k + .5) * m, fl + 4.3, 1.9, P - 5.4, .3); r.part("glass_por", K.window(1.9, P - 5.4, "grid"), (k + .5) * m, fl + 4.3, 0, "#6f6a5c")
            r.skin(fl - .1, fl + P, "slab", trav); q = S.bag.quad; q(ch, "slab", o.at(x0, fl + P, -d), U, N, x1 - x0, d, tint=(*trav, .3), dens=4); q(ch, "slab", o.at(x0, fl, 0), U, -N, x1 - x0, d, tint=(*trav, .7), dens=5); q(ch, "slab", o.at(x0, fl, 0), -N, UP, d, P, tint=(*trav, .4), dens=5); q(ch, "slab", o.at(x1, fl, -d), N, UP, d, P, tint=(*trav, .4), dens=5)
            for k in range(6): o.box(np.clip(x0 + k * m, x0 + .45, x1 - .45), fl + P / 2, -.45, .9, P, .9, "slab", trav, age=.5, bevel=.01, mask=(.1, .3, .2, 0), dens=6, faces="fblr")
            for k in range(4): o.box((x0 + x1) / 2, fl - .02 - k * .15 - .07, .2 + k * .36, x1 - x0 + 1 + k * .7, .15, 1.2 + k * .7, "sill", (.76, .71, .62), dens=6, mask=(0, .3, 0, 0))
        low = fl + H - .5 if skin != "slab" else T
        if kind != "back" and not bays:
            for f in range(1, n): o.band(fl + f * H + .28, [(0, 0), (.05, .01), (.05, .16), (0, .18)], mat="slab", col=(.74, .69, .60), mask=(.35, 0, .2, 0), dens=5)
            for k in range(nb + 1): u = np.clip(k * w / nb, .3, w - .3); o.box(u, fl + H * .5 + (T - fl - H * .5) / 2, .04, .55, T - fl - H * .5 - .2, .14, "slab", (.79, .74, .64), age=.5, bevel=.008, mask=(.25, 0, .25, 0), dens=5, faces="flr")
            o.box(w / 2, fl + .45, .05, w, 1.1, .12, "slab", (.70, .66, .585), age=.7, mask=(.1, .8, 0, 0), dens=6, faces="fu") if not front else [o.box((x0 + x1) / 2, fl + .45, .05, x1 - x0, 1.1, .12, "slab", (.70, .66, .585), age=.7, mask=(.1, .8, 0, 0), dens=6, faces="fulr") for x0, x1 in ((0, us[mid] - 1.3), (us[mid] + 1.3, w))]
        if skin != "slab": o.skin(y0, low, "slab", trav, cap=False)
        o.skin(low if skin != "slab" else y0, T, skin, tint, foot=skin == "slab", reveal="slab"); o.band(T - .05, [(0, 0), (.10, .01), (.10, .32), (-.2, .34)], mat="slab", col=trav, mask=(.5, 0, .3, 0), dens=4)
        if skin != "slab": o.band(low - .05, [(0, 0), (.05, .01), (.05, .2), (0, .22)], mat="slab", col=trav, mask=(.4, 0, 0, 0), dens=5)
    top(S, ch, poly, T + .1, rng)
