"""What the railway, the city and the archaeologists built: long walls, a viaduct, site fences, low walls of stone."""

import numpy as np
from shapely.geometry import Point, Polygon, box as sbox
from .mesh import LENT, UP, v3, unit, hexrgb
from . import parts as K, parapet, scalo, skin

LOOK = {  # skin, colour, coping, thickness, buttress every so many metres
    "railway": ("brick", (0.86, 0.80, 0.74), "#b3ab98", 0.8, 6.2),
    "parapet": ("plaster", (0.72, 0.68, 0.60), "#b9b1a1", 0.3, 0),
    "travertine": ("slab", (0.76, 0.71, 0.61), "#c9c0ad", 0.45, 0),
    "tuff": ("tuff", (1.05, 1.0, 0.95), "#b3a88f", 0.5, 0),
    "basin": ("slab", (0.62, 0.585, 0.51), "#a8a190", 0.5, 0),
}


def wall(S, w, seed):
    if not hasattr(S, "stones"):
        S.stones = []
    if w["style"] == "hoarding":
        return hoarding(S, w, seed)
    if S.plan.name == "colosseo" and w["style"] == "travertine":
        return parapet.build(S, w, seed)
    if S.plan.name == "sanlorenzo" and w["style"] == "railway" and w.get("id") != "mural":
        return scalo.railway(S, w, seed)
    rng = np.random.default_rng(500 + seed)
    mat, tint, cope, th, butt = LOOK[w["style"]]
    th = w.get("thick") or th
    mural = w.get("id") == "mural"
    bag = S.bag
    pts = np.array(w["pts"], float)
    H = w["h"]
    if mural:
        mat, tint = "plaster", (0.70, 0.665, 0.60)
    since = 9.0
    bends = S.plan.name == "colosseo"
    if bends and w["style"] == "tuff":
        mat, tint = (
            "roman",
            (0.90, 0.91, 0.90),
        )  # the hill is held by brick, thin and long as the Romans made it: a lantern that skims it finds every joint
    old = (
        bends and w.get("id") == "toe"
    )  # it holds the foot of a bank in a meadow nobody lights: soot and moss, and no new coping. As clean as the walls of the ramps it was a ribbon of ochre with a light of its own
    if old:
        tint, cope = (0.44, 0.41, 0.375), "#5d564a"
    if bends and mat == "slab":
        tint, cope = (0.60, 0.595, 0.565), "#b4b1a7"
        wet = np.random.default_rng(1700 + seed)
    else:
        wet = np.random.default_rng(1700 + seed)
    if (
        bends and mat == "slab" and H > 0.5
    ):  # where two parapets meet there is a post, as in the real ones: walls of different thickness never join well
        for q in (pts[0], pts[-1]) if w.get("id") else (pts[0] if np.hypot(*pts[0]) < np.hypot(*pts[-1]) else pts[-1],):
            if not S.near(q, 2):
                continue
            t = np.linalg.norm(q)
            N3 = v3(q[0] / t, 0, q[1] / t) if not w.get("id") else v3(0, 0, 1.0)
            U3 = np.cross(UP, N3)
            O = v3(q[0], float(S.plan.y(*q)), q[1])
            ch = S.chunk([q], 40)
            bag.box(
                ch,
                "sill",
                O + UP * (H / 2 - 0.2),
                U3,
                UP,
                N3,
                (0.57, H + 0.4, 0.57),
                bevel=0.012,
                tint=(0.55, 0.54, 0.505, 0.2),
                mask=(0.1, 0.5, 0.3, 0),
                dens=8,
                faces="lrfb",
                uv0=(rng.uniform(0, 9), 0),
            )
            bag.box(
                ch,
                "sill",
                O + UP * (H + 0.054),
                U3,
                UP,
                N3,
                (0.64, 0.128, 0.64),
                bevel=0.02,
                tint=(*hexrgb(cope), 0.2),
                mask=(0.4, 0.2, 0.55, 0),
                dens=8,
                faces="ulrfb",
                uv0=(rng.uniform(0, 9), 0),
            )
    if bends and w["style"] == "tuff" and H > 3.5:
        corner(S, pts, H, cope, rng)
    for a, b in zip(pts, pts[1:]):
        L = np.linalg.norm(b - a)
        since += L
        if L < 0.05 or not S.near((a + b) / 2, L / 2 + 6):
            continue
        U = (b - a) / L
        m = (a + b) / 2
        r = min(S.plan.roads.values(), key=lambda r: abs(r.project(m[None])[1][0]))
        c = r.at(r.project(m[None])[0][0])[0]
        N = np.array([-U[1], U[0]])
        flip = N @ (c - m) < 0
        N = -N if flip else N
        if np.cross(v3(U[0], 0, U[1]), UP) @ v3(N[0], 0, N[1]) < 0:
            a, b, U = b, a, -U
        U3, N3 = v3(U[0], 0, U[1]), v3(N[0], 0, N[1])
        k = max(1, round(L / 12))
        step = L / k
        age = 0.8 if mural else float(rng.uniform(0.78, 0.97) if bends else rng.uniform(0.55, 0.9))

        # a wall that bends does it little by little: on wet stone a sudden change of angle cuts the shine of a headlight in two
        def lean(q, ahead):
            if not bends:
                return N3
            j = next((j for j in range(len(pts)) if np.allclose(pts[j], q)), 0)
            o = [pts[j + s] - pts[j] for s in (-1, 1) if 0 <= j + s < len(pts)]
            o = [v3(-d[1], 0, d[0]) / np.linalg.norm(d) for d in o]
            o = [n if n @ N3 > 0 else -n for n in o]
            return unit(sum(o)) if len(o) == 2 and o[0] @ o[1] > 0.9 else N3

        E0, E1 = lean(a, 0), lean(b, 1)
        K0, K1 = ((E @ U3) / (E @ N3) for E in (E0, E1))
        mitre = lambda q, E: bends and not np.allclose(E, N3) and not any(np.allclose(q, z) for z in (pts[0], pts[-1]))
        M0, M1 = mitre(a, E0), mitre(b, E1)  # cut at half the angle, as a mason does
        for i in range(k):
            p0, p1 = a + U * step * i, a + U * step * (i + 1)
            g0, g1 = float(S.plan.y(*p0)), float(S.plan.y(*p1))
            lo = min(g0, g1) - 0.4
            walk = S.plan.areas.get("sidewalk")
            O = v3(p0[0], 0, p0[1])
            ch = S.chunk([(p0 + p1) / 2], 40)
            slope = (g1 - g0) / step
            T = lambda u: g0 + slope * u + H
            vs = [0, 0.4 - min(0, 0), 1.2, H * 0.55, H - 0.5, H] if H > 2 else [0, H * 0.5, H]
            tub = w["style"] == "basin"
            e = th / 2 if tub else 0 if w.get("id") else 0.06
            pad = 0.06 if bends else e
            ends = lambda off: (off * K0 if M0 else -e, off * K1 if M1 else e)
            us = np.linspace(0, step, max(2, round(step / 3) + 1))  # round a bend the pieces overlap, or a line of sky shows
            spouts = (
                [step * wet.uniform(0.25, 0.75)] if bends and mat == "roman" and H > 2 and wet.random() < 0.45 else []
            )  # rain comes out of a wall where somebody left it a hole, and only there it draws a stripe
            V = unit(UP)
            uv0 = (i * step + seed * 3.7, 0)
            laid = bends and mat == "slab"
            drawn = (
                lambda u, h: ((u + uv0[0]) * 1.7, h + 0.56 - H * 0.54)
            )  # the joints that the shader draws every .56 metres run along the wall, half way up, or on a ramp they cross it like a scratch
            dirt = (
                1 if bends else min(1, H / 1.6)
            )  # what runs down three metres of wall makes a rim as high as a chair black from top to bottom

            def face(off, u_, n_, near):  # follows the slope of the ground
                P, M, L2, q, NN = [], [], [], [], []
                hs = [-0.5] + vs
                x0, x1 = ends(off)
                us = np.linspace(x0 * (i == 0), step + x1 * (i == k - 1), max(2, round(step / (0.9 if old else 3)) + 1))
                us = np.unique(np.r_[us, [q + d for q in spouts for d in (-0.42, -0.13, 0.13, 0.42)]])
                below = lambda u: max([max(0, 1 - max(0, abs(u - q) - 0.1) / 0.3) for q in spouts] or [0])
                for h in hs:
                    for u in us:
                        t_ = np.clip((step * i + u) / L, 0, 1)
                        NN.append(
                            unit(
                                E0 * max(0, 1 - t_ * L / 4) + N3 * min(1, t_ * L / 4, (1 - t_) * L / 4) + E1 * max(0, 1 - (1 - t_) * L / 4)
                            )
                            * n_
                        )
                        P.append(O + U3 * u + UP * (g0 + slope * u + h) + N3 * off)
                        M.append(
                            (
                                max(0.10, 0.95 * below(u) * max(0, 1 - max(0, H - 0.5 - h) / 2.4))
                                if bends and mat == "roman"
                                else 0.8 * dirt * max(0, 1 - (H - h) / (1.6 * dirt)),
                                dirt * np.clip(1 - h / (0.8 * dirt), 0, 1),
                                dirt * np.clip(1 - (H - h) / (0.5 * dirt), 0, 1),
                                0,
                            )
                        )
                        L2.append((u + pad, h + 0.5))
                        q.append(drawn(u, h) if laid else (u + uv0[0], h + g0 + slope * u))
                c = bag.atlas.chart(step + 2 * pad, H + 0.5, 8 if near else 3)
                if near and w.get("id"):
                    S.faces.setdefault(w["id"], []).append(
                        dict(
                            o=[float(v) for v in (O + N3 * off)],
                            u=[float(v) for v in U3],
                            n=[float(v) for v in N3],
                            width=float(step),
                            height=float(H),
                            ground=g0,
                            slope=float(slope),
                            chart=c,
                        )
                    )
                n = len(us)
                F = [
                    t
                    for j in range(len(hs) - 1)
                    for x in range(n - 1)
                    for t in ((j * n + x, j * n + x + 1, (j + 1) * n + x + 1), (j * n + x, (j + 1) * n + x + 1, (j + 1) * n + x))
                ]
                F = F if n_ > 0 else [f[::-1] for f in F]
                if old:
                    t_ = np.array([(p[0], p[2], p[1]) for p in P])
                    damp = (
                        1
                        + 0.30 * np.sin(t_[:, 0] * 0.61 + 1.9 * np.sin(t_[:, 1] * 0.37))
                        + 0.16 * np.sin(t_[:, 1] * 1.9 + t_[:, 0] * 1.3 + t_[:, 2] * 2.2)
                    )
                    hue = np.c_[np.array(tint) * damp[:, None], np.full(len(P), age)]
                bag.add(ch, mat, P, NN if bends else N3 * n_, F, q, hue if old else (*tint, age), M, L2, c)

            def ashlar(off, n_):
                """What a parapet in Rome is made of: blocks of travertine two or three feet long, laid in two courses. Joints a
                finger deep, edges that prams and scooters have been breaking for a century, the dirt of the road on the lower one."""
                x0, x1 = ends(off)
                x0, x1 = x0 * (i == 0), step + x1 * (i == k - 1)
                c = bag.atlas.chart(step + 2 * pad, H + 0.5, 8)
                ys = [0, H * 0.54, H] if H > 0.6 else [0, H]  # one course from end to end
                at = lambda u, h, d: O + U3 * u + UP * (g0 + slope * u + h) + N3 * (off + n_ * d)
                L_ = lambda q: [(u + pad, h + 0.5) for u, h in q]

                def out(u):
                    t_ = np.clip((step * i + u) / L, 0, 1)
                    return (
                        unit(E0 * max(0, 1 - t_ * L / 4) + N3 * min(1, t_ * L / 4, (1 - t_) * L / 4) + E1 * max(0, 1 - (1 - t_) * L / 4))
                        * n_
                    )

                q = [(x0, -0.5), (x1, -0.5), (x1, H), (x0, H)]
                turned = lambda F: F if n_ > 0 else [f[::-1] for f in F]
                bag.add(
                    ch,
                    "slab",
                    [at(u, h, -0.013) for u, h in q],
                    N3 * n_,
                    turned([(0, 1, 2), (0, 2, 3)]),
                    [drawn(u, h) for u, h in q],
                    (*(c_ * 0.62 for c_ in tint), age),
                    [(0, 1, 0, 0)] * 2 + [(0.8, 0, 0.6, 0)] * 2,
                    L_(q),
                    c + LENT,
                )  # what is behind the joints. A phone does without the blocks (chunks called farb, see level.ts) and draws this, as a wall
                if w.get("id") and n_ > 0:
                    S.faces.setdefault(w["id"], []).append(
                        dict(
                            o=[float(v) for v in (O + N3 * off)],
                            u=[float(v) for v in U3],
                            n=[float(v) for v in N3],
                            width=float(step),
                            height=float(H),
                            ground=g0,
                            slope=float(slope),
                            chart=c,
                        )
                    )
                for j, (y0, y1) in enumerate(zip(ys, ys[1:])):
                    cuts = [x0]
                    while x1 - cuts[-1] > 1.25:
                        cuts.append(cuts[-1] + rng.uniform(0.6, min(1.2, x1 - cuts[-1] - 0.6)))
                    for a_, b_ in zip(cuts, [*cuts[1:], x1]):
                        g = rng.uniform(0.003, 0.0065)
                        a_, b_ = a_ + g, b_ - g
                        lo_, hi = (-0.5 if j == 0 else y0 + g), y1 - (g if j < len(ys) - 2 else 0)
                        proud = rng.uniform(-0.002, 0.003)
                        tone = (
                            np.array((0.55, 0.54, 0.505))
                            * rng.uniform(0.93, 1.07)
                            * np.array([1, rng.uniform(0.99, 1.01), rng.uniform(0.97, 1.02)])
                        )
                        S.stones.append(
                            float(tone @ (0.21, 0.72, 0.07))
                        )  # one quarry: from a block to the next the colour hardly moves. Travertine that has stood by a road for a century is grey: the lamps make it warm, not the stone

                        # each corner has lost something, one in ten a piece as large as a walnut
                        cx, cy = (
                            np.where(rng.random(4) < 0.10, rng.uniform(0.020, 0.034, 4), rng.uniform(0.008, 0.015, 4)) for _ in range(2)
                        )
                        foot = lo_ if j else 0.0
                        I = [
                            (a_ + cx[0], lo_ + cy[0] * (j > 0)),
                            (b_ - cx[1], lo_ + cy[1] * (j > 0)),
                            (b_ - (cx[1] + cx[2]) / 2 * 0.8, max(foot, 0) + (y1 - y0) * 0.3),
                            (a_ + (cx[0] + cx[3]) / 2 * 0.8, max(foot, 0) + (y1 - y0) * 0.3),
                            (b_ - cx[2], hi - cy[2]),
                            (a_ + cx[3], hi - cy[3]),
                        ]
                        Q = [(a_, lo_), (b_, lo_), (b_, hi), (a_, hi)]
                        F = [
                            (0, 1, 2),
                            (0, 2, 3),
                            (3, 2, 4),
                            (3, 4, 5),
                            (6, 0, 3),
                            (6, 3, 9),
                            (3, 5, 9),
                            (7, 2, 1),
                            (7, 8, 2),
                            (2, 8, 4),
                            (9, 5, 4),
                            (9, 4, 8),
                        ] + ([(6, 7, 1), (6, 1, 0)] if j else [])
                        tilt = U3 * rng.normal(0, 0.02) + UP * rng.normal(0, 0.02)
                        side = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                        NN = [unit(out(u) + tilt) for u, _ in I] + [
                            unit(out(u) * 0.8 + U3 * sx * 0.5 + 0.6 * UP * sy * (0.8 if j or sy > 0 else 0))
                            for (u, _), (sx, sy) in zip(Q, side)
                        ]
                        # rain and exhaust do not know where a block ends: stains, streaks and the dark foot run across the joints, all along the wall
                        V_ = I + Q
                        run = lambda u: u + uv0[0]
                        dirt_ = lambda h: (
                            0.14 * max(0, 1 - (H - h) / 0.5),
                            0.8 * float(np.clip(1.15 - h / 0.3, 0, 1)),
                            float(np.clip(1 - (H - h) / 0.22, 0, 1)) * 0.5,
                            0,
                        )
                        cloud = lambda u, h: (
                            1 + 0.055 * np.sin(run(u) * 0.83 + 1.3 * np.sin(run(u) * 0.29)) + 0.035 * np.sin(run(u) * 2.1 + h * 3)
                        )
                        foul = lambda u, h: (
                            cloud(u, h) * (1 - 0.34 * float(np.clip(1 - (h - 0.05) / (0.17 + 0.05 * np.sin(run(u) * 1.7)), 0, 1)))
                        )
                        bag.add(
                            "farb" + ch,
                            "sill",
                            [at(u, h, proud) for u, h in I] + [at(u, h, -0.014) for u, h in Q],
                            NN,
                            turned(F),
                            np.array([(run(u), h) for u, h in V_]),
                            [(*np.clip(tone * foul(u, h), 0, 1), 0.2) for u, h in I]
                            + [(*np.clip(tone * 0.42 * foul(u, h), 0, 1), 0.2) for u, h in Q],
                            [dirt_(h) for _, h in V_],
                            L_(V_),
                            c,
                        )

            if laid:
                ashlar(th / 2, 1)
                ashlar(-th / 2, -1)
            else:
                face(th / 2, U3, 1, True)
            for q in spouts:
                bag.box(
                    ch,
                    "sill",
                    O + U3 * q + N3 * (th / 2 + 0.06) + UP * (g0 + slope * q + H - 0.5),
                    U3,
                    UP,
                    N3,
                    (0.15, 0.11, 0.24),
                    bevel=0.012,
                    tint=(0.42, 0.40, 0.36, 0.9),
                    mask=(0.6, 0.3, 0.6, 0.4),
                    dens=7,
                    faces="ulrfd",
                )
            if not laid:
                face(-th / 2, U3, -1, w["style"] in ("travertine", "tuff", "parapet", "basin"))
            along = unit(v3(p1[0], g1, p1[1]) - v3(p0[0], g0, p0[1]))
            mid = v3(*((lambda q: (q[0], (g0 + g1) / 2, q[1]))((p0 + p1) / 2)))
            ov = 0.06 if H > 1.4 else 0.04
            hc = 0.16 if H > 2 else 0.12
            stones = max(1, round(step / 1.4))
            if S.plan.name == "colosseo" and mat == "slab":
                bag.box(
                    ch,
                    "sill",
                    mid + UP * (H + hc / 2 - 0.018),
                    along,
                    unit(np.cross(N3, along)),
                    N3,
                    (step + 0.12, hc, th + 2 * ov - 0.012),
                    tint=(0.40, 0.37, 0.32, 0.9),
                    mask=(0, 0.4, 0, 0),
                    dens=2,
                    faces="ufb",
                )  # mortar in the joints, a few millimetres down
            w0, w1 = (
                abs(K0) * (th / 2 + ov) * (M0 and i == 0),
                abs(K1) * (th / 2 + ov) * (M1 and i == k - 1),
            )  # and the coping reaches the corner on the long side
            if laid:  # hands, elbows and the seats of trousers have rounded it; no two pieces are as long, and none lies quite straight
                cuts = [-step / 2 - w0]
                while step / 2 + w1 - cuts[-1] > 2.3:
                    cuts.append(cuts[-1] + rng.uniform(1.1, min(2.1, step / 2 + w1 - cuts[-1] - 1.1)))
                for a_, b_ in zip(cuts, [*cuts[1:], step / 2 + w1]):
                    round_ = rng.uniform(0.018, 0.030)
                    bag.box(
                        ch,
                        "sill",
                        mid
                        + along * (a_ + b_) / 2
                        + N3 * rng.normal(0, 0.002)
                        + UP * (H + hc / 2 - 0.01 + float(np.clip(rng.normal(0, 0.0012), -0.0025, 0.0025))),
                        unit(along + UP * float(np.clip(rng.normal(0, 0.0006), -0.001, 0.001))),
                        unit(np.cross(N3, along)),
                        N3,
                        (b_ - a_ - rng.uniform(0.004, 0.010), hc, th + 2 * ov + rng.normal(0, 0.005)),
                        bevel=round_,
                        tint=(
                            *np.clip(
                                np.array(hexrgb(cope))
                                * rng.uniform(0.96, 1.03)
                                * np.array([1, rng.uniform(0.995, 1.005), rng.uniform(0.985, 1.01)]),
                                0,
                                1,
                            ),
                            0.2,
                        ),
                        mask=(0.55, 0.1, float(rng.uniform(0.55, 0.68)), 0.5),
                        dens=8,
                        faces="ufb",
                        uv0=(uv0[0] + (a_ + b_) / 2, 0),
                    )
            for j in range(0 if laid else stones):
                t = (j + 0.5) / stones - 0.5
                g0_, g1_ = w0 * (j == 0), w1 * (j == stones - 1)
                lap = (th / 2 + ov) * (1 if abs(U[0]) > 0.5 else -1) if tub else 0
                g0_, g1_ = (
                    g0_ + lap * (i == 0 and j == 0),
                    g1_ + lap * (i == k - 1 and j == stones - 1),
                )  # round a basin two sides run through and the others stop against them
                bag.box(
                    ch,
                    "sill" if mat != "slab" or bends else "slab",
                    mid + along * (t * step + (g1_ - g0_) / 2) + UP * (H + hc / 2 - 0.01 + rng.normal(0, 0.003)),
                    along,
                    unit(np.cross(N3, along)),
                    N3,
                    (step / stones + g0_ + g1_ - (0.0005 if bends else 0.006), hc, th + 2 * ov),
                    bevel=0.007 if bends else 0.02,
                    tint=(*(np.array(hexrgb(cope)) * (rng.uniform(0.9, 1.1) if bends else rng.uniform(0.86, 1.04))), 0.2 if bends else 0.8),
                    mask=(0.4, 0.2, float(rng.uniform(0.25, 0.7)), rng.random()) if bends else (0.2, 0, 0.2, rng.random()),
                    dens=7,
                    faces="ufb" if bends else "uflrbd",
                    uv0=(rng.uniform(0, 9), rng.uniform(0, 9)),
                )
            if bends and H > 2:  # higher than the eye one sees the coping from below
                for q in (th / 2 - 0.01, -th / 2 - ov):
                    bag.panel(
                        ch,
                        "sill",
                        mid - along * (step / 2 + 0.03) + N3 * q + UP * (H - 0.008),
                        along,
                        N3,
                        [0, step + 0.06],
                        [0, ov + 0.01],
                        tint=(*(np.array(hexrgb(cope)) * 0.9), 0.85),
                        mask=lambda x, y: (0.4, 0.2, 0.5, 0.3),
                        dens=7,
                    )
            # the stone of the foot and of the coping says it is young: old stone gets patches with an outline, one every metre or so, and a long low wall of them is a zebra
            over = 0.09 if bends else 0
            sl = UP * slope  # where the wall bends the pieces of the plinth run into each other: no crack
            if mural:
                scalo.foot(S, O + N3 * th / 2, U3, N3, step, g0, g1, uv0, i)
            elif H > 2:
                bag.sweep(
                    ch,
                    "sill",
                    [O + UP * g0 + N3 * th / 2 - (U3 + sl) * over, O + U3 * step + UP * g1 + N3 * th / 2 + (U3 + sl) * over],
                    [(0.08, -0.4), (0.08, 0.55), (0.03, 0.62), (0, 0.63)],
                    side=N3,
                    tint=(*(np.array(hexrgb("#9c9484")) * np.random.default_rng(2600 + 31 * seed + i).uniform(0.93, 1.05)), 0.18),
                    mask=[(0, 1, 0, 0), (0, 0.3, 0, 0), (0.3, 0, 0, 0), (0, 0, 0, 0)],
                    dens=7,
                    uv0=uv0,
                )
            if butt and not mural:
                for x in np.arange(butt / 2, step, butt):
                    bag.box(
                        ch,
                        mat,
                        O + U3 * x + N3 * (th / 2 + 0.12) + UP * (g0 + slope * x + (H - 0.5) / 2),
                        U3,
                        UP,
                        N3,
                        (0.9, H + 0.3, 0.28),
                        bevel=0.015,
                        tint=(*tint, age),
                        mask=(0.4, 0.15, 0.2, 0),
                        dens=7,
                        faces="flr",
                        uv0=(x + uv0[0], 0),
                    )

            class o:
                pass

            o.S, o.U, o.N = S, U3, N3
            o.at = lambda u, y, q=0.0: O + U3 * u + UP * y + N3 * (th / 2 + q)
            clear = (
                not bends
                or min(H - 0.55, 3.0)
                + g0
                + slope * step / 2
                - max(float(S.plan.y(*(O + U3 * step / 2 + N3 * e)[[0, 2]])) for e in (-1.6, -0.8, 0.8, 1.6))
                > 0.95
            )  # not where the bank buries the wall up to its lamp: it would be a lantern planted in the earth
            if (
                w["style"] == "tuff" and S.night and since > 15 and clear
            ):  # the old walls are lit by a lantern here and there, with dark between them
                since = 0.0
                q = o.at(step / 2, g0 + slope * step / 2 + min(H - 0.55, 3.0))
                die = rng.random()
                glass = Point(*(q + N3 * 0.7)[[0, 2]])
                if not any(
                    Polygon(b["poly"]).buffer(0.7).contains(glass) for b in S.plan.d["buildings"]
                ):  # not where a house stands in front of the wall: its arm would come out of somebody's window
                    S.parts.place("lantern", K.lantern(), q, float(np.arctan2(N3[0], N3[2])), 1, "#ffffff", die)
                    S.lit.append(["lantern", len(S.parts.items["lantern"]) - 1, 5.2, 2.7, 0.95])
                    S.lamps.append(["lantern", *map(float, q + N3 * 0.72 - UP * 0.05), 0])
            # the wall goes down the hill and its top with it: above the top there is an opening, and nobody writes on an opening
            if H > 3 and not mural:
                S.tags(
                    o,
                    (g0 + g1) / 2,
                    step,
                    ([(x - 0.5, x + 0.5, 0, 99, 0) for x in np.arange(butt / 2, step, butt)] if butt else [])
                    + [(x, x + 1, min(g0 + slope * x, g0 + slope * (x + 1)) + H + 0.25, 999, 0) for x in range(int(step) + 1)],
                    rng,
                    1.3,
                )
            if H > 3 and rng.random() < 0.35:
                S.over(O, U3, N3, step * 0.6, g0 + H + 0.1, rng)
            if H > 3 and not mural and rng.random() < 0.5:
                S.parts.place("aircon", K.aircon, O, 0, 0) if False else None
    if mural:
        nights(S, w)


