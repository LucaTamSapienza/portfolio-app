// Rides every place alone, without a screen: does the way through hold, is anything ever hit, does anybody get stuck?
import { readFileSync } from "node:fs";
import { Autopilot, Scooter } from "../../src/actors/scooter.ts";
import { PlaceMap } from "../../src/world/map.ts";

let bad = 0;
for (const n of ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"]) {
  const map = new PlaceMap(JSON.parse(readFileSync(new URL(`../../src/world/layouts/${n}.json`, import.meta.url)))),
    b = new Scooter(),
    ai = new Autopilot(),
    dt = 1 / 120;
  const a = map.route.at(2);
  b.place(a.x, a.z, a.yaw, map.ground);
  b.engineOn = true;
  let t = 0,
    off = 0,
    hits = 0,
    still = 0,
    lean = 0,
    where = [],
    sum = 0;
  while (t < 240 && ai.s < map.route.length - 6) {
    const c = ai.drive(b, map.route, dt);
    b.step(dt, c, map.ground, map.walls);
    t += dt;
    const p = map.route.project(b.x, b.z, ai.s);
    off = Math.max(off, p.d);
    lean = Math.max(lean, Math.abs(b.lean));
    sum += b.speed * dt;
    if (b.impact > 0.02) {
      hits++;
      where.push(Math.round(ai.s));
    }
    if (b.speed < 0.3 && t > 3) {
      still += dt;
      if (still > 3) {
        where.push(`stuck at ${Math.round(ai.s)}`);
        break;
      }
    } else still = 0;
  }
  const ok = ai.s > map.route.length - 7 && hits === 0;
  if (!ok) bad++;
  console.log(
    `${ok ? "ok " : "BAD"} ${n.padEnd(11)} ${t.toFixed(0)}s for ${map.route.length.toFixed(0)} m, average ${(sum / t).toFixed(1)} m/s, furthest from the line ${off.toFixed(2)} m, lean up to ${((lean * 180) / Math.PI).toFixed(0)} deg, hits ${hits} ${[...new Set(where)].slice(0, 8).join(" ")}`,
  );
}
process.exit(bad ? 1 : 0);
