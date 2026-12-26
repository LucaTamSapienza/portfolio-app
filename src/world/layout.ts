// The explicit plan of a place, written by tools/layout. The game and Blender read the same file.
import { clamp, lerp } from "../core/math.ts";

export type P2 = [number, number];
export type Surface = "asphalt" | "sampietrini" | "sidewalk" | "travertine" | "dirt" | "water" | "grass";
export interface Area {
  surface: Surface;
  outer: P2[];
  holes: P2[][];
}
export interface Road {
  id: string;
  surface: Surface;
  width: number;
  walkL: number;
  walkR: number;
  closed: boolean;
  step: number;
  pts: [number, number, number][];
  lines?: string;
}
export interface Building {
  id: string;
  style: string;
  floors: number;
  seed: number;
  fronts: number[];
  poly: P2[];
  y: number;
  color?: string;
  [k: string]: unknown;
}
export interface Wall {
  id?: string;
  style: string;
  h: number;
  thick?: number;
  pts: P2[];
  gates?: number;
}
export interface Prop {
  type: string;
  x: number;
  y: number;
  z: number;
  yaw: number;
  seed: number;
  scale?: number;
  /** Here for company: a phone does without it from across the road. A number: within so many metres it is there, so that nobody bumps into thin air. */ extra?:
    | boolean
    | number;
}
export interface Marker {
  x: number;
  y: number;
  z: number;
  yaw: number;
  look?: P2;
  door?: P2;
}
export interface Portal {
  x: number;
  y: number;
  z: number;
  yaw: number;
  to: string;
  at: string;
  /** The tunnel behind it bends right instead of left. */ turn?: -1;
}
export interface Layout {
  name: string;
  sky: {
    hdri: string;
    sunToward: P2;
    sunElevation: number;
    /** Where the eye finds the sun, when it is not where its light comes from. */ seen?: { toward: P2; elevation: number };
    time: string;
    rain?: boolean;
  };
  areas: Area[];
  roads: Road[];
  buildings: Building[];
  walls: Wall[];
  props: Prop[];
  markers: Record<string, Marker>;
  portals: Record<string, Portal>;
  zones: Record<string, any>;
  route: P2[];
  colliders: {
    segments: [number, number, number, number][];
    circles: [number, number, number][];
    boxes: [number, number, number, number, number][];
  };
  height: { x0: number; z0: number; step: number; nx: number; nz: number; data: number[] };
  bounds: [number, number, number, number];
  colosseum?: { a: number; b: number; arches: number; height: number; outerFrom: number; outerTo: number };
}

const CODES: Surface[] = ["grass", "asphalt", "sampietrini", "sidewalk", "travertine", "dirt", "water"];
/** Height of a pavement above the road: the same number builds the meshes in tools/blender/street/gen/ground.py. */
export const KERB = 0.11;
const WALK = CODES.indexOf("sidewalk");

