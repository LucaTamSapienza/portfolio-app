// The tunnels. They hide the loading of the next place, and the years go by on their walls.
import { BufferGeometry, Color, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, Object3D, type Light } from "three/webgpu";
import { MODULE, type Bend, type Bore } from "../bore.ts";
import type { StreetKit } from "../materials.ts";
import { asStatic } from "../sun.ts";
import { fans, iron, road, walls } from "./shape.ts";
import { Skin } from "./skin.ts";

const BENDS: Bend[] = [0, 1, -1], HIDE = new Matrix4().makeScale(0, 0, 0);
type Part = "walls" | "road" | "iron" | "fans";
const PARTS: Part[] = ["walls", "road", "iron", "fans"];

export class TunnelKit {
  readonly skin: Skin; private made = new Map<string, BufferGeometry>();
  constructor(kit: StreetKit, suns: Light[]) { this.skin = new Skin(kit, suns); }
  geometry(p: Part, b: Bend) { const k = p + b; let g = this.made.get(k); if (!g) this.made.set(k, (g = { walls, road, iron, fans }[p](b))); return g; }
  material(p: Part) { return p === "walls" ? this.skin.walls : p === "road" ? this.skin.road : this.skin.iron; }
  /** Meshes for a stretch of tunnel. `day` when its first metre is in the open air, `room` leaves space for pieces added later. */
  run(bore: Bore, lamp: Color, day: boolean, room = 0) { return new TunnelRun(this, bore, lamp, day, room); }
}

/** All the pieces with the same bend: one buffer of positions, drawn once for walls, once for road, once for iron. */
class Batch {
  readonly meshes: InstancedMesh[]; private run: InstancedBufferAttribute; private lamp: InstancedBufferAttribute; private free: number[];
  constructor(kit: TunnelKit, bend: Bend, cap: number, lamp: Color, parent: Object3D, cull: boolean) {
    this.run = new InstancedBufferAttribute(new Float32Array(cap * 4), 4); this.lamp = new InstancedBufferAttribute(new Float32Array(cap * 3), 3); for (let i = 0; i < cap; i++) this.lamp.setXYZ(i, lamp.r, lamp.g, lamp.b);
    this.free = Array.from({ length: cap }, (_, i) => cap - 1 - i);
    this.meshes = PARTS.map((p) => {
      const src = kit.geometry(p, bend), g = new BufferGeometry(); for (const k in src.attributes) g.setAttribute(k, src.attributes[k]); g.setIndex(src.index); g.setAttribute("run", this.run); g.setAttribute("lamp", this.lamp);
      const m = new InstancedMesh(g, kit.material(p), cap); for (let i = 0; i < cap; i++) m.setMatrixAt(i, HIDE); m.userData.shared = true; m.name = `tunnel_${p}`; m.frustumCulled = cull; m.receiveShadow = true; m.castShadow = p === "walls"; parent.add(m); return m;
    });
  }
  take(m: Matrix4, start: number, dir: number, day: number, yaw: number) { const k = this.free.pop(); if (k === undefined) return -1; this.meshes.forEach((o) => { o.setMatrixAt(k, m); o.instanceMatrix.needsUpdate = true; }); this.write(k, m, start, dir, day, yaw); return k; }
  write(k: number, m: Matrix4, start: number, dir: number, day: number, yaw: number) {
    this.run.setXYZW(k, start, dir, day, yaw); this.run.needsUpdate = true;
    const i = Math.round(start / MODULE) - (dir > 0 ? 0 : 1), f = this.meshes[3]; f.setMatrixAt(k, ((i % 4) + 4) % 4 === 3 ? m : HIDE); f.instanceMatrix.needsUpdate = true;
  }
  drop(k: number) { this.meshes.forEach((o) => { o.setMatrixAt(k, HIDE); o.instanceMatrix.needsUpdate = true; }); this.free.push(k); }
  sphere() { this.meshes.forEach((m) => m.computeBoundingSphere()); }
  dispose() { this.meshes.forEach((m) => m.dispose()); }
}

export class TunnelRun {
  readonly root = new Group(); private batches = new Map<Bend, Batch>(); private slot = new Map<number, [Batch, number]>(); private o = new Object3D(); private from = 0; private dir = 1;
  constructor(kit: TunnelKit, readonly bore: Bore, readonly lamp: Color, readonly day: boolean, room = 0) {
    for (const b of BENDS) { const n = bore.bends.filter((x) => x === b).length + room; if (n) this.batches.set(b, new Batch(kit, b, n, lamp, this.root, !room)); }
    this.root.position.y = bore.y; bore.bends.forEach((_, i) => this.show(i)); if (!room) this.batches.forEach((b) => b.sphere()); asStatic(this.root);
  }
  private place(i: number) { const p = this.bore.poses[i], o = this.o; o.position.set(p.x, 0, p.z); o.rotation.set(0, p.yaw, 0); o.updateMatrix(); return o.matrix; }
  private start(i: number) { return this.from + this.dir * i * MODULE; }
  show(i: number) { if (this.slot.has(i)) return; const b = this.batches.get(this.bore.bends[i]), k = b?.take(this.place(i), this.start(i), this.dir, this.day ? i * MODULE : 1e4, this.bore.poses[i].yaw) ?? -1; if (b && k >= 0) this.slot.set(i, [b, k]); }
  hide(i: number) { const s = this.slot.get(i); if (!s) return; s[0].drop(s[1]); this.slot.delete(i); }
  /** Dirt and cracks go on from another stretch: this one starts at `from` metres of the ride and runs with it (1) or against it (-1). */
  carryOn(from: number, dir: 1 | -1) { this.from = from; this.dir = dir; this.slot.forEach(([b, k], i) => b.write(k, this.place(i), this.start(i), dir, this.day ? i * MODULE : 1e4, this.bore.poses[i].yaw)); }
  dispose() { this.root.removeFromParent(); this.batches.forEach((b) => b.dispose()); }
}
