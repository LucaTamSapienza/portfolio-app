// The tunnels. They hide the loading of the next place, and the years go by on their walls.
import { BoxGeometry, BufferAttribute, BufferGeometry, CanvasTexture, Group, InstancedMesh, Matrix4, Mesh, MeshBasicNodeMaterial, MeshStandardNodeMaterial, Object3D, PlaneGeometry, SRGBColorSpace } from "three/webgpu";
import { attribute, vec3 } from "three/tsl";
import { HALF, MODULE, inside, type Bend, type Bore } from "./bore.ts";

const LAMPS = [3, 9], CROWN = 5.36;
/** Flat road, vertical walls, round vault. */
function profile() {
  const p: [number, number][] = [[-HALF, 0], [-HALF, 1.1], [-HALF, 2.6]];
  for (let i = 1; i < 16; i++) { const a = Math.PI - (Math.PI * i) / 16; p.push([Math.cos(a) * HALF, 2.6 + Math.sin(a) * 2.9]); }
  p.push([HALF, 2.6], [HALF, 1.1], [HALF, 0], [HALF * 0.5, 0], [0, 0], [-HALF * 0.5, 0], [-HALF, 0]);
  return p;
}
function shell(bend: Bend) {
  const P = profile(), n = 8, pos: number[] = [], glow: number[] = [], idx: number[] = [], o = { x: 0, z: 0, yaw: 0 };
  for (let j = 0; j <= n; j++) for (const [x, y] of P) {
    const s = (j / n) * MODULE, p = inside(o, bend, s, x); pos.push(p.x, y, p.z);
    // light of the lamps on the concrete, with the falloff a bulb really has
    let e = 0; for (const l of [-3, ...LAMPS, 15]) { const d2 = (s - l) ** 2 + x * x + (CROWN - 0.4 - y) ** 2; e += 1 / (1 + d2 * 0.55); }
    glow.push(e);
  }
  for (let j = 0; j < n; j++) for (let i = 0; i < P.length - 1; i++) { const a = j * P.length + i, b = a + P.length; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute("glow", new BufferAttribute(new Float32Array(glow), 1)); g.setIndex(idx); g.computeVertexNormals(); return g;
}

export class TunnelKit {
  private shells = new Map<Bend, BufferGeometry>(([0, 1, -1] as Bend[]).map((b) => [b, shell(b)]));
  private lampGeo = new BoxGeometry(0.45, 0.1, 1.3);
  readonly wall = new MeshStandardNodeMaterial({ color: 0x8d8578, roughness: 0.95 });
  readonly lamp = new MeshBasicNodeMaterial();
  constructor() {
    this.wall.shadowSide = 2; // seen from inside only, but the sun must not get in
    const e = attribute("glow", "float") as any;
    this.wall.emissiveNode = vec3(1, 0.52, 0.2).mul(e.mul(0.62).add(0.02)) as any;
    this.lamp.colorNode = vec3(1, 0.66, 0.34).mul(9) as any;
  }
  /** Meshes for a stretch of tunnel. `room` leaves space for pieces added later. */
  run(bore: Bore, room = 0) { return new TunnelRun(this, bore, room); }
  geometry(b: Bend) { return this.shells.get(b)!; }
  get lampGeometry() { return this.lampGeo; }
}

const HIDE = new Matrix4().makeScale(0, 0, 0);
export class TunnelRun {
  readonly root = new Group();
  private meshes = new Map<Bend, InstancedMesh>(); private lamps: InstancedMesh;
  private free = new Map<Bend, number[]>(); private slot = new Map<number, [Bend, number]>(); private lampFree: number[] = []; private lampSlot = new Map<number, number>();
  private o = new Object3D();
  constructor(kit: TunnelKit, readonly bore: Bore, room = 0) {
    const cap = Math.max(bore.bends.length, 1) + room;
    for (const b of [0, 1, -1] as Bend[]) {
      const m = new InstancedMesh(kit.geometry(b), kit.wall, cap); m.userData.shared = true; m.frustumCulled = false; m.receiveShadow = true; m.castShadow = true; for (let i = 0; i < cap; i++) m.setMatrixAt(i, HIDE);
      this.meshes.set(b, m); this.free.set(b, Array.from({ length: cap }, (_, i) => cap - 1 - i)); this.root.add(m);
    }
    this.lamps = new InstancedMesh(kit.lampGeometry, kit.lamp, cap * 2); this.lamps.userData.shared = true; this.lamps.frustumCulled = false; for (let i = 0; i < cap * 2; i++) this.lamps.setMatrixAt(i, HIDE);
    this.lampFree = Array.from({ length: cap }, (_, i) => cap - 1 - i); this.root.add(this.lamps); this.root.position.y = bore.y;
    bore.bends.forEach((_, i) => this.show(i));
  }
  show(i: number) {
    if (this.slot.has(i)) return; const b = this.bore.bends[i], k = this.free.get(b)!.pop(); if (k === undefined) return;
    const p = this.bore.poses[i], m = this.meshes.get(b)!, o = this.o; o.position.set(p.x, 0, p.z); o.rotation.set(0, p.yaw, 0); o.updateMatrix(); m.setMatrixAt(k, o.matrix); m.instanceMatrix.needsUpdate = true; this.slot.set(i, [b, k]);
    const l = this.lampFree.pop()!; LAMPS.forEach((s, j) => { const q = inside(p, b, s); o.position.set(q.x, CROWN, q.z); o.rotation.set(0, q.yaw, 0); o.updateMatrix(); this.lamps.setMatrixAt(l * 2 + j, o.matrix); }); this.lamps.instanceMatrix.needsUpdate = true; this.lampSlot.set(i, l);
  }
  hide(i: number) {
    const s = this.slot.get(i); if (!s) return; const m = this.meshes.get(s[0])!; m.setMatrixAt(s[1], HIDE); m.instanceMatrix.needsUpdate = true; this.free.get(s[0])!.push(s[1]); this.slot.delete(i);
    const l = this.lampSlot.get(i)!; this.lamps.setMatrixAt(l * 2, HIDE); this.lamps.setMatrixAt(l * 2 + 1, HIDE); this.lamps.instanceMatrix.needsUpdate = true; this.lampFree.push(l); this.lampSlot.delete(i);
  }
  dispose() { this.root.removeFromParent(); this.meshes.forEach((m) => m.dispose()); this.lamps.dispose(); }
}
/** Distance along the tunnel of the lamp number `k`. */
export const lampAt = (k: number) => 3 + 6 * k;
export const LAMP_HEIGHT = CROWN - 0.2;

/** The signs stand out from the wall like the ones that lead to an exit: far enough to clear it, high enough to ride under. */
export const SIGN_SIDE = HALF - 1.02, SIGN_HEIGHT = 2.75;
const signs = new Map<number, MeshBasicNodeMaterial>();
/** The number on the wall: a lit box like the emergency signs, with an age instead of a phone. */
export function ageSign(n: number) {
  let m = signs.get(n);
  if (!m) {
    const c = document.createElement("canvas"); c.width = 256; c.height = 176; const x = c.getContext("2d")!;
    x.fillStyle = "#0b5b39"; x.fillRect(0, 0, 256, 176); x.strokeStyle = "#eef7ee"; x.lineWidth = 6; x.strokeRect(9, 9, 238, 158);
    x.fillStyle = "#f3fbf3"; x.font = "700 128px 'Helvetica Neue', Arial, sans-serif"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(String(n), 128, 96);
    const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 8; m = new MeshBasicNodeMaterial({ map: t }); m.color.setScalar(1.7); m.userData.shared = true; signs.set(n, m);
  }
  const g = new Group(), f = new Mesh(new PlaneGeometry(1.7, 1.17), m); f.position.z = 0.09; g.add(f);
  const b = new Mesh(new BoxGeometry(1.82, 1.29, 0.16), new MeshStandardNodeMaterial({ color: 0x3a3c3a, roughness: 0.6 })); g.add(b); return g;
}
