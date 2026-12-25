// Rome is never empty. A handful of people in each place, each with something to do: a dog that wants to go out at dawn, a carpet
// that has waited since spring, a shop to close, a wall one photographs even at night. They mind their own business, turn round
// when a scooter goes by, and step aside if it comes for them.
import { BufferAttribute, BufferGeometry, Mesh, type Object3D, Vector3 } from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { Folk, Person, Things, Traces, type Look, type Wear } from "../actors/folk.ts";
import { softAt } from "../actors/lit.ts";
import { arrange, solid } from "../core/matter.ts";
import { clamp, damp, dampAngle, lerp, smooth } from "../core/math.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import { Route, type P2 } from "../world/layout.ts";
import type { Place, PlaceName } from "../world/place.ts";
import { MIRRORED, asStatic } from "../world/sun.ts";
import { at, words } from "./kit.ts";

type RGB = readonly [number, number, number];
const NAVY: RGB = [0.028, 0.038, 0.075], GREY: RGB = [0.12, 0.12, 0.125], CAMEL: RGB = [0.30, 0.19, 0.10], OLIVE: RGB = [0.085, 0.09, 0.05], WINE: RGB = [0.16, 0.025, 0.035], CREAM: RGB = [0.46, 0.42, 0.34], BLACK: RGB = [0.022, 0.022, 0.025], DENIM: RGB = [0.07, 0.087, 0.122], SAND: RGB = [0.27, 0.22, 0.15], SKY: RGB = [0.18, 0.27, 0.38], RUST: RGB = [0.27, 0.085, 0.035], WHITE: RGB = [0.56, 0.55, 0.52], TEAL: RGB = [0.03, 0.12, 0.13];
const PALE: RGB = [0.42, 0.265, 0.2], OLD: RGB = [0.37, 0.215, 0.155], BROWN: RGB = [0.15, 0.078, 0.048], DARKER: RGB = [0.062, 0.034, 0.024], SILVER: RGB = [0.30, 0.29, 0.275], FAIR: RGB = [0.21, 0.125, 0.055], CHESTNUT: RGB = [0.07, 0.034, 0.018];

/** Somebody who stays: where, which way, and what he does, one thing after the other. */
interface Stay extends Look { at: P2; yaw: number; move: string | string[]; /** Seconds of each. */ each?: number; /** Metres above the sea, when it is not the ground. */ y?: number; /** 0 has seen a scooter before, 1 cannot help it. */ nosy?: number; still?: boolean; carpet?: boolean }
/** Somebody who goes, and what he does once there. */
interface Go extends Look { path: P2[]; move: string; pace: number; then?: string; /** He leaves when the rider is this close to where he starts. */ from?: number; side?: number; dog?: Wear; /** Further along the same path already. */ ahead?: number; nosy?: number }
/** From the middle of a road, a point on its left; the roads of these places never turn back on themselves. */
const beside = (p: Place, road: string) => { const pts = p.plan.roads.find((r) => r.id === road)!.pts; return (z: number, off: number): P2 => { let i = 1; while (i < pts.length - 1 && pts[i][2] < z) i++; const a = pts[i - 1], b = pts[i], k = (z - a[2]) / (b[2] - a[2]), l = Math.hypot(b[0] - a[0], b[2] - a[2]); return [lerp(a[0], b[0], k) + ((b[2] - a[2]) / l) * off, z - ((b[0] - a[0]) / l) * off]; }; };
const run = (f: (z: number, off: number) => P2, a: number, b: number, off: number): P2[] => Array.from({ length: 13 }, (_, i) => f(lerp(a, b, i / 12), off));