def corner(S, pts, H, cope, rng):
    """Where a high wall meets a low one: a pier with long and short stones in turn, and the coping of the high one goes round it. The low one dies against it."""
    others = [np.array(q, float) for v in S.plan.d["walls"] for q in (v["pts"][0], v["pts"][-1]) if v["h"] != H]
    for q, before in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        if not S.near(q, 2) or not any(np.allclose(q, o) for o in others):
            continue
        d = (q - before) / np.linalg.norm(q - before)
        W, U = v3(d[0], 0, d[1]), None
        U = np.cross(UP, W)
        O = v3(q[0], float(S.plan.y(*q)), q[1])
        ch = S.chunk([q], 40)
        y, i = -0.3, 0
        col = np.array(hexrgb("#8f8470"))
        S.bag.box(
            ch,
            "sill",
            O + W * 0.01 + UP * (H / 2 - 0.15),
            U,
            UP,
            W,
            (0.565, H + 0.3, 0.60),
            tint=(0.24, 0.215, 0.18, 0.9),
            mask=(0.4, 0.5, 0, 0),
            dens=4,
            faces="lrf",
        )  # mortar behind the joints, or the sky shows through them
        while y < H - 0.02:
            h = min(rng.uniform(0.38, 0.46), H - y)
            h = H - y if H - y - h < 0.2 else h
            long = i % 2
            t = (*(col * rng.uniform(0.82, 1.08)), 0.9)
            m = (0.3 * (y > H - 1), max(0, 1 - y / 0.9), 0.2, rng.random())
            deep = 1.04 if long else 0.62
            S.bag.box(
                ch,
                "sill",
                O + W * (0.32 - deep / 2) + UP * (y + h / 2),
                U,
                UP,
                W,
                (0.58 + rng.uniform(0, 0.014), h - 0.008, deep),
                bevel=0.012,
                tint=t,
                mask=m,
                dens=7,
                faces="lrf",
                uv0=tuple(rng.uniform(0, 9, 2)),
            )  # flush with the wall, a finger proud of it
            y += h
            i += 1
        S.bag.box(
            ch,
            "sill",
            O + W * 0.02 + UP * (H + 0.07),
            U,
            UP,
            W,
            (0.70, 0.175, 0.76),
            bevel=0.01,
            tint=(*(np.array(hexrgb(cope)) * 0.95), 0.85),
            mask=(0.4, 0.2, 0.5, 0.3),
            dens=7,
            faces="ulrfbd",
            uv0=tuple(rng.uniform(0, 9, 2)),
        )


