// Rome is never empty. A handful of people in each place, each with something to do: a dog that wants to go out at dawn, a carpet
// that has waited since spring, a shop to close, a wall one photographs even at night. They mind their own business, turn round
// when a scooter goes by, and step aside if it comes for them.
import { BufferAttribute, BufferGeometry, Matrix4, Mesh, type Object3D, type PerspectiveCamera, Vector3 } from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { Folk, Gang, Person, Things, Traces } from "../actors/folk.ts";
import { softAt } from "../actors/lit.ts";
import { arrange, solid } from "../core/matter.ts";
import { clamp, damp, dampAngle, lerp, smooth } from "../core/math.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import { Route, type P2 } from "../world/layout.ts";
import type { Place } from "../world/place.ts";
import { stains } from "../world/stains.ts";
import { MIRRORED, STATIC, asStatic } from "../world/sun.ts";
import { at, words } from "./kit.ts";
import { WHO, type Go, type Stay } from "./who.ts";

type RGB = readonly [number, number, number];

/** Moves done on a seat. */
const SITS = /^(step|seat|perch)/;
/** Metres beyond which nobody is drawn, and within which one sees a nose: on a computer, on a phone. */
/** By day somebody further than this is a crumb in the haze; at night they stand against the lamps. */
const SEEN = [120, 34],
  BY_DAY = 80,
  NOSE = [16, 4.5],
  CROWD = [99, 7],
  /** Posts and bins that a wet square shows at once. */ POSTS = 40;

/** Half a tree pit with the stones around it, and half of who walks past: nobody crosses one in his good shoes. */
const PIT = 1;
/** The way he would go with his eyes open: poles, trees and bins stand where they stand. */
function round(place: Place, path: P2[], side: number): Route {
  const pits = place.plan.props.filter((p) => p.type === "pine"),
    hit = (x: number, z: number) => place.walls.hit(x, z, 0.36) || pits.some((p) => Math.abs(p.x - x) < PIT && Math.abs(p.z - z) < PIT);
  const r = new Route(path),
    n = Math.max(2, Math.round(r.length / 0.4)),
    q = Array.from({ length: n + 1 }, (_, i) => {
      const a = r.at((i / n) * r.length);
      return [a.x, a.z, Math.cos(a.yaw), -Math.sin(a.yaw)];
    }),
    off = q.map(() => 0);
  for (let k = 0; k < 14; k++) {
    q.forEach(([x, z, cx, cz], i) => {
      const at = (o: number) => hit(x + cx * (side + o), z + cz * (side + o));
      if (!at(off[i])) return;
      for (let d = 0.06; d < 1.4; d += 0.06) {
        const s = off[i] < 0 ? -1 : 1;
        if (!at(off[i] + s * d)) {
          off[i] += s * d;
          return;
        }
        if (!at(off[i] - s * d)) {
          off[i] -= s * d;
          return;
        }
      }
    });
    if (k < 13) for (let i = 1; i < n; i++) off[i] = off[i] * 0.4 + (off[i - 1] + off[i + 1]) * 0.3;
  }
  return new Route(q.map(([x, z, cx, cz], i): P2 => [x + cx * off[i], z + cz * off[i]]));
}
/** A stranger is a figure at seven metres and a mannequin at three. Whoever would come into the picture closer than that does not
 *  come into it: he is somewhere else until the eye has looked away. Nobody goes out like a lamp in front of the viewer. */
