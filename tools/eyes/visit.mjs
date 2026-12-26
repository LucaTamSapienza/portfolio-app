// One visitor by hand: keeps a browser open between a command and the next, so that somebody who knows nothing of the game can open the site, look at it and touch it.
//   node tools/eyes/visit.mjs open <url> [--phone]     look <picture.jpg>     key <Key> [ms]     click <x> <y>     drag <x1> <y1> <x2> <y2>     type <words>     wait <ms>     close
// Pictures are as wide as the window, so what is read on them can be clicked.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { chromium } from "playwright-core";

const [what, ...rest] = process.argv.slice(2),
  phone = rest.includes("--phone"),
  arg = rest.filter((a) => !a.startsWith("--")),
  home = join(tmpdir(), "roma-visit"),
  note = join(home, "visit.json");
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  size = (p) => (p ? { width: 390, height: 844 } : { width: 1440, height: 900 });
const reach = async () => {
  if (!existsSync(note)) throw new Error("nobody is visiting: open first");
  const n = JSON.parse(readFileSync(note, "utf8")),
    b = await chromium.connectOverCDP(`http://127.0.0.1:${n.port}`),
    page = b.contexts()[0].pages()[0];
  return { n, b, page, cdp: await page.context().newCDPSession(page) };
};
const dress = async (page, n) => {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setDeviceMetricsOverride", { ...size(n.phone), deviceScaleFactor: 1, mobile: !!n.phone });
  if (n.phone) {
    await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
    await cdp.send("Emulation.setUserAgentOverride", {
      userAgent: "Mozilla/5.0 (Linux; Android 16; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Mobile Safari/537.36",
    });
  }
};

if (what === "open") {
  if (existsSync(note)) {
    try {
      process.kill(JSON.parse(readFileSync(note, "utf8")).pid);
    } catch {
      /* already gone */
    }
  }
  rmSync(home, { recursive: true, force: true });
  mkdirSync(home, { recursive: true });
  const port = 9400 + Math.floor(Math.random() * 400),
    s = size(phone);
  const child = spawn(
    CHROME,
    [
      `--remote-debugging-port=${port}`,
      `--user-data-dir=${join(home, "profile")}`,
      "--headless=new",
      "--enable-unsafe-webgpu",
      "--ignore-gpu-blocklist",
      "--use-angle=metal",
      "--mute-audio",
      "--hide-scrollbars",
      "--no-first-run",
      "--no-default-browser-check",
      `--window-size=${s.width},${s.height}`,
      "about:blank",
    ],
    { detached: true, stdio: "ignore" },
  );
  child.unref();
  const n = { port, pid: child.pid, phone };
  writeFileSync(note, JSON.stringify(n));
  let ok = false;
  for (let i = 0; i < 100 && !ok; i++) {
    try {
      ok = (await fetch(`http://127.0.0.1:${port}/json/version`)).ok;
    } catch {
      await new Promise((r) => setTimeout(r, 100));
    }
  }
  const { b, page } = await reach();
  await dress(page, n);
  void page.goto(arg[0], { waitUntil: "commit" }).catch(() => {});
  await page.waitForTimeout(600);
  console.log(`open: ${arg[0]} ${s.width}x${s.height}${phone ? ", a phone held upright" : ""}`);
  await b.close().catch(() => {});
  process.exit(0);
}
if (what === "close") {
  const n = JSON.parse(readFileSync(note, "utf8"));
  try {
    process.kill(n.pid);
  } catch {
    /* already gone */
  }
  setTimeout(() => {
    rmSync(home, { recursive: true, force: true });
    console.log("closed");
    process.exit(0);
  }, 700);
} else {
  const { n, page, cdp } = await reach(),
    [x, y, x2, y2] = arg.map(Number);
  await dress(page, n);
  const touch = (type, tx, ty) =>
    cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x: tx, y: ty }] });
  if (what === "look") {
    const out = resolve(arg[0]);
    mkdirSync(dirname(out), { recursive: true });
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 88 });
    writeFileSync(out, Buffer.from(data, "base64"));
    console.log(out, "|", page.url());
  } else if (what === "key") {
    await page.keyboard.down(arg[0]);
    await page.waitForTimeout(+(arg[1] ?? 80));
    await page.keyboard.up(arg[0]);
    console.log("key", arg[0], arg[1] ?? 80);
  } else if (what === "click") {
    if (n.phone) {
      await touch("touchStart", x, y);
      await page.waitForTimeout(70);
      await touch("touchEnd");
    } else await page.mouse.click(x, y);
    console.log(n.phone ? "tap" : "click", x, y);
  } else if (what === "drag") {
    const steps = 14;
    if (n.phone) await touch("touchStart", x, y);
    else {
      await page.mouse.move(x, y);
      await page.mouse.down();
    }
    for (let i = 1; i <= steps; i++) {
      const a = x + ((x2 - x) * i) / steps,
        c = y + ((y2 - y) * i) / steps;
      if (n.phone) await touch("touchMove", a, c);
      else await page.mouse.move(a, c);
      await page.waitForTimeout(24);
    }
    if (n.phone) await touch("touchEnd");
    else await page.mouse.up();
    console.log("drag", ...arg);
  } else if (what === "type") {
    await page.keyboard.type(arg.join(" "), { delay: 40 });
    console.log("typed");
  } else if (what === "wait") {
    await page.waitForTimeout(+arg[0]);
    console.log("waited", arg[0]);
  } else console.log("open, look, key, click, drag, type, wait, close");
  process.exit(0);
}
