// Luca in the flesh: two outfits on one skeleton, his clips, and what the clips cannot know: the lean, the bars, the backpack that swings.
// The origin of everything is the scooter's while he rides, the ground under his pelvis while he walks.
import { AnimationMixer, Group, LoopOnce, LoopRepeat, Quaternion, Vector3, type AnimationAction, type Bone, type Mesh, type MeshPhysicalNodeMaterial, type Object3D } from "three/webgpu";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { Spring, clamp, damp, smooth } from "../../core/math.ts";
import { tailor, type Fabrics } from "./cloth.ts";

/** Whoever lights the actors: gets the model and a chance to change each material by name. */
export interface Dresser { dress(o: Object3D, tweak?: (m: MeshPhysicalNodeMaterial, name: string) => void): void }
export type Clip = "ride" | "idle" | "walk" | "jog" | "mount" | "dismount" | "sit_wall" | "pet" | "hoop_aim" | "hoop_throw" | "reach";
/** Clips that play once and hand over to the next pose. */
const ONCE = new Set<Clip>(["mount", "dismount", "hoop_throw", "reach"]);
/** Seconds into the clip when the clothes of the saddle and those of the street trade places, hidden by the leg going over. */
export const SWAP = { mount: 1.3, dismount: 0.62 };
/** Seconds into the throw when the ball leaves the fingers. */
export const RELEASE = 17 / 30;
/** Metres per second each gait was animated at. */
const PACE = { walk: 1.15, jog: 3.4 };
/** Middle of the grips in the pose of the saddle clip, wheel straight. */
const GRIP = new Vector3(0.3, 1.06, 0.2);

/** What the scooter is doing. Angles in radians, positive to his left like the heading. */
export interface Riding { lean: number; steer: number; accel: number; yawRate: number; speed: number; rattle: number; /** Middle of each grip in the frame of the scooter. */ grip?: (side: 1 | -1, out: Vector3) => Vector3; /** 1 puts his left foot on the road. */ foot?: number }

const X = new Vector3(1, 0, 0), Y = new Vector3(0, 1, 0), Z = new Vector3(0, 0, 1);
const q1 = new Quaternion(), q2 = new Quaternion(), q3 = new Quaternion(), va = new Vector3(), vb = new Vector3(), vc = new Vector3(), vt = new Vector3(), vn = new Vector3(), vu = new Vector3();

export class Luca {
  readonly root = new Group(); readonly body: Object3D; readonly pack: Object3D | null; /** Lulù's place, in the opening of the backpack. */ readonly nest: Object3D;
  private mixer: AnimationMixer; private clips = new Map<string, AnimationAction>(); private b = new Map<string, Bone>(); private still: Clip = "ride"; private one: { name: Clip; done: () => void; next: Clip } | null = null;
  private swing = { pitch: new Spring(0, 1.7, 0.28), roll: new Spring(0, 1.5, 0.3) }; private head = { yaw: 0, pitch: 0 }; private gaze: { yaw: number; pitch: number } | null = null; private down = 0; private back = 0;
  constructor(gltf: GLTF, pack: GLTF | null, light: Dresser, fabrics: Fabrics) {
    this.body = gltf.scene; this.root.add(this.body); this.pack = pack?.scene ?? null;
    this.body.traverse((o) => { if ((o as Bone).isBone) this.b.set(o.name, o as Bone); });
    const hang = this.body.getObjectByName("socket_backpack")!; if (this.pack) hang.add(this.pack);
    this.nest = this.pack?.getObjectByName("socket_lulu") ?? hang;
    light.dress(this.root, (m, n) => tailor(m, n, fabrics));
    this.root.traverse((o) => { const q = o as Mesh; if (!q.isMesh) return; q.frustumCulled = false; const clear = o.name.startsWith("visor") || (q.material as any)?.name === "visor"; q.castShadow = !clear; q.receiveShadow = !clear; });
    this.mixer = new AnimationMixer(this.body);
    for (const c of gltf.animations) { const a = this.mixer.clipAction(c), once = ONCE.has(c.name as Clip); a.setLoop(once ? LoopOnce : LoopRepeat, Infinity); a.clampWhenFinished = once; if (!once) a.play(); a.weight = c.name === "ride" ? 1 : 0; this.clips.set(c.name, a); }
    this.wear("ride"); this.helmet(true); this.update(0, 0);
  }
  private part(n: string) { return this.body.getObjectByName(n); }
  wear(outfit: "ride" | "walk") { for (const n of ["ride", "walk"]) { const o = this.part(n); if (o) o.visible = n === outfit; } }
  /** On the head, or off: then the whole hair shows. The visor turns with `lift`, 0 down and 1 up. */
  helmet(on: boolean, lift = 1) { for (const [n, v] of [["helmet", on], ["hair", !on], ["hair_nape", on]] as const) { const o = this.part(n); if (o) o.visible = v; } const v = this.part("visor"); if (v) v.rotation.x = -1.082 * lift; }
  /** The pose he keeps while he is not walking. */
  stay(name: Clip, now = false) { this.still = name; if (now) this.clips.forEach((a, n) => (a.weight = n === name ? 1 : 0)); }
  /** One gesture, then `next`. Resolves when it is over. */
  play(name: "mount" | "dismount" | "hoop_throw" | "reach", next: Clip = name === "mount" ? "ride" : name === "hoop_throw" ? "idle" : name === "reach" ? this.still : "idle"): Promise<void> {
    const a = this.clips.get(name); this.one?.done(); if (!a) { this.stay(next); return Promise.resolve(); }
    a.reset(); a.play(); return new Promise((done) => { this.one = { name, done, next }; });
  }
  /** Looks somewhere: radians to his left and up from where the body points. Null gives the head back to the clip. */
  look(at: { yaw: number; pitch: number } | null) { this.gaze = at; }

