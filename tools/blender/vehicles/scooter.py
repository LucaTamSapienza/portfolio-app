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
from mathutils import Matrix, Vector

RAKE = math.radians(26.5)
SWING = (0, 0.262, -0.215)
LODQ = {0: 0.36, 1: 0.13, 2: 0.035}

# which node each group of chunks belongs to
NODES = {
    "paint": "body",
    "black": "body",
    "seat": "body",
    "plate": "body",
    "lamp_turn_l": "body",
    "lamp_turn_r": "body",
    "lamp_tail": "body",
    "lamp_brake": "body",
    "st_paint": "steer_mesh",
    "st_black": "steer_mesh",
    "lamp_head": "steer_mesh",
    "lamp_high": "steer_mesh",
    "dash": "steer_mesh",
    "needle": "needle",
    "swing": "swing_mesh",
    "shock_l": "shock_l",
    "shock_r": "shock_r",
    "wheel_front": "wheel_front",
    "wheel_rear": "wheel_rear",
    "stand_side": "stand_side",
    "stand_center": "stand_center",
}
PARENT = {
    "body": "chassis",
    "chassis": "root",
    "steer": "root",
    "steer_mesh": "steer",
    "swing": "root",
    "swing_mesh": "swing",
    "wheel_front": "steer",
    "wheel_rear": "swing",
    "needle": "steer",
    "stand_side": "chassis",
    "stand_center": "swing",
    "shock_l": "chassis",
    "shock_r": "chassis",
    "socket_grip_l": "steer",
    "socket_grip_r": "steer",
    "socket_headlight": "steer",
    "socket_seat": "chassis",
    "socket_foot_l": "chassis",
    "socket_foot_r": "chassis",
    "socket_taillight": "chassis",
    "socket_plate": "chassis",
    "socket_exhaust": "swing",
}
# node -> (position, axis its own +Y looks along). Steering is rotation.y of `steer`; shocks shorten along their Y.
SHOCK = lambda s: ((s * 0.116, 0.640, -0.530), (0, 0.256, 0.118))
PIVOT = {
    "steer": ((0, 0.85, 0.752 - 0.85 * math.tan(RAKE)), (0, math.cos(RAKE), -math.sin(RAKE))),
    "swing": (SWING, None),
    "wheel_front": ((0, 0.283, 0.667), None),
    "wheel_rear": ((0, 0.300, -0.667), None),
    "stand_side": ((0.115, 0.205, -0.02), None),
    "stand_center": ((0, 0.185, -0.245), None),
    "shock_l": SHOCK(1),
    "shock_r": SHOCK(-1),
    "socket_grip_l": ((0.30, 1.06, 0.20), None),
    "socket_grip_r": ((-0.30, 1.06, 0.20), None),
    "socket_headlight": ((0, 1.09, 0.40), None),
    "socket_seat": ((0, 0.79, -0.25), None),
    "socket_foot_l": ((0.12, 0.30, 0.05), None),
    "socket_foot_r": ((-0.12, 0.30, 0.05), None),
    "socket_taillight": ((0, 0.775, -0.885), None),
    "socket_plate": ((0, 0.508, -0.941), None),
    "socket_exhaust": ((-0.19, 0.478, -0.86), None),
}
PIVOT["steer_mesh"], PIVOT["swing_mesh"] = PIVOT["steer"], PIVOT["swing"]


def world(n):
    """Blender matrix of a node. Blender Z is the game's Y, so an axis given for +Y goes to local Z."""
    p, y = PIVOT.get(n, ((0, 0, 0), None))
    M = Matrix.Translation((p[0], -p[2], p[1]))
    if y:
        z = Vector((y[0], -y[2], y[1])).normalized()
        x = Vector((1, 0, 0))
        x = (x - z * x.dot(z)).normalized()
        M = M @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    return M


def assemble(name, lod=0, only=None):
    K.LEVEL[0], K.Q[0] = lod, LODQ[lod]
    materials.variant(name)
    parts = importlib.import_module(name).build()
    if only:
        parts = {k: v for k, v in parts.items() if k in only}
    if lod == 2:  # nobody ever rides this one: the leg is down for good
        R, c = K.rot("x", math.degrees(-1.99)), PIVOT["stand_side"][0]
        parts["stand_side"] = K.xf(K.xf(parts["stand_side"], t=[-v for v in c]), R, c)
    by = {}
    for g, ch in parts.items():
        n = NODES[g]
        if lod == 1 and n not in ("steer_mesh", "wheel_front", "wheel_rear"):  # far away only bars and wheels move
            n = "body" if n != "needle" else "steer_mesh"
        by.setdefault("body" if lod == 2 else n, []).extend(ch)
    materials.orient(by)
    if lod:
        by = {n: materials.slim(ch, lod) for n, ch in by.items()}
        for c in by.get("steer_mesh", ()):
            c.mat = "paint_flat" if c.mat == "paint" else c.mat
        if lod == 2:
            by = materials.cull(by, need=0.12, low=2.2)
    if "needle" in by:
        PIVOT["needle"] = K.META["needle"]
    ob, col = {}, bpy.context.scene.collection

    def node(n):
        if n in ob:
            return ob[n]
        me = K.to_mesh(n, by[n]) if by.get(n) else None
        o = bpy.data.objects.new(n, me)
        col.objects.link(o)
        ob[n] = o
        if me:
            me.transform(world(n).inverted())
        else:
            o.empty_display_size = 0.03
        if n in PARENT:
            o.parent = node(PARENT[n])
            o.matrix_local = world(PARENT[n]).inverted() @ world(n)
        return o

    for n in PARENT:
        if n in by or n.startswith("socket_"):
            node(n)
    count = {n: K.tris(c) for n, c in by.items()}
    materials.variant(name)
    bpy.context.scene["vehicle"] = name
    print("TRIS", name, "lod", lod, sum(count.values()), count)
    return ob


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1 :]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    lod = int(opt("--lod", 0))
    ob = assemble(a[0], lod)
    materials.apply()
    print("BUILD", round(time.time() - t, 1), "s")
    if "--save" in a:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--save")), compress=True)
    if "--look" in a:
        look.stage(hdr=opt("--hdr", "urban.hdr"), sun=float(opt("--sun", 2.5)))
        look.shoot(
            opt("--look"),
            opt("--views", "side_l,back34_l").split(","),
            px=int(opt("--px", 700)),
            samples=int(opt("--samples", 24)),
            aspect=float(opt("--aspect", 1.0)),
        )
        print("LOOK", round(time.time() - t, 1), "s")
