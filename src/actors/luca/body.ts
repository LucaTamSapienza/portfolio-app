// Luca in the flesh: his clips, his two outfits, hands that never leave the bars and a foot down at the lights.
import {
  AnimationClip,
  AnimationMixer,
  Box3,
  Color,
  LoopOnce,
  LoopRepeat,
  Quaternion,
  Skeleton,
  Vector3,
  type AnimationAction,
  type Bone,
  type Group,
  type Mesh,
  type Object3D,
  type SkinnedMesh,
} from "three/webgpu";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { clamp, damp, lerp, noise1, smooth } from "../../core/math.ts";
import { outfit } from "../../core/matter.ts";
import type { ScooterBody } from "../bodies.ts";
import { creases, hems, welts } from "./denim.ts";
import { against, dye } from "./hair.ts";
import { strain } from "./pull.ts";
import { forearms, knuckles, ribs } from "./wrist.ts";
import { Grip, orient, reach, turn } from "../ik.ts";
import type { Scooter } from "../scooter.ts";
import { touch, tread, weigh } from "../touch.ts";
import { cuffs, Falls, Fold, hairdresser, heels, lap as inLap, leather, legs, round, soles, tailor, type Fabrics, wool } from "./cloth.ts";

/** Metres covered by one second of each gait, as it was animated. */
const GAITS = { walk: 1.155, jog: 2.95 } as const;
/** Under warm lamps a navy shirt keeps some of its blue only if there is some to keep: some, not the blue of a neon. */
const NAVY = new Color(0.86, 1.1, 1.72);
/** The seat of the jeans is their palest part, and on the wall it is all one sees of them: washed as they are they look white. */
const DENIM = new Color(0.56, 0.6, 0.7);
type Clip = "ride" | "idle" | "walk" | "jog" | "mount" | "dismount" | "sit_wall" | "pet" | "hoop_aim" | "hoop_throw" | "reach";
type Suit = "sit" | "hoop";
/** What he wears for it, if it has come. */
const WORN: Partial<Record<Clip, Suit>> = { sit_wall: "sit", pet: "sit", hoop_aim: "hoop", hoop_throw: "hoop" };
/** The shirt while he throws, at so many frames of the clip: how much of the fall as the ball leaves, of the one with the arm up, of the one with the hands down. tools/blender/luca/shot.py has the same moments. */
const SHOT: [number, [number, number, number]][] = [
  [0, [0, 0, 0]],
  [9, [0, 0, 0]],
  [17, [1, 0, 0]],
  [22, [0, 1, 0]],
  [52, [0, 1, 0]],
  [74, [0, 0, 1]],
];
/** How high the ankle is over the road when the sole is pressed on it, metres. */
const SOLE = 0.0998 - 0.004;
/** The wall of the last picture in the frame of whoever sits on it: its top, a finger over that of tools/blender/luca/seat.py because he sinks into it (arches.ts), where it ends in front, and how much it climbs towards his left. */
const STONE = { top: 0.49, front: 0.27, slope: 0.0055 };
const Z = new Vector3(0, 0, 1),
  X = new Vector3(1, 0, 0),
  Y = new Vector3(0, 1, 0);

