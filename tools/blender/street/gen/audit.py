"""What a mason would never do. Every front of every place says here where its openings, slabs, pipes and boxes are, and the
street is not built until none of these is true: a door onto the void, a slab cut under a door, a balcony nobody can step out
on, a box hung across a corner, an opening or a pipe."""

import numpy as np
from .mesh import ROWS

SIDE, FLUSH = 0.28, 0.10  # how far a slab goes past its door on each side, and how far their floors may differ


class Front:
    """One side of a building in its own metres: `u` along the wall, `y` the height. Whoever builds it writes down what it is made of."""

    def open(s, S, name, w, ground):
        s.name, s.w, s.ground = name, w, ground
        s.levels, s.slabs, s.trims, s.pipes, s.hung, s.queue, s.voids = [], [], [], [], [], [], []
        s.bands, s.feet, s.rises, s.skirts, s.inlets = [], [], [], [], []
        S.fronts.append(s)
        return s

    def note(s, build, u, y, scale=1.0, name=""):
        """Pieces that take room on a wall carry it with them: `reach` = (left, right, foot, head), `role` = trim, pipe or box."""
        r = getattr(build, "reach", None)
        if r is None:
            return
        k = np.broadcast_to(np.asarray(scale, float), 3)
        box = (u + r[0] * k[0], u + r[1] * k[0], y + r[2] * k[1], y + r[3] * k[1])
        {"trim": s.trims, "pipe": s.pipes}.get(getattr(build, "role", "box"), s.hung).append((*box, name))

    def bars(s):
        return [h[:4] for h in s.holes] + [t[:4] for t in s.trims] + [p[:4] for p in s.pipes]

    def free(s, box, room=0.0, others=True):
        a, b, c, d = box
        return (
            a >= 0.04
            and b <= s.w - 0.04
            and not any(
                a - room < q[1] and b + room > q[0] and c - room < q[3] and d + room > q[2]
                for q in s.bars() + ([h[:4] for h in s.hung] if others else [])
            )
        )

    def hang(s, name, build, u, y, o=0.0, **k):
        k.setdefault("seed", float(s.S.rng.random()))
        s.queue.append((name, build, u, y, o, k))

    def settle(s):
        """Once the pipes and the frames are there, every box slides along the wall to the nearest place that is free, or is not hung at all."""
        for name, build, u, y, o, k in s.queue:
            r = build.reach
            for d in sorted(np.arange(-1.5, 1.51, 0.06), key=abs):
                if s.free((u + d + r[0], u + d + r[1], y + r[2], y + r[3]), 0.05):
                    s.part(name, build, u + d, y, o, **k)
                    break
        s.queue = []


def reach(l, r, lo, hi, role="box"):
    def mark(f):
        f.reach, f.role = (l, r, lo, hi), role
        return f

    return mark


