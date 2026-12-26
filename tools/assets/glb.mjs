// Operations on GLB files as they are: textures move out to files of their own, so that each can come when it is needed, and
// a model can leave its close-up version behind. Nothing is decoded, nothing changes shape.
import { NodeIO, PropertyType } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression } from "@gltf-transform/extensions";
import { dedup, prune, quantize, reorder, weld } from "@gltf-transform/functions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";

const MESHOPT = ["EXT_meshopt_compression", "KHR_meshopt_compression"],
  EXT = { "image/ktx2": "ktx2", "image/webp": "webp", "image/png": "png", "image/jpeg": "jpg" };
export function open(b) {
  const n = b.readUInt32LE(12);
  return { json: JSON.parse(b.subarray(20, 20 + n).toString("utf8")), bin: b.subarray(28 + n, 28 + n + b.readUInt32LE(20 + n)) };
}
/** Back to one file, with only the bytes that somebody still points to. */
export function close({ json, bin }, used) {
  const chunks = [],
    n = json.bufferViews.length;
  let at = 0;
  for (let i = 0; i < n; i++) {
    const v = json.bufferViews[i],
      packed = MESHOPT.map((e) => v.extensions?.[e]).find(Boolean),
      where = packed ?? v;
    if (!used.has(i)) {
      json.bufferViews[i] = { buffer: 0, byteOffset: 0, byteLength: 1 };
      continue;
    }
    const from = where.byteOffset ?? 0,
      b = bin.subarray(from, from + where.byteLength);
    while (at % 4) {
      chunks.push(Buffer.alloc(1));
      at++;
    }
    where.byteOffset = at;
    chunks.push(b);
    at += b.length;
  }
  while (at % 4 || !at) {
    chunks.push(Buffer.alloc(1));
    at++;
  }
  json.buffers[0].byteLength = at;
  const text = Buffer.from(JSON.stringify(json)),
    j = Buffer.concat([text, Buffer.alloc((4 - (text.length % 4)) % 4, 32)]),
    head = Buffer.alloc(20),
    mid = Buffer.alloc(8);
  head.write("glTF", 0);
  head.writeUInt32LE(2, 4);
  head.writeUInt32LE(28 + j.length + at, 8);
  head.writeUInt32LE(j.length, 12);
  head.write("JSON", 16);
  mid.writeUInt32LE(at, 0);
  mid.write("BIN\0", 4);
  return Buffer.concat([head, j, mid, ...chunks]);
}
/** The buffer views that the nodes of the scene, and the clips, still need. */
export function needed(json) {
  const used = new Set(),
    nodes = new Set(),
    acc = (i) => {
      if (i === undefined) return;
      const a = json.accessors[i];
      if (a.bufferView !== undefined) used.add(a.bufferView);
      if (a.sparse) {
        used.add(a.sparse.indices.bufferView);
        used.add(a.sparse.values.bufferView);
      }
    },
    walk = (i) => {
      if (nodes.has(i)) return;
      nodes.add(i);
      (json.nodes[i].children ?? []).forEach(walk);
    };
  json.scenes.forEach((s) => s.nodes.forEach(walk));
  for (const i of nodes) {
    const o = json.nodes[i];
    if (o.mesh !== undefined)
      for (const p of json.meshes[o.mesh].primitives) {
        Object.values(p.attributes).forEach(acc);
        acc(p.indices);
        (p.targets ?? []).forEach((t) => Object.values(t).forEach(acc));
      }
    if (o.skin !== undefined) acc(json.skins[o.skin].inverseBindMatrices);
  }
  for (const a of json.animations ?? [])
    for (const s of a.samplers) {
      acc(s.input);
      acc(s.output);
    }
  for (const i of json.images ?? []) if (i.bufferView !== undefined) used.add(i.bufferView);
  return used;
}
/** Takes the pictures out. `folder` is relative to the model. */
export function strip(g, folder) {
  const out = [];
  (g.json.images ?? []).forEach((im, i) => {
    if (im.bufferView === undefined) return;
    const v = g.json.bufferViews[im.bufferView],
      name = `${folder}/${(im.name || `picture_${i}`).replace(/[^\w-]+/g, "_")}.${EXT[im.mimeType]}`;
    if (out.some((o) => o.name === name)) throw new Error(`two pictures called ${name}`);
    out.push({ name, data: Buffer.from(g.bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength)) });
    delete im.bufferView;
    im.uri = name;
  });
  return out;
}

let io = null;
async function reader() {
  await MeshoptEncoder.ready;
  await MeshoptDecoder.ready;
  return (io ??= new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder }));
}
const quiet = { debug() {}, info() {}, warn: console.warn, error: console.error },
  pack = (doc) =>
    doc
      .createExtension(EXTMeshoptCompression)
      .setRequired(true)
      .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
const rounder = () => {
  const done = new Set();
  return (a, k) => {
    if (!a || done.has(a)) return;
    done.add(a);
    const v = a.getArray();
    if (v instanceof Float32Array) a.setArray(Float32Array.from(v, (x) => Math.round(x * k) / k));
    else if (v instanceof Uint16Array && a.getNormalized() && k < 65535) {
      const s = 65535 / k;
      a.setArray(Uint16Array.from(v, (x) => Math.min(65535, Math.round(Math.round(x / s) * s))));
    }
  };
};
/** For bodies: the same vertices in the same order, with the digits that nobody sees at zero. A hundredth of a millimetre, a hundredth of a degree.
 *  `loose`: four times that, for the versions that are only seen small. */
