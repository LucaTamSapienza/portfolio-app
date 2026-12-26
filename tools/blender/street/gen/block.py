"""The council blocks at the edge of the city, for the few that whoever rides past really looks at: ten floors poured in 1965. Openings go into the wall, two columns
of balconies stand out of it with an awning on every other one, each let down as far as its owner likes, and at the foot there are a door, garages and cellar grilles.
Those further away stay as `far` paints them."""
import numpy as np
from .mesh import UP, v3, unit, hexrgb
from . import parts as K, potted
from .palazzo import Wall

H, FOOT, DEEP = 3.15, 3.6, 1.15                         # a storey, the ground floor, how far a balcony comes out
CONCRETE, SLAB = (.62, .57, .52), (.74, .71, .65)
AWNING = ["#6f8a62", "#b5713f", "#8a4538", "#c2a66a", "#7d8f9a", "#a9a08c"]
ROLLS = ["0", "0", "0", ".15", ".35", ".6", "1", ".6"]

def columns(n, seed):
    """What stands in each three metres of a side: b is a balcony, w a window, s the small one of a bathroom. Two columns of balconies, never at the corner, and a bathroom next to each stair."""
    if n < 5: return ["w", "s", "w", "w"][:n]
    a = 1 + seed % 2; c = n - 2 - (seed // 2) % 2; out = ["w"] * n; out[a] = "b"; out[c] = "b"; out[(a + c) // 2] = "s"; return out
def side(S, ch, a, U, w, N, tint, rng, floors, y0, cols, shut, iron, solid, plain, front, afar=False):
    o = Wall(S, ch, a, U, w, N, tint, .8, rng.uniform(0, 40, 2), 2.0); o.g0 = o.g1 = o.ground = y0 + .5; fl = y0 + .9; T = fl + FOOT + (floors - 1) * H; m = w / len(cols); W = "win_block_"
    o.levels = [fl + FOOT + (f - 1) * H for f in range(1, floors)]; way = int(np.argmax([c == "s" for c in cols]))
    for k, c in enumerate(cols):      # the ground floor: a door under the stair, garages, small windows with bars
        u = (k + .5) * m
        if k == way and not plain: o.hole(u, fl, 1.5, 2.3, .35); o.part("door_block", K.door(1.5, 2.3, "glass", .35), u, fl, 0, "#5b4a3c"); o.box(u, fl + 2.55, .5, 2.2, .14, 1.0, "cement", CONCRETE, bevel=0, dens=2, faces="lrfud"); o.box(u, fl - .22, .5, 2.0, .44, 1.0, "cement", CONCRETE, bevel=0, dens=2, faces="lrfu")
        elif rng.random() < .55: o.hole(u, fl - .3, 2.3, 2.3, .22); o.box(u, fl + .85, -.2, 2.3, 2.3, .04, "cement", rng.choice(["#7c8a7e", "#8f8b82", "#86705c", "#6f7c86"]), bevel=0, dens=2, faces="f")
        else: o.hole(u, fl + 1.3, 1.1, .75, .22); o.part(W + "low", K.window(1.1, .75, "plain", .22), u, fl + 1.3); o.part("grille_block", K.rail(1.1, .75, .13), u - .55, fl + 1.3, .02, "#3c3a36")
    for f in range(1, floors):
        y = fl + FOOT + (f - 1) * H
        for k, c in enumerate(cols):
            u = (k + .5) * m; r = str(rng.choice(ROLLS))
            if c == "s": o.hole(u, y + 1.45, .6, .85, .2); o.part(W + "s", K.window(.6, .85, "plain", .2), u, y + 1.45); continue
            if c == "w":
                o.hole(u, y + 1.0, 1.3, 1.45, .2); o.part(f"{W}{r}", K.window(1.3, 1.45, f"roll~:{r}"), u, y + 1.0, 0, shut); o.part("sill_1.3", K.sill(1.3), u, y + 1.0, 0, "#b3a998")
                if rng.random() < .17: o.hang("aircon", K.aircon, u + 1.05, y + .35)
                continue
            o.hole(u, y + .02, 1.5, 2.4, .2); o.part(f"{W}d{r}", K.window(1.5, 2.4, f"roll~:{r}"), u, y + .02, 0, shut); l = m - .1; o.slabs.append((u - l / 2, u + l / 2, y + .01))
            S.bag.box(ch, "cement", o.at(u, y - .055, DEEP / 2), U, UP, N, (l, .13, DEEP), bevel=0, tint=(*SLAB, .7), mask=(.6, 0, 1, 0), dens=2.5)
            if solid: S.bag.box(ch, "plaster", o.at(u, y + .47, DEEP - .05), U, UP, N, (l, .92, .1), tint=(*np.clip(front * rng.uniform(.92, 1.05), 0, 1), .8), mask=(.5, 0, .4, 0), dens=2, faces="udlrfb"); [S.bag.box(ch, "plaster", o.at(u + q * (l / 2 - .05), y + .47, DEEP / 2 - .05), U, UP, N, (.1, .92, DEEP - .1), tint=(*front, .8), mask=(.5, 0, .4, 0), dens=2, faces="lru") for q in (-1, 1)]
            else:
                for x, t, s_ in ((-l / 2, 0, l), (-l / 2 + .02, -np.pi / 2, DEEP - .05), (l / 2 - .02, -np.pi / 2, DEEP - .05)): z = round(s_, 1); S.parts.place(f"rail_block_{z}", K.rail(z, .98, .13), o.at(u + x, y, DEEP - .05 if t == 0 else .02), o.yaw + t, (s_ / z, 1, 1), iron, rng.random())
            solid and o.box(u, y + .955, DEEP - .05, l + .06, .05, .17, "cement", SLAB, bevel=0, dens=2, faces="fud")      # the coping that everybody leans on
            if rng.random() < .46: down = rng.uniform(.45, 1.5); o.part("awning", K.awning, u, y + 2.72, .02, str(rng.choice(AWNING)), (l / 3.1, down, rng.uniform(.62, .84)))
            if rng.random() < .22: rng.integers(1, 5); K.laundry(S, o.name, o.at, o.yaw, u, y + .92, DEEP + .02)
            if rng.random() < .4 and not afar: potted.put(S, o.at(u + rng.uniform(-1, 1), y + .01, DEEP - .32), rng.uniform(0, 6), rng.uniform(.8, 1.2), rng)
    o.settle(); o.skin(y0, fl + FOOT - .5, "plaster", np.array(tint) * (.72, .70, .70), cap=False); o.skin(fl + FOOT - .5, T, "plaster", foot=False)
    o.band(fl + FOOT - .56, [(0, 0), (.05, .01), (.05, .15), (0, .17)], mat="cement", col=CONCRETE, mask=(.4, 0, .2, 0), dens=2, mitre=(True, True)); o.band(T - .02, [(0, 0), (.16, .02), (.16, .45), (-.1, .47)], mat="cement", col=CONCRETE, mask=(.6, 0, .4, 0), dens=2, mitre=(True, True))
    return T
def block(S, cx, cz, U, W, w, d, y, floors, col, seed, eye):
    """`eye`: where the road is. The sides that look away from it keep their windows and lose the rest."""
    rng = np.random.default_rng(int(seed * 1e6)); c = v3(cx, 0, cz); ch = S.chunk([(cx, cz)]); shut = str(rng.choice(["#4f6a4c", "#8a4b38", "#a99a7e", "#5d5148"])); iron = "#4a4a44"; solid = rng.random() < .62; tint = tuple(np.clip(col, .05, .9)); T = y; lum = float((np.array(tint) ** 2.2) @ (.2126, .7152, .0722)); front = np.array(((.83, .78, .68), (.80, .77, .71))[int(seed * 7) % 2]) if lum < .34 else np.clip(np.array(((.52, .27, .20), (.46, .36, .28), (.42, .43, .40))[int(seed * 11) % 3]), 0, 1)      # pale on a dark wall or dark on a pale one: the balconies are what the architect of 1965 wanted seen
    for A, l, D, k in ((U, w, W, d), (-W, d, U, w), (-U, w, -W, d), (W, d, -U, w)):
        a = (c + D * k / 2 - A * l / 2)[[0, 2]]; N = D
        if np.cross(A, UP) @ N < 0: a = (c + D * k / 2 + A * l / 2)[[0, 2]]; A = -A
        n = max(2, round(l / 3)); see = any((v3(eye[0], 0, eye[1] - back) - (c + D * k / 2)) @ D > 0 for back in ((0, 80) if S.plan.name == "martes" else (0,)))      # from the point of the road next to it, and from the stretch before, where one looks at it for ten seconds
        if see: T = side(S, ch, a, A, l, N, tint, rng, floors, y, columns(n, int(rng.integers(4))), shut, iron, solid, False, front, np.hypot(cx - eye[0], cz - eye[1]) > 52)      # a geranium sixty metres away is a thousand triangles in one pixel
        else: S.bag.box("far", "far", c + UP * (y + (floors * H + 1) / 2) , U, UP, np.cross(U, UP), (w, floors * H + 1, d), tint=(*tint, float(seed)), mask=(0, .3, 0, 0), faces={(1, 1): "f", (1, 0): "b", (0, 1): "r", (0, 0): "l"}[(int(abs(D @ W) > .5), int(D @ (W if abs(D @ W) > .5 else U) > 0))], lm=False)
    top = y + .9 + FOOT + (floors - 1) * H + .42; S.bag.box(ch, "cement", v3(cx, top - .2, cz), U, UP, np.cross(U, UP), (w, .4, d), tint=(.52, .48, .43, .8), dens=1, faces="u")
    S.bag.box(ch, "plaster", v3(cx, top + 1.3, cz), U, UP, np.cross(U, UP), (round(w * .4), 2.6, d * .45), tint=(*np.array(tint) * .92, .8), dens=1, faces="lrfbu")
    for _ in range(int(rng.integers(5, 10))): S.parts.place("antenna_far", K.aerial, v3(cx, top + (2.6 if rng.random() < .3 else 0), cz) + U * rng.uniform(-.46, .46) * w * (1 if rng.random() < .7 else .3) + W * rng.uniform(-.42, .42) * d, rng.uniform(0, 6), rng.uniform(1.1, 1.8), "#ffffff", rng.random())
    for _ in range(int(rng.integers(1, 4))): S.parts.place("dish", K.dish, v3(cx, top + .2, cz) + U * rng.uniform(-.45, .45) * w + W * rng.uniform(-.4, .4) * d, 2.4 + rng.normal(0, .06), 1.1)
    return top
