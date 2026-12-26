// The body of a finished model as JSON, for whoever paints on its skin: tools/blender/luca/hands.py.
// node tools/assets/dump.mjs <luca.glb> <out.json> <folder for its textures>
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder } from "meshoptimizer";
import { writeFileSync } from "node:fs";
await MeshoptDecoder.ready;
const [src, out, dir] = process.argv.slice(2),
  doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.decoder": MeshoptDecoder }).read(src),
  root = doc.getRoot();
const node = (n) => root.listNodes().find((x) => x.getName() === n),
  body = node("body"),
  p = body.getMesh().listPrimitives()[0],
  skin = body.getSkin(),
  all = (q, s) => {
    const a = q.getAttribute(s);
    return Array.from({ length: a.getCount() }, (_, i) => a.getElement(i, []));
  };
const brows = all(node("hair").getMesh().listPrimitives()[0], "POSITION").filter((v) => v[2] > 0.1 && v[1] < 1.757);
writeFileSync(
  out,
  JSON.stringify({
    P: all(p, "POSITION"),
    N: all(p, "NORMAL"),
    T: all(p, "TEXCOORD_0"),
    I: [...p.getIndices().getArray()],
    names: skin.listJoints().map((j) => j.getName()),
    bind: skin.listJoints().map((_, i) => skin.getInverseBindMatrices().getElement(i, [])),
    brows,
  }),
);
if (dir) for (const t of root.listTextures()) writeFileSync(`${dir}/${t.getName()}.ktx2`, t.getImage());