def hoarding(S, w, seed):
    """Corrugated steel round a site that opened years ago, with posters."""
    rng = np.random.default_rng(700 + seed)
    pts = np.array(w["pts"], float)
    H = w["h"]
    stuck = set()
    paint = rng.choice(["#5d6f7c", "#7f8a86", "#8a7f6a"])
    for a, b in zip(pts, pts[1:]):
        L = np.linalg.norm(b - a)
        U = (b - a) / L
        m = (a + b) / 2
        r = min(S.plan.roads.values(), key=lambda r: abs(r.project(m[None])[1][0]))
        c = r.at(r.project(m[None])[0][0])[0]
        N = np.array([-U[1], U[0]])
        N = -N if N @ (c - m) < 0 else N
        if np.cross(v3(U[0], 0, U[1]), UP) @ v3(N[0], 0, N[1]) < 0:
            a, b, U = b, a, -U
        yaw = float(np.arctan2(N[0], N[1]))
        n = round(L)
        U3, N3 = v3(U[0], 0, U[1]), v3(N[0], 0, N[1])
        for i in range(n):
            q = a + U * (i + 0.5) * L / n
            g = float(S.plan.y(*q))
            S.parts.place(
                "sheet",
                K.sheet,
                v3(q[0], g + 0.06 + rng.uniform(-0.03, 0.03), q[1]),
                yaw + rng.normal(0, 0.012),
                (L / n, H + rng.uniform(-0.04, 0.04), 1),
                tuple(np.clip(np.array(hexrgb(paint)) * rng.uniform(0.8, 1.12), 0, 1)),
                rng.random(),
            )
            if i % 3 == 0:
                S.parts.place(f"netpost{H:.1f}", K.netpost(H), v3(q[0], g, q[1]) - N3 * 0.06, yaw, 1, "#5a5750", rng.random())
            t = int(rng.choice([12, 13, 9, 10, 8]))
            if rng.random() < 0.3 and t not in stuck:
                t > 11 and stuck.add(t)
                S.decal(t, v3(q[0], g + rng.uniform(1.1, 1.5), q[1]) + N3 * 0.04, U3, UP, 0.7, 0.95)


