"""Real dirt of the real wall: unrolls the scan of the facade (CC BY, see CREDITS.md) along the arc and keeps its broad colours.
uvrun.sh stains.py SCANDIR out.png [--check sheet.png]    SCANDIR holds mesh.npz and img0..3.jpeg"""

import sys, pathlib, numpy as np
from PIL import Image
from scipy.optimize import minimize
from scipy.ndimage import gaussian_filter, distance_transform_edt

D = pathlib.Path(sys.argv[1])
Z = np.load(D / "mesh.npz")
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
P = np.concatenate([Z[f"{k}P"] for k in range(4)])
N = nz(np.concatenate([Z[f"{k}N"] for k in range(4)]))
C = []
for k in range(4):
    I = np.asarray(Image.open(D / f"img{int(Z[f'{k}m'])}.jpeg" if False else D / f"img{k}.jpeg").convert("RGB"), "f4") / 255
    u = Z[f"{k}uv"] % 1
    C.append(I[(u[:, 1] * 1023).astype(int), (u[:, 0] * 1023).astype(int)])
C = np.concatenate(C)


# up: the direction that the normals of a curved, plumb wall avoid
def cost(a):
    u = np.array([np.sin(a[0]), np.cos(a[0]) * np.cos(a[1]), np.cos(a[0]) * np.sin(a[1])])
    d = N @ u
    return -np.exp(-((d / 0.06) ** 2)).mean()


best = min((minimize(cost, (x, y), method="Nelder-Mead") for x in (-0.2, 0, 0.2) for y in np.linspace(-1.6, 1.6, 9)), key=lambda r: r.fun)
a = best.x
up = np.array([np.sin(a[0]), np.cos(a[0]) * np.cos(a[1]), np.cos(a[0]) * np.sin(a[1])])
print("up", up.round(3), "score", round(-best.fun, 3))
np.savez(D / "frame.npz", up=up)
x = nz(np.cross(up, [0, 0, 1.0]))
f = np.cross(x, up)
Q = np.stack([P @ x, P @ up, P @ f], 1)
print("box", Q.min(0).round(1), Q.max(0).round(1))
M = np.stack([N @ x, N @ up, N @ f], 1)
wall = np.abs(M[:, 1]) < 0.12
# the face of the wall in plan: a smooth curve through the most crowded front, pulled in from outliers
X, Zf = Q[wall, 0], Q[wall, 2]
keep = np.ones(len(X), bool)
c = np.polyfit(X, Zf, 2)
for t in (3, 2, 1.4, 1.0, 0.8, 0.7, 0.7):
    r = Zf - np.polyval(c, X)
    keep = (r > -t) & (r < t * 0.7)
    c = np.polyfit(X[keep], Zf[keep], 4 if t < 1.5 else 2)
gx = np.linspace(-22, 33, 4000)
gz = np.polyval(c, gx)
arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(gx), np.diff(gz)))])
s = np.interp(Q[:, 0], gx, arc)
dep = (Q[:, 2] - np.polyval(c, Q[:, 0])) / np.sqrt(1 + np.polyval(np.polyder(c), Q[:, 0]) ** 2)
from numba import njit


@njit(fastmath=True)
def draw(S, Y, Dp, UV, F, I, W, H, px, y0):
    img = np.zeros((H, W, 3), np.float32)
    zb = np.full((H, W), -9.0, np.float32)
    n = I.shape[0]
    for t in range(len(F)):
        a, b, c = F[t]
        ax, ay, bx, by, cx, cy = S[a] / px, (y0 - Y[a]) / px, S[b] / px, (y0 - Y[b]) / px, S[c] / px, (y0 - Y[c]) / px
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9 or max(ax, bx, cx) - min(ax, bx, cx) > 60:
            continue
        for j in range(max(0, int(min(ay, by, cy))), min(H, int(max(ay, by, cy)) + 2)):
            for i in range(max(0, int(min(ax, bx, cx))), min(W, int(max(ax, bx, cx)) + 2)):
                u = ((by - cy) * (i - cx) + (cx - bx) * (j - cy)) / den
                v = ((cy - ay) * (i - cx) + (ax - cx) * (j - cy)) / den
                w = 1 - u - v
                if min(u, v, w) < -0.02:
                    continue
                d = u * Dp[a] + v * Dp[b] + w * Dp[c]
                if d > zb[j, i] and d < 1.2:
                    zb[j, i] = d
                    p = int(((u * UV[a, 1] + v * UV[b, 1] + w * UV[c, 1]) % 1) * (n - 1))
                    q = int(((u * UV[a, 0] + v * UV[b, 0] + w * UV[c, 0]) % 1) * (n - 1))
                    img[j, i] = I[p, q]
    return img, zb


