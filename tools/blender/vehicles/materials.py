"""Materials by name. Base colours are linear albedo."""
import bpy

#            base colour                 metal rough  extra
TABLE = {
    "paint":          ((.128, .131, .137), .60, .34, dict(coat=1.0)),
    "paint_tweet":    ((.020, .020, .021), .0, .28, dict(coat=1.0)),
    "plastic_black":  ((.030, .030, .031), 0, .55, {}),
    "plastic_gloss":  ((.022, .022, .023), 0, .16, {}),
    "plastic_grey":   ((.105, .108, .112), 0, .42, {}),
    "rubber":         ((.026, .026, .026), 0, .78, {}),
    "seat":           ((.028, .027, .027), 0, .52, {}),
    "thread":         ((.24, .235, .225), 0, .8, {}),
    "metal_cast":     ((.52, .52, .51), 1, .46, {}),
    "metal_dark":     ((.030, .030, .031), .0, .38, {}),
    "metal_brushed":  ((.60, .60, .59), 1, .30, {}),
    "metal_disc":     ((.55, .54, .53), 1, .27, {}),
    "metal_heat":     ((.055, .052, .050), .4, .5, {}),
    "chrome":         ((.80, .80, .80), 1, .07, {}),
    "rim":            ((.022, .022, .023), 0, .25, {}),
    "rim_silver":     ((.50, .51, .52), .7, .34, {}),
    "mirror":         ((.85, .86, .86), 1, .02, {}),
    "glass_clear":    ((.40, .42, .43), 0, .04, dict(alpha=.10)),
    "glass_red":      ((.42, .006, .008), 0, .06, dict(alpha=.42)),
    "glass_orange":   ((.70, .20, .012), 0, .10, dict(alpha=.85)),
    "glass_dash":     ((.02, .02, .02), 0, .03, dict(alpha=.12)),
    "reflector":      ((.80, .80, .80), 1, .10, {}),
    "reflector_red":  ((.55, .012, .014), .3, .18, {}),
    "reflector_orange": ((.75, .22, .015), .3, .22, {}),
    "light_tail":     ((.60, .02, .02), 0, .4, {}),
    "light_brake":    ((.60, .02, .02), 0, .4, {}),
    "light_turn_l":   ((.80, .30, .03), 0, .3, {}),
    "light_turn_r":   ((.80, .30, .03), 0, .3, {}),
    "light_head":     ((.80, .80, .78), 0, .25, {}),
    "light_plate":    ((.80, .80, .75), 0, .4, {}),
    "emissive_dash":  ((.10, .13, .12), 0, .35, {}),
    "plate":          ((.72, .72, .70), 0, .45, {}),
    "plate_blue":     ((.020, .070, .36), 0, .45, {}),
    "black_hole":     ((.004, .004, .004), 0, .9, {}),
    "dash_marks":     ((.02, .02, .02), 0, .5, {}),
    "needle":         ((.70, .03, .02), 0, .4, {}),
    "tell_turn":      ((.02, .30, .06), 0, .3, {}),
    "tell_beam":      ((.02, .10, .50), 0, .3, {}),
    "light_turn":     ((.80, .30, .03), 0, .3, {}),
    "light_high":     ((.80, .80, .78), 0, .25, {}),
    "light_position": ((.85, .88, .90), 0, .3, {}),
    "wire":           ((.022, .022, .022), 0, .6, {}),
}


def apply(gloss_paint=None):
    for m in bpy.data.materials:
        key = m.name.split(".")[0]
        if key not in TABLE:
            continue
        c, me, ro, ex = TABLE[key]
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*(gloss_paint if key == "paint" and gloss_paint else c), 1)
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = me, ro
        if ex.get("coat"):
            b.inputs["Coat Weight"].default_value = ex["coat"]; b.inputs["Coat Roughness"].default_value = .03
        if ex.get("alpha"):
            b.inputs["Alpha"].default_value = ex["alpha"]; m.surface_render_method = "BLENDED"
        m.use_backface_culling = not ex.get("alpha")
        m.diffuse_color = (*c, 1)
