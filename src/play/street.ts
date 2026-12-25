// San Lorenzo. A wall that paints itself while you ride along it, then the rain, and a lot of CVs.
import { BufferAttribute, BufferGeometry, CanvasTexture, Matrix4, Mesh, MeshStandardNodeMaterial, Object3D, PlaneGeometry, SRGBColorSpace } from "three/webgpu";
import { Fn, float, mix, mx_noise_float, positionWorld, smoothstep, texture, uniform, uv, vec3 } from "three/tsl";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { clamp, damp, rng, smooth } from "../core/math.ts";
import { arrange, solid } from "../core/matter.ts";
import { asMoving } from "../world/sun.ts";

/** Stand-in artwork until the real wall is painted. Three pictures, left to right as you ride. */
function sketch() {
  const W = 8192, H = 402, c = document.createElement("canvas"); c.width = W; c.height = H; const x = c.getContext("2d")!, r = rng(5);
  for (const [i, bg] of ["#e4b23a", "#c8553d", "#2f6f8f"].entries()) { x.fillStyle = bg; x.fillRect((i * W) / 3, 0, W / 3 + 1, H); }
  for (let i = 0; i < 130; i++) { x.fillStyle = ["#f4ead5", "#1d1a17", "#7fb7a3", "#e07a5f", "#f2cc8f"][Math.floor(r() * 5)]; x.globalAlpha = 0.5; x.beginPath(); x.arc(r() * W, r() * H, 20 + r() * 90, 0, 7); x.fill(); } x.globalAlpha = 1;
  const put = (t: string, px: number, py: number, s: number, col = "#fff8e8") => { x.font = `900 ${s}px 'Helvetica Neue', Arial, sans-serif`; x.fillStyle = "#15120f"; x.fillText(t, px + 6, py + 7); x.fillStyle = col; x.fillText(t, px, py); };
  put("IF IT'S NOT OPEN SOURCE,", 140, 190, 150); put("I'M ONLY MILDLY INTERESTED", 140, 340, 130);
  put("FIRST HACKATHON", W / 3 + 160, 190, 150); put("FIVE STRANGERS, 3RD PLACE".replace("FIVE ", ""), W / 3 + 160, 340, 140);
  put("GOOGLE SUMMER OF CODE 2024", (W * 2) / 3 + 140, 170, 130); put("import torch_adapter as torch", (W * 2) / 3 + 140, 330, 140, "#ffe9a8");
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 8; return t;
}
export const mural: PlayMaker = (g: Game, place: Place): Play => {
  const z = place.plan.zones.mural as { x: number; from: number; to: number; h: number }, L = z.to - z.from, m = new MeshStandardNodeMaterial({ roughness: 0.85 }), head = uniform(z.from - 6), art = texture(sketch());
  m.colorNode = Fn(() => { const p: any = positionWorld, n = mx_noise_float(vec3(p.z.mul(0.9), p.y.mul(1.4), 0)).mul(1.6).add(mx_noise_float(vec3(p.z.mul(5), p.y.mul(3), 3)).mul(0.5)), k = smoothstep(float(0), float(0.7), (head as any).sub(p.z).add(n)), wall = vec3(0.42, 0.38, 0.33); return mix(wall, art.sample(uv()).rgb, k); })() as any;
  if (place.level?.info.walls?.mural) (m as any).lightMapNode = place.level.wallLight("mural");
  const w = new Mesh(new PlaneGeometry(L, z.h - 0.5), m); w.position.set(z.x + 0.42, (z.h - 0.5) / 2 + 0.1, (z.from + z.to) / 2); w.rotation.y = Math.PI / 2; w.receiveShadow = true; place.root.add(w); let far = z.from - 6, said = false, hiss = 0;
  // the rider sees the wall on the right, so the picture runs with the ride
  const t = (art as any).value; t.wrapS = 1000; t.repeat.x = -1; t.offset.x = 1;
  return { spots: [], update(dt) { const b = g.rider.bike, x = g.rider.mode === "ride" ? b.x : g.rider.x, zz = g.rider.mode === "ride" ? b.z : g.rider.z; if (x > -7 && x < 6 && zz > z.from - 14 && zz < z.to + 12) { const want = zz + 5.5; if (want > far) { far = Math.min(want, z.to + 6); hiss -= dt; if (hiss < 0 && b.speed > 1) { g.sound.hit("spray"); hiss = 0.34; } } if (!said && zz > z.from) { said = true; g.hud.say("My first two years at Sapienza."); } } head.value = damp(head.value, far, 5, dt); } };
};

