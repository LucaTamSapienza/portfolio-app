// A finished place: the merged street, the pieces that repeat, their light, and what the grey boxes no longer need to draw.
import { BufferAttribute, BufferGeometry, ClampToEdgeWrapping, DataArrayTexture, DataTexture, EquirectangularReflectionMapping, FileLoader, Group, LinearFilter, Mesh, NearestFilter, Object3D, RGBFormat, UnsignedInt5999Type, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import type { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { StreetKit, type Light, type RoadSheet } from "./materials.ts";
import { STATIC } from "./sun.ts";

const { normalWorld, positionWorld, texture, vec2, clamp, mix, uniform, step } = TSL as any;
type N = any;
export interface LevelInfo {
  place: string; covers: string[]; files: string[]; bytes: Record<string, number>; instances: { stride: number; groups: { name: string; from: number; count: number }[] };
  probes: { x0: number; z0: number; nx: number; nz: number; step: number; heights: [number, number] }; road: { cols: number; rows: number } | null;
  sky: { file: string }; sun: { toward: [number, number, number]; color: [number, number, number]; intensity: number } | null; /** Light on open ground from the sky alone: what "seeing all of it" means. */ skyE: number; exposure: number; /** Lamps and windows are on. */ night: boolean;
  /** Places by name. `office`: [piece, storey, x, y, z] of each window, for `Level.glow`. */ anchors: Record<string, any[]>; /** Panes that are lit from the start: [piece, r, g, b]. */ lit: number[][]; /** Colour of the air away from the sun and towards it, density per metre. */ haze: { away: number[]; toward: number[]; density: number };
}
export interface LevelContext { ktx2: KTX2Loader; kit: StreetKit; base?: string; /** Leave out greenery and small pieces that a phone cannot afford. */ light?: boolean; /** The trees are ready: pines on the horizon are handed over instead of being drawn as shapes. */ pines?: boolean }
/** A pine beyond the edge of the plan. */
export interface FarPine { x: number; y: number; z: number; yaw: number; scale: number }

/** Light of the street for whatever moves through it: six colours every two metres, at two heights. */
export class Probes {
  readonly map: DataArrayTexture;
  private lo = uniform(vec2(0, 0)); private size = uniform(vec2(1, 1));
  constructor(readonly info: LevelInfo["probes"], data: Uint32Array) {
    const t = (this.map = new DataArrayTexture(data, info.nx, info.nz, 12)); t.format = RGBFormat; t.type = UnsignedInt5999Type; t.minFilter = t.magFilter = LinearFilter; t.wrapS = t.wrapT = ClampToEdgeWrapping; t.needsUpdate = true;
    this.lo.value.set(info.x0, info.z0); this.size.value.set(info.nx, info.nz);
  }
  /** Irradiance at a world position for a world normal: use it as `lightMapNode`. */
  node(p: N = positionWorld, n: N = normalWorld, floor: N = this.ground): N {
    const { step: s, heights: h } = this.info, q = p.xz.sub(this.lo).div(s).add(0.5).div(this.size), k = clamp(p.y.sub(floor).sub(h[0]).div(h[1] - h[0]), 0, 1), w = n.mul(n);
    const at = (f: N) => mix(texture(this.map, q).depth(f), texture(this.map, q).depth(f.add(6)), k).rgb, side = (v: N, f: number) => at(step(v, 0).add(f).toInt());
    return side(n.x, 0).mul(w.x).add(side(n.y, 2).mul(w.y)).add(side(n.z, 4).mul(w.z));
  }
  /** Height of the ground under a point; the engine sets it for the rider, flat places leave it alone. */
  readonly ground = uniform(0);
}
export interface Level { root: Group; farPines: FarPine[]; covers: Set<string>; probes: Probes; info: LevelInfo; sky: Texture; /** Lights the room behind a pane (piece number from `anchors` or `lit`). */ glow(piece: number, r: number, g: number, b: number): void; dispose(): void }
/** Shared exponent colour, as the graphics card packs it. */
function e5(r: number, g: number, b: number) {
  const m = Math.max(r, g, b); if (m < 1e-6) return 0; let e = Math.max(-16, Math.floor(Math.log2(m))) + 16, d = 2 ** (e - 24); if (Math.floor(m / d + 0.5) === 512) { d *= 2; e++; }
  return ((e << 27) | (Math.round(b / d) << 18) | (Math.round(g / d) << 9) | Math.round(r / d)) >>> 0;
}

export async function loadLevel(name: string, ctx: LevelContext): Promise<Level> {
  const dir = `${ctx.base ?? "/assets/"}levels/${name}/`, get = (f: string, type: "json" | "arraybuffer") => new FileLoader().setResponseType(type as "json").loadAsync(dir + f) as Promise<any>;
  const info = (await get("level.json", "json")) as LevelInfo, gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const [still, parts, placed, grid, lightmap, road, marks, sky] = await Promise.all([
    gltf.loadAsync(dir + "still.glb"), gltf.loadAsync(dir + "parts.glb"), get("instances.bin", "arraybuffer") as Promise<ArrayBuffer>, get("probes.bin", "arraybuffer") as Promise<ArrayBuffer>,
    ctx.ktx2.loadAsync(dir + "light.ktx2"), info.road ? ctx.ktx2.loadAsync(dir + "road.ktx2") : null, info.road ? ctx.ktx2.loadAsync(dir + "marks.ktx2") : null, ctx.ktx2.loadAsync(`${ctx.base ?? "/assets/"}tex/${info.sky.file}`),
  ]);
  lightmap.minFilter = lightmap.magFilter = LinearFilter; lightmap.generateMipmaps = false; lightmap.anisotropy = 1; sky.mapping = EquirectangularReflectionMapping; for (const t of [road, marks]) if (t) t.anisotropy = 8;
  const root = new Group(); root.name = `level:${name}`; const probes = new Probes(info.probes, new Uint32Array(grid));

  // colours of light and paint of every piece, eight texels each
  const total = placed.byteLength / info.instances.stride, rows = Math.max(1, Math.ceil(total / 256)), px = new Uint32Array(2048 * rows), words = new Uint32Array(placed), floats = new Float32Array(placed), bytes = new Uint8Array(placed);
  const lin = (v: number) => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4, W = info.instances.stride / 4;
  for (let i = 0; i < total; i++) {
    const o = Math.floor(i / 256) * 2048 + (i % 256) * 8; px.set(words.subarray(i * W + 8, i * W + 14), o);
    const [r, g, b] = [0, 1, 2].map((k) => Math.round(Math.min(lin(bytes[i * W * 4 + 28 + k]), 0.99) * 512)); px[o + 6] = ((15 << 27) | (Math.min(b, 511) << 18) | (Math.min(g, 511) << 9) | Math.min(r, 511)) >>> 0;
  }
  const slot = (i: number) => Math.floor(i / 256) * 2048 + (i % 256) * 8 + 7; for (const [i, r, g, b] of info.lit ?? []) px[slot(i)] = e5(r, g, b);
  const pieces = new DataTexture(px, 2048, rows, RGBFormat, UnsignedInt5999Type); pieces.minFilter = pieces.magFilter = NearestFilter; pieces.needsUpdate = true;

  const light: Light = { lightmap, pieces, sky: info.skyE ?? 1, night: !!info.night }, sheet: RoadSheet | null = road && marks && info.road ? { map: road, marks, cols: info.road.cols, rows: info.road.rows } : null;
  const meshes = (g: Object3D) => { const l: Mesh[] = []; g.updateMatrixWorld(true); g.traverse((o) => { if ((o as Mesh).isMesh) l.push(o as Mesh); }); return l; };
  const S = meshes(still.scene), P = meshes(parts.scene), split = (m: Mesh) => (m.userData.name ?? m.name).split("|") as [string, string]; const matOf = (m: Mesh) => (m.material as any).name as string;
  await ctx.kit.prepare(new Set([...S, ...P].map(matOf)));
  const made = new Map<string, any>(), use = (n: string, piece: boolean, lit = true) => { const k = `${n}/${piece}/${lit}`; let m = made.get(k); if (!m) made.set(k, (m = ctx.kit.build(n, { ...light, lightmap: lit ? lightmap : null }, { piece, road: sheet }))); return m; };
  for (const m of S) { const n = matOf(m), o = new Mesh(m.geometry, use(n, false, !!m.geometry.attributes.uv1)); o.name = m.name; m.matrixWorld.decompose(o.position, o.quaternion, o.scale); o.receiveShadow = true; o.castShadow = !["asphalt", "sidewalk", "sampietrini", "decal", "net", "far"].includes(n) && !o.name.startsWith("far|"); o.layers.enable(STATIC); root.add(o); }
  const byPart = new Map<string, Mesh[]>(); for (const m of P) { const k = split(m)[0]; byPart.set(k, [...(byPart.get(k) ?? []), m]); }
  // Pieces that repeat are downloaded once and written out here, block by block and material by material: a street has a
  // hundred kinds of small things, and one draw call for each would cost more than their triangles.
  const cells = new Map<string, { mat: string; src: Mesh; ids: number[] }[]>(), CELL = 48;
  const farPines: FarPine[] = [];
  for (const g of info.instances.groups) {
    if (ctx.pines && g.name.startsWith("farpine")) { for (let i = g.from; i < g.from + g.count; i++) farPines.push({ x: floats[i * W], y: floats[i * W + 1], z: floats[i * W + 2], yaw: floats[i * W + 3], scale: Math.min(Math.max(floats[i * W + 5], 0.8), 1.15) }); continue; }
    if (ctx.light && /^(weed|grass|dry|tall|straw|washing|buzzer|letterbox|meter|pot|bottle|bag|crate)/.test(g.name)) continue;
    for (const src of byPart.get(g.name.replace(/[|]/g, "")) ?? []) {
      const mat = matOf(src), far = g.name.startsWith("far");
      for (let i = g.from; i < g.from + g.count; i++) {
        const key = `${far ? "far" : `${Math.floor(floats[i * W] / CELL)}_${Math.floor(floats[i * W + 2] / CELL)}`}|${mat}`; let l = cells.get(key); if (!l) cells.set(key, (l = []));
        const last = l[l.length - 1]; if (last?.src === src) last.ids.push(i); else l.push({ mat, src, ids: [i] });
      }
    }
  }
  for (const [key, list] of cells) {
    let nv = 0, ni = 0; for (const { src, ids } of list) { nv += src.geometry.attributes.position.count * ids.length; ni += src.geometry.index!.count * ids.length; }
    const pos = new Float32Array(nv * 3), nor = new Int8Array(nv * 4), uvs = new Float32Array(nv * 2), col = new Uint8Array(nv * 4), msk = new Uint8Array(nv * 4), iid = new Float32Array(nv), idx = new Uint32Array(ni); let v = 0, k = 0;
    for (const { src, ids } of list) {
      const a = src.geometry.attributes, n = a.position.count, I = src.geometry.index!.array, m = src.matrixWorld.elements, P = new Float32Array(n * 3), N = new Float32Array(n * 3), T = new Float32Array(n * 2), C = new Uint8Array(n * 4), K = new Uint8Array(n * 4);
      for (let i = 0; i < n; i++) {      // parts are stored without rotation: only the scale and offset of the quantizer
        P.set([a.position.getX(i) * m[0] + m[12], a.position.getY(i) * m[5] + m[13], a.position.getZ(i) * m[10] + m[14]], i * 3); N.set([a.normal.getX(i), a.normal.getY(i), a.normal.getZ(i)], i * 3); T.set([a.uv.getX(i), a.uv.getY(i)], i * 2);
        for (const [to, from] of [[C, a.color], [K, a._mask]] as const) to.set([from.getX(i) * 255, from.getY(i) * 255, from.getZ(i) * 255, from.getW(i) * 255].map(Math.round), i * 4);
      }
      for (const id of ids) {
        const o = id * W, x = floats[o], y = floats[o + 1], z = floats[o + 2], c = Math.cos(floats[o + 3]), s = Math.sin(floats[o + 3]), sx = floats[o + 4], sy = floats[o + 5], sz = floats[o + 6];
        for (let i = 0; i < n; i++) {
          const px = P[i * 3] * sx, pz = P[i * 3 + 2] * sz, w = v + i; pos[w * 3] = x + px * c + pz * s; pos[w * 3 + 1] = y + P[i * 3 + 1] * sy; pos[w * 3 + 2] = z - px * s + pz * c;
          const nx = N[i * 3] / sx, ny = N[i * 3 + 1] / sy, nz = N[i * 3 + 2] / sz, r = 127 / (Math.hypot(nx, ny, nz) || 1); nor[w * 4] = (nx * c + nz * s) * r; nor[w * 4 + 1] = ny * r; nor[w * 4 + 2] = (nz * c - nx * s) * r; iid[w] = id;
        }
        uvs.set(T, v * 2); col.set(C, v * 4); msk.set(K, v * 4); for (let i = 0; i < I.length; i++) idx[k + i] = I[i] + v; k += I.length; v += n;
      }
    }
    const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(pos, 3)); g.setAttribute("normal", new BufferAttribute(nor, 4, true)); g.setAttribute("uv", new BufferAttribute(uvs, 2)); g.setAttribute("color", new BufferAttribute(col, 4, true)); g.setAttribute("_mask", new BufferAttribute(msk, 4, true)); g.setAttribute("iid", new BufferAttribute(iid, 1)); g.setIndex(new BufferAttribute(idx, 1));
    const mat = list[0].mat, o = new Mesh(g, use(mat, true)); o.name = `pieces:${key}`; o.castShadow = !key.startsWith("far"); o.receiveShadow = true; o.layers.enable(STATIC); root.add(o);
  }
  P.forEach((m) => m.geometry.dispose());
  return { root, farPines, covers: new Set(info.covers), probes, info, sky, glow(i, r, g, b) { px[slot(i)] = e5(r, g, b); pieces.needsUpdate = true; }, dispose() { root.removeFromParent(); root.traverse((o: any) => { o.geometry?.dispose(); }); made.forEach((m) => m.dispose()); [lightmap, road, marks, sky, pieces, probes.map].forEach((t) => t?.dispose()); } };
}
