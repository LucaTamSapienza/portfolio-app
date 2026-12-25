"""The aqueduct, as eighteen centuries left it. Not a drawing with a thickness: a solid, carved out of a field of distances.
First the arcade as it was built, then what happened to it: brick linings that shored up weak arches, walled bays, buttresses,
facing that fell off the core, bays that came down and left a stump, feet gnawed by water and goats, earth heaped against them.
The surface is walked by naive surface nets; light from the real sky is measured at every vertex, so vaults are dark because
they are vaults. Metres: `u` along a leg, `y` up, `w` out of it."""
import json
from pathlib import Path
import numpy as np
from shapely import contains_xy
from .mesh import UP, v3, unit, srgb2lin

PIER, SPAN, DEPTH = 3.35, 5.55, 3.15
PITCH = PIER + SPAN
CROWN = 4.7                      # masonry between the crown of an arch and the top of the ruin
# albedo wanted (linear) for what is still faced with brick, for the bare core, for the repairs, for the earth at its feet
BRICK, CORE, MEND, EARTH = (.300, .200, .142), (.225, .165, .118), (.330, .190, .125), (.150, .118, .078)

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
STRAY = .13      # metres a corner may stand off the wall it was cut from
def rest(V, W, h):
    """Fewer triangles must not mean longer thorns: a corner that left the wall goes back to it."""
    from scipy.spatial import cKDTree
    d, i = cKDTree(W).query(V); far = d * h > STRAY; V = np.where(far[:, None], W[i], V); return V, int(far.sum())
