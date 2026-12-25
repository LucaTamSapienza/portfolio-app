// A car that nobody has driven since spring, under its sheet: thin polyester with an elastic in the hem. The elastic gathers
// it under the bumpers, mirrors and corners pull at it, a rope holds it down, and everything a pine drops stays on the roof.
import { BufferAttribute, BufferGeometry, MeshStandardMaterial, Vector3, type Material } from "three/webgpu";
import { arrange } from "../core/matter.ts";
import { clamp, noise2, rng, smooth } from "../core/math.ts";
import { crumple } from "./patina.ts";

interface Piece { geo: BufferGeometry; src: Material }
const TAU = Math.PI * 2, ridge = (v: number) => 1 - Math.abs(2 * v - 1);

/** Cloth over whatever these pieces are. `light`: for a phone, few points and no wheels under the hem. */
export function sheet(p: Piece[], light: boolean): Piece[] {
  const N = light ? 56 : 336, R = light ? 14 : 34, H = light ? 24 : 72, HEM = light ? 0.03 : 0.235, pts: number[] = []; let top = 0, wideX = 0, longZ = 0;
  for (const { geo } of p) { const a = geo.attributes.position; for (let i = 0; i < a.count; i++) { pts.push(a.getX(i), a.getY(i), a.getZ(i)); top = Math.max(top, a.getY(i)); wideX = Math.max(wideX, Math.abs(a.getX(i))); longZ = Math.max(longZ, Math.abs(a.getZ(i))); } }
  // directions thicker at the two ends, where a car turns its corners. At every height the outline of all there is from there up, pulled tight
  const D = Array.from({ length: N }, (_, i) => { const a = (i / N) * TAU, x = Math.cos(a) * 0.62, z = Math.sin(a), l = Math.hypot(x, z); return [x / l, z / l, Math.atan2(z, x)]; }), M = 48, far = Array.from({ length: M }, (_, k) => [Math.cos((k / M) * TAU), Math.sin((k / M) * TAU)]), rows: number[][] = [];
  { const wide = far.map(() => 0), order = Array.from({ length: pts.length / 3 }, (_, i) => i).sort((a, b) => pts[b * 3 + 1] - pts[a * 3 + 1]); let o = 0;
    for (let j = H; j >= 0; j--) { const y = HEM + ((top - HEM) * j) / H; while (o < order.length && pts[order[o] * 3 + 1] >= y - 0.004) { const i = order[o++] * 3; for (let k = 0; k < M; k++) wide[k] = Math.max(wide[k], pts[i] * far[k][0] + pts[i + 2] * far[k][1]); }
      rows[j] = D.map(([x, z]) => { let r = 9; for (let k = 0; k < M; k++) { const c = x * far[k][0] + z * far[k][1]; if (c > 0.12) r = Math.min(r, wide[k] / c); } return r; }); } }
  // cloth does not follow a step, it jumps it: from the edge of the roof to the bonnet it hangs in the air a little
  for (let q = 0; q < 3; q++) for (let j = 1; j < H; j++) for (let k = 0; k < N; k++) rows[j][k] = Math.max(rows[j][k], (rows[j - 1][k] + rows[j + 1][k]) / 2 - 0.004);
  const P: Vector3[] = [], along: number[] = [], up: number[] = [], line = (k: number) => { const l: [number, number][] = []; for (let j = 0; j <= H; j++) l.push([rows[j][k], HEM + ((top - HEM) * j) / H]); l.push([0, top + 0.004]); return l; };
  for (let k = 0; k < N; k++) {
    const l = line(k), at = [0]; for (let i = 1; i < l.length; i++) at.push(at[i - 1] + Math.hypot(l[i][0] - l[i - 1][0], l[i][1] - l[i - 1][1])); const all = at[at.length - 1]; let i = 1;
    for (let j = 0; j <= R; j++) { const s = all * (j / R) ** (light ? 1 : 1.25); while (i < at.length - 1 && at[i] < s) i++; const f = clamp((s - at[i - 1]) / Math.max(1e-6, at[i] - at[i - 1]), 0, 1), r = l[i - 1][0] + (l[i][0] - l[i - 1][0]) * f; P[j * N + k] = new Vector3(D[k][0] * r, l[i - 1][1] + (l[i][1] - l[i - 1][1]) * f, D[k][1] * r); up[j * N + k] = s; }
  }
  let round = 0; for (let k = 0; k < N; k++) { along.push(round); round += P[Math.round(R * 0.25) * N + k].distanceTo(P[Math.round(R * 0.25) * N + ((k + 1) % N)]); }
  // where something hard pokes from inside: mirrors, corners of the bumpers, corners of the roof. Folds run away from there, as rays
  const pins: [Vector3, number, number][] = []; for (const s of [-1, 1]) { pins.push([new Vector3(s * (wideX - 0.02), 1.0, 0.62), 0.62, 9], [new Vector3(s * 0.74, 0.55, longZ - 0.16), 0.55, 8], [new Vector3(s * 0.74, 0.6, -longZ + 0.12), 0.55, 8], [new Vector3(s * 0.56, top - 0.03, -longZ * 0.62), 0.5, 7], [new Vector3(s * 0.54, top - 0.03, 0.2), 0.5, 7]); }
  const seat = P.map((v) => v.clone()), n = new Vector3(), grow: number[] = [];
  for (let j = 0; j <= R; j++) for (let k = 0; k < N; k++) {
    const i = j * N + k, v = seat[i], s = up[i], u = along[k], flat = smooth(0.25, 0.8, clamp((s - 0.75) / 0.6, 0, 1)), low = smooth(0.46, 0, s); let d = 0;
    // loose folds that hang down the sides, never as wide or as far apart as each other
    const c = Math.cos((k / N) * TAU), z = Math.sin((k / N) * TAU), f = (a: number, b: number, q: number) => noise2(c * a + q, z * a + s * b + q * 1.7);
    d += (1 - flat) * (0.026 * ridge(f(9, 0.55, 3)) ** 2.2 + 0.017 * ridge(f(19, 0.9, 11)) ** 2.4 - 0.01); d += flat * (0.009 * ridge(f(5, 3.1, 21)) ** 3 + 0.006 * ridge(noise2(v.x * 4.3 + v.z * 1.9, v.z * 3.1 + 7)) ** 3);
    // tight ones where the elastic gathers them: many, close, and they die within two hands
    const beat = u * 62 + 5 * noise2(u * 1.9, 3); d += low * low * (light ? 0 : 0.021) * (Math.sin(beat) * 0.7 + Math.sin(beat * 0.53 + 1.3) * 0.5) * (0.5 + noise2(u * 3.1, 9)); d += low * 0.012;
    for (const [q, reach, rays] of pins) { const l = v.distanceTo(q); if (l > reach * 2) continue; const a = Math.atan2(v.y - q.y, Math.abs(q.x) > wideX - 0.1 ? v.z - q.z : Math.hypot(v.x - q.x, v.z - q.z) * Math.sign(v.x * q.x > 0 ? v.z - q.z : 1)); d += 0.02 * smooth(reach * 2, reach * 0.3, l) * smooth(0.015, 0.16, l) * ridge(0.5 + 0.5 * Math.sin(a * rays + q.z * 3 + 2 * noise2(l * 2.3, a))) ** 2.2; }
    // the rope bites into it
    d -= 0.02 * Math.exp(-(((v.z + 0.12) / 0.045) ** 2)) + 0.008 * Math.exp(-(((v.z + 0.12) / 0.2) ** 2)); grow[i] = j === R ? 0 : d * (j > R - 3 ? 0.4 : 1); /* all of them meet at one point there */
  }
  for (let j = 0; j <= R; j++) for (let k = 0; k < N; k++) { const i = j * N + k, a = seat[j * N + ((k + 1) % N)], b = seat[j * N + ((k + N - 1) % N)], e = seat[Math.min(R, j + 1) * N + k], f = seat[Math.max(0, j - 1) * N + k]; n.crossVectors(e.clone().sub(f), a.clone().sub(b)); if (n.lengthSq() < 1e-10) n.set(0, 1, 0); n.normalize(); if (n.y * 0.3 + n.x * D[k][0] + n.z * D[k][1] < 0) n.negate(); P[i].addScaledVector(n, grow[i] + 0.012); if (!light) { const h = smooth(0.2, 0, up[i]); P[i].x -= D[k][0] * h * h * 0.12; P[i].z -= D[k][1] * h * h * 0.12; P[i].y += h * (0.03 * noise2(along[k] * 1.3, 5) + 0.012 * Math.sin(along[k] * 31)); } }
  const pos: number[] = [], col: number[] = [], uv: number[] = [], idx: number[] = [], W = N + 1, tile = Math.round(round / 0.9);
  for (let j = 0; j <= R; j++) for (let k = 0; k <= N; k++) {
    const i = j * N + (k % N), v = P[i], s = up[i], u = along[k % N], high = smooth(0.9, 1.35, v.y), dust = clamp(high * (0.35 + 0.65 * noise2(v.x * 3 + 4, v.z * 2.2)) + 0.5 * smooth(0.5, 0.05, s) * (0.3 + noise2(u * 5, s * 7)) + 0.22 * smooth(0.55, 0.85, noise2(u * 7, s * 0.7 + 3)), 0, 0.8), tone = 0.9 + 0.12 * noise2(u * 2.1, s * 2.3 + 8), seam = Math.abs(Math.abs(v.x) - 0.5) < 0.012 && v.y > 1.2 ? 0.8 : 1;
    pos.push(v.x, v.y, v.z); uv.push((k / N) * tile, s / 2.4); for (const [a, b] of [[0.36, 0.31], [0.385, 0.29], [0.405, 0.25]]) col.push((a + (b - a) * dust) * tone * seam);
  }
  for (let j = 0; j < R; j++) for (let k = 0; k < N; k++) { const a = j * W + k, b = a + 1; idx.push(a, a + W, b, b, a + W, b + W); }
  const cloth = new BufferGeometry(); cloth.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3)); cloth.setIndex(idx); cloth.computeVertexNormals(); { const q = cloth.attributes.normal; for (let j = 0; j <= R; j++) { const a = j * W, b = a + N, x = q.getX(a) + q.getX(b), y = q.getY(a) + q.getY(b), z = q.getZ(a) + q.getZ(b), l = Math.hypot(x, y, z) || 1; for (const i of [a, b]) q.setXYZ(i, x / l, y / l, z / l); } } const nor = [...(cloth.attributes.normal.array as Float32Array)];
  // the light is worked out on every point, but only the hem needs them all: further up folds are wide, on the roof there are none
  if (!light) { idx.length = 0; const levels = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 22, 25, 28, 31, R], step = (j: number) => (j < 10 ? 1 : j < 22 ? 2 : 4); for (let q = 1; q < levels.length; q++) { const lo = levels[q - 1] * W, hi = levels[q] * W, s = step(levels[q - 1]), up = step(levels[q]); for (let k = 0; k < N; k += up) { if (up === s) idx.push(lo + k, hi + k, lo + k + s, lo + k + s, hi + k, hi + k + s); else { const m = lo + k + s; idx.push(lo + k, hi + k, m, m, hi + k, hi + k + up, m, hi + k + up, m + s); } } } }
  if (!light) {
    // blue rope over the roof and down to the sills, thrown a little askew
    const path: Vector3[] = []; for (const side of [1, -1]) { let k = 0, best = 9; for (let q = 0; q < N; q++) { const d = Math.abs(seat[Math.round(R * 0.3) * N + q].z + 0.12) + (D[q][0] * side > 0 ? 0 : 9); if (d < best) { best = d; k = q; } } const half: Vector3[] = []; for (let j = 0; j <= R; j++) { const v = P[j * N + k]; if (Math.abs(v.x) > 0.02) { let hi = Math.abs(v.x), roof = v.y; for (const q of [-2, -1, 1, 2]) { const w = P[j * N + ((k + q + N) % N)]; hi = Math.max(hi, Math.abs(w.x)); roof = Math.max(roof, w.y); } const f = smooth(1.05, 1.3, v.y); half.push(new Vector3(side * (hi + 0.007 * (1 - f)), roof + 0.007 * f, v.z)); } } path.push(...(side > 0 ? half : half.reverse())); }
    const o0 = pos.length / 3, t = new Vector3(), a = new Vector3(), b = new Vector3(); path.forEach((v, i) => { t.copy(path[Math.min(i + 1, path.length - 1)]).sub(path[Math.max(0, i - 1)]).normalize(); a.set(0, 0, 1).addScaledVector(t, -t.z).normalize(); b.crossVectors(t, a); for (let q = 0; q < 6; q++) { const c = Math.cos((q / 6) * TAU), s = Math.sin((q / 6) * TAU); n.copy(a).multiplyScalar(c).addScaledVector(b, s); pos.push(v.x + n.x * 0.0065, v.y + n.y * 0.0065, v.z + n.z * 0.0065); nor.push(n.x, n.y, n.z); uv.push(0, 0); const d = 0.8 + 0.3 * ((i + q) % 2); col.push(0.05 * d, 0.13 * d, 0.3 * d); if (i) { const e = o0 + i * 6 + q, f = o0 + i * 6 + ((q + 1) % 6); idx.push(e - 6, f - 6, e, f - 6, f, e); } } });
    // pine needles and leaves, more of them in the hollow at the foot of the windscreen
    const r = rng(19); for (let k = 0; k < 190; k++) { const front = k % 3 === 0, x = (r() - 0.5) * 1.15, z = front ? 0.55 + r() * 0.5 : -1.5 + r() * 1.9; let best = 9, at = 0; for (let i = Math.round(R * 0.4) * N; i < P.length; i += 1) { const d = (P[i].x - x) ** 2 + (P[i].z - z) ** 2; if (d < best) { best = d; at = i; } } const v = P[at], w = nor.slice((Math.floor(at / N) * W + (at % N)) * 3, (Math.floor(at / N) * W + (at % N)) * 3 + 3); if (w[1] < 0.72) continue;
      const leaf = r() < 0.34, turn = r() * TAU, l = leaf ? 0.02 + r() * 0.022 : 0.045 + r() * 0.03, h = leaf ? l * 0.55 : 0.0016, c = Math.cos(turn), s = Math.sin(turn), q0 = pos.length / 3, dye = leaf ? [[0.2, 0.09, 0.03], [0.13, 0.06, 0.025], [0.26, 0.17, 0.05]][Math.floor(r() * 3)] : [0.16, 0.085, 0.04], jx = (r() - 0.5) * 0.03, jz = (r() - 0.5) * 0.03;
      for (const [e, f] of leaf ? [[-1, 0], [0, -1], [1, 0], [0, 1]] : [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const ax = e * l * c - f * h * s + jx, az = e * l * s + f * h * c + jz; pos.push(v.x + ax, v.y - (w[0] * ax + w[2] * az) / w[1] + 0.005 + (leaf ? 0.006 * Math.abs(e) : 0), v.z + az); nor.push(...w); uv.push(0, 0); col.push(...dye); } idx.push(q0, q0 + 2, q0 + 1, q0, q0 + 3, q0 + 2); }
  }
  const g = new BufferGeometry(); for (const [k, a, z] of [["position", pos, 3], ["normal", nor, 3], ["color", col, 3], ["uv", uv, 2]] as const) g.setAttribute(k, new BufferAttribute(new Float32Array(a), z)); g.setIndex(idx); g.computeBoundingSphere();
  const src = new MeshStandardMaterial({ name: "sheet", roughness: 0.62, normalMap: light ? null : crumple() }); src.normalScale.set(0.04, 0.04); /* on few points the wrinkles stretch into hair */ const out: Piece[] = [{ geo: arrange(g), src }];
  // an elastic hem stops above the road: under it there are still four tyres
  const atlas = p.find((q) => q.src.name === "atlas"); if (!light && atlas) { const a = atlas.geo.attributes.position, I = atlas.geo.index!, keep: number[] = []; for (let i = 0; i < I.count; i += 3) { const t = [I.getX(i), I.getX(i + 1), I.getX(i + 2)]; if (t.every((v) => a.getY(v) < 0.5 && Math.abs(a.getZ(v)) < longZ - 0.2 && Math.abs(a.getX(v)) < wideX - 0.06)) keep.push(...t); } if (keep.length) { const w = atlas.geo.clone(); w.setIndex(keep); w.userData.arranged = true; out.push({ geo: w, src: atlas.src }); } }
  return out;
}
