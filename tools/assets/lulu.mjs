// Last mile for Lulù: the comb attribute becomes the tangent, textures become WebP, geometry and clips are packed.
// node tools/assets/lulu.mjs <raw.glb> <out.glb> [texture size] [triangles, for the far version]
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from "@gltf-transform/extensions";
import { dedup, prune, resample, reorder, quantize } from "@gltf-transform/functions";
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from "meshoptimizer";
import sharp from "sharp";
import { statSync } from "node:fs";

const [src, out, size = "2048", budget] = process.argv.slice(2);
await MeshoptEncoder.ready;
await MeshoptSimplifier.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });
const doc = await io.read(src);
const root = doc.getRoot();
for (const mesh of root.listMeshes())
  for (const prim of mesh.listPrimitives()) {
    const comb = prim.getAttribute("_COMB") ?? prim.getAttribute("_comb");
    if (comb) {
      const n = comb.getCount(),
        a = new Float32Array(n * 4),
        v = [0, 0, 0];
      for (let i = 0; i < n; i++) {
        comb.getElement(i, v);
        // Blender hands custom attributes over untouched: Z up becomes Y up here
        const l = Math.hypot(v[0], v[1], v[2]) || 1;
        a.set([v[0] / l, v[2] / l, -v[1] / l, 1], i * 4);
      }
      prim.setAttribute("TANGENT", doc.createAccessor().setType("VEC4").setArray(a).setBuffer(root.listBuffers()[0]));
    }
    for (const s of prim.listSemantics()) if (s.startsWith("_")) prim.setAttribute(s, null);
  }
// a clip keeps only what it moves: the small ones are added on top of others and must not hold the rest of the body still
const SMALL = { blink: /^lid_/, ear_l: /^ear_0\d_l$/, ear_r: /^ear_0\d_r$/, meow: /^(jaw|head|neck_02|ear_01_|lid_)/ };
for (const a of root.listAnimations())
  for (const c of a.listChannels()) {
    const bone = c.getTargetNode()?.getName() ?? "",
      path = c.getTargetPath(),
      only = SMALL[a.getName()];
    const moves = path === "translation" && (bone === "hips" || bone.startsWith("toes"));
    if ((path !== "rotation" && !moves) || (only && (moves || !only.test(bone)))) {
      c.getSampler()?.dispose();
      c.dispose();
    }
  }
