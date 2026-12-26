// Lulù's neck. Her collar is a thread lost in the fur: in every photograph of her all one sees is the bell. The strap that used to be
// there wanted the fur cut short under it, and that was a black kerchief round her neck. So the fur grows back and the strap goes.
// Runs last, on both versions.   node tools/assets/lulu_neck.mjs <in.glb> <out.glb>
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { prune } from "@gltf-transform/functions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
import { Vector3 } from "three";
import { statSync } from "node:fs";

/** A point inside the neck and the way the neck goes, nose first (src/actors/lulu/collar.ts). Then the cut, in metres along the neck, and how long the fur is on the two sides of it, over 26 mm. */
const O = new Vector3(0, 0.236, 0.176),
  N = new Vector3(0, 0.6, 0.8).normalize(),
  FROM = -0.024,
  TO = 0.028,
  BEHIND = 15.2 / 26,
  AHEAD = 10.2 / 26;
const [src, out] = process.argv.slice(2);
await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder }),
  doc = await io.read(src),
  root = doc.getRoot();
const body = root
    .listMeshes()
    .find((m) => m.getName().startsWith("body"))
    .listPrimitives()[0],
  P = body.getAttribute("POSITION"),
  C = body.getAttribute("COLOR_0"),
  v = new Vector3(),
  p = [],
  c = [];
let grown = 0;
for (let i = 0; i < P.getCount(); i++) {
  P.getElement(i, p);
  v.set(...p).sub(O);
  if (v.length() > 0.11) continue;
  const s = v.dot(N);
  if (s < FROM || s > TO) continue;
  const k = (s - FROM) / (TO - FROM),
    want = BEHIND + (AHEAD - BEHIND) * k * k * (3 - 2 * k);
  C.getElement(i, c);
  if (c[0] >= want) continue;
  c[0] = want;
  C.setElement(i, c);
  grown++;
}
for (const m of root.listMeshes())
  if (/^collar/.test(m.getName())) {
    for (const n of root.listNodes()) if (n.getMesh() === m) n.dispose();
    m.dispose();
  }
// the tangents say where every hair points, and no material asks for them: they stay
await doc.transform(prune({ keepAttributes: true }));
await io.write(out, doc);
console.log("NECK", out.split("/").pop(), "fur grown back on", grown, "points", (statSync(out).size / 1e6).toFixed(2), "MB");
