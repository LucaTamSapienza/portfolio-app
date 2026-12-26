// The ride: one loop that joins hands, wheels, places and the little scenes.
import { Color, Quaternion, Vector3, type Vector4 } from "three/webgpu";
import { CameraRig } from "./actors/camera.ts";
import { Director } from "./actors/director.ts";
import { gentle } from "./core/gentle.ts";
import { enrol, enrolLater } from "./actors/cast.ts";
import { ActorLight, above, facing, type SoftLight } from "./actors/lit.ts";
import { Rider } from "./actors/rider.ts";
import { Assets } from "./core/assets.ts";
import { Instinct, type Oncoming } from "./actors/instinct.ts";
import { carry } from "./core/grain.ts";
import { Autopilot, type Controls } from "./actors/scooter.ts";
import { bulbs } from "./core/bulbs.ts";
import { Clock } from "./core/clock.ts";
import { Contact } from "./world/contact.ts";
import { Input } from "./core/input.ts";
import { clamp, damp, lerp, smooth, wrap } from "./core/math.ts";
import { crew } from "./core/crew.ts";
import { samples, weather } from "./core/matter.ts";
import { pack } from "./core/pack.ts";
import { DECODER } from "./core/textures.ts";
import { likelyTier } from "./core/quality.ts";
import { Stage } from "./core/stage.ts";
import { Rain } from "./fx/rain.ts";
import { Sound } from "./sound/sound.ts";
import { dress } from "./world/dress.ts";
import { Air } from "./world/hours.ts";
import { Journey } from "./world/journey.ts";
import { StreetKit } from "./world/materials.ts";
import { jumped } from "./world/penumbra.ts";
import type { Place, PlaceName } from "./world/place.ts";
import { Mirror } from "./world/mirror.ts";
import { aim } from "./world/streaks.ts";
import { Surround } from "./world/surround.ts";
import { TunnelKit } from "./world/tunnel/kit.ts";
import { Hud } from "./ui/hud.ts";

/** How much of the veil the words at the top need over a sky this bright: enough for five to one, and next to nothing at night, where one lit window is all it takes.
 *  The brightness on screen is the upper edge of what `node tools/eyes/thumb.mjs gauge` measured in the five places. */
const veilFor = (light: number) => {
  const x = Math.log2(Math.max(light, 1e-4)),
    shown = Math.min(0.3 + (x + 4.7) * 0.137, 0.72 + (x + 1.6) * 0.024);
  const veil = clamp((shown - 0.41) / (shown - 0.055) / 0.7, 0, 1);
  return Math.max(veil, Math.min(0.73, 0.2 + veil * 0.9));
};
/** He stops where he rides. */
const ALONG: [number, number] = [0, 19];
/** What the bars are told when a finger leaves the glass. */
const LET_GO: Controls = { throttle: -0.26, steer: 0, brake: false, soft: true };
/** Seconds in front of a door before he goes in by himself, and at the very start before he leaves by himself. */
const PATIENCE = 5,
  IDLE = 6;
/** Somewhere you can stop and do something. `s` is its distance along the route. */
export interface Spot {
  id: string;
  x: number;
  z: number;
  r: number;
  s: number;
  label: string;
  act: () => void | Promise<void>;
  done?: boolean;
  walk?: boolean;
  quiet?: boolean;
  /** Somewhere on the web, opened without stopping the ride. */ link?: string;
  /** The very thing these words are about: a point of light shows it, as long as it can be seen. */ on?: () => About;
  /** It stands beside the road: whoever slows down here gets to see it. */ aside?: boolean;
  /** And what it is about is upstairs: radians the eye looks up while he waits. */ high?: number;
  /** The day ends here: if nobody says anything he does it by himself. */ last?: boolean;
  /** He was here, and went on. */ passed?: boolean;
  /** How far beside his lane he stops and in how many metres he gets there, once it has been looked at. */ berth?: [number, number];
}
export interface About {
  x: number;
  y: number;
  z: number;
}
export interface Play {
  spots: Spot[];
  update?(dt: number): void;
  dispose?(): void;
  compass?: () => { x: number; y: number; z: number } | null;
}
export type PlayMaker = (g: Game, p: Place) => Play;

export class Game {
  readonly stage: Stage;
  readonly input: Input;
  readonly hud = new Hud();
  readonly clock = new Clock();
  readonly rig = new CameraRig();
  readonly director = new Director();
  readonly rider = new Rider();
  readonly pilot = new Autopilot();
  readonly hands = new Instinct();
  readonly sound = new Sound();
  readonly contact = new Contact();
  assets!: Assets;
  surround!: Surround;
  mirror: Mirror | null = null;
  light!: ActorLight;
  kit!: StreetKit;
  tunnels!: TunnelKit;
  /** What shines into each tunnel from outside. */
  private mouths: { x: number; z: number; light: Color; /** What falls on the road there. */ floor: Color }[] = [];
  /** Baked light of the place, once it has some. */
  soft: SoftLight | null = null;
  rainfall!: Rain;
  /** 0 dry, 1 pouring. The places decide. */
  rain = 0;
  air!: Air;
  journey!: Journey;
  /** Riding by itself: a tap starts and stops it. */
  auto = false;
  /** A little scene is on: hands off the bars. */
  scene: string | null = null;
  /** Who was riding last: after a scene the ride goes on the same way. */
  private alone = false;
  /** Asked for from far away: he goes there, stops, and does it. */
  private bound: Spot | null = null;
  private agreed = false;
  /** Seconds in which a hasty second tap means nothing. */ private hasty = 0;
  /** Seconds without moving, and whether anybody has moved yet. */
  private still = 0;
  private gone = false;
  private sky: [number, number] = [0.6, 0.6];
  plays: Partial<Record<PlaceName, PlayMaker[]>> = {};
  playing: Play[] = [];
  ride = { s: 0, time: 0, far: 0 };
  private last = 0;
  started = false;
  private stuck = 0;
  private focus = new Vector3();
  private eye = new Vector3();
  private back = new Vector3();
  private gaze = new Vector3();
  private near: Spot | null = null;
  private paused = false;
  /** Frames are asked for one by one: films. */
  manual = false;
  readonly times: number[] = [];
  /** For the test driver: what was asked for, and when. */
  readonly pack = pack;
  /** Whoever comes the other way right now. */
  coming: Oncoming[] = [];

