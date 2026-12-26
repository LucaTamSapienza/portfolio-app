// Writes down what the game really asks for: only that goes to the visitor (tools/assets/build.mjs reads it).
//   node tools/eyes/asked.mjs            opens every place, on a computer and on a phone, then rides a whole day with its scenes
//   node tools/eyes/asked.mjs --quick    without the day: enough when only the order of the first files has changed
// Run it again when somebody adds a file. It reads the game as it is now, never the finished site.
import { chromium } from "playwright-core";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { dev } from "./server.mjs";
setTimeout(() => {
  console.log("stuck: stopped after 240 s");
  process.exit(1);
}, 240000).unref();
import { SCENES } from "./scenes.mjs";
const quick = process.argv.includes("--quick"),
  out = new URL("../assets/asked.json", import.meta.url),
  PLACES = ["borgata", "sanlorenzo", "martes", "minerva", "colosseo"],
  s = await dev(),
  files = {},
  first = {};
const b = await chromium.launch({
  channel: "chrome",
  headless: true,
  args: [
    "--enable-unsafe-webgpu",
    "--ignore-gpu-blocklist",
    "--use-angle=metal",
    "--mute-audio",
    "--autoplay-policy=no-user-gesture-required",
  ],
});
const note = (l, where) => {
    for (const { path } of l) if (!path.endsWith("/")) (files[path] ??= new Set()).add(where);
  },
  read = (p) => p.evaluate(() => window.roma.pack.asked);
async function visit(place, phone, more) {
  const c = await b.newContext({
      viewport: phone ? { width: 390, height: 844 } : { width: 960, height: 600 },
      deviceScaleFactor: 1,
      hasTouch: phone,
      isMobile: phone,
    }),
    p = await c.newPage();
  p.setDefaultTimeout(90000);
  p.on("pageerror", (e) => console.log("crash", place, String(e).slice(0, 300)));
  let doing = "start",
    told = new Set();
  p.on("console", (m) => {
    const t = m.text().replace(/\s+/g, " ").slice(0, 260),
      k = `${doing}${t.slice(0, 60)}`;
    if (/WebGPU|validation|THREE|asset /.test(t) && m.type() !== "log" && !told.has(k)) {
      told.add(k);
      console.log(`${place} ${phone ? "phone" : "desk"}, ${doing}: ${t}`);
    }
  });
  await p.goto(`${s.url}?at=${place}&q=${phone ? "low" : "high"}`);
  await p.waitForFunction(() => window.roma?.started);
  const l = await read(p);
  first[`${place}|${phone ? "phone" : "desk"}`] = l.filter((a) => !a.riding).map((a) => a.path);
  await p.evaluate(() => void window.roma.sound.start());
  await p.waitForFunction(() => window.roma.pack.quiet);
  await more?.(p, (what) => (doing = what));
  note(await read(p), phone ? "phone" : "desk");
  await c.close();
}
// two pages at a time: they load, they hardly draw
const todo = PLACES.flatMap((q) => [
  [q, false],
  [q, true],
]);
await Promise.all(
  [0, 1].map(async () => {
    for (let t = todo.shift(); t; t = todo.shift()) await visit(...t);
  }),
);
if (!quick)
  for (const phone of [false, true])
    await Promise.all(
      PLACES.map((q) =>
        visit(q, phone, async (p, now) => {
          // every scene of the place, so that what it opens is there too
          await p.evaluate(() => {
            window.roma.manual = true;
          });
          for (const x of SCENES.filter(
            (x) => x.place === q && /home-1|piano|tweet|mural-1|storm-1|panda|office|minerva-ask|minerva-answer|colosseum-sit/.test(x.name),
          )) {
            now(x.name);
            await p
              .evaluate((js) => (0, eval)(`(async()=>{const g=window.roma,sim=(t)=>g.simulate(t),key=(k)=>g.input.emit(k);${js}})()`), x.js)
              .catch((e) => console.log(x.name, e.message.slice(0, 200)));
          }
          for (const id of await p.evaluate(() => window.roma.playing.flatMap((q) => q.spots.filter((s) => !s.link).map((s) => s.id)))) {
            now(id);
            await p.evaluate((id) => {
              const g = window.roma,
                s = g.playing.flatMap((q) => q.spots).find((q) => q.id === id);
              if (s && !g.scene) void g.perform(s);
              return g.simulate(6);
            }, id);
            await p.evaluate(() => window.roma.input.emit("back"));
            await p.evaluate(() => window.roma.simulate(4));
          }
          await p.waitForTimeout(400);
        }),
      ),
    );
if (quick && existsSync(out)) for (const [f, w] of Object.entries(JSON.parse(readFileSync(out, "utf8")).files)) note([{ path: f }], w[0]);
const stills = PLACES.flatMap((p) => [`stills/${p}.webp`, `stills/${p}-tall.webp`]);
note(
  stills.map((path) => ({ path })),
  "page",
);
writeFileSync(
  out,
  JSON.stringify(
    {
      files: Object.fromEntries(
        Object.entries(files)
          .sort()
          .map(([k, v]) => [k, [...v].sort()]),
      ),
      first: Object.fromEntries(Object.entries(first).sort()),
    },
    null,
    1,
  ) + "\n",
);
console.log(
  Object.keys(files).length,
  "files;",
  Object.entries(first)
    .map(([k, l]) => `${k} ${l.length}`)
    .join(", "),
);
await b.close();
await s.close();
process.exit(0);
