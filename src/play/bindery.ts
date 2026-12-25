// Where the books of the flock are bound: covers, spines, paper, all painted on one sheet when the place is entered.
// No titles of real books and no marks of real publishers: lines, frames and shapes, as cloth and leather had before jackets.
import { CanvasTexture, LinearMipmapLinearFilter, SRGBColorSpace } from "three/webgpu";

export interface Patch { x0: number; y0: number; x1: number; y1: number }
const COLS = 4, ROWS = 4; export const COVERS = 14;
/** Two covers and the spine between them, as a book lies open face down. */
export const coverAt = (k: number): Patch => { const c = k % COLS, r = Math.floor(k / COLS), g = 0.004; return { x0: c / COLS + g, x1: (c + 1) / COLS - g, y0: 1 - (r + 1) / ROWS + g, y1: 1 - r / ROWS - g }; };
/** Two printed pages, and the side of a few hundred sheets seen from the edge. */
export const sheet = { page: coverAt(14), edge: coverAt(15) };

/** Cloth, leather, card: colour, then the second colour of what is printed or stamped on it. */
const BINDINGS: { kind: "cloth" | "leather" | "card" | "thesis"; base: string; ink: string; art: number }[] = [
  { kind: "leather", base: "#5a2a1c", ink: "#c99a4b", art: 0 }, { kind: "cloth", base: "#27443c", ink: "#d8bd7c", art: 1 }, { kind: "thesis", base: "#7c1d1f", ink: "#d9b562", art: 2 }, { kind: "card", base: "#e7dcc0", ink: "#b2432b", art: 3 },
  { kind: "cloth", base: "#28375c", ink: "#d9d2bd", art: 4 }, { kind: "leather", base: "#33231a", ink: "#b98a45", art: 5 }, { kind: "card", base: "#d5842c", ink: "#2b221b", art: 6 }, { kind: "thesis", base: "#1c2c4e", ink: "#d3b26a", art: 2 },
  { kind: "cloth", base: "#8d8262", ink: "#3b2f22", art: 1 }, { kind: "card", base: "#efe9da", ink: "#27465e", art: 7 }, { kind: "leather", base: "#6e4a25", ink: "#d2a759", art: 0 }, { kind: "cloth", base: "#6d3340", ink: "#dcc18d", art: 4 }, { kind: "card", base: "#5d8791", ink: "#f0e6cc", art: 6 }, { kind: "thesis", base: "#20201f", ink: "#c9a95e", art: 2 },
];
export const boundIn = (k: number) => BINDINGS[k % BINDINGS.length];
let seed = 5; const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

