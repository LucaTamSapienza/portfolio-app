// The strap round her neck. It used to move with the bones, like a skin of its own, and wherever the neck folded more than the
// average of its bones it stood off like a hoop on a barrel. Now it is laid again at every frame on the neck as it is at that moment:
// a ring of points of her skin, found once, followed wherever they go. The bell hangs from the lowest one.
import { BufferAttribute, BufferGeometry, Matrix4, Mesh, Ray, Vector3, type Bone, type Material, type Object3D, type SkinnedMesh } from "three/webgpu";

/** A point inside the neck and the way the neck goes, nose first, in the pose she was made in. Then metres: half the strap, its thickness, the air under it. */
const O = new Vector3(0, 0.236, 0.176), N = new Vector3(0, 0.6, 0.8).normalize(), HALF = 0.0044, THICK = 0.0021, AIR = 0.0003;
/** Across the strap: rounded shoulders, open where it touches her. */
const PROFILE = [[-1, 0], [-1, 0.6], [-0.72, 1], [0.72, 1], [1, 0.6], [1, 0]] as const, M = PROFILE.length;

export class Collar {
  readonly strap: Mesh; readonly bell: Mesh | null = null; private from: { v: [number, number, number]; w: [number, number, number] }[] = []; private used = new Map<number, Vector3>(); private at: Vector3[]; private out: Vector3[]; private pos: Float32Array; private nor: Float32Array; private back = new Matrix4();
  /** Looks for the skin under the strap, and takes the place of the two pieces that came with her. `n`: pieces round the neck. */
  static on(cat: Object3D, body: SkinnedMesh, n: number): Collar | null { let strap: SkinnedMesh | null = null, bell: SkinnedMesh | null = null; cat.traverse((o) => { const m = o as SkinnedMesh; if (!m.isMesh) return; const k = (m.material as Material).name; if (/^collar/.test(k) || /^collar/.test(m.name)) strap ??= m; else if (/^bell/.test(k) || /^bell/.test(m.name)) bell ??= m; }); if (!strap) return null; const c = new Collar(cat, body, strap, bell, n); return c.from.length === n ? c : null; }
  private constructor(private cat: Object3D, private body: SkinnedMesh, strap: SkinnedMesh, bell: SkinnedMesh | null, private n: number) {
    const g = body.geometry, P = g.attributes.position, I = g.index!, side = new Vector3(1, 0, 0), down = new Vector3().crossVectors(N, side), a = new Vector3(), b = new Vector3(), c = new Vector3(), hit = new Vector3(), ray = new Ray(O.clone()); if (down.y > 0) down.negate();
    const near: number[] = []; for (let i = 0; i < I.count; i += 3) if (a.fromBufferAttribute(P, I.getX(i)).distanceTo(O) < 0.1) near.push(i);
    for (let j = 0; j < n; j++) {
      const t = (2 * Math.PI * j) / n; ray.direction.copy(side).multiplyScalar(Math.cos(t)).addScaledVector(down, Math.sin(t)); let far = 0, best: (typeof this.from)[number] | null = null;
      for (const i of near) { const v: [number, number, number] = [I.getX(i), I.getX(i + 1), I.getX(i + 2)]; a.fromBufferAttribute(P, v[0]); b.fromBufferAttribute(P, v[1]); c.fromBufferAttribute(P, v[2]); if (!ray.intersectTriangle(a, b, c, false, hit)) continue; const r = hit.distanceTo(O); if (r <= far) continue; far = r; const e = b.clone().sub(a), f = c.clone().sub(a), h = hit.clone().sub(a), d00 = e.dot(e), d01 = e.dot(f), d11 = f.dot(f), d20 = h.dot(e), d21 = h.dot(f), q = d00 * d11 - d01 * d01, y = (d11 * d20 - d01 * d21) / q, z = (d00 * d21 - d01 * d20) / q; best = { v, w: [1 - y - z, y, z] }; }
      if (best) { this.from.push(best); for (const i of best.v) this.used.set(i, new Vector3()); }
    }
    this.at = Array.from({ length: n }, () => new Vector3()); this.out = this.at.map(() => new Vector3()); this.pos = new Float32Array((n + 1) * M * 3); this.nor = new Float32Array((n + 1) * M * 3); const uv: number[] = [], idx: number[] = [];
    for (let j = 0; j <= n; j++) for (let k = 0; k < M; k++) uv.push((j / n) * 12, k / (M - 1)); for (let j = 0; j < n; j++) for (let k = 0; k < M - 1; k++) { const p = j * M + k, q = p + M; idx.push(p, q, q + 1, p, q + 1, p + 1); }
    const s = new BufferGeometry(); s.setAttribute("position", new BufferAttribute(this.pos, 3)); s.setAttribute("normal", new BufferAttribute(this.nor, 3)); s.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2)); s.setIndex(idx); this.strap = new Mesh(s, strap.material); this.strap.name = "strap"; if (this.from.length < n) return; strap.removeFromParent(); cat.add(this.strap);
    if (bell) { // its ring is its origin
      const q = new BufferGeometry(), B = bell.geometry; for (const k of ["position", "normal", "uv"]) if (B.attributes[k]) { const A = B.attributes[k], z = A.itemSize, o = new Float32Array(A.count * z); for (let i = 0; i < A.count; i++) for (let e = 0; e < z; e++) o[i * z + e] = A.getComponent(i, e); q.setAttribute(k, new BufferAttribute(o, z)); } q.setIndex(B.index); q.computeBoundingBox(); const x = q.boundingBox!, top = q.attributes.position; let z = 0, m = 0; for (let i = 0; i < top.count; i++) if (top.getY(i) > x.max.y - 0.0064) { z += top.getZ(i); m++; } q.translate(-(x.min.x + x.max.x) / 2, -x.max.y, -z / m); this.bell = new Mesh(q, bell.material); this.bell.name = "bell"; bell.removeFromParent(); cat.add(this.bell);
    }
  }
  /** After her bones have moved. */
  lay() {
    const { n, at, out, body, cat } = this; if (!this.strap.visible) return; cat.updateWorldMatrix(true, false); this.back.copy(cat.matrixWorld).invert(); for (const b of body.skeleton.bones as Bone[]) if (b.parent && !(b.parent as Bone).isBone) b.updateWorldMatrix(true, true); body.updateWorldMatrix(true, false); const P = body.geometry.attributes.position;
    for (const [i, v] of this.used) body.applyBoneTransform(i, v.fromBufferAttribute(P, i)).applyMatrix4(body.matrixWorld).applyMatrix4(this.back);
    const mid = MID.set(0, 0, 0); this.from.forEach(({ v, w }, j) => { at[j].set(0, 0, 0); for (let k = 0; k < 3; k++) at[j].addScaledVector(this.used.get(v[k])!, w[k]); mid.addScaledVector(at[j], 1 / n); });
    // leather does not follow every fold: a line through the neighbours, and never under the skin
    const turn = (j: number) => (j + n) % n, wide = Math.round(n / 24) * 2, was = at.map((p) => p.distanceTo(mid)); for (let pass = 0; pass < 2; pass++) { const old = at.map((p) => p.clone()); for (let j = 0; j < n; j++) { let t = 0; at[j].set(0, 0, 0); for (let k = -wide; k <= wide; k++) { const g = Math.exp(-2 * (k / wide) ** 2); at[j].addScaledVector(old[turn(j + k)], g); t += g; } at[j].divideScalar(t); } }
    let low = 0; for (let j = 0; j < n; j++) { const l = at[j].distanceTo(mid), k = Math.max(l, was[j] - 0.0002) / l; at[j].sub(mid).multiplyScalar(k).add(mid); if (at[j].y < at[low].y) low = j; }
    for (let j = 0; j < n; j++) { const run = RUN.subVectors(at[turn(j + 1)], at[turn(j - 1)]).normalize(), o = out[j].subVectors(at[j], mid); o.addScaledVector(run, -o.dot(run)).normalize(); }
    const { pos, nor } = this; for (let j = 0; j <= n; j++) {
      const q = turn(j % n), run = RUN.subVectors(at[turn(q + 1)], at[turn(q - 1)]).normalize(), o = out[q], w = WIDE.crossVectors(run, o); if (w.z + w.y < 0) w.negate();
      for (let k = 0; k < M; k++) { const [x, t] = PROFILE[k], e = (j * M + k) * 3, r = AIR + t * THICK; pos[e] = at[q].x + o.x * r + w.x * x * HALF; pos[e + 1] = at[q].y + o.y * r + w.y * x * HALF; pos[e + 2] = at[q].z + o.z * r + w.z * x * HALF; const s = Math.abs(x) === 1 ? (t ? 0.7 : 1) * x : 0.25 * x, u = Math.sqrt(1 - Math.min(1, s * s)); NOR.copy(o).multiplyScalar(u).addScaledVector(w, s); this.put(j * M + k, NOR); }
    }
    const g = this.strap.geometry; g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true; void nor; if (this.bell) this.bell.position.copy(at[low]).addScaledVector(out[low], THICK * 0.6).y += 0.0015;
  }
  /** The common shader keeps its normals in sixteen bits (core/matter.ts). */
  private put(i: number, v: Vector3) { this.strap.geometry.attributes.normal.setXYZ(i, v.x, v.y, v.z); }
}
const MID = new Vector3(), RUN = new Vector3(), WIDE = new Vector3(), NOR = new Vector3();
