// The line of a tunnel: a string of 12 m pieces, straight or bending on one fixed radius.
// Real bends hide the far end, so a place can load while you lean through them, and nobody sees the joint.
import type { Colliders } from "./collide.ts";
import type { P2 } from "./layout.ts";

export const MODULE = 12,
  HALF = 4.4,
  RADIUS = 90;
/** 1 bends to the left of travel, -1 to the right, 0 goes straight. */
export type Bend = 0 | 1 | -1;
export interface Pose {
  x: number;
  z: number;
  yaw: number;
}

/** Pose at distance `s` and `lat` metres to the left inside a piece that starts at `p`. */
export function inside(p: Pose, bend: Bend, s: number, lat = 0): Pose {
  const a = (bend * s) / RADIUS,
    u = bend ? bend * RADIUS * (1 - Math.cos(a)) + lat * Math.cos(a) : lat,
    w = bend ? bend * RADIUS * Math.sin(a) - lat * Math.sin(a) : s;
  const sn = Math.sin(p.yaw),
    cs = Math.cos(p.yaw);
  return { x: p.x + u * cs + w * sn, z: p.z - u * sn + w * cs, yaw: p.yaw + a };
}

export class Bore {
  readonly bends: Bend[] = [];
  readonly poses: Pose[];
  constructor(
    start: Pose,
    readonly y: number,
    bends: Bend[] = [],
  ) {
    this.poses = [start];
    bends.forEach((b) => this.push(b));
  }
  push(b: Bend) {
    this.bends.push(b);
    this.poses.push(inside(this.poses[this.poses.length - 1], b, MODULE));
  }
  get length() {
    return this.bends.length * MODULE;
  }
  at(s: number, lat = 0): Pose {
    const i = Math.max(0, Math.min(this.bends.length - 1, Math.floor(s / MODULE)));
    return inside(this.poses[i], this.bends[i], s - i * MODULE, lat);
  }
  /** Distance along and to the left of the line, or null when the point is outside the tunnel. */
  project(x: number, z: number, near?: number): { s: number; lat: number; yaw: number } | null {
    let best: { s: number; lat: number; yaw: number } | null = null;
    const n = this.bends.length,
      c = near === undefined ? -1 : Math.floor(near / MODULE),
      lo = c < 0 ? 0 : Math.max(0, c - 2),
      hi = c < 0 ? n - 1 : Math.min(n - 1, c + 2);
    for (let i = lo; i <= hi; i++) {
      const p = this.poses[i],
        b = this.bends[i],
        dx = x - p.x,
        dz = z - p.z,
        sn = Math.sin(p.yaw),
        cs = Math.cos(p.yaw),
        u = dx * cs - dz * sn,
        w = dx * sn + dz * cs;
      let s = w,
        lat = u,
        yaw = p.yaw;
      if (b) {
        const rx = b * u - RADIUS,
          a = Math.atan2(w, -rx),
          r = Math.hypot(rx, w);
        s = a * RADIUS;
        lat = b * (RADIUS - r);
        yaw += b * a;
      }
      if (s >= -0.01 && s <= MODULE + 0.01 && Math.abs(lat) < HALF + 2 && (!best || Math.abs(lat) < Math.abs(best.lat)))
        best = { s: i * MODULE + s, lat, yaw };
    }
    return best;
  }
  /** Walls of piece `i` as short straight segments. */
  fence(walls: Colliders, i: number, inset = 0.45) {
    const k = this.bends[i] ? 3 : 1,
      w = HALF - inset;
    for (const side of [-w, w])
      for (let j = 0; j < k; j++) {
        const a = inside(this.poses[i], this.bends[i], (MODULE * j) / k, side),
          b = inside(this.poses[i], this.bends[i], (MODULE * (j + 1)) / k, side);
        walls.add([a.x, a.z, b.x, b.z]);
      }
  }
  line(from: number, to: number, lat: number, step = 2): P2[] {
    const n = Math.max(1, Math.round(Math.abs(to - from) / step));
    return Array.from({ length: n + 1 }, (_, i) => {
      const p = this.at(from + ((to - from) * i) / n, lat);
      return [p.x, p.z] as P2;
    });
  }
}

/** What every mouth looks like from outside in: straight for two pieces, then away to the left. */
export const APPROACH: Bend[] = [0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1];
/** Distance from the mouth where the ride changes hands. From here neither the mouth nor the far end can be seen. */
export const HANDOVER = 7 * MODULE;
