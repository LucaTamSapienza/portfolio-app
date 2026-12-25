// The end of the street. A cloud comes over, it rains, and ninety CVs are in the air. A sheet of paper resists the air with
// its face and slips through it with its edge: from that alone come the glide, the stall and the tumble. Then it gets wet.
import { BufferAttribute, BufferGeometry, Euler, Mesh, Quaternion, SRGBColorSpace, Vector3 } from "three/webgpu";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { clamp, damp, noise1, rng, smooth } from "../core/math.ts";
import { arrange, solid, type Look } from "../core/matter.ts";
import { asMoving } from "../world/sun.ts";

/** Half an A4 sheet, in metres, and the squares it bends along. */
const W = 0.105, H = 0.1485, NX = 3, NY = 5, VX = NX + 1, V = VX * (NY + 1), COUNT = 90;
/** Grams matter: how much the face and the edge are held by the air, per metre per second. */
const FACE = 18, EDGE = 0.3, TURN = 15;

/** Where each picture is on the sheet of pictures (tools/mural/papers.py): two layouts, dry and soaked, front and back. */
const cell = (page: number, soaked: boolean, back: boolean): [number, number, number, number] => {
  const [x, y, w, h] = back ? [2048, ((soaked ? 2 : 0) + page) * 724, 512, 724] : [page * 1024, soaked ? 1448 : 0, 1024, 1448], in_ = back ? 3 : 5; return [(x + in_) / 2560, (y + in_) / 2896, (w - in_ * 2) / 2560, (h - in_ * 2) / 2896];
};

interface Sheet {
  at: Vector3; v: Vector3; q: Quaternion; w: Vector3; k: number; page: number; /** Still on the ground, seconds since. */ down: number; /** 0 dry, 1 soaked. */ soak: number;
  /** Rolled along its length, along its width, twisted. */ bend: [number, number, number]; /** Creases that stay. */ worn: number; /** Which corner the wind finds, and how high it is now. */ corner: number; lift: number; face: number;
}

class Sheets {
  readonly mesh: Mesh; readonly look: Look = { rough: 1, ao: 1 }; private pos: Float32Array; private nor: Int16Array; private uvs: Float32Array; private px = new Float32Array(V * 3);
  constructor(n: number) {
    const g = new BufferGeometry(), idx: number[] = []; for (let i = 0; i < n; i++) for (let y = 0; y < NY; y++) for (let x = 0; x < NX; x++) { const a = i * V + y * VX + x; if ((x + y) % 2) idx.push(a, a + VX, a + 1, a + 1, a + VX, a + VX + 1); else idx.push(a, a + VX, a + VX + 1, a, a + VX + 1, a + 1); }
    g.setAttribute("position", new BufferAttribute(new Float32Array(n * V * 3), 3)); g.setAttribute("uv", new BufferAttribute(new Float32Array(n * V * 2), 2)); g.setIndex(idx); arrange(g);
    this.pos = g.attributes.position.array as Float32Array; this.nor = g.attributes.normal.array as Int16Array; this.uvs = g.attributes.uv.array as Float32Array; const m = solid({}, "paper"); m.userData.look = this.look; this.mesh = new Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.castShadow = this.mesh.receiveShadow = true;
  }
  /** Shows one side of the CV or the other. */
  turn(i: number, s: Sheet, back: boolean) {
    const soaked = s.soak > 0.5, key = (back ? 1 : 0) + (soaked ? 2 : 0); if (s.face === key) return; s.face = key; const [u0, v0, w, h] = cell(s.page, soaked, back);
    for (let y = 0; y <= NY; y++) for (let x = 0; x <= NX; x++) { const o = (i * V + y * VX + x) * 2, u = x / NX; this.uvs[o] = u0 + (back ? 1 - u : u) * w; this.uvs[o + 1] = v0 + (y / NY) * h; } this.mesh.geometry.attributes.uv.needsUpdate = true;
  }
  /** Bends a sheet and writes it where it is. Nothing goes under `floor`. */
  write(i: number, s: Sheet, floor: number) {
    const { x: qx, y: qy, z: qz, w: qw } = s.q, P = this.px, [a, b, c] = s.bend, cx = s.corner & 1 ? 1 : -1, cy = s.corner & 2 ? 1 : -1;
    for (let y = 0; y <= NY; y++) for (let x = 0; x <= NX; x++) {
      const X = (x / NX) * 2 - 1, Y = 1 - (y / NY) * 2, near = Math.max(0, 1 - Math.hypot((X - cx) * 0.75, (Y - cy) * 1.0) / 1.15), j = y * VX + x, crease = Math.sin(j * 12.9 + s.k * 91) * s.worn;
      const lx = X * W * (1 - Math.abs(a) * 0.35 * X * X), ly = Y * H * (1 - Math.abs(b) * 0.35 * Y * Y), lz = a * W * (X * X - 0.33) + b * H * (Y * Y - 0.33) + c * W * X * Y + crease, up = near * near * s.lift;
      const tx = 2 * (qy * lz - qz * ly), ty = 2 * (qz * lx - qx * lz), tz = 2 * (qx * ly - qy * lx), o = j * 3; P[o] = s.at.x + lx + qw * tx + qy * tz - qz * ty; P[o + 1] = Math.max(floor, s.at.y + ly + qw * ty + qz * tx - qx * tz) + up; P[o + 2] = s.at.z + lz + qw * tz + qx * ty - qy * tx;
    }
    this.pos.set(P, i * V * 3); const sky = s.face & 1 ? -0.8 : 0.8; // paper lets the light through: a sheet on edge is still lit by the sky behind it
    for (let y = 0; y <= NY; y++) for (let x = 0; x <= NX; x++) {
      const l = (y * VX + Math.max(0, x - 1)) * 3, r = (y * VX + Math.min(NX, x + 1)) * 3, u = (Math.max(0, y - 1) * VX + x) * 3, d = (Math.min(NY, y + 1) * VX + x) * 3, ax = P[r] - P[l], ay = P[r + 1] - P[l + 1], az = P[r + 2] - P[l + 2], bx = P[u] - P[d], by = P[u + 1] - P[d + 1], bz = P[u + 2] - P[d + 2];
      const nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, l1 = Math.hypot(nx, ny, nz) || 1, up = ny + sky * l1, k = 32767 / (Math.hypot(nx, up, nz) || 1), o = (i * V + y * VX + x) * 4; this.nor[o] = nx * k; this.nor[o + 1] = up * k; this.nor[o + 2] = nz * k;
    }
  }
  flush() { const a = this.mesh.geometry.attributes; a.position.needsUpdate = a.normal.needsUpdate = true; }
}

