"""Bodywork of the grey 125: every outline below was read, in metres, off a metric grid laid over side and front photographs."""
import math
import numpy as np
from kernel import *
import mechanics

A = np.array


def both(chunks):
    return mirrored(chunks)


# ------------------------------------------------------------------ front
def front_surface():
    """Cowl and cheeks as horizontal slices, centre line first. The wheel arch is cut out later."""
    st = []
    #        y     zc     x1    z1     x2    z2     x3    z3    xe    ze
    for y, zc, x1, z1, x2, z2, x3, z3, xe, ze in (
            (.965, .345, .050, .345, .090, .340, .112, .336, .120, .322),
            (.930, .432, .056, .428, .100, .412, .126, .385, .134, .345),
            (.880, .502, .062, .494, .112, .468, .143, .420, .152, .372),
            (.820, .560, .066, .550, .122, .514, .158, .455, .168, .408),
            (.760, .598, .068, .586, .127, .540, .168, .474, .180, .438),
            (.720, .610, .068, .598, .128, .546, .172, .478, .184, .446),
            (.670, .604, .066, .592, .126, .536, .172, .466, .183, .426),
            (.600, .575, .064, .562, .122, .506, .168, .438, .178, .388),
            (.520, .535, .062, .524, .118, .474, .163, .412, .173, .356),
            (.420, .490, .060, .480, .114, .440, .157, .392, .168, .340),
            (.320, .455, .058, .446, .110, .412, .151, .372, .162, .330),
            (.240, .425, .054, .418, .102, .390, .138, .356, .150, .318),
            (.196, .380, .046, .374, .086, .352, .116, .326, .126, .296)):
        st.append([(0, y, zc), (x1, y, z1), (x2, y, z2, .018), (x3, y, z3), (xe, y, ze)])
    return loft(st, out=(.3, 0, 1), sym=(True, False))


ARCH = [(0, .688), (.040, .690), (.082, .688), (.112, .668), (.126, .62), (.128, .54), (.124, .44), (.118, .34), (.108, .25), (.096, .19)]


def front(res):
    S = front_surface()
    e = lambda x, y: S.inv(A([(x, y)]), "xy", hint=(0, 1, 0, 1))[0]
    # parameters of the arch and of the split between paint and black
    arch = S.inv(curve(ARCH, 60), "xy", hint=(0, .97, 0, 1))
    k = np.argmin(np.abs(S(arch[:, 0], arch[:, 1])[:, 1] - .592))
    split = S.inv(curve([tuple(S(*arch[k])[[2, 1]]), (.44, .574), (.372, .552)], 24), "zy", hint=(.3, 1, .4, .85))
    split[-1, 0] = 1.0
    v_split = split[-1, 1]
    vt = 0.028
    # black shield at the top, with its bright blade under it
    shield = S.inv(curve([(.098, .938), (.070, .905), (.030, .868), (0, .858)], 30), "xy", hint=(0, .9, 0, .7)); shield[-1, 0] = 0
    blade = S.inv(curve([(.104, .930), (.076, .893), (.036, .846), (0, .834)], 30), "xy", hint=(0, .9, 0, .7)); blade[-1, 0] = 0
    lens = S.inv(path2([(.098, .884), (.118, .860), (.139, .815), (.143, .775)], [(.143, .775), (.128, .752), (.107, .748)], [(.107, .748), (.099, .80), (.0935, .85), (.098, .884)], r=.006), "xy", hint=(.2, .95, .1, .75))
    # painted cowl: right half, seam on the centre line
    top = [(u, vt) for u in np.linspace(shield[0, 0] * 1.0, 1, 12)]
    corner = shield[0]
    outer = np.vstack([blade[::-1], [corner * [1, 0] + [0, vt]], top[1:], [(1, v) for v in np.linspace(vt, v_split, 30)[1:]], split[::-1][1:], arch[:k][::-1]])
    outer = round_corners(outer * [S.Lu, S.Lv], [(A([1, vt]) * [S.Lu, S.Lv], .012), (A(outer[len(blade)]) * [S.Lu, S.Lv], .004)]) / [S.Lu, S.Lv]
    res["paint"] += both(panel(S, outer, "paint", holes=[lens], center=True, depth=.014, a=5, hmax=.035, hole_gap=.0016))
    sh = np.vstack([shield[::-1], [corner * [1, 0] + [0, vt]], [(0, vt)]])
    res["black"] += both(panel(S, sh, "plastic_gloss", center=True, gap=.0015, depth=.006))
    bl = np.vstack([blade[::-1], shield])
    Sb = S.displaced(lambda P, u, v: np.full(P.shape[:-1], .0022))
    res["black"] += both(panel(Sb, bl, "metal_brushed", center=True, gap=.0012, depth=.005, a=5))
    # black cheeks around the wheel, down to the belly
    v_end = .985
    low = np.vstack([split, [(1, v) for v in np.linspace(v_split, v_end, 24)[1:]], [(u, v_end) for u in np.linspace(1, arch[-1, 0], 8)[1:]], arch[k:][::-1]])
    res["black"] += both(panel(S, low, "plastic_black", center=False, depth=.012, a=7))
    # indicator: clear lens flush with the cowl, bowl and bulb behind it
    res["black"] += both(lamp(S, lens, "glass_clear", "reflector", .034, bulb=[((.120, .800), "light_turn", .011)], ribs=True))
    # inner arch: dark splash guard behind the wheel
    st = []
    for y, z in ((.70, .50), (.64, .47), (.55, .425), (.44, .385), (.32, .350), (.22, .325)):
        st.append([(0, y, z - .02), (.05, y, z - .018), (.095, y, z), (.114, y, z + .016), (.120, y, z + .030)])
    G = loft(st, out=(0, 0, 1), sym=(True, False))
    res["black"] += both([grid(G, "plastic_black", a=14, hmax=.12)])
    roof = loft([[(0, .682, z), (.05, .682, z), (.085, .674, z), (.110, .652, z - .01)] for z in (.535, .50, .47)], out=(0, -1, 0), sym=(True, False))
    res["black"] += both([grid(roof, "plastic_black", a=14, hmax=.12)])
    return S


