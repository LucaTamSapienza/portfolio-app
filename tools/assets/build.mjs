// The last step before the visitor: takes the files that the game really asks for, makes the light and the sharp version of
// each, packs them, and names them after their contents so that a browser may keep them for ever.
//   node tools/assets/build.mjs [--from=.lavoro/assets] [--to=public/assets] [--asked=list.json]
// What the game asks for is written in asked.json, by tools/eyes/asked.mjs. How each file is treated is in recipes.mjs.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { availableParallelism } from "node:os";
import { basename, dirname, extname, join } from "node:path";
import { constants, zstdCompress } from "node:zlib";
import { promisify } from "node:util";
import sharp from "sharp";
import { BARE, LITE, RICH, STAY, called, heavy } from "../../src/world/spare.ts";
import { close, lean, needed, only, open, pick, squeeze, street, strip, weights } from "./glb.mjs";
import { mini, shrink, softer } from "./ktx.mjs";
import { AIR, BODIES, FUR, LONE, PICTURES, PIECES, RAW, SPLIT, STREET, TABLES, TEXTURES } from "./recipes.mjs";

const opt = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, "").split("="))),
  from = opt.from ?? ".lavoro/assets",
  to = opt.to ?? "public/assets",
  LIMIT = 25e6;
const asked = JSON.parse(readFileSync(opt.asked ?? new URL("./asked.json", import.meta.url), "utf8")),
  sha = (b) => createHash("sha256").update(b).digest("hex");
// making a version is slow and most files do not change from one day to the next: what was made is kept by content
const VERSION = "1",
  shelf = opt.cache ?? ".lavoro/tmp/pack-cache";
mkdirSync(shelf, { recursive: true });
const kept = async (what, b, make) => {
  const f = join(shelf, sha(`${VERSION}|${what}|${sha(b)}`).slice(0, 32));
  if (existsSync(f)) return readFileSync(f);
  const r = await make();
  writeFileSync(f, r);
  return r;
};
const tight = (b) => promisify(zstdCompress)(b, { params: { [constants.ZSTD_c_compressionLevel]: 19, [constants.ZSTD_c_windowLog]: 23 } });

const files = {},
  sent = new Map(),
  kinds = {},
  wrote = new Set();
/** Writes one version, under a name that says what is in it. The same contents are written once. */
async function send(path, b, pack, row = 0) {
  const z = pack ? await kept("zstd", b, () => tight(b)) : null,
    use = z && z.length < b.length * 0.93 ? z : b,
    id = sha(use).slice(0, 10),
    known = sent.get(id);
  if (known) return known;
  const ext = extname(path),
    name = `${path.slice(0, -ext.length)}.${id}${use === z ? `${ext}.zst` : ext}`,
    f = join(to, name);
  if (use.length > LIMIT) throw new Error(`${path}: ${(use.length / 1e6).toFixed(1)} MB, more than Cloudflare takes`);
  mkdirSync(dirname(f), { recursive: true });
  if (!existsSync(f)) writeFileSync(f, use);
  wrote.add(name);
  const parcel = [name, use.length, use === z ? b.length : 0, ...(row ? [row] : [])];
  sent.set(id, parcel);
  return parcel;
}
/** `want`: which version comes at first and in the end, on a computer and on a phone. */
async function versions(path, made, want) {
  const v = [],
    index = {};
  for (const n of [...new Set(want)]) {
    index[n] = v.length;
    v.push(await send(path, made[n].b, made[n].pack, made[n].row));
  }
  files[path] = { v, p: want.map((n) => index[n]) };
}
const single = (path, b, pack) => versions(path, { full: { b, pack } }, ["full", "full", "full", "full"]);

