// Strangers. A dozen bodies and some thirty moves in one file (tools/blender/folk), dressed here in whatever colour the day asks for.
// They are drawn by the shader Luca already wears; the bones of a move are worked out once, and a frame only mixes two of them,
// and only for whoever is in the picture.
import { Bone, BufferAttribute, BufferGeometry, Matrix4, Mesh, Skeleton, SkinnedMesh, Sphere, Vector3, type Object3D } from "three/webgpu";
import { arrange, clear, solid, type Soft } from "../core/matter.ts";
import { clamp, damp, smooth, wrap } from "../core/math.ts";
import { pack } from "../core/pack.ts";
import { smear, under } from "../fx/patches.ts";
import type { Ground } from "../world/layout.ts";

type RGB = readonly [number, number, number];
/** Linear, as every other colour of a surface here. */
export interface Wear { skin?: RGB; hair?: RGB; top?: RGB; legs?: RGB; shoe?: RGB; second?: RGB; tights?: RGB }
interface Lod { n: number; f: number; p: number; nor: number; s: number; r: number; j: number; w: number; i: number }
interface Cast { H: number[]; tall: number; lod: [Lod, Lod]; hand?: [number[], number[]]; parent?: number[] }
interface Move { n: number; b: number; fps: number; stride: number; q: number; p: number }
/** A move on one body: for every moment, three rows of four numbers for every bone. */
export interface Dance { m: Float32Array; n: number; b: number; seconds: number; /** Metres that one turn of the loop covers. */ stride: number }
export type CastName = "man" | "jacket" | "big" | "elder" | "youth" | "suit" | "runner" | "woman" | "lady" | "girl" | "tourist" | "dog";
const HIP = 0.995, SKIN: RGB = [0.35, 0.205, 0.145], PLAIN: Required<Wear> = { skin: SKIN, hair: [0.03, 0.022, 0.017], top: [0.1, 0.12, 0.16], legs: [0.05, 0.06, 0.085], shoe: [0.05, 0.04, 0.032], second: [0.3, 0.28, 0.24], tights: [0.022, 0.022, 0.026] }, EYE: RGB = [0.5, 0.47, 0.44];
const L_HAND = 9, R_HAND = 17, NECK = 4, HEAD = 5;