def lamp(S, loop, lens_mat, bowl_mat, depth, bulb=(), ribs=False, facets=None, r=.001):
    """Lens flush with the body, a bowl sinking behind it, bulbs with their own material. bulb: ((plane x, y), material, radius)."""
    out = panel(S, loop, lens_mat, gap=.0008, r=r, depth=.004, a=6)
    lp = resample(np.asarray(loop), n=60, closed=True)[:-1] if len(loop) > 60 else np.asarray(loop)
    P, N, *_ = S.frame(lp[:, 0], lp[:, 1]); c = P.mean(0); n = unit(N.mean(0))
    rows, m = [], 4 if LEVEL[0] == 0 else 2
    for i in range(m + 1):
        t = i / m; q = P * (1 - .55 * t ** 1.6) + c * .55 * t ** 1.6
        d = depth * math.sin(t * math.pi / 2); q = q - n * d
        if i == m:
            q = q - ((q - c) @ n)[:, None] * n * .85 - n * depth * .85
        rows.append(q)
    R = np.stack(rows, 1); R = np.concatenate([R, R[:1]])
    ax0 = np.gradient(R, axis=0); ax1 = np.gradient(R, axis=1); NN = np.cross(ax0, ax1)
    mid = R.mean((0, 1)); flipv = ((mid + n * depth - R) * NN).sum(-1)
    NN = np.where(flipv[..., None] < 0, -NN, NN)
    if facets:                                                    # broken reflector: flat shaded cells
        out += faceted(R, mid + n * depth, bowl_mat)
    else:
        out.append(quads(R, NN, bowl_mat))
    B = R[:-1, -1]; k = len(B)
    out.append(Chunk(np.vstack([B.mean(0)[None], B]), np.tile(n, (k + 1, 1)), [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)], np.zeros((k + 1, 2)) + .001 * np.arange(k + 1)[:, None], bowl_mat))
    for (a, b), mat, rad in bulb:
        uv = S.inv(A([(a, b)]), "xy")[0]; p, nn, *_ = S.frame(uv[:1], uv[1:]); p = p[0] - n * depth * .80
        out += xf(lathe([(rad, 0), (rad, rad * .9, rad * .5), (0, rad * 1.7, rad * .6)][:2] + [(rad * .55, rad * 1.75, rad * .5), (0, rad * 1.95)], mat, axis="z", n=14), aim(n), p)
        out += xf(lathe([(rad * 1.5, -.002), (rad * 1.5, .002), (rad * 1.0, .003)], "metal_brushed", axis="z", n=14), aim(n), p)
    return out


def faceted(R, eye, mat):
    n, m = R.shape[:2]; P, N, F = [], [], []
    for i in range(n - 1):
        for j in range(m - 1):
            q = [R[i, j], R[i + 1, j], R[i + 1, j + 1], R[i, j + 1]]; nn = unit(np.cross(q[2] - q[0], q[3] - q[1]))
            c = sum(q) / 4
            nn = nn if nn @ (eye - c) > 0 else -nn
            nn = unit(nn + .25 * np.sin(A([i * 12.9 + j * 7.1, i * 4.7 + j * 3.3, i * 8.1 + j * 5.7])))
            b = len(P); P += q; N += [nn] * 4; F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    P = A(P)
    return [Chunk(P, N, F, P[:, :2], mat)]


# ------------------------------------------------------------------ inner shield, floor, tunnel
def shield(res, rows=None):
    """What the rider's knees face: rolls over the edge of the cowl, sinks beside the column, stands out at the centre."""
    st = []
    #         y     xe    ze     x1    z1    x2   z2    x3   z3    x4   z4    zc
    for y, xe, ze, x1, z1, x2, z2, x3, z3, x4, z4, zc in (
            (.955, .121, .330, .118, .305, .098, .287, .074, .268, .050, .246, .236),
            (.920, .136, .344, .133, .316, .108, .296, .080, .276, .054, .244, .232),
            (.870, .154, .374, .152, .342, .124, .318, .092, .296, .062, .262, .250),
            (.800, .173, .415, .171, .378, .142, .344, .106, .322, .074, .292, .283),
            (.735, .185, .441, .184, .402, .152, .356, .114, .338, .080, .296, .287),
            (.660, .184, .418, .183, .384, .152, .348, .114, .336, .082, .294, .283),
            (.580, .178, .374, .177, .346, .150, .328, .114, .322, .082, .284, .270),
            (.500, .173, .345, .173, .322, .150, .310, .116, .306, .084, .268, .252),
            (.420, .169, .334, .169, .312, .150, .298, .118, .292, .086, .250, .234),
            (.350, .166, .330, .166, .306, .152, .286, .124, .272, .092, .238, .222),
            (.312, .164, .326, .164, .290, .154, .250, .130, .222, .098, .200, .190)) if rows is None else rows:
        st.append([(xe, y, ze), (x1, y, z1, .010), (x2, y, z2, .016), (x3, y, z3, .014), (x4, y, z4, .012), (0, y, zc)])
    S = loft(st, out=(0, 0, -1), sym=(False, True))
    # glove box door: a panel inside the panel
    door = S.inv(path2([(.0, .742), (.060, .742), (.104, .735)], [(.104, .735), (.106, .66), (.096, .60)], [(.096, .60), (.05, .590), (0, .588)], [(0, .588), (0, .742)], r=.010), "xy", hint=(.3, 1, 0, 1))
    seam = np.abs(S(door[:, 0], door[:, 1])[:, 0]) < 2e-3
    door[seam, 0] = 1.0
    outer = np.vstack([[(u, 0) for u in np.linspace(0, 1, 16)], [(1, v) for v in np.linspace(0, door[seam, 1].min(), 14)[1:]]])
    d = np.roll(door, -int(np.argmin(np.where(seam, door[:, 1], 9))), 0)
    if S(*d[3])[0] < S(*d[-3])[0]:
        d = np.roll(d[::-1], 1, 0)
    ds = np.abs(S(d[:, 0], d[:, 1])[:, 0]) < 2e-3
    path = d[~ds]
    if path[0, 1] > path[-1, 1]:
        path = path[::-1]
    full = np.vstack([outer, path, [(1, v) for v in np.linspace(door[seam, 1].max(), 1, 14)], [(u, 1) for u in np.linspace(1, 0, 16)[1:]], [(0, v) for v in np.linspace(1, 0, 40)[1:-1]]])
    res["black"] += both(panel(S, full, "plastic_black", center=True, depth=.012, a=7))
    res["black"] += both(panel(S, np.vstack([path, [(1, v) for v in np.linspace(door[seam, 1].max(), door[seam, 1].min(), 8)]]), "plastic_black", center=True, depth=.012, a=7))
    # lock of the door, ignition with its key, bag hook
    p = S(*S.inv(A([(.0, .705)]), "xy", hint=(.8, 1, 0, 1))[0])
    res["black"] += lathe([(.0125, -.004), (.0125, .003, .001), (.0095, .003), (.0095, .001), (0, .001)], "metal_brushed", axis=(0, .12, -1), c=p, n=18)
    p, n, *_ = S.frame(*S.inv(A([(-.092, .868)]) * [-1, 1], "xy")[:, :].T); p, n = p[0] * [-1, 1, 1], n[0] * [-1, 1, 1]
    res["black"] += lathe([(.021, -.006), (.021, .005, .002), (.015, .007, .001), (.0135, .003), (0, .003)], "plastic_gloss", axis=n, c=p, n=24)
    k = aim(n)
    res["black"] += xf(box((.0022, .009, .030), "metal_brushed", r=.0006), k, p + n * .018) + xf(extrude(poly_r([(-.013, 0, .004), (.013, 0, .004), (.011, .032, .010), (-.011, .032, .010)]), -.0045, .0045, "plastic_black", r=.0015, r0=.0015), k @ rot("y", 90) @ rot("x", 90), p + n * .030)
    hk = A([0, .835, .262]); res["black"] += tube([hk, hk + [0, -.006, -.020], hk + [0, -.030, -.030], hk + [0, -.042, -.020], hk + [0, -.036, -.010]], .0052, "plastic_black", n=8)
    res["black"] += box((.030, .055, .010), "plastic_black", r=.004, t=hk + [0, -.004, .002], R=rot("x", -14))
    for x in (-.118, .118):
        q, nq, *_ = S.frame(*S.inv(A([(abs(x), .905)]), "xy").T); res["black"] += bolt(q[0] * [np.sign(x), 1, 1], nq[0] * [np.sign(x), 1, 1], "metal_dark", r=.0042, kind="allen")
    return S


