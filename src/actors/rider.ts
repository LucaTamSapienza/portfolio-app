// Luca, Lulù and the scooter as one thing to look at, ridden or on foot. Who they are lives in the cast;
// where they are, what they are doing and how they pass from the saddle to the ground lives here.
import { Group, Object3D, Vector3 } from "three/webgpu";
import { approach, clamp, damp, dampAngle, lerp, smooth, wrap } from "../core/math.ts";
import type { World } from "../world/journey.ts";
import { asMoving as moves } from "../world/sun.ts";
import { RESTING, leaning, noBody, type ScooterBody } from "./bodies.ts";
import type { Subject } from "./camera.ts";
import { SYMPHONY, Scooter } from "./scooter.ts";

/** Who is playing the parts. In the saddle the origin of Luca is the scooter's: on the ground, halfway between the wheels. */
export interface Cast {
  luca: Object3D;
  lulu: Object3D;
  /** Where Lulù sits in the backpack, and how far from its origin. */
  nest: Object3D;
  tuck: Vector3;
  /** Height of Lulù's origin when she stands on the ground. */
  lift: number;
  /** Turns Lulù's head: radians to her left, up, and tilted. */
  look(yaw: number, pitch: number, roll: number): void;
  /** The clothes for the saddle or for walking. */
  dress(riding: boolean): void;
  /** Starts getting off or on, and says how long it takes. 0 when there is nothing to show. */
  step(kind: "mount" | "dismount"): number;
  pose(r: Rider, dt: number): void;
  /** One of his clips from a chosen second, for scenes that hold him halfway through a gesture. */
  act?(clip: string, o?: { from?: number; speed?: number }): number;
  /** Fetches what he wears to sit on a wall. */
  lounge?(): Promise<void>;
  /** Where a small ball sits in his right hand, in the world. */
  palms?(out: Vector3): Vector3;
  /** Moves that come in a file of their own, for the one place where he needs them. */
  practise?(file: string): Promise<void>;
  /** Where the rain lands on him: the middle of his helmet, and between his shoulders. */
  drips?(crown: Vector3, back: Vector3): void;
  /** Where the front of his left (0) or right (1) shoe is. */
  sole?(i: 0 | 1, out: Vector3): Vector3;
}
/** Nobody yet: the ride starts when the real ones are here. */
const nobody = (): Cast => {
  const luca = new Group(),
    lulu = new Group(),
    nest = new Group();
  luca.add(nest);
  return { luca, lulu, nest, tuck: new Vector3(), lift: 0, look() {}, dress() {}, step: () => 0, pose() {} };
};
export type Mode = "ride" | "walk" | "still";
/** Where he stands once he is off, from the scooter: to the left, ahead. */
const OFF = [0.56, -0.1] as const;
/** Whoever films follows him: he is what the picture is about, and what smears is the city. Share of the open shutter that sees him, his cat and his scooter move. */
const FOLLOWED = 0.22,
  asMoving = (o: Object3D) => {
    moves(o);
    o.traverse((c) => (c.userData.shutter = FOLLOWED));
  };

export class Rider {
  readonly bike = new Scooter(SYMPHONY);
  readonly root = new Group();
  readonly lean = new Group();
  body: ScooterBody;
  cast: Cast = nobody();
  mode: Mode = "ride";
  /** On foot. */
  x = 0;
  y = 0;
  z = 0;
  yaw = 0;
  pace = 0;
  step = 0;
  private yawR = 0;
  /** What he does instead of walking: sitting on a wall, throwing a ball. */
  doing: string | null = null;
  /** Lulù on the ground, showing the way. */
  cat = {
    x: 0,
    y: 0,
    z: 0,
    yaw: 0,
    pace: 0,
    step: 0,
    out: false,
    sit: 1,
    /** What her paws feel, where it is not flat. */ ground: null as ((x: number, z: number) => number) | null,
  };
  /** She jumps out of the backpack, and back into it. */
  leap: { t: number; up: boolean; from: Vector3; yaw: number } | null = null;
  onLand: (() => void) | null = null;
  private transit: { kind: "off" | "to" | "on"; t: number; dur: number; then?: () => void } | null = null;
  /** What Lulù looks at, in world space. Null means whoever is playing. */
  gaze: Vector3 | null = null;
  private head = { yaw: 0, pitch: 0 };
  private t = 0;
  private glance = 0;
  private who: Vector3 | null = null;
  private v = new Vector3();
  private w = new Vector3();
  constructor() {
    this.body = noBody();
    this.root.add(this.lean);
    this.lean.add(this.body.root);
    this.seat();
    asMoving(this.root);
  }
  /** Hands are busy: he is getting on or off. */
  get busy() {
    return this.transit !== null;
  }
  get getting() {
    return this.transit?.kind ?? null;
  }

