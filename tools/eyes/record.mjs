// A whole day, played by itself at the pace of a person and recorded as it is: picture, words on screen and sound.
//   node tools/eyes/record.mjs day.mp4 [--url=https://...] [--from=borgata] [--until=colosseo] [--size=1920x1080] [--dpr=1] [--secs=900] [--mbps=24] [--phone]
// The tab records itself, so nothing is filmed twice and nobody has to listen: the sound goes straight into the file.
import { createWriteStream } from "node:fs";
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
  ),
  [file = "day.mp4"] = argv.filter((a) => !a.startsWith("--"));
const phone = !!opt.phone,
  [W, H] = (opt.size ?? (phone ? "390x844" : "1920x1080")).split("x").map(Number),
  dpr = +(opt.dpr ?? (phone ? 2 : 1)),
  secs = +(opt.secs ?? 900),
  server = await serve(opt),
  report = (o) => console.log(JSON.stringify(o));
const browser = await chromium.launch({
  channel: "chrome",
  headless: !opt.head,
  args: [
    "--enable-unsafe-webgpu",
    "--ignore-gpu-blocklist",
    "--enable-gpu-rasterization",
    "--use-angle=metal",
    "--autoplay-policy=no-user-gesture-required",
    "--mute-audio",
    "--hide-scrollbars",
    "--auto-accept-this-tab-capture",
    "--disable-infobars",
  ],
});
const page = await (
    await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: dpr, hasTouch: phone, isMobile: phone })
  ).newPage(),
  out = createWriteStream(file),
  wrong = [];
let size = 0,
  t0 = 0;
page.on("pageerror", (e) => wrong.push(`crash: ${e.message}`));
page.on("console", (m) => {
  if (m.type() === "error") wrong.push(m.text().slice(0, 300));
});
page.on("popup", (p) => p.close().catch(() => {}));
await page.exposeFunction("__reel", (b) => {
  const d = Buffer.from(b, "base64");
  size += d.length;
  out.write(d);
});
const u = new URL(server.url);
if (opt.from) u.searchParams.set("at", opt.from);
if (opt.q) u.searchParams.set("q", opt.q);
await page.goto(u.href, { waitUntil: "domcontentloaded" });

/** Starts the reel. The words are on the page and not in the picture of the game, so it is the tab that gets filmed. */
await page.evaluate(() => {
  const b = document.createElement("button");
  b.id = "__rec";
  b.style.cssText = "position:fixed;left:50%;top:50%;width:40px;height:40px;opacity:0;z-index:99";
  document.body.append(b);
});
await page.evaluate(
  ([w, h, mbps]) => {
    document.querySelector("#__rec").onclick = async (e) => {
      e.stopPropagation();
      e.target.remove();
      const s = await navigator.mediaDevices.getDisplayMedia({
        video: { frameRate: { ideal: 60 }, width: { ideal: w }, height: { ideal: h }, cursor: "never" },
        audio: false,
        preferCurrentTab: true,
        selfBrowserSurface: "include",
      });
      const c = new AudioContext(),
        mix = c.createMediaStreamDestination();
      window.__ear = { c, mix };
      const all = new MediaStream([...s.getVideoTracks(), ...mix.stream.getAudioTracks()]),
        type = ["video/mp4;codecs=avc1.64002A,mp4a.40.2", "video/mp4", "video/webm;codecs=vp9,opus"].find((t) =>
          MediaRecorder.isTypeSupported(t),
        );
      const r = (window.__tape = new MediaRecorder(all, { mimeType: type, videoBitsPerSecond: mbps * 1e6, audioBitsPerSecond: 256000 })),
        kept = [];
      // the pieces wait in the browser and travel when the day is over: turned into text while the game runs, each of them holds it still for a tenth of a second
      r.ondataavailable = (ev) => {
        kept.push(ev.data);
      };
      r.onstop = async () => {
        for (const b of kept) {
          const a = new Uint8Array(await b.arrayBuffer());
          let t = "";
          for (let i = 0; i < a.length; i += 32768) t += String.fromCharCode(...a.subarray(i, i + 32768));
          await window.__reel(btoa(t));
        }
        window.__done = true;
      };
      r.start(1000);
      window.__rolling = { type, ...s.getVideoTracks()[0].getSettings() };
    };
  },
  [W * dpr, H * dpr, +(opt.mbps ?? 24)],
);
await page.click("#__rec", { force: true });
await page.waitForFunction(() => window.__rolling, null, { timeout: 15000 });
t0 = Date.now();
const now = () => +((Date.now() - t0) / 1000).toFixed(1);
report({ rolling: await page.evaluate(() => window.__rolling) });
const wait = (s) => page.waitForTimeout(s * 1000),
  key = (k) => page.keyboard.press(k),
  state = () => page.evaluate(() => window.roma.state);
await page.waitForFunction(() => window.roma?.started, null, { timeout: 90000 });
report({ t: now(), started: true });
// every frame that kept somebody waiting, with what was going on
await page.evaluate((t0) => {
  let last = performance.now(),
    was = "";
  const zero = last - t0;
  window.__slow = [];
  const look = (t) => {
    const g = window.roma,
      s = `${g.state.place}${g.state.scene ? `/${g.state.scene}` : ""}`;
    if (t - last > 45 && !document.hidden)
      window.__slow.push([+((t - zero) / 1000).toFixed(1), Math.round(t - last), was === s ? s : `${was}>${s}`]);
    last = t;
    was = s;
    requestAnimationFrame(look);
  };
  requestAnimationFrame(look);
}, Date.now() - t0);

