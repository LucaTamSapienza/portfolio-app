// Lulù's collar, made to measure on the finished model: one closed strap that lies on the skin of her neck and moves with it,
// and the fur under it cut short. Runs last, on both versions, because each has its own triangles.
// node tools/assets/lulu_collar.mjs <in.glb> <out.glb> [check]
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";
import { Matrix4, Quaternion, Vector3 } from "three";
import { statSync } from "node:fs";

/** Where it lies: a point inside the neck and the way the neck goes, nose first. Then metres: half its width, its thickness, the air under it. */
const O = new Vector3(0, 0.236, 0.176), N = new Vector3(0, 0.6, 0.8).normalize(), HALF = 0.0044, THICK = 0.0021, AIR = 0.0004; let SEG = 72;
/** The fur is cut up to here behind the strap and in front of it, where it would fall over it, and is back to its length after `BACK` more. */
const CUT = [-0.0075, 0.0125], BACK = 0.012, SHORT = 0.02;

const [src, out, check] = process.argv.slice(2), SKIN = +(process.env.SKIN ?? 0.5), KEEP = !!process.env.KEEP;
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });
const doc = await io.read(src), root = doc.getRoot(), mesh = (n) => root.listMeshes().find((m) => m.getName().startsWith(n)), nodeOf = (n) => root.listNodes().find((x) => x.getMesh() === mesh(n));
const body = mesh("body").listPrimitives()[0], skin = nodeOf("body").getSkin(), joints = skin.listJoints(), all = (p, s, k) => { const a = p.getAttribute(s), v = []; return Array.from({ length: a.getCount() }, (_, i) => a.getElement(i, v).slice(0, k)); };
const P = all(body, "POSITION", 3).map((p) => new Vector3(...p)), J = all(body, "JOINTS_0", 4), W = all(body, "WEIGHTS_0", 4), I = body.getIndices().getArray();
const X = new Vector3(1, 0, 0), Y = new Vector3().crossVectors(N, X); if (Y.y > 0) Y.negate(); // angle 0 on her left, a quarter turn at the throat

// ---- the outline of the neck in that plane, and what moves each point of it
const near = []; for (let i = 0; i < I.length; i += 3) if (P[I[i]].distanceTo(O) < 0.1) near.push([I[i], I[i + 1], I[i + 2]]);
const e1 = new Vector3(), e2 = new Vector3(), h = new Vector3(), s = new Vector3(), q = new Vector3();
function hit(o, d, tris, at) { let best = null; for (const t of tris) { const [a, b, c] = t.map((i) => at[i]); e1.subVectors(b, a); e2.subVectors(c, a); h.crossVectors(d, e2); const k = e1.dot(h); if (Math.abs(k) < 1e-12) continue; s.subVectors(o, a); const u = s.dot(h) / k; if (u < -1e-5 || u > 1 + 1e-5) continue; q.crossVectors(s, e1); const v = d.dot(q) / k; if (v < -1e-5 || u + v > 1 + 1e-5) continue; const r = e2.dot(q) / k; if (r > 0 && (!best || r < best.r)) best = { r, t, w: [1 - u - v, u, v] }; } return best; }
const way = (j) => { const a = (2 * Math.PI * j) / SEG; return new Vector3().addScaledVector(X, Math.cos(a)).addScaledVector(Y, Math.sin(a)); };
const rows = Array.from({ length: SEG }, (_, j) => [-1, 0, 1].map((k) => hit(O.clone().addScaledVector(N, k * HALF), way(j), near, P)));
let ring = rows.map((r) => Math.max(...r.map((x) => x?.r ?? 0))), load = rows.map((r) => { const w = new Float64Array(joints.length); r[1].t.forEach((v, k) => J[v].forEach((b, i) => { w[b] += W[v][i] * r[1].w[k]; })); return w; });
// the shoulders pull the skin of her chest up when she leans on something: a strap follows it only half the way
const NECK = /^(chest|neck_01|neck_02|head|spine_03)$/; load = load.map((w) => { const k = w.map((x, b) => (NECK.test(joints[b].getName()) ? x : 0)), t = k.reduce((a, x) => a + x, 0); return t > 0.02 ? k.map((x, b) => (x / t) * (1 - SKIN) + w[b] * SKIN) : w; });
// both sides alike, and no corner sharper than leather makes
const turn = (j) => (j + SEG * 4) % SEG, other = (j) => turn(SEG / 2 - j), pair = joints.map((b) => { const n = b.getName(), m = n.replace(/_([lr])$/, (_, x) => (x === "l" ? "_r" : "_l")); return joints.findIndex((c) => c.getName() === m); });
ring = ring.map((r, j) => Math.max(r, ring[other(j)])); load = load.map((w, j) => w.map((x, b) => (x + load[other(j)][pair[b]]) / 2));
const soft = (a, wide, mix) => a.map((_, j) => { let t = 0, sum = null; for (let k = -wide; k <= wide; k++) { const g = Math.exp(-2 * (k / wide) ** 2); t += g; sum = mix(sum, a[turn(j + k)], g); } return [sum, t]; });
const round = soft(ring, 6, (s, x, g) => (s ?? 0) + x * g).map(([x, t], j) => Math.max(x / t, ring[j] - 0.0003)); ring = soft(round, 2, (s, x, g) => (s ?? 0) + x * g).map(([x, t]) => x / t);
load = soft(load, +(process.env.WIDE ?? 5), (s, x, g) => x.map((y, b) => y * g + (s?.[b] ?? 0))).map(([w, t]) => w.map((x) => x / t));
let four = load.map((w) => { const top = [...w.keys()].sort((a, b) => w[b] - w[a]).slice(0, 4), sum = top.reduce((a, b) => a + w[b], 0); return top.map((b) => [b, w[b] / sum]); });
if (I.length < 30000) { const third = (_, j) => j % 3 === 0; ring = ring.filter(third); four = four.filter(third); SEG /= 3; } // the phone's cat has a third of her triangles