  /** `pace` in m/s on foot. `ride` only in the saddle. */
  update(dt: number, pace: number, ride?: Riding) {
    const go = smooth(0.05, 0.45, pace), jog = smooth(2.1, 2.9, pace), want: Record<string, number> = {};
    if (this.one) {
      const a = this.clips.get(this.one.name)!, L = a.getClip().duration, t = a.time; want[this.one.name] = 1;
      if (this.one.name === "mount" || this.one.name === "dismount") this.wear((this.one.name === "mount") === t > SWAP[this.one.name] ? "ride" : "walk");
      if (t >= L - 1e-3) { const o = this.one; this.one = null; this.stay(o.next); o.done(); }
    } else { want[this.still] = 1 - go; want.walk = go * (1 - jog); want.jog = go * jog; }
    this.clips.forEach((a, n) => { a.weight = dt ? damp(a.weight, want[n] ?? 0, n === this.one?.name ? 14 : 9, dt) : a.weight; if (n === "walk") a.timeScale = clamp(pace / PACE.walk, 0.5, 1.8); if (n === "jog") a.timeScale = clamp(pace / PACE.jog, 0.6, 1.4); });
    // the two gaits share their steps, so that one melts into the other
    const w = this.clips.get("walk"), j = this.clips.get("jog"); if (w && j && go > 0) { const lead = jog > 0.5 ? j : w, follow = lead === j ? w : j; follow.time = (lead.time / lead.getClip().duration) * follow.getClip().duration; }
    this.mixer.update(dt); this.root.updateWorldMatrix(true, true);
    if (ride) this.saddle(dt, ride); else this.bag(dt, 0, 0, pace);
    this.turnHead(dt, ride);
  }

  /** Turns a bone around an axis given in the frame of the root. */
  private turn(n: string, axis: Vector3, angle: number) { const b = this.b.get(n); if (b && angle) this.spin(b, q1.setFromAxisAngle(vu.copy(axis).transformDirection(this.root.matrixWorld), angle)); }
  private spin(b: Bone, world: Quaternion) { b.parent!.getWorldQuaternion(q2); b.quaternion.premultiply(q2).premultiply(world).premultiply(q2.invert()); b.updateWorldMatrix(false, true); }

