// Nobody may meet the same number plate twice in a street, nor one that Italy could give to somebody.
import { readFileSync, readdirSync } from "node:fs";
import { plateOf } from "../../src/world/plates.ts";

let bad = 0;
const dir = new URL("../../src/world/layouts/", import.meta.url);
for (const f of readdirSync(dir).filter((n) => n.endsWith(".json"))) {
  const props = JSON.parse(readFileSync(new URL(f, dir), "utf8")).props ?? [],
    cars = props.filter((p) => /^car_/.test(p.type) && !/cover|sale/.test(p.type)).length,
    stands = props.filter((p) => /^scooters/.test(p.type)).reduce((n, p) => n + (p.type.endsWith("one") ? 1 : 3), 0);
  for (const [what, kind, n] of [
    ["cars", "city", cars],
    ["scooters", "scooters", stands],
  ]) {
    const all = Array.from({ length: n }, (_, i) => plateOf(kind, i)),
      twice = all.filter((t, i) => all.indexOf(t) !== i),
      real = all.filter((t) => !/[IOQU]/.test(t));
    if (twice.length || real.length) {
      bad++;
      console.log(`${f}: ${what}: twice ${twice.join(", ") || "none"}; could be real ${real.join(", ") || "none"}`);
    }
  }
}
console.log(bad ? "plates: not fine" : "plates: fine, one each");
process.exit(bad ? 1 : 0);
