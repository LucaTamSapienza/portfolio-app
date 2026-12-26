// Strangers. A dozen bodies and some thirty moves in one file (tools/blender/folk), dressed here in whatever colour the day asks for.
// They are drawn by the shader Luca already wears; the bones of a move are worked out once, and a frame only mixes two of them,
// and only for whoever is in the picture.
import {
  Bone,
  BufferAttribute,
  BufferGeometry,
  Matrix4,
  Mesh,
  Quaternion,
  Skeleton,
  SkinnedMesh,
  Sphere,
  Texture,
  Vector3,
  type Object3D,
} from "three/webgpu";
import { arrange, clear, solid, type Look as MatterLook, type Soft } from "../core/matter.ts";
import { clamp, damp, smooth, wrap } from "../core/math.ts";
import { pack } from "../core/pack.ts";
import { blot, figure, stand, wake } from "../fx/patches.ts";
import type { Ground } from "../world/layout.ts";

type RGB = readonly [number, number, number];
/** Linear, as every other colour of a surface here. */
export interface Wear {
  skin?: RGB;
  hair?: RGB;
  top?: RGB;
  legs?: RGB;
  shoe?: RGB;
  second?: RGB;
  tights?: RGB;
}
interface Lod {
  /** Where a point lies on the picture of the folds; a dog has none. */ u?: number;
  n: number;
  f: number;
  p: number;
  nor: number;
  s: number;
  r: number;
  j: number;
  w: number;
  i: number;
}
interface Cast {
  H: number[];
  tall: number;
  lod: [Lod, Lod];
  hand?: [number[], number[]];
  parent?: number[];
}
interface Move {
  n: number;
  b: number;
  fps: number;
  stride: number;
  q: number;
  p: number;
}
/** A move on one body: for every moment, three rows of four numbers for every bone. */
export interface Dance {
  m: Float32Array;
  n: number;
  b: number;
  seconds: number;
  /** Metres that one turn of the loop covers. */ stride: number;
}
export type CastName = "man" | "jacket" | "big" | "elder" | "youth" | "suit" | "runner" | "woman" | "lady" | "girl" | "tourist" | "dog";
/** What years of washing leave of a colour: more than half of it goes, and what goes most is what was loudest. A pure colour at ten metres is a toy, and a crowd of them is a toy shop. */
const worn = (c: RGB): RGB => {
  const l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2],
    k = 0.57,
    d = 0.86;
  return [(c[0] + (l - c[0]) * k) * d, (c[1] + (l - c[1]) * k) * d, (c[2] + (l - c[2]) * k) * d];
};
/** Moves of somebody who stands and has nothing to carry him along: nobody stands on two legs at once. */
const STANDS = /^(wait|lookup|point|photo|phone|listen|chat|arms|sell|cup)$/;
/** In the shade skin loses blue and green first: light has been through it. */
const BLOOD = [0.86, 1.03, 1.08],
  HIP = 0.995,
  SKIN: RGB = [0.37, 0.2, 0.132],
  PLAIN: Required<Wear> = {
    skin: SKIN,
    hair: [0.03, 0.022, 0.017],
    top: [0.1, 0.12, 0.16],
    legs: [0.05, 0.06, 0.085],
    shoe: [0.05, 0.04, 0.032],
    second: [0.3, 0.28, 0.24],
    tights: [0.022, 0.022, 0.026],
  },
  EYE: RGB = [0.5, 0.47, 0.44];
const SPINE = 3,
  L_HAND = 9,
  R_HAND = 17,
  FEET = [13, 21],
  NECK = 4,
  HEAD = 5;

/** What the arms do on top of another move, "walk+umbrella": each bone looks where it is told, in the frame of the body, and the legs never know. */
const U_L = 7,
  F_L = 8,
  U_R = 15,
  F_R = 16,
  ARMS: Record<string, [bone: number, x: number, y: number, z: number][]> = {
    umbrella: [
      [U_R, -0.3, -0.88, 0.36],
      [F_R, 0.2, 0.78, 0.59],
      [R_HAND, 0.45, 0.3, 0.84],
    ],
    /** A bunch rests on a forearm, at the height of a belt: held up to the chin it was a mask. */
    bunch: [
      [U_L, 0.16, -0.97, 0.12],
      [F_L, -0.22, 0.06, 0.97],
      [L_HAND, -0.3, 0.12, 0.95],
      [U_R, -0.3, -0.93, -0.22],
      [F_R, 0.2, -0.9, 0.38],
      [R_HAND, 0.3, -0.92, 0.22],
    ],
    pocket: [
      [U_R, -0.3, -0.93, -0.22],
      [F_R, 0.2, -0.9, 0.38],
      [R_HAND, 0.3, -0.92, 0.22],
    ],
    hip: [
      [U_L, 0.66, -0.7, -0.28],
      [F_L, -0.74, -0.56, 0.36],
      [L_HAND, -0.72, -0.62, 0.3],
    ],
    shade: [
      [U_R, -0.72, 0.12, 0.68],
      [F_R, 0.72, 0.66, 0.02],
      [R_HAND, 0.95, 0.22, 0.12],
    ],
    /** One hand holds the other wrist, low in front. */
    clasp: [
      [U_L, 0.2, -0.95, 0.12],
      [F_L, -0.62, -0.66, 0.44],
      [L_HAND, -0.75, -0.6, 0.25],
      [U_R, -0.22, -0.95, 0.1],
      [F_R, 0.6, -0.68, 0.42],
      [R_HAND, 0.7, -0.68, 0.2],
    ],
    shelter: [
      [U_L, 0.42, 0.6, 0.68],
      [U_R, -0.42, 0.6, 0.68],
      [F_L, -0.38, 0.88, -0.28],
      [F_R, 0.38, 0.88, -0.28],
      [L_HAND, -0.6, 0.5, -0.6],
      [R_HAND, 0.6, 0.5, -0.6],
    ],
  };

/** What somebody carries, drawn round the hand that holds it at a given moment of the move: up is up, in front is in front. */
export class Things {
  p: number[] = [];
  n: number[] = [];
  c: number[] = [];
  i: number[] = [];
  b: number[] = [];
  constructor(
    readonly l: Vector3,
    readonly r: Vector3,
  ) {}
  private sew(ring: Vector3[][], out: (v: Vector3, j: number, i: number) => Vector3, col: RGB, bone: number, close = true) {
    const o = this.p.length / 3,
      m = ring[0].length;
    ring.forEach((row, j) =>
      row.forEach((v, i) => {
        const n = out(v, j, i).normalize();
        this.p.push(v.x, v.y, v.z);
        this.n.push(n.x, n.y, n.z);
        this.c.push(col[0], col[1], col[2]);
        this.b.push(bone);
      }),
    );
    for (let j = 0; j + 1 < ring.length; j++)
      for (let i = 0; i < (close ? m : m - 1); i++) {
        const a = o + j * m + i,
          b = o + j * m + ((i + 1) % m);
        this.face(a, b, a + m);
        this.face(b, b + m, a + m);
      }
    return this;
  }
  /** A side looks where its corners look, whichever way round it was drawn: inside out, a bag in the shade is lit by the sun behind it. */
  private face(a: number, b: number, c: number) {
    const { p, n } = this,
      d = (i: number, k: number) => p[i * 3 + k] - p[a * 3 + k],
      x = d(b, 1) * d(c, 2) - d(b, 2) * d(c, 1),
      y = d(b, 2) * d(c, 0) - d(b, 0) * d(c, 2),
      z = d(b, 0) * d(c, 1) - d(b, 1) * d(c, 0),
      out = [a, b, c].reduce((s, i) => s + x * n[i * 3] + y * n[i * 3 + 1] + z * n[i * 3 + 2], 0);
    if (out < 0) this.i.push(a, c, b);
    else this.i.push(a, b, c);
  }
  tube(rings: Vector3[][], out: (v: Vector3, j: number, i: number) => Vector3, col: RGB, bone: number, close = true) {
    return this.sew(rings, out, col, bone, close);
  }
  /** A stick, or a cone, or a cup. */
  rod(a: Vector3, b: Vector3, r0: number, r1: number, col: RGB, bone: number, n = 6) {
    const d = b.clone().sub(a).normalize(),
      u = new Vector3(Math.abs(d.y) > 0.9 ? 1 : 0, Math.abs(d.y) > 0.9 ? 0 : 1, 0).cross(d).normalize(),
      v = d.clone().cross(u),
      at = (c: Vector3, r: number) =>
        Array.from({ length: n }, (_, i) =>
          c
            .clone()
            .addScaledVector(u, Math.cos((i / n) * 6.283) * r)
            .addScaledVector(v, Math.sin((i / n) * 6.283) * r),
        );
    return this.sew(
      [at(a, 0.0004), at(a, r0), at(b, r1), at(b, 0.0004)],
      (p, j) =>
        p
          .clone()
          .sub(j < 2 ? a : b)
          .addScaledVector(d, j === 0 ? -0.02 : j === 3 ? 0.02 : 0),
      col,
      bone,
    );
  }
  /** A rounded lump, wider or taller as one likes. */
  lump(c: Vector3, x: number, y: number, z: number, col: RGB, bone: number, square = 1, n = 8) {
    const ring = Array.from({ length: 6 }, (_, j) =>
      Array.from({ length: n }, (_, i) => {
        const e = (j / 5 - 0.5) * Math.PI,
          a = (i / n) * 6.283,
          k = (v: number) => Math.sign(v) * Math.abs(v) ** square;
        return new Vector3(c.x + k(Math.cos(e)) * k(Math.cos(a)) * x, c.y + k(Math.sin(e)) * y, c.z + k(Math.cos(e)) * k(Math.sin(a)) * z);
      }),
    );
    return this.sew(ring, (v) => new Vector3((v.x - c.x) / x, (v.y - c.y) / y, (v.z - c.z) / z), col, bone);
  }
  /** A thin plate: a telephone. `u` runs along its width, `v` along its height. */
  slab(c: Vector3, u: Vector3, v: Vector3, w: number, h: number, d: number, col: RGB, bone: number) {
    const n = u.clone().cross(v),
      at = (a: number, b: number, k: number) =>
        c
          .clone()
          .addScaledVector(u, a * w)
          .addScaledVector(v, b * h)
          .addScaledVector(n, k * d),
      ring = (k: number, f: number) =>
        [
          [-1, -1],
          [1, -1],
          [1, 1],
          [-1, 1],
        ].map(([a, b]) => at(a * f, b * f, k));
    return this.sew(
      [ring(-1, 0.02), ring(-1, 1), ring(1, 1), ring(1, 0.02)],
      (p, j, i) =>
        j === 0 || j === 3
          ? n.clone().multiplyScalar(j ? 1 : -1)
          : p
              .clone()
              .sub(c)
              .addScaledVector(n, j === 1 ? -0.03 : 0.03)
              .addScaledVector(u, i % 3 ? 0.001 : -0.001),
      col,
      bone,
    );
  }
}
export type Kit = (t: Things, wear: Required<Wear>) => void;
const v3 = (x: number, y: number, z: number) => new Vector3(x, y, z),
  from = (o: Vector3, x: number, y: number, z: number) => new Vector3(o.x + x, o.y + y, o.z + z);