export class Luca {
  readonly root: Group;
  readonly socket: Object3D;
  private bones = new Map<string, Object3D>();
  private mixer: AnimationMixer;
  private clips = new Map<string, AnimationAction>();
  private goal = new Map<string, number>();
  private folds: Fold[] = [];
  /** Clothes that fell on him while he was doing one thing, sitting on a wall or throwing a ball, once they are here; and the ones he has on. */
  private suits = new Map<Suit, { on: Object3D; turns: Fold[]; falls: Falls[] }>();
  private suit: Suit | null = null;
  private hands: [Grip, Grip] | null = null;
  private held: ScooterBody | null = null;
  private touched: [Object3D, Quaternion][] = [];
  private t = 0;
  private down = 0;
  private once: { name: string; left: number } | null = null;
  private q = new Quaternion();
  private w = new Quaternion();
  private v = new Vector3();
  private f = new Quaternion();
  private dome = new Vector3();
  /** Seconds a clip takes. */
  readonly seconds: Record<string, number> = {};
  constructor(
    gltf: GLTF,
    private cloth: Fabrics | null = null,
    layers = 14,
  ) {
    this.root = gltf.scene;
    const get = (n: string) => this.root.getObjectByName(n)!;
    hairdresser(this.root, layers);
    wool(this.root);
    cuffs(this.root);
    heels(this.root);
    soles(this.root);
    leather(this.root);
    outfit(this.root, tailor(cloth));
    round(this.root);
    legs(this.root);
    hems(this.root);
    creases(this.root);
    welts(this.root);
    knuckles(this.root);
    forearms(this.root);
    ribs(this.root, this.root);
    this.root.traverse((o) => {
      o.frustumCulled = false;
    });
    for (const n of [
      "pelvis",
      "spine_01",
      "spine_02",
      "spine_03",
      "neck_01",
      "head",
      "clavicle_r",
      "upperarm_l",
      "lowerarm_l",
      "hand_l",
      "upperarm_r",
      "lowerarm_r",
      "hand_r",
      "thigh_l",
      "calf_l",
      "foot_l",
      "ball_l",
      "thigh_r",
      "calf_r",
      "foot_r",
      "ball_l",
      "ball_r",
      "ride",
      "walk",
      "helmet",
      "hair",
      "hair_nape",
    ])
      this.bones.set(n, get(n));
    this.folds = Fold.take(get("ride"), true);
    for (const n of ["hair", "hair_nape"]) get(n).castShadow = false;
    this.socket = get("socket_backpack");
    this.mixer = new AnimationMixer(this.root);
    this.lessons(gltf.animations);
    for (const n of [
      "pelvis",
      "spine_01",
      "spine_02",
      "spine_03",
      "neck_01",
      "head",
      "clavicle_r",
      "upperarm_l",
      "lowerarm_l",
      "hand_l",
      "upperarm_r",
      "lowerarm_r",
      "hand_r",
      "thigh_l",
      "calf_l",
      "foot_l",
      "thigh_r",
      "calf_r",
      "foot_r",
    ])
      this.touched.push([this.bone(n), this.bone(n).quaternion.clone()]);
    this.dress(true);
    this.now("ride");
    this.mixer.update(0);
    this.root.updateMatrixWorld(true);
    inLap(get("ride"));
    const lid = this.bone("helmet");
    lid.updateWorldMatrix(true, true);
    new Box3().setFromObject(lid).getCenter(this.dome);
    lid.worldToLocal(this.dome);
  }
  private bone(n: string) {
    return this.bones.get(n)!;
  }
  private learn(c: AnimationClip) {
    this.clips.get(c.name)?.stop();
    const a = this.mixer.clipAction(c);
    this.seconds[c.name] = c.duration;
    this.clips.set(c.name, a);
    return a;
  }
  /** More clips for the same bones, or better ones under the same name: they can come later, in a file of their own. */
  lessons(clips: AnimationClip[]) {
    for (const c of clips) {
      const a = this.learn(c);
      if (/^(mount|dismount|hoop_throw|reach)$/.test(c.name)) {
        a.setLoop(LoopOnce, 1);
        a.clampWhenFinished = true;
      } else a.setLoop(LoopRepeat, Infinity);
      a.play();
      a.weight = 0;
    }
  }
  /** Clothes that fell on somebody sitting on a wall, or with a ball over his head. They come in a file of their own with the two clips they were made for, and
   *  hang on the bones he already has. What has no folds of its own, the colour, is that of the ones he walks in. */
  tailored(gltf: GLTF) {
    this.lessons(gltf.animations);
    const kind = (["sit", "hoop"] as const).find((n) => gltf.scene.getObjectByName(n));
    if (!kind || this.suits.has(kind)) return null;
    const on = gltf.scene.getObjectByName(kind)!,
      sat = kind === "sit",
      worn = new Map<string, any>();
    this.bone("walk").traverse((o) => {
      const m = (o as Mesh).material as any;
      if (m) worn.set(m.name.replace(/_walk$/, ""), m);
    });
    wool(on);
    cuffs(on);
    outfit(on, (l, n, m) => {
      const w = worn.get(n.replace(/_(sit|hoop)$/, ""));
      if (w?.userData.look.map) {
        l.map = w.userData.look.map;
        l.set = w.userData.look.set;
        m.color.copy(w.userData.dry ?? w.color);
        if (sat) m.color.multiply(/knit/.test(n) ? NAVY : DENIM);
      }
      tailor(this.cloth)(l, n);
      /* from two metres one sees how it is knitted */ if (/knit/.test(n)) {
        l.relief = 1.5;
        l.thread = 0.75;
      }
    });
    ribs(on, this.root);
    // his own bones, taken from what he wears: Lulù sits in his backpack, and she has a thigh_l too
    const own = new Map<string, Bone>();
    this.root.traverse((o) => {
      const q = o as SkinnedMesh;
      if (q.isSkinnedMesh && !own.size && q.skeleton.bones.some((b) => b === this.bone("pelvis")))
        for (const b of q.skeleton.bones) own.set(b.name, b);
    });
    let same: Skeleton | null = null;
    on.traverse((o) => {
      const q = o as SkinnedMesh;
      if (!q.isSkinnedMesh) return;
      q.frustumCulled = false;
      const s = (same ??= new Skeleton(
        q.skeleton.bones.map((b) => own.get(b.name)!),
        q.skeleton.boneInverses,
      ));
      q.bind(s, q.bindMatrix);
    });
    if (sat) {
      round(on, 2, /^(denim|knit)_sit/);
      this.sink(on);
    }
    const falls = sat ? [] : Falls.take(on);
    if (falls.length) {
      const back = this.posed("hoop_aim", 0);
      strain(
        falls,
        this.root,
        (k) => void (k ? this.posed("hoop_throw", 1.1) : this.posed("hoop_aim", 0)),
        () => {
          this.open();
          this.root.updateMatrixWorld(true);
          return ["upperarm_l", "lowerarm_l", "hand_l"].map((n) => new Vector3().setFromMatrixPosition(this.bone(n).matrixWorld));
        },
      );
      back();
    }
    on.visible = false;
    this.suits.set(kind, { on, turns: sat ? Fold.take(on) : [], falls });
    this.bone("walk").parent!.add(on);
    return on;
  }
  /** Puts him in one moment of one clip, for whoever has to look at it before the first picture. Calling what comes back undoes it. */
  private posed(name: Clip, at: number) {
    const was = [...this.clips.values()].map((a) => [a, a.weight, a.time, a.paused] as const);
    for (const [a] of was) a.weight = a.getClip().name === name ? 1 : 0;
    const mine = this.clips.get(name)!;
    mine.paused = false;
    mine.time = at;
    this.mixer.update(0);
    this.root.updateMatrixWorld(true);
    return () => {
      for (const [a, w, t, p] of was) {
        a.weight = w;
        a.time = t;
        a.paused = p;
      }
      this.mixer.update(0);
      this.root.updateMatrixWorld(true);
    };
  }
  /** Seen once in the pose, before anybody else does: his weight on the stone, and the dark that he keeps under him and under his hand. */
  private sink(on: Object3D) {
    const back = this.posed("sit_wall", 0);
    weigh(on, this.root, STONE.top, -0.2, STONE.front);
    const under: SkinnedMesh[] = [this.root.getObjectByName("body") as SkinnedMesh];
    on.traverse((o) => {
      if ((o as SkinnedMesh).isSkinnedMesh && /^denim/.test(((o as Mesh).material as any).name)) under.push(o as SkinnedMesh);
    });
    this.shade = touch(
      under,
      this.root,
      { mid: [0.12, 0], half: [0.6, 0.36], floor: STONE.top, cell: 0.0075, near: [0.013, 0.016], wide: [0.05, 0.1], dark: [0.86, 0.62] },
      0.005,
    );
    this.shade.rotation.z = STONE.slope;
    this.root.add(this.shade);
    back();
  }
  private shade: ReturnType<typeof touch> | null = null;
  /** What he has on in place of the clothes he walks in: the backpack is off then. */
  get wearing() {
    return this.suit;
  }
  private settle(on: Suit | null) {
    if (on && !this.suits.has(on)) on = null;
    if (on === this.suit) return;
    if (this.suit) this.suits.get(this.suit)!.on.visible = false;
    if (on) this.suits.get(on)!.on.visible = true;
    this.suit = on;
    this.bone("walk").visible = !on;
    /* on the wall the brightest thing in Rome is in front of him: it draws a thread around his neck and through the ends of his hair */ const skin =
      (this.root.getObjectByName("body") as Mesh | undefined)?.material as any;
    if (skin?.userData.look) skin.userData.look.hem = on === "sit" ? 0.16 : 0;
    against(on === "sit" ? 1.5 : 0.35);
    dye(on === "hoop" ? 0.62 : 1);
  }
  /** In the saddle or on foot: another fall of the same clothes, and the helmet on or off. */
  dress(riding: boolean) {
    this.settle(null);
    for (const [n, on] of [
      ["ride", riding],
      ["walk", !riding],
      ["helmet", riding],
      ["hair", !riding],
      ["hair_nape", riding],
    ] as const)
      this.bone(n).visible = on;
  }
  /** The middle of a small ball held on the fingers of the right hand: so far along them, so far out of the palm. tools/blender/luca/12_shot.py has the same two numbers. */
  palms(out: Vector3) {
    const at = (n: string, v: Vector3) => {
        const b = this.root.getObjectByName(`${n}_r`)!;
        b.updateWorldMatrix(true, false);
        return v.setFromMatrixPosition(b.matrixWorld);
      },
      [wrist, along, across, palm] = this.held3;
    at("hand", wrist);
    at("middle_01", along).sub(wrist).normalize();
    at("index_01", across).sub(at("pinky_01", palm));
    across.addScaledVector(along, -across.dot(along)).normalize();
    palm.crossVectors(across, along);
    return out.copy(wrist).addScaledVector(along, 0.118).addScaledVector(palm, 0.094);
  }
  private readonly held3 = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
  /** Where the rain lands on him: the middle of the helmet, and between the shoulders. */
  drips(crown: Vector3, back: Vector3) {
    crown.copy(this.dome).applyMatrix4(this.bone("helmet").matrixWorld);
    back
      .setFromMatrixPosition(this.bone("upperarm_l").matrixWorld)
      .add(this.v.setFromMatrixPosition(this.bone("upperarm_r").matrixWorld))
      .multiplyScalar(0.5);
  }
  /** The front of a shoe, in the world: about three centimetres up when it stands. */
  sole(i: 0 | 1, out: Vector3) {
    const b = this.bone(i ? "ball_r" : "ball_l");
    b.updateWorldMatrix(true, false);
    return out.set(0, 0, 0).applyMatrix4(b.matrixWorld);
  }
  /** The helmet by itself, to leave on the seat. */
  get helmet() {
    return this.bone("helmet");
  }
  private now(name: Clip) {
    this.goal.clear();
    this.goal.set(name, 1);
    this.clips.forEach((a, n) => (a.weight = n === name ? 1 : 0));
  }
  /** Changes what he does. `cut` skips the blend. */
  play(name: Clip, o: { cut?: boolean; speed?: number; from?: number } = {}) {
    this.settle(WORN[name] ?? null);
    const a = this.clips.get(name);
    if (!a) return 0;
    if (this.goal.get(name) !== 1 || a.loop === LoopOnce) {
      if (a.loop === LoopOnce || o.from !== undefined) {
        a.reset();
        a.play();
        a.time = o.from ?? 0;
      }
      if (o.cut) this.now(name);
      else {
        this.goal.clear();
        this.goal.set(name, 1);
      }
    }
    a.timeScale = o.speed ?? 1;
    return (this.seconds[name] - (o.from ?? 0)) / (o.speed ?? 1);
  }
  /** On foot: idle, walk and jog share the weight by speed. */
  private gait(pace: number) {
    const w = smooth(0.08, 0.7, pace),
      j = smooth(2, 3, pace);
    this.goal.clear();
    this.goal.set("idle", 1 - w);
    this.goal.set("walk", w * (1 - j));
    this.goal.set("jog", w * j);
    this.clips.get("walk")!.timeScale = Math.max(0.5, pace / GAITS.walk);
    this.clips.get("jog")!.timeScale = Math.max(0.6, pace / GAITS.jog);
  }

