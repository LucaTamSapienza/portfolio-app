// Two pictures one above the other, and how far apart they are:  node tools/eyes/pair.mjs before.jpg after.jpg out.jpg [left,top,width,height]
import sharp from "sharp";
const [a, b, out, crop] = process.argv.slice(2);
const W = 1512,
  H = 945;
const [l, t, w, h] = crop ? crop.split(",").map(Number) : [0, 0, W, H],
  one = (f) => sharp(f).resize(W, H).extract({ left: l, top: t, width: w, height: h }).toBuffer();
const [x, y] = await Promise.all([one(a), one(b)]),
  rx = await sharp(x).raw().toBuffer(),
  ry = await sharp(y).raw().toBuffer();
let e = 0;
for (let i = 0; i < rx.length; i++) e += (rx[i] - ry[i]) ** 2;
console.log(out, "PSNR", (10 * Math.log10(65025 / (e / rx.length))).toFixed(1));
await sharp({ create: { width: w, height: h * 2 + 6, channels: 3, background: "#f0f" } })
  .composite([
    { input: x, left: 0, top: 0 },
    { input: y, left: 0, top: h + 6 },
  ])
  .jpeg({ quality: 88 })
  .toFile(out);
