"""Garden walls, one owner at a time: plaster with a coping, or a low wall with an iron fence and green behind it.
The same hand builds the railing of a school, a chain-link fence and a plain hedge."""
import numpy as np
from .mesh import LENT, UP, v3, unit, hexrgb
from . import parts as K
from .borgata import PLASTER, IRON, shade

def fencepost(h):
    """Six centimetres of iron tube with its cap: what a railing leans on at its two ends."""
    def b(p):
        p.box((0, h / 2 + .02, 0), (.06, h + .10, .06), rough=.55, grime=K.GRIME, faces="lrfb"); p.box((0, h + .08, 0), (.072, .02, .072), rough=.55, grime=K.GRIME, faces="udlrfb"); p.box((0, -.02, 0), (.13, .02, .13), rough=.7, grime=1, faces="ulrfb")
    return b
def doors(plan, w):
    """Where a car goes through a garden wall: the same sum that `garden` does, for whoever lays the kerb first."""
    pts = np.array(w["pts"], float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); L = s[-1]; k = np.linspace(0, L, max(3, int(L / .5))); at = np.stack([np.interp(k, s, pts[:, 0]), np.interp(k, s, pts[:, 1])], 1); out = []
    for b in plan.d["buildings"]:
        d = np.linalg.norm(at - (np.array(b["poly"][0]) + np.array(b["poly"][1])) / 2, axis=1); j = d.argmin()
        if d[j] < 7 and 2.5 < k[j] < L - 5.5: out.append(np.array([np.interp(k[j] + 3, s, pts[:, 0]), np.interp(k[j] + 3, s, pts[:, 1])]))
    return out
