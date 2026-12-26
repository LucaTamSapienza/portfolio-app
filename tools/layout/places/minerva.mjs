// Blue hour at the university city: a basin of still water and a colossal head of Minerva.
import { Place } from "../lib.mjs";
const p = new Place("minerva");
// how much of the light is sky and how much is lamps, colour by colour: a wet square at this hour is grey blue, and the gold belongs to the lamps
p.sky({
  hdri: "blue_hour",
  sunToward: [-0.6, 0.8],
  sunElevation: -6,
  time: "bluehour",
  grade: { sky: [1.6, 1.7, 1.42], lamps: [1, 0.76, 0.38] },
});
p.square(
  "pool",
  "water",
  [
    [7.5, 92],
    [7.5, 124],
    [-7.5, 124],
    [-7.5, 92],
  ],
  0,
);
p.square(
  "plaza",
  "travertine",
  [
    [27, 74],
    [27, 146],
    [-27, 146],
    [-27, 74],
  ],
  0,
);
p.road("viale", {
  width: 9,
  walkL: 3,
  walkR: 3,
  surface: "asphalt",
  pts: [
    [0, -34],
    [0, 0],
    [0, 40],
    [0, 75],
  ],
});
p.road("uscita", {
  width: 7,
  walkL: 2.5,
  walkR: 2.5,
  surface: "asphalt",
  pts: [
    [26, 110],
    [60, 110],
    [100, 110],
    [134, 110],
  ],
});
p.building({
  id: "rettorato",
  style: "rettorato",
  floors: 4,
  color: "travertine",
  poly: [
    [27, 147],
    [-27, 147],
    [-27, 163],
    [27, 163],
  ],
  seed: 1,
});
p.out.colliders.boxes.push([0, 142.2, 17.3, 5, 0]); // its steps
// nobody gets stuck in a corner: a wheel that ends up there slides out
for (const s of [1, -1])
  for (const [x, z] of [
    [16.2, 146.7],
    [27.7, 146.7],
    [27.6, 74],
  ])
    p.out.colliders.boxes.push([s * x, z, 1, 1, Math.PI / 4]);
p.building({
  id: "west",
  style: "rationalist",
  deep: true,
  floors: 3,
  color: "brick",
  poly: [
    [-28, 74],
    [-28, 146],
    [-42, 146],
    [-42, 74],
  ],
  seed: 2,
});
p.building({
  id: "east_a",
  style: "rationalist",
  deep: true,
  floors: 3,
  color: "brick",
  poly: [
    [28, 146],
    [28, 116],
    [42, 116],
    [42, 146],
  ],
  seed: 3,
});
p.building({
  id: "east_b",
  style: "rationalist",
  deep: true,
  floors: 3,
  color: "brick",
  poly: [
    [28, 104],
    [28, 74],
    [42, 74],
    [42, 104],
  ],
  seed: 4,
});
p.building({
  id: "lettere",
  style: "rationalist",
  deep: true,
  floors: 3,
  color: "travertine",
  poly: [
    [9, 14],
    [9, 62],
    [24, 62],
    [24, 14],
  ],
  seed: 5,
});
p.building({
  id: "legge",
  style: "rationalist",
  deep: true,
  floors: 3,
  color: "travertine",
  poly: [
    [-9, 62],
    [-9, 14],
    [-24, 14],
    [-24, 62],
  ],
  seed: 6,
});
p.wall({
  pts: [
    [7.6, -34],
    [7.6, 13],
  ],
  h: 4,
  style: "railway",
}).wall({
  pts: [
    [-7.6, -34],
    [-7.6, 13],
  ],
  h: 4,
  style: "railway",
});
p.wall({
  pts: [
    [9, 62],
    [10, 73.8],
    [27.4, 73.8],
  ],
  h: 1.2,
  style: "hedge",
}).wall({
  pts: [
    [-9, 62],
    [-10, 73.8],
    [-27.4, 73.8],
  ],
  h: 1.2,
  style: "hedge",
});
p.wall({
  pts: [
    [42, 104.2],
    [118, 104.2],
  ],
  h: 3,
  style: "garden",
}).wall({
  pts: [
    [42, 115.8],
    [118, 115.8],
  ],
  h: 3,
  style: "garden",
});
p.wall({
  id: "basin",
  pts: [
    [8, 91.5],
    [8, 124.5],
    [-8, 124.5],
    [-8, 91.5],
    [8, 91.5],
  ],
  h: 0.45,
  style: "basin",
});
p.line("pine", "viale", "L", 50, 100, 14, 1.8, { r: 0.45 }).line("pine", "viale", "R", 50, 100, 14, 1.8, { r: 0.45 });
[
  [20, 82],
  [20, 138],
  [-20, 82],
  [-20, 138],
  [13, 88],
  [-13, 88],
  [13, 128],
  [-13, 128],
].forEach(([x, z]) => p.prop("lamp_low", x, z, 0, { r: 0.15 }));
// a light every fourteen metres, once on this side and once on that
[
  [6.4, 9],
  [-6.4, 23],
  [6.4, 37],
  [-6.4, 51],
  [6.4, 65],
].forEach(([x, z]) => p.prop("lamp_low", x, z, 0, { r: 0.15 }));
// one car in three bays, one scooter, three bicycles that have been here since the last exam
p.prop("car_hatch_grey", 3.45, 33.9, 0, { box: [0.9, 2.05] });
p.prop("scooters_one", 3.7, 45.5, 0, { box: [1.0, 0.8] });
p.prop("bikes", -12.4, 78.2, 0.12, { box: [1.4, 1.1] });
// and whoever has a lesson at seven leaves his scooter where the hedge ends
p.prop("scooters", 14.6, 75.6, Math.PI / 2, { box: [1, 1.3] });
p.prop("scooters", 18.4, 75.7, Math.PI / 2, { box: [1, 1.3] });
p.prop("minerva", 0, 100.5, Math.PI, { r: 2 });
// three pines that were here before the paving: each in its square of earth, well off the line the scooter takes
for (const [x, z] of [
  [18, 92],
  [-18, 92],
  [22, 118],
])
  p.prop("pine", x, z, 0, { r: 0.45 });
