// An iron bar is as thick as a finger: ten metres away it is thinner than a pixel, and a row of them becomes a dance of
// dots. So an upright bar never gets thinner than what the picture can draw: it swells around its own axis as it goes away.
import * as TSL from "three/tsl";
import { grain } from "../../core/grain.ts";

const { Fn, If, abs, attribute, cameraPosition, cameraViewMatrix, clamp, cos, distance, dot, float, floor, fract, mix, positionLocal, positionPrevious, positionWorld, sin, smoothstep, step, varying, vec2, vec3 } = TSL as any;
type N = any;
/** Turns are written in so many steps, and no bar is thicker than twice this. */
const TURNS = 256, MOST = 0.05, THICK = 0.045;
/** How many times a bar may swell: more, and a fence far away would close like a wall. Wire can take more, it stands further apart. */
const SWELL = 1.9, WIRE = 3;

/** For every vertex of a piece, how far it stands from the axis of its bar and a 1. Or, on the narrow side of a board, half
 *  that side along its normal and a 2. Null when nothing in the piece is thin and upright. */
export function bars(pos: Float32Array, nor: Float32Array, idx: ArrayLike<number>): Float32Array | null {
  const n = pos.length / 3, to = Int32Array.from({ length: n }, (_, i) => i), root = (i: number) => { while (to[i] !== i) i = to[i] = to[to[i]]; return i; }; for (let i = 0; i < idx.length; i += 3) { const a = root(idx[i]); to[root(idx[i + 1])] = a; to[root(idx[i + 2])] = a; }
  const sheets = new Map<number, { lo: number[]; hi: number[]; n: number; at: number }>(); for (let i = 0; i < n; i++) { const r = root(i), p = i * 3; let b = sheets.get(r); if (!b) sheets.set(r, (b = { lo: [1e9, 1e9, 1e9], hi: [-1e9, -1e9, -1e9], n: 0, at: i })); for (let k = 0; k < 3; k++) { b.lo[k] = Math.min(b.lo[k], pos[p + k]); b.hi[k] = Math.max(b.hi[k], pos[p + k]); } b.n++; }
  // a pipe is one sheet that goes all the way round. A square bar is made of sheets that know nothing of each other: the axis lies half a width behind each, and it is a bar only if they agree
  const axes = new Map<number, [number, number]>(), agree = new Map<string, number[]>(), sides = new Map<number, [number, number]>();
  for (const [r, { lo, hi, n: many, at }] of sheets) {
    const dx = hi[0] - lo[0], dz = hi[2] - lo[2], x = (lo[0] + hi[0]) / 2, z = (lo[2] + hi[2]) / 2; if (hi[1] - lo[1] < 0.24 || Math.max(dx, dz) > THICK) continue;
    if (many > 7 && Math.min(dx, dz) > 0.006) { axes.set(r, [x, z]); continue; } const p = at * 3, w = Math.hypot(dx, dz), l = Math.hypot(nor[p], nor[p + 2]); if (many !== 4 || w < 0.004 || l < 1e-3 || Math.abs(nor[p + 1]) > 0.1 * l) continue;
    const ax = x - (nor[p] / l) * w * 0.5, az = z - (nor[p + 2] / l) * w * 0.5, k = `${Math.round(ax * 400)}_${Math.round(az * 400)}`; axes.set(r, [ax, az]); sides.set(r, [x - ax, z - az]); agree.set(k, [...(agree.get(k) ?? []), r]);
  }
  for (const l of agree.values()) for (const r of l) (l.length < 3 ? axes : sides).delete(r); if (!axes.size && !sides.size) return null;
  const out = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const r = root(i), a = axes.get(r), b = sides.get(r); if (a) out.set([pos[i * 3] - a[0], pos[i * 3 + 2] - a[1], 1], i * 3); else if (b) out.set([b[0], b[1], 2], i * 3); } return out;
}
/** The same in one number under -1.5, for the second half of `spot`: direction, distance, and one more turn for the side of a board. */
export const slim = (x: number, z: number, kind: number) => -2 - ((Math.round((Math.atan2(z, x) / (2 * Math.PI) + 1) * TURNS) % TURNS) + (kind - 1) * TURNS + Math.min(0.999, Math.hypot(x, z) / MOST));

export const upright = Fn((_: any, b: any) => {
  const code = (attribute("spot", "vec2") as N).y.toVar(), at = (positionLocal as N).toVar();
  If(code.lessThan(-1.5).and(code.greaterThan(-2 - TURNS)), () => {
    const k = code.add(2).negate().toVar(), turn = floor(k).mul((2 * Math.PI) / TURNS), r = fract(k).mul(MOST).toVar(), want = distance(cameraPosition, at).mul(grain).mul(0.78); // half the diagonal of a square bar one pixel and a bit wide
    at.addAssign(vec3(cos(turn), 0, sin(turn)).mul(clamp(want, r, r.mul(mix(WIRE, SWELL, smoothstep(0.0066, 0.0082, r)))).sub(r)));
  });
  if (b.needsPreviousData()) (positionPrevious as N).assign(at); return at;
})() as N;

/** A bar has a side in the sun and one in the shade, and once both fall in one pixel only luck decides which is seen: a
 *  fence would draw arcs of light on itself. So from afar all its sides look the same way, the one that catches as much sun
 *  as the half of a round bar that we see. And the edge of a shutter, a bright thread that breaks into dashes, from afar
 *  looks where its face looks. `sun` points at it. */
export const rounded = (normal: N, sun: N) => {
  const code = (attribute("spot", "vec2") as N).y, k = code.add(2).negate(), slight = step(code, -1.5), edge = step(TURNS, k).mul(slight), turn = floor(k).mul((2 * Math.PI) / TURNS);
  const lean = varying(vec3(cos(turn).mul(edge), sin(turn).mul(edge), fract(k).mul(slight).mul(MOST))) as N, r = lean.z;
  If(r.greaterThan(1e-4), () => {
    const e = vec2(cameraPosition.x.sub(positionWorld.x), cameraPosition.z.sub(positionWorld.z)).toVar(), v = e.div(e.length().max(0.01)).toVar(), pixel = distance(cameraPosition, positionWorld).mul(grain).toVar(), n = vec2(0).toVar(), near = float(1).toVar();
    If(dot(lean.xy, lean.xy).greaterThan(0.5), () => {
      const face = vec2(lean.y.negate(), lean.x).toVar(); n.assign(face.mul(step(0, dot(face, v)).mul(2).sub(1))); near.assign(smoothstep(1, 2.4, abs(dot(lean.xy, v)).mul(r).mul(2).div(pixel)));
    }).Else(() => {
      const L = vec2(sun.x, sun.z).div(vec2(sun.x, sun.z).length().max(1e-3)).toVar(), x = dot(v, L).toVar(), c = x.mul(0.1427).add(0.3927).mul(x).add(0.25).clamp(0, 1).toVar(), across = vec2(L.y.negate(), L.x).toVar();
      n.assign(L.mul(c).add(across.mul(step(0, dot(across, v)).mul(2).sub(1)).mul(float(1).sub(c.mul(c)).sqrt()))); near.assign(smoothstep(2, 4.5, r.mul(Math.SQRT2).div(pixel)));
    });
    normal.assign(mix(cameraViewMatrix.transformDirection(vec3(n.x, 0, n.y)), normal, near).normalize());
  });
};
