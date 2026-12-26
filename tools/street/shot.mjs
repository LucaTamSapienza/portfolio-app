// Pictures of a finished place, one Chrome for all of them.  node tools/street/shot.mjs OUTDIR name "query" [name "query" ...]
// The dev server is started here and closed at the end.
import { chromium } from "playwright-core";
import { createServer } from "vite";
import { mkdirSync } from "node:fs";
const [out, ...rest] = process.argv.slice(2),
  W = +(process.env.W ?? 1280),
  H = +(process.env.H ?? 720);
mkdirSync(out, { recursive: true });
const server = await createServer({ server: { port: 0, strictPort: false, hmr: false, watch: null }, logLevel: "error" });
await server.listen();
const url = server.resolvedUrls.local[0];
const browser = await chromium.launch({
  channel: "chrome",
  headless: true,
  args: ["--enable-unsafe-webgpu", "--enable-gpu", "--use-angle=metal", "--ignore-gpu-blocklist", "--hide-scrollbars"],
});
let bad = 0;
try {
  for (let i = 0; i < rest.length; i += 2) {
    const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 }),
      log = [];
    page.on("response", (r) => {
      if (r.status() >= 400) {
        log.push(`${r.status()} ${r.url().replace(url, "/")}`);
        if (/\.ts/.test(r.url()))
          page
            .evaluate(() => {
              window.failed = "module failed";
            })
            .catch(() => {});
      }
    });
    page.on("console", (m) => {
      if (["error", "warning"].includes(m.type())) log.push(m.text().slice(0, 600));
    });
    page.on("pageerror", (e) => {
      log.push(String(e.stack ?? e).slice(0, 600));
      page
        .evaluate((m) => {
          window.failed = m;
        }, String(e))
        .catch(() => {});
    });
    await page.goto(`${url}${process.env.PAGE ?? "tools/street/view.html"}?${rest[i + 1]}`);
    const ok = await page
      .waitForFunction(() => window.done || window.failed, null, { timeout: 40000 })
      .then(
        () => true,
        () => false,
      );
    await page.screenshot({ path: `${out}/${rest[i]}.png` });
    const s = await page.evaluate(() => window.stats ?? window.failed);
    if (!ok || typeof s === "string") bad++;
    console.log(rest[i], ok ? "" : "TIMEOUT", JSON.stringify(s));
    [...new Set(log)].slice(0, 6).forEach((l) => console.log("  !", l));
    await page.close();
  }
} finally {
  await browser.close();
  await server.close();
}
process.exit(bad ? 1 : 0);