  private saddle(dt: number, r: Riding) {
    // where the hands and feet belong, before the back moves
    const hands = [1, -1].map((s) => {
      const h = this.b.get(s > 0 ? "hand_l" : "hand_r")!, p = this.root.worldToLocal(h.getWorldPosition(new Vector3())), q = h.getWorldQuaternion(new Quaternion()), rest = va.set(GRIP.x * s, GRIP.y, GRIP.z), now = r.grip ? r.grip(s as 1 | -1, vb) : vb.copy(rest);
      const k = this.root.getWorldQuaternion(q2), turn = q3.setFromAxisAngle(Y, r.steer); p.sub(rest).applyQuaternion(turn).add(now); q.premultiply(k.clone().invert()).premultiply(turn).premultiply(k); return { s, p: this.root.localToWorld(p), q };
    });
    // the bike leans, he leans a little less; braking pushes him forward, the throttle leaves him behind
    this.back = damp(this.back, clamp(-r.accel * 0.011, -0.05, 0.075), 5, dt); const up = -r.lean * 0.16;
    for (const n of ["spine_01", "spine_02", "spine_03"]) { this.turn(n, Z, -up / 3); this.turn(n, X, this.back / 3); }
    for (const h of hands) this.reach(h.s > 0 ? "upperarm_l" : "upperarm_r", h.s > 0 ? "lowerarm_l" : "lowerarm_r", h.s > 0 ? "hand_l" : "hand_r", h.p, h.q);
    this.down = damp(this.down, r.foot ?? 0, 7, dt);
    if (this.down > 0.004) {
      const f = this.b.get("foot_l")!, k = this.down, p = this.root.worldToLocal(f.getWorldPosition(new Vector3())), q = f.getWorldQuaternion(new Quaternion()); vt.set(0.36, 0.105, 0.03);
      p.lerp(vt, k); p.y += Math.sin(k * Math.PI) * 0.07; this.reach("thigh_l", "calf_l", "foot_l", this.root.localToWorld(p), q);
    }
    this.bag(dt, r.accel, r.lean, 0, r.rattle);
  }
  /** Two bones, one target: the elbow stays in the plane it was in. */
  private reach(upper: string, lower: string, end: string, target: Vector3, facing: Quaternion) {
    const A = this.b.get(upper)!, B = this.b.get(lower)!, C = this.b.get(end)!; A.getWorldPosition(va); B.getWorldPosition(vb); C.getWorldPosition(vc);
    const ab = va.distanceTo(vb), bc = vb.distanceTo(vc), ac = va.distanceTo(vc), d = clamp(va.distanceTo(target), 0.05, (ab + bc) * 0.9985);
    const ang = (x: number, y: number, z: number) => Math.acos(clamp((x * x + y * y - z * z) / (2 * x * y), -1, 1)); vn.copy(vb).sub(va).cross(vu.copy(vc).sub(vb)).normalize();
    if (vn.lengthSq() > 0.5) this.spin(B, q1.setFromAxisAngle(vn, ang(ab, bc, ac) - ang(ab, bc, d)));
    C.getWorldPosition(vc); this.spin(A, q1.setFromUnitVectors(vb.copy(vc).sub(va).normalize(), vu.copy(target).sub(va).normalize()));
    C.parent!.getWorldQuaternion(q2); C.quaternion.copy(q2.invert().multiply(facing)); C.updateWorldMatrix(false, true);
  }
  /** Four kilos of cat hanging from two straps. */
  private bag(dt: number, accel: number, lean: number, pace: number, rattle = 0) {
    const step = Math.sin(((this.clips.get("walk")?.time ?? 0) / (this.clips.get("walk")?.getClip().duration || 1)) * Math.PI * 4) * smooth(0.3, 1.5, pace);
    const p = this.swing.pitch.step(clamp(accel * 0.012, -0.08, 0.06) + step * 0.012, Math.min(dt, 0.05), (Math.random() - 0.5) * rattle * 9), o = this.swing.roll.step(clamp(-lean * 0.07, -0.05, 0.05), Math.min(dt, 0.05));
    this.turn("backpack", X, clamp(p, -0.03, 0.1)); this.turn("backpack", Z, clamp(o, -0.07, 0.07));
  }
  private turnHead(dt: number, r?: Riding) {
    // riding, the eyes stay on the road: the head comes back upright and looks into the bend
    const yaw = this.gaze ? this.gaze.yaw : r ? clamp(r.yawRate * 0.25, -0.5, 0.5) : 0, pitch = this.gaze ? this.gaze.pitch : r ? this.back * 0.8 : 0;
    this.head.yaw = damp(this.head.yaw, clamp(yaw, -1.2, 1.2), 5, dt); this.head.pitch = damp(this.head.pitch, clamp(pitch, -0.6, 0.6), 5, dt);
    for (const [n, k] of [["neck_01", 0.35], ["head", 0.65]] as const) { this.turn(n, Y, this.head.yaw * k); this.turn(n, X, -this.head.pitch * k); if (r) this.turn(n, Z, r.lean * 0.5 * k); }
  }
  /** World position of a hand, for balls, cups and helmets. */
  hand(side: "l" | "r", out: Vector3) { return this.b.get(`hand_${side}`)!.getWorldPosition(out); }
}
