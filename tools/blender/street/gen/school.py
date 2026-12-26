"""The schools of the outskirts, built in a hurry in the sixties and mended ever since: a frame of concrete that shows, plaster
between, ribbons of windows whose shutters nobody ever leaves at the same height, an iron stair for the fire drill."""
import numpy as np
from .mesh import UP, v3, unit, hexrgb
from . import parts as K
from .palazzo import Wall, sides, top as terrace
from .borgata import shade
from .letters import write

WALLS = {"ochre": "#c39a68", "brick": "#a2664c"}
CONCRETE, STONE = (.62, .59, .54), "#b9b0a0"
STATES = ["0,0", ".2,0", ".45,.45", "0,.6", "1,1", ".45,.2", ".6,1", "open,.2", "0,open", "1,.45"]
ODDS = np.array([.10, .15, .13, .13, .10, .13, .08, .07, .06, .05])
H = 3.7

def window(w, h, state, d=.24, drawings=0):
    """Two sashes side by side, each with its own shutter. `open` is a sash somebody forgot turned into the room."""
    def b(p):
        z = -d + .03; hw = w / 2; F = dict(tint=K.col("#cfd0cb"), own=0, rough=.4, grime=.45); S = dict(tint=K.col("#b9ad92"), own=0, rough=.55)
        for x in (-hw + .03, 0, hw - .03): p.box((x, h / 2, z), (.06, h, .07), faces="lrf", **F)
        for y in (.03, h - .03): p.box((0, y, z), (w, .06, .07), faces="udf", **F)
        rng = np.random.default_rng(drawings * 7 + len(state))
        for k, v in enumerate(state.split(",")):
            x0 = -hw + .06 if k == 0 else .03; l = hw - .09
            if v == "open":      # the pane stands at a right angle to where it should be, and the room is dark
                D = l * .95 * .9 + .08; dark = lambda O, A, B, a, b: p.quad(O, A, B, a, b, N=np.cross(A, B), tint=(.035, .033, .03, .5), rough=1, own=0); y1 = h - .12; dark((x0, .06, z - D), K.X, K.Y, l, y1)
                # a room has a ceiling and two sides: with only a back wall, who looks up from the road sees the sky through the school
                dark((x0, .06, z), -K.Z, K.Y, D, y1); dark((x0 + l, .06, z - D), K.Z, K.Y, D, y1); dark((x0, .06 + y1, z - D), K.X, K.Z, l, D); dark((x0, .06, z), K.X, -K.Z, l, D); s = -1 if k else 1; e = x0 + (l if k else 0); U = unit(v3(s * .45, 0, -.9)); N = np.cross(U, K.Y); p.quad(v3(e, .06, z), U, K.Y, l * .95, h - .12, mat="glass", rough=.06)
                for a in (0, l * .95): p.box(v3(e, h / 2, z) + U * a, (.05, h - .1, .05), **F)
                for y in (.08, h - .08): p.box(v3(e, y, z) + U * l * .47, (l * .95, .05, .045), rot=(U, K.Y, N), faces="udfb", **F)
                continue
            p.quad((x0, .06, z + .006), K.X, K.Y, l, h - .12, mat="glass", rough=.06, uv0=(k * 2.3, 0)); p.box((x0 + l / 2, h * .30, z + .01), (l, .045, .05), faces="udf", **F); n = int(h * float(v) / .09)
            for j in range(n): p.quad((x0, h - (j + 1) * .09, z + .07), K.X, unit(v3(0, .09, .018)), l, .09, grime=.25 + .35 * (j % 2), **S)
            if n: p.box((x0 + l / 2, h - n * .09 - .02, z + .075), (l, .04, .03), faces="udf", **S)
            for _ in range(drawings if float(v) < .3 else 0):      # what the first year made with paint, on the inside of the glass
                q = rng.uniform(.18, .30); p.quad((x0 + rng.uniform(.05, l - .35), h * .34 + rng.uniform(.05, .45), z + .012), unit(v3(1, rng.normal(0, .06), 0)), K.Y, q, q * rng.uniform(.7, 1.3), tint=K.col(rng.choice(["#d8c24e", "#c65b45", "#5d8fb0", "#e4dfd0", "#7ba05b"])), own=0, rough=.9, grime=.1)
    return b