const WHO: Partial<Record<PlaceName, (p: Place) => { stay: Stay[]; go: Go[]; stop?: P2; bar?: [number, number, number] }>> = {
  borgata: (p) => {
    const at = beside(p, "main"); return {
      go: [
        { cast: "jacket", wear: { skin: OLD, hair: SILVER, top: OLIVE, legs: DENIM, second: GREY, shoe: BROWN }, move: "lead", pace: 1.12, path: run(at, 37, 3, -3.3), dog: { top: [0.34, 0.20, 0.09], second: [0.55, 0.5, 0.42] }, nosy: 0.9 },
        { cast: "lady", wear: { skin: PALE, hair: SILVER, top: [0.085, 0.09, 0.115], shoe: BLACK, second: [0.16, 0.07, 0.04] }, kit: "bags", move: "bags", pace: 0.98, tall: 0.98, path: run(at, 300, 247, -3.3), from: 60, nosy: 0.7 },
      ],
      stay: [
        { cast: "lady", wear: { skin: OLD, hair: [0.12, 0.05, 0.03], top: [0.38, 0.27, 0.33], shoe: WINE }, kit: "beater", move: "beat", at: [-8.44, 28.35], yaw: 1.57, y: 11.67, carpet: true, nosy: 0.25 },
        { cast: "big", wear: { skin: OLD, hair: SILVER, top: NAVY, legs: NAVY, second: CREAM, shoe: BLACK }, kit: "cup", move: "cup", at: [8.75, 105.55], yaw: -2.35, nosy: 0.8 },
        { cast: "man", wear: { hair: BLACK, top: GREY, legs: DENIM, shoe: BROWN }, move: ["listen", "chat"], each: 9, at: [7.55, 104.55], yaw: 0.95, nosy: 0.6 },
        { cast: "girl", wear: { hair: CHESTNUT, top: [0.30, 0.09, 0.07], legs: DENIM, shoe: WHITE, second: NAVY }, kit: "phone", move: "phone", at: at(167.6, -3.3), yaw: 1.2, nosy: 0.4 },
        { cast: "suit", wear: { skin: SKIN2, hair: BLACK, top: SAND, legs: GREY, second: WHITE, shoe: BROWN }, move: "wait", at: at(169.6, -3.45), yaw: 2.5, nosy: 0.7 },
      ], stop: at(168.6, -3.62) as P2, bar: [9.52, 106.75, -1.53] };
  },
  martes: (p) => {
    const at = beside(p, "viale"); return {
      go: [
        { cast: "elder", wear: { skin: OLD, hair: SILVER, top: CAMEL, legs: GREY, second: [0.10, 0.09, 0.07], shoe: BROWN }, move: "stroll", pace: 0.92, path: run(at, 78, 150, 4.85), side: 0.42, nosy: 0.3 },
        { cast: "woman", wear: { skin: PALE, hair: SILVER, top: WINE, shoe: BLACK }, move: "walk", pace: 0.92, path: run(at, 78, 150, 4.85), side: -0.38, tall: 1.0, nosy: 0.4 },
        { cast: "runner", wear: { skin: SKIN2, hair: BLACK, top: [0.42, 0.14, 0.02], legs: BLACK, shoe: WHITE }, move: "run", pace: 2.75, path: run(at, 236, 20, 4.4), from: 175, nosy: 0 },
        { cast: "woman", wear: { hair: CHESTNUT, top: CAMEL, shoe: BROWN, second: [0.09, 0.16, 0.10] }, kit: "bags", move: "bags", pace: 1.12, path: run(at, 58, 96, -5.0), from: 58, nosy: 0.8 },
      ],
      stay: [
        { cast: "big", wear: { skin: OLD, hair: GREY, top: [0.045, 0.07, 0.11], legs: [0.045, 0.07, 0.11], second: GREY, shoe: BROWN }, move: "arms", at: [-8.75, 215.2], yaw: 2.3, nosy: 1 },
        { cast: "youth", wear: { hair: CHESTNUT, top: TEAL, legs: BLACK, shoe: WHITE }, kit: "phone", move: "phone", at: at(121.4, -4.55), yaw: 1.4, nosy: 0.5 },
      ] };
  },
  minerva: () => ({
    go: [
      // lessons are over: two of them talk about something else, a professor still has a train to catch
      { cast: "youth", wear: { hair: CHESTNUT, top: OLIVE, legs: DENIM, shoe: WHITE }, move: "walk", pace: 1.12, path: [[-6.1, 27], [-6.2, 46], [-6.8, 66], [-10.6, 80], [-13.6, 96], [-14.6, 126], [-19, 138]], side: 0.4, nosy: 0.6 },
      { cast: "girl", wear: { skin: BROWN, hair: BLACK, top: RUST, legs: BLACK, shoe: WHITE, second: SAND }, move: "walk", pace: 1.12, path: [[-6.1, 27], [-6.2, 46], [-6.8, 66], [-10.6, 80], [-13.6, 96], [-14.6, 126], [-19, 138]], side: -0.38, nosy: 0.5 },
      { cast: "suit", wear: { skin: OLD, hair: SILVER, top: GREY, legs: GREY, second: WHITE, shoe: BROWN }, move: "walk", pace: 1.3, path: [[-16.5, 139], [-15.6, 120], [-14.4, 104], [-11.4, 90], [-8.6, 79], [-6.3, 64], [-6.1, 40]], from: 66, nosy: 0.3 },
      { cast: "woman", wear: { skin: PALE, hair: BLACK, top: WINE, shoe: BLACK }, move: "walk", pace: 1.05, path: [[24.5, 128], [16, 130.5], [2, 131], [-16, 130]], from: 40, nosy: 0.7 },
    ],
    stay: [
      // she is five metres of marble and books fly out of her: he takes a picture, his friend counts the books
      { cast: "man", wear: { hair: BLACK, top: SAND, legs: BLACK, shoe: WHITE }, kit: "camera", move: "photo", at: [-10.9, 90.2], yaw: 0.82, nosy: 0.3 },
      { cast: "girl", wear: { skin: PALE, hair: FAIR, top: TEAL, legs: DENIM, shoe: WHITE, second: CREAM }, move: ["lookup", "point"], each: 9, at: [-12.0, 91.6], yaw: 0.95, nosy: 0.6 },
      // on the rim, one looks at the ground and the other at the sky
      { cast: "youth", wear: { skin: PALE, hair: FAIR, top: NAVY, legs: SAND, shoe: WHITE }, move: "seat_b", at: [8.42, 101.6], y: 0.1, yaw: Math.PI / 2 - 0.12, nosy: 0.8, still: true },
      { cast: "tourist", wear: { hair: CHESTNUT, top: CREAM, legs: DENIM, shoe: BROWN }, move: "seat_a", at: [8.42, 102.7], y: 0.1, yaw: Math.PI / 2 + 0.15, nosy: 0.6, still: true },
      // the same three who said good night twenty minutes ago
      { cast: "jacket", wear: { hair: BLACK, top: BLACK, legs: DENIM, second: GREY, shoe: BROWN }, move: ["chat", "listen"], each: 8, at: [15.7, 84.4], yaw: 1.0, nosy: 0.5 },
      { cast: "girl", wear: { hair: CHESTNUT, top: CAMEL, legs: BLACK, shoe: BLACK, second: WINE }, move: ["listen", "chat"], each: 8, at: [17.0, 84.9], yaw: -2.0, nosy: 0.6 },
      { cast: "youth", wear: { skin: DARKER, hair: BLACK, top: WHITE, legs: DENIM, shoe: WHITE }, kit: "phone", move: "phone", at: [15.9, 85.8], yaw: 2.4, nosy: 0.3 },
      { cast: "girl", wear: { hair: BLACK, top: SKY, legs: GREY, shoe: WHITE, second: BLACK }, kit: "phone", move: "phone", at: [-10.7, 78.9], yaw: 1.3, nosy: 0.5 },
      { cast: "man", wear: { skin: BROWN, hair: BLACK, top: NAVY, legs: GREY, shoe: BLACK }, move: "wait", at: [23.6, 114.6], yaw: -2.2, nosy: 0.8 },
    ],
  }),
  colosseo: () => ({
    go: [
      { cast: "suit", wear: { hair: GREY, top: BLACK, legs: BLACK, second: WHITE, shoe: BLACK }, move: "walk", pace: 1.05, path: [[-44, 85], [-26, 90], [-6, 91.6], [16, 90.6], [36, 86.5], [58, 77.5]], side: 0.4, nosy: 0.4, ahead: 14 },
      { cast: "woman", wear: { skin: PALE, hair: BLACK, top: [0.13, 0.022, 0.028], shoe: BLACK }, move: "walk", pace: 1.05, path: [[-44, 85], [-26, 90], [-6, 91.6], [16, 90.6], [36, 86.5], [58, 77.5]], side: -0.4, nosy: 0.6, ahead: 14 },
      { cast: "jacket", wear: { hair: CHESTNUT, top: SAND, legs: DENIM, second: WHITE, shoe: BROWN }, move: "walk", pace: 1.25, path: [[112, 40], [100, 44], [90, 52], [78, 60], [62, 71], [40, 80]], from: 85, nosy: 0.5 },
      { cast: "youth", wear: { skin: DARKER, hair: BLACK, top: WHITE, legs: BLACK, shoe: WHITE }, move: "walk", pace: 1.2, path: [[-26, 162.4], [-10, 163.2], [8, 163.6], [26, 162.6], [44, 161.2]], from: 90, nosy: 0.6 },
    ],
    stay: [
      // under the wall: he takes the picture, she has seen better ones
      { cast: "man", wear: { hair: BLACK, top: SKY, legs: BLACK, shoe: WHITE }, kit: "camera", move: "photo", at: [-41.6, 84.2], yaw: 2.75, nosy: 0.3 },
      { cast: "girl", wear: { hair: FAIR, top: CREAM, legs: DENIM, shoe: WHITE, second: WINE }, move: "lookup", at: [-40.1, 85.4], yaw: 2.9, nosy: 0.7 },
      { cast: "elder", wear: { skin: PALE, hair: SILVER, top: GREY, legs: SAND, second: CAMEL, shoe: BROWN }, move: ["point", "lookup"], each: 9, at: [-38.6, 84.3], yaw: 2.6, nosy: 0.3 },
      // the low wall across the road, two who have finished talking and two who have not
      { cast: "youth", wear: { hair: CHESTNUT, top: WINE, legs: DENIM, shoe: WHITE }, move: "seat_a", at: [2.4, 113.35], yaw: Math.PI + 0.15, nosy: 0.8, still: true },
      { cast: "tourist", wear: { skin: PALE, hair: FAIR, top: TEAL, legs: SAND, shoe: WHITE }, move: "seat_b", at: [3.35, 113.4], yaw: Math.PI - 0.1, nosy: 0.6, still: true },
      { cast: "jacket", wear: { hair: BLACK, top: BLACK, legs: GREY, second: WHITE, shoe: BLACK }, move: ["chat", "listen"], each: 8, at: [10.6, 89.4], yaw: 1.2, nosy: 0.4 },
      { cast: "woman", wear: { hair: CHESTNUT, top: CAMEL, shoe: BROWN }, move: ["listen", "chat"], each: 8, at: [11.8, 89.85], yaw: -1.9, nosy: 0.5 },
      { cast: "man", wear: { skin: BROWN, hair: BLACK, top: RUST, legs: BLACK, shoe: BLACK }, kit: "roses", move: "sell", at: [16.4, 92.4], yaw: -1.2, nosy: 1 },
      { cast: "girl", wear: { skin: PALE, hair: FAIR, top: SKY, legs: BLACK, shoe: WHITE, second: RUST }, kit: "camera", move: "photo", at: [4.2, 89.6], yaw: 2.9, nosy: 0.3 },
      { cast: "tourist", wear: { hair: CHESTNUT, top: RUST, legs: SAND, shoe: WHITE }, move: ["lookup", "point"], each: 9, at: [5.5, 88.9], yaw: 3.1, nosy: 0.5 },
      // round the corner, where the wall is broken: a whole family of cousins
      { cast: "tourist", wear: { hair: BLACK, top: WHITE, legs: DENIM, shoe: BROWN }, kit: "camera", move: "photo", at: [92.6, 50.2], yaw: -2.2, nosy: 0.4 },
      { cast: "youth", wear: { skin: PALE, hair: FAIR, top: NAVY, legs: SAND, shoe: WHITE }, move: "point", at: [94.1, 51.4], yaw: -2.05, nosy: 0.5 },
      { cast: "big", wear: { skin: PALE, hair: FAIR, top: DENIM, legs: DENIM, second: WHITE, shoe: BROWN }, move: "lookup", at: [95.3, 50.4], yaw: -2.0, nosy: 0.5 },
      { cast: "lady", wear: { skin: PALE, hair: SILVER, top: [0.09, 0.14, 0.12], shoe: BLACK }, move: "wait", at: [96.0, 51.9], yaw: -1.6, nosy: 0.9 },
      { cast: "suit", wear: { hair: BLACK, top: NAVY, legs: NAVY, second: WHITE, shoe: BLACK }, kit: "phone", move: "phone", at: [101.8, 59.4], yaw: -2.6, nosy: 0.3 },
      { cast: "girl", wear: { skin: BROWN, hair: BLACK, top: [0.34, 0.24, 0.04], legs: BLACK, shoe: WHITE, second: BLACK }, move: ["chat", "listen"], each: 8, at: [103.0, 60.4], yaw: -2.3, nosy: 0.5 },
      // the terrace: elbows, a last picture
      { cast: "man", wear: { hair: CHESTNUT, top: OLIVE, legs: DENIM, shoe: BROWN }, move: "lookup", at: [18.9, 160.9], yaw: 3.05, nosy: 0.5 },
      { cast: "woman", wear: { skin: PALE, hair: FAIR, top: GREY, shoe: BLACK }, kit: "camera", move: "photo", at: [17.8, 160.95], yaw: 3.25, nosy: 0.4 },
      { cast: "jacket", wear: { hair: SILVER, top: BROWN, legs: GREY, second: CREAM, shoe: BLACK }, move: ["point", "listen"], each: 9, at: [-15, 160.7], yaw: 3.0, nosy: 0.3 },
      { cast: "girl", wear: { hair: BLACK, top: TEAL, legs: GREY, shoe: WHITE, second: SAND }, move: ["listen", "lookup"], each: 9, at: [-14.0, 160.9], yaw: 3.3, nosy: 0.6 },
    ],
  }),
};
const SKIN2: RGB = [0.30, 0.17, 0.11];
/** Metres beyond which nobody is drawn, and within which one sees a nose: on a computer, on a phone. */
/** By day somebody further than this is a crumb in the haze; at night they stand against the lamps. */
const SEEN = [120, 34], BY_DAY = 80, NOSE = [11, 4.5], CROWD = [99, 7];

