// Turns the working files of the monument into what the game downloads:  node tools/blender/colosseum/pack.mjs DIR OUT [--draft]
// <out>/pieces.bin (three levels of detail each), stone_c.ktx2 and stone_n.ktx2 (one layer per piece), plus the light from sheets.py
import { readFileSync, writeFileSync, existsSync, mkdirSync, statSync, readdirSync } from "node:fs";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { join } from "node:path";
import { MeshoptEncoder, MeshoptSimplifier } from "meshoptimizer";
import { npz } from "./npz.mjs";

const run = promisify(execFile),
  [DIR, OUT] = process.argv.slice(2),
  draft = process.argv.includes("--draft");
mkdirSync(OUT, { recursive: true });
await MeshoptEncoder.ready;
await MeshoptSimplifier.ready;
const light = JSON.parse(readFileSync(join(OUT, "light.json"))),
  names = light.names;
// Three levels of a piece share their points, so they travel once: ten bytes of place and unfolding, three of normal, three of what it is.
// reorderMesh renames the points as it goes: the far levels want its order of triangles but the names they already have
const tidy = (i) => {
  const [names] = MeshoptEncoder.reorderMesh(i, true, true),
    back = new Uint32Array(names.length);
  names.forEach((to, was) => to !== 0xffffffff && (back[to] = was));
  return i.map((x) => back[x]);
};
const log = [],
  parts = [],
  index = {};
let from = 0;
const add = (u8) => {
  const pad = Buffer.alloc((4 - (u8.length % 4)) % 4),
    at = from;
  parts.push(Buffer.from(u8), pad);
  from += u8.length + pad.length;
  return [at, u8.length];
};
for (const n of names) {
  const z = npz(join(DIR, `${n}.mesh.npz`)),
    P = z.P.data,
    F = Uint32Array.from(z.F.data),
    N = z.N.data,
    uv = z.uv.data,
    M = z.mask.data,
    V = P.length / 3,
    A = new Float32Array(V * 5);
  for (let i = 0; i < V; i++) A.set([N[i * 3], N[i * 3 + 1], N[i * 3 + 2], uv[i * 2], uv[i * 2 + 1]], i * 5);
  // never across two charts: such a triangle would show whatever the picture holds between them
  const at = (ratio, err) =>
      MeshoptSimplifier.simplifyWithAttributes(
        F,
        P,
        3,
        A,
        5,
        [0.35, 0.35, 0.35, 1.5, 1.5],
        null,
        Math.floor((F.length * ratio) / 3) * 3,
        err,
        ["Prune"],
      )[0],
    L = [F, at(0.27, 0.02), at(0.07, 0.09)];
  log.push(`${n} ${L.map((l) => l.length / 3).join("/")}`);
  const near = Uint32Array.from(F),
    [remap, unique] = MeshoptEncoder.reorderMesh(near, true, true),
    lo = [1e9, 1e9, 1e9],
    hi = [-1e9, -1e9, -1e9];
  for (let i = 0; i < P.length; i++) {
    lo[i % 3] = Math.min(lo[i % 3], P[i]);
    hi[i % 3] = Math.max(hi[i % 3], P[i]);
  }
  const size = Math.max(...hi.map((h, k) => h - lo[k])),
    v = new Uint8Array(unique * 16),
    d = new DataView(v.buffer);
  for (let i = 0; i < V; i++) {
    const o = remap[i];
    if (o === 0xffffffff) continue;
    for (let k = 0; k < 3; k++) {
      d.setUint16(o * 16 + k * 2, Math.round(((P[i * 3 + k] - lo[k]) / size) * 16383), true);
      d.setInt8(o * 16 + 10 + k, Math.round(N[i * 3 + k] * 31) * 4);
      d.setUint8(o * 16 + 13 + k, Math.round((k < 2 ? M[i * 4 + k] : 0) * 255));
    }
    for (let k = 0; k < 2; k++) d.setUint16(o * 16 + 6 + k * 2, Math.round(uv[i * 2 + k] * 8191), true);
  }
  index[n] = {
    count: unique,
    lo: lo.map((x) => +x.toFixed(5)),
    step: size / 16383,
    vertices: add(MeshoptEncoder.encodeVertexBuffer(v, unique, 16)),
    lods: L.map((l) => {
      const i = l === F ? near : tidy(Uint32Array.from(l, (x) => remap[x]));
      return [i.length, ...add(MeshoptEncoder.encodeIndexBuffer(new Uint8Array(i.buffer), i.length, 4))];
    }),
  };
}
writeFileSync(join(OUT, "pieces.bin"), Buffer.concat(parts));
if (!process.argv.includes("--shapes")) {
  const layers = (s) => names.flatMap((n) => ["-file", join(DIR, `${n}_${s}.png`)]),
    px = String(draft ? 512 : 768);
  await Promise.all(
    [
      ["c", "-srgb", 88],
      ["n", "-linear", 44],
    ].map(([s, space, quality]) =>
      run(
        "nice",
        [
          "basisu",
          ...layers(s),
          "-resample",
          px,
          px,
          "-tex_type",
          "2darray",
          "-ktx2",
          "-etc1s",
          "-q",
          String(quality),
          "-comp_level",
          draft ? "1" : "2",
          space,
          "-mipmap",
          "-output_file",
          join(OUT, `stone_${s}.ktx2`),
        ],
        { maxBuffer: 1 << 26 },
      ),
    ),
  );
}
if (existsSync(join(DIR, "stains.png")))
  await run("basisu", [
    "-file",
    join(DIR, "stains.png"),
    "-etc1s",
    "-q",
    "200",
    "-comp_level",
    "2",
    "-srgb",
    "-mipmap",
    "-ktx2",
    "-output_file",
    join(OUT, "stains.ktx2"),
  ]);
const files = readdirSync(OUT).filter((f) => !/json|glb/.test(f) && existsSync(join(OUT, f))),
  bytes = Object.fromEntries(files.map((f) => [f, statSync(join(OUT, f)).size]));
writeFileSync(join(OUT, "colosseum.json"), JSON.stringify({ version: 1, ...light, pieces: index, bytes }));
console.log(log.join("  "));
console.log(`PACK ${(Object.values(bytes).reduce((a, b) => a + b, 0) / 1e6).toFixed(2)} MB`, bytes);
