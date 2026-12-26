// Turns the working files of a place into what the game downloads:
// <out>/still.glb (merged chunks), parts.glb (pieces), instances.bin, probes.bin, light.ktx2, road.ktx2, level.json
//   node tools/blender/street/pack.mjs DIR OUT
import { readFileSync, writeFileSync, mkdirSync, statSync, existsSync } from "node:fs";
import { inflateRawSync } from "node:zlib";
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { Document, NodeIO } from "@gltf-transform/core";
import { EXTMeshoptCompression, KHRMeshQuantization } from "@gltf-transform/extensions";
import { reorder, quantize, weld } from "@gltf-transform/functions";
import { MeshoptEncoder } from "meshoptimizer";
import { roadmaps } from "./roadmaps.mjs";

const [DIR, OUT] = process.argv.slice(2);
mkdirSync(OUT, { recursive: true });
/** The little of the npy/npz format that numpy writes here. */
function npz(file) {
  const b = readFileSync(file),
    out = {};
  let e = b.length - 22;
  while (b.readUInt32LE(e) !== 0x06054b50) e--;
  let n = b.readUInt16LE(e + 10),
    p = b.readUInt32LE(e + 16);
  if (p === 0xffffffff || n === 0xffff) {
    const z = Number(b.readBigUInt64LE(e - 20 + 8));
    n = Number(b.readBigUInt64LE(z + 32));
    p = Number(b.readBigUInt64LE(z + 48));
  }
  while (n--) {
    const m = b.readUInt16LE(p + 10),
      nl = b.readUInt16LE(p + 28),
      xl = b.readUInt16LE(p + 30),
      cl = b.readUInt16LE(p + 32),
      name = b.toString("utf8", p + 46, p + 46 + nl).replace(/\.npy$/, "");
    let size = b.readUInt32LE(p + 20),
      at = b.readUInt32LE(p + 42);
    if (at === 0xffffffff || size === 0xffffffff) throw new Error("zip64 entry");
    const s = at + 30 + b.readUInt16LE(at + 26) + b.readUInt16LE(at + 28),
      raw = m ? inflateRawSync(b.subarray(s, s + size)) : b.subarray(s, s + size),
      hl = raw.readUInt16LE(8),
      h = raw.toString("latin1", 10, 10 + hl),
      type = /'descr': '([^']+)'/.exec(h)[1],
      shape = [.../'shape': \(([^)]*)\)/.exec(h)[1].matchAll(/\d+/g)].map((x) => +x[0]);
    const T = { "<f4": Float32Array, "|u1": Uint8Array, "<u4": Uint32Array }[type];
    if (!T) throw new Error(`${name}: ${type}`);
    const data = Uint8Array.from(raw.subarray(10 + hl));
    out[name] = { data: new T(data.buffer), shape };
    p += 46 + nl + xl + cl;
  }
  return out;
}
const Z = npz(join(DIR, "scene.npz")),
  L = npz(join(DIR, "light.npz")),
  meta = JSON.parse(readFileSync(join(DIR, "scene.json"))),
  probes = JSON.parse(readFileSync(join(DIR, "probes.json")));
await MeshoptEncoder.ready;
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression, KHRMeshQuantization])
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder });

/** One grid for the whole street. Rounded on a grid of its own, every chunk missed its neighbours by a few millimetres, and the sky came through the
 *  crack as a row of white dots. Two millimetres a step; a chunk too long for sixteen bits takes steps twice as wide, all of it. */
