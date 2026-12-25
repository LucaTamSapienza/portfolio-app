"""What makes the university square a place where people are: bicycles at a rack, bays for three cars."""
import numpy as np
from .mesh import UP, v3, unit
from .parts import col

def bike(kind):
    """A city bicycle that has slept outside for three winters. Its front looks at +z, its wheels touch the ground."""
    def b(p):
        R, zf, zr, y = .335, .53, -.53, .345; iron = dict(rough=.35, metal=.9, own=0); rub = dict(tint=col("#17171a"), rough=.85, own=0); ring = lambda z, r, n=20: [v3(0, y + r * np.sin(a), z + r * np.cos(a)) for a in np.linspace(0, 2 * np.pi, n + 1)]
        for z in (zf, zr):
            p.tube(ring(z, R - .012), .019, 6, **rub); p.tube(ring(z, R - .036), .010, 4, tint=col("#a8a8a4"), **iron); p.tube([v3(-.045, y, z), v3(.045, y, z)], .02, 6, tint=col("#77777a"), **iron)
            for k in range(14): a = 2 * np.pi * k / 14; p.tube([v3(.02 * (-1) ** k, y, z), v3(0, y + (R - .04) * np.sin(a), z + (R - .04) * np.cos(a))], .0022, 3, tint=col("#9a9a98"), **iron)
        bb, seat, head, low = v3(0, .29, -.10), v3(0, .80, -.24), v3(0, .86, .36), v3(0, .70, .40); T = dict(rough=.4, own=1, grime=.5)
        for a, c, r in ((bb, seat, .016), (bb, low, .019), (head, low, .02)): p.tube([a, c], r, 8, **T)
        p.tube([seat - UP * .06, head - UP * .03] if kind == 0 else [bb + v3(0, .22, -.04), low + UP * .04], .016, 8, **T)
        for sx in (-1, 1): p.tube([seat - UP * .05, v3(sx * .055, y, zr)], .009, 6, **T); p.tube([bb, v3(sx * .055, y, zr)], .010, 6, **T); p.tube([low, low + v3(sx * .05, -.05, .02), v3(sx * .05, y, zf)], .011, 6, **T)
        p.tube([seat, seat + v3(0, .12, -.03)], .012, 6, tint=col("#b9b9b6"), **iron); p.box(seat + v3(0, .15, -.05), (.15, .05, .27), tint=col("#1c1a19"), rough=.55, own=0, bevel=.02)
        p.tube([head, head + v3(0, .13, -.02)], .012, 6, tint=col("#b9b9b6"), **iron); g = head + v3(0, .14, -.02); p.tube([g + v3(-.27, .03, -.16), g + v3(-.2, .04, -.03), g, g + v3(.2, .04, -.03), g + v3(.27, .03, -.16)], .011, 6, tint=col("#b9b9b6"), **iron)
        for sx in (-1, 1): p.tube([g + v3(sx * .27, .03, -.16), g + v3(sx * .285, .025, -.27)], .017, 6, **rub); p.tube([bb + v3(sx * .05, 0, 0), bb + v3(sx * .07, -.12 * sx, .12 * sx)], .009, 5, tint=col("#8d8d8a"), **iron); p.box(bb + v3(sx * .12, -.12 * sx, .12 * sx), (.09, .02, .07), tint=col("#1c1a19"), rough=.8, own=0)
        p.tube([bb + v3(.035, .09 * np.sin(a), .09 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 13)], .006, 4, tint=col("#6d6a66"), **iron)
        for z, a0, a1 in ((zf, .5, 2.7), (zr, .3, 3.3)): p.tube([v3(0, y + (R + .025) * np.sin(a), z + (R + .025) * np.cos(a)) for a in np.linspace(a0, a1, 9)], .014, 5, **T)
        if kind == 1:      # a basket, with somebody's flyer still in it
            c = g + v3(0, -.10, .20)
            for q in range(4): h = -.11 + q * .075; k = .9 + .06 * q; p.tube([c + v3(x * .17 * k, h, z * .12 * k) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], .005, 4, tint=col("#8b7350"), rough=.8, own=0)
            for x, z in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)): p.tube([c + v3(x * .153, -.11, z * .108), c + v3(x * .184, .115, z * .13)], .005, 4, tint=col("#8b7350"), rough=.8, own=0)
            p.box(c - UP * .06, (.2, .005, .15), tint=col("#d9d2bd"), rough=.9, own=0)
        # the chain that holds it there
        p.tube([v3(0, .62, zf - .10) + v3(.09 * np.cos(a), .14 * np.sin(a) - .05, .05 * np.sin(2 * a)) for a in np.linspace(0, 2 * np.pi, 11)], .011, 5, tint=col(("#2c3f6b", "#6b2c2c", "#23231f")[kind]), rough=.5, own=0)
    return b
