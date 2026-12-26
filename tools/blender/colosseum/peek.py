"""Contact sheet of baked light: uvrun.sh peek.py DIR out.png piece [...]"""

import sys, numpy as np
from PIL import Image

D, out, *n = sys.argv[1:]
f = lambda v, s: (np.clip(v / s, 0, 1) ** 0.45 * 255).astype("u1")
rows = []
for p in n:
    r = np.load(f"{D}/{p}.light.npy").astype("f4")
    m = r[..., 8] > 0
    q = [np.percentile(r[..., k][m], 99.5) for k in range(8)]
    print(p, "99.5%:", np.round(q, 2))
    rows.append(np.concatenate([f(r[..., k], max(q[k], 1e-6)) for k in (0, 1, 3, 4, 5)], 1))
Image.fromarray(np.concatenate(rows, 0)).save(out)
