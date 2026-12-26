// What fifteen years in the street do to a car, as two small pictures that repeat: clouds of dust with the slope of a panel
// that is not flat any more, and drops of rain that stand on it. One of each for all the cars there are.
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RGBAFormat, RepeatWrapping } from "three/webgpu";
import { rng, smooth } from "../core/math.ts";
import { pack } from "../core/pack.ts";

const sheet = (n: number, fill: (px: Uint8Array) => void) => {
  const px = new Uint8Array(n * n * 4);
  fill(px);
  const t = new DataTexture(px, n, n, RGBAFormat);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  t.userData.shared = true;
  return t;
};
/** Noise that repeats: `k` cells along a side, then twice as many, and so on. */
function clouds(n: number, k: number, octaves: number, seed: number) {
  const out = new Float32Array(n * n);
  let all = 0;
  for (let o = 0, w = 1; o < octaves; o++, w *= 0.55) {
    const c = k << o,
      r = rng(seed + o * 31),
      g = Float32Array.from({ length: c * c }, () => r());
    all += w;
    for (let j = 0; j < n; j++) {
      const y = (j / n) * c,
        b = Math.floor(y),
        v = smooth(0, 1, y - b),
        b1 = (b + 1) % c;
      for (let i = 0; i < n; i++) {
        const x = (i / n) * c,
          a = Math.floor(x),
          u = smooth(0, 1, x - a),
          a1 = (a + 1) % c;
        out[j * n + i] += w * ((g[b * c + a] * (1 - u) + g[b * c + a1] * u) * (1 - v) + (g[b1 * c + a] * (1 - u) + g[b1 * c + a1] * u) * v);
      }
    }
  }
  for (let i = 0; i < out.length; i++) out[i] /= all;
  return out;
}
let made: { film: DataTexture; beads: DataTexture } | null = null;
/** `film`: wide clouds, fine ones, and the slope of the wide ones. `beads`: slope of each drop, and how much of a drop there is. */
export function patina() {
  if (made) return made;
  const n = pack.small ? 128 : 256;
  const film = sheet(n, (px) => {
    const a = clouds(n, 4, 5, 3),
      b = clouds(n, 16, 4, 11),
      s = clouds(n, 4, 2, 23),
      at = (i: number, j: number) => s[((j + n) % n) * n + ((i + n) % n)],
      byte = (v: number) => Math.min(255, Math.max(0, v * 255));
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        const o = (j * n + i) * 4,
          d = n / 32;
        px[o] = byte((a[o / 4] - 0.5) * 1.7 + 0.5);
        px[o + 1] = byte((b[o / 4] - 0.5) * 1.8 + 0.5);
        px[o + 2] = byte(0.5 + (at(i + d, j) - at(i - d, j)) * 1.6);
        px[o + 3] = byte(0.5 + (at(i, j + d) - at(i, j - d)) * 1.6);
      }
  });
  const beads = sheet(n, (px) => {
    for (let i = 0; i < px.length; i += 4) {
      px[i] = px[i + 1] = 128;
      px[i + 3] = 255;
    }
    const r = rng(41);
    for (let k = 0; k < 420; k++) {
      const R = (0.007 + 0.022 * r() ** 3) * n,
        x = r() * n,
        y = r() * n,
        l = 1 + r() * 0.35;
      for (let j = Math.floor(y - R * l) - 1; j <= y + R * l + 1; j++)
        for (let i = Math.floor(x - R) - 1; i <= x + R + 1; i++) {
          const u = (i + 0.5 - x) / R,
            v = (j + 0.5 - y) / (R * l),
            d = Math.hypot(u, v),
            m = smooth(1.05, 0.8, d),
            o = (((j + n) % n) * n + ((i + n) % n)) * 4;
          if (m * 255 <= px[o + 2]) continue;
          px[o] = 128 + u * m * 120;
          px[o + 1] = 128 + v * m * 120;
          px[o + 2] = m * 255;
        }
    }
  });
  return (made = { film, beads });
}

