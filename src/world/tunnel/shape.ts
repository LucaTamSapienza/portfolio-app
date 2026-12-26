// The section of a tunnel and what it becomes when it is pulled along twelve metres of road, straight or bent.
import { BufferAttribute, BufferGeometry } from "three/webgpu";
import { HALF, MODULE, inside, type Bend } from "../bore.ts";

/** Vertical walls up to here, then half an ellipse. */
export const SPRING = 2.6,
  RISE = 2.9,
  CROWN = SPRING + RISE;
/** One lamp for every piece, in the middle of it: light and dark go by as you ride. */
export const LAMP_S = MODULE / 2,
  LAMP_Y = CROWN - 0.3,
  LAMP_LONG = 1.25,
  LAMP_WIDE = 0.3;
/** Width and height of the narrow walkway at the foot of the walls. */
export const KERB = 0.45,
  STEP = 0.17;

/** A point of the outline. `p` runs along it in metres, from the right edge of the road up, over and down to the left edge. */
export interface Point {
  x: number;
  y: number;
  nx: number;
  ny: number;
  p: number;
}
export function lining(n = 26): Point[] {
  const pts: [number, number][] = [
    [-HALF, STEP],
    [-HALF, 0.9],
    [-HALF, 1.8],
    [-HALF, SPRING],
  ];
  for (let i = 1; i < n; i++) {
    const a = Math.PI - (Math.PI * i) / n;
    pts.push([Math.cos(a) * HALF, SPRING + Math.sin(a) * RISE]);
  }
  pts.push([HALF, SPRING], [HALF, 1.8], [HALF, 0.9], [HALF, STEP]);
  let p = STEP;
  return pts.map(([x, y], i) => {
    if (i) p += Math.hypot(x - pts[i - 1][0], y - pts[i - 1][1]);
    const e = Math.max(0, y - SPRING),
      nx = -x / HALF ** 2,
      ny = -e / RISE ** 2,
      l = Math.hypot(nx, ny);
    return { x, y, nx: nx / l, ny: ny / l, p };
  });
}
/** Metres around the whole section, and without the road. */
export const LINING = (() => {
    const l = lining(200);
    return l[l.length - 1].p + STEP;
  })(),
  ROUND = LINING + HALF * 2;
/** Where a point of the vault falls on the outline: good enough to ask how much light there is. */
const near = (x: number, y: number) =>
  y < SPRING ? (x < 0 ? y : LINING - y) : SPRING + ((Math.atan2((y - SPRING) / RISE, -x / HALF) || 0) / Math.PI) * (LINING - 2 * SPRING);

/** Collects strips that follow the bend. Every vertex knows its place in a straight tunnel, so the shaders never see the curve. */
class Pull {
  private pos: number[] = [];
  private nor: number[] = [];
  private uv: number[] = [];
  private sect: number[] = [];
  private col: number[] = [];
  private idx: number[] = [];
  /** `plain` is the tone of what has no colour of its own: -1 for walls, -2 for the road. */
  constructor(
    readonly bend: Bend,
    readonly plain = 0,
  ) {}
  private put(s: number, x: number, y: number, nx: number, ny: number, ns: number, p: number, c: number[]) {
    const o = inside({ x: 0, z: 0, yaw: 0 }, this.bend, s, x),
      sn = Math.sin(o.yaw),
      cs = Math.cos(o.yaw);
    this.pos.push(o.x, y, o.z);
    this.nor.push(nx * cs + ns * sn, ny, -nx * sn + ns * cs);
    this.uv.push(s, p);
    this.sect.push(x, y, this.bend);
    this.col.push(...c);
  }
  strip(pts: Point[], rows = 8, from = 0, to = MODULE, c = [1, 1, 1, this.plain]) {
    const base = this.pos.length / 3,
      w = pts.length;
    for (let j = 0; j <= rows; j++)
      pts.forEach((q, i) => {
        this.put(from + ((to - from) * j) / rows, q.x, q.y, q.nx, q.ny, 0, q.p, c);
        if (i && j) {
          const a = base + (j - 1) * w + i - 1,
            b = a + w;
          this.idx.push(a, a + 1, b, b, a + 1, b + 1);
        }
      });
    return this;
  }
  flat(a: [number, number], b: [number, number], nx: number, ny: number, p0: number, p1: number) {
    return this.strip([
      { x: a[0], y: a[1], nx, ny, p: p0 },
      { x: b[0], y: b[1], nx, ny, p: p1 },
    ]);
  }
  /** A box that follows the bend: cables, trays, lamps. The fourth number of the colour says how much it glows. */
  box(x: number, y: number, w: number, h: number, c: number[], from = 0, to = MODULE, rows = 6) {
    const q = [
        [x - w / 2, y - h / 2],
        [x + w / 2, y - h / 2],
        [x + w / 2, y + h / 2],
        [x - w / 2, y + h / 2],
      ],
      P = near(x, y);
    for (let k = 0; k < 4; k++) {
      const a = q[k],
        b = q[(k + 1) % 4],
        l = Math.hypot(b[0] - a[0], b[1] - a[1]),
        nx = (b[1] - a[1]) / l,
        ny = -(b[0] - a[0]) / l;
      this.strip(
        [
          { x: a[0], y: a[1], nx, ny, p: P },
          { x: b[0], y: b[1], nx, ny, p: P },
        ],
        rows,
        from,
        to,
        c,
      );
    }
    if (to - from < MODULE)
      for (const [s, d] of [
        [from, -1],
        [to, 1],
      ] as const) {
        const base = this.pos.length / 3;
        for (const v of q) this.put(s, v[0], v[1], 0, 0, d, P, c);
        if (d > 0) this.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
        else this.idx.push(base, base + 2, base + 1, base, base + 3, base + 2);
      }
    return this;
  }
  /** A tube along the road, closed by dark discs: fans. */
  tube(x: number, y: number, r: number, c: number[], from: number, to: number, sides = 18) {
    const P = near(x, y),
      ring = Array.from({ length: sides + 1 }, (_, i) => {
        const a = (i / sides) * Math.PI * 2;
        return { x: x + Math.cos(a) * r, y: y + Math.sin(a) * r, nx: Math.cos(a), ny: Math.sin(a), p: P };
      });
    this.strip(ring, 2, from, to, c);
    for (const [s, d] of [
      [from + 0.12, -1],
      [to - 0.12, 1],
    ] as const) {
      const base = this.pos.length / 3;
      this.put(s, x, y, 0, 0, d, P, [0.02, 0.02, 0.02, 0]);
      for (const v of ring) this.put(s, x + (v.x - x) * 0.93, y + (v.y - y) * 0.93, 0, 0, d, P, [0.03, 0.03, 0.03, 0]);
      for (let i = 1; i <= sides; i++) d > 0 ? this.idx.push(base, base + i, base + i + 1) : this.idx.push(base, base + i + 1, base + i);
    }
    return this;
  }
  done() {
    const g = new BufferGeometry(),
      set = (n: string, a: number[], k: number) => g.setAttribute(n, new BufferAttribute(new Float32Array(a), k));
    set("position", this.pos, 3);
    set("normal", this.nor, 3);
    set("uv", this.uv, 2);
    set("sect", this.sect, 3);
    set("tone", this.col, 4);
    g.setIndex(this.idx);
    return g;
  }
}

