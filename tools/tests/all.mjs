// Every test of the folder, a few at a time. Prints each one when it is over, and fails if any does.   npm test [name...]
import { spawn } from "node:child_process";
import { readdirSync } from "node:fs";

const here = new URL(".", import.meta.url).pathname,
  asked = process.argv.slice(2),
  names = readdirSync(here)
    .filter((f) => f.endsWith(".mjs") && f !== "all.mjs")
    .map((f) => f.slice(0, -4))
    .filter((n) => !asked.length || asked.includes(n)),
  bad = [];
const run = (n) =>
  new Promise((done) => {
    const t = Date.now(),
      p = spawn(process.execPath, ["--experimental-transform-types", "--no-warnings", `${here}${n}.mjs`]);
    let out = "";
    p.stdout.on("data", (d) => (out += d));
    p.stderr.on("data", (d) => (out += d));
    p.on("close", (code) => {
      if (code) bad.push(n);
      console.log(`== ${n}: ${code ? "FAILED" : "ok"} in ${((Date.now() - t) / 1000).toFixed(0)} s\n${out.trimEnd()}`);
      done();
    });
  });
await Promise.all(
  [0, 1, 2, 3].map(async () => {
    while (names.length) await run(names.shift());
  }),
);
if (bad.length) {
  console.log(`failed: ${bad.join(", ")}`);
  process.exit(1);
}
