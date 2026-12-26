// What everything but the street is made of: people, scooters, cars, lamps, papers, furniture. Three shaders for all of
// it (solid, lacquered, see-through), and a look for each thing. See core/family.ts for why.
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DoubleSide,
  Group,
  LightingNode,
  Matrix3,
  Matrix4,
  PhysicalLightingModel,
  Vector4,
  MeshPhysicalNodeMaterial,
  Mesh,
  MeshStandardNodeMaterial,
  SRGBColorSpace,
  Vector3,
  type Light,
  type Material,
  type Object3D,
  type Texture,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { glint } from "./bulbs.ts";
import { BLACK, FLAT, GREY, WHITE, cubeSlot, knob, pixel, slot } from "./family.ts";

const {
  atan,
  attribute,
  cameraPosition,
  cameraWorldMatrix,
  clamp,
  clearcoatNormalView,
  clearcoatRoughness,
  cubeTexture,
  dFdx,
  dFdy,
  fwidth,
  diffuseColor,
  dot,
  float,
  Fn,
  If,
  length,
  lights,
  log2,
  luminance,
  max,
  metalness,
  min,
  mix,
  negateOnBackSide,
  normalView,
  normalViewGeometry,
  normalWorld,
  normalWorldGeometry,
  positionView,
  positionViewDirection,
  positionWorld,
  property,
  roughness,
  select,
  sin,
  smoothstep,
  specularColor,
  specularColorBlended,
  specularF90,
  texture,
  time,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
} = TSL as any;
type N = any;

export interface Look {
  map?: Texture | null;
  /** Shade, roughness and metal in the three channels. */ orm?: Texture | null;
  normal?: Texture | null;
  bump?: number;
  rough?: number;
  metal?: number;
  /** The texture hides some soft light in its red channel. */ ao?: number;
  /** UV set of the two kinds of maps. */ set?: number;
  setN?: number;
  /** A tile of cloth: normal in red and green, light and dark of the thread in blue. */ weave?: Texture | null;
  /** Tiles for one unit of UV. */ weaves?: number;
  relief?: number;
  thread?: number;
  /** Light caught by loose fibres on the edge. */ fuzz?: Color;
  /** Light that comes from behind and goes around the outline: a thread, as strong as what stands there is bright. */ hem?: number;
  /** How much it shines by itself with its own colours, and how much it answers to light. */ shine?: number;
  lit?: number;
  /** Light of a lamp, read at every frame. */ glow?: Vector3;
  opacity?: number;
  specular?: number;
  /** Lacquer over the paint. */ coat?: number;
  coatRough?: number;
  /** Metres above the surface where shadows are read: hides the grid of coarse cloth. */ lift?: number;
  /** Light of three lamps baked in the three channels, second UV set, and the colour of each lamp now. */ bake?: Texture | null;
  bulbs?: Matrix3;
  /** The third lamp again without the sun: what is left of it where somebody stands in the way. It takes the place of the cloth, which no wall has. */ shade?: Texture | null;
  /** How much the light of the second lamp, and its own shine, dances as light does when moving water throws it back. */ ripple?: number;
  /** Paint that has a life: how many times stronger the street comes back from it than from new lacquer in a showroom, and the brightest its glint of the sun may be. Where it is worn, `userData.wear` says. */ gloss?: number;
  peak?: number;
  /** How blurred the street is in it, however smooth it is to the sun: 0.35 a car that sleeps outside, 0.5 one that works. */ aged?: number;
  /** More soft light than its due, for somebody small and dark who has to be seen. */ card?: number;
  /** The least of the light that comes back, 0 to 1. The blackest plastic in a shop gives back three parts in a hundred: painted blacker than that a thing is a hole cut in the picture. */ least?: number;
  /** 1 for the shadow of somebody that is drawn and not thrown: where a wall already hides the sun there is nothing left to take away, and it goes. */ drawn?: number;
}
/** Six colours of light at two heights above `y`: [+x -x +y], [-y +z -z] below, the same above. */
export interface Soft {
  y: number;
  at: [Matrix3, Matrix3, Matrix3, Matrix3];
  low: number;
  high: number;
}
export const softly = (): Soft => ({ y: 0, at: [new Matrix3(), new Matrix3(), new Matrix3(), new Matrix3()], low: 0.6, high: 3 });
/** Writes colour `i` of the twelve. */
export const tintOf = (s: Soft, i: number, r: number, g: number, b: number) => {
  const e = s.at[Math.floor(i / 3)].elements,
    k = (i % 3) * 3;
  e[k] = r;
  e[k + 1] = g;
  e[k + 2] = b;
};

