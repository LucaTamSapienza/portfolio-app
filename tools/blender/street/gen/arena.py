"""What only the square of the Colosseum has: kerbs round the lawns, crowd barriers, grass on the bank, capers in the old walls."""

import re
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely import contains_xy, prepare
from shapely.ops import unary_union
from .mesh import UP, v3, unit
from . import parts as K, potted
from .green import hanging, tuft, wisp


def barrier(p):
    """The steel barrier every city owns too many of: 2.3 metres, two flat feet, bars a hand apart."""
    T = dict(tint=(0.30, 0.305, 0.30), own=0, rough=0.62, grime=0.6)
    w, h = 1.1, 1.08  # zinc that has gone grey: as pale as new, under floodlights every bar was a white dash
    p.tube(
        [
            (-w, 0.12, 0),
            (-w, h - 0.1, 0),
            (-w + 0.03, h - 0.03, 0),
            (-w + 0.1, h, 0),
            (w - 0.1, h, 0),
            (w - 0.03, h - 0.03, 0),
            (w, h - 0.1, 0),
            (w, 0.12, 0),
        ],
        0.019,
        6,
        **T,
    )
    p.tube([(-w, 0.2, 0), (w, 0.2, 0)], 0.016, 5, **T)
    for x in np.linspace(-w, w, 17)[1:-1]:
        p.tube([(x, 0.2, 0), (x, h, 0)], 0.0065, 4, **T)
    for x in (-w * 0.72, w * 0.72):
        p.box((x, 0.012, 0), (0.05, 0.014, 0.62), **T)
        p.box((x, 0.11, 0), (0.022, 0.2, 0.022), **T, faces="lrfb")


