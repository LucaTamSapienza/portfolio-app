import { Color, DoubleSide, Vector3, type SkinnedMesh, type Texture } from "three";
import { arrange, solid } from "../../core/matter.ts";
import { knob } from "../../core/family.ts";
import { throwOf } from "../../core/grain.ts";
import { LightingModel, MeshStandardNodeMaterial, type Node } from "three/webgpu";
import {
  BRDF_GGX,
  Fn,
  attribute,
  cameraViewMatrix,
  clamp,
  diffuseColor,
  dot,
  exp,
  float,
  floor,
  fract,
  fwidth,
  instanceIndex,
  log2,
  max,
  mix,
  modelWorldMatrix,
  modelWorldMatrixInverse,
  normalLocal,
  normalView,
  normalWorld,
  normalize,
  positionLocal,
  positionPrevious,
  positionViewDirection,
  positionWorld,
  pow,
  saturate,
  sin,
  smoothstep,
  sqrt,
  tangentLocal,
  texture,
  time,
  uniform,
  uv,
  varying,
  vec3,
  vec4,
} from "three/tsl";
import { within } from "../../world/slats.ts";
import { strandTexture } from "./strands.ts";

/*
 * Fur in shells. The skinned body is drawn N + 1 times in one go: the outermost copy first, the skin with its undercoat
 * last. On every copy but the skin only the texels where a hair still exists survive. What the mesh carries:
 *   TANGENT    where the hair points, combed from nose to tail
 *   COLOR_0.r  length of the hair over 26 mm
 *   COLOR_0.g  1 where there is skin instead of hair (nose, lips, pads)
 */
export const LONGEST = 0.026;

export interface FurUniforms {
  /** 1 is her real coat */
  length: Node & { value: number };
  /** thinner hairs above 1 */
  thinning: Node & { value: number };
  /** how much the hair stands: 0 lies flat, 1 straight out */
  lift: Node & { value: number };
  /** air pushing the hair, world space. About 1 is a scooter at 40 km/h. The game adds minus the acceleration */
  push: Node & { value: Vector3 };
  /** trembling of the hair in that air */
  flutter: Node & { value: number };
  /** light that crosses the tips when the sun is behind her */
  backlight: Node & { value: number };
  /** how much of the sun and the lamps reaches her: rooms are lit by their own soft light, and no wall of theirs stops the sun of the street */
  open: Node & { value: number };
  /** what an eye that knows the coat takes back from the colour of the sun, and how much more of the soft light it finds in the shade */
  sun: Node & { value: Color };
  sky: Node & { value: Color };
  /** the bulb of the room she is in: where it hangs, and how much light it gives at one metre. Black when there is none */
  lamp: Node & { value: Vector3 };
  bulb: Node & { value: Color };
  /** strength of the two highlights along the hair */
  shine: Node & { value: number };
  /** colour of the undercoat over the colour of the tip */
  root: Node & { value: Color };
  /** what a pale floor throws back up at her belly, in parts of the soft light that is there: piano keys, a stone wall under a lamp */
  below: Node & { value: number };
  /** Height in the world of what she sits on, or far below: hair that lies on a table has the table on one side, and no lamp reaches it from there. Without this a bright thread ran all
   *  around the bottom of her, and she hovered. */
  stone: Node & { value: number };
  /** The least brown a dark stripe has: all of it by day, half between floodlights, where black next to orange stone is what the eye expects. */
  tan: Node & { value: number };
  /** How much of the old ink is left in her coat. On the road she is sixty pixels tall behind his helmet, and brown on brown her face had no marks. */
  bold: Node & { value: number };
}

export function furUniforms(): FurUniforms {
  return {
    length: uniform(1),
    thinning: uniform(1),
    lift: uniform(0.42),
    push: uniform(new Vector3()),
    flutter: uniform(0.35),
    backlight: uniform(1),
    open: uniform(1),
    shine: uniform(0.45),
    lamp: uniform(new Vector3(0, 1e3, 0)),
    bulb: uniform(new Color(0, 0, 0)),
    sun: uniform(new Color(1, 1, 1)),
    sky: uniform(new Color(1, 1, 1)),
    root: uniform(new Color(0.42, 0.36, 0.32)),
    below: uniform(0),
    stone: uniform(-1e3),
    tan: uniform(1),
    bold: uniform(0),
  } as unknown as FurUniforms;
}

