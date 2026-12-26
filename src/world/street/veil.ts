// Thin things: covers, leaves and scraps stuck to the ground, tags on walls, wire fences. And the green of the street.
import { DoubleSide, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import { knob } from "../../core/family.ts";
import { alone, edged } from "../../core/grain.ts";
import { LeafMaterial, StreetMaterial, isPiece, settle, soft, spot, texel } from "./light.ts";
import { bump, pixels, type Macro } from "./surface.ts";
import type { Mirror } from "../mirror.ts";
import { paling } from "./thin.ts";

const {
  Fn,
  If,
  attribute,
  cameraPosition,
  clamp,
  distance,
  dot,
  float,
  floor,
  fract,
  int,
  log2,
  max,
  min,
  mix,
  normalViewGeometry,
  normalWorldGeometry,
  normalize,
  positionWorld,
  property,
  round,
  sin,
  smoothstep,
  step,
  texture,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
} = TSL as any;
type N = any;
export const STICKER = 0,
  NET = 1;

export function veilGraph(macro: Macro, colours: Texture, normals: Texture, wet: N, sun: N, mirror: Mirror | null): () => StreetMaterial {
  const kind = knob(0, (l) => l.kind),
    mask = varying(attribute("_mask", "vec4")) as N,
    paint = varying((attribute("color", "vec4") as N).rgb.pow(2.2)) as N,
    p = varying(uv()) as N;
  const rough = property("float", "VeilRough") as N,
    metal = property("float", "VeilMetal") as N,
    normal = property("vec3", "VeilNormal") as N,
    glow = property("vec3", "VeilGlow") as N;
  const colour = Fn(() => {
    const out = vec4(0).toVar(),
      dull = float(0.88).toVar();
    rough.assign(0.9);
    metal.assign(0);
    normal.assign(normalViewGeometry);
    glow.assign(vec3(0));
    If(kind.lessThan(0.5), () => {
      // iron is the only one that shines, and only where feet have polished it. Cast iron is brown-black, dry or wet: as grey as the asphalt, a lid is only a ring drawn on the road
      const t = texture(colours, p),
        iron = round(mask.x.mul(255)).lessThan(4).select(float(1), float(0)),
        n = texture(normals, p).ra.mul(2).sub(1),
        top = dot(t.rgb, vec3(0.333)).mul(6).clamp(0, 1);
      // the two big lids sit in a ring of tar, and the tar is road: a shade darker than it, never as dark as the iron. If both go dark, what is left is a ring with asphalt inside
      const cell = round(mask.x.mul(255)),
        at = fract(p.mul(4)).sub(0.5).mul(2).abs(),
        tar = smoothstep(0.69, 0.73, max(at.x, at.y)).mul(cell.lessThan(1.5).select(float(1), float(0)));
      // what lies on the ground gets as wet as the ground
      const soaked = smoothstep(0, 0.35, wet.mul(1.5).sub(0.3)).mul(smoothstep(0.9, 0.98, normalWorldGeometry.y)); // Dead leaves go limp and dark; iron drinks nothing: it only shines more, on the studs, and stays as solid as it was
      const drunk = soaked.mul(iron.mul(-0.75).add(1)).toVar();
      out.assign(
        vec4(
          t.rgb
            .mul(drunk.mul(-0.62).add(1))
            .mul(
              mix(
                vec3(1),
                mix(
                  mix(vec3(0.27, 0.25, 0.23), vec3(0.25, 0.25, 0.26), soaked).mul(smoothstep(0.4, 0.75, top).mul(2.9).add(0.7)),
                  vec3(0.72),
                  tar,
                ),
                iron,
              ),
            ),
          t.a.mul(drunk.mul(-0.3).add(1)),
        ),
      );
      rough.assign(
        mix(float(0.9), mix(0.84, 0.5, top.mul(tar.oneMinus())), iron).mul(
          soaked.mul(iron.mul(tar.oneMinus()).mul(0.12).add(0.45)).oneMinus(),
        ),
      );
      metal.assign(iron.mul(top).mul(tar.oneMinus()).mul(0.3));
      /* tyres polish the rim and the studs: a lid catches the sky a little before the road does. Only a little: as bright as the sky it was a pane of blue glass under the wheels */ dull.assign(
        mix(float(0.88), mix(0.66, 0.6, soaked), iron.mul(tar.oneMinus())),
      );
      normal.assign(bump(n, vec2(p.x, p.y.negate()), iron.mul(0.7).add(1)));
      // under a downpour the same water runs over the road and over what is stuck to it: a lid that gave nothing back of the sky was a dark patch among shining stones
      const pour = smoothstep(0.74, 0.97, wet)
        .mul(smoothstep(0.9, 0.98, normalWorldGeometry.y))
        .toVar();
      if (mirror)
        If(pour.greaterThan(0.01), () => {
          glow.assign(
            mirror
              .see(n.mul(0.05), float(0.5))
              .mul(
                clamp(normalize(cameraPosition.sub(positionWorld)).y, 0, 1)
                  .oneMinus()
                  .pow(5)
                  .mul(0.6)
                  .add(0.03),
              )
              .mul(pour)
              .mul(iron.mul(0.5).add(0.45)),
          );
        });
    })
      .ElseIf(isPiece, () => {
        // a row of iron bars, too far to be made of iron: the paint of the piece it belongs to, a shade darker for the rust and for the side one does not see
        const { alpha, normal: n } = paling(p.x, mask.y, mask.z.mul(0.05).max(1e-3), normalWorldGeometry, sun);
        out.assign(
          vec4(
            paint
              .mul(texel(int(6)))
              .mul(0.9)
              .add(vec3(0.006, 0.0045, 0.003)),
            alpha.mul(smoothstep(150, 200, distance(cameraPosition, positionWorld)).oneMinus()),
          ),
        );
        rough.assign(0.92);
        normal.assign(n);
      })
      .Else(() => {
        // chain link: wires where two families of diagonals pass; far away it is only a veil
        const q = vec2(p.x.add(p.y), p.x.sub(p.y)).div(0.07),
          aa = max(pixels(q), 1e-4),
          d = min(fract(q), fract(q).oneMinus()),
          r = 0.022,
          l = smoothstep(aa.add(r), float(r).sub(aa).max(0), d).mul(
            min(
              float(1),
              float(r * 2)
                .div(aa)
                .add(0.05),
            ),
          );
        // and a veil darkens what is behind it, by as much as there is wire: one part in twelve. More than that is a sheet of blue glass
        const melt = smoothstep(0.25, 1.1, max(aa.x, aa.y)).toVar();
        out.assign(
          vec4(mix(paint, vec3(0.22, 0.2, 0.17), macro(p.mul(0.2)).b.mul(0.6)).mul(melt.mul(-0.62).add(1)), max(l.x, l.y).mul(0.95)),
        );
        rough.assign(mix(0.55, 0.95, melt));
        metal.assign(melt.oneMinus().mul(0.2));
      });
    settle(normal, undefined, dull);
    return out;
  });
  const nodes = {
    colorNode: colour(),
    roughnessNode: rough,
    metalnessNode: metal,
    normalNode: normal,
    lightMapNode: soft,
    emissiveNode: glow,
  };
  return () => {
    const m = new StreetMaterial();
    Object.assign(m, nodes, {
      side: DoubleSide,
      forceSinglePass: true,
      transparent: true,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -4,
      vertexColors: false,
    });
    return m;
  };
}

/** Patches as large as a hand, no two alike and none in a row. */
const macroOf = (w: N): N => {
  const q = w.mul(4.7).toVar();
  return sin(q.x.add(sin(q.y.mul(1.3)).mul(1.6)).add(q.z.mul(0.37)))
    .mul(sin(q.y.mul(1.13).add(sin(q.z.mul(0.9)).mul(1.4))))
    .mul(0.55)
    .add(sin(q.z.mul(0.71).sub(q.x.mul(0.43))).mul(0.45))
    .mul(0.5)
    .add(0.5);
};

export function leafGraph(leaves: Texture): () => LeafMaterial {
  // mask: y how bright along the leaf, z how deep inside the plant. The body of a hedge is 1: the same leaves, in the dark behind the others, so that a gap shows shade and never the wall
  const mask = varying(attribute("_mask", "vec4")) as N,
    p = uv() as N,
    t = texture(leaves, p).bias(float(0.75)) as N,
    v = fract(sin(spot.x.mul(78.233)).mul(43758.5453)),
    deep = mask.z.oneMinus() as N;
  // read a little out of focus: detail finer than a pixel turns into a grid of dots as one rides past. The outlines come from the single leaves in front
  // a small picture of a leaf is thinner than the leaf: every step down the ladder gives some of it back, or a hedge would turn to lace as one rides away
  const small = log2(max(pixels(p.mul(vec2(2048, 1024))).x, pixels(p.mul(vec2(2048, 1024))).y).max(1)).min(5),
    a = t.a.mul(small.mul(0.16).add(1));
  // the scans are redder than a leaf is, and a low sun makes embers of them. Hardly any shine: with one normal for a whole card, against the light all of it would flash at once
  const cell = floor(p.x.mul(4)).add(floor(p.y.mul(2)).mul(4)) as N,
    wild = step(3, cell).mul(step(cell, 5)) as N;
  const scan = t.rgb.mul(mix(vec3(0.82, 0.9, 0.8), vec3(1.18, 1.06, 0.92), v)),
    grey = dot(scan, vec3(0.2126, 0.7152, 0.0722)),
    dim = /* the heart of a hedge is dark, not a hole cut in it with scissors */ deep
      .mul(0.54)
      .add(0.46)
      .mul(
        mix(
          vec3(1),
          vec3(0.25, 0.22, 0.34),
          /* a tuft at the foot of a wall stands right under the lamps: as dark as a hedge it was a crow */ mask.w.mul(
            wild.mul(-0.62).add(1),
          ),
        ),
      ) as N,
    leaf = mix(vec3(0.62, 0.96, 0.52).mul(grey), scan.mul(vec3(0.82, 0.9, 1.1)), 0.3)
      .mul(mask.y.mul(0.45).add(0.55))
      .mul(dim),
    // what grows by a road wears its dust: duller than a garden, and never brighter than the ground it stands on. One plant in three has gone to straw, more of those that were cut from the picture of straw (5), which chlorophyll had turned into mint, and every one of them stands in a shade of its own: at the foot no light comes in
    /* laurel: in a hedge a spray here and there has died on its feet, and whoever cuts the hedge leaves it there */ hedge = step(
      cell,
      0.5,
    ) as N,
    /* and ivy dries where the wall behind it burns in August */ ivy = step(0.5, cell).mul(step(cell, 1.5)) as N,
    spent = hedge
      .mul(smoothstep(0.76, 0.88, macroOf(positionWorld)))
      .max(ivy.mul(smoothstep(0.62, 0.74, macroOf(positionWorld.mul(1.7))))) as N,
    /* a stand of canes against the dawn glows, it does not burn */ cane = step(6.5, cell) as N,
    dry = wild.mul(step(mix(float(0.66), float(0.4), step(5, cell)), fract(v.mul(7.13)))) as N,
    foot = mix(float(1), mask.y.mul(0.62).add(0.38), step(3, cell)) as N,
    dusty = mix(leaf, vec3(1.02, 1.06, 0.7).mul(grey).mul(dim).mul(mask.y.mul(0.45).add(0.55)), wild.mul(0.5)).mul(
      wild.mul(-0.4).add(1),
    ) as N,
    grown = mix(
      mix(dusty, vec3(0.66, 0.55, 0.38).mul(grey).mul(dim).mul(0.62), spent.mul(0.8)),
      vec3(0.9, 0.73, 0.43).mul(grey).mul(dim).mul(mask.y.mul(0.45).add(0.55)),
      dry,
    ).mul(foot),
    tone = mix(grown, vec3(dot(grown, vec3(0.2126, 0.7152, 0.0722))).mul(vec3(0.92, 0.98, 1.12)), mask.w.mul(0.5)); // chlorophyll first, and then what the summer has done to it. After sunset (w) the yellow goes first, and what is left is no brighter than the pavement next to it
  const nodes = {
    // light that falls on a crown goes in, turns round among the leaves and comes out where it is wanted: on the side in the shade there is more of it than a wall would have
    colorNode: Fn(() => {
      settle(normalViewGeometry);
      soft.mulAssign(mix(mix(float(1.45), float(1.26), hedge), float(0.95), wild));
      return vec4(tone, edged(a));
    })(),
    roughnessNode: float(0.6),
    lightMapNode: soft,
    thicknessColorNode: tone
      .mul(mix(mix(vec3(1.3, 1.5, 0.45), vec3(0.74, 0.98, 0.42), max(hedge, cane)), vec3(0.72, 0.78, 0.42), wild))
      .mul(deep.mul(deep)),
    thicknessDistortionNode: float(0.3),
    thicknessAmbientNode: float(0),
    thicknessAttenuationNode: float(1),
    thicknessPowerNode: float(3),
    thicknessScaleNode: float(0.3),
  };
  return () => {
    const m = new LeafMaterial();
    Object.assign(m, nodes, {
      side: DoubleSide,
      shadowSide: DoubleSide,
      alphaTest: 0.42,
      alphaToCoverage: alone(),
      specularIntensity: 0.025,
      vertexColors: false,
    });
    return m;
  };
}
