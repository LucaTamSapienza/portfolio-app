// How the scooter moves. Not a simulator: a memory of what riding one feels like.
// Lean comes first and the turn follows from it, the way a real two-wheeler works above walking pace.
import { Spring, approach, clamp, damp, lerp, noise1, smooth, wrap } from "../core/math.ts";
import type { Colliders } from "../world/collide.ts";
import type { Ground, Route, Surface } from "../world/layout.ts";

export interface Spec {
  name: string;
  wheelbase: number;
  rFront: number;
  rRear: number;
  accel: number;
  vmax: number;
  brake: number;
  lateral: number;
  minRadius: number;
  idle: number;
  red: number;
}
export const SYMPHONY: Spec = {
  name: "symphony",
  wheelbase: 1.335,
  rFront: 0.283,
  rRear: 0.3,
  accel: 5.2,
  vmax: 21,
  brake: 8.2,
  lateral: 7.4,
  minRadius: 2.3,
  idle: 1700,
  red: 8200,
};
export const TWEET: Spec = { ...SYMPHONY, name: "tweet", accel: 3.1, vmax: 13.2, brake: 7, idle: 1900, red: 9400 };

export interface Controls {
  throttle: number;
  steer: number;
  brake: boolean;
  /** How much faster than usual the bars answer: his hands, when it matters. */ quick?: number;
  /** Held by a finger: the road counts too. */ soft?: boolean;
}
const G = 9.81;
const SURFACE: Record<Surface, { grip: number; drag: number; rough: number }> = {
  asphalt: { grip: 1, drag: 0, rough: 0.16 },
  sampietrini: { grip: 0.9, drag: 0.1, rough: 1 },
  sidewalk: { grip: 0.95, drag: 0.4, rough: 0.35 },
  travertine: { grip: 0.92, drag: 0.1, rough: 0.3 },
  dirt: { grip: 0.7, drag: 0.9, rough: 0.8 },
  grass: { grip: 0.6, drag: 2.4, rough: 0.9 },
  water: { grip: 0.5, drag: 5, rough: 0.2 },
};

export class Scooter {
  x = 0;
  y = 0;
  z = 0;
  yaw = 0;
  vx = 0;
  vz = 0;
  /** Forward and sideways speed in the scooter's own frame. */
  speed = 0;
  slip = 0;
  accel = 0;
  yawRate = 0;
  lean = 0;
  leanRate = 0;
  steerAngle = 0;
  pitch = 0;
  slope = 0;
  wheelF = 0;
  wheelR = 0;
  /** Fork and rear shock travel, positive is compressed. */
  fork = 0;
  shock = 0;
  rattle = 0;
  surface: Surface = "asphalt";
  wet = 0;
  rpm = 1700;
  load = 0;
  engineOn = false;
  braking = 0;
  skid = 0;
  /** Set for one step when something is hit: 0 to 1. */
  impact = 0;
  odometer = 0;
  stand = 1;
  /** What the bars have been told, after the time hands take. */
  steerIn = 0;
  private clutch = 0;
  private front = new Spring(0, 2.6, 0.32);
  private rear = new Spring(0, 2.3, 0.3);
  private lastF = 0;
  private lastR = 0;

  constructor(public spec: Spec = SYMPHONY) {}

  place(x: number, z: number, yaw: number, ground: Ground) {
    Object.assign(this, {
      x,
      z,
      yaw,
      vx: 0,
      vz: 0,
      speed: 0,
      slip: 0,
      steerIn: 0,
      yawRate: 0,
      lean: 0,
      leanRate: 0,
      steerAngle: 0,
      impact: 0,
      skid: 0,
    });
    this.y = ground.height(x, z);
    this.front.set(0);
    this.rear.set(0);
    this.settle(ground);
  }
  /** Makes `g` a ghost of this one, to find out what would happen if. */
  haunt(g: Scooter) {
    g.spec = this.spec;
    g.x = this.x;
    g.z = this.z;
    g.yaw = this.yaw;
    g.vx = this.vx;
    g.vz = this.vz;
    g.speed = this.speed;
    g.lean = this.lean;
    g.leanRate = this.leanRate;
    g.yawRate = this.yawRate;
    g.steerIn = this.steerIn;
    g.steerAngle = this.steerAngle;
    g.wet = this.wet;
    g.clutch = this.clutch;
    g.slope = 0;
    g.impact = 0;
    return g;
  }
  private settle(g: Ground) {
    const h = this.spec.wheelbase / 2,
      s = Math.sin(this.yaw),
      c = Math.cos(this.yaw);
    this.lastF = g.height(this.x + s * h, this.z + c * h);
    this.lastR = g.height(this.x - s * h, this.z - c * h);
  }
  /** Carry on at the same speed somewhere else: tunnels are joined this way. */
  teleport(x: number, z: number, yaw: number, ground: Ground) {
    const d = wrap(yaw - this.yaw),
      s = Math.sin(d),
      c = Math.cos(d),
      vx = this.vx * c + this.vz * s,
      vz = -this.vx * s + this.vz * c;
    this.x = x;
    this.z = z;
    this.yaw = yaw;
    this.vx = vx;
    this.vz = vz;
    this.settle(ground);
  }

