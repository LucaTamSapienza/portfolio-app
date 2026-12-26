// Lulù in the flesh: her clips, her fur, where she looks and how wide her pupils are.
import {
  AnimationMixer,
  AnimationUtils,
  Color,
  Group,
  LoopOnce,
  Matrix4,
  Quaternion,
  Vector3,
  type AnimationAction,
  type Bone,
  type Mesh,
  type Object3D,
  type SkinnedMesh,
  type Texture,
} from "three/webgpu";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import { clamp, damp, smooth } from "../../core/math.ts";
import { arrange, outfit, underSky } from "../../core/matter.ts";
import { reach, turn } from "../ik.ts";
import { calm, type ActorLight } from "../lit.ts";
import { Collar } from "./collar.ts";
import { Eye, bulge } from "./eye.ts";
import { growFur } from "./fur.ts";
import { seat } from "./seat.ts";
import { Skin, loose } from "./skin.ts";

/** Metres covered by one second of each gait, as it was animated. */
const GAITS = { walk: 0.34, trot: 0.6, run: 1.53 } as const;
/** She is a solid cat, and the first thing people look for. */
const SIZE = 1.13;
/** He has weight, the ginger one: the hair he sits on is pressed flat, and his skin is this far under the top of the stone. */
export const SUNK = 0.009;
/** In the bag she stands up and leans out of one corner, so that her face has the street behind it and not the helmet:
 *  metres to the side and up, metres towards whoever follows, radians of lean shared along the back. */
const PEEK = { side: 0.03, up: 0.085, back: 0.012, lean: 0.42 };
/** Beyond this distance a whisker is thinner than a tenth of a pixel, and all it can do is sparkle. */
const WHISKERS = 1.7;
const BACKBONE = ["spine_02", "spine_03", "chest", "neck_01"] as const;
/** Her four legs: shoulder, elbow, wrist, toes, and how high the bone of the toes is while the paw carries weight, in the clips and in truth. */
const LEGS = [
  ["upperarm_l", "forearm_l", "hand_l", "toes_f_l", 0.021, 0.0165],
  ["upperarm_r", "forearm_r", "hand_r", "toes_f_r", 0.021, 0.0165],
  ["thigh_l", "shin_l", "foot_l", "toes_h_l", 0.029, 0.0145],
  ["thigh_r", "shin_r", "foot_r", "toes_h_r", 0.029, 0.0145],
] as const;
const UP = new Vector3(0, 1, 0),
  SIDE = new Vector3(1, 0, 0),
  AHEAD = new Vector3(0, 0, 1);