def rack(p):
    for x in (-1.05, -.35, .35, 1.05): p.tube([v3(x, 0, -.22), v3(x, .66, -.22), v3(x, .74, -.14), v3(x, .74, .14), v3(x, .66, .22), v3(x, 0, .22)], .022, 7, tint=col("#8f938f"), rough=.45, metal=.7, own=0, grime=.8)
    for z in (-.22, .22): p.box((0, .012, z), (2.4, .024, .06), tint=col("#7c7f7b"), rough=.5, metal=.6, own=0, grime=.9)

def bench(p):
    """Two blocks and a slab of travertine, the edge rounded by ninety years of trousers. Its front looks at +z."""
    for x in (-.72, .72): p.box((x, .165, 0), (.30, .33, .38), tint=(.50, .47, .40), own=0, rough=.85, grime=.9, faces="lrfb")
    p.box((0, .395, 0), (2.1, .13, .50), bevel=.024, tint=(.60, .57, .49), own=0, rough=.62, grime=.55, faces="udlrfb")
def transenna(p):
    """The barrier with the closed top, the one that carries notices."""
    from .arena import barrier
    barrier(p); p.box((0, .74, .024), (1.36, .50, .006), tint=(.70, .68, .62), own=0, rough=.7, grime=.35, faces="fblrud")
    for x in (-.60, .60):
        for y in (.95, .53): p.box((x, y, .012), (.022, .012, .05), tint=(.03, .03, .03), own=0, rough=.6, faces="lrudf")
def sheet(seed):
    """A page of notes that has been rained on: it holds the ground with its middle, and one corner has not given up."""
    def b(p):
        rng = np.random.default_rng(seed); n = 5; w, h = .21, .297; us = np.linspace(-.5, .5, n); c, e = rng.uniform(.4, .8), rng.integers(2) * 2 - 1; lift = lambda u, v: .004 + .035 * max(0, u * e + v - .45) ** 1.3 * 2 + .0035 * np.sin(u * 9 + seed) * np.sin(v * 7 + seed * 2) + .0035
        P = [v3(u * w, lift(u, v), v * h) for v in us for u in us]; F = [t for j in range(n - 1) for i in range(n - 1) for a in [j * n + i] for t in ((a, a + n, a + 1), (a + 1, a + n, a + n + 1))]
        p.b.add(p.n, "prop", P, UP, F, (.3, .3), (.56, .54, .48, .5), (.7, 0, 0, .25))
        for k in range(8):      # lines of writing: what makes it a page and not a tile
            z = -h / 2 + .035 + k * .029; l = w * rng.uniform(.45, .76); p.b.add(p.n, "prop", [v3(-w * .38 + a, lift((-w * .38 + a) / w, (z + d) / h) + .0012, z + d) for a in (0, l / 2, l) for d in (0, .007)], UP, [(0, 1, 2), (2, 1, 3), (2, 3, 4), (4, 3, 5)], (.3, .3), (.20, .20, .24, .5), (.9, 0, 0, 0))
    return b
