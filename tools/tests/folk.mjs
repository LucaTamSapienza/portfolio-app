// Nobody under the nose of the eye. A stranger is a figure at seven metres and a mannequin at three: along the whole ride, wherever
// somebody stands or walks, the eye must have lost him out of the side of the picture before he is that close.
import { readFileSync } from "node:fs";
import { WHO } from "../../src/play/who.ts";

/** Metres. How far behind the rider the eye is, half its opening on a wide screen, and how close is too close. */
const BACK = 3.9, HALF = Math.atan(Math.tan((25 * Math.PI) / 180) * 1.6), CLOSE = +(process.env.CLOSE ?? 6.5);
let bad = 0;
for (const [name, who] of Object.entries(WHO)) {
  const plan = JSON.parse(readFileSync(new URL(`../../src/world/layouts/${name}.json`, import.meta.url))), R = plan.route, cams = [];
  for (let i = 1; i < R.length; i++) { const [a, b] = [R[i - 1], R[i]], l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.round(l / 0.8)), dx = (b[0] - a[0]) / l, dz = (b[1] - a[1]) / l; if (l > 0) for (let k = 0; k < n; k++) cams.push([a[0] + dx * ((k / n) * l - BACK), a[1] + dz * ((k / n) * l - BACK), dx, dz]); }
  const seen = (x, z) => { let best = 99, at = null; for (const [cx, cz, dx, dz] of cams) { const u = x - cx, v = z - cz, d = Math.hypot(u, v); if (d < best && Math.acos(Math.min(1, (u * dx + v * dz) / d)) < HALF) { best = d; at = [cx, cz]; } } return [best, at]; };
  const w = who({ name, plan }), say = (what, x, z, d) => { if (d < CLOSE) { bad++; console.log(`NO  ${name}: ${what} at ${x.toFixed(1)}, ${z.toFixed(1)} is ${d.toFixed(1)} m from the eye`); } };
  for (const s of [...w.stay, ...(w.crowd ?? [])]) say(`${s.cast} who stays (${s.move})`, ...s.at, seen(...s.at)[0]);
  for (const o of w.go) { let worst = [99, 0, 0]; for (let i = 1; i < o.path.length; i++) for (let k = 0; k <= 1; k += 0.1) { const a = o.path[i - 1], b = o.path[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, x = a[0] + (b[0] - a[0]) * k + ((b[1] - a[1]) / l) * (o.side ?? 0), z = a[1] + (b[1] - a[1]) * k - ((b[0] - a[0]) / l) * (o.side ?? 0), d = seen(x, z)[0]; if (d < worst[0]) worst = [d, x, z]; } say(`${o.cast} who goes (${o.move})`, worst[1], worst[2], worst[0]); }
  console.log(`    ${name}: ${w.stay.length} stay, ${w.go.length} go`);
}
console.log(bad ? `NO  folk: ${bad} too close` : "ok  folk: everybody keeps his distance"); process.exit(bad ? 1 : 0);
