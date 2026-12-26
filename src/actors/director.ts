// Who holds the camera when nobody holds the handlebars. The eye behind the rider is for riding; whoever just watches deserves a film: it
// comes round to his side when there is something painted on a wall, goes down to the ground under an aqueduct, and is back behind
// him before every bend. The moment somebody takes the bars it is only an eye again.
import type { Colliders } from "../world/collide.ts";
import type { Route } from "../world/layout.ts";
import type { PlaceName } from "../world/place.ts";
import { smooth } from "../core/math.ts";

/** Metres of the ride under the open sky, below zero in the tunnel that leads there. `yaw`: how far round it goes, positive to look at what is on his left. `low`: metres down, `up`: radians the
 *  picture looks higher, `side`: metres of road left in front of him, `lens`: degrees more or less. */
interface Take {
  from: number;
  to: number;
  yaw: number;
  dist?: number;
  low?: number;
  up?: number;
  side?: number;
  lens?: number;
  /** Metres it needs to begin and to end, where one goes at walking pace. */ ease?: number;
}
export const TAKES: Record<PlaceName, Take[]> = {
  borgata: [
    // from the first metre on: straight from behind her head is in front of his helmet, and nobody sees that there is a cat in the bag
    { from: -14, to: 62, yaw: -0.38, dist: 1, low: 0.26, side: 0.25, lens: -4, ease: 16 },
    // down by the wheel, with the sun coming along the road
    { from: 58, to: 104, yaw: -0.2, dist: 0.82, low: 0.6, up: 0.1, side: 0.3, lens: 3 },
    { from: 148, to: 190, yaw: -0.68, dist: 1.02, low: 0.32, side: 0.45, lens: -6, ease: 14 },
    { from: 236, to: 292, yaw: -0.52, dist: 1.02, low: 0.24, side: 0.3, lens: -4 },
    { from: 316, to: 362, yaw: -0.3, dist: 1.12, low: 0.52, up: 0.13, side: 0.3, lens: 3 },
  ],
  sanlorenzo: [
    { from: -118, to: -52, yaw: 0.55, dist: 0.98, low: 0.25, side: -0.35, lens: -4 },
    { from: 10, to: 50, yaw: 0.5, dist: 1, low: 0.1, side: -0.3, lens: -3 },
    { from: 54, to: 114, yaw: -0.62, dist: 0.8, low: 0.16, side: 0.35, lens: 3 },
    { from: 112, to: 184, yaw: 0.05, dist: 1.2, low: 0.42, up: 0.17, side: -0.2, lens: 5 },
    // the storm is three pictures and not one: the whole street from above, with everything that flies in it; him from the side, against the lamps; the wheel in the water
    { from: 198, to: 240, yaw: 0.3, dist: 1.5, low: -0.8, up: -0.03, side: -0.25, lens: 4, ease: 14 },
    { from: 232, to: 274, yaw: 0.92, dist: 0.95, low: 0.4, side: -0.5, lens: -4, ease: 14 },
    { from: 274, to: 320, yaw: -0.26, dist: 0.78, low: 0.62, up: 0.09, side: 0.3, lens: 3 },
  ],
  martes: [
    { from: -118, to: -52, yaw: -0.55, dist: 0.98, low: 0.25, side: 0.35, lens: -4 },
    { from: 12, to: 58, yaw: -0.74, dist: 0.98, low: 0.34, side: 0.5, lens: -5, ease: 15 },
    // where the row of parked cars ends the eye goes round to his other side: him, the dome, the sun and the starlings in one picture
    { from: 64, to: 105, yaw: 0.56, dist: 0.98, low: 0.5, up: 0.1, side: -0.3, lens: -1, ease: 14 },
    { from: 126, to: 168, yaw: -0.72, dist: 1.04, low: 0.24, side: 0.55, lens: -5 },
    { from: 182, to: 236, yaw: -0.5, dist: 1.02, low: 0.4, side: 0.3, lens: -4 },
  ],
  minerva: [
    { from: -118, to: -52, yaw: 0.55, dist: 0.98, low: 0.25, side: -0.35, lens: -4 },
    { from: 8, to: 44, yaw: -0.4, dist: 1.06, low: 0.4, up: 0.04, side: 0.35, lens: -3 },
    { from: 122, to: 176, yaw: 0.75, dist: 1.06, low: 0.3, side: -0.6, lens: -5 },
  ],
  colosseo: [
    { from: -118, to: -52, yaw: -0.55, dist: 0.98, low: 0.25, side: 0.35, lens: -4 },
    // out of the tunnel, and there it is. From right behind him the cat's head was in front of his helmet: two heads made one that was nobody's
    { from: -14, to: 52, yaw: -0.24, dist: 1, low: 0.12, side: 0.42, ease: 12 },
    // three names, three ways to read them: from beside the wheel, from across the square, and over the shoulder of a cat who is reading too.
    // They cross, one into the other: to go home in between would rock the picture. From the fourth on the eye rides behind him again
    { from: 256, to: 296, yaw: 0.16, dist: 0.8, low: 0.62, up: 0.1, side: -0.35, lens: 3, ease: 8 },
    { from: 286, to: 317, yaw: 0.2, dist: 1.5, low: -0.75, up: -0.03, side: -0.2, lens: 5, ease: 8 },
    { from: 309, to: 338, yaw: 0.2, dist: 0.62, low: 0.02, up: 0.05, side: -0.3, lens: -3, ease: 8 },
  ],
};
/** Metres a take needs to begin and to end: always slower than the eye notices. */
const EASE = 20,
  AHEAD = [0, 6, 13] as const,
  BACK = 3.75;