def spill(p):
    """What did not fit in the bin: cups, a crushed page, the box of a pizza folded in two."""
    rng = np.random.default_rng(12); paper = dict(tint=(.58, .56, .50), own=0, rough=.85, grime=.5)
    p.box((.02, .93, .0), (.30, .035, .29), rot=(unit(v3(1, .5, .1)), unit(v3(-.5, 1, .12)), unit(v3(-.04, -.17, 1))), tint=(.40, .30, .19), own=0, rough=.9, grime=.6, faces="udlrfb")
    for x, y, z, r in ((-.09, .92, .08, .045), (.10, .91, .11, .04), (-.05, .94, -.09, .05), (.33, .035, .16, .04), (-.30, .03, .24, .036)): p.lathe([(.002, -r), (r * .8, -r * .55), (r, .1 * r), (r * .62, r * .7), (.002, r * .9)], 6, c=(x, y, z), **paper)
    for x, y, z, a in ((.0, .96, .1, .7), (.29, .036, -.08, 1.57), (-.36, .036, .02, 1.5)):
        d = v3(np.sin(a), np.cos(a), .2 * np.sin(a)); p.tube([v3(x, y, z), v3(x, y, z) + unit(d) * .095], .034, 8, tint=(.52, .50, .46), own=0, rough=.6)
        p.tube([v3(x, y, z) + unit(d) * .088, v3(x, y, z) + unit(d) * .1], .037, 8, tint=(.06, .05, .05), own=0, rough=.5)
#: Where the pages of whoever studied outside ended up: against whatever stopped them.
PAGES = ((-21.7, 84.6, .4), (-21.2, 85.3, 1.9), (-21.9, 87.4, 2.6), (-14.6, 83.7, .2), (-13.2, 85.3, 1.1), (-6.9, 90.6, .8), (-3.4, 90.9, 2.1), (-21.6, 101.6, 2.9), (21.6, 83.4, .5), (21.1, 85.9, 1.7), (-16.4, 80.2, 1.3), (-9.6, 86.9, 2.2))
def square(S):
    """Benches, barriers, pages. Each one stands clear of the way through, or nothing is built. `yard_`: a phone does without."""
    way = np.array(S.plan.d["route"]); rng = np.random.default_rng(9); at = lambda x, z: v3(x, float(S.plan.y(x, z)), z)
    for q in S.plan.d["props"]:
        if q["type"] not in ("bench_stone", "transenna") and not q.get("full"): continue
        near = np.hypot(way[:, 0] - q["x"], way[:, 1] - q["z"]).min(); assert near > 3, f"{q['type']} at {q['x']}, {q['z']} is {near:.1f} m from the way through"
        name, build = dict(bench_stone=("bench_stone", bench), transenna=("transenna", transenna)).get(q["type"], ("yard_spill", spill)); S.parts.place(name, build, at(q["x"], q["z"]), q["yaw"], 1.0, "#ffffff", rng.random())
    for k, (x, z, a) in enumerate(PAGES): S.parts.place(f"yard_page{k % 3}", sheet(k % 3 + 1), at(x, z), a, rng.uniform(.96, 1.04), "#ffffff", rng.random())

def furnish(S):
    square(S); rng = np.random.default_rng(4)
    for q in S.plan.d["props"]:
        if q["type"] != "bikes": continue
        yaw, c = q["yaw"], v3(q["x"], float(S.plan.y(q["x"], q["z"])), q["z"]); U = v3(np.cos(yaw), 0, -np.sin(yaw)); W = v3(np.sin(yaw), 0, np.cos(yaw)); S.parts.place("bike_rack", rack, c, yaw)
        for k, (x, color, turn) in enumerate(((-.44, "#7f2a24", .05), (.28, "#2f5a50", -.07), (.96, "#c9c4b6", .12))): S.parts.place(f"bike{k}", bike(k), c + U * x - W * (.48 + .05 * k), yaw + turn, rng.uniform(.98, 1.03), color, rng.random())

def bays(plan, road):
    """Three bays along the left kerb, painted once, a long time ago: (kind, from, to, right edge, left edge)."""
    if plan.name != "minerva" or road != "viale": return []
    return [("bar", 60, 75.7, 2.32, 2.43)] + [("bar", d, d + .11, 2.32, 4.36) for d in (60, 65.2, 70.4, 75.6)]