def leg(S, i, a, b, top, bays, spring, floor, h, fate, rng, keep=1.0, chunk="aqueduct", eye=None):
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
    near = noise(rng, (len(X),), h, 6)[:, None, None]; gnaw = np.exp(-((y - gr - 1.9) / 1.5) ** 2) * np.clip(.18 + .7 * near, 0, 1) * .75 * calm; grain = n1 * .35 + n2 * .35 + chip * .6      # soft where water licked it, square where a block went
    body = np.maximum(body, room[..., None] + grain * (.03 + .24 * bare) - .16 * (np.abs(y - sill) < .27) * (1 - bare)); body = body + gnaw * np.clip(.6 + chip * .9, 0, 1.6) * .55 + np.exp(-np.maximum(y - gr - .4, 0) / 2.2) * np.where(chip > .30, .17, 0) * calm + grain * (.025 + .17 * bare + .12 * wound)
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
    V, F = nets(G); y_ = Y[0] + V[:, 1] * h; gg = np.interp(X[0] + V[:, 0] * h, X, gr[:, 0, 0]); F = F[(y_[F] > gg[F] - .25).any(1)]; use = np.unique(F); new = -np.ones(len(V), int); new[use] = np.arange(len(use)); V, F = V[use], new[F]; whole = V; V, F = thin(V, F, keep); V, back = rest(V, whole, h)
    n = np.stack([sample(np.gradient(G, axis=k), V) for k in range(3)], 1); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); flip = (fn * n[F].mean(1)).sum(1) < 0
    if flip.mean() > .5: F = F[:, ::-1]; fn = -fn
    E = light(S, G, V, n, h, (U3, W3), floor); lx, ly, lw = X[0] + V[:, 0] * h, Y[0] + V[:, 1] * h, W[0] + V[:, 2] * h; P = v3(a[0], 0, a[1]) + lx[:, None] * U3 + ly[:, None] * UP + lw[:, None] * W3; NN = n[:, :1] * U3 + n[:, 1:2] * UP + n[:, 2:] * W3
    fg = lambda A: sample(np.asarray(A, "f4"), V); naked, new_, dirt = fg(core), fg(kind), fg(soil); gl = np.interp(lx, X, gr[:, 0, 0]); blot = fg(np.broadcast_to(slow, sh)); fine = fg(n2)
    alb = np.array(BRICK) * (1 - naked[:, None]) + np.array(CORE) * naked[:, None]; alb = alb * (1 - new_[:, None]) + np.array(MEND) * new_[:, None]; alb = alb * (1 + .16 * blot + .13 * fine)[:, None]
    # rain runs down from the crest and leaves it black; the feet are the colour of the field
    soot = ease(3.2, .2, top - ly) * .30 + .16 * ease(.2, .8, blot); alb = alb * (1 - soot)[:, None] * np.where(soot[:, None] > 0, 1 - soot[:, None] * np.array([.12, .02, -.08]), 1); e = np.maximum(ease(.75, .05, ly - gl) * .6, dirt); alb = alb * (1 - e[:, None]) + np.array(EARTH) * e[:, None]
    # two materials: bricks, and the rubble they were hiding
    rough = np.maximum(naked, dirt)[F].mean(1) > .5; ax = np.abs(np.stack([n[F].mean(1)[:, k] for k in range(3)], 1)).argmax(1); reg = REG(); tris = 0
    for mat, m in (("brick", ~rough), ("tuff", rough)):
        mean = np.array(reg["sets"][reg["materials"][mat]["set"]]["mean"])
        for axis in range(3):
            f = F[m & (ax == axis)]
            if not len(f): continue
            ids, inv = np.unique(f, return_inverse=True); q = inv.reshape(-1, 3); uv = {0: np.stack([lw[ids] + 7, ly[ids]], 1), 1: np.stack([lw[ids] + 3, lx[ids]], 1), 2: np.stack([lx[ids], ly[ids]], 1)}[axis]; t = np.clip(alb[ids] * E[ids] / mean, 0, 1) ** (1 / 2.2); S.bag.add(f"{chunk}{i}", mat, P[ids], NN[ids], q, uv, np.concatenate([t, np.full((len(t), 1), .7)], 1), (.25, 0, .15, 0)); tris += len(q)
    probe = lambda u_, y_, w_=0.0: float(sample(G, np.array([[(u_ - X[0]) / h, (y_ - Y[0]) / h, (w_ - W[0]) / h]]))[0]); return dict(L=L, U3=U3, W3=W3, at=lambda u_, y_, o=0.0: v3(a[0], 0, a[1]) + U3 * u_ + UP * y_ + W3 * o, probe=probe, tris=tris, runs=runs, G=G, axes=(X, Y, W), core=core, h=h, gr=gr[:, 0, 0], shade=[E[(n[:, 2] * k > .8) & (ly > gl + 8)].mean(0) for k in (-1, 1)])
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
        rng = np.random.default_rng(520 + i); L = float(np.linalg.norm(b - a)); U = (b - a) / L; near = i == own; floor = (lambda u: float(S.plan.y(*(a + U * u)))) if near else (lambda u: ground_y(S, *(a + U * u), base)); spring = top - CROWN - SPAN / 2; fate = dict(FATE[i % len(FATE)])
        if near:
            m = float((c - a) @ U); bays = [(m - half, m + half, top - 5.6 - half)]; x = m + half
            while x + PITCH < L + .6: bays.append((x + PIER, x + PITCH, spring)); x += PITCH
            x = m - half
            while x - PITCH > -.6: bays.insert(0, (x - PITCH, x - PIER, spring)); x -= PITCH
            road = next(k for k, q in enumerate(bays) if abs((q[0] + q[1]) / 2 - m) < .1); fate["quiet"] = set(range(max(0, road - 3), road + 2)); fate["fallen"] = {road + 3: 11.5, road + 4: 0} if road + 4 < len(bays) else {}; fate["lined"] = {road + 2: .5, 0: .5}; fate["props"] = {road + 2: (10, -1)}
        else: n = int((L - PIER) // PITCH); o = (L - n * PITCH - PIER) / 2; bays = [(o + PIER + k * PITCH, o + (k + 1) * PITCH, spring) for k in range(n)]
        for k in ("fallen", "lined", "walled", "props"): fate[k] = {q: v for q, v in fate.get(k, {}).items() if 0 <= q < len(bays)}
        r = leg(S, i, a, b, top, bays, spring, floor, fate["step"], fate, rng, fate["keep"], eye=m if near else None); near and (masonry(S, r, bays, road, m, top), voussoirs(S, r, bays, road)); (near or i in (2, 4)) and rings(S, i, r, [(p + fate["lined"].get(k, 0), q - fate["lined"].get(k, 0), sp) for k, (p, q, sp) in enumerate(bays) if k not in fate["fallen"]], rng); at, probe = r["at"], r["probe"]; dress(S, i, r, bays, top, floor, near, rng)
        total += r["tris"]; print(f"  leg {i}: {r['tris']}{' (the road)' if near else ''}")
        if near:
            for k, (p, q, _) in enumerate(bays):
                for u in (p - PIER / 2,) + ((q + PIER / 2,) if k == len(bays) - 1 else ()): S.anchors.setdefault("piers", []).append([*[round(float(v), 2) for v in at(u, 0)[[0, 2]]], 2.05])
    print(f"aqueduct: {total} triangles")
COURSE, TILE = .078, .29      # a Roman brick is four centimetres and the lime almost as much again: here one course in two is drawn
def masonry(S, r, bays, road, m, top):
    """The bricks one can touch: on the piers beside the road every one that is still there, and that stands out more or less than the one next to it.
    Holes are where they fell in groups; every metre and a half a course of tiles twice as long ties the wall. The core shows its rubble.
    Nothing is hidden under them that a phone would miss: its name keeps it off small screens."""
    G, (X, Y, W), h, at, U3, W3 = r["G"], r["axes"], r["h"], r["at"], r["U3"], r["W3"]; rng = np.random.default_rng(77); lo = np.array([X[0], Y[0], W[0]]); mean = .42; out = []
    grid = lambda q: (q - lo) / h
    def cast(q, d, far=1.5, n=30):
        """From points outside the wall inwards along `d`: how deep the wall is, or nan."""
        t = np.linspace(0, far, n); f = np.stack([sample(G, grid(q + d * k)) for k in t], 1); hit = f < 0; j = hit.argmax(1); ok = hit.any(1) & (j > 0); j = np.maximum(j, 1); k = np.arange(len(q)); a, b = f[k, j - 1], f[k, j]; return np.where(ok, t[j - 1] + (t[1] - t[0]) * a / np.maximum(a - b, 1e-6), np.nan)
    faces = []      # origin of the sheet (outside the wall), the way along it, the way into it, its width, how high it is kept
    for k in range(road - 1, road + 3):
        if not 0 < k <= len(bays): continue
        p0, p1 = bays[k - 1][1], (bays[k][0] if k < len(bays) else bays[k - 1][1] + PIER); beside = k in (road, road + 1); tall = 10.5 if beside else 7.0
        for s in (-1, 1): faces.append(((p0 - .3, s * (DEPTH / 2 + .75)), (1, 0), (0, -s), p1 - p0 + .6, tall if s < 0 or beside else 0, W3 * s))
        for s, u in ((-1, p0), (1, p1)): faces.append(((u + s * .75, -DEPTH / 2 - .3), (0, 1), (-s, 0), DEPTH + .6, tall if beside else 6.0, U3 * s))
    for (u0, w0), along, into, wide, tall, N in faces:
        if tall <= 0: continue
        foot = float(np.interp(u0, X, r["gr"])) - .1; y = foot; row = 0; lay = rng.integers(1 << 30); seed = np.random.default_rng(lay); nx, ny = int(wide / .1) + 3, int(tall / .1) + 6; lack = fbm(seed, (nx, ny), .1, (1.0, .7), 3); lift = fbm(seed, (nx, ny), .1, .9, 2); tone = fbm(seed, (nx, ny), .1, 1.6, 2)
        rows = []
        while y < foot + tall:
            tie = row % 20 == 11; hh = COURSE * (1.35 if tie else 1); x = -rng.random() * TILE
            while x < wide: l = TILE * (2.0 if tie else 1) * rng.uniform(.62, 1.28); rows.append((x + l / 2, y + hh / 2, l, hh, tie)); x += l
            y += hh; row += 1
        R = np.array(rows, float); x, yy, l, hh, tie = R.T; q = np.stack([u0 + along[0] * x, yy, w0 + along[1] * x], 1); d = np.array([into[0], 0, into[1]], float); e = np.array([along[0], 0, along[1]], float)
        deep = np.stack([cast(q + e * k[:, None], d) for k in (-l * .42, 0 * l, l * .42)], 1); flat = np.ptp(deep, axis=1) < .13; z = np.nanmin(np.where(np.isnan(deep), 9, deep), 1); hit = q + d * z[:, None]; naked = sample(np.asarray(r["core"], "f4"), grid(hit + d * .1)) > .5
        pick = lambda A: A[np.clip((x / .1).astype(int), 0, nx - 1), np.clip(((yy - foot) / .1).astype(int), 0, ny - 1)]; gap = pick(lack); high = ease(tall * .62, tall, yy - foot); dice = rng.random(len(x))
        there = flat & (z < 8) & np.where(naked, dice > .40 + .4 * high, (gap < .30 + .25 * tie - .55 * high) & (dice > .05 + .5 * high)); s = np.flatnonzero(there); n = len(s); one = rng.random(n); rough = naked[s]
        # how far each stands out: a slow wave, the hand of who laid it, and now and then one that is halfway out
        o = np.where(rough, rng.uniform(.0, .045, n), .012 + .022 * np.clip(pick(lift)[s] + .3, 0, 1.2) + rng.uniform(0, .016, n) + .022 * tie[s] + .03 * (one > .95)); c = hit[s] - d * o[:, None]; hl = l[s] / 2 - .007 - np.where(rough, rng.uniform(.0, .07, n), 0); hv = hh[s] / 2 - np.where(rough, .0, .0105); turn = np.where(rough, .16, .035)
        E = light(S, G, grid(hit[s] - d * .05), np.broadcast_to(-d, (n, 3)), h, (U3, W3), None); h1 = rng.random(n); base = np.where(h1[:, None] < .60, (.300, .172, .108), np.where(h1[:, None] < .86, (.335, .226, .146), (.205, .118, .080))); base = np.where(tie[s][:, None] > 0, (.350, .245, .158), base); base = np.where(rough[:, None], np.array(CORE) * [1.12, .95, .80] * rng.uniform(.66, .98, (n, 1)), base)
        low = np.exp(-np.maximum(yy[s] - foot - .1, 0) / .5)[:, None]; T = base * (1 + .16 * rng.normal(size=(n, 1))) * (1 + .22 * pick(tone)[s])[:, None]; T = (T * (1 - .55 * low) + np.array(EARTH) * .55 * low) * E / mean
        # the face, a hair rounder than a box, and its four sides that go dark into the wall
        a = c + e * hl[:, None] * 0; ex, ey = np.array([-1, 1, 1, -1]), np.array([-1, -1, 1, 1]); jit = lambda k: rng.normal(0, 1, (n, 4)) * k
        su = ex * hl[:, None] * (1 + jit(.03)); sv = ey * hv[:, None] * (1 + jit(.05)) + su * (rng.normal(0, 1, n) * turn * .35)[:, None]; dz = jit(1) * np.where(rough, .016, .003)[:, None]
        front = c[:, None] + su[..., None] * e + sv[..., None] * UP3 + dz[..., None] * d; rear = front + d * (.10 + o)[:, None, None]
        def world(q): q = q.reshape(-1, 3); return at(0, 0) + q[:, :1] * U3 + q[:, 1:2] * UP + q[:, 2:] * W3
        eW = along[0] * U3 + along[1] * W3; sg = np.sign(np.cross(eW, UP) @ N); uv0 = rng.uniform(0, 2.5, (n, 1, 2)); fc = np.stack([su, sv], -1) + uv0; quads = [(front, np.broadcast_to(N, (n, 4, 3)), fc, np.ones((n, 4)))]
        for p, q_, nn, kk in ((0, 1, -UP, .42), (1, 2, eW, .62), (2, 3, UP, 1.12), (3, 0, -eW, .62)): quads.append((np.stack([front[:, p], rear[:, p], rear[:, q_], front[:, q_]], 1), np.broadcast_to(unit(nn + N * .35), (n, 4, 3)), np.stack([fc[:, p], fc[:, p] + .1, fc[:, q_] + .1, fc[:, q_]], 1), np.broadcast_to([kk, .22, .22, kk], (n, 4))))
        for V, Nn, uv, k in quads:
            P = world(V); f = np.arange(n)[:, None, None] * 4 + np.array([(0, 1, 2), (0, 2, 3)]); f = f.reshape(-1, 3); g = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]); f = np.where(((g * Nn.reshape(-1, 3)[f[:, 0]]).sum(1) < 0)[:, None], f[:, ::-1], f); t = np.clip(np.repeat(T, 4, 0) * k.reshape(-1, 1), 0, 1) ** (1 / 2.2)
            out.append(n * 2); S.bag.add("farbricks", "cement", P, Nn.reshape(-1, 3), f, uv.reshape(-1, 2), np.concatenate([t, np.full((len(t), 1), .7)], 1), (.1, 0, .1, 0))
    print(f"masonry: {sum(out)} triangles, {sum(out) // 10} bricks")
