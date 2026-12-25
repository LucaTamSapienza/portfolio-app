"""Running gear shared by the two bodies: fork, controls, engine, exhaust, shocks, stands."""
import math
import numpy as np
from kernel import *
import wheels

A = np.array
RAKE = math.radians(26.5)
UP = A([0, math.cos(RAKE), -math.sin(RAKE)])            # along the fork, upwards
AF, AR = A([0, .283, .667]), A([0, .300, -.667])


def rolling(res, rim_mat="rim", style="y"):
    q = Q[0]; Q[0] = max(q, .14) if LEVEL[0] == 2 else q                            # a wheel with corners is the first thing one sees
    try: return _rolling(res, rim_mat, style)
    finally: Q[0] = q


def _rolling(res, rim_mat, style):
    res["wheel_front"] += xf(wheels.tyre(.283, .100, .214, 26) + wheels.rim(.214, .100, rim_mat, style=style, spread=15.5 if style == "y" else 12) + wheels.disc(.113, .046), None, AF)
    res["wheel_front"] += xf(both(lathe([(.044, .026), (.044, .045), (.030, .047)], "metal_dark", n=20)), None, AF)
    for i in range(5):
        a = math.radians(i * 72 + 18); res["wheel_front"] += bolt(AF + A([.048, .053 * math.cos(a), .053 * math.sin(a)]), (1, 0, 0), "metal_brushed", r=.0048, kind="allen")
    res["wheel_front"] += lathe([(.066, .043), (.066, .045), (.040, .045)], "metal_dark", c=AF, n=30)
    res["wheel_rear"] += xf(wheels.tyre(.300, .112, .216, 24, rear=True) + wheels.rim(.216, .112, rim_mat, rear=True, style=style, spread=15.5 if style == "y" else 12) + wheels.disc(.108, .050, slots=9), None, AR)


def both(c):
    return mirrored(c)


def fork(res, mat="metal_dark"):
    f = lambda x, s: AF + UP * s + A([x, 0, 0])
    k = "st_black"
    for x in (-.079, .079):
        R = aim(UP)
        res[k] += xf(lathe([(0, -.034), (.013, -.034), (.0165, -.028, .004), (.0165, .020, .01), (.0215, .045, .01), (.0215, .205), (.0245, .208, .002), (.0245, .236, .003), (.0175, .240), (.0150, .242)], mat, axis="z", n=22), R, f(x, 0))
        res[k] += xf(lathe([(.0150, .236), (.0150, .46)], "chrome", axis="z", n=18), R, f(x, 0))
        res[k] += xf(lathe([(.027, .40), (.030, .405, .004), (.030, .50, .004), (.026, .505)], "plastic_black", axis="z", n=18), R, f(x, 0))
        s = np.sign(x)
        res[k] += lathe([(.020, 0), (.020, .012, .002), (.012, .013), (.012, .020, .002), (0, .020)], "metal_brushed", axis=(s, 0, 0), c=f(x + s * .004, 0), n=14)
        # side reflector on its bracket
        p = f(x + s * .0235, .150) + A([0, .010, .012]); R2 = aim((s, 0, 0), up=UP)
        ol = lambda g: poly_r([(-.0115 - g, -.036 - g, .006), (.0115 + g, -.036 - g, .006), (.0115 + g, .036 + g, .006), (-.0115 - g, .036 + g, .006)])
        res[k] += xf(extrude(ol(.002), -.010, .002, "plastic_black", r=.001, axis="z"), R2, p) + xf(extrude(ol(0), .002, .0052, "reflector_orange", r=.0014, axis="z"), R2, p)
    res[k] += tube([f(-.095, 0), f(.095, 0)], .0085, "metal_brushed", smooth=False, n=12)
    res[k] += lathe([(.018, .056), (.018, .064), (.012, .064)], "metal_dark", c=AF, n=16) + lathe([(.024, -.062), (.024, -.040), (.03, -.034)], "metal_dark", c=AF, n=18)
    # caliper behind the left leg, hose climbing to the handlebar
    R = rot("x", -108); c = AF + R @ A([.046, .086, 0]); res[k] += xf(wheels.caliper(mat), R, c)
    res[k] += extrude(poly_r([(.012, -.020, .006), (.012, .034, .006), (-.050, .030, .008), (-.070, .008, .008), (-.050, -.020, .008)]), .060, .067, mat, r=.0015, t=AF + A([0, .02, -.022]))
    res[k] += tube([c + A([.012, .010, -.030]), c + A([.022, .06, -.055]), f(.104, .16) + A([0, 0, -.03]), f(.106, .30) + A([0, 0, -.02]), f(.092, .42), f(.070, .56)], .0042, "rubber", n=7)
    res[k] += tube([AF + A([-.055, 0, 0]), f(-.098, .05) + A([0, 0, -.03]), f(-.106, .20) + A([0, 0, -.028]), f(-.095, .40), f(-.06, .56)], .0036, "rubber", n=7)
    for s in (.10, .22):
        res[k] += tube([f(.095, s) + A([0, 0, -.026]), f(.115, s) + A([0, 0, -.026])], .0065, "metal_dark", smooth=False, n=8)
    # stem and lower clamp, visible through the arch
    res[k] += xf(lathe([(.022, .30), (.022, .74)], mat, axis="z", n=16), aim(UP), AF - A([0, 0, .05]))
    res[k] += xf(box((.205, .050, .040), mat, r=.012), aim(UP), f(0, .425) - A([0, 0, .018]))


