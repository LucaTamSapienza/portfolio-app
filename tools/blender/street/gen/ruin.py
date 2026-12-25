"""The aqueduct, as eighteen centuries left it. Not a drawing with a thickness: a solid, carved out of a field of distances.
First the arcade as it was built, then what happened to it: brick linings that shored up weak arches, walled bays, buttresses,
facing that fell off the core, bays that came down and left a stump, feet gnawed by water and goats, earth heaped against them.
The surface is walked by naive surface nets; light from the real sky is measured at every vertex, so vaults are dark because
they are vaults. Metres: `u` along a leg, `y` up, `w` out of it."""
import json, os
from pathlib import Path
import numpy as np
from shapely import contains_xy
from .mesh import UP, v3, unit, srgb2lin

PIER, SPAN, DEPTH = 3.35, 5.55, 3.15
PITCH = PIER + SPAN
CROWN = 4.7                      # masonry between the crown of an arch and the top of the ruin
# albedo wanted (linear) for what is still faced with brick, for the bare core, for the repairs, for the earth at its feet
BRICK, CORE, MEND, EARTH = (.440, .292, .190), (.470, .385, .285), (.400, .245, .160), (.165, .128, .084)

# ---- noise ----
def _axis(n, h, scale, off):
    """Weights from a coarse lattice to `n` samples `h` apart, eased so that no crease shows where cells meet."""
    t = (np.arange(n) * h) / scale + off; i = np.floor(t).astype(int); f = t - i; f = f * f * (3 - 2 * f); W = np.zeros((n, i.max() + 2), "f4"); W[np.arange(n), i] = 1 - f; W[np.arange(n), i + 1] = f; return W
def noise(rng, shape, h, scale):
    """Smooth noise, about -1 to 1. `scale` metres between lumps, one number or one per axis."""
    s = np.broadcast_to(scale, len(shape)); Ws = [_axis(n, h, k, rng.random()) for n, k in zip(shape, s)]; L = rng.uniform(-1, 1, [w.shape[1] for w in Ws]).astype("f4")
    for W in Ws: L = np.tensordot(L, W, (0, 1))
    return L * 1.35
def fbm(rng, shape, h, scale, octaves=3, fall=.5): return sum(noise(rng, shape, h, np.asarray(scale, float) * .5 ** k) * fall ** k for k in range(octaves))
def blocks(rng, X, Y, W, size=(1.25, .62, .9)):
    """One number for every stone, rows laid across the joints of the row below: what falls, falls by the block."""
    j = np.floor(Y / size[1]).astype(int); j -= j.min(); k = np.floor(W / size[2]).astype(int); k -= k.min(); i = np.floor(X[:, None] / size[0] + .5 * (j[None] % 2)).astype(int); i -= i.min(); T = rng.uniform(-1, 1, (i.max() + 1, j.max() + 1, k.max() + 1)).astype("f4"); return T[i[:, :, None], j[None, :, None], k[None, None, :]]