def sealed(w=2.6, h=1.9):
    """Whoever looks at the school from the road, from below and from both sides, must find a room behind every window and never the sky. Counts the glances that go through."""
    from .mesh import Bag
    out = 0; ex, ez, tx, ty = (q.ravel() for q in np.meshgrid(np.linspace(-14, 14, 9), (2.5, 6, 14), np.linspace(-w / 2 + .1, w / 2 - .1, 11), np.linspace(.12, h - .12, 7))); T = np.stack([tx, ty, 0 * tx - .21], 1)
    for up in (1.2, 5.0, 9.0):
        E = np.stack([ex, 0 * ex - up, ez], 1); d = T - E
        for state in [q for q in STATES if "open" in q]:
            bag = Bag(); window(w, h, state)(K.P(bag, "w")); hit = np.zeros(len(d), bool)
            for q in bag.items.values():
                for P, _, F, *_ in q:
                    for a, b, c in np.asarray(P, float)[np.asarray(F, int)]:
                        n = np.cross(b - a, c - a); k = d @ n; on = k < -1e-9; t = np.where(on, ((a - E) @ n) / np.where(on, k, 1), -1); X = E + d * t[:, None]; hit |= on & (t > .5) & np.all([np.cross(v - u, X - u) @ n > -1e-9 for u, v in ((a, b), (b, c), (c, a))], 0)
            out += int((~hit).sum())
    return out
def hoop(p):
    """The basket in the yard: a bent pole, a board that has seen rain, a ring without its net."""
    R = dict(tint=K.col("#6f7f86"), own=0, rough=.5, grime=.7); p.tube([(0, 0, 0), (0, 2.7, 0), (0, 3.2, .3), (0, 3.35, 1.0)], .055, 8, **R); p.box((0, 3.35, 1.05), (1.8, 1.05, .04), tint=K.col("#cfccc0"), own=0, rough=.7, grime=.9)
    for x, y, w, h in ((0, 3.0, .59, .05), (0, 3.45, .59, .05), (-.27, 3.22, .05, .45), (.27, 3.22, .05, .45)): p.box((x, y, 1.075), (w, h, .006), tint=K.col("#8c3a2c"), own=0, faces="f", rough=.8)
    a = np.linspace(0, 2 * np.pi, 15); p.tube(np.stack([np.cos(a) * .225, 0 * a + 3.05, 1.32 + np.sin(a) * .225], 1), .011, 5, tint=K.col("#a84a2e"), own=0, rough=.5)
def bench(p):
    for x in (-.65, .65): p.box((x, .21, 0), (.12, .42, .4), tint=K.col("#8f8a80"), own=0, rough=.9, grime=.8, faces="lrfb")
    for z in (-.14, 0, .14): p.box((0, .44, z), (1.8, .04, .11), tint=K.col("#6f5a42"), own=0, rough=.85, grime=.8)

