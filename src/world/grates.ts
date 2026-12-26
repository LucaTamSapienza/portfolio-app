// Rain that runs down a street must not get into a tunnel: across every mouth lies a drain under a row of iron grates.
// It also covers the line where the street ends and the road of the tunnel begins.
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DataTexture,
  Group,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  RepeatWrapping,
  RGBAFormat,
  SRGBColorSpace,
} from "three/webgpu";
import { softAt, type SoftLight } from "../actors/lit.ts";
import { clamp, smooth } from "../core/math.ts";
import { arrange, clear, solid, tintOf, type Soft } from "../core/matter.ts";
import { HALF } from "./bore.ts";
import { lampOf, type Place } from "./place.ts";
import { onRoad } from "./tunnel/glow.ts";
import { KERB } from "./tunnel/shape.ts";

/** Metres of the drain along the road, and how much of it lies outside. */
export const DEEP = 0.42,
  OUT = 0.31;
const LONG = 0.5,
  MANY = 3,
  NX = 192 * MANY,
  NZ = 160,
  SLOTS = 9; // three castings, or the same slot is full of earth every half a metre

/** Height of the iron at a point of one casting, in metres: 1 on top, 0 where one looks down the drain. */
function cast(x: number, z: number) {
  const joint = Math.min(x, LONG - x),
    rim = Math.min(z, DEEP - z),
    frame = 0.024;
  if (rim < frame) return 1;
  const gap = Math.min(smooth(0.0012, 0.0034, joint), smooth(0.001, 0.0036, rim - frame)),
    pitch = LONG / SLOTS,
    u = ((x / pitch) % 1) * pitch - pitch / 2,
    half = 0.0125;
  let open = 1;
  for (const c of [0.124, 0.296]) {
    const d = Math.hypot(u, Math.max(0, Math.abs(z - c) - 0.058)) - half;
    open = Math.min(open, smooth(-0.0022, 0.0022, d));
  }
  return Math.min(gap, open);
}
const noise = (x: number, y: number) => {
  const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return s - Math.floor(s);
};
/** Smooth stains that repeat every casting. */
const cloud = (x: number, z: number, n: number) => {
  const u = (x / LONG) * n,
    v = (z / DEEP) * n,
    i = Math.floor(u),
    j = Math.floor(v),
    f = smooth(0, 1, u - i),
    g = smooth(0, 1, v - j),
    at = (a: number, b: number) => noise(((i + a) % n) + n * 7, ((j + b) % n) + n * 3);
  return (at(0, 0) * (1 - f) + at(1, 0) * f) * (1 - g) + (at(0, 1) * (1 - f) + at(1, 1) * f) * g;
};
let made: { map: DataTexture; orm: DataTexture; normal: DataTexture } | null = null;
function pictures(aniso: number) {
  if (made) return made;
  const map = new Uint8Array(NX * NZ * 4),
    orm = map.slice(),
    nor = map.slice(),
    h = new Float32Array(NX * NZ),
    srgb = (v: number) => 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
  for (let j = 0; j < NZ; j++)
    for (let i = 0; i < NX; i++) h[j * NX + i] = cast(((((i + 0.5) / NX) * MANY) % 1) * LONG, ((j + 0.5) / NZ) * DEEP);
  for (let j = 0; j < NZ; j++)
    for (let i = 0; i < NX; i++) {
      const o = j * NX + i,
        k = o * 4,
        x = (i / NX) * LONG,
        z = (j / NZ) * DEEP,
        rust = clamp(cloud(x, z, 11) * 0.75 + cloud(x, z, 37) * 0.5 - 0.12 + smooth(0.05, 0, Math.min(z, DEEP - z)) * 0.35, 0, 1),
        u = Math.floor((i / NX) * MANY * SLOTS),
        rows = j * 2 < NZ ? 0 : 1,
        full = noise(u + 3, rows * 5 + 11),
        silt = smooth(0.42, 0.62, full + (cloud(x, z, 23) - 0.5) * 0.7) * (1 - h[o]),
        dust = clamp(cloud(x, z, 7) * 0.9 + cloud(x, z, 29) * 0.5 - 0.62 + smooth(0.1, 0, z) * 0.45, 0, 1),
        top = h[o],
        grit = 0.86 + noise(i, j) * 0.28;
      // rust and tyre dust on the bars, earth in half of the slots because nobody has cleaned them. As clean iron it gave back the sky: a pale line ruled across every road that goes underground
      const iron = [0.098, 0.094, 0.088],
        red = [0.118, 0.079, 0.053],
        soil = [0.112, 0.093, 0.07];
      for (let c = 0; c < 3; c++) {
        const bar = iron[c] + (red[c] - iron[c]) * rust,
          hole = 0.03 + (soil[c] - 0.03) * silt,
          v = hole + (bar - hole) * top;
        map[k + c] = srgb((v + (soil[c] * 1.15 - v) * dust * 0.6) * grit);
      }
      map[k + 3] = 255;
      orm[k] = 255 * (0.3 + 0.7 * Math.max(top, silt));
      orm[k + 1] = 255 * clamp(0.97 - 0.13 * top * (1 - rust) + (noise(j, i) - 0.5) * 0.06, 0, 1);
      orm[k + 2] = 0;
      orm[k + 3] = 255;
      const a = h[j * NX + ((i + 1) % NX)] - h[j * NX + ((i + NX - 1) % NX)],
        b = h[Math.min(NZ - 1, j + 1) * NX + i] - h[Math.max(0, j - 1) * NX + i],
        l = Math.hypot(a, b, 1.4);
      nor[k] = 127.5 - (127.5 * a) / l;
      nor[k + 1] = 127.5 + (127.5 * b) / l;
      nor[k + 2] = 127.5 + (127.5 * 1.4) / l;
      nor[k + 3] = 255;
    }
  const tex = (px: Uint8Array) => {
    const t = new DataTexture(px, NX, NZ, RGBAFormat);
    t.wrapS = t.wrapT = RepeatWrapping;
    t.magFilter = LinearFilter;
    t.minFilter = LinearMipmapLinearFilter;
    t.generateMipmaps = true;
    t.anisotropy = aniso;
    t.needsUpdate = true;
    t.userData.shared = true;
    return t;
  };
  made = { map: tex(map), orm: tex(orm), normal: tex(nor) };
  made.map.colorSpace = SRGBColorSpace;
  return made;
}