const n = new Vector3(), air = new Vector3(), turn = new Vector3(), spin = new Quaternion(), wind = new Vector3();
export const storm: PlayMaker = (g: Game, place: Place): Play => {
  const r = rng(11), paper = new Sheets(COUNT), mesh = paper.mesh, rain = place.plan.zones.rain as { from: number; to: number }, cloud = place.plan.zones.cloud as { from: [number, number]; to: [number, number] }, Z = [178.0, 186.0]; let said = false, wet = 0, t = 0, ready = false, rustle = 0, gone = false;
  mesh.visible = false; place.root.add(mesh); asMoving(mesh);
  void Promise.all(["papers", "papers_orm"].map((f) => g.assets.ktx2.loadAsync(`${g.assets.base}mural/${f}.ktx2`))).then(([map, orm]) => { if (gone) return; map.colorSpace = SRGBColorSpace; map.anisotropy = g.stage.tier.aniso; Object.assign(paper.look, { map, orm }); ready = true; }).catch((e) => console.warn("papers:", e));
  const S: Sheet[] = Array.from({ length: COUNT }, (_, i) => ({ at: new Vector3(rain.from + 4 + r() * 54, r() < 0.45 ? 0 : 0.6 + r() * 5, 178.4 + r() * 7.2), v: new Vector3(), q: new Quaternion().setFromEuler(new Euler(-Math.PI / 2 + (r() - 0.5), r() - 0.5, r() * 6.28)), w: new Vector3(r() - 0.5, r() - 0.5, r() - 0.5), k: r(), page: i % 2, down: 0, soak: 0, bend: [0, 0, 0], worn: 0.0005, corner: Math.floor(r() * 4), lift: 0, face: -1 }));

  const fly = (s: Sheet, h: number, gust: number, floor: number) => {
    const b = g.rider.bike, speed = Math.abs(b.speed), sx = Math.sin(b.yaw), sz = Math.cos(b.yaw), dx = s.at.x - b.x, dz = s.at.z - b.z, along = dx * sx + dz * sz, side = dx * sz - dz * sx, up = s.at.y - floor;
    // the wind comes down the street in gusts, slower near the ground; behind the scooter the air follows it
    const place_ = noise1(s.at.x * 0.21 - t * 0.9) - 0.5, low = 0.35 + 0.65 * smooth(0, 1.4, up); wind.set((gust + place_ * 2.6) * low, (noise1(t * 0.8 + s.at.x * 0.33 + 40) - 0.36) * 2.6 * low, (noise1(t * 0.7 + s.at.x * 0.17 + 90) - 0.5) * 2.4 * low);
    const wake = speed > 1.5 && up < 2.2 ? smooth(1.7, 0.25, Math.abs(side)) * smooth(-4.5, -0.4, along) * smooth(1.6, 0.3, along) : 0; if (wake > 0) { const push = Math.sign(side || 1) * smooth(-1.2, 0.8, along) * speed * 0.5; wind.x += (sx * speed * 0.62 + sz * push) * wake; wind.z += (sz * speed * 0.62 - sx * push) * wake; wind.y += speed * 0.3 * wake; }
    n.set(0, 0, 1).applyQuaternion(s.q); air.copy(wind).sub(s.v); const heavy = 1 + s.soak * 0.9;

    if (s.down > 0) {
      s.down += h; const blow = Math.hypot(wind.x, wind.z), hold = 0.8 + s.k * 1.5 + s.soak * 7, pressed = speed > 0.5 && Math.abs(along) < 0.9 && Math.abs(side) < 0.22;
      // flat on the ground, face up or face down, dragged a little when the wind is almost enough
      n.y >= 0 ? turn.set(-n.z, 0, n.x) : turn.set(n.z, 0, -n.x); const a = Math.min(1, h * (6 + s.soak * 8)), l = turn.length(); if (l > 1e-4) s.q.premultiply(spin.setFromAxisAngle(turn.divideScalar(l), Math.asin(Math.min(1, l)) * a)).normalize();
      if (pressed) { s.worn = Math.min(0.0065, s.worn + h * 0.09); s.v.x += sx * speed * h * 1.6; s.v.z += sz * speed * h * 1.6; s.lift *= 1 - Math.min(1, h * 30); s.soak = Math.max(s.soak, wet * 0.8); }
      else if (blow > hold && s.down > 0.25) { s.down = 0; s.v.set(wind.x * 0.4, 0.9 + blow * (0.3 + s.k * 0.45), wind.z * 0.4); s.w.set((s.k - 0.5) * 9, (s.k * 7 % 1 - 0.5) * 5, -3 - s.k * 5); return; }
      else { const slide = smooth(hold * 0.62, hold, blow) * (1 - s.soak); s.v.x = damp(s.v.x, wind.x * 0.3 * slide, 9, h); s.v.z = damp(s.v.z, wind.z * 0.3 * slide, 9, h); }
      const drag = Math.exp(-h * (4 + s.soak * 14)); s.v.x *= drag; s.v.z *= drag; s.v.y = 0; s.at.x += s.v.x * h; s.at.z += s.v.z * h; s.at.y = floor;
      // one corner is never quite stuck: it trembles, and slaps when a gust comes
      const free = s.k > 0.42 ? 1 : 0.18, beat = 0.55 + 0.45 * Math.sin(t * (17 + s.k * 14) + s.k * 60) * smooth(0.6, 2.4, blow), want = pressed ? 0 : free * (0.006 + 0.021 * smooth(0.5, 3.2, blow) * beat) * (1 - s.soak * 0.45); s.lift = damp(s.lift, want, 26, h);
      const curl = s.soak > 0.5 ? 0.05 : 0.1 + s.k * 0.12; s.bend[0] = damp(s.bend[0], curl * (n.y > 0 ? 1 : -1), 6, h); s.bend[1] = damp(s.bend[1], 0, 6, h); s.bend[2] = damp(s.bend[2], (s.k - 0.5) * 0.08, 6, h); s.soak = Math.min(1, s.soak + h * g.rain * (0.018 + s.k * 0.05)); return;
    }
    // in the air: the face is held, the edge slips, and the pressure sits ahead of the middle, so the sheet keeps turning
    const vn = air.dot(n), held = (FACE * Math.abs(vn)) / heavy, slip = (EDGE * air.length()) / heavy + 0.08, kn = 1 - Math.exp(-held * h), kt = 1 - Math.exp(-slip * h); air.addScaledVector(n, -vn); s.v.addScaledVector(n, vn * kn).addScaledVector(air, kt); s.v.y -= 9.81 * h;
    turn.crossVectors(n, air).multiplyScalar((vn * TURN * h) / heavy); s.w.add(turn).multiplyScalar(Math.exp(-h * (1.7 + 0.5 * s.w.length() * 0.2))); const spun = s.w.length(); if (spun > 16) s.w.multiplyScalar(16 / spun); if (spun > 1e-4) s.q.premultiply(spin.setFromAxisAngle(turn.copy(s.w).normalize(), Math.min(spun, 16) * h)).normalize();
    s.at.addScaledVector(s.v, h); s.lift = damp(s.lift, 0, 9, h); const load = clamp(vn * 0.13, -0.55, 0.55); s.bend[0] = damp(s.bend[0], load * (0.6 + s.k * 0.5), 14, h); s.bend[1] = damp(s.bend[1], load * (1.1 - s.k * 0.6) + Math.sin(t * 9 + s.k * 50) * 0.05, 14, h); s.bend[2] = damp(s.bend[2], clamp(s.w.z * 0.035, -0.4, 0.4), 10, h); s.soak = Math.min(1, s.soak + h * g.rain * 0.025);
    if (s.at.y < floor + 0.02 + (1 - Math.abs(n.y)) * 0.1 && s.v.y < 0) { if (Math.abs(n.y) > 0.72) { s.down = 1e-3; s.at.y = floor; s.w.set(0, 0, 0); s.v.multiplyScalar(0.45); } else { s.at.y = floor + 0.02 + (1 - Math.abs(n.y)) * 0.1; s.v.y *= -0.1; s.v.x *= 0.9; s.v.z *= 0.9; const e = Math.sign(n.y || 1); s.w.x -= n.z * e * 14 * h; s.w.z += n.x * e * 14 * h; } }
  };

  return {
    spots: [], dispose() { gone = true; g.rain = 0; g.rider.bike.wet = 0; g.air.cloud = 0; for (const k of ["map", "orm"] as const) paper.look[k]?.dispose(); },
    update(dt) {
      t += dt; const b = g.rider.bike, along = clamp(b.x - cloud.from[0] + (b.z - cloud.from[1]), 0, 63) / 63, here = b.z > 130 ? along : 0;
      g.air.cloud = damp(g.air.cloud, smooth(0.05, 0.62, here), 1.4, dt); g.rain = damp(g.rain, smooth(0.45, 1, here), 0.7, dt); wet = Math.max(wet, damp(wet, g.rain, 0.35, dt)); b.wet = wet;
      if (!said && here > 0.75) { said = true; g.hud.say("Third year. Layoffs everywhere, and an internship was impossible to find."); }
      const near = ready && Math.abs(b.x - 75) < 110 && b.z > 120; mesh.visible = near; if (!near) return;
      const gust = 1.5 + noise1(t * 0.45) * 2.6 + smooth(0.72, 0.95, noise1(t * 0.8 + 7)) * 2.2, steps = Math.max(1, Math.ceil(dt * 90)), h = dt / steps, eye = g.rig.camera.position; let thrown = 0;
      S.forEach((s, i) => {
        const y = place.ground.height(s.at.x, s.at.z), floor = y + 0.004 + (i % 11) * 0.0007, was = s.down; for (let k = 0; k < steps; k++) fly(s, h, gust, floor); if (was > 0 && s.down === 0) thrown++;
        if (s.at.z < Z[0] || s.at.z > Z[1]) { s.v.z *= -0.3; s.at.z = clamp(s.at.z, Z[0], Z[1]); }
        // whoever is left behind comes back from above, dry, further on: the street never runs out of them
        if (s.at.x > rain.to - 3 || s.at.x < b.x - (b.speed > 3 ? 9 : 24)) { s.at.set(clamp(b.x + 13 + s.k * 26 + r() * 9, rain.from + 4, rain.to - 8), y + 2.2 + r() * 6.5, 178.6 + r() * 6.8); if (Math.abs(s.at.x - b.x) > 12) { s.v.set(gust * 0.5, 0, 0); s.w.set(r() * 4 - 2, r() * 4 - 2, r() * 4 - 2); s.down = 0; s.soak = 0; s.worn = 0.0005; s.lift = 0; } }
        n.set(0, 0, 1).applyQuaternion(s.q); paper.turn(i, s, n.x * (eye.x - s.at.x) + n.y * (eye.y - s.at.y) + n.z * (eye.z - s.at.z) < 0); paper.write(i, s, floor);
      }); paper.flush(); rustle -= dt; if (thrown && rustle < 0) { g.sound.hit("paper", 0.5); rustle = 0.5; }
    },
  };
};
