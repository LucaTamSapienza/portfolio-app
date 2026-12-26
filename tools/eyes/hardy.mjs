// What visitors do that nobody plans for. One line for each trial, `ok` or `NO`.
//   node tools/eyes/hardy.mjs [webgl] [blind] [away] [turn] [laps] [--phone] [--dist=dist --assets=folder]
//   webgl   the five places without WebGPU        blind   no graphics card at all: the words must be there
//   away    a minute in another tab, then back    turn    the phone is turned around twice
//   laps    three times around the five places: nothing may pile up
import { mkdirSync } from "node:fs";
import { chromium } from "playwright-core";
import { serve } from "./server.mjs";
setTimeout(() => {
  console.log("stuck: stopped after 200 s");
  process.exit(1);
}, 200000).unref();
const argv = process.argv.slice(2),
  opt = Object.fromEntries(
    argv
      .filter((a) => a.startsWith("--"))
      .map((a) => {
        const [k, v] = a.slice(2).split("=");
        return [k, v ?? true];
      }),
  ),
  picks = argv.filter((a) => !a.startsWith("--")),
  does = (n) => !picks.length || picks.includes(n),
  out = opt.out ?? ".lavoro/foto/occhi";
mkdirSync(out, { recursive: true });
const PLACES = ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"],
  GPU = ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--use-angle=metal", "--mute-audio"],
  s = await serve(opt),
  q = opt.q ?? (opt.phone ? "low" : "high");
