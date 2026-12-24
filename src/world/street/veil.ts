// Thin things: covers, leaves and scraps stuck to the ground, tags on walls, wire fences. And the green of the street.
import { DoubleSide, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import { knob } from "../../core/family.ts";
import { LeafMaterial, StreetMaterial, settle, soft, spot } from "./light.ts";
import { bump, pixels, type Macro } from "./surface.ts";

const { Fn, If, attribute, dot, float, fract, max, min, mix, normalViewGeometry, property, round, sin, smoothstep, texture, uv, varying, vec2, vec3, vec4 } = TSL as any;
type N = any;
export const STICKER = 0, NET = 1;

export function veilGraph(macro: Macro, colours: Texture, normals: Texture): () => StreetMaterial {
  const kind = knob(0, (l) => l.kind), mask = varying(attribute("_mask", "vec4")) as N, paint = varying((attribute("color", "vec4") as N).rgb.pow(2.2)) as N, p = varying(uv()) as N;
  const rough = property("float", "VeilRough") as N, metal = property("float", "VeilMetal") as N, normal = property("vec3", "VeilNormal") as N;
  const colour = Fn(() => {
    const out = vec4(0).toVar(); rough.assign(0.9); metal.assign(0); normal.assign(normalViewGeometry);
    If(kind.lessThan(0.5), () => {
      // iron is the only one that shines, and only where feet have polished it
      const t = texture(colours, p), iron = round(mask.x.mul(255)).lessThan(4).select(float(1), float(0)), n = texture(normals, p).ra.mul(2).sub(1), top = dot(t.rgb, vec3(0.333)).mul(6).clamp(0, 1);
      out.assign(t); rough.assign(mix(float(0.9), mix(0.88, 0.7, top), iron)); metal.assign(iron.mul(top).mul(0.12)); normal.assign(bump(n, vec2(p.x, p.y.negate()), 1));
    }).Else(() => {
      // chain link: wires where two families of diagonals pass; far away it is only a veil
      const q = vec2(p.x.add(p.y), p.x.sub(p.y)).div(0.07), aa = max(pixels(q), 1e-4), d = min(fract(q), fract(q).oneMinus()), r = 0.022, l = smoothstep(aa.add(r), float(r).sub(aa).max(0), d).mul(min(float(1), float(r * 2).div(aa).add(0.25)));
      out.assign(vec4(mix(paint, vec3(0.22, 0.2, 0.17), macro(p.mul(0.2)).b.mul(0.6)), max(l.x, l.y).mul(0.95))); rough.assign(0.55); metal.assign(0.2);
    });
    settle(normal); return out;
  });
  const nodes = { colorNode: colour(), roughnessNode: rough, metalnessNode: metal, normalNode: normal, lightMapNode: soft };
  return () => { const m = new StreetMaterial(); Object.assign(m, nodes, { side: DoubleSide, forceSinglePass: true, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, vertexColors: false }); return m; };
}

export function leafGraph(leaves: Texture): () => LeafMaterial {
  const mask = varying(attribute("_mask", "vec4")) as N, t = texture(leaves, uv()) as N, v = fract(sin(spot.x.mul(78.233)).mul(43758.5453));
  const tone = t.rgb.mul(mix(vec3(0.82, 0.9, 0.8), vec3(1.18, 1.06, 0.92), v)).mul(mask.y.mul(0.45).add(0.6));
  const nodes = {
    colorNode: Fn(() => { settle(normalViewGeometry); return vec4(tone, t.a); })(), roughnessNode: float(0.72), lightMapNode: soft, thicknessColorNode: tone.mul(vec3(1.2, 1.5, 0.45)),
    thicknessDistortionNode: float(0.3), thicknessAmbientNode: float(0), thicknessAttenuationNode: float(1), thicknessPowerNode: float(3), thicknessScaleNode: float(0.22),
  };
  return () => { const m = new LeafMaterial(); Object.assign(m, nodes, { side: DoubleSide, shadowSide: DoubleSide, alphaTest: 0.42, specularIntensity: 0.35, vertexColors: false }); return m; };
}
