// The turns nobody writes in the script of a day: whoever is in a hurry, goes back, gets off, reads, runs into the fields.
// Real keys and real buttons on the real page. One line for each trial, `ok` or `NO`.
//   node tools/eyes/oddities.mjs [hurry] [skip] [cut] [words] [fields] [back] [take] [walk] [horn] [again] [alone] [--phone] [--webgl] [--calm] [--dist=dist --assets=folder]
//   hurry   C from each place: the Colosseum, and there the same key is the list      skip    out of every scene halfway
//   words   the text page over the running game, and back                             fields  off the road until there is no road
//   back    the wrong way into the tunnel one has just left                           take    the bars, in the middle of a film take
//   walk    off the scooter, around it, on again                                      horn    pigeons do not like it
//   alone   into every scene, and then nobody touches anything: it has to end by itself
//   --calm  as somebody who has asked his computer for less motion
//   again   the end of the day, and the first street once more                        cut     C in the middle of a scene: the old one must not go on in the new place
import { mkdirSync } from "node:fs";
import { chromium } from "playwright-core";
import { serve } from "./server.mjs";
setTimeout(() => {
  console.log("stuck: stopped after 240 s");
  process.exit(1);
}, 240000).unref();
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
const s = await serve(opt),
  b = await chromium.launch({
    channel: "chrome",
    headless: true,
    args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--use-angle=metal", "--mute-audio"],
  });
