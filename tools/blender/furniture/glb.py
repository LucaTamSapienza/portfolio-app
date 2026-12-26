"""Packs pieces and sheets into the one file the game downloads:  uvrun.sh glb.py WORK OUTDIR
Sheets travel inside as KTX2: colour and ORM small, normals careful. Points stay plain numbers, because the game bakes places into them."""

import json
import struct
import subprocess
import sys
from pathlib import Path
import numpy as np

W, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
info = json.load(open(W / "info.json"))
G = np.load(W / "geo.npz")
GREEN = [0.046, 0.178, 0.084, 1]
jobs = {
    "color": ["-etc1s", "-q", 225, "-comp_level", 2, "-srgb"],
    "orm": ["-etc1s", "-q", 140, "-comp_level", 2, "-linear"],
    "normal": ["-etc1s", "-q", 255, "-comp_level", 2, "-linear", "-normal_map"],
}
run = [
    subprocess.Popen(
        ["nice", "basisu", "-file", str(W / f"{k}.png"), *map(str, o), "-mipmap", "-ktx2", "-output_file", str(W / f"{k}.ktx2")],
        stdout=subprocess.DEVNULL,
    )
    for k, o in jobs.items()
]
assert not any(p.wait() for p in run), "basisu failed"
sheets = [(W / f"{k}.ktx2").read_bytes() for k in jobs]
blob = bytearray()
views, acc, meshes, nodes = [], [], [], []


def view(b, target=None):
    while len(blob) % 4:
        blob.append(0)
    views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(b), **({"target": target} if target else {})})
    blob.extend(b)
    return len(views) - 1


def accessor(a, kind, comp, target, **k):
    acc.append({"bufferView": view(a.tobytes(), target), "componentType": comp, "count": len(a), "type": kind, **k})
    return len(acc) - 1


tex = {"baseColorTexture": {"index": 0}, "metallicRoughnessTexture": {"index": 1}}
full = lambda name, **k: {
    "name": name,
    "doubleSided": True,
    "pbrMetallicRoughness": {**tex, "metallicFactor": 1, "roughnessFactor": 1, **k},
    "normalTexture": {"index": 2},
    "occlusionTexture": {"index": 1},
}
plain = lambda name, c, r, **k: {
    "name": name,
    "pbrMetallicRoughness": {"baseColorFactor": c, "metallicFactor": 0, "roughnessFactor": r},
    **k,
}
MAT = {
    "solid": full("solid"),
    "tint": full("tint", baseColorFactor=GREEN),
    "glass_lamp": plain("glass_lamp", [0.62, 0.60, 0.52, 0.30], 0.16, alphaMode="BLEND", doubleSided=True),
    "light_lamp": plain("light_lamp", [0.78, 0.75, 0.66, 1], 0.3),
    "light_red": plain("light_red", [0.13, 0.008, 0.008, 1], 0.18),
    "light_amber": plain("light_amber", [0.19, 0.072, 0.010, 1], 0.18),
    "light_green": plain("light_green", [0.010, 0.085, 0.052, 1], 0.18),
}
order = list(MAT)
total = {}
for n in info["nodes"]:
    prims = []
    count = 0
    for key, kind in sorted(n["prims"], key=lambda p: order.index(p[1])):
        P, N, U, F = (G[f"{key}_{k}"] for k in "PNUF")
        U = np.stack([U[:, 0], 1 - U[:, 1]], 1)
        count += len(F)
        a = {
            "POSITION": accessor(P, "VEC3", 5126, 34962, min=P.min(0).tolist(), max=P.max(0).tolist()),
            "NORMAL": accessor(N, "VEC3", 5126, 34962),
            "TEXCOORD_0": accessor(U.astype("f4"), "VEC2", 5126, 34962),
        }
        prims.append({"attributes": a, "indices": accessor(F.astype("u4").ravel(), "SCALAR", 5125, 34963), "material": order.index(kind)})
    meshes.append({"name": n["name"], "primitives": prims})
    kids = []
    total[n["name"]] = count
    for s, t in n["sockets"].items():
        nodes.append({"name": s, "translation": [round(x, 4) for x in t]})
        kids.append(len(nodes) - 1)
    nodes.append({"name": n["name"], "mesh": len(meshes) - 1, **({"children": kids} if kids else {})})
kids = {c for n in nodes for c in n.get("children", [])}
images = [{"bufferView": view(b), "mimeType": "image/ktx2", "name": k} for k, b in zip(jobs, sheets)]
j = {
    "asset": {"version": "2.0", "generator": "tools/blender/furniture"},
    "extensionsUsed": ["KHR_texture_basisu"],
    "extensionsRequired": ["KHR_texture_basisu"],
    "scene": 0,
    "scenes": [{"nodes": [i for i in range(len(nodes)) if i not in kids]}],
    "nodes": nodes,
    "meshes": meshes,
    "materials": list(MAT.values()),
    "textures": [{"sampler": 0, "extensions": {"KHR_texture_basisu": {"source": i}}} for i in range(3)],
    "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
    "images": images,
    "accessors": acc,
    "bufferViews": views,
    "buffers": [{"byteLength": len(blob)}],
}
while len(blob) % 4:
    blob.append(0)
t = json.dumps(j, separators=(",", ":")).encode()
t += b" " * (-len(t) % 4)
raw = W / "raw.glb"
raw.write_bytes(
    struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(blob))
    + struct.pack("<II", len(t), 0x4E4F534A)
    + t
    + struct.pack("<II", len(blob), 0x004E4942)
    + bytes(blob)
)
r = subprocess.run(
    [
        "npx",
        "-y",
        "gltfpack@0.24",
        "-i",
        str(raw),
        "-o",
        str(OUT / "street.glb"),
        "-si",
        "1",
        "-kn",
        "-km",
        "-ke",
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
if r.returncode:
    print("Error", r.stdout, r.stderr)
    sys.exit(1)
json.dump({"triangles": total}, open(W / "count.json", "w"))
print(
    "GLB",
    (OUT / "street.glb").stat().st_size // 1024,
    "KB; sheets",
    [len(b) // 1024 for b in sheets],
    "KB; shapes",
    len(blob) // 1024 - sum(map(len, sheets)) // 1024,
    "KB before packing",
)