/** Sharp where a surface is smooth, blurred where it is rough: smaller pictures of the same cube. */
class Around extends LightingNode {
  constructor(
    readonly cube: N,
    readonly mips: number,
  ) {
    super();
  }
  protected look(dir: N, r: N): N {
    const d = dir.toVar();
    return cubeTexture(this.cube, d, max(float(this.mips - 1).add(log2(max(r, 0.004)).mul(1.2)), 0)).rgb.add(glint(d, r));
  }
  protected coated(dir: N, r: N): N {
    return this.look(dir, r);
  }
  setup(b: any): any {
    const ray = (r: N, n: N) =>
      r.pow(4).mix(positionViewDirection.negate().reflect(n), n).normalize().transformDirection(cameraWorldMatrix);
    b.context.radiance.addAssign(this.look(ray(roughness, normalView), roughness));
    const coat = b.context.lightingModel.clearcoatRadiance;
    if (coat) coat.addAssign(this.coated(ray(clearcoatRoughness, clearcoatNormalView), clearcoatRoughness));
    return undefined;
  }
}

const number = (k: keyof Look, d: number) => knob(d, (l: Look) => l[k]),
  kept = property("float", "SunKept") as N,
  sunlit = property("float", "SunLit") as N,
  /** The part of a painted light that came straight from the sun. */ beam = property("vec3", "SunBeam") as N;
/** How wet whatever stands in the street is, and how hard it rains on it, 0 to 1. */
export const weather = { wet: uniform(0) as N, rain: uniform(0) as N };
/** What years and rain do to the lacquer of one point: how the ray that bounces off it leans, how much lacquer is left. */
const lean = property("vec3", "MatterLean") as N,
  coatLeft = property("float", "MatterCoat") as N,
  coatDull = property("float", "MatterDull") as N;
/** The street in the side of a car. Sky above, the road below, and between them a line that runs along the whole body: that line is what tells steel from cardboard, and a small cube alone blurs it.
 *  Lacquer of fifteen years mirrors no trees and no windows: broad soft light, half as strong as new, with the colour of the paint in front of it. Mirrored sharp, a door was a sheet of watercolours. */
class AroundCar extends Around {
  protected coated(dir: N, r: N): N {
    const gloss = number("gloss", 1),
      on = clamp(gloss.sub(1).mul(4), 0, 1).toVar(),
      old = number("aged", 0.36),
      d = dir.add(lean).normalize().toVar(),
      c = this.look(d, mix(r, max(r, old), on)).toVar(),
      edge = clearcoatNormalView.dot(positionViewDirection).clamp().oneMinus().pow(4);
    // the line stays narrower than the blur: the eye forgives a soft sky, not a car with no road under it. Right above it the sky is pale, below it the tarmac is the darkest where it is nearest
    const w = r.mul(0.35).add(0.05),
      sky = smoothstep(w.negate(), w, d.y),
      road = mix(float(0.34), 0.12, clamp(d.y.negate().mul(1.6), 0, 1));
    c.assign(mix(c, vec3(luminance(c)), on.mul(0.4)));
    c.mulAssign(mix(float(1), mix(road, mix(float(1.3), 0.95, clamp(d.y.mul(2), 0, 1)), sky), on));
    c.mulAssign(mix(gloss, mix(float(1), 0.36, on), edge));
    const l = luminance(c),
      cap = float(1.5);
    return mix(c, c.mul(cap.div(max(l, cap))), on);
  }
}
const scratched = property("float", "MatterScratched") as N,
  swirl = slot((l: Look) => l.weave, GREY);
/** The sun in old lacquer is a glint, not a lamp. */
class CarLight extends PhysicalLightingModel {
  constructor() {
    super(true);
  }
  /** Years of the same sponge: hair scratches that nobody sees until the sun is there, and then only in circles around it. */
  direct(light: any, b: any) {
    super.direct(light, b);
    const h = light.lightDirection.add(positionViewDirection).normalize(),
      n = clearcoatNormalView as N,
      off = h.sub(n.mul(n.dot(h))).toVar(),
      r = length(off).toVar(),
      rings = swirl.sample(vec2(atan(off.y, off.x).mul(0.32), r.mul(9))).level(1).g;
    (this as any).clearcoatSpecularDirect.addAssign(
      light.lightColor
        .mul(n.dot(light.lightDirection).clamp())
        .mul(smoothstep(0.54, 0.72, rings))
        .mul(r.mul(r).mul(-38).exp())
        .mul(scratched)
        .mul(0.22),
    );
  }
  finish(b: any) {
    const s = (this as any).clearcoatSpecularDirect as N;
    s.divAssign(luminance(s).div(number("peak", 1e5)).add(1));
    super.finish(b);
  }
}

