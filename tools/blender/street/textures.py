# Fetches the CC0 surfaces named in src/world/materials.json and turns each into two small files:
#   <set>_c.ktx2  albedo + height in alpha (ETC1S)       <set>_n.ktx2  normal x,y as RRRG (UASTC), at `nres` when a smaller one is enough
# Roughness is not shipped: it is fitted here as a line over albedo brightness and height, and written back
# to the register together with the mean colour that the light bake needs.
#   uv run --with numpy --with pillow python tools/blender/street/textures.py [set ...]
import io, json, os, subprocess, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
REG = ROOT / "src/world/materials.json"
SRC, OUT, TMP = (
    ROOT / ".lavoro/scarichi/strade-tex",
    Path(os.environ.get("TEX_OUT", ROOT / ".lavoro/assets/tex")),
    Path(os.environ.get("TEX_TMP", ROOT / ".lavoro/tmp/strade/tex")),
)
UA = {"User-Agent": "asset-fetch/1.0"}
Image.MAX_IMAGE_PIXELS = None


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()


def lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def fetch(src):
    kind, name = src.split(":")
    d = SRC / name
    d.mkdir(parents=True, exist_ok=True)
    info = d / "info.json"
    if not info.exists():
        if kind == "ph":
            f = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
            meta = json.loads(get(f"https://api.polyhaven.com/info/{name}"))
            for key, out in (("Diffuse", "c"), ("nor_gl", "n"), ("Rough", "r"), ("Displacement", "h")):
                if key in f:
                    (d / f"{out}.img").write_bytes(get(f[key]["2k"]["jpg"]["url"]))
            m = {
                "name": meta["name"],
                "author": ", ".join(meta["authors"]),
                "size": meta["dimensions"][0] / 1000,
                "licence": "CC0",
                "url": f"https://polyhaven.com/a/{name}",
            }
        else:
            z = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={name}_2K-JPG.zip")))
            for key, out in (("Color", "c"), ("NormalGL", "n"), ("Roughness", "r"), ("Displacement", "h")):
                hit = [x for x in z.namelist() if x.endswith(f"_{key}.jpg")]
                if hit:
                    (d / f"{out}.img").write_bytes(z.read(hit[0]))
            m = {"name": name, "author": "ambientCG", "licence": "CC0", "url": f"https://ambientcg.com/a/{name}"}
        info.write_text(json.dumps(m))
    return d, json.loads(info.read_text())


def load(p, res, mode):
    return np.asarray(Image.open(p).convert(mode).resize((res, res), Image.LANCZOS), np.float32) / 255


def pack(name, s):
    res = s["res"]
    if s["src"].startswith("own:"):
        import stones

        info = {"name": s["src"], "author": "this project"}
        c, n, r, h = getattr(stones, s["src"][4:])(res, s["size"])
    else:
        d, info = fetch(s["src"])
        c = lin(load(d / "c.img", res, "RGB"))
        n = load(d / "n.img", res, "RGB")
        r = load(d / "r.img", res, "L")
        h = load(d / "h.img", res, "L") if (d / "h.img").exists() else (c @ [0.2126, 0.7152, 0.0722])
    lo, hi = np.percentile(h, [0.5, 99.5])
    h = np.clip((h - lo) / max(1e-4, hi - lo), 0, 1)
    mean = c.reshape(-1, 3).mean(0)
    if s.get("neutral"):
        c = c / mean * 0.42
        stored = np.full(3, 0.42)
    elif "target" in s:
        c = c / mean * np.array(s["target"])
        stored = np.array(s["target"])  # same stones, another quarry
    else:
        stored = mean
    lum = c @ [0.2126, 0.7152, 0.0722]
    A = np.stack([np.ones(res * res), lum.ravel(), h.ravel()], 1)
    k = np.linalg.lstsq(A[::7], r.ravel()[::7], rcond=None)[0]
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(u8(np.dstack([srgb(c), h]))).save(TMP / f"{name}_c.png")
    Image.fromarray(u8(np.dstack([n[..., 0]] * 3 + [n[..., 1]]))).save(TMP / f"{name}_n.png")
    run = lambda *a: subprocess.run(["nice", "basisu", *map(str, a)], check=True, stdout=subprocess.DEVNULL)
    run("-file", TMP / f"{name}_c.png", "-etc1s", "-q", 200, "-comp_level", 1, "-mipmap", "-ktx2", "-output_file", OUT / f"{name}_c.ktx2")
    nr = s.get("nres", res)
    run(
        "-file",
        TMP / f"{name}_n.png",
        *(["-resample", nr, nr] if nr != res else []),
        "-uastc",
        "-uastc_level",
        1,
        "-uastc_rdo_l",
        2.0,
        "-linear",
        "-mipmap",
        "-ktx2",
        "-output_file",
        OUT / f"{name}_n.ktx2",
    )
    kb = [(OUT / f"{name}_{x}.ktx2").stat().st_size // 1024 for x in "cn"]
    print(
        f"{name}: {info['name']} by {info['author']}, {s.get('size') or info.get('size')} m, mean {mean.round(3)}, rough {k.round(2)}, {kb} KB",
        flush=True,
    )
    return name, {
        "size": round(s.get("size") or info.get("size") or 2, 3),
        "mean": [round(float(x), 4) for x in stored],
        "rough": [round(float(x), 3) for x in k],
    }


if __name__ == "__main__":
    reg = json.loads(REG.read_text())
    want = sys.argv[1:] or [k for k, s in reg["sets"].items() if s["src"].split(":")[0] in ("ph", "acg", "own")]
    with ThreadPoolExecutor(4) as ex:
        for name, extra in ex.map(lambda k: pack(k, reg["sets"][k]), want):
            reg["sets"][name].update(extra)
    lines = lambda o: "{\n" + ",\n".join(f"    {json.dumps(k)}: {json.dumps(v)}" for k, v in o.items()) + "\n  }" if o else "{}"
    REG.write_text(
        "{\n" + ",\n".join(f"  {json.dumps(k)}: {lines(v) if isinstance(v, dict) else json.dumps(v)}" for k, v in reg.items()) + "\n}\n"
    )
