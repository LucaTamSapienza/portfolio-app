// The Colosseum set in its place: its light falls on the street and on whoever rides by, it lies in the puddles and slides over the paint.
import { Color, Vector3 } from "three/webgpu";
import type { Game } from "../game.ts";
import { loadColosseum } from "./colosseum.ts";
import { HaloSheet } from "./halo.ts";
import type { Place } from "./place.ts";

const MIX = new Color();
/** The stretch of ground where its lamps are felt. */
const YARD: [number, number, number, number] = [-136, -4, 136, 132];

export async function monument(g: Game, p: Place): Promise<boolean> {
  if (!(await g.assets.has("colosseum/colosseum.json"))) return false;
  const water = () => (g.mirror && (g.mirror.on.value as number) > 0 ? g.mirror.y : null), C = await loadColosseum({ ktx2: g.assets.ktx2, kit: g.kit, camera: g.rig.camera, light: g.stage.tier.lod === 1, water });
  C.lamp.value = 1.25; const halo = new HaloSheet(g.stage.renderer, C.pool, YARD, C.cool.value); if (p.level) p.level.light.halo = halo;
  const was = new Float32Array(C.levels.length).fill(-1), v = new Vector3(); let rest = 0, force = 0;
  p.watch.push(() => { C.update(0); if (rest-- > 0) return; if (Math.abs(C.lamp.value - force) > 0.02) was.fill(-1), (force = C.lamp.value); for (let i = 0; i < was.length; i++) if (Math.abs(was[i] - C.levels[i]) > 2e-3) { was.set(C.levels); halo.draw(); rest = 1; return; } });
  const add = (out: Color[], o: number, x: number, y: number, z: number) => {
    C.shine(x, y, z, v).multiplyScalar(C.lamp.value); const w = MIX.copy(C.warm.value).lerp(C.cool.value, 0.6), side = (i: number, e: number) => { if (e > 0) { const c = out[o + i]; c.r += w.r * e; c.g += w.g * e; c.b += w.b * e; } };
    side(0, v.x); side(1, -v.x); side(2, v.y); side(3, v.y * 0.18); side(4, v.z); side(5, -v.z); // a little comes back from the ground
  };
  p.lamps = (x, y, z, out) => { add(out, 0, x, y + 0.6, z); add(out, 6, x, y + 3, z); };
  p.leave.push(() => { halo.dispose(); C.dispose(); }); p.colosseum = C; p.root.add(C.root); return true;
}