let bad = 0;
const say = (n, ok, more) => {
  if (!ok) bad++;
  console.log(`${ok ? "ok" : "NO"}  ${n}  ${typeof more === "string" ? more : JSON.stringify(more)}`);
};
const c = await b.newContext({
  viewport: opt.phone ? { width: 390, height: 844 } : { width: 1280, height: 800 },
  deviceScaleFactor: opt.phone ? 2 : 1,
  hasTouch: !!opt.phone,
  isMobile: !!opt.phone,
  reducedMotion: opt.calm ? "reduce" : "no-preference",
});
const open = async (place) => {
  const p = await c.newPage();
  p.setDefaultTimeout(40000);
  p.wrong = [];
  p.on("pageerror", (e) => p.wrong.push(String(e).slice(0, 200)));
  p.on("response", (r) => {
    if (r.status() >= 400 && !/stills\//.test(r.url())) p.wrong.push(`${r.status()} ${r.url()}`);
  });
  p.on("console", (m) => {
    if (m.type() === "error" && !/Failed to load resource/.test(m.text())) p.wrong.push(m.text().slice(0, 200));
  });
  await p.goto(`${s.url}?at=${place}&q=${opt.q ?? (opt.phone ? "low" : "medium")}${opt.webgl ? "&webgl=1" : ""}`);
  await p.waitForFunction(() => window.roma?.started);
  return p;
};
/** Game time runs as fast as it can, and then a few real frames, because half of the mistakes are in the drawing. */
const live = (p, secs, frames = 6) =>
  p.evaluate(
    async ([secs, frames]) => {
      const g = window.roma;
      await g.simulate(secs);
      for (let i = 0; i < frames; i++) await new Promise((r) => requestAnimationFrame(r));
      return {
        place: g.journey.passage ? "tunnel" : g.journey.place?.name,
        s: +g.ride.s.toFixed(1),
        scene: g.scene,
        auto: g.auto,
        mode: g.rider.mode,
        v: +g.rider.bike.speed.toFixed(1),
        said: document.querySelector("#say").textContent,
      };
    },
    [secs, frames],
  );
const until = async (p, test, secs, step = 0.5) => {
  for (let t = 0; t < secs; t += step) {
    const r = await live(p, step, 1);
    if (test(r)) return { ...r, after: +(t + step).toFixed(1) };
  }
  return { ...(await live(p, 0.1)), after: null };
};
const clean = (p) => [...new Set(p.wrong)].slice(0, 3);

if (does("hurry"))
  for (const place of ["borgata", "sanlorenzo", "martes", "minerva"]) {
    const p = await open(place);
    await live(p, 1.5);
    const t = Date.now();
    await p.keyboard.press("KeyC");
    await p.waitForFunction(() => window.roma.there && !window.roma.scene).catch(() => {});
    const ms = Date.now() - t,
      r = await live(p, 1);
    let list = "not asked";
    if (place === "minerva") {
      await p.keyboard.press("KeyC");
      await p.waitForTimeout(500);
      list = await p.evaluate(() => {
        const w = document.querySelector("#work").getBoundingClientRect();
        return location.hash === "#text" && window.roma.paused && w.top < innerHeight * 0.8 && w.bottom > 0;
      });
      await p.screenshot({ path: `${out}/odd-list${opt.phone ? "-phone" : ""}.jpg`, type: "jpeg", quality: 80 });
      await p.keyboard.press("Escape");
      await p.waitForTimeout(400);
      const on = await p.evaluate(() => !window.roma.paused && location.hash !== "#text");
      list = list && on;
    }
    say(`in a hurry, from ${place}`, r.place === "colosseo" && !r.scene && list !== false && !p.wrong.length, {
      ms,
      list,
      wrong: clean(p),
    });
    await p.close();
  }
if (does("skip"))
  for (const [place, id] of [
    ["borgata", "home"],
    ["borgata", "piano"],
    ["martes", "office"],
    ["minerva", "ask"],
    ["colosseo", "muretto"],
  ]) {
    const p = await open(place);
    await p.evaluate((id) => {
      const g = window.roma,
        s = g.playing.flatMap((q) => q.spots).find((q) => q.id === id);
      for (const q of g.playing) for (const o of q.spots) if (o !== s) o.done = true;
      g.stand(Math.max(2, s.s - (g.journey.place.open?.[0] ?? 0) - 24));
      g.auto = g.alone = true;
    }, id);
    const at = await until(p, (r) => r.scene === id, 40);
    let out_ = null,
      card = null;
    if (at.after) {
      await live(p, 1.2);
      await p.keyboard.press("Escape");
      if (id === "muretto") {
        card = await until(p, (r) => /come say hi/i.test(r.said), 12);
        await live(p, 1.5);
        await p.keyboard.press("Escape");
      }
      out_ = await until(p, (r) => !r.scene, 14);
    }
    const on = out_?.after ? await live(p, 6) : null;
    say(`out of ${id} halfway`, !!at.after && !!out_?.after && !p.wrong.length, {
      in: at.after,
      card: card?.after,
      out: out_?.after,
      then: on && `${on.place} ${on.s} ${on.mode} ${on.v} m/s`,
      wrong: clean(p),
    });
    await p.close();
  }
if (does("alone"))
  for (const [place, id] of [
    ["borgata", "home"],
    ["borgata", "piano"],
    ["borgata", "tweet"],
    ["sanlorenzo", "panda"],
    ["martes", "office"],
    ["minerva", "ask"],
  ])
    for (const by of ["key", "autopilot"]) {
      const p = await open(place),
        found = await p.evaluate(
          async ([id, by]) => {
            const g = window.roma,
              s = g.playing.flatMap((q) => q.spots).find((q) => q.id === id);
            if (!s) return false;
            for (const q of g.playing) for (const o of q.spots) if (o !== s) o.done = true;
            g.stand(Math.max(2, s.s - (g.journey.place.open?.[0] ?? 0) - 6));
            g.alone = by !== "key";
            g.auto = !g.alone ? false : true;
            await g.simulate(0.5);
            void g.perform(s);
            return true;
          },
          [id, by],
        );
      const a = found ? await until(p, (r) => !r.scene, 90, 1) : null,
        then = a?.after ? await live(p, 5) : null;
      say(`nobody touches ${id}, in by ${by}`, !!a?.after && !p.wrong.length, {
        over: a?.after,
        then: then && `${then.place} ${then.s} ${then.mode} ${then.v} m/s`,
        wrong: clean(p),
      });
      await p.close();
    }
if (does("words")) {
  const p = await open("borgata");
  await p.evaluate(() => {
    const g = window.roma;
    g.auto = g.alone = true;
    g.rider.bike.engineOn = true;
  });
  await live(p, 2);
  /* now, and not when he stops in front of the garage: a small screen puts the link away while he rides */ await p.evaluate(() =>
    document.querySelector("#to-text").click(),
  );
  await p.waitForTimeout(700);
  await p.screenshot({ path: `${out}/odd-words${opt.phone ? "-phone" : ""}.jpg`, type: "jpeg", quality: 80 });
  const a = await p.evaluate(() => ({
    s: window.roma.ride.s,
    paused: window.roma.paused,
    seen:
      [0.2, 0.5, 0.9].every((k) => document.elementFromPoint(innerWidth * k, innerHeight * 0.6)?.closest("#text")) &&
      +getComputedStyle(document.querySelector("#text")).opacity === 1,
    focus: document.activeElement?.id,
  }));
  await p.keyboard.press("KeyC");
  await p.keyboard.press("KeyW");
  await p.waitForTimeout(600);
  const m = await p.evaluate(() => window.roma.ride.s);
  await p.click("#text a.back");
  await p.waitForTimeout(1200);
  const z = await p.evaluate(() => ({
    s: window.roma.ride.s,
    paused: window.roma.paused,
    scene: window.roma.scene,
    place: window.roma.journey.place.name,
  }));
  say(
    "reads for a while",
    a.paused &&
      a.seen &&
      a.focus === "text" &&
      Math.abs(m - a.s) < 0.01 &&
      !z.paused &&
      z.s > a.s + 2 &&
      z.place === "borgata" &&
      !p.wrong.length,
    { a, z, wrong: clean(p) },
  );
  await p.close();
}
if (does("fields"))
  for (const place of ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"]) {
    // straight out of the map, wherever it is thinnest, as fast as it goes
    const p = await open(place),
      r0 = await p.evaluate(async () => {
        const g = window.roma,
          w = g.journey.world,
          b = g.rider.bike,
          [a0, a1] = g.journey.place.open ?? [0, 100];
        let best = null;
        for (let s = a0 + 20; s < a1 - 20; s += 7)
          for (const side of [-1, 1]) {
            const a = w.route.at(s);
            for (let d = 8; d < 90; d += 3) {
              const x = a.x + Math.cos(a.yaw) * side * d,
                z = a.z - Math.sin(a.yaw) * side * d,
                f = w.wild?.(x, z) ?? 0;
              if (f > 9.5 && !w.walls.hit(x, z, 0.7)) {
                if (!best || d < best.d) best = { d, x, z, s };
                break;
              }
            }
          }
        if (!best) return null;
        b.place(best.x, best.z, 0, w.ground);
        g.auto = false;
        return best;
      });
    if (!r0) {
      say(`into the fields, ${place}`, true, "there is no way out of the streets");
      await p.close();
      continue;
    }
    const r = await until(p, (q) => /other way/.test(q.said), 6),
      d = await p.evaluate(() => {
        const g = window.roma,
          b = g.rider.bike,
          a = g.journey.world.route.project(b.x, b.z);
        return +a.d.toFixed(1);
      });
    say(`into the fields, ${place}`, !!r.after && d < 6 && !p.wrong.length, {
      from: +r0.d.toFixed(0),
      after: r.after,
      offTheRoad: d,
      wrong: clean(p),
    });
    await p.close();
  }
if (does("back"))
  for (const place of ["sanlorenzo", "martes", "minerva"]) {
    const p = await open(place);
    await p.evaluate(() => {
      const g = window.roma;
      g.stand(14);
      const b = g.rider.bike;
      b.place(b.x, b.z, b.yaw + Math.PI, g.journey.world.ground);
      g.rig.snap(g.rider.subject());
    });
    await p.keyboard.down("KeyW");
    const r = await live(p, 9);
    await p.screenshot({ path: `${out}/odd-back-${place}.jpg`, type: "jpeg", quality: 80 });
    await p.keyboard.up("KeyW");
    // the tunnel goes back in the years too: at its end there is the place before, and from there he can be taken along again
    await p.evaluate(() => {
      window.roma.auto = true;
    });
    const was = { sanlorenzo: "borgata", martes: "sanlorenzo", minerva: "martes" }[place],
      z = await until(p, (q) => q.place === was, 70, 1),
      on = z.after ? await live(p, 5) : null;
    await p.screenshot({ path: `${out}/odd-before-${place}.jpg`, type: "jpeg", quality: 80 });
    say(`the wrong way, ${place}`, r.place === "tunnel" && !!z.after && on.mode === "ride" && !p.wrong.length, {
      after9: `${r.place} ${r.s} ${r.v} m/s`,
      then: `${z.place} after ${z.after}`,
      on: on && `${on.place} ${on.s} ${on.v} m/s`,
      wrong: clean(p),
    });
    await p.close();
  }
if (does("cut"))
  for (const [place, id, wait] of [
    ["borgata", "home", 1],
    ["borgata", "home", 7],
    ["borgata", "home", 13],
    ["borgata", "piano", 3],
    ["borgata", "tweet", 0.1],
    ["sanlorenzo", "panda", 1.6],
    ["martes", "office", 3],
    ["martes", "office", 12],
    ["martes", "office", 20],
    ["minerva", "ask", 8],
  ]) {
    const p = await open(place);
    /* the other scooter comes after everything that is needed to leave */ if (id === "tweet")
      await p.waitForFunction(() => window.roma.rider.garage.tweet);
    await p.evaluate((id) => {
      const g = window.roma,
        s = g.playing.flatMap((q) => q.spots).find((q) => q.id === id);
      for (const q of g.playing) for (const o of q.spots) if (o !== s) o.done = true;
      g.stand(Math.max(2, s.s - (g.journey.place.open?.[0] ?? 0) - (s.quiet ? 6 : 24)));
      g.auto = g.alone = !s.quiet;
      /* the autopilot goes past what is only for who looks around */ if (s.quiet) void g.perform(s);
    }, id);
    const at = await until(p, (r) => r.scene === id, 40, 0.1);
    await live(p, wait);
    const was = await p.evaluate(() => window.roma.scene);
    await p.evaluate(() => document.activeElement?.blur?.());
    await p.keyboard.press("KeyC");
    await p.waitForFunction(() => window.roma.there && !window.roma.scene).catch(() => {});
    await live(p, 6);
    const z = await p.evaluate(() => {
      const g = window.roma,
        b = g.rider.bike,
        c = g.rig.camera,
        m = g.journey.place.plan.markers.spawn,
        a = g.journey.world.route.project(b.x, b.z);
      return {
        place: g.journey.place.name,
        scene: g.scene,
        mode: g.rider.mode,
        doing: g.rider.doing,
        eye: +Math.hypot(b.x - c.position.x, b.z - c.position.z).toFixed(1),
        staged: g.rig.staged,
        layers: c.layers.mask,
        fromSpawn: +Math.hypot(b.x - m.x, b.z - m.z).toFixed(0),
        offTheRoad: +a.d.toFixed(1),
        leave: document.querySelector("#leave").classList.contains("on"),
        ask: !document.querySelector("#ask").hidden,
        black: [...document.querySelectorAll("#veil, #dark")].some((e) => e.classList.contains("on")),
      };
    });
    await p.screenshot({ path: `${out}/odd-cut-${id}-${wait}.jpg`, type: "jpeg", quality: 80 });
    say(
      `away from ${id} after ${wait} s`,
      was === id &&
        z.place === "colosseo" &&
        !z.scene &&
        z.mode === "ride" &&
        !z.doing &&
        z.eye < 8 &&
        !z.staged &&
        z.layers === 1 &&
        z.offTheRoad < 6 &&
        !z.leave &&
        !z.ask &&
        !z.black &&
        !p.wrong.length,
      { in: at.after, was, ...z, wrong: clean(p) },
    );
    await p.close();
  }
if (does("take"))
  for (const [place, at] of [
    ["borgata", 70],
    ["sanlorenzo", 140],
    ["colosseo", 420],
  ]) {
    const p = await open(place);
    await p.evaluate((at) => {
      const g = window.roma;
      for (const q of g.playing) for (const o of q.spots) o.done = true;
      g.stand(at);
      g.auto = g.alone = true;
    }, at);
    await live(p, 1.6);
    const angle = () =>
      p.evaluate(() => {
        const g = window.roma,
          c = g.rig.camera,
          b = g.rider.bike,
          d = Math.atan2(b.x - c.position.x, b.z - c.position.z) - b.yaw - g.rig.bias.yaw;
        /* some places look aside for everybody */ return {
          off: +Math.abs(Math.atan2(Math.sin(d), Math.cos(d))).toFixed(2),
          far: +Math.hypot(b.x - c.position.x, b.z - c.position.z).toFixed(1),
        };
      });
    const a = await angle();
    await p.keyboard.down("KeyW");
    const r = await live(p, 2.4),
      z = await angle();
    await p.keyboard.up("KeyW");
    say(`takes the bars, ${place}`, !r.auto && z.off < 0.6 && z.far < 7 && !p.wrong.length, { film: a, mine: z, v: r.v, wrong: clean(p) });
    await p.close();
  }
if (does("walk"))
  for (const place of ["borgata", "colosseo"]) {
    const p = await open(place);
    await p.evaluate(() => {
      const g = window.roma;
      for (const q of g.playing) for (const o of q.spots) o.done = true;
      g.stand(40);
      g.auto = false;
      g.rider.bike.speed = 0;
    });
    await live(p, 0.4);
    await p.keyboard.press("KeyF");
    const a = await until(p, (r) => r.mode === "walk", 5);
    await live(p, 1.5);
    const where = () =>
        p.evaluate(() => {
          const r = window.roma.rider;
          return [r.x, r.z, r.toBike];
        }),
      q = await where();
    await p.keyboard.down("KeyW");
    await live(p, 1.6);
    await p.keyboard.up("KeyW");
    await p.keyboard.down("KeyD");
    await live(p, 1);
    await p.keyboard.up("KeyD");
    const w = await where();
    await p.screenshot({ path: `${out}/odd-walk-${place}.jpg`, type: "jpeg", quality: 80 });
    await p.keyboard.down("KeyS");
    await live(p, 1.6);
    await p.keyboard.up("KeyS");
    await p.keyboard.press("KeyF");
    let z = await until(p, (r) => r.mode === "ride", 9);
    if (!z.after) {
      await p.click("#auto").catch(() => {});
      z = await until(p, (r) => r.mode === "ride", 9);
    }
    say(`on foot, ${place}`, !!a.after && Math.hypot(w[0] - q[0], w[1] - q[1]) > 1.2 && !!z.after && !p.wrong.length, {
      off: a.after,
      walked: +Math.hypot(w[0] - q[0], w[1] - q[1]).toFixed(1),
      on: z.after,
      wrong: clean(p),
    });
    await p.close();
  }
if (does("horn")) {
  const p = await open("borgata"),
    high = () =>
      p.evaluate(() =>
        Math.max(
          ...window.roma.stage.scene
            .getObjectsByProperty("name", "pigeon")
            .map((o) => o.getWorldPosition(new window.roma.rig.camera.position.constructor()).y),
          -99,
        ),
      );
  await p.evaluate(() => {
    window.roma.stand(14);
    window.roma.auto = false;
  });
  await live(p, 0.5);
  const a = await high();
  await p.keyboard.press("KeyH");
  await live(p, 2.5);
  const z = await high();
  say("the horn", a === -99 || z > a + 1.5, { a: +a.toFixed(1), z: +z.toFixed(1), wrong: clean(p) });
  await p.close();
}
if (does("again"))
  for (const by of ["autopilot", "hand"]) {
    const p = await open("colosseo");
    await p.evaluate((by) => {
      const g = window.roma,
        l = g.playing.flatMap((q) => q.spots),
        s = l.find((q) => q.id === "muretto");
      for (const o of l) if (o !== s) o.done = true;
      g.stand(s.s - g.journey.place.open[0] - 14);
      if (by === "hand") {
        g.gone = true;
        void g.perform(s);
      } else g.auto = g.alone = true;
    }, by);
    const a = await until(p, (r) => /come say hi/i.test(r.said), 60);
    await live(p, 1.5);
    const b2 = await p.evaluate(
      () =>
        [...document.querySelectorAll("button,a")].filter((e) => /one more ride/i.test(e.textContent) && e.getClientRects().length).length,
    );
    await p.screenshot({ path: `${out}/odd-end${opt.phone ? "-phone" : ""}.jpg`, type: "jpeg", quality: 80 });
    if (b2)
      await p.evaluate(() =>
        [...document.querySelectorAll("button,a")].find((e) => /one more ride/i.test(e.textContent) && e.getClientRects().length).click(),
      );
    const z = await until(p, (r) => r.place === "borgata" && !r.scene, 80, 1);
    /* and there it is the first morning again: nobody touches anything, and it leaves by itself */ const w = await until(
      p,
      (r) => r.place === "borgata" && r.v > 3,
      12,
      1,
    );
    say(`one more ride, there by ${by}`, !!a.after && b2 > 0 && z.place === "borgata" && !z.scene && !!w.after && !p.wrong.length, {
      end: a.after,
      button: b2,
      after: z.after,
      leaves: w.after,
      then: `${w.place} ${w.s}`,
      wrong: clean(p),
    });
    await p.close();
  }
await b.close();
await s.close();
process.exit(bad ? 1 : 0);
