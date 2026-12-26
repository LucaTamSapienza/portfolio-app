// A street drawn in as many calls as it has materials. A phone pays for every call, and a street comes in some two hundred
// blocks, so here all the blocks of a material share one shape, and the list of its triangles is written again when what is
// in front of the lens changes. Shadows and reflections look elsewhere and keep the blocks. Computers never come here.
import {
  BufferAttribute,
  BufferGeometry,
  DynamicDrawUsage,
  Frustum,
  Matrix4,
  Mesh,
  Sphere,
  Vector3,
  type Camera,
  type Object3D,
} from "three/webgpu";

/** Radius over distance under which a block is a speck. */
const SPECK = 0.0075;
/** Metres from which a block may be wrong by so many centimetres: less than a pixel. */
const FAR = [
  [0, 0.004],
  [5, 0.006],
  [9, 0.011],
  [16, 0.02],
  [30, 0.036],
  [70, 0.085],
] as const;
/** `lists`: its triangles as they are, and the shorter lists for far away once they are ready. */
interface Block {
  o: Mesh;
  ball: Sphere;
  lists: Uint32Array[];
  at: number;
  n: number;
  /** Cut out of something larger: seen from close, its edges must stay where they are. */ cut: boolean;
}
/** Side of the squares, in metres. */
const CELL = 14;
interface Heap {
  blocks: Block[];
  now: BufferAttribute;
  shape: BufferGeometry;
  mesh: Mesh;
  /** What is in the list now: from which list of the block, and how much of it. */ in: Map<Block, { k: number; n: number }>;
  age: number;
}

