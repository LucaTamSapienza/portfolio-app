// Dawn, the edge of the city. Low houses, garden walls, pines, and across the end of the road the arches of an aqueduct.
// The sun is low, ahead and a little to the left: everything is backlit.
import { Place, along } from "../lib.mjs";
const p = new Place("borgata");
// the eye finds the sun inside the arches; its light comes from a little higher, or the whole street would be in the shade of the first garden wall
p.sky({
  hdri: "umhlanga_sunrise",
  sunToward: [0.139, 0.99],
  sunElevation: 7,
  seen: { toward: [0.044, 0.999], elevation: 2.2 },
  time: "dawn",
});

p.road("main", {
  width: 5.4,
  walkR: 1.1,
  surface: "asphalt",
  pts: [
    [0, -26, 9.6],
    [0, 0, 9.2],
    [-1, 40, 7.7],
    [1.5, 80, 5.7],
    [4, 112, 4.4],
    [2.5, 142, 3.5],
    [-4, 172, 2.7],
    [-10, 202, 1.9],
    [-12, 236, 1.3],
    [-10, 272, 0.8],
    [-6.5, 312, 0.45],
    [-5, 350, 0.2],
    [-5, 384, 0.1],
  ],
});
p.road("loop", {
  width: 4.3,
  surface: "asphalt",
  pts: [
    [2.5, 142, 3.5],
    [22, 147, 3.7],
    [41, 141, 4.3],
    [49, 116, 5.3],
    [49.5, 74, 7.1],
    [46, 34, 8.7],
    [33, 8, 9.3],
    [14, -1, 9.35],
    [0, 0, 9.2],
  ],
});

// home: a small yard open on the road, the garage light is on. Its ground is made by tools/blender/street/gen/yard.py
p.building({
  id: "home",
  style: "borgata",
  floors: 1,
  garage: true,
  color: "cream",
  poly: [
    [13.8, 86],
    [14.6, 99],
    [25, 98.4],
    [24.2, 85.4],
  ],
  roof: "tiles",
  seed: 7,
});

const B = { style: "borgata", d: 10 };
p.row(
  "main",
  "L",
  32,
  [
    { w: 10, set: 4.2, floors: 2, color: "yellow" },
    { w: 9, gap: 5, set: 3.5, floors: 1, color: "white" },
    { w: 11, gap: 4, set: 4.5, floors: 2, color: "pink", stairs: true },
  ],
  B,
);
p.row(
  "main",
  "L",
  130,
  [
    { w: 10, set: 3.2, floors: 2, color: "ochre" },
    { w: 9, gap: 5, set: 4, floors: 1, color: "cream" },
  ],
  B,
);
p.row(
  "main",
  "R",
  20,
  [
    { w: 9, set: 3, floors: 1, color: "cream" },
    { w: 11, gap: 4.5, set: 3.6, floors: 2, color: "white", stairs: true },
    { w: 10, gap: 5, set: 4.2, floors: 2, color: "ochre" },
    { w: 9, gap: 6, set: 2.4, floors: 1, color: "pink" },
    { w: 12, gap: 5, set: 3.8, floors: 3, color: "cream" },
    { w: 10, gap: 6, set: 3.2, floors: 2, color: "yellow" },
    { w: 9, gap: 6, set: 4, floors: 1, color: "white" },
  ],
  B,
);
p.row(
  "loop",
  "L",
  34,
  [
    { w: 10, gap: 0, set: 3, floors: 2, color: "white" },
    { w: 10, gap: 6, set: 3, floors: 1, color: "ochre" },
    { w: 11, gap: 7, set: 3.4, floors: 2, color: "cream" },
  ],
  { ...B, d: 9 },
);
p.row(
  "loop",
  "R",
  30,
  [
    { w: 10, set: 3, floors: 2, color: "cream" },
    { w: 11, gap: 5, set: 3, floors: 2, color: "pink" },
    { w: 9, gap: 7, set: 3.4, floors: 1, color: "yellow" },
    { w: 12, gap: 5, set: 3, floors: 2, color: "white" },
    { w: 10, gap: 6, set: 3, floors: 1, color: "ochre" },
  ],
  B,
);

