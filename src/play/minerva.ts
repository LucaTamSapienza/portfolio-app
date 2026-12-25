// Minerva at the university, at the blue hour. A flock of books turns around the point of her spear. Ask, and the right ones come down
// and open in front of you, each with its source. When there is no source, they all fly off.
import { Matrix4, Quaternion, Vector3 } from "three/webgpu";
import { softAt } from "../actors/lit.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { softly, tintOf, type Soft } from "../core/matter.ts";
import { clamp, damp, lerp, smooth, wrap } from "../core/math.ts";
import { ASK, type Fact } from "../words.ts";
import { asMoving } from "../world/sun.ts";
import { bindings } from "./bindery.ts";
import { Book, Flight, PAGE } from "./book.ts";
import { Flock } from "./flock.ts";
import { TIP, WATER, goddessOf } from "./goddess.ts";
import { find } from "./library.ts";
import { view } from "./kit.ts";

/** What to ask first: the work, the cat, and the one she will not answer. The rest comes after the first answer. */
const FIRST = new Set([1, 3, 4]);
/** Where he stands, where she sits (on the rim, of course), and where we look from. */
const WIDE = { stand: [-0.46, 90.25], rim: [-0.3, 0.47, 91.42], look: [1.95, 2.6, 100] } as const, TALL = { stand: [-0.03, 90.4], rim: [0.86, 0.47, 91.42], look: [0, 0.1, 100] } as const, EYE = [0.62, 1.56, 87.1] as const, FOV = 42, upright = () => innerWidth / innerHeight < 0.9;

