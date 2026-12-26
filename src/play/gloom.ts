// The dark of a summer storm. The light that Cycles left on the street was measured under a clear sky: here it goes down and
// turns to lead, the lamps on the walls come on one after the other as they do when their eye sees no sun, and far behind
// the roofs a bolt splits the air.
import { BufferAttribute, BufferGeometry, Color, DataTexture, DoubleSide, Group, LinearFilter, LinearMipmapLinearFilter, Matrix3, Mesh, MeshBasicNodeMaterial, RGBAFormat, Vector2, Vector4, type MeshStandardNodeMaterial, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";
import { arrange, clear, type Look, type Soft } from "../core/matter.ts";
import { softAt } from "../actors/lit.ts";
import { daylight } from "../core/taau.ts";
import { clamp, noise1, rng, smooth } from "../core/math.ts";
import type { Game } from "../game.ts";
import { HaloSheet } from "../world/halo.ts";
import type { Place } from "../world/place.ts";
import { doors } from "./volsci.ts";

const { attribute, cameraPosition, cameraProjectionMatrix, exp, float, floor, fract, hash, max, mix, positionGeometry, positionView, screenSize, select, smoothstep, time, uniform, uniformArray, varying, vec2, vec3 } = TSL as any;
type N = any;
/** What is left of the light of the day under the thickest cloud, colour by colour. */
const LEAD = [0.35, 0.405, 0.475] as const, WARM = new Color(1, 0.56, 0.22);
/** Height of a wall lamp, and its light one metre away. */
const HIGH = 4.55, POWER = 7.5;
/** Half the height of a shop door, and what a lit room sends out of it. */
const DOOR = 1.3, ROOM = 6.8;

export class Gloom {
  /** 0 a clear day, 1 the belly of the storm. */
  readonly shade = new Color(1, 1, 1); /** What the light of a clear day is worth here, and with the storm over it. */ private clear = new Color(1, 1, 1); private cast = new Color(); private at: Vector2[]; private on: Vector4[] = []; private halo: HaloSheet | null = null; private lens: MeshStandardNodeMaterial | null = null; private softs = new Map<Soft, Matrix3[]>(); private was = 0; private t = 0; private lit: number[]; private drawn = -1; /** The shops that are open, and how much their light counts by now: under the sun nobody sees it. */ private doors; private open = uniform(0);
  constructor(readonly g: Game, readonly place: Place) {
    this.doors = doors(place); this.at = place.plan.props.filter((p) => p.type === "lamp_wall").map((p) => new Vector2(p.x, p.z)); this.lit = this.at.map(() => 0); if (place.level) { this.clear = place.level.light.shade?.clone() ?? this.clear; place.level.light.shade = this.cast; } this.cast.copy(this.clear);
    if (this.at.length && place.level) {
      const xs = this.at.map((p) => p.x), zs = this.at.map((p) => p.y), box: [number, number, number, number] = [Math.min(...xs) - 16, Math.min(...zs) - 16, Math.max(...xs) + 16, Math.max(...zs) + 16]; this.on = this.at.map((p) => new Vector4(p.x, p.y, 0, 0)); const L = uniformArray(this.on);
      const pool = (xz: any) => { let sum: any = float(0); for (let i = 0; i < this.on.length; i++) { const l = L.element(i), d = vec2(xz).sub(l.xy), r2 = d.dot(d).add(HIGH * HIGH); sum = sum.add(l.z.mul(HIGH * POWER).div(r2.mul(r2.sqrt()))); } return sum; };
      // a door is a sheet of light as tall as a man: straight ahead of it the pavement has the most, along the wall nothing, and the legs of the chairs in front of it have a lit side
      const spill = (xz: N) => { let sum: N = vec3(0); for (const q of this.doors) { const d = vec2(xz).sub(vec2(q.x, q.z)), r2 = d.dot(d).add(DOOR * DOOR + 0.5), k = d.dot(vec2(q.dx, q.dz)).max(0).mul(ROOM * q.power).div(r2.mul(r2)); sum = sum.add(vec3(DOOR, d.x.negate(), d.y.negate()).mul(k)); } return sum.mul(this.open); };
      this.halo = new HaloSheet(g.stage.renderer, pool, box, WARM.clone(), 512, 512, this.doors.length ? spill : undefined, true); this.halo.lamp = new Vector2(HIGH, POWER); place.level.light.halo = this.halo;
    }
    // everything that stands still was given its light once, for a clear day
    place.root.traverse((o: Object3D) => { const s = o.userData.soft as Soft | undefined; if (s && !this.softs.has(s)) this.softs.set(s, s.at.map((m) => m.clone())); for (const m of [(o as Mesh).material].flat() as any[]) if (m?.name === "light_lamp") this.lens = m; });
    place.lamps = (x, y, z, out) => { for (const c of out) { c.r *= this.shade.r; c.g *= this.shade.g; c.b *= this.shade.b; } this.shine(x, y + 0.6, z, (i, e) => { const c = out[i], d = out[i + 6]; for (const q of [c, d]) { q.r += WARM.r * e; q.g += WARM.g * e; q.b += WARM.b * e; } }); };
  }
  /** Light of the lamps on six sides of something at a point. */
  private shine(x: number, y: number, z: number, put: (side: number, e: number) => void) {
    for (let i = 0; i < this.at.length; i++) { if (this.lit[i] < 0.01) continue; const dx = this.at[i].x - x, dy = HIGH - y, dz = this.at[i].y - z, r2 = dx * dx + dy * dy + dz * dz + 0.2; if (r2 > 600) continue; const k = (this.lit[i] * POWER) / (r2 * Math.sqrt(r2)); put(dx > 0 ? 0 : 1, Math.abs(dx) * k); put(2, Math.max(0, dy) * k); put(3, Math.max(0, dy) * k * 0.15); put(dz > 0 ? 4 : 5, Math.abs(dz) * k); }
    for (const q of this.doors) { const dx = q.x - x, dz = q.z - z, out = -(dx * q.dx + dz * q.dz), r2 = dx * dx + dz * dz + 0.8; if (out <= 0 || r2 > 90) continue; const k = (out * ROOM * q.power * (this.open.value as number)) / (r2 * r2); put(dx > 0 ? 0 : 1, Math.abs(dx) * k); put(dz > 0 ? 4 : 5, Math.abs(dz) * k); put(3, k * 0.4); }
  }
  /** The nearest lamps that are on, one for each of `out`: rain is seen against them. */
  nearest(x: number, z: number, out: Vector4[]) { const near = this.at.map((p, i) => [(p.x - x) ** 2 + (p.y - z) ** 2, i]).filter(([, i]) => this.lit[i] > 0.05).sort((a, b) => a[0] - b[0]); out.forEach((o, k) => { const q = near[k]; if (q) o.set(this.at[q[1]].x, HIGH, this.at[q[1]].y, this.lit[q[1]] * POWER); else o.set(x, HIGH, z, 0); }); }
  /** `dark`: how much of the storm is over the street. `on`: how far along the street the lamps have already noticed. `flash`: a bolt lights the whole sky, so every shadow with it. */
  update(dt: number, dark: number, on: number, flash = 0) {
    this.t += dt; this.g.air.lift = 1 + 0.42 * dark; const d = dark, s = this.shade.setRGB(1 + (LEAD[0] - 1) * d + 2.1 * flash, 1 + (LEAD[1] - 1) * d + 2.45 * flash, 1 + (LEAD[2] - 1) * d + 3.1 * flash), now = d + flash; this.cast.copy(this.clear).multiply(s).multiplyScalar(1 - 0.33 * dark); /* the shade of a clear noon is full of blue sky: a storm has none of it */ daylight.now = (s.r * 0.25 + s.g * 0.65 + s.b * 0.1) * (1 - 0.33 * dark); let sum = 0;
    this.at.forEach((_, i) => { const k = clamp(on * 2.2 - i * 0.13, 0, 1), cold = k > 0 && k < 1 ? (Math.sin(this.t * 41 + i * 9) * Math.sin(this.t * 13 + i) > 0.1 ? 1 : 0.15) : 1; this.lit[i] = smooth(0, 1, k) * cold; this.on[i].z = this.lit[i]; if (this.place.bulbs[i]) this.place.bulbs[i].on = this.lit[i]; sum += this.lit[i] * (i + 1); }); this.open.value = smooth(0.1, 0.7, dark); sum += (this.open.value as number) * 0.31;
    if (this.lens) { const k = this.lit.reduce((a, b) => a + b, 0) / Math.max(1, this.lit.length); this.lens.emissive.copy(WARM); this.lens.emissiveIntensity = 26 * k; }
    if (this.halo && Math.abs(sum - this.drawn) > 1e-3) { this.drawn = sum; this.halo.draw(); }
    if (Math.abs(now - this.was) > 0.004) { this.was = now; for (const [q, first] of this.softs) first.forEach((m, k) => { const e = m.elements, o = q.at[k].elements; for (let i = 0; i < 9; i++) o[i] = e[i] * (i % 3 === 0 ? s.r : i % 3 === 1 ? s.g : s.b); }); }
  }
  dispose() { this.g.air.lift = 1; daylight.now = 1; this.halo?.dispose(); if (this.place.level) this.place.level.light.halo = null; }
}

/** Light with no edge, in the alpha of a picture. `u` goes across a ribbon, or a card; `v` says how strong it is there, or goes across the card the other way. */
function fade(card: boolean) {
  const n = 64, px = new Uint8Array(n * n * 4).fill(255); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const a = ((x + 0.5) / n) * 2 - 1, b = ((y + 0.5) / n) * 2 - 1, r = card ? Math.min(1, a * a + b * b) : a * a; px[(y * n + x) * 4 + 3] = Math.round(255 * Math.exp(-4.2 * r) * (1 - r) * (card ? 1 : (y + 0.5) / n)); }
  const t = new DataTexture(px, n, n, RGBAFormat); t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
/** A bolt, far behind the roofs: a white thread that forks and forks again, thinner at every fork, the air that glows round it, and the belly of the cloud
 *  it comes out of. It lasts three tenths of a second, and nobody forgets it. */
export class Bolt {
  readonly mesh = new Group(); private parts: { pos: BufferAttribute; uv: BufferAttribute; look: Look; shine: number; max: number }[] = []; private r = rng(23);
  constructor() {
    for (const [name, max, card, shine, color] of [["cloud", 1, true, 1.5, 0xc3d2ff], ["air", 10, false, 3.2, 0xa9bcff], ["bolt", 330, false, 60, 0xe6ecff]] as const) {
      const g = new BufferGeometry(), idx: number[] = []; for (let i = 0; i < max; i++) idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3);
      g.setAttribute("position", new BufferAttribute(new Float32Array(max * 12), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(max * 12).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(max * 8), 2)); g.setIndex(idx); arrange(g);
      const m = clear({ map: fade(card), color, lit: 0, specular: 0, shine: 0 }, name), o = new Mesh(g, m); m.fog = false; o.frustumCulled = false; o.renderOrder = this.parts.length + 1; o.name = name; this.mesh.add(o); this.parts.push({ pos: g.attributes.position as BufferAttribute, uv: g.attributes.uv as BufferAttribute, look: m.userData.look, shine, max });
    }
    this.mesh.name = "bolt"; this.mesh.visible = false;
  }
  /** From (x, top, z) down behind the roofs, drawn flat for somebody who looks along (dx, dz). */
  strike(x: number, z: number, top: number, foot: number, dx: number, dz: number) {
    const r = this.r, l = Math.hypot(dx, dz) || 1, sx = -dz / l, sz = dx / l, n = [0, 0, 0]; type P = [number, number];
    for (const p of this.parts) (p.pos.array as Float32Array).fill(0);
    const put = (k: number, a: P, b: P, wa: number, wb: number, va: number, vb: number) => {
      const { pos, uv, max } = this.parts[k]; if (n[k] >= max) return; const L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, px = -(b[1] - a[1]) / L, py = (b[0] - a[0]) / L, i = n[k]++ * 4;
      ([[a, wa, va, 1], [a, -wa, va, 0], [b, wb, vb, 1], [b, -wb, vb, 0]] as const).forEach(([p, w, v, u], j) => { const q = p[0] + px * w; pos.setXYZ(i + j, x + sx * q, p[1] + py * w, z + sz * q); uv.setXY(i + j, u, v); });
    };
    // halfway between two points it always goes a little off, and so does each half: that is all there is to the shape of a bolt
    const crook = (a: P, b: P, times: number, k: number) => { let pts = [a, b]; for (let t = 0; t < times; t++) pts = pts.flatMap((p, i) => { const q = pts[i + 1]; if (!q) return [p]; const m = (r() + r() - 1) * k; return [p, [(p[0] + q[0]) / 2 - (q[1] - p[1]) * m, (p[1] + q[1]) / 2 + (q[0] - p[0]) * m] as P]; }); return pts; };
    const thread = (pts: P[], w0: number, w1: number, v0: number, v1: number) => { const e = pts.length - 1; for (let i = 0; i < e; i++) put(2, pts[i], pts[i + 1], w0 + ((w1 - w0) * i) / e, w0 + ((w1 - w0) * (i + 1)) / e, v0 + ((v1 - v0) * i) / e, v0 + ((v1 - v0) * (i + 1)) / e); };
    const fork = (pts: P[], many: number, long: number, v: number, deep: number) => { for (let j = 0; j < many; j++) {
      const i = Math.floor((0.12 + 0.62 * ((j + r()) / many)) * (pts.length - 1)), [u, h] = pts[i], [u1, h1] = pts[Math.min(pts.length - 1, i + 4)], way = Math.atan2(u1 - u, h - h1) + (r() < 0.5 ? -1 : 1) * (0.45 + r() * 0.6), L = long * (0.5 + r() * 0.9), b = crook([u, h], [u + Math.sin(way) * L, h - Math.cos(way) * L], 5 - deep, 0.24); thread(b, 0.8, 0.5, v, v * 0.12); if (deep < 2) fork(b, 2, L * 0.4, v * 0.45, deep + 1);
    } };
    const main = crook([0, top], [(r() - 0.5) * (top - foot) * 0.35, foot], 6, 0.2); thread(main, 1.15, 0.95, 1, 0.8); fork(main, 6, (top - foot) * 0.26, 0.42, 1);
    for (let i = 0; i + 8 < main.length; i += 8) put(1, main[i], main[i + 8], 15, 15, 0.42, 0.42);
    put(0, [0, top + 120], [0, top - 120], 210, 210, 1, 0); for (const p of this.parts) { p.pos.needsUpdate = true; p.uv.needsUpdate = true; }
  }
  set(k: number) { this.mesh.visible = k > 0.02; for (const p of this.parts) { p.look.shine = p.shine * k; p.look.opacity = Math.min(1, k * 2.5); } }
}

