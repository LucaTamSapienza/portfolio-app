// Everything that stands: walls, cornices, roof tiles, gates and pipes, windows, and the city far away. One shader.
import { DoubleSide, Vector3 } from "three/webgpu";
import * as TSL from "three/tsl";
import { FLAT, GREY, knob, slot } from "../../core/family.ts";
import { StreetMaterial, isPiece, open, settle, soft, spot, texel } from "./light.ts";
import { mineral } from "./mineral.ts";
import { bump, dice, lay, pixels, type Macro, type Tile } from "./surface.ts";

const { Fn, If, abs, attribute, clamp, dot, float, floor, fract, int, max, mix, mod, normalViewGeometry, positionWorld, property, sin, smoothstep, step, uv, varying, vec2, vec3, vec4 } = TSL as any;
type N = any;
/** Which part of the shader a wall uses. */
export const MINERAL = 0, ROOF = 1, PROP = 2, PANE = 3, FAR = 4;

export interface WallKit { macro: Macro; wet: N; contact: N | null; under: Tile }
/** The textures of the material that is being drawn. */
export const tileOf = (k: "a" | "b"): Tile => ({ c: slot((l) => l[k]?.c, GREY), n: slot((l) => l[k]?.n, FLAT), size: knob(1, (l) => l[k]?.size), rough: knob(new Vector3(1, 0, 0), (l) => l[k]?.rough) });

