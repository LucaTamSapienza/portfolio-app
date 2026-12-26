"""What both rooms are built with: solids, cloth of matter, and models brought in from outside.

Everything is written in the game's own axes (metres, Y up, +Z into the room); `C` turns it into Blender's."""

import json, math, os, re, sys
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector, noise
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[3]
STORE = ROOT / ".lavoro/scarichi"
PH = STORE / "interni-ph"
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
CI = C.inverted()
TAU = math.tau


def V(*a):
    return Vector(a if len(a) > 1 else a[0])


def pose(at=(0, 0, 0), rot=(0, 0, 0), scale=1):
    """Blender matrix of a game pose: yaw first, then pitch, then roll."""
    s = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    r = Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X") @ Matrix.Rotation(rot[2], 4, "Z")
    return C @ Matrix.Translation(V(at)) @ r @ Matrix.Diagonal((*s, 1)) @ CI


bpy.context.preferences.filepaths.save_version = 0  # no spare copies of heavy files


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        [c.remove(x) for x in list(c)]


def rng(seed):
    return np.random.default_rng(seed)


# ---------------------------------------------------------------- matter
WEAR = None


def wear():
    """Age for anything: dirt where air does not reach, dust where it settles, an unevenness that no factory leaves."""
    global WEAR
    if WEAR and WEAR.name in bpy.data.node_groups:
        return WEAR
    g = WEAR = bpy.data.node_groups.new("wear", "ShaderNodeTree")
    I = g.interface
    for n, t, d in (
        ("Base", "NodeSocketColor", (1, 1, 1, 1)),
        ("Rough", "NodeSocketFloat", 0.5),
        ("Dirt", "NodeSocketFloat", 0.4),
        ("Dust", "NodeSocketFloat", 0.2),
        ("Uneven", "NodeSocketFloat", 0.12),
        ("DirtColour", "NodeSocketColor", (0.055, 0.043, 0.032, 1)),
        ("Reach", "NodeSocketFloat", 0.06),
    ):
        s = I.new_socket(n, in_out="INPUT", socket_type=t)
        s.default_value = d
    I.new_socket("Base", in_out="OUTPUT", socket_type="NodeSocketColor")
    I.new_socket("Rough", in_out="OUTPUT", socket_type="NodeSocketFloat")
    N, L = g.nodes, g.links
    i, o = N.new("NodeGroupInput"), N.new("NodeGroupOutput")

    def n(t, **k):
        q = N.new(t)
        for a, v in k.items():
            setattr(q, a, v)
        return q

    def math_(op, a, b=None, clamp=True):
        q = n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in ((0, a), (1, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                q.inputs[s].default_value = v
            else:
                L.new(v, q.inputs[s])
        return q.outputs[0]

    geo = n("ShaderNodeNewGeometry")
    info = n("ShaderNodeObjectInfo")
    off = n("ShaderNodeVectorMath", operation="ADD")
    L.new(geo.outputs["Position"], off.inputs[0])
    L.new(info.outputs["Random"], off.inputs[1])

    def cloud(scale, detail=6, rough=0.6):
        q = n("ShaderNodeTexNoise")
        q.inputs["Scale"].default_value = scale
        q.inputs["Detail"].default_value = detail
        q.inputs["Roughness"].default_value = rough
        L.new(off.outputs[0], q.inputs["Vector"])
        return q.outputs[0]

    broad, fine = cloud(3.1), cloud(23, 8, 0.7)
    ao = n("ShaderNodeAmbientOcclusion", samples=8)
    L.new(i.outputs["Reach"], ao.inputs["Distance"])
    shut = math_("SUBTRACT", 1, ao.outputs["AO"])
    dirt = math_(
        "MULTIPLY", math_("MULTIPLY", math_("POWER", shut, 0.8), math_("ADD", math_("MULTIPLY", fine, 1.5), -0.1)), i.outputs["Dirt"]
    )
    sep = n("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    dust = math_(
        "MULTIPLY",
        math_("MULTIPLY", math_("POWER", math_("MAXIMUM", sep.outputs["Z"], 0), 3), math_("ADD", math_("MULTIPLY", broad, 1.8), -0.35)),
        i.outputs["Dust"],
    )
    un = n("ShaderNodeMix", data_type="RGBA", blend_type="OVERLAY")
    L.new(i.outputs["Uneven"], un.inputs["Factor"])
    L.new(i.outputs["Base"], un.inputs["A"])
    L.new(broad, un.inputs["B"])
    d1 = n("ShaderNodeMix", data_type="RGBA")
    L.new(dirt, d1.inputs["Factor"])
    L.new(un.outputs["Result"], d1.inputs["A"])
    L.new(i.outputs["DirtColour"], d1.inputs["B"])
    d2 = n("ShaderNodeMix", data_type="RGBA")
    L.new(dust, d2.inputs["Factor"])
    L.new(d1.outputs["Result"], d2.inputs["A"])
    d2.inputs["B"].default_value = (0.33, 0.29, 0.235, 1)
    L.new(d2.outputs["Result"], o.inputs["Base"])
    r = math_("ADD", i.outputs["Rough"], math_("MULTIPLY", math_("ADD", fine, -0.5, False), 0.22, False), True)
    r = math_("MAXIMUM", r, math_("MULTIPLY", math_("ADD", dirt, dust), 0.85))
    L.new(r, o.inputs["Rough"])
    return g


class Mat:
    """Small helper around one node tree."""

    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.N, s.L = s.m.node_tree.nodes, s.m.node_tree.links
        s.p = s.N["Principled BSDF"]

    def n(s, t, **k):
        q = s.N.new(t)
        for a, v in k.items():
            setattr(q, a, v)
        return q

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.L.new(v, sock)
        elif isinstance(v, (int, float)) and sock.type in ("RGBA", "VECTOR"):
            sock.default_value = (v,) * len(sock.default_value)
        else:
            sock.default_value = (*v, 1) if sock.type == "RGBA" and len(v) == 3 else v

    def math(s, op, a, b=0.0, clamp=False):
        q = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        s.put(q.inputs[0], a)
        s.put(q.inputs[1], b)
        return q.outputs[0]

    def mix(s, f, a, b, blend="MIX"):
        q = s.n("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        s.put(q.inputs["Factor"], f)
        s.put(q.inputs["A"], a)
        s.put(q.inputs["B"], b)
        return q.outputs["Result"]

    def ramp(s, v, lo, hi):
        q = s.n("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
        s.put(q.inputs[0], v)
        q.inputs[1].default_value = lo
        q.inputs[2].default_value = hi
        return q.outputs[0]

    def where(s, scale=1.0, shift=True, world=False):
        t = s.n("ShaderNodeTexCoord")
        m = s.n("ShaderNodeMapping")
        s.L.new(t.outputs["Object"] if not world else s.n("ShaderNodeNewGeometry").outputs["Position"], m.inputs[0])
        m.inputs["Scale"].default_value = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        if shift:
            i = s.n("ShaderNodeObjectInfo")
            q = s.n("ShaderNodeVectorMath", operation="SCALE")
            s.L.new(i.outputs["Random"], q.inputs[0])
            q.inputs["Scale"].default_value = 7.3
            s.L.new(q.outputs[0], m.inputs["Location"])
        return m.outputs[0]

    def noise(s, scale, detail=6, rough=0.6, at=None, stretch=None):
        q = s.n("ShaderNodeTexNoise")
        q.inputs["Scale"].default_value = scale
        q.inputs["Detail"].default_value = detail
        q.inputs["Roughness"].default_value = rough
        s.L.new(at or s.where(stretch or 1.0), q.inputs["Vector"])
        return q.outputs[0]

    def image(s, path, at, data=False, box=True, extend="REPEAT"):
        q = s.n("ShaderNodeTexImage")
        q.image = bpy.data.images.load(str(path), check_existing=True)
        q.extension = extend
        if data:
            q.image.colorspace_settings.name = "Non-Color"
        if box:
            q.projection = "BOX"
            q.projection_blend = 0.15
        if at is not None:
            s.L.new(at, q.inputs["Vector"])
        return q

    def edges(s, r=0.004, lo=0.02, hi=0.25):
        """Where a hand or a tool keeps touching: 1 on worn corners."""
        b = s.n("ShaderNodeBevel", samples=6)
        b.inputs["Radius"].default_value = r
        g = s.n("ShaderNodeNewGeometry")
        d = s.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        s.L.new(b.outputs[0], d.inputs[0])
        s.L.new(g.outputs["Normal"], d.inputs[1])
        return s.ramp(s.math("SUBTRACT", 1.0, d.outputs["Value"]), lo * 0.5, hi * 0.5)

    def bump(s, h, dist, strength=1.0):
        b = s.n("ShaderNodeBump")
        b.inputs["Distance"].default_value = dist
        b.inputs["Strength"].default_value = strength
        s.put(b.inputs["Height"], h)
        s.L.new(b.outputs[0], s.p.inputs["Normal"])
        return b

    def done(s, base, rough=0.5, metal=0.0, dirt=0.4, dust=0.2, uneven=0.12, reach=0.06, dirtc=None):
        w = s.n("ShaderNodeGroup")
        w.node_tree = wear()
        s.put(w.inputs["Base"], base)
        s.put(w.inputs["Rough"], rough)
        for k, v in (("Dirt", dirt), ("Dust", dust), ("Uneven", uneven), ("Reach", reach)):
            s.put(w.inputs[k], v)
        if dirtc:
            s.put(w.inputs["DirtColour"], dirtc)
        s.L.new(w.outputs[0], s.p.inputs["Base Color"])
        s.L.new(w.outputs[1], s.p.inputs["Roughness"])
        s.put(s.p.inputs["Metallic"], metal)
        return s.m


def lin(c):
    if isinstance(c, str):
        c = [int(c.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
        return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)
    return tuple(c)


MADE = {}


def plain(name, colour, rough=0.5, metal=0.0, edge=None, scratch=0.0, grain=0.0, grain_scale=400, **k):
    """One colour, as plastic, paint or bare metal are, with worn edges of another colour."""
    if name in MADE:
        return MADE[name]
    s = Mat(name)
    base = lin(colour)
    m = metal
    if scratch:
        q = s.ramp(s.noise(18, 10, 0.75, stretch=(1, 1, 9)), 0.62, 0.72)
        base = s.mix(s.math("MULTIPLY", q, scratch), base, tuple(min(1, c * 1.9 + 0.03) for c in lin(colour)))
    if edge:
        e = s.math("MULTIPLY", s.edges(edge.get("r", 0.003)), s.ramp(s.noise(35), 0.32, 0.6))
        base = s.mix(e, base, lin(edge["c"]))
        m = s.math("ADD", s.math("MULTIPLY", e, edge.get("metal", 1.0)), metal, True) if edge.get("metal", 1.0) or metal else 0
    if grain:
        s.bump(s.noise(grain_scale, 2, 0.5), grain)
    MADE[name] = s.done(base, rough, m, **k)
    return MADE[name]


def surface(
    name,
    tex,
    metres,
    tint=None,
    mix=1.0,
    rough=1.0,
    bump=None,
    gain=1.0,
    sat=1.0,
    metal=0.0,
    stretch=(1, 1, 1),
    edge=None,
    world=False,
    extra=None,
    **k,
):
    """A photographed surface laid on from six sides, `metres` wide."""
    if name in MADE:
        return MADE[name]
    s = Mat(name)
    d = PH / "tex" / tex
    at = s.where(tuple(1 / metres / q for q in stretch), world=world)
    c = s.image(d / "c.jpg", at).outputs[0]
    if sat != 1 or gain != 1:
        h = s.n("ShaderNodeHueSaturation")
        h.inputs["Saturation"].default_value = sat
        h.inputs["Value"].default_value = gain
        s.L.new(c, h.inputs["Color"])
        c = h.outputs[0]
    if tint:
        b = s.n("ShaderNodeRGBToBW")
        s.L.new(c, b.inputs[0])
        c = s.mix(mix, c, s.mix(1.0, lin(tint), s.math("MULTIPLY", b.outputs[0], 2.2), "MULTIPLY"))
    if edge:
        e = s.math("MULTIPLY", s.edges(edge.get("r", 0.003)), s.ramp(s.noise(35), 0.32, 0.6))
        c = s.mix(e, c, lin(edge["c"]))
    r = s.math("MULTIPLY", s.image(d / "r.jpg", at, True).outputs[0], rough, True)
    if bump is None:
        bump = metres * 0.012
    if bump:
        s.bump(s.image(d / "h.jpg", at, True).outputs[0], bump)
    if extra:
        c, r = extra(s, c, r)
    MADE[name] = s.done(c, r, metal, **k)
    return MADE[name]


def glow(name, colour, power=1.0):
    if name in MADE:
        return MADE[name]
    s = Mat(name)
    s.put(s.p.inputs["Base Color"], (0.02, 0.02, 0.02))
    s.put(s.p.inputs["Emission Color"], lin(colour))
    s.p.inputs["Emission Strength"].default_value = power
    MADE[name] = s.m
    return s.m


def glass(name, colour=(1, 1, 1), opacity=0.12, rough=0.03):
    if name in MADE:
        return MADE[name]
    s = Mat(name)
    s.put(s.p.inputs["Base Color"], lin(colour))
    s.p.inputs["Roughness"].default_value = rough
    s.p.inputs["Alpha"].default_value = opacity
    MADE[name] = s.m
    return s.m


def picture(name, path, rough=0.5, metal=0.0, bump=None, height=None, uv="UVMap", rough_map=None, metal_map=None, **k):
    """An image laid on with the object's own UV."""
    if name in MADE:
        return MADE[name]
    s = Mat(name)
    u = s.n("ShaderNodeUVMap", uv_map=uv).outputs[0]
    c = s.image(path, u, box=False).outputs[0]
    if height:
        s.bump(s.image(height, u, True, False).outputs[0], bump or 0.0004)
    MADE[name] = s.done(
        c,
        s.image(rough_map, u, True, False).outputs[0] if rough_map else rough,
        s.image(metal_map, u, True, False).outputs[0] if metal_map else metal,
        **k,
    )
    return MADE[name]


# ---------------------------------------------------------------- solids
class Solid:
    """One object made of many simple pieces. Points are in the game's axes."""

    def __init__(s, name):
        s.name = name
        s.bm = bmesh.new()
        s.mats = []
        s.uv = s.bm.loops.layers.uv.new("UVMap")
        s.stack = [Matrix()]

    def at(s, at=(0, 0, 0), rot=(0, 0, 0), scale=1):
        return _Frame(s, CI @ pose(at, rot, scale) @ C)

    def slot(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def raw(s, P, F, m, smooth=True, uv=None):
        M = s.stack[-1]
        vs = [s.bm.verts.new(M @ V(p)) for p in P]
        k = s.slot(m)
        out = []
        for f in F:
            if len({*f}) < 3:
                continue
            try:
                q = s.bm.faces.new([vs[i] for i in f])
            except ValueError:
                continue
            q.material_index = k
            q.smooth = smooth
            out.append(q)
            if uv is not None:
                for l, i in zip(q.loops, f):
                    l[s.uv].uv = uv[i]
        return out

    def box(s, c, size, m, bevel=0.0, rot=None, seg=1, faces=None):
        hx, hy, hz = (v / 2 for v in size)
        P = [(x * hx, y * hy, z * hz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        F = {"l": (0, 1, 3, 2), "r": (4, 6, 7, 5), "d": (0, 4, 5, 1), "u": (2, 3, 7, 6), "b": (0, 2, 6, 4), "f": (1, 5, 7, 3)}
        R = Matrix.Translation(V(c)) @ (
            Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X") @ Matrix.Rotation(rot[2], 4, "Z") if rot else Matrix()
        )
        q = s.raw([R @ V(p) for p in P], [F[k] for k in (faces or "lrdubf")], m)
        b = min(bevel, min(size) * 0.45)
        if b > 0 and not faces:
            g = bmesh.ops.bevel(
                s.bm, geom=list({e for f in q for e in f.edges}), offset=b, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True
            )
            [setattr(f, "smooth", True) for f in g["faces"]]
        return q

    def lathe(s, prof, m, seg=24, c=(0, 0, 0), axis="y", arc=TAU, cap=True, uv=False):
        """Turns a profile [(radius, height), ...] around an axis. Bottom to top gives an outside."""
        turn = {
            "y": lambda r, h, a: (r * math.cos(a), h, r * math.sin(a)),
            "z": lambda r, h, a: (r * math.cos(a), r * -math.sin(a), h),
            "x": lambda r, h, a: (h, r * math.sin(a), r * math.cos(a)),
        }[axis]
        full = abs(arc - TAU) < 1e-6
        n = seg if full else seg + 1
        P, U = [], []
        L = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(prof, prof[1:])])]
        if uv:
            n = seg + 1
        for j, (r, h) in enumerate(prof):
            for i in range(n):
                a = arc * i / seg
                p = turn(r, h, a)
                P.append((p[0] + c[0], p[1] + c[1], p[2] + c[2]))
                U.append((i / seg, L[j] / max(L[-1], 1e-9)))
        F = []
        for j in range(len(prof) - 1):
            for i in range(seg):
                a, b = j * n + i, j * n + ((i + 1) if (uv or not full) else (i + 1) % n)
                q = [a, a + n, b + n, b]
                if prof[j][0] < 1e-6:
                    q = [a, a + n, b + n]
                elif prof[j + 1][0] < 1e-6:
                    q = [a, a + n, b]
                F.append(q)
        if full and cap and not uv:
            if prof[0][0] > 1e-6:
                F.append([i for i in range(n)])
            if prof[-1][0] > 1e-6:
                F.append([(len(prof) - 1) * n + i for i in range(n)][::-1])
        return s.raw(P, F, m, uv=U if uv else None)

    def cyl(s, c, r, h, m, seg=16, axis="y", bevel=0.0, r2=None):
        r2 = r if r2 is None else r2
        b = min(bevel, h * 0.4, r * 0.5)
        p = [(r, -h / 2), (r2, h / 2)] if b <= 0 else [(r - b, -h / 2), (r, -h / 2 + b), (r2, h / 2 - b), (r2 - b, h / 2)]
        return s.lathe(p, m, seg, c, axis)

    def tube(s, path, r, m, seg=8, closed=False, cap=True, rr=None):
        """A wire, a pipe, a cable: a ring carried along the points without twisting."""
        P = [V(p) for p in path]
        n = len(P)
        T = [((P[(i + 1) % n] if closed or i < n - 1 else P[i]) - (P[i - 1] if closed or i else P[i])).normalized() for i in range(n)]
        a = T[0].orthogonal().normalized()
        out = []
        for i in range(n):
            if i:
                a = (T[i - 1].rotation_difference(T[i])) @ a
                a = (a - T[i] * a.dot(T[i])).normalized()
            b = T[i].cross(a)
            k = rr[i] if rr is not None else r
            out += [P[i] + (a * math.cos(TAU * j / seg) + b * math.sin(TAU * j / seg)) * k for j in range(seg)]
        F = [
            (i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % n) * seg + (j + 1) % seg, ((i + 1) % n) * seg + j)
            for i in range(n if closed else n - 1)
            for j in range(seg)
        ]
        if cap and not closed:
            F += [tuple(range(seg))[::-1], tuple((n - 1) * seg + j for j in range(seg))]
        return s.raw(out, F, m)

    def plate(s, outline, m, depth=0.0, holes=(), to=None, smooth=False):
        """A flat shape with holes, drawn in x and y, `depth` thick towards -z (the front stays at z = 0). `to` maps (x, y, z)."""
        to = to or (lambda x, y, z: (x, y, z))
        loops = [list(outline)] + [list(h) for h in holes]
        area = lambda q: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))
        loops = [q if (area(q) > 0) == (i == 0) else q[::-1] for i, q in enumerate(loops)]
        flat = [p for q in loops for p in q]
        tri = tessellate_polygon([[Vector((x, y, 0)) for x, y in q] for q in loops])
        up = []
        for t in tri:
            a, b, c = (flat[i] for i in t)
            up.append(tuple(t) if (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) > 0 else tuple(t[::-1]))
        s.raw([to(x, y, 0) for x, y in flat], up, m, smooth)
        if depth:
            s.raw([to(x, y, -depth) for x, y in flat], [t[::-1] for t in up], m, smooth)
            k = 0
            for q in loops:
                n = len(q)
                s.raw(
                    [to(x, y, z) for z in (0, -depth) for x, y in q],
                    [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)],
                    m,
                    False if n < 14 else True,
                )
                k += n

    def sheet(s, fn, nu, nv, m, uv=True, up=False):
        """Any surface: fn(u, v) with u and v from 0 to 1. `up`: it lies on something, and shows its upper side."""
        P = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        F = [
            (j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)
            for j in range(nv)
            for i in range(nu)
        ]
        F = [f[::-1] for f in F] if up else F
        return s.raw(P, F, m, uv=[(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)] if uv else None)

    def tiles(s, O, U, W, w, h, m, step=0.52, uv=False):
        """A wall, a floor: loose tiles, so that each gets the sharpness its own distance from the eye deserves. `uv`: every tile wears the whole picture."""
        nu, nv = max(1, round(w / step)), max(1, round(h / step))
        O, U, W = V(O), V(U), V(W)
        for i in range(nu):
            for j in range(nv):
                a, b, c, d = w * i / nu, w * (i + 1) / nu, h * j / nv, h * (j + 1) / nv
                s.raw(
                    [O + U * a + W * c, O + U * b + W * c, O + U * b + W * d, O + U * a + W * d],
                    [(0, 1, 2, 3)],
                    m,
                    False,
                    [(0, 0), (1, 0), (1, 1), (0, 1)] if uv else None,
                )

    def make(s, at=(0, 0, 0), rot=(0, 0, 0), scale=1, sharp=38, weld=True, **tags):
        if weld:
            bmesh.ops.remove_doubles(s.bm, verts=s.bm.verts, dist=1e-6)
        s.bm.transform(C)
        me = bpy.data.meshes.new(s.name)
        s.bm.to_mesh(me)
        s.bm.free()
        [me.materials.append(m) for m in s.mats]
        me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = pose(at, rot, scale)
        w = o.modifiers.new("w", "WEIGHTED_NORMAL")
        w.keep_sharp = True
        w.weight = 80
        tag(o, **tags)
        return o


class _Frame:
    def __init__(s, o, m):
        s.o, s.m = o, m

    def __enter__(s):
        s.o.stack.append(s.o.stack[-1] @ s.m)
        return s.o

    def __exit__(s, *a):
        s.o.stack.pop()


def tag(o, **t):
    for k, v in t.items():
        o[k.rstrip("_")] = v
    return o


def rect(x0, y0, x1, y1, r=0.0, n=3):
    if r <= 0:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [
        (cx + r * math.cos(a), cy + r * math.sin(a))
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180))
        for a in (math.radians(a0 + 90 * i / n) for i in range(n + 1))
    ]


