// The sheet over a car that nobody has driven since spring, from the cloth that carcover.py dropped on it to what the game draws:
// fewer triangles, the seams where its three pieces are sewn, dust, and everything a pine lets fall.
//   node --experimental-transform-types tools/assets/carcover.mjs cloth.json out.glb
import { readFileSync, statSync } from "node:fs";
import { Document, NodeIO } from "@gltf-transform/core";
import { EXTMeshoptCompression, KHRMeshQuantization } from "@gltf-transform/extensions";
import { quantize, reorder } from "@gltf-transform/functions";
import { MeshoptEncoder, MeshoptSimplifier } from "meshoptimizer";
import { clamp, noise2, rng, smooth } from "../../src/core/math.ts";

const [src, out] = process.argv.slice(2),
  d = JSON.parse(readFileSync(src, "utf8")),
  P = Float32Array.from(d.P),
  Q = Float32Array.from(d.rest),
  n = P.length / 3;
await MeshoptEncoder.ready;
await MeshoptSimplifier.ready;
const at = (a, i) => [a[i * 3], a[i * 3 + 1], a[i * 3 + 2]],
  sub = (a, b) => a.map((v, k) => v - b[k]),
  add = (a, b, k = 1) => a.map((v, i) => v + b[i] * k),
  cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len = (a) => Math.hypot(...a),
  unit = (a) => {
    const l = len(a) || 1;
    return a.map((v) => v / l);
  },
  dot = (a, b) => a.reduce((t, v, k) => t + v * b[k], 0),
  lerp3 = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);

// squares cut along their shorter diagonal, all of them looking out
const T = [];
for (let i = 0; i < d.F.length; i += 4) {
  const [a, b, c, e] = d.F.slice(i, i + 4);
  if (c === e) T.push([a, b, c]);
  else if (len(sub(at(P, a), at(P, c))) < len(sub(at(P, b), at(P, e)))) T.push([a, b, c], [a, c, e]);
  else T.push([a, b, e], [b, c, e]);
}
const normals = (X) => {
  const N = new Float32Array(n * 3);
  for (const t of T) {
    const [a, b, c] = t.map((i) => at(X, i)),
      m = cross(sub(b, a), sub(c, a));
    for (const i of t) for (let k = 0; k < 3; k++) N[i * 3 + k] += m[k];
  }
  for (let i = 0; i < n; i++) {
    const m = unit(at(N, i));
    N.set(m, i * 3);
  }
  return N;
};
let R = normals(Q),
  up = 0;
for (let i = 0; i < n; i++) up += R[i * 3] * Q[i * 3];
if (up < 0) {
  T.forEach((t) => t.reverse());
  R = normals(Q);
}
const N = normals(P);

// three pieces of cloth: one that runs from hem to hem over the roof, and the two sides. The seams follow the shoulder of the car
const M = 60,
  z0 = Math.min(...d.rest.filter((_, i) => i % 3 === 2)),
  z1 = Math.max(...d.rest.filter((_, i) => i % 3 === 2)),
  bin = (z) => clamp((z - z0) / (z1 - z0), 0, 1) * (M - 1),
  sum = new Float64Array(M),
  many = new Float64Array(M);
for (let i = 0; i < n; i++) {
  const r = R[i * 3 + 1];
  if (r > 0.5 && r < 0.88 && Math.abs(R[i * 3]) > 0.35) {
    const k = Math.round(bin(Q[i * 3 + 2]));
    sum[k] += Math.abs(Q[i * 3]);
    many[k]++;
  }
}
let W = Array.from(sum, (v, k) => (many[k] ? v / many[k] : NaN));
for (let k = 1; k < M; k++) if (Number.isNaN(W[k])) W[k] = W[k - 1];
for (let k = M - 2; k >= 0; k--) if (Number.isNaN(W[k])) W[k] = W[k + 1];
for (let q = 0; q < 40; q++) W = W.map((v, k) => (W[Math.max(0, k - 1)] + 2 * v + W[Math.min(M - 1, k + 1)]) / 4);
const wide = (z) => {
    const b = bin(z),
      k = Math.min(M - 2, Math.floor(b));
    return W[k] + (W[k + 1] - W[k]) * (b - k);
  },
  off = (i) => Math.abs(Q[i * 3]) - wide(Q[i * 3 + 2]);
