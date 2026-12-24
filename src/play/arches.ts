// The Colosseum at night. Each lit arch is something I made; the more you visit, the more of it lights up.
import { Color, InstancedMesh, MeshBasicNodeMaterial, Object3D, PlaneGeometry, PointLight, Vector3 } from "three/webgpu";
import type { Game, Play, PlayMaker, Spot } from "../game.ts";
import type { Place } from "../world/place.ts";
import { damp, smooth } from "../core/math.ts";
import { WORK } from "../words.ts";
import { view, words } from "./kit.ts";

export const arches: PlayMaker = (g: Game, place: Place): Play => {
  const c = place.plan.colosseum!, deg = (place.plan.zones.arches as { projects: number[] }).projects, n = c.arches, base = new Color(1, 0.55, 0.22), o = new Object3D(), col = new Color();
  const spotAt = (d: number, off = 0) => { const t = (d * Math.PI) / 180, ct = Math.cos(t), st = Math.sin(t), l = Math.hypot(ct / c.a, st / c.b), nx = ct / c.a / l, nz = st / c.b / l, tall = d >= c.outerFrom && d <= c.outerTo; return { x: c.a * ct * (tall ? 1 : 0.9) + nx * off, z: c.b * st * (tall ? 1 : 0.88) + nz * off, yaw: Math.atan2(nx, nz), nx, nz }; };
  // one sheet of light in every opening, three storeys
  const light = new InstancedMesh(new PlaneGeometry(4.3, 7.4), new MeshBasicNodeMaterial(), n * 3), level = new Float32Array(n * 3), goal = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) for (let f = 0; f < 3; f++) { const p = spotAt((i / n) * 360, -1.2), d = (i / n) * 360, tall = d >= c.outerFrom && d <= c.outerTo; o.position.set(p.x, f * 11.5 + 4, p.z); o.rotation.y = p.yaw; o.scale.setScalar(f < 2 || tall ? 1 : 0); o.updateMatrix(); light.setMatrixAt(i * 3 + f, o.matrix); light.setColorAt(i * 3 + f, col.setRGB(0.02, 0.014, 0.01)); } light.frustumCulled = false; place.root.add(light);
  const works = WORK.map((w, k) => { const d = deg[k], i = Math.round((d / 360) * n) % n, p = spotAt((i / n) * 360, 0.6), panel = words([{ text: w.name, size: 0.62, weight: 700, gap: 0.12 }, { text: w.line, size: 0.3, weight: 500 }], { w: 5.6, h: 3, px: 180, ink: "#fff1da", paper: null, align: "center", glow: 0 }); panel.position.set(p.x, 4.1, p.z); panel.rotation.y = p.yaw; place.root.add(panel); const q = spotAt((i / n) * 360, 13.5); return { w, i, p, q, panel, on: 0, seen: false, s: place.route.project(q.x, q.z).s }; });
  const warm = works.slice(0, 3).map(() => { const l = new PointLight(0xff9a45, 0, 26, 1.6); place.root.add(l); return l; }); works.forEach((k) => (goal[k.i * 3] = 0.16)); let seen = 0, all = false;
  const spread = () => { const reach = (seen / works.length) * 22; for (const k of works) if (k.seen) for (let d = -40; d <= 40; d++) for (let f = 0; f < 3; f++) { const i = ((k.i + d + n) % n) * 3 + f, v = smooth(reach + 0.5, reach * 0.35, Math.abs(d) + f * 2.4) * 0.8; goal[i] = Math.max(goal[i], v); } if (seen === works.length && !all) { all = true; goal.fill(0.9); g.hud.say("That's the lot, for now."); } };
  const spots: Spot[] = works.map((k) => ({ id: `work-${k.w.id}`, x: k.q.x, z: k.q.z, r: 8.5, s: k.s, label: `Open ${k.w.name}`, quiet: true, act: async () => { window.open(k.w.url, "_blank", "noopener"); await g.clock.wait(0.2); } }));
  const m = place.plan.markers.muretto, sit: Spot = {
    id: "muretto", x: m.x, z: m.z + 3, r: 9, s: place.route.length - 90, label: "Sit down", act: async () => {
      const r = g.rider; r.dismount(g.journey.world, -1); const y = place.ground.height(m.x, 161); goal.fill(0.9); r.mode = "still"; r.x = m.x; r.z = 159.62; r.y = y + 0.02; r.yaw = Math.PI; r.pace = 0; Object.assign(r.cat, { x: m.x - 0.62, z: 159.6, y: y + 0.75, yaw: Math.PI, pace: 0, sit: 1 });
      g.rig.play(view([m.x + 1.9, y + 1.75, 163.6], [m.x - 2.2, y + 2.9, 120], 46), 3.2); await g.clock.wait(2.6); g.hud.end(true); g.hud.say("That's my day. Come say hi."); g.hud.hint(g.input.touch ? "" : "E", "One more ride"); await g.clock.wait(1.2); await new Promise<void>((d) => { const a = g.input.on("act", go), t = g.input.on("tap", go); g.hud.onAct = go; function go() { a(); t(); d(); } }); g.hud.end(false); g.hud.hint(null); g.rewire(); r.mode = "walk"; r.mount(); g.rig.snap(r.subject());
    },
  };
  sit.s = place.route.project(m.x, m.z + 4, place.open[1] - 60, 60).s; spots.push(sit);
  return {
    spots, compass: () => { const k = works.find((w) => !w.seen); return k && g.ride.s > works[0].s - 160 ? { x: k.p.x, y: 5, z: k.p.z } : null; },
    update(dt) {
      const b = g.rider.bike; let hot = 0; const close = [...works].sort((x, y) => Math.hypot(x.q.x - b.x, x.q.z - b.z) - Math.hypot(y.q.x - b.x, y.q.z - b.z));
      for (const k of works) { const d = Math.hypot(k.q.x - b.x, k.q.z - b.z), want = smooth(19, 10, d); k.on = damp(k.on, want, 4, dt); (k.panel.material as MeshBasicNodeMaterial).color.setScalar(k.on * 2.2); (k.panel.material as MeshBasicNodeMaterial).opacity = k.on; if (want > 0.6 && !k.seen) { k.seen = true; seen++; goal[k.i * 3] = 1; g.sound.note([57, 60, 64, 67, 69, 72, 76, 81][seen - 1], 0.5); spread(); } }
      warm.forEach((l, j) => { const k = close[j]; l.position.set(k.p.x + k.p.nx * 1.5, 3.4, k.p.z + k.p.nz * 1.5); l.intensity = 60 * k.on; }); void hot;
      let ch = false; for (let i = 0; i < level.length; i++) { const v = damp(level[i], goal[i], 1.8, dt); if (Math.abs(v - level[i]) > 5e-4) { level[i] = v; light.setColorAt(i, col.copy(base).multiplyScalar(0.015 + v * 1.5)); ch = true; } } if (ch) light.instanceColor!.needsUpdate = true; void Vector3;
    },
  };
};
