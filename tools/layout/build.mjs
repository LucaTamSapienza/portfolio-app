// node tools/layout/build.mjs [place ...]   writes src/world/layouts/<place>.json, and a map picture with --map <dir>
import { readdirSync, writeFileSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url)),
  root = join(here, "../..");
const args = process.argv.slice(2),
  mi = args.indexOf("--map"),
  mapDir = mi >= 0 ? args.splice(mi, 2)[1] : null;
const names = args.length
  ? args
  : readdirSync(join(here, "places"))
      .filter((f) => f.endsWith(".mjs"))
      .map((f) => f.slice(0, -4));

for (const name of names) {
  const place = (await import(pathToFileURL(join(here, "places", name + ".mjs")).href)).default.build();
  writeFileSync(join(root, "src/world/layouts", name + ".json"), JSON.stringify(place));
  const kb = Math.round(JSON.stringify(place).length / 1024);
  console.log(
    `${name}: ${place.buildings.length} buildings, ${place.props.length} props, ${place.areas.length} areas, route ${Math.round(place.route.reduce((s, p, i, a) => s + (i ? Math.hypot(p[0] - a[i - 1][0], p[1] - a[i - 1][1]) : 0), 0))} m, ${kb} KB`,
  );
  if (mapDir) await picture(place, join(mapDir, name + ".png"));
}

async function picture(o, file) {
  const { default: sharp } = await import("sharp");
  const [x0, z0, x1, z1] = o.bounds,
    k = Math.min(1500 / (x1 - x0), 1500 / (z1 - z0));
  // seen from above with +z up and the rider's left on the left
  const X = (x) => ((x1 - x) * k).toFixed(1),
    Z = (z) => ((z1 - z) * k).toFixed(1),
    P = (r) => r.map((p) => `${X(p[0])},${Z(p[1])}`).join(" ");
  const col = { asphalt: "#55585e", sampietrini: "#6d6a63", sidewalk: "#a9a59a", travertine: "#c9bfa8", water: "#3e6d8c", dirt: "#8a7a58" };
  const st = { umbertino: "#d9a066", borgata: "#e2c48f", palazzina: "#b5654a", rationalist: "#d8d0bd", school: "#c7b08a" };
  let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${((x1 - x0) * k) | 0}" height="${((z1 - z0) * k) | 0}"><rect width="100%" height="100%" fill="#7f8f62"/>`;
  for (const a of o.areas)
    s += `<path fill-rule="evenodd" fill="${col[a.surface] ?? "#f0f"}" d="M${P(a.outer)}Z ${a.holes.map((h) => `M${P(h)}Z`).join(" ")}"/>`;
  for (const b of o.buildings)
    s += `<polygon points="${P(b.poly)}" fill="${st[b.style] ?? "#ddd"}" stroke="#222"/><line x1="${X(b.poly[0][0])}" y1="${Z(b.poly[0][1])}" x2="${X(b.poly[1][0])}" y2="${Z(b.poly[1][1])}" stroke="#c00" stroke-width="3"/>`;
  for (const w of o.walls) s += `<polyline points="${P(w.pts)}" fill="none" stroke="#fff" stroke-width="3"/>`;
  for (const p of o.props)
    s += `<circle cx="${X(p.x)}" cy="${Z(p.z)}" r="4" fill="${/pine|tree|cypress|oleander/.test(p.type) ? "#2f5b2a" : "#234"}"/>`;
  s += `<polyline points="${P(o.route)}" fill="none" stroke="#ffd23f" stroke-width="2" stroke-dasharray="8 6"/>`;
  for (const [id, m] of [...Object.entries(o.markers), ...Object.entries(o.portals)])
    s += `<circle cx="${X(m.x)}" cy="${Z(m.z)}" r="6" fill="#e33"/><text x="${+X(m.x) + 8}" y="${+Z(m.z) + 5}" font-size="16" font-family="Helvetica" fill="#fff" stroke="#000" stroke-width=".4">${id}</text>`;
  mkdirSync(dirname(file), { recursive: true });
  await sharp(Buffer.from(s + "</svg>"))
    .png()
    .toFile(file);
}
