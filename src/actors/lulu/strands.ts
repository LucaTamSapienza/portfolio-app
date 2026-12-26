import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGBAFormat, UnsignedByteType } from "three";

/**
 * A tile seen from above the skin: every strand is a small cone.
 * R how high the hair still exists at this texel, G a random number per strand, B a softer, wider height for the tufts.
 * Made in memory, so it costs nothing to download, and once: her coat, his hair and the other cat share it.
 */
let made: DataTexture | null = null;
export function strandTexture(size = 512, cells = 128): DataTexture {
  if (made) return made;
  let seed = 7;
  const rnd = () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const n = cells * cells;
  const px = new Float32Array(n),
    py = new Float32Array(n),
    tall = new Float32Array(n),
    id = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    px[i] = (i % cells) + 0.5 + (rnd() - 0.5) * 0.9;
    py[i] = Math.floor(i / cells) + 0.5 + (rnd() - 0.5) * 0.9;
    // most hairs reach about the same height, a few guard hairs stand above them
    tall[i] = 0.55 + 0.35 * rnd() + (rnd() > 0.86 ? 0.1 : 0);
    id[i] = rnd();
  }
  const data = new Uint8Array(size * size * 4);
  const k = cells / size;
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const u = (x + 0.5) * k,
        v = (y + 0.5) * k,
        cx = Math.floor(u),
        cy = Math.floor(v);
      let best = 0,
        who = 0,
        soft = 0;
      for (let j = -1; j <= 1; j++)
        for (let i = -1; i <= 1; i++) {
          const wx = (cx + i + cells) % cells,
            wy = (cy + j + cells) % cells,
            c = wy * cells + wx;
          let dx = px[c] - u,
            dy = py[c] - v;
          dx -= Math.round(dx / cells) * cells;
          dy -= Math.round(dy / cells) * cells;
          const d = Math.hypot(dx, dy),
            h = tall[c] * Math.max(0, 1 - Math.pow(d / 0.95, 1.6));
          if (h > best) {
            best = h;
            who = id[c];
          }
          soft = Math.max(soft, tall[c] * Math.max(0, 1 - d / 1.5));
        }
      const o = (y * size + x) * 4;
      data[o] = best * 255;
      data[o + 1] = who * 255;
      data[o + 2] = soft * 255;
      data[o + 3] = 255;
    }
  const t = new DataTexture(data, size, size, RGBAFormat, UnsignedByteType);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  t.name = "strands";
  t.userData.shared = true;
  return (made = t);
}