/** Hair is not a surface: it shines along rings, scatters sideways and glows when the light is behind it. After Marschner and Karis. */
export class FurLighting extends LightingModel {
  constructor(
    private hair: any,
    private high: any,
    private bare: any,
    private occ: any,
    private u: any,
    private calm: any,
    private alone: any,
  ) {
    super();
  }

  /** The sun of the street stops at the door of a room. A room with a sun of its own (world/slats.ts) has it on her too, with the stripes of its blinds. */
  direct({ lightDirection, lightColor, reflectedLight }: any) {
    const on = max(this.u.open, within as any);
    this.hit(lightDirection, lightColor.mul(on), this.u.sun, max(this.u.backlight, within as any), reflectedLight);
  }
  /** `known`: what the eye takes back of its colour. Only from what the coat sends back: the light that comes through the hairs on her outline is the colour of the lamp behind her, or the edge of a cat against a sunrise is grey. */
  private hit(L: any, whole: any, known: any, against: any, reflectedLight: any) {
    const full = whole.mul(
      smoothstep(0.003, 0.03, (positionWorld as any).y.sub(this.u.stone))
        .mul(0.9)
        .add(0.1),
    );
    const lightColor = full.mul(known),
      raw = full.mul(mix(known, vec3(1), 0.8));
    const T = this.hair,
      V = positionViewDirection,
      N = normalView,
      C = diffuseColor.rgb;
    const sL = dot(T, L).clamp(-1, 1),
      sV = dot(T, V).clamp(-1, 1);
    const across = V.sub(T.mul(sV)).normalize();
    const cosPhi = dot(L.sub(T.mul(sL)).normalize(), across);
    const nl = dot(N, L);

    // the coat as a whole turns away from the light like a body does, only more softly
    const wrap = saturate(nl.add(0.28).div(1.28));
    const around = dot(across, L).mul(0.5).add(0.5);
    const diffuse = mix(wrap, wrap.sqrt().mul(around), 0.4).mul(1 / Math.PI);

    const lobe = (shift: number, width: number) => {
      const x = sL.add(sV).sub(shift).div(width);
      return exp(x.mul(x).mul(-0.5)).div(width * Math.sqrt(2 * Math.PI));
    };
    const cosHalf = sqrt(saturate(cosPhi.mul(0.5).add(0.5)));
    const fresnel = float(0.046).add(pow(float(1).sub(saturate(dot(V, L).mul(0.5).add(0.5).sqrt())), 5).mul(0.954));
    const R = lobe(-0.07, 0.2)
      .mul(cosHalf.mul(0.25))
      .mul(fresnel)
      .mul(saturate(nl.mul(3).add(0.4)));
    const TRT = pow(C, vec3(0.6))
      .mul(lobe(0.12, 0.34))
      .mul(exp(cosPhi.mul(5).sub(5.6)))
      .mul(wrap);

    // backlight: strong only looking into the light, and only through the last millimetres of coat
    const thin = pow(float(1).sub(saturate(dot(N, V))), 3.2)
      .mul(mix(0.2, 1, this.high))
      .mul(this.alone);
    const through = smoothstep(-0.75, 0.15, nl);
    const TT = pow(C, vec3(0.45))
      .mul(lobe(0.03, 0.42))
      .mul(exp(cosPhi.mul(-3.65).sub(3.2)))
      .mul(thin)
      .mul(through)
      .mul(against)
      .mul(1.5);

    const fur = C.mul(diffuse).add(vec3(R).add(TRT).mul(this.u.shine).mul(this.calm)).mul(this.occ);
    const lit = saturate(nl).mul(lightColor);
    const wet = BRDF_GGX({ lightDirection: L, f0: vec3(0.04), f90: float(1), roughness: float(0.38) } as any);
    // the last hairs of an outline that has the sun behind it take a part of it, or each of them is a white dot next to the shade of her own body
    const rim = float(1)
      .sub(pow(float(1).sub(saturate(dot(N, V))), 2).mul(0.62))
      .mul(mix(0.55, 1, this.alone));
    reflectedLight.directDiffuse.addAssign(mix(fur.mul(lightColor).add(TT.mul(raw)).mul(rim), C.div(Math.PI).mul(lit), this.bare));
    reflectedLight.directSpecular.addAssign((wet as any).mul(lit).mul(this.bare));
  }

