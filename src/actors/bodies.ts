// The scooter's body. The physics only knows how to pose it.
import { BufferAttribute, BufferGeometry, Group, Mesh, Object3D, Quaternion, Raycaster, Vector3 } from "three/webgpu";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { clamp, damp } from "../core/math.ts";
import { arrange, outfit, solid } from "../core/matter.ts";
import { plateOn } from "../world/plates.ts";
import type { Scooter } from "./scooter.ts";

/** The scooter's moving parts, whatever model they come from. */
export interface ScooterBody {
  root: Object3D; pose(b: Scooter, dt: number): void;
  /** Bars straight, as they were modelled: hands learn their place from here. */
  straight?(): void;
  /** Where the headlight is and points (+z). */
  lamp?: Object3D;
}
export const noBody = (): ScooterBody => ({ root: new Group(), pose() {} });

/** How far the side stand swings to touch the ground, and how far the scooter leans on it. */
const STAND = -1.99; export const RESTING = 0.122;
const RAKE = Math.cos((26.5 * Math.PI) / 180), SWING = 0.452, Y = new Vector3(0, 1, 0), X = new Vector3(1, 0, 0);
/** `stand` goes from 0 to 1 in a third of a second: the leg swings first, the weight follows and settles. */
export const legOut = (k: number) => clamp(k / 0.42, 0, 1);
export function leaning(k: number) { const t = clamp((k - 0.42) / 0.58, 0, 1); return t < 1 ? 1 - Math.exp(-5.2 * t) * Math.cos(t * 8.5) : 1; }

/** The row of small lights in a tail lamp: how many, half its width, its height in the middle, how much it drops to the sides. */
type Row = readonly [number, number, number, number];
export const ROWS = { symphony: [9, 0.066, 0.803, 0.1], tweet: [7, 0.05, 0.806, 0] } as const;
/** The same row laid on the flat lens of the far model: without it the lamp is a red square, and on a phone it is the middle of the picture. */
function row(root: Object3D, [n, half, y, drop]: Row, glow: Vector3) {
  const ray = new Raycaster(), P: number[] = [], I: number[] = []; root.updateMatrixWorld(true);
  for (let i = 0; i < n; i++) {
    const x = half * ((2 * i) / (n - 1) - 1), h = y - drop * Math.abs(x); ray.set(new Vector3(x, h, -1.6), new Vector3(0, 0, 1)); const z = (ray.intersectObject(root, true)[0]?.point.z ?? -0.88) - 0.0015, o = P.length / 3; P.push(x, h, z);
    for (let k = 0; k < 6; k++) { P.push(x + Math.cos((k * Math.PI) / 3) * 0.0042, h + Math.sin((k * Math.PI) / 3) * 0.0042, z); I.push(o, o + 1 + ((k + 1) % 6), o + 1 + k); }
  }
  const g = new BufferGeometry().setAttribute("position", new BufferAttribute(new Float32Array(P), 3)).setAttribute("normal", new BufferAttribute(new Float32Array(P.map((_, i) => (i % 3 === 2 ? -1 : 0))), 3)); g.setIndex(I);
  const m = new Mesh(arrange(g), solid({ glow, lit: 0, specular: 0 }, "light_row")); m.name = "light_row"; root.add(m);
}

/** `plain`: the far model, whose tail lamp is one flat lens. It wears its row of lights outside. */
export function realScooter(gltf: GLTF, plain: Row | null = null, plate = "LU|LÙ"): ScooterBody {
  const root = gltf.scene.clone(true), get = (n: string) => root.getObjectByName(n)!, steer = get("steer"), front = get("wheel_front"), rear = get("wheel_rear"), swing = get("swing"), side = get("stand_side"), q = new Quaternion(), qs = steer.quaternion.clone(), qf = front.quaternion.clone(), pf = front.position.clone(), qw = swing.quaternion.clone(), qk = side?.quaternion.clone();
  // every lamp has its own switch
  const LAMPS: Record<string, [number[], "tail" | "brake" | "head" | "dash"]> = { light_tail: [plain ? [0.045, 0.0006, 0.0003] : [5.5, 0.12, 0.04], "tail"], light_brake: [[26, 0.7, 0.25], "brake"], light_plate: [[2.4, 2.1, 1.6], "tail"], light_head: [[30, 28, 22], "head"], light_high: [[1.6, 1.5, 1.2], "head"], light_position: [[5, 5, 5], "head"], emissive_dash: [[0.35, 0.5, 0.42], "dash"] };
  const level = { tail: 1, brake: 0, head: 1, dash: 1 }, wired: [Vector3, Vector3, keyof typeof level][] = [];
  outfit(root, (l, n) => { if (n === "paint") { l.coat = 1; l.coatRough = 0.035; } const w = LAMPS[n]; if (w) { l.glow = new Vector3(); wired.push([l.glow, new Vector3(...w[0]), w[1]]); } });
  const lens = plain && wired.find(([, , k]) => k === "tail"), stop = new Vector3(1.3, 0.016, 0.006); if (plain) { const g = new Vector3(); row(root, plain, g); wired.push([g, new Vector3(5.5, 0.12, 0.04), "tail"]); }
  const holder = root.getObjectByName("socket_plate"); if (holder) plateOn(root, holder, "scooters", plate);
  return {
    root, lamp: root.getObjectByName("socket_headlight"),
    straight() { steer.quaternion.copy(qs); front.position.copy(pf); root.updateMatrixWorld(true); },
    pose(b, dt) {
      steer.quaternion.copy(qs).multiply(q.setFromAxisAngle(Y, b.steerAngle)); front.position.copy(pf); front.position.y += b.fork / RAKE; front.quaternion.copy(qf).multiply(q.setFromAxisAngle(X, b.wheelF));
      swing.quaternion.copy(qw).multiply(q.setFromAxisAngle(X, b.shock / SWING)); rear.rotation.x = b.wheelR; if (side) side.quaternion.copy(qk).multiply(q.setFromAxisAngle(X, STAND * legOut(b.stand)));
      const on = b.engineOn ? 1 : 0; level.brake = damp(level.brake, b.braking > 0.05 && on ? 1 : 0, 26, dt); for (const k of ["tail", "head", "dash"] as const) level[k] = damp(level[k], on, 12, dt); for (const [g, c, k] of wired) g.copy(c).multiplyScalar(level[k]); if (lens) lens[0].addScaledVector(stop, level.brake);
    },
  };
}
