// The eyes: opens the game in the real Chrome on the real GPU, plays it alone, takes pictures and films, and measures.
//   node tools/eyes/run.mjs shots borgata:40 borgata:200 sanlorenzo   pictures at distances along the route
//   node tools/eyes/run.mjs ride borgata 40                           forty seconds of real riding, measured
//   node tools/eyes/run.mjs scenes mural storm                        moments prepared in scenes.mjs
//   node tools/eyes/run.mjs tries borgata:0 a "" b "g.stage.look.bloom.value=.1"   one view, changed on the fly
//   node tools/eyes/run.mjs film borgata:0 20                         twenty seconds of video, frame by frame
//   node tools/eyes/run.mjs reel borgata:0 30 --every=1.5 --skip       the ride alone, one picture every second and a half: how it is filmed
//   node tools/eyes/run.mjs share borgata:60                          the picture that travels with the link
//   node tools/eyes/run.mjs tour                                      the whole day by itself, start to end, measured
// Options: --ride (shots: in motion)  --phone  --calm (less motion)  --vsync (at the pace of a screen)  --size=1512x945  --dpr=2  --dense (pictures with every pixel of the screen)  --q=high  --webgl  --url=https://...  --dist=dist --assets=folder (the finished site)  --out=folder  --name=prefix  --fps=30
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { chromium } from "playwright-core";
import { serve } from "./server.mjs";

const argv = process.argv.slice(2),
  opt = Object.fromEntries(
    argv
      .filter((a) => a.startsWith("--"))
      .map((a) => {
        const [k, ...v] = a.slice(2).split("=");
        return [k, v.join("=") || true];
      }),
  );
const [cmd = "shots", ...rest] = argv.filter((a) => !a.startsWith("--"));
const phone = !!opt.phone,
  [W, H] = (opt.size ?? (phone ? "390x844" : "1512x945")).split("x").map(Number),
  dpr = +(opt.dpr ?? (phone ? 3 : 2)),
  out = opt.out ?? ".lavoro/foto/occhi",
  name = opt.name === true ? "" : (opt.name ?? "");
mkdirSync(out, { recursive: true });

const server = await serve(opt),
  url = server.url;
const args = [
  "--enable-unsafe-webgpu",
  "--ignore-gpu-blocklist",
  "--enable-gpu-rasterization",
  "--use-angle=metal",
  "--autoplay-policy=no-user-gesture-required",
  ...(opt.vsync ? [] : ["--disable-frame-rate-limit"]),
  "--mute-audio",
  "--hide-scrollbars",
];
const browser = await chromium.launch({ channel: "chrome", headless: !opt.head, args });
const stop = async (code = 0) => {
  try {
    await browser.close();
  } catch {
    /* gone */
  }
  await server.close();
  process.exit(code);
};
browser.on("disconnected", () => process.exit(1));
/* a browser that dies takes its questions with it: nobody waits for the answers */ process.on("SIGINT", () => stop(1));
process.on("SIGTERM", () => stop(1));
const ctx = await browser.newContext({
  viewport: { width: W, height: H },
  deviceScaleFactor: dpr,
  hasTouch: phone,
  isMobile: phone,
  reducedMotion: opt.calm ? "reduce" : "no-preference",
  ...(phone
    ? { userAgent: "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36" }
    : {}),
});
// Without a screen nobody holds the page back: it asks for fifty frames while the card is still at the first, and the light meter of the game answers half a second late.
// Pictures came out as bright as the frame before the jump. So every frame waits for the card here, and a picture waits for the meter.
await ctx.addInitScript(() => {
  const g = () => window.roma,
    drawn = async () => {
      await new Promise((r) => requestAnimationFrame(r));
      await g().stage.renderer.backend.device?.queue.onSubmittedWorkDone();
    };
  window.eyes = {
    async frames(n, dt = 1 / 60) {
      for (let i = 0; i < n; i++) {
        g().tick(dt);
        await drawn();
      }
    },
    async used(again = true) {
      const m = g().stage.meter;
      if (again) m.reset();
      for (let i = 0; i < 60 && m.level === null; i++) {
        g().tick(1 / 2000);
        await drawn();
      }
    },
  };
});
const page = await ctx.newPage(),
  problems = [];
let bytes = 0,
  files = 0;