def viaduct(S, b):
    """A road on stilts over the street: beams, a stained deck, square piers. The rail lines pass above and nobody looks up."""
    if S.plan.name == "sanlorenzo":
        return scalo.viaduct(S, b)
    P = np.array(b["poly"], float)
    U, V = P[1] - P[0], P[3] - P[0]
    L, W = np.linalg.norm(U), np.linalg.norm(V)
    U, V = U / L, V / W
    base = float(np.median(S.plan.y(P[:, 0], P[:, 1])))
    y = base + 6.1
    ch = "viaduct"
    U3, V3 = v3(U[0], 0, U[1]), v3(V[0], 0, V[1])
    O = v3(P[0][0], 0, P[0][1])
    con = (0.60, 0.57, 0.52)
    at = lambda u, v, h: O + U3 * u + V3 * v + UP * h
    F = np.cross(U3, UP)
    down = 1 if np.cross(U3, V3)[1] < 0 else -1
    S.bag.panel(
        ch,
        "cement",
        at(0, 0, y + 0.9) if down > 0 else at(0, W, y + 0.9),
        U3,
        V3 * down,
        np.linspace(0, L, 13),
        [0, W],
        None,
        (*con, 0.8),
        lambda u, v: (0.6, 0, 0.8, 0),
        5,
    )
    n = 5
    for k in range(n):
        v = (k + 0.5) * W / n
        S.bag.box(
            ch,
            "cement",
            at(L / 2, v, y + 0.45),
            U3,
            UP,
            V3,
            (L, 0.95, 0.55),
            bevel=0.03,
            tint=(*con, 0.75),
            mask=(0.8, 0, 0.4, 0),
            dens=5,
            faces="fbd",
            uv0=(k * 7, 0),
        )
    for v, sg in ((0, -1), (W, 1)):
        S.bag.box(
            ch,
            "cement",
            at(L / 2, v + sg * 0.25, y + 1.15),
            U3,
            UP,
            V3,
            (L, 0.5, 0.9),
            bevel=0.03,
            tint=(*con, 0.9),
            mask=(0.9, 0, 1, 0),
            dens=7,
            faces="fbdu",
        )
        S.bag.box(
            ch,
            "cement",
            at(L / 2, v + sg * 0.42, y + 1.9),
            U3,
            UP,
            V3,
            (L, 1.0, 0.18),
            bevel=0.02,
            tint=(*con, 0.9),
            mask=(0.8, 0, 0.8, 0),
            dens=6,
            faces="fbu",
        )
        r = 2.0
        for u in np.arange(0, L, 2.0):
            S.parts.place(
                "rail_2.0", K.rail(2.0, 1.0, 0.4), at(u, v + sg * 0.42, y + 2.4), float(np.arctan2(V[0], V[1])), 1, "#6f7672", 0.5
            )
    roads = [r.ribbon(-r.width / 2 - r.walkR - 0.7, r.width / 2 + r.walkL + 0.7) for r in S.plan.roads.values()]
    for u in np.arange(6, L - 3, 14.0):
        spot = lambda u: Polygon([(at(u + i, v, 0))[[0, 2]] for i, v in ((-0.6, 0), (0.6, 0), (0.6, W), (-0.6, W))])
        while any(g.intersects(spot(u)) for g in roads) and u < L:
            u += 0.5
        S.bag.box(
            ch,
            "cement",
            at(u, W / 2, y - 0.35),
            U3,
            UP,
            V3,
            (1.3, 0.8, W - 0.6),
            bevel=0.03,
            tint=(*con, 0.8),
            mask=(0.8, 0, 0.7, 0),
            dens=6,
        )
        for v in (1.4, W - 1.4):
            S.bag.box(
                ch,
                "cement",
                at(u, v, base + (y - base - 0.7) / 2 - 0.2),
                U3,
                UP,
                V3,
                (0.95, y - base - 0.3, 0.95),
                bevel=0.05,
                tint=(*con, 0.8),
                mask=(0.3, 0.35, 0.2, 0),
                dens=8,
                faces="flrb",
            )
            S.anchors.setdefault("piers", []).append([*map(lambda q: round(float(q), 2), at(u, v, base)[[0, 2]]), 0.7])


