"""Dress Luca with the simulated cloth and take pictures. --pose ride|walk --cams a,b --light day|dawn|dusk"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, scene, pack, straps
import patterns, helmet, bmesh
which = opt('pose', 'ride')
open_blend('02_patterns')
rig, body = obj('rig'), obj('body')
sk = fk.Skeleton(rig)
(fk.ride_pose(sk) if which == 'ride' else fk.stand_pose(sk)).apply()
if which == 'ride':
    scene.mannequin()
for n, c, r in (('jeans', (.34, .44, .56), .85), ('polo', (.012, .016, .035), .85), ('body', (.55, .38, .3), .5), ('shoe_l', (.7, .7, .68), .5), ('shoe_r', (.7, .7, .68), .5)):
    o = obj(n)
    f = os.path.join(BLEND, f'sim_{which}_{n}.npy')
    if os.path.exists(f):
        o.shape_key_clear()
        set_coords(o, np.load(f))
        s = o.modifiers.new('s', 'SUBSURF')
        s.levels = s.render_levels = 1
    o.data.materials.clear()
    o.data.materials.append(scene.material('t_' + n, c, r))
# Clothes on: what they cover is not there.
names = deform_bones(rig)
dom, w = patterns.dominant(body, names)
rest = coords(body)
def shown(i):
    n = dom[i]
    if n == 'head' or n == 'neck_01' or n.startswith(('hand', 'thumb', 'index', 'middle', 'ring', 'pinky')):
        return True
    if n.startswith('lowerarm'):
        return (Vector(rest[i]) - rig.data.bones['hand_' + n[-1]].head_local).length < .06
    return n.startswith(('spine_03', 'clavicle')) and rest[i][2] > 1.50 and abs(rest[i][0]) < .10
if not opt('naked'):
    bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not shown(v.index)], context='VERTS')
    bm.to_mesh(body.data); bm.free()
if which == 'ride' or opt('helmet'):
    h, vis = helmet.build()
    vis.rotation_euler.x = math.radians(helmet.VISOR_UP)
    pb = rig.pose.bones['head']
    M = pb.matrix @ pb.bone.matrix_local.inverted()
    for o in (h, vis):
        bpy.context.view_layer.update()
        o.matrix_world = M @ o.matrix_world
    scene.material('helmet_shell', (.018, .018, .019), .42); scene.material('helmet_rubber', (.02, .02, .02), .6); scene.material('liner', (.03, .03, .032), .95)
    m = scene.material('visor', (.9, .92, .92), .03)
    m.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1
    m.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.1
P = os.path.join(BLEND, '05_pack.blend')
if os.path.exists(P) and not opt('nopack'):
    with bpy.data.libraries.load(P) as (a, b):
        b.objects = [n for n in a.objects if n.startswith('pack')]
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = pack.matrix(which)
    for n, c, r, m in (('backpack_fabric', (.022, .022, .024), .55, 0), ('lining', (.03, .03, .032), .8, 0), ('strap', (.02, .02, .022), .7, 0),
                       ('zip', (.05, .05, .05), .35, .6), ('plastic', (.03, .03, .03), .4, 0), ('reflective', (.42, .43, .44), .5, 0)):
        scene.material(n, c, r, m)
    s = bpy.data.objects['pack'].modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = 1
f = os.path.join(BLEND, f'straps_{which}.npy')
if os.path.exists(f) and not opt('nopack'):
    paths = np.load(f, allow_pickle=True).item()
    for s in 'lr':
        A, N, _ = straps.cut(paths[s], 0, paths[s]['l'][-1], 80)
        v, fc, _ = straps.ribbon(None, A, N, np.interp(np.arange(80), [0, 6, 46, 55, 79], [.05, .064, .062, .024, .024]), .010, 0)
        o = new_mesh('strap_' + s, v, fc)
        shade_smooth(o)
        o.data.materials.append(scene.material('strap', (.02, .02, .022), .7))
scene.light(opt('light', 'day'))
w, h = (int(x) for x in opt('px', '560x760').split('x'))
scene.render(opt('cams', 'game,q3,side,q3l').split(','), os.path.join(PICS, opt('out', 'look_' + which)), px=(w, h), samples=int(opt('samples', 24)), engine=opt('engine', 'BLENDER_EEVEE_NEXT'))
