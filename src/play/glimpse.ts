// The room behind the lit window, as somebody in the street sees it: a ceiling, a hanging lamp, the top of a shelf, and
// now and then a shadow that crosses. One mesh that shines with its own colours, because nobody will ever be inside it.
import { BufferAttribute, BufferGeometry, Mesh, type Vector3 } from "three/webgpu";
import { arrange, solid } from "../core/matter.ts";
import { smooth } from "../core/math.ts";

type P = [number, number, number];
/** Half the opening, where the wall ends and the room begins, and the room: half width, depth, ceiling and floor from the middle of the window. */
const W = 0.55, H = 0.725, WALL = 0.3, HALF = 1.66, DEEP = 4.3, TOP = 1.125, LOW = -1.6;
const LAMP: P = [0.42, 0.56, 1.2], SHINE = 4.6, WARM: P = [1, 0.55, 0.21];

/** +z goes into the building, as in the rooms of `world/set.ts`, and the origin is the middle of the opening. */
export class Glimpse {
  readonly mesh: Mesh; private readonly at: BufferAttribute; private readonly base: Uint8Array; private readonly pos: Float32Array; private readonly roof: number[] = []; private t = 6; private clean = true;
  constructor(where: Vector3, yaw: number) {
    const p: number[] = [], n: number[] = [], c: number[] = [], ix: number[] = [];
    /** Light of the lamp on a point that faces `N`, with what the walls throw back. */
    const light = (q: P, N: P, tint: P, gain = 1): P => { const d = [LAMP[0] - q[0], LAMP[1] - q[1], LAMP[2] - q[2]], r2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2, r = Math.sqrt(r2), cos = Math.max(0, (d[0] * N[0] + d[1] * N[1] + d[2] * N[2]) / r), corner = 1 - 0.4 * Math.exp(-Math.min(HALF - Math.abs(q[0]), TOP - q[1] || 9, DEEP - q[2] || 9) * 7), e = (0.1 + (0.26 * cos) / (0.32 + r2)) * corner * gain; return [Math.min(1, e * tint[0] * WARM[0]), Math.min(1, e * tint[1] * WARM[1]), Math.min(1, e * tint[2] * WARM[2])]; };
    const quad = (o: P, u: P, v: P, a: number, b: number, colour: (q: P) => P) => { const s = p.length / 3; for (let j = 0; j <= b; j++) for (let i = 0; i <= a; i++) { const q: P = [0, 1, 2].map((k) => o[k] + (u[k] * i) / a + (v[k] * j) / b) as P; p.push(...q); n.push(0, 0, -1); c.push(...colour(q)); } for (let j = 0; j < b; j++) for (let i = 0; i < a; i++) { const k = s + j * (a + 1) + i; ix.push(k, k + 1, k + a + 2, k, k + a + 2, k + a + 1); } };
    const wall: P = [0.86, 0.82, 0.74], white: P = [1, 0.97, 0.92], box = (x: number, y: number, z: number, w: number, h: number, d: number, tint: P) => { quad([x - w / 2, y, z], [w, 0, 0], [0, h, 0], 2, 2, (q) => light(q, [0, 0, -1], tint, 0.8)); quad([x - w / 2, y, z], [w, 0, 0], [0, 0, d], 2, 1, (q) => light(q, [0, -1, 0], tint, 0.5)); for (const s of [-1, 1]) quad([x + (s * w) / 2, y, z], [0, 0, d], [0, h, 0], 1, 2, (q) => light(q, [s, 0, 0], tint)); };
    quad([-HALF, TOP, WALL], [2 * HALF, 0, 0], [0, 0, DEEP - WALL], 26, 30, (q) => light(q, [0, -1, 0], white)); for (let i = 0; i < p.length / 3; i++) this.roof.push(i);
    quad([-HALF, LOW, DEEP], [2 * HALF, 0, 0], [0, TOP - LOW, 0], 14, 14, (q) => light(q, [0, 0, -1], wall)); for (const s of [-1, 1]) quad([s * HALF, LOW, WALL], [0, 0, DEEP - WALL], [0, TOP - LOW, 0], 16, 12, (q) => light(q, [-s, 0, 0], wall)); quad([-HALF, LOW, WALL], [2 * HALF, 0, 0], [0, 0, DEEP - WALL], 4, 4, (q) => light(q, [0, 1, 0], [0.35, 0.3, 0.25]));
    // a tall shelf in the corner, with boxes left on top of it, and the head of a door
    box(0.98, LOW, 3.75, 1.1, 2.3, 0.5, [0.5, 0.33, 0.2]); box(0.74, 0.72, 3.8, 0.42, 0.26, 0.36, [0.62, 0.46, 0.3]); box(1.2, 0.72, 3.86, 0.3, 0.17, 0.3, [0.28, 0.36, 0.42]); box(-0.72, LOW, DEEP - 0.05, 0.92, 2.14, 0.04, [0.42, 0.3, 0.2]);
    // the lamp: a wire, an enamel shade seen from underneath, the bulb
    const ring = (y: number, r: number, k: number, a = 18): P => [LAMP[0] + Math.cos((k / a) * 2 * Math.PI) * r, LAMP[1] + y, LAMP[2] + Math.sin((k / a) * 2 * Math.PI) * r], turn = (rows: [number, number, P][]) => { const s = p.length / 3, a = 18; for (const [y, r, col] of rows) for (let k = 0; k <= a; k++) { p.push(...ring(y, r, k)); n.push(0, -1, 0); c.push(...col); } for (let j = 0; j < rows.length - 1; j++) for (let k = 0; k < a; k++) { const q = s + j * (a + 1) + k; ix.push(q, q + 1, q + a + 2, q, q + a + 2, q + a + 1); } };
    turn([[TOP - LAMP[1], 0.006, [0.02, 0.015, 0.01]], [0.16, 0.006, [0.02, 0.015, 0.01]]]); turn([[0.17, 0.03, [0.05, 0.06, 0.05]], [0.12, 0.09, [0.06, 0.07, 0.06]], [-0.03, 0.235, [0.08, 0.085, 0.07]]]); turn([[-0.031, 0.232, [0.8, 0.5, 0.24]], [0.1, 0.09, [1, 0.72, 0.4]], [0.12, 0, [1, 0.75, 0.45]]]); turn([[-0.055, 0, [1, 0.95, 0.78]], [-0.04, 0.034, [1, 0.95, 0.78]], [0, 0.046, [1, 0.95, 0.78]], [0.06, 0.03, [1, 0.9, 0.7]]]);
    // the thickness of the wall takes the light, less and less towards the street. Sunset does the rest: here it ends in the colour of plaster in shade
    const edge = (gain: number) => (q: P): P => { const k = Math.max(0, q[2] / WALL) ** 1.6; return [(0.022 + 0.2 * k) * gain, (0.017 + 0.12 * k) * gain, (0.015 + 0.055 * k) * gain]; };
    quad([-W, H - 0.004, 0.17], [2 * W, 0, 0], [0, 0, WALL - 0.17], 4, 5, edge(1.5)); for (const s of [-1, 1]) quad([s * (W - 0.004), -H, 0.17], [0, 0, WALL - 0.17], [0, 2 * H, 0], 5, 6, edge(1.1)); quad([-W, -H + 0.004, 0.17], [2 * W, 0, 0], [0, 0, WALL - 0.17], 4, 5, edge(1.8));
    const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(p), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(n), 3)); g.setAttribute("color", new BufferAttribute(new Float32Array(c), 3)); g.setIndex(ix); arrange(g); g.computeBoundingSphere();
    this.at = g.getAttribute("color") as BufferAttribute; this.base = (this.at.array as Uint8Array).slice(); this.pos = new Float32Array(p); const m = (this.mesh = new Mesh(g, solid({ color: 0xffffff, lit: 0, shine: SHINE, specular: 0 }, "glimpse"))); m.name = "glimpse"; m.castShadow = m.receiveShadow = false; m.position.copy(where); m.rotation.y = yaw; m.updateMatrixWorld(true);
  }
  /** Somebody walks by under the lamp every quarter of a minute: big and soft on the ceiling. */
  update(dt: number) {
    this.t = (this.t + dt) % 15; const k = this.t / 4.2; if (k > 1) { if (!this.clean) { (this.at.array as Uint8Array).set(this.base); this.at.needsUpdate = true; this.clean = true; } return; }
    this.clean = false; const a = this.at.array as Uint8Array, x = -2.6 + k * 5.2, z = 2.9 - 0.5 * Math.sin(k * 3), fade = smooth(0, 0.15, k) * (1 - smooth(0.85, 1, k)); for (const i of this.roof) { const d = Math.hypot((this.pos[i * 3] - x) * 1.25, this.pos[i * 3 + 2] - z), s = 1 - 0.55 * fade * (1 - smooth(0.25, 1.15, d)); for (let j = 0; j < 3; j++) a[i * 4 + j] = this.base[i * 4 + j] * s; } this.at.needsUpdate = true;
  }
  dispose() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); (this.mesh.material as { dispose(): void }).dispose(); }
}
