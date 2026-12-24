// Moments worth a picture. `js` runs in the page with g (the game), sim(seconds) and key(name).
const go = (s) => `g.stand(${s}); g.auto = true; g.rider.bike.engineOn = true;`;
export const SCENES = [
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