/** One binding, open and face down: back cover on the left, spine in the middle, front on the right. */
export function bind(x: CanvasRenderingContext2D, k: number, X: number, Y: number, W: number, H: number) {
  const b = boundIn(k), s = W * 0.052, cx = X + W / 2, w = W / 2 - s; x.save(); x.beginPath(); x.rect(X, Y, W, H); x.clip(); x.fillStyle = b.base; x.fillRect(X, Y, W, H);
  // the stuff it is made of
  if (b.kind === "leather") for (let i = 0; i < 1400; i++) { x.fillStyle = rnd() < 0.5 ? "rgb(0 0 0 / .07)" : "rgb(255 220 170 / .045)"; const r = rnd() * W * 0.012 + 0.6; x.beginPath(); x.ellipse(X + rnd() * W, Y + rnd() * H, r, r * (0.4 + rnd() * 0.6), rnd() * 3, 0, 7); x.fill(); }
  else if (b.kind !== "card") { x.globalAlpha = 0.1; for (let i = 0; i < H; i += 2) { x.fillStyle = rnd() < 0.5 ? "#000" : "#fff"; x.fillRect(X, Y + i, W, 0.8); } for (let i = 0; i < W; i += 2) { x.fillStyle = rnd() < 0.5 ? "#000" : "#fff"; x.fillRect(X + i, Y, 0.8, H); } x.globalAlpha = 1; }
  // light and hands have been here for years
  const g = x.createLinearGradient(cx - s * 1.6, 0, cx + s * 1.6, 0); g.addColorStop(0, "rgb(0 0 0 / 0)"); g.addColorStop(0.16, "rgb(0 0 0 / .5)"); g.addColorStop(0.3, "rgb(255 240 210 / .1)"); g.addColorStop(0.5, "rgb(255 240 210 / .2)"); g.addColorStop(0.7, "rgb(255 240 210 / .08)"); g.addColorStop(0.84, "rgb(0 0 0 / .5)"); g.addColorStop(1, "rgb(0 0 0 / 0)"); x.fillStyle = g; x.fillRect(cx - s * 1.6, Y, s * 3.2, H);
  for (let i = 0; i < 26; i++) { const e = rnd() * 4, u = rnd(); x.fillStyle = `rgb(${b.kind === "card" ? "90 66 40" : "236 214 172"} / ${0.05 + rnd() * 0.12})`; x.beginPath(); x.ellipse(X + (e < 1 ? 0 : e < 2 ? W : u * W), Y + (e < 2 ? u * H : e < 3 ? 0 : H), W * 0.03 * rnd() + 2, H * 0.02 * rnd() + 2, 0, 0, 7); x.fill(); }
  // what is stamped on it
  const front = cx + s, m = w * 0.13, l = (v: number) => { x.lineWidth = v * w; }; x.strokeStyle = x.fillStyle = b.ink; x.globalAlpha = 0.86; const rect = (d: number) => x.strokeRect(front + d, Y + d, w - d * 2, H - d * 2), mid = front + w / 2, my = Y + H / 2;
  if (b.art === 0) { l(0.018); rect(m * 0.7); l(0.008); rect(m * 1.05); x.beginPath(); for (let i = 0; i < 8; i++) { const a = (i / 8) * 6.283; x.moveTo(mid, my); x.ellipse(mid + Math.cos(a) * w * 0.12, my + Math.sin(a) * w * 0.12, w * 0.12, w * 0.04, a, 0, 6.3); } x.stroke(); }
  if (b.art === 1) { l(0.014); x.strokeRect(front + m, Y + m, w - m * 2, H * 0.2); x.fillRect(front + m * 1.7, Y + m + H * 0.07, w - m * 3.4, H * 0.014); x.fillRect(front + m * 2.4, Y + m + H * 0.11, w - m * 4.8, H * 0.01); x.beginPath(); x.arc(mid, Y + H * 0.84, w * 0.05, 0, 7); x.fill(); }
  if (b.art === 2) { for (const [d, y] of [[0.24, 0.16], [0.3, 0.2], [0.14, 0.42], [0.18, 0.47], [0.3, 0.52], [0.3, 0.86]]) x.fillRect(front + w * d, Y + H * y, w * (1 - 2 * d), H * 0.016); l(0.01); x.beginPath(); x.arc(mid, Y + H * 0.3, w * 0.09, 0, 7); x.stroke(); }
  if (b.art === 3) { x.fillRect(front, Y + H * 0.58, w, H * 0.42); x.beginPath(); x.arc(mid, Y + H * 0.58, w * 0.26, 0, 7); x.fill(); x.fillRect(front + m, Y + H * 0.12, w * 0.5, H * 0.03); x.fillRect(front + m, Y + H * 0.17, w * 0.34, H * 0.016); }
  if (b.art === 4) { l(0.012); for (let i = 0; i < 7; i++) { x.beginPath(); x.moveTo(front + m, Y + H * (0.24 + i * 0.085)); x.bezierCurveTo(front + w * 0.35, Y + H * (0.16 + i * 0.085), front + w * 0.65, Y + H * (0.32 + i * 0.085), front + w - m, Y + H * (0.24 + i * 0.085)); x.stroke(); } }
  if (b.art === 5) { l(0.02); rect(m * 0.6); for (const [a, c] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { x.beginPath(); x.arc(front + m * 0.6 + a * (w - m * 1.2), Y + m * 0.6 + c * (H - m * 1.2), m * 1.2, 0, 7); x.stroke(); } }
  if (b.art === 6) { for (let i = 0; i < 5; i++) x.fillRect(front + m + i * w * 0.155, Y + H * (0.72 - i * 0.09), w * 0.085, H * (0.16 + i * 0.09)); x.fillRect(front + m, Y + H * 0.1, w * 0.6, H * 0.028); }
  if (b.art === 7) { x.beginPath(); x.moveTo(front, Y + H); x.lineTo(front + w, Y + H * 0.36); x.lineTo(front + w, Y + H); x.fill(); x.fillRect(front + m, Y + H * 0.12, w * 0.44, H * 0.026); }
  // the spine: raised bands and a label with nothing on it that can be read
  if (b.kind === "leather") for (const y of [0.14, 0.32, 0.5, 0.68, 0.86]) { x.fillRect(cx - s * 0.62, Y + H * y, s * 1.24, H * 0.006); x.fillRect(cx - s * 0.62, Y + H * (y + 0.022), s * 1.24, H * 0.006); } else { x.fillRect(cx - s * 0.3, Y + H * 0.12, s * 0.6, H * 0.3); x.fillRect(cx - s * 0.3, Y + H * 0.84, s * 0.6, H * 0.03); }
  x.restore();
}
/** Paper that nobody has bleached, with lines too small to be read. */
function paper(x: CanvasRenderingContext2D, X: number, Y: number, W: number, H: number) {
  x.fillStyle = "#e9dfc6"; x.fillRect(X, Y, W, H); const w = W / 2;
  for (let k = 0; k < 2; k++) { const a = X + k * w + w * 0.13, b = w * 0.74; x.fillStyle = "rgb(58 46 36 / .5)"; for (let i = 0; i < 25; i++) { const y = Y + H * (0.1 + i * 0.032), end = i % 7 === 6 ? 0.4 + rnd() * 0.4 : 1; let c = a; while (c < a + b * end) { const l = Math.min(w * (0.02 + rnd() * 0.07), a + b * end - c); x.fillRect(c, y, l, H * 0.011); c += l + w * 0.014; } } }
  const g = x.createLinearGradient(X + W * 0.42, 0, X + W * 0.58, 0); g.addColorStop(0, "rgb(70 48 26 / 0)"); g.addColorStop(0.5, "rgb(60 40 22 / .6)"); g.addColorStop(1, "rgb(70 48 26 / 0)"); x.fillStyle = g; x.fillRect(X, Y, W, H);
}
/** The same paper from the side. Thumbs have been at the middle of it. */
function edges(x: CanvasRenderingContext2D, X: number, Y: number, W: number, H: number) {
  x.fillStyle = "#cdbf9f"; x.fillRect(X, Y, W, H); for (let y = 0; y < H; y += H / 90) { x.fillStyle = rnd() < 0.5 ? `rgb(92 72 46 / ${0.12 + rnd() * 0.3})` : `rgb(244 234 208 / ${0.1 + rnd() * 0.35})`; x.fillRect(X, Y + y, W, H / 130); }
}
let made: CanvasTexture | null = null;
/** `size`: pixels of the whole sheet. Whoever holds one of them close wants to see the cloth. */
export function bindings(size = 1024): CanvasTexture {
  if (made) return made; const c = document.createElement("canvas"), x = c.getContext("2d")!; c.width = c.height = size; const w = size / COLS, h = size / ROWS;
  for (let k = 0; k < COVERS; k++) bind(x, k, (k % COLS) * w, Math.floor(k / COLS) * h, w, h); paper(x, 2 * w, 3 * h, w, h); edges(x, 3 * w, 3 * h, w, h);
  const t = (made = new CanvasTexture(c)); t.colorSpace = SRGBColorSpace; t.anisotropy = 8; t.minFilter = LinearMipmapLinearFilter; t.userData.shared = true; return t;
}