export async function lean(b, loose = false) {
  const by = loose ? 4 : 1;
  const doc = await (await reader()).readBinary(new Uint8Array(b)),
    round = rounder();
  doc.setLogger(quiet);
  for (const m of doc.getRoot().listMeshes())
    for (const p of m.listPrimitives())
      for (const q of [p, ...p.listTargets()])
        for (const s of q.listSemantics())
          if (s === "POSITION") round(q.getAttribute(s), 65536 / 4 / by);
          else if (/^TEXCOORD/.test(s)) round(q.getAttribute(s), 16384 / by);
  for (const a of doc.getRoot().listAnimations())
    for (const c of a.listChannels()) round(c.getSampler().getOutput(), c.getTargetPath() === "rotation" ? 8192 / by : 16384 / by);
  pack(doc);
  return Buffer.from(await io.writeBinary(doc));
}
/** Only the things of the scene that pass. */
export const pick = (g, keep) => {
  const json = structuredClone(g.json),
    all = json.scenes[0].nodes.map((i) => json.nodes[i].name);
  json.scenes[0].nodes = json.scenes[0].nodes.filter((i) => keep(json.nodes[i].name, all));
  return { json, bin: g.bin };
};
/** The same, packed again with only their own points: some files keep the points of everything in one block. */
export async function only(b, keep) {
  const doc = await (await reader()).readBinary(new Uint8Array(b)),
    scene = doc.getRoot().listScenes()[0],
    all = scene.listChildren().map((n) => n.getName()),
    gone = [];
  doc.setLogger(quiet);
  for (const n of scene.listChildren()) if (!keep(n.getName(), all)) n.traverse((c) => gone.push(c));
  // a socket says where something goes, and that does not change with the distance
  for (const n of gone)
    if (/^socket_/.test(n.getName())) {
      const at = n.getWorldMatrix();
      n.getParentNode()?.removeChild(n);
      scene.addChild(n);
      n.setMatrix(at);
    } else n.setMesh(null);
  for (const n of gone) if (!/^socket_/.test(n.getName())) n.dispose();
  await doc.transform(
    prune({ keepAttributes: true, keepLeaves: true, keepSolidTextures: true, keepExtras: true }),
    reorder({ encoder: MeshoptEncoder, target: "size" }),
  );
  pack(doc);
  return Buffer.from(await io.writeBinary(doc));
}
/** Triangles of each thing in the file, by name. */
export const weights = ({ json }) =>
  json.nodes
    .filter((n) => n.mesh !== undefined)
    .map((n) => [n.name, json.meshes[n.mesh].primitives.reduce((t, p) => t + json.accessors[p.indices].count / 3, 0)]);
/** For the still part of a street, which the game keeps with normals of one byte: more would only travel. `keep`: which things stay. */
export async function street(b, keep = () => true) {
  const doc = await (await reader()).readBinary(new Uint8Array(b)),
    round = rounder();
  doc.setLogger(quiet);
  for (const n of doc.getRoot().listNodes()) if (!keep(n.getName())) n.dispose();
  await doc.transform(prune({ keepAttributes: true, keepLeaves: true }));
  for (const m of doc.getRoot().listMeshes())
    for (const p of m.listPrimitives()) {
      round(p.getAttribute("TEXCOORD_0"), 2048);
      const n = p.getAttribute("NORMAL");
      if (n && n.getComponentSize() > 1) {
        const v = new Int8Array(n.getCount() * 3),
          e = [];
        for (let i = 0; i < n.getCount(); i++) {
          n.getElement(i, e);
          v.set(
            e.slice(0, 3).map((x) => Math.round(x * 127)),
            i * 3,
          );
        }
        n.setArray(v).setNormalized(true);
      }
    }
  await doc.transform(reorder({ encoder: MeshoptEncoder, target: "size" }));
  pack(doc);
  return Buffer.from(await io.writeBinary(doc));
}
/** First packing, for models that come straight from Blender. Positions stay floats, because a wheel shares its space with the fork it
 *  turns in, but nobody sees less than a tenth of a millimetre: with the last bits at zero they pack three times smaller. */
export async function squeeze(b) {
  await reader();
  const doc = await io.readBinary(new Uint8Array(b)),
    done = new Set();
  doc.setLogger({ debug() {}, info() {}, warn: console.warn, error: console.error });
  await doc.transform(dedup({ propertyTypes: [PropertyType.ACCESSOR] }), weld()); // never the materials: two lamps that look the same are lit by different hands
  const round = (a, k) => {
    if (!a || done.has(a) || !(a.getArray() instanceof Float32Array)) return;
    done.add(a);
    a.setArray(Float32Array.from(a.getArray(), (v) => Math.round(v * k) / k));
  };
  for (const m of doc.getRoot().listMeshes())
    for (const p of m.listPrimitives()) {
      round(p.getAttribute("POSITION"), 16384);
      for (const s of p.listSemantics()) if (/^TEXCOORD/.test(s)) round(p.getAttribute(s), 8192);
    }
  await doc.transform(
    reorder({ encoder: MeshoptEncoder, target: "size" }),
    quantize({ pattern: /^(NORMAL|COLOR_0)$/, quantizeNormal: 10, quantizeColor: 8 }),
  );
  for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some((p) => p.propertyType !== "Root")) a.dispose();
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  return Buffer.from(await io.writeBinary(doc));
}
