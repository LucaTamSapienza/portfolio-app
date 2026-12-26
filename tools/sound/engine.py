"""Cuts real engines into single cycles, one per bang, so the game can put them back together at any speed.
   python tools/sound/engine.py <downloads> <out dir> [picture.png]
Out: engine.wav (stretches of the recordings, one after the other) and engine.json (where every bang starts, how long its cycle is, pulling or coasting)."""

import json, os, sys
import numpy as np
from scipy.signal import find_peaks, medfilt
from common import SR, band, db, fade, raw, read, rms, write

# recording, from, to, pulling (1) or coasting (0), limits of the firing rate in Hz
CUTS = [
    ("single-moto", 40.6, 44.2, 0, 10, 16),
    ("single-moto", 47.0, 48.6, 0, 10, 16),
    ("single-moto", 4.6, 5.6, 1, 16, 24),
    ("single-moto", 17.0, 20.8, 1, 24, 54),
    ("single-moto", 21.1, 23.1, 1, 36, 54),
    ("single-moto", 25.6, 28.55, 1, 27, 54),
    ("single-moto", 28.95, 31.2, 0, 26, 40),
    ("single-moto", 51.95, 52.75, 0, 14, 52),
    ("single-moto", 31.6, 34.0, 0, 11, 17),
]
LOW = 12000  # the maths runs on a lighter copy


def cycles(x, lo, hi):
    """Bangs of a single, found together: each one is a sudden rise, and the distance between two changes slowly."""
    k = SR // LOW
    y = band(x, 120, 3500)[::k]
    e = np.sqrt(np.convolve(y**2, np.ones(18) / 18, "same"))
    rise = np.maximum(0, e - np.concatenate([np.zeros(24), e[:-24]]))
    rise /= np.percentile(rise, 98) + 1e-9
    n = int(0.36 * LOW)
    per = np.zeros(len(y))
    c, _ = find_peaks(rise, distance=int(LOW / hi / 6), height=0.06)
    # period by autocorrelation, every 20 ms, then smoothed
    hop = LOW // 50
    at, P = [], []
    for i in range(0, max(1, len(y) - n), hop):
        w = (np.minimum(e[i : i + n], np.percentile(e[i : i + n], 97)) - e[i : i + n].mean()) * np.hanning(n)
        a = np.fft.irfft(abs(np.fft.rfft(w, 2 * n)) ** 2)[:n]
        h = np.fft.irfft(abs(np.fft.rfft(np.hanning(n), 2 * n)) ** 2)[:n]
        r = a / (h + h[0] * 0.02)
        L = np.arange(int(LOW / hi), min(n - 1, int(LOW / lo)))
        at.append(i + n // 2)
        P.append(L[np.argmax(r[L])])
    per = np.interp(np.arange(len(y)), at, medfilt(np.array(P, float), min(len(P) - (len(P) + 1) % 2, 9)))
    score = np.full(len(c), -1e9)
    back = np.full(len(c), -1)
    for j in range(len(c)):
        score[j] = rise[c[j]] if c[j] < per[c[j]] * 1.5 else -1e9
        for i in range(j - 1, -1, -1):
            d = (c[j] - c[i]) / per[c[j]]
            if d > 1.35:
                break
            if d < 0.7:
                continue
            s = score[i] + min(1.4, rise[c[j]]) - 14 * (d - 1) ** 2
            if s > score[j]:
                score[j], back[j] = s, i
    j = int(np.argmax(score * (c > len(y) - 2 * per[-1]) + -1e9 * (c <= len(y) - 2 * per[-1])))
    m = []
    while j >= 0:
        m.append(c[j])
        j = back[j]
    m = np.array(m[::-1]) * k
    f = np.abs(band(x, 400, 6000))
    out = []
    for q in m:  # to the sample: the steepest moment of the bang
        a, b = max(0, q - 160), q + 120
        g = np.convolve(f[a:b], np.ones(24) / 24, "same")
        out.append(a + int(np.argmax(np.diff(g))))
    return np.array(out)


def main(src, out, pic=None):
    parts, marks, at = [np.zeros(SR // 20)], [], SR // 20
    seen = {}
    for name, a, b, pull, lo, hi in CUTS:
        x = seen.setdefault(name, read(raw(src, name)))[int(a * SR) : int(b * SR)]
        x = band(x, 55, None)
        m = cycles(x, lo, hi)
        P = np.diff(m)
        ok = [i for i in range(1, len(P) - 1) if SR / hi < P[i] < SR / lo and 0.8 < P[i] / np.median(P[max(0, i - 4) : i + 5]) < 1.25]
        # how loud a stretch was depends on the microphone more than on the engine: the game sets the level, the cycles keep their own shape
        lev = np.array([rms(band(x, 150, 5000)[m[i] : m[i + 1]]) for i in ok])
        trend = np.array([np.median(lev[max(0, i - 6) : i + 7]) for i in range(len(lev))])
        g = np.interp(np.arange(len(x)), m[ok], 0.11 / trend)
        y = fade(x * g, 0.006, 0.006)
        parts += [y, np.zeros(SR // 50)]
        marks += [[int(at + m[i]), int(P[i]), pull] for i in ok]
        print(
            f"{name} {a}-{b}: {len(ok)} cycles, {60 * 2 * SR / P[ok].max():.0f}-{60 * 2 * SR / P[ok].min():.0f} rpm, jitter {np.std(P[ok] / np.array([np.median(P[max(0, i - 3) : i + 4]) for i in ok])):.3f}"
        )
        at += len(y) + SR // 50
    w = np.concatenate(parts)
    peak = abs(w).max()
    soft = np.tanh(w / 0.8) * 0.8
    write(os.path.join(out, "engine.wav"), soft)
    json.dump({"rate": SR, "marks": marks}, open(os.path.join(out, "engine.json"), "w"), separators=(",", ":"))
    print(f"{len(w) / SR:.1f} s, {len(marks)} cycles, peak {peak:.2f}")
    if pic:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        F, ax = plt.subplots(len(CUTS), 1, figsize=(15, 1.6 * len(CUTS)))
        p = SR // 20
        for a, (n, s, e, *_r) in zip(ax, CUTS):
            L = int((e - s) * SR)
            q = p + int(L * 0.55)
            w0 = slice(q, q + int(0.3 * SR))
            a.plot(np.arange(w0.start, w0.stop) / SR, soft[w0], lw=0.5)
            [a.axvline(m[0] / SR, color="r", lw=0.6) for m in marks if w0.start < m[0] < w0.stop]
            a.margins(x=0)
            a.set_title(f"{n} {s}", fontsize=7, loc="left")
            a.tick_params(labelsize=6)
            p += L + SR // 50
        plt.tight_layout()
        plt.savefig(pic, dpi=75)


if __name__ == "__main__":
    main(*sys.argv[1:4])