/** What somebody carries, drawn round the hand that holds it at a given moment of the move: up is up, in front is in front. */
export class Things {
  p: number[] = []; n: number[] = []; c: number[] = []; i: number[] = []; b: number[] = [];
  constructor(readonly l: Vector3, readonly r: Vector3) {}
  private sew(ring: Vector3[][], out: (v: Vector3, j: number, i: number) => Vector3, col: RGB, bone: number, close = true) { const o = this.p.length / 3, m = ring[0].length; ring.forEach((row, j) => row.forEach((v, i) => { const n = out(v, j, i).normalize(); this.p.push(v.x, v.y, v.z); this.n.push(n.x, n.y, n.z); this.c.push(col[0], col[1], col[2]); this.b.push(bone); })); for (let j = 0; j + 1 < ring.length; j++) for (let i = 0; i < (close ? m : m - 1); i++) { const a = o + j * m + i, b = o + j * m + ((i + 1) % m); this.face(a, b, a + m); this.face(b, b + m, a + m); } return this; }
  /** A side looks where its corners look, whichever way round it was drawn: inside out, a bag in the shade is lit by the sun behind it. */
  private face(a: number, b: number, c: number) { const { p, n } = this, d = (i: number, k: number) => p[i * 3 + k] - p[a * 3 + k], x = d(b, 1) * d(c, 2) - d(b, 2) * d(c, 1), y = d(b, 2) * d(c, 0) - d(b, 0) * d(c, 2), z = d(b, 0) * d(c, 1) - d(b, 1) * d(c, 0), out = [a, b, c].reduce((s, i) => s + x * n[i * 3] + y * n[i * 3 + 1] + z * n[i * 3 + 2], 0); if (out < 0) this.i.push(a, c, b); else this.i.push(a, b, c); }
  /** A stick, or a cone, or a cup. */
  rod(a: Vector3, b: Vector3, r0: number, r1: number, col: RGB, bone: number, n = 6) { const d = b.clone().sub(a).normalize(), u = new Vector3(Math.abs(d.y) > 0.9 ? 1 : 0, Math.abs(d.y) > 0.9 ? 0 : 1, 0).cross(d).normalize(), v = d.clone().cross(u), at = (c: Vector3, r: number) => Array.from({ length: n }, (_, i) => c.clone().addScaledVector(u, Math.cos((i / n) * 6.283) * r).addScaledVector(v, Math.sin((i / n) * 6.283) * r)); return this.sew([at(a, 0.0004), at(a, r0), at(b, r1), at(b, 0.0004)], (p, j) => p.clone().sub(j < 2 ? a : b).addScaledVector(d, j === 0 ? -0.02 : j === 3 ? 0.02 : 0), col, bone); }
  /** A rounded lump, wider or taller as one likes. */
  lump(c: Vector3, x: number, y: number, z: number, col: RGB, bone: number, square = 1, n = 8) { const ring = Array.from({ length: 6 }, (_, j) => Array.from({ length: n }, (_, i) => { const e = (j / 5 - 0.5) * Math.PI, a = (i / n) * 6.283, k = (v: number) => Math.sign(v) * Math.abs(v) ** square; return new Vector3(c.x + k(Math.cos(e)) * k(Math.cos(a)) * x, c.y + k(Math.sin(e)) * y, c.z + k(Math.cos(e)) * k(Math.sin(a)) * z); })); return this.sew(ring, (v) => new Vector3((v.x - c.x) / x, (v.y - c.y) / y, (v.z - c.z) / z), col, bone); }
  /** A thin plate: a telephone. `u` runs along its width, `v` along its height. */
  slab(c: Vector3, u: Vector3, v: Vector3, w: number, h: number, d: number, col: RGB, bone: number) { const n = u.clone().cross(v), at = (a: number, b: number, k: number) => c.clone().addScaledVector(u, a * w).addScaledVector(v, b * h).addScaledVector(n, k * d), ring = (k: number, f: number) => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => at(a * f, b * f, k)); return this.sew([ring(-1, 0.02), ring(-1, 1), ring(1, 1), ring(1, 0.02)], (p, j, i) => (j === 0 || j === 3 ? n.clone().multiplyScalar(j ? 1 : -1) : p.clone().sub(c).addScaledVector(n, j === 1 ? -0.03 : 0.03).addScaledVector(u, i % 3 ? 0.001 : -0.001)), col, bone); }
}
export type Kit = (t: Things, wear: Required<Wear>) => void;
const v3 = (x: number, y: number, z: number) => new Vector3(x, y, z), from = (o: Vector3, x: number, y: number, z: number) => new Vector3(o.x + x, o.y + y, o.z + z);
const PAPER: RGB = [0.55, 0.52, 0.46], DARK: RGB = [0.022, 0.022, 0.025], WOOD: RGB = [0.30, 0.17, 0.08];
/** Where a telephone is, given the two hands: its middle, its width, its height. The glass looks along u x v, at whoever holds it. */
function pane(kit: string | undefined, l: Vector3, r: Vector3) { return kit === "phone" ? { c: from(r, 0.03, 0.035, 0.02), u: v3(-1, 0, 0), v: v3(0, 0.62, 0.785), w: 0.033, h: 0.069 } : kit === "camera" ? { c: from(l.clone().add(r).multiplyScalar(0.5), 0, 0.03, 0.02), u: v3(-1, 0, 0), v: v3(0, 1, 0), w: 0.07, h: 0.032 } : null; }
export const KITS = {
  phone: (t) => { const q = pane("phone", t.l, t.r)!; t.slab(q.c, q.u, q.v, 0.036, 0.074, 0.004, DARK, R_HAND); },
  camera: (t) => { const q = pane("camera", t.l, t.r)!; t.slab(q.c, q.u, q.v, 0.074, 0.036, 0.004, DARK, R_HAND); },
  cup: (t) => { const c = from(t.r, 0.02, 0.01, 0.02); t.rod(from(c, 0, -0.022, 0), from(c, 0, 0.035, 0), 0.018, 0.03, [0.62, 0.6, 0.56], R_HAND, 8); },
  bags: (t, w) => { for (const [h, b, c] of [[t.l, L_HAND, w.second], [t.r, R_HAND, PAPER]] as const) { t.lump(from(h, 0, -0.27, 0), 0.075, 0.15, 0.13, c, b, 0.6, 10); for (const s of [-0.045, 0.045]) t.rod(from(h, 0, -0.005, 0), from(h, 0, -0.14, s * 1.6), 0.004, 0.012, c, b, 4); } },
  shopper: (t, w) => { t.lump(from(t.l, 0, -0.27, 0), 0.07, 0.16, 0.14, w.second, L_HAND, 0.6, 10); for (const s of [-0.045, 0.045]) t.rod(from(t.l, 0, -0.005, 0), from(t.l, 0, -0.14, s * 1.6), 0.004, 0.012, w.second, L_HAND, 4); },
  roses: (t) => { const c = from(t.l, -0.05, 0.03, 0.02); let k = 0; for (let j = 0; j < 14; j++) { const a = j * 2.4, r = 0.028 * Math.sqrt(j), top = from(c, 0.06 + Math.cos(a) * r * 1.5, 0.27 + ((k = (k * 7 + 3) % 10) - 5) * 0.004, 0.03 + Math.sin(a) * r * 1.5); if (j % 2) t.rod(from(c, 0, -0.16, 0), top, 0.004, 0.004, [0.03, 0.08, 0.025], L_HAND, 3); t.lump(top, 0.021, 0.026, 0.021, j % 5 === 4 ? [0.5, 0.42, 0.36] : [0.33, 0.008, 0.012], L_HAND, 1, 5); } t.rod(from(c, 0, -0.15, 0), from(c, 0.05, 0.2, 0.025), 0.02, 0.09, [0.42, 0.42, 0.4], L_HAND, 7); const q = from(t.r, 0, 0.02, 0.01); t.rod(from(q, 0, -0.16, -0.02), from(q, 0, 0.2, 0.05), 0.003, 0.003, [0.03, 0.08, 0.025], R_HAND, 3); t.lump(from(q, 0, 0.22, 0.055), 0.022, 0.028, 0.022, [0.33, 0.008, 0.012], R_HAND, 1, 6); },
  broom: (t) => { const a = from(t.r, 0, 0, 0), b = from(t.l, 0, 0, 0), d = b.clone().sub(a).normalize(), foot = b.clone().addScaledVector(d, Math.max(0.1, (b.y - 0.13) / Math.max(-d.y, 0.3))); t.rod(a.clone().addScaledVector(d, -0.28), foot, 0.012, 0.012, WOOD, L_HAND, 5); t.rod(foot, from(foot, d.x * 0.05, -0.12, d.z * 0.05), 0.03, 0.085, [0.3, 0.24, 0.1], L_HAND, 7); },
  beater: (t) => { const a = from(t.r, 0, 0, 0), d = v3(0.05, -0.12, 1).normalize(), e = a.clone().addScaledVector(d, 0.42); t.rod(a.clone().addScaledVector(d, -0.08), e, 0.009, 0.008, WOOD, R_HAND, 5); t.lump(e.clone().addScaledVector(d, 0.11), 0.09, 0.012, 0.12, [0.36, 0.22, 0.1], R_HAND, 1, 9); },
} satisfies Record<string, Kit>;

