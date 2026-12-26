// Turns the working files of a room into what the game downloads: set.glb, the sheets of the room and of its hero,
// the light of three lamps, set.json.      node tools/blender/sets/pack.mjs garage|office
import { readFileSync, writeFileSync, mkdirSync, statSync, existsSync, readdirSync } from "node:fs";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { join, resolve } from "node:path";
import { Document, NodeIO } from "@gltf-transform/core";
import { EXTMeshoptCompression, KHRMeshQuantization } from "@gltf-transform/extensions";
import { reorder, quantize } from "@gltf-transform/functions";
import { MeshoptEncoder } from "meshoptimizer";
import { closer } from "./closer.mjs";
const name = process.argv[2],
  what = process.argv[3] ?? "all",
  root = new URL("../../../", import.meta.url).pathname,
  DIR = resolve(root, process.env.ROOM_WORK ?? ".lavoro/tmp/interni", name),
  OUT = resolve(root, process.env.ROOM_OUT ?? ".lavoro/assets/sets", name);
mkdirSync(OUT, { recursive: true });
const meta = JSON.parse(readFileSync(join(DIR, "geometry.json"))),
  raw = readFileSync(join(DIR, "geometry.bin")),
  T = { "<f4": Float32Array, "<u4": Uint32Array },
  get = (k) => {
    const [at, shape, t] = meta.arrays[k],
      n = shape.reduce((a, b) => a * b, 1);
    return new T[t](Uint8Array.from(raw.subarray(at, at + n * 4)).buffer);
  };
const read = (f, d) => (existsSync(join(DIR, f)) ? JSON.parse(readFileSync(join(DIR, f))) : d),
  pads = read("pad.json", {}),
  soft = read("soft_all.json", { points: [] }),
  looks = JSON.parse(readFileSync(new URL("./moments.json", import.meta.url)))[name];

await MeshoptEncoder.ready;
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression, KHRMeshQuantization])
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder });
const doc = new Document(),
  buf = doc.createBuffer(),
  scene = doc.createScene(),
  mats = new Map(),
  nodes = new Map();
let triangles = 0;
const count = {};
const STEPS = +(process.env.STEPS ?? 4096),
  acc = (a, type, norm) => doc.createAccessor().setType(type).setArray(a).setNormalized(!!norm).setBuffer(buf),
  unit = (a, n = STEPS) => Uint16Array.from(a, (v) => Math.round((Math.round(Math.min(1, Math.max(0, v)) * n) / n) * 65535));
const mat = (m, b) => {
  const k = m + JSON.stringify(b ?? "");
  if (!mats.has(k)) {
    const q = doc
      .createMaterial(m)
      .setRoughnessFactor(b ? b[4] : 1)
      .setMetallicFactor(b ? 0 : 1);
    if (b) q.setBaseColorFactor([b[0], b[1], b[2], b[3]]);
    if (/^glass/.test(m)) q.setAlphaMode("BLEND");
    mats.set(k, q);
  }
  return mats.get(k);
};
const node = (n) => {
  if (!nodes.has(n)) nodes.set(n, doc.createNode(n));
  return nodes.get(n);
};
/** What moves keeps its pin where it was: the packing shifts and scales the node that holds the mesh, so that is another one, inside. */
const inside = (n) => {
  const k = `${n}.mesh`;
  if (!nodes.has(k)) node(n).addChild(node(k));
  return node(k);
};
for (const m of meta.meshes) {
  const g = (k) => get(`${m.key}/${k}`),
    F = g("F"),
    P = g("P"),
    p = doc
      .createPrimitive()
      .setMaterial(mat(m.mat, m.base))
      .setIndices(acc(P.length / 3 < 65536 ? Uint16Array.from(F) : F, "SCALAR"))
      .setAttribute("POSITION", acc(P, "VEC3"))
      .setAttribute("NORMAL", acc(g("N"), "VEC3"))
      .setAttribute("TEXCOORD_0", acc(unit(g("U")), "VEC2", true));
  if (!m.base) p.setAttribute("TEXCOORD_1", acc(unit(g("L"), 2048), "VEC2", true));
  if (meta.arrays[`${m.key}/W`])
    p.setAttribute(
      "COLOR_0",
      acc(
        Uint8Array.from(g("W"), (v) => Math.round(v * 255)),
        "VEC4",
        true,
      ),
    );
  const n = /^(room|desk)$/.test(m.node) ? node(m.node) : inside(m.node);
  let mesh = n.getMesh();
  if (!mesh) n.setMesh((mesh = doc.createMesh(m.node)));
  const same = mesh.listPrimitives().find((q) => q.getMaterial() === p.getMaterial());
  triangles += F.length / 3;
  count[m.node] = (count[m.node] ?? 0) + F.length / 3;
  if (same) glue(same, p);
  else mesh.addPrimitive(p);
}
/** Two pieces of the same matter become one draw. */
function glue(a, b) {
  const base = a.getAttribute("POSITION").getCount(),
    I = Uint32Array.from([...a.getIndices().getArray(), ...Array.from(b.getIndices().getArray(), (v) => v + base)]);
  a.getIndices().setArray(I);
  for (const k of a.listSemantics()) {
    const x = a.getAttribute(k),
      y = b.getAttribute(k).getArray(),
      z = x.getArray(),
      o = new z.constructor(z.length + y.length);
    o.set(z);
    o.set(y, z.length);
    x.setArray(o);
  }
  b.dispose();
}
Object.entries(pads).forEach(([k, [x, y, z, r]], i) => {
  // the shade a piece leaves on the bench goes away with it
  const cx = i % 3,
    cy = Math.floor(i / 3),
    u = [0, 1, 1, 0].map((v) => (cx + v) / 3),
    v = [1, 1, 0, 0].map((q) => (cy + q) / 2),
    p = doc
      .createPrimitive()
      .setMaterial(mat("glass_shade", [0, 0, 0, 1, 1]))
      .setIndices(acc(new Uint16Array([0, 1, 2, 0, 2, 3]), "SCALAR"))
      .setAttribute("POSITION", acc(new Float32Array([-r, 0, r, r, 0, r, r, 0, -r, -r, 0, -r]), "VEC3"))
      .setAttribute("NORMAL", acc(new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]), "VEC3"))
      .setAttribute("TEXCOORD_0", acc(new Float32Array(u.flatMap((q, j) => [q, v[j]])), "VEC2"));
  scene.addChild(
    node(`shade_${k}`)
      .setTranslation([x, y - 0.0013 + i * 0.0001, z])
      .setMesh(doc.createMesh(`shade_${k}`).addPrimitive(p)),
  );
});
const eyes = {};
for (const n of meta.nodes) {
  node(n.name).setTranslation(n.t).setRotation(n.r);
  if (n.fov) eyes[n.name] = { look: n.look.map((v) => +v.toFixed(4)), fov: n.fov };
}
for (const n of meta.nodes)
  if (n.parent) node(n.parent).addChild(node(n.name));
  else scene.addChild(node(n.name));
