// Sunset on a hill road: apartment blocks on the right, the city below on the left with its dome, starlings above.
import { Place } from "../lib.mjs";
const p = new Place("martes");
p.sky({ hdri: "the_sky_is_on_fire", sunToward: [0.31, 0.951], sunElevation: 5.5, time: "sunset" });
p.road("viale", {
  width: 7.4,
  walkL: 2.6,
  walkR: 2.2,
  surface: "asphalt",
  lines: "centre",
  pts: [
    [0, -34, 0],
    [0, 0, 0],
    [-1.5, 40, 1.1],
    [-5, 84, 2.6],
    [-6.5, 130, 3.9],
    [-4, 176, 4.4],
    [-1, 214, 4.3],
    [0, 250, 4.2],
    [0, 288, 4.2],
  ],
});
p.road("dietro", {
  width: 5,
  walkR: 1.2,
  surface: "asphalt",
  pts: [
    [-3.2, 60, 1.7],
    [-22, 62, 2],
    [-42, 70, 2.6],
    [-46, 100, 3.4],
    [-45, 140, 4.1],
    [-34, 160, 4.4],
    [-5.2, 160, 4.25],
  ],
});
p.square("forecourt", "asphalt", [
  [-11, 92],
  [-11.6, 126],
  [-18.6, 126],
  [-17.6, 92],
]);
p.building({
  id: "office",
  style: "palazzina",
  floors: 5,
  color: "brick",
  poly: [
    [-17.4, 94],
    [-18.2, 122],
    [-31, 121.6],
    [-30.2, 93.6],
  ],
  pilotis: true,
  seed: 11,
});
p.row("viale", "R", 44, [{ w: 22, set: 4.5, floors: 5, color: "cream", d: 13 }], { style: "palazzina" });
p.row(
  "viale",
  "R",
  206,
  [
    { w: 24, set: 4, floors: 6, color: "ochre", d: 13 },
    { w: 22, set: 4, gap: 7, floors: 5, color: "white", d: 13, shop: "FERRAMENTA" },
  ],
  { style: "palazzina" },
);
p.row("viale", "R", 6, [{ w: 26, set: 4.5, floors: 6, color: "brick", d: 14 }], { style: "palazzina" });
p.row(
  "dietro",
  "R",
  40,
  [
    { w: 22, set: 3, floors: 5, color: "white" },
    { w: 24, gap: 6, set: 3, floors: 6, color: "ochre" },
    { w: 20, gap: 7, set: 3, floors: 5, color: "cream" },
  ],
  { style: "palazzina", d: 12 },
);
p.wall({ road: "viale", side: "L", from: 20, to: 292, set: 0, h: 0.86, thick: 0.45, style: "parapet" });
p.wall({ road: "viale", side: "R", from: 6, to: 92, set: 0.3, h: 1.4, style: "garden", gates: 2 });
p.wall({
  pts: [
    [-10.6, 92],
    [-17, 91.4],
    [-30, 91],
  ],
  h: 1.4,
  style: "garden",
});
p.wall({
  pts: [
    [-11.4, 126.6],
    [-18, 126.6],
    [-31, 126],
  ],
  h: 1.4,
  style: "garden",
});
p.wall({ road: "viale", side: "R", from: 160, to: 188, set: 0.3, h: 1.4, style: "garden" });
p.wall({ road: "viale", side: "R", from: 200, to: 236.2, set: 0.3, h: 1.4, style: "garden", gates: 2 });
p.wall({ road: "viale", side: "R", from: 260.6, to: 292, set: 0.3, h: 1.4, style: "garden", gates: 2 });
// the last block has a shop and garages at its foot: no wall in front, the pavement runs up to the doors
p.walk([
  [-7.6, 202.6],
  [-6.4, 226],
  [-10.9, 226],
  [-12.2, 202.6],
]);
p.line("pine", "viale", "L", 30, 270, 19, 1.5, { r: 0.4, jitter: 3, skip: [4, 5, 9] });
p.line("lamp", "viale", "R", 22, 280, 32, 0.6, { r: 0.12 });
p.line("car", "viale", "R", 44, 90, 6.4, -1.05, {
  box: [0.85, 1.9],
  kinds: ["car_hatch_grey", "car_panda_white", "car_hatch_blue", "scooters"],
  skip: [2],
});
p.line("car", "viale", "R", 166, 262, 6.6, -1.05, {
  box: [0.85, 1.9],
  kinds: ["car_panda_red", "car_hatch_white", "scooters", "car_hatch_grey"],
  skip: [1, 4, 5, 9],
});
// the lawn at the corner: three pines, a hedge of oleander, water
p.prop("pine", -14.5, 73, 0.4, { r: 0.4 }).prop("pine", -20.5, 79, 2.1, { r: 0.4 }).prop("pine", -13.2, 84.5, 4.0, { r: 0.4 });
for (const [i, z] of [67.6, 70.2, 74.6, 77.4, 80.1].entries()) p.prop("oleander", -10.9 - (i % 2) * 0.5, z, i * 1.3, { r: 0.5 });
p.prop("nasone", -9.35, 72.4, -1.6, { r: 0.25 })
  .prop("chair", -12.6, 71.2, 2.3)
  .prop("chair", -13.5, 70.4, 1.1)
  .prop("bin", -9.4, 64.9, 0, { r: 0.25 });
