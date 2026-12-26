# The bronze alone, ready for the game: the seven sheets that bronze.py and relight_sheet.py have painted.
#   uv run --with pillow python bronze_pack.py <work> <out>
import sys, subprocess
from pathlib import Path
from PIL import Image

W, OUT = Path(sys.argv[1]), Path(sys.argv[2])
jobs = {
    "color": ["-q", 245, "-srgb"],
    "bake": ["-q", 200, "-srgb"],
    "orm": ["-q", 235, "-linear"],
    "normal": ["-q", 190, "-linear", "-normal_map"],
    "fine": ["-q", 170, "-linear", "-normal_map"],
    "grain": ["-q", 235, "-linear"],
}
run = [
    subprocess.Popen(
        [
            "nice",
            "basisu",
            "-ktx2",
            "-etc1s",
            "-comp_level",
            "2",
            *map(str, o),
            "-mipmap",
            "-output_file",
            str(OUT / f"colossus_bronze_{k}.ktx2"),
            str(W / f"bronze_{k}.png"),
        ],
        stdout=subprocess.DEVNULL,
    )
    for k, o in jobs.items()
]
for k, q in (("color", 90), ("orm", 92)):
    Image.open(W / f"bronze_{k}.png").convert("RGB").save(OUT / f"colossus_bronze_{k}_fine.webp", quality=q, method=5, use_sharp_yuv=True)
assert not any(p.wait() for p in run)
print({f.name: f.stat().st_size // 1024 for f in sorted(OUT.glob("colossus_bronze*"))}, "KB")