/** Everything the three shaders share, made once the lights and the live cube exist. */
let world: { around: N; car: N; lit: N; soft: N; behind: N; lee: N } | null = null;
/** What whoever has no light of its own is lit by: read around the rider at every frame. */
export const here = softly();
/** The moon is too weak for a street with lamps, but it draws an edge on a shoulder: only people, animals and what they ride get it. `from`: where it comes from. */
export const moonlight = { colour: uniform(new Color(0, 0, 0)) as N, from: uniform(new Vector3(0, 1, 0)) as N };
/** `blind`: true while the cube itself is being painted, where nobody can look into it. */
export function setLights(sources: Light[], cube: Texture, size: number, blind: () => boolean) {
  const side = (i: number, k: 0 | 1) => knob(new Matrix3(), (_, o) => ((o.userData.soft as Soft | undefined) ?? here).at[i * 2 + k]),
    own = (f: (s: Soft) => number) => knob(0, (_, o) => f((o.userData.soft as Soft | undefined) ?? here));
  const lo = [side(0, 0), side(0, 1)],
    hi = [side(1, 0), side(1, 1)],
    y = own((s) => s.y),
    low = own((s) => s.low),
    high = own((s) => s.high),
    k = clamp((positionWorld as N).y.sub(y).sub(low).div(high.sub(low)), 0, 1),
    n = normalWorld as N,
    past = (positionWorld as N).sub(cameraPosition).normalize();
  const pick = (m: N[], n: N) => {
    const w = n.mul(n);
    return select(n.x.greaterThan(0), m[0].element(0), m[0].element(1))
      .mul(w.x)
      .add(select(n.y.greaterThan(0), m[0].element(2), m[1].element(0)).mul(w.y))
      .add(select(n.z.greaterThan(0), m[1].element(1), m[1].element(2)).mul(w.z));
  };
  const live = cubeSlot(() => (blind() ? null : cube)),
    silver = moonlight.colour.mul(max(dot(n, moonlight.from), 0));
  world = {
    around: () => new Around(live, Math.log2(size)),
    car: () => new AroundCar(live, Math.log2(size)),
    lit: lights(sources),
    soft: mix(pick(lo, n), pick(hi, n), k)
      .add(silver)
      .mul(knob(1, (l: Look) => l.card)),
    behind: mix(pick(lo, past), pick(hi, past), k),
    /* an outline is lit where it looks at the light, and on the far side of the body there is none */ lee: (() => {
      const l = luminance(mix(pick(lo, n), pick(hi, n), k)),
        o = luminance(mix(pick(lo, n.negate()), pick(hi, n.negate()), k));
      return smoothstep(0.42, 0.72, l.div(l.add(o).add(1e-4)));
    })(),
  };
}
/** Dresses any node material in the light of the place: soft light, the live cube, the sun and the lamps. */
export function underSky<T extends Material>(m: T): T {
  const a = m as any;
  a.lightMapNode = world!.soft;
  a.lightsNode = world!.lit;
  a.setupEnvironment = () => world!.around();
  return m;
}

/** Directions of growing u and v on the surface, for whichever UV set. three only knows the first one. */
const frame = (at: N, n: N) => {
  const q0 = dFdx(positionView),
    q1 = dFdy(positionView),
    a = dFdx(at),
    b = dFdy(at),
    q1p = q1.cross(n),
    q0p = n.cross(q0),
    t = q1p.mul(a.x).add(q0p.mul(b.x)),
    s = q1p.mul(a.y).add(q0p.mul(b.y)),
    d = t.dot(t).max(s.dot(s)).max(1e-20).inverseSqrt();
  return [t.mul(d).toVar(), s.mul(d).toVar()];
};
const GOLD = pixel(255, 255, 255);
/** Light thrown up by water: bright threads that join, part and slide, longer across than up. 1 on average. */
const dancing = (much: N): N =>
  Fn(() => {
    const k = float(1).toVar();
    If(much.greaterThan(0), () => {
      const w = positionWorld as N,
        q = vec2(w.x.mul(2.1).add(w.z.mul(0.9)), w.y.mul(1.5).sub(w.z.mul(1.7))).toVar(),
        t = time.mul(0.9).toVar();
      q.addAssign(sin(q.yx.mul(1.3).add(vec2(t, t.mul(-0.83)))).mul(0.8));
      q.addAssign(sin(q.yx.mul(2.1).sub(vec2(t.mul(1.27), t.mul(-0.61)))).mul(0.42));
      q.addAssign(sin(q.yx.mul(3.7).add(vec2(t.mul(0.7), t.mul(1.9)))).mul(0.16));
      const a = sin(q.x.mul(1.6))
          .add(sin(q.y.mul(1.9)))
          .mul(0.5)
          .abs()
          .oneMinus(),
        b = sin(q.x.mul(0.9).add(q.y).add(t.mul(0.5)))
          .abs()
          .oneMinus();
      k.assign(mix(float(1), a.pow(7).mul(1.9).add(b.pow(5).mul(0.7)).add(0.42), much));
    });
    return k;
  })();
