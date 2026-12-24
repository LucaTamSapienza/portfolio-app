import sys, os; sys.path.insert(0, os.path.dirname(__file__))
import time, bpy, kernel as K, wheels, materials, look
t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module="cycles")
x = 0
for lv, q in ((0, 1.0), (1, .3)):
    K.LEVEL[0], K.Q[0] = lv, q
    a = wheels.tyre(.283, .10, .214, 26); b = wheels.rim(.214, .10, "rim"); c = wheels.disc(.118, .034) ; d = K.xf(wheels.caliper(), K.rot("x", -60), (.034, -.02, -.09)) 
    print("TRIS", lv, "tyre", K.tris(a), "rim", K.tris(b), "disc", K.tris(c), "cal", K.tris(d))
    o = bpy.data.objects.new("w", K.to_mesh("w", a + b + c + d)); bpy.context.scene.collection.objects.link(o); o.location = (0, -.667 + lv * .75, .283)
materials.apply(); print("BUILD", round(time.time() - t, 1)); look.stage()
look.shoot(sys.argv[-1], ["wheel", "w2"], px=800, samples=32, extra={"w2": ((.55, .55, 1.6), (0, .3, .6), 50)})
print("DONE", round(time.time() - t, 1))