  constructor(canvas: HTMLCanvasElement) {
    this.stage = new Stage(canvas);
    this.input = new Input(canvas);
  }

  async start(place: PlaceName = "borgata", marker = "spawn") {
    const { stage, rig, rider, hud } = this;
    let full = 0;
    crew.hire();
    const bar = (k: number) => hud.progress((full = Math.max(full, k)));
    if (place !== "borgata") hud.still(place);
    pack.onArrival = (k) => bar(0.04 + k * 0.46);
    pack.small = likelyTier().lod === 1;
    pack.hold(`${DECODER}basis_transcoder.js`, `${DECODER}basis_transcoder.wasm`);
    pack.ahead(place);
    await stage.init(rig.camera);
    pack.small = stage.tier.lod === 1;
    bar(0.06);
    this.assets = new Assets(stage.renderer);
    this.surround = new Surround(stage, stage.tier.cube, stage.tier.cubeRest);
    this.air = new Air(stage);
    this.air.join(stage.scene);
    this.light = new ActorLight(this.surround, [this.air.sun, ...this.air.lamps]);
    stage.aheadOfAll();
    stage.ahead(samples());
    this.kit = new StreetKit(this.assets.ktx2, `${this.assets.base}tex/`, stage.tier.aniso);
    this.kit.contact = this.contact.node;
    this.kit.sun.value = this.air.toSun;
    if (stage.tier.reflect) this.kit.mirror = this.mirror = new Mirror(stage, stage.tier.reflect);
    await Promise.all([enrol(this).then(() => stage.ahead(rider.root)), this.kit.stock("asphalt", "concrete", "plaster_old")]);
    this.tunnels = new TunnelKit(this.kit, [this.air.sun, this.air.beam], this.air.haze);
    this.journey = new Journey(stage, this.air, this.tunnels);
    stage.scene.add(rider.root);
    this.rainfall = new Rain(stage);
    this.rainfall.join();
    stage.onThrift = (n) => {
      this.surround.rest = Math.max(this.surround.rest, n * 2);
      if (this.mirror) this.mirror.scale = Math.min(this.mirror.scale, 0.5 / n);
    };
    const j = this.journey;
    j.dress = (p) => dress(this, p);
    j.onSoon = (n) => pack.ahead(n);
    j.ready = (p) => (this.started ? stage.compile(p.root) : undefined);
    j.onLeave = () => {
      this.playing.forEach((p) => p.dispose?.());
      this.playing = [];
      this.near = null;
      this.hud.hint(null);
      this.sound.leave(j.passage?.to);
    };
    j.onEnter = (p) => {
      this.sound.enter(p.name, p.plan);
      this.playing = (this.plays[p.name] ?? []).map((f) => f(this, p));
      this.ride.s = 0;
      this.pilot.reset();
      this.rain = 0;
      const l = p.level;
      this.light.extra = p.lamps;
      bulbs.list = p.bulbs;
      this.soft = l ? { info: l.info.probes, data: l.probes.map.image.data as Uint32Array } : null;
      const h = this.air.hour;
      this.rig.side = h.side ?? -1;
      this.mouths = Object.values(p.mouths).map(({ portal: m }) => {
        const dx = -Math.sin(m.yaw),
          dz = -Math.cos(m.yaw);
        const light = this.soft
          ? facing(this.soft, m.x + dx * 6, m.z + dz * 6, dx, dz)
          : new Color(h.horizon[0], h.horizon[1], h.horizon[2]).multiplyScalar(0.6);
        return { x: m.x, z: m.z, light, floor: this.soft ? above(this.soft, m.x + dx * 3, m.z + dz * 3) : light };
      });
    };
    await j.cut(place, marker, rider.bike);
    rig.snap(rider.subject());
    bar(0.5);
    pack.onArrival = null;
    addEventListener("resize", () => stage.resize());
    document.addEventListener("visibilitychange", () => this.rest(this.resting));
    this.wire();
    this.pose(1 / 60);
    await this.warm();
    enrolLater(this);
    this.started = true;
    this.input.quiet = 0;
    stage.renderer.setAnimationLoop((t: number) => this.frame(t));
    let n = 0;
    const seen = () => {
      if (++n < 3) requestAnimationFrame(seen);
      else {
        hud.still(null);
        pack.start();
        crew.dismiss();
      }
    };
    requestAnimationFrame(seen);
  }
  private resting = false;
  /** Nobody is looking at the ride: another tab, or the page of words over it. */
  rest(on: boolean) {
    this.resting = on;
    this.paused = on || document.hidden;
    this.last = 0;
    this.input.deaf = on;
    this.sound.hush(this.paused);
  }
  /** Shaders are compiled before anybody sees the first frame. */
  async warm() {
    const s = this.stage,
      all = () => {
        this.reflect(true);
        s.render();
      },
      one = () => {
        this.reflect();
        s.render();
      };
    try {
      await s.caughtUp();
      await s.compile(s.scene, (k) => this.hud.progress(0.5 + k * 0.4), true);
      s.meter.blind = true;
      await s.rehearse(all);
      this.hud.progress(0.95);
      this.air.shadow.refresh();
      this.air.shadow.follow(this.focus);
      all();
      // sixty frames a second leave sixteen milliseconds: whoever cannot make it starts with a softer picture instead of a slow one, and phones stay well inside
      const ms = await s.measure(one);
      if (ms) s.sharpness(s.governor.begin(ms));
      console.debug(`${s.tier.name}: ${ms.toFixed(1)} ms`);
    } catch (e) {
      console.warn("warm:", e); /* the first frame will do it */
    } finally {
      s.meter.blind = false;
    }
  }

