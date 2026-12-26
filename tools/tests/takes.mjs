// The camera of the film needs room: where a take goes round to one side, nothing may be parked there. A take that is refused costs nothing to the machine and a lot to
// the film, and nobody notices: for a week the first street of the game was shot from behind, start to end.
import { readFileSync } from "node:fs";
import { Colliders } from "../../src/world/collide.ts";
import { Route } from "../../src/world/layout.ts";
import { LONG, TAKES } from "../../src/actors/director.ts";

const read = (place) => JSON.parse(readFileSync(new URL(`../../src/world/layouts/${place}.json`, import.meta.url), "utf8"));
let bad = 0,
  all = 0;
for (const [place, takes] of Object.entries(TAKES)) {
  const plan = read(place),
    route = new Route(plan.route),
    walls = new Colliders(plan);
  for (const t of takes) {
    if (t.to < 0) continue;
    all++;
    const d = 3.75 * ((t.dist ?? 1) + LONG.dist * LONG.much[place]) + 0.35,
      q = t.side ?? 0,
      shut = [];
    for (let s = t.from; s <= t.to; s++) {
      const a = route.at(s),
        y = a.yaw + t.yaw,
        x = Math.sin(y),
        z = Math.cos(y);
      if (walls.clear(a.x, a.z, a.x + z * q - x * d, a.z - x * q - z * d) < 1) shut.push(s);
    }
    if (shut.length) {
      bad++;
      console.log(
        `${place} ${t.from}-${t.to}, yaw ${t.yaw}: something is in the way at ${shut.slice(0, 8).join(", ")}${shut.length > 8 ? "..." : ""} m`,
      );
    }
  }
}
console.log(bad ? `${bad} takes of ${all} have no room` : `${all} takes, all of them have room`);
process.exit(bad ? 1 : 0);