/** The way he would go with his eyes open: poles, trees and bins stand where they stand. */
function round(place: Place, path: P2[], side: number): Route {
  const r = new Route(path), n = Math.max(2, Math.round(r.length / 0.4)), q = Array.from({ length: n + 1 }, (_, i) => { const a = r.at((i / n) * r.length); return [a.x, a.z, Math.cos(a.yaw), -Math.sin(a.yaw)]; }), off = q.map(() => 0);
  for (let k = 0; k < 14; k++) { q.forEach(([x, z, cx, cz], i) => { const at = (o: number) => place.walls.hit(x + cx * (side + o), z + cz * (side + o), 0.36); if (!at(off[i])) return; for (let d = 0.06; d < 1.1; d += 0.06) { const s = off[i] < 0 ? -1 : 1; if (!at(off[i] + s * d)) { off[i] += s * d; return; } if (!at(off[i] - s * d)) { off[i] -= s * d; return; } } }); if (k < 13) for (let i = 1; i < n; i++) off[i] = off[i] * 0.4 + (off[i - 1] + off[i + 1]) * 0.3; }
  return new Route(q.map(([x, z, cx, cz], i): P2 => [x + cx * off[i], z + cz * off[i]]));
}
class Walker {
  readonly route: Route; s: number; v = 0; aside = 0; private yaw = 0; gone = false; private start = false;
  constructor(readonly him: Person, readonly who: Go, place: Place) { this.route = round(place, who.path, who.side ?? 0); this.s = who.ahead ?? 0; this.start = !who.from; }
  step(dt: number, place: Place, bx: number, bz: number, bvx: number, bvz: number, soon: number) {
    const p = this.him, w = this.who; if (!this.start) { const a = this.route.at(this.s); if (Math.hypot(a.x - bx, a.z - bz) < w.from!) this.start = true; else { this.set(place, 0); if (!w.kit) p.does("wait", 0.1); p.step(dt); return; } }
    // somebody is coming: where will he be in a moment, and on which side of me
    const dx = p.x - bx, dz = p.z - bz, v2 = bvx * bvx + bvz * bvz, t = v2 > 0.5 ? clamp((dx * bvx + dz * bvz) / v2, 0, 2.4) : 0, nx = dx - bvx * t, nz = dz - bvz * t, miss = Math.hypot(nx, nz), danger = smooth(1.5, 0.7, miss) * smooth(2.4, 1.6, t), c = Math.cos(this.yaw), s = Math.sin(this.yaw), side = nx * c - nz * s >= 0 ? 1 : -1;
    const home = (w.side ?? 0), want = danger > 0.05 ? this.aside + side * 0.9 * danger : 0, next = damp(this.aside, clamp(want, -1.4, 1.4), danger > 0.05 ? 4.5 : 0.8, dt), a = this.route.at(this.s), ax = a.x + c * (home + next), az = a.z - s * (home + next); if (danger < 0.05 || !place.walls.hit(ax, az, 0.24)) this.aside = next;
    const end = this.route.length - this.s, pace = end < 0.4 ? 0 : w.pace * (danger > 0.35 ? 0.25 : 1) * soon; this.v = damp(this.v, pace, 3.5, dt); if (this.v < 0.02) this.v = 0; const went = this.v * dt; this.s = Math.min(this.route.length, this.s + went); this.set(place, dt);
    if (end < 0.5 && w.then) p.does(w.then); else if (this.v < 0.16 && p.move !== "wait" && !w.kit) p.does("wait", 0.6); else if (this.v > 0.3) p.does(w.move, 0.5); p.step(dt, went);
  }
  private set(place: Place, dt: number) { const p = this.him, a = this.route.at(this.s), b = this.route.at(Math.min(this.route.length, this.s + 0.8)), yaw = this.s < this.route.length - 0.8 ? Math.atan2(b.x - a.x, b.z - a.z) : this.yaw; this.yaw = dt ? dampAngle(this.yaw, yaw, 4, dt) : yaw; const c = Math.cos(this.yaw), s = Math.sin(this.yaw), o = (this.who.side ?? 0) + this.aside; p.x = a.x + c * o; p.z = a.z - s * o; p.y = place.ground.height(p.x, p.z); p.yaw = this.yaw; }
}

