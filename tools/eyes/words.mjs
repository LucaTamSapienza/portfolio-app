// The pages without 3D: the day in words and the wrong turn, photographed whole, wide and on a phone, with and without scripts.
//   node tools/eyes/words.mjs [--out=folder]      needs a finished `npm run build`
import { spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
import { chromium } from "playwright-core";

const out = process.argv.find((a) => a.startsWith("--out="))?.slice(6) ?? ".lavoro/foto/occhi",
  port = 5500 + Math.floor(Math.random() * 300),
  url = `http://localhost:${port}/`;
mkdirSync(out, { recursive: true });
const server = spawn("npx", ["vite", "preview", "--port", String(port), "--strictPort", "--logLevel", "error"], {
  stdio: ["ignore", "inherit", "inherit"],
});
for (let i = 0; i < 80; i++) {
  try {
    if ((await fetch(url)).ok) break;
  } catch {
    /* not yet */
  }
  await new Promise((r) => setTimeout(r, 150));
}
const browser = await chromium.launch({ channel: "chrome", headless: true }),
  sizes = { wide: { width: 1440, height: 900 }, phone: { width: 390, height: 844 } };
let wrong = 0;
const check = (ok, what) => {
  console.log(`${ok ? "ok   " : "WRONG"} ${what}`);
  if (!ok) wrong++;
};
try {
  for (const [name, viewport] of Object.entries(sizes))
    for (const js of [true, false]) {
      const ctx = await browser.newContext({
          viewport,
          deviceScaleFactor: 1,
          javaScriptEnabled: js,
          isMobile: name === "phone",
          hasTouch: name === "phone",
        }),
        page = await ctx.newPage(),
        asked = [];
      page.on("request", (r) => asked.push(new URL(r.url()).pathname));
      await page.goto(js ? `${url}#text` : url, { waitUntil: "load" });
      await page.waitForTimeout(300);
      const id = `words-${name}${js ? "" : "-noscript"}`;
      check(await page.locator("#text h1").isVisible(), `${id}: the words are there`);
      check((await page.locator("#text dl a").count()) === 8, `${id}: eight works`);
      check(!asked.some((p) => /levels|actors/.test(p)), `${id}: the city is not downloaded`);
      check((await page.locator("#text .back").isVisible()) === js, `${id}: the way back ${js ? "is there" : "is hidden"}`);
      await page.screenshot({ path: `${out}/${id}-top.jpg`, type: "jpeg", quality: 88 });
      if (!js) {
        await ctx.close();
        continue;
      } // without scripts there is nothing to measure with
      // the page scrolls inside itself: let it stand at its full height for one picture
      const wide = await page
        .locator("#text")
        .evaluate((e) => e.scrollWidth - e.clientWidth)
        .catch(() => 0);
      check(wide <= 0, `${id}: nothing sticks out sideways`);
      await page.addStyleTag({
        content:
          "html,body{height:auto!important;overflow:visible!important}#text{position:static!important;overflow:visible!important}#text .back{position:absolute!important}",
      });
      await page.screenshot({ path: `${out}/${id}.jpg`, type: "jpeg", quality: 82, fullPage: true });
      await page.goto(`${url}404.html`);
      const has = await page.locator("h1").textContent();
      check(has === "Wrong turn.", `${id}: the wrong turn says so (${has})`);
      await page.screenshot({ path: `${out}/lost-${name}.jpg`, type: "jpeg", quality: 88 });
      await ctx.close();
    }
} finally {
  await browser.close();
  server.kill();
}
process.exit(wrong ? 1 : 0);
