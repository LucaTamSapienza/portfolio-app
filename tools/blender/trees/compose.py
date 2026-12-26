"""Puts the leaf sheet together: colours bleed under the cut-out so no edge turns white, then PNG for the packer.
uv run --with numpy --with scipy --with pillow python compose.py DIR     reads spray_*.npy and, once they exist, far_*.npy"""

import json, sys
import numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sheet import CELLS, SIZE

D = Path(sys.argv[1])
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
C, A = np.zeros((SIZE, SIZE, 4)), np.zeros((SIZE, SIZE, 4))
for i, n in enumerate(("spray", "far")):
    if not (D / f"{n}_col.npy").exists():
        continue
    s = slice(i * SIZE // 2, (i + 1) * SIZE // 2)
    C[s], A[s] = np.load(D / f"{n}_col.npy"), np.load(D / f"{n}_aux.npy")
a = np.clip(C[..., 3], 0, 1)
k = np.maximum(a, 1e-3)[..., None]
col, aux = C[..., :3] / k, A[..., :3] / k


def bleed(img, a, box):
    x0, y0, x1, y1 = box
    m = a[y0:y1, x0:x1] > 0.35
    if not m.any():
        return
    i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    q = img[y0:y1, x0:x1][i[0], i[1]]
    soft = np.stack([nd.gaussian_filter(q[..., c], 5) for c in range(q.shape[-1])], -1)
    w = np.clip(nd.distance_transform_edt(~m) / 6, 0, 1)[..., None]
    img[y0:y1, x0:x1] = q * (1 - w) + soft * w


FAR = (
    {f"{n}/{k}": v["box"] for n, q in json.loads((D / "far.json").read_text()).items() for k, v in q.items()}
    if (D / "far.json").exists()
    else {}
)
for b in list(CELLS.values()) + list(FAR.values()):
    bleed(col, a, b)
    bleed(aux, a, b)
for x0, y0, x1, y1 in list(CELLS.values()):  # nothing touches the edge of its cell, or it would leave a straight cut in the sky
    if a[y0:y1, x0:x1].min() < 0.9:
        a[y0 : y0 + 3, x0:x1] = 0
        a[y0:y1, x0 : x0 + 3] = 0
        a[y0:y1, x1 - 3 : x1] = 0
Image.fromarray((np.dstack([srgb(np.clip(col, 0, 1)), a]) * 255 + 0.5).astype("u1")).save(D / "leaf_c.png")
Image.fromarray((np.clip(aux, 0, 1) * 255 + 0.5).astype("u1")).save(D / "leaf_n.png")
for n, (x0, y0, x1, y1) in CELLS.items():  # how much of each spray survives the cut at every mip
    q = a[y0:y1, x0:x1]
    r = [(q > 0.5).mean()]
    while min(q.shape) > 8:
        q = q.reshape(q.shape[0] // 2, 2, q.shape[1] // 2, 2).mean((1, 3))
        r.append((q > 0.5).mean())
    print(
        f"{n:11s} mean {a[y0:y1, x0:x1].mean():.2f} kept",
        " ".join(f"{v:.2f}" for v in r),
        "colour",
        col[y0:y1, x0:x1][a[y0:y1, x0:x1] > 0.5].mean(0).round(3),
    )
