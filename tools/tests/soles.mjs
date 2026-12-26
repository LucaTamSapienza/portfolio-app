// Whoever stands, stands on the ground: the sole of the lower shoe and the dark under it have to be at the same height, and in the same place; and the other shoe is not in the air.
import { existsSync, readFileSync } from "node:fs";
import { register } from "node:module";
import { Vector3 } from "three";
register(
  "data:text/javascript," +
    encodeURIComponent(
      `export const resolve = (s, c, n) => s === "virtual:pack" ? { url: "data:text/javascript,export default null", shortCircuit: true } : n(s, c);`,
    ),
);
const file = [".lavoro/assets/props/folk.bin", "public/assets/props/folk.bin"]
  .map((f) => new URL(`../../${f}`, import.meta.url))
  .find((f) => existsSync(f));
if (!file) {
  console.log("    soles: no folk.bin here");
  process.exit(0);
}
const { Folk, Person } = await import("../../src/actors/folk.ts");
const b = readFileSync(file),
  raw = b.buffer.slice(b.byteOffset, b.byteOffset + b.length),
  size = b.readUInt32LE(0),
  head = JSON.parse(b.subarray(4, 4 + size)),
  /* the crowd without its paint: that wants a graphics card */ F = Object.assign(Object.create(Folk.prototype), {
    raw,
    casts: head.casts,
    moves: head.moves,
    parent: head.parent,
    base: 4 + size,
    dances: new Map(),
    shapes: new Map(),
  }),
  all = process.argv.includes("-v");
let bad = 0;
const seen = new Set(),
  v = new Vector3(),
  M = new Float32Array(22 * 16);
const MOVES = ["chat", "listen", "photo", "phone", "wait", "lookup", "point", "arms", "seat_a", "seat_b", "step_a", "step_b", "walk"];
for (const cast of Object.keys(F.casts))
  if (cast !== "dog")
    for (const move of MOVES)
      for (const lod of [0, 1]) {
        const p = new Person(F, { cast }, move, 0),
          g = lod ? p.far : p.fine,
          P = g.attributes.position,
          J = g.attributes.skinIndex,
          W = g.attributes.skinWeight;
        let low = 9,
          high = -9,
          off = [0, 0],
          gap = 0;
        for (const t of [0, 0.25, 0.5, 0.75]) {
          p.phase = t;
          p.bones(M);
          const box = [
            [9, -9, 9, -9, 9],
            [9, -9, 9, -9, 9],
          ];
          for (let i = 0; i < P.count; i++) {
            const at = [0, 0, 0];
            let foot = -1;
            for (let q = 0; q < 4; q++) {
              const w = W.getComponent(i, q),
                e = J.getComponent(i, q);
              if (!w) continue;
              for (let k = 0; k < 3; k++)
                at[k] +=
                  w * (M[e * 16 + k] * P.getX(i) + M[e * 16 + 4 + k] * P.getY(i) + M[e * 16 + 8 + k] * P.getZ(i) + M[e * 16 + 12 + k]);
            }
            if (at[1] > 0.045) continue;
            foot = at[0] > 0 ? 0 : 1;
            /* the left one is at +x */ const o = box[foot];
            o[0] = Math.min(o[0], at[0]);
            o[1] = Math.max(o[1], at[0]);
            o[2] = Math.min(o[2], at[2]);
            o[3] = Math.max(o[3], at[2]);
            o[4] = Math.min(o[4], at[1]);
          }
          const k = box[0][4] < box[1][4] ? 0 : 1;
          high = Math.max(high, Math.min(box[1 - k][4], 0.2));
          if (box[k][4] < low) {
            low = box[k][4];
            p.foot(k, v);
            gap = v.y;
            off = [v.x - (box[k][0] + box[k][1]) / 2, v.z - (box[k][2] + box[k][3]) / 2, box[k][3] - box[k][2], box[k][1] - box[k][0]];
          }
        }
        const no = (Math.abs(low) > 0.02 || (move !== "walk" && high > 0.022)) && !/seat|step/.test(move);
        if (no) bad++;
        if (all || no)
          console.log(
            `${no ? "NO " : "   "} ${cast} ${move} lod${lod}: sole at ${(low * 100).toFixed(1)} cm and the other at ${(high * 100).toFixed(1)}, the dark is ${off
              .slice(0, 2)
              .map((x) => (x * 100).toFixed(1))
              .join(", ")} cm from its middle, lift ${(gap * 100).toFixed(1)}; shoe ${off
              .slice(2)
              .map((x) => (x * 100).toFixed(0))
              .join("x")}`,
          );
      }
console.log(bad ? `NO  soles: ${bad} in the air` : "ok  soles: everybody stands on the ground");
process.exit(bad ? 1 : 0);
