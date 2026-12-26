// What comes out warm into cold air: it hangs there for a second, opens, and a low sun lights it from behind.
import { AdditiveBlending, BufferAttribute, BufferGeometry, Mesh, Vector3, type Camera, type Material } from "three/webgpu";
import { arrange, clear } from "../core/matter.ts";
import { PUFFS, puffs } from "./patches.ts";

interface Puff {
  p: Vector3;
  v: Vector3;
  age: number;
  life: number;
  from: number;
  to: number;
  faint: number;
  turn: number;
  /** 1 for what is born under the tail lamp. */ red: number;
}

export class Vapour {
  readonly mesh: Mesh;
  /** Its light: it has no colour of its own. */ readonly light = new Vector3();
  /** What the tail lamp adds to a puff that has just come out. */ readonly tail = new Vector3();
  private list: Puff[];
  private next = 0;
  private r = new Vector3();
  private u = new Vector3();
  constructor(readonly count = 44) {
    this.list = Array.from({ length: count }, () => ({
      p: new Vector3(),
      v: new Vector3(),
      age: 9,
      life: 1,
      from: 0,
      to: 0,
      faint: 0,
      turn: 0,
      red: 0,
    }));
    const g = new BufferGeometry(),
      idx: number[] = [];
    for (let i = 0; i < count; i++) {
      const o = i * 4;
      idx.push(o, o + 1, o + 2, o + 2, o + 1, o + 3);
    }
    for (const [k, n] of [
      ["position", 3],
      ["normal", 3],
      ["uv", 2],
    ] as const)
      g.setAttribute(k, new BufferAttribute(new Float32Array(count * 4 * n).fill(k === "normal" ? 0.577 : 0), n));
    g.setIndex(idx); // a normal of zero length is a black hole
    this.mesh = new Mesh(arrange(g), clear({ map: puffs(), lit: 0, specular: 0, opacity: 0.125, shine: 1 }, "vapour"));
    (this.mesh.material as Material).blending = AdditiveBlending;
    this.mesh.name = "vapour";
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 2;
    this.mesh.userData.unseen = true;
    this.mesh.receiveShadow = true; // thin steam only ever adds light: laid over a road in the sun it looked like soot
  }
  /** `faint`: from 0, a full puff, to 1, already nothing. Sizes in metres, at birth and at the end. */
  emit(p: Vector3, v: Vector3, from: number, to: number, life: number, faint = 0, red = 0) {
    const q = this.list[this.next++ % this.count];
    q.p.copy(p);
    q.v.copy(v);
    Object.assign(q, { age: 0, life, from, to, faint, red, turn: Math.random() * 6.28 });
  }
  update(dt: number, cam: Camera) {
    const e = cam.matrixWorld.elements,
      P = this.mesh.geometry.attributes.position,
      T = this.mesh.geometry.attributes.uv,
      C = this.mesh.geometry.attributes.color,
      L = this.light,
      R = this.tail,
      full = Math.max(L.x + R.x, L.y + R.y, L.z + R.z, 1e-4),
      N = 4;
    (this.mesh.material as Material).userData.look.shine = full;
    this.r.set(e[0], e[1], e[2]);
    this.u.set(e[4], e[5], e[6]);
    let any = false;
    this.list.forEach((q, i) => {
      q.age += dt;
      const k = q.age / q.life,
        o = i * 4;
      if (k >= 1) {
        for (let c = 0; c < 4; c++) P.setXYZ(o + c, 0, -999, 0);
        return;
      }
      any = true;
      const drag = Math.exp(-1.7 * dt);
      q.v.x *= drag;
      q.v.z *= drag;
      q.v.y = q.v.y * drag + 0.42 * dt;
      q.p.addScaledVector(q.v, dt);
      const s = (q.from + (q.to - q.from) * Math.sqrt(k)) / 2,
        a = q.turn + k * 0.7,
        c = Math.cos(a) * s,
        d = Math.sin(a) * s,
        f = Math.min(PUFFS - 1, Math.floor((q.faint + (1 - q.faint) * k) * PUFFS)),
        u0 = (f % N) / N,
        v0 = Math.floor(f / N) / N,
        w = 1 / N,
        hot = q.red * Math.max(0, 1 - q.age / 0.3) ** 2;
      for (let j = 0; j < 4; j++) {
        const x = j & 1 ? 1 : -1,
          y = j & 2 ? 1 : -1,
          m = x * c - y * d,
          n = x * d + y * c;
        P.setXYZ(o + j, q.p.x + this.r.x * m + this.u.x * n, q.p.y + this.r.y * m + this.u.y * n, q.p.z + this.r.z * m + this.u.z * n);
        T.setXY(o + j, u0 + (0.5 + x * 0.48) * w, v0 + (0.5 + y * 0.48) * w);
        C.setXYZ(o + j, (L.x + R.x * hot) / full, (L.y + R.y * hot) / full, (L.z + R.z * hot) / full);
      }
    });
    this.mesh.visible = any;
    P.needsUpdate = T.needsUpdate = C.needsUpdate = true;
  }
  dispose() {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
  }
}
