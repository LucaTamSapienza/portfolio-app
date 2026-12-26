// A shirt on somebody who throws is pulled: from the armpit of the arm that goes up run the folds, down across the back and into the other flank, the shoulder
// blade pushes from inside and the hem climbs on that side. The cloth that fell on him in the pose knew the pose, not the pull, and from behind he was a tube with
// two balls on it. Everything here is written in the frame of who throws, in the pose, and carried back to the cloth.
import { Matrix4, Vector3, type BufferAttribute, type Material, type Object3D, type SkinnedMesh } from "three/webgpu";
import { clamp, smooth } from "../../core/math.ts";
import type { Falls } from "./cloth.ts";

/** Where a fold is pinched and where it dies, seen from behind (x to his left, y up, metres), how high and how wide it is, millimetres. */
type Ridge = readonly [number, number, number, number, number, number];
export interface Pull {
  ridges: readonly Ridge[];
  /** The shoulder blade: where, and how far out. */ blade: readonly [number, number, number];
  /** How much the hem climbs on his right and on his left. */ hem: readonly [number, number];
  /** How much of what sticks out of the shoulders stays. */ ball: number;
}
export const AIM: Pull = {
  ridges: [
    [-0.162, 1.372, 0.03, 1.215, 8, 15],
    [-0.168, 1.335, -0.045, 1.12, 9.5, 16],
    [-0.172, 1.3, -0.118, 1.07, 8, 14],
    [0.165, 1.365, 0.04, 1.265, 6.5, 13],
    [0.17, 1.325, 0.075, 1.13, 8, 15],
    [-0.215, 1.468, -0.085, 1.418, 7, 13],
    [-0.21, 1.425, -0.06, 1.362, 8, 14],
    [0.21, 1.452, 0.1, 1.402, 6, 13],
    [-0.165, 1.503, -0.07, 1.497, 5, 11],
    [0.115, 1.062, -0.07, 1.028, 7, 15],
    [-0.13, 1.045, 0.02, 1.072, 6, 13],
  ],
  blade: [-0.098, 1.392, 9],
  hem: [0.022, 0.004],
  ball: 0.62,
};
export const UP: Pull = {
  ridges: [
    [-0.178, 1.435, 0.075, 1.262, 8.5, 15],
    [-0.176, 1.395, 0.0, 1.13, 10.5, 16],
    [-0.178, 1.345, -0.095, 1.085, 9, 15],
    [0.172, 1.33, 0.05, 1.19, 8, 15],
    [0.175, 1.285, 0.098, 1.1, 7, 14],
    [-0.17, 1.535, -0.085, 1.492, 8, 11],
    [-0.185, 1.5, -0.075, 1.452, 8, 12],
    [0.12, 1.085, -0.05, 1.052, 6, 14],
  ],
  blade: [-0.118, 1.425, 14],
  hem: [0.046, 0.012],
  ball: 0.8,
};

function high(x: number, y: number, p: Pull) {
  let h = 0;
  for (const [i, [x0, y0, x1, y1, up, wide]] of p.ridges.entries()) {
    const dx = x1 - x0,
      dy = y1 - y0,
      l2 = dx * dx + dy * dy,
      t = ((x - x0) * dx + (y - y0) * dy) / l2;
    if (t < -0.2 || t > 1.15) continue;
    const l = Math.sqrt(l2),
      off = ((x - x0) * dy - (y - y0) * dx) / l + 0.011 * Math.sin(Math.PI * clamp(t, 0, 1)) * (i % 2 ? 1 : -1),
      q = off / ((wide / 1000) * (0.72 + 0.7 * clamp(t, 0, 1)));
    h +=
      (up / 1000) *
      smooth(-0.18, 0.16, t) *
      smooth(1.12, 0.35, t) *
      (Math.exp(-q * q) - 0.5 * Math.exp(-((q - 1.75) ** 2)) - 0.35 * Math.exp(-((q + 1.8) ** 2)));
  }
  const [bx, by, out] = p.blade,
    d = ((x - bx) ** 2 + ((y - by) * 0.8) ** 2) / 0.055 ** 2;
  return h + (out / 1000) * Math.exp(-d);
}

