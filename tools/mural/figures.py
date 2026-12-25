"""Who is on the wall: hands, profiles, runners, a cat, a very long scooter. Flat colour, one darker tone on the side away from
the sun, a brush line around. The faces look sideways with one almond eye, as they have done around here for 2500 years."""
import numpy as np
from paint import BONE, BRICK, CELADON, INK, NIGHT, PETROL, ROSE, SAFFRON, SHADE, UMBER
from pen import Move, box, even, limb, lines, melt, oval, poly, sharp, smooth, solid
from shapely import affinity
from shapely.geometry import LineString
from shapely.ops import unary_union

SKINS = {"dark": ("#6b3d2a", "#4c2a20", "#a5694c"), "brown": ("#9c5b3b", "#763f2a", "#c98a62"), "olive": ("#c98a5c", "#a0613d", "#e6b68c"), "rose": ("#dd9b7c", "#b96d50", "#f0c6a8"), "pale": ("#e9bf9c", "#c58d6b", "#f6dfc6")}
PAINT, FACE, DRAW = (0.32, 0.46), (0.44, 0.54), (0.52, 0.68)


def shaded(wall, g, colour, dark=None, off=(-0.05, 0.05), w=0.05, ink=INK, fill=PAINT, draw=DRAW, **k):
    """A shape, its shadow side (what is left when the shape slides towards the light), its contour."""
    wall.fill(g, colour, fill, **k)
    if dark:
        d = g.difference(affinity.translate(g, *off)).buffer(-0.006).buffer(0.006)
        if not d.is_empty: wall.fill(d, dark, (fill[1] - 0.04, fill[1] + 0.06), dry=0.1)
    if w: wall.edge(g, w, ink, draw)


# ---------------------------------------------------------------------------------------------------------------- hands
# The wrist is at the origin, the hand points along +x, the thumb is up. A palm is one unit wide.
def _finger(base, turn, long, r=0.15, bend=0.0, tip=0.8):
    a = np.radians(turn); b = a + np.radians(bend); p0 = np.array(base, float); p1 = p0 + long * 0.45 * np.array([np.cos(a), np.sin(a)]); p2 = p1 + long * 0.32 * np.array([np.cos((a + b) / 2), np.sin((a + b) / 2)]); p3 = p2 + long * 0.23 * np.array([np.cos(b), np.sin(b)])
    return limb([tuple(p0), tuple(p1), tuple(p2), tuple(p3)], [r, r * 1.0, r * 0.93, r * tip]), p3, b, r * tip


def hand(pose="open", spread=1.0):
    """Palm, fingers from the farthest to the nearest, nails (centre, direction, size)."""
    F = lambda *a, **k: _finger(*a, **k)
    if pose == "open":
        palm = poly([(-.1, .27), (.3, .4), (.72, .5), (1.05, .47), (1.16, .2), (1.13, -.2), (1.0, -.5), (.6, -.52), (.25, -.38), (-.1, -.27)]); fs = [F((.92, -.36), -15 * spread, .72, .135), F((1.02, -.13), -5 * spread, .92, .15), F((1.05, .11), 2 * spread, 1.0, .155), F((1.0, .34), 10 * spread, .9, .15), F((.3, .28), 48, .98, .175, bend=-34, tip=.78)]
    elif pose == "reach":      # palm down, fingers a little curled, the index ahead
        palm = poly([(-.1, .27), (.3, .4), (.72, .5), (1.05, .45), (1.15, .2), (1.1, -.2), (.96, -.48), (.6, -.52), (.25, -.38), (-.1, -.27)]); fs = [F((.88, -.36), -18, .52, .135, bend=-25), F((1.0, -.13), -8, .68, .15, bend=-18), F((1.04, .11), 0, .78, .155, bend=-10), F((1.0, .34), 7, .86, .15, bend=-6), F((.3, .28), 40, .92, .175, bend=-30, tip=.78)]
    elif pose == "pinch":      # thumb and index meet at (1.72, .5)
        palm = poly([(-.1, .27), (.3, .42), (.7, .52), (1.0, .46), (1.12, .2), (1.08, -.2), (.95, -.46), (.6, -.5), (.25, -.38), (-.1, -.27)]); fs = [F((.88, -.32), -34, .74, .13, bend=-20), F((1.0, -.1), -20, .86, .145, bend=-18), F((1.02, .1), -8, .92, .15, bend=-16)]
        fs += [(limb([(.98, .3), (1.42, .24), (1.68, .36), (1.76, .52)], [.15, .145, .135, .115]), np.array([1.75, .5]), 1.1, .115), (limb([(.3, .3), (.72, .72), (1.2, .82), (1.64, .66)], [.18, .17, .15, .12]), np.array([1.62, .67]), -.35, .12)]
    elif pose == "fist":      # around a bar that runs along y through (.86, 0): back of the hand on the left, four fingers coming round
        palm = poly([(-.1, .27), (.25, .42), (.62, .56), (.95, .54), (1.05, .2), (1.02, -.3), (.9, -.56), (.55, -.56), (.2, -.4), (-.1, -.27)]); fs = [(limb([(.72, y), (1.12, y + .01), (1.2, y - .005)], [r, r, r * .95]), np.array([1.2, y]), 0.0, 0) for y, r in ((-.44, .135), (-.17, .148), (.12, .152), (.41, .15))]
        fs += [(limb([(.3, .42), (.62, .74), (1.0, .72), (1.24, .62)], [.18, .17, .15, .125]), np.array([1.22, .63]), -.4, .125)]
    elif pose == "type":      # seen from the side, fingers hanging on the keys
        palm = poly([(-.1, .24), (.3, .38), (.75, .42), (1.05, .28), (1.0, -.05), (.7, -.16), (.3, -.24), (-.1, -.24)]); fs = [F((.8, .02), -48, .62, .13, bend=-38), F((.9, .08), -34, .74, .14, bend=-46), F((.98, .14), -20, .82, .145, bend=-58), F((.3, -.02), -34, .74, .15, bend=-6)]
    return palm, fs