def voussoirs(S, r, bays, road):
    """The arches beside the road, ring over ring of bricks on edge, one by one: they fan out, lean on each other, and some went down in the night. Not on a phone."""
    G, (X, Y, W), h, at, U3, W3 = r["G"], r["axes"], r["h"], r["at"], r["U3"], r["W3"]; rng = np.random.default_rng(78); lo = np.array([X[0], Y[0], W[0]]); look = lambda q: sample(G, (q - lo) / h); count = 0
    for k in range(max(0, road - 1), min(len(bays), road + 3)):
        p, q, sp = bays[k]; c = (p + q) / 2
        for s in (-1, 1):
            for row in range(2):
                r0 = (q - p) / 2 + .02 + row * .305; n = int((np.pi + .16) * r0 / .088); step = (np.pi + .16) / n; m = np.linspace(-.08, np.pi + .08, n, endpoint=False) + step / 2 + rng.normal(0, .05, n) * step; rad = r0 + .145 + rng.normal(0, .006, n); R = np.stack([-np.cos(m), np.sin(m)], 1); T = np.stack([np.sin(m), np.cos(m)], 1); C = np.array([c, sp]) + R * rad[:, None]
                # how deep the wall is here, all along the brick: where it fell there is nothing to stand on
                deep = np.linspace(.35, -.30, 27); D = np.full((3, n), np.nan)
                for j, e in enumerate((-.11, 0, .11)):
                    Q = C + R * e; f = np.stack([look(np.concatenate([Q, np.full((n, 1), s * (DEPTH / 2 + d))], 1)[:, [0, 1, 2]]) for d in deep], 1) < 0; ok = f.any(1) & ~f[:, 0]; D[j] = np.where(ok, deep[f.argmax(1)], np.nan)
                there = ~np.isnan(D).any(0) & (np.ptp(D, axis=0) < .14) & (rng.random(n) > .05) & (np.convolve(rng.normal(size=n + 8), np.ones(9) / 3, "valid") > -1.45); i = np.flatnonzero(there); z = len(i)
                if not z: continue
                out = np.nanmax(D[:, i], 0) + .022 + .014 * row + rng.uniform(0, .018, z) + .022 * (rng.random(z) > .93); hl, hw = .137 * rng.uniform(.90, 1.04, z), step * r0 / 2 - .009
                N = np.array([0, 0, s], float); hit = np.concatenate([C[i], (s * (DEPTH / 2 + out))[:, None]], 1); E = light(S, G, (hit - lo) / h, np.broadcast_to(N, (z, 3)), h, (U3, W3), None); die = rng.random((z, 1)); base = np.where(die < .62, (.330, .185, .115), np.where(die < .86, (.355, .235, .150), (.215, .122, .082))) * (1 + .15 * rng.normal(size=(z, 1))) * E / .42
                R3, T3 = (np.concatenate([v[i], np.zeros((z, 1))], 1) for v in (R, T)); a, b = np.array([-1, 1, 1, -1]), np.array([-1, -1, 1, 1]); wide = hw * (1 + a * .145 / r0)      # a hair wider at the far end, like the wedge of lime between them
                front = hit[:, None] + R3[:, None] * (a * hl[:, None])[..., None] + T3[:, None] * (b * wide)[..., None] + N * rng.normal(0, .003, (z, 4))[..., None]; rear = front - N * (.10 + out)[:, None, None]; uv0 = rng.uniform(0, 2.5, (z, 1, 2)); fc = np.stack([a * hl[:, None], np.broadcast_to(b * wide, (z, 4))], -1) + uv0
                faces = [(front, np.broadcast_to(N, (z, 3)), fc, np.ones(4))]
                for u, v, way in ((0, 1, -T3), (1, 2, R3), (2, 3, T3), (3, 0, -R3)): lit = .72 + .40 * way[:, 1]; faces.append((np.stack([front[:, u], rear[:, u], rear[:, v], front[:, v]], 1), way + N * .35, np.stack([fc[:, u], fc[:, u] + .1, fc[:, v] + .1, fc[:, v]], 1), np.stack([lit, .22 + 0 * lit, .22 + 0 * lit, lit], 1)))
                for V, way, uv, dim in faces:
                    V = V.reshape(-1, 3); P = at(0, 0) + V[:, :1] * U3 + V[:, 1:2] * UP + V[:, 2:] * W3; Nw = np.repeat(way[:, :1] * U3 + way[:, 1:2] * UP + way[:, 2:] * W3, 4, 0); Nw = Nw / np.linalg.norm(Nw, axis=1)[:, None]; f = (np.arange(z)[:, None, None] * 4 + np.array([(0, 1, 2), (0, 2, 3)])).reshape(-1, 3); g = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]); f = np.where(((g * Nw[f[:, 0]]).sum(1) < 0)[:, None], f[:, ::-1], f)
                    t = np.clip(np.repeat(base, 4, 0) * np.broadcast_to(dim, (z, 4)).reshape(-1, 1), 0, 1) ** (1 / 2.2); S.bag.add("farbricks", "cement", P, Nw, f, uv.reshape(-1, 2), np.concatenate([t, np.full((len(t), 1), .7)], 1), (.1, 0, .1, 0))
                count += z
    print(f"arches: {count} bricks on edge")