def faults(fronts):
    out = []
    for f in fronts:
        doors = [h for h in f.holes if any(abs(h[2] - l) < 0.13 for l in f.levels) and h[2] > f.ground + 1.6]
        for h in doors:
            under = [s for s in f.slabs if abs(s[2] - h[2]) < FLUSH and s[0] < h[1] and s[1] > h[0]]
            if not under:
                out.append(f"{f.name}: the door at u {h[0]:.2f}, height {h[2]:.2f} opens onto the void")
            elif not any(s[0] <= h[0] - SIDE and s[1] >= h[1] + SIDE for s in under):
                out.append(
                    f"{f.name}: the slab at {under[0][0]:.2f}..{under[0][1]:.2f} does not pass the door {h[0]:.2f}..{h[1]:.2f}, height {h[2]:.2f}"
                )
        for s in f.slabs:
            if not any(abs(s[2] - h[2]) < FLUSH and s[0] < h[0] and s[1] > h[1] for h in doors):
                out.append(f"{f.name}: nobody can step out on the balcony {s[0]:.2f}..{s[1]:.2f}, height {s[2]:.2f}")
        for v in f.voids:  # where there is no wall, whatever was meant for the wall floats
            for q in f.bars():
                if q[0] < v[1] - 0.01 and q[1] > v[0] + 0.01 and q[2] < v[3] - 0.01 and q[3] > v[2] + 0.01:
                    out.append(f"{f.name}: something at u {q[0]:.2f}..{q[1]:.2f}, height {q[2]:.2f} hangs where the wall is open")
        if not 0.6 < getattr(f, "foot", 0.7) < 0.8:
            out.append(f"{f.name}: the plinth has {f.foot:.2f} of the light of its wall: a black band, or none at all")
        for h in f.holes:  # a sill stands on what is under it: a plinth that climbs over it cuts the frame in two and leaves the sill alone in the middle of the stone
            for a, b, y in f.feet:
                if h[2] > f.ground + 0.4 and a < (h[0] + h[1]) / 2 < b and h[2] - 0.001 < y + 0.02:
                    out.append(f"{f.name}: the plinth, {y:.2f}, covers the sill of the window at u {h[0]:.2f}, height {h[2]:.2f}")
        for off, a, b, free0, free1 in f.skirts:
            if (free0 and a > -off + 0.001) or (free1 and b < f.w + off - 0.001):
                out.append(f"{f.name}: the plinth stops short of the corner, one sees through the house")
        for name, u, lo, hi, half in f.rises:  # a pilaster, a strip, a pipe: from something, to something
            if (
                lo > f.ground + 0.35
                and not any(a - 0.1 <= u <= b + 0.1 and abs(y - lo) < 0.06 for a, b, y in f.feet)
                and not any(a - 0.1 <= u <= b + 0.1 and lo - 0.06 < d and c < lo + 0.06 for a, b, c, d in f.bands)
            ):
                out.append(f"{f.name}: the {name} at u {u:.2f} starts from nothing, height {lo:.2f}")
            if not any(a - 0.1 <= u <= b + 0.1 and c - 0.06 < hi < d + 0.3 for a, b, c, d in f.bands):
                out.append(f"{f.name}: the {name} at u {u:.2f} ends in the middle of the wall, height {hi:.2f}")
        run = {}
        for q in f.pipes:
            u = (q[0] + q[1]) / 2
            run.setdefault(next((k for k in run if abs(k - u) < 0.15), u), []).append(q)
        for (
            u,
            l,
        ) in run.items():  # pipes come in lengths: one after the other they reach the ground, or the collar where they go into the wall (`inlets`), and the gutter or a cornice
            l = sorted(l, key=lambda q: q[2])
            lo, hi = l[0][2], max(q[3] for q in l)
            if lo > f.ground + 0.45 and not any(abs(a - u) < 0.1 and abs(b - lo) < 0.1 for a, b in f.inlets):
                out.append(f"{f.name}: the pipe at u {u:.2f} stops {lo - f.ground:.2f} m over the pavement")
            for a, b in zip(l, l[1:]):
                if b[2] > a[3] + 0.12:
                    out.append(f"{f.name}: the pipe at u {u:.2f} is broken between {a[3]:.2f} and {b[2]:.2f}")
            if f.bands and not any(c - 1.2 < hi for a, b, c, d in f.bands if c > f.ground + 3 and c == max(q[2] for q in f.bands)):
                out.append(f"{f.name}: the pipe at u {u:.2f} ends in the middle of the wall, height {hi:.2f}")
        for b in f.hung:
            if b[0] < 0 or b[1] > f.w:
                out.append(f"{f.name}: {b[4]} hangs over the corner, u {b[0]:.2f}..{b[1]:.2f} of {f.w:.2f}")
            for q in f.bars():
                if b[0] < q[1] - 0.005 and b[1] > q[0] + 0.005 and b[2] < q[3] - 0.005 and b[3] > q[2] + 0.005:
                    out.append(f"{f.name}: {b[4]} at u {b[0]:.2f}, height {b[2]:.2f} straddles something {q[0]:.2f}..{q[1]:.2f}")
                    break
    return out


