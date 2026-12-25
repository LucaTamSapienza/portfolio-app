// What a phone can do without. Things a few pixels wide are not drawn, cars across the road lose the triangles that nobody
// could count from there. Computers never come here.
import { BufferGeometry, Sphere, type Mesh, type Object3D } from "three/webgpu";
import { pack } from "../core/pack.ts";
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
  /** Single things made for close up, like the scooter that waits at the kerb: across the road a fifth of their triangles is enough. */
  private heavy = new Map<Mesh, { full: BufferGeometry; thin: BufferGeometry | null }>();
  private weigh(x: number, z: number) {
    this.root.traverse((c) => { const o = c as Mesh; if (!o.isMesh || this.heavy.has(o) || o.userData.unseen || (o as any).isInstancedMesh || (o as any).isSkinnedMesh || Object.keys(o.geometry.morphAttributes).length || o.geometry.userData.thin || (o.geometry.index?.count ?? 0) < 4500 || /^parked/.test(o.name) || o.geometry.drawRange.count !== Infinity) return; if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); if (o.geometry.boundingSphere!.radius > 1.6) return;
      const h = { full: o.geometry, thin: null as BufferGeometry | null }; this.heavy.set(o, h); void slim([o.geometry], 0.2).then(([g]) => { g.userData.thin = true; h.thin = g; }); });
    for (const [o, h] of this.heavy) { if (!o.parent) { this.heavy.delete(o); continue; } if (!h.thin) continue; const e = o.matrixWorld.elements, g = Math.hypot(e[12] - x, e[14] - z) > 8 ? h.thin : h.full; if (o.geometry !== g && (o.geometry === h.thin || o.geometry === h.full)) o.geometry = g; }
  }
  update(x: number, z: number) {
    if (Math.hypot(x - this.x, z - this.z) < 1.5) return; this.x = x; this.z = z; if (this.seen-- <= 0) { this.seen = 12; this.look(); } if (pack.riding) this.weigh(x, z);
    for (const { o, x: a, z: b, r } of this.list) { const far = r < SPECK * Math.hypot(a - x, b - z); if (far && o.layers.isEnabled(0)) { o.layers.disable(0); this.hidden.add(o); } else if (!far && this.hidden.delete(o)) o.layers.enable(0); }
  }
}

/** The same shape with a share of its triangles, on the same vertices: nothing to download, nothing new to keep but a list of numbers. */
export async function slim(list: BufferGeometry[], share: number): Promise<BufferGeometry[]> {
  const { MeshoptSimplifier: S } = await import("meshoptimizer/simplifier"); await S.ready;
  return list.map((g) => {
    const p = g.attributes.position, n = p.count, at = new Float32Array(n * 3), idx = g.index ? new Uint32Array(g.index.array) : Uint32Array.from({ length: n }, (_, i) => i); for (let i = 0; i < n; i++) { at[i * 3] = p.getX(i); at[i * 3 + 1] = p.getY(i); at[i * 3 + 2] = p.getZ(i); }
    const [out] = S.simplify(idx, at, 3, Math.floor((idx.length * share) / 3) * 3, 0.03), r = new BufferGeometry(); for (const [k, a] of Object.entries(g.attributes)) r.setAttribute(k, a); r.setIndex(Array.from(out.length ? out : idx)); r.userData.arranged = true; r.boundingSphere = g.boundingSphere; return r;
  });
}
