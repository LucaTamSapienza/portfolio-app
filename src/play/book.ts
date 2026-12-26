// The book that answers. It leaves the flock flapping like the others, glides down, and opens in front of whoever asked:
// boards, headbands, two blocks of real pages that bend into the gutter, leaves still turning when it arrives. On the way down it is open
// at some other page: the answer is under the last leaf that turns, and its title on the back of it. It has bones, like the flock, so that the picture rebuilt over time knows where every page was.
import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  Color,
  Group,
  Matrix4,
  Quaternion,
  DynamicDrawUsage,
  Mesh,
  PlaneGeometry,
  SRGBColorSpace,
  SkinnedMesh,
  Vector3,
  type Object3D,
} from "three/webgpu";
import { arrange, clear, solid, type Look, type Soft } from "../core/matter.ts";
import { clamp, lerp, smooth } from "../core/math.ts";
import { FACTS, type Fact } from "../words.ts";
import { boundIn, casing, LABEL_AT } from "./bindery.ts";
import { Wings } from "./flock.ts";
import { wrapText } from "./kit.ts";

/** Metres: one page, the block of paper on one side, how far the boards stick out. */
export const PAGE = { w: 0.215, h: 0.29 };
const BLOCK = 0.0205,
  EDGE = 0.0085,
  BOARD = 0.0032,
  BENDS = 15,
  LEAVES = 4,
  /** The leaf that carries the title on its back. */ TITLE = LEAVES - 2;
/** The sheet: two pages side by side above, a strip for everything else below. */
const PW = 1024,
  PH = Math.round((PW * PAGE.h) / PAGE.w),
  STRIP = 512,
  SW = PW * 2,
  SH = PH + STRIP;
/** Where the strip has the label that is stuck on the cover: left, top, width, height. */
const LABEL = [900, PH + 16, 720, 480] as const;
/** And where it has two pages of another chapter, that nobody will read: a left one and a right one, each with its own words. Left, top, width, height. */
const OTHER = [1650, PH + 10, 372, 492] as const,
  VERSO = [190, PH + 10, 372, 492] as const,
  /** Edges of many sheets, and the threads of the headband. */ EDGES = 176,
  BAND = 776;
const SERIF = "'Iowan Old Style', 'Palatino Linotype', Palatino, 'Book Antiqua', Georgia, serif",
  INK = "#2a211a",
  RED = "#8e2f22";
/** What the other pages say. Every book of a university library ends up quoting it. */
const CAESAR =
  "Gallia est omnis divisa in partes tres, quarum unam incolunt Belgae, aliam Aquitani, tertiam qui ipsorum lingua Celtae, nostra Galli appellantur. Hi omnes lingua, institutis, legibus inter se differunt. Gallos ab Aquitanis Garumna flumen, a Belgis Matrona et Sequana dividit. Horum omnium fortissimi sunt Belgae, propterea quod a cultu atque humanitate provinciae longissime absunt.";
const roman = (n: number) => {
  let s = "";
  for (const [v, r] of [
    [10, "X"],
    [9, "IX"],
    [5, "V"],
    [4, "IV"],
    [1, "I"],
  ] as const)
    while (n >= v) {
      s += r;
      n -= v;
    }
  return s;
};