  /** Everybody in the saddle, at once. */
  seat() {
    const c = this.cast;
    this.transit = null;
    this.leap = null;
    this.doing = null;
    c.dress(true);
    this.lean.add(c.luca);
    c.luca.position.set(0, 0, 0);
    c.luca.rotation.set(0, 0, 0);
    c.nest.add(c.lulu);
    c.lulu.position.copy(c.tuck);
    c.lulu.rotation.set(0, 0, 0);
    this.cat.out = false;
    asMoving(this.root);
  }
  /** Where scooters come from. */
  garage: Record<string, () => ScooterBody> = {};
  /** Settles when what can wait has arrived. */
  arrived!: () => void;
  readonly later = new Promise<void>((r) => {
    this.arrived = r;
  });
  ride(spec = SYMPHONY) {
    this.lean.remove(this.body.root);
    this.body = this.garage[spec.name]?.() ?? noBody();
    this.lean.add(this.body.root);
    this.bike.spec = spec;
    asMoving(this.root);
  }

  /** Gets off on the left, the way everybody does. With `show` off, or a wall in the way, he is simply there. */
  dismount(world: World, show = true) {
    if (this.mode !== "ride") return 0;
    const b = this.bike,
      s = Math.sin(b.yaw),
      c = Math.cos(b.yaw);
    this.mode = "walk";
    b.vx = b.vz = b.speed = 0;
    let dur = show ? this.cast.step("dismount") : 0;
    const put = (left: number, ahead: number) => {
      this.x = b.x + c * left + s * ahead;
      this.z = b.z - s * left + c * ahead;
      return !world.walls.hit(this.x, this.z, 0.28);
    };
    if (!put(...OFF)) {
      dur = 0;
      if (!put(-0.75, OFF[1])) put(...OFF);
    }
    this.yaw = b.yaw;
    this.pace = 0;
    this.y = world.ground.height(this.x, this.z);
    this.root.parent?.add(this.cast.luca);
    asMoving(this.cast.luca);
    if (dur) this.transit = { kind: "off", t: 0, dur };
    else {
      b.engineOn = false;
      this.cast.dress(false);
      this.drop(true);
    }
    return dur;
  }
  /** Back in the saddle at once: scenes cut to it. */
  mount() {
    if (this.mode === "ride") return;
    this.mode = "ride";
    this.bike.engineOn = true;
    this.seat();
  }
  /** Walks to the scooter and gets on, then calls back. */
  board(then?: () => void) {
    if (this.mode !== "walk" || this.transit) return;
    this.doing = null;
    this.transit = { kind: "to", t: 0, dur: 3, then };
  }
  get toBike() {
    return Math.hypot(this.x - this.bike.x, this.z - this.bike.z);
  }
  /** Lulù out of the backpack, next to him. */
  drop(now: boolean, world?: World) {
    const c = this.cat,
      s = Math.sin(this.yaw),
      k = Math.cos(this.yaw),
      l = this.cast.lulu;
    l.updateWorldMatrix(true, false);
    const from = new Vector3().setFromMatrixPosition(l.matrixWorld);
    Object.assign(c, {
      x: this.x + k * 0.55 + s * 0.35,
      z: this.z - s * 0.55 + k * 0.35,
      y: this.y,
      yaw: this.yaw + 0.5,
      pace: 0,
      sit: 0,
      out: true,
    });
    if (world) c.y = world.ground.height(c.x, c.z);
    this.root.parent?.add(l);
    asMoving(l);
    this.leap = now ? null : { t: 0, up: false, from, yaw: this.yaw + Math.PI };
  }

