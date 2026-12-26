// The hoop in the office: whenever the line of chalk lights up the ball has to go in, from wherever the hand lets it go. And a weak throw must not.
import { Vector3 } from "three/webgpu";
import { CEILING, BALL, fly, launch, RIGHT, slack } from "../../src/play/shot.ts";

const v = new Vector3(),
  throws = (from, k, tries) => {
    const p = from.clone();
    launch(from, k, tries, v);
    let above = false,
      top = 0,
      scored = false;
    for (let t = 0; t < 1.75 && !scored; t += 0.004) {
      above = fly(
        p,
        v,
        0.004,
        above,
        () => {},
        () => (scored = true),
      );
      top = Math.max(top, p.y);
    }
    return { scored, top };
  };
let bad = 0,
  n = 0;
for (const x of [-0.25, 0, 0.25])
  for (const y of [1.7, 1.95, 2.1, 2.25])
    for (const z of [2.5, 2.75, 3])
      for (const tries of [0, 2, 5])
        for (let i = 0; i <= 20; i++) {
          const from = new Vector3(x, y, z),
            s = slack(tries),
            k = RIGHT - s * 0.99 + (i / 20) * 2 * s * 0.99,
            r = throws(from, k, tries);
          n++;
          if (!r.scored || r.top > CEILING - BALL - 0.001) {
            if (bad++ < 5)
              console.error(`from ${x}, ${y}, ${z}, try ${tries}, strength ${k.toFixed(2)}: ${r.scored ? "touches the ceiling" : "out"}`);
          }
        }
if (throws(new Vector3(0, 2.05, 2.75), 0.35, 0).scored) {
  console.error("a throw with half the strength goes in");
  bad++;
}
console.log(`${n - bad} of ${n} throws right`);
process.exit(bad ? 1 : 0);
