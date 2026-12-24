// Everything that sleeps along the kerb: cars, vans, three-wheelers, scooters on their stands. One model for each kind,
// painted many times, close ones in full detail. They reflect the street because they borrow the cube of whoever rides by.
import { BufferGeometry, Color, Euler, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, Mesh, MeshBasicNodeMaterial, PlaneGeometry, Quaternion, Vector3, type Material, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import type { ActorLight } from "../actors/lit.ts";
import type { Assets } from "../core/assets.ts";
import type { Place } from "./place.ts";
import { STATIC } from "./sun.ts";

const { attribute, length, max, smoothstep, uv, varying, vec3 } = TSL as any;
type N = any;
interface Kind { files: [string, string]; /** Half width, half length, distance between the axles. */ size: [number, number, number]; close: number; far: number }
const KINDS: Record<string, Kind> = {
  panda: { files: ["car_city", "car_city_lod1"], size: [0.8, 1.82, 2.3], close: 11, far: 260 }, hatch: { files: ["car_hatch", "car_hatch_lod1"], size: [0.86, 2.0, 2.5], close: 11, far: 260 }, van: { files: ["van", "van_lod1"], size: [1.0, 2.6, 3.1], close: 11, far: 300 },
  ape: { files: ["ape", "ape_lod1"], size: [0.64, 1.4, 1.8], close: 10, far: 200 }, scooters: { files: ["scooter_lod1", "scooter_lod2"], size: [0.3, 0.95, 1.33], close: 9, far: 150 },
};
/** Colours people really buy, in linear light. */
const PAINT: Record<string, [number, number, number][]> = {
  white: [[0.62, 0.62, 0.6], [0.55, 0.55, 0.52]], grey: [[0.17, 0.175, 0.18], [0.32, 0.325, 0.33], [0.05, 0.052, 0.056]], blue: [[0.02, 0.05, 0.14], [0.05, 0.11, 0.2]], red: [[0.27, 0.012, 0.012], [0.17, 0.008, 0.012]], green: [[0.02, 0.07, 0.045]],
  any: [[0.02, 0.02, 0.022], [0.5, 0.5, 0.5], [0.12, 0.125, 0.13], [0.2, 0.012, 0.014], [0.02, 0.04, 0.1], [0.36, 0.34, 0.3]],
};
const rnd = (n: number) => { const v = Math.sin(n * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v); };

interface Piece { geo: BufferGeometry; mat: Material; paint: boolean }
/** One mesh per material, wheels and doors where the model has them. */
function flatten(gltf: GLTF, turn?: (o: Object3D) => void): Piece[] {
  const root = gltf.scene.clone(true), by = new Map<Material, BufferGeometry[]>(); turn?.(root); root.updateMatrixWorld(true);
  root.traverse((o) => { const m = o as Mesh; if (!m.isMesh || !m.visible) return; const g = m.geometry.clone().applyMatrix4(m.matrixWorld), l = by.get(m.material as Material) ?? []; l.push(g); by.set(m.material as Material, l); });
  return [...by].map(([mat, list]) => {
    const names = Object.keys(list[0].attributes).filter((n) => list.every((g) => g.attributes[n])); for (const g of list) for (const n of Object.keys(g.attributes)) if (!names.includes(n)) g.deleteAttribute(n);
    return { geo: list.length > 1 ? mergeGeometries(list)! : list[0], mat, paint: mat.name === "paint" };
  });
}

interface Spot { m: Matrix4; colour: Color; x: number; z: number; y: number }
/** One kind of vehicle: a cheap copy that only shadows and mirrors see, one for far away, one for close by. */
class Fleet {
  readonly root = new Group(); private near: InstancedMesh[]; private away: InstancedMesh[]; private was = "";
  constructor(readonly kind: Kind, fine: Piece[], rough: Piece[], readonly spots: Spot[], light: (y: N) => N, adopt: (m: Material, e: N, mirror: boolean) => Material) {
    const n = spots.length, shade = this.batch(rough, n, light, adopt, false), all = spots.map((_, i) => i); this.away = this.batch(rough, n, light, adopt, true); this.near = this.batch(fine, Math.min(n, 3), light, adopt, true);
    for (const m of shade) { m.layers.set(STATIC); m.castShadow = !(m.material as Material).transparent; } this.fill(shade, all); for (const m of shade) m.computeBoundingSphere();
    this.root.add(...shade, ...this.away, ...this.near); this.update(1e6, 1e6);
  }
  private batch(p: Piece[], cap: number, light: (y: N) => N, adopt: (m: Material, e: N, mirror: boolean) => Material, mirror: boolean) {
    const base = new InstancedBufferAttribute(new Float32Array(cap), 1), e = light(varying(attribute("base", "float")));
    return p.map(({ geo, mat, paint }) => { const g = new BufferGeometry(); for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]); g.setIndex(geo.index); g.setAttribute("base", base); const m = new InstancedMesh(g, adopt(mat, e, mirror), cap); m.userData.unseen = mirror; m.name = `kerbside_${mat.name}`; m.receiveShadow = true; m.userData.paint = paint; if (paint) for (let i = 0; i < cap; i++) m.setColorAt(i, new Color(1, 1, 1)); return m; });
  }
  private fill(meshes: InstancedMesh[], ids: number[]) {
    for (const m of meshes) { m.count = ids.length; m.visible = ids.length > 0; const base = m.geometry.attributes.base as InstancedBufferAttribute; ids.forEach((i, k) => { const s = this.spots[i]; m.setMatrixAt(k, s.m); base.setX(k, s.y); if (m.instanceColor) m.setColorAt(k, s.colour); }); base.needsUpdate = m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; if (ids.length) m.computeBoundingSphere(); }
  }
  /** Close ones get their detail back. */
  update(x: number, z: number) {
    const d = this.spots.map((s, i) => [Math.hypot(s.x - x, s.z - z), i] as const).sort((a, b) => a[0] - b[0]), near = d.filter(([v]) => v < this.kind.close).slice(0, this.near[0].instanceMatrix.count).map(([, i]) => i), away = d.filter(([v, i]) => v < this.kind.far && !near.includes(i)).map(([, i]) => i), key = `${near}|${away}`;
    if (key === this.was) return; this.was = key; this.fill(this.near, near); this.fill(this.away, away);
  }
}