/** From a hand to a collar, with some slack: it shows that nobody is pulling. */
class Leash {
  readonly mesh: Mesh; private a = new Vector3(); private b = new Vector3();
  constructor() { const N = 9, g = new BufferGeometry(), i: number[] = []; for (let k = 0; k < N - 1; k++) for (let j = 0; j < 3; j++) { const a = k * 3 + j, b = k * 3 + ((j + 1) % 3); i.push(a, b, a + 3, b, b + 3, a + 3); } g.setAttribute("position", new BufferAttribute(new Float32Array(N * 9), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(N * 9).map((_, k) => (k % 3 === 1 ? 1 : 0)), 3)); g.setAttribute("color", new BufferAttribute(new Float32Array(N * 9).map((_, k) => [0.28, 0.02, 0.02][k % 3]), 3)); g.setIndex(i); this.mesh = new Mesh(arrange(g), solid({ rough: 0.8, specular: 0.4 }, "leash")); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.name = "leash"; }
  pull(from: Vector3, to: Vector3, long: number) { this.a.copy(from); this.b.copy(to); const p = this.mesh.geometry.attributes.position as BufferAttribute, d = from.distanceTo(to), sag = Math.sqrt(Math.max(0, long * long - d * d)) * 0.42; for (let k = 0; k < 9; k++) { const t = k / 8, x = lerp(from.x, to.x, t), z = lerp(from.z, to.z, t), y = lerp(from.y, to.y, t) - sag * 4 * t * (1 - t) * (0.6 + 0.8 * t); for (let j = 0; j < 3; j++) { const e = j * 2.094; p.setXYZ(k * 3 + j, x + Math.cos(e) * 0.007, y + Math.sin(e) * 0.007, z + Math.sin(e) * 0.004); } } p.needsUpdate = true; }
}
/** A dog has his own idea of a walk: a bit ahead, a bit behind, and every post is a letter to be read. */
class Dog {
  readonly leash = new Leash(); private v = 0; private along = 1.2; private side = 0.45; private t = 5; private read = 0; barked = false;
  constructor(readonly him: Person, readonly man: Walker) { this.jump(); }
  private jump() { const m = this.man.him; this.him.x = m.x + Math.sin(m.yaw) * 1.2; this.him.z = m.z + Math.cos(m.yaw) * 1.2; this.him.yaw = m.yaw; }
  step(dt: number, place: Place) {
    const d = this.him, m = this.man.him, s = Math.sin(m.yaw), c = Math.cos(m.yaw); if (Math.hypot(d.x - m.x, d.z - m.z) > 4) this.jump(); this.t -= dt; if (this.read > 0) { this.read -= dt; } else if (this.t < 0) { this.t = 5 + ((this.t * -977 + m.z * 13) % 5 + 5) % 5; this.read = this.man.v > 0.3 ? 1.3 : 3; }
    const tx = m.x + s * this.along + c * -this.side, tz = m.z + c * this.along - s * -this.side, dx = tx - d.x, dz = tz - d.z, l = Math.hypot(dx, dz), stay = this.read > 0 && Math.hypot(d.x - m.x, d.z - m.z) < 1.65, want = stay ? 0 : clamp(l * 1.6, 0, 1) * Math.max(this.man.v, 0.35) * (1 + 0.7 * smooth(0.2, 1.2, l)); this.v = damp(this.v, l < 0.12 ? this.man.v : want, 5, dt); if (this.v < 0.05) this.v = 0;
    if (this.v > 0.05) d.yaw = dampAngle(d.yaw, l > 0.25 ? Math.atan2(dx, dz) : m.yaw, 5, dt); const went = this.v * dt; d.x += Math.sin(d.yaw) * went; d.z += Math.cos(d.yaw) * went; d.y = place.ground.height(d.x, d.z); d.does(this.v > 0.12 ? "dog_walk" : "dog_wait", 0.3); d.step(dt, went);
  }
  tie() { this.leash.pull(this.man.him.rightHand(), this.him.collar(), 1.75); }
}

