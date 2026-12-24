// One place: its plan made solid, the line through it, and the tunnels that join it to the others.
import { Group, Vector2 } from "three/webgpu";
import { wrap } from "../core/math.ts";
import { APPROACH, Bore, HALF, HANDOVER } from "./bore.ts";
import { Colliders } from "./collide.ts";
import { Ground, Route, type Layout, type P2, type Portal } from "./layout.ts";
import { ageSign, type TunnelKit, type TunnelRun } from "./tunnel.ts";

export type PlaceName = "borgata" | "sanlorenzo" | "martes" | "minerva" | "colosseo";
/** The age Luca has when you ride out of a place, in the order of the day. */
export const DAY: { name: PlaceName; age: number }[] = [{ name: "borgata", age: 12 }, { name: "sanlorenzo", age: 19 }, { name: "martes", age: 21 }, { name: "minerva", age: 22 }, { name: "colosseo", age: 22 }];
const LAYOUTS: Record<PlaceName, () => Promise<{ default: unknown }>> = {
  borgata: () => import("./layouts/borgata.json"), sanlorenzo: () => import("./layouts/sanlorenzo.json"), martes: () => import("./layouts/martes.json"),
  minerva: () => import("./layouts/minerva.json"), colosseo: () => import("./layouts/colosseo.json"),
};
export const loadPlan = async (n: PlaceName) => (await LAYOUTS[n]()).default as Layout;

export interface Mouth { id: string; portal: Portal; bore: Bore; run: TunnelRun; line: Route }

export class Place {
  readonly root = new Group();
  readonly ground: Ground; readonly walls: Colliders; readonly route: Route;
  readonly mouths: Record<string, Mouth> = {};
  /** Distances along the route where the open air begins and ends. */
  readonly open: [number, number];
  constructor(readonly plan: Layout, kit: TunnelKit) {
    this.root.name = plan.name;
    const floors: Ground["floors"] = [];
    this.ground = new Ground(plan, floors); this.walls = new Colliders(plan);
    for (const [id, portal] of Object.entries(plan.portals)) {
      const bore = new Bore({ x: portal.x, z: portal.z, yaw: portal.yaw }, portal.y, APPROACH);
      bore.bends.forEach((_, i) => bore.fence(this.walls, i));
      const c = bore.at(bore.length / 2); floors.push({ x: c.x, z: c.z, r: bore.length * 0.62, y: portal.y, test: (x, z) => { const p = bore.project(x, z); return !!p && Math.abs(p.lat) < HALF; } });
      const run = kit.run(bore), side = id === "entry" ? 1.15 : -1.15; this.root.add(run.root);
      this.mouths[id] = { id, portal, bore, run, line: new Route(bore.line(0, bore.length, side)) };
    }
    const { entry, exit } = this.mouths, a = entry ? [...entry.line.pts].reverse() : [], b = exit ? exit.line.pts : [];
    const body = plan.route.filter(([x, z]) => Object.values(this.mouths).every((m) => { const p = m.portal; return (x - p.x) * Math.sin(p.yaw) + (z - p.z) * Math.cos(p.yaw) < -3 || Math.hypot(x - p.x, z - p.z) > 40; }));
    const pts = [...a, ...body, ...b].map((p) => [...p] as P2);
    for (const j of [a.length, a.length + body.length]) for (let k = 0; k < 14; k++) for (let i = Math.max(1, j - 7); i < Math.min(pts.length - 1, j + 7); i++) for (const c of [0, 1]) pts[i][c] = pts[i][c] * 0.5 + (pts[i - 1][c] + pts[i + 1][c]) * 0.25;
    this.route = new Route(pts);
    this.open = [entry ? entry.line.length : 0, this.route.length - (exit ? exit.line.length : 0)];
  }
  get name() { return this.plan.name as PlaceName; }
  /** Signs on the wall of a mouth, readable by whoever rides in that direction. */
  sign(id: string, age: number, s: number, inward: boolean) {
    const m = this.mouths[id], lat = (HALF - 0.32) * (inward ? -1 : 1), p = m.bore.at(s, lat), g = ageSign(age); g.position.set(p.x, m.portal.y + 2.5, p.z); g.rotation.y = p.yaw + (inward ? Math.PI : 0) + (inward ? 0.5 : -0.5); this.root.add(g);
  }
  /** Where a point stands with respect to the tunnels: which one, and how deep. */
  tunnel(x: number, z: number): { mouth: Mouth; s: number; lat: number; yaw: number } | null {
    for (const m of Object.values(this.mouths)) { const p = m.bore.project(x, z); if (p && Math.abs(p.lat) < HALF + 0.5) return { mouth: m, ...p }; }
    return null;
  }
  near(id: string, x: number, z: number) { const p = this.mouths[id]?.portal; return p ? Math.hypot(p.x - x, p.z - z) : Infinity; }
  dispose() {
    this.root.removeFromParent();
    this.root.traverse((o: any) => { if (o.isMesh && !o.userData.shared) { if (!o.userData.sharedGeometry) o.geometry?.dispose(); for (const m of [o.material].flat()) if (m && !m.userData?.shared) { for (const v of Object.values(m)) if ((v as any)?.isTexture && !(v as any).userData?.shared) (v as any).dispose(); m.dispose(); } o.dispose?.(); } });
    Object.values(this.mouths).forEach((m) => m.run.dispose());
  }
}
export const HAND = HANDOVER;
/** Direction of a yaw as a vector on the plan. */
export const dir = (yaw: number) => new Vector2(Math.sin(yaw), Math.cos(yaw));
export const facing = (from: { x: number; z: number; yaw: number }, x: number, z: number) => wrap(Math.atan2(x - from.x, z - from.z) - from.yaw);