/** Under a car the ground sees no sky at all: a soft stain that says it weighs a ton. */
function stains(list: { m: Matrix4; w: number; l: number }[]) {
  const m = new MeshBasicNodeMaterial(), p = uv().sub(0.5).mul(2) as N, size = varying(attribute("size", "vec2")) as N, d = p.abs().mul(size.add(0.5)).sub(size.mul(0.93)), out = length(max(d, 0)).add(max(d.x, d.y).min(0)); m.name = "stain";
  m.colorNode = vec3(0); m.opacityNode = smoothstep(0.52, -0.42, out).pow(1.6).mul(0.86); m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -3; m.polygonOffsetUnits = -6; m.fog = false;
  const g = new PlaneGeometry(1, 1).rotateX(-Math.PI / 2), s = new InstancedBufferAttribute(new Float32Array(list.flatMap((q) => [q.w, q.l])), 2); g.setAttribute("size", s); const o = new InstancedMesh(g, m, list.length), k = new Matrix4(); o.name = "stains"; o.renderOrder = 1; o.userData.unseen = true;
  list.forEach((q, i) => o.setMatrixAt(i, k.copy(q.m).multiply(new Matrix4().makeScale((q.w + 0.5) * 2, 1, (q.l + 0.5) * 2)).multiply(new Matrix4().makeTranslation(0, 0.012, 0)))); o.computeBoundingSphere(); return o;
}

