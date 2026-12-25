// A murmuration of books. Each one follows its seven nearest neighbours, as starlings do, and all of them circle a roost
// that never stops moving. They flap their covers: a few beats, then a glide. When somebody asks, a few come down to sit. One mesh with a skeleton of eight bones a
// book: it is drawn by the shader people already wear, and it knows where every page was a frame ago, or the picture
// rebuilt over time would eat them against the sky.
import { Bone, BufferAttribute, BufferGeometry, Color, Matrix4, Skeleton, SkinnedMesh, Vector3, type Texture } from "three/webgpu";
import { arrange, solid, type Soft } from "../core/matter.ts";
import { clamp, damp, lerp, smooth } from "../core/math.ts";
import { COVERS, coverAt, sheet, type Patch } from "./bindery.ts";

/** Half a book, open: width of a cover, half its height, half its spine, half its paper. Metres. */
const W = 0.235, L = 0.165, SPINE = 0.02, BLOCK = 0.026, RIBS = 4;
/** Of every book: a hinge and a fold on each side, four sheets that lift off the block. */
const BONES = 8, SHEETS = 4;
export interface Perch { at: Vector3; /** Which way it looks once it is down. */ yaw: number; /** On water it floats. */ wet?: boolean }
export interface Roost { /** Middle of the cloud, how wide it is, how fast they go. */ at: Vector3; wide: number; tall: number; pace: number }

/** Bones nobody has to walk through: the flock writes where they are. */
class Wings extends Skeleton { write: (m: Float32Array) => void = () => {}; constructor(n: number) { const b = new Bone(), i = new Matrix4(); super(Array(n).fill(b), Array(n).fill(i)); } update() { this.write(this.boneMatrices as Float32Array); if (this.boneTexture) this.boneTexture.needsUpdate = true; } }

export class Flock {
  readonly mesh: SkinnedMesh; readonly roost: Roost = { at: new Vector3(0, 20, 100), wide: 11, tall: 5, pace: 7.5 };
  /** Something large in the way: they go round it. */
  readonly shun = new Vector3(0, -99, 0);
  /** 0 a loose cloud, 1 a tight one. A question squeezes it, an empty answer throws it open. */
  tight = 0; /** From far away a real book is a speck: they are drawn larger than they are. */ grown = 1; /** 1 the silhouette of a bird, long wings and a short body; 0 the book it is. */ bird = 0;
  /** Where a book can sit, and whether they may. */ readonly perches: Perch[] = []; calm = false; private seat: Int8Array; private sat: Float32Array; private call = 0; private squeeze = 0; private burst = 0; private t = 0;
  private p: Float32Array; private v: Float32Array; private up: Float32Array; private size: Float32Array; private beat: Float32Array; private phase: Float32Array; private rate: Float32Array; private near: Int16Array; private kind: Uint8Array; private gone: Float32Array; private own: Float32Array;
  private turn = 0; private heart = new Vector3(); private flee = new Vector3(); private scare = 0; private nextScare = 6;
  constructor(readonly count: number, map: Texture, readonly soft: Soft) {
    const n = count; this.p = new Float32Array(n * 3); this.v = new Float32Array(n * 3); this.up = new Float32Array(n * 3); this.size = new Float32Array(n); this.beat = new Float32Array(n); this.phase = new Float32Array(n); this.rate = new Float32Array(n); this.near = new Int16Array(n * 7); this.kind = new Uint8Array(n); this.gone = new Float32Array(n); this.seat = new Int8Array(n).fill(-1); this.sat = new Float32Array(n); this.own = new Float32Array(n);
    let s = 7; const rnd = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646, shape = new Shape();
    for (let i = 0; i < n; i++) {
      const a = rnd() * 6.283, r = Math.sqrt(rnd()) * 9; this.p.set([Math.cos(a) * r, 20 + (rnd() - 0.5) * 6, 100 + Math.sin(a) * r], i * 3); this.v.set([-Math.sin(a) * 6, 0, Math.cos(a) * 6], i * 3); this.up[i * 3 + 1] = 1;
      this.size[i] = lerp(0.8, 1.5, rnd() ** 1.6); this.phase[i] = rnd() * 6.283; this.rate[i] = lerp(5.4, 3.1, (this.size[i] - 0.8) / 0.7); this.kind[i] = Math.floor(rnd() * COVERS); this.own[i] = [-0.16, 0.1, 0.34, 0.62][Math.floor(rnd() * 4)] + (rnd() - 0.5) * 0.12; /* flat out, as a book falls, half shut, nearly shut */ for (let k = 0; k < 7; k++) this.near[i * 7 + k] = Math.floor(rnd() * n); shape.book(i * BONES, coverAt(this.kind[i]), lerp(0.75, 1.25, rnd()));
    }
    const bones = new Wings(n * BONES), o = (this.mesh = new SkinnedMesh(shape.done(), solid({ map, rough: 0.78, specular: 0.5, card: 0.7 }, "books"))); bones.write = (m) => this.write(m); o.bindMode = "detached"; o.bind(bones, new Matrix4()); o.castShadow = false; o.receiveShadow = true; o.frustumCulled = false; o.userData.soft = soft; o.name = "flock"; o.userData.tint = new Color(1, 1, 1); for (let i = 0; i < 90; i++) this.step(1 / 30);
  }
  /** Throws them open, as when a hawk goes through. */
  scatter() { this.burst = 1; }
  gather() { this.squeeze = 1; }
  /** The one closest to a point leaves the cloud, and says where it was. It comes back by itself later. */
  take(to: Vector3): { at: Vector3; v: Vector3; kind: number; i: number } {
    let b = 0, bd = Infinity; for (let i = 0; i < this.count; i++) { if (this.gone[i] || this.seat[i] >= 0) continue; const d = Math.hypot(this.p[i * 3] - to.x, this.p[i * 3 + 1] - to.y, this.p[i * 3 + 2] - to.z); if (d < bd) { bd = d; b = i; } }
    this.gone[b] = 1; return { at: new Vector3().fromArray(this.p, b * 3), v: new Vector3().fromArray(this.v, b * 3), kind: this.kind[b], i: b };
  }
  give(i: number, at: Vector3, v: Vector3) { this.gone[i] = 0; at.toArray(this.p, i * 3); v.toArray(this.v, i * 3); }

