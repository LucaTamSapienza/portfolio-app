// The street lamps in the stones of a wet road that climbs. The picture of the street upside down (mirror.ts) is true at one height only:
// up a slope it goes out, and a road that shone on the square was brown cardboard ten metres later. So there the nearest lamps are worked out
// one by one: where each of them is, how much of it falls here, and which side of which stone throws it back at whoever rides.
import { Vector3, Vector4, type Camera } from "three/webgpu";
import * as TSL from "three/tsl";
import { bulbs } from "../core/bulbs.ts";
import { clamp } from "../core/math.ts";
import { LUMA } from "./street/surface.ts";

const { If, cameraPosition, cameraWorldMatrix, dot, float, max, min, normalWorldGeometry, normalize, positionWorld, uniform, vec3 } =
  TSL as any;
type N = any;

const MANY = 4;
const at = Array.from({ length: MANY }, () => uniform(new Vector4(0, -1e3, 0, 0.02))),
  light = Array.from({ length: MANY }, () => uniform(new Vector3()));
const ahead = new Vector3(),
  near: { i: number; d: number }[] = [];

/** Once a frame: which lamps count for whoever looks from here. Those behind him show him nothing. */
export function aim(camera: Camera) {
  const e = camera.matrixWorld.elements,
    { x, z } = ahead.set(-e[8], 0, -e[10]).normalize();
  near.length = 0;
  bulbs.list.forEach((l, i) => {
    if (l.on <= 0) return;
    const dx = l.at.x - e[12],
      dz = l.at.z - e[14],
      along = dx * x + dz * z;
    near.push({ i, d: Math.hypot(dx, dz) + Math.max(0, -along) * 3 });
  });
  near.sort((a, b) => a.d - b.d);
  const next = near[MANY]?.d ?? 1e3;
  for (let k = 0; k < MANY; k++) {
    const n = near[k],
      l = n && bulbs.list[n.i];
    if (!l) {
      (light[k].value as Vector3).set(0, 0, 0);
      continue;
    }
    // the one that is about to be left for another goes out slowly, or its streak would jump
    const w = l.on * bulbs.open * clamp((next - n.d) / (0.3 * next), 0, 1);
    (at[k].value as Vector4).set(l.at.x, l.at.y, l.at.z, l.r * l.r);
    (light[k].value as Vector3).set(l.light.r * w, l.light.g * w, l.light.b * w);
  }
}

/** What comes back from a wet stone: `n` is how it leans, as the eye sees it, `lobe` how rough it is to the fourth, `soft` the light that was baked here. */
export const streaks = (n: N, lobe: N, soft: N): N => {
  const v = normalize(cameraPosition.sub(positionWorld)).toVar(),
    up = n.transformDirection(cameraWorldMatrix).toVar(),
    lit = dot(soft, LUMA).toVar(),
    sum = vec3(0).toVar();
  for (let k = 0; k < MANY; k++) {
    const to = at[k].xyz.sub(positionWorld).toVar(),
      d2 = to.dot(to).max(0.3).toVar(),
      l = to.mul(d2.inverseSqrt()).toVar(),
      falls = light[k]
        .mul(max(l.dot(normalWorldGeometry), 0))
        .div(d2)
        .toVar();
    If(dot(falls, LUMA).greaterThan(1e-4), () => {
      const h = normalize(l.add(v)).toVar(),
        nh = up.dot(h).clamp(0, 1),
        lh = l.dot(h).max(0.08).toVar(),
        a = lobe.add(at[k].w.div(d2).mul(0.25)).toVar(),
        q = nh.mul(nh).mul(a.sub(1)).add(1);
      // the bake knows whether a wall stands between this stone and that lamp: where less light lies than the lamp alone would give, it does not get here
      sum.addAssign(
        falls
          .mul(a.div(q.mul(q).mul(Math.PI)))
          .mul(float(0.25).div(lh.mul(lh)))
          .mul(lh.oneMinus().pow(5).mul(0.97).add(0.03))
          .mul(min(lit.mul(1.2).div(dot(falls, LUMA)), 1)),
      );
    });
  }
  // held down as the lamps of the mirror are: past a point it is only white
  return sum.mul(float(7).div(max(max(sum.r, max(sum.g, sum.b)), 7)));
};
