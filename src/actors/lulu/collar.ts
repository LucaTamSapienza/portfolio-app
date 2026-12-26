// Her collar: a thin black strap half lost in the fur, and the bell that hangs from it on her throat. That is all her photographs show of it.
// It is not skinned: it is laid again at every frame on her neck as it is at that moment, on a ring of points of her skin found once and followed.
// The ring takes the first skin it meets going out from the middle of the neck. It used to take the last, which now and then was a leg: when she
// walked, the bell flew eight centimetres in front of her.
import {
  BufferAttribute,
  BufferGeometry,
  Matrix4,
  Mesh,
  Ray,
  Vector3,
  type Bone,
  type Material,
  type Object3D,
  type SkinnedMesh,
} from "three/webgpu";
import { smooth } from "../../core/math.ts";
import { arrange, solid } from "../../core/matter.ts";

/** A point inside the neck and the way the neck goes, nose first, in the pose she was made in. Then metres: half the strap, its thickness, how far over the skin it lies: on pressed fur. */
const O = new Vector3(0, 0.236, 0.176),
  N = new Vector3(0, 0.6, 0.8).normalize(),
  HALF = 0.0041,
  THICK = 0.0018,
  AIR = 0.0008,
  ROUND = 36;
/** Across the strap: rounded shoulders, open where it touches her. */
const PROFILE = [
    [-1, -0.6],
    [-1, 0.5],
    [-0.66, 1],
    [0.66, 1],
    [1, 0.5],
    [1, -0.6],
  ] as const,
  M = PROFILE.length;
type Three = [number, number, number];

