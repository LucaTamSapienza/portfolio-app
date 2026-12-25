// A murmuration of books. Each one follows its seven nearest neighbours, as starlings do, and all of them circle a roost
// that never stops moving. They flap their pages: a few beats, then a glide. One mesh, written again at every frame.
import { BufferAttribute, BufferGeometry, Mesh, Sphere, Vector3, type Texture } from "three/webgpu";
import { arrange, solid, type Soft } from "../core/matter.ts";
import { clamp, damp, lerp, smooth } from "../core/math.ts";
import { COVERS, coverAt, sheet } from "./bindery.ts";

/** Sections across a book from one edge of the cover to the other, sheets of paper that lift off the block. */
const RIBS = 6, LEAVES = 2, POINTS = RIBS * 2 * 2 + LEAVES * 2 * 3, TRIS = (RIBS - 1) * 2 * 2 + LEAVES * 2 * 2;
export interface Roost { /** Middle of the cloud, how wide it is, how fast they go. */ at: Vector3; wide: number; tall: number; pace: number }

export class Flock {
  readonly mesh: Mesh; readonly roost: Roost = { at: new Vector3(0, 20, 100), wide: 11, tall: 5, pace: 7.5 };
  /** Something large in the way: they go round it. */
  readonly shun = new Vector3(0, -99, 0);
  /** 0 a loose cloud, 1 a tight one. A question squeezes it, an empty answer throws it open. */
  tight = 0; private squeeze = 0; private burst = 0; private t = 0;
  private p: Float32Array; private v: Float32Array; private up: Float32Array; private size: Float32Array; private beat: Float32Array; private phase: Float32Array; private rate: Float32Array; private near: Int16Array; private kind: Uint8Array; private gone: Float32Array;
  private pos: BufferAttribute; private nor: BufferAttribute; private turn = 0; private heart = new Vector3(); private flee = new Vector3(); private scare = 0; private nextScare = 6;
  constructor(readonly count: number, map: Texture, readonly soft: Soft) {
    const n = count; this.p = new Float32Array(n * 3); this.v = new Float32Array(n * 3); this.up = new Float32Array(n * 3); this.size = new Float32Array(n); this.beat = new Float32Array(n); this.phase = new Float32Array(n); this.rate = new Float32Array(n); this.near = new Int16Array(n * 7); this.kind = new Uint8Array(n); this.gone = new Float32Array(n);
    let s = 7; const rnd = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646, g = new BufferGeometry(), uv = new Float32Array(n * POINTS * 2), idx = new Uint16Array(n * TRIS * 3);
    for (let i = 0; i < n; i++) {
      const a = rnd() * 6.283, r = Math.sqrt(rnd()) * 9; this.p.set([Math.cos(a) * r, 20 + (rnd() - 0.5) * 6, 100 + Math.sin(a) * r], i * 3); this.v.set([-Math.sin(a) * 6, 0, Math.cos(a) * 6], i * 3); this.up[i * 3 + 1] = 1;
      this.size[i] = lerp(0.8, 1.5, rnd() ** 1.6); this.phase[i] = rnd() * 6.283; this.rate[i] = lerp(5.4, 3.1, (this.size[i] - 0.8) / 0.7); this.kind[i] = Math.floor(rnd() * COVERS); for (let k = 0; k < 7; k++) this.near[i * 7 + k] = Math.floor(rnd() * n);
      this.lay(i, uv, idx);
    }
    g.setAttribute("position", (this.pos = new BufferAttribute(new Float32Array(n * POINTS * 3), 3))); g.setAttribute("normal", new BufferAttribute(new Float32Array(n * POINTS * 3), 3)); g.setAttribute("uv", new BufferAttribute(uv, 2)); g.setIndex(new BufferAttribute(idx, 1)); arrange(g);
    this.nor = g.attributes.normal as BufferAttribute; this.pos.setUsage(35048); this.nor.setUsage(35048); g.boundingSphere = new Sphere(new Vector3(0, 12, 100), 60);
    this.mesh = new Mesh(g, solid({ map, rough: 0.78, specular: 0.5 }, "books")); this.mesh.castShadow = false; this.mesh.receiveShadow = true; this.mesh.frustumCulled = false; this.mesh.userData.soft = soft; this.mesh.name = "flock"; for (let i = 0; i < 90; i++) this.step(1 / 30); this.write();
  }
  /** Which part of the sheet every point shows, and which points make a triangle. The same for all: only covers differ. */
  private lay(i: number, uv: Float32Array, idx: Uint16Array) {
    const c = coverAt(this.kind[i]), w = sheet; let o = i * POINTS, k = i * TRIS * 3; const quad = (a: number, b: number, d: number, e: number) => { idx[k++] = a; idx[k++] = b; idx[k++] = d; idx[k++] = d; idx[k++] = b; idx[k++] = e; };
    // cover, seen from below; the block of pages, seen from above
    for (const face of [c, w.page]) { for (let r = 0; r < RIBS; r++) for (const z of [0, 1]) { const u = r / (RIBS - 1); uv[o * 2] = lerp(face.x0, face.x1, u); uv[o * 2 + 1] = lerp(face.y0, face.y1, z); o++; } const b = o - RIBS * 2; for (let r = 0; r < RIBS - 1; r++) face === c ? quad(b + r * 2, b + r * 2 + 1, b + r * 2 + 2, b + r * 2 + 3) : quad(b + r * 2, b + r * 2 + 2, b + r * 2 + 1, b + r * 2 + 3); }
    for (let l = 0; l < LEAVES * 2; l++) { const b = o; for (let r = 0; r < 3; r++) { uv[o * 2] = lerp(w.leaf.x0, w.leaf.x1, r / 2); uv[o * 2 + 1] = w.leaf.y0; o++; } void b; }
    // each loose leaf is a triangle pair hung from the spine
    for (let l = 0; l < LEAVES * 2; l++) { const b = i * POINTS + RIBS * 4 + l * 3; idx[k++] = b; idx[k++] = b + 1; idx[k++] = b + 2; idx[k++] = b; idx[k++] = b + 2; idx[k++] = b + 1; }
  }
  /** Throws them open, as when a hawk goes through. */
  scatter() { this.burst = 1; }
  gather() { this.squeeze = 1; }
  /** The one closest to a point leaves the cloud, and says where it was. It comes back by itself later. */
  take(to: Vector3): { at: Vector3; v: Vector3; kind: number; i: number } {
    let b = 0, bd = Infinity; for (let i = 0; i < this.count; i++) { if (this.gone[i]) continue; const d = Math.hypot(this.p[i * 3] - to.x, this.p[i * 3 + 1] - to.y, this.p[i * 3 + 2] - to.z); if (d < bd) { bd = d; b = i; } }
    this.gone[b] = 1; return { at: new Vector3().fromArray(this.p, b * 3), v: new Vector3().fromArray(this.v, b * 3), kind: this.kind[b], i: b };
  }
  give(i: number, at: Vector3, v: Vector3) { this.gone[i] = 0; at.toArray(this.p, i * 3); v.toArray(this.v, i * 3); }

