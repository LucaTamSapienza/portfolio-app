# The same hundred years of rain as on her head (paint.py), on the new hand; then the four sheets and the shape, ready for the game.
#   uv run --with numpy --with scipy --with pillow python fist_paint.py <work> <colossus.json> <out>
import sys, json, subprocess, numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd

W, INFO, OUT = Path(sys.argv[1]), json.load(open(sys.argv[2])), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
get = lambda k: np.load(W / f"h_{k}.npy").astype("f4")
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
where, way = get("where"), get("way")
full = way.sum(2) > 0.2
S = len(full)
at = (where - 0.1) / 0.1
n = way * 2 - 1
shade = get("shade")[..., 0]
mk = np.clip(get("marks"), 0, 1)


def noise(p, f, seed, o=3):
    g = np.random.default_rng(seed).random((64, 64, 64), "f4") * 2 - 1
    r = 0
    k = 1.0
    for i in range(o):
        r = r + k * nd.map_coordinates(g, np.moveaxis(p * f * 2**i + seed * 7.7, -1, 0), order=1, mode="grid-wrap")
        k *= 0.55
    return r * 1.6


big, mid, fine, grit = noise(at, 1.1, 1), noise(at, 5, 2), noise(at, 26, 3), noise(at, 90, 4, 1)
mix = lambda C, c, k: C + (np.array(c, "f4") - C) * np.clip(k, 0, 1)[..., None]
C = np.array([0.60, 0.555, 0.475]) * (1 + 0.09 * big + 0.08 * mid + 0.05 * fine + 0.05 * grit)[..., None]
C = mix(C, [0.36, 0.34, 0.32], sm(0.10, 0.0, np.abs(noise(at + 0.3 * mid[..., None], 1.6, 6))) * 0.34)
C = mix(C, [0.50, 0.40, 0.27], sm(0.05, 0.55, mid + big * 0.6) * 0.30)
# dirt sits in every fold: it is what draws the joints of a finger from across the square
fold = sm(0.86, 0.35, get("fold")[..., 0])
C = mix(C, [0.15, 0.13, 0.10], fold * 0.8)
# black crust where rain does not reach, green where it stops, clean where it runs: on top of the knuckles and down the wrist
low = sm(0.75, 0.25, shade)
C = mix(C, [0.085, 0.080, 0.070], low * 0.62 * sm(-0.5, 0.5, mid + 0.6))
up = n[..., 2]
C = mix(C, [0.13, 0.125, 0.10], sm(-0.15, -0.75, up) * 0.55 * sm(-0.2, 0.5, mid + 0.3 * fine))
drip = noise(at * [1, 1, 0.10], 9, 9)
C = mix(C, [0.20, 0.24, 0.16], sm(0.25, 0.9, drip) * sm(0.2, -0.3, up) * 0.45)
C = mix(C, [0.66, 0.62, 0.54], sm(0.35, 0.85, up) * 0.30)
C = mix(C, [0.40, 0.30, 0.10], sm(0.62, 0.82, noise(at, 7, 12)) * sm(0.1, 0.6, up) * 0.5)
C = C * (1 - 0.55 * mk[..., :1]) * (1 - 0.15 * mk[..., 1:2])
C = mix(C, [0.05, 0.048, 0.042], mk[..., 2] * 0.85)
h = at[..., 2] + 0.035 * noise(at, 4, 80) + 0.018 * noise(at, 17, 81, 2)
drink = sm(0.62, 0.10, h + 0.14 * noise(at, 2, 82))
C = C * (1 - 0.42 * drink[..., None] * np.array([0.9, 0.95, 1.05]))
lime = sm(0.075, 0.10, h) * sm(0.20, 0.135, h)
C = mix(C, [0.58, 0.56, 0.49], lime * 0.72 * sm(-0.5, 0.2, fine + mid))
slime = sm(0.11, 0.045, h)
C = mix(C, [0.040, 0.058, 0.020], slime * 0.9)
# where it snapped the stone is younger: paler, dry, with the grain showing, and grey only in its hollows
from scipy.spatial import cKDTree

hh = np.load(W / "hand_high.npz")
near = cKDTree(hh["P"][::2])
f_ = np.zeros((S, S), "f4")
f_[full] = hh["snapped"][::2][near.query(at[full], k=1, workers=4)[1]]
f_ = nd.gaussian_filter(f_, 1.0)
spark = noise(at, 160, 14, 1)
new = (
    np.array([0.725, 0.665, 0.59])
    * (1 + 0.09 * fine + 0.17 * grit + 0.16 * spark + 0.05 * mid)[..., None]
    * (1 - 0.42 * sm(0.7, 0.3, shade) - 0.30 * fold)[..., None]
)
C = C + (new - C) * (f_ * 0.84)[..., None]
C = np.clip(C, 0.022, 0.80)
R = np.clip(0.80 + 0.08 * fine + 0.10 * low - 0.38 * drink - 0.22 * slime + 0.10 * f_, 0.45, 0.97)
idx = nd.distance_transform_edt(~nd.binary_erosion(full, iterations=1), return_distances=False, return_indices=True)
spread = lambda a: a[idx[0], idx[1]]
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
save = lambda a, f: Image.fromarray((np.clip(spread(a), 0, 1) * 255 + 0.5).astype("u1")).save(W / f"fist_{f}.png")
calm = lambda a: (lambda m: np.where(np.abs(a - m) > 0.25 * m + 0.01, m, a))(nd.median_filter(a, 5))
save(srgb(C), "color")
save(np.stack([np.clip(shade * 1.05, 0, 1), R, 0 * R], -1), "orm")
save(np.where(full[..., None], get("normal"), [0.5, 0.5, 1]), "normal")
save(
    srgb(
        np.stack([nd.gaussian_filter(calm(spread(get(k).mean(2))), 0.7) / INFO["lamps"][k] for k in ("sky", "flood", "answer")], -1).clip(
            0, 1
        )
    ),
    "bake",
)
run = [
    subprocess.Popen(
        [
            "nice",
            "basisu",
            "-ktx2",
            "-etc1s",
            "-comp_level",
            "2",
            "-q",
            str(q),
            *o,
            "-mipmap",
            "-output_file",
            str(OUT / f"fist_{k}.ktx2"),
            str(W / f"fist_{k}.png"),
        ],
        stdout=subprocess.DEVNULL,
    )
    for k, q, o in (
        ("color", 215, ["-srgb"]),
        ("bake", 200, ["-srgb"]),
        ("orm", 140, ["-linear"]),
        ("normal", 200, ["-linear", "-normal_map"]),
    )
]
r = subprocess.run(
    [
        "npx",
        "-y",
        "gltfpack@0.24",
        "-i",
        str(W / "fist_raw.glb"),
        "-o",
        str(OUT / "fist.glb"),
        "-kn",
        "-km",
        "-kv",
        "-cc",
        "-vpf",
        "-vtf",
        "-vn",
        "10",
        "-vp",
        "15",
    ],
    capture_output=True,
    text=True,
)
assert r.returncode == 0, r.stdout + r.stderr
assert not any(p.wait() for p in run)
print(
    "mean colour",
    C[full].mean(0).round(3),
    "used",
    full.mean().round(2),
    {f.name: f.stat().st_size // 1024 for f in OUT.glob("fist*")},
    "KB",
)
