# From the bakes to what the game downloads: one shape file with two levels, four sheets.
#   uv run --with numpy --with scipy --with pillow --with fast-simplification python sheets.py <work> <out>
import sys, json, struct, subprocess, numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd
import fast_simplification as fs
W, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True); full = np.load(W / "full.npy"); S = len(full); sure = nd.binary_erosion(full, iterations=2); near = nd.distance_transform_edt(~sure, return_distances=False, return_indices=True)  # the last texels of an island are baked by halves
info = {"lamps": {}}; ch = []
for k in ("sky", "flood", "answer"):
    a = np.load(W / f"light_{k}.npy").astype("f4").mean(2); m = nd.median_filter(a, 3); a = np.where(np.abs(a - m) > 0.35 * m + 0.01, m, a)      # single lost paths
    top = float(np.percentile(a[full], 99.6)); info["lamps"][k] = round(top, 4); info.setdefault("mean", {})[k] = round(float(a[full].mean() / top), 4); a = np.clip(a / top, 0, 1)[near[0], near[1]]; ch.append(np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055))
Image.fromarray((np.stack(ch, 2) * 255 + 0.5).astype("u1")).save(W / "bake.png")
jobs = {"color": ["-q", 200, "-srgb"], "bake": ["-q", 200, "-srgb"], "orm": ["-q", 128, "-linear"], "normal": ["-q", 190, "-linear", "-normal_map"]}
run = [subprocess.Popen(["nice", "basisu", "-ktx2", "-etc1s", "-comp_level", "2", *map(str, o), "-mipmap", "-output_file", str(OUT / f"head_{k}.ktx2"), str(W / f"{k}.png")], stdout=subprocess.DEVNULL) for k, o in jobs.items()]

d = np.load(W / "unfolded.npz"); N = np.load(W / "normals.npz")["N"]; turn = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]].astype("f4"); P, N, U, I = turn(d["P"]), turn(N), d["U"].astype("f4"), d["I"].astype("u4")
def far(n):
    """Fewer triangles over the same sheet: every point left keeps the place on the sheet of the one it came from."""
    from scipy.spatial import cKDTree
    A = np.c_[P, U * 1.2].astype("f4"); p, f = fs.simplify(P, I, target_count=n, agg=3); i = cKDTree(P).query(p)[1]; f = i[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; keep, inv = np.unique(f, return_inverse=True); return P[keep], N[keep], U[keep], inv.reshape(-1, 3).astype("u4")
blob = bytearray(); views, acc, meshes, nodes = [], [], [], []
def put(a, kind, comp, target, **k):
    while len(blob) % 4: blob.append(0)
    views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target}); blob.extend(a.tobytes()); acc.append({"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": kind, **k}); return len(acc) - 1
for name, (p, n, u, i) in {"head": (P, N, U, I), "head_far": far(5200)}.items():
    u = np.c_[u[:, 0], 1 - u[:, 1]].astype("f4"); meshes.append({"name": name, "primitives": [{"attributes": {"POSITION": put(p, "VEC3", 5126, 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), "NORMAL": put(n, "VEC3", 5126, 34962), "TEXCOORD_0": put(u, "VEC2", 5126, 34962)}, "indices": put(i.ravel(), "SCALAR", 5125, 34963), "material": 0}]}); nodes.append({"name": name, "mesh": len(meshes) - 1}); info[name] = len(i)
while len(blob) % 4: blob.append(0)
t = json.dumps({"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0, 1]}], "nodes": nodes, "meshes": meshes, "materials": [{"name": "solid", "doubleSided": True}], "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}).encode(); t += b" " * (-len(t) % 4)
(W / "raw.glb").write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(blob)) + struct.pack("<II", len(t), 0x4E4F534A) + t + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
r = subprocess.run(["npx", "-y", "gltfpack@0.24", "-i", str(W / "raw.glb"), "-o", str(OUT / "head.glb"), "-si", "1", "-kn", "-km", "-kv", "-cc", "-vpf", "-vtf", "-vn", "10", "-vp", "15"], capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr
assert not any(p.wait() for p in run); json.dump(info, open(OUT / "head.json", "w")); print(info); print({f.name: f.stat().st_size // 1024 for f in sorted(OUT.iterdir())}, "KB")
