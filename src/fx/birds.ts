// A bird you can look at from two metres: a back that bends, wings with a wrist, a tail that opens to brake.
// Each one is shaped by the processor and moved by its own matrix, so that nothing smears when forty wings go off at once.
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  RGBAFormat,
  SRGBColorSpace,
  Sphere,
  Vector3,
  type MeshStandardNodeMaterial,
} from "three/webgpu";
import { arrange, solid, softly, type Soft } from "../core/matter.ts";
import { clamp, lerp, noise2, rng, smooth } from "../core/math.ts";

export type Species = "pigeon" | "gull";
/** From the tip of the tail to the tip of the bill: metres ahead and up, for a bird that stands, that pecks and that flies. */
const STAND = [
  -0.2, 0.055, -0.13, 0.075, -0.08, 0.095, -0.035, 0.108, 0.015, 0.12, 0.06, 0.14, 0.082, 0.172, 0.088, 0.205, 0.092, 0.232, 0.106, 0.242,
  0.122, 0.238, 0.142, 0.231,
];
const PECK = [
  -0.185, 0.14, -0.12, 0.131, -0.075, 0.124, -0.035, 0.118, 0.015, 0.112, 0.062, 0.1, 0.1, 0.08, 0.122, 0.056, 0.138, 0.036, 0.15, 0.026,
  0.16, 0.014, 0.168, 0.003,
];
const FLY = [
  -0.215, 0.1, -0.14, 0.1, -0.085, 0.1, -0.035, 0.1, 0.015, 0.1, 0.062, 0.102, 0.096, 0.108, 0.122, 0.114, 0.142, 0.118, 0.158, 0.118,
  0.174, 0.115, 0.194, 0.11,
];
/** Half width and half thickness at the same points. */
const WIDE = [0.03, 0.026, 0.036, 0.05, 0.056, 0.052, 0.036, 0.023, 0.021, 0.021, 0.006, 0.001],
  THICK = [0.004, 0.01, 0.028, 0.046, 0.054, 0.05, 0.036, 0.024, 0.022, 0.019, 0.006, 0.001];
const RINGS = WIDE.length,
  SIDES = 9,
  STATIONS = 5,
  CHORDS = 5;
/** Along an open wing: distance from the shoulder, chord, how far ahead its front edge is. */
const SPAN = [0, 0.065, 0.14, 0.235, 0.325],
  CHORD = [0.13, 0.13, 0.118, 0.088, 0.018],
  FRONT = [0.048, 0.075, 0.1, 0.045, -0.075],
  ACROSS = [0, 0.22, 0.5, 0.78, 1];
/** Where the stations of a folded wing lie on the body, in rings. */
const REST = [5, 4.1, 3, 1.9, 0.5];
const BODY = RINGS * SIDES,
  WING = STATIONS * CHORDS,
  LEG = 9,
  COUNT = BODY + WING * 2 + LEG * 2;