def long_wall(L): return L > 40
def garden(S, w, seed):
    rng, rng2 = np.random.default_rng(300 + seed), np.random.default_rng(900 + seed); plan, bag, parts = S.plan, S.bag, S.parts; pts = np.array(w["pts"], float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); L = s[-1]
    at = lambda d: np.array([np.interp(d, s, pts[:, 0]), np.interp(d, s, pts[:, 1])]); road = min(plan.roads.values(), key=lambda r: abs(r.project(at(L / 2)[None])[1][0])); H = w["h"]
    # doors of the houses decide where the gates are
    want = [];
    for b in plan.d["buildings"]:
        m = (np.array(b["poly"][0]) + np.array(b["poly"][1])) / 2; k = np.linspace(0, L, max(3, int(L / .5))); d = np.linalg.norm(np.stack([np.interp(k, s, pts[:, 0]), np.interp(k, s, pts[:, 1])], 1) - m, axis=1); j = d.argmin()
        if d[j] < 7 and 2.5 < k[j] < L - 2.5: want.append((k[j], b))
    style = w['style']; one = shade('#b7ae9c', rng), IRON[rng.integers(len(IRON))]
    want.sort(key=lambda q: q[0]); cuts = [0] + [(a[0] + b[0]) / 2 for a, b in zip(want, want[1:])] + [L]; lots = []
    for a, b, o in zip(cuts, cuts[1:], want or [None]): 
        while b - a > 22:
            if o and plan.name == 'borgata' and a + 12 > o[0] - 3 and b - o[0] > 15: lots.append((a, o[0] + 8.5, o)); a, o = o[0] + 8.5, None; continue      # nobody paints forty metres of wall in one colour
            c = rng.uniform(9, 15); lots.append((a, a + c, None if o and a + c < o[0] + 3 else None)) if not o or a + c < o[0] - 3 else lots.append((a, b, o)); a = lots[-1][1]
        if b - a > .3: lots.append((a, b, o))
    was, lamp = 0.0, 4.0 if seed % 2 else 13.0      # metres from the last lantern: the two sides of a street do not hang them face to face
    for a, b, o in lots:
        q = at((a + b) / 2)
        if S.only is not None and not S.near(q, 14): continue
        kind = rng.choice(["plaster", "fence", "block"], p=[.5, .36, .14]); base = PLASTER[o[1].get("color", "cream")] if o and rng.random() < .6 else rng.choice(["#c9bda6", "#bfae92", "#c2b8a8", "#c7a98a", "#b9b2a4"]); tint = tuple(np.array(shade(base, rng)) * .9); age = float(np.clip(rng.beta(2.6, 1.8), .55 if plan.name == 'martes' else .3, 1)); iron = IRON[rng.integers(len(IRON))]; h = H + rng.uniform(-.25, .12) if kind != "fence" else rng.uniform(.5, .85); long = plan.name == 'minerva'; h = H if long and kind != 'fence' else h; own = rng2.uniform(0, 30), 0 if kind == 'block' else rng2.uniform(0, 30); holes = []; rh = 1.05; green = kind == "fence"
        if style == "railing": kind, h, (tint, iron) = "fence", .45 if H > 1.5 else .3, one; rh = H - h; green = rng.random() < .35
        elif style == "mesh": kind, h, rh, green = "net", .22, H - .25, rng.random() < .6
        elif style == "hedge": kind, h, green, tint = "hedge", .10, True, (.40, .385, .35)      # the strip of concrete it grew out of, not a wall painted like the houses
        if o and o[0] > a + 2.2 and o[0] < b - 1.2: holes = [(o[0] - .5, o[0] + .5, "ped")] + ([(o[0] + 1.6, o[0] + 4.4, "car")] if b - o[0] > 5.5 else [])
        x = a; bays = []
        for g0, g1, t in holes + [(b, b, None)]:
            n = max(1, round((g0 - x) / (3.4 if kind != 'net' else 2.4))); bays += [(x + (g0 - x) * i / n, x + (g0 - x) * (i + 1) / n, "wall") for i in range(n)] if g0 - x > .25 else []; bays += [(g0, g1, t)] if t else []; x = g1
        clip = []      # one owner, one pair of shears: his hedge is as high at one end as at the other
        for i_, (x0, x1, t) in enumerate(bays):
            on = (bays[i_ - 1][2] == "wall" if i_ else style == "hedge" and a > .01, bays[i_ + 1][2] == "wall" if i_ + 1 < len(bays) else style == "hedge" and b < L - .01)
            A, B = at(x0), at(x1); U = v3(B[0] - A[0], 0, B[1] - A[1]); l = np.linalg.norm(U); U /= l; m = (A + B) / 2; T = road.project(m[None])[1][0]; c = road.at(road.project(m[None])[0][0])[0]; N = np.cross(U, UP); N = N if (c - m) @ N[[0, 2]] > 0 else -N
            back = N @ np.cross(U, UP) < 0
            if back: A, B, U, on = B, A, -U, on[::-1]          # U to the right as seen from the road
            ga, gb = float(plan.y(*A)), float(plan.y(*B)); g = max(ga, gb); O = v3(A[0], 0, A[1]); yaw = float(np.arctan2(N[0], N[2])); ch = S.chunk([m]); th = .22; top = g + h; rng.uniform(0, 30, 2); uvo = np.array([own[0] + (-x1 if back else x0), own[1]])      # courses and stains run on from bay to bay
            if t != "wall":
                gh = 1.95 if t == "ped" else 1.85; parts.place(f"gate_{t}{int(kind == 'fence')}", K.gate(round(l, 1), gh, ["sheet", "full"][rng.integers(2)] if kind not in ("fence", "net") else "sheet"), O + U * l / 2 + UP * (g + .04), yaw, (l / round(l, 1), 1, 1), iron, rng.random())
                for x in (0, l): pier(S, ch, O + U * (x + (.17 if x else -.17)), U, N, min(ga, gb), g + max(h, 1.95) + .12, tint, age, rng)
                apron(S, ch, O, U, N, l, g, road)
                if t == "ped": parts.place("buzzer", K.buzzer, O + U * (l + .18) + UP * (g + 1.35) + N * .18, yaw); parts.place("letterbox", K.letterbox, O - U * .55 + UP * (g + 1.0) + N * .12, yaw, 1, rng.choice(["#6d2f2a", "#3f5a45", "#8a8b86"]))
                continue
            y0 = min(ga, gb) - .35; sag = [rng.normal(0, .012) for _ in range(2)]; mat = {"block": "block", "net": "cement", "hedge": "cement"}.get(kind, "plaster")
            def mask(u, v): gy = ga + (gb - ga) * u / l; return (1.0 * float(np.clip(1 - (top - v) / 1.3, 0, 1)) * (kind in ('plaster', 'block')), float(np.clip(1 - (v - gy) / .7, 0, 1)), float(np.clip(1 - (top - v) / .35, 0, 1)), 0)
            vs = sorted({y0, max(ga, gb) + .02, top - .35, top} | ({max(ga, gb) + .7} if h > 1.1 else set())); us = np.linspace(0, l, 3)
            bag.panel(ch, mat, O + N * th / 2, U, UP, us, vs, None, (*tint, age), mask, 10, uv0=uvo); front_ = len(bag.atlas.w) - 1; bag.panel(ch, mat, O + U * l - N * th / 2, -U, UP, [0, l], [y0, top], None, (*tint, age), None, 3, uv0=uvo + 5)
            end = top - y0 if x0 < a + .01 or x1 > b - .01 else .5      # where the owner changes too: two walls never meet well enough to hide the light between them
            for x, sg in ((0, -1), (l, 1)): bag.quad(ch, mat, O + U * x + UP * (top - end) + N * th / 2 * sg, -N * sg, UP, th, end, tint=(*(np.array(tint) * (.25 if kind == 'net' else 1)), age), dens=6)      # shows where the wall steps down the hill
            cap = dict(O=O + U * l / 2 + UP * (top + .025 + sag[0]), U=U, V=unit(UP + N * .05), W=N, size=(l + .02, .055, th + rng.uniform(.06, .12)), bevel=.012, mask=(0, 0, 0, 1), dens=8); stone = hexrgb(rng.choice(["#b3ab9b", "#a9a296", "#beb29a"]))
            # where a low wall steps down the hill the end of its stone catches a sun that nothing else there has: from afar every post of the net stood on a white foot. Those ends are black with the water that runs off them
            if kind == "net": bag.box(ch, "sill", tint=(*stone, .8), faces="udfb", **cap); bag.box(ch, "sill", tint=(*(np.array(stone) * .16), .9), faces="lr", **cap)
            else: bag.box(ch, "sill", tint=(*stone, .8), **cap)
            # where a wall is warm there is something that warms it: an iron lantern every twenty metres, once on this side and once on that
            lamp += x1 - x0
            if S.night and plan.name == "minerva" and long_wall(L) and kind in ("plaster", "block") and l > 2 and h > 2.4 and lamp > 17:
                lamp = 0.0; q = O + U * l / 2 + UP * (g + h - .62) + N * (th / 2 + .01); parts.place("lantern", K.lantern(), q, yaw, 1, "#ffffff", .5); S.lit.append(["lantern", len(parts.items["lantern"]) - 1, 5.2, 2.7, .95]); S.lamps.append(["lantern", *map(float, q + N * .72 - UP * .05), 0])
            if kind == "fence":
                k = max(1, round(l / 1.7))
                for i in range(k): r = round(l / k, 1); parts.place(f"fence_{r}_{rh:.2f}", K.rail(r, rh), O + U * (i * l / k) + UP * (top + .05), yaw, (l / k / r, 1, 1), iron, rng.random())
                for x, more in ((0, on[0]), (l, on[1])):      # each piece brings the post it starts from: where nobody carries on, the last bar would end in nothing
                    if x or not more: parts.place(f"fencepost_{rh:.2f}", fencepost(rh), O + U * (x - .03 if x and not more else x) + UP * (top + .05), yaw, 1, iron, .5)
                if green: clip.append(rng.uniform(1.0, 1.7) if style == "garden" else H - .9); S.hedge(O - N * .45, U, l, top + .2, clip[0], g, rng, on)
            elif kind == "hedge": S.hedge(O, U, l, g, H + .25, g, rng, on)
            elif kind == "net":
                parts.place(f"netpost{rh:.1f}", K.netpost(rh), O + UP * (top + .03), yaw, 1, iron, rng.random()); bag.panel(ch, "net", O + UP * (top + .05), U, UP, [0, l], [0, rh], None, (*hexrgb(iron), .5), None, 1, lm=False)
                if green: clip.append(rng.uniform(.9, 1.6)); S.hedge(O - N * .5, U, l, top, clip[0], g, rng, on)
            elif rng.random() < .5: S.over(O, U, N, l, top, rng)
            if kind in ('plaster', 'block') and l > 2.2 and rng.random() < .13: w = rng.uniform(1.0, 1.7); k = 6 + int(rng.integers(2)); said = S.__dict__.setdefault('said', []); u_, y_ = float(np.clip(rng.uniform(w / 2, l - w / 2), w * .57, l - w * .57)), min(rng.uniform(.75, 1.1), top - g - w * .4 - .04); said.append(k); word = SAID[(len(said) - 1) % len(SAID)] if plan.name == "borgata" else None; k = k if k not in said[:-1] else 8 + (len(said) - 1) % 4; scrawl(S, "rich_" + ch, *word, O + U * u_ + UP * (g + y_) + N * (th / 2), U, N, w, np.random.default_rng(len(said))) if word else y_ > w * .4 + .02 and S.decal(k, O + U * u_ + UP * (g + y_) + N * (th / 2 + .004), U, UP, w, w * .8)      # a word is written once in a place, then only signatures
            if (long or (plan.name == 'martes' and np.random.default_rng(int(abs(O[0] * 71 + O[2] * 37))).random() < .5)) and kind in ('plaster', 'block') and l > 1.6: story(S, "rich_" + ch, O + N * th / 2, U, N, l, lambda u: ga + (gb - ga) * u / l, y0, top, front_, np.array(tint), 'cement' if kind == 'block' else 'plaster', uvo)
        # a hedge ends where the mason built something for it to end against: a return as deep as the hedge and as high. Without it one looks into its dark side
        if kind in ('fence', 'net') and green:
            for e, sg in ((a, 1), (b, -1)):
                if .3 < e < L - .3 and not (e == a and S.lots and S.lots[-1][2] == 'plaster'): continue
                q = at(e - sg * .06); d = at(min(e + .5, L)) - at(max(e - .5, 0)); U = unit(v3(d[0], 0, d[1])); n = np.cross(U, UP); c = road.at(road.project(q[None])[0][0])[0]; n = n if (c - q) @ n[[0, 2]] > 0 else -n; g = float(plan.y(*q)); U = np.cross(UP, n); tall = h + (1.85 if style != 'railing' else rh + .1); low = g - .3
                bag.box("rich_" + S.chunk([q]), "plaster", v3(q[0], 0, q[1]) + UP * ((low + g + tall) / 2) - n * .36, U, UP, n, (.40, g + tall - low, 1.10), bevel=.02, tint=(*tint, age), mask=(.35, .25, .3, 0), dens=9, faces="lrfb", uv0=rng2.uniform(0, 30, 2)); bag.box("rich_" + S.chunk([q]), "sill", v3(q[0], g + tall + .035, q[1]) - n * .36, U, UP, n, (.50, .07, 1.20), bevel=.015, tint=(*hexrgb("#b0a794"), .8), mask=(.3, 0, .4, .4), dens=8, faces="ulrfbd")
        if long and a > .3 and kind != 'hedge':      # where one owner ends and the next begins: a pier, or two walls look like two sheets of paper
            q = at(a); d = at(min(a + .5, L)) - at(max(a - .5, 0)); U = unit(v3(d[0], 0, d[1])); n = np.cross(U, UP); c = road.at(road.project(q[None])[0][0])[0]; n = n if (c - q) @ n[[0, 2]] > 0 else -n; g = float(plan.y(*q)); pier(S, "rich_" + S.chunk([q]), v3(q[0], 0, q[1]), np.cross(UP, n), n, g, g + max(h, was) + .10, (.62, .585, .52), .8, rng2)
        was = h; S.lots.append((a, b, kind))