/** What the pull does to this cloth in the pose it has now: how far every point goes, where it looks and how dark it gets, in the frame the cloth is stored in. */
export function pulled(m: SkinnedMesh, frame: Object3D, f: Falls, p: Pull) {
  const { skinIndex: J, skinWeight: W } = m.geometry.attributes as Record<string, BufferAttribute>,
    { bones, boneInverses } = m.skeleton,
    n = J.count,
    to = new Float32Array(n * 3),
    turn = new Float32Array(n * 3),
    ink = new Float32Array(n).fill(1),
    sum = new Matrix4(),
    one = new Matrix4(),
    into = new Matrix4().copy(frame.matrixWorld).invert(),
    v = new Vector3(),
    q = new Vector3(),
    was = new Vector3(),
    E = 0.004;
  const each = bones.map((b, i) => new Matrix4().multiplyMatrices(b.matrixWorld, boneInverses[i]).premultiply(into).elements);
  for (let i = 0; i < n; i++) {
    sum.elements.fill(0);
    let all = 0;
    for (let k = 0; k < 4; k++) {
      const w = W.getComponent(i, k);
      if (!w) continue;
      all += w;
      const e = each[J.getComponent(i, k)];
      for (let c = 0; c < 16; c++) sum.elements[c] += e[c] * w;
    }
    for (let c = 0; c < 16; c++) sum.elements[c] /= all || 1;
    f.point(i, was, q);
    v.copy(was).applyMatrix4(sum);
    q.transformDirection(sum);
    const { x, y } = v,
      back = smooth(0.12, -0.45, q.z) * smooth(0.14, 0.06, v.z),
      h = high(x, y, p) * back;
    const gx = ((high(x + E, y, p) - high(x - E, y, p)) / (2 * E)) * back,
      gy = ((high(x, y + E, p) - high(x, y - E, p)) / (2 * E)) * back;
    v.addScaledVector(q, h);
    const side = smooth(0.13, -0.15, x),
      climb = (p.hem[0] * side + p.hem[1] * (1 - side)) * smooth(1.3, 1.02, y) * (Math.abs(x) < 0.26 ? 1 : 0) * (v.z < 0.22 ? 1 : 0);
    v.y += climb;
    v.addScaledVector(q, 0.22 * climb * smooth(0.99, 1.06, y) * smooth(1.2, 1.1, y));
    const wide = Math.abs(x),
      more = (wide - 0.178) * (1 - p.ball) * smooth(1.26, 1.36, y) * smooth(0.15, 0.05, v.z);
    if (more > 0) v.x -= Math.sign(x) * more;
    v.applyMatrix4(one.copy(sum).invert()).sub(was);
    to.set([v.x, v.y, v.z], i * 3);
    // the way the cloth looks follows the slope of what was put on it
    was
      .set(q.x - gx, q.y - gy, q.z)
      .normalize()
      .transformDirection(one);
    turn.set([was.x, was.y, was.z], i * 3);
    ink[i] = 0.9 * clamp(1 + h * 70, 0.45, 1.11);
  }
  return { to, turn, ink };
}
/** How far from the bones a sleeve can be, from the shoulder (0) to the elbow (1) and to the wrist (2). */
const SLEEVE = [
  [0.4, 0.13],
  [0.6, 0.088],
  [0.8, 0.07],
  [1, 0.056],
  [1.5, 0.05],
  [2, 0.044],
] as const;
/** The arm that kept the ball company opens when the ball has gone, but the cloth had fallen on it bent: two ends of sleeve stood in the air like torn paper. Whatever is further
 *  from the bones than a sleeve can be comes back to it, and looks away from the arm. `arm`: shoulder, elbow and wrist, in the world. */
