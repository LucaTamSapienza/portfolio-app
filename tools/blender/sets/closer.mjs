// Two things in the garage are looked at from half a metre: the board of the tools and the bag on the bench. In the sheet of the room they had
// as much space as the ceiling. This gives each of them a page of its own in the empty upper half of the sheet, without cooking the light again.
//   node tools/blender/sets/closer.mjs <set.glb> <out.glb> <pages.json>     (closer.py paints the pages)
import { readFileSync } from "node:fs";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression } from "@gltf-transform/extensions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]); const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.decoder": MeshoptDecoder, "meshopt.encoder": MeshoptEncoder });
const [from, to, plan] = process.argv.slice(2), doc = await io.read(from), pages = plan ? JSON.parse(readFileSync(plan, "utf8")) : [], room = doc.getRoot().listNodes().find((n) => n.getName() === "room"), p = room.getMesh().listPrimitives()[0], M = room.getWorldMatrix();
const pos = p.getAttribute("POSITION"), uv = p.getAttribute("TEXCOORD_0"), I = p.getIndices(), n = pos.getCount(), at = (i) => { const v = pos.getElement(i, []); return [0, 1, 2].map((r) => M[r] * v[0] + M[4 + r] * v[1] + M[8 + r] * v[2] + M[12 + r]); };
const top = Array.from({ length: n }, (_, i) => i), root = (i) => { while (top[i] !== i) i = top[i] = top[top[i]]; return i; }; for (let t = 0; t < I.getCount(); t += 3) { const [a, b, c] = [0, 1, 2].map((k) => root(I.getScalar(t + k))); top[b] = a; top[root(c)] = a; }
const isles = new Map(); for (let i = 0; i < n; i++) { const r = root(i), w = at(i), u = uv.getElement(i, []), e = isles.get(r) ?? isles.set(r, { v: [], lo: [9, 9, 9], hi: [-9, -9, -9], a: [9, 9], b: [-9, -9] }).get(r); e.v.push(i); w.forEach((x, k) => { e.lo[k] = Math.min(e.lo[k], x); e.hi[k] = Math.max(e.hi[k], x); }); u.forEach((x, k) => { e.a[k] = Math.min(e.a[k], x); e.b[k] = Math.max(e.b[k], x); }); }
/** Somebody took a card out of it and dropped it there: folds as [across, down, way, how high, how wide, how long], the first two as parts of the page. In metres above the bench. */
const lift = (g, u, v) => (g.ruffle ?? 0) * (g.folds ?? []).reduce((a, [x, y, w, h, wide, long]) => { const du = (u - x) * (g.hi[g.of[0]] - g.lo[g.of[0]]), dv = (v - y) * (g.hi[g.of[1]] - g.lo[g.of[1]]), along = du * Math.cos(w) + dv * Math.sin(w), off = -du * Math.sin(w) + dv * Math.cos(w); return a + h * Math.exp(-((off / wide) ** 2) - (along / long) ** 2); }, 0);
for (const g of pages.length ? pages : [{ name: "?" }]) {
  if (g.name === "?") { for (const e of isles.values()) if (e.lo[2] > 4 && (e.hi[0] - e.lo[0] > 1.5 || (e.lo[1] > 0.85 && e.hi[1] < 0.885 && e.hi[0] - e.lo[0] > 0.25))) console.log(e.v.length, e.lo.map((x) => x.toFixed(3)).join(), e.hi.map((x) => x.toFixed(3)).join(), "uv", e.a.map((x) => x.toFixed(4)).join(), e.b.map((x) => x.toFixed(4)).join()); break; }
  const found = [...isles.values()].filter((e) => e.lo.every((x, k) => Math.abs(x - g.lo[k]) < 0.004) && e.hi.every((x, k) => Math.abs(x - g.hi[k]) < 0.004)); if (!found.length) throw new Error(`${g.name}: nothing here looks like it`);
  // laid flat as it hangs or lies: `right` and `down` are the ways of the picture in the room
  for (const e of found) for (const i of e.v) { if (process.env.SAY && (e.v.length < 20 || i % 60 === 0)) console.log(at(i).map((x) => x.toFixed(3)).join(), uv.getElement(i, []).map((x) => x.toFixed(4)).join());
    const w = at(i), k = g.of.map((c, j) => { const t = (w[c] - g.lo[c]) / (g.hi[c] - g.lo[c]); return g.turn[j] ? 1 - t : t; }); uv.setElement(i, [(g.page[0] + k[0] * g.page[2]) / g.sheet, (g.page[1] + k[1] * g.page[3]) / g.sheet]);
    if (g.ruffle) { const s = M[0], y = Math.max(0.0008, lift(g, ...k)) + w[1], v = pos.getElement(i, []); v[1] = (y - M[13]) / s; pos.setElement(i, v); } } console.log(`${g.name}: ${found.reduce((a, e) => a + e.v.length, 0)} points have a page of their own`);
}
// a data cable that ended in the middle of a label goes to the edge of the disk, where the plug is
const wire = doc.getRoot().listNodes().find((x) => x.getName() === "cables.mesh"); if (wire && pages.length) {
  const w = wire.getWorldMatrix(), q = wire.getMesh().listPrimitives()[0].getAttribute("POSITION"), END = [-0.09, 1.082, 5.158], WAY = [0.0205, 0.002, 0.004], REACH = 0.05; let moved = 0;
  for (let i = 0; i < q.getCount(); i++) { const v = q.getElement(i, []), W = [0, 1, 2].map((r) => w[r] * v[0] + w[4 + r] * v[1] + w[8 + r] * v[2] + w[12 + r]), d = Math.hypot(...W.map((x, k) => x - END[k])); if (d > REACH) continue; if (process.env.SAY) console.log(W.map((x) => x.toFixed(4)).join()); const t = 1 - d / REACH, k = t * t * (3 - 2 * t), s2 = w[0] ** 2 + w[1] ** 2 + w[2] ** 2, by = WAY.map((x) => x * k); q.setElement(i, v.map((x, c) => x + (w[c * 4] * by[0] + w[c * 4 + 1] * by[1] + w[c * 4 + 2] * by[2]) / s2)); moved++; } console.log(`cable: ${moved} points moved`);
}
if (to && pages.length) { doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER }); await io.write(to, doc); }
