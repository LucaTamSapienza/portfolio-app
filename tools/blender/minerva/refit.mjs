// New bronze and no more fist of stone, without cooking her again: takes the finished shapes, puts the metal of bronze.py in and leaves the hand out
// (hand.py makes a better one, in a file of its own). Also writes the stone that is left as plain numbers, for whoever has to throw shadows on the new hand.
//   node tools/blender/minerva/refit.mjs <colossus.glb> <colossus_far.glb> <bronze.json> <out folder> <solid.json>
import { readFileSync, writeFileSync } from "node:fs";
import { NodeIO } from "@gltf-transform/core";
import { EXTMeshoptCompression, KHRMeshQuantization } from "@gltf-transform/extensions";
import { prune } from "@gltf-transform/functions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
const [near, far, metal, out, solid] = process.argv.slice(2),
  B = JSON.parse(readFileSync(metal));
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression, KHRMeshQuantization])
  .registerDependencies({ "meshopt.decoder": MeshoptDecoder, "meshopt.encoder": MeshoptEncoder });
for (const [file, name] of [
  [near, "colossus"],
  [far, "colossus_far"],
]) {
  const doc = await io.read(file),
    stay = { P: [], I: [] };
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    const M = node.getWorldMatrix(),
      at = (p) => [0, 1, 2].map((r) => M[r] * p[0] + M[4 + r] * p[1] + M[8 + r] * p[2] + M[12 + r]),
      who = node.getName() || mesh.getName();
    for (const p of mesh.listPrimitives()) {
      const pos = p.getAttribute("POSITION"),
        I = p.getIndices(),
        n = pos.getCount();
      if (/bronze/.test(who) || /bronze/.test(p.getMaterial()?.getName() ?? "")) {
        if (name === "colossus") {
          // from far away nobody can see a dent
          const q = (a, type, size) => doc.createAccessor().setType(type).setArray(a).setBuffer(doc.getRoot().listBuffers()[0]),
            back = invert(M),
            P = new Float32Array(B.P.length),
            N = new Float32Array(B.N);
          for (let i = 0; i < P.length; i += 3) {
            const v = [B.P[i], B.P[i + 1], B.P[i + 2]];
            for (let r = 0; r < 3; r++) P[i + r] = back[r] * v[0] + back[4 + r] * v[1] + back[8 + r] * v[2] + back[12 + r];
          }
          for (const s of p.listSemantics()) p.setAttribute(s, null);
          p.setAttribute("POSITION", q(P, "VEC3"));
          p.setAttribute(
            "NORMAL",
            q(
              Int16Array.from(N, (x) => Math.round(x * 32767)),
              "VEC3",
            ).setNormalized(true),
          );
          /* the game moves these numbers by hand: positions stay plain */ p.setAttribute("TEXCOORD_0", q(new Float32Array(B.U), "VEC2"));
          p.setIndices(q(new Uint32Array(B.I), "SCALAR"));
        } else {
          // its shaft was sewn inside out too: the rows of the sheet that belong to it are turned round, once
          const uv = p.getAttribute("TEXCOORD_0"),
            N = p.getAttribute("NORMAL"),
            shaft = (i) => {
              const v = uv.getElement(i, [])[1] * 2048;
              return v > 1668 && v < 1832;
            },
            P = (i) => at(pos.getElement(i, [])),
            foot = [5.35, 0, 0.55],
            axis = [0.0317, 0.999, -0.0317];
          let out = 0,
            all = 0;
          for (let i = 0; i < n; i++)
            if (shaft(i)) {
              const r = P(i).map((x, k) => x - foot[k]),
                h = r.reduce((a, x, k) => a + x * axis[k], 0),
                m = N.getElement(i, []);
              all++;
              if (r.reduce((a, x, k) => a + (x - axis[k] * h) * m[k], 0) > 0) out++;
            }
          if (out < all / 2) {
            const J = Array.from({ length: I.getCount() }, (_, t) => I.getScalar(t));
            for (let t = 0; t < J.length; t += 3)
              if (shaft(J[t]) && shaft(J[t + 1]) && shaft(J[t + 2])) [J[t + 1], J[t + 2]] = [J[t + 2], J[t + 1]];
            p.setIndices(I.clone().setArray(new Uint32Array(J)));
            for (let i = 0; i < n; i++)
              if (shaft(i))
                N.setElement(
                  i,
                  N.getElement(i, []).map((x) => -x),
                );
          }
          console.log(`${name}: ${all} points of the shaft, ${out} looked outwards`);
        }
        continue;
      }
      // the hand is a body of its own: what hangs together and stands at the foot of the spear
      const W = Array.from({ length: n }, (_, i) => at(pos.getElement(i, []))),
        top = new Map(),
        key = (i) => W[i].map((x) => x.toFixed(3)).join(),
        find = (k) => {
          while ((top.get(k) ?? k) !== k) k = top.get(k);
          return k;
        };
      for (let t = 0; t < I.getCount(); t += 3) {
        const [a, b, c] = [0, 1, 2].map((k) => find(key(I.getScalar(t + k))));
        top.set(b, a);
        top.set(find(c), a);
      }
      const box = new Map();
      for (let i = 0; i < n; i++) {
        const r = find(key(i)),
          e = box.get(r) ?? [0, 0, 0];
        e[0] += W[i][0];
        e[1] = Math.max(e[1], W[i][1]);
        e[2]++;
        box.set(r, e);
      }
      const gone = new Set([...box].filter(([, e]) => e[0] / e[2] > 4.85).map(([r]) => r)),
        kept = [];
      for (let t = 0; t < I.getCount(); t += 3)
        if (!gone.has(find(key(I.getScalar(t))))) for (let k = 0; k < 3; k++) kept.push(I.getScalar(t + k));
      console.log(
        `${name}: ${box.size} bodies of stone, ${gone.size} left out, ${I.getCount() / 3} triangles before, ${kept.length / 3} after`,
      );
      p.setIndices(I.clone().setArray(new Uint32Array(kept)));
      if (name === "colossus") add(stay, W.flat(), kept);
    }
  }
  if (name === "colossus") writeFileSync(solid, JSON.stringify(stay));
  await doc.transform(prune({ keepAttributes: true })); // the old bronze was still in the bag
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  await io.write(`${out}/${name}.glb`, doc);
}
function add(to, P, I) {
  const k = to.P.length / 3;
  for (const x of P) to.P.push(+x.toFixed(4));
  for (const i of I) to.I.push(i + k);
}
function invert(m) {
  const s = Math.hypot(m[0], m[1], m[2]),
    k = 1 / (s * s),
    R = [m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0].map((x) => x * k),
    t = [0, 1, 2].map((r) => -(R[r] * m[12] + R[4 + r] * m[13] + R[8 + r] * m[14]));
  return [...R, ...t, 1];
} // a scale and a turn, nothing else