let rainy: DataTexture | null = null;
/** Rain on a window, 66 centimetres of it: a few fat drops, some middling, a dust of small ones that stays off the way of the threads. A thread wanders, thins, and hangs a heavy drop at its foot. */
export function streaks() {
  if (rainy) return rainy;
  const n = pack.small ? 128 : 512,
    r = rng(77);
  return (rainy = sheet(n, (px) => {
    for (let i = 0; i < px.length; i += 4) {
      px[i] = px[i + 1] = 128;
      px[i + 3] = 255;
    }
    const swept = new Uint8Array(n * n),
      at = (i: number, j: number) => (((j % n) + n) % n) * n + (((i % n) + n) % n);
    const lens = (x: number, y: number, R: number, long: number, force = 1) => {
      for (let j = Math.floor(y - R * long) - 1; j <= y + R * long + 1; j++)
        for (let i = Math.floor(x - R) - 1; i <= x + R + 1; i++) {
          const u = (i + 0.5 - x) / R,
            v = (j + 0.5 - y) / (R * long),
            m = smooth(1.05, 0.72, Math.hypot(u, v)) * force,
            o = at(i, j) * 4;
          if (m * 255 <= px[o + 2]) continue;
          px[o] = 128 + u * m * 118;
          px[o + 1] = 128 + v * m * 118;
          px[o + 2] = m * 255;
        }
    };
    // the picture has its first row at the foot of the glass
    for (let k = 0; k < 4; k++) {
      let x = ((k + 0.2 + r() * 0.6) * n) / 4,
        lean = 0;
      const top = r() * n,
        long = n * (0.45 + r() * 0.5),
        wide = n * (0.0045 + r() * 0.003);
      for (let s = 0; s < long; s++) {
        const t = s / long;
        lean = lean * 0.96 + (r() - 0.5) * 0.09;
        x += lean;
        const w = wide * (1.25 - 0.55 * t);
        if (r() < 0.985)
          for (let i = -Math.ceil(w); i <= w; i++) {
            const u = (i + 0.5) / w,
              m = smooth(1.05, 0.5, Math.abs(u)) * 0.75,
              o = at(Math.round(x) + i, Math.round(top + s)) * 4;
            if (m * 255 > px[o + 2]) {
              px[o] = 128 + u * m * 110;
              px[o + 2] = m * 255;
            }
          }
        for (let i = -Math.ceil(w * 3); i <= w * 3; i++) swept[at(Math.round(x) + i, Math.round(top + s))] = 1;
        if (s === 0) lens(x, top, wide * 2, 1.5);
      }
    }
    for (const [many, R0, R1] of [
      [9, 0.011, 0.015],
      [34, 0.006, 0.009],
      [95, 0.0026, 0.0042],
    ])
      for (let k = 0; k < many; k++) {
        const x = r() * n,
          y = r() * n;
        if (swept[at(Math.round(x), Math.round(y))]) continue;
        lens(x, y, Math.max(0.9, (R0 + (R1 - R0) * r()) * n), 1 + r() * 0.3);
      }
  }));
}

let cloth: DataTexture | null = null;
/** How many times steeper than life the slopes of `crumple` are written: thin cloth is nearly flat, and eight bits would make stairs of it. */
export const CRUMPLE = 6;
/** Normals of 90 centimetres of thin cloth that has lived folded in a bag: the sharp lines of the folds, one up and one down, cloth that bellies between them, and here and there the small creases of whoever stuffed it in. */
export function crumple() {
  if (cloth) return cloth;
  const n = pack.small ? 128 : 512,
    belly = clouds(n, 3, 2, 51),
    small = clouds(n, 7, 2, 67),
    some = clouds(n, 2, 2, 83),
    bend = clouds(n, 4, 2, 29),
    h = new Float32Array(n * n),
    step = 900 / n;
  // in millimetres. A fold is a cusp: steep where the cloth was pressed, forgotten two fingers away. No two are as sharp, none is straight
  const fold = (d: number, deep: number, wide: number) => deep * Math.exp(-Math.abs(d) / wide);
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const o = j * n + i,
        u = i / n,
        v = j / n,
        w = (bend[o] - 0.5) * 0.03,
        k = 0.35 + 1.3 * some[o];
      let y = 5.5 * belly[o];
      for (const [q, at, deep, wide] of [
        [u, 0.22, 1.3, 13],
        [u, 0.71, -1.1, 11],
        [v, 0.31, 1.2, 12],
        [v, 0.83, -1.4, 14],
      ]) {
        let d = q + w - at;
        d -= Math.round(d);
        y += fold(d * 900, deep * k, wide);
      }
      h[o] = y + 0.9 * smooth(0.52, 0.72, some[o]) * (1 - Math.abs(2 * small[o] - 1)) ** 4;
    }
  const at = (i: number, j: number) => h[((j + n) % n) * n + ((i + n) % n)],
    k = CRUMPLE / (2 * step);
  return (cloth = sheet(n, (px) => {
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        const o = (j * n + i) * 4,
          x = (at(i - 1, j) - at(i + 1, j)) * k,
          y = (at(i, j - 1) - at(i, j + 1)) * k,
          l = Math.hypot(x, y, 1);
        px[o] = 127.5 + (127 * x) / l;
        px[o + 1] = 127.5 - (127 * y) / l;
        px[o + 2] = 127.5 + 127 / l;
        px[o + 3] = 255;
      }
  }));
}
