# From the bakes to what the game downloads: one shape file with two levels, four sheets.
#   uv run --with numpy --with scipy --with pillow python sheets.py <work> <out>
import sys, json, struct, subprocess, numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd

W, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
full = np.load(W / "full.npy")
info = {"lamps": {}}
used = np.load(W / "bronze_used.npy")[::2, ::2]
lin = lambda a: np.where(a <= 0.0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - 0.055)
ch, ch2 = [], []


def calm(a, ok):
    """Single lost paths go, and what was baked runs past the edge of every island: the last texels of an island are baked by halves."""
    m = nd.median_filter(a, 3)
    a = np.where(np.abs(a - m) > 0.35 * m + 0.01, m, a)
    sure = nd.binary_erosion(ok, iterations=2)
    i = nd.distance_transform_edt(~sure, return_distances=False, return_indices=True)
    return a[i[0], i[1]]


for k in ("sky", "flood", "answer"):
    a = calm(np.load(W / f"light_{k}.npy").astype("f4").mean(2), full)
    b = calm(np.load(W / f"light_{k}_bronze.npy").astype("f4").mean(2), used)
    top = float(np.percentile(a[full], 99.6))
    info["lamps"][k] = round(top, 4)
    info.setdefault("mean", {})[k] = round(float(a[full].mean() / top), 4)
    ch.append(lin(np.clip(a / top, 0, 1)))
    ch2.append(lin(np.clip(b / top, 0, 1)))
Image.fromarray((np.stack(ch, 2) * 255 + 0.5).astype("u1")).save(W / "bake.png")
Image.fromarray((np.stack(ch2, 2) * 255 + 0.5).astype("u1")).save(W / "bronze_bake.png")
jobs = {
    "color": ["-q", 200, "-srgb"],
    "bake": ["-q", 200, "-srgb"],
    "orm": ["-q", 128, "-linear"],
    "normal": ["-q", 190, "-linear", "-normal_map"],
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
            str(OUT / f"colossus_{who}{k}.ktx2"),
            str(W / f"{who}{k}.png"),
        ],
        stdout=subprocess.DEVNULL,
    )
    for who in ("", "bronze_")
    for k, o in (
        jobs
        if not who
        else {
            **jobs,
            "orm": ["-q", 235, "-linear"],
            "color": ["-q", 245, "-srgb"],
            "fine": ["-q", 170, "-linear", "-normal_map"],
            "grain": ["-q", 235, "-linear"],
        }
    ).items()
]  # the bronze keeps its shading in the orm sheet, and twice the relief in the fine one

d = np.load(W / "unfolded.npz")
N = np.load(W / "normals.npz")["N"]
turn = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]].astype("f4")
P, N, U, I = turn(d["P"]), turn(N), d["U"].astype("f4"), d["I"].astype("u4")
b = np.load(W / "bronze.npz")
BP, BN, BU, BI, BG = turn(b["P"]), turn(b["N"]), b["U"].astype("f4"), b["I"].astype("u4"), b["names"]


def tidy(P, N, U, f):
    keep, inv = np.unique(f, return_inverse=True)
    return P[keep], N[keep], U[keep], inv.reshape(-1, 3).astype("u4")


things = {"stone": (P, N, U, I), "bronze": tidy(BP, BN, BU, BI)}
blob = bytearray()
views, acc, meshes, nodes = [], [], [], []


def put(a, kind, comp, target, **k):
    while len(blob) % 4:
        blob.append(0)
    views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
    blob.extend(a.tobytes())
    acc.append({"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": kind, **k})
    return len(acc) - 1


for name, (p, n, u, i) in things.items():
    u = np.c_[u[:, 0], 1 - u[:, 1]].astype("f4")
    meshes.append(
        {
            "name": name,
            "primitives": [
                {
                    "attributes": {
                        "POSITION": put(p, "VEC3", 5126, 34962, min=p.min(0).tolist(), max=p.max(0).tolist()),
                        "NORMAL": put(n, "VEC3", 5126, 34962),
                        "TEXCOORD_0": put(u, "VEC2", 5126, 34962),
                    },
                    "indices": put(i.ravel(), "SCALAR", 5125, 34963),
                    "material": int(name.startswith("bronze")),
                }
            ],
        }
    )
    nodes.append({"name": name, "mesh": len(meshes) - 1})
    info[name] = len(i)
while len(blob) % 4:
    blob.append(0)
t = json.dumps(
    {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": [{"name": "marble", "doubleSided": True}, {"name": "bronze", "doubleSided": True}],
        "accessors": acc,
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
    }
).encode()
t += b" " * (-len(t) % 4)
(W / "raw.glb").write_bytes(
    struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(blob))
    + struct.pack("<II", len(t), 0x4E4F534A)
    + t
    + struct.pack("<II", len(blob), 0x004E4942)
    + bytes(blob)
)
# from far away a third of the triangles do. The seams of the sheet stay where they are, or her face would break along them
for name, keep in (("colossus", 1), ("colossus_far", 0.28)):
    r = subprocess.run(
        [
            "npx",
            "-y",
            "gltfpack@0.24",
            "-i",
            str(W / "raw.glb"),
            "-o",
            str(OUT / f"{name}.glb"),
            "-si",
            str(keep),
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
            "-v",
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    print(name, [l for l in r.stdout.splitlines() if "triangles" in l][-1:])
for k, q in (("color", 90), ("orm", 92)):
    Image.open(W / f"bronze_{k}.png").convert("RGB").save(
        OUT / f"colossus_bronze_{k}_fine.webp", quality=q, method=5, use_sharp_yuv=True
    )  # for whoever comes close, on a computer: etc1s makes squares out of a relief this soft
assert not any(p.wait() for p in run)
json.dump(info, open(OUT / "colossus.json", "w"))
print(info)
print({f.name: f.stat().st_size // 1024 for f in sorted(OUT.glob("colossus*"))}, "KB")
