"""Cut the clothes on the body standing with straight arms and open legs, ready for the simulation."""

import sys, os, json

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import fk, scene, patterns, shoes

open_blend("01_body")
rig, body = obj("rig"), obj("body")
sk = fk.Skeleton(rig)
fk.fitting_pose(sk).apply()
names = deform_bones(rig)
vg = body.vertex_groups["body"].index
inside = np.array([any(g.group == vg for g in v.groups) for v in body.data.vertices])
pts = coords(body, evaluated=True) if len(coords(body, evaluated=True)) == len(inside) else None
if pts is None:  # the mask modifier drops the helpers: skin by hand instead
    w = weights_array(body, names)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    pts = skin(coords(body), w, bone_matrices(rig, names))
dom, _ = patterns.dominant(body, names)
dom[~inside] = "-"
faces = [tuple(p.vertices) for p in body.data.polygons if all(inside[list(p.vertices)])]
J = {n: np.array(rig.pose.bones[n].matrix.translation) for n in names}
leg = pts[np.isin(dom, ["pelvis", "thigh_l", "thigh_r"]) & (np.abs(pts[:, 0]) < 0.012)]
J["crotch_z"] = leg[:, 2].min()
J["split_z"] = J["crotch_z"] + 0.075
J["waist_z"] = J["thigh_l"][2] + 0.085
J["hem_z"] = J["thigh_l"][2] - 0.060 + float(opt("short", 0))  # who sits wears it higher: the lap pushes the band up to the waist
arm_low = pts[np.isin(dom, ["spine_03", "spine_02"])]
J["underarm_z"] = J["upperarm_l"][2] - 0.125
J["neck_z"], J["neck_y"], J["neck_half"] = J["neck_01"][2] + 0.002, J["neck_01"][1] + 0.022, 0.078
J["shoulder_tip"] = np.array([J["upperarm_l"][0] - 0.008, J["upperarm_l"][1] + 0.004, J["upperarm_l"][2] + 0.052])
J["panel_h"] = J["shoulder_tip"][2] - J["underarm_z"] + 0.035
print({k: np.round(v, 3).tolist() for k, v in J.items() if not k.startswith(("index", "ring", "middle", "pinky", "thumb"))})
cell = float(opt("cell", 0.0095))
o1, i1 = patterns.jeans(pts, faces, dom, J, cell)
o2, i2 = patterns.polo(pts, faces, dom, J, float(opt("knit", 0.0085)), coords(o1))
print("JEANS", len(o1.data.vertices), "POLO", len(o2.data.vertices))


def plain(x):
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [plain(v) for v in x]
    return x.item() if hasattr(x, "item") else x


json.dump(dict(jeans=plain(i1), polo=plain(i2)), open(os.path.join(BLEND, "patterns.json"), "w"))
# The body without its construction helpers, still skinned: this is what the cloth falls on.
activate(body)
if body.data.shape_keys:
    bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
for m in [m for m in body.modifiers if m.type == "MASK"]:
    body.modifiers.remove(m)
import bmesh

bm = bmesh.new()
bm.from_mesh(body.data)
bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not inside[v.index]], context="VERTS")
bm.to_mesh(body.data)
bm.free()
for s, sg in (("l", 1), ("r", -1)):
    a = shoes.make("shoe_" + s, s, (sg * 0.2035, 0, 0))
    a.vertex_groups.new(name="foot_" + s).add(range(len(a.data.vertices)), 1, "REPLACE")
    a.parent = rig
    m = a.modifiers.new("rig", "ARMATURE")
    m.object = rig
save_blend("02_patterns")
if opt("look"):
    for o, c in ((o1, (0.35, 0.45, 0.6)), (o2, (0.05, 0.06, 0.12)), (body, (0.6, 0.45, 0.38))):
        o.data.materials.clear()
        o.data.materials.append(scene.material("t_" + o.name, c, 0.7))
    for o in (o1, o2):
        w = o.modifiers.new("w", "WIREFRAME")
        w.thickness = 0.0012
        w.use_replace = False
    scene.light("day")
    scene.render(["fronts", "back", "side", "q3"], os.path.join(PICS, "patterns"), px=(620, 900), engine="BLENDER_EEVEE_NEXT")