for (const t of root.listTextures()) {
  const px = await sharp(Buffer.from(t.getImage()))
    .resize({ width: +size, withoutEnlargement: true })
    .webp({ quality: 82, smartSubsample: true })
    .toBuffer();
  t.setImage(new Uint8Array(px)).setMimeType("image/webp");
}
doc.createExtension(EXTTextureWebP).setRequired(true);
// ---- far version: the body gives most, thin hairs are dropped whole because half a whisker is worse than none
const count = (p) => p.getIndices().getCount() / 3;
if (budget) {
  const share = { eyeball: 150, cornea: 90, collar: 200, bell_silver: 220, whiskers: 700 };
  const goal = (name) => Object.entries(share).find(([k]) => name.startsWith(k))?.[1];
  let rest = +budget;
  const meshes = root.listMeshes().sort((a, b) => (goal(a.getName()) ? 0 : 1) - (goal(b.getName()) ? 0 : 1));
  for (const mesh of meshes) {
    const p = mesh.listPrimitives()[0],
      name = mesh.getName(),
      want = goal(name) ?? rest;
    if (name.startsWith("whiskers")) keepLongest(p, want);
    else thin(p, want);
    rest -= count(p);
    console.log("LOD", name, count(p));
  }
}
function thin(p, want) {
  const pos = new Float32Array(p.getAttribute("POSITION").getArray()),
    n = pos.length / 3,
    nor = p.getAttribute("NORMAL"),
    uv = p.getAttribute("TEXCOORD_0"),
    at = new Float32Array(n * 5),
    v = [];
  for (let i = 0; i < n; i++) {
    nor.getElement(i, v);
    at.set(v.slice(0, 3), i * 5);
    if (uv) {
      uv.getElement(i, v);
      at.set(v.slice(0, 2), i * 5 + 3);
    }
  }
  const [idx, err] = MeshoptSimplifier.simplifyWithAttributes(
    new Uint32Array(p.getIndices().getArray()),
    pos,
    3,
    at,
    5,
    [0.3, 0.3, 0.3, 0.6, 0.6],
    null,
    Math.round(want) * 3,
    0.2,
    [],
  );
  p.getIndices().setArray(idx);
  console.log("  error", err.toFixed(4));
}
function keepLongest(p, want) {
  const idx = p.getIndices().getArray(),
    pos = p.getAttribute("POSITION"),
    n = pos.getCount(),
    up = Int32Array.from({ length: n }, (_, i) => i);
  const find = (a) => {
    while (up[a] !== a) a = up[a] = up[up[a]];
    return a;
  };
  for (let i = 0; i < idx.length; i += 3) {
    up[find(idx[i])] = find(idx[i + 1]);
    up[find(idx[i + 1])] = find(idx[i + 2]);
  }
  // the exporter splits vertices along hard edges: join the ones that coincide
  const at = new Map(),
    v = [0, 0, 0];
  for (let i = 0; i < n; i++) {
    pos.getElement(i, v);
    const k = v.map((x) => x.toFixed(6)).join();
    if (at.has(k)) up[find(i)] = find(at.get(k));
    else at.set(k, i);
  }
  const hairs = new Map();
  for (let i = 0; i < idx.length; i += 3) {
    const r = find(idx[i]);
    (hairs.get(r) ?? hairs.set(r, []).get(r)).push(idx[i], idx[i + 1], idx[i + 2]);
  }
  const long = (h) => {
    const lo = [9, 9, 9],
      hi = [-9, -9, -9];
    for (const i of h) {
      pos.getElement(i, v);
      for (let k = 0; k < 3; k++) {
        lo[k] = Math.min(lo[k], v[k]);
        hi[k] = Math.max(hi[k], v[k]);
      }
    }
    return Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]);
  };
  const kept = [];
  for (const h of [...hairs.values()].map((h) => [long(h), h]).sort((a, b) => b[0] - a[0])) {
    if (kept.length / 3 + h[1].length / 3 > want) break;
    kept.push(...h[1]);
  }
  p.getIndices().setArray(new Uint32Array(kept));
}

// positions stay in floats: quantizing them hides a scale in the bind matrices, and the game reads sizes from this mesh
await doc.transform(
  resample({ tolerance: 6e-5 }),
  dedup(),
  prune({ keepAttributes: true, keepLeaves: true }),
  reorder({ encoder: MeshoptEncoder, target: "size" }),
  quantize({
    pattern: /^(NORMAL|TANGENT|TEXCOORD_0|COLOR_0|JOINTS_0|WEIGHTS_0)$/,
    quantizeNormal: 10,
    quantizeTexcoord: 13,
    quantizeColor: 8,
    quantizeWeight: 8,
  }),
);
// what no clip and no mesh points at any more goes away
for (const a of root.listAccessors()) if (!a.listParents().some((x) => x.propertyType !== "Root")) a.dispose();
// a turn in 16 bits is exact to a hundredth of a degree and weighs half
for (const a of root.listAnimations())
  for (const c of a.listChannels()) {
    if (c.getTargetPath() !== "rotation") continue;
    const o = c.getSampler().getOutput();
    if (o.getComponentType() === 5126)
      o.setArray(Int16Array.from(o.getArray(), (x) => Math.round(Math.max(-1, Math.min(1, x)) * 32767))).setNormalized(true);
  }
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, doc);
let tri = 0;
for (const m of root.listMeshes()) for (const p of m.listPrimitives()) tri += p.getIndices().getCount() / 3;
console.log(
  "PACKED",
  out,
  (statSync(out).size / 1e6).toFixed(2),
  "MB",
  tri,
  "triangles",
  root
    .listAnimations()
    .map((a) => a.getName())
    .join(" "),
);