def floor(res):
    """Foot board, side skirts and belly in one skin, from behind the front wheel to under the seat."""
    st = []
    for z, w, yt, yl, yb, wb in ((.335, .160, .352, .345, .200, .120), (.300, .164, .318, .320, .194, .124), (.250, .166, .303, .309, .190, .128), (.150, .168, .300, .307, .184, .132),
                                 (.050, .169, .300, .307, .178, .132), (-.010, .168, .304, .311, .180, .130), (-.045, .165, .322, .330, .186, .124), (-.070, .160, .350, .358, .192, .118)):
        st.append([(0, yt, z), (.07, yt, z), (w - .034, yt + .001, z, .006), (w - .016, yl, z, .006), (w - .002, yl - .012, z, .006), (w, (yl + yb) / 2 + .02, z), (w - .006, yb + .035, z, .02), (wb, yb, z, .02), (.05, yb - .003, z), (0, yb - .003, z)])
    S = loft(st, out=(0, 1, 0), sym=(True, True))
    res["black"] += both([grid(S, "plastic_black", a=8, hmax=.06)])
    # rubber ribs of the mat
    if LEVEL[0] == 0:
        for sg in (-1, 1):
            for i in range(7):
                z = .240 - i * .034
                res["black"] += extrude(poly_r([(-.040, -.0035, .003), (.040, -.0035, .003), (.040, .0035, .003), (-.040, .0035, .003)]), .2995, .3024, "rubber", r=.001, axis="y", R=rot("y", 14 * sg), t=(sg * .078, 0, z))
    # keel: frame tubes and stand bracket showing under the belly
    res["black"] += both(tube([(.09, .185, .30), (.10, .172, .15), (.10, .176, -.02), (.10, .21, -.14), (.105, .26, -.21)], .013, "metal_dark"))


def under_seat(res):
    """Black tunnel wall under the nose of the seat."""
    st = []
    for y, zf, zm, x1, x2, ze in ((.660, .012, .008, .070, .116, -.150), (.600, .006, .000, .074, .124, -.125), (.520, -.002, -.010, .080, .134, -.085), (.440, -.010, -.020, .088, .146, -.070),
                                  (.380, -.012, -.026, .096, .156, -.080), (.330, .010, -.012, .104, .162, -.080)):
        st.append([(0, y, zf), (x1 * .6, y, zf), (x1, y, zm, .012), (x2 - .008, y, zm - .045, .02), (x2, y, (zm + ze) / 2 - .02), (x2 + .004, y, ze)])
    S = loft(st, out=(0, 0, 1), sym=(True, False))
    res["black"] += both([grid(S, "plastic_black", a=8, hmax=.06)])


# ------------------------------------------------------------------ side and tail
def side_surface():
    """Flank from the seat rail to its lower edge, stations along the bike. A shoulder, a crease, a tuck."""
    st = []
    #         z     xt    yt    xs    ys    xc    yc    xm    ym    xl    yl
    for z, xt, yt, xs, ys, xc, yc, xm, ym, xl, yl in (
            (.000, .112, .650, .128, .628, .136, .590, .146, .510, .150, .400),
            (-.070, .118, .652, .136, .632, .145, .600, .156, .520, .160, .430),
            (-.150, .122, .656, .143, .640, .154, .612, .166, .545, .168, .480),
            (-.250, .124, .680, .148, .668, .163, .642, .175, .585, .176, .515),
            (-.340, .126, .716, .151, .704, .168, .676, .180, .612, .179, .530),
            (-.440, .127, .754, .152, .742, .170, .712, .180, .656, .176, .578),
            (-.540, .124, .786, .149, .773, .167, .744, .174, .698, .168, .632),
            (-.640, .114, .810, .139, .796, .157, .768, .162, .728, .154, .676),
            (-.740, .096, .830, .121, .817, .139, .792, .143, .757, .134, .712),
            (-.820, .074, .840, .097, .829, .115, .808, .119, .779, .110, .740),
            (-.885, .046, .840, .066, .831, .082, .815, .086, .792, .080, .762)):
        st.append([(xt, yt, z), (xs, ys, z, .012), (xc, yc, z, .014), (xm, ym, z), (xl, yl, z)])
    return loft(st, out=(1, 0, 0))


SIDE_TOP = [(-.128, .655), (-.2, .668), (-.3, .700), (-.4, .738), (-.5, .772), (-.62, .803), (-.74, .827), (-.872, .836)]
SIDE_LOW = [(-.032, .437), (-.08, .462), (-.15, .508), (-.21, .526), (-.27, .530), (-.315, .533), (-.37, .556), (-.45, .597), (-.56, .650), (-.655, .690)]


def rear(res):
    S = side_surface()
    fold = curve([(-.300, .520), (-.335, .570), (-.385, .640), (-.440, .700), (-.52, .745)], 80)

    def h(P, u, v):
        q = np.stack([P[..., 2].ravel(), P[..., 1].ravel()], 1); d = dist_loop(q, fold, closed=False).reshape(P.shape[:-1])
        # behind the fold the skin steps out a few millimetres and dies away towards the tail
        sidez = np.interp(P[..., 1], fold[:, 1], fold[:, 0]) - P[..., 2]
        amp = .0065 * np.clip((.80 - P[..., 1]) / .10, 0, 1) * np.clip((P[..., 2] + .72) / .22, 0, 1)
        t = np.clip(sidez / .030 + .5, 0, 1); return amp * t * t * (3 - 2 * t) * np.clip((P[..., 1] - .40) / .08, 0, 1)
    S = S.displaced(h)
    tip = (-.668, .705)
    lens_top, lens_low = [tip, (-.74, .752), (-.81, .788), (-.880, .822)], [(-.880, .822), (-.860, .775), (-.815, .738)]
    loop = path2(([(-.128, .655), (-.085, .60), (-.045, .52), (-.028, .455), (-.032, .437)][::-1], .012), (SIDE_TOP, .010), ([SIDE_TOP[-1], (-.880, .822)], .003), (lens_top[::-1], .003), (SIDE_LOW[::-1], .004))
    uv = S.inv(loop, "zy")
    res["paint"] += both(panel(S, uv, "paint", depth=.012, a=5, hmax=.035))
    # dark strip that closes the flank above the wheel
    low = path2(([(-.655, .690)] + SIDE_LOW[::-1][1:-4], .003), ([(-.27, .530), (-.30, .515)], .003), ([(-.30, .515), (-.36, .535), (-.45, .578), (-.56, .632), (-.66, .672), (-.72, .688)], .004), ([(-.72, .688), (-.655, .690)], .003))
    return S