/** Where a gutter has been broken for years the roof comes down in one place: a thread of water that wavers, tears and closes again, a dust of
 *  tiny splashes where it lands, and a dark tongue that runs from there to the kerb. Too quick to have a past: the water is drawn clean, like the drops. */
export class Spouts {
  readonly mesh: Mesh; private tongue: Mesh | null = null; private power = uniform(0); private some = false;
  constructor(readonly g: Game, place: Place) {
    const r = rng(41), seen: number[] = [], P: number[] = [], F: number[] = [], K: number[] = [], idx: number[] = [], feet: { x: number; z: number; side: number; k: number }[] = [], { stage, rainfall: R } = g, wall = stage.wall, /** A phone gets the thread and a few crumbs, and no tongue on the pavement. */ [rows, dust] = stage.tier.lod === 1 ? [14, 8] : [28, 34];
    const strip = (n: number, x: number, y: number, z: number, top: number, k: number, kind: number) => { const o = K.length; for (let i = 0; i <= n; i++) for (const e of [-1, 1]) { P.push(e, i / n, kind); F.push(x, y, z, top); K.push(k); if (e > 0 && i < n) { const a = o + i * 2; idx.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } } };
    for (const b of place.plan.buildings as { poly: [number, number][]; floors: number }[]) for (const [x, z] of b.poly) {
      if (x < 20 || x > 140 || z < 174 || z > 190 || seen.some((q) => Math.abs(q - x) < 7) || r() < 0.25) continue; seen.push(x); const side = z > 181.5 ? -1 : 1, X = x + (r() - 0.5) * 1.4, Z = z + side * 0.42, y = place.ground.height(X, Z), k = r(); strip(rows, X, y, Z, b.floors * 3.5 + 0.8, k, 0); feet.push({ x: X, z: Z, side, k });
      for (let j = 0; j < dust; j++) strip(1, X, y, Z, r(), r(), 1);
    }
    this.some = K.length > 0; if (!this.some) strip(1, 0, -99, 0, 1, 0, 0);
    const geo = new BufferGeometry(); geo.setAttribute("position", new BufferAttribute(new Float32Array(P), 3)); geo.setAttribute("foot", new BufferAttribute(new Float32Array(F), 4)); geo.setAttribute("seed", new BufferAttribute(new Float32Array(K), 1)); geo.setIndex(idx);
    const m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, depthTest: !wall, side: DoubleSide }), p = positionGeometry as N, foot = attribute("foot", "vec4") as N, seed = attribute("seed", "float") as N, lands = p.z.greaterThan(0.5) as N, to = cameraPosition.sub(foot.xyz) as N, flat = vec3(to.z, 0, to.x.negate()).normalize() as N, pixel = to.length().mul(2).div(cameraProjectionMatrix.element(1).y.mul(screenSize.y)).toVar() as N, wide = max(mix(0.03, 0.1, p.y), pixel.mul(3)).toVar() as N, fall = p.y.mul(foot.w) as N;
    // a splash is a crumb of water on its way up or down, drawn as the line it makes while the shutter is open: never a ball. Each has its own arc, and a new one every time
    const life = time.mul(seed.mul(1.7).add(2.4)).add(foot.w.mul(29)) as N, n = floor(life), t = fract(life).toVar() as N, a = hash(n.mul(17).add(seed.mul(9973))).mul(6.283).toVar() as N, b = hash(n.mul(31).add(foot.w.mul(7919))).toVar() as N, up = b.mul(1.5).add(0.45).toVar() as N, out = hash(n.mul(53).add(seed.mul(3571))).mul(0.75).add(0.12).toVar() as N, air = up.mul(2 / 9.81).toVar() as N, s = t.mul(air).toVar() as N;
    const v = vec3(a.cos().mul(out), up.sub(s.mul(9.81)), a.sin().mul(out)).toVar() as N, at = vec3(a.cos().mul(out).mul(s), up.mul(s).sub(s.mul(s).mul(4.9)).add(0.006), a.sin().mul(out).mul(s)) as N, crumb = max(b.mul(0.0011).add(0.0008), pixel.mul(0.8)) as N, across_ = v.cross(to).normalize() as N;
    m.positionNode = foot.xyz.add(select(lands, at.add(v.mul(p.y.sub(0.5)).mul(1 / 70)).add(across_.mul(p.x).mul(crumb)), flat.mul(p.x.mul(wide)).add(vec3(0, foot.w.sub(fall), 0))));
    const f = varying(p.y) as N, X = varying(p.x.mul(wide)) as N, across = varying(p.x) as N, k = varying(seed) as N, down = varying(fall) as N, kind = varying(p.z) as N, px = varying(pixel) as N, faint = varying(t.oneMinus().mul(b.mul(0.0011).add(0.0008).div(crumb).sqrt())) as N;
    const slow = (x: N) => { const i = floor(x), q = fract(x); return mix(hash(i), hash(i.add(1)), q.mul(q).mul(float(3).sub(q.mul(2)))); };
    // whatever a drop did when it left the pipe it goes on doing while it falls: bends and gaps travel down with the water, and stretch
    const when = time.add(20).add(k.mul(50)).sub(down.mul(2 / 9.81).sqrt()).toVar(); let dry: N = float(1);
    for (const [j, [a, b, c, share]] of [[9, 23, 13, 1], [7.3, 19, 27, 0.6], [11.7, 29, 41, 0.45]].entries()) {
      const at = slow(when.mul(a).add(j * 31)).sub(0.5).mul(f.mul(0.055).add(0.008)).add(slow(when.mul(b).add(j * 7)).sub(0.5).mul(f.mul(0.035).add(0.004))), thick = mix(0.0055, 0.0028, f).mul(slow(when.mul(c).add(j * 13)).mul(1.3).add(0.35)).toVar(), w = max(thick, px.mul(0.75)), whole = smoothstep(f.mul(f).mul(0.62).add(0.12), f.mul(f).mul(0.5).add(0.5), slow(when.mul(c * 2.3).add(j * 97)));
      dry = dry.mul(exp(X.sub(at).div(w).pow(2).negate()).mul(thick.div(w).sqrt()).mul(whole).mul(share).mul(0.62).oneMinus());
    }
    const along = f.mul(2).sub(1), line = exp(across.mul(across).mul(-3.2)).mul(along.mul(along).oneMinus()).mul(faint).mul(0.42);
    m.colorNode = varying((R.air as N).mul(0.6).add((R.warm as N).mul((R.lamp as N).w.mul(0.02)))); m.opacityNode = select(kind.greaterThan(0.5), line, dry.oneMinus().mul(smoothstep(0, 0.05, f)).mul(0.19)).mul(this.power).mul(wall ? smoothstep(-0.03, 0.03, positionView.z.sub(wall)) : 1); m.name = "spout"; m.toneMapped = false;
    this.mesh = new Mesh(geo, m); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.name = "spouts"; this.mesh.renderOrder = 4; (wall ? stage.over : place.root).add(this.mesh); if (this.some) void stage.prepare(this.mesh).catch(() => {});
    if (feet.length && stage.tier.lod !== 1) { this.tongue = run(feet, place); this.tongue.visible = false; if (g.soft) this.tongue.userData.soft = softAt(g.soft, 75, 1, 182); place.root.add(this.tongue); }
  }
  update(rain: number) { this.mesh.visible = this.some && rain > 0.35; this.power.value = smooth(0.35, 0.8, rain); if (this.tongue) { this.tongue.visible = this.mesh.visible; ((this.tongue.material as MeshStandardNodeMaterial).userData.look as Look).opacity = this.power.value as number; } }
  dispose() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); (this.mesh.material as MeshBasicNodeMaterial).dispose(); if (this.tongue) { this.tongue.removeFromParent(); this.tongue.geometry.dispose(); const m = this.tongue.material as MeshStandardNodeMaterial; m.userData.look.map?.dispose(); m.dispose(); } }
}

