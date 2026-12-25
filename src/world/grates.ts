// Rain that runs down a street must not get into a tunnel: across every mouth lies a drain under a row of iron grates.
// It also covers the line where the street ends and the road of the tunnel begins.
import { BufferAttribute, BufferGeometry, Color, DataTexture, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, RepeatWrapping, RGBAFormat, SRGBColorSpace } from "three/webgpu";
import { softAt, type SoftLight } from "../actors/lit.ts";
import { clamp, smooth } from "../core/math.ts";
import { arrange, clear, solid, tintOf, type Soft } from "../core/matter.ts";
import { HALF } from "./bore.ts";
import { lampOf, type Place } from "./place.ts";
import { onRoad } from "./tunnel/glow.ts";
import { KERB, STEP } from "./tunnel/shape.ts";

/** Metres of the drain along the road, and how much of it lies outside. */
export const DEEP = 0.42, OUT = 0.31;
const LONG = 0.5, NX = 256, NZ = 216, SLOTS = 9;

/** Height of the iron at a point of one casting, in metres: 1 on top, 0 where one looks down the drain. */
function cast(x: number, z: number) {
  const joint = Math.min(x, LONG - x), rim = Math.min(z, DEEP - z), frame = 0.024; if (rim < frame) return 1;
  const gap = Math.min(smooth(0.0012, 0.0034, joint), smooth(0.001, 0.0036, rim - frame)), pitch = LONG / SLOTS, u = ((x / pitch) % 1) * pitch - pitch / 2, half = 0.0125;
  let open = 1; for (const c of [0.124, 0.296]) { const d = Math.hypot(u, Math.max(0, Math.abs(z - c) - 0.058)) - half; open = Math.min(open, smooth(-0.0022, 0.0022, d)); }
  return Math.min(gap, open);
}
const noise = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
/** Smooth stains that repeat every casting. */
const cloud = (x: number, z: number, n: number) => { const u = (x / LONG) * n, v = (z / DEEP) * n, i = Math.floor(u), j = Math.floor(v), f = smooth(0, 1, u - i), g = smooth(0, 1, v - j), at = (a: number, b: number) => noise(((i + a) % n) + n * 7, ((j + b) % n) + n * 3); return (at(0, 0) * (1 - f) + at(1, 0) * f) * (1 - g) + (at(0, 1) * (1 - f) + at(1, 1) * f) * g; };
let made: { map: DataTexture; orm: DataTexture; normal: DataTexture } | null = null;
function pictures(aniso: number) {
  if (made) return made; const map = new Uint8Array(NX * NZ * 4), orm = map.slice(), nor = map.slice(), h = new Float32Array(NX * NZ), srgb = (v: number) => 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) h[j * NX + i] = cast(((i + 0.5) / NX) * LONG, ((j + 0.5) / NZ) * DEEP);
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) {
    const o = j * NX + i, k = o * 4, x = (i / NX) * LONG, z = (j / NZ) * DEEP, top = h[o], rust = clamp(cloud(x, z, 5) * 0.75 + cloud(x, z, 17) * 0.5 - 0.42 + smooth(0.05, 0, Math.min(z, DEEP - z)) * 0.35, 0, 1), grit = 0.86 + noise(i, j) * 0.28;
    // wheels polish the bars and leave the rust along the edges; what falls between them stays there
    const iron = [0.092, 0.088, 0.083], red = [0.135, 0.074, 0.04]; for (let c = 0; c < 3; c++) map[k + c] = srgb((0.02 + (iron[c] + (red[c] - iron[c]) * rust * 0.75 - 0.02) * top) * grit);
    map[k + 3] = 255; orm[k] = 255 * (0.12 + 0.88 * top); orm[k + 1] = 255 * clamp(0.95 - 0.42 * top * (1 - rust) + (noise(j, i) - 0.5) * 0.08, 0, 1); orm[k + 2] = 255 * top * (1 - rust) * 0.75; orm[k + 3] = 255;
    const a = h[j * NX + ((i + 1) % NX)] - h[j * NX + ((i + NX - 1) % NX)], b = h[Math.min(NZ - 1, j + 1) * NX + i] - h[Math.max(0, j - 1) * NX + i], l = Math.hypot(a, b, 1.4); nor[k] = 127.5 - (127.5 * a) / l; nor[k + 1] = 127.5 + (127.5 * b) / l; nor[k + 2] = 127.5 + (127.5 * 1.4) / l; nor[k + 3] = 255;
  }
  const tex = (px: Uint8Array) => { const t = new DataTexture(px, NX, NZ, RGBAFormat); t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; t.userData.shared = true; return t; };
  made = { map: tex(map), orm: tex(orm), normal: tex(nor) }; made.map.colorSpace = SRGBColorSpace; return made;
}