/** A post with a sign, where a bus has been expected for a while. */
function busStop() { const t = new Things(new Vector3(), new Vector3()), v = (x: number, y: number, z: number) => new Vector3(x, y, z); t.rod(v(0, 0, 0), v(0, 2.75, 0), 0.03, 0.03, [0.1, 0.105, 0.11], 0, 8); t.lump(v(0, 2.42, 0.045), 0.24, 0.32, 0.014, [0.40, 0.26, 0.03], 0, 0.18, 12); t.lump(v(0, 2.60, 0.062), 0.2, 0.09, 0.006, [0.05, 0.05, 0.055], 0, 0.18, 12); for (let k = 0; k < 4; k++) t.lump(v(-0.02 + (k % 2) * 0.02, 2.42 - k * 0.065, 0.062), 0.15 - (k % 3) * 0.02, 0.014, 0.004, [0.06, 0.05, 0.03], 0, 0.3, 6); t.lump(v(0, 1.45, 0.045), 0.16, 0.24, 0.012, [0.42, 0.41, 0.38], 0, 0.18, 12); return still(t, "bus_stop"); }
/** Wool, forty years, two metres by one: half inside, half over the railing. */
function rug() { const rows = 11, P: number[] = [], C: number[] = [], I: number[] = []; const W = 0.62, line: [number, number][] = [[-0.12, 0.45], [-0.11, 0.62], [-0.09, 0.8], [-0.045, 0.955], [0, 0.985], [0.05, 0.955], [0.085, 0.8], [0.1, 0.6], [0.105, 0.4], [0.11, 0.2], [0.115, 0.02]];
  for (let r = 0; r < rows; r++) for (let k = 0; k < 13; k++) { const u = k / 12, x = (u - 0.5) * 2 * W, wave = 0.018 * Math.sin(u * 17 + 1) * (r > 5 ? (r - 5) / 5 : 0.2), [z, y] = line[r]; P.push(x, y + 0.006 * Math.sin(u * 9), z + wave); const edge = Math.min(u, 1 - u) < 0.09 || r === 0 || r === rows - 1, d = Math.abs(((r + 0.5) % 4) - 2) / 2 + Math.abs(((u * 4) % 1) - 0.5) * 2; C.push(...(edge ? [0.05, 0.035, 0.05] : d < 0.85 ? [0.34, 0.24, 0.13] : d < 1.25 ? [0.05, 0.06, 0.1] : [0.24, 0.035, 0.03])); }
  for (let r = 0; r + 1 < rows; r++) for (let k = 0; k < 12; k++) { const a = r * 13 + k; I.push(a, a + 1, a + 13, a + 1, a + 14, a + 13); } const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(P), 3)); g.setAttribute("color", new BufferAttribute(new Float32Array(C), 3)); g.setIndex(I); g.computeVertexNormals(); const m = new Mesh(arrange(g), solid({ rough: 1, specular: 0.15 }, "rug")); m.name = "rug"; m.receiveShadow = m.castShadow = true; return m; }