let bad = 0;
const say = (n, ok, more) => {
  if (!ok) bad++;
  console.log(`${ok ? "ok" : "NO"}  ${n}  ${typeof more === "string" ? more : JSON.stringify(more)}`);
};
const launch = (args = GPU) => chromium.launch({ channel: "chrome", headless: true, args });
const open = async (b, query, wait = true) => {
  const c = await b.newContext({
      viewport: opt.phone ? { width: 390, height: 844 } : { width: 1280, height: 800 },
      deviceScaleFactor: opt.phone ? 3 : 1,
      hasTouch: !!opt.phone,
      isMobile: !!opt.phone,
    }),
    p = await c.newPage();
  p.setDefaultTimeout(60000);
  p.wrong = [];
  p.on("pageerror", (e) => p.wrong.push(String(e).slice(0, 200)));
  p.on("response", (r) => {
    if (r.status() >= 400 && !/stills\//.test(r.url())) p.wrong.push(`${r.status()} ${r.url()}`);
  });
  p.on("console", (m) => {
    if (/Failed to load resource/.test(m.text())) return;
    if (m.type() === "error" || (m.type() === "warning" && /later|warm|pack|THREE/.test(m.text()))) p.wrong.push(m.text().slice(0, 200));
  });
  await p.goto(`${s.url}?${query}`);
  if (wait) {
    await p.waitForFunction(() => window.roma?.started || document.body.classList.contains("no-3d"));
    if (await p.evaluate(() => !window.roma.started)) p.wrong.push("the game gave up");
  }
  return p;
};
const shot = (p, n) => p.screenshot({ path: `${out}/hardy-${n}${opt.phone ? "-phone" : ""}.jpg`, type: "jpeg", quality: 80 }),
  light = (p) =>
    p.evaluate(async () => {
      const c = document.createElement("canvas");
      c.width = c.height = 16;
      const g = c.getContext("2d");
      await new Promise((r) =>
        requestAnimationFrame(() => {
          window.roma.tick(1 / 60);
          g.drawImage(document.querySelector("#game"), 0, 0, 16, 16);
          r();
        }),
      );
      const d = g.getImageData(0, 0, 16, 16).data;
      let t = 0;
      for (let i = 0; i < d.length; i += 4) t += d[i] + d[i + 1] + d[i + 2];
      return Math.round(t / 768);
    });

if (does("webgl")) {
  const b = await launch();
  for (const place of PLACES) {
    const p = await open(b, `at=${place}&q=${q}&webgl=1`);
    await p.waitForTimeout(1200);
    const l = await light(p),
      gl = await p.evaluate(() => !window.roma.stage.webgpu);
    await shot(p, `webgl-${place}`);
    say(`webgl ${place}`, gl && l > 6 && !p.wrong.length, { light: l, wrong: [...new Set(p.wrong)].slice(0, 3) });
    await p.context().close();
  }
  await b.close();
}
if (does("blind")) {
  const b = await launch([
      "--disable-gpu",
      "--disable-3d-apis",
      "--disable-software-rasterizer",
      "--disable-features=WebGPU",
      "--mute-audio",
    ]),
    p = await open(b, "at=borgata", false);
  await p.waitForTimeout(3500);
  const r = await p.evaluate(() => {
    const on = (s) => {
      const e = document.querySelector(s),
        c = e && getComputedStyle(e);
      return !!e && c.display !== "none" && +c.opacity > 0.5;
    };
    return {
      plain: document.body.classList.contains("no-3d"),
      name: on("#who"),
      waiting: on("#wait"),
      words: document.querySelector("#text").hidden ? document.querySelector("#say").textContent : "text",
      street: on("#still"),
    };
  });
  await shot(p, "blind");
  say("no graphics card", r.plain && !r.waiting && (r.words === "text" || (r.name && r.words && r.street)), r);
  await b.close();
}
if (does("away")) {
  const b = await launch(),
    p = await open(b, `at=borgata&q=${q}`);
  await p.evaluate(() => {
    const g = window.roma;
    g.auto = true;
    g.rider.bike.engineOn = true;
  });
  await p.waitForTimeout(3000);
  const see = () =>
      p.evaluate(() => ({ s: window.roma.ride.s, n: window.roma.times.length, worst: Math.max(...window.roma.times.slice(-60)) })),
    hide = (h) =>
      p.evaluate((h) => {
        Object.defineProperty(document, "hidden", { configurable: true, get: () => h });
        Object.defineProperty(document, "visibilityState", { configurable: true, get: () => (h ? "hidden" : "visible") });
        document.dispatchEvent(new Event("visibilitychange"));
      }, h);
  const a = await see();
  await hide(true);
  await p.waitForTimeout(+(opt.away ?? 60) * 1000);
  const c = await see();
  await hide(false);
  await p.waitForTimeout(1500);
  const d = await see();
  say("a minute away", Math.abs(c.s - a.s) < 3 && d.s > c.s + 1 && d.s - c.s < 40 && !p.wrong.length, {
    before: +a.s.toFixed(1),
    away: +c.s.toFixed(1),
    after: +d.s.toFixed(1),
    wrong: p.wrong.slice(0, 3),
  });
  await b.close();
}
if (does("turn")) {
  const b = await launch(),
    p = await open(b, `at=borgata&q=${q}`);
  const sizes = [];
  for (const [w, h] of [
    [844, 390],
    [390, 844],
    [844, 390],
    [1280, 800],
  ]) {
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(500);
    const r = await p.evaluate(() => {
      const c = document.querySelector("#game"),
        k = window.roma.rig.camera;
      return {
        shape: +(c.width / c.height).toFixed(2),
        lens: +k.aspect.toFixed(2),
        page: +(innerWidth / innerHeight).toFixed(2),
        over: document.documentElement.scrollWidth > innerWidth,
      };
    });
    sizes.push(r);
    await shot(p, `turn-${w}`);
  }
  say(
    "turned around",
    sizes.every((r) => Math.abs(r.shape - r.page) < 0.03 && Math.abs(r.lens - r.page) < 0.03 && !r.over) && !p.wrong.length,
    { sizes, wrong: p.wrong.slice(0, 3) },
  );
  await b.close();
}
if (does("laps")) {
  const b = await launch([...GPU, "--js-flags=--expose-gc"]),
    p = await open(b, `at=borgata&q=${q}`),
    rows = [];
  await p.waitForFunction(() => window.roma.pack.quiet);
  // every picture and every shape on the card carries the lap it arrived in: whoever is still there a whole day later has been forgotten, and gets called by name
  await p.evaluate(() => {
    const g = window.roma,
      r = g.stage.renderer,
      live = (window.live = new Map());
    g.manual = true;
    window.lap = 0;
    const size = (t) => {
      const i = t.image ?? {};
      return `${t.isDepthTexture ? "depth " : t.isRenderTargetTexture ? "target " : ""}${t.isDataTexture ? "data " : ""}${t.isCompressedTexture ? "ktx " : ""}${t.isCubeTexture ? "cube " : ""}${i.width ?? "?"}x${i.height ?? "?"}${i.depth > 1 ? `x${i.depth}` : ""}`;
    };
    const born = (o, what) => live.set(o, { lap: window.lap, place: window.where, what }),
      I = r.info,
      make = I.createTexture.bind(I),
      drop = I.destroyTexture.bind(I);
    I.createTexture = (t, o) => {
      born(t, `picture ${t.name || "?"} ${size(t)}`);
      make(t, o);
    };
    I.destroyTexture = (t) => {
      live.delete(t);
      drop(t);
    };
    const G = r._geometries,
      first = G.initGeometry.bind(G),
      draw = G.updateForRender.bind(G);
    let who = null;
    G.updateForRender = (o) => {
      who = o.object;
      draw(o);
    };
    G.initGeometry = (q) => {
      const path = [];
      for (let n = who; n && path.length < 4; n = n.parent) path.push(n.name || n.type);
      born(q, `shape ${q.name || "?"} of ${path.join(" < ")}`);
      q.addEventListener("dispose", () => live.delete(q));
      first(q);
    };
  });
  for (let lap = 0; lap < 3; lap++)
    for (const place of PLACES) {
      const r = await p.evaluate(
        async ([place, lap]) => {
          window.lap = lap;
          window.where = place;
          const g = window.roma;
          let on = true;
          const go = (async () => {
            while (on) {
              await g.simulate(0.1);
              await new Promise((r) => setTimeout(r, 0));
            }
          })();
          await g.jump(place);
          on = false;
          await go;
          for (let i = 0; i < 1200 && !g.pack.quiet; i++) await new Promise((r) => setTimeout(r, 10));
          for (let i = 0; i < 4; i++) g.tick(1 / 60);
          await new Promise((r) => setTimeout(r, 60));
          window.gc?.();
          const m = g.stage.renderer.info.memory;
          return {
            gpu: Math.round((m.total ?? 0) / 1e6),
            textures: m.textures,
            geometries: m.geometries,
            programs: m.programs,
            heap: Math.round(performance.memory.usedJSHeapSize / 1e6),
          };
        },
        [place, lap],
      );
      rows.push(r);
      console.log(`    lap ${lap + 1} ${place} ${JSON.stringify(r)}`);
    }
  const left = await p.evaluate(() => {
    const n = {};
    for (const v of window.live.values())
      if (v.lap === 1) {
        const k = `${v.place}: ${v.what}`;
        n[k] = (n[k] ?? 0) + 1;
      }
    return Object.entries(n).sort((a, b) => b[1] - a[1]);
  });
  for (const [k, n] of left.slice(0, 60)) console.log(`    left behind ${n} x ${k}`);
  const grow = PLACES.map((n, i) => ({
    place: n,
    gpu: rows[10 + i].gpu - rows[5 + i].gpu,
    textures: rows[10 + i].textures - rows[5 + i].textures,
    geometries: rows[10 + i].geometries - rows[5 + i].geometries,
    heap: rows[10 + i].heap - rows[5 + i].heap,
  }));
  say("three days in a row", grow.every((g) => g.gpu < 2 && g.textures < 6 && g.geometries < 6 && g.heap < 12) && !p.wrong.length, {
    grow,
    wrong: [...new Set(p.wrong)].slice(0, 4),
  });
  await b.close();
}
await s.close();
process.exit(bad ? 1 : 0);
