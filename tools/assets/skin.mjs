// How his skin shines, painted by place on the picture the body already has: oil on the forehead, the nose and the lips, dry cheeks, a beard shaved in the morning. One gloss all over is wax.
// node tools/assets/skin.mjs <body.glb> <its orm as png> <out.glb>      the png comes from 05_props, or from `basisu -unpack -no_ktx`
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression } from "@gltf-transform/extensions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import sharp from "sharp";
await MeshoptDecoder.ready;
await MeshoptEncoder.ready;
const [src, png, out] = process.argv.slice(2),
  io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ "meshopt.decoder": MeshoptDecoder, "meshopt.encoder": MeshoptEncoder });
const doc = await io.read(src),
  root = doc.getRoot(),
  { data, info } = await sharp(png).removeAlpha().raw().toBuffer({ resolveWithObject: true }),
  W = info.width,
  H = info.height;
const smooth = (a, b, x) => {
    const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
    return t * t * (3 - 2 * t);
  },
  spot = (p, x, y, z, r) => smooth(r, r * 0.3, Math.hypot(Math.abs(p[0]) - x, p[1] - y, p[2] - z));
/** Less is shinier. Metres, standing, in front is +z. */
const change = (p) => {
  if (p[1] < 1.56) return 0;
  const front = smooth(0.05, 0.11, p[2]);
  return (
    front *
      (-0.11 * smooth(1.69, 1.715, p[1]) * smooth(0.06, 0.02, Math.abs(p[0])) -
        0.13 * spot(p, 0, 1.672, 0.172, 0.03) -
        0.1 * spot(p, 0, 1.614, 0.155, 0.018) +
        0.1 * spot(p, 0.045, 1.64, 0.12, 0.045) +
        0.08 * smooth(1.61, 1.585, p[1])) +
    0.05 * (1 - front)
  );
};
const done = new Uint8Array(W * H);
let n = 0,
  lo = 9,
  hi = -9,
  was = 0;
for (const m of root.listMeshes())
  for (const q of m.listPrimitives()) {
    if (q.getMaterial()?.getName() !== "skin") continue;
    const P = q.getAttribute("POSITION"),
      T = q.getAttribute("TEXCOORD_0"),
      I = q.getIndices().getArray(),
      node = root.listNodes().find((x) => x.getMesh() === m),
      skin = node.getSkin(),
      J = q.getAttribute("JOINTS_0"),
      ib = skin.getInverseBindMatrices(),
      name = skin.listJoints(),
      world = (j) => name[j].getWorldMatrix();
    // the points are packed small and the skeleton opens them again: where they are is asked to the bones
    const mul = (M, v) => [0, 1, 2].map((r) => M[r] * v[0] + M[4 + r] * v[1] + M[8 + r] * v[2] + M[12 + r]),
      at = (i) => {
        const p = P.getElement(i, []),
          j = J.getElement(i, []),
          w = q.getAttribute("WEIGHTS_0").getElement(i, []),
          o = [0, 0, 0];
        let s = 0;
        for (let k = 0; k < 4; k++)
          if (w[k]) {
            const u = mul(world(j[k]), mul(ib.getElement(j[k], []), p));
            s += w[k];
            for (let c = 0; c < 3; c++) o[c] += u[c] * w[k];
          }
        return o.map((x) => x / s);
      };
    const V = Array.from({ length: P.getCount() }, (_, i) => at(i));
    if (process.env.SHOW) {
      const y = V.map((v) => v[1]),
        z = V.filter((v) => v[1] > 1.6 && Math.abs(v[0]) < 0.004)
          .sort((a, b) => b[2] - a[2])
          .slice(0, 12);
      console.log("height", Math.min(...y), Math.max(...y));
      console.log(z.map((v) => v.map((x) => x.toFixed(3)).join(" ")).join("\n"));
    }
    for (let t = 0; t < I.length; t += 3) {
      const f = [I[t], I[t + 1], I[t + 2]],
        c = f.map((i) => V[i]);
      if (Math.max(...c.map((v) => v[1])) < 1.56) continue;
      const uv = f.map((i) => {
          const [x, y] = T.getElement(i, []);
          return [x * W - 0.5, y * H - 0.5];
        }),
        [a, b, d] = uv,
        det = (b[1] - d[1]) * (a[0] - d[0]) + (d[0] - b[0]) * (a[1] - d[1]);
      if (Math.abs(det) < 1e-6) continue;
      for (let y = Math.max(0, Math.floor(Math.min(a[1], b[1], d[1])) - 2); y <= Math.min(H - 1, Math.max(a[1], b[1], d[1]) + 2); y++)
        for (let x = Math.max(0, Math.floor(Math.min(a[0], b[0], d[0])) - 2); x <= Math.min(W - 1, Math.max(a[0], b[0], d[0]) + 2); x++) {
          const k = ((b[1] - d[1]) * (x - d[0]) + (d[0] - b[0]) * (y - d[1])) / det,
            l = ((d[1] - a[1]) * (x - d[0]) + (a[0] - d[0]) * (y - d[1])) / det,
            o = 1 - k - l,
            inside = Math.min(k, l, o);
          if (inside < -0.25 || done[y * W + x] === 2 || (done[y * W + x] && inside < 0)) continue;
          const first = !done[y * W + x],
            e = change([0, 1, 2].map((r) => k * c[0][r] + l * c[1][r] + o * c[2][r])),
            g = (y * W + x) * 3 + 1;
          if (!first) continue;
          done[y * W + x] = inside >= 0 ? 2 : 1;
          was += data[g];
          n++;
          lo = Math.min(lo, e);
          hi = Math.max(hi, e);
          data[g] = Math.round(Math.min(0.86, Math.max(0.28, data[g] / 255 + e)) * 255);
        }
    }
  }
console.log("texels", n, "roughness was", (was / n / 255).toFixed(2), "changes", lo.toFixed(2), hi.toFixed(2));
const dir = mkdtempSync(join(tmpdir(), "skin-")),
  f = join(dir, "orm");
await sharp(data, { raw: info })
  .png()
  .toFile(f + ".png");
if (process.env.SHOW) await sharp(f + ".png").toFile(process.env.SHOW);
execFileSync("basisu", ["-ktx2", "-q", "160", "-comp_level", "2", "-linear", "-mipmap", "-output_file", f + ".ktx2", f + ".png"], {
  stdio: "ignore",
});
const t = root.listTextures().find((x) => x.getName() === "skin_orm");
t.setImage(new Uint8Array(readFileSync(f + ".ktx2"))).setMimeType("image/ktx2");
rmSync(dir, { recursive: true });
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, doc);
console.log(out.split("/").pop(), "skin_orm", (t.getImage().length / 1024) | 0, "KB");
