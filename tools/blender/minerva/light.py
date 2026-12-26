# The light on her, one lamp for each channel: the blue hour, the floodlights under the water, the glow of the books when she answers.
#   blender -b --factory-startup -P light.py -- <work> <sky|flood|answer> [size] [samples] [bronze] [cpu]
import bpy, sys, os

sys.path.insert(0, os.path.dirname(__file__))
from stone import *
from lamps import lamps

W, what, *r = sys.argv[sys.argv.index("--") + 1 :]
size = int(r[0]) if r else 2048
n = int(r[1]) if len(r) > 1 else 96
S, high, low, img = ready(W, size, n, gpu="cpu" not in r)
br = metal(W)
onto = "bronze" in r
S.cycles.max_bounces = 3
S.cycles.diffuse_bounces = 3
S.cycles.sample_clamp_indirect = 6
lamps(S, what)
B = S.render.bake
B.use_pass_direct = B.use_pass_indirect = True
B.use_pass_color = False
bpy.ops.object.select_all(action="DESELECT")
if onto:
    img = sheet(size, br.data)
    low.hide_render = True
    B.use_selected_to_active = False
    br.select_set(True)
    bpy.context.view_layer.objects.active = br
else:
    high.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
bpy.ops.object.bake(type="DIFFUSE")
a = grab(img, f"{W}/light_{what}{'_bronze' if onto else ''}.npy")
print("light", what, a.shape, a.mean(), a.max())
