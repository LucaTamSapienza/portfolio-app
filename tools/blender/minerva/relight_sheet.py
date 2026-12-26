# The three pictures of relight.py in one sheet.   uv run --with numpy --with scipy --with pillow python relight_sheet.py <work> <colossus.json> <bronze_used.npy>
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage as nd

W, info, used = sys.argv[1], json.load(open(sys.argv[2])), np.load(sys.argv[3])[::2, ::2]
ch = []
sure = nd.binary_erosion(used, iterations=2)
at = nd.distance_transform_edt(~sure, return_distances=False, return_indices=True)
for k in ("sky", "flood", "answer"):
    a = np.load(f"{W}/light_{k}_bronze.npy").astype("f4").mean(2)
    m = nd.median_filter(a, 3)
    a = np.where(np.abs(a - m) > 0.3 * m + 0.01, m, a)
    a = nd.gaussian_filter(a[at[0], at[1]], 0.7)
    a = np.clip(a / info["lamps"][k], 0, 1)
    ch.append(np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055))
Image.fromarray((np.stack(ch, 2) * 255 + 0.5).astype("u1")).save(f"{W}/bronze_bake.png")
