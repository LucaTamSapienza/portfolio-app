"""Shared bits of the sound kitchen: read, filter, measure, write."""

import json, os, subprocess
import numpy as np
from scipy.signal import butter, sosfiltfilt, sosfilt

SR = 48000


def read(path, sr=SR, ch=1, start=None, dur=None):
    """Any audio file as float32: (n,) when mono, (n, 2) when stereo."""
    cut = (["-ss", str(start)] if start is not None else []) + (["-t", str(dur)] if dur is not None else [])
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", *cut, "-i", path, "-ac", str(ch), "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True
    ).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    return x if ch == 1 else x.reshape(-1, ch)


def write(path, x, sr=SR, kbps=None):
    """Writes AAC when the name says .m4a (Apple's encoder: the best one at low rates), 24 bit WAV otherwise."""
    x = np.asarray(x)
    ch = 1 if x.ndim == 1 else x.shape[1]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    out = (
        ["-c:a", "aac_at", "-b:a", f"{kbps}k", "-aac_at_quality", "0", "-movflags", "+faststart"]
        if path.endswith(".m4a")
        else ["-c:a", "pcm_s24le"]
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            str(sr),
            "-ac",
            str(ch),
            "-i",
            "-",
            "-map_metadata",
            "-1",
            "-fflags",
            "+bitexact",
            *out,
            path,
        ],
        input=x.astype(np.float32).tobytes(),
        check=True,
    )
    return os.path.getsize(path)


def band(x, lo=None, hi=None, order=2, sr=SR, zero=True):
    kind, f = ("band", [lo, hi]) if lo and hi else ("high", lo) if lo else ("low", hi)
    s = butter(order, f, kind, fs=sr, output="sos")
    return (sosfiltfilt if zero else sosfilt)(s, x, axis=0)


def db(v):
    return 20 * np.log10(np.maximum(v, 1e-9))


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)) + 1e-18))


def fade(x, a, b, sr=SR):
    """Fades in and out, in seconds, with the ears' own curve."""
    x = np.array(x, float)
    n, m = int(a * sr), int(b * sr)
    shape = (-1,) + (1,) * (x.ndim - 1)
    if n:
        x[:n] *= (np.sin(np.linspace(0, np.pi / 2, n)) ** 2).reshape(shape)
    if m:
        x[-m:] *= (np.cos(np.linspace(0, np.pi / 2, m)) ** 2).reshape(shape)
    return x


def loudness(x, sr=SR):
    """Integrated loudness, LUFS (ebur128)."""
    x = np.asarray(x)
    ch = 1 if x.ndim == 1 else x.shape[1]
    e = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-f",
            "f32le",
            "-ar",
            str(sr),
            "-ac",
            str(ch),
            "-i",
            "-",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        input=x.astype(np.float32).tobytes(),
        capture_output=True,
    ).stderr.decode()
    tail = e[e.rfind("Summary") :]
    pick = lambda k: float(tail.split(k)[1].split()[0])
    return pick("I:"), pick("Peak:")


def info(src, name):
    with open(os.path.join(src, f"suono-{name}", "info.json")) as f:
        return json.load(f)


def raw(src, name):
    return os.path.join(src, f"suono-{name}", "audio.mp3")
