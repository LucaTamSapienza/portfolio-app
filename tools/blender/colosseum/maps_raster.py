"""Which triangle owns each texel."""

import numpy as np
from numba import njit


@njit(fastmath=True)
def raster(uv, F, n):
    """Which triangle owns each texel, with half a texel of grace so thin faces are never lost."""
    T = np.full((n, n), -1, np.int32)
    L = np.zeros((n, n, 2), np.float32)
    W = np.full((n, n), -9.0, np.float32)
    for t in range(len(F)):
        ax, ay = uv[F[t, 0]] * n
        bx, by = uv[F[t, 1]] * n
        cx, cy = uv[F[t, 2]] * n
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        g = 0.75 * max(np.hypot(bx - cx, by - cy), np.hypot(ax - cx, ay - cy), np.hypot(ax - bx, ay - by)) / abs(den)
        for j in range(max(0, int(min(ay, by, cy) - 1)), min(n, int(max(ay, by, cy) + 2))):
            for i in range(max(0, int(min(ax, bx, cx) - 1)), min(n, int(max(ax, bx, cx) + 2))):
                x, y = i + 0.5, j + 0.5
                u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / den
                v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / den
                m = min(u, v, 1 - u - v)
                if m > -g and m > W[j, i]:
                    W[j, i] = m
                    T[j, i] = t
                    L[j, i, 0] = u
                    L[j, i, 1] = v
    return T, L
