"""Assemble the scooter: nodes, pivots, sockets, LODs.

blender -b -P scooter.py -- <symphony|tweet> [--lod 0] [--look out.png --views a,b] [--px 700] [--export out.glb]
"""
import importlib
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import kernel as K
import materials
import look

STEER_FOOT, RAKE = (0, 0, .752), math.radians(26.5)
AXLE_F, AXLE_R, R_F, R_R = (0, .283, .667), (0, .300, -.667), .283, .300
SWING = (0, .262, -.215)
LODQ = {0: .42, 1: .16, 2: .05}

# which node each group of chunks belongs to
NODES = {"paint": "body", "black": "body", "seat": "body", "plate": "body", "lamp_turn_l": "body", "lamp_turn_r": "body", "lamp_tail": "body", "lamp_brake": "body",
         "st_paint": "steer", "st_black": "steer", "lamp_head": "steer", "lamp_high": "steer", "dash": "steer", "needle": "needle",
         "swing": "swing", "shock_l": "shock_l", "shock_r": "shock_r", "wheel_front": "wheel_front", "wheel_rear": "wheel_rear", "stand_side": "stand_side", "stand_center": "stand_center"}
PARENT = {"body": "chassis", "chassis": "root", "steer": "root", "swing": "root", "wheel_front": "steer", "wheel_rear": "swing", "needle": "steer", "stand_side": "chassis", "stand_center": "swing", "shock_l": "chassis", "shock_r": "chassis"}
PIVOT = {"shock_l": (.116, .640, -.530), "shock_r": (-.116, .640, -.530), "steer": (0, .85, .752 - .85 * math.tan(RAKE)), "swing": SWING, "wheel_front": AXLE_F, "wheel_rear": AXLE_R, "needle": (0, 1.1, .25), "stand_side": (.115, .205, -.02), "stand_center": (0, .185, -.245)}
B = lambda p: (p[0], -p[2], p[1])


def assemble(name, lod=0, only=None):
    K.LEVEL[0], K.Q[0] = lod, LODQ[lod]
    parts = importlib.import_module(name).build()
    if only:
        parts = {k: v for k, v in parts.items() if k in only}
    by = {}
    for g, ch in parts.items():
        by.setdefault(NODES[g], []).extend(ch)
    ob = {}
    col = bpy.context.scene.collection

    def node(n):
        if n in ob:
            return ob[n]
        me = K.to_mesh(n, by[n]) if by.get(n) else None
        o = bpy.data.objects.new(n, me); col.objects.link(o); ob[n] = o
        p = PIVOT.get(n, (0, 0, 0))
        if me:
            me.transform(__import__("mathutils").Matrix.Translation([-c for c in B(p)]))
        if n in PARENT:
            o.parent = node(PARENT[n]); q = PIVOT.get(PARENT[n], (0, 0, 0)); o.location = [a - b for a, b in zip(B(p), B(q))]
        return o
    for n in list(PARENT) + ["root"]:
        if n in by or n in ("chassis", "root"):
            node(n)
    count = {n: K.tris(c) for n, c in by.items()}
    print("TRIS", name, "lod", lod, sum(count.values()), count)
    return ob


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module="cycles")
    lod = int(opt("--lod", 0)); ob = assemble(a[0], lod); materials.apply(); print("BUILD", round(time.time() - t, 1), "s")
    if "--save" in a:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--save")), compress=True)
    if "--look" in a:
        look.stage(hdr=opt("--hdr", "urban.hdr"), sun=float(opt("--sun", 2.5)))
        look.shoot(opt("--look"), opt("--views", "side_l,back34_l").split(","), px=int(opt("--px", 700)), samples=int(opt("--samples", 24)), aspect=float(opt("--aspect", 1.0)))
        print("LOOK", round(time.time() - t, 1), "s")