export class Lulu {
  readonly root = new Group();
  readonly cat: Object3D;
  private mixer: AnimationMixer;
  private clips = new Map<string, AnimationAction>();
  private fur: ReturnType<typeof growFur>;
  private eye: Eye;
  private chain: [Bone, number, Quaternion][];
  private trunk: [Object3D, Quaternion][];
  private out = 1;
  private you = 1;
  private heed = 1.2;
  private z = new Vector3();
  private lids: AnimationAction | null = null;
  private whiskers: Object3D | undefined;
  private readonly under: ReturnType<typeof seat>;
  /** The same on her four feet, for a table: a street has its own way. */ private readonly stood: ReturnType<typeof seat>;
  private collar: Collar | null = null;
  private skin: Skin;
  /** Metres from the eye, as through a lens of fifty degrees. */ private far = 1;
  private yaw = 0;
  private pitch = 0;
  private roll = 0;
  private still = "backpack";
  private blink = 2;
  private twitch = 3;
  private q = new Quaternion();
  private p = new Quaternion();
  private r = new Quaternion();
  private wind = new Vector3();
  constructor(
    gltf: GLTF,
    light: ActorLight,
    private readonly shells: number,
    /** Another cat: his own two drawings of a coat, and eyes the colour of amber. */ private readonly coat?: {
      map: Texture;
      far: Texture;
    },
  ) {
    this.cat = gltf.scene;
    this.root.add(this.cat);
    const get = (n: string) => this.cat.getObjectByName(n) as SkinnedMesh,
      body = get("body");
    body.geometry = loose(body.geometry);
    if (coat) Collar.piece(this.cat)?.removeFromParent();
    else {
      this.collar = Collar.on(this.cat, body);
      if (this.collar) Collar.press(body.geometry);
    }
    this.fur = growFur(body, { shells, ...coat });
    this.skin = new Skin(this.fur.coat, body.geometry);
    this.eye = new Eye((get("eyeball_l").material as any).map, !!coat);
    for (const s of ["l", "r"]) {
      const e = get(`eyeball_${s}`);
      bulge(arrange(e.geometry));
      e.material = this.eye.material;
      get(`cornea_${s}`).removeFromParent();
    }
    underSky(this.fur.coat.material as any);
    (this.fur.coat.material as any).userData.look = {};
    outfit(this.cat);
    light.favour(this.cat);
    this.cat.traverse((o) => {
      o.frustumCulled = false;
      if ((o as Mesh).isMesh) {
        o.castShadow = !/coat|whiskers|eyeball/.test(o.name);
        o.receiveShadow = true;
      }
    });
    this.mixer = new AnimationMixer(this.cat);
    for (const c of gltf.animations) {
      const extra = /^(blink|ear_|meow)/.test(c.name),
        a = this.mixer.clipAction(extra ? AnimationUtils.makeClipAdditive(c.clone()) : c);
      this.clips.set(c.name, a);
      if (!extra) {
        a.play();
        a.weight = 0;
      }
    }
    this.chain = (
      [
        ["neck_01", 0.25],
        ["neck_02", 0.3],
        ["head", 0.45],
      ] as const
    ).map(([n, w]) => {
      const b = this.cat.getObjectByName(n) as Bone;
      return [b, w, b.quaternion.clone()];
    });
    this.trunk = BACKBONE.slice(0, 3).map((n) => {
      const b = this.cat.getObjectByName(n)!;
      return [b, b.quaternion.clone()];
    });
    this.cat.scale.setScalar(SIZE);
    // lids that rest a little on the eye, more in the sun: wide open all the time is a frightened cat, or a stuffed one
    const c = gltf.animations.find((a) => a.name === "blink");
    if (c) {
      this.lids = this.mixer.clipAction(AnimationUtils.makeClipAdditive(Object.assign(c.clone(), { name: "lids" })));
      this.lids.play();
      this.lids.paused = true;
      this.lids.time = 0.09;
      this.lids.weight = 0.25;
    }
    const hairs = this.cat.getObjectByName("whiskers"),
      at = new Vector3(),
      eye = new Vector3();
    this.fur.coat.onBeforeRender = (_r: unknown, _s: unknown, cam: any) => {
      if (hairs && cam.isPerspectiveCamera)
        this.far =
          (at.setFromMatrixPosition(hairs.matrixWorld).distanceTo(eye.setFromMatrixPosition(cam.matrixWorld)) *
            Math.tan(((cam.fov ?? 50) * Math.PI) / 360)) /
          0.4663;
    };
    this.whiskers = hairs;
    this.pose("sit", true);
    this.mixer.update(0);
    this.cat.updateMatrixWorld(true);
    this.cat.add((this.under = seat(body, this.cat, coat ? SUNK : 0)));
    this.pose("idle", true);
    this.mixer.update(0);
    this.cat.updateMatrixWorld(true);
    this.cat.add((this.stood = seat(body, this.cat)));
    this.pose("backpack", true);
  }
  /** The pictures nobody else wears. Shapes and bones go with whatever scene the cat is in. */
  dispose() {
    this.under.dispose();
    this.stood.dispose();
    this.coat?.map.dispose();
    this.coat?.far.dispose();
    this.eye.dispose();
  }
  /** What she does while she is not walking. */
  pose(name: "backpack" | "sit" | "idle" | "lick" | "look", now = false) {
    if (!this.clips.has(name)) return;
    this.still = name;
    if (now)
      this.clips.forEach((a, n) => {
        if (!/^(blink|ear_|meow)/.test(n)) a.weight = n === name ? 1 : 0;
      });
  }
  once(name: "meow" | "blink" | "ear_l" | "ear_r") {
    const a = this.clips.get(name);
    if (!a) return;
    a.reset();
    a.setLoop(LoopOnce, 1);
    a.play();
  }
  /** Front paws rest here while she is in the bag, left and right: points on its edge, in the frame of the opening. */
  edge: [Vector3, Vector3] | null = null;
  private rest: { at: Vector3; q: Quaternion }[] = [];
  private lean(w: number) {
    const nest = this.root.parent;
    if (!nest || !this.edge) return;
    const bone = (n: string) => this.cat.getObjectByName(n)!;
    nest.updateWorldMatrix(true, false);
    nest.getWorldQuaternion(this.r);
    for (const [i, s] of ["l", "r"].entries()) {
      const hand = bone(`hand_${s}`),
        toes = bone(`toes_f_${s}`);
      hand.updateWorldMatrix(true, true);
      const h = new Vector3().setFromMatrixPosition(hand.matrixWorld);
      // learnt once: the paw as the clip holds it, moved until its toes are on the edge
      if (!this.rest[i]) {
        const back = new Matrix4().copy(nest.matrixWorld).invert(),
          at = h.clone().applyMatrix4(back),
          t = new Vector3().setFromMatrixPosition(toes.matrixWorld).applyMatrix4(back);
        this.rest[i] = {
          at: at.add(this.edge[i]).sub(t),
          q: hand.getWorldQuaternion(new Quaternion()).premultiply(this.r.clone().invert()),
        };
      }
      const r = this.rest[i];
      reach(
        bone(`upperarm_${s}`),
        bone(`forearm_${s}`),
        hand,
        h.lerp(new Vector3().copy(r.at).applyMatrix4(nest.matrixWorld), w),
        this.p.copy(this.r).multiply(r.q),
      );
    }
  }
  /** Seen once, still and looking ahead: the skin of the pose in the bag. */
  private learn() {
    const was = [this.yaw, this.pitch, this.roll, this.you, this.out];
    this.yaw = this.pitch = this.roll = this.you = 0;
    this.out = 1;
    this.pace(0, 0);
    this.cat.updateMatrixWorld(true);
    this.skin.learn();
    [this.yaw, this.pitch, this.roll, this.you, this.out] = was;
  }
  /** What she steps on where it is not flat, in world space: height of the ground under a point. Nothing on a street. */
  ground: ((x: number, z: number) => number) | null = null;
  private soles = [0, 0, 0, 0];
  /** Every paw that carries weight goes down to what is under it, and the others go over it. */
  private tread(dt: number) {
    const g = this.ground;
    if (!g) {
      this.soles.fill(NaN);
      return;
    }
    const base = this.root.getWorldPosition(WAS).y,
      sn = Math.sin(this.root.rotation.y) * 0.05,
      cs = Math.cos(this.root.rotation.y) * 0.05;
    for (const [i, [a, b, c, d, high, sole]] of LEGS.entries()) {
      const [upper, lower, end, toes] = [a, b, c, d].map((n) => this.cat.getObjectByName(n)!);
      toes.updateWorldMatrix(true, false);
      const t = TIP.setFromMatrixPosition(toes.matrixWorld),
        lift = Math.max(0, t.y - base - high * SIZE),
        /* a paw is four centimetres long: on the edge of something it stands on the higher side */ under =
          lift > 0.004
            ? Math.max(g(t.x, t.z), g(t.x + sn, t.z + cs))
            : Math.max(g(t.x, t.z), g(t.x + sn * 0.36, t.z + cs * 0.36), g(t.x - sn * 0.36, t.z - cs * 0.36)),
        was = this.soles[i];
      const floor = (this.soles[i] = Number.isNaN(was) ? under : damp(was, under, 45, dt));
      reach(
        upper,
        lower,
        end,
        WRIST.setFromMatrixPosition(end.matrixWorld).setY(end.matrixWorld.elements[13] + floor + sole * SIZE + lift - t.y),
        end.getWorldQuaternion(HELD),
      );
    }
  }
  /** Radians away from where her body points. */
  look(yaw: number, pitch: number, roll: number) {
    this.yaw = yaw;
    this.pitch = pitch;
    this.roll = roll;
  }
  /** Colour of the undercoat, for a cat with another coat. */
  tint(r: number, g: number, b: number) {
    (this.fur.uniforms.root.value as any).setRGB(r, g, b);
  }
  /** How much of the lamps he gets, and of what comes through the tips when they are behind him. */
  glow(k: number) {
    this.fur.uniforms.backlight.value = k;
    this.fur.uniforms.sun.value.setScalar(k);
  }
  /** Somebody gave her the light of a room (`bathe`): she is inside one. */
  get housed() {
    return !!this.fur.coat.userData.soft;
  }
  /** 1 in the open, less in a room: how much of the sun goes through her coat, and how much of what surrounds the street she sees. */
  through(k: number, edge = 1) {
    this.fur.uniforms.open.value = k;
    this.fur.uniforms.backlight.value = k * edge;
    const s = this.fur.coat.userData.soft;
    if (k < 1 && s) calm(s);
    if (this.collar) ((this.collar.strap.material as any).userData.look as { specular: number }).specular = k < 1 ? 0 : 0.3;
  }
  /** An eye that knows her sees the same cat everywhere: it takes back most of what an orange sun does to her, and finds her in the shade,
   *  where a black coat on a black piano is a hole. `sun`: its colour. `sky`: how much more of the light around her fur gets.
   *  `much`: how far the eye forgives the sun its colour. `gain`: hair gives back a tenth of what cloth does when the light comes from behind whoever looks. On a street nobody can tell; in a room with
   *  stripes on every wall and on his back she was the one thing without them. */
  known(sun: Color, sky: number, much = 0.78, gain = 1) {
    const l = 0.2126 * sun.r + 0.7152 * sun.g + 0.0722 * sun.b || 1,
      u = this.fur.uniforms,
      k = (v: number) => Math.min(2.8, Math.max(0.45, (Math.max(v, 1e-3) / l) ** -much)),
      c = u.sun.value.setRGB(k(sun.r), k(sun.g), k(sun.b));
    c.multiplyScalar(gain / ((0.2126 * c.r * sun.r) / l + (0.7152 * c.g * sun.g) / l + (0.0722 * c.b * sun.b) / l));
    u.sky.value.setRGB(1.1 * sky, sky, 0.86 * sky);
  }
  /** The bulb of the room she is in, or none. */
  bulb(at: Vector3 | null, colour?: Color, k = 1) {
    const u = this.fur.uniforms;
    if (at && colour) {
      u.lamp.value.copy(at);
      u.bulb.value.copy(colour).multiplyScalar(k);
    } else u.bulb.value.setRGB(0, 0, 0);
  }
  /** How much of the soft light a pale floor sends back up to her belly, and how brown her stripes are at the least. */
  floor(k: number, tan = 1, bold = 0) {
    const u = this.fur.uniforms;
    u.below.value = k;
    u.tan.value = tan;
    u.bold.value = bold;
  }
  /** 0 in full sun, 1 in the dark. */
  pupil(v: number) {
    this.eye.pupil = v;
    if (this.lids) this.lids.weight = 0.36 - 0.24 * v;
  }
  /** Air against the coat, in world space. */
  air(x: number, y: number, z: number, dt: number) {
    this.wind.set(damp(this.wind.x, x, 6, dt), damp(this.wind.y, y, 6, dt), damp(this.wind.z, z, 6, dt));
    this.fur.uniforms.push.value.copy(this.wind);
  }

