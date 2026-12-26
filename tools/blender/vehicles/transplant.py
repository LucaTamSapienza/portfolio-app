"""Real small cars, measured and drawn by people who owned one, dressed for our street.

blender -b --factory-startup -P transplant.py -- <name> --src folder-of-downloads --out raw_dir

Takes a model with a licence that allows it (CREDITS.md), throws away badges, plates, lettering, engine and spare wheel, puts it on our
axes and on its real length, and calls every piece by what it is made of. No pictures: colour, dust and shade live in the points, how
shiny a thing is lives in a sheet of 16 by 4 swatches that all these cars share. Writes <name>_0.glb (close up), <name>_1.glb (from
across the road, no cabin) and <name>.json (where wheels, plates and lamps are). gltfpack does the rest, see transplant.sh.
Stops if anything of the body passes in front of a wheel, or if a wheel does not touch the ground."""

import json
import math
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import materials

# what the sheet of swatches knows, in this order: metal and rough. The colour comes with the points
SWATCH = [
    "blank",
    "flat",
    "plastic_black",
    "plastic_grey",
    "rubber",
    "seat",
    "cloth",
    "underbody",
    "black_hole",
    "rim_silver",
    "rim_white",
    "reflector",
    "chrome",
    "mirror",
    "lens_red",
    "lens_orange",
    "lamp_white",
    "trim_dark",
    "trim_light",
    "metal_dark",
]
OWN = {
    "blank": ((0.8, 0.8, 0.8), 0, 0.10),
    "flat": ((0.8, 0.8, 0.8), 0, 0.55),
    "rim_white": ((0.40, 0.40, 0.385), 0, 0.42),
    "plastic_black": ((0.033, 0.033, 0.034), 0, 0.58),
    "plastic_grey": ((0.075, 0.077, 0.08), 0, 0.55),
    "rubber": ((0.024, 0.024, 0.024), 0, 0.82),
    "seat": ((0.055, 0.058, 0.068), 0, 0.92),
    "cloth": ((0.10, 0.10, 0.108), 0, 0.95),
    "trim_dark": ((0.04, 0.04, 0.043), 0, 0.72),
    "underbody": ((0.016, 0.015, 0.015), 0, 0.95),
    "rim_silver": ((0.36, 0.365, 0.37), 0.55, 0.42),
}
PLAIN = {
    "paint": ((0.8, 0.8, 0.8), 0, 0.42, 1),
    "glass_clear": ((0.4, 0.42, 0.43), 0, 0.04, 0.10),
    "glass_side": ((0.10, 0.13, 0.13), 0, 0.03, 0.30),
    "glass_red": ((0.42, 0.006, 0.008), 0, 0.06, 0.42),
    "glass_orange": ((0.70, 0.20, 0.012), 0, 0.10, 0.85),
    "light_head": ((0.8, 0.8, 0.78), 0, 0.25, 1),
    "light_tail": ((0.6, 0.02, 0.02), 0, 0.4, 1),
}
DUST = np.array([0.235, 0.215, 0.185])
look = lambda n: OWN.get(n) or materials.TABLE[n][:3]
spot = lambda n: ((SWATCH.index(n) % 16 + 0.5) / 16, 1 - (SWATCH.index(n) // 16 + 0.5) / 4)

# keep: (object name, material) -> what it is. First match wins, None throws the piece away
CARS = {
    "five": dict(
        src="auto-r5",
        length=3.60,
        rules=[
            (r"^text|^Object_|Material_003|^Material-material|", r"^(text|material_0|Material\.003|Material)$", None),
            (r"steel-material\.001$|steel-material\.002$|rubber-material\.01[012]$", "", None),
            ("", "^paint", "paint"),
            (r"^glass", "", "glass_side"),
            ("", "^headlight", "glass_clear"),
            ("", "^light_blink", "lens_orange"),
            ("", "^light_break", "glass_red"),
            (r"^mirror-material(\.001|\.002|\.004)?$", "", "reflector"),
            ("", "^mirror", "mirror"),
            ("", "^cloth", "seat"),
            (r"plastic-material\.(006|007|011|012)$", "", "trim_dark"),
            (r"plastic-material\.008$", "", "plastic_black"),
            ("", r"^Light\.001", "plastic_black"),
            (r"steel-material\.(005|006|007)$", "", "rim_silver"),
            ("", "^tire", "rubber"),
            ("", "^(rubber|Material.001)", "rubber"),
            ("", "^steel", "metal_dark"),
        ],
        wheel=(r"steel-material\.005$|^tire-material$", 1),
    ),
    "box": dict(
        src="auto-uno",
        length=3.65,
        rules=[
            (r"^Icosphere|^MOTOR_(MOTOR|PL)|ADESIVOS|PLACA|ESTEPE|PNEU\.004|CORPO_METAL\.001", "", None),
            ("", "PNEUS", None),
            (r"^RODA.*_METAL", "", "rim_silver"),
            ("", "^LATARIA", "paint"),
            ("", "^(Glass|VIDROS)", "glass_side"),
            ("", "^LANTERNA_TRASEIRA", "glass_red"),
            ("", "^SETA", "glass_orange"),
            ("", r"^LANTERNA$", "glass_clear"),
            (r"^LANTERNAS_METAL", "", "reflector"),
            ("", "^ESPELHO", "mirror"),
            ("", "^CALOTAS", "rim_white"),
            ("", "^BANCOS", "seat"),
            (r"^INTERNA", "PLASTICO2", "trim_light"),
            (r"^INTERNA", "", "trim_dark"),
            ("", "^METAL", "rubber"),
            ("", "", "plastic_black"),
        ],
        wheel=(r"^RODA TRASEIRA ESQ", 1),
        tyre=True,
        turn={"METAL": 0.16, "PRETO": 0.35},
        cut=[(r"^CORPO_METAL", (-0.08, -1.9, 0.6), (0.08, -1.8, 0.72)), (r"^PORTA MALAS_PL", (-0.46, 1.6, 0.66), (-0.32, 1.8, 0.72))],
    ),
    # its nose looks at -X, and nobody ever built it an inside
    "round": dict(
        src="auto-micra",
        length=3.70,
        rules=[
            (r"^Object_(4|6|7|9|11|12|21|23|24|25)$", "", None),
            (r"^Object_(5|10)$", "", "rim_silver"),
            (r"^Object_14$", "", "paint"),
            (r"^Object_15$", "", "glass_side"),
            (r"^Object_17$", "", "glass_clear"),
            (r"^Object_18$", "", "glass_red"),
            (r"^Object_22$", "", "lens_orange"),
            (r"^Object_20$", "", "rubber"),
        ],
        wheel=(r"^Object_5$", 1),
        tyre=True,
        R=0.283,
        ahead=True,
        cabin=True,
        bands=((0.650, "lamp_white"), (0.720, "glass_red"), (0.785, "lens_orange"), (9, "glass_red")),
    ),
}


def gather(c, src):
    """Every triangle of the download with our name on it: [name, V, F, N per corner, what]."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(src, c["src"], "model.glb"))
    out = []
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        mat = o.material_slots[0].material.name if o.material_slots else ""
        what = next((w for a, b, w in c["rules"] if re.search(a, o.name) and re.search(b, mat)), "plastic_black")
        if what is None:
            continue
        less = next((v for k, v in c.get("turn", {}).items() if re.match(k, mat)), None)
        if less and len(o.data.polygons) > 3000:
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = less
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        me.calc_loop_triangles()
        M = np.array(o.matrix_world)
        n = len(me.vertices)
        V = np.empty(n * 3)
        me.vertices.foreach_get("co", V)
        V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        k = len(me.loop_triangles)
        F = np.empty(k * 3, int)
        me.loop_triangles.foreach_get("vertices", F)
        L = np.empty(k * 3, int)
        me.loop_triangles.foreach_get("loops", L)
        N = np.empty(len(me.loops) * 3)
        me.corner_normals.foreach_get("vector", N)
        N = N.reshape(-1, 3)[L] @ np.linalg.inv(M[:3, :3])
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        if np.linalg.det(M[:3, :3]) < 0:
            F = F.reshape(-1, 3)[:, ::-1].ravel()
            N = N.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
        if c.get("ahead"):
            V, N = (q[:, [1, 0, 2]] * [-1, 1, 1] for q in (V, N))
        out.append([o.name, V, F.reshape(-1, 3), N, what])
        e.to_mesh_clear()
    return out


def lathe(profile, n, x0):
    """Rings around X: profile is (x, r). Returns V, F."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.array([[x0 + x, -r * np.cos(t), r * np.sin(t)] for x, r in profile for t in a])
    F = []
    for j in range(len(profile) - 1):
        for i in range(n):
            p, q = j * n + i, j * n + (i + 1) % n
            F += [[p, q, q + n], [p, q + n, p + n]]
    return V, np.array(F)


def smooth(V, F, sharp=35):  # only for what is made here: small things
    """Corner normals that stop at edges sharper than so many degrees."""
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    u = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    by = {}
    for t, f in enumerate(F):
        for v in f:
            by.setdefault(int(v), []).append(t)
    c = math.cos(math.radians(sharp))
    N = np.empty((len(F), 3, 3))
    for t, f in enumerate(F):
        for k, v in enumerate(f):
            q = by[int(v)]
            s = fn[[i for i in q if u[i] @ u[t] > c]].sum(0)
            N[t, k] = s / max(np.linalg.norm(s), 1e-12)
    return N.reshape(-1, 3)


def measure(c, P):
    """Length to the real one, wheels on the ground, half way between the axles. Blender axes: the front looks at -Y."""
    body = np.concatenate([p[1] for p in P if p[4] == "paint"])
    every = np.concatenate([p[1] for p in P])
    w = np.concatenate([p[1] for p in P if re.search(c["wheel"][0], p[0])])
    front = np.concatenate([p[1] for p in P if p[4] in ("rim_silver", "rim_white") and p[1][:, 1].mean() < 0] or [w * [1, -1, 1]])
    k = c["length"] / (every[:, 1].max() - every[:, 1].min())
    mid = lambda q, i: (q[:, i].min() + q[:, i].max()) / 2
    return k, mid(w, 1), mid(front, 1), mid(w, 2), body


def build(name, src):
    c = CARS[name]
    P = gather(c, src)
    k, yr, yf, zc, _ = measure(c, P)
    cx = np.mean([[p[1][:, 0].min() + p[1][:, 0].max()] for p in P if p[4] == "paint" and np.ptp(p[1][:, 0]) > 1]) / 2
    rim = [p for p in P if re.search(c["wheel"][0], p[0])]
    side = np.concatenate([p[1] for p in rim])
    left = side[side[:, 0] > cx]
    for p in P:
        p[1] = (p[1] - [cx, (yr + yf) / 2, zc]) * k
    axle = (yr - yf) * k
    left = (left - [cx, yr, zc]) * k
    r_rim = left[:, 2].max()
    tyre = [p for p in rim if p[4] == "rubber"]
    R = max((p[1][:, 2].max() for p in tyre), default=0) or c.get("R", 0.272)
    lift = np.array([0, 0, R])
    for p in P:
        p[1] = p[1] + lift
    # makers' marks that have no name of their own: every triangle inside these boxes
    for a, lo, hi in c.get("cut", []):
        for p in P:
            if re.search(a, p[0]) and p[4] != "paint":
                T = p[1][p[2]]
                keep = ~((T > lo) & (T < hi)).all((1, 2))
                p[2], p[3] = p[2][keep], p[3].reshape(-1, 3, 3)[keep].reshape(-1, 3)
    # one wheel, the straight one behind on the left, four times
    track = left[:, 0].max() - (0.085 if tyre else 0.078)
    wheel = []
    wheels_at = {"fl": (track, -axle / 2), "fr": (-track, -axle / 2), "rl": (track, axle / 2), "rr": (-track, axle / 2)}
    is_wheel = lambda p: p[4] in ("rim_silver", "rim_white") or (p[4] == "rubber" and re.search("^tire|PNEU", p[0]))
    for p in rim:
        V = p[1]
        keep = V[p[2]].mean(1)[:, 0] > 0
        wheel.append([p[0], V - [track, axle / 2, R], p[2][keep], p[3].reshape(-1, 3, 3)[keep].reshape(-1, 3), p[4]])
    if c.get("tyre"):
        W = 0.078
        r = r_rim + 0.006
        V, F = lathe(
            [
                (-W + 0.012, r - 0.01),
                (-W, r + 0.02),
                (-W - 0.004, (r + R) / 2),
                (-W + 0.004, R - 0.012),
                (-W + 0.02, R - 0.002),
                (-0.012, R),
                (-0.010, R - 0.005),
                (0.010, R - 0.005),
                (0.012, R),
                (W - 0.02, R - 0.002),
                (W - 0.004, R - 0.012),
                (W + 0.004, (r + R) / 2),
                (W, r + 0.02),
                (W - 0.012, r - 0.01),
                (W - 0.03, r - 0.014),
            ],
            44,
            0,
        )
        wheel.append(["tyre", V, F, smooth(V, F, 50), "rubber"])
    # a hole between the spokes is a hole: a dark disc, a drum
    V, F = lathe([(-0.05, 0.001), (-0.05, r_rim + 0.004), (0.0, r_rim + 0.004)], 24, 0)
    wheel.append(["drum", V, F, smooth(V, F), "black_hole"])
    body = [p for p in P if not is_wheel(p) and not re.search(c["wheel"][0], p[0])]
    return c, body, wheel, wheels_at, R, axle, track


def tidy(body, wheels_at, R, axle, track):
    """What nobody draws because nobody lies on the ground: a floor, and a black arch behind every wheel."""
    paint = np.concatenate([p[1] for p in body if p[4] == "paint"])
    y0, y1 = paint[:, 1].min(), paint[:, 1].max()
    out = []

    def box(x0, x1, a, b, z0, z1):
        V = np.array([[x, y, z] for x in (x0, x1) for y in (a, b) for z in (z0, z1)], float)
        F = np.array(
            [
                [0, 1, 3],
                [0, 3, 2],
                [4, 6, 7],
                [4, 7, 5],
                [0, 4, 5],
                [0, 5, 1],
                [2, 3, 7],
                [2, 7, 6],
                [0, 2, 6],
                [0, 6, 4],
                [1, 5, 7],
                [1, 7, 3],
            ]
        )
        out.append(["floor", V, F, smooth(V, F), "underbody"])

    w = track - 0.13
    box(-w, w, y0 + 0.30, y1 - 0.34, 0.21, 0.27)
    box(-w - 0.10, w + 0.10, -axle / 2 + R + 0.07, axle / 2 - R - 0.07, 0.21, 0.27)
    box(-0.09, 0.09, y1 - 0.60, y1 - 0.3, 0.17, 0.22)
    for x, y in wheels_at.values():
        s = math.copysign(1, x)
        a = np.radians(np.linspace(-12, 192, 15))
        r = R + 0.05
        arc = lambda X, q: [[X, y - q * math.cos(t), R + q * math.sin(t)] for t in a]
        V = np.array(arc(x + s * 0.045, r) + arc(x - s * 0.13, r) + arc(x - s * 0.13, 0.04))
        n = len(a)
        F = []
        for j in (0, 1):
            for i in range(n - 1):
                p = j * n + i
                F += [[p, p + 1, p + n + 1], [p, p + n + 1, p + n]]
        F = np.array(F)
        out.append(["arch", V, F if s > 0 else F[:, ::-1], None, "underbody"])
    for p in out:
        if p[3] is None:
            p[3] = smooth(p[1], p[2])
    return out


def bands(body, cuts):
    """A tail lamp in one red piece, cut where the colours of a real one change: each band ends at a height."""
    out = []
    for p in body:
        if p[4] != "glass_red":
            out.append(p)
            continue
        me = bpy.data.meshes.new("b")
        me.from_pydata(p[1].tolist(), [], p[2].tolist())
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        for z, _ in cuts[:-1]:
            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-4)
        bmesh.ops.triangulate(b, faces=b.faces[:])
        b.verts.index_update()
        V = np.array([v.co for v in b.verts])
        F = np.array([[v.index for v in f.verts] for f in b.faces])
        m = V[F].mean(1)[:, 2]
        N = smooth(V, F, 60).reshape(-1, 3, 3)
        low = -9
        b.free()
        for z, what in cuts:
            q = (m > low) & (m <= z)
            low = z
            if q.any():
                out.append([p[0], V, F[q], N[q].reshape(-1, 3), what])
    return out


def wipers(body):
    """Two arms asleep at the foot of the windscreen."""
    g = [p for p in body if p[4] == "glass_side"]
    P = np.concatenate([p[1][p[2]].reshape(-1, 3) for p in g])
    P = P[(P[:, 1].reshape(-1, 3).mean(1) < -0.25).repeat(3)]
    y = front(P, np.arange(len(P)).reshape(-1, 3))
    out = []
    for x0, x1 in ((0.02, 0.56), (-0.52, -0.02)):
        line = []
        for i, x in enumerate(np.linspace(x0, x1, 9)):
            z = next((z for z in np.arange(0.80, 1.2, 0.008) if y(x, z) is not None and y(x, z) > -1.2), None)
            if z is not None:
                z += 0.02 + 0.035 * i / 8
                line.append((x, (y(x, z) or 0) - 0.012, z))
        if len(line) < 4:
            continue
        V, F = [], []
        for a in line:
            V += [
                [a[0], a[1] - 0.008, a[2] - 0.006],
                [a[0], a[1] - 0.008, a[2] + 0.008],
                [a[0], a[1] + 0.008, a[2] + 0.008],
                [a[0], a[1] + 0.008, a[2] - 0.006],
            ]
        for i in range(len(line) - 1):
            for q in range(4):
                u, v = i * 4 + q, i * 4 + (q + 1) % 4
                F += [[u, v, v + 4], [u, v + 4, u + 4]]
        V, F = np.array(V), np.array(F)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        mid = np.array(line).mean(0)
        if ((V[F].mean(1) - mid) * n)[:, 1:].sum() < 0:
            F = F[:, ::-1]
        out.append(["wiper", V, F, smooth(V, F), "plastic_black"])
    return out


def cabin(body):
    """An inside for a car that came without: what one sees through a window in passing. Two seats, a bench, a dashboard, a wheel, and a dark lining behind the paint."""
    out = []
    paint = next(p for p in body if p[4] == "paint" and len(p[2]) > 1000)
    N = np.zeros_like(paint[1])
    np.add.at(N, paint[2].ravel(), paint[3])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    T = paint[1][paint[2]].mean(1)
    keep = (T[:, 2] > 0.5) & (T[:, 1] > -0.85) & (T[:, 1] < 1.5) & (np.abs(T[:, 0]) < 0.84)
    out.append(
        ["lining", paint[1] - N * 0.018, paint[2][keep][:, ::-1], -paint[3].reshape(-1, 3, 3)[keep][:, ::-1].reshape(-1, 3), "trim_dark"]
    )

    def pillow(at, half, tilt, what, n=14, m=8, sq=0.45):
        u = np.linspace(0, 2 * np.pi, n, endpoint=False)
        v = np.linspace(-np.pi / 2, np.pi / 2, m)
        pw = lambda q: np.sign(q) * np.abs(q) ** sq
        V = np.array([[pw(np.cos(b)) * pw(np.cos(a)), pw(np.cos(b)) * pw(np.sin(a)), pw(np.sin(b))] for b in v for a in u]) * half
        t = math.radians(tilt)
        V = V @ np.array([[1, 0, 0], [0, math.cos(t), math.sin(t)], [0, -math.sin(t), math.cos(t)]]) + at
        F = np.array(
            [
                q
                for j in range(m - 1)
                for i in range(n)
                for q in (
                    [j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n],
                    [j * n + i, (j + 1) * n + (i + 1) % n, (j + 1) * n + i],
                )
            ]
        )
        out.append(["seat", V, F, smooth(V, F, 60), what])

    for x in (0.33, -0.33):
        pillow((x, 0.05, 0.47), (0.24, 0.26, 0.08), 6, "seat")
        pillow((x, 0.34, 0.74), (0.23, 0.07, 0.30), -16, "seat")
        pillow((x, 0.47, 1.10), (0.13, 0.045, 0.085), -12, "seat")
    pillow((0, 0.95, 0.50), (0.60, 0.24, 0.09), 6, "seat")
    pillow((0, 1.20, 0.76), (0.60, 0.07, 0.27), -18, "seat")
    pillow((0, 1.42, 0.84), (0.62, 0.16, 0.02), 0, "trim_dark")
    pillow((0, -0.62, 0.78), (0.66, 0.22, 0.12), 0, "trim_dark", sq=0.35)
    a = np.linspace(0, 2 * np.pi, 22, endpoint=False)
    ring = []
    for t in a:
        for q in range(6):
            r = 0.185 + 0.013 * math.cos(q * math.pi / 3)
            ring.append([r * math.cos(t), 0.013 * math.sin(q * math.pi / 3), r * math.sin(t)])
    t = math.radians(-24)
    V = np.array(ring) @ np.array([[1, 0, 0], [0, math.cos(t), math.sin(t)], [0, -math.sin(t), math.cos(t)]]) + (0.33, -0.33, 0.86)
    F = np.array(
        [
            w
            for i in range(22)
            for q in range(6)
            for w in (
                [i * 6 + q, i * 6 + (q + 1) % 6, (i + 1) % 22 * 6 + (q + 1) % 6],
                [i * 6 + q, (i + 1) % 22 * 6 + (q + 1) % 6, (i + 1) % 22 * 6 + q],
            )
        ]
    )
    out.append(["wheel", V, F, smooth(V, F, 80), "trim_dark"])
    pillow((0.33, -0.35, 0.86), (0.15, 0.02, 0.035), -24, "trim_dark")
    return out


def front(P, F):
    """How far back the lens is at a height and a width, looking at the nose of the car."""
    tree = BVHTree.FromPolygons(P.tolist(), F.tolist())
    return lambda x, z: (tree.ray_cast((float(x), float(P[:, 1].min()) - 1, float(z)), (0, 1, 0))[0] or [None, None])[1]


def bulbs(body, rows=9, ribs=11):
    """Behind the lens of a headlamp there is a silver bowl, seen through upright ribs that each look a little to one side: smooth, it was a piece of the bonnet. In its middle a small
    disc, which the game lights and looks from."""
    lens = [(p[1], p[2][(p[1][p[2]][:, :, 0].mean(1) * s) > 0], s) for s in (1, -1) for p in body if p[4] == "glass_clear"]
    out, bowls = [], []
    for s in (1, -1):
        P = np.concatenate([v[f].reshape(-1, 3) for v, f, k in lens if k == s])
        y = front(P, np.arange(len(P)).reshape(-1, 3))
        lo, hi = P.min(0), P.max(0)
        G, C = [], []
        for t in np.linspace(0.05, 0.95, rows):
            z = lo[2] + (hi[2] - lo[2]) * t
            X = [x for x in np.linspace(lo[0], hi[0], 90) if y(x, z) is not None]
            if len(X) < 8:
                continue
            for k, x in enumerate(np.linspace(X[1], X[-2], ribs * 2 + 1)):
                u, v = k / ribs - 1, t * 2 - 1
                d = y(x, z)
                d = G[-1][1] if d is None else d + 0.010 + 0.022 * max(0, 1 - u * u) * max(0, 1 - v * v) + (0.0045 if k % 2 else 0)
                G.append([x, d, z])
                C.append((0.34 + 0.66 * min(1, (1 - abs(u)) * 4, (1 - abs(v)) * 3)) * (1 - 0.35 * max(0, v)))
        n = ribs * 2 + 1
        D = np.array(G)
        i = np.arange(len(D)).reshape(-1, n)
        F = np.concatenate(
            [
                np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3),
                np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3),
            ]
        )
        bowls.append((["bowl", D, F, smooth(D, F, 12), "reflector"], np.array(C)))
        m = (lo + hi) / 2
        d = y(m[0], m[2]) + 0.008
        a = np.linspace(0, 2 * np.pi, 10, endpoint=False)
        D = np.array([[m[0], d, m[2]]] + [[m[0] + 0.024 * math.cos(t), d + 0.007, m[2] + 0.024 * math.sin(t)] for t in a])
        F = np.array([[0, 1 + i, 1 + (i + 1) % 10] for i in range(10)])
        out.append(["bulb", D, F, smooth(D, F, 80), "light_head"])
    return out, bowls


