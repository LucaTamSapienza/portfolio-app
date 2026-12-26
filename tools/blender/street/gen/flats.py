"""The palazzine of the sixties: ribbons of balcony, travertine at the foot, and windows with somebody behind them.
A window is what makes them true: the glass stands a hand inside the wall, the curtain another hand behind it, and nobody
leaves the roller shutter where the neighbour does."""
import numpy as np
from shapely.geometry import Polygon
from .mesh import UP, v3, unit, hexrgb
from . import parts as K, potted
from .audit import reach
from .borgata import shade
from .letters import write
from . import porch, skin

X, Y, Z = K.X, K.Y, K.Z
TRAVERTINE, CONCRETE = (.80, .75, .65), (.68, .56, .55)
EDGE = .30         # wall left at the two ends of a front, before the first bay
H, D = 3.2, 1.35           # a storey, and how far a balcony comes out
SHUT, PANE, CLOTH, DEEP = -.055, -.15, -.25, .30      # shutter, glass, curtain and end of the opening, from the face of the wall
SHUTTERS = ["#5f7f74", "#7d8f7c", "#b7ab8f", "#8a6a4a", "#c7bfae", "#6d7f86"]
FRAMES = {"w": "#cfcbc0", "b": "#5b4030", "a": "#8d8a82"}
# how far down the shutter is. `~` is one that hangs crooked, `^` one pushed out at the foot to let the air in, as only Rome does
ROLL, ROLL_ODDS = ["0", ".28", ".5", ".5~", ".78", "1", "^"], np.array([.27, .16, .13, .05, .12, .11, .16])
# what is behind: the dark of a room, a net curtain, two drapes half open, a sash left ajar
ROOM, ROOM_ODDS = ["dark", "net", "drapes", "ajar", "half"], np.array([.36, .21, .19, .10, .14])
# who is already home at sunset: a bedside lamp, the neon of a kitchen, the television
LAMPS = {"lamp": (1.0, .46, .15), "neon": (.80, .98, .84), "tv": (.26, .44, 1.0)}

def smooth(p, x, w, y, h, z, tint, rough, metal=0.0, lean=(0, 0), top=.62):
    """A plane as flat as glass (its uv never moves), darker under the lintel. `lean` tips what it mirrors: no two panes are parallel."""
    c = np.array(tint); P = [v3(x, y, z), v3(x + w, y, z), v3(x + w, y + h, z), v3(x, y + h, z)]
    p.b.add(p.n, "prop", P, unit(v3(lean[0], lean[1], 1)), [(0, 1, 2), (0, 2, 3)], (.3, .3), [(*c, .5), (*c, .5), (*(c * top), .5), (*(c * top), .5)], (rough, metal, 0, 0))
def mirror(p, x, w, y, h, z, rng): g = rng.uniform(.34, .47); smooth(p, x, w, y, h, z, (g, g * 1.02, g * 1.05), .05, .82, (rng.normal(0, .035), rng.normal(0, .02)), .8)
def cloth(p, x, w, y, h, z, rng, tint, folds=9.0, gloss=.13):
    """A curtain seen through glass: the folds are real, the shine is that of the pane in front of it."""
    n = max(4, int(w * folds * 1.6)); us = np.linspace(0, w, n + 1); ph = rng.uniform(0, 6); wave = np.sin(us * folds * 6.28 + ph + .7 * np.sin(us * 5 + ph)) + rng.normal(0, .25, n + 1); P, T, F = [], [], []; c = np.array(tint)
    for r, (v, k) in enumerate(((0, 1.0), (.72, .95), (1, .55))):
        for u, q in zip(us, wave): P.append(v3(x + u, y + v * h, z + .022 * q * (1.1 - .5 * v))); T.append((*np.clip(c * k * (.80 + .20 * q), .06, .92), .5))
        if r: F += [t for i in range(n) for a in [(r - 1) * (n + 1) + i] for t in ((a, a + 1, a + n + 2), (a, a + n + 2, a + n + 1))]
    p.b.add(p.n, "prop", P, unit(v3(rng.normal(0, .02), 0, 1)), F, (.3, .3), T, (gloss, 0, 0, 0))
def slats(p, w, y1, y0, z, skew=0.0, out=0.0, both=False, own=1, base=(1, 1, 1), pitch=.062, slip=None):
    """Roller shutter from y1 down to y0. `out` leans it away from the wall, `skew` is a strap that has slipped on one side, `slip` the one slat that has left its rail."""
    n = max(1, round((y1 - y0) / pitch)); d = v3(0, -np.cos(out), np.sin(out)) * (y1 - y0) / n; f = v3(0, np.sin(out), np.cos(out)); O = v3(0, y1, z); P, N, T, F = [], [], [], []
    for k in range(n):
        s = skew * min(1, (k + 1) / 3); b = len(P); g = (1.0, .86, .95, .80, 1.04, .91, .97)[(k * 5 + n) % 7] * (1.10 - .24 * (k / n) ** 2)      # sixty summers: the top keeps its paint under the lintel, the foot is dirty where hands and rain get
        for sx in (-1, 1):
            for e, m in ((0, 1.0), (1, .66)): P.append(O + d * (k + e) + X * sx * w / 2 + Y * sx * s + f * (.010 * (1 - e)) + ((Y * -.05 + f * .022) * (sx > 0) if k == slip else 0)); N.append(unit(f + Y * .30)); T.append((*(np.array(base) * m * g), .5))
        F += [(b + 1, b + 3, b + 2), (b + 1, b + 2, b)]
    p.b.add(p.n, "prop", P, N, F, (.3, .3), T, (.78, 0, own, .30))
    if both: p.b.add(p.n, "prop", P, -f, [t[::-1] for t in F], (.3, .3), [(*(np.array(base) * .55), .5)] * len(P), (.6, 0, own, .3))
    e = O + d * n; p.box((0, e[1] - .012, e[2] + .004), (w, .035, .022), rough=.72, tint=tuple(np.array(base) * .74), own=own, faces="fdu", rot=None if not skew else (unit(X + Y * skew * 2 / w), unit(Y - X * skew * 2 / w), Z))
