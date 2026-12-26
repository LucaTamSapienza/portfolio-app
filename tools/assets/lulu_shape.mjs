// Lulù's build and the length of her hair. From behind the scooter she was a column: a cat who sits has shoulders wider than her head. And her
// paws had three millimetres of hair lying flat, which is clay. Runs after lulu_coat and lulu_neck, on both versions, once.
//   node tools/assets/lulu_shape.mjs <in.glb> <out.glb>
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
import { statSync } from "node:fs";

const [src, out] = process.argv.slice(2);
await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder }),
  doc = await io.read(src),
  root = doc.getRoot();
const node = root.listNodes().find((n) => n.getName() === "body"),
  body = node.getMesh().listPrimitives()[0],
  bones = node
    .getSkin()
    .listJoints()
    .map((j) => j.getName()),
  S = (n) => body.getAttribute(n),
  n = S("POSITION").getCount();
if (node.getExtras().shaped) throw new Error("she has been through here already");
node.setExtras({ ...node.getExtras(), shaped: true });
const smooth = (a, b, x) => {
    const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
    return t * t * (3 - 2 * t);
  },
  bump = (a, m, b, x) => smooth(a, m, x) * (1 - smooth(m, b, x)),
  e = [],
  w = [];
const P = Array.from({ length: n }, (_, i) => [...S("POSITION").getElement(i, e)]),
  N = Array.from({ length: n }, (_, i) => [...S("NORMAL").getElement(i, e)]),
  main = P.map((_, i) => {
    S("JOINTS_0").getElement(i, e);
    S("WEIGHTS_0").getElement(i, w);
    return bones[e[w.indexOf(Math.max(...w))]];
  });
// the bones of a leg are thin and what holds them is at the ends: heel and wrist stand out only if what is between them does not. Round its own middle, height by height
const SHAFTS = [
  ["foot", 0.024, 0.048, 0.078, 0.17],
  ["forearm", 0.026, 0.05, 0.092, 0.13],
];
for (const side of ["l", "r"])
  for (const [bone, a, m, b, k] of SHAFTS) {
    const own = P.map((_, i) => i).filter(
      (i) =>
        (side === "l" ? P[i][0] > 0 : P[i][0] < 0) &&
        P[i][1] > a - 0.01 &&
        P[i][1] < b + 0.01 &&
        (bone === "foot" ? P[i][2] < -0.05 : P[i][2] > 0.1) &&
        /foot|shin|toes_h|forearm|hand/.test(main[i]),
    );
    const mid = (y) => {
      let x = 0,
        z = 0,
        all = 0;
      for (const i of own) {
        const g = Math.exp(-(((P[i][1] - y) / 0.007) ** 2));
        x += P[i][0] * g;
        z += P[i][2] * g;
        all += g;
      }
      return [x / all, z / all];
    };
    const moved = own.map((i) => {
      const c = mid(P[i][1]),
        s = 1 - k * bump(a, m, b, P[i][1]);
      return [i, c[0] + (P[i][0] - c[0]) * s, c[1] + (P[i][2] - c[1]) * s];
    });
    for (const [i, x, z] of moved) {
      P[i][0] = x;
      P[i][2] = z;
    }
  }
let hair = 0;
for (let i = 0; i < n; i++) {
  const [x, y, z] = P[i];
  // ribs and shoulders, a fifth wider, less and less towards belly, elbows and neck (the way the neck goes is that of src/actors/lulu/collar.ts)
  P[i][0] =
    x * (1 + 0.25 * smooth(-0.02, 0.085, z) * (1 - smooth(-0.062, 0.012, 0.6 * (y - 0.236) + 0.8 * (z - 0.176))) * smooth(0.06, 0.165, y));
  // the hair of a leg: down to eight millimetres on the back of the paw, short under it, where it is walked away
  S("COLOR_0").getElement(i, e);
  if (/hand|toes|foot|shin|forearm/.test(main[i]) && e[1] < 0.5) {
    const top = smooth(-0.55, 0.15, N[i][1]),
      toe = /toes/.test(main[i]) ? 6.6 : 8.2,
      want = (3.4 + (toe - 3.4) * top * smooth(0.001, 0.009, y)) / 26;
    if (e[0] < want) {
      e[0] = want;
      S("COLOR_0").setElement(i, e);
      hair++;
    }
  }
  S("POSITION").setElement(i, P[i]);
}
await io.write(out, doc);
console.log("SHAPE", out.split("/").pop(), "longer hair on", hair, "of", n, (statSync(out).size / 1e6).toFixed(2), "MB");
