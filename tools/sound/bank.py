"""Builds every sound file of the game from the downloaded recordings.
   uv run --with numpy --with scipy python tools/sound/bank.py <downloads> <engine dir> <out dir> [file ...]
Each file is a strip of clips with a tick in front (browsers disagree on how much silence AAC adds); src/sound/bank.json says where everything is."""

import json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.signal import fftconvolve, istft, resample_poly, stft
from common import band, db, fade, loudness, raw, read, rms, write
from organ import waltz

SR, TICK, GAP = 32000, 0.05, 0.06
SRC = sys.argv[1]


def get(n, a, d, ch=1):
    return read(raw(SRC, n), SR, ch, a, d)


def clean(x, depth=14, sr=SR):
    """Takes the steady hiss and hum out: what is always there in a bin is noise."""
    f, t, S = stft(x, sr, nperseg=1024, noverlap=768, axis=0)
    A = abs(S)
    ax = t.shape[0] and A.ndim - 1
    floor = np.percentile(A, 18, axis=ax, keepdims=True) * 1.9
    g = np.clip((A - floor) / (A + 1e-9) * 1.25, 10 ** (-depth / 20), 1)
    k = np.array([1, 2, 3, 2, 1]) / 9
    g = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), ax, g)
    y = istft(S * g, sr, nperseg=1024, noverlap=768, time_axis=-1, freq_axis=0)[1]
    y = y.T if x.ndim > 1 and y.shape[0] != len(x) and y.shape[-1] >= len(x) - 1024 else y
    return y[: len(x)]


def peak(x, d):
    return x * 10 ** (d / 20) / (abs(x).max() + 1e-9)


def level(x, d):
    return x * 10 ** (d / 20) / (rms(x) + 1e-9)


def shot(n, a, d, hp=60, lp=None, top=-7, den=0, i=0.002, o=0.06):
    x = get(n, a, d)
    x = clean(x, den) if den else x
    return peak(fade(band(x, hp, lp), i, min(o, d / 2)), top)


def hits(n, a, d, many, length, pre=0.012, hp=90, lp=None, top=-7, den=0, apart=0.3, spread=0.12):
    """Finds single events (a step, a bounce) and cuts them one by one: the ones that look most like their fellows."""
    x = band(get(n, a, d), hp, lp)
    x = clean(x, den) if den else x
    e = np.sqrt(np.convolve(x**2, np.ones(200) / 200, "same"))
    out = []
    w = e.copy()
    while len(out) < many * 3:
        k = int(np.argmax(w))
        lo, hi = max(0, k - int(apart * SR)), k + int(apart * SR)
        if w[k] < e.max() * 0.12:
            break
        s = k
        while s > lo and e[s] > e[k] * 0.12:
            s -= 16
        out.append((s, e[k]))
        w[lo:hi] = 0
    m = np.median([v for _, v in out])
    out = sorted(out, key=lambda q: abs(np.log(q[1] / m)))[:many]
    cut = [x[max(0, s - int(pre * SR)) :][: int(length * SR)] for s, _ in out]
    return [peak(fade(c, 0.003, length * 0.45), top - spread * i * 10 * 0.5) for i, c in enumerate(cut) if len(c) > length * SR * 0.8]


def hall(x, s=1.4, wet=0.5, lp=3000):
    r = np.random.default_rng(3)
    n = int(s * SR)
    h = r.normal(size=n) * np.exp(-np.linspace(0, 6.9, n))
    h = band(h, 150, lp)
    h /= np.sqrt((h**2).sum())
    return np.concatenate([x, np.zeros(n)]) + wet * np.concatenate([fftconvolve(x, h), np.zeros(1)])


def named(n, l):
    return {f"{n}_{i + 1}": x for i, x in enumerate(l)}


def side(x):
    return x if x.ndim > 1 else np.stack([x, x], 1)


def ride(eng):
    w = read(os.path.join(eng, "engine.wav"), SR)
    s = shot("benelli", 0.1, 1.24, 90, None, -8, i=0.02, o=0.2)
    return {"engine": w, "starter": s, "stand": shot("attrezzi", 2.52, 0.42, 200, None, -9, 10)}


