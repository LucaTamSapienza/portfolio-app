"""Mouths of the tunnels seen from outside: a stone arch in a retaining wall, the bank of earth over it, a fence on top.
The bore itself belongs to the game (src/world/tunnel.ts): here only its outline is needed, to keep the ground out of it."""
import numpy as np
from shapely.geometry import Polygon, box as sbox, LineString, Point
from shapely.ops import unary_union
from .mesh import UP, v3, unit, hexrgb
from . import parts as K, green
from .borgata import IRON

HALF, JAMB, RISE, MODULE, RADIUS = 4.4, 2.6, 2.9, 12, 90      # as in src/world/bore.ts and tunnel.ts
APPROACH = [0, 0] + [1] * 11
FRONT = .7            # the wall stands this far before the first piece of the bore
LOOK = {"borgata": ("plaster", (.60, .565, .50), "#b5ad9b"), "sanlorenzo": ("brick", (.86, .80, .74), "#bcb29c"), "martes": ("cement", (.62, .59, .54), "#aaa497"), "minerva": ("slab", (.78, .73, .635), "#cfc6b2"), "colosseo": ("tuff", (1.0, .95, .9), "#bdb29a")}

class Bore:
    def __init__(s, id, p):
        s.id, s.y = id, p["y"]; s.p0 = np.array([p["x"], p["z"]], float); s.yaw0 = p["yaw"]; s.pose = [(s.p0, s.yaw0)]
        s.bends = [b * p.get("turn", 1) for b in APPROACH]
        for b in s.bends: s.pose.append(s.inside(*s.pose[-1], b, MODULE))
        s.length = MODULE * len(APPROACH); s.hole = s.strip(HALF + .12, -.02); s.zone = s.strip(20, -1.5)
    @staticmethod
    def inside(p, yaw, bend, d, lat=0.0):
        a = bend * d / RADIUS; u, w = (bend * RADIUS * (1 - np.cos(a)) + lat * np.cos(a), bend * RADIUS * np.sin(a) - lat * np.sin(a)) if bend else (lat, d); sn, cs = np.sin(yaw), np.cos(yaw); return np.array([p[0] + u * cs + w * sn, p[1] - u * sn + w * cs]), yaw + a
    def at(s, d, lat=0.0):
        """(point, heading) at `d` metres inside; negative is outside, straight ahead of the mouth."""
        i = int(np.clip(d // MODULE, 0, len(APPROACH) - 1)); return s.inside(*s.pose[i], s.bends[i] if d >= 0 else 0, d - i * MODULE, lat)
    def strip(s, half, d0, d1=None): D = np.linspace(d0, d1 or s.length, 80); return Polygon([s.at(d, half)[0] for d in D] + [s.at(d, -half)[0] for d in D[::-1]]).buffer(0)
    def depth(s, X):
        """Metres before the mouth for points of the plan (positive outside)."""
        f = np.array([np.sin(s.yaw0), np.cos(s.yaw0)]); return -(np.atleast_2d(X) - s.p0) @ f

def arch(half=HALF, jamb=JAMB, rise=RISE, n=28, y0=-.6): a = np.linspace(0, np.pi, n + 1); return [(half, y0)] + [(half * np.cos(t), jamb + rise * np.sin(t)) for t in a] + [(-half, y0)]
def slope(l, flat, foot, H, low): t = np.clip((np.abs(l) - flat) / (foot - flat), 0, 1); return low + (H - low) * (1 - t * t * (3 - 2 * t))

def build(S):
    from .ground import earclip, polys
    solid = unary_union([Polygon(b["poly"]).buffer(.4) for b in S.plan.d["buildings"] if b.get("solid", True)] or [Point(1e6, 0)])
    for B in S.plan.bores:
        if not S.near(B.p0, 60): continue
        rng = np.random.default_rng(int(abs(B.p0[0] * 7 + B.p0[1] * 3)) + 5); mat, tint, stone = LOOK[S.plan.name]; f = v3(np.sin(B.yaw0), 0, np.cos(B.yaw0)); U = np.cross(UP, -f); N = -f; O = v3(B.p0[0], B.y, B.p0[1]) + N * FRONT; ch = f"mouth_{B.id}"; H = 7.7; reach = {}
        # U runs right for who looks at the mouth from outside
        for sg in (-1, 1):
            l = 17.0
            while l > 7 and LineString([(O + U * sg * 5)[[0, 2]], (O + U * sg * l)[[0, 2]]]).buffer(.6).intersects(solid): l -= .5
            reach[sg] = l
        xs = np.linspace(-reach[-1], reach[1], 41); prof = lambda x: slope(x, 7.2, 18, H, 1.0); face = Polygon([(xs[0], -.6)] + [(x, float(prof(x))) for x in xs] + [(xs[-1], -.6)]).difference(Polygon(arch()))
        ga = lambda x: float(S.plan.y(*(O + U * x)[[0, 2]])) - B.y; V, F, n = [], [], 0; x0, y0, x1, y1 = face.bounds
        for i in np.arange(np.floor(x0), x1, 1.6):
            for j in (-.6, .5, 1.5, 3, 4.5, 6, 7): 
                for q in polys(face.intersection(sbox(i, j, i + 1.6, {-.6: .5, .5: 1.5, 1.5: 3, 3: 4.5, 4.5: 6, 6: 7, 7: 9}[j]))): v, t = earclip(q); V.append(v); F.append(t + n); n += len(v)
        L = np.vstack(V); F = np.vstack(F); P = O + L[:, :1] * U + L[:, 1:] * UP; g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) @ N; F = np.where((g < 0)[:, None], F[:, ::-1], F); t = prof(L[:, 0]); M = np.stack([np.clip(1 - (t - L[:, 1]) / 2.2, 0, 1) * .9, np.clip(1 - L[:, 1] / .9, 0, 1), np.clip(1 - (t - L[:, 1]) / .5, 0, 1), 0 * t], 1)
        S.bag.add(ch, mat, P, N, F, L + 7, (*tint, .75), M, L - [x0, y0], S.bag.atlas.chart(x1 - x0, y1 - y0, 8))
        # the ring of the arch, block by block, and the short piece of vault between the wall and the bore
        A = np.array(arch(y0=0)); seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]); k = 31; col = np.array(hexrgb(stone))
        for i in range(k):
            m = (i + .5) * seg[-1] / k; p = np.array([np.interp(m, seg, A[:, 0]), np.interp(m, seg, A[:, 1])]); q = np.array([np.interp(m + .2, seg, A[:, 0]), np.interp(m + .2, seg, A[:, 1])]) - np.array([np.interp(m - .2, seg, A[:, 0]), np.interp(m - .2, seg, A[:, 1])]); q /= np.linalg.norm(q); out = np.array([q[1], -q[0]]); out = out if out @ (p - [0, 1.5]) > 0 else -out; key = i == k // 2; hh = .85 if key else .62 if i % 2 else .56; T, R = U * q[0] + UP * q[1], U * out[0] + UP * out[1]
            W = np.cross(T, R); T = T if W @ N > 0 else -T; S.bag.box(ch, "sill", O + U * p[0] + UP * p[1] + R * (hh / 2 - .03) - N * .12, T, R, N, (seg[-1] / k - .012, hh, .44 + (.1 if key else 0) + rng.uniform(0, .02)), bevel=.018, tint=(*(col * rng.uniform(.84, 1.06)), .85), mask=(.25, max(0, .8 - p[1]), 0, rng.random() * .2), dens=9, faces="fudlr", uv0=rng.uniform(0, 9, 2))
        A2 = np.array(arch()); Pn, Nn, Fq, Lq = [], [], [], []; run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A2, axis=0), axis=1))])
        for i, (x, y) in enumerate(A2):
            nn = unit(-U * x - UP * max(0, y - JAMB)); [(Pn.append(O + U * x + UP * y - N * d), Nn.append(nn), Lq.append((run[i], d))) for d in (0, FRONT + .08)]
            if i: b = 2 * i; Fq += [(b - 2, b, b + 1), (b - 2, b + 1, b - 1)]
        Pn, Fq = np.array(Pn), np.array(Fq); g = np.cross(Pn[Fq[:, 1]] - Pn[Fq[:, 0]], Pn[Fq[:, 2]] - Pn[Fq[:, 0]]); Fq = np.where(((g * np.array(Nn)[Fq[:, 0]]).sum(1) < 0)[:, None], Fq[:, ::-1], Fq); S.bag.add(ch, "cement", Pn, Nn, Fq, Lq, (.55, .52, .47, .9), (.3, .2, 0, 0), Lq, S.bag.atlas.chart(run[-1], FRONT + .08, 8))
        # coping that follows the wall down, a moulding over the arch, pilasters
        for a, b in zip(xs, xs[1:]): p, q = O + U * a + UP * prof(a), O + U * b + UP * prof(b); d = unit(q - p); S.bag.box(ch, "sill", (p + q) / 2 + UP * .06, d, unit(np.cross(N, d)), N, (np.linalg.norm(q - p) - .006, .17, .8), bevel=.02, tint=(*(col * rng.uniform(.84, 1.02)), .9), mask=(.2, 0, .1, rng.random() * .3), dens=7, faces="fudlr", uv0=rng.uniform(0, 9, 2))
        S.bag.sweep(ch, "sill", [O + U * -7.0 + UP * 6.75, O + U * 7.0 + UP * 6.75], [(0, 0), (.06, .02), (.08, .14), (.2, .2), (.21, .3), (0, .34)], side=N, tint=(*col, .85), mask=(.4, 0, .4, 0), dens=7, caps=True)
        for x in (-6.3, 6.3): S.bag.box(ch, "sill", O + U * x + UP * 3.2 + N * .1, U, UP, N, (.95, 7.4, .3), bevel=.02, tint=(*(col * .97), .85), mask=(.4, .15, .2, 0), dens=7, faces="flr", uv0=(x, 0))
        o = type("o", (), {})(); o.S, o.U, o.N = S, U, N; o.at = lambda u, y, q=0.0: O + U * u + UP * (y - B.y) + N * q; w = 9.0
        for sg in (-1, 1): p = type("o", (), {})(); p.S, p.U, p.N = S, U, N; p.at = (lambda sg: lambda u, y, q=0.0: O + U * (sg * 9.6 - 2.4 + u) + UP * (y - B.y) + N * q)(sg); S.tags(p, B.y, 4.8, [], rng, 1.4)
        # fence on the edge, ivy over it, the bank behind
        for a in np.arange(-reach[-1] + .5, reach[1] - .6, 2.4):
            y = float(prof(a)); S.parts.place("netpost1.4", K.netpost(1.4), O + U * a + UP * y - N * .7, float(np.arctan2(N[0], N[2])), 1, "#5b6158", rng.random()); y2 = float(prof(min(a + 2.4, reach[1]))); p, q = O + U * a - N * .7, O + U * (a + 2.4) - N * .7; Q = [p + UP * y, q + UP * y2, q + UP * (y2 + 1.4), p + UP * (y + 1.4)]; S.bag.add(ch, "net", Q, N, [(0, 1, 2), (0, 2, 3)], [(0, 0), (2.4, 0), (2.4, 1.4), (0, 1.4)], (*hexrgb("#5b6158"), .5))
            if rng.random() < .75: S.over(O + U * a + UP * 0, U, N, 2.2, (y + y2) / 2 + .12, rng, .85)
        bank(S, B, reach, prof, ch, rng)