# what the sun leaves of a poster is grey paper with a memory of colour (sRGB)
PAPER = [(.74, .72, .66), (.70, .69, .66), (.76, .70, .55), (.66, .52, .46), (.56, .62, .66), (.78, .77, .73), (.62, .66, .60), (.50, .50, .50)]
def story(S, ch, O, U, N, l, ground, y0, top, chart, tint, mat, uvo, only=None):
    """What forty years leave on a wall nobody looks after: names over names from the pavement to the reach of an arm, posters torn off posters, a hole filled
    with another plaster, the pipe of a drain. Drawn on the light of the wall behind (`chart`), and only on a computer."""
    import shapely
    from shapely.geometry import Polygon, Point, box as sbox
    from shapely.affinity import rotate
    from .ground import earclip, polys
    from .skin import lost
    rng = np.random.default_rng(int(abs(O[0] * 577 + O[2] * 263)) + 17 + (int(only[0] * 97) + 1 if only else 0)); bag = S.bag; at = lambda u, y, o: O + U * u + UP * y + N * o; flip = np.cross(U, UP) @ N < 0
    def sheet(g, mat_, col, o, mask=(.1, .1, 0, 0), age=.4):
        for p in polys(g.intersection(sbox(.02, y0, l - .02, top - .04))):
            if p.area < .002: continue
            V, F = earclip(p); a = V[F]; turn = ((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]) < 0) ^ flip; F = np.where(turn[:, None], F[:, ::-1], F); bag.add(ch, mat_, [at(u, y, o) for u, y in V], N, F, V + uvo, (*np.clip(col, 0, 1), age), mask, V - [0, y0], chart + LENT)
    def crowd(u, n):
        S.desk = "rich_"
        for _ in range(n):
            q = min(rng.uniform(.55, 1.45), l - .2, (top - max(ground(0), ground(l)) - .12) / .8); x = float(np.clip(u + rng.normal(0, .45), q / 2 + .05, l - q / 2 - .05)); roof = top - ground(x) - q * .4 - .05      # nobody writes on the air above a wall
            if q < .35: continue
            S.decal(int(rng.choice([8, 9, 10, 11, 8])), at(x, ground(x) + float(np.clip(rng.normal(1.05, .36), q * .4 + .05, max(q * .4 + .05, min(1.9, roof)))), (.022 if what < .42 else .007) + .001 * rng.random()), U if not flip else -U, UP, q, q * .8)
        S.desk = ""
    u, what = rng.uniform(.8, l - .8), rng.random()
    if only: u, what = (only[0] + only[1]) / 2, 0      # between two windows there is room for posters and nothing else
    if what < .42:      # posters. Somebody tears them, somebody glues others on what is left
        W, H = .70, 1.00; n = int(rng.integers(2, 5)) if not only else max(1, min(3, int((only[1] - only[0]) / W))); x = u - (n - 1) * W / 2
        sheet(shapely.unary_union([rotate(sbox(x + k * W - W * .56, ground(u) + .62, x + k * W + W * .56, ground(u) + .72 + H * rng.uniform(.9, 1.15)), rng.normal(0, 2)) for k in range(n)]), mat, tint * .92, .0025, age=.3)      # the glue has kept the dirt
        for layer in range(4):
            for k in range(n):
                if rng.random() < (.2, .3, .4, .55)[layer]: continue
                cx, cy = x + k * W + rng.normal(0, .035), ground(u) + .68 + H / 2 + rng.normal(0, .05); hw, hh = W * .49 * rng.choice([1, 1, .72]), H * .49 * rng.choice([1, 1, .7]); turn = rng.normal(0, 1.8); put = lambda q: rotate(q, turn, origin=(cx, cy)); left = put(sbox(cx - hw, cy - hh, cx + hw, cy + hh))
                for _ in range(int(rng.integers(0, 3)) + (layer < 2)):      # torn off in strips: narrow at the start, wider as they come down, the edge never straight
                    a = rng.choice([rng.uniform(-2.2, -.9), rng.uniform(.7, 2.4)]); d = np.array([np.cos(a), np.sin(a)]); c = np.array([cx, cy]) + rng.uniform(-.5, .5, 2) * [W, H]; long_, wd = rng.uniform(.25, .8), rng.uniform(.03, .15); g = np.linspace(0, 1, 9); q = np.array([-d[1], d[0]]); up = [c + d * long_ * t + q * (wd * (.25 + .9 * t) + rng.normal(0, .016)) for t in g]; dn = [c + d * long_ * t - q * (wd * (.2 + .6 * t) + rng.normal(0, .016)) for t in g]; left = left.difference(Polygon(up + dn[::-1]).buffer(0))
                if left.is_empty: continue
                o = .0045 + .0042 * layer + .0002 * k; ink = np.array(PAPER[rng.integers(len(PAPER))]) * rng.uniform(.82, 1.0); sheet(left, "cement", np.array((.80, .78, .72)) * rng.uniform(.86, 1.0), o, age=.5); face = left.buffer(-.011, join_style="mitre"); sheet(face, "cement", ink, o + .0013, age=.5)      # torn paper shows its white
        # what is underneath is only torn paper: black bars for words and pictures gave it away. On top, the ones that somebody can still read (scrawls.py)
        S.desk = "rich_"; along = -U if flip else U
        for k in range(n):
            if k and rng.random() < .3: continue
            a = np.radians(rng.normal(0, 1.4)); x_, y_, half = x + k * W + rng.normal(0, .03), ground(u) + .72 + H / 2 + rng.normal(0, .05), W * .66; y_ = min(y_, top - .06 - half)      # on a low wall it goes lower, and on a very low one there is none: from the road one read its back above the coping
            if y_ - half < ground(x_) + .08: continue
            S.decal(12, at(x_, y_, .0235 + .001 * k), along * np.cos(a) + UP * np.sin(a), UP * np.cos(a) - along * np.sin(a), W * .93, W * 1.32)
        S.desk = ""
        crowd(u + rng.choice([-1, 1]) * n * W * .6, int(rng.integers(1, 3)))
    elif what < .68:      # somebody filled a hole and never came back to paint it: the marks of the trowel are straight, more or less
        cx, cy = u, ground(u) + rng.uniform(.7, 1.6); hw, hh = rng.uniform(.4, .95), rng.uniform(.3, .75); P = [np.array([cx, cy]) + [np.sign(np.cos(a)) * hw * abs(np.cos(a)) ** .45, np.sign(np.sin(a)) * hh * abs(np.sin(a)) ** .45] * rng.uniform(.88, 1.08, 2) for a in np.linspace(0, 2 * np.pi, 15)[:-1]]; g = Polygon(P).buffer(0); c = np.array(tint[:3]) * .45 + np.array((.66, .64, .60)) * .55; sheet(g, "cement", c * .93, .0035, age=.6); sheet(g.buffer(-.05), "cement", c * rng.uniform(1.0, 1.08), .0045, age=.6); crowd(u, int(rng.integers(1, 4)))
    else: crowd(u, int(rng.integers(3, 6)))
    if only: return
    if rng.random() < .10:      # a drain of the garden behind, that comes over the wall and goes into the pavement
        x = float(np.clip(u + 1.1, .25, l - .25)); g = ground(x); T = dict(tint=hexrgb("#453f37"), mask=(.85, 0, 0, .8)); bag.tube(ch, "prop", [at(x, g - .1, .07), at(x, top - .30, .07), at(x, top - .20, .045), at(x, top - .17, -.05)], .042, 7, **T); [bag.tube(ch, "prop", [at(x, g + q, .07), at(x, g + q + .05, .07)], .052, 7, **T) for q in (.5, 1.5, top - g - .5)]
    if rng.random() < .55: S.desk = ""; sheet(lost(u - 1.0 if u > l / 2 else u + 1.0, ground(u) - .02, rng.uniform(.8, 1.8), rng.uniform(.25, .6), rng, 8), "cement", (np.array(tint[:3]) * .5 + np.array((.56, .53, .48)) * .5) * rng.uniform(.9, 1.05), .0035, age=.7)      # and at the foot it falls by itself
