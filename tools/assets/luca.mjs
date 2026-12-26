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
const QUALITY = "etc1s-4";
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });
const doc = await io.read(src),
  root = doc.getRoot();
if (clips === "noclips")
  for (const a of root.listAnimations()) {
    for (const c of a.listChannels()) c.dispose();
    for (const s of a.listSamplers()) s.dispose();
    a.dispose();
  }
// Bones never stretch and only the pelvis and the backpack travel.
for (const a of root.listAnimations())
  for (const c of a.listChannels()) {
    const bone = c.getTargetNode()?.getName() ?? "",
      path = c.getTargetPath();
    if (path === "scale" || (path === "translation" && !/^(pelvis|backpack)$/.test(bone))) {
      c.getSampler()?.dispose();
      c.dispose();
    }
  }
// wool and denim share one picture: by content alone they are the same material, and the game tells cloths apart by name
await doc.transform(dedup({ keepUniqueNames: true }));
// Hair is cut out, not blended: the game sorts nothing and gets clean edges from alpha to coverage.
for (const m of root.listMaterials()) if (m.getName() === "hair") m.setAlphaMode("MASK").setAlphaCutoff(0.55);
// Encoding is the slow part and most pictures do not change between two runs: keep what was made, by content.
const work = join(tmpdir(), "luca-ktx2");
mkdirSync(work, { recursive: true });
for (const t of root.listTextures()) {
  const name = t.getName() || "texture",
    data = /normal|orm/.test(name),
    f = join(
      work,
      createHash("sha1")
        .update(Buffer.from(t.getImage()))
        .update(size + name + QUALITY + "n196")
        .digest("hex"),
    );
  if (!existsSync(f + ".ktx2")) {
    let img = sharp(Buffer.from(t.getImage()));
    const meta = await img.metadata();
    const side = Math.min(+size, meta.width);
    if (side < meta.width) img = img.resize(side, side);
    await img.png().toFile(f + ".png");
    // The weave comes from its own tiles, so the big normal maps only hold folds and stitches and can take the small format.
    const how = /normal/.test(name) ? ["-q", "196", "-comp_level", "3"] : ["-q", /orm/.test(name) ? "160" : "235", "-comp_level", "2"];
    execFileSync("basisu", ["-ktx2", ...how, ...(data ? ["-linear"] : []), "-mipmap", "-output_file", f + ".ktx2", f + ".png"], {
      stdio: "ignore",
    });
  }
  const b = readFileSync(f + ".ktx2");
  t.setImage(new Uint8Array(b)).setMimeType("image/ktx2");
  console.log("TEX", name, (b.length / 1024) | 0, "KB");
}
doc.createExtension(KHRTextureBasisu).setRequired(true);
// Weaves are laid in metres on the first UV set. Four metres become one unit, a quarter to the side, so that they fit in
// sixteen bits like everything else: src/actors/luca/cloth.ts knows. Parts without textures lose their coordinates.
const WOVEN = /^(denim|knit|strap|strap_pad|backpack_fabric)(_walk|_sit|_hoop)?$/,
  PLAIN = /^(plastic|button|zip|liner|lining|helmet_rubber|reflective|visor)$/;
// Positions stay in floats: quantizing them needs one scale per mesh, and these meshes share a skeleton. But nobody sees
// less than a tenth of a millimetre, and with the last bits at zero they pack much smaller.
const done = new Set();
for (const m of root.listMeshes())
  for (const p of m.listPrimitives()) {
    const n = p.getMaterial()?.getName() ?? "";
    const at = p.getAttribute("POSITION");
    if (!done.has(at)) {
      done.add(at);
      at.setArray(Float32Array.from(at.getArray(), (v) => Math.round(v * 16384) / 16384));
    }
    for (const q of p.listTargets()) {
      const d = q.getAttribute("POSITION");
      if (d && !done.has(d)) {
        done.add(d);
        d.setArray(Float32Array.from(d.getArray(), (v) => Math.round(v * 8192) / 8192));
      }
    }
    if (PLAIN.test(n)) {
      p.setAttribute("TEXCOORD_0", null);
      p.setAttribute("TEXCOORD_1", null);
    }
    if (/^strap/.test(n)) p.setAttribute("TEXCOORD_1", null);
    const a = WOVEN.test(n) && p.getAttribute("TEXCOORD_0");
    if (a && !done.has(a)) {
      done.add(a);
      a.setArray(
        Float32Array.from(a.getArray(), (v) => {
          const w = v / 4 + 0.25;
          if (w < 0 || w > 1) throw new Error(`${n}: cloth wider than the unit`);
          return w;
        }),
      );
    }
  }
await doc.transform(
  resample({ tolerance: 1e-5 }),
  prune({ keepAttributes: true, keepLeaves: true }),
  reorder({ encoder: MeshoptEncoder, target: "size" }),
  quantize({
    pattern: /^(NORMAL|TEXCOORD_\d|COLOR_0|JOINTS_0|WEIGHTS_0)$/,
    quantizeTexcoord: 16,
    quantizeNormal: 10,
    quantizeColor: 8,
    quantizeWeight: 8,
  }),
);
// Reordering and quantizing work on copies and leave the originals behind: whoever is used by nothing goes.
for (const a of root.listAccessors()) if (!a.listParents().some((p) => p.propertyType !== "Root")) a.dispose();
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
