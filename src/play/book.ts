// The book that answers. It leaves the flock flapping like the others, glides down, and opens in front of whoever asked:
// boards, headbands, two blocks of real pages that bend into the gutter, leaves still turning when it arrives.
import { BufferAttribute, BufferGeometry, CanvasTexture, Group, Matrix4, Mesh, Quaternion, SRGBColorSpace, Vector3 } from "three/webgpu";
import { arrange, solid, type Soft } from "../core/matter.ts";
import { clamp, lerp, smooth } from "../core/math.ts";
import { FACTS, type Fact } from "../words.ts";
import { bindings, boundIn, coverAt } from "./bindery.ts";
import { wrapText } from "./kit.ts";

/** Metres: one page, the block of paper on one side, how far the boards stick out. */
export const PAGE = { w: 0.215, h: 0.29 }; const BLOCK = 0.017, EDGE = 0.005, BOARD = 0.0032, BENDS = 15, LEAVES = 4;
/** The sheet: two pages side by side above, a strip for everything else below. */
const PW = 1024, PH = Math.round((PW * PAGE.h) / PAGE.w), STRIP = 512, SW = PW * 2, SH = PH + STRIP;
/** Where the strip has a page of small print, for the leaves that are only passing by: left, top, width, height. */
const SMALL = [900, PH + 4, 372, 504] as const;
const SERIF = "'Iowan Old Style', 'Palatino Linotype', Palatino, 'Book Antiqua', Georgia, serif", INK = "#2a211a", RED = "#8e2f22";
const roman = (n: number) => { let s = ""; for (const [v, r] of [[10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]] as const) while (n >= v) { s += r; n -= v; } return s; };

