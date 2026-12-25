// Everything that stands: walls, cornices, roof tiles, gates and pipes, windows, and the city far away. One shader.
import { DoubleSide, Vector3 } from "three/webgpu";
import * as TSL from "three/tsl";
import { FLAT, GREY, knob, slot } from "../../core/family.ts";
import { grain } from "../../core/grain.ts";
import { StreetMaterial, isPiece, open, settle, soft, spot, texel } from "./light.ts";
import { mineral } from "./mineral.ts";
import { bump, dice, lay, pixels, type Macro, type Tile } from "./surface.ts";
import { rounded, upright } from "./thin.ts";

const { Fn, If, abs, attribute, cameraPosition, clamp, cos, distance, dot, float, floor, fract, int, max, min, mix, mod, normalViewGeometry, normalWorldGeometry, positionLocal, positionWorld, property, sin, smoothstep, step, uv, varying, vec2, vec3, vec4 } = TSL as any;
type N = any;
/** How much the lamps of streets nobody rides warm the houses far away, in the dead of night. */
export const knobs = { street: TSL.uniform(0.026) as any };
/** Which part of the shader a wall uses. */
export const MINERAL = 0, ROOF = 1, PROP = 2, PANE = 3, FAR = 4;

export interface WallKit { macro: Macro; wet: N; contact: N | null; under: Tile; /** Points at the sun. */ sun: N }
/** The textures of the material that is being drawn. */
export const tileOf = (k: "a" | "b"): Tile => ({ c: slot((l) => l[k]?.c, GREY), n: slot((l) => l[k]?.n, FLAT), size: knob(1, (l) => l[k]?.size), rough: knob(new Vector3(1, 0, 0), (l) => l[k]?.rough) });