/** Between the iron and the walls: a strip of cement level with the street. The walkway of the tunnel rises from its far edge by itself (`climb` in tunnel/skin.ts). */
function sill(sg: number, put: (lat: number, d: number) => [number, number, number]) {
  const pos: number[] = [],
    nor: number[] = [],
    uv: number[] = [],
    idx: number[] = [],
    sides = [sg * (HALF - KERB), sg * (HALF + 0.04)],
    rows = [-0.44, -0.22, 0, 0.05];
  rows.forEach((d, j) => {
    sides.forEach((lat, i) => {
      pos.push(...put(lat, d));
      nor.push(0, 1, 0);
      uv.push(i * 0.5, d);
    });
    if (j) {
      const o = j * 2;
      idx.push(...(sg > 0 ? [o - 2, o, o - 1, o - 1, o, o + 1] : [o - 2, o - 1, o, o - 1, o + 1, o]));
    }
  });
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array(nor), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2));
  g.setIndex(idx);
  return arrange(g);
}
let grain: DataTexture | null = null;
/** Grey cement, darker where hands of water have run over it. */
function cement() {
  if (grain) return grain;
  const N = 128,
    px = new Uint8Array(N * N * 4),
    wave = (x: number, y: number, n: number) => cloud((x / N) * LONG, (y / N) * DEEP, n);
  for (let j = 0; j < N; j++)
    for (let i = 0; i < N; i++) {
      const v =
          0.62 +
          (wave(i, j, 4) - 0.5) * 0.36 +
          (wave(i, j, 13) - 0.5) * 0.24 +
          (noise(i, j) - 0.5) * 0.16 -
          (noise(j + 9, i) > 0.975 ? 0.2 : 0),
        k = (j * N + i) * 4;
      px[k] = 255 * v;
      px[k + 1] = 250 * v;
      px[k + 2] = 238 * v;
      px[k + 3] = 255;
    }
  grain = new DataTexture(px, N, N, RGBAFormat);
  grain.colorSpace = SRGBColorSpace;
  grain.wrapS = grain.wrapT = RepeatWrapping;
  grain.magFilter = LinearFilter;
  grain.minFilter = LinearMipmapLinearFilter;
  grain.generateMipmaps = true;
  grain.needsUpdate = true;
  grain.userData.shared = true;
  return grain;
}

/** One strip for every mouth of a place, and the two corners it leaves. */
export function grates(p: Place, aniso: number): Group {
  const root = new Group(),
    { map, orm, normal } = pictures(aniso),
    look = clear({ map, orm, normal, rough: 1, metal: 1, ao: 1 }, "grate"),
    stone = solid({ map: cement(), rough: 0.93, color: new Color(0.3, 0.285, 0.255) }, "cement"),
    l = p.level,
    light: SoftLight | null = l ? { info: l.info.probes, data: l.probes.map.image.data as Uint32Array } : null,
    E = HALF - KERB;
  root.name = "grates";
  for (const m of Object.values(p.mouths)) {
    const q = m.portal,
      s = Math.sin(q.yaw),
      c = Math.cos(q.yaw),
      across = 16,
      along = [-OUT, -OUT / 2, 0, DEEP - OUT],
      put = (lat: number, d: number): [number, number, number] => {
        const x = q.x + lat * c + d * s,
          z = q.z - lat * s + d * c;
        return [x, (d < 0 ? Math.max(q.y, p.ground.terrain(x, z)) : q.y) + 0.006, z];
      },
      pos: number[] = [],
      uv: number[] = [],
      nor: number[] = [],
      idx: number[] = [];
    along.forEach((d, j) => {
      for (let i = 0; i <= across; i++) {
        const lat = -E + (2 * E * i) / across;
        pos.push(...put(lat, d));
        nor.push(0, 1, 0);
        uv.push(lat / LONG / MANY, (d + OUT) / DEEP);
        if (i && j) {
          const b = j * (across + 1) + i,
            a = b - across - 1;
          idx.push(a - 1, b - 1, a, a, b - 1, b);
        }
      }
    });
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(nor), 3));
    g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2));
    g.setIndex(idx);
    const o = new Mesh(arrange(g), look);
    o.name = "grate";
    o.receiveShadow = true;
    o.renderOrder = 1;
    const ends = [-1, 1].map((sg) => {
      const e = new Mesh(sill(sg, put), stone);
      e.name = "sill";
      e.receiveShadow = true;
      return e;
    });
    root.add(o, ...ends);
    if (!light) continue;
    // half of the lamps inside and half of the sky outside
    const soft: Soft = softAt(light, q.x - s * 1.2, q.y, q.z - c * 1.2),
      lamp: Color = lampOf(p.name, m.id).multiplyScalar(onRoad() * 0.5),
      up = soft.at[0].elements,
      high = soft.at[2].elements;
    tintOf(soft, 2, up[6] + lamp.r, up[7] + lamp.g, up[8] + lamp.b);
    tintOf(soft, 8, high[6] + lamp.r, high[7] + lamp.g, high[8] + lamp.b);
    for (const e of [o, ...ends]) e.userData.soft = soft;
  }
  return root;
}
