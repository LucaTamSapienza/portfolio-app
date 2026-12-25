"""What everybody knows from afar, at its real size: a dome above the roofs, the arches that brought the water to Rome.
Far ones are shapes against the light. The bay of the aqueduct that crosses the road is made to be ridden through."""
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from .mesh import UP, v3, unit, hexrgb

PLAIN = (1, 0, 0, 0)      # a far wall without windows
lin3 = lambda h, k=1.0: tuple(np.clip(np.array(hexrgb(h)) * k, 0, 1))

def lathe(S, ch, prof, c, n=32, tint=(1, 1, 1), turn=0.0, squash=1.0):
    """A profile [(radius, height), ...] from the ground up, turned around `c`. Each step keeps its own edge."""
    c = np.asarray(c, float); a = turn + np.arange(n + 1) / n * 2 * np.pi; d = np.stack([np.cos(a), np.zeros(n + 1), np.sin(a) * squash], 1)
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        if abs(r0 - r1) + abs(y0 - y1) < 1e-6: continue
        P = np.concatenate([c + d * r0 + UP * y0, c + d * r1 + UP * y1]); m = np.array([y1 - y0, r0 - r1]); m = m / np.linalg.norm(m); N = d * m[0] + UP * m[1]; i = np.arange(n); F = np.concatenate([np.stack([i, i + n + 1, i + n + 2], 1), np.stack([i, i + n + 2, i + 1], 1)])
        S.bag.add(ch, "far", P, np.concatenate([N, N]), F, np.stack([np.tile(a * max(r0, r1), 2), np.repeat([y0, y1], n + 1)], 1), (*tint, .4), PLAIN)
def block(S, ch, c, size, yaw=0.0, tint=(1, 1, 1), mask=PLAIN, faces="lrfbu", uv0=(0, 0)):
    U, W = v3(np.cos(yaw), 0, -np.sin(yaw)), v3(np.sin(yaw), 0, np.cos(yaw)); S.bag.box(ch, "far", np.asarray(c, float), U, UP, W, size, tint=(*tint, .4) if len(tint) == 3 else tint, mask=mask, faces=faces, lm=False, uv0=uv0)
def roof(S, ch, c, w, d, h, yaw, tint, hip=.5, over=.45):
    """Four slopes of tiles over a house `w` x `d`, ridge along the longer side."""
    if d > w: w, d, yaw = d, w, yaw + np.pi / 2
    U, W = v3(np.cos(yaw), 0, -np.sin(yaw)), v3(np.sin(yaw), 0, np.cos(yaw)); a, b, r = w / 2 + over, d / 2 + over, max(0.0, w / 2 - d / 2 * hip * 2); c = np.asarray(c, float); A, B, C, D = c - U * a - W * b, c + U * a - W * b, c + U * a + W * b, c - U * a + W * b; R0, R1 = c - U * r + UP * h, c + U * r + UP * h
    for q in ((D, C, R1, R0), (B, A, R0, R1), (C, B, R1), (A, D, R0)):
        q = np.array(q); n = unit(np.cross(q[1] - q[0], q[2] - q[0])); f = [(0, 1, 2), (0, 2, 3)][: len(q) - 2]
        if n[1] < 0: n, f = -n, [t[::-1] for t in f]
        S.bag.add(ch, "far", q, n, f, q[:, [0, 2]], (*tint, .4), PLAIN)

