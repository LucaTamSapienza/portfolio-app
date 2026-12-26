"""Opens the photo scan of the real wall:  uvrun.sh -I scan.py MODEL.glb OUTDIR   -> its pictures and mesh.npz, for stains.py
The file comes from the net: it is read as plain numbers and nothing in it is ever run."""

import sys, json, struct, numpy as np, pathlib

src, out = sys.argv[1], pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
b = open(src, "rb").read()
n = struct.unpack("<I", b[12:16])[0]
j = json.loads(b[20 : 20 + n])
B = b[20 + n + 8 :]
for i, im in enumerate(j["images"]):
    v = j["bufferViews"][im["bufferView"]]
    o = v.get("byteOffset", 0)
    (out / f"img{i}.{'png' if im['mimeType'] == 'image/png' else 'jpeg'}").write_bytes(B[o : o + v["byteLength"]])
T = {5126: "f4", 5125: "u4", 5123: "u2", 5121: "u1"}
C = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def acc(i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    c = C[a["type"]]
    t = np.dtype(T[a["componentType"]])
    s = v.get("byteStride", c * t.itemsize)
    o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    r = np.frombuffer(B, "u1", count=(a["count"] - 1) * s + c * t.itemsize, offset=o)
    idx = np.arange(a["count"])[:, None] * s + np.arange(c * t.itemsize)
    return r[idx].copy().view(t).reshape(a["count"], c)


d = {}
for k, m in enumerate(j["meshes"]):
    p = m["primitives"][0]
    d[f"{k}P"] = acc(p["attributes"]["POSITION"])
    d[f"{k}N"] = acc(p["attributes"]["NORMAL"]) if "NORMAL" in p["attributes"] else 0
    d[f"{k}uv"] = acc(p["attributes"]["TEXCOORD_0"])
    d[f"{k}F"] = acc(p["indices"]).reshape(-1, 3)
    d[f"{k}m"] = p["material"]
    print(k, d[f"{k}P"].min(0), d[f"{k}P"].max(0), len(d[f"{k}F"]))
np.savez(out / "mesh.npz", **d)
