// The room behind the lit window, as somebody in the street sees it, and the same one you find when you go up: a grid
// ceiling with a square lamp in it, a blind half way up, the back of a screen, a plant that wants the light. Now and then a
// shadow crosses. One mesh that shines with its own colours, because nobody will ever be inside it.
import { BufferAttribute, BufferGeometry, Mesh, type Vector3 } from "three/webgpu";
import { arrange, solid } from "../core/matter.ts";
import { smooth } from "../core/math.ts";

type P = [number, number, number];
/** Half the opening, where the wall ends and the room begins, and the room: half width, depth, ceiling and floor from the middle of the window. */
const W = 0.55, H = 0.725, WALL = 0.3, HALF = 1.66, DEEP = 4.3, TOP = 1.125, LOW = -1.6;
const LAMPS: P[] = [[0.12, TOP, 1.2], [-0.98, TOP, 2.6]], PLATE = 0.27, CELL = 0.125, SHINE = 4.6, WARM: P = [1, 0.75, 0.46];

/** +z goes into the building, as in the rooms of `world/set.ts`, and the origin is the middle of the opening. */
export class Glimpse {
  readonly mesh: Mesh; private readonly at: BufferAttribute; private readonly base: Uint8Array; private readonly pos: Float32Array; private readonly roof: number[] = []; private t = 6; private clean = true;
  constructor(where: Vector3, yaw: number) {
    const p: number[] = [], n: number[] = [], c: number[] = [], ix: number[] = [];
    /** Light of the lamps on a point that faces `N`, with what the walls throw back. They look down, so the ceiling only gets the second hand of it. */
    const light = (q: P, N: P, tint: P, gain = 1): P => { let e = 0.085; for (const L of LAMPS) { const d = [L[0] - q[0], L[1] - q[1], L[2] - q[2]], r2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2, r = Math.sqrt(r2) || 1; e += (0.42 * Math.max(0, (d[0] * N[0] + d[1] * N[1] + d[2] * N[2]) / r) * Math.max(0, d[1] / r)) / (0.45 + r2); } const corner = 1 - 0.4 * Math.exp(-Math.min(HALF - Math.abs(q[0]), Math.abs(TOP - q[1]) || 9, DEEP - q[2] || 9) * 7); e *= corner * gain; return [Math.min(1, e * tint[0] * WARM[0]), Math.min(1, e * tint[1] * WARM[1]), Math.min(1, e * tint[2] * WARM[2])]; };
    const quad = (o: P, u: P, v: P, a: number, b: number, colour: (q: P) => P) => { const s = p.length / 3; for (let j = 0; j <= b; j++) for (let i = 0; i <= a; i++) { const q: P = [0, 1, 2].map((k) => o[k] + (u[k] * i) / a + (v[k] * j) / b) as P; p.push(...q); n.push(0, 0, -1); c.push(...colour(q)); } for (let j = 0; j < b; j++) for (let i = 0; i < a; i++) { const k = s + j * (a + 1) + i; ix.push(k, k + 1, k + a + 2, k, k + a + 2, k + a + 1); } };
    const wall: P = [0.86, 0.82, 0.74], white: P = [1, 0.97, 0.92], flat = (col: P) => () => col;
    for (const s of [-1, 1]) quad([s * HALF, LOW, WALL], [0, 0, DEEP - WALL], [0, TOP - LOW, 0], 10, 8, (q) => light(q, [-s, 0, 0], wall)); quad([-HALF, LOW, DEEP], [2 * HALF, 0, 0], [0, TOP - LOW, 0], 8, 8, (q) => light(q, [0, 0, -1], wall)); quad([-HALF, LOW, WALL], [2 * HALF, 0, 0], [0, 0, DEEP - WALL], 3, 3, (q) => light(q, [0, 1, 0], [0.5, 0.47, 0.42]));
    // the ceiling is a grid, and above it there is the dark. Each bar has its underside and the side it turns to the street or to its neighbour
    const from = p.length / 3, long = 7, glow = (q: P) => LAMPS.reduce((k, L) => k + 0.5 * Math.exp(-3.2 * Math.max(0, Math.hypot(q[0] - L[0], q[2] - L[2]) - PLATE)), 1), bar = (q: P) => light(q, [0, -1, 0], white, 2.1 * glow(q)), side = (q: P) => light(q, [0, -1, 0], white, 1.15 * glow(q));
    quad([-HALF, TOP + 0.05, WALL], [2 * HALF, 0, 0], [0, 0, DEEP - WALL], 4, 4, flat([0.012, 0.009, 0.007]));
    for (let x = -HALF + CELL; x < HALF; x += CELL) { quad([x - 0.013, TOP, WALL], [0.026, 0, 0], [0, 0, DEEP - WALL], 1, long * 2, bar); quad([x - Math.sign(x) * 0.013, TOP, WALL], [0, 0.05, 0], [0, 0, DEEP - WALL], 1, long, side); }
    for (let z = WALL + CELL / 2; z < DEEP; z += CELL) { quad([-HALF, TOP - 0.001, z - 0.013], [2 * HALF, 0, 0], [0, 0, 0.026], long, 1, bar); quad([-HALF, TOP - 0.001, z - 0.013], [2 * HALF, 0, 0], [0, 0.05, 0], long, 1, side); }
    for (let i = from; i < p.length / 3; i++) this.roof.push(i);
    for (const [x, y, z] of LAMPS) { const e = PLATE + 0.03; quad([x - e, y - 0.004, z - e], [2 * e, 0, 0], [0, 0, 2 * e], 1, 1, flat([0.2, 0.16, 0.11])); quad([x - PLATE, y - 0.008, z - PLATE], [2 * PLATE, 0, 0], [0, 0, 2 * PLATE], 1, 1, flat([1, 0.93, 0.78])); }
    // the blind: the box, slats that somebody pulled up to here, the bar at the foot of it and the cord
    const slat = (y: number, tilt: number, tone: number) => { const s = p.length / 3; for (let i = 0; i <= 6; i++) for (const k of [0, 1]) { const q: P = [-W - 0.03 + (i / 6) * (2 * W + 0.06), y + k * tilt, WALL + 0.02 + k * 0.03]; p.push(...q); n.push(0, 0, -1); c.push(tone * (0.8 + 0.2 * k) * WARM[0], tone * (0.8 + 0.2 * k) * WARM[1] * 0.96, tone * (0.8 + 0.2 * k) * WARM[2] * 0.86); } for (let i = 0; i < 6; i++) ix.push(s + 2 * i, s + 2 * i + 2, s + 2 * i + 3, s + 2 * i, s + 2 * i + 3, s + 2 * i + 1); };
    for (let i = 0; i < 6; i++) slat(H - 0.02 - i * 0.027, -0.012 - 0.0015 * ((i * 7) % 4), 0.1 + 0.016 * i); quad([-W - 0.03, 0.53, WALL + 0.02], [2 * W + 0.06, 0.008, 0], [0, 0.026, 0], 2, 1, flat([0.075, 0.058, 0.04])); quad([0.4, -0.12, WALL + 0.018], [0.006, 0, 0], [0, 0.66, 0], 1, 1, flat([0.09, 0.07, 0.05]));
    // the back of a screen that stands on the desk under the window, a corner of it above the sill
    const back = (x: number, y: number, z: number, w: number, h: number, d: number, turn: number, tint: P) => { const u = Math.cos(turn), v = Math.sin(turn); quad([x, y, z], [w * u, 0, w * v], [0, h, 0], 3, 3, (q) => light([q[0], q[1], q[2]], [0, 1, 0], tint, 0.35)); quad([x, y + h, z], [w * u, 0, w * v], [-d * v, 0, d * u], 3, 1, (q) => light(q, [0, 1, 0], tint, 1.6)); quad([x + w * u, y, z + w * v], [-d * v, 0, d * u], [0, h, 0], 1, 2, (q) => light(q, [0.6, 0.5, 0], tint)); };
    back(-W - 0.12, -0.72, 0.4, 0.56, 0.5, 0.03, 0.2, [0.3, 0.27, 0.28]);
    // the plant: leaves that rise, bend and come down again, and lean towards the street because the light is there
    const pot: P = [0.33, -0.66, 0.42]; for (let i = 0; i < 15; i++) { const w = i * 2.4, tall = 0.44 + 0.2 * ((i * 5) % 7) / 6, out = 0.13 + 0.12 * ((i * 3) % 5) / 4, dx = Math.cos(w), dz = Math.sin(w) * 0.5 - 0.12, s = p.length / 3; for (let k = 0; k <= 5; k++) { const t = k / 5, y = pot[1] + tall * (1.5 * t - 0.62 * t * t), r = out * t * t * 1.25, half = 0.027 * Math.sin(Math.PI * Math.min(1, 0.12 + t * 0.88)) + 0.002; for (const m of [-1, 1]) { const q: P = [pot[0] + dx * r - Math.sin(w) * half * m, y, Math.max(WALL + 0.03, pot[2] + dz * r + 0.4 * half * m)]; p.push(...q); n.push(0, 0, -1); c.push(...light(q, [0, 1, 0], i % 3 ? [0.2, 0.34, 0.13] : [0.3, 0.42, 0.17], 0.45 + 0.9 * t)); } } for (let k = 0; k < 5; k++) { const a = s + k * 2; ix.push(a, a + 1, a + 3, a, a + 3, a + 2); } }
    // the thickness of the wall takes the light, less and less towards the street. Sunset does the rest: here it ends in the colour of plaster in shade
    const edge = (gain: number) => (q: P): P => { const k = Math.max(0, q[2] / WALL) ** 1.6; return [(0.022 + 0.2 * k) * gain, (0.017 + 0.12 * k) * gain, (0.015 + 0.055 * k) * gain]; };
    quad([-W, H - 0.004, 0.17], [2 * W, 0, 0], [0, 0, WALL - 0.17], 4, 5, edge(1.5)); for (const s of [-1, 1]) quad([s * (W - 0.004), -H, 0.17], [0, 0, WALL - 0.17], [0, 2 * H, 0], 5, 6, edge(1.1)); quad([-W, -H + 0.004, 0.17], [2 * W, 0, 0], [0, 0, WALL - 0.17], 4, 5, edge(1.8));
    const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(p), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(n), 3)); g.setAttribute("color", new BufferAttribute(new Float32Array(c), 3)); g.setIndex(ix); arrange(g); g.computeBoundingSphere();
    this.at = g.getAttribute("color") as BufferAttribute; this.base = (this.at.array as Uint8Array).slice(); this.pos = new Float32Array(p); const m = (this.mesh = new Mesh(g, solid({ color: 0xffffff, lit: 0, shine: SHINE, specular: 0 }, "glimpse"))); m.name = "glimpse"; m.castShadow = m.receiveShadow = false; m.position.copy(where); m.rotation.y = yaw; m.updateMatrixWorld(true);
  }
  /** Somebody walks by under the lamps every quarter of a minute: big and soft on the ceiling. */
  update(dt: number) {
    this.t = (this.t + dt) % 15; const k = this.t / 4.2; if (k > 1) { if (!this.clean) { (this.at.array as Uint8Array).set(this.base); this.at.needsUpdate = true; this.clean = true; } return; }
    this.clean = false; const a = this.at.array as Uint8Array, x = -2.6 + k * 5.2, z = 2.9 - 0.5 * Math.sin(k * 3), fade = smooth(0, 0.15, k) * (1 - smooth(0.85, 1, k)); for (const i of this.roof) { const d = Math.hypot((this.pos[i * 3] - x) * 1.25, this.pos[i * 3 + 2] - z), s = 1 - 0.55 * fade * (1 - smooth(0.25, 1.15, d)); for (let j = 0; j < 3; j++) a[i * 4 + j] = this.base[i * 4 + j] * s; } this.at.needsUpdate = true;
  }
  dispose() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); (this.mesh.material as { dispose(): void }).dispose(); }
}