function cv() {
  const c = document.createElement("canvas"); c.width = 512; c.height = 724; const x = c.getContext("2d")!; x.fillStyle = "#f4f2ec"; x.fillRect(0, 0, 512, 724); x.fillStyle = "#1c1c1c"; x.font = "700 46px 'Helvetica Neue', Arial, sans-serif"; x.fillText("Luca Tam", 44, 84); x.font = "400 22px 'Helvetica Neue', Arial, sans-serif"; x.fillText("Curriculum vitae", 44, 118);
  x.fillStyle = "#8b8a86"; let y = 170; for (let s = 0; s < 4; s++) { x.fillStyle = "#3a3a3a"; x.fillRect(44, y, 130, 12); y += 32; x.fillStyle = "#a9a7a1"; for (let i = 0; i < 4; i++) { x.fillRect(44, y, 300 + ((i * 97 + s * 53) % 120), 8); y += 20; } y += 22; }
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 4; return t;
}
/** Sheets of paper in one mesh, moved by hand: there are few of them and each one goes its own way. */
class Sheets {
  readonly mesh: Mesh; private pos: BufferAttribute; private nor: BufferAttribute; private static CORNERS = [[-1, 1, 0, 1], [1, 1, 1, 1], [-1, -1, 0, 0], [1, -1, 1, 0]];
  constructor(n: number, map: CanvasTexture, readonly w = 0.105, readonly h = 0.1485) {
    const g = new BufferGeometry(), uvs = new Float32Array(n * 8), idx: number[] = []; for (let i = 0; i < n; i++) { Sheets.CORNERS.forEach(([, , u, v], k) => uvs.set([u, v], (i * 4 + k) * 2)); idx.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 1, i * 4 + 2, i * 4 + 3); }
    g.setAttribute("position", new BufferAttribute(new Float32Array(n * 12), 3)); g.setAttribute("uv", new BufferAttribute(uvs, 2)); g.setIndex(idx); this.mesh = new Mesh(arrange(g), solid({ map, rough: 0.7 }, "paper")); this.pos = g.attributes.position as BufferAttribute; this.nor = g.attributes.normal as BufferAttribute; this.mesh.frustumCulled = false; this.mesh.castShadow = this.mesh.receiveShadow = true;
  }
  set(i: number, m: Matrix4) { const e = m.elements; Sheets.CORNERS.forEach(([a, b], k) => { const x = a * this.w, y = b * this.h; this.pos.setXYZ(i * 4 + k, e[0] * x + e[4] * y + e[12], e[1] * x + e[5] * y + e[13], e[2] * x + e[6] * y + e[14]); this.nor.setXYZ(i * 4 + k, e[8], e[9], e[10]); }); }
  flush() { this.pos.needsUpdate = this.nor.needsUpdate = true; }
}
export const storm: PlayMaker = (g: Game, place: Place): Play => {
  const N = 90, r = rng(11), paper = new Sheets(N, cv()), mesh = paper.mesh, o = new Object3D(), rd = place.plan.zones.rain as { from: number; to: number }; place.root.add(mesh); asMoving(mesh);
  const P = Array.from({ length: N }, () => ({ x: rd.from + 8 + r() * (rd.to - rd.from - 14), y: 0.02 + r() * 5, z: 178.6 + r() * 7, vx: 0, vy: 0, vz: 0, a: r() * 6, b: r() * 6, wa: 0, wb: 0, k: r() })); let said = false, wet = 0, t = 0;
  const cloud = place.plan.zones.cloud as { from: [number, number]; to: [number, number] };
  return {
    spots: [], dispose() { g.rain = 0; g.rider.bike.wet = 0; g.air.cloud = 0; },
    update(dt) {
      t += dt; const b = g.rider.bike, along = clamp((b.x - cloud.from[0]) + (b.z - cloud.from[1]), 0, 63) / 63, here = b.z > 130 ? along : 0;
      g.air.cloud = damp(g.air.cloud, smooth(0.05, 0.62, here), 1.4, dt); g.rain = damp(g.rain, smooth(0.45, 1, here), 0.7, dt); wet = Math.max(wet, damp(wet, g.rain, 0.35, dt)); b.wet = wet;
      if (!said && here > 0.75) { said = true; g.hud.say("Third year. Layoffs everywhere, and an internship was impossible to find."); }
      const near = Math.abs(b.x - 75) < 110 && b.z > 120; mesh.visible = near; if (!near) return;
      const gust = 1.2 + Math.sin(t * 0.5) * 0.9 + Math.sin(t * 1.31) * 0.6;
      P.forEach((p, i) => {
        const dx = p.x - b.x, dz = p.z - b.z, d2 = dx * dx + dz * dz, air = p.y > 0.03, sp = Math.abs(b.speed); let ax = (gust - p.vx) * (air ? 1.1 : 0), ay = -9.8 + (air ? clamp(-p.vy * 7.4, -4, 14) : 0), az = (Math.sin(t * 1.7 + p.k * 40) * 1.4 - p.vz) * (air ? 1.2 : 0);
        // the scooter throws them around
        if (d2 < 7 && sp > 2) { const k = (1 - d2 / 7) * sp; ax += (b.vx * 0.9 + dx * 2.4) * k * 0.32; az += (b.vz * 0.6 + dz * 3.2) * k * 0.32; ay += k * 3.4 * (0.4 + p.k); p.wa += (p.k - 0.5) * k * 2; p.wb += (0.6 - p.k) * k * 2; }
        if (!air && p.k > 0.72 && Math.sin(t * 0.31 + p.k * 90) > 0.985) { ay += 160 * dt * 60 * 0.12; p.wa += 3; }
        p.vx += ax * dt; p.vy += ay * dt; p.vz += az * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.a += p.wa * dt; p.b += p.wb * dt; p.wa *= 1 - dt * (air ? 0.7 : 9); p.wb *= 1 - dt * (air ? 0.7 : 9);
        if (air) { p.wa += Math.sin(t * 3 + p.k * 60) * dt * 5; p.wb += Math.cos(t * 2.3 + p.k * 50) * dt * 5; }
        if (p.y < 0.012 + p.k * 0.006) { p.y = 0.012 + p.k * 0.006; p.vy = 0; p.vx *= 1 - Math.min(1, dt * 12); p.vz *= 1 - Math.min(1, dt * 12); const q = Math.PI / 2; p.a = damp(p.a, Math.round((p.a - q) / Math.PI) * Math.PI + q, 12, dt); p.b = damp(p.b, Math.round(p.b / Math.PI) * Math.PI, 12, dt); }
        if (p.z < 178.2 || p.z > 185.8) { p.vz *= -0.4; p.z = clamp(p.z, 178.2, 185.8); } if (p.x > rd.to - 4) { p.x = rd.from + 6; p.y = 3 + p.k * 4; p.vy = 0; }
        o.position.set(p.x, p.y, p.z); o.rotation.set(p.a, p.b, p.k * 6, "XYZ"); o.updateMatrix(); paper.set(i, o.matrix);
      }); paper.flush();
    },
  };
};