# strokes of a hand with a can: every letter in a box one high
HAND = {"A": [[(0, 1), (.33, 0), (.68, 1.02)], [(.1, .62), (.62, .58)]], "B": [[(.02, 1), (0, 0), (.45, .08), (.42, .42), (.05, .5), (.55, .6), (.5, .95), (0, 1)]], "C": [[(.62, .12), (.3, 0), (.02, .4), (.12, .9), (.6, .93)]], "D": [[(0, 0), (0, 1)], [(0, .02), (.55, .15), (.7, .5), (.5, .9), (-.05, 1)]],
    "E": [[(.62, .02), (.05, .05), (.04, .5), (.02, .98), (.66, .96)], [(.05, .5), (.5, .47)]], "I": [[(.12, 0), (.1, 1)]], "J": [[(.1, .02), (.75, 0)], [(.48, 0), (.5, .75), (.3, 1), (.02, .85)]], "M": [[(0, 1), (.1, 0), (.4, .6), (.72, 0), (.84, 1)]], "N": [[(0, 1), (.04, 0), (.6, .98), (.64, 0)]], "O": [[(.35, 0), (.02, .4), (.2, .98), (.62, .7), (.55, .1), (.3, .02)]],
    "R": [[(0, 1), (.03, 0)], [(.02, .03), (.6, .12), (.55, .45), (.05, .52), (.66, 1.02)]], "S": [[(.6, .1), (.25, 0), (.08, .28), (.55, .6), (.45, .95), (0, .92)]], "T": [[(0, .04), (.72, 0)], [(.36, .02), (.33, 1)]], "U": [[(.02, 0), (.05, .8), (.35, 1), (.6, .75), (.62, 0)]], "V": [[(0, 0), (.32, 1), (.66, -.02)]]}