/** Where the walkway of a tunnel begins: a concrete nose that comes down to the pavement, chipped by eighty years of mudguards. */
function nose(sg: number, put: (lat: number, y: number, d: number) => [number, number, number]) {
  const pos: number[] = [], uv: number[] = [], idx: number[] = [], [a, b] = [sg * (HALF - KERB), sg * (HALF + 0.04)], line = [[-0.44, 0], [-0.44, 0.035], [-0.415, 0.05], [-0.07, 0.165], [-0.03, STEP + 0.004], [0.04, STEP + 0.004]];
  const quad = (q: [number, number, number][], t: number[][], flip: boolean) => { const o = pos.length / 3; q.forEach((p, i) => { pos.push(...p); uv.push(...t[i]); }); if (flip) idx.push(o, o + 2, o + 1, o, o + 3, o + 2); else idx.push(o, o + 1, o + 2, o, o + 2, o + 3); };
  for (let i = 1; i < line.length; i++) { const [d0, y0] = line[i - 1], [d1, y1] = line[i]; quad([put(a, y0, d0), put(b, y0, d0), put(b, y1, d1), put(a, y1, d1)], [[0, d0], [0.5, d0], [0.5, d1], [0, d1]], sg < 0); quad([put(a, -0.02, d0), put(a, y0, d0), put(a, y1, d1), put(a, -0.02, d1)], [[d0, 0.6], [d0, 0.6 + y0], [d1, 0.6 + y1], [d1, 0.6]], sg < 0); }
  const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2)); g.setIndex(idx); g.computeVertexNormals(); return arrange(g);
}
let grain: DataTexture | null = null;
/** Grey cement, darker where hands of water have run over it. */
function cement() {
  if (grain) return grain; const N = 128, px = new Uint8Array(N * N * 4), wave = (x: number, y: number, n: number) => cloud((x / N) * LONG, (y / N) * DEEP, n);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const v = 0.62 + (wave(i, j, 4) - 0.5) * 0.36 + (wave(i, j, 13) - 0.5) * 0.24 + (noise(i, j) - 0.5) * 0.16 - (noise(j + 9, i) > 0.975 ? 0.2 : 0), k = (j * N + i) * 4; px[k] = 255 * v; px[k + 1] = 250 * v; px[k + 2] = 238 * v; px[k + 3] = 255; }
  grain = new DataTexture(px, N, N, RGBAFormat); grain.colorSpace = SRGBColorSpace; grain.wrapS = grain.wrapT = RepeatWrapping; grain.magFilter = LinearFilter; grain.minFilter = LinearMipmapLinearFilter; grain.generateMipmaps = true; grain.needsUpdate = true; grain.userData.shared = true; return grain;
}

/** One strip for every mouth of a place, and the ends of the two walkways. */
export function grates(p: Place, aniso: number): Group {
  const root = new Group(), { map, orm, normal } = pictures(aniso), look = clear({ map, orm, normal, rough: 1, metal: 1, ao: 1 }, "grate"), stone = solid({ map: cement(), rough: 0.93, color: new Color(0.42, 0.41, 0.4) }, "cement"), l = p.level, light: SoftLight | null = l ? { info: l.info.probes, data: l.probes.map.image.data as Uint32Array } : null, E = HALF - KERB; root.name = "grates";
  for (const m of Object.values(p.mouths)) {
    const q = m.portal, s = Math.sin(q.yaw), c = Math.cos(q.yaw), across = 16, along = [-OUT, -OUT / 2, 0, DEEP - OUT], pos: number[] = [], uv: number[] = [], nor: number[] = [], idx: number[] = [];
    along.forEach((d, j) => { for (let i = 0; i <= across; i++) {
      const lat = -E + (2 * E * i) / across, x = q.x + lat * c + d * s, z = q.z - lat * s + d * c; pos.push(x, (d < 0 ? Math.max(q.y, p.ground.terrain(x, z)) : q.y) + 0.006, z); nor.push(0, 1, 0); uv.push(lat / LONG, (d + OUT) / DEEP);
      if (i && j) { const b = j * (across + 1) + i, a = b - across - 1; idx.push(a - 1, b - 1, a, a, b - 1, b); }
    } });
    const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(nor), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2)); g.setIndex(idx);
    const o = new Mesh(arrange(g), look); o.name = "grate"; o.receiveShadow = true; o.renderOrder = 1; const ends = [-1, 1].map((sg) => { const e = new Mesh(nose(sg, (lat, y, d) => [q.x + lat * c + d * s, q.y + y, q.z - lat * s + d * c]), stone); e.name = "nose"; e.receiveShadow = true; return e; }); root.add(o, ...ends); if (!light) continue;
    // half of the lamps inside and half of the sky outside
    const soft: Soft = softAt(light, q.x - s * 1.2, q.y, q.z - c * 1.2), lamp: Color = lampOf(p.name, m.id).multiplyScalar(onRoad() * 0.5), up = soft.at[0].elements, high = soft.at[2].elements; tintOf(soft, 2, up[6] + lamp.r, up[7] + lamp.g, up[8] + lamp.b); tintOf(soft, 8, high[6] + lamp.r, high[7] + lamp.g, high[8] + lamp.b); for (const e of [o, ...ends]) e.userData.soft = soft;
  }
  return root;
}