def hands(_):
    c = {}
    c |= named("step", hits("passi-cemento", 0, 24, 5, 0.34, hp=70, lp=9000))
    c |= named("step_stone", hits("passi-pietra", 0, 17, 5, 0.34, hp=80))
    c |= named("step_grass", hits("passi-erba2", 1, 40, 4, 0.42, hp=120, top=-9, den=8))
    c |= named("splash", hits("passi-bagnati", 0, 6.8, 3, 0.3, hp=700, top=-9))
    c |= {
        f"spray_{i + 1}": shot("bombola", a, d, 900, None, -11, i=0.006, o=0.08)
        for i, (a, d) in enumerate([(0.62, 0.38), (3.58, 0.4), (6.74, 0.4), (9.46, 0.44)])
    }
    c["shake"] = shot("bombola-scuoti", 3.0, 1.5, 300, None, -9)
    c |= {
        f"brush_{i + 1}": shot("pennello", a, d, 1700, None, -11, 8, 0.05, 0.15)
        for i, (a, d) in enumerate([(1.55, 0.8), (3.3, 0.75), (6.15, 0.8)])
    }
    c |= named("ball", hits("pallone", 0, 10, 4, 0.3, hp=70, top=-6))
    c |= {"rim_1": shot("canestro", 3.15, 0.5, 150, None, -7, 8), "rim_2": shot("canestro", 4.52, 0.5, 150, None, -7, 8)}
    c |= {
        f"net_{i + 1}": shot("retina", a, d, 350, None, -9, 0, 0.02, 0.12)
        for i, (a, d) in enumerate([(0.17, 0.33), (1.58, 0.36), (3.52, 0.28)])
    }
    c |= {
        f"sheet_{i + 1}": shot("carta-bagnata", a, d, 300, None, -9, 0, 0.01, 0.2)
        for i, (a, d) in enumerate([(0.05, 0.75), (1.97, 0.7), (6.12, 0.8), (7.98, 0.8)])
    }
    c |= {
        f"flutter_{i + 1}": shot("carta-vola", a, d, 250, None, -9, 0, 0.12, 0.35)
        for i, (a, d) in enumerate([(6.75, 1.25), (13.9, 1.2), (22.6, 1.3)])
    }
    c["book"] = shot("pagine3", 6.25, 1.1, 150, None, -8, 8, 0.02, 0.3)
    c |= {
        "latch": shot("scatto3", 0.4, 0.55, 90, None, -6, 8),
        "clip": shot("scatto1", 0.52, 0.45, 90, None, -6, 8),
        "snap": shot("scatto2", 0.04, 0.26, 90, None, -6),
        "slide": shot("scatto1", 0.31, 0.62, 200, None, -7, 8),
        "screw": shot("cacciavite", 0.2, 0.95, 250, None, -9),
        "fans": shot("pc-avvio", 4.75, 6.2, 110, None, -12, 0, 0.3, 2.2),
    }
    c |= {
        "thud": peak(fade(band(get("pallone", 0.52, 0.32), 60, 900), 0.002, 0.2) + 0, -6),
        "plastic": shot("casco", 11.5, 0.35, 150, None, -7, 10),
        "helmet": shot("casco", 8.75, 0.8, 120, None, -8, 12),
        "visor": shot("visiera", 0.0, 0.42, 120, None, -7),
    }
    c |= {
        f"bell_{i + 1}": shot("collare", a, d, 1500, None, -8, 0, 0.003, 0.25)
        for i, (a, d) in enumerate([(0.0, 0.62), (0.86, 0.72), (1.83, 0.75), (2.76, 0.72), (4.62, 0.72)])
    }
    c |= {
        "purr": level(fade(band(get("fusa", 0.05, 7.4), 45, 4500), 0.02, 0.02), -22),
        "meow_1": shot("miao", 0.24, 0.85, 300, None, -8, 10, 0.02, 0.1),
        "meow_2": shot("miao3", 0.03, 1.2, 500, None, -9, 12, 0.02, 0.2),
    }
    return c


