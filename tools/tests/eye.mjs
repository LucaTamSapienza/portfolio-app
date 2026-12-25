// The eye behind the rider, without a screen: does it ever jerk, sway from one shoulder to the other, or look through a wall?
import { readFileSync } from "node:fs";
import { CameraRig } from "../../src/actors/camera.ts";
import { Director } from "../../src/actors/director.ts";
import { Instinct } from "../../src/actors/instinct.ts";
import { Autopilot, Scooter } from "../../src/actors/scooter.ts";
import { PlaceMap } from "../../src/world/map.ts";

const hours = readFileSync(new URL("../../src/world/hours.ts", import.meta.url), "utf8"), shoulder = (n) => +(new RegExp(`\\n  ${n}: \\{[^\\n]*?side: (-?1)`).exec(hours)?.[1] ?? -1);
const all = process.argv.includes("--all"), DEG = 180 / Math.PI, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)); let bad = 0;
const rng = (s) => () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296), still = { dragging: false, look: () => [0, 0, 0] };
for (const n of ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"]) for (const how of ["alone", "as a film", "by hand"]) for (const aspect of [1.6, 0.46]) {
  const map = new PlaceMap(JSON.parse(readFileSync(new URL(`../../src/world/layouts/${n}.json`, import.meta.url)))), b = new Scooter(), ai = new Autopilot(), hands = new Instinct(), rig = new CameraRig(), film = new Director(), r = rng(77), dt = 1 / 120;
  const from = map.open[0] + 1, to = map.open[1] - 2, a = map.route.at(from); b.place(a.x, a.z, a.yaw, map.ground); b.engineOn = true; ai.s = from; rig.riding = how === "by hand"; rig.side = shoulder(n);
  const sub = () => ({ x: b.x, y: b.y, z: b.z, yaw: b.yaw, speed: b.speed, yawRate: b.yawRate, lean: b.lean, accel: b.accel, rattle: 0, walking: false }); rig.snap(sub()); let t = 0, s = from, steer = 0, left = 0.8, last = null, i = 0, idle = 0, fresh = 0; const seen = [];
  while (t < 110 && s < to) {
    let c; if (how !== "by hand") { c = ai.drive(b, map.route, dt); s = ai.s; } else { if ((left -= dt) <= 0) { steer = steer ? 0 : r() < 0.5 ? -1 : 1; left = steer ? 0.12 + r() * 0.4 : 0.4 + r() * 1.5; } c = hands.guide(b, { throttle: 1, steer, brake: false }, map, s, dt); const p = map.route.project(b.x, b.z, s, 45); s = p.d < 30 ? p.s : s; }
    b.step(dt, c, map.ground, map.walls); t += dt; idle = Math.abs(b.speed) < 0.4 && t > 2 ? idle + dt : 0; if (idle > 2.2 || map.wild(b.x, b.z) > 9) { const q = map.route.at(s); b.place(q.x, q.z, q.yaw, map.ground); rig.snap(sub()); last = null; fresh = 0; idle = 0; continue; } fresh += dt;
    if (++i % 2) continue; const v = sub(); if (how === "as a film") { film.update(dt * 2, n, s - map.open[0], true, map.route, map.open[0], map.walls, aspect < 1); rig.cine = film.look; } rig.update(dt * 2, v, still, map.ground, map.walls, aspect); const e = rig.camera.matrixWorld.elements, yaw = Math.atan2(-e[8], -e[10]), pitch = Math.asin(-e[9]), p = rig.camera.position, dx = p.x - v.x, dz = p.z - v.z;
    const now = { t, s, yaw, pitch, across: dx * Math.cos(v.yaw) - dz * Math.sin(v.yaw), back: -(dx * Math.sin(v.yaw) + dz * Math.cos(v.yaw)), up: p.y - v.y, rel: wrap(yaw - v.yaw), ride: b.yawRate, v: b.speed, behind: 0 }; if (b.impact > 0.1) fresh = 0; now.fresh = fresh; const free = map.walls.clear(v.x, v.z, p.x, p.z, true); if (free < 1) now.behind = (last?.behind ?? 0) + dt * 2;
    if (last) { now.w = wrap(yaw - last.yaw) / (dt * 2); now.vp = (pitch - last.pitch) / (dt * 2); } last = now; seen.push(now);
  }
  // the far side of a wall is not drawn, so a quarter of a second behind one is a blink. A jerk: the turn of the eye changes by a lot in a tenth of a second. A sway: it leaves the rider's back and returns, more than once in three seconds, on a straight road, at a real speed. A crash may shake it
  const at = (l) => [...new Set(l.map((q) => Math.round((q.s - map.open[0]) / 4) * 4))].join(" "), k = 6, jerk = seen.filter((q, j) => j > 40 && q.fresh > 0.4 && Math.abs(q.w - seen[j - k].w) * DEG > 34), nod = seen.filter((q, j) => j > 40 && q.fresh > 0.4 && Math.abs(q.vp - seen[j - k].vp) * DEG > 26), wall = seen.filter((q) => q.behind > 0.25);
  const sway = []; for (let j = 180; j < seen.length; j += 12) { const w = seen.slice(j - 180, j); if (w.some((q) => Math.abs(q.ride) > 0.22 || q.v < 3)) continue; let turns = 0, dir = 0, lo = w[0].across, hi = lo; for (const q of w) { if (q.across > hi) hi = q.across; if (q.across < lo) lo = q.across; if (dir >= 0 && hi - q.across > 0.32) { if (dir) turns++; dir = -1; lo = q.across; hi = q.across; } else if (dir <= 0 && q.across - lo > 0.32) { if (dir) turns++; dir = 1; hi = q.across; lo = q.across; } } if (turns > 1) sway.push(seen[j]); }
  const near = Math.min(...seen.map((q) => Math.hypot(q.back, q.across))), low = Math.min(...seen.map((q) => q.up)), high = Math.max(...seen.map((q) => q.up)), ok = !jerk.length && !nod.length && !sway.length && !wall.length; if (!ok) bad++;
  if (!ok || all) console.log(`${ok ? "ok " : "BAD"} ${n.padEnd(11)} ${how.padEnd(9)} ${aspect > 1 ? "wide" : "tall"}  ${t.toFixed(0)}s, turn up to ${Math.max(...seen.map((q) => Math.abs(q.w ?? 0))).toFixed(2)} rad/s, eye ${near.toFixed(2)} m behind at the closest, ${low.toFixed(2)}-${high.toFixed(2)} m high${jerk.length ? `; jerks at ${at(jerk)}` : ""}${nod.length ? `; nods at ${at(nod)}` : ""}${sway.length ? `; sways at ${at(sway)}` : ""}${wall.length ? `; behind a wall at ${at(wall)}` : ""}`);
}
console.log(bad ? `${bad} rides of 30 with something to look at` : "ok  the eye: thirty rides, no jerks, no swaying, never behind a wall");
process.exit(bad ? 1 : 0);
