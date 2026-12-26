// A keyboard as wide as a road, set into it between two rows of basalt. Seven steps to the octave and the black ones in
// their place, so any pianist can find middle C. Every key turns on a hinge at its far end, as in the real thing.
import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  Color,
  Group,
  Mesh,
  PlaneGeometry,
  RepeatWrapping,
  SRGBColorSpace,
} from "three/webgpu";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { arrange, clear, lacquer, solid, type Soft } from "../core/matter.ts";
import { clamp, rng, smooth } from "../core/math.ts";

/** From G4 to D6: what a cat needs for the theme she is going to play. */
const WHITE = [67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84, 86];
/** Black keys, and how many white ones they have on their left. */
const BLACK: [number, number][] = [
  [68, 1],
  [70, 2],
  [73, 4],
  [75, 5],
  [78, 7],
  [80, 8],
  [82, 9],
  [85, 11],
];
const PITCH = 0.425,
  GAP = 0.0065,
  LONG = 4,
  SHORT = 2.45,
  THIN = 0.235;
/** How far it stands above the road, how much a key goes down, how long the slope of stones is. */
const TOP = 0.05,
  SINK = 0.034,
  PROUD = 0.036,
  SLOPE = 0.36,
  CHEEK = 0.13;
export const HALF = (PITCH * WHITE.length) / 2;

interface Key {
  note: number;
  black: boolean;
  /** Metres to the left of the middle. */ u: number;
  hinge: Group;
  want: number;
  at: number;
  v: number;
  travel: number;
}

/** A slab with softened edges, seen from above and from the sides. `shade` darkens it a little, for things made by hand. */
function slab(
  w: number,
  h: number,
  d: number,
  b: number,
  at: [number, number, number],
  uv: (x: number, z: number) => [number, number],
  shade = 1,
  turn = 0,
): BufferGeometry {
  const P: number[] = [],
    N: number[] = [],
    T: number[] = [],
    C: number[] = [],
    I: number[] = [],
    s = Math.sin(turn),
    c = Math.cos(turn),
    x = w / 2,
    z = d / 2;
  const put = (px: number, py: number, pz: number, nx: number, ny: number, nz: number) => {
    const X = at[0] + px * c + pz * s,
      Z = at[2] - px * s + pz * c;
    P.push(X, at[1] + py, Z);
    N.push(nx * c + nz * s, ny, -nx * s + nz * c);
    T.push(...uv(X, Z));
    C.push(shade, shade, shade);
    return P.length / 3 - 1;
  };
  const quad = (a: number, e: number, f: number, g: number) => I.push(a, e, f, a, f, g);
  quad(put(-x + b, h, -z + b, 0, 1, 0), put(-x + b, h, z - b, 0, 1, 0), put(x - b, h, z - b, 0, 1, 0), put(x - b, h, -z + b, 0, 1, 0));
  for (const [nx, nz] of [
    [0, 1],
    [1, 0],
    [0, -1],
    [-1, 0],
  ]) {
    const along = nx ? z : x,
      out = nx ? x : z,
      tx = nz,
      tz = -nx,
      e = (k: number, o: number, y: number, up: number) => put(tx * k + nx * o, y, tz * k + nz * o, nx * (1 - up), up, nz * (1 - up));
    const a = e(-(along - b), out - b, h, 1),
      q = e(along - b, out - b, h, 1),
      r = e(along, out, h - b, 0),
      t = e(-along, out, h - b, 0);
    quad(a, t, r, q);
    quad(e(-along, out, h - b, 0), e(-along, out, 0, 0), e(along, out, 0, 0), e(along, out, h - b, 0));
  }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(P), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array(N), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(T), 2));
  g.setAttribute("color", new BufferAttribute(new Float32Array(C), 3));
  g.setIndex(I);
  return g;
}