def stair(o, u0, y0, run=4.6, n=1):
    """Galvanised steel against the wall: up along it, a landing at every storey, the last one under the eaves."""
    S, ch, U, N = o.S, o.ch, o.U, o.N; Z = dict(tint=(.40, .42, .43), mask=(.5, .35, 0, .7)); wd = 1.05; off = .28; post = lambda u, w_, top: S.bag.tube(ch, "prop", [o.at(u, o.g0 - .1, w_), o.at(u, top, w_)], .045, 6, **Z); box = lambda c, size, R: S.bag.box(ch, "prop", c, *R, size, tint=(.40, .42, .43, .5), mask=(.5, .35, 0, .8), lm=False)
    for f in range(n):
        s = 1 if f % 2 == 0 else -1; a = u0 if s > 0 else u0 + run; g = o.g0 if f == 0 else y0 + f * H; t = y0 + (f + 1) * H; lane = off + wd / 2 + (wd + .08) * (f % 2); d = unit(U * s * run + UP * (t - g)); L = np.hypot(run, t - g); mid = o.at(a + s * run / 2, (g + t) / 2, lane); up = np.cross(N, d) if np.cross(N, d)[1] > 0 else np.cross(d, N); steps = int((t - g) / .185)
        for z in (-wd / 2, wd / 2):
            box(mid + N * z, (L, .2, .02), (d, up, N)); S.bag.tube(ch, "prop", [o.at(a, g + 1.0, lane + z), o.at(a + s * run, t + 1.0, lane + z)], .022, 5, **Z); S.bag.tube(ch, "prop", [o.at(a, g + .55, lane + z), o.at(a + s * run, t + .55, lane + z)], .012, 4, **Z)
            for k in range(6): q = k / 5; S.bag.tube(ch, "prop", [o.at(a + s * run * q, g + (t - g) * q, lane + z), o.at(a + s * run * q, g + (t - g) * q + 1.0, lane + z)], .014, 4, **Z)
        for k in range(steps): q = (k + .7) / steps; box(o.at(a + s * run * q, g + (t - g) * q, lane), (.26, .03, wd), (U, UP, N))
        e = a + s * (run + .75); w2 = 2 * wd + .1 if n > 1 else wd; c = off + w2 / 2; box(o.at(e, t - .04, c), (1.5, .06, w2), (U, UP, N))
        for y in (1.0, .55): S.bag.tube(ch, "prop", [o.at(e - .75 * s, t + y, off + w2), o.at(e + .75 * s, t + y, off + w2), o.at(e + .75 * s, t + y, off)], .02, 5, **Z)
        for z in (off + .05, off + w2): post(e + .72 * s, z, t + 1.0); post(e - .72 * s, z, t + (1.0 if z > 1 else 0))
        yield e, f + 1