def tail(res, S):
    """Top cover, wrap-around lamp and the black beak above it."""
    # lamp body as its own surface: sections along x, from the centre to the pointed end on the flank
    st = []
    for x, zt, yt, zm, ym, zb, yb in ((0, -.892, .816, -.880, .776, -.846, .732), (.045, -.890, .816, -.878, .776, -.844, .732), (.082, -.878, .815, -.865, .775, -.832, .733), (.108, -.852, .807, -.840, .770, -.808, .734),
                                      (.128, -.805, .787, -.795, .760, -.770, .732), (.145, -.738, .752, -.733, .740, -.722, .724), (.156, -.672, .708, -.671, .706, -.670, .703)):
        st.append([(x, yt, zt), (x + .002, ym, zm), (x, yb, zb)])
    L = loft(st, out=(0, 0, -1), vsym=True)
    vs = .205                                                     # red ends here, clear indicator beyond
    n = 26
    red = np.vstack([[(0, v) for v in np.linspace(0, vs, 14)], [(u, vs + .050 * u) for u in np.linspace(0, 1, 10)[1:]], [(1, v) for v in np.linspace(vs, 0, 14)[1:]], [(u, 0) for u in np.linspace(1, 0, 10)[1:-1]]])
    clear = np.vstack([[(u, vs + .050 * u) for u in np.linspace(1, 0, 10)], [(0, v) for v in np.linspace(vs, .985, n)[1:]], [(1, v) for v in np.linspace(.985, vs, n)[:-1]]])
    bulk = []
    bulk += panel(L, red, "glass_red", center=True, gap=.0006, r=.0008, depth=.004, a=6, hmax=.02)
    bulk += panel(L, clear, "glass_clear", gap=.0006, r=.0008, depth=.004, a=6, hmax=.02)
    # inside: stepped red reflector with tail and stop chambers, chrome bowl for the indicator
    d = lambda k: loft([[tuple(A(p) + A([0, 0, k])) for p in s] for s in st], out=(0, 0, -1), vsym=True)
    D = d(.030); g = 9 if LEVEL[0] == 0 else 3; m = 12 if LEVEL[0] == 0 else 4
    U, V = np.meshgrid(np.linspace(.03, .97, g), np.linspace(0, vs + .05, m), indexing="ij"); X = D(U, V)
    X[..., 2] += .012 * (np.indices(U.shape).sum(0) % 2)
    bulk += faceted(X.transpose(1, 0, 2), X.mean((0, 1)) + A([0, 0, -.2]), "reflector_red")
    U, V = np.meshgrid(np.linspace(.03, .97, g), np.linspace(vs + .06, .93, m), indexing="ij"); X = D(U, V)
    X[..., 2] += .010 * np.sin(U * 9) * np.sin((V - vs) / (1 - vs) * math.pi)
    bulk += faceted(X.transpose(1, 0, 2), X.mean((0, 1)) + A([.05, 0, -.2]), "reflector")
    # walls between the chambers and rim of the housing
    P0, P1 = L(np.linspace(0, 1, 9), vs + .050 * np.linspace(0, 1, 9)), D(np.linspace(0, 1, 9), vs + .050 * np.linspace(0, 1, 9)); bulk.append(quads(np.stack([P0, P1], 1), np.tile([1.0, 0, 0], (9, 2, 1)), "reflector"))
    for u in (0, 1):
        v = np.linspace(0, 1, 20); P0, P1 = L(np.full(20, u), v), D(np.full(20, u), v); bulk.append(quads(np.stack([P0, P1], 1), np.tile([0, -1.0 if u == 0 else 1.0, 0], (20, 2, 1)), "plastic_black"))      # its edge comes out around the lens: of chrome, under a street lamp it was a neon sign
    right = [c.mirror() for c in bulk]
    p = L(.42, .42) + A([-.006, 0, .036])
    for side, sg in (("l", 1), ("r", -1)):
        q = p * [sg, 1, 1]
        bulk_ = lathe([(.0095, 0), (.0105, .008, .004), (.007, .018, .004), (0, .021)], "light_turn_" + side, axis=(sg * .45, 0, -1), c=q, n=14)
        res["lamp_turn_" + side] += bulk_
    res["black"] += bulk + right
    # tail and stop are two bulbs with their own nodes, a lit strip behind the red lens
    ring = []
    for x in np.linspace(-.066, .066, 9):
        ring += lathe([(.0042, 0), (.0042, .003, .0015), (0, .0035)], "light_tail", axis=(0, .15, -1), c=(x, .803 - .10 * abs(x), -.857 + 1.2 * x * x), n=8)
    res["lamp_tail"] += ring
    res["lamp_brake"] += lathe([(.012, 0), (.013, .009, .005), (.009, .021, .005), (0, .025)], "light_brake", axis=(0, 0, -1), c=(0, .765, -.852), n=16)
    # painted cover on top between the flanks, black beak over the lamp
    st = [[(0, y + .004, z), (w * .5, y + .003, z), (w, y - .004, z)] for z, y, w in ((-.56, .796, .124), (-.66, .820, .112), (-.76, .838, .095), (-.84, .843, .074), (-.884, .838, .058))]
    T = loft(st, out=(0, 1, 0), sym=(True, False)); res["paint"] += both([grid(T, "paint", a=6, hmax=.04)])
    st = [[(x, .840 - k, z0 + .030), (x, .8405 - k, z0), (x, .836 - k, z0 - .006, .002), (x, .8285 - k, z0 - .004, .002), (x, .8185 - k, z0 + .006)] for x, z0, k in ((0, -.892, 0), (.045, -.890, .001), (.084, -.877, .002), (.110, -.850, .010), (.128, -.805, .028), (.138, -.768, .045))]
    Bk = loft(st, out=(0, 1, -1), vsym=True); res["black"] += both([grid(Bk, "plastic_gloss", a=9, hmax=.03)])
    return L


