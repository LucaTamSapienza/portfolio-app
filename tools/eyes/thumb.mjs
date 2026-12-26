// A thumb on a glass: opens the game as a phone would and touches it for real, through the browser, never through the code.
//   node tools/eyes/thumb.mjs first                      the first ten seconds, one picture a second: nothing, then a finger
//   node tools/eyes/thumb.mjs ride borgata [seconds]     rides with one finger, like somebody who has just learnt; stops at what it finds
//   node tools/eyes/thumb.mjs tap borgata [seconds]      only taps, on what the page offers
//   node tools/eyes/thumb.mjs film borgata --from=30      twenty-five seconds of video, upright
//   node tools/eyes/thumb.mjs gauge                      brightness of the bare picture against the light meter
//   node tools/eyes/thumb.mjs read                       contrast of the words at the top against the real picture, in every place
// Options: --size=390x844  --q=low  --out=folder  --name=prefix  --webgl
import { spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
import { chromium } from "playwright-core";
import sharp from "sharp";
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
const [cmd = "first", place = "borgata", limit = "150"] = argv.filter((a) => !a.startsWith("--")),
  wide = !!opt.desktop,
  [W, H] = (opt.size ?? (wide ? "1512x945" : "390x844")).split("x").map(Number),
  out = opt.out ?? ".lavoro/foto/occhi",
  name = opt.name ?? "";
mkdirSync(out, { recursive: true });
const server = await serve(opt),
  browser = await chromium.launch({
    channel: "chrome",
    args: [
      "--enable-unsafe-webgpu",
      "--ignore-gpu-blocklist",
      "--enable-gpu-rasterization",
      "--use-angle=metal",
      "--mute-audio",
      "--hide-scrollbars",
    ],
  });
const page = await (
    await browser.newContext({
      viewport: { width: W, height: H },
      deviceScaleFactor: 2,
      ...(wide
        ? {}
        : {
            hasTouch: true,
            isMobile: true,
            userAgent:
              "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36",
          }),
    })
  ).newPage(),
  cdp = await page.context().newCDPSession(page),
  problems = new Set();
page.on("pageerror", (e) => problems.add(`crash: ${e.stack?.slice(0, 500) ?? e}`));
page.on("console", (m) => {
  if (m.type() === "error") problems.add(`error: ${m.text().slice(0, 300)}`);
});
const say = (o) => console.log(JSON.stringify(o)),
  shot = (n) => page.screenshot({ path: `${out}/${name}${n}.jpg`, type: "jpeg", quality: 86, scale: "css" }),
  nap = (ms) => page.waitForTimeout(ms);
const touch = (type, x, y) =>
  cdp.send("Input.dispatchTouchEvent", {
    type,
    touchPoints: type === "touchEnd" ? [] : [{ x, y, id: 1, radiusX: 11, radiusY: 14, force: 0.6 }],
  });
const url = (p) => {
  const u = new URL(server.url);
  u.searchParams.set("at", p);
  u.searchParams.set("q", opt.q ?? (wide ? "high" : "low"));
  if (opt.webgl) u.searchParams.set("webgl", "1");
  return u.href;
};
const open = async (p, wait = true) => {
  await page.goto(url(p), { waitUntil: "domcontentloaded" });
  if (wait) {
    await page.waitForFunction(() => window.roma?.started, null, { timeout: 45000 });
    await nap(900);
  }
};
const tap = async (x, y) => {
  await touch("touchStart", x, y);
  await nap(60);
  await touch("touchEnd");
};
/** Presses a button where it is drawn, if a finger could reach it. */
const press = async (sel) => {
  const r = await page.evaluate((s) => {
    const e = document.querySelector(s),
      b = e?.getBoundingClientRect();
    if (!b?.width || getComputedStyle(e).opacity < 0.5) return null;
    const x = b.x + b.width / 2,
      y = b.y + b.height / 2;
    return e.contains(document.elementFromPoint(x, y)) ? [x, y] : null;
  }, sel);
  if (r) await tap(...r);
  return !!r;
};
const look = () =>
  page.evaluate(() => {
    const g = window.roma,
      s = g.state,
      b = g.rider.bike,
      w = g.journey.world,
      r = w.route,
      p = r.project(b.x, b.z, s.s),
      a = r.at(Math.min(r.length - 0.5, p.s + 7 + Math.abs(b.speed) * 0.9)),
      wrap = (v) => Math.atan2(Math.sin(v), Math.cos(v));
    return {
      ...s,
      off: wrap(Math.atan2(a.x - b.x, a.z - b.z) - b.yaw),
      aside: p.d,
      wild: w.wild?.(b.x, b.z) ?? 0,
      hint: document.querySelector("#hint").classList.contains("on") ? document.querySelector("#hint").textContent : "",
      say: document.querySelector("#say.on")?.textContent ?? "",
      bump: b.impact,
    };
  });
const run = (s) => page.evaluate((s) => window.roma.simulate(s), s),
  draw = () =>
    page.evaluate(async () => {
      for (let i = 0; i < 3; i++) {
        window.roma.tick(1 / 60);
        await new Promise((r) => requestAnimationFrame(r));
      }
    });

try {
  if (cmd === "first") {
    const t0 = Date.now(),
      at = async (s, n) => {
        await nap(Math.max(0, s * 1000 - (Date.now() - t0)));
        await shot(`first-${n}`);
      };
    await open(place, false);
    for (const [s, n] of [
      [0.4, "00"],
      [1.5, "01"],
      [3, "03"],
      [4.5, "04"],
      [5.6, "05"],
      [6.8, "06"],
    ])
      await at(s, n);
    const y = H * 0.8;
    await touch("touchStart", W / 2, y);
    await nap(260);
    for (let k = 1; k <= 8; k++) {
      await touch("touchMove", W / 2 + k * 5, y);
      await nap(40);
    }
    await at(8, "08");
    for (let k = 8; k >= -4; k--) {
      await touch("touchMove", W / 2 + k * 5, y);
      await nap(40);
    }
    await at(10, "10");
    await nap(1500);
    await shot("first-12");
    await touch("touchEnd");
    await nap(700);
    say(await look());
  } else if (cmd === "ride" || cmd === "tap") {
    await open(place);
    await page.evaluate(() => {
      window.roma.manual = true;
    });
    const did = {},
      log = [];
    let t = 0,
      down = false,
      x = W / 2,
      still = 0,
      bumps = 0,
      wild = 0,
      aside = 0,
      n = 0,
      k = 0,
      scene = null,
      held = 0,
      last = "",
      over = 0;
    const y = H * 0.78,
      ease = async () => {
        if (down) {
          await touch("touchEnd");
          down = false;
        }
      };
    const pic = async (what) => {
      await draw();
      await shot(`${cmd}-${place}-${String(++k).padStart(2, "0")}-${what.replace(/\W+/g, "-").toLowerCase()}`);
    };
    if (cmd === "tap") {
      if (!(await press("#auto"))) problems.add("no way to ask him to ride");
    }
    while (t < +limit) {
      const s = await look();
      if (s.place !== place && s.place !== "tunnel") {
        say({ t, arrives: s.place });
        await run(1.2);
        await pic(s.place);
        break;
      }
      if (s.say && s.say !== last) {
        last = s.say;
        log.push([+t.toFixed(0), s.say]);
      }
      if (s.scene) {
        await ease();
        if (s.scene !== scene) {
          scene = s.scene;
          held = 0;
          await run(3);
          t += 3;
          await pic(scene);
        }
        held++;
        if (scene === "office") {
          if (s.hint) {
            await touch("touchStart", W / 2, y);
            await nap(30);
            await run(1.07);
            await pic("office-hold");
            await touch("touchEnd");
            await run(1.4);
            t += 2.5;
          } else {
            await run(0.5);
            t += 0.5;
          }
        } else if (scene === "home" && held === 2 && !(await press("#hint"))) {
          await run(0.5);
          held--;
          t += 0.5;
        } else if (scene === "ask") {
          if (held % 6 === 3) {
            if (held < 12) await press("#ask .chips button");
            else await press("#ask .leave");
          }
          await run(0.6);
          t += 0.6;
          if (held === 8) await pic("ask-answer");
        } else {
          if (held % 3 === 1) await tap(W / 2, H * 0.6);
          await run(0.7);
          t += 0.7;
          if (held === 5 || held === 14) await pic(`${scene}-${held}`);
        }
        if (held > 80) {
          problems.add(`stuck in ${scene}`);
          await pic("stuck");
          break;
        }
        continue;
      }
      if (scene) {
        did[scene] = +t.toFixed(0);
        scene = null;
        await run(0.4);
        await pic("after");
      }
      if (s.hint && !/^Open/.test(s.hint) && !did[s.near] && (cmd === "ride" || Math.abs(s.speed) < 0.3)) {
        did[s.near] = -1;
        await ease();
        await nap(380);
        await pic(`offer-${s.near}`);
        if (!(await press("#hint"))) problems.add(`cannot press ${s.hint}`);
        await run(0.4);
        t += 0.4;
        continue;
      }
      if (cmd === "ride" && !s.auto) {
        // somebody who looks at the road, moves late, and never quite centres the thumb
        if (!down) {
          await touch("touchStart", (x = W / 2 + 20 * Math.sin(n)), y);
          down = true;
          await nap(200);
        } else {
          const to = W / 2 - Math.max(-1, Math.min(1, s.off * 2.2)) * 62 + 13 * Math.sin(n * 0.7);
          x += (to - x) * 0.6;
          await touch("touchMove", x, y + 6 * Math.sin(n));
        }
        aside += s.aside;
        over++;
        wild += s.wild > 2 ? 1 : 0;
      } else if (cmd === "tap" && !s.auto && Math.abs(s.speed) < 0.2 && ++still > 6) {
        still = 0;
        if (!(await press("#auto"))) await tap(W / 2, H * 0.6);
      }
      bumps += await page.evaluate(async () => {
        const g = window.roma;
        let m = 0;
        for (let i = 0; i < 15; i++) {
          g.input.update();
          g.step(1 / 60);
          m = Math.max(m, g.rider.bike.impact);
          for (let k = 0; k < 6; k++) await null;
        }
        if (m > 0.12)
          (window.knocks ??= []).push([
            +g.rider.bike.s?.toFixed?.(0) || +g.state.s.toFixed(0),
            +g.rider.bike.x.toFixed(1),
            +g.rider.bike.z.toFixed(1),
            +m.toFixed(2),
          ]);
        return m > 0.12 ? 1 : 0;
      });
      t += 0.25;
      n++;
      if (n % 60 === 8) await pic("road");
    }
    await ease();
    say({
      place,
      mode: cmd,
      seconds: +t.toFixed(0),
      bumps,
      knocks: await page.evaluate(() => window.knocks),
      offRoad: +(wild * 0.25).toFixed(1),
      meanAside: +(aside / Math.max(1, over)).toFixed(2),
      did,
      heard: log,
    });
  } else if (cmd === "film") {
    // twenty-five seconds, frame by frame: nobody touches, then a finger rides, accepts what it is offered and builds the computer
    const fps = 24,
      secs = +(opt.secs ?? 25),
      file = `${out}/${name}thumb.mp4`;
    await open(place);
    await page.evaluate(
      (s) => {
        const g = window.roma;
        g.stand(s);
        g.gone = false;
        g.still = 0;
        g.manual = true;
      },
      +(opt.from ?? 30),
    );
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
        "9M",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        file,
      ],
      { stdio: ["pipe", "inherit", "inherit"] },
    );
    let down = false,
      x = W / 2,
      tapped = 0;
    const y = H * 0.79;
    for (let i = 0; i < secs * fps; i++) {
      const t = i / fps,
        s = await look();
      if (s.scene) {
        if (down) {
          await touch("touchEnd");
          down = false;
        }
        if (t - tapped > 0.95 && s.hint) {
          tapped = t;
          await tap(W / 2, H * 0.66);
        }
      } else if (t > 3.2) {
        if (s.hint && !tapped && s.speed > 3) {
          tapped = t;
          await touch("touchEnd");
          down = false;
          await nap(40);
        } else if (tapped && t - tapped > 0.7 && !s.auto && s.hint) {
          tapped = t;
          await press("#hint");
        } else if (!tapped) {
          if (!down) {
            await touch("touchStart", x, y);
            down = true;
            await nap(190);
          } else {
            x += (W / 2 - Math.max(-1, Math.min(1, s.off * 2)) * 60 + 24 * Math.sin(t * 1.7) - x) * 0.12;
            await touch("touchMove", x, y);
          }
        }
      }
      await page.evaluate((dt) => {
        window.roma.tick(dt);
        for (const a of document.getAnimations()) {
          const end = a.effect?.getComputedTiming().endTime ?? 0;
          if (a.playState === "finished") continue;
          a.pause();
          const now = (Number(a.currentTime) || 0) + dt * 1000;
          if (now >= end) a.finish();
          else a.currentTime = now;
        }
      }, 1 / fps);
      const b = await page.screenshot({ type: "jpeg", quality: 88, scale: "device" });
      if (!ff.stdin.write(b)) await new Promise((r) => ff.stdin.once("drain", r));
    }
    ff.stdin.end();
    await new Promise((r) => ff.on("close", r));
    say({ file, ...(await look()) });
  } else if (cmd === "gauge") {
    // how bright the bare picture gets behind the words, against what the light meter says: the numbers behind `veilFor` in src/game.ts
    const shades = [];
    for (const p of ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"]) {
      await open(p);
      await page.addStyleTag({ content: "#shade, #who, #ways, #say, #guide, #hint, #mark { display: none !important; }" });
      for (const s of [0, 45, 90, 150]) {
        await page.evaluate((s) => window.roma.stand(+s), s);
        await nap(900);
        const m = await page.evaluate(() => {
            const g = window.roma,
              e = g.stage.look.exposure.value;
            return g.stage.meter.corners.map((c) => c * e);
          }),
          { data, info } = await sharp(await page.screenshot({ type: "png", scale: "css" }))
            .removeAlpha()
            .raw()
            .toBuffer({ resolveWithObject: true });
        for (const k of [0, 1]) {
          const v = [];
          for (let j = 8; j < 175; j++)
            for (let i = k ? (info.width / 2 + 10) | 0 : 8; i < (k ? info.width - 8 : info.width / 2 - 10); i++) {
              const o = (j * info.width + i) * 3;
              v.push((data[o] * 0.2126 + data[o + 1] * 0.7152 + data[o + 2] * 0.0722) / 255);
            }
          v.sort((a, b) => a - b);
          shades.push([p, s, k, +Math.log2(m[k]).toFixed(2), +v[Math.floor(v.length * 0.95)].toFixed(3)]);
        }
      }
    }
    shades.sort((a, b) => a[3] - b[3]).forEach((r) => console.log(r.join("  ")));
  } else if (cmd === "read") {
    const lum = (c) => {
      const [r, g, b] = c.map((v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    for (const p of place === "borgata" && !opt.only ? ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"] : [place])
      for (const s of opt.at ? opt.at.split(",") : [0, 90]) {
        if (+s === 0 || opt.at) await open(p);
        await page.evaluate((s) => window.roma.stand(+s), s);
        await nap(1500);
        for (const away of [false, true]) {
          await page.evaluate((a) => {
            const g = window.roma;
            g.gone = a;
            g.still = 0;
            g.hud.hush();
            if (a) g.hud.say("When I joined, it wasn't even a company yet.", 60);
            g.page = a
              ? ((f) =>
                  function (d) {
                    f.call(this, d);
                  })(g.page)
              : g.page;
            document.body.classList.toggle("away", a && matchMedia("(max-width: 640px), (max-height: 480px)").matches);
          }, away);
          await nap(1000);
          const boxes = await page.evaluate(() =>
            [...document.querySelectorAll("#me, #about p, #about a, #to-colosseum, #to-text, #to-sound, #say.on")]
              .filter(
                (e) =>
                  getComputedStyle(e).visibility !== "hidden" &&
                  getComputedStyle(e).display !== "none" &&
                  getComputedStyle(e.parentElement).visibility !== "hidden",
              )
              .map((e) => {
                const b = e.getBoundingClientRect();
                return [e.id || e.textContent, b.x, b.y, b.width, b.height];
              }),
          );
          await page
            .addStyleTag({
              content:
                "#who *, #ways *, #say { color: transparent !important; -webkit-text-fill-color: transparent !important; stroke: transparent !important; text-decoration: none !important; text-shadow: none !important; border-color: transparent !important; }",
            })
            .then(async (tag) => {
              const { data, info } = await sharp(await page.screenshot({ type: "png", scale: "css" }))
                .removeAlpha()
                .raw()
                .toBuffer({ resolveWithObject: true });
              await tag.evaluate((e) => e.remove());
              const res = {};
              for (const [n, x, y, w, h] of boxes) {
                const v = [];
                for (let j = Math.max(0, y | 0); j < Math.min(info.height, y + h); j++)
                  for (let i = Math.max(0, x | 0); i < Math.min(info.width, x + w); i++) {
                    const o = (j * info.width + i) * 3;
                    v.push(lum([data[o], data[o + 1], data[o + 2]]));
                  }
                v.sort((a, b) => a - b);
                res[n] = +((lum([255, 247, 234]) + 0.05) / ((v[Math.floor(v.length * 0.95)] ?? 0) + 0.05)).toFixed(1);
              }
              say({
                p,
                s,
                away,
                worst: Math.min(...Object.values(res)),
                ...res,
                sky: await page.evaluate(() => ["--l", "--r"].map((k) => document.querySelector("#shade").style.getPropertyValue(k))),
              });
            });
          if (!away || opt.all) await shot(`read-${p}-${s}${away ? "-away" : ""}`);
        }
      }
  }
} catch (e) {
  problems.add(`eyes: ${e.message.slice(0, 400)}`);
  await shot("broken").catch(() => {});
}
for (const p of [...problems].slice(0, 10)) console.log(p);
await browser.close();
await server.close();
process.exit(problems.size ? 1 : 0);
