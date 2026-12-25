"""Garden walls, one owner at a time: plaster with a coping, or a low wall with an iron fence and green behind it.
The same hand builds the railing of a school, a chain-link fence and a plain hedge."""
import numpy as np
from .mesh import UP, v3, unit, hexrgb
from . import parts as K
from .borgata import PLASTER, IRON, shade

def doors(plan, w):
    """Where a car goes through a garden wall: the same sum that `garden` does, for whoever lays the kerb first."""
    pts = np.array(w["pts"], float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); L = s[-1]; k = np.linspace(0, L, max(3, int(L / .5))); at = np.stack([np.interp(k, s, pts[:, 0]), np.interp(k, s, pts[:, 1])], 1); out = []
    for b in plan.d["buildings"]:
        d = np.linalg.norm(at - (np.array(b["poly"][0]) + np.array(b["poly"][1])) / 2, axis=1); j = d.argmin()
        if d[j] < 7 and 2.5 < k[j] < L - 5.5: out.append(np.array([np.interp(k[j] + 3, s, pts[:, 0]), np.interp(k[j] + 3, s, pts[:, 1])]))
    return out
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
    was = 0.0
    for a, b, o in lots:
        q = at((a + b) / 2)
        if S.only is not None and not S.near(q, 14): continue
        kind = rng.choice(["plaster", "fence", "block"], p=[.5, .36, .14]); base = PLASTER[o[1].get("color", "cream")] if o and rng.random() < .6 else rng.choice(["#c9bda6", "#bfae92", "#c2b8a8", "#c7a98a", "#b9b2a4"]); tint = tuple(np.array(shade(base, rng)) * .9); age = float(np.clip(rng.beta(2.6, 1.8), .55 if plan.name == 'martes' else .3, 1)); iron = IRON[rng.integers(len(IRON))]; h = H + rng.uniform(-.25, .12) if kind != "fence" else rng.uniform(.5, .85); long = plan.name == 'minerva'; h = H if long and kind != 'fence' else h; own = rng2.uniform(0, 30), 0 if kind == 'block' else rng2.uniform(0, 30); holes = []; rh = 1.05; green = kind == "fence"
        if style == "railing": kind, h, (tint, iron) = "fence", .45 if H > 1.5 else .3, one; rh = H - h; green = rng.random() < .35
        elif style == "mesh": kind, h, rh, green = "net", .22, H - .25, rng.random() < .6
        elif style == "hedge": kind, h, green = "hedge", .16, True
        if o and o[0] > a + 2.2 and o[0] < b - 1.2: holes = [(o[0] - .5, o[0] + .5, "ped")] + ([(o[0] + 1.6, o[0] + 4.4, "car")] if b - o[0] > 5.5 else [])
        x = a; bays = []
        for g0, g1, t in holes + [(b, b, None)]:
            n = max(1, round((g0 - x) / (3.4 if kind != 'net' else 2.4))); bays += [(x + (g0 - x) * i / n, x + (g0 - x) * (i + 1) / n, "wall") for i in range(n)] if g0 - x > .25 else []; bays += [(g0, g1, t)] if t else []; x = g1
        for x0, x1, t in bays:
            A, B = at(x0), at(x1); U = v3(B[0] - A[0], 0, B[1] - A[1]); l = np.linalg.norm(U); U /= l; m = (A + B) / 2; T = road.project(m[None])[1][0]; c = road.at(road.project(m[None])[0][0])[0]; N = np.cross(U, UP); N = N if (c - m) @ N[[0, 2]] > 0 else -N
            back = N @ np.cross(U, UP) < 0
            if back: A, B, U = B, A, -U          # U to the right as seen from the road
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
            bag.panel(ch, mat, O + N * th / 2, U, UP, us, vs, None, (*tint, age), mask, 10, uv0=uvo); bag.panel(ch, mat, O + U * l - N * th / 2, -U, UP, [0, l], [y0, top], None, (*tint, age), None, 3, uv0=uvo + 5)
            end = top - y0 if x0 < a + .01 or x1 > b - .01 else .5      # where the owner changes too: two walls never meet well enough to hide the light between them
            for x, sg in ((0, -1), (l, 1)): bag.quad(ch, mat, O + U * x + UP * (top - end) + N * th / 2 * sg, -N * sg, UP, th, end, tint=(*tint, age), dens=6)      # shows where the wall steps down the hill
            bag.box(ch, "sill", O + U * l / 2 + UP * (top + .025 + sag[0]), U, unit(UP + N * .05), N, (l + .02, .055, th + rng.uniform(.06, .12)), bevel=.012, tint=(*hexrgb(rng.choice(["#b3ab9b", "#a9a296", "#beb29a"])), .8), mask=(0, 0, 0, 1), dens=8)
            if kind == "fence":
                k = max(1, round(l / 1.7))
                for i in range(k): r = round(l / k, 1); parts.place(f"fence_{r}_{rh:.2f}", K.rail(r, rh), O + U * (i * l / k) + UP * (top + .05), yaw, (l / k / r, 1, 1), iron, rng.random())
                if green: S.hedge(O - N * .45, U, l, top + .2, rng.uniform(1.0, 1.7) if style == "garden" else H - .9, g, rng)
            elif kind == "hedge": S.hedge(O, U, l, g, H + .25, g, rng)
            elif kind == "net":
                parts.place(f"netpost{rh:.1f}", K.netpost(rh), O + UP * (top + .03), yaw, 1, iron, rng.random()); bag.panel(ch, "net", O + UP * (top + .05), U, UP, [0, l], [0, rh], None, (*hexrgb(iron), .5), None, 1, lm=False)
                if green: S.hedge(O - N * .5, U, l, top, rng.uniform(.9, 1.6), g, rng)
            elif rng.random() < .5: S.over(O, U, N, l, top, rng)
            if kind in ('plaster', 'block') and l > 2.2 and rng.random() < .13: w = rng.uniform(1.0, 1.7); k = 6 + int(rng.integers(2)); said = S.__dict__.setdefault('said', []); u_, y_ = rng.uniform(w / 2, l - w / 2), rng.uniform(.75, 1.1); said.append(k); word = SAID[(len(said) - 1) % len(SAID)] if plan.name == "borgata" else None; k = k if k not in said[:-1] else 8 + (len(said) - 1) % 4; scrawl(S, "rich_" + ch, *word, O + U * u_ + UP * (g + y_) + N * (th / 2), U, N, w, np.random.default_rng(len(said))) if word else S.decal(k, O + U * u_ + UP * (g + y_) + N * (th / 2 + .004), U, UP, w, w * .8)      # a word is written once in a place, then only signatures
        if long and a > .3 and kind != 'hedge':      # where one owner ends and the next begins: a pier, or two walls look like two sheets of paper
            q = at(a); d = at(min(a + .5, L)) - at(max(a - .5, 0)); U = unit(v3(d[0], 0, d[1])); n = np.cross(U, UP); c = road.at(road.project(q[None])[0][0])[0]; n = n if (c - q) @ n[[0, 2]] > 0 else -n; g = float(plan.y(*q)); pier(S, "rich_" + S.chunk([q]), v3(q[0], 0, q[1]), np.cross(UP, n), n, g, g + max(h, was) + .10, (.62, .585, .52), .8, rng2)
        was = h; S.lots.append((a, b, kind))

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
