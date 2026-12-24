"""Sew the details on the hung backpack: piping, open zip, pocket zip, webbing, haul loop, lining."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import scene, pack, hardware as hw
from mathutils.bvhtree import BVHTree
open_blend('04_pack')
S = bpy.context.scene
S.gravity = (0, 0, -9.81)
o = obj('pack')
info = json.load(open(os.path.join(BLEND, 'pack.json')))
N, R, rings, P, cell = info['N'], info['R'], info['rings'], info['pocket'], info['cell']
v = coords(o)
o.data.vertices.foreach_get('co', np.empty(len(v) * 3))
nor = np.empty(len(v) * 3)
o.data.vertices.foreach_get('normal', nor)
nor = nor.reshape(-1, 3)
if sum(nor[rings[R // 2][N // 2]] * [0, 1, 0]) < 0:
    o.data.flip_normals()
    nor = -nor
A = hw.Parts()
g = np.array([0, -math.sin(math.radians(10)), -math.cos(math.radians(10))])     # down, as the pack hangs

# ---- piping on the seams
ref = coords(o)
start = np.array(json.load(open(os.path.join(BLEND, 'pack.json')))['rings'][R // 2])
cols = {}
for sg in (1, -1):
    cols[sg] = min(range(N), key=lambda j: abs(pack.ring(.5, N)[j][0] - sg * .138) + abs(pack.ring(.5, N)[j][1] - .160))
    path = np.array([v[rings[i][cols[sg]]] + nor[rings[i][cols[sg]]] * .0012 for i in range(4, R)])
    A.add(*hw.tube(hw.smooth_path(path, 70, 2), .0021, up=(sg, 0, 0), k=8), 'strap')
base = [rings[4][j] for j in range(N) if v[rings[4][j]][1] > .02]
k0 = next(i for i, j in enumerate(base) if v[j][1] > .02)
path = np.array([v[q] + nor[q] * .0012 for q in base])
A.add(*hw.tube(hw.smooth_path(path, 110, 2), .0021, k=8), 'strap')
border = [r[0] for r in P[::-1]] + P[0][1:] + [r[-1] for r in P[1:]]
path = np.array([v[q] + nor[rings[0][0]] * 0 + np.array([0, .0016, 0]) for q in border])
A.add(*hw.tube(hw.smooth_path(path, 130, 2), .0018, up=(0, 1, 0), k=8), 'strap')

# ---- the open mouth: binding, tape and coil all the way round, sliders parked at the two ends
rim = np.array([v[q] for q in rings[R]])
cen = rim.mean(0)
inw = cen - rim
inw[:, 2] = 0
inw /= np.linalg.norm(inw, axis=1, keepdims=True)
smooth = rim.copy()
for _ in range(3):
    smooth = (np.roll(smooth, 1, 0) + np.roll(smooth, -1, 0) + 2 * smooth) / 4
lip = smooth + [0, 0, .0005]
prof = [(-.0032, -.010), (.0026, -.010), (.0032, -.002), (.0020, .0024), (0, .0034), (-.0022, .0024), (-.0036, -.002)]
A.add(*hw.sweep(lip + inw * .0015, (0, 0, 1), prof, closed=True), 'strap')
side_cols = {sg: min(range(N), key=lambda j: abs(rim[j][1] - .070) + (0 if rim[j][0] * sg > .06 else 9)) for sg in (1, -1)}
j1, j2 = sorted(side_cols.values())
for a, b in ((j1 + 1, j2 - 1), (j2 + 1, j1 - 1 + N)):              # front edge and back edge of the zip
    idx = [q % N for q in range(a, b + 1)]
    p = lip[idx] + inw[idx] * .0050 + [0, 0, .0058]
    p = hw.smooth_path(p, len(idx) * 2, 2)
    up = np.array([0, 0, 1.])
    tp = hw.smooth_path(lip[idx] + inw[idx] * .0028 + [0, 0, .0030], len(idx) * 2, 2)
    A.add(*hw.webbing(tp, np.cross(np.gradient(tp, axis=0), up), .010, .0011), 'strap')
    A.add(*hw.tube(p, .0016, k=7), 'zip')
for sg, j in side_cols.items():
    n = -inw[j] * [1, 1, 0]
    along = (lip[(j + 2) % N] - lip[j - 2]) * (1 if sg > 0 else -1)
    out = -inw[j]
    hw.slider(A, lip[j] + out * .001 + [0, 0, .004], along, out + [0, 0, .3], .034, g + out * .12)

# ---- front pocket zip, on a gentle arc under the top edge
tree = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
def on_front(x, z, lift):
    h = tree.ray_cast(Vector((x, .5, z)), Vector((0, -1, 0)))
    return (np.array(h[0]) + np.array(h[1]) * lift, np.array(h[1])) if h[0] else (None, None)
ztop = v[P[-1][len(P[0]) // 2]][2]
xs = np.linspace(-.098, .098, 60)
line = [on_front(x, ztop - .016 - .020 * (abs(x) / .098) ** 2.6, .0009) for x in xs]
pp, nn = np.array([q[0] for q in line]), np.array([q[1] for q in line])
pp = hw.smooth_path(pp, 90, 6)
nn = resampled = hw.smooth_path(nn, 90, 10)
A.add(*hw.webbing(pp, nn, .016, .0011), 'strap')
A.add(*hw.tube(pp + nn * .0016, .0019, up=(0, 1, 0), k=7), 'zip')
hw.slider(A, pp[8] + nn[8] * .0012, pp[6] - pp[10], nn[8], .036, g)

# ---- webbing column on the upper panel, bartacked into loops, and the reflective line above the pocket
zs = np.linspace(ztop + .018, v[rings[R][N // 2]][2] - .024, 40)
line = [on_front(.0, z, .0010) for z in zs]
pp = hw.smooth_path([q[0] for q in line], 60, 3)
nn = hw.smooth_path([q[1] for q in line], 60, 12)
wave = np.abs(np.sin(np.linspace(0, 1, 60) * math.pi * 3)) ** .6 * .0035
A.add(*hw.webbing(pp + nn * wave[:, None], nn, .022, .0016), 'strap')
xs = np.linspace(-.108, .108, 60)
line = [on_front(x, ztop + .011, .0007) for x in xs]
line = [q for q in line if q[0] is not None]
A.add(*hw.webbing(hw.smooth_path([q[0] for q in line], 80, 3), hw.smooth_path([q[1] for q in line], 80, 10), .007, .0008), 'reflective')

# ---- compression straps on both sides, tail hanging from the buckle
for sg in (1, -1):
    for z, tail, far in ((-.120, .070, .66), (-.345, 0, .42)):
        pts, ns = [], []
        for a in np.linspace(-.30, .5 * math.pi * far, 44):
            d = Vector((sg * math.cos(a), math.sin(a), 0))
            org = Vector((0, .085, z - .010 * math.sin(max(a, 0))))
            h = tree.ray_cast(org + d * .4, -d)
            if h[0] and h[0].y > .004:
                pts.append(np.array(h[0]) + np.array(h[1]) * .0014)
                ns.append(np.array(d))
        p, n = hw.smooth_path(pts, 60, 5), hw.smooth_path(ns, 60, 8)
        if (np.cross(np.gradient(p, axis=0)[30], n[30]))[2] * sg < 0:
            pass
        A.add(*hw.webbing(p, n, .020, .0016), 'strap')
        if tail:
            i = 34
            hw.buckle(A, p[i] + n[i] * .0032, p[i + 2] - p[i - 2], n[i])
            t = np.linspace(0, 1, 16)[:, None]
            al = (p[i + 2] - p[i - 2]) / np.linalg.norm(p[i + 2] - p[i - 2])
            q = p[i] + n[i] * .0060 + al * .012 + (al * .020 + n[i] * .006) * np.sin(t * 1.8) + g * tail * t ** 1.5
            A.add(*hw.webbing(hw.smooth_path(q, 22, 2), n[i], .019, .0015), 'strap')

# ---- haul loop behind Luca's neck
t = np.linspace(0, 1, 30)[:, None]
back = v[rings[R][0]]
loop = np.c_[-.036 * np.cos(np.pi * t), .010 + .012 * np.sin(np.pi * t), back[2] - .020 + .062 * np.sin(np.pi * t) ** .7]
A.add(*hw.webbing(loop, np.c_[np.cos(np.pi * t) * -1, t * 0, np.sin(np.pi * t)], .022, .0045), 'strap')

parts = A.build('pack_parts')

# ---- inside: the lining, a few millimetres in, so that the mouth has a thickness
f = [p for p in o.data.polygons if p.index < R * N]
lv = np.array(v) - nor * .0045
faces = []
for i in range(1, R):
    for j in range(N):
        b = (j + 1) % N
        faces.append((rings[i][j], rings[i + 1][j], rings[i + 1][b], rings[i][b]))
used = sorted({q for x in faces for q in x})
m = {q: i for i, q in enumerate(used)}
bottom = len(used)
lin = new_mesh('pack_lining', np.vstack([lv[used], [[0, .08, -pack.H + .02]]]), [tuple(m[q] for q in x) for x in faces] + [(m[rings[1][(j + 1) % N]], bottom, m[rings[1][j]]) for j in range(N)])
shade_smooth(lin)
for name in ('backpack_fabric', 'lining'):
    if name not in bpy.data.materials:
        bpy.data.materials.new(name)
o.data.materials.clear()
o.data.materials.append(bpy.data.materials['backpack_fabric'])
lin.data.materials.append(bpy.data.materials['lining'])
print('PARTS', len(parts.data.polygons), 'LINING', len(lin.data.polygons), 'BODY', len(o.data.polygons), 'MOUTH', cen.round(3), np.ptp(rim, axis=0).round(3))
save_blend('05_pack')
if opt('look'):
    scene.material('backpack_fabric', (.022, .022, .024), .55)
    scene.material('lining', (.03, .03, .032), .8)
    scene.material('strap', (.02, .02, .022), .7)
    scene.material('zip', (.05, .05, .05), .35, .6)
    scene.material('plastic', (.03, .03, .03), .4)
    scene.material('reflective', (.42, .43, .44), .5)
    s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 1
    scene.light(opt('light', 'day'))
    bpy.data.objects['moto_ground'].location.z = -.6
    S.view_settings.exposure = 1.0
    scene.CAMS.update(a=((0, 1.35, .22), (0, .1, -.20), 60), b=((-.75, .95, .35), (0, .08, -.2), 60), c=((.95, .55, .15), (0, .08, -.2), 60), d=((.1, .65, .75), (0, .08, -.07), 60))
    scene.render(['a', 'b', 'c', 'd'], os.path.join(PICS, 'pack'), px=(560, 720), engine='BLENDER_EEVEE_NEXT')
