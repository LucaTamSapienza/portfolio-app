"""The palace at the end of the university avenue, after the one of 1935: two nearly blind wings, a taller middle that
steps forward, three bays as high as the building, a hill of steps. The words on the wings are ours: she lives by them."""
import numpy as np
from .mesh import UP, v3
from . import parts as K
from .palazzo import Wall, sides, top
from .letters import write
from .stairs import stairs

TRAV = (.80, .775, .712)      # travertine is nearly white: what is gold about it at night is the lamps
# letters of the same stone and of the same colour, seven centimetres proud of the wall, fat strokes: one reads them by the shadow that the lamps at the foot throw upwards
CUT = dict(deep=.07, off=0, tint=(*(np.array(TRAV) * 1.13), .4), mask=(.92, 0, 0, .15), thick=.172, gap=.27, shadow=(*(np.array(TRAV) * .10), .5))
def rettorato(S, b):
    rng, paint = np.random.default_rng(1935), np.random.default_rng(1936); S.rng = rng; poly, W = sides(S, b); ch = S.chunk(b["poly"], 40); fl = max(float(S.plan.y(*p)) for p in poly) + .12; T, SHOULDER, TOP, P0 = fl + 16.6, fl + 18.5, fl + 21.7, fl + 2.1; slab = (*TRAV, .25)
    for i, a, U, w, N, kind, by in W:
        o = Wall(S, ch, a, U, w, N, TRAV, .25, rng.uniform(0, 40, 2), 5 if kind == "front" else 2)
        if kind != "front": o.skin(fl - .6, T, "course", TRAV); o.band(T - .05, [(0, 0), (.10, .01), (.10, .32), (-.2, .34)], mat="course", col=TRAV, dens=3); continue
        m = w / 2; hw, fw, ow = 13.4, 9.8, 7.6      # half widths of the shoulders, of the frame, of the opening
        for sg in (-1, 1):      # the wings: three rows of small windows low down, then nothing but stone
            for k in range(4):
                u = m + sg * (hw + 2.0 + k * 3.25)
                if not .8 < u < w - .8: continue
                for y, h, ww in ((fl + 1.0, 1.3, 1.25), (fl + 4.5, 2.05, 1.25), (fl + 8.1, 2.05, 1.25)):
                    v = rng.choice([0., .2, .45, 1.], p=[.42, .26, .2, .12]); o.hole(u, y, ww, h, .3); ink = int(paint.choice(4, p=[.15, .60, .10, .15])); o.part(f"wr_r{h}_{ink}_{v}", K.window(ww, h, f"grid:{v}:{ink}"), u, y, 0, "#6a3a2c"); o.part(f"fr_r{h}", K.surround(ww, h, "thin"), u, y, 0, "#cfc6b2"); o.part("sill_r", K.sill(ww + .1), u, y, .02, "#b9b09c")
        o.holes.append((m - hw, m + hw, fl - 2, T + 1, .01)); o.skin(fl - .6, T, "course", TRAV, cap=2.7); o.band(T - .05, [(0, 0), (.12, .01), (.12, .42), (-.3, .44)], mat="course", col=TRAV, mask=(.5, 0, .3, 0), dens=5); o.band(T - 2.55, [(0, 0), (.04, .01), (.04, .07), (0, .08)], mat="course", col=TRAV, dens=5)
        q, B = S.bag.quad, S.bag.box
        def mass(x0, x1, out, y1, hole=None):      # a block that stands forward of the wall: face, two cheeks, a lid
            f = Wall(S, ch, a + (U[[0, 2]] * x0 + N[[0, 2]] * out), U, x1 - x0, N, TRAV, .25, o.uvo, 5)
            if hole: f.holes.append((hole[0] - x0, hole[1] - x0, hole[2], hole[3], .01))
            f.skin(fl - .6, y1, "course", TRAV, cap=2.4); f.band(y1 - .05, [(0, 0), (.10, .01), (.10, .40), (-.3, .42)], mat="course", col=TRAV, mask=(.5, 0, .3, 0), dens=5)
            q(ch, "course", o.at(x0, fl - .6, -1), N, UP, out + 1, y1 + .6 - fl, tint=slab, dens=4); q(ch, "course", o.at(x1, fl - .6, out), -N, UP, out + 1, y1 + .6 - fl, tint=slab, dens=4); q(ch, "course", o.at(x0, y1, out), U, -N, x1 - x0, out + 6, tint=slab, dens=2); return f
        mass(m - hw, m - fw, 1.1, SHOULDER); mass(m + fw, m + hw, 1.1, SHOULDER); D, OUT, H1 = 6.2, 2.3, fl + 18.3; front = mass(m - fw, m + fw, OUT, TOP, (m - ow, m + ow, fl - 2, H1))
        # the recess: dark glass as tall as a house, doors with the light on, two pillars left standing in front
        back = Wall(S, ch, a + (U[[0, 2]] * (m - ow) + N[[0, 2]] * (OUT - D)), U, 2 * ow, N, TRAV, .25, o.uvo, 5); bays = (ow - 5.45, ow, ow + 5.45)
        for x in bays: back.hole(x, P0, 3.1, 3.7, .35); back.part("door_por", K.door(3.1, 3.7, "glass"), x, P0, 0, "#4b3d2c"); back.hole(x, P0 + 4.5, 3.1, 10.6, .35); [back.part("rg_5.3", K.window(3.1, 5.3, "grid"), x, P0 + 4.5 + k * 5.3, 0, "#3d352a") for k in (0, 1)]
        back.skin(fl - .5, H1, "course", TRAV); at = lambda u, y, z: o.at(m - ow + u, y, OUT - D + z)
        q(ch, "course", at(0, H1, 0), U, N, 2 * ow, D, tint=(*TRAV, .3), dens=5); q(ch, "course", at(0, fl - .5, D), -N, UP, D, H1 + .5 - fl, tint=slab, dens=5); q(ch, "course", at(2 * ow, fl - .5, 0), N, UP, D, H1 + .5 - fl, tint=slab, dens=5)
        for k in range(6): B(ch, "course", at(2 * ow * (k + .5) / 6, H1 - .22, D / 2), U, UP, N, (.35, .44, D), tint=(*TRAV, .3), dens=5, faces="dlr")
        for sg in (-1, 1): B(ch, "course", o.at(m + sg * 2.95, (P0 + H1) / 2, OUT - .72), U, UP, N, (1.3, H1 - P0, 1.3), bevel=.015, tint=(*TRAV, .25), mask=(.1, .2, .1, 0), dens=6, faces="fblr", uv0=(rng.uniform(0, 9), 0))
        stairs(S, ch, o, m, fl - .1, P0, OUT, fw + .2, OUT - D, ow, rng)
        write(S.bag, ch, "STVDIVM VRBIS", o.at(m, TOP - 1.65, OUT), U, N, 1.0, **CUT); wing = (w / 2 - hw) / 2 + 1.7
        # in two lines, low on the blind wall and towards the middle: from the square the buttons of the page cover the top right corner of the picture, and it was half of the sentence
        for u, words in ((wing, ("SINE", "FONTE")), (w - wing + 1.8, ("NVLLVM", "RESPONSVM"))): [write(S.bag, ch, t, o.at(u, T - 3.1 - 1.32 * k, 0), U, N, .86, **CUT) for k, t in enumerate(words)]
        # light from the steps: one narrow beam for each pillar, strong at its foot and gone at the architrave. The wings get what every monument
        # of this city gets at this hour: a lamp in the ground between two windows and the next, and a few on the lawn for what is high up. Gold
        # stone against a blue sky, two stops less of it under the cornice than at the ground, so that the evening has the top of the wall. Each one: where, how far out, how much light at how many metres, how far it leans back, how wide it opens
        yaw = float(np.arctan2(-N[0], -N[2])); beam = lambda u, y, d, e, r, lean, wide: S.lamps.append(["flood", *o.at(u, y, d).round(3).tolist(), yaw, e * 2.7, r, lean, wide])
        for x in (-8.7, -2.95, 2.95, 8.7): face = OUT if abs(x) > 5 else OUT - .07; beam(m + x, P0 + .06, face + .95, 2.2, 3, 16, 76); beam(m + x, P0 + .06, face + 1.1, 2.0, 5, 10, 46); beam(m + x, P0 + .06, face + 1.35, 1.9, 8, 7, 26)
        for u in (m + sg * (hw + .4 + k * 3.25) for sg in (-1, 1) for k in range(5)):
            if .6 < u < w - .6: S.parts.place("uplight", K.uplight, o.at(u, fl - .11, 1.42), float(np.arctan2(N[0], N[2])), 1, "#ffffff", .5); S.lit.append(["uplight", len(S.parts.items["uplight"]) - 1, 5.6, 4.4, 2.9]); beam(u, fl + .1, 1.2, 2.5, 3, 15, 62); beam(u, fl + .1, 1.7, 1.55, 6, 11, 42); beam(u, fl + .1, 2.3, .60, 10, 9, 28)
        for x in (-24, -14.5, -5, 5, 14.5, 24): beam(m + x, fl + .2, 13, .15, 18, 44, 70)
        for x in (-6, 0, 6): beam(m + x, fl + .2, 14, .20, 24, 33, 34)
    top(S, ch, poly, T + .1, rng)
