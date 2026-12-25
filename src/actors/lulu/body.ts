// Lulù in the flesh: her clips, her fur, where she looks and how wide her pupils are.
import { AnimationMixer, AnimationUtils, Group, LoopOnce, Matrix4, Quaternion, Vector3, type AnimationAction, type Bone, type Mesh, type Object3D, type SkinnedMesh } from "three/webgpu";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { damp, smooth } from "../../core/math.ts";
import { arrange, outfit, underSky } from "../../core/matter.ts";
import { reach } from "../ik.ts";
import type { ActorLight } from "../lit.ts";
import { Eye, bulge } from "./eye.ts";
import { growFur } from "./fur.ts";

/** Metres covered by one second of each gait, as it was animated. */
const GAITS = { walk: 0.34, trot: 0.6, run: 1.53 } as const;
const UP = new Vector3(0, 1, 0), SIDE = new Vector3(1, 0, 0), AHEAD = new Vector3(0, 0, 1);

export class Lulu {
  readonly root = new Group(); readonly cat: Object3D; private mixer: AnimationMixer; private clips = new Map<string, AnimationAction>(); private fur: ReturnType<typeof growFur>; private eye: Eye; private chain: [Bone, number, Quaternion][];
  private yaw = 0; private pitch = 0; private roll = 0; private still = "backpack"; private blink = 2; private twitch = 3; private q = new Quaternion(); private p = new Quaternion(); private r = new Quaternion(); private wind = new Vector3();
  constructor(gltf: GLTF, light: ActorLight, shells: number) {
    this.cat = gltf.scene; this.root.add(this.cat); const get = (n: string) => this.cat.getObjectByName(n) as SkinnedMesh; this.fur = growFur(get("body"), { shells }); this.eye = new Eye((get("eyeball_l").material as any).map);
    for (const s of ["l", "r"]) { const e = get(`eyeball_${s}`); bulge(arrange(e.geometry)); e.material = this.eye.material; get(`cornea_${s}`).removeFromParent(); }
    underSky(this.fur.coat.material as any); (this.fur.coat.material as any).userData.look = {}; outfit(this.cat); light.favour(this.cat); this.cat.traverse((o) => { o.frustumCulled = false; if ((o as Mesh).isMesh) { o.castShadow = !/coat|whiskers|eyeball/.test(o.name); o.receiveShadow = true; } });
    this.mixer = new AnimationMixer(this.cat); for (const c of gltf.animations) { const extra = /^(blink|ear_|meow)/.test(c.name), a = this.mixer.clipAction(extra ? AnimationUtils.makeClipAdditive(c.clone()) : c); this.clips.set(c.name, a); if (!extra) { a.play(); a.weight = 0; } }
    this.chain = ([["neck_01", 0.25], ["neck_02", 0.3], ["head", 0.45]] as const).map(([n, w]) => { const b = this.cat.getObjectByName(n) as Bone; return [b, w, b.quaternion.clone()]; });
    this.pose("backpack", true);
  }
  /** What she does while she is not walking. */
  pose(name: "backpack" | "sit" | "idle" | "lick" | "look", now = false) { if (!this.clips.has(name)) return; this.still = name; if (now) this.clips.forEach((a, n) => { if (!/^(blink|ear_|meow)/.test(n)) a.weight = n === name ? 1 : 0; }); }
  once(name: "meow" | "blink" | "ear_l" | "ear_r") { const a = this.clips.get(name); if (!a) return; a.reset(); a.setLoop(LoopOnce, 1); a.play(); }
  /** Front paws rest here while she is in the bag, left and right: points on its edge, in the frame of the opening. */
  edge: [Vector3, Vector3] | null = null; private rest: { at: Vector3; q: Quaternion }[] = [];
  private lean(w: number) {
    const nest = this.root.parent; if (!nest || !this.edge) return; const bone = (n: string) => this.cat.getObjectByName(n)!; nest.updateWorldMatrix(true, false); nest.getWorldQuaternion(this.r);
    for (const [i, s] of ["l", "r"].entries()) {
      const hand = bone(`hand_${s}`), toes = bone(`toes_f_${s}`); hand.updateWorldMatrix(true, true); const h = new Vector3().setFromMatrixPosition(hand.matrixWorld);
      // learnt once: the paw as the clip holds it, moved until its toes are on the edge
      if (!this.rest[i]) { const back = new Matrix4().copy(nest.matrixWorld).invert(), at = h.clone().applyMatrix4(back), t = new Vector3().setFromMatrixPosition(toes.matrixWorld).applyMatrix4(back); this.rest[i] = { at: at.add(this.edge[i]).sub(t), q: hand.getWorldQuaternion(new Quaternion()).premultiply(this.r.clone().invert()) }; }
      const r = this.rest[i]; reach(bone(`upperarm_${s}`), bone(`forearm_${s}`), hand, h.lerp(new Vector3().copy(r.at).applyMatrix4(nest.matrixWorld), w), this.p.copy(this.r).multiply(r.q));
    }
  }
  /** Radians away from where her body points. */
  look(yaw: number, pitch: number, roll: number) { this.yaw = yaw; this.pitch = pitch; this.roll = roll; }
  /** 0 in full sun, 1 in the dark. */
  pupil(v: number) { this.eye.pupil = v; }
  /** Air against the coat, in world space. */
  air(x: number, y: number, z: number, dt: number) { this.wind.set(damp(this.wind.x, x, 6, dt), damp(this.wind.y, y, 6, dt), damp(this.wind.z, z, 6, dt)); this.fur.uniforms.push.value.copy(this.wind); }

  update(dt: number, pace: number) {
    const w = smooth(0.05, 0.3, pace), run = smooth(1.5, 2.2, pace), trot = smooth(0.5, 0.8, pace) * (1 - run), want: Record<string, number> = { walk: w * (1 - trot - run), trot: w * trot, run: w * run, [this.still]: 1 - w };
    this.clips.forEach((a, n) => { if (/^(blink|ear_|meow)/.test(n)) return; a.weight = damp(a.weight, want[n] ?? 0, 9, dt); a.timeScale = n in GAITS ? Math.max(0.4, pace / GAITS[n as keyof typeof GAITS]) : 1; });
    if ((this.blink -= dt) < 0) { this.once("blink"); this.blink = 2 + Math.random() * 5; } if ((this.twitch -= dt) < 0) { this.once(Math.random() < 0.5 ? "ear_l" : "ear_r"); this.twitch = 2.5 + Math.random() * 7; }
    for (const [b, , q] of this.chain) b.quaternion.copy(q); this.mixer.update(dt); for (const [b, , q] of this.chain) q.copy(b.quaternion);
    // the head turns in the frame of the body, shared by neck and skull
    this.cat.updateWorldMatrix(true, false); this.cat.getWorldQuaternion(this.r);
    for (const [b, k] of this.chain) {
      if (!b?.parent) continue; b.parent.updateWorldMatrix(true, false); b.parent.getWorldQuaternion(this.p).premultiply(this.q.copy(this.r).invert()); // parent as seen from the body
      const inv = PI.copy(this.p).invert(); this.q.setFromAxisAngle(UP, this.yaw * k).multiply(TMP.setFromAxisAngle(SIDE, -this.pitch * k)).multiply(TMP.setFromAxisAngle(AHEAD, this.roll * k)); b.quaternion.premultiply(this.p).premultiply(this.q).premultiply(inv); b.updateMatrixWorld(true);
    }
    const bag = this.clips.get("backpack")?.weight ?? 0; if (bag > 0.6) this.lean(smooth(0.6, 0.98, bag));
  }
}
const PI = new Quaternion(), TMP = new Quaternion();
