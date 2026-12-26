"""A little waltz written for this site, for an organetto somewhere behind the Colosseum. The reeds are real (VCSL, CC0)."""

import os
import numpy as np
from common import band, fade, read

REEDS = {
    55: "Hohner-Special20_Soft_G3.wav",
    60: "Hohner-Special20_Soft_C4.wav",
    64: "Hohner-Special20_Soft_E4.wav",
    67: "Hohner-Special20_Soft_G4.wav",
    72: "Hohner-Special20_Soft_C5.wav",
    76: "Hohner-Special20_Vib_E5.wav",
}
BEAT = 0.46
# (beat, note, beats): eight bars in A minor that go to the window and come back
TUNE = [
    (0, 76, 1.5),
    (1.5, 74, 0.5),
    (2, 72, 1),
    (3, 71, 2),
    (5, 69, 1),
    (6, 72, 1.5),
    (7.5, 71, 0.5),
    (8, 69, 1),
    (9, 68, 2.6),
    (12, 77, 1.5),
    (13.5, 76, 0.5),
    (14, 74, 1),
    (15, 76, 2),
    (17, 72, 1),
    (18, 71, 1),
    (19, 74, 1),
    (20, 68, 1),
    (21, 69, 2.7),
]
BASS = [(45, (60, 64)), (40, (59, 64)), (45, (60, 64)), (40, (56, 62)), (50, (57, 65)), (45, (60, 64)), (40, (56, 62)), (45, (60, 64))]


def waltz(src, sr):
    have = {k: f for k, f in REEDS.items() if os.path.exists(os.path.join(src, f))}
    raw = {k: read(os.path.join(src, f), sr) for k, f in have.items()}
    out = np.zeros(int((24 * BEAT + 1.2) * sr))
    r = np.random.default_rng(5)

    def play(t, note, d, v):
        k = min(raw, key=lambda q: abs(q - note))
        x = raw[k]
        a = int(np.argmax(abs(x) > abs(x).max() * 0.1))
        for cents, g in ((0, 1), (11, 0.7)):  # two reeds that never quite agree: the sound of every village fair
            q = 2 ** ((note - k + cents / 100) / 12)
            n = int(d * sr)
            i = a + np.arange(n) * q
            y = np.interp(i, np.arange(len(x)), x, right=0)
            y = fade(y / (np.sqrt(np.mean(y**2)) + 1e-9), 0.03, min(0.09, d / 3)) * v * g
            s = int(t * sr)
            out[s : s + n] += y[: len(out) - s]

    for b, n, d in TUNE:
        play(b * BEAT + r.uniform(0, 0.02), n, d * BEAT * 0.95, 0.1)
    for i, (low, up) in enumerate(BASS):
        play(3 * i * BEAT, low, BEAT * 0.8, 0.085)
        for k in (1, 2):
            [play((3 * i + k) * BEAT + 0.01, n, BEAT * 0.42, 0.04) for n in up]
    return fade(band(out, 110, 6000, sr=sr), 0.05, 0.8)