/** Something carried in a bag: flat above where the handles pinch it, full at the bottom, never the same on both sides. */
function bag(t: Things, h: Vector3, c: RGB, bone: number, full = 1) {
  const S = [
      [-0.13, 0.006, 0.1],
      [-0.135, 0.012, 0.125],
      [-0.2, 0.036, 0.135],
      [-0.29, 0.058, 0.138],
      [-0.37, 0.066, 0.13],
      [-0.405, 0.058, 0.118],
      [-0.415, 0.004, 0.01],
    ],
    n = 12,
    k = (v: number) => Math.sign(v) * Math.abs(v) ** 0.5;
  t.tube(
    S.map(([y, x, z], j) =>
      Array.from({ length: n }, (_, i) => {
        const a = (i / n) * 6.283,
          dent = 1 - 0.16 * Math.max(0, Math.sin(a * 2 + j * 1.3 + full * 5)) * (j > 1 && j < 5 ? 1 : 0);
        return new Vector3(
          h.x + k(Math.cos(a)) * x * full * dent,
          h.y + y + (j < 2 ? 0.012 * Math.cos(a * 2) : 0),
          h.z + k(Math.sin(a)) * z,
        );
      }),
    ),
    (v, j) => new Vector3((v.x - h.x) / 0.06, j === 6 ? -9 : j < 2 ? 0.4 : -0.1, (v.z - h.z) / 0.14),
    c,
    bone,
  );
  for (const x of [-1, 1])
    for (const z of [-1, 1]) t.rod(from(h, 0, -0.01, z * 0.012), from(h, x * 0.01, -0.145, z * 0.06), 0.0045, 0.006, c, bone, 4);
}
const PAPER: RGB = [0.55, 0.52, 0.46],
  DARK: RGB = [0.022, 0.022, 0.025],
  WOOD: RGB = [0.3, 0.17, 0.08];
/** Where a telephone is, given the two hands: its middle, its width, its height. The glass looks along u x v, at whoever holds it. */
function pane(kit: string | undefined, l: Vector3, r: Vector3) {
  return kit === "phone"
    ? { c: from(r, 0.03, 0.035, 0.02), u: v3(-1, 0, 0), v: v3(0, 0.62, 0.785), w: 0.033, h: 0.069 }
    : kit === "camera"
      ? { c: from(l.clone().add(r).multiplyScalar(0.5), 0, 0.03, 0.02), u: v3(-1, 0, 0), v: v3(0, 1, 0), w: 0.07, h: 0.032 }
      : null;
}
/** Eight ribs with the cloth pulled tight between them: every gore is flat and takes its own light, its edge is cut in, the tips stick out. From below one sees the ribs, and
 *  the stick is as thick as a thumb: thinner than a pixel an umbrella floats. */
function umbrella(t: Things, c: RGB) {
  const a = from(t.r, 0, -0.13, 0.02),
    top = from(t.r, 0.15, 0.76, -0.1),
    up = top.clone().sub(a).normalize(),
    u = v3(1, 0, 0).addScaledVector(up, -up.x).normalize(),
    v = u.clone().cross(up),
    R = 0.53,
    S = [0, 0.28, 0.55, 0.8, 1],
    STEEL: RGB = [0.26, 0.26, 0.27];
  const at = (e: number, k: number, r: number, d: number) =>
      top
        .clone()
        .addScaledVector(u, Math.cos(e) * k * r)
        .addScaledVector(v, Math.sin(e) * k * r)
        .addScaledVector(up, -0.265 * k ** 1.9 - d),
    tone = (k: number): RGB => [c[0] * k, c[1] * k, c[2] * k];
  for (let g = 0; g < 8; g++) {
    const e = (g / 8) * 6.283,
      m = e + 0.393,
      f = e + 0.785,
      skin = (d: number) =>
        S.map((k) => [
          at(e, Math.max(k, 0.008), R, d),
          at(m, Math.max(k, 0.008), R * (0.925 - 0.075 * k ** 3), d - 0.02 * k),
          at(f, Math.max(k, 0.008), R, d),
        ]),
      flat = (j: number, i: number, s: number) => {
        const b = m + (i - 1) * 0.12;
        return up
          .clone()
          .addScaledVector(u, Math.cos(b) * S[j] * 0.95)
          .addScaledVector(v, Math.sin(b) * S[j] * 0.95)
          .multiplyScalar(s);
      };
    t.tube(skin(0), (_, j, i) => flat(j, i, 1), tone([1.15, 0.86, 1.06, 0.92, 1.2, 0.9, 1.02, 0.84][g]), R_HAND, false);
    t.tube(skin(0.007), (_, j, i) => flat(j, i, -1), tone(0.8), R_HAND, false);
    t.rod(at(e, 0.05, R, 0.014), at(e, 0.6, R, 0.014), 0.0035, 0.003, STEEL, R_HAND, 3);
    t.rod(at(e, 0.6, R, 0.014), at(e, 1.035, R, 0.008), 0.003, 0.0035, STEEL, R_HAND, 3);
    t.rod(a.clone().lerp(top, 0.66), at(e, 0.5, R, 0.014), 0.0028, 0.0028, STEEL, R_HAND, 3);
  }
  t.rod(a, from(top, up.x * 0.075, up.y * 0.075, up.z * 0.075), 0.0095, 0.007, STEEL, R_HAND, 6);
  t.rod(from(a, 0, -0.05, 0), from(t.r, 0, 0.05, 0), 0.015, 0.014, WOOD, R_HAND, 6);
}
export const KITS = {
  umbrella: (t) => umbrella(t, [0.03, 0.031, 0.036]),
  umbrella_red: (t) => umbrella(t, [0.11, 0.012, 0.016]),
  /** Whatever one had in the hand when it started. */
  shelter: (t, w) => {
    const c = t.l.clone().add(t.r).multiplyScalar(0.5);
    t.lump(from(c, 0, 0.055, 0.02), 0.235, 0.05, 0.19, w.second, R_HAND, 0.45, 10);
    t.lump(from(c, 0.03, 0.02, 0.215), 0.2, 0.062, 0.03, w.second, R_HAND, 0.5, 8);
  },
  phone: (t) => {
    const q = pane("phone", t.l, t.r)!;
    t.slab(q.c, q.u, q.v, 0.036, 0.074, 0.004, DARK, R_HAND);
  },
  camera: (t) => {
    const q = pane("camera", t.l, t.r)!;
    t.slab(q.c, q.u, q.v, 0.074, 0.036, 0.004, DARK, R_HAND);
  },
  cup: (t) => {
    const c = from(t.r, 0.02, 0.01, 0.02);
    t.rod(from(c, 0, -0.022, 0), from(c, 0, 0.035, 0), 0.018, 0.03, [0.62, 0.6, 0.56], R_HAND, 8);
  },
  bags: (t, w) => {
    bag(t, t.l, w.second, L_HAND);
    bag(t, t.r, PAPER, R_HAND, 0.8);
  },
  shopper: (t, w) => {
    bag(t, t.l, w.second, L_HAND, 0.7);
  },
  /** Eleven buds in the mouth of a paper cone, the middle ones higher, with green between them and round them. */
  roses: (t) => {
    const c = from(t.l, -0.05, 0.03, 0.02),
      a = from(c, 0, -0.17, -0.03),
      b = from(c, 0.05, 0.09, 0.085),
      d = b.clone().sub(a).normalize(),
      u = v3(1, 0, 0).addScaledVector(d, -d.x).normalize(),
      v = d.clone().cross(u),
      at = (e: number, r: number, up: number) =>
        b
          .clone()
          .addScaledVector(u, Math.cos(e) * r)
          .addScaledVector(v, Math.sin(e) * r)
          .addScaledVector(d, up),
      RED: RGB[] = [
        [0.2, 0.006, 0.01],
        [0.28, 0.008, 0.012],
        [0.14, 0.005, 0.009],
      ],
      GREEN: RGB = [0.025, 0.055, 0.02];
    t.rod(a, b, 0.02, 0.078, [0.3, 0.29, 0.26], L_HAND, 9);
    t.lump(at(0, 0, 0.002), 0.066, 0.022, 0.066, GREEN, L_HAND, 1, 8);
    for (let j = 0; j < 11; j++) {
      const r = 0.02 * Math.sqrt(j);
      t.lump(at(j * 2.4, r, 0.05 - 5 * r * r + 0.008 * Math.sin(j * 5)), 0.019, 0.023, 0.019, RED[j % 3], L_HAND, 1, 6);
    }
    for (let j = 0; j < 7; j++) t.lump(at(j * 0.9 + 0.3, 0.072, 0.012 + 0.008 * Math.sin(j * 3)), 0.02, 0.014, 0.018, GREEN, L_HAND, 1, 5);
  },
  broom: (t) => {
    const a = from(t.r, 0, 0, 0),
      b = from(t.l, 0, 0, 0),
      d = b.clone().sub(a).normalize(),
      foot = b.clone().addScaledVector(d, Math.max(0.1, (b.y - 0.13) / Math.max(-d.y, 0.3)));
    t.rod(a.clone().addScaledVector(d, -0.28), foot, 0.012, 0.012, WOOD, L_HAND, 5);
    t.rod(foot, from(foot, d.x * 0.05, -0.12, d.z * 0.05), 0.03, 0.085, [0.3, 0.24, 0.1], L_HAND, 7);
  },
  beater: (t) => {
    const a = from(t.r, 0, 0, 0),
      d = v3(0.05, -0.12, 1).normalize(),
      e = a.clone().addScaledVector(d, 0.42);
    t.rod(a.clone().addScaledVector(d, -0.08), e, 0.009, 0.008, WOOD, R_HAND, 5);
    t.lump(e.clone().addScaledVector(d, 0.11), 0.09, 0.012, 0.12, [0.36, 0.22, 0.1], R_HAND, 1, 9);
  },
} satisfies Record<string, Kit>;

