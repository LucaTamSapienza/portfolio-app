// The Colosseum at night, switched on by whoever rides past. Old lamps strike one after the other and run ahead along the
// arches; over eight of them a projector throws the name of something I made, and takes a moment to focus.
import { CanvasTexture, SRGBColorSpace } from "three/webgpu";
import type { Game, Play, PlayMaker, Spot } from "../game.ts";
import { clamp, damp, smooth, wrap } from "../core/math.ts";
import { WORK } from "../words.ts";
import { BAND, PLAN, bayNear, ring } from "../world/colosseum.ts";
import type { Place } from "../world/place.ts";
import { upright, view, wrapText } from "./kit.ts";

const n = PLAN.bays, SERIF = "Palatino, 'Palatino Linotype', 'Book Antiqua', 'Noto Serif', Georgia, serif";
const wrapBay = (i: number) => ((Math.round(i) % n) + n) % n, apart = (a: number, b: number) => { const d = (((a - b) % n) + n) % n; return d > n / 2 ? d - n : d; };

/** Cut as the Romans did: capitals, and a dot where we would leave a space. `width` is in bays. */
function inscription(title: string, line = "", width = 0) {
  const c = document.createElement("canvas"), x = c.getContext("2d")!, name = title.toUpperCase().replace(/[-_ ]+/g, "\u2009\u00b7\u2009"), H = line ? 512 : 256; width ||= clamp(1.6 + name.length * 0.07, 2.5, 3.1); c.height = H; c.width = Math.min(4096, Math.round((H * width * ring().W) / (BAND.to - BAND.from) / 4) * 4);
  x.textAlign = "center"; x.fillStyle = "#ffe8c6"; const mid = c.width / 2, room = c.width * 0.95, set = (weight: number, size: number) => { x.font = `${weight} ${size}px ${SERIF}`; }, wide = (s: string) => x.measureText(s).width;
  let big = line ? 290 : 250; set(700, big); big *= Math.min(1, room / wide(name)); set(700, big); const cap = big * 0.7;
  if (!line) x.fillText(name, mid, (H + cap) / 2);
  else {
    // two lines as long as each other; the letters take whatever room the name leaves them
    set(500, 100); const half = wide(line) / 2; let rows = [line]; if (half * 2 > room) for (let w = half; rows.length !== 2 || w === half; w += 12) { rows = wrapText(x, line, w); if (rows.length <= 2) break; }
    const size = Math.min(100 * Math.min(1, room / Math.max(...rows.map(wide))), (H - cap - 92) / (rows.length * 1.16)); set(500, size); const tall = cap + 46 + rows.length * size * 1.16, top = (H - tall) / 2;
    set(700, big); x.fillText(name, mid, top + cap); set(500, size); rows.forEach((r, i) => x.fillText(r, mid, top + cap + 46 + size * (0.84 + i * 1.16)));
  }
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 8; return { t, width };
}
/** A sodium lamp: it stutters, gives up, then warms from ember to gold in a couple of seconds. */
const strike = (t: number, luck: number) => { if (t <= 0) return 0; const a = 0.06 + luck * 0.1, b = a + 0.1 + luck * 0.12, c = b + 0.06; if (t < a) return 0.5; if (t < b) return 0.03; if (t < c) return 0.3; const k = Math.min(1, (t - c) / 2.4); return 0.14 + 0.86 * k * k * (3 - 2 * k); };

/** Height of the wall on the terrace, and of the one his clips were made for. */
const WALL = 0.75, SEAT = 0.48;

