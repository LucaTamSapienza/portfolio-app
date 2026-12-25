// Small operations on KTX2 files. Mips are stored one by one, so a version at half the size is the same file without its
// first level: no second compression, no loss, no waiting.
import { execFile } from "node:child_process";
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";
import { read, write } from "three/addons/libs/ktx-parse.module.js";

const run = promisify(execFile), room = async (f) => { const d = mkdtempSync(join(tmpdir(), "ktx-")); try { return await f(d); } finally { rmSync(d, { recursive: true, force: true }); } };
/** Without the first `n` mips. Null when nothing would be left, or when the graphics card would refuse the size. */
export function shrink(file, n) {
  const k = read(new Uint8Array(file)); if (k.levels.length <= n) return null; const w = k.pixelWidth >> n, h = k.pixelHeight >> n; if (w % 4 || h % 4) return null;
  k.pixelWidth = w; k.pixelHeight = h; k.levels.splice(0, n); k.levelCount = k.levels.length; if (k.globalData) k.globalData.imageDescs.splice(0, n * Math.max(1, k.layerCount) * k.faceCount); return Buffer.from(write(k, { keepWriter: true }));
}
export const about = (file) => { const k = read(new Uint8Array(file)); return { w: k.pixelWidth, h: k.pixelHeight, layers: k.layerCount, mips: k.levels.length, linear: k.dataFormatDescriptor[0].transferFunction === 1 }; };
/** Baked light in larger blocks. `lambda`: how much may be lost for a smaller file. */
export const softer = (file, lambda, scale = 1) => room(async (d) => {
  writeFileSync(join(d, "a.ktx2"), file); await run("basisu", ["-unpack", "-no_ktx", "-file", "a.ktx2", "-output_path", d], { cwd: d }); const exr = readdirSync(d).find((f) => /RGB_HALF_level_0/.test(f));
  await run("basisu", ["-hdr_6x6i", "-lambda", String(lambda), ...(scale < 1 ? ["-resample", ...[about(file).w, about(file).h].map((n) => String(Math.round((n * scale) / 4) * 4))] : []), "-file", exr, "-output_file", "b.ktx2"], { cwd: d }); return readFileSync(join(d, "b.ktx2"));
});
/** A stamp-sized version, for textures that nobody is looking at yet. */
export const mini = (file, side = 64) => room(async (d) => {
  const { linear, w, h } = about(file); writeFileSync(join(d, "a.ktx2"), file); await run("basisu", ["-unpack", "-no_ktx", "-file", "a.ktx2", "-output_path", d], { cwd: d }); const png = readdirSync(d).find((f) => /unpacked_rgba?_RGBA32_level_0/.test(f)), k = side / Math.max(w, h);
  await run("basisu", ["-ktx2", "-q", "128", ...(linear ? ["-linear"] : []), "-mipmap", "-resample", String(Math.max(4, Math.round((w * k) / 4) * 4)), String(Math.max(4, Math.round((h * k) / 4) * 4)), "-file", png, "-output_file", "b.ktx2"], { cwd: d }); return readFileSync(join(d, "b.ktx2"));
});
