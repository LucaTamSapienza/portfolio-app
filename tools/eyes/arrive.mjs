// What a first visitor goes through: seconds and megabytes, as they come through the wire, until the scooter can be ridden.
//   node tools/eyes/arrive.mjs [place] [--phone] [--q=low] [--mbit=30] [--ping=40] [--slow=4] [--webgl] [--dist=dist] [--assets=...] [--url=...] [--after=8] [--top=30]
// Always an empty cache. `--slow` makes the processor that many times slower, `--after` waits for what comes later.
import { chromium } from "playwright-core";
import { serve } from "./server.mjs";
setTimeout(() => {
  console.log("stuck: stopped after 90 s");
  process.exit(1);
}, 90000).unref();
const argv = process.argv.slice(2),
  opt = Object.fromEntries(
    argv
      .filter((a) => a.startsWith("--"))
      .map((a) => {
        const [k, ...v] = a.slice(2).split("=");
        return [k, v.join("=") || true];
      }),
  ),
  place = argv.find((a) => !a.startsWith("--"));
const s = await serve(opt),
  b = await chromium.launch({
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
  p = await ctx.newPage(),
  cdp = await ctx.newCDPSession(p),
  wire = new Map(),
  names = new Map();
let bad = 0;
p.setDefaultTimeout(45000);
p.on("console", (m) => {
  if (["error", "warning"].includes(m.type())) console.log(m.type(), m.text().slice(0, 300));
});
p.on("pageerror", (e) => {
  bad++;
  console.log("crash", String(e.stack ?? e).slice(0, 500));
});
await cdp.send("Network.enable");
await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
if (opt.mbit)
  await cdp.send("Network.emulateNetworkConditions", {
    offline: false,
    latency: +(opt.ping ?? 40),
    downloadThroughput: (+opt.mbit * 1e6) / 8,
    uploadThroughput: 1.25e6,
  });
if (opt.slow) await cdp.send("Emulation.setCPUThrottlingRate", { rate: +opt.slow });
cdp.on("Network.requestWillBeSent", (e) => names.set(e.requestId, e.request.url));
let t0 = 0;
cdp.on("Network.loadingFinished", (e) => {
  const u = names.get(e.requestId) ?? "";
  if (u.startsWith("http")) wire.set(e.requestId, [Date.now() - t0, e.encodedDataLength, new URL(u).pathname]);
});
await p.addInitScript(() => {
  window.seen = { stalls: [] };
  let last = performance.now();
  setInterval(() => {
    const n = performance.now();
    if (n - last > 120) window.seen.stalls.push([Math.round(last), Math.round(n - last)]);
    last = n;
  }, 16);
  new PerformanceObserver((l) => {
    for (const e of l.getEntries()) window.seen.picture = Math.round(e.startTime);
  }).observe({ type: "largest-contentful-paint", buffered: true });
});
const q = new URL(s.url);
if (place) q.searchParams.set("at", place);
for (const k of ["q", "webgl"]) if (opt[k]) q.searchParams.set(k, opt[k] === true ? "1" : opt[k]);
t0 = Date.now();
await p.goto(q.href, { waitUntil: "commit" });
await p.waitForFunction(() => window.roma?.started || document.body.classList.contains("no-3d"), null, { polling: 30 });
if (await p.evaluate(() => !window.roma.started)) {
  console.log("NO  the game gave up");
  await b.close();
  process.exit(1);
}
const ready = Date.now() - t0,
  MB = (l) => +(l.reduce((a, x) => a + x[1], 0) / 1e6).toFixed(2),
  before = [...wire.values()];
await p.waitForTimeout(+(opt.after ?? 1) * 1000);
const all = [...wire.values()],
  st = await p.evaluate(() => ({
    ...window.seen,
    tier: window.roma.stage.tier.name,
    gpu: window.roma.stage.webgpu,
    calls: window.roma.state.calls,
    tris: window.roma.state.tris,
  }));
console.log(
  JSON.stringify({
    place: place ?? "borgata",
    tier: st.tier,
    webgpu: st.gpu,
    picture: st.picture,
    ready,
    MB: MB(before),
    files: before.length,
    laterMB: +(MB(all) - MB(before)).toFixed(2),
    calls: st.calls,
    tris: st.tris,
    bad,
  }),
);
console.log("stalls [at, ms]", JSON.stringify(st.stalls));
if (opt.top)
  console.log(
    "before the ride:",
    before
      .sort((a, c) => c[1] - a[1])
      .slice(0, +opt.top)
      .map(([t, n, f]) => `${f.replace("/assets/", "")} ${(n / 1000).toFixed(0)}k@${t}`)
      .join(" | "),
  );
await b.close();
s.close();
process.exit(bad ? 1 : 0);
