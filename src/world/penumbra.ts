// The sun is a disc half a degree wide: a shadow is sharp at the foot of the pole and soft at the end of it. First a few
// looks at what stands between the floor and the sun, then as much blur as that distance deserves.
import { Compatibility, Vector2, Vector3 } from "three/webgpu";
import * as TSL from "three/tsl";
import { alone, wheel } from "../core/grain.ts";

const {
  Fn,
  If,
  Loop,
  cos,
  float,
  floor,
  interleavedGradientNoise,
  ivec2,
  max,
  normalWorldGeometry,
  property,
  reference,
  renderGroup,
  screenCoordinate,
  sin,
  smoothstep,
  step,
  texture,
  textureLoad,
  uniform,
  vec2,
  vogelDiskSample,
} = TSL as any;
type N = any;
/** Width of the soft edge for every metre between who casts and who receives. In clear air a little more than the disc of the sun; in the haze of a low one, two or three discs. */
export const DISC = 0.0112;

/** WebGL never says how deep a shadow map is, only whether something is nearer than a given depth: one question for each of these distances. */
const RUNGS = [0.3, 1.2, 4, 14, 45, 140];

/** A sheet seen from the sun: where its sides run in the world, metres across and up, metres deep. */
export class Sheet {
  readonly right = uniform(new Vector3(1, 0, 0));
  readonly up = uniform(new Vector3(0, 1, 0));
  readonly sun = uniform(new Vector3(0, 1, 0));
  readonly span = uniform(new Vector2(10, 10));
  readonly deep = uniform(100);
  readonly disc = uniform(DISC);
  /** The sharpest edge, in points of the map: finer than this a grazing sun shows the points. */ readonly least = uniform(1.5);
}

/** Where a shadow is soft, this many touches more than the usual twelve. A handful always: twelve were a honeycomb on a wall that a low sun grazes, and the memory of the picture never let go of it.
 *  Many just after a cut: there is no memory yet, and what a frame draws is what one sees. */
const FEW = 8,
  MANY = 40,
  FRESH = 20;
export const more = uniform(FEW, "int"),
  /** The same for the looks that decide how soft it is; and in those frames nobody takes a short cut: a point whose first looks found nothing was sharp next to one that was not. */ peeks =
    uniform(3, "int"),
  all_ = uniform(0);
let since = FRESH;
/** Called once per frame: did the picture just jump somewhere else? */
export const jumped = (cut: boolean) => {
  since = cut ? 0 : since + 1;
  const k = Math.max(0, Math.min(1, 2 - (2 * since) / FRESH));
  more.value = Math.round(FEW + (MANY - FEW) * k);
  peeks.value = Math.round(3 + 15 * k);
  all_.value = k > 0 ? 1 : 0;
};

/** How far the next pixel is from this one, across and down, in the world. Whoever asks for a shadow writes them first: only there do four pixels still walk together. */
export const stepX = property("vec3", "StepX") as N,
  stepY = property("vec3", "StepY") as N;
/** Metres that a pixel covers on whatever it shows, as the sun sees them. */
const foot = (o: Sheet) => {
  const p = (d: N) => vec2(d.dot(o.right), d.dot(o.up)).length();
  return p(stepX).mul(p(stepY)).sqrt().min(0.05);
};
/** Where frames stand alone every point of the map shows its corners: under each look the pixel shakes by half a point, a different way, and twenty looks together
 *  have no steps and no grain. A graphics card that compares depths by itself has already smoothed them (`still` true); on Android none does. */
const shake =
  (texel: N, still: boolean) =>
  (i: number): N =>
    still
      ? vec2(0)
      : vec2(interleavedGradientNoise(screenCoordinate.xy.add(i * 5.3)), interleavedGradientNoise(screenCoordinate.yx.add(i * 3.7 + 11)))
          .sub(0.5)
          .mul(texel);
const smoothed = (builder: any) => !alone() || builder.renderer.hasCompatibility(Compatibility.TEXTURE_COMPARE);

const GOLDEN = 2.399963;
/** One of `n` points spread over a disc, turned by an angle whose cosine and sine are known already. */
const spread = (i: number, n: number, spin: N): N => {
  const r = Math.sqrt((i + 0.5) / n),
    x = r * Math.cos(i * GOLDEN),
    y = r * Math.sin(i * GOLDEN);
  return vec2(spin.x.mul(x).sub(spin.y.mul(y)), spin.y.mul(x).add(spin.x.mul(y)));
};
/** Of twelve touches the one in the middle and four on the rim come first, of six looks the three farthest out: when they agree there is no edge here, and most of a picture is all sun or all shade. */
const LOOKS = [
    [3, 4, 5],
    [0, 1, 2],
  ],
  TAPS = [
    [0, 5, 7, 9, 11],
    [1, 2, 3, 4, 6, 8, 10],
  ];

