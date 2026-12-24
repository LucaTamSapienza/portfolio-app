"""Quick look at the naked body in the riding pose on the box scooter."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, scene
open_blend('01_body')
sk = fk.Skeleton(obj('rig'))
p = fk.ride_pose(sk)
p.apply()
print('elbow stretch', p.stretch)
scene.mannequin()
b = obj('body'); shade_smooth(b)
b.data.materials.clear(); b.data.materials.append(scene.material('t', (.5, .4, .35), .6))
scene.light('day')
scene.render((opt('cams') or 'side,back,q3,front').split(','), os.path.join(PICS, 'pose'), samples=16, engine=opt('engine') or 'BLENDER_EEVEE_NEXT', px=(480, 640))