class Limbs extends Skeleton {
  constructor(
    n: number,
    readonly write: (m: Float32Array) => void,
  ) {
    super(Array(n).fill(new Bone()), Array(n).fill(new Matrix4()));
  }
  update() {
    this.write(this.boneMatrices as Float32Array);
    if (this.boneTexture) this.boneTexture.needsUpdate = true;
  }
}

export class Folk {
  private static made: Promise<Folk | null> | null = null;
  /** The same people serve every place. */
  static come() {
    return (this.made ??= pack
      .get("props/folk.bin")
      .then(async (b) => {
        const f = new Folk(b);
        await f.press();
        return f;
      })
      .catch(() => null));
  }
  readonly casts: Record<string, Cast>;
  readonly moves: Record<string, Move>;
  private parent: number[];
  private base: number;
  readonly skin = solid({ rough: 0.88, specular: 0.4 }, "folk");
  private dances = new Map<string, Dance>();
  private shapes = new Map<string, BufferGeometry>();
  constructor(readonly raw: ArrayBuffer) {
    const n = new DataView(raw).getUint32(0, true),
      h = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, n)));
    this.casts = h.casts;
    this.moves = h.moves;
    this.folds = h.folds;
    this.parent = h.parent;
    this.base = 4 + n;
    this.skin.userData.shared = true;
  }

  /** The folds of the clothes, one picture for all of them (tools/blender/folk/folds.py). */
  private async press() {
    const h = this.folds;
    if (!h) return;
    const t = new Texture(
      await createImageBitmap(new Blob([new Uint8Array(this.raw, this.base + h.at, h.size)], { type: "image/webp" }), {
        colorSpaceConversion: "none",
        premultiplyAlpha: "none",
      }),
    );
    t.flipY = false;
    t.anisotropy = 4;
    t.needsUpdate = true;
    t.userData.shared = true;
    Object.assign(this.skin.userData.look as MatterLook, { weave: t, weaves: 1, relief: 1.9, thread: 1.35 });
  }
  private folds?: { at: number; size: number };
  /** The bones of a body through a move. */
  dance(cast: CastName, move: string): Dance {
    const key = `${cast}|${move}`,
      had = this.dances.get(key);
    if (had) return had;
    const [base, over] = move.split("+"),
      c = this.casts[cast],
      v = this.moves[base],
      aim = this.aim(c, over),
      P = c.parent ?? this.parent,
      H = c.H,
      q = new Int16Array(this.raw, this.base + v.q, v.n * v.b * 4),
      o = new Int16Array(this.raw, this.base + v.p, v.n * 3),
      m = new Float32Array(v.n * v.b * 12),
      k = c.parent ? 1 : H[1] / HIP,
      at = new Float32Array(v.b * 3);
    const turned = new Quaternion(),
      pass = (rests: ReturnType<Folk["rest"]> | null, frames: number) => {
        for (let f = 0; f < frames; f++)
          for (let b = 0; b < v.b; b++) {
            const i = (f * v.b + b) * 4,
              o_ = aim.get(b);
            if (o_) turned.copy(o_);
            else turned.set(q[i] / 32767, q[i + 1] / 32767, q[i + 2] / 32767, q[i + 3] / 32767);
            const more = rests?.turn.get(b);
            if (more) turned.premultiply(more);
            const { x, y, z, w } = turned,
              d = (f * v.b + b) * 12,
              p = P[b],
              hx = H[b * 3],
              hy = H[b * 3 + 1],
              hz = H[b * 3 + 2];
            m[d] = 1 - 2 * (y * y + z * z);
            m[d + 1] = 2 * (x * y - z * w);
            m[d + 2] = 2 * (x * z + y * w);
            m[d + 4] = 2 * (x * y + z * w);
            m[d + 5] = 1 - 2 * (x * x + z * z);
            m[d + 6] = 2 * (y * z - x * w);
            m[d + 8] = 2 * (x * z - y * w);
            m[d + 9] = 2 * (y * z + x * w);
            m[d + 10] = 1 - 2 * (x * x + y * y);
            if (p < 0) {
              at[0] = hx + (o[f * 3] / 1e4) * k + (rests?.side ?? 0);
              at[1] = hy + (o[f * 3 + 1] / 1e4) * k - (rests?.down ?? 0);
              at[2] = hz + (o[f * 3 + 2] / 1e4) * k;
            } else {
              const e = (f * v.b + p) * 12;
              for (let r = 0; r < 3; r++)
                at[b * 3 + r] = m[e + r * 4] * hx + m[e + r * 4 + 1] * hy + m[e + r * 4 + 2] * hz + m[e + r * 4 + 3];
            }
            for (let r = 0; r < 3; r++)
              m[d + r * 4 + 3] = at[b * 3 + r] - (m[d + r * 4] * hx + m[d + r * 4 + 1] * hy + m[d + r * 4 + 2] * hz);
          }
      };
    // both shoes stay as high as the move had them: the hips come down on the leg that carries, then the other knee takes up what is left. Asked of the bones, because no two people stand with their feet equally apart
    const stands = !c.parent && STANDS.test(base),
      ankle = (b: number) => m[b * 12 + 4] * H[b * 3] + m[b * 12 + 5] * H[b * 3 + 1] + m[b * 12 + 6] * H[b * 3 + 2] + m[b * 12 + 7];
    let rests: ReturnType<Folk["rest"]> | null = null;
    if (stands) {
      pass(null, 1);
      const was = [12, 20].map(ankle);
      const behind = over ? [] : /^(wait|lookup)$/.test(base) ? [U_L, U_R] : base === "phone" ? [U_L] : [];
      let down: number | undefined,
        low = 0,
        high = 0.05;
      for (let i = 0; i < 10; i++) {
        const sink = (low + high) / 2;
        rests = this.rest(cast, behind, down, sink);
        pass(rests, 1);
        const e = [12, 20].map((b, k) => ankle(b) - was[k]),
          on = rests.on === 10 ? 0 : 1;
        down = rests.down + e[on];
        if (e[1 - on] > e[on]) high = sink;
        else low = sink;
      }
    }
    pass(rests, v.n);
    const out = { m, n: v.n, b: v.b, seconds: v.n / v.fps, stride: v.stride * k };
    this.dances.set(key, out);
    return out;
  }
  /** All the weight on one leg: the hips go over it and drop on the other side, that knee bends, the shoulders lean back the other way. */
  private rest(cast: CastName, behind: readonly number[], down?: number, sink?: number) {
    const names = Object.keys(this.casts),
      k = names.indexOf(cast),
      H = this.casts[cast].H,
      S = (k % 2 ? 1 : -1) * Math.sign(H[10 * 3]),
      skirt = cast === "woman" || cast === "lady",
      much = skirt ? 0.85 + 0.1 * (k % 4) : 1.15 + 0.19 * (k % 4),
      out = new Map<number, Quaternion>(),
      about = (x: number, y: number, z: number, a: number) => new Quaternion().setFromAxisAngle(v3(x, y, z), a);
    const half = Math.abs(H[10 * 3]),
      leg = H[10 * 3 + 1] - H[12 * 3 + 1],
      thigh = H[10 * 3 + 1] - H[11 * 3 + 1],
      side = 0.034 * much,
      roll = 0.085 * much,
      on = S * H[10 * 3] > 0 ? 10 : 18,
      off = on === 10 ? 18 : 10,
      lean = -S * Math.asin(side / leg),
      h = half * Math.sin(roll) + leg * (Math.cos(lean) - 1),
      drop = Math.max(0, sink ?? 2 * half * Math.sin(roll)),
      bend = Math.acos(1 - Math.min(0.1, drop / thigh));
    out.set(0, about(0, 0, 1, S * roll));
    out.set(1, about(0, 0, 1, S * roll * 0.45));
    out.set(2, about(0, 0, 1, -S * roll * 0.1));
    out.set(3, about(0, 1, 0, S * 0.1).multiply(about(0, 0, 1, -S * roll * 0.55)));
    out.set(NECK, about(0, 0, 1, S * 0.03));
    out.set(HEAD, about(0, 1, 0, -S * 0.09).multiply(about(0, 0, 1, S * (0.03 + 0.025 * (k % 3)))));
    for (const b of [on, on + 1, off, off + 1]) out.set(b, about(0, 0, 1, lean));
    const ahead = skirt ? 0 : 0.05 + 0.03 * (k % 3);
    /* the leg that rests goes a step forward, unless a skirt holds both */ out.set(
      off,
      about(1, 0, 0, -bend - ahead).multiply(out.get(off)!),
    );
    out.set(off + 1, about(1, 0, 0, bend * 0.12 - ahead).multiply(out.get(off + 1)!));
    for (const b of [off + 2, off + 3]) out.set(b, about(0, 1, 0, -S * 0.24));
    // hands joined behind the back hung so low that they showed between the thighs
    for (const [u, f, e] of [
      [U_L, F_L, L_HAND],
      [U_R, F_R, R_HAND],
    ])
      if (behind.includes(u)) {
        out.set(u, about(1, 0, 0, 0.1));
        out.set(f, about(1, 0, 0, 0.5));
        out.set(e, about(1, 0, 0, 0.35));
      }
    return { turn: out, side: S * side, down: down ?? h, on };
  }
  private aim(c: Cast, over?: string) {
    const out = new Map<number, Quaternion>();
    if (!over) return out;
    const H = c.H;
    for (const [b, x, y, z] of ARMS[over]) {
      const h = b === L_HAND ? c.hand![0] : b === R_HAND ? c.hand![1] : null,
        rest = h
          ? v3(h[12] - h[0], h[13] - h[1], h[14] - h[2])
          : v3(H[b * 3 + 3] - H[b * 3], H[b * 3 + 4] - H[b * 3 + 1], H[b * 3 + 5] - H[b * 3 + 2]);
      out.set(b, new Quaternion().setFromUnitVectors(rest.normalize(), v3(x, y, z).normalize()));
    }
    return out;
  }
  /** Where the hollow of a hand is, in the pose the body is born in. */
  palm(cast: CastName, s: 0 | 1) {
    const h = this.casts[cast].hand![s];
    return v3(
      h[0] + (h[12] - h[0]) * 0.85 + h[9] * 0.035,
      h[1] + (h[13] - h[1]) * 0.85 + h[10] * 0.035,
      h[2] + (h[14] - h[2]) * 0.85 + h[11] * 0.035,
    );
  }
  shape(cast: CastName, lod: 0 | 1, wear: Wear, kit?: keyof typeof KITS, hold?: string): BufferGeometry {
    const w = { ...PLAIN, ...wear };
    if (cast !== "dog") for (const k of ["top", "legs", "second"] as const) w[k] = worn(w[k]);
    /* the black of a jacket on a head is a woollen cap: black hair is a very dark brown */ if (
      cast !== "dog" &&
      Math.max(...w.hair) < 0.03
    )
      w.hair = [0.043, 0.03, 0.022];
    const key = JSON.stringify([cast, lod, w, kit]),
      had = this.shapes.get(key);
    if (had) return had;
    const c = this.casts[cast],
      l = c.lod[lod],
      R = this.raw,
      B = this.base,
      dog = cast === "dog";
    const p = new Int16Array(R, B + l.p, l.n * 3),
      nor = new Int8Array(R, B + l.nor, l.n * 3),
      s = new Uint8Array(R, B + l.s, l.n * 3),
      r = new Uint8Array(R, B + l.r, l.n),
      j = new Uint8Array(R, B + l.j, l.n * 4),
      k = new Uint8Array(R, B + l.w, l.n * 4),
      i = new Uint16Array(R, B + l.i, l.f),
      t = new Things(v3(0, 0, 0), v3(0, 0, 0)),
      back: Matrix4[] = [];
    if (kit && hold && c.hand) {
      const d = this.dance(cast, hold);
      for (const [b, s, q] of [
        [L_HAND, 0, t.l],
        [R_HAND, 1, t.r],
      ] as const) {
        const e = d.m,
          o = b * 12,
          M = new Matrix4().set(
            e[o],
            e[o + 1],
            e[o + 2],
            e[o + 3],
            e[o + 4],
            e[o + 5],
            e[o + 6],
            e[o + 7],
            e[o + 8],
            e[o + 9],
            e[o + 10],
            e[o + 11],
            0,
            0,
            0,
            1,
          );
        q.copy(this.palm(cast, s)).applyMatrix4(M);
        back[b] = M.invert();
      }
      (KITS[kit] as Kit)(t, w);
    }
    // her bag has a pocket, a lid, a handle and two straps that keep it shut: without them it was a bar of soap
    if (cast === "girl") {
      back[SPINE] = new Matrix4();
      const c = w.second,
        d = (k: number): RGB => [c[0] * k, c[1] * k, c[2] * k];
      t.lump(v3(0, 0.945, -0.178), 0.098, 0.075, 0.034, d(0.82), SPINE, 0.45, lod ? 6 : 12);
      if (!lod) {
        t.lump(v3(0, 1.006, -0.192), 0.09, 0.006, 0.021, d(0.3), SPINE, 0.45, 10);
        t.lump(v3(0, 1.165, -0.128), 0.118, 0.052, 0.062, d(0.9), SPINE, 0.5, 12);
        t.lump(v3(0, 1.112, -0.15), 0.122, 0.005, 0.044, d(0.32), SPINE, 0.5, 12);
        for (const x of [-0.062, 0.062]) {
          t.rod(v3(x, 1.12, -0.194), v3(x, 0.9, -0.21), 0.007, 0.007, d(0.34), SPINE, 4);
          t.lump(v3(x, 1.06, -0.2), 0.012, 0.012, 0.006, DARK, SPINE, 0.3, 6);
        }
        t.tube(
          Array.from({ length: 6 }, (_, i) => {
            const a = (i / 5) * Math.PI,
              m = v3(Math.cos(a) * 0.035, 1.213 + Math.sin(a) * 0.032, -0.1);
            return Array.from({ length: 4 }, (_, j) =>
              m
                .clone()
                .add(v3(Math.cos(a) * Math.cos(j * 1.571) * 0.006, Math.sin(a) * Math.cos(j * 1.571) * 0.006, Math.sin(j * 1.571) * 0.006)),
            );
          }),
          (p) => v3(p.x, p.y - 1.213, (p.z + 0.1) * 6),
          DARK,
          SPINE,
        );
      }
    }
    const n = l.n + t.p.length / 3,
      pos = new Float32Array(n * 3),
      no = new Float32Array(n * 3),
      uv = new Float32Array(n * 2).fill(0.97),
      col = new Float32Array(n * 3),
      idx = new Uint8Array(n * 4),
      wt = new Uint8Array(n * 4),
      paint: RGB[] = dog ? [w.top, w.second, [0.02, 0.018, 0.016]] : [w.skin, w.hair, w.top, w.legs, w.shoe, w.second, EYE, w.tights];
    for (let a = 0; a < l.n * 3; a++) {
      pos[a] = p[a] / 1e4;
      no[a] = nor[a] / 127;
      const g = r[(a / 3) | 0],
        d = s[a] / 128;
      col[a] = clamp(paint[g][a % 3] * (g === 0 && !dog && d < 1 ? d ** BLOOD[a % 3] : d), 0.012, 0.8);
    }
    if (!dog) {
      // a face and two hands of the same tint are those of a doll: blood shows on the nose, the cheeks and the knuckles, a beard is grey under the skin, and hands have been in the sun
      const shaves = /^(man|jacket|big|elder|suit|runner|tourist)$/.test(cast),
        Y = c.H[HEAD * 3 + 1],
        Z = c.H[HEAD * 3 + 2];
      for (let a = 0; a < l.n; a++) {
        if (r[a] !== 0) continue;
        const o = a * 3,
          b = j[a * 4],
          x = pos[o],
          y = pos[o + 1],
          z = pos[o + 2],
          some = Math.sin(x * 173 + y * 67) * Math.sin(z * 149 - y * 91 + 1.3);
        let red = 0.05 * some,
          dark = 1 + 0.06 * some;
        if (b === L_HAND || b === R_HAND || b > 21) {
          red += 0.13;
          dark *= 0.84;
        } else if (b === HEAD) {
          const h = (y - Y) / 0.2,
            front = smooth(0.02, 0.08, z - Z);
          red += 0.2 * front * Math.exp(-(((h - 0.42) / 0.13) ** 2));
          dark *= 1 - (shaves ? 0.2 : 0.04) * front * smooth(0.34, 0.16, h);
          red -= shaves ? 0.07 * front * smooth(0.34, 0.16, h) : 0;
          dark *= 1 + 0.07 * front * smooth(0.6, 0.85, h);
        }
        col[o] = clamp(col[o] * dark * (1 + 0.25 * red), 0.012, 0.8);
        col[o + 1] = clamp(col[o + 1] * dark * (1 - red), 0.012, 0.8);
        col[o + 2] = clamp(col[o + 2] * dark * (1 - 0.9 * red), 0.012, 0.8);
      }
      // hair is not a helmet: it stands out here and lies flat there, and no two locks are the same brown. And the hem of a shirt comes down over the belt, with nothing to see between the two
      let hem = 9;
      /* a dress has no belt under it: lowered only where it is narrow, its edge had two torn corners */ if (
        cast !== "woman" &&
        cast !== "lady"
      )
        for (let a = 0; a < l.n; a++) if (r[a] === 2 && j[a * 4] === 0) hem = Math.min(hem, pos[a * 3 + 1]);
      // its edge is one line: where the points of the far body end is where they happened to be, and lowered as they were they made the teeth of a saw
      const edge = new Set<string>(),
        key = (a: number) => `${p[a * 3]},${p[a * 3 + 1]},${p[a * 3 + 2]}`;
      if (hem < 9) {
        const once = new Map<string, number>(),
          ends = new Map<string, [string, string]>();
        for (let f = 0; f < l.f; f += 3)
          if (r[i[f]] === 2)
            for (let e = 0; e < 3; e++) {
              const x = key(i[f + e]),
                y = key(i[f + ((e + 1) % 3)]),
                z = x < y ? `${x}|${y}` : `${y}|${x}`;
              once.set(z, (once.get(z) ?? 0) + 1);
              ends.set(z, [x, y]);
            }
        for (const [z, n] of once) if (n === 1) for (const e of ends.get(z)!) edge.add(e);
      }
      for (let a = 0; a < l.n; a++) {
        const o = a * 3;
        if (r[a] === 1) {
          const x = pos[o],
            y = pos[o + 1],
            z = pos[o + 2],
            lock = Math.sin(x * 118 + z * 71 + Math.sin(y * 64) * 1.7) * Math.sin(z * 133 - y * 47 + x * 29),
            fine = Math.sin(x * 331 + y * 173 + z * 251),
            up = 0.0052 * lock + 0.0026 * fine + 0.001;
          for (let c = 0; c < 3; c++) {
            pos[o + c] += no[o + c] * up;
            col[o + c] = clamp(col[o + c] * (1 + 0.42 * lock + 0.22 * fine), 0.008, 0.8);
          }
        } else if (r[a] === 2 && hem < 9 && Math.abs(pos[o]) < 0.23) {
          const y = pos[o + 1],
            ends = y < hem + 0.07 && edge.has(key(a));
          if (!ends && j[a * 4] !== 0) continue;
          const low = ends ? 1 : smooth(hem + 0.075, hem + 0.01, y),
            d = Math.hypot(pos[o], pos[o + 2]) || 1;
          pos[o + 1] = ends ? hem - 0.028 : Math.max(hem - 0.02, y - 0.034 * low);
          /* over the trousers, not into them */ pos[o] *= 1 + (0.011 * low) / d;
          pos[o + 2] *= 1 + (0.011 * low) / d;
        }
      }
    }
    if (l.u !== undefined) {
      const u = new Uint16Array(R, B + l.u, l.n * 2);
      for (let a = 0; a < l.n * 2; a++) uv[a] = u[a] / 65535;
    }
    idx.set(j);
    wt.set(k);
    const q = v3(0, 0, 0),
      m = v3(0, 0, 0);
    for (let a = l.n; a < n; a++) {
      const e = a - l.n,
        b = t.b[e],
        M = back[b];
      q.set(t.p[e * 3], t.p[e * 3 + 1], t.p[e * 3 + 2])
        .applyMatrix4(M)
        .toArray(pos, a * 3);
      m.set(t.n[e * 3], t.n[e * 3 + 1], t.n[e * 3 + 2])
        .transformDirection(M)
        .toArray(no, a * 3);
      col.set([t.c[e * 3], t.c[e * 3 + 1], t.c[e * 3 + 2]], a * 3);
      idx[a * 4] = b;
      wt[a * 4] = 255;
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(pos, 3));
    g.setAttribute("normal", new BufferAttribute(no, 3));
    g.setAttribute("color", new BufferAttribute(col, 3));
    g.setAttribute("uv", new BufferAttribute(uv, 2));
    g.setAttribute("skinIndex", new BufferAttribute(idx, 4));
    g.setAttribute("skinWeight", new BufferAttribute(wt, 4, true));
    g.setIndex(new BufferAttribute(Uint16Array.from([...i, ...t.i.map((x) => x + l.n)]), 1));
    arrange(g);
    g.userData.thin = true;
    g.boundingSphere = new Sphere(v3(0, 0.9, 0), 1.3);
    this.shapes.set(key, g);
    return g;
  }
}