function onGrid(list) {
  const box = new Map(),
    steps = new Map();
  for (const m of list) {
    const P = Z[`${m.key}/P`].data,
      b = box.get(m.chunk) ?? [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
    for (let i = 0; i < P.length; i++) {
      const k = i % 3;
      if (P[i] < b[k]) b[k] = P[i];
      if (P[i] > b[k + 3]) b[k + 3] = P[i];
    }
    box.set(m.chunk, b);
  }
  for (const [c, b] of box) {
    let step = 1 / 512;
    while (Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2 + 2 * step > 32767 * step) step *= 2;
    steps.set(c, { step, at: [0, 1, 2].map((k) => Math.round((b[k] + b[k + 3]) / 2 / step) * step) });
  }
  return (m) => {
    const { step, at } = steps.get(m.chunk);
    return { step, at, P: Int16Array.from(Z[`${m.key}/P`].data, (v, i) => Math.round(v / step) - at[i % 3] / step) };
  };
}
async function glb(list, file, shared = false) {
  const cut = shared ? onGrid(list) : null,
    doc = new Document(),
    buf = doc.createBuffer(),
    scene = doc.createScene(),
    mats = new Map();
  const acc = (t, type, norm) => doc.createAccessor().setType(type).setArray(t).setNormalized(!!norm).setBuffer(buf);
  for (const m of list) {
    const g = (k) => Z[`${m.key}/${k}`]?.data,
      q = cut?.(m);
    if (!mats.has(m.mat)) mats.set(m.mat, doc.createMaterial(m.mat));
    const p = doc
      .createPrimitive()
      .setMaterial(mats.get(m.mat))
      .setIndices(acc(g("F"), "SCALAR"))
      .setAttribute("POSITION", acc(q ? q.P : g("P"), "VEC3"))
      .setAttribute("NORMAL", acc(g("N"), "VEC3"))
      .setAttribute(
        "TEXCOORD_0",
        acc(
          g("uv").map((v) => Math.round(v * 2048) / 2048),
          "VEC2",
        ),
      )
      .setAttribute("COLOR_0", acc(g("tint"), "VEC4", true))
      .setAttribute("_MASK", acc(g("mask"), "VEC4", true));
    if (m.lm)
      p.setAttribute(
        "TEXCOORD_1",
        acc(
          Uint16Array.from(g("lm"), (v) => Math.round(Math.min(1, Math.max(0, v)) * 65535)),
          "VEC2",
          true,
        ),
      );
    const node = doc.createNode(`${m.chunk}|${m.mat}`).setMesh(doc.createMesh(`${m.chunk}|${m.mat}`).addPrimitive(p));
    if (q) node.setTranslation(q.at).setScale([q.step, q.step, q.step]);
    scene.addChild(node);
  }
  // texture coordinates are metres, far beyond 0..1: they stay floats, cut at half a millimetre so that they pack well; everything else shrinks
  await doc.transform(
    weld(),
    reorder({ encoder: MeshoptEncoder, target: "size" }),
    quantize({ quantizePosition: 14, quantizeNormal: 10, pattern: shared ? /^NORMAL$/ : /^(POSITION|NORMAL)$/ }),
  );
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(join(OUT, file), doc);
}
await glb(
  meta.meshes.filter((m) => m.kind === "still"),
  "still.glb",
  true,
);
await glb(
  meta.meshes.filter((m) => m.kind === "part"),
  "parts.glb",
);

/** Shared exponent colour, the RGB9E5 of the graphics card. */
function rgb9e5(r, g, b) {
  const c = (v) => Math.min(65408, Math.max(0, v));
  r = c(r);
  g = c(g);
  b = c(b);
  const m = Math.max(r, g, b);
  if (m < 1e-6) return 0;
  let e = Math.max(-16, Math.floor(Math.log2(m))) + 16,
    d = 2 ** (e - 24);
  if (Math.floor(m / d + 0.5) === 512) {
    d *= 2;
    e++;
  }
  return ((e << 27) | (Math.round(b / d) << 18) | (Math.round(g / d) << 9) | Math.round(r / d)) >>> 0;
}
const e5 = (a) => {
  const o = new Uint32Array(a.length / 3);
  for (let i = 0; i < o.length; i++) o[i] = rgb9e5(a[i * 3], a[i * 3 + 1], a[i * 3 + 2]);
  return o;
};
// per piece: position, yaw, scale (7 floats), colour + seed (4 bytes), then six colours of light
const groups = [],
  I = e5(L.inst.data),
  rows = [];
let from = 0;
for (const name of meta.parts) {
  const g = (k) => Z[`i/${name}/${k}`].data,
    n = g("yaw").length;
  groups.push({ name, from, count: n });
  for (let i = 0; i < n; i++) {
    const r = new ArrayBuffer(56),
      f = new Float32Array(r, 0, 7),
      c = new Uint8Array(r, 28, 4);
    f.set([
      g("pos")[i * 3],
      g("pos")[i * 3 + 1],
      g("pos")[i * 3 + 2],
      g("yaw")[i],
      g("scale")[i * 3],
      g("scale")[i * 3 + 1],
      g("scale")[i * 3 + 2],
    ]);
    for (let k = 0; k < 3; k++) c[k] = Math.round(g("color")[i * 3 + k] * 255);
    c[3] = Math.round(g("seed")[i] * 255);
    new Uint32Array(r, 32, 6).set(I.subarray((from + i) * 6, (from + i) * 6 + 6));
    rows.push(Buffer.from(r));
  }
  from += n;
}
writeFileSync(join(OUT, "instances.bin"), Buffer.concat(rows));
writeFileSync(join(OUT, "probes.bin"), Buffer.from(e5(L.grid.data).buffer));
const basis = (...a) => execFileSync("nice", ["basisu", ...a], { stdio: "ignore" });
basis("-file", join(DIR, "lightmap.hdr"), "-hdr", "-uastc_level", "1", "-ktx2", "-output_file", join(OUT, "light.ktx2"));
roadmaps(DIR, OUT);
const skyinfo = JSON.parse(readFileSync(new URL(`../../../.lavoro/tmp/strade/tex/sky_${meta.place}.json`, import.meta.url))),
  s = meta.sky,
  h = Math.hypot(...s.sunToward),
  el = (s.sunElevation * Math.PI) / 180,
  E = Math.max(...skyinfo.sunE);
const at = (n, i) => groups.find((g) => g.name === n).from + i;
// a sky with another grade is brighter, and of another colour, for what nobody baked as well
const luma = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b,
  blue = skyinfo.haze[0].map((v, i) => v * (s.grade?.sky?.[i] ?? 1));
const files = ["still.glb", "parts.glb", "instances.bin", "probes.bin", "light.ktx2", "road.ktx2", "marks.ktx2"].filter((f) =>
  existsSync(join(OUT, f)),
);
const level = {
  place: meta.place,
  version: 1,
  covers: ["ground", "buildings", "walls", "portals"],
  files,
  bytes: Object.fromEntries(files.map((f) => [f, statSync(join(OUT, f)).size])),
  instances: { stride: 56, groups },
  probes,
  road: meta.roadSheet && {
    cols: meta.roadSheet[0],
    rows: meta.roadSheet[1],
    strips: meta.rows.map((r) => [r[0], r[1]]),
    length: 24,
    widths: Object.fromEntries(Object.entries(meta.roads).map(([k, v]) => [k, v.width])),
  },
  sky: { file: `sky_${meta.place}.ktx2` },
  sun:
    E > 0
      ? {
          toward: [(s.sunToward[0] / h) * Math.cos(el), Math.sin(el), (s.sunToward[1] / h) * Math.cos(el)],
          color: skyinfo.sunE.map((v) => +(v / E).toFixed(4)),
          intensity: +E.toFixed(3),
        }
      : null,
  skyE: +(skyinfo.skyE * luma(s.grade?.sky ?? [1, 1, 1])).toFixed(3),
  ...(s.grade?.sky && { bare: blue.map((v) => +(v / luma(blue)).toFixed(3)) }),
  exposure: { borgata: 1.25, sanlorenzo: 1.4, martes: 0.66, minerva: 1.6, colosseo: 2.2 }[meta.place] ?? 1.25,
  ...(meta.shift && { shift: meta.shift }),
  anchors: { ...meta.anchors, ...(meta.anchors.office && { office: meta.anchors.office.map(([n, i, ...r]) => [at(n, i), ...r]) }) },
  lit: (meta.lit ?? []).map(([n, i, ...c]) => [at(n, i), ...c]),
  night: !!meta.night,
  walls: meta.walls,
  haze: {
    away: skyinfo.haze[0],
    toward: skyinfo.haze[1],
    density: { borgata: 0.0014, sanlorenzo: 0.0008, martes: 0.0008, minerva: 0.0009, colosseo: 0.0006 }[meta.place],
  },
};
writeFileSync(join(OUT, "level.json"), JSON.stringify(level));
console.log(`${meta.place}: ${(files.reduce((a, f) => a + level.bytes[f], 0) / 1e6).toFixed(2)} MB`, level.bytes);