/** The visitor has no text: from three metres nobody could read it. Two engravings, a sprig of olive and the owl of the shield behind her (tools/blender/minerva/owl.py). She sleeps; when the leaf turns she has seen you. */
function engraving(x: CanvasRenderingContext2D, X: number, Y: number, w: number, h: number, what: "owl" | "olive", awake: boolean) {
  const k = Math.min(w / 0.86, h / 1.18) * 0.8;
  x.save();
  x.beginPath();
  x.rect(X, Y, w, h);
  x.clip();
  x.strokeStyle = INK;
  x.lineWidth = k * 0.007;
  x.strokeRect(X + w * 0.085, Y + h * 0.065, w * 0.83, h * 0.87);
  x.lineWidth = k * 0.003;
  x.strokeRect(X + w * 0.105, Y + h * 0.08, w * 0.79, h * 0.84);
  x.translate(X + w / 2, Y + h * 0.5);
  x.scale(k, -k);
  x.translate(0, -0.5);
  x.fillStyle = x.strokeStyle = INK;
  x.lineCap = x.lineJoin = "round";
  const line = (px: number, ...p: number[][]) => {
    x.lineWidth = px;
    x.beginPath();
    p.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b)));
    x.stroke();
  };
  const leaf = (ax: number, ay: number, bx: number, by: number, wide: number) => {
    const l = Math.hypot(bx - ax, by - ay),
      nx = (-(by - ay) / l) * wide,
      ny = ((bx - ax) / l) * wide,
      mx = (ax + bx) / 2,
      my = (ay + by) / 2;
    x.beginPath();
    x.moveTo(ax, ay);
    x.quadraticCurveTo(mx + nx * 2, my + ny * 2, bx, by);
    x.quadraticCurveTo(mx - nx * 2, my - ny * 2, ax, ay);
    x.fill();
    x.strokeStyle = "#ece2cb";
    line(wide * 0.16, [ax, ay], [bx - (bx - ax) * 0.12, by - (by - ay) * 0.12]);
    x.strokeStyle = INK;
  };
  if (what === "olive") {
    x.lineWidth = 0.016;
    x.beginPath();
    x.moveTo(-0.13, 0);
    x.bezierCurveTo(-0.02, 0.3, 0.06, 0.55, 0.02, 0.98);
    x.stroke();
    const at = (t: number) => {
      const u = 1 - t;
      return [
        u * u * u * -0.13 + 3 * u * u * t * -0.02 + 3 * u * t * t * 0.06 + t * t * t * 0.02,
        3 * u * u * t * 0.3 + 3 * u * t * t * 0.55 + t * t * t * 0.98,
      ];
    };
    for (let i = 0; i < 12; i++) {
      const [a, b] = at(0.12 + i * 0.072),
        side = i % 2 ? 1 : -1,
        l = 0.25 - i * 0.008;
      leaf(a, b, a + side * l * 0.88, b + l * (0.5 + (i % 3) * 0.12), 0.036);
    }
    leaf(0.02, 0.97, 0.05, 1.14, 0.03);
    for (const [t, d] of [
      [0.3, 0.075],
      [0.47, -0.085],
      [0.62, 0.07],
    ]) {
      const [a, b] = at(t);
      line(0.007, [a, b], [a + d, b - 0.03]);
      x.beginPath();
      x.ellipse(a + d, b - 0.075, 0.031, 0.044, 0, 0, 7);
      x.fill();
    }
  } else {
    x.translate(-0.02, 0);
    line(0.012, [-0.36, -0.012], [0.4, -0.012]);
    for (const u of [0.02, 0.13]) {
      line(0.034, [u, 0.18], [u + 0.012, 0.04]);
      for (const d of [-0.05, 0.01, 0.07]) line(0.013, [u + 0.012, 0.035], [u + 0.012 + d, 0.006]);
    }
    x.beginPath();
    x.moveTo(-0.13, 0.26);
    x.lineTo(-0.27, 0.02);
    x.lineTo(-0.1, -0.02);
    x.lineTo(0.0, 0.18);
    x.fill();
    x.strokeStyle = "#ece2cb";
    for (let i = 0; i < 4; i++) line(0.008, [-0.1 + i * 0.022, 0.2], [-0.225 + i * 0.036, 0.02]);
    x.strokeStyle = INK;
    x.save();
    x.translate(0.015, 0.425);
    x.rotate(-0.3);
    x.lineWidth = 0.013;
    x.beginPath();
    x.ellipse(0, 0, 0.2, 0.325, 0, 0, 7);
    x.stroke();
    x.clip();
    for (let j = -5; j < 7; j++)
      for (let i = -4; i < 6; i++) {
        x.lineWidth = 0.007;
        x.beginPath();
        x.arc(i * 0.052 + (j % 2 ? 0.026 : 0), j * 0.052, 0.019, 3.5, 5.95);
        x.stroke();
      }
    x.restore();
    x.save();
    x.translate(-0.085, 0.395);
    x.rotate(-0.35);
    x.beginPath();
    x.ellipse(0, 0, 0.125, 0.3, 0, 0, 7);
    x.fill();
    x.clip();
    x.strokeStyle = "#ece2cb";
    for (let i = -3; i < 5; i++) line(0.009, [i * 0.038, 0.02], [i * 0.03, -0.3]);
    line(0.012, [-0.2, 0.03], [0.2, 0.03]);
    for (let j = 0; j < 5; j++)
      for (let i = -3; i < 4; i++) {
        x.lineWidth = 0.009;
        x.beginPath();
        x.arc(i * 0.045 + (j % 2 ? 0.022 : 0), 0.075 + j * 0.05, 0.013, 0, 7);
        x.stroke();
      }
    x.restore();
    x.fillStyle = "#e9dec6";
    x.lineWidth = 0.014;
    x.beginPath();
    x.ellipse(0.055, 0.8, 0.225, 0.16, 0, 0, 7);
    x.fill();
    x.stroke();
    x.fillStyle = INK;
    for (let i = 0; i < 44; i++) {
      const a = (i / 44) * 6.283,
        r = 0.8 + (i % 2) * 0.05;
      line(
        0.006,
        [0.055 + Math.cos(a) * 0.225 * r, 0.8 + Math.sin(a) * 0.16 * r],
        [0.055 + Math.cos(a) * 0.212, 0.8 + Math.sin(a) * 0.148],
      );
    }
    for (const e of [-1, 1]) {
      const u = 0.055 + e * 0.098;
      x.lineWidth = 0.011;
      x.beginPath();
      x.arc(u, 0.802, 0.086, 0, 7);
      x.stroke();
      if (awake) {
        x.beginPath();
        x.arc(u, 0.802, 0.052, 0, 7);
        x.fill();
        x.fillStyle = "#e9dec6";
        x.beginPath();
        x.arc(u + 0.014, 0.82, 0.015, 0, 7);
        x.fill();
        x.fillStyle = INK;
      } else {
        x.lineWidth = 0.017;
        x.beginPath();
        x.arc(u, 0.83, 0.055, 3.5, 5.92);
        x.stroke();
      }
      line(0.018, [0.055 + e * 0.012, 0.78], [0.055 + e * 0.155, awake ? 0.918 : 0.9]);
    }
    x.beginPath();
    x.moveTo(0.03, 0.79);
    x.lineTo(0.08, 0.79);
    x.lineTo(0.055, 0.7);
    x.fill();
  }
  x.restore();
}
/** Both pages of an answer, set the way a printer would. */
export function print(f: Fact, scale: number): CanvasTexture {
  const c = document.createElement("canvas"),
    x = c.getContext("2d")!;
  c.width = SW * scale;
  c.height = SH * scale;
  x.scale(scale, scale);
  let s = f.title.length * 7919 + 11;
  const rnd = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  x.fillStyle = "#ece2cb";
  x.fillRect(0, 0, SW, SH);
  for (let i = 0; i < 900; i++) {
    x.strokeStyle = `rgb(${rnd() < 0.5 ? "120 92 58" : "255 250 236"} / ${0.04 + rnd() * 0.07})`;
    x.lineWidth = 0.8 + rnd();
    const a = rnd() * 6.3,
      X = rnd() * SW,
      Y = rnd() * PH,
      l = 6 + rnd() * 22;
    x.beginPath();
    x.moveTo(X, Y);
    x.quadraticCurveTo(X + Math.cos(a) * l * 0.5 + rnd() * 6, Y + Math.sin(a) * l * 0.5, X + Math.cos(a) * l, Y + Math.sin(a) * l);
    x.stroke();
  }
  for (const [X, w] of [
    [0, 1],
    [SW, -1],
  ] as const) {
    const g = x.createLinearGradient(X, 0, X + w * 210, 0);
    g.addColorStop(0, "rgb(142 104 58 / .34)");
    g.addColorStop(1, "rgb(142 104 58 / 0)");
    x.fillStyle = g;
    x.fillRect(Math.min(X, X + w * 210), 0, 210, PH);
  }
  for (const [Y, w] of [
    [0, 1],
    [PH, -1],
  ] as const) {
    const g = x.createLinearGradient(0, Y, 0, Y + w * 130);
    g.addColorStop(0, "rgb(142 104 58 / .26)");
    g.addColorStop(1, "rgb(142 104 58 / 0)");
    x.fillStyle = g;
    x.fillRect(0, Math.min(Y, Y + w * 130), SW, 130);
  }
  for (let i = 0; i < 9; i++) {
    const X = rnd() * SW,
      Y = rnd() * PH,
      r = 3 + rnd() * 10,
      g = x.createRadialGradient(X, Y, 0, X, Y, r);
    g.addColorStop(0, "rgb(134 90 44 / .22)");
    g.addColorStop(1, "rgb(134 90 44 / 0)");
    x.fillStyle = g;
    x.fillRect(X - r, Y - r, r * 2, r * 2);
  }
  const n = FACTS.indexOf(f) + 1,
    folio = 8 + n * 6,
    rule = (a: number, b: number, y: number, w: number, c = INK) => {
      x.fillStyle = c;
      x.fillRect(a, y, b - a, w);
    },
    font = (px: number, o = "") => {
      x.font = `${o} ${px}px ${SERIF}`;
    },
    spaced = (v: string) => {
      (x as any).letterSpacing = v;
    };
  x.textBaseline = "alphabetic";
  x.fillStyle = INK;
  const drawn = !f.keys;
  if (drawn) {
    engraving(x, 40, 0, PW - 60, PH, "olive", true);
    engraving(x, PW + 20, 0, PW - 60, PH, "owl", true);
  } else {
    // left: the title, alone, with air around it
    const L0 = 120,
      L1 = PW - 128,
      lm = (L0 + L1) / 2;
    font(42);
    x.textAlign = "left";
    x.fillText(String(folio), L0, 118);
    x.textAlign = "right";
    font(40, "italic");
    x.fillText("Minerva", L1, 118);
    rule(L0, L1, 140, 2);
    x.textAlign = "center";
    font(46);
    spaced("6px");
    x.fillStyle = RED;
    x.fillText(roman(n), lm + 3, 420);
    spaced("0px");
    x.fillStyle = INK;
    let size = 124;
    const fit = () => {
      font(size, "600");
      return wrapText(x, f.title, L1 - L0);
    };
    let t = fit();
    while (size > 60 && (t.length > 3 || t.some((l) => x.measureText(l).width > L1 - L0))) {
      size -= 4;
      t = fit();
    }
    let y = 540 + size * 0.5;
    for (const l of t) {
      x.fillText(l, lm, y);
      y += size * 1.08;
    }
    y += 6;
    rule(lm - 130, lm + 130, y - size * 0.5, 5);
    rule(lm - 130, lm + 130, y - size * 0.5 + 11, 1.6);
    owl(x, lm, PH - 250, 74);
    // right: the sentence, and where it comes from
    const R0 = PW + 132,
      R1 = SW - 116;
    x.textAlign = "right";
    x.fillStyle = INK;
    font(42);
    x.fillText(String(folio + 1), R1, 118);
    x.textAlign = "left";
    font(40, "small-caps");
    spaced("2px");
    x.fillText(f.title, R0, 118);
    spaced("0px");
    rule(R0, R1, 140, 2);
    const said = f.text.replace(/'/g, "\u2019"),
      cap = /^(?:[A-Z]|\d\d?(?!\d))/.exec(said)?.[0] ?? "",
      rest = said.slice(cap.length),
      top = 236,
      room = PH - top - 270;
    let px = 100,
      lines: { text: string; x: number }[] = [];
    for (; px > 40; px -= 2) {
      font(px);
      lines = set(x, rest, R0, R1, cap, px);
      if (lines.length * px * 1.3 < room && lines.every((l) => l.x + x.measureText(l.text).width <= R1)) break;
    }
    if (cap) {
      font(px * DROP, "500");
      x.fillStyle = RED;
      x.fillText(cap, R0 - px * 0.1, top + px * 3.56);
      x.fillStyle = INK;
    }
    font(px);
    lines.forEach((l, i) => x.fillText(l.text, l.x, top + px * 0.98 + i * px * 1.3 - px * 0.02));
    y = top + lines.length * px * 1.3 + (cap ? Math.max(0, 3 - lines.length) * px * 1.3 : 0) + 46;
    rule(R0, R0 + 150, y, 2.4);
    let q = 37;
    do {
      font((q -= 1), "italic");
    } while (q > 28 && x.measureText(f.source).width > R1 - R0);
    wrapText(x, f.source, R1 - R0).forEach((l, i) => x.fillText(l, R0, y + 52 + i * 42));
  }
  // the gutter swallows light
  const g = x.createLinearGradient(PW - 150, 0, PW + 150, 0);
  g.addColorStop(0, "rgb(70 46 24 / 0)");
  g.addColorStop(0.36, "rgb(70 46 24 / .16)");
  g.addColorStop(0.5, "rgb(44 28 14 / .78)");
  g.addColorStop(0.64, "rgb(70 46 24 / .16)");
  g.addColorStop(1, "rgb(70 46 24 / 0)");
  x.fillStyle = g;
  x.fillRect(PW - 150, 0, 300, PH);
  // the lamps are in the water, down on her side: a page this near to them is never as bright at the far corner
  const near = x.createRadialGradient(SW * 0.86, PH * 1.05, PH * 0.15, SW * 0.86, PH * 1.05, SW * 1.02);
  near.addColorStop(0, "rgb(255 196 118 / .34)");
  near.addColorStop(0.36, "rgb(255 206 140 / 0)");
  near.addColorStop(0.44, "rgb(52 72 122 / 0)");
  near.addColorStop(1, "rgb(44 62 112 / .46)");
  x.fillStyle = near;
  x.fillRect(0, 0, SW, PH);
  // the strip: edges of many sheets, headband, a page full of lines too small to read
  for (let i = 0; i < EDGES; i += 3) {
    x.fillStyle = `rgb(${rnd() < 0.5 ? "120 96 66" : "236 224 196"} / ${0.25 + rnd() * 0.4})`;
    x.fillRect(i, PH, 1.6, STRIP);
  }
  for (let i = 0; i < 112; i += 16) {
    x.fillStyle = i % 32 ? "#e8dcc0" : RED;
    x.fillRect(BAND + i, PH, 16, STRIP);
  }
  {
    const [X, Y, W, H] = LABEL;
    x.fillStyle = "#e4d8bb";
    x.fillRect(X, Y, W, H);
    x.strokeStyle = RED;
    x.lineWidth = 7;
    x.strokeRect(X + 26, Y + 26, W - 52, H - 52);
    x.lineWidth = 2;
    x.strokeRect(X + 40, Y + 40, W - 80, H - 80);
    x.fillStyle = INK;
    x.textAlign = "center";
    const name = / /.test(f.title) ? f.title : f.title.replace(/-/g, "-\n");
    let px = 128,
      t: string[];
    do {
      font((px -= 4), "600");
      t = wrapText(x, name, W - 130);
    } while (
      px > 40 &&
      (t.length * px * 1.06 > H - 120 || (t.length > 2 && name === f.title) || t.some((l) => x.measureText(l).width > W - 130))
    );
    t.forEach((l, i) => x.fillText(l, X + W / 2, Y + H / 2 + px * 0.34 + (i - (t.length - 1) / 2) * px * 1.06));
  }
  for (const [X, Y, W, H] of [OTHER, VERSO]) {
    const from = X === VERSO[0] ? 23 : 0;
    x.fillStyle = "#e2d6bb";
    x.fillRect(X - 8, Y - 10, W + 34, STRIP);
    const g = x.createLinearGradient(0, Y, 0, Y + H);
    g.addColorStop(0, "rgb(142 104 58 / .22)");
    g.addColorStop(0.1, "rgb(142 104 58 / 0)");
    g.addColorStop(0.9, "rgb(142 104 58 / 0)");
    g.addColorStop(1, "rgb(142 104 58 / .24)");
    x.fillStyle = g;
    x.fillRect(X, Y, W, H);
    if (drawn) {
      engraving(x, X, Y, W, H, from ? "olive" : "owl", false);
      continue;
    }
    x.fillStyle = "rgb(42 33 26 / .8)";
    x.font = `19px ${SERIF}`;
    x.textAlign = "left";
    const say = CAESAR.split(" "),
      l0 = X + W * 0.13,
      l1 = X + W * 0.87;
    let w = from;
    for (let i = 0; i < 18; i++) {
      let t = "",
        n = l0 + ((i + from) % 8 ? 0 : 14);
      while (x.measureText(t + say[w % say.length]).width < l1 - n) t += say[w++ % say.length] + " ";
      if ((i + from) % 8 !== 7)
        (x as any).wordSpacing = `${(l1 - n - x.measureText(t.trimEnd()).width) / Math.max(1, t.trimEnd().split(" ").length - 1)}px`;
      x.fillText((i + from) % 8 === 7 ? t.slice(0, t.length >> 1) : t, n, Y + 54 + i * 23.4);
      (x as any).wordSpacing = "0px";
    }
  }
  const tx = new CanvasTexture(c);
  tx.colorSpace = SRGBColorSpace;
  tx.anisotropy = 8;
  return tx;
}
/** A capital that stands on the third line and reaches the top of the first. */
const DROP = 4.7;
function set(x: CanvasRenderingContext2D, text: string, a: number, b: number, cap: string, px: number) {
  const own = x.font;
  x.font = own.replace(/^\s*[\d.]+px/, `500 ${px * DROP}px`);
  const w = cap ? x.measureText(cap).width + px * 0.2 : 0;
  x.font = own;
  const out: { text: string; x: number }[] = [];
  let line = "";
  const words = text.replace(/^\s/, "").split(/\s+/),
    from = () => a + (out.length < 3 ? w : 0);
  for (const k of words) {
    const t = line ? `${line} ${k}` : k;
    if (line && x.measureText(t).width > b - from()) {
      out.push({ text: line, x: from() });
      line = k;
    } else line = t;
  }
  out.push({ text: line, x: from() });
  return out;
}
/** Her owl, in a few strokes of the pen. */
function owl(x: CanvasRenderingContext2D, X: number, Y: number, r: number) {
  x.save();
  x.translate(X, Y);
  x.strokeStyle = x.fillStyle = INK;
  x.lineWidth = 4;
  x.lineCap = "round";
  const p = (f: () => void, fill = false) => {
    x.beginPath();
    f();
    fill ? x.fill() : x.stroke();
  };
  p(() => {
    x.moveTo(-r * 0.62, -r * 0.98);
    x.quadraticCurveTo(-r * 0.3, -r * 0.7, 0, -r * 0.72);
    x.quadraticCurveTo(r * 0.3, -r * 0.7, r * 0.62, -r * 0.98);
    x.bezierCurveTo(r * 0.86, -r * 0.3, r * 0.78, r * 0.75, 0, r * 1.08);
    x.bezierCurveTo(-r * 0.78, r * 0.75, -r * 0.86, -r * 0.3, -r * 0.62, -r * 0.98);
  });
  for (const s of [-1, 1]) {
    p(() => x.arc(s * r * 0.3, -r * 0.42, r * 0.23, 0, 7));
    p(() => x.arc(s * r * 0.3, -r * 0.42, r * 0.1, 0, 7), true);
    p(() => {
      x.moveTo(s * r * 0.66, -r * 0.05);
      x.bezierCurveTo(s * r * 0.36, r * 0.1, s * r * 0.3, r * 0.6, s * r * 0.12, r * 0.98);
    });
    p(() => {
      x.moveTo(s * r * 0.2, r * 1.06);
      x.lineTo(s * r * 0.2, r * 1.24);
    });
  }
  p(() => {
    x.moveTo(-r * 0.07, -r * 0.3);
    x.lineTo(r * 0.07, -r * 0.3);
    x.lineTo(0, -r * 0.1);
  }, true);
  for (let j = 0; j < 4; j++)
    for (let i = -1; i <= 1; i++) p(() => x.arc(i * r * 0.17 + (j % 2 ? r * 0.08 : 0), r * (0.08 + j * 0.17), r * 0.06, 0.3, 2.84));
  p(() => {
    x.moveTo(-r * 0.9, r * 1.26);
    x.quadraticCurveTo(0, r * 1.16, r * 0.9, r * 1.26);
  });
  x.restore();
}

/** Points and triangles, each tied to one bone. */
class Sheet {
  private p: number[] = [];
  private n: number[] = [];
  private u: number[] = [];
  private b: number[] = [];
  private i: number[] = [];
  dot(bone: number, x: number, y: number, z: number, nx: number, ny: number, nz: number, u = 0, v = 0) {
    this.p.push(x, y, z);
    this.n.push(nx, ny, nz);
    this.u.push(u, v);
    this.b.push(bone, 0, 0, 0);
    return this.p.length / 3 - 1;
  }
  /** Sewn so that its front is where its normals say. */
  quad(a: number, b: number, c: number, d: number) {
    for (const [q, w, e] of [
      [a, b, c],
      [c, b, d],
    ]) {
      const { p, n } = this,
        D = (i: number, k: number) => p[i * 3 + k] - p[q * 3 + k],
        x = D(w, 1) * D(e, 2) - D(w, 2) * D(e, 1),
        y = D(w, 2) * D(e, 0) - D(w, 0) * D(e, 2),
        z = D(w, 0) * D(e, 1) - D(w, 1) * D(e, 0);
      if (x * n[q * 3] + y * n[q * 3 + 1] + z * n[q * 3 + 2] < 0) this.i.push(q, e, w);
      else this.i.push(q, w, e);
    }
  }
  /** The next stretch of a ribbon whose points only their bones know: `k` is the last pair, `face` which side of the paper it is. */
  strip(k: number, face: number) {
    if (face > 0) this.i.push(k - 2, k, k - 1, k - 1, k, k + 1);
    else this.i.push(k - 2, k - 1, k, k, k - 1, k + 1);
  }
  done() {
    const g = new BufferGeometry(),
      n = this.p.length / 3,
      w = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) w[i * 4] = 1;
    g.setAttribute("position", new BufferAttribute(new Float32Array(this.p), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(this.n), 3));
    g.setAttribute("uv", new BufferAttribute(new Float32Array(this.u), 2));
    g.setAttribute("skinIndex", new BufferAttribute(new Uint16Array(this.b), 4));
    g.setAttribute("skinWeight", new BufferAttribute(w, 4));
    g.setIndex(this.i);
    return arrange(g);
  }
}
const V = (y: number) => 1 - y / SH;