def backs(body):
    """Behind a red glass there is a red body, not the sheet steel: without it a tail lamp under the sky goes pink."""
    out = []
    for p in body:
        if p[4] in ("glass_red", "glass_orange"):
            N = np.zeros_like(p[1])
            np.add.at(N, p[2].ravel(), p[3])
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            out.append(["back", p[1] - N * 0.004, p[2], p[3], "lens_red" if p[4] == "glass_red" else "lens_orange"])
    return out


GLASS = ("glass_clear", "glass_side", "glass_red", "glass_orange")


def shade(parts, solid, samples=32):
    """How much sky reaches each point. The paint is asked a hand off the surface, or every joint would leave a stain as large as a door; for the rest Cycles does it, point by point, on the processor."""
    T = [p for p in solid if p[4] not in GLASS]
    V = np.concatenate([p[1] for p in T] + [np.array([[-9, -9, 0], [9, -9, 0], [9, 9, 0], [-9, 9, 0.0]])])
    o = 0
    F = []
    for p in T:
        F += (p[2] + o).tolist()
        o += len(p[1])
    F += [[o, o + 1, o + 2], [o, o + 2, o + 3]]
    out = [np.ones(len(p[1])) for p in parts]
    tree = None
    for k, p in enumerate(parts):
        if p[4] != "paint":
            continue
        tree = tree or BVHTree.FromPolygons(V.tolist(), F)
        g = (1 + 5**0.5) / 2
        rays = 14
        i = np.arange(rays) + 0.5
        ph = 2 * np.pi * i / g
        r = np.sqrt(i / rays)
        D = np.stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(1 - i / rays)], 1)
        N = np.zeros_like(p[1])
        np.add.at(N, p[2].ravel(), p[3])
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        used = np.unique(p[2])
        _, first, back = np.unique(
            np.round(np.concatenate([p[1][used] / 0.01, N[used] * 3], 1)).astype(int), axis=0, return_index=True, return_inverse=True
        )
        got = np.ones(len(first))
        at = used[first]
        n = N[at]
        t = np.cross(n, np.where(np.abs(n[:, 2:]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]]))
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        W = np.einsum("rk,nkj->nrj", D, np.stack([t, np.cross(n, t), n], 1)).tolist()
        Q = (p[1][at] + n * 0.02).tolist()
        for m, (q, ws) in enumerate(zip(Q, W)):
            q = Vector(q)
            got[m] = sum(1 if (h := tree.ray_cast(q, Vector(w), 0.7)[3]) is None else (h / 0.7) ** 1.5 for w in ws) / rays
        out[k][used] = got[back.ravel()]
    me = bpy.data.meshes.new("shade")
    me.from_pydata(V.tolist(), [], F)
    a = me.color_attributes.new("ao", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = a
    me.uv_layers.new(name="u")
    o = bpy.data.objects.new("shade", me)
    S = bpy.context.scene
    S.collection.objects.link(o)
    me.materials.append(bpy.data.materials.new("m"))
    bpy.ops.preferences.addon_enable(module="cycles")
    S.render.engine = "CYCLES"
    S.cycles.device = "CPU"
    S.cycles.samples = samples
    S.world = S.world or bpy.data.worlds.new("w")
    S.world.light_settings.distance = 0.45
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    q = np.empty(len(V) * 4, np.float32)
    a = me.color_attributes["ao"]
    a.data.foreach_get("color", q)
    q = q.reshape(-1, 4)[:, 0]
    bpy.data.objects.remove(o)
    at = {}
    n = 0
    for p in T:
        at[id(p)] = q[n : n + len(p[1])]
        n += len(p[1])
    for k, p in enumerate(parts):
        if p[4] not in GLASS and p[4] != "paint" and p[4] not in PLAIN and id(p) in at:
            out[k] = np.clip(at[id(p)], 0, 1)
    return out


def dye(p, ao):
    """The colour of each point: what it is made of, how dark it is there, what the road has thrown at it."""
    col = np.array(PLAIN[p[4]][0] if p[4] in PLAIN else look(p[4])[0])
    n = len(p[1])
    if p[4] == "paint":
        return np.repeat((0.8 * (0.35 + 0.65 * ao))[:, None], 3, 1)
    if p[4] in PLAIN:
        return np.ones((n, 3))
    C = np.repeat(col[None], n, 0)
    if p[4] in ("plastic_black", "plastic_grey", "rubber", "rim_silver", "rim_white", "trim_dark"):
        z = p[1][:, 2] + (0.3 if p[0] in ("tyre",) or "tire" in p[0] else 0)
        d = np.clip((0.42 - z) / 0.34, 0, 1) * 0.08
        C = C * (1 - d[:, None]) + DUST * d[:, None]
    return C * (0.18 + 0.82 * ao[:, None])


def guard(name, body, wheel, wheels_at, R):
    """From the side a wheel is whole: nothing of the car passes in front of it. And it stands on the ground."""
    foot = min(p[1][:, 2].min() for p in wheel) + R
    if abs(foot) > 0.012:
        raise SystemExit(f"GUARD {name}: the wheels stop {foot:.3f} m from the ground")
    T = [(p[1], p[2], p[0], p[4]) for p in body if p[4] not in ("underbody",)]
    V = np.concatenate([t[0] for t in T])
    F = []
    who = []
    o = 0
    for v, f, n, w in T:
        F += (f + o).tolist()
        who += [f"{n} ({w})"] * len(f)
        o += len(v)
    tree = BVHTree.FromPolygons(V.tolist(), F)
    bad = {}
    for w, (x, y) in wheels_at.items():
        s = math.copysign(1, x)
        for a in np.linspace(-0.8, 0.8, 9):
            for z in np.linspace(0.03, R * 1.05, 7):
                if math.hypot(a * R, z - R) > R * 0.93:
                    continue
                h = tree.ray_cast(Vector((x + s * 0.6, y + a * R, z)), Vector((-s, 0, 0)), 0.6 - 0.02)
                if h[0] is not None:
                    bad[f"{w}: {who[h[2]]}"] = bad.get(f"{w}: {who[h[2]]}", 0) + 1
    if bad:
        raise SystemExit(f"GUARD {name}: something passes in front of a wheel {bad}")
    print("GUARD", name, "wheels are whole")


def mesh(name, parts, colours):
    """One mesh, one material slot for each kind of thing."""
    slot = lambda w: w if w in PLAIN else "atlas"
    names = sorted({slot(p[4]) for p in parts}, key=lambda n: (n != "atlas", n != "paint", n))
    V, F, N, C, U, M = [], [], [], [], [], []
    o = 0
    for p, c in zip(parts, colours):
        V.append(p[1])
        F.append(p[2] + o)
        N.append(p[3])
        C.append(c)
        o += len(p[1])
        u = spot(p[4] if p[4] in SWATCH else "blank")
        U.append(np.tile(u, (len(p[2]) * 3, 1)))
        M.append(np.full(len(p[2]), names.index(slot(p[4]))))
    V, F, N, C, U, M = (np.concatenate(q) for q in (V, F, N, C, U, M))
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.ravel())
    me.polygons.foreach_set("material_index", M)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    a = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).ravel())
    me.color_attributes.active_color = a
    me.normals_split_custom_set(N.tolist())
    for n in names:
        me.materials.append(matter(n))
    return me