const heavy = [];
page.on("console", (m) => {
  if (["error", "warning"].includes(m.type())) problems.push(`${m.type()}: ${m.text().slice(0, 600)}`);
});
page.on("pageerror", (e) => problems.push(`crash: ${e.stack?.slice(0, 900) ?? e}`));
page.on("response", async (r) => {
  try {
    const n = +(r.headers()["content-length"] ?? 0) || (await r.body()).length;
    bytes += n;
    files++;
    heavy.push([n, new URL(r.url()).pathname]);
  } catch {
    /* streamed */
  }
});
const at = (p) => {
  const u = new URL(url);
  if (p) u.searchParams.set("at", p);
  if (opt.q) u.searchParams.set("q", opt.q);
  if (opt.webgl) u.searchParams.set("webgl", "1");
  return u.href;
};
const open = async (p) => {
  const t0 = Date.now();
  await page.goto(at(p), { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => window.roma?.started || document.body.classList.contains("no-3d"), null, { timeout: 60000 });
  if (await page.evaluate(() => !window.roma.started)) throw new Error("the game gave up");
  const ms = Date.now() - t0;
  await page.waitForTimeout(500);
  // who rides gets to a point when the rest of the place has long arrived: a picture that jumps there has to wait for it, or it shows cars that nobody ever sees
  if (cmd !== "ride")
    await page
      .waitForFunction(() => window.roma.pack.quiet, null, { timeout: 25000, polling: 100 })
      .catch(() => problems.push("eyes: the place never finished arriving"));
  await page.waitForTimeout(150);
  return ms;
};
const state = () => page.evaluate(() => window.roma.state);
const shot = async (n) => {
  const f = `${out}/${name}${n}${phone ? "-phone" : ""}.jpg`;
  await page.screenshot({ path: f, type: "jpeg", quality: 95, scale: phone || opt.dense ? "device" : "css" });
  return f;
};
const stats = (ms) => {
  const a = [...ms].sort((x, y) => x - y),
    q = (k) => +(a[Math.floor(a.length * k)] ?? 0).toFixed(1);
  return {
    frames: a.length,
    fps: +(1000 / (a.reduce((x, y) => x + y, 0) / Math.max(1, a.length))).toFixed(1),
    p50: q(0.5),
    p95: q(0.95),
    p99: q(0.99),
  };
};
const report = (o) => console.log(JSON.stringify(o));

try {
  if (cmd === "shots") {
    let here = null;
    for (const spec of rest.length ? rest : ["borgata:40"]) {
      const [p, s = "", yaw = "", far = ""] = spec.split(":");
      if (p !== here) {
        const ms = await open(p);
        here = p;
        report({ place: p, readyMs: ms, MB: +(bytes / 1e6).toFixed(2) });
      }
      await page.evaluate(([s, yaw, far]) => window.roma.stand(s === "" ? null : +s, +yaw || 0, +far || 1), [s, yaw, far]);
      // --ride: the same place, but passing by at speed instead of standing with a foot on the ground
      if (opt.ride)
        await page.evaluate(
          async ([s, yaw]) => {
            const g = window.roma;
            g.manual = true;
            g.stand(Math.max(0, +s - 12));
            g.auto = true;
            g.rider.bike.engineOn = true;
            await g.simulate(2.1);
            g.rig.yawOff = +yaw || 0;
            await window.eyes.used(false);
            await window.eyes.frames(45);
          },
          [s || 0, yaw],
        );
      await page.waitForTimeout(opt.ride ? 60 : +(opt.wait ?? 700));
      const st = await state();
      report({
        file: await shot(spec.replace(/:/g, "-")),
        s: +st.s.toFixed(0),
        at: [st.x, st.y, st.z].map((v) => +v.toFixed(1)),
        cam: st.cam,
        light: st.light,
        calls: st.calls,
        tris: st.tris,
        tier: st.tier,
        res: st.res,
      });
    }
  } else if (cmd === "look") {
    // look <place> <name> "<js>"   runs some code in the page, lets game time pass, takes a picture
    const [p, n, js, secs = "3"] = rest;
    await open(p);
    await page.evaluate(() => {
      window.roma.manual = true;
    });
    const r = await page.evaluate((js) => (0, eval)(`(async()=>{const g=window.roma;${js}})()`), js);
    await page.evaluate((s) => window.roma.simulate(+s), secs);
    await page.evaluate(async () => {
      await window.eyes.used();
      await window.eyes.frames(12);
    });
    await page.waitForTimeout(300);
    const st = await state();
    report({
      file: await shot(n),
      result: r,
      at: [st.x, st.y, st.z].map((v) => +v.toFixed(1)),
      cam: st.cam,
      scene: st.scene,
      calls: st.calls,
      tris: st.tris,
    });
  } else if (cmd === "tries") {
    // tries <place:s:yaw:far> <name> "<js>" [<name> "<js>" ...]   the same view again and again, with something changed each time
    const [spec, ...pairs] = rest,
      [p, s = "", yaw = "", far = ""] = spec.split(":");
    await open(p);
    await page.evaluate(([s, yaw, far]) => window.roma.stand(s === "" ? null : +s, +yaw || 0, +far || 1), [s, yaw, far]);
    for (let i = 0; i < pairs.length; i += 2) {
      const r = await page.evaluate((js) => (0, eval)(`(async()=>{const g=window.roma;${js}})()`), pairs[i + 1]);
      await page.waitForTimeout(+(opt.wait ?? 1500));
      report({ file: await shot(pairs[i]), ...(r === undefined ? {} : { result: r }), light: (await state()).light });
    }
  } else if (cmd === "scenes") {
    // scenes [name ...]   the moments listed in scenes.mjs, one picture each
    const { SCENES } = await import("./scenes.mjs");
    let here = null;
    for (const s of SCENES.filter((s) => !rest.length || rest.some((r) => s.name.startsWith(r)))) {
      if (here !== s.place || s.fresh) {
        await open(s.place);
        here = s.place;
        await page.evaluate(() => {
          window.roma.manual = true;
        });
      }
      const r = await page.evaluate(
        (js) => (0, eval)(`(async()=>{const g=window.roma,sim=(t)=>g.simulate(t),key=(k)=>g.input.emit(k);${js}})()`),
        s.js,
      );
      await page.evaluate(async () => {
        await window.eyes.used();
        await window.eyes.frames(14);
      });
      await page.waitForTimeout(650); /* words fade out in real time */
      const st = await state();
      report({
        file: await shot(s.name),
        ...(r === undefined ? {} : { result: r }),
        at: [st.x, st.y, st.z].map((v) => +v.toFixed(1)),
        scene: st.scene,
        near: st.near,
        light: st.light,
        calls: st.calls,
        tris: st.tris,
      });
    }
  } else if (cmd === "stills") {
    // stills [place ...]   the first frame of every place, wide and tall: what the page shows while the engine wakes up
    const dir = opt.to ?? ".lavoro/assets/stills";
    mkdirSync(dir, { recursive: true });
    for (const p of rest.length ? rest : ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"])
      for (const tall of [false, true]) {
        await page.setViewportSize(tall ? { width: 640, height: 1387 } : { width: 1920, height: 1080 });
        await open(p);
        await page.addStyleTag({
          content: "#who, #ways, #shade, #guide, #grip, #say, #hint, #mark, #wait, #still { display: none !important; }",
        });
        await page.waitForTimeout(2600);
        const png = (await page.screenshot({ type: "png", scale: "css" })).toString("base64");
        const webp = await page.evaluate(async (d) => {
          const i = new Image();
          i.src = `data:image/png;base64,${d}`;
          await i.decode();
          const c = document.createElement("canvas");
          c.width = i.width;
          c.height = i.height;
          c.getContext("2d").drawImage(i, 0, 0);
          return c.toDataURL("image/webp", 0.82).split(",")[1];
        }, png);
        const f = `${dir}/${p}${tall ? "-tall" : ""}.webp`;
        writeFileSync(f, Buffer.from(webp, "base64"));
        report({ file: f, KB: Math.round((webp.length * 0.75) / 1000) });
      }
  } else if (cmd === "share") {
    // share <place:s[:yaw[:far]]> [seconds]   the picture that travels with the link: a card with no words on it, taken while riding
    const [p, s = "0", yaw = "", far = ""] = (rest[0] ?? "borgata:60").split(":"),
      to = opt.to ?? ".lavoro/assets/stills/share.jpg";
    await page.setViewportSize({ width: 1200, height: 630 });
    await open(p);
    await page.addStyleTag({ content: "body > *:not(#game) { display: none !important; }" });
    await page.evaluate(
      async ([s, yaw, far, secs]) => {
        const g = window.roma;
        g.manual = true;
        g.stand(+s, +yaw || 0, +far || 1);
        g.auto = true;
        g.rider.bike.engineOn = true;
        await g.simulate(secs);
        g.rig.yawOff = +yaw || 0;
        await window.eyes.used();
        await window.eyes.frames(60);
      },
      [s, yaw, far, +(rest[1] ?? 2)],
    );
    const png = (await page.screenshot({ type: "png", scale: "css" })).toString("base64"),
      jpg = await page.evaluate(async (d) => {
        const i = new Image();
        i.src = `data:image/png;base64,${d}`;
        await i.decode();
        const c = document.createElement("canvas");
        c.width = 1200;
        c.height = 630;
        c.getContext("2d").drawImage(i, 0, 0, 1200, 630);
        return c.toDataURL("image/jpeg", 0.88).split(",")[1];
      }, png);
    writeFileSync(to, Buffer.from(jpg, "base64"));
    report({ file: to, KB: Math.round((jpg.length * 0.75) / 1000) });
  } else if (cmd === "ride") {
    const p = rest[0] ?? "borgata",
      secs = +(rest[1] ?? 30),
      ready = await open(p);
    report({ readyMs: ready, MB: +(bytes / 1e6).toFixed(2), files });
    if (opt.from) await page.evaluate((s) => window.roma.stand(+s), opt.from);
    await page.evaluate((skip) => {
      const g = window.roma;
      g.times.length = 0;
      g.auto = true;
      g.rider.bike.engineOn = true;
      if (skip) for (const x of g.playing) for (const s of x.spots) s.done = true;
    }, true);
    const t0 = Date.now();
    let last = null;
    while (Date.now() - t0 < secs * 1000) {
      await page.waitForTimeout(400);
      const st = await state();
      if (st.place !== last) {
        report({
          t: +((Date.now() - t0) / 1000).toFixed(1),
          enters: st.place,
          ...stats(await page.evaluate(() => window.roma.times.splice(0))),
          calls: st.calls,
          tris: st.tris,
          tier: st.tier,
          factor: st.factor,
        });
        last = st.place;
      }
    }
    const st = await state();
    report({
      end: st.place,
      s: +st.s.toFixed(0),
      tier: st.tier,
      factor: st.factor,
      res: st.res,
      ...stats(await page.evaluate(() => window.roma.times)),
      calls: st.calls,
      tris: st.tris,
      MB: +(bytes / 1e6).toFixed(2),
    });
    await shot("ride-end");
  } else if (cmd === "tour") {
    // game time runs as fast as it can; pictures are taken where something happens
    await open(rest[0] ?? "borgata");
    await page.evaluate(() => {
      const g = window.roma;
      g.manual = true;
      g.auto = true;
      g.rider.bike.engineOn = true;
    });
    let t = 0,
      last = null,
      k = 0,
      idle = 0,
      held = 0;
    const limit = +(rest[1] ?? 620),
      seen = [],
      did = new Set();
    const pic = async (n) => {
      await page.evaluate(() => window.roma.tick(1 / 60));
      await shot(`tour-${String(++k).padStart(2, "0")}-${n}`);
    };
    while (t < limit) {
      await page.evaluate(() => window.roma.simulate(0.5));
      t += 0.5;
      const st = await state();
      if (st.place !== last) {
        report({ t, enters: st.place, s: +st.s.toFixed(0) });
        last = st.place;
        seen.push(st.place);
        await page.evaluate(() => window.roma.simulate(1.2));
        t += 1.2;
        await pic(st.place);
      }
      if (st.near && !st.scene && !did.has(st.near) && !/^work/.test(st.near)) {
        did.add(st.near);
        report({ t, does: st.near });
        await page.keyboard.press("KeyE");
        await page.evaluate(() => window.roma.simulate(3));
        t += 3;
        await pic(st.near);
        held = 0;
      }
      if (st.scene && st.scene !== "jump") {
        held++;
        if (held % 4 === 0) {
          if (st.scene === "office") {
            await page.keyboard.down("KeyE");
            await page.evaluate(() => window.roma.simulate(0.8));
            await page.keyboard.up("KeyE");
            t += 0.8;
          } else if (st.scene === "ask") {
            await page.evaluate(
              (i) => {
                const b = document.querySelectorAll("#ask .chips button");
                (i < 3 ? b[i] : document.querySelector("#ask .leave"))?.click();
              },
              Math.floor(held / 4) - 1,
            );
            await page.evaluate(() => window.roma.simulate(2.2));
            t += 2.2;
          } else await page.keyboard.press("KeyE");
        }
        if (held === 9 || held === 17) await pic(`${st.scene}-${held}`);
        if (held > 90) {
          report({ t, STUCK: st.scene });
          problems.push(`eyes: stuck in ${st.scene}`);
          break;
        }
      }
      idle = !st.scene && Math.abs(st.speed) < 0.2 ? idle + 1 : 0;
      if (idle > 3) {
        await page.evaluate(() => {
          window.roma.auto = true;
        });
        if (idle > 40) {
          report({ t, STUCK: st });
          problems.push("eyes: stuck on the road");
          break;
        }
      }
      if (seen.length > 3 && st.place === "borgata" && seen[0] === "borgata") {
        report({ t, newDay: true });
        break;
      }
    }
    report({ minutes: +(t / 60).toFixed(1), places: seen, did: [...did] });
  } else if (cmd === "reel") {
    // game time runs without drawing between one picture and the next, then a few real frames put the picture together
    const [p, s = "0"] = (rest[0] ?? "borgata").split(":"),
      secs = +(rest[1] ?? 24),
      every = +(opt.every ?? 1.5),
      n = Math.floor(secs / every);
    await open(p);
    await page.evaluate(
      ([s, skip]) => {
        const g = window.roma;
        g.manual = true;
        g.stand(+s);
        g.auto = true;
        g.rider.bike.engineOn = true;
        if (skip) for (const x of g.playing) for (const q of x.spots) q.done = true;
      },
      [s, !!opt.skip],
    );
    for (let i = 0; i < n; i++) {
      await page.evaluate(
        async (t) => {
          await window.roma.simulate(t);
          await window.eyes.used();
          await window.eyes.frames(16);
        },
        Math.max(0, every - 16 / 60),
      );
      const st = await state();
      report({ file: await shot(`reel-${p}-${String(i).padStart(2, "0")}`), s: +st.s.toFixed(0), place: st.place, light: st.light });
    }
  } else if (cmd === "film") {
    const [p, s = ""] = (rest[0] ?? "borgata").split(":"),
      secs = +(rest[1] ?? 12),
      fps = +(opt.fps ?? 30),
      file = `${out}/${name}film-${p}${phone ? "-phone" : ""}.mp4`;
    await open(p);
    if (s) await page.evaluate((s) => window.roma.stand(+s, 0, 1), s);
    await page.evaluate((script) => {
      const g = window.roma;
      g.manual = true;
      g.auto = true;
      g.rider.bike.engineOn = true;
      if (script) (0, eval)(script);
    }, opt.js ?? "");
    const ff = spawn(
      "ffmpeg",
      [
        "-y",
        "-loglevel",
        "error",
        "-f",
        "image2pipe",
        "-framerate",
        String(fps),
        "-c:v",
        "mjpeg",
        "-i",
        "-",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "14M",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        file,
      ],
      { stdio: ["pipe", "inherit", "inherit"] },
    );
    for (let i = 0; i < secs * fps; i++) {
      await page.evaluate((dt) => window.roma.tick(dt), 1 / fps);
      const b = await page.screenshot({ type: "jpeg", quality: 92, scale: "css" });
      if (!ff.stdin.write(b)) await new Promise((r) => ff.stdin.once("drain", r));
    }
    ff.stdin.end();
    await new Promise((r) => ff.on("close", r));
    report({ file, ...(await state()) });
  }
} catch (e) {
  problems.push(`eyes: ${e.message}`);
}
if (problems.length) {
  const u = [...new Set(problems)];
  console.log(`--- ${problems.length} problems`);
  u.slice(0, 12).forEach((p) => console.log(p));
}
if (opt.heavy)
  heavy
    .sort((a, b) => b[0] - a[0])
    .slice(0, 12)
    .forEach(([n, f]) => console.log((n / 1e6).toFixed(2), f));
writeFileSync(`${out}/last.json`, JSON.stringify({ cmd, rest, opt, bytes, problems }, null, 1));
await stop(problems.some((p) => p.startsWith("crash") || p.startsWith("eyes")) ? 1 : 0);