/** The page as it lies: deep in the gutter, a swell, then a slow fall to the edge. How far along the paper each point is, and which way the paper goes from there. */
const LINE = (() => {
  const at: [number, number][] = [],
    run: number[] = [0],
    way: number[] = [],
    long: number[] = [];
  for (let i = 0; i < BENDS; i++) {
    const u = (i / (BENDS - 1)) ** 1.5;
    at.push([0.0012 + u * PAGE.w * 0.985, 0.002 + (BLOCK + 0.0135) * (1 - Math.exp(-u * 6)) - 0.0195 * u ** 1.6 - 0.002 * u]);
  }
  for (let i = 1; i < BENDS; i++) {
    const x = at[i][0] - at[i - 1][0],
      z = at[i][1] - at[i - 1][1],
      l = Math.hypot(x, z);
    long.push(l);
    way.push(Math.atan2(z, x));
    run.push(run[i - 1] + l);
  }
  return { at, run, way, long, all: run[BENDS - 1] };
})();
/** How easily the wind lifts each of the leaves: the first a lot, the ones below less and less, so that they stand open like a fan. */
const LOOSE = [1, 0.66, 0.4, 0];
/** Left half, right half, then every line of every leaf that turns. */
const HALVES = 2,
  JOINTS = HALVES + LEAVES * BENDS;