// ---- the strap: a section with rounded shoulders, open where it touches her
const PROFILE = [[-1, 0], [-1, 0.6], [-0.72, 1], [0.72, 1], [1, 0.6], [1, 0]], M = PROFILE.length, pos = [], uv = [], jo = [], we = [], idx = [];
for (let j = 0; j <= SEG; j++) for (const [k, [w, t]] of PROFILE.entries()) { pos.push(O.clone().addScaledVector(way(j), ring[j % SEG] + AIR + t * THICK).addScaledVector(N, w * HALF)); uv.push((j / SEG) * 12, k / (M - 1)); jo.push(...four[j % SEG].map((x) => x[0])); we.push(...four[j % SEG].map((x) => x[1])); }
for (let j = 0; j < SEG; j++) for (let k = 0; k < M - 1; k++) { const a = j * M + k, b = a + M; idx.push(a, a + 1, b + 1, a, b + 1, b); }
const nor = pos.map(() => new Vector3()); for (let i = 0; i < idx.length; i += 3) { const [a, b, c] = idx.slice(i, i + 3), n = e1.subVectors(pos[b], pos[a]).clone().cross(e2.subVectors(pos[c], pos[a])); for (const v of [a, b, c]) nor[v].add(n); }
for (let k = 0; k < M; k++) { const a = nor[k], b = nor[SEG * M + k]; a.add(b); b.copy(a); } const outward = nor[2].dot(way(0)) > 0; nor.forEach((n) => n.normalize().multiplyScalar(outward ? 1 : -1)); if (!outward) for (let i = 0; i < idx.length; i += 3) [idx[i + 1], idx[i + 2]] = [idx[i + 2], idx[i + 1]];
const strap = mesh("collar").listPrimitives()[0], buffer = root.listBuffers()[0], put = (n, type, a) => strap.setAttribute(n, doc.createAccessor().setType(type).setArray(a).setBuffer(buffer));
for (const n of strap.listSemantics()) strap.setAttribute(n, null);
put("POSITION", "VEC3", Float32Array.from(pos.flatMap((p) => p.toArray()))); put("NORMAL", "VEC3", Float32Array.from(nor.flatMap((p) => p.toArray()))); put("TEXCOORD_0", "VEC2", Float32Array.from(uv)); put("JOINTS_0", "VEC4", Uint8Array.from(jo)); put("WEIGHTS_0", "VEC4", Float32Array.from(we)); strap.setIndices(doc.createAccessor().setType("SCALAR").setArray(Uint16Array.from(idx)).setBuffer(buffer));

// ---- the bell hangs from the front of the strap, and goes where the strap goes
{
  const bell = mesh("bell_silver").listPrimitives()[0], b = all(bell, "POSITION", 3).map((p) => new Vector3(...p)), top = Math.max(...b.map((p) => p.y)), eye = b.filter((p) => p.y > top - 0.0064), mid = eye.reduce((a, p) => a.add(p), new Vector3()).divideScalar(eye.length), low = pos[(SEG / 4) * M + 2], by = new Vector3(0, low.y + 0.0012 - top, low.z + 0.0004 - mid.z), t = four[SEG / 4], n = b.length;
  bell.setAttribute("POSITION", doc.createAccessor().setType("VEC3").setArray(Float32Array.from(b.flatMap((p) => p.add(by).toArray()))).setBuffer(buffer)); bell.setAttribute("JOINTS_0", doc.createAccessor().setType("VEC4").setArray(Uint8Array.from({ length: n * 4 }, (_, i) => t[i % 4][0])).setBuffer(buffer)); bell.setAttribute("WEIGHTS_0", doc.createAccessor().setType("VEC4").setArray(Float32Array.from({ length: n * 4 }, (_, i) => t[i % 4][1])).setBuffer(buffer)); console.log("BELL moved by", by.toArray().map((x) => +(x * 1000).toFixed(1)).join(" "), "mm");
}