let graph: Record<string, N> | null = null;
function nodes() {
  if (graph) return graph;
  const map = slot((l: Look) => l.map, WHITE),
    orm = slot((l: Look) => l.orm, GOLD),
    normal = slot((l: Look) => l.normal, FLAT),
    weave = slot((l: Look) => l.weave ?? l.shade, GREY),
    bake = slot((l: Look) => l.bake, BLACK);
  const tint = knob(new Color(1, 1, 1), (_, o, m) => o.userData.tint ?? (m as any).color),
    glow = knob(
      new Vector3(),
      (l: Look, _, m) => l.glow ?? GLOW.setFromColor((m as any).emissive ?? NONE).multiplyScalar((m as any).emissiveIntensity ?? 1),
    ),
    bulbs = knob(new Matrix3().multiplyScalar(0), (l: Look) => l.bulbs);
  const rough = property("float", "MatterRough") as N,
    metal = property("float", "MatterMetal") as N,
    bump = property("vec3", "MatterNormal") as N,
    shade = property("float", "MatterShade") as N,
    light = property("vec3", "MatterGlow") as N;
  const a = varying(uv()) as N,
    b = varying(attribute("uv1", "vec2")) as N,
    colour = varying(attribute("color", "vec4")) as N,
    dance = property("float", "MatterDance") as N;
  const paint = (old: boolean) =>
    Fn(() => {
      // `userData.fast`: how many times the pictures of a thing are halved because it turns too quickly to be read
      const at = mix(a, b, number("set", 0)).toVar(),
        atN = mix(a, b, number("setN", 0)).toVar(),
        fast = knob(0, (_, q) => q.userData.fast),
        c = texture(map, at).bias(fast).toVar(),
        o = texture(orm, at).bias(fast).toVar(),
        lay = a.mul(number("weaves", 1)).toVar(),
        w = texture(weave, lay).toVar(),
        thread = number("thread", 0),
        relief = number("relief", 0),
        far = knob(0, (_, q) => q.userData.mist),
        k = number("bump", 1).mul(far.oneMinus()),
        n = texture(normal, atN).bias(fast).xyz.mul(2).sub(1).toVar(),
        d = w.xy.sub(0.5).mul(relief.mul(2)).toVar();
      const base = c.rgb
          .mul(tint)
          .mul(colour.rgb)
          .mul(w.b.mul(thread.mul(2)).add(thread.oneMinus()))
          .max(number("least", 0))
          .toVar(),
        up = negateOnBackSide(normalViewGeometry).toVar(),
        [T, S] = frame(atN, up),
        [t, s] = frame(a, up); // painted with v going up, glTF counts it down
      bump.assign(
        up
          .mul(max(n.z, 0.05))
          .add(T.mul(n.x.mul(k)))
          .sub(S.mul(n.y.mul(k)))
          .add(t.mul(d.x))
          .sub(s.mul(d.y))
          .normalize(),
      );
      rough.assign(clamp(o.g.mul(number("rough", 1)).add(far.mul(0.3)), 0.02, 1));
      metal.assign(o.b.mul(number("metal", 0)));
      shade.assign(mix(float(1), o.r, number("ao", 0))); // `userData.mist`, 0 to 1: wet glass too far away to count the drops only mirrors softly
      if (old) age(base, rough, up);
      kept.assign(1);
      beam.assign(vec3(0));
      If(knob(0, (l: Look) => (l.shade ? 1 : 0)).greaterThan(0), () => {
        beam.assign(bulbs.mul(vec3(0, 0, max(texture(bake, b).b.sub(texture(weave, b).r), 0))));
      });
      const edge = clamp(dot(up, positionViewDirection).abs(), 0, 1).oneMinus().pow(3);
      /* the edge of the body, not of every fold: a fold that catches it is a white scratch. `abs`: a side that has already turned past the outline is no longer its edge */ dance.assign(
        dancing(number("ripple", 0)),
      );
      light.assign(
        glow
          .add(base.mul(number("shine", 0)).mul(dance))
          .add(world!.soft.mul(knob(new Color(0, 0, 0), (l: Look) => l.fuzz)).mul(edge))
          .add(
            world!.behind
              .div(luminance(world!.behind).mul(1.3).add(1))
              .mul(number("hem", 0))
              .mul(world!.lee)
              .mul(edge.mul(edge))
              .mul(smoothstep(0.16, 0.46, fwidth(up).length()).oneMinus()),
          ),
      ); /* around a shoulder, never around a seam: where the surface turns over in two pixels the thread broke into dots, and every welt and every knob of the tyre was drawn with a pen */
      return vec4(base.mul(number("lit", 1)), c.a.mul(number("opacity", 1)).mul(colour.a)); // the fourth colour of a vertex is how much of it there is: `arrange` fills it, only who writes it by hand uses it
    });
  const three = texture(bake, b).rgb,
    soft = mix(
      world!.soft,
      bulbs.mul(three.mul(vec3(1, dance, 1))),
      knob(0, (l: Look) => (l.bake ? 1 : 0)),
    );
  return (graph = {
    colorNode: paint(false)(),
    worn: paint(true)(),
    roughnessNode: rough,
    metalnessNode: metal,
    normalNode: bump,
    aoNode: shade,
    emissiveNode: light,
    lightMapNode: soft,
    lightsNode: world!.lit,
    receivedShadowPositionNode: (positionWorld as N).add((normalWorldGeometry as N).mul(number("lift", 0))),
    specular: number("specular", 1),
    coat: number("coat", 1),
    coatRough: number("coatRough", 0.05),
  });
}
const GLOW = new Vector3(),
  NONE = new Color(0, 0, 0);

