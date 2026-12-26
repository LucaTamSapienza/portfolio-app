// Makes a room again from nothing:   node tools/blender/sets/build.mjs garage|office [--draft] [--from build|maps|pack]
// --draft: grainy light, for judging shapes. --from maps keeps the geometry and its layout, --from pack only packs again.
// Whatever renders goes one step at a time through $HEAVY when it is set (for example a queue shared with other jobs).
// ROOM_WORK, ROOM_BLENDS, ROOM_OUT: other folders, to try something without touching the room everybody plays in.
// Models: Poly Haven comes by itself. The three from Sketchfab (see CREDITS.md) want an account: put each GLB in
// .lavoro/scarichi/interni-{bici,panni,sedia}/model.glb.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, rmSync } from "node:fs";
import { join } from "node:path";
const args = process.argv.slice(2),
  room = args[0],
  draft = args.includes("--draft"),
  from = args.includes("--from") ? args[args.indexOf("--from") + 1] : "build";
if (!/^(garage|office)$/.test(room ?? "") || !/^(build|maps|pack)$/.test(from)) {
  console.error("which room? garage or office   [--draft] [--from build|maps|pack]");
  process.exit(1);
}
const here = "tools/blender/sets",
  py = "tools/blender/street/uvrun.sh",
  tmp = process.env.ROOM_WORK ?? ".lavoro/tmp/interni",
  work = join(tmp, room),
  store = ".lavoro/scarichi",
  blends = process.env.ROOM_BLENDS ?? ".lavoro/blend/interni",
  t0 = Date.now();
const BL = process.env.BLENDER ?? "/Applications/Blender.app/Contents/MacOS/Blender",
  queue = process.env.HEAVY?.split(" ") ?? (existsSync(".lavoro/bin/pesante") ? [".lavoro/bin/pesante", "-r", "interni", "--"] : []);
/** Runs a step, says how long it took and shows only the lines worth reading. Blender leaves with 0 even after a Python error. */
const run = (label, cmd, ...a) =>
  new Promise((ok, no) => {
    const t = Date.now(),
      p = spawn(cmd, a, { stdio: ["ignore", "pipe", "pipe"] });
    let o = "";
    for (const s of [p.stdout, p.stderr]) s.on("data", (d) => (o += d));
    p.on("close", (c) => {
      const bad = c || /Traceback|^Error|^FAILED/m.test(o);
      console.log(
        `${label} ${((Date.now() - t) / 1000).toFixed(0)}s`,
        o
          .split("\n")
          .filter((l) => /^(INFO (triangles|faces|door)|ATLAS|.*MB)/.test(l))
          .map((l) => `\n   ${l.slice(0, 160)}`)
          .join(""),
      );
      if (bad) {
        console.error(o.slice(-3000));
        no(new Error(label));
      } else ok();
    });
  });
const blend = (s) => join(blends, `${room}${s}.blend`),
  cpu = (label, file, script, ...a) =>
    run(label, BL, "-b", ...(file ? [file] : ["--factory-startup"]), "-P", join(here, script), "--", ...a),
  gpu = (label, file, script, ...a) => run(label, ...queue, BL, "-b", file, "-P", join(here, script), "--", ...a);
const wipe = (re) =>
  existsSync(work) &&
  readdirSync(work)
    .filter((f) => re.test(f))
    .forEach((f) => rmSync(join(work, f)));
mkdirSync(work, { recursive: true });
mkdirSync(blends, { recursive: true });
if (from === "build") {
  const need = room === "garage" ? ["bici"] : ["panni", "sedia"],
    miss = need.filter((k) => !existsSync(join(store, `interni-${k}`, "model.glb")));
  if (miss.length) throw new Error(`missing models: ${miss.map((k) => `${store}/interni-${k}/model.glb`).join(", ")}`);
  await run("models", "python3", "-I", join(here, "fetch.py"));
  await Promise.all(["pc_art", "labels", "office_art"].map((k) => run(k, py, join(here, `${k}.py`), join(tmp, "art"))));
  await cpu("scene", null, "build.py", room, blend(""));
  await cpu("flatten", blend(""), "atlas.py", "prep", blend("_flat"));
  await gpu("see", blend("_flat"), "atlas.py", "see");
  await cpu("layout", blend("_flat"), "atlas.py", "pack");
  await cpu("join", blend("_flat"), "atlas.py", "join", blend("_one"));
  await cpu("geometry", blend("_one"), "atlas.py", "geometry");
}
if (from !== "pack") {
  wipe(/_(colour|orm|normal)_\d\.npy$|^light_.*\.npy$|^small_.*\.npz$/);
  const one = blend("_one"),
    n = draft ? "24" : "128",
    bake = (label, ...a) => gpu(label, one, "atlas.py", ...a);
  await Promise.all([
    ...["room", "hero"].map((g) => bake(`maps ${g}`, "bake", g, "colour,orm,normal", g === "room" ? "3" : "4", "0/1")),
    ...["bulb", "day", "screen"].map((k) => bake(`light ${k}`, "light", k, n, "0")),
    ...["bulb", "day,screen"].map((k) => bake(`small things ${k}`, "small", k, draft ? "16" : "64")),
  ]);
  await Promise.all([
    run("maps together", py, join(here, "join.py"), work, "room", "hero"),
    cpu("light together", one, "atlas.py", "clean"),
  ]);
}
await run("sheets", py, join(here, "sheets.py"), work);
await run("pack", "node", join(here, "pack.mjs"), room);
console.log(`${room} in ${((Date.now() - t0) / 1000).toFixed(0)}s, in ${process.env.ROOM_OUT ?? ".lavoro/assets/sets"}/${room}`);
