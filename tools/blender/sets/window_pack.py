"""Three plates of window.py into one picture and one mesh:   python window_pack.py PLATES_DIR OUT.glb
The room is a rectangle far away. What stands in front of it is cut out along its outline, so nothing has to be see-through, and the picture goes on a little past the cut."""

import json, struct, sys, io, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from skimage import measure
import mapbox_earcut as earcut

src, out = sys.argv[1:3]
O, EYE, W, H, MARGIN = (0, 0, 0), np.array((-3.83, -6.3, -13.7)), 0.55, 0.725, 1.24  # window.py has the same numbers
DEPTH = dict(room=2.55, him=0.80, blind=0.115)
load = lambda n: np.asarray(Image.open(os.path.join(src, n + ".png")).convert("RGBA")).astype(np.float32) / 255
P = {n: load(n) for n in DEPTH}
h, w = P["room"].shape[:2]


# a white corner on the third plate, where the blind never is: what the game paints by itself, the thickness of the wall, takes its colour from there
def bleed(im):
    """Colours go on past the outline: a cut never shows what was not there."""
    a = im[..., 3]
    ix = nd.distance_transform_edt(a < 0.98, return_distances=False, return_indices=True)
    return im[ix[0], ix[1], :3]


sheet = np.concatenate([P["room"][..., :3], bleed(P["him"]), bleed(P["blind"])], 1)
sheet[:16, 2 * w : 2 * w + 16] = 1
SW, SH = 1536, round(1536 / (3 * w) * h) // 4 * 4
pic = Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((SW, SH), Image.LANCZOS)
b = io.BytesIO()
pic.save(b, "WEBP", quality=84, method=6)
pos, uv, idx = [], [], []


def plate(k, name, outline):
    """Points of the picture, in shares of its width and height, go where the eye saw them at the depth of that plate."""
    z = DEPTH[name]
    f = (z - EYE[2]) / -EYE[2]
    q = np.array(outline)
    # +x of the room is the left of the picture
    x, y = (0.5 - q[:, 0]) * 2 * W * MARGIN, (0.5 - q[:, 1]) * 2 * H * MARGIN
    base = len(pos)
    for a, c, u in zip(x, y, q):
        pos.append((EYE[0] + (a - EYE[0]) * f, EYE[1] + (c - EYE[1]) * f, z))
        uv.append(((k + min(0.999, max(0.001, u[0]))) / 3, u[1]))
    return base


n = 8
b0 = plate(0, "room", [(i / n, j / n) for j in range(n + 1) for i in range(n + 1)])
for j in range(n):
    for i in range(n):
        a = b0 + j * (n + 1) + i
        idx += [a, a + 1, a + n + 2, a, a + n + 2, a + n + 1]
for k, name in ((1, "him"), (2, "blind")):
    a = np.pad(nd.gaussian_filter(P[name][..., 3], 0.6), 1)
    lab, m = nd.label(a > 0.5)
    for c in range(1, m + 1):
        if (lab == c).sum() < 60:
            continue
        one = np.where(lab == c, a, np.minimum(a, 0.49))
        loops = [q[:-1] for q in measure.find_contours(one, 0.5) if len(q) > 12]
        loops = [measure.approximate_polygon(np.vstack([q, q[:1]]), 0.45)[:-1] for q in loops]
        loops = [q for q in loops if len(q) > 2]
        area = lambda q: abs(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1))) / 2
        loops.sort(key=area, reverse=True)
        loops = [loops[0]] + [q for q in loops[1:] if area(q) > 14]
        pts = np.vstack(loops)[:, ::-1] - 0.5
        tri = earcut.triangulate_float64(pts.astype(np.float64), np.cumsum([len(q) for q in loops]).astype(np.uint32)).tolist()
        pts = np.clip(pts / (w, h), 0, 1)
        base = plate(k, name, pts)
        idx += [base + t for t in tri]
pos, uv, idx = np.array(pos, np.float32), np.array(uv, np.float32), np.array(idx, np.uint16)
nor = np.tile(np.array([[0, 0, -1]], np.float32), (len(pos), 1))
blobs, views, off = [], [], 0
for d in (pos.tobytes(), nor.tobytes(), uv.tobytes(), idx.tobytes(), b.getvalue()):
    views.append(dict(buffer=0, byteOffset=off, byteLength=len(d)))
    d += b"\0" * (-len(d) % 4)
    blobs.append(d)
    off += len(d)
acc = lambda v, t, kind, c, **k: dict(bufferView=v, componentType=t, type=kind, count=c, **k)
g = dict(
    asset=dict(version="2.0"),
    scene=0,
    scenes=[dict(nodes=[0])],
    nodes=[dict(name="glimpse", mesh=0)],
    meshes=[dict(name="glimpse", primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)])],
    extensionsUsed=["EXT_texture_webp"],
    extensionsRequired=["EXT_texture_webp"],
    materials=[dict(name="glimpse", doubleSided=True, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0))],
    textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=0)))],
    samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
    images=[dict(bufferView=4, mimeType="image/webp")],
    accessors=[
        acc(0, 5126, "VEC3", len(pos), min=pos.min(0).tolist(), max=pos.max(0).tolist()),
        acc(1, 5126, "VEC3", len(pos)),
        acc(2, 5126, "VEC2", len(pos)),
        acc(3, 5123, "SCALAR", len(idx)),
    ],
    bufferViews=views,
    buffers=[dict(byteLength=off)],
)
j = json.dumps(g, separators=(",", ":")).encode()
j += b" " * (-len(j) % 4)
body = b"".join(blobs)
open(out, "wb").write(
    struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(body))
    + struct.pack("<I4s", len(j), b"JSON")
    + j
    + struct.pack("<I4s", len(body), b"BIN\0")
    + body
)
print("WINDOW", len(idx) // 3, "triangles", len(b.getvalue()) // 1024, "KB picture", SW, SH, "file", os.path.getsize(out) // 1024, "KB")