async function texture(path, src) {
  const r = TEXTURES.find((t) => t.on.test(path)),
    full = r.hdr ? await kept(`hdr${r.hdr}`, src, () => softer(src, r.hdr)) : src,
    want = [...r.desk, ...r.phone],
    made = { full: { b: full } };
  if (want.includes("soft")) made.soft = { b: await kept(`soft2-${r.hdr}`, src, () => softer(src, r.hdr, 0.5)) };
  if (want.includes("half")) made.half = { b: shrink(full, 1) ?? full };
  if (want.includes("quarter")) made.quarter = { b: shrink(full, 2) ?? shrink(full, 1) ?? full };
  if (want.includes("eighth")) made.eighth = { b: shrink(full, 3) ?? shrink(full, 2) ?? shrink(full, 1) ?? full };
  if (want.includes("mini")) made.mini = { b: await kept("mini", src, () => mini(src)) };
  await versions(path, made, want);
}
/** Rounded where nobody can tell (half a millimetre, one part in a hundred of light), then written column by column: like numbers next to each other pack better. */
async function table(path, src, t) {
  const b = Buffer.from(src),
    n = b.length / t.row;
  if (n % 1) throw new Error(`${path}: rows of ${t.row} bytes do not fit`);
  for (let i = 0; i < n; i++) {
    t.floats.forEach((k, j) => b.writeFloatLE(Math.round(b.readFloatLE(i * t.row + j * 4) * k) / k, i * t.row + j * 4));
    for (let j = t.lights[0]; j < t.lights[1]; j++) {
      const o = i * t.row + j * 4;
      b.writeUInt32LE((b.readUInt32LE(o) & 0xfff3f9fc) >>> 0, o);
    }
  }
  const columns = () => {
      const out = Buffer.alloc(b.length);
      for (let i = 0; i < n; i++) for (let k = 0; k < t.row; k++) out[k * n + i] = b[i * t.row + k];
      return out;
    },
    full = columns();
  for (const g of JSON.parse(readFileSync(join(from, dirname(path), "level.json"), "utf8")).instances.groups)
    if (t.drop.test(g.name)) b.fill(0, g.from * t.row, (g.from + g.count) * t.row);
  await versions(path, { full: { b: full, pack: true, row: t.row }, light: { b: columns(), pack: true, row: t.row } }, [
    "full",
    "full",
    "light",
    "light",
  ]);
}
async function picture(path, src) {
  if (!PICTURES.test(path)) return single(path, src, false);
  const { width } = await sharp(src).metadata(),
    at = async (k) => {
      const b = await kept(`webp${k}`, src, () =>
        sharp(src)
          .resize({ width: Math.max(128, width / k), withoutEnlargement: true })
          .webp({ quality: 84, smartSubsample: true })
          .toBuffer(),
      );
      return { b: b.length < src.length ? b : src };
    },
    lone = LONE.test(path); // a tile of cloth is two centimetres wide: from the saddle it is ten pixels
  await versions(path, { full: { b: src }, half: await at(2), quarter: await at(4) }, [
    lone || FUR.test(path) ? "quarter" : "half",
    "full",
    "quarter",
    "half",
  ]);
}
async function model(path, src) {
  if (STREET.on.test(path)) {
    const big = heavy(weights(open(src))),
      twin = (n) => big.has(called(n)),
      key = createHash("sha256")
        .update(JSON.stringify([...big]))
        .digest("hex")
        .slice(0, 8);
    if (big.size)
      await single(
        path.replace(/still\.glb$/, STREET.near),
        await kept(`street2near${key}`, src, () => street(src, (n) => RICH.test(n) && twin(n))),
        true,
      );
    return versions(
      path,
      {
        full: {
          b: await kept(`street2${key}`, src, () => street(src, (n) => !(RICH.test(n) && twin(n)) && !(LITE.test(n) && !twin(n)))),
          pack: true,
        },
        light: { b: await kept(`street2${STAY}`, src, () => street(src, (n) => !STAY.test(n))), pack: true },
      },
      ["full", "full", "light", "light"],
    );
  }
  if (PIECES.test(path))
    return versions(
      path,
      {
        full: { b: src, pack: true },
        light: { b: await kept(`pieces1${BARE}`, src, () => only(src, (n) => !BARE.test(n.split("|")[0]))), pack: true },
      },
      ["full", "full", "light", "light"],
    );
  const split = SPLIT.find((s) => s.on.test(path)),
    near = split && ((n, all) => (split.near instanceof RegExp ? split.near.test(n) : split.near(n, all))),
    folder = basename(path, ".glb");
  const whole = RAW.test(path)
    ? await kept("squeeze3", src, () => squeeze(src))
    : BODIES.test(path)
      ? await (/_lod1\.glb$/.test(path) ? kept("lean1loose", src, () => lean(src, true)) : kept("lean1", src, () => lean(src)))
      : split?.shared
        ? await kept(`far3${split.near}`, src, () => only(src, (n, all) => !near(n, all)))
        : src;
  const g = open(whole),
    pictures = strip(g, folder),
    parts = [[path, split && !split.shared ? pick(g, (n, all) => !near(n, all)) : g]];
  // the part for close up wears the materials of the other one: it brings no pictures
  if (split) {
    const c = split.shared ? open(await kept(`near3${split.near}`, src, () => only(src, near))) : pick(g, near),
      j = c.json;
    if (split.shared) strip(c, folder);
    delete j.images;
    delete j.textures;
    delete j.samplers;
    for (const m of j.materials ?? []) {
      delete m.normalTexture;
      delete m.occlusionTexture;
      delete m.emissiveTexture;
      for (const k of ["baseColorTexture", "metallicRoughnessTexture"]) if (m.pbrMetallicRoughness) delete m.pbrMetallicRoughness[k];
    }
    parts.push([split.name, c]);
  }
  for (const [name, p] of parts) await single(name, close(p, needed(p.json)), true);
  for (const t of pictures) await one(join(dirname(path), t.name), t.data);
}
async function one(path, src = readFileSync(join(from, path))) {
  const ext = extname(path),
    before = src.length;
  if (ext === ".ktx2") await texture(path, src);
  else if (ext === ".glb") await model(path, src);
  else if (ext === ".webp") await picture(path, src);
  else if (AIR.test(path)) {
    const b = Buffer.from(src);
    for (let i = 0; i < b.length; i += 4) b.writeUInt32LE((b.readUInt32LE(i) & 0xfff3f9fc) >>> 0, i);
    await single(path, b, true);
  } else if (TABLES.some((t) => t.on.test(path)))
    await table(
      path,
      src,
      TABLES.find((t) => t.on.test(path)),
    );
  else await single(path, src, ext === ".json" || ext === ".bin");
  (kinds[path.split("/")[0]] ??= [0, 0])[0] += before;
}