console.log(
  "shoulders at",
  W.filter((_, k) => k % 12 === 0)
    .map((v) => v.toFixed(2))
    .join(" "),
);

/** Grey polyester, ten years of sun. Dust lies where it is flat, mud where the wheels throw it, and rain left its lines on the sides. */
const top = Math.max(...d.P.filter((_, i) => i % 3 === 1)),
  low = Math.min(...d.P.filter((_, i) => i % 3 === 1));
function tint([x, y, z], [, ny]) {
  const flat = smooth(0.45, 0.95, ny),
    h = y - low,
    a = x * 1.7 + z,
    dust = clamp(
      flat * (0.3 + 0.6 * noise2(x * 3 + 4, z * 2.2)) +
        0.75 * smooth(0.34, 0.02, h) * (0.35 + 0.65 * noise2(a * 4, h * 6)) +
        0.3 * (1 - flat) * smooth(0.52, 0.86, noise2(a * 6.5, y * 0.8 + 3)),
      0,
      0.85,
    ),
    tone = 0.88 + 0.14 * noise2(a * 1.6, y * 2 + 8);
  return [
    [0.3, 0.235],
    [0.325, 0.215],
    [0.345, 0.18],
  ].map(([c, m]) => (c + (m - c) * dust) * tone);
}
const V = { p: [], n: [], c: [], t: [], i: [] },
  put = (p, m, c, t) => {
    V.p.push(...p);
    V.n.push(...m);
    V.c.push(...c);
    V.t.push(...t);
    return V.p.length / 3 - 1;
  };
// the cloth: a point on a seam belongs to both sides of it, each with its own thread
const kept = new Map(),
  one = (i, side) => {
    const k = i * 2 + side;
    if (!kept.has(k)) {
      const q = at(Q, i),
        p = at(P, i),
        m = at(N, i);
      kept.set(k, put(p, m, tint(p, m), side ? [q[2] / 0.9, q[1] / 0.9] : [q[0] / 0.9, (q[2] - (R[i * 3 + 2] > 0 ? 1 : -1) * q[1]) / 0.9]));
    }
    return kept.get(k);
  };
for (const t of T) {
  const side = t.reduce((s, i) => s + off(i), 0) > 0 ? 1 : 0;
  V.i.push(...t.map((i) => one(i, side)));
}
const cloth = V.i.length;

/** Fewer triangles where the cloth is flat. Folds are what it is about: a point that bends the light weighs as much as one that moves. */
function thin(share, error) {
  const all = new Float32Array(V.p),
    nor = new Float32Array(V.n),
    [ix, e] = MeshoptSimplifier.simplifyWithAttributes(
      Uint32Array.from(V.i.slice(0, cloth)),
      all,
      3,
      nor,
      3,
      [0.35, 0.35, 0.35],
      null,
      Math.floor((cloth * share) / 3) * 3,
      error,
      [],
    );
  console.log(`share ${share}: ${ix.length / 3} triangles, off by ${(e * 100).toFixed(2)}%`);
  return [...ix];
}

// a flat ribbon on the cloth: `line` is made of points with their normals
function ribbon(line, w, lift, dark, to) {
  let was = null;
  line.forEach(([p, m], k) => {
    const q = line[Math.max(0, k - 1)][0],
      r = line[Math.min(line.length - 1, k + 1)][0],
      s = unit(cross(m, unit(sub(r, q)))),
      c = tint(p, m).map((v) => v * dark),
      now = [-1, 0, 1].map((e) =>
        put(add(add(p, s, (e * w) / 2), m, e ? lift * 0.25 : lift), unit(add(m, s, e * 0.55)), e ? c.map((v) => v * 0.8) : c, [0, 0]),
      );
    if (was) for (const e of [0, 1]) to.push(was[e], was[e + 1], now[e], now[e], was[e + 1], now[e + 1]);
    was = now;
  });
}
const extra = [],
  seams = { 1: [], [-1]: [] };
