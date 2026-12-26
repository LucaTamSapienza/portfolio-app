// The tunnels. They hide the loading of the next place, and the years go by on their walls.
import {
  BufferGeometry,
  Color,
  Group,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  Sphere,
  Vector3,
  type Light,
} from "three/webgpu";
import { MODULE, type Bend, type Bore } from "../bore.ts";
import type { StreetKit } from "../materials.ts";
import { asStatic } from "../sun.ts";
import type { Object3D } from "three/webgpu";
import { fans, iron, road, walls } from "./shape.ts";
import { Skin, type Haze } from "./skin.ts";

const BENDS: Bend[] = [0, 1, -1];
type Part = "walls" | "road" | "iron" | "fans";
const PARTS: Part[] = ["walls", "road", "iron", "fans"];

export class TunnelKit {
  readonly skin: Skin;
  private made = new Map<string, BufferGeometry>();
  constructor(kit: StreetKit, suns: Light[], haze?: Haze) {
    this.skin = new Skin(kit, suns, haze);
  }
  geometry(p: Part, b: Bend) {
    const k = p + b;
    let g = this.made.get(k);
    if (!g) this.made.set(k, (g = { walls, road, iron, fans }[p](b)));
    return g;
  }
  /** Meshes for a stretch of tunnel. `day` when its first metre is in the open air, `room` leaves space for pieces added later. */
  run(bore: Bore, lamp: Color, day: boolean, room = 0) {
    return new TunnelRun(this, bore, lamp, day, room);
  }
}

/** All the pieces with the same bend: one buffer of places, drawn once for walls, once for road, once for iron. */
class Batch {
  readonly meshes: Mesh[];
  private run: InstancedBufferAttribute;
  private lamp: InstancedBufferAttribute;
  private pose: InstancedBufferAttribute;
  private fan: InstancedBufferAttribute;
  private free: number[];
  constructor(
    kit: TunnelKit,
    bend: Bend,
    cap: number,
    lamp: Color,
    parent: Object3D,
    private cull: boolean,
  ) {
    const per = (k: number) => new InstancedBufferAttribute(new Float32Array(cap * k), k);
    this.run = per(4);
    this.lamp = per(3);
    this.pose = per(3);
    this.fan = per(3);
    for (let i = 0; i < cap; i++) this.lamp.setXYZ(i, lamp.r, lamp.g, lamp.b);
    this.free = Array.from({ length: cap }, (_, i) => cap - 1 - i);
    this.meshes = PARTS.map((p) => {
      const src = kit.geometry(p, bend),
        g = new InstancedBufferGeometry();
      for (const k in src.attributes) g.setAttribute(k, src.attributes[k]);
      g.setIndex(src.index);
      g.instanceCount = cap;
      g.setAttribute("run", this.run);
      g.setAttribute("lamp", this.lamp);
      g.setAttribute("pose", p === "fans" ? this.fan : this.pose);
      g.boundingSphere = new Sphere(new Vector3(), 1e4);
      const m = new Mesh(g, kit.skin.material);
      m.userData.shared = true;
      m.name = `tunnel_${p}`;
      m.frustumCulled = cull;
      m.receiveShadow = true;
      m.castShadow = p === "walls";
      parent.add(m);
      return m;
    });
  }
  /** `at`: x, z and heading of the first metre. */
  take(at: Pose, start: number, dir: number, day: number) {
    const k = this.free.pop();
    if (k === undefined) return -1;
    this.pose.setXYZ(k, at.x, at.z, 1);
    this.pose.needsUpdate = true;
    this.write(k, at, start, dir, day);
    return k;
  }
  write(k: number, at: Pose, start: number, dir: number, day: number) {
    this.run.setXYZW(k, start, dir, day, at.yaw);
    this.run.needsUpdate = true;
    const i = Math.round(start / MODULE) - (dir > 0 ? 0 : 1);
    this.fan.setXYZ(k, at.x, at.z, ((i % 4) + 4) % 4 === 3 ? 1 : 0);
    this.fan.needsUpdate = true;
  }
  drop(k: number) {
    this.pose.setZ(k, 0);
    this.fan.setZ(k, 0);
    this.pose.needsUpdate = this.fan.needsUpdate = true;
    this.free.push(k);
  }
  /** A ball around everything, for whoever is allowed to stay out of the picture. */
  sphere() {
    if (!this.cull) return;
    const pts: Vector3[] = [];
    for (let i = 0; i < this.pose.count; i++) if (this.pose.getZ(i)) pts.push(new Vector3(this.pose.getX(i), 2.5, this.pose.getY(i)));
    const s = new Sphere().setFromPoints(pts);
    s.radius += MODULE + 4;
    this.meshes.forEach((m) => m.geometry.boundingSphere!.copy(s));
  }
  dispose() {
    this.meshes.forEach((m) => m.geometry.dispose());
  }
}
interface Pose {
  x: number;
  z: number;
  yaw: number;
}

export class TunnelRun {
  readonly root = new Group();
  private batches = new Map<Bend, Batch>();
  private slot = new Map<number, [Batch, number]>();
  private from = 0;
  private dir = 1;
  constructor(
    kit: TunnelKit,
    readonly bore: Bore,
    readonly lamp: Color,
    readonly day: boolean,
    room = 0,
  ) {
    for (const b of BENDS) {
      const n = bore.bends.filter((x) => x === b).length + room;
      if (n) this.batches.set(b, new Batch(kit, b, n, lamp, this.root, !room));
    }
    this.root.position.y = bore.y;
    bore.bends.forEach((_, i) => this.show(i));
    if (!room) this.batches.forEach((b) => b.sphere());
    asStatic(this.root);
  }
  private start(i: number) {
    return this.from + this.dir * i * MODULE;
  }
  show(i: number) {
    if (this.slot.has(i)) return;
    const b = this.batches.get(this.bore.bends[i]),
      k = b?.take(this.bore.poses[i], this.start(i), this.dir, this.day ? i * MODULE : 1e4) ?? -1;
    if (b && k >= 0) this.slot.set(i, [b, k]);
  }
  hide(i: number) {
    const s = this.slot.get(i);
    if (!s) return;
    s[0].drop(s[1]);
    this.slot.delete(i);
  }
  /** Dirt and cracks go on from another stretch: this one starts at `from` metres of the ride and runs with it (1) or against it (-1). */
  carryOn(from: number, dir: 1 | -1) {
    this.from = from;
    this.dir = dir;
    this.slot.forEach(([b, k], i) => b.write(k, this.bore.poses[i], this.start(i), dir, this.day ? i * MODULE : 1e4));
  }
  dispose() {
    this.root.removeFromParent();
    this.batches.forEach((b) => b.dispose());
  }
}
