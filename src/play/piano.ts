// The crossing outside the middle school. Its stripes are the white keys of a piano.
import { BoxGeometry, Mesh, MeshStandardNodeMaterial } from "three/webgpu";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { wrap } from "../core/math.ts";

const SCALE = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76];
export const piano: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.piano, z = place.plan.zones.piano as { half: number }, n = SCALE.length, half = z.half, w = (half * 2) / n, len = 4, sn = Math.sin(m.yaw), cs = Math.cos(m.yaw), y = place.ground.height(m.x, m.z), feet: Record<string, number> = {}; let said = false;
  // keys lie along the road; the lowest is on the rider's left
  const keys = SCALE.map((_, i) => { const u = half - (i + 0.5) * w, k = new Mesh(new BoxGeometry(w * 0.58, 0.012, len), new MeshStandardNodeMaterial({ color: 0xd8d5cb, roughness: 0.8 })); k.position.set(m.x + u * cs, y + 0.008, m.z - u * sn); k.rotation.y = m.yaw; k.receiveShadow = true; place.root.add(k); return { k, glow: 0 }; });
  const local = (x: number, zz: number) => { const dx = x - m.x, dz = zz - m.z; return { u: dx * cs - dz * sn, v: dx * sn + dz * cs }; };
  const press = (i: number, force: number) => { keys[i].glow = 1; g.sound.note(SCALE[i], force); if (!said) { said = true; g.hud.say("Middle school. I played the piano."); } };
  const foot = (id: string, x: number, zz: number, force: number) => { const { u, v } = local(x, zz), i = Math.abs(v) < len / 2 && Math.abs(u) < half ? Math.min(n - 1, Math.floor((half - u) / w)) : -1; if (i >= 0 && feet[id] !== i) press(i, force); feet[id] = i; };
  const tap = g.input.on("tap", () => { const c = g.rig.camera, d = { x: g.input.pointer.nx, y: g.input.pointer.ny }; void c; void d; });
  return {
    spots: [], dispose: tap,
    update(dt) {
      const r = g.rider, b = r.bike, h = b.spec.wheelbase / 2, s = Math.sin(b.yaw), c = Math.cos(b.yaw), f = Math.min(1, 0.45 + Math.abs(b.speed) * 0.05);
      if (r.mode === "ride" || Math.abs(b.speed) > 0.1) { foot("front", b.x + s * h, b.z + c * h, f); foot("rear", b.x - s * h, b.z - c * h, f * 0.8); }
      if (r.mode === "walk") { const st = Math.floor(r.step / 0.72), side = st % 2 ? 0.1 : -0.1; if (feet.step !== st) { feet.step = st; feet.left = -2; } foot("left", r.x + Math.cos(r.yaw) * side, r.z - Math.sin(r.yaw) * side, 0.6); if (r.cat.out) for (const [k, o] of [["c1", 0.12], ["c2", -0.12]] as const) foot(k, r.cat.x + Math.sin(r.cat.yaw) * o, r.cat.z + Math.cos(r.cat.yaw) * o, 0.35); }
      for (const k of keys) if (k.glow > 0) { k.glow = Math.max(0, k.glow - dt * 1.8); (k.k.material as MeshStandardNodeMaterial).emissive.setRGB(1, 0.72, 0.38).multiplyScalar(k.glow * 0.9); }
      void wrap;
    },
  };
};