for (const n of ["room", "desk"]) if (nodes.has(n)) scene.addChild(node(n));
if (name === "garage") writeFileSync(join(DIR, "closer.json"), JSON.stringify(closer(doc)));
await doc.transform(
  reorder({ encoder: MeshoptEncoder, target: "size" }),
  quantize({
    quantizePosition: +(process.env.PB ?? 14),
    quantizeNormal: +(process.env.NB ?? 8),
    quantizationVolume: "mesh",
    pattern: /^(POSITION|NORMAL)$/,
  }),
);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write(join(OUT, "set.glb"), doc);

const run = promisify(execFile),
  basis = (src, out, ...a) =>
    existsSync(join(DIR, src))
      ? run("nice", ["basisu", "-file", join(DIR, src), ...a, "-ktx2", "-output_file", join(OUT, out)], { maxBuffer: 1e8 })
      : null;
const small = ["-etc1s", "-comp_level", "2", "-mipmap"],
  fine = ["-uastc", "-uastc_level", "1", "-mipmap", "-linear"],
  hdr = ["-hdr", "-uastc_level", "2"],
  jobs = [];
if (what === "all" || what === "maps")
  jobs.push(
    () => basis("out_room_colour.png", "room_colour.ktx2", ...small, "-q", name === "garage" ? "110" : "40"),
    () =>
      Promise.all([
        basis("out_room_orm.png", "room_orm.ktx2", ...small, "-linear", "-q", "64"),
        basis("out_room_normal.png", "room_normal.ktx2", ...small, "-linear", "-q", "100"),
      ]),
    () =>
      Promise.all([
        basis("out_hero_colour.png", "hero_colour.ktx2", ...small, "-q", "128"),
        basis("out_hero_orm.png", "hero_orm.ktx2", ...small, "-linear", "-q", "66"),
        basis("out_hero_normal.png", "hero_normal.ktx2", ...small, "-linear", "-q", "230"),
      ]),
  );
if (what === "all" || what === "light" || what === "still")
  jobs.push(() =>
    Promise.all([
      basis("light_still.exr", "light.ktx2", ...hdr),
      basis("light_all.exr", "light_all.ktx2", ...hdr),
      basis("shade_still.exr", "light_shade.ktx2", ...hdr),
      basis("shade_all.exr", "light_all_shade.ktx2", ...hdr),
      basis("light_alone.exr", "light_alone.ktx2", ...hdr),
      basis("light_rest.exr", "light_rest.ktx2", ...hdr),
      basis("out_shade.png", "shade.ktx2", ...fine),
    ]),
  );
if (name === "garage" && /^(all|maps)$/.test(what))
  await run(join(root, "tools/blender/street/uvrun.sh"), [
    join(root, "tools/blender/sets/closer.py"),
    DIR,
    join(root, ".lavoro/scarichi/interni-ph/tex/plywood"),
  ]);
for (const j of jobs) await j();
const files = readdirSync(OUT)
    .filter((f) => /\.(glb|ktx2)$/.test(f))
    .sort(),
  bytes = Object.fromEntries(files.map((f) => [f, statSync(join(OUT, f)).size])),
  round = (a) => a.map((v) => +v.toFixed(4));
writeFileSync(
  join(OUT, "set.json"),
  JSON.stringify({
    name,
    version: 1,
    files,
    bytes,
    triangles,
    eyes,
    ...looks,
    /** name, where, the two heights; then for each height six sides (+x -x +y -y +z -z), and for each side bulb, screen, day */ soft: soft.points.map(
      ([n, at, y, e]) => ({ name: n, at: round(at), y: round(y), light: e }),
    ),
  }),
);
console.log(
  `${name}: ${(files.reduce((a, f) => a + bytes[f], 0) / 1e6).toFixed(2)} MB, ${triangles} triangles`,
  bytes,
  JSON.stringify(count),
);