def ring(cx, cy, r, n=16):
    return [(cx + r * math.cos(TAU * i / n), cy + r * math.sin(TAU * i / n)) for i in range(n)]


def bend(points, r=0.02, n=5):
    """Rounds the corners of a path."""
    P = [V(p) for p in points]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = (a - b), (c - b)
        k = min(r, u.length * 0.48, w.length * 0.48)
        p, q = b + u.normalized() * k, b + w.normalized() * k
        out += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in (i / n for i in range(n + 1))]
    return [tuple(p) for p in out + [P[-1]]]


def hang(a, b, sag, n=14, wob=0.0, seed=0):
    """A cable left to itself between two points."""
    a, b = V(a), V(b)
    return [
        tuple(a.lerp(b, t) - Vector((0, 4 * sag * t * (1 - t), 0)) + wob * noise.noise_vector(Vector((t * 3, seed, 0))) * (4 * t * (1 - t)))
        for t in (i / n for i in range(n + 1))
    ]


def lay(points, y, n=8, r=0.004, seed=0):
    """A cable lying on a table through these x, z."""
    P = [Vector((x, 0, z)) for x, z in points]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        for k in range(n + (i == len(P) - 3)):
            t = k / n
            p = 0.5 * (
                (2 * P[i])
                + (P[i + 1] - P[i - 1]) * t
                + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t
                + (3 * P[i] - P[i - 1] - 3 * P[i + 1] + P[i + 2]) * t**3
            )
            out.append((p.x, y + r + 0.0012 * noise.noise(Vector((p.x * 9, p.z * 9, seed))), p.z))
    return out


