// Under a car the ground sees no sky at all, under a bin very little: a soft stain says that a thing has weight.
import { BufferAttribute, BufferGeometry, DataTexture, LinearFilter, Mesh, RGBAFormat, Vector3, type Matrix4 } from "three/webgpu";
import { smooth } from "../core/math.ts";
import { arrange, clear } from "../core/matter.ts";

export interface Foot { m: Matrix4; /** Half width and half length of what stands there. */ w: number; l: number; /** Half the track, front axle, rear axle, half the width of a tyre: what presses on the road. */ tyres?: [number, number, number, number] }
/** One sheet of patches with the same soft edge. */
export function stains(list: Foot[]) {
  const OUT = 0.52, WIDE = 0.94, N = 64, px = new Uint8Array(N * N * 4); for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const [a, b] = [i, j].map((k) => OUT - Math.min(k + 0.5, N - k - 0.5) * 2 / N * WIDE), d = Math.hypot(Math.max(a, 0), Math.max(b, 0)) + Math.min(Math.max(a, b), 0); px[(j * N + i) * 4 + 3] = 255 * 0.86 * smooth(OUT, OUT - WIDE, d) ** 1.05; }
  const map = new DataTexture(px, N, N, RGBAFormat); map.minFilter = map.magFilter = LinearFilter; map.needsUpdate = true;
  const pos: number[] = [], uvs: number[] = [], idx: number[] = [], v = new Vector3();
  for (const q of list) {
    const o = pos.length / 3, line = (h: number) => { const H = h + 0.5, c = Math.min(WIDE, H), u = (c / WIDE) * 0.5; return [[-H, 0], [c - H, u], [H - c, 1 - u], [H, 1]]; }, X = line(q.w), Z = line(q.l);
    for (const [z, b] of Z) for (const [x, a] of X) { v.set(x, 0.012, z).applyMatrix4(q.m); pos.push(v.x, v.y, v.z); uvs.push(a, b); }
    for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) { const k = o + j * 4 + i; idx.push(k, k + 4, k + 1, k + 1, k + 4, k + 5); }
  }
  // where a tyre stands not even a hand of light gets in: small, dark, a little longer than the rubber, and softer towards the middle of the car
  for (const { m, tyres } of list) if (tyres) for (const side of [-1, 1]) for (const z of [tyres[1], tyres[2]]) { const o = pos.length / 3, x = side * (tyres[0] - 0.035), W = tyres[3] + 0.13, L = 0.33; for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { v.set(x + (a * 2 - 1) * W, 0.0145, z + (b * 2 - 1) * L).applyMatrix4(m); pos.push(v.x, v.y, v.z); uvs.push(a, b); } idx.push(o, o + 2, o + 1, o + 1, o + 2, o + 3); }
  const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(uvs), 2)); g.setIndex(idx); g.computeVertexNormals();
  const m = clear({ map, lit: 0, specular: 0 }, "stain"); const o = new Mesh(arrange(g), m); o.name = "stains"; o.receiveShadow = true; o.renderOrder = 1; o.userData.unseen = true; return o;
}
