"""window_face.py <window.glb> <out.glb>: the face of the man at the lit window, once window.py has photographed him.
The screen he reads is a hand away and burnt his forehead, his nose and his chin to paper. The photograph is as it is: here the light on his skin comes down by a stop,
most where there was most of it, and gets back the blood that a white pixel has lost."""

import io, json, struct, sys
import numpy as np
from PIL import Image

src, out = sys.argv[1:3]
b = open(src, "rb").read()
n = struct.unpack("<I", b[12:16])[0]
j = json.loads(b[20 : 20 + n])
body = bytearray(b[28 + n :])
if j["asset"].setdefault("extras", {}).get("face"):
    sys.exit("already done")
view = j["bufferViews"][j["images"][0]["bufferView"]]
at = view.get("byteOffset", 0)
assert at + view["byteLength"] >= len(body) - 3, "the picture is last"
im = Image.open(io.BytesIO(bytes(body[at : at + view["byteLength"]]))).convert("RGB")
s = np.asarray(im, np.float32) / 255
a = s**2.2
H, W = a.shape[:2]
y, x = np.mgrid[0:H, 0:W].astype(np.float32)


def soft(cx, cy, rx, ry):
    return np.clip(1.6 - 1.2 * np.hypot((x - cx) / rx, (y - cy) / ry), 0, 1)


L = a @ np.array([0.3, 0.55, 0.15], np.float32)
# the face and the hands on the desk, and in them what is lighter than hair and wool
where = np.maximum(soft(845, 412, 48, 58), 0.7 * soft(790, 562, 34, 20)) * np.clip((L - 0.035) / 0.05, 0, 1)
KNEE, MOST = 0.085, 0.25
low = np.where(L > KNEE, KNEE + (MOST - KNEE) * (1 - np.exp(-(L - KNEE) / (1.9 * (MOST - KNEE)))), L)
hue = a / np.maximum(L, 1e-3)[..., None]
skin = np.array([1.52, 0.86, 0.60], np.float32)
lost = np.clip((L - 0.12) / 0.3, 0, 1)[..., None]
hue = hue * (1 - 0.8 * lost) + skin * 0.8 * lost
# a forehead is a little yellow, a nose, a cheek and an ear are red, and where he shaves it is grey
red = (0.9 * soft(834, 408, 9, 9) + 0.7 * soft(856, 412, 15, 11) + 0.8 * soft(872, 392, 8, 11))[..., None]
shave = (0.8 * soft(848, 430, 18, 10))[..., None]
hue = hue * (1 + red * np.array([0.05, -0.1, -0.13], np.float32)) * (1 + shave * np.array([-0.1, -0.03, 0.06], np.float32))
rng = np.random.default_rng(8)
grain = np.zeros((H, W), np.float32)
for size, k in ((5, 0.05), (11, 0.06)):
    g = Image.fromarray(rng.normal(0, 1, (H // size + 2, W // size + 2)).astype(np.float32))
    grain += k * np.asarray(g.resize((W, H), Image.BICUBIC))
new = low[..., None] * hue * (1 + grain[..., None])
a = a * (1 - where[..., None]) + new * where[..., None]
buf = io.BytesIO()
Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)).save(buf, "WEBP", quality=88, method=6)
q = buf.getvalue()
del body[at:]
body += q
body += b"\0" * (-len(body) % 4)
view["byteLength"] = len(q)
j["buffers"][0]["byteLength"] = at + len(q)
j["asset"]["extras"]["face"] = 1
t = json.dumps(j, separators=(",", ":")).encode()
t += b" " * (-len(t) % 4)
open(out, "wb").write(
    struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(body))
    + struct.pack("<II", len(t), 0x4E4F534A)
    + t
    + struct.pack("<II", len(body), 0x004E4942)
    + bytes(body)
)
print(len(q), "bytes of picture")
