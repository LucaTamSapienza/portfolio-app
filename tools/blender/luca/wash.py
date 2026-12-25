"""The last wash of the jeans. Seen from the saddle a leg is eighty pixels wide: pale cloth with pale seams is a tube of satin.
Darker, dyed where the cloth is doubled and rubbed where it is not, with a thread that shows.
uv run --with numpy --with pillow --with scipy python tools/blender/luca/wash.py <cloth.png> <out.png>
The picture comes out of the model with tools/assets/dump.mjs and goes back with repaint.mjs (cloth_albedo)."""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur

im = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32) / 255
n = im.shape[0]; k = n / 2048
lin = np.where(im <= .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4)
x0, x1, y0, y1 = 0, int(1494 * k), int(1139 * k), n
q = lin[y0:y1, x0:x1]; L = q @ np.array([.2126, .7152, .0722], np.float32)
h, w = L.shape; X = np.arange(w)[None, :] / k; Y = np.arange(h)[:, None] / k

wide = blur(L, 26 * k); fine = L / np.maximum(blur(L, 5 * k), 1e-4); patch = wide / blur(L, 150 * k)
seams = [0, 360, 746, 1106, 1494]                                    # where a panel ends, in the pattern
d = np.min([np.abs(X - s) for s in seams], axis=0) * np.ones_like(L)
t = .40 * np.ones_like(L)                                            # 0 deep indigo, 1 white with wear
t += 1.9 * (patch - 1) + .55 * (np.clip(fine, .6, 1.5) - 1)
t -= .16 * np.exp(-(d / 60) ** 2)                                    # the sides keep their dye
t -= .34 * np.exp(-(d / 7) ** 2); t += .26 * np.exp(-((d - 17) / 6) ** 2)   # a valley, and the ridge next to it that rubs on everything
mid = np.min([np.abs(X - m) for m in (180, 926)], axis=0)            # the two fronts: thigh and knee
t += .20 * np.exp(-(mid / 95) ** 2) * (np.exp(-((Y - 250) / 210) ** 2) + .8 * np.exp(-((Y - 540) / 90) ** 2))
rng = np.random.default_rng(5); slub = blur(rng.standard_normal((1, w)), (0, 1.2 * k)); slub /= slub.std(); t += .025 * slub
cloud = blur(rng.standard_normal((h, w)), 46 * k); t += .05 * cloud / cloud.std()
low = np.exp(-((910 - Y) / 26) ** 2); t += .16 * low * (blur(rng.standard_normal((h, w)), 5 * k) * 12 * k > .2)   # the hem frays
t = np.clip(t, 0, 1)[..., None]
deep, worn = np.array([.026, .039, .072], np.float32), np.array([.195, .245, .31], np.float32)
out = deep * (worn / deep) ** t
dirt = (np.clip(Y - 780, 0, 130) / 130) ** 2; out = out * (1 - .22 * dirt[..., None]) + np.array([.012, .010, .007]) * dirt[..., None]
odd = q[..., 0] / np.maximum(q[..., 2], 1e-4); odd = blur(odd - blur(odd, 14 * k), .6 * k)
thread = np.clip((odd - .045) / .09, 0, 1)[..., None]              # what is redder than the cloth around it is thread
out = out * (1 - .8 * thread) + np.array([.30, .185, .075]) * .8 * thread
lin[y0:y1, x0:x1] = out
s = np.where(lin <= .0031308, lin * 12.92, 1.055 * np.maximum(lin, 0) ** (1 / 2.4) - .055)
Image.fromarray((np.clip(s, 0, 1) * 255 + .5).astype(np.uint8)).save(sys.argv[2])
print('jeans', [round(float(v), 3) for v in out.mean((0, 1))])
