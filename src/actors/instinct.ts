// What his hands do on their own. The keys say where you want to go; he has ridden these streets for years and does the rest:
// drifts back to his side of the road, slows down for a bend he knows, never points at a parked car for longer than he can afford.
import { clamp, damp, lerp, smooth, wrap } from "../core/math.ts";
import type { Colliders } from "../world/collide.ts";
import type { Ground, Route } from "../world/layout.ts";
import { Scooter, type Controls } from "./scooter.ts";

/** Anything that comes the other way: where it is now and how fast it moves. */
export interface Oncoming {
  x: number;
  z: number;
  vx: number;
  vz: number;
  r: number;
}
/** What he needs to know of where he is. `wild` is how many metres off the last paved thing a point is. */
export interface Street {
  route: Route;
  walls: Colliders;
  ground: Ground;
  wild?(x: number, z: number): number;
}
/** Other things he could do with the bars, from the closest to what was asked. */
const FAN = [0, 0.16, -0.16, 0.34, -0.34, 0.56, -0.56, 0.8, -0.8, 1.1, -1.1, 1.5, -1.5, 2, -2];
/** Seconds of road he keeps in mind, seconds before he changes his mind, and how many looks fit in. */
const AHEAD = 1.9,
  HOLD = 0.14,
  LOOKS = 19,
  TICK = 1 / 30,
  QUICK = 2.4;
const FLAT = { height: () => 0, surface: () => "asphalt" } as unknown as Ground;

