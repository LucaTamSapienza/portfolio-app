// How whoever moves is lit: six colours of soft light read from the place under his feet, a little late, as eyes are.
import { Color, type Light, type Mesh, type Object3D } from "three/webgpu";
import { bulbs } from "../core/bulbs.ts";
import { damp } from "../core/math.ts";
import { here, setLights, softly, tintOf, type Look, type Soft } from "../core/matter.ts";
import type { LevelInfo } from "../world/level.ts";
import type { Surround } from "../world/surround.ts";

/** Where the six colours are read from. */
export interface SoftLight {
  info: LevelInfo["probes"];
  data: Uint32Array;
}
const twelve = () => Array.from({ length: 12 }, () => new Color());

export class ActorLight {
  /** +x -x +y -y +z -z near the ground, then the same higher up. */
  /** Lamps that come and go in this place. */
  extra: ((x: number, y: number, z: number, out: Color[]) => void) | null = null;
  /** What stands near and gives back light without being a lamp: a lit marble, a floodlit wall. Written by whoever knows where he is (cast.ts). */
  mood: ((x: number, z: number, out: Color[]) => number) | null = null;
  private now = twelve();
  private want = twelve();
  /** How much of that he gets where he stands, 0 to 1: the loose fibres on his outline take it before the cloth does (cloths.ts). */
  halo = 0;
  /** The same for whoever goes past something as tall as a hill and lit from top to bottom: all that is black on him gets an edge on that side, his scooter too. Written with `mood`. */
  hem = 0;
  /** The most soft light he gets from one side. A black scooter that rides two metres from a street lamp by night was a brown one, as if it came out of the mud: eyes give up
   *  the lamp and keep him dark, as he is everywhere else. */
  most = Infinity;
  /** `sources`: the lights that reach whoever moves. Lamps overhead count here and nowhere else. */
  constructor(surround: Surround, sources: Light[]) {
    setLights(sources, surround.target.texture, surround.size, () => surround.blind);
  }
  /** A bounce card for whoever the picture is about: soft light only. */
  favour(o: Object3D, k = 1.7) {
    o.traverse((c) => {
      for (const m of [(c as Mesh).material].flat()) if (m) ((m.userData.look ??= {}) as Look).card = k;
    });
  }

  update(dt: number, soft: SoftLight | null, x: number, z: number, y: number, open: number, lamp: Color, snap = false) {
    const W = this.want,
      t = 1 - open;
    bulbs.open = open;
    bulbs.stamp++;
    here.y = y;
    if (soft) {
      [here.low, here.high] = soft.info.heights;
      sample(soft, x, z, W);
      if (this.most < 1e3) for (const w of W) w.multiplyScalar(1 / Math.hypot(1, (0.2126 * w.r + 0.7152 * w.g + 0.0722 * w.b) / this.most));
    } else for (const w of W) w.setRGB(0, 0, 0);
    this.halo = this.hem = 0;
    if (open > 0.02) {
      this.extra?.(x, y, z, W);
      this.halo = this.mood?.(x, z, W) ?? 0;
    }
    // inside, lit tiles on both sides, soot above and asphalt below
    for (let i = 0; i < 12; i++) {
      const c = i % 6,
        k = (c === 2 ? 0.26 : c === 3 ? 0.17 : 0.4) * t,
        w = W[i],
        n = this.now[i];
      w.setRGB(w.r * open + lamp.r * k, w.g * open + lamp.g * k, w.b * open + lamp.b * k);
      if (snap) n.copy(w);
      else n.setRGB(damp(n.r, w.r, 9, dt), damp(n.g, w.g, 9, dt), damp(n.b, w.b, 9, dt));
      tintOf(here, i, n.r, n.g, n.b);
    }
  }
}

/** Something big and bright near by, so big that it has no shadow: `x z` where it stands, `reach` metres in which it goes from all to nothing.
 *  `warm` is what it gives to the side that looks at it, `sky` what the air gives to shoulders: both in parts of the light that is there already,
 *  so that at every hour he stays under what lights him and not over it. */