/** The filter of one sheet. `widest`: metres of the largest blur. `still`: no dice. What moves takes its shadow along, and the eye cannot add up
 *  frames of a road that has already gone by: grain would stay grain, so its edge is never thinner than what one frame can draw. */
export const penumbra = (
  o: Sheet,
  { looks, taps, widest, still = false }: { looks: number; taps: number; widest: number; still?: boolean },
) =>
  Fn(({ depthTexture, shadowCoord, shadow }: N, builder: any) => {
    const blind = builder.renderer.backend.isWebGLBackend === true;
    const size = reference("mapSize", "vec2", shadow).setGroup(renderGroup) as N,
      texel = vec2(o.span as N)
        .div(size)
        .toVar(),
      n = normalWorldGeometry,
      steep = n.dot(o.sun).max(0.05);
    // the floor itself gets nearer and farther from the sun as the looks move away: a low sun would find it in its own shadow
    const slope = vec2(n.dot(o.right), n.dot(o.up)).div(steep).clamp(-14, 14).div(o.deep).toVar(),
      at = (d: N) => shadowCoord.xy.add(vec2(d.x, d.y.negate()).div(o.span)),
      here = (d: N) => shadowCoord.z.add(d.dot(slope));
    // another turn of the dice in every frame: the eye adds them up. Where frames are not added up dice are a printer's screen on the road: always the same looks, and more of them
    const turn =
        still || alone()
          ? float(0.7)
          : interleavedGradientNoise(screenCoordinate.xy)
              .add(wheel)
              .fract()
              .mul(Math.PI * 2)
              .toVar(),
      sum = float(0).toVar(),
      hits = float(0).toVar(),
      lit = float(1).toVar(),
      stir = shake(texel, !alone()),
      rub = shake(texel, smoothed(builder));
    const thrifty = !still && !blind && !alone(),
      spin = thrifty ? vec2(cos(turn), sin(turn)).toVar() : null;
    const look = (d: N) => {
      const least = widest * 0.8 + 0.03,
        gap = here(d)
          .sub(textureLoad(depthTexture, ivec2(at(d).mul(size))))
          .mul(o.deep)
          .toVar(),
        hit = step(least, gap).toVar();
      sum.addAssign(hit.div(gap.max(least)));
      hits.addAssign(hit);
    };
    if (thrifty) {
      const some = (list: number[]) => {
        for (const i of list) look(spread(i, 6, spin).mul(widest).toVar());
      };
      // straight at the sun, give or take a point of the map: always the same one said "near" on one side of its rim and "far" on the other, and the edge of a shadow was a flight of steps
      look(
        vec2(cos(turn.mul(3)), sin(turn.mul(3)))
          .mul(texel)
          .mul(1.2),
      );
      some(LOOKS[0]);
      If(
        hits
          .greaterThan(0.5)
          .and(hits.lessThan(LOOKS[0].length + 0.5))
          .or(all_.greaterThan(0.5)),
        () => {
          some(LOOKS[1]);
          Loop(peeks, ({ i }: N) => look(vogelDiskSample(i, peeks, turn.mul(2).add(2.1)).mul(widest).toVar()));
        },
      );
    }
    // The first look goes straight to the sun. Without it a thin pole far away was missed by one pixel in three, and each of those drew the hard shadow the others were blurring: a printer's screen
    const n_ = blind ? Math.min(looks, RUNGS.length) : looks;
    if (!thrifty)
      for (let i = blind ? 0 : -1; i < n_; i++) {
        const d = (i < 0 ? vec2(0) : vogelDiskSample(i, n_, turn).mul(widest).add(stir(i))).toVar(),
          least = widest * 0.8 + 0.03;
        if (blind) {
          sum.addAssign(
            float(1)
              .sub(texture(depthTexture, at(d)).compare(here(d).sub(float(RUNGS[i] + least).div(o.deep))))
              .mul(RUNGS[i] - (RUNGS[i - 1] ?? 0)),
          );
          continue;
        }
        const gap = here(d)
            .sub(textureLoad(depthTexture, ivec2(at(d).mul(size))))
            .mul(o.deep)
            .toVar(),
          hit = step(least, gap);
        sum.addAssign(hit.div(gap.max(least)));
        hits.addAssign(hit);
      }
    // Whoever is near counts more than whoever is far (one over the mean of one over the distance): behind a parked car with an aqueduct at the
    // end of the street the plain mean stood half way between the two, and blurred the sun right through the car
    const far = blind ? sum.div(hits.max(1)) : hits.div(sum.max(1e-4));
    // nobody far away: then only the edge of the sheet, for what touches the floor
    const r = max(
        vec2(far.mul(o.disc).mul(0.5).min(widest)),
        still ? texel.max(foot(o)) : alone() ? texel.mul(o.least.max(2)).max(foot(o)) : texel.mul(o.least).max(foot(o)),
      ).toVar(),
      back = max(r.x, r.y).mul(1.1).add(0.012).div(o.deep),
      all = float(0).toVar();
    const tap = (d: N) => all.addAssign(texture(depthTexture, at(d)).compare(here(d).sub(back)));
    if (thrifty) {
      const other = turn.add(1.7).toVar(),
        askew = vec2(cos(other), sin(other)).toVar(),
        first = TAPS[0].length,
        of = float(first).toVar(),
        some = (list: number[]) => {
          for (const i of list) tap(spread(i, 12, askew).mul(r).toVar());
        };
      some(TAPS[0]);
      If(
        all
          .greaterThan(0.01)
          .and(all.lessThan(first - 0.01))
          .or(all_.greaterThan(0.5)),
        () => {
          of.assign(float(more).add(12));
          some(TAPS[1]);
          Loop(more, ({ i }: N) => tap(vogelDiskSample(i, more, turn.mul(2).add(0.6)).mul(r).toVar()));
        },
      );
      lit.assign(all.div(of));
    } else {
      for (let i = 0; i < taps; i++) tap(vogelDiskSample(i, taps, turn.add(1.7)).mul(r).add(rub(i)).toVar());
      lit.assign(all.div(taps));
    }
    if (still || blind) return lit;
    // Averaging every two by two pixels would cut the grain in half for nothing, and it did: but those blocks never move, and whoever rides along with the
    // camera was drawn on graph paper. These dice are thrown so that any three by three pixels agree, which is just what the memory of the picture looks at.
    // where a road turns its back to a low sun it goes dark before the points of the map can be counted on it
    return lit.clamp(0, 1).mul(smoothstep(0.016, 0.075, n.dot(o.sun)));
  }) as N;