p.marker("ask", 0, 86, 0);
p.portal("entry", "viale", 34, -1, { to: "martes", at: "exit" });
p.portal("exit", "uscita", 76, 1, { to: "colosseo", at: "entry" });
p.markerOn("spawn", "viale", 40, -1.6);
p.route(["viale", 34, 109]);
// round the basin and out to the left
p.out.route.push(
  ...[
    [-2, 80],
    [3, 83],
    [9, 87],
    [13, 93],
    [15.5, 100],
    [20, 106.5],
    [27, 108.6],
    [45, 108.8],
    [70, 108.8],
    [92, 108.8],
  ],
);
// What came last goes last: each thing takes its shape from its place in this list, and the pines were already the right ones
// whoever teaches here parks where he should not: along the houses, never two of the same colour together. A phone does without them
for (const [type, x, z, yaw] of [
  ["car_hatch_blue", -25.6, 84.2, 0.03],
  ["car_panda_red", -25.7, 98.2, Math.PI - 0.02],
  ["car_hatch_white", -25.6, 108.3, 0],
  ["car_panda_sand", 25.7, 79.4, -0.02],
  ["car_hatch_grey", 25.6, 83.7, Math.PI + 0.03],
  ["car_panda_green", 25.6, 124.5, 0.02],
  ["car_hatch", 25.7, 128.8, Math.PI],
])
  p.prop(type, x, z, yaw, { box: [0.9, 2.05], extra: 1 });
// benches of the same stone as everything else, a bin that nobody empties before an exam, two barriers that nobody ever takes back
p.prop("bench_stone", -22.6, 86, Math.PI / 2, { box: [1.05, 0.3] })
  .prop("bench_stone", -22.6, 100.6, Math.PI / 2, { box: [1.05, 0.3] })
  .prop("bench_stone", 22.6, 84.6, -Math.PI / 2, { box: [1.05, 0.3] });
p.prop("bin", -22.5, 88.1, Math.PI / 2, { r: 0.24, full: true });
// and the students, who come in threes: what stands here at seven in the evening goes home at eight. The van belongs to whoever is still unloading chairs
for (const [type, x, z, yaw] of [
  ["scooters", -25.3, 91.2, -Math.PI / 2],
  ["car_panda_white", -25.6, 116.8, 0.02],
  ["car_hatch_grey", -25.7, 112.55, Math.PI],
  ["car_panda_red", -25.6, 133.4, 0],
  ["scooters", 25.3, 92.4, Math.PI / 2],
  ["car_hatch_white", 25.6, 98.6, Math.PI - 0.03],
  ["van_white", 25.45, 134.1, 0.02],
])
  p.prop(type, x, z, yaw, { box: type === "scooters" ? [1.3, 1] : type === "van_white" ? [1.05, 2.65] : [0.9, 2.05], extra: 1 });
// The row that is always there, noses to the steps, in front of a sign that says no parking: two gaps, because somebody has just left. The ones in the middle would stand behind the shield, where nobody can see them
for (const [type, x, yaw] of [
  ["car_hatch_blue", -16.6, 0.04],
  ["car_panda_red", -14.1, -0.03],
  ["car_hatch_white", -11.7, 0.02],
  ["car_panda_white", -9.2, Math.PI + 0.03],
  ["car_hatch_grey", -6.6, 0.01],
  ["car_panda_sand", 6.5, -0.04],
  ["car_hatch", 9.0, 0.03],
  ["car_panda_green", 13.9, Math.PI - 0.02],
  ["car_hatch_white", 16.4, 0.05],
])
  p.prop(type, x, 133.6 + 0.25 * Math.sin(x * 3), yaw, { box: [0.9, 2.05], extra: 1 });
p.prop("transenna", -13.9, 84.6, Math.PI + 0.1, { box: [1.15, 0.2] }).prop("transenna", -16.0, 85.4, Math.PI - 0.62, { box: [1.15, 0.2] });
// Nobody leaves a car's length here: two hands to the bumper in front, two to the one behind
for (const [type, x, z, yaw] of [
  ["car_hatch_blue", -25.6, 103.25, 0.01],
  ["car_hatch_blue", -25.65, 121.05, Math.PI + 0.02],
  ["car_hatch_grey", -25.6, 129.1, -0.02],
  ["car_panda_wine", 25.65, 88, 0.02],
  ["car_panda_wine", 11.5, 133.5, 0.02],
])
  p.prop(type, x, z, yaw, { box: [0.9, 2.05], extra: 1 });
// between two bumpers there is no way through, and a front wheel that tries stays there: what the eye sees as one row is one row for whoever rides into it
{
  const row = p.out.props.filter((q) => /^(car|van)_/.test(q.type) && Math.abs(q.x) > 25),
    half = (q) => (/^van/.test(q.type) ? 2.65 : 2.05);
  for (const side of [-1, 1]) {
    const line = row.filter((q) => q.x * side > 0).sort((a, b) => a.z - b.z);
    line.slice(1).forEach((q, i) => {
      const o = line[i],
        from = o.z + half(o),
        to = q.z - half(q);
      if (to > from && to - from < 1.6)
        p.out.colliders.boxes.push([25.6 * side, +((from + to) / 2).toFixed(2), 0.85, +((to - from) / 2 + 0.1).toFixed(2), 0]);
    });
  }
}
export default p;