  /** She jumps down by herself while he waits, and lands at a point. */
  hop(x: number, y: number, z: number, yaw: number) {
    const l = this.cast.lulu;
    l.updateWorldMatrix(true, false);
    const from = new Vector3().setFromMatrixPosition(l.matrixWorld);
    Object.assign(this.cat, { x, y, z, yaw, pace: 0, sit: 0, out: true });
    this.root.parent?.add(l);
    asMoving(l);
    this.leap = { t: 0, up: false, from, yaw: this.facing + Math.PI };
  }
  /** And back into the backpack, from where she is. */
  home() {
    const c = this.cat;
    this.leap = { t: 0, up: true, from: new Vector3(c.x, c.y + this.cast.lift, c.z), yaw: c.yaw };
  }
  /** Where his back is turned to. */
  private get facing() {
    return this.mode === "ride" ? this.bike.yaw : this.yaw;
  }

  /** Everything that takes time on its own: getting off, getting on, jumping. */
  advance(dt: number, world: World) {
    if (this.leap) {
      this.leap.t += dt / 0.46;
      if (this.leap.t >= 1) {
        const up = this.leap.up;
        this.leap = null;
        this.onLand?.();
        if (up) {
          this.cast.nest.add(this.cast.lulu);
          this.cast.lulu.position.copy(this.cast.tuck);
          this.cast.lulu.rotation.set(0, 0, 0);
          this.cat.out = false;
        }
      }
    }
    const T = this.transit,
      b = this.bike;
    if (!T) return;
    T.t += dt;
    const k = T.t / T.dur;
    if (T.kind === "off") {
      if (k > 0.62) b.engineOn = false;
      if (k > 0.8 && !this.cat.out) this.drop(false, world);
      if (k >= 1) {
        this.transit = null;
        this.cast.dress(false);
      }
      return;
    }
    if (T.kind === "to") {
      const s = Math.sin(b.yaw),
        c = Math.cos(b.yaw),
        tx = b.x + c * OFF[0] + s * OFF[1],
        tz = b.z - s * OFF[0] + c * OFF[1],
        dx = tx - this.x,
        dz = tz - this.z,
        d = Math.hypot(dx, dz),
        near = d < 0.12;
      if (!near) {
        this.pace = damp(this.pace, clamp(d * 3, 0.6, 2.1), 8, dt);
        this.yaw = dampAngle(this.yaw, Math.atan2(dx, dz), 12, dt);
        const m = Math.min(d, this.pace * dt);
        this.x += (dx / d) * m;
        this.z += (dz / d) * m;
        this.step += m;
        this.y = world.ground.height(this.x, this.z);
      } else {
        this.pace = damp(this.pace, 0, 14, dt);
        this.yaw = dampAngle(this.yaw, b.yaw, 13, dt);
      }
      if ((near && Math.abs(wrap(this.yaw - b.yaw)) < 0.12) || T.t > T.dur) {
        this.x = tx;
        this.z = tz;
        this.yaw = b.yaw;
        this.pace = 0;
        const dur = this.cast.step("mount");
        this.cast.dress(true);
        this.transit = { kind: "on", t: 0, dur: Math.max(0.01, dur), then: T.then };
      }
      return;
    }
    if (k > 0.35) b.engineOn = true;
    if (k > 0.3 && this.cat.out && !this.leap) this.home();
    if (k >= 1) {
      const then = T.then;
      this.mode = "ride";
      this.seat();
      then?.();
    }
  }