export interface Look {
  /** One of a crowd, but in front of it: he keeps his eyes and his mouth. */ close?: boolean;
  cast: CastName;
  wear?: Wear;
  tall?: number;
  kit?: keyof typeof KITS;
}
/** One of them. `x y z yaw` are plain numbers: whoever directs him writes there. */
export class Person {
  readonly mesh: SkinnedMesh;
  x = 0;
  y = 0;
  z = 0;
  yaw = 0;
  /** How far the head is turned, and how far it would like to be. */ head = 0;
  want = 0;
  nod = 0;
  private a: Dance;
  private b: Dance | null = null;
  private pa: number;
  private pb = 0;
  private mix = 0;
  private fade = 3;
  private n: number;
  private fine: BufferGeometry;
  private far: BufferGeometry;
  readonly size: number;
  move: string;
  private H: number[];
  private hold: string;
  private close: boolean;
  constructor(
    readonly folk: Folk,
    readonly look: Look,
    move: string,
    seed = 0,
  ) {
    this.hold = move;
    this.close = !!look.close;
    const c = folk.casts[look.cast];
    this.move = move;
    this.a = folk.dance(look.cast, move);
    this.n = this.a.b;
    this.pa = (seed * 0.381966) % 1;
    this.H = c.H;
    this.size = look.tall ?? 1;
    this.fine = folk.shape(look.cast, 0, look.wear ?? {}, look.kit, move);
    this.far = folk.shape(look.cast, 1, look.wear ?? {}, look.kit, move);
    const m = (this.mesh = new SkinnedMesh(this.far, folk.skin));
    m.bindMode = "detached";
    m.bind(new Limbs(this.n, (o) => this.write(o)), new Matrix4());
    m.boundingSphere = this.fine.boundingSphere!.clone();
    m.scale.setScalar(this.size);
    m.castShadow = false;
    m.receiveShadow = true;
    m.name = "folk";
    m.frustumCulled = true;
  }
  /** From one thing to the next, without a jump. */
  does(move: string, seconds = 0.45) {
    if (move === this.move) return;
    this.move = move;
    if (this.b && this.mix > 0.5) {
      this.a = this.b;
      this.pa = this.pb;
    }
    this.b = this.folk.dance(this.look.cast, move);
    this.pb = this.b.stride && this.a.stride ? this.pa : 0;
    this.mix = 0;
    this.fade = 1 / Math.max(seconds, 0.01);
  }
  /** `went`: metres since the last frame. Feet that carry him go exactly as fast as the ground. */
  step(dt: number, went = 0) {
    const on = (d: Dance, p: number) => (p + (d.stride ? went / (d.stride * this.size) : dt / d.seconds)) % 1;
    this.pa = on(this.a, this.pa);
    if (this.b) {
      this.pb = on(this.b, this.pb);
      this.mix = Math.min(1, this.mix + dt * this.fade);
      if (this.mix >= 1) {
        this.a = this.b;
        this.pa = this.pb;
        this.b = null;
        this.mix = 0;
      }
    }
    if (this.pa < 0) this.pa += 1;
    if (this.pb < 0) this.pb += 1;
    this.head = damp(this.head, this.want, 3.2, dt);
  }
  set phase(p: number) {
    this.pa = p;
  }
  put() {
    const m = this.mesh;
    m.position.set(this.x, this.y, this.z);
    m.rotation.y = this.yaw;
  }
  /** Close enough to see a nose, or a figure across the square. */
  detail(d: number, near: number) {
    const g = d < near ? this.fine : this.far;
    if (this.mesh.geometry !== g && (d < near || d > near * 1.12)) this.mesh.geometry = g;
  }
  set soft(s: Soft) {
    this.mesh.userData.soft = s;
  }
  private blend(o: Float32Array, b: number, r: number) {
    const take = (d: Dance, p: number) => {
        const x = p * d.n,
          i = Math.floor(x) % d.n,
          k = x - Math.floor(x),
          a = (i * d.b + b) * 12 + r,
          e = (((i + 1) % d.n) * d.b + b) * 12 + r;
        return d.m[a] + (d.m[e] - d.m[a]) * k;
      },
      a = take(this.a, this.pa);
    void o;
    return this.b ? a + (take(this.b, this.pb) - a) * smooth(0, 1, this.mix) : a;
  }
  private write(o: Float32Array) {
    for (let b = 0; b < this.n; b++) {
      const e = b * 16;
      for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) o[e + c * 4 + r] = this.blend(o, b, r * 4 + c);
      o[e + 3] = o[e + 7] = o[e + 11] = 0;
      o[e + 15] = 1;
    }
    if (Math.abs(this.head) > 0.004) {
      // the neck gives a third, the head the rest
      const N = this.n === 22 ? NECK : 2,
        H = this.n === 22 ? HEAD : 3,
        e = N * 16,
        x = this.H[N * 3],
        y = this.H[N * 3 + 1],
        z = this.H[N * 3 + 2],
        px = o[e] * x + o[e + 4] * y + o[e + 8] * z + o[e + 12],
        pz = o[e + 2] * x + o[e + 6] * y + o[e + 10] * z + o[e + 14];
      for (const [b, k] of [
        [N, 0.35],
        [H, 1],
      ] as const) {
        const s = Math.sin(this.head * k),
          c = Math.cos(this.head * k),
          d = b * 16;
        for (let q = 0; q < 4; q++) {
          const a = d + q * 4,
            w = q === 3 ? 1 : 0,
            u = o[a] - px * w,
            v = o[a + 2] - pz * w;
          o[a] = c * u + s * v + px * w;
          o[a + 2] = c * v - s * u + pz * w;
        }
      }
    }
  }
  /** Where something on a bone is now, in the world: the hollow of a hand, the collar of a dog. */
  spot(bone: number, p: Vector3) {
    const f = (r: number) =>
        this.blend(NONE, bone, r * 4) * p.x +
        this.blend(NONE, bone, r * 4 + 1) * p.y +
        this.blend(NONE, bone, r * 4 + 2) * p.z +
        this.blend(NONE, bone, r * 4 + 3),
      x = f(0) * this.size,
      y = f(1) * this.size,
      z = f(2) * this.size,
      s = Math.sin(this.yaw),
      c = Math.cos(this.yaw);
    return p.set(this.x + c * x + s * z, this.y + y, this.z - s * x + c * z);
  }
  /** Where a joint is now, in the world. */
  joint(b: number, p: Vector3) {
    return this.spot(b, p.set(this.H[b * 3], this.H[b * 3 + 1], this.H[b * 3 + 2]));
  }
  rightHand() {
    return this.spot(R_HAND, this.folk.palm(this.look.cast, 1));
  }
  private glass: Vector3[] | null = null;
  private corner = [v3(0, 0, 0), v3(0, 0, 0), v3(0, 0, 0), v3(0, 0, 0)];
  /** The four corners of the lit side of the telephone he is holding, in the world. */
  screen(): Vector3[] | null {
    if (!this.look.kit) return null;
    if (!this.glass) {
      const d = this.folk.dance(this.look.cast, this.hold),
        hand = (b: number, s: 0 | 1) => {
          const o = b * 12,
            e = d.m,
            M = new Matrix4().set(
              e[o],
              e[o + 1],
              e[o + 2],
              e[o + 3],
              e[o + 4],
              e[o + 5],
              e[o + 6],
              e[o + 7],
              e[o + 8],
              e[o + 9],
              e[o + 10],
              e[o + 11],
              0,
              0,
              0,
              1,
            );
          return [M, this.folk.palm(this.look.cast, s).applyMatrix4(M)] as const;
        },
        [, l] = hand(L_HAND, 0),
        [M, r] = hand(R_HAND, 1),
        q = pane(this.look.kit, l, r);
      if (!q) return null;
      const back = M.clone().invert(),
        n = q.u.clone().cross(q.v);
      this.glass = [
        [-1, -1],
        [1, -1],
        [1, 1],
        [-1, 1],
      ].map(([a, b]) =>
        q.c
          .clone()
          .addScaledVector(q.u, a * q.w)
          .addScaledVector(q.v, b * q.h)
          .addScaledVector(n, 0.0055)
          .applyMatrix4(back),
      );
    }
    this.glass.forEach((g, i) => this.spot(R_HAND, this.corner[i].copy(g)));
    return this.corner;
  }
  /** Where the middle of a shoe is, and how far it is off the ground right now. */
  foot(s: 0 | 1, p: Vector3) {
    const b = FEET[s] * 3;
    this.spot(FEET[s], p.set(this.H[b], this.H[b + 1], this.H[b + 2] - 0.045));
    const lift = p.y - this.y - this.H[b + 1] * this.size;
    p.y = Math.max(0, lift);
    return p;
  }
  get twoLegged() {
    return this.n === 22;
  }
  /** The bones as they are now, for whoever wants to do the sewing himself. */
  bones(o: Float32Array) {
    this.write(o);
  }
  get plain() {
    return this.close ? this.fine : this.far;
  }
  collar() {
    return this.spot(2, v3(0, 0.56, 0.262));
  }
  /** Turns the head towards a point, as far as a neck goes; behind his back he does not look. */
  glance(x: number, z: number, k = 1) {
    const a = wrap(Math.atan2(x - this.x, z - this.z) - this.yaw);
    this.want = Math.abs(a) > 2.3 ? 0 : clamp(a, -0.95, 0.95) * k;
  }
}
const NONE = new Float32Array(0);

