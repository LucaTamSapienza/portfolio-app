"""Shared helpers for the scripts that build Luca. Blender 4.4, front of every asset is -Y, Z is up."""
import bpy, os, sys, math, subprocess
import numpy as np
from mathutils import Vector, Matrix, Quaternion

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
WORK = os.path.join(ROOT, '.lavoro')
WHO = os.environ.get('LUCA_DESK', 'luca')      # another desk keeps its own files and leaves the good ones alone
BLEND = os.path.join(WORK, 'blend', WHO)
TMP = os.path.join(WORK, 'tmp', WHO)
PICS = os.path.join(WORK, 'foto', WHO)
OUT = os.path.join(WORK, 'assets/actors')
MH = os.path.join(WORK, 'scarichi/mh-assets')
UAL = os.path.join(WORK, 'scarichi/ual/AnimationLibrary_Godot_Standard.gltf')
for d in (BLEND, TMP, PICS, OUT):
    os.makedirs(d, exist_ok=True)

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def opt(name, default=None):
    """--name value, or a bare flag."""
    key = '--' + name
    if key not in ARGS:
        return default
    i = ARGS.index(key)
    if i + 1 >= len(ARGS) or ARGS[i + 1].startswith('--'):
        return True
    return ARGS[i + 1]


# Shared contract, game axes (Y up, +Z forward, +X = rider's left) turned into Blender axes (-Y forward, Z up).
def game(x, y, z):
    return Vector((x, -z, y))


SEAT = game(0, 0.79, -0.25)
GRIP = {'l': game(0.30, 1.06, 0.20), 'r': game(-0.30, 1.06, 0.20)}
HEEL = {'l': game(0.12, 0.30, 0.05), 'r': game(-0.12, 0.30, 0.05)}


def open_blend(name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, name + '.blend'))


def save_blend(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, name + '.blend'), compress=True)


def obj(name):
    return bpy.data.objects[name]


def coords(o, evaluated=False, world=True):
    if evaluated:
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
    else:
        me = o.data
    a = np.empty(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get('co', a)
    a = a.reshape(-1, 3)
    if evaluated:
        ev.to_mesh_clear()
    if world:
        m = np.array(o.matrix_world)
        a = a @ m[:3, :3].T + m[:3, 3]
    return a


def set_coords(o, a, key=None):
    dst = o.data.shape_keys.key_blocks[key].data if key else o.data.vertices
    dst.foreach_set('co', np.asarray(a, np.float32).ravel())
    o.data.update()


def new_mesh(name, verts, faces, collection=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    me.update()
    o = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(o)
    return o


def activate(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def shade_smooth(o, on=True):
    o.data.polygons.foreach_set('use_smooth', [on] * len(o.data.polygons))
    o.data.update()


def weights_array(o, names):
    """Vertex weights as a dense (verts, bones) array."""
    idx = {g.index: names.index(g.name) for g in o.vertex_groups if g.name in names}
    w = np.zeros((len(o.data.vertices), len(names)))
    for v in o.data.vertices:
        for g in v.groups:
            j = idx.get(g.group)
            if j is not None:
                w[v.index, j] = g.weight
    return w


def write_weights(o, names, w, limit=4):
    """Keep the strongest four influences, normalise, write as vertex groups."""
    for n in names:
        g = o.vertex_groups.get(n)
        if g:
            o.vertex_groups.remove(g)
    order = np.argsort(-w, axis=1)[:, :limit]
    keep = np.zeros_like(w)
    np.put_along_axis(keep, order, np.take_along_axis(w, order, 1), 1)
    keep[keep < 0.004] = 0
    keep /= np.maximum(keep.sum(1, keepdims=True), 1e-9)
    for j, n in enumerate(names):
        ids = np.nonzero(keep[:, j])[0]
        if len(ids) == 0:
            continue
        g = o.vertex_groups.new(name=n)
        for i in ids:
            g.add([int(i)], float(keep[i, j]), 'REPLACE')
    return keep


def bone_matrices(rig, names):
    """Skinning matrices (pose * inverse rest) in world space, (bones, 4, 4)."""
    out = []
    mw = np.array(rig.matrix_world)
    for n in names:
        pb = rig.pose.bones[n]
        out.append(mw @ np.array(pb.matrix) @ np.linalg.inv(np.array(pb.bone.matrix_local)) @ np.linalg.inv(mw))
    return np.array(out)


def skin(points, w, mats, inverse=False):
    m = np.einsum('vb,bij->vij', w, mats)
    if inverse:
        m = np.linalg.inv(m)
    return np.einsum('vij,vj->vi', m[:, :3, :3], points) + m[:, :3, 3]


def deform_bones(rig):
    return [b.name for b in rig.data.bones if b.use_deform]


def gpu():
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = True
    s.cycles.device = 'GPU'