export interface Look {
  yaw: number;
  side: number;
  dist: number;
  height: number;
  fov: number;
  up: number;
}
const REST: Look = { yaw: 0, side: 0, dist: 1, height: 0, fov: 0, up: 0 };
/** What a film is shot with: a longer lens from further back, looking up a little. He stays as large as he was, the city behind him grows by a third, and half of the empty road
 *  is gone. Whoever rides keeps the wide one: it is what makes the speed. The Colosseum is too high for a long lens and has its own idea of what to look at. */
export const LONG = {
  dist: 0.28,
  fov: -10,
  up: 0.05,
  much: { borgata: 1, sanlorenzo: 1, martes: 1, minerva: 1, colosseo: 0.5 } as Record<PlaceName, number>,
  tall: 0.4,
};

export class Director {
  /** What the camera should add to its own idea. */
  readonly look: Look = { ...REST };
  private alone = 0;
  /** Whether there is room for each of the takes that are on, and seconds before looking again: a car in the way of one says nothing of the next. */ private rooms =
    new Map<Take, { free: boolean; wait: number }>();
  update(dt: number, place: PlaceName | undefined, s: number, on: boolean, route: Route, open: number, walls: Colliders, tall: boolean) {
    this.alone = on ? this.alone + dt : 0;
    const L = this.look;
    Object.assign(L, REST);
    if (this.alone < 1.2 || !place) return;
    const long = LONG.much[place] * (tall ? LONG.tall : 1);
    L.dist += LONG.dist * long;
    L.fov += LONG.fov * long;
    L.up += LONG.up * long;
    const on_ = TAKES[place].filter((t) => s > t.from && s < t.to),
      much = (t: Take) => {
        const e = t.ease ?? EASE;
        return smooth(t.from, t.from + e, s) * smooth(t.to, t.to - e, s);
      };
    for (const t of this.rooms.keys()) if (!on_.includes(t)) this.rooms.delete(t);
    // what is parked round the corner of the frame is seen before the eye gets there, a take that is almost over is not begun,
    // and once it has given up it thinks about it for a while: a line of parked cars must not rock the picture
    const free = (t: Take) =>
      AHEAD.every((f) => {
        if (s + f > t.to) return true;
        const a = route.at(s + open + f),
          y = a.yaw + t.yaw,
          d = BACK * ((t.dist ?? 1) + LONG.dist * long) + 0.35,
          q = t.side ?? 0,
          x = Math.sin(y),
          z = Math.cos(y);
        return walls.clear(a.x, a.z, a.x + z * q - x * d, a.z - x * q - z * d) === 1;
      });
    for (const t of on_) {
      let r = this.rooms.get(t);
      if (!r) this.rooms.set(t, (r = { free: true, wait: 0 }));
      if ((r.wait -= dt) < 0) {
        r.free = (r.free || s < t.to - (t.ease ?? EASE + 26)) && free(t);
        r.wait = r.free ? 0.2 : 2.6;
      }
    }
    const k = tall ? 0.62 : 1;
    for (const t of on_) {
      const w = this.rooms.get(t)!.free ? much(t) : 0;
      L.yaw += t.yaw * w * k;
      L.side += (t.side ?? 0) * w * k * k;
      L.dist += ((t.dist ?? 1) - 1) * w;
      L.height -= (t.low ?? 0) * w * k;
      L.fov += (t.lens ?? 0) * w;
      L.up += (t.up ?? 0) * w;
    }
  }
}
