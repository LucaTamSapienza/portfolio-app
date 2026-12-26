// The room behind the lit window, as somebody in the street sees it: a lamp on its cord, a big screen on the far wall with
// somebody's work on it, and somebody who has got up to look outside. Now and then a shadow crosses the ceiling. One mesh
// that shines with its own colours, because nobody will ever be inside it.
import { BufferAttribute, BufferGeometry, Mesh, type Vector3 } from "three/webgpu";
import { arrange, solid } from "../core/matter.ts";
import { smooth } from "../core/math.ts";

type P = [number, number, number];
/** Half the opening, where the wall ends and the room begins, and the room: half width, depth, ceiling and floor from the middle of the window. */
const W = 0.55, H = 0.725, WALL = 0.3, HALF = 1.3, DEEP = 2.7, TOP = 1.125, LOW = -1.6;
/** The mouth of the lamp, and how wide it is. */
const LAMP: P = [0.36, 0.56, 1.45], MOUTH = 0.2, SHINE = 3.1, WARM: P = [1, 0.72, 0.42];

/** +z goes into the building, as in the rooms of `world/set.ts`, and the origin is the middle of the opening. */
export class Glimpse {
  readonly mesh: Mesh; private readonly at: BufferAttribute; private readonly base: Uint8Array; private readonly pos: Float32Array; private readonly roof: number[] = []; private t = 6; private clean = true;
  constructor(where: Vector3, yaw: number) {
    const p: number[] = [], n: number[] = [], c: number[] = [], ix: number[] = [];
    /** Light of the lamp on a point that faces `N`, with what the walls throw back. Its shade is of cloth: some of it goes up too. */
    const light = (q: P, N: P, tint: P, gain = 1): P => { const d = [LAMP[0] - q[0], LAMP[1] - 0.04 - q[1], LAMP[2] - q[2]], r2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2, r = Math.sqrt(r2) || 1, down = smooth(-0.12, 0.42, d[1] / r); let e = 0.07 + ((0.16 + 0.34 * down) * Math.max(0, (d[0] * N[0] + d[1] * N[1] + d[2] * N[2]) / r)) / (0.35 + r2); const corner = 1 - 0.45 * Math.exp(-Math.min(HALF - Math.abs(q[0]), Math.abs(TOP - q[1]) || 9, DEEP - q[2] || 9) * 6); e *= corner * gain; return [Math.min(1, e * tint[0] * WARM[0]), Math.min(1, e * tint[1] * WARM[1]), Math.min(1, e * tint[2] * WARM[2])]; };
    const quad = (o: P, u: P, v: P, a: number, b: number, colour: (q: P) => P) => { const s = p.length / 3; for (let j = 0; j <= b; j++) for (let i = 0; i <= a; i++) { const q: P = [0, 1, 2].map((k) => o[k] + (u[k] * i) / a + (v[k] * j) / b) as P; p.push(...q); n.push(0, 0, -1); c.push(...colour(q)); } for (let j = 0; j < b; j++) for (let i = 0; i < a; i++) { const k = s + j * (a + 1) + i; ix.push(k, k + 1, k + a + 2, k, k + a + 2, k + a + 1); } };
    const wall: P = [0.9, 0.84, 0.74], white: P = [1, 0.97, 0.92], flat = (col: P) => () => col;
    for (const s of [-1, 1]) quad([s * HALF, LOW, WALL], [0, 0, DEEP - WALL], [0, TOP - LOW, 0], 16, 18, (q) => light(q, [-s, 0, 0], wall)); quad([-HALF, LOW, DEEP], [2 * HALF, 0, 0], [0, TOP - LOW, 0], 20, 22, (q) => light(q, [0, 0, -1], wall));
    const from = p.length / 3; quad([-HALF, TOP, WALL], [2 * HALF, 0, 0], [0, 0, DEEP - WALL], 22, 20, (q) => light(q, [0, -1, 0], white, 1.05)); for (let i = from; i < p.length / 3; i++) this.roof.push(i);
    // the lamp: a cord, a cone of cloth with the light behind it, and from the street one looks right into its mouth
    const ring = (y0: number, r0: number, y1: number, r1: number, a: P, b: P) => { const s = p.length / 3, m = 22; for (let k = 0; k <= m; k++) { const w = (k / m) * 2 * Math.PI; for (const [y, r, col] of [[y0, r0, a], [y1, r1, b]] as const) { p.push(LAMP[0] + Math.cos(w) * r, y, LAMP[2] + Math.sin(w) * r); n.push(0, 0, -1); c.push(...col); } } for (let k = 0; k < m; k++) { const q = s + k * 2; ix.push(q, q + 1, q + 3, q, q + 3, q + 2, q, q + 3, q + 1, q, q + 2, q + 3); } };
    quad([LAMP[0] - 0.005, LAMP[1] + 0.16, LAMP[2]], [0.01, 0, 0], [0, TOP - LAMP[1] - 0.16, 0], 1, 1, flat([0.03, 0.022, 0.018])); ring(LAMP[1], MOUTH, LAMP[1] + 0.17, 0.07, [0.62, 0.34, 0.13], [0.36, 0.17, 0.06]); ring(LAMP[1] + 0.012, MOUTH - 0.01, LAMP[1] + 0.05, 0.001, [0.95, 0.66, 0.34], [1, 0.95, 0.8]);
    // the screen on the far wall: a dark page with rows in few colours, the way anybody's work looks from thirty steps away
    const sx = 0.36, sy = 0.6, sw = 0.88, sh = 0.47, sz = DEEP - 0.05; quad([sx - 0.02, sy - 0.02, sz + 0.004], [sw + 0.04, 0, 0], [0, sh + 0.04, 0], 1, 1, flat([0.012, 0.012, 0.014])); quad([sx, sy, sz], [sw, 0, 0], [0, sh, 0], 1, 1, flat([0.03, 0.06, 0.1])); quad([sx, sy, sz - 0.002], [0.17, 0, 0], [0, sh, 0], 1, 1, flat([0.016, 0.034, 0.06]));
    const ROWS: P[] = [[0.42, 0.5, 0.6], [0.2, 0.42, 0.6], [0.5, 0.3, 0.46], [0.36, 0.48, 0.26]]; for (let j = 0; j < 13; j++) { let x = sx + 0.21 + 0.035 * ((j * 5) % 4); for (let k = 0; k < 2 + ((j * 7) % 3); k++) { const w = 0.05 + 0.028 * ((j * 3 + k * 5) % 6); if (x + w > sx + sw - 0.05) break; quad([x, sy + sh - 0.05 - j * 0.036, sz - 0.004], [w, 0, 0], [0, 0.015, 0], 1, 1, flat(ROWS[(j * 2 + k * 3) % 4])); x += w + 0.018; } }
    // somebody at the window, seen against the light: dark, with a warm thread along the side of the lamp
    const cut = (o: P, line: [number, number][], rim: number) => { const s = p.length / 3, m = line.length, dark: P = [0.007, 0.005, 0.004]; for (const k of [0, 0.93, 1]) for (const [x, y] of line) { p.push(o[0] + x * k, o[1] + y * k, o[2] - 0.03 * (1 - k)); n.push(0, 0, -1); const side = k === 1 && !(rim < 1 && y > 0.03) ? rim * smooth(-0.1, 0.9, (x * 0.8 + y * 0.6) / (Math.hypot(x, y) || 1)) : 0; c.push(dark[0] + 0.24 * side, dark[1] + 0.13 * side, dark[2] + 0.05 * side); } for (let r = 0; r < 2; r++) for (let k = 0; k < m; k++) { const a = s + r * m + k, b = s + r * m + ((k + 1) % m); ix.push(a, b, b + m, a, b + m, a + m, a, b + m, b, a, a + m, b + m); } };
    // a head with ears, a jaw and hair that has been slept on, and one shoulder lower than the other: an oval on a bust is a road sign
    const near = (w: number, at: number, wide: number) => Math.exp(-(((w - at) / wide) ** 2)), head: [number, number][] = Array.from({ length: 48 }, (_, k) => { const w = (k / 48) * 2 * Math.PI, y = Math.sin(w), up = smooth(0.1, 0.6, y), hair = up * (0.007 + 0.0045 * Math.sin(w * 7 + 0.6) + 0.003 * Math.sin(w * 13)), ear = 0.011 * near(w, Math.PI + 0.12, 0.17) + 0.007 * (near(w, 0, 0.12) + near(w, 2 * Math.PI - 0.12, 0.17)), wide = 0.079 - (y < 0 ? 0.02 * y * y : 0) + hair + ear; const c = Math.cos(w); return [(y < 0 ? Math.sign(c) * Math.abs(c) ** 0.72 : c) * wide + 0.006 * y, y * (0.116 + hair)]; });
    const right: [number, number][] = [[0.054, 0.12], [0.06, 0.06], [0.08, 0.036], [0.125, 0.014], [0.178, -0.012], [0.21, -0.052], [0.226, -0.12], [0.236, -0.22], [0.252, -0.36], [0.24, -0.5], [0.2, -0.62]], left: [number, number][] = [[-0.03, 0.12], [-0.036, 0.055], [-0.07, 0.024], [-0.136, -0.004], [-0.186, -0.034], [-0.214, -0.08], [-0.23, -0.16], [-0.246, -0.28], [-0.25, -0.4], [-0.236, -0.52], [-0.2, -0.62]];
    cut([-0.17, -0.19, 0.74], [...right, ...left.reverse()].reverse(), 0.8); cut([-0.155, 0.0, 0.72], head, 1);
    // the blind: the box, slats that somebody pulled up to here, the bar at the foot of it and the cord
    const slat = (y: number, tilt: number, tone: number) => { const s = p.length / 3; for (let i = 0; i <= 6; i++) for (const k of [0, 1]) { const q: P = [-W - 0.03 + (i / 6) * (2 * W + 0.06), y + k * tilt, WALL + 0.02 + k * 0.03]; p.push(...q); n.push(0, 0, -1); c.push(tone * (0.8 + 0.2 * k) * WARM[0], tone * (0.8 + 0.2 * k) * WARM[1] * 0.96, tone * (0.8 + 0.2 * k) * WARM[2] * 0.86); } for (let i = 0; i < 6; i++) ix.push(s + 2 * i, s + 2 * i + 2, s + 2 * i + 3, s + 2 * i, s + 2 * i + 3, s + 2 * i + 1); };
    for (let i = 0; i < 6; i++) slat(H - 0.02 - i * 0.027, -0.012 - 0.0015 * ((i * 7) % 4), 0.1 + 0.016 * i); quad([-W - 0.03, 0.53, WALL + 0.02], [2 * W + 0.06, 0.008, 0], [0, 0.026, 0], 2, 1, flat([0.075, 0.058, 0.04])); quad([0.4, -0.12, WALL + 0.018], [0.006, 0, 0], [0, 0.66, 0], 1, 1, flat([0.09, 0.07, 0.05]));
    // the thickness of the wall takes the light, less and less towards the street. Sunset does the rest: here it ends in the colour of plaster in shade
    const edge = (gain: number) => (q: P): P => { const k = Math.max(0, q[2] / WALL) ** 1.6; return [(0.022 + 0.2 * k) * gain, (0.017 + 0.12 * k) * gain, (0.015 + 0.055 * k) * gain]; };
    quad([-W, H - 0.004, 0.17], [2 * W, 0, 0], [0, 0, WALL - 0.17], 4, 5, edge(1.5)); for (const s of [-1, 1]) quad([s * (W - 0.004), -H, 0.17], [0, 0, WALL - 0.17], [0, 2 * H, 0], 5, 6, edge(1.1)); quad([-W, -H + 0.004, 0.17], [2 * W, 0, 0], [0, 0, WALL - 0.17], 4, 5, edge(1.8));
    const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(p), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(n), 3)); g.setAttribute("color", new BufferAttribute(new Float32Array(c), 3)); g.setIndex(ix); arrange(g); g.computeBoundingSphere();
    this.at = g.getAttribute("color") as BufferAttribute; this.base = (this.at.array as Uint8Array).slice(); this.pos = new Float32Array(p); const m = (this.mesh = new Mesh(g, solid({ color: 0xffffff, lit: 0, shine: SHINE, specular: 0 }, "glimpse"))); m.name = "glimpse"; m.castShadow = m.receiveShadow = false; m.position.copy(where); m.rotation.y = yaw; m.updateMatrixWorld(true);
  }
  /** Somebody walks by under the lamps every quarter of a minute: big and soft on the ceiling. */
  update(dt: number) {
    this.t = (this.t + dt) % 15; const k = this.t / 4.2; if (k > 1) { if (!this.clean) { (this.at.array as Uint8Array).set(this.base); this.at.needsUpdate = true; this.clean = true; } return; }
    this.clean = false; const a = this.at.array as Uint8Array, x = -2.2 + k * 4.4, z = 1.7 - 0.4 * Math.sin(k * 3), fade = smooth(0, 0.15, k) * (1 - smooth(0.85, 1, k)); for (const i of this.roof) { const d = Math.hypot((this.pos[i * 3] - x) * 1.25, this.pos[i * 3 + 2] - z), s = 1 - 0.55 * fade * (1 - smooth(0.25, 1.15, d)); for (let j = 0; j < 3; j++) a[i * 4 + j] = this.base[i * 4 + j] * s; } this.at.needsUpdate = true;
  }
  dispose() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); (this.mesh.material as { dispose(): void }).dispose(); }
}
