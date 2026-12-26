// Three strangers, each with one thing in his hands: only keys, only a mouse, only a finger. Nobody told them anything: they look at what is lit on the screen and use that.
// And three more: `rude` lets him ride and says no to every invitation, `lazy` clicks once and then folds his arms, `statue` never touches anything at all: the last two must see every scene, like a film.
// Does each of them see the whole day, from the first street to the wall in front of the Colosseum? `rude` never sits down: for him it is enough that the road never ends.
//   node tools/eyes/hands.mjs [keys] [mouse] [finger] [rude] [lazy] [statue] [--from=borgata] [--limit=1100] [--url=https://...]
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
  who = argv.filter((a) => !a.startsWith("--")),
  limit = +(opt.limit ?? 1100);
const server = await serve(opt),
  browser = await chromium.launch({
    channel: "chrome",
    headless: true,
    args: [
      "--enable-unsafe-webgpu",
      "--ignore-gpu-blocklist",
      "--use-angle=metal",
      "--autoplay-policy=no-user-gesture-required",
      "--mute-audio",
      "--hide-scrollbars",
    ],
  });
let bad = 0;
/** What anybody sees without knowing the code: the words that are lit, where they are, and whether the picture moves. */
const look = () => {
  const box = (e) => {
      if (!e) return null;
      const r = e.getBoundingClientRect();
      return r.width ? { x: r.x + r.width / 2, y: r.y + r.height / 2, t: e.textContent.trim().replace(/\s+/g, " ") } : null;
    },
    $ = (s) => document.querySelector(s),
    g = window.roma,
    b = g.rider.bike,
    w = g.journey.world,
    p = w.route.project(b.x, b.z, g.ride.s, 45),
    a = w.route.at(p.s + 4 + Math.abs(b.speed) * 0.8),
    off = Math.atan2(a.x - b.x, a.z - b.z) - b.yaw;
  const hint = $("#hint"),
    ask = $("#ask"),
    open = !!ask && !ask.hidden && getComputedStyle(ask).display !== "none";
  return {
    hint: hint.classList.contains("on") ? { ...box(hint), told: hint.classList.contains("told") } : null,
    leave: $("#leave").classList.contains("on") ? box($("#leave")) : null,
    chips: open ? [...document.querySelectorAll("#ask .chips button")].map(box).filter(Boolean) : [],
    over: document.body.classList.contains("ending"),
    dark: $("#veil").classList.contains("on"),
    say: $("#say").classList.contains("on") ? $("#say").textContent : "",
    v: Math.abs(b.speed),
    off: Math.atan2(Math.sin(off), Math.cos(off)),
    s: g.ride.s,
    scene: g.scene,
    place: g.journey.passage ? "tunnel" : g.journey.place?.name,
    auto: g.auto,
    on: g.rider.mode,
  };
};
const play = async (hand) => {
  const phone = hand === "finger",
    [W, H] = phone ? [390, 844] : [1440, 900],
    ctx = await browser.newContext({
      viewport: { width: W, height: H },
      deviceScaleFactor: phone ? 2 : 1,
      hasTouch: phone,
      isMobile: phone,
    }),
    page = await ctx.newPage(),
    wrong = [];
  page.setDefaultTimeout(60000);
  page.on("pageerror", (e) => wrong.push(`crash: ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error" && !/Failed to load resource/.test(m.text())) wrong.push(m.text().slice(0, 200));
  });
  /* what is not there is named: a loader that gives up says only "Event" */ page.on("response", (r) => {
    if (r.status() >= 400) wrong.push(`${r.status()} ${new URL(r.url()).pathname}`);
  });
  ctx.on("page", (p) => {
    if (p !== page) void p.close().catch(() => {});
  });
  const u = new URL(server.url);
  u.searchParams.set("at", opt.from ?? "borgata");
  if (opt.q ?? phone) u.searchParams.set("q", opt.q ?? "low");
  await page.goto(u.href, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => window.roma?.started);
  // his minutes go by in seconds, and what travels while he rides takes as long as it takes: he waits for it wherever he arrives, or he would be in front of doors that open on nothing
  const settled = async () => {
    for (let k = 0; k < 90; k++) {
      if (
        await page.evaluate(() => {
          const { pack, journey: j } = window.roma;
          return pack.quiet && (!j.passage || !!j.next?.ready);
        })
      )
        return;
      await page.waitForTimeout(500);
    }
    wrong.push("what travels never arrived");
  };
  if (hand === "lazy") await page.mouse.click(W * 0.5, H * 0.45);
  await settled();
  await page.evaluate(() => {
    window.roma.manual = true;
  });
  let t = 0,
    idle = 0,
    held = null,
    still = 0,
    scene = null,
    inside = 0,
    asked = 0,
    tried = new Map(),
    last = ["", 0],
    log = [],
    places = [],
    did = [],
    finish = false;
  const down = new Set();
  const pass = async (s) => {
      await page.evaluate((s) => window.roma.simulate(s), s);
      t += s;
    },
    press = async (k, on) => {
      if (on === down.has(k)) return;
      if (on) {
        down.add(k);
        await page.keyboard.down(k);
      } else {
        down.delete(k);
        await page.keyboard.up(k);
      }
    },
    free = async () => {
      for (const k of [...down]) await press(k, false);
    };
  const touch = async (x, y) => {
      x = Math.max(4, Math.min(W - 4, x));
      y = Math.max(4, Math.min(H - 4, y));
      if (phone) await page.touchscreen.tap(x, y);
      else await page.mouse.click(x, y);
    },
    hold = async (x, y, s) => {
      if (phone) {
        const c = await ctx.newCDPSession(page);
        await c.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] });
        await pass(s);
        await c.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
        await c.detach();
      } else {
        await page.mouse.move(x, y);
        await page.mouse.down();
        await pass(s);
        await page.mouse.up();
      }
    };
  const say = (m) => log.push(`${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")} ${m}`);
  while (t < limit) {
    const e = await page.evaluate(look);
    if (e.place !== places.at(-1)) {
      places.push(e.place);
      say(`-> ${e.place}`);
      await settled();
    }
    if (e.scene !== scene) {
      if (scene && !did.includes(scene)) did.push(scene);
      scene = e.scene;
      inside = 0;
      asked = 0;
      if (scene) say(`   ${scene}`);
      if (scene === "jump" && hand === "rude") {
        finish = true;
        say("said no to everything, and a new day begins");
        break;
      }
    }
    if (e.over && e.place === "colosseo") {
      finish = true;
      say("sits on the wall");
      break;
    }
    const key = `${e.place}|${Math.round(e.s / 3)}|${e.scene}|${e.hint?.t}|${e.say}`;
    if (key !== last[0]) last = [key, t];
    else if (t - last[1] > 45) {
      say(`NOTHING HAPPENS for 45 s at ${e.place} s ${e.s.toFixed(0)} scene ${e.scene} hint ${e.hint?.t}`);
      break;
    }
    if (e.scene) {
      await free();
      inside += 0.5;
      await pass(0.5);
      if (e.dark || inside % 1.5 || hand === "lazy" || hand === "statue") continue;
      if (e.chips.length) {
        if (hand === "keys") {
          if (asked < 2) {
            await page.keyboard.type(asked ? "Where did you study?" : "What do you do?", { delay: 5 });
            await page.keyboard.press("Enter");
          } else await page.keyboard.press("Escape");
        } else if (asked < 3) await touch(e.chips[asked].x, e.chips[asked].y);
        else {
          const l = await page.evaluate(() => {
            const r = document.querySelector("#ask .leave")?.getBoundingClientRect();
            return r && { x: r.x + r.width / 2, y: r.y + r.height / 2 };
          });
          if (l) await touch(l.x, l.y);
        }
        asked++;
        await pass(3.5);
        inside += 3;
        continue;
      }
      // a scene that goes on after half a minute has given what it had: whoever wants to leave looks for the way out
      if (inside > 34 && e.leave) {
        if (hand === "keys") await page.keyboard.press("Escape");
        else await touch(e.leave.x, e.leave.y);
        await pass(1);
        continue;
      }
      if (hand === "keys") {
        await page.keyboard.down("KeyE");
        await pass(e.hint?.told ? 0.9 : 0.1);
        await page.keyboard.up("KeyE");
      } else if (e.hint && !e.hint.told) await touch(e.hint.x, e.hint.y);
      else await hold(W * 0.5, H * 0.52, e.hint?.told ? 0.9 : 0.08);
      continue;
    }
    // something is lit beside the road: he stops there and uses it, once
    if (hand === "statue" || hand === "lazy") {
      await pass(0.5);
      continue;
    }
    if (hand === "rude") {
      idle = e.v < 0.3 ? idle + 0.5 : 0;
      await pass(0.5);
      if (idle > 3) {
        idle = 0;
        await touch(W * 0.5, H * 0.45);
      }
      continue;
    }
    // he said yes to something and the scooter goes there by itself: whoever sees that takes his hands off the keys
    if (e.auto && hand === "keys") {
      await free();
      await pass(0.5);
      continue;
    }
    const h = e.hint,
      n = h ? (tried.get(`${e.place}|${h.t}`) ?? 0) : 0;
    if (h && n < 3) {
      if (hand === "keys" && e.v > 2.4 && n < 1) {
        await press("ArrowUp", false);
        await press("ArrowDown", true);
        await pass(0.25);
        continue;
      }
      await free();
      tried.set(`${e.place}|${h.t}`, n + 1);
      if (hand === "keys") await page.keyboard.press("KeyE");
      else await touch(h.x, h.y);
      if (!n) say(`   uses "${h.t}"`);
      await pass(phone ? 1.5 : 0.75);
      continue;
    }
    if (hand === "keys") {
      await press("ArrowDown", false);
      await press("ArrowUp", true);
      await press("ArrowLeft", e.off > 0.05);
      await press("ArrowRight", e.off < -0.05);
      await pass(0.1);
      continue;
    }
    idle = e.v < 0.3 ? idle + 0.5 : 0;
    await pass(0.5);
    if (idle > 2) {
      idle = 0;
      await touch(W * 0.5, H * 0.45);
    }
  }
  await free();
  const ok = finish && !wrong.length;
  if (!ok) bad++;
  console.log(
    `${ok ? "ok" : "NO"}  only ${hand}: ${(t / 60).toFixed(1)} minutes, did ${did.join(" ") || "nothing"}${wrong.length ? ` | wrong: ${[...new Set(wrong)].slice(0, 4).join(" | ")}` : ""}`,
  );
  if (!ok || opt.log) console.log(log.map((l) => `      ${l}`).join("\n"));
  await ctx.close();
};
try {
  for (const h of ["keys", "mouse", "finger", "rude", "lazy", "statue"]) if (!who.length || who.includes(h)) await play(h);
} catch (e) {
  bad++;
  console.log("NO  ", e.message.slice(0, 400));
}
await browser.close();
await server.close();
process.exit(bad ? 1 : 0);