UP3 = np.array([0., 1., 0.])
def rings(S, i, r, bays, rng):
    """Two rows of bricks on edge around every arch that still has its face: they fan out, and that is how one knows it is an arch."""
    at, probe, W3 = r["at"], r["probe"], r["W3"]; mean = np.array(REG()["sets"]["laterizio"]["mean"])
    for k, (p, q, sp) in enumerate(bays):
        c, r0 = (p + q) / 2, (q - p) / 2 + .02; r1 = r0 + rng.uniform(.62, .78); n = 20; t = np.linspace(-.12, np.pi + .12, n + 1); col = np.array(MEND) * rng.uniform(.85, 1.15) * [1.05, .98, .92]
        for s in (-1, 1):
            shade = r["shade"][int(s > 0)]; P, N, F, uv = [], [], [], []
            for a, b in zip(t, t[1:]):
                m = (a + b) / 2; g = [c - np.cos(m) * (r0 + r1) / 2, sp + np.sin(m) * (r0 + r1) / 2]; o = DEPTH / 2
                while o > DEPTH / 2 - .16 and probe(g[0], g[1], s * o) > 0: o -= .04
                if o <= DEPTH / 2 - .15 or probe(c - np.cos(m) * (r0 + .12), sp + np.sin(m) * (r0 + .12), s * (o - .25)) > .02: continue
                j = len(P)
                for ang, rad in ((a, r0), (b, r0), (b, r1), (a, r1)): P.append(at(c - np.cos(ang) * rad, sp + np.sin(ang) * rad, s * (o + .035))); N.append(W3 * s); uv.append((rad, ang * r1))
                f = [(j, j + 1, j + 2), (j, j + 2, j + 3)]; F += f if np.cross(P[j + 1] - P[j], P[j + 2] - P[j]) @ W3 * s > 0 else [x[::-1] for x in f]
            if F: S.bag.add(f"aqueduct{i}", "brick", P, N, F, uv, (*np.clip(col * shade / mean, 0, 1) ** (1 / 2.2), .7), (.2, 0, .1, 0)); r["tris"] += len(F)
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
