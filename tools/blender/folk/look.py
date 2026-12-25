"""A line-up of the cast, to judge it. No GPU, no Blender: a few thousand triangles are nothing.
   uv run --with numpy --with pillow python tools/blender/folk/look.py <cast dir> <moves dir> <picture.jpg> [--lod 0] [--px 420] [--turn 25] who[:move[:phase]] ..."""
import sys, os, math, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moves
A = sys.argv[1:]; opt = lambda n, d: (lambda i: (A.pop(i), A.pop(i))[1])(A.index(n)) if n in A else d
L, PX, TURN, COLS = int(opt("--lod", 0)), int(opt("--px", 420)), float(opt("--turn", 25)), int(opt("--cols", 7)); D, M, OUT, WHO = A[0], A[1], A[2], A[3:]
PAL = [((.36, .215, .155), (.03, .024, .02), (.09, .13, .2), (.06, .07, .1), (.05, .045, .04), (.3, .28, .24), (.5, .48, .45), (.03, .03, .035)), ((.33, .19, .13), (.16, .15, .14), (.13, .10, .06), (.05, .05, .055), (.06, .04, .03), (.22, .05, .04), (.5, .48, .45), (.03, .03, .035)), ((.4, .25, .18), (.10, .05, .025), (.30, .16, .10), (.07, .09, .14), (.3, .29, .27), (.10, .13, .10), (.5, .48, .45), (.03, .03, .035))]


def draw(V, F, C, turn, w, h, tall=2.0):
    a = math.radians(turn); c, s = math.cos(a), math.sin(a); V = V @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); n = np.zeros_like(V); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(n, F[:, i], g) for i in range(3)]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    sun = np.array([-.55, -.62, .56]); lit = np.clip(n @ sun, 0, 1)[:, None] * np.array([2.5, 2.2, 1.8]) + (.5 + .5 * n[:, 2:3]) * np.array([.55, .68, .85]) + .18; col = C * lit; k = h / tall; P = np.stack([V[:, 0] * k + w / 2, h - 10 - V[:, 2] * k], 1); Z = np.full((h, w), 9.); im = np.tile(np.array([.42, .40, .38]), (h, w, 1)) * np.linspace(1.15, .8, h)[:, None, None]; front = g[:, 1] < 0
    for f in F[front]:
        p = P[f]; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w - 1), min(y1, h - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); d = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(d) < 1e-9: continue
        a_ = ((p[1, 1] - p[2, 1]) * (X - p[2, 0]) + (p[2, 0] - p[1, 0]) * (Y - p[2, 1])) / d; b_ = ((p[2, 1] - p[0, 1]) * (X - p[2, 0]) + (p[0, 0] - p[2, 0]) * (Y - p[2, 1])) / d; c_ = 1 - a_ - b_; z = a_ * V[f[0], 1] + b_ * V[f[1], 1] + c_ * V[f[2], 1]; sub = Z[y0:y1 + 1, x0:x1 + 1]; on = (a_ >= -.001) & (b_ >= -.001) & (c_ >= -.001) & (z < sub); sub[on] = z[on]; im[y0:y1 + 1, x0:x1 + 1][on] = (a_[..., None] * col[f[0]] + b_[..., None] * col[f[1]] + c_[..., None] * col[f[2]])[on]
    return im


tiles = []
for i, w in enumerate(WHO):
    who, mv, ph, *_ = (w + "::").split(":"); z = np.load(f"{D}/{who}.npz"); V = z[f"V{L}"] if not mv else moves.skin(z, L, np.load(f"{M}/{mv}.npz"), float(ph or 0)); C = np.array(PAL[i % 3])[z[f"R{L}"]] * z[f"S{L}"]; tiles.append(draw(V, z[f"F{L}"], C, TURN, int(PX * .62), PX)[::1])
while len(tiles) % COLS and len(tiles) > COLS: tiles.append(np.zeros_like(tiles[0]))
im = np.vstack([np.hstack(tiles[k:k + COLS]) for k in range(0, len(tiles), COLS)]); im = np.clip(im, 0, 1.2); im = im * .55; im = im / (im + .35) * 1.28; Image.fromarray((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype("u1")).save(OUT, quality=88)