/** A black key: sides that lean in, a head almost upright, every edge rounded by hands. Two centimetres of its front are what catches the light. */
function sharp(w: number, h: number, d: number, uv: (x: number, z: number) => [number, number]): BufferGeometry {
  const P: number[] = [],
    N: number[] = [],
    T: number[] = [],
    C: number[] = [],
    I: number[] = [],
    R = 0.012,
    turns = 5; // [height, how far in, what a normal owes to the sky], from the bed to the top
  const rings: [number, number, number][] = [
      [0, 0, 0.05],
      [h - 0.02, 0.004, 0.08],
      [h - 0.009, 0.009, 0.3],
      [h - 0.003, 0.015, 0.7],
      [h, 0.024, 1],
    ],
    loop: [number, number, number, number][] = [];
  for (const [sx, sz, a0] of [
    [1, 1, 0],
    [-1, 1, 1],
    [-1, -1, 2],
    [1, -1, 3],
  ])
    for (let i = 0; i <= turns; i++) {
      const a = ((a0 + i / turns) * Math.PI) / 2;
      loop.push([sx, sz, Math.cos(a), Math.sin(a)]);
    }
  const n = loop.length;
  rings.forEach(([y, inset, up]) => {
    for (const [sx, sz, c, s] of loop) {
      const front = sz < 0 ? inset * 1.9 : inset,
        x = sx * (w / 2 - inset - R) + c * R,
        z = sz * (d / 2 - R) - sz * front + s * R - d / 2;
      P.push(x, y, z);
      N.push(c * Math.sqrt(1 - up * up), up, s * Math.sqrt(1 - up * up));
      T.push(...uv(x, z));
      C.push(1, 1, 1);
    }
  });
  for (let r = 0; r < rings.length - 1; r++)
    for (let i = 0; i < n; i++) {
      const a = r * n + i,
        b = r * n + ((i + 1) % n);
      I.push(a, a + n, b, b, a + n, b + n);
    }
  const top = (rings.length - 1) * n;
  for (let i = 1; i < n - 1; i++) I.push(top, top + i + 1, top + i);
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(P), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array(N), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(T), 2));
  g.setAttribute("color", new BufferAttribute(new Float32Array(C), 3));
  g.setIndex(I);
  return g;
}