px, W, H = 0.024, int(arc[-1] / 0.024), int(27 / 0.024)
img, zb = np.zeros((H, W, 3), "f4"), np.full((H, W), -9.0, "f4")
o = 0
for k in range(4):
    n = len(Z[f"{k}P"])
    I = np.asarray(Image.open(D / f"img{k}.jpeg").convert("RGB"), "f4") / 255
    a, b = draw(
        s[o : o + n].astype("f4"),
        Q[o : o + n, 1].astype("f4"),
        dep[o : o + n].astype("f4"),
        Z[f"{k}uv"].astype("f4"),
        Z[f"{k}F"].astype("i4"),
        I,
        W,
        H,
        px,
        26.0,
    )
    m = b > zb
    img[m] = a[m]
    zb[m] = b[m]
    o += n
Image.fromarray((img * 255).astype("u1")).save(D / "unrolled.png")
np.savez(D / "unrolled.npz", img=img.astype("f2"), z=zb.astype("f2"), px=px)
print("unrolled", img.shape, "seen", (zb > -8).mean().round(2))
# ---- the stains: nine real bays, straightened to the plan, arches and holes healed from what stands around them
from scipy.ndimage import map_coordinates, binary_dilation
from plan import W as BAY, FLOOR, TOP

K = W / 1800
EDGE = np.array([469, 571, 672, 776, 880, 981, 1083, 1184, 1287, 1393]) * K
YS = np.array([825, 680, 500, 312, 95]) * K
FL = np.array([*FLOOR, TOP])
w, h = 1152, 512
u = (np.arange(w) + 0.5) / w * 9
v = TOP * (1 - (np.arange(h) + 0.5) / h)
sx = np.interp(u, np.arange(10), EDGE)
sy = np.interp(v, FL, YS)
gy, gx = np.meshgrid(sy, sx, indexing="ij")
im = np.stack([map_coordinates(gaussian_filter(img[..., k], 1.2), (gy, gx), order=1) for k in range(3)], -1)
lum = im.mean(-1)
xx = (u % 1 - 0.5) * BAY
hole = np.zeros((h, w), bool)
for f, (sill, spring) in enumerate(((0, 4.95), (1.95, 6.3), (1.9, 6.2))):
    yy = v[:, None] - FLOOR[f]
    hole |= (yy > sill - 0.1) & np.where(yy > spring, np.hypot(xx[None], yy - spring) < 2.3, np.abs(xx)[None] < 2.25) & (yy < 9.5)
hole |= (np.abs(v[:, None] - FLOOR[3] - 6.0) < 2.0) & (np.abs(xx)[None] < 1.6) & ((u % 2 < 1)[None])
bad = binary_dilation(hole | (lum < 0.16) | (lum > 0.80), iterations=3)
lin = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4)
ok = (~bad).astype("f4")
out = np.zeros_like(lin)
got = np.zeros((h, w, 1), "f4")
for sg in (1.0, 3.0, 8.0, 20.0, 60.0):  # nearest good stone first, then farther and farther
    a = np.stack([gaussian_filter(lin[..., k] * ok, sg, mode=("nearest", "wrap")) for k in range(3)], -1)
    b = gaussian_filter(ok, sg, mode=("nearest", "wrap"))[..., None]
    g = np.clip(b * 6, 0, 1) * (1 - got)
    out += g * a / np.maximum(b, 1e-5)
    got += g
out /= np.maximum(got, 1e-4)
mean = np.median(out.reshape(-1, 3), 0)
soft = np.stack([gaussian_filter(out[..., k], (60, 200), mode="nearest") for k in range(3)], -1)
# the camera saw the middle better than the ends: take that away, keep what the rain did
flat = out / soft * (soft.mean((0, 1)) * 0.55 + soft * 0.45)
r = np.clip(flat / mean / 2.2, 0, 1)
print("stain mean", mean.round(3), "range", np.percentile(r * 2.2, [2, 50, 98]).round(2))
Image.fromarray((np.where(r < 0.0031308, r * 12.92, 1.055 * r ** (1 / 2.4) - 0.055) * 255).astype("u1")).save(sys.argv[2])