export interface Kerbside { root: Group; kinds: Set<string>; update(x: number, z: number): void }
export async function kerbside(place: Place, assets: Assets, light: ActorLight): Promise<Kerbside | null> {
  const plan = place.plan, ground = place.ground, fleets: Fleet[] = [], root = new Group(), under: { m: Matrix4; w: number; l: number }[] = [], done = new Set<string>(); root.name = "kerbside";
  const kindOf = (t: string) => (t.startsWith("car_") ? t.split("_")[1] : t.split("_")[0]), groups = new Map<string, typeof plan.props>();
  for (const p of plan.props) { const k = kindOf(p.type); if (k === "panda" && p.type.endsWith("sale")) continue; if (KINDS[k]) groups.set(k, [...(groups.get(k) ?? []), p]); }
  await Promise.all([...groups].map(async ([k, props]) => {
    const kind = KINDS[k], [fine, rough] = await Promise.all(kind.files.map((f) => assets.model(`vehicles/${f}.glb`))); if (!rough) return; done.add(k);
    const spots: Spot[] = [], q = new Quaternion(), ahead = new Vector3(0, 0, 1), turn = new Quaternion(), pos = new Vector3(), one = new Vector3(1, 1, 1);
    const put = (x: number, z: number, yaw: number, roll: number, colour: [number, number, number]) => {
      // each wheel on its own bit of road
      const [w, l, axle] = kind.size, s = Math.sin(yaw), c = Math.cos(yaw), h = (a: number, b: number) => ground.height(x + c * a + s * b, z - s * a + c * b), hf = (h(-w * 0.8, axle / 2) + h(w * 0.8, axle / 2)) / 2, hr = (h(-w * 0.8, -axle / 2) + h(w * 0.8, -axle / 2)) / 2, hl = (h(w * 0.8, axle / 2) + h(w * 0.8, -axle / 2)) / 2, hd = (h(-w * 0.8, axle / 2) + h(-w * 0.8, -axle / 2)) / 2, tilt = k === "scooters" ? 0 : Math.atan2(hl - hd, w * 1.6), pitch = -Math.atan2(hf - hr, axle), y = (hf + hr) / 2;
      q.setFromEuler(new Euler(pitch, yaw, tilt, "YXZ")); pos.set(x, y, z); under.push({ m: new Matrix4().compose(pos, q, one), w: w * (k === "scooters" ? 0.75 : 1), l }); if (roll) q.multiply(turn.setFromAxisAngle(ahead, roll));
      spots.push({ m: new Matrix4().compose(pos, q, one), colour: new Color(...colour), x, z, y });
    };
    for (const p of props) {
      const r = (i: number) => rnd(p.seed * 7.31 + i * 3.17), tone = p.type.split("_").pop()!, list = PAINT[tone] ?? PAINT.any, s = Math.sin(p.yaw), c = Math.cos(p.yaw);
      if (k === "scooters") for (const i of [-1, 0, 1]) { if (i === 0 && r(9) < 0.4) continue; const a = i * 0.78 + (r(i + 4) - 0.5) * 0.16; put(p.x + s * a, p.z + c * a, p.yaw + 1.28 + (r(i + 7) - 0.5) * 0.24, -0.16, PAINT.any[Math.floor(r(i + 12) * PAINT.any.length)]); }
      else put(p.x + c * (r(1) - 0.5) * 0.12, p.z - s * (r(1) - 0.5) * 0.12, p.yaw + (r(2) - 0.5) * 0.045 + (r(3) < 0.3 ? Math.PI : 0), 0, list[Math.floor(r(5) * list.length)]);
    }
    const probes = place.level?.probes, e = (base: N) => (probes ? probes.node(undefined, undefined, base) : light.ambient), park = k === "scooters" ? (o: Object3D) => { const st = o.getObjectByName("steer"); if (st) st.rotateY(0.42); } : undefined, made = [new Map<Material, Material>(), new Map<Material, Material>()];
    // what the cube sees cannot look into the cube
    const adopt = (m: Material, ambient: N, mirror: boolean) => {
      const key = made[mirror ? 0 : 1]; let o = key.get(m); if (o) return o; const src = light.adopt(m) as any; o = src.clone() as Material; key.set(m, o);
      Object.assign(o, { name: m.name, lightsNode: src.lightsNode, lightMapNode: ambient, setupEnvironment: mirror ? src.setupEnvironment : () => null });
      if (m.name === "paint") { (o as any).color?.setRGB(1, 1, 1); (o as any).clearcoat = 1; (o as any).clearcoatRoughness = 0.05; } if (/^glass/.test(m.name)) o.depthWrite = false; return o;
    };
    const lo = flatten(rough, park), hi = fine ? flatten(fine, park) : lo, fleet = new Fleet(kind, hi, lo, spots, e, adopt); fleets.push(fleet); root.add(fleet.root);
  }));
  if (!fleets.length) return null; root.add(stains(under)); if (done.has("panda") || done.has("hatch")) done.add("car");
  let x0 = 1e9, z0 = 1e9; return { root, kinds: done, update(x, z) { if (Math.hypot(x - x0, z - z0) < 1) return; x0 = x; z0 = z; fleets.forEach((f) => f.update(x, z)); } };
}
