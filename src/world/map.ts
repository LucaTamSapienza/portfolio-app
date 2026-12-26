// A place without its looks: where you can ride, what stops you, and the tunnels that lead away.
// Nothing here needs a screen, so it can be tested in a second.
import { APPROACH, Bore, HALF, type Bend } from "./bore.ts";
import { clamp, lerp } from "../core/math.ts";
import { Colliders } from "./collide.ts";
import { Ground, Route, type Layout, type P2, type Portal } from "./layout.ts";

export interface Mouth {
  id: string;
  portal: Portal;
  bore: Bore;
  line: Route;
}

export class PlaceMap {
  readonly ground: Ground;
  readonly walls: Colliders;
  readonly route: Route;
  readonly mouths: Record<string, Mouth> = {};
  /** Distances along the route where the open air begins and ends. */
  readonly open: [number, number];
  constructor(readonly plan: Layout) {
    const floors: Ground["floors"] = [];
    this.ground = new Ground(plan, floors);
    this.walls = new Colliders(plan);
    for (const [id, portal] of Object.entries(plan.portals)) {
      const bore = new Bore(
        { x: portal.x, z: portal.z, yaw: portal.yaw },
        portal.y,
        APPROACH.map((b) => (b * (portal.turn ?? 1)) as Bend),
      );
      bore.bends.forEach((_, i) => bore.fence(this.walls, i));
      const c = bore.at(bore.length / 2);
      floors.push({
        x: c.x,
        z: c.z,
        r: bore.length * 0.62,
        y: portal.y,
        test: (x, z) => {
          const p = bore.project(x, z);
          return !!p && Math.abs(p.lat) < HALF;
        },
      });
      this.mouths[id] = { id, portal, bore, line: new Route(bore.line(0, bore.length, id === "entry" ? 1.15 : -1.15)) };
    }
    const { entry, exit } = this.mouths,
      a = entry ? [...entry.line.pts].reverse() : [],
      b = exit ? exit.line.pts : [];
    const body = plan.route.filter(([x, z]) =>
      Object.values(this.mouths).every((m) => {
        const p = m.portal;
        return (x - p.x) * Math.sin(p.yaw) + (z - p.z) * Math.cos(p.yaw) < -3 || Math.hypot(x - p.x, z - p.z) > 40;
      }),
    );
    const pts = [...a, ...body, ...b].map((p) => [...p] as P2);
    for (const j of [a.length, a.length + body.length])
      for (let k = 0; k < 14; k++)
        for (let i = Math.max(1, j - 7); i < Math.min(pts.length - 1, j + 7); i++)
          for (const c of [0, 1]) pts[i][c] = pts[i][c] * 0.5 + (pts[i - 1][c] + pts[i + 1][c]) * 0.25;
    this.route = new Route(pts);
    this.open = [entry ? entry.line.length : 0, this.route.length - (exit ? exit.line.length : 0)];
  }
  /** Which tunnel a point is in, and how deep. */
  tunnel(x: number, z: number): { mouth: Mouth; s: number; lat: number; yaw: number } | null {
    for (const m of Object.values(this.mouths)) {
      const p = m.bore.project(x, z);
      if (p && Math.abs(p.lat) < HALF + 0.5) return { mouth: m, ...p };
    }
    return null;
  }
  private far: { x0: number; z0: number; nx: number; nz: number; d: Float32Array } | null = null;
  /** Metres between a point and the nearest thing made to be ridden on. Tunnels count as road. */
  wild(x: number, z: number): number {
    const C = 1.5,
      f = (this.far ??= this.measure(C)),
      u = clamp((x - f.x0) / C - 0.5, 0, f.nx - 1.001),
      v = clamp((z - f.z0) / C - 0.5, 0, f.nz - 1.001),
      i = Math.floor(u),
      j = Math.floor(v),
      a = u - i,
      b = v - j,
      k = j * f.nx + i,
      d = f.d;
    const out = Math.hypot(x - clamp(x, f.x0, f.x0 + f.nx * C), z - clamp(z, f.z0, f.z0 + f.nz * C)),
      here = lerp(lerp(d[k], d[k + 1], a), lerp(d[k + f.nx], d[k + f.nx + 1], a), b) + out;
    return here > 0.5 && this.tunnel(x, z) ? 0 : here;
  }
  /** Two sweeps over a coarse grid: distance from paved ground, good to a few centimetres. */
  private measure(C: number) {
    const [x0, z0, x1, z1] = this.plan.bounds,
      nx = Math.ceil((x1 - x0) / C) + 1,
      nz = Math.ceil((z1 - z0) / C) + 1,
      d = new Float32Array(nx * nz).fill(1e3),
      D = C * Math.SQRT2,
      g = (i: number, j: number) => (i < 0 || j < 0 || i >= nx || j >= nz ? 1e3 : d[j * nx + i]);
    for (let j = 0; j < nz; j++)
      for (let i = 0; i < nx; i++)
        if (/asphalt|sampietrini|sidewalk|travertine/.test(this.ground.surface(x0 + (i + 0.5) * C, z0 + (j + 0.5) * C))) d[j * nx + i] = 0;
    for (let j = 0; j < nz; j++)
      for (let i = 0; i < nx; i++)
        d[j * nx + i] = Math.min(g(i, j), g(i - 1, j) + C, g(i, j - 1) + C, g(i - 1, j - 1) + D, g(i + 1, j - 1) + D);
    for (let j = nz - 1; j >= 0; j--)
      for (let i = nx - 1; i >= 0; i--)
        d[j * nx + i] = Math.min(g(i, j), g(i + 1, j) + C, g(i, j + 1) + C, g(i + 1, j + 1) + D, g(i - 1, j + 1) + D);
    return { x0, z0, nx, nz, d };
  }
  near(id: string, x: number, z: number) {
    const p = this.mouths[id]?.portal;
    return p ? Math.hypot(p.x - x, p.z - z) : Infinity;
  }
}