def school(S, b):
    if not hasattr(S, "sealed"): S.sealed = sealed(); print(f"school: {S.sealed} glances go through an open window")
    rng = np.random.default_rng(6100 + b["seed"] * 23 + sum(map(ord, b["id"]))); S.rng = rng; poly, W = sides(S, b); ch = S.chunk(b["poly"], 40); n = b["floors"]; fl = max(float(S.plan.y(*p)) for p in poly) + .18; T = fl + n * H; bricks = b.get("color") == "brick"; base = WALLS.get(b.get("color"), "#c39a68"); tint = shade(base, rng, .03); age = .82; name = b["id"] == "school"
    for i, a, U, w, N, kind, by in W:
        front = kind == "front"; seen = kind != "back"; o = Wall(S, ch, a, U, w, N, (.93, .88, .84) if bricks else tint, age, rng.uniform(0, 40, 2), 7 if seen else 2.5); y0 = min(o.g0, o.g1) - .45; nb = max(2, round(w / 3.6)); m = w / nb; di = nb // 2 if front else -1; way = {}
        if not front and seen:      # the fire stair takes the bay at the far end, a door at every storey
            run = min(4.6, w * .4)
            for u, f in stair(o, w * .30, fl, run, n - 1): way[f] = u
        for f in range(n):
            y = fl + f * H; ajar = int(rng.integers(nb)); bath = nb - 1 if front else -1
            for k in range(nb):
                u = (k + .5) * m
                if front and k == di and f == 0: o.hole(u, fl, 2.3, 2.7, .5); o.part("door_school", K.door(2.3, 2.7, "glass", .5), u, fl, 0, "#5c6f63"); continue
                if way.get(f) is not None and abs(way[f] - u) < 2.0:
                    o.hole(way[f], y, 1.1, 2.15, .24); o.part("door_fire", K.door(1.1, 2.15, "wood", .24), way[f], y, 0, "#7d3b30")
                    if abs(way[f] - u) < 1.0: continue
                    q = u - .75 if way[f] > u else u + .75; o.hole(q, y + 1.0, .8, 1.0, .24); o.part("win_sm", K.window(.8, 1.0, "plain", .24), q, y + 1.0); continue
                if k == bath:      # the lavatories: small, high, always ajar
                    for q in (-.8, 0, .8): o.hole(u + q, y + 1.95, .55, .7, .24); o.part("win_bath", K.window(.55, .7, "plain", .24), u + q, y + 1.95)
                    continue
                st = STATES[7 + int(rng.integers(2))] if k == ajar and seen else str(rng.choice(STATES, p=ODDS / ODDS.sum())) if seen else ".45,.45"; dr = 3 if name and seen and f == 0 and rng.random() < .3 else 0; hg = 1.9; wd = 2.6; o.hole(u, y + .98, wd, hg, .24); o.part(f"win_s_{st}_{dr}", window(wd, hg, st, .24, dr), u, y + .98); o.part(f"sill_{wd}", K.sill(wd), u, y + .98, 0, STONE); o.box(u, y + .98 + hg + .10, -.02, wd + .1, .24, .10, "cement", CONCRETE, mask=(.4, 0, .5, 0), dens=4, faces="fd", bevel=0)
                if seen and rng.random() < .10: o.hang("aircon", K.aircon, u + m / 2 - .1, y + 1.5, .06)
        o.skin(y0, T, "brick" if bricks else "plaster"); dcol = (.50, .47, .43); xs = sorted((h[0] - .02, h[1] + .02) for h in o.holes if h[2] < fl + .9); x = 0.0
        for x0, x1 in xs + [(w, w)]:
            if x0 - x > .1: S.bag.sweep(ch, "cement", [o.at(x, 0), o.at(min(x0, w), 0)], [(.05, y0), (.05, fl + .86), (.03, fl + .9), (0, fl + .905)], side=N, tint=(*dcol, .95), mask=[(0, 1, 0, 0), (0, .35, 0, 0), (.4, 0, 0, 0), (.4, 0, 0, 0)], dens=8 if seen else 3, uv0=o.uvo, caps=True)
            x = x1
        # the bones: pillars and floors of concrete, a hand proud of the wall
        turns = (o.corner(0), o.corner(1)); PROUD = .08      # where the wall turns, two pillars meet edge to edge: each stopping at its own wall left a notch as deep as they stand proud, and the light came through in dashes
        for k in range(nb + 1):
            u = float(np.clip(k * m, .17, w - .17)); end = 0 if k == 0 else 1 if k == nb else -1; more = PROUD if end >= 0 and turns[end] else 0
            if not any(h[0] - .2 < u < h[1] + .2 for h in o.holes): o.box(u + (more / 2 if end else -more / 2), (y0 + T) / 2, PROUD - .045, .34 + more, T - y0, .09, "cement", CONCRETE, .8, .012, (.35, .15, .3, 0), 6 if seen else 2, "f" + ("l" if end != 0 or not more else "") + ("r" if end != 1 or not more else ""))
        for f in range(1, n): o.band(fl + f * H - .42, [(0, 0), (.09, .01), (.09, .36), (0, .38)], col=CONCRETE, mat="cement", age=.8, mask=(.5, 0, .4, 0), dens=6 if seen else 2, mitre=turns)
        o.band(T - .30, [(0, 0), (.10, .01), (.10, .28), (.42, .32), (.45, .52), (.40, .56), (0, .58)], col=CONCRETE, mat="cement", age=.85, mask=(.7, 0, .6, 0), dens=6 if seen else 2, mitre=turns)
        if seen:
            for u in ([.52, w - .52] if front else [w - .52]):      # rain from the roof: the iron has painted the wall
                y = o.g0 + .15
                while y < T - .4: l = min(3.0, T - .32 - y); o.part(f"pipe_{l:.1f}", K.pipe(round(l, 1)), u, y, .05, "#7d6a55"); y += l
                o.box(u, T - .42, .12, .24, .22, .2, "sill", "#7d6a55", bevel=.01, faces="dlrf")
            for _ in range(2):      # a crack that starts from the corner of a window, as they do
                h = o.holes[int(rng.integers(len(o.holes)))]; u, y = h[int(rng.integers(2))], h[2]; P = [o.at(u, y, .006)]; s = rng.choice([-1, 1])
                for _ in range(7): u += s * abs(rng.normal(.05, .05)); y -= abs(rng.normal(.13, .06)); P.append(o.at(u, max(y, fl + .1), .006))
                S.bag.tube(ch, "prop", P, .0055, 3, tint=(.13, .115, .10), mask=(.95, 0, 0, 0))
        if front:
            u = (di + .5) * m; o.box(u, fl + 3.02, 1.5, 5.6, .24, 3.1, "cement", CONCRETE, .8, .015, (.8, 0, 1, 0), 8)
            for q in (-2.45, 2.45): o.box(u + q, fl + 1.4, 2.7, .28, 3.1, .28, "cement", CONCRETE, .8, .015, (.2, .4, .2, 0), 8, "flrb")
            for k in range(3): o.box(u, fl - .10 - k * .17, 1.55 + k * .17, 5.4 + k * .3, .18, 3.1 + k * .34, "sill", STONE, .85, .014, (0, .35, 0, 0), 6, "uflr")
            if name: write(S.bag, ch, "SCUOLA MEDIA", o.at(u, fl + 3.55, .02), U, N, .42, tint=(.20, .19, .18, .5), mask=(.55, .3, 0, .5)); yard(S, o, u, rng)
    terrace(S, ch, poly, T + .2, rng); c = poly.mean(0); ax = v3(*(lambda q: (q[0], 0, q[1]))(unit(poly[1] - poly[0]))); S.bag.box(ch, "plaster", v3(c[0], T + 1.5, c[1]) + ax * 4, ax, UP, np.cross(ax, UP), (4.2, 2.6, 3.6), tint=(*tint, .6), mask=(.3, 0, .4, 0), dens=3, faces="lrfbu"); S.parts.place("tank", K.tank, v3(c[0], T + .2, c[1]) - ax * 3, 0, 1.2, probe=v3(0, .8, .85))