/** Both pages of an answer, set the way a printer would. */
export function print(f: Fact, scale: number): CanvasTexture {
  const c = document.createElement("canvas"), x = c.getContext("2d")!; c.width = SW * scale; c.height = SH * scale; x.scale(scale, scale); let s = f.title.length * 7919 + 11; const rnd = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  x.fillStyle = "#ece2cb"; x.fillRect(0, 0, SW, SH);
  for (let i = 0; i < 900; i++) { x.strokeStyle = `rgb(${rnd() < 0.5 ? "120 92 58" : "255 250 236"} / ${0.04 + rnd() * 0.07})`; x.lineWidth = 0.8 + rnd(); const a = rnd() * 6.3, X = rnd() * SW, Y = rnd() * PH, l = 6 + rnd() * 22; x.beginPath(); x.moveTo(X, Y); x.quadraticCurveTo(X + Math.cos(a) * l * 0.5 + rnd() * 6, Y + Math.sin(a) * l * 0.5, X + Math.cos(a) * l, Y + Math.sin(a) * l); x.stroke(); }
  for (const [X, w] of [[0, 1], [SW, -1]] as const) { const g = x.createLinearGradient(X, 0, X + w * 210, 0); g.addColorStop(0, "rgb(142 104 58 / .34)"); g.addColorStop(1, "rgb(142 104 58 / 0)"); x.fillStyle = g; x.fillRect(Math.min(X, X + w * 210), 0, 210, PH); } for (const [Y, w] of [[0, 1], [PH, -1]] as const) { const g = x.createLinearGradient(0, Y, 0, Y + w * 130); g.addColorStop(0, "rgb(142 104 58 / .26)"); g.addColorStop(1, "rgb(142 104 58 / 0)"); x.fillStyle = g; x.fillRect(0, Math.min(Y, Y + w * 130), SW, 130); }
  for (let i = 0; i < 9; i++) { const X = rnd() * SW, Y = rnd() * PH, r = 3 + rnd() * 10, g = x.createRadialGradient(X, Y, 0, X, Y, r); g.addColorStop(0, "rgb(134 90 44 / .22)"); g.addColorStop(1, "rgb(134 90 44 / 0)"); x.fillStyle = g; x.fillRect(X - r, Y - r, r * 2, r * 2); }
  const n = FACTS.indexOf(f) + 1, folio = 8 + n * 6, rule = (a: number, b: number, y: number, w: number, c = INK) => { x.fillStyle = c; x.fillRect(a, y, b - a, w); }, font = (px: number, o = "") => { x.font = `${o} ${px}px ${SERIF}`; }, spaced = (v: string) => { (x as any).letterSpacing = v; };
  x.textBaseline = "alphabetic"; x.fillStyle = INK;
  // left: the title, alone, with air around it
  const L0 = 120, L1 = PW - 128, lm = (L0 + L1) / 2; font(33); x.textAlign = "left"; x.fillText(String(folio), L0, 118); x.textAlign = "right"; font(28, "italic"); x.fillText("Minerva", L1, 118); rule(L0, L1, 140, 2);
  x.textAlign = "center"; font(46); spaced("6px"); x.fillStyle = RED; x.fillText(roman(n), lm + 3, 420); spaced("0px"); x.fillStyle = INK; let size = 124; const fit = () => { font(size, "600"); return wrapText(x, f.title, L1 - L0); }; let t = fit(); while (size > 60 && (t.length > 3 || t.some((l) => x.measureText(l).width > L1 - L0))) { size -= 4; t = fit(); }
  let y = 540 + size * 0.5; for (const l of t) { x.fillText(l, lm, y); y += size * 1.08; } y += 6; rule(lm - 130, lm + 130, y - size * 0.5, 5); rule(lm - 130, lm + 130, y - size * 0.5 + 11, 1.6); owl(x, lm, PH - 250, 74);
  // right: the sentence, and where it comes from
  const R0 = PW + 132, R1 = SW - 116; x.textAlign = "right"; x.fillStyle = INK; font(33); x.fillText(String(folio + 1), R1, 118); x.textAlign = "left"; font(30, "small-caps"); spaced("2px"); x.fillText(f.title, R0, 118); spaced("0px"); rule(R0, R1, 140, 2);
  const said = f.text.replace(/'/g, "\u2019"), cap = /^(?:[A-Z]|\d\d?(?!\d))/.exec(said)?.[0] ?? "", rest = said.slice(cap.length), top = 236, room = PH - top - 330;
  let px = 92, lines: { text: string; x: number }[] = []; for (; px > 40; px -= 2) { font(px); lines = set(x, rest, R0, R1, cap, px); if (lines.length * px * 1.3 < room && lines.every((l) => l.x + x.measureText(l.text).width <= R1)) break; }
  if (cap) { font(px * DROP, "500"); x.fillStyle = RED; x.fillText(cap, R0 - px * 0.1, top + px * 3.56); x.fillStyle = INK; } font(px); lines.forEach((l, i) => x.fillText(l.text, l.x, top + px * 0.98 + i * px * 1.3 - px * 0.02)); y = top + lines.length * px * 1.3 + (cap ? Math.max(0, 3 - lines.length) * px * 1.3 : 0) + 46;
  rule(R0, R0 + 150, y, 2.4); let q = 50; do { font((q -= 1), "italic"); } while (q > 30 && x.measureText(f.source).width > R1 - R0); wrapText(x, f.source, R1 - R0).forEach((l, i) => x.fillText(l, R0, y + 66 + i * 58));
  // the gutter swallows light
  const g = x.createLinearGradient(PW - 150, 0, PW + 150, 0); g.addColorStop(0, "rgb(70 46 24 / 0)"); g.addColorStop(0.36, "rgb(70 46 24 / .16)"); g.addColorStop(0.5, "rgb(44 28 14 / .78)"); g.addColorStop(0.64, "rgb(70 46 24 / .16)"); g.addColorStop(1, "rgb(70 46 24 / 0)"); x.fillStyle = g; x.fillRect(PW - 150, 0, 300, PH);
  // the lamps are in the water, down on her side: a page this near to them is never as bright at the far corner
  const near = x.createRadialGradient(SW * 0.86, PH * 1.05, PH * 0.15, SW * 0.86, PH * 1.05, SW * 1.02); near.addColorStop(0, "rgb(255 226 170 / .2)"); near.addColorStop(0.3, "rgb(255 226 170 / 0)"); near.addColorStop(0.42, "rgb(38 34 52 / 0)"); near.addColorStop(1, "rgb(38 34 52 / .42)"); x.fillStyle = near; x.fillRect(0, 0, SW, PH);
  // the strip: edges of many sheets, headband, a page full of lines too small to read
  for (let i = 0; i < 512; i += 3) { x.fillStyle = `rgb(${rnd() < 0.5 ? "120 96 66" : "236 224 196"} / ${0.25 + rnd() * 0.4})`; x.fillRect(i, PH, 1.6, STRIP); } for (let i = 0; i < 256; i += 16) { x.fillStyle = i % 32 ? "#e8dcc0" : RED; x.fillRect(512 + i, PH, 16, STRIP); }
  { const [X, Y, W, H] = SMALL; for (let i = 0; i < 27; i++) { const y = Y + H * (0.1 + i * 0.031), end = i % 8 === 7 ? 0.35 + rnd() * 0.4 : 1; x.fillStyle = "rgb(42 33 26 / .62)"; let c = X + W * 0.14; const stop = X + W * (0.14 + 0.72 * end); while (c < stop) { const l = Math.min(7 + rnd() * 26, stop - c); x.fillRect(c, y, l, 4.2); c += l + 5; } } }
  const tx = new CanvasTexture(c); tx.colorSpace = SRGBColorSpace; tx.anisotropy = 8; return tx;
}
/** A capital that stands on the third line and reaches the top of the first. */
const DROP = 4.7;
function set(x: CanvasRenderingContext2D, text: string, a: number, b: number, cap: string, px: number) {
  const own = x.font; x.font = own.replace(/^\s*[\d.]+px/, `500 ${px * DROP}px`); const w = cap ? x.measureText(cap).width + px * 0.2 : 0; x.font = own; const out: { text: string; x: number }[] = []; let line = ""; const words = text.replace(/^\s/, "").split(/\s+/), from = () => a + (out.length < 3 ? w : 0);
  for (const k of words) { const t = line ? `${line} ${k}` : k; if (line && x.measureText(t).width > b - from()) { out.push({ text: line, x: from() }); line = k; } else line = t; } out.push({ text: line, x: from() }); return out;
}
/** Her owl, in a few strokes of the pen. */
function owl(x: CanvasRenderingContext2D, X: number, Y: number, r: number) {
  x.save(); x.translate(X, Y); x.strokeStyle = x.fillStyle = INK; x.lineWidth = 4; x.lineCap = "round"; const p = (f: () => void, fill = false) => { x.beginPath(); f(); fill ? x.fill() : x.stroke(); };
  p(() => { x.moveTo(-r * 0.62, -r * 0.98); x.quadraticCurveTo(-r * 0.3, -r * 0.7, 0, -r * 0.72); x.quadraticCurveTo(r * 0.3, -r * 0.7, r * 0.62, -r * 0.98); x.bezierCurveTo(r * 0.86, -r * 0.3, r * 0.78, r * 0.75, 0, r * 1.08); x.bezierCurveTo(-r * 0.78, r * 0.75, -r * 0.86, -r * 0.3, -r * 0.62, -r * 0.98); });
  for (const s of [-1, 1]) { p(() => x.arc(s * r * 0.3, -r * 0.42, r * 0.23, 0, 7)); p(() => x.arc(s * r * 0.3, -r * 0.42, r * 0.1, 0, 7), true); p(() => { x.moveTo(s * r * 0.66, -r * 0.05); x.bezierCurveTo(s * r * 0.36, r * 0.1, s * r * 0.3, r * 0.6, s * r * 0.12, r * 0.98); }); p(() => { x.moveTo(s * r * 0.2, r * 1.06); x.lineTo(s * r * 0.2, r * 1.24); }); }
  p(() => { x.moveTo(-r * 0.07, -r * 0.3); x.lineTo(r * 0.07, -r * 0.3); x.lineTo(0, -r * 0.1); }, true); for (let j = 0; j < 4; j++) for (let i = -1; i <= 1; i++) p(() => x.arc(i * r * 0.17 + (j % 2 ? r * 0.08 : 0), r * (0.08 + j * 0.17), r * 0.06, 0.3, 2.84)); p(() => { x.moveTo(-r * 0.9, r * 1.26); x.quadraticCurveTo(0, r * 1.16, r * 0.9, r * 1.26); }); x.restore();
}

/** Points and triangles, written again while the book moves. */
class Sheet {
  readonly geo = new BufferGeometry(); private p: number[] = []; private n: number[] = []; private u: number[] = []; private i: number[] = []; private at = 0; private live = false; private P!: Float32Array; private N!: Int16Array;
  begin() { this.at = 0; }
  dot(x: number, y: number, z: number, nx: number, ny: number, nz: number, u = 0, v = 0) { const k = this.at++; if (this.live) { this.P[k * 3] = x; this.P[k * 3 + 1] = y; this.P[k * 3 + 2] = z; this.N[k * 4] = nx * 32767; this.N[k * 4 + 1] = ny * 32767; this.N[k * 4 + 2] = nz * 32767; } else { this.p.push(x, y, z); this.n.push(nx, ny, nz); this.u.push(u, v); } return k; }
  quad(a: number, b: number, c: number, d: number) { if (!this.live) this.i.push(a, b, c, c, b, d); }
  end() {
    const g = this.geo; if (!this.live) { g.setAttribute("position", new BufferAttribute(new Float32Array(this.p), 3)); g.setAttribute("normal", new BufferAttribute(new Float32Array(this.n), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(this.u), 2)); g.setIndex(this.i); arrange(g); this.P = g.attributes.position.array as Float32Array; this.N = g.attributes.normal.array as Int16Array; this.live = true; g.computeBoundingSphere(); g.boundingSphere!.radius = 0.4; return; }
    g.attributes.position.needsUpdate = true; g.attributes.normal.needsUpdate = true;
  }
}
const V = (y: number) => 1 - y / SH;

export class Book {
  readonly root = new Group(); private paper = new Sheet(); private boards = new Sheet(); private map: CanvasTexture; readonly fact: Fact; private done = false;
  constructor(f: Fact, readonly kind: number, soft: Soft, scale: number) {
    this.fact = f; this.map = print(f, scale); this.shape(0, 0.02); const make = (g: BufferGeometry, m: ReturnType<typeof solid>) => { const o = new Mesh(g, m); o.receiveShadow = true; o.castShadow = false; o.userData.soft = soft; o.frustumCulled = false; this.root.add(o); return o; };
    make(this.paper.geo, solid({ map: this.map, rough: 0.92, specular: 0.35, shine: 0.4 }, "paper")).userData.pick = this; make(this.boards.geo, solid({ map: bindings(), rough: boundIn(kind).kind === "leather" ? 0.45 : 0.8, specular: 0.8 }, "binding")); this.root.userData.pick = this;
  }
  dispose() { this.root.removeFromParent(); this.map.dispose(); this.root.traverse((o) => { const m = o as Mesh; if (m.isMesh) { m.geometry.dispose(); (m.material as any).dispose(); } }); }

  /** `fold`: radians each half rises towards the reader. `turn`: 0 the leaves are all on the right, 1 they have all fallen. */
  shape(fold: number, turn: number) {
    if (this.done && fold === 0 && turn >= 1) return; this.done = fold === 0 && turn >= 1; const { w, h } = PAGE, H = h / 2, A = this.paper, B = this.boards, c = coverAt(this.kind); A.begin(); B.begin();
    const c0 = Math.cos(fold), s0 = Math.sin(fold);
    for (const side of [-1, 1]) {
      const put = (o: Sheet, x: number, y: number, z: number, nx: number, nz: number, u: number, v: number) => o.dot((x * c0 - z * s0) * side, y, x * s0 + z * c0, (nx * c0 - nz * s0) * side, 0, nx * s0 + nz * c0, u, v), flat = (k: number) => (side > 0 ? k : 1 - k);
      // the top page: deep in the gutter, a swell, then a slow fall to the edge
      const line: [number, number][] = []; let len = 0; for (let i = 0; i < BENDS; i++) { const u = (i / (BENDS - 1)) ** 1.5, x = 0.0012 + u * w * 0.985, z = 0.002 + (BLOCK + 0.0055) * (1 - Math.exp(-u * 13)) - 0.0065 * u ** 1.6 - 0.002 * u; if (i) len += Math.hypot(x - line[i - 1][0], z - line[i - 1][1]); line.push([x, z]); }
      let run = 0; const rows: number[][] = []; for (let i = 0; i < BENDS; i++) {
        const [x, z] = line[i]; if (i) run += Math.hypot(x - line[i - 1][0], z - line[i - 1][1]); const a = line[Math.max(0, i - 1)], b = line[Math.min(BENDS - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / l, nz = (b[0] - a[0]) / l, U = side > 0 ? 0.5 + (run / len) * 0.4995 : 0.5 - (run / len) * 0.4995;
        rows.push([put(A, x, -H, z, nx, nz, U, V(PH - 1)), put(A, x, H, z, nx, nz, U, V(1))]); if (i) side > 0 ? A.quad(rows[i - 1][0], rows[i][0], rows[i - 1][1], rows[i][1]) : A.quad(rows[i][0], rows[i - 1][0], rows[i][1], rows[i - 1][1]);
      }
      // until the last leaf has landed the title is on its back, and what lies on the left is one more page of small print
      if (side < 0) { const q = turn < 1 ? 1 : 0, was: number[] = []; line.forEach(([x, z], i) => { const u = i / (BENDS - 1), U = (SMALL[0] + (1 - u) * SMALL[2]) / SW, r = [put(A, x * q, -H * q, (z + 0.0003) * q, 0, 1, U, V(SMALL[1] + SMALL[3])), put(A, x * q, H * q, (z + 0.0003) * q, 0, 1, U, V(SMALL[1]))]; if (i) A.quad(r[0], was[0], r[1], was[1]); was[0] = r[0]; was[1] = r[1]; }); }
      // the three edges of the block, made of many sheets
      const e = (k: number) => (4 + k * 480) / SW, f0 = line[BENDS - 1], a0 = [put(A, f0[0], -H, f0[1], 1, 0, e(0), V(PH + 4)), put(A, f0[0], H, f0[1], 1, 0, e(0), V(SH - 4)), put(A, f0[0] - 0.002, -H, 0.0004, 1, 0, e(0.3), V(PH + 4)), put(A, f0[0] - 0.002, H, 0.0004, 1, 0, e(0.3), V(SH - 4))]; A.quad(a0[0], a0[2], a0[1], a0[3]);
      for (const y of [-H, H]) for (let i = 0; i < BENDS - 1; i += 2) { const [x1, z1] = line[i], [x2, z2] = line[Math.min(BENDS - 1, i + 2)], q = [x1, z1, x2, z2], d = (x: number, z: number, v: number) => A.dot((x * c0 - z * s0) * side, y, x * s0 + z * c0, 0, Math.sign(y), 0, e(z / (BLOCK * 3.2)), v), k = [d(q[0], q[1], V(PH + 4)), d(q[2], q[3], V(PH + 40)), d(q[0], 0.0004, V(PH + 4)), d(q[2], 0.0004, V(PH + 40))]; A.quad(k[0], k[1], k[2], k[3]); }
      // headband
      for (const y of [-H, H]) { const b = [0, 1].flatMap((i) => [put(A, i * 0.011, y * 1.003, 0.0035 + i * 0.004, 0, 1, (516 + i * 100) / SW, V(PH + 8)), put(A, i * 0.011, y * 0.985, 0.0062 + i * 0.006, 0, 1, (516 + i * 100) / SW, V(SH - 8))]); A.quad(b[0], b[1], b[2], b[3]); }
      // board: outside, inside, and its thickness
      const X = w + EDGE, Y = H + EDGE, U = (k: number) => lerp(c.x0, c.x1, 0.5 - side * (0.03 + 0.47 * k)), W = (k: number) => lerp(c.y0, c.y1, k), o = [put(B, 0.004, -Y, -BOARD, 0, -1, U(0), W(0)), put(B, 0.004, Y, -BOARD, 0, -1, U(0), W(1)), put(B, X, -Y, -BOARD, 0, -1, U(1), W(0)), put(B, X, Y, -BOARD, 0, -1, U(1), W(1))]; B.quad(o[0], o[1], o[2], o[3]);
      const n = [put(B, 0.004, -Y, 0, 0, 1, U(0.02), W(0.02)), put(B, 0.004, Y, 0, 0, 1, U(0.02), W(0.98)), put(B, X, -Y, 0, 0, 1, U(0.97), W(0.02)), put(B, X, Y, 0, 0, 1, U(0.97), W(0.98))]; B.quad(n[0], n[2], n[1], n[3]); void flat;
      const rim = (x1: number, y1: number, x2: number, y2: number, nx: number, ny: number) => { const d = (x: number, y: number, z: number, v: number) => B.dot((x * c0 - z * s0) * side, y, x * s0 + z * c0, nx * c0 * side, ny, nx * s0, U(0.96), W(v)), k = [d(x1, y1, 0, 0.1), d(x2, y2, 0, 0.9), d(x1, y1, -BOARD, 0.1), d(x2, y2, -BOARD, 0.9)]; B.quad(k[0], k[1], k[2], k[3]); }; rim(X, -Y, X, Y, 1, 0); rim(0, Y, X, Y, 0, 1); rim(0, -Y, X, -Y, 0, -1);
    }
    // the spine, seen from behind
    const X = 0.0045 * c0 + BOARD * s0 * 0.5, Z = -BOARD * 1.15, y = H + EDGE, s = [B.dot(-X, -y, Z, 0, 0, -1, lerp(c.x0, c.x1, 0.53), c.y0), B.dot(-X, y, Z, 0, 0, -1, lerp(c.x0, c.x1, 0.53), c.y1), B.dot(X, -y, Z, 0, 0, -1, lerp(c.x0, c.x1, 0.47), c.y0), B.dot(X, y, Z, 0, 0, -1, lerp(c.x0, c.x1, 0.47), c.y1)]; B.quad(s[0], s[1], s[2], s[3]);
    // leaves on their way from right to left. The last one lands with the title on its back
    for (let l = 0; l < LEAVES; l++) {
      const k = clamp(turn * (1 + (LEAVES - 1) * 0.42) - l * 0.42, 0, 1), a = smooth(0, 1, k) * Math.PI, hide = k <= 0 || k >= 1, lag = Math.sin(a) * 1.1, N = 7; let x = 0.001, z = 0.009; const row: number[][] = [], back: number[][] = [];
      for (let i = 0; i < N; i++) {
        const u = i / (N - 1), t = a - lag * (u * u - 0.25) * 0.85, dx = Math.cos(t), dz = Math.sin(t); if (i) { x += (dx * w * 0.97) / (N - 1); z += (Math.max(dz, z < 0.012 ? 0 : -1) * w * 0.97) / (N - 1); } const q = hide ? 0 : 1, last = l === LEAVES - 1, uf = (SMALL[0] + u * SMALL[2]) / SW, ub = last ? 0.5 - u * 0.499 : (SMALL[0] + SMALL[2] - u * SMALL[2]) / SW, v0 = V(SMALL[1] + SMALL[3]), v1 = V(SMALL[1]), w0 = last ? V(PH - 1) : v0, w1 = last ? V(1) : v1;
        // two faces, each a hair on its own side of the sheet: with the back always underneath, a leaf past the middle showed its front from behind, words in the mirror and all
        const px = x * q, pz = (z + Math.abs(x) * s0) * q, ex = -dz * 0.0005 * q, ez = dx * 0.0005 * q; row.push([A.dot(px + ex, -H * q, pz + ez, -dz, 0, dx, uf, v0), A.dot(px + ex, H * q, pz + ez, -dz, 0, dx, uf, v1)]); back.push([A.dot(px - ex, -H * q, pz - ez, dz, 0, -dx, ub, w0), A.dot(px - ex, H * q, pz - ez, dz, 0, -dx, ub, w1)]);
        if (i) { A.quad(row[i - 1][0], row[i][0], row[i - 1][1], row[i][1]); A.quad(back[i][0], back[i - 1][0], back[i][1], back[i - 1][1]); }
      }
    }
    A.end(); B.end();
  }
}

/** Where a book is going, and how it gets there: a dive that flattens out, then a slow turn to face the reader. */
export class Flight {
  /** Its place in the flock. */
  seat = 0; t = 0; private a = new Vector3(); private va = new Vector3(); readonly to = new Vector3(); readonly face = new Quaternion(); size = 1; private q0 = new Quaternion(); private p1 = new Vector3(); private p2 = new Vector3(); private f = new Vector3(); private x = new Vector3(); private y = new Vector3(); private q1 = new Quaternion(); private now = new Vector3(); private was = 1; home = false; private leave: { v: Vector3; t: number } | null = null;
  constructor(readonly book: Book, from: Vector3, v: Vector3, public wait: number, readonly dur = 2.6) { this.a.copy(from); this.va.copy(v); this.now.copy(from); book.root.position.copy(from); }
  /** Where it should be moves when another book is called to the front: it follows without hurry. */
  lead(dt: number) { const k = this.home ? 1 - Math.exp(-5 * dt) : 1; this.to.lerp(this.goal, k); this.face.slerp(this.look, k); this.size += (this.big - this.size) * k; }
  readonly goal = new Vector3(); readonly look = new Quaternion(); big = 1;
  get away() { return this.leave !== null; }
  /** Back up to the others. */
  go() { if (!this.leave) { this.leave = { v: new Vector3(0, 1.2, 1), t: 0 }; this.q0.copy(this.book.root.quaternion); } }
  /** True when it has gone too far to be a thing of ours. */
  update(dt: number, clock: number, i: number, roost: Vector3): boolean {
    const b = this.book, r = b.root; if (this.leave) {
      const L = this.leave; L.t += dt; const k = smooth(0, 0.7, L.t); this.f.copy(roost).sub(r.position).normalize().multiplyScalar(9); L.v.lerp(this.f, 1 - Math.exp(-1.7 * dt)); r.position.addScaledVector(L.v, dt * k); this.aim(L.v, this.q1); r.quaternion.copy(this.q0).slerp(this.q1, smooth(0.05, 0.8, L.t)); r.scale.setScalar(lerp(this.was, 1.25, smooth(0, 1.2, L.t))); b.shape(k * (0.4 + Math.sin(L.t * 9) * 0.2), 1); return r.position.distanceTo(roost) < 3.5 || L.t > 3.2;
    }
    this.t += dt; const T = clamp((this.t - this.wait) / this.dur, 0, 1), k = T * T * (3 - 2 * T) * 0.35 + (1 - (1 - T) ** 2.4) * 0.65, near = this.p2.copy(this.to).add(this.x.set(0, 0.35, 1.5).applyQuaternion(UPRIGHT)); this.p1.copy(this.a).addScaledVector(this.va, 0.55);
    if (this.t < this.wait) this.now.addScaledVector(this.va, dt); else { const j = 1 - k; this.now.set(0, 0, 0).addScaledVector(this.a, j * j * j).addScaledVector(this.p1, 3 * j * j * k).addScaledVector(near, 3 * j * k * k).addScaledVector(this.to, k * k * k); }
    if (this.t < this.wait) this.a.copy(this.now); this.f.copy(this.now).sub(r.position); const hover = smooth(0.8, 1, T); if (this.f.lengthSq() > 1e-8) { this.aim(this.f, this.q1); } r.position.copy(this.now); r.position.y += Math.sin(clock * 1.15 + i * 1.9) * 0.0028 * hover;
    const turn = smooth(0.5, 0.92, T); r.quaternion.copy(this.q1).slerp(this.face, turn); this.q1.setFromAxisAngle(AX, Math.sin(clock * 0.8 + i) * 0.005 * hover); r.quaternion.multiply(this.q1); this.was = lerp(1.3, this.size, smooth(0.25, 0.95, T)); r.scale.setScalar(this.was);
    const flap = smooth(0.62, 0.3, T), cup = (0.4 + Math.sin(this.t * 9) * 0.2) * flap + Math.sin(clock * 1.7 + i) * 0.008 * hover + (1 - flap) * 0.75 * smooth(0.8, 0.5, T);
    // it is open before it stands: a leaf that still turns under the words leaves a ghost behind them
    b.shape(Math.abs(cup) < 0.0005 ? 0 : cup, smooth(0.42, 0.84, T)); this.home = T >= 1; return false;
  }
  /** Flying like the others: spine along the way, pages to the sky. */
  private aim(v: Vector3, q: Quaternion) { const f = this.y.copy(v).normalize(), z = new Vector3(0, 1, 0).addScaledVector(f, -f.y).normalize(), x = this.x.crossVectors(f, z).normalize(); BASIS.makeBasis(x, f, z); q.setFromRotationMatrix(BASIS); }
}
const BASIS = new Matrix4(), UPRIGHT = new Quaternion(), AX = new Vector3(0.3, 1, 0).normalize();