def seat(res, thread="thread"):
    """Two-level seat with a waist, a hip and welt lines."""
    st = []
    #         z     yt    w     yb    hw(top)
    for z, yt, w, yb, top in ((.052, .672, .070, .650, .045), (.046, .705, .098, .648, .066), (.020, .752, .112, .645, .078), (-.015, .785, .122, .643, .086), (-.060, .800, .130, .643, .094), (-.120, .802, .138, .648, .102), (-.200, .798, .144, .664, .110),
                              (-.280, .802, .146, .690, .112), (-.350, .816, .143, .714, .110), (-.420, .840, .138, .738, .106), (-.500, .860, .132, .762, .101), (-.580, .875, .122, .784, .093), (-.650, .886, .106, .802, .079), (-.700, .890, .080, .816, .054), (-.722, .872, .045, .826, .026)):
        st.append([(0, yt, z), (top * .55, yt - .001, z), (top, yt - .010, z), (w - .006, yt - (yt - yb) * .34, z), (w, yb + (yt - yb) * .30, z), (w - .002, yb + .004, z, .004), (w - .014, yb - .003, z)])
    S = loft(st, out=(0, 1, 0), sym=(True, False))
    # welts: the side panel is sewn to the top along a line that climbs with the hip
    line = curve([(.035, .690), (.000, .738), (-.05, .764), (-.14, .770), (-.24, .768), (-.33, .780), (-.42, .806), (-.52, .832), (-.62, .853), (-.690, .866)], 160)
    luv = S.inv(line, "zy", hint=(.1, .95, 0, 1))
    cross = curve([(0, -.375), (.05, -.372), (.09, -.350), (.12, -.315)], 60)
    cuv = S.inv(A([(x, z) for x, z in cross]), "xz", hint=(0, .8, .2, .8))
    sc = A([S.Lu, S.Lv])

    def h(P, u, v):
        q = np.stack([u.ravel(), v.ravel()], 1) * sc
        d = np.minimum(dist_loop(q, luv * sc, closed=False), dist_loop(q, cuv * sc, closed=False)).reshape(u.shape)
        soft = .0009 * np.sin(P[..., 2] * 61 + 1.0) * np.sin(P[..., 0] * 47 + P[..., 2] * 23)
        return -.0034 * np.exp(-(d / .0032) ** 2) + .0018 * np.exp(-((d - .012) / .009) ** 2) + soft
    Sd = S.displaced(h)
    U, V = lines(Sd, 0, tol(9), nmax=44), lines(Sd, 1, tol(9), nmax=62)
    c = grid(Sd, "seat", U, V); res["seat"] += both([c])
    if LEVEL[0] == 0:                                             # stitches, 5 mm apart, both sides of the welt
        for q0, step in ((luv, .0056), (cuv, .0056)):
            X = Sd(q0[:, 0], q0[:, 1]); dn = resample(np.hstack([X, q0]), ds=step)[:, 3:]
            for off in (.0042,):
                P, N, Su, Sv = Sd.frame(dn[:, 0], dn[:, 1]); T = unit(np.gradient(P, axis=0)); o = np.cross(T, N); o = np.where(o[:, 1:2] < 0, -o, o)
                duv = np.stack(solve2(Su, Sv, o * off), 1); q = np.clip(dn + duv, 0, 1)
                P, N, *_ = Sd.frame(q[:, 0], q[:, 1]); T = unit(np.gradient(P, axis=0)); B_ = np.cross(N, T)
                a, b, w = T * .0017, B_ * .00055, N * .0005
                V_ = np.stack([P - a - b, P - a + b, P + a - b, P + a + b, P - a * .6 + w, P + a * .6 + w], 1)
                Nn = np.stack([-B_ - T, B_ - T, -B_ + T, B_ + T, N, N], 1); n_ = len(P); base = np.arange(n_)[:, None, None] * 6
                F = (base + A([(0, 4, 2), (4, 5, 2), (1, 3, 4), (3, 5, 4)])[None]).reshape(-1, 3)
                ch = Chunk(V_.reshape(-1, 3), Nn.reshape(-1, 3) + np.repeat(N, 6, 0) * .4, F, np.tile(A([(0, 0), (0, .001), (.003, 0), (.003, .001), (.001, .0005), (.002, .0005)]), (n_, 1)), thread)
                res["seat"] += both([ch])
    # pan under the foam, and the rubber gap line above the flank
    st = [[(0, yb - .004, z), (w - .020, yb - .004, z), (w - .012, yb - .010, z, .003), (w - .014, yb - .030, z)] for z, yb, w in ((.030, .645, .094), (-.06, .643, .130), (-.2, .664, .144), (-.35, .714, .143), (-.5, .762, .132), (-.65, .802, .106))]
    G = loft(st, out=(0, -1, 0), sym=(True, False)); res["black"] += both([grid(G, "plastic_black", a=14, hmax=.12)])
    return Sd


def casting(res, st, mat):
    """A bar of changing section along (z, x, y, width, thickness), one side mirrored, closed on the centre line."""
    P = A([(x, y, z) for z, x, y, *_ in st]); T = unit(np.gradient(P, axis=0)); T[-1] = (-1, 0, 0)
    sec = []
    for p, tt, (_, _, _, w, t) in zip(P, T, st):
        side = unit(np.cross((0, 1, 0), tt)); side = side if side @ (p * [1, 0, 0] + A([0, 0, -.4])) > 0 else -side
        up = unit(np.cross(side, tt)); up = up if up[1] > 0 else -up
        r = min(t, w) * .30
        sec.append([tuple(p + side * a * w / 2 + up * b * t / 2) + (r,) for a, b in ((1, .4), (.35, 1), (-1, .7), (-1, -1), (.6, -1))])
    S = loft(sec, out=lambda p: p - P[4] + A([0, 0, 0]), closed=True)
    S.sign = 1.0; p0, n0, *_ = S.frame(A([.5]), A([.5])); ctr = S(np.linspace(0, 1, 12, endpoint=False), np.full(12, .5)).mean(0); S.sign = 1.0 if (p0[0] - ctr) @ n0[0] > 0 else -1.0
    c = grid(S, mat, a=10, hmax=.05); res["black"] += both([c])
    e = S(np.linspace(0, 1, 13), np.zeros(13)); res["black"] += both([Chunk(np.vstack([e.mean(0), e]), np.tile(unit(P[0] - P[1]), (14, 1)), [(0, 1 + i, 2 + i) for i in range(12)], np.vstack([e.mean(0), e])[:, :2], mat)])


def grab_rail(res, mat="plastic_black"):
    """One casting: two arms rising along the seat into a flat plate behind it."""
    casting(res, ((-.505, .146, .781, .008, .008), (-.530, .152, .790, .020, .018), (-.590, .162, .816, .030, .030), (-.670, .167, .852, .034, .034), (-.750, .160, .880, .042, .030), (-.820, .144, .900, .052, .024), (-.872, .108, .914, .056, .019), (-.893, .056, .920, .058, .017), (-.897, 0, .921, .058, .017)), mat)
    # posts
    for z, x, y0, y1 in ((-.598, .150, .788, .806), (-.755, .060, .834, .884)):
        res["black"] += both(lathe([(.014, 0), (.011, (y1 - y0) * .5, .004), (.013, y1 - y0)], "plastic_black", axis="y", c=(x, y0, z), n=14))
    st = [[(0, y + .003, z), (w, y + .003, z, .006), (w, y - .008, z, .004), (0, y - .008, z)] for z, y, w in ((-.742, .888, .040), (-.78, .892, .085), (-.83, .902, .110), (-.885, .915, .085))]
    Pl = loft(st, out=(0, 1, 0), sym=(True, True)); res["black"] += both([grid(Pl, mat, a=12, hmax=.06)])


