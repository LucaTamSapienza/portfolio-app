// Luca in the flesh: his clips, his two outfits, hands that never leave the bars and a foot down at the lights.
import { AnimationClip, AnimationMixer, Box3, LoopOnce, LoopRepeat, Quaternion, Vector3, type AnimationAction, type Group, type Object3D } from "three/webgpu";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { clamp, damp, lerp, noise1, smooth } from "../../core/math.ts";
import { outfit } from "../../core/matter.ts";
import type { ScooterBody } from "../bodies.ts";
import { Grip, orient, reach, turn } from "../ik.ts";
import type { Scooter } from "../scooter.ts";
import { Fold, hairdresser, tailor, type Fabrics } from "./cloth.ts";

/** Metres covered by one second of each gait, as it was animated. */
const GAITS = { walk: 1.155, jog: 2.95 } as const;
type Clip = "ride" | "idle" | "walk" | "jog" | "mount" | "dismount" | "sit_wall" | "pet" | "hoop_aim" | "hoop_throw" | "reach";
const Z = new Vector3(0, 0, 1), X = new Vector3(1, 0, 0), Y = new Vector3(0, 1, 0);

export class Luca {
  readonly root: Group; readonly socket: Object3D; private bones = new Map<string, Object3D>(); private mixer: AnimationMixer; private clips = new Map<string, AnimationAction>(); private goal = new Map<string, number>();
  private folds: Fold[] = [];
  private hands: [Grip, Grip] | null = null; private held: ScooterBody | null = null; private touched: [Object3D, Quaternion][] = [];
  private t = 0; private down = 0; private once: { name: string; left: number } | null = null; private q = new Quaternion(); private w = new Quaternion(); private v = new Vector3(); private f = new Quaternion();
  private dome = new Vector3();
  /** Seconds a clip takes. */
  readonly seconds: Record<string, number> = {};
  constructor(gltf: GLTF, cloth: Fabrics | null = null) {
    this.root = gltf.scene; const get = (n: string) => this.root.getObjectByName(n)!;
    hairdresser(this.root); outfit(this.root, tailor(cloth));
    this.root.traverse((o) => { o.frustumCulled = false; });
    for (const n of ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head", "upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r", "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r", "ride", "walk", "helmet", "hair", "hair_nape"]) this.bones.set(n, get(n));
    this.folds = Fold.take(get("ride")); for (const n of ["hair", "hair_nape"]) get(n).castShadow = false;
    this.socket = get("socket_backpack"); this.mixer = new AnimationMixer(this.root);
    for (const c of gltf.animations as AnimationClip[]) { const a = this.mixer.clipAction(c); this.seconds[c.name] = c.duration; this.clips.set(c.name, a); if (/^(mount|dismount|hoop_throw|reach)$/.test(c.name)) { a.setLoop(LoopOnce, 1); a.clampWhenFinished = true; } else a.setLoop(LoopRepeat, Infinity); a.play(); a.weight = 0; }
    for (const n of ["spine_01", "spine_02", "spine_03", "neck_01", "head", "upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r", "thigh_l", "calf_l", "foot_l"]) this.touched.push([this.bone(n), this.bone(n).quaternion.clone()]);
    this.dress(true); this.now("ride"); const lid = this.bone("helmet"); lid.updateWorldMatrix(true, true); new Box3().setFromObject(lid).getCenter(this.dome); lid.worldToLocal(this.dome);
  }
  private bone(n: string) { return this.bones.get(n)!; }
  /** In the saddle or on foot: another fall of the same clothes, and the helmet on or off. */
  dress(riding: boolean) { for (const [n, on] of [["ride", riding], ["walk", !riding], ["helmet", riding], ["hair", !riding], ["hair_nape", riding]] as const) this.bone(n).visible = on; }
  /** Halfway between the first knuckles of the two hands: something small held with both is there. */
  palms(out: Vector3) { const a = this.root.getObjectByName("index_01_l")!, b = this.root.getObjectByName("index_01_r")!; a.updateWorldMatrix(true, false); b.updateWorldMatrix(true, false); return out.setFromMatrixPosition(a.matrixWorld).add(this.v.setFromMatrixPosition(b.matrixWorld)).multiplyScalar(0.5); }
  /** Where the rain lands on him: the middle of the helmet, and between the shoulders. */
  drips(crown: Vector3, back: Vector3) { crown.copy(this.dome).applyMatrix4(this.bone("helmet").matrixWorld); back.setFromMatrixPosition(this.bone("upperarm_l").matrixWorld).add(this.v.setFromMatrixPosition(this.bone("upperarm_r").matrixWorld)).multiplyScalar(0.5); }
  /** The helmet by itself, to leave on the seat. */
  get helmet() { return this.bone("helmet"); }
  private now(name: Clip) { this.goal.clear(); this.goal.set(name, 1); this.clips.forEach((a, n) => (a.weight = n === name ? 1 : 0)); }
  /** Changes what he does. `cut` skips the blend. */
  play(name: Clip, o: { cut?: boolean; speed?: number; from?: number } = {}) {
    const a = this.clips.get(name); if (!a) return 0; if (this.goal.get(name) !== 1 || a.loop === LoopOnce) { if (a.loop === LoopOnce || o.from !== undefined) { a.reset(); a.play(); a.time = o.from ?? 0; } if (o.cut) this.now(name); else { this.goal.clear(); this.goal.set(name, 1); } } a.timeScale = o.speed ?? 1; return (this.seconds[name] - (o.from ?? 0)) / (o.speed ?? 1);
  }
  /** On foot: idle, walk and jog share the weight by speed. */
  private gait(pace: number) { const w = smooth(0.08, 0.7, pace), j = smooth(2, 3, pace); this.goal.clear(); this.goal.set("idle", 1 - w); this.goal.set("walk", w * (1 - j)); this.goal.set("jog", w * j); this.clips.get("walk")!.timeScale = Math.max(0.5, pace / GAITS.walk); this.clips.get("jog")!.timeScale = Math.max(0.6, pace / GAITS.jog); }

  /** Where the hands sit on this scooter, learnt once from the pose itself with the bars straight. */
  private hold(body: ScooterBody) {
    if (this.held === body) return; this.held = body; const l = body.root.getObjectByName("socket_grip_l"), r = body.root.getObjectByName("socket_grip_r"); if (!l || !r) { this.hands = null; return; }
    body.straight?.(); this.root.parent?.updateWorldMatrix(true, true); this.hands = [new Grip(l, this.bone("hand_l")), new Grip(r, this.bone("hand_r"))];
  }

  update(dt: number, mode: "ride" | "walk" | "act", pace: number, b: Scooter, body: ScooterBody) {
    this.t += dt; for (const [o, q] of this.touched) o.quaternion.copy(q);
    if (mode === "walk") this.gait(pace); else if (mode === "ride") { this.goal.clear(); this.goal.set("ride", 1); }
    this.clips.forEach((a, n) => { const g = this.goal.get(n) ?? 0; a.weight = Math.abs(a.weight - g) < 0.004 ? g : damp(a.weight, g, mode === "act" ? 7 : 10, dt); });
    if (mode === "ride" && this.held !== body) this.now("ride"); // after a cut there is no way back into the saddle to blend: the hands are learnt from this pose
    this.mixer.update(dt); for (const e of this.touched) e[1].copy(e[0].quaternion);
    if (mode !== "ride") { this.slack(); this.held = null; return; }
    this.root.updateWorldMatrix(true, true); this.hold(body);
    // he stays a little more upright than the scooter, sits back when it pulls and looks where the road goes
    const v = Math.abs(b.speed), up = b.lean * 0.3, back = clamp(-b.accel * 0.017, -0.1, 0.07) + b.rattle * (noise1(this.t * 17) - 0.5) * 0.014, idle = b.engineOn ? Math.sin(this.t * 88) * 0.0016 * smooth(4, 0, v) : 0;
    this.root.getWorldQuaternion(this.f); const ahead = (k: number, axis: Vector3) => this.w.setFromAxisAngle(this.v.copy(axis).applyQuaternion(this.f), k);
    for (const [n, k] of [["spine_01", 0.3], ["spine_02", 0.35], ["spine_03", 0.35]] as const) { const o = this.bone(n); turn(o, ahead(up * k, Z)); turn(o, ahead((-back + idle) * k, X)); turn(o, ahead(clamp(b.steerAngle * 0.35, -0.16, 0.16) * k, Y)); o.updateWorldMatrix(false, true); }
    const look = clamp(b.yawRate * 0.34 + b.steerAngle * 0.4, -0.62, 0.62);
    for (const [n, k] of [["neck_01", 0.4], ["head", 0.6]] as const) { const o = this.bone(n); turn(o, ahead(look * k, Y)); turn(o, ahead(b.lean * 0.38 * k, Z)); turn(o, ahead((back - clamp(b.pitch, -0.12, 0.12)) * 0.8 * k, X)); o.updateWorldMatrix(false, true); }
    if (this.hands) for (const [g, s] of [[this.hands[0], "l"], [this.hands[1], "r"]] as const) { const at = g.follow(body.root.getObjectByName(`socket_grip_${s}`)!); reach(this.bone(`upperarm_${s}`), this.bone(`lowerarm_${s}`), this.bone(`hand_${s}`), at.position, at.quaternion); }
    // a foot on the ground when it stands still
    this.down = damp(this.down, v < 0.55 && b.stand < 0.5 ? 1 : 0, v < 0.55 ? 5.5 : 11, dt);
    if (this.down > 0.01) {
      const foot = this.bone("foot_l"), k = this.down * this.down * (3 - 2 * this.down), lift = Math.sin(this.down * Math.PI) * 0.05; foot.updateWorldMatrix(true, false); this.v.setFromMatrixPosition(foot.matrixWorld); foot.getWorldQuaternion(this.q);
      const from = this.v.clone(), s = Math.sin(b.yaw), c = Math.cos(b.yaw), to = new Vector3(b.x + c * 0.335 + s * 0.12, b.y + 0.092, b.z - s * 0.335 + c * 0.12);
      from.lerp(to, k); from.y += lift; this.w.setFromAxisAngle(this.v.set(Math.cos(b.yaw), 0, -Math.sin(b.yaw)), lerp(0, 0.02, k)); reach(this.bone("thigh_l"), this.bone("calf_l"), foot, from, this.w.multiply(this.q));
    }
    this.slack();
    void orient; void this.once;
  }
  /** Lets the left trouser leg follow the knee, whoever bent it: a clip or the foot going down. */
  private slack() {
    if (!this.folds.length || !this.bone("ride").visible) return;
    const bend = 2 * Math.acos(Math.min(1, Math.abs(this.bone("calf_l").quaternion.w))), k = smooth(1.35, 0.7, bend);
    for (const f of this.folds) f.set(k);
  }
  /** How far the foot is on its way to the ground: the scooter leans on it. */
  get foot() { return this.down; }
}