  update(dt: number) { for (let left = Math.min(dt, 0.1); left > 0; left -= 1 / 60) this.step(Math.min(left, 1 / 60)); }
  private step(dt: number) {
    const { p, v, near, count: n, roost: R } = this; this.t += dt; const t = this.t; this.squeeze = damp(this.squeeze, 0, 0.55, dt); this.burst = damp(this.burst, 0, 0.8, dt);
    const tight = clamp(this.tight + this.squeeze * 0.55, 0, 1), W = R.wide * lerp(1, 0.62, tight) * (1 + this.burst * 1.4), H = R.tall * lerp(1, 0.75, tight) * (1 + this.burst), pace = R.pace * (1 + this.burst * 0.7 + this.squeeze * 0.25);
    // the heart of the cloud wanders on a path that never closes, so nobody can call it a carousel
    this.heart.set(R.at.x + (Math.sin(t * 0.31) * 0.26 + Math.sin(t * 0.193 + 1.3) * 0.2) * W, R.at.y + (Math.sin(t * 0.43 + 0.7) * 0.6 + Math.sin(t * 0.27) * 0.4) * H, R.at.z + (Math.cos(t * 0.257) * 0.24 + Math.sin(t * 0.37 + 2.1) * 0.2) * W);
    // every so often something frightens one side of it, and a dark fold runs through
    if ((this.nextScare -= dt) < 0) { this.nextScare = 4 + Math.random() * 6; this.scare = 1; const i = Math.floor(Math.random() * n) * 3; this.flee.set(p[i], p[i + 1], p[i + 2]); } this.scare = damp(this.scare, 0, 1.6, dt);
    // a few of them look for their neighbours again at every step
    for (let q = 0; q < 14; q++) { this.turn = (this.turn + 1) % n; this.meet(this.turn); }
    this.invite(dt); const apart = lerp(2.1, 1.25, tight) * lerp(1, 1.5, this.bird) * (1 + this.burst * 0.8);
    for (let i = 0; i < n; i++) {
      if (this.gone[i]) continue; if (this.seat[i] >= 0) { this.alight(i, dt); continue; } const o = i * 3, x = p[o], y = p[o + 1], z = p[o + 2]; let cx = 0, cy = 0, cz = 0, ax = 0, ay = 0, az = 0, sx = 0, sy = 0, sz = 0;
      for (let k = 0; k < 7; k++) { const j = near[i * 7 + k] * 3, dx = p[j] - x, dy = p[j + 1] - y, dz = p[j + 2] - z, d2 = dx * dx + dy * dy + dz * dz + 1e-4; cx += dx; cy += dy; cz += dz; ax += v[j]; ay += v[j + 1]; az += v[j + 2]; if (d2 < apart * apart * 2.2) { const f = (apart * apart) / d2; sx -= dx * f; sy -= dy * f; sz -= dz * f; } }
      const hx = this.heart.x - x, hy = this.heart.y - y, hz = this.heart.z - z, hd = Math.hypot(hx / W, (hy / H) * 1.1, hz / W), pull = smooth(0.35, 1.5, hd) * lerp(1.1, 1.8, tight) + 0.14;
      let fx = cx * 0.16 + (ax / 7 - v[o]) * 1.25 + sx * 1.25 + hx * pull * 0.62, fy = cy * 0.13 + (ay / 7 - v[o + 1]) * 1.1 + sy * 1.1 + hy * pull * 0.9, fz = cz * 0.16 + (az / 7 - v[o + 2]) * 1.25 + sz * 1.25 + hz * pull * 0.62;
      // round and round the point of the spear, as jackdaws go round a tower
      { const rx = x - R.at.x, rz = z - R.at.z, q = Math.hypot(rx, rz) + 0.4, k = this.swirl * smooth(0, 1.5, q); fx += ((-rz / q) * pace - v[o]) * k; fz += ((rx / q) * pace - v[o + 2]) * k; const past = x - this.fence; if (past > 0) fx -= Math.min(past, 4) * 14; }
      if (this.scare > 0.03) { const dx = x - this.flee.x, dy = y - this.flee.y, dz = z - this.flee.z, d = Math.hypot(dx, dy, dz) + 0.3, k = (this.scare * 34) / (d * (1 + d * 0.32)); fx += dx / d * k; fy += dy / d * k * 0.6; fz += dz / d * k; }
      if (this.burst > 0.05) { const dx = x - this.heart.x, dz = z - this.heart.z, d = Math.hypot(dx, dz) + 0.5; fx += (dx / d) * this.burst * 26; fz += (dz / d) * this.burst * 26; fy += this.burst * 11; }
      { const dx = x - this.shun.x, dy = y - this.shun.y, dz = z - this.shun.z, d = Math.hypot(dx, dy * 0.85, dz), k = 3.6 - d; if (k > 0) { fx += (dx / d) * k * 24; fy += (dy / d) * k * 14; fz += (dz / d) * k * 24; } }
      const low = 3.2 - y; if (low > 0) fy += low * 16; const f = Math.hypot(fx, fy, fz), most = 30; if (f > most) { fx *= most / f; fy *= most / f; fz *= most / f; }
      const sp = Math.hypot(v[o], v[o + 1], v[o + 2]) || 1, drive = (pace * (0.9 + 0.2 * Math.sin(this.phase[i] * 3)) - sp) * 2.2; v[o] += (fx + (v[o] / sp) * drive) * dt; v[o + 1] += (fy + (v[o + 1] / sp) * drive - v[o + 1] * 0.5) * dt; v[o + 2] += (fz + (v[o + 2] / sp) * drive) * dt;
      p[o] += v[o] * dt; p[o + 1] += v[o + 1] * dt; p[o + 2] += v[o + 2] * dt;
      // wings lean into the turn: up is where the pull comes from
      const s2 = 1 / (Math.hypot(v[o], v[o + 1], v[o + 2]) || 1), dx = v[o] * s2, dy = v[o + 1] * s2, dz = v[o + 2] * s2, al = fx * dx + fy * dy + fz * dz; let ux = (fx - al * dx) * 0.12, uy = 1 + (fy - al * dy) * 0.04, uz = (fz - al * dz) * 0.12; const ul = Math.hypot(ux, uy, uz) || 1, k = 1 - Math.exp(-6 * dt), U = this.up; U[o] += (ux / ul - U[o]) * k; U[o + 1] += (uy / ul - U[o + 1]) * k; U[o + 2] += (uz / ul - U[o + 2]) * k;
      // climbing and turning cost more beats than gliding down
      const work = clamp(0.35 + dy * 1.6 + f * 0.022 + 0.45 * Math.sin(t * 0.8 + this.phase[i] * 5), 0.06, 1); this.beat[i] += (work - this.beat[i]) * (1 - Math.exp(-5 * dt)); this.phase[i] += this.rate[i] * (0.55 + 0.6 * this.beat[i]) * 2 * Math.PI * 0.5 * dt * (0.6 + this.beat[i]);
    }
  }
  /** How strongly they turn around the roost. */ swirl = 0.5; /** They do not go past this line, on her side of the spear: there is something to read there. */ fence = 99;
  /** One at a time, the nearest book is called down to the next free place; when it is over they all go. */
  private invite(dt: number) {
    if ((this.call -= dt) > 0) return; this.call = 0.28; const { p, v, seat } = this;
    if (!this.calm) { for (let i = 0; i < this.count; i++) if (seat[i] >= 0) { seat[i] = -1; this.sat[i] = 0; const o = i * 3, s = Math.hypot(v[o], v[o + 2]) || 1; v[o] = (v[o] / s) * 2.4; v[o + 1] = 4.6; v[o + 2] = (v[o + 2] / s) * 2.4; this.beat[i] = 1; this.call = 0.09; return; } return; }
    const free = this.perches.findIndex((_, k) => !seat.includes(k)); if (free < 0) return; const a = this.perches[free].at; let b = -1, bd = Infinity;
    for (let i = 0; i < this.count; i++) { if (this.gone[i] || seat[i] >= 0) continue; const o = i * 3, d = Math.hypot(p[o] - a.x, p[o + 1] - a.y, p[o + 2] - a.z); if (d < bd) { bd = d; b = i; } } if (b >= 0) { seat[b] = free; this.sat[b] = 0; }
  }
  /** Coming down as a bird does: a long slope, wings thrown back to brake, a drop of a hand, and the whole weight at once. */
  private alight(i: number, dt: number) {
    const { p, v, up: U } = this, o = i * 3, P = this.perches[this.seat[i]], a = P.at; if (this.sat[i] > 0) {
      const t = (this.sat[i] += dt); this.beat[i] = Math.max(0, 0.5 * Math.exp(-t * 2.2)) + (Math.sin(this.t * 0.7 + i * 2.1) > 0.965 ? 0.16 : 0); this.phase[i] += dt * 9 * (0.3 + this.beat[i]); const turn = 1 - Math.exp(-2 * dt); v[o] += (Math.sin(P.yaw) * 0.01 - v[o]) * turn; v[o + 1] = 0; v[o + 2] += (Math.cos(P.yaw) * 0.01 - v[o + 2]) * turn;
      p[o] = a.x; p[o + 1] = a.y - 0.055 * this.size[i] * Math.exp(-t * 5) * Math.sin(t * 15) + (P.wet ? Math.sin(this.t * 1.3 + i) * 0.006 : 0); p[o + 2] = a.z; const k = 1 - Math.exp(-7 * dt); U[o] -= U[o] * k; U[o + 1] += (1 - U[o + 1]) * k; U[o + 2] -= U[o + 2] * k; return;
    }
    const dx = a.x - p[o], dy = a.y - p[o + 1], dz = a.z - p[o + 2], flat = Math.hypot(dx, dz), d = Math.hypot(flat, dy), brake = smooth(2.6, 0.5, d), fast = clamp(d * 2.1, 0.75, 9), rise = Math.min(flat * 0.32, 1.6) * smooth(0.25, 1.2, flat), l = Math.hypot(dx, dy + rise, dz) || 1, k = 1 - Math.exp(-lerp(3, 9, brake) * dt);
    v[o] += ((dx / l) * fast - v[o]) * k; v[o + 1] += (((dy + rise) / l) * fast - v[o + 1]) * k; v[o + 2] += ((dz / l) * fast - v[o + 2]) * k; for (let q = 0; q < 3; q++) p[o + q] += v[o + q] * dt;
    const s = 1 / (Math.hypot(v[o], v[o + 2]) || 1), e = 1 - Math.exp(-8 * dt); U[o] += (-v[o] * s * brake * 1.1 - U[o]) * e; U[o + 1] += (1 - U[o + 1]) * e; U[o + 2] += (-v[o + 2] * s * brake * 1.1 - U[o + 2]) * e; this.beat[i] += (lerp(0.25, 1.15, brake) - this.beat[i]) * e; this.phase[i] += this.rate[i] * lerp(1.2, 3.1, brake) * Math.PI * dt; if (d < 0.09) this.sat[i] = 1e-3;
  }
  private meet(i: number) {
    const { p, near, count: n } = this, o = i * 3, best = [1e9, 1e9, 1e9, 1e9, 1e9, 1e9, 1e9], id = [i, i, i, i, i, i, i];
    for (let j = 0; j < n; j++) { if (j === i || this.gone[j] || this.seat[j] >= 0) continue; const dx = p[j * 3] - p[o], dy = p[j * 3 + 1] - p[o + 1], dz = p[j * 3 + 2] - p[o + 2], d = dx * dx + dy * dy + dz * dz; if (d >= best[6]) continue; let k = 6; while (k > 0 && best[k - 1] > d) { best[k] = best[k - 1]; id[k] = id[k - 1]; k--; } best[k] = d; id[k] = j; }
    for (let k = 0; k < 7; k++) near[i * 7 + k] = id[k];
  }
  /** Every book, bent as it beats: the covers row, the paper follows a moment later. */
  private write(M: Float32Array) {
    const { p, v, up } = this, B = this.bird, long = lerp(1, 1.5, B), chord = lerp(1, 0.86, B), taper = lerp(1, 0.52, B), shade = lerp(1, 0.42, B); this.mesh.userData.tint.setRGB(shade, shade, shade * 1.1);
    for (let i = 0; i < this.count; i++) {
      const q = i * 3, s = this.gone[i] ? 0 : this.size[i] * this.grown, ph = this.phase[i], b = this.beat[i], a = Math.sin(ph), rest = this.sat[i] > 0 ? smooth(0, 0.35, this.sat[i]) : 0, root = lerp(lerp(this.own[i], 0.2, B), 0.07, rest) + a * lerp(0.85, 0.98, B) * b, fold = root + (Math.sin(ph - 0.95) - a) * lerp(0.3, 0.55, B) * b - 0.2 * B * (1 - rest), sl = 1 / (Math.hypot(v[q], v[q + 1], v[q + 2]) || 1);
      const fx = v[q] * sl, fy = v[q + 1] * sl, fz = v[q + 2] * sl; let rx = up[q + 1] * fz - up[q + 2] * fy, ry = up[q + 2] * fx - up[q] * fz, rz = up[q] * fy - up[q + 1] * fx; const rl = 1 / (Math.hypot(rx, ry, rz) || 1); rx *= rl; ry *= rl; rz *= rl; const ux = fy * rz - fz * ry, uy = fz * rx - fx * rz, uz = fx * ry - fy * rx, px = p[q], py = p[q + 1] - a * b * 0.05 * s, pz = p[q + 2];
      // a bone turns around the spine by `ang` and stands at (x, y) from it; paper and boards are drawn lying flat
      let o = i * BONES * 16; const put = (ang: number, x: number, y: number, tip = 1) => {
        const c = Math.cos(ang) * s, k = Math.sin(ang) * s, X = x * s * long, Y = y * s * long; M[o] = (rx * c + ux * k) * long; M[o + 1] = (ry * c + uy * k) * long; M[o + 2] = (rz * c + uz * k) * long; M[o + 3] = 0; M[o + 4] = ux * c - rx * k; M[o + 5] = uy * c - ry * k; M[o + 6] = uz * c - rz * k; M[o + 7] = 0; M[o + 8] = fx * s * chord * tip; M[o + 9] = fy * s * chord * tip; M[o + 10] = fz * s * chord * tip; M[o + 11] = 0; M[o + 12] = px + rx * X + ux * Y; M[o + 13] = py + ry * X + uy * Y; M[o + 14] = pz + rz * X + uz * Y; M[o + 15] = 1; o += 16;
      };
      for (const side of [-1, 1]) { put(root * side, SPINE * side, 0); put(fold * side, (SPINE + W * 0.5 * Math.cos(root)) * side, W * 0.5 * Math.sin(root), taper); }
      // the top pages lift off the block by a finger and follow it late. Upright, as they were, this was a flock of water lilies
      for (let l = 0; l < SHEETS; l++) { const side = l % 2 ? 1 : -1, far = l >> 1; put(Math.max(root + 0.03, root + (0.1 + 0.17 * far + Math.sin(this.t * 2.3 + i + far) * 0.05) * (1 - 0.7 * B) + (Math.sin(ph - 0.9 - far * 0.8) - a) * 0.42 * b) * side, 0.004 * side, BLOCK * 0.9); }
    }
  }
}