  /** On foot: `ax`, `az` say where to go in world space, up to length 1. */
  walk(dt: number, ax: number, az: number, run: boolean, world: World) {
    const want = Math.min(1, Math.hypot(ax, az)),
      top = run ? 3.5 : 1.55;
    this.pace = damp(this.pace, want * top, want > 0.01 ? 7 : 11, dt);
    if (this.pace < 0.02) this.pace = 0;
    if (want > 0.05) {
      const y = Math.atan2(ax, az),
        d = this.yaw;
      this.yaw = dampAngle(this.yaw, y, 9, dt);
      this.yawR = wrap(this.yaw - d) / dt;
    } else this.yawR = 0;
    this.x += Math.sin(this.yaw) * this.pace * dt;
    this.z += Math.cos(this.yaw) * this.pace * dt;
    for (let k = 0; k < 3; k++) {
      const h = world.walls.hit(this.x, this.z, 0.32);
      if (!h) break;
      this.x += h.nx * h.depth;
      this.z += h.nz * h.depth;
    }
    const b = this.bike,
      dx = this.x - b.x,
      dz = this.z - b.z,
      s = Math.sin(b.yaw),
      c = Math.cos(b.yaw),
      across = dx * c - dz * s,
      along = clamp(dx * s + dz * c, -0.75, 0.75),
      ex = dx - s * along,
      ez = dz - c * along,
      e = Math.hypot(ex, ez);
    if (e < 0.5 && Math.abs(across) < 0.5) {
      const q = (0.5 - e) / (e || 1);
      this.x += ex * q;
      this.z += ez * q;
    } // not through his own scooter
    this.y = damp(this.y || world.ground.height(this.x, this.z), world.ground.height(this.x, this.z), 14, dt);
    this.step += this.pace * dt;
  }
  /** Lulù trots ahead towards a point, waits, and looks back. */
  lead(dt: number, x: number, z: number, world: World) {
    const c = this.cat,
      dx = x - this.x,
      dz = z - this.z,
      d = Math.hypot(dx, dz) || 1,
      ahead = Math.min(d, 1.9),
      tx = this.x + (dx / d) * ahead + (dz / d) * 0.35,
      tz = this.z + (dz / d) * ahead - (dx / d) * 0.35,
      ex = tx - c.x,
      ez = tz - c.z,
      e = Math.hypot(ex, ez);
    if (this.leap) return;
    const want = e > (c.pace > 0.1 ? 0.3 : 0.75) ? clamp(e * 1.3, 0.34, 3.6) : 0;
    c.pace = damp(c.pace, want, 6, dt);
    if (want) c.yaw = dampAngle(c.yaw, Math.atan2(ex, ez), 8, dt);
    else c.yaw = dampAngle(c.yaw, Math.atan2(this.x - c.x, this.z - c.z), 2.5, dt);
    c.x += Math.sin(c.yaw) * c.pace * dt;
    c.z += Math.cos(c.yaw) * c.pace * dt;
    const h = world.walls.hit(c.x, c.z, 0.12);
    if (h) {
      c.x += h.nx * h.depth;
      c.z += h.nz * h.depth;
    }
    c.y = world.ground.height(c.x, c.z);
    c.step += c.pace * dt;
    c.sit = approach(c.sit, c.pace < 0.1 ? 1 : 0, dt * 2.2);
  }

  subject(): Subject {
    const b = this.bike;
    if (this.mode === "ride")
      return {
        x: b.x,
        y: b.y,
        z: b.z,
        yaw: b.yaw,
        speed: b.speed,
        yawRate: b.yawRate,
        lean: b.lean,
        accel: b.accel,
        rattle: b.rattle,
        walking: false,
      };
    const T = this.transit,
      k = !T || T.kind === "to" ? 1 : T.kind === "off" ? smooth(0, 1, T.t / T.dur) : smooth(1, 0, T.t / T.dur);
    return {
      x: lerp(b.x, this.x, k),
      y: lerp(b.y, this.y, k),
      z: lerp(b.z, this.z, k),
      yaw: this.yaw,
      speed: this.pace,
      yawRate: this.yawR * 0.2,
      lean: 0,
      accel: 0,
      rattle: 0,
      walking: true,
    };
  }

