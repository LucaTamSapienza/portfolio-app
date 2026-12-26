# Rewrites the street rows of CREDITS.md from the register and from what was really downloaded.   uvrun.sh credits.py
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sheets import SKIES, ROOT

F, SRC = ROOT / "CREDITS.md", ROOT / ".lavoro/scarichi/strade-tex"
sets = json.loads((ROOT / "src/world/materials.json").read_text())["sets"]
rows = []
for k, s in sets.items():
    kind, _, name = s["src"].partition(":")
    if kind in ("ph", "acg"):
        i = json.loads((SRC / name / "info.json").read_text())
        rows.append(f"| {i['name']} | street surface `{k}` | {i['author']} | {i['licence']} | {i['url']} |")
rows += [
    f"| {n} | leaves in the greenery of the streets | ambientCG | CC0 | https://ambientcg.com/a/{n} |"
    for n in ("LeafSet009", "LeafSet010", "LeafSet017", "LeafSet029", "Foliage001", "Foliage002", "Foliage003", "Foliage007")
]
for place, (n, _) in SKIES.items():
    if (ROOT / f".lavoro/assets/tex/sky_{place}.ktx2").exists():
        import urllib.request

        a = json.loads(
            urllib.request.urlopen(
                urllib.request.Request(f"https://api.polyhaven.com/info/{n}", headers={"User-Agent": "asset-fetch/1.0"}), timeout=30
            ).read()
        )["authors"]
        rows.append(f"| {n} | sky of `{place}` | {', '.join(a)} | CC0 | https://polyhaven.com/a/{n} |")
keep = [
    l for l in F.read_text().rstrip().split("\n") if not any(t in l for t in ("street surface `", "greenery of the streets", "| sky of `"))
]
F.write_text("\n".join(keep + rows) + "\n")
print(len(rows), "rows")