/** Gathers the points of all the books, each tied to the bones that carry it. */
class Shape {
  private p: number[] = []; private n: number[] = []; private u: number[] = []; private b: number[] = []; private w: number[] = []; private i: number[] = [];
  private dot(x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, v: number, a: number, b = a, k = 0) { this.p.push(x, y, z); this.n.push(nx, ny, nz); this.u.push(u, v); this.b.push(a, b, 0, 0); this.w.push(1 - k, k, 0, 0); return this.p.length / 3 - 1; }
  private quad(a: number, b: number, c: number, d: number) { this.i.push(a, b, c, c, b, d); }
  /** `thick`: how many pages, more or less. */
  book(b0: number, c: Patch, thick: number) {
    const pg = sheet.page, lf = sheet.leaf, edge = { x: lerp(lf.x0, lf.x1, 0.04), y: lerp(lf.y0, lf.y1, 0.03) }, T = BLOCK * thick;
    for (const side of [-1, 1]) {
      const hinge = b0 + (side < 0 ? 0 : 2), fold = hinge + 1;
      // where a point at distance x from the spine hangs: on the hinge, on the fold, half and half in between
      const put = (x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, v: number) => { const k = smooth(0.36, 0.64, x / W); return k < 0.5 ? this.dot(x * side, y, z, nx * side, ny, nz, u, v, hinge, hinge, 0) : this.dot((x - W * 0.5) * side, y, z, nx * side, ny, nz, u, v, fold, fold, 0); };
      const strip = (x0: number, x1: number, y: (k: number) => number, z: number, ny: number, f: Patch) => { let was: number[] | null = null; for (let r = 0; r < RIBS; r++) { const k = r / (RIBS - 1), x = lerp(x0, x1, k), u = lerp(f.x0, f.x1, 0.5 + side * lerp(0.03, 0.5, x / W)), now = [put(x, y(k), -z, 0, ny, 0, u, f.y0), put(x, y(k), z, 0, ny, 0, u, f.y1)]; if (was) this.quad(was[0], was[1], now[0], now[1]); was = now; } };
      const top = (k: number) => 0.004 + T * (1 - 0.3 * k * k) * Math.min(1, 0.55 + k * 3); strip(0, W, () => 0, L, -1, c); strip(0, W * 0.95, top, L * 0.95, 1, pg);
      // the edges of the pages: in front, at the head and at the foot
      const X = W * 0.95, Z = L * 0.95, e = [put(X, 0.002, -Z, 1, 0, 0, edge.x, edge.y), put(X, 0.002, Z, 1, 0, 0, edge.x, edge.y), put(X, top(1), -Z, 1, 0, 0, edge.x, edge.y), put(X, top(1), Z, 1, 0, 0, edge.x, edge.y)]; this.quad(e[0], e[1], e[2], e[3]);
      for (const z of [-Z, Z]) { let was: number[] | null = null; for (let r = 0; r < RIBS; r++) { const k = r / (RIBS - 1), now = [put(X * k, 0.002, z, 0, 0, Math.sign(z), edge.x, edge.y), put(X * k, top(k), z, 0, 0, Math.sign(z), edge.x, edge.y)]; if (was) this.quad(was[0], was[1], now[0], now[1]); was = now; } }
    }
    // the back of the book, between the two hinges
    const s = [-1, 1].flatMap((q) => [-L, L].map((z) => this.dot(0, 0, z, 0, -1, 0, lerp(c.x0, c.x1, 0.5 + q * 0.035), z < 0 ? c.y0 : c.y1, b0 + (q < 0 ? 0 : 2)))); this.quad(s[0], s[1], s[2], s[3]);
    // loose sheets, curled by the wind
    for (let l = 0; l < SHEETS; l++) { const q = l % 2 ? 1 : -1, bone = b0 + 4 + l; let was: number[] | null = null; for (let r = 0; r < 4; r++) { const k = r / 3, x = W * 0.92 * k, y = 0.075 * Math.sin(k * 2.6) * (l < 2 ? 1 : 0.7), nx = -0.7 * Math.cos(k * 2.6), now = [-1, 1].map((z) => this.dot(x * q, y, z * L * 0.93, nx * q * 0.7, 0.8, 0, lerp(lf.x0, lf.x1, 0.06 + 0.9 * k), z < 0 ? lf.y0 : lf.y1, bone)); if (was) this.quad(was[0], was[1], now[0], now[1]); was = now; } }
  }
  done() { const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(this.p), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(this.n), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(this.u), 2)); g.setAttribute("skinIndex", new BufferAttribute(new Uint16Array(this.b), 4)); g.setAttribute("skinWeight", new BufferAttribute(new Float32Array(this.w), 4)); g.setIndex(this.i); return arrange(g); }
}
