// One place in memory: its map, everything drawn on it, and its two tunnels.
import { Color, Group, type Matrix4 } from "three/webgpu";
import type { Bulb } from "../core/bulbs.ts";
import type { Colosseum } from "./colosseum.ts";
import type { Layout } from "./layout.ts";
import type { Level } from "./level.ts";
import { PlaceMap } from "./map.ts";
import type { TunnelKit, TunnelRun } from "./tunnel/kit.ts";
import { SIGN_HEIGHT, SIGN_SIDE, ageSign } from "./tunnel/signs.ts";

export type PlaceName = "borgata" | "sanlorenzo" | "martes" | "minerva" | "colosseo";
/** The age Luca has when you ride out of a place, in the order of the day. */
export const DAY: { name: PlaceName; age: number }[] = [{ name: "borgata", age: 12 }, { name: "sanlorenzo", age: 19 }, { name: "martes", age: 21 }, { name: "minerva", age: 22 }, { name: "colosseo", age: 22 }];
/** The lamps of the tunnel that leaves a place: orange sodium, tired neon, white diodes. Chosen for what waits outside. */
const LAMPS: Record<PlaceName, [number, number, number]> = { borgata: [1, 0.5, 0.15], sanlorenzo: [0.72, 1, 0.78], martes: [1, 0.55, 0.2], minerva: [0.92, 0.97, 1], colosseo: [1, 0.62, 0.28] };
export const lampOf = (place: PlaceName, mouth: string) => { const i = DAY.findIndex((d) => d.name === place) - (mouth === "entry" ? 1 : 0); return new Color(...LAMPS[DAY[(i + DAY.length) % DAY.length].name]); };
const LAYOUTS: Record<PlaceName, () => Promise<{ default: unknown }>> = {
  borgata: () => import("./layouts/borgata.json"), sanlorenzo: () => import("./layouts/sanlorenzo.json"), martes: () => import("./layouts/martes.json"),
  minerva: () => import("./layouts/minerva.json"), colosseo: () => import("./layouts/colosseo.json"),
};
export const loadPlan = async (n: PlaceName) => (await LAYOUTS[n]()).default as Layout;

export class Place extends PlaceMap {
  readonly root = new Group(); readonly runs: Record<string, TunnelRun> = {};
  /** The finished look, once it exists. */
  level: Level | null = null;
  /** Only one of them has it. */
  colosseum: Colosseum | null = null;
  /** Light of lamps that come and go, for whoever moves at a point: adds to twelve colours. */
  lamps: ((x: number, y: number, z: number, out: Color[]) => void) | null = null;
  /** Its street lamps, for whatever shines. */
  readonly bulbs: Bulb[] = [];
  /** How hard the wind pulls at the trees: 0 still, 1 a breeze, 3 before a storm. */
  wind: { value: number } | null = null;
  /** What has to be let go of with the place. */
  readonly leave: (() => void)[] = [];
  /** Whatever changes detail with the distance from the ride. */
  readonly watch: ((x: number, z: number) => void)[] = [];
  /** Where to find the things that a scene is about. */
  readonly spots = new Map<string, Matrix4>();
  /** Still water that shows the place upside down to whoever is within `r` metres of it. */
  pond: { x: number; y: number; z: number; r: number } | null = null;
  constructor(plan: Layout, kit: TunnelKit) {
    super(plan); this.root.name = plan.name;
    for (const m of Object.values(this.mouths)) { const r = (this.runs[m.id] = kit.run(m.bore, lampOf(this.name, m.id), true)); this.root.add(r.root); }
  }
  get name() { return this.plan.name as PlaceName; }
  /** Signs on the wall of a mouth, readable by whoever rides in that direction. */
  sign(id: string, age: number, s: number, inward: boolean) {
    const m = this.mouths[id], p = m.bore.at(s, SIGN_SIDE * (inward ? -1 : 1)), g = ageSign(age);
    g.position.set(p.x, m.portal.y + SIGN_HEIGHT, p.z); g.rotation.y = p.yaw + (inward ? Math.PI + 0.1 : -0.1); this.root.add(g);
  }
  dispose() {
    // materials that outlive the place remember who wore them, and through one sign on a wall they would keep the whole street
    this.root.traverse((o: any) => { if (o.isMesh) o.dispose(); });
    this.leave.forEach((f) => f()); this.root.removeFromParent(); Object.values(this.runs).forEach((r) => r.dispose()); this.level?.dispose();
    this.root.traverse((o: any) => {
      if (!o.isMesh || o.userData.shared) return; o.geometry?.dispose();
      // pictures drawn by hand for this place only: soft stains, splashes, words. Those of the library stay
      for (const m of [o.material].flat()) for (const v of Object.values(m?.userData?.look ?? {}) as any[]) if (v?.isTexture && (v.isDataTexture || v.isCanvasTexture) && v.image?.width > 1 && !v.userData.shared && !m.userData.shared) v.dispose();
      for (const m of [o.material].flat()) if (m && !m.userData?.shared) { for (const v of Object.values(m)) if ((v as any)?.isTexture && !(v as any).userData?.shared) (v as any).dispose(); m.dispose(); }
    });
  }
}