/** Water on its way to the kerb: a dark tongue that wanders, splits round what stands higher and drops over the edge. It lies on the pavement as the pavement lies. */
function run(feet: { x: number; z: number; side: number; k: number }[], place: Place): Mesh {
  const NX = 64, NY = 128, px = new Uint8Array(NX * NY * 4), LONG = 1.72, WIDE = 0.62, N = 9, M = 4;
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const v = (j + 0.5) / NY, u = ((i + 0.5) / NX) * 2 - 1, bend = (noise1(v * 3.1 + 7) - 0.5) * 0.7 * smooth(0, 0.3, v), half = 0.34 * smooth(-0.06, 0.1, v) * (1 - 0.45 * smooth(0.1, 0.45, v)) + (noise1(v * 11 + 3) - 0.5) * 0.2 + 0.06, d = Math.abs(u - bend) - half, fork = Math.abs(u - bend - 0.42 * smooth(0.45, 0.8, v)) - 0.1 * smooth(0.45, 0.6, v), o = (j * NX + i) * 4;
    px[o + 3] = 200 * Math.max(smooth(0.09, -0.07, d + (noise1(i * 0.31 + j * 0.27) - 0.5) * 0.1), 0.85 * smooth(0.06, -0.04, fork)) * smooth(1, 0.7, Math.abs(u)) * smooth(0, 0.05, v) * smooth(1, 0.985, v);
  }
  const map = new DataTexture(px, NX, NY, RGBAFormat); map.minFilter = map.magFilter = LinearFilter; map.needsUpdate = true; const pos: number[] = [], uvs: number[] = [], nor: number[] = [], idx: number[] = [];
  for (const q of feet) { const o = pos.length / 3; for (let j = 0; j <= N; j++) for (let i = 0; i <= M; i++) { const v = j / N, u = (i / M) * 2 - 1, x = q.x + (u * WIDE) / 2 + (q.k - 0.5) * 0.5 * v, z = q.z - q.side * 0.16 + q.side * v * LONG; pos.push(x, place.ground.height(x, z) + 0.006, z); nor.push(0, 1, 0); uvs.push(q.k > 0.5 ? i / M : 1 - i / M, v); if (i && j) { const a = o + j * (M + 1) + i; idx.push(a, a - 1, a - M - 1, a - 1, a - M - 2, a - M - 1); } } }
  const geo = new BufferGeometry(); geo.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3)); geo.setAttribute("normal", new BufferAttribute(new Float32Array(nor), 3)); geo.setAttribute("uv", new BufferAttribute(new Float32Array(uvs), 2)); geo.setIndex(idx);
  const o = new Mesh(arrange(geo), clear({ map, lit: 0, specular: 0.12, rough: 0.4 }, "stain")); o.name = "tongues"; o.receiveShadow = true; o.renderOrder = 1; o.userData.unseen = true; return o;
}
