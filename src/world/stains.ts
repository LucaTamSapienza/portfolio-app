// Under a car the ground sees no sky at all, under a bin very little: a soft stain says that a thing has weight.
import { BufferAttribute, BufferGeometry, DataTexture, LinearFilter, Mesh, RGBAFormat, Vector3, Matrix4 } from "three/webgpu";
import { smooth } from "../core/math.ts";
import { arrange, clear } from "../core/matter.ts";
import type { Level } from "./level.ts";

export interface Foot {
  m: Matrix4;
  /** Half width and half length of what stands there. */ w: number;
  l: number;
  /** Half the track, front axle, rear axle, half the width of a tyre: what presses on the road. */ tyres?: [
    number,
    number,
    number,
    number,
  ];
  /** What really touches the ground: where from the middle, half width, half length. */ press?: Pad[];
  /** Only the touch, and no shade around it. */ bare?: boolean;
}
export type Pad = readonly [number, number, number, number];
/** Things that came with the level, and where each one touches the ground. Iron on stone lets no light in between: without that dark a post hangs in front of the square like a pendulum. */
const STAND: [RegExp, readonly Pad[]][] = [
  [/^porch_bollard$/, [[0, 0, 0.12, 0.12]]],
  [
    /^(barrier|transenna)$/,
    [
      [-0.79, 0, 0.03, 0.31],
      [0.79, 0, 0.03, 0.31],
    ],
  ],
  [/^netpost/, [[0, 0, 0.035, 0.035]]],
  [/^porch_kiosk$/, [[0, 0, 1.36, 1.01]]],
  [/^wheelie$/, [[0, -0.03, 0.25, 0.3]]],
  [
    /^bench$/,
    [
      [-0.72, 0, 0.05, 0.2],
      [0.72, 0, 0.05, 0.2],
    ],
  ],
  [/^bench_stone$/, [[0, 0, 0.9, 0.24]]],
  [/^cafetable$/, [[0, 0, 0.21, 0.21]]],
  [/^drum$/, [[0, 0, 0.29, 0.29]]],
  [/^tub$/, [[0, 0, 0.26, 0.55]]],
  [/^(yard|poor)_tub\d$/, [[0, 0, 0.15, 0.15]]],
  [/^crate$/, [[0, 0, 0.25, 0.17]]],
  [/^bag$/, [[0, 0, 0.2, 0.2]]],
];
export function standing(
  level: Level,
  /** Wet stone shows a post upside down, and a post is dark: around its foot the lamps on the ground go out. */ wet = false,
): Foot[] {
  const out: Foot[] = [];
  for (const [name, press] of STAND)
    for (const i of level.rooms(name, -1e4, -1e4, 1e4, 1e4)) {
      const { x, y, z, yaw } = level.where(i);
      out.push({
        m: new Matrix4().makeRotationY(yaw).setPosition(x, y, z),
        w: 0.02,
        l: 0.02,
        press: [...press],
        bare: !wet || press.length > 1,
      });
    }
  return out;
}
/** Metres in which the dark of a touch comes and goes, how much of it lies outside, how dark it is. */
const BAND = 0.13,
  OVER = 0.1,
  TOUCH = 0.8;