SHEETS = {}


def sheet():
    if SHEETS:
        return SHEETS["c"], SHEETS["o"]
    for k in "co":
        i = bpy.data.images.new("swatch_" + k, 256, 64, is_data=k == "o")
        px = np.ones((64, 256, 4), np.float32)
        for j, n in enumerate(SWATCH):
            if k == "o":
                _, m, r = look(n)
                y = 64 - 16 * (j // 16 + 1)
                px[y : y + 16, (j % 16) * 16 : (j % 16 + 1) * 16, :3] = (1, r, m)
        i.pixels.foreach_set(px.ravel())
        i.pack()
        SHEETS[k] = i
    return SHEETS["c"], SHEETS["o"]


def matter(n):
    if n in bpy.data.materials:
        return bpy.data.materials[n]
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if n == "atlas":
        c, o = sheet()
        tc, to = (nt.nodes.new("ShaderNodeTexImage") for _ in range(2))
        tc.image, to.image = c, o
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tc.outputs[0], b.inputs["Base Color"])
        nt.links.new(to.outputs[0], sep.inputs[0])
        nt.links.new(sep.outputs[1], b.inputs["Roughness"])
        nt.links.new(sep.outputs[2], b.inputs["Metallic"])
    else:
        col, me, r, al = PLAIN[n]
        b.inputs["Base Color"].default_value = (*((1, 1, 1) if n == "paint" else col), 1)
        b.inputs["Metallic"].default_value = me
        b.inputs["Roughness"].default_value = r
        b.inputs["Alpha"].default_value = al
        if al < 1:
            m.surface_render_method = "BLENDED"
        if n == "paint":
            b.inputs["Coat Weight"].default_value = 1
    return m