const list = Object.keys(asked.files).filter((f) => {
    if (existsSync(join(from, f))) return true;
    console.log("missing:", f);
    return false;
  }),
  todo = [...list],
  crew = Math.max(2, Math.min(5, availableParallelism() >> 1));
await Promise.all(
  Array.from({ length: crew }, async () => {
    for (let f = todo.shift(); f; f = todo.shift()) await one(f);
  }),
);
/** Before the ride, in the order they were asked for. A model brings its pictures along. */
const first = Object.fromEntries(
  Object.entries(asked.first).map(([k, l]) => [
    k,
    l.flatMap((f) => [f, ...Object.keys(files).filter((q) => f.endsWith(".glb") && dirname(q) === f.slice(0, -4))]).filter((f) => files[f]),
  ]),
);
writeFileSync(join(to, "pack.json"), JSON.stringify({ files: Object.fromEntries(Object.entries(files).sort()), first }));
wrote.add("pack.json");
// whatever an earlier run left behind and nobody asks for any more
const old = [];
const walk = (d) =>
  readdirSync(d, { withFileTypes: true }).forEach((e) => {
    const p = join(d, e.name);
    if (e.isDirectory()) walk(p);
    else if (!wrote.has(p.slice(join(to, "/").length))) old.push(p);
  });
walk(to);
for (const f of old)
  if (/\.[0-9a-f]{10}\.\w+(\.zst)?$/.test(f)) rmSync(f);
  else console.log("not mine, left alone:", f);

const MB = (n) => (n / 1e6).toFixed(2),
  sum = (l, who) =>
    l.reduce((t, f) => {
      const i = files[f];
      return t + i.v[i.p[who]][1];
    }, 0);
console.log(
  `${wrote.size} files, ${MB([...wrote].reduce((t, f) => t + statSync(join(to, f)).size, 0))} MB in all, heaviest ${[...wrote]
    .map((f) => [statSync(join(to, f)).size, f])
    .sort((a, b) => b[0] - a[0])
    .slice(0, 4)
    .map(([n, f]) => `${f} ${MB(n)}`)
    .join(", ")}; ${old.length} old`,
);
for (const [k, l] of Object.entries(first)) console.log("first", k, l.length, "files", MB(sum(l, k.endsWith("phone") ? 2 : 0)), "MB");