const CLOSE = 6.5;
export class Discretion {
  /** In the picture, and not there. */
  away = false;
  private was = false;
  private v = new Vector3();
  /** `cut`: the eye has jumped, so everything in the picture has just come into it. */
  see(cam: PerspectiveCamera, cut: boolean, x: number, y: number, z: number, wide = 0.45): boolean {
    const v = this.v.set(x, y + 1, z).applyMatrix4(cam.matrixWorldInverse),
      up = Math.tan((cam.fov * Math.PI) / 360) / cam.zoom,
      d = -v.z,
      inside = d > -wide && Math.abs(v.x) < d * up * cam.aspect + wide && Math.abs(v.y) < d * up + 1.2;
    if (!inside) this.away = false;
    else if (!this.was || cut) this.away = v.length() < CLOSE;
    this.was = inside;
    return inside;
  }
}
class Walker {
  readonly route: Route;
  s: number;
  v = 0;
  aside = 0;
  private yaw = 0;
  gone = false;
  /** Straight towards the eye, and nearly there: he stops to look at something. */ hold = false;
  private start = false;
  constructor(
    readonly him: Person,
    readonly who: Go,
    place: Place,
  ) {
    this.route = round(place, who.path, who.side ?? 0);
    this.s = who.ahead ?? 0;
    this.start = !who.from;
  }
  step(dt: number, place: Place, bx: number, bz: number, bvx: number, bvz: number, soon: number) {
    const p = this.him,
      w = this.who;
    if (!this.start) {
      const a = this.route.at(this.s);
      if (Math.hypot(a.x - bx, a.z - bz) < w.from!) this.start = true;
      else {
        this.set(place, 0);
        if (!w.kit) p.does("wait", 0.1);
        p.step(dt);
        return;
      }
    }
    // somebody is coming: where will he be in a moment, and on which side of me
    const dx = p.x - bx,
      dz = p.z - bz,
      v2 = bvx * bvx + bvz * bvz,
      t = v2 > 0.5 ? clamp((dx * bvx + dz * bvz) / v2, 0, 2.4) : 0,
      nx = dx - bvx * t,
      nz = dz - bvz * t,
      miss = Math.hypot(nx, nz),
      danger = smooth(1.5, 0.7, miss) * smooth(2.4, 1.6, t),
      c = Math.cos(this.yaw),
      s = Math.sin(this.yaw),
      side = nx * c - nz * s >= 0 ? 1 : -1;
    const home = w.side ?? 0,
      want = danger > 0.05 ? this.aside + side * 0.9 * danger : 0,
      next = damp(this.aside, clamp(want, -1.4, 1.4), danger > 0.05 ? 4.5 : 0.8, dt),
      a = this.route.at(this.s),
      ax = a.x + c * (home + next),
      az = a.z - s * (home + next);
    if (danger < 0.05 || !place.walls.hit(ax, az, 0.24)) this.aside = next;
    const end = this.route.length - this.s,
      pace = end < 0.4 || this.hold ? 0 : w.pace * (danger > 0.35 ? 0.25 : 1) * soon;
    this.v = damp(this.v, pace, 3.5, dt);
    if (this.v < 0.02) this.v = 0;
    const went = this.v * dt;
    this.s = Math.min(this.route.length, this.s + went);
    this.set(place, dt);
    if (end < 0.5 && w.then) p.does(w.then);
    else if (this.v < 0.16 && (w.stand || !w.kit)) p.does(w.stand ?? "wait", 0.6);
    else if (this.v > 0.3) p.does(w.move, 0.5);
    p.step(dt, went);
  }
  private set(place: Place, dt: number) {
    const p = this.him,
      a = this.route.at(this.s),
      b = this.route.at(Math.min(this.route.length, this.s + 0.8)),
      yaw = this.s < this.route.length - 0.8 ? Math.atan2(b.x - a.x, b.z - a.z) : this.yaw;
    this.yaw = dt ? dampAngle(this.yaw, yaw, 4, dt) : yaw;
    const c = Math.cos(this.yaw),
      s = Math.sin(this.yaw),
      o = (this.who.side ?? 0) + this.aside;
    p.x = a.x + c * o;
    p.z = a.z - s * o;
    p.y = place.ground.height(p.x, p.z);
    p.yaw = this.yaw;
  }
}

/** From a hand to a collar, with some slack: it shows that nobody is pulling. */
class Leash {
  readonly mesh: Mesh;
  private a = new Vector3();
  private b = new Vector3();
  constructor() {
    const N = 9,
      g = new BufferGeometry(),
      i: number[] = [];
    for (let k = 0; k < N - 1; k++)
      for (let j = 0; j < 3; j++) {
        const a = k * 3 + j,
          b = k * 3 + ((j + 1) % 3);
        i.push(a, b, a + 3, b, b + 3, a + 3);
      }
    g.setAttribute("position", new BufferAttribute(new Float32Array(N * 9), 3));
    g.setAttribute(
      "normal",
      new BufferAttribute(
        new Float32Array(N * 9).map((_, k) => (k % 3 === 1 ? 1 : 0)),
        3,
      ),
    );
    g.setAttribute(
      "color",
      new BufferAttribute(
        new Float32Array(N * 9).map((_, k) => [0.28, 0.02, 0.02][k % 3]),
        3,
      ),
    );
    g.setIndex(i);
    this.mesh = new Mesh(arrange(g), solid({ rough: 0.8, specular: 0.4 }, "leash"));
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
    this.mesh.name = "leash";
  }
  pull(from: Vector3, to: Vector3, long: number) {
    this.a.copy(from);
    this.b.copy(to);
    const p = this.mesh.geometry.attributes.position as BufferAttribute,
      d = from.distanceTo(to),
      sag = Math.sqrt(Math.max(0, long * long - d * d)) * 0.42;
    for (let k = 0; k < 9; k++) {
      const t = k / 8,
        x = lerp(from.x, to.x, t),
        z = lerp(from.z, to.z, t),
        y = lerp(from.y, to.y, t) - sag * 4 * t * (1 - t) * (0.6 + 0.8 * t);
      for (let j = 0; j < 3; j++) {
        const e = j * 2.094;
        p.setXYZ(k * 3 + j, x + Math.cos(e) * 0.007, y + Math.sin(e) * 0.007, z + Math.sin(e) * 0.004);
      }
    }
    p.needsUpdate = true;
  }
}
/** A dog has his own idea of a walk: a bit ahead, a bit behind, and every post is a letter to be read. */
class Dog {
  readonly leash = new Leash();
  private v = 0;
  private along = 1.2;
  private side = 0.45;
  private t = 5;
  private read = 0;
  barked = false;
  constructor(
    readonly him: Person,
    readonly man: Walker,
  ) {
    this.jump();
  }
  private jump() {
    const m = this.man.him;
    this.him.x = m.x + Math.sin(m.yaw) * 1.2;
    this.him.z = m.z + Math.cos(m.yaw) * 1.2;
    this.him.yaw = m.yaw;
  }
  step(dt: number, place: Place) {
    const d = this.him,
      m = this.man.him,
      s = Math.sin(m.yaw),
      c = Math.cos(m.yaw);
    if (Math.hypot(d.x - m.x, d.z - m.z) > 4) this.jump();
    this.t -= dt;
    if (this.read > 0) {
      this.read -= dt;
    } else if (this.t < 0) {
      this.t = 5 + ((((this.t * -977 + m.z * 13) % 5) + 5) % 5);
      this.read = this.man.v > 0.3 ? 1.3 : 3;
    }
    const tx = m.x + s * this.along + c * -this.side,
      tz = m.z + c * this.along - s * -this.side,
      dx = tx - d.x,
      dz = tz - d.z,
      l = Math.hypot(dx, dz),
      stay = this.read > 0 && Math.hypot(d.x - m.x, d.z - m.z) < 1.65,
      want = stay ? 0 : clamp(l * 1.6, 0, 1) * Math.max(this.man.v, 0.35) * (1 + 0.7 * smooth(0.2, 1.2, l));
    this.v = damp(this.v, l < 0.12 ? this.man.v : want, 5, dt);
    if (this.v < 0.05) this.v = 0;
    if (this.v > 0.05) d.yaw = dampAngle(d.yaw, l > 0.25 ? Math.atan2(dx, dz) : m.yaw, 5, dt);
    const went = this.v * dt;
    d.x += Math.sin(d.yaw) * went;
    d.z += Math.cos(d.yaw) * went;
    d.y = place.ground.height(d.x, d.z);
    d.does(this.v > 0.12 ? "dog_walk" : "dog_wait", 0.3);
    d.step(dt, went);
  }
  tie() {
    this.leash.pull(this.man.him.rightHand(), this.him.collar(), 1.75);
  }
}