/** For the smallest machines: the same softness everywhere, and the same few looks for every pixel. The engine turns them by a different angle in each, which is grain
 *  for an eye that adds up its frames and dots on the road for one that does not. Where the graphics card does not smooth a comparison, sixteen points weighed by hand do. */
export const plain = (o: Sheet, taps = 12) =>
  Fn(({ depthTexture, shadowCoord, shadow }: N, builder: any) => {
    const size = reference("mapSize", "vec2", shadow).setGroup(renderGroup) as N,
      texel = vec2(o.span as N)
        .div(size)
        .toVar(),
      n = normalWorldGeometry,
      slope = vec2(n.dot(o.right), n.dot(o.up)).div(n.dot(o.sun).max(0.05)).clamp(-14, 14).div(o.deep).toVar(),
      all = float(0).toVar();
    if (smoothed(builder)) {
      const r = texel.mul(2.3).max(foot(o)).toVar(),
        back = max(r.x, r.y).mul(1.1).add(0.012).div(o.deep);
      for (let i = 0; i < taps; i++) {
        const d = vogelDiskSample(i, taps, float(0.7)).mul(r).toVar();
        all.addAssign(
          texture(depthTexture, shadowCoord.xy.add(vec2(d.x, d.y.negate()).div(o.span))).compare(shadowCoord.z.add(d.dot(slope)).sub(back)),
        );
      }
      return all.div(taps);
    }
    const st = shadowCoord.xy.mul(size).sub(0.5).toVar(),
      base = floor(st).toVar(),
      f = st.sub(base).toVar(),
      g = f.oneMinus().toVar(),
      f2 = f.mul(f),
      g2 = g.mul(g),
      back = max(texel.x, texel.y).mul(1.6).add(0.012).div(o.deep);
    const weigh = [g2.mul(g).div(6), f2.mul(f.mul(3).sub(6)).add(4).div(6), g2.mul(g.mul(3).sub(6)).add(4).div(6), f2.mul(f).div(6)].map(
      (w) => w.toVar(),
    );
    for (let j = 0; j < 4; j++)
      for (let i = 0; i < 4; i++) {
        const q = vec2(i - 1, j - 1),
          d = q.sub(f).mul(vec2(1, -1)).mul(texel);
        all.addAssign(
          step(shadowCoord.z.add(d.dot(slope)).sub(back), textureLoad(depthTexture, ivec2(base.add(q))))
            .mul(weigh[i].x)
            .mul(weigh[j].y),
        );
      }
    return all;
  }) as N;