def draw_hand(wall, m, skin="olive", pose="open", w=0.045, sleeve=None, reach=None, cuff=None, spread=1.0, nails=True, fill=PAINT, draw=DRAW, thick=.74):
    """`sleeve`: colour of the cloth, or its (colour, darker). `reach`: points where the arm comes from, on the wall."""
    base, dark, light = SKINS[skin]; palm, fs = hand(pose, spread); P, Fs = m(palm), [m(f[0]) for f in fs]; k = m.k
    if reach is not None:
        # the forearm grows out of the wrist, the sleeve stops a little before it
        wrist = m([(-.02, 0)])[0]; pts = [*map(tuple, reach), tuple(wrist)]; n = len(pts); fore = limb(pts, list(np.linspace(.5, .29, n) * k)); whole = melt(unary_union([P, *Fs, fore]), .05 * k)
    else: whole = melt(unary_union([P, *Fs]), .05 * k)
    shaded(wall, whole, base, dark, off=(-.05 * k, .07 * k), w=w, fill=fill, draw=draw)
    inside = whole.buffer(-w * 0.55); body = P.buffer(-.13 * k) if pose != "fist" else P.buffer(-.4 * k)
    for i, f in enumerate(Fs):
        c = LineString(f.exterior.coords).intersection(inside).difference(body)
        for g in Fs[i + 1:]: c = c.difference(g.buffer(0.004))
        for q in lines(c, .1 * k): wall.line(q, w * 0.8, INK, draw, ends=(.45, .3))
    if nails:
        for f, (_, tip, a, r) in zip(Fs, fs):
            if not r: continue
            c = np.array(tip) - np.array([np.cos(a), np.sin(a)]) * r * 0.05; o = m(affinity.rotate(oval(c[0], c[1], r * 0.72, r * 0.56), np.degrees(a), origin=(c[0], c[1]))).intersection(f.buffer(-0.012 * k)); wall.fill(o, light, (fill[1], fill[1] + .08), dry=0); [wall.line(q[: int(len(q) * .7)], w * 0.42, dark, (draw[1], draw[1] + .05)) for q in [np.array(o.exterior.coords)] if len(q) > 8]
    if sleeve is not None:
        c, d = sleeve if isinstance(sleeve, tuple) else (sleeve, None); far = list(map(tuple, reach)); wrist = np.array(m([(-.02, 0)])[0]); t = wrist - np.array(far[-1]); near = wrist - t / np.linalg.norm(t) * .8 * k; cloth = limb([*far, tuple(near)], list(np.linspace(thick, .5, len(far) + 1) * k), caps=False)
        shaded(wall, cloth, c, d, off=(-.08 * k, .12 * k), w=w, fill=(fill[0] + .04, fill[1] + .04), draw=draw); t = near - np.array(far[-1]); t /= np.linalg.norm(t); n = np.array([-t[1], t[0]]); band = sharp([near - t * .2 * k + n * .54 * k, near + t * .04 * k + n * .54 * k, near + t * .04 * k - n * .54 * k, near - t * .2 * k - n * .54 * k]); shaded(wall, band, cuff or c, d, w=w, fill=(fill[0] + .06, fill[1] + .06), draw=draw)
        r = np.random.default_rng(int(abs(near[0]) * 100))
        for j in range(3): o = near - t * (.45 + j * .42 + r.uniform(-.1, .1)) * k; wall.line(smooth([o + n * .5 * k, o + n * .2 * k - t * .1 * k, o - n * r.uniform(-.05, .15) * k - t * .06 * k]), w * .7, INK, draw, ends=(.9, .2))
    return whole