def controls(res, box_y=1.06):
    """Grips, levers, mirrors, switches. The hands of the rider are authored for these places."""
    k = "st_black"
    for s in (1, -1):
        gy, gz = 1.06, .200
        prof = [(.0145, .238), (.0225, .240, .002), (.0225, .2445, .002), (.0170, .247, .003)]
        x = .2500
        n = 10 if LEVEL[0] == 0 else 0
        for i in range(n):                                     # rings of the rubber
            prof += [(.0166, x), (.0179, x + .0014), (.0179, x + .0054), (.0166, x + .0068)]; x += .0079
        prof += [(.0172, .332), (.0205, .334, .002), (.0205, .338, .002), (.0165, .340)]
        res[k] += [c if s > 0 else c.mirror() for c in lathe(prof, "rubber", c=(0, gy, gz), n=14 if LEVEL[0] == 0 else 8, a=30)]
        end = lathe([(.0160, .340), (.0160, .346, .002), (.0125, .372, .002), (.007, .372), (.007, .369), (0, .369)], "plastic_gloss", c=(0, gy, gz), n=18)
        res[k] += [c if s > 0 else c.mirror() for c in end]
        # lever: perch, pivot, two-finger blade with a ball end
        path = curve([(.222, 1.052, .262), (.250, 1.050, .272), (.290, 1.046, .270), (.330, 1.041, .262), (.362, 1.036, .262)], 40)
        lv = tube(path, lambda t: .0085 - .0035 * t, "metal_brushed", n=10, ry=.62) + tube([path[-1] - [.002, 0, 0], path[-1] + [.010, -.001, 0]], .0075, "metal_brushed", n=10)
        lv += lathe([(.011, -.010), (.013, -.009, .002), (.013, .009, .002), (.011, .010), (0, .010)], "metal_dark", axis="y", c=(.226, 1.052, .258), n=14) + box((.034, .026, .034), "metal_dark", r=.007, t=(.232, 1.052, .238))
        res[k] += lv if s > 0 else [c.mirror() for c in lv]
        # mirror: rubber boot, bent stem, shell and glass
        base = A([.196, 1.094, .243]); m = tube([base, base + [0, .030, 0]], lambda t: .0125 - .005 * t, "rubber", n=12, smooth=False)
        m += lathe([(.0145, -.002), (.0145, .006, .002), (.011, .007)], "rubber", axis="y", c=base, n=14)
        ctr = A([.308, 1.246, .212])
        m += tube([base + [0, .02, 0], base + [.001, .062, 0], base + [.014, .088, -.003], base + [.066, .124, -.014], ctr + [-.040, -.026, .010]], (.0056, .0062, .0085)[LEVEL[0]], "metal_dark", n=9)
        m += mirror_head(ctr)
        res[k] += m if s > 0 else [c.mirror() for c in m]
    # switches: left high/low, turn, horn; right starter and blank
    for x, y, w, h, mt in ((.212, 1.093, .020, .020, "plastic_gloss"), (.210, 1.067, .030, .015, "plastic_gloss"), (.212, 1.047, .026, .010, "plastic_gloss"), (-.212, 1.084, .028, .018, "rubber"), (-.212, 1.052, .024, .010, "plastic_gloss")):
        res[k] += box((w, h, .012), mt, r=.0022, t=(x, y, .212), R=rot("x", 10))
    res[k] += box((.007, .009, .014), "plastic_grey", r=.002, t=(.210, 1.067, .204), R=rot("x", 10))
    res[k] += tube([(-.20, 1.035, .235), (-.17, 1.018, .255), (-.11, 1.008, .27), (-.05, .985, .285)], .0040, "rubber", n=7) + tube([(.20, 1.035, .235), (.16, 1.014, .258), (.10, 1.004, .27), (.05, .98, .285)], .0046, "rubber", n=7)


