// The dark of a summer storm. The light that Cycles left on the street was measured under a clear sky: here it goes down and
// turns to lead, the lamps on the walls come on one after the other as they do when their eye sees no sun, and far behind
// the roofs a bolt splits the air.
import { BufferAttribute, BufferGeometry, Color, DoubleSide, Matrix3, Mesh, MeshBasicNodeMaterial, Vector2, Vector4, type MeshStandardNodeMaterial, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";
import { arrange, clear, type Look, type Soft } from "../core/matter.ts";
import { clamp, rng, smooth } from "../core/math.ts";
import type { Game } from "../game.ts";
import { HaloSheet } from "../world/halo.ts";
import type { Place } from "../world/place.ts";

const { attribute, cameraPosition, exp, float, floor, fract, hash, max, mix, positionGeometry, positionView, select, sin, smoothstep, time, uniform, uniformArray, varying, vec2, vec3 } = TSL as any;
type N = any;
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
  /** The nearest lamps that are on, one for each of `out`: rain is seen against them. */
  nearest(x: number, z: number, out: Vector4[]) { const near = this.at.map((p, i) => [(p.x - x) ** 2 + (p.y - z) ** 2, i]).filter(([, i]) => this.lit[i] > 0.05).sort((a, b) => a[0] - b[0]); out.forEach((o, k) => { const q = near[k]; if (q) o.set(this.at[q[1]].x, HIGH, this.at[q[1]].y, this.lit[q[1]] * POWER); else o.set(x, HIGH, z, 0); }); }
  /** `dark`: how much of the storm is over the street. `on`: how far along the street the lamps have already noticed. `flash`: a bolt lights the whole sky, so every shadow with it. */
  update(dt: number, dark: number, on: number, flash = 0) {
    this.t += dt; this.g.air.lift = 1 + 0.42 * dark; const d = dark, s = this.shade.setRGB(1 + (LEAD[0] - 1) * d + 2.1 * flash, 1 + (LEAD[1] - 1) * d + 2.45 * flash, 1 + (LEAD[2] - 1) * d + 3.1 * flash), now = d + flash; this.cast.copy(this.clear).multiply(s); let sum = 0;
    this.at.forEach((_, i) => { const k = clamp(on * 2.2 - i * 0.13, 0, 1), cold = k > 0 && k < 1 ? (Math.sin(this.t * 41 + i * 9) * Math.sin(this.t * 13 + i) > 0.1 ? 1 : 0.15) : 1; this.lit[i] = smooth(0, 1, k) * cold; this.on[i].z = this.lit[i]; if (this.place.bulbs[i]) this.place.bulbs[i].on = this.lit[i]; sum += this.lit[i] * (i + 1); });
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

/** Where a gutter has been broken for years the roof comes down in one place: two or three threads of water that waver together, thin
 *  out, break into beads on the way, and make a small commotion where they land. Too quick to have a past: drawn clean, like the drops. */
export class Spouts {
  readonly mesh: Mesh; private power = uniform(0); private some = false;
  constructor(readonly g: Game, place: Place, rows = 16) {
    const r = rng(41), seen: number[] = [], P: number[] = [], F: number[] = [], K: number[] = [], idx: number[] = [], { stage, rainfall: R } = g, wall = stage.wall;
    const strip = (n: number, x: number, y: number, z: number, top: number, k: number, lands: number) => { const o = K.length; for (let i = 0; i <= n; i++) for (const e of [-1, 1]) { P.push(e, i / n, lands); F.push(x, y, z, top); K.push(k); if (e > 0 && i < n) { const a = o + i * 2; idx.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } } };
    for (const b of place.plan.buildings as { poly: [number, number][]; floors: number }[]) for (const [x, z] of b.poly) {
      if (x < 20 || x > 140 || z < 174 || z > 190 || seen.some((q) => Math.abs(q - x) < 7) || r() < 0.25) continue; seen.push(x); const side = z > 181.5 ? -1 : 1, X = x + (r() - 0.5) * 1.4, Z = z + side * 0.42, y = place.ground.height(X, Z), k = r(); strip(rows, X, y, Z, b.floors * 3.5 + 0.8, k, 0); strip(1, X, y, Z, 0, k, 1);
    }
    this.some = K.length > 0; if (!this.some) strip(1, 0, -99, 0, 1, 0, 0);
    const geo = new BufferGeometry(); geo.setAttribute("position", new BufferAttribute(new Float32Array(P), 3)); geo.setAttribute("foot", new BufferAttribute(new Float32Array(F), 4)); geo.setAttribute("seed", new BufferAttribute(new Float32Array(K), 1)); geo.setIndex(idx);
    const m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, depthTest: !wall, side: DoubleSide }), p = positionGeometry as N, foot = attribute("foot", "vec4") as N, seed = attribute("seed", "float") as N, lands = p.z.greaterThan(0.5) as N, to = cameraPosition.sub(foot.xyz) as N, flat = vec3(to.z, 0, to.x.negate()).normalize() as N, wide = mix(0.045, 0.2, p.y) as N, fall = p.y.mul(foot.w) as N;
    m.positionNode = foot.xyz.add(flat.mul(p.x.mul(select(lands, 0.5, wide)))).add(vec3(0, select(lands, p.y.mul(0.5), foot.w.sub(fall)), 0));
    const f = varying(p.y) as N, X = varying(p.x.mul(wide)) as N, across = varying(p.x) as N, k = varying(seed) as N, down = varying(fall) as N, kind = varying(p.z) as N, pixel = varying(to.length().mul(0.0011)) as N;
    const slow = (x: N) => { const i = floor(x), q = fract(x); return mix(hash(i), hash(i.add(1)), q.mul(q).mul(float(3).sub(q.mul(2)))); };
    // whatever a drop did when it left the pipe it goes on doing while it falls: bends and gaps travel down with the water, and stretch
    const when = time.add(20).add(k.mul(50)).sub(down.mul(2 / 9.81).sqrt()).toVar(); let dry: N = float(1);
    for (const [j, [a, b, c]] of [[9, 23, 13], [7.3, 19, 17], [11.7, 29, 11]].entries()) {
      const at = sin(when.mul(a).add(j * 2.1)).mul(0.5).add(sin(when.mul(b).add(j)).mul(0.28)).mul(f.mul(0.13).add(0.012)), thin = mix(0.008, 0.0036, f), w = max(thin, pixel), whole = smoothstep(f.mul(0.5).add(0.18), f.mul(0.5).add(0.42), slow(when.mul(c * 1.9).add(j * 97)));
      dry = dry.mul(exp(X.sub(at).div(w).pow(2).negate()).mul(thin.div(w)).mul(whole).mul(0.5).oneMinus());
    }
    // where it lands: beads thrown up on their own arcs, over a breath of spray
    const e = vec2(across.mul(0.5), f.mul(0.5)); let burst: N = exp(vec2(e.x.div(0.2), e.y.sub(0.03).div(0.055)).length().pow(2).negate()).mul(0.13);
    for (let j = 0; j < 7; j++) { const life = time.mul(2.6 + (j % 3) * 0.5).add(k.mul(9)).add(j * 0.37), n = floor(life), t = fract(life), d = hash(n.add(j * 131)), u = hash(n.add(j * 57 + 900)), c = vec2(d.sub(0.5).mul(0.86).mul(t), t.mul(t.oneMinus()).mul(u.mul(0.9).add(0.35)).add(0.012)); burst = burst.add(exp(e.sub(c).dot(e.sub(c)).mul(-9000)).mul(t.oneMinus()).mul(0.55)); }
    m.colorNode = varying((R.air as N).mul(1.05).add((R.warm as N).mul((R.lamp as N).w.mul(0.02)))); m.opacityNode = select(kind.greaterThan(0.5), burst.min(0.6).mul(0.8), dry.oneMinus().mul(smoothstep(0, 0.05, f)).mul(0.27)).mul(this.power).mul(wall ? smoothstep(-0.03, 0.03, positionView.z.sub(wall)) : 1); m.name = "spout"; m.toneMapped = false;
    this.mesh = new Mesh(geo, m); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.name = "spouts"; this.mesh.renderOrder = 4; (wall ? stage.over : place.root).add(this.mesh); if (this.some) void stage.prepare(this.mesh).catch(() => {});
  }
  update(rain: number) { this.mesh.visible = this.some && rain > 0.35; this.power.value = smooth(0.35, 0.8, rain); }
  dispose() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); (this.mesh.material as MeshBasicNodeMaterial).dispose(); }
}