// where the line of the shoulder crosses each triangle, carried from the pattern to the cloth
const cut = new Map(),
  mark = (a, b) => {
    const k = a < b ? `${a}_${b}` : `${b}_${a}`;
    if (!cut.has(k)) {
      const u = off(a) / (off(a) - off(b));
      cut.set(k, [lerp3(at(P, a), at(P, b), u), unit(lerp3(at(N, a), at(N, b), u)), lerp3(at(Q, a), at(Q, b), u)]);
    }
    return k;
  },
  next = new Map();
for (const t of T) {
  const e = [];
  for (let k = 0; k < 3; k++) {
    const a = t[k],
      b = t[(k + 1) % 3];
    if (off(a) * off(b) < 0) e.push(mark(a, b));
  }
  if (e.length === 2) for (const [a, b] of [e, [e[1], e[0]]]) next.set(a, [...(next.get(a) ?? []), b]);
}
const seen = new Set();
for (const [k, l] of next)
  if (l.length === 1 && !seen.has(k)) {
    const line = [];
    for (let q = k, was = null; q && !seen.has(q); ) {
      seen.add(q);
      line.push(cut.get(q));
      const f = next.get(q).find((v) => v !== was && !seen.has(v));
      was = q;
      q = f;
    }
    if (line.length > 40) seams[Math.sign(line[line.length >> 1][0][0])].push(line);
  }
for (const s of [1, -1])
  for (const l of seams[s]) {
    const even = l.filter((v, k) => !k || k === l.length - 1 || k % 2 === 0);
    for (let q = 0; q < 2; q++)
      for (let k = 1; k + 1 < even.length; k++)
        even[k] = [lerp3(even[k][0], lerp3(even[k - 1][0], even[k + 1][0], 0.5), 0.5), even[k][1], even[k][2]];
    ribbon(even, 0.02, 0.0035, 0.8, extra);
    console.log("seam", s, even.length, "points");
  }
// the hem: a band as wide as two fingers with the elastic inside
{
  const rim = new Set(d.hem),
    E = new Map();
  for (const t of T)
    for (let k = 0; k < 3; k++) {
      const a = t[k],
        b = t[(k + 1) % 3];
      if (rim.has(a) && rim.has(b)) {
        const id = a < b ? `${a}_${b}` : `${b}_${a}`;
        E.set(id, (E.get(id) ?? 0) + 1);
      }
    }
  const to = new Map();
  for (const [id, c] of E)
    if (c === 1) {
      const [a, b] = id.split("_").map(Number);
      to.set(a, [...(to.get(a) ?? []), b]);
      to.set(b, [...(to.get(b) ?? []), a]);
    }
  const from = [...to.keys()][0],
    loop = [from];
  for (let q = to.get(from)?.[0], was = from; q !== undefined && q !== from && loop.length < 2000; ) {
    loop.push(q);
    const f = to.get(q).find((v) => v !== was);
    was = q;
    q = f;
  }
  loop.push(from);
  console.log("hem", loop.length, "points");
  ribbon(
    loop.map((i) => [add(at(P, i), [0, 0.012, 0]), at(N, i)]),
    0.034,
    0.005,
    0.72,
    extra,
  );
}
// pine needles and leaves lie where it is flat, and most of them at the foot of the windscreen
{
  const r = rng(19),
    flat = T.filter((t) => t.every((i) => N[i * 3 + 1] > 0.8));
  let put_ = 0;
  for (let k = 0; k < 900 && put_ < 170; k++) {
    const t = flat[Math.floor(r() * flat.length)],
      q = lerp3(lerp3(at(P, t[0]), at(P, t[1]), r()), at(P, t[2]), r()),
      m = unit(at(N, t[0])),
      foot = Math.exp(-(((q[2] - 0.86) / 0.2) ** 2));
    if (r() > 0.18 + foot) continue;
    put_++;
    const leaf = r() < 0.34,
      a = r() * 6.283,
      l = leaf ? 0.02 + r() * 0.022 : 0.045 + r() * 0.03,
      h = leaf ? l * 0.55 : 0.0016,
      s = unit(cross(m, [Math.cos(a), 0, Math.sin(a)])),
      f = cross(s, m),
      dye = leaf
        ? [
            [0.2, 0.09, 0.03],
            [0.13, 0.06, 0.025],
            [0.26, 0.17, 0.05],
          ][Math.floor(r() * 3)]
        : [0.16, 0.085, 0.04];
    const v = (
        leaf
          ? [
              [-1, 0],
              [0, -1],
              [1, 0],
              [0, 1],
            ]
          : [
              [-1, -1],
              [1, -1],
              [1, 1],
              [-1, 1],
            ]
      ).map(([e, g]) => put(add(add(add(q, s, e * l), f, g * h), m, 0.004 + (leaf ? 0.006 * Math.abs(e) : 0)), m, dye, [0, 0])),
      w =
        dot(
          cross(
            sub(V.p.slice(v[1] * 3, v[1] * 3 + 3), V.p.slice(v[0] * 3, v[0] * 3 + 3)),
            sub(V.p.slice(v[2] * 3, v[2] * 3 + 3), V.p.slice(v[0] * 3, v[0] * 3 + 3)),
          ),
          m,
        ) > 0;
    extra.push(...(w ? [v[0], v[1], v[2], v[0], v[2], v[3]] : [v[0], v[2], v[1], v[0], v[3], v[2]]));
  }
  console.log(put_, "needles and leaves");
}