// ---- the fur under it
const hair = body.getAttribute("COLOR_0"), c = []; let cut = 0, longest = 0; const was = P.map((_, i) => hair.getElement(i, c)[0]);
P.forEach((p, i) => { if (KEEP || p.distanceTo(O) > 0.1) return; const d = h.subVectors(p, O).dot(N), off = Math.max(CUT[0] - d, d - CUT[1], 0) / BACK, k = off >= 1 ? 1 : off * off * (3 - 2 * off); if (k >= 1) return; hair.getElement(i, c); longest = Math.max(longest, c[0] * 26); c[0] = Math.min(c[0], SHORT + (c[0] - SHORT) * k); hair.setElement(i, c); cut++; });
console.log("COLLAR", "round the neck", (ring.reduce((a, r) => a + r, 0) / SEG * 2 * Math.PI * 100).toFixed(1), "cm", idx.length / 3, "triangles, fur cut on", cut, "points, up to", longest.toFixed(1), "mm");

// ---- how it holds in her clips, with the head turned: millimetres between the strap and the skin, all the way round
if (check) {
  const bind = joints.map((_, i) => new Matrix4().fromArray(skin.getInverseBindMatrices().getElement(i, []))), nodes = root.listNodes(), up = new Map(); for (const n of nodes) for (const k of n.listChildren()) up.set(k, n); const CHAIN = { neck_01: 0.25, neck_02: 0.3, head: 0.45 };
  for (const [clip, t, yaw, pitch] of [["sit", 0, 0, 0], ["sit", 1, 1.1, 0], ["sit", 1, -1.1, -0.3], ["idle", 0, 0.8, 0.2], ["sit", 1, 1.35, -0.4], ["sit", 1, -1.35, 0.3], ["trot", 0.1, 0, 0], ["walk", 0.4, 0, 0], ["backpack", 0, 1, 0]]) {
    const a = root.listAnimations().find((x) => x.getName() === clip), pose = new Map(nodes.map((n) => [n, { t: new Vector3(...n.getTranslation()), r: new Quaternion(...n.getRotation()), s: new Vector3(...n.getScale()) }]));
    for (const ch of a.listChannels()) { const ti = ch.getSampler().getInput().getArray(), o = ch.getSampler().getOutput(); let i = 0; while (i < ti.length - 1 && ti[i + 1] <= t) i++; const v = o.getElement(i, []); const p = pose.get(ch.getTargetNode()); if (ch.getTargetPath() === "rotation") p.r.set(...v); else p.t.set(...v); }
    const world = new Map(), solve = (n) => { if (world.has(n)) return world.get(n); const p = pose.get(n), par = up.get(n), M4 = par ? solve(par).clone() : new Matrix4(), k = CHAIN[n.getName()]; if (k) { const pq = new Quaternion().setFromRotationMatrix(M4), w = new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), yaw * k).multiply(new Quaternion().setFromAxisAngle(X, -pitch * k)); p.r.premultiply(pq).premultiply(w).premultiply(pq.invert()); } M4.multiply(new Matrix4().compose(p.t, p.r, p.s)); world.set(n, M4); return M4; };
    const mats = joints.map((b, i) => solve(b).clone().multiply(bind[i])), bend = (p, j, w) => { const r = new Vector3(); j.forEach((b, i) => { if (w[i]) r.addScaledVector(s.copy(p).applyMatrix4(mats[b]), w[i]); }); return r; };
    const at = P.map((p, i) => (p.distanceTo(O) < 0.13 ? bend(p, J[i], W[i]) : null)), mid = pos.map((p, i) => bend(p, jo.slice(i * 4, i * 4 + 4), we.slice(i * 4, i * 4 + 4))), gaps = [];
    for (let j = 0; j < SEG; j++) { const a0 = mid[j * M], b0 = mid[j * M + 5], o0 = a0.clone().lerp(b0, 0.5), top = mid[j * M + 2].clone().lerp(mid[j * M + 3], 0.5), d = top.clone().sub(o0).normalize(), x = hit(top.clone().addScaledVector(d, -0.03), d, near.filter((t) => t.every((v) => at[v])), at); /* last skin met on the way out */ let r = x ? x.r : NaN; gaps.push((0.03 - r - THICK) * 1000); }
    console.log(" ", clip.padEnd(9), "yaw", yaw, "gap mm", Math.min(...gaps).toFixed(1), "to", Math.max(...gaps).toFixed(1));
  }
  console.log("  throat moves with", four[SEG / 4].map(([b, w]) => `${joints[b].getName()} ${w.toFixed(2)}`).join(", "), "| nape", four[(SEG * 3) / 4].map(([b, w]) => `${joints[b].getName()} ${w.toFixed(2)}`).join(", "));
}
await io.write(out, doc); console.log(out.split("/").pop(), (statSync(out).size / 1e6).toFixed(2), "MB");