SAID = (("A MARE", (.33, .07, .06)), ("DAJE", (.10, .12, .30)), ("TI AMO", (.42, .10, .20)), ("SCUSA", (.11, .11, .12)), ("TORNO SUBITO", (.13, .25, .17)), ("CIAO", (.10, .12, .30)), ("ESTATE", (.52, .27, .08)), ("NO", (.11, .11, .12)))
def scrawl(S, ch, word, tint, O, U, N, w, rng):
    """One word on one wall, once: written by a wrist that starts big, runs out of wall and slants. `O` is the middle of it."""
    from scipy.interpolate import CubicSpline
    n = len(word); step = w / n; tall = min(.62, step * 1.75); x = -w / 2; tilt = rng.normal(0, .05); V = np.cross(N, U)
    for i, ch_ in enumerate(word):
        k = (1.12 - .24 * i / n) * rng.uniform(.93, 1.07); up = rng.normal(0, .025) + tilt * x
        for st in HAND.get(ch_, []):
            q = np.array(st, float) + rng.normal(0, .03, (len(st), 2)); X, Y = x + q[:, 0] * step * 1.05 * k + (.5 - q[:, 1]) * .10 * tall, up + (.5 - q[:, 1]) * tall * k; t = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; m = max(3, int(t[-1] / .05)); u = np.linspace(0, t[-1], m); L = np.stack([CubicSpline(t, X, bc_type="natural")(u), CubicSpline(t, Y, bc_type="natural")(u)], 1); lines = [(L, .017)]
            if rng.random() < .4: e = L[-1]; lines.append((np.array([e, e - (0, .05), e - (.002, rng.uniform(.09, .26))]), .0045))      # it runs where the hand slowed down
            for L, r in lines:
                d = np.gradient(L, axis=0); d /= np.maximum(1e-9, np.linalg.norm(d, axis=1))[:, None]; g = np.stack([-d[:, 1], d[:, 0]], 1) * r * (1 + .22 * np.sin(np.arange(len(L)) * 1.3))[:, None]; a = np.vstack([L + g, L - g]); c = len(L); P = O + a[:, :1] * U + a[:, 1:] * V + N * .004; F = [z for j in range(c - 1) for z in ((j, j + c, j + c + 1), (j, j + c + 1, j + 1))]; f = np.cross(P[F[0][1]] - P[F[0][0]], P[F[0][2]] - P[F[0][0]]); F = F if f @ N > 0 else [z[::-1] for z in F]
                S.bag.add(ch, "prop", P, N, F, a, (*tint, .5), (.8, 0, 0, .35))
        x += step * (.6 if ch_ == " " else 1)

