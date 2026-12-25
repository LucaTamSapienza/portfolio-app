"""The clothes of the last picture, in a file of their own that hangs on Luca's skeleton: what he wears on the wall, how the
shirt changes when he turns to stroke the cat (shape `pet`), and the two clips.  --lod 0|1  Writes raw/sit.glb or raw/sit_lod1.glb"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from mathutils.bvhtree import BVHTree
import fk, seat
from parts import append, material, dress, clean, thin, on_rig

LOD = int(opt('lod', 0))
PRESS = .055                 # how high above the stone the jeans feel it
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
M = {n: material(n + '_sit', nrm='sit_normal', orm='sit_orm') for n in ('denim', 'knit')}
M['button'] = material('button', (.035, .037, .050), rough=.35, uv='metric')
D = append('06_sit', ['rig', 'jeans', 'polo', 'collar', 'buttons', 'polo_high'])
E = append('06_pet', ['rig', 'polo_high', 'collar'])
rig = D['rig']
bpy.context.view_layer.update()
names = deform_bones(rig)
here, there = bone_matrices(rig, names), bone_matrices(E['rig'], names)


def flat(o):
    """Coordinates and normals in the world, without modifiers."""
    o.modifiers.clear()
    o.parent = None
    o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.data.update()
    n = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('normal', n)
    return coords(o), n.reshape(-1, 3)


def fan(o):
    """Triangles, and where their corners are on the paper pattern."""
    uv = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers['atlas'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    t = [(p.vertices[0], p.vertices[j], p.vertices[j + 1], p.loop_indices[0], p.loop_indices[j], p.loop_indices[j + 1]) for p in o.data.polygons for j in range(1, p.loop_total - 1)]
    t = np.array(t)
    return t[:, :3], uv[t[:, 3:]]


def follow(low, high, moves):
    """Values given on the vertices of `high`, read at the vertices of its thinner copy: they share the paper pattern."""
    tri, uv = fan(high)
    flat3 = np.concatenate([uv, np.zeros((len(uv), 3, 1))], 2)
    tree = BVHTree.FromPolygons([tuple(p) for p in flat3.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(uv))])
    lt = np.empty(len(low.data.loops), int); low.data.loops.foreach_get('vertex_index', lt)
    lu = np.empty(len(lt) * 2, np.float32); low.data.uv_layers['atlas'].data.foreach_get('uv', lu); lu = lu.reshape(-1, 2)
    out, seen = [np.zeros((len(low.data.vertices), m.shape[1])) for m in moves], np.zeros(len(low.data.vertices))
    for v, q in zip(lt, lu):
        co, _, i, _ = tree.find_nearest(Vector((q[0], q[1], 0)))
        a, b, c = uv[i]
        k = np.linalg.lstsq(np.array([[a[0], b[0], c[0]], [a[1], b[1], c[1]], [1, 1, 1]]), np.array([co.x, co.y, 1]), rcond=None)[0]
        for o_, m in zip(out, moves):
            o_[v] += k @ m[tri[i]]
        seen[v] += 1
    return [o_ / np.maximum(seen, 1)[:, None] for o_ in out]


def beside(low, high, move):
    """The same through the shortest way in space: for the collar, whose pattern is folded on itself."""
    tri, _ = fan(high)
    h = coords(high)
    tree = BVHTree.FromPolygons([tuple(p) for p in h], [tuple(int(i) for i in t) for t in tri])
    out = np.zeros((len(low), 3))
    for v, p in enumerate(low):
        co, _, i, _ = tree.find_nearest(Vector(p))
        a, b, c = h[tri[i]]
        k = np.linalg.lstsq(np.array([a, b, c]).T, np.array(co), rcond=None)[0]
        out[v] = (k / max(k.sum(), 1e-9)) @ move[tri[i]]
    return out


def undo(x, n, w, mats):
    """Back to the skeleton at rest. three.js skins normals with the plain matrix: undo exactly that."""
    m = np.linalg.inv(np.einsum('vb,bij->vij', w, mats))
    n = np.einsum('vij,vj->vi', m[:, :3, :3], n)
    return np.einsum('vij,vj->vi', m[:, :3, :3], x) + m[:, :3, 3], n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


full = D['collar'].copy(); full.data = D['collar'].data.copy(); bpy.context.scene.collection.objects.link(full)
HIGH = {'polo': (D['polo_high'], E['polo_high']), 'collar': (full, E['collar'])}
if LOD:
    thin(D['collar'], 1100); thin(D['jeans'], 3000); thin(D['polo'], 5200); thin(D['buttons'], 40)
else:
    thin(D['jeans'], 6000); thin(D['polo'], 8400); thin(D['collar'], 1500)
turned = {}
for n in ('polo', 'collar'):
    o, (h, p) = D[n], HIGH[n]
    x, _ = flat(o)
    Hx, Px = flat(h)[0], flat(p)[0]
    if n == 'collar':
        turned[n] = x + beside(x, h, Px - Hx)
        continue
    base, d = follow(o, h, [Hx, Px - Hx])
    off = np.linalg.norm(base - x, axis=1)
    print('FOLLOW', n, 'off the full cloth, mm, half 99% all', *[round(float(np.percentile(off, q)) * 1000, 1) for q in (50, 99, 100)], 'lost', int((off > .008).sum()))
    # a corner that fell on the piece of pattern next door takes what the cloth around it does
    good, bad = np.where(off <= .008)[0], np.where(off > .008)[0]
    for v in bad:
        r = np.linalg.norm(x[good] - x[v], axis=1); i = np.argsort(r)[:4]; k = 1 / (r[i] + 1e-4); d[v] = (d[good[i]] * k[:, None]).sum(0) / k.sum()
    turned[n] = x + d
new = []
for n in ('jeans', 'polo', 'collar', 'buttons'):
    o = D[n]
    x, nr = flat(o)
    if n == 'jeans':
        # the weight of a body does more than cloth on a hard body can show: what is close to the stone goes flat on it
        on = (x[:, 2] < seat.WALL + PRESS) & (x[:, 1] > seat.STONE[0] - .005)
        t = np.clip((x[on, 2] - seat.WALL) / PRESS, 0, 1)
        x[on, 2] = seat.WALL - .004 + (PRESS + .004) * t ** 1.8
    w = weights_array(o, names); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    x0, n0 = undo(x, nr, w, here)
    x1 = undo(turned[n], nr, w, there)[0] if n in turned else x0
    dress(o, M)
    if 'atlas' not in o.data.uv_layers:
        o.data.uv_layers.new(name='atlas')
    clean(o, ['atlas', 'metric'])
    a = o.data.attributes.new('turn', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', (x1 - x0).astype(np.float32).ravel())
    a = o.data.attributes.new('at', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', n0.astype(np.float32).ravel())
    # what lies on the stone gets no light from below, and the crease between the two is dark
    k = np.clip((x[:, 2] - seat.WALL - .006) / .055, 0, 1); k = .22 + .78 * k * k * (3 - 2 * k)
    k[(x[:, 1] < seat.STONE[0] - .01) | (n != 'jeans')] = 1
    a = o.data.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[k, k, k, np.ones(len(k))].astype(np.float32).ravel())
    set_coords(o, x0)
    shade_smooth(o)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = D['jeans']
for n in ('jeans', 'polo', 'collar', 'buttons'):
    D[n].data.uv_layers.active = D[n].data.uv_layers['atlas']
    D[n].select_set(True)
bpy.ops.object.join()
o = bpy.context.object
o.name = o.data.name = 'sit'
def take(k):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.attributes[k].data.foreach_get('vector', a); return a.reshape(-1, 3).copy()
turn, at = take('turn'), take('at')
for k in ('turn', 'at'):
    o.data.attributes.remove(o.data.attributes[k])
o.data.normals_split_custom_set_from_vertices([tuple(q) for q in at])
for q in list(bpy.data.objects):
    if q not in (o, rig):
        bpy.data.objects.remove(q)
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
rig.animation_data_clear()
on_rig(o, rig)
o.shape_key_add(name='Basis'); o.shape_key_add(name='pet'); set_coords(o, coords(o) + turn, 'pet'); o.data.shape_keys.key_blocks['pet'].value = 0
import act
sk = fk.Skeleton(rig)
c0 = seat.rest(sk)
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
act.record(rig, 'sit_wall', 240, lambda i: seat.sitting(c0, i / 240).pose(), 3)
act.record(rig, 'pet', 120, lambda i: seat.petting(c0, i / 120).pose(), 2)
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
rig.name = 'luca'
os.makedirs(os.path.join(TMP, 'raw'), exist_ok=True)
f = os.path.join(TMP, 'raw', 'sit_lod1.glb' if LOD else 'sit.glb')
print('TRIANGLES', sum(p.loop_total - 2 for p in o.data.polygons), 'VERTS', len(o.data.vertices), [m.name for m in o.data.materials])
bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', export_yup=True, export_apply=False, export_animations=True, export_animation_mode='ACTIONS', export_anim_slide_to_zero=True, export_optimize_animation_size=True,
                          export_def_bones=False, export_rest_position_armature=True, export_all_influences=False, export_influence_nb=4, export_tangents=False, export_morph=True, export_morph_normal=True, export_morph_animation=False, export_vertex_color='ACTIVE', export_active_vertex_color_when_no_material=True,
                          export_image_format='AUTO', export_lights=False, export_cameras=False, export_force_sampling=True, export_frame_step=1, export_extras=False)
print('WROTE', os.path.getsize(f) // 1024, 'KB')
