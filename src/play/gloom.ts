// The dark of a summer storm. The light that Cycles left on the street was measured under a clear sky: here it goes down and
// turns to lead, the lamps on the walls come on one after the other as they do when their eye sees no sun, and far behind
// the roofs a bolt splits the air.
import { BufferAttribute, BufferGeometry, Color, Matrix3, Mesh, Vector2, Vector4, type MeshStandardNodeMaterial, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";
import { arrange, clear, type Look, type Soft } from "../core/matter.ts";
import { clamp, rng, smooth } from "../core/math.ts";
import type { Game } from "../game.ts";
import { HaloSheet } from "../world/halo.ts";
import type { Place } from "../world/place.ts";

const { uniformArray, vec2, float } = TSL as any;
/** What is left of the light of the day under the thickest cloud, colour by colour. */
const LEAD = [0.35, 0.405, 0.475] as const, WARM = new Color(1, 0.56, 0.22);
/** Height of a wall lamp, and its light one metre away. */
const HIGH = 4.55, POWER = 7.5;

export class Gloom {
  /** 0 a clear day, 1 the belly of the storm. */
  readonly shade = new Color(1, 1, 1); /** What the light of a clear day is worth here, and with the storm over it. */ private clear = new Color(1, 1, 1); private cast = new Color(); private at: Vector2[]; private on: Vector4[] = []; private halo: HaloSheet | null = null; private lens: MeshStandardNodeMaterial | null = null; private softs = new Map<Soft, Matrix3[]>(); private was = 0; private t = 0; private lit: number[]; private drawn = -1;
  constructor(readonly g: Game, readonly place: Place) {
    this.at = place.plan.props.filter((p) => p.type === "lamp_wall").map((p) => new Vector2(p.x, p.z)); this.lit = this.at.map(() => 0); if (place.level) { this.clear = place.level.light.shade?.clone() ?? this.clear; place.level.light.shade = this.cast; } this.cast.copy(this.clear);
    if (this.at.length && place.level) {
      const xs = this.at.map((p) => p.x), zs = this.at.map((p) => p.y), box: [number, number, number, number] = [Math.min(...xs) - 16, Math.min(...zs) - 16, Math.max(...xs) + 16, Math.max(...zs) + 16]; this.on = this.at.map((p) => new Vector4(p.x, p.y, 0, 0)); const L = uniformArray(this.on);
      const pool = (xz: any) => { let sum: any = float(0); for (let i = 0; i < this.on.length; i++) { const l = L.element(i), d = vec2(xz).sub(l.xy), r2 = d.dot(d).add(HIGH * HIGH); sum = sum.add(l.z.mul(HIGH * POWER).div(r2.mul(r2.sqrt()))); } return sum; };
      this.halo = new HaloSheet(g.stage.renderer, pool, box, WARM.clone(), 512, 512); this.halo.lamp = new Vector2(HIGH, POWER); place.level.light.halo = this.halo;
    }
    // everything that stands still was given its light once, for a clear day
    place.root.traverse((o: Object3D) => { const s = o.userData.soft as Soft | undefined; if (s && !this.softs.has(s)) this.softs.set(s, s.at.map((m) => m.clone())); for (const m of [(o as Mesh).material].flat() as any[]) if (m?.name === "light_lamp") this.lens = m; });
    place.lamps = (x, y, z, out) => { for (const c of out) { c.r *= this.shade.r; c.g *= this.shade.g; c.b *= this.shade.b; } this.shine(x, y + 0.6, z, (i, e) => { const c = out[i], d = out[i + 6]; for (const q of [c, d]) { q.r += WARM.r * e; q.g += WARM.g * e; q.b += WARM.b * e; } }); };
  }
  /** Light of the lamps on six sides of something at a point. */
  private shine(x: number, y: number, z: number, put: (side: number, e: number) => void) {
    for (let i = 0; i < this.at.length; i++) { if (this.lit[i] < 0.01) continue; const dx = this.at[i].x - x, dy = HIGH - y, dz = this.at[i].y - z, r2 = dx * dx + dy * dy + dz * dz + 0.2; if (r2 > 600) continue; const k = (this.lit[i] * POWER) / (r2 * Math.sqrt(r2)); put(dx > 0 ? 0 : 1, Math.abs(dx) * k); put(2, Math.max(0, dy) * k); put(3, Math.max(0, dy) * k * 0.15); put(dz > 0 ? 4 : 5, Math.abs(dz) * k); }
  }
  /** The nearest lamp that is on: rain is seen against it. */
  nearest(x: number, z: number, out: Vector4) { let best = 1e9; out.set(x, HIGH, z, 0); this.at.forEach((p, i) => { const d = (p.x - x) ** 2 + (p.y - z) ** 2; if (d < best && this.lit[i] > 0.05) { best = d; out.set(p.x, HIGH, p.y, this.lit[i] * POWER); } }); return out; }
  /** `dark`: how much of the storm is over the street. `on`: how far along the street the lamps have already noticed. `flash`: a bolt lights the whole sky, so every shadow with it. */
  update(dt: number, dark: number, on: number, flash = 0) {
    this.t += dt; this.g.air.lift = 1 + 0.32 * dark; const d = dark, s = this.shade.setRGB(1 + (LEAD[0] - 1) * d + 2.1 * flash, 1 + (LEAD[1] - 1) * d + 2.45 * flash, 1 + (LEAD[2] - 1) * d + 3.1 * flash), now = d + flash; this.cast.copy(this.clear).multiply(s); let sum = 0;
    this.at.forEach((p, i) => { const k = clamp(on * 2.2 - i * 0.13, 0, 1), cold = k > 0 && k < 1 ? (Math.sin(this.t * 41 + i * 9) * Math.sin(this.t * 13 + i) > 0.1 ? 1 : 0.15) : 1; this.lit[i] = smooth(0, 1, k) * cold; this.on[i].z = this.lit[i]; if (this.place.bulbs[i]) this.place.bulbs[i].on = this.lit[i]; sum += this.lit[i] * (i + 1); });
    if (this.lens) { const k = this.lit.reduce((a, b) => a + b, 0) / Math.max(1, this.lit.length); this.lens.emissive.copy(WARM); this.lens.emissiveIntensity = 26 * k; }
    if (this.halo && Math.abs(sum - this.drawn) > 1e-3) { this.drawn = sum; this.halo.draw(); }
    if (Math.abs(now - this.was) > 0.004) { this.was = now; for (const [q, first] of this.softs) first.forEach((m, k) => { const e = m.elements, o = q.at[k].elements; for (let i = 0; i < 9; i++) o[i] = e[i] * (i % 3 === 0 ? s.r : i % 3 === 1 ? s.g : s.b); }); }
  }
  dispose() { this.g.air.lift = 1; this.halo?.dispose(); if (this.place.level) this.place.level.light.halo = null; }
}

/** A bolt: a crooked ribbon with a few branches, far behind the roofs. It lasts three tenths of a second, and nobody forgets it. */
export class Bolt {
  readonly mesh: Mesh; private look: Look = { color: 0, lit: 0, specular: 0, shine: 0 } as Look; private pos: BufferAttribute; private r = rng(23);
  constructor(private max = 220) {
    const g = new BufferGeometry(), idx: number[] = []; g.setAttribute("position", (this.pos = new BufferAttribute(new Float32Array(max * 12), 3))); for (let i = 0; i < max; i++) idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3); g.setIndex(idx); g.setAttribute("normal", new BufferAttribute(new Float32Array(g.attributes.position.count * 3).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); arrange(g); this.pos = g.attributes.position as BufferAttribute;
    const m = clear({ color: 0xdfe8ff, lit: 0, specular: 0 }, "bolt"); this.look = m.userData.look; m.fog = false; this.mesh = new Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.name = "bolt";
  }
  /** From (x, top, z) down to the roofs, drawn flat for somebody who looks along (dx, dz). */
  strike(x: number, z: number, top: number, foot: number, dx: number, dz: number) {
    const a = this.pos.array as Float32Array, r = this.r, l = Math.hypot(dx, dz) || 1, sx = -dz / l, sz = dx / l; let n = 0; a.fill(0);
    const seg = (u0: number, v0: number, u1: number, v1: number, w0: number, w1: number) => { if (n >= this.max) return; const L = Math.hypot(u1 - u0, v1 - v0) || 1, px = -(v1 - v0) / L, py = (u1 - u0) / L, o = n++ * 12; [[u0, v0, w0], [u0, v0, -w0], [u1, v1, w1], [u1, v1, -w1]].forEach(([u, v, w], k) => { const q = u + px * w; a[o + k * 3] = x + sx * q; a[o + k * 3 + 1] = v + py * w; a[o + k * 3 + 2] = z + sz * q; }); };
    const run = (u: number, v: number, end: number, lean: number, w: number, deep: number) => {
      const steps = Math.ceil((v - end) / 5); for (let i = 0; i < steps && n < this.max; i++) { const k = i / steps, nu = u + lean * 5 + (r() - 0.5) * 9, nv = v - 3 - r() * 4, W = w * (deep ? 1 - k * 0.85 : 1 - k * 0.3); seg(u, v, nu, nv, W, W * 0.96); if (deep < 2 && r() < (deep ? 0.08 : 0.17)) run(nu, nv, nv - (v - end) * (0.2 + r() * 0.35), (r() < 0.5 ? -1 : 1) * (0.5 + r() * 0.7), w * 0.42, deep + 1); u = nu; v = nv; if (v < end) break; }
    }; run(0, top, foot, (r() - 0.5) * 0.4, 0.85, 0); this.pos.needsUpdate = true;
  }
  set(k: number) { this.mesh.visible = k > 0.02; this.look.shine = 34 * k; this.look.opacity = Math.min(1, k * 2.5); }
}

/** Where a gutter has been broken for years the roof comes down in one place: strings of water that thin out, break into beads
 *  and burst on the pavement. They are drawn as slivers that always face the eye. */
export class Spouts {
  readonly mesh: Mesh; private look: Look; private pos: BufferAttribute; private spots: { x: number; y: number; z: number; top: number; k: number }[] = []; private t = 0;
  constructor(place: Place, private each = 34) {
    const r = rng(41), seen: number[] = [];
    for (const b of place.plan.buildings as { poly: [number, number][]; floors: number }[]) for (const [x, z] of b.poly) {
      if (x < 20 || x > 140 || z < 174 || z > 190 || seen.some((q) => Math.abs(q - x) < 7) || r() < 0.25) continue; seen.push(x); const side = z > 181.5 ? -1 : 1, at = { x: x + (r() - 0.5) * 1.4, z: z + side * 0.42 }; this.spots.push({ ...at, y: place.ground.height(at.x, at.z), top: b.floors * 3.5 + 0.8, k: r() });
    }
    const n = Math.max(1, this.spots.length * each), g = new BufferGeometry(), idx: number[] = []; for (let i = 0; i < n; i++) idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3); g.setAttribute("position", new BufferAttribute(new Float32Array(n * 12), 3)); g.setIndex(idx); g.setAttribute("normal", new BufferAttribute(new Float32Array(g.attributes.position.count * 3).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); arrange(g); this.pos = g.attributes.position as BufferAttribute;
    const m = clear({ color: 0xc6d2dc, lit: 0.3, rough: 0.1, specular: 2, shine: 0.05, opacity: 0 }, "spout"); this.look = m.userData.look; this.mesh = new Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.name = "spouts"; this.mesh.userData.unseen = true;
  }
  update(dt: number, rain: number, ex: number, ez: number, blaze: number) {
    this.mesh.visible = rain > 0.35 && this.spots.length > 0; if (!this.mesh.visible) return; this.t += dt; this.look.opacity = 0.3 * smooth(0.35, 0.8, rain); this.look.shine = 0.05 + 1.6 * blaze; const a = this.pos.array as Float32Array; let o = 0;
    for (const s of this.spots) {
      // a rope of water, drawn whole: single drops this fast would be averaged away by the eye that puts the frames together.
      // It leaves the pipe tight, then the air pulls it apart; every bend travels down with the water
      const dx = s.x - ex, dz = s.z - ez, l = Math.hypot(dx, dz) || 1, rx = -dz / l, rz = dx / l, at = (k: number) => {
        const f = k / this.each, fall = f * s.top, when = this.t - Math.sqrt((2 * fall) / 9.81), out = 0.02 + 0.2 * f; return [s.y + s.top - fall, Math.sin(when * 9 + s.k * 30) * out * 0.5 + Math.sin(when * 23 + s.k * 11) * out * 0.3, (0.012 + 0.034 * f) * (0.5 + 0.5 * Math.sin(when * 37 + s.k * 7)) + l * 0.0002];
      };
      for (let i = 0, p = at(0); i < this.each; i++) { const q = at(i + 1); for (const [y, u, w] of [p, q]) for (const e of [-1, 1]) { a[o++] = s.x + rx * (u + e * w); a[o++] = y; a[o++] = s.z + rz * (u + e * w); } p = q; }
    } this.pos.needsUpdate = true;
  }
}
