// The Colosseum at night. Storeys of single bays, carved once and set along the ellipse, each with its own light:
// what its own lamp gives, what comes from the bays beside, above and below. Any arch can be lit by itself while you ride.
import {
  BufferAttribute,
  BufferGeometry,
  ClampToEdgeWrapping,
  Color,
  DataArrayTexture,
  DataTexture,
  DoubleSide,
  FileLoader,
  FloatType,
  Frustum,
  Group,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  Matrix4,
  Mesh,
  MirroredRepeatWrapping,
  MeshBasicNodeMaterial,
  MeshStandardNodeMaterial,
  NearestFilter,
  RGBAFormat,
  RedFormat,
  SRGBColorSpace,
  Sphere,
  Vector3,
  Vector4,
  type Camera,
  type Texture,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import type { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { pixel } from "../core/family.ts";
import { grain } from "../core/grain.ts";
import { StreetMaterial, type StreetKit } from "./materials.ts";
import { MIRRORED, STATIC } from "./sun.ts";

const {
  Fn,
  abs,
  attribute,
  cameraPosition,
  cameraViewMatrix,
  clamp,
  cos,
  cross,
  dFdx,
  dFdy,
  dot,
  float,
  floor,
  fract,
  fwidth,
  hash,
  int,
  ivec2,
  length,
  max,
  min,
  mix,
  mod,
  normalGeometry,
  normalize,
  positionGeometry,
  positionWorld,
  pow,
  round,
  select,
  sign,
  sin,
  smoothstep,
  sqrt,
  step,
  texture,
  textureLoad,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
} = TSL as any;
type N = any;

/** Two different nothings, or the shader would take them for one picture. */
const NOTHING = [pixel(0, 0, 0, 0), pixel(0, 0, 0, 0)];
/** The plan, the same numbers as tools/blender/colosseum/plan.py. `from` and `to` are what is left of the outer wall: they are turned
 *  towards the terrace (tools/layout/places/colosseo.mjs), or its end would hide the lower ring behind it. */
export const PLAN = { a: 94, b: 78, bays: 80, from: 12, to: 41, inset: 9.4, floors: [0, 10.6, 22.45, 34.05], top: 48.5 };
/** Height of the pavement round it. */
const STEP = 0.15;
const LAMPS: [number, number, number][] = [
  [0, 0.6, -3.5],
  [0, 1.15, -2.95],
  [0, 1.1, -2.9],
  [0, 0.2, 0.8],
];

/** Heights on the wall between which a writing lies: from the capitals of the first storey to the parapet of the second. */
export const BAND = { from: 8.3, to: 12.55 };

export interface Bay {
  i: number;
  x: number;
  z: number;
  nx: number;
  nz: number;
  yaw: number;
  /** Metres along the wall from bay 0. */ s: number;
  /** One over the radius of the wall here. */ bend: number;
  tall: boolean;
}
export interface ColosseumContext {
  ktx2: KTX2Loader;
  kit: StreetKit;
  camera: Camera;
  base?: string;
  /** Fewer triangles, for phones. */ light?: boolean;
  /** Height of the water that mirrors it, or null while the ground is dry. */ water?: () => number | null;
}
interface Info {
  names: string[];
  px: number;
  cols: number;
  rows: number;
  scale: number[];
  ground: { file: string; scale: number; bays: number; near: number; depth: number };
  pieces: Record<
    string,
    { count: number; lo: [number, number, number]; step: number; vertices: [number, number]; lods: [number, number, number][] }
  >;
}

/** Bays at equal steps along the wall, not at equal angles. */
class Ellipse {
  readonly length: number;
  private s: Float64Array;
  private n = 7200;
  /** Arc length as a sum of sines, for the shader. */ readonly wave: [number, number, number];
  constructor(
    readonly a = PLAN.a,
    readonly b = PLAN.b,
  ) {
    const { n } = this,
      s = (this.s = new Float64Array(n + 1));
    let px = a,
      pz = 0;
    for (let i = 1; i <= n; i++) {
      const t = (i / n) * Math.PI * 2,
        x = a * Math.cos(t),
        z = b * Math.sin(t);
      s[i] = s[i - 1] + Math.hypot(x - px, z - pz);
      px = x;
      pz = z;
    }
    this.length = s[n];
    const w = [2, 4, 6].map((k) => {
      let c = 0;
      for (let i = 0; i < n; i++) {
        const t = (i / n) * Math.PI * 2;
        c += (s[i] - (this.length * i) / n) * Math.sin(k * t);
      }
      return (2 * c) / n;
    });
    this.wave = w as [number, number, number];
  }
  at(arc: number) {
    const L = this.length,
      v = ((arc % L) + L) % L;
    let lo = 0,
      hi = this.n;
    while (hi - lo > 1) {
      const m = (lo + hi) >> 1;
      if (this.s[m] <= v) lo = m;
      else hi = m;
    }
    const t = ((lo + (v - this.s[lo]) / (this.s[hi] - this.s[lo])) / this.n) * Math.PI * 2,
      c = Math.cos(t),
      k = Math.sin(t),
      { a, b } = this,
      l = Math.hypot(c / a, k / b);
    return { x: a * c, z: b * k, nx: c / a / l, nz: k / b / l, bend: (a * b) / (a * a * k * k + b * b * c * c) ** 1.5 };
  }
}

let known: { E: Ellipse; W: number; bays: Bay[] } | null = null;
/** Where the bays stand: known before any stone is loaded. */
export function ring() {
  if (known) return known;
  const E = new Ellipse(),
    W = E.length / PLAN.bays;
  return (known = {
    E,
    W,
    bays: Array.from({ length: PLAN.bays }, (_, i) => {
      const p = E.at(i * W);
      return {
        i,
        x: p.x,
        z: p.z,
        nx: p.nx,
        nz: p.nz,
        yaw: Math.atan2(p.nx, p.nz),
        s: i * W,
        bend: p.bend,
        tall: i >= PLAN.from && i <= PLAN.to,
      };
    }),
  });
}
/** The bay in front of a point of the street. */
export const bayNear = (x: number, z: number) =>
  ring().bays.reduce((a, b) => ((b.x - x) ** 2 + (b.z - z) ** 2 < (a.x - x) ** 2 + (a.z - z) ** 2 ? b : a));

export interface Colosseum {
  root: Group;
  bays: Bay[];
  bayAt(i: number): Bay;
  /** The bay in front of a point of the street. */ bayNear(x: number, z: number): Bay;
  /** How lit an arch is, 0 to 1 (more is allowed). Storey 0 to 2, and 3 for the lamps that wash the attic. */ level(
    bay: number,
    storey: number,
    value: number,
  ): void;
  readonly levels: Float32Array;
  /** What it looks like before anything is lit, and how strong the lamps are. */ base: { value: number };
  lamp: { value: number };
  warm: { value: Color };
  /** The lamps of the ground storey, and what they throw on the street. */ cool: { value: Color };
  /** Irradiance the lit arches throw on the ground, for any material: add it to `lightMapNode`. */ groundLight: N;
  /** The same without its colour, at any point of the plan. */ pool(xz: N): N;
  /** Light of the whole wall from far away: on the ground, then towards +x and +z on what stands. Slow: for corners, not for pixels. */ facade(
    xz: N,
  ): N;
  knobs: Record<string, { value: number }>;
  /** Light of the arches at a point in the air: how much, and from where. Multiply by `warm` and `lamp`. */ shine(
    x: number,
    y: number,
    z: number,
    out: Vector3,
  ): Vector3;
  projector: {
    /** Writing thrown on the stone between the first and the second storey, centred on a bay, `width` in bays. */ set(
      slot: 0 | 1,
      tex: Texture | null,
      bay: number,
      width: number,
      value: number,
    ): void;
    /** `blur`: how many steps out of focus. */ value(slot: 0 | 1, value: number, blur?: number): void;
  };
  /** Triangles and draws asked for in the last frame. */ stats: { tris: number; draws: number; bays: number };
  update(dt: number): void;
  dispose(): void;
}

export async function loadColosseum(ctx: ColosseumContext): Promise<Colosseum> {
  const dir = `${ctx.base ?? "/assets/"}colosseum/`,
    info = (await new FileLoader().setResponseType("json").loadAsync(dir + "colosseum.json")) as unknown as Info,
    L = info.names.length,
    px = info.px;
  const grey = async (f: string) => {
    const b = await createImageBitmap(await (await fetch(dir + f)).blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" }),
      c = new OffscreenCanvas(b.width, b.height),
      g = c.getContext("2d", { willReadFrequently: true })!;
    g.drawImage(b, 0, 0);
    const d = g.getImageData(0, 0, b.width, b.height);
    b.close();
    c.width = 0;
    return d;
  };
  /** Eight sheets of light, four to a picture. Opened all together, and kept, they were three hundred megabytes: a phone closes the page for less.
   *  Two at a time, and nothing of them stays. */
  const layers = async (t: string) => {
    const d = new Uint8Array(px * px * 4 * L);
    for (let k = 0; k < 4; k++) {
      const s = await grey(`light_${t}${k}.webp`),
        W = s.width;
      for (let l = 0; l < L; l++) {
        const x0 = (l % info.cols) * px,
          y0 = Math.floor(l / info.cols) * px;
        for (let y = 0; y < px; y++)
          for (let x = 0, i = ((y0 + y) * W + x0) * 4, j = (l * px + y) * px * 4 + k; x < px; x++, i += 4, j += 4) d[j] = s.data[i];
      }
    }
    const o = new DataArrayTexture(d, px, px, L);
    o.format = RGBAFormat;
    o.minFilter = o.magFilter = LinearFilter;
    o.needsUpdate = true;
    return o;
  };
  const [packed, stoneC, stoneN, stains, sheetGround, lightA, lightB] = (await Promise.all([
    new FileLoader().setResponseType("arraybuffer").loadAsync(dir + "pieces.bin"),
    ctx.ktx2.loadAsync(dir + "stone_c.ktx2"),
    ctx.ktx2.loadAsync(dir + "stone_n.ktx2"),
    ctx.ktx2.loadAsync(dir + "stains.ktx2"),
    grey(info.ground.file),
    layers("a"),
    layers("b"),
  ])) as [ArrayBuffer, Texture, Texture, Texture, ImageData, DataArrayTexture, DataArrayTexture];
  await MeshoptDecoder.ready;
  stoneC.colorSpace = stains.colorSpace = SRGBColorSpace;
  stains.wrapS = MirroredRepeatWrapping;
  stains.wrapT = ClampToEdgeWrapping;
  stains.anisotropy = 8;
  for (const t of [stoneC, stoneN]) {
    t.wrapS = t.wrapT = ClampToEdgeWrapping;
    t.anisotropy = 8;
  }
  const g1 = new Uint8Array(sheetGround.width * sheetGround.height);
  for (let i = 0; i < g1.length; i++) g1[i] = sheetGround.data[i * 4];
  const fan = new DataTexture(g1, sheetGround.width, sheetGround.height, RedFormat);
  fan.minFilter = fan.magFilter = LinearFilter;
  fan.needsUpdate = true;
  const [travC, travN, macro] = await Promise.all([
    ctx.kit.load("travertine_c", true),
    ctx.kit.load("travertine_n"),
    ctx.kit.load("macro"),
  ]);

  // ---- the plan
  const { E, W, bays } = ring(),
    n = PLAN.bays;
  const wrap = (i: number) => ((Math.round(i) % n) + n) % n;
  interface Put {
    piece: string;
    bay: number;
    f: number;
    mirror?: boolean;
    inner?: boolean;
    brick?: number;
  }
  const puts: Put[] = [],
    pick = (i: number, k: number, of: number) => Math.floor((Math.abs(Math.sin((i + 1) * 12.9898 + k * 78.233) * 43758.5453) % 1) * of);
  const have = (p: string) => info.names.includes(p),
    put = (piece: string, bay: number, f: number, o: Partial<Put> = {}) => {
      if (have(piece)) puts.push({ piece, bay, f, ...o });
    };
  /** What the two architects added in brick has floodlights at its foot, aimed up along it: that is how one sees that it is brick. */
  const GRAZED = { brick: 2 };
  let last = ["", "", "", ""];
  const choose = (list: string[], i: number, f: number) => {
    let c = list[pick(i, f, list.length)];
    if (c === last[f]) c = list[(list.indexOf(c) + 1) % list.length];
    last[f] = c;
    return c;
  };
  // where the top has lost its cornice, as it stands today
  const broken = (i: number) => (i >= 21 && i <= 23) || (i >= 32 && i <= 38);
  for (let i = PLAN.from - 3; i <= PLAN.to; i++) {
    const brick = i < PLAN.from ? 1 : 0,
      m = (f: number) => pick(i, f + 9, 2) === 1,
      walled = i >= PLAN.to - 1;
    for (let f = 0; f < 3; f++)
      if (i - PLAN.from + 4 > f || !brick) {
        put(walled ? `s${f + 1}x` : choose([`s${f + 1}a`, `s${f + 1}b`, `s${f + 1}c`], i, f), i, f, {
          mirror: m(f),
          ...(walled ? GRAZED : { brick }),
        });
        if (!walled) put(`c${f + 1}`, i, f, { mirror: m(f + 4), brick });
      }
    if (!brick) {
      const b = broken(i),
        edge = b && !(broken(i - 1) && broken(i + 1)),
        high = i % 2 === 0;
      if (edge) put("a3", i, 3, { mirror: broken(i - 1) });
      else put(b ? "a4" : high ? "a1" : "a2", i, 3, { mirror: m(3) });
    }
  }
  // Valadier's end steps down in brick; Stern's is one plain spur
  put("w4", PLAN.from - 1, 3, GRAZED);
  put("w3", PLAN.from - 2, 2, GRAZED);
  put("w2", PLAN.from - 3, 1, GRAZED);
  put("w1", PLAN.from - 4, 0, GRAZED);
  put("spur", PLAN.to + 1, 0, { mirror: true, ...GRAZED });
  for (let i = PLAN.to; i < n + PLAN.from; i++) {
    put(choose(["i1a", "i1b"], i, 0), i, 0, { inner: true, mirror: pick(i, 21, 2) === 1 });
    put(choose(["i2a", "i2b", "i2c"], i, 1), i, 1, { inner: true, mirror: pick(i, 22, 2) === 1 });
    if (i % n < PLAN.from - 1 || i > PLAN.to + 1) {
      put("c1", i, 0, { inner: true });
      put("c2", i, 1, { inner: true });
    }
  }

  /** Carved stone is for the eye and for puddles: neither the paint of a scooter nor the shadow maps ask for it. */
  const mirrored = (o: Mesh) => {
    o.userData.unseen = true;
    o.layers.enable(MIRRORED);
  };

  // ---- pieces: positions are read back to metres once, the three levels of detail share them
  interface Draw {
    mesh: Mesh;
    ids: InstancedBufferAttribute;
    tris: number;
  }
  const pieces = new Map<string, { draws: Draw[]; r: number; mid: Vector3 }>(),
    root = new Group();
  root.name = "colosseum";

  const C = puts.length,
    place = new Float32Array(C * 3 * 4);
  puts.forEach((p, i) => {
    const b = bays[wrap(p.bay)],
      d = p.inner ? PLAN.inset : 0,
      k = b.bend / (1 - b.bend * d),
      hall = p.piece[0] === "c",
      /* the wedges at the two ends go a hand into the pillar they lean on: side by side they left a slit, and the lamps inside showed through it */ w =
        p.inner ? (W * (1 - b.bend * d)) / (hall ? W : 6) : p.piece[0] === "w" || p.piece === "spur" ? 1.03 : 1;
    place.set([b.x - b.nx * d, b.z - b.nz * d, b.yaw, k], i * 4);
    place.set([wrap(p.bay), p.f, (p.mirror ? -1 : 1) * w, info.names.indexOf(p.piece)], (C + i) * 4);
    place.set([p.brick ?? 0, p.inner ? 1 : 0, p.piece[0] === "a" ? 1 : 0, /^s.x$/.test(p.piece) ? 1 : 0], (C * 2 + i) * 4);
  });
  const places = new DataTexture(place, C, 3, RGBAFormat, FloatType);
  places.minFilter = places.magFilter = NearestFilter;
  places.needsUpdate = true;
  const levels = new Float32Array(n * 4),
    lit = new DataTexture(levels, n, 4, RedFormat, FloatType);
  lit.minFilter = lit.magFilter = NearestFilter;
  lit.needsUpdate = true;

  /** Every lamp has its age: from full to a little more than half, and the one next to it never the same. */
  const worn = (i: number, f: number) => 0.58 + 0.42 * ((i * 0.618034 + f * 0.37) % 1);

  // ---- shader
  const base = uniform(1),
    lamp = uniform(0.55),
    warm = uniform(new Color(1, 0.4, 0.022)),
    cool = uniform(new Color(1, 0.76, 0.51)),
    wash = uniform(new Color(1, 0.79, 0.54)),
    throws = uniform(6.5),
    fans = uniform(1.4),
    veil = uniform(5),
    row = uniform(2.4),
    rakes = uniform(0.55),
    /** Those lamps come on with the rest of the wall. */ awake = uniform(0),
    /** What the pale floor under the arches gets from vaults and pillars, even where no lamp looks at it. */ bounce = uniform(0.018),
    black = pixel(0, 0, 0, 0);
  const slots = NOTHING.map((nothing) => ({ tex: texture(nothing) as N, at: uniform(new Vector4(0, 1, 0, 0)) }));
  const lookup = (i: N, f: N) => textureLoad(lit, ivec2(int(mod(i.add(n * 2 + 0.5), n)), int(f.add(0.5)))).r,
    S = info.scale;
  const material = () => {
    const m: N = new MeshStandardNodeMaterial({ roughness: 0.94, metalness: 0, side: DoubleSide });
    m.name = "travertine";
    m.setupEnvironment = () => null;
    const id = int(attribute("iid", "float")),
      A = textureLoad(places, ivec2(id, 0)),
      B = textureLoad(places, ivec2(id, 1)),
      D = textureLoad(places, ivec2(id, 2)),
      mask = attribute("_mask", "vec4"),
      nor = attribute("normal", "vec4").xyz;
    // the earthquake of 1806 shook the last arches and Stern bricked them up as they stood: the keystone hangs a hand below its place
    const q0 = positionGeometry,
      mid0 = abs(q0.x),
      slid = smoothstep(0.42, 0.34, mid0)
        .mul(0.3)
        .add(smoothstep(1.08, 0.98, mid0).mul(0.13)),
      crown = smoothstep(5.9, 6.5, q0.y).mul(smoothstep(8.9, 8.2, q0.y)),
      p = vec3(q0.x.add(crown.mul(D.w).mul(q0.x.mul(0.05))), q0.y.sub(slid.mul(crown).mul(D.w)), q0.z);
    const storeyY = select(
      B.y.lessThan(0.5),
      PLAN.floors[0],
      select(B.y.lessThan(1.5), PLAN.floors[1], select(B.y.lessThan(2.5), PLAN.floors[2], PLAN.floors[3])),
    );
    const along = p.x.mul(B.z),
      ang = along.mul(A.w),
      r = float(1).div(A.w).add(p.z),
      lx = r.mul(sin(ang)),
      lz = r.mul(cos(ang)).sub(float(1).div(A.w)),
      c = cos(A.z),
      s = sin(A.z),
      turn = A.z.add(ang);
    const world = vec3(A.x.add(lx.mul(c)).add(lz.mul(s)), p.y.add(storeyY), A.y.sub(lx.mul(s)).add(lz.mul(c)));
    m.positionNode = Fn(() => {
      (TSL as any).positionPrevious.assign(world);
      return world;
    })();
    const f = B.y,
      i = B.x,
      side = sign(B.z),
      below = f.greaterThan(0.5).select(lookup(i, f.sub(1)), 0);
    // sixteen things can pass from the corners to the pixels, no more: the odd numbers travel as fourth passengers
    const Pw = varying(vec4(p, B.w), "cP"),
      Nw = varying(vec4(nor, below), "cN"),
      Tw = varying(vec4(cos(turn), sin(turn), side, length(world.sub(cameraPosition))), "cT"),
      P = Pw.xyz,
      Nl = Nw.xyz,
      T = Tw.xyz,
      layer = Pw.w,
      under = Nw.w,
      away = Tw.w,
      M = varying(mask, "cM"),
      kind = varying(vec4(D.x, D.y, D.z, B.y), "cK"),
      wall = varying(vec2(i.mul(W).sub(along), p.y.add(storeyY)), "cW");
    const out = varying(
      vec4(lookup(i, f), lookup(i.add(side), f), lookup(i.sub(side), f), f.lessThan(2.5).select(lookup(i, f.add(1)), 0)),
      "cO",
    );
    const q = uv(),
      lay = int(round(layer)),
      stone = texture(stoneC, q).depth(lay).rgb,
      bump = texture(stoneN, q).depth(lay).ra.mul(2).sub(1),
      near = smoothstep(46, 12, away).toVar();
    // unfolded pieces keep their own frame, in the space they were carved in
    const N0 = normalize(Nl).toVar(),
      frame = (g: N, xy: N, base: N) => {
        const d1 = dFdx(P),
          d2 = dFdy(P),
          a = cross(d2, base),
          b = cross(base, d1),
          u = dFdx(g),
          v = dFdy(g),
          e = sign(dot(base, cross(d1, d2))),
          t = a.mul(u.x).add(b.mul(v.x)).mul(e),
          w = a.mul(u.y).add(b.mul(v.y)).mul(e);
        return t
          .div(max(length(t), 1e-9))
          .mul(xy.x)
          .add(w.div(max(length(w), 1e-9)).mul(xy.y));
      };
    const z0 = sqrt(max(dot(bump, bump).oneMinus(), 0.05)),
      N1 = normalize(N0.mul(z0).add(frame(q, bump, N0))).toVar();
    // travertine close by: the real thing, one and a half metres of it, laid on whichever face this is
    const an = abs(N0),
      lying = step(0.7, an.y),
      across = step(an.z, an.x).mul(lying.oneMinus()),
      t = mix(mix(vec2(wall.x, P.y), vec2(P.z, P.y), across), vec2(wall.x, P.z), lying)
        .div(1.6)
        .toVar(),
      tc = texture(travC, vec2(t.x, t.y.negate())).toVar(),
      tn = texture(travN, vec2(t.x, t.y.negate())).ra.mul(2).sub(1),
      fine = tc.rgb.div(vec3(0.7411, 0.601, 0.4146));
    const big = texture(macro, wall.mul(vec2(0.017, 0.023))).toVar(),
      mid = texture(macro, wall.mul(vec2(0.11, 0.09))).toVar(),
      run = texture(macro, wall.mul(vec2(0.31, 0.045))).g,
      added = step(1.5, kind.x).toVar(),
      wedge = kind.x.mul(added.oneMinus()),
      brick = max(M.x, wedge).toVar();
    // bricks: courses of six and a half centimetres, until they are too far to tell
    const by = vec2(mix(wall.x, P.z, across), P.y).div(vec2(0.28, 0.066)),
      course = floor(by.y),
      bx = by.x.add(mod(course, 2).mul(0.5)),
      fr = vec2(fract(bx), fract(by.y)),
      patch = smoothstep(0.52, 0.6, texture(macro, wall.mul(vec2(0.23, 0.31)).add(0.41)).b.add(mid.g.sub(0.5).mul(0.3))).toVar(),
      wob = texture(macro, wall.mul(vec2(0.35, 0.6))).g,
      far = smoothstep(0.42, 0.1, fwidth(by.y)),
      gap = max(smoothstep(0.09, 0.02, min(fr.x, fr.x.oneMinus()).mul(4)), smoothstep(0.2, 0.06, min(fr.y, fr.y.oneMinus()))).mul(far),
      one = mix(0.5, hash(floor(bx).add(course.mul(57)).add(4000)), far);
    let col: N = stone.mul(mix(vec3(1), fine.mul(mix(vec3(1), vec3(0.96, 1, 1.08), 0.6)), near.mul(0.5).add(0.15)));
    // travertine is full of small holes that lie along its beds; without them it looks like silk
    const pits = (w: number, h: number, seed: number) => {
      const g = vec2(t.x.mul(1.6 / w), t.y.mul(1.6 / h).add(mid.g.mul(3))),
        c = abs(floor(g)),
        a = hash(c.x.add(c.y.mul(311)).add(seed + 9000)).toVar(),
        d = fract(a.mul(17.3)),
        at = fract(g).sub(vec2(a.mul(0.4).add(0.3), d.mul(0.3).add(0.35))),
        size = fract(a.mul(5.7)).mul(0.2).add(0.1),
        seen = smoothstep(0.6, 0.2, fwidth(g.y));
      return smoothstep(size, size.mul(0.45), length(at))
        .mul(step(0.62, fract(a.mul(41.9))))
        .mul(seen);
    };
    col = col.mul(
      max(pits(0.13, 0.034, 0), pits(0.05, 0.015, 77).mul(0.8))
        .mul(brick.oneMinus())
        .mul(-0.4)
        .add(1),
    );
    col = col
      .mul(big.r.sub(0.5).mul(1.1).add(1))
      .mul(mid.r.sub(0.5).mul(0.42).add(1))
      .mul(mix(vec3(1.06, 1, 0.9), vec3(0.9, 0.95, 1), smoothstep(0.35, 0.65, big.b)))
      .mul(
        smoothstep(0.55, 0.85, run.mul(0.6).add(big.g.mul(0.4)))
          .mul(smoothstep(-1.2, -0.3, P.z))
          .mul(0.16)
          .oneMinus(),
      );
    // nine real bays of dirt, read from a scan of the real wall and laid on the same mouldings; the inner ring has only clouds
    const real = texture(stains, vec2(wall.x.div(W).add(0.5).div(9).negate(), float(1).sub(wall.y.div(PLAN.top)))).rgb.mul(2.2),
      broad = texture(stains, vec2(wall.x.div(W).add(0.5).div(9).negate(), float(1).sub(wall.y.div(PLAN.top))))
        .level(4)
        .rgb.mul(2.2);
    col = col.mul(
      mix(mix(vec3(1), mix(real, broad, step(PLAN.floors[3], wall.y)), 0.85), vec3(1), max(kind.y, smoothstep(-0.9, -2.2, P.z))),
    );
    const clay = mix(vec3(0.27, 0.165, 0.1), vec3(0.5, 0.37, 0.24), one)
        .mul(mix(float(1), mix(float(0.66), float(0.84), wob), gap))
        .mul(mix(vec3(1), vec3(1.16, 1.06, 0.92), patch))
        .mul(
          smoothstep(0.55, 0.4, abs(mod(P.y, 1.32).sub(0.66)))
            .mul(-0.3)
            .add(1)
            .mul(1.12),
        )
        .mul(mid.r.mul(0.5).add(0.72)),
      lum = dot(stone, vec3(0.2126, 0.7152, 0.0722)),
      lift = hash(
        floor(wall.y.div(1.35).add(mid.b.mul(0.5)))
          .add(floor(wall.x.div(3.1)).mul(31))
          .add(700),
      ),
      age = mix(0.72, 1.22, lift)
        .mul(
          smoothstep(0.42, 0.72, texture(macro, wall.mul(vec2(0.19, 0.021))).r)
            .mul(-0.42)
            .add(1),
        )
        .mul(
          texture(macro, wall.mul(vec2(0.9, 1.7)))
            .g.sub(0.5)
            .mul(0.55)
            .add(1),
        ),
      hole = vec2(wall.x.div(1.55).add(hash(floor(wall.y.div(1.35)).add(300)).mul(0.35)), wall.y.div(1.35)),
      which = hash(floor(hole.x).add(floor(hole.y).mul(83)).add(1200)),
      putlog = smoothstep(
        0.1,
        0.065,
        max(abs(fract(hole.x).sub(which.mul(0.3).add(0.35)).mul(1.55)), abs(fract(hole.y).sub(0.5).mul(1.35))),
      )
        .mul(step(0.55, which))
        .mul(0.6);
    col = mix(
      col,
      clay
        .mul(age)
        .mul(putlog.oneMinus())
        .mul(mix(lum.div(0.19), lum.div(0.3), wedge))
        .mul(big.r.mul(0.6).add(0.7)),
      brick.mul(0.9),
    );
    m.colorNode = vec4(clamp(col, 0.012, 0.8), 1);
    const N2 = normalize(
      N1.add(frame(t, tn.mul(mix(0.42, 0.25, brick)), N0).mul(near)).add(
        vec3(0, sin(by.y.mul(6.2832)).mul(added.mul(0.16).add(0.07)).mul(brick).mul(far).mul(near), 0),
      ),
    ).toVar();
    const nx = N2.x.mul(T.z),
      nw = vec3(nx.mul(T.x).add(N2.z.mul(T.y)), N2.y, N2.z.mul(T.x).sub(nx.mul(T.y)));
    m.normalNode = normalize(cameraViewMatrix.mul(vec4(nw, 0)).xyz);
    // light was baked on the smooth stone; every lamp has one place, so its relief can be added back
    const fk = kind.w,
      L0 = select(
        fk.lessThan(0.5),
        vec3(...LAMPS[0]),
        select(fk.lessThan(1.5), vec3(...LAMPS[1]), select(fk.lessThan(2.5), vec3(...LAMPS[2]), vec3(...LAMPS[3]))),
      );
    const relief = (at: N) => {
      const d = normalize(at.sub(P)),
        g = dot(N0, d),
        h = dot(N2, d);
      return mix(1, clamp(h.div(max(g, 0.14)), 0.12, 2.1), smoothstep(0, 0.22, g).mul(0.9));
    };
    const la = texture(lightA, q).depth(lay),
      lb = texture(lightB, q).depth(lay),
      a2 = la.mul(la).toVar(),
      b2 = lb.mul(lb).toVar();
    // a lamp on the floor of a corridor: more fall-off than five bounces of a baker leave. The same curve for every lamp, or two pieces that overlap would disagree on the same stone
    const shy = (v: N) => v.mul(mix(clamp(pow(v.div(1.3), 0.45), 0.3, 1.25), 1, step(2.5, fk))),
      attic = step(2.5, fk).toVar(),
      // what washes the attic is a row of narrow lamps, not a ribbon: each opens like a fan and they only meet far up
      ray = (dx: number) => {
        const x = P.x.add(dx).div(P.y.max(0).mul(0.3).add(0.75));
        return mix(1, x.mul(x).negate().exp().mul(1.25).add(0.05), attic);
      },
      lamps = shy(a2.x.mul(S[0]).toVar())
        .mul(out.x)
        .mul(relief(L0))
        .mul(ray(0))
        .add(
          shy(a2.y.mul(S[1]).toVar())
            .mul(out.y)
            .mul(relief(L0.sub(vec3(W, 0, 0))))
            .mul(ray(W)),
        )
        .add(
          shy(a2.z.mul(S[2]).toVar())
            .mul(out.z)
            .mul(relief(L0.add(vec3(W, 0, 0))))
            .mul(ray(-W)),
        )
        .add(a2.w.mul(S[3]).mul(out.w))
        .add(b2.w.mul(S[7]).mul(under))
        // where a lit corridor turns its back to every lamp the stone still gets what the other stones give back: a black cut in a wall full of light looks like a hole in the drawing
        .add(
          smoothstep(-0.9, -2.6, P.z)
            .mul(max(out.x, max(out.y, out.z)))
            .mul(attic.oneMinus())
            .mul(0.075),
        );
    const day = normalize(vec3(0.25, 0.3, 1)),
      open = mix(1, clamp(dot(N2, day).div(max(dot(N0, day), 0.2)), 0.25, 1.9), smoothstep(0, 0.3, dot(N0, day)).mul(0.8)),
      city = b2.xyz
        .mul(vec3(S[4], S[5], S[6]))
        .mul(vec3(0.62, 0.72, 0.92))
        .mul(open);
    // a cornice that stands out a metre would tear the letters for whoever comes from the side. So every point of the
    // stone shows what lies behind it on the flat wall, seen from the eye: the writing is whole from any place of the street
    let beam: N = vec3(0);
    const see = (cameraPosition as N).sub(positionWorld),
      ahead = max(see.x.mul(T.y).add(see.z.mul(T.x)), 1.5),
      slip = P.z.div(ahead),
      flat = vec2(wall.x.add(see.x.mul(T.x).sub(see.z.mul(T.y)).mul(slip)), wall.y.sub(see.y.mul(slip))),
      falls = clamp(dot(N2, normalize(vec3(0, -0.5, 1))), 0, 1)
        .mul(0.5)
        .add(0.5)
        .mul(smoothstep(-0.6, -0.2, P.z))
        .mul(kind.y.oneMinus());
    for (const { tex, at } of slots) {
      const w = at as N,
        u = vec2(w.x.sub(flat.x).div(w.y).add(0.5), flat.y.sub(BAND.from).div(BAND.to - BAND.from)),
        inside = smoothstep(0, 0.01, u.x)
          .mul(smoothstep(1, 0.99, u.x))
          .mul(step(0.001, u.y))
          .mul(step(u.y, 0.999)),
        smp = tex.sample(u).bias(w.w);
      beam = beam.add(smp.rgb.mul(smp.a).mul(inside).mul(w.z));
    }
    // the flank of a pedestal looks along the wall and would take no light: a black cut through a letter. It gets half, as if the lamp stood by the eye.
    // Dark crust would eat the letters too: the light of the projector is strong enough to show the stone under it
    m.emissiveNode = beam.mul(falls).mul(mix(col, vec3(0.3, 0.255, 0.19), 0.42));
    // a row of small floodlights lies on the cornice under the second and the third storey and skims the parapet. Where a name is being thrown they are off: whoever put them there knows his trade
    // They hang on a wire of their own and know nothing of the arches below: numbered along the whole wall, no two alike, one in eight dead. Counted bay by bay they ended on a ruled line at every pillar
    const GAP = W / 4,
      LAST = n * 4,
      high = P.y.max(0),
      nth = round(wall.x.div(GAP));
    let skim: N = float(0),
      dark: N = float(1);
    for (const { at } of slots) {
      const w = at as N;
      dark = dark.mul(
        smoothstep(0.62, 0.5, abs(w.x.sub(wall.x)).div(w.y))
          .mul(w.z.mul(12).clamp(0, 1))
          .oneMinus(),
      );
    }
    for (const k of [-1, 0, 1]) {
      const at = nth.add(k),
        id = mod(at.add(LAST * 2), LAST)
          .add(fk.mul(401))
          .add(2000),
        h = hash(id).toVar(),
        x = wall.x.sub(at.add(fract(h.mul(37.7)).sub(0.5).mul(0.3)).mul(GAP)),
        wide = high.mul(0.36).add(0.3);
      skim = skim.add(
        x
          .div(wide)
          .pow(2)
          .negate()
          .exp()
          .mul(step(0.125, h))
          .mul(fract(h.mul(91.3)).mul(0.6).add(0.7))
          .div(wide),
      );
    }
    // the wire wakes up with the wall, but over two bays, never at a pillar: a bay without its arch still has its cornice
    const seat = wall.x.div(W).toVar(),
      first = floor(seat),
      run_ = seat.sub(first),
      knot = (d: N) => {
        const t = d.abs();
        return select(
          t.lessThan(1),
          t
            .mul(t)
            .mul(t.mul(0.5).sub(1))
            .add(2 / 3),
          float(2).sub(t).max(0).pow(3).div(6),
        );
      };
    const wire = float(1).sub(
      [-1, 0, 1, 2]
        .reduce((a: N, k) => a.add(lookup(first.add(k), fk).mul(knot(run_.sub(k)))), float(0))
        .mul(-3.2)
        .exp(),
    );
    const ledge = skim
      .mul(relief(vec3(P.x, 0.02, P.z.add(0.55))))
      .mul(smoothstep(-0.12, 0.1, P.y))
      .mul(high.mul(-1.05).exp())
      .mul(smoothstep(-0.75, -0.45, P.z))
      .mul(step(0.5, fk).mul(step(fk, 2.5)))
      .mul(kind.y.oneMinus())
      .mul(brick.oneMinus())
      .mul(wire)
      .mul(dark)
      .mul(row)
      .toVar();
    // along what was added later the lamps stand on the ground, three metres out, and shine straight up: every course that sticks out by a finger has its own shade
    const LANE = 2.6,
      foot = wall.y.max(0).toVar(),
      lane = round(wall.x.div(LANE)),
      way = (k: number) => wall.x.sub(lane.add(k).mul(LANE)).div(foot.mul(0.16).add(0.9)),
      beams = way(0).pow(2).negate().exp().add(way(1).pow(2).negate().exp()).add(way(-1).pow(2).negate().exp()),
      up = normalize(vec3(sign(N0.x).mul(across).mul(0.4), mix(1, 0.5, across), mix(0.42, 0.2, across))),
      rake = clamp(dot(N2, up).div(max(dot(N0, up), 0.2)), 0.15, 2.2),
      graze = added
        .mul(beams.mul(0.62).add(0.2))
        .mul(rake)
        .mul(foot.mul(-0.085).exp())
        .mul(smoothstep(-0.2, 1.4, wall.y))
        .mul(smoothstep(-0.35, 0.25, dot(N0, up)))
        .mul(smoothstep(-1.5, -0.3, P.z).max(across))
        .mul(awake)
        .mul(rakes)
        .toVar();
    // no two lamps are of the same age: some have gone pale, some red. Those on the ground are newer and colder
    const age2 = hash(
        kind.w
          .mul(97)
          .add(round(wall.x.div(W)))
          .add(40),
      ),
      hue = mix(
        mix(vec3(warm), mix(vec3(1, 0.36, 0.028), vec3(1, 0.56, 0.13), age2), 0.45),
        vec3(cool).mul(mix(vec3(1, 0.88, 0.72), vec3(1, 1.05, 1.16), age2)),
        step(fk, 0.5),
      );
    const spill = mix(
      hue.mul(mix(mix(vec3(1, 0.88, 0.74), vec3(1, 0.74, 0.5), step(0.5, fk)), vec3(1), smoothstep(0.05, 1.6, lamps))),
      vec3(wash),
      step(2.5, fk),
    );
    m.lightMapNode = spill
      .mul(lamps)
      .mul(lamp)
      .add(vec3(wash).mul(ledge.add(graze)).mul(lamp))
      .add(city.mul(base))
      .mul(Math.PI);
    m.roughnessNode = mix(float(0.93), tc.a.mul(-0.12).add(0.95), near);
    return m;
  };

  /** Distance from the wall and place along it, in bays, of a point on the ground. */
  const toWall = Fn(([w]: N[]) => {
    const { a, b } = PLAN,
      k = a * a - b * b,
      q = abs(w).toVar(),
      t = vec2(0.7071).toVar();
    for (let i = 0; i < 3; i++) {
      const e = vec2(t.x.pow(3).mul(k / a), t.y.pow(3).mul(-k / b)).toVar(),
        r = vec2(t.x.mul(a), t.y.mul(b)).sub(e),
        v = q.sub(e).toVar();
      t.assign(
        clamp(
          v
            .mul(length(r).div(max(length(v), 1e-4)))
            .add(e)
            .div(vec2(a, b)),
          0,
          1,
        ),
      );
      t.assign(normalize(t));
    }
    const near = vec2(t.x.mul(a), t.y.mul(b)),
      side = vec2(t.x.div(a), t.y.div(b)),
      d = dot(q.sub(near), normalize(side)),
      v = t.mul(vec2(select(w.x.lessThan(0), -1, 1), select(w.y.lessThan(0), -1, 1))),
      an = (TSL as any).atan(v.y, v.x),
      pos = an.lessThan(0).select(an.add(Math.PI * 2), an);
    return vec2(
      pos
        .mul(E.length / (Math.PI * 2))
        .add(sin(an.mul(2)).mul(E.wave[0]))
        .add(sin(an.mul(4)).mul(E.wave[1]))
        .add(sin(an.mul(6)).mul(E.wave[2]))
        .div(W),
      d,
    );
  });
  const walled = puts.filter((p) => p.piece === "s1x").map((p) => wrap(p.bay));
  /** How far behind the gate the floodlight of the ground storey stands, how wide its arch is, and where on the pavement its light ends. */
  const BACK = 18,
    HALF = 1.95,
    REACH = 22;
  const G = info.ground,
    thrown = Fn(([w]: N[]) => {
      const p = toWall(w).toVar(),
        i0 = round(p.x),
        sum = float(0).toVar();
      for (let k = -3; k <= 3; k++) {
        // each lamp from where it stands: further in where only the inner ring is left, nowhere where the arch is bricked up
        const i = i0.add(k),
          at = mod(i.add(n * 2), n),
          low = step(PLAN.to + 0.5, at).add(step(at, PLAN.from - 3.5)),
          y = p.y.add(low.mul(PLAN.inset)),
          v = clamp(y.sub(G.near).div(G.depth), 0.002, 0.998),
          shut = walled.reduce((a: N, w) => a.mul(step(0.5, abs(at.sub(w)))), float(1)),
          u = p.x.sub(i).div(G.bays).add(0.5),
          s = texture(fan, vec2(clamp(u, 0, 1), v)).level(0).r,
          // the gate stands between the lamp and the street: its bars open like a fan, and go soft as they get far
          gx = p.x
            .sub(i)
            .mul(W)
            .mul(1.55)
            .div(max(y.add(3.5), 1.6)),
          bars = cos(gx.mul((Math.PI * 2) / 0.145))
            .mul(smoothstep(6.2, 0.5, y))
            .mul(smoothstep(2.15, 1.9, abs(gx)))
            .mul(low.oneMinus())
            .mul(0.3)
            .add(1);
        const on = lookup(i, float(0)).mul(shut).toVar(),
          old = s
            .mul(s)
            .mul(smoothstep(0.99, 0.8, v))
            .mul(step(0, u))
            .mul(step(u, 1)),
          // the arch cuts the light of its lamp like a window: a fan that opens as it goes, and between one and the next the shadow of the pillar, sharp at its foot and lost ten metres out
          x = abs(p.x.sub(i).mul(W)),
          q = y.max(0),
          side = q.add(BACK).div(BACK).mul(HALF),
          blur = q
            .mul(0.055)
            .add(0.08)
            .add(low.mul(q.mul(0.12).add(0.35))),
          fan_ = smoothstep(side.add(blur), side.sub(blur), x)
            .mul(smoothstep(REACH, 6, length(vec2(x.mul(0.9), q))).pow(2.1))
            .mul(smoothstep(5.6, 7.6, y).mul(1.6).add(0.19))
            .mul(smoothstep(-1.2, 0.4, y)); // it is aimed at the cobbles, which are black and wet, and only brushes the pale slabs
        sum.addAssign(
          old
            .mul(0.075)
            .add(fan_.mul(fans))
            .mul(bars)
            .mul(on)
            .mul(
              /* where only the inner ring is left nothing stands between the lamps and the square, and they were turned down */ low
                .mul(-0.72)
                .add(1),
            ),
        );
      }
      // and where it is strongest the stone is still to be seen: no film holds a lamp and the ground under it
      const e = sum.mul(G.scale).toVar();
      return e.div(e.mul(0.13).add(1));
    });
  const pool = (xz: N): N => thrown(xz).mul(lamp).mul(throws).mul(Math.PI),
    groundLight = vec3(cool).mul(pool((positionWorld as N).xz));
  // the same light for whoever stands in the air: every lit arch is a window, as strong as the ground in front of it says
  const stand = (TSL as any).uniformArray(
    bays.map((b) => {
      const d = b.tall ? 0 : PLAN.inset;
      return new Vector4(b.x - b.nx * d, b.z - b.nz * d, b.nx, b.nz);
    }),
  );
  const HOLE = 27,
    from = (b: Bay, f: number, x: number, y: number, z: number, out: Vector3, k: number) => {
      const dx = b.x - b.nx * 0.8 - x,
        dy = PLAN.floors[f] + 3.4 - y,
        dz = b.z - b.nz * 0.8 - z,
        d2 = dx * dx + dy * dy + dz * dz,
        d = Math.sqrt(d2),
        face = -(dx * b.nx + dz * b.nz) / d;
      if (face > 0) out.add(TO.set(dx, dy, dz).multiplyScalar((k * HOLE * face) / ((d2 + HOLE / 3) * d)));
    },
    TO = new Vector3();
  const strength = (() => {
    const out = 9,
      b = bays[20],
      v = new Vector3(),
      W1 = sheetGround.width,
      H1 = sheetGround.height;
    let t = 0;
    for (let k = -3; k <= 3; k++) {
      const u = k / G.bays + 0.5;
      if (u >= 0 && u <= 1)
        t += (g1[Math.min(H1 - 1, Math.round(((out - G.near) / G.depth) * H1)) * W1 + Math.min(W1 - 1, Math.round(u * W1))] / 255) ** 2;
      from(bays[wrap(20 + k)], 0, b.x + b.nx * out, 0, b.z + b.nz * out, v, 1);
    }
    return (t * G.scale * throws.value * Math.PI) / v.y;
  })();

  // further out nobody sees single arches any more, only a wall of light: how much lies on the ground, and how much comes from which side, for whatever stands and faces it
  const facade = Fn(([xz]: N[]) => {
    const w = xz.toVar(),
      i0 = round(toWall(w).x).toVar(),
      sum = vec3(0).toVar();
    for (let k = -10; k <= 10; k++)
      for (let f = 0; f < 3; f++) {
        const i = mod(i0.add(k + n * 2), n).toVar(),
          b = stand.element(int(i.add(0.5))),
          d = b.xy.sub(w),
          high = PLAN.floors[f] + 3.4,
          d2 = dot(d, d).add(high * high),
          face = dot(d, b.zw).negate().div(sqrt(d2)).max(0),
          e = lookup(i, float(f))
            .mul(f === 2 ? step(PLAN.from - 0.5, i).mul(step(i, PLAN.to + 0.5)) : 1)
            .mul(face)
            .mul(HOLE)
            .div(d2.add(HOLE / 3).mul(sqrt(d2)));
        sum.addAssign(vec3(f ? high * 0.4 : 0, d).mul(e));
      }
    return sum.mul(strength).mul(lamp).mul(veil);
  });

  // ---- travertine at its feet: six metres of worn slabs, one step above the cobbles
  const apron = (() => {
    const out: number[] = [-9, -5, -2.4, 0, 1, 2.2, 3.6, 5, 5.93, 5.985, 6, 6],
      up = out.map((_, j) => (j < 9 ? STEP : j < 10 ? STEP - 0.012 : j < 11 ? STEP - 0.05 : -0.1)),
      rise = out.map((_, j) => (j < 8 ? 0 : j < 9 ? 0.25 : j < 10 ? 0.8 : 1)),
      q = n * 4,
      pos = new Float32Array((q + 1) * out.length * 3),
      nor = new Float32Array(pos.length),
      idx: number[] = [];
    for (let i = 0; i <= q; i++) {
      const e = E.at((i / q) * E.length);
      out.forEach((d, j) => {
        const k = (i * out.length + j) * 3;
        pos.set([e.x + e.nx * d, up[j], e.z + e.nz * d], k);
        nor.set([e.nx * rise[j], 1 - rise[j], e.nz * rise[j]], k);
        if (i < q && j < out.length - 1) {
          const a = i * out.length + j,
            b = a + out.length;
          idx.push(a, b, a + 1, b, b + 1, a + 1);
        }
      });
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(pos, 3));
    g.setAttribute("normal", new BufferAttribute(nor, 3));
    g.setIndex(idx);
    const m: N = new StreetMaterial();
    m.name = "apron";
    m.metalness = 0;
    const w = positionWorld as N,
      p = toWall(w.xz).toVar(),
      sx = p.x.mul(W),
      rowY = p.y.div(1.18),
      row = floor(rowY),
      bx = sx.div(1.9).add(fract(row.mul(0.37))),
      fr = vec2(fract(bx).mul(1.9), fract(rowY).mul(1.18)),
      joint = min(min(fr.x, float(1.9).sub(fr.x)), min(fr.y, float(1.18).sub(fr.y))),
      seed = hash(floor(bx).add(row.mul(91)).add(900));
    const c = texture(travC, vec2(sx, p.y).div(1.6).add(seed.mul(3))),
      nn = texture(travN, vec2(sx, p.y).div(1.6).add(seed.mul(3)))
        .ra.mul(2)
        .sub(1),
      a = texture(macro, w.xz.mul(0.07)),
      b = texture(macro, w.xz.mul(0.45)),
      edge = smoothstep(0.035, 0.006, joint.add(b.r.sub(0.5).mul(0.03))),
      dirt = smoothstep(0.3, 0.85, a.r.mul(0.7).add(b.r.mul(0.35)));
    m.colorNode = vec4(
      c.rgb
        .mul(vec3(0.52, 0.56, 0.66))
        .mul(seed.mul(0.34).add(0.78))
        .mul(dirt.mul(-0.5).add(1))
        .mul(edge.mul(-0.7).add(1)),
      1,
    );
    const damp = smoothstep(0.05, 0.85, (ctx.kit.wet as N).mul(1.3).sub(a.g.mul(0.5)));
    m.colorNode = vec4(m.colorNode.rgb.mul(mix(1, 0.55, damp)), 1);
    m.roughnessNode = mix(
      clamp(c.a.mul(-0.2).add(0.72).add(edge.mul(0.2)), 0.3, 1),
      float(0.16).add(b.r.mul(0.16)).add(edge.mul(0.3)),
      damp,
    );
    const nw = normalize(vec3(nn.x.mul(0.5).add(b.r.sub(0.5).mul(0.05)), 1, nn.y.mul(0.5).add(b.g.sub(0.5).mul(0.05))));
    const lip = varying(normalGeometry as N),
      front = smoothstep(0.02, 0.6, lip.y.oneMinus());
    m.normalNode = normalize(cameraViewMatrix.mul(vec4(mix(nw, normalize(lip.add(nn.x.mul(0.2))), front), 0)).xyz);
    const lamps = groundLight.mul(front.mul(-0.75).add(1)).toVar();
    m.lampNode = lamps;
    m.lightMapNode = lamps.add(
      vec3(0.074, 0.056, 0.047)
        .mul(base)
        .mul(smoothstep(-1, 4, p.y).mul(0.7).add(0.3))
        .add(
          vec3(cool)
            .mul(bounce)
            .mul(smoothstep(2.5, -4, p.y).mul(0.75).add(0.25)),
        )
        .mul(Math.PI),
    );
    m.openNode = smoothstep(-1.5, 5, p.y).mul(0.8).add(0.1);
    const o = new Mesh(g, m);
    o.name = "apron";
    o.receiveShadow = true;
    return o;
  })();
  root.add(apron);

  // what the paint of a scooter sees of it: a dark wall with lights in it, two triangles a bay
  const ghost = (() => {
    const pos: number[] = [],
      at: number[] = [],
      idx: number[] = [];
    for (let i = 0; i < n; i++) {
      const tall = bays[i].tall,
        o = pos.length / 3;
      for (const e of [i - 0.5, i + 0.5]) {
        const p = E.at(e * W),
          d = tall ? 0 : PLAN.inset;
        for (const y of [0, tall ? PLAN.top : 23]) {
          pos.push(p.x - p.nx * d, y, p.z - p.nz * d);
          at.push(e, y);
        }
      }
      idx.push(o, o + 1, o + 2, o + 2, o + 1, o + 3);
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
    g.setAttribute("uv", new BufferAttribute(new Float32Array(at), 2));
    g.setIndex(idx);
    const m: N = new MeshBasicNodeMaterial();
    m.name = "ghost";
    m.side = DoubleSide;
    m.colorNode = Fn(() => {
      const p = uv(),
        i = round(p.x),
        x = p.x.sub(i).mul(W),
        f = step(PLAN.floors[1], p.y).add(step(PLAN.floors[2], p.y)).toVar(),
        y = p.y.sub(mix(mix(0, PLAN.floors[1], f.min(1)), PLAN.floors[2], step(1.5, f))).toVar(),
        high = step(PLAN.floors[3], p.y),
        hole = smoothstep(2.4, 2, length(vec2(x, max(y.sub(4.6), 0)))).mul(high.oneMinus()),
        on = lookup(i, f).toVar(),
        over = lookup(i, float(3));
      return vec3(0.004, 0.0045, 0.006)
        .mul(base)
        .add(vec3(warm).mul(on).mul(lamp).mul(hole.mul(0.75).add(0.03)))
        .add(
          vec3(wash)
            .mul(over)
            .mul(lamp)
            .mul(high)
            .mul(smoothstep(14, 0, y.sub(11.6)))
            .mul(0.12),
        );
    })();
    const o = new Mesh(g, m);
    o.name = "ghost";
    o.userData.unseen = true;
    o.layers.set(STATIC);
    return o;
  })();
  root.add(ghost);

  // ---- iron gates in the arches of the ground storey. A bar is a finger thick and stands thirty metres away: drawn one by
  // one they turn into dots. So a gate is one sheet that knows how much of every pixel its bars cover, and as soon as they get as thin as a pixel it is an even veil.
  // The few that are close enough to count are iron, bar by bar
  const IRON = 34,
    MOST = 14;
  const gates = (() => {
    const on = puts.filter((p) => p.f === 0 && /^[si]1[abc]$/.test(p.piece)),
      g = new InstancedBufferGeometry(),
      X = 2.08,
      Y0 = 0.3,
      Y1 = 3.62;
    g.setAttribute("position", new BufferAttribute(new Float32Array([-X, Y0, 0, X, Y0, 0, -X, Y1, 0, X, Y1, 0]), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]), 3));
    g.setIndex([0, 1, 2, 2, 1, 3]);
    g.instanceCount = on.length;
    const at = new Float32Array(on.length * 4),
      id = new Float32Array(on.length);
    on.forEach((p, i) => {
      const b = bays[wrap(p.bay)],
        d = p.inner ? PLAN.inset + 0.5 : 1.95;
      at.set([b.x - b.nx * d, b.z - b.nz * d, b.nx, b.nz], i * 4);
      id[i] = wrap(p.bay) + (p.inner ? 0.25 : 0);
    });
    g.setAttribute("stand", new InstancedBufferAttribute(at, 4));
    g.setAttribute("bay", new InstancedBufferAttribute(id, 1));
    const m: N = new MeshStandardNodeMaterial();
    m.name = "iron";
    m.side = DoubleSide;
    m.metalness = 0;
    m.roughness = 0.6;
    m.transparent = true;
    m.depthWrite = false;
    m.forceSinglePass = true;
    m.setupEnvironment = () => null;
    const s = attribute("stand", "vec4") as N,
      q = positionGeometry as N;
    const tall = select(fract(attribute("bay", "float") as N).greaterThan(0.1), 0.38, 1);
    /* where only the inner ring is left the arches are closed by a railing as high as a chest */ const where = vec3(
      q.x.mul(s.w).add(s.x),
      q.y.mul(tall).add(tall.oneMinus().mul(0.16)),
      s.y.sub(q.x.mul(s.z)),
    );
    /* it stands still: without saying so every frame was looked for where the sheet lies before it is hung */ m.positionNode = Fn(() => {
      (TSL as any).positionPrevious.assign(where);
      return where;
    })();
    const P = varying(vec4(q.xy, s.zw), "gP") as N,
      x = P.x,
      y = P.y,
      n = normalize(P.zw).toVar(),
      see = (cameraPosition as N).sub(positionWorld).toVar(),
      square = abs(dot(see.xz, n))
        .div(max(length(see.xz), 0.01))
        .max(0.12)
        .toVar(),
      px = max(fwidth(x), 1e-4).toVar(),
      py = max(fwidth(y), 1e-4).toVar();
    // how much of a pixel lies on bars `r` thick, one every `gap`: round ones, so from the side they stay as thick while the gaps close
    const row = (v: N, gap: number, r: N, w: N) => {
      const sum = (k: N) => {
        const c = k.div(gap).add(0.5),
          i = floor(c);
        return i.mul(r.mul(2)).add(clamp(c.sub(i).sub(0.5).mul(gap).add(r), 0, r.mul(2)));
      };
      return clamp(
        sum(v.add(w.mul(0.5)))
          .sub(sum(v.sub(w.mul(0.5))))
          .div(w),
        0,
        1,
      );
    };
    const GAP = 0.13,
      thick = float(0.0135)
        .div(square)
        .min(GAP * 0.3)
        .toVar(),
      wide = px.max(0.004).toVar(),
      rail = (h: number, r: number) =>
        clamp(
          float(r)
            .sub(abs(y.sub(h)))
            .div(py)
            .add(0.5),
          0,
          1,
        );
    const upto = (h: number) => clamp(float(h).sub(y).div(py).add(0.5), 0, 1),
      bars = row(x, GAP, thick, wide).mul(upto(3.4)),
      posts = row(x.add(GAP * 4), GAP * 8, thick.mul(1.9), wide),
      rails = max(max(rail(0.42, 0.022), rail(1.5, 0.018)), rail(3.22, 0.022));
    const blur = smoothstep(0.014, 0.034, px),
      even = (r: N, gap: number) => r.mul(2).div(gap).min(1),
      haze = even(thick, GAP)
        .oneMinus()
        .mul(even(thick.mul(1.9), GAP * 8).oneMinus())
        .oneMinus()
        .mul(upto(3.4));
    const near = smoothstep(IRON - 6, IRON - 1, length(see)),
      cover = mix(bars.oneMinus().mul(posts.oneMinus()).oneMinus(), haze, blur)
        .oneMinus()
        .mul(rails.mul(blur.mul(-0.6).add(1)).oneMinus())
        .oneMinus()
        .mul(ctx.light ? 1 : near); // without its bars a rail is a wire stretched across an arch: they fade together
    // iron against a lamp is black. The light creeps round its edges, a little, and only where an edge can be seen
    const lamplit = varying(lookup(attribute("bay", "float") as N, float(0)), "gL") as N;
    m.colorNode = vec4(0.024, 0.02, 0.017, cover.mul(0.96));
    m.normalNode = normalize(cameraViewMatrix.mul(vec4(n.x, 0, n.y, 0)).xyz);
    m.lightMapNode = vec3(warm)
      .mul(lamplit)
      .mul(lamp)
      .mul(0.3)
      .add(vec3(0.05, 0.05, 0.06).mul(base))
      .mul(Math.PI);
    const o = new Mesh(g, m);
    o.name = "gates";
    o.frustumCulled = false;
    o.receiveShadow = true;
    mirrored(o);
    return { mesh: o, at, id };
  })();
  root.add(gates.mesh);
  /** The gates within reach, in iron: every bar six-sided, and never thinner than the picture can hold. */
  const iron = (() => {
    const pos: number[] = [],
      dir: number[] = [],
      fat: number[] = [],
      idx: number[] = [],
      bar = (a: number[], b: number[], r: number, k: number) => {
        const o = pos.length / 3,
          up = a[0] === b[0];
        for (const e of [a, b])
          for (let i = 0; i < k; i++) {
            const q = ((i + 0.5) / k) * Math.PI * 2;
            pos.push(e[0], e[1], 0);
            dir.push(up ? Math.cos(q) : 0, up ? 0 : Math.sin(q), up ? Math.sin(q) : Math.cos(q));
            fat.push(r, 0);
          }
        for (let i = 0; i < k; i++) {
          const j = (i + 1) % k;
          idx.push(o + i, o + k + i, o + j, o + j, o + k + i, o + k + j);
        }
      };
    for (let i = -15; i <= 15; i++) {
      const post = (i + 4) % 8 === 0;
      bar([i * 0.13, 0.3], [i * 0.13, post ? 3.62 : 3.4], post ? 0.0256 : 0.0135, 6);
    }
    for (const [h, r] of [
      [0.42, 0.022],
      [1.5, 0.018],
      [3.22, 0.022],
    ])
      bar([-2.08, h], [2.08, h], r, 4);
    const g = new InstancedBufferGeometry(),
      stand = new InstancedBufferAttribute(new Float32Array(MOST * 4), 4),
      id = new InstancedBufferAttribute(new Float32Array(MOST), 1);
    stand.setUsage(35048);
    id.setUsage(35048);
    g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(dir), 3));
    g.setAttribute("uv", new BufferAttribute(new Float32Array(fat), 2));
    g.setAttribute("stand", stand);
    g.setAttribute("bay", id);
    g.setIndex(idx);
    g.instanceCount = 0;
    const m: N = new MeshStandardNodeMaterial();
    m.name = "iron";
    m.metalness = 0;
    m.roughness = 0.6;
    m.side = DoubleSide;
    m.setupEnvironment = () => null;
    const s = attribute("stand", "vec4") as N,
      q = positionGeometry as N,
      e = normalGeometry as N,
      tall = select(fract(attribute("bay", "float") as N).greaterThan(0.1), 0.38, 1),
      turn = (v: N) => vec3(v.x.mul(s.w).add(v.z.mul(s.z)), v.y, v.z.mul(s.w).sub(v.x.mul(s.z))),
      mid = turn(vec3(q.x, q.y.mul(tall).add(tall.oneMinus().mul(0.16)), 0)).add(vec3(s.x, 0, s.y));
    const world = mid.add(turn(e).mul(max(uv().x, length(mid.sub(cameraPosition)).mul(grain).mul(0.55))));
    m.positionNode = Fn(() => {
      (TSL as any).positionPrevious.assign(world);
      return world;
    })();
    const nw = normalize(varying(turn(e), "iN") as N),
      lamplit = varying(lookup(attribute("bay", "float") as N, float(0)), "iL") as N,
      skim = abs(dot(nw, normalize((cameraPosition as N).sub(positionWorld)))).oneMinus();
    m.colorNode = vec4(0.024, 0.02, 0.017, 1);
    m.normalNode = normalize(cameraViewMatrix.mul(vec4(nw, 0)).xyz);
    m.lightMapNode = vec3(warm)
      .mul(lamplit)
      .mul(lamp)
      .mul(skim.pow(3).mul(0.8).add(0.1))
      .add(vec3(0.05, 0.05, 0.06).mul(base))
      .mul(Math.PI);
    const o = new Mesh(g, m);
    o.name = "gates:iron";
    o.frustumCulled = false;
    o.receiveShadow = true;
    o.visible = false;
    mirrored(o);
    /** Picks the ones around an eye. */
    const pick = (x: number, z: number) => {
      let k = 0;
      if (!ctx.light)
        for (let i = 0; i < gates.id.length && k < MOST; i++)
          if (Math.hypot(gates.at[i * 4] - x, gates.at[i * 4 + 1] - z) < IRON + 2.2) {
            (stand.array as Float32Array).set(gates.at.subarray(i * 4, i * 4 + 4), k * 4);
            (id.array as Float32Array)[k++] = gates.id[i];
          }
      g.instanceCount = k;
      o.visible = k > 0;
      stand.needsUpdate = id.needsUpdate = k > 0;
    };
    return { mesh: o, pick };
  })();
  root.add(iron.mesh);

  const stoneMat = material(),
    M4 = new Matrix4(),
    bytes = new Uint8Array(packed);
  for (const [name, q] of Object.entries(info.pieces)) {
    const raw = new Uint8Array(q.count * 16),
      d = new DataView(raw.buffer);
    MeshoptDecoder.decodeVertexBuffer(raw, q.count, 16, bytes.subarray(q.vertices[0], q.vertices[0] + q.vertices[1]));
    const pos = new Float32Array(q.count * 3),
      nor = new Int8Array(q.count * 4),
      uvs = new Float32Array(q.count * 2),
      mask = new Uint8Array(q.count * 4);
    for (let i = 0; i < q.count; i++) {
      for (let k = 0; k < 3; k++) {
        pos[i * 3 + k] = q.lo[k] + d.getUint16(i * 16 + k * 2, true) * q.step;
        nor[i * 4 + k] = d.getInt8(i * 16 + 10 + k);
        mask[i * 4 + k] = d.getUint8(i * 16 + 13 + k);
      }
      uvs[i * 2] = d.getUint16(i * 16 + 6, true) / 8191;
      uvs[i * 2 + 1] = d.getUint16(i * 16 + 8, true) / 8191;
    }
    const attrs = {
        position: new BufferAttribute(pos, 3),
        normal: new BufferAttribute(nor, 4, true),
        uv: new BufferAttribute(uvs, 2),
        _mask: new BufferAttribute(mask, 4, true),
      },
      box = new BufferGeometry();
    box.setAttribute("position", attrs.position);
    box.computeBoundingSphere();
    const count = puts.filter((p) => p.piece === name).length,
      draws = q.lods.map(([n, at, size]) => {
        const idx = new Uint8Array(n * 4);
        MeshoptDecoder.decodeIndexBuffer(idx, n, 4, bytes.subarray(at, at + size));
        const g = new InstancedBufferGeometry();
        for (const [a, v] of Object.entries(attrs)) g.setAttribute(a, v);
        g.setIndex(new BufferAttribute(new Uint32Array(idx.buffer), 1));
        const ids = new InstancedBufferAttribute(new Float32Array(Math.max(1, count)), 1);
        ids.setUsage(35048);
        g.setAttribute("iid", ids);
        g.instanceCount = 0;
        const o = new Mesh(g, stoneMat);
        o.name = `colosseum:${name}`;
        o.frustumCulled = false;
        mirrored(o);
        root.add(o);
        return { mesh: o, ids, tris: n / 3 };
      });
    pieces.set(name, { draws, r: box.boundingSphere!.radius, mid: box.boundingSphere!.center.clone() });
  }

  // ---- who is drawn, and how finely
  const spheres = puts.map((p) => {
    const q = pieces.get(p.piece)!,
      b = bays[wrap(p.bay)],
      d = (p.inner ? -PLAN.inset : 0) + q.mid.z,
      x = q.mid.x * (p.mirror ? -1 : 1);
    return new Sphere(new Vector3(b.x + b.nx * d + b.nz * x, PLAN.floors[p.f] + q.mid.y, b.z + b.nz * d - b.nx * x), q.r + 0.4);
  });
  const frustum = new Frustum(),
    under = new Sphere(),
    eye = new Vector3(),
    stats = { tris: 0, draws: 0, bays: 0 },
    shift = ctx.light ? 1 : 0,
    was = levels.slice();
  const api: Colosseum = {
    root,
    bays,
    bayAt: (i) => bays[wrap(i)],
    levels,
    base,
    lamp,
    warm,
    cool,
    groundLight,
    pool,
    facade,
    knobs: { fans, throws, veil, row, rakes, bounce },
    stats,
    shine(x, y, z, out) {
      out.set(0, 0, 0);
      const c = bayNear(x, z).i;
      for (let k = -10; k <= 10; k++)
        for (let f = 0; f < 3; f++) {
          const b = bays[wrap(c + k)],
            v = levels[f * n + b.i];
          if (v > 0.003 && (b.tall || f < 2)) from(b, f, x, y, z, out, v * strength * veil.value);
        }
      return out;
    },
    bayNear,
    level(bay, storey, value) {
      levels[storey * n + wrap(bay)] = value * (storey < 3 ? worn(wrap(bay), storey) : 1);
    },
    projector: {
      set(slot, tex, bay, width, value) {
        slots[slot].tex.value = tex ?? black;
        (slots[slot].at.value as Vector4).set((((bay % n) + n) % n) * W, width * W, value, 0);
      },
      value(slot, value, blur = 0) {
        const v = slots[slot].at.value as Vector4;
        v.z = value;
        v.w = blur;
      },
    },
    update() {
      const water = ctx.water?.() ?? null;
      {
        let on = 0;
        for (let f = 0; f < 3; f++) for (let i = PLAN.to - 6; i <= PLAN.to; i++) on += levels[f * n + i] / 9;
        awake.value = Math.min(1, on);
      }
      for (let i = 0; i < levels.length; i++)
        if (levels[i] !== was[i]) {
          was.set(levels);
          lit.needsUpdate = true;
          break;
        }
      const cam = ctx.camera as any;
      cam.updateMatrixWorld();
      frustum.setFromProjectionMatrix(
        M4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse),
        cam.coordinateSystem,
        cam.reversedDepth,
      );
      eye.setFromMatrixPosition(cam.matrixWorld);
      gates.mesh.visible = Math.hypot(eye.x / (PLAN.a + 55), eye.z / (PLAN.b + 55)) < 1;
      iron.pick(eye.x, eye.z);
      for (const p of pieces.values()) for (const d of p.draws) (d.mesh.geometry as InstancedBufferGeometry).instanceCount = 0;
      stats.tris = stats.draws = stats.bays = 0;
      for (let i = 0; i < C; i++) {
        const s = spheres[i],
          p = puts[i];
        if (!frustum.intersectsSphere(s)) {
          if (water === null) continue;
          under.copy(s);
          under.center.y = 2 * water - s.center.y;
          if (!frustum.intersectsSphere(under)) continue;
        }
        const b = bays[wrap(p.bay)],
          dx = eye.x - b.x,
          dz = eye.z - b.z,
          facing = dx * b.nx + dz * b.nz,
          dist = Math.max(0, eye.distanceTo(s.center) - s.radius);
        // seen from behind only when the low side is in front of you
        const back = facing < (p.piece === "spur" || p.piece[0] === "w" ? -40 : -3);
        if (back && (p.inner || p.piece[0] === "c" || eye.z > 40)) continue;
        const q = pieces.get(p.piece)!,
          lod = Math.min(2, (back ? 2 : dist < 34 ? 0 : dist < 135 ? 1 : 2) + shift),
          d = q.draws[Math.min(lod, q.draws.length - 1)],
          g = d.mesh.geometry as InstancedBufferGeometry;
        (d.ids.array as Float32Array)[g.instanceCount++] = i;
        stats.tris += d.tris;
        stats.bays++;
      }
      for (const p of pieces.values())
        for (const d of p.draws) {
          const g = d.mesh.geometry as InstancedBufferGeometry;
          d.mesh.visible = g.instanceCount > 0;
          if (g.instanceCount) {
            d.ids.needsUpdate = true;
            stats.draws++;
          }
        }
    },
    dispose() {
      root.removeFromParent();
      ghost.geometry.dispose();
      (ghost.material as any).dispose();
      for (const p of pieces.values()) p.draws.forEach((d) => d.mesh.geometry.dispose());
      apron.geometry.dispose();
      gates.mesh.geometry.dispose();
      (gates.mesh.material as any).dispose();
      iron.mesh.geometry.dispose();
      (iron.mesh.material as any).dispose();
      (apron.material as any).dispose();
      stoneMat.dispose();
      [stoneC, stoneN, stains, lightA, lightB, fan, places, lit, black].forEach((t) => t.dispose());
    },
  };
  return api;
}
