// Squeezes the trees: one mesh file, two sheets of two textures.   node tools/assets/trees.mjs <raw dir> <out dir>
import { execFile } from "node:child_process";
import { mkdirSync, statSync } from "node:fs";
import { promisify } from "node:util";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } from "@gltf-transform/extensions";
import { quantize, reorder } from "@gltf-transform/functions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";

const [src, out] = process.argv.slice(2),
  run = promisify(execFile);
mkdirSync(out, { recursive: true });
async function mesh() {
  await MeshoptEncoder.ready;
  const io = new NodeIO()
      .registerExtensions(ALL_EXTENSIONS)
      .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder }),
    doc = await io.read(`${src}/trees.glb`);
  // the same grid and the same formats for everybody: one shader for all
  await doc.transform(
    reorder({ encoder: MeshoptEncoder, target: "size" }),
    quantize({ quantizePosition: 12, quantizeNormal: 8, quantizeTexcoord: 16, quantizeColor: 8 }),
  );
  doc.createExtension(KHRMeshQuantization).setRequired(true);
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  await io.write(`${out}/trees.glb`, doc);
  const kinds = new Set(
    doc
      .getRoot()
      .listMeshes()
      .flatMap((m) =>
        m.listPrimitives().map((p) =>
          p
            .listSemantics()
            .sort()
            .map((s) => `${s}:${p.getAttribute(s).getComponentType()}:${p.getAttribute(s).getType()}`)
            .join(" "),
        ),
      ),
  );
  if (kinds.size > 1) throw new Error(`trees: ${kinds.size} vertex formats\n${[...kinds].join("\n")}`);
}
const basis = (n, ...how) => run("nice", ["basisu", "-ktx2", ...how, "-mipmap", "-output_file", `${out}/${n}.ktx2`, `${src}/${n}.png`]);
await Promise.all([
  mesh(),
  basis("leaf_c", "-q", "215"),
  basis("leaf_n", "-linear", "-q", "150"),
  basis("bark_c", "-q", "170"),
  basis("bark_n", "-linear", "-q", "170"),
]);
for (const f of ["trees.glb", "leaf_c.ktx2", "leaf_n.ktx2", "bark_c.ktx2", "bark_n.ktx2"])
  console.log(f, (statSync(`${out}/${f}`).size / 1024).toFixed(0), "KB");
