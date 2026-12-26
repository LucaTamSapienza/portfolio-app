// New pictures for a finished model, without building it again.
// node tools/assets/repaint.mjs <in.glb> <out.glb> <texture>=<picture.png>[:side][:fine] … [<material>.normal=<picture.png>[:side]]
// fine: for a dark cloth of one colour. The small format keeps five bits a channel, and on navy the last of them is a violet stain next to a green one.
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression } from "@gltf-transform/extensions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import sharp from "sharp";
await MeshoptDecoder.ready;
await MeshoptEncoder.ready;
const [src, out, ...jobs] = process.argv.slice(2),
  work = mkdtempSync(join(tmpdir(), "repaint-"));
const doc = await new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ "meshopt.decoder": MeshoptDecoder, "meshopt.encoder": MeshoptEncoder })
    .read(src),
  root = doc.getRoot(),
  io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ "meshopt.decoder": MeshoptDecoder, "meshopt.encoder": MeshoptEncoder });
for (const [k, job] of jobs.entries()) {
  const [name, rest] = job.split("="),
    [file, ...how] = rest.split(":"),
    fine = how.includes("fine"),
    side = how.find((v) => +v),
    png = join(work, `${k}.png`),
    ktx = join(work, `${k}.ktx2`),
    [mat, slot] = name.split("."),
    data = !!slot || /normal|orm/.test(name);
  let img = sharp(file).removeAlpha();
  if (side) img = img.resize(+side, +side);
  await img.png().toFile(png);
  execFileSync(
    "basisu",
    [
      "-ktx2",
      ...(fine
        ? ["-uastc", "-uastc_level", "2", "-uastc_rdo_l", "1.5"]
        : ["-q", slot || /normal/.test(name) ? "196" : data ? "160" : "235", "-comp_level", "2"]),
      ...(data ? ["-linear"] : []),
      "-mipmap",
      "-output_file",
      ktx,
      png,
    ],
    { stdio: "ignore" },
  );
  let t;
  if (slot) {
    const m = root.listMaterials().find((x) => x.getName() === mat);
    t = m.getNormalTexture() ?? doc.createTexture(`${mat}_normal`);
    m.setNormalTexture(t);
    m.getNormalTextureInfo().setTexCoord(m.getBaseColorTextureInfo().getTexCoord()).setWrapS(33071).setWrapT(33071);
  } else t = root.listTextures().find((x) => x.getName() === name);
  if (!t) throw new Error(`no texture ${name}`);
  t.setImage(new Uint8Array(readFileSync(ktx))).setMimeType("image/ktx2");
  console.log(name, (statSync(ktx).size / 1024) | 0, "KB");
}
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, doc);
rmSync(work, { recursive: true });
console.log(out.split("/").pop(), (statSync(src).size / 1e6).toFixed(2), "->", (statSync(out).size / 1e6).toFixed(2), "MB");