const worn = () => nodes().worn,
  backs = new WeakMap<Object3D, Matrix4>(),
  NEW = new Vector4(0, 0, 0, 0);
/** Fifteen years under a pine. `userData.wear`: how faded its roof is, how dirty it is, a number of its own, metres between the middle and an axle; nothing, and the paint is as it left the shop.
 *  It is worked out from where a point is on the car, so that eight cars that share one picture are eight cars. */
function age(base: N, rough: N, up: N) {
  const wear = knob(new Vector4(), (_, o) => o.userData.wear ?? NEW),
    back = knob(new Matrix4(), (_, o) => {
      let m = backs.get(o);
      if (!m) backs.set(o, (m = new Matrix4()));
      return m.copy(o.matrixWorld).invert();
    });
  lean.assign(vec3(0));
  scratched.assign(0);
  coatLeft.assign(number("coat", 1));
  coatDull.assign(number("coatRough", 0.05));
  If(wear.w.greaterThan(0), () => {
    // one sheet of noise wrapped around the body: along it and up the sides, across the roof
    const P = back.mul(vec4(positionWorld, 1)).xyz.toVar(),
      n = normalWorldGeometry as N,
      top = smoothstep(0.55, 0.9, n.y).toVar(),
      side = clamp(n.y.abs().mul(1.7).oneMinus(), 0, 1).toVar(),
      q = vec2(P.z.add(P.x.mul(0.7)), P.y.sub(P.x.abs()))
        .add(wear.z.mul(vec2(7.3, 3.1)))
        .toVar();
    const tile = swirl,
      beads = slot((l: Look) => l.normal, FLAT),
      big = tile.sample(q.mul(0.55)).toVar(),
      fine = tile.sample(q.mul(3.7)).toVar(),
      run = tile.sample(vec2(q.x.mul(2.6), q.y.mul(0.11))).g.toVar(),
      wet = weather.wet.clamp(0, 1).toVar();
    // what wheels throw at it and the road leaves on it, what falls from trees, what the last shower drew on its way down
    const wheel = length(vec2(P.z.abs().sub(wear.w).add(P.z.sign().mul(0.13)), P.y.sub(0.3))),
      low = smoothstep(0.62, 0.17, P.y.add(big.r.sub(0.5).mul(0.28))),
      spray = smoothstep(0.62, 0.33, wheel.add(fine.g.sub(0.5).mul(0.22))).mul(0.7),
      spots = smoothstep(0.62, 0.78, fine.g)
        .mul(smoothstep(0.95, 0.2, P.y))
        .mul(0.35);
    const dirt = clamp(
      max(low.mul(fine.r.mul(0.5).add(0.4)), spray.mul(side))
        .add(spots.mul(low.add(0.25)))
        .add(smoothstep(0.52, 0.8, run).mul(side).mul(0.15))
        .add(top.mul(big.g.mul(0.36).add(0.04)))
        .mul(wear.y)
        .mul(wet.mul(0.82).oneMinus()),
      0,
      0.72,
    ).toVar();
    // the sun eats lacquer from above, in patches
    const eaten = clamp(
        top.mul(wear.x).mul(
          smoothstep(0.1, 0.95, big.r.add(fine.r.mul(0.2)))
            .mul(0.14)
            .add(0.36),
        ),
        0,
        1,
      )
        .mul(wet.mul(0.85).oneMinus())
        .toVar(),
      l = luminance(base).toVar();
    base.assign(mix(base, mix(base, vec3(l), 0.35).mul(0.9).add(0.055), eaten));
    base.mulAssign(mix(float(1), 0.8, wet));
    base.assign(
      mix(
        base,
        vec3(0.215, 0.205, 0.19)
          .mul(fine.r.mul(0.5).add(0.75))
          .mul(mix(float(1), 0.5, wet)),
        dirt,
      ),
    );
    // sheet steel is never flat: what it mirrors bends a little, more where somebody has leaned on it
    const wave = big.ba.sub(0.5).mul(0.02).add(fine.ba.sub(0.5).mul(0.008)).toVar(),
      dull = max(eaten.mul(0.34), dirt.mul(0.14)).mul(wet.mul(0.8).oneMinus());
    // two dents of a car park on each car, never at the same height, and one bumper in three that came from another car
    const s0 = P.x.sign().mul(0.37).add(wear.z).toVar(),
      dent = (k: number, size: number) => {
        const c = vec2(
            sin(s0.mul(41 + k * 17)).mul(wear.w),
            sin(s0.mul(23 + k * 29))
              .mul(0.17)
              .add(0.62),
          ),
          e = vec2(P.z, P.y)
            .sub(c)
            .div(vec2(size * 1.5, size));
        return e.mul(e.dot(e).negate().exp()).mul(side);
      },
      hit = dent(0, 0.05)
        .mul(0.12)
        .add(dent(1, 0.035).mul(0.15))
        .toVar(); /* a coin, not a football: as wide as they were, the whole horizon hung in them like a rope */
    base.mulAssign(
      mix(
        vec3(1),
        vec3(1.16, 1.13, 1.08),
        smoothstep(0, 0.02, P.z.abs().sub(wear.w).sub(0.36))
          .mul(smoothstep(0.575, 0.565, P.y))
          .mul(wear.z.greaterThan(0.66).select(1, 0)),
      ),
    );
    // the flap of the tank, on the right behind the door: a joint has a dark inside and an edge that has been touched many times
    const flap = vec2(P.z.add(wear.w).sub(0.02), P.y.sub(0.8)).abs().sub(0.055).toVar(),
      joint = length(max(flap, 0))
        .add(min(max(flap.x, flap.y), 0))
        .sub(0.016)
        .toVar(),
      there = side.mul(P.x.lessThan(-0.4).select(1, 0)).mul(wear.w.greaterThan(1).select(1, 0));
    base.mulAssign(smoothstep(0.0045, 0.0015, joint.abs()).mul(0.86).mul(there).oneMinus());
    hit.addAssign(vec2(smoothstep(0.012, 0.003, joint.abs()).mul(there).mul(0.12)));
    // drops stand still on what is flat and hang on what is not, and each one shows the street upside down
    const still = beads.sample(vec2(P.z, P.x).mul(3.4)).toVar(),
      hung = beads.sample(vec2(q.x.mul(3.1), P.y.mul(2.1).add(time.mul(0.02).mul(weather.rain)))).toVar(),
      b = mix(hung, still, top).toVar(),
      bead = b.b.mul(smoothstep(0.05, 0.5, wet)).toVar();
    lean.assign(
      vec3(wave.x.add(hit.x), wave.y.add(hit.y), wave.x.negate().add(hit.x)).add(
        vec3(b.x.sub(0.5), b.y.sub(0.5), b.x.sub(0.5)).mul(bead).mul(1.5),
      ),
    );
    scratched.assign(fine.r.mul(1.4).mul(dirt.oneMinus()).mul(wet.oneMinus()).mul(wear.y.mul(0.6).add(0.4)));
    coatDull.assign(clamp(coatDull.add(dull).add(fine.g.mul(0.03)), 0.02, 0.6));
    coatLeft.assign(coatLeft.mul(dirt.mul(0.85).oneMinus()).mul(eaten.mul(0.45).oneMinus()).mul(bead.mul(0.6).add(1)));
    rough.assign(clamp(rough.add(dirt.mul(0.3)), 0.02, 1));
  });
  void up;
}

