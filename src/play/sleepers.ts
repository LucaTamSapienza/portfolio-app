// It is dawn and the street is asleep. A horn under the windows does what a horn under the windows does.
import { Vector3 } from "three/webgpu";
import { clamp, rng } from "../core/math.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";

/** Windows that let light out: shutters open or half down, never closed. */
const AWAKE = /^win_(small|.*_(r0(\.\d+)?|bars|s(2\.95_2\.95|2\.7_3\.0|1\.9_2\.6|0_2\.9)))$/;
/** Seconds before somebody finds the switch, and before they give up and go back to bed. */
const REACH = 0.55,
  BED = 22;
/** A bulb indoors, bright enough to be seen from a street where the sky is already awake. */
const LAMP = 13,
  AT = new Vector3();
interface Pane {
  id: number;
  x: number;
  y: number;
  z: number;
  yaw: number;
  on: 0 | 1 | 2 | 3;
  k: number;
  warm: number;
}

export const sleepers: PlayMaker = (g: Game, place: Place): Play => {
  const level = place.level;
  if (!level) return { spots: [] };
  const r = rng(77),
    all = level.rooms(AWAKE, -999, -999, 999, 999).map((id): Pane => ({ id, ...level.where(id), on: 0, k: 0, warm: r() })),
    up = new Set<Pane>();
  let honks = 0;
  const houses = place.plan.buildings.map((b) => ({ poly: b.poly, top: b.y + b.floors * 3.2 }));
  /** Whether a house stands between the eye and a window. */
  const hidden = (w: Pane, x: number, y: number, z: number) => {
    const ax = w.x + Math.sin(w.yaw) * 0.6,
      az = w.z + Math.cos(w.yaw) * 0.6,
      dx = x - ax,
      dz = z - az;
    return houses.some(({ poly, top }) =>
      poly.some(([px, pz], i) => {
        const [qx, qz] = poly[(i + 1) % poly.length],
          ex = qx - px,
          ez = qz - pz,
          D = dx * ez - dz * ex;
        if (Math.abs(D) < 1e-6) return false;
        const t = ((px - ax) * ez - (pz - az) * ex) / D,
          u = ((px - ax) * dz - (pz - az) * dx) / D;
        return t > 0 && t < 1 && u > 0 && u < 1 && w.y + 0.7 + (y - w.y - 0.7) * t < top;
      }),
    );
  };
  /** The one that will be noticed: turned to us, big, near the middle of the picture and not under the words in its corners. */
  const next = () => {
    const c = g.rig.camera,
      { x, y, z } = c.position;
    let best: Pane | null = null,
      most = 0;
    for (const w of all) {
      if (w.on) continue;
      const dx = w.x - x,
        dz = w.z - z,
        d = Math.hypot(dx, dz),
        size = -(dx * Math.sin(w.yaw) + dz * Math.cos(w.yaw)) / d ** 2.4;
      if (d < 7 || d > 62 || size <= 0) continue;
      AT.set(w.x, w.y + 0.7, w.z).project(c);
      if (Math.abs(AT.x) > 0.93 || AT.z > 1 || (AT.y > 0.66 && Math.abs(AT.x) > 0.5)) continue;
      const much = size * Math.exp(-((AT.x / 0.62) ** 2));
      if (much > most && !hidden(w, x, y, z)) {
        most = much;
        best = w;
      }
    }
    return best;
  };
  const horn = g.input.on("horn", async () => {
    if (g.journey.open < 0.9 || up.size > 6) return;
    const w = next();
    if (!w) return;
    const n = ++honks;
    w.on = 1;
    up.add(w);
    await g.clock.wait(REACH + r() * 0.45);
    w.on = 2;
    if (n === 1 || r() < 0.4) void g.clock.wait(0.5 + r()).then(() => g.sound.bark(w));
    if (n === 1) void g.clock.wait(0.9).then(() => g.hud.say("Sorry."));
    if (n === 5) void g.clock.wait(0.9).then(() => g.hud.say("Now the whole street is up."));
    await g.clock.wait(BED + r() * 9);
    w.on = 3;
    await g.clock.wait(1);
    w.on = 0;
    up.delete(w);
  });
  return {
    spots: [],
    update(dt) {
      for (const w of up) {
        // an old bulb: it catches, dips once, then stays
        const to = w.on === 2 ? 1 : 0,
          was = w.k;
        w.k = clamp(w.k + Math.sign(to - w.k) * dt * (to ? 5 : 14), 0, 1);
        if (w.k === was) continue;
        const k = w.k * (w.k > 0.35 && w.k < 0.6 && to ? 0.25 : 1) * LAMP;
        level.glow(w.id, k, (0.37 - 0.07 * w.warm) * k, (0.085 - 0.045 * w.warm) * k);
      }
    },
    dispose() {
      horn();
      for (const w of up) level.glow(w.id, 0, 0, 0);
    },
  };
};
