// Night. You come out on the terrace above, see it whole, then ride down and along the arches.
import { Place } from "../lib.mjs";
const p = new Place("colosseo");
p.sky({ hdri: "st_peters_square_night", sunToward: [0.4, 0.6], sunElevation: -20, time: "night" });
const A = 94, B = 78;
const E = (deg, off = 0) => { const t = (deg * Math.PI) / 180; const c = Math.cos(t), s = Math.sin(t); const n = Math.hypot(c / A, s / B); return [A * c + (off * c) / A / n, B * s + (off * s) / B / n]; };
const ring = (from, to, off, y, step = 10) => { const out = []; for (let d = from; from < to ? d <= to : d >= to; d += from < to ? step : -step) out.push([...E(d, off), y]); return out; };

p.road("anello", { width: 9, surface: "sampietrini", walkL: 0, walkR: 0, pts: ring(168, 12, 15, 0) });
p.road("salita_o", { width: 6.4, surface: "sampietrini", walkL: 1.6, pts: [[-44, 163, 8.2], [-72, 156, 7.6], [-101, 137, 5.6], [-119, 106, 3], [-120, 70, 0.9], [-113, 40, 0.1], [...E(162, 15), 0]] });
p.road("salita_e", { width: 6.4, surface: "sampietrini", walkR: 1.6, pts: [[...E(18, 15), 0], [116, 42, 0.1], [124, 72, 0.9], [121, 108, 3], [103, 138, 5.6], [76, 156, 7.6], [46, 163, 8.2]] });
p.road("terrazza", { width: 7.5, surface: "sampietrini", walkL: 0, walkR: 3.2, pts: [[46, 163, 8.2], [0, 166, 8.4], [-44, 163, 8.2]] });
p.road("arrivo", { width: 7, surface: "asphalt", walkL: 1.5, walkR: 1.5, pts: [[30, 240, 9], [30, 206, 9], [27, 186, 8.7], [18, 172, 8.45], [2, 166, 8.4]] });
p.road("uscita", { width: 7, surface: "asphalt", walkL: 1.5, walkR: 1.5, pts: [[-2, 166, 8.4], [-20, 172, 8.45], [-29, 186, 8.7], [-32, 206, 9], [-32, 240, 9]] });
p.square("plaza", "sampietrini", [...ring(172, 8, 9, 0, 6), ...ring(8, 172, 36, 0, 6)].map(([x, z]) => [x, z]), null);
p.height(ring(0, 350, 4, 0)); p.height(ring(0, 350, -14, 0));

// the building itself is a mesh of its own: here it is only something you cannot ride through
const oval = ring(0, 354, 1.2, 0, 6);
oval.forEach((a, i) => p.segment(a, oval[(i + 1) % oval.length]));
p.out.colosseum = { a: A, b: B, arches: 80, height: 48.5, outerFrom: 18, outerTo: 162 };

// terrace edge, looking down at it
p.wall({ id: "muretto", pts: [[52, 156.2], [26, 158.6], [0, 159.6], [-26, 158.6], [-52, 156.2]], h: 0.75, thick: 0.5, style: "travertine" });
p.wall({ road: "salita_o", side: "L", from: 14, to: 122, set: 0.1, h: 0.9, style: "travertine" });
p.wall({ road: "salita_e", side: "L", from: 42, to: 150, set: 0.4, h: 1.0, style: "travertine" });
p.wall({ road: "salita_o", side: "R", from: 6, to: 150, set: 0.4, h: 3, style: "tuff" });
p.wall({ road: "salita_e", side: "R", from: 44, to: 150, set: 0.1, h: 3, style: "tuff" });
p.row("arrivo", "R", 34, [ { w: 14, set: 0.4, floors: 4, color: "ochre" } ], { style: "umbertino", d: 12 });
p.building({ poly: [[21, 236], [21, 196], [13, 184.5], [-15, 184.5], [-23, 196], [-23, 236]], style: "umbertino", floors: 4, color: "salmon", fronts: [0, 1, 2, 3, 4], seed: 9 });
p.wall({ pts: [[36, 240], [36, 200], [52, 170]], h: 4, style: "tuff" }).wall({ pts: [[-38, 240], [-38, 200], [-52, 169]], h: 4, style: "tuff" });

p.line("lamp_roman", "anello", "R", 10, 240, 24, 4, { r: 0.18 });
p.line("lamp_roman", "terrazza", "R", 6, 90, 21, 2.4, { r: 0.18 });
p.line("pine", "salita_o", "R", 20, 120, 17, 5, {}).line("pine", "salita_e", "R", 62, 130, 17, 5, {});
p.line("cypress", "salita_o", "L", 60, 120, 9, 6, {});

p.zone("arches", { projects: [140, 124.5, 109, 93.5, 78, 62.5, 47, 31.5] });
p.marker("muretto", 8.4, 161, Math.PI, { look: [0, 40] }); // halfway between two lamps
p.portal("entry", "arrivo", 30, -1, { to: "minerva", at: "exit" });
p.portal("exit", "uscita", 58, 1, { to: "borgata", at: "spawn" });
p.markerOn("spawn", "arrivo", 36, -1.6);
// along the arches the way keeps its distance: whoever rides has to be able to read what is written up there
p.route(["arrivo", 30, 62], ["terrazza", 44, 88], ["salita_o", 6, 128], ["salita_o", 136, 168, 0.7], ["anello", 18, 236, -5], ["salita_e", 14, 168], ["terrazza", 4, 40], ["uscita", 10, 56]);
export default p;