/** A painted light knows nothing of whoever walks in front of the lamp: here is where he is taken into account. He stops the sun and nothing else, so his shadow has the same
 *  colour as the one that a slat of the blind painted next to it, and where the two meet there is one shadow. */
class Painted extends PhysicalLightingModel {
  indirect(b: any) {
    b.context.irradiance.subAssign(beam.mul((kept as N).oneMinus()));
    if (b.material.transparent) (diffuseColor as N).a.mulAssign(mix(float(1), sunlit, number("drawn", 0)));
    (super.indirect as any)(b);
  }
}
class Solid extends MeshStandardNodeMaterial {
  setupLightingModel(): any {
    return new Painted();
  }
  setupEnvironment(): any {
    return world!.around();
  }
  setupSpecular() {
    const s = nodes().specular;
    specularColor.assign(vec3(0.04).mul(s));
    specularColorBlended.assign(mix(vec3(0.04).mul(s), diffuseColor.rgb, metalness));
    specularF90.assign(mix(min(s, 1), 1, metalness));
  }
}
class Lacquer extends MeshPhysicalNodeMaterial {
  setupEnvironment(): any {
    return world!.car();
  }
  setupLightingModel(): any {
    return new CarLight();
  }
}

/** A material that opaque things share. Colour and emission are the usual properties, the rest is its look. */
export function solid(look: Look & { color?: Color | number } = {}, name = "solid"): MeshStandardNodeMaterial {
  const g = nodes(),
    m = new Solid();
  dressUp(m, g, look, name);
  m.side = DoubleSide;
  return m;
}
/** The same under a coat of lacquer: cars, helmets. */
export function lacquer(look: Look & { color?: Color | number } = {}, name = "paint"): MeshPhysicalNodeMaterial {
  const g = nodes(),
    m = new Lacquer();
  dressUp(m, g, look, name);
  m.side = DoubleSide;
  m.colorNode = worn();
  m.clearcoatNode = coatLeft;
  m.clearcoatRoughnessNode = coatDull;
  m.specularIntensityNode = g.specular;
  return m;
}
/** The same, seen through: windows, lenses, writing without paper, stains on the ground. It always lies on top of what is right behind it. */
export function clear(look: Look & { color?: Color | number } = {}, name = "glass"): MeshStandardNodeMaterial {
  const m = solid(look, name);
  m.transparent = true;
  m.depthWrite = false;
  (m as any).forceSinglePass = true;
  m.polygonOffset = true;
  m.polygonOffsetFactor = -3;
  m.polygonOffsetUnits = -6;
  return m;
}
function dressUp(m: any, g: Record<string, N>, { color, ...look }: Look & { color?: Color | number }, name: string) {
  for (const k in g) if (/Node$/.test(k)) m[k] = g[k];
  m.name = name;
  m.userData.look = look;
  m.metalness = 1;
  m.roughness = 1;
  m.vertexColors = false;
  m.shadowSide = DoubleSide;
  if (color !== undefined) m.color = new Color(color);
}

