"""The street container of Rome: ribbed plastic tub, a lid that never closes, zinc arms for the truck, a bar to open it with the foot.
The plastic is painted neutral and tinted by the material: green or grey from the same file."""
import math
import numpy as np
from shapes import *

H0, H1 = .16, 1.10                                                                       # the tub, from its feet to the rim


def rect(hw, z0, z1, r, y, n=4):
    """Rounded rectangle at height y, from the back z0 to the front z1."""
    P = []; c = [(hw - r, z1 - r, 0), (-(hw - r), z1 - r, 90), (-(hw - r), z0 + r, 180), (hw - r, z0 + r, 270)]
    for x, z, a0 in c:
        for t in np.linspace(0, 90, n + 1):
            a = math.radians(a0 + t); P.append((x + r * math.cos(a), y, z + r * math.sin(a)))
    return P


def dumpster(L):
    far = L > 0; res = []; rng = np.random.default_rng(11)
    wide = lambda y: np.interp(y, [H0, H0 + .10, H1], [.760, .800, .885]); front = lambda y: np.interp(y, [H0, H0 + .10, .55, H1], [.415, .455, .515, .555]); back = lambda y: np.interp(y, [H0, H1], [-.42, -.50])
    ys = [H0, H1] if far else [H0, H0 + .03, H0 + .10, .42, .435, .455, .47, .70, .715, .735, .75, .94, H1]
    step = lambda y: 0 if far else -.012 * ((.43 < y < .46) or (.71 < y < .74))          # two grooves around the tub
    res += sweep([rect(wide(y) + step(y), back(y) - step(y), front(y) + step(y) + (0 if far else .012 * math.sin(math.pi * (y - H0) / (H1 - H0))), .03 if far else .075, y, 1 if far else 4) for y in ys], "shell", (True, far))
    # lid: seen from the side it is a hump, higher at the back, with a rolled lip in front
    lidp = [(.600, 1.135), (.585, 1.20), (.545, 1.36), (.47, 1.49), (.34, 1.575), (.15, 1.605), (-.10, 1.60), (-.36, 1.565), (-.50, 1.49), (-.535, 1.30), (-.53, 1.13)]
    prof = np.array(lidp[::3] + [lidp[-1]]) if far else np.array(lidp); xs = np.array([-.9, .9]) if far else np.array([-.900, -.885, -.60, -.57, -.30, 0, .30, .57, .60, .885, .900]); m = prof.mean(0)
    def hump(i, j):
        x = xs[j]; z, y = prof[i]; k = abs(x) / .9; s = 1 - (.03 if k > .995 and not far else 0); sag = 0 if far else -.022 * math.exp(-((x + .12) / .33) ** 2) * max(0, (y - 1.3) / .3); rib = .010 * (abs(abs(x) - .45) < .16) * (.2 < i / len(prof) < .8); return (x, m[1] + (y - m[1]) * s + sag + rib, m[0] + (z - m[0]) * s)
    P = np.array([[hump(i, j) for j in range(len(xs))] for i in range(len(prof))]); c = skin(P, "shell"); s = np.sign(((c.P - (0, m[1], m[0])) * c.N).sum()); res.append(Chunk(c.P, c.N * s, c.F, c.UV, "shell"))
    for j, d in ((0, -1), (-1, 1)):
        res += lid(P[:, j], "shell", (d, 0, 0))
    if far:
        res += slab((1.80, .05, .05), "black", (0, 1.115, .57)) + [c for d in (-1, 1) for c in slab((.03, 1.36, .13), "zinc", (d * .925, .93, -.05), R=rot("x", 4))] + slab((1.70, .03, .03), "zinc", (0, .30, .545)) + slab((1.3, .16, .6), "black", (0, .08, 0), skip=("+y", "-y"))
        return res, {}
    lip = [(x, 1.128 - .012 * math.exp(-((x - .15) / .4) ** 2), .598 + .006 * math.sin(x * 4)) for x in np.linspace(-.905, .905, 9)]; res += bar(lip, .031, "shell", n=9, ds=.12) + bar([(x, y - .048, z - .010) for x, y, z in lip], .015, "black", n=6, ds=.2)
    res += sweep([rect(.905, -.515, .572, .07, y) for y in (1.055, 1.062, 1.092, 1.099)], "shell", (True, True))
    # what the truck grabs: a zinc plate on each side with two pins, and the frame around the lid
    for d in (-1, 1):
        arm = poly_r([(-.02, .30, .02), (.11, .30, .02), (.12, 1.02, .03), (.05, 1.30, .05), (-.02, 1.66, .02), (-.09, 1.66, .02), (-.06, 1.02, .03)]); x = d * .925; res += K.extrude(arm, x - .009, x + .009, "zinc", r=.0, r0=.0, ds=.08)
        for y, z, r in ((1.02, .03, .024), (1.60, -.05, .017)):
            res += turn([(r, 0), (r, .095, .003), (r * .4, .097), (0, .097)], "zinc", 9, axis=(d, 0, 0), c=(x, y, z)) + turn([(r * 1.9, .008), (r * 1.9, .016, .002), (r, .017)], "zinc", 9, axis=(d, 0, 0), c=(x, y, z))
        for y, z in ((.40, .045), (.62, .045), (.84, .045)):
            res += nut((x + d * .009, y, z), (d, 0, 0), .0105)
        res += slab((.05, .05, .10), "zinc", (d * .895, .42, .045)) + slab((.05, .05, .10), "zinc", (d * .905, .98, .02))
    res += slab((1.86, .022, .040), "zinc", (0, 1.655, -.055))
    # the bar for the foot goes around three sides
    y = .315; k = .058; path = [(-.905, y + .10, -.10), (-.905, y + .02, .10), (-.90, y, .42), (-.84, y - .005, .515 + k), (-.70, y - .006, .53 + k), (0, y - .022, .535 + k), (.70, y - .006, .53 + k), (.84, y - .005, .515 + k), (.90, y, .42), (.905, y + .02, .10), (.905, y + .10, -.10)]
    res += bar(path, .0155, "zinc_worn", n=6, ds=.14, a=30) + [c for x in (-.62, .62) for c in slab((.05, .035, .09), "zinc", (x, y - .005, .515))]
    # feet and casters under it
    res += slab((1.42, .05, .70), "black", (0, H0 - .012, 0), skip=("+y",))
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = np.array([sx * .60, 0, sz * .27]); res += turn([(.058, -.021), (.062, -.012, .004), (.062, .012, .004), (.058, .021), (.02, .021), (.02, -.021), (.058, -.021)], "wheel", 10, axis="x", c=q + (0, .062, 0)) + slab((.006, .10, .055), "zinc", q + (-.030, .10, 0)) + slab((.006, .10, .055), "zinc", q + (.030, .10, 0)) + slab((.07, .008, .08), "zinc", q + (0, .148, 0))
    return res + litter(rng, front, prof), {}


