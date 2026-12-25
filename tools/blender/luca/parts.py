"""What every file of Luca is put together with: pieces from other files, materials the exporter understands, fewer triangles."""
from common import *

TEX = os.path.join(TMP, 'tex')


def append(blend, names):
    with bpy.data.libraries.load(os.path.join(BLEND, blend + '.blend')) as (a, b):
        b.objects = [n for n in a.objects if n in names]
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
    return {o.name.split('.')[0]: o for o in b.objects}


def image(name, color):
    f = os.path.join(TEX, name + '.png')
    i = bpy.data.images.get(name + '.png') or bpy.data.images.load(f)
    i.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    return i


def material(name, base=None, alb=None, nrm=None, orm=None, rough=.6, metal=0., uv='atlas', alpha=False, both=False, ao=False):
    m = bpy.data.materials.new('new')
    old = bpy.data.materials.get(name)
    if old:
        old.name = name + '_old'
    m.name = name
    m.use_nodes = True
    m.use_backface_culling = not both
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = uv
    L = nt.links.new
    def tex(n, c):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = image(n, c); t.name = n
        L(u.outputs[0], t.inputs[0])
        return t
    if alb:
        t = tex(alb, True); L(t.outputs[0], p.inputs['Base Color'])
        if alpha:
            L(t.outputs[1], p.inputs['Alpha'])
    elif base:
        p.inputs['Base Color'].default_value = (*base, 1)
    p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = rough, metal
    if orm:
        t = tex(orm, False)
        s = nt.nodes.new('ShaderNodeSeparateColor'); L(t.outputs[0], s.inputs[0]); L(s.outputs[1], p.inputs['Roughness'])
        g = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        if not g.interface.items_tree:
            g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        gn = nt.nodes.new('ShaderNodeGroup'); gn.node_tree = g; L(s.outputs[0], gn.inputs[0])
    if nrm:
        t = tex(nrm, False); n = nt.nodes.new('ShaderNodeNormalMap'); n.uv_map = uv
        L(t.outputs[0], n.inputs['Color']); L(n.outputs[0], p.inputs['Normal'])
    m['kind'] = name
    return m


def dress(o, mats):
    """mats: name of the old material -> new material."""
    for i, s in enumerate(o.data.materials):
        k = s.name.split('.')[0].replace('_old', '')
        o.data.materials[i] = mats[k]


def clean(o, uvs, color=False):
    for l in [l.name for l in o.data.uv_layers if l.name not in uvs]:
        o.data.uv_layers.remove(o.data.uv_layers[l])
    o.data.uv_layers.active = o.data.uv_layers[uvs[0]]
    for a in [a.name for a in o.data.attributes if a.name in ('panel', 'hairtint')]:
        o.data.attributes.remove(o.data.attributes[a])
    if not color and 'ao' in o.data.color_attributes:
        o.data.color_attributes.remove(o.data.color_attributes['ao'])


def thin(o, target):
    """Collapse to about `target` triangles, keeping the seams of the texture layout."""
    tri = sum(p.loop_total - 2 for p in o.data.polygons)
    if tri <= target:
        return
    activate(o)
    m = o.modifiers.new('d', 'DECIMATE')
    m.ratio, m.delimit = target / tri, {'UV', 'MATERIAL'}
    while o.modifiers[0] != m:
        bpy.ops.object.modifier_move_up(modifier='d')
    bpy.ops.object.modifier_apply(modifier='d')
    print('THIN', o.name, tri, '->', sum(p.loop_total - 2 for p in o.data.polygons))


def on_rig(o, rig):
    o.parent = rig
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    m = o.modifiers.new('rig', 'ARMATURE')
    m.object = rig
