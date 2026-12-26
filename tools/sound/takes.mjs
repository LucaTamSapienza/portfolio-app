// What gets recorded. The five minutes for Luca, and the short ones that are held next to a real recording.
const still = "if (t > 0.5) { b.engineOn = false; } return { throttle: 0, steer: 0, brake: false };";
export const TAKES = {
  borgata: { place: "borgata", from: 0, secs: 60, stop: [[92, 30]] },
  sanlorenzo: { place: "sanlorenzo", from: 86, secs: 60, stop: [[112, 20]] },
  martes: { place: "martes", from: 40, secs: 60, stop: [[104, 30]] },
  minerva: { place: "minerva", from: 14, secs: 60, stop: [[76, 48]] },
  colosseo: { place: "colosseo", from: 90, secs: 60, stop: [[190, 38]] },
  // engine alone: idle, full throttle, cruise, let go, brake, off
  engine: {
    place: "borgata",
    secs: 24,
    only: "engine",
    script:
      "b.engineOn = t > 0.4 && t < 21; const k = t < 5 ? 0 : t < 11 ? 1 : t < 14 ? 0.35 : t < 18 ? 0 : t < 20 ? -0.6 : 0; return { throttle: k, steer: 0, brake: false };",
  },
  stones: {
    place: "borgata",
    secs: 14,
    only: "engine",
    script:
      "env.map.ground.surface = () => (t < 7 ? 'asphalt' : 'sampietrini'); b.engineOn = t > 0.3 && t < 11; b.rpm = t > 11 ? 0 : b.rpm; return { throttle: t < 2 ? 0 : t < 11 ? 0.35 : 0, steer: 0, brake: false };",
  },
  tunnel: {
    place: "borgata",
    secs: 16,
    only: "engine",
    script:
      "env.open = t < 5 ? 1 : t < 7 ? 1 - (t - 5) / 2 : t < 13 ? 0 : 1; b.engineOn = t > 0.2; return { throttle: t < 1.5 ? 0 : t < 5 ? 1 : t < 9 ? 0.4 : t < 11 ? 0 : 0.8, steer: 0, brake: false };",
  },
  dawn: { place: "borgata", from: 60, secs: 60, only: "air", script: still },
  bar: { place: "sanlorenzo", from: 40, secs: 60, only: "air", script: still },
  storm: {
    place: "sanlorenzo",
    from: 215,
    secs: 60,
    only: "air",
    script: `env.rain = Math.min(1, Math.max(0, (t - 8) / 22)); b.wet = env.rain; ${still}`,
  },
  // three lightnings: on top of you, across the quarter, far away. Chance has to stay quiet in between
  bolts: {
    place: "sanlorenzo",
    from: 215,
    secs: 48,
    only: "air",
    script: `env.rain = 1; b.wet = 1; if (t > 4) once("a", () => g.thunder(0.3)); if (t > 14) once("b", () => g.thunder(1.4)); if (t > 24) once("c", () => g.thunder(4)); ${still}`,
  },
  dusk: { place: "martes", from: 90, secs: 60, only: "air", script: still },
  pool: { place: "minerva", from: 70, secs: 60, only: "air", script: `if (t > 20) once("books", () => g.books()); ${still}` },
  night: { place: "colosseo", from: 200, secs: 60, only: "air", script: still },
  // every gesture, one second and a half apart
  hands: {
    place: "borgata",
    secs: 60,
    only: "engine",
    script: `const L = ["part:board","part:cooler","part:memory","part:disk","part:graphics","part:power","hit:switch","","","","","hit:shake","hit:spray","hit:spray","hit:brush","hit:ball","hit:ball","hit:rim","hit:net","hit:sheet","hit:book","hit:paper","hit:visor","hit:helmet","hit:stand","hit:thud","hit:crash","bell:0.5","bell:0.3","horn:1"]; const i = Math.floor(t / 1.5); if (L[i]) once("h" + i, () => { const [f, a] = L[i].split(":"); f === "bell" ? g.bell(+a) : f === "horn" ? g.horn() : g[f](a, 0.9); });
    if (t > 45) { w.mode = "walk"; const n = Math.floor((t - 45) / 3.6); w.pace = t < 58 ? 1.5 : 0; w.step += w.pace * dt; b.surface = "asphalt"; env.map.ground.surface = () => ["asphalt", "sampietrini", "travertine", "grass"][Math.min(3, n)]; } ${still}`,
  },
  piano: {
    place: "borgata",
    secs: 36,
    only: "engine",
    script: `[60,62,64,65,67,69,71,72,74,76].forEach((n, i) => { if (t > 0.5 + i * 0.13) once("p" + i, () => g.note(n, 0.55)); }); if (t > 5) once("fin", () => g.finale()); ${still}`,
  },
};