/** One sheet of patches: on the left the soft one, on the right the touch. */
export function stains(
  list: Foot[],
  /** Pavements climb: a flat patch goes under them uphill and floats downhill. A step up is a kerb, and is left alone. */ ground?: (
    x: number,
    z: number,
  ) => number,
) {
  const lay = (v: Vector3, up: number) => {
    if (!ground) return;
    const h = ground(v.x, v.z) + up;
    if (Math.abs(h - v.y) < 0.09) v.y = h;
  };
  const OUT = 0.52,
    WIDE = 0.94,
    N = 64,
    W2 = N * 2,
    px = new Uint8Array(W2 * N * 4),
    side = (k: number, wide: number) => ((Math.min(k + 0.5, N - k - 0.5) * 2) / N) * wide;
  for (let j = 0; j < N; j++)
    for (let i = 0; i < N; i++) {
      const [a, b] = [i, j].map((k) => OUT - side(k, WIDE)),
        d = Math.hypot(Math.max(a, 0), Math.max(b, 0)) + Math.min(Math.max(a, b), 0);
      px[(j * W2 + i) * 4 + 3] = 255 * 0.86 * smooth(OUT, OUT - WIDE, d) ** 1.05;
      const [p, q] = [i, j].map((k) => 1 - side(k, 1));
      px[(j * W2 + N + i) * 4 + 3] = 255 * TOUCH * smooth(1, 0.12, Math.hypot(p, q));
    }
  const map = new DataTexture(px, W2, N, RGBAFormat);
  map.minFilter = map.magFilter = LinearFilter;
  map.needsUpdate = true;
  const pos: number[] = [],
    uvs: number[] = [],
    idx: number[] = [],
    v = new Vector3(),
    /** Never on the seam between the two halves. */ left = (u: number) => (0.5 + u * (N - 1)) / W2,
    right = (u: number) => left(u) + 0.5;
  for (const q of list) {
    if (q.bare) continue;
    const o = pos.length / 3,
      line = (h: number) => {
        const H = h + 0.5,
          c = Math.min(WIDE, H),
          u = (c / WIDE) * 0.5;
        return [
          [-H, 0],
          [c - H, u],
          [H - c, 1 - u],
          [H, 1],
        ];
      },
      X = line(q.w),
      Z = line(q.l);
    for (const [z, b] of Z)
      for (const [x, a] of X) {
        v.set(x, 0.012, z).applyMatrix4(q.m);
        if (!q.tyres) lay(v, 0.021);
        pos.push(v.x, v.y, v.z);
        uvs.push(left(a), b);
      }
    for (let j = 0; j < 3; j++)
      for (let i = 0; i < 3; i++) {
        const k = o + j * 4 + i;
        idx.push(k, k + 4, k + 1, k + 1, k + 4, k + 5);
      }
  }
  // where a tyre stands not even a hand of light gets in: small, dark, a little longer than the rubber, and softer towards the middle of the car
  for (const { m, tyres } of list)
    if (tyres)
      for (const side of [-1, 1])
        for (const z of [tyres[1], tyres[2]]) {
          const o = pos.length / 3,
            x = side * (tyres[0] - 0.035),
            W = tyres[3] + 0.13,
            L = 0.33;
          for (const [a, b] of [
            [0, 0],
            [1, 0],
            [0, 1],
            [1, 1],
          ]) {
            v.set(x + (a * 2 - 1) * W, 0.0145, z + (b * 2 - 1) * L).applyMatrix4(m);
            pos.push(v.x, v.y, v.z);
            uvs.push(left(a), b);
          }
          idx.push(o, o + 2, o + 1, o + 1, o + 2, o + 3);
        }
  // as large as the base, and gone within a hand
  for (const { m, press } of list)
    for (const [x0, z0, w, l] of press ?? []) {
      const o = pos.length / 3,
        line = (h: number) => {
          const H = h + OVER,
            c = Math.min(BAND, H),
            u = (c / BAND) * 0.5;
          return H - c > 0.004
            ? [
                [-H, 0],
                [c - H, u],
                [H - c, 1 - u],
                [H, 1],
              ]
            : [
                [-H, 0],
                [0, u],
                [H, 1],
              ];
        },
        X = line(w),
        Z = line(l),
        n = X.length;
      for (const [z, b] of Z)
        for (const [x, a] of X) {
          v.set(x0 + x, 0.0135, z0 + z).applyMatrix4(m);
          lay(v, 0.023);
          pos.push(v.x, v.y, v.z);
          uvs.push(right(a), b);
        }
      for (let j = 0; j < Z.length - 1; j++)
        for (let i = 0; i < n - 1; i++) {
          const k = o + j * n + i;
          idx.push(k, k + n, k + 1, k + 1, k + n, k + n + 1);
        }
    }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(uvs), 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  const m = clear({ map, lit: 0, specular: 0 }, "stain");
  const o = new Mesh(arrange(g), m);
  o.name = "stains";
  o.receiveShadow = true;
  o.renderOrder = 1;
  o.userData.unseen = true;
  return o;
}
