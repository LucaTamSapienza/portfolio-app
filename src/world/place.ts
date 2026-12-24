// One place in memory: its map, everything drawn on it, and its two tunnels.
import { Group } from "three/webgpu";
import type { Layout } from "./layout.ts";
import type { Level } from "./level.ts";
import { PlaceMap } from "./map.ts";
import { SIGN_HEIGHT, SIGN_SIDE, ageSign, type TunnelKit, type TunnelRun } from "./tunnel.ts";

export type PlaceName = "borgata" | "sanlorenzo" | "martes" | "minerva" | "colosseo";
/** The age Luca has when you ride out of a place, in the order of the day. */
export const DAY: { name: PlaceName; age: number }[] = [{ name: "borgata", age: 12 }, { name: "sanlorenzo", age: 19 }, { name: "martes", age: 21 }, { name: "minerva", age: 22 }, { name: "colosseo", age: 22 }];
const LAYOUTS: Record<PlaceName, () => Promise<{ default: unknown }>> = {
  borgata: () => import("./layouts/borgata.json"), sanlorenzo: () => import("./layouts/sanlorenzo.json"), martes: () => import("./layouts/martes.json"),
  minerva: () => import("./layouts/minerva.json"), colosseo: () => import("./layouts/colosseo.json"),
};
export const loadPlan = async (n: PlaceName) => (await LAYOUTS[n]()).default as Layout;

export class Place extends PlaceMap {
  readonly root = new Group(); private runs: TunnelRun[] = [];
  /** The finished look, once it exists. */
  level: Level | null = null;
  constructor(plan: Layout, kit: TunnelKit) {
    super(plan); this.root.name = plan.name;
    for (const m of Object.values(this.mouths)) { const r = kit.run(m.bore); this.runs.push(r); this.root.add(r.root); }
  }
  get name() { return this.plan.name as PlaceName; }
  /** Signs on the wall of a mouth, readable by whoever rides in that direction. */
  sign(id: string, age: number, s: number, inward: boolean) {
    const m = this.mouths[id], p = m.bore.at(s, SIGN_SIDE * (inward ? -1 : 1)), g = ageSign(age);
    g.position.set(p.x, m.portal.y + SIGN_HEIGHT, p.z); g.rotation.y = p.yaw + (inward ? Math.PI + 0.1 : -0.1); this.root.add(g);
  }
  dispose() {
    this.root.removeFromParent(); this.runs.forEach((r) => r.dispose()); this.level?.dispose();
    this.root.traverse((o: any) => {
      if (!o.isMesh || o.userData.shared) return; o.geometry?.dispose();
      for (const m of [o.material].flat()) if (m && !m.userData?.shared) { for (const v of Object.values(m)) if ((v as any)?.isTexture && !(v as any).userData?.shared) (v as any).dispose(); m.dispose(); }
      if (o.isInstancedMesh) o.dispose();
    });
  }
}
