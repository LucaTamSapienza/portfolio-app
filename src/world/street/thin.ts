// An iron bar is as thick as a finger: ten metres away it is thinner than a pixel, and a row of them becomes a dance of
// dots. So an upright bar never gets thinner than what the picture can draw: it swells around its own axis as it goes away.
import * as TSL from "three/tsl";
import { grain } from "../../core/grain.ts";

const { Fn, If, abs, attribute, cameraPosition, cameraViewMatrix, clamp, cos, distance, dot, exp2, float, floor, log2, mix, mod, positionLocal, positionPrevious, positionWorld, round, select, sin, smoothstep, step, varying, vec2, vec3 } = TSL as any;
type N = any;
/** No bar is thicker than twice this. */
const MOST = 0.05, THICK = 0.045;
/** How many times a bar may swell: more, and a fence far away would close like a wall. Wire can take more, it stands further apart. */
const SWELL = 1.9, WIRE = 3;
/** Pixels there must be from one bar of a row to the next. With fewer the row beats against the grid of the picture and draws arcs that
 *  are not there: every second bar gives its iron to its neighbour, then every second of those that are left. */
const ROOM = 2.7;
/** Everything a vertex knows of its bar, in one whole number that a float can hold: turn and distance from the axis, which way the row runs, how
 *  far the next one stands, how many times the row can be halved before this one goes, and whether it is a bar or the side of a board. */
const TURNS = 64, AWAY = 64, WAYS = 32, GAPS = 8, HALVES = 4, GAP0 = 0.06, GAP1 = 0.025;

/** What is known of a vertex: `x`, `z` how far it stands from the axis of its bar, and `kind` 1. Or, on the narrow side of a board, half
 *  that side along its normal and a 2. `rx`, `rz`: from a bar to the next one of its row, `nth` in the row. */
export interface Slim { x: number; z: number; kind: 0 | 1 | 2; rx: number; rz: number; nth: number }
const NONE: Slim = { x: 0, z: 0, kind: 0, rx: 0, rz: 0, nth: 0 };
/** Bars that stand in a row, one after the other: gates, railings, fences. They are counted as somebody would who drags a stick along them. */
function rows(axes: Iterable<[number, number]>) {
  interface Bar { x: number; z: number; rx: number; rz: number; nth: number }
  const all = new Map<string, Bar>(), key = (x: number, z: number) => `${Math.round(x * 400)}_${Math.round(z * 400)}`; for (const [x, z] of axes) all.set(key(x, z), { x, z, rx: 0, rz: 0, nth: 0 });
  const left = new Set(all.values()), next = (b: Bar, l: Iterable<Bar>) => { let best: Bar | null = null, far = 0.24; for (const q of l) { const d = Math.hypot(q.x - b.x, q.z - b.z); if (q !== b && d > 0.03 && d < far) { far = d; best = q; } } return best; };
  while (left.size) {
    // from one end: walk one way until nobody is near, then back
    let end: Bar = left.values().next().value!; const seen = new Set([end]); for (;;) { const q = next(end, [...left].filter((o) => !seen.has(o))); if (!q) break; seen.add(q); end = q; }
    for (let b = end, n = 0; ; n++) { left.delete(b); b.nth = n; const q = next(b, left); if (!q) { const p = next(b, all.values()); if (p) { b.rx = p.x - b.x; b.rz = p.z - b.z; } break; } b.rx = q.x - b.x; b.rz = q.z - b.z; b = q; }
  }
  return (x: number, z: number) => all.get(key(x, z));
}

/** Who in a piece is thin and upright, vertex by vertex. Null when nobody is. */
export function bars(pos: Float32Array, nor: Float32Array, idx: ArrayLike<number>): Slim[] | null {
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
  const row = rows(axes.values()); return Array.from({ length: n }, (_, i): Slim => {
    const r = root(i), a = axes.get(r), b = sides.get(r); if (b && !a) return { x: b[0], z: b[1], kind: 2, rx: 0, rz: 0, nth: 0 }; if (!a) return NONE;
    const q = row(a[0], a[1]); return { x: pos[i * 3] - a[0], z: pos[i * 3 + 2] - a[1], kind: 1, rx: q?.rx ?? 0, rz: q?.rz ?? 0, nth: q?.nth ?? 0 };
  });
}
/** The same in one number under -1.5, for the second half of `spot`. */
export const slim = ({ x, z, kind, rx, rz, nth }: Slim) => {
  const gap = Math.hypot(rx, rz), steps = (v: number, n: number) => ((Math.round(v * n) % n) + n) % n; let halves = 0; while (halves < HALVES - 1 && nth % 2 ** (halves + 1) === 0) halves++;
  return -2 - (steps(Math.atan2(z, x) / (2 * Math.PI), TURNS) + TURNS * (Math.min(AWAY - 1, Math.round((Math.hypot(x, z) / MOST) * (AWAY - 1))) + AWAY * (steps(Math.atan2(rz, rx) / Math.PI, WAYS) + WAYS * ((gap ? Math.min(GAPS - 1, Math.max(1, Math.round((gap - GAP0) / GAP1) + 1)) : 0) + GAPS * (halves + HALVES * (kind - 1))))));
};
/** Reads that number back, one piece after the other. */
const read = (code: N) => { const k = round(code.add(2).negate()).max(0).toVar(), take = (n: number) => { const v = mod(k, n).toVar(); k.assign(floor(k.add(0.5).div(n))); return v; }; return { turn: take(TURNS).mul((2 * Math.PI) / TURNS), r: take(AWAY).mul(MOST / (AWAY - 1)).toVar(), way: take(WAYS).mul(Math.PI / WAYS), gap: take(GAPS), halves: take(HALVES), side: k }; };