/** The bones a shadow follows: toes, ankle, knee, hip. And the trunk: bone, metres above it, half width from the front and from the side, how high it is for the edge. */
const LIMBS = [
    [13, 12, 11, 10],
    [21, 20, 19, 18],
  ],
  PAWS = [
    [8, 8, 7, 6],
    [14, 14, 13, 12],
  ],
  THICK = [0.075, 0.07, 0.085, 0.12],
  PAW = [0.04, 0.04, 0.05, 0.07],
  SPOTS = 5,
  LEG = 7,
  BUST = 11,
  ROWS = LEG * 2 + BUST,
  ENDS = [LEG - 1, LEG * 2 - 1],
  /** Rows of what a wet square shows of him: enough to follow the ground. */ WAKE = 9;
const TRUNK: [bone: number, up: number, broad: number, deep: number, at: number][] = [
  [0, -0.07, 0.19, 0.14, 0.44],
  [0, 0.03, 0.2, 0.15, 0.5],
  [3, 0, 0.23, 0.15, 0.7],
  [4, -0.02, 0.17, 0.11, 0.8],
  [5, 0.06, 0.115, 0.125, 0.92],
  [5, 0.22, 0.08, 0.09, 1],
];

/** What they leave on the ground, all of them in two calls: the dark under the shoes, and the long shadow of a low sun. */
export class Traces {
  readonly group: Object3D[] = [];
  private feet: Mesh;
  private long: Mesh;
  private sun: [number, number, number];
  private n = 0;
  /** `wet`: at night the road is a bad mirror, and whoever stands on it leaves a dark streak towards the eye. 2: among lamps, where he is all the darker. `posts`: how many things that are not people leave one too. */
  constructor(
    readonly ground: Ground,
    readonly most: number,
    sun: readonly [number, number],
    elevation: number,
    readonly wet = 0,
    readonly posts = 0,
  ) {
    const l = Math.hypot(sun[0], sun[1]) || 1;
    this.sun = [-sun[0] / l, -sun[1] / l, elevation > 0.5 ? Math.min(9, 1.68 / Math.tan((elevation * Math.PI) / 180)) : 0];
    const sheet = (rows: number, map: ReturnType<typeof stand>, name: string, most: number) => {
      const g = new BufferGeometry(),
        n = most * rows * 2,
        uv = new Float32Array(n * 2),
        i: number[] = [];
      for (let k = 0; k < most; k++)
        for (let r = 0; r < rows; r++) {
          const o = (k * rows + r) * 2;
          uv.set([0, r / (rows - 1), 1, r / (rows - 1)], o * 2);
          if (r + 1 < rows && !(rows === ROWS && ENDS.includes(r))) i.push(o, o + 1, o + 2, o + 1, o + 3, o + 2);
        }
      g.setAttribute("position", new BufferAttribute(new Float32Array(n * 3).fill(-50), 3));
      g.setAttribute(
        "normal",
        new BufferAttribute(
          new Float32Array(n * 3).map((_, q) => (q % 3 === 1 ? 1 : 0)),
          3,
        ),
      );
      g.setAttribute("uv", new BufferAttribute(uv, 2));
      g.setIndex(i);
      const m = new Mesh(arrange(g), clear({ map, lit: 0, specular: 0, drawn: rows === ROWS ? 1 : 0 }, "stain"));
      m.frustumCulled = false;
      m.renderOrder = 1;
      m.receiveShadow = true;
      m.castShadow = false;
      m.userData.unseen = true;
      m.name = name;
      this.group.push(m);
      return m;
    };
    this.feet = sheet(2, stand(), "folk_feet", most * SPOTS);
    this.long = sheet(wet ? WAKE : ROWS, wet > 1 ? blot() : wet ? wake() : figure(), "folk_shade", most + posts);
    this.long.visible = this.sun[2] > 0 || wet > 0;
  }
  begin() {
    this.n = this.f = 0;
  }
  private f = 0;
  /** A patch on the ground: `w` and `l` are half of what it covers; `wide`: the dark of a body and not that of a shoe. */
  private patch(x: number, y: number, z: number, s: number, c: number, w: number, l: number, wide = 0) {
    const k = this.f++;
    if (k >= this.most * SPOTS) return;
    const p = this.feet.geometry.attributes.position as BufferAttribute,
      U = this.feet.geometry.attributes.uv as BufferAttribute;
    let o = k * 4;
    for (const [a, b] of [
      [-1, -1],
      [1, -1],
      [-1, 1],
      [1, 1],
    ]) {
      U.setXY(o, wide * 0.5 + 0.25 + a * 0.242, 0.5 + b * 0.5);
      p.setXYZ(o++, x + c * a * w + s * b * l, y + 0.013, z - s * a * w + c * b * l);
    }
  }
  /** The dark under each shoe, as wide as a shoe and two fingers: it shrinks as the foot leaves the ground, and that is what makes a step a step. */
  shoes(p: Person) {
    const s = Math.sin(p.yaw),
      c = Math.cos(p.yaw),
      v = this.v;
    for (const i of [0, 1] as const) {
      p.foot(i, v);
      const k = 1 - 0.75 * smooth(0.01, 0.16, v.y);
      this.patch(v.x, p.y + 0.001, v.z, s, c, 0.14 * k * p.size, 0.265 * k * p.size);
    }
  }
  private v = v3(0, 0, 0);
  /** Somebody who sits: no light gets under his thighs, and little behind his calves. Who perches on a wall has his hips over its edge: the dark lies on the stone behind him and stops there.
   *  In front of the edge it hung in the air and cut his legs in two. */
  seat(p: Person) {
    const s = Math.sin(p.yaw),
      c = Math.cos(p.yaw),
      v = p.joint(0, this.v),
      k = p.size,
      rim = /^perch/.test(p.move),
      back = rim ? -0.28 : -0.06;
    this.patch(v.x + s * back * k, v.y - (rim ? 0.008 : 0.092 * k), v.z + c * back * k, s, c, (rim ? 0.24 : 0.25) * k, 0.17 * k);
    p.foot(0, v);
    const x = v.x,
      z = v.z;
    p.foot(1, v);
    this.patch((x + v.x) / 2 - s * 0.08, p.y - 0.004, (z + v.z) / 2 - c * 0.08, s, c, 0.28 * k, 0.26 * k, 1);
  }
  /** `w` and `l`: half of what he covers; `own`: his shadow is already in the map of whatever stands still. */
  mark(x: number, y: number, z: number, yaw: number, w: number, l: number, tall = 1, own = false, one = true, eye?: Vector3, p?: Person) {
    const k = this.n++;
    if (k >= this.most) return;
    const s = Math.sin(yaw),
      c = Math.cos(yaw);
    if (one || eye)
      this.patch(
        x,
        y,
        z,
        s,
        c,
        one ? w * 1.1 : (this.wet ? 0.54 : 0.4) * tall,
        one ? l * 1.1 : (this.wet ? 0.58 : 0.44) * tall,
        1,
      ) /* seen from a saddle twenty metres away half a metre of ground is three pixels, and on a wet square there is no long shadow to help */;
    if (!this.long.visible) return;
    if (!this.wet) {
      if (p && !own) this.cast(k, p);
      else this.n--;
      return;
    }
    if (eye)
      this.streak(
        k,
        x,
        y,
        z,
        Math.max(0.23, Math.abs(c * (eye.z - z) - s * (eye.x - x)) > 0.7 * Math.hypot(eye.x - x, eye.z - z) ? w : l) *
          (this.wet > 1 ? 0.8 : 0.5),
        tall,
        eye,
      );
    else this.n--;
  }
  /** A post, a bin: `half` as wide, `tall` metres. */
  post(x: number, y: number, z: number, half: number, tall: number, eye: Vector3) {
    if (this.wet > 1 && this.n < this.most + this.posts) this.streak(this.n++, x, y, z, half, tall, eye);
  }
  /** Half of him upside down in the stones. How long that is on the ground the eye decides: the lower it is and the further away, the longer; and what comes towards the eye gets narrower, or in the picture it would open like a fan. */
  private streak(k: number, x: number, y: number, z: number, half: number, tall: number, eye: Vector3) {
    const q = this.long.geometry.attributes.position as BufferAttribute,
      d = Math.hypot(eye.x - x, eye.z - z) || 1,
      dx = (eye.x - x) / d,
      dz = (eye.z - z) / d,
      up = Math.max(0.5, eye.y - y),
      lamps = this.wet > 1,
      h = 0.8 * tall,
      far = lamps ? Math.min(16, (d * h) / (up + h)) : Math.min(2.6, d * 0.34) * tall;
    let o = k * WAKE * 2;
    for (let r = 0; r < WAKE; r++) {
      const e = r / (WAKE - 1),
        t = e * far,
        u = x + dx * t,
        v = z + dz * t,
        h = Math.max(this.ground.height(u, v), r ? -99 : y) + 0.017,
        W = half * (1 + (lamps ? 0.4 : 0.25) * e) * (lamps ? 1 - t / d : 1);
      q.setXYZ(o++, u - dz * W, h, v + dx * W);
      q.setXYZ(o++, u + dz * W, h, v - dx * W);
    }
  }
  private joint = Array.from({ length: 8 }, () => v3(0, 0, 0));
  /** The shadow of a body and not of a box: two legs that open and close, a trunk, a neck, a head, each point thrown on the road from
   *  where its bone is. Where the legs cross, each keeps to its own side of the middle: a shadow on a shadow is not twice as dark. */
  private cast(k: number, p: Person) {
    const [dx, dz, far] = this.sun,
      slope = far / 1.68,
      q = this.long.geometry.attributes.position as BufferAttribute,
      U = this.long.geometry.attributes.uv as BufferAttribute,
      J = this.joint,
      legs = p.twoLegged ? LIMBS : PAWS;
    let o = k * ROWS * 2;
    legs.forEach((bones, i) => bones.forEach((b, r) => p.joint(b, J[i * 4 + r])));
    for (const i of [0, 4]) J[i].y = Math.max(p.y, J[i].y - 0.03 * p.size);
    const row = (at: Vector3, left: number, right: number, u0: number, u1: number, v: number) => {
      const t = Math.max(0, at.y - p.y) * slope,
        x = at.x + dx * t,
        z = at.z + dz * t,
        h = Math.max(this.ground.height(x, z), p.y - 0.4) + 0.021;
      q.setXYZ(o, x - dz * right, h, z + dx * right);
      U.setXY(o++, u1, v);
      q.setXYZ(o, x - dz * left, h, z + dx * left);
      U.setXY(o++, u0, v);
    };
    // a pavement is not flat: between one joint and the next there is one more point, or half the shadow would run under it
    const thick = p.twoLegged ? THICK : PAW,
      side = (a: Vector3) => -dz * a.x + dx * a.z,
      half = <T>(r: number, f: (i: number) => T, mid: (a: T, b: T) => T) => (r % 2 ? mid(f((r - 1) / 2), f((r + 1) / 2)) : f(r / 2)),
      even = (a: number, b: number) => (a + b) / 2;
    for (const i of [0, 4])
      for (let r = 0; r < LEG; r++) {
        const at = (o: number, v: Vector3) => {
            const k = r >> 1;
            v.copy(J[o + k]);
            if (r % 2) v.add(J[o + k + 1]).multiplyScalar(0.5);
            return v;
          },
          a = at(i, this.v),
          gap = side(at(4 - i, this.w)) - side(a),
          w = half(r, (k) => thick[k], even) * p.size,
          cut = Math.max(-w, Math.min(w, gap / 2)),
          first = gap > 0 || (gap === 0 && i === 0),
          l = first ? -w : cut,
          m = first ? cut : w;
        row(a, l, m, (l + w) / (2 * w), (m + w) / (2 * w), r === LEG - 1 ? 0.5 : (r / (LEG - 1)) * 0.44);
      }
    // seen from the side a trunk is half as wide as from the front
    const c = Math.cos(p.yaw),
      s = Math.sin(p.yaw),
      face = Math.abs(c * dz - s * dx),
      v = this.v,
      B = this.bust;
    TRUNK.forEach(([bone, up, broad, deep], r) => {
      if (p.twoLegged) {
        p.joint(bone, B[r]);
        B[r].y += up * p.size;
        this.wide[r] = (deep + (broad - deep) * face) * p.size;
      } else {
        const f = [0.02, 0.3, 0.6, 0.85, 1, 1.05][r],
          a = J[3],
          b = J[7];
        B[r].set((a.x + b.x) / 2, p.y + (0.3 + 0.3 * f) * p.size, (a.z + b.z) / 2);
        this.wide[r] = (0.1 + 0.32 * (1 - face)) * p.size * (r > 3 ? 0.55 : 1);
      }
    });
    for (let r = 0; r < BUST; r++) {
      const k = r >> 1;
      v.copy(B[k]);
      if (r % 2) v.add(B[k + 1]).multiplyScalar(0.5);
      const w = half(r, (i) => this.wide[i], even);
      row(
        v,
        -w,
        w,
        0,
        1,
        half(r, (i) => TRUNK[i][4], even),
      );
    }
  }
  private w = v3(0, 0, 0);
  private bust = Array.from({ length: 6 }, () => v3(0, 0, 0));
  private wide = [0, 0, 0, 0, 0, 0];
  end() {
    const a = this.feet.geometry.attributes.position as BufferAttribute,
      b = this.long.geometry.attributes.position as BufferAttribute;
    for (let i = this.f * 4; i < this.most * SPOTS * 4; i++) a.setY(i, -50);
    const rows = this.wet ? WAKE * 2 : ROWS * 2;
    for (let i = this.n * rows; i < (this.most + this.posts) * rows; i++) b.setY(i, -50);
    a.needsUpdate = this.feet.geometry.attributes.uv.needsUpdate = true;
    if (this.long.visible) {
      b.needsUpdate = true;
      if (!this.wet) this.long.geometry.attributes.uv.needsUpdate = true;
    }
  }
}

