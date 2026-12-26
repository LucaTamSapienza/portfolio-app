// The sun of a room, as it comes in through three windows with their blinds half shut. The room has its stripes already, painted by
// Cycles; whoever walks into it has to wear the same ones, or he is a cut-out in front of a photograph.
import { Matrix4, Vector3 } from "three/webgpu";
import * as TSL from "three/tsl";

const { Fn, abs, dot, float, fract, max, positionWorld, smoothstep, uniform, vec3, vec4 } = TSL as any;
type N = any;
/** The same numbers as in tools/blender/sets/office.py and lamps.py: the way the light travels, then middle, half width and half the height of
 *  a slat as the sun sees it, for each window; the sill and the top; metres between two slats, and from the top to the first one. */
const WAY = [-0.33, -0.044, 1] as const, PANES = [[3, 1.25, 0.0176], [0, 1.25, 0.0162], [-3, 1.25, 0.0218]] as const, SILL = 0.42, HEAD = 2.7, PITCH = 0.0805, FIRST = 0.085, PLANE = -0.045;
/** The desk with its screen that stands between the middle window and whoever shoots: how far from the glass, from where to where, how high. Under it no stripes: on
 *  the folds of a pair of jeans they made a kilt. */
const DESK = { z: 1.3, x: [-0.15, 1.6], top: 1.03 } as const;
/** Half a disc of the sun, in metres for every metre from the slats. */
const SOFT = 0.0015;

/** 0 in the street, 1 while the picture is taken inside. */
export const within = uniform(0) as N;
const into = uniform(new Matrix4()) as N;
/** How much of the sun gets through the blinds and reaches this point, 0 to 1. */
export const stripes = Fn(() => {
  const p = into.mul(vec4(positionWorld, 1)).xyz.toVar(), k = p.z.sub(PLANE).toVar(), x = p.x.sub(k.mul(WAY[0])).toVar(), y = p.y.sub(k.mul(WAY[1])).toVar(), w = k.max(0).mul(SOFT).add(0.0012).toVar(), sum = float(0).toVar();
  const gap = abs(fract(float(HEAD - FIRST).sub(y).div(PITCH).add(0.5)).sub(0.5)).mul(PITCH).toVar(), open = smoothstep(w.negate(), w, y.sub(SILL + 0.06)).mul(smoothstep(w.negate(), w, float(HEAD - 0.085).sub(y)));
  // a post in the middle of each window, a frame around it
  for (const [c, half, slat] of PANES) { const d = abs(x.sub(c)); sum.addAssign(smoothstep(w.negate(), w, float(half - 0.06).sub(d)).mul(smoothstep(w.negate(), w, d.sub(0.04))).mul(smoothstep(w.negate(), w, gap.sub(slat)))); }
  const past = p.z.sub(DESK.z).toVar(), dx = p.x.sub(past.mul(WAY[0])), dy = p.y.sub(past.mul(WAY[1])), hid = smoothstep(-0.01, 0.01, past).mul(smoothstep(-0.02, 0.02, dx.sub(DESK.x[0]))).mul(smoothstep(-0.02, 0.02, float(DESK.x[1]).sub(dx))).mul(smoothstep(-0.015, 0.015, float(DESK.top).sub(dy)));
  return sum.mul(open).mul(smoothstep(0, 0.1, k)).mul(hid.oneMinus());
});
/** How bright the three lamps of the room are now, bulb, screens and sun; and how much of what the sun channel holds is not sun but what the floor and the walls threw back. */
export const strengths = uniform(new Vector3(1, 1, 1)) as N; const BOUNCED = 0.075;
/** Whoever stands in a painted room takes the sun off its walls and nothing else: where the blind, a desk or a chair already keep it out there is nothing to take, and a
 *  shadow over a shadow is one shadow. What is painted there says it better than any formula, so it is read again. `material`: the one being built; null when it has no painted
 *  light. Gives back the share of light that stays with somebody in the way. */
export function spared(material: any): N | null {
  let paint: N = null; material?.lightMapNode?.traverse?.((n: any) => { if (!paint && n.isTextureNode && !n.isCubeTextureNode && n.slot) paint = n; }); if (!paint) return null;
  const e = vec3(paint.rgb).mul(strengths).toVar(), all = dot(e, vec3(1)).max(1e-4); return float(1).sub(max(e.z.sub(strengths.z.mul(BOUNCED)), 0).div(all)).toVar();
}
/** The room that has the sun in it now, as its place in the world, or null. Gives back where that sun stands. */
export function letIn(room: Matrix4 | null, toward = new Vector3()): Vector3 {
  within.value = room ? 1 : 0; if (room) { into.value.copy(room).invert(); toward.set(-WAY[0], -WAY[1], -WAY[2]).transformDirection(room); } return toward;
}