export const minerva: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.ask, she = goddessOf(place), X = she?.x ?? 0, Z = she?.z ?? 100, light = place.level ? { info: place.level.info.probes, data: place.level.probes.map.image.data as Uint32Array } : null, phone = g.stage.tier.lod === 1;
  const sky: Soft = light ? softAt(light, X, 6, Z) : softly(); if (light) { tintOf(sky, 3, 0.86, 0.56, 0.31); /* from below the lamps of the square: a cover is red, green or ochre, and has to be seen to be */ sky.y = 3; sky.low = 0; sky.high = 14; }
  const flock = new Flock(phone ? 20 : 28, bindings(), sky); place.root.add(flock.mesh); asMoving(flock.mesh); flock.mesh.layers.disable(2);
  // by the light of the lamps under her chin and of the page itself
  const lamp = softly(); [[0.42, 0.40, 0.42], [0.42, 0.40, 0.42], [0.46, 0.46, 0.54], [0.60, 0.40, 0.22], [0.50, 0.40, 0.30], [0.62, 0.54, 0.44]].forEach((c, i) => { tintOf(lamp, i, c[0], c[1], c[2]); tintOf(lamp, i + 6, c[0], c[1], c[2]); });
  const box = document.querySelector<HTMLElement>("#ask")!, form = box.querySelector("form")!, field = box.querySelector("input")!, chips = box.querySelector<HTMLElement>(".chips")!, answer = box.querySelector<HTMLElement>(".answer")!, out = box.querySelector<HTMLButtonElement>(".leave")!;
  const eye = new Vector3(...EYE), face = new Quaternion(), right = new Vector3(), up = new Vector3(), ahead = new Vector3(); let set: typeof WIDE | typeof TALL = WIDE;
  const aim = () => { set = upright() ? TALL : WIDE; const M = new Matrix4().lookAt(eye, new Vector3(...set.look), new Vector3(0, 1, 0)); face.setFromRotationMatrix(M); M.extractBasis(right, up, ahead); ahead.negate(); }; aim();
  let books: Flight[] = [], given: Flight[] = [], front = 0, want = 0, flood = 1, on = false, leave: (() => void) | null = null, near = 0, rustle = 0, heading: { x: number; z: number; yaw: number; t: number; then?: () => void } | null = null, asked = 0, film = -1, cue = 0, typed: { q: string; t: number } | null = null; const spot = new Vector3(), tilt = new Quaternion(), AX = new Vector3(1, 0, 0), UP = new Vector3(0, 1, 0);

  /** On a wide screen the book on the left and her on the right, on a tall one the book under her. The others wait above it, half as large. */
  const arrange = () => {
    const a = innerWidth / innerHeight, tall = set === TALL, fov = (FOV * lerp(1, 1.25, smooth(1.25, 0.55, a)) * Math.PI) / 180, foot = ((box.hidden ? 0 : box.offsetHeight) + innerHeight * 0.04) / innerHeight, wide = PAGE.w * 2; let q = 0;
    books.forEach((b, i) => {
      if (b.away) return; const me = i === front, k = me ? 0 : q++, d = me ? 0.92 : 1.2 + k * 0.12, H = 2 * d * Math.tan(fov / 2), W = H * a, hp = me ? (tall ? Math.min(0.385 * H, (0.84 * W * PAGE.h) / PAGE.w) : Math.min(0.47 * H, (0.435 * W * PAGE.h) / wide)) : tall ? Math.min(0.11 * H, (0.31 * W * PAGE.h) / wide) : Math.min(0.17 * H, (0.17 * W * PAGE.h) / wide), s = hp / PAGE.h; b.big = s;
      const x = me ? (tall ? -(PAGE.w * s) / 2 : -0.235 * W) : tall ? (k ? 0.32 : -0.32) * W : (k ? -0.345 : -0.125) * W, y = me ? (tall ? (foot - 0.5) * H + hp * 0.54 : Math.max(-0.02 * H, (foot - 0.5) * H + hp * 0.54)) : tall ? (foot - 0.5) * H + 0.475 * H : (k ? 0.315 : 0.335) * H;
      b.goal.copy(eye).addScaledVector(ahead, d).addScaledVector(right, x).addScaledVector(up, y); b.look.copy(face).multiply(tilt.setFromAxisAngle(AX, me ? -0.19 : 0.2)); if (!tall) b.look.multiply(tilt.setFromAxisAngle(UP, me ? 0.2 : k ? 0.42 : 0.34)); /* held in the air, not hung on the glass */
    });
  };
  const choose = (i: number) => { if (!books[i] || books[i].away || i === front) return; front = i; g.sound.hit("paper", 0.5); mark(); };
  const mark = () => answer.querySelectorAll("li").forEach((l, i) => l.classList.toggle("on", given[i] === books[front]));
  const shelve = () => { for (const b of books) b.go(); while (books.length > 4) { const b = books.shift()!; flock.give(b.seat, b.book.root.position, spot.set(0, 3, 4)); b.book.dispose(); } front = -1; };
  const ask = (q: string) => {
    q = q.trim(); if (!q) return; asked++; g.hud.hush(); field.value = ""; for (const b of chips.children as HTMLCollectionOf<HTMLElement>) b.hidden = b.textContent === q; shelve(); const f = find(q); answer.replaceChildren(); box.classList.toggle("lost", !f.length);
    if (!f.length) { const p = document.createElement("p"); p.textContent = "No source, no answer. Try one of these."; answer.append(p); flock.scatter(); want = 0; flood = 0.32; g.sound.hit("paper", 1); g.sound.hit("thud", 0.4); return; }
    flock.gather(); want = 1; flood = 1.12; g.sound.hit("paper"); bring(f); const ul = document.createElement("ol");
    f.forEach((x, i) => {
      g.sound.note([64, 67, 71][i], 0.35, i * 0.3 + 1.4); const li = document.createElement("li"), p = document.createElement("span"), a = document.createElement(x.url ? "a" : "span"); p.className = "sr"; p.textContent = `${x.title}. ${x.text} Source: `; a.textContent = x.source; a.className = "source"; if (a instanceof HTMLAnchorElement) { a.href = x.url!; if (!x.url!.startsWith("mailto")) a.target = "_blank"; a.rel = "noopener"; }
      const b = document.createElement("button"); b.type = "button"; b.textContent = x.title; b.setAttribute("aria-label", `Bring forward: ${x.title}`); b.onclick = () => choose(books.indexOf(given[i])); li.append(b, p, a); ul.append(li);
    }); answer.append(ul); mark();
  };
  const bring = (f: Fact[]) => { front = books.length; given = []; f.forEach((x, i) => { const t = flock.take(spot.set(X + (i - 1) * 2.5, 5.5, Z - 3)), b = new Book(x, t.kind, lamp, phone ? 0.5 : 1); place.root.add(b.root); asMoving(b.root); b.root.traverse((o) => o.layers.disable(2)); const fl = new Flight(b, t.at, t.v, i * 0.32); fl.seat = t.i; books.push(fl); given.push(fl); }); arrange(); };

  const submit = (e: Event) => { e.preventDefault(); ask(field.value); };
  const act = async () => {
    const r = g.rider, c = g.clock; on = true; asked = cue = 0; film = -1; typed = null; const off = r.dismount(g.journey.world); aim(); g.rig.play(view([...EYE], [...set.look], FOV), 3.2); g.hud.say("I worked on Minerva, the Italian language model. My part was finding the sources.");
    await c.wait(off + 0.05); heading = { x: set.stand[0], z: set.stand[1], yaw: set === TALL ? -0.05 : 0.12, t: 0 }; await c.wait(Math.max(0.6, 2.6 - off));
    chips.replaceChildren(...ASK.map((q, i) => { const b = document.createElement("button"); b.type = "button"; b.textContent = q; b.hidden = !FIRST.has(i); b.onclick = () => ask(q); return b; })); answer.replaceChildren(); box.classList.remove("lost"); box.hidden = false; form.addEventListener("submit", submit); if (!g.input.touch) field.focus({ preventScroll: true });
    const stops: (() => void)[] = []; await new Promise<void>((d) => {
      leave = d; out.onclick = () => d(); stops.push(g.input.on("back", d), g.input.on("tap", () => choose(touched())), g.input.on("key", (k: string) => { if (/^Arrow(Left|Right)$/.test(k)) turn(k === "ArrowRight" ? 1 : -1); }));
      field.onkeydown = (e) => { if (e.key === "Escape") d(); else if (!field.value && /^Arrow(Left|Right)$/.test(e.key)) turn(e.key === "ArrowRight" ? 1 : -1); };
    });
    stops.forEach((s) => s()); leave = null; field.onkeydown = null; box.hidden = true; form.removeEventListener("submit", submit); field.blur(); g.stage.canvas.focus(); shelve(); want = 0; flood = 1; heading = null; on = false; g.hud.hush(); if (r.mode === "walk") r.board();
  };
  /** Nobody asks anything: he does, letter by letter, and turns the pages. Seconds after the silence began to weigh. The last question is the one she has no source for. */
  const FILM: [number, () => void][] = [[0, () => { typed = { q: ASK[1], t: 0 }; }], [11.5, () => turn(1)], [17.5, () => { if (given.length > 2) turn(1); }], [23.5, () => { typed = { q: ASK[4], t: 0 }; }], [31, () => leave?.()]];
  const wait = (dt: number) => {
    if (film < 0) { if (!asked && g.input.quiet > 8) film = 0; return; } if (g.input.quiet < 1) { film = -1; asked++; if (typed) field.value = ""; typed = null; return; } // somebody is there after all
    film += dt; if (cue < FILM.length && film > FILM[cue][0]) FILM[cue++][1](); if (!typed) return; typed.t += dt; field.value = typed.q.slice(0, Math.floor(typed.t * 19)); if (typed.t * 19 > typed.q.length + 9) { const q = typed.q; typed = null; ask(q); }
  };
  const turn = (s: number) => { const l = books.map((_, i) => i).filter((i) => !books[i].away); if (l.length > 1) choose(l[(l.indexOf(front) + s + l.length) % l.length]); };
  /** The waiting book under the finger. A little larger than it looks, because fingers are. */
  const touched = () => {
    const { nx, ny } = g.input.pointer, cam = g.rig.camera; return books.findIndex((b, i) => {
      if (b.away || i === front) return false; const r = b.book.root, s = r.scale.x, c = spot.copy(r.position).project(cam), x = c.x, y = c.y, e = spot.copy(r.position).addScaledVector(right, PAGE.w * s * 1.12).addScaledVector(up, PAGE.h * s * 0.6).project(cam); return Math.abs(nx - x) < Math.abs(e.x - x) && Math.abs(ny - y) < Math.abs(e.y - y);
    });
  };
  /** He walks up to the water. She takes the best seat. */
  const settle = (dt: number) => {
    const r = g.rider, c = r.cat; if (r.mode !== "walk" || r.busy) return; if (heading) { const h = heading, dx = h.x - r.x, dz = h.z - r.z, d = Math.hypot(dx, dz); h.t += dt; if (d > 0.16 && h.t < 7) { const k = clamp(d * 1.6, 0.35, 1) / d; r.walk(dt, dx * k, dz * k, d > 4, g.journey.world); } else { r.walk(dt, 0, 0, false, g.journey.world); r.yaw = damp(r.yaw, h.yaw, 5, dt); } }
    if (!c.out || r.leap) return; const up = c.y > 0.4, tx = set.rim[0], tz = up ? set.rim[2] : set.rim[2] - 0.62, dx = tx - c.x, dz = tz - c.z, d = Math.hypot(dx, dz);
    if (up) { c.pace = damp(c.pace, 0, 12, dt); c.sit = Math.min(1, c.sit + dt * 1.6); c.yaw += (0.1 - c.yaw) * (1 - Math.exp(-4 * dt)); return; }
    if (d > 0.12) { c.sit = Math.max(0, c.sit - dt * 3); c.pace = damp(c.pace, clamp(d * 1.8, 0.5, 2.6), 6, dt); const y = Math.atan2(dx, dz); c.yaw += Math.atan2(Math.sin(y - c.yaw), Math.cos(y - c.yaw)) * (1 - Math.exp(-9 * dt)); const s = Math.min(d, c.pace * dt); c.x += (dx / d) * s; c.z += (dz / d) * s; c.step += s; return; }
    const from = new Vector3(c.x, c.y + r.cast.lift, c.z); [c.x, c.y, c.z] = set.rim; c.pace = 0; r.leap = { t: 0, up: false, from, yaw: c.yaw }; c.yaw = 0.1; g.sound.bell(0.5);
  };
  // places to sit: the rim of the basin, the water, her shoulder
  flock.perches.push(...([[-2.3, 0.47, 91.5, 2.7], [-1.25, WATER + 0.02, 94.6, -2.4, 1], [2.9, WATER + 0.02, 95.6, 2.2, 1], [-3.7, WATER + 0.02, 96.2, 0.6, 1], [-4.4, 0.47, 91.5, 3.4], [4.6, 0.47, 91.5, -2.9], [0.9, WATER + 0.02, 97.2, 1.2, 1]] as const).map(([x, y, z, yaw, wet]) => ({ at: new Vector3(x, y, z), yaw, wet: !!wet })));
  const at = m.z - 4, SWOOP = 5.2, spear = new Vector3(); let met = false, swoop = 0;
  return {
    spots: [{ id: "ask", x: m.x, z: at, r: 8, s: place.route.project(m.x, at - 2).s, label: "Ask Minerva", act, on: () => ({ x: X, y: 0.75, z: Z - 9.4, under: true }) }],
    /** Lulù follows the books as she would follow pigeons. */
    compass: () => { if (!on) return null; const b = books.find((q) => !q.away && !q.home); return b ? b.book.root.position : spot.set(flock.roost.at.x + Math.sin(g.clock.t * 0.7) * 4, flock.roost.at.y - 1, Z - 2); },
    dispose() { g.rig.bias.yaw = 0; box.hidden = true; leave?.(); books.forEach((b) => b.book.dispose()); books = []; she?.dispose(); },
    update(dt) {
      const s = g.rider.subject(), d = Math.hypot(s.x - X, s.z - Z), c = g.rig.camera.position; near = damp(near, on ? 1 : smooth(62, 20, d) * 0.62, 0.8, dt);
      // the road goes round the water: whoever rides keeps looking at her, as anybody would
      const away = wrap(Math.atan2(X - s.x, Z - s.z) - s.yaw); g.rig.bias.yaw = on || g.rider.mode !== "ride" ? 0 : clamp(away, -1.3, 1.3) * 0.72 * smooth(40, 20, d) * smooth(2.5, 1.5, Math.abs(away));
      // around the point of the spear, a little to the outside, so that the name on the building stays free. Once, when you
      // come into the square, they leave it to have a look at you
      const R = flock.roost, e = c.distanceTo(R.at) + 6; if (!met && !on && g.rider.mode === "ride" && d < 64 && d > 48 && Math.abs(away) < 0.6) { met = true; swoop = SWOOP; g.sound.hit("paper", 0.7); } swoop = Math.max(0, swoop - dt); const over = Math.sin(Math.PI * smooth(0, 1, 1 - swoop / SWOOP)) ** 0.8 * (swoop > 0 ? 1 : 0), far = smooth(16, 60, e);
      if (on) spear.set(X - 5.4, 9.7, Z + 8); /* the sky between the crest and the spear */ else spear.set(X - TIP.x - 3.8, WATER + TIP.y + 0.4, Z - TIP.z); R.at.copy(spear).lerp(spot.set(s.x + Math.sin(s.yaw) * 15 - 5.4, 7.2, s.z + Math.cos(s.yaw) * 15), over); R.wide = damp(R.wide, on ? 3.3 : lerp(4.4, 5.6, far), 1, dt); R.tall = R.wide * 0.55; R.pace = lerp(6.6, 5.2, near) + over * 8.5; flock.grown = damp(flock.grown, on ? 1.4 : lerp(1.15, 1.9, far), 2, dt); flock.bird = far * 0.55 * (1 - over * 0.6); flock.tight = lerp(0.15, 0.4, near); flock.swirl = 0.5 * (1 - over * 0.8); flock.calm = on; flock.fence = on ? X - 2.6 : swoop > 0 ? X - 1.6 : X - 5; flock.shun.set(X, WATER + 3.2, Z); flock.update(dt);
      if ((rustle -= dt) < 0) { rustle = 0.25 + Math.random() * 0.8; if (near > 0.4) g.sound.hit("paper", 0.05 + near * 0.1); }
      if (she) { she.see(Math.hypot(c.x - X, c.z - Z)); she.answer = damp(she.answer, want, 1.3, dt); she.flood = damp(she.flood, flood * (1 + Math.sin(g.clock.t * 1.7) * 0.02), 1.6, dt); she.update(); }
      if (on && upright() !== (set === TALL)) { aim(); g.rig.play(view([...EYE], [...set.look], FOV), 0.8); heading = { x: set.stand[0], z: set.stand[1], yaw: 0, t: 0 }; } if (on) settle(dt); if (leave) wait(dt); if (books.length) arrange();
      for (let i = books.length - 1; i >= 0; i--) { const b = books[i], was = b.home; b.lead(dt); if (b.update(dt, g.clock.t, i, R.at)) { flock.give(b.seat, b.book.root.position, spot.set(0, 2, 4)); b.book.dispose(); books.splice(i, 1); if (front > i) front--; } else if (b.home && !was) g.sound.hit("paper", 0.6); }
    },
  };
};
