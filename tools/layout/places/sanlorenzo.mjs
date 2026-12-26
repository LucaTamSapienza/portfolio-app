// San Lorenzo. Afternoon sun on a long railway wall, then the rain in a narrow street.
// Everything is flat: the wet road is a mirror.
import { Place } from "../lib.mjs";
const p = new Place("sanlorenzo");
p.sky({ hdri: "tiber_2", sunToward: [0.5, -0.866], sunElevation: 43, time: "afternoon", rain: true });

p.road("volsci", {
  width: 7,
  walkL: 2.1,
  walkR: 2.1,
  surface: "sampietrini",
  pts: [
    [0, 182],
    [30, 183],
    [75, 182.4],
    [130, 181],
    [184, 181],
  ],
});
p.road("scalo", {
  width: 8,
  walkL: 2.2,
  walkR: 1.6,
  surface: "sampietrini",
  pts: [
    [0, 40],
    [0, 100],
    [0, 188],
  ],
});
p.road("arrivo", {
  width: 8,
  walkL: 2,
  walkR: 1.6,
  surface: "asphalt",
  pts: [
    [0, -34],
    [0, 0],
    [0, 41],
  ],
});
p.road("equi", {
  width: 6,
  walkL: 1.7,
  walkR: 1.7,
  surface: "sampietrini",
  pts: [
    [62, 182.6],
    [61, 150],
    [59, 110],
    [55, 80],
    [38, 64],
    [16, 60],
    [0, 60],
  ],
});
p.square("piazza", "asphalt", [
  [4, 6],
  [30, 8],
  [31, 44],
  [4, 47],
]);

const U = { style: "umbertino", d: 13 };
// `bays` are the openings of a ground floor from left to right: a window, a Door, a Shutter down, Half down, a Mural on it, or a shop that is open
// the block between the two parallel streets
p.row(
  "scalo",
  "L",
  32,
  [
    { w: 15, floors: 4, color: "ochre", bays: ["M", "forno", "bar", "D", "w"], lean: [2, 2] },
    { w: 17, floors: 5, color: "salmon", bays: ["w", "w", "D", "S", "w", "w"] },
    { w: 14, floors: 4, color: "cream", bays: ["S", "D", "bici", "H"] },
    { w: 18, floors: 5, color: "red", bays: ["w", "S", "w", "D", "w", "w"] },
    { w: 14, floors: 4, color: "grey", bays: ["S", "H", "D", "S"] },
    { w: 14, floors: 4, color: "yellow", bays: ["w", "D", "w", "S"] },
  ],
  U,
);
// corner of the block, up to the mouth of the side street
p.row(
  "volsci",
  "L",
  21,
  [
    { w: 17, floors: 5, color: "salmon", shop: 2 },
    { w: 18, floors: 4, color: "ochre", door: true },
  ],
  U,
);
p.row(
  "equi",
  "R",
  17,
  [
    { w: 15, floors: 4, color: "cream" },
    { w: 16, floors: 5, color: "ochre", door: true },
    { w: 16, floors: 4, color: "grey" },
    { w: 13, floors: 4, color: "salmon" },
  ],
  { ...U, d: 11 },
);
p.row(
  "equi",
  "L",
  17,
  [
    { w: 15, floors: 4, color: "red" },
    { w: 17, floors: 4, color: "cream", door: true },
    { w: 16, floors: 5, color: "yellow" },
    { w: 15, floors: 4, color: "ochre" },
  ],
  U,
);
// the rain street, a canyon
p.row(
  "volsci",
  "L",
  68,
  [
    { w: 15, floors: 5, color: "ochre", bays: ["S", "D", "forno", "S", "w"], pharmacy: true },
    { w: 17, floors: 4, color: "grey", door: true },
    { w: 15, floors: 5, color: "salmon", bays: ["w", "S", "D", "bici", "H"] },
    { w: 16, floors: 4, color: "cream", door: true },
    { w: 14, floors: 4, color: "yellow", shop: 1 },
  ],
  U,
);
p.row(
  "volsci",
  "R",
  25,
  [
    { w: 16, floors: 4, color: "yellow", bays: ["w", "M", "D", "bar", "S"] },
    { w: 18, floors: 5, color: "red", door: true },
    { w: 15, floors: 5, color: "cream", bays: ["S", "w", "D", "H", "w"] },
    { w: 17, floors: 4, color: "ochre", door: true },
    { w: 15, floors: 5, color: "salmon", shop: 3 },
    { w: 16, floors: 4, color: "grey", door: true },
    { w: 20, floors: 4, color: "yellow", shop: 1 },
  ],
  U,
);

// The street ends against the blind side of a palazzo, five storeys of Lulù asleep on it (gen/blind.py, tools/mural/giant.py).
// Its front looks the other way, over the yard of the railway. Sapienza, the Marco Polo building, stands beside it.
p.building({
  id: "gatta",
  style: "umbertino",
  floors: 6,
  color: "ochre",
  poly: [
    [-11.1, 206],
    [7.9, 206],
    [7.9, 193],
    [-11.1, 193],
  ],
  fronts: [0],
  blind: 2,
  seed: 4,
});
p.building({
  id: "marcopolo",
  style: "rationalist",
  floors: 5,
  color: "travertine",
  poly: [
    [24.85, 188.55],
    [7.9, 188.55],
    [7.9, 206],
    [24.85, 206],
  ],
  seed: 2,
});

