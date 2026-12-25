// A place without its looks: where you can ride, what stops you, and the tunnels that lead away.
// Nothing here needs a screen, so it can be tested in a second.
import { APPROACH, Bore, HALF, type Bend } from "./bore.ts";
import { Colliders } from "./collide.ts";
import { Ground, Route, type Layout, type P2, type Portal } from "./layout.ts";

export interface Mouth { id: string; portal: Portal; bore: Bore; line: Route }

export class PlaceMap {
  readonly ground: Ground; readonly walls: Colliders; readonly route: Route; readonly mouths: Record<string, Mouth> = {};
  /** Distances along the route where the open air begins and ends. */
  readonly open: [number, number];
  constructor(readonly plan: Layout) {
    const floors: Ground["floors"] = [];
    this.ground = new Ground(plan, floors); this.walls = new Colliders(plan);
    for (const [id, portal] of Object.entries(plan.portals)) {
      const bore = new Bore({ x: portal.x, z: portal.z, yaw: portal.yaw }, portal.y, APPROACH.map((b) => (b * (portal.turn ?? 1)) as Bend)); bore.bends.forEach((_, i) => bore.fence(this.walls, i));
      const c = bore.at(bore.length / 2); floors.push({ x: c.x, z: c.z, r: bore.length * 0.62, y: portal.y, test: (x, z) => { const p = bore.project(x, z); return !!p && Math.abs(p.lat) < HALF; } });
      this.mouths[id] = { id, portal, bore, line: new Route(bore.line(0, bore.length, id === "entry" ? 1.15 : -1.15)) };
    }
    const { entry, exit } = this.mouths, a = entry ? [...entry.line.pts].reverse() : [], b = exit ? exit.line.pts : [];
    const body = plan.route.filter(([x, z]) => Object.values(this.mouths).every((m) => { const p = m.portal; return (x - p.x) * Math.sin(p.yaw) + (z - p.z) * Math.cos(p.yaw) < -3 || Math.hypot(x - p.x, z - p.z) > 40; }));
    const pts = [...a, ...body, ...b].map((p) => [...p] as P2);
    for (const j of [a.length, a.length + body.length]) for (let k = 0; k < 14; k++) for (let i = Math.max(1, j - 7); i < Math.min(pts.length - 1, j + 7); i++) for (const c of [0, 1]) pts[i][c] = pts[i][c] * 0.5 + (pts[i - 1][c] + pts[i + 1][c]) * 0.25;
    this.route = new Route(pts); this.open = [entry ? entry.line.length : 0, this.route.length - (exit ? exit.line.length : 0)];
  }
  /** Which tunnel a point is in, and how deep. */
  tunnel(x: number, z: number): { mouth: Mouth; s: number; lat: number; yaw: number } | null {
    for (const m of Object.values(this.mouths)) { const p = m.bore.project(x, z); if (p && Math.abs(p.lat) < HALF + 0.5) return { mouth: m, ...p }; }
    return null;
  }
  near(id: string, x: number, z: number) { const p = this.mouths[id]?.portal; return p ? Math.hypot(p.x - x, p.z - z) : Infinity; }
}