def mirror_head(c):
    """Teardrop shell, glass set back in its frame, turned slightly to the rider."""
    R = rot("y", 172) @ rot("x", 4)                            # local Z looks back
    ol = path2([(.074, .022), (.068, .038), (.050, .046), (.010, .047), (-.034, .044)], [(-.034, .044), (-.058, .012), (-.068, -.018)], [(-.068, -.018), (-.062, -.040), (-.040, -.050), (-.010, -.048), (.030, -.030), (.062, -.002), (.074, .022)], r=.012)
    ol = resample(ol, n=44, closed=True)
    ol = ol * [-1, 1]
    st = []
    for t, k in ((0, 1.0), (.004, 1.012), (-.010, .99), (-.024, .84), (-.034, .52), (-.038, .06)):
        st.append(t)
    rows = [np.column_stack([ol * k, np.full(len(ol), z)]) for z, k in ((.003, .955), (.005, .985), (.003, 1.0), (-.008, 1.0), (-.020, .90), (-.030, .68), (-.035, .42), (-.037, .20), (-.0375, .01))]
    X = np.stack(rows, 1); X = np.concatenate([X, X[:1]]); du = np.gradient(X, axis=0); du[0] = du[-1] = (X[1] - X[-2]) / 2; dv = np.gradient(X, axis=1); N = np.cross(du, dv)
    ref = X * [1, 1, 0] + [0, 0, 0]; ref[..., 2] = X[..., 2] - np.linspace(.03, -.03, X.shape[1]) * -1
    N = np.where((N * (X - [0, 0, -.012])).sum(-1, keepdims=True) < 0, -N, N)
    N[:, -1] = (0, 0, -1)
    out = [quads(X, N, "plastic_black")]
    g = np.column_stack([ol * .955, np.full(len(ol), .0015)]); g = np.vstack([[0, 0, .0015], g]); m = len(ol)
    P = g.copy(); nn = unit(np.column_stack([P[:, :2] * .8, np.ones(m + 1)]))      # slightly convex glass
    out.append(Chunk(P, nn, [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)], P[:, :2], "mirror"))
    return xf(out, R, c)


# ------------------------------------------------------------------ engine and swing arm
CASE = [(-.180, .262), (-.182, .322), (-.235, .366), (-.330, .388), (-.440, .384), (-.545, .352), (-.622, .312), (-.642, .262), (-.612, .212), (-.555, .192), (-.450, .204), (-.300, .230)]


