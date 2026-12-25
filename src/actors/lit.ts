// How whoever moves is lit: six colours of soft light read from the place under his feet, a little late, as eyes are.
import { Color, type Light, type Mesh, type Object3D } from "three/webgpu";
import { bulbs } from "../core/bulbs.ts";
import { damp } from "../core/math.ts";
import { here, setLights, softly, tintOf, type Look, type Soft } from "../core/matter.ts";
import type { LevelInfo } from "../world/level.ts";
import type { Surround } from "../world/surround.ts";

/** Where the six colours are read from. */
export interface SoftLight { info: LevelInfo["probes"]; data: Uint32Array }
const twelve = () => Array.from({ length: 12 }, () => new Color());

export class ActorLight {
  /** +x -x +y -y +z -z near the ground, then the same higher up. */
  /** Lamps that come and go in this place. */
  extra: ((x: number, y: number, z: number, out: Color[]) => void) | null = null;
  private now = twelve(); private want = twelve();
  /** `sources`: the lights that reach whoever moves. Lamps overhead count here and nowhere else. */
  constructor(surround: Surround, sources: Light[]) { setLights(sources, surround.target.texture, surround.size, () => surround.blind); }
  /** A bounce card for whoever the picture is about: soft light only. */
  favour(o: Object3D, k = 1.7) { o.traverse((c) => { for (const m of [(c as Mesh).material].flat()) if (m) ((m.userData.look ??= {}) as Look).card = k; }); }

  update(dt: number, soft: SoftLight | null, x: number, z: number, y: number, open: number, lamp: Color, snap = false) {
    const W = this.want, t = 1 - open; bulbs.open = open; bulbs.stamp++; here.y = y; if (soft) { [here.low, here.high] = soft.info.heights; sample(soft, x, z, W); } else for (const w of W) w.setRGB(0, 0, 0); if (open > 0.02) this.extra?.(x, y, z, W);
    // inside, lit tiles on both sides, soot above and asphalt below
    for (let i = 0; i < 12; i++) { const c = i % 6, k = (c === 2 ? 0.26 : c === 3 ? 0.17 : 0.4) * t, w = W[i], n = this.now[i]; w.setRGB(w.r * open + lamp.r * k, w.g * open + lamp.g * k, w.b * open + lamp.b * k); if (snap) n.copy(w); else n.setRGB(damp(n.r, w.r, 9, dt), damp(n.g, w.g, 9, dt), damp(n.b, w.b, 9, dt)); tintOf(here, i, n.r, n.g, n.b); }
  }
}

const at = (d: Uint32Array, i: number, w: number, out: Color) => { const v = d[i], e = 2 ** ((v >>> 27) - 24) * w; out.r += (v & 511) * e; out.g += ((v >>> 9) & 511) * e; out.b += ((v >>> 18) & 511) * e; };
function sample({ info: p, data }: SoftLight, x: number, z: number, out: Color[]) {
  const u = Math.min(Math.max((x - p.x0) / p.step, 0), p.nx - 1.001), v = Math.min(Math.max((z - p.z0) / p.step, 0), p.nz - 1.001), i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, layer = p.nx * p.nz;
  for (let k = 0; k < 12; k++) { const c = out[k].setRGB(0, 0, 0), o = k * layer; at(data, o + j * p.nx + i, (1 - f) * (1 - g), c); at(data, o + j * p.nx + i + 1, f * (1 - g), c); at(data, o + (j + 1) * p.nx + i, (1 - f) * g, c); at(data, o + (j + 1) * p.nx + i + 1, f * g, c); }
}
/** The light of a place at a point, for whoever stays there. */
export function softAt(soft: SoftLight, x: number, y: number, z: number): Soft { const s = softly(), c = twelve(); sample(soft, x, z, c); c.forEach((q, i) => tintOf(s, i, q.r, q.g, q.b)); s.y = y; [s.low, s.high] = soft.info.heights; return s; }
/** The same for somebody who lies on the ground and looks up. */
export const above = (soft: SoftLight, x: number, z: number) => { const c = twelve(); sample(soft, x, z, c); return c[2].clone().multiplyScalar(1 / Math.PI); };
/** Average colour seen by somebody at a point who looks towards (dx, dz). */
export function facing(soft: SoftLight, x: number, z: number, dx: number, dz: number) {
  const c = twelve(); sample(soft, x, z, c); const a = c[dx > 0 ? 0 : 1], b = c[dz > 0 ? 4 : 5], l = dx * dx + dz * dz || 1;
  return a.clone().multiplyScalar((dx * dx) / l).add(b.clone().multiplyScalar((dz * dz) / l)).multiplyScalar(1 / Math.PI);
}
/** The light of a room as fur takes it: a bulb a metre away, on one side only, painted that side of her legs orange. No side much brighter than the
 *  others, and none so coloured that a grey hair stops being grey. */
export function calm(s: Soft): Soft {
  const L = (e: number[], k: number) => 0.2126 * e[k] + 0.7152 * e[k + 1] + 0.0722 * e[k + 2], all = s.at.flatMap((m) => [0, 3, 6].map((k) => L(m.elements, k))), most = (all.reduce((a, b) => a + b, 0) / all.length) * 1.35;
  for (const m of s.at) for (const k of [0, 3, 6]) { const e = m.elements, l = L(e, k) || 1e-6, red = e[k] / l, grey = red > 1.4 ? 1 - 0.4 / (red - 1) : 0, less = Math.min(1, most / l); for (let i = 0; i < 3; i++) e[k + i] = (e[k + i] * (1 - grey) + l * grey) * less; } return s;
}
