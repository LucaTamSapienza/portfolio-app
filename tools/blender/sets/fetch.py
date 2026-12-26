# Models and surfaces the two rooms are furnished with, all CC0 from Poly Haven, listed in sources.json.
#   python3 -I tools/blender/sets/fetch.py            downloads what is missing into .lavoro/scarichi/interni-ph
import concurrent.futures as cf, json, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / ".lavoro/scarichi/interni-ph"
SRC = json.loads((Path(__file__).parent / "sources.json").read_text())
H = {"User-Agent": "asset-fetch/1.0"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60).read()


def files(name):
    return json.loads(get(f"https://api.polyhaven.com/files/{name}"))


def save(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(get(url))


def model(name):
    d = OUT / name
    if (d / "ok").exists():
        return f"{name} there"
    g = files(name)["gltf"]["1k"]["gltf"]
    save(g["url"], d / f"{name}.gltf")
    [save(v["url"], d / k) for k, v in g["include"].items()]
    (d / "ok").write_text("")
    return f"{name} {sum(f.stat().st_size for f in d.rglob('*')) / 1e6:.1f} MB"


def surface(name, res):
    d = OUT / "tex" / name
    if (d / "ok").exists():
        return f"{name} there"
    f = files(name)
    for key, tag in (("Diffuse", "c"), ("nor_gl", "n"), ("Rough", "r"), ("AO", "a"), ("Displacement", "h")):
        if key in f and res in f[key]:
            save(f[key][res]["jpg"]["url"], d / f"{tag}.jpg")
    (d / "ok").write_text("")
    return f"{name} {sorted(p.name for p in d.glob('*.jpg'))}"


def safe(f, *a):
    try:
        return f(*a)
    except Exception as e:
        return f"FAILED {a[0]}: {e!r}"


if __name__ == "__main__":
    with cf.ThreadPoolExecutor(8) as ex:
        for r in [
            *[ex.submit(safe, model, n) for n in SRC["models"]],
            *[ex.submit(safe, surface, n, r) for n, r in SRC["surfaces"].items()],
        ]:
            print(r.result())