export const arches: PlayMaker = (g: Game, place: Place): Play => {
  const C = place.colosseum, oval = place.plan.colosseum!, luck = Float32Array.from({ length: n * 3 }, (_, i) => Math.abs(Math.sin(i * 91.7) * 43758.5) % 1);
  const works = WORK.map((w, k) => {
    const t = ((place.plan.zones.arches as { projects: number[] }).projects[k] * Math.PI) / 180, b = bayNear(oval.a * Math.cos(t), oval.b * Math.sin(t)), s = place.route.project(b.x + b.nx * 15, b.z + b.nz * 15).s - 11, q = place.route.at(s); // the name is read while it is still ahead
    return { w, b, q, s, sheet: C ? inscription(w.name, w.line) : null, on: 0, shown: false, seen: false };
  });
  /** Seconds since each lamp was switched on: storeys follow one another. */
  const since = new Float32Array(n * 3).fill(-1); let lo = 0, hi = -1, all = false, inYard = 0, onTerrace = 0, told = false, rest = -1;
  const light = (i: number) => { const b = wrapBay(i); if (since[b] >= 0) return; for (let f = 0; f < 3; f++) since[f * n + b] = 0; if (Math.abs(i - (lo + hi) / 2) < 40) g.sound.hit("switch", 0.16); };
  const spots: Spot[] = works.map((k) => ({ id: `work-${k.w.id}`, x: k.q.x, z: k.q.z, r: 9.5, s: k.s, label: `Open ${k.w.name}`, quiet: true, link: k.w.url, act: () => {} }));
  // who made all this, written the way emperors did
  const signed = C ? inscription("LVCA TAM FECIT", "", 9) : null; let sign = 0;
  const m = place.plan.markers.muretto, edge = (() => { const w = place.plan.walls.find((q) => q.id === "muretto")?.pts ?? [[0, 159.6], [1, 159.6]]; for (let i = 0; i + 1 < w.length; i++) { const [a, b] = [w[i], w[i + 1]]; if ((a[0] - m.x) * (b[0] - m.x) <= 0) return a[1] + ((b[1] - a[1]) * (m.x - a[0])) / (b[0] - a[0] || 1); } return w[0][1]; })(), sit: Spot = {
    id: "muretto", x: m.x, z: m.z + 3, r: 9, s: place.route.length - 90, label: "Sit down", act: async () => {
      const r = g.rider, y = place.ground.height(m.x, m.z), top = y + WALL, tall = upright(), aside = tall ? 0.3 : 1.15, from = m.x - aside; all = true; g.rig.play(view([m.x + 2.4, y + 2.1, m.z + 7], [m.x * 0.6, y + 6, 90], 50), 2.6);
      await g.clock.wait(r.dismount(g.journey.world) + 0.5); await g.fade(true, 0.4);
      Object.assign(r, { doing: "sit_wall", x: m.x, z: edge, y: top - SEAT, yaw: Math.PI, pace: 0 }); Object.assign(r.cat, { x: m.x + 0.37, z: edge - 0.02, y: top, yaw: Math.PI + 0.12, pace: 0, sit: 1 }); rest = 0;
      g.rig.play(view([from + 0.3, y + 1.5, edge + 2.7], [from * 0.55, y + 3.6, 70], 40), 0.01); await g.clock.wait(0.5); await g.fade(false, 0.9); g.rig.play(tall ? view([from, y + 1.9, edge + 4.9], [from * 0.3, y + 14, 60], 50) : view([from, y + 1.72, edge + 4.4], [from * 0.45, y + 6.6, 60], 47), tall ? 5 : 11); await g.clock.wait(2.4); g.hud.end(true); g.hud.say("That's my day. Come say hi."); g.hud.hint(g.input.touch ? "" : "E", "One more ride"); await g.clock.wait(1.2); await new Promise<void>((d) => { const a = g.input.on("act", go), t = g.input.on("tap", go); g.hud.onAct = go; function go() { a(); t(); d(); } }); g.hud.end(false); g.hud.hint(null); g.rewire(); await g.fade(true, 0.35); rest = -1; r.mount(); g.rig.play(null, 0.01); g.rig.snap(r.subject()); await g.fade(false, 0.5);
    },
  };
  sit.s = place.route.project(m.x, m.z + 4, place.open[1] - 60, 60).s; spots.push(sit);

  const lamps = (dt: number, here: number) => {
    if (inYard > 0.5) {
      // the light starts where you come in, then runs ahead faster than you do
      if (hi < lo) { lo = hi = here; light(here); } const pace = dt * 3.1, from = Math.floor(lo), to = Math.ceil(hi), at = lo + apart(here, lo);
      if (hi - lo < n - 1) { lo = Math.max(Math.min(lo, at - 9), lo - pace); hi = Math.min(Math.max(hi, at + 9), hi + pace); for (let i = Math.floor(lo); i < from; i++) light(i); for (let i = to + 1; i <= Math.ceil(hi); i++) light(i); }
    }
    if (all && hi >= lo && hi - lo < n - 1) { const from = Math.floor(lo), to = Math.ceil(hi); lo -= dt * 7; hi += dt * 7; for (let i = Math.floor(lo); i < from; i++) light(i); for (let i = to + 1; i <= Math.ceil(hi); i++) light(i); } else if (all && hi < lo) { lo = hi = 20; light(20); }
    if (!C) return;
    for (let f = 0; f < 3; f++) for (let i = 0; i < n; i++) { const j = f * n + i; if (since[j] >= 0) since[j] += dt; C.level(i, f, since[j] < 0 ? 0 : strike(since[j] - f * 0.85 - luck[j] * 0.35, luck[j])); }
    for (const k of works) if (since[k.b.i] < 0) C.level(k.b.i, 0, 0.09);
  };
  const names = (dt: number, x: number, z: number, here: number, way: number) => { works.forEach((k, i) => {
    const ahead = apart(k.b.i, here) * way, d = Math.hypot(k.q.x - x, k.q.z - z), lit = since[k.b.i] > 1.1, want = lit && inYard > 0.3 && ahead > -1.4 && ahead < 4.7; k.on = clamp(k.on + (want ? dt / 1.1 : -dt / 0.7), 0, 1);
    if (want && !k.shown) { k.shown = true; g.sound.note([57, 60, 64, 67, 69, 72, 76, 81][i], 0.42); } if (!k.seen && k.on > 0.6 && d < 24) { k.seen = true; if (works.every((q) => q.seen) && !told) { told = all = true; g.hud.say("That's the lot, for now."); } }
  });
    // two projectors for eight names: each serves whoever is nearest among its own. The last night belongs to the signature
    sign = clamp(sign + (rest > 3.2 ? dt / 2.2 : -dt), 0, 1); if (C && signed && sign > 0) { C.projector.set(0, signed.t, 20, signed.width, 0); C.projector.value(0, 1.5 * smooth(0, 1, sign), 6 * (1 - smooth(0, 1, sign)) ** 2); C.projector.value(1, 0); }
    else if (C) for (const slot of [0, 1] as const) { const k = works.reduce((a, q, i) => (i % 2 === slot && q.on > a.on ? q : a), works[slot]), focus = smooth(0, 1, k.on); if (k.on > 0) C.projector.set(slot, k.sheet!.t, k.b.i, k.sheet!.width, 0); C.projector.value(slot, 1.7 * focus * (k.on < 1 ? 0.85 + 0.15 * Math.sin(k.on * 61) : 1), 6.5 * (1 - focus) ** 2); }
  };
  return {
    spots, compass: () => { const k = works.find((w) => !w.seen); return k && g.ride.s > works[0].s - 160 ? { x: k.b.x, y: 5, z: k.b.z } : null; },
    update(dt) {
      const r = g.rider, b = r.bike, x = r.mode === "ride" ? b.x : r.x, z = r.mode === "ride" ? b.z : r.z, bay = bayNear(x, z), out = (x - bay.x) * bay.nx + (z - bay.z) * bay.nz, close = z > -8 && out < 26 ? 1 : 0; inYard = damp(inYard, close, 1.4, dt);
      const yaw = r.mode === "ride" ? b.yaw : r.yaw, left = -(Math.cos(yaw) * bay.nx - Math.sin(yaw) * bay.nz), way = Math.sin(wrap(yaw - bay.yaw)) > 0 ? -1 : 1; // bays are counted the other way round from the ride
      lamps(dt, bay.i); names(dt, x, z, bay.i, way);
      // the eye leaves the road to the scooter and goes along the wall
      const look = g.scene || r.mode !== "ride" ? 0 : 1, calm = g.auto ? 1 : 0.6, aside = clamp(wrap(Math.atan2(-x, -z) - yaw), -1.6, 1.6); onTerrace = damp(onTerrace, z > 145 && g.journey.open > 0.9 ? 1 : 0, 1.4, dt);
      // upright there is room for one name at a time, so the eye goes to the one that is lit
      const tall = smooth(1.25, 0.55, g.rig.camera.aspect), lit = works.reduce((a, q) => (q.on > a.on ? q : a)), there = clamp(wrap(Math.atan2(lit.b.x - x, lit.b.z - z) - yaw), -1.35, 1.35), along = 0.66 * left + (there - 0.66 * left) * tall * smooth(0, 0.6, lit.on);
      Object.assign(g.rig.bias, { yaw: look * (along * inYard + aside * (0.62 + 0.3 * tall) * calm * onTerrace), up: 0.27 * inYard + 0.1 * onTerrace * look, dist: 1 + (0.3 + 0.2 * tall) * look * inYard, fov: look * ((6 + 7 * tall) * inYard + 6 * onTerrace) }); g.hands.stroll = inYard > 0.4 ? 7 : Infinity; g.pilot.cruise = inYard > 0.4 ? 5.4 : onTerrace > 0.4 ? 7.5 : 11.5;
      // on the wall he looks, and now and then strokes her
      if (rest >= 0) { rest += dt; const k = rest % 15; r.doing = k > 5 && k < 10.5 ? "pet" : "sit_wall"; }
    },
    dispose() { Object.assign(g.rig.bias, { yaw: 0, up: 0, dist: 1, fov: 0 }); g.pilot.cruise = 11.5; g.hands.stroll = Infinity; works.forEach((k) => k.sheet?.t.dispose()); signed?.t.dispose(); },
  };
};