/** Height and surface of the ground anywhere in a place. */
export class Ground {
  private cell = 0.5;
  private nx: number;
  private nz: number;
  private grid: Uint8Array;
  /** What stands on the ground and is ridden over: metres above it at a point. */
  readonly raised: ((x: number, z: number) => number)[] = [];
  /** `floors` are flat pieces that win over the terrain: tunnels, rooms. */
  constructor(
    readonly plan: Layout,
    readonly floors: { x: number; z: number; r: number; y: number; test: (x: number, z: number) => boolean; surface?: Surface }[] = [],
  ) {
    const [x0, z0, x1, z1] = plan.bounds;
    this.nx = Math.ceil((x1 - x0) / this.cell);
    this.nz = Math.ceil((z1 - z0) / this.cell);
    this.grid = new Uint8Array(this.nx * this.nz);
    for (const a of plan.areas) this.fill(a);
  }
  /** Even-odd scanline fill, holes included. */
  private fill(a: Area) {
    const [x0, z0] = this.plan.bounds,
      code = CODES.indexOf(a.surface),
      rings = [a.outer, ...a.holes];
    let lo = Infinity,
      hi = -Infinity;
    for (const p of a.outer) {
      lo = Math.min(lo, p[1]);
      hi = Math.max(hi, p[1]);
    }
    for (let j = Math.max(0, Math.floor((lo - z0) / this.cell)); j < Math.min(this.nz, Math.ceil((hi - z0) / this.cell)); j++) {
      const z = z0 + (j + 0.5) * this.cell,
        xs: number[] = [];
      for (const r of rings)
        for (let i = 0, k = r.length - 1; i < r.length; k = i++) {
          const [ax, az] = r[i],
            [bx, bz] = r[k];
          if (az > z !== bz > z) xs.push(ax + ((z - az) / (bz - az)) * (bx - ax));
        }
      xs.sort((p, q) => p - q);
      for (let i = 0; i + 1 < xs.length; i += 2) {
        const from = Math.max(0, Math.ceil((xs[i] - x0) / this.cell - 0.5)),
          to = Math.min(this.nx - 1, Math.floor((xs[i + 1] - x0) / this.cell - 0.5));
        for (let c = from; c <= to; c++) this.grid[j * this.nx + c] = code;
      }
    }
  }
  private floor(x: number, z: number) {
    for (const f of this.floors) if (Math.abs(x - f.x) < f.r && Math.abs(z - f.z) < f.r && f.test(x, z)) return f;
    return null;
  }
  surface(x: number, z: number): Surface {
    const fl = this.floor(x, z);
    if (fl) return fl.surface ?? "asphalt";
    const [x0, z0] = this.plan.bounds,
      i = Math.floor((x - x0) / this.cell),
      j = Math.floor((z - z0) / this.cell);
    return i < 0 || j < 0 || i >= this.nx || j >= this.nz ? "grass" : CODES[this.grid[j * this.nx + i]];
  }
  height(x: number, z: number): number {
    let y = this.floor(x, z)?.y;
    if (y === undefined) {
      y = this.terrain(x, z) + this.kerb(x, z);
      for (const f of this.raised) y += f(x, z);
    }
    return y;
  }
  /** Pavements stand above the road. The step is spread over one cell, so wheels climb it instead of jumping. */
  private kerb(x: number, z: number): number {
    const [x0, z0] = this.plan.bounds,
      u = (x - x0) / this.cell - 0.5,
      v = (z - z0) / this.cell - 0.5,
      i = Math.floor(u),
      j = Math.floor(v),
      f = u - i,
      g = v - j;
    const at = (a: number, b: number) => (a >= 0 && b >= 0 && a < this.nx && b < this.nz && this.grid[b * this.nx + a] === WALK ? KERB : 0);
    return lerp(lerp(at(i, j), at(i + 1, j), f), lerp(at(i, j + 1), at(i + 1, j + 1), f), g);
  }
  terrain(x: number, z: number): number {
    const h = this.plan.height;
    const u = clamp((x - h.x0) / h.step, 0, h.nx - 1.001),
      v = clamp((z - h.z0) / h.step, 0, h.nz - 1.001);
    const i = Math.floor(u),
      j = Math.floor(v),
      f = u - i,
      g = v - j,
      k = j * h.nx + i,
      d = h.data;
    return lerp(lerp(d[k], d[k + 1], f), lerp(d[k + h.nx], d[k + h.nx + 1], f), g);
  }
}

/** Distance bookkeeping along the way through a place: autopilot, Lulù's compass and zones use it. */
export class Route {
  readonly s: number[] = [0];
  readonly length: number;
  constructor(readonly pts: P2[]) {
    for (let i = 1; i < pts.length; i++) this.s.push(this.s[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    this.length = this.s[this.s.length - 1];
  }
  at(s: number): { x: number; z: number; yaw: number } {
    s = clamp(s, 0, this.length);
    let lo = 0,
      hi = this.s.length - 1;
    while (hi - lo > 1) {
      const m = (lo + hi) >> 1;
      if (this.s[m] <= s) lo = m;
      else hi = m;
    }
    const a = this.pts[lo],
      b = this.pts[hi],
      f = (s - this.s[lo]) / Math.max(1e-6, this.s[hi] - this.s[lo]);
    return { x: lerp(a[0], b[0], f), z: lerp(a[1], b[1], f), yaw: Math.atan2(b[0] - a[0], b[1] - a[1]) };
  }
  /** Closest distance along the route. With `near` it only looks around there, so crossings don't confuse it. */
  project(x: number, z: number, near?: number, reach = 30): { s: number; d: number } {
    let best = Infinity,
      bs = 0;
    for (let i = 1; i < this.pts.length; i++) {
      if (near !== undefined && (this.s[i] < near - reach || this.s[i - 1] > near + reach)) continue;
      const [ax, az] = this.pts[i - 1],
        [bx, bz] = this.pts[i],
        dx = bx - ax,
        dz = bz - az,
        l2 = dx * dx + dz * dz || 1e-9;
      const t = clamp(((x - ax) * dx + (z - az) * dz) / l2, 0, 1),
        d = Math.hypot(ax + dx * t - x, az + dz * t - z);
      if (d < best) {
        best = d;
        bs = lerp(this.s[i - 1], this.s[i], t);
      }
    }
    return { s: bs, d: best };
  }
}
