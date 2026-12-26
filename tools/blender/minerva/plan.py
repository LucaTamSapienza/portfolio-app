# Where everything stands. Metres in Blender's axes: x to her left, -y where she looks, z up from the water.
import numpy as np
TURN = 140.0; MIDX = 0.0                         # degrees that bring the scan to face us; its middle line
SCALE, NECK = 2.95, -.665                        # metres for one unit of the scan; the height, on the scan, where the water stands
LEAN, NOD, LOOK = 4.0, -3.0, 0.0                 # degrees: she has settled, as heavy things do
SHOULDER = (3.05, .75, -.62)
GRIP = (.3060, -.2300, 1.0560)                   # middle of what the hand was holding, on the body it comes from
HAND, HAND_YAW, HAND_AT = 11.0, 34.0, 1.95
HAND_SHIFT = (.23, -.30, .0)                      # so that the shaft runs where the fingers close, and not beside them
GROW = 14.5                                      # her hand against a woman's: the same as her face
TURN_HAND = 80.0                                 # where the wrist goes, round the shaft: 0 is her left, 90 is behind her
BREAK = ((1.36, 0, .1), (1, .1, -.25))           # where it snapped, along x: in the hand's own frame, metres, z up the shaft
CHIPS = [(-128, -.50, .10, -.55, .34, 5), (-36, .16, .055, .35, .26, 9)]          # angle round the shaft, height, how deep, how far it looks up, how wide
SPEAR = ((5.35, -.55, 0), (5.75, -.15, 12.6)); SHAFT = .165; BLADE = 2.35
SHIELD = dict(at=(.10, 4.1, .0), r=5.6, lean=9.0, yaw=-5.0)
def rx(d): a = np.radians(d); return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
def ry(d): a = np.radians(d); return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
def rz(d): a = np.radians(d); return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
def head_matrix():
    """From the scan, already turned, to the basin."""
    R = rz(LOOK) @ ry(LEAN) @ rx(NOD) * SCALE; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = R @ [-MIDX, .10, 0] - [0, 0, NECK * SCALE]; return M
def spear_axis(): a, b = map(np.array, SPEAR); return (b - a) / np.linalg.norm(b - a)
def spear_at(z): a, b = map(np.array, SPEAR); return a + (b - a) * (z - a[2]) / (b[2] - a[2])