const E = HALF - KERB;
/** Walls, vault and the two walkways. */
export const walls = (b: Bend) =>
  new Pull(b, -1)
    .strip(lining())
    .flat([-E, STEP], [-HALF, STEP], 0, 1, -0.28, 0.1)
    .flat([-E, 0], [-E, STEP], 1, 0, -0.45, -0.28)
    .flat([HALF, STEP], [E, STEP], 0, 1, LINING - 0.1, LINING + 0.28)
    .flat([E, STEP], [E, 0], -1, 0, LINING + 0.28, LINING + 0.45)
    .done();
const lane = (y: number): Point[] =>
  Array.from({ length: 7 }, (_, i) => {
    const x = E - (2 * E * i) / 6;
    return { x, y, nx: 0, ny: 1, p: LINING + (HALF - x) };
  });
/** A tongue goes on under whatever comes before: a finger of air between two roads is a line of sky across the ground. */
export const road = (b: Bend) => new Pull(b, -2).strip(lane(0)).strip(lane(-0.025), 1, -0.5, 0.02).done();
/** What hangs from the vault and runs along the walls. */
export function iron(b: Bend) {
  const g = new Pull(b),
    zinc = [0.3, 0.3, 0.29, 0],
    dark = [0.05, 0.05, 0.05, 0],
    [a, z] = [LAMP_S - LAMP_LONG / 2, LAMP_S + LAMP_LONG / 2];
  g.box(0, LAMP_Y + 0.085, LAMP_WIDE + 0.12, 0.15, [0.2, 0.2, 0.2, 0], a - 0.08, z + 0.08, 2).box(
    0,
    LAMP_Y,
    LAMP_WIDE,
    0.03,
    [1, 1, 1, 1],
    a,
    z,
    2,
  );
  for (const s of [a + 0.1, z - 0.1]) g.box(0, LAMP_Y + 0.24, 0.03, 0.2, zinc, s - 0.015, s + 0.015, 1);
  g.box(0.6, CROWN - 0.12, 0.2, 0.05, [0.12, 0.12, 0.115, 0])
    .box(0.6, CROWN - 0.075, 0.15, 0.05, dark)
    .box(-0.5, CROWN - 0.08, 0.06, 0.06, dark);
  for (const side of [-1, 1]) {
    for (const [y, w] of [
      [3.34, 0.06],
      [3.43, 0.045],
      [3.5, 0.045],
    ])
      g.box(side * (HALF * Math.sqrt(1 - ((y - SPRING) / RISE) ** 2) - 0.05), y, w, w, dark);
    for (const s of [3, 9]) g.box(side * (E + 0.005), 0.1, 0.02, 0.055, [1, 0.42, 0.04, 0.02], s - 0.06, s + 0.06, 1);
  }
  return g.done();
}
/** A pair of fans, for one piece in four. */
export const fans = (b: Bend) => {
  const g = new Pull(b);
  for (const x of [-1.75, 1.75]) {
    g.tube(x, 4.62, 0.34, [0.34, 0.34, 0.33, 0], 1.6, 4.1);
    for (const s of [2, 3.7]) g.box(x, 5.08, 0.05, 0.3, [0.2, 0.2, 0.2, 0], s - 0.03, s + 0.03, 1);
  }
  return g.done();
};