// between the crossing and the office: a lawn on paper. A path cuts it from the pavement to the street behind, and hoops of iron keep the cars out where nobody walks
p.zone("lawn", {
  poly: [
    [-9.9, 66.5],
    [-24, 68],
    [-40.5, 73.5],
    [-42.5, 90],
    [-30, 90.4],
    [-17, 90.8],
    [-11, 91.4],
  ],
  path: [
    [-10, 69.2],
    [-15.5, 71.6],
    [-23, 77.8],
    [-31, 82],
    [-43, 85.5],
  ],
  half: 0.42,
  hoops: [
    [
      [-10.35, 73.6],
      [-10.75, 90.6],
    ],
    [
      [-12.4, 66.9],
      [-23.6, 67.9],
    ],
  ],
});
p.segment([-10.35, 73.6], [-10.75, 90.6]).segment([-12.4, 66.9], [-23.6, 67.9]);
// whoever works upstairs is still here: noses to the porch, between the blue lines, and the way to the door is free. A phone only sees them when it is about to touch them
p.prop("car_hatch_blue", -14.9, 96.6, -Math.PI / 2 + 0.03, { box: [0.85, 1.9], extra: 40 })
  .prop("car_panda_white", -14.7, 101.6, -Math.PI / 2 - 0.05, { box: [0.8, 1.75], extra: 40 })
  .prop("car_hatch_grey", -15.1, 113.2, -Math.PI / 2 + 0.02, { box: [0.85, 1.9], extra: 40 });
p.prop("scooters", -16.2, 116.4, -Math.PI / 2, { box: [1, 1.2], extra: 40 });
p.marker("office", -14.4, 108, -Math.PI / 2, { door: [-22.9, 106.3] });
p.portal("entry", "viale", 34, -1, { to: "sanlorenzo", at: "exit" });
p.portal("exit", "viale", 290, 1, { to: "minerva", at: "entry", turn: -1 });
p.markerOn("spawn", "viale", 40, -1.7);
// beyond the parapet the hill falls away: roofs, and the dome in the light of the evening
p.landmark({
  type: "panorama",
  road: "viale",
  side: "L",
  from: 7.4,
  to: 46,
  depth: 26,
  eye: [-2, 5.5, 60],
  dome: { angle: 10.5, distance: 940, turn: 0.55 },
});
// nobody ever resurfaced the last half metre: under the asphalt of Rome there is an older street
p.zone("setts", 0.62);
p.route(["viale", 34, 300, -1.7]);
export default p;
