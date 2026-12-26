// The little of the npz format that numpy writes here.
import { readFileSync } from "node:fs";
import { inflateRawSync } from "node:zlib";
const TYPES = { "<f4": Float32Array, "|u1": Uint8Array, "<u4": Uint32Array, "<i4": Int32Array };
export function npz(file) {
  const b = readFileSync(file),
    out = {};
  let e = b.length - 22;
  while (b.readUInt32LE(e) !== 0x06054b50) e--;
  let n = b.readUInt16LE(e + 10),
    p = b.readUInt32LE(e + 16);
  while (n--) {
    const m = b.readUInt16LE(p + 10),
      nl = b.readUInt16LE(p + 28),
      xl = b.readUInt16LE(p + 30),
      cl = b.readUInt16LE(p + 32),
      name = b.toString("utf8", p + 46, p + 46 + nl).replace(/\.npy$/, ""),
      size = b.readUInt32LE(p + 20),
      at = b.readUInt32LE(p + 42);
    const s = at + 30 + b.readUInt16LE(at + 26) + b.readUInt16LE(at + 28),
      raw = m ? inflateRawSync(b.subarray(s, s + size)) : b.subarray(s, s + size),
      hl = raw.readUInt16LE(8),
      h = raw.toString("latin1", 10, 10 + hl),
      type = /'descr': '([^']+)'/.exec(h)[1],
      shape = [.../'shape': \(([^)]*)\)/.exec(h)[1].matchAll(/\d+/g)].map((x) => +x[0]),
      T = TYPES[type];
    if (T) {
      const data = Uint8Array.from(raw.subarray(10 + hl));
      out[name] = { data: new T(data.buffer), shape };
    }
    p += 46 + nl + xl + cl;
  }
  return out;
}