  /** What was asked for from the road: the scooter goes there and stops by itself, whatever is still pressed. */
  private act = () => {
    const s = this.near;
    if (!s || this.scene) return;
    if (!s.link && !this.reached(s)) {
      this.bound = s;
      this.auto = this.led = true;
      this.hasty = 1.2;
      return;
    }
    this.buzz(12);
    if (s.link) {
      s.done = true;
      window.open(s.link, "_blank", "noopener");
      return;
    }
    void this.perform(s);
  };
  /** Close and slow enough to get off here. */
  private reached(s: Spot, slack = 0) {
    const b = this.rider.bike,
      r = this.rider;
    return r.mode !== "ride" || (Math.abs(b.speed) < 3.2 && Math.hypot(s.x - b.x, s.z - b.z) < s.r + slack);
  }
  /** A phone answers in the hand, where it can. */
  buzz(ms: number) {
    if (this.input.touch)
      try {
        navigator.vibrate?.(ms);
      } catch {
        /* no motor */
      }
  }
  /** He rides, or whoever is looking does. */
  private swap = () => {
    if (this.scene) return;
    if (this.bound && this.auto && (this.hasty > 0 || Math.abs(this.rider.bike.speed) < 0.6)) return;
    if (this.rider.mode === "walk") {
      this.rider.board(() => {
        this.auto = this.alone = true;
      });
      return;
    }
    this.bound = null;
    if (!this.auto) for (const s of [this.near, this.stop()]) if (s && this.reached(s)) s.passed = true;
    this.auto = this.alone = !this.auto;
    this.handed = !this.auto;
    this.rider.bike.engineOn = true;
  };
  /** Whoever lets him ride and only looks on is not left in front of a door: after a while he says yes by himself. Not a single touch, and the day goes from the first street to the last wall like a film. */
  private wait(dt: number) {
    const free = !this.auto && !this.scene && this.rider.mode === "ride" && !this.journey.passage,
      s = free && this.alone ? this.stop() : null;
    this.patience = s && s.r > 0 && this.reached(s) && !this.input.dragging ? this.patience + dt : 0;
    this.hud.soon(s === this.near ? clamp(this.patience / PATIENCE, 0, 1) : 0);
    if (s && this.patience > PATIENCE) {
      this.patience = 0;
      void this.perform(s);
    }
    // even the very first metre: he has had his helmet on for long enough
    if (this.from < 0) this.from = this.ride.s;
    if (free && !this.gone && this.input.quiet > IDLE && Math.abs(this.ride.s - this.from) < 0.5) {
      this.auto = this.alone = true;
      this.rider.bike.engineOn = true;
    }
  }
  private patience = 0;
  /** Where the ride began. */ private from = -1;
  /** Keys held since before he was told where to go do not count as taking the bars back. */ private led = false;
  /** The bars have just been left to whoever is looking, who has not touched a key yet: this is when he wants to know which ones. */
  private handed = false;
  /** What the page around the picture has to know. */
  private page(dt: number) {
    const b = this.rider.bike,
      i = this.input,
      v = Math.abs(b.speed),
      riding = this.rider.mode === "ride",
      quiet = v < 0.4 && !this.auto && !this.scene && !i.soft;
    this.still = quiet ? this.still + dt : 0;
    if (!quiet && !this.scene) this.gone = true;
    const [l, r] = this.stage.meter.corners,
      e = this.stage.look.exposure.value as number,
      waits = !this.gone || this.still > 1.5 || this.handed,
      free = riding && !this.scene && (!i.touch || ((waits || this.auto) && !this.near));
    this.hud.state(
      {
        away: !!this.scene || (this.gone && this.still < 2.5),
        auto: this.auto,
        lost: free && waits,
        free,
        sound: this.sound.live,
        there: this.there,
        sky: [(this.sky[0] = damp(this.sky[0], veilFor(l * e), 1.5, dt)), (this.sky[1] = damp(this.sky[1], veilFor(r * e), 1.5, dt))],
      },
      i,
    );
  }
  /** A scene that borrowed the hint gives it back. */
  rewire() {
    this.hud.onAct = this.act;
  }
  private wire() {
    const i = this.input,
      h = this.hud;
    const act = this.act;
    i.on("act", act);
    h.onAct = act;
    h.onAuto = () => {
      i.awaken();
      this.swap();
    };
    i.on("tap", () => {
      if (this.scene) return;
      if (this.near && i.touch && !this.near.link && this.reached(this.near)) {
        act();
        return;
      }
      this.swap();
    });
    i.on("grip", () => this.buzz(8));
    i.on("key", (c: string) => {
      if (/^(Arrow|Space|Key[WASD]$)/.test(c)) this.led = false;
    });
    i.on("foot", () => {
      if (this.scene) return;
      const r = this.rider;
      if (r.mode === "ride" && Math.abs(r.bike.speed) < 4) {
        this.auto = false;
        r.dismount(this.journey.world);
      } else if (r.mode === "walk" && r.toBike < 4) r.board();
    });
    i.on("awake", () => void this.sound.start());
    // a finger that lands is not a gesture for Safari, one that leaves is: sound asks again until it is let in
    i.on("up", () => {
      if (this.sound.ctx && this.sound.on && !this.sound.live && !this.paused) this.sound.hush(false);
    });
    i.on("horn", () => this.sound.horn());
    i.on("reset", () => this.rescue());
    i.on("colosseum", () => this.toWork());
    i.on("back", () => {
      if (this.scene && this.scene !== "jump" && this.scene !== "lost" && !this.listens) this.haste = true;
    });
  }
  async perform(s: Spot) {
    this.near = null;
    this.hud.hint(null);
    this.scene = s.id;
    this.haste = false;
    this.bound = null;
    const was = this.alone;
    this.auto = false;
    if (!was)
      void this.clock.wait(1.4).then(() => {
        if (this.scene === s.id && !this.listens && !s.last) /* on the last wall the way out is one more ride */ this.hud.leave(this.quit);
      });
    try {
      await s.act();
    } finally {
      this.scene = null;
      this.haste = false;
      this.hud.leave(null);
      s.done = true;
      this.rig.play(null, 1.4);
      if (was) this.auto = true;
    }
  }
  /** Somebody asked for the way out before the scene could hear it: the rest of it runs three times as fast, and waits for him no more. */
  haste = false;
  private listens = false;
  private unhear = () => {};
  private quit = () => this.input.emit("back");
  /** Where a scene stops for whoever is there, until he has had enough. `hold` is given the way to say that it is over and returns how to tidy up; a scene that `stays` has something to show before it can be left.
   *  If the ride goes somewhere else meanwhile it tidies up all the same, and nothing after this line ever happens. */
  enough(hold?: (end: () => void) => void | (() => void), stays = false) {
    return new Promise<void>((d) => {
      let after: void | (() => void);
      const drop = () => {
          this.listens = false;
          this.unhear = () => {};
          off();
          after?.();
          this.rewire();
          this.hud.leave(null);
        },
        end = () => {
          if (this.unhear === drop) {
            drop();
            d();
          }
        },
        off = this.input.on("back", end);
      this.unhear = drop;
      this.listens = true;
      this.hud.leave(this.quit);
      after = hold?.(end);
      if (stays) this.haste = false;
      else if (this.haste) end();
    });
  }
  /** Back on the road, facing the right way. */
  rescue() {
    const w = this.journey.world,
      b = this.rider.bike,
      p = w.route.project(b.x, b.z),
      a = w.route.at(p.s);
    if (this.rider.mode === "walk") this.rider.mount();
    b.place(a.x, a.z, a.yaw, w.ground);
    b.engineOn = true;
    this.stuck = 0;
    this.rig.snap(this.rider.subject());
  }
  /** Behind the last house there is only grass: he goes back before anybody finds out. */
  private async lost() {
    if (this.scene) return;
    this.scene = "lost";
    await this.fade(true, 0.3);
    this.rescue();
    this.scene = null;
    await this.fade(false, 0.5);
    this.hud.say("Rome is the other way.");
  }
  /** In front of the Colosseum already. */
  get there() {
    return !this.journey.passage && this.journey.place?.name === "colosseo";
  }
  /** Whoever is in a hurry goes straight to the work, and whoever is there already gets it as a list. */
  toWork = () => {
    if (this.there) this.onList?.();
    else void this.jump("colosseo");
  };
  onList: (() => void) | null = null;
  async jump(name: PlaceName, marker = "spawn") {
    if (this.scene === "jump") return;
    this.clock.clear();
    this.unhear();
    this.haste = false;
    this.hud.leave(null);
    this.bound = null;
    this.scene = "jump";
    this.rig.play(null, 0.01);
    this.hud.hush();
    this.hud.progress(0.05);
    this.hud.still(name, "On my way");
    await this.clock.wait(0.35);
    this.rider.mount();
    this.auto = false;
    await this.journey.cut(name, marker, this.rider.bike);
    this.rider.seat();
    this.rider.bike.engineOn = true;
    this.rig.play(null, 0.01);
    this.rig.snap(this.rider.subject());
    this.pose(1 / 60);
    this.reflect(true);
    // wherever he lands it is the first metre again: if nobody touches anything, the scooter leaves by itself
    this.gone = false;
    this.from = -1;
    this.still = 0;
    this.scene = null;
    await this.clock.wait(0.15);
    this.hud.still(null);
  }

