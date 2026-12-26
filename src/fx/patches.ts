// Soft patches of light and shade, painted once: the glare of a lamp, the long shadow of something small, a puff of vapour.
import { DataTexture, DataUtils, HalfFloatType, LinearFilter, RGBAFormat } from "three/webgpu";
import { clamp, noise2, smooth } from "../core/math.ts";

const made = new Map<string, DataTexture>();
const paint = (name: string, w: number, h: number, rgb: number, f: (u: number, v: number) => number) => {
  let t = made.get(name);
  if (t) return t;
  const px = new Uint8Array(w * h * 4);
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      const o = (j * w + i) * 4;
      px[o] = px[o + 1] = px[o + 2] = rgb;
      px[o + 3] = 255 * clamp(f((i + 0.5) / w, (j + 0.5) / h), 0, 1);
    }
  t = new DataTexture(px, w, h, RGBAFormat);
  t.minFilter = t.magFilter = LinearFilter;
  t.needsUpdate = true;
  t.userData.shared = true;
  made.set(name, t);
  return t;
};
/** A round patch of light around a lamp. */
export const glare = () =>
  paint("glare", 48, 48, 255, (u, v) => {
    const d = Math.hypot(u - 0.5, v - 0.5) * 2;
    return Math.max(0, 1 - d) ** 3 * 0.55 + smooth(0.16, 0.05, d);
  });
/** A street lamp in the lens at night: all of it in the middle, a quarter every time one goes twice as far. By night the eye is so open that what counts is the last hundredth of it, and in eight bits that would be a disc with rings. */
export const star = () => {
  let t = made.get("star");
  if (t) return t;
  const n = 64,
    core = 0.0005,
    px = new Uint16Array(n * n * 4).fill(DataUtils.toHalfFloat(1));
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const d = Math.hypot((i + 0.5) / n - 0.5, (j + 0.5) / n - 0.5) * 2;
      px[(j * n + i) * 4 + 3] = DataUtils.toHalfFloat((core / (d * d + core)) * Math.max(0, 1 - d) ** 2);
    }
  t = new DataTexture(px, n, n, RGBAFormat, HalfFloatType);
  t.minFilter = t.magFilter = LinearFilter;
  t.needsUpdate = true;
  t.userData.shared = true;
  made.set("star", t);
  return t;
};
/** What a headlight leaves on the road, from the car (v = 0) outwards: no edges anywhere. */
export const pool = () =>
  paint("pool", 32, 48, 255, (u, v) => {
    const x = (u - 0.5) * 2,
      w = 0.42 + 0.55 * v;
    return smooth(1, 0, Math.abs(x) / w) ** 1.5 * smooth(0, 0.3, v) * (1 - v) ** 1.4 * 1.5;
  });
/** Shade that starts sharp at the feet (v = 0) and gets lost. */
export const smear = () =>
  paint("smear", 24, 48, 0, (u, v) => {
    const soft = 0.12 + 0.3 * v;
    return smooth(0, soft, Math.min(u, 1 - u)) * smooth(1, 0.25, v) * smooth(0, 0.03, v) * 0.62;
  });
/** The long shadow of somebody: v is how high the piece of him that throws it is, soles 0, crown 1, and the higher the softer. Legs end where the trunk begins, and there the two make one. */
export const figure = () =>
  paint("figure", 32, 64, 0, (u, v) => {
    const soft = 0.16 + 0.3 * v;
    return smooth(0, soft, Math.min(u, 1 - u)) * smooth(1.02, 0.93, v) * (0.66 - 0.24 * v);
  });
/** What somebody who stands takes away from a wet pavement, towards the eye. It has no beginning: a band that starts at the heels with an edge is a second shadow in the wrong place, and shoes float over it. */
export const wake = () =>
  paint("wake", 24, 48, 0, (u, v) => smooth(0, 0.5, Math.min(u, 1 - u)) * smooth(1, 0.1, v) * smooth(0, 0.3, v + 0.12) * 0.36);
/** The same among lamps, where the stones are bright and he is not: he is upside down in them, and the streak of a lamp stops where he begins. */
export const blot = () =>
  paint("blot", 24, 48, 0, (u, v) => smooth(0, 0.4, Math.min(u, 1 - u)) * smooth(1, 0.42, v) * smooth(0, 0.12, v + 0.05) * 0.74);
/** Two darks side by side. Left: under a shoe, nearly black as far as its edge, and gone a hand further. Right: what a whole body takes away from the sky around its feet. */
export const stand = () =>
  paint("stand", 64, 32, 0, (u, v) => {
    const left = u < 0.5,
      d = Math.hypot(((u * 2) % 1) - 0.5, v - 0.5) * 2;
    return left ? 0.9 * smooth(1, 0.5, d) : 0.6 * smooth(1, 0.2, d);
  });
/** Sixteen ages of a puff of vapour, four by four: it opens, breaks and is gone. */
export const PUFFS = 16;
export const puffs = () =>
  paint("puffs", 256, 256, 255, (u, v) => {
    const i = Math.floor(u * 4),
      j = Math.floor(v * 4),
      age = (j * 4 + i + 0.5) / PUFFS,
      x = (u * 4 - i) * 2 - 1,
      y = (v * 4 - j) * 2 - 1,
      d = Math.hypot(x, y),
      k = 2.2 + age * 1.6,
      n = noise2(x * k + 7.3 + age * 2.1, y * k + 3.1 - age * 1.3) * 0.62 + noise2(x * k * 2.3 + 1.7, y * k * 2.3 + 9.2 + age * 2) * 0.38;
    return smooth(1, 0.05, d + (n - 0.5) * 1.35) * smooth(0.98, 0.72, d) * (1 - age) ** 1.5 * smooth(0, 0.08, age) * (0.25 + 1.5 * n * n);
  });
/** What is under a pair of shoes, or under somebody who sits: no light at all in the middle, nothing at the edge. */
export const under = () =>
  paint("under", 32, 32, 0, (u, v) => {
    const d = Math.hypot(u - 0.5, v - 0.5) * 2;
    return 0.85 * smooth(1, 0.15, d) ** 1.4;
  });