  update(dt: number) { for (let left = Math.min(dt, 0.1); left > 0; left -= 1 / 60) this.step(Math.min(left, 1 / 60)); this.write(); }
  private step(dt: number) {
    const { p, v, near, count: n, roost: R } = this; this.t += dt; const t = this.t; this.squeeze = damp(this.squeeze, 0, 0.55, dt); this.burst = damp(this.burst, 0, 0.8, dt);
    const tight = clamp(this.tight + this.squeeze * 0.55, 0, 1), W = R.wide * lerp(1, 0.62, tight) * (1 + this.burst * 1.4), H = R.tall * lerp(1, 0.75, tight) * (1 + this.burst), pace = R.pace * (1 + this.burst * 0.7 + this.squeeze * 0.25);
    // the heart of the cloud wanders on a path that never closes, so nobody can call it a carousel
    this.heart.set(R.at.x + (Math.sin(t * 0.31) * 0.62 + Math.sin(t * 0.193 + 1.3) * 0.5) * W, R.at.y + (Math.sin(t * 0.43 + 0.7) * 0.6 + Math.sin(t * 0.27) * 0.4) * H, R.at.z + (Math.cos(t * 0.257) * 0.5 + Math.sin(t * 0.37 + 2.1) * 0.42) * W * 0.7);
    // every so often something frightens one side of it, and a dark fold runs through
    if ((this.nextScare -= dt) < 0) { this.nextScare = 4 + Math.random() * 6; this.scare = 1; const i = Math.floor(Math.random() * n) * 3; this.flee.set(p[i], p[i + 1], p[i + 2]); } this.scare = damp(this.scare, 0, 1.6, dt);
    // a few of them look for their neighbours again at every step
    for (let q = 0; q < 14; q++) { this.turn = (this.turn + 1) % n; this.meet(this.turn); }
    const apart = lerp(1.35, 0.85, tight) * (1 + this.burst * 0.8);
    for (let i = 0; i < n; i++) {
      if (this.gone[i]) continue; const o = i * 3, x = p[o], y = p[o + 1], z = p[o + 2]; let cx = 0, cy = 0, cz = 0, ax = 0, ay = 0, az = 0, sx = 0, sy = 0, sz = 0;
      for (let k = 0; k < 7; k++) { const j = near[i * 7 + k] * 3, dx = p[j] - x, dy = p[j + 1] - y, dz = p[j + 2] - z, d2 = dx * dx + dy * dy + dz * dz + 1e-4; cx += dx; cy += dy; cz += dz; ax += v[j]; ay += v[j + 1]; az += v[j + 2]; if (d2 < apart * apart * 2.2) { const f = (apart * apart) / d2; sx -= dx * f; sy -= dy * f; sz -= dz * f; } }
      const hx = this.heart.x - x, hy = this.heart.y - y, hz = this.heart.z - z, hd = Math.hypot(hx / W, (hy / H) * 1.1, hz / W), pull = smooth(0.35, 1.5, hd) * lerp(1.1, 1.8, tight) + 0.14;
      let fx = cx * 0.16 + (ax / 7 - v[o]) * 1.25 + sx * 1.25 + hx * pull * 0.62, fy = cy * 0.13 + (ay / 7 - v[o + 1]) * 1.1 + sy * 1.1 + hy * pull * 0.9, fz = cz * 0.16 + (az / 7 - v[o + 2]) * 1.25 + sz * 1.25 + hz * pull * 0.62;
      if (this.scare > 0.03) { const dx = x - this.flee.x, dy = y - this.flee.y, dz = z - this.flee.z, d = Math.hypot(dx, dy, dz) + 0.3, k = (this.scare * 34) / (d * (1 + d * 0.32)); fx += dx / d * k; fy += dy / d * k * 0.6; fz += dz / d * k; }
      if (this.burst > 0.05) { const dx = x - this.heart.x, dz = z - this.heart.z, d = Math.hypot(dx, dz) + 0.5; fx += (dx / d) * this.burst * 26; fz += (dz / d) * this.burst * 26; fy += this.burst * 11; }
      { const dx = x - this.shun.x, dy = y - this.shun.y, dz = z - this.shun.z, d = Math.hypot(dx, dy * 0.85, dz), k = 3.6 - d; if (k > 0) { fx += (dx / d) * k * 24; fy += (dy / d) * k * 14; fz += (dz / d) * k * 24; } }
      const low = 3.2 - y; if (low > 0) fy += low * 16; const f = Math.hypot(fx, fy, fz), most = 30; if (f > most) { fx *= most / f; fy *= most / f; fz *= most / f; }
      const sp = Math.hypot(v[o], v[o + 1], v[o + 2]) || 1, drive = (pace * (0.9 + 0.2 * Math.sin(this.phase[i] * 3)) - sp) * 2.2; v[o] += (fx + (v[o] / sp) * drive) * dt; v[o + 1] += (fy + (v[o + 1] / sp) * drive - v[o + 1] * 0.5) * dt; v[o + 2] += (fz + (v[o + 2] / sp) * drive) * dt;
      p[o] += v[o] * dt; p[o + 1] += v[o + 1] * dt; p[o + 2] += v[o + 2] * dt;
      // wings lean into the turn: up is where the pull comes from
      const s2 = 1 / (Math.hypot(v[o], v[o + 1], v[o + 2]) || 1), dx = v[o] * s2, dy = v[o + 1] * s2, dz = v[o + 2] * s2, al = fx * dx + fy * dy + fz * dz; let ux = (fx - al * dx) * 0.075, uy = 1 + (fy - al * dy) * 0.04, uz = (fz - al * dz) * 0.075; const ul = Math.hypot(ux, uy, uz) || 1, k = 1 - Math.exp(-6 * dt), U = this.up; U[o] += (ux / ul - U[o]) * k; U[o + 1] += (uy / ul - U[o + 1]) * k; U[o + 2] += (uz / ul - U[o + 2]) * k;
      // climbing and turning cost more beats than gliding down
      const work = clamp(0.35 + dy * 1.6 + f * 0.022 + 0.45 * Math.sin(t * 0.8 + this.phase[i] * 5), 0.06, 1); this.beat[i] += (work - this.beat[i]) * (1 - Math.exp(-5 * dt)); this.phase[i] += this.rate[i] * (0.55 + 0.6 * this.beat[i]) * 2 * Math.PI * 0.5 * dt * (0.6 + this.beat[i]);
    }
  }
  private meet(i: number) {
    const { p, near, count: n } = this, o = i * 3, best = [1e9, 1e9, 1e9, 1e9, 1e9, 1e9, 1e9], id = [i, i, i, i, i, i, i];
    for (let j = 0; j < n; j++) { if (j === i || this.gone[j]) continue; const dx = p[j * 3] - p[o], dy = p[j * 3 + 1] - p[o + 1], dz = p[j * 3 + 2] - p[o + 2], d = dx * dx + dy * dy + dz * dz; if (d >= best[6]) continue; let k = 6; while (k > 0 && best[k - 1] > d) { best[k] = best[k - 1]; id[k] = id[k - 1]; k--; } best[k] = d; id[k] = j; }
    for (let k = 0; k < 7; k++) near[i * 7 + k] = id[k];
  }
  /** Every book, bent as it beats: the covers row, the paper follows a moment later. */
  private write() {
    const P = this.pos.array as Float32Array, N = this.nor.array as Int16Array, { p, v, up } = this; let o = 0;
    for (let i = 0; i < this.count; i++) {
      const q = i * 3, hide = this.gone[i] ? 0 : 1, s = this.size[i] * hide, W = 0.235 * s, L = 0.165 * s, a = Math.sin(this.phase[i]), b = this.beat[i], root = 0.2 + a * 0.85 * b, tip = 0.12 + Math.sin(this.phase[i] - 0.95) * 0.75 * b, sl = 1 / (Math.hypot(v[q], v[q + 1], v[q + 2]) || 1);
      const fx = v[q] * sl, fy = v[q + 1] * sl, fz = v[q + 2] * sl; let rx = up[q + 1] * fz - up[q + 2] * fy, ry = up[q + 2] * fx - up[q] * fz, rz = up[q] * fy - up[q + 1] * fx; const rl = 1 / (Math.hypot(rx, ry, rz) || 1); rx *= rl; ry *= rl; rz *= rl; const ux = fy * rz - fz * ry, uy = fz * rx - fx * rz, uz = fx * ry - fy * rx, px = p[q], py = p[q + 1] - a * b * 0.05 * s, pz = p[q + 2];
      const put = (x: number, y: number, z: number, nx: number, ny: number) => { P[o * 3] = px + rx * x + ux * y + fx * z; P[o * 3 + 1] = py + ry * x + uy * y + fy * z; P[o * 3 + 2] = pz + rz * x + uz * y + fz * z; N[o * 4] = (rx * nx + ux * ny) * 32767; N[o * 4 + 1] = (ry * nx + uy * ny) * 32767; N[o * 4 + 2] = (rz * nx + uz * ny) * 32767; o++; };
      for (const face of [0, 1]) for (let r = 0; r < RIBS; r++) {
        const side = r < RIBS / 2 ? -1 : 1, k = side < 0 ? RIBS / 2 - 1 - r : r - RIBS / 2, u = k / (RIBS / 2 - 1), ang = lerp(root, (root + tip) * 0.5, u), c = Math.cos(ang), y = Math.sin(ang), spine = 0.022 * s, thick = face ? 0.034 * s * (1 - u * 0.25) : 0, x = (spine + W * u * c - thick * y) * side, h = W * u * y + thick * c;
        for (const z of [-1, 1]) put(x, h, z * (face ? L * 0.95 : L), face ? -y * side : y * side, face ? c : -c);
      }
      for (let l = 0; l < LEAVES * 2; l++) { const side = l % 2 ? 1 : -1, lag = 0.55 + Math.floor(l / 2) * 0.55, ang = 0.55 + 0.3 * Math.floor(l / 2) + Math.sin(this.phase[i] - lag * 1.6) * 0.8 * b, c = Math.cos(ang), y = Math.sin(ang), w = W * 0.93; put(0.01 * s * side, 0.03 * s, 0, -y * side, c); put((w * c) * side, w * y + 0.03 * s, L * 0.9, -y * side, c); put((w * c) * side, w * y + 0.03 * s, -L * 0.9, -y * side, c); }
    }
    this.pos.needsUpdate = true; this.nor.needsUpdate = true;
  }
}