  /** She looks where the next thing is, and then back at you: a head turned away for minutes is only fur. */
  private attend(dt: number, bag: number) {
    const elsewhere = Math.abs(this.yaw) > 0.5;
    this.heed -= dt;
    if (!elsewhere) this.heed = Math.min(this.heed, 0.4);
    if (this.heed < -3.4) this.heed = 1.5;
    this.you = damp(this.you, bag > 0.5 && elsewhere && this.heed < 0 ? 1 : 0, 6.5, dt);
    return this.you;
  }

  update(dt: number, pace: number) {
    if (!this.skin.ready && this.edge && (this.clips.get("backpack")?.weight ?? 0) > 0.99) this.learn();
    this.pace(dt, pace);
  }
  private pace(dt: number, pace: number) {
    pace /= SIZE;
    const w = smooth(0.05, 0.3, pace),
      run = smooth(1.5, 2.2, pace),
      trot = smooth(0.5, 0.8, pace) * (1 - run),
      want: Record<string, number> = { walk: w * (1 - trot - run), trot: w * trot, run: w * run, [this.still]: 1 - w };
    this.clips.forEach((a, n) => {
      if (/^(blink|ear_|meow)/.test(n)) return;
      a.weight = damp(a.weight, want[n] ?? 0, 9, dt);
      a.timeScale = n in GAITS ? Math.max(0.4, pace / GAITS[n as keyof typeof GAITS]) : 1;
    });
    if ((this.blink -= dt) < 0) {
      this.once("blink");
      this.blink = 2 + Math.random() * 5;
    }
    if ((this.twitch -= dt) < 0) {
      this.once(Math.random() < 0.5 ? "ear_l" : "ear_r");
      this.twitch = 2.5 + Math.random() * 7;
    }
    for (const [b, , q] of this.chain) b.quaternion.copy(q);
    for (const [b, q] of this.trunk) b.quaternion.copy(q);
    this.mixer.update(dt);
    for (const [b, , q] of this.chain) q.copy(b.quaternion);
    for (const [b, q] of this.trunk) q.copy(b.quaternion);
    const bag = this.clips.get("backpack")?.weight ?? 0,
      you = this.attend(dt, bag),
      out = (this.out = damp(this.out, bag > 0.6 ? 1 : 0, 5, dt)),
      tilt = PEEK.lean * out;
    this.cat.position.set(PEEK.side * out, PEEK.up * out, PEEK.back * out);
    // the head turns in the frame of the body, shared by neck and skull
    this.cat.updateWorldMatrix(true, false);
    this.cat.getWorldQuaternion(this.r);
    if (out > 0.002) {
      this.z.set(0, 0, 1).applyQuaternion(this.r);
      for (const [b] of this.trunk) {
        b.updateWorldMatrix(true, false);
        turn(b, this.q.setFromAxisAngle(this.z, -tilt / 4));
      }
    }
    const yaw = this.yaw * (1 - 0.86 * you) - 0.05 * you,
      pitch = this.pitch * (1 - you) + 0.04 * you,
      roll = this.roll + tilt * 0.62;
    for (const [b, k] of this.chain) {
      if (!b?.parent) continue;
      b.parent.updateWorldMatrix(true, false);
      b.parent.getWorldQuaternion(this.p).premultiply(this.q.copy(this.r).invert()); // parent as seen from the body
      const inv = PI.copy(this.p).invert();
      this.q
        .setFromAxisAngle(UP, yaw * k)
        .multiply(TMP.setFromAxisAngle(SIDE, -pitch * k))
        .multiply(TMP.setFromAxisAngle(AHEAD, roll * k));
      b.quaternion.premultiply(this.p).premultiply(this.q).premultiply(inv);
      b.updateMatrixWorld(true);
    }
    if (this.whiskers) this.whiskers.visible = this.far < WHISKERS;
    // a centimetre of coat is eight pixels from the saddle: more copies than that are painted on top of each other
    const coat = this.fur.coat,
      layers = clamp(Math.round(20 / this.far), Math.min(3, this.shells), this.shells);
    if (coat.count !== layers + 1) {
      coat.count = layers + 1;
      (coat.material as any).userData.look.layers = layers;
    }
    const held = bag > 0.6 ? smooth(0.6, 0.98, bag) : 0;
    if (held) this.lean(held);
    else this.tread(dt);
    this.skin.wear(held);
    this.fur.uniforms.stone.value = this.housed && bag < 0.5 ? this.root.getWorldPosition(WAS).y : -1e3;
    this.collar?.lay();
    this.stood.rest(this.housed ? (this.clips.get("idle")?.weight ?? 0) * (1 - bag) : 0);
    this.under.rest(this.root.parent && held === 0 ? (this.clips.get("sit")?.weight ?? 0) * (1 - bag) : 0);
  }
}
const PI = new Quaternion(),
  TMP = new Quaternion(),
  HELD = new Quaternion(),
  WAS = new Vector3(),
  TIP = new Vector3(),
  WRIST = new Vector3();
