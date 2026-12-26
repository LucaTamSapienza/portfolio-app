// The eye behind the rider, without a screen: does it ever jerk, sway from one shoulder to the other, look through a wall, or cut a parked car open?
import { readFileSync } from "node:fs";
import { CameraRig } from "../../src/actors/camera.ts";
import { Director } from "../../src/actors/director.ts";
import { Instinct } from "../../src/actors/instinct.ts";
import { Autopilot, Scooter } from "../../src/actors/scooter.ts";
import { ROOFS } from "../../src/world/collide.ts";
import { PlaceMap } from "../../src/world/map.ts";

const hours = readFileSync(new URL("../../src/world/hours.ts", import.meta.url), "utf8"),
  shoulder = (n) => +(new RegExp(`\\n  ${n}: \\{[^\\n]*?side: (-?1)`).exec(hours)?.[1] ?? -1);
const all = process.argv.includes("--all"),
  DEG = 180 / Math.PI,
  wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
let bad = 0;
const rng = (s) => () => (s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296,
  still = { dragging: false, look: () => [0, 0, 0] };
/** The two doors he stops at with the whole picture turning towards them: where he goes, how far beside his lane, and what the eye goes round to show. */
const DOORS = {
    borgata: { by: "home", dx: 0, along: 0, berth: 4.6, sweep: 9 },
    martes: { by: "office", dx: 5.2, along: 8, berth: -1.4, sweep: 19 },
  },
  ease = (a, b, v) => {
    const t = Math.min(1, Math.max(0, (v - a) / (b - a)));
    return t * t * (3 - 2 * t);
  };
/** Points on the outside of everything parked, as high as the real thing. */
const parked = (map) =>
  map.plan.colliders.boxes.flatMap(([x, z, hx, hz, yaw]) => {
    const type = map.plan.props.find((p) => Math.abs(p.x - x) < 0.03 && Math.abs(p.z - z) < 0.03)?.type ?? "",
      tall = ROOFS.find(([t]) => t.test(type))?.[1];
    if (!tall) return [];
    const y = map.ground.height(x, z),
      c = Math.cos(yaw),
      s = Math.sin(yaw),
      pts = [];
    for (let i = -5; i <= 5; i++)
      for (let j = -9; j <= 9; j++)
        for (const h of Math.abs(i) === 5 || Math.abs(j) === 9 ? [0.3, 0.6, 0.9, tall] : [tall]) {
          const u = (hx * i) / 5,
            v = (hz * j) / 9;
          pts.push([x + u * c + v * s, y + h, z - u * s + v * c]);
        }
    return [{ type, x, z, r: Math.hypot(hx, hz) + 1.2, pts }];
  });
for (const n of ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"])
  for (const how of ["alone", "as a film", "by hand", "to a door"])
    for (const aspect of [1.6, 0.46]) {
      const door = DOORS[n];
      if (how === "to a door" && !door) continue;
      const map = new PlaceMap(JSON.parse(readFileSync(new URL(`../../src/world/layouts/${n}.json`, import.meta.url)))),
        b = new Scooter(),
        ai = new Autopilot(),
        hands = new Instinct(),
        rig = new CameraRig(),
        film = new Director(),
        r = rng(77),
        dt = 1 / 120;
      const from = map.open[0] + 1,
        to = map.open[1] - 2,
        a = map.route.at(from);
      b.place(a.x, a.z, a.yaw, map.ground);
      b.engineOn = true;
      ai.s = from;
      rig.riding = how === "by hand";
      rig.side = shoulder(n);
      const lots = parked(map),
        cut = [];
      const mark = how === "to a door" && map.plan.markers[door.by],
        look = mark && (mark.look ?? mark.door),
        stop = mark ? map.route.project(mark.x + door.along, mark.z).s : Infinity,
        over = Math.min(to, stop - 0.9);
      if (mark) {
        ai.stopAt = stop;
        ai.berth = door.berth;
        ai.sweep = door.sweep;
      }
      let stood = 0;
      const sub = () => ({
        x: b.x,
        y: b.y,
        z: b.z,
        yaw: b.yaw,
        speed: b.speed,
        yawRate: b.yawRate,
        lean: b.lean,
        accel: b.accel,
        rattle: 0,
        walking: false,
      });
      rig.snap(sub());
      let t = 0,
        s = from,
        steer = 0,
        left = 0.8,
        last = null,
        i = 0,
        idle = 0,
        fresh = 0;
      const seen = [],
        lost = [];
      while (t < 130 && s < to && stood < 16) {
        if (s > over) stood += dt;
        let c;
        if (how !== "by hand") {
          c = ai.drive(b, map.route, dt);
          s = ai.s;
        } else {
          if ((left -= dt) <= 0) {
            steer = steer ? 0 : r() < 0.5 ? -1 : 1;
            left = steer ? 0.12 + r() * 0.4 : 0.4 + r() * 1.5;
          }
          c = hands.guide(b, { throttle: 1, steer, brake: false }, map, s, dt);
          const p = map.route.project(b.x, b.z, s, 45);
          s = p.d < 30 ? p.s : s;
        }
        b.step(dt, c, map.ground, map.walls);
        t += dt;
        idle = Math.abs(b.speed) < 0.4 && t > 2 && !stood ? idle + dt : 0;
        if (idle > 2.2 || map.wild(b.x, b.z) > 9) {
          const q = map.route.at(s);
          b.place(q.x, q.z, q.yaw, map.ground);
          rig.snap(sub());
          last = null;
          fresh = 0;
          idle = 0;
          continue;
        }
        fresh += dt;
        if (++i % 2) continue;
        const v = sub();
        if (how === "as a film") {
          film.update(dt * 2, n, s - map.open[0], true, map.route, map.open[0], map.walls, aspect < 1);
          rig.cine = film.look;
        }
        if (mark) {
          const r0 = door.by === "home" ? 10.5 : 7.5,
            d = Math.hypot(mark.x + door.dx - b.x, mark.z - b.z);
          rig.toward =
            d < r0 + 9 && Math.abs(b.speed) < 8
              ? { x: look[0], z: look[1], k: ease(r0 + 9, r0, d) * ease(8, 2.5, Math.abs(b.speed)) }
              : null;
        }
        rig.update(dt * 2, v, still, map.ground, map.walls, aspect);
        const e = rig.camera.matrixWorld.elements,
          yaw = Math.atan2(-e[8], -e[10]),
          pitch = Math.asin(-e[9]),
          p = rig.camera.position,
          dx = p.x - v.x,
          dz = p.z - v.z;
        const now = {
          t,
          s,
          yaw,
          pitch,
          across: dx * Math.cos(v.yaw) - dz * Math.sin(v.yaw),
          back: -(dx * Math.sin(v.yaw) + dz * Math.cos(v.yaw)),
          up: p.y - v.y,
          rel: wrap(yaw - v.yaw),
          ride: b.yawRate,
          v: b.speed,
          behind: 0,
        };
        if (b.impact > 0.1) fresh = 0;
        now.fresh = fresh;
        const free = map.walls.clear(v.x, v.z, p.x, p.z, true);
        if (free < 1) now.behind = (last?.behind ?? 0) + dt * 2;
        const cam = rig.camera,
          high = Math.tan((cam.fov * Math.PI) / 360);
        for (const l of lots)
          if (Math.hypot(l.x - p.x, l.z - p.z) < l.r)
            for (const [x, y, z] of l.pts) {
              const a = x - p.x,
                h = y - p.y,
                c = z - p.z,
                deep = -(a * e[8] + h * e[9] + c * e[10]);
              if (
                deep > 0 &&
                deep < cam.near &&
                Math.abs(a * e[0] + h * e[1] + c * e[2]) < deep * high * aspect &&
                Math.abs(a * e[4] + h * e[5] + c * e[6]) < deep * high
              ) {
                cut.push({ s, type: l.type, t });
                break;
              }
            }
        // he waits: whoever looks must go on seeing him, from the helmet to the hips, and the door he waits for
        if (stood > 1) {
          const px = (x, y, z) => {
              const a = x - p.x,
                h = y - p.y,
                c = z - p.z,
                deep = -(a * e[8] + h * e[9] + c * e[10]);
              return deep < 0.2
                ? [9, 9]
                : [(a * e[0] + h * e[1] + c * e[2]) / (deep * high * aspect), (a * e[4] + h * e[5] + c * e[6]) / (deep * high)];
            },
            c = Math.cos(v.yaw),
            n_ = Math.sin(v.yaw),
            him = [
              [0, 1.68, 0.05],
              [0.26, 1.3, 0],
              [-0.26, 1.3, 0],
              [0.2, 0.85, 0],
              [-0.2, 0.85, 0],
              [0, 1.2, -0.45],
            ].map(([a, y, f]) => px(v.x + a * c + f * n_, v.y + y, v.z - a * n_ + f * c)),
            it = px(look[0], v.y + 1.3, look[1]),
            out = Math.max(...him.map(([x, y]) => Math.max(Math.abs(x), Math.abs(y))));
          now.him = out;
          now.it = stood > 2.5 ? Math.abs(it[0]) : 0;
          if (out > 0.96) lost.push([stood, "he", out]);
          if (stood > 2.5 && Math.abs(it[0]) > 0.92) lost.push([stood, "the door", Math.abs(it[0])]);
        }
        if (last) {
          now.w = wrap(yaw - last.yaw) / (dt * 2);
          now.vp = (pitch - last.pitch) / (dt * 2);
        }
        last = now;
        seen.push(now);
      }
      // the far side of a wall is not drawn, so a quarter of a second behind one is a blink. A jerk: the turn of the eye changes by a lot in a tenth of a second. A sway: it leaves the rider's back and returns, more than once in three seconds, on a straight road, at a real speed. A crash may shake it
      const at = (l) => [...new Set(l.map((q) => Math.round((q.s - map.open[0]) / 4) * 4))].join(" "),
        k = 6,
        jerk = seen.filter((q, j) => j > 40 && q.fresh > 0.4 && Math.abs(q.w - seen[j - k].w) * DEG > 34),
        nod = seen.filter((q, j) => j > 40 && q.fresh > 0.4 && Math.abs(q.vp - seen[j - k].vp) * DEG > 26),
        wall = seen.filter((q) => q.behind > 0.25);
      const sway = [];
      for (let j = 180; j < seen.length; j += 12) {
        const w = seen.slice(j - 180, j);
        if (w.some((q) => Math.abs(q.ride) > 0.22 || q.v < 3)) continue;
        let turns = 0,
          dir = 0,
          lo = w[0].across,
          hi = lo;
        for (const q of w) {
          if (q.across > hi) hi = q.across;
          if (q.across < lo) lo = q.across;
          if (dir >= 0 && hi - q.across > 0.32) {
            if (dir) turns++;
            dir = -1;
            lo = q.across;
            hi = q.across;
          } else if (dir <= 0 && q.across - lo > 0.32) {
            if (dir) turns++;
            dir = 1;
            hi = q.across;
            lo = q.across;
          }
        }
        if (turns > 1) sway.push(seen[j]);
      }
      const near = Math.min(...seen.map((q) => Math.hypot(q.back, q.across))),
        low = Math.min(...seen.map((q) => q.up)),
        high = Math.max(...seen.map((q) => q.up)),
        ok = !jerk.length && !nod.length && !sway.length && !wall.length && !cut.length && !lost.length;
      if (!ok) bad++;
      if (!ok || all)
        console.log(
          `${ok ? "ok " : "BAD"} ${n.padEnd(11)} ${how.padEnd(9)} ${aspect > 1 ? "wide" : "tall"}  ${t.toFixed(0)}s, turn up to ${Math.max(...seen.map((q) => Math.abs(q.w ?? 0))).toFixed(2)} rad/s, eye ${near.toFixed(2)} m behind at the closest, ${low.toFixed(2)}-${high.toFixed(2)} m high${jerk.length ? `; jerks at ${at(jerk)}` : ""}${nod.length ? `; nods at ${at(nod)}` : ""}${sway.length ? `; sways at ${at(sway)}` : ""}${wall.length ? `; behind a wall at ${at(wall)}` : ""}${cut.length ? `; cuts open ${[...new Set(cut.map((q) => q.type))].join(", ")} at ${at(cut)}, ${cut.length} frames` : ""}${lost.length ? `; ${[...new Set(lost.map((q) => q[1]))].join(" and ")} out of the picture while he waits, from second ${lost[0][0].toFixed(1)}, at worst ${Math.max(...lost.map((q) => q[2])).toFixed(2)}` : ""}${mark ? `; waiting: him ${Math.max(...seen.map((q) => q.him ?? 0)).toFixed(2)}, the door ${Math.max(...seen.map((q) => q.it ?? 0)).toFixed(2)}` : ""}`,
        );
    }
console.log(
  bad
    ? `${bad} rides of 34 with something to look at`
    : "ok  the eye: thirty-four rides, no jerks, no swaying, never behind a wall, no parked car cut open, and whoever waits stays in the picture",
);
process.exit(bad ? 1 : 0);