  step(dt: number, ctl: Controls, ground: Ground, walls: Colliders | null) {
    const sp = this.spec,
      sin = Math.sin(this.yaw),
      cos = Math.cos(this.yaw);
    this.surface = ground.surface(this.x, this.z);
    const mat = SURFACE[this.surface],
      grip = mat.grip * lerp(1, 0.72, this.wet);

    // speed in the scooter's own frame (+x of the world is the rider's left at yaw 0)
    let vf = this.vx * sin + this.vz * cos,
      vs = this.vx * cos - this.vz * sin;

    // along the road: twist and go, engine braking, brakes, feet for backing up
    const go = Math.max(0, ctl.throttle),
      stop = Math.max(0, -ctl.throttle);
    this.clutch = approach(this.clutch, go > 0.02 ? 1 : 0, dt * (go > 0.02 ? 3.2 : 5));
    let a = 0;
    if (go > 0) a += go * sp.accel * this.clutch * Math.max(0, 1 - (vf / sp.vmax) ** 2) * lerp(1, 0.82, this.wet);
    const rolling = Math.sign(vf) * Math.min(Math.abs(vf) / dt, 0.25 + mat.drag + (go > 0 ? 0 : 0.95) + 0.0022 * vf * vf);
    a -= rolling;
    this.braking = 0;
    if (stop > 0) {
      if (vf > 0.35) {
        this.braking = stop;
        a -= stop * sp.brake * lerp(1, 0.75, this.wet);
        if (vf + a * dt < 0) a = -vf / dt;
      } else a += (-1.15 * stop - vf) * 4;
    }
    let slideGrip = 13 * grip;
    if (ctl.brake && Math.abs(vf) > 0.2) {
      this.braking = 1;
      a -= Math.sign(vf) * Math.min(Math.abs(vf) / dt, 4.6 * grip);
      slideGrip = lerp(9, 2.1, smooth(3, 8, vf));
    }
    a -= G * Math.sin(this.slope);
    // it holds still on a slope when nobody asks for anything
    if (!go && !stop && Math.abs(vf) < 0.25) {
      a = -vf / dt;
    }

    // across the road
    const shape = Math.abs(ctl.steer) > Math.abs(this.steerIn) || Math.sign(ctl.steer) !== Math.sign(this.steerIn) ? 5.2 : 7.5;
    this.steerIn = approach(this.steerIn, ctl.steer, shape * dt * lerp(1, 0.72, smooth(6, 18, vf)) * (ctl.quick ?? 1));
    const v = Math.max(0, vf),
      slow = v / sp.minRadius,
      fast = (sp.lateral * Math.min(1, grip * 1.05)) / Math.max(v, 1);
    const limit = (slow * fast) / Math.hypot(slow, fast, 1e-6);
    let want = this.steerIn * Math.abs(this.steerIn) ** 0.25 * limit;
    if (vf < -0.05) want = (this.steerIn * vf) / sp.minRadius;
    const leanWant = clamp(Math.atan((v * want) / G), -0.72, 0.72) + this.steerIn * 0.03 * smooth(0.5, 3, v);
    const w = lerp(5.5, 7.4, smooth(2, 9, v));
    this.leanRate += (w * w * (leanWant - this.lean) - 2 * 0.78 * w * this.leanRate) * dt;
    this.lean += this.leanRate * dt;
    const byLean = (G * Math.tan(this.lean)) / Math.max(v, 2.5),
      k = smooth(2.2, 6.5, v);
    this.yawRate = lerp(damp(this.yawRate, want, 11, dt), byLean, k);
    if (ctl.brake && v > 3) this.yawRate += this.steerIn * 0.9 * smooth(3, 9, v);
    this.yaw = wrap(this.yaw + this.yawRate * dt);
    // the bars turn into slow corners and flick the other way to start a fast one
    const bars = clamp(
      Math.atan((sp.wheelbase * this.yawRate) / Math.max(v, 1.4)) * 1.15 -
        this.leanRate * 0.045 * k +
        this.steerIn * 0.28 * (1 - smooth(0.3, 4, v)),
      -0.62,
      0.62,
    );
    this.steerAngle = damp(this.steerAngle, bars, 16, dt);

    // turning the bike under a moving mass: what the tyres don't take becomes slip
    const s2 = Math.sin(this.yaw),
      c2 = Math.cos(this.yaw);
    vf += a * dt;
    const wx = vf * sin + vs * cos,
      wz = vf * cos - vs * sin;
    vf = wx * s2 + wz * c2;
    vs = wx * c2 - wz * s2;
    const before = Math.hypot(vf, vs),
      keep = Math.exp(-slideGrip * dt);
    vs *= keep;
    if (vf > 0.5) vf = lerp(vf, Math.sqrt(Math.max(0, before * before - vs * vs)), 0.86);
    this.skid = damp(this.skid, clamp((Math.abs(vs) - 0.5) / 2.2, 0, 1) + (ctl.brake && vf > 2 ? 0.45 : 0), 12, dt);
    this.accel = damp(this.accel, a, 9, dt);

    this.x += (vf * s2 + vs * c2) * dt;
    this.z += (vf * c2 - vs * s2) * dt;
    this.impact = 0;
    if (walls)
      for (const [o, r] of [
        [0.62, 0.34],
        [-0.55, 0.36],
        [0.05, 0.36],
      ] as const) {
        const h = walls.hit(this.x + s2 * o, this.z + c2 * o, r);
        if (!h) continue;
        this.x += h.nx * h.depth;
        this.z += h.nz * h.depth;
        let px = vf * s2 + vs * c2,
          pz = vf * c2 - vs * s2;
        const vn = px * h.nx + pz * h.nz;
        if (vn < 0) {
          const rub = clamp(1 - (-vn * 0.05 + 0.012), 0.6, 1);
          px = (px - h.nx * vn * 1.12) * rub;
          pz = (pz - h.nz * vn * 1.12) * rub;
          this.impact = Math.max(this.impact, clamp(-vn / 8, 0, 1));
          // glance off: the nose swings towards the way that is still open
          const side = Math.sign(h.nx * c2 - h.nz * s2) || 1;
          this.yaw = wrap(this.yaw + side * clamp(-vn * 0.055, 0.004, 0.12) * (o > 0 ? 1 : 0.2));
          const s3 = Math.sin(this.yaw),
            c3 = Math.cos(this.yaw);
          vf = px * s3 + pz * c3;
          vs = px * c3 - pz * s3;
        }
      }
    const s4 = Math.sin(this.yaw),
      c4 = Math.cos(this.yaw);
    this.vx = vf * s4 + vs * c4;
    this.vz = vf * c4 - vs * s4;
    this.speed = vf;
    this.slip = vs;
    this.odometer += Math.abs(vf) * dt;

    // wheels follow the ground, the body floats on its springs
    const hb = sp.wheelbase / 2,
      t = this.odometer,
      rough = mat.rough * smooth(0.4, 5, Math.abs(vf));
    const bump = (d: number) => (noise1(d * 1.7) - 0.5) * 0.02 * rough + (noise1(d * 7.3 + 40) - 0.5) * 0.012 * rough;
    const gf = ground.height(this.x + s4 * hb, this.z + c4 * hb) + bump(t + sp.wheelbase),
      gr = ground.height(this.x - s4 * hb, this.z - c4 * hb) + bump(t);
    const df = clamp((gf - this.lastF) / dt, -2.5, 2.5),
      dr = clamp((gr - this.lastR) / dt, -2.5, 2.5);
    this.lastF = gf;
    this.lastR = gr;
    this.front.v += df * 0.55 * Math.min(1, dt * 60) * 0.35;
    this.rear.v += dr * 0.55 * Math.min(1, dt * 60) * 0.35;
    const load = 0.0042 * (1 - Math.cos(this.lean)) * 14;
    this.fork = this.front.step(clamp(-this.accel * 0.0052, -0.03, 0.055) + load, dt);
    this.shock = this.rear.step(clamp(this.accel * 0.0044, -0.022, 0.03) + load, dt);
    this.y = (gf + gr) / 2;
    this.slope = Math.atan2(gf - gr, sp.wheelbase);
    this.pitch = -this.slope + Math.atan2(this.fork - this.shock, sp.wheelbase);
    this.rattle = damp(this.rattle, rough, 8, dt);
    this.wheelF += (vf / sp.rFront) * dt;
    this.wheelR += ((ctl.brake ? 0.15 : 1) * vf * dt) / sp.rRear;

    // a belt and a clutch: the revs jump first, the speed follows
    const idle = sp.idle,
      cruise = lerp(idle, sp.red * 0.86, smooth(0, sp.vmax, v) * 0.55 + go * 0.45);
    const target = !this.engineOn
      ? 0
      : go > 0.02
        ? Math.max(cruise, sp.red * (0.5 + 0.28 * go))
        : Math.max(idle, lerp(idle, sp.red * 0.62, smooth(3, sp.vmax, v)));
    this.rpm = damp(this.rpm, target, go > 0.02 ? 5.5 : 3.2, dt);
    this.load = damp(this.load, go, 9, dt);
    this.stand = approach(this.stand, this.engineOn ? 0 : 1, dt / 0.6);
  }
}

