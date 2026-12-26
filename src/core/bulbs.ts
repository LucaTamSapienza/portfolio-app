// The glass of a street lamp: small, and by far the brightest thing around. The live cube is a few hundred pixels wide and
// loses it, so whatever shines is told where its two nearest lamps are, and draws their glint by itself.
import { Vector3, Vector4, type Color, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";
import { knob } from "./family.ts";
import { clamp } from "./math.ts";

const { exp, max, positionWorld } = TSL as any;
type N = any;

export interface Bulb {
  at: Vector3;
  /** Radius of the glass. */ r: number;
  /** Its light one metre away. */ light: Color;
  /** From 0, off, to 1. */ on: number;
}
/** The lamps of the place where the ride is, and how much of that place one sees from here: nothing, deep in a tunnel. */
export const bulbs = { list: [] as Bulb[], open: 1, stamp: 0 };

interface Pair {
  stamp: number;
  at: [Vector4, Vector4];
  light: [Vector3, Vector3];
}
const pairs = new WeakMap<Object3D, Pair>();
const pair = (o: Object3D) => {
  let p = pairs.get(o);
  if (!p) pairs.set(o, (p = { stamp: -1, at: [new Vector4(), new Vector4()], light: [new Vector3(), new Vector3()] }));
  if (p.stamp === bulbs.stamp) return p;
  p.stamp = bulbs.stamp;
  const e = o.matrixWorld.elements;
  let a = -1,
    b = -1,
    da = 1e9,
    db = 1e9,
    dc = 1e9;
  bulbs.list.forEach((l, i) => {
    if (l.on <= 0) return;
    const d = Math.hypot(l.at.x - e[12], l.at.y - e[13], l.at.z - e[14]);
    if (d < da) {
      dc = db;
      db = da;
      b = a;
      da = d;
      a = i;
    } else if (d < db) {
      dc = db;
      db = d;
      b = i;
    } else if (d < dc) dc = d;
  });
  // the one that is about to be left for a third goes out slowly, or its glint would jump
  for (const [k, i, d] of [
    [0, a, da],
    [1, b, db],
  ]) {
    const l = bulbs.list[i],
      w = l ? (l.on * bulbs.open * clamp((dc - d) / (0.25 * dc), 0, 1)) / Math.PI : 0;
    if (l) {
      p.at[k].set(l.at.x, l.at.y, l.at.z, l.r * l.r);
      p.light[k].set(l.light.r * w, l.light.g * w, l.light.b * w);
    } else p.light[k].set(0, 0, 0);
  }
  return p;
};
const at = [0, 1].map((k) => knob(new Vector4(0, 1e4, 0, 0.01), (_, o) => pair(o).at[k])),
  light = [0, 1].map((k) => knob(new Vector3(), (_, o) => pair(o).light[k]));

/** What somebody who looks along `dir`, off a surface this rough, sees of the two lamps: their glass, as wide as the roughness makes it. */
export const glint = (dir: N, rough: N): N => {
  const lobe = max(rough, 0.045).pow(4),
    one = (k: number) => {
      const to = at[k].xyz.sub(positionWorld).toVar(),
        far = max(to.dot(to), 0.05).toVar(),
        wide = lobe.add(at[k].w.div(far)).toVar();
      return light[k].mul(exp(dir.dot(to.mul(far.inverseSqrt())).sub(1).mul(2).div(wide)).div(wide.mul(far)));
    };
  return one(0).add(one(1));
};