class Limbs extends Skeleton { constructor(n: number, readonly write: (m: Float32Array) => void) { super(Array(n).fill(new Bone()), Array(n).fill(new Matrix4())); } update() { this.write(this.boneMatrices as Float32Array); if (this.boneTexture) this.boneTexture.needsUpdate = true; } }

export class Folk {
  private static made: Promise<Folk | null> | null = null;
  /** The same people serve every place. */
  static come() { return (this.made ??= pack.get("props/folk.bin").then((b) => new Folk(b)).catch(() => null)); }
  readonly casts: Record<string, Cast>; readonly moves: Record<string, Move>; private parent: number[]; private base: number; readonly skin = solid({ rough: 0.88, specular: 0.4 }, "folk"); private dances = new Map<string, Dance>(); private shapes = new Map<string, BufferGeometry>();
  constructor(readonly raw: ArrayBuffer) { const n = new DataView(raw).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, n))); this.casts = h.casts; this.moves = h.moves; this.parent = h.parent; this.base = 4 + n; this.skin.userData.shared = true; }

  /** The bones of a body through a move. */
  dance(cast: CastName, move: string): Dance {
    const key = `${cast}|${move}`, had = this.dances.get(key); if (had) return had; const c = this.casts[cast], v = this.moves[move], P = c.parent ?? this.parent, H = c.H, q = new Int16Array(this.raw, this.base + v.q, v.n * v.b * 4), o = new Int16Array(this.raw, this.base + v.p, v.n * 3), m = new Float32Array(v.n * v.b * 12), k = c.parent ? 1 : H[1] / HIP, at = new Float32Array(v.b * 3);
    for (let f = 0; f < v.n; f++) for (let b = 0; b < v.b; b++) {
      const i = (f * v.b + b) * 4, x = q[i] / 32767, y = q[i + 1] / 32767, z = q[i + 2] / 32767, w = q[i + 3] / 32767, d = (f * v.b + b) * 12, p = P[b], hx = H[b * 3], hy = H[b * 3 + 1], hz = H[b * 3 + 2];
      m[d] = 1 - 2 * (y * y + z * z); m[d + 1] = 2 * (x * y - z * w); m[d + 2] = 2 * (x * z + y * w); m[d + 4] = 2 * (x * y + z * w); m[d + 5] = 1 - 2 * (x * x + z * z); m[d + 6] = 2 * (y * z - x * w); m[d + 8] = 2 * (x * z - y * w); m[d + 9] = 2 * (y * z + x * w); m[d + 10] = 1 - 2 * (x * x + y * y);
      if (p < 0) { at[0] = hx + (o[f * 3] / 1e4) * k; at[1] = hy + (o[f * 3 + 1] / 1e4) * k; at[2] = hz + (o[f * 3 + 2] / 1e4) * k; }
      else { const e = (f * v.b + p) * 12; for (let r = 0; r < 3; r++) at[b * 3 + r] = m[e + r * 4] * hx + m[e + r * 4 + 1] * hy + m[e + r * 4 + 2] * hz + m[e + r * 4 + 3]; }
      for (let r = 0; r < 3; r++) m[d + r * 4 + 3] = at[b * 3 + r] - (m[d + r * 4] * hx + m[d + r * 4 + 1] * hy + m[d + r * 4 + 2] * hz);
    }
    const out = { m, n: v.n, b: v.b, seconds: v.n / v.fps, stride: v.stride * k }; this.dances.set(key, out); return out;
  }
  /** Where the hollow of a hand is, in the pose the body is born in. */
  palm(cast: CastName, s: 0 | 1) { const h = this.casts[cast].hand![s]; return v3(h[0] + (h[12] - h[0]) * 0.85 + h[9] * 0.035, h[1] + (h[13] - h[1]) * 0.85 + h[10] * 0.035, h[2] + (h[14] - h[2]) * 0.85 + h[11] * 0.035); }
  shape(cast: CastName, lod: 0 | 1, wear: Wear, kit?: keyof typeof KITS, hold?: string): BufferGeometry {
    const w = { ...PLAIN, ...wear }, key = JSON.stringify([cast, lod, w, kit]), had = this.shapes.get(key); if (had) return had; const c = this.casts[cast], l = c.lod[lod], R = this.raw, B = this.base, dog = cast === "dog";
    const p = new Int16Array(R, B + l.p, l.n * 3), nor = new Int8Array(R, B + l.nor, l.n * 3), s = new Uint8Array(R, B + l.s, l.n * 3), r = new Uint8Array(R, B + l.r, l.n), j = new Uint8Array(R, B + l.j, l.n * 4), k = new Uint8Array(R, B + l.w, l.n * 4), i = new Uint16Array(R, B + l.i, l.f), t = new Things(v3(0, 0, 0), v3(0, 0, 0)), back: Matrix4[] = [];
    if (kit && hold && c.hand) { const d = this.dance(cast, hold); for (const [b, s, q] of [[L_HAND, 0, t.l], [R_HAND, 1, t.r]] as const) { const e = d.m, o = b * 12, M = new Matrix4().set(e[o], e[o + 1], e[o + 2], e[o + 3], e[o + 4], e[o + 5], e[o + 6], e[o + 7], e[o + 8], e[o + 9], e[o + 10], e[o + 11], 0, 0, 0, 1); q.copy(this.palm(cast, s)).applyMatrix4(M); back[b] = M.invert(); } (KITS[kit] as Kit)(t, w); }
    const n = l.n + t.p.length / 3, pos = new Float32Array(n * 3), no = new Float32Array(n * 3), col = new Float32Array(n * 3), idx = new Uint8Array(n * 4), wt = new Uint8Array(n * 4), paint: RGB[] = dog ? [w.top, w.second, [0.02, 0.018, 0.016]] : [w.skin, w.hair, w.top, w.legs, w.shoe, w.second, EYE, w.tights];
    for (let a = 0; a < l.n * 3; a++) { pos[a] = p[a] / 1e4; no[a] = nor[a] / 127; col[a] = clamp((paint[r[(a / 3) | 0]][a % 3] * s[a]) / 128, 0.012, 0.8); } idx.set(j); wt.set(k); const q = v3(0, 0, 0), m = v3(0, 0, 0);
    for (let a = l.n; a < n; a++) { const e = a - l.n, b = t.b[e], M = back[b]; q.set(t.p[e * 3], t.p[e * 3 + 1], t.p[e * 3 + 2]).applyMatrix4(M).toArray(pos, a * 3); m.set(t.n[e * 3], t.n[e * 3 + 1], t.n[e * 3 + 2]).transformDirection(M).toArray(no, a * 3); col.set([t.c[e * 3], t.c[e * 3 + 1], t.c[e * 3 + 2]], a * 3); idx[a * 4] = b; wt[a * 4] = 255; }
    const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(pos, 3)); g.setAttribute("normal", new BufferAttribute(no, 3)); g.setAttribute("color", new BufferAttribute(col, 3)); g.setAttribute("skinIndex", new BufferAttribute(idx, 4)); g.setAttribute("skinWeight", new BufferAttribute(wt, 4, true)); g.setIndex(new BufferAttribute(Uint16Array.from([...i, ...t.i.map((x) => x + l.n)]), 1)); arrange(g); g.userData.thin = true; g.boundingSphere = new Sphere(v3(0, 0.9, 0), 1.3); this.shapes.set(key, g); return g;
  }
}