const doc = new Document(),
  buf = doc.createBuffer(),
  scene = doc.createScene(),
  mat = doc.createMaterial("sheet").setRoughnessFactor(0.62).setMetallicFactor(0);
function mesh(name, idx) {
  const map = new Map(),
    order = [];
  const I = Uint32Array.from(idx, (i) => {
      if (!map.has(i)) {
        map.set(i, order.length);
        order.push(i);
      }
      return map.get(i);
    }),
    take = (a, s) => Float32Array.from({ length: order.length * s }, (_, k) => a[order[Math.floor(k / s)] * s + (k % s)]),
    acc = (a, type, norm) => doc.createAccessor().setType(type).setArray(a).setNormalized(!!norm).setBuffer(buf);
  const p = doc
    .createPrimitive()
    .setMaterial(mat)
    .setIndices(acc(I, "SCALAR"))
    .setAttribute("POSITION", acc(take(V.p, 3), "VEC3"))
    .setAttribute("NORMAL", acc(take(V.n, 3), "VEC3"))
    .setAttribute(
      "TEXCOORD_0",
      acc(
        take(V.t, 2).map((v) => Math.round(v * 1024) / 1024),
        "VEC2",
      ),
    )
    .setAttribute(
      "COLOR_0",
      acc(
        Uint8Array.from({ length: order.length * 4 }, (_, k) =>
          k % 4 === 3 ? 255 : Math.round(clamp(V.c[order[k >> 2] * 3 + (k % 4)], 0, 1) * 255),
        ),
        "VEC4",
        true,
      ),
    );
  scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(p)));
  console.log(name, idx.length / 3, "triangles", order.length, "points");
}
mesh("sheet", [...thin(0.36, 0.004), ...extra]);
mesh("sheet_far", thin(0.06, 0.02));
await doc.transform(
  reorder({ encoder: MeshoptEncoder, target: "size" }),
  quantize({ quantizePosition: 14, quantizeNormal: 10, pattern: /^(POSITION|NORMAL)$/ }),
);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await new NodeIO()
  .registerExtensions([EXTMeshoptCompression, KHRMeshQuantization])
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder })
  .write(out, doc);
console.log(out, Math.round(statSync(out).size / 1024), "KB");
