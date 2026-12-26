"""Measures of the building, in metres, and the list of pieces. Everything else reads them from here.
A piece is one storey of one bay: x along the wall from the axis of the arch, y up from the floor of
the storey, z outwards from the face of the wall. Pieces are bent along the ellipse in the game."""

import numpy as np

A, B, BAYS = 94.0, 78.0, 80
OUTER = (4, 36)  # bays still standing to full height, both ends included
RING_IN = 9.4  # the surviving inner ring stands this far behind the outer face
FLOOR = [0.0, 10.6, 22.45, 34.05]
TOP = 48.5


def ellipse(n=20000):
    t = np.linspace(0, 2 * np.pi, n + 1)
    p = np.stack([A * np.cos(t), B * np.sin(t)], 1)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    return t, s


_t, _s = ellipse()
LENGTH = float(_s[-1])
W = LENGTH / BAYS


def bay(i):
    """Centre, outward normal and curvature of the wall at bay i."""
    t = np.interp((i % BAYS) * W, _s, _t)
    c, s = np.cos(t), np.sin(t)
    n = np.array([c / A, s / B])
    n /= np.linalg.norm(n)
    return np.array([A * c, B * s]), n, A * B / (A * A * s * s + B * B * c * c) ** 1.5


W_IN = 6.0  # width an inner piece is modelled at, squeezed to fit its place

# kind, storey, seed, options. Every piece can also be mirrored in the game.
PIECES = {
    "s1a": dict(kind="outer", f=0, seed=11),
    "s1b": dict(kind="outer", f=0, seed=12, wear=1.5),
    "s1c": dict(kind="outer", f=0, seed=13, wear=1.2, lost=1),
    "s2a": dict(kind="outer", f=1, seed=21),
    "s2b": dict(kind="outer", f=1, seed=22, wear=1.5, lost=1),
    "s2c": dict(kind="outer", f=1, seed=23, wear=1.1),
    "s3a": dict(kind="outer", f=2, seed=31),
    "s3b": dict(kind="outer", f=2, seed=32, wear=1.4),
    "s3c": dict(kind="outer", f=2, seed=33, wear=1.2, lost=1),
    "a1": dict(kind="attic", f=3, seed=41, win="high"),
    "a2": dict(kind="attic", f=3, seed=42, win="low"),
    "a3": dict(kind="attic", f=3, seed=43, win="high", broken=2),
    "a4": dict(kind="attic", f=3, seed=44, win="low", broken=1),
    "c1": dict(kind="hall", f=0, seed=51),
    "c2": dict(kind="hall", f=1, seed=52),
    "c3": dict(kind="hall", f=2, seed=53),
    "s1x": dict(kind="outer", f=0, seed=14, win="brick", wear=1.2),
    "s2x": dict(kind="outer", f=1, seed=24, win="brick", wear=1.2),
    "s3x": dict(kind="outer", f=2, seed=34, win="brick", wear=1.2),
    "w1": dict(kind="wedge", f=0, seed=81),
    "w2": dict(kind="wedge", f=1, seed=82),
    "w3": dict(kind="wedge", f=2, seed=83),
    "w4": dict(kind="wedge", f=3, seed=84),
    "spur": dict(kind="spur", f=0, seed=85),
    "i1a": dict(kind="inner", f=0, seed=61, wear=1.8),
    "i1b": dict(kind="inner", f=0, seed=62, wear=2.2),
    "i2a": dict(kind="inner", f=1, seed=71, wear=1.8),
    "i2b": dict(kind="inner", f=1, seed=72, wear=2.2),
    "i2c": dict(kind="inner", f=1, seed=73, wear=2.0),
}