export class Collar {
  readonly strap: Mesh;
  readonly bell: Mesh;
  private from: { v: Three; w: Three }[] = [];
  private used = new Map<number, Vector3>();
  private at: Vector3[] = [];
  private out: Vector3[] = [];
  private back = new Matrix4();
  /** What is under the bell on her chest: points of her skin, and how high the fur stands there. */
  private chest: [number, number][] = [];
  private push = -1;
  /** Takes the place of the bell that came with her, and makes the strap. Nothing when her neck cannot be found. */
  static on(cat: Object3D, body: SkinnedMesh): Collar | null {
    const bell = Collar.piece(cat);
    if (!bell) return null;
    const c = new Collar(cat, body, bell);
    return c.from.length === ROUND ? c : null;
  }
  /** The bell as it came. */
  static piece(cat: Object3D): SkinnedMesh | null {
    let bell: SkinnedMesh | null = null;
    cat.traverse((o) => {
      const m = o as SkinnedMesh;
      if (m.isMesh && (/^bell/.test((m.material as Material).name) || /^bell/.test(m.name))) bell ??= m;
    });
    return bell;
  }
  private constructor(
    private cat: Object3D,
    private body: SkinnedMesh,
    bell: SkinnedMesh,
  ) {
    const g = body.geometry,
      P = g.attributes.position,
      I = g.index!,
      side = new Vector3(1, 0, 0),
      down = new Vector3().crossVectors(N, side),
      a = new Vector3(),
      b = new Vector3(),
      c = new Vector3(),
      hit = new Vector3(),
      ray = new Ray(O.clone());
    if (down.y > 0) down.negate();
    const near: number[] = [];
    for (let i = 0; i < I.count; i += 3) if (a.fromBufferAttribute(P, I.getX(i)).distanceTo(O) < 0.1) near.push(i);
    for (let j = 0; j < ROUND; j++) {
      const t = (2 * Math.PI * j) / ROUND;
      ray.direction.copy(side).multiplyScalar(Math.cos(t)).addScaledVector(down, Math.sin(t));
      let far = Infinity,
        best: { v: Three; w: Three } | null = null;
      for (const i of near) {
        const v: Three = [I.getX(i), I.getX(i + 1), I.getX(i + 2)];
        a.fromBufferAttribute(P, v[0]);
        b.fromBufferAttribute(P, v[1]);
        c.fromBufferAttribute(P, v[2]);
        if (!ray.intersectTriangle(a, b, c, false, hit)) continue;
        const r = hit.distanceTo(O);
        if (r >= far || r < 0.012) continue;
        far = r;
        const e = b.clone().sub(a),
          f = c.clone().sub(a),
          h = hit.clone().sub(a),
          d00 = e.dot(e),
          d01 = e.dot(f),
          d11 = f.dot(f),
          d20 = h.dot(e),
          d21 = h.dot(f),
          q = d00 * d11 - d01 * d01,
          y = (d11 * d20 - d01 * d21) / q,
          z = (d00 * d21 - d01 * d20) / q;
        best = { v, w: [1 - y - z, y, z] };
      }
      if (best) {
        this.from.push(best);
        this.at.push(new Vector3());
        this.out.push(new Vector3());
        for (const i of best.v) this.used.set(i, new Vector3());
      }
    }
    const hair = g.attributes.color;
    for (let i = 0; i < P.count; i++) {
      a.fromBufferAttribute(P, i).sub(O);
      const l = a.dot(N);
      if (Math.abs(a.x) < 0.012 && l < 0 && l > -0.05 && a.dot(down) > 0.015 && this.chest.length < 60)
        this.chest.push([i, hair ? hair.getX(i) * 0.0105 : 0.005]);
    }
    const s = new BufferGeometry(),
      uv: number[] = [],
      idx: number[] = [];
    for (let j = 0; j <= ROUND; j++) for (let k = 0; k < M; k++) uv.push((j / ROUND) * 12, k / (M - 1));
    for (let j = 0; j < ROUND; j++)
      for (let k = 0; k < M - 1; k++) {
        const p = j * M + k,
          q = p + M;
        idx.push(p, q, q + 1, p, q + 1, p + 1);
      }
    for (const k of ["position", "normal"]) s.setAttribute(k, new BufferAttribute(new Float32Array((ROUND + 1) * M * 3), 3));
    s.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2));
    s.setIndex(idx);
    this.strap = new Mesh(arrange(s), solid({ color: 0x141210, rough: 0.7, specular: 0.3 }, "collar"));
    this.strap.name = "strap";
    // its ring is its origin
    const q = new BufferGeometry(),
      B = bell.geometry;
    for (const k of ["position", "normal", "uv"])
      if (B.attributes[k]) {
        const A = B.attributes[k],
          z = A.itemSize,
          o = new Float32Array(A.count * z);
        for (let i = 0; i < A.count; i++) for (let e = 0; e < z; e++) o[i * z + e] = A.getComponent(i, e);
        q.setAttribute(k, new BufferAttribute(o, z));
      }
    q.setIndex(B.index);
    q.computeBoundingBox();
    const x = q.boundingBox!,
      top = q.attributes.position;
    let z = 0,
      m = 0;
    for (let i = 0; i < top.count; i++)
      if (top.getY(i) > x.max.y - 0.0064) {
        z += top.getZ(i);
        m++;
      }
    q.translate(-(x.min.x + x.max.x) / 2, -x.max.y, -z / m);
    this.bell = new Mesh(q, bell.material);
    this.bell.name = "bell";
    if (this.from.length < ROUND) return;
    bell.removeFromParent();
    cat.add(this.strap, this.bell);
  }
  /** Fur lies flat under a strap and stands up again on both sides of it: shorter there, on a copy that is hers alone. */
  static press(g: BufferGeometry) {
    const was = g.attributes.color as BufferAttribute,
      P = g.attributes.position,
      v = new Vector3(),
      c = was.clone();
    for (let i = 0; i < P.count; i++) {
      v.fromBufferAttribute(P, i).sub(O);
      const s = Math.abs(v.dot(N)),
        r = v.length();
      if (r > 0.075 || s > 0.0105) continue;
      c.setX(i, was.getX(i) * (0.24 + 0.76 * smooth(0.0035, 0.0105, s)));
    }
    g.setAttribute("color", c);
  }
  /** After her bones have moved. */
  lay() {
    const { at, out, body, cat } = this,
      n = ROUND,
      turn = (j: number) => (j + n) % n;
    cat.updateWorldMatrix(true, false);
    this.back.copy(cat.matrixWorld).invert();
    for (const b of body.skeleton.bones as Bone[]) if (b.parent && !(b.parent as Bone).isBone) b.updateWorldMatrix(true, true);
    body.updateWorldMatrix(true, false);
    const P = body.geometry.attributes.position;
    // three renews this one only when it draws: left as it was, the strap was laid where her neck had been a frame ago, five centimetres behind a trot and twenty behind a scooter
    body.bindMatrixInverse.copy(body.matrixWorld).invert();
    for (const [i, v] of this.used)
      body.applyBoneTransform(i, v.fromBufferAttribute(P, i)).applyMatrix4(body.matrixWorld).applyMatrix4(this.back);
    const mid = MID.set(0, 0, 0);
    this.from.forEach(({ v, w }, j) => {
      at[j].set(0, 0, 0);
      for (let k = 0; k < 3; k++) at[j].addScaledVector(this.used.get(v[k])!, w[k]);
      mid.addScaledVector(at[j], 1 / n);
    });
    // leather is stiff: of the shape of her neck it keeps the round, the oval and the lean, and none of the corners. Where the neck is wider than that it swells, softly too
    const was = at.map((p) => p.clone());
    for (let j = 0; j < n; j++) {
      at[j].copy(mid);
      for (let k = 0; k < n; k++) at[j].addScaledVector(was[k], STIFF[Math.abs(j - k)]);
      at[j].addScaledVector(mid, -1);
    }
    const under = at.map((p, j) => Math.min(0.006, Math.max(0, was[j].distanceTo(mid) - p.distanceTo(mid) - 0.0012)));
    for (let j = 0; j < n; j++) {
      let t = 0,
        d = 0;
      for (let k = -5; k <= 5; k++) {
        const w = Math.exp(-0.12 * k * k);
        d += w * under[turn(j + k)];
        t += w;
      }
      const l = at[j].distanceTo(mid);
      at[j]
        .sub(mid)
        .multiplyScalar((l + (1.5 * d) / t) / l)
        .add(mid);
    }
    const g = this.strap.geometry,
      pos = g.attributes.position as BufferAttribute,
      nor = g.attributes.normal as BufferAttribute;
    for (let j = 0; j < n; j++) {
      const run = RUN.subVectors(at[turn(j + 1)], at[turn(j - 1)]).normalize(),
        o = out[j].subVectors(at[j], mid);
      o.addScaledVector(run, -o.dot(run)).normalize();
    }
    for (let j = 0; j <= n; j++) {
      const q = turn(j % n),
        run = RUN.subVectors(at[turn(q + 1)], at[turn(q - 1)]).normalize(),
        o = out[q],
        w = WIDE.crossVectors(run, o);
      for (let k = 0; k < M; k++) {
        const [x, t] = PROFILE[k],
          r = AIR + t * THICK;
        NOR.copy(at[q])
          .addScaledVector(o, r)
          .addScaledVector(w, x * HALF);
        pos.setXYZ(j * M + k, NOR.x, NOR.y, NOR.z);
        const s = Math.abs(x) === 1 ? 0.8 * x : 0.25 * x;
        NOR.copy(o)
          .multiplyScalar(Math.sqrt(1 - s * s))
          .addScaledVector(w, s);
        nor.setXYZ(j * M + k, NOR.x, NOR.y, NOR.z);
      }
    }
    pos.needsUpdate = nor.needsUpdate = true;
    // the bell slides towards the bottom but stays on her throat: not the very lowest point, which jumps from one to the next, but all of them, the lower the more
    let least = Infinity;
    for (let j = 0; j < n; j++) if (throat(j) > 0) least = Math.min(least, at[j].y);
    let all = 0;
    LOW.set(0, 0, 0);
    OUT.set(0, 0, 0);
    for (let j = 0; j < n; j++) {
      const k = throat(j) * Math.exp(-(((at[j].y - least) / 0.005) ** 2));
      LOW.addScaledVector(at[j], k);
      OUT.addScaledVector(out[j], k);
      all += k;
    }
    LOW.divideScalar(all);
    OUT.normalize();
    // when she sits her chest comes forward under it, and all that wool: the bell rests on the fur, in whatever pose, instead of drowning in it
    OUT.setY(0).normalize();
    let push = 0;
    for (const [i, high] of this.chest) {
      const q = body.applyBoneTransform(i, RUN.fromBufferAttribute(P, i)).applyMatrix4(body.matrixWorld).applyMatrix4(this.back).sub(LOW),
        ahead = q.dot(OUT),
        side = Math.abs(q.x * OUT.z - q.z * OUT.x);
      if (q.y < 0.002 && q.y > -0.024 && side < 0.009 && ahead < 0.03) push = Math.max(push, ahead + high - 0.004);
    }
    this.push = this.push < 0 ? push : this.push + (push - this.push) * 0.25;
    this.bell.position.copy(LOW).addScaledVector(OUT, AIR + THICK * 0.8 + Math.min(0.024, this.push)).y += 0.002;
  }
}
/** The ring starts at her left and goes down first: 1 in front, 0 from the sides back. */
const throat = (j: number) => smooth(0.45, 0.9, Math.sin((2 * Math.PI * j) / ROUND));
/** How much of a point of the ring goes to another so many steps away, when only the first two harmonics are left. */
const STIFF = Array.from(
  { length: ROUND },
  (_, d) => (1 + 2 * Math.cos((2 * Math.PI * d) / ROUND) + 2 * Math.cos((4 * Math.PI * d) / ROUND)) / ROUND,
);
const MID = new Vector3(),
  RUN = new Vector3(),
  WIDE = new Vector3(),
  NOR = new Vector3(),
  LOW = new Vector3(),
  OUT = new Vector3();