  /** Where the hands sit on this scooter, learnt once from the pose itself with the bars straight. */
  private hold(body: ScooterBody) {
    if (this.held === body) return;
    this.held = body;
    const l = body.root.getObjectByName("socket_grip_l"),
      r = body.root.getObjectByName("socket_grip_r");
    if (!l || !r) {
      this.hands = null;
      return;
    }
    body.straight?.();
    this.root.parent?.updateWorldMatrix(true, true);
    this.hands = [new Grip(l, this.bone("hand_l")), new Grip(r, this.bone("hand_r"))];
  }

  update(dt: number, mode: "ride" | "walk" | "act", pace: number, b: Scooter, body: ScooterBody) {
    this.t += dt;
    const hip = this.bone("pelvis");
    for (const [o, q] of this.touched) o.quaternion.copy(q);
    if (this.hips) hip.position.copy(this.hips);
    if (mode === "walk") this.gait(pace);
    else if (mode === "ride") {
      this.goal.clear();
      this.goal.set("ride", 1);
    }
    this.clips.forEach((a, n) => {
      const g = this.goal.get(n) ?? 0;
      a.weight = Math.abs(a.weight - g) < 0.004 ? g : damp(a.weight, g, mode === "act" ? 7 : 10, dt);
    });
    if (mode === "ride" && this.held !== body) this.now("ride"); // after a cut there is no way back into the saddle to blend: the hands are learnt from this pose
    this.mixer.update(dt);
    for (const e of this.touched) e[1].copy(e[0].quaternion);
    (this.hips ??= new Vector3()).copy(hip.position);
    if (mode !== "ride") {
      if (mode === "act") this.open();
      if (mode === "walk") this.stand(dt, 1 - smooth(0.05, 0.6, pace));
      this.slack();
      this.held = null;
      return;
    }
    this.root.updateWorldMatrix(true, true);
    this.hold(body);
    // he stays a little more upright than the scooter, sits back when it pulls and looks where the road goes
    const v = Math.abs(b.speed),
      up = b.lean * 0.3,
      back = clamp(-b.accel * 0.017, -0.1, 0.07) + b.rattle * (noise1(this.t * 17) - 0.5) * 0.014,
      idle = b.engineOn ? Math.sin(this.t * 88) * 0.0016 * smooth(4, 0, v) : 0;
    this.root.getWorldQuaternion(this.f);
    const ahead = (k: number, axis: Vector3) => this.w.setFromAxisAngle(this.v.copy(axis).applyQuaternion(this.f), k);
    for (const [n, k] of [
      ["spine_01", 0.3],
      ["spine_02", 0.35],
      ["spine_03", 0.35],
    ] as const) {
      const o = this.bone(n);
      turn(o, ahead(up * k, Z));
      turn(o, ahead((-back + idle) * k, X));
      turn(o, ahead(clamp(b.steerAngle * 0.35, -0.16, 0.16) * k, Y));
      o.updateWorldMatrix(false, true);
    }
    const look = clamp(b.yawRate * 0.34 + b.steerAngle * 0.4, -0.62, 0.62);
    for (const [n, k] of [
      ["neck_01", 0.4],
      ["head", 0.6],
    ] as const) {
      const o = this.bone(n);
      turn(o, ahead(look * k, Y));
      turn(o, ahead(b.lean * 0.38 * k, Z));
      turn(o, ahead((back - clamp(b.pitch, -0.12, 0.12)) * 0.8 * k, X));
      o.updateWorldMatrix(false, true);
    }
    if (this.hands)
      for (const [g, s] of [
        [this.hands[0], "l"],
        [this.hands[1], "r"],
      ] as const) {
        const at = g.follow(body.root.getObjectByName(`socket_grip_${s}`)!);
        reach(this.bone(`upperarm_${s}`), this.bone(`lowerarm_${s}`), this.bone(`hand_${s}`), at.position, at.quaternion);
      }
    // a foot on the ground when it stands still
    this.down = damp(this.down, v < 0.55 && b.stand < 0.5 ? 1 : 0, v < 0.55 ? 5.5 : 11, dt);
    if (this.down > 0.01) {
      const foot = this.bone("foot_l"),
        k = this.down * this.down * (3 - 2 * this.down),
        lift = Math.sin(this.down * Math.PI) * 0.05;
      foot.updateWorldMatrix(true, false);
      this.v.setFromMatrixPosition(foot.matrixWorld);
      foot.getWorldQuaternion(this.q);
      const from = this.v.clone(),
        s = Math.sin(b.yaw),
        c = Math.cos(b.yaw),
        to = new Vector3(b.x + c * 0.335 + s * 0.12, 0, b.z - s * 0.335 + c * 0.12),
        ball = this.bone("ball_l"),
        h = this.street?.(to.x, to.z) ?? b.y;
      to.y = (Math.abs(h - b.y) < 0.13 ? h : b.y) + SOLE;
      from.lerp(to, k);
      from.y += lift;
      /* flat, as it was made, toes a little out: a sole that keeps the slant it had on the footboard touches the road in one point */ const [
        flat,
        toes,
      ] = this.level();
      // and roads lean: along the shoe, across it. A kerb under its edge is not a slope
      const g = b.yaw + 0.14,
        fs = Math.sin(g),
        fc = Math.cos(g),
        rise = (dx: number, dz: number) => {
          const d = (this.street?.(to.x + dx, to.z + dz) ?? h) - (this.street?.(to.x - dx, to.z - dz) ?? h);
          return Math.abs(d) > 0.05 ? 0 : d;
        },
        along = rise(fs * 0.1, fc * 0.1) / 0.2,
        aside = rise(fc * 0.04, -fs * 0.04) / 0.08;
      this.tilt.setFromUnitVectors(Y, this.v.set(-along * fs - aside * fc, 1, -along * fc + aside * fs).normalize());
      reach(
        this.bone("thigh_l"),
        this.bone("calf_l"),
        foot,
        from,
        this.q.slerp(this.w.setFromAxisAngle(Y, g).premultiply(this.tilt).multiply(flat), k),
      );
      ball.quaternion.slerp(toes, k);
    }
    this.slack();
    void orient;
    void this.once;
  }
  /** Where the road is, for the foot that goes down to it. */
  street: ((x: number, z: number) => number) | null = null;
  private readonly tilt = new Quaternion();
  private rest: [Quaternion, Quaternion] | null = null;
  /** The left foot as it was modelled, standing on a floor: how it is turned, and how its toes are on it. */
  private level() {
    if (this.rest) return this.rest;
    let worn: SkinnedMesh | null = null;
    this.root.traverse((o) => {
      if ((o as SkinnedMesh).isSkinnedMesh && /^sneaker/.test(((o as Mesh).material as any).name)) worn ??= o as SkinnedMesh;
    });
    const s = worn!.skeleton,
      [foot, toes] = ["foot_l", "ball_l"].map((n) => {
        const q = new Quaternion();
        s.boneInverses[s.bones.findIndex((b) => b.name === n)].clone().invert().decompose(new Vector3(), q, new Vector3());
        return q;
      });
    return (this.rest = [foot, foot.clone().invert().multiply(toes)]);
  }
  /** A point in the world worth a look while he is on foot, or nothing. */
  regard(p: Vector3 | null) {
    this.seen = p;
  }
  private seen: Vector3 | null = null;
  private yaw = 0;
  private pitch = 0;
  private hips: Vector3 | null = null;
  /** Nobody stands like a statue, and nobody stands on two legs: the weight is on the right one, that hip is high, the other knee gives and its foot is a little ahead and turned
   *  out. On top of that it comes and goes, slower than any loop. And he looks at the cat, not at the horizon. */
  private stand(dt: number, k: number) {
    this.root.updateWorldMatrix(true, true);
    this.root.getWorldQuaternion(this.f);
    const about = (a: number, axis: Vector3) => this.w.setFromAxisAngle(this.v.copy(axis).applyQuaternion(this.f), a),
      hip = this.bone("pelvis");
    if (k > 0.01) {
      const feet = (["l", "r"] as const).map((s) => {
          const o = this.bone(`foot_${s}`);
          return { s, at: new Vector3().setFromMatrixPosition(o.matrixWorld), q: o.getWorldQuaternion(new Quaternion()) };
        }),
        sway = 1 + 0.16 * Math.sin(this.t * 0.7);
      const to = new Vector3()
        .setFromMatrixPosition(hip.matrixWorld)
        .add(this.v.set(-0.042 * k * sway, -0.012 * k, 0).applyQuaternion(this.f));
      hip.position.copy(hip.parent!.worldToLocal(to));
      turn(hip, about(-0.112 * k * sway, Z));
      hip.updateWorldMatrix(false, true);
      const free = feet[0];
      free.at.add(this.v.set(0.02 * k, 0, 0.075 * k).applyQuaternion(this.f));
      free.q.premultiply(about(0.22 * k, Y));
      for (const [n, a] of [
        ["spine_01", 0.066],
        ["spine_02", 0.052],
        ["spine_03", 0.03],
      ] as const) {
        const o = this.bone(n);
        turn(o, about(a * k * sway, Z));
        o.updateWorldMatrix(false, true);
      }
      for (const { s, at, q } of feet) {
        reach(this.bone(`thigh_${s}`), this.bone(`calf_${s}`), this.bone(`foot_${s}`), at, q);
        this.bone(`foot_${s}`).updateWorldMatrix(false, true);
      }
    }
    let yaw = 0,
      pitch = 0;
    if (this.seen) {
      const v = this.v
          .setFromMatrixPosition(this.bone("head").matrixWorld)
          .negate()
          .add(this.seen)
          .applyQuaternion(this.q.copy(this.f).invert()),
        y = Math.atan2(v.x, v.z);
      if (Math.abs(y) < 1.8) {
        yaw = clamp(y, -1.1, 1.1) * lerp(0.35, 1, k);
        pitch = clamp(-Math.atan2(v.y, Math.hypot(v.x, v.z)), -0.45, 0.7) * lerp(0.35, 1, k);
      }
    }
    this.yaw = damp(this.yaw, yaw, 3, dt);
    this.pitch = damp(this.pitch, pitch, 3, dt);
    if (Math.abs(this.yaw) + Math.abs(this.pitch) < 0.004) return;
    const across = new Vector3(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
    for (const [n, a] of [
      ["spine_03", 0.14],
      ["neck_01", 0.36],
      ["head", 0.5],
    ] as const) {
      const o = this.bone(n);
      turn(o, about(this.yaw * a, Y));
      turn(o, about(this.pitch * a, across));
      o.updateWorldMatrix(false, true);
    }
  }
  private readonly treads = [tread(), tread()];
  /** The dark under each shoe that stands on the street. Nothing in a room, whose floor the street does not know. */
  private press() {
    const h = this.street;
    for (const n of ["foot_l", "ball_l", "foot_r", "ball_r"]) this.bone(n).updateWorldMatrix(true, false);
    this.treads.forEach((m, i) => {
      if (!h || !this.root.visible) {
        m.visible = false;
        return;
      }
      if (m.parent !== this.root) this.root.add(m);
      const s = i ? "r" : "l",
        a = this.v.setFromMatrixPosition(this.bone(`foot_${s}`).matrixWorld),
        x = a.x,
        z = a.z,
        y = a.y,
        b = this.v.setFromMatrixPosition(this.bone(`ball_${s}`).matrixWorld),
        yaw = Math.atan2(b.x - x, b.z - z),
        l = Math.hypot(b.x - x, b.z - z) || 1,
        mx = x + ((b.x - x) / l) * 0.062,
        mz = z + ((b.z - z) / l) * 0.062,
        on = h(mx, mz),
        up = Math.max(y - on - 0.1, b.y - on - 0.036);
      m.set(mx, mz, yaw, up < -0.12 ? 0 : 0.92 * smooth(0.035, 0.006, up), h);
    });
  }
  /** What the clip leaves half done when the ball has gone. The hand that kept it company hung in front of his chest, and from behind that arm was a stump: it opens to the side,
   *  palm and all, as it does to anybody who has just let go. And the arm that threw goes on up from the shoulder instead of making a corner at the elbow. */
  private open() {
    const a = this.clips.get("hoop_throw"),
      f = a ? a.time * 30 : 0,
      k = a ? a.getEffectiveWeight() * smooth(17, 25, f) * smooth(74, 54, f) : 0;
    if (k < 0.01) return;
    const up = this.bone("clavicle_r");
    this.root.updateWorldMatrix(true, true);
    this.root.getWorldQuaternion(this.f);
    const about = (r: number, axis: Vector3) => this.w.setFromAxisAngle(this.v.copy(axis).applyQuaternion(this.f), r);
    turn(up, about(-0.16 * k, Z));
    up.updateWorldMatrix(false, true);
    const lift = this.bone("hand_r"),
      top = new Vector3().setFromMatrixPosition(this.bone("upperarm_r").matrixWorld),
      at = new Vector3().setFromMatrixPosition(lift.matrixWorld),
      q = lift.getWorldQuaternion(new Quaternion());
    at.add(
      at
        .clone()
        .sub(top)
        .setLength(0.016 * k),
    );
    reach(this.bone("upperarm_r"), this.bone("lowerarm_r"), lift, at, q);
    const hand = this.bone("hand_l"),
      side = this.root.localToWorld(new Vector3(0.5, 1.1, 0.12));
    at.setFromMatrixPosition(hand.matrixWorld).lerp(side, k);
    /* the hand goes with its forearm: turned on its own it wrung the cuff */ reach(
      this.bone("upperarm_l"),
      this.bone("lowerarm_l"),
      hand,
      at,
    );
    hand.updateWorldMatrix(false, true);
  }
  /** Lets the left trouser leg follow the knee, whoever bent it: a clip or the foot going down. */
  private slack() {
    this.press();
    const s = this.suit && this.suits.get(this.suit);
    if (s) {
      for (const f of s.turns) f.set(this.clips.get("pet")!.getEffectiveWeight());
      if (s.falls.length) {
        const k = this.shot();
        for (const f of s.falls) f.set(k);
      }
    }
    this.shade?.rest(this.suit === "sit" ? (this.clips.get("sit_wall")?.weight ?? 0) + (this.clips.get("pet")?.weight ?? 0) : 0);
    if (!this.folds.length || !this.bone("ride").visible) return;
    const bend = 2 * Math.acos(Math.min(1, Math.abs(this.bone("calf_l").quaternion.w))),
      k = smooth(1.35, 0.7, bend);
    for (const f of this.folds) f.set(k);
  }
  /** Where the shirt is in the throw, as much as he is throwing. */
  private shot() {
    const a = this.clips.get("hoop_throw")!,
      f = a.time * 30,
      on = a.weight / (a.weight + (this.clips.get("hoop_aim")?.weight ?? 0) || 1),
      i = SHOT.findIndex(([t], j) => j > 0 && (f < t || j === SHOT.length - 1)),
      [[t0, k0], [t1, k1]] = [SHOT[i - 1], SHOT[i]],
      k = smooth(t0, t1, f);
    return k0.map((v, c) => lerp(v, k1[c], k) * on);
  }
  /** How far the foot is on its way to the ground: the scooter leans on it. */
  get foot() {
    return this.down;
  }
}