def yard(S, o, u, rng):
    """Between the gate and the door: where one waits for the bell."""
    y = lambda p: float(S.plan.y(p[0], p[2])); put = lambda name, build, u_, d, turn, scale=1: S.parts.place(name, build, (lambda p: v3(p[0], y(p), p[2]))(o.at(u_, 0, d)), o.yaw + turn, scale, "#ffffff", rng.random())
    put("hoop", hoop, u - 13.5, 3.2, 0); put("bench", bench, u + 6.4, 1.3, 0); put("bench", bench, u + 9.2, 1.4, .05); put("bench", bench, u - 6.2, 1.2, -.03)
def gate(S, w):
    """Two leaves of iron between two pillars: one closed, one that the caretaker has already opened."""
    A, B = (np.array(p, float) for p in (w["pts"][0], w["pts"][-1])); rng = np.random.default_rng(14); U = v3(B[0] - A[0], 0, B[1] - A[1]); l = float(np.linalg.norm(U)); U /= l; m = (A + B) / 2; road = min(S.plan.roads.values(), key=lambda r: abs(r.project(m[None])[1][0])); c = road.at(road.project(m[None])[0][0])[0]; N = np.cross(U, UP)
    if (c - m) @ N[[0, 2]] < 0: A, B, U, N = B, A, -U, -N
    g = max(float(S.plan.y(*A)), float(S.plan.y(*B))); O = v3(A[0], g + .05, A[1]); h = w["h"]; yaw = float(np.arctan2(N[0], N[2])); lw = round(l / 2, 1); leaf = lambda p: (K.rail(lw, h - .1, .12, .045)(p), p.box((lw / 2, h * .2, -.004), (lw, h * .36, .006), rough=.6, faces="fb"))
    for k, turn in ((0, .0), (1, np.pi - 1.05)): S.parts.place("gate_school", leaf, O + U * (l * k), yaw + turn, (l / 2 / lw, 1, 1), "#3f5a45", rng.random(), probe=U * (l * (.25 - .5 * k)) + N * .7 + UP * .9)      # the hinges are inside the pillars, where there is no light to measure
    for x in (-.2, l + .2): S.bag.box(S.chunk([m]), "cement", O + U * x + UP * (h / 2), U, UP, N, (.4, h + .5, .4), bevel=.02, tint=(.60, .57, .52, .85), mask=(.4, .5, .5, 0), dens=8, faces="lrfbu")
