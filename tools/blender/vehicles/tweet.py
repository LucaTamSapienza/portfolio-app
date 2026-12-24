"""Bodywork of the black 50: same frame, wheels and controls, another skin. Outlines read off a metric grid as well."""
import math
import numpy as np
from kernel import *
import mechanics
import symphony as Y
from symphony import both, faceted, lamp, A

# edge between the painted front and the black inner shield, side view (z, y), top to foot board
RIM = [(.322, .945), (.328, .915), (.345, .865), (.388, .788), (.420, .757), (.440, .715), (.402, .622), (.366, .556), (.330, .524), (.326, .490), (.342, .440), (.354, .372), (.352, .322), (.332, .290)]
ARCH = [(0, .682), (.045, .684), (.085, .676), (.112, .650), (.126, .600), (.130, .530), (.128, .440), (.122, .350), (.112, .255), (.098, .205)]


def edge_z(y):
    r = A(RIM)[::-1]
    return float(np.interp(y, r[:, 1], r[:, 0]))


def front(res):
    st = []
    for y, zc, x1, z1, x2, z2, x3, z3, xe in ((.965, .352, .046, .351, .080, .347, .102, .340, .112), (.930, .425, .052, .420, .092, .404, .120, .378, .130), (.880, .490, .058, .482, .106, .456, .139, .412, .150), (.820, .540, .062, .530, .116, .498, .154, .450, .167),
                                              (.760, .578, .064, .566, .122, .526, .163, .474, .178), (.715, .596, .064, .583, .124, .536, .167, .480, .183), (.670, .594, .063, .581, .123, .530, .167, .466, .182), (.600, .572, .061, .559, .120, .504, .165, .436, .179),
                                              (.520, .538, .060, .526, .117, .474, .162, .406, .175), (.430, .500, .058, .488, .114, .444, .158, .392, .171), (.330, .468, .056, .458, .110, .422, .154, .384, .168), (.250, .440, .053, .431, .104, .402, .146, .364, .163), (.196, .392, .046, .386, .090, .364, .122, .336, .142)):
        ze = edge_z(max(y, .29)) if y >= .29 else .318 if y > .22 else .285
        st.append([(0, y, zc), (x1, y, z1), (x2, y, z2, .020), (x3, y, z3), (xe, y, ze)])
    S = loft(st, out=(.3, 0, 1), sym=(True, False))
    arch = S.inv(curve(ARCH, 60), "xy", hint=(0, .97, 0, 1)); arch[0, 0] = 0
    # the metal smile above the wheel, and the painted cowl around it
    lens = S.inv(path2([(.066, .884), (.092, .866), (.124, .826), (.147, .770)], [(.147, .770), (.142, .752), (.126, .748)], [(.126, .748), (.106, .786), (.082, .835), (.066, .884)], r=.006), "xy", hint=(.1, .95, .05, .75))
    vt, vb = .022, .992
    outer = np.vstack([[(0, v) for v in np.linspace(arch[0, 1], vt, 40)[1:]], [(u, vt) for u in np.linspace(0, 1, 14)[1:]], [(1, v) for v in np.linspace(vt, vb, 80)[1:]], [(u, vb) for u in np.linspace(1, arch[-1, 0], 8)[1:]], arch[::-1]])
    outer = round_corners(outer * [S.Lu, S.Lv], [(A([1, vt]) * [S.Lu, S.Lv], .014), (A([1, vb]) * [S.Lu, S.Lv], .020)]) / [S.Lu, S.Lv]
    smile = S.inv(path2([(0, .744), (.045, .752), (.100, .775)], [(.100, .775), (.104, .764)], [(.104, .764), (.060, .728), (0, .705)], [(0, .705), (0, .744)], r=.004), "xy", hint=(0, .8, .2, .8))
    smile[S(smile[:, 0], smile[:, 1])[:, 0] < 1.2e-3, 0] = 0
    res["paint"] += both(panel(S, outer, "paint", holes=[lens], center=True, depth=.014, a=5, hmax=.035, hole_gap=.0016))
    Sb = S.displaced(lambda P, u, v: .0032 * np.ones(P.shape[:-1])); res["black"] += both(panel(Sb, smile, "rim_silver", center=True, gap=.0, r=.0016, depth=.005, a=5))
    res["black"] += both(lamp(S, lens, "glass_clear", "reflector", .034, bulb=[((.122, .790), "light_turn", .011)]))
    G = loft([[(0, y, z - .02), (.05, y, z - .018), (.095, y, z), (.114, y, z + .016), (.120, y, z + .030)] for y, z in ((.69, .50), (.64, .47), (.55, .425), (.44, .385), (.32, .350), (.22, .325))], out=(0, 0, 1), sym=(True, False))
    res["black"] += both([grid(G, "plastic_black", a=14, hmax=.12)])
    roof = loft([[(0, .676, z), (.05, .676, z), (.085, .664, z), (.108, .642, z - .01)] for z in (.535, .50, .47)], out=(0, -1, 0), sym=(True, False)); res["black"] += both([grid(roof, "plastic_black", a=14, hmax=.12)])
    # orange side marker on the inner edge
    for s in (-1, 1):
        res["black"] += lathe([(.017, -.004), (.017, .004, .001), (0, .0046)], "reflector_orange", axis=(s, 0, -.35), c=(s * .183, .700, .420), n=22)


