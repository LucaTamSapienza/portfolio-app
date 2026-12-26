// Who draws what in one frame: triangles and calls by object, for every pass.
//   node tools/eyes/census.mjs borgata:0 borgata:200 colosseo:100 [--phone] [--q=low] [--webgl] [--top=12] [--wait=seconds, for what gets lighter while riding]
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
        const [k, v] = a.slice(2).split("=");
        return [k, v ?? true];
      }),
  ),
  spots = argv.filter((a) => !a.startsWith("--")),
  s = await serve(opt);
const b = await chromium.launch({
  channel: "chrome",
  headless: true,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--use-angle=metal", "--mute-audio"],
});
const c = await b.newContext({
    viewport: opt.phone ? { width: 390, height: 844 } : { width: 1512, height: 945 },
    deviceScaleFactor: opt.phone ? 3 : 2,
    hasTouch: !!opt.phone,
    isMobile: !!opt.phone,
  }),
  p = await c.newPage();
p.setDefaultTimeout(60000);
p.on("pageerror", (e) => console.log("crash", String(e.stack ?? e).slice(0, 600)));
let here = null;
for (const spot of spots) {
  const [place, at = "0"] = spot.split(":");
  if (place !== here) {
    const u = new URL(s.url);
    u.searchParams.set("at", place);
    u.searchParams.set("q", opt.q ?? (opt.phone ? "low" : "high"));
    if (opt.webgl) u.searchParams.set("webgl", "1");
    await p.goto(u.href);
    await p.waitForFunction(() => window.roma?.started);
    await p.waitForFunction(() => window.roma.pack.quiet);
    here = place;
  }
  await p.evaluate((s) => {
    window.roma.manual = true;
    window.roma.stand(+s);
  }, at);
  if (opt.wait) await p.waitForTimeout(+opt.wait * 1000);
  const r = await p.evaluate(async () => {
    const g = window.roma,
      R = g.stage.renderer,
      B = R.backend,
      was = B.draw,
      seen = {},
      pass = {};
    await g.simulate(1.5);
    for (let i = 0; i < 8; i++) {
      g.tick(1 / 60);
      await new Promise((r) => requestAnimationFrame(r));
    }
    const name = (o) => {
      let n = o.name,
        q = o;
      while (q && (!n || /^(mesh|merged|)$/i.test(n))) {
        q = q.parent;
        n = q?.name;
      }
      const up = o.parent?.name && o.parent.name !== n ? `${o.parent.name}/` : "";
      return `${up}${n || o.type}·${o.material?.name || o.material?.type}`;
    };
    B.draw = function (ro, info) {
      const d = ro.getDrawParameters?.(),
        n = d ? (d.vertexCount / 3) * d.instanceCount : 0,
        q = ro.context?.renderTarget,
        t = q ? `${q.isCubeRenderTarget ? "cube " : ""}${q.texture?.name || q.depthTexture?.name || ""} ${q.width}x${q.height}` : "screen",
        k = `${ro.passId ?? ""}${t}`,
        w = name(ro.object);
      (pass[k] ??= [0, 0])[0]++;
      pass[k][1] += n;
      const e = (seen[`${k} | ${w}`] ??= [0, 0]);
      e[0]++;
      e[1] += n;
      return was.call(this, ro, info);
    };
    g.tick(1 / 60);
    B.draw = was;
    return { pass, seen, info: g.state };
  });
  console.log(`== ${spot} ${r.info.tier} calls ${r.info.calls} tris ${r.info.tris}`);
  const row = ([k, [n, t]]) => `${k} ${n}× ${Math.round(t / 100) / 10}k`;
  console.log("passes", Object.entries(r.pass).map(row).join(" ; "));
  const l = Object.entries(r.seen);
  console.log(
    "tris\n  " +
      l
        .sort((a, b) => b[1][1] - a[1][1])
        .slice(0, +(opt.top ?? 14))
        .map(row)
        .join("\n  "),
  );
  console.log(
    "calls\n  " +
      l
        .sort((a, b) => b[1][0] - a[1][0])
        .slice(0, +(opt.top ?? 14))
        .map(row)
        .join("\n  "),
  );
}
await b.close();
await s.close();
process.exit(0);