# ---- the dome ----
STONE, LEAD, DARK = "#cdbf9f", "#a3a8a4", "#5e564a"
def dome(S, at, yaw=0.0):
    """Saint Peter's, 136 metres to the top of the cross. `yaw` is where the facade looks."""
    O = np.asarray(at, float); U, W = v3(np.cos(yaw), 0, -np.sin(yaw)), v3(np.sin(yaw), 0, np.cos(yaw)); ch = "dome"; st, ld, dk = lin3(STONE), lin3(LEAD), lin3(DARK); P = lambda x, y, z: O + U * x + UP * y + W * z
    # the church under it: crossing, nave, facade with its attic, the two small domes
    block(S, ch, P(0, 22, 0), (138, 46, 46), yaw, st); block(S, ch, P(0, 22, 0), (62, 46, 132), yaw, st); block(S, ch, P(0, 22, 92), (60, 45, 74), yaw, st); block(S, ch, P(0, 23.5, 131), (115, 47, 12), yaw, st); block(S, ch, P(0, 49, 131), (46, 5, 8), yaw, st)
    roof(S, ch, P(0, 45, 92), 40, 74, 7, yaw, lin3("#a98a68")); block(S, ch, P(0, 48, 0), (66, 8, 66), yaw, st)
    for x in np.linspace(-52, 52, 13): block(S, ch, P(x, 49.6, 132), (1.6, 5.6, 1.6), yaw, st)      # the saints along the top
    for sx in (-1, 1):
        c = P(sx * 37, 0, 52); lathe(S, ch, [(9.6, 44), (9.6, 56), (10.4, 56.4), (10.4, 57.4), (8.8, 57.8)], c, 16, st); lathe(S, ch, [(8.8 * np.cos(t) + .2, 57.8 + 10.5 * np.sin(t)) for t in np.linspace(0, 1.36, 6)], c, 16, ld); lathe(S, ch, [(1.9, 67.5), (1.9, 72), (2.4, 72.2), (.1, 75.5)], c, 8, st)
        for k in range(8): a = (k + .5) / 8 * 2 * np.pi; block(S, ch, c + v3(np.cos(a), 0, np.sin(a)) * 9.9 + UP * 50, (3.0, 8, 1.2), -a + np.pi / 2, dk, faces="f")
    lathe(S, ch, [(32, 46), (32, 53), (30, 53.4)], O, 32, st)
    # drum: a dark wall between sixteen pairs of columns that carry nothing but their own shadow
    lathe(S, ch, [(24.6, 53), (24.6, 70.4), (26.2, 70.6), (26.2, 72.2), (25.4, 72.4), (25.4, 77.4), (26.6, 77.8), (26.6, 78.8), (24.9, 79)], O, 48, st)
    for k in range(16):
        a = (k + .5) / 16 * 2 * np.pi; d = v3(np.cos(a), 0, np.sin(a)); t = np.cross(UP, d); q = -a + np.pi / 2
        block(S, ch, O + d * 26.6 + UP * 61.6, (4.6, 16.4, 3.6), q, st, faces="lrf"); block(S, ch, O + d * 27.4 + UP * 71.2, (5.4, 2.2, 5.0), q, st)
        for s in (-1, 1): S.bag.tube(ch, "far", [O + d * 29.0 + t * s * 1.45 + UP * 54.2, O + d * 29.0 + t * s * 1.45 + UP * 70], .82, 6, tint=(*st, .4), mask=PLAIN)
        b = k / 16 * 2 * np.pi; e = v3(np.cos(b), 0, np.sin(b)); block(S, ch, O + e * 25.4 + UP * 61.5, (3.6, 8.6, 1.4), -b + np.pi / 2, dk, faces="f"); block(S, ch, O + e * 25.9 + UP * 67.2, (4.6, 1.3, 2.0), -b + np.pi / 2, st, faces="fud"); block(S, ch, O + e * 25.9 + UP * 75, (3.0, 2.4, 1.6), -b + np.pi / 2, dk, faces="f")
    # the shell: an arc of a circle whose centre is on the other side, so the top is a little pointed
    R, off, y0 = 30.4, 5.7, 79.0; hs = R * np.sin(np.linspace(0, 1.17, 11)); arc = [(np.sqrt(R * R - h * h) - off, y0 + h) for h in hs]; lathe(S, ch, arc, O, 48, ld)
    for k in range(16):
        a = (k + .5) / 16 * 2 * np.pi; d = v3(np.cos(a), 0, np.sin(a)); t = np.cross(UP, d); Q, N, F = [], [], []
        for i, (r, y) in enumerate(arc):
            w = .95 * (.45 + .55 * r / arc[0][0]); p = O + d * r + UP * y; n = unit(d * (r + off) + UP * (y - y0)); Q += [p - t * w, p - t * w * .8 + n * .95, p + t * w * .8 + n * .95, p + t * w]; N += [unit(-t + n * .3), n, n, unit(t + n * .3)]
            if i: j = (i - 1) * 4; F += [x for m in range(3) for x in ((j + m, j + m + 4, j + m + 5), (j + m, j + m + 5, j + m + 1))]
        Q = np.array(Q); g = np.cross(Q[F[2][1]] - Q[F[2][0]], Q[F[2][2]] - Q[F[2][0]]); F = F if g @ N[1] > 0 else [f[::-1] for f in F]; S.bag.add(ch, "far", Q, N, F, np.zeros((len(Q), 2)), (*lin3("#b9bab0"), .4), PLAIN)
        b = k / 16 * 2 * np.pi; e = v3(np.cos(b), 0, np.sin(b))
        for h, w, l in ((5.0, 2.6, 3.2), (13.0, 2.0, 2.4), (20.0, 1.4, 1.6)): r = np.sqrt(R * R - h * h) - off; block(S, ch, O + e * (r + .1) + UP * (y0 + h), (w, l, 2.2), -b + np.pi / 2, dk, faces="lrfu")
    lathe(S, ch, [(6.4, 106.2), (7.6, 106.6), (7.6, 107.8), (4.0, 108), (3.5, 108.2), (3.5, 117.4), (5.2, 117.8), (5.2, 118.8), (3.7, 119.2), (3.4, 121.4), (2.0, 122.4), (1.3, 127.2), (.5, 128.2)], O, 24, st)
    for k in range(16): a = (k + .5) / 16 * 2 * np.pi; d = v3(np.cos(a), 0, np.sin(a)); block(S, ch, O + d * 4.4 + UP * 112.8, (.62, 9.4, 1.3), -a + np.pi / 2, st, faces="lrf"); b = k / 16 * 2 * np.pi; block(S, ch, O + v3(np.cos(b), 0, np.sin(b)) * 3.7 + UP * 112.6, (.7, 7, .5), -b + np.pi / 2, dk, faces="f")
    lathe(S, ch, [(1.25 * np.sin(t), 129.2 - 1.25 * np.cos(t)) for t in np.linspace(.02, 3.12, 7)], O, 10, lin3("#b79a5a")); block(S, ch, P(0, 133.2, 0), (.42, 5.6, .42), yaw, dk); block(S, ch, P(0, 134.2, 0), (2.9, .42, .42), yaw, dk)

