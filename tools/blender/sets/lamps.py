"""The three lamps of each room. In a bake each one burns alone and white; in a picture they have their colours."""

import math
import bpy
from kit import *

COLOUR = dict(
    garage=dict(bulb=(1, 0.56, 0.24), day=(0.62, 0.78, 1), screen=(0.50, 0.72, 1)),
    office=dict(bulb=(1, 0.93, 0.82), day=(1, 0.50, 0.20), screen=(0.62, 0.78, 1)),
)


def light(room, power, colour=False):
    S = bpy.context.scene
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[1].default_value = 0
    hue = COLOUR[room] if colour else dict(bulb=(1, 1, 1), day=(1, 1, 1), screen=(1, 1, 1))

    def lamp(kind, name, at, energy, tint, look=None, **k):
        l = bpy.data.lights.new(name, kind)
        l.energy = energy
        l.color = tint
        [setattr(l, a, v) for a, v in k.items()]
        o = bpy.data.objects.new(name, l)
        S.collection.objects.link(o)
        o.matrix_world = empty("tmp", at, look=look or V(at) + Vector((0, 0, 1))).matrix_world
        if look is not None:
            d = (C @ V(look)) - (C @ V(at))
            o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        o.location = C @ V(at)
        return o

    globals()[room](lamp, bg, power, hue, S)
    for m in bpy.data.materials:  # what shines is lit by its own lamp and no other
        if m.name.startswith("light_") and m.node_tree and "Principled BSDF" in m.node_tree.nodes:
            p = m.node_tree.nodes["Principled BSDF"]
            p.inputs["Emission Strength"].default_value = (
                0
                if not colour
                else {
                    "light_bulb": 60 * power.get("bulb", 0),
                    "light_screen": 2 * power.get("screen", 0),
                    "light_ceiling": 14 * power.get("bulb", 0),
                }.get(m.name, 4 * power.get("screen", 0))
            )


def garage(lamp, bg, power, hue, S):
    b = S["bulb"]
    if power.get("bulb"):
        lamp("POINT", "bulb", b, 26 * power["bulb"], hue["bulb"], shadow_soft_size=0.026)
        for n in ("bulb",):
            o = bpy.data.objects.get(n)
            o and o.type == "MESH" and setattr(o, "visible_shadow", False)
    if power.get("day"):  # the open door: a bright sky low over the roofs, the ground of the yard, no sun
        lamp("AREA", "sky", (0, 2.6, -2.6), 150 * power["day"], hue["day"], look=(0, 0.9, 1.4), shape="RECTANGLE", size=5.2, size_y=3.0)
        lamp(
            "AREA",
            "yard",
            (0, 0.02, -1.6),
            14 * power["day"],
            tuple(np.array(hue["day"]) * (1, 0.85, 0.66)),
            look=(0, 2, -1.2),
            shape="RECTANGLE",
            size=4,
            size_y=2.4,
        )
    if power.get("screen"):
        lamp(
            "AREA",
            "monitor",
            (-0.70 + 0.02, 1.14, 5.07),
            1.1 * power["screen"],
            hue["screen"],
            look=(-0.45, 1.05, 4.0),
            shape="RECTANGLE",
            size=0.47,
            size_y=0.26,
        )
        lamp("POINT", "leds", (0.02, 1.20, 5.09), 0.55 * power["screen"], hue["screen"], shadow_soft_size=0.05)
        lamp("POINT", "leds2", (-0.12, 1.19, 5.04), 0.35 * power["screen"], hue["screen"], shadow_soft_size=0.04)


def office(lamp, bg, power, hue, S):
    if power.get("bulb"):  # above the blades, that throw their own pattern
        L = list(S["ceiling_lamps"])
        [
            lamp(
                "AREA",
                "tubes",
                L[i : i + 3],
                30 * power["bulb"],
                hue["bulb"],
                look=(L[i], 0, L[i + 2] + 0.001),
                shape="RECTANGLE",
                size=0.52,
                size_y=0.50,
            )
            for i in range(0, len(L), 3)
        ]
        for x, z in ((2.2, 7.2), (3.6, 8.6)):
            lamp(
                "AREA",
                "meeting",
                (x, 2.79, z),
                26 * power["bulb"],
                hue["bulb"],
                look=(x, 0, z + 0.001),
                shape="RECTANGLE",
                size=0.55,
                size_y=0.55,
            )
    if power.get("day"):  # the sun is turned towards the hoop: outside it comes in more from the side, here nobody sees both
        d = V(SUN)
        s = lamp("SUN", "sun", (0, 3, -4), 6.0 * power["day"], hue["day"], look=V(0, 3, -4) + d)
        s.data.angle = math.radians(0.17)
        soft = tuple(np.array(hue["day"]) * (1, 1.25, 1.9)) if hue["day"][2] < 0.9 else (1, 1, 1)
        for x in (3.0, 0.0, -3.0):
            lamp("AREA", "sky", (x, 1.6, -0.32), 13 * power["day"], soft, look=(x, 1.4, 1), shape="RECTANGLE", size=2.4, size_y=2.2)
    if power.get("screen"):
        L = list(S["screens"])
        [
            lamp(
                "AREA",
                "screen",
                (L[i] + 0.02 * math.sin(L[i + 3]), L[i + 1] + 0.31, L[i + 2] + 0.02 * math.cos(L[i + 3])),
                1.5 * power["screen"],
                hue["screen"],
                look=(L[i] + math.sin(L[i + 3]), L[i + 1] + 0.27, L[i + 2] + math.cos(L[i + 3])),
                shape="RECTANGLE",
                size=0.58,
                size_y=0.33,
            )
            for i in range(0, len(L), 4)
        ]


SUN = (-0.33, -0.044, 1.0)  # the way its light travels, in the axes of the room