/** The feathers of a species: wing on the left half, back on the right one. */
function plumage(kind: Species): DataTexture {
  const N = 128,
    px = new Uint8Array(N * N * 4),
    r = rng(kind === "pigeon" ? 5 : 9),
    enc = (v: number) => 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * Math.pow(v, 1 / 2.4) - 0.055),
    grain = Array.from({ length: 64 }, () => r());
  for (let j = 0; j < N; j++)
    for (let i = 0; i < N; i++) {
      const o = (j * N + i) * 4;
      let c: number[];
      if (i < N / 2) {
        // u runs out along the wing, v from its front edge to the back
        const u = i / (N / 2 - 1),
          v = j / (N - 1),
          quill = Math.abs(((u * 22 + v * 1.6) % 1) - 0.5) * 2,
          lines = 1 - 0.28 * smooth(0.72, 1, quill) * smooth(0.35, 0.7, v),
          soft = 0.9 + 0.2 * noise2(u * 14, v * 11);
        if (kind === "pigeon") {
          // two dark bars cross the wing when it is folded: that is how people see it
          const lean = 0.13 * (0.5 - v),
            at = smooth(0.02, 0.14, v) * smooth(1, 0.93, v),
            bar = Math.max(smooth(0.042, 0.02, Math.abs(u - 0.47 - lean)), smooth(0.05, 0.025, Math.abs(u - 0.65 - lean))) * at,
            tip = smooth(0.78, 0.86, u + v * 0.03);
          c = [0.46, 0.465, 0.48].map(
            (x, k) => lerp(lerp(x, [0.04, 0.04, 0.045][k], bar * 0.95), [0.1, 0.102, 0.11][k], tip) * lines * soft,
          );
        } else {
          const tip = smooth(0.84, 0.9, u),
            rim = smooth(0.9, 0.96, v) * (1 - tip);
          c = [0.36, 0.38, 0.42].map((x, k) => lerp(lerp(x, 0.7, rim), [0.03, 0.03, 0.035][k], tip) * lines * soft);
        }
      } else {
        // u runs around the body, v from tail to bill
        const u = (i - N / 2) / (N / 2 - 1),
          v = j / (N - 1),
          top = Math.sin(u * Math.PI * 2),
          soft = 0.88 + 0.24 * noise2(u * 17, v * 26);
        if (kind === "pigeon") {
          const tail = smooth(0.075, 0.03, v),
            rump = smooth(0.12, 0.17, v) * smooth(0.27, 0.21, v) * smooth(-0.2, 0.5, top),
            neck = smooth(0.44, 0.54, v) * smooth(0.76, 0.68, v),
            head = smooth(0.7, 0.76, v),
            bill = smooth(0.87, 0.9, v),
            sheen = 0.5 + 0.5 * Math.sin(v * 46 + top * 2.2);
          c = [0.35, 0.355, 0.37].map((x) => lerp(x * 1.45, x, smooth(-0.55, 0.25, top)));
          /* pale underneath, and white over the tail: it is what one sees of them as they leave */ const put = (
            k: number,
            q: number[],
          ) => {
            c = c.map((x, n) => lerp(x, q[n], k));
          };
          put(tail * 0.9, [0.055, 0.058, 0.064]);
          put(rump * 0.9, [0.66, 0.665, 0.67]);
          put(neck, [lerp(0.045, 0.13, sheen), lerp(0.13, 0.055, sheen), lerp(0.085, 0.13, sheen)]);
          put(head, [0.115, 0.125, 0.155]);
          put(bill, [0.06, 0.055, 0.05]);
          const eye = smooth(0.024, 0.012, Math.hypot((((u + 0.5) % 0.5) - 0.44) * 0.8, v - 0.82));
          put(eye, [0.5, 0.14, 0.03]);
        } else {
          const back = smooth(0.0, 0.5, top) * smooth(0.16, 0.24, v) * smooth(0.55, 0.45, v),
            bill = smooth(0.87, 0.9, v);
          c = [0.72, 0.72, 0.7];
          c = c.map((x, k) => lerp(x, [0.36, 0.38, 0.42][k], back));
          c = c.map((x, k) => lerp(x, [0.62, 0.36, 0.05][k], bill));
        }
        c = c.map((x) => x * soft * (0.96 + 0.08 * grain[(i * 7 + j * 13) % 64]));
      }
      for (let k = 0; k < 3; k++) px[o + k] = enc(clamp(c[k], 0, 1));
      px[o + 3] = 255;
    }
  const t = new DataTexture(px, N, N, RGBAFormat);
  t.colorSpace = SRGBColorSpace;
  t.minFilter = LinearMipmapLinearFilter;
  t.magFilter = LinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  t.userData.shared = true;
  return t;
}
const coats = new Map<Species, MeshStandardNodeMaterial>();
const coat = (k: Species) => {
  let m = coats.get(k);
  if (!m) {
    coats.set(k, (m = solid({ map: plumage(k), rough: 0.82, specular: 0.16, fuzz: new Color(0.07, 0.07, 0.07) }, "feathers")));
    m.userData.shared = true;
  }
  return m;
};

