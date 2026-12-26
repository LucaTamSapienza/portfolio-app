// The server the eyes look at. It lives in this very process, so it is certainly ours: a port picked at random and a
// page that answers prove nothing when four people are testing on the same machine.
//   node tools/eyes/server.mjs dist [folder with assets] [--port=5400]    the finished site, served as Cloudflare would
import { createReadStream, existsSync, readFileSync, statSync } from "node:fs";
import { createServer as http } from "node:http";
import { extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { brotliCompressSync, constants } from "node:zlib";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".wasm": "application/wasm",
  ".txt": "text/plain",
  ".glb": "model/gltf-binary",
  ".ktx2": "image/ktx2",
  ".webp": "image/webp",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".m4a": "audio/mp4",
  ".bin": "application/octet-stream",
};
/** What Cloudflare compresses on its own (developers.cloudflare.com/speed/optimization/content/compression). Models and textures are not on the list. */
const SQUEEZED = /^(text\/|application\/(javascript|json|wasm)|image\/svg)/;

/** The game while it is being written: Vite, on a port the system says is free, without reloading when somebody saves a file. */
export async function dev(root = process.cwd()) {
  const { createServer } = await import("vite"),
    s = await createServer({
      root,
      logLevel: "error",
      server: { host: "127.0.0.1", port: await free(), strictPort: true, hmr: false, watch: null },
    });
  await s.listen();
  return { url: `http://127.0.0.1:${s.httpServer.address().port}/`, close: () => s.close() };
}
const free = () =>
  new Promise((ok, no) => {
    const s = http();
    s.on("error", no);
    s.listen(0, "127.0.0.1", () => {
      const { port } = s.address();
      s.close(() => ok(port));
    });
  });

/** The rules of public/_headers, for the few things they are used for here. */
function headers(file) {
  const rules = [];
  if (existsSync(file))
    for (const l of readFileSync(file, "utf8").split("\n")) {
      if (!l.trim() || l.startsWith("#")) continue;
      if (!/^\s/.test(l))
        rules.push([
          new RegExp(
            `^${l
              .trim()
              .replace(/[.+?^${}()|[\]\\]/g, "\\$&")
              .replace(/\*/g, ".*")}$`,
          ),
          [],
        ]);
      else if (!l.trim().startsWith("!")) {
        const [k, ...v] = l.trim().split(":");
        rules.at(-1)[1].push([k, v.join(":").trim()]);
      }
    }
  return (path) => rules.filter(([r]) => r.test(path)).flatMap(([, h]) => h);
}
/** The finished site. `extra` answers under /assets/ for what is not in the folder yet. */
export async function site(dist, extra = null, port = 0) {
  const root = resolve(dist),
    more = extra && resolve(extra),
    rules = headers(join(root, "_headers")),
    kept = new Map();
  const find = (p) => {
    for (const [r, q] of [[root, p], ...(more && p.startsWith("/assets/") ? [[more, p.slice(7)]] : [])]) {
      const f = normalize(join(r, q));
      if (f.startsWith(r) && existsSync(f) && statSync(f).isFile()) return f;
    }
    return null;
  };
  const s = http((req, res) => {
    const path = decodeURIComponent(new URL(req.url, "http://x").pathname),
      f = find(path.endsWith("/") ? path + "index.html" : path);
    if (!f) {
      res.writeHead(404, { "Content-Type": "text/plain" });
      res.end("not here");
      return;
    }
    const type = MIME[extname(f)] ?? "application/octet-stream";
    res.setHeader("Cache-Control", "public, max-age=0, must-revalidate");
    res.setHeader("Content-Type", type);
    for (const [k, v] of rules(path)) res.setHeader(k, v);
    if (SQUEEZED.test(type) && /\bbr\b/.test(req.headers["accept-encoding"] ?? "")) {
      let b = kept.get(f);
      if (!b) kept.set(f, (b = brotliCompressSync(readFileSync(f), { params: { [constants.BROTLI_PARAM_QUALITY]: 4 } })));
      res.setHeader("Content-Encoding", "br");
      res.setHeader("Content-Length", b.length);
      res.end(req.method === "HEAD" ? undefined : b);
      return;
    }
    res.setHeader("Content-Length", statSync(f).size);
    if (req.method === "HEAD") res.end();
    else createReadStream(f).pipe(res);
  });
  await new Promise((ok, no) => {
    s.on("error", no);
    s.listen(port, "127.0.0.1", ok);
  });
  return { url: `http://127.0.0.1:${s.address().port}/`, close: () => s.close() };
}
/** Whatever was asked for on the command line: an address, a finished folder (`--dist=dist --assets=...`), or the game as it is now. */
export const serve = async (opt) =>
  opt.url ? { url: opt.url, close() {} } : opt.dist ? site(opt.dist === true ? "dist" : opt.dist, opt.assets) : dev();

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const a = process.argv.slice(2).filter((x) => !x.startsWith("--")),
    p = process.argv.find((x) => x.startsWith("--port="));
  console.log((await site(a[0] ?? "dist", a[1], p ? +p.slice(7) : 0)).url);
}
