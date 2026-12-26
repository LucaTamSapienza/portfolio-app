// Unfolding the head left crumbs: islands of one or two triangles with a few texels of their own, some of them painted black. One sat between the
// eyebrows, where everybody looks. Each crumb takes the place on the sheet of the skin around it. Nothing else moves.
//   node tools/blender/minerva/mend.mjs IN.glb OUT.glb
import { NodeIO } from "@gltf-transform/core";
import { EXTMeshoptCompression, KHRMeshQuantization } from "@gltf-transform/extensions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
const [from, to] = process.argv.slice(2),
  CRUMB = 2;
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO()
    .registerExtensions([EXTMeshoptCompression, KHRMeshQuantization])
    .registerDependencies({ "meshopt.decoder": MeshoptDecoder, "meshopt.encoder": MeshoptEncoder }),
  doc = await io.read(from);
for (const mesh of doc.getRoot().listMeshes())
  for (const p of mesh.listPrimitives()) {
    const pos = p.getAttribute("POSITION"),
      uv = p.getAttribute("TEXCOORD_0"),
      I = p.getIndices(),
      n = pos.getCount(),
      top = Array.from({ length: n }, (_, i) => i),
      find = (i) => {
        while (top[i] !== i) i = top[i] = top[top[i]];
        return i;
      };
    for (let t = 0; t < I.getCount(); t += 3) {
      const [a, b, c] = [0, 1, 2].map((k) => find(I.getScalar(t + k)));
      top[b] = a;
      top[find(c)] = a;
    }
    const size = new Map(),
      here = new Map(),
      P = Array.from({ length: n }, (_, i) => pos.getElement(i, [])),
      key = (i) => P[i].join();
    for (let t = 0; t < I.getCount(); t += 3) {
      const r = find(I.getScalar(t));
      size.set(r, (size.get(r) ?? 0) + 1);
    }
    for (let i = 0; i < n; i++) (here.get(key(i)) ?? here.set(key(i), []).get(key(i))).push(i);
    const crumbs = new Map();
    for (let i = 0; i < n; i++) {
      const r = find(i);
      if ((size.get(r) ?? 0) <= CRUMB && size.has(r)) (crumbs.get(r) ?? crumbs.set(r, []).get(r)).push(i);
    }
    let done = 0,
      alone = 0;
    const old = Array.from({ length: n }, (_, i) => uv.getElement(i, []));
    for (const [r, v] of crumbs) {
      const votes = new Map();
      for (const i of v)
        for (const j of here.get(key(i))) {
          const q = find(j);
          if (q !== r && size.get(q) > CRUMB) votes.set(q, (votes.get(q) ?? 0) + 1);
        }
      const best = [...votes].sort((a, b) => b[1] - a[1] || size.get(b[0]) - size.get(a[0]))[0]?.[0];
      if (best === undefined) {
        alone++;
        continue;
      }
      const skin = [];
      for (let j = 0; j < n; j++) if (find(j) === best) skin.push(j);
      for (const i of v) {
        const d = (j) => Math.hypot(...P[i].map((x, k) => x - P[j][k]));
        uv.setElement(i, old[skin.reduce((a, b) => (d(b) < d(a) ? b : a))]);
      }
      done++;
    }
    console.log(`${mesh.getName()}: ${n} points, ${size.size} islands, ${done} crumbs put back, ${alone} left alone`);
  }
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write(to, doc);
