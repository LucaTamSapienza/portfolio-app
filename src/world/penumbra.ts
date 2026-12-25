// The sun is a disc half a degree wide: a shadow is sharp at the foot of the pole and soft at the end of it. First a few
// looks at what stands between the floor and the sun, then as much blur as that distance deserves.
import { Vector2, Vector3 } from "three/webgpu";
import * as TSL from "three/tsl";
import { luck } from "../core/grain.ts";

const { Fn, dFdx, dFdy, float, interleavedGradientNoise, ivec2, max, normalWorldGeometry, positionWorld, reference, renderGroup, screenCoordinate, smoothstep, step, texture, textureLoad, uniform, vec2, vogelDiskSample } = TSL as any;
type N = any;
/** Width of the soft edge for every metre between who casts and who receives. In clear air a little more than the disc of the sun; in the haze of a low one, two or three discs. */
export const DISC = 0.0112;

/** WebGL never says how deep a shadow map is, only whether something is nearer than a given depth: one question for each of these distances. */
const RUNGS = [0.3, 1.2, 4, 14, 45, 140];

/** A sheet seen from the sun: where its sides run in the world, metres across and up, metres deep. */
export class Sheet {
  readonly right = uniform(new Vector3(1, 0, 0)); readonly up = uniform(new Vector3(0, 1, 0)); readonly sun = uniform(new Vector3(0, 1, 0)); readonly span = uniform(new Vector2(10, 10)); readonly deep = uniform(100); readonly disc = uniform(DISC); /** The sharpest edge, in points of the map: finer than this a grazing sun shows the points. */ readonly least = uniform(0.8);
}

/** Metres that a pixel covers on whatever it shows, as the sun sees them. */
const foot = (o: Sheet) => { const p = vec2(positionWorld.dot(o.right), positionWorld.dot(o.up)); return dFdx(p).length().mul(dFdy(p).length()).sqrt().min(0.05); };
/** The filter of one sheet. `widest`: metres of the largest blur. `still`: no dice. What moves takes its shadow along, and the eye cannot add up
 *  frames of a road that has already gone by: grain would stay grain, so its edge is never thinner than what one frame can draw. */
export const penumbra = (o: Sheet, { looks, taps, widest, still = false }: { looks: number; taps: number; widest: number; still?: boolean }) => Fn(({ depthTexture, shadowCoord, shadow }: N, builder: any) => {
  const blind = builder.renderer.backend.isWebGLBackend === true;
  const size = reference("mapSize", "vec2", shadow).setGroup(renderGroup) as N, texel = vec2(o.span as N).div(size).toVar(), n = normalWorldGeometry, steep = n.dot(o.sun).max(0.05);
  // the floor itself gets nearer and farther from the sun as the looks move away: a low sun would find it in its own shadow
  const slope = vec2(n.dot(o.right), n.dot(o.up)).div(steep).clamp(-14, 14).div(o.deep).toVar(), at = (d: N) => shadowCoord.xy.add(vec2(d.x, d.y.negate()).div(o.span)), here = (d: N) => shadowCoord.z.add(d.dot(slope));
  // another turn of the dice in every frame: the eye adds them up
  const turn = still ? float(0.7) : interleavedGradientNoise(screenCoordinate.xy).add(luck).fract().mul(Math.PI * 2).toVar(), sum = float(0).toVar(), hits = float(0).toVar(), lit = float(1).toVar();
  for (let i = 0; i < looks; i++) {
    const d = vogelDiskSample(i, looks, turn).mul(widest).toVar(), least = widest * 0.8 + 0.03;
    if (blind) { sum.addAssign(float(1).sub(texture(depthTexture, at(d)).compare(here(d).sub(float(RUNGS[i] + least).div(o.deep)))).mul(RUNGS[i] - (RUNGS[i - 1] ?? 0))); continue; }
    const gap = here(d).sub(textureLoad(depthTexture, ivec2(at(d).mul(size)))).mul(o.deep).toVar(), hit = step(least, gap); sum.addAssign(hit.div(gap.max(least))); hits.addAssign(hit);
  }
  // Whoever is near counts more than whoever is far (one over the mean of one over the distance): behind a parked car with an aqueduct at the
  // end of the street the plain mean stood half way between the two, and blurred the sun right through the car
  const far = blind ? sum.div(hits.max(1)) : hits.div(sum.max(1e-4));
  // nobody far away: then only the edge of the sheet, for what touches the floor
  const r = max(vec2(far.mul(o.disc).mul(0.5).min(widest)), still ? texel.max(foot(o)) : texel.mul(o.least)).toVar(), back = max(r.x, r.y).mul(1.1).add(0.012).div(o.deep), all = float(0).toVar();
  for (let i = 0; i < taps; i++) { const d = vogelDiskSample(i, taps, turn.add(1.7)).mul(r).toVar(); all.addAssign(texture(depthTexture, at(d)).compare(here(d).sub(back))); }
  lit.assign(all.div(taps)); if (still || blind) return lit;
  // Averaging every two by two pixels would cut the grain in half for nothing, and it did: but those blocks never move, and whoever rides along with the
  // camera was drawn on graph paper. These dice are thrown so that any three by three pixels agree, which is just what the memory of the picture looks at.
  // where a road turns its back to a low sun it goes dark before the points of the map can be counted on it
  return lit.clamp(0, 1).mul(smoothstep(0.012, 0.06, n.dot(o.sun)));
}) as N;
