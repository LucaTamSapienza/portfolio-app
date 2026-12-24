// Last mile for Luca and his backpack: textures become KTX2, geometry and clips are packed.
// node tools/assets/luca.mjs <raw.glb> <out.glb> [largest texture side] [clips from another file: "noclips" drops them]
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRTextureBasisu } from "@gltf-transform/extensions";
import { dedup, prune, resample, reorder, quantize } from "@gltf-transform/functions";
import { MeshoptEncoder, MeshoptDecoder } from "meshoptimizer";
import sharp from "sharp";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [src, out, size = "2048", clips = ""] = process.argv.slice(2);
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });
const doc = await io.read(src), root = doc.getRoot();
if (clips === "noclips") for (const a of root.listAnimations()) { for (const c of a.listChannels()) c.dispose(); for (const s of a.listSamplers()) s.dispose(); a.dispose(); }
// Bones never stretch and only the pelvis and the backpack travel.
for (const a of root.listAnimations()) for (const c of a.listChannels()) {
  const bone = c.getTargetNode()?.getName() ?? "", path = c.getTargetPath();
  if (path === "scale" || (path === "translation" && !/^(pelvis|backpack)$/.test(bone))) { c.getSampler()?.dispose(); c.dispose(); }
}
await doc.transform(dedup());
// Hair is cut out, not blended: the game sorts nothing and gets clean edges from alpha to coverage.
for (const m of root.listMaterials()) if (m.getName() === "hair") m.setAlphaMode("MASK").setAlphaCutoff(0.35);
// Encoding is the slow part and most pictures do not change between two runs: keep what was made, by content.
const work = join(tmpdir(), "luca-ktx2"); mkdirSync(work, { recursive: true });
for (const t of root.listTextures()) {
  const name = t.getName() || "texture", data = /normal|orm/.test(name), f = join(work, createHash("sha1").update(Buffer.from(t.getImage())).update(size + name).digest("hex"));
  if (!existsSync(f + ".ktx2")) {
  let img = sharp(Buffer.from(t.getImage())); const meta = await img.metadata();
  const side = Math.min(+size, meta.width); if (side < meta.width) img = img.resize(side, side);
  await img.png().toFile(f + ".png");
  // Normals need every direction right, colours and occlusion do not.
  const how = /normal/.test(name) ? ["-uastc", "-uastc_level", "2", "-uastc_rdo_l", "1.0"] : ["-q", /orm/.test(name) ? "160" : "235", "-comp_level", "2"];
  execFileSync("basisu", ["-ktx2", ...how, ...(data ? ["-linear"] : []), "-mipmap", "-output_file", f + ".ktx2", f + ".png"], { stdio: "ignore" });
  }
  const b = readFileSync(f + ".ktx2"); t.setImage(new Uint8Array(b)).setMimeType("image/ktx2"); console.log("TEX", name, (b.length / 1024) | 0, "KB");
}
doc.createExtension(KHRTextureBasisu).setRequired(true);
// Positions stay in floats, because quantizing them hides a scale in the bind matrices, but nobody needs less than
// a tenth of a millimetre: with the last bits at zero they pack to a third.
for (const m of root.listMeshes()) for (const p of m.listPrimitives()) for (const [name, step] of [["POSITION", 16384], ["TEXCOORD_0", 8192], ["TEXCOORD_1", 8192]]) {
  const a = p.getAttribute(name); if (a) a.setArray(Float32Array.from(a.getArray(), (v) => Math.round(v * step) / step));
}
await doc.transform(
  resample({ tolerance: 1e-5 }), prune({ keepAttributes: true, keepLeaves: true }), reorder({ encoder: MeshoptEncoder, target: "size" }),
  quantize({ pattern: /^(NORMAL|COLOR_0|JOINTS_0|WEIGHTS_0)$/, quantizeNormal: 10, quantizeColor: 8, quantizeWeight: 8 }),
);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, doc);
let tri = 0; for (const m of root.listMeshes()) for (const p of m.listPrimitives()) tri += p.getIndices().getCount() / 3;
console.log("PACKED", out, (statSync(out).size / 1e6).toFixed(2), "MB", tri, "triangles", root.listAnimations().map((a) => a.getName()).join(" "));