def engine(res, case_mat="metal_dark", cover_mat="metal_dark", kick=False):
    k = "swing"
    cs = resample(curve(CASE + CASE[:1], 160)[:-1], n=90, closed=True)
    # transmission: a body, a stepped lid, screws round the edge
    res[k] += extrude(cs, .060, .118, case_mat, r=.003)
    c = cs.mean(0); lid = c + (cs - c) * [.955, .90]
    res[k] += extrude(lid, .118, .146, case_mat, r=.012)
    for i in range(0, 90, 9):
        p = c + (cs[i] - c) * [.978, .945]; res[k] += lathe([(.0075, .116), (.0075, .126, .002), (0, .126)], case_mat, c=(0, p[1], p[0]), n=10) + bolt((.126, p[1], p[0]), (1, 0, 0), "metal_brushed", r=.0040, washer=False)
    q = A([-.582, .266])
    res[k] += lathe([(.062, .140), (.062, .152, .004), (.054, .156, .004), (.054, .168, .005), (.036, .172, .003), (.034, .169, .002), (0, .169)], cover_mat, c=(0, q[1], q[0]), n=40)
    # cooling snorkel
    res[k] += lathe([(0, -.325), (.018, -.325, .006), (.027, -.316, .010), (.027, -.190, .002), (.031, -.188, .002), (.031, -.176, .002), (.024, -.172)], "plastic_black", axis="z", c=(.150, .306, 0), n=22)
    res[k] += tube([(.150, .306, -.18), (.146, .318, -.150), (.128, .345, -.118)], .024, "rubber", n=14)
    # reduction gear housing in bare aluminium, ribs and mixed screws
    gh = path2([(-.520, .372), (-.600, .392), (-.690, .372), (-.742, .318), (-.735, .258), (-.680, .222), (-.590, .222), (-.530, .250), (-.520, .372)][:-1] + [(-.520, .372)], r=0)
    res[k] += extrude(gh, .058, .100, "metal_cast", r=.007) + extrude(gh.mean(0) + (gh - gh.mean(0)) * 1.05, .052, .064, "metal_cast", r=.002, r0=.002)
    res[k] += lathe([(.036, .10), (.034, .112, .004), (.020, .114, .002), (.019, .106), (0, .106)], "metal_cast", c=(0, .300, -.667), n=24)
    for i, (z, y) in enumerate(((-.560, .378), (-.625, .384), (-.688, .362), (-.728, .312), (-.722, .262), (-.678, .234), (-.612, .230))):
        res[k] += lathe([(.0115, .05), (.0105, .104, .003), (0, .104)], "metal_cast", c=(0, y, z), n=12) + bolt((.104, y, z), (1, 0, 0), "metal_brushed", r=.0062)
    for z0, y0, z1, y1 in ((-.667, .336, -.655, .388), (-.700, .315, -.738, .330), (-.640, .335, -.600, .385)):
        d = A([z1 - z0, y1 - y0]); L = np.linalg.norm(d); res[k] += box((.012, L, .006), "metal_cast", r=.002, R=rot("x", math.degrees(math.atan2(d[0], d[1]))), t=(.102, (y0 + y1) / 2, (z0 + z1) / 2))
    # crankcase, sump, cylinder lying forward, right hand arm to the axle
    res[k] += extrude(poly_r([(-.200, .225, .02), (-.200, .335, .02), (-.290, .372, .02), (-.470, .365, .03), (-.500, .290, .03), (-.470, .205, .02), (-.300, .190, .02)]), -.088, .062, "metal_cast", r=.008, r0=.008)
    res[k] += extrude(poly_r([(-.120, .225, .012), (-.120, .325, .012), (-.215, .335, .012), (-.215, .215, .012)]), -.070, .058, "metal_dark", r=.006, r0=.006)
    res[k] += extrude(path2([(-.42, .335), (-.50, .350), (-.60, .345), (-.685, .335)], ([(-.685, .335), (-.705, .300), (-.690, .270)], .01), ([(-.690, .270), (-.60, .255), (-.50, .240), (-.42, .235)], .01), r=.012), -.092, -.072, "metal_cast", r=.004, r0=.004)
    res[k] += lathe([(.022, -.090), (.022, -.104, .003), (.013, -.105), (.013, -.116, .002), (0, -.116)][::-1], "metal_brushed", c=(0, .300, -.667), n=18)
    # flywheel cover with its spiral grille
    f = A([-.372, .292]); fan = lathe([(.084, .086), (.084, .118, .008), (.070, .132, .006), (.064, .132), (.064, .122), (0, .122)], "plastic_black", c=(0, f[1], f[0]), n=36)
    if LEVEL[0] == 0:
        for i in range(12):
            a = math.radians(i * 30); g = [A([.131, f[1] + r * math.cos(a + r * 9), f[0] + r * math.sin(a + r * 9)]) for r in (.016, .032, .048, .066)]; fan += tube(g, .0030, "plastic_black", n=5, caps=False, ds=.02)
        for r in (.016, .042):
            fan += lathe([(r - .003, .128), (r - .003, .1335), (r + .003, .1335), (r + .003, .128)], "plastic_black", c=(0, f[1], f[0]), n=24)
    res[k] += [c_.mirror() for c_ in fan]
    if kick:
        res[k] += lathe([(.016, .146), (.016, .166, .003), (0, .166)], "metal_dark", c=(0, .300, -.375), n=16) + tube([(.160, .300, -.375), (.170, .306, -.42), (.168, .328, -.475), (.166, .346, -.505)], .0075, "metal_dark", n=9) + tube([(.166, .346, -.505), (.215, .350, -.507)], .0095, "rubber", n=10, smooth=False)