/** One of each, with nothing on: enough to have their shaders ready before the first model is here. */
export function samples() {
  const g = new Group(),
    t = arrange(new BufferGeometry().setAttribute("position", new BufferAttribute(new Float32Array(9), 3)));
  for (const m of [lacquer(), solid(), clear()]) {
    const o = new Mesh(t, m);
    o.receiveShadow = true;
    g.add(o);
  }
  return g;
}

const LACQUERED = /^(paint|helmet_shell)$/,
  THROUGH = /^glass/;
/** A material that came with a model, as one of the three. */
export function matter(src: Material, tweak?: (look: Look, m: MeshStandardNodeMaterial) => void): MeshStandardNodeMaterial {
  const s = src as any,
    maps = [s.map, s.roughnessMap ?? s.metalnessMap ?? s.aoMap, s.normalMap] as (Texture | null)[];
  if (maps[0]) maps[0].colorSpace = SRGBColorSpace;
  const look: Look = {
    map: maps[0],
    orm: maps[1],
    normal: maps[2],
    bump: Math.abs(s.normalScale?.x ?? 1),
    rough: s.roughness ?? 1,
    metal: s.metalness ?? 0,
    ao: s.aoMap ? 1 : 0,
    set: maps[0]?.channel ?? maps[1]?.channel ?? 0,
    setN: maps[2]?.channel ?? 0,
    opacity: s.opacity ?? 1,
  };
  const m = LACQUERED.test(s.name)
    ? lacquer(look, s.name)
    : s.transparent || THROUGH.test(s.name)
      ? clear(look, s.name)
      : solid(look, s.name);
  m.color.copy(s.color ?? WHITEST);
  if (s.emissive) {
    m.emissive.copy(s.emissive);
    m.emissiveIntensity = s.emissiveIntensity ?? 1;
  }
  tweak?.(m.userData.look, m as MeshStandardNodeMaterial);
  return m as MeshStandardNodeMaterial;
}
const WHITEST = new Color(1, 1, 1);