WORDS = 0.35  # metres kept clear round what is written on the mural


def cabinet(k):
    """The grey box of the electric company: two doors, a vent, a plinth of cement somebody poured around it in a hurry."""

    def b(p):
        c = K.col(("#7f8780", "#8a8a80")[k])
        T = dict(tint=c, own=0, rough=0.62, grime=1)
        w, h, d = ((0.86, 1.22, 0.32), (0.62, 1.02, 0.28))[k]
        p.box((0, 0.06, d / 2), (w + 0.10, 0.16, d + 0.06), tint=K.col("#6f6b62"), own=0, rough=0.95, grime=1, bevel=0.01)
        p.box((0, 0.14 + h / 2, d / 2), (w, h, d), bevel=0.012, **T)
        p.box(
            (0, 0.14 + h + 0.02, d / 2 + 0.012), (w + 0.05, 0.045, d + 0.05), bevel=0.008, tint=K.col("#6f766f"), own=0, rough=0.6, grime=1
        )
        for s in (-1, 1):
            p.box((s * w / 4, 0.14 + h / 2 - 0.01, d + 0.004), (w / 2 - 0.022, h - 0.07, 0.012), bevel=0.004, **T)
            p.box(
                (s * 0.045, 0.14 + h * 0.52, d + 0.016),
                (0.022, 0.12, 0.016),
                tint=K.col("#3a3c3a"),
                own=0,
                rough=0.5,
                metal=0.4,
                faces="fudlr",
            )
            for q in range(5):
                p.box(
                    (s * w / 4, 0.14 + h * 0.86 - q * 0.022, d + 0.0115), (w * 0.30, 0.008, 0.004), tint=K.col("#30322f"), own=0, faces="f"
                )

    return b


