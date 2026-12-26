// The two pictures of the roads, compressed. Distances and not colours, so no format that thinks all channels run together.
// node tools/blender/street/roadmaps.mjs <place> <folder of its level>   paints them again without touching geometry or light
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export function roadmaps(from, to) {
  for (const [name, loss] of [
    ["road", 1.5],
    ["marks", 1],
  ])
    if (existsSync(join(from, `${name}.png`)))
      execFileSync(
        "nice",
        [
          "basisu",
          "-file",
          join(from, `${name}.png`),
          "-uastc",
          "-uastc_level",
          "2",
          "-uastc_rdo_l",
          `${loss}`,
          "-linear",
          "-mipmap",
          "-ktx2",
          "-output_file",
          join(to, `${name}.ktx2`),
        ],
        { stdio: "ignore" },
      );
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [place, level] = process.argv.slice(2),
    here = dirname(fileURLToPath(import.meta.url)),
    tmp = mkdtempSync(join(tmpdir(), "roads-"));
  execFileSync("sh", [join(here, "uvrun.sh"), join(here, "roads.py"), place, join(level, "level.json"), tmp], { stdio: "inherit" });
  roadmaps(tmp, level);
  if (!process.env.KEEP) rmSync(tmp, { recursive: true });
  else console.log(tmp);
}