def shield(res):
    rows = []
    for y, xe, x1, z1, x2, z2, x3, z3, x4, z4, zc in ((.945, .115, .113, .298, .094, .282, .072, .266, .050, .244, .234), (.915, .130, .128, .306, .106, .290, .078, .273, .054, .244, .233), (.865, .150, .149, .324, .122, .304, .092, .288, .062, .260, .248), (.788, .170, .169, .356, .142, .326, .106, .312, .074, .290, .278),
                                                      (.715, .181, .180, .396, .152, .348, .114, .334, .080, .298, .288), (.622, .178, .177, .366, .152, .342, .114, .334, .082, .296, .286), (.556, .175, .174, .338, .150, .326, .114, .322, .082, .284, .272), (.490, .172, .172, .306, .150, .304, .116, .302, .084, .266, .252),
                                                      (.420, .169, .169, .312, .150, .296, .118, .292, .086, .250, .234), (.350, .167, .166, .308, .152, .286, .124, .272, .092, .238, .222), (.305, .165, .164, .292, .154, .250, .130, .222, .098, .200, .190)):
        rows.append((y, xe, edge_z(y) - .002, x1, z1, x2, z2, x3, z3, x4, z4, zc))
    Y.shield(res, rows)


def flank(res):
    st = []
    #         z     xt    yt    xs    ys    xc    yc    xm    ym    xl    yl
    for z, xt, yt, xs, ys, xc, yc, xm, ym, xl, yl in ((.022, .100, .640, .110, .610, .124, .520, .140, .440, .152, .372), (-.040, .108, .640, .120, .615, .140, .520, .156, .455, .163, .398), (-.110, .114, .644, .128, .624, .150, .550, .168, .490, .172, .446), (-.200, .119, .655, .135, .640, .158, .596, .176, .530, .177, .466),
                                                      (-.300, .122, .696, .142, .682, .164, .644, .180, .570, .179, .478), (-.400, .124, .735, .147, .722, .167, .682, .179, .620, .176, .524), (-.500, .123, .769, .148, .756, .166, .716, .174, .664, .169, .580), (-.600, .118, .800, .142, .787, .158, .748, .163, .702, .156, .630),
                                                      (-.690, .104, .823, .128, .811, .144, .776, .147, .734, .140, .668), (-.770, .086, .834, .110, .822, .126, .792, .129, .756, .122, .706), (-.810, .072, .834, .096, .822, .112, .794, .115, .762, .109, .722)):
        st.append([(xt, yt, z), (xs, ys, z, .012), (xc, yc, z, .010), (xm, ym, z), (xl, yl, z)])
    S = loft(st, out=(1, 0, 0))
    top = [(.004, .634), (-.10, .646), (-.2, .660), (-.3, .700), (-.4, .738), (-.5, .772), (-.6, .802), (-.68, .822), (-.755, .834)]
    low = [(.006, .388), (-.040, .428), (-.100, .456), (-.200, .474), (-.310, .484), (-.380, .522), (-.500, .586), (-.600, .632), (-.700, .672), (-.788, .712)]
    loop = path2(([low[0], (.010, .45), (.002, .54), top[0]], .008), (top, .010), ([top[-1], (-.772, .800), (-.768, .775), (-.788, .712)], .004), (low[::-1], .004))
    res["paint"] += both(panel(S, S.inv(loop, "zy"), "paint", depth=.012, a=5, hmax=.035))
    # black strip underneath, down to the foot board
    st = []
    for z, x, yt, yl in ((.024, .150, .392, .330), (-.030, .160, .426, .318), (-.080, .167, .450, .345), (-.130, .172, .466, .388), (-.200, .174, .478, .398), (-.280, .175, .486, .414), (-.336, .174, .492, .440)):
        st.append([(x - .008, yt + .004, z), (x, yt - .006, z), (x + .002, (yt + yl) / 2, z, .01), (x - .004, yl, z)])
    K = loft(st, out=(1, 0, 0)); res["black"] += both([grid(K, "plastic_black", a=8, hmax=.05)])


