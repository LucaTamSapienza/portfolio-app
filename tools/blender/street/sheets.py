# Pictures made here: the leaf sheet (single CC0 leaves gathered into twigs), the wide noise that dirties everything,
# and the skies with the sun taken out (the sun is a lamp, in the bake and in the game).
#   uvrun.sh tools/blender/street/sheets.py leaves|macro|sky:<place> ...
import json, subprocess, sys, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label, find_objects, map_coordinates

ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT / ".lavoro/assets/tex"; TMP = ROOT / ".lavoro/tmp/strade/tex"; LEAF = ROOT / ".lavoro/scarichi/strade-foglie"; SKY = ROOT / ".lavoro/scarichi/strade-cieli"
for d in (OUT, TMP, SKY): d.mkdir(parents=True, exist_ok=True)
def basis(*a): subprocess.run(["nice", "basisu", *map(str, a)], check=True, stdout=subprocess.DEVNULL)

def singles(name):
    d = LEAF / name; c = np.asarray(Image.open(next(d.glob("*_Color.jpg"))).convert("RGB")); a = np.asarray(Image.open(next(d.glob("*_Opacity.jpg"))).convert("L")); lab, _ = label(gaussian_filter(a.astype(float), 1) > 90); out = []
    for s in find_objects(lab):
        if (s[0].stop - s[0].start) * (s[1].stop - s[1].start) > 1500: out.append(Image.fromarray(np.dstack([c[s], a[s]])))
    return out
