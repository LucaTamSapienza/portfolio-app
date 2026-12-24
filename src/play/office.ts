// Martes AI, at sunset. One window is lit in a dark building. Upstairs there is a small hoop.
import { Color, InstancedMesh, Matrix4, Mesh, MeshBasicNodeMaterial, Object3D, PlaneGeometry, PointLight, SphereGeometry, TorusGeometry, Vector3, BoxGeometry } from "three/webgpu";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { clamp, damp, rng } from "../core/math.ts";
import { asStatic } from "../world/sun.ts";
import { at, block, lamps, plain, view } from "./kit.ts";

const STOREY = 3.1, LIT = 2, RIM = 0.135, BALL = 0.062;
/** Every window of a front, each with its own light. */
class Windows {
  readonly mesh: InstancedMesh; private level: number[] = []; private goal: number[] = []; private delay: number[] = []; private hue: Color[] = [];
  constructor(a: number[], b: number[], y: number, floors: number, n: number) {
    const m = new MeshBasicNodeMaterial(), r = rng(3), o = new Object3D(), L = Math.hypot(b[0] - a[0], b[1] - a[1]), dx = (b[0] - a[0]) / L, dz = (b[1] - a[1]) / L; this.mesh = new InstancedMesh(new PlaneGeometry(1.7, 1.45), m, floors * n);
    for (let f = 0; f < floors; f++) for (let i = 0; i < n; i++) { const k = f * n + i, s = ((i + 0.5) / n) * L; o.position.set(a[0] + dx * s + dz * 0.06, y + (f + 1) * STOREY + 1.6, a[1] + dz * s - dx * 0.06); o.rotation.y = Math.atan2(dz, -dx) ; o.updateMatrix(); this.mesh.setMatrixAt(k, o.matrix); this.level.push(0); this.goal.push(0); this.delay.push(0); this.hue.push(new Color().setHSL(0.09 + r() * 0.03, 0.6, 0.55).lerp(new Color(1, 0.96, 0.9), r() * 0.5)); }
    for (let k = 0; k < floors * n; k++) this.mesh.setColorAt(k, new Color(0.03, 0.035, 0.045));
  }
  light(k: number, v: number, after = 0) { this.goal[k] = v; this.delay[k] = after; }
  get count() { return this.level.length; }
  update(dt: number) { let ch = false; const c = new Color(); for (let k = 0; k < this.level.length; k++) { if ((this.delay[k] -= dt) > 0) continue; const v = damp(this.level[k], this.goal[k], 9, dt); if (Math.abs(v - this.level[k]) > 1e-4) { this.level[k] = v; ch = true; this.mesh.setColorAt(k, c.setRGB(0.03, 0.035, 0.045).lerp(this.hue[k].clone().multiplyScalar(2.6), v)); } } if (ch && this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true; }
}

export const office: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.office, b = place.plan.buildings.find((q) => q.id === "office")!, [p, q] = b.poly, N = 9, win = new Windows(p, q, b.y, b.floors - 1, N), chosen = (LIT - 1) * N + 4; place.root.add(win.mesh); win.light(chosen, 1);
  // the room behind the lit window; +z goes in from the glass
  const mid = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], yaw = Math.atan2(b.poly[2][0] - q[0], b.poly[2][1] - q[1]), y0 = b.y + LIT * STOREY + 0.3, room = at(mid[0] + Math.sin(yaw) * 0.4, y0, mid[1] + Math.cos(yaw) * 0.4, yaw); place.root.add(room);
  room.add(block(9, 0.1, 6.4, 0x9a958c, 0, -0.05, 3.2), block(9, 0.1, 6.4, 0xd9d7d0, 0, 2.75, 3.2), block(0.1, 2.8, 6.4, 0xcfcbc2, -4.5, 1.4, 3.2), block(0.1, 2.8, 6.4, 0xcfcbc2, 4.5, 1.4, 3.2), block(9, 2.8, 0.1, 0x9b7650, 0, 1.4, 6.4), block(1.8, 0.05, 0.8, 0xeeece6, -3, 0.74, 3.4), block(1.8, 0.05, 0.8, 0xeeece6, 3.1, 0.74, 4.2)); room.visible = false;
  const lamp = new PointLight(0xfff0dc, 0, 12, 1.6); lamp.position.set(0, 2.5, 3.2); room.add(lamp); queueMicrotask(() => lamps(g, [lamp], room));
  const H = new Vector3(0, 2.12, 6.4 - 0.05 - 0.2), board = block(0.5, 0.36, 0.02, 0xf3f1ec, 0, 2.27, 6.34), rim = new Mesh(new TorusGeometry(RIM, 0.008, 8, 28), plain(0xc4451f)); rim.position.copy(H); rim.rotation.x = Math.PI / 2; room.add(board, rim);
  const ball = new Mesh(new SphereGeometry(BALL, 24, 16), plain(0xc22f24, 0.6)); ball.castShadow = true; room.add(ball); const start = new Vector3(0.22, 1.62, 2.3), pos = start.clone(), vel = new Vector3();
  let live = false, flying = false, power = 0, tries = 0, scored = false, wasAbove = false, rest = 0, end: (() => void) | null = null, visited = false;
  const throwIt = () => {
    tries++; flying = true; rest = 0; const T = 0.86, best = 0.68, tol = 0.09 + tries * 0.045, e = power - best, miss = Math.abs(e) < tol ? 0 : (e - Math.sign(e) * tol) * 0.62; vel.set((H.x - start.x) / T, (H.y - start.y + 4.905 * T * T) / T, (H.z - start.z) / T).multiplyScalar(1 + miss); g.sound.hit("paper", 0.5);
  };
  const sim = (dt: number) => {
    const n = Math.ceil(dt / 0.004), h = dt / n; for (let i = 0; i < n; i++) {
      vel.y -= 9.81 * h; pos.addScaledVector(vel, h); const hit = (f: number, k: "ball" | "thud" = "ball") => { if (Math.abs(f) > 0.5) g.sound.hit(k, clamp(Math.abs(f) / 5, 0.1, 1)); };
      if (pos.z > 6.33 - BALL && Math.abs(pos.x) < 0.25 && pos.y > 2.09 && pos.y < 2.45 && vel.z > 0) { hit(vel.z, "thud"); vel.z *= -0.62; pos.z = 6.33 - BALL; } if (pos.z > 6.35 - BALL && vel.z > 0) { hit(vel.z); vel.z *= -0.6; pos.z = 6.35 - BALL; }
      if (pos.y < BALL && vel.y < 0) { hit(vel.y); vel.y *= -0.68; pos.y = BALL; vel.x *= 0.86; vel.z *= 0.86; }
      const dx = pos.x - H.x, dz = pos.z - H.z, r = Math.hypot(dx, dz) || 1e-6, rx = H.x + (dx / r) * RIM, rz = H.z + (dz / r) * RIM, ox = pos.x - rx, oy = pos.y - H.y, oz = pos.z - rz, d = Math.hypot(ox, oy, oz);
      if (d < BALL + 0.008) { const nx = ox / d, ny = oy / d, nz = oz / d, vn = vel.x * nx + vel.y * ny + vel.z * nz; if (vn < 0) { vel.x -= nx * vn * 1.55; vel.y -= ny * vn * 1.55; vel.z -= nz * vn * 1.55; hit(vn, "thud"); } pos.set(rx + nx * (BALL + 0.0085), H.y + ny * (BALL + 0.0085), rz + nz * (BALL + 0.0085)); }
      const above = pos.y > H.y; if (wasAbove && !above && r < RIM - 0.02 && !scored) { scored = true; g.sound.hit("net"); vel.multiplyScalar(0.45); } wasAbove = above;
    }
  };
  const act = async () => {
    const W = (x: number, y: number, z: number): [number, number, number] => room.localToWorld(new Vector3(x, y, z)).toArray() as [number, number, number], r = g.rider, sill = W(0.1, 1.5, -0.4); r.dismount(g.journey.world); r.yaw = -Math.PI / 2;
    g.rig.play(view([m.x + 9, m.y + 1.7, m.z - 5], sill, 42), 1.8); g.hud.say("When I joined, Martes AI wasn't even a company yet."); await g.clock.wait(3.4); await g.fade(true, 0.38); room.visible = true; lamp.intensity = 16; g.rig.play(view(W(0.55, 1.72, 1.15), W(-0.05, 1.78, 6.2), 44), 0.01); await g.clock.wait(0.15); await g.fade(false, 0.42);
    live = true; pos.copy(start); g.hud.hint(g.input.touch ? "" : "E", "Hold, then let go"); await new Promise<void>((d) => { end = d; const stop = g.input.on("back", () => { stop(); d(); }); }); live = false; g.hud.hint(null);
    if (scored || visited) { g.hud.say("Now it has an office. And a hoop."); visited = true; } const order = Array.from({ length: win.count }, (_, k) => k).sort((x, y) => Math.abs(x - chosen) - Math.abs(y - chosen)); order.forEach((k, i) => win.light(k, k === chosen ? 1 : ((k * 7919) % 11) / 11 > 0.12 ? 0.85 : 0.0, 0.9 + i * 0.045));
    await g.clock.wait(1.6); await g.fade(true, 0.38); room.visible = false; lamp.intensity = 0; g.rig.play(view([m.x + 15, m.y + 1.6, m.z - 9], [mid[0], b.y + 7.5, mid[1]], 48), 0.01); await g.fade(false, 0.42); await g.clock.wait(2.6); r.mount(); g.rig.snap(r.subject());
  };
  void Matrix4; void BoxGeometry; asStatic(win.mesh);
  return {
    spots: [{ id: "office", x: m.x + 5.2, z: m.z, r: 7.5, s: place.route.project(m.x + 8, m.z).s, label: "Go up", act }], dispose() { room.visible = false; },
    update(dt) {
      win.update(dt); if (!live) return; const hold = g.input.pointer.down || g.input.held("KeyE", "Space", "Enter");
      if (!flying) { if (hold) { power = Math.min(1, power + dt * 0.85); pos.set(start.x + 0.03 * power, start.y - 0.12 * power, start.z - 0.32 * power); } else if (power > 0.12) throwIt(); else { power = 0; pos.lerp(start, Math.min(1, dt * 10)); } }
      else { sim(dt); rest += dt; ball.rotation.x += dt * 7; if (scored && rest > 1.5) { end?.(); flying = false; } else if (rest > 1.9 && !scored) { flying = false; power = 0; pos.copy(start); wasAbove = false; if (tries >= 6) end?.(); } }
      ball.position.copy(pos);
    },
  };
};