/** Paper in the street is not the paper of a lit room: a third of its white goes. */
const DUSK = new Color(0.65, 0.635, 0.605),
  LIT = new Color(1.24, 1.22, 1.2);
/* what is lost to the light of each line (darken), given back */ const TO = new Vector3();
/** Closed, a book is as thick as its paper: the halves make room for it. */
const room = (fold: number) => 0.024 * smooth(0.75, 1.35, fold);
let paperShape: BufferGeometry | null = null;

/** A strip of paper that can be in the shade of a leaf in the air: its first point, which leaf it belongs to (-1 and LEAVES are the two halves), which side of it one sees. */
interface Shaded {
  at: number;
  leaf: number;
  side: number;
}
/** Everything that is paper. The same for every book: only what is printed on it changes. */
function pages(): BufferGeometry {
  if (paperShape) return paperShape;
  const H = PAGE.h / 2,
    A = new Sheet(),
    { at: line, run, all } = LINE,
    shade: Shaded[] = [],
    OV = [V(OTHER[1] + OTHER[3] - 2), V(OTHER[1] + 2)],
    /** `u` goes from the gutter to the edge: on a left page that is from right to left, and its words are still read from the left. */ other =
      (u: number, side: number) => (side < 0 ? VERSO[0] + VERSO[2] - 2 - u * (VERSO[2] - 4) : OTHER[0] + 2 + u * (OTHER[2] - 4)) / SW;
  for (const side of [-1, 1]) {
    const bone = side < 0 ? 0 : 1,
      put = (x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, v: number) =>
        A.dot(bone, x * side, y, z, nx * side, ny, nz, u, v),
      e = (k: number) => (4 + k * 480) / SW,
      /** The block leans out under the top sheet, as it does in any book that is open: that is where one sees how many there are. */ fan = 0.0058;
    line.forEach(([x, z], i) => {
      const a = line[Math.max(0, i - 1)],
        b = line[Math.min(BENDS - 1, i + 1)],
        l = Math.hypot(b[0] - a[0], b[1] - a[1]),
        nx = -(b[1] - a[1]) / l,
        nz = (b[0] - a[0]) / l,
        U = other(run[i] / all, side),
        k = put(x, -H, z, nx, 0, nz, U, OV[0]);
      put(x, H, z, nx, 0, nz, U, OV[1]);
      if (i) A.quad(k - 2, k - 1, k, k + 1);
      if (!i) shade.push({ at: k, leaf: side < 0 ? -1 : LEAVES, side });
    });
    // the three edges of the block, made of many sheets
    const f = line[BENDS - 1],
      a = [
        put(f[0], -H, f[1], 0.8, 0, 0.6, e(0), V(PH + 8)),
        put(f[0], H, f[1], 0.8, 0, 0.6, e(0), V(SH - 8)),
        put(f[0] + fan, -H, 0.0004, 0.8, 0, 0.6, e(0.3), V(PH + 8)),
        put(f[0] + fan, H, 0.0004, 0.8, 0, 0.6, e(0.3), V(SH - 8)),
      ];
    A.quad(a[0], a[1], a[2], a[3]);
    for (const y of [-H, H])
      for (let i = 0; i < BENDS; i++) {
        const [x, z] = line[i],
          v = V(PH + 8 + (i % 2) * 30),
          k = put(x, y, z, 0, Math.sign(y), 0, e(z / (BLOCK * 3.2)), v);
        put(x + fan * (i / (BENDS - 1)), y, 0.0004, 0, Math.sign(y), 0, e(0), v);
        if (i) A.quad(k - 2, k - 1, k, k + 1);
      }
    // headband
    for (const y of [-H, H]) {
      const b = [0, 1].flatMap((i) => [
        put(i * 0.011, y * 1.003, 0.0035 + i * 0.004, 0, 0, 1, (BAND + 6 + i * 96) / SW, V(PH + 8)),
        put(i * 0.011, y * 0.985, 0.0062 + i * 0.006, 0, 0, 1, (BAND + 6 + i * 96) / SW, V(SH - 8)),
      ]);
      A.quad(b[0], b[1], b[2], b[3]);
    }
  }
  // the label on the front: the only word on a book that waits. The binder left a frame of gold for it (bindery.ts)
  {
    const [X, Y, W, H_] = LABEL,
      { x: mx, y: my, w, h } = LABEL_AT,
      q = [0, 1].flatMap((j) =>
        [0, 1].map((i) =>
          A.dot(0, -(mx + (i - 0.5) * w), my + (j - 0.5) * h, -BOARD - 0.0006, 0, 0, -1, (X + i * W) / SW, V(Y + (1 - j) * H_)),
        ),
      );
    A.quad(q[0], q[1], q[2], q[3]);
  }
  // the leaves, as in any book: the title is on the back of one and the answer on the front of the next, so nobody reads either before the leaf has come down
  for (let l = 0; l < LEAVES; l++)
    for (const face of [1, -1])
      for (let i = 0; i < BENDS; i++) {
        const b = HALVES + l * BENDS + i,
          u = run[i] / all,
          own = (face < 0 && l === TITLE) || (face > 0 && l === TITLE + 1),
          U = own ? 0.5 + face * u * 0.4995 : other(u, face),
          z = face * 0.0002,
          k = A.dot(b, 0, -H, z, 0, 0, face, U, own ? V(PH - 1) : OV[0]);
        A.dot(b, 0, H, z, 0, 0, face, U, own ? V(1) : OV[1]);
        if (i) A.strip(k, face);
        else shade.push({ at: k, leaf: l, side: face });
      }
  paperShape = A.done();
  paperShape.userData.shade = shade;
  return paperShape;
}
/** Boards and spine, in the cloth or the leather of this one. */
function boards(): BufferGeometry {
  const { w, h } = PAGE,
    H = h / 2,
    B = new Sheet(),
    c = { x0: 0, x1: 1, y0: 0, y1: 1 },
    X = w + EDGE,
    Y = H + EDGE,
    W = (k: number) => lerp(c.y0, c.y1, k);
  for (const side of [-1, 1]) {
    const bone = side < 0 ? 0 : 1,
      U = (k: number) => lerp(c.x0, c.x1, 0.5 - side * (0.03 + 0.47 * k)),
      put = (x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, v: number) =>
        B.dot(bone, x * side, y, z, nx * side, ny, nz, u, v);
    const o = [
      [0.004, -Y, 0, 0],
      [0.004, Y, 0, 1],
      [X, -Y, 1, 0],
      [X, Y, 1, 1],
    ].map(([x, y, u, v]) => put(x, y, -BOARD, 0, 0, -1, U(u), W(v)));
    B.quad(o[0], o[1], o[2], o[3]);
    const n = [
      [0, -Y, 0.02, 0.02],
      [0, Y, 0.02, 0.98],
      [X, -Y, 0.97, 0.02],
      [X, Y, 0.97, 0.98],
    ].map(([x, y, u, v]) => put(x, y, 0, 0, 0, 1, U(u), W(v)));
    B.quad(n[0], n[1], n[2], n[3]);
    for (const [x1, y1, x2, y2, nx, ny] of [
      [X, -Y, X, Y, 1, 0],
      [0.004, Y, X, Y, 0, 1],
      [0.004, -Y, X, -Y, 0, -1],
    ]) {
      const k = [
        [x1, y1, 0, 0.1],
        [x2, y2, 0, 0.9],
        [x1, y1, -BOARD, 0.1],
        [x2, y2, -BOARD, 0.9],
      ].map(([x, y, z, v]) => put(x, y, z, nx, ny, 0, U(0.96), W(v)));
      B.quad(k[0], k[1], k[2], k[3]);
    }
  }
  // the spine is held by both boards: it is as wide as they are apart
  const s = [-1, 1].flatMap((x) =>
    [-Y, Y].map((y) =>
      B.dot(x < 0 ? 0 : 1, x * 0.0045, y, -BOARD * 1.15, x * 0.3, 0, -1, lerp(c.x0, c.x1, 0.5 - x * 0.03), y < 0 ? c.y0 : c.y1),
    ),
  );
  B.quad(s[0], s[1], s[2], s[3]);
  return B.done();
}