function tucked(m: SkinnedMesh, frame: Object3D, f: Falls, arm: readonly Vector3[]) {
  const { skinIndex: J, skinWeight: W } = m.geometry.attributes as Record<string, BufferAttribute>,
    { bones, boneInverses } = m.skeleton,
    n = J.count,
    to = new Float32Array(n * 3),
    turn = new Float32Array(n * 3),
    how = new Float32Array(n),
    sum = new Matrix4(),
    into = new Matrix4().copy(frame.matrixWorld).invert(),
    v = new Vector3(),
    q = new Vector3(),
    was = new Vector3(),
    near = new Vector3(),
    best = new Vector3(),
    d = new Vector3();
  const each = bones.map((b, i) => new Matrix4().multiplyMatrices(b.matrixWorld, boneInverses[i]).premultiply(into).elements),
    limb = bones.map((b) => /^(upperarm|lowerarm|hand|clavicle).*_l$/.test(b.name)),
    [a, b, c] = arm.map((p) => p.clone().applyMatrix4(into));
  for (let i = 0; i < n; i++) {
    sum.elements.fill(0);
    let all = 0,
      on = 0;
    for (let k = 0; k < 4; k++) {
      const w = W.getComponent(i, k);
      if (!w) continue;
      all += w;
      const j = J.getComponent(i, k);
      if (limb[j]) on += w;
      const e = each[j];
      for (let c = 0; c < 16; c++) sum.elements[c] += e[c] * w;
    }
    if (on < 0.5 * all) continue;
    for (let c = 0; c < 16; c++) sum.elements[c] /= all || 1;
    f.point(i, was, q);
    v.copy(was).applyMatrix4(sum);
    let t = 0,
      r = 9;
    for (const [s, [p, e]] of [
      [a, b],
      [b, c],
    ].entries()) {
      d.subVectors(e, p);
      const k = clamp(near.subVectors(v, p).dot(d) / d.lengthSq(), 0, 1);
      near.copy(p).addScaledVector(d, k);
      const l = near.distanceTo(v);
      if (l < r) {
        r = l;
        t = s + k;
        best.copy(near);
      }
    }
    if (t < 0.4) continue;
    const j = Math.max(
        1,
        SLEEVE.findIndex(([k]) => k >= t),
      ),
      [t0, r0] = SLEEVE[j - 1],
      [t1, r1] = SLEEVE[j],
      wide = r0 + ((r1 - r0) * (t - t0)) / (t1 - t0);
    if (r <= wide) continue;
    const back = (wide + (r - wide) * 0.1) / r;
    q.subVectors(v, best).normalize();
    v.sub(best).multiplyScalar(back).add(best);
    sum.invert();
    v.applyMatrix4(sum).sub(was);
    to.set([v.x, v.y, v.z], i * 3);
    q.transformDirection(sum);
    turn.set([q.x, q.y, q.z], i * 3);
    how[i] = smooth(0, 0.02, r - wide);
  }
  return { to, turn, how };
}
/** The suits of the throw, once: `pose` puts him where the ball is held (0) and where it has just gone (1), `open` does what he does then with the other arm, and says where it is. */
export function strain(falls: Falls[], frame: Object3D, pose: (k: 0 | 1) => void, open: () => readonly Vector3[]) {
  for (const f of falls) {
    const m = f.mesh as SkinnedMesh;
    if (!/^knit/.test((m.material as Material).name) || !m.isSkinnedMesh) continue;
    f.set([0, 0, 0]);
    pose(0);
    const a = pulled(m, frame, f, AIM);
    f.set([0, 1, 0]);
    pose(1);
    const b = pulled(m, frame, f, UP);
    f.pull(a, b);
    f.set([0, 1, 0]);
    const arm = open();
    f.tuck(1, tucked(m, frame, f, arm));
  }
}
