// Luca, Lulù and the scooter as one thing to look at, ridden or on foot.
// The bodies are simple shapes until the real ones exist; everything that moves them lives here and stays.
import { BoxGeometry, CapsuleGeometry, CylinderGeometry, Group, Mesh, MeshStandardNodeMaterial, Object3D, SphereGeometry, TorusGeometry, Vector3 } from "three/webgpu";
import { approach, clamp, damp, dampAngle, lerp, noise1, smooth, wrap } from "../core/math.ts";
import type { World } from "../world/journey.ts";
import { asMoving } from "../world/sun.ts";
import type { Subject } from "./camera.ts";
import { SYMPHONY, Scooter } from "./scooter.ts";

const mat = (c: number, r = 0.8) => new MeshStandardNodeMaterial({ color: c, roughness: r });
const add = (p: Object3D, g: any, m: any, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { const o = new Mesh(g, m); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); o.castShadow = o.receiveShadow = true; p.add(o); return o; };

/** The scooter's moving parts, whatever model they come from. */
export interface ScooterBody { root: Object3D; steer: Object3D; front: Object3D; rear: Object3D; fork?: Object3D; light?: any }
function greyScooter(color: number): ScooterBody {
  const root = new Group(), body = mat(color, 0.4), dark = mat(0x1c1c1e), grey = mat(0x8a8a8a, 0.5), steer = new Group(), front = new Group(), rear = new Group();
  add(root, new BoxGeometry(0.3, 0.32, 0.9), body, 0, 0.6, -0.45); add(root, new BoxGeometry(0.27, 0.1, 0.72), dark, 0, 0.79, -0.33); add(root, new BoxGeometry(0.3, 0.07, 0.44), dark, 0, 0.27, 0.12); add(root, new BoxGeometry(0.4, 0.62, 0.08), body, 0, 0.62, 0.4, -0.3);
  add(root, new BoxGeometry(0.2, 0.09, 0.05), mat(0x992018, 0.4), 0, 0.68, -0.92);
  steer.position.set(0, 0.9, 0.32); steer.rotation.x = 0; root.add(steer); add(steer, new BoxGeometry(0.24, 0.2, 0.2), body, 0, 0.1, -0.02); add(steer, new CylinderGeometry(0.018, 0.018, 0.66, 8), dark, 0, 0.16, -0.12, 0, 0, Math.PI / 2); add(steer, new CylinderGeometry(0.03, 0.03, 0.7, 8), grey, 0, -0.28, 0.17, -0.45);
  for (const s of [-1, 1]) add(steer, new BoxGeometry(0.1, 0.06, 0.02), dark, 0.27 * s, 0.34, -0.06);
  const tyre = (r: number) => new TorusGeometry(r - 0.05, 0.05, 10, 26);
  front.position.set(0, 0.283 - 0.9, 0.667 - 0.32); steer.add(front); add(front, tyre(0.283), dark, 0, 0, 0, 0, Math.PI / 2); add(front, new BoxGeometry(0.03, 0.42, 0.05), grey); add(front, new BoxGeometry(0.03, 0.05, 0.42), grey);
  rear.position.set(0, 0.3, -0.667); root.add(rear); add(rear, tyre(0.3), dark, 0, 0, 0, 0, Math.PI / 2); add(rear, new BoxGeometry(0.03, 0.44, 0.05), grey); add(rear, new BoxGeometry(0.03, 0.05, 0.44), grey);
  return { root, steer, front, rear };
}

