"""Let the clothes fall. The body moves from the fitting pose to the real one, the cloth follows and settles.
   --pose ride|walk  --end frames  --only jeans|polo"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, scene, straps, pack, patterns

which = opt('pose', 'ride')
END = int(opt('end', 110))
open_blend('02_patterns')
S = bpy.context.scene
S.frame_start, S.frame_end = 1, END
S.render.fps = 24
rig, body = obj('rig'), obj('body')
sk = fk.Skeleton(rig)
info = json.load(open(os.path.join(BLEND, 'patterns.json')))
start = fk.fitting_pose(sk)
final = fk.ride_pose(sk) if which == 'ride' else fk.stand_pose(sk)

ARRIVE = 46
start.apply(1)
start.apply(4)
if which == 'ride':
    # Sit in the air first, then come down onto the seat like anybody does.
    up = final.copy()
    up.offset = final.offset + Vector((0, 0, 0.16))
    up.absolute = dict(final.absolute)
    up.apply(34)
    final.apply(ARRIVE)
else:
    final.apply(ARRIVE - 8)
final.apply(END)
act = rig.animation_data.action
for fc in act.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = 'BEZIER'
        k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'


def collider(o, outer=0.004, friction=8.0, damp=0.6):
    m = o.modifiers.new('hit', 'COLLISION')
    c = o.collision
    c.thickness_outer, c.thickness_inner = outer, 0.02
    c.cloth_friction, c.damping = friction, damp
    c.use_culling = True


cs = body.modifiers.new('volume', 'CORRECTIVE_SMOOTH')
cs.factor, cs.iterations, cs.use_only_smooth = 0.5, 12, True
collider(body)
for s in 'lr':
    collider(obj('shoe_' + s), 0.003)
if which == 'ride':
    parts = scene.mannequin()
    for p in parts:
        if p.name.startswith(('moto_seat', 'moto_floor')):
            collider(p, 0.003, 12)
# The backpack goes on last: its back panel and the straps come down on the polo and press it.
if not opt('nopack') and opt('only') != 'jeans':
    names = deform_bones(rig)
    S.frame_set(END)
    w = weights_array(body, names)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    posed = skin(coords(body), w, bone_matrices(rig, names))
    dom, _ = patterns.dominant(body, names)
    tree = straps.torso_tree(posed, [tuple(p.vertices) for p in body.data.polygons], dom)
    PM = pack.matrix(which)
    paths = straps.both(tree, PM)
    np.save(os.path.join(BLEND, f'straps_{which}.npy'), paths, allow_pickle=True)
    ON, OFF = 50, 72
    for s in 'lr':
        P, N, _ = straps.cut(paths[s], .03, paths[s]['l'][-1] - .02, 70)
        wd = np.interp(np.arange(70), [0, 6, 40, 48, 69], [.05, .064, .062, .026, .026])
        v, f, _ = straps.ribbon(tree, P, N, wd, .012, .0095)
        o = new_mesh('straps_proxy_' + s, v, f)
        o.shape_key_add(name='on')
        k = o.shape_key_add(name='off')
        M = len(v) // 70
        set_coords(o, v + np.repeat(N, M, 0) * .075, 'off')
        k.value = 1
        for fr, val in ((ON, 1), (OFF, 0)):
            k.value = val
            k.keyframe_insert('value', frame=fr)
        collider(o, .002, 14)
    bpy.ops.mesh.primitive_grid_add(size=1, x_subdivisions=14, y_subdivisions=18)
    o = bpy.context.object
    o.name = 'backpack_proxy'
    g = coords(o)
    x, z = g[:, 0] * .26, (g[:, 1] - .5) * .40 - .015
    loc = np.c_[x, -.010 + 3.0 * (np.abs(x) ** 2.4) , z]
    m4 = np.array(PM)
    back = loc @ m4[:3, :3].T + m4[:3, 3]
    set_coords(o, back)
    o.shape_key_add(name='on')
    k = o.shape_key_add(name='off')
    set_coords(o, back + [0, .09, .03], 'off')
    for fr, val in ((ON, 1), (OFF, 0)):
        k.value = val
        k.keyframe_insert('value', frame=fr)
    sol = o.modifiers.new('t', 'SOLIDIFY')
    sol.thickness, sol.offset = .02, 1 if o.data.polygons[0].normal.y > 0 else -1
    collider(o, .002, 14)

only = opt('only')
CLOTH = {
    # light heavy cotton: holds its folds, does not stretch
    'jeans': dict(mass=0.45, tension=40, compression=40, shear=18, bend=3.2, damp=8, air=1.2),
    # fine merino knit: soft, a bit elastic, hugs the shoulders
    'polo': dict(mass=0.22, tension=14, compression=10, shear=3.5, bend=0.35, damp=6, air=1.0),
}
for name, k in CLOTH.items():
    if only and only != name:
        bpy.data.objects.remove(obj(name))
        continue
    o = obj(name)
    n = len(o.data.vertices)
    m = o.modifiers.new('cloth', 'CLOTH')
    st, co = m.settings, m.collision_settings
    st.quality = 10
    st.mass = k['mass']
    st.air_damping = k['air']
    st.tension_stiffness, st.compression_stiffness, st.shear_stiffness, st.bending_stiffness = k['tension'], k['compression'], k['shear'], k['bend']
    st.tension_damping = st.compression_damping = k['damp']
    st.shear_damping = k['damp']
    st.bending_damping = 0.6
    co.collision_quality = 4
    co.distance_min = 0.004
    co.use_self_collision = True
    co.self_distance_min = 0.0035
    co.self_friction = 5
    # Waistbands and cuffs are held by the body, not by magic: pin softly, let the rest go.
    pin = o.vertex_groups.new(name='pin')
    if name == 'jeans':
        for r, w in ((0, 1.0), (1, .9), (2, .7), (3, .35)):
            pin.add(info['jeans']['top'][r], w, 'REPLACE')
    else:
        pin.add(info['polo']['neck'], 0.9, 'REPLACE')
        for s in 'lr':
            pin.add(info['polo']['sleeves'][s][-2], 0.6, 'REPLACE')
    st.vertex_group_mass = 'pin'
    st.pin_stiffness = 1.0
    # Pinned vertices must travel with the body: skin the garment, the cloth starts from there.
    names = deform_bones(rig)
    w = weights_array(body, names)
    from mathutils.kdtree import KDTree
    bp = coords(body, evaluated=False)
    mats = bone_matrices(rig, names)
    S.frame_set(1)
    mats = bone_matrices(rig, names)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    posed = skin(coords(body), w, mats)
    kd = KDTree(len(posed))
    for i, p in enumerate(posed):
        kd.insert(p, i)
    kd.balance()
    gp = coords(o)
    gw = np.zeros((n, len(names)))
    for i, p in enumerate(gp):
        for c, j, d in kd.find_n(p, 6):
            gw[i] += w[j] / (d + 0.004)
    gw /= gw.sum(1, keepdims=True)
    write_weights(o, names, gw)
    # The garment was cut on the fitting pose: bring it back to rest so that the rig puts it right there.
    kept = weights_array(o, names)
    set_coords(o, skin(coords(o), kept, mats, inverse=True))
    a = o.modifiers.new('rig', 'ARMATURE')
    a.object = rig
    activate(o)
    bpy.ops.object.modifier_move_to_index(modifier='rig', index=0)
    o.modifiers['cloth'].point_cache.frame_start, o.modifiers['cloth'].point_cache.frame_end = 1, END
    if name == 'jeans':
        collider(o, 0.003, 6)

t = time.time()
for f in range(1, END + 1):
    S.frame_set(f)
    if f % 20 == 0:
        dg = bpy.context.evaluated_depsgraph_get()
        r = []
        for n in CLOTH:
            if n in bpy.data.objects:
                c = coords(obj(n), evaluated=True)
                r.append((n, np.round(c.min(0), 2).tolist(), np.round(c.max(0), 2).tolist()))
        print('FRAME', f, round(time.time() - t), 's', r, flush=True)
# Freeze the result as plain meshes in the final pose.
for name in CLOTH:
    if name not in bpy.data.objects:
        continue
    o = obj(name)
    c = coords(o, evaluated=True)
    np.save(os.path.join(BLEND, f'sim_{which}_{name}.npy'), c)
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    set_coords(o, c)
for x in ('straps_proxy_l', 'straps_proxy_r', 'backpack_proxy'):
    if x in bpy.data.objects:
        obj(x).hide_render = not opt('look')
save_blend('03_sim_' + which)
if opt('look'):
    body.data.materials.clear()
    for n, c in (('jeans', (.34, .44, .56)), ('polo', (.012, .016, .035)), ('body', (.55, .38, .3)), ('shoe_l', (.7, .7, .68)), ('shoe_r', (.7, .7, .68))):
        if n in bpy.data.objects:
            obj(n).data.materials.append(scene.material('t_' + n, c, .75))
    scene.light(opt('light', 'day'))
    scene.render(opt('cams', 'game,q3,side,q3l').split(','), os.path.join(PICS, 'sim_' + which), px=(560, 760), engine='BLENDER_EEVEE_NEXT')