// garden walls keep the ride on the road
p.wall({ road: "main", side: "L", from: 32, to: 110, set: 0.5, h: 1.9, style: "garden", gates: 3 });
p.wall({ road: "main", side: "L", from: 128, to: 164, set: 0.5, h: 1.8, style: "garden", gates: 2 });
p.wall({ road: "main", side: "R", from: 0, to: 178, set: 0.15, h: 1.9, style: "garden", gates: 6 });
p.wall({ road: "loop", side: "R", from: 9, to: 207, set: 0.4, h: 1.8, style: "garden", gates: 5 });
p.wall({ road: "loop", side: "L", from: 9, to: 178, set: 0.4, h: 1.7, style: "mesh", gates: 3 });
p.wall({ road: "loop", side: "L", from: 178, to: 207, set: 0.4, h: 1.8, style: "garden" });
// where the side road comes back, two corners of old wall: whoever drives out of there does it blind
p.wall({
  pts: [
    [7.56, 1.52],
    [4.4, 3.2],
    [3.06, 6.1],
  ],
  h: 1.9,
  style: "garden",
});
p.wall({
  pts: [
    [6.93, -3.54],
    [4.6, -4.0],
    [3.25, -5.49],
  ],
  h: 1.9,
  style: "garden",
});
p.wall({
  pts: [
    [-3.2, -26],
    [3.2, -26],
  ],
  h: 2.2,
  style: "garden",
});
p.wall({ road: "main", side: "L", from: 0, to: 20.5, set: 0.5, h: 1.9, style: "garden" });

// the school with the piano crossing, on the outside of the bend
p.building({
  id: "school",
  style: "school",
  floors: 2,
  color: "ochre",
  poly: [
    [6, 196],
    [4.5, 232],
    [18, 233],
    [20, 197],
  ],
  seed: 3,
});
p.wall({ road: "main", side: "L", from: 196, to: 241.4, set: 0.6, h: 2.1, style: "railing" });
p.zone("piano", { road: "main", from: 226.5, to: 230.5, half: 2.7 });
p.markerOn("piano", "main", 228.5);

// its yard: old asphalt from the gate to the door, where everybody waits for the bell
p.square("cortile", "asphalt", [...p.offsetLine("main", "L", 222, 262, 0.75), [4.9, 233], [4.3, 232], [5.9, 196]]);

// the high school, set back behind pines. The first scooter waits outside
p.building({
  id: "liceo",
  style: "school",
  floors: 3,
  color: "brick",
  poly: [
    [-24, 312],
    [-26, 268],
    [-42, 267],
    [-40, 313],
  ],
  seed: 5,
});
p.wall({ road: "main", side: "R", from: 190, to: 352, set: 0.4, h: 1.2, style: "railing", gates: 2 });
p.wall({ road: "main", side: "L", from: 268, to: 352, set: 1.2, h: 1.0, style: "hedge" });
p.wall({ road: "main", side: "R", from: 357.4, to: 382, set: 0.4, h: 1.2, style: "railing" });
p.wall({ road: "main", side: "L", from: 357.4, to: 382, set: 0.8, h: 1.2, style: "railing" });
p.markerOn("tweet", "main", 322, -2.2);

p.line("pine", "main", "R", 246, 366, 13, 3.4, { r: 0.5, jitter: 1.4, skip: [4] });
p.line("pine", "main", "L", 262, 366, 14, 3.2, { r: 0.5, jitter: 1.2 });
p.line("lamp", "main", "R", 14, 360, 34, 0.55, { r: 0.12 });
p.line("pole", "main", "L", 24, 170, 29, 0.2, { r: 0.14, skip: [3] });
[
  [16, 40],
  [-12.5, 51.5],
  [16, 116.5],
  [-14, 104],
  [30, 60],
  [58, 90],
  [-22, 150],
  [24, 170],
].forEach(([x, z], i) => p.prop(["pine", "cypress", "lemon", "oleander"][i % 4], x, z, i));
for (const [kind, s, off, box] of [
  ["car_panda_white", 58.6, -1.02, [0.85, 1.9]],
  ["car_hatch_grey", 97.3, -0.94, [0.92, 2.05]],
  ["car_panda_green", 141, -1.05, [0.85, 1.9]],
])
  p.line(kind, "main", "R", s, s, 9, off, { box });
p.prop("dumpster", -6.2, 176, 0.35, { box: [0.6, 0.8] }).prop("dumpster", -7.2, 179.5, 0.35, { box: [0.6, 0.8] });
p.prop("nasone", 6.9, 178, -2, { r: 0.25 });

// nobody ever levelled the fields: hummocks, and heaps of earth from a building site that never opened
const wave = (x, z) =>
    0.42 * Math.sin(x * 0.21 + 1.9 * Math.sin(z * 0.083)) * Math.sin(z * 0.17 + 1.4 * Math.sin(x * 0.11)) +
    0.2 * Math.sin(x * 0.61 + z * 0.23) * Math.sin(z * 0.47 - x * 0.19),
  heap = (x, z, a, b, r, h) => h * Math.exp(-((((x - a) ** 2 + (z - b) ** 2) / (r * r)) ** 1.3));
