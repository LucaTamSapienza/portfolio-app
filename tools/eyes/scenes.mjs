// Moments worth a picture. `js` runs in the page with g (the game), sim(seconds) and key(name).
const go = (s) => `g.stand(${s}); g.auto = true; g.rider.bike.engineOn = true;`;
/** The scooter from any side: distance, angle from behind (radians, towards the rider's right), height of the eye and of the target. */
const around = (d, a, h, at = 0.75, fov = 30) =>
  `{ const b = g.rider.bike, V = g.rig.camera.position, y = b.yaw + Math.PI + ${a}; g.rig.play({ pos: V.clone().set(b.x + Math.sin(y) * ${d}, b.y + ${h}, b.z + Math.cos(y) * ${d}), look: V.clone().set(b.x, b.y + ${at}, b.z), fov: ${fov} }, 0.01); await sim(0.1); }`;
/** A thing of the plan from close by: its type, how many to skip, distance, angle from its front, height of the eye. */
const thing = (type, skip, d, a, h, at = 0.7, fov = 32) =>
  `{ const q = g.journey.place.plan.props.filter((p) => p.type.startsWith("${type}"))[${skip}], V = g.rig.camera.position, y = q.yaw + ${a}, r = g.journey.place.route.project(q.x, q.z).s - g.journey.place.open[0]; g.stand(r - 7); g.rig.play({ pos: V.clone().set(q.x + Math.sin(y) * ${d}, q.y + ${h}, q.z + Math.cos(y) * ${d}), look: V.clone().set(q.x, q.y + ${at}, q.z), fov: ${fov} }, 0.01); await sim(0.3); }`;
/** Waits for a room that loads while the ride has already started. */
const there = (room) =>
  `while (!g.journey.place.root.children.some((c) => c.name === "${room}")) await new Promise((r) => setTimeout(r, 80));`;
/** Until the game itself asks for a throw: how long the way up takes is its business. */
const asked = `for (let i = 0; i < 90 && !(document.querySelector("#hint").dataset.id || "").includes("Hold to aim"); i++) await sim(0.1); await sim(0.4);`;
/** The ginger cat where he waits, from so far and so many radians away from his nose. */
const ginger = (d, a, h = 0.35) =>
  `{ let him = null; for (let i = 0; i < 220 && !him; i++) { g.journey.place.root.traverse((o) => { if (/_coat$/.test(o.name) && o.parent) him = o; }); if (!him) await new Promise((r) => setTimeout(r, 80)); } if (!him) return "no cat"; const V = g.rig.camera.position, r = him.parent; let top = r; while (top.parent !== g.journey.place.root) top = top.parent; const p = V.clone().setFromMatrixPosition(top.matrixWorld), y = top.rotation.y + ${a}; if (${d} < 2) g.stand(Math.max(0, g.journey.place.route.project(p.x, p.z).s - g.journey.place.open[0] - 6)); await sim(1.5); g.rig.play({ pos: V.clone().set(p.x + Math.sin(y) * ${d}, p.y + ${h}, p.z + Math.cos(y) * ${d}), look: p.setY(p.y + 0.2), fov: 32 }, 0.01); await sim(0.9); }`;
/** A bone of Luca's (or a socket of what he rides) from close by: angle from behind him, height above it. */
const bone = (find, d, a, h, fov = 34, lift = 0) =>
  `{ const o = ${find}, V = g.rig.camera.position; o.updateWorldMatrix(true, false); const p = V.clone().setFromMatrixPosition(o.matrixWorld), w = g.rider.subject().yaw + Math.PI + ${a}; p.y += ${lift}; g.rig.play({ pos: V.clone().set(p.x + Math.sin(w) * ${d}, p.y + ${h}, p.z + Math.cos(w) * ${d}), look: p, fov: ${fov} }, 0.01); await sim(0.1); }`;
/** A question for Minerva by its words: the one she has just answered hides, so their numbers move. */
const ask = (words) => `[...document.querySelectorAll('#ask .chips button')].find((b) => ${words}.test(b.textContent)).click();`;
const his = (n) => `g.rider.cast.luca.getObjectByName("${n}")`,
  grip = (s) => `g.rider.body.root.getObjectByName("socket_grip_${s}")`;