def nights(S, w):
    """What the painters did not do. The mural is two years old and the first metre and a half of it belongs to everybody: signatures one over the other, plaster
    that the damp pushed off with the paint on it, black from the coping, grass where the wall meets the pavement. The words that tell something stay clean.
    Here are the things with a thickness; names and streaks are in the painting (tools/mural/wall.py, whose LOST is the same list of holes), because the painting lies over the wall and would hide them. A phone sees the holes without what is in them."""
    z = S.plan.d["zones"].get("mural")
    faces = S.faces.get(w.get("id")) or []
    if not z or not faces:
        return
    rng = np.random.default_rng(4100)
    words = z.get("words", [])
    clear = lambda a, b: a > z["from"] and b < z["to"] and not any(a < q + WORDS and b > p - WORDS for p, q in words)

    class At(scalo.Flat):
        pass

    def on(v):
        """The stretch of wall that has this z, and where on it."""
        for f in faces:
            u = (v - f["o"][2]) / f["u"][2]
            if 0 <= u < f["width"]:
                return f, u

    def lay(f):
        N = np.array(f["n"])
        return At(
            S,
            "rich_" + S.chunk([np.array(f["o"])[[0, 2]] + np.array(f["u"])[[0, 2]] * f["width"] / 2], 40),
            np.array(f["o"]) * v3(1, 0, 1),
            np.array(f["u"]),
            f["width"],
            N,
            f["ground"],
            f["ground"] + f["slope"] * f["width"],
            (0.70, 0.665, 0.60),
            0.8,
            7,
            (0, 0),
        )

    lost = 0
    for v, wide, tall in ((79.5, 3.6, 1.05), (109.0, 4.4, 0.85), (136.2, 3.4, 1.15), (87.6, 1.5, 0.6), (164.5, 2.4, 0.8)):
        got = on(v)
        if not got or not clear(v - wide / 2, v + wide / 2):
            continue
        f, u = got
        o = lay(f)
        u = float(np.clip(u, wide / 2 + 0.1, f["width"] - wide / 2 - 0.1))
        g = f["ground"] + f["slope"] * u
        A = skin.Sheet(o, 0.012, -0.0, f["ground"] - 0.5, f["chart"], o.tint, [], skin.Damp(int(rng.integers(1e4)), 1.1, 0.7, 0.4))
        A.flake(
            skin.lost(u, g + 0.60, wide, tall, rng, 13).intersection(sbox(u - wide / 2, g + 0.60, u + wide / 2, g + 2.7)),
            rng,
            (("cement", (0.63, 0.60, 0.54)), ("brick", (0.86, 0.84, 0.80))),
            lip=0.012,
        )
        lost += 1
    for v, k in ((88.9, 0), (142.0, 1)):
        got = on(v)
        if got:
            f, u = got
            o = lay(f)
            q = o.at(u, 0, 0.10)
            S.parts.place(f"power_box{k}", cabinet(k), v3(q[0], S.top(q[[0, 2]]) - 0.01, q[2]), o.yaw, 1, "#ffffff", rng.random())
    for v in np.arange(z["from"], z["to"], 0.42):
        if rng.random() < 0.45 + 0.35 * np.sin(v * 0.37) * np.sin(v * 0.11 + 1):
            continue
        got = on(v + rng.uniform(-0.2, 0.2))
        if got:
            f, u = got
            o = lay(f)
            q = o.at(u, 0, 0.085 + rng.uniform(0, 0.05))
            t, dry = int(rng.integers(2)), rng.random() < 0.45
            S.parts.place(
                f"{'straw' if dry else 'grass'}{t}",
                scalo.tufts(dry, t),
                v3(q[0], S.top(q[[0, 2]]) - 0.02, q[2]),
                rng.uniform(0, 6),
                float(np.clip(rng.lognormal(-0.75, 0.4), 0.22, 1.0)),
                "#ffffff",
                rng.random(),
            )
    print(f"  the foot of the mural: {lost} losses of plaster, the words untouched")