/** Bodies that can be swapped for the real ones without touching the rest. */
export interface Cast { luca: Object3D; ride: Object3D; walk: Object3D; helmet: Object3D; backpack: Object3D; lulu: Object3D; luluHead: Object3D; pose?: (r: Rider, dt: number) => void }
function greyCast(): Cast {
  const luca = new Group(), ride = new Group(), walk = new Group(), blue = mat(0x27324a), jean = mat(0x9fb0c4), skin = mat(0xc79a7c), white = mat(0xdddddd), dark = mat(0x232326, 0.5), cap = (r: number, l: number) => new CapsuleGeometry(r, l, 4, 10);
  luca.add(ride, walk);
  add(ride, cap(0.155, 0.34), blue, 0, 0.29, 0.07, 0.16);
  for (const s of [-1, 1]) { add(ride, cap(0.075, 0.36), jean, 0.1 * s, 0.03, 0.2, 1.45); add(ride, cap(0.06, 0.34), jean, 0.12 * s, -0.22, 0.38, 0.12); add(ride, new BoxGeometry(0.1, 0.08, 0.27), white, 0.12 * s, -0.45, 0.4); add(ride, cap(0.05, 0.24), blue, 0.225 * s, 0.4, 0.16, -0.75, 0, 0.12 * s); add(ride, cap(0.042, 0.22), blue, 0.27 * s, 0.3, 0.36, -1.35); }
  const helmet = new Group(); helmet.position.set(0, 0.77, 0.15); ride.add(helmet); add(helmet, new SphereGeometry(0.15, 18, 14), dark); add(ride, cap(0.055, 0.06), skin, 0, 0.6, 0.12);
  add(walk, cap(0.16, 0.36), blue, 0, 1.22); add(walk, new SphereGeometry(0.11, 16, 12), skin, 0, 1.68); add(walk, new SphereGeometry(0.118, 16, 12, 0, 6.3, 0, 1.4), mat(0x1d1713), 0, 1.7, -0.01);
  for (const s of [-1, 1]) { const leg = new Group(); leg.name = `leg${s}`; leg.position.set(0.1 * s, 0.95, 0); walk.add(leg); add(leg, cap(0.085, 0.7), jean, 0, -0.44); add(leg, new BoxGeometry(0.1, 0.09, 0.28), white, 0, -0.9, 0.05); const arm = new Group(); arm.name = `arm${s}`; arm.position.set(0.22 * s, 1.42, 0); walk.add(arm); add(arm, cap(0.05, 0.5), blue, 0, -0.3); }
  const backpack = new Group(); add(backpack, new BoxGeometry(0.3, 0.44, 0.17), mat(0x17171a), 0, -0.2, 0); add(backpack, new BoxGeometry(0.24, 0.16, 0.05), mat(0x1f1f22), 0, -0.28, 0.1);
  const lulu = new Group(), fur = mat(0x6e6355), luluHead = new Group(); add(lulu, new SphereGeometry(0.075, 12, 10), fur, 0, 0.01, 0); lulu.add(luluHead); luluHead.position.set(0, 0.1, 0.02); add(luluHead, new SphereGeometry(0.062, 14, 12), fur); for (const s of [-1, 1]) { const e = add(luluHead, new CylinderGeometry(0.001, 0.028, 0.06, 4), fur, 0.036 * s, 0.062, 0); e.rotation.z = -0.25 * s; add(luluHead, new SphereGeometry(0.0125, 8, 6), new MeshStandardNodeMaterial({ color: 0x9fbf6a, emissive: 0x2a3510, roughness: 0.2 }), 0.026 * s, 0.012, 0.054); }
  add(luluHead, new SphereGeometry(0.026, 10, 8), mat(0xb9ab98), 0, -0.02, 0.05);
  return { luca, ride, walk, helmet, backpack, lulu, luluHead };
}

export type Mode = "ride" | "walk" | "still";
export class Rider {
  readonly bike = new Scooter(SYMPHONY); readonly root = new Group(); readonly lean = new Group();
  body: ScooterBody; cast: Cast = greyCast(); mode: Mode = "ride";
  /** On foot. */
  x = 0; y = 0; z = 0; yaw = 0; pace = 0; step = 0; private yawR = 0;
  /** Lulù on the ground, showing the way. */
  cat = { x: 0, y: 0, z: 0, yaw: 0, pace: 0, step: 0, out: false, sit: 1 };
  /** What Lulù looks at, in world space. Null means whoever is playing. */
  gaze: Vector3 | null = null; private head = { yaw: 0, pitch: 0 }; private t = 0; private glance = 0; private v = new Vector3();
  constructor() {
    this.body = greyScooter(0x4a5057); this.root.add(this.lean); this.lean.add(this.body.root); this.seat(); asMoving(this.root);
  }
  /** Everybody in the saddle. */
  seat() { const c = this.cast; c.ride.visible = true; c.walk.visible = false; this.lean.add(c.luca); c.luca.position.set(0, 0.79, -0.25); c.luca.rotation.set(0, 0, 0); c.ride.add(c.backpack); c.backpack.position.set(0, 0.52, -0.15); c.backpack.rotation.set(-0.12, Math.PI, 0); c.backpack.add(c.lulu); c.lulu.position.set(0, 0.03, 0); c.lulu.rotation.set(0, 0, 0); this.cat.out = false; asMoving(this.root); }
  swapScooter(color: number, spec = SYMPHONY) { this.lean.remove(this.body.root); this.body = greyScooter(color); this.lean.add(this.body.root); this.bike.spec = spec; asMoving(this.root); }