def tail(res):
    st = []
    for x, zt, yt, zm, ym, zb, yb in ((0, -.838, .826, -.846, .782, -.822, .730), (.040, -.836, .826, -.844, .782, -.820, .731), (.070, -.828, .824, -.834, .781, -.812, .734), (.092, -.810, .818, -.814, .779, -.798, .742), (.110, -.784, .806, -.786, .776, -.778, .752), (.121, -.764, .789, -.764, .776, -.764, .764)):
        st.append([(x, yt, zt), (x + .002, ym, zm), (x, yb, zb)])
    L = loft(st, out=(0, 0, -1), vsym=True); vs = .46; bow = lambda u: vs + .13 * (1 - np.abs(2 * u - 1) ** 1.3); u = np.linspace(0, 1, 13)
    red = np.vstack([[(0, v) for v in np.linspace(0, vs, 12)], np.stack([u, bow(u)], 1)[1:], [(1, v) for v in np.linspace(vs, 0, 12)[1:]], [(q, 0) for q in np.linspace(1, 0, 8)[1:-1]]])
    clear = np.vstack([np.stack([u, bow(u)], 1)[::-1], [(0, v) for v in np.linspace(vs, .985, 16)[1:]], [(1, v) for v in np.linspace(.985, vs, 16)[:-1]]])
    b = panel(L, red, "glass_red", center=True, gap=.0006, r=.0012, depth=.004, a=6, hmax=.02) + panel(L, clear, "glass_clear", gap=.0006, r=.0012, depth=.004, a=6, hmax=.02)
    D = loft([[tuple(A(p) + [0, 0, .030]) for p in s] for s in st], out=(0, 0, -1), vsym=True); g, m = (9, 10) if LEVEL[0] == 0 else (3, 4)
    for v0, v1, mt in ((0, vs + .06, "reflector_red"), (vs + .08, .93, "reflector")):
        U, V = np.meshgrid(np.linspace(.04, .96, g), np.linspace(v0, v1, m), indexing="ij"); X = D(U, V); X[..., 2] += .010 * (np.indices(U.shape).sum(0) % 2); b += faceted(X.transpose(1, 0, 2), X.mean((0, 1)) + A([0, 0, -.2]), mt)
    for q in (0, 1):
        v = np.linspace(0, 1, 16); P0, P1 = L(np.full(16, q), v), D(np.full(16, q), v); b.append(quads(np.stack([P0, P1], 1), np.tile([0, -1.0 if q == 0 else 1.0, 0], (16, 2, 1)), "reflector"))
    P0, P1 = L(u, bow(u)), D(u, bow(u)); b.append(quads(np.stack([P0, P1], 1), np.tile([1.0, 0, 0], (13, 2, 1)), "reflector"))
    res["black"] += both(b)
    p = L(.52, .74) + A([0, 0, .020])
    for k, sg in (("l", 1), ("r", -1)):
        res["lamp_turn_" + k] += lathe([(.0090, 0), (.010, .008, .004), (.007, .016, .004), (0, .019)], "light_turn_" + k, axis=(sg * .45, 0, -1), c=p * [sg, 1, 1], n=14)
    for x in np.linspace(-.05, .05, 7):
        res["lamp_tail"] += lathe([(.0042, 0), (.0042, .003, .0015), (0, .0035)], "light_tail", axis=(0, .1, -1), c=(x, .806, -.815 + 1.0 * x * x), n=8)
    res["lamp_brake"] += lathe([(.012, 0), (.013, .009, .005), (.009, .020, .005), (0, .024)], "light_brake", axis=(0, 0, -1), c=(0, .772, -.812), n=16)
    T = loft([[(0, y + .004, z), (w * .5, y + .003, z), (w, y - .004, z)] for z, y, w in ((-.56, .796, .122), (-.65, .820, .112), (-.74, .838, .094), (-.80, .840, .080), (-.840, .830, .066))], out=(0, 1, 0), sym=(True, False)); res["paint"] += both([grid(T, "paint", a=6, hmax=.04)])


def rail(res):
    st = [(-.590, .150, .788, .012, .012), (-.612, .158, .806, .026, .024), (-.660, .166, .838, .034, .030), (-.720, .168, .862, .038, .028), (-.790, .160, .879, .048, .022), (-.850, .134, .890, .056, .018), (-.890, .090, .897, .060, .016), (-.904, .040, .900, .062, .015), (-.906, 0, .900, .062, .015)]
    Y.casting(res, st, "rim_silver")
    res["black"] += both(lathe([(.014, 0), (.012, .012), (.014, .024)], "rim_silver", axis="y", c=(.152, .776, -.622), n=14)) + both(lathe([(.016, 0), (.013, .02, .004), (.016, .040)], "rim_silver", axis="y", c=(.045, .832, -.745), n=14))
    Pl = loft([[(0, y + .002, z), (w, y + .002, z, .006), (w, y - .008, z, .004), (0, y - .008, z)] for z, y, w in ((-.735, .872, .040), (-.78, .878, .090), (-.83, .887, .112), (-.885, .896, .080))], out=(0, 1, 0), sym=(True, True)); res["black"] += both([grid(Pl, "rim_silver", a=12, hmax=.06)])