def frame(p, w, h, c, z=PANE, cw=.055, middle=True):
    T = dict(tint=K.col(c), rough=.42, own=0, grime=.2)
    for x, f in ((-w / 2 + cw / 2, "fr"), (w / 2 - cw / 2, "fl")): p.box((x, h / 2, z), (cw, h, .05), faces=f, **T)
    p.box((0, cw / 2, z), (w - 2 * cw, cw, .05), faces="fu", **T); p.box((0, h - cw / 2, z), (w - 2 * cw, cw, .05), faces="fd", **T)
    if middle: p.box((0, h / 2, z + .008), (.075, h - 2 * cw, .055), faces="flr", **T)
def casing(p, w, h):
    """The rails the shutter runs in, and a sill of travertine a thumb thick that comes out of the wall."""
    for x, f in ((-w / 2 + .013, "fr"), (w / 2 - .013, "fl")): p.box((x, h / 2, SHUT + .004), (.026, h, .034), faces=f, rough=.5, tint=(.8, .8, .8), grime=.2)
def bays(w): n = max(2, round(w / 3.7)); m = (w - 2 * EDGE) / n; return [EDGE + (k + .5) * m for k in range(n)], m
def slab(w, french): return lambda p: p.box((0, -.028, -.05 if not french else -.12), (w + (.16 if not french else 0), .056, .25), rough=.8, faces="udlrf", grime=.6, tint=(1, 1, 1), mat="stone")
def trim(w, h):
    """A flat band of travertine round the opening."""
    def b(p):
        for x in (-1, 1): p.box((x * (w / 2 + .05), h / 2, .012), (.10, h, .05), rough=.85, grime=.5, mat="stone", faces="lrf")
        p.box((0, h + .05, .012), (w + .20, .10, .05), rough=.85, grime=.5, mat="stone", faces="lrfud")
    return b
def window(w, h, roll, room, fr, seed, bars=False):
    def b(p):
        rng = np.random.default_rng(seed * 101 + int(w * 100) + sum(map(ord, roll + room))); c = FRAMES[fr]; frame(p, w, h, c); casing(p, w, h); i = .055; hw = w / 2 - i - .037; hh = h - 2 * i; wool = K.hexrgb(rng.choice(["#c9c2b2", "#d6d1c6", "#bca98c", "#a8968a", "#9aa39a", "#b98d6a"])); net = K.hexrgb(rng.choice(["#cfcac0", "#c6c0b2", "#d8d5cc"]))
        L, R = -w / 2 + i, .037
        if room == "glow": p.quad((-w / 2 + i, i, PANE + .004), X, Y, w - 2 * i, hh, mat="glass", rough=.06)
        elif room == "dark": [mirror(p, x, hw, i, hh, PANE + .006, rng) for x in (L, R)]
        elif room == "net": cloth(p, -w / 2, w, 0, h, CLOTH, rng, net)
        elif room == "half": mirror(p, L, hw, i, hh, PANE + .006, rng); cloth(p, 0, w / 2, 0, h, CLOTH, rng, net)
        else:
            k = rng.uniform(.18, .36) * w; j = rng.uniform(.12, .30) * w; mirror(p, -w / 2, w, 0, h, CLOTH - .03, rng); cloth(p, -w / 2, k, 0, h, CLOTH, rng, wool, 13); cloth(p, w / 2 - j, j, 0, h, CLOTH, rng, wool, 13)
            if room == "ajar":      # one sash turned into the room: its edge, and a pane that mirrors another piece of sky
                U = unit(v3(.42, 0, -.9)); q = v3(-w / 2 + i, 0, PANE); M = np.cross(U, Y); T = dict(tint=K.col(c), rough=.42, own=0)
                for a in (.03, .30): p.box(q + U * a + Y * h / 2, (.05, hh, .045), rot=(U, Y, M), faces="lrfb", **T)
        if roll == "^": m = h * .60; slats(p, w - .04, h, m, SHUT); slats(p, w - .04, m, m - h * .52, SHUT + .012, 0, np.radians(33 + 7 * rng.random()), True); [p.tube([(x, m - .10, SHUT), (x, m - h * .40, SHUT + h * .27)], .008, 3, tint=(.35, .35, .34), own=0) for x in (-w / 2 + .05, w / 2 - .05)]
        elif float(roll.strip("~")) > 0: v = float(roll.strip("~")); n = round(h * v / .062); slats(p, w - .04, h, h * (1 - v) + (.02 if v == 1 else 0), SHUT, .035 if "~" in roll else 0, slip=int(n * .62) if "~" in roll else None)
        if bars: grating(p, w, h)
    return b
def grating(p, w, h):
    """Iron as thick as a finger, let into the wall, a hand out of it."""
    T = dict(rough=.6, grime=.7, tint=(.26, .27, .26), own=0)
    for y in (.10, h * .5, h - .10): p.box((0, y, .06), (w + .10, .035, .012), faces="fud", **T); [p.box((x * (w / 2 + .05), y, .02), (.012, .035, .09), faces="lr", **T) for x in (-1, 1)]
    for x in np.linspace(-w / 2 + .03, w / 2 - .03, max(5, int(w / .115))): p.box((x, h / 2, .068), (.017, h - .06, .017), faces="lrf", **T)
# ---- the office: its panes can be lit one by one (src/play/office.ts), so they are of the glass that knows how ----
def desk_window(w, h, blind, shelves):
    """Slats that are shut leave a finger of light in five: behind them the room is only a glow, and no lamp can be told apart."""
    def b(p):
        frame(p, w, h, "#c9c5ba"); n = int(h * blind / .055); y1 = h - .05 - n * .055; g = dict(mat="glass", rough=.05 if shelves else .06)
        if y1 > .10: p.quad((-w / 2 + .05, .05, PANE + .004), X, Y, w - .1, y1 - .05, **g)
        if n: p.quad((-w / 2 + .05, max(y1, .05), PANE + .004), X, Y, w - .1, h - .05 - max(y1, .05), metal=1, uv0=(0, max(y1 - .05, 0)), **g)
        P, N, T, F = [], [], [], []
        for k in range(n):
            y = h - .05 - k * .055; e = .034 if k % 9 == 4 else .046      # one in nine never closes well
            for sx in (-1, 1): P += [v3(sx * (w / 2 - .06), y, PANE + .034), v3(sx * (w / 2 - .06), y - e, PANE + .048)]; T += [(.62, .59, .53, .5), (.44, .42, .38, .5)]
            q = 4 * k; F += [(q + 1, q + 3, q + 2), (q + 1, q + 2, q)]
        if n: p.b.add(p.n, "prop", P, unit(v3(0, .35, 1)), F, (.3, .3), T, (.5, 0, 0, .25)); p.box((0, y1, PANE + .04), (w - .11, .025, .03), tint=(.6, .57, .51), own=0, faces="fdu")
    return b