def rear_brake(res, mat="metal_dark"):
    k = "swing"; R = rot("x", -28); c = AR + R @ A([.050, .084, 0])
    res[k] += xf(wheels.caliper(mat, w=.066, h=.042, d=.044), R, c)
    res[k] += tube([c + [.016, .022, .01], c + [.030, .045, .05], (.088, .398, -.60), (.080, .392, -.52), (.086, .36, -.40)], .0044, "metal_brushed", n=7)


def airbox(res, cover_mat="plastic_black"):
    k = "swing"
    ol = path2([(-.275, .430), (-.290, .474), (-.345, .520), (-.430, .552), (-.500, .558), (-.548, .535), (-.585, .480), (-.597, .425), (-.580, .392), (-.540, .384), (-.430, .394), (-.330, .408), (-.275, .430)], r=0)
    res[k] += extrude(ol, .080, .118, "plastic_black", r=.002) + extrude(ol.mean(0) + (ol - ol.mean(0)) * 1.025, .112, .121, "plastic_black", r=.002, r0=.002)
    # lid: domed, with three pressed ribs
    c = A([-.445, .468]); st = []
    m = resample(ol, n=40, closed=True)
    for x, s in ((.120, .985), (.146, .975), (.158, .935), (.165, .85), (.1685, .60), (.1695, .30), (.170, .02)):
        st.append([(x, c[1] + (p[1] - c[1]) * s, c[0] + (p[0] - c[0]) * s) for p in m])
    S = loft(st, out=lambda p: p - A([.09, c[1], c[0]]), closed=True)

    def h(P, u, v):
        d = 0
        for i, (a0, a1) in enumerate((((-.445, .500), (-.560, .470)), ((-.430, .468), (-.572, .444)), ((-.415, .436), (-.578, .418)))):
            q = np.stack([P[..., 2].ravel(), P[..., 1].ravel()], 1); r = dist_loop(q, A([a0, a1]), closed=False).reshape(P.shape[:-1]); d = d - .0045 * np.exp(-(r / .0052) ** 4)
        return d * (P[..., 0] > .13)
    if LEVEL[0] == 0:
        S = S.displaced(h)
    res[k] += [grid(S, cover_mat, a=10, hmax=.012 if LEVEL[0] == 0 else .06, nmax=46)]
    for z, y in ((-.300, .488), (-.425, .562), (-.520, .562), (-.604, .440), (-.560, .380), (-.420, .384)):
        res[k] += lathe([(.0085, .108), (.0085, .124, .002), (0, .124)], "plastic_black", c=(0, y, z), n=12) + bolt((.124, y, z), (1, 0, 0), "metal_brushed", r=.0040, washer=False)
    res[k] += tube([(.10, .45, -.29), (.07, .455, -.24), (.02, .43, -.21), (0, .39, -.22)], .026, "rubber", n=14)