def sill(res):
    """Paint carries on from the cowl along the foot board, then climbs to a point under the engine."""
    st = []
    for z, xt, yt, xm, ym, xl, yl in ((.318, .160, .284, .164, .240, .150, .200), (.270, .163, .279, .169, .240, .158, .198), (.180, .166, .278, .172, .246, .162, .206), (.080, .168, .279, .175, .250, .164, .214), (.000, .169, .286, .178, .256, .167, .224), (-.060, .171, .312, .181, .280, .170, .236), (-.110, .172, .340, .182, .304, .172, .250), (-.160, .173, .362, .181, .326, .172, .276), (-.205, .173, .376, .178, .354, .172, .326), (-.238, .173, .386, .174, .382, .172, .376)):
        st.append([(xt - .008, yt + .001, z), (xt, yt, z, .004), (xm, ym, z, .02), (xl, yl + (ym - yl) * .25, z), (xl - .012, yl, z)])
    S = loft(st, out=(1, 0, 0)); v = np.linspace(0, 1, 50)
    res["paint"] += both(panel(S, A([(0, q) for q in v] + [(u, 1) for u in np.linspace(0, 1, 8)[1:]] + [(1, q) for q in v[::-1][1:]] + [(u, 0) for u in np.linspace(1, 0, 8)[1:-1]]), "paint", gap=.001, depth=.012, a=5, hmax=.04))
    # folded passenger pegs in bare metal
    res["black"] += both(extrude(poly_r([(-.120, .346, .004), (-.120, .358, .004), (-.245, .388, .006), (-.250, .372, .006)]), .168, .186, "rim_silver", r=.003))
    p, n, *_ = S.frame(*S.inv(A([(.262, .220)]), "zy").T); res["black"] += both(bolt(p[0], n[0], "metal_dark", r=.0045, kind="allen"))


def fender(res):
    st = []
    for z, y, w, yl, wl in ((.844, .5655, .022, .5575, .026), (.826, .578, .031, .561, .036), (.790, .601, .040, .564, .050), (.740, .624, .050, .565, .064), (.680, .642, .058, .566, .073), (.610, .652, .062, .560, .080), (.550, .650, .063, .535, .083), (.500, .634, .061, .495, .082), (.455, .600, .056, .455, .078), (.425, .545, .050, .420, .072)):
        st.append([(0, y, z), (w * .55, y - .003, z), (w, y - .018, z, .016), (wl, (y + yl) / 2 - .004, z), (wl, yl, z)])
    S = loft(st, out=(0, 1, .2), sym=(True, False)); v = np.linspace(0, 1, 40)
    res["st_paint"] += both(panel(S, round_corners(A([[S.Lu, S.Lv]]) * A([(0, q) for q in v] + [(u, 1) for u in np.linspace(0, 1, 10)[1:]] + [(1, q) for q in v[::-1][1:]] + [(u, 0) for u in np.linspace(1, 0, 6)[1:-1]]), [(A([S.Lu, 0]), .012), (A([S.Lu, S.Lv]), .02)]) / [S.Lu, S.Lv], "paint", center=True, gap=0, r=.0018, depth=.006, a=5, hmax=.04))
    In = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -.010)); res["st_black"] += both([grid(In, "plastic_black", v=np.linspace(.07, .96, 10), a=12, hmax=.06, flip=True)])


FACE = ((0, 1.128, .300, 1.098, .378, 1.030, .428, .982, .392), (.035, 1.126, .299, 1.096, .374, 1.029, .424, .982, .389), (.070, 1.114, .294, 1.086, .356, 1.026, .404, .984, .376), (.105, 1.094, .285, 1.072, .328, 1.022, .362, .990, .346), (.155, 1.074, .270, 1.058, .298, 1.028, .310, 1.004, .302), (.236, 1.080, .255, 1.068, .274, 1.044, .280, 1.020, .274))
LAMP = [(0, 1.094), (.060, 1.090, .014), (.094, 1.066, .012), (.080, 1.018, .022), (.045, .998, .012), (0, .995)]


def build():
    from collections import defaultdict
    res = defaultdict(list)
    front(res); shield(res); Y.floor(res); Y.under_seat(res); flank(res); tail(res); Y.seat(res); rail(res); Y.plate_holder(res); sill(res); fender(res)
    Y.headset(res, lamp=LAMP, face=FACE, bowls=((1.046, .058, .034, .380, "light_head"),), blades=False)
    mechanics.build(res, rim_mat="rim_silver", rim_style="twin", case="metal_cast", kick=True, bright="rim_silver", fork_mat="rim_silver")
    return res