/** Three letters over a door, and somewhere to put the cup down. */
function bar(x: number, y: number, z: number, yaw: number) {
  const g = at(x, y, z, yaw), t = new Things(new Vector3(), new Vector3()), v = (a: number, b: number, c: number) => new Vector3(a, b, c), IRON: RGB = [0.05, 0.05, 0.055]; t.rod(v(0, 2.98, 0), v(0, 2.98, 0.72), 0.014, 0.014, IRON, 0, 6); t.lump(v(0, 2.68, 0.4), 0.07, 0.24, 0.31, [0.4, 0.38, 0.32], 0, 0.15, 12);
  t.lump(v(-1.55, 0.73, 0.75), 0.3, 0.012, 0.3, [0.42, 0.42, 0.42], 0, 1, 16); t.rod(v(-1.55, 0.02, 0.75), v(-1.55, 0.72, 0.75), 0.022, 0.022, IRON, 0, 8); t.lump(v(-1.55, 0.02, 0.75), 0.19, 0.018, 0.19, IRON, 0, 1, 12); t.rod(v(-1.48, 0.745, 0.82), v(-1.48, 0.8, 0.82), 0.022, 0.034, [0.6, 0.58, 0.54], 0, 8); t.lump(v(-1.48, 0.748, 0.82), 0.06, 0.004, 0.06, [0.6, 0.58, 0.54], 0, 1, 10); g.add(still(t, "bar"));
  const w = words([{ text: "BAR", size: 0.21, weight: 700 }], { w: 0.56, h: 0.42, ink: "#7a1712", paper: "#e9dcb8", align: "center", pad: 0.085, glow: 0.62 }), one = w.geometry; w.geometry = mergeGeometries([-1, 1].map((s) => one.clone().rotateY((s * Math.PI) / 2).translate(s * 0.0745, 2.68, 0.4)))!; w.geometry.userData.arranged = true; g.add(w); return g;
}
/** Telephones light up the faces of whoever looks at them: all the screens of a place in one sheet. */
class Screens { readonly mesh: Mesh; private n = 0; constructor(readonly most: number) { const g = new BufferGeometry(), i: number[] = []; for (let k = 0; k < most; k++) i.push(k * 4, k * 4 + 1, k * 4 + 2, k * 4, k * 4 + 2, k * 4 + 3); g.setAttribute("position", new BufferAttribute(new Float32Array(most * 12).fill(-50), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(most * 12).fill(1), 3)); g.setIndex(i); this.mesh = new Mesh(arrange(g), solid({ lit: 0, specular: 0, glow: new Vector3(0.62, 0.74, 0.95) }, "screens")); this.mesh.name = "screens"; this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; }
  begin() { this.n = 0; } show(q: Vector3[] | null) { if (!q || this.n >= this.most) return; const p = this.mesh.geometry.attributes.position as BufferAttribute; q.forEach((v, i) => p.setXYZ(this.n * 4 + i, v.x, v.y, v.z)); this.n++; } end() { const p = this.mesh.geometry.attributes.position as BufferAttribute; for (let k = this.n * 4; k < this.most * 4; k++) p.setXYZ(k, 0, -50, 0); p.needsUpdate = true; this.mesh.visible = this.n > 0; } }