def leaves():
    rng = np.random.default_rng(4); S = 512; src = {k: singles(v) for k, v in {"ivy": "LeafSet029", "vine": "LeafSet017", "oval": "LeafSet009", "maple": "LeafSet010", "blade": "Foliage001", "thin": "Foliage007", "seed": "Foliage003", "ear": "Foliage002"}.items()}
    def recolor(im, hue, sat, val):
        a = np.asarray(im).astype(float); l = a[..., :3].mean(2); l = l / max(1, np.percentile(l[a[..., 3] > 128], 60)) if (a[..., 3] > 128).any() else l; c = np.array(hue, float) * np.clip(l, .35, 1.7)[..., None] ** .8 * val; g = c.mean(2, keepdims=True); c = g + (c - g) * sat; return Image.fromarray(np.dstack([np.clip(c, 0, 255), a[..., 3:]]).astype("u1"))
    def put(cell, im, x, y, size, ang):
        k = size / max(im.size); q = im.resize((max(2, int(im.width * k)), max(2, int(im.height * k))), Image.LANCZOS).rotate(ang, expand=True, resample=Image.BICUBIC); cell.alpha_composite(q, (int(np.clip(x - q.width / 2, 0, S - q.width)), int(np.clip(y - q.height / 2, 0, S - q.height))))
    def cluster(kinds, hues, n, size, r=.40):
        cell = Image.new("RGBA", (S, S))
        for i in range(n):
            t = i / n; a = rng.uniform(0, 2 * np.pi); d = np.sqrt(rng.random()) * r * S * (1 - .25 * t); im = src[kinds[rng.integers(len(kinds))]]; im = im[rng.integers(len(im))]; h = hues[rng.integers(len(hues))]; put(cell, recolor(im, h, rng.uniform(.8, 1.1), .42 + .6 * t + rng.normal(0, .06)), S / 2 + np.cos(a) * d, S / 2 + np.sin(a) * d, size * S * rng.uniform(.7, 1.25), rng.uniform(0, 360))
        return cell
    def blades(kinds, hues, n, h):
        cell = Image.new("RGBA", (S, S))
        for i in range(n):
            im = src[kinds[rng.integers(len(kinds))]]; im = im[rng.integers(len(im))]; im = im.rotate(90, expand=True) if im.width > im.height else im; hh = h * S * rng.uniform(.55, 1.05); lean = rng.normal(0, 16); q = recolor(im, hues[rng.integers(len(hues))], 1, .5 + .55 * i / n); k = hh / q.height; q = q.resize((max(3, int(q.width * k * .8)), int(hh)), Image.LANCZOS).rotate(lean, expand=True, resample=Image.BICUBIC); x = S / 2 + rng.normal(0, S * .07) - np.sin(np.radians(lean)) * hh / 2 - q.width / 2; cell.alpha_composite(q, (int(np.clip(x, 0, max(0, S - q.width))), max(0, S - q.height)))
        return cell
    G = [(74, 96, 40), (92, 110, 48), (60, 84, 38), (104, 112, 56)]
    cells = [cluster(["oval"], G, 90, .15), cluster(["ivy", "vine"], [(56, 82, 36), (70, 94, 42), (88, 100, 48)], 60, .21), cluster(["oval", "vine"], [(88, 104, 58), (110, 118, 66), (76, 96, 50)], 46, .2), blades(["seed", "thin", "blade"], [(98, 112, 54), (120, 120, 62)], 30, .85), blades(["blade", "thin"], [(92, 108, 50), (122, 122, 66), (80, 100, 44)], 44, .8), blades(["ear", "thin", "blade"], [(168, 144, 92), (150, 128, 78), (186, 164, 110)], 34, .95), cluster(["oval"], G + [(170, 48, 78), (190, 66, 96), (176, 52, 84)], 70, .13), cluster(["maple", "oval"], [(150, 104, 56), (128, 84, 44), (168, 130, 70)], 9, .26, .42)]
    sheet = Image.new("RGBA", (4 * S, 2 * S)); [sheet.paste(c, ((i % 4) * S, (i // 4) * S)) for i, c in enumerate(cells)]
    # colour bleeds past the edges, so distant leaves do not go black
    a = np.asarray(sheet).astype(float); w = a[..., 3:] / 255; blur, k = a[..., :3] * w, w
    for s in (2, 6, 18, 40): b, q = (gaussian_filter(v, (s, s, 0)) for v in (a[..., :3] * w, w)); blur = np.where(k > .02, blur, b); k = np.where(k > .02, k, q)
    a[..., :3] = np.where(w > .5, a[..., :3], blur / np.maximum(k, 1e-3)); Image.fromarray(np.clip(a, 0, 255).astype("u1")).save(TMP / "leaves.png")
    basis("-file", TMP / "leaves.png", "-uastc", "-uastc_level", 1, "-uastc_rdo_l", 3, "-mipmap", "-ktx2", "-output_file", OUT / "leaves.ktx2")

def macro(n=1024):
    """R wide blotches, G water running down, B stains with an edge, A fine cracks. All tile."""
    rng = np.random.default_rng(11); F = np.fft.fftfreq(n)[:, None] * n, np.fft.fftfreq(n)[None] * n
    def noise(p, lo, hi, sx=1.0, sy=1.0):
        r = np.hypot(F[1] * sx, F[0] * sy); s = np.where((r >= lo) & (r <= hi), np.maximum(r, 1e-6) ** -p, 0); x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * s).real; return x / x.std()
    u = lambda x, k=.18: np.clip(.5 + x * k, 0, 1); R = u(noise(1.5, 1, 200)); G = np.clip(.45 + noise(1.0, 3, 400, 1, 14) * .2 + noise(1.3, 1, 30) * .1, 0, 1); b = noise(1.7, 2, 260); B = np.clip((b + .25) * 1.4 + .5, 0, 1)
    pts = rng.random((420, 2)) * n; from_ = np.concatenate([pts + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)]); from scipy.spatial import cKDTree
    y, x = np.mgrid[:n, :n]; q = np.stack([y + noise(1.6, 2, 120) * 9, x + noise(1.6, 2, 120) * 9], -1).reshape(-1, 2); d, _ = cKDTree(from_).query(q, k=2); A = np.clip(1 - (d[:, 1] - d[:, 0]).reshape(n, n) / 2.2, 0, 1) * np.clip(noise(1.6, 1, 14) * .8, 0, 1)
    Image.fromarray((np.dstack([R, G, B, A]) * 255 + .5).astype("u1")).save(TMP / "macro.png"); basis("-file", TMP / "macro.png", "-uastc", "-uastc_level", 1, "-uastc_rdo_l", 2, "-linear", "-mipmap", "-ktx2", "-output_file", OUT / "macro.ktx2")

def read_hdr(p):
    b = Path(p).read_bytes(); i = b.index(b"\n\n") + 2; j = b.index(b"\n", i); _, h, _, w = b[i:j].split(); h, w = int(h), int(w); d = memoryview(b)[j + 1:]; o = np.zeros((h, w, 4), "u1"); k = 0
    for y in range(h):
        k += 4
        for c in range(4):
            x = 0
            while x < w:
                n = d[k]; k += 1
                if n > 128: o[y, x:x + n - 128, c] = d[k]; k += 1; x += n - 128
                else: o[y, x:x + n, c] = np.frombuffer(d[k:k + n], "u1"); k += n; x += n
    return (o[..., :3] * np.exp2(o[..., 3:].astype(np.float32) - 136)).astype(np.float32)
def write_hdr(p, a):
    m = a.max(2); e = np.where(m > 1e-32, np.floor(np.log2(np.maximum(m, 1e-32))) + 1, -128); q = np.dstack([np.clip(a * np.exp2(8 - e)[..., None], 0, 255), e + 128]).astype("u1"); h, w = m.shape
    Path(p).write_bytes(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n" + f"-Y {h} +X {w}\n".encode() + q.tobytes())
SKIES = {"borgata": ("quarry_01_puresky", 1.0), "sanlorenzo": ("kloofendal_38d_partly_cloudy_puresky", 1.0), "martes": ("qwantani_sunset_puresky", 1.0), "minerva": ("qwantani_dusk_2_puresky", 1.0), "colosseo": ("qwantani_night_puresky", 1.0)}
def sky(place, w=2048):
    """Turns the picture so its sun stands where the plan says, takes the disc out and measures it."""
    name, gain = SKIES[place]; f = SKY / f"{name}.hdr"
    if not f.exists(): f.write_bytes(urllib.request.urlopen(urllib.request.Request(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/{name}_2k.hdr", headers={"User-Agent": "asset-fetch/1.0"}), timeout=90).read())
    a = read_hdr(f); h, w = a.shape[:2]; L = a @ np.array([.2126, .7152, .0722], np.float32); up = L.copy(); up[h // 2:] = 0; y, x = np.unravel_index(gaussian_filter(up, 2).argmax(), L.shape); el = 90 - (y + .5) / h * 180
    dw = (np.cos(np.radians(90 - (np.arange(h) + .5) / h * 180)) * (2 * np.pi / w) * (np.pi / h))[:, None, None]; yy, xx = np.mgrid[:h, :w]; dx = (xx - x + w / 2) % w - w / 2; ang = np.hypot(yy - y, dx * np.cos(np.radians(el))) / h * 180; plan = json.loads((ROOT / f"src/world/layouts/{place}.json").read_text())["sky"]; E = np.zeros(3)
    if plan["sunElevation"] > 0:
        ring = (ang > 3.2) & (ang < 4.2); base = np.median(a[ring], 0); hot = (ang < 3.2) & (L > base @ np.array([.2126, .7152, .0722]) * 1.02); E = ((a - base) * hot[..., None] * dw).sum((0, 1)); a = np.where(hot[..., None], base, a)
    # game heading = atan2(x, z); three reads equirectangular u = atan2(z, x) / 2pi + 0.5
    sx, sz = plan["sunToward"]; u = np.arctan2(sz, sx) / (2 * np.pi) + .5; a = np.roll(a, int(round(u * w)) - x, 1) * gain; a[h // 2:] = np.minimum(a[h // 2:], a[h // 2 - 1:h // 2] * .5)
    write_hdr(TMP / f"sky_{place}.hdr", a); small = a.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)); write_hdr(TMP / f"sky_{place}_1k.hdr", small); basis("-file", TMP / f"sky_{place}_1k.hdr", "-hdr", "-uastc_level", 1, "-ktx2", "-output_file", OUT / f"sky_{place}.ktx2")
    up = np.sin(np.radians(90 - (np.arange(h) + .5) / h * 180)).clip(0)[:, None, None]; open_ = float(((a * up * dw).sum((0, 1))) @ np.array([.2126, .7152, .0722]))
    info = {"hdri": name, "skyE": round(open_, 3), "sunE": [round(float(v) * gain, 3) for v in E], "hdriElevation": round(float(el), 1)}; (TMP / f"sky_{place}.json").write_text(json.dumps(info)); print(place, info, (OUT / f"sky_{place}.ktx2").stat().st_size // 1024, "KB")
if __name__ == "__main__":
    for a in sys.argv[1:]: {"leaves": leaves, "macro": macro}[a]() if ":" not in a else sky(a.split(":")[1])
