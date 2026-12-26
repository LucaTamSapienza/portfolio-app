// The white plastic chair every Roman pavement has: small pictures, packed shape, a front that looks at +Z.
// node tools/assets/chair.mjs <plastic_monobloc_chair_01_1k.gltf> <out.glb>
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from "@gltf-transform/extensions";
import { dedup, prune, reorder, quantize, weld } from "@gltf-transform/functions";
import { MeshoptEncoder, MeshoptDecoder } from "meshoptimizer";
import sharp from "sharp";
import { statSync } from "node:fs";

const [src, out] = process.argv.slice(2);
await MeshoptEncoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });
const doc = await io.read(src),
  root = doc.getRoot();
for (const n of root.listNodes()) n.setName("chair");
for (const m of root.listMaterials()) {
  m.setName("plastic");
  // shade, roughness and metal already travel in one picture: the shade just has to be told
  m.setOcclusionTexture(m.getMetallicRoughnessTexture());
}
const SIZE = { diff: [512, 80], nor_gl: [512, 78], arm: [256, 80], rough: [256, 80] };
for (const t of root.listTextures()) {
  const [size, quality] = SIZE[Object.keys(SIZE).find((k) => (t.getURI() || t.getName()).includes(`_${k}`)) ?? "diff"];
  t.setImage(new Uint8Array(await sharp(Buffer.from(t.getImage())).resize(size).webp({ quality, smartSubsample: true }).toBuffer()))
    .setMimeType("image/webp")
    .setURI("");
}
doc.createExtension(EXTTextureWebP).setRequired(true);
await doc.transform(
  dedup(),
  weld(),
  prune(),
  reorder({ encoder: MeshoptEncoder }),
  quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12 }),
);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, doc);
console.log(
  out,
  `${Math.round(statSync(out).size / 1024)} KB`,
  root
    .listMeshes()
    .flatMap((m) => m.listPrimitives())
    .reduce((n, p) => n + p.getIndices().getCount() / 3, 0),
  "triangles",
);
