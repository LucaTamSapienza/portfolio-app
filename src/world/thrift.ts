// What a phone can do without. Things a few pixels wide are not drawn, cars across the road lose the triangles that nobody
// could count from there. Computers never come here.
import { BufferGeometry, Sphere, type Mesh, type Object3D } from "three/webgpu";
import { MOVING } from "./sun.ts";

/** Radius over distance under which a thing is a speck: about four pixels on a phone. */
const SPECK = 0.0075;
export class Thrift {
  private list: { o: Mesh; x: number; z: number; r: number }[] = []; private hidden = new Set<Mesh>(); private x = 1e9; private z = 1e9; private seen = 0; private ball = new Sphere();
  constructor(readonly root: Object3D) {}
  /** Whatever stands still and is drawn on its own. Scenes add theirs later, so it is asked again along the way. */
  private look() {
    this.list = []; this.root.updateMatrixWorld(); this.root.traverse((c) => {
      const o = c as Mesh; if (!o.isMesh || o.userData.unseen || !o.frustumCulled || (o as any).isInstancedMesh || (o as any).isSkinnedMesh || o.layers.isEnabled(MOVING) || !o.geometry?.attributes.position) return;
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); const b = this.ball.copy(o.geometry.boundingSphere!).applyMatrix4(o.matrixWorld); if (b.radius < 1.2) this.list.push({ o, x: b.center.x, z: b.center.z, r: b.radius });
    });
  }
  update(x: number, z: number) {
    if (Math.hypot(x - this.x, z - this.z) < 1.5) return; this.x = x; this.z = z; if (this.seen-- <= 0) { this.seen = 12; this.look(); }
    for (const { o, x: a, z: b, r } of this.list) { const far = r < SPECK * Math.hypot(a - x, b - z); if (far && o.layers.isEnabled(0)) { o.layers.disable(0); this.hidden.add(o); } else if (!far && this.hidden.delete(o)) o.layers.enable(0); }
  }
}

/** The same shape with a share of its triangles, on the same vertices: nothing to download, nothing new to keep but a list of numbers. */
export async function slim(list: BufferGeometry[], share: number): Promise<BufferGeometry[]> {
  const { MeshoptSimplifier: S } = await import("meshoptimizer/simplifier"); await S.ready;
  return list.map((g) => {
    const p = g.attributes.position, n = p.count, at = new Float32Array(n * 3), idx = g.index ? new Uint32Array(g.index.array) : Uint32Array.from({ length: n }, (_, i) => i); for (let i = 0; i < n; i++) { at[i * 3] = p.getX(i); at[i * 3 + 1] = p.getY(i); at[i * 3 + 2] = p.getZ(i); }
    const [out] = S.simplify(idx, at, 3, Math.floor((idx.length * share) / 3) * 3, 0.03), r = new BufferGeometry(); for (const [k, a] of Object.entries(g.attributes)) r.setAttribute(k, a); r.setIndex(Array.from(out)); r.userData.arranged = true; r.boundingSphere = g.boundingSphere; return r;
  });
}
