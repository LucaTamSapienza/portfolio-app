// Records the game without playing it: node tools/sound/record.mjs <out dir> [name ...]      (all the takes of takes.mjs, or some)
// Needs a dev server: --url=http://localhost:5343/   --secs=150 makes them longer, to look for repetitions.   Three takes at a time, each in its own page.
import { spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { chromium } from "playwright-core";
import { TAKES } from "./takes.mjs";

const args = process.argv.slice(2),
  url = args.find((a) => a.startsWith("--url="))?.slice(6) ?? "http://localhost:5343/",
  secs = +(args.find((a) => a.startsWith("--secs="))?.slice(7) ?? 0),
  [out, ...only] = args.filter((a) => !a.startsWith("--"));
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", args: ["--disable-gpu", "--mute-audio"] }),
  list = Object.entries(TAKES)
    .filter(([n]) => !only.length || only.some((o) => n.startsWith(o)))
    .map(([n, o]) => [n, secs ? { ...o, secs } : o]);
const work = async () => {
  for (let q; (q = list.shift()); ) {
    const [n, o] = q,
      t0 = Date.now(),
      page = await browser.newPage();
    page.on("pageerror", (e) => console.log(n, "crash:", String(e).slice(0, 300)));
    try {
      await page.goto(`${url}tools/sound/listen.html`);
      await page.waitForFunction(() => window.take, null, { timeout: 20000 });
      const r = JSON.parse(await page.evaluate((o) => window.take(o), o));
      const f = `${out}/${n}.m4a`;
      spawnSync(
        "ffmpeg",
        ["-v", "error", "-y", "-f", "s16le", "-ar", String(r.rate), "-ac", "2", "-i", "-", "-c:a", "aac_at", "-b:a", "160k", f],
        { input: Buffer.from(r.pcm, "base64") },
      );
      writeFileSync(`${out}/${n}.json`, JSON.stringify(r.log));
      console.log(
        `${n}: ${o.secs} s in ${((Date.now() - t0) / 1000).toFixed(1)} s, clipped ${r.clipped}, files ${r.loaded.length}${r.errors.length ? `\n${r.errors.join("\n")}` : ""}`,
      );
    } catch (e) {
      if (/navigation/.test(String(e)) && !o.again) list.push([n, { ...o, again: true }]);
      else console.log(n, "failed:", String(e).slice(0, 400));
    }
    await page.close();
  }
};
await Promise.all([work(), work(), work()]);
await browser.close();