// the wall that paints itself
p.wall({
  id: "mural",
  pts: [
    [-6.1, 58],
    [-6.1, 170],
  ],
  h: 5.2,
  thick: 0.8,
  style: "railway",
});
p.wall({
  pts: [
    [-6.1, 170],
    [-12.2, 177],
    [-12.2, 193],
  ],
  h: 5.2,
  style: "railway",
});
// `words`: from where to where somebody has written something. Nothing grows over it, and tools/mural/wall.py says no when a word moves out
p.zone("mural", {
  x: -6.1,
  from: 62,
  to: 168,
  h: 5.2,
  words: [
    [63.1, 68.8],
    [90.9, 100.8],
    [118.6, 122.2],
    [125.3, 131.4],
    [143.2, 160],
  ],
});
p.wall({
  pts: [
    [-5.8, -34],
    [-5.8, 58],
  ],
  h: 4.2,
  style: "railway",
});
p.wall({
  pts: [
    [6, -34],
    [6, 5],
    [31, 7],
  ],
  h: 4.2,
  style: "railway",
});
p.wall({
  pts: [
    [31, 7],
    [32, 45],
    [16, 55.5],
  ],
  h: 2.4,
  style: "hoarding",
});
p.building({
  id: "viaduct",
  style: "viaduct",
  floors: 0,
  poly: [
    [-30, 14],
    [60, 24],
    [60, 34],
    [-30, 24],
  ],
  solid: false,
  seed: 1,
});
p.wall({
  pts: [
    [144, 176],
    [184, 175.3],
  ],
  h: 6,
  style: "railway",
});
p.wall({
  pts: [
    [142, 186.6],
    [184, 186.7],
  ],
  h: 6,
  style: "railway",
});

p.line("car", "scalo", "L", 44, 120, 5.6, -1.0, {
  box: [0.85, 1.9],
  kinds: ["car_hatch_blue", "car_panda_white", "scooters", "car_hatch_grey", "car_panda_red", "van_white"],
  skip: [3, 5],
});
p.line("car", "volsci", "L", 30, 134, 6.2, -1.0, {
  box: [0.85, 1.9],
  kinds: ["car_hatch_white", "scooters", "car_panda_blue", "ape", "car_hatch_grey"],
  skip: [2, 5, 9, 13],
});
p.line("lamp_wall", "volsci", "R", 24, 134, 27, 2.0, {});
p.line("lamp_wall", "scalo", "L", 40, 128, 29, 2.1, {});
p.line("bollard", "scalo", "R", 24, 130, 6, 0.35, { r: 0.12 });
p.prop("panda_sale", 7.2, 43, 0.12, { box: [0.8, 1.75] });
p.prop("nasone", 12, 57.4, 0, { r: 0.25 })
  .prop("dumpster", 18, 9.2, 1.57, { box: [0.8, 0.6] })
  .prop("dumpster", 21, 9.4, 1.57, { box: [0.8, 0.6] });
p.prop("tree_plane", 11.4, 12.6, 0, { r: 0.3 })
  .prop("tree_plane", 24.6, 14.2, 1, { r: 0.3 })
  .prop("tree_plane", 12, 34, 2, { r: 0.3 })
  .prop("tree_plane", 21, 35, 3, { r: 0.3 });
p.prop("traffic_light", 5.4, 177.2, 0, { r: 0.12 });
// what stands in the square is drawn by gen/scalo.py: here only what a scooter would hit
for (const [x, z, hx, hz, yaw] of [
  [8.7, 50.6, 1.7, 1.2, -1.63],
  [11.6, 22, 1.6, 1, 0.25],
  [16.4, 25.2, 1.3, 0.9, -0.12],
  [15.2, 21.2, 1.1, 0.8, 0.1],
  [16.7, 34.7, 7.4, 2.5, 0.05],
  [23.2, 28, 1.8, 0.9, 0],
])
  p.out.colliders.boxes.push([x, z, hx, hz, yaw]);

// added last: the street furniture is remembered by its number
p.prop("bin", 4.42, 76.1, -1.57, { r: 0.25 })
  .prop("chair", 2.9, 100.7, 2.9, { r: 0.3 })
  .prop("scooters", 23.4, 21.2, 0.4, { box: [1, 1.2] })
  .prop("dumpster", 27.6, 25.2, -1.5, { box: [0.8, 0.6] });
p.prop("sign_no", 4.36, 63.2, 3.1, { r: 0.1 });

// one street cannot see into the other: what is small there is not drawn from here
p.zone("behind", [
  { from: [-6, -60, 6, 165], hide: [44, 166, 300, 300] },
  { from: [-6, 66, 6, 165], hide: [40, -100, 300, 300] },
  { from: [34, 172, 300, 200], hide: [-60, -100, 30, 158] },
  { from: [20, 172, 34, 200], hide: [-60, -100, 30, 130] },
]);
p.zone("rain", { road: "volsci", from: 12, to: 150 });
p.marker("panda", 4.2, 43, 0);
p.portal("entry", "arrivo", 34, -1, { to: "borgata", at: "exit" });
p.portal("exit", "volsci", 152, 1, { to: "martes", at: "entry" });
p.markerOn("spawn", "arrivo", 40, -1.6);
p.route(["arrivo", 34, 74], ["scalo", 4, 136], ["volsci", 12, 182]);
export default p;