# ---------------------------------------------------------------- things made by others
CACHE = {}


def model(name, pick=None, tris=None, path=None, age=(0.35, 0.25), recolour=None, base="ground", key=None):
    """Joins a downloaded model (or the pieces of it that match `pick`) into one mesh standing on its own origin."""
    k = key or (name, pick, tris)
    if k in CACHE:
        return CACHE[k]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path or PH / name / f"{name}.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    use = [o for o in new if o.type == "MESH" and not o.name.startswith("Icosphere") and (not pick or re.search(pick, o.name))]
    if not use:
        raise SystemExit(f"nothing like {pick} in {name}: {[o.name for o in new]}")
    bm = bmesh.new()
    mats = []
    for o in use:
        me = o.data.copy()
        me.transform(o.matrix_world)
        idx = []
        if me.uv_layers and me.uv_layers[0].name != "UVMap":
            me.uv_layers[0].name = "UVMap"
        for q in me.materials or [None]:
            if q not in mats:
                mats.append(q)
            idx.append(mats.index(q))
        for p in me.polygons:
            p.material_index = idx[min(p.material_index, len(idx) - 1)]
        while len(me.uv_layers) > 1:
            me.uv_layers.remove(me.uv_layers[-1])
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for o in new:
        bpy.data.objects.remove(o)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    [me.materials.append(m) for m in mats]
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    lo, hi = P.min(0), P.max(0)
    c = (lo + hi) / 2
    if base == "ground":
        me.transform(Matrix.Translation((-c[0], -c[1], -lo[2])))
    elif base == "centre":
        me.transform(Matrix.Translation(-Vector(c)))
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    if tris and n > tris:
        o = bpy.data.objects.new("t", me)
        bpy.context.scene.collection.objects.link(o)
        w = o.modifiers.new("w", "WELD")
        w.merge_threshold = 1e-5
        d = o.modifiers.new("d", "DECIMATE")
        d.ratio = tris / n
        d.use_collapse_triangulate = True
        q = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(o)
        q.name = name
        me = q
    for m in me.materials:
        if m and not m.get("aged"):
            aged(m, *age, recolour)
    CACHE[k] = me
    me["dims"] = [float(v) for v in (hi - lo)[[0, 2, 1]]]
    return me


