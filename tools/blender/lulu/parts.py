"""Split the second source into its connected pieces, biggest first: body, eyes, whiskers. python parts.py <W>"""

import sys
from os.path import join
import numpy as np, trimesh

W = sys.argv[1]
d = np.load(join(W, "curious.npz"))
V, F, n = [], [], 0
for i in range(3):
    V.append(d[f"v{i}"])
    F.append(d[f"f{i}"] + n)
    n += len(V[-1])
m = trimesh.Trimesh(np.concatenate(V), np.concatenate(F), process=False)
m.merge_vertices(merge_tex=True, merge_norm=True)
cs = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))[:14]
np.savez(join(W, "curious_parts.npz"), **{f"{k}{i}": a for i, c in enumerate(cs) for k, a in (("v", c.vertices), ("f", c.faces))})