def wires(S):
    """A wire starts from something and ends at something, and between the two it sags."""
    from shapely.geometry import Polygon, Point

    out = []
    walls = [Polygon(b["poly"]) for b in S.plan.d["buildings"]]
    name = lambda p: "%.1f, %.1f, %.1f" % tuple(p)
    for A, B, sag in S.wires:
        L = float(np.linalg.norm(B - A))
        if not 0.008 * L <= sag <= 0.06 * L:
            out.append(f"wire from {name(A)}: {sag:.2f} m of belly over {L:.1f}")
        for e in (A, B):
            pole = any(np.hypot(e[0] - p[0], e[2] - p[2]) < 0.2 and e[1] < p[1] + 0.1 for p in S.poles)
            hook = any(np.linalg.norm(e - h) < 0.3 for h in S.hooks)
            if not pole and not hook:
                out.append(f"wire: the end at {name(e)} is tied to nothing")
            if hook and min(w.exterior.distance(Point(e[0], e[2])) for w in walls) > 0.35:
                out.append(f"wire: the hook at {name(e)} is not on a wall")
    return out


SOIL = ("land", "grass", "dirt", "sampietrini", "asphalt", "sidewalk", "paving", "cement")


def seams(S, far=1.0, flush=0.006):
    """Where a sheet of ground ends another must go on: as high as its edge, or under it (or over it) by a hand. Otherwise, on a slope,
    the sky shows through the floor. Returns the places where it does."""
    import shapely
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    P, F, own, n = [], [], [], 0
    for (chunk, mat), parts in S.bag.items.items():
        if (
            mat not in SOIL
            or chunk == "far"
            or (mat == "cement" and chunk != "under" and chunk != getattr(getattr(S, "yard", None), "name", None))
        ):
            continue
        for q in parts:
            P.append(q[0])
            F.append(q[2] + n)
            own += [n] * len(q[2])
            n += len(q[0])
    P, F, own = np.concatenate(P), np.concatenate(F), np.array(own)
    _, key = np.unique(np.round(P / 0.002).astype(int), axis=0, return_inverse=True)
    key = key.reshape(-1)
    K = key[F]
    E = np.concatenate([K[:, [0, 1]], K[:, [1, 2]], K[:, [2, 0]]])
    O = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    T = np.tile(np.arange(len(F)), 3)
    C = P[F].mean(1)[T]
    _, inv, cnt = np.unique(np.sort(E, 1), axis=0, return_inverse=True, return_counts=True)
    lone = (cnt[inv.reshape(-1)] == 1) & (E[:, 0] != E[:, 1])
    A, B, C, T = P[O[lone, 0]], P[O[lone, 1]], C[lone], T[lone]
    d = (B - A)[:, [0, 2]]
    l = np.linalg.norm(d, axis=1)
    ok = l > 0.02
    A, B, C, T, d, l = A[ok], B[ok], C[ok], T[ok], d[ok], l[ok]
    nrm = np.stack([d[:, 1], -d[:, 0]], 1) / l[:, None]
    nrm *= np.where(((C - A)[:, [0, 2]] * nrm).sum(1) > 0, -1, 1)[:, None]  # out of the sheet
    M = (A + B) / 2
    x0, z0, x1, z1 = S.plan.d["bounds"]
    c = S.plan.d.get("colosseum")
    keep = (M[:, 0] > x0 + 1) & (M[:, 0] < x1 - 1) & (M[:, 2] > z0 + 1) & (M[:, 2] < z1 - 1)
    if c:
        keep &= np.hypot(M[:, 0] / (c["a"] + 6.6), M[:, 2] / (c["b"] + 6.6)) > 1
    no = unary_union([Polygon(b["poly"]).buffer(0.6) for b in S.plan.d["buildings"]] + [S.plan.holes.buffer(1.5)])
    shapely.prepare(no)
    keep &= ~shapely.contains_xy(no, M[:, 0], M[:, 2])
    keep &= np.abs(M[:, 1] - S.plan.y(M[:, 0], M[:, 2])) < 0.7  # the hill over a tunnel is somebody else's
    M, T, nrm = M[keep], T[keep], nrm[keep]
    tri = P[F][:, :, [0, 2]]
    tree = shapely.STRtree(shapely.polygons(tri))
    good = np.zeros(len(M), bool)

    def heights(Q):  # of every sheet at these points: (which point, which triangle, how high)
        i, t = tree.query(shapely.points(Q), predicate="intersects")
        a, b, c = (P[F[t, k]] for k in range(3))
        u, v, w = b - a, c - a, Q[i] - a[:, [0, 2]]
        D = u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]
        D = np.where(np.abs(D) < 1e-9, 1e-9, D)
        f, g = (w[:, 0] * v[:, 2] - w[:, 1] * v[:, 0]) / D, (u[:, 0] * w[:, 1] - u[:, 2] * w[:, 0]) / D
        return i, t, a[:, 1] + f * u[:, 1] + g * v[:, 1]

    i, t, h = heights(M[:, [0, 2]] + nrm * 0.002)
    good[i[np.abs(h - M[i, 1]) < flush]] = True
    i, t, h = heights(M[:, [0, 2]] - nrm * 0.05)
    good[i[(own[t] != own[T[i]]) & (np.abs(h - M[i, 1]) < far)]] = True
    return M[~good]


