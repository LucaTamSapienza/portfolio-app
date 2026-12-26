// The highest flat place around a point that somebody small could sit on: the top of a wall, a pillar, a roof of a car.
import { Vector3, type Mesh, type Object3D } from "three/webgpu";

/** Heights of everything that is crossed by the vertical line through each of `points`, highest first, between `lo` and `hi`. */
export function above(root: Object3D, points: [number, number][], lo: number, hi: number): number[][] {
  const out: number[][] = points.map(() => []),
    v = [new Vector3(), new Vector3(), new Vector3()];
  let x0 = Infinity,
    x1 = -Infinity,
    z0 = Infinity,
    z1 = -Infinity;
  for (const [x, z] of points) {
    x0 = Math.min(x0, x);
    x1 = Math.max(x1, x);
    z0 = Math.min(z0, z);
    z1 = Math.max(z1, z);
  }
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    const m = o as Mesh;
    if (!m.isMesh || (m as any).isSkinnedMesh || (m as any).isInstancedMesh || m.userData.unseen) return;
    const g = m.geometry,
      P = g.attributes.position,
      I = g.index;
    if (!P || !I) return;
    // on a phone all the blocks of a street share one list, and each has a stretch of it (sweep.ts). Read whole for every block, a street was read
    // hundreds of times: six seconds without a frame in Safari. A block that is out of sight now is still there to sit on
    const from = g.drawRange.start,
      to = Math.min(I.count, from + g.drawRange.count),
      whole = !from && to === I.count,
      e = m.matrixWorld;
    if (whole) {
      if (!m.visible) return;
      g.boundingBox ?? g.computeBoundingBox();
      const b = g.boundingBox!.clone().applyMatrix4(e);
      if (b.max.x < x0 || b.min.x > x1 || b.max.z < z0 || b.min.z > z1 || b.max.y < lo || b.min.y > hi) return;
    } else {
      g.boundingSphere ?? g.computeBoundingSphere();
      const { center: c, radius: r } = g.boundingSphere!.clone().applyMatrix4(e);
      if (c.x + r < x0 || c.x - r > x1 || c.z + r < z0 || c.z - r > z1 || c.y + r < lo || c.y - r > hi) return;
    }
    const still = e.elements.every((q, i) => Math.abs(q - (i % 5 ? 0 : 1)) < 1e-6);
    for (let i = from; i < to; i += 3) {
      for (let k = 0; k < 3; k++) {
        v[k].fromBufferAttribute(P, I.getX(i + k));
        if (!still) v[k].applyMatrix4(e);
      }
      const [a, c, d] = v;
      if (Math.max(a.x, c.x, d.x) < x0 || Math.min(a.x, c.x, d.x) > x1 || Math.max(a.z, c.z, d.z) < z0 || Math.min(a.z, c.z, d.z) > z1)
        continue;
      const det = (c.x - a.x) * (d.z - a.z) - (d.x - a.x) * (c.z - a.z);
      if (Math.abs(det) < 1e-9) continue;
      points.forEach(([x, z], n) => {
        const s = ((x - a.x) * (d.z - a.z) - (d.x - a.x) * (z - a.z)) / det,
          t = ((c.x - a.x) * (z - a.z) - (x - a.x) * (c.z - a.z)) / det;
        if (s < -1e-4 || t < -1e-4 || s + t > 1.0001) return;
        const y = a.y + s * (c.y - a.y) + t * (d.y - a.y);
        if (y > lo && y < hi) out[n].push(y);
      });
    }
  });
  return out.map((l) => l.sort((a, b) => b - a));
}
/** Looks for a seat within `r` metres: at least a hand and a half wide on every side, the closest to where it was asked for. */
export function perch(root: Object3D, x: number, z: number, r: number, lo: number, hi: number, wide = 0.085): Vector3 | null {
  const at: [number, number][] = [],
    step = 0.06,
    n = Math.ceil(r / step),
    D = [
      [0, 0],
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ];
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) at.push([x + i * step, z + j * step]);
  const tops = above(
    root,
    at.flatMap(([a, b]) => D.map(([p, q]) => [a + p * wide, b + q * wide] as [number, number])),
    lo,
    hi,
  ).map((l) => l[0] ?? -Infinity);
  let best: Vector3 | null = null,
    score = Infinity;
  at.forEach(([a, b], i) => {
    const h = tops.slice(i * 5, i * 5 + 5),
      y = Math.max(...h),
      low = Math.min(...h);
    if (y - low > 0.03 || !isFinite(low)) return;
    const d = Math.hypot(a - x, b - z) - y * 0.5;
    if (d < score) {
      score = d;
      best = new Vector3(a, y, b);
    }
  });
  return best;
}