export class Sweep {
  private heaps: Heap[] = [];
  private view = new Frustum();
  private m = new Matrix4();
  private todo: [Heap, Block][] = [];
  private busy = false;
  private over = false;
  private turns = 0;
  constructor(
    blocks: Mesh[],
    readonly root: Object3D,
  ) {
    const by = new Map<unknown, Mesh[]>();
    for (const o of blocks) if (o.isMesh && o.geometry.index) by.set(o.material, [...(by.get(o.material) ?? []), o]);
    for (const list of by.values()) if (list.length > 1 || list[0].geometry.index!.count > 6000) this.heaps.push(this.pile(list));
    for (const h of this.heaps) for (const b of h.blocks) if (b.lists[0].length > 240) this.todo.push([h, b]);
    this.todo.sort((a, b) => b[1].lists[0].length - a[1].lists[0].length); // the heaviest first: windows, which used to wait behind every small stone
  }
  dispose() {
    this.over = true;
  }
  /** Shorter lists for what is far, one block at a time while somebody rides. Same vertices: nothing to download, nothing to send. */
  private async spare() {
    if (this.busy) return;
    this.busy = true;
    const { MeshoptSimplifier: S } = await import("meshoptimizer/simplifier");
    await S.ready;
    for (let job = this.todo.shift(); job && !this.over; job = this.todo.shift()) {
      await new Promise((r) => setTimeout(r, job![1].n > 900 ? 40 : 10));
      const [h, b] = job,
        a = h.shape.attributes,
        n = b.n,
        pos = (a.position.array as Float32Array).subarray(b.at * 3, (b.at + n) * 3),
        more = new Float32Array(n * 8),
        idx = b.lists[0].map((i) => i - b.at);
      for (let i = 0; i < n; i++) {
        const v = b.at + i,
          o = i * 8;
        more[o] = a.normal.getX(v);
        more[o + 1] = a.normal.getY(v);
        more[o + 2] = a.normal.getZ(v);
        more[o + 3] = a.spot ? a.spot.getX(v) : 0;
        more[o + 4] = a.spot && a.spot.getY(v) >= 0 ? a.spot.getY(v) : 0;
        if (a.color) {
          more[o + 5] = a.color.getX(v);
          more[o + 6] = a.color.getY(v);
          more[o + 7] = a.color.getZ(v);
        }
      }
      // from thirty metres on corners and changes of colour may melt too: a window is mostly those, and would never get lighter
      const lists: Uint32Array[] = [];
      for (let k = 0; k < FAR.length; k++) {
        const e = FAR[k][1],
          [out] = S.simplifyWithAttributes(
            idx,
            pos,
            3,
            more,
            8,
            [e, e, e, e * 400, e * 400, e, e, e],
            null,
            0,
            e,
            b.cut && !k ? ["ErrorAbsolute", "LockBorder"] : k < 4 ? ["ErrorAbsolute", "Prune"] : ["ErrorAbsolute", "Prune", "Permissive"],
          );
        const was = lists[k - 1] ?? b.lists[0];
        lists[k] = out.length < was.length * 0.85 ? out.map((i) => i + b.at) : was;
      }
      b.lists = lists;
    }
  }
  private pile(list: Mesh[]): Heap {
    const nv = list.reduce((n, o) => n + o.geometry.attributes.position.count, 0),
      ni = list.reduce((n, o) => n + o.geometry.index!.count, 0),
      first = list[0].geometry.attributes,
      shared = new BufferGeometry(),
      all = new Uint32Array(ni);
    const parts = Object.keys(first).map((k) => {
      const a = first[k] as BufferAttribute,
        b = new BufferAttribute(new (a.array.constructor as any)(nv * a.itemSize), a.itemSize, a.normalized);
      shared.setAttribute(k, b);
      return [k, b] as const;
    });
    let v = 0,
      i = 0;
    const still = new BufferAttribute(all, 1),
      blocks = list.flatMap((o) => {
        const g = o.geometry,
          idx = g.index!.array,
          n = g.attributes.position.count,
          from = i;
        if (!g.boundingSphere) g.computeBoundingSphere();
        for (const [k, b] of parts) (b.array as Uint32Array).set((g.attributes[k] as BufferAttribute).array as Uint32Array, v * b.itemSize);
        for (let k = 0; k < idx.length; k++) all[i + k] = idx[k] + v;
        v += n;
        i += idx.length;
        const own = new BufferGeometry();
        for (const [k, b] of parts) own.setAttribute(k, b);
        own.setIndex(still);
        own.setDrawRange(from, idx.length);
        own.boundingSphere = g.boundingSphere;
        g.dispose();
        o.geometry = own;
        o.layers.disable(0);
        const whole: Block = { o, ball: own.boundingSphere!, lists: [all.subarray(from, i)], at: v - n, n, cut: false };
        return whole.ball.radius > CELL && idx.length > 1500 ? this.split(whole, parts[0][1].array as Float32Array) : [whole];
      });
    const now = new BufferAttribute(new Uint32Array(ni), 1);
    now.usage = DynamicDrawUsage;
    shared.setIndex(now);
    shared.setDrawRange(0, 0);
    const mesh = new Mesh(shared, list[0].material);
    mesh.name = `sweep:${(list[0].material as { name: string }).name}`;
    mesh.frustumCulled = false;
    mesh.receiveShadow = true;
    mesh.renderOrder = list[0].renderOrder;
    mesh.userData.unseen = true;
    mesh.visible = false;
    /* until there is something in the list: an empty draw is still a call */ this.root.add(mesh);
    return { blocks, now, shape: shared, mesh, in: new Map(), age: 0 };
  }
  /** A large block in squares of a few metres, so that only the near ones are drawn with all they have. */
  private split(b: Block, pos: Float32Array): Block[] {
    const cells = new Map<number, number[]>(),
      I = b.lists[0];
    for (let i = 0; i < I.length; i += 3) {
      const x = (pos[I[i] * 3] + pos[I[i + 1] * 3] + pos[I[i + 2] * 3]) / 3,
        z = (pos[I[i] * 3 + 2] + pos[I[i + 1] * 3 + 2] + pos[I[i + 2] * 3 + 2]) / 3,
        k = (Math.floor(x / CELL) + 32768) * 65536 + Math.floor(z / CELL) + 32768;
      let l = cells.get(k);
      if (!l) cells.set(k, (l = []));
      l.push(I[i], I[i + 1], I[i + 2]);
    }
    return [...cells.values()].map((l) => {
      const lo = new Vector3(1e9, 1e9, 1e9),
        hi = new Vector3(-1e9, -1e9, -1e9),
        v = new Vector3();
      for (const i of l) {
        v.fromArray(pos, i * 3);
        lo.min(v);
        hi.max(v);
      }
      return {
        ...b,
        ball: new Sphere(lo.clone().add(hi).multiplyScalar(0.5), lo.distanceTo(hi) / 2),
        lists: [Uint32Array.from(l)],
        cut: true,
      };
    });
  }
  /** Runs once the camera is where it will be for this frame. What is about to enter the frame is taken along, so the lists last a while. */
  update(camera: Camera) {
    this.turns++;
    camera.updateMatrixWorld();
    this.root.updateWorldMatrix(true, false);
    this.view.setFromProjectionMatrix(
      this.m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).multiply(this.root.matrixWorld),
      camera.coordinateSystem,
    );
    const e = this.m.copy(this.root.matrixWorld).invert().multiply(camera.matrixWorld).elements,
      planes = this.view.planes;
    // the list a block is drawn from, or -1 when it is out of the picture
    const sees = ({ o, ball: { center: c, radius: r }, lists }: Block, slack: number) => {
      if (!o.visible) return -1;
      const d = Math.hypot(c.x - e[12], c.y - e[13], c.z - e[14]);
      if (r < SPECK * d) return -1;
      const m = r + slack * (3 + d * 0.12);
      for (const p of planes) if (p.distanceToPoint(c) < -m) return -1;
      let k = 0;
      while (k + 1 < lists.length && d - r - slack * 5 > FAR[k + 1][0]) k++;
      return k;
    };
    if (this.turns > 90 && this.todo.length) void this.spare();
    for (const h of this.heaps) {
      let missing = false,
        idle = 0;
      for (const b of h.blocks) {
        const s = sees(b, 0),
          now = h.in.get(b),
          has = now ? now.k : -1;
        if (s >= 0 && (has < 0 || has > s)) {
          missing = true;
          break;
        }
        if (now) idle += now.n - (s < 0 ? 0 : b.lists[s].length);
      }
      if (!missing && !(++h.age > 30 && idle > h.shape.drawRange.count * 0.25)) continue;
      h.age = 0;
      h.in.clear();
      let n = 0;
      for (const b of h.blocks) {
        const k = sees(b, 1);
        if (k >= 0) {
          h.in.set(b, { k, n: b.lists[k].length });
          (h.now.array as Uint32Array).set(b.lists[k], n);
          n += b.lists[k].length;
        }
      }
      h.shape.setDrawRange(0, n);
      h.mesh.visible = n > 0;
      h.now.clearUpdateRanges();
      if (n) {
        h.now.addUpdateRange(0, n);
        h.now.needsUpdate = true;
      }
    }
  }
}