/** The same data in the same shape on every geometry, or the graphics card would want a shader for each arrangement. */
export function arrange(g: BufferGeometry): BufferGeometry {
  // a clone shares this drawer with the shape it comes from: written in place, the mark would lie about the original, and the second visit would get it bare
  if (g.userData.arranged) return g;
  g.userData = { ...g.userData, arranged: true };
  const n = g.attributes.position.count,
    a = g.attributes as Record<string, BufferAttribute>;
  const floats = (k: string, size: number, fallback = 0) => {
    const s = a[k],
      out = new Float32Array(n * size).fill(fallback);
    if (s && s.array instanceof Float32Array && !s.normalized && s.itemSize === size && !(s as any).isInterleavedBufferAttribute) return s;
    if (s)
      for (let i = 0; i < n; i++) {
        out[i * size] = s.getX(i);
        out[i * size + 1] = s.getY(i);
        if (size > 2) out[i * size + 2] = s.getZ(i);
      }
    return new BufferAttribute(out, size);
  };
  const norm = new Int16Array(n * 4);
  if (a.normal)
    for (let i = 0; i < n; i++) {
      norm[i * 4] = a.normal.getX(i) * 32767;
      norm[i * 4 + 1] = a.normal.getY(i) * 32767;
      norm[i * 4 + 2] = a.normal.getZ(i) * 32767;
    }
  // a byte that is too full starts again from nothing: without the lid an orange a little too bright came out green
  const byte = (v: number) => Math.min(255, Math.max(0, v * 255 + 0.5)),
    col = new Uint8Array(n * 4).fill(255);
  if (a.color)
    for (let i = 0; i < n; i++) {
      col[i * 4] = byte(a.color.getX(i));
      col[i * 4 + 1] = byte(a.color.getY(i));
      col[i * 4 + 2] = byte(a.color.getZ(i));
    }
  const next: Record<string, BufferAttribute> = {
    position: floats("position", 3),
    normal: new BufferAttribute(norm, 4, true),
    uv: floats("uv", 2),
    uv1: floats("uv1", 2),
    color: new BufferAttribute(col, 4, true),
  };
  // a shape that never changes is not a morph, and it would bring its own shader along
  const m = g.morphAttributes.position;
  if (m && m.every((t) => t.array.every((v) => Math.abs(v) < 1e-5))) g.morphAttributes = {};
  if (a.skinIndex) {
    next.skinIndex = a.skinIndex;
    next.skinWeight = a.skinWeight;
  }
  for (const k of Object.keys(a)) if (!next[k]) g.deleteAttribute(k);
  for (const k in next) g.setAttribute(k, next[k]);
  return g;
}
/** Every mesh of a model, in one of the three shaders. */
export function outfit(
  o: Object3D,
  tweak?: (look: Look, name: string, m: MeshStandardNodeMaterial) => void,
  made = new Map<Material, MeshStandardNodeMaterial>(),
) {
  o.traverse((c) => {
    const q = c as Mesh;
    if (!q.isMesh) return;
    const src = q.material as Material;
    if (!src.userData.look) {
      let m = made.get(src);
      if (!m) made.set(src, (m = matter(src, (l, x) => tweak?.(l, src.name, x))));
      arrange(q.geometry);
      q.updateMorphTargets();
      q.material = m;
    }
    q.receiveShadow = true;
    q.castShadow = !(q.material as Material).transparent;
  });
}