export const SCENES = [
  // her neck, doing everything a neck does
  ...[
    ["pack", "", 0.7, 0.9],
    ["pack-back", "", 0.75, -0.5],
    [
      "pack-turn",
      "g.rider.glance = -4; g.rider.gaze = g.rig.camera.position.clone().set(g.rider.bike.x + 30, 3, g.rider.bike.z);",
      0.75,
      0.3,
    ],
  ].map(([n, js, d, a], i) => ({
    name: `neck-${n}`,
    place: "borgata",
    ...(i ? {} : { fresh: true }),
    js: `${i ? "" : "g.stand(66); await sim(1.2); "}${js} await sim(0.8); { const c = g.rider.cast.lulu, V = g.rig.camera.position; c.updateWorldMatrix(true, true); const p = V.clone().setFromMatrixPosition(c.getObjectByName("neck_01").matrixWorld), y = g.rider.bike.yaw + Math.PI + ${a}; g.rig.play({ pos: V.clone().set(p.x + Math.sin(y) * ${d}, p.y + 0.08, p.z + Math.cos(y) * ${d}), look: p, fov: 28 }, 0.01); await sim(0.1); }`,
  })),
  ...[
    ["walk", 0.34, 0, 0.75],
    ["trot", 0.75, 0, 0.6],
    ["run", 2.4, 0, 0.9],
    ["sit", 0, 1, 0.4],
  ].map(([n, pace, sit, a], i) => ({
    name: `neck-${n}`,
    place: "borgata",
    js: `${i ? "" : 'g.rig.play(null, 0.01); g.stand(66); await sim(0.3); key("foot"); await sim(2.4); g.rider.lead = () => {}; '}{ const c = g.rider.cat, V = g.rig.camera.position, step = () => { c.sit = ${sit}; c.pace = ${pace}; }; for (let i = 0; i < 12; i++) { step(); await sim(0.1); } const w = c.yaw + ${a}; g.rig.play({ pos: V.clone().set(c.x + Math.sin(w) * 0.95, c.y + 0.22, c.z + Math.cos(w) * 0.95), look: V.clone().set(c.x + Math.sin(c.yaw) * 0.12, c.y + 0.21, c.z + Math.cos(c.yaw) * 0.12), fov: 30 }, 0.01); await sim(0.05); }`,
  })),
  // people: who sits, whoever walks with his shadow, and a face. From eight metres with a long lens: nearer than that after a cut nobody is there (Discretion in play/folk.ts)
  ...[
    ["rim", [-7.6, 82.8], [-5.2, 0.75, 91], 26],
    ["rim-side", [-13, 86.5], [-5.4, 0.8, 90.9], 22],
    ["bench", [-14.4, 87.6], [-22.3, 0.7, 86], 20],
    ["steps", [-3.4, -6], [-6, 1.0, 3.6], 26],
    ["edge", [16.6, 100], [8.4, 0.75, 102.1], 22],
    ["face", [-15, 86.6], [-22.2, 1.1, 85.5], 7],
    ["yellow", [-6.6, 82.4], [-5.5, 1.15, 89.7], 14],
  ].map(([n, from, to, fov], i) => ({
    name: `folk-${n}`,
    place: "minerva",
    ...(i ? {} : { fresh: true }),
    js: `g.stand(${n === "steps" ? 1 : n === "edge" ? 92 : 60}); await sim(${i ? 0.6 : 1.6}); { const V = g.rig.camera.position, y = g.journey.place.ground.height(${from}); g.rig.play({ pos: V.clone().set(${from[0]}, y + 1.5, ${from[1]}), look: V.clone().set(${to[0]}, y + ${to[1]}, ${to[2]}), fov: ${fov} }, 0.01); await sim(0.6); }`,
  })),
  ...["borgata", "sanlorenzo", "martes"].flatMap((place) =>
    [0, 1].map((k) => ({
      name: `folk-${place}-${k + 1}`,
      place,
      ...(k ? {} : { fresh: true }),
      js: `${k ? "" : `g.stand(${{ borgata: 60, sanlorenzo: 60, martes: 48 }[place]}); await sim(2);`} { const all = g.journey.place.root.children.filter((c) => c.name === "folk" && c.isSkinnedMesh), me = g.rider.bike, V = g.rig.camera.position, far = (a) => Math.hypot(a.position.x - me.x, a.position.z - me.z), near = all.filter((a) => far(a) > 9).sort((a, b) => far(a) - far(b))[${k}]; if (!near) return "nobody"; const aim = () => { const q = near.position, d = far(near); g.rig.play({ pos: V.clone().set(q.x + ((me.x - q.x) / d) * 8.5, q.y + 2.6, q.z + ((me.z - q.z) / d) * 8.5), look: V.clone().set(q.x, q.y + 0.6, q.z), fov: 30 }, 0.01); }; aim(); await sim(0.3); aim(); await sim(0.05); }`,
    })),
  ),
  // on foot, waiting: from every side, and his shins and seat from close by
  ...[
    ["back", "spine_02", 2.6, 0.35, 0.35, 38, -0.25],
    ["side", "spine_02", 2.6, 1.5, 0.1, 38, -0.25],
    ["front", "spine_02", 2.6, 2.7, 0.2, 38, -0.25],
    ["shin", "calf_l", 0.95, -1.4, 0.1, 40, -0.3],
    ["shin-r", "calf_r", 0.95, 1.5, 0.1, 40, -0.3],
    ["seat", "pelvis", 0.9, 0.3, 0.1, 44, -0.1],
  ].map(([n, b, d, a, h, fov, lift], i) => ({
    name: `stand-${n}`,
    place: "borgata",
    ...(i ? {} : { fresh: true }),
    js: `${i ? "" : 'g.stand(66); await sim(0.3); key("foot"); await sim(4); '}${bone(his(b), d, a, h, fov, lift)}`,
  })),
  // in the air, half way to the top of a wall that is not there
  {
    name: "neck-jump",
    place: "borgata",
    js: `g.rig.play(null, 0.01); g.stand(66); await sim(0.3); if (g.rider.mode === "ride") { key("foot"); await sim(2.4); } g.rider.lead = () => {}; { const c = g.rider.cat, V = g.rig.camera.position, w = c.yaw, l = g.rider.cast.lulu; g.rider.hop(c.x + Math.sin(w) * 1.1, c.y + 0.5, c.z + Math.cos(w) * 1.1, w); await sim(0.18); { const t = g.rider.leap.t; Object.defineProperty(g.rider.leap, "t", { get: () => t, set() {} }); } /* she stays up there until the picture is taken */ await sim(0.02); l.updateWorldMatrix(true, true); const p = V.clone().setFromMatrixPosition(l.getObjectByName("neck_01").matrixWorld); g.rig.play({ pos: V.clone().set(p.x + Math.sin(w + 0.7) * 1.2, p.y + 0.05, p.z + Math.cos(w + 0.7) * 1.2), look: p, fov: 32 }, 0.01); await sim(0.04); }`,
  },
  {
    name: "lap-stop",
    place: "borgata",
    fresh: true,
    js: `g.stand(66); await sim(1.6); ${bone('g.rider.body.root.getObjectByName("socket_seat")', 1.1, 2.7, 0.75, 34, 0.12)}`,
  },
  // whoever is alive, from a metre: what a street hides, these show
  ...["borgata", "sanlorenzo", "martes", "minerva", "colosseo"].map((place) => ({
    name: `ginger-${place}`,
    place,
    fresh: true,
    js: ginger(1.25, 0.55),
  })),
  { name: "ginger-side", place: "minerva", js: ginger(1.1, -1.2) },
  ...[
    ["r", 0.75, 0.8, 0.3],
    ["l", 0.75, -0.8, 0.3],
    ["r", 0.7, 1.7, -0.12],
    ["l", 0.7, -2.6, 0.12],
    ["r", 0.7, 2.6, 0.12],
  ].map(([s, d, a, h], i) => ({
    name: `grip-${i + 1}`,
    place: "borgata",
    ...(i ? {} : { fresh: true }),
    js: `${i ? "" : "g.stand(66); await sim(1.2); "}${bone(grip(s), d, a, h)}`,
  })),
  { name: "car-hatch", place: "sanlorenzo", fresh: true, js: thing("car_hatch", 1, 4.6, 0.65, 1.35) },
  { name: "car-panda", place: "sanlorenzo", js: thing("car_panda", 1, 4.4, -0.7, 1.3) },
  { name: "car-back", place: "sanlorenzo", js: thing("car_hatch", 2, 4.6, 2.6, 1.2) },
  { name: "car-van", place: "sanlorenzo", js: thing("van", 0, 6, 0.7, 1.5, 0.95) },
  { name: "car-ape", place: "sanlorenzo", js: thing("ape", 0, 4, -0.75, 1.2) },
  { name: "car-scooters", place: "sanlorenzo", js: thing("scooters", 0, 3.6, -1.5, 1.2, 0.55) },
  { name: "bike-rear", place: "borgata", fresh: true, js: `g.stand(66); await sim(0.4); ${around(3.4, 0, 1.5, 0.8, 42)}` },
  { name: "bike-three", place: "borgata", js: around(3.4, 0.6, 1.35) },
  { name: "bike-side", place: "borgata", js: around(3.4, -1.45, 0.8, 0.6, 40) },
  { name: "bike-front", place: "borgata", js: around(3.4, 2.5, 1.3) },
  {
    name: "lulu-pack",
    place: "borgata",
    fresh: true,
    js: `g.stand(66); await sim(1.5); { const c = g.rider.cast.lulu, V = g.rig.camera.position; c.updateWorldMatrix(true, true); const p = V.clone().setFromMatrixPosition(c.matrixWorld), b = g.rider.bike, y = b.yaw + Math.PI + 0.25; g.rig.play({ pos: V.clone().set(p.x + Math.sin(y) * 0.95, p.y + 0.22, p.z + Math.cos(y) * 0.95), look: p.setY(p.y + 0.06), fov: 32 }, 0.01); await sim(0.6); }`,
  },
  {
    name: "lulu-ground",
    place: "borgata",
    js: `g.rig.play(null, 0.01); g.stand(66); await sim(0.3); key("foot"); await sim(2.4); { const r = g.rider, V = g.rig.camera.position; r.lead = () => {}; await sim(1.2); const c = r.cat; g.rig.play({ pos: V.clone().set(c.x + 0.75, c.y + 0.42, c.z - 1.1), look: V.clone().set(c.x, c.y + 0.2, c.z), fov: 34 }, 0.01); await sim(0.1); }`,
  },
  {
    name: "lulu-walk",
    place: "borgata",
    js: `{ const r = g.rider, V = g.rig.camera.position; r.cat.sit = 0; r.cat.pace = 0.7; r.cat.yaw = 1.2; await sim(0.9); const c = r.cat; g.rig.play({ pos: V.clone().set(c.x + 1.1, c.y + 0.35, c.z - 1.4), look: V.clone().set(c.x, c.y + 0.16, c.z), fov: 30 }, 0.01); await sim(0.1); }`,
  },
  {
    name: "hands",
    place: "borgata",
    fresh: true,
    js: `g.stand(66); await sim(1.2); { const s = g.rider.body.root.getObjectByName("socket_grip_r"), V = g.rig.camera.position; s.updateWorldMatrix(true, false); const p = V.clone().setFromMatrixPosition(s.matrixWorld), b = g.rider.bike, y = b.yaw + Math.PI + 0.7; g.rig.play({ pos: V.clone().set(p.x + Math.sin(y) * 0.8, p.y + 0.32, p.z + Math.cos(y) * 0.8), look: p, fov: 34 }, 0.01); await sim(0.1); }`,
  },
  { name: "stop", place: "borgata", fresh: true, js: `g.stand(66); await sim(1.2); ${around(3.1, -0.75, 1.0, 0.7, 42)}` },
  ...[0.45, 0.6, 0.6, 0.5].map((t, i) => ({
    name: `off-${i + 1}`,
    place: "borgata",
    ...(i ? {} : { fresh: true }),
    js: `${i ? "" : `g.stand(66); await sim(0.8); ${around(4.2, 0.55, 1.5, 0.8, 42)} key("foot");`} await sim(${t});`,
  })),
  {
    name: "walk",
    place: "borgata",
    js: `g.rig.play(null, 0.01); g.step = ((s) => function (dt) { if (this.rider.mode === "walk" && !this.rider.busy) this.rider.walk(dt, Math.sin(this.rider.bike.yaw), Math.cos(this.rider.bike.yaw), false, this.journey.world); s.call(this, dt); })(g.step); await sim(1.6); g.rig.yawOff = 0.9; await sim(0.05);`,
  },
  { name: "home-far", place: "borgata", fresh: true, js: `${there("garage")} g.stand(62); await sim(1.4);` },
  {
    name: "home-near",
    place: "borgata",
    js: `g.stand(g.playing[0].spots[0].s - g.journey.place.open[0] - 3); g.rig.yawOff = 0.7; await sim(1.6); g.rig.yawOff = 0.7; await sim(0.05);`,
  },
  {
    name: "home-door",
    place: "borgata",
    js: `g.stand(g.playing[0].spots[0].s - g.journey.place.open[0]); await sim(0.5); key("act"); await sim(2.1);`,
  },
  { name: "home-run", place: "borgata", js: `await sim(0.65);` },
  { name: "home-bench", place: "borgata", js: `await sim(3.4);` },
  { name: "home-fly", place: "borgata", js: `key("act"); await sim(1.1); key("act"); await sim(0.42);` },
  { name: "home-most", place: "borgata", js: `for (let i = 0; i < 3; i++) { key("act"); await sim(0.95); } key("act"); await sim(0.36);` },
  { name: "home-works", place: "borgata", js: `await sim(6);` },
  { name: "home-back", place: "borgata", js: `await sim(3.6);` },
  {
    name: "piano-far",
    place: "borgata",
    fresh: true,
    js: `for (const p of g.playing) for (const s of p.spots) if (s.id !== "piano") s.done = true; ${go(196)} await sim(2.2);`,
  },
  { name: "piano-stop", place: "borgata", js: `for (let i = 0; i < 40 && g.scene !== "piano"; i++) await sim(0.25); await sim(0.6);` },
  { name: "piano-down", place: "borgata", js: `await sim(1.0);` },
  { name: "piano-first", place: "borgata", js: `await sim(1.35);` },
  { name: "piano-mid", place: "borgata", js: `await sim(1.6);` },
  { name: "piano-last", place: "borgata", js: `await sim(2.1);` },
  { name: "piano-sit", place: "borgata", js: `await sim(1.6);` },
  { name: "piano-back", place: "borgata", js: `await sim(1.9);` },
  {
    name: "piano-over",
    place: "borgata",
    js: `for (let i = 0; i < 40 && g.ride.s - g.journey.place.route.project(g.journey.place.plan.markers.piano.x, g.journey.place.plan.markers.piano.z).s < -0.4; i++) await sim(0.1);`,
  },
  {
    name: "piano-foot",
    place: "borgata",
    js: `const m = g.journey.place.plan.markers.piano, b = g.rider.bike; b.place(m.x + 2.4, m.z - 3, m.yaw, g.journey.place.ground); await sim(0.4); key("foot"); await sim(0.2); g.rider.x = m.x + 1; g.rider.z = m.z - 0.4; await sim(1.4);`,
  },
  {
    name: "tweet",
    place: "borgata",
    fresh: true,
    js: `while (!g.playing.some((p) => p.spots.some((q) => q.id === "tweet" && q.r))) await new Promise((r) => setTimeout(r, 80)); const m = g.journey.place.plan.markers.tweet; g.stand(g.journey.place.route.project(m.x, m.z).s - g.journey.place.open[0] - 4); await sim(0.6);`,
  },
  {
    name: "tweet-ride",
    place: "borgata",
    js: `const m = g.journey.place.plan.markers.tweet; g.stand(g.journey.place.route.project(m.x, m.z).s - g.journey.place.open[0]); await sim(0.4); key("act"); await sim(2.4); g.auto = true; await sim(4);`,
  },
  {
    name: "mural-1",
    place: "sanlorenzo",
    js: `for (const p of g.playing) for (const s of p.spots) s.done = true; ${go(62)} await sim(3.2); g.rig.yawOff = -0.75; await sim(0.05);`,
  },
  { name: "mural-2", place: "sanlorenzo", js: `g.rig.yawOff = 0; ${go(110)} await sim(3); g.rig.yawOff = -0.5; await sim(0.05);` },
  { name: "storm-1", place: "sanlorenzo", js: `g.rig.yawOff = 0; ${go(176)} await sim(4);` },
  { name: "storm-2", place: "sanlorenzo", js: `await sim(3.4);` },
  {
    name: "panda",
    place: "sanlorenzo",
    js: `const m = g.journey.place.plan.markers.panda; g.auto = false; g.stand(g.journey.place.route.project(m.x, m.z).s - g.journey.place.open[0] - 3); await sim(4); g.rig.yawOff = 0.45; await sim(0.05);`,
  },
  {
    name: "panda-sold",
    place: "sanlorenzo",
    js: `g.rider.bike.place(3.4, 40, 0, g.journey.place.ground); await sim(0.4); key("act"); await sim(0.2); await new Promise((r) => setTimeout(r, 1500)); await sim(2);`,
  },
  {
    name: "office-street",
    place: "martes",
    fresh: true,
    js: `${there("office")} g.stand(96); g.rig.yawOff = -0.5; await sim(1); g.rig.yawOff = -0.5; await sim(0.05);`,
  },
  // what you see when the line about the window comes out, without having touched anything
  {
    name: "office-line",
    place: "martes",
    fresh: true,
    js: `${there("office")} g.stand(g.playing[0].spots[0].s - g.journey.place.open[0]); await sim(3.2);`,
  },
  {
    name: "office-window",
    place: "martes",
    js: `g.stand(g.playing[0].spots[0].s - g.journey.place.open[0]); await sim(0.5); key("act"); await sim(2.9);`,
  },
  { name: "office-aim", place: "martes", js: asked },
  {
    name: "office-hold",
    place: "martes",
    js: `g.input.pointer.down = true; await sim(0.82);` /* the picture itself takes a quarter of a second, and the hand goes on winding up */,
  },
  { name: "office-fly", place: "martes", js: `g.input.pointer.down = false; await sim(0.36);` },
  { name: "office-net", place: "martes", js: `await sim(0.12);` },
  { name: "office-lamps", place: "martes", js: `await sim(3.2);` },
  { name: "office-out", place: "martes", js: `await sim(4.4);` },
  {
    name: "hoop-three",
    place: "martes",
    fresh: true,
    js: `${there("office")} g.stand(g.playing[0].spots[0].s - g.journey.place.open[0]); await sim(0.5); key("act"); ${asked} for (let i = 0; i < 3; i++) { g.input.pointer.down = true; await sim(1.06); g.input.pointer.down = false; await sim(i < 2 ? 2.9 : 2.75); }`,
  },
  { name: "street-martes", place: "martes", js: `${go(60)} await sim(2);` },
  { name: "street-minerva", place: "minerva", js: `${go(20)} await sim(2);` },
  { name: "minerva-square", place: "minerva", js: `g.stand(72); await sim(6);` },
  {
    name: "minerva-chin",
    place: "minerva",
    js: `{ const V = g.rig.camera.position; g.rig.play({ pos: V.clone().set(-9, 0.9, 91.8), look: V.clone().set(0.4, 1.9, 100), fov: 34 }, 0.01); await sim(0.2); }`,
  },
  {
    name: "minerva-hand",
    place: "minerva",
    js: `{ const V = g.rig.camera.position; g.rig.play({ pos: V.clone().set(-10.5, 1.1, 92.2), look: V.clone().set(-5.4, 2.1, 99.5), fov: 36 }, 0.01); await sim(0.2); }`,
  },
  {
    name: "minerva-cat",
    place: "minerva",
    js: `{ for (let i = 0; i < 40 && !(g.playing.flatMap((p) => p.spots).find((o) => o.id === "ginger")?.x < 1e5); i++) await new Promise((r) => setTimeout(r, 250)); const o = g.playing.flatMap((p) => p.spots).find((o) => o.id === "ginger"); g.rig.play(null, 0.01); g.stand(o.s - (g.journey.place?.open[0] ?? 0)); await sim(3); }`,
  },
  { name: "minerva-side", place: "minerva", js: `void g.perform(g.playing[0].spots[0]); await sim(9);` },
  {
    name: "martes-cat",
    place: "martes",
    js: `{ for (let i = 0; i < 40 && !(g.playing.flatMap((p) => p.spots).find((o) => o.id === "ginger")?.x < 1e5); i++) await new Promise((r) => setTimeout(r, 250)); const o = g.playing.flatMap((p) => p.spots).find((o) => o.id === "ginger"); g.rig.play(null, 0.01); g.stand(o.s - (g.journey.place?.open[0] ?? 0)); await sim(3); }`,
  },
  {
    name: "minerva-ask",
    place: "minerva",
    js: `g.rig.play(null, 0.01); g.stand(74); await sim(1); void g.perform(g.playing[0].spots[0]); await sim(9);`,
  },
  {
    name: "minerva-visit",
    place: "minerva",
    js: `for (let i = 0; i < 80 && !g.playing[0].compass?.(); i++) await sim(0.25); await sim(4.4);`,
  },
  { name: "minerva-dive", place: "minerva", js: `${ask(/Minerva/)} await sim(1.7);` },
  { name: "minerva-answer", place: "minerva", js: `await sim(4);` },
  { name: "minerva-three", place: "minerva", js: `${ask(/built/)} await sim(8.6);` },
  { name: "minerva-nothing", place: "minerva", js: `${ask(/best/)} await sim(1.6);` },
  {
    name: "minerva-idle",
    place: "minerva",
    js: `for (let i = 0; i < 120 && !g.journey.place.root.children.some((c) => c.userData.pick?.fact.title === "Ask her"); i++) await sim(0.25); await sim(3.6);`,
  },
  { name: "minerva-leave", place: "minerva", js: `document.querySelector("#ask .leave").click(); await sim(4);` },
  { name: "colosseum-first", place: "colosseo", fresh: true, js: `${go(1)} await sim(2.2);` },
  { name: "colosseum-terrace-1", place: "colosseo", js: `await sim(3);` },
  { name: "colosseum-terrace-2", place: "colosseo", js: `await sim(4);` },
  { name: "colosseum-down", place: "colosseo", js: `${go("g.playing[0].spots[0].s - g.journey.place.open[0] - 78")} await sim(2.5);` },
  { name: "colosseum-in", place: "colosseo", js: `await sim(5);` },
  { name: "colosseum-race", place: "colosseo", js: `await sim(2.5);` },
  { name: "colosseum-name", place: "colosseo", js: `await sim(4);` },
  { name: "colosseum-side", place: "colosseo", js: `g.rig.yawOff = 0.75; await sim(0.05); g.rig.yawOff = 0.75; await sim(0.05);` },
  { name: "colosseum-mid", place: "colosseo", js: `g.rig.yawOff = 0; await sim(12);` },
  { name: "colosseum-late", place: "colosseo", js: `await sim(14);` },
  { name: "colosseum-up", place: "colosseo", js: `${go("g.playing[0].spots.at(-1).s - g.journey.place.open[0] - 95")} await sim(4);` },
  {
    name: "colosseum-terrace",
    place: "colosseo",
    js: `g.auto = false; g.stand(g.playing[0].spots.at(-1).s - g.journey.place.open[0] - 14); await sim(1.5);`,
  },
  {
    name: "colosseum-sit",
    place: "colosseo",
    js: `await g.rider.cast.lounge?.(); g.stand(g.playing[0].spots.at(-1).s - g.journey.place.open[0]); await sim(0.6); key("act"); await sim(5.4);`,
  },
  { name: "crown", place: "colosseo", js: `${bone(his("head"), 0.85, 0.35, 0.35, 30, 0.1)}` },
  { name: "crown-side", place: "colosseo", js: `${bone(his("head"), 0.85, 1.4, 0.3, 30, 0.1)}` },
  { name: "crown-off", place: "colosseo", js: `g.rig.play(null, 0.01); await sim(0.1);` },
  { name: "colosseum-pet", place: "colosseo", js: `await sim(7);` },
  // the cat in the bag, as whoever follows sees her and from both sides, looking back and looking away; the wall from close by; the man who stands and looks
  { name: "wall-hand", place: "colosseo", js: bone(his("hand_r"), 0.75, 0.15, 0.25, 32) },
  { name: "wall-hand-off", place: "colosseo", js: bone(his("hand_r"), 0.75, 1.3, 0.3, 32) },
  { name: "wall-cuff", place: "colosseo", js: bone(his("hand_l"), 0.7, 0.5, 0.35, 30) },
  {
    name: "wall-cats",
    place: "colosseo",
    js: `{ const r = g.rider, V = g.rig.camera.position, c = r.cat, w = r.subject().yaw + Math.PI; g.rig.play({ pos: V.clone().set(c.x + Math.sin(w) * 1.7, c.y + 0.35, c.z + Math.cos(w) * 1.7), look: V.clone().set(c.x + 0.12, c.y + 0.12, c.z), fov: 30 }, 0.01); await sim(0.1); }`,
  },
  ...[
    ["back", 0, 0],
    ["left", -0.75, 0],
    ["right", 0.75, 0],
    ["away", 0, 1],
    ["away-left", -0.75, 1],
    ["away-right", 0.75, 1],
  ].map(([n, a, away], i) => ({
    name: `bag-${n}`,
    place: "martes",
    ...(i ? {} : { fresh: true }),
    js: `${i ? "" : "g.stand(118); await sim(1.6); "}{ const r = g.rider, c = r.cast.lulu, V = g.rig.camera.position, b = r.bike, y = b.yaw + Math.PI + ${a}; if (${away} && !r.turned) { r.turned = true; r.gaze = V.clone().set(b.x + Math.sin(b.yaw + 0.9) * 30, 3, b.z + Math.cos(b.yaw + 0.9) * 30); await sim(1.2); } c.updateWorldMatrix(true, true); const p = V.clone().setFromMatrixPosition(c.matrixWorld); g.rig.play({ pos: V.clone().set(p.x + Math.sin(y) * 1.5, p.y + 0.25, p.z + Math.cos(y) * 1.5), look: p.setY(p.y - 0.02), fov: 30 }, 0.01); await sim(0.6); }`,
  })),
  {
    name: "tun-mouth",
    place: "borgata",
    fresh: true,
    js: `for (const p of g.playing) for (const s of p.spots) s.done = true; const o = g.journey.place.open; ${go("g.journey.place.open[1] - g.journey.place.open[0] - 34")} await sim(1.2);`,
  },
  { name: "tun-in", place: "borgata", js: `await sim(3.6);` },
  { name: "tun-look-back", place: "borgata", js: `g.rig.yawOff = 2.9; await sim(0.05);` },
  { name: "tun-deep", place: "borgata", js: `g.rig.yawOff = 0; await sim(6.5);` },
  { name: "tun-side", place: "borgata", js: `g.rig.yawOff = 1.2; await sim(0.6);` },
  {
    name: "tun-out",
    place: "borgata",
    js: `g.rig.yawOff = 0; for (let i = 0; i < 90 && (g.journey.passage || g.journey.place.name === "borgata"); i++) { await sim(0.4); await new Promise((r) => setTimeout(r, 60)); } await sim(3.4);`,
  },
  { name: "tun-exit", place: "borgata", js: `await sim(2.2);` },
];
