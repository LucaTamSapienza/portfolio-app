"""Cast and moves in one file the game reads by itself (src/play/folk.ts).
   uv run --with numpy --with pillow python tools/blender/folk/pack.py <cast dir> <moves dir> <out.bin>
Length of the header, the header as JSON, then plain arrays: points in tenths of a millimetre, turns as sixteen bit quaternions. Y up, front +Z."""

import sys, os, json, struct, numpy as np

D, M, OUT = sys.argv[1:4]
blob, size = [], 0
turn = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)


def put(a, t):
    global size
    assert np.isfinite(a).all()
    a = np.ascontiguousarray(a, t).tobytes()
    a += b"\0" * (-len(a) % 4)
    at = size
    blob.append(a)
    size += len(a)
    return at


head = {"casts": {}, "moves": {}}
for f in sorted(os.listdir(D)):
    if not f.endswith(".npz"):
        continue
    z = np.load(f"{D}/{f}")
    lods = []
    for L in (0, 1):
        V = turn(z[f"V{L}"])
        n = len(V)
        lods.append(
            dict(
                n=n,
                f=len(z[f"F{L}"]) * 3,
                p=put(np.round(V * 1e4), "<i2"),
                nor=put(np.round(turn(z[f"N{L}"]) * 127), "i1"),
                s=put(np.clip(np.round(z[f"S{L}"] * 128), 0, 255), "u1"),
                r=put(z[f"R{L}"], "u1"),
                j=put(z[f"J{L}"], "u1"),
                w=put(
                    (lambda w: np.concatenate([w[:, :1] + 255 - w.sum(1, keepdims=True), w[:, 1:]], 1))(
                        np.round(z[f"W{L}"] * 255).astype(int)
                    ),
                    "u1",
                ),
                i=put(z[f"F{L}"], "<u2"),
                **({"u": put(np.round(np.clip(z[f"U{L}"], 0, 1) * 65535), "<u2")} if f"U{L}" in z else {}),
            )
        )
    head["casts"][f[:-4]] = dict(
        H=turn(z["H"]).round(4).ravel().tolist(),
        tall=round(float(z["tall"]), 3),
        lod=lods,
        **({"hand": turn(z["hand"]).round(4).reshape(2, 15).tolist()} if "hand" in z else {}),
        **({"parent": z["parent"].tolist()} if "parent" in z else {}),
    )
for f in sorted(os.listdir(M)):
    if not f.endswith(".npz"):
        continue
    z = np.load(f"{M}/{f}")
    Q = z["Q"]
    Q = Q / np.linalg.norm(Q, axis=-1, keepdims=True)
    head["moves"][f[:-4]] = dict(
        n=len(Q),
        b=Q.shape[1],
        fps=float(z["fps"]),
        stride=float(z["stride"]),
        q=put(np.round(np.concatenate([turn(Q[..., 1:]), Q[..., :1]], -1) * 32767), "<i2"),
        p=put(np.round(turn(z["P"]) * 1e4), "<i2"),
    )
import folds

b = folds.picture()
head["folds"] = dict(at=put(np.frombuffer(b, "u1"), "u1"), size=len(b))
import moves

head["parent"] = moves.PARENT
h = json.dumps(head, separators=(",", ":")).encode()
h += b" " * (-len(h) % 4)
open(OUT, "wb").write(struct.pack("<I", len(h)) + h + b"".join(blob))
print(OUT, (len(h) + size) // 1024, "KB", len(h) // 1024, "of header")
