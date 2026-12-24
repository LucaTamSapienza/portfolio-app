"""Shared numbers of the sculpt: how the two sources land in Lulù's own metres (front is -Y, up is Z, left is +X)."""
import numpy as np

S = 0.52                      # sphynx units to metres: a back 25 cm high
STRETCH = 1.12                # her torso is longer than the sphynx's
TAIL = 1.62                   # and so is her tail
Y_CHEST, Y_HIPS = -0.18, 0.07
MID = -0.002

H = 0.24                      # curious cat units to metres
PITCH = np.radians(13)        # lift the face so that it looks ahead
EYE_SRC = np.array([0.0, -0.857, 0.298])
EYE_DST = np.array([0.0, -0.448, 0.562])   # sphynx units


def body(p):
    """Sphynx rest space to metres. Works for vertices and for bones."""
    p = np.array(p, float) - [MID, 0, 0]
    y = p[..., 1].copy()
    p[..., 1] = np.where(y < Y_CHEST, y - (Y_HIPS - Y_CHEST) * (STRETCH - 1), np.where(y > Y_HIPS, y, Y_HIPS + (y - Y_HIPS) * STRETCH))
    return p * S


def tail(p):
    """Bones of the tail, already in metres."""
    p = np.array(p, float)
    y0 = 0.175 * S
    p[..., 1] = y0 + (p[..., 1] - y0) * TAIL
    return p


_c, _s = np.cos(-PITCH), np.sin(-PITCH)
RH = np.array([[1, 0, 0], [0, _c, -_s], [0, _s, _c]])


def head(p):
    """Curious cat head space (midline at x = 0) to metres."""
    return (np.asarray(p, float) - EYE_SRC) @ RH.T * H + body(EYE_DST + [MID, 0, 0])


def head_inv(p):
    return ((np.asarray(p, float) - body(EYE_DST + [MID, 0, 0])) / H) @ RH + EYE_SRC


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


# the eyeball, fitted on the source (head space): 22 mm across, like a real cat's
EYE_C, EYE_R = np.array([0.0636, -0.8199, 0.3057]), 0.0460
