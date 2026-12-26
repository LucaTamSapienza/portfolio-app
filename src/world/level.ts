// A finished place: the merged street, the pieces that repeat, their light, and what the grey boxes no longer need to draw.
import {
  BufferAttribute,
  BufferGeometry,
  ClampToEdgeWrapping,
  Color,
  DataArrayTexture,
  DataTexture,
  EquirectangularReflectionMapping,
  FileLoader,
  Group,
  LinearFilter,
  Mesh,
  NearestFilter,
  Object3D,
  RGBFormat,
  RepeatWrapping,
  UnsignedInt5999Type,
  Vector4,
  type Texture,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import type { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { pack } from "../core/pack.ts";
import { StreetKit, type Light, type RoadSheet } from "./materials.ts";
import { bars, slim, type Paling } from "./street/thin.ts";
import { moonrise } from "./moon.ts";
import { BARE, LITE, PAST, POOR, STAY, called, heavy } from "./spare.ts";
import { STATIC } from "./sun.ts";

const {
  float,
  normalWorld,
  positionWorld,
  texture,
  vec2,
  clamp,
  mix,
  uniform,
  uniformArray,
  floor,
  step,
  fract,
  sin,
  dot,
  vec3,
  normalize,
  length,
  fwidth,
  max,
  smoothstep,
} = TSL as any;
type N = any;
export interface WallStrip {
  o: number[];
  u: number[];
  n: number[];
  width: number;
  height: number;
  ground: number;
  slope: number;
  map: number[][];
}
export interface LevelInfo {
  place: string;
  covers: string[];
  files: string[];
  bytes: Record<string, number>;
  instances: { stride: number; groups: { name: string; from: number; count: number }[] };
  probes: { x0: number; z0: number; nx: number; nz: number; step: number; heights: [number, number] };
  road: { cols: number; rows: number } | null;
  sky: { file: string };
  sun: { toward: [number, number, number]; color: [number, number, number]; intensity: number } | null;
  /** Light on open ground from the sky alone: what "seeing all of it" means. */ skyE: number;
  /** The colour of that light, where it was graded. */ bare?: [number, number, number];
  exposure: number;
  /** Lamps and windows are on. */ night: boolean;
  /** Moves the grid of blocks sideways, so that its lines do not run down the middle of the street. */ shift?: number;
  /** Named walls in strips, for `Level.wallLight`. */ walls?: Record<string, WallStrip[]>;
  /** Places by name. `office`: [piece, storey, x, y, z] of each window, for `Level.glow`. */ anchors: Record<string, any[]>;
  /** Panes that are lit from the start: [piece, r, g, b]. */ lit: number[][];
  /** Colour of the air away from the sun and towards it, density per metre. */ haze: { away: number[]; toward: number[]; density: number };
}
export interface LevelContext {
  ktx2: KTX2Loader;
  kit: StreetKit;
  base?: string;
  /** Leave out greenery and small pieces that a phone cannot afford. */ light?: boolean;
  /** The trees are ready: pines on the horizon are handed over instead of being drawn as shapes. */ pines?: boolean;
  /** The dust on its cobbles. */ stone?: [number, number, number];
  /** What the light that was baked is multiplied by, colour by colour. */ shade?: readonly number[];
  /** Metres of old cobbles left bare along the kerbs of its asphalt. */ setts?: number;
}
/** A pine beyond the edge of the plan. */
export interface FarPine {
  /** Not a pine: which other tree of `woods.ts`. */ kind?: string;
  x: number;
  y: number;
  z: number;
  yaw: number;
  scale: number;
}

/** Light of the street for whatever moves through it: six colours every two metres, at two heights. */
export class Probes {
  readonly map: DataArrayTexture;
  private lo = uniform(vec2(0, 0));
  private size = uniform(vec2(1, 1));
  constructor(
    readonly info: LevelInfo["probes"],
    data: Uint32Array,
  ) {
    const t = (this.map = new DataArrayTexture(data, info.nx, info.nz, 12));
    t.format = RGBFormat;
    t.type = UnsignedInt5999Type;
    t.minFilter = t.magFilter = LinearFilter;
    t.wrapS = t.wrapT = ClampToEdgeWrapping;
    t.needsUpdate = true;
    this.lo.value.set(info.x0, info.z0);
    this.size.value.set(info.nx, info.nz);
  }
  /** Irradiance at a world position for a world normal: use it as `lightMapNode`. */
  node(p: N = positionWorld, n: N = normalWorld, floor: N = this.ground): N {
    const { step: s, heights: h } = this.info,
      q = p.xz.sub(this.lo).div(s).add(0.5).div(this.size),
      k = clamp(
        p.y
          .sub(floor)
          .sub(h[0])
          .div(h[1] - h[0]),
        0,
        1,
      ),
      w = n.mul(n);
    const at = (f: N) => mix(texture(this.map, q).depth(f), texture(this.map, q).depth(f.add(6)), k).rgb,
      side = (v: N, f: number) => at(step(v, 0).add(f).toInt());
    return side(n.x, 0).mul(w.x).add(side(n.y, 2).mul(w.y)).add(side(n.z, 4).mul(w.z));
  }
  private usual = 0;
  /** How bright the air is at a point, all directions together. 1 is the middle of this place. */
  level(x: number, z: number): number {
    const { nx, nz, x0, z0, step: s } = this.info,
      d = this.map.image.data as unknown as Uint32Array,
      w = [0.2126, 0.7152, 0.0722];
    const cell = (i: number) => {
      let t = 0;
      for (let k = 0; k < 12; k++) {
        const v = d[k * nx * nz + i],
          e = 2 ** ((v >>> 27) - 24);
        t += ((v & 511) * w[0] + ((v >>> 9) & 511) * w[1] + ((v >>> 18) & 511) * w[2]) * e;
      }
      return t / 12;
    };
    if (!this.usual) {
      const all: number[] = [];
      for (let i = 0; i < nx * nz; i += 7) {
        const v = cell(i);
        if (v > 0) all.push(v);
      }
      this.usual = all.sort((a, b) => a - b)[all.length >> 1] || 1;
    }
    const at = (v: number, n: number) => Math.min(n - 1, Math.max(0, Math.round(v / s)));
    return cell(at(z - z0, nz) * nx + at(x - x0, nx)) / this.usual;
  }
  /** Height of the ground under a point; the engine sets it for the rider, flat places leave it alone. */
  readonly ground = uniform(0);
}
/** Too small to be missed seventy metres away. */
const TINY =
  /^(yard_|poor_|weed|grass|dry|tall|straw|buzzer|letterbox|meter|pot|bottle|bag|crate|cellar|aircon|netpost|modillion|pipe|rail|sheet|door_|hedge\d.?x$|creepers|porch|litter)/;
/** Single leaves with an outline of their own, over the cards of a hedge, and cigarette ends: only for whoever stands next to them. */
const SKIN = /^(skin_|litter_butts|hedge\d.?end$|yard_(pebbles|grass))/,
  NEXT = 8;

/** From inside one box of the plan (x0, z0, x1, z1) nobody can see the small pieces that stand in another: there are houses in between. */
export interface Behind {
  from: [number, number, number, number];
  hide: [number, number, number, number];
}
export interface Level {
  root: Group;
  behind?: Behind[];
  /** What its materials read their light from. */ light: Light;
  farPines: FarPine[];
  covers: Set<string>;
  probes: Probes;
  info: LevelInfo;
  sky: Texture;
  /** Lights the room behind a pane (piece number from `anchors` or `lit`). */ glow(piece: number, r: number, g: number, b: number): void;
  /** Pieces whose name matches, standing in a rectangle of the plan: windows and shops that somebody will light. */ rooms(
    name: RegExp,
    x0: number,
    z0: number,
    x1: number,
    z1: number,
  ): number[];
  /** Call it when the eye has moved a few metres: windows, pipes and pots too far to be told apart are not drawn. */ look(
    x: number,
    z: number,
    reach?: number,
  ): void;
  /** Light baked on a named wall (`mural`), as a node: use it as `lightMapNode` of whatever hangs on that wall. With several names `which` says the wall, so that paint on all of them is one shader. */ wallLight(
    name: string | string[],
    p?: N,
    which?: N,
  ): N;
  /** Where a piece stands and which way it looks. */ where(piece: number): { x: number; y: number; z: number; yaw: number };
  /** The eye opens in a dark street and closes in the open: exposure for somebody at x, z looking along `yaw`. Follow it over a second or so. */ exposure(
    x: number,
    z: number,
    yaw?: number,
  ): number;
  dispose(): void;
}
/** The few stars that a city leaves in its sky, to be added to the dome of a place where `info.skyE` is under 0.1. `d` is the direction looked at. */
export function stars(d: N): N {
  const q = d.mul(125),
    cell = floor(q),
    rnd = (k: number) => fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719)).add(k)).mul(43758.5453)),
    at = normalize(cell.add(vec3(rnd(1), rnd(2), rnd(3)).mul(0.6).add(0.2)));
  // never thinner than a pixel, or they blink as the head turns: a wider star is a fainter one. And none so bright that it draws a line across the sky while the head turns
  const px = length(fwidth(d)).max(1e-5),
    r = max(px.mul(0.46), 0.0006),
    size = rnd(4).pow(7).mul(0.75).add(0.07),
    tint = mix(vec3(1, 0.86, 0.7), vec3(0.78, 0.87, 1), rnd(5));
  return tint
    .mul(size)
    .mul(smoothstep(r.mul(1.5), r.mul(0.4), length(d.sub(at))))
    .mul(step(mix(float(0.9905), float(0.9981), moonrise.up), rnd(6)))
    .mul(smoothstep(0.1, 0.5, d.y))
    .mul(smoothstep(0.86, 0.96, dot(d, moonrise.at)).mul(moonrise.up).oneMinus());
}
/** Which way a low sun stands, and how low: 0 from twenty degrees up, 1 under nine. */
function horizon(d?: number[]) {
  if (!d) return undefined;
  const l = Math.hypot(d[0], d[2]) || 1;
  return new Vector4(d[0] / l, d[2] / l, Math.min(1, Math.max(0, (0.34 - d[1] / Math.hypot(l, d[1])) / 0.19)), 0);
}
/** Shared exponent colour, as the graphics card packs it. */
function e5(r: number, g: number, b: number) {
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

/** Every wall, floor and pot carries the same things in the same order, or the graphics card would want a shader for each arrangement.
 *  `spot` says where the light of a vertex is: see street/light.ts. */
function assemble(
  pos: Float32Array,
  nor: Int8Array,
  uvs: Float32Array,
  spot: Float32Array,
  col: Uint8Array,
  msk: Uint8Array,
  idx: Uint32Array,
) {
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(pos, 3));
  g.setAttribute("normal", new BufferAttribute(nor, 4, true));
  g.setAttribute("uv", new BufferAttribute(uvs, 2));
  g.setAttribute("spot", new BufferAttribute(spot, 2));
  g.setAttribute("color", new BufferAttribute(col, 4, true));
  g.setAttribute("_mask", new BufferAttribute(msk, 4, true));
  g.setIndex(new BufferAttribute(idx, 1));
  g.computeBoundingSphere();
  return g;
}
/** A piece of the merged street, unpacked where it stands.
 *  `worn`: a kerb is a rounded, dirty edge. Taken as a flat face it would catch a sun four degrees high at full strength and
 *  run along the whole bend like a neon tube, fifteen times brighter than the road it belongs to: its side leans to the sky. */
