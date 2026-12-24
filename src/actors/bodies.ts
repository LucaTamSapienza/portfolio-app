// The scooter's body: the modelled one when it is on disk, a few boxes until then. The physics only knows how to pose it.
import { BoxGeometry, CylinderGeometry, Group, Mesh, MeshStandardNodeMaterial, Object3D, Quaternion, TorusGeometry, Vector3, type MeshPhysicalNodeMaterial } from "three/webgpu";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import * as TSL from "three/tsl";
import { damp } from "../core/math.ts";
import type { ActorLight } from "./lit.ts";
import type { Scooter } from "./scooter.ts";

const { uniform, vec3 } = TSL as any;
const mat = (c: number, r = 0.8) => new MeshStandardNodeMaterial({ color: c, roughness: r });
const put = (p: Object3D, g: any, m: any, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { const o = new Mesh(g, m); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); o.castShadow = o.receiveShadow = true; p.add(o); return o; };

/** The scooter's moving parts, whatever model they come from. */
export interface ScooterBody {
  root: Object3D; pose(b: Scooter, dt: number): void;
  /** Bars straight, as they were modelled: hands learn their place from here. */
  straight?(): void;
  /** Where the headlight is and points (+z). */
  lamp?: Object3D;
}

export function greyScooter(color: number): ScooterBody {
  const root = new Group(), body = mat(color, 0.4), dark = mat(0x1c1c1e), grey = mat(0x8a8a8a, 0.5), steer = new Group(), front = new Group(), rear = new Group();
  put(root, new BoxGeometry(0.3, 0.32, 0.9), body, 0, 0.6, -0.45); put(root, new BoxGeometry(0.27, 0.1, 0.72), dark, 0, 0.79, -0.33); put(root, new BoxGeometry(0.3, 0.07, 0.44), dark, 0, 0.27, 0.12); put(root, new BoxGeometry(0.4, 0.62, 0.08), body, 0, 0.62, 0.4, -0.3);
  put(root, new BoxGeometry(0.2, 0.09, 0.05), mat(0x992018, 0.4), 0, 0.68, -0.92);
  steer.position.set(0, 0.9, 0.32); root.add(steer); put(steer, new BoxGeometry(0.24, 0.2, 0.2), body, 0, 0.1, -0.02); put(steer, new CylinderGeometry(0.018, 0.018, 0.66, 8), dark, 0, 0.16, -0.12, 0, 0, Math.PI / 2); put(steer, new CylinderGeometry(0.03, 0.03, 0.7, 8), grey, 0, -0.28, 0.17, -0.45);
  for (const s of [-1, 1]) put(steer, new BoxGeometry(0.1, 0.06, 0.02), dark, 0.27 * s, 0.34, -0.06);
  const tyre = (r: number) => new TorusGeometry(r - 0.05, 0.05, 10, 26);
  front.position.set(0, 0.283 - 0.9, 0.667 - 0.32); steer.add(front); put(front, tyre(0.283), dark, 0, 0, 0, 0, Math.PI / 2); put(front, new BoxGeometry(0.03, 0.42, 0.05), grey); put(front, new BoxGeometry(0.03, 0.05, 0.42), grey);
  rear.position.set(0, 0.3, -0.667); root.add(rear); put(rear, tyre(0.3), dark, 0, 0, 0, 0, Math.PI / 2); put(rear, new BoxGeometry(0.03, 0.44, 0.05), grey); put(rear, new BoxGeometry(0.03, 0.05, 0.44), grey);
  return { root, pose(b) { steer.rotation.set(0, b.steerAngle, 0); front.rotation.set(b.wheelF, 0, 0); rear.rotation.set(b.wheelR, 0, 0); } };
}

/** How far the side stand swings to touch the ground. */
const STAND = 0;
const RAKE = Math.cos((26.5 * Math.PI) / 180), SWING = 0.452, Y = new Vector3(0, 1, 0), X = new Vector3(1, 0, 0);
export function realScooter(gltf: GLTF, light: ActorLight): ScooterBody {
  const root = gltf.scene.clone(true), get = (n: string) => root.getObjectByName(n)!, steer = get("steer"), front = get("wheel_front"), rear = get("wheel_rear"), swing = get("swing"), side = get("stand_side"), q = new Quaternion(), qs = steer.quaternion.clone(), qf = front.quaternion.clone(), pf = front.position.clone(), qw = swing.quaternion.clone(), qk = side?.quaternion.clone();
  // every lamp has its own switch
  const lamp = { tail: uniform(1), brake: uniform(0), head: uniform(1), dash: uniform(1) }, glow = (m: MeshPhysicalNodeMaterial, c: [number, number, number], u: any) => { (m as any).emissiveNode = vec3(...c).mul(u); };
  light.dress(root, (m, n) => {
    if (n === "paint") { m.clearcoat = 1; m.clearcoatRoughness = 0.035; }
    if (n === "light_tail") glow(m, [5.5, 0.12, 0.04], lamp.tail); if (n === "light_brake") glow(m, [26, 0.7, 0.25], lamp.brake); if (n === "light_plate") glow(m, [2.4, 2.1, 1.6], lamp.tail);
    if (n === "light_head") glow(m, [30, 28, 22], lamp.head); if (n === "light_position") glow(m, [5, 5, 5], lamp.head); if (n === "emissive_dash") glow(m, [0.35, 0.5, 0.42], lamp.dash);
    if (/^glass/.test(n)) m.depthWrite = false;
  });
  let brake = 0;
  return {
    root, lamp: root.getObjectByName("socket_headlight"),
    straight() { steer.quaternion.copy(qs); front.position.copy(pf); root.updateMatrixWorld(true); },
    pose(b, dt) {
      steer.quaternion.copy(qs).multiply(q.setFromAxisAngle(Y, b.steerAngle)); front.position.copy(pf); front.position.y += b.fork / RAKE; front.quaternion.copy(qf).multiply(q.setFromAxisAngle(X, b.wheelF));
      swing.quaternion.copy(qw).multiply(q.setFromAxisAngle(X, b.shock / SWING)); rear.rotation.x = b.wheelR; if (side) side.quaternion.copy(qk).multiply(q.setFromAxisAngle(X, STAND * b.stand));
      const on = b.engineOn ? 1 : 0; brake = damp(brake, b.braking > 0.05 && on ? 1 : 0, 26, dt); lamp.brake.value = brake; for (const l of [lamp.tail, lamp.head, lamp.dash]) l.value = damp(l.value, on, 12, dt);
    },
  };
}