  indirect(builder: any) {
    const { irradiance: all, radiance, ambientOcclusion, reflectedLight } = builder.context,
      irradiance = all.mul(this.u.sky).mul(saturate(normalWorld.y.negate().mul(0.9).add(0.12)).mul(this.u.below).add(1));
    const C = diffuseColor.rgb,
      way = (this.u.lamp as any).sub(positionWorld).toVar() as any,
      near = dot(way, way).max(0.04).toVar() as any;
    // the bulb is one point, and the six colours of the soft light spread it over a whole side of her
    this.hit(cameraViewMatrix.mul(vec4(way.div(near.sqrt()), 0)).xyz, (this.u.bulb as any).div(near), vec3(1), float(1), reflectedLight);
    const nv = saturate(dot(normalView, positionViewDirection));
    const occ = this.occ.mul(ambientOcclusion);
    reflectedLight.indirectDiffuse.addAssign(
      irradiance
        .mul(C)
        .div(Math.PI)
        .mul(mix(occ, float(1), this.bare)),
    );
    // on the silhouette the reflected direction is the one that goes straight through, so the sky behind her lights the edge
    const edge = pow(float(1).sub(nv), 3).mul(this.high).mul(this.alone).mul(this.u.backlight).mul(0.55);
    const glow = pow(C, vec3(0.5)).mul(edge).add(this.occ.mul(0.012).mul(this.u.shine));
    // in a room the live cube has the sunrise at the door in it, hundreds of times brighter than the bulb: it painted her chest and legs orange
    // the same eye that forgives the sun its colour forgives it here: a rim of pure sunrise on a grey cat is a cat of three colours
    const around = mix(irradiance.div(Math.PI), mix(vec3(dot(radiance, vec3(0.2126, 0.7152, 0.0722))), radiance, 0.75), this.u.open);
    reflectedLight.indirectSpecular.addAssign(around.mul(mix(glow, vec3(0.05), this.bare)));
  }
}

export interface FurOptions {
  /** number of shells: 16 to 32 on a laptop, 6 to 8 on a phone */
  shells: number;
  uniforms: FurUniforms;
  /** tip colour, painted from her photographs */
  map: Texture;
  /** the same coat with fewer and larger marks, for when a hair is thinner than a pixel */
  far?: Texture | null;
  strands: Texture;
  /** how many strand tiles fit across the texture of the body */
  tiles?: number;
}