export class Instinct {
  /** Seconds since the bars were last touched. */
  private loose = 1;
  private bend = 0;
  private ease = 0;
  private age = 1;
  private top = 16;
  private limit = 1;
  /** Metres per second a finger may ask for: where there is something to read he takes his time. Keys do as they like. */
  stroll = Infinity;
  /** How much he is helping right now, 0 to 1. */
  help = 0;
  reset() {
    this.loose = 1;
    this.bend = 0;
    this.ease = 0;
    this.age = 1;
    this.help = 0;
  }
  guide(sc: Scooter, c: Controls, w: Street, s: number, dt: number, coming: readonly Oncoming[] = []): Controls {
    const v = sc.speed,
      { route } = w;
    this.loose = Math.abs(c.steer) > 0.05 ? 0 : this.loose + dt;
    if (v < 1.4 || c.brake) {
      this.bend = damp(this.bend, 0, 9, dt);
      this.ease = 0;
      this.age = 1;
      this.help = 0;
      return this.bend ? { ...c, steer: clamp(c.steer + this.bend, -1, 1) } : c;
    }
    const slow = v / sc.spec.minRadius,
      fast = sc.spec.lateral / Math.max(v, 1);
    this.limit = (slow * fast) / Math.hypot(slow, fast, 1e-6);
    let steer = c.steer;

    // free hands: back to the lane, whichever way it is being ridden
    if (!steer) steer = this.lane(sc, route, s, 5 + v * 0.8) * (c.soft ? 1 : smooth(0.05, 0.7, this.loose)) * smooth(1.4, 3.6, v);
    // a finger on a glass cannot feel the middle of the bars: it says how far from the lane, the lane does the rest
    else if (c.soft)
      steer = clamp(steer + this.lane(sc, route, s, 5 + v * 0.8) * (1 - Math.min(1, Math.abs(steer) * 1.7)) * smooth(1.4, 3.6, v), -1, 1);
    // off the road, with nothing ahead but grass: the road pulls
    const out = w.wild?.(sc.x, sc.z) ?? 0;
    if (out > 2) {
      const q = route.project(sc.x, sc.z, s, 60),
        t = route.at(q.s + 8),
        off = wrap(Math.atan2(t.x - sc.x, t.z - sc.z) - sc.yaw);
      steer = lerp(steer, clamp(off * 1.6, -1, 1), smooth(2, 5, out));
    }

    // thirty times a second he looks at where this ends, and at what else he could do
    this.age += dt;
    if (this.age > 1 / 30) {
      this.age = 0;
      const p = route.project(sc.x, sc.z, s),
        way = Math.cos(wrap(sc.yaw - route.at(p.s).yaw)) < 0 ? -1 : 1,
        on = p.d < 9;
      this.paved = w.ground.surface(sc.x, sc.z) !== "sidewalk" && v > 3.6;
      let best = steer,
        cost = Infinity,
        free = 1;
      for (const f of FAN) {
        const b = clamp(steer + f, -1, 1);
        if (f && Math.abs(b - steer - f) > 0.3) continue;
        const t = this.until(sc, b, w, p.s, way, on, coming),
          k = t > 0.83 ? Math.abs(b - steer) * 0.5 + (1 - t) * 3 : 1 + (1 - t) * 3 + Math.abs(b - steer) * 0.08;
        if (k < cost) {
          cost = k;
          best = b;
          free = t;
        }
        if (t === 1) break;
      }
      this.bend = best - steer;
      this.ease = smooth(0.8, 0.3, free) * smooth(0.8, 2.6, v);
      this.help = Math.min(1, Math.max(Math.abs(this.bend) * 1.5, this.ease));
      // how fast this road can be taken: he leaves the throttle before the bend, not in it
      let top = lerp(this.paved || v < 3.6 ? 15.5 : 6.5, 3.4, smooth(1.5, 6, out));
      if (on)
        for (let d = 2; d < 40; d += 4) {
          const a = route.at(p.s + way * d),
            b = route.at(p.s + way * (d + 5)),
            k = Math.abs(wrap(b.yaw - a.yaw)) / 5,
            corner = 5.2 / Math.max(k, 0.018);
          top = Math.min(top, Math.sqrt(corner + 2 * 3.4 * Math.max(0, d - 3)));
        }
      this.top = top;
    }
    let throttle = c.throttle;
    if (throttle > 0) throttle = Math.min(throttle, clamp(((c.soft ? Math.min(this.top, this.stroll) : this.top) - v) * 0.8, -0.7, 1));
    if (this.ease) throttle = lerp(throttle, -0.9, this.ease);
    return { throttle, steer: clamp(steer + this.bend, -1, 1), brake: false, quick: this.bend ? QUICK : 1 };
  }
  /** Riding on the road, and fast enough to stay off the pavement. */
  private paved = false;
  /** The bars that lead back to the line, seen from here. */
  private lane(sc: Scooter, route: Route, s: number, look: number) {
    const p = route.project(sc.x, sc.z, s),
      way = Math.cos(wrap(sc.yaw - route.at(p.s).yaw)) < 0 ? -1 : 1,
      t = route.at(p.s + way * look),
      off = wrap(Math.atan2(t.x - sc.x, t.z - sc.z) - sc.yaw),
      left = way > 0 ? route.length - p.s : p.s;
    return (
      clamp((Math.max(0, sc.speed) * 2 * Math.sin(off)) / look / Math.max(this.limit, 0.05), -0.9, 0.9) *
      smooth(11, 7, p.d) *
      smooth(1.35, 0.9, Math.abs(off)) *
      smooth(1, 6, left)
    );
  }
  /** Does this way of holding the bars leave a way out? He holds them for a moment, then goes back to the line, or straight, or away. 1 is free. */
  private until(sc: Scooter, steer: number, w: Street, s: number, way: number, on: boolean, coming: readonly Oncoming[]) {
    let best = 0;
    for (const plan of on ? [2, 0, 1, -1] : [0, 1, -1]) {
      best = Math.max(best, this.path(sc, steer, plan, w, s, way, coming));
      if (best === 1) break;
    }
    return best;
  }
  private ghost: Scooter | null = null;
  private bars: Controls = { throttle: 0, steer: 0, brake: false, quick: 1 };
  /** The same scooter, lived in advance. Any simpler guess is wrong by a metre, and a metre is a wing mirror. The way out is
   *  tried with calmer hands than he has: what looks just possible from here must be easy when the time comes. */
  private path(
    sc: Scooter,
    steer: number,
    plan: number,
    { route, walls, ground }: Street,
    s: number,
    way: number,
    coming: readonly Oncoming[],
  ) {
    const g = sc.haunt((this.ghost ??= new Scooter(sc.spec))),
      c = this.bars,
      L = Math.max(this.limit, 0.05),
      look = 3 + Math.max(0, sc.speed) * 0.42;
    let kerb = 0;
    for (let i = 1, t = 0; i <= LOOKS * 3; i++) {
      t += TICK;
      c.throttle = 0.4;
      c.steer = steer;
      c.quick = 1;
      if (t > HOLD) {
        c.quick = 1.4;
        c.steer = plan * 0.8;
        c.throttle = plan === 2 ? 0.2 : -0.2;
        if (plan === 2) {
          const q = route.at(s + way * (Math.max(0, sc.speed) * t + look)),
            off = wrap(Math.atan2(q.x - g.x, q.z - g.z) - g.yaw);
          c.steer = clamp((2 * g.speed * Math.sin(off)) / look / L, -0.8, 0.8);
        }
      }
      g.step(TICK, c, FLAT, null);
      if (i % 3) continue;
      const s1 = Math.sin(g.yaw),
        c1 = Math.cos(g.yaw),
        h = walls.hit(g.x + s1 * 0.6, g.z + c1 * 0.6, 0.48) ?? walls.hit(g.x - s1 * 0.5, g.z - c1 * 0.5, 0.45);
      // a wall met sideways is a scrape, a wall met head on is the end of the ride
      if (h) return (t / AHEAD) * 0.7 + 0.2 * (1 - clamp(-(g.vx * h.nx + g.vz * h.nz) / Math.max(1, Math.hypot(g.vx, g.vz)), 0, 1));
      for (const o of coming) if (Math.hypot(o.x + o.vx * t - g.x, o.z + o.vz * t - g.z) < o.r) return (t / AHEAD) * 0.7;
      if (this.paved && !kerb && ground.surface(g.x, g.z) === "sidewalk") kerb = 1;
      if (g.speed < 1) break;
    }
    return 1 - kerb * 0.16;
  }
}
