// Makes a place again from nothing:  node tools/blender/street/build.mjs <place> [--bozza] [--clip x0,z0,x1,z1] [--work=dir] [--out=dir]
// --bozza (draft): half the lightmap and few samples, for judging shapes.
// Heavy steps go one at a time through $HEAVY when it is set (for example a queue shared with other jobs).
import { spawn } from "node:child_process";
import { existsSync, readFileSync, rmSync } from "node:fs";
import { join } from "node:path";
const args = process.argv.slice(2),
  place = args.find((a) => !a.startsWith("--") && !/^-?\d/.test(a)),
  draft = args.includes("--bozza"),
  ci = args.findIndex((a) => a.startsWith("--clip")),
  clip = ci < 0 ? null : args[ci].includes("=") ? args[ci].split("=")[1] : args[ci + 1];
if (!place) {
  console.error("which place? borgata, sanlorenzo, martes, minerva, colosseo");
  process.exit(1);
}
const here = "tools/blender/street",
  py = join(here, "uvrun.sh"),
  opt = (k, d) => args.find((a) => a.startsWith(`--${k}=`))?.slice(k.length + 3) ?? d,
  work = opt("work", `.lavoro/tmp/strade/build/${place}`),
  tex = ".lavoro/assets/tex",
  out = opt("out", `.lavoro/assets/levels/${place}`);
const queue = process.env.HEAVY?.split(" ") ?? (existsSync(".lavoro/bin/pesante") ? [".lavoro/bin/pesante", "-r", "strade", "--"] : []),
  t0 = Date.now();
const run = (label, cmd, ...a) =>
  new Promise((ok, no) => {
    const t = Date.now(),
      p = spawn(cmd, a, { stdio: ["ignore", "pipe", "pipe"] });
    let o = "";
    p.stdout.on("data", (d) => (o += d));
    p.stderr.on("data", (d) => (o += d));
    p.on("close", (c) => {
      console.log(
        `${label} ${((Date.now() - t) / 1000).toFixed(1)}s`,
        c ? "FAILED\n" + o : (o.match(/^(BAKE|PROBES|GATHER|LIGHTMAP|\w+: \d).*$/gm) ?? []).map((l) => "\n   " + l).join(""),
      );
      c ? no(new Error(label)) : ok();
    });
  });
const heavy = (label, ...a) => run(label, ...queue, ...a);
const reg = JSON.parse(readFileSync("src/world/materials.json")),
  missing = Object.keys(reg.sets).filter((k) => !existsSync(`${tex}/${k}_c.ktx2`));
rmSync(work, { recursive: true, force: true });
await Promise.all([
  missing.length && run("textures", py, `${here}/textures.py`, ...missing),
  ...["leaves", "macro", "signs"]
    .filter(
      (k) =>
        (!existsSync(`${tex}/${k}.ktx2`) && !existsSync(`${tex}/${k}_c.ktx2`)) ||
        (k === "leaves" && !existsSync(".lavoro/tmp/strade/tex/leaves.png")),
    )
    .map((k) => run(k, py, `${here}/sheets.py`, k === "signs" ? "decals" : k)),
  !(existsSync(`${tex}/sky_${place}.ktx2`) && existsSync(`.lavoro/tmp/strade/tex/sky_${place}.json`)) &&
    run("sky", py, `${here}/sheets.py`, `sky:${place}`),
  run("scene", py, "-m", "gen.scene", place, "--out", work, "--scale", draft ? "0.5" : "1", ...(clip ? [`--clip=${clip}`] : [])),
]);
await run("probes", py, `${here}/probes.py`, work, "points");
const night = reg.nights?.includes(place),
  passes = night
    ? ["sky", "lamps", "probes_sky", "probes_lamps", "inside", "probes_inside"]
    : ["sky", "sun", "probes_sky", "probes_sun", "inside", "probes_inside"],
  n = draft ? "16" : "224";
// a draft fits one turn in the queue, a final bake takes a few of about two minutes
if (draft) await heavy("bake", `${here}/bake.sh`, work, n, ...passes);
else
  for (const p of night
    ? [["sky", "probes_sky", "inside", "probes_inside"], ["lamps"], ["probes_lamps"]]
    : [
        ["sky", "sun", "inside", "probes_inside"],
        ["probes_sky", "probes_sun"],
      ])
    await heavy(`bake ${p[0]}`, `${here}/bake.sh`, work, n, ...p);
await Promise.all([run("gather", py, `${here}/probes.py`, work, "gather"), run("light", py, `${here}/light.py`, work)]);
await run("pack", "node", `${here}/pack.mjs`, work, out);
console.log(`${place} in ${((Date.now() - t0) / 1000).toFixed(0)}s, in ${out}`);
