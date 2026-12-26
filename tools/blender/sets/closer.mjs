// Two things in the garage are looked at from half a metre: the board of the tools and the bag on the bench. In the sheet of the room they had
// as much space as the ceiling. pack.mjs gives each of them a page of its own in the empty upper part of the sheet; closer.py paints the pages.
import { readFileSync } from "node:fs";
const pages = JSON.parse(readFileSync(new URL("./closer.json", import.meta.url), "utf8")), PAD = 24;
/** Somebody took a card out of it and dropped it there: folds as [across, down, way, how high, how wide, how long], the first two as parts of the page. In metres above the bench. */
const lift = (g, u, v) => (g.ruffle ?? 0) * (g.folds ?? []).reduce((a, [x, y, w, h, wide, long]) => { const du = (u - x) * (g.hi[g.of[0]] - g.lo[g.of[0]]), dv = (v - y) * (g.hi[g.of[1]] - g.lo[g.of[1]]), along = du * Math.cos(w) + dv * Math.sin(w), off = -du * Math.sin(w) + dv * Math.cos(w); return a + h * Math.exp(-((off / wide) ** 2) - (along / long) ** 2); }, 0);
/** The plane a x + b y + c that passes closest to the points [x, y, z]. */
function plane(q) {
  const S = Array.from({ length: 3 }, () => [0, 0, 0, 0]); for (const [x, y, z] of q) [x, y, 1].forEach((r, i) => [x, y, 1, z].forEach((c, j) => (S[i][j] += r * c)));
  for (let i = 0; i < 3; i++) { const k = S[i][i]; for (let j = i; j < 4; j++) S[i][j] /= k; for (let r = 0; r < 3; r++) if (r !== i) { const f = S[r][i]; for (let j = i; j < 4; j++) S[r][j] -= f * S[i][j]; } } return S.map((r) => r[3]);
}
const world = (M, v) => [0, 1, 2].map((r) => M[r] * v[0] + M[4 + r] * v[1] + M[8 + r] * v[2] + M[12 + r]);
/** Moves the two to their pages, folds the bag and plugs a cable in. Gives back where on the sheet they were: [u, v] of the old place from [across, down] of the new one. */
export function closer(doc) {
  const named = (n) => doc.getRoot().listNodes().find((x) => x.getName() === n), room = named("room"), p = room.getMesh().listPrimitives()[0], M = room.getWorldMatrix(), pos = p.getAttribute("POSITION"), uv = p.getAttribute("TEXCOORD_0"), I = p.getIndices(), n = pos.getCount(), at = (i) => world(M, pos.getElement(i, []));
  const top = Array.from({ length: n }, (_, i) => i), root = (i) => { while (top[i] !== i) i = top[i] = top[top[i]]; return i; }; for (let t = 0; t < I.getCount(); t += 3) { const [a, b, c] = [0, 1, 2].map((k) => root(I.getScalar(t + k))); top[b] = a; top[root(c)] = a; }
  const isles = new Map(); for (let i = 0; i < n; i++) { const r = root(i), w = at(i), u = uv.getElement(i, []), e = isles.get(r) ?? isles.set(r, { v: [], lo: [9, 9, 9], hi: [-9, -9, -9], a: [9, 9], b: [-9, -9] }).get(r); e.v.push(i); w.forEach((x, k) => { e.lo[k] = Math.min(e.lo[k], x); e.hi[k] = Math.max(e.hi[k], x); }); u.forEach((x, k) => { e.a[k] = Math.min(e.a[k], x); e.b[k] = Math.max(e.b[k], x); }); }
  const mine = new Map(pages.map((g) => [g, [...isles.values()].filter((e) => e.lo.every((x, k) => Math.abs(x - g.lo[k]) < 0.004) && e.hi.every((x, k) => Math.abs(x - g.hi[k]) < 0.004))])), taken = new Set([...mine.values()].flat()), was = [];
  for (const [g, found] of mine) {
    if (!found.length) throw new Error(`${g.name}: nothing here looks like it`);
    const box = [g.page[0] - PAD, g.page[1] - PAD, g.page[0] + g.page[2] + PAD, g.page[1] + g.page[3] + PAD].map((v) => v / g.sheet); for (const e of isles.values()) if (!taken.has(e) && e.b[0] - e.a[0] + e.b[1] - e.a[1] > 0 && e.a[0] < box[2] && e.b[0] > box[0] && e.a[1] < box[3] && e.b[1] > box[1]) throw new Error(`${g.name}: somebody else is on its page, ${e.lo.map((x) => x.toFixed(2))} to ${e.hi.map((x) => x.toFixed(2))}`);
    const old = [[], []];
    for (const e of found) for (const i of e.v) {      // laid flat as it hangs or lies: `right` and `down` are the ways of the picture in the room
      const w = at(i), k = g.of.map((c, j) => { const t = (w[c] - g.lo[c]) / (g.hi[c] - g.lo[c]); return g.turn[j] ? 1 - t : t; }); uv.getElement(i, []).forEach((x, j) => old[j].push([...k, x])); uv.setElement(i, [(g.page[0] + k[0] * g.page[2]) / g.sheet, (g.page[1] + k[1] * g.page[3]) / g.sheet]);
      if (g.ruffle) { const v = pos.getElement(i, []); v[1] = (Math.max(0.0008, lift(g, ...k)) + w[1] - M[13]) / M[0]; pos.setElement(i, v); }
    }
    was.push({ name: g.name, was: old.map(plane) });
  }
  // a data cable that ended in the middle of a label goes to the edge of the disk, where the plug is
  const wire = named("cables.mesh"), w = wire.getWorldMatrix(), q = wire.getMesh().listPrimitives()[0].getAttribute("POSITION"), END = [-0.09, 1.082, 5.158], WAY = [0.0205, 0.002, 0.004], REACH = 0.05, s2 = w[0] ** 2 + w[1] ** 2 + w[2] ** 2;
  for (let i = 0; i < q.getCount(); i++) { const v = q.getElement(i, []), d = Math.hypot(...world(w, v).map((x, k) => x - END[k])); if (d > REACH) continue; const t = 1 - d / REACH, k = t * t * (3 - 2 * t), by = WAY.map((x) => x * k); q.setElement(i, v.map((x, c) => x + (w[c * 4] * by[0] + w[c * 4 + 1] * by[1] + w[c * 4 + 2] * by[2]) / s2)); }
  return was;
}