export interface Look { cast: CastName; wear?: Wear; tall?: number; kit?: keyof typeof KITS }
/** One of them. `x y z yaw` are plain numbers: whoever directs him writes there. */
export class Person {
  readonly mesh: SkinnedMesh; x = 0; y = 0; z = 0; yaw = 0; /** How far the head is turned, and how far it would like to be. */ head = 0; want = 0; nod = 0;
  private a: Dance; private b: Dance | null = null; private pa: number; private pb = 0; private mix = 0; private fade = 3; private n: number; private fine: BufferGeometry; private far: BufferGeometry; readonly size: number; move: string; private H: number[];
  private hold: string;
  constructor(readonly folk: Folk, readonly look: Look, move: string, seed = 0) {
    this.hold = move;
    const c = folk.casts[look.cast]; this.move = move; this.a = folk.dance(look.cast, move); this.n = this.a.b; this.pa = (seed * 0.381966) % 1; this.H = c.H; this.size = look.tall ?? 1; this.fine = folk.shape(look.cast, 0, look.wear ?? {}, look.kit, move); this.far = folk.shape(look.cast, 1, look.wear ?? {}, look.kit, move);
    const m = (this.mesh = new SkinnedMesh(this.far, folk.skin)); m.bindMode = "detached"; m.bind(new Limbs(this.n, (o) => this.write(o)), new Matrix4()); m.boundingSphere = this.fine.boundingSphere!.clone(); m.scale.setScalar(this.size); m.castShadow = false; m.receiveShadow = true; m.name = "folk"; m.frustumCulled = true;
  }
  /** From one thing to the next, without a jump. */
  does(move: string, seconds = 0.45) { if (move === this.move) return; this.move = move; if (this.b && this.mix > 0.5) { this.a = this.b; this.pa = this.pb; } this.b = this.folk.dance(this.look.cast, move); this.pb = this.b.stride && this.a.stride ? this.pa : 0; this.mix = 0; this.fade = 1 / Math.max(seconds, 0.01); }
  /** `went`: metres since the last frame. Feet that carry him go exactly as fast as the ground. */
  step(dt: number, went = 0) {
    const on = (d: Dance, p: number) => (p + (d.stride ? went / (d.stride * this.size) : dt / d.seconds)) % 1; this.pa = on(this.a, this.pa); if (this.b) { this.pb = on(this.b, this.pb); this.mix = Math.min(1, this.mix + dt * this.fade); if (this.mix >= 1) { this.a = this.b; this.pa = this.pb; this.b = null; this.mix = 0; } } if (this.pa < 0) this.pa += 1; if (this.pb < 0) this.pb += 1;
    this.head = damp(this.head, this.want, 3.2, dt);
  }
  set phase(p: number) { this.pa = p; }
  put() { const m = this.mesh; m.position.set(this.x, this.y, this.z); m.rotation.y = this.yaw; }
  /** Close enough to see a nose, or a figure across the square. */
  detail(d: number, near: number) { const g = d < near ? this.fine : this.far; if (this.mesh.geometry !== g && (d < near || d > near * 1.12)) this.mesh.geometry = g; }
  set soft(s: Soft) { this.mesh.userData.soft = s; }
  private blend(o: Float32Array, b: number, r: number) {
    const take = (d: Dance, p: number) => { const x = p * d.n, i = Math.floor(x) % d.n, k = x - Math.floor(x), a = (i * d.b + b) * 12 + r, e = (((i + 1) % d.n) * d.b + b) * 12 + r; return d.m[a] + (d.m[e] - d.m[a]) * k; }, a = take(this.a, this.pa); void o; return this.b ? a + (take(this.b, this.pb) - a) * smooth(0, 1, this.mix) : a;
  }
  private write(o: Float32Array) {
    for (let b = 0; b < this.n; b++) { const e = b * 16; for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) o[e + c * 4 + r] = this.blend(o, b, r * 4 + c); o[e + 3] = o[e + 7] = o[e + 11] = 0; o[e + 15] = 1; }
    if (Math.abs(this.head) > 0.004) { // the neck gives a third, the head the rest
      const N = this.n === 22 ? NECK : 2, H = this.n === 22 ? HEAD : 3, e = N * 16, x = this.H[N * 3], y = this.H[N * 3 + 1], z = this.H[N * 3 + 2], px = o[e] * x + o[e + 4] * y + o[e + 8] * z + o[e + 12], pz = o[e + 2] * x + o[e + 6] * y + o[e + 10] * z + o[e + 14];
      for (const [b, k] of [[N, 0.35], [H, 1]] as const) { const s = Math.sin(this.head * k), c = Math.cos(this.head * k), d = b * 16; for (let q = 0; q < 4; q++) { const a = d + q * 4, w = q === 3 ? 1 : 0, u = o[a] - px * w, v = o[a + 2] - pz * w; o[a] = c * u + s * v + px * w; o[a + 2] = c * v - s * u + pz * w; } }
    }
  }
  /** Where something on a bone is now, in the world: the hollow of a hand, the collar of a dog. */
  spot(bone: number, p: Vector3) { const f = (r: number) => this.blend(NONE, bone, r * 4) * p.x + this.blend(NONE, bone, r * 4 + 1) * p.y + this.blend(NONE, bone, r * 4 + 2) * p.z + this.blend(NONE, bone, r * 4 + 3), x = f(0) * this.size, y = f(1) * this.size, z = f(2) * this.size, s = Math.sin(this.yaw), c = Math.cos(this.yaw); return p.set(this.x + c * x + s * z, this.y + y, this.z - s * x + c * z); }
  rightHand() { return this.spot(R_HAND, this.folk.palm(this.look.cast, 1)); }
  private glass: Vector3[] | null = null; private corner = [v3(0, 0, 0), v3(0, 0, 0), v3(0, 0, 0), v3(0, 0, 0)];
  /** The four corners of the lit side of the telephone he is holding, in the world. */
  screen(): Vector3[] | null {
    if (!this.look.kit) return null; if (!this.glass) { const d = this.folk.dance(this.look.cast, this.hold), hand = (b: number, s: 0 | 1) => { const o = b * 12, e = d.m, M = new Matrix4().set(e[o], e[o + 1], e[o + 2], e[o + 3], e[o + 4], e[o + 5], e[o + 6], e[o + 7], e[o + 8], e[o + 9], e[o + 10], e[o + 11], 0, 0, 0, 1); return [M, this.folk.palm(this.look.cast, s).applyMatrix4(M)] as const; }, [, l] = hand(L_HAND, 0), [M, r] = hand(R_HAND, 1), q = pane(this.look.kit, l, r); if (!q) return null; const back = M.clone().invert(), n = q.u.clone().cross(q.v); this.glass = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => q.c.clone().addScaledVector(q.u, a * q.w).addScaledVector(q.v, b * q.h).addScaledVector(n, 0.0055).applyMatrix4(back)); }
    this.glass.forEach((g, i) => this.spot(R_HAND, this.corner[i].copy(g))); return this.corner;
  }
  collar() { return this.spot(2, v3(0, 0.56, 0.262)); }
  /** Turns the head towards a point, as far as a neck goes; behind his back he does not look. */
  glance(x: number, z: number, k = 1) { const a = wrap(Math.atan2(x - this.x, z - this.z) - this.yaw); this.want = Math.abs(a) > 2.3 ? 0 : clamp(a, -0.95, 0.95) * k; }
}
const NONE = new Float32Array(0);