def lit_window(w, h):
    """The one that is lit. Both sashes are open into the room: there is no glass between the street and its ceiling."""
    def b(p):
        frame(p, w, h, "#ddd8ca", middle=False); T = dict(tint=K.col("#ddd8ca"), rough=.38, own=0); rng = np.random.default_rng(12); casing(p, w, h); slats(p, w - .04, h, h - .19, SHUT, own=0, base=K.col(OFFICE_ROLL)[:3])
        cloth(p, -w / 2 + .05, .17, .07, h - .13, CLOTH + .05, rng, (.80, .76, .67), 22)      # linen, drawn to one side by whoever wants the evening in
        for s in (-1, 1):
            U = unit(v3(-s * .30, 0, -.95)); q = v3(s * (w / 2 - .06), 0, PANE); M = np.cross(U, Y)
            for a in (.03, w / 2 - .07): p.box(q + U * a + Y * h / 2, (.05, h - .12, .045), rot=(U, Y, M), faces="lrfb", **T)
            for y in (.09, h - .09): p.box(q + U * w / 4 + Y * y, (w / 2 - .06, .05, .045), rot=(U, Y, M), faces="udfb", **T)
    return b
# ---- at the foot ----
def hall(w, h):
    """The way in: brass and glass at the back of a porch, a lamp that is always on, a plate of bells without names."""
    def b(p):
        z = -.86; T = dict(tint=K.col("#7a6038"), rough=.35, metal=.55, own=0, grime=.3); p.quad((-w / 2 + .05, .05, z), X, Y, w - .1, h - .1, mat="glass", rough=.06, uv0=(.4, 0))
        for x in (-w / 2 + .04, -w * .17, w * .17, w / 2 - .04): p.box((x, h / 2, z + .02), (.07, h, .07), faces="lrf", **T)
        for y in (.06, 2.12, h - .04): p.box((0, y, z + .02), (w, .08, .06), faces="fud", **T)
        p.box((w * .13, 1.05, z + .10), (.035, .42, .035), tint=K.col("#b9965a"), rough=.25, metal=.9, own=0, faces="lrfud")
        p.box((-w / 2 + .012, 1.42, -.42), (.024, .44, .20), tint=K.col("#a89368"), rough=.3, metal=.8, own=0, faces="rudfb")
        for k in range(7):
            for q in (-.045, .045): p.box((-w / 2 + .028, 1.25 + k * .055, -.42 + q), (.010, .020, .030), tint=K.col("#e2dcc8"), rough=.4, own=0, faces="rud")
    return b
