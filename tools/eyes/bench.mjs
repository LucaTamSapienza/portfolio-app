// Pictures from a bench page, one per query, side by side in one file.
// node tools/eyes/bench.mjs dev/luca.html out.png 480x720 "clip=ride" "clip=ride&light=dusk"
import { chromium } from "playwright-core";
import sharp from "sharp";
import { dev } from "./server.mjs";
const [page_, out, size, ...queries] = process.argv.slice(2),
  [W, H] = size.split("x").map(Number),
  server = await dev(),
  url = server.url;
const browser = await chromium.launch({
  channel: "chrome",
  headless: true,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--use-angle=metal", "--hide-scrollbars"],
});
let bad = 0;
try {
  const tiles = [];
  for (const q of queries) {
    const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    page.on("console", (m) => {
      if (["error", "warning"].includes(m.type())) console.log(m.type(), m.text().slice(0, 500));
    });
    page.on("pageerror", (e) => {
      bad++;
      console.log("crash", String(e.stack ?? e).slice(0, 700));
    });
    await page.goto(url + page_ + "?" + q);
    await page
      .waitForFunction(() => window.ready, null, { timeout: 40000 })
      .catch((e) => {
        bad++;
        console.log("never ready", q, e.message.slice(0, 80));
      });
    tiles.push(await page.screenshot({ type: "png" }));
    const info = await page.evaluate(
      () => window.info?.render && { calls: window.info.render.drawCalls, triangles: window.info.render.triangles },
    );
    console.log("SHOT", q, JSON.stringify(info));
    await page.close();
  }
  await sharp({ create: { width: W * tiles.length, height: H, channels: 3, background: "#000" } })
    .composite(tiles.map((input, i) => ({ input, left: i * W, top: 0 })))
    .png()
    .toFile(out);
} finally {
  await browser.close();
  await server.close();
}
process.exit(bad ? 1 : 0);