export class Bird {
  readonly mesh: Mesh;
  readonly soft: Soft = softly();
  /** 0 standing, 1 head down on a crumb. */ peck = 0;
  /** 0 on its feet, 1 stretched in the air. */ air = 0;
  /** 0 folded, 1 open. */ open = 0;
  /** The beat of the wings in turns, and how wide it is in radians. */ beat = 0;
  reach = 0.8;
  /** The angle at which open wings rest: gliding. */ held = 0.12;
  /** How much the hand hangs below the arm: a pigeon keeps its wings flat, a gull is an M. */ droop = 0;
  /** How much the front edge stands above the back one, and how much broader the wing is drawn: seen from behind, or from far, a wing is a line. */ twist = 0;
  wide = 1;
  /** How much stouter the body is drawn: from far away it is what tells a bird from a boomerang. */ plump = 1;
  /** The tail as a fan: braking, turning. */ fan = 0;
  /** Neck pushed ahead while walking, metres. */ bob = 0;
  /** Steps, in turns. */ step = 0;
  stride = 0;
  private pos: Float32Array;
  private nor: Int16Array;
  private zy = new Float32Array(RINGS * 2);
  constructor(
    readonly kind: Species,
    readonly size = 1,
    tint = 0xffffff,
  ) {
    const uv = new Float32Array(COUNT * 2),
      idx: number[] = [];
    for (let r = 0; r < RINGS; r++)
      for (let i = 0; i < SIDES; i++) uv.set([0.505 + 0.49 * (i / (SIDES - 1)), clamp(r / (RINGS - 1), 0.01, 0.99)], (r * SIDES + i) * 2);
    for (let r = 0; r < RINGS - 1; r++)
      for (let i = 0; i < SIDES - 1; i++) {
        const a = r * SIDES + i;
        idx.push(a, a + 1, a + SIDES, a + SIDES, a + 1, a + SIDES + 1);
      }
    for (const w of [0, 1]) {
      const o = BODY + w * WING;
      for (let s = 0; s < STATIONS; s++)
        for (let c = 0; c < CHORDS; c++) {
          uv.set([0.008 + 0.484 * (SPAN[s] / SPAN[4]), lerp(0.01, 0.99, ACROSS[c])], (o + s * CHORDS + c) * 2);
          if (s < STATIONS - 1 && c < CHORDS - 1) {
            const a = o + s * CHORDS + c;
            idx.push(a, a + CHORDS, a + 1, a + 1, a + CHORDS, a + CHORDS + 1);
          }
        }
    }
    for (const l of [0, 1]) {
      const o = BODY + WING * 2 + l * LEG;
      for (let k = 0; k < 3; k++) {
        const n = (k + 1) % 3;
        idx.push(o + k, o + n, o + 3 + k, o + 3 + k, o + n, o + 3 + n);
      }
      idx.push(o + 6, o + 7, o + 8);
      for (let k = 0; k < LEG; k++) uv.set([0.625, 0.19], (o + k) * 2);
    }
    const g = new BufferGeometry(),
      red = new Float32Array(COUNT * 3).fill(1);
    if (kind === "pigeon") for (let k = BODY + WING * 2; k < COUNT; k++) red.set([1, 0.42, 0.3], k * 3);
    g.setAttribute("position", new BufferAttribute(new Float32Array(COUNT * 3), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(COUNT * 3), 3));
    g.setAttribute("uv", new BufferAttribute(uv, 2));
    g.setAttribute("color", new BufferAttribute(red, 3));
    g.setIndex(idx);
    arrange(g);
    this.pos = g.attributes.position.array as Float32Array;
    this.nor = g.attributes.normal.array as Int16Array;
    this.mesh = new Mesh(g, coat(kind));
    this.mesh.name = kind;
    g.boundingSphere = new Sphere(new Vector3(0, 0.12, 0), 0.62);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.scale.setScalar(size);
    this.mesh.userData.soft = this.soft;
    this.mesh.userData.tint = new Color(tint);
    this.mesh.userData.past = false;
    this.mesh.rotation.order = "YXZ";
    this.shape();
  }
  /** Writes the bird down as it is now. */
  shape() {
    const { pos, nor, zy, air, peck } = this,
      on = 1 - air,
      stand = on * (1 - peck),
      down = on * peck;
    for (let r = 0; r < RINGS; r++) {
      zy[r * 2] = STAND[r * 2] * stand + PECK[r * 2] * down + FLY[r * 2] * air + this.bob * smooth(5, 8, r);
      zy[r * 2 + 1] = STAND[r * 2 + 1] * stand + PECK[r * 2 + 1] * down + FLY[r * 2 + 1] * air;
    }
    for (let r = 0; r < RINGS; r++) {
      const a = Math.max(0, r - 1),
        b = Math.min(RINGS - 1, r + 1),
        dz = zy[b * 2] - zy[a * 2],
        dy = zy[b * 2 + 1] - zy[a * 2 + 1],
        l = Math.hypot(dz, dy) || 1,
        ny = dz / l,
        nz = -dy / l,
        w = WIDE[r] * (r < 2 ? 1 + this.fan * (r ? 0.9 : 2.1) : 1) * this.plump,
        t = THICK[r] * this.plump;
      for (let i = 0; i < SIDES; i++) {
        const q = (i / (SIDES - 1)) * Math.PI * 2,
          c = Math.cos(q),
          s = Math.sin(q),
          o = r * SIDES + i;
        pos[o * 3] = c * w;
        pos[o * 3 + 1] = zy[r * 2 + 1] + s * t * ny;
        pos[o * 3 + 2] = zy[r * 2] + s * t * nz;
        const m = 32767 / Math.hypot(c * t, s * w);
        nor[o * 4] = c * t * m;
        nor[o * 4 + 1] = s * w * ny * m;
        nor[o * 4 + 2] = s * w * nz * m;
      }
    }
    // down is quicker than up, and the hand always comes after the arm
    const turn = this.beat * Math.PI * 2,
      wave = (p: number) => Math.sin(p + 0.35 * Math.sin(p)),
      arm = this.held + this.reach * wave(turn),
      hand = arm + this.reach * 0.55 * wave(turn - 1.15) - 0.16 * this.reach - this.droop,
      push = this.reach * Math.cos(turn),
      flat = this.open;
    const drop = Math.sin(this.twist),
      back = Math.cos(this.twist);
    for (const w of [0, 1]) {
      const side = w ? -1 : 1,
        o = BODY + w * WING;
      let x = 0.03,
        y = zy[9] - 0.004;
      for (let s = 0; s < STATIONS; s++) {
        const len = s ? SPAN[s] - SPAN[s - 1] : 0,
          a = s <= 2 ? arm : hand;
        x += Math.cos(a) * len;
        y += Math.sin(a) * len;
        const k = REST[s],
          i = Math.min(RINGS - 2, Math.floor(k)),
          f = k - i,
          cz = lerp(zy[i * 2], zy[i * 2 + 2], f),
          cy = lerp(zy[i * 2 + 1], zy[i * 2 + 3], f),
          cw = lerp(WIDE[i], WIDE[i + 1], f) * 1.1 + 0.002,
          ct = lerp(THICK[i], THICK[i + 1], f) * 1.1 + 0.003;
        for (let c = 0; c < CHORDS; c++) {
          const v = ACROSS[c],
            round = 0.012 * Math.sin(Math.PI * Math.min(1, v * 1.5)),
            give = -push * 0.028 * v * v,
            q = lerp(-0.35, 1.45, v),
            p = (o + s * CHORDS + c) * 3;
          pos[p] = side * lerp(Math.cos(q) * cw, x - Math.sin(a) * (round + give), flat);
          pos[p + 1] = lerp(cy + Math.sin(q) * ct, y + Math.cos(a) * (round + give) + (0.4 - v) * CHORD[s] * this.wide * drop, flat);
          pos[p + 2] = lerp(cz - v * 0.012, 0.005 + FRONT[s] - v * CHORD[s] * this.wide * back, flat);
        }
      }
      for (let s = 0; s < STATIONS; s++)
        for (let c = 0; c < CHORDS; c++) {
          const at = (i: number, j: number) => (o + clamp(i, 0, STATIONS - 1) * CHORDS + clamp(j, 0, CHORDS - 1)) * 3,
            a = at(s - 1, c),
            b = at(s + 1, c),
            d = at(s, c - 1),
            e = at(s, c + 1),
            ux = pos[b] - pos[a],
            uy = pos[b + 1] - pos[a + 1],
            uz = pos[b + 2] - pos[a + 2],
            vx = pos[e] - pos[d],
            vy = pos[e + 1] - pos[d + 1],
            vz = pos[e + 2] - pos[d + 2];
          let nx = uy * vz - uz * vy,
            ny = uz * vx - ux * vz,
            nz = ux * vy - uy * vx;
          const m = 32767 / (Math.hypot(nx, ny, nz) || 1),
            n = (o + s * CHORDS + c) * 4;
          nor[n] = nx * m;
          nor[n + 1] = ny * m;
          nor[n + 2] = nz * m;
        }
    }
    for (const l of [0, 1]) {
      // tucked away in the air
      const side = l ? -1 : 1,
        o = BODY + WING * 2 + l * LEG,
        hip = lerp(zy[7], zy[9], 0.5) - 0.03,
        swing = Math.sin((this.step + l * 0.5) * Math.PI * 2) * this.stride * on,
        lift = Math.max(0, Math.cos((this.step + l * 0.5) * Math.PI * 2)) * this.stride * 0.6 * on,
        foot = lerp(0.002 + lift, hip, air),
        fz = lerp(0.012 + swing, -0.06, air);
      for (let k = 0; k < 3; k++) {
        const q = (k / 3) * Math.PI * 2,
          X = Math.cos(q) * 0.0036,
          Z = Math.sin(q) * 0.0036;
        pos.set([side * 0.022 + X, hip, 0.004 + Z], (o + k) * 3);
        pos.set([side * 0.022 + X, foot, fz + Z], (o + 3 + k) * 3);
        for (const n of [o + k, o + 3 + k]) {
          nor[n * 4] = Math.cos(q) * 32767;
          nor[n * 4 + 1] = 0;
          nor[n * 4 + 2] = Math.sin(q) * 32767;
        }
      }
      const s = 0.024 * on;
      pos.set([side * 0.022 - s * 0.7, foot, fz + s], (o + 6) * 3);
      pos.set([side * 0.022 + s * 0.7, foot, fz + s], (o + 7) * 3);
      pos.set([side * 0.022, foot, fz - s * 0.7], (o + 8) * 3);
      for (let k = 6; k < 9; k++) {
        nor[(o + k) * 4] = 0;
        nor[(o + k) * 4 + 1] = 32767;
        nor[(o + k) * 4 + 2] = 0;
      }
    }
    const g = this.mesh.geometry;
    g.attributes.position.needsUpdate = true;
    g.attributes.normal.needsUpdate = true;
  }
  dispose() {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
  }
}