export class Book {
  readonly root = new Group();
  private map: CanvasTexture;
  readonly fact: Fact;
  private bones = new Wings(JOINTS);
  private pose = { fold: 0, turn: 0, stir: 0, last: 0 };
  private paper: BufferGeometry;
  private cover: ReturnType<typeof casing>;
  private tips = Array.from({ length: LEAVES }, () => ({ e: 0, x: 0, z: 0 }));
  private runs = new Float32Array(LEAVES * BENDS);
  private ways = new Float32Array(LEAVES * BENDS);
  /** Where the lamps under the water are, in the world: the warm side of every page. */ readonly lamp = new Vector3(0, 0.2, 100);
  /** `map`: a page that is printed already, and belongs to whoever printed it. */
  constructor(
    f: Fact,
    readonly kind: number,
    /** Its own lamp, or nothing: then the street lights it as it lights whoever rides there. */ soft: Soft | null,
    scale: number,
    private own?: CanvasTexture,
  ) {
    this.fact = f;
    this.map = own ?? print(f, scale);
    this.bones.write = (m) => this.write(m);
    const make = (g: BufferGeometry, m: ReturnType<typeof solid>) => {
      const o = new SkinnedMesh(g, m);
      o.bindMode = "detached";
      o.bind(this.bones, new Matrix4());
      o.receiveShadow = true;
      o.castShadow = false;
      if (soft) o.userData.soft = soft;
      o.userData.shutter = 0.4;
      o.frustumCulled = false;
      this.root.add(o);
      return o;
    };
    this.paper = pages().clone();
    this.paper.userData = pages().userData;
    const tone = (pages().attributes.color as BufferAttribute).clone();
    tone.setUsage(DynamicDrawUsage);
    this.paper.setAttribute("color", tone);
    make(
      this.paper,
      solid({ map: this.map, color: soft ? LIT : DUSK, rough: 0.92, specular: 0.35, shine: soft ? 0.26 : 0 }, "paper"),
    ).userData.pick = this;
    const C = (this.cover = casing(kind, scale));
    make(
      boards(),
      solid(
        {
          map: C.map,
          orm: C.orm,
          weave: C.weave,
          weaves: 9,
          relief: boundIn(kind).kind === "leather" ? 0.1 : 0.34,
          thread: boundIn(kind).kind === "leather" ? 0.06 : 0.3,
          metal: 1,
          specular: 0.7,
        },
        "binding",
      ),
    );
    this.root.userData.pick = this;
  }
  dispose() {
    this.root.removeFromParent();
    if (!this.own) this.map.dispose();
    this.cover.map.dispose();
    this.cover.orm.dispose();
    this.root.traverse((o) => {
      const m = o as SkinnedMesh;
      if (m.isSkinnedMesh) {
        m.geometry.dispose();
        (m.material as any).dispose();
      }
    });
    this.bones.dispose();
  }