def church(S, ch, c, k, yaw, rng):
    """One of the other domes: there are nine hundred churches down there."""
    c = np.asarray(c, float); st = lin3(rng.choice(["#cbb48c", "#c9a477", "#d3c4a6"])); ld = lin3(rng.choice(["#8d9594", "#9a8f7c"])); h = 17 * k; f = v3(np.sin(yaw), 0, np.cos(yaw)); block(S, ch, c + f * 9 * k + UP * h / 2, (17 * k, h, 34 * k), yaw, st); roof(S, ch, c + f * 9 * k + UP * h, 17 * k, 34 * k, 4 * k, yaw, lin3("#a06a48")); block(S, ch, c + f * 26 * k + UP * (h * .62), (19 * k, h * 1.24, 1.6 * k), yaw, st)
    lathe(S, ch, [(6.6 * k, h - 1), (6.6 * k, h + 8 * k), (7.3 * k, h + 8.3 * k), (7.3 * k, h + 9 * k), (6.5 * k, h + 9.2 * k)], c, 12, st); lathe(S, ch, [(6.5 * k * np.cos(t), h + 9.2 * k + 7.6 * k * np.sin(t)) for t in np.linspace(0, 1.38, 6)], c, 12, ld); lathe(S, ch, [(1.3 * k, h + 16.4 * k), (1.3 * k, h + 20 * k), (1.7 * k, h + 20.2 * k), (.05, h + 23.4 * k)], c, 6, st)
    for j in range(8): a = (j + .5) / 8 * 2 * np.pi; block(S, ch, c + v3(np.cos(a), 0, np.sin(a)) * 6.7 * k + UP * (h + 4.4 * k), (1.7 * k, 4.4 * k, .8), -a + np.pi / 2, lin3(DARK), faces="f")
