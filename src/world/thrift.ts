// What a phone can do without. Things a few pixels wide are not drawn, cars across the road lose the triangles that nobody
// could count from there. Computers only borrow the last function.
import { BufferGeometry, Sphere, type Mesh, type Object3D } from "three/webgpu";
import { pack } from "../core/pack.ts";
import { MOVING } from "./sun.ts";

/** Radius over distance under which a thing is a speck: about four pixels on a phone. */
const SPECK = 0.0075;
export class Thrift {
  private list: { o: Mesh; x: number; z: number; r: number }[] = [];
  private hidden = new Set<Mesh>();
  /** Who rides, and who looks: in a scene they stand in two different places, and what counts is the closer of the two. */
  private x = 1e9;
  private z = 1e9;
  private ex = 1e9;
  private ez = 1e9;
  private seen = 0;
  private ball = new Sphere();
  constructor(
    readonly root: Object3D,
    readonly eye: { x: number; z: number },
  ) {}
  private far(x: number, z: number) {
    return Math.min(Math.hypot(x - this.x, z - this.z), Math.hypot(x - this.ex, z - this.ez));
  }
  /** Whatever stands still and is drawn on its own. Scenes add theirs later, so it is asked again along the way. */
  private look() {
    this.list = [];
    this.root.updateMatrixWorld();
    this.root.traverse((c) => {
      const o = c as Mesh;
      if (
        !o.isMesh ||
        o.userData.unseen ||
        !o.frustumCulled ||
        (o as any).isInstancedMesh ||
        (o as any).isSkinnedMesh ||
        o.layers.isEnabled(MOVING) ||
        !o.geometry?.attributes.position
      )
        return;
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
      const b = this.ball.copy(o.geometry.boundingSphere!).applyMatrix4(o.matrixWorld);
      if (b.radius < 1.2) this.list.push({ o, x: b.center.x, z: b.center.z, r: b.radius });
    });
  }
  /** Single things made for close up, like the scooter that waits at the kerb: across the road a fifth of their triangles is enough. */
  private heavy = new Map<Mesh, { full: BufferGeometry; thin: BufferGeometry | null }>();
  private weigh() {
    this.root.traverse((c) => {
      const o = c as Mesh;
      if (
        !o.isMesh ||
        this.heavy.has(o) ||
        o.userData.unseen ||
        /* a room is looked at from inside, while the scooter waits at the gate */ o.userData.whole ||
        (o as any).isInstancedMesh ||
        (o as any).isSkinnedMesh ||
        Object.keys(o.geometry.morphAttributes).length ||
        o.geometry.userData.thin ||
        (o.geometry.index?.count ?? 0) < 4500 ||
        /^parked/.test(o.name) ||
        o.geometry.drawRange.count !== Infinity
      )
        return;
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
      // packed shapes are a metre wide until they are put in their place: without the scale a whole garage was a small thing
      if (o.geometry.boundingSphere!.radius * o.matrixWorld.getMaxScaleOnAxis() > 1.6) return;
      const h = { full: o.geometry, thin: null as BufferGeometry | null };
      this.heavy.set(o, h);
      void slim([o.geometry], 0.2).then(([g]) => {
        g.userData.thin = true;
        h.thin = g;
      });
    });
    for (const [o, h] of this.heavy) {
      if (!o.parent) {
        this.heavy.delete(o);
        continue;
      }
      if (!h.thin) continue;
      const e = o.matrixWorld.elements,
        g = this.far(e[12], e[14]) > 8 ? h.thin : h.full;
      if (o.geometry !== g && (o.geometry === h.thin || o.geometry === h.full)) o.geometry = g;
    }
  }
  update(x: number, z: number) {
    const { x: ex, z: ez } = this.eye;
    if (Math.hypot(x - this.x, z - this.z) < 1.5 && Math.hypot(ex - this.ex, ez - this.ez) < 1.5) return;
    this.x = x;
    this.z = z;
    this.ex = ex;
    this.ez = ez;
    if (this.seen-- <= 0) {
      this.seen = 12;
      this.look();
    }
    if (pack.riding) this.weigh();
    for (const { o, x: a, z: b, r } of this.list) {
      const far = r < SPECK * this.far(a, b);
      if (far && o.layers.isEnabled(0)) {
        o.layers.disable(0);
        this.hidden.add(o);
      } else if (!far && this.hidden.delete(o)) o.layers.enable(0);
    }
  }
}

/** The same shape with a share of its triangles, on the same vertices: nothing to download, nothing new to keep but a list of numbers. The share is of the whole, and
 *  the error is the same for all the pieces: with a share each, a door of few triangles opened in black holes while a rim kept every bolt. */
export async function slim(list: BufferGeometry[], share: number): Promise<BufferGeometry[]> {
  const { MeshoptSimplifier: S } = await import("meshoptimizer/simplifier");
  await S.ready;
  const all = list.map((g) => {
      const p = g.attributes.position,
        N = g.attributes.normal,
        C = g.attributes.color,
        n = p.count,
        at = new Float32Array(n * 3),
        more = new Float32Array(n * 6),
        idx = g.index ? new Uint32Array(g.index.array) : Uint32Array.from({ length: n }, (_, i) => i);
      for (let i = 0; i < n; i++) {
        at.set([p.getX(i), p.getY(i), p.getZ(i)], i * 3);
        if (N) more.set([N.getX(i), N.getY(i), N.getZ(i)], i * 6);
        if (C) more.set([C.getX(i), C.getY(i), C.getZ(i)], i * 6 + 3);
      }
      return { g, at, more, idx };
    }),
    want = all.reduce((s, m) => s + m.idx.length, 0) * share;
  let cut: Uint32Array[] = all.map((m) => m.idx);
  for (const [e, w, loose] of [
    [0.004, 0.004],
    [0.008, 0.008],
    [0.012, 0.012],
    [0.012, 0.04, 1],
    [0.018, 0.045, 1],
    [0.028, 0.05, 1],
    [0.04, 0.055, 1],
    [0.06, 0.06, 1],
  ]) {
    const next: Uint32Array[] = [];
    for (const m of all) {
      next.push(
        S.simplifyWithAttributes(
          m.idx,
          m.at,
          3,
          m.more,
          6,
          [w, w, w, w, w, w],
          null,
          0,
          e,
          loose ? ["ErrorAbsolute", "Prune", "Permissive"] : ["ErrorAbsolute", "Prune"],
        )[0],
      );
      await new Promise((r) => setTimeout(r));
    } // a few milliseconds at a time: somebody is riding
    cut = next;
    if (cut.reduce((s, c) => s + c.length, 0) <= want) break;
  }
  return all.map(({ g, idx }, k) => {
    const r = new BufferGeometry();
    for (const [n, a] of Object.entries(g.attributes)) r.setAttribute(n, a);
    r.setIndex(Array.from(cut[k].length ? cut[k] : idx));
    r.userData.arranged = true;
    r.boundingSphere = g.boundingSphere;
    return r;
  });
}
