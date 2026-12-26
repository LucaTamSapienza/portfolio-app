"""Everything in one plain GLB: python assemble.py trees.npz far.json out.glb. The packer squeezes it afterwards."""

import json, struct, sys
import numpy as np

SIZE = 2048
Z = np.load(sys.argv[1])
far = json.load(open(sys.argv[2]))
blob, views, acc, meshes, nodes, roots = bytearray(), [], [], [], [], []


def put(a, typ, comp, norm=False, target=34962, box=False):
    while len(blob) % 4:
        blob.append(0)
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target))
    blob.extend(a.tobytes())
    acc.append(
        dict(
            bufferView=len(views) - 1,
            componentType=comp,
            count=len(a),
            type=typ,
            **(dict(normalized=True) if norm else {}),
            **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if box else {}),
        )
    )
    return len(acc) - 1


def coarse(C):
    return np.stack(
        [np.round(C[:, i] * n) / n for i, n in enumerate((42, 20, 15, 1))], 1
    )  # steps nobody can see, and the packer loves them


def mesh(P, N, U, C, F, mat):
    N = np.round(N * 40) / 40
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
    C = coarse(C)
    at = dict(
        POSITION=put(P.astype("f4"), "VEC3", 5126, box=True),
        NORMAL=put(N.astype("f4"), "VEC3", 5126),
        TEXCOORD_0=put((np.clip(U, 0, 1) * 65535 + 0.5).astype("u2"), "VEC2", 5123, True),
        COLOR_0=put((np.clip(C, 0, 1) * 255 + 0.5).astype("u1"), "VEC4", 5121, True),
    )
    meshes.append(
        dict(
            name=("bark", "leaf")[mat],
            primitives=[dict(attributes=at, indices=put(F.astype("u4").ravel(), "SCALAR", 5125, target=34963), material=mat)],
        )
    )
    nodes.append(dict(name=("bark", "leaf")[mat], mesh=len(meshes) - 1))
    return len(nodes) - 1


def group(name, kids):
    nodes.append(dict(name=name, children=kids))
    roots.append(len(nodes) - 1)


total = {}
for n in sorted({k.split("/")[0] for k in Z.files}):
    for lod in "01":
        g = lambda k: [Z[f"{n}/{lod}/{k}/{a}"] for a in "PNUCF"]
        kids = [mesh(*g(k), i) for i, k in enumerate(("bark", "leaf")) if len(g(k)[4])]
        group(f"{n}_lod{lod}", kids)
        total[f"{n}_lod{lod}"] = sum(len(g(k)[4]) for k in ("bark", "leaf"))
for n, shots in far.items():
    P, N, U, F, A = [], [], [], [], []  # colour alpha 1: one of four pictures, drawn when it is the one that faces the eye
    for kind, s in shots.items():
        x0, y0, x1, y1 = [v / SIZE for v in s["box"]]
        a, b = s["lo"], s["hi"]
        t = int(kind[4:]) * np.pi / 4 if kind != "top" else None
        A += [float("side3" in shots and kind != "top")] * 4
        right, up, face = (
            (np.array([np.cos(t), 0, -np.sin(t)]), np.array([0, 1.0, 0]), np.array([np.sin(t), 0, np.cos(t)]))
            if t is not None
            else (np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, 1.0, 0]))
        )
        at = (
            face * 0
            if t is not None
            else face
            * (shots["side0"]["lo"][1] + (shots["side0"]["hi"][1] - shots["side0"]["lo"][1]) * (0.74 if n.startswith("pine") else 0.5))
        )
        k = len(P)
        for x, y, u, v in ((a[0], a[1], x0, y1), (b[0], a[1], x1, y1), (b[0], b[1], x1, y0), (a[0], b[1], x0, y0)):
            P.append(right * x + up * y + at)
            N.append(face)
            U.append((u, v))
        F += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    group(f"{n}_lod2", [mesh(np.array(P), np.array(N), np.array(U), np.c_[np.tile([1, 0.3, 0.5], (len(P), 1)), A], np.array(F), 1)])
    total[f"{n}_lod2"] = len(F)
doc = dict(
    asset=dict(version="2.0", generator="trees"),
    scene=0,
    scenes=[dict(nodes=roots)],
    nodes=nodes,
    meshes=meshes,
    materials=[dict(name="bark"), dict(name="leaf", doubleSided=True, alphaMode="MASK")],
    accessors=acc,
    bufferViews=views,
    buffers=[dict(byteLength=len(blob))],
)
j = json.dumps(doc).encode()
j += b" " * (-len(j) % 4)
blob += b"\0" * (-len(blob) % 4)
open(sys.argv[3], "wb").write(
    struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(blob))
    + struct.pack("<II", len(j), 0x4E4F534A)
    + j
    + struct.pack("<II", len(blob), 0x004E4942)
    + blob
)
print(total)
