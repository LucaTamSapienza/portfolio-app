// Somebody who has never held these bars: full throttle and random taps left and right. Do they still get there, and how hard do they hit?
import { readFileSync } from "node:fs";
import { Instinct } from "../../src/actors/instinct.ts";
import { Scooter } from "../../src/actors/scooter.ts";
import { PlaceMap } from "../../src/world/map.ts";

const RUNS = 6,
  alone = process.argv.includes("--alone");
let bad = 0;
const rng = (s) => () => (s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296;
for (const n of ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"]) {
  const plan = JSON.parse(readFileSync(new URL(`../../src/world/layouts/${n}.json`, import.meta.url))),
    dt = 1 / 120;
  let hard = 0,
    soft = 0,
    stuck = 0,
    lost = 0,
    arrived = 0,
    far = 0,
    time = 0,
    worst = 0,
    sum = 0;
  const ends = [],
    where = {};
  for (let run = 0; run < RUNS; run++) {
    const map = new PlaceMap(plan),
      b = new Scooter(),
      hands = new Instinct(),
      r = rng(run * 977 + 5),
      from = map.open[0] + 3,
      to = map.open[1] - 3,
      a = map.route.at(from);
    b.place(a.x, a.z, a.yaw, map.ground);
    b.engineOn = true;
    let t = 0,
      s = from,
      steer = 0,
      left = 0.8,
      still = 0,
      hit = 0;
    while (t < 90 && s < to) {
      if ((left -= dt) <= 0) {
        steer = steer ? 0 : r() < 0.5 ? -1 : 1;
        left = steer ? 0.12 + r() * (r() < 0.2 ? 1.3 : 0.45) : 0.35 + r() * 1.5;
      }
      const raw = { throttle: 1, steer, brake: false },
        c = alone ? raw : hands.guide(b, raw, map, s, dt);
      b.step(dt, c, map.ground, map.walls);
      t += dt;
      sum += b.speed * dt;
      const p = map.route.project(b.x, b.z, s, 45);
      s = p.d < 30 ? p.s : map.route.project(b.x, b.z).s;
      far = Math.max(far, p.d);
      hit -= dt;
      if (b.impact > 0.02 && hit <= 0) {
        hit = 0.5;
        worst = Math.max(worst, b.impact);
        if (b.impact > 0.2) {
          const k = Math.round((s - map.open[0]) / 5) * 5;
          where[k] = (where[k] ?? 0) + 1;
        }
        if (b.impact > 0.2) hard++;
        else soft++;
      }
      if (map.wild(b.x, b.z) > 9) {
        lost++;
        const q = map.route.at(s);
        b.place(q.x, q.z, q.yaw, map.ground);
      }
      still = Math.abs(b.speed) < 0.4 && t > 2 ? still + dt : 0;
      if (still > 2.2) {
        stuck++;
        const q = map.route.at(s);
        b.place(q.x, q.z, q.yaw, map.ground);
        still = 0;
      }
    }
    time += t;
    if (s >= to) arrived++;
    else ends.push(`${(s - from).toFixed(0)}m${Math.cos(b.yaw - map.route.at(s).yaw) < 0 ? "back" : ""}`);
  }
  const per = (60 / time) * 1,
    ok = hard * per < 2 && stuck * per < 0.7;
  if (!ok) bad++;
  console.log(
    `${ok ? "ok " : "BAD"} ${n.padEnd(11)} arrived ${arrived}/${RUNS}, a minute: ${(hard * per).toFixed(2)} hard hits, ${(soft * per).toFixed(2)} brushes, ${(stuck * per).toFixed(2)} rescues, ${(lost * per).toFixed(2)} lost; worst ${worst.toFixed(2)}, furthest ${far.toFixed(0)} m, ${(sum / time).toFixed(1)} m/s ${ends.join(" ")} | ${Object.entries(
      where,
    )
      .filter(([, n]) => n > 1)
      .map(([k, n]) => `${k}:${n}`)
      .join(" ")}`,
  );
}
process.exit(bad ? 1 : 0);