def aged(m, dirt, dust, recolour=None):
    """Puts the same dust of the room on a material that came from outside."""
    m["aged"] = 1
    T = m.node_tree
    p = next((n for n in T.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not p:
        return
    w = T.nodes.new("ShaderNodeGroup")
    w.node_tree = wear()
    w.inputs["Dirt"].default_value = dirt
    w.inputs["Dust"].default_value = dust
    w.inputs["Uneven"].default_value = 0.08
    for k in ("Base", "Rough"):
        q = p.inputs["Base Color" if k == "Base" else "Roughness"]
        src = q.links[0].from_socket if q.links else None
        if src and k == "Base" and recolour:
            h = T.nodes.new("ShaderNodeHueSaturation")
            T.links.new(src, h.inputs["Color"])
            [h.inputs[a].__setattr__("default_value", v) for a, v in recolour.items() if a in h.inputs]
            src = h.outputs[0]
            if "tint" in recolour:
                x = T.nodes.new("ShaderNodeMix")
                x.data_type = "RGBA"
                x.blend_type = "MULTIPLY"
                x.inputs["Factor"].default_value = 1
                T.links.new(src, x.inputs["A"])
                x.inputs["B"].default_value = (*lin(recolour["tint"]), 1)
                src = x.outputs["Result"]
        if src:
            T.links.new(src, w.inputs[k])
        else:
            w.inputs[k].default_value = q.default_value
        T.links.new(w.outputs[k], q)
    a = p.inputs["Alpha"]
    if not a.links:
        a.default_value = 1


def put(me, at, rot=(0, 0, 0), scale=1, name=None, **tags):
    o = bpy.data.objects.new(name or me.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = pose(at, rot, scale)
    tag(o, **tags)
    return o


def empty(name, at, rot=(0, 0, 0), look=None, fov=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    if look is not None:
        d = (V(look) - V(at)).normalized()
        rot = (-math.asin(d.y), math.atan2(d.x, d.z), 0)
        o["look"] = list(map(float, look))
    if fov:
        o["fov"] = float(fov)
    o.matrix_world = pose(at, rot)
    o.empty_display_size = 0.1
    return o