/** What they leave on the ground, all of them in two calls: the dark under the shoes, and the long shadow of a low sun. */
export class Traces {
  readonly group: Object3D[] = []; private feet: Mesh; private long: Mesh; private sun: [number, number, number]; private n = 0;
  constructor(readonly ground: Ground, readonly most: number, sun: readonly [number, number], elevation: number) {
    const l = Math.hypot(sun[0], sun[1]) || 1; this.sun = [-sun[0] / l, -sun[1] / l, elevation > 0.5 ? Math.min(9, 1.68 / Math.tan((elevation * Math.PI) / 180)) : 0];
    const sheet = (rows: number, map: ReturnType<typeof under>, name: string) => { const g = new BufferGeometry(), n = most * rows * 2, uv = new Float32Array(n * 2), i: number[] = []; for (let k = 0; k < most; k++) for (let r = 0; r < rows; r++) { const o = (k * rows + r) * 2; uv.set([0, r / (rows - 1), 1, r / (rows - 1)], o * 2); if (r + 1 < rows) i.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } g.setAttribute("position", new BufferAttribute(new Float32Array(n * 3).fill(-50), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(n * 3).map((_, q) => (q % 3 === 1 ? 1 : 0)), 3)); g.setAttribute("uv", new BufferAttribute(uv, 2)); g.setIndex(i); const m = new Mesh(arrange(g), clear({ map, lit: 0, specular: 0 }, "stain")); m.frustumCulled = false; m.renderOrder = 1; m.receiveShadow = true; m.castShadow = false; m.userData.unseen = true; m.name = name; this.group.push(m); return m; };
    this.feet = sheet(2, under(), "folk_feet"); this.long = sheet(5, smear(), "folk_shade"); this.long.visible = this.sun[2] > 0;
  }
  begin() { this.n = 0; }
  /** `w` and `l`: half of what he covers; `own`: his shadow is already in the map of whatever stands still. */
  mark(x: number, y: number, z: number, yaw: number, w: number, l: number, tall = 1, own = false) {
    const k = this.n++; if (k >= this.most) return; const p = this.feet.geometry.attributes.position as BufferAttribute, s = Math.sin(yaw), c = Math.cos(yaw); let o = k * 4; for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) p.setXYZ(o++, x + c * a * w + s * b * l, y + 0.013, z - s * a * w + c * b * l);
    if (!this.long.visible) return; const q = this.long.geometry.attributes.position as BufferAttribute, [dx, dz, far] = this.sun, wide = Math.max(0.23, Math.abs(c * dz - s * dx) > 0.7 ? w : l) * 0.95; o = k * 10; for (let r = 0; r < 5; r++) { const t = own ? 0 : (r / 4) * far * tall, u = x + dx * t, v = z + dz * t, h = own ? -50 : Math.max(this.ground.height(u, v), r ? -99 : y) + 0.017, W = wide * (1 + 0.25 * (r / 4)); q.setXYZ(o++, u - dz * W, h, v + dx * W); q.setXYZ(o++, u + dz * W, h, v - dx * W); }
  }
  end() { for (let k = this.n; k < this.most; k++) { for (let i = 0; i < 4; i++) (this.feet.geometry.attributes.position as BufferAttribute).setY(k * 4 + i, -50); for (let i = 0; i < 10; i++) (this.long.geometry.attributes.position as BufferAttribute).setY(k * 10 + i, -50); } this.feet.geometry.attributes.position.needsUpdate = true; if (this.long.visible) this.long.geometry.attributes.position.needsUpdate = true; }
}
