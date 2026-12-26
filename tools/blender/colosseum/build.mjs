// Makes the Colosseum again from nothing:  node tools/blender/colosseum/build.mjs [--draft] [--only s1a,s2b] [--from carve|maps|light|pack] [--work dir] [--out dir]
// --draft: coarser stone and fewer samples, for judging shapes. The bakes go through $HEAVY, a few pieces per turn.
// The stains come from a CC BY photo scan (see CREDITS.md): $SCAN is its .glb. Without it the wall keeps only its own dirt.
import { spawn, execFileSync } from "node:child_process";
import { existsSync, mkdirSync } from "node:fs";
const args = process.argv.slice(2),
  opt = (k) => {
    const i = args.indexOf(k);
    return i < 0 ? null : args[i + 1];
  },
  draft = args.includes("--draft"),
  here = "tools/blender/colosseum",
  py = `${here}/uvrun.sh`;
const work = opt("--work") ?? ".lavoro/tmp/colosseo/p",
  out = opt("--out") ?? ".lavoro/assets/colosseum",
  scan = ".lavoro/tmp/colosseo/facciata",
  blender = process.env.BLENDER ?? "/Applications/Blender.app/Contents/MacOS/Blender",
  heavy = process.env.HEAVY?.split(" ") ?? (existsSync(".lavoro/bin/pesante") ? [".lavoro/bin/pesante", "-r", "colosseo-luce", "--"] : []);
const steps = ["carve", "maps", "light", "pack"],
  from = Math.max(0, steps.indexOf(opt("--from") ?? "carve")),
  t0 = Date.now();
for (const d of [work, out]) mkdirSync(d, { recursive: true });
const all = execFileSync(py, ["-c", "from plan import PIECES; print(*PIECES)"]).toString().trim().split(" "),
  some = opt("--only")?.split(",") ?? all;
const run = (cmd, a, keep) =>
  new Promise((ok, no) => {
    const p = spawn(cmd, a, { stdio: ["ignore", "pipe", "pipe"], env: { ...process.env, THREADS: "3" } });
    let o = "";
    p.stdout.on("data", (d) => (o += d));
    p.stderr.on("data", (d) => (o += d));
    p.on("close", (c) => {
      console.log(
        c
          ? o
          : o
              .split("\n")
              .filter((l) => keep.test(l))
              .join("\n"),
      );
      c ? no(new Error(`${cmd} ${a.slice(0, 3)}`)) : ok();
    });
  });
const groups = (list, n) => list.reduce((g, x, i) => (i % n ? g[g.length - 1].push(x) : g.push([x]), g), []),
  three = async (jobs) => {
    const q = [...jobs];
    await Promise.all(
      [0, 1, 2].map(async () => {
        while (q.length) await q.shift()();
      }),
    );
  };
if (from < 1)
  await three(groups(some, 2).map((g) => () => run(py, [`${here}/sculpt.py`, work, ...g, "--h", draft ? "0.035" : "0.025"], /grid/)));
if (from < 2) await three(groups(some, 2).map((g) => () => run(py, [`${here}/maps.py`, work, ...g], /charts|still/)));
if (from < 3)
  for (const g of groups([...some, "ground"], draft ? 5 : 3))
    await run(
      heavy[0] ?? blender,
      [
        ...heavy.slice(1),
        ...(heavy.length ? [blender] : []),
        "-b",
        "--factory-startup",
        "-P",
        `${here}/light.py`,
        "--",
        work,
        draft ? "48" : "192",
        draft ? "256" : "320",
        ...g,
      ],
      /^LIGHT|Error/,
    );
const model = process.env.SCAN ?? ".lavoro/scarichi/colosseo-facciata/model.glb";
if (!existsSync(`${scan}/mesh.npz`) && existsSync(model)) await run(py, ["-I", `${here}/scan.py`, model, scan], /Error/);
await Promise.all([
  run(py, [`${here}/sheets.py`, work, out], /SHEETS/),
  existsSync(`${scan}/mesh.npz`) && run(py, [`${here}/stains.py`, scan, `${work}/stains.png`], /stain/),
]);
await run("node", [`${here}/pack.mjs`, work, out, ...(draft ? ["--draft"] : [])], /PACK|:/);
console.log(`the Colosseum in ${Math.round((Date.now() - t0) / 1000)}s`);
