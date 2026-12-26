// How a street is lit: the light that Cycles left on it, the sky it reflects, the sun of the engine on top.
import {
  Color,
  DataTexture,
  HalfFloatType,
  LightingNode,
  LinearFilter,
  Vector2,
  MeshSSSNodeMaterial,
  MeshStandardNodeMaterial,
  NearestFilter,
  PhysicalLightingModel,
  RGBAFormat,
  Vector4,
  type Texture,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { BLACK, knob, slot } from "../../core/family.ts";
import type { Halo } from "../halo.ts";
import { HALF } from "../bore.ts";
import { sunlit } from "../sun.ts";
import { row } from "../tunnel/glow.ts";
import { LUMA } from "./surface.ts";

const {
  If,
  attribute,
  asin,
  atan,
  cameraWorldMatrix,
  clamp,
  dot,
  float,
  int,
  ivec2,
  max,
  mix,
  normalView,
  positionViewDirection,
  positionWorld,
  property,
  round,
  roughness,
  smoothstep,
  specularF90,
  texture,
  textureLoad,
  uniform,
  varying,
  vec2,
  vec3,
} = TSL as any;
type N = any;

/** What a finished place gives to its materials. */
export interface Light {
  /** Light on every wall and road, in the second UV set. */ lightmap: Texture | null;
  /** Eight texels for every piece that repeats: six colours of light, its paint, the lamp behind its panes. */ pieces: Texture | null;
  /** Light on open ground from the sky alone. */ sky: number;
  /** Its colour, for what nobody baked. Nothing is grey. */ bare?: Color;
  /** The sky, for whatever shines. */ dome?: Texture | null;
  /** People are home in the city far away, too. */ night?: boolean;
  /** Lamps that come and go. */ halo?: Halo | null;
  /** What a storm leaves of the baked light, colour by colour. White, or nothing, is a clear day. */ shade?: Color;
  /** The sky turned down and tinted, white as photographed. */ dim?: Color;
  /** Colour of the dust on its cobbles, 1 1 1 as they came out of the quarry. */ stone?: [number, number, number];
  /** The mouths of its tunnels, whose lamps light the first metres of street. */ gates?: Gate[];
  /** Where a low sun stands on the horizon (x, z) and how low it is, 0 to 1. */ low?: Vector4;
}
/** x, z and the direction that goes in, then the light on the road inside. */
export interface Gate {
  at: Vector4;
  tint: Color;
}

const NIGHT = new DataTexture(new Uint16Array([0, 0, 0, 0x3c00]), 1, 1, RGBAFormat, HalfFloatType);
NIGHT.magFilter = NIGHT.minFilter = LinearFilter;
NIGHT.needsUpdate = true;
const NOBODY = BLACK.clone();
NOBODY.magFilter = NOBODY.minFilter = NearestFilter;
NOBODY.generateMipmaps = false;
NOBODY.needsUpdate = true;
const light = (l: any) => l.light as Light | undefined;
const lightmap = slot((l) => light(l)?.lightmap, NIGHT),
  pieces = slot((l) => light(l)?.pieces, NOBODY),
  dome = slot((l) => light(l)?.dome, NIGHT),
  skyE = knob(1, (l) => light(l)?.sky),
  bare = knob(new Color(1, 1, 1), (l) => light(l)?.bare);
/** Light of the lamps that come and go. Asphalt has a sheet of its own there: sixteen pictures are all that one shader can look at. */
export const haloMap = (l: any): Texture | undefined => light(l)?.halo?.map;
const halo = slot(haloMap, BLACK),
  haloAt = knob(new Vector4(0, 0, 0, 0), (l) => light(l)?.halo?.at),
  haloTint = knob(new Color(0, 0, 0), (l) => (l.road ? undefined : light(l)?.halo?.tint)),
  haloLamp = knob(new Vector2(1, 0), (l) => light(l)?.halo?.lamp);
const gates = [0, 1].map(
  (i) =>
    [knob(new Vector4(0, 0, 0, 0), (l) => light(l)?.gates?.[i]?.at), knob(new Color(0, 0, 0), (l) => light(l)?.gates?.[i]?.tint)] as [N, N],
);
/** What comes out of a tunnel at night: a tongue of light that opens as it goes. */
const spill = ([at, tint]: [N, N]) => {
  const d = positionWorld.xz.sub(at.xy).toVar(),
    away = d.dot(at.zw).negate().max(0).toVar(),
    side = d.x.mul(at.w).sub(d.y.mul(at.z)).abs();
  return vec3(tint)
    .mul(row(away.negate()))
    .mul(/* three or four metres of it are plainly to be seen */ smoothstep(7, 1, away).mul(0.7).add(1))
    .mul(smoothstep(away.mul(0.8).add(HALF + 0.9), away.mul(0.25).add(HALF - 0.9), side));
};
export const shade = knob(new Color(1, 1, 1), (l) => light(l)?.shade) as N;
/** Where the light of this vertex is: a point of the lightmap, or [number of the piece, -1], or [-1, -1] for the open sky. */
export const spot = varying(attribute("spot", "vec2")) as N;
export const number = int(round(spot.x)) as N;
/** One of the eight texels of the piece this pixel belongs to. */
export const texel = (k: N) => textureLoad(pieces, ivec2(number.mod(256).mul(8).add(k), number.div(256))).rgb as N;
export const isPiece = spot.y.lessThan(-0.5).and(spot.x.greaterThan(-0.5)) as N;

/** 0 to 1: how much sky this point sees, and the light that was baked here. Whoever writes the colour writes these too. */
export const open = property("float", "StreetOpen") as N,
  soft = property("vec3", "StreetSoft") as N;
/** Of the light that was baked here, what comes from floodlights near enough to throw shadows, and how much of it somebody who stands in the way takes: see `SunShadow.flood`. */
export const flooded = property("vec3", "StreetFlood") as N,
  stopped = uniform(0) as N;
/** How much of the glare at a grazing angle is lost between the stones: 0 for a smooth thing. */
const matte = property("float", "StreetMatte") as N;
/** How much of what this point mirrors is the low sky around the sun. */
const sunward = property("float", "StreetSunward") as N;
/** Reads the baked light for a surface that looks along `n` (in the space of the eye). */
export const settle = (n: N, thrown: N = halo, dull: N = float(0)) => {
  matte.assign(dull);
  sunlit.assign(1);
  const e = vec3(skyE).toVar(),
    w = n.transformDirection(cameraWorldMatrix).toVar();
  If(spot.y.greaterThan(-0.5), () => {
    e.assign(texture(lightmap, spot).level(0).rgb);
  }).ElseIf(spot.x.greaterThan(-0.5), () => {
    const q = w.mul(w),
      side = (v: N, k: number) => texel(v.greaterThan(0).select(int(k), int(k + 1)));
    e.assign(side(w.x, 0).mul(q.x).add(side(w.y, 2).mul(q.y)).add(side(w.z, 4).mul(q.z)));
  });
  // what nobody baked takes the open sky as it is, which is grey already: it has no use for the tint that takes the blue off the baked one. And under a storm it would be the brightest thing in the street, so it pays twice
  const alone = spot.x.lessThan(-0.5).select(vec3(dot(shade, LUMA).pow(2)).div(max(shade, 1e-3)).mul(bare), vec3(1));
  // the sheet says how much light falls on the ground here, and from that how far the lamp is: enough to light the wall behind it too
  const sheet = texture(thrown, positionWorld.xz.mul(haloAt.zw).add(haloAt.xy)).level(0).toVar(),
    h = sheet.r.toVar(),
    /* lamps alone: a lit door is no lamp */ a = sheet.a.toVar(),
    /* a lit wall far away, for whatever stands and faces it */ faced = w.x.mul(sheet.g).add(w.z.mul(sheet.b)).max(0),
    H = haloLamp.x,
    d2 = a
      .max(1e-4)
      .div(haloLamp.y.mul(H).max(1e-4))
      .pow(-2 / 3)
      .sub(H.mul(H))
      .clamp(0.4, 900),
    up = positionWorld.y.sub(H),
    wall = haloLamp.y
      .mul(0.6)
      .mul(d2.sqrt())
      .div(d2.add(up.mul(up)).add(0.8).pow(1.5))
      .mul(w.y.abs().oneMinus())
      .mul(smoothstep(0, 0.01, a));
  flooded.assign(vec3(haloTint).mul(mix(h, a, 0.25).mul(w.y.max(0))));
  // corners keep more darkness than a texel of ten centimetres can hold: what sees little sky gets a little less still
  const o = clamp(dot(e, LUMA).div(skyE), 0, 1).toVar();
  open.assign(o);
  soft.assign(
    e
      .mul(shade)
      .mul(alone)
      .mul(mix(0.5, 1, clamp(o.div(0.3), 0, 1).pow(0.45)))
      .add(vec3(haloTint).mul(h.mul(w.y.max(0)).add(wall).add(faced)))
      .add(spill(gates[0]).add(spill(gates[1])).mul(w.y.max(0).mul(0.6).add(0.4))),
  );
};

const dim = knob(new Color(1, 1, 1), (l) => light(l)?.dim) as N,
  low = knob(new Vector4(0, 1, 0, 0), (l) => light(l)?.low) as N;
const across = (d: N) =>
  vec2(
    atan(d.z, d.x)
      .div(Math.PI * 2)
      .add(0.5),
    float(0.5).sub(asin(d.y.clamp(-0.9999, 0.9999)).div(Math.PI)),
  );
/** Reflections of the sky, dimmed where the baked light says the sky is hidden. */
class SkyReflection extends LightingNode {
  constructor(readonly seen: N) {
    super();
  }
  setup(b: any): any {
    const r = roughness as N,
      ray = r.pow(4).mix(positionViewDirection.negate().reflect(normalView), normalView).normalize().transformDirection(cameraWorldMatrix),
      up = vec3(ray.x, ray.y.max(0.004), ray.z).normalize();
    // rough things see a blurred sky: every step down the ladder of smaller pictures doubles the blur
    const sky = texture(dome, across(up))
      .level(r.mul(r.mul(-0.7).add(1.7)).mul(7))
      .rgb.mul(this.seen)
      .mul(dim);
    sunward.assign(
      smoothstep(-0.1, 0.65, dot(ray.xz.normalize(), low.xy))
        .mul(smoothstep(1.15, 0.45, ray.y))
        .mul(low.z),
    );
    // a leaf or a bar of a fence knows how much light it gets, not from where: left to the sky, it would mirror a sunrise that a house stands in front of. Rough as it is, it gives back a little of what it got
    b.context.radiance.addAssign(
      this.seen === open
        ? mix(sky, vec3(soft).div(Math.PI), smoothstep(0.5, 0.62, r).mul(spot.y.lessThan(-0.5).select(float(1), float(0))))
        : sky,
    );
    return undefined;
  }
}
/** What hides a low sun hides the sky around it too. A road in the shade of a hill has no sunrise to mirror: it mirrors the hill, which is as dark as itself. */
class Skyline extends PhysicalLightingModel {
  constructor(private lamps: N) {
    super();
  }
  indirect(b: any) {
    if (this.lamps) b.context.irradiance.subAssign(this.lamps.mul((sunlit as N).oneMinus()).mul(stopped));
    const r = b.context.radiance;
    r.assign(mix(r, vec3(soft).mul(0.3 / Math.PI), sunward.mul((sunlit as N).oneMinus())));
    (super.indirect as any)(b);
  }
}
export class StreetMaterial extends MeshStandardNodeMaterial {
  openNode: N = open;
  /** `flooded`, where somebody may stand in front of a floodlight. */ lampNode: N = null;
  setupLightingModel(): any {
    return new Skyline(this.lampNode);
  }
  setupSpecular() {
    (super.setupSpecular as any)();
    (specularF90 as N).assign(matte.oneMinus());
  }
  setupEnvironment(): any {
    return new SkyReflection(this.openNode);
  }
}
export class LeafMaterial extends MeshSSSNodeMaterial {
  openNode: N = open;
  setupEnvironment(): any {
    return new SkyReflection(this.openNode);
  }
}