export const upright = Fn((_: any, b: any) => {
  const code = (attribute("spot", "vec2") as N).y.toVar(), at = (positionLocal as N).toVar();
  If(code.lessThan(-1.5), () => {
    const { turn, r, way, gap, halves, side } = read(code); If(side.lessThan(0.5), () => {
      const out = vec3(cos(turn), 0, sin(turn)).toVar(), pixel = distance(cameraPosition, at).mul(grain).toVar(), v = at.xz.sub(cameraPosition.xz).toVar(), want = pixel.mul(0.78), share = float(1).toVar(); // half the diagonal of a square bar one pixel and a bit wide
      If(gap.greaterThan(0.5), () => {
        const seen = abs(v.x.mul(sin(way)).sub(v.y.mul(cos(way)))).div(v.length().max(0.01)).mul(gap.sub(1).mul(GAP1).add(GAP0)), many = log2(pixel.mul(ROOM).div(seen.max(1e-4))).clamp(0, HALVES - 1).toVar(), whole = floor(many).toVar(), part = many.sub(whole).toVar();
        share.assign(exp2(whole).mul(select(halves.greaterThan(whole.add(0.5)), part.add(1), select(halves.greaterThan(whole.sub(0.5)), part.oneMinus().max(step(HALVES - 1.5, halves)), 0))));
      });
      const own = r.mul(share).toVar(); at.addAssign(out.mul(clamp(want, own, own.mul(mix(WIRE, SWELL, smoothstep(0.0066, 0.0082, r)))).sub(r)));
    });
  });
  if (b.needsPreviousData()) (positionPrevious as N).assign(at); return at;
})() as N;

/** A bar has a side in the sun and one in the shade, and once both fall in one pixel only luck decides which is seen: a
 *  fence would draw arcs of light on itself. So from afar all its sides look the same way, the one that catches as much sun
 *  as the half of a round bar that we see. And the edge of a shutter, a bright thread that breaks into dashes, from afar
 *  looks where its face looks. `sun` points at it. Gives back how much of all this was done: somebody who looks at a bar against
 *  the light sees a hair of sun on its rim, and spread over the whole bar that hair would make a fence of embers. */
export const rounded = (normal: N, sun: N) => {
  const lean = varying(Fn(() => { const code = (attribute("spot", "vec2") as N).y, { turn, r, side } = read(code), slight = step(code, -1.5), edge = side.mul(slight); return vec3(cos(turn).mul(edge), sin(turn).mul(edge), r.mul(slight)); })()) as N, r = lean.z, merged = float(0).toVar();
  If(r.greaterThan(1e-4), () => {
    const e = vec2(cameraPosition.x.sub(positionWorld.x), cameraPosition.z.sub(positionWorld.z)).toVar(), v = e.div(e.length().max(0.01)).toVar(), pixel = distance(cameraPosition, positionWorld).mul(grain).toVar(), n = vec2(0).toVar(), near = float(1).toVar();
    If(dot(lean.xy, lean.xy).greaterThan(0.5), () => {
      const face = vec2(lean.y.negate(), lean.x).toVar(); n.assign(face.mul(step(0, dot(face, v)).mul(2).sub(1))); near.assign(smoothstep(1, 2.4, abs(dot(lean.xy, v)).mul(r).mul(2).div(pixel)));
    }).Else(() => {
      const L = vec2(sun.x, sun.z).div(vec2(sun.x, sun.z).length().max(1e-3)).toVar(), x = dot(v, L).toVar(), c = x.mul(0.1427).add(0.3927).mul(x).add(0.25).clamp(0, 1).toVar(), across = vec2(L.y.negate(), L.x).toVar();
      n.assign(L.mul(c).add(across.mul(step(0, dot(across, v)).mul(2).sub(1)).mul(float(1).sub(c.mul(c)).sqrt()))); near.assign(smoothstep(2, 4.5, r.mul(Math.SQRT2).div(pixel)));
    });
    normal.assign(mix(cameraViewMatrix.transformDirection(vec3(n.x, 0, n.y)), normal, near).normalize()); merged.assign(near.oneMinus());
  }); return merged;
};
