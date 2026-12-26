// Changes Lulù's coat and nothing else: the close drawing, and the one for whoever sees her from the saddle.
// node tools/assets/lulu_coat.mjs <in.glb> <coat_near.png> <coat_far.png> <out.glb> [size of the close one] [size of the far one]
// The far coat travels in the emissive slot, which fur does not use: src/actors/lulu/fur.ts takes it from there.
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
import sharp from "sharp";
import { statSync } from "node:fs";

const [src, near, far, out, size = "2048", small = "512"] = process.argv.slice(2);
await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });
const doc = await io.read(src),
  fur = doc
    .getRoot()
    .listMaterials()
    .find((m) => m.getName() === "fur");
const webp = async (f, px, quality) =>
  new Uint8Array(await sharp(f).resize({ width: +px, withoutEnlargement: true }).webp({ quality, smartSubsample: true }).toBuffer());
fur
  .getBaseColorTexture()
  .setImage(await webp(near, size, 80))
  .setMimeType("image/webp");
const t = fur.getEmissiveTexture() ?? doc.createTexture("coat_far");
t.setImage(await webp(far, small, 86)).setMimeType("image/webp");
fur.setEmissiveTexture(t).setEmissiveFactor([0, 0, 0]);
fur.getEmissiveTextureInfo().setMagFilter(9729).setMinFilter(9987);
await io.write(out, doc);
console.log(out.split("/").pop(), (statSync(out).size / 1e6).toFixed(2), "MB");
