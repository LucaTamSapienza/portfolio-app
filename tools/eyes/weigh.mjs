// What a visit costs before the first frame: megabytes by kind, shaders by size, and how long the page stands still.
//   node tools/eyes/weigh.mjs [place] [--q=high] [--phone] [--webgl] [--url=...] [--dist=dist --assets=folder]
import { chromium } from "playwright-core";
import { serve } from "./server.mjs";
setTimeout(() => {
  console.log("stuck: stopped after 90 s");
  process.exit(1);
}, 90000).unref();
const opt = Object.fromEntries(
    process.argv
      .slice(2)
      .filter((a) => a.startsWith("--"))
      .map((a) => {
        const [k, v] = a.slice(2).split("=");
        return [k, v ?? true];
      }),
  ),
  place = process.argv.slice(2).find((a) => !a.startsWith("--")) ?? "borgata";
const server = await serve(opt),
  url = server.url;
process.on("uncaughtException", (e) => {
  console.log("failed", e);
  void server.close();
  process.exit(1);
});
const b = await chromium.launch({
  channel: "chrome",
  headless: true,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--use-angle=metal", "--mute-audio"],
});
const ctx = await b.newContext({
    viewport: opt.phone ? { width: 390, height: 844 } : { width: 1512, height: 945 },
    deviceScaleFactor: opt.phone ? 3 : 2,
    hasTouch: !!opt.phone,
    isMobile: !!opt.phone,
  }),
  p = await ctx.newPage();
p.setDefaultTimeout(40000);
p.on("console", (m) => ["error", "warning"].includes(m.type()) && console.log(m.type(), m.text().slice(0, 400)));
p.on("pageerror", (e) => console.log("crash", String(e).slice(0, 500)));
const files = [];
let open = true;
p.on("response", async (r) => {
  if (!open) return;
  const path = new URL(r.url()).pathname;
  if (/^\/(src|node_modules|@)/.test(path)) return;
  try {
    files.push([(await r.body()).length, path]);
  } catch {
    /* streamed */
  }
});
await p.addInitScript(() => {
  const w = (window.weigh = { pipes: [], code: [], stalls: [], bytes: 0 }),
    D = window.GPUDevice?.prototype;
  let last = performance.now();
  setInterval(() => {
    const n = performance.now();
    if (n - last > 150) w.stalls.push([Math.round(last), Math.round(n - last)]);
    last = n;
  }, 20);
  if (!D) return;
  for (const k of ["createRenderPipeline", "createRenderPipelineAsync"]) {
    const o = D[k];
    D[k] = function (d) {
      const t = performance.now(),
        r = o.call(this, d);
      w.pipes.push([k.endsWith("Async") ? "A" : "S", d.label ?? "", +(performance.now() - t).toFixed(1), Math.round(t)]);
      return r;
    };
  }
  const S = D.createShaderModule;
  D.createShaderModule = function (d) {
    w.code.push([d.label ?? "", d.code.length]);
    if (window.keepCode) (window.codes ??= []).push([d.label ?? "", d.code]);
    return S.call(this, d);
  };
});
if (opt.dump)
  await p.addInitScript(() => {
    window.keepCode = true;
  });
const t0 = Date.now(),
  q = new URL(url);
q.searchParams.set("at", place);
if (opt.q) q.searchParams.set("q", opt.q);
if (opt.webgl) q.searchParams.set("webgl", "1");
await p.goto(q.href);
await p.waitForFunction(() => window.roma?.started);
const ready = Date.now() - t0;
await p.waitForTimeout(2500);
open = false;
const w = await p.evaluate(() => window.weigh),
  kinds = {};
for (const [n, f] of files) {
  const k = f
    .replace(/^\/assets\//, "")
    .split("/")
    .slice(0, 2)
    .join("/");
  kinds[k] = (kinds[k] ?? 0) + n;
}
const MB = (n) => +(n / 1e6).toFixed(2);
console.log(JSON.stringify({ place, ready, files: files.length, MB: MB(files.reduce((a, f) => a + f[0], 0)) }));
console.log(
  "by kind",
  Object.entries(kinds)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 12)
    .map(([k, n]) => `${k} ${MB(n)}`)
    .join(" | "),
);
console.log(
  "heaviest",
  files
    .sort((a, b) => b[0] - a[0])
    .slice(0, opt.top ?? 14)
    .map(([n, f]) => `${f.replace("/assets/", "")} ${MB(n)}`)
    .join(" | "),
);
const by = {};
for (const [l, n] of w.code) {
  const k = l.replace(/_?\d+$/, "");
  by[k] ??= [0, 0];
  by[k][0]++;
  by[k][1] += n;
}
console.log(
  `pipelines ${w.pipes.length} (sync ${w.pipes.filter((x) => x[0] === "S").length}) modules ${w.code.length} code ${Math.round(w.code.reduce((a, c) => a + c[1], 0) / 1000)}k`,
);
console.log(
  "modules",
  Object.entries(by)
    .sort((a, b) => b[1][1] - a[1][1])
    .slice(0, 26)
    .map(([k, [n, s]]) => `${k}×${n} ${Math.round(s / 1000)}k`)
    .join(" | "),
);
console.log("stalls [at, ms]", JSON.stringify(w.stalls));
if (opt.dump) {
  const { writeFileSync, mkdirSync } = await import("node:fs");
  mkdirSync(opt.dump, { recursive: true });
  (await p.evaluate(() => window.codes)).forEach(([l, c], i) =>
    writeFileSync(`${opt.dump}/${String(i).padStart(3, "0")}-${l.replace(/[^\w.]+/g, "_")}.wgsl`, c),
  );
  writeFileSync(`${opt.dump}/pipes.json`, JSON.stringify(w.pipes));
}
await b.close();
void server.close();
process.exit(0);