def litter(rng, front, prof):
    """Everything people stick on it: leaflets half torn away, the reflective chevrons, a yellow label nobody can read any more."""
    slope = np.arctan2(front(1.0) - front(.55), .45); bulge = lambda y: front(y) + .012 * np.sin(math.pi * (y - H0) / (H1 - H0)); res = []; e = [.0022]
    def tub(q):
        y = q[:, 1]; g = (np.abs(y - .445) < .02) | (np.abs(y - .725) < .02); return np.stack([q[:, 0], y, bulge(y) + e[0] - .004 * g], 1), np.tile(unit(np.array([0, -math.sin(slope), math.cos(slope)])), (len(q), 1))
    Zl, Yl = prof[:4, 0], prof[:4, 1]
    def hood(q):
        y = q[:, 1]; z = np.interp(y, Yl, Zl); t = np.interp(y, Yl[:-1], np.arctan2(-np.diff(Zl), np.diff(Yl))); rib = .010 * (np.abs(np.abs(q[:, 0]) - .45) < .16); return np.stack([q[:, 0], y + rib * .6, z + e[0] + .006 + rib], 1), np.stack([0 * t, np.sin(t), np.cos(t)], 1)
    def stick(loop, c, turn_, on, mat, k=1.0):
        e[0] += .0004; a = math.radians(turn_); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); lp = np.asarray(loop) @ R.T + c; loop_ = resample(np.hstack([lp, 0 * lp[:, :1]]), ds=.16, closed=True)[:, :2] if len(lp) < 5 else lp; X, tri, *_ = cdt(loop_, [], np.zeros((0, 2))); P, N = on(X); return [Chunk(P, N, tri, (X - c) @ R, mat)]
    for s in (-1, 1):
        res += stick(poly_r([(-.055, -.19), (.055, -.19), (.055, .19), (-.055, .19)]), (s * .735, .70), s * -4, tub, "chevron_l" if s < 0 else "chevron_r")
    res += stick(np.array([(-.10, -.145), (.10, -.145), (.10, .145), (.03, .15), (-.10, .145)]), (.50, .72), 1, tub, "label")
    for i in range(9):
        w, h = ((.15, .09), (.105, .148), (.15, .09), (.21, .148), (.11, .07))[i % 5]; x, y = -.60 + (i * .618 % 1) * .98, .60 + ((i * .7548 + .2) % 1) * .38; res += stick(torn(w, h, rng), (x, y), rng.normal(0, 4), tub, f"paper_{i % 6}")
    for i in range(3):
        w, h = ((.15, .08), (.12, .07), (.15, .105))[i % 3]; res += stick(torn(w, h, rng), ((-.52, -.34, .47)[i], 1.25 + (i * .7548 % 1) * .15), rng.normal(0, 4), hood, f"paper_{(i + 2) % 6}")
    return res
