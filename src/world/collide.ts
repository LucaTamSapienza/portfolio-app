// Flat collisions: a circle against walls, posts and parked cars. Enough for a scooter, and it can never get stuck in a mesh.
import type { Layout } from "./layout.ts";

export interface Hit {
  x: number;
  z: number;
  nx: number;
  nz: number;
  depth: number;
}

/** Parked things an eye can rise above, in metres. */
export const ROOFS: [RegExp, number][] = [
  [/^(scooter|bikes)/, 1.15],
  [/^dumpster/, 1.35],
  [/^(car_|panda)/, 1.5],
  [/^ape/, 1.65],
  [/^van/, 1.95],
];

export class Colliders {
  private cell = 6;
  private map = new Map<number, number[]>();
  private seg: number[][] = [];
  constructor(plan?: Layout) {
    if (!plan) return;
    for (const s of plan.colliders.segments) this.add(s);
    for (const [x, z, hx, hz, yaw] of plan.colliders.boxes) {
      const it = plan.props.find((p) => Math.abs(p.x - x) < 0.03 && Math.abs(p.z - z) < 0.03)?.type ?? "";
      this.box(x, z, hx, hz, yaw, ROOFS.find(([t]) => t.test(it))?.[1]);
    }
    for (const [x, z, r] of plan.colliders.circles) this.add([x, z, x, z, r]);
  }
  /** Oriented box: half width across, half length along `yaw`. */
  box(x: number, z: number, hx: number, hz: number, yaw: number, tall = 0) {
    const s = Math.sin(yaw),
      c = Math.cos(yaw),
      k = (u: number, v: number): [number, number] => [x + u * c + v * s, z - u * s + v * c];
    const q = [k(-hx, -hz), k(hx, -hz), k(hx, hz), k(-hx, hz)];
    const ids = q.map((p, i) => this.add([...p, ...q[(i + 1) % 4], 0, tall]));
    return () => ids.forEach((i) => (this.seg[i] = []));
  }
  add(s: number[]) {
    const id = this.seg.push(s) - 1,
      r = s[4] ?? 0,
      c = this.cell;
    for (let i = Math.floor((Math.min(s[0], s[2]) - r - 1.2) / c); i <= Math.floor((Math.max(s[0], s[2]) + r + 1.2) / c); i++)
      for (let j = Math.floor((Math.min(s[1], s[3]) - r - 1.2) / c); j <= Math.floor((Math.max(s[1], s[3]) + r + 1.2) / c); j++) {
        const k = i * 73856093 + j;
        let l = this.map.get(k);
        if (!l) this.map.set(k, (l = []));
        l.push(id);
      }
    return id;
  }
  /** Deepest contact of a circle, or null. `parked`: only what an eye can rise above. */
  hit(x: number, z: number, r: number, parked = false): Hit | null {
    let best: Hit | null = null;
    for (const id of this.map.get(Math.floor(x / this.cell) * 73856093 + Math.floor(z / this.cell)) ?? []) {
      const s = this.seg[id];
      if (!s.length || (parked && !s[5])) continue;
      const dx = s[2] - s[0],
        dz = s[3] - s[1],
        l2 = dx * dx + dz * dz;
      const t = l2 ? Math.max(0, Math.min(1, ((x - s[0]) * dx + (z - s[1]) * dz) / l2)) : 0;
      const px = s[0] + dx * t,
        pz = s[1] + dz * t,
        ox = x - px,
        oz = z - pz,
        d = Math.hypot(ox, oz) || 1e-6,
        depth = r + (s[4] ?? 0) - d;
      if (depth > 0 && (!best || depth > best.depth)) best = { x: px, z: pz, nx: ox / d, nz: oz / d, depth };
    }
    return best;
  }
  /** How tall the lowest thing was that `clear` let the camera pass over. */
  over = 0;
  /** Is the straight line between two points free? Used by the camera. `above`: what it can look over does not count, but it is told how tall that is. */
  clear(ax: number, az: number, bx: number, bz: number, above = false): number {
    let t = 1;
    if (above) this.over = 0;
    const steps = Math.ceil(Math.hypot(bx - ax, bz - az) / 2) + 1,
      seen = new Set<number>();
    for (let i = 0; i <= steps; i++) {
      const x = ax + ((bx - ax) * i) / steps,
        z = az + ((bz - az) * i) / steps;
      for (const id of this.map.get(Math.floor(x / this.cell) * 73856093 + Math.floor(z / this.cell)) ?? []) {
        if (seen.has(id)) continue;
        seen.add(id);
        const s = this.seg[id];
        if (!s.length || s[4]) continue;
        const rx = bx - ax,
          rz = bz - az,
          sx = s[2] - s[0],
          sz = s[3] - s[1],
          den = rx * sz - rz * sx;
        if (Math.abs(den) < 1e-9) continue;
        const u = ((s[0] - ax) * sz - (s[1] - az) * sx) / den,
          v = ((s[0] - ax) * rz - (s[1] - az) * rx) / den;
        if (u > 0 && u < t && v >= 0 && v <= 1) {
          if (above && s[5]) this.over = Math.max(this.over, s[5]);
          else t = u;
        }
      }
    }
    return t;
  }
}