def along(line, step):
    """Points at equal steps on a polyline, with the direction there."""
    q = np.asarray(line, float)
    d = np.linalg.norm(np.diff(q, axis=0), axis=1)
    s = np.r_[0, np.cumsum(d)]
    at = lambda t: np.array([np.interp(t, s, q[:, k]) for k in (0, 1)])
    n = max(1, int(s[-1] // step))
    for i in range(n):
        m = (i + 0.5) * s[-1] / n
        t = at(min(s[-1], m + 0.4)) - at(max(0, m - 0.4))
        yield at(m), t / np.linalg.norm(t)


def berm(S, real, run, rng, ch, high=0.20, tall=(0.16, 0.24, 0.36)):
    """Earth against the foot of a wall: `run` is (at the wall, where it ends, is it a passage) every hand or two. It follows the sheet of the lawn and stops the build if the lawn comes through."""
    n = len(run)
    s = np.r_[0, np.cumsum([np.hypot(*(b[0] - a[0])) for a, b in zip(run, run[1:])])]
    P, L = [], []
    for t, up in ((0, 1), (0.45, 0.42), (1, -1)):
        for i, (p, e, _) in enumerate(run):
            q = p + (e - p) * t
            lift = (
                high * (1 + 0.5 * np.sin(s[i] * 2.3 + high * 40) * np.sin(s[i] * 0.57) + 0.28 * np.sin(s[i] * 6.1)) * up
                if up > 0
                else -0.10
            )
            P.append(v3(q[0], real(q) + lift, q[1]))
            L.append((s[i], t))
    over = min(p[1] - real(p[[0, 2]]) for p in P[:n])
    if over < 0.02:
        raise SystemExit(f"arena: the lawn comes up through the earth at the foot of a wall, {over:.2f} m")
    P, L = np.array(P), np.array(L)
    hole = np.array([bool(c) for *_, c in run])
    F = np.array(
        [
            f
            for k in range(2)
            for i in range(n - 1)
            if not (hole[i] or hole[i + 1])
            for o in [k * n + i]
            for f in ((o, o + 1, o + n + 1), (o, o + n + 1, o + n))
        ]
    )
    c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    F = np.where((c[:, 1] < 0)[:, None], F[:, ::-1], F)
    c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    [np.add.at(N, F[:, k], c) for k in range(3)]
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    S.bag.add(
        "farb" + ch, "land", P, N, F, P[:, [0, 2]], (0.92, 0.86, 0.74, 0.5), (0.3, 0, 0, 0), L, S.bag.atlas.chart(*(L.max(0) + 0.01), 3)
    )
    for p, e, c in run[::2]:
        if rng.random() < 0.62 and not c:
            q = p + (e - p) * rng.uniform(0.2, 0.9)
            blades(S, q, real(q) + 0.05, rng, rng.choice(tall))


def foot(S, real):
    """The wall that holds the bank meets a meadow made of triangles as large as a table: seen from the ramp its foot was a saw. Earth has come down on it for a century, more in one place than in another."""
    w = next((w for w in S.plan.d["walls"] if w.get("id") == "toe"), None)
    if not w:
        return
    line = LineString(w["pts"])
    rng = np.random.default_rng(212)
    D = np.arange(0.05, line.length - 0.05, 0.36)
    run = []
    for d in D:
        q = np.array(line.interpolate(d).coords[0])
        t = np.array(line.interpolate(min(d + 0.4, line.length)).coords[0]) - np.array(line.interpolate(max(0, d - 0.4)).coords[0])
        t /= np.linalg.norm(t)
        n = np.array([-t[1], t[0]])
        n = n if n @ -q > 0 else -n
        wide = 0.95 + 0.45 * np.sin(d * 0.41) * np.sin(d * 0.13 + 1) + rng.normal(0, 0.06)
        run.append((q + n * (w["thick"] / 2 - 0.05), q + n * (w["thick"] / 2 + max(0.5, wide)), False))
        # ivy that came down from the bank: in places, and more of it where there is some already
        if np.sin(d * 0.23) + 0.5 * np.sin(d * 0.71 + 2) > 0.35 and rng.random() < 0.34:
            k = int(rng.integers(3))
            o = q + n * (w["thick"] / 2 + 0.04)
            S.parts.place(
                f"creeper{k}",
                hanging(20 + k),
                v3(o[0], float(S.plan.y(*q)) + w["h"] + 0.02, o[1]),
                float(np.arctan2(*n)),
                rng.uniform(0.8, 1.5),
                "#ffffff",
                rng.random(),
            )
    for part in np.array_split(np.arange(len(run)), 4):
        part = [*part, part[-1] + 1] if part[-1] + 1 < len(run) else part
        piece = [run[i] for i in part]
        berm(S, real, piece, rng, "toe" + S.chunk([piece[len(piece) // 2][0]]), 0.30, (0.24, 0.31, 0.31))


def ruin(S, y):
    """What is left of the school of the gladiators: two rings of brick and the walls between their cells, cut by time at the height of a knee or
    of a chest. The archaeologists dug it out, put a course of new bricks on top so that rain does not eat it, and two lights that graze it."""
    from .green import Solid

    lawn = Solid(S.bag)
    real = lambda q: (lambda h: h[0] if h else y(q))(
        lawn.under(v3(q[0], y(q), q[1]), 1.2, 2.5)
    )  # the sheet that is really there, and not the hill it stands for: between the two there can be three hands
    foot(S, real)
    Z = S.plan.d["zones"]["ruin"]
    rng = np.random.default_rng(210)
    C = np.array([Z["x"], Z["z"]])
    at = lambda r, a: C + r * np.array([np.cos(a), np.sin(a)])

    def piece(a, b, th, high):  # courses are level: what changes along a wall is how many of them are still there
        L = np.linalg.norm(b - a)
        n = max(1, round(L / 0.55))
        U = v3((b - a)[0] / L, 0, (b - a)[1] / L)
        W = np.cross(U, UP)
        cut = np.r_[0, np.sort(rng.uniform(0.12, 0.88, n - 1) * 0.35 + np.arange(1, n) / n * 0.65 if n > 1 else []), 1] * L
        foot = min(y(a), y(b), y((a + b) / 2)) - 0.25
        for u0, u1 in zip(cut, cut[1:]):
            q = a + (b - a) / L * (u0 + u1) / 2
            k = foot + 0.25 + 0.07 * round(max(0.14, high(q) + rng.normal(0, 0.035)) / 0.07)
            w = th + rng.normal(0, 0.008)
            c = rng.uniform(0.9, 1.04)
            # facing of brick, a core of rubble that shows on top, and the new course that protects it
            S.bag.box(
                "farb" + S.chunk([q]),
                "brick",
                v3(q[0], (foot + k) / 2, q[1]),
                U,
                UP,
                W,
                (u1 - u0 + 0.004, k - foot, w),
                tint=(c * 0.60, c * 0.58, c * 0.55, 0.95),
                mask=(0.6, 0.85, 0.5, 0),
                dens=7,
                faces="lrfb",
                uv0=(u0 + q[0], 0),
            )
            t = rng.uniform(0.30, 0.42)
            S.bag.box(
                "farb" + S.chunk([q]),
                "sill",
                v3(q[0], k + 0.012, q[1]),
                U,
                UP,
                W,
                (u1 - u0 + 0.004, 0.05, w + 0.012),
                tint=(t * 1.06, t * 0.96, t * 0.84, 0.95),
                mask=(0.5, 0.5, 0.3, rng.random()),
                dens=6,
                faces="ulrfb",
                uv0=tuple(rng.uniform(0, 9, 2)),
            )

    lump = lambda q, base: (
        base
        + 0.30 * np.sin(q[0] * 0.42 + 1.6 * np.sin(q[1] * 0.31))
        + 0.16 * np.sin(q[1] * 0.9 + q[0] * 0.35)
        - 0.45 * max(0, np.sin(q[0] * 0.8 + q[1] * 0.55)) ** 6
    )
    a0, a1 = np.radians(Z["from"]), np.radians(Z["to"])
    gate = np.pi * 1.5
    for r, base, th in ((Z["inner"], 0.92, 0.6), (Z["outer"], 0.72, 0.75)):
        A = np.linspace(a0, a1, 27)
        for i, (p, q) in enumerate(zip(A, A[1:])):
            if abs((p + q) / 2 - gate) < 0.10 or (r == Z["outer"] and i in (4, 5, 19)):
                continue  # the way in, and where the wall was carried off to build something else
            piece(at(r, p), at(r, q), th, lambda q: lump(q, base))
    for i, a in enumerate(np.linspace(a0 + 0.06, a1 - 0.06, 12)):
        if abs(a - gate) > 0.1:
            piece(at(Z["inner"] + 0.3, a), at(Z["outer"] - 0.35 - (1.6 if i % 4 == 2 else 0), a), 0.5, lambda q: lump(q, 0.55))
    # stones nobody could match to anything: drums, a piece of cornice, blocks with the hole of the clamp
    for _ in range(17):
        a, r = rng.uniform(a0 - 0.25, a1 + 0.25), rng.choice([rng.uniform(3, 8.6), rng.uniform(17, 23)])
        q = at(r, a)
        w = rng.uniform(0.45, 1.15)
        yaw = rng.uniform(0, 3)
        U = unit(v3(np.cos(yaw), rng.normal(0, 0.06), np.sin(yaw)))
        V = unit(UP - U * (UP @ U))
        g = rng.uniform(0.42, 0.60)
        h = rng.uniform(0.3, 0.55)
        if y(q) > 0.9 or not contains_xy(S.g.covered, *q):
            continue
        S.bag.box(
            "farb" + S.chunk([q]),
            "sill",
            v3(q[0], y(q) + h * 0.36, q[1]),
            U,
            V,
            np.cross(U, V),
            (w, h, rng.uniform(0.4, 0.7)),
            bevel=0.035,
            tint=(g, g * 0.95, g * 0.85, 0.95),
            mask=(0.4, 0.5, 0.3, rng.random()),
            dens=8,
            faces="ulrfb",
            uv0=tuple(rng.uniform(0, 9, 2)),
        )
    # earth has washed against every wall, more on one side than on the other, and grass holds it. Where a box met a lawn made of triangles as large as a table, its foot was a row of teeth
    heap = np.random.default_rng(211)
    runs = []
    for r, th in ((Z["inner"], 0.6), (Z["outer"], 0.75)):
        for side in (-1, 1):
            runs.append(
                (
                    [
                        (r + side * (th / 2 - 0.04), r + side * (th / 2 + d), a)
                        for a in np.linspace(a0 - 0.02, a1 + 0.02, int((a1 - a0) * r / 0.32))
                        for d in [0.55 + 0.35 * np.sin(a * 23 + r) * np.sin(a * 7.3) + heap.normal(0, 0.07)]
                    ],
                    r,
                )
            )
    for run, r in runs:
        cut = lambda a: abs(a - gate) < 0.10 * Z["outer"] / r
        berm(S, real, [(at(ra, a), at(rb, a), cut(a)) for ra, rb, a in run], heap, S.chunk([C]))
    # two lights sunk in the lawn an arm's length from the brick: a pool on the wall that dies three metres away, and the rest of the ruin is as dark as the grass. From the middle of the square one wide
    # lamp made it an even ribbon of ochre that lit itself
    for a, r, e in ((gate - 0.55, Z["outer"] + 1.55, 0.34), (gate + 0.72, Z["outer"] + 1.45, 0.26), (gate + 0.42, Z["inner"] - 1.4, 0.24)):
        q = at(r, a)
        yaw = float(np.arctan2(*(at(r + (1 if r < 12 else -1), a) - q)))
        S.lamps.append(["flood", float(q[0]), y(q) + 0.12, float(q[1]), yaw, e, 1.5, 78, 84])


def paling(p):
    """Two posts of chestnut with the bark on, and two rails nailed to them by somebody in a hurry."""
    T = dict(tint=(0.30, 0.225, 0.155), own=0, rough=0.9, grime=0.6)
    p.tube([(-1.0, -0.2, 0), (-0.985, 1.0, 0.01)], 0.048, 5, **T)
    for h, d in ((0.48, 0.02), (0.88, -0.025)):
        p.tube([(-1.03, h, 0.045), (0.1, h + d, 0.05), (1.03, h - d * 0.4, 0.045)], 0.034, 4, **T)


# grass under a street lamp is grey with a little green in it, not a lamp itself
DUSTY = ["#8f8a94", "#85828a", "#99908f", "#7b7a80"]


def bollard(p):
    """Cast iron, knee high, a ball on top that everybody has patted."""
    p.lathe(
        [
            (0.12, -0.1),
            (0.12, 0.05),
            (0.085, 0.09),
            (0.075, 0.16),
            (0.066, 0.62),
            (0.082, 0.66),
            (0.082, 0.70),
            (0.05, 0.73),
            (0.085, 0.79),
            (0.085, 0.85),
            (0.05, 0.91),
            (0.005, 0.925),
        ],
        10,
        tint=(0.045, 0.047, 0.048),
        own=0,
        rough=0.5,
        metal=0.3,
        grime=0.55,
    )


def kiosk(p):
    """Where by day they sell water and small Colosseums. Green sheet iron, eight feet by six, the shutter down, a roof that sticks out and a padlock."""
    g = (0.045, 0.085, 0.065)
    T = dict(own=0, rough=0.5, metal=0.2, grime=0.7)
    w, d, h = 2.6, 1.9, 2.35
    p.box((0, 0.09, 0), (w + 0.12, 0.18, d + 0.12), tint=(0.33, 0.32, 0.30), own=0, rough=0.9, grime=0.8)
    p.box((0, 0.18 + h / 2, 0), (w, h, d), tint=g, **T, faces="lrb")
    for x in (-1, 1):
        for z in (-1, 1):
            p.box(
                (x * (w / 2 - 0.03), 0.18 + h / 2, z * (d / 2 - 0.03)), (0.10, h, 0.10), tint=tuple(c * 0.7 for c in g), **T, faces="lrfb"
            )
    p.box((0, 0.18 + 0.45, d / 2 - 0.04), (w - 0.1, 0.9, 0.05), tint=g, **T, faces="f")
    p.box((0, 1.11, d / 2 + 0.05), (w - 0.06, 0.05, 0.30), tint=(0.20, 0.20, 0.19), own=0, rough=0.4, metal=0.5, grime=0.6)
    for k in range(17):
        p.quad(
            (0, 1.15 + k * 0.07, d / 2 - 0.055 + 0.010 * (k % 2)),
            (1, 0, 0),
            (0, 1, 0.22 if k % 2 else -0.22),
            w - 0.18,
            0.072,
            tint=(0.21, 0.215, 0.21),
            own=0,
            rough=0.45,
            metal=0.35,
            grime=0.75,
        )
    p.box((0, 2.42, d / 2 - 0.03), (w - 0.1, 0.24, 0.10), tint=(0.30, 0.27, 0.20), **T, faces="fdu")
    p.box((0.02, 1.17, d / 2 + 0.0), (0.07, 0.09, 0.04), tint=(0.35, 0.29, 0.12), own=0, rough=0.35, metal=0.7)
    for k, (e, y) in enumerate(((0.42, 2.56), (0.30, 2.66), (0.05, 2.76))):
        p.box((0, y, 0), (w + e * 2, 0.10, d + e * 2), tint=tuple(c * (0.85 + 0.1 * k) for c in g), **T)
    p.box((w / 2 + 0.33, 0.33, -0.35), (0.46, 0.66, 0.40), tint=(0.30, 0.24, 0.16), own=0, rough=0.9, grime=0.6)
    p.box(
        (w / 2 + 0.30, 0.80, -0.35), (0.36, 0.26, 0.30), tint=(0.16, 0.19, 0.24), own=0, rough=0.8, grime=0.6
    )  # two crates that somebody forgot


def blades(S, q, y, rng, tall=0.17):
    """Two or three roots of dry grass a hand apart, ten to thirty centimetres high."""
    for i in range(int(rng.integers(1, 4))):
        p = np.asarray(q, float) + rng.normal(0, 0.11, 2) * (i > 0)
        v = int(rng.integers(5))
        w = rng.uniform(0.16, 0.30)
        S.parts.place(
            f"drywisp{v}",
            wisp(v),
            v3(p[0], y if i == 0 else y + float(S.plan.y(*p)) - float(S.plan.y(*q)), p[1]),
            rng.uniform(0, 6),
            (w, float(np.clip(rng.lognormal(np.log(tall), 0.35), 0.10, 0.31)), w),
            str(rng.choice(DUSTY)),
            rng.random(),
        )


def oleander(v):
    """In a tub, on the square: long stems from the soil up, narrow leaves, a few heads still in flower. Made here and not with the trees, because it stands in the light of the arches and has to take it on the side they are."""

    def b(p):
        rng = np.random.default_rng(410 + v)
        potted.shape(p, potted.TERRE * (0.92, 1.05, 0.8)[v], 0.17, 0.29)
        stems = potted.fan(rng, (15, 12, 17)[v], (0.21, 0.26, 0.18)[v], (0.42, 0.33, 0.50)[v], lean=(1.2, 1.45, 1.0)[v])
        potted.plant(
            p,
            rng,
            stems,
            13,
            0.030,
            0.098,
            ((0.25, 0.34, 0.17), (0.30, 0.38, 0.19), (0.22, 0.32, 0.18))[v],
            first=0.22,
            k=4,
            open_=1.1,
            tone=0.4,
            wood=(0.33, 0.28, 0.21),
            thick=0.006,
        )
        for i in range((5, 3, 6)[v]):
            c = stems[(i * 2 + v) % len(stems)][2] + UP * 0.015
            for _ in range(7):
                d = unit(rng.normal(size=3) + UP * 0.5)
                u = unit(np.cross(d, v3(0.3, 0.1, 1)))
                q = c + d * 0.026
                p.b.add(
                    p.n,
                    "prop",
                    [q + u * 0.015, q + np.cross(d, u) * 0.015, q - u * 0.015, q - np.cross(d, u) * 0.015],
                    d,
                    [(0, 1, 2), (0, 2, 3)],
                    (0, 0),
                    (
                        *np.clip(
                            np.array(((0.74, 0.38, 0.42), (0.80, 0.77, 0.72), (0.72, 0.30, 0.36))[v]) * rng.uniform(0.8, 1.1), 0, 0.85
                        ),
                        0.5,
                    ),
                    (0.8, 0, 0, 0),
                )

    return b


def verge(S, rng):
    """Grass nobody sowed, along the road: thick by the kerb, and earth where people cut across. Only computers draw it, and only near."""
    P = S.plan
    roads = [r for r in P.roads.values() if r.id != "anello"]
    taken = unary_union([S.g.covered.buffer(0.12)] + [Polygon(b["poly"]).buffer(0.5) for b in P.d["buildings"]] + [P.holes.buffer(0.5)])
    prepare(taken)
    walls = unary_union([LineString(w["pts"]).buffer(0.35) for w in P.d["walls"]])
    prepare(walls)
    lawn = unary_union(S.g.squares.get("grass", []))
    prepare(lawn)
    n = 0
    for r in roads:
        for d in np.arange(1.5, r.length - 1, 0.34):
            for sg in (1, -1):
                for _ in range(3):
                    off = r.width / 2 + (r.walkL if sg > 0 else r.walkR) + 0.15 + rng.exponential(4.2)
                    q = r.at(d + rng.uniform(-0.3, 0.3), sg * off)[0]
                    if (
                        off > 18
                        or not S.near(q)
                        or not S.plan_inside(q)
                        or contains_xy(walls, *q)
                        or (contains_xy(taken, *q) and not contains_xy(lawn, *q))
                    ):
                        continue
                    lump = np.sin(q[0] * 0.9 + 1.7 * np.sin(q[1] * 0.5)) + np.sin(q[1] * 0.8 + 1.3 * np.sin(q[0] * 0.6))
                    if lump < rng.normal(-0.7, 0.6) or abs(min(abs(o.project(q[None])[1][0]) - o.width / 2 - 0.1 for o in roads)) < 0.12:
                        continue
                    if min(abs(o.project(q[None])[1][0]) - o.width / 2 - max(o.walkL, o.walkR) * (o is not r) for o in roads) < 0.05:
                        continue
                    e = 0.1
                    y = lambda a, b: float(P.y(a, b))
                    steep = np.hypot(y(q[0] + e, q[1]) - y(q[0] - e, q[1]), y(q[0], q[1] + e) - y(q[0], q[1] - e)) / (2 * e)
                    n += 1
                    if n % 3:
                        continue  # what stays is a few blades, and the earth between them
                    blades(S, q, y(*q) - 0.02 * steep, rng, 0.20 if off < r.width / 2 + 3 else 0.15)
        for d in np.arange(6, r.length - 4, 21.0):  # what falls out of a pocket
            q = r.at(d + rng.uniform(-3, 3), rng.choice([-1, 1]) * (r.width / 2 + max(r.walkL, r.walkR) + rng.uniform(0.3, 1.6)))[0]
            if S.near(q) and S.plan_inside(q) and not contains_xy(walls, *q) and not contains_xy(taken, *q):
                rng.random()
                S.parts.place(
                    "bottle", K.bottle, v3(q[0], float(P.y(*q)), q[1]), rng.uniform(0, 6), rng.uniform(0.8, 1.1), K.spent(q), rng.random()
                )
    path = LineString(P.d["route"])
    near = sorted(
        (path.distance(Point(float(o[0][0]), float(o[0][2]))), *np.round(o[0], 1).tolist())
        for k, v in S.parts.items.items()
        if re.fullmatch(r"(tall|straw|grass|dry|weed)(wisp)?\d", k)
        for o in v
        if o[0][1] < 10
    )  # on top of the tunnels it may grow where it likes
    if near and near[0][0] < 0.8:
        raise SystemExit(f"verge: grass under the wheels: {near[:6]}")
    print(f"   verge: the nearest blade is {near[0][0]:.2f} m from the line of the ride")
    print(f"   verge: {n} tufts by the road")


def feet(S, rng):
    """At the foot of a wall grass comes up where a joint opened: a clump, two paces of nothing, another one."""
    for w in S.plan.d["walls"]:
        if w["style"] != "travertine":
            continue
        for q, t in along(w["pts"], 0.8):
            if not S.near(q) or rng.random() > 0.30:
                continue
            n = np.array([-t[1], t[0]])
            big = rng.random() < 0.3
            for sg in (1, -1) if rng.random() < 0.3 else (rng.choice([1, -1]),):
                for _ in range(int(rng.integers(1, 4)) + 2 * big):
                    c = q + t * rng.normal(0, 0.26 if big else 0.15) + n * sg * (w.get("thick", 0.45) / 2 + 0.02 + abs(rng.normal(0, 0.05)))
                    k = rng.random()
                    v = int(rng.integers(2))
                    at_ = v3(c[0], float(S.plan.y(*c)) - 0.015, c[1])
                    if k < 0.93:
                        blades(
                            S, c, float(S.plan.y(*c)) - 0.01, rng, 0.15
                        )  # a round weed against a wall that a headlight has just lit is a black hole in it
                    else:
                        S.parts.place(
                            f"weed{v}",
                            tuft("weed", 60 + v, 4),
                            at_,
                            rng.uniform(0, 6),
                            np.array([1, rng.uniform(0.6, 1.1), 1]) * rng.uniform(0.22, 0.42),
                            str(rng.choice(DUSTY)),
                            rng.random(),
                        )
                if rng.random() < 0.5:
                    S.lay(
                        int(rng.choice([4, 5])),
                        *(q + n * sg * (w.get("thick", 0.45) / 2 + 0.24)),
                        float(np.arctan2(t[0], t[1])),
                        rng.uniform(0.35, 0.5),
                        rng.uniform(0.7, 1.3),
                        0.005 + rng.random() * 0.004,
                    )


def sills(S, y):
    """Between asphalt and cobbles a roller cannot make an edge: masons lay a row of slabs across the street, no two of one length, and pour the asphalt against it."""
    rng = np.random.default_rng(31)
    tar, stone, rows = (
        [],
        [S.g.lanes[r.id] for r in S.plan.roads.values() if r.surface == "sampietrini"] + S.g.squares.get("sampietrini", []),
        [],
    )
    for k, (cut, way) in S.plan.d["zones"].get("sills", {}).items():
        r = S.plan.roads[k]
        h = r.width / 2
        tar.append(S.g.lanes[k].intersection(r.ribbon(-h, h, *((0, cut) if way > 0 else (cut, r.length)))))
        stone.append(S.g.lanes[k].intersection(r.ribbon(-h, h, *((cut, r.length) if way > 0 else (0, cut)))))
        t = -h + 0.015
        while t < h - 0.02:
            l = rng.uniform(0.38, 0.78)
            l = h - 0.015 - t if h - 0.015 - t - l < 0.3 else l
            w = rng.uniform(0.30, 0.42)
            q, o = r.at(cut + rng.uniform(-0.035, 0.035), t + l / 2)[0], r.at(cut, t + l / 2 + 0.1)[0]
            d = o - r.at(cut, t + l / 2)[0]
            d /= np.linalg.norm(d)
            n = np.array([d[1], -d[0]])
            e = 0.3
            U = unit(v3(d[0], (y(q + d * e) - y(q - d * e)) / (2 * e), d[1]))
            F = unit(v3(n[0], (y(q + n * e) - y(q - n * e)) / (2 * e), n[1]))
            V = np.cross(F, U)
            V = V if V[1] > 0 else -V
            g = rng.uniform(0.27, 0.34)
            S.bag.box(
                S.chunk([q]),
                "kerb",
                v3(q[0], y(q), q[1]) + V * (0.007 + rng.uniform(-0.002, 0.002) - 0.07),
                U,
                V,
                np.cross(U, V),
                (l - rng.uniform(0.006, 0.014), 0.14, w),
                bevel=0.014,
                tint=(g, g * 0.97, g * 0.91, rng.random()),
                mask=(0.5, 0.7, 0.3, rng.random()),
                dens=8,
                faces="ulrfb",
                uv0=tuple(rng.uniform(0, 9, 2)),
            )
            rows.append(Polygon([q + d * a * l / 2 + n * b * 0.15 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
            t += l
    if not tar:
        return
    bare = unary_union(tar).buffer(0.03).intersection(unary_union(stone)).difference(unary_union(rows).buffer(0.06))
    bare = [np.round(g.centroid.coords[0], 1).tolist() for g in getattr(bare, "geoms", [bare]) if g.area > 0.03 * 0.25]
    if bare:
        raise SystemExit(f"arena: asphalt against cobbles with no slabs between them at {bare}")
    print(f"   sills: {len(rows)} slabs")


def build(S):
    P, rng = S.plan, np.random.default_rng(80)
    Z = P.d["zones"]
    c = P.d["colosseum"]
    y = lambda q: float(P.y(*q))

    def ring(deg, off):
        t = np.radians(deg)
        n = np.array([np.cos(t) / c["a"], np.sin(t) / c["b"]])
        return np.array([c["a"] * np.cos(t), c["b"] * np.sin(t)]) + off * n / np.linalg.norm(n)

    arc = lambda a, b, off: [ring(t, off) for t in np.linspace(a, b, max(2, int(abs(b - a) * 1.4)))]
    # kerbs of travertine round the three lawns, a hand higher than the paving, blackened where the tyres and the rain reach them
    for a, b in Z["beds"]["spans"]:
        near, far = Z["beds"]["near"], Z["beds"]["far"]
        for line in (arc(a, b, near), arc(a, b, far), [ring(a, near), ring(a, far)], [ring(b, near), ring(b, far)]):
            for q, t in along(line, 1.56):
                g = rng.uniform(0.40, 0.47)
                U = v3(t[0], 0, t[1])
                W = unit(np.cross(U, UP))
                S.bag.box(
                    S.chunk([q]),
                    "kerb",
                    v3(q[0], y(q) + 0.005 + rng.uniform(-0.003, 0.003), q[1]),
                    U,
                    UP,
                    W,
                    (1.554, 0.27, 0.18),
                    bevel=0.02,
                    tint=(g, g * 0.965, g * 0.89, rng.random()),
                    mask=(0.2, 0.8, 0.1, rng.random()),
                    dens=4,
                    faces="ufb",
                    uv0=tuple(rng.uniform(0, 9, 2)),
                )
    # barriers: two bends that close the square, two short runs on the step of the monument
    for line in Z["barriers"]["lines"] + [[p.tolist() for p in arc(*r, 5.5)] for r in Z["barriers"].get("step", [])]:
        for q, t in along(line, 2.32):
            if S.near(q):
                S.parts.place(
                    "barrier",
                    barrier,
                    v3(q[0], y(q), q[1]),
                    float(np.arctan2(t[0], t[1]) + np.pi / 2 + rng.normal(0, 0.025)),
                    1,
                    "#ffffff",
                    rng.random(),
                )
    sills(S, y)
    ruin(S, y)
    feet(S, np.random.default_rng(64))
    verge(S, np.random.default_rng(66))
    way = LineString(S.plan.d["route"])
    shut = [q for q in [*Z.get("posts", []), *([Z["kiosk"][:2]] if "kiosk" in Z else [])] if way.distance(Point(*q)) < 4]
    if shut:
        raise SystemExit(f"arena: iron where the scooter goes: {shut}")
    for x, z in Z.get("posts", []):
        S.parts.place("porch_bollard", bollard, v3(x, y((x, z)), z), 0, 1, "#ffffff", rng.random())
    for i, (x, z, a, k) in enumerate(Z.get("tubs", [])):
        S.parts.place(
            f"tub{i % 3}", oleander(i % 3), v3(x, y((x, z)), z), a, (2.3 * k**0.4, 2.3 * k, 2.3 * k**0.4), "#ffffff", rng.random()
        )
    if "kiosk" in Z:
        x, z, a = Z["kiosk"]
        S.parts.place("porch_kiosk", kiosk, v3(x, y((x, z)), z), a, 1, "#ffffff", 0.5)
    if "kiosk" in Z:  # the owner leaves one light on over the shutter, for the cats and against thieves
        N = v3(np.sin(a), 0, np.cos(a))
        q = v3(x, y((x, z)) + 2.42, z) + N * 1.0
        S.parts.place("lantern", K.lantern(), q, a, 1, "#ffffff", 0.5)
        S.lit.append(["lantern", len(S.parts.items["lantern"]) - 1, 5.2, 2.7, 0.95])
        S.lamps.append(["lantern", *map(float, q + N * 0.72 - UP * 0.05), 0])
    # a fence keeps people on the path along the bench, with the gaps they have made in it
    for q, t in along(arc(50, 129, 43.3), 2.0):
        a = np.degrees(np.arctan2(q[1] / c["b"], q[0] / c["a"]))
        if any(l.distance(Point(*q)) < h + 0.5 for l, h in S.g.trod[0]) or np.sin(a * 0.83) + np.sin(a * 0.37 + 1) > 1.45:
            continue
        S.parts.place(
            "netpost_paling",
            paling,
            v3(q[0], y(q), q[1]),
            float(np.arctan2(t[0], t[1]) + np.pi / 2 + rng.normal(0, 0.03)),
            1,
            "#ffffff",
            rng.random(),
        )
    # the bank and the lawns are mown twice a year: tufts, thicker where the mower does not reach
    from .ground import bare

    lawns = S.g.squares.get("grass", [])
    some = 0
    for g in lawns:
        prepare(g)
        x0, z0, x1, z1 = g.bounds
        edge = g.exterior
        wide = g.area > 2000
        R = Z["ruin"]
        for x, z in zip(rng.uniform(x0, x1, int((x1 - x0) * (z1 - z0) * 0.5)), rng.uniform(z0, z1, int((x1 - x0) * (z1 - z0) * 0.5))):
            if not contains_xy(g, x, z) or wide and any(l.distance(Point(x, z)) < h for l, h in S.g.trod[0]):
                continue
            e = 1e-1
            steep = abs(y((x + e, z)) - y((x - e, z))) / (2 * e) + abs(y((x, z + e)) - y((x, z - e))) / (2 * e)
            d = edge.distance(Point(x, z))
            lump = np.sin(x * 0.31 + 1.7 * np.sin(z * 0.13)) + np.sin(z * 0.27 + 1.3 * np.sin(x * 0.19))
            if rng.random() > min(
                1,
                (
                    0.5
                    if steep > 0.2
                    else 0.5
                    if d < 0.5
                    else 0.042
                    + (0.30 * np.exp(-max(0, d - 0.5) / 1.4) if wide else 0)
                    + (0.22 if wide and abs(np.hypot(x - R["x"], z - R["z"]) - 13) < 4.5 else 0)
                )
                * (0.55 + 0.45 * lump),
            ):
                continue
            some += 1
            if some % 3 or bare(x, z) > 0.5:
                continue  # of three tufts two were too many: a bank that burns in August is earth, with something on it here and there
            blades(S, (x, z), y((x, z)) - 0.02 - 0.03 * steep, rng, 0.19)
    # capers root in the joints of tuff, halfway up, and hang from there
    roads = list(P.roads.values())
    for w in P.d["walls"]:
        if w["style"] != "tuff" or w["h"] > 3.5:
            continue
        for q, t in along(w["pts"], 7.5):
            if rng.random() < 0.3:
                continue
            r = min(roads, key=lambda r: abs(r.project(q[None])[1][0]))
            o = r.at(r.project(q[None])[0][0])[0] - q if w.get("id") != "toe" else -q
            n = np.array([-t[1], t[0]])
            n = n if n @ o > 0 else -n
            k = int(rng.integers(3))
            up = rng.uniform(0.62, 1.0) * w["h"]
            S.parts.place(
                f"creeper{k}",
                hanging(20 + k),
                v3(q[0], y(q + n * 0.6) + up, q[1]) + v3(n[0], 0, n[1]) * (0.1 if up < w["h"] - 0.1 else 0),
                float(np.arctan2(n[0], n[1])),
                rng.uniform(0.45, 0.95),
                "#ffffff",
                rng.random(),
            )