/** Enamel that has had a road over it: rubber where the wheels pass, dust in the corners, the odd scratch. */
function enamel() {
  const c = document.createElement("canvas"),
    x = c.getContext("2d")!,
    n = (c.width = c.height = 1024),
    r = rng(30);
  x.fillStyle = "#e6e1d3";
  x.fillRect(0, 0, n, n);
  for (let i = 0; i < 260; i++) {
    const s = 20 + r() * 190,
      u = r() * n,
      v = r() * n,
      g = x.createRadialGradient(u, v, 0, u, v, s),
      k = r() < 0.6 ? "118,106,84" : "250,247,238";
    g.addColorStop(0, `rgba(${k},${0.04 + r() * 0.07})`);
    g.addColorStop(1, `rgba(${k},0)`);
    x.fillStyle = g;
    x.fillRect(0, 0, n, n);
  }
  // tyres run along the keys; most of them keep to the two sides of the road
  for (let i = 0; i < 46; i++) {
    const lane = (r() < 0.5 ? 0.26 : 0.74) + (r() < 0.5 ? -0.13 : 0.13) + (r() - 0.5) * 0.1,
      w = 8 + r() * 30,
      u = lane * n;
    x.strokeStyle = `rgba(38,35,32,${0.02 + r() * 0.075})`;
    x.lineWidth = w;
    x.beginPath();
    x.moveTo(u, -9);
    x.bezierCurveTo(u + (r() - 0.5) * 70, n * 0.3, u + (r() - 0.5) * 70, n * 0.7, u + (r() - 0.5) * 50, n + 9);
    x.stroke();
  }
  for (let i = 0; i < 900; i++) {
    const u = r() * n,
      v = r() * n,
      a = (r() - 0.5) * 0.9 + (r() < 0.2 ? 1.5 : 0),
      l = 4 + r() ** 3 * 110;
    x.strokeStyle = `rgba(${r() < 0.7 ? "70,62,52" : "255,253,246"},${0.05 + r() * 0.16})`;
    x.lineWidth = 0.5 + r() * 0.9;
    x.beginPath();
    x.moveTo(u, v);
    x.lineTo(u + Math.sin(a) * l, v + Math.cos(a) * l);
    x.stroke();
  }
  for (let i = 0; i < 2600; i++) {
    x.fillStyle = `rgba(58,50,40,${0.05 + r() * 0.3})`;
    x.beginPath();
    x.arc(r() * n, r() * n, 0.4 + r() ** 4 * 2.6, 0, 7);
    x.fill();
  }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
/** The bit of sky that a wheel, a foot or a cat takes away from what is under it. */
function shade() {
  const c = document.createElement("canvas"),
    x = c.getContext("2d")!;
  c.width = c.height = 64;
  const g = x.createRadialGradient(32, 32, 2, 32, 32, 31);
  g.addColorStop(0, "rgba(2,2,3,.8)");
  g.addColorStop(0.35, "rgba(2,2,3,.45)");
  g.addColorStop(1, "rgba(2,2,3,0)");
  x.fillStyle = g;
  x.fillRect(0, 0, 64, 64);
  return new CanvasTexture(c);
}
/** The dark that gathers round the foot of a black key: tight against it, longer in front of its head. */
function foot() {
  const c = document.createElement("canvas"),
    x = c.getContext("2d")!,
    w = (c.width = 96),
    h = (c.height = 512),
    im = x.createImageData(w, h),
    W = THIN + 0.11,
    D = SHORT + 0.1;
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      // the top of the picture is the end towards the rider: `q` metres from there, and the head of the key stands at 0.078
      const side = Math.abs(((i + 0.5) / w - 0.5) * W),
        q = ((j + 0.5) / h) * D,
        out = Math.max(side - THIN / 2, 0),
        front = Math.max(D / 2 - SHORT / 2 + 0.028 - q, 0),
        far = Math.hypot(out / 0.8, front / 1.7),
        edge = clamp(q / 0.02, 0, 1) * clamp((D - q) / 0.03, 0, 1) * clamp((W / 2 - side) / 0.02, 0, 1);
      im.data.set([2, 2, 3, 255 * edge * clamp(0.62 * Math.exp(-far / 0.008) + 0.42 * Math.exp(-far / 0.024), 0, 0.9)], (j * w + i) * 4);
    }
  x.putImageData(im, 0, 0);
  return new CanvasTexture(c);
}
/** What a palm would feel on any of it: direction of the bumps in red and green, light and dark of the grain in blue. */
function grit() {
  const n = 128,
    h = new Float32Array(n * n),
    r = rng(7),
    at = (x: number, y: number) => ((y + n) % n) * n + ((x + n) % n);
  for (const [k, a] of [
    [1, 0.45],
    [2, 0.5],
    [5, 0.6],
    [11, 0.5],
  ] as const) {
    const m = Math.ceil(n / k),
      q = Float32Array.from({ length: m * m }, () => r() - 0.5);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const u = (x / n) * m,
          v = (y / n) * m,
          i = Math.floor(u),
          j = Math.floor(v),
          f = smooth(0, 1, u - i),
          g = smooth(0, 1, v - j),
          p = (e: number, d: number) => q[((j + d) % m) * m + ((i + e) % m)];
        h[at(x, y)] += a * ((p(0, 0) * (1 - f) + p(1, 0) * f) * (1 - g) + (p(0, 1) * (1 - f) + p(1, 1) * f) * g);
      }
  }
  const c = document.createElement("canvas"),
    x = c.getContext("2d")!;
  c.width = c.height = n;
  const d = x.createImageData(n, n);
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const o = at(i, j) * 4;
      d.data[o] = 128 + clamp(h[at(i - 1, j)] - h[at(i + 1, j)], -0.5, 0.5) * 240;
      d.data[o + 1] = 128 + clamp(h[at(i, j - 1)] - h[at(i, j + 1)], -0.5, 0.5) * 240;
      d.data[o + 2] = 128 + clamp(h[at(i, j)], -0.6, 0.6) * 150;
      d.data[o + 3] = 255;
    }
  x.putImageData(d, 0, 0);
  const t = new CanvasTexture(c);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.anisotropy = 4;
  return t;
}