export function furMaterial(o: FurOptions): MeshStandardNodeMaterial {
  const u = o.uniforms as any,
    tiles = o.tiles ?? 22;
  const m = new MeshStandardNodeMaterial({ roughness: 0.6, metalness: 0 });
  m.name = "fur";
  const coat = attribute("color", "vec4") as any;
  const length = coat.r.mul(LONGEST).mul(u.length);
  // the outermost copy first: what it covers is never shaded again. From far away fewer copies make the same coat
  // In every frame the copies stand somewhere else between one and the next: added up over time they are hairs, and not rows of dots along a hair
  const layers = knob(o.shells, (l) => l.layers) as any,
    copy = float(instanceIndex as any),
    high = varying(copy.greaterThan(layers.sub(0.5)).select(float(-1), float(1).sub(copy.add(throwOf).div(layers))), "v_furHigh") as any,
    h = max(high, 0) as any,
    skin = high.lessThan(0) as any;

  const hairDir = varying(vec3(0), "v_furHair") as any;
  m.positionNode = Fn((_: any, builder: any) => {
    const n = normalize(normalLocal).toVar(),
      t0 = tangentLocal as any;
    const comb = normalize(t0.sub(n.mul(dot(t0, n))).add(vec3(1e-5))).toVar();
    // short hair hugs the skin, long hair can stand and move
    const free = smoothstep(0.1, 0.55, coat.r);
    const wind = modelWorldMatrixInverse.mul(vec4(u.push, 0)).xyz.toVar() as any;
    const gust = sin((time as any).mul(23).add(dot(positionLocal, vec3(61, 47, 83))))
      .mul(0.6)
      .add(sin((time as any).mul(37).sub(dot(positionLocal, vec3(97, 71, 29)))).mul(0.4));
    wind.mulAssign(gust.mul(u.flutter).add(1).mul(free.mul(0.75).add(0.25)));
    // wind that comes from behind the hair lifts it, wind along the hair only presses it down
    const bend = h.mul(h);
    const lift = u.lift.mul(mix(0.6, 1.05, free));
    const tip = normalize(
      n
        .mul(lift)
        .add(comb.mul(float(1).sub(lift.mul(0.6))).mul(bend.mul(0.55).add(0.6)))
        .add(wind.mul(bend).mul(0.8)),
    ).toVar() as any;
    tip.addAssign(n.mul(max(float(0.12).sub(dot(tip, n)), 0))); // never into the skin
    const thick = length.mul(lift);
    // the mesh was measured on the outline of the coat in the photographs, so the skin sits a little inside it
    const off = tip
      .mul(length.mul(h))
      .sub(n.mul(thick.mul(0.5)))
      .toVar();
    hairDir.assign(cameraViewMatrix.mul(modelWorldMatrix.mul(vec4(tip, 0))).xyz);
    if (builder.needsPreviousData()) positionPrevious.addAssign(off);
    return positionLocal.add(off);
  })() as any;

  const st = uv().mul(tiles) as any;
  // hairs thinner than a pixel only flicker: each step away swaps them for tufts twice as wide
  const wide = max(fwidth(st.x), fwidth(st.y)).mul(512 / 4);
  const step = clamp(log2(max(wide, 1e-4)).add(0.8), 0, 5).toVar() as any;
  const k = floor(step),
    f = smoothstep(0.25, 0.75, fract(step));
  const at = (e: any) => (texture(o.strands, st.div(pow(2, e)).add(e.mul(0.37))) as any).level(float(0.6));
  const s = mix(at(k), at(k.add(1)), f).toVar() as any;
  const tuft = (texture(o.strands, st.mul(0.11).add(0.5)) as any).b;
  const bare = smoothstep(0.35, 0.65, varying(coat.g));

  const grown = s.r.mul(mix(0.78, 1.22, tuft)),
    left = grown.sub(pow(h, u.thinning.reciprocal()).mul(0.92)).toVar() as any;
  m.maskNode = skin.or(
    left
      .greaterThan(0)
      .and(bare.lessThan(0.5))
      .and((varying(coat.r) as any).greaterThan(0.012)),
  ) as any;

  const tone = s.g;
  // From the saddle her head is forty pixels wide. Her own stripes turn to brown noise there, so another drawing takes over:
  // same cat, larger marks. Single hairs stop having a colour of their own, and the coat closes over its dark roots.
  // Across a room it is still her own drawing that is seen, with hairs that have lost their colour: the other one has white where she is only pale.
  const away = (o.far ? smoothstep(float(1.3), float(2.5), step) : float(0)).toVar() as any,
    drawn = (o.far ? smoothstep(float(3.6), float(4.4), step) : float(0)) as any;
  const tipColour = (texture(o.map, uv()) as any).rgb.toVar();
  const hairy = float(1).sub(bare);
  const bright = dot(tipColour, vec3(0.2126, 0.7152, 0.0722)).toVar() as any;
  // a tabby hair is dark at the root and straw near the end, and one in three is black all the way: salt and pepper, not beige
  const band = mix(u.root, vec3(mix(float(1.3), float(1.02), smoothstep(0.16, 0.36, bright))), smoothstep(0.15, 0.85, h)); // pale tips are pale already: lifted once more they are cotton wool
  const pepper = mix(
    mix(mix(0.62, 0.38, o.uniforms.bold as any), 1.2, smoothstep(0.2, 0.5, tone)),
    float(1),
    smoothstep(0.42, 0.7, bright),
  );
  // shells blur the drawing a little, the stripes get their black back here
  const ink = clamp(pow(bright.div(0.19), 1), mix(0.32, 0.1, o.uniforms.bold as any), 1.22);
  // The film has blacks of its own now, and with all of these at full strength she was a black cat with white stripes. She is brown with black ones, warm down to her paws:
  // the palest hair is held back, or it takes the blue of the sky and looks like snow
  const warm = (c: any): any =>
    c.mul(vec3(1.13, 0.985, 0.85)).mul(float(1).sub(smoothstep(0.2, 0.5, dot(c, vec3(0.2126, 0.7152, 0.0722))).mul(0.5)));
  const close = warm(tipColour).mul(
    mix(
      vec3(1),
      mix(vec3(1), band, 0.6)
        .mul(mix(1, pepper, 0.5))
        .mul(mix(1, ink, 0.45)),
      hairy,
    ),
  );
  // small pictures of a drawing lose its thin lines first, and in full sun she turned into a beige statuette: the black comes back after them
  const deepen = (c: any): any =>
    c.mul(
      mix(
        float(1),
        clamp(
          pow(dot(c, vec3(0.2126, 0.7152, 0.0722)).div(0.15), mix(1.2, 1.6, o.uniforms.bold as any)),
          mix(0.32, 0.1, o.uniforms.bold as any),
          1.14,
        ),
        hairy,
      ),
    );
  // Her stripes are dark brown, never black: in the darkest photograph of her they are still fur. A coat that the shade closes is a hole in the shape of a cat
  const brown = (c: any): any =>
    c.add(
      (vec3 as any)(0.024, 0.0168, 0.0112)
        .mul(o.uniforms.tan as any)
        .mul(float(1).sub(smoothstep(0.0, 0.085, dot(c, vec3(0.2126, 0.7152, 0.0722)))))
        .mul(hairy),
    );
  m.colorNode = vec4(
    o.far
      ? mix(
          close,
          warm(deepen((texture(o.far, uv()) as any).rgb)).mul(mix(float(1), mix(0.86, 1.08, h).mul(mix(0.94, 1.05, tone)), hairy)),
          drawn,
        )
      : close,
    1,
  ) as any;
  m.colorNode = vec4(brown((m.colorNode as any).rgb), 1) as any;

  // each hair leans its own way: this is what breaks the highlight into threads
  const jitter = vec3(tone.sub(0.5), fract(tone.mul(7.3)).sub(0.5), fract(tone.mul(13.7)).sub(0.5)).mul(mix(0.45, 0.15, away));
  const strand = normalize(normalize(hairDir).add(jitter));
  // deep in the coat little light arrives; the tips keep all of it
  const occ = skin.select(mix(mix(0.55, 0.8, away), float(1), bare), mix(mix(0.46, 0.76, away), 1.06, pow(h, 0.8)));
  // the two highlights belong to single hairs: spread over a tuft they lay a white veil on the black stripes
  const sheen = mix(float(1), float(0.22), away);
  // against the light the outline glows where the coat is thick. A hair about to end stands by itself, and lit as much they were a string of beads
  const alone = skin.select(float(1), mix(float(0.12), float(1), smoothstep(0.04, 0.35, left).mul(smoothstep(1.05, 0.6, h))));
  m.setupLightingModel = () => new FurLighting(strand, h, bare, occ, o.uniforms, sheen, alone) as any;
  // an outline lit from behind is in the shade of its own body unless it is looked up a little outside
  m.receivedShadowPositionNode = positionWorld.add(normalWorld.mul(0.012)) as any;
  return m;
}

/** Turns the body of the GLB into a coat. The body itself stays behind only to cast its shadow, in the common shader. */
export function growFur(
  body: SkinnedMesh,
  o: Omit<FurOptions, "strands" | "uniforms" | "map" | "far"> & Partial<Pick<FurOptions, "strands" | "uniforms" | "map" | "far">>,
) {
  const full: FurOptions = {
      strands: strandTexture(),
      uniforms: furUniforms(),
      ...o,
      map: o.map ?? (body.material as any).map,
      far: o.far ?? (body.material as any).emissiveMap,
    },
    coat = body.clone() as SkinnedMesh & { count: number };
  coat.name = `${body.name}_coat`;
  coat.bind(body.skeleton, body.bindMatrix);
  coat.material = furMaterial(full);
  (coat.material as any).side = DoubleSide;
  coat.count = full.shells + 1;
  body.parent!.add(coat);
  body.geometry = arrange(body.geometry.clone());
  body.material = solid({}, "shade");
  body.userData.shadeOnly = true;
  (coat.material as any).userData.fur = full.uniforms;
  return { coat, uniforms: full.uniforms };
}
