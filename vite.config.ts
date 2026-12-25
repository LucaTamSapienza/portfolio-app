import { defineConfig, type Plugin } from "vite";
import { createReadStream, existsSync, readFileSync, statSync } from "node:fs";
import { extname, join, normalize } from "node:path";
import { text } from "./tools/page/text.ts";

// While an asset is still being worked on it lives in .lavoro/assets, outside git.
// In development that folder wins over public/assets, so heavy files are committed only once, when final.
function workingAssets(): Plugin {
  const root = join(process.cwd(), ".lavoro", "assets");
  const mime: Record<string, string> = {
    ".glb": "model/gltf-binary", ".json": "application/json", ".ktx2": "image/ktx2", ".webp": "image/webp",
    ".jpg": "image/jpeg", ".png": "image/png", ".avif": "image/avif", ".hdr": "application/octet-stream",
    ".m4a": "audio/mp4", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".bin": "application/octet-stream",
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

// The decoder of compressed textures travels with the site instead of coming from somebody else's server.
function basis(): Plugin {
  const dir = join(process.cwd(), "node_modules/three/examples/jsm/libs/basis"), files = { "basis_transcoder.js": "text/javascript", "basis_transcoder.wasm": "application/wasm" };
  return {
    name: "basis",
    configureServer(server) { server.middlewares.use((req, res, next) => { const f = (req.url ?? "").split("?")[0].replace("/basis/", ""); if (!req.url?.startsWith("/basis/") || !(f in files)) return next(); res.setHeader("Content-Type", files[f as keyof typeof files]); createReadStream(join(dir, f)).pipe(res); }); },
    generateBundle() { for (const f of Object.keys(files)) this.emitFile({ type: "asset", fileName: `basis/${f}`, source: readFileSync(join(dir, f)) }); },
  };
}

export default defineConfig({
  plugins: [workingAssets(), basis(), text()],
  build: {
    target: "es2023",
    assetsDir: "app", // /assets is for the world, /app for the code
    chunkSizeWarningLimit: 1500,
  },
  server: { fs: { strict: true }, watch: { ignored: ["**/.lavoro/**"] } },
});