/** Follows the route on its own: phones, the test driver and anyone who prefers to watch. */
export class Autopilot {
  s = 0;
  cruise = 11.5;
  /** Distance where it should come to rest, or Infinity. */
  stopAt = Infinity;
  /** How far beside his lane he comes to rest, positive to his left: at a door nobody stops in the middle of the street. */
  berth = 0;
  /** Metres he takes to get there. */ sweep = 19;
  reset() {
    this.s = 0;
    this.stopAt = Infinity;
    this.berth = 0;
  }
  /** Where he is across the lane when `left` metres are missing. */
  static pull(berth: number, sweep: number, left: number) {
    return left < sweep ? berth * smooth(sweep, sweep * 0.15, left) : 0;
  }
  drive(sc: Scooter, route: Route, dt: number): Controls {
    const near = this.s > 0 ? this.s : undefined,
      p = route.project(sc.x, sc.z, near, 40);
    this.s = p.s;
    const v = Math.max(0, sc.speed),
      look = 3 + v * 0.42,
      t = route.at(p.s + look),
      aside = Autopilot.pull(this.berth, this.sweep, this.stopAt - p.s - look);
    const off = wrap(Math.atan2(t.x + Math.cos(t.yaw) * aside - sc.x, t.z - Math.sin(t.yaw) * aside - sc.z) - sc.yaw),
      curve = (2 * Math.sin(off)) / look;
    let vmax = this.cruise;
    for (let d = 3; d < 34; d += 3) {
      const a = route.at(p.s + d),
        b = route.at(p.s + d + 5),
        k = Math.abs(wrap(b.yaw - a.yaw)) / 5;
      const corner = Math.sqrt(3.1 / Math.max(k, 0.012));
      vmax = Math.min(vmax, Math.sqrt(corner * corner + 2 * 2.6 * Math.max(0, d - 4)));
    }
    const left = this.stopAt - p.s;
    if (left < 60) vmax = Math.min(vmax, left < 0.4 ? 0 : Math.sqrt(2 * 2.3 * Math.max(0, left - 0.3)));
    const slow = v / sc.spec.minRadius,
      fast = sc.spec.lateral / Math.max(v, 1),
      limit = (slow * fast) / Math.hypot(slow, fast, 1e-6);
    void dt;
    const throttle = clamp((vmax - v) * 0.9, -1, 1);
    return {
      throttle: Math.abs(vmax - v) < 0.15 && vmax > 1 ? 0.12 : throttle < 0 && v < 0.4 ? 0 : throttle,
      steer: clamp((v * curve) / Math.max(limit, 0.05), -1, 1),
      brake: false,
    };
  }
}