/** A post with a sign, where a bus has been expected for a while. */
function busStop() {
  const t = new Things(new Vector3(), new Vector3()),
    v = (x: number, y: number, z: number) => new Vector3(x, y, z);
  t.rod(v(0, 0, 0), v(0, 2.75, 0), 0.03, 0.03, [0.1, 0.105, 0.11], 0, 8);
  t.lump(v(0, 2.42, 0.045), 0.24, 0.32, 0.014, [0.4, 0.26, 0.03], 0, 0.18, 12);
  t.lump(v(0, 2.6, 0.062), 0.2, 0.09, 0.006, [0.05, 0.05, 0.055], 0, 0.18, 12);
  for (let k = 0; k < 4; k++)
    t.lump(v(-0.02 + (k % 2) * 0.02, 2.42 - k * 0.065, 0.062), 0.15 - (k % 3) * 0.02, 0.014, 0.004, [0.06, 0.05, 0.03], 0, 0.3, 6);
  t.lump(v(0, 1.45, 0.045), 0.16, 0.24, 0.012, [0.42, 0.41, 0.38], 0, 0.18, 12);
  return still(t, "bus_stop");
}
/** The bicycle of a student: two wheels, a frame that has had three owners, a basket. All of them in one drawing. */
function bicycles(where: [number, number, number][], height: (x: number, z: number) => number) {
  const t = new Things(new Vector3(), new Vector3()),
    IRON: RGB = [0.06, 0.06, 0.065],
    BLACK: RGB = [0.022, 0.022, 0.024],
    /* at night the handlebars and the saddle are what is left of a bicycle, if they are chrome and leather */ CHROME: RGB = [
      0.4, 0.4, 0.39,
    ],
    LEATHER: RGB = [0.17, 0.085, 0.045];
  where.forEach(([x, z, yaw], n) => {
    const s = Math.sin(yaw),
      c = Math.cos(yaw),
      y0 = height(x, z),
      LEAN = 0.18,
      /* on its stand a bicycle lies over by ten degrees, and lets its front wheel fall to one side */ TURN = [0.46, -0.38][n % 2],
      f = (a: number, b: number, k: number) => {
        const o = 0.4 - 0.1 * (b - 0.4),
          q = k - o;
        return v(a * Math.cos(TURN) + q * Math.sin(TURN), b, o + q * Math.cos(TURN) - a * Math.sin(TURN));
      },
      v = (a: number, b: number, k: number) => {
        const q = a + b * LEAN;
        return new Vector3(x + c * q + s * k, y0 + b, z - s * q + c * k);
      },
      paint: RGB = (
        [
          [0.04, 0.075, 0.06],
          [0.12, 0.03, 0.03],
          [0.24, 0.23, 0.2],
        ] as const
      )[n % 3],
      bar = (a: Vector3, b: Vector3, r: number, col: RGB = paint, m = 5) => t.rod(a, b, r, r, col, 0, m);
    for (const k of [-0.53, 0.53]) {
      const p_ = k > 0 ? f : v;
      const hub = p_(0, 0.34, k);
      for (const [r, w, col] of [
        [0.33, 0.017, BLACK],
        [0.306, 0.009, [0.34, 0.34, 0.35]],
      ] as const)
        t.tube(
          Array.from({ length: 21 }, (_, i) => {
            const a = (i / 20) * 6.283;
            return Array.from({ length: 4 }, (_, j) => {
              const e = j * 1.571,
                q = r + Math.cos(e) * w;
              return p_(Math.sin(e) * w, 0.34 + Math.sin(a) * q, k + Math.cos(a) * q);
            });
          }),
          (p) => p.clone().sub(hub),
          col,
          0,
        );
      for (let i = 0; i < 8; i++) {
        const a = i * 0.7854;
        bar(hub, p_(0, 0.34 + Math.sin(a) * 0.3, k + Math.cos(a) * 0.3), 0.0016, [0.3, 0.3, 0.31], 3);
      }
      bar(p_(-0.05, 0.34, k), p_(0.05, 0.34, k), 0.012, IRON);
    }
    const crank = v(0, 0.29, -0.07),
      seat = v(0, 0.72, -0.24),
      head = v(0, 0.78, 0.33),
      neck = v(0, 0.66, 0.37);
    bar(crank, seat, 0.015);
    bar(crank, neck, 0.017);
    bar(seat, head, 0.013);
    for (const e of [-0.04, 0.04]) {
      bar(v(e, 0.34, -0.53), crank, 0.009);
      bar(v(e, 0.34, -0.53), seat, 0.008);
      bar(f(e, 0.34, 0.53), neck, 0.01);
    }
    bar(neck, v(0, 0.9, 0.31), 0.014, CHROME);
    bar(seat, v(0, 0.92, -0.29), 0.013, CHROME);
    t.lump(v(0, 0.945, -0.33), 0.085, 0.034, 0.095, LEATHER, 0, 1, 10);
    t.lump(v(0, 0.95, -0.2), 0.034, 0.026, 0.12, LEATHER, 0, 1, 8);
    for (const e of [-1, 1]) {
      bar(f(0, 0.9, 0.31), f(e * 0.16, 0.925, 0.32), 0.012, CHROME);
      bar(f(e * 0.16, 0.925, 0.32), f(e * 0.27, 0.91, 0.2), 0.012, CHROME);
      bar(f(e * 0.27, 0.91, 0.21), f(e * 0.285, 0.9, 0.09), 0.018, LEATHER);
    }
    t.lump(crank, 0.012, 0.085, 0.085, IRON, 0, 1, 10);
    bar(v(0.02, 0.29, -0.07), v(0.09, 0.15, -0.02), 0.009, IRON);
    bar(v(-0.02, 0.29, -0.07), v(-0.09, 0.43, -0.12), 0.009, IRON);
    bar(v(0.03, 0.27, -0.12), v(0.17, 0.012, -0.16), 0.009, IRON);
    if (n % 2 === 0)
      for (let k = 0; k < 4; k++) {
        const h = 0.66 + k * 0.06,
          w = 0.13 + k * 0.012,
          q = [f(-w, h, 0.42), f(w, h, 0.42), f(w, h, 0.42 + w * 1.7), f(-w, h, 0.42 + w * 1.7)];
        q.forEach((a, i) => {
          bar(a, q[(i + 1) % 4], 0.005, IRON, 3);
          if (k === 3) bar(a, f([-0.13, 0.13, 0.13, -0.13][i], 0.66, i < 2 ? 0.42 : 0.64), 0.005, IRON, 3);
        });
      }
  });
  return still(t, "bicycles");
}
/** Wool, forty years, two metres by one: half inside, half over the railing. */
function rug() {
  const rows = 11,
    P: number[] = [],
    C: number[] = [],
    I: number[] = [];
  const W = 0.62,
    line: [number, number][] = [
      [-0.12, 0.45],
      [-0.11, 0.62],
      [-0.09, 0.8],
      [-0.045, 0.955],
      [0, 0.985],
      [0.05, 0.955],
      [0.085, 0.8],
      [0.1, 0.6],
      [0.105, 0.4],
      [0.11, 0.2],
      [0.115, 0.02],
    ];
  for (let r = 0; r < rows; r++)
    for (let k = 0; k < 13; k++) {
      const u = k / 12,
        x = (u - 0.5) * 2 * W,
        wave = 0.018 * Math.sin(u * 17 + 1) * (r > 5 ? (r - 5) / 5 : 0.2),
        [z, y] = line[r];
      P.push(x, y + 0.006 * Math.sin(u * 9), z + wave);
      const edge = Math.min(u, 1 - u) < 0.09 || r === 0 || r === rows - 1,
        d = Math.abs(((r + 0.5) % 4) - 2) / 2 + Math.abs(((u * 4) % 1) - 0.5) * 2;
      C.push(...(edge ? [0.05, 0.035, 0.05] : d < 0.85 ? [0.34, 0.24, 0.13] : d < 1.25 ? [0.05, 0.06, 0.1] : [0.24, 0.035, 0.03]));
    }
  for (let r = 0; r + 1 < rows; r++)
    for (let k = 0; k < 12; k++) {
      const a = r * 13 + k;
      I.push(a, a + 1, a + 13, a + 1, a + 14, a + 13);
    }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(P), 3));
  g.setAttribute("color", new BufferAttribute(new Float32Array(C), 3));
  g.setIndex(I);
  g.computeVertexNormals();
  const m = new Mesh(arrange(g), solid({ rough: 1, specular: 0.15 }, "rug"));
  m.name = "rug";
  m.receiveShadow = m.castShadow = true;
  return m;
}
/** Three letters over a door, and somewhere to put the cup down. */
function bar(x: number, y: number, z: number, yaw: number) {
  const g = at(x, y, z, yaw),
    t = new Things(new Vector3(), new Vector3()),
    v = (a: number, b: number, c: number) => new Vector3(a, b, c),
    IRON: RGB = [0.05, 0.05, 0.055];
  t.rod(v(0, 2.98, 0), v(0, 2.98, 0.72), 0.014, 0.014, IRON, 0, 6);
  t.lump(v(0, 2.68, 0.4), 0.07, 0.24, 0.31, [0.4, 0.38, 0.32], 0, 0.15, 12);
  t.lump(v(-1.55, 0.73, 0.75), 0.3, 0.012, 0.3, [0.42, 0.42, 0.42], 0, 1, 16);
  t.rod(v(-1.55, 0.02, 0.75), v(-1.55, 0.72, 0.75), 0.022, 0.022, IRON, 0, 8);
  t.lump(v(-1.55, 0.02, 0.75), 0.19, 0.018, 0.19, IRON, 0, 1, 12);
  t.rod(v(-1.48, 0.745, 0.82), v(-1.48, 0.8, 0.82), 0.022, 0.034, [0.6, 0.58, 0.54], 0, 8);
  t.lump(v(-1.48, 0.748, 0.82), 0.06, 0.004, 0.06, [0.6, 0.58, 0.54], 0, 1, 10);
  g.add(still(t, "bar"));
  const w = words([{ text: "BAR", size: 0.21, weight: 700 }], {
      w: 0.56,
      h: 0.42,
      ink: "#7a1712",
      paper: "#e9dcb8",
      align: "center",
      pad: 0.085,
      glow: 0.62,
    }),
    one = w.geometry;
  w.geometry = mergeGeometries(
    [-1, 1].map((s) =>
      one
        .clone()
        .rotateY((s * Math.PI) / 2)
        .translate(s * 0.0745, 2.68, 0.4),
    ),
  )!;
  w.geometry.userData.arranged = true;
  g.add(w);
  return g;
}
/** Telephones light up the faces of whoever looks at them: all the screens of a place in one sheet. */
class Screens {
  readonly mesh: Mesh;
  private n = 0;
  constructor(readonly most: number) {
    const g = new BufferGeometry(),
      i: number[] = [];
    for (let k = 0; k < most; k++) i.push(k * 4, k * 4 + 1, k * 4 + 2, k * 4, k * 4 + 2, k * 4 + 3);
    g.setAttribute("position", new BufferAttribute(new Float32Array(most * 12).fill(-50), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(most * 12).fill(1), 3));
    g.setIndex(i);
    this.mesh = new Mesh(arrange(g), solid({ lit: 0, specular: 0, glow: new Vector3(0.62, 0.74, 0.95) }, "screens"));
    this.mesh.name = "screens";
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
  }
  begin() {
    this.n = 0;
  }
  show(q: Vector3[] | null) {
    if (!q || this.n >= this.most) return;
    const p = this.mesh.geometry.attributes.position as BufferAttribute;
    q.forEach((v, i) => p.setXYZ(this.n * 4 + i, v.x, v.y, v.z));
    this.n++;
  }
  end() {
    const p = this.mesh.geometry.attributes.position as BufferAttribute;
    for (let k = this.n * 4; k < this.most * 4; k++) p.setXYZ(k, 0, -50, 0);
    p.needsUpdate = true;
    this.mesh.visible = this.n > 0;
  }
}
function still(t: Things, name: string) {
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(t.p), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array(t.n), 3));
  g.setAttribute("color", new BufferAttribute(new Float32Array(t.c), 3));
  g.setIndex(t.i);
  const m = new Mesh(arrange(g), solid({ rough: 0.55, specular: 0.6 }, name));
  m.name = name;
  m.castShadow = m.receiveShadow = true;
  return m;
}