  dismount(world: World, side = 1) {
    if (this.mode !== "ride") return; const b = this.bike, s = Math.sin(b.yaw), c = Math.cos(b.yaw); this.mode = "walk"; b.vx = b.vz = b.speed = 0; b.engineOn = false;
    for (const k of [side, -side]) { this.x = b.x + c * 0.75 * k - s * 0.1; this.z = b.z - s * 0.75 * k - c * 0.1; if (!world.walls.hit(this.x, this.z, 0.3)) break; }
    this.yaw = b.yaw; this.pace = 0; const p = this.cast; p.ride.visible = false; p.walk.visible = true; this.root.parent?.add(p.luca); p.walk.add(p.backpack); p.backpack.position.set(0, 1.5, -0.24); p.backpack.rotation.set(0, Math.PI, 0);
    this.cat.out = true; Object.assign(this.cat, { x: this.x + c * 0.5 * side, z: this.z - s * 0.5 * side, yaw: b.yaw, pace: 0 }); this.root.parent?.add(p.lulu); asMoving(p.luca); asMoving(p.lulu);
  }
  mount() { if (this.mode === "ride") return; this.mode = "ride"; this.bike.engineOn = true; this.seat(); }
  get toBike() { return Math.hypot(this.x - this.bike.x, this.z - this.bike.z); }

  /** On foot: `ax`, `az` say where to go in world space, up to length 1. */
  walk(dt: number, ax: number, az: number, run: boolean, world: World) {
    const want = Math.min(1, Math.hypot(ax, az)), top = run ? 3.7 : 1.75; this.pace = damp(this.pace, want * top, want > 0.01 ? 7 : 11, dt); if (this.pace < 0.02) this.pace = 0;
    if (want > 0.05) { const y = Math.atan2(ax, az), d = this.yaw; this.yaw = dampAngle(this.yaw, y, 9, dt); this.yawR = wrap(this.yaw - d) / dt; } else this.yawR = 0;
    this.x += Math.sin(this.yaw) * this.pace * dt; this.z += Math.cos(this.yaw) * this.pace * dt;
    for (let k = 0; k < 3; k++) { const h = world.walls.hit(this.x, this.z, 0.32); if (!h) break; this.x += h.nx * h.depth; this.z += h.nz * h.depth; }
    this.y = damp(this.y || world.ground.height(this.x, this.z), world.ground.height(this.x, this.z), 14, dt); this.step += this.pace * dt;
  }
  /** Lulù trots ahead towards a point, waits, and looks back. */
  lead(dt: number, x: number, z: number, world: World) {
    const c = this.cat, dx = x - this.x, dz = z - this.z, d = Math.hypot(dx, dz) || 1, ahead = Math.min(d, 1.9), tx = this.x + (dx / d) * ahead + (dz / d) * 0.35, tz = this.z + (dz / d) * ahead - (dx / d) * 0.35, ex = tx - c.x, ez = tz - c.z, e = Math.hypot(ex, ez);
    const want = e > 0.35 ? clamp(e * 1.6, 0.7, 4.2) : 0; c.pace = damp(c.pace, want, 6, dt);
    if (want) c.yaw = dampAngle(c.yaw, Math.atan2(ex, ez), 8, dt); else c.yaw = dampAngle(c.yaw, Math.atan2(this.x - c.x, this.z - c.z), 2.5, dt);
    c.x += Math.sin(c.yaw) * c.pace * dt; c.z += Math.cos(c.yaw) * c.pace * dt; const h = world.walls.hit(c.x, c.z, 0.12); if (h) { c.x += h.nx * h.depth; c.z += h.nz * h.depth; }
    c.y = world.ground.height(c.x, c.z); c.step += c.pace * dt; c.sit = approach(c.sit, c.pace < 0.1 ? 1 : 0, dt * 2.2);
  }