export function wallGraph(kit: WallKit): () => StreetMaterial {
  const { macro } = kit, kind = knob(0, (l) => l.kind), base = tileOf("a"), cut = knob(0, (l) => l.cut), nightly = knob(0, (l) => (l.light?.night ? (l.light.sky < 0.1 ? 2 : 1) : 0));
  const mask = varying(attribute("_mask", "vec4")) as N, tint = attribute("color", "vec4") as N, paint = varying(tint.rgb.pow(2.2)) as N, age = varying(tint.a) as N, p = varying(uv()) as N, w = positionWorld as N;
  const rough = property("float", "WallRough") as N, metal = property("float", "WallMetal") as N, normal = property("vec3", "WallNormal") as N, glow = property("vec3", "WallGlow") as N;

  const colour = Fn(() => {
    const col = vec3(0.5).toVar(), shy = float(0).toVar(); rough.assign(1); metal.assign(0); normal.assign(normalViewGeometry); glow.assign(vec3(0));
    /** Rain on a porous wall: darker, then a little shiny. `low` is 1 in the hollows. */
    const soak = (low: N) => { const damp = smoothstep(0, 0.35, kit.wet.mul(1.5).sub(low.oneMinus().mul(0.6))).toVar(); col.mulAssign(mix(1, 0.42, damp)); rough.assign(mix(rough, rough.mul(0.35).add(0.08), damp)); };
    /** How far up from the street the wall has drunk: two spans here, four there, and never a line one could draw. */
    const tide = () => { const along = w.x.add(w.z); return smoothstep(0.14, -0.1, w.y.sub(0.58).sub(macro(vec2(along.mul(0.17), 0.37)).r.sub(0.5).mul(1.3)).sub(macro(vec2(along.mul(0.9), w.y.mul(0.5))).b.sub(0.5).mul(0.5))); };
    If(kind.lessThan(MINERAL + 0.5), () => {
      const s = mineral(base, kit.under, macro, p, paint, age, mask);
      col.assign(clamp(s.col, 0.02, 0.85)); rough.assign(clamp(s.rough, 0.3, 1)); normal.assign(bump(s.nrm, p, s.plaster.mul(0.2).add(0.9))); 
      // a wall does not get wet all at once: it drinks from the ground up, under the sills and the cornices water runs in threads, right under the eaves it stays dry. What sticks out takes it on its back
      const threads = smoothstep(0.5, 0.62, macro(p.mul(vec2(0.83, 0.045))).g.add(mask.x.mul(0.15)).add(macro(p.mul(vec2(2.9, 0.11))).b.sub(0.5).mul(0.14))).mul(smoothstep(0.02, 0.5, mask.x.max(mask.z.mul(0.7)))), trim = s.plaster.oneMinus(), lying = smoothstep(0.4, 0.8, normalWorldGeometry.y);
      const drunk = max(max(tide(), threads.mul(0.9)), max(lying, macro(p.mul(0.17)).b.mul(0.5).add(trim.mul(0.26)).add(0.1).mul(mask.z.mul(-0.6).add(1)))).clamp(0, 1).toVar(), much = smoothstep(0, 0.4, kit.wet.mul(1.55).sub(drunk.oneMinus())).mul(drunk).toVar();
      // where it is dark and has long stopped raining, the damp is even: those places were lit for it
      If(nightly.greaterThan(0.5), () => { soak(mask.y.mul(0.4).add(0.35)); }).Else(() => { col.mulAssign(mix(float(1), 0.34, much)); rough.assign(mix(rough, rough.mul(0.36).add(0.12), much)); });
      // kerbs, copings and sills are worn and dusty on top: skimmed by a low sun they catch it here and there, they do not become a neon tube
      const top = smoothstep(0.5, 0.9, normalWorldGeometry.y).mul(kit.wet.mul(1.6).clamp(0, 1).oneMinus()); shy.assign(top.mul(0.88)); rough.assign(max(rough, top.mul(0.86)));
    }).ElseIf(kind.lessThan(ROOF + 0.5), () => {
      const d = lay(base, p, null), a = macro(p.mul(0.06)), b = macro(p.mul(0.4)), lichen = smoothstep(0.55, 0.8, a.r.mul(0.6).add(b.b.mul(0.45)));
      col.assign(mix(d.col.mul(vec3(1.05, 1.35, 1.7)).mul(a.r.mul(0.7).add(0.62)), vec3(0.2, 0.185, 0.13), lichen.mul(0.55))); rough.assign(d.rough); normal.assign(bump(d.n, p, 1.4)); soak(float(0.2));
    }).ElseIf(kind.lessThan(PROP + 0.5), () => {
      // gates, pipes, shutters, pots: paint that chips where hands and rain pass. `cut` is stone instead of metal
      const d = lay(base, p.add(w.xy.mul(0.37)).add(w.z.mul(0.21)), null), at = w.xz.add(w.y.mul(vec2(0.7, 0.4))).toVar(), a = macro(at.mul(0.35)), own = vec3(1).toVar(); If(isPiece, () => { own.assign(texel(int(6))); });
      const fade = macro(at.mul(0.12)), ground = paint.mul(mix(vec3(1), own, mask.z)).mul(fade.r.sub(0.5).mul(0.35).add(1)), dirt = smoothstep(0.35, 1.05, a.r.mul(0.6).add(mask.w.mul(0.5)).add(a.g.mul(0.2))), fine = macro(p.mul(1.1).add(w.y.mul(0.13)));
      const chip = smoothstep(0.78, 0.84, fine.b.mul(0.5).add(a.r.mul(0.42))).mul(smoothstep(0.2, 0.45, mask.w)).mul(mask.z).mul(smoothstep(0.9, 0.8, mask.x)), bare = mix(vec3(0.11, 0.06, 0.036), vec3(0.3, 0.27, 0.22), cut);
      col.assign(mix(mix(ground.mul(d.col.g.div(0.42).mul(0.5).add(0.5)), ground.mul(0.45).add(vec3(0.03, 0.022, 0.014)), dirt.mul(0.75)), bare, chip)); rough.assign(clamp(mask.x.add(dirt.mul(0.25)), 0.05, 1)); metal.assign(mask.y.mul(dirt.mul(0.6).oneMinus())); normal.assign(bump(d.n, p, cut.mul(0.35).add(0.35))); const slim = rounded(normal, kit.sun); rough.assign(mix(rough, max(rough, 0.9), slim)); shy.assign(slim.mul(0.9)); metal.mulAssign(slim.oneMinus());
      // the slats of a shutter against a low sun are twenty mirrors two pixels tall: from afar what is so finely cut only shines a little, everywhere
      rough.assign(mix(rough, max(rough, 0.92), smoothstep(0.008, 0.028, distance(cameraPosition, w).mul(grain))));
      // a shutter and a door get their share, from the knees down above all
      If(nightly.lessThan(0.5), () => { const much = kit.wet.mul(1.3).clamp(0, 1).mul(tide().mul(0.6).add(0.4)); col.mulAssign(much.mul(-0.42).add(1)); rough.assign(mix(rough, rough.mul(0.5).add(0.1), much)); });
    }).ElseIf(kind.lessThan(PANE + 0.5), () => {
      // a dark room behind a pane that is never quite flat, a curtain in some of them
      const seed = fract(sin(spot.x.mul(12.9898)).mul(43758.5453)).toVar(), a = macro(p.mul(0.23).add(seed)).toVar(), fold = sin(p.x.mul(58).add(seed.mul(20)).add(a.r.mul(6))).mul(0.5).add(0.5), curtain = smoothstep(0.42, 0.44, seed).mul(smoothstep(0.02, 0.05, p.x.sub(seed.sub(0.6).mul(0.7)).abs())).toVar(), room = mix(vec3(0.022, 0.02, 0.018), vec3(0.06, 0.055, 0.048), a.g), down = fract(seed.mul(7.3)).mul(1.3).add(0.5), slat = fract(p.y.div(0.055)), veil = step(seed, 0.24).mul(smoothstep(-0.01, 0.01, p.y.sub(down)));
      col.assign(mix(room, vec3(0.42, 0.39, 0.33).mul(fold.mul(0.35).add(0.6)).mul(/* after sunset a curtain with nobody behind it is only a little less dark than the room */ mix(float(0.5), float(0.17), step(0.5, nightly))), curtain).add(vec3(0.33, 0.32, 0.29).mul(slat.mul(0.45).add(0.55)).mul(veil)).mul(a.b.mul(0.15).add(0.9))); rough.assign(a.g.mul(0.1).add(0.05)); normal.assign(bump(a.rg.sub(0.5).mul(0.03), p));
      // somebody is home: a lamp hangs from the ceiling, the curtain takes its colour. Without a curtain you see in, and the room moves as you pass. Behind a blind (`mask.y`) there is only a glow
      const lamp = vec3(0).toVar(), at = p.sub(vec2(seed.mul(0.7).add(0.2), 1.5)), pool = float(1).div(dot(at, at).mul(1.6).add(1)); If(isPiece, () => { lamp.assign(texel(int(7))); });
      If(lamp.r.greaterThan(0.004), () => { const shop = step(mask.x, 0.055).toVar(); glow.assign(lamp.mul(mix(room_(shop, seed), vec3(fold.mul(0.3).add(0.6).mul(pool.mul(0.5).add(0.5)).mul(0.75)), max(curtain.mul(shop.oneMinus()), mask.y)))); });
    }).Else(() => { city(col); });
    settle(normal, undefined, shy); If(kind.greaterThan(PANE - 0.5).and(kind.lessThan(PANE + 0.5)), () => { open.assign(max(open, 0.35)); });
    return vec4(col, 1);
  });

  /** What is behind a lit pane, found by walking down the ray: ceiling, far wall, floor, and the lamp itself. Shops have shelves. */
  const room_ = (shop: N, seed: N): N => {
    const v = w.sub(cameraPosition).normalize().toVar(), n = normalWorldGeometry, ray = vec3(dot(v, vec3(n.z, 0, n.x.negate())), v.y, max(dot(v, n).negate(), 0.06)).toVar(), high = mix(float(2.2), float(2.95), shop), deep = mix(float(3.1), float(2.3), shop), foot = mix(float(-0.9), float(0.02), shop);
    const wall = deep.div(ray.z).toVar(), flat = step(0, ray.y).mul(high.sub(foot)).add(foot).sub(p.y).div(ray.y.abs().max(1e-3).mul(step(0, ray.y).mul(2).sub(1))).toVar(), t = min(wall, flat).toVar(), hit = vec3(p, 0).add(ray.mul(t)).toVar(), back = step(wall, flat).toVar();
    const taste = fract(seed.mul(23.7)).toVar(), bulb = vec3(seed.sub(0.5).mul(0.8), high.sub(taste.mul(0.55).add(0.22)), deep.mul(0.45)).toVar(), to = bulb.sub(hit), near = float(1).div(dot(to, to).mul(0.5).add(0.72)), m = bulb.sub(vec3(p, 0)), along = dot(m, ray), off = dot(m, m).sub(along.mul(along)), /* in one house out of two the lamp has a shade, or stands where the street does not see it */ seen = smoothstep(taste.mul(0.03).add(0.01), 0.004, off).mul(step(along, t)).mul(step(mix(float(0.5), float(0), shop), taste));
    const paper = mix(vec3(0.8, 0.68, 0.5), vec3(0.56, 0.66, 0.58), step(0.5, fract(seed.mul(11.3)))), frame = smoothstep(0.02, 0.0, max(abs(hit.x.add(seed.mul(1.6)).sub(0.5)).sub(0.32), abs(hit.y.sub(0.95)).sub(0.24))), cupboard = step(hit.x, seed.mul(1.4).sub(0.9)).mul(step(hit.y, 1.05));
    // a shelf every forty centimetres, a jar or a box every twelve
    const g = vec2(hit.x.div(0.125), hit.y.div(0.4)), c = floor(g), f = fract(g), r = dice(c, seed.mul(17)), s = dice(c, seed.mul(5).add(3)), jar = step(abs(f.x.sub(0.5)), r.mul(0.2).add(0.26)).mul(step(f.y, s.mul(0.5).add(0.3))).mul(step(0.12, f.y)), hue = cos(vec3(0, 1.9, 4.1).add(r.mul(6.3))).mul(0.3).add(0.5);
    const shelves = mix(vec3(0.2, 0.13, 0.08), hue.mul(s.mul(0.5).add(0.55)), jar).mul(step(f.y, 0.1).mul(1.4).add(1)), far = mix(mix(mix(paper, vec3(0.12, 0.1, 0.08), frame.mul(0.8)), vec3(0.13, 0.08, 0.05), cupboard.mul(0.85)), shelves, shop), plane = mix(mix(vec3(0.2, 0.13, 0.08), vec3(0.4, 0.38, 0.35), shop), vec3(0.88, 0.84, 0.76), step(0, ray.y));
    return mix(plane, far, back).mul(near).add(vec3(2.1, 1.85, 1.45).mul(seen));
  };

  /** The city in the haze. Openings, shutters, sills, storey lines and stains, each fading into its average before it can flicker. */
  const city = (out: N) => {
    const q = vec2(p.x.div(3), p.y.div(3.15)), c = floor(q).toVar(), f = fract(q).toVar(), rnd = (k: number) => dice(c, age.mul(57).add(k)), aa = max(pixels(q), vec2(0.004)).toVar(), wall_ = mask.x.oneMinus();
    const slit = (x: N, half: N, width: N) => smoothstep(width.mul(-0.7), width.mul(0.7), float(half).sub(abs(x))), box = (cx: N, cy: N, hx: N, hy: N) => slit(f.x.sub(cx), hx, aa.x).mul(slit(f.y.sub(cy), hy, aa.y));
    const what = rnd(1).toVar(), every = mask.w.mul(8).toVar(), tall = step(0.5, every).mul(step(abs(mod(c.x.sub(mask.z.mul(8)).add(0.5), max(every, 1)).sub(0.5)), 0.25)).toVar(), row = dice(vec2(c.x, 3.7), age.mul(57).add(11)).toVar(), free = tall.oneMinus().toVar(), pick = (a: number, b: number) => step(a, row).mul(step(row, b)).mul(free),
      // no two columns of a house are the same room: a stair with its slits, a kitchen with two panes, a bathroom, a loggia cut into the wall
      stair = pick(0, 0.1).toVar(), twin = pick(0.1, 0.3).toVar(), loggia = pick(0.3, 0.44).toVar(), bath = pick(0.86, 1).toVar(), usual = max(tall, stair.add(twin).add(loggia).add(bath).oneMinus()).toVar(), of = (a: number, s: number, w_: number, l: number, b: number) => usual.mul(a).add(stair.mul(s)).add(twin.mul(w_)).add(loggia.mul(l)).add(bath.mul(b));
    const hx = of(0.165, 0.07, 0.27, 0.41, 0.1).toVar(), h = mix(of(0.23, 0.17, 0.23, 0.35, 0.13), float(0.36), tall).toVar(), cy = mix(of(0.56, 0.5, 0.56, 0.53, 0.64), float(0.42), tall).toVar(), hole = box(0.5, cy, hx, h).mul(wall_).mul(step(rnd(8), 0.93).max(tall)).toVar(), /* open, a third, more than half, shut: nobody stops half way by the millimetre */ stop = rnd(2), drop = step(0.34, stop).mul(0.3).add(step(0.58, stop).mul(0.32)).add(step(0.84, stop).mul(0.38)).mul(h.mul(2)), blind = hole.mul(slit(f.y.sub(cy.add(h).sub(drop.mul(0.5))), drop.mul(0.5), aa.y)), wings = box(0.27, cy, 0.075, h).add(box(0.73, cy, 0.075, h)).mul(step(0.55, fract(age.mul(9.1)))).mul(step(0.3, what)).mul(wall_).mul(usual).clamp(0, 1);
    const line = slit(f.y.sub(0.03), 0.028, aa.y).mul(wall_), under = slit(f.y.sub(0.5), 0.5, aa.y).mul(smoothstep(0.1, 0, abs(f.x.sub(0.5)).sub(0.14).max(0))).mul(slit(f.y.sub(cy.sub(h).sub(0.14)), 0.13, aa.y)).mul(wall_), wall = paint.mul(macro(p.mul(vec2(0.011, 0.017))).r.mul(0.4).add(0.8)).mul(macro(p.mul(vec2(0.11, 0.013))).g.mul(0.28).add(0.86)), leaf = mix(vec3(0.045, 0.075, 0.05), vec3(0.13, 0.1, 0.07), step(0.5, fract(age.mul(5.3)))), pane = mix(vec3(0.035, 0.04, 0.045), vec3(0.09, 0.1, 0.11), what);
    const top = slit(f.y.sub(cy.add(h).sub(0.045)), 0.045, aa.y), casing = hole.sub(box(0.5, cy, hx.sub(0.02), h.sub(0.02)).mul(wall_)).clamp(0, 1), rail = max(slit(f.x.sub(0.5), 0.012, aa.x), slit(abs(f.x.sub(0.5)).sub(hx.sub(0.015)), 0.014, aa.x)), sky = mix(pane, vec3(0.2, 0.23, 0.27), smoothstep(-0.3, 0.3, f.y.sub(cy).add(rnd(4).sub(0.5).mul(0.7))).mul(0.55)), ledge = box(0.5, cy.sub(h).sub(0.02), hx.add(0.035), 0.02).mul(wall_), eave = smoothstep(1.6, 0.0, mod(mask.y.mul(32).sub(p.y), 32)).mul(wall_);
    const k = mix(wall, wall.mul(1.12), line).toVar(); k.assign(mix(k, k.mul(0.8), under.mul(0.6))); k.assign(mix(k, leaf.mul(mix(0.75, 1.15, fract(f.y.mul(26)))), wings.mul(0.9))); k.assign(mix(k, mix(sky, vec3(0.34, 0.32, 0.28), rail.mul(0.8)), hole)); k.assign(mix(k, wall.mul(0.3), casing.mul(0.75))); k.assign(mix(k, wall.mul(1.25), ledge)); k.assign(mix(k, mix(leaf.mul(1.3), vec3(0.26, 0.235, 0.19), step(0.45, fract(age.mul(9.1)))).mul(mix(1, fract(f.y.mul(34)).mul(0.5).add(0.7), smoothstep(0.03, 0.012, aa.y))), blind.mul(0.9)));
    // a loggia is a dark room with a parapet; then what people add in sixty years: a blind of another colour, an awning, washing, a box that hums. And the rain, in stripes from the roof down
    k.assign(mix(k, mix(wall.mul(0.34), wall.mul(1.06), slit(f.y.sub(0.29), 0.11, aa.y)), hole.mul(loggia).mul(0.92)));
    k.assign(mix(k, mix(vec3(0.42, 0.4, 0.35), vec3(0.2, 0.1, 0.07), step(0.5, rnd(15))), blind.mul(step(0.62, rnd(14))).mul(loggia.oneMinus()).mul(0.85)));
    const hue = mix(mix(vec3(0.1, 0.2, 0.13), vec3(0.46, 0.2, 0.08), step(0.35, rnd(11))), mix(vec3(0.42, 0.32, 0.14), vec3(0.13, 0.2, 0.28), step(0.85, rnd(11))), step(0.65, rnd(11))), awn = box(0.5, cy.add(h).sub(0.09), hx.add(0.06), 0.1).mul(step(mix(float(0.93), float(0.72), max(tall, loggia)), rnd(10))).mul(wall_).mul(stair.oneMinus());
    k.assign(mix(k, mix(hue, vec3(0.5, 0.47, 0.4), mix(float(0.4), step(0.5, fract(f.x.mul(13))), smoothstep(0.03, 0.01, aa.x))).mul(smoothstep(-0.2, 0.1, f.y.sub(cy.add(h).sub(0.1))).mul(0.5).add(0.6)), awn));
    k.assign(mix(k, mix(vec3(0.55, 0.54, 0.5), mix(vec3(0.16, 0.22, 0.34), vec3(0.4, 0.13, 0.1), rnd(16)), step(0.55, dice(vec2(floor(f.x.mul(9)), c.y), c.x))), box(0.5, cy.sub(h).sub(0.11), hx.add(0.02), 0.075).mul(step(0.92, rnd(12))).mul(wall_).mul(stair.oneMinus())));
    k.assign(mix(k, vec3(0.46, 0.45, 0.42), box(0.88, cy.sub(0.12), 0.07, 0.055).mul(step(0.9, rnd(13))).mul(wall_)));
    k.mulAssign(smoothstep(0.52, 0.78, macro(p.mul(vec2(0.31, 0.021)).add(age.mul(3))).g).mul(wall_).mul(-0.34).add(1));
    k.mulAssign(hole.mul(top).mul(-0.7).add(1).mul(eave.mul(-0.45).add(1))); /* one pane in ten is turned to where the low sun comes back to the street, the others stay dark */ rough.assign(float(0.95).sub(hole.sub(blind).clamp(0, 1).mul(step(0.9, rnd(6))).mul(0.6))); // a balcony keeps in the shade the wall under it
    const under_ = step(0.5, every).mul(tall).mul(smoothstep(0.45, 1, f.y)).mul(slit(f.x.sub(0.5), 0.45, aa.x)).mul(wall_); k.mulAssign(under_.mul(-0.5).add(1));
    // old tiles: patches mended in other years, soot, moss. Too far to count them, near enough to see they are not one colour
    const lid = smoothstep(0.5, 0.8, normalWorldGeometry.y).mul(mask.x).toVar(), years = macro(p.mul(0.043)).toVar(), days = macro(p.mul(0.17)); k.assign(mix(k, mix(k.mul(vec3(1.12, 1, 0.9)), k.mul(vec3(0.62, 0.68, 0.7)), smoothstep(0.35, 0.68, years.r)).mul(days.g.mul(0.9).add(0.55)), lid));
    // when the lamps are on, somebody is awake here and there; in the dead of night the houses are only shapes
    const deep = step(1.5, nightly), on = step(0.5, nightly); out.assign(k.mul(mix(float(1), mix(float(0.5), float(0.2), deep), on)));
    // four kinds of evening: a candle-coloured shade, a plain bulb, a white kitchen, and one in ten the blue of a television. A lamp never fills its window: it hangs on one side, and a curtain or the frame cuts it
    const sort = rnd(5).toVar(), dead = mix(mix(vec3(1, 0.3, 0.055), vec3(1, 0.46, 0.13), step(0.3, sort)), mix(vec3(1, 0.66, 0.32), vec3(0.42, 0.62, 1), step(0.9, sort)), step(0.62, sort)), bulb = mix(mix(vec3(1, 0.46, 0.15), vec3(1, 0.7, 0.4), sort), dead, deep);
    const inside = mix(float(1), smoothstep(0.34, 0.0, abs(f.x.sub(rnd(11).mul(0.24).add(0.38))).add(abs(f.y.sub(cy).sub(0.12)).mul(0.5))).mul(0.85).add(0.15).mul(rail.mul(-0.8).add(1)), deep), up = smoothstep(2.2, 2.9, w.y).mul(deep).add(on.sub(deep));
    const lit = bulb.mul(hole.sub(blind).clamp(0, 1)).mul(awn.oneMinus()).mul(inside).mul(up).mul(step(mix(float(0.66), float(0.87), deep), rnd(7))).mul(rnd(9).mul(mix(float(0.45), float(0.55), deep)).add(mix(float(0.12), float(0.1), deep)));
    // the lamps of the streets down there are not drawn, what they do to a front is: it is brighter near the ground, one house stands by a lamp and the next in the dark
    const below = mod(mask.y.mul(32).sub(p.y), 32).mul(wall_), near = smoothstep(0.36, 0.66, macro(w.xz.mul(0.013)).g), street = k.mul(vec3(1, 0.56, 0.24)).mul(below.div(12).clamp(0, 1).pow(2.4).mul(near.mul(0.93).add(0.07)).mul(1.6).add(0.05).mul(wall_)).mul(knobs.street).mul(deep);
    glow.assign(lit.add(street).mul(on));
  };

  const nodes = { colorNode: colour(), roughnessNode: rough, metalnessNode: metal, normalNode: normal, emissiveNode: glow, lightMapNode: soft, aoNode: kit.contact, positionNode: upright, castShadowPositionNode: positionLocal };
  return () => { const m = new StreetMaterial(); Object.assign(m, nodes, { shadowSide: DoubleSide, vertexColors: false }); return m; };
}
