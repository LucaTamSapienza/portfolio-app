// Moments worth a picture. `js` runs in the page with g (the game), sim(seconds) and key(name).
const go = (s) => `g.stand(${s}); g.auto = true; g.rider.bike.engineOn = true;`;
/** The scooter from any side: distance, angle from behind (radians, towards the rider's left), height of the eye and of the target. */
const around = (d, a, h, at = 0.75, fov = 30) => `{ const b = g.rider.bike, V = g.rig.camera.position, y = b.yaw + Math.PI + ${a}; g.rig.play({ pos: V.clone().set(b.x + Math.sin(y) * ${d}, b.y + ${h}, b.z + Math.cos(y) * ${d}), look: V.clone().set(b.x, b.y + ${at}, b.z), fov: ${fov} }, 0.01); await sim(0.1); }`;
export const SCENES = [
  { name: "bike-rear", place: "borgata", fresh: true, js: `g.stand(66); await sim(0.4); ${around(3.4, 0, 1.5, 0.8, 42)}` },
  { name: "bike-three", place: "borgata", js: around(3.4, 0.6, 1.35) },
  { name: "bike-side", place: "borgata", js: around(3.4, -1.45, 0.8, 0.6, 40) },
  { name: "bike-front", place: "borgata", js: around(3.4, 2.5, 1.3) },
  { name: "lulu-pack", place: "borgata", fresh: true, js: `g.stand(66); await sim(1.5); { const c = g.rider.cast.lulu, V = g.rig.camera.position; c.updateWorldMatrix(true, true); const p = V.clone().setFromMatrixPosition(c.matrixWorld), b = g.rider.bike, y = b.yaw + Math.PI + 0.25; g.rig.play({ pos: V.clone().set(p.x + Math.sin(y) * 0.95, p.y + 0.22, p.z + Math.cos(y) * 0.95), look: p.setY(p.y + 0.06), fov: 32 }, 0.01); await sim(0.6); }` },
  { name: "lulu-ground", place: "borgata", js: `g.rig.play(null, 0.01); g.stand(66); await sim(0.3); key("foot"); await sim(0.2); { const r = g.rider, V = g.rig.camera.position, w = g.journey.place; Object.assign(r.cat, { x: -0.2, z: 48, yaw: 2.4, pace: 0, sit: 1 }); r.cat.y = w.ground.height(-0.2, 48); r.lead = () => {}; g.rig.play({ pos: V.clone().set(0.55, r.cat.y + 0.42, 46.9), look: V.clone().set(-0.2, r.cat.y + 0.2, 48), fov: 34 }, 0.01); await sim(1.6); }` },
  { name: "lulu-walk", place: "borgata", js: `{ const r = g.rider, V = g.rig.camera.position; r.cat.sit = 0; r.cat.pace = 0.7; r.cat.yaw = 1.2; await sim(0.9); g.rig.play({ pos: V.clone().set(0.9, r.cat.y + 0.35, 46.6), look: V.clone().set(-0.2, r.cat.y + 0.16, 48), fov: 30 }, 0.01); await sim(0.1); }` },
  { name: "home-1", place: "borgata", fresh: true, js: `${go(66)} await sim(2.2);` },
  { name: "home-2", place: "borgata", js: `await sim(1.6);` },
  { name: "home-3", place: "borgata", js: `g.rig.yawOff = 2.6; await sim(0.05);` },
  { name: "dawn", place: "borgata", js: `await sim(1.2);` },
  { name: "piano", place: "borgata", js: `for (const p of g.playing) for (const s of p.spots) s.done = true; ${go(196)} await sim(3.1);` },
  { name: "piano-foot", place: "borgata", js: `const m = g.journey.place.plan.markers.piano, b = g.rider.bike; b.place(m.x + 2.4, m.z - 3, m.yaw, g.journey.place.ground); await sim(0.4); key("foot"); await sim(0.2); g.rider.x = m.x + 1; g.rider.z = m.z - 0.4; await sim(1.4);` },
  { name: "tweet", place: "borgata", fresh: true, js: `const m = g.journey.place.plan.markers.tweet; g.stand(g.journey.place.route.project(m.x, m.z).s - g.journey.place.open[0] - 4); await sim(0.6);` },
  { name: "tweet-ride", place: "borgata", js: `const m = g.journey.place.plan.markers.tweet; g.stand(g.journey.place.route.project(m.x, m.z).s - g.journey.place.open[0]); await sim(0.4); key("act"); await sim(2.4); g.auto = true; await sim(4);` },
  { name: "mural-1", place: "sanlorenzo", js: `for (const p of g.playing) for (const s of p.spots) s.done = true; ${go(62)} await sim(3.2); g.rig.yawOff = -0.75; await sim(0.05);` },
  { name: "mural-2", place: "sanlorenzo", js: `g.rig.yawOff = 0; ${go(110)} await sim(3); g.rig.yawOff = -0.5; await sim(0.05);` },
  { name: "storm-1", place: "sanlorenzo", js: `g.rig.yawOff = 0; ${go(176)} await sim(4);` },
  { name: "storm-2", place: "sanlorenzo", js: `await sim(3.4);` },
  { name: "panda", place: "sanlorenzo", js: `const m = g.journey.place.plan.markers.panda; g.stand(g.journey.place.route.project(m.x, m.z).s - g.journey.place.open[0] - 3); g.rig.yawOff = 0.45; await sim(0.05);` },
  { name: "street-martes", place: "martes", js: `${go(60)} await sim(2);` },
  { name: "street-minerva", place: "minerva", js: `${go(20)} await sim(2);` },
  { name: "colosseum-first", place: "colosseo", js: `${go(24)} await sim(2.5);` },
  { name: "colosseum-arch", place: "colosseo", js: `const w = g.playing[0].spots[2]; g.stand(w.s - g.journey.place.open[0] - 6); g.auto = true; await sim(1.6);` },
  { name: "colosseum-arch-side", place: "colosseo", js: `g.rig.yawOff = 1.1; await sim(0.05);` },
  { name: "tunnel", place: "borgata", fresh: true, js: `for (const p of g.playing) for (const s of p.spots) s.done = true; ${go(330)} await sim(18);` },
];
