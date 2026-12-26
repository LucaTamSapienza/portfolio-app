import { defineConfig, type Plugin } from "vite";
import { createReadStream, existsSync, readFileSync, statSync } from "node:fs";
import { extname, join, normalize } from "node:path";
import { text } from "./tools/page/text.ts";

// While an asset is still being worked on it lives in .lavoro/assets, outside git.
// In development that folder wins over public/assets, so heavy files are committed only once, when final.
function workingAssets(): Plugin {
  const root = join(process.cwd(), ".lavoro", "assets");
  const mime: Record<string, string> = {
    ".glb": "model/gltf-binary",
    ".json": "application/json",
    ".ktx2": "image/ktx2",
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".avif": "image/avif",
    ".hdr": "application/octet-stream",
    ".m4a": "audio/mp4",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
    ".bin": "application/octet-stream",
  };
  return {
    name: "working-assets",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const path = decodeURIComponent((req.url ?? "").split("?")[0]);
        if (!path.startsWith("/assets/")) return next();
        const file = normalize(join(root, path.slice("/assets/".length)));
        if (!file.startsWith(root) || !existsSync(file) || !statSync(file).isFile()) return next();
        res.setHeader("Content-Type", mime[extname(file)] ?? "application/octet-stream");
        res.setHeader("Content-Length", String(statSync(file).size));
        res.setHeader("Cache-Control", "no-store");
        createReadStream(file).pipe(res);
      });
    },
  };
}

// The decoder of compressed textures travels with the site instead of coming from somebody else's server. Not the one inside three, which is older
// and cannot read light in six by six blocks: the official build of Basis Universal 2.1.0. The version is in the address, so it can be kept for ever.
const BASIS = "/app/basis-2.1.0/";
function basis(): Plugin {
  const dir = join(process.cwd(), "src/core/basis"),
    files = { "basis_transcoder.js": "text/javascript", "basis_transcoder.wasm": "application/wasm" };
  return {
    name: "basis",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const f = (req.url ?? "").split("?")[0].replace(BASIS, "");
        if (!req.url?.startsWith(BASIS) || !(f in files)) return next();
        res.setHeader("Content-Type", files[f as keyof typeof files]);
        createReadStream(join(dir, f)).pipe(res);
      });
    },
    generateBundle() {
      for (const f of Object.keys(files))
        this.emitFile({ type: "asset", fileName: `${BASIS.slice(1)}${f}`, source: readFileSync(join(dir, f)) });
    },
  };
}

// The finished site carries the list of its parcels inside its code (see src/core/pack.ts). `PACK=folder` tries one that is not
// in public/assets yet. In development there is no list: files are read as they are.
function parcels(): Plugin {
  const dir = process.env.PACK ?? join(process.cwd(), "public", "assets"),
    file = join(dir, "pack.json");
  let list: { files: Record<string, { v: [string, number, number][] }> } | null = null;
  return {
    name: "parcels",
    configResolved(c) {
      if (c.command === "build" && existsSync(file)) list = JSON.parse(readFileSync(file, "utf8"));
    },
    resolveId(id) {
      return id === "virtual:pack" ? "\0pack" : null;
    },
    load(id) {
      return id === "\0pack" ? `export default ${JSON.stringify(list)}` : null;
    },
    // the pictures in the page are asked for before any code runs
    transformIndexHtml(html) {
      return html.replace(/\/assets\/([\w./-]+)/g, (all, path) => (list?.files[path] ? `/assets/${list.files[path].v[0][0]}` : all));
    },
  };
}

export default defineConfig({
  plugins: [workingAssets(), basis(), parcels(), text()],
  // asked for only when a phone thins a street out: found that late, it made the page start again in the middle of a ride
  optimizeDeps: { include: ["meshoptimizer/simplifier"] },
  build: {
    target: "es2023",
    assetsDir: "app", // /assets is for the world, /app for the code
    chunkSizeWarningLimit: 1500,
  },
  server: { fs: { strict: true }, watch: { ignored: ["**/.lavoro/**"] } },
});