// the same things a person does: listens, lets it ride, stops where something can be done
await wait(1.6);
await page.evaluate(() => document.querySelector("#to-sound")?.click());
await page.waitForFunction(() => window.roma.sound?.m?.out, null, { timeout: 8000 }).catch(() => {});
report({
  t: now(),
  sound: await page.evaluate(() => {
    const m = window.roma.sound?.m,
      e = window.__ear;
    if (!m) return "none";
    const c = m.ctx,
      d = c.createMediaStreamDestination(),
      lim = c.createDynamicsCompressor(),
      trim = c.createGain();
    lim.threshold.value = -9;
    lim.knee.value = 6;
    lim.ratio.value = 12;
    lim.attack.value = 0.002;
    lim.release.value = 0.16;
    trim.gain.value = 0.8;
    m.out.connect(lim).connect(trim).connect(d);
    void e.c.resume();
    e.c.createMediaStreamSource(d.stream).connect(e.mix);
    return c.state;
  }),
});
if (phone) await page.touchscreen.tap(W * 0.5, H * 0.45);
else await page.mouse.click(W * 0.5, H * 0.45);
const did = new Set(),
  skip = new Set((opt.skip === true ? "" : (opt.skip ?? "")).split(",").filter(Boolean)),
  act = async () => {
    if (phone) await page.evaluate(() => document.querySelector("#hint button, #hint")?.click());
    else await key("KeyE");
  };
const part = {
  home: async () => {
    for (let i = 0; i < 9; i++) {
      await wait(1.15);
      if ((await state()).scene !== "home") return;
      await act();
    }
  },
  // he gets there when the picture does, and holds the ball until the line of chalk lights up, as anybody would
  office: async () => {
    const can = () =>
      page.waitForFunction(() => /aim/.test(document.querySelector("#hint")?.textContent ?? ""), null, { timeout: 15000 }).catch(() => {});
    await can();
    await wait(1.4);
    for (let i = 0; i < 3 && (await state()).scene; i++) {
      if (phone)
        await page.evaluate(() => {
          window.roma.input.pointer.down = true;
        });
      else await page.keyboard.down("KeyE");
      await wait(1.06);
      if (phone)
        await page.evaluate(() => {
          window.roma.input.pointer.down = false;
        });
      else await page.keyboard.up("KeyE");
      await wait(2.7);
    }
    await wait(4.6);
    if ((await state()).scene) await key("Escape");
  },
  ask: async () => {
    await wait(1.5);
    await page.fill("#ask input", "").catch(() => {});
    await page.type("#ask input", "What did you do at Babelscape?", { delay: 55 }).catch(() => {});
    await key("Enter");
    await wait(7);
    for (const i of [1, 3]) {
      await page.evaluate((i) => document.querySelectorAll("#ask .chips button")[i]?.click(), i);
      await wait(6.5);
    }
    await page.evaluate(() => document.querySelector("#ask .leave")?.click());
  },
};
let last = null,
  idle = 0,
  over = 0;
while (now() < secs) {
  await wait(0.25);
  const s = await state();
  if (s.place !== last) {
    report({ t: now(), enters: s.place });
    last = s.place;
    if (opt.until && did.size && s.place === "tunnel" && over) break;
  }
  if (s.near && !s.scene && !did.has(s.near) && !/^work/.test(s.near) && !skip.has(s.near)) {
    did.add(s.near);
    report({ t: now(), does: s.near });
    await wait(0.9);
    await act();
    await wait(1.2);
    const n = (await state()).scene;
    if (n && part[n]) {
      await wait(2.2);
      await part[n]();
    }
    if (/sit|muretto/.test(s.near) || n === "muretto") {
      await wait(+(opt.tail ?? 26));
      report({ t: now(), end: true });
      break;
    }
    continue;
  }
  if (s.scene) {
    idle = 0;
    continue;
  }
  idle = Math.abs(s.speed) < 0.2 ? idle + 1 : 0;
  if (idle > 8) {
    idle = 0;
    await page.evaluate(() => {
      window.roma.auto = true;
    });
  }
}
const slow = await page.evaluate(() => window.__slow);
const pace = await page.evaluate(() => {
  const a = [...window.roma.times].sort((x, y) => x - y),
    q = (k) => +(a[Math.floor(a.length * k)] ?? 0).toFixed(1);
  return { frames: a.length, p50: q(0.5), p95: q(0.95), p99: q(0.99) };
});
await page.evaluate(() => window.__tape.stop());
await page.waitForFunction(() => window.__done, null, { timeout: 300000 });
await new Promise((r) => out.end(r));
report({
  file,
  secs: now(),
  MB: +(size / 1e6).toFixed(1),
  did: [...did],
  pace,
  slow: { n: slow.length, list: slow.slice(0, 60) },
  wrong: [...new Set(wrong)].slice(0, 6),
});
await browser.close();
await server.close();
process.exit(0);