function settle(m: Mesh, worn = false) {
  const a = m.geometry.attributes,
    n = a.position.count,
    e = m.matrixWorld.elements,
    pos = new Float32Array(n * 3),
    nor = new Int8Array(n * 4),
    uvs = new Float32Array(n * 2),
    spot = new Float32Array(n * 2).fill(-1),
    col = new Uint8Array(n * 4),
    msk = new Uint8Array(n * 4),
    idx = Uint32Array.from(m.geometry.index!.array);
  for (let i = 0; i < n; i++) {
    const x = a.position.getX(i),
      y = a.position.getY(i),
      z = a.position.getZ(i);
    pos[i * 3] = e[0] * x + e[4] * y + e[8] * z + e[12];
    pos[i * 3 + 1] = e[1] * x + e[5] * y + e[9] * z + e[13];
    pos[i * 3 + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
    nor[i * 4] = Math.round(a.normal.getX(i) * 127);
    nor[i * 4 + 1] = Math.round(a.normal.getY(i) * 127);
    nor[i * 4 + 2] = Math.round(a.normal.getZ(i) * 127);
    uvs[i * 2] = a.uv.getX(i);
    uvs[i * 2 + 1] = a.uv.getY(i);
    if (a.uv1) {
      spot[i * 2] = a.uv1.getX(i);
      spot[i * 2 + 1] = a.uv1.getY(i);
    }
  }
  // no small lists made and thrown away for every vertex, here and further down: a street has half a million, and Safari sweeps late
  for (const [to, from] of [
    [col, a.color],
    [msk, a._mask],
  ] as const)
    for (let i = 0; i < n; i++) {
      to[i * 4] = from.getX(i) * 255 + 0.5;
      to[i * 4 + 1] = from.getY(i) * 255 + 0.5;
      to[i * 4 + 2] = from.getZ(i) * 255 + 0.5;
      to[i * 4 + 3] = from.getW(i) * 255 + 0.5;
    }
  // and the round edge of its top would draw an orange line around every stone
  if (worn)
    for (let i = 0; i < n * 4; i += 4) {
      const lean = msk[i + 1] > 250 ? (Math.abs(nor[i + 1]) < 90 ? 2.6 : 0) : nor[i + 1] < 122 ? 2.2 : 0;
      if (!lean) continue;
      const x = nor[i],
        y = nor[i + 1] + 127 * lean,
        z = nor[i + 2],
        k = 127 / Math.hypot(x, y, z);
      nor[i] = x * k;
      nor[i + 1] = y * k;
      nor[i + 2] = z * k;
    }
  m.geometry.dispose();
  return assemble(pos, nor, uvs, spot, col, msk, idx);
}

export async function loadLevel(name: string, ctx: LevelContext): Promise<Level> {
  const dir = `${ctx.base ?? "/assets/"}levels/${name}/`,
    get = (f: string, type: "json" | "arraybuffer") => new FileLoader().setResponseType(type as "json").loadAsync(dir + f) as Promise<any>;
  const info = (await get("level.json", "json")) as LevelInfo,
    gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const [still, parts, placed, grid, lightmap, road, marks, sky] = await Promise.all([
    gltf.loadAsync(dir + "still.glb"),
    gltf.loadAsync(dir + "parts.glb"),
    get("instances.bin", "arraybuffer") as Promise<ArrayBuffer>,
    get("probes.bin", "arraybuffer") as Promise<ArrayBuffer>,
    ctx.ktx2.loadAsync(dir + "light.ktx2"),
    info.road ? ctx.ktx2.loadAsync(dir + "road.ktx2") : null,
    info.road ? ctx.ktx2.loadAsync(dir + "marks.ktx2") : null,
    ctx.ktx2.loadAsync(`${ctx.base ?? "/assets/"}tex/${info.sky.file}`),
  ]);
  lightmap.minFilter = lightmap.magFilter = LinearFilter;
  lightmap.generateMipmaps = false;
  lightmap.anisotropy = 1;
  sky.mapping = EquirectangularReflectionMapping;
  sky.wrapS = RepeatWrapping;
  for (const t of [road, marks]) if (t) t.anisotropy = 8;
  const root = new Group();
  root.name = `level:${name}`;
  const [sr, sg, sb] = ctx.shade ?? [1, 1, 1],
    probes = new Probes(
      info.probes,
      ctx.shade
        ? new Uint32Array(grid).map((v) => {
            const e = 2 ** ((v >>> 27) - 24);
            return e5((v & 511) * e * sr, ((v >>> 9) & 511) * e * sg, ((v >>> 18) & 511) * e * sb);
          })
        : new Uint32Array(grid),
    );

  // colours of light and paint of every piece, eight texels each
  const total = placed.byteLength / info.instances.stride,
    rows = Math.max(1, Math.ceil(total / 256)),
    px = new Uint32Array(2048 * rows),
    words = new Uint32Array(placed),
    floats = new Float32Array(placed),
    bytes = new Uint8Array(placed);
  const lin = (v: number) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4),
    W = info.instances.stride / 4;
  for (let i = 0; i < total; i++) {
    const o = Math.floor(i / 256) * 2048 + (i % 256) * 8;
    px.set(words.subarray(i * W + 8, i * W + 14), o);
    const [r, g, b] = [0, 1, 2].map((k) => Math.round(Math.min(lin(bytes[i * W * 4 + 28 + k]), 0.99) * 512));
    px[o + 6] = ((15 << 27) | (Math.min(b, 511) << 18) | (Math.min(g, 511) << 9) | Math.min(r, 511)) >>> 0;
  }
  // a weed at the foot of a wall was asked for its light from inside the plaster, and came out black: a plant that got next to nothing borrows from the air around
  {
    const p = info.probes,
      air = new Uint32Array(grid),
      one = (v: number) => {
        const e = 2 ** ((v >>> 27) - 24);
        return [(v & 511) * e, ((v >>> 9) & 511) * e, ((v >>> 18) & 511) * e];
      },
      at = (v: number, n: number) => Math.min(n - 1, Math.max(0, Math.round(v / p.step))),
      mean = (w: Uint32Array, from: number, step: number) => {
        let t = 0;
        for (let k = 0; k < 6; k++) {
          const [r, g, b] = one(w[from + k * step]);
          t += r + g + b;
        }
        return t / 18;
      };
    for (const g of info.instances.groups)
      if (/^(weed|grass|dry|tall|straw|bramble|cane|creeper|hedge|pot|bag|bottle|crate|tyre)/.test(g.name))
        for (let i = g.from; i < g.from + g.count; i++) {
          const x = at(floats[i * W] - p.x0, p.nx),
            z = at(floats[i * W + 2] - p.z0, p.nz),
            o = Math.floor(i / 256) * 2048 + (i % 256) * 8,
            own = mean(px, o, 1);
          let c = z * p.nx + x,
            near = mean(air, c, p.nx * p.nz);
          for (const [dx, dz] of [
            [1, 0],
            [-1, 0],
            [0, 1],
            [0, -1],
          ]) {
            const n = at((z + dz) * p.step, p.nz) * p.nx + at((x + dx) * p.step, p.nx),
              l = mean(air, n, p.nx * p.nz);
            if (l > near) {
              near = l;
              c = n;
            }
          } // the nearest corner of the grid can be inside the wall too
          if (own > near * 0.3) continue;
          for (let k = 0; k < 6; k++) {
            const [r, g, b] = one(air[c + k * p.nx * p.nz]);
            px[o + k] = e5(r * 0.7, g * 0.7, b * 0.7);
          }
        }
  }
  const slot = (i: number) => Math.floor(i / 256) * 2048 + (i % 256) * 8 + 7;
  for (const [i, r, g, b] of info.lit ?? [])
    px[slot(i)] =
      /* a blue room in a yellow wall is a sheet of paper stuck on it: somebody has drawn the curtain */ name === "minerva" && b > r
        ? e5(r * 0.55, r * 0.35, r * 0.17)
        : e5(r, g, b);
  const pieces = new DataTexture(px, 2048, rows, RGBFormat, UnsignedInt5999Type);
  pieces.minFilter = pieces.magFilter = NearestFilter;
  pieces.needsUpdate = true;

  const light: Light = {
      lightmap,
      pieces,
      sky: info.skyE ?? 1,
      dome: sky,
      night: !!info.night,
      shade: new Color(sr, sg, sb),
      stone: ctx.stone,
      low: horizon(info.sun?.toward),
      bare: info.bare && new Color(...info.bare),
    },
    sheet: RoadSheet | null = road && marks && info.road ? { map: road, marks, cols: info.road.cols, rows: info.road.rows } : null;
  const meshes = (g: Object3D) => {
    const l: Mesh[] = [];
    g.updateMatrixWorld(true);
    g.traverse((o) => {
      if ((o as Mesh).isMesh) l.push(o as Mesh);
    });
    return l;
  };
  const S = meshes(still.scene),
    P = meshes(parts.scene),
    split = (m: Mesh) => (m.userData.name ?? m.name).split("|") as [string, string];
  const matOf = (m: Mesh) => (m.material as any).name as string;
  await ctx.kit.prepare(new Set([...S, ...P].map(matOf).concat("net", ctx.setts ? "sampietrini" : [])));
  const made = new Map<string, any>(),
    use = (n: string) => {
      let m = made.get(n);
      if (!m) made.set(n, (m = ctx.kit.build(n, light, sheet, ctx.setts)));
      return m;
    };
  const add = (g: BufferGeometry, mat: string, name: string, casts: boolean) => {
    const o = new Mesh(g, use(mat));
    o.name = name;
    o.castShadow = casts;
    o.receiveShadow = true;
    o.layers.enable(STATIC);
    root.add(o);
    return o;
  };
  const small: Mesh[] = [],
    minute = new Set<Mesh>(); // hidden from far away
  // the same wall comes twice, aged for a computer (`rich_…`) and plain for a phone (`lite_…`): whichever stays joins the block it belongs to, for no call more.
  // Of the heavy ones both stay, and the aged one may still be on its way: see spare.ts
  const blocks = new Map<string, { n: string; name: string; g: BufferGeometry[]; way?: "near" | "past" }>(),
    near: Mesh[] = [],
    past: Mesh[] = [],
    later = !ctx.light && pack.has(`levels/${name}/still_near.glb`) === true;
  const twins = ctx.light
    ? new Set<string>()
    : later
      ? new Set(S.filter((m) => LITE.test(m.name)).map((m) => called(m.name)))
      : heavy(S.map((m) => [m.name, m.geometry.index!.count / 3] as const));
  const gather = (list: Mesh[]) => {
    for (const m of list) {
      const own = /^(rich|lite)_/.exec(m.name)?.[1],
        twin = !!own && twins.has(called(m.name)),
        way = twin ? (own === "rich" ? "near" : "past") : undefined;
      if (ctx.light ? STAY.test(m.name) : own === "lite" && !twin) continue;
      const n = matOf(m),
        name = m.name.replace(/^(rich|lite)_/, ""),
        k = `${name}|${n}|${way ?? ""}`;
      let b = blocks.get(k);
      if (!b) blocks.set(k, (b = { n, name, g: [], way }));
      b.g.push(settle(m, n === "kerb"));
    }
    // a wire ten metres up is thinner than the sun: its shadow would be a row of dots, the real one is not there at all
    for (const { n, name, g, way } of blocks.values()) {
      const o = add(
        g.length > 1 ? mergeGeometries(g) : g[0],
        n,
        name,
        !["asphalt", "sidewalk", "flags", "sampietrini", "decal", "net", "far"].includes(n) && !/^(far|under|cables)/.test(name),
      );
      if (g.length > 1) {
        o.geometry.computeBoundingSphere();
        g.forEach((q) => q.dispose());
      }
      if (name.startsWith("farbr")) small.push(o);
      if (way) (way === "near" ? near : past).push(o);
    }
    blocks.clear();
  };
  gather(S);
  let gone = false,
    /** The aged walls came with somebody already in front of them: they wait until nobody is. */ held = false;
  if (later)
    pack.later(async () => {
      const more = await gltf.loadAsync(dir + "still_near.glb");
      if (gone) return;
      gather(meshes(more.scene));
      near.forEach((m) => (m.visible = false));
      held = true;
    });
  const byPart = new Map<string, Mesh[]>();
  for (const m of P) {
    const k = split(m)[0];
    byPart.set(k, [...(byPart.get(k) ?? []), m]);
  }
  // Pieces that repeat are downloaded once and written out here, block by block and material by material: a street has a
  // hundred kinds of small things, and one draw call for each would cost more than their triangles.
  const cells = new Map<string, { mat: string; src: Mesh; ids: number[] }[]>(),
    CELL = ctx.light ? 16 : info.place === "colosseo" ? 100 : 48; // on a phone cells cost nothing, see sweep.ts
  // walls are built with holes for these: hidden far away like the small things, they would let the sky through the house
  const HOLE = /^(office_)?(w(?!eed|ash)|rg_|door(?!_frame)|french|portone|portal|shop(?!frame))/;
  const farPines: FarPine[] = [],
    /** The dead of night: the only light is that of the lamps. */ dark = info.night && root.name === "level:colosseo";
  for (const g of info.instances.groups) {
    const tree = /^far(pine|holm)/.exec(g.name);
    if (ctx.pines && tree) {
      for (let i = g.from; i < g.from + g.count; i += ctx.light && tree[1] === "holm" ? 2 : 1)
        farPines.push({
          kind: tree[1],
          x: floats[i * W],
          y: floats[i * W + 1],
          z: floats[i * W + 2],
          yaw: floats[i * W + 3],
          scale: Math.min(Math.max(floats[i * W + 5], 0.62), 1.4),
        });
      continue;
    }
    if (dark && /^weedj/.test(g.name)) continue; // a round weed in the joint of a wall that a lamp has just lit is a black hole in it, and from a saddle a smear with no cause
    if ((ctx.light ? BARE : POOR).test(g.name)) continue; // the second half of the leaves of a hedge too
    for (const src of byPart.get(g.name.replace(/[|]/g, "")) ?? []) {
      const mat = matOf(src),
        far = g.name.startsWith("far");
      for (let i = g.from; i < g.from + g.count; i++) {
        if (ctx.light && (far ? i % 3 : g.name.startsWith("creeper") && (g.name[7] === "s" || i % 2 === 0))) continue; // half of the ivy, and no single shoots: its leaves are small and many
        const next = SKIN.test(g.name),
          side = next ? 8 : CELL,
          key = `${far ? "far" : `${next ? "skin" : HOLE.test(g.name) ? (ctx.light ? "hole" : "") : TINY.test(g.name) ? "tiny" : ""}${Math.floor((floats[i * W] + (info.shift ?? 0)) / side)}_${Math.floor(floats[i * W + 2] / side)}`}|${mat}`;
        let l = cells.get(key);
        if (!l) cells.set(key, (l = []));
        const last = l[l.length - 1];
        if (last?.src === src) last.ids.push(i);
        else l.push({ mat, src, ids: [i] });
      }
    }
  }
  /** Rows of bars, wherever they ended up, as panes of one sheet: see street/thin.ts. */
  const panes: { r: Paling; id: number; tint: number[]; at: (x: number, y: number, z: number) => number[] }[] = [];
  for (const [key, list] of cells) {
    const far = key.startsWith("far");
    let nv = 0,
      ni = 0;
    for (const { src, ids } of list) {
      nv += src.geometry.attributes.position.count * ids.length;
      ni += src.geometry.index!.count * ids.length;
    }
    const pos = new Float32Array(nv * 3),
      nor = new Int8Array(nv * 4),
      uvs = new Float32Array(nv * 2),
      col = new Uint8Array(nv * 4),
      msk = new Uint8Array(nv * 4),
      at = new Float32Array(nv * 2),
      idx = new Uint32Array(ni);
    let v = 0,
      k = 0;
    for (const { src, ids } of list) {
      const a = src.geometry.attributes,
        n = a.position.count,
        I = src.geometry.index!.array,
        m = src.matrixWorld.elements,
        P = new Float32Array(n * 3),
        N = new Float32Array(n * 3),
        T = new Float32Array(n * 2),
        C = new Uint8Array(n * 4),
        K = new Uint8Array(n * 4);
      for (let i = 0; i < n; i++) {
        // parts are stored without rotation: only the scale and offset of the quantizer
        P[i * 3] = a.position.getX(i) * m[0] + m[12];
        P[i * 3 + 1] = a.position.getY(i) * m[5] + m[13];
        P[i * 3 + 2] = a.position.getZ(i) * m[10] + m[14];
        N[i * 3] = a.normal.getX(i);
        N[i * 3 + 1] = a.normal.getY(i);
        N[i * 3 + 2] = a.normal.getZ(i);
        T[i * 2] = a.uv.getX(i);
        T[i * 2 + 1] = a.uv.getY(i);
      }
      for (const [to, from] of [
        [C, a.color],
        [K, a._mask],
      ] as const)
        for (let i = 0; i < n; i++) {
          to[i * 4] = Math.round(from.getX(i) * 255);
          to[i * 4 + 1] = Math.round(from.getY(i) * 255);
          to[i * 4 + 2] = Math.round(from.getZ(i) * 255);
          to[i * 4 + 3] = Math.round(from.getW(i) * 255);
        }
      const found = far || src.geometry.index!.count > 60_000 || list[0].mat !== "prop" ? null : bars(P, N, I),
        thin = found?.slim,
        tint = (r: Paling) => {
          let best = 0,
            d = 1e9;
          for (let i = 0; i < n; i++) {
            const q = Math.hypot(P[i * 3] - r.x, P[i * 3 + 2] - r.z);
            if (thin![i].kind === 3 && q < d) {
              d = q;
              best = i;
            }
          }
          return [...C.subarray(best * 4, best * 4 + 4)];
        },
        tints = found?.palings.map(tint);
      for (const id of ids) {
        const o = id * W,
          x = floats[o],
          y = floats[o + 1],
          z = floats[o + 2],
          c = Math.cos(floats[o + 3]),
          s = Math.sin(floats[o + 3]),
          sx = floats[o + 4],
          sy = floats[o + 5],
          sz = floats[o + 6];
        found?.palings.forEach((r, i) =>
          panes.push({
            r,
            id,
            tint: tints![i],
            at: (px, py, pz) => [x + px * sx * c + pz * sz * s, y + py * sy, z - px * sx * s + pz * sz * c],
          }),
        );
        for (let i = 0; i < n; i++) {
          const px = P[i * 3] * sx,
            pz = P[i * 3 + 2] * sz,
            w = v + i;
          pos[w * 3] = x + px * c + pz * s;
          pos[w * 3 + 1] = y + P[i * 3 + 1] * sy;
          pos[w * 3 + 2] = z - px * s + pz * c;
          const nx = N[i * 3] / sx,
            ny = N[i * 3 + 1] / sy,
            nz = N[i * 3 + 2] / sz,
            r = 127 / (Math.hypot(nx, ny, nz) || 1);
          nor[w * 4] = (nx * c + nz * s) * r;
          nor[w * 4 + 1] = ny * r;
          nor[w * 4 + 2] = (nz * c - nx * s) * r;
          at[w * 2] = id;
          const t = thin?.[i];
          if (!t?.kind) {
            at[w * 2 + 1] = -1;
            continue;
          }
          const tx = t.x * sx,
            tz = t.z * sz;
          at[w * 2 + 1] = slim({ x: tx * c + tz * s, z: tz * c - tx * s, kind: t.kind });
        }
        uvs.set(T, v * 2);
        col.set(C, v * 4);
        msk.set(K, v * 4);
        for (let i = 0; i < I.length; i++) idx[k + i] = I[i] + v;
        k += I.length;
        v += n;
      }
    }
    const o = add(assemble(pos, nor, uvs, at, col, msk, idx), list[0].mat, `pieces:${key}`, !far);
    if (!far) small.push(o);
    if (key.startsWith("tiny")) minute.add(o);
    if (key.startsWith("skin")) o.castShadow = false;
  }
  if (panes.length) {
    const n = panes.length * 4,
      pos = new Float32Array(n * 3),
      nor = new Int8Array(n * 4),
      uvs = new Float32Array(n * 2),
      spot = new Float32Array(n * 2),
      col = new Uint8Array(n * 4),
      msk = new Uint8Array(n * 4),
      idx = new Uint32Array(panes.length * 6);
    panes.forEach(({ r, id, tint, at }, k) => {
      const a = at(r.x, r.lo, r.z),
        b = at(r.x + r.dx, r.lo, r.z + r.dz),
        step = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1,
        nx = (-(b[2] - a[2]) / step) * 127,
        nz = ((b[0] - a[0]) / step) * 127;
      [
        [-0.5, r.lo],
        [r.n - 0.5, r.lo],
        [r.n - 0.5, r.hi],
        [-0.5, r.hi],
      ].forEach(([u, y], c) => {
        const v = k * 4 + c;
        pos.set(at(r.x + r.dx * u, y, r.z + r.dz * u), v * 3);
        nor.set([nx, 0, nz], v * 4);
        uvs.set([u, y], v * 2);
        spot.set([id, -1], v * 2);
        col.set(tint, v * 4);
        msk.set([0, Math.min(255, (r.w / step) * 255), Math.min(255, (r.w / 0.05) * 255), 0], v * 4);
      });
      idx.set(
        [0, 1, 2, 0, 2, 3].map((i) => k * 4 + i),
        k * 6,
      );
    });
    add(assemble(pos, nor, uvs, spot, col, msk, idx), "net", "veil", false);
  }
  P.forEach((m) => m.geometry.dispose());
  return {
    root,
    light,
    farPines,
    covers: new Set(info.covers),
    probes,
    info,
    sky,
    glow(i, r, g, b) {
      px[slot(i)] = e5(r, g, b);
      pieces.needsUpdate = true;
    },
    wallLight(name, p = positionWorld, which = float(0)) {
      const names = [name].flat().filter((n) => info.walls?.[n]),
        S = names.flatMap((n) => info.walls![n]),
        A = uniformArray(S.map(({ map: [a, b], width }) => new Vector4(a[0], a[1], (b[0] - a[0]) / width, (b[1] - a[1]) / width))),
        B = uniformArray(
          S.map(
            ({ map: [a, , c], height, ground, slope }) =>
              new Vector4((c[0] - a[0]) / (height + 0.5), (c[1] - a[1]) / (height + 0.5), ground, slope),
          ),
        );
      let past = 0;
      const F = uniformArray(
          names.map((n) => {
            const f = info.walls![n][0];
            return new Vector4(f.o[0], f.o[2], f.u[0], f.u[2]);
          }),
        ),
        C = uniformArray(
          names.map((n) => {
            const l = info.walls![n],
              c = new Vector4(l[0].width, l.length, past, 0);
            past += l.length;
            return c;
          }),
        ),
        f = F.element(which.toInt()),
        c = C.element(which.toInt());
      const s = p.x.sub(f.x).mul(f.z).add(p.z.sub(f.y).mul(f.w)),
        k = clamp(floor(s.div(c.x)), 0, c.y.sub(1)),
        i = k.add(c.z).toInt(),
        a = A.element(i),
        b = B.element(i),
        u = clamp(s.sub(k.mul(c.x)), 0, c.x),
        v = p.y.sub(b.z).sub(b.w.mul(u)).add(0.5);
      return texture(lightmap, a.xy.add(a.zw.mul(u)).add(b.xy.mul(v))).rgb;
    },
    exposure(x, z, yaw) {
      let t = 0,
        n = 0;
      for (const d of yaw === undefined ? [0] : [0, 7, 15, 25]) {
        t += Math.log(Math.max(1e-3, probes.level(x + Math.sin(yaw ?? 0) * d, z + Math.cos(yaw ?? 0) * d)));
        n++;
      }
      const f = Math.exp((-t / n) * 0.5);
      return info.exposure * (info.night ? Math.min(1.15, Math.max(0.85, f)) : Math.min(1.8, Math.max(0.88, f)));
    },
    rooms(name, x0, z0, x1, z1) {
      const l: number[] = [];
      for (const g of info.instances.groups)
        if (name.test(g.name))
          for (let i = g.from; i < g.from + g.count; i++) {
            const x = floats[i * W],
              z = floats[i * W + 2];
            if (x > x0 && x < x1 && z > z0 && z < z1) l.push(i);
          }
      return l;
    },
    where: (i) => ({ x: floats[i * W], y: floats[i * W + 1], z: floats[i * W + 2], yaw: floats[i * W + 3] }),
    look(x, z, reach = ctx.light ? 60 : 200) {
      const away = (this as Level).behind?.filter(({ from: [x0, z0, x1, z1] }) => x > x0 && x < x1 && z > z0 && z < z1);
      for (const m of small) {
        const c = m.geometry.boundingSphere!,
          { x: X, z: Z } = c.center;
        m.visible =
          !away?.some(({ hide: [x0, z0, x1, z1] }) => X > x0 && X < x1 && Z > z0 && Z < z1) &&
          Math.hypot(c.center.x - x, c.center.z - z) - c.radius <
            (m.name.startsWith("pieces:skin")
              ? NEXT
              : minute.has(m)
                ? Math.min(reach, 70)
                : m.name.startsWith("pieces:hole")
                  ? 240
                  : m.name.startsWith("farbrail")
                    ? 34
                    : reach);
      }
      if (near.length) {
        const by = near.some((m) => {
          const c = m.geometry.boundingSphere!;
          return Math.hypot(c.center.x - x, c.center.z - z) - c.radius < PAST;
        });
        held &&= by;
        if (!held) {
          for (const m of near) m.visible = by;
          for (const m of past) m.visible = !by;
        }
      }
    },
    dispose() {
      gone = true;
      root.removeFromParent();
      root.traverse((o: any) => {
        o.geometry?.dispose();
      });
      made.forEach((m) => m.dispose());
      [lightmap, road, marks, sky, pieces, probes.map].forEach((t) => t?.dispose());
    },
  };
}