  /** `fold`: radians each half rises towards the reader, a quarter turn and it is shut. `turn`: 0 the leaves are all on the right, 1 they have fallen and the answer is there. `stir`: how much the wind lifts them while they wait. `last`: one more leaf, that hides the answer again. */
  shape(fold: number, turn: number, stir = 0, last = 0) {
    const p = this.pose;
    p.fold = fold;
    p.turn = turn;
    p.stir = stir;
    p.last = last;
  }
  private write(M: Float32Array) {
    const { fold, turn, stir, last } = this.pose,
      gap = room(fold),
      bone = (i: number, a: number, x: number, z: number) => {
        const c = Math.cos(a),
          s = Math.sin(a),
          o = i * 16;
        M.fill(0, o, o + 16);
        M[o] = c;
        M[o + 2] = s;
        M[o + 5] = 1;
        M[o + 8] = -s;
        M[o + 10] = c;
        M[o + 12] = x;
        M[o + 14] = z;
        M[o + 15] = 1;
      };
    bone(0, -fold, -gap, 0);
    bone(1, fold, gap, 0);
    const { at, way, long } = LINE,
      c = Math.cos(fold),
      s = Math.sin(fold),
      x0 = at[0][0] * c - at[0][1] * s + gap,
      z0 = at[0][0] * s + at[0][1] * c,
      N = LEAVES - 1;
    for (let l = 0; l < LEAVES; l++) {
      // from one half to the other, the root first and the free edge last. First of the pile on the right, last of the pile on the left
      const k = l === N ? last : clamp(clamp(turn * (1 + (N - 1) * 0.42) - l * 0.42, 0, 1) + stir * LOOSE[l], 0, 1),
        e = smooth(0, 1, k),
        lag = Math.sin(e * Math.PI) * 1.05,
        lift = 0.0006 * lerp(LEAVES - l, -(l + 1), e),
        T = this.tips[l];
      let x = lerp(x0, -x0, e),
        z = z0,
        was = 0;
      for (let i = 0; i < BENDS; i++) {
        const j = Math.min(i, BENDS - 2),
          u = LINE.run[i] / LINE.all,
          a = lerp(way[j] + fold, Math.PI - way[j] - fold, e) - lag * u * u,
          /* nearer to the eye than the boards, but by a hand and no more */ tall =
            1 - clamp((z * c - Math.abs(x) * s) / PAGE.w - 0.03, 0, 1) * 0.09,
          m = i ? (i === BENDS - 1 ? was : (was + a) / 2) : a;
        if (i) {
          x += Math.cos(was) * long[i - 1];
          z += Math.sin(was) * long[i - 1];
        }
        was = a;
        bone(HALVES + l * BENDS + i, m, x - Math.sin(m) * lift, z + Math.cos(m) * lift);
        M[(HALVES + l * BENDS + i) * 16 + 5] = tall;
        this.runs[l * BENDS + i] = x;
        this.ways[l * BENDS + i] = m;
      }
      T.e = e;
      T.x = x;
      T.z = Math.max(0, z * c - Math.abs(x) * s);
    }
    this.darken();
  }
  /** A leaf in the air is a roof of paper: what lies under it is in its shade, the more the lower it hangs, and the gutter never sees the lamps. */
  private darken() {
    const air = this.tips.map((t, l) => ({ ...t, l })).filter((t) => t.e > 0.004 && t.e < 0.996),
      R = this.root;
    R.updateMatrix();
    const e = R.matrix.elements,
      z = R.scale.x || 1,
      P = R.position,
      fold = this.pose.fold;
    // the evening on one side and her lamps on the other, asked for every line of every page: a page that turns goes from blue to gold, and the one that hangs in the air lets a little of the gold through
    TO.set(this.lamp.x - P.x, this.lamp.y - P.y, this.lamp.z - P.z);
    const far = TO.length(),
      near = smooth(40, 6, far);
    TO.multiplyScalar(1 / (far || 1));
    const lx = (TO.x * e[0] + TO.y * e[1] + TO.z * e[2]) / z,
      lz = (TO.x * e[8] + TO.y * e[9] + TO.z * e[10]) / z,
      ux = e[1] / z,
      uz = e[9] / z;
    const c = this.paper.attributes.color as BufferAttribute,
      A = c.array as Uint8Array;
    for (const s of this.paper.userData.shade as Shaded[])
      for (let i = 0; i < BENDS; i++) {
        const half = s.leaf < 0 ? -1 : s.leaf === LEAVES ? 1 : 0,
          x = half ? half * LINE.at[i][0] : this.runs[s.leaf * BENDS + i];
        let k = 1;
        for (const t of air)
          if (t.l !== s.leaf && (x > 0 ? t.l < s.leaf : t.l > s.leaf)) {
            const low = 1 - clamp(t.z / PAGE.w, 0, 1),
              under = x * t.x > 0 ? smooth(Math.abs(t.x) + 0.05 + 0.06 * (1 - low), Math.abs(t.x) - 0.1, Math.abs(x)) : 0;
            k *= 1 - under * (0.1 + 0.32 * low) - 0.22 * Math.exp(-Math.abs(x) / 0.03) * Math.min(1, t.z / 0.05);
          }
        const j = Math.min(i, BENDS - 2),
          a = half ? LINE.way[j] + fold : this.ways[s.leaf * BENDS + i],
          c_ = Math.cos(a),
          s_ = Math.sin(a),
          nx = half ? -s_ * half : -s_ * s.side,
          nz = half ? c_ : c_ * s.side,
          on = lx * nx + lz * nz,
          warm =
            near *
            (Math.max(0, on * 0.75 + 0.25) * (half ? 1 : 0.55) +
              (half
                ? 0
                : Math.max(0, -on) *
                  0.18)) /* a leaf that stands up takes less of the gold than it could: all of it, and a book in flight wore a yellow band */,
          cold = 0.5 + 0.5 * (ux * nx + uz * nz);
        const o = (s.at + i * 2) * 4,
          d = 255 * Math.max(k, 0.3),
          T = [0.5 + 0.1 * cold + 0.62 * warm, 0.54 + 0.17 * cold + 0.36 * warm, 0.56 + 0.4 * cold + 0.02 * warm];
        for (const q of [o, o + 4]) for (let b = 0; b < 3; b++) A[q + b] = Math.min(255, Math.round(d * T[b]));
      }
    c.needsUpdate = true;
  }
}