function still(t: Things, name: string) { const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(t.p), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(t.n), 3)); g.setAttribute("color", new BufferAttribute(new Float32Array(t.c), 3)); g.setIndex(t.i); const m = new Mesh(arrange(g), solid({ rough: 0.55, specular: 0.6 }, name)); m.name = name; m.castShadow = m.receiveShadow = true; return m; }

export const folk: PlayMaker = (g: Game, place: Place): Play => {
  const plan = WHO[place.name]?.(place); let off = false; if (!plan) return { spots: [] };
  const small = g.stage.tier.lod === 1 ? 1 : 0, sun = place.plan.sky.sunElevation, soft = () => g.soft, stays: { p: Person; w: Stay; t: number; k: number; hop: number; hx: number; hz: number }[] = [], walks: Walker[] = [], dogs: Dog[] = [], all: { p: Person; nosy: number; lit: number; lx: number; lz: number; own: boolean; sit: boolean }[] = []; let traces: Traces | null = null, screens: Screens | null = null, thump = 0;
  const seen = sun > 0 ? Math.min(BY_DAY, SEEN[small]) : SEEN[small], things: Object3D[] = [];
  void g.rider.later.then(async () => {
    const F = await Folk.come(); if (!F || off) return; const here: Person[] = [], add = (p: Person, own: boolean, nosy = 0.5, sit = false) => { here.push(p); all.push({ p, nosy, lit: 9, lx: 1e9, lz: 0, own, sit }); return p; };
    plan.go.slice(0, small ? 3 : 99).forEach((w, i) => { const p = add(new Person(F, w, w.move, i + 3), false, w.nosy), k = new Walker(p, w, place); walks.push(k); k.step(0, place, 1e6, 1e6, 0, 0, 1); if (w.dog) { const d = new Dog(add(new Person(F, { cast: "dog", wear: w.dog }, "dog_walk", 2), false, 0.9), k); dogs.push(d); } });
    plan.stay.slice(0, CROWD[small]).forEach((w, i) => { const own = sun > 0 && !small, p = add(new Person(F, w, [w.move].flat()[0], i * 1.7 + 1), own, w.nosy, w.still); [p.x, p.z] = w.at; p.y = w.y ?? place.ground.height(p.x, p.z); p.yaw = w.yaw; p.put(); stays.push({ p, w, t: 3 + ((i * 2.6) % 5), k: 0, hop: 0, hx: 0, hz: 0 }); if (own) asStatic(p.mesh); if (w.carpet) { const r = rug(); r.position.set(p.x + 0.36, p.y - 0.02, p.z + 0.12); r.rotation.y = w.yaw; if (g.soft) r.userData.soft = softAt(g.soft, p.x + 1, p.y, p.z); asStatic(r); place.root.add(r); } });
    if (plan.bar) { const [x, z, yaw] = plan.bar, b = bar(x, place.ground.height(x, z), z, yaw); b.traverse((o) => { if (g.soft) o.userData.soft = softAt(g.soft, x - 0.8, b.position.y, z); }); asStatic(b); place.root.add(b); things.push(b); }
    if (plan.stop) { const m = busStop(), [x, z] = plan.stop; m.position.set(x, place.ground.height(x, z), z); m.rotation.y = 2.95; if (g.soft) m.userData.soft = softAt(g.soft, x, m.position.y, z); asStatic(m); place.root.add(m); things.push(m); }
    const marks = new Traces(place.ground, all.length, place.plan.sky.sunToward as [number, number], sun); for (const p of here) { if (g.soft) p.soft = softAt(g.soft, p.x, p.y, p.z); if (place.plan.sky.sunElevation <= 0) p.mesh.layers.enable(MIRRORED); await g.stage.compile(p.mesh); if (off) return; place.root.add(p.mesh); } for (const m of marks.group) place.root.add(m); screens = new Screens(all.length); if (sun <= 0) place.root.add(screens.mesh); for (const d of dogs) place.root.add(d.leash.mesh); traces = marks; // nobody takes a step until the last one is here
  });
  return {
    spots: [], update(dt) {
      if (!traces) return; const b = g.rider.bike, foot = g.rider.mode === "walk", bx = foot ? g.rider.x : b.x, bz = foot ? g.rider.z : b.z, vx = foot ? 0 : b.vx, vz = foot ? 0 : b.vz, cam = g.rig.camera.position;
      for (const w of walks) w.step(dt, place, bx, bz, vx, vz, 1); for (const d of dogs) { d.step(dt, place); const a = Math.hypot(d.him.x - bx, d.him.z - bz); if (!d.barked && a < 7 && Math.hypot(vx, vz) > 3) { d.barked = true; g.sound.bark(d.him); } }
      for (const s of stays) {
        const list = [s.w.move].flat(); if (list.length > 1 && (s.t -= dt) < 0) { s.t = s.w.each ?? 8; s.k = (s.k + 1) % list.length; s.p.does(list[s.k], 0.8); } s.p.step(dt);
        if (s.w.carpet) { const k = (thump += dt) % 1.04; if (k < dt && Math.hypot(bx - s.p.x, bz - s.p.z) < 30) g.sound.hit("sheet", 0.12); }
        // whoever is about to be run over moves, and goes back to what he was doing
        if (!s.w.still && s.w.y === undefined) { const dx = s.w.at[0] - bx, dz = s.w.at[1] - bz, d = Math.hypot(dx, dz) || 1, need = clamp(1.05 - d, 0, 0.8); s.hop = damp(s.hop, need, need > s.hop ? 9 : 1.2, dt); if (need > 0.01) { s.hx = dx / d; s.hz = dz / d; } s.p.x = s.w.at[0] + s.hx * s.hop; s.p.z = s.w.at[1] + s.hz * s.hop; }
      }
      traces.begin(); screens!.begin(); for (const o of things) o.visible = Math.hypot(o.position.x - cam.x, o.position.z - cam.z) < seen + 5;
      for (const a of all) {
        const p = a.p, d = Math.hypot(p.x - cam.x, p.z - cam.z), near = Math.hypot(p.x - bx, p.z - bz); p.mesh.visible = d < seen; if (!p.mesh.visible) continue; p.detail(d, NOSE[small]);
        if (near < 17 && near > 0.8) p.glance(bx, bz, a.nosy * smooth(17, 12, near)); else p.want = 0; p.put(); if (sun <= 0 && p.look.kit && d < 70) screens!.show(p.screen());
        if ((a.lit += dt) > 0.3 && soft() && Math.hypot(p.x - a.lx, p.z - a.lz) > 0.5) { a.lit = 0; a.lx = p.x; a.lz = p.z; p.soft = softAt(soft()!, p.x, p.y, p.z); }
        const dog = p.look.cast === "dog"; traces.mark(p.x, p.y, p.z, p.yaw, dog ? 0.17 : 0.32, dog ? 0.4 : a.sit ? 0.5 : 0.28, dog ? 0.34 : p.size, a.own);
      }
      screens!.end(); traces.end(); for (const d of dogs) { d.leash.mesh.visible = d.him.mesh.visible; if (d.leash.mesh.visible) d.tie(); }
    }, dispose() { off = true; },
  };
};