  subject(): Subject {
    const b = this.bike; if (this.mode === "ride") return { x: b.x, y: b.y, z: b.z, yaw: b.yaw, speed: b.speed, yawRate: b.yawRate, lean: b.lean, accel: b.accel, rattle: b.rattle, walking: false };
    return { x: this.x, y: this.y, z: this.z, yaw: this.yaw, speed: this.pace, yawRate: this.yawR * 0.2, lean: 0, accel: 0, rattle: 0, walking: true };
  }

  /** Puts every piece where the physics says. */
  pose(dt: number, eye: Vector3) {
    this.t += dt; const b = this.bike, B = this.body, c = this.cast, v = Math.abs(b.speed);
    this.root.position.set(b.x, b.y - 0.02 * Math.abs(b.lean), b.z); this.root.rotation.set(0, b.yaw, 0); this.lean.rotation.order = "YXZ"; this.lean.rotation.set(b.pitch, 0, -b.lean); this.lean.position.y = -(b.fork + b.shock) * 0.5;
    const idle = b.engineOn ? Math.sin(this.t * 88) * 0.0012 * smooth(4, 0, v) : 0; B.root.position.y = idle; B.steer.rotation.order = "YXZ"; B.steer.rotation.set(0, b.steerAngle, 0); B.front.rotation.set(b.wheelF, 0, 0); B.rear.rotation.set(b.wheelR, 0, 0);
    this.lean.rotation.z += b.stand * (this.mode === "ride" ? 0 : 0.16);
    if (this.mode === "ride") {
      // the body stays a touch more upright than the scooter and breathes
      c.luca.rotation.z = b.lean * 0.16; c.luca.rotation.x = clamp(-b.accel * 0.012, -0.07, 0.05) + Math.sin(this.t * 1.7) * 0.004; c.luca.position.y = 0.79 + idle * 0.6 + b.rattle * (noise1(this.t * 21) - 0.5) * 0.008; c.helmet.rotation.z = b.lean * 0.55; c.helmet.rotation.y = clamp(b.yawRate * 0.25, -0.5, 0.5);
    } else {
      c.luca.position.set(this.x, this.y, this.z); c.luca.rotation.set(0, this.yaw, 0); const a = Math.sin(this.step * 4.1) * smooth(0, 1.2, this.pace) * lerp(0.42, 0.7, smooth(1.6, 3.7, this.pace));
      for (const s of [-1, 1]) { const l = c.walk.getObjectByName(`leg${s}`), r = c.walk.getObjectByName(`arm${s}`); if (l) l.rotation.x = a * s; if (r) r.rotation.x = -a * s * 0.7; }
      c.lulu.position.set(this.cat.x, this.cat.y + 0.16 + Math.abs(Math.sin(this.cat.step * 7)) * 0.02 * smooth(0, 1, this.cat.pace), this.cat.z); c.lulu.rotation.set(0, this.cat.yaw, 0);
    }
    c.pose?.(this, dt); this.watch(dt, eye);
  }
  /** Lulù is the compass: she looks where the next thing is, and every so often at you. */
  private watch(dt: number, eye: Vector3) {
    const h = this.cast.luluHead, p = h.parent!; p.updateWorldMatrix(true, false); const at = this.glance > 0 || !this.gaze ? eye : this.gaze;
    if (this.gaze) { this.glance -= dt; if (this.glance < -5.5) this.glance = 1.7; } else this.glance = 0;
    this.v.copy(at); p.worldToLocal(this.v); this.v.sub(h.position); const y = Math.atan2(this.v.x, this.v.z), q = Math.atan2(this.v.y, Math.hypot(this.v.x, this.v.z));
    this.head.yaw = damp(this.head.yaw, clamp(y, -1.35, 1.35), 5, dt); this.head.pitch = damp(this.head.pitch, clamp(q, -0.5, 0.6), 5, dt); h.rotation.order = "YXZ"; h.rotation.set(-this.head.pitch, this.head.yaw, Math.sin(this.t * 0.9) * 0.05);
  }
}