def plate_holder(res, mat="plastic_black"):
    """Rear guard: two arms from under the tail, plate lamp, reflectors, the plate itself, pointed end."""
    st = []
    #        s: centre line point (y, z), half width, depth of the section
    for y, z, w, d, crown in ((.712, -.700, .128, .030, .010), (.690, -.780, .112, .046, .012), (.655, -.840, .082, .050, .014), (.600, -.872, .072, .034, .012), (.540, -.905, .074, .022, .008), (.480, -.940, .072, .016, .007), (.430, -.972, .058, .012, .006), (.392, -1.000, .034, .010, .004), (.374, -1.014, .010, .008, .002)):
        st.append([(0, y, z - crown), (w * .55, y, z - crown * .8), (w - .004, y + .002, z, .008), (w, y + d * .5, z + d, .004), (w - .010, y + d * .4, z + d - .002)])
    S = loft(st, out=(0, 0, -1), sym=(True, False))
    res["black"] += both([grid(S, mat, a=8, hmax=.05)])
    back = loft([[(0, s[0][1] + .012, s[0][2] + .016), (s[2][0] * .6, s[0][1] + .012, s[0][2] + .016), (s[2][0], s[3][1], s[3][2])] for s in st], out=(0, 0, 1), sym=(True, False)); res["black"] += both([grid(back, "plastic_black", a=14, hmax=.1)])
    n = unit(A([0, .47, -.88])); R = aim(n)
    # lamp hood that lights the plate
    st = [[(0, .672 - .4 * t, -.846 - t), (w * .7, .671 - .4 * t, -.845 - t), (w, .660 - .4 * t, -.840 - t, .006), (w * .96, .640 - .3 * t, -.846 - t * .9, .004), (0, .636 - .3 * t, -.850 - t * .9)] for t, w in ((-.01, .034), (.02, .033), (.045, .030), (.058, .024))]
    H = loft(st, out=(0, 1, -.3), sym=(True, True)); res["black"] += both([grid(H, "plastic_gloss", a=10, hmax=.03)])
    res["black"] += box((.036, .010, .014), "light_plate", r=.004, t=(0, .640, -.890))
    # plate: 177 mm square, white, blue bands at the sides, nothing written on it
    c = A([0, .508, -.941])
    pl = poly_r([(-.0885, -.0885, .008), (.0885, -.0885, .008), (.0885, .0885, .008), (-.0885, .0885, .008)])
    res["plate"] += xf(extrude(pl, 0, .0012, "plate", r=.0004, axis="z"), R, c)
    for s in (-1, 1):
        res["plate"] += xf(extrude(poly_r([(s * .0868, -.086, .006), (s * .0868, .086, .006), (s * .066, .086), (s * .066, -.086)]), .0012, .00135, "plate_blue", r=0, axis="z", caps=(False, True)), R, c)
        res["plate"] += bolt(c + R @ A([s * .040, .052, .0012]), n, "metal_brushed", r=.0045, kind="allen")
    res["plate"] += xf(extrude(poly_r([(-.093, -.093, .010), (.093, -.093, .010), (.093, .093, .010), (-.093, .093, .010)]), -.004, -.0002, "plastic_black", r=.0008, axis="z"), R, c)
    # red reflector under the lamp, orange ones on the flanks
    p = A([0, .612, -.888]); res["black"] += xf(extrude(poly_r([(-.036, -.012, .003), (.036, -.012, .003), (.036, .012, .003), (-.036, .012, .003)]), -.006, .003, "reflector_red", r=.0012, axis="z"), R, p)
    for s in (-1, 1):
        res["black"] += lathe([(.021, -.004), (.021, .003, .001), (.0185, .003)], "plastic_black", axis=(s, 0, 0), c=(s * .118, .672, -.745), n=24) + lathe([(.0185, .002), (.0185, .0042, .001), (0, .0048)], "reflector_orange", axis=(s, 0, 0), c=(s * .118, .672, -.745), n=24)
        res["black"] += box((.05, .05, .05), "plastic_black", r=.012, t=(s * .094, .672, -.745))


def sill(res):
    """Painted blade that runs from the foot board up to the flank, with the metal insert."""
    st = []
    #         z     x_top y_top  x_mid y_mid  x_low y_low
    for z, xt, yt, xm, ym, xl, yl in ((.262, .166, .206, .167, .2045, .166, .203), (.200, .168, .234, .1735, .220, .170, .204), (.100, .170, .260, .1775, .240, .172, .212), (.000, .171, .299, .181, .270, .175, .222), (-.060, .172, .352, .184, .310, .178, .232),
                                      (-.105, .173, .412, .186, .360, .180, .243), (-.150, .175, .458, .188, .410, .180, .262), (-.190, .176, .490, .188, .444, .178, .315), (-.240, .178, .522, .187, .478, .176, .392), (-.285, .179, .533, .184, .508, .174, .470), (-.312, .180, .534, .181, .528, .176, .520)):
        st.append([(xt - .008, yt + .001, z), (xt, yt, z, .003), (xm, ym, z), (xl, yl + (ym - yl) * .30, z), (xl - .010, yl, z)])
    S = loft(st, out=(1, 0, 0))
    ins = S.inv(path2([(-.082, .368), (-.172, .470)], [(-.172, .470), (-.186, .462)], [(-.186, .462), (-.150, .420), (-.098, .360)], [(-.098, .360), (-.082, .368)], r=.006), "zy")
    res["paint"] += both([grid(S, "paint", a=5, hmax=.04)])
    I = S.displaced(lambda P, u, v: np.full(P.shape[:-1], .004)); res["black"] += both(panel(I, ins, "metal_brushed", gap=0, depth=.008, a=6))
    p, n, *_ = S.frame(*S.inv(A([(.195, .2195)]), "zy").T); res["black"] += both(bolt(p[0], n[0], "metal_dark", r=.0045, kind="allen"))
    # black skin behind it, up to the flank
    st = [[(x, yt, z), (x + .004, (yt + yl) / 2, z), (x, yl, z)] for z, x, yt, yl in ((-.012, .146, .42, .24), (-.045, .160, .448, .24), (-.08, .167, .470, .24), (-.15, .170, .515, .26), (-.22, .171, .532, .36), (-.29, .172, .537, .49))]
    K = loft(st, out=(1, 0, 0)); res["black"] += both([grid(K, "plastic_black", a=10, hmax=.08)])