p.relief((x, z) =>
  z < 158 || z > 346
    ? 0
    : (wave(x, z) + 0.12 + heap(x, z, -31, 178, 5.5, 1.9) + heap(x, z, -38, 184, 4.2, 1.3) + heap(x, z, 38, 262, 6, 1.6)) *
      Math.min(1, (z - 158) / 8, (346 - z) / 10),
);

p.markerOn("spawn", "main", 32, -1.0);
p.marker("home", 9.4, 93.2, Math.PI / 2, { look: [14.2, 92.6] });
p.portal("exit", "main", 384, 1, { to: "sanlorenzo", at: "entry" });
// the water came to Rome this way. The road goes through one of the arches, because roads here do
const gate = along(p.curves.main, 354.7, 0.4),
  g = [Math.round(gate.x * 100) / 100, Math.round(gate.z * 100) / 100];
p.landmark({
  type: "aqueduct",
  top: 26.5,
  pts: [
    [330, 90],
    [215, 205],
    [112, 292],
    [48, g[1] - 3],
    [-52, g[1] + 3],
    [-150, 318],
    [-262, 236],
    [-360, 120],
  ],
  cross: { leg: 4, at: g, span: 8.6 },
});
// at dawn the sun comes through one arch and has to reach the piano: from the third pine on, the row stands back from the road
const shades = (q) => q.type === "pine" && q.z > 255 && q.x > -8 && q.x < 2;
p.clear((q) => shades(q) || (q.x < 6 && q.x > -20 && ((q.type === "pine" && q.z > 312) || (q.type === "lamp" && q.z > 316))));
p.route(["main", 10, 412]);
// last, or every garden wall before them would change owner
p.wall({ road: "main", side: "L", from: 245.2, to: 268, set: 0.6, h: 2.1, style: "railing" });
p.wall({ road: "main", side: "L", from: 241.4, to: 245.2, set: 0.6, h: 2.1, style: "gate" });
p.line("pine", "main", "L", 286, 344, 15, 15, { r: 0.5, jitter: 1.6 });
// it is early: everybody's car is still where he left it last night, never at the same distance from the next one, half on the pavement where that saves a mirror. Last, so that nothing before them changes its number
const CAR = { panda: [0.85, 1.75], city: [0.88, 1.87], hatch: [0.92, 2.05], van: [1.05, 2.65], ape: [0.7, 1.45], cover: [0.95, 2.1] };
for (const [kind, s, off] of [
  ["car_city_blue", 63.3, -0.96],
  ["ape", 70.4, -0.86],
  ["car_city_wine", 92.2, -0.94],
  ["car_cover_grey", 103.6, -0.24],
  ["van_white", 109.7, -0.42],
  ["car_panda_wine", 115.2, -0.22],
  ["car_city_white", 145.6, -0.3],
  ["car_panda_sand", 172.4, -0.26],
  ["ape", 176.9, -0.5],
  ["car_hatch_blue", 262.5, -0.34],
  ["car_city_any", 268.2, -0.26],
])
  p.line(kind, "main", "R", s, s, 9, off, { box: CAR[kind.replace("car_", "").split("_")[0]], extra: true });
for (const s of [133.2, 166.8]) p.line("scooters_one", "main", "R", s, s, 9, -0.42, { box: [0.5, 0.9], extra: true });
// along the park, where nobody lives and everybody leaves the car: in twos and threes, with room to swear in between. None from the bus stop on: a car there sends the scooter wide, onto the lady who walks to it, and further up the first scooter waits. And none on the crossing: the last picture of the piano is taken from there
for (const [kind, s, off] of [
  ["car_panda_green", 214.6, -0.3],
  ["car_hatch_grey", 220.4, -0.22],
  ["van_any", 240.4, -0.4],
])
  p.line(kind, "main", "R", s, s, 9, off, { box: CAR[kind.replace("car_", "").split("_")[0]], extra: true });
// what a road like this has standing on its edge: the stop of the one bus there is, and two signs for the school
for (const [kind, s, side, off] of [
  ["bus_stop", 246.6, "R", 0.5],
  ["sign_school", 211.2, "R", 0.4],
  ["sign_school", 300.5, "R", 0.4],
])
  p.line(kind, "main", side, s, s, 9, off, { r: 0.05, extra: true });
p.prop("chair", 9.0, 105.95, 3.3, { extra: true }).prop("chair", 9.15, 104.45, -0.3, { extra: true });
export default p;