def ease(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---- from the field to triangles ----
def nets(F):
    """Naive surface nets: one vertex in every cell the surface crosses, one quad for every edge it cuts. Vertices in grid units."""
    S = F < 0; c = np.zeros([n - 1 for n in F.shape], int); O = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; nx, ny, nz = F.shape
    for i, j, k in O: c += S[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k]
    cell = np.argwhere((c > 0) & (c < 8)); idx = -np.ones(c.shape, int); idx[tuple(cell.T)] = np.arange(len(cell)); acc, cnt = np.zeros((len(cell), 3)), np.zeros(len(cell))
    for a in range(3):
        for p in (0, 1):
            for q in (0, 1):
                o = np.insert([p, q], a, 0); e = np.eye(3, dtype=int)[a]; A = F[tuple((cell + o).T)]; B = F[tuple((cell + o + e).T)]; m = (A < 0) != (B < 0); t = A[m] / (A[m] - B[m]); acc[m] += o + t[:, None] * e; cnt[m] += 1
    V = cell + acc / cnt[:, None]; Q = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3; lo = [slice(None)] * 3; hi = [slice(None)] * 3; lo[a], hi[a] = slice(0, -1), slice(1, None); A, B = S[tuple(lo)], S[tuple(hi)]; at = np.argwhere(A != B); at = at[(at[:, b] > 0) & (at[:, d] > 0) & (at[:, b] < F.shape[b] - 1) & (at[:, d] < F.shape[d] - 1)]; eb, ed = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[d]
        q = np.stack([idx[tuple((at - x).T)] for x in (eb + ed, ed, 0 * eb, eb)], 1); out = A[tuple(at.T)]; q = np.where(out[:, None], q, q[:, ::-1]); Q.append(q)
    Q = np.concatenate(Q); return V, np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
def sample(G, P):
    """Trilinear reading of a grid at points in grid units."""
    P = np.clip(P, 0, np.array(G.shape) - 1.001); i = P.astype(int); f = P - i; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + G[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * np.where(a, f[:, 0], 1 - f[:, 0]) * np.where(b, f[:, 1], 1 - f[:, 1]) * np.where(c, f[:, 2], 1 - f[:, 2])
    return r
def thin(V, F, keep):
    """Fewer triangles where the wall is flat, the same ones where it is broken."""
    import fast_simplification as fs
    if keep >= 1: return V, F
    v, f = fs.simplify(V.astype("f4"), F.astype("i4"), 1 - keep, agg=4 if keep > .2 else 6); return np.asarray(v, float), np.asarray(f, int)

# ---- the sky over it ----
_sky = {}
def sky(S, n=72):
    """The dome of this place as `n` directions with their light, 1 being open ground under all of it."""
    if S.plan.name in _sky: return _sky[S.plan.name]
    k = np.arange(n) + .5; y = 1 - 2 * k / n; r = np.sqrt(1 - y * y); a = np.pi * (1 + 5 ** .5) * k; D = np.stack([r * np.cos(a), y, r * np.sin(a)], 1); f = Path(__file__).resolve().parents[4] / f".lavoro/tmp/strade/tex/sky_{S.plan.name}_lit.hdr"
    if f.exists():
        q = f.read_bytes(); i = q.index(b"\n\n") + 2; j = q.index(b"\n", i); h, w = int(q[i:j].split()[1]), int(q[i:j].split()[3]); q = np.frombuffer(q, "u1", h * w * 4, j + 1).reshape(h, w, 4)[::4, ::4]; im = q[..., :3] * np.exp2(q[..., 3:].astype("f4") - 136); h, w = im.shape[:2]; el = (.5 - (np.arange(h) + .5) / h) * np.pi; az = ((np.arange(w) + .5) / w - .5) * 2 * np.pi; E, Z = np.meshgrid(el, az, indexing="ij"); d = np.stack([np.cos(E) * np.cos(Z), np.sin(E), np.cos(E) * np.sin(Z)], -1).reshape(-1, 3); near = (d @ D.T).argmax(1); wt = np.cos(E).ravel(); L = np.stack([np.bincount(near, wt * im[..., c].ravel(), n) / np.maximum(np.bincount(near, wt, n), 1e-6) for c in range(3)], 1)
    else: L = np.ones((n, 3))
    up = np.maximum(D[:, 1], 0); E0 = (L[D[:, 1] > 0] * up[D[:, 1] > 0, None]).sum(0) * 4 * np.pi / n; L = L / E0.mean() * np.pi; L[D[:, 1] <= 0] = .20 * np.array([1, .86, .68]); _sky[S.plan.name] = (D, L); return D, L
def light(S, G, P, N, h, axes, floor):
    """Light that reaches points of the surface: sky they can see through the arches, and the ground."""
    D, L = sky(S); U3, W3 = axes; out = np.zeros((len(P), 3)); solid = G < 0; lim = np.array(G.shape); start = P + N * (.9 / 1)
    for d, l in zip(D, L):
        c = np.clip(N[:, 0] * (d @ U3) + N[:, 1] * d[1] + N[:, 2] * (d @ W3), 0, 1); on = c > .02; loc = np.array([d @ U3, d[1], d @ W3]); see = np.ones(on.sum())
        for t in (.9, 1.8, 3, 4.6, 6.6, 9.2, 12.5):
            q = np.round(start[on] + loc * t / h).astype(int); ok = ((q >= 0) & (q < lim)).all(1); hit = np.zeros(len(q), bool); hit[ok] = solid[tuple(q[ok].T)]; see[hit] *= .12
        out[on] += (c[on] * see)[:, None] * l
    return out * 4 / len(D)

# ---- one leg ----
def tidy(G, X, eye):
    """What no mason and no century leaves: a sheet one step of the grid thick, a splinter alone in the air. The median of the neighbours takes
    them away and keeps the edges. Away from `eye`, where nobody passes close, the wall is smoothed: its triangles go where they are looked at."""
    from scipy.ndimage import median_filter, gaussian_filter
    G = median_filter(G, 3); k = ease(11, 20, np.abs(X - eye)) if eye is not None else 0 * X; return np.asarray(G + (gaussian_filter(G, 1.1) - G) * k[:, None, None] if eye is not None else G, "f4")
LAP = .46         # how far the fine wall goes on under the coarse one: a big triangle of that one reaches further in than its middle does
STRAY = .13      # metres a corner may stand off the wall it was cut from
def rest(V, W, h):
    """Fewer triangles must not mean longer thorns: a corner that left the wall goes back to it."""
    from scipy.spatial import cKDTree
    d, i = cKDTree(W).query(V); far = d * h > STRAY; V = np.where(far[:, None], W[i], V); return V, int(far.sum())
_made = []
def skin(S, G, axes, h, fields, ground, frame, keep, chunk, split=None, clip=None, hollow=None):
    """Triangles of a field with their colour and their light. `split`: between these two places along the wall a phone keeps this skin and a computer gets a finer one. `clip`: what to keep of it. `hollow`: the same field blurred, which tells a crack from a corner."""
    X, Y, W = axes; a, U3, W3, top, floor = frame; V, F = nets(G); y_ = Y[0] + V[:, 1] * h; gg = np.interp(X[0] + V[:, 0] * h, X, ground); F = F[(y_[F] > gg[F] - .25).any(1)]
    if clip: x_ = X[0] + V[:, 0] * h; F = F[((x_[F] > clip[0]) & (x_[F] < clip[1])).all(1)]
    use = np.unique(F); new = -np.ones(len(V), int); new[use] = np.arange(len(use)); V, F = V[use], new[F]; whole = V; V, F = thin(V, F, keep); V, back = rest(V, whole, h)
    n = np.stack([sample(np.gradient(G, axis=k), V) for k in range(3)], 1); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); flip = (fn * n[F].mean(1)).sum(1) < 0
    if flip.mean() > .5: F = F[:, ::-1]; fn = -fn
    k = max(1, round(.2 / h)); G0 = G[::k, ::k, ::k]; E = light(S, G0, V / k, n, h * k, (U3, W3), floor)      # the light does not need the fine grid
    lum = E @ [.2126, .7152, .0722]; E = E * .28 + lum[:, None] * np.array([1.13, .98, .80]) * .72      # what bounces between brown walls is brown: a ruin in the shade is never blue
    lx, ly, lw = X[0] + V[:, 0] * h, Y[0] + V[:, 1] * h, W[0] + V[:, 2] * h; P = v3(a[0], 0, a[1]) + lx[:, None] * U3 + ly[:, None] * UP + lw[:, None] * W3; NN = n[:, :1] * U3 + n[:, 1:2] * UP + n[:, 2:] * W3
    fg = lambda A: sample(np.asarray(A, "f4"), V / (np.array(G.shape) - 1) * (np.array(A.shape) - 1)); naked, new_, dirt = fg(fields["core"]), fg(fields["kind"]), fg(fields["soil"]); gl = np.interp(lx, X, ground); blot = fg(fields["blot"]); fine = fg(fields["fine"])
    alb = np.array(BRICK) * (1 - naked[:, None]) + np.array(CORE) * naked[:, None]; alb = alb * (1 - new_[:, None]) + np.array(MEND) * new_[:, None]; band = np.sin(ly * 7.9 + 2.2 * np.sin(ly * 1.7) + 1.4 * blot) * np.clip(.5 + .8 * np.sin(lx * .9 + ly * .35), 0, 1); alb = alb * (1 + .26 * blot + .20 * fine + .085 * band - .17 * (np.abs((ly - top) % 1.48 - .74) < .075) * (1 - naked))[:, None] * np.where((fine > .35)[:, None], [1.04, .98, .90], 1)      # some courses were laid with bricks from another kiln; and no two square metres have the same history
    if hollow is not None: alb = alb * np.clip(1 + 4.0 * np.minimum(fg(hollow), .02), .30, 1.08)[:, None] ** (1 - .5 * naked[:, None])
    # rain runs down from the crest and leaves it black; the feet are the colour of the field
    soot = ease(3.2, .2, top - ly) * .30 + .16 * ease(.2, .8, blot); alb = alb * (1 - soot)[:, None] * np.where(soot[:, None] > 0, 1 - soot[:, None] * np.array([.12, .02, -.08]), 1); e = np.maximum(ease(.75, .05, ly - gl) * .6, dirt); alb = alb * (1 - e[:, None]) + np.array(EARTH) * e[:, None]
    if fields.get("eye") is not None: alb = alb * (1 + ease(18, 70, np.abs(lx - fields["eye"]))[:, None] * np.array([.38, .0, -.40]))      # the air between is blue: what is far must be browner than brown to arrive brown
    # two materials: bricks, and the rubble they were hiding
    rough = np.maximum(naked, dirt)[F].mean(1) > .5; t_ = lx[F]; under = None if split is None else (t_.min(1) > split[0][0] - LAP) & (t_.max(1) < split[0][1] + LAP)      # only what lies whole under the fine skin leaves: choosing by its middle, a big triangle took its far corner away with it and one saw the sky through the masonry
    ax = np.abs(np.stack([n[F].mean(1)[:, k] for k in range(3)], 1)).argmax(1); reg = REG(); tris = 0
    for mat, m in (("roman", ~rough), ("core", rough)):
        mean = np.array(reg["sets"][reg["materials"][mat]["set"]]["mean"])
        for axis in range(3):
            for name, part in ((chunk, None),) if split is None else ((chunk, False), (split[1] + chunk, True)):
                f = m & (ax == axis); f = F[f if part is None else f & (under == part)]
                if not len(f): continue
                ids, inv = np.unique(f, return_inverse=True); q = inv.reshape(-1, 3); uv = {0: np.stack([lw[ids] + 7, ly[ids]], 1), 1: np.stack([lw[ids] + 3, lx[ids]], 1), 2: np.stack([lx[ids], ly[ids]], 1)}[axis]; t = np.clip(alb[ids] * E[ids] / mean, 0, 1) ** (1 / 2.2); S.bag.add(name, mat, P[ids], NN[ids], q, uv, np.concatenate([t, np.full((len(t), 1), .7)], 1), (.25, 0, .15, 0)); tris += len(q)
    _made.append(tris); return E, n, ly, gl
def close(S, G, axes, h, fields, ground, frame, chunk, span, bays, spring, rng):
    """The same wall where somebody rides past it, on a grid as fine as a course of bricks: corners worn round, bricks gone in handfuls down to the rubble,
    the square holes of the scaffolding. Only for computers; it lies a finger over the coarse one, which goes on for a hand under its two ends."""
    from scipy.ndimage import map_coordinates, gaussian_filter
    X, Y, W = axes; u0, u1 = span[0] - .5, span[1] + .5; f = COURSE; x, w = np.arange(u0, u1, f), np.arange(-DEPTH / 2 - 1.1, DEPTH / 2 + 1.1, f); g = float(np.interp((u0 + u1) / 2, X, ground)); y = np.arange(np.floor((g - 1.2) / f) * f, Y[-1], f)
    at = np.meshgrid((x - X[0]) / h, (y - Y[0]) / h, (w - W[0]) / h, indexing="ij"); g_ = map_coordinates(G, at, order=1, mode="nearest").astype("f4"); sh = g_.shape; r2 = np.random.default_rng(4100)
    low = {k: v if k in ("blot",) else map_coordinates(np.asarray(v, "f4"), at, order=1, mode="nearest").astype("f4") for k, v in fields.items() if k not in ("blot", "eye")}; low["blot"] = map_coordinates(np.asarray(fields["blot"], "f4"), at, order=1, mode="nearest").astype("f4"); core = low["core"]
    # a smooth field first: the coarse grid left steps of its own
    fade = (ease(0, .9, np.minimum(x - span[0], span[1] - x)))[:, None, None]; soil = low["soil"] > .5; g_ = g_ + .13 * soil * fade; g_ = gaussian_filter(g_, 1.2) * (1 - fade) + gaussian_filter(g_, 3.2) * fade      # a wall goes straight into the pavement, it does not melt into it
    big, mid, small = fbm(r2, sh, f, 1.5, 2), fbm(r2, sh, f, .55, 2), fbm(r2, sh, f, .20, 2); high = (y - g)[None, :, None]
    # corners: worn to an arc, more where carts and goats pass, never all along
    for s, k in ((2.2, .75), (5.0, .55)): g_ = g_ + np.clip(gaussian_filter(g_, s) - g_, 0, .25) * (k + .9 * np.clip(big + .5 * mid + .25 * np.exp(-np.maximum(high, 0) / 2), 0, 1.4)) * fade
    # the face stays in one plane, a finger in or out by the brick; where it is gone it is gone by the brick too, and what is left behind is rubble
    j = np.arange(sh[1]); brick = lambda along: r2.uniform(-1, 1, (int(along.max() / .25) + 4, sh[1])).astype("f4")[np.clip(((along[:, None] - along.min()) / .25 + .5 * (j % 2)[None]).astype(int), 0, None), j[None]]
    bx, bw = brick(x)[:, :, None], brick(w - w.min())[:, :, None].transpose(2, 1, 0); one = .5 * (bx + bw)
    lack = big + .55 * mid + .30 * one + .30 * np.exp(-np.maximum(high, 0) / 2.5) + .25 * core; hole = ease(.64, .69, lack); depth = .055 + .15 * np.clip(.5 + .7 * small + .5 * mid, 0, 1.3)
    cut = hole * depth + core * (.055 * small + .045 * mid) + (1 - np.maximum(hole, core)) * (.010 * mid + .009 * one); core = np.maximum(core, np.minimum(1, hole * 1.4))
    # scaffolding: a square hole every five feet, and the row above over the gaps of the row below
    face = np.abs(np.abs(w) - DEPTH / 2) < .55
    for q, hy in enumerate(np.arange(g + 1.9, Y[-1] - 1, 1.62)):
        for hx in np.arange(span[0] + .4 + .8 * (q % 2), span[1], 1.6): hx += r2.normal(0, .08); hw = r2.uniform(.055, .075); m = np.maximum(np.abs(x - hx) - hw, 0)[:, None] + np.maximum(np.abs(y - hy) - .06, 0)[None]; r2.random() < .86 and np.maximum(cut, np.where((m < .02)[:, :, None] & face[None, None], .24, 0), out=cut)
    g_ = g_ + np.where(soil, .02 * mid, cut) * fade - .012 * fade; g_[:, :, 0] = g_[:, :, -1] = 1; g_[:, -1] = 1; g_ = np.asarray(g_, "f4"); lump = blocks(r2, x, y, w, (.17, .11, .15)); g_ = g_ + np.where(soil, 0, core * .042 * lump * fade); low["core"] = core; hollow = gaussian_filter(g_, 2.6)
    skin(S, g_, (x, y, w), f, low, np.interp(x, X, ground), frame, CLOSE, "rich_" + chunk, clip=(span[0] - LAP, span[1] + LAP), hollow=hollow - 0); print(f"  skin beside the road: {_made[-1]}"); return 0
COURSE, CLOSE = .055, .16      # metres from a course to the next, and how much of that grid is worth its triangles
def leg(S, i, a, b, top, bays, spring, floor, h, fate, rng, keep=1.0, chunk="aqueduct", eye=None, span=None):
    """`bays`: (left, right, height of the springing). `fate`: what happened to them, by number. `eye`: where along it somebody rides past."""
    L = float(np.linalg.norm(b - a)); U = (b - a) / L; U3 = v3(U[0], 0, U[1]); W3 = np.cross(U3, UP); wide = 5.2; g0 = min(floor(u) for u in np.linspace(0, L, 9)) - 1.6; pad = 3.2
    X, Y, W = np.arange(-pad, L + pad + h, h), np.arange(g0, top + 1.6, h), np.arange(-wide, wide + h, h); sh = (len(X), len(Y), len(W)); x, y, w = X[:, None, None], Y[None, :, None], W[None, None, :]; gr = np.array([floor(float(np.clip(u, 0, L))) for u in X], "f4")[:, None, None]
    n1 = fbm(rng, sh, h, 2.6); n2 = fbm(rng, sh, h, 1.15, 2); chip = blocks(rng, X, Y, W); slow = noise(rng, sh[:2], h, 9)[..., None]
    fallen, lined, walled, props = (fate.get(k, {}) for k in ("fallen", "lined", "walled", "props")); quiet = fate.get("quiet", set())      # quiet: bays the sun rises in, left as they are
    calm = np.ones(len(X), "f4")
    for k in quiet: p, q, _ = bays[k]; calm = np.minimum(calm, ease(1.5, 7, np.maximum(p - X, X - q)))
    calm = (.35 + .65 * calm)[:, None, None]
    # the crest: whole for a while, then the roof of the channel gone, then its walls too
    crest = np.zeros(len(X)); u = -pad
    while u < L + pad: l = rng.uniform(2.5, 17); crest[(X >= u) & (X < u + l)] = rng.choice([0, .35, .8, 1.7, 2.5], p=[.30, .24, .18, .16, .12]); u += l
    k = max(1, int(.7 / h)); crest = np.convolve(np.pad(crest, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid"); crest = crest + np.abs(fbm(rng, (len(X),), h, 1.7, 3)) * .35 + np.maximum(0, noise(rng, (len(X),), h, 5)) * .5; crest = crest[:, None, None] * calm
    # facing lost: a skin a foot thick, gone in sheets, more of it low down and next to what fell
    wound = np.zeros(len(X))
    for k in fallen: p, q, _ = bays[k]; wound = np.maximum(wound, 1 - ease(0, 9, np.maximum(p - X, X - q)))
    wound = wound[:, None, None]; low = np.exp(-np.maximum(y - gr, 0) / 5.5); sides = [noise(rng, sh[:2], h, (4.6, 3.4))[..., None] + .5 * noise(rng, sh[:2], h, 1.5)[..., None] for _ in range(2)]; bare = np.where(w > 0, sides[0], sides[1]) + .55 * low + .75 * wound + .25 * ease(4, 0, top - crest - y) - .74; bare = np.broadcast_to(ease(0, .16, bare), sh)
    sill = bays[len(bays) // 2][2] - .35; band = (np.abs(y - sill) < .27) * .17 + (np.abs(y - top + 2.75) < .27) * .24; half = DEPTH / 2 - bare * (.34 + .10 * n2 + .16 * chip) * calm - .10 * (y > top - 2.7) + band * (1 - bare) * (chip > -.75); body = np.maximum(np.abs(w) - half, y - (top - crest + chip * .16)); body = np.maximum(body, np.maximum(-x, x - L) - 2.2); core = bare.copy(); kind = np.zeros(sh, "u1")
    # tunnels under the arches
    room = np.full(sh[:2], -9., "f4"); xx, yy = X[:, None], Y[None, :]; mended = np.zeros(sh[:2], bool)
    for k, (p, q, sp) in enumerate(bays):
        c, r = (p + q) / 2, (q - p) / 2
        if k in lined: r -= lined[k]; mended |= (np.abs(xx - c) < r + 1.0) & (yy < sp + r + 1.0) & (np.abs(xx - c) > r - .5)
        t = np.where(yy > sp, r - np.hypot(xx - c, yy - sp), r - np.abs(xx - c)); room = np.maximum(room, t)
    # feet: gnawed where the damp stands, each pier in its own way
    near = noise(rng, (len(X),), h, 6)[:, None, None]; by = 1 if span is None else 1 - .75 * ease(3, 0, np.maximum(span[0] - X, X - span[1]))[:, None, None]; gnaw = by * np.exp(-((y - gr - 1.9) / 1.5) ** 2) * np.clip(.18 + .7 * near, 0, 1) * .75 * calm; grain = n1 * .35 + n2 * .35 + chip * .6      # soft where water licked it, square where a block went
    body = np.maximum(body, room[..., None] + grain * (.03 + .24 * bare) - .16 * (np.abs(y - sill) < .27) * (1 - bare)); body = body + gnaw * np.clip(.6 + chip * .9, 0, 1.6) * .55 + np.exp(-np.maximum(y - gr - .4, 0) / 2.2) * np.where(chip > .30, .17, 0) * calm * by + grain * (.025 + .17 * bare + .12 * wound)
    # what came down. At the two ends of a gap the arch still tries: a stub of it hangs in the air
    dead = sorted(fallen); runs = []
    for k in dead: runs[-1].append(k) if runs and runs[-1][-1] == k - 1 else runs.append([k])
    heap = np.zeros((len(X), len(W)), "f4"); ragged = n1 * .45 + n2 * .2 + chip * .55
    for run in runs:
        p, q = bays[run[0]][0], bays[run[-1]][1]; sp = bays[run[0]][2]; s0, s1 = rng.uniform(.5, 2.1, 2); k0, k1 = rng.uniform(.06, .34, 2); cut = np.minimum(x - (p + s0 - k0 * np.maximum(y - sp - 1, 0)), (q - s1 + k1 * np.maximum(y - sp - 1, 0)) - x)
        for k in run[:-1]:      # the pier in the middle of a gap keeps a height of its own
            a1, b1 = bays[k][1], bays[k + 1][0]; H = fallen[k]; m = (a1 + b1) / 2; tilt = rng.uniform(-.7, .7); inside = np.maximum(np.abs(x - m) - PIER / 2 - .5, y - (gr + H + (x - m) * tilt)); cut = np.minimum(cut, inside)
        body = np.maximum(body, cut + ragged)
        for _ in range(3 + 3 * len(run)): m, z, hh, s = rng.uniform(p - 1, q + 1), rng.normal(0, 1.9), rng.uniform(.4, 1.5), rng.uniform(.9, 2.3); heap = np.maximum(heap, hh * np.exp(-((X[:, None] - m) ** 2 + (W[None] - z) ** 2) / s ** 2))
        # the channel, seen in section where it was cut
        ch = np.minimum(.46 - np.abs(w), np.minimum(y - (top - 2.35), top - .75 - y)); body = np.maximum(body, np.where((x > p - 2.6) & (x < q + 2.6), ch, -9))
    # walls somebody built into an arch, to keep animals in or the rest of it up
    for k, H in walled.items():
        p, q, sp = bays[k]; fill = np.maximum(np.maximum(np.maximum(p - .2 - x, x - q - .2), np.abs(w + .35) - .42), y - (gr + H)) + n1 * .10 + n2 * .06; kind[np.broadcast_to(fill, sh) < .25] = 1; body = np.minimum(body, fill)
    for k, (H, side) in props.items():      # buttresses against the pier on the left of bay k
        m = bays[k][0] - PIER / 2; out = DEPTH / 2 - .3 + 2.3 * np.clip(1 - (y - gr) / H, 0, 1) ** .9; prop = np.maximum(np.maximum(np.abs(x - m) - 1.05, w * side - out), np.maximum(-(w * side), y - (gr + H))) + n1 * .09 + n2 * .05; kind[np.broadcast_to(prop, sh) < .2] = 1; body = np.minimum(body, prop)
    kind[np.broadcast_to(mended[..., None], sh)] = 1
    # earth against the feet
    foot = np.zeros((len(X), len(W)), "f4")
    for k, (p, q, _) in enumerate(bays):
        for m in (p - PIER / 2,) + ((q + PIER / 2,) if k == len(bays) - 1 else ()): d = np.maximum(np.maximum(np.abs(X[:, None] - m) - PIER / 2, np.abs(W[None]) - DEPTH / 2), 0); foot = np.maximum(foot, rng.uniform(.10, .24) * np.exp(-(d / rng.uniform(.45, .8)) ** 2))      # a wall goes straight into the field: earth heaped any higher makes it look melted
    ground = y - gr - (np.maximum(foot, heap) * (1 + .35 * n1[:, 3, :]))[:, None, :] + .12; soil = ground < body; body = np.minimum(body, ground + n2 * .05 * (heap[:, None, :] > .3))
    G = np.asarray(body, "f4"); G[:, :, 0] = G[:, :, -1] = G[0] = G[-1] = np.maximum(G[0].max(), 1); G[:, -1] = 1; G = tidy(G, X, eye)
    fields = dict(core=core, kind=np.asarray(kind, "f4"), soil=np.asarray(soil, "f4"), blot=np.broadcast_to(slow, sh), fine=n2, eye=-999. if eye is None else eye); frame = (a, U3, W3, top, floor); E, n, ly, gl = skin(S, G, (X, Y, W), h, fields, gr[:, 0, 0], frame, keep, f"{chunk}{i}", None if span is None else (span, "lite_")); tris = _made[-1]
    if span is not None: tris += close(S, G, (X, Y, W), h, fields, gr[:, 0, 0], frame, f"{chunk}{i}", span, bays, spring, rng)
    probe = lambda u_, y_, w_=0.0: float(sample(G, np.array([[(u_ - X[0]) / h, (y_ - Y[0]) / h, (w_ - W[0]) / h]]))[0]); return dict(L=L, U3=U3, W3=W3, at=lambda u_, y_, o=0.0: v3(a[0], 0, a[1]) + U3 * u_ + UP * y_ + W3 * o, probe=probe, tris=tris, runs=runs, G=G, axes=(X, Y, W), core=core, h=h, gr=gr[:, 0, 0], shade=[E[(n[:, 2] * k > .8) & (ly > gl + 8)].mean(0) for k in (-1, 1)])
# ---- a leg seen from far away ----
ROUGH = [1.0]      # how long a break is, over what it would be a hundred metres away
def torn(rng, P, step=.42, deep=.34, share=.75):
    """An outline that weather has worked on: it breaks where the bricks end, up or down a few courses, in or out by a brick or three. Never in waves."""
    out = []; step *= 1.5 * ROUGH[0]
    for a, b in zip(P[:-1], P[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float); l = np.linalg.norm(b - a)
        if l < .3: out.append(a); continue
        d = (b - a) / l; n = np.array([-d[1], d[0]]); q = 0.0; o = 0.0; out.append(a)
        while q < l:
            q += float(np.clip(rng.lognormal(0, .75), .3, 4.5)) * step      # long and short: breaks at an even step make a zip of it
            if q > l - .15: break
            e = float(np.clip(o * .55 + rng.normal(0, deep * .62), -deep, deep)) if rng.random() < share else 0.0; out += [a + d * q + n * o, a + d * q + n * e]; o = e
    return out + [np.asarray(P[-1], float)]
def far_leg(S, i, a, b, top, bays, spring, floor, fate, rng, chunk="aqueduct", face=1, z_=1.0):
    """The same ruin for whoever sees it over the fields. A field of distances on a coarse grid makes clay of it: here its front is drawn, with every break
    where a brick ends, and cut out as deep as it is. The skin of bricks is a sheet of its own a foot thick, and where it fell off one sees its edge. `face`: the side the road looks at."""
    import shapely
    from shapely.geometry import Polygon, box as sbox
    from shapely.ops import unary_union
    from .ground import earclip, polys
    ROUGH[0] = 1.25 * z_; L = float(np.linalg.norm(b - a)); U = (b - a) / L; U3 = v3(U[0], 0, U[1]); W3 = np.cross(U3, UP); fallen, lined, walled, props = (fate.get(k, {}) for k in ("fallen", "lined", "walled", "props")); g0 = min(floor(u) for u in np.linspace(0, L, 9)) - 1.2
    # the crest: whole for a while, then the roof of the channel gone, then its walls too
    crest = [(-.2, g0), (-.2, top - 1)]; u = -.2; y = 0.0
    while u < L:
        l = rng.uniform(2.5, 15); goal = rng.choice([0, .35, .8, 1.7, 2.6], p=[.28, .24, .2, .16, .12]); e = min(L, u + l)
        while u < e: y += np.clip(goal - y, -.62, .62) + rng.normal(0, .10); y = max(0, y); q = min(e, u + rng.uniform(.5, 2.2) * z_); crest += [(u, top - y), (q, top - y + rng.uniform(-.05, .05))]; u = q
    wall = Polygon(crest + [(L, g0)]).buffer(0); cut = []; heal = []
    for k, (p, q, sp) in enumerate(bays):
        if k in fallen: continue
        c, r = (p + q) / 2, (q - p) / 2 - lined.get(k, 0); t = np.linspace(np.pi, 0, 13 if z_ < 1.5 else 9); ring = [(c + np.cos(x) * r, sp + np.sin(x) * r) for x in t]; whole = k in lined
        left = [(c - r, g0 - 1), (c - r, sp)] if whole else torn(rng, [(c - r, g0 - 1), (c - r, sp)], .5, .17, .5); right = [(c + r, sp), (c + r, g0 - 1)] if whole else torn(rng, [(c + r, sp), (c + r, g0 - 1)], .5, .17, .5); cut.append(Polygon(left + ring[1:-1] + right).buffer(0)); whole and heal.append(sbox(c - r - 1.0, g0, c + r + 1.0, sp + r + .9))
        for m in (p, q):      # feet: a goat, a cart, eighteen winters
            for _ in range(rng.integers(0, 3 if z_ < 1.5 else 2)): z = floor(float(np.clip(m, 0, L))) + rng.uniform(.4, 2.8); w, h = rng.uniform(.25, .6), rng.uniform(.3, .9); cut.append(sbox(m - w, z, m + w, z + h))
    runs = []
    for k in sorted(fallen): runs[-1].append(k) if runs and runs[-1][-1] == k - 1 else runs.append([k])
    keepers = []
    for run in runs:      # at the two ends of a gap the arch still tries: the masonry hangs out over the void, step by step
        p, q, sp = bays[run[0]][0], bays[run[-1]][1], bays[run[0]][2]
        def edge(x, sg): lean = rng.uniform(.25, .9); return torn(rng, [(x, g0 - 1), (x, sp - .5), (x + sg * lean * .5, sp + 1.6), (x + sg * (lean + rng.uniform(.4, 1.3)), top + 2)], .55, .42, .95)
        cut.append(Polygon(edge(p + rng.uniform(-.5, .1), 1) + edge(q + rng.uniform(-.1, .5), -1)[::-1]).buffer(0))
        for k in run[:-1]:
            H = fallen[k]; m0, m1 = bays[k][1], bays[k + 1][0]
            if H > .5: f = floor((m0 + m1) / 2); h1, h2 = H + rng.uniform(-1.2, 1.2), H + rng.uniform(-1.2, 1.2); keepers.append(Polygon(torn(rng, [(m0, g0), (m0 + .1, f + h1 * .6), (m0 + rng.uniform(.2, .8), f + h1), (m1 - rng.uniform(.2, .8), f + h2), (m1 - .1, f + h2 * .6), (m1, g0)], .5, .3, .9)).buffer(0))
    wall = unary_union([q for q in polys(wall.difference(unary_union(cut))) if q.area > 1.5 and q.bounds[1] < g0 + 2] + keepers).simplify(.05 * z_); shapely.prepare(wall); mend = unary_union(heal) if heal else Polygon(); fills = []
    for k, H in walled.items(): p, q, sp = bays[k]; f = floor((p + q) / 2); fills.append(Polygon([(p - .2, g0)] + torn(rng, [(p - .2, f + H + rng.uniform(-.6, .6)), (q + .2, f + H + rng.uniform(-.6, .6))], .7, .4) + [(q + .2, g0)]).buffer(0).difference(wall))
    # facing lost, in sheets with corners: more of it low down and next to what fell
    lost = []; gaps = [bays[r_[0]][0] for r_ in runs] + [bays[r_[-1]][1] for r_ in runs]
    for _ in range(int(L * .42 / z_ ** 1.5)):
        x = rng.uniform(0, L) if not gaps or rng.random() < .6 else rng.choice(gaps) + rng.normal(0, 3); z = floor(float(np.clip(x, 0, L))) + (rng.exponential(4) if rng.random() < .6 else rng.uniform(4, top)); w, h = rng.uniform(.6, 2.8) * z_ ** .5, rng.uniform(.5, 2.3) * z_ ** .5
        lost.append(Polygon(torn(rng, [(x - w, z), (x - w * rng.uniform(.4, 1), z + h), (x + w * rng.uniform(.3, 1), z + h * rng.uniform(.8, 1.2)), (x + w, z + h * .3), (x + w * .4, z - h * .4), (x - w, z)], .5, .2, .8)[:-1]).buffer(0))
    skin_ = wall.difference(unary_union(lost)).simplify(.05 * z_).union(wall.intersection(mend)); skin_ = unary_union([q for q in polys(skin_) if q.area > .8 * z_]); shapely.prepare(skin_); half, foot = DEPTH / 2, .34
    # what the light sees of it
    h = .8; X, Y, W = np.arange(-3, L + 3, h), np.arange(g0, top + 1.6, h), np.arange(-4.4, 4.5, h); xx, yy = np.meshgrid(X, Y, indexing="ij"); inn = shapely.contains_xy(wall, xx.ravel(), yy.ravel()).reshape(xx.shape); gr = np.array([floor(float(np.clip(u_, 0, L))) for u_ in X]); G = np.where((inn[..., None] & (np.abs(W) < half)) | (yy < gr[:, None])[..., None], -1., 1.).astype("f4"); reg = REG(); tris = 0; blot = lambda x, y, k: np.sin(x * .23 * k + 1.9 * np.sin(y * .31 * k + i)) * np.sin(y * .27 * k + 1.3 * np.sin(x * .37 * k + 2 * i))
    at = lambda u_, y_, o=0.0: v3(a[0], 0, a[1]) + U3 * u_ + UP * y_ + W3 * o; Ef = {}
    def put(V, n, F, bare, new=0, dark=1.0, name=None):
        nonlocal tris; V = np.asarray(V, float); N = np.broadcast_to(np.asarray(n, float), V.shape); F = np.asarray(F); E = light(S, G, np.stack([(V[:, 0] - X[0]) / h, (V[:, 1] - Y[0]) / h, (V[:, 2] - W[0]) / h], 1), N, h, (U3, W3), floor); lum = E @ [.2126, .7152, .0722]; E = E * .28 + lum[:, None] * np.array([1.13, .98, .80]) * .72; lx, ly, lw = V.T; gl = np.interp(lx, X, gr)
        c = np.array(BRICK) * (1 - bare) + np.array(CORE) * bare; c = c * (1 - new) + np.array(MEND) * new; alb = np.tile(c, (len(V), 1)) * (dark * (1 + .20 * blot(lx, ly, 1) + .13 * blot(lx + 9, ly, 3.1)))[:, None]; soot = ease(3.4, .1, top - ly) * .34 + .16 * ease(.2, .8, blot(lx, ly * .2, .8)); alb *= (1 - soot)[:, None]; e = ease(1.2, .0, ly - gl) * .6; alb = alb * (1 - e[:, None]) + np.array(EARTH) * e[:, None]; alb = alb * np.array([1.38, 1.0, .60])      # the air between is blue: what is far must be browner than brown to arrive brown
        P = v3(a[0], 0, a[1]) + lx[:, None] * U3 + ly[:, None] * UP + lw[:, None] * W3; NN = N[:, :1] * U3 + N[:, 1:2] * UP + N[:, 2:] * W3; g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = np.where(((g * NN[F[:, 0]]).sum(1) < 0)[:, None], F[:, ::-1], F); mat = "core" if bare > .5 else "roman"; mean = np.array(reg["sets"][reg["materials"][mat]["set"]]["mean"]); ax = np.abs(np.asarray(n, float)).reshape(-1, 3).mean(0).argmax(); uv = {0: np.stack([lw + 7, ly], 1), 1: np.stack([lw + 3, lx], 1), 2: np.stack([lx, ly], 1)}[int(ax)]
        S.bag.add(name or f"{chunk}{i}", mat, P, NN, F, uv, np.concatenate([np.clip(alb * E / mean, 0, 1) ** (1 / 2.2), np.full((len(V), 1), .7)], 1), (.25, 0, .15, 0)); tris += len(F); return E
    def front(g, w, sg, cell, **k):
        V, F, n = [], [], 0; x0, y0, x1, y1 = g.bounds
        for x in np.arange(np.floor(x0 / cell[0]) * cell[0], x1, cell[0]):
            for y_ in np.arange(np.floor(y0 / cell[1]) * cell[1], y1, cell[1]):
                for q in polys(g.intersection(sbox(x, y_, x + cell[0], y_ + cell[1]))): v, f = earclip(q); V.append(v); F.append(f + n); n += len(v)
        if V: V, F = np.vstack(V), np.vstack(F); return V, put(np.column_stack([V, np.full(len(V), w * sg)]), (0, 0, sg), F, **k)
    def sides(g, w0, w1, **k):
        for q in polys(g):
            for ring in (q.exterior, *q.interiors):
                C = np.array(ring.coords); C = C if ring.is_ccw else C[::-1]; C = C if ring is q.exterior else C[::-1]; d = np.diff(C, axis=0); l = np.linalg.norm(d, axis=1); ok = (l > .01) & (np.maximum(C[:-1, 1], C[1:, 1]) > g0 + .3); A, B, d, l = C[:-1][ok], C[1:][ok], d[ok], l[ok]; n = np.stack([d[:, 1], -d[:, 0], 0 * l], 1) / l[:, None]
                for axis in (0, 1):
                    m = (np.abs(n[:, 0]) >= np.abs(n[:, 1])) == (axis == 0); c = int(m.sum())
                    if c: V = np.stack([np.column_stack([A[m], np.full(c, w0)]), np.column_stack([B[m], np.full(c, w0)]), np.column_stack([B[m], np.full(c, w1)]), np.column_stack([A[m], np.full(c, w1)])], 1).reshape(-1, 3); j = np.arange(c)[:, None] * 4; put(V, np.repeat(n[m], 4, 0), np.concatenate([j + [0, 1, 2], j + [0, 2, 3]]), **k)
    sg = face; res = front(skin_, half, sg, (4.4 * z_, 3.0 * z_), bare=0); body = half - foot; bare_ = wall.difference(skin_.buffer(-.05)); front(bare_, body, sg, (9.0, 6.0), bare=1); front(wall, half - .06, -sg, (13.0, 9.0), bare=0); sides(skin_, sg * body, sg * half, bare=0, dark=.92); sides(wall, -sg * (half - .06), sg * body, bare=.4, dark=.9)
    for y0, y1, o in ((spring - .75, spring - .28, .13), (top - 2.95, top - 2.45, .17)): g = skin_.intersection(sbox(-1, y0, L + 1, y1)); g.is_empty or (front(g, half + o, sg, (9, 9), bare=0, dark=1.12), sides(g, sg * half, sg * (half + o), bare=0, dark=.8))
    for y_ in np.arange(np.floor(g0) + 3.1, top - 1.2, 1.48 if z_ < 1.2 else 2.96) if z_ < 1.5 else ():      # five rows of small bricks, one of large flat ones, all the way up: from the road it is lines
        g = skin_.intersection(sbox(-1, y_, L + 1, y_ + .13)); g.is_empty or front(g, half + .025, sg, (40, 40), bare=0, dark=.62, name=f"rich_{chunk}{i}")
    for g in fills:
        if not g.is_empty: front(g, -.35 + .42 if sg > 0 else .35 + .42, sg, (3, 2.4), bare=0, new=1); front(g, .42, -sg, (6, 5), bare=0, new=1); sides(g, -.78, .78, bare=0, new=1)
    def probe(u_, y_, w_=0.0): return -1.0 if shapely.contains_xy(wall, u_, y_) and abs(w_) <= (half if (w_ * sg < 0 or shapely.contains_xy(skin_, u_, y_)) else body) else 1.0
    lit = res[1][res[0][:, 1] > floor(L / 2) + 6].mean(0); return dict(L=L, U3=U3, W3=W3, at=at, probe=probe, tris=tris, runs=runs, h=.25, far=True, shade=[lit, lit])
_reg = None
def REG():
    global _reg
    if _reg is None: _reg = json.loads((Path(__file__).resolve().parents[4] / "src/world/materials.json").read_text())
    return _reg

# What happened to each leg, decided by hand: the sun rises in the bays the road looks at, everything else may have fallen.
# fallen: bay -> height of the stump on its right, when the next bay fell too.
FATE = [
    dict(fallen={3: 9, 4: 0}, lined={1: .5, 10: .55}, step=1.25, keep=.55),
    dict(fallen={2: 0, 7: 12, 8: 0}, lined={4: .5, 11: .5}, step=1.05, keep=.5),
    dict(fallen={3: 0}, lined={0: .55, 5: .5}, walled={1: 6}, step=.8, keep=.34),
    dict(lined={-2: .5}, step=.20, keep=.105),
    dict(fallen={2: 0, 7: 13, 8: 6, 9: 0}, lined={0: .5, 4: .6, 6: .5}, walled={5: 7.5}, props={4: (12, -1), 11: (9, -1)}, step=.5, keep=.26),
    dict(fallen={1: 0, 6: 7, 7: 0}, lined={3: .5, 8: .55}, step=.9, keep=.36),
    dict(fallen={3: 0, 8: 4, 9: 0}, lined={5: .5}, step=1.25, keep=.55),
]
def aqueduct(S, w, base):
    """Fifteen metres of arch, six hundred of ruin. One bay is wider and has a road in it."""
    from .far import ground_y
    from .green import hanging, bush
    pts = np.array(w["pts"], float); own = w["cross"]["leg"] - 1; c = np.array(w["cross"]["at"], float); half = w["cross"]["span"] / 2; top = w["top"]; total = 0
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        if (i == own) == (os.environ.get("SKETCH") == "1") and os.environ.get("SKETCH"): continue      # 1: a minute less, for whoever is working on something else. road: only the leg over the road
        rng = np.random.default_rng(520 + i); L = float(np.linalg.norm(b - a)); U = (b - a) / L; near = i == own; floor = (lambda u: float(S.plan.y(*(a + U * u)))) if near else (lambda u: ground_y(S, *(a + U * u), base)); spring = top - CROWN - SPAN / 2; fate = dict(FATE[i % len(FATE)])
        if near:
            m = float((c - a) @ U); bays = [(m - half, m + half, top - 5.6 - half)]; x = m + half
            while x + PITCH < L + .6: bays.append((x + PIER, x + PITCH, spring)); x += PITCH
            x = m - half
            while x - PITCH > -.6: bays.insert(0, (x - PITCH, x - PIER, spring)); x -= PITCH
            road = next(k for k, q in enumerate(bays) if abs((q[0] + q[1]) / 2 - m) < .1); fate["quiet"] = set(range(max(0, road - 3), road + 2)); fate["fallen"] = {road + 3: 11.5, road + 4: 0} if road + 4 < len(bays) else {}; fate["lined"] = {road + 2: .5, 0: .5}; fate["props"] = {road + 2: (10, -1)}
        else: n = int((L - PIER) // PITCH); o = (L - n * PITCH - PIER) / 2; bays = [(o + PIER + k * PITCH, o + (k + 1) * PITCH, spring) for k in range(n)]
        for k in ("fallen", "lined", "walled", "props"): fate[k] = {q: v for q, v in fate.get(k, {}).items() if 0 <= q < len(bays)}
        mid_ = (a + b) / 2; w_ = np.cross(v3(U[0], 0, U[1]), UP); r = far_leg(S, i, a, b, top, bays, spring, floor, fate, rng, face=1 if w_[[0, 2]] @ (np.array([-4, 200.]) - mid_) > 0 else -1, z_={4: 1.0, 2: 1.3}.get(i, 3.4 if i in (0, len(pts) - 2) else 2.5)) if not near else leg(S, i, a, b, top, bays, spring, floor, fate["step"], fate, rng, fate["keep"], eye=m if near else None, span=(bays[road - 1][0] + .5, bays[road + 1][1] - .5) if near else None); rings(S, i, r, [(p + fate["lined"].get(k, 0), q - fate["lined"].get(k, 0), sp) for k, (p, q, sp) in enumerate(bays) if k not in fate["fallen"]], np.random.default_rng(900 + i), near, (bays[road - 1][0], bays[road + 1][1]) if near else None); holes(S, i, r, L, spring, top, floor, (bays[road - 1][0], bays[road + 1][1]) if near else None); at, probe = r["at"], r["probe"]; dress(S, i, r, bays, top, floor, near, rng)
        total += r["tris"]; print(f"  leg {i}: {r['tris']}{' (the road)' if near else ''}")
        if near:
            for k, (p, q, _) in enumerate(bays):
                for u in (p - PIER / 2,) + ((q + PIER / 2,) if k == len(bays) - 1 else ()): S.anchors.setdefault("piers", []).append([*[round(float(v), 2) for v in at(u, 0)[[0, 2]]], 2.05])
    print(f"aqueduct: {total} triangles")
S_ = lambda rng, U3: U3 * rng.normal(0, .05) + UP * rng.normal(0, .05)
def holes(S, i, r, L, spring, top, floor, span):
    """Where the beams of the scaffolding went in: rows of square black holes, which is what the eye counts to know how tall it is. Only for computers."""
    at, probe, W3 = r["at"], r["probe"], r["W3"]; rng = np.random.default_rng(60 + i); P, N, F = [], [], []
    for q, y in enumerate(np.arange(floor(L / 2) + 2.2, top - 1.2, 1.62)):
        for u in np.arange(.5 + .8 * (q % 2), L - .5, 1.6):
            for s in (-1, 1):
                x, v, e = u + rng.normal(0, .09), y + rng.normal(0, .04), rng.uniform(.065, .10)
                if (span and span[0] < x < span[1]) or rng.random() < .22: continue
                o = DEPTH / 2 + .3
                while o > DEPTH / 2 - .45 and probe(x, v, s * o) > 0: o -= .03
                if o <= DEPTH / 2 - .42 or max(probe(x + a, v + b, s * (o - .12)) for a in (-.25, .25) for b in (-.25, .25)) > 0: continue
                j = len(P); P += [at(x + a * e, v + b * e * 1.15, s * (o + (.045 if r["h"] < .3 else .16))) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; N += [W3 * s] * 4; f = [(j, j + 1, j + 2), (j, j + 2, j + 3)]; F += f if np.cross(P[j + 1] - P[j], P[j + 2] - P[j]) @ W3 * s > 0 else [t[::-1] for t in f]
    if F: P = np.array(P); S.bag.add(f"rich_aqueduct{i}", "core", P, N, F, P[:, :2], (.20, .16, .13, .7), (.9, 0, .1, 0)); r["tris"] += len(F)
def rings(S, i, r, bays, rng, phone=True, span=None):
    """Two rows of bricks on edge around every arch that still has its face: they fan out, and that is how one knows it is an arch."""
    at, probe, W3 = r["at"], r["probe"], r["W3"]; mean = np.array(REG()["sets"]["laterizio"]["mean"])
    for k, (p, q, sp) in enumerate(bays):
        c, r0 = (p + q) / 2, (q - p) / 2 + .02; rough = r["h"] >= .3; lift, deep, skirt = (.15, .85, .42) if rough else (.10, .5, .12) if r.get("far") else (.035, .15, .12)      # far away the wall is a rough sketch of itself: the ring looks for it deeper
        r1 = r0 + rng.uniform(.62, .78); n = 20; t = np.linspace(-.12, np.pi + .12, n + 1); col = np.array(MEND) * rng.uniform(.85, 1.15) * ([1.05, .98, .92] if span is not None and span[0] - .1 < c < span[1] + .1 else [1.62, 1.18, .72])
        for s in (-1, 1):
            shade = r["shade"][int(s > 0)]; P, N, F, uv = [], [], [], []
            for a, b in zip(t, t[1:]):
                m = (a + b) / 2; g = [c - np.cos(m) * (r0 + r1) / 2, sp + np.sin(m) * (r0 + r1) / 2]; o = DEPTH / 2
                while o > DEPTH / 2 - deep - .01 and probe(g[0], g[1], s * o) > 0: o -= .04
                if o <= DEPTH / 2 - deep or probe(c - np.cos(m) * (r0 + skirt), sp + np.sin(m) * (r0 + skirt), s * (o - .25)) > .02: continue
                j = len(P)
                for ang, rad in ((a, r0), (b, r0), (b, r1), (a, r1)): P.append(at(c - np.cos(ang) * rad, sp + np.sin(ang) * rad, s * (o + lift))); N.append(W3 * s); uv.append((rad, ang * r1))
                f = [(j, j + 1, j + 2), (j, j + 2, j + 3)]; F += f if np.cross(P[j + 1] - P[j], P[j + 2] - P[j]) @ W3 * s > 0 else [x[::-1] for x in f]
            here = span is not None and span[0] - .1 < c < span[1] + .1
            if here:      # beside the road one counts them: brick by brick, lime in between
                B, M, T, C, V = [], [], [], [], []
                for lo, hi in ((r0, r0 + .31), (r0 + .325, r0 + .325 + .30)):
                    k_ = int((np.pi + .2) * (lo + hi) / 2 / .062)
                    for z in range(k_):
                        m = -.1 + (np.pi + .2) * (z + .5) / k_; d = .0235 / ((lo + hi) / 2) * rng.uniform(.9, 1.08); a_, b_ = lo + rng.uniform(0, .015), hi - rng.uniform(0, .03); mid = (c - np.cos(m) * (a_ + b_) / 2, sp + np.sin(m) * (a_ + b_) / 2); o = DEPTH / 2 + .1
                        while o > DEPTH / 2 - .10 and probe(*mid, s * o) > 0: o -= .015
                        if o <= DEPTH / 2 - .09 or rng.random() < .04: continue
                        o += .022 + rng.uniform(-.004, .008); j = len(B); B += [at(c - np.cos(m + e) * w_, sp + np.sin(m + e) * w_, s * o) for e, w_ in ((-d, a_), (d, a_), (d, b_), (-d, b_))]; M += [unit(W3 * s + S_(rng, r["U3"]))] * 4; V += [(e, w_) for e, w_ in ((0, a_), (.047, a_), (.047, b_), (0, b_))]; C += [col * rng.uniform(.72, 1.18) * [1, rng.uniform(.9, 1.04), rng.uniform(.84, 1.04)]] * 4; f = [(j, j + 1, j + 2), (j, j + 2, j + 3)]; T += f if np.cross(B[j + 1] - B[j], B[j + 2] - B[j]) @ W3 * s > 0 else [t_[::-1] for t_ in f]
                if T: S.bag.add(f"rich_aqueduct{i}", "cement", B, M, T, V, np.concatenate([np.clip(np.array(C) * shade / np.array(REG()["sets"]["concrete"]["mean"]), 0, 1) ** (1 / 2.2), np.full((len(C), 1), .7)], 1), (.2, 0, .1, 0)); r["tris"] += len(T)
            if F: S.bag.add(("lite_" if here else "" if phone else "rich_") + f"aqueduct{i}", "brick", P, N, F, uv, (*np.clip(col * shade / mean, 0, 1) ** (1 / 2.2), .7), (.2, 0, .1, 0)); r["tris"] += len(F)
def rubble(v):
    """A lump of the core, corners knocked off, half in the earth."""
    def b(p):
        rng = np.random.default_rng(300 + v); D = np.array([(np.cos(a) * np.sin(t), np.cos(t), np.sin(a) * np.sin(t)) for t in (.9, 1.75) for a in np.arange(5) * 2 * np.pi / 5 + t] + [(0, 1, 0)]); P = D * [.17, .13, .13] * rng.uniform(.7, 1.25, (11, 1)) + [0, .05, 0]; F = [t for k in range(5) for j in [(k + 1) % 5] for t in ((k, 10, j), (k, j, k + 5), (j, j + 5, k + 5))]
        for f in F: q = P[list(f)]; n = np.cross(q[1] - q[0], q[2] - q[0]); q = q if n @ (q.mean(0) - [0, .05, 0]) > 0 else q[::-1]; n = unit(np.cross(q[1] - q[0], q[2] - q[0])); p.b.add(p.n, "stone", q, unit(n + unit(q.mean(0)) * .5), [(0, 1, 2)], q[:, [0, 1]] + q[:, [2, 2]], (.9, .9, .9, .5), (.9, 0, 1, .4))
    return b
def dress(S, i, r, bays, top, floor, near, rng):
    """What grows on it and at its feet: capers and ivy down the face, a fig in a crack, high grass where nobody can mow."""
    from .green import hanging, bush
    at, probe, L, W3 = r["at"], r["probe"], r["L"], r["W3"]; seen = i in (2, 3, 4, 5)
    if not seen: return
    keep = S.g.covered.buffer(.25); free = lambda q: not near or not contains_xy(keep, q[0], q[2])      # people walk there: nothing roots in a pavement
    def crest(u, w=0.0):
        y = top + .6
        while y > floor(u) + 3 and probe(u, y, w) > 0: y -= .25
        return y
    for _ in range(int(L * {3: 1.1, 4: .8}.get(i, .35))):
        u, o = rng.uniform(.5, L - .5), rng.uniform(-1.2, 1.2); y = crest(u, o)
        if y < floor(u) + 4: continue
        if rng.random() < .8: S.G.rough(at(u, y - .1, o), rng, .8)
        else: s = -1 if rng.random() < .75 else 1; S.parts.place(f"creeper{int(rng.integers(3))}", hanging(20 + int(rng.integers(3))), at(u, y - .1, s * (DEPTH / 2 - .15)), float(np.arctan2(W3[0] * s, W3[2] * s)), rng.uniform(.9, 2.0), "#ffffff", rng.random())
    for _ in range({3: 4, 4: 6}.get(i, 3)): u = rng.uniform(4, L - 4); y = crest(u); v = int(rng.integers(2)); y > floor(u) + 5 and S.parts.place(f"bramble{v}", bush("ivy" if v else "shrub", 90 + v, 26, (.8, .42, .7), .5), at(u, y - .25, rng.uniform(-.9, .3)), rng.uniform(0, 6), (rng.uniform(1.5, 2.6), rng.uniform(2.0, 3.6), rng.uniform(1.5, 2.4)), "#ffffff", rng.random())
    for k, (p, q, _) in enumerate(bays):
        for u0 in (p - PIER / 2,) + ((q + PIER / 2,) if k == len(bays) - 1 else ()):
            for _ in range(7 if near else 0):      # what fell from it is still there
                s = -1 if rng.random() < .7 else 1; u, o = u0 + rng.normal(0, 1.5), s * (DEPTH / 2 + .15 + abs(rng.normal(0, .55))); g = floor(float(np.clip(u, 0, L))); v = int(rng.integers(3)); free(at(u, g, o)) and S.parts.place(f"rubble{v}", rubble(v), at(u, g - .03, o), rng.uniform(0, 6), rng.uniform(.5, 1.6) * (1 if rng.random() < .8 else 1.7), str(rng.choice(["#8d7a64", "#7d6552", "#96866f", "#84604a"])), rng.random())
            for _ in range(9 if near else 6 if i == 4 else 3):
                s = -1 if rng.random() < .8 else 1; u, o = u0 + rng.uniform(-2.4, 2.4), s * (DEPTH / 2 + abs(rng.normal(.25, .5))); g = floor(float(np.clip(u, 0, L)))
                if not free(at(u, g, o)): continue
                if rng.random() < .16: v = int(rng.integers(2)); S.parts.place(f"bramble{v}", bush("ivy" if v else "shrub", 90 + v, 26, (.8, .42, .7), .5), at(u, g - .1, o), rng.uniform(0, 6), rng.uniform(.8, 1.9), "#ffffff", rng.random())
                else: S.G.rough(at(u, g - .02, o), rng, 1.3)