def front_fender(res):
    """Painted mudguard, turns with the fork."""
    st = []
    for z, y, w, yl, wl in ((.846, .5700, .006, .5670, .008), (.842, .5735, .013, .5690, .016), (.834, .5800, .021, .5720, .024), (.820, .591, .029, .578, .033), (.795, .608, .037, .586, .043), (.745, .634, .048, .594, .060), (.680, .652, .056, .600, .070), (.610, .662, .060, .598, .075), (.555, .662, .061, .565, .076), (.515, .652, .060, .552, .074), (.480, .630, .056, .552, .070)):
        st.append([(0, y, z), (w * .55, y - .003, z), (w, y - min(.016, w * .45), z, min(.014, w * .4)), (wl, (y + yl) / 2 - min(.004, w * .1), z), (wl, yl, z)])
    S = loft(st, out=(0, 1, 0), sym=(True, False))
    lp = round_corners(A([[S.Lu, S.Lv]]) * A([(0, v) for v in np.linspace(0, 1, 40)] + [(u, 1) for u in np.linspace(0, 1, 10)[1:]] + [(1, v) for v in np.linspace(1, 0, 40)[1:]] + [(u, 0) for u in np.linspace(1, 0, 6)[1:-1]]), [(A([S.Lu, S.Lv]), .012)]) / [S.Lu, S.Lv]
    res["st_paint"] += both(panel(S, lp, "paint", center=True, gap=0, r=.0018, depth=.006, a=5, hmax=.04))
    In = S.displaced(lambda P, u, v: np.full(P.shape[:-1], -.010)); res["st_black"] += both([grid(In, "plastic_black", v=np.linspace(.10, .96, 10), a=12, hmax=.06, flip=True)])


LAMP = [(0, 1.120), (.047, 1.116, .006), (.081, 1.080, .010), (.070, 1.040, .012), (.040, 1.000, .008), (0, .998)]
BOWLS = ((1.098, .038, .017, .350, "light_head"), (1.045, .034, .017, .368, "light_high"))

FACE = ((0, 1.150, .312, 1.118, .372, 1.040, .420, .984, .396), (.030, 1.149, .311, 1.117, .371, 1.040, .418, .984, .394), (.062, 1.142, .305, 1.108, .362, 1.036, .404, .985, .384), (.098, 1.118, .296, 1.088, .338, 1.034, .366, .992, .352),
                                              (.150, 1.092, .276, 1.072, .302, 1.040, .314, 1.008, .306), (.236, 1.094, .256, 1.078, .275, 1.054, .280, 1.026, .275))