/** Where a book is going, and how it gets there: a dive that flattens out, then a slow turn to face the reader. */
export class Flight {
  /** Its place in the flock. */
  seat = 0;
  t = 0;
  private a = new Vector3();
  private va = new Vector3();
  readonly to = new Vector3();
  readonly face = new Quaternion();
  size = 1;
  private q0 = new Quaternion();
  private p1 = new Vector3();
  private p2 = new Vector3();
  private f = new Vector3();
  private x = new Vector3();
  private y = new Vector3();
  private q1 = new Quaternion();
  private now = new Vector3();
  private was = 1;
  home = false;
  private leave: { v: Vector3; t: number } | null = null;
  constructor(
    readonly book: Book,
    from: Vector3,
    v: Vector3,
    public wait: number,
    readonly dur = 2.6,
  ) {
    this.a.copy(from);
    this.va.copy(v);
    this.now.copy(from);
    book.root.position.copy(from);
  }
  /** Where it should be moves when another book is called to the front: it follows without hurry. */
  lead(dt: number) {
    const k = this.home ? 1 - Math.exp(-5 * dt) : 1;
    this.to.lerp(this.goal, k);
    this.face.slerp(this.look, k);
    this.size += (this.big - this.size) * k;
    this.shut += (this.wants - this.shut) * (1 - Math.exp(-4.5 * dt));
  }
  readonly goal = new Vector3();
  readonly look = new Quaternion();
  big = 1;
  /** It waits its turn with its cover shut: 0 open, 1 closed. */ wants = 0;
  private shut = 0;
  /** Somebody who has only come to look keeps his own pace with the pages, and keeps beating his covers: he has not landed. */ leaf:
    | number
    | null = null;
  alive = 0;
  roll = 0;
  /** From which side of the picture it comes: -1 left, 1 right. */ via = -1;
  get away() {
    return this.leave !== null;
  }
  /** Called before its turn: it stops circling and comes. */ hurry() {
    this.wait = Math.min(this.wait, this.t);
  }
  /** Back up to the others. */
  go() {
    if (!this.leave) {
      this.leave = { v: new Vector3(0, 1.2, 1), t: 0 };
      this.q0.copy(this.book.root.quaternion);
    }
  }
  /** True when it has gone too far to be a thing of ours. */
  update(dt: number, clock: number, i: number, roost: Vector3): boolean {
    const b = this.book,
      r = b.root;
    if (this.leave) {
      const L = this.leave;
      L.t += dt;
      const k = smooth(0, 0.7, L.t);
      this.f.copy(roost).sub(r.position).normalize().multiplyScalar(9);
      L.v.lerp(this.f, 1 - Math.exp(-1.7 * dt));
      r.position.addScaledVector(L.v, dt * k);
      this.aim(L.v, this.q1);
      r.quaternion.copy(this.q0).slerp(this.q1, smooth(0.05, 0.8, L.t));
      r.scale.setScalar(lerp(this.was, 1.25, smooth(0, 1.2, L.t)));
      b.shape(lerp(this.shut * SHUT, 0.45 + Math.sin(L.t * 9) * 0.3, k), 1, 0, this.leaf ?? 0);
      return r.position.distanceTo(roost) < 3.5 || L.t > 3.2;
    }
    this.t += dt;
    const T = clamp((this.t - this.wait) / this.dur, 0, 1),
      k = T * T * (3 - 2 * T) * 0.35 + (1 - (1 - T) ** 2.4) * 0.65,
      near = this.p2
        .copy(this.to)
        .add(this.wants ? this.x.set(0, 1.5, 2.6) : this.x.set(this.via * 0.95, 0.95, -1.7).applyQuaternion(this.face));
    this.p1.copy(this.a).addScaledVector(this.va, 0.55);
    if (!this.wants)
      this.p1.lerp(
        this.x
          .set(this.via * 5.4, 6.2, -10)
          .applyQuaternion(this.face)
          .add(this.to),
        0.8,
      ); /* through the open sky and down the side of the picture, never across the building and her face */
    if (this.t < this.wait)
      this.now.addScaledVector(
        this.va.applyAxisAngle(UP, Math.min(1.5, this.wait) * dt * 0.95),
        dt,
      ); /* round and round, until it is called */
    else {
      const j = 1 - k;
      this.now
        .set(0, 0, 0)
        .addScaledVector(this.a, j * j * j)
        .addScaledVector(this.p1, 3 * j * j * k)
        .addScaledVector(near, 3 * j * k * k)
        .addScaledVector(this.to, k * k * k);
    }
    if (this.t < this.wait) this.a.copy(this.now);
    this.f.copy(this.now).sub(r.position);
    const hover = smooth(0.8, 1, T);
    if (this.f.lengthSq() > 1e-8) {
      this.aim(this.f, this.q1);
    }
    r.position.copy(this.now);
    r.position.y += Math.sin(clock * 0.62 + i * 1.9) * 0.0011 * hover - Math.sin(clock * 7) * 0.012 * hover * this.alive;
    const turn = smooth(0.5, 0.92, T);
    r.quaternion.copy(this.q1).slerp(this.face, turn);
    this.q1.setFromAxisAngle(AX, Math.sin(clock * 0.5 + i) * 0.0025 * hover);
    r.quaternion.multiply(this.q1);
    if (this.roll) r.quaternion.multiply(this.q1.setFromAxisAngle(FACE, this.roll * hover));
    this.was = this.wants
      ? lerp(1.3, this.size, smooth(0, 0.6, T))
      : lerp(lerp(1.3, this.size * 0.66, smooth(0.05, 0.4, T)), this.size, smooth(0.62, 0.98, T));
    /* who comes to wait comes down behind the others, small and with his covers shut: he does not cross the page somebody is reading */ r.scale.setScalar(
      this.was,
    );
    const flap = smooth(0.62, 0.3, T),
      cup =
        (0.4 + Math.sin(this.t * 9) * 0.2) * flap +
        Math.sin(clock * 0.9 + i) * 0.004 * hover +
        (1 - flap) * 0.75 * smooth(0.8, 0.5, T) +
        this.alive * hover * (0.24 + 0.16 * Math.sin(clock * 7));
    // the leaves turn while it brakes, and the last of them, the one with the title on its back, comes down when the book already stands still
    b.shape(
      Math.max(cup, this.shut * SHUT * (this.wants ? smooth(0.12, 0.5, T) : smooth(0.45, 0.95, T))),
      smooth(0.56, 1.42, (this.t - this.wait) / this.dur),
      (1 - this.wants) * smooth(1, 0.6, T) * (0.27 + 0.05 * Math.sin(this.t * 9 - 1)) + this.wants * flap * 0.05,
      this.leaf ?? 0,
    );
    this.home = T >= 1;
    return false;
  }
  /** Flying like the others: spine along the way, pages to the sky. */
  private aim(v: Vector3, q: Quaternion) {
    const f = this.y.copy(v).normalize(),
      z = new Vector3(0, 1, 0).addScaledVector(f, -f.y).normalize(),
      x = this.x.crossVectors(f, z).normalize();
    BASIS.makeBasis(x, f, z);
    q.setFromRotationMatrix(BASIS);
  }
}
/** Boards parallel, paper in between. */
const SHUT = 1.5;
const UP = new Vector3(0, 1, 0),
  FACE = new Vector3(0, 0, 1),
  BASIS = new Matrix4(),
  AX = new Vector3(0.3, 1, 0).normalize();