export function wallGraph(kit: WallKit): () => StreetMaterial {
  const { macro } = kit, kind = knob(0, (l) => l.kind), base = tileOf("a"), cut = knob(0, (l) => l.cut), nightly = knob(0, (l) => (l.light?.night ? (l.light.sky < 0.1 ? 2 : 1) : 0));
  const mask = varying(attribute("_mask", "vec4")) as N, tint = attribute("color", "vec4") as N, paint = varying(tint.rgb.pow(2.2)) as N, age = varying(tint.a) as N, p = varying(uv()) as N, w = positionWorld as N;
  const rough = property("float", "WallRough") as N, metal = property("float", "WallMetal") as N, normal = property("vec3", "WallNormal") as N, glow = property("vec3", "WallGlow") as N;

  const colour = Fn(() => {
    const col = vec3(0.5).toVar(); rough.assign(1); metal.assign(0); normal.assign(normalViewGeometry); glow.assign(vec3(0));
    /** Rain on a porous wall: darker, then a little shiny. `low` is 1 in the hollows. */
    const soak = (low: N) => { const damp = smoothstep(0, 0.35, kit.wet.mul(1.5).sub(low.oneMinus().mul(0.6))).toVar(); col.mulAssign(mix(1, 0.42, damp)); rough.assign(mix(rough, rough.mul(0.35).add(0.08), damp)); };
    If(kind.lessThan(MINERAL + 0.5), () => {
      const s = mineral(base, kit.under, macro, p, paint, age, mask);
      col.assign(clamp(s.col, 0.02, 0.85)); rough.assign(clamp(s.rough, 0.3, 1)); normal.assign(bump(s.nrm, p, s.plaster.mul(0.2).add(0.9))); soak(mask.y.mul(0.4).add(0.35));
    }).ElseIf(kind.lessThan(ROOF + 0.5), () => {
      const d = lay(base, p, null), a = macro(p.mul(0.06)), b = macro(p.mul(0.4)), lichen = smoothstep(0.55, 0.8, a.r.mul(0.6).add(b.b.mul(0.45)));
      col.assign(mix(d.col.mul(vec3(1.05, 1.35, 1.7)).mul(a.r.mul(0.7).add(0.62)), vec3(0.2, 0.185, 0.13), lichen.mul(0.55))); rough.assign(d.rough); normal.assign(bump(d.n, p, 1.4)); soak(float(0.2));
    }).ElseIf(kind.lessThan(PROP + 0.5), () => {
      // gates, pipes, shutters, pots: paint that chips where hands and rain pass. `cut` is stone instead of metal
      const d = lay(base, p.add(w.xy.mul(0.37)).add(w.z.mul(0.21)), null), at = w.xz.add(w.y.mul(vec2(0.7, 0.4))).toVar(), a = macro(at.mul(0.35)), own = vec3(1).toVar(); If(isPiece, () => { own.assign(texel(int(6))); });
      const fade = macro(at.mul(0.12)), ground = paint.mul(mix(vec3(1), own, mask.z)).mul(fade.r.sub(0.5).mul(0.35).add(1)), dirt = smoothstep(0.35, 1.05, a.r.mul(0.6).add(mask.w.mul(0.5)).add(a.g.mul(0.2))), fine = macro(p.mul(1.1).add(w.y.mul(0.13)));
      const chip = smoothstep(0.78, 0.84, fine.b.mul(0.5).add(a.r.mul(0.42))).mul(smoothstep(0.2, 0.45, mask.w)).mul(mask.z).mul(smoothstep(0.9, 0.8, mask.x)), bare = mix(vec3(0.11, 0.06, 0.036), vec3(0.3, 0.27, 0.22), cut);
      col.assign(mix(mix(ground.mul(d.col.g.div(0.42).mul(0.5).add(0.5)), ground.mul(0.45).add(vec3(0.03, 0.022, 0.014)), dirt.mul(0.75)), bare, chip)); rough.assign(clamp(mask.x.add(dirt.mul(0.25)), 0.05, 1)); metal.assign(mask.y.mul(dirt.mul(0.6).oneMinus())); normal.assign(bump(d.n, p, cut.mul(0.35).add(0.35)));
    }).ElseIf(kind.lessThan(PANE + 0.5), () => {
      // a dark room behind a pane that is never quite flat, a curtain in some of them
      const seed = fract(sin(spot.x.mul(12.9898)).mul(43758.5453)).toVar(), a = macro(p.mul(0.23).add(seed)).toVar(), fold = sin(p.x.mul(58).add(seed.mul(20)).add(a.r.mul(6))).mul(0.5).add(0.5), curtain = smoothstep(0.42, 0.44, seed).mul(smoothstep(0.02, 0.05, p.x.sub(seed.sub(0.6).mul(0.7)).abs())).toVar(), room = mix(vec3(0.022, 0.02, 0.018), vec3(0.06, 0.055, 0.048), a.g), down = fract(seed.mul(7.3)).mul(1.3).add(0.5), slat = fract(p.y.div(0.055)), veil = step(seed, 0.24).mul(smoothstep(-0.01, 0.01, p.y.sub(down)));
      col.assign(mix(room, vec3(0.42, 0.39, 0.33).mul(fold.mul(0.35).add(0.6)).mul(0.5), curtain).add(vec3(0.33, 0.32, 0.29).mul(slat.mul(0.45).add(0.55)).mul(veil)).mul(a.b.mul(0.15).add(0.9))); rough.assign(a.g.mul(0.1).add(0.05)); normal.assign(bump(a.rg.sub(0.5).mul(0.03), p));
      // somebody is home: a lamp hangs near the ceiling, the curtain takes its colour
      const lamp = vec3(0).toVar(), at = p.sub(vec2(seed.mul(0.7).add(0.2), 1.5)), pool = float(1).div(dot(at, at).mul(1.6).add(1)), far = macro(p.mul(vec2(0.31, 0.17)).add(seed.mul(3))); If(isPiece, () => { lamp.assign(texel(int(7))); });
      glow.assign(lamp.mul(mix(pool.mul(far.r.mul(0.9).add(0.45)).mul(smoothstep(0.1, 0.9, p.y).mul(0.6).add(0.4)), fold.mul(0.3).add(0.6).mul(pool.mul(0.5).add(0.5)), curtain)));
    }).Else(() => { city(col); });
    settle(normal); If(kind.greaterThan(PANE - 0.5).and(kind.lessThan(PANE + 0.5)), () => { open.assign(max(open, 0.35)); });
    return vec4(col, 1);
  });

  /** The city in the haze. Openings, shutters, sills, storey lines and stains, each fading into its average before it can flicker. */
  const city = (out: N) => {
    const q = vec2(p.x.div(3), p.y.div(3.15)), c = floor(q).toVar(), f = fract(q).toVar(), rnd = (k: number) => dice(c, age.mul(57).add(k)), aa = max(pixels(q), vec2(0.004)).toVar(), wall_ = mask.x.oneMinus();
    const slit = (x: N, half: N, width: N) => smoothstep(width.mul(-0.7), width.mul(0.7), float(half).sub(abs(x))), box = (cx: N, cy: N, hx: N, hy: N) => slit(f.x.sub(cx), hx, aa.x).mul(slit(f.y.sub(cy), hy, aa.y));
    const what = rnd(1).toVar(), tall = step(0.72, fract(sin(c.x.mul(7.7).add(age.mul(31))).mul(917.3))), h = mix(float(0.23), float(0.36), tall).toVar(), cy = mix(float(0.56), float(0.42), tall).toVar(), hole = box(0.5, cy, 0.165, h).mul(wall_).toVar(), drop = rnd(2).mul(h.mul(2)), blind = hole.mul(slit(f.y.sub(cy.add(h).sub(drop.mul(0.5))), drop.mul(0.5), aa.y)), wings = box(0.27, cy, 0.075, h).add(box(0.73, cy, 0.075, h)).mul(step(0.55, fract(age.mul(9.1)))).mul(step(0.3, what)).mul(wall_).clamp(0, 1);
    const line = slit(f.y.sub(0.03), 0.028, aa.y).mul(wall_), under = slit(f.y.sub(0.5), 0.5, aa.y).mul(smoothstep(0.1, 0, abs(f.x.sub(0.5)).sub(0.14).max(0))).mul(slit(f.y.sub(cy.sub(h).sub(0.14)), 0.13, aa.y)).mul(wall_), wall = paint.mul(macro(p.mul(vec2(0.011, 0.017))).r.mul(0.4).add(0.8)).mul(macro(p.mul(vec2(0.11, 0.013))).g.mul(0.28).add(0.86)), leaf = mix(vec3(0.045, 0.075, 0.05), vec3(0.13, 0.1, 0.07), step(0.5, fract(age.mul(5.3)))), pane = mix(vec3(0.035, 0.04, 0.045), vec3(0.09, 0.1, 0.11), what);
    const top = slit(f.y.sub(cy.add(h).sub(0.045)), 0.045, aa.y), rail = max(slit(f.x.sub(0.5), 0.012, aa.x), slit(abs(f.x.sub(0.5)).sub(0.15), 0.014, aa.x)), sky = mix(pane, vec3(0.2, 0.23, 0.27), smoothstep(-0.3, 0.3, f.y.sub(cy).add(rnd(4).sub(0.5).mul(0.7))).mul(0.55)), ledge = box(0.5, cy.sub(h).sub(0.02), 0.2, 0.02).mul(wall_), eave = smoothstep(1.6, 0.0, mod(mask.y.mul(32).sub(p.y), 32)).mul(wall_);
    const k = mix(wall, wall.mul(1.12), line).toVar(); k.assign(mix(k, k.mul(0.8), under.mul(0.6))); k.assign(mix(k, leaf.mul(mix(0.75, 1.15, fract(f.y.mul(26)))), wings.mul(0.9))); k.assign(mix(k, mix(sky, vec3(0.34, 0.32, 0.28), rail.mul(0.8)), hole)); k.assign(mix(k, wall.mul(1.25), ledge)); k.assign(mix(k, mix(leaf.mul(1.3), vec3(0.42, 0.38, 0.3), step(0.45, fract(age.mul(9.1)))), blind.mul(0.9)));
    k.mulAssign(hole.mul(top).mul(-0.7).add(1).mul(eave.mul(-0.45).add(1))); rough.assign(float(0.95).sub(hole.mul(0.6)));
    // when the lamps are on, somebody is awake here and there; in the dead of night the houses are only shapes
    const deep = step(1.5, nightly), on = step(0.5, nightly); out.assign(k.mul(mix(float(1), mix(float(0.5), float(0.2), deep), on)));
    glow.assign(mix(mix(vec3(1, 0.46, 0.15), vec3(1, 0.32, 0.06), deep), mix(vec3(1, 0.7, 0.4), vec3(1, 0.55, 0.2), deep), rnd(5)).mul(hole.sub(blind).clamp(0, 1)).mul(step(mix(float(0.66), float(0.86), deep), rnd(7))).mul(rnd(9).mul(mix(float(0.45), float(0.09), deep)).add(mix(float(0.12), float(0.02), deep))).mul(on));
  };

  const nodes = { colorNode: colour(), roughnessNode: rough, metalnessNode: metal, normalNode: normal, emissiveNode: glow, lightMapNode: soft, aoNode: kit.contact };
  return () => { const m = new StreetMaterial(); Object.assign(m, nodes, { shadowSide: DoubleSide, vertexColors: false }); return m; };
}