  frame(now: number) {
    if (this.paused || !this.started || this.manual) return;
    const ms = this.last ? now - this.last : 16.7;
    this.last = now;
    const dt = clamp(ms / 1000, 0.001, 0.05);
    this.times.push(ms);
    if (this.times.length > 1200) this.times.shift();
    this.input.update();
    this.pass(dt);
    this.stage.govern(ms, dt);
    this.shutter(dt);
    this.reflect();
    this.stage.render();
  }
  /** One frame of a film: whatever moves inside the shaders keeps the time of the film, not the time of the wall. */
  tick(dt: number) {
    this.stage.beat(dt);
    this.input.update();
    this.pass(dt);
    this.shutter(dt);
    this.reflect();
    this.stage.render();
  }
  /** Open for a hundred-and-twentieth of a second, however long a frame lasts. */
  private shutter(dt: number) {
    // between the last frame of a take and the first of the next the shutter is closed: a cut is not a very fast pan
    const c = this.rig.camera,
      cut = c.position.distanceTo(this.stood) > Math.max(1.5, 45 * dt) || c.quaternion.angleTo(this.faced) > 0.3 + 6 * dt;
    const open = cut || gentle ? 0 : clamp(1 / 120 / dt, 0.15, 0.9) * this.rig.shutter;
    carry.value.copy(c.position).sub(this.stood).multiplyScalar(open);
    this.stood.copy(c.position);
    this.faced.copy(c.quaternion);
    this.stage.look.shutter.value = open;
    this.stage.linger(dt, cut);
    jumped(cut);
  }
  private stood = new Vector3();
  private faced = new Quaternion();
  /** The surroundings, as paint and puddles see them. */
  private reflect(all = false) {
    this.air.shine(true);
    this.shown(all);
    this.air.shine(false);
  }
  private shown(all: boolean) {
    const s = this.rider.subject(),
      c = this.rig.camera,
      m = this.mirror;
    this.eye.set(s.x, s.y + 0.75, s.z);
    if (all) this.surround.all(this.eye);
    else this.surround.update(this.eye, !!this.journey.passage);
    if (!m) return;
    const w = this.journey.passage ? null : this.journey.place?.pond,
      pond = w && Math.hypot(c.position.x - w.x, c.position.z - w.z) < w.r ? w : null;
    if (!pond && ((this.kit.wet.value as number) < 0.02 || this.journey.open < 0.3)) {
      m.on.value = 0;
      return;
    }
    m.y = pond ? pond.y : this.journey.world.ground.height(s.x, s.z);
    c.updateMatrixWorld();
    aim(c);
    m.render(c);
  }
  /** Game time without drawing: a whole ride in a few seconds, for tests. */
  async simulate(seconds: number, dt = 1 / 60) {
    for (let t = 0; t < seconds; t += dt) {
      this.input.update();
      this.pass(dt);
      for (let k = 0; k < 6; k++) await null;
    }
  }
  private pass(dt: number) {
    for (let k = this.haste ? 3 : 1; k; k--) this.step(dt);
  }
  /** Down to black and back, in game time. */
  async fade(on: boolean, s = 0.42) {
    this.hud.veil(on, this.haste ? s / 3 : s);
    await this.clock.wait(s);
  }
  /** Puts the ride at a distance along the route, looking `yaw` radians aside: pictures. */
  stand(s: number | null, yaw = 0, far = 1) {
    const w = this.journey.world,
      r = w.route,
      a = r.at(s === null ? this.ride.s : s + (this.journey.place?.open[0] ?? 0)),
      b = this.rider.bike;
    b.place(a.x, a.z, a.yaw, w.ground);
    b.engineOn = true;
    this.ride.s = r.project(b.x, b.z).s;
    this.rig.snap(this.rider.subject());
    this.rig.yawOff = yaw;
    this.rig.bias.dist = far;
    this.stage.meter.reset();
  }
  /** Everything but the drawing, so tests can run faster than the screen. */
  step(dt: number) {
    const n = Math.max(1, Math.ceil(dt * 120)),
      h = dt / n;
    for (let k = 0; k < n; k++) this.drive(h);
    this.hasty -= dt;
    this.input.quiet += dt;
    this.clock.update(dt);
    this.hud.update(dt);
    this.page(dt);
    this.rainfall.set(this.rain * this.journey.open);
    const b = this.rider.bike;
    this.kit.wet.value = Math.max(b.wet, this.air.hour.damp ?? 0);
    this.kit.rain.value = this.rain;
    weather.wet.value = this.kit.wet.value;
    weather.rain.value = this.rain;
    this.kit.skim.value = this.air.hour.skim ?? 0;
    this.sound.ride(b, this.journey.open, this.rain);
    this.sound.hear(this.rig.camera, this.rider, this.journey.world.walls, this.journey.world.ground);
    for (const p of this.playing) this.turn(p, dt);
    this.rider.advance(dt, this.journey.world);
    this.look(dt);
    this.wait(dt);
    this.pose(dt);
  }