/** The whole thing, lying along its own +z, with the lowest key on the left of whoever rides that way. */
export class Keyboard {
  readonly root = new Group();
  readonly keys: Key[] = [];
  private stains = new Map<string, Mesh>();
  private stain = clear({ map: shade(), rough: 1, specular: 0 }, "glass_shade");
  constructor(soft: Soft | undefined, fine: boolean) {
    const grain = grit(),
      wear = enamel(),
      on = (x: number, z: number): [number, number] => [0.5 - x / (HALF * 2), z / LONG + 0.5],
      r = rng(1685);
    const ivory = solid(
        {
          map: wear,
          rough: 0.36,
          /* with the sun in front they are a mirror as wide as the road: at full strength it burnt the paws of who was sitting on it */ specular: 0.3,
          weave: grain,
          weaves: 26,
          relief: 0.05,
          thread: 0.04,
        },
        "ivory",
      ),
      ebony = solid(
        { map: wear, color: new Color(0.02, 0.019, 0.02), rough: 0.5, specular: 0.14, weave: grain, weaves: 26, relief: 0.05, thread: 0.1 },
        "ebony",
      );
    const add = (g: BufferGeometry, m: Mesh["material"], to: Group = this.root) => {
      const o = new Mesh(arrange(g), m);
      o.receiveShadow = true;
      o.castShadow = true;
      if (soft) o.userData.soft = soft;
      to.add(o);
      return o;
    };
    const key = (note: number, u: number, black: boolean) => {
      const hinge = new Group(),
        d = black ? SHORT : LONG;
      hinge.position.set(u, 0, LONG / 2);
      this.root.add(hinge);
      const g = black
        ? sharp(THIN, TOP + PROUD, d, (x, z) => on(x + u, z + LONG / 2))
        : slab(PITCH - GAP, TOP, d, 0.011, [0, 0, -d / 2], (x, z) => on(x + u, z + LONG / 2), 0.965 + r() * 0.035);
      add(g, black ? ebony : ivory, hinge);
      this.keys.push({ note, black, u, hinge, want: 0, at: 0, v: 0, travel: (black ? SINK * 0.72 : SINK) / d });
    };
    WHITE.forEach((n, i) => key(n, HALF - (i + 0.5) * PITCH, false));
    BLACK.forEach(([n, i]) => key(n, HALF - i * PITCH, true));
    // drawn on the white ones, so it stays when a black one goes down
    const feet = BLACK.map(([, i]) => {
        const p = new PlaneGeometry(THIN + 0.11, SHORT + 0.1);
        p.rotateX(-Math.PI / 2);
        p.translate(HALF - i * PITCH, TOP + 0.0015, LONG / 2 - SHORT / 2 - 0.028);
        return p;
      }),
      dark = add(mergeGeometries(feet, false)!, clear({ map: foot(), rough: 1, specular: 0 }, "glass_shade"));
    dark.castShadow = false;
    dark.renderOrder = 1;
    // the dark under the keys, the strip of red felt behind them, and the two lacquered ends
    add(slab(HALF * 2 + 0.02, 0.008, LONG + 0.09, 0.001, [0, 0, 0.03], on), solid({ color: 0x060606, rough: 1, specular: 0 }, "pit"));
    add(
      slab(HALF * 2 + 0.02, TOP + 0.004, 0.055, 0.008, [0, 0, LONG / 2 + 0.036], (x, z) => [x * 6, z * 6]),
      solid({ color: 0x8c0d18, rough: 1, specular: 0.2, weave: grain, weaves: 1.4, relief: 0.4, thread: 0.5 }, "felt"),
    );
    const black = lacquer(
      { color: 0x0a0a0b, rough: 0.5, specular: 0.4, coat: 0.45, coatRough: 0.12, weave: grain, weaves: 3, relief: 0.012 },
      "paint",
    );
    for (const s of [-1, 1])
      add(
        slab(CHEEK, TOP + 0.03, LONG + 0.12, 0.02, [s * (HALF + 0.012 + CHEEK / 2), 0, 0.03], (x, z) => [x, z]),
        black,
      );
    // basalt from the quarries south of the city, the stone Rome is paved with: three rows up, three rows down
    const stones: BufferGeometry[] = [],
      rows = 3,
      step = SLOPE / rows,
      wide = HALF + CHEEK + 0.02,
      n = fine ? Math.round((wide * 2) / 0.112) : Math.round((wide * 2) / 0.23);
    for (const s of [-1, 1])
      for (let k = 0; k < rows; k++)
        for (let i = 0; i < n; i++) {
          const w = (wide * 2) / n,
            x = -wide + (i + 0.5) * w + (k % 2 ? w * 0.28 : -w * 0.06) * (i > 0 && i < n - 1 ? 1 : 0),
            z = s * (LONG / 2 + (s > 0 ? 0.07 : 0.012) + (k + 0.5) * step),
            h = TOP * (1 - (k + 0.42) / rows) + 0.004 + r() * 0.006;
          stones.push(
            slab(
              w - 0.008 - r() * 0.006,
              h,
              step - 0.008 - r() * 0.006,
              0.012 + r() * 0.004,
              [x, 0, z],
              (a, b) => [a * 2.4 + i * 0.37, b * 2.4 + k * 0.61],
              0.55 + r() * 0.45,
              (r() - 0.5) * 0.09,
            ),
          );
        }
    add(
      mergeGeometries(stones, false)!,
      solid({ color: new Color(0.105, 0.102, 0.1), rough: 0.68, weave: grain, weaves: 1.6, relief: 0.42, thread: 0.55 }, "basalt"),
    );
    for (const s of [-1, 1])
      add(
        slab(wide * 2, 0.007, SLOPE + 0.01, 0.002, [0, 0, s * (LONG / 2 + (s > 0 ? 0.07 : 0.012) + SLOPE / 2)], (x, z) => [x * 2, z * 2]),
        solid({ color: 0x3a332a, rough: 1, weave: grain, weaves: 3, relief: 0.3, thread: 0.6 }, "mortar"),
      );
  }
  /** Darkens the keys under somebody: `w` by `d` metres, turned by `yaw`. Nothing when they are elsewhere. `k`: how dark, for what comes closer and goes away again: a shadow that
   *  leaves gets faint, not small. `bed`: it lies on the white ones whatever is above it, because a sheet at the height of a black key is a line in the air over its neighbours. */
  darken(who: string, u = 9, v = 9, w = 0, d = 0, yaw = 0, k = 1, bed = false) {
    let o = this.stains.get(who);
    const on = Math.abs(u) < HALF && Math.abs(v) < LONG / 2;
    if (!o) {
      if (!on) return;
      const g = new PlaneGeometry(1, 1);
      g.rotateX(-Math.PI / 2);
      o = new Mesh(
        arrange(g),
        k === 1 && !bed ? this.stain : clear({ map: this.stain.userData.look.map, rough: 1, specular: 0 }, "glass_shade"),
      );
      o.receiveShadow = false;
      o.renderOrder = 1;
      this.stains.set(who, o);
      this.root.add(o);
    }
    o.visible = on;
    if (on) {
      if (o.material !== this.stain) (o.material as typeof this.stain).userData.look.opacity = k;
      o.position.set(u, TOP + 0.0022 + (bed ? 0 : this.top(u, v)), v);
      o.rotation.y = yaw;
      o.scale.set(w, 1, d);
    }
  }
  /** What stands under a point besides the bed of the keys: a black key is higher, a pressed one lower. */
  top(u: number, v: number) {
    const i = this.under(u, v);
    if (i < 0) return 0;
    const k = this.keys[i];
    return (k.black ? PROUD : 0) - k.at * k.travel * (LONG / 2 - v);
  }
  /** Which key is under a point of the keyboard, or -1. `u` to the left, `v` ahead. */
  under(u: number, v: number) {
    if (Math.abs(v) > LONG / 2 || Math.abs(u) >= HALF) return -1;
    if (v > LONG / 2 - SHORT) {
      const b = this.keys.findIndex((k) => k.black && Math.abs(k.u - u) < THIN / 2);
      if (b >= 0) return b;
    }
    return clamp(Math.floor((HALF - u) / PITCH), 0, WHITE.length - 1);
  }
  of(note: number) {
    return this.keys.findIndex((k) => k.note === note);
  }
  /** Height above the road, for wheels and feet. */
  static rise(u: number, v: number) {
    return Math.abs(u) > HALF + CHEEK + 0.02 ? 0 : TOP * clamp((LONG / 2 + SLOPE - Math.abs(v)) / SLOPE, 0, 1);
  }
  /** A key goes down at once and comes back with a small bounce. True while something still moves. */
  update(dt: number) {
    let busy = false;
    for (const k of this.keys) {
      if (k.want === k.at && k.v === 0) continue;
      busy = true;
      const n = Math.ceil(dt / 0.004),
        h = dt / n,
        stiff = k.want > k.at ? 5200 : 1500;
      for (let i = 0; i < n; i++) {
        k.v += (stiff * (k.want - k.at) - 2 * 0.62 * Math.sqrt(stiff) * k.v) * h;
        k.at += k.v * h;
        if (k.at > 1) {
          k.at = 1;
          k.v = Math.min(0, k.v * -0.2);
        }
      }
      if (Math.abs(k.want - k.at) < 1e-3 && Math.abs(k.v) < 0.02) {
        k.at = k.want;
        k.v = 0;
      }
      k.hinge.rotation.x = -k.at * k.travel;
    }
    return busy;
  }
}
