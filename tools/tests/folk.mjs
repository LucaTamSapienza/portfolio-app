// Nobody under the nose of the eye. A stranger is a figure at seven metres and a mannequin at three: along the whole ride, wherever
// somebody stands or walks, the eye must have lost him out of the side of the picture before he is that close.
// And nobody inside a hedge, a wall or a house: shoulders and a shopping bag need half a metre, and a hedge is as thick again as its line on the plan.
import { readFileSync } from "node:fs";
import { WHO } from "../../src/play/who.ts";

/** Metres. How far behind the rider the eye is, half its opening on a wide screen, and how close is too close. */
const BACK = 3.9,
  HALF = Math.atan(Math.tan((25 * Math.PI) / 180) * 1.6),
  CLOSE = +(process.env.CLOSE ?? 6.5);
const ROOM = { hedge: 0.72, garden: 0.42, railing: 0.36, mesh: 0.36 };
let bad = 0;
for (const [name, who] of Object.entries(WHO)) {
  const plan = JSON.parse(readFileSync(new URL(`../../src/world/layouts/${name}.json`, import.meta.url))),
    R = plan.route,
    cams = [];
  for (let i = 1; i < R.length; i++) {
    const [a, b] = [R[i - 1], R[i]],
      l = Math.hypot(b[0] - a[0], b[1] - a[1]),
      n = Math.max(1, Math.round(l / 0.8)),
      dx = (b[0] - a[0]) / l,
      dz = (b[1] - a[1]) / l;
    if (l > 0) for (let k = 0; k < n; k++) cams.push([a[0] + dx * ((k / n) * l - BACK), a[1] + dz * ((k / n) * l - BACK), dx, dz]);
  }
  const seen = (x, z) => {
    let best = 99,
      at = null;
    for (const [cx, cz, dx, dz] of cams) {
      const u = x - cx,
        v = z - cz,
        d = Math.hypot(u, v);
      if (d < best && Math.acos(Math.min(1, (u * dx + v * dz) / d)) < HALF) {
        best = d;
        at = [cx, cz];
      }
    }
    return [best, at];
  };
  const apart = (x, z, l) => {
    let m = 99;
    for (let i = 1; i < l.length; i++) {
      const [a, b] = [l[i - 1], l[i]],
        dx = b[0] - a[0],
        dz = b[1] - a[1],
        t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1)));
      m = Math.min(m, Math.hypot(a[0] + dx * t - x, a[1] + dz * t - z));
    }
    return m;
  };
  const within = (x, z, r) => {
    let c = false;
    for (let i = 0, j = r.length - 1; i < r.length; j = i++)
      if (r[i][1] > z !== r[j][1] > z && x < ((r[j][0] - r[i][0]) * (z - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c;
    return c;
  };
  /** What this point is inside of, or nothing. */
  const stuck = (x, z) => {
    for (const q of plan.walls) {
      const d = apart(x, z, q.pts),
        room = ROOM[q.style] ?? 0.42;
      if (d < room) return `a ${q.style} (${d.toFixed(2)} m, it wants ${room})`;
    }
    const b = plan.buildings.find((q) => q.solid !== false && !q.portico && !q.pilotis && within(x, z, q.poly));
    return b ? `the house ${b.id}` : null;
  };
  const free = (what, x, z) => {
    const q = stuck(x, z);
    if (q) {
      bad++;
      console.log(`NO  ${name}: ${what} at ${x.toFixed(1)}, ${z.toFixed(1)} is inside ${q}`);
    }
    return !q;
  };
  const w = who({ name, plan }),
    say = (what, x, z, d) => {
      if (d < CLOSE) {
        bad++;
        console.log(`NO  ${name}: ${what} at ${x.toFixed(1)}, ${z.toFixed(1)} is ${d.toFixed(1)} m from the eye`);
      }
    };
  for (const s of [...w.stay, ...(w.crowd ?? [])]) say(`${s.cast} who stays (${s.move})`, ...s.at, seen(...s.at)[0]);
  for (const s of w.stay) if (s.y === undefined) free(`${s.cast} who stays (${s.move})`, ...s.at);
  // whoever sits on the bench round the square has stone under him: his hips are 47 cm behind his feet
  if (name === "colosseo")
    for (const s of w.stay)
      if (/^seat/.test([s.move].flat()[0])) {
        const x = s.at[0] - Math.sin(s.yaw) * 0.47,
          z = s.at[1] - Math.cos(s.yaw) * 0.47,
          d = Math.min(...plan.walls.map((q) => apart(x, z, q.pts)));
        if (d > 0.2) {
          bad++;
          console.log(`NO  ${name}: ${s.cast} sits on nothing at ${x.toFixed(1)}, ${z.toFixed(1)}: the bench is ${d.toFixed(2)} m away`);
        }
      }
  for (const o of w.go)
    for (let i = 1, ok = true; ok && i < o.path.length; i++)
      for (let k = 0; ok && k <= 1; k += 0.1) {
        const a = o.path[i - 1],
          b = o.path[i],
          l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
        ok = free(
          `${o.cast} who goes (${o.move})`,
          a[0] + (b[0] - a[0]) * k + ((b[1] - a[1]) / l) * (o.side ?? 0),
          a[1] + (b[1] - a[1]) * k - ((b[0] - a[0]) / l) * (o.side ?? 0),
        );
      }
  for (const o of w.go) {
    let worst = [99, 0, 0];
    for (let i = 1; i < o.path.length; i++)
      for (let k = 0; k <= 1; k += 0.1) {
        const a = o.path[i - 1],
          b = o.path[i],
          l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1,
          x = a[0] + (b[0] - a[0]) * k + ((b[1] - a[1]) / l) * (o.side ?? 0),
          z = a[1] + (b[1] - a[1]) * k - ((b[0] - a[0]) / l) * (o.side ?? 0),
          d = seen(x, z)[0];
        if (d < worst[0]) worst = [d, x, z];
      }
    say(`${o.cast} who goes (${o.move})`, worst[1], worst[2], worst[0]);
  }
  console.log(`    ${name}: ${w.stay.length} stay, ${w.go.length} go`);
}
console.log(bad ? `NO  folk: ${bad} too close, or inside something` : "ok  folk: everybody keeps his distance");
process.exit(bad ? 1 : 0);