def folds(S, most=0.2):
    """Cobbles lie flat or lean as a road does. Where two levels meet with no wall between them they would hang like a wet blanket: returns those places, and the steepest of all."""
    import shapely
    from shapely.geometry import LineString

    A = (
        S.plan.areas["sampietrini"]
        .difference(shapely.unary_union([LineString(w["pts"]) for w in S.plan.d["walls"]]).buffer(1.2))
        .buffer(-0.6)
    )
    shapely.prepare(A)
    x0, z0, x1, z1 = A.bounds
    X, Z = (q.ravel() for q in np.meshgrid(np.arange(x0, x1, 0.5), np.arange(z0, z1, 0.5)))
    k = shapely.contains_xy(A, X, Z)
    X, Z, e, y = X[k], Z[k], 0.75, S.plan.y
    lean = np.hypot(y(X + e, Z) - y(X - e, Z), y(X, Z + e) - y(X, Z - e)) / (2 * e)
    return np.stack([X, Z, lean], 1)[lean > most], lean.max()


def irons(S, most=3.0):
    """Lids that were laid like a rhombus across the street, or with a corner on the pavement. Measured on what was drawn, not on what was asked: `S.irons` only says where to look."""
    bad = []
    flat = [(P, uv) for (c, m), q in S.bag.items.items() if m == "decal" for P, _, _, uv, *_ in q if len(P) == 4]
    mid = np.array([P.mean(0) for P, _ in flat]) if flat else np.zeros((0, 3))
    for (x, z), tx, tz, half in getattr(S, "irons", []):
        for i in np.flatnonzero(np.hypot(mid[:, 0] - x, mid[:, 2] - z) < 0.02):
            P, uv = flat[i]
            cell = (int(uv[:, 0].mean() * 4), int(uv[:, 1].mean() * ROWS))
            if cell not in ((0, 0), (1, 0), (3, 0)):
                continue
            e = (P[1] - P[0])[[0, 2]]
            turn = abs((np.degrees(np.arctan2(e[0], e[1]) - np.arctan2(tx, tz)) + 45) % 90 - 45)
            out = max(abs((q[0] - x) * tz - (q[2] - z) * tx) for q in P)
            if turn > most:
                bad.append(f"iron at ({x:.1f}, {z:.1f}) is {turn:.0f} degrees out of line with its kerb")
            if out > half:
                bad.append(f"iron at ({x:.1f}, {z:.1f}) runs {out - half:.2f} m under the kerb")
    return bad