/** In front of floodlights everybody has a shadow, and it is drawn with the posts and the barriers. */
const throws = (m: Mesh) => {
  m.castShadow = true;
  m.layers.enable(STATIC);
};

export const folk: PlayMaker = (g: Game, place: Place): Play => {
  const plan = WHO[place.name]?.(place);
  let off = false;
  if (!plan) return { spots: [] };
  const small = g.stage.tier.lod === 1 ? 1 : 0,
    sun = place.plan.sky.sunElevation,
    soft = () => g.soft,
    stays: { p: Person; w: Stay; t: number; k: number; hop: number; hx: number; hz: number }[] = [],
    walks: Walker[] = [],
    dogs: Dog[] = [],
    all: {
      p: Person;
      nosy: number;
      lit: number;
      lx: number;
      lz: number;
      own: boolean;
      sit: boolean;
      /** Not out of the door yet: he comes out when nobody is looking. */ late: boolean;
      eye: Discretion;
      walk?: Walker;
    }[] = [];
  const gangs: { g: Gang; eyes: Discretion[]; moves: { list: string[]; t: number; each: number; k: number }[] }[] = [];
  let traces: Traces | null = null,
    screens: Screens | null = null,
    thump = 0;
  const last = new Vector3(1e6, 0, 0);
  /** What else stands on the wet square and is dark. */
  const posts =
    place.colosseum && !small
      ? [
          ...(place.level?.rooms(/^porch_bollard$/, -1e4, -1e4, 1e4, 1e4) ?? []).map((i) => ({
            ...place.level!.where(i),
            half: 0.13,
            tall: 0.95,
          })),
          ...place.plan.props
            .filter((p) => p.type === "bin")
            .map((p) => ({ x: p.x, y: place.ground.height(p.x, p.z), z: p.z, half: 0.26, tall: 1 })),
        ]
      : [];
  /** Under a lid of cloud there is no sun, whatever the hour: no long shadows, and the road gives everybody back. */
  const grey = sun <= 0 || !!plan.rain,
    wet = () => !plan.rain || g.rain > 0.02 || g.rider.bike.z > 160,
    light = place.level?.light,
    clear_ = light?.shade?.clone();
  let dry = !!plan.rain;
  const lit = (x: number, y: number, z: number) => {
    const s = softAt(g.soft!, x, y, z),
      n = light?.shade;
    if (plan.rain && clear_ && n)
      for (const m of s.at) {
        const e = m.elements;
        for (let i = 0; i < 9; i++) e[i] *= i % 3 === 0 ? n.r / clear_.r : i % 3 === 1 ? n.g / clear_.g : n.b / clear_.b;
      }
    // at night who stands in front of floodlit stone has one warm side and one that is nearly lost. The grid of the light is two metres wide and evens them out
    if (sun <= 0) {
      const L = (m: number, c: number) => {
        const e = s.at[m].elements;
        return 0.3 * e[c * 3] + 0.6 * e[c * 3 + 1] + 0.1 * e[c * 3 + 2];
      };
      let mean = 0;
      for (let m = 0; m < 4; m++) for (let c = 0; c < 3; c++) mean += L(m, c) / 12;
      for (let m = 0; m < 4; m++)
        for (let c = 0; c < 3; c++) {
          const k = Math.min(1.9, Math.max(0.55, (L(m, c) / (mean || 1)) ** 0.75)),
            e = s.at[m].elements;
          e[c * 3] *= k * (k > 1 ? 1.06 : 1);
          e[c * 3 + 1] *= k;
          e[c * 3 + 2] *= k * (k > 1 ? 0.92 : 1);
        }
    }
    // and away from the lamps he is a stop darker: he was as bright in the middle of the square as under a post
    if (place.colosseum) {
      let near = 99;
      for (const l of place.bulbs) near = Math.min(near, Math.hypot(l.at.x - x, l.at.z - z));
      const k = 1 - 0.45 * smooth(4, 11, near);
      for (const m of s.at) m.multiplyScalar(k);
    }
    return s;
  };
  const seen = !grey ? Math.min(BY_DAY, SEEN[small]) : plan.rain ? Math.min(BY_DAY, SEEN[small]) : SEEN[small],
    things: Object3D[] = [];
  void g.rider.later.then(async () => {
    const F = await Folk.come();
    if (!F || off) return;
    const here: Person[] = [],
      add = (p: Person, own: boolean, nosy = 0.5, sit = false) => {
        here.push(p);
        all.push({ p, nosy, lit: 9, lx: 1e9, lz: 0, own, sit, late: !!plan.rain, eye: new Discretion() });
        return p;
      };
    plan.go.slice(0, small ? 3 : 99).forEach((w, i) => {
      const p = add(new Person(F, w, w.move, i + 3), false, w.nosy),
        k = new Walker(p, w, place);
      walks.push(k);
      all[all.length - 1].walk = k;
      k.step(0, place, 1e6, 1e6, 0, 0, 1);
      if (w.dog) {
        const d = new Dog(add(new Person(F, { cast: "dog", wear: w.dog }, "dog_walk", 2), false, 0.9), k);
        dogs.push(d);
      }
    });
    plan.stay.slice(0, CROWD[small]).forEach((w, i) => {
      const own = !grey && !small,
        p = add(new Person(F, w, [w.move].flat()[0], i * 1.7 + 1), own, w.nosy, w.still);
      [p.x, p.z] = w.at;
      p.y = w.y ?? place.ground.height(p.x, p.z);
      p.yaw = w.yaw;
      p.put();
      stays.push({ p, w, t: 3 + ((i * 2.6) % 5), k: 0, hop: 0, hx: 0, hz: 0 });
      if (own) {
        asStatic(p.mesh);
        /* dry asphalt against the light shows a pale glow, never a person standing on his head */ if (!plan.rain)
          p.mesh.layers.disable(MIRRORED);
      }
      if (w.carpet) {
        const r = rug();
        r.position.set(p.x + 0.36, p.y - 0.02, p.z + 0.12);
        r.rotation.y = w.yaw;
        if (g.soft) r.userData.soft = softAt(g.soft, p.x + 1, p.y, p.z);
        asStatic(r);
        place.root.add(r);
      }
    });
    if (plan.bar) {
      const [x, z, yaw] = plan.bar,
        b = bar(x, place.ground.height(x, z), z, yaw);
      b.traverse((o) => {
        if (g.soft) o.userData.soft = softAt(g.soft, x - 0.8, b.position.y, z);
      });
      asStatic(b);
      place.root.add(b);
      things.push(b);
    }
    if (plan.bikes && !small) {
      const m = bicycles(plan.bikes, (x, z) => place.ground.height(x, z)),
        [x, z] = plan.bikes[0];
      if (g.soft) m.userData.soft = softAt(g.soft, x, place.ground.height(x, z), z);
      asStatic(m);
      place.root.add(
        m,
        stains(
          plan.bikes.flatMap(([a, b, yaw]) =>
            [
              [-0.53, 0.05, 0.26],
              [0.53, 0.05, 0.26],
              [0, 0.26, 0.95],
            ].map(([k, w, l], i) => ({
              m: new Matrix4()
                .makeRotationY(yaw)
                .setPosition(a + Math.sin(yaw) * k, place.ground.height(a, b) + 0.004 + i * 0.001, b + Math.cos(yaw) * k),
              w,
              l,
            })),
          ),
        ),
      );
      for (const [bx, bz, yaw] of plan.bikes) place.walls.box(bx, bz, 0.2, 0.85, yaw);
    }
    if (plan.stop) {
      const m = busStop(),
        [x, z] = plan.stop;
      m.position.set(x, place.ground.height(x, z), z);
      m.rotation.y = 2.95;
      if (g.soft) m.userData.soft = softAt(g.soft, x, m.position.y, z);
      asStatic(m);
      place.root.add(m);
      things.push(m);
    }
    const far = small
      ? []
      : (plan.crowd ?? []).map((w, i) => {
          const p = new Person(F, w, [w.move].flat()[0], i * 2.3 + 1);
          [p.x, p.z] = w.at;
          p.y = w.y ?? place.ground.height(p.x, p.z);
          p.yaw = w.yaw;
          return p;
        });
    /* few in each bunch: they are sewn one a frame, and in a long queue everybody would move by jerks */ const bunch = (w: Stay) =>
      `${!!w.still}${Math.round(w.at[1] / 34)}`;
    for (const b of new Set((plan.crowd ?? []).map(bunch))) {
      const some = far.filter((_, i) => bunch(plan.crowd![i]) === b);
      if (!some.length) continue;
      const one = new Gang(F, some),
        c = one.mesh.geometry.boundingSphere!.center;
      if (g.soft) one.mesh.userData.soft = softAt(g.soft, c.x, c.y, c.z);
      if (sun <= 0) one.mesh.layers.enable(MIRRORED);
      if (place.colosseum) throws(one.mesh);
      place.root.add(one.mesh);
      gangs.push({
        g: one,
        eyes: some.map(() => new Discretion()),
        moves: some.map((p, i) => {
          const w = plan.crowd![far.indexOf(p)];
          return { list: [w.move].flat(), t: 3 + ((i * 2.6) % 5), each: w.each ?? 8, k: 0 };
        }),
      });
    }
    const marks = new Traces(
      place.ground,
      all.length + far.length,
      place.plan.sky.sunToward as [number, number],
      grey ? 0 : sun,
      place.colosseum && grey ? 2 : grey ? 1 : 0,
      small ? 0 : POSTS,
    );
    for (const p of here) {
      if (g.soft) p.soft = lit(p.x, p.y, p.z);
      if (plan.rain) p.mesh.visible = false;
      if (grey) p.mesh.layers.enable(MIRRORED);
      if (place.colosseum) throws(p.mesh);
      await g.stage.compile(p.mesh);
      if (off) return;
      place.root.add(p.mesh);
    }
    for (const m of marks.group) place.root.add(m);
    screens = new Screens(all.length);
    if (grey) place.root.add(screens.mesh);
    for (const d of dogs) place.root.add(d.leash.mesh);
    traces = marks; // nobody takes a step until the last one is here
  });
  return {
    spots: [],
    update(dt) {
      if (!traces) return;
      if (dry) {
        if (!wet()) return;
        dry = false;
      }
      const b = g.rider.bike,
        foot = g.rider.mode === "walk",
        bx = foot ? g.rider.x : b.x,
        bz = foot ? g.rider.z : b.z,
        vx = foot ? 0 : b.vx,
        vz = foot ? 0 : b.vz,
        cam = g.rig.camera.position,
        cut = cam.distanceTo(last) > 1.2 + Math.hypot(vx, vz) * dt * 2;
      last.copy(cam);
      g.rig.camera.updateMatrixWorld();
      for (const w of walks) w.step(dt, place, bx, bz, vx, vz, 1);
      for (const d of dogs) {
        d.step(dt, place);
        const a = Math.hypot(d.him.x - bx, d.him.z - bz);
        if (!d.barked && a < 7 && Math.hypot(vx, vz) > 3) {
          d.barked = true;
          g.sound.bark(d.him);
        }
      }
      for (const s of stays) {
        const list = [s.w.move].flat();
        if (list.length > 1 && (s.t -= dt) < 0) {
          s.t = s.w.each ?? 8;
          s.k = (s.k + 1) % list.length;
          s.p.does(list[s.k], 0.8);
        }
        s.p.step(dt);
        if (s.w.carpet) {
          const k = (thump += dt) % 1.04;
          if (k < dt && Math.hypot(bx - s.p.x, bz - s.p.z) < 30) g.sound.hit("sheet", 0.12);
        }
        // whoever is about to be run over moves, and goes back to what he was doing
        if (!s.w.still && s.w.y === undefined) {
          const dx = s.w.at[0] - bx,
            dz = s.w.at[1] - bz,
            d = Math.hypot(dx, dz) || 1,
            need = clamp(1.05 - d, 0, 0.8);
          s.hop = damp(s.hop, need, need > s.hop ? 9 : 1.2, dt);
          if (need > 0.01) {
            s.hx = dx / d;
            s.hz = dz / d;
          }
          s.p.x = s.w.at[0] + s.hx * s.hop;
          s.p.z = s.w.at[1] + s.hz * s.hop;
        }
      }
      traces.begin();
      screens!.begin();
      for (const o of things) o.visible = Math.hypot(o.position.x - cam.x, o.position.z - cam.z) < seen + 5;
      for (const a of all) {
        const p = a.p,
          d = Math.hypot(p.x - cam.x, p.z - cam.z),
          near = Math.hypot(p.x - bx, p.z - bz),
          inside = a.eye.see(g.rig.camera, cut, p.x, p.y, p.z);
        if (a.walk) a.walk.hold = inside && !a.eye.away && d < 8 && Math.cos(Math.atan2(cam.x - p.x, cam.z - p.z) - p.yaw) > 0.5;
        if (a.late && (!inside || cut)) a.late = false;
        p.mesh.visible = d < seen && !a.eye.away && !a.late;
        if (!p.mesh.visible) continue;
        p.detail(d, NOSE[small]);
        if (near < 17 && near > 0.8) p.glance(bx, bz, a.nosy * smooth(17, 12, near));
        else p.want = 0;
        p.put();
        if (grey && p.look.kit && d < 70) screens!.show(p.screen());
        if ((a.lit += dt) > 0.3 && soft() && Math.hypot(p.x - a.lx, p.z - a.lz) > 0.5) {
          a.lit = 0;
          a.lx = p.x;
          a.lz = p.z;
          p.soft = lit(p.x, p.y, p.z);
        }
        const dog = p.look.cast === "dog",
          sit = SITS.test(p.move),
          shod = !small && !dog && d < 45;
        traces.mark(
          p.x,
          p.y,
          p.z,
          p.yaw,
          dog ? 0.17 : 0.32,
          dog ? 0.4 : 0.28,
          dog ? 0.34 : p.size,
          a.own,
          !shod && !sit,
          sit ? undefined : cam,
          p,
        );
        if (shod) traces.shoes(p);
        if (sit) traces.seat(p);
      }
      for (const c of gangs) {
        c.moves.forEach((m, i) => {
          if (m.list.length > 1 && (m.t -= dt) < 0) {
            m.t = m.each;
            m.k = (m.k + 1) % m.list.length;
            c.g.who[i].does(m.list[m.k], 0.8);
          }
        });
        const jump = c.eyes.map((e, i) => {
          const p = c.g.who[i],
            was = e.away;
          e.see(g.rig.camera, cut, p.x, p.y, p.z);
          if (e.away !== was) c.g.sew(i, e.away);
          return e.away !== was;
        });
        if (jump.includes(true))
          for (const k of ["position", "normal"]) {
            const a = c.g.mesh.geometry.attributes[k] as BufferAttribute;
            a.clearUpdateRanges();
            a.needsUpdate = true;
          }
        else c.g.step(dt, (i) => c.eyes[i].away);
        c.g.who.forEach((p, i) => {
          if (c.eyes[i].away) return;
          const sit = SITS.test(p.move);
          traces!.mark(p.x, p.y, p.z, p.yaw, 0.32, 0.28, p.size, false, false, sit ? undefined : cam, p);
          traces!.shoes(p);
          if (sit) traces!.seat(p);
        });
      }
      for (const p of posts) if (Math.hypot(p.x - cam.x, p.z - cam.z) < 45) traces.post(p.x, p.y, p.z, p.half, p.tall, cam);
      screens!.end();
      traces.end();
      for (const d of dogs) {
        const both = d.him.mesh.visible && d.man.him.mesh.visible;
        d.him.mesh.visible = d.man.him.mesh.visible = d.leash.mesh.visible = both;
        if (d.leash.mesh.visible) d.tie();
      }
    },
    dispose() {
      off = true;
    },
  };
};
