// Everything that sleeps along the kerb: cars, vans, three-wheelers, scooters on their stands. One model for each kind,
// painted many times, close ones in full detail. They reflect the street because they borrow the cube of whoever rides by.
import { BufferGeometry, Color, Euler, Group, Matrix4, Mesh, Quaternion, Vector3, type Material, type MeshStandardNodeMaterial, type Object3D } from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { RESTING } from "../actors/bodies.ts";
import { softAt, type SoftLight } from "../actors/lit.ts";
import type { Assets } from "../core/assets.ts";
import { arrange, matter, type Soft } from "../core/matter.ts";
import { pack } from "../core/pack.ts";
import type { Place } from "./place.ts";
import { plateOf, plates, type Plate } from "./plates.ts";
import { slim } from "./thrift.ts";
import type { Foot } from "./stains.ts";

/** Colour over the neutral paint of the model, then how metallic and how rough compared with it. */
type Paint = [number, number, number, number?, number?];
interface Kind { files: [string, string]; /** Half width, half length, distance between the axles. */ size: [number, number, number]; close: number; far: number; paints: Record<string, Paint[]> }
const PANDA: Record<string, Paint[]> = { white: [[0.8, 0.8, 0.76]], red: [[0.4, 0.03, 0.026]], green: [[0.05, 0.155, 0.095]], blue: [[0.05, 0.1, 0.23]], any: [[0.58, 0.5, 0.35], [0.8, 0.8, 0.76]], sale: [[0.306, 0.525, 0.7]] };
const KINDS: Record<string, Kind> = {
  panda: { files: ["panda", "panda_lod1"], size: [0.76, 1.7, 2.16], close: 14, far: 260, paints: PANDA },
  city: { files: ["car_city", "car_city_lod1"], size: [0.8, 1.82, 2.3], close: 14, far: 260, paints: { white: [[0.72, 0.69, 0.6]], red: [[0.42, 0.031, 0.026]], blue: [[0.11, 0.26, 0.3]], any: [[0.027, 0.027, 0.031], [0.72, 0.69, 0.6]] } },
  hatch: { files: ["car_hatch", "car_hatch_lod1"], size: [0.86, 2.0, 2.5], close: 14, far: 260, paints: { grey: [[0.5, 0.51, 0.525], [0.106, 0.112, 0.125]], blue: [[0.037, 0.075, 0.2, 0.8]], white: [[0.8, 0.8, 0.78, 0, 1.1]], any: [[0.3, 0.31, 0.32], [0.03, 0.031, 0.035]] } },
  van: { files: ["van", "van_lod1"], size: [1.0, 2.6, 3.1], close: 14, far: 300, paints: { white: [[0.82, 0.82, 0.8]], any: [[0.34, 0.35, 0.36]] } },
  ape: { files: ["ape", "ape_lod1"], size: [0.64, 1.4, 1.8], close: 13, far: 200, paints: { any: [[0.094, 0.194, 0.137], [0.125, 0.25, 0.375], [0.75, 0.74, 0.68]] } },
  // this one leaves the factory painted: these are changes to its grey
  scooters: { files: ["scooter_lod1", "scooter_lod2"], size: [0.3, 0.95, 1.33], close: 11, far: 150, paints: { any: [[1, 1, 1], [0.2, 0.2, 0.21], [4.6, 4.5, 4.2], [0.2, 0.2, 0.21], [2.7, 0.16, 0.14], [0.35, 0.6, 1.25]] } },
};
/** Metres beyond which a phone draws a slimmer version, and what share of the triangles it has. */
const SLIM = [[11, 0.35], [28, 0.1]] as const;
const rnd = (n: number) => { const v = Math.sin(n * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v); };