def tubes(S, m=0.05):
    """The way into a tunnel is still part of the street, and the hill over it is hollow: whatever is planted behind it hangs in the air of whoever rides inside. (which piece, where, metres from the mouth)"""
    from .portal import FRONT, HALF, JAMB, RISE

    whole = {}
    out = []
    for bag in (S.bag, S.parts.bag):
        for (c, _), v in bag.items.items():
            whole.setdefault(c, []).extend(q[0] for q in v)
    for B in S.plan.bores:
        D = np.linspace(0, B.length, int(B.length) + 1)
        C = np.array([[*q, a] for q, a in map(B.at, D)])

        def first(P):
            P = P[(P[:, 1] > B.y + 0.25) & (P[:, 1] < B.y + JAMB + RISE)]
            k = ((P[:, None, [0, 2]] - C[None, :, :2]) ** 2).sum(-1).argmin(1) if len(P) else np.zeros(0, int)
            d = P[:, [0, 2]] - C[k, :2]
            sn, cs = np.sin(C[k, 2]), np.cos(C[k, 2])
            lat, s = d[:, 0] * cs - d[:, 1] * sn, D[k] + d[:, 0] * sn + d[:, 1] * cs
            hit = s[
                (np.abs(lat) < HALF - m)
                & (P[:, 1] - B.y < JAMB + RISE * np.sqrt(np.clip(1 - (lat / HALF) ** 2, 0, 1)) - m)
                & (s > FRONT + 0.6)
                & (s < B.length - 1)
            ]
            return float(hit.min()) if len(hit) else None

        near = lambda P, r: P[np.hypot(P[:, 0] - B.p0[0], P[:, 2] - B.p0[1]) < B.length + r]
        for c, v in whole.items():
            if c not in S.parts.items:
                s = first(near(np.concatenate(v), 0))
                s is not None and out.append((c, "", round(s)))
                continue
            V = np.concatenate(v)
            for pos, yaw, sc, *_ in S.parts.items[c]:
                if np.hypot(pos[0] - B.p0[0], pos[2] - B.p0[1]) > B.length + 15:
                    continue
                W = V * sc
                cs, sn = np.cos(yaw), np.sin(yaw)
                s = first(np.stack([W[:, 0] * cs + W[:, 2] * sn, W[:, 1], W[:, 2] * cs - W[:, 0] * sn], 1) + pos)
                s is not None and out.append((c, np.round(pos, 1).tolist(), round(s)))
    return out


