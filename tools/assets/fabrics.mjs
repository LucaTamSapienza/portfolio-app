// The weave of each cloth in one small tile: normal in red and green, brightness of the thread in blue.
// node tools/assets/fabrics.mjs <folder with *_normal.png and *_detail.png> <out folder>
import sharp from "sharp";
import { mkdirSync, statSync } from "node:fs";
const [src, out] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
for (const n of ["knit", "denim", "ballistic", "webbing", "leather"]) {
  const S = 512,
    raw = (f) => sharp(`${src}/${n}_${f}.png`).resize(S, S).removeAlpha().toColourspace("srgb").raw().toBuffer({ resolveWithObject: true });
  const [a, b] = await Promise.all([raw("normal"), raw("detail")]),
    px = Buffer.alloc(S * S * 3),
    ca = a.info.channels,
    cb = b.info.channels;
  for (let i = 0; i < S * S; i++) {
    px[i * 3] = a.data[i * ca];
    px[i * 3 + 1] = a.data[i * ca + 1];
    px[i * 3 + 2] = b.data[i * cb];
  }
  const f = `${out}/${n}.webp`;
  await sharp(px, { raw: { width: S, height: S, channels: 3 } })
    .webp({ quality: 90, smartSubsample: true })
    .toFile(f);
  console.log("FABRIC", n, (statSync(f).size / 1024) | 0, "KB");
}
