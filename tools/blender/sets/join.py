# Puts the chunks of each map together and lets the colours run a little over the edges.   uvrun.sh join.py DIR atlas [atlas]
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

D = Path(sys.argv[1])


def one(job):
    g, w = job
    parts = [np.load(f) for f in sorted(D.glob(f"{g}_{w}_[0-9]*.npy"))]
    if not parts:
        return f"no {g} {w}"
    out = parts[0].copy()
    for p in parts[1:]:
        m = p[..., 3] > 0
        out[m] = p[m]
    on = out[..., 3] > 0
    i = distance_transform_edt(~on, return_distances=False, return_indices=True)
    Image.fromarray(out[..., :3][i[0], i[1]]).save(D / f"{g}_{w}.png", compress_level=1)
    return f"{g} {w} {out.shape[0]} covered {on.mean():.2f}"


with ThreadPoolExecutor(3) as ex:
    for r in ex.map(one, [(g, w) for g in sys.argv[2:] for w in ("colour", "orm", "normal")]):
        print(r)