def exhaust(res, shield_mat="plastic_black", bright=None):
    k = "swing"
    a, b = A([-.150, .262, -.330]), A([-.186, .478, -.812]); d = unit(b - a); R = aim(d); L = np.linalg.norm(b - a)
    st = []
    for t, rx, ry in ((-.02, .018, .018), (.03, .022, .025), (.12, .031, .037), (.28, .041, .050), (.50, .049, .060), (.75, .054, .066), (.93, .055, .067), (.985, .051, .063)):
        c = a + d * L * t; th = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        st.append([tuple(c + R @ A([rx * math.cos(q), ry * math.sin(q), 0])) for q in th])
    S = loft(st, out=lambda p: p - A([-.17, p[1] - .0, p[2]]) + A([0, 0, 0]), closed=True)
    ctr = S(np.linspace(0, 1, 20, endpoint=False), np.full(20, .5)).mean(0); p, n, *_ = S.frame(A([.3]), A([.5])); S.sign *= 1 if (p[0] - ctr) @ n[0] > 0 else -1
    res[k] += [grid(S, "metal_heat", a=11, hmax=.08)]
    # end cap: rolled rim, sunk disc, outlet pointing down and out
    e = a + d * L * .985
    cap = lathe([(.0510, -.004), (.0510, .003, .002), (.046, .004, .002), (.044, -.004, .003), (.016, -.008), (0, -.008)], "metal_heat", axis="z", n=30)
    res[k] += xf(cap, R @ np.diag([1, 1.235, 1]), e)
    o = e + R @ A([.006, -.012, -.01]); res[k] += tube([o, o + d * .030, o + d * .046 + A([-.004, -.006, 0])], .0125, "metal_heat", n=14, caps=False) + tube([o + d * .046 + A([-.004, -.006, 0]), o + d * .012], .0105, "black_hole", n=12, smooth=False)
    # heat shield, only on the side that can touch a leg
    # it is pressed sheet: a flat outer face with a ridge above it
    ax = lambda P: ((P - a) @ d) / L
    off = S.displaced(lambda P, u, v: .008 + .006 * np.exp(-(((P - a) @ R[:, 1] - .030) / .012) ** 2) * np.clip((ax(P) - .1) / .2, 0, 1))
    sec = np.linspace(0, 1, 200, endpoint=False); pos, nn, *_ = S.frame(sec, np.full(200, .5)); w = nn @ unit(A([-1, .62, 0])); u0 = sec[int(np.argmax(w))]
    shift = Surf(lambda u, v: off.f((u - .5 + u0) % 1.0, v), out=A([-1, .5, 0]), wrap=False)
    lp = path2(([(.24, .12), (.34, .10), (.50, .09), (.66, .11), (.74, .17)], .02), ([(.74, .17), (.775, .45), (.765, .74), (.70, .90)], .03), ([(.70, .90), (.52, .985), (.36, .965)], .03), ([(.36, .965), (.25, .80), (.225, .45), (.24, .12)], .03), r=.02)
    holes = []
    if bright:
        holes = [path2(([(.56, .24), (.61, .22), (.65, .26)], .01), ([(.65, .26), (.68, .55), (.66, .80)], .01), ([(.66, .80), (.60, .86), (.55, .80)], .01), ([(.55, .80), (.535, .5), (.56, .24)], .01), r=.01)]
    res[k] += panel(shift, lp, shield_mat, holes=holes, gap=0, r=.002, depth=.008, a=6, hmax=.05)
    if bright:
        up = Surf(lambda u, v: S.displaced(lambda P, a_, b_: np.full(P.shape[:-1], .011)).f((u - .5 + u0) % 1.0, v), out=A([-1, .5, 0])); res[k] += panel(up, holes[0], bright, gap=.001, r=.002, depth=.006, a=6)
    for u, v in ((.50, .24), (.42, .52), (.50, .80)):
        P, N, *_ = shift.frame(A([u]), A([v])); res[k] += bolt(P[0], N[0], "metal_brushed", r=.0055, kind="allen")
    res[k] += tube([(-.03, .215, -.150), (-.055, .178, -.170), (-.100, .172, -.225), (-.140, .205, -.290), tuple(a + d * .01)], .0150, "metal_heat", n=12)
    m = a + d * L * .40; res[k] += extrude(poly_r([(m[2] + .05, m[1] + .000, .008), (m[2] + .03, m[1] + .075, .010), (m[2] - .055, m[1] + .030, .010), (m[2] - .04, m[1] - .02, .008)]), -.120, -.110, "metal_cast", r=.002)