def headset(res, lamp=LAMP, bowls=BOWLS, blades=True, face=None):
    """Handlebar cover: painted mask in front with the head lamp, black tray and column behind."""
    dy = .016
    st = []
    # vertical slices from the centre out to the switch boxes: front half, top edge -> lamp -> bottom edge
    for x, yt, zt, y1, z1, y2, z2, yb, zb in face or FACE:
        st.append([(x, yt + dy, zt), (x, y1 + dy, z1, .012), (x, y2 + dy, z2, .012), (x, yb + dy, zb)])
    F = loft(st, out=(0, 0, 1), vsym=True)
    lens = poly_r(lamp)
    lens[np.abs(lens[:, 0]) < 1e-4, 0] = 0
    luv = F.inv(lens + [0, dy], "xy"); luv[np.abs(lens[:, 0]) < 1e-9, 1] = 0
    arc = off_seam(luv, lens[:, 0] <= 1e-9); arc = arc if arc[0, 0] < arc[-1, 0] else arc[::-1]
    out = np.vstack([[(0, 0)], [(u, 0) for u in np.linspace(0, arc[0, 0], 5)[1:-1]], [(arc[0, 0], 0)], arc, [(arc[-1, 0], 0)], [(u, 0) for u in np.linspace(arc[-1, 0], 1, 5)[1:]], [(1, v) for v in np.linspace(0, 1, 40)[1:]], [(u, 1) for u in np.linspace(1, 0, 12)[1:]], [(0, v) for v in np.linspace(1, 0, 40)[1:-1]]])
    res["st_paint"] += both(panel(F, out, "paint", center=True, gap=.001, r=.0016, depth=.014, a=5, hmax=.03))
    lo = np.vstack([arc, [(arc[-1, 0], 0)], [(u, 0) for u in np.linspace(arc[-1, 0], arc[0, 0], 10)[1:]]])
    Fg = F.displaced(lambda P, u, v: np.full(P.shape[:-1], .0015)); res["st_black"] += both(panel(Fg, lo, "glass_clear", center=True, gap=.0012, r=.0015, depth=.008, a=6, hmax=.02))
    # lamp: black bezel, two bowls one above the other, bright blades beside them
    dd = lambda k, mt, q, m: faceted((lambda X: X + A([0, 0, -k]) + A([0, 0, 1.0]) * 0)(Fg(*[a.T for a in np.meshgrid(np.linspace(*q[0], m), np.linspace(*q[1], m), indexing="ij")])), A([0, 1.06, 2.0]), mt)
    hv = arc[:, 1].max()
    back = Fg(*np.meshgrid(np.linspace(arc[0, 0], arc[-1, 0], 8), np.linspace(0, hv, 6), indexing="ij")) - A([0, 0, .060])
    res["st_black"] += both([quads(back, np.tile([0, 0, 1.0], back.shape[:2] + (1,)), "plastic_gloss")])
    pr = Fg(arc[:, 0], arc[:, 1]); res["st_black"] += both([quads(np.stack([pr, pr - [0, 0, .06]], 1), np.stack([unit(A([0, 1.075, 0]) - pr * [1, 1, 0]) * 1.0] * 2, 1), "plastic_gloss")])
    for y, w, hh, z, mat in bowls:
        el = ellipse(0, 0, w, hh, 28)
        rows = np.stack([np.column_stack([el * (1 - .62 * t ** 1.8), np.full(28, -.030 * math.sin(t * math.pi / 2))]) for t in np.linspace(0, 1, 5)], 1); rows = np.concatenate([rows, rows[:1]])
        N = -rows * [1 / w ** 2, 1 / hh ** 2, 0] * 1e-3 + A([0, 0, .035]); res["st_black"] += [Chunk(c.P + A([0, y, z]), c.N, c.F, c.UV, c.mat) for c in [quads(rows, N, "reflector")]]
        res["lamp_head" if mat == "light_head" else "lamp_high"] += xf(lathe([(.012, -.028), (.012, -.018, .004), (0, -.012)], mat, axis="z", n=16), None, (0, y, z)) + ([] if LEVEL[0] else xf(extrude(ellipse(0, 0, w * .42, hh * .42, 16), -.030, -.027, mat, r=.001, axis="z"), None, (0, y, z)))
        res["st_black"] += xf(extrude(ellipse(0, 0, w + .004, hh + .004, 28), -.004, .002, "chrome", holes=[ellipse(0, 0, w, hh, 28)], r=.001, axis="z"), None, (0, y, z))
    if blades:
        res["st_black"] += both(tube([(.046, 1.120, .352), (.062, 1.098, .346), (.056, 1.062, .356), (.040, 1.040, .372)], .0042, "light_position", n=8))
    # rear tray: from the edge of the mask back and down into the column
    st = []
    for x, yt, zt, y1, z1, y2, z2, y3, z3, yb, zb in ((0, 1.150, .312, 1.130, .218, 1.082, .196, 1.020, .194, .985, .204), (.040, 1.148, .310, 1.128, .218, 1.080, .197, 1.020, .196, .984, .208), (.070, 1.138, .304, 1.118, .222, 1.074, .204, 1.018, .206, .984, .222), (.096, 1.114, .294, 1.099, .232, 1.066, .218, 1.016, .222, .988, .240), (.108, 1.100, .288, 1.088, .252, 1.062, .240, 1.020, .240, .996, .250),
                                                      (.122, 1.088, .282, 1.080, .250, 1.060, .239, 1.022, .240, 1.004, .250), (.160, 1.083, .272, 1.075, .236, 1.057, .228, 1.026, .230, 1.010, .244), (.200, 1.090, .262, 1.080, .214, 1.060, .206, 1.032, .210, 1.016, .230), (.236, 1.094, .256, 1.084, .212, 1.064, .205, 1.036, .209, 1.022, .228)):
        fc = A(face or FACE); d_ = np.interp(x, fc[:, 0], fc[:, 1]) - np.interp(x, A(FACE)[:, 0], A(FACE)[:, 1]); yt, y1, y2, zt = yt + d_, y1 + d_ * .9, y2 + d_ * .4, np.interp(x, fc[:, 0], fc[:, 2])
        st.append([(x, yt + dy, zt), (x, y1 + dy, z1, .010), (x, y2 + dy, z2), (x, y3 + dy, z3, .010), (x, yb + dy, zb), (x, yb + dy + .002, zb + .04)])
    T = loft(st, out=(0, .3, -1), vsym=True); T0 = (T.Lu, T.Lv); rim_ = [(.070, .290), (.074, .262), (.052, .236)]
    dash = T.inv(half(path2([(-.070, .290), (-.040, .299), (0, .3005), (.040, .299), (.070, .290)], rim_, [(.052, .236), (.02, .228), (0, .2275), (-.02, .228), (-.052, .236)], [(-x, z) for x, z in rim_[::-1]], r=.012)), "xz", hint=(0, .45, 0, .8))
    seam = T.inv(curve([(.060, 1.150), (.082, 1.120), (.080, 1.085), (.062, 1.045), (.052, 1.002)], 40), "xy", hint=(.05, 1, 0, .8)) * [T.Lu, T.Lv]
    T = T.displaced(lambda P, u, v: -.0022 * np.exp(-(dist_loop(np.stack([u.ravel() * T0[0], v.ravel() * T0[1]], 1), seam, closed=False).reshape(u.shape) / .0022) ** 2), ) if LEVEL[0] == 0 else T
    q = T(dash[:, 0], dash[:, 1])[:, 0] < 1.5e-3; dash[q, 1] = 0; da = off_seam(dash, q); da = da if da[0, 0] < da[-1, 0] else da[::-1]; da = np.vstack([[(da[0, 0], 0)], da, [(da[-1, 0], 0)]])
    out = np.vstack([[(0, 0)], [(u, 0) for u in np.linspace(0, da[0, 0], 4)[1:]], da, [(u, 0) for u in np.linspace(da[-1, 0], 1, 14)], [(1, v) for v in np.linspace(0, 1, 40)[1:]], [(u, 1) for u in np.linspace(1, 0, 12)[1:]], [(0, v) for v in np.linspace(1, 0, 40)[1:-1]]])
    res["st_black"] += both(panel(T, out, "plastic_black", center=True, gap=.001, depth=.012, a=7, hmax=.035))
    G = T.displaced(lambda P, u, v: np.full(P.shape[:-1], .002)); dl = np.vstack([da, [(u, 0) for u in np.linspace(da[-1, 0], da[0, 0], 10)]])
    res["st_black"] += both(panel(G, dl, "glass_dash", center=True, gap=.001, depth=.004, a=8))
    I = T.displaced(lambda P, u, v: np.full(P.shape[:-1], -.006)); res["st_black"] += both(panel(I, dl, "dash_trim", center=True, gap=0, rim=False, a=8))
    # the dial sits in the tray, tilted like the glass
    p, n, *_ = T.frame(A([np.mean([da[0, 0], da[-1, 0]])]), A([0.0])); p, n = p[0], unit(n[0] * [0, 1, 1])
    k = aim(n, up=(0, .4, 1)); o = p - n * .009
    res["st_black"] += lathe([(.034, 0), (.034, .003, .001), (.030, .003), (.030, .0012)], "metal_brushed", axis=n, c=o, n=40); res["dash"] += xf(extrude(ellipse(0, 0, .030, n=40), 0, .0012, "emissive_dash", r=0, axis="z", caps=(False, True)), k, o)
    META["needle"] = (tuple(o), tuple(n))
    if LEVEL[0] == 0:
        for i in range(27):
            a = math.radians(-40 + i * 260 / 26); L_ = .0045 if i % 2 else .0075; w = .0005 if i % 2 else .0009
            c = A([math.cos(a), math.sin(a), 0]); res["dash"] += xf([Chunk([c * L_ / 2 * a_ + np.cross(c, (0, 0, 1)) * w * b_ for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)], [(0, 0), (L_, 0), (L_, w), (0, w)], "dash_marks")], k, o + k @ (c * (.0275 - L_ / 2) + A([0, 0, .0015])))
        a = math.radians(205); c = A([math.cos(a), math.sin(a), 0]); res["needle"] += xf(box((.0006, .0016, .024), "needle", r=.0002, R=aim(c, up=(0, 0, 1)) @ rot("z", 90)), k, o + k @ (c * .010 + A([0, 0, .0028]))) + lathe([(.0045, .0012), (.0045, .0045, .001), (0, .005)], "plastic_black", axis=n, c=o, n=14)
        for s, m in ((-1, "tell_turn"), (1, "tell_turn"), (0, "tell_beam")):
            res["dash"] += lathe([(.0028, 0), (.0028, .0015, .0005), (0, .0018)], m, axis=n, c=o + k @ A([s * .046 if s else .046, .012 if s else -.006, .001]), n=10)
    for x, y in ((.108, 1.106), (.205, 1.030)):
        p, n, *_ = T.frame(*T.inv(A([(x, y)]), "xy", hint=(.1, 1, 0, 1)).T); res["st_black"] += both(bolt(p[0], n[0], "metal_dark", r=.0036, kind="allen", washer=False))
    # column cover going down into the shield
    st = [[(0, y, zb), (w * .6, y, zb + .002), (w, y, zb + .030, .02), (w * .95, y, zf - .03, .02), (0, y, zf)] for y, w, zb, zf in ((1.050, .104, .222, .37), (1.015, .096, .212, .36), (.98, .080, .212, .350), (.94, .063, .219, .335), (.90, .053, .233, .330))]
    C = loft(st, out=(0, 0, -1), sym=(True, True)); res["st_black"] += both([grid(C, "plastic_black", a=9, hmax=.05)])
    return F


def build():
    from collections import defaultdict
    res = defaultdict(list)
    front(res); shield(res); floor(res); under_seat(res); S = rear(res); tail(res, S); seat(res); grab_rail(res); plate_holder(res); sill(res); front_fender(res); headset(res)
    mechanics.build(res)
    return res