def bank(S, B, reach, prof, ch, rng):
    D = np.concatenate([[-FRONT + .3], np.arange(3, B.length + 26, 4.0)]); E = np.linspace(-1, 1, 25); P, L = [], []
    for d in D:
        fade = 1 - np.clip((d - B.length + 4) / 28, 0, 1) ** 2 if d > B.length - 4 else 1
        for e in E:
            lat = e * (reach[1] if e < 0 else reach[-1]) * (1 + min(1, max(0, d) / 25) * .35); p, _ = B.at(min(d, B.length - .01), lat); p = p + (np.array([np.sin(B.at(B.length - .01)[1]), np.cos(B.at(B.length - .01)[1])]) * max(0, d - B.length + .01)); g = float(S.plan.y(*p)) if S.plan_inside(p) else B.y; h = float(prof(np.clip(abs(lat) / (1 + min(1, max(0, d) / 25) * .35), 0, 17.99))); top = B.y + h - .12 + (np.sin(p[0] * .31 + p[1] * .17) * .35 + np.sin(p[0] * .9 - p[1] * .7) * .12) * min(1, max(0, d) / 6); edge = min(1, (1 - abs(e)) / .12); P.append(v3(p[0], g - .5 + (max(top, g + .1) - g + .5) * fade * edge if abs(e) > .88 or fade < 1 else top, p[1])); L.append((d - D[0], (e + 1) * 17))
    P, L = np.array(P), np.array(L); k = len(E); F = np.array([t for i in range(len(D) - 1) for j in range(k - 1) for t in ((i * k + j, i * k + j + 1, (i + 1) * k + j + 1), (i * k + j, (i + 1) * k + j + 1, (i + 1) * k + j))]); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = np.where((g[:, 1] < 0)[:, None], F[:, ::-1], F); Nn = np.zeros_like(P); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(Nn, F[:, i], g) for i in range(3)]; Nn /= np.linalg.norm(Nn, axis=1)[:, None]
    S.bag.add(ch, "land", P, Nn, F, P[:, [0, 2]], (1, 1, 1, .5), (0, 0, 0, 0), L, S.bag.atlas.chart(D[-1] - D[0], 34, 1.5))
    for _ in range(260):       # rough grass and brambles on it
        i = min(int(abs(rng.normal(0, .22)) * (len(D) - 1)), len(D) - 2); j = rng.integers(1, k - 1); q = P[i * k + j] * (1 - (t := rng.random())) + P[(i + 1) * k + j] * t; S.G.rough(q, rng)