  /** Puts every piece where the physics says. */
  pose(dt: number, eye: Vector3) {
    this.t += dt;
    const b = this.bike,
      B = this.body,
      c = this.cast,
      v = Math.abs(b.speed),
      riding = this.mode === "ride";
    this.root.position.set(b.x, b.y - 0.02 * Math.abs(b.lean), b.z);
    this.root.rotation.set(0, b.yaw, 0);
    this.lean.rotation.order = "YXZ";
    this.lean.rotation.set(b.pitch, 0, -b.lean);
    this.lean.position.y = -(b.fork + b.shock) * 0.5;
    B.root.position.y = b.engineOn ? Math.sin(this.t * 88) * 0.0012 * smooth(4, 0, v) : 0;
    B.pose(b, dt);
    // resting on the side stand, or on the rider's foot
    this.lean.rotation.z -= riding ? smooth(0.6, 0, v) * (1 - b.stand) * 0.05 : leaning(b.stand) * RESTING;
    if (!riding) {
      const on = this.transit && this.transit.kind !== "to";
      if (on) {
        c.luca.position.set(b.x, b.y, b.z);
        c.luca.rotation.set(0, b.yaw, 0);
      } else {
        c.luca.position.set(this.x, this.y, this.z);
        c.luca.rotation.set(0, this.yaw, 0);
      }
    }
    if (this.leap || this.cat.out) {
      if (this.leap) {
        const L = this.leap,
          k = Math.min(1, L.t),
          g = this.w;
        if (L.up) {
          c.nest.updateWorldMatrix(true, false);
          g.setFromMatrixPosition(c.nest.matrixWorld);
        } else g.set(this.cat.x, this.cat.y + c.lift, this.cat.z);
        c.lulu.position.lerpVectors(L.from, g, k);
        c.lulu.position.y += Math.sin(k * Math.PI) * (L.up ? 0.42 : 0.2);
        c.lulu.rotation.set(0, L.yaw + wrap((L.up ? this.facing + Math.PI : this.cat.yaw) - L.yaw) * smooth(0, 1, k), 0);
      } else if (this.cat.out) {
        c.lulu.position.set(this.cat.x, this.cat.y + c.lift, this.cat.z);
        c.lulu.rotation.set(0, this.cat.yaw, 0);
      }
    }
    c.pose(this, dt);
    this.watch(dt, eye);
  }
  /** Lulù turns to whoever is watching, or to somebody in the room, for so many seconds. */
  glimpse(seconds: number, who: Vector3 | null = null) {
    this.glance = seconds;
    this.who = who;
  }
  /** Lulù is the compass: she looks where the next thing is, and every so often at you. */
  private watch(dt: number, eye: Vector3) {
    const p = this.cast.lulu;
    p.updateWorldMatrix(true, false);
    const at = this.glance > 0 || !this.gaze ? (this.glance > 0 && this.who) || eye : this.gaze;
    if (this.gaze) {
      this.glance -= dt;
      if (this.glance <= 0) this.who = null;
      if (this.glance < -5.5) this.glance = 1.7;
    } else this.glance = 0;
    this.v.copy(at);
    p.worldToLocal(this.v);
    this.v.y -= this.mode === "ride" ? 0.1 : 0.24;
    const y = Math.atan2(this.v.x, this.v.z),
      q = Math.atan2(this.v.y, Math.hypot(this.v.x, this.v.z));
    this.head.yaw = damp(this.head.yaw, clamp(y, -1.35, 1.35), 5, dt);
    this.head.pitch = damp(this.head.pitch, clamp(q, -0.5, 0.6), 5, dt);
    this.cast.look(this.head.yaw, this.head.pitch, Math.sin(this.t * 0.9) * 0.05);
  }
}