# -------------------------------------------------------------------------------------------------------------- profiles
# Looks along +x. From chin to crown is one unit, the origin is where the neck meets the shoulders.
def head(wall, m, skin="olive", hair="short", tone=INK, w=0.042, glad=0.5, beard=False, glasses=False, helmet=None, nose=1.0, neck=True, fill=FACE, draw=DRAW, shut=False, hi=None):
    """`hair`: short, curls, bun, long, bald. `helmet`: (shell, stripe)."""
    base, dark, light = SKINS[skin]; k = m.k; n = 0.075 * nose; up = 0.02 * glad
    face = poly([(.50, 1.12), (.615, 1.0), (.645, .86), (.675, .80), (.70 + n * .5, .70), (.735 + n, .605), (.725 + n * .7, .565, "c"), (.685, .545), (.672, .515), (.715, .485), (.712, .455), (.678, .438, "c"), (.708, .415), (.700, .382), (.668, .362), (.690, .31), (.675, .255), (.60, .222), (.50, .245), (.36, .32), (.27, .42), (.14, .60), (.13, .85), (.28, 1.08)], .012)
    nk = poly([(.10, .62), (.08, .3), (.02, .08), (-.06, -.06), (.2, -.12), (.46, -.06), (.44, .1), (.45, .27), (.40, .45), (.3, .6)], .012); whole = solid(unary_union([face, nk])) if neck else face
    shaded(wall, m(whole), base, None, w=w, fill=fill, draw=draw); wall.fill(m(poly([(.27, .40), (.36, .31), (.50, .235), (.45, .2), (.445, .06), (.36, .0), (.33, .16), (.28, .28)], .012)), dark, (fill[1], fill[1] + .06), dry=0)
    if hi: wall.fill(m(poly([(.60, .93), (.63, .82), (.66, .72), (.72 + n, .60), (.66, .60), (.61, .70), (.585, .84)], .012)), hi, (fill[1], fill[1] + .06), dry=0)
    wall.fill(m(oval(.55, .49, .055, .04, .3)), {"dark": "#8c4a33"}.get(skin, "#cf6e50"), (fill[1], fill[1] + .06), op=.55)      # a warm cheek
    d2 = (draw[0] + .06, draw[1] + .06)
    if shut: wall.line(m(smooth([(.50, .705), (.555, .682), (.615, .698)])), w * .85, INK, d2, ends=(.4, .4))
    else: wall.fill(m(poly([(.478, .690, "c"), (.53, .738), (.585, .735), (.632, .702, "c"), (.58, .672), (.52, .668)], .008)), BONE, (fill[1], fill[1] + .05), dry=0, rough=.4); wall.fill(m(oval(.583, .704, .027, .034)), INK, (fill[1] + .04, fill[1] + .08), dry=0, rough=.3); wall.line(m(smooth([(.455, .688), (.52, .742), (.59, .742), (.645, .700)])), w * .8, INK, d2, ends=(.35, .5)); wall.line(m(smooth([(.50, .667), (.56, .660), (.62, .683)])), w * .4, INK, d2)
    wall.line(m(smooth([(.465, .80), (.54, .842), (.635, .812)])), w * 1.05, tone if hair != "bald" else INK, d2, ends=(.5, .3))
    wall.line(m(smooth([(.68, .440), (.625, .432 + up), (.565, .452 + up * 2.2)])), w * .62, INK, d2, ends=(.8, .3)); wall.line(m(smooth([(.665, .555), (.632, .570), (.638, .605)])), w * .5, INK, d2, ends=(.6, .3))
    scalp = [(.50, 1.13), (.60, 1.03), (.575, .94), (.47, .92), (.40, .86), (.39, .74), (.35, .66), (.30, .60), (.24, .44), (.12, .46), (.03, .62), (.0, .84), (.09, 1.05), (.27, 1.18)]
    if beard: b = m(poly([(.385, .66), (.42, .55), (.52, .50), (.60, .50), (.665, .535, "c"), (.655, .50), (.60, .475), (.60, .43), (.66, .40), (.665, .355), (.705, .30), (.69, .21), (.60, .155), (.47, .18), (.34, .29), (.27, .42), (.30, .60)], .012)); shaded(wall, b, tone, None, w=w * .7, fill=(fill[1], fill[1] + .06), draw=d2)
    if not helmet and hair != "bald":
        if hair == "curls": g = solid(unary_union([poly(scalp, .012), *[oval(x, y, .105) for x, y in ((.56, 1.05), (.44, 1.14), (.28, 1.19), (.13, 1.13), (.02, 1.0), (-.04, .84), (-.02, .67), (.08, .53), (.20, .50))]]))
        elif hair == "bun": g = solid(unary_union([poly(scalp, .012), oval(-.08, .98, .17, .155)]))
        elif hair == "long": g = poly([(.50, 1.13), (.60, 1.03), (.56, .95), (.44, .93), (.385, .84), (.37, .7), (.33, .58), (.30, .38), (.25, .14), (.10, -.10), (-.14, -.14), (-.12, .1), (-.06, .4), (-.03, .68), (-.0, .9), (.1, 1.08), (.27, 1.18)], .012)
        else: g = poly(scalp, .012)
        g = m(g); shaded(wall, g, tone, None, w=w * .8, fill=(fill[1], fill[1] + .06), draw=d2); s = "#4a4d57" if tone == INK else INK
        if hair in ("long", "bun", "short"):
            for j in range(4): t = j / 3; wall.line(m(smooth([(.50 - t * .06, 1.05 + .03 * t), (.26 - t * .05, 1.06 - t * .05), (.12 - t * .04, .88 - t * .1), (.12 + t * .02, .62 - t * .03)])), w * .38, s, (d2[1], d2[1] + .05), load=.7)
        else:
            for x, y in ((.44, 1.10), (.28, 1.13), (.14, 1.06), (.06, .92), (.05, .76), (.2, .95), (.33, 1.0), (.14, .62)): a = np.linspace(.4, 4.6, 14); wall.line(m(np.c_[x + np.cos(a) * .05, y + np.sin(a) * .05]), w * .38, s, (d2[1], d2[1] + .05), load=.8)
        ear = poly([(.335, .72), (.40, .74), (.425, .67), (.40, .59), (.355, .54), (.33, .60)], .01) if hair != "long" else None
    else: ear = poly([(.27, .74), (.345, .76), (.37, .68), (.345, .59), (.295, .54), (.265, .62)], .01) if not helmet else None
    if ear is not None: shaded(wall, m(ear), base, None, w=w * .6, fill=(fill[1] + .04, fill[1] + .08), draw=d2); wall.line(m(smooth([(.36, .70), (.385, .67), (.36, .61)])), w * .35, INK, d2)
    if glasses: wall.edge(m(oval(.565, .70, .088, .082)), w * .55, INK if not isinstance(glasses, str) else glasses, (d2[1], d2[1] + .06)); wall.line(m([(.478, .715), (.36, .70)]), w * .5, INK, (d2[1], d2[1] + .06)); wall.line(m([(.652, .712), (.70, .70)]), w * .5, INK, (d2[1], d2[1] + .06))
    if helmet:
        shell, band = helmet; g = m(poly([(.655, .90, "c"), (.655, 1.02), (.56, 1.18), (.34, 1.27), (.10, 1.21), (-.07, 1.02), (-.10, .78), (-.03, .56), (.10, .43), (.255, .42, "c"), (.335, .58), (.40, .76), (.50, .88)], .012)); shaded(wall, g, shell, None, w=w, fill=(fill[1], fill[1] + .06), draw=d2); st = m(limb([(.60, 1.0), (.40, 1.115), (.14, 1.05), (-.02, .80), (.06, .5)], [.035] * 5)).intersection(g.buffer(-w * .6)); wall.fill(st, band, (fill[1] + .05, fill[1] + .1), dry=.1)
        wall.line(m(smooth([(.30, .52), (.38, .36), (.52, .235)])), w * .8, INK, d2); wall.line(m(smooth([(.20, 1.17), (.34, 1.215), (.48, 1.18)])), w * .8, BONE, (d2[1], d2[1] + .05), load=.8)
    return m(whole)


def crescent(g, dx, dy): return g.difference(affinity.translate(g, dx, dy))