interface Piece { geo: BufferGeometry; src: Material }
/** One mesh per material, wheels and doors where the model has them. */
function flatten(gltf: GLTF, change?: (o: Object3D) => void): Piece[] {
  const root = gltf.scene.clone(true), by = new Map<Material, BufferGeometry[]>(); change?.(root); root.updateMatrixWorld(true);
  root.traverse((o) => { const m = o as Mesh; if (m.isMesh) by.set(m.material as Material, [...(by.get(m.material as Material) ?? []), arrange(m.geometry).clone().applyMatrix4(m.matrixWorld)]); });
  return [...by].map(([src, list]) => { const geo = list.length > 1 ? mergeGeometries(list)! : list[0]; geo.userData.arranged = true; geo.computeBoundingSphere(); return { geo, src }; });
}

interface Spot { m: Matrix4; paint: Paint; tint: Color; soft?: Soft; x: number; z: number }
class Fleet {
  readonly root = new Group(); private made = new Map<string, MeshStandardNodeMaterial>(); private rough: Mesh[][]; private fine: { at: number; parts: Mesh[]; pieces: Piece[] }[] = []; private was = ""; /** Close when their detail arrived: they keep the simple version until nobody looks, or somebody would see them change. */ private late = new Set<number>(); private x = 1e9; private z = 1e9;
  constructor(readonly kind: Kind, rough: Piece[], readonly spots: Spot[]) {
    this.rough = spots.map((s) => rough.map((p) => this.park(this.part(p, s), s)));
    this.root.add(...this.rough.flat()); this.full = rough.map((p) => p.geo);
  }
  /** The versions for close up. They come later. */
  detail(fine: Piece[]) {
    const spots = this.spots; this.fine = Array.from({ length: Math.min(3, spots.length) }, () => ({ at: -1, pieces: fine, parts: fine.map((p) => { const m = this.part(p, spots[0]); m.userData.unseen = true; m.visible = false; return m; }) }));
    this.root.add(...this.fine.flatMap((f) => f.parts)); if (pack.riding) this.spots.forEach((s, i) => { if (Math.hypot(s.x - this.x, s.z - this.z) < this.kind.close + 1) this.late.add(i); }); this.was = "";
  }
  /** On phones: from across the road, a third of the triangles; from further away, a tenth. */
  thin(slim: BufferGeometry[][]) { this.slim = slim; this.weigh(); }
  dispose() { for (const g of [...this.full, ...(this.slim ?? []).flat()]) g.dispose(); }
  private slim: BufferGeometry[][] | null = null; full: BufferGeometry[] = []; private thinned = new Map<number, number>();
  private weigh() { if (!this.slim) return; this.spots.forEach((s, i) => { const d = Math.hypot(s.x - this.x, s.z - this.z), far = SLIM.filter(([at]) => d > at).length; if (far === (this.thinned.get(i) ?? 0)) return; this.thinned.set(i, far); this.rough[i].forEach((m, k) => { m.geometry = (far ? this.slim![far - 1] : this.full)[k]; }); }); }
  private look(p: Piece, [, , , metal = 1, rough = 1]: Paint) {
    const paint = p.src.name === "paint", k = `${p.src.uuid}${paint ? `${metal},${rough}` : ""}`; let m = this.made.get(k);
    if (!m) this.made.set(k, (m = matter(p.src, (l, x) => { if (paint) { l.coat = 1; l.coatRough = 0.05; l.metal = metal; l.rough = rough; }
      // from the street the window of a car is a dark mirror: seats are barely a guess behind it
      if (/^glass_(side|smoke)/.test(p.src.name)) { l.opacity = 0.66; l.specular = 2; x.color.setRGB(0.01, 0.014, 0.014); } }))); return m;
  }
  private part({ geo, src }: Piece, s: Spot) { const m = new Mesh(geo, this.look({ geo, src }, s.paint)); m.name = `parked_${src.name}`; m.matrixAutoUpdate = false; m.receiveShadow = true; m.castShadow = !(m.material as Material).transparent; return m; }
  private park(m: Mesh, s: Spot) { m.matrix.copy(s.m); m.matrixWorldNeedsUpdate = true; if ((m.material as Material).name === "paint") m.userData.tint = s.tint; m.userData.soft = s.soft; return m; }
  /** Close ones get their detail back. Shadows, puddles and paint always see the simple one. */
  update(x: number, z: number) {
    this.x = x; this.z = z; this.weigh(); for (const i of this.late) if (Math.hypot(this.spots[i].x - x, this.spots[i].z - z) > this.kind.close + 2) this.late.delete(i);
    const d = this.spots.map((s, i) => [Math.hypot(s.x - x, s.z - z), i] as const).sort((a, b) => a[0] - b[0]), near = d.filter(([v, i]) => v < this.kind.close && !this.late.has(i)).slice(0, this.fine.length).map(([, i]) => i), key = `${near}|${d.filter(([v]) => v > this.kind.far).length}`;
    if (key === this.was) return; this.was = key; for (const [v, i] of d) for (const m of this.rough[i]) if (v < this.kind.far && !near.includes(i)) m.layers.enable(0); else m.layers.disable(0);
    const idle = this.fine.filter((f) => !near.includes(f.at)); for (const f of idle) { f.at = -1; f.parts.forEach((m) => (m.visible = false)); }
    for (const i of near) if (!this.fine.some((f) => f.at === i)) { const f = idle.pop()!, s = this.spots[i]; f.at = i; f.parts.forEach((m, k) => { m.material = this.look(f.pieces[k], s.paint); this.park(m, s); m.visible = true; }); }
  }
}