def export(path, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_image_format="WEBP",
        export_image_quality=100,
        export_animations=False,
        export_lights=False,
        export_cameras=False,
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
    )


def main():
    t0 = time.time()
    a = sys.argv[sys.argv.index("--") + 1 :]
    name = a[0]
    opt = lambda k: a[a.index(k) + 1]
    out = os.path.abspath(opt("--out"))
    os.makedirs(out, exist_ok=True)
    c, body, wheel, at, R, axle, track = build(name, opt("--src"))
    guard(name, body, wheel, at, R)
    body = bands(body, c["bands"]) if c.get("bands") else body
    under = tidy(body, at, R, axle, track) + backs(body) + (cabin(body) + wipers(body) if c.get("cabin") else [])
    lamps, bowls = bulbs(body)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene.collection
    meta = dict(R=round(R, 4), track=round(track, 4), axle=round(axle, 4), half=c["length"] / 2)
    mirrored = lambda x: 0 if x > 0 else math.pi

    def placed(p, x, y):
        s = 1 if x > 0 else -1
        return [p[0], p[1] * [s, s, 1] + [x, y, R], p[2], p[3] * [s, s, 1], p[4]]

    set_ = [placed(p, *q) for q in at.values() for p in wheel]
    parts = body + under + lamps + [q for q, _ in bowls]
    ao = shade(parts, parts + set_)
    colours = [dye(p, o) for p, o in zip(parts, ao)]
    dark = {id(p): o for p, o in zip(parts, ao)}
    for (q, k), i in zip(bowls, range(len(parts) - len(bowls), len(parts))):
        colours[i][:, :3] *= k[:, None]
    wc = [dye(p, o) for p, o in zip(wheel, shade(wheel, wheel))]
    col = np.concatenate([p[1] for p in body if p[4] == "paint"])
    meta.update(
        low=col.min(0).round(3).tolist(),
        high=col.max(0).round(3).tolist(),
        glass={
            w: np.concatenate([p[1] for p in body if p[4] == w]).min(0).round(3).tolist()
            + np.concatenate([p[1] for p in body if p[4] == w]).max(0).round(3).tolist()
            for w in {p[4] for p in body if p[4] in PLAIN}
        },
        lamps=[p[1][0].round(3).tolist() for p in lamps],
    )
    # the windscreen is clear, the windows at the sides are not: whichever pane looks ahead. It is asked of every triangle, some cars have all their glass in one piece
    glass = [(i, p) for i, p in enumerate(parts) if p[4] == "glass_side"]
    extra, ec = [], []
    for i, p in glass:
        n = np.cross(p[1][p[2][:, 1]] - p[1][p[2][:, 0]], p[1][p[2][:, 2]] - p[1][p[2][:, 0]])
        m = p[1][p[2]].mean(1)
        f = (np.abs(n[:, 1]) + np.abs(n[:, 2]) > np.abs(n[:, 0]) * 1.2) & (m[:, 1] < -0.15)
        if f.any():
            N3 = p[3].reshape(-1, 3, 3)
            extra.append(["screen", p[1], p[2][f], N3[f].reshape(-1, 3), "glass_clear"])
            ec.append(colours[i])
            p[2], p[3] = p[2][~f], N3[~f].reshape(-1, 3)
    parts, colours = map(list, zip(*[(p, k) for p, k in zip(parts + extra, colours + ec) if len(p[2])]))
    root = bpy.data.objects.new("root", None)
    S.objects.link(root)
    b = bpy.data.objects.new("body", mesh("body", parts, colours))
    S.objects.link(b)
    b.parent = root
    wm = mesh("wheel", wheel, wc)
    near = [root, b]
    for w, (x, y) in at.items():
        o = bpy.data.objects.new("wheel_" + w, wm)
        S.objects.link(o)
        o.parent = root
        o.location = (x, y, R)
        o.rotation_euler = (0, 0, mirrored(x))
        near.append(o)
    export(os.path.join(out, name + "_0.glb"), near)
    n0 = sum(len(p[2]) for p in parts) + 4 * sum(len(p[2]) for p in wheel)
    # from across the road there is no cabin: glass is a dark mirror there. Lenses are painted plastic
    light = dark
    far, fc = [], []
    swap = {
        "glass_red": "light_tail",
        "glass_orange": "lens_orange",
        "glass_clear": "lamp_white",
        "light_head": None,
        "reflector": None,
        "mirror": "chrome",
        "seat": None,
        "cloth": None,
        "trim_light": None,
    }
    for p, k in list(zip(parts, colours)) + [(q, None) for q in set_]:
        inside = p[4] in ("seat", "cloth", "trim_dark", "trim_light") or p[0] in ("bulb", "back", "bowl")
        if inside:
            continue
        w = "glass_side" if p[0] == "screen" else swap.get(p[4], p[4])
        if w is None:
            continue
        o = light.get(id(p))
        f, n = p[2], p[3]
        if o is not None and w not in ("paint", "glass_side"):
            seen = o[f].max(1) > 0.2
            f, n = f[seen], n.reshape(-1, 3, 3)[seen].reshape(-1, 3)
        if not len(f):
            continue
        q = [p[0], p[1], f, n, w]
        far.append(q)
        fc.append(k if k is not None and w == p[4] else dye(q, np.ones(len(q[1])) * 0.8))
    for o in near[1:]:
        S.objects.unlink(o)
    f = bpy.data.objects.new("body", mesh("far", far, fc))
    S.objects.link(f)
    f.parent = root
    f.name = "body"
    export(os.path.join(out, name + "_1.glb"), [root, f])
    json.dump(meta, open(os.path.join(out, name + ".json"), "w"))
    print("TRIS", name, n0, sum(len(p[2]) for p in far), round(time.time() - t0), "s", json.dumps(meta))


main()