def piano(_):
    c = {}
    e = 0
    for k in [36, 42, 48, 54, 60, 62, 64, 66, 68, 70, 72, 76, 80, 84]:
        x = read(os.path.join(SRC, "suono-pianoforte", f"{k}.wav"), SR, 1, 0, 9)
        a = int(np.argmax(abs(x) > abs(x).max() * 0.04))
        x = band(x[max(0, a - 64) :], 28 if k < 50 else 90, None)
        d = np.interp(k, [36, 60, 72, 84], [6.0, 4.6, 3.9, 2.6])
        x = x[: int(d * SR)]
        x = x / (rms(x[: SR // 2]) + 1e-9) * 0.1
        c[f"piano_{k}"] = fade(x, 0.0, d * 0.5)
    top = max(abs(x).max() for x in c.values())
    return {k: x * 0.5 / top for k, x in c.items()}


def dawn(_):
    return (
        {
            f"blackbird_{i + 1}": shot("merlo", a, d, 1100, None, -8, 0, 0.08, 0.35)
            for i, (a, d) in enumerate([(0.8, 2.6), (6.1, 4.0), (14.8, 2.6), (19.1, 3.0), (24.3, 3.0)])
        }
        | {
            "dove_1": shot("tortora", 1.32, 3.42, 250, 1500, -9, 0, 0.05, 0.12),
            "dove_2": shot("tortora", 3.08, 3.2, 250, 1500, -9, 0, 0.05, 0.1),
        }
        | {
            f"dog_{i + 1}": shot("cani", a, d, 120, None, -9, 0, 0.01, 0.4)
            for i, (a, d) in enumerate([(0.0, 1.35), (5.3, 1.6), (7.95, 1.4), (13.2, 2.1)])
        }
        | {"shutter": shot("saracinesca-it", 11.2, 7.2, 70, None, -7, 8, 0.02, 0.8)}
    )


def town(_):
    return named("sparrow", hits("passeri", 0, 36, 5, 0.3, hp=1700, den=8, apart=0.35, top=-9)) | {
        "scooter_far_1": shot("scooter-pass", 0.4, 9.4, 90, 6000, -9, 6, 1.6, 2.4),
        "scooter_far_2": shot("scooter-genova", 0.0, 7.8, 90, 6000, -9, 8, 0.8, 2.5),
        "nasone": level(
            band(get("fontanella", 4.2, 6.0), 250, 9000)
            + 0.5 * level(band(get("fontana", 2, 6.0), 300, None), rms(get("fontanella", 4.2, 6.0)) and -30),
            -21,
        ),
        "pines": level(band(get("pini", 3, 9), 150, 9000), -22),
    }


def storm(_):
    # nobody can be understood: six pieces of the same bars on top of each other, half of them backwards
    q = [get("bar-tavoli", a, 11) for a in (2, 14, 27, 40)] + [get("bar-it", a, 11) for a in (2, 14)]
    v = sum(level(band(x[::-1] if i % 2 else x, 160, 5200), -24) for i, x in enumerate(q))
    big = get("tuono-owb", 13.35, 10.2)
    roll = get("pioggia-cresce", 0.2, 9.5)
    dr = clean(band(get("pioggia-cresce", 244, 9), 900, None), 12)
    return (
        {"voices": level(v, -23)}
        | {
            f"dishes_{i + 1}": shot("piatti", a, d, 250, None, -9, 6, 0.01, 0.3)
            for i, (a, d) in enumerate([(5.0, 1.1), (8.5, 0.8), (22.8, 1.0), (33.6, 1.3)])
        }
        | {
            "gutter": level(band(get("grondaia", 2, 7.5), 200, None), -22),
            "drops": level(np.tanh(dr / (rms(dr) * 7)), -27),
            "train": level(fade(band(get("treno-ponte", 45, 12), 60, 7000), 3.2, 4), -21),
            "thunder_1": peak(fade(np.tanh(band(big, 38, None) * 1.4), 0.006, 5), -4),
            "thunder_2": peak(fade(band(roll, 38, 3000), 0.6, 4.5), -5),
        }
    )


def dusk(_):
    return {
        f"swift_{i + 1}": shot("rondoni", a, d, 2600, None, -9, 0, 0.12, 0.4)
        for i, (a, d) in enumerate([(1.0, 2.3), (4.9, 2.6), (15.6, 2.5), (18.5, 1.7)])
    } | {
        "aircon": level(band(get("condizionatore", 1, 6), 90, 5000), -23),
        "bus": level(fade(band(get("bus-ferma", 10.0, 11), 55, None), 2.4, 3), -20),
    }


def night(_):
    r = clean(get("assiolo", 2.4, 1.0), 16)
    f = band(get("carta-vola", 14, 9.5), 300, 8000)
    return {
        "water": level(band(get("fontana", 1, 9), 130, None), -22),
        "flock": level(f, -23),
        "scops": peak(fade(band(r, 900, 3200), 0.1, 0.35), -8),
        "walk": level(hall(band(get("passi-cemento", 1.3, 4.6), 150, 3500)), -24),
        "organ": level(waltz(os.path.join(SRC, "suono-pianoforte"), SR), -22),
        "church": level(fade(band(get("campane-roma", 0.5, 11.5), 180, 5000), 1.5, 4.5), -21),
    }


def st(n, a, d, hp, lp, l):
    return level(band(get(n, a, d, 2), hp, lp), l)


def bed_a(_):
    return {"bed_dawn": st("roma-tetto3", 13.5, 15, 90, 3000, -30), "bed_road": st("freeway", 22, 12, 45, 5000, -30)}


def bed_b(_):
    return {
        "bed_avenue": st("citta-lontana", 10, 14, 45, 7000, -28),
        "bed_crickets": st("grilli", 4, 10, 3300, 9000, -33)
        + st("grilli2", 6, 10, 1800, 6000, -50)
        + st("firenze-notte", 40, 10, 70, 2500, -36),
    }


def bed_c(_):
    return {
        "bed_town": st("colosseo-fori", 22, 14, 80, 4500, -29),
        "rain": st("pioggia-strada", 10, 11, 120, None, -27) + st("pioggia-cresce", 262, 11, 700, None, -28),
    }


FILES = {
    "ride": (ride, 60, 1),
    "hands": (hands, 48, 1),
    "piano": (piano, 40, 1),
    "dawn": (dawn, 40, 1),
    "town": (town, 40, 1),
    "storm": (storm, 40, 1),
    "dusk": (dusk, 40, 1),
    "night": (night, 40, 1),
    "bed_a": (bed_a, 56, 2),
    "bed_b": (bed_b, 56, 2),
    "bed_c": (bed_c, 60, 2),
}


def build(name, eng, out):
    make, kbps, ch = FILES[name]
    clips, at = {}, int(0.12 * SR)
    shape = lambda n: np.zeros(n) if ch == 1 else np.zeros((n, 2))
    head = shape(at)
    head[int(TICK * SR)] = 0.9
    parts = [head]
    for n, x in make(eng).items():
        assert np.isfinite(x).all(), n
        x = np.clip(x if ch == 1 else side(x), -0.97, 0.97)
        clips[n] = [name, round(at / SR, 4), round(len(x) / SR, 3)]
        parts += [x, shape(int(GAP * SR))]
        at += len(x) + int(GAP * SR)
    size = write(os.path.join(out, f"{name}.m4a"), np.concatenate(parts), SR, kbps)
    return name, clips, size, at / SR


if __name__ == "__main__":
    eng, out, only = sys.argv[2], sys.argv[3], sys.argv[4:]
    J = "src/sound/bank.json"
    bank = json.load(open(J)) if os.path.exists(J) else {}
    bank = {
        "tick": TICK,
        "files": {n: f"{n}.m4a" for n in FILES},
        "clips": {k: v for k, v in bank.get("clips", {}).items() if only and v[0] not in only},
        "engine": json.load(open(os.path.join(eng, "engine.json"))),
    }
    total = 0
    with ThreadPoolExecutor(3) as x:
        for name, clips, size, secs in x.map(lambda n: build(n, eng, out), only or FILES):
            bank["clips"] |= clips
            total += size
            print(f"{name:7} {size / 1000:6.0f} KB {secs:6.1f} s {len(clips)} clips", flush=True)
    json.dump(bank, open(J, "w"), separators=(",", ":"))
    print(
        f"built {total / 1000:.0f} KB, all files {sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out) if f.endswith('.m4a')) / 1000:.0f} KB"
    )