def overhang(S, deep=0.5):
    """A poster has a wall, or a shutter, behind it up to its upper corners. Where there is none one reads its back from the other side."""
    soup = lambda bag, keep: np.concatenate([P[F] for k, v in bag.items.items() if keep(k) for P, _, F, *_ in v])

    def behind(T, q, n):
        k = ((T.min(1) <= q + deep) & (T.max(1) >= q - deep)).all(1)
        a, b, d = T[k, 0], T[k, 1] - T[k, 0], T[k, 2] - T[k, 0]
        h = np.cross(-n, d)
        det = (b * h).sum(1)
        f = 1 / np.where(np.abs(det) < 1e-12, np.inf, det)
        s = q + n * 0.02 - a
        x = f * (s * h).sum(1)
        g = np.cross(s, b)
        y = f * (g @ -n)
        far = f * (d * g).sum(1)
        return bool(((f != 0) & (x >= -1e-6) & (y >= -1e-6) & (x + y <= 1 + 1e-6) & (far > 0) & (far < deep)).any())

    walls = soup(S.bag, lambda k: k[1] != "decal")
    lo, hi = walls.min(1), walls.max(1)
    names = [(n, p, yaw, sc) for n, v in S.parts.items.items() for p, yaw, sc, *_ in v]
    where = np.array([p for _, p, _, _ in names]).reshape(-1, 3)
    made, bad = {}, []

    def part(q, n):
        for i in np.nonzero(np.abs(where - q).max(1) < 3.2)[0]:
            name, p, yaw, sc = names[i]
            made.setdefault(name, soup(S.parts.bag, lambda k: k[0] == name))
            T = made[name] * sc
            c, s = np.cos(yaw), np.sin(yaw)
            T = np.stack([T[..., 0] * c + T[..., 2] * s, T[..., 1], T[..., 2] * c - T[..., 0] * s], -1) + p
            if behind(T, q, n):
                return True
        return False

    for (c, m), v in S.bag.items.items():
        for P, N, F, uv, tint, mask, *_ in v if m == "decal" else ():
            if len(P) != 4 or abs(N[0][1]) > 0.5:
                continue
            near = ((lo <= P.max(0) + deep) & (hi >= P.min(0) - deep)).all(1)
            for q in (P[3] + (P[1] - P[3]) * 0.02, P[2] + (P[0] - P[2]) * 0.02):
                if not behind(walls[near], q, N[0]) and not part(q, N[0]):
                    bad.append((round(mask[0][0] * 255), *q.round(2).tolist()))
                    break
    return bad


