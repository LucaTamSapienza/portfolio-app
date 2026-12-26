// What Luca wears. The trouser leg behind the knee: cloth folded twice on itself must come out as a leg, with no triangle looking inwards and no hole.
import { BoxGeometry, Group, Mesh, MeshStandardMaterial, Vector3 } from "three/webgpu";
import { spread, wool } from "../../src/actors/luca/cloth.ts";

const AROUND = 28,
  ROWS = 60,
  knee = new Vector3(0.15, 0.54, 0.03),
  p = [],
  tri = [];
for (let j = 0; j <= ROWS; j++)
  for (let k = 0; k < AROUND; k++) {
    const a = (k / AROUND) * Math.PI * 2,
      back = 0.5 - 0.5 * Math.cos(a),
      t = j / ROWS,
      y = 0.24 + t * 0.62,
      s = (y - knee.y) / 0.1;
    p.push(
      knee.x + Math.sin(a) * (0.07 + 0.012 * back * Math.sin(s * 3)),
      y - back * 0.13 * Math.sin(s * Math.PI) * Math.exp(-s * s),
      knee.z + Math.cos(a) * 0.075,
    );
  }
for (let j = 0; j < ROWS; j++)
  for (let k = 0; k < AROUND; k++) {
    const a = j * AROUND + k,
      b = j * AROUND + ((k + 1) % AROUND);
    tri.push(a, b, a + AROUND, b, b + AROUND, a + AROUND);
  }
const inward = (at) => {
  let n = 0;
  for (let i = 0; i < tri.length; i += 3) {
    const [a, b, c] = [at(tri[i]), at(tri[i + 1]), at(tri[i + 2])],
      f = b.clone().sub(a).cross(c.clone().sub(a)),
      m = a.clone().add(b).add(c).divideScalar(3).sub(knee);
    m.y = 0;
    if (f.dot(m) < 0) n++;
  }
  return n;
};
const before = inward((i) => new Vector3(p[i * 3], p[i * 3 + 1], p[i * 3 + 2])),
  r = spread(p, tri, knee),
  after = inward((i) => r.at[r.id[i]]),
  odd = r.at.filter((q) => ![q.x, q.y, q.z].every(Number.isFinite)).length;
if (!before) {
  console.error("knee: the test cloth is not folded, it proves nothing");
  process.exit(1);
}
if (after || odd) {
  console.error(`knee: ${after} triangles look inwards, ${odd} points are nowhere`);
  process.exit(1);
}
console.log(`ok  knee: ${before} folded triangles, all of them lie flat on the leg`);

// The sweater and the jeans arrive as one material: they must leave as two.
const both = new MeshStandardMaterial({ name: "denim_walk" }),
  him = new Group(),
  jeans = new Mesh(new BoxGeometry(0.5, 1, 0.3).translate(0, 0.57, 0), both),
  top = new Mesh(new BoxGeometry(1, 0.7, 0.3).translate(0, 1.24, 0), both);
him.add(jeans, top);
wool(him);
if (jeans.material.name !== "denim_walk" || top.material.name !== "knit_walk") {
  console.error(`cloth: jeans of ${jeans.material.name}, sweater of ${top.material.name}`);
  process.exit(1);
}
console.log("ok  cloth: the sweater is wool, the jeans are denim");
