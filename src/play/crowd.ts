// The evening traffic behind the Colosseum: headlights on the road beyond the trees, white towards you and red away, and the
// cars that carry them. The people at its foot are in folk.ts.
import { BoxGeometry, BufferAttribute, BufferGeometry, Color, Matrix4, Mesh, Vector3, type Group, type Material, type Object3D } from "three/webgpu";
import { Folk, Person, type Look } from "../actors/folk.ts";
import { softAt } from "../actors/lit.ts";
import type { Game } from "../game.ts";
import { arrange, clear, outfit, solid } from "../core/matter.ts";
import { flares } from "../fx/flares.ts";
import { under } from "../fx/patches.ts";
import type { Place } from "../world/place.ts";
import { undercoat, worn } from "../world/kerbside.ts";
import { stains } from "../world/stains.ts";

/** Dark where something touches the ground: x, y, z, half width, half depth. One mesh for all of them. */
export function shades(at: number[][]) {
  const g = new BufferGeometry(), p: number[] = [], uv: number[] = [], idx: number[] = [];
  at.forEach(([x, y, z, w, d], i) => { for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { p.push(x + a * w, y, z + b * d); uv.push((a + 1) / 2, (b + 1) / 2); } idx.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 1, i * 4 + 2, i * 4 + 3); });
  g.setAttribute("position", new BufferAttribute(new Float32Array(p), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(p.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2)); g.setIndex(idx); g.computeBoundingSphere();
  const m = new Mesh(arrange(g), clear({ map: under(), rough: 1, specular: 0 }, "shade")); m.name = "shades"; m.castShadow = false; m.renderOrder = 1; m.userData.unseen = true; return m;
}
/** The road round the back, where the evening traffic goes. The first few are whole cars with somebody inside, one of them for hire; further on two lamps are enough. */
const ROAD = [[118, -150], [142, -95], [156, -40], [160, 10], [152, 52]].map(([x, z]) => new Vector3(x, 0, z)), CARS = 9;
interface Body { root: Group; wheels: Object3D[]; driver: Person | null; lit: number; skins: Mesh[] }
const BODIES: { file: string; paint: [number, number, number]; metal: number; who: Look; hire?: boolean; seat: [number, number, number] }[] = [
  { file: "car_hatch", paint: [0.62, 0.62, 0.6], metal: 0, hire: true, seat: [0.33, 0.005, 0.115], who: { cast: "jacket", tall: 0.92, wear: { hair: [0.2, 0.19, 0.18], top: [0.05, 0.05, 0.06] } } },
  { file: "car_city", paint: [0.05, 0.07, 0.11], metal: 1, seat: [0.33, 0.02, -0.02], who: { cast: "woman", tall: 0.97, wear: { top: [0.2, 0.05, 0.05] } } },
  { file: "van", paint: [0.45, 0.45, 0.43], metal: 0, seat: [0.33, 0.26, 0.36], who: { cast: "man", tall: 0.96, wear: { top: [0.07, 0.09, 0.05] } } },
  { file: "car_city", paint: [0.16, 0.02, 0.025], metal: 1, seat: [0.33, 0.02, -0.02], who: { cast: "youth", tall: 0.98, wear: { top: [0.1, 0.1, 0.1] } } },
];
const bodies = new WeakMap<Place, (Body | null)[]>();
/** The cars themselves arrive after the ride has begun: until then, and on a phone, there are only their lamps. */
export async function gather(g: Game, place: Place) {
  await g.rider.later; const list = bodies.get(place); if (!list) return; const crew = await Folk.come(), small = g.stage.tier.lod === 1;
  for (const [i, b] of (small ? BODIES.slice(0, 2) : BODIES).entries()) {
    const m = await g.assets.model(`vehicles/${b.file}_lod1.glb`); if (!m || bodies.get(place) !== list) return; const root = m.scene.clone(true), out: Body = { root, wheels: [], driver: null, lit: 9, skins: [] }, tint = new Color(...b.paint);
    outfit(root, (l, n, m) => { if (n === "paint") undercoat(l, m, b.metal); }, new Map<Material, any>()); root.traverse((o) => { const q = o as Mesh; if (/^wheel/.test(o.name)) out.wheels.push(o); if (!q.isMesh) return; out.skins.push(q); q.castShadow = false; q.receiveShadow = true; if ((q.material as Material).name === "paint") { q.userData.tint = tint; q.userData.wear = worn(b.seat[2] * 7 + b.paint[0], 2.4, 0.8); } });
    if (b.hire) { const s = new Mesh(arrange(new BoxGeometry(0.42, 0.11, 0.13)), solid({ color: 0xffffff, lit: 0.2, glow: new Vector3(1.5, 1.25, 0.8) }, "taxi")); s.name = "taxi_sign"; s.position.set(0, 1.45, 0.05); root.add(s); }
    root.add(stains([{ m: new Matrix4().makeTranslation(0, 0.004, 0), w: 0.82, l: 1.85 }])); if (crew) { out.driver = new Person(crew, b.who, "drive", i * 0.3); out.driver.mesh.position.set(...b.seat); root.add(out.driver.mesh); }
    await g.stage.compile(root); root.visible = false; root.name = "passing"; place.root.add(root); list[i] = out;
  }
}
/** Lamps, and whatever carries them. */
export function traffic(place: Place) {
  const len = ROAD.slice(1).map((p, i) => p.distanceTo(ROAD[i])), all = len.reduce((a, b) => a + b, 0), spot = () => Array.from({ length: CARS * 2 }, () => new Vector3(0, -999, 0)), cars: (Body | null)[] = Array(CARS).fill(null); bodies.set(place, cars);
  const white = spot(), red = spot(), a = new Vector3(), side = new Vector3(), dir = new Vector3(), l = place.level, soft = l ? { info: l.info.probes, data: l.probes.map.image.data as Uint32Array } : null; let t = 40;
  const meshes = [flares(white, new Color(1, 0.86, 0.66), 1.6, 0.0036), flares(red, new Color(1, 0.05, 0.015), 0.8, 0.0032)]; meshes.forEach((m) => place.root.add(m));
  return (dt: number, eye: Vector3) => {
    t += dt;
    for (let i = 0; i < CARS; i++) {
      // each at its own pace, half of them on the other side of the road
      const back = i % 2 === 1, v = 9.5 + ((i * 0.618) % 1) * 3; let s = (t * v + (i * all) / CARS + ((i * i * 13) % 17)) % all; if (back) s = all - s; const near = Math.min(s, all - s); let k = 0; while (k < len.length - 1 && s > len[k]) s -= len[k++];
      dir.subVectors(ROAD[k + 1], ROAD[k]).normalize(); a.copy(ROAD[k]).addScaledVector(dir, s); side.set(dir.z, 0, -dir.x); a.addScaledVector(side, back ? 2 : -2); if (back) dir.negate();
      const front = dir.x * (eye.x - a.x) + dir.z * (eye.z - a.z) > 0, ground = place.ground.height(a.x, a.z), y = ground + 0.7, long = front ? 1.8 : -1.8;
      for (let q = 0; q < 2; q++) { const on = front ? white : red, off = front ? red : white, w = q ? 0.6 : -0.6; on[i * 2 + q].set(a.x + side.x * w + dir.x * long, y, a.z + side.z * w + dir.z * long); off[i * 2 + q].y = -999; }
      const b = cars[i]; if (!b) continue; const d = Math.hypot(eye.x - a.x, eye.z - a.z); b.root.visible = d < 150 && near > 3; if (!b.root.visible) continue; b.root.position.set(a.x, ground, a.z); b.root.rotation.y = Math.atan2(dir.x, dir.z); for (const w of b.wheels) w.rotation.x += (v * dt) / 0.29; b.driver?.step(dt); if (b.driver) b.driver.mesh.visible = d < 70;
      if ((b.lit += dt) > 0.4 && soft) { b.lit = 0; const c = softAt(soft, a.x, ground, a.z); /* street lamps that nobody modelled: enough to tell a car from a hole */ for (const m of c.at) m.elements.forEach((v, k) => (m.elements[k] = Math.max(v, [0.1, 0.066, 0.036][k % 3]))); for (const m of b.skins) m.userData.soft = c; if (b.driver) b.driver.soft = c; }
    }
  };
}
