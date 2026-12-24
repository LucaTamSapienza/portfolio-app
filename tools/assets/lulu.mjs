// Last mile for Lulù: the comb attribute becomes the tangent, textures become WebP, geometry and clips are packed.
// node tools/assets/lulu.mjs <raw.glb> <out.glb> [texture size]
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from "@gltf-transform/extensions";
import { dedup, prune, resample, reorder, quantize } from "@gltf-transform/functions";
import { MeshoptEncoder, MeshoptDecoder } from "meshoptimizer";
import sharp from "sharp";
import { statSync } from "node:fs";

const [src, out, size = "2048"] = process.argv.slice(2);
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });
const doc = await io.read(src);
const root = doc.getRoot();
for (const mesh of root.listMeshes())
  for (const prim of mesh.listPrimitives()) {
    const comb = prim.getAttribute("_COMB") ?? prim.getAttribute("_comb");
    if (comb) {
      const n = comb.getCount(), a = new Float32Array(n * 4), v = [0, 0, 0];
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
    const bone = c.getTargetNode()?.getName() ?? "", path = c.getTargetPath(), only = SMALL[a.getName()];
    const moves = path === "translation" && (bone === "hips" || bone.startsWith("toes"));
    if ((path !== "rotation" && !moves) || (only && (moves || !only.test(bone)))) { c.getSampler()?.dispose(); c.dispose(); }
  }
for (const t of root.listTextures()) {
  const px = await sharp(Buffer.from(t.getImage())).resize({ width: +size, withoutEnlargement: true }).webp({ quality: 88, smartSubsample: true }).toBuffer();
  t.setImage(new Uint8Array(px)).setMimeType("image/webp");
}
doc.createExtension(EXTTextureWebP).setRequired(true);
// positions stay in floats: quantizing them hides a scale in the bind matrices, and the game reads sizes from this mesh
await doc.transform(
  resample({ tolerance: 1e-5 }), dedup(), prune({ keepAttributes: true, keepLeaves: true }), reorder({ encoder: MeshoptEncoder, target: "size" }),
  quantize({ pattern: /^(NORMAL|TANGENT|TEXCOORD_0|COLOR_0|JOINTS_0|WEIGHTS_0)$/, quantizeNormal: 10, quantizeTexcoord: 13, quantizeColor: 8, quantizeWeight: 8 }),
);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, doc);
let tri = 0;
for (const m of root.listMeshes()) for (const p of m.listPrimitives()) tri += p.getIndices().getCount() / 3;
console.log("PACKED", out, (statSync(out).size / 1e6).toFixed(2), "MB", tri, "triangles", root.listAnimations().map((a) => a.getName()).join(" "));
