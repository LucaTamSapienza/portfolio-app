"""A jump shot nobody jumps for, with a ball of fourteen centimetres: it rests on the fingers of the right hand, beside the
head, where whoever stands behind him sees it. The left hand keeps it company and lets it go first.

Two clips and no meshes, for src/play/office.ts: --out <raw.glb>   --look <folder> takes pictures instead."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, act
from act import Ctl, play, record, FPS
open_blend('09_luca')
S = bpy.context.scene
S.render.fps = FPS
rig = obj('rig')
sk = fk.Skeleton(rig)
R = .070
# Where the ball is in the right hand, along the fingers and out of the palm. src/actors/luca/body.ts (`palms`) has the same two numbers.
ALONG, OUT = .118, .024 + R
W = 2 * math.pi
stand = Ctl.of(fk.stand_pose(sk))
n1 = lambda v: np.array(v, float) / np.linalg.norm(v)


def hold(c, ball, fingers, palm, elbow=(-.10, -1, -.55), guide=1., left=None):
    """Right hand under the ball: the wrist goes where the ball wants it. `guide`: 1 the left hand is on its side, 0 it has gone."""
    p, f = np.array(ball, float), n1(fingers)
    n = np.array(palm, float); n = n1(n - f * n.dot(f))
    c.hand('r', pos=p - f * ALONG - n * OUT, fingers=f, palm=n, elbow=elbow)
    c.fingers('r', .16, .10)
    lf = n1([-.10, -.30, 1]); ln = n1([-1, 0, -.10])
    at = p + np.array([R + .026, .005, 0]) - lf * .10
    if left is not None:
        at = at * guide + np.array(left, float) * (1 - guide)
    c.hand('l', pos=at, fingers=lf, palm=ln, elbow=[.75, -.55, -.8]).fingers('l', .06, .0)
    return c


base = stand.copy()
base.foot('l', by=[.03, .09, 0], yaw=12).foot('r', by=[-.01, -.08, 0], yaw=0)
base.move(y=-.01, z=-.040).bend('pelvis', pitch=5, yaw=8).spine(pitch=3, yaw=-2).bend('neck_01', pitch=-3).bend('head', pitch=-9, yaw=-4)
base.bend('clavicle_r', roll=8)
UP, FW = np.array([0, 0, 1.]), np.array([0, -1., 0])
SET = ([-.205, -.225, 1.735], UP * .75 - FW * .62, UP * .72 + FW * .70)     # the wrist is cocked back, the ball lies on it like on a tray
aim = hold(base.copy(), *SET)
low = base.copy().move(z=-.090, y=.012).bend('pelvis', pitch=6).spine(pitch=5).bend('head', pitch=-9)
for s in 'lr':
    low.v['knee_' + s] = stand.v['knee_' + s]
hold(low, [-.200, -.275, 1.520], UP * .70 - FW * .66, UP * .78 + FW * .62)
tall = stand.copy()
tall.foot('l', by=[.03, .09, .045], yaw=12, pitch=26, toe=26).foot('r', by=[-.01, -.08, .045], yaw=0, pitch=26, toe=26)
tall.move(y=-.055, z=.046).bend('pelvis', yaw=6).spine(pitch=-4).bend('head', pitch=-14, yaw=-3).bend('clavicle_r', roll=20).bend('clavicle_l', roll=-8)
LEFT, AWAY = [.150, -.355, 1.60], [.285, -.300, 1.375]       # the other hand while it still keeps the ball company, and once it has let go
IN = np.array([1., 0, 0])


def spread(c, s, k):
    """Fingers apart, as they are when a ball has just rolled off them."""
    f, a, n = fk.hand_axes(sk, s)
    for name, deg in (('index', 7), ('middle', 1), ('ring', -6), ('pinky', -13)):
        m = Matrix.Rotation(math.radians(deg * k * (1 if s == 'l' else -1)), 3, n)
        c.r[f'{name}_01_{s}'] = act.q(Quaternion(c.r[f'{name}_01_{s}']).to_matrix() @ m)
    return c


free = hold(tall.copy(), [-.185, -.440, 2.010], UP * .93 + FW * .30, FW * .95 - UP * .25, elbow=(-.25, -.6, -1), guide=.55, left=LEFT)
# The follow-through everybody has seen: the arm goes on, the wrist breaks forward over the rim by a third of a right angle more than a half, and stops. At twice that
# the fingers hung along the sleeve, and from behind, where the camera is, it was a stump. The forearm turns in as it does in life, so the hand falls away
# across the picture and not behind its own wrist: the back of it, four fingers open, the thumb.
end = tall.copy()
end.hand('r', pos=[-.235, -.400, 1.965], fingers=n1(FW * .44 + UP * .50 + IN * .74), palm=n1(FW * .88 - UP * .46 - IN * .06), elbow=(-.60, -.1, -1)).fingers('r', -.06, -.22)
spread(end, 'r', 1.7)
end.hand('l', pos=AWAY, fingers=n1([.10, -.62, .78]), palm=n1([-.72, -.45, -.30]), elbow=[.8, .25, -1]).fingers('l', .16, .1)
spread(end, 'l', .7)
stay = end.copy().move(z=-.030, y=.015)
for s in 'lr':
    stay.foot(s, by=[0, 0, -.045], yaw=12 if s == 'l' else 0)
rest = stand.copy().bend('head', pitch=-8)
rest.foot('l', by=[.03, .09, 0], yaw=12).foot('r', by=[-.01, -.08, 0], yaw=0)
KEYS = [(0, aim, 'io'), (9, low, 'io'), (17, free, 'in'), (21, end, 'out'), (32, stay, 'io'), (52, stay, 'io'), (70, rest, 'io')]
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)


def breathe(i):
    b = math.sin(W * i / 90)
    c = base.copy().move(z=.005 * b).spine(pitch=-.7 * b)
    return hold(c, np.array(SET[0]) + [0, .003 * b, .008 * b], *SET[1:]).pose()


LOOK = opt('look')
if LOOK:
    import scene
    S.render.engine = 'BLENDER_WORKBENCH'
    S.display.shading.light, S.display.shading.color_type, S.display.shading.show_cavity = 'STUDIO', 'MATERIAL', True
    S.render.resolution_x, S.render.resolution_y = 420, 560
    S.world = bpy.data.worlds.new('w')
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.35
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=32, ring_count=20); ball = bpy.context.object
    m = bpy.data.materials.new('b'); m.diffuse_color = (.8, .25, .05, 1); ball.data.materials.append(m)
    for o in bpy.data.objects:
        if o.name in ('ride', 'helmet', 'visor', 'hair_nape') or o.name.endswith('_lod1'):
            o.hide_render = True
    for frame in ((0, 9, 14, 17, 21, 40) if opt('all') else (17, 26)):
        p = play(KEYS, frame).pose(); p.apply()
        g, pos = p.solve(); f, a, n = fk.hand_axes(sk, 'r')
        ball.location = pos['hand_r'] + g['hand_r'] @ (f * ALONG + n * OUT); ball.hide_render = frame > 17
        print('FRAME', frame, 'elbow', [round(v, 2) for v in pos['lowerarm_r']], 'wrist', [round(v, 2) for v in pos['hand_r']], 'eyes', round((pos['head'] + g['head'] @ Vector((0, 0, .08))).z, 2), 'ball', [round(v, 3) for v in ball.location])
        for az in (0, 100):
            t = math.radians(az + 8); d = Vector((math.sin(t) * -1, math.cos(t), .10))
            cam.location = Vector((-.05, -.05, 1.45)) + d * 6; cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
            S.render.filepath = os.path.join(LOOK, f'shot_{frame:02d}_{az}.png'); bpy.ops.render.render(write_still=True)
else:
    record(rig, 'hoop_aim', 90, breathe, 3)
    record(rig, 'hoop_throw', 70, lambda i: play(KEYS, i).pose())
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    for o in list(bpy.data.objects):
        if o != rig:
            bpy.data.objects.remove(o)
    rig.name = 'luca'
    bpy.ops.export_scene.gltf(filepath=opt('out'), export_format='GLB', export_yup=True, export_animations=True, export_animation_mode='ACTIONS', export_anim_slide_to_zero=True, export_optimize_animation_size=True,
                              export_def_bones=False, export_rest_position_armature=True, export_lights=False, export_cameras=False, export_force_sampling=True, export_frame_step=1, export_extras=False)
    print('WROTE', opt('out'), os.path.getsize(opt('out')) // 1024, 'KB')
