// A finished place: the merged street, the pieces that repeat, their light, and what the grey boxes no longer need to draw.
import { ClampToEdgeWrapping, DataArrayTexture, DataTexture, EquirectangularReflectionMapping, FileLoader, Group, InstancedBufferAttribute, InstancedMesh, LinearFilter, Matrix4, Mesh, NearestFilter, Object3D, Quaternion, RGBFormat, UnsignedInt5999Type, Vector3, type BufferGeometry, type Texture } from "three/webgpu";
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
  sky: { file: string }; sun: { toward: [number, number, number]; color: [number, number, number]; intensity: number } | null; /** Light on open ground from the sky alone: what "seeing all of it" means. */ skyE: number; exposure: number; anchors: Record<string, number[]>;
}
export interface LevelContext { ktx2: KTX2Loader; kit: StreetKit; base?: string; /** Leave out greenery and small pieces that a phone cannot afford. */ light?: boolean }

/** Light of the street for whatever moves through it: six colours every two metres, at two heights. */
export class Probes {
  readonly map: DataArrayTexture;
  private lo = uniform(vec2(0, 0)); private size = uniform(vec2(1, 1));
  constructor(readonly info: LevelInfo["probes"], data: Uint32Array) {
    const t = (this.map = new DataArrayTexture(data, info.nx, info.nz, 12)); t.format = RGBFormat; t.type = UnsignedInt5999Type; t.minFilter = t.magFilter = LinearFilter; t.wrapS = t.wrapT = ClampToEdgeWrapping; t.needsUpdate = true;
    this.lo.value.set(info.x0, info.z0); this.size.value.set(info.nx, info.nz);
  }
  /** Irradiance at a world position for a world normal: use it as `lightMapNode`. */
  node(p: N = positionWorld, n: N = normalWorld): N {
    const { step: s, heights: h } = this.info, q = p.xz.sub(this.lo).div(s).add(0.5).div(this.size), k = clamp(p.y.sub(this.floor(p)).sub(h[0]).div(h[1] - h[0]), 0, 1), w = n.mul(n);
    const at = (f: N) => mix(texture(this.map, q).depth(f), texture(this.map, q).depth(f.add(6)), k).rgb, side = (v: N, f: number) => at(step(v, 0).add(f).toInt());
    return side(n.x, 0).mul(w.x).add(side(n.y, 2).mul(w.y)).add(side(n.z, 4).mul(w.z));
  }
  /** Height of the ground under a point; the engine sets it for the rider, flat places leave it alone. */
  readonly ground = uniform(0);
  private floor(_p: N) { return this.ground; }
}
export interface Level { root: Group; covers: Set<string>; probes: Probes; info: LevelInfo; sky: Texture; dispose(): void }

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
    const [r, g, b] = [0, 1, 2].map((k) => Math.round(Math.min(lin(bytes[i * W * 4 + 28 + k]), 0.99) * 512)); px[o + 6] = ((16 << 27) | (Math.min(b, 511) << 18) | (Math.min(g, 511) << 9) | Math.min(r, 511)) >>> 0;
  }
  const pieces = new DataTexture(px, 2048, rows, RGBFormat, UnsignedInt5999Type); pieces.minFilter = pieces.magFilter = NearestFilter; pieces.needsUpdate = true;

  const light: Light = { lightmap, pieces, sky: info.skyE ?? 1 }, sheet: RoadSheet | null = road && marks && info.road ? { map: road, marks, cols: info.road.cols, rows: info.road.rows } : null;
  const meshes = (g: Object3D) => { const l: Mesh[] = []; g.updateMatrixWorld(true); g.traverse((o) => { if ((o as Mesh).isMesh) l.push(o as Mesh); }); return l; };
  const S = meshes(still.scene), P = meshes(parts.scene), split = (m: Mesh) => (m.userData.name ?? m.name).split("|") as [string, string]; const matOf = (m: Mesh) => (m.material as any).name as string;
  await ctx.kit.prepare(new Set([...S, ...P].map(matOf)));
  const made = new Map<string, any>(), use = (n: string, piece: boolean, lit = true) => { const k = `${n}/${piece}/${lit}`; let m = made.get(k); if (!m) made.set(k, (m = ctx.kit.build(n, { ...light, lightmap: lit ? lightmap : null }, { piece, road: sheet }))); return m; };
  for (const m of S) { const n = matOf(m), o = new Mesh(m.geometry, use(n, false, !!m.geometry.attributes.uv1)); o.name = m.name; m.matrixWorld.decompose(o.position, o.quaternion, o.scale); o.receiveShadow = true; o.castShadow = !["asphalt", "sidewalk", "sampietrini", "decal", "net", "far"].includes(n) && !o.name.startsWith("far|"); o.layers.enable(STATIC); root.add(o); }
  const byPart = new Map<string, Mesh[]>(); for (const m of P) { const k = split(m)[0]; byPart.set(k, [...(byPart.get(k) ?? []), m]); }
  const M = new Matrix4(), q = new Quaternion(), pos = new Vector3(), sc = new Vector3(), Y = new Vector3(0, 1, 0);
  for (const g of info.instances.groups) {
    if (ctx.light && /^(weed|grass|dry|washing|buzzer|letterbox|meter|pot)/.test(g.name)) continue;
    const ids = new Float32Array(g.count).map((_, i) => g.from + i);
    for (const src of byPart.get(g.name.replace(/[|]/g, "")) ?? []) {
      const n = matOf(src), geo = src.geometry.clone() as BufferGeometry; geo.setAttribute("iid", new InstancedBufferAttribute(ids, 1)); const o = new InstancedMesh(geo, use(n, true), g.count); o.name = `${g.name}|${n}`;
      for (let i = 0; i < g.count; i++) { const k = (g.from + i) * W; M.compose(pos.set(floats[k], floats[k + 1], floats[k + 2]), q.setFromAxisAngle(Y, floats[k + 3]), sc.set(floats[k + 4], floats[k + 5], floats[k + 6])).multiply(src.matrixWorld); o.setMatrixAt(i, M); }
      o.castShadow = n !== "glass" && !g.name.startsWith("far"); o.receiveShadow = true; o.layers.enable(STATIC); o.computeBoundingSphere(); root.add(o);
    }
  }
  return { root, covers: new Set(info.covers), probes, info, sky, dispose() { root.removeFromParent(); root.traverse((o: any) => { o.geometry?.dispose(); if (o.isInstancedMesh) o.dispose(); }); made.forEach((m) => m.dispose()); [lightmap, road, marks, sky, pieces, probes.map].forEach((t) => t?.dispose()); } };
}