/** People one never gets close to, all in one mesh: the plain body, sewn by hand here instead of by the graphics card, one person per
 *  frame. At fifteen metres nobody sees that a shoulder moves five times a second. One drawing for the lot, and no shader of its own. */
export class Gang {
  readonly mesh: Mesh;
  private turn = 0;
  private bones = new Float32Array(22 * 16);
  private at: number[] = [];
  private late: number[];
  constructor(
    folk: Folk,
    readonly who: Person[],
  ) {
    const n = who.map((p) => p.plain.attributes.position.count),
      all = n.reduce((a, b) => a + b, 0),
      g = new BufferGeometry(),
      col = new Float32Array(all * 3),
      uv = new Float32Array(all * 2),
      idx: number[] = [];
    let o = 0;
    who.forEach((p, i) => {
      this.at.push(o);
      const c = p.plain.attributes.color;
      for (let k = 0; k < n[i]; k++) col.set([c.getX(k), c.getY(k), c.getZ(k)], (o + k) * 3);
      uv.set((p.plain.attributes.uv.array as Float32Array).subarray(0, n[i] * 2), o * 2);
      const I = p.plain.index!;
      for (let k = 0; k < I.count; k++) idx.push(I.getX(k) + o);
      o += n[i];
    });
    g.setAttribute("position", new BufferAttribute(new Float32Array(all * 3), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(all * 3), 3));
    g.setAttribute("color", new BufferAttribute(col, 3));
    g.setAttribute("uv", new BufferAttribute(uv, 2));
    g.setIndex(new BufferAttribute(all > 65535 ? Uint32Array.from(idx) : Uint16Array.from(idx), 1));
    this.mesh = new Mesh(arrange(g), folk.skin);
    this.mesh.name = "folk";
    this.mesh.receiveShadow = true;
    this.mesh.castShadow = false;
    this.late = who.map(() => 0);
    who.forEach((_, i) => this.sew(i));
    g.computeBoundingSphere();
    g.boundingSphere!.radius += 0.5;
  }
  /** `away[i]`: he is not in the picture. */
  step(dt: number, away: (i: number) => boolean) {
    for (let i = 0; i < this.late.length; i++) this.late[i] += dt;
    const i = (this.turn = (this.turn + 1) % this.who.length);
    this.who[i].step(this.late[i]);
    this.late[i] = 0;
    this.sew(i, away(i));
    for (const k of ["position", "normal"]) {
      const a = this.mesh.geometry.attributes[k] as BufferAttribute;
      a.clearUpdateRanges();
      a.addUpdateRange(this.at[i] * a.itemSize, this.who[i].plain.attributes.position.count * a.itemSize);
      a.needsUpdate = true;
    }
  }
  sew(i: number, away = false) {
    const p = this.who[i],
      f = p.plain,
      B = this.bones,
      P = f.attributes.position.array,
      N = f.attributes.normal.array,
      J = f.attributes.skinIndex.array,
      W = f.attributes.skinWeight.array,
      g = this.mesh.geometry,
      O = g.attributes.position.array,
      M = g.attributes.normal.array,
      s = Math.sin(p.yaw),
      c = Math.cos(p.yaw),
      k = p.size;
    p.bones(B);
    for (let v = 0, o = this.at[i] * 3, u = this.at[i] * 4; v < P.length / 3; v++, o += 3, u += 4) {
      const a = P[v * 3],
        b = P[v * 3 + 1],
        d = P[v * 3 + 2],
        q = N[v * 4],
        r = N[v * 4 + 1],
        t = N[v * 4 + 2];
      let x = 0,
        y = 0,
        z = 0,
        nx = 0,
        ny = 0,
        nz = 0;
      for (let j = 0; j < 4; j++) {
        const w = W[v * 4 + j] / 255;
        if (!w) continue;
        const e = J[v * 4 + j] * 16;
        x += w * (B[e] * a + B[e + 4] * b + B[e + 8] * d + B[e + 12]);
        y += w * (B[e + 1] * a + B[e + 5] * b + B[e + 9] * d + B[e + 13]);
        z += w * (B[e + 2] * a + B[e + 6] * b + B[e + 10] * d + B[e + 14]);
        nx += w * (B[e] * q + B[e + 4] * r + B[e + 8] * t);
        ny += w * (B[e + 1] * q + B[e + 5] * r + B[e + 9] * t);
        nz += w * (B[e + 2] * q + B[e + 6] * r + B[e + 10] * t);
      }
      O[o] = p.x + (c * x + s * z) * k;
      O[o + 1] = away ? -50 : p.y + y * k;
      O[o + 2] = p.z + (c * z - s * x) * k;
      M[u] = c * nx + s * nz;
      M[u + 1] = ny;
      M[u + 2] = c * nz - s * nx;
    }
  }
}