  /** Whatever goes wrong with a cat or a book, the ride goes on: the mistake is told aside, once the picture is drawn. */
  private turn(p: Play, dt: number) {
    try {
      p.update?.(dt);
    } catch (e) {
      queueMicrotask(() => {
        throw e;
      });
    }
  }

  private drive(dt: number) {
    const { input: i, rider: r, journey: j } = this,
      b = r.bike,
      w = j.world,
      keys = i.throttle !== 0 || i.steer !== 0 || i.brake;
    i.hands = !this.scene;
    if (!keys || !this.bound) this.led = false;
    if (keys || this.auto) this.handed = false;
    if (keys && !this.scene && !this.led) {
      this.auto = this.alone = false;
      this.bound = null;
      if (r.mode === "ride" && i.throttle) b.engineOn = true;
    }
    let c: Controls = { throttle: 0, steer: 0, brake: false };
    if (r.mode === "ride") {
      if (this.scene) c = { throttle: b.speed > 0.3 ? -0.55 : 0, steer: 0, brake: false };
      else if (this.auto) {
        b.engineOn = true;
        this.pilot.s = this.ride.s;
        const to = this.bound ?? this.stop(),
          left = (to?.s ?? Infinity) - this.ride.s,
          [out, sweep] = to?.aside ? this.berth(to) : ALONG,
          waits =
            out > 2 &&
            left < sweep + 14 &&
            left > sweep - 2 &&
            this.coming.some((o) => {
              const u = (o.x - b.x) * Math.sin(b.yaw) + (o.z - b.z) * Math.cos(b.yaw);
              return u > -3 && u < 36;
            });
        /* a yard across the other lane: whoever comes the other way goes first */ this.pilot.stopAt =
          (to?.s ?? Infinity) - (waits ? sweep : 0);
        this.pilot.berth = waits ? 0 : out;
        this.pilot.sweep = sweep;
        c = this.pilot.drive(b, w.route, dt);
        if (left < 0.8 && Math.abs(b.speed) < 0.2) {
          this.auto = false;
          this.handed = true;
          const s = this.bound;
          this.bound = null;
          if (s && this.reached(s, 6)) void this.perform(s);
        }
      }
      // a finger that lets go slows down, and he keeps to his side of the road
      else if (i.touch && !keys && b.speed > 0.6) c = this.hands.guide(b, LET_GO, w, this.ride.s, dt, this.coming);
      else c = this.hands.guide(b, i, w, this.ride.s, dt, this.coming);
      b.step(dt, c, w.ground, w.walls);
    } else {
      b.step(dt, c, w.ground, w.walls);
      if (r.mode === "walk" && !this.scene && !r.busy) this.onFoot(dt);
    }
    const p = w.route.project(b.x, b.z, this.ride.s > 0 ? this.ride.s : undefined, 45);
    this.ride.s = p.d < 30 ? p.s : w.route.project(b.x, b.z).s;
    this.ride.time += dt;
    const turn = j.update(b);
    if (turn) {
      this.rig.carry(turn.yaw, b.y);
      this.ride.s = j.world.route.project(b.x, b.z).s;
    }
    if (j.dawn && !this.scene) void this.jump("borgata");
    this.stuck = r.mode === "ride" && !this.scene && (this.auto ? c : i).throttle > 0.3 && Math.abs(b.speed) < 0.4 ? this.stuck + dt : 0;
    if (this.stuck > 2.2) this.rescue();
    if (!this.scene && !turn && (j.world.wild?.(r.mode === "walk" ? r.x : b.x, r.mode === "walk" ? r.z : b.z) ?? 0) > 9) void this.lost();
  }
  private onFoot(dt: number) {
    const i = this.input,
      y = this.rig.heading,
      s = Math.sin(y),
      c = Math.cos(y),
      f = i.throttle,
      l = i.steer;
    this.rider.walk(dt, s * f + c * l, c * f - s * l, i.brake, this.journey.world);
    const g = this.gaze;
    this.rider.lead(dt, g.x, g.z, this.journey.world);
  }
  /** Next thing worth stopping for when the scooter rides by itself. */
  private stop() {
    let m: Spot | null = null;
    for (const p of this.playing)
      for (const s of p.spots) if (!s.done && !s.passed && !s.quiet && s.s > this.ride.s - 0.5 && s.s < (m?.s ?? Infinity)) m = s;
    return m;
  }
  /** Room at the kerb in front of a door: as far to the right as he gets without touching what is parked there, on the way in and on the way out. */
  private berth(s: Spot) {
    if (s.berth) return s.berth;
    const { route, walls, ground } = this.journey.world,
      own = route.at(s.s),
      road = ground.surface(own.x, own.z);
    const free = (b: number, sweep: number) => {
      for (let f = -20; f <= 9; f++) {
        const a = route.at(s.s + f),
          o = f < 0 ? Autopilot.pull(b, sweep, -f) : b * smooth(10, 1, f),
          x = a.x + Math.cos(a.yaw) * o,
          z = a.z - Math.sin(a.yaw) * o;
        if (
          walls.hit(x, z, 0.62) ||
          ground.surface(x + Math.cos(a.yaw) * Math.sign(b) * 0.4, z - Math.sin(a.yaw) * Math.sign(b) * 0.4) !== road
        )
          return false;
      }
      return true;
    };
    // a long easy curve if there is one, or a short one round the last car
    let best: [number, number] = [0, 19];
    for (const sweep of [19, 13, 9]) {
      let b = 0;
      while (b > -1.8 && free(b - 0.2, sweep)) b -= 0.2;
      if (b < best[0] - 0.3) best = [b, sweep];
    }
    return (s.berth = best);
  }
  private doubt = 0;
  private sight = false;
  private look(dt: number) {
    const r = this.rider,
      x = r.mode === "ride" ? r.bike.x : r.x,
      z = r.mode === "ride" ? r.bike.z : r.z,
      v = r.mode === "ride" ? Math.abs(r.bike.speed) : 0;
    let best: Spot | null = null,
      bd = Infinity;
    if (!this.scene)
      for (const p of this.playing)
        for (const s of p.spots) {
          const d = Math.hypot(s.x - x, s.z - z);
          if (d < s.r && d < bd && (v < 3.2 || s.link) && !(s.done && (s.quiet || this.input.touch || this.alone) && !s.link)) {
            best = s;
            bd = d;
          }
        }
    // Whoever is on the move hears of the next thing in time to think about it, and does not have to brake: he says yes, and the scooter takes him there.
    // Told only to who was already slow, half of the visitors crossed the whole of Rome without knowing there was anything to do
    if (!this.scene && !best && r.mode === "ride" && !this.journey.passage)
      for (const p of this.playing)
        for (const s of p.spots) {
          const d = s.s - this.ride.s;
          if (
            s.label &&
            s.r > 0 &&
            !s.done &&
            !s.passed &&
            !s.link &&
            d > 2 &&
            d < Math.max(34, 12 + v * 3) * (s.quiet ? 0.6 : 1) &&
            d < bd
          ) {
            best = s;
            bd = d;
          }
        }
    // on the way to what he said yes to, nothing else calls him
    if (this.bound && this.auto && !this.scene) best = this.bound;
    // from afar nobody hears of a door that is still behind a wall: the words come together with the thing
    const o = best?.on?.(),
      c = this.rig.camera;
    this.stage.meter.ask(o ?? null);
    this.doubt = o && this.stage.meter.sees === null ? this.doubt + dt : 0;
    this.sight =
      !!o &&
      (this.stage.meter.sees ??
        (this.doubt > 0.6 &&
          this.journey.world.walls.clear(c.position.x, c.position.z, o.x, o.z) * Math.hypot(o.x - c.position.x, o.z - c.position.z) >
            Math.hypot(o.x - c.position.x, o.z - c.position.z) - 1.5));
    if (best && o && !this.sight && best !== this.near && best !== this.bound && Math.hypot(best.x - x, best.z - z) > best.r) best = null;
    const yes = !!best && best === this.bound;
    if (best !== this.near || yes !== this.agreed) {
      this.near = best;
      this.agreed = yes;
      if (best) this.hud.hint(this.input.touch || yes ? "" : "E", best.label, yes && "yes");
      else if (!this.scene) this.hud.hint(null);
    }
    // the compass: the next thing to do, or the road ahead
    const own = this.playing.map((p) => p.compass?.()).find(Boolean);
    if (own) this.gaze.set(own.x, own.y, own.z);
    else {
      let t: Spot | null = null;
      for (const p of this.playing) for (const s of p.spots) if (!s.done && !s.quiet && s.s > this.ride.s - 12 && (!t || s.s < t.s)) t = s;
      const q = this.journey.world.route.at(this.ride.s + 26);
      if (t && t.s - this.ride.s < 60) this.gaze.set(t.x, r.bike.y + 1.2, t.z);
      else this.gaze.set(q.x, r.bike.y + 1, q.z);
    }
    r.gaze = this.journey.open < 0.5 ? null : this.gaze;
  }
  /** What there is to do is often at one's elbow, out of the picture: while he slows down for it the eye goes round, and finds it. */
  private turnTo() {
    const r = this.rider,
      v = Math.abs(r.bike.speed);
    this.rig.toward = null;
    if (this.scene || r.mode !== "ride" || this.journey.passage || v > 8) return;
    for (const p of this.playing)
      for (const s of p.spots) {
        const d = Math.hypot(s.x - r.bike.x, s.z - r.bike.z);
        if (s.aside && !s.done && s.on && d < s.r + 9) {
          const o = s.on();
          this.rig.toward = { x: o.x, z: o.z, k: smooth(s.r + 9, s.r, d) * smooth(8, 2.5, v), up: s.high };
          return;
        }
      }
  }
  private pose(dt: number) {
    const s = this.rider.subject(),
      j = this.journey,
      w = j.world,
      from = j.place?.open[0] ?? 0,
      alone = this.auto && !this.scene && this.rider.mode === "ride";
    this.rig.riding = !alone;
    this.director.update(
      dt,
      j.passage ? undefined : j.place?.name,
      this.ride.s - from,
      alone && !gentle,
      w.route,
      from,
      w.walls,
      innerWidth < innerHeight,
    );
    this.rig.cine = this.director.look;
    this.turnTo();
    this.rig.update(dt, s, this.input, w.ground, w.walls, innerWidth / innerHeight);
    this.point();
    this.rider.pose(dt, this.rig.camera.position);
    this.touch();
    this.beam();
    this.focus.set(s.x, s.y + 0.6, s.z);
    this.air.shadow.moving = this.rider.mode === "ride" ? 5.6 : 9;
    this.air.update(dt, this.journey.open, this.focus, this.surround.indoors);
    this.light.update(dt, this.soft, s.x, s.z, s.y, this.journey.day, this.journey.lamp);
    this.gloom(s.x, s.z);
    if (!this.journey.passage) for (const f of this.journey.place.watch) f(s.x, s.z);
    this.journey.lights(s.x, this.journey.passage ? 0 : (this.journey.place.tunnel(s.x, s.z)?.mouth.portal.y ?? s.y), s.z);
    const R = this.rainfall;
    R.follow(this.rig.camera.position, dt);
    if (R.mesh.visible && this.rider.cast.drips) {
      const m = this.back;
      this.rider.cast.drips(R.crown.value, m);
      (R.back.value as Vector4).set(m.x, m.y + 0.055, m.z, s.yaw);
    }
  }
  /** Daylight at the nearest mouth, and how much of the air outside is between the eye and the tiles. */
  private gloom(x: number, z: number) {
    const k = this.tunnels.skin,
      u = this.air.u;
    let best = Infinity;
    k.out.value = this.journey.passage ? 0 : this.journey.open;
    if (this.journey.passage) return;
    for (const m of this.mouths) {
      const d = Math.hypot(m.x - x, m.z - z);
      if (d < best) {
        best = d;
        for (const [u, c] of [
          [k.outside, m.light],
          [k.floor, m.floor],
        ] as const)
          u.value.copy(c).multiplyScalar(1 - this.air.cloud * 0.5);
      }
    }
    if (this.soft) {
      k.veil.value.copy(u.haze.value).lerp(u.gold.value, 0.18);
      k.thick.value = u.thick.value;
    } else {
      k.veil.value.copy(u.horizon.value);
      k.thick.value = 1 / u.air.value;
    }
  }
  /** The words stay at the bottom, where the eye finds them every time. On the thing itself, a door, a cat, a name on the wall, there is a point of light while it can be seen. */
  private point() {
    const s = this.scene ? null : this.near,
      o = s?.on?.(),
      c = this.rig.camera;
    let at = o && this.sight ? this.pinned.set(o.x, o.y, o.z).project(c) : null;
    // never on his back
    if (at && this.rider.mode === "ride") {
      const s = this.rider.subject(),
        far = Math.hypot(c.position.x - s.x, c.position.z - s.z),
        top = this.back.set(s.x, s.y + 1.85, s.z).project(c),
        half =
          0.3 /* as wide as his shoulders: a car beside him is not behind him */ /
          (Math.max(far, 0.5) * Math.tan((c.fov * Math.PI) / 360) * c.aspect);
      if (Math.abs(at.x - top.x) < half && at.y < top.y) at = null;
    }
    this.hud.mark(at, s?.id);
  }
  private readonly pinned = new Vector3();
  /** The headlight goes where the bars point. */
  private beam() {
    this.air.beam.set(
      this.rider.bike.engineOn ? this.rider.body.lamp : null,
      5200 * lerp(0.2, this.air.hour.power > 0 ? 0.05 + 0.12 * this.air.cloud : 1, smooth(0.4, 1, this.journey.open)),
    );
  } // under the lamps of a tunnel nobody sees his own
  private readonly shoe = new Vector3();
  /** Whoever stands on the ground hides some sky from it. */
  private touch() {
    const { bike: b, cat, mode } = this.rider,
      c = this.contact;
    c.wheels.set(b.x, b.y, b.z, b.yaw);
    const leap = this.rider.leap;
    if (cat.out)
      c.paws.set(
        cat.x,
        cat.y,
        cat.z,
        cat.yaw,
        !leap ? 1 : leap.up ? smooth(0.35, 0, leap.t) : smooth(0.65, 1, leap.t),
      ); /* a cat in the air leaves no shade where it jumped from */
    else c.paws.off();
    const r = this.rider,
      y = mode === "ride" ? b.y : r.y;
    c.soles.forEach((s, i) => {
      const v = r.cast.sole?.(i as 0 | 1, this.shoe);
      if (!v) return s.off();
      s.set(v.x, y, v.z, mode === "ride" || r.getting === "on" || r.getting === "off" ? b.yaw : r.yaw, smooth(0.2, 0.05, v.y - y));
    });
  }
  /** For the test driver and the curious: where we are, in numbers. */
  get state() {
    const b = this.rider.bike,
      j = this.journey;
    return {
      place: j.passage ? "tunnel" : j.place?.name,
      s: this.ride.s,
      length: j.world.route.length,
      x: b.x,
      y: b.y,
      z: b.z,
      cam: this.rig.camera.position.toArray().map((v) => +v.toFixed(2)),
      speed: b.speed,
      lean: b.lean,
      mode: this.rider.mode,
      scene: this.scene,
      auto: this.auto,
      near: this.near?.id ?? null,
      tier: this.stage.tier.name,
      factor: this.stage.governor.factor,
      webgpu: this.stage.webgpu,
      res: this.stage.resolution,
      calls: this.stage.renderer.info.render.drawCalls,
      tris: this.stage.renderer.info.render.triangles,
      time: this.ride.time,
      light: [this.stage.meter.level, this.stage.look.exposure.value].map((v) => +(v ?? 0).toFixed(3)),
    };
  }
  static ahead(a: { x: number; z: number; yaw: number }, d: number) {
    return { x: a.x + Math.sin(a.yaw) * d, z: a.z + Math.cos(a.yaw) * d };
  }
}
export const near = (a: number, b: number, w: number) => smooth(w, 0, Math.abs(wrap(a - b)));
