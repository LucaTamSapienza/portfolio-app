// Whoever comes the other way: does he ever scrape a wall, a parked car or the one who rides by the book?
import { readFileSync } from "node:fs";
import { PlaceMap } from "../../src/world/map.ts";
import { otherLane } from "../../src/world/oncoming.ts";
let bad = 0;
// half width, half length, and how far along the road the two can meet
for (const [n, wide, long, meet] of [
  ["borgata", 0.66, 1.42, 100],
  ["martes", 0.88, 2.05, 1e3],
]) {
  const map = new PlaceMap(JSON.parse(readFileSync(new URL(`../../src/world/layouts/${n}.json`, import.meta.url)))),
    lane = otherLane(map);
  let worst = 9,
    at = 0,
    close = 9,
    turn = 0,
    by = 0;
  for (let s = long; s < lane.length - long; s += 0.5) {
    const f = lane.at(s + long * 0.7),
      b = lane.at(s - long * 0.7),
      yaw = Math.atan2(f.x - b.x, f.z - b.z),
      x = (f.x + b.x) / 2,
      z = (f.z + b.z) / 2;
    turn = Math.max(turn, Math.abs(Math.atan2(Math.sin(f.yaw - b.yaw), Math.cos(f.yaw - b.yaw))) / (long * 1.4));
    for (const o of [-long + wide, 0, long - wide]) {
      const h = map.walls.hit(x + Math.sin(yaw) * o, z + Math.cos(yaw) * o, wide + 1),
        d = h ? 1 - h.depth : 1;
      if (d < worst) {
        worst = d;
        at = z;
      }
    }
    const p = map.route.project(x, z);
    if (p.s > map.open[0] + 2 && p.s < Math.min(map.open[1] - 2, map.open[0] + meet))
      if (p.d - wide < close) {
        close = p.d - wide;
        by = z;
      }
  }
  const ok = worst > 0.12 && close > 0.6;
  if (!ok) bad++;
  console.log(
    `${ok ? "ok " : "BAD"} ${n.padEnd(9)} ${lane.length.toFixed(0)} m, nearest wall ${worst.toFixed(2)} m from the side at z ${at.toFixed(0)}, ${close.toFixed(2)} m from the rider's line at z ${by.toFixed(0)}, tightest bend ${(1 / turn).toFixed(1)} m`,
  );
}
process.exit(bad ? 1 : 0);
