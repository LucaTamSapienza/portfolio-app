// Her bell. The strap that holds it is lost in the fur, as in every photograph of her: what one sees is a silver ball on her throat.
// It hangs from a ring of points of her skin, found once and followed wherever her neck goes, at the lowest of them.
import { BufferAttribute, BufferGeometry, Matrix4, Mesh, Ray, Vector3, type Bone, type Material, type Object3D, type SkinnedMesh } from "three/webgpu";

/** A point inside the neck and the way the neck goes, nose first, in the pose she was made in. Then the thickness of the coat it rests on, metres. */
const O = new Vector3(0, 0.236, 0.176), N = new Vector3(0, 0.6, 0.8).normalize(), COAT = 0.0052, ROUND = 24;

export class Bell {
  readonly mesh: Mesh; private from: { v: [number, number, number]; w: [number, number, number] }[] = []; private used = new Map<number, Vector3>(); private at: Vector3[] = []; private back = new Matrix4();
  /** Takes the place of the piece that came with her. */
  static on(cat: Object3D, body: SkinnedMesh): Bell | null { let bell: SkinnedMesh | null = null; cat.traverse((o) => { const m = o as SkinnedMesh; if (m.isMesh && (/^bell/.test((m.material as Material).name) || /^bell/.test(m.name))) bell ??= m; }); if (!bell) return null; const b = new Bell(cat, body, bell); return b.from.length > ROUND / 2 ? b : null; }
  private constructor(private cat: Object3D, private body: SkinnedMesh, bell: SkinnedMesh) {
    const g = body.geometry, P = g.attributes.position, I = g.index!, side = new Vector3(1, 0, 0), down = new Vector3().crossVectors(N, side), a = new Vector3(), b = new Vector3(), c = new Vector3(), hit = new Vector3(), ray = new Ray(O.clone()); if (down.y > 0) down.negate();
    const near: number[] = []; for (let i = 0; i < I.count; i += 3) if (a.fromBufferAttribute(P, I.getX(i)).distanceTo(O) < 0.1) near.push(i);
    for (let j = 0; j < ROUND; j++) {
      const t = (2 * Math.PI * j) / ROUND; ray.direction.copy(side).multiplyScalar(Math.cos(t)).addScaledVector(down, Math.sin(t)); let far = 0, best: (typeof this.from)[number] | null = null;
      for (const i of near) { const v: [number, number, number] = [I.getX(i), I.getX(i + 1), I.getX(i + 2)]; a.fromBufferAttribute(P, v[0]); b.fromBufferAttribute(P, v[1]); c.fromBufferAttribute(P, v[2]); if (!ray.intersectTriangle(a, b, c, false, hit)) continue; const r = hit.distanceTo(O); if (r <= far) continue; far = r; const e = b.clone().sub(a), f = c.clone().sub(a), h = hit.clone().sub(a), d00 = e.dot(e), d01 = e.dot(f), d11 = f.dot(f), d20 = h.dot(e), d21 = h.dot(f), q = d00 * d11 - d01 * d01, y = (d11 * d20 - d01 * d21) / q, z = (d00 * d21 - d01 * d20) / q; best = { v, w: [1 - y - z, y, z] }; }
      if (best) { this.from.push(best); this.at.push(new Vector3()); for (const i of best.v) this.used.set(i, new Vector3()); }
    }
    // its ring is its origin
    const q = new BufferGeometry(), B = bell.geometry; for (const k of ["position", "normal", "uv"]) if (B.attributes[k]) { const A = B.attributes[k], z = A.itemSize, o = new Float32Array(A.count * z); for (let i = 0; i < A.count; i++) for (let e = 0; e < z; e++) o[i * z + e] = A.getComponent(i, e); q.setAttribute(k, new BufferAttribute(o, z)); }
    q.setIndex(B.index); q.computeBoundingBox(); const x = q.boundingBox!, top = q.attributes.position; let z = 0, m = 0; for (let i = 0; i < top.count; i++) if (top.getY(i) > x.max.y - 0.0064) { z += top.getZ(i); m++; } q.translate(-(x.min.x + x.max.x) / 2, -x.max.y, -z / m);
    this.mesh = new Mesh(q, bell.material); this.mesh.name = "bell"; bell.removeFromParent(); cat.add(this.mesh);
  }
  /** After her bones have moved. */
  lay() {
    const { at, body, cat } = this; if (!this.mesh.visible) return; cat.updateWorldMatrix(true, false); this.back.copy(cat.matrixWorld).invert(); for (const b of body.skeleton.bones as Bone[]) if (b.parent && !(b.parent as Bone).isBone) b.updateWorldMatrix(true, true); body.updateWorldMatrix(true, false); const P = body.geometry.attributes.position;
    for (const [i, v] of this.used) body.applyBoneTransform(i, v.fromBufferAttribute(P, i)).applyMatrix4(body.matrixWorld).applyMatrix4(this.back);
    const mid = MID.set(0, 0, 0), n = at.length; this.from.forEach(({ v, w }, j) => { at[j].set(0, 0, 0); for (let k = 0; k < 3; k++) at[j].addScaledVector(this.used.get(v[k])!, w[k]); mid.addScaledVector(at[j], 1 / n); });
    // not the very lowest point, which jumps from one to the next: all of them, the lower the more
    let least = Infinity; for (const p of at) least = Math.min(least, p.y); let all = 0; LOW.set(0, 0, 0); for (const p of at) { const k = Math.exp(-(((p.y - least) / 0.006) ** 2)); LOW.addScaledVector(p, k); all += k; } LOW.divideScalar(all);
    OUT.subVectors(LOW, mid).normalize(); this.mesh.position.copy(LOW).addScaledVector(OUT, COAT).y += 0.0015;
  }
}
const MID = new Vector3(), LOW = new Vector3(), OUT = new Vector3();