export interface Kerbside { root: Group; kinds: Set<string>; /** What hides the ground from the sky. */ under: Foot[]; update(x: number, z: number): void }
export async function kerbside(place: Place, assets: Assets, o: { /** Phones only see the simple version. */ light?: boolean } = {}): Promise<Kerbside | null> {
  const plan = place.plan, ground = place.ground, l = place.level, light: SoftLight | null = l ? { info: l.info.probes, data: l.probes.map.image.data as Uint32Array } : null, fleets: Fleet[] = []; let gone = false; place.leave.push(() => { gone = true; fleets.forEach((f) => f.dispose()); }); const root = new Group(), under: Foot[] = [], done = new Set<string>(), signs: Plate[] = []; root.name = "kerbside";
  // two shapes of small car where there are many of them, one where there are few: fewer things to download
  const small = plan.props.filter((p) => p.type.startsWith("car_panda")).length, kindOf = (t: string, seed: number) => { const k = t.startsWith("car_") ? t.split("_")[1] : t.split("_")[0]; return k === "panda" && !t.endsWith("sale") && small > 3 && rnd(seed * 3.3) < 0.45 ? "city" : k; }, groups = new Map<string, typeof plan.props>();
  for (const p of plan.props) { const k = kindOf(p.type, p.seed); if (KINDS[k]) groups.set(k, [...(groups.get(k) ?? []), p]); }
  await Promise.all([...groups].map(async ([k, props]) => {
    const kind = KINDS[k], rough = await assets.model(`vehicles/${kind.files[1]}.glb`); if (!rough) return; const waiting: [Fleet, ((o: Object3D) => void) | undefined][] = []; done.add(k); for (const p of props) done.add(p.type);
    const spots: Spot[] = [], sale: Spot[] = [], q = new Quaternion(), ahead = new Vector3(0, 0, 1), turn = new Quaternion(), pos = new Vector3(), one = new Vector3(1, 1, 1);
    const put = (x: number, z: number, yaw: number, roll: number, paint: Paint, list = spots) => {
      // each wheel on its own bit of road
      const [w, l, axle] = kind.size, s = Math.sin(yaw), c = Math.cos(yaw), h = (a: number, b: number) => ground.height(x + c * a + s * b, z - s * a + c * b), hf = (h(-w * 0.8, axle / 2) + h(w * 0.8, axle / 2)) / 2, hr = (h(-w * 0.8, -axle / 2) + h(w * 0.8, -axle / 2)) / 2, hl = (h(w * 0.8, axle / 2) + h(w * 0.8, -axle / 2)) / 2, hd = (h(-w * 0.8, axle / 2) + h(-w * 0.8, -axle / 2)) / 2, tilt = k === "scooters" ? 0 : Math.atan2(hl - hd, w * 1.6), pitch = -Math.atan2(hf - hr, axle), y = (hf + hr) / 2;
      q.setFromEuler(new Euler(pitch, yaw, tilt, "YXZ")); pos.set(x, y - 0.012, z); /* tyres give under the weight */ under.push({ m: new Matrix4().compose(pos, q, one), w: w * (k === "scooters" ? 0.75 : 1), l }); if (roll) q.multiply(turn.setFromAxisAngle(ahead, roll));
      list.push({ m: new Matrix4().compose(pos, q, one), paint, tint: new Color(paint[0], paint[1], paint[2]), soft: light ? softAt(light, x, y, z) : undefined, x, z });
    };
    for (const p of props) {
      const r = (i: number) => rnd(p.seed * 7.31 + i * 3.17), tone = p.type.split("_").pop()!, list = kind.paints[tone] ?? kind.paints.any, s = Math.sin(p.yaw), c = Math.cos(p.yaw);
      if (k === "scooters") for (const i of [-1, 0, 1]) { if (tone === "one" ? i !== 0 : i === 0 && r(9) < 0.4) continue; const a = i * 0.78 + (r(i + 4) - 0.5) * 0.16; put(p.x + s * a, p.z + c * a, p.yaw + 1.28 + (r(i + 7) - 0.5) * 0.24, -RESTING, list[Math.floor(r(i + 12) * list.length)]); }
      else if (tone === "sale") put(p.x, p.z, p.yaw, 0, list[0], sale);
      else put(p.x + c * (r(1) - 0.5) * 0.12, p.z - s * (r(1) - 0.5) * 0.12, p.yaw + (r(2) - 0.5) * 0.045 + (r(3) < 0.3 ? Math.PI : 0), 0, list[Math.floor(r(5) * list.length)]);
    }
    const park = (o: Object3D) => { o.getObjectByName("sign_for_sale")?.removeFromParent(); if (k === "scooters") o.getObjectByName("steer")?.rotateY(0.42); }, add = (list: Spot[], change?: (o: Object3D) => void) => { if (!list.length) return; const lo = flatten(rough, change), f = new Fleet(kind, lo, list); fleets.push(f); waiting.push([f, change]); root.add(f.root); };
    add(spots, park); add(sale); if (sale.length) place.spots.set("sale", sale[0].m); for (const l of [spots, sale]) for (const { m } of l) signs.push({ kind: k, m, text: l === sale ? "sale" : "" });
    if (o.light) pack.later(async () => { if (gone) return; for (const [f] of waiting) { const g = await Promise.all(SLIM.map(([, share]) => slim(f.full, share))); if (gone) g.flat().forEach((x) => x.dispose()); else f.thin(g); } });
    else pack.later(async () => { if (gone) return; const fine = await assets.model(`vehicles/${kind.files[0]}.glb`); if (fine && !gone) for (const [f, change] of waiting) f.detail(flatten(fine, change)); });
  }));
  if (!fleets.length) return null; done.add("car").add("panda");
  // nearest first, so that whoever rides by reads them all before the first one comes back
  let n = 0; root.add(plates(signs.sort((a, b) => place.route.project(a.m.elements[12], a.m.elements[14]).s - place.route.project(b.m.elements[12], b.m.elements[14]).s).map((p) => ({ ...p, text: plateOf(p.kind, /^(van|ape|scooters)$/.test(p.kind) || p.text ? 0 : n++, !!p.text) }))));
  let x0 = 1e9, z0 = 1e9; return { root, kinds: done, under, update(x, z) { if (Math.hypot(x - x0, z - z0) < 1) return; x0 = x; z0 = z; fleets.forEach((f) => f.update(x, z)); } };
}