/** What a book that hangs in the air does to the ground: it takes some of the sky from it, softly and more the lower it is; and on wet stones one sees it again from below (it is in the mirror, see minerva.ts). */
export class Shade {
  readonly mesh: Mesh;
  private look: Look;
  constructor() {
    const n = 64,
      c = document.createElement("canvas"),
      x = c.getContext("2d")!;
    c.width = c.height = n;
    const im = x.createImageData(n, n);
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        const u = Math.abs((i + 0.5) / n - 0.5) * 2,
          v = Math.abs((j + 0.5) / n - 0.5) * 2,
          a = smooth(1, 0.18, u) * smooth(1, 0.12, v),
          o = (j * n + i) * 4;
        im.data[o] = 6;
        im.data[o + 1] = 7;
        im.data[o + 2] = 12;
        im.data[o + 3] = 255 * a;
      }
    x.putImageData(im, 0, 0);
    const map = new CanvasTexture(c);
    map.colorSpace = SRGBColorSpace;
    this.look = { map, lit: 0, specular: 0, opacity: 0 };
    const m = clear(this.look, "stain");
    this.look = m.userData.look;
    this.mesh = new Mesh(arrange(new PlaneGeometry(1, 1).rotateX(-Math.PI / 2)), m);
    this.mesh.name = "book-shade";
    this.mesh.renderOrder = 1;
    this.mesh.receiveShadow = true;
    this.mesh.userData.unseen = true;
    this.mesh.visible = false;
  }
  under(b: Object3D, ground: number) {
    const h = b.position.y - ground,
      s = b.scale.x,
      k = smooth(2.4, 0.5, h);
    this.mesh.visible = k > 0.01;
    if (!this.mesh.visible) return;
    const e = b.matrixWorld.elements,
      soft = 1.25 + h * 0.55;
    this.mesh.position.set(b.position.x, ground + 0.012, b.position.z);
    this.mesh.rotation.y = Math.atan2(-e[2], e[0]);
    this.mesh.scale.set(PAGE.w * 2 * s * soft, 1, PAGE.h * s * soft * 1.15);
    this.look.opacity = 0.62 * k;
  }
  dispose() {
    this.mesh.removeFromParent();
    this.look.map?.dispose();
    this.mesh.geometry.dispose();
  }
}