def apron(S, ch, O, U, N, l, g, road):
    """What a mason pours in front of a gate: level under it, then down to the road, a little rounded where feet and wheels pass."""
    us = np.r_[-.012, 0, .02, np.linspace(0, l, max(2, int(np.ceil(l / .5))) + 1)[1:-1], l - .02, l, l + .012]; Q = O[[0, 2]] + us[:, None] * U[[0, 2]]; T = road.project(Q)[1]; free = np.abs(T) - road.width / 2 - (road.walkL if T.mean() > 0 else road.walkR); y = lambda X: S.plan.y(X[..., 0], X[..., 1])
    if free.max() < .15 or free.min() < 0: S.bag.quad(ch, "cement", O + UP * (g + .02) + N * .3, U, -N, l, .6, tint=(.5, .485, .46, .8), dens=8); return
    road_ = free.max() < 2.6; R = free + .04 if road_ else np.full(len(us), 1.0); f = np.array([0, .1, .3, .55, .8, 1]); D = np.concatenate([np.full((len(us), 1), -.3), f * (R[:, None] - .03), R[:, None], R[:, None] + .012], 1)      # how far from the line of the wall
    X = Q[:, None] + D[..., None] * N[[0, 2]]; low = y(X); k = np.clip((D - .12) / np.maximum(.1, R[:, None] - .12), 0, 1); H = (g + .02) * (1 - k ** 1.2) + (low + (.013 if road_ else -.03)) * k ** 1.2; H = np.maximum(H, low + (.013 if road_ else -.03)); H[:, -1] = low[:, -1] - .06; H[0] = low[0] - .06; H[-1] = low[-1] - .06
    P = np.stack([X[..., 0], H, X[..., 1]], -1); g_ = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); g_ /= np.maximum(1e-9, np.linalg.norm(g_, axis=-1))[..., None]; g_ *= np.sign(np.median(g_[..., 1])); a, b = D.shape; i, j = (q.ravel() for q in np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")); q = i * b + j
    F = np.concatenate([np.stack([q, q + 1, q + b + 1], 1), np.stack([q, q + b + 1, q + b], 1)]); V = P.reshape(-1, 3); c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); F = F[:, ::-1] if np.median(c[:, 1]) < 0 else F; L = np.stack([np.repeat(us - us[0], b), (D + .3).ravel()], 1)
    S.bag.add(ch, "cement", V, g_.reshape(-1, 3), F, L + O[[0, 2]] % 7, (.5, .485, .46, .8), (0, .5, 0, .3), L, S.bag.atlas.chart(l + .024, L[:, 1].max(), 10))

def pier(S, ch, p, U, N, g, top, tint, age, rng):
    h = top - g + .3; S.bag.box(ch, "plaster", p + UP * (top - h / 2), U, UP, N, (.34, h, .34), bevel=.02, tint=(*tint, age), mask=(.3, .1, .1, 0), dens=9, faces="lrfb", uv0=rng.uniform(0, 30, 2)); S.bag.box(ch, "sill", p + UP * (top + .035), U, UP, N, (.44, .07, .44), bevel=.015, tint=(*hexrgb("#b9b09e"), .8), dens=8)