def check(S):
    if S.plan.name == "colosseo" and S.only is None:
        bad, most = folds(S)
        print(f"ground: the cobbles fold in {len(bad)} places, they lean {most:.0%} at most")
        if len(bad):
            raise SystemExit(str(bad[:20].round(2).tolist()))
        up = np.concatenate([q[0][q[2]] for q in S.bag.items[("under", "cement")]])
        mid = np.concatenate([up.mean(1), *(up[:, [i, j]].mean(1) for i, j in ((0, 1), (1, 2), (2, 0)))])
        high = mid[mid[:, 1] - S.plan.y(mid[:, 0], mid[:, 2]) > -0.02]
        print(f"ground: the earth comes up through the paving in {len(high)} places")
        if len(high):
            raise SystemExit(str(high[:20].round(2).tolist()))
        # a trodden path lies on the lawn: where the lawn comes up through it one sees a green tooth in the earth
        from .ground import heights

        sheet = lambda name: [(q[0], q[2]) for (c, m), v in S.bag.items.items() if m == "grass" and c.startswith(name) for q in v]
        whole = lambda v: np.concatenate([p[f] for p, f in v])
        path, lawn = whole(sheet("farbland")), whole(sheet("land"))
        Q = np.einsum(
            "kj,tjc->tkc",
            np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [1, 1, 0], [0, 1, 1], [1, 0, 1]])
            / np.array([3, 6, 6, 6, 2, 2, 2])[:, None],
            path,
        ).reshape(-1, 3)
        over = Q[:, 1] - heights(lawn.reshape(-1, 3), np.arange(len(lawn) * 3), Q[:, [0, 2]])
        print(f"ground: the lawn comes up through a path in {(over < 0.002).sum()} places of {len(over)}, lowest {over.min():.3f}")
        if (over < 0.002).any():
            raise SystemExit(str(Q[over < 0.002][:20].round(2).tolist()))
    if S.only is None:
        gaps = seams(S)
        print(f"ground: {len(gaps)} cracks")
        if len(gaps):
            raise SystemExit(
                "the ground is open at " + ", ".join(f"({x:.1f}, {y:.2f}, {z:.1f})" for x, y, z in gaps[:: max(1, len(gaps) // 40)])
            )
    jerk = max(getattr(S.g, "string", None) or [0])
    print(f"kerbs: {len(getattr(S.g, 'string', []))} stones, at most {jerk * 1000:.1f} mm out of line")
    if jerk > 0.0025:
        raise SystemExit("a kerb that jerks from stone to stone")
    hands = S.walls_["hand"]
    twins = [(a, b) for i, (p, a) in enumerate(hands) for q, b in hands[:i] if a == b and np.linalg.norm(p - q) < 40]
    print(
        f"walls: {len(hands)} signatures by {len({k for _, k in hands})} hands, {len(S.walls_['bill'])} posters, {len(S.walls_['big'])} large pieces"
    )
    # a wall that sticks out had its own way of cutting the sheet, and when the sheet grew it pasted slices of two posters at a time
    torn = [
        P[0].round(1).tolist()
        for (c, m), q in S.bag.items.items()
        if m == "decal"
        for P, _, _, uv, *_ in q
        if len(P) == 4 and np.floor(uv[:, 1] * ROWS - 1e-6).max() > np.floor(uv[:, 1] * ROWS + 1e-6).min()
    ]
    print(f"walls: {len(torn)} pictures across two rows of the sheet")
    if torn:
        raise SystemExit("pictures cut across two rows of the sheet: " + str(torn[:12]))
    if twins:
        raise SystemExit(f"the same hand twice within forty metres, {len(twins)} times")
    stones = np.array(
        getattr(S, "stones", None) or [1.0]
    )  # blocks of one wall come from one quarry: two tones side by side are a chessboard
    if np.abs(stones / stones.mean() - 1).max() > 0.09:
        raise SystemExit("a low wall made of stones of different colours")
    holes = S.g.gaps() if hasattr(S.g, "laid") else []
    if holes:
        raise SystemExit(f"pavements without a kerb (metres, x, z): {holes[:30]}")
    eaves = S.__dict__.get("eaves", [])
    if eaves:
        UP = np.array(
            [0.0, 1.0, 0.0]
        )  # a wall and its roof meet: in front of the top of every far wall there is stone that faces the street, or one sees the sky between them
        T = np.concatenate([q[0][q[2]] for (c, m), v in S.bag.items.items() if m == "far" and c.startswith("farb") for q in v])
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        lo, hi = T.min(1) - 0.01, T.max(1) + 0.01
        open_ = [
            p.round(1).tolist()
            for p, o in eaves
            if not ((N @ o > 0.95) & (lo <= p + o * 0.4 + UP * 0.1).all(1) & (hi >= p + o * 0.4 + UP * 0.1).all(1)).any()
        ]
        print(f"far: {len(eaves)} eaves, {len(open_)} open")
        if open_:
            raise SystemExit(f"sky between a wall and its roof: {open_[:12]}")
    hung = tubes(S) if S.only is None else []
    print(f"tunnels: {len(hung)} pieces hang inside")
    if hung:
        raise SystemExit(f"something hangs inside a tunnel (piece, where, metres from the mouth): {hung[:12]}")
    out = overhang(S)
    print(f"walls: {len(out)} pictures stick out of what they are glued to")
    if out:
        raise SystemExit(f"a picture above its wall, its back is read from the other side: {out[:12]}")
    linen = S.__dict__.get("linen", [])
    print(f"washing: {len(linen)} lines, {len({k for _, k, _ in linen})} different")
    twice = [(h, k) for i, (h, k, p) in enumerate(linen) for g, j, q in linen[:i] if j == k and (g == h or np.linalg.norm(p - q) < 30)]
    if twice:
        raise SystemExit(f"the same washing twice on one house, or in sight of itself: {twice[:9]}")
    from .potted import check as pots

    bad = faults(S.fronts) + wires(S) + pots(S) + irons(S)
    print(f"irons: {len(getattr(S, 'irons', []))} lids measured against their kerb")
    print(f"wires: {len(S.wires)}, hooks: {len(S.hooks)}")
    print(
        f"audit: {len(S.fronts)} fronts, {sum(len(f.slabs) for f in S.fronts)} balconies, {sum(len(f.hung) for f in S.fronts)} boxes, {len(bad)} faults"
    )
    if bad:
        raise SystemExit("\n".join(bad[:60]))