def tower(S, ch, c, h, yaw):
    """A bell tower of brick, one floor of arches over the other."""
    b = lin3("#a97a55"); c = np.asarray(c, float); block(S, ch, c + UP * h / 2, (5.2, h, 5.2), yaw, b); roof(S, ch, c + UP * h, 5.2, 5.2, 2.4, yaw, lin3("#93583c"), over=.5)
    for y in np.arange(h * .42, h - 2, 4.6):
        block(S, ch, c + UP * (y - .9), (5.7, .5, 5.7), yaw, lin3("#cdb897"), faces="lrfbud")
        for q in range(4):
            a = yaw + q * np.pi / 2; f, r = v3(np.sin(a), 0, np.cos(a)), v3(np.cos(a), 0, -np.sin(a))
            for s in (-1, 1): block(S, ch, c + f * 2.35 + r * s * 1.05 + UP * (y + 1.1), (1.15, 2.6, .8), a, lin3("#2c2620"), faces="f")

# ---- the city under the hill ----
def panorama(S, w, base):
    """Roofs as far as the eye goes, with the dome in the middle of the light."""
    rng = np.random.default_rng(1506); E = v3(*w["eye"]); lo = base - w["depth"]; far_ = v3(0, 0, 1); road = S.plan.roads[w["road"]]; ways = [.12, .62, -.35]
    at = lambda deg, r: v3(E[0] + np.sin(np.radians(deg)) * r, lo, E[2] + np.cos(np.radians(deg)) * r); taken = []
    q = w["dome"]; O = at(q["angle"], q["distance"]) + UP * q.get("lift", 0); f = E - O; dome(S, O, float(np.arctan2(f[0], f[2])) + q.get("turn", 0)); taken.append(Point(O[0], O[2]).buffer(120))
    for deg, r, k in ((37, 262, .8), (20.5, 540, 1.25), (54, 330, 1.2), (4.5, 640, .95), (43, 690, 1.6), (72, 420, 1.1), (90, 330, .9)): c = at(deg, r); church(S, f"roofs{int(deg // 40)}", c, k, rng.uniform(0, 6), rng); taken.append(Point(c[0] , c[2]).buffer(17 * k))
    for deg, r, h in ((26.5, 290, 34), (15.5, 470, 36), (48, 460, 36), (62, 270, 31), (33, 600, 41)): c = at(deg, r); tower(S, f"roofs{int(deg // 40)}", c, h, rng.uniform(0, 1.5)); taken.append(Point(c[0], c[2]).buffer(6))
    # houses by rings: the nearer the finer. Nobody can see a street from up here, only that there are streets: old blocks lean on each other,
    # so each house is wider than its place and its roof cuts into the next one, a floor higher or lower
    parks = [(56, 175, 34), (30, 410, 52), (78, 260, 40)]; parks = [(at(d_, r_), k) for d_, r_, k in parks]; r = 62.0; n = 0
    while r < 1120:
        st = 12.6 + r * .0175; cnt = int(np.radians(150) * r / st)
        for i in range(cnt):
            deg = -14 + (i + rng.uniform(.2, .8)) * 150 / cnt; c = at(deg, r + rng.uniform(-.35, .35) * st)
            if road.project(c[[0, 2]][None])[1][0] < w["from"] + 26 and c[2] < 300: continue
            if any(t.contains(Point(c[0], c[2])) for t in taken): continue
            green = any(np.hypot(*(c - o)[[0, 2]]) < k for o, k in parks)
            if rng.random() < (.86 if green else .045):
                if r < 640:
                    for _ in range(3 if green else 1): S.parts.place(f"farpine{rng.integers(2)}", pine(int(rng.integers(2))), c + v3(*(rng.uniform(-.6, .6, 3) * st * green)) * [1, 0, 1] + UP * rng.uniform(-1, 3), rng.uniform(0, 6), (rng.uniform(.8, 1.2), rng.uniform(.9, 1.45), rng.uniform(.8, 1.2)), "#ffffff", rng.random())
                continue
            zone = int((np.sin(c[0] * .008) + np.cos(c[2] * .007)) * 1.4 + 1.5) % 3; yaw = ways[zone] + rng.normal(0, .025) + (np.pi / 2 if rng.random() < .45 else 0); wd, dp = st * rng.uniform(.98, 1.42), st * rng.uniform(.74, 1.04); h = rng.choice([3, 4, 4, 5, 5, 6]) * 3.3 + rng.uniform(0, 1.8); near = r < 430; ch = f"roofs{max(0, int(deg // 40))}{'f' if r > 480 else ''}"
            col = np.array(lin3(rng.choice(["#d8b096", "#cf9c86", "#dcc4b2", "#c48a74", "#dfcec2", "#cda28a", "#c6917a"]), rng.uniform(.82, 1.04))); uv = rng.integers(0, 40, 2) * np.array([3.0, 3.15]); U, W = v3(np.cos(yaw), 0, -np.sin(yaw)), v3(np.sin(yaw), 0, np.cos(yaw)); on = lambda x, y, z: c + U * x * wd / 2 + W * z * dp / 2 + UP * (h + y)
            block(S, ch, c + UP * h / 2, (wd, h, dp), yaw, (*col, rng.random()), mask=(0, ((uv[1] + h) % 32) / 32, 0, 0) if r < 480 else PLAIN, faces="lrfb", uv0=uv)
            if rng.random() < .7:
                tiles = lin3(rng.choice(["#8f6853", "#9c7763", "#7d5a49", "#a4826c", "#927060", "#86604c"]), rng.uniform(.8, 1.14)); top = rng.uniform(1.7, 2.9); roof(S, ch, c + UP * h, wd, dp, top, yaw, tiles, hip=rng.choice([0, .5, .5]))
                if near and rng.random() < .3: a = on(rng.uniform(-.4, .4), top * .5, rng.uniform(-.3, .3)); block(S, ch, a + UP * .9, (3.6, 3.0, 3.1), yaw, tuple(col)); roof(S, ch, a + UP * 2.4, 3.6, 3.1, .9, yaw, tiles, over=.35)     # the little room on top, with the best view of all
            else:
                # a terrace: a parapet, the room of the stairs, the plants somebody carries water to
                block(S, ch, c + UP * (h + .4), (wd, .8, dp), yaw, tuple(col * .96)); top = .8; block(S, ch, on(rng.uniform(-.5, .5), 2.0, rng.uniform(-.4, .4)), (wd * rng.uniform(.22, .4), 2.7, dp * rng.uniform(.3, .5)), yaw, tuple(col * .95))
                for _ in range(rng.integers(2, 7) if near else 0): k = rng.uniform(.7, 1.6); block(S, ch, on(rng.uniform(-.9, .9), .8 + k * .4, rng.choice([-.86, .86])), (k * 1.3, k, k * 1.1), rng.uniform(0, 3), lin3(rng.choice(["#46522f", "#55603a", "#3a4629"])))
            for _ in range(rng.integers(1, 4) if near else 0): k = rng.uniform(.9, 1.9); block(S, ch, on(rng.uniform(-.8, .8), top * .4 + k / 2, rng.uniform(-.7, .7)), (.62, k + top * .6, .62), yaw, lin3(rng.choice(["#a98469", "#c2a98c", "#8f7466"])))
            if r < 210 and rng.random() < .6: a = on(rng.uniform(-.7, .7), top, rng.uniform(-.5, .5)); block(S, ch, a + UP * 1.5, (.07, 3.4, .07), yaw, lin3("#4c4844")); block(S, ch, a + UP * 2.9, (1.5, .06, .06), yaw + .5, lin3("#4c4844")); block(S, ch, a + UP * 2.5, (1.0, .06, .06), yaw + .5, lin3("#4c4844"))
            n += 1
        r += st * .9
    # the hills behind, in two tones of air
    for rad, high, tint, sd in ((1180, 30, "#5c6250", 3), (1560, 62, "#6b6d64", 8)):
        g = np.random.default_rng(sd); ph = g.uniform(0, 6, 5); deg = np.linspace(-24, 146, 86); top = np.array([lo + high * (.62 + .2 * np.sin(a * .055 + ph[0]) + .13 * np.sin(a * .16 + ph[1]) + .05 * np.sin(a * .47 + ph[2]) + .035 * np.sin(a * 1.3 + ph[3])) + 14 for a in deg]); A = np.array([at(a, rad) for a in deg]); lowv, topv = A - UP * 14, A.copy(); topv[:, 1] = top; k = len(deg); i = np.arange(k - 1); N = np.tile(unit(E - at(60, rad)) + UP * .4, (2 * k, 1)); F = np.concatenate([np.stack([i, i + k, i + k + 1], 1), np.stack([i, i + k + 1, i + 1], 1)]); V = np.concatenate([lowv, topv]); t = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]]); F = F if t @ N[0] > 0 else F[:, ::-1]
        S.bag.add("hills", "far", V, N / np.linalg.norm(N[0]), F, np.stack([np.tile(deg * 20, 2), np.repeat([0, 60], k)], 1), (*lin3(tint), .4), PLAIN)
    return n
