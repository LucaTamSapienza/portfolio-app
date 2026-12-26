// The iron at the mouth of a tunnel answers twice to whoever rides over it: once for each wheel.
import { clamp } from "../core/math.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import { HALF } from "../world/bore.ts";
import type { Place } from "../world/place.ts";

const AXLE = 0.667;
export const threshold: PlayMaker = (g: Game, place: Place): Play => {
  const wheels = Object.values(place.mouths).flatMap(({ portal: q }) => [AXLE, -AXLE].map((e) => ({ q, e, was: NaN })));
  return {
    spots: [],
    update() {
      const b = g.rider.bike,
        s = Math.sin(b.yaw),
        c = Math.cos(b.yaw);
      for (const w of wheels) {
        const dx = b.x + s * w.e - w.q.x,
          dz = b.z + c * w.e - w.q.z,
          S = Math.sin(w.q.yaw),
          C = Math.cos(w.q.yaw),
          d = dx * S + dz * C + 0.1,
          lat = dx * C - dz * S,
          was = w.was;
        w.was = d;
        if (was * d < 0 && Math.abs(d - was) < 2 && Math.abs(lat) < HALF && Math.abs(b.speed) > 0.6)
          g.sound.hit("grate", clamp(Math.abs(b.speed) / 11, 0.15, 1));
      }
    },
  };
};