export interface Glow {
  x: number;
  z: number;
  near: number;
  reach: number;
  warm: readonly [number, number, number];
  sky: readonly [number, number, number];
}
export function shineOn(g: Glow, x: number, z: number, out: Color[]) {
  const dx = g.x - x,
    dz = g.z - z,
    d = Math.hypot(dx, dz) || 1,
    k = Math.min(1, Math.max(0, (g.reach - d) / (g.reach - g.near)));
  if (k <= 0) return 0;
  let l = 0;
  for (const c of out) l += (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b) / 12;
  const give = (i: number, w: number, c: readonly [number, number, number]) => {
    if (w > 0)
      for (const h of [0, 6]) {
        const o = out[i + h];
        o.r += l * w * c[0];
        o.g += l * w * c[1];
        o.b += l * w * c[2];
      }
  };
  give(dx > 0 ? 0 : 1, (Math.abs(dx) / d) * k, g.warm);
  give(dz > 0 ? 4 : 5, (Math.abs(dz) / d) * k, g.warm);
  give(2, k, g.sky);
  return k;
}

const at = (d: Uint32Array, i: number, w: number, out: Color) => {
  const v = d[i],
    e = 2 ** ((v >>> 27) - 24) * w;
  out.r += (v & 511) * e;
  out.g += ((v >>> 9) & 511) * e;
  out.b += ((v >>> 18) & 511) * e;
};
function sample({ info: p, data }: SoftLight, x: number, z: number, out: Color[]) {
  const u = Math.min(Math.max((x - p.x0) / p.step, 0), p.nx - 1.001),
    v = Math.min(Math.max((z - p.z0) / p.step, 0), p.nz - 1.001),
    i = Math.floor(u),
    j = Math.floor(v),
    f = u - i,
    g = v - j,
    layer = p.nx * p.nz;
  for (let k = 0; k < 12; k++) {
    const c = out[k].setRGB(0, 0, 0),
      o = k * layer;
    at(data, o + j * p.nx + i, (1 - f) * (1 - g), c);
    at(data, o + j * p.nx + i + 1, f * (1 - g), c);
    at(data, o + (j + 1) * p.nx + i, (1 - f) * g, c);
    at(data, o + (j + 1) * p.nx + i + 1, f * g, c);
  }
}
/** The light of a place at a point, for whoever stays there. */
export function softAt(soft: SoftLight, x: number, y: number, z: number): Soft {
  const s = softly(),
    c = twelve();
  sample(soft, x, z, c);
  c.forEach((q, i) => tintOf(s, i, q.r, q.g, q.b));
  s.y = y;
  [s.low, s.high] = soft.info.heights;
  return s;
}
/** The same for somebody who lies on the ground and looks up. */
export const above = (soft: SoftLight, x: number, z: number) => {
  const c = twelve();
  sample(soft, x, z, c);
  return c[2].clone().multiplyScalar(1 / Math.PI);
};
/** Average colour seen by somebody at a point who looks towards (dx, dz). */
export function facing(soft: SoftLight, x: number, z: number, dx: number, dz: number) {
  const c = twelve();
  sample(soft, x, z, c);
  const a = c[dx > 0 ? 0 : 1],
    b = c[dz > 0 ? 4 : 5],
    l = dx * dx + dz * dz || 1;
  return a
    .clone()
    .multiplyScalar((dx * dx) / l)
    .add(b.clone().multiplyScalar((dz * dz) / l))
    .multiplyScalar(1 / Math.PI);
}
/** The light of a bulb as the eye that lives under it sees it. */
const WARM = [1.14, 0.98, 0.79];
/** The light of a room as fur takes it: no side is so coloured that a grey hair stops being grey. Done once to every reading of the room: again on what is calm already,
 *  frame after frame, it ended with no colour at all, and she was grey in front of a yellow wall. */
const done = new WeakMap<Soft, number>();
export function calm(s: Soft): Soft {
  let sum = 0;
  for (const m of s.at) for (const v of m.elements) sum += v;
  if (done.get(s) === sum) return s;
  const L = (e: number[], k: number) => 0.2126 * e[k] + 0.7152 * e[k + 1] + 0.0722 * e[k + 2];
  for (const m of s.at)
    for (const k of [0, 3, 6]) {
      const e = m.elements,
        l = L(e, k);
      WARM.forEach((w, i) => {
        e[k + i] = Math.min(e[k + i], l * w * 1.12) * 0.25 + l * w * 0.75;
      });
    }
  sum = 0;
  for (const m of s.at) for (const v of m.elements) sum += v;
  done.set(s, sum);
  return s;
}
