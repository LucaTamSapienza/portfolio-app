// Turns the triangles of a vehicle that were sewn inside out. In some narrow strips one out of two looked the wrong way: whoever stands
// outside sees through it, and round the mirrors that was a string of beads of light. Others look the right way with a corner that was
// told to look behind, and take their light from there. Runs last, on every version.   node tools/assets/straighten.mjs <in.glb> <out.glb>
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression } from "@gltf-transform/extensions";
import { prune, reorder } from "@gltf-transform/functions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
import { statSync } from "node:fs";

const [src, out] = process.argv.slice(2);
await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder }),
  doc = await io.read(src),
  before = statSync(src).size;
let turned = 0,
  corners = 0;
doc.setLogger({ debug() {}, info() {}, warn: console.warn, error: console.error });
const cross = (a, b, c) => {
    const u = b.map((x, q) => x - a[q]),
      v = c.map((x, q) => x - a[q]);
    return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  },
  dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

const seen = new Set();
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh();
  if (!mesh || seen.has(mesh)) continue;
  seen.add(mesh);
  const scale = Math.cbrt(Math.abs(node.getWorldScale().reduce((a, b) => a * b, 1)));
  for (const p of mesh.listPrimitives()) {
    const pos = p.getAttribute("POSITION"),
      nor = p.getAttribute("NORMAL"),
      idx = [...p.getIndices().getArray()],
      n = idx.length / 3,
      base = pos.getCount(),
      X = [],
      key = new Map(),
      who = [],
      more = []; // more: [the point it copies, where its picture is taken from, normal]
    for (let i = 0; i < base; i++) {
      const v = pos.getElement(i, []),
        k = v.map((x) => Math.round(x * scale * 5e4)).join();
      if (!key.has(k)) key.set(k, key.size);
      who.push(key.get(k));
      X.push(v);
    }
    const E = new Map(),
      near = Array.from({ length: n }, () => []);
    for (let t = 0; t < n; t++)
      for (let j = 0; j < 3; j++) {
        const a = who[idx[t * 3 + j]],
          b = who[idx[t * 3 + ((j + 1) % 3)]];
        if (a === b) continue;
        const k = a < b ? a * 2 ** 26 + b : b * 2 ** 26 + a;
        (E.get(k) ?? E.set(k, []).get(k)).push([t, a < b]);
      }
    for (const e of E.values())
      if (e.length === 2 && e[0][0] !== e[1][0]) {
        const bad = e[0][1] === e[1][1];
        near[e[0][0]].push([e[1][0], bad]);
        near[e[1][0]].push([e[0][0], bad]);
      }
    // every triangle looks out of the same side as the ones it is sewn to, and most of its piece decides which side that is
    const side = new Int8Array(n),
      flip = new Set(),
      area = (t) => Math.hypot(...cross(...[0, 1, 2].map((j) => X[idx[t * 3 + j]])));
    for (let s = 0; s < n; s++) {
      if (side[s]) continue;
      side[s] = 1;
      const piece = [s];
      let odd = 0,
        up = 0,
        down = 0;
      for (let q = 0; q < piece.length; q++)
        for (const [t, bad] of near[piece[q]]) {
          const want = bad ? -side[piece[q]] : side[piece[q]];
          if (!side[t]) {
            side[t] = want;
            piece.push(t);
          } else if (side[t] !== want) odd++;
        }
      if (odd > piece.length * 0.05) continue;
      /* a strip with a twist has no right side */ for (const t of piece)
        if (side[t] > 0) up += area(t);
        else down += area(t);
      for (const t of piece) if (side[t] > 0 !== up >= down) flip.add(t);
    }
    const was = [...idx];
    for (let t = 0; t < n; t++) {
      const old = [0, 1, 2].map((j) => was[t * 3 + j]),
        over = flip.has(t),
        three = over ? [old[0], old[2], old[1]] : old,
        face = cross(...three.map((i) => X[i])),
        l = Math.hypot(...face) || 1,
        way = face.map((x) => x / l);
      // what was painted on a triangle inside out was painted from the wrong side: it shows what the one next to it shows, mirrored in the seam
      const next = over ? near[t].find(([q]) => !flip.has(q))?.[0] : undefined,
        other = next === undefined ? null : [0, 1, 2].map((j) => was[next * 3 + j]),
        mine = old.map((i) => who[i]),
        like = (i) => (other ? (other.find((q) => who[q] === who[i]) ?? other.find((q) => !mine.includes(who[q])) ?? i) : i);
      if (over) turned++;
      three.forEach((i, j) => {
        const v = nor.getElement(i, []),
          d = dot(v, way),
          wrong = over ? Math.abs(d) < 0.15 : d < -0.15 && face.some(Boolean);
        if (!over && !wrong) return;
        if (wrong && !over) corners++;
        idx[t * 3 + j] = base + more.push([i, like(i), wrong ? way : d < 0 ? v.map((x) => -x) : v]) - 1;
      });
    }
    if (!more.length) continue;
    for (const s of p.listSemantics()) {
      const a = p.getAttribute(s),
        size = a.getElementSize(),
        raw = new (a.getArray().constructor)((base + more.length) * size),
        b = a.clone();
      raw.set(a.getArray().subarray(0, base * size));
      b.setArray(raw);
      more.forEach(([i, twin, way], q) => b.setElement(base + q, s === "NORMAL" ? way : a.getElement(/^TEXCOORD/.test(s) ? twin : i, [])));
      p.setAttribute(s, b);
    }
    p.setIndices(
      doc
        .createAccessor()
        .setType("SCALAR")
        .setArray(base + more.length > 65535 ? new Uint32Array(idx) : new Uint16Array(idx))
        .setBuffer(doc.getRoot().listBuffers()[0]),
    );
  }
}
await doc.transform(
  prune({ keepAttributes: true, keepLeaves: true, keepSolidTextures: true, keepExtras: true }),
  reorder({ encoder: MeshoptEncoder, target: "size" }),
);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, doc);
console.log(
  "STRAIGHT",
  out.split("/").pop(),
  turned,
  "triangles and",
  corners,
  "corners turned,",
  (before / 1e6).toFixed(2),
  "to",
  (statSync(out).size / 1e6).toFixed(2),
  "MB",
);