def pine(seed):
    from .far import pine as p
    return p(seed)

# ---- the aqueduct ----
PIER, SPAN, DEPTH = 3.35, 5.55, 3.15
TUFF, BRICK = ("tuff", (1.0, .94, .84, .7)), ("brick", (.95, .86, .76, .75))
def rough(poly, L, rng, amp, step):
    """The edge of old stone: chipped at every block. The ends of a run stay straight, the next one starts there."""
    out = []
    for ring in [poly.exterior, *poly.interiors]:
        q = np.array(ring.coords)[:-1]; R = []
        for a, b in zip(q, np.roll(q, -1, 0)): m = max(1, int(np.linalg.norm(b - a) / step)); R += [a + (b - a) * i / m for i in range(m)]
        R = np.array(R); g = rng.normal(0, amp, R.shape) + np.repeat(rng.normal(0, amp * 1.3, (len(R) // 3 + 1, 2)), 3, 0)[: len(R)]; g[(np.abs(R[:, 0]) < .02) | (np.abs(R[:, 0] - L) < .02)] = 0; out.append(R + g)
    p = Polygon(out[0], out[1:]); return p if p.is_valid else p.buffer(0)
def slab(S, ch, poly, A, U3, N3, depth, skin, foot=None, top=0.0, dens=0.0, age=0.0):
    """A flat drawing of a wall (metres along, metres up) made `depth` thick around the line from A."""
    from .ground import earclip
    near = dens > 0; mat, tint = skin if near else ("far", (*lin3("#a88e6b"), .4)); O = v3(A[0], 0, A[1]); shift = float(A @ U3[[0, 2]])
    for p in getattr(poly, "geoms", [poly]):
        if p.geom_type != "Polygon" or p.area < 1: continue
        V, F = earclip(p); b = p.bounds
        for s in (1, -1):
            P = O + V[:, :1] * U3 + V[:, 1:] * UP + N3 * s * depth / 2; n = N3 * s; t = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) @ n; f = np.where((t > 0)[:, None], F, F[:, ::-1])
            M = np.array([(.35, np.clip(1 - (y - foot(x)) / 1.6, 0, 1) * .8, np.clip(1 - (top - y) / 6, 0, 1) * .75, 0) for x, y in V]) if near else PLAIN
            S.bag.add(ch, mat, P, n, f, V + np.array([shift, 0]), tint, M, V - np.array(b[:2]) if near else None, S.bag.atlas.chart(b[2] - b[0], b[3] - b[1], dens) if near else -1)
        for ring in [p.exterior, *p.interiors]:
            c = np.array(ring.coords)[:-1]
            if Polygon(c).exterior.is_ccw != (ring is p.exterior): c = c[::-1]      # so that the open side is always on the right
            c2 = np.roll(c, -1, 0); e = c2 - c; l = np.linalg.norm(e, axis=1); d = np.concatenate([[0], np.cumsum(l)]); nn = np.stack([e[:, 1], -e[:, 0]], 1) / np.maximum(l, 1e-6)[:, None]; Q, NN, uv, LL = [], [], [], []
            for i in range(len(c)):
                n3 = U3 * nn[i, 0] + UP * nn[i, 1]
                for (x, y), dd in ((c[i], d[i]), (c2[i], d[i + 1])):
                    for s in (-1, 1): Q.append(O + U3 * x + UP * y + N3 * s * depth / 2); NN.append(n3); uv.append((s * depth / 2 + 7, y) if abs(nn[i, 0]) > .6 else (x + shift, s * depth / 2)); LL.append((dd, (s + 1) / 2 * depth))
            j = np.arange(len(c))[:, None] * 4; Q = np.array(Q); k = int(np.argmax(l)) * 4; f = np.concatenate([j + np.array([0, 2, 3]), j + np.array([0, 3, 1])]); f = f if np.cross(Q[k + 2] - Q[k], Q[k + 3] - Q[k]) @ NN[k] > 0 else f[:, ::-1]
            S.bag.add(ch, mat, Q, NN, f, uv, tint, (.4, 0, .15, 0) if near else PLAIN, LL if near else None, S.bag.atlas.chart(float(d[-1]), depth, dens * .85) if near else -1)
def gate(a, b, spring, low, n=15):
    r = (b - a) / 2; return Polygon([(a, low), *[((a + b) / 2 - np.cos(t) * r, spring + np.sin(t) * r) for t in np.linspace(0, np.pi, n)], (b, low)])
def aqueduct(S, w, base):
    """Aqua Claudia as two thousand years left it: blocks of tuff, a bay gone here and there. One bay is wider and has a road in it."""
    from .far import ground_y
    from .green import hanging
    pts = np.array(w["pts"], float); leg = w["cross"]["leg"]; c = np.array(w["cross"]["at"], float); half = w["cross"]["span"] / 2; rng = np.random.default_rng(52); top = w["top"]; pitch = PIER + SPAN
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        near = i == leg - 1; L = float(np.linalg.norm(b - a)); U = (b - a) / L; U3 = v3(U[0], 0, U[1]); N3 = np.cross(U3, UP); at = lambda u, y, out=0.0: v3(a[0], 0, a[1]) + U3 * u + UP * y + N3 * out; g = (lambda u: float(S.plan.y(*(a + U * u)))) if near else (lambda u: ground_y(S, *(a + U * u), base)); low = min(g(0), g(L), g(L / 2)) - 1.2; spring = top - 4.7 - SPAN / 2; ch = f"aqueduct{i}"
        if near:
            m = float((c - a) @ U); bays = [(m - half, m + half, top - 5.6 - half)]; x = m + half
            while x + pitch < L - 1: bays.append((x + PIER, x + pitch, spring)); x += pitch
            x = m - half
            while x - pitch > 1: bays.insert(0, (x - pitch, x - PIER, spring)); x -= pitch
        else: n = int((L - PIER) // pitch); o = (L - n * pitch - PIER) / 2; bays = [(o + PIER + k * pitch, o + (k + 1) * pitch, spring) for k in range(n)]
        body = sbox(0, low, L, top).difference(unary_union([gate(*q, low - 2) for q in bays])); bites = [Polygon([(0, top + 3), *[(x, top - rng.uniform(0, .9)) for x in np.arange(0, L + 1.2, 1.2)], (L + 1.5, top + 3)])]; gone = set()
        for k, (p, q, sp) in enumerate(bays):      # which arches fell. Never the one over the road, nor its neighbours
            if near and abs((p + q) / 2 - m) < 14 or rng.random() < (.86 if near else .8): continue
            e, y = q + rng.integers(0, 2) * pitch + 1.2, sp - rng.uniform(1, 7); gone.add(k); bites.append(Polygon([(p - 1.2, top + 3), (p - 1.2, y + rng.uniform(0, 3)), (p + 1.4, y + rng.uniform(-1, 1)), ((p + e) / 2, y + rng.uniform(-1.5, .5)), (e - 1.4, y + rng.uniform(-1, 1)), (e, y + rng.uniform(0, 3)), (e, top + 3)]))
        body = body.difference(unary_union(bites)); slab(S, ch, rough(body, L, rng, .05, .62) if body.geom_type == "Polygon" else unary_union([rough(p, L, rng, .05 if near else .1, .62 if near else 1.3) for p in body.geoms if p.area > 2]), a, U3, N3, DEPTH, TUFF, g, top, 2.4 if near else 0)
        for k, (p, q, sp) in enumerate(bays):
            if near and (abs((p + q) / 2 - m) < .1 or rng.random() < .3) and k not in gone:      # patched with brick before it was old
                slab(S, ch + "b", rough(gate(p, q, sp, low).difference(gate(p + .62, q - .62, sp, low - 2)), L, rng, .02, .8), a, U3, N3, DEPTH - .5, BRICK, g, top, 2.4)
            for u in (p - PIER / 2,) + ((q + PIER / 2,) if k == len(bays) - 1 else ()):      # where the arches spring, a course of longer stones
                if body.contains(sbox(u - .4, sp - .7, u + .4, sp - .1)): S.bag.box(ch, "tuff" if near else "far", at(u, sp - .4), U3, UP, N3, (PIER + .34, .52, DEPTH + .42), bevel=.05 if near else 0, tint=(*TUFF[1][:3], .8) if near else (*lin3("#b79b74"), .4), mask=(.6, 0, .3, 0) if near else PLAIN, dens=3, faces="fblrud", lm=near)
                if near: S.anchors.setdefault("piers", []).append([*[round(float(v), 2) for v in at(u, 0)[[0, 2]]], 2.05])
        for y0, h, out in ((top - 2.85, .34, .26),):      # the channel is up there: one long line holds the ruin together
            for u in np.arange(.2, L - .2, 2.6):
                v = min(L - .1, u + 2.6)
                if body.contains(sbox(u, y0 - .3, v, y0 + h + .3)): S.bag.box(ch, "tuff" if near else "far", at((u + v) / 2, y0 + h / 2), U3, UP, N3, (v - u - .04, h, DEPTH + 2 * out), bevel=.04 if near else 0, tint=(*TUFF[1][:3], .8) if near else (*lin3("#b79b74"), .4), mask=(.6, 0, .3, 0) if near else PLAIN, dens=3, faces="fbud", lm=near)
        for k in range(int(L * (1.2 if near else 0))):      # what grows on it
            u = rng.uniform(.5, L - .5); y = top + .1
            while y > low + 5 and not body.contains(Point(u, y - .15)): y -= .2
            if rng.random() < .72: S.G.rough(at(u, y - .1, rng.uniform(-1.3, 1.3)), rng, .75)
            else: s = rng.choice([-1, 1]); S.parts.place(f"creeper{int(rng.integers(3))}", hanging(20 + int(rng.integers(3))), at(u, y - .05, s * (DEPTH / 2 - .1)), float(np.arctan2(N3[0] * s, N3[2] * s)), rng.uniform(.9, 1.7), "#ffffff", rng.random())
        if i: S.bag.box(ch, "far", v3(a[0], (low + top) / 2 - .3, a[1]), U3, UP, N3, (4.4, top - low - .6, 4.4), tint=(*lin3("#a88e6b"), .4), mask=PLAIN, faces="lrfbu", lm=False)

def build(S, base):
    for w in S.plan.d.get("landmarks", []): {"aqueduct": aqueduct, "panorama": panorama}[w["type"]](S, w, base)
def room(plan, r):
    """Ground that belongs to a landmark: nobody built there, or the arches would frame blocks of flats and not the sky."""
    return unary_union([LineString([p for p in w["pts"]]).buffer(r) for w in plan.d.get("landmarks", []) if w["type"] == "aqueduct"])