def shocks(res):
    for s, g in ((1, "shock_l"), (-1, "shock_r")):
        top, bot = A([s * .116, .640, -.530]), A([s * .116, .384, -.648]); d = unit(bot - top); L = np.linalg.norm(bot - top); R = aim(d); q = []
        q += lathe([(.0065, 0), (.0065, L - .10)], "metal_dark", axis="z", n=12)      # polished it was a row of white dots between the coils, like diodes
        q += lathe([(.012, L - .135), (.0205, L - .130, .003), (.0205, L - .040, .004), (.0125, L - .025, .004), (.0125, L)], "metal_dark", axis="z", n=18)
        q += lathe([(.028, .022), (.030, .024, .002), (.030, .030, .002), (.018, .034)], "metal_dark", axis="z", n=20) + lathe([(.012, 0), (.018, .010, .003), (.018, .024)], "metal_dark", axis="z", n=14)
        q += lathe([(.021, L - .098), (.030, L - .094, .002), (.030, L - .086, .002), (.021, L - .082)], "metal_dark", axis="z", n=20)
        n = 9.5; z0, z1 = .034, L - .098; t = np.linspace(0, n * 2 * math.pi, {0: 110, 1: 50, 2: 20}[LEVEL[0]])
        if LEVEL[0] < 2:
            z = z0 + (z1 - z0) * (t / t[-1]); P = np.stack([.0255 * np.cos(t), .0255 * np.sin(t), z], 1); T, X, Y = frames(P, up=(0, 0, 1)); m = 5 if LEVEL[0] == 0 else 4; th = np.linspace(0, 2 * math.pi, m + 1)
            N = np.cos(th)[None, :, None] * X[:, None] + np.sin(th)[None, :, None] * Y[:, None]; q += [quads(P[:, None] + N * .0044, N, "metal_dark")]
        else:
            q += lathe([(.028, z0), (.028, z1)], "metal_dark", axis="z", n=7)
        for z in (0, L):
            q += xf(lathe([(.015, -.013), (.015, .013)], "metal_dark", axis="x", n=14) + lathe([(.0075, -.018), (.0075, .018), (0, .018)], "metal_brushed", axis="x", n=8), None, (0, 0, z))
        res[g] += xf(q, R, top)
        res[g] += bolt(bot + [s * .018, 0, 0], (s, 0, 0), "metal_brushed", r=.0075)


def hugger(res):
    st = []
    for z, y, w, yl in ((-.500, .520, .058, .470), (-.550, .556, .064, .500), (-.620, .578, .067, .528), (-.700, .580, .067, .538), (-.780, .560, .064, .528), (-.845, .528, .050, .510), (-.872, .512, .020, .505)):
        st.append([(0, y, z), (w * .6, y - .003, z), (w, y - .020, z, .012), (w + .002, yl, z)])
    S = loft(st, out=(0, 1, 0), sym=(True, False)); res["swing"] += both([grid(S, "plastic_black", a=9, hmax=.06), grid(S.displaced(lambda P, u, v: np.full(P.shape[:-1], -.003)), "plastic_black", a=14, hmax=.1, flip=True)])
    res["swing"] += extrude(poly_r([(-.50, .50, .01), (-.50, .54, .01), (-.60, .56, .01), (-.62, .53, .01)]), .060, .072, "plastic_black", r=.003)


def stands(res):
    """Both stands folded. The side one goes down with rotation.x = -1.99 and the scooter leaning 7 degrees
    on it (root rotation.z = -.122); the centre one with rotation.x = -1.92 and the rear wheel off the ground."""
    p = A([.115, .205, -.02]); g = "stand_side"
    res[g] += tube([p, p + [.012, -.004, -.05], p + [.016, -.006, -.158]], .0095, "metal_dark", n=10) + tube([p + [.016, -.006, -.153], p + [.034, -.002, -.172], p + [.040, .002, -.178]], .008, "metal_dark", n=8)
    res[g] += box((.034, .006, .040), "metal_dark", r=.0028, t=p + [.036, 0, -.180], R=rot("z", 25)) + lathe([(.017, -.010), (.017, .012, .003), (0, .012)], "metal_dark", c=p, n=14) + bolt(p + [.012, 0, 0], (1, 0, 0), "metal_brushed", r=.007)
    if LEVEL[0] == 0:
        t = np.linspace(0, 16 * 2 * math.pi, 110); a, b = p + A([.006, .014, .012]), p + A([.014, .004, -.095]); d = b - a; P = a + d * (t / t[-1])[:, None] + (np.cos(t)[:, None] * unit(np.cross(d, (1, 0, 0))) + np.sin(t)[:, None] * A([1, 0, 0])) * .0050
        T, X, Y = frames(P); th = np.linspace(0, 2 * math.pi, 5); N = np.cos(th)[None, :, None] * X[:, None] + np.sin(th)[None, :, None] * Y[:, None]; res[g] += [quads(P[:, None] + N * .0011, N, "metal_brushed")]
    c = A([0, .185, -.245]); g = "stand_center"
    for s in (-1, 1):
        res[g] += tube([c + [s * .060, 0, 0], c + [s * .068, -.004, -.10], c + [s * .098, -.010, -.205], c + [s * .112, -.006, -.222]], .0110, "metal_dark", n=10)
        res[g] += box((.030, .012, .046), "metal_dark", r=.004, t=c + [s * .112, -.006, -.228])
    res[g] += tube([c + [-.066, 0, 0], c + [.066, 0, 0]], .0125, "metal_dark", smooth=False, n=12) + tube([c + [-.070, -.005, -.115], c + [.070, -.005, -.115]], .0085, "metal_dark", smooth=False, n=8)
    res[g] += tube([c + [.070, -.004, -.10], c + [.120, .006, -.115], c + [.165, .022, -.105]], .0075, "metal_dark", n=8) + box((.034, .005, .026), "rubber", r=.002, t=c + [.168, .026, -.105], R=rot("z", 14))
    res["swing"] += extrude(poly_r([(-.215, .215, .008), (-.215, .170, .008), (-.275, .160, .010), (-.300, .215, .008)]), -.082, -.070, "metal_cast", r=.002) + extrude(poly_r([(-.215, .215, .008), (-.215, .170, .008), (-.275, .160, .010), (-.300, .215, .008)]), .058, .070, "metal_cast", r=.002)


