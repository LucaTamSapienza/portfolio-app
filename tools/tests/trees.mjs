// Rides through every place without a graphics card and counts what its trees would cost. Also: at any distance each pixel
// of a tree belongs to exactly one version.   node --experimental-transform-types --no-warnings tools/tests/trees.mjs [trees.glb]
import { existsSync, readFileSync } from "node:fs";
const file = process.argv[2] ?? ["public/assets/props/trees.glb", ".lavoro/assets/props/trees.glb"].find(existsSync);
if (!file) {
  console.log("trees: no models yet, skipped");
  process.exit(0);
}
const b = readFileSync(file),
  J = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))),
  T = {};
for (const i of J.scenes[0].nodes) {
  const n = J.nodes[i],
    l = (n.children ?? [i]).map((c) => J.nodes[c]).filter((c) => c.mesh !== undefined);
  T[n.name] = {
    /* bark and leaves travel together */ calls: 1,
    tris: l.reduce((s, c) => s + J.accessors[J.meshes[c.mesh].primitives[0].indices].count / 3, 0),
  };
}
const { KINDS, share, modelOf } = await import("../../src/world/woods.ts"),
  { Route } = await import("../../src/world/layout.ts");
let bad = 0;
for (let d = 0; d < 120; d += 0.01)
  for (const light of [false, true]) {
    const k = share(d, light);
    for (const n of [0.003, 0.25, 0.5, 0.75, 0.997]) {
      const seen = k.filter((v) => v !== null && (v >= 0 ? n < v : n >= -v)).length;
      if (seen !== 1) {
        bad++;
        if (bad < 4) console.log("pixel seen", seen, "times at", d.toFixed(2), k);
      }
    }
  }
for (const name of ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"]) {
  const plan = JSON.parse(readFileSync(`src/world/layouts/${name}.json`)),
    trees = plan.props.filter((p) => KINDS[p.type]),
    route = new Route(plan.route);
  let calls = 0,
    tris = 0,
    at = 0;
  for (let s = 0; s < route.length; s += 2) {
    const q = route.at(s),
      on = new Map(KINDS.pine.models.map((m) => [`${m}_lod2`, 140]));
    /* the horizon has up to 420 pines of its own */ for (const t of trees)
      share(Math.hypot(t.x - q.x, t.z - q.z) / (KINDS[t.type].tall / 14), false).forEach((v, l) => {
        if (v !== null) {
          const k = `${modelOf(t.type, t.seed)}_lod${l}`;
          on.set(k, (on.get(k) ?? 0) + 1);
        }
      });
    let c = 0,
      n = 0;
    for (const [k, v] of on) {
      c += T[k].calls;
      n += T[k].tris * v;
    }
    if (n > tris) {
      tris = n;
      at = s;
    }
    calls = Math.max(calls, c);
  }
  const ok = calls <= 24 && tris <= 250000;
  if (!ok) bad++;
  console.log(
    `${name.padEnd(11)} ${String(trees.length).padStart(3)} trees, at worst ${calls} calls and ${(tris / 1000).toFixed(0)}k triangles (at ${at} m)${ok ? "" : "   TOO MUCH"}`,
  );
}
if (bad) {
  console.log(`trees: ${bad} problems`);
  process.exit(1);
}
console.log("trees: fine");
