"""The palace at the end of the university avenue, after the one of 1935: two nearly blind wings, a taller middle that
steps forward, three bays as high as the building, a hill of steps. The words on the wing are ours: she lives by them."""
import numpy as np
from .mesh import UP, v3
from . import parts as K
from .palazzo import Wall, sides, top
from .letters import write
from .stairs import stairs

TRAV = (.80, .775, .712)      # travertine is nearly white: what is gold about it at night is the lamps
# letters of the same stone and of the same colour, seven centimetres proud of the wall, thin and wide apart as on the real one: one reads them by the shadow that the lamps at the foot throw upwards
CUT = dict(deep=.075, off=0, tint=(*np.clip(np.array(TRAV) * 1.2, 0, .98), .15), mask=(0, 0, 0, .1), thick=.14, gap=.36, shadow=(*(np.array(TRAV) * .07), .5))
ROSE, D_ = (.655, .56, .505), .30      # the marble between two windows, and how deep they stand in the wall
WIDE = 12.0      # half of the top step: it goes past the frame on both sides, a hill and not a plinth
SIDE = 1      # which wing has the sentence: the one on the left of whoever comes up the avenue
# the coping: slabs of the same travertine, a hand and a half tall and a hand out of the wall, with an edge that one could rule a line by. It was painted black and bitten as an old cornice is, and against
# the sky the palace ended in torn paper. What rain has left on it is a shade of the stone, never its outline
CAP = [(0, 0), (.10, .012), (.10, .28), (-.3, .30)]; WASHED = tuple(np.array(TRAV) * np.array([.90, .89, .87])); COPE = dict(mat="course", col=WASHED, mask=(.22, 0, .25, 0), dens=5)
def rettorato(S, b):
    rng, paint = np.random.default_rng(1935), np.random.default_rng(1936); S.rng = rng; poly, W = sides(S, b); ch = S.chunk(b["poly"], 40); fl = max(float(S.plan.y(*p)) for p in poly) + .12; T, SHOULDER, TOP, P0 = fl + 16.6, fl + 18.5, fl + 21.7, fl + 2.1; slab = (*TRAV, .25)
    for i, a, U, w, N, kind, by in W:
        o = Wall(S, ch, a, U, w, N, TRAV, .25, rng.uniform(0, 40, 2), 5 if kind == "front" else 2)
        if kind != "front": o.skin(fl - .6, T, "course", TRAV); o.band(T - .05, CAP, **{**COPE, "dens": 3}, mitre=(True, True)); continue
        m = w / 2; hw, fw, ow = 13.4, 9.8, 7.6      # half widths of the shoulders, of the frame, of the opening
        for sg in (-1, 1):      # the wings: three rows of small windows low down, then nothing but stone
            for k in range(4):
                u = m + sg * (hw + 2.0 + k * 3.25)
                if not .8 < u < w - .8: continue
                # the two upper rows are one opening each, as tall as both: glass, a slab of rosy marble, glass, all of it a forearm deep in the wall and with a frame of the same marble round it
                A, B_, hw_, ww = fl + 4.3, fl + 7.75, 2.05, 1.25; o.hole(u, fl + 1.0, ww, 1.3, D_); o.holes.append((u - ww / 2, u + ww / 2, A, B_ + hw_, D_, (*ROSE, .5)))
                for y, h, st in ((fl + 1.0, 1.3, "bars"), (A, hw_, None), (B_, hw_, None)):
                    v = rng.choice([0., .2, .45, 1.], p=[.42, .26, .2, .12]); ink = int(paint.choice(4, p=[.15, .60, .10, .15])); o.part(f"wr_r{h}_{st or ink}_{v if st is None else 0}", K.window(ww, h, st or f"grid:{v}:{ink}", D_ - .02), u, y, 0, "#6a3a2c" if st is None else "#4a4640")
                o.box(u, (A + hw_ + B_) / 2, -.15, ww, B_ - A - hw_, .06, mat="ashlar", col=ROSE, age=.5, bevel=0, mask=(.45, 0, .3, 0), faces="fud", dens=7)
                o.part("fr_tall", K.surround(ww, B_ + hw_ - A, "thin"), u, A, 0, "#%02x%02x%02x" % tuple(round(255 * q) for q in ROSE)); o.part("fr_r1.3", K.surround(ww, 1.3, "thin"), u, fl + 1.0, 0, "#cfc6b2"); [o.part("sill_r", K.sill(ww + .1), u, y, .03, "#b9b09c") for y in (fl + 1.0, A, B_)]
            # the building is so long that it was given room to stretch: open joints from the ground to the cornice, two in each wing, and nobody has ever cleaned them. Never through the words
            for u in (m + sg * (hw + .62), m + sg * (hw + 2.0 + 3 * 3.25 + 1.05)): .3 < u < w - .3 and o.box(u, (fl + T) / 2 - .1, .0, .035, T - fl - .2, .008, col=np.array(TRAV) * .13, age=1, bevel=0, faces="f", dens=3)
        o.holes.append((m - hw, m + hw, fl - 2, T + 1, .01)); o.skin(fl - .6, T, "course", TRAV, cap=2.7); o.band(T - .05, CAP, **COPE, mitre=(True, True))
        q, B = S.bag.quad, S.bag.box
        def mass(x0, x1, out, y1, hole=None):      # a block that stands forward of the wall: face, two cheeks, a lid
            f = Wall(S, ch, a + (U[[0, 2]] * x0 + N[[0, 2]] * out), U, x1 - x0, N, TRAV, .25, o.uvo, 5)
            if hole: f.holes.append((hole[0] - x0, hole[1] - x0, hole[2], hole[3], .01))
            f.skin(fl - .6, y1, "course", TRAV, cap=2.4); f.band(y1 - .05, CAP, **COPE, mitre=(True, True))
            for x, e in ((x0, -1), (x1, 1)): S.bag.sweep(ch, "course", [o.at(x, y1 - .05, -.4), o.at(x, y1 - .05, out)], CAP, side=U * e, tint=(*WASHED, .6), mask=COPE["mask"], dens=5, uv0=o.uvo, mitre=(False, True))      # and it turns the corner
            q(ch, "course", o.at(x0, fl - .6, -1), N, UP, out + 1, y1 + .6 - fl, tint=slab, dens=4); q(ch, "course", o.at(x1, fl - .6, out), -N, UP, out + 1, y1 + .6 - fl, tint=slab, dens=4); q(ch, "course", o.at(x0, y1, out), U, -N, x1 - x0, out + 6, tint=slab, dens=2); return f
        mass(m - hw, m - fw, 1.1, SHOULDER); mass(m + fw, m + hw, 1.1, SHOULDER); D, OUT, H1 = 6.2, 2.3, fl + 18.3; front = mass(m - fw, m + fw, OUT, TOP, (m - ow, m + ow, fl - 2, H1))
        # the recess: dark glass as tall as a house, doors with the light on, two pillars left standing in front
        back = Wall(S, ch, a + (U[[0, 2]] * (m - ow) + N[[0, 2]] * (OUT - D)), U, 2 * ow, N, TRAV, .25, o.uvo, 5); bays = (ow - 5.45, ow, ow + 5.45)
        for x in bays: back.hole(x, P0, 3.1, 3.7, .35); back.part("door_por", K.door(3.1, 3.7, "glass"), x, P0, 0, "#4b3d2c"); back.hole(x, P0 + 4.5, 3.1, 10.6, .35); [back.part("rg_5.3", K.window(3.1, 5.3, "grid"), x, P0 + 4.5 + k * 5.3, 0, "#3d352a") for k in (0, 1)]
        back.skin(fl - .5, H1, "course", TRAV); at = lambda u, y, z: o.at(m - ow + u, y, OUT - D + z)
        q(ch, "course", at(0, H1, 0), U, N, 2 * ow, D, tint=(*TRAV, .3), dens=5); q(ch, "course", at(0, fl - .5, D), -N, UP, D, H1 + .5 - fl, tint=slab, dens=5); q(ch, "course", at(2 * ow, fl - .5, 0), N, UP, D, H1 + .5 - fl, tint=slab, dens=5)
        for k in range(6): B(ch, "course", at(2 * ow * (k + .5) / 6, H1 - .22, D / 2), U, UP, N, (.35, .44, D), tint=(*TRAV, .3), dens=5, faces="dlr")
        for sg in (-1, 1): B(ch, "course", o.at(m + sg * 2.95, (P0 + H1) / 2, OUT - .72), U, UP, N, (1.3, H1 - P0, 1.3), bevel=.015, tint=(*TRAV, .25), mask=(.1, .2, .1, 0), dens=6, faces="fblr", uv0=(rng.uniform(0, 9), 0))
        stairs(S, ch, o, m, fl - .1, P0, OUT, WIDE, OUT - D, ow, rng)
        def words(f, t, u, y, h): k = next(q for q in f.skins if q[0] < y < q[1] and q[4] <= u <= q[5]); write(S.bag, ch, t, f.at(u, y, 0), U, N, h, lend=(k[6], (u - k[4], y - k[7])), **CUT)
        words(front, "STVDIVM VRBIS", fw, TOP - 1.35, .72); wing = (w / 2 - hw) / 2
        # the whole sentence on one wing, on the side where neither the shield nor an open book ever stands: it was half here and half there, and nobody could read it. On the other wing the year, as builders do
        for k, t in enumerate(("SINE FONTE", "NVLLVM RESPONSVM")): words(o, t, wing if SIDE > 0 else w - wing, T - 1.75 - 1.16 * k, .69)
        words(o, "MCMXXXV", w - wing if SIDE > 0 else wing, T - 1.75, .69)
        # light from the steps: one narrow beam for each pillar, strong at its foot and gone at the architrave. The wings get what every monument
        # of this city gets at this hour: a lamp in the ground between two windows and the next, and a few on the lawn for what is high up. Gold
        # stone against a blue sky, two stops less of it under the cornice than at the ground, so that the evening has the top of the wall. Each one: where, how far out, how much light at how many metres, how far it leans back, how wide it opens
        yaw = float(np.arctan2(-N[0], -N[2])); beam = lambda u, y, d, e, r, lean, wide: S.lamps.append(["flood", *o.at(u, y, d).round(3).tolist(), yaw, e * 2.7, r, lean, wide])
        for x in (-8.7, -2.95, 2.95, 8.7): face = OUT if abs(x) > 5 else OUT - .07; beam(m + x, P0 + .06, face + .95, 2.2, 3, 16, 76); beam(m + x, P0 + .06, face + 1.1, 2.0, 5, 10, 46); beam(m + x, P0 + .06, face + 1.35, 1.9, 8, 7, 26)
        for u in (m + sg * (hw + .4 + k * 3.25) for sg in (-1, 1) for k in range(5)):
            if .6 < u < w - .6 and abs(u - m) > WIDE + 4.4: S.parts.place("uplight", K.uplight, o.at(u, fl - .11, 1.42), float(np.arctan2(N[0], N[2])), 1, "#ffffff", .5); S.lit.append(["uplight", len(S.parts.items["uplight"]) - 1, 5.6, 4.4, 2.9]); beam(u, fl + .1, 1.2, 2.5, 3, 15, 62); beam(u, fl + .1, 1.7, 1.55, 6, 11, 42); beam(u, fl + .1, 2.3, .60, 10, 9, 28)
        for x in (-24, -14.5, -5, 5, 14.5, 24): beam(m + x, fl + .2, 13, .15, 18, 44, 70)
        for x in (-6, 0, 6): beam(m + x, fl + .2, 14, .20, 24, 33, 34)
    top(S, ch, poly, T + .1, rng)