def garage(w, h):
    """An up-and-over door of pressed steel: ribs, a handle, a grille for the fumes."""
    def b(p):
        z = -.20; n = int(w / .13); s = (w - .1) / n; Q, N, F = [], [], []; prof = ((0, 0), (.62, 0), (.74, .02), (.90, .02))
        for k in range(n):
            for a, o in prof: x = -w / 2 + .05 + (k + a) * s; Q += [v3(x, .02, z + o), v3(x, h - .08, z + o)]; m = unit(v3({0: .5, .62: -.5, .74: -.5, .90: .5}[a], 0, 1)); N += [m, m]
        Q += [v3(w / 2 - .05, .02, z), v3(w / 2 - .05, h - .08, z)]; N += [Z, Z]; F = [t for i in range(len(Q) // 2 - 1) for t in ((2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1))]; p.b.add(p.n, "prop", Q, N, F, [(q[0], q[1]) for q in Q], (1, 1, 1, .5), (.5, .2, 1, .75))
        for x in (-w / 2 + .025, w / 2 - .025): p.box((x, h / 2, z + .03), (.05, h, .08), faces="lrf", tint=(.7, .7, .7))
        p.box((0, h - .04, z + .03), (w, .08, .08), faces="fd", tint=(.7, .7, .7)); p.box((0, .98, z + .05), (.16, .035, .04), tint=(.12, .12, .12), own=0, faces="lrfud"); [p.box((0, h - .34 + k * .035, z + .025), (.62, .016, .01), tint=(.05, .05, .05), own=0, faces="f") for k in range(4)]
    return b

def bin(p):
    """A wheeled bin for a whole staircase: the lid never shuts."""
    for y, w, d, h in ((.52, .50, .54, .86),): p.box((0, y, 0), (w, h, d), bevel=.03, rough=.55, grime=.8, faces="lrfb")
    p.box((0, .985, .01), (.56, .05, .62), rot=(unit(v3(1, 0, 0)), unit(v3(0, 1, -.10)), unit(v3(0, .10, 1))), bevel=.02, rough=.5, grime=.5, faces="lrfbud", tint=(.8, .8, .8)); p.box((0, .90, -.31), (.46, .035, .05), rough=.5, faces="lrfbu")
    for x in (-.22, .22): p.tube([(x - .03, .10, -.25), (x + .03, .10, -.25)], .10, 9, tint=(.03, .03, .03), rough=.8, own=0)
def fallen(p):
    """The pot that the wind took: on its side, broken at the lip, with its earth around it."""
    n = 9; c = col_ = K.col("#a65f42"); prof = ((0, .11), (.24, .155), (.29, .18), (.27, .15), (.06, .10)); P, F = [], []
    for z, r in prof: P += [v3(np.cos(a) * r, .165 + np.sin(a) * r, z - .14) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    for j in range(len(prof) - 1): F += [t for i in range(n) for a, b in [(j * n + i, j * n + (i + 1) % n)] for t in ((a, b, b + n), (a, b + n, a + n))]
    p.b.add(p.n, "prop", P, [unit(v3(q[0], q[1] - .165, .1)) for q in P], F, (.3, .3), c, (.9, 0, 0, .6)); rim = [v3(np.cos(a) * r * 1.0, .012, .34 + np.sin(a) * r * .8) for a, r in zip(np.linspace(0, 2 * np.pi, 11, endpoint=False), np.random.default_rng(4).uniform(.14, .30, 11))]
    p.b.add(p.n, "prop", [v3(0, .055, .30)] + rim, UP, [(0, (i + 1) % 11 + 1, i + 1) for i in range(11)], (.3, .3), (.10, .07, .05, .5), (.98, 0, 0, 0)); [p.box((x, .02, z), (.07, .012, .05), tint=c, own=0, rough=.9, faces="udlrfb") for x, z in ((.25, .22), (-.2, .43), (.16, .5))]
def pick(rng, names, odds, last): p = np.where(np.array(names) == last, odds * .15, odds); return str(rng.choice(names, p=p / p.sum()))
class Facade:
    """Puts windows on a wall and remembers what the last neighbour did."""
    def __init__(s, S, o, rng, roll, fr, trimmed, seen): s.S, s.o, s.rng, s.roll, s.fr, s.trim, s.seen, s.last = S, o, rng, roll, fr, trimmed, seen, ("", "")
    def put(s, u, y, w, h, bars=False):
        rng, o = s.rng, s.o; o.hole(u, y, w, h, DEEP); roll = pick(rng, ROLL, ROLL_ODDS, s.last[0]) if s.seen else ".5"; room = pick(rng, ROOM, ROOM_ODDS, s.last[1]); french = h > 2
        if french and roll == "^": roll = ".5"
        if bars and roll == "^": roll = "1"
        home = s.seen and roll in ("0", ".28", ".5") and rng.random() < .085; room = "glow" if home else "dark" if roll == "1" else room; s.last = (roll, room); v = 0 if home else int(rng.integers(3)); n = f"wz{'g' if bars else ''}_{w}x{h}_{roll}_{room}_{s.fr}{v}"
        o.part(n, window(w, h, roll, room, s.fr, v, bars), u, y, 0, s.roll); o.part(f"slab_{w}{french}", slab(w, french), u, y, 0, "#b8ae9b")
        if s.trim: o.part(f"trim_{w}x{h}", trim(w, h), u, y, 0, "#beb4a0")
        if home: k = rng.choice(list(LAMPS), p=[.62, .24, .14]); c = np.array(LAMPS[k]) * rng.uniform(.8, 1.25) * {"lamp": .95, "neon": .62, "tv": .50}[k]; s.S.lit.append([n, len(s.S.parts.items[n]) - 1, *c.round(3).tolist()])
        return room
OFFICE_ROLL = "#6f8272"
# The shutters nobody has touched since the office moved in: (storey from the one of the story, bay from its bay, door or window) -> how far down. Round the
# lit window there are three, at three heights, and one of them has a slat out of its rail
ROLLED = {(1, 0, 0): "^", (1, 1, 1): ".28", (0, 1, 0): ".5~", (-1, 0, 0): ".78", (-1, 1, 1): "0", (-1, 1, 0): "^", (0, -1, 1): ".28", (1, -1, 0): "1", (2, 1, 0): ".5", (2, 0, 0): ".78", (0, 2, 1): ".78", (1, 3, 0): ".5~", (-1, 3, 1): "1", (0, 3, 0): "^", (2, 3, 1): ".28", (-1, -2, 1): ".5", (1, -3, 1): ".78"}
def offices(S, o, rng, us, y, f, hero):
    """One storey of the office. The window named by `hero` is the lit one of the story."""
    last = None
    for k, u in enumerate(us):       # the bay next to it has no door, so no slab comes out to cover it from the street
        for du, w, h, dy in ((-.75, 1.1, 1.45, 1.0) if k == hero[1] + 1 else (-.75, 1.5, 2.4, .06), (.95, 1.1, 1.45, 1.0)):
            o.hole(u + du, y + dy, w, h, DEEP); one = hero == (f, k) and h < 2; blind = 0 if one else float(rng.choice([q for q in (0, .22, .45, .7, 1.0) if q != last])); last = blind; o.part(f"slab_{w}{h > 2}", slab(w, h > 2), u + du, y + dy, 0, "#b8ae9b")
            own = ROLLED.get((f - hero[0], k - hero[1], int(h > 2)))
            if own is not None and not one:      # behind a shutter half down there is a room like any other: a curtain, two drapes, the dark
                room = "dark" if own == "1" else ("net", "dark", "drapes", "half")[(f * 3 + k) % 4]; o.part(f"office_wr_{w}_{own}_{room}", window(w, h, own, room, "a", (f + k) % 3), u + du, y + dy, 0, OFFICE_ROLL, seed=.35 + .1 * (k % 3)); continue
            if one: n = "office_window"; o.part(n, lit_window(w, h), u + du, y + dy); o.part("office_trim", trim(w, h), u + du, y + dy, 0, "#d8cfba"); S.anchors["office_lit"] = [round(float(q), 3) for q in o.at(u + du, y + dy + h / 2)]
            elif rng.random() < .30:      # a room nobody lights tonight
                v = int(rng.integers(3)); room = str(rng.choice(["dark", "drapes", "half"])); o.part(f"office_wz_{w}_{room}{v}", window(w, h, "0", room, "a", v), u + du, y + dy, 0, "#b9b5aa"); continue
            else: sh = bool(rng.random() < .2); n = f"office_wp_{w}_{blind}{'s' if sh else ''}"; o.part(n, desk_window(w, h, blind, sh), u + du, y + dy)
            S.anchors.setdefault("office", []).append([n, len(S.parts.items[n]) - 1, f, *map(lambda q: round(float(q), 2), o.at(u + du, y + dy + h / 2))])

def late(S, rng):
    """Who else is still at a desk: five rooms, far from each other and dimmer than the one of the story. A blind, a neon, a screen."""
    hero = np.array(S.anchors["office_lit"]); done = [hero]; dim = [(1.0, .56, .22), (.58, .64, .55), (.80, .47, .19), (.36, .50, .82), (.70, .43, .20)]
    for q in rng.permutation(len(S.anchors["office"])):
        n, i, _, *at = S.anchors["office"][q]; at = np.array(at)
        if n == "office_window" or not dim or min(np.linalg.norm(at - d) for d in done) < 4.6: continue
        S.lit.append([n, i, *dim.pop(0)]); done.append(at)
def cooler(p):
    """The box of the air conditioner standing on a balcony: its pipe goes into the wall behind, not through the floor."""
    tube = p.tube; p.tube = lambda path, *a, **k: None if len(path) == 4 else tube(path, *a, **k); K.aircon(p); p.tube = tube
def uses(b, n): di = n // 2; return [("hall" if k == di else "shop" if b.get("shop") and k == 1 else "garage" if k in ((0, n - 1) if b.get("shop") else (0, 1)) and di > 1 else "window") for k in range(n)]
def garages(b):
    """Where the garages of a building are, on the plan."""
    p, q = (np.array(x, float) for x in b["poly"][:2]); c = np.mean(b["poly"], 0); w = np.linalg.norm(q - p); us, _ = bays(w); n = len(us); U = (q - p) / w; N = np.array([-U[1], U[0]]); N = N if (p - c) @ N > 0 else -N; p = p if np.cross([U[0], 0, U[1]], [0, 1, 0]) @ [N[0], 0, N[1]] > 0 else q; U = U if p is not q else -U
    return [p + U * us[k] for k, x in enumerate(uses(b, n)) if x == "garage"]
def foot(S, o, F, rng, us, m, fl, b):
    """The ground floor, bay by bay: the way in, a garage or two, a shop that shut years ago, the caretaker behind his bars."""
    shop = b.get("shop"); bins = True
    for u, kind in zip(us, uses(b, len(us))):
        if kind == "hall":
            w, h = 2.3, 2.62; o.hole(u, fl, w, h, .9); o.part("door_hall", hall(w, h), u, fl); S.lit.append(["door_hall", len(S.parts.items["door_hall"]) - 1, .78, .50, .24]); o.box(u, fl + 2.80, .62, 3.2, .16, 1.3, "cement", CONCRETE, mask=(.5, 0, .7, 0), bevel=.015); o.box(u, fl - .10, .42, 2.9, .17, .95, "sill", "#b8ae9b", age=.8, mask=(0, .4, 0, 0))
            for x in (-1.32, 1.32): o.box(u + x, fl + 1.30, .02, .30, 2.6, .09, "slab", (.62, .55, .46), age=.6, bevel=.006, mask=(0, .4, .2, 0), faces="flr")
        elif kind == "garage": o.hole(u, fl - .06, 2.5, 2.25, .24); o.part("wgarage", garage(2.5, 2.25), u, fl - .06, 0, rng.choice(["#5e6f62", "#8b8778", "#6b4a3a"]))
        elif kind == "shop":
            w, h = 2.7, 2.34; o.hole(u, fl - .06, w, h, .34); o.part("shop_shut", K.shop(w, h, "shut"), u, fl - .06, 0, "#7d8078"); o.box(u, fl + 2.66, .10, 3.52, .66, .16, "sill", "#1d3a30", .3, bevel=.008, dens=6, mask=(.1, 0, .1, 0), faces="lrfud"); write(S.bag, o.ch, shop, o.at(u, fl + 2.66, .18), o.U, o.N, .36, deep=.03, off=0, tint=(.95, .91, .80, .5), mask=(.6, 0, 0, .12), thick=.15, gap=.33); S.decal(9, o.at(u - .35, fl + 1.2, -.235), o.U, UP, 1.5, 1.2)
        else:
            for x in (-.85, .85): F.put(u + x, fl + 1.05, 1.1, 1.35, bars=True)
            stand = lambda x, q: (lambda p: v3(p[0], S.top(p[[0, 2]]), p[2]))(o.at(x, 0, q))
            if bins:
                # the light of a piece is measured a hand in front of it, and a bin is deeper than that: read from inside they were one black block
                for i, c in enumerate(("#8d8f8a", "#8c6b48", "#557ea6", "#6f8f62")[:3 + int(rng.integers(2))]): S.parts.place("wheelie", bin, stand(u - 1.35 + i * .76, .44 + rng.uniform(0, .16)), o.yaw + rng.normal(0, .16), 1, c, rng.random(), v3(np.sin(o.yaw), 0, np.cos(o.yaw)) * .6 + UP * .8)
                S.parts.place("pot_fallen", fallen, stand(u + 1.35, .9), 2.2, 1.15, "#ffffff", .5); bins = False
def crown(S, ch, poly, y, rng):
    """A forest of aerials on the edge of the terrace: every flat had its own, and nobody has ever taken one down."""
    c = poly.mean(0)
    for _ in range(int(rng.integers(13, 20))): i = 0 if rng.random() < .75 else int(rng.integers(4)); q = poly[i] + (poly[(i + 1) % 4] - poly[i]) * rng.uniform(.04, .96); q = q + (c - q) * rng.uniform(.03, .20); S.parts.place("antenna", K.antenna, v3(q[0], y, q[1]), rng.uniform(0, 6), rng.uniform(.8, 1.7))
    for _ in range(int(rng.integers(3, 6))): q = poly[0] + (poly[1] - poly[0]) * rng.uniform(.05, .95); q = q + (c - q) * rng.uniform(.03, .10); S.parts.place("dish", K.dish, v3(q[0], y + .55, q[1]), 2.4 + rng.normal(0, .12), rng.uniform(.8, 1.1))

def palazzina(S, b):
    from .palazzo import COLORS, Wall, sides, top, shown
    rng = np.random.default_rng(7000 + b["seed"] * 13 + sum(map(ord, b["id"]))); S.rng = rng; poly, W = sides(S, b); ch = S.chunk(b["poly"], 40); n = b["floors"]; fl = max(float(S.plan.y(*p)) for p in poly) + .1; T = fl + n * H; tint = np.array(shade(COLORS[b.get("color", "cream")], rng, .04)); tint = tuple(tint * .76 + tint.mean() * np.array([1.02, 1, .97]) * .24); age = float(np.clip(rng.beta(2, 3), .1, .7)); pil = b.get("pilotis"); office = b["id"] == "office"
    brick, solid, trimmed = rng.random() < .35, rng.random() < .5 and not office, rng.random() < .6; iron = rng.choice(["#5d6660", "#d3cfc4", "#3c4a3e", "#7c8078"]); roll = SHUTTERS[b["seed"] % len(SHUTTERS)]; fr = rng.choice(list(FRAMES)); awn = rng.choice(["#3f6b4e", "#b5612f", "#c9a24a", "#4d6f86"]); bal = (.74, .71, .66) if rng.random() < .6 else tint; back = 5.2 if pil else 0
    for i, a, U, w, N, kind, by in W:
        front = kind == "front"; o = Wall(S, ch, a, U, w, N, tint, age, rng.uniform(0, 40, 2), 7 if front else 4 if kind == "side" else 2.5); y0 = min(o.g0, o.g1) - .4; us, m = bays(w); nb = len(us); o.levels = [fl + f * H for f in range(1, n)] if front else []; F = Facade(S, o, rng, roll, fr, trimmed, kind != "back" or shown(S, b, a, U, w, N)); di = nb // 2
        if kind == "party":
            if T + .5 > by + .2: o.skin(by - .3, T + .5, foot=False)
            continue
        if front and pil:       # open ground floor on square pillars, the glass door set back in the shade.
            r = Wall(S, ch, a - N[[0, 2]] * back, U, w, N, TRAVERTINE, age, o.uvo, 5); r.hole(us[di], fl, 2.4, 2.6, .9); r.part("door_hall", hall(2.4, 2.6), us[di], fl); S.lit.append(["door_hall", len(S.parts.items["door_hall"]) - 1, .9, .58, .28]); r.skin(y0, fl + H - .3, "slab", TRAVERTINE, foot=True); S.bag.quad(ch, "cement", o.at(0, fl + H - .3, -back), U, N, w, back, tint=(*CONCRETE, .4), dens=4); S.bag.quad(ch, "cement", o.at(0, fl, .0), U, -N, w, back, tint=(.50, .46, .44, .7), dens=5); S.bag.quad(ch, "slab", o.at(0, y0, 0), U, UP, w, fl - y0, tint=(*(np.array(TRAVERTINE) * .86), .8), mask=lambda u, v: (.1, .75 if v < .1 else .3, 0, 0), dens=5)
            for k in range(nb + 1): u = np.clip(EDGE + k * m, .3, w - .3); o.box(u, fl + (H - .3) / 2, -.3, .5, H - .3, .5, "slab", TRAVERTINE, bevel=.01, mask=(0, 0, 0, 0), dens=6, faces="fblr"); o.box(u, fl + .08, -.3, .54, .18, .54, "slab", np.array(TRAVERTINE) * .66, bevel=.008, mask=(0, .5, 0, 0), dens=6, faces="fblru")      # no soot in the mask: it is for what stands under a cornice
            legs = [float(np.clip(EDGE + k * m, .3, w - .3)) for k in range(nb + 1)]; o.voids += [(p + .29, q - .29, y0, fl + H - .3) for p, q in zip(legs, legs[1:])]      # between two pillars nothing hangs and nobody writes: it would float in the air
            if office: porch.entry(S, o, r, us[di], fl, back, H - .3, legs)
        elif front: foot(S, o, F, rng, us, m, fl, b)
        void = None      # under the first floor of a house on pillars there is no wall: the corner is open too, and nothing hangs there
        if pil and not front:
            q, Nf = next((q[1], q[4][[0, 2]]) for q in W if q[5] == "front"); far = [abs(float((e - q) @ Nf)) for e in (a, a + U[[0, 2]] * w)]; void = None if min(far) > 1 else (0.0, back) if far[0] < far[1] else (w - back, w); void and o.voids.append((*void, y0, fl + H - .3))      # a back that meets the front is open at that end too
        turn = None if front or not F.seen else flank(S, b, o, F, us, m, fl, n, void, i, dict(iron=iron, awn=awn, tint=OCHRE if office else tuple(np.clip(np.array(bal) * .55 + np.array(tint) * .45, 0, .85)) if not brick else None))
        for f in range(0 if not front else 1, n if turn is None else 0):
            y = fl + f * H
            if front and office: offices(S, o, rng, us, y, f, (2, (nb - 1) // 2)); f == n - 1 and late(S, rng); continue
            for k, u in enumerate(us):
                if front: F.put(u - .75, y + .06, 1.5, 2.4); F.put(u + .95, y + 1.0, 1.1, 1.45); continue
                if void and f == 0 and void[0] - .3 < u + .65 and u - .65 < void[1] + .3: continue
                F.put(u, y + 1.0, 1.1, 1.45, bars=f == 0 and kind != "back")
        gy = fl + H - .3; low = (front or kind == "side") and not pil
        if low: o.skin(y0, gy, "slab", TRAVERTINE, cap=False)
        if front and office: faded(S, o, rng, us, gy, T, fl)
        if void: x0, x1 = (void[1], w) if void[0] == 0 else (0.0, void[0]); o.skin(y0, gy, "plaster", cap=False, u0=x0, u1=x1)
        if turn is not None and not (brick and kind != "back"): painted(o, turn, gy if low or void else y0, T, not low, 300 + 17 * b["seed"] + i)
        else: (front and office) or o.skin(gy if low or void or (pil and front) else y0, T, "brick" if brick and kind != "back" else "plaster", (.95, .93, .9) if brick and kind != "back" else None, foot=not low)
        if office and void and N[2] < -.5: porch.plate(S, "rich_" + ch, o, (void[0] + 2.05) if void[0] == 0 else (void[1] - 2.05), gy + .30 + .50)
        for f in range(1, n + 1): (kind != "back" or turn is not None) and o.band(fl + f * H - .3, [(0, 0), (.03, .0), (.03, .26), (0, .27)], mat="cement", col=(.71, .595, .58), mask=(.4, 0, .2, 0), dens=4)
        if front: [balcony(S, o, fl + f * H, us, m, rng, solid, bal, age, iron, awn, office, f) for f in range(1, n)]
        if kind != "back":
            u = w - .18; y = gy + .05 if void and void[0] < u < void[1] else o.g0 + .1
            while y < T - .4: l = min(3.0, T - .3 - y); o.part(f"pipe_{l:.1f}", K.pipe(round(l, 1)), u, y, .02, "#8a7a66"); y += l
            S.tags(o, fl, w, [h for h in o.holes if h[2] < fl + 2] + [(*v, 0) for v in o.voids], rng, .25)
        o.band(T - .02, [(0, 0), (.12, .02), (.12, .5), (-.1, .52)] if office else [(0, 0), (.08, .02), (.10, .13), (.38, .17), (.38, .50), (-.1, .52)], mat="cement", col=(.71, .595, .58), mask=(.5, 0, .3, 0), dens=4)
    top(S, ch, poly, T + .1, rng); crown(S, ch, poly, T + .4, rng); c = poly.mean(0); ax = unit(v3(poly[1][0] - poly[0][0], 0, poly[1][1] - poly[0][1])); S.bag.box(ch, "plaster", v3(c[0], T + 1.6, c[1]), ax, UP, np.cross(ax, UP), (np.linalg.norm(poly[1] - poly[0]) * .55, 3.0, np.linalg.norm(poly[2] - poly[1]) * .5), tint=(*tint, .3), dens=2, faces="lrfbu")

OCHRE = (.77, .655, .525)
def flank(S, b, o, F, us, m, fl, n, void, i, look):
    """The end of a house, when one sees it. It used to be the same window forty times. On the drawings there was a kitchen with its balcony, a bathroom and
    a bedroom, one above the other, so there are three columns here, each with its own opening; the windows are the ones of the front, no new kinds but the small one."""
    from .palazzo import room
    rng = np.random.default_rng([b["seed"], i, 1963]); k_ = len(us); o.levels = [fl + f * H for f in range(1, n)]; mid = [k for k in range(k_) if (k_ < 3 or 0 < k < k_ - 1) and room(S, b, o, us[k])]; cook = int(rng.choice(mid)) if mid else -1; rest = [k for k in range(k_) if k != cook]; bath = int(rng.choice(rest)) if k_ > 2 else -1; wide = 2.7
    for f in range(n):
        y = fl + f * H
        for k, u in enumerate(us):
            if void and f == 0 and void[0] - .3 < u + .65 and u - .65 < void[1] + .3: continue
            if k == bath: o.hole(u, y + 1.45, .6, .9, .22); o.part("wz_bath", K.window(.6, .9, "plain", .22), u, y + 1.45, 0, F.roll); o.part("sill_0.6", K.sill(.6), u, y + 1.45, 0, "#b8ae9b"); continue
            if k != cook or not f: F.put(u, y + 1.0, 1.1, 1.45, bars=f == 0); f and rng.random() < .13 and o.hang("aircon", K.aircon, u + 1.15, y + .45); continue
            F.put(u - .1, y + .06, 1.5, 2.4); o.slabs.append((u - wide / 2, u + wide / 2, y + .01)); S.bag.box(o.ch, "cement", o.at(u, y - .08, D / 2 - .06), o.U, UP, o.N, (wide, .17, D - .12), bevel=.012, tint=(*CONCRETE, .6), mask=(.6, 0, 1, 0), dens=6)
            S.parts.place("rail_2.7", K.rail(2.7, 1.0, .12), o.at(u - wide / 2, y, D - .17), o.yaw, 1, look["iron"], rng.random())
            for x in (u - wide / 2 + .02, u + wide / 2 - .02): S.parts.place("rail_1.3", K.rail(1.3, 1.0, .12), o.at(x, y, D - .17), o.yaw + np.pi / 2, ((D - .17) / 1.3, 1, 1), look["iron"], rng.random())
            if rng.random() < .4: o.part("awning", K.awning, u, y + 2.72, .02, look["awn"], (wide / 3.1, rng.uniform(.6, 1.2), rng.uniform(.6, .75)))
            elif rng.random() < .4: K.laundry(S, o.name, o.at, o.yaw, u, y + 1.0, D - .1)
    return (us[cook] - m / 2 + .05, us[cook] + m / 2 - .05, look["tint"]) if cook >= 0 and look["tint"] is not None else (0.0, 0.0, o.tint)
def painted(o, turn, y0, T, foot, seed):
    """That wall in its two paints, as on the front, with sixty years of rain under the sills."""
    rng = np.random.default_rng(seed); a, b, light = turn; D_ = skin.Damp(seed, .5 if foot else .0, .3 if foot else .0, .5, True, slow=.36, dark=.3 if foot else 0); D_.splash = (.40, .3 if foot else .0)
    for h in o.holes:
        if h[2] > y0 + .3 and h[3] - h[2] < 2:
            for q in (h[0] - .02, h[1] + .02): rng.random() < .75 and D_.run(q, h[2] - .05, rng.uniform(.5, 1.7), rng.uniform(.05, .11), rng.uniform(.25, .5))
    for _ in range(3): D_.run(rng.uniform(.4, o.w - .4), T - .05, rng.uniform(1.2, 3.4), rng.uniform(.14, .30), rng.uniform(.25, .42))
    for x0, x1, tint in ((0.0, a, o.tint), (a, b, light), (b, o.w, o.tint)):
        if x1 - x0 > .05: skin.wall(o, y0, T, "plaster", tint, damp=D_, fine=T - .1, step=1.7, u0=x0, u1=x1, eaves=True, foot=0)
def faded(S, o, rng, us, y0, T, fl):
    """The front of the office: two paints, as the sixties wanted, the deep one on the parts that stand alone and a lighter one behind the balconies. Then
    sixty years of rain: under every sill, at the ends of the slabs, and along the gutter that leaks where the two paints meet."""
    w, k = o.w, (len(us) - 1) // 2; a, b = us[0] - 1.84, us[k] + .34; c, d = us[k + 2] - 1.84, w - .34; D_ = skin.Damp(118, .0, .0, .5, True, slow=.36, dark=0); D_.splash = .40, .0; pipe = c - .09
    for h in o.holes:
        if h[2] > y0:
            for q in (h[0] + .01, h[1] - .01): rng.random() < (.8 if h[3] - h[2] < 2 else .0) and D_.run(q, h[2] - .05, rng.uniform(.5, 1.5), rng.uniform(.05, .10), rng.uniform(.25, .5))
    for f in range(1, 5):
        for q in (b + .07, c - .05): D_.run(q, fl + f * H - .16, rng.uniform(.8, 2.0), .09, rng.uniform(.3, .5))
    D_.run(pipe, T - .05, 5.4, .22, .52).run(pipe + .02, fl + 2 * H + 1.7, 2.6, .12, .45, 1); D_.run(b + 1.0, T - .05, 2.2, .20, .32); D_.run(us[0] + 3.1, T - .05, 1.7, .26, .34); D_.run(us[-1] - 2.2, T - .05, 2.4, .20, .38)
    for x0, x1, tint in ((0.0, a, o.tint), (a, b, OCHRE), (b, c, o.tint), (c, d, OCHRE), (d, w, o.tint)): skin.wall(o, y0, T, "plaster", tint, damp=D_ if x1 - x0 > 1 else None, fine=T - .1, step=.85, u0=x0, u1=x1, eaves=True, foot=0)
    # As far as the band of the first floor, then into the pillar, as in many houses of these years. Down the face of the pillar it threw a wide soft shadow on it, blue as the sky, and that was the stain nobody could explain
    y = fl + H + .10; o.box(pipe, fl + H + .05, .07, .15, .13, .15, "cement", "#6f5e4b", bevel=.012, dens=6); o.inlets.append((pipe, y))
    while y < T - .4: l = min(3.0, T - .3 - y); o.part(f"pipe_{l:.1f}", K.pipe(round(l, 1)), pipe, y, .02, "#7d6a55"); y += l

def balcony(S, o, y, us, m, rng, solid, bal, age, iron, awn, office, f=1):
    """One ribbon along the storey, or two that stop between a door and the next. A slab is cast for the doors: it starts a forearm before the first and ends as much after the last."""
    ch, U, N, w = o.ch, o.U, o.N, o.w; doors = [(u - 1.5, u) for u in us]; past = .34; k = (len(us) - 1) // 2 if office else max(0, round(len(us) * .5) - 1)
    ends = (doors[0][0] - past, min(us[-1] + 1.5 + past, w - .12)); seg = [ends] if rng.random() < .6 and not office else [(ends[0], doors[k][1] + past), (doors[k + (2 if office else 1)][0] - past, ends[1])]
    for u0, u1 in seg:
        l = u1 - u0; o.slabs.append((u0, u1, y + .01)); S.bag.box(ch, "cement", o.at((u0 + u1) / 2, y - .08, D / 2), U, UP, N, (l, .18, D), bevel=.012, tint=(*CONCRETE, .6), mask=(.6, 0, 1, 0), dens=7)
        if solid:
            S.bag.box(ch, "plaster", o.at((u0 + u1) / 2, y + .4, D - .05), U, UP, N, (l, .8, .1), bevel=.012, tint=(*bal, age), mask=(.55, 0, .5, 0), dens=7, uv0=o.uvo); S.bag.tube(ch, "prop", [o.at(u0, y + 1.0, D - .05), o.at(u1, y + 1.0, D - .05)], .022, 6, tint=hexrgb(iron), mask=(.5, .2, 0, .4))
            for x in (u0 + .05, u1 - .05): S.bag.box(ch, "plaster", o.at(x, y + .4, D / 2), U, UP, N, (.1, .8, D), bevel=.012, tint=(*bal, age), mask=(.55, 0, .5, 0), dens=6, uv0=o.uvo)
        else:
            q_ = max(1, round(l / 2.2)); r = round(l / q_, 1)
            for q in range(q_): S.parts.place(f"rail_{r}", K.rail(r, 1.0, .12), o.at(u0 + q * l / q_, y, D - .05), o.yaw, (l / q_ / r, 1, 1), iron, rng.random())
            for x in (u0 + .02, u1 - .02): S.parts.place("rail_1.3", K.rail(1.3, 1.0, .12), o.at(x, y, D - .05), o.yaw + np.pi / 2, 1, iron, rng.random())
        if office: continue
        for k_, u in enumerate(us):
            if not u0 < u < u1: continue
            whole = u0 + .05 < u - 1.55 and u + 1.55 < u1 - .05; win = u + 1.5 < u1      # is the window of this bay on the balcony too?
            if win and rng.random() < .15: S.parts.place("aircon_floor", cooler, o.at(u + 1.0, y + .02, .12), o.yaw, 1, "#ffffff", rng.random())      # under the window, never in front of a door
            if k_ and u - m / 2 > u0 + .3 and rng.random() < .22: S.bag.box(ch, "cement", o.at((us[k_ - 1] + 1.5 + u - 1.5) / 2, y + 1.0, D * .5), U, UP, N, (.06, 1.9, D - .1), tint=(.60, .555, .535, .7), mask=(.3, .3, .3, 0), dens=4, faces="lrfu")      # where one flat ends and the next begins
            if whole and rng.random() < .46: o.part("awning", K.awning, u, y + 2.75, .02, awn, scale=(1, 1, 1))
            if whole and rng.random() < .25: rng.integers(1, 5); K.laundry(S, o.name, o.at, o.yaw, u, y + .95, D + .02, None if solid else y)
            for _ in range(rng.integers(0, 3)):
                x = u + rng.uniform(-1.6, 1.6)
                if not u0 + .2 < x < u1 - .2: continue
                p = o.at(x, y + .01, D - .3)
                if rng.random() < .2: continue
                turn, big = o.yaw + rng.uniform(0, 6), rng.uniform(.8, 1.3); np.hypot(*(np.array([q[:2] for q in S.plan.d["route"]]) - p[[0, 2]]).T).min() < 32 and potted.put(S, p, turn, big, rng)      # a geranium behind another house is a thousand triangles that nobody meets
    if office: porch.lived(S, o, y, f, us, seg, D, {"cooler": cooler}, awn)