def frame(res):
    """What shows through the holes: tubes, hoses, looms. It makes the gap above the engine busy, as it is on a real one."""
    k = "black"
    res[k] += both(tube([(.085, .40, -.05), (.090, .47, -.14), (.096, .555, -.30), (.098, .640, -.50), (.080, .700, -.70)], .0125, "metal_dark", n=10))
    for z, x in ((-.33, .096), (-.52, .098)):
        res[k] += tube([(-x, .565 + (-.33 - z) * .45, z), (x, .565 + (-.33 - z) * .45, z)], .011, "metal_dark", smooth=False, n=10)
    res[k] += both(box((.026, .040, .030), "metal_dark", r=.006, t=(.106, .642, -.530)))
    # helmet box and tank: a dark volume under the seat
    st = [[(0, .60 + (-.1 - z) * .30, z), (.070, .60 + (-.1 - z) * .30, z), (.108, .63 + (-.1 - z) * .30, z), (.112, .70 + (-.1 - z) * .24, z)] for z in (-.02, -.16, -.32, -.48, -.62, -.72)]
    B_ = loft(st, out=(0, -1, 0), sym=(True, False)); res[k] += both([grid(B_, "plastic_black", a=14, hmax=.1)])
    for path, r, m in (([(.05, .44, -.18), (.075, .50, -.22), (.082, .55, -.30), (.070, .60, -.36)], .0065, "rubber"), ([(-.06, .37, -.24), (-.085, .44, -.22), (-.092, .52, -.27), (-.080, .58, -.34)], .0055, "rubber"),
                       ([(-.075, .33, -.23), (-.108, .40, -.21), (-.100, .50, -.24)], .0040, "rubber"), ([(.088, .39, -.20), (.100, .43, -.18), (.095, .52, -.25), (.085, .57, -.33)], .0032, "wire"),
                       ([(-.03, .375, -.33), (-.05, .43, -.34), (-.045, .50, -.40), (-.03, .58, -.42)], .0060, "rubber"), ([(.02, .38, -.36), (.03, .44, -.42), (.02, .52, -.44), (0, .60, -.45)], .0045, "rubber")):
        res["swing" if m == "x" else k] += tube(path, r, m, n=7)
    res[k] += box((.060, .055, .070), "metal_dark", r=.010, t=(-.02, .420, -.300)) + lathe([(.024, 0), (.024, .050, .004), (0, .050)], "metal_dark", axis="y", c=(-.02, .44, -.30), n=18)


def build(res, rim_mat="rim", rim_style="y", case="metal_dark", kick=False, bright=None, fork_mat="metal_dark"):
    rolling(res, rim_mat, rim_style); fork(res, fork_mat); controls(res); engine(res, case, case, kick); rear_brake(res); airbox(res); exhaust(res, bright=bright); shocks(res); hugger(res); stands(res); frame(res)
