// The lid of the backpack, thrown open. She came out of a hole nobody had opened: here the lid hangs over the front of the bag, its lining outwards, and
// all round it runs the half of the zip that stays with a lid. It belongs to the meshes that are already there, so it costs no drawing of its own.
import { BufferAttribute, Matrix4, Raycaster, Vector3, type BufferGeometry, type Material, type Mesh, type Object3D } from "three/webgpu";
import { smooth } from "../core/math.ts";

/** Metres, in the frame of the opening: half as wide as the bag, how far down it hangs, how round its corners are, and how far it stays from what is under it. */
const WIDE = 0.104,
  LONG = 0.142,
  ROUND = 0.052,
  OFF = 0.0045,
  HINGE = -0.026;
const V = new Vector3(),
  M = new Matrix4();

/** Points for a mesh that has a place, a direction and a tone, and nothing else that matters. */
class Piece {
  readonly p: number[] = [];
  readonly n: number[] = [];
  readonly c: number[] = [];
  readonly idx: number[] = [];
  add(p: Vector3, n: Vector3, c = 1) {
    this.p.push(p.x, p.y, p.z);
    this.n.push(n.x, n.y, n.z);
    this.c.push(c);
    return this.c.length - 1;
  }
  /** A small block: middle, half its sides along x, y and z of a frame. No bottom. */
  block(at: Vector3, x: Vector3, y: Vector3, z: Vector3, c: number) {
    for (const [a, b, o] of [
      [x, y, z],
      [y, z, x],
      [z, y, x.clone().negate()],
      [z, x, y],
      [x, z, y.clone().negate()],
    ] as const) {
      const n = o.clone().normalize(),
        k = [
          [-1, -1],
          [1, -1],
          [1, 1],
          [-1, 1],
        ].map(([i, j]) => this.add(at.clone().add(o).addScaledVector(a, i).addScaledVector(b, j), n, c));
      this.idx.push(k[0], k[1], k[2], k[0], k[2], k[3]);
    }
  }
  /** Into the geometry that is there, whatever numbers it is written in. */
  into(m: Mesh, from: Object3D): number {
    const g = m.geometry as BufferGeometry,
      n = g.attributes.position.count,
      k = this.c.length;
    M.copy(m.matrixWorld).invert().multiply(from.matrixWorld);
    for (const [name, was] of Object.entries(g.attributes) as [string, BufferAttribute][]) {
      const z = name === "position" || name === "normal" ? 3 : was.itemSize,
        o = new BufferAttribute(new Float32Array((n + k) * z), z);
      for (let i = 0; i < n; i++) for (let c = 0; c < z; c++) o.setComponent(i, c, was.getComponent(i, c));
      for (let i = 0; i < k; i++) {
        if (name === "position") {
          V.fromArray(this.p, i * 3).applyMatrix4(M);
          o.setXYZ(n + i, V.x, V.y, V.z);
        } else if (name === "normal") {
          V.fromArray(this.n, i * 3).transformDirection(M);
          o.setXYZ(n + i, V.x, V.y, V.z);
        } else for (let c = 0; c < z; c++) o.setComponent(n + i, c, name === "color" ? (c < 3 ? this.c[i] : 1) : 0);
      }
      g.setAttribute(name, o);
    }
    const I = g.index!.array,
      all = new Uint32Array(I.length + this.idx.length);
    all.set(I);
    this.idx.forEach((v, i) => (all[I.length + i] = v + n));
    g.setIndex(new BufferAttribute(all, 1));
    g.computeBoundingBox();
    g.computeBoundingSphere();
    return n;
  }
}

export function flap(bag: Object3D, nest: Object3D, rich: boolean) {
  bag.updateWorldMatrix(true, true);
  nest.updateWorldMatrix(true, false);
  const of = (k: string) => {
      let f: Mesh | null = null;
      bag.traverse((o) => {
        const m = o as Mesh;
        if (m.isMesh && (m.material as Material).name === k) f ??= m;
      });
      return f as Mesh | null;
    },
    cloth = of("lining"),
    zip = of("zip");
  if (!cloth || !zip) return;
  // what is under it, felt from outside: straps and seams push it out, and it bridges from one to the next
  const U = rich ? 20 : 8,
    R = rich ? 12 : 5,
    ray = new Raycaster(),
    back = new Vector3(0, 0, -1).transformDirection(nest.matrixWorld),
    field: number[][] = [];
  for (let j = 0; j <= R; j++)
    field.push(
      Array.from({ length: U + 1 }, (_, i) => {
        ray.set(V.set((i / U - 0.5) * 2 * WIDE, HINGE - (j / R) * LONG - 0.004, 0.4).applyMatrix4(nest.matrixWorld), back);
        const h = ray.intersectObject(bag, true)[0];
        return h ? 0.4 - h.distance : 0.07;
      }),
    );
  for (let k = 0; k < 3; k++) {
    const was = field.map((r) => r.slice());
    for (let j = 0; j <= R; j++)
      for (let i = 0; i <= U; i++) {
        let s = 0,
          n = 0;
        for (let b = -1; b <= 1; b++)
          for (let a = -1; a <= 1; a++) {
            const q = was[j + b]?.[i + a];
            if (q !== undefined) {
              s += q;
              n++;
            }
          }
        field[j][i] = Math.max(was[j][i], s / n);
      }
  }
  const under = (u: number, v: number) => {
    const x = Math.min(U - 1e-4, Math.max(0, (u * 0.5 + 0.5) * U)),
      y = Math.min(R - 1e-4, Math.max(0, v * R)),
      i = Math.floor(x),
      j = Math.floor(y),
      a = x - i,
      b = y - j;
    return (field[j][i] * (1 - a) + field[j][i + 1] * a) * (1 - b) + (field[j + 1][i] * (1 - a) + field[j + 1][i + 1] * a) * b;
  };
  // half its width at every height: straight sides, two round corners. It is heavy at the edge, where the zip is, and lifts there a little
  const half = (v: number) => {
    const d = Math.max(0, v * LONG - (LONG - ROUND));
    return WIDE - ROUND + Math.sqrt(Math.max(0, ROUND * ROUND - d * d));
  };
  const at = (u: number, v: number, off = 0) => {
    const h = half(v),
      x = u * h,
      s = x / WIDE,
      belly = 0.006 * Math.sin(Math.PI * Math.min(1, v * 1.1)) * (1 - s * s),
      curl = 0.007 * smooth(0.6, 1, v) + 0.004 * smooth(0.7, 1, Math.abs(s)) * smooth(0, 0.3, v),
      roll = smooth(0.12, 0, v);
    return new Vector3(
      x + 0.0025 * Math.sin(v * 5 + 1),
      HINGE + 0.004 - v * LONG - 0.002 * roll,
      under(s, v) * (1 - 0.25 * roll * roll) + OFF + belly + curl + off - 0.004 * roll,
    );
  };
  const facing = (u: number, v: number) => {
    const e = 0.02,
      a = at(u + e, v),
      b = at(u - e, v),
      c = at(u, Math.max(0, v - e)),
      d = at(u, Math.min(0.985, v + e));
    return a.sub(b).cross(c.sub(d)).normalize();
  };
  const lid = new Piece(),
    rows = rich ? 14 : 6,
    cols = rich ? 18 : 6,
    V1 = 0.995,
    ids: number[][] = [];
  for (let j = 0; j <= rows; j++) {
    const v = V1 * (1 - (1 - j / rows) ** 1.35);
    ids.push([]);
    for (let i = 0; i <= cols; i++) {
      const u = (i / cols) * 2 - 1;
      ids[j].push(lid.add(at(u, v), facing(u * 0.98, Math.min(v, 0.95)), 1));
    }
  }
  for (let j = 0; j < rows; j++)
    for (let i = 0; i < cols; i++) {
      const a = ids[j][i],
        b = ids[j][i + 1],
        c = ids[j + 1][i],
        d = ids[j + 1][i + 1];
      lid.idx.push(a, c, b, b, c, d);
    }
  // the edge: down the left side, along the bottom, up the right one, by equal steps
  const way: Vector3[] = [],
    dir: Vector3[] = [],
    fine = 160,
    path = Array.from({ length: fine + 1 }, (_, k) => {
      const t = (k / fine) * 2 - 1,
        v = Math.min(V1, (1 - Math.abs(t) ** 1.6) * 1.35),
        flat = (1 - Math.abs(t) ** 1.6) * 1.35 > V1;
      return { v, u: flat ? null : Math.sign(t) || 1 };
    }),
    corner = path.findIndex((p) => p.u === null),
    last = path.length - 1 - corner;
  const line = path.map((p, k) => at(p.u ?? ((k - corner) / Math.max(1, last - corner)) * 2 - 1, p.v)),
    long = [0];
  for (let k = 1; k < line.length; k++) long.push(long[k - 1] + line[k].distanceTo(line[k - 1]));
  const total = long[long.length - 1],
    N = rich ? 92 : 14;
  for (let k = 0, i = 0; k <= N; k++) {
    const s = (k / N) * total;
    while (i < line.length - 2 && long[i + 1] < s) i++;
    const f = (s - long[i]) / Math.max(1e-6, long[i + 1] - long[i]);
    way.push(line[i].clone().lerp(line[i + 1], f));
  }
  way.forEach((_, k) =>
    dir.push(
      way[Math.min(N, k + 1)]
        .clone()
        .sub(way[Math.max(0, k - 1)])
        .normalize(),
    ),
  );
  const z = new Vector3(0, 0, 1),
    frame = (k: number) => {
      const t = dir[k],
        out = t.clone().cross(z).normalize(),
        mid = new Vector3(0, HINGE - LONG * 0.45, way[k].z);
      if (out.dot(way[k].clone().sub(mid)) < 0) out.negate();
      return { t, out, up: z.clone() };
    };
  // the edge turns round itself and shows its thickness; then the tape, and the teeth on it
  const turn = [
      [0, 0.0],
      [0.0022, -0.0012],
      [0.0016, -0.0042],
      [-0.004, -0.005],
    ] as const,
    tape = new Piece();
  let was: number[] | null = null,
    strip: number[] | null = null;
  way.forEach((p, k) => {
    const { t, out, up } = frame(k),
      ring = turn.map(([o, h], i) =>
        lid.add(
          p.clone().addScaledVector(out, o).addScaledVector(up, h),
          out
            .clone()
            .multiplyScalar(i ? 1 : 0.4)
            .addScaledVector(up, i === 0 ? 1 : i === 1 ? 0.5 : -0.4)
            .normalize(),
          i > 1 ? 0.5 : 1,
        ),
      ),
      flat = [-0.0105, 0.0004].map((o) => tape.add(p.clone().addScaledVector(out, o).addScaledVector(up, 0.0011), up, 0.5));
    // which way round a side is laid depends on where it runs: asked of the geometry, not remembered
    const quad = (q: Piece, a: number, b: number, c: number, d: number) => {
      const P = (i: number) => new Vector3().fromArray(q.p, i * 3),
        n = P(b)
          .sub(P(a))
          .cross(P(c).sub(P(a)));
      if (n.dot(new Vector3().fromArray(q.n, a * 3)) >= 0) q.idx.push(a, b, c, b, d, c);
      else q.idx.push(a, c, b, b, c, d);
    };
    if (was) for (let i = 0; i < turn.length - 1; i++) quad(lid, was[i], ring[i], was[i + 1], ring[i + 1]);
    if (strip) quad(tape, strip[0], flat[0], strip[1], flat[1]);
    was = ring;
    strip = flat;
    if (rich && k > 0 && k < N)
      tape.block(
        p.clone().addScaledVector(out, -0.0012).addScaledVector(up, 0.0014),
        t.clone().multiplyScalar(0.0014),
        out.clone().multiplyScalar(0.0023),
        up.clone().multiplyScalar(0.0011),
        0.34,
      );
  });
  // the slider went all the way and hangs at the end of its road
  {
    const k = Math.round(N * 0.955),
      { t, out, up } = frame(k),
      p = way[k];
    tape.block(
      p.clone().addScaledVector(up, 0.002),
      t.clone().multiplyScalar(0.0065),
      out.clone().multiplyScalar(0.0048),
      up.clone().multiplyScalar(0.0022),
      0.6,
    );
    tape.block(
      p.clone().add(new Vector3(0.002, -0.017, 0.0035)),
      new Vector3(0.0028, 0, 0),
      new Vector3(0, 0.0125, 0),
      new Vector3(0, 0, 0.0009),
      0.5,
    );
  }
  lid.into(cloth, nest);
  tape.into(zip, nest);
}

/** Where the lower half of each shoulder strap comes home. The band he wears stops flat against the bag: here it goes through a buckle and under a wing of
    webbing sewn into the seam, the way it does on any backpack. Same frame as the bag, mirrored for the other side. What comes back folds them away: a bag that
    stands on a wall by itself has no band to hold them out. */
export function wings(bag: Object3D, rich: boolean): (worn: boolean) => void {
  bag.updateWorldMatrix(true, true);
  let web: Mesh | null = null,
    hard: Mesh | null = null,
    shell: Mesh | null = null;
  bag.traverse((o) => {
    const m = o as Mesh;
    if (!m.isMesh) return;
    const k = (m.material as Material).name;
    if (k === "strap") web ??= m;
    else if (k === "plastic") hard ??= m;
    else if (k === "backpack_fabric") shell ??= m;
  });
  if (!web || !hard || !shell) return () => {};
  const tab = new Piece(),
    clip = new Piece(),
    ray = new Raycaster(),
    D = new Vector3(),
    n = rich ? 9 : 3;
  for (const s of [1, -1]) {
    const inwards = D.set(-s, 0, 0).transformDirection(bag.matrixWorld).clone(),
      skin = (y: number, z: number) => {
        ray.set(V.set(s * 0.4, y, z).applyMatrix4(bag.matrixWorld), inwards);
        const h = ray.intersectObject(shell!, false)[0];
        return h ? 0.4 - h.distance : 0;
      };
    // from the band, which it covers on both faces, to the seam, twice as tall there; it never goes under what it is sewn to
    const rows = Array.from({ length: n + 1 }, (_, k) => {
      const t = k / n,
        z = 0.006 - 0.088 * t,
        mid = -0.362 - 0.012 * smooth(0, 0.35, t),
        tall = 0.0125 + 0.014 * smooth(0.15, 0.85, t);
      return [-1, 0, 1].map((e) => {
        const y = mid + e * tall;
        return new Vector3(s * (Math.max(0.1555 - 0.004 * t, skin(y, z) + 0.0024) + (e ? 0 : 0.0006)), y, z);
      });
    });
    const up = new Vector3(s, 0, 0),
      face = rows.map((r) => r.map((p) => tab.add(p, up, 0.95))),
      rim = rows.map((r) =>
        [0, 2].map((e) =>
          [0, -0.0028].map((d) => tab.add(r[e].clone().add(new Vector3(s * d, 0, 0)), new Vector3(0, e - 1, 0), d ? 0.45 : 0.8)),
        ),
      );
    const quad = (a: number, b: number, c: number, d: number, out: Vector3) => {
      const P = (i: number) => new Vector3().fromArray(tab.p, i * 3);
      if (
        P(b)
          .sub(P(a))
          .cross(P(c).sub(P(a)))
          .dot(out) >= 0
      )
        tab.idx.push(a, b, c, b, d, c);
      else tab.idx.push(a, c, b, b, c, d);
    };
    for (let k = 0; k < n; k++) {
      for (const e of [0, 1]) quad(face[k][e], face[k][e + 1], face[k + 1][e], face[k + 1][e + 1], up);
      for (const e of [0, 1]) quad(rim[k][e][0], rim[k][e][1], rim[k + 1][e][0], rim[k + 1][e][1], new Vector3(0, e ? 1 : -1, 0));
    }
    // the end of the wing, folded and stitched, and the ladder of the buckle: two sides and three rungs
    const brick = (q: Piece, x: number, y: number, z: number, d: number, h: number, w: number, c: number) => {
      const a = new Vector3(0, h, 0),
        b = new Vector3(0, 0, w);
      q.block(new Vector3(x, y, z), s > 0 ? a : b, s > 0 ? b : a, new Vector3(s * d, 0, 0), c);
    };
    const x = s * 0.1565,
      bar = (y: number, z: number, h: number, w: number, o = 0) => brick(clip, x + s * o, y, z, 0.0024, h, w, 1);
    brick(tab, s * 0.1555, -0.362, 0.006, 0.0022, 0.0125, 0.0035, 0.9);
    if (rich) {
      for (const e of [-1, 1]) bar(-0.3595 + e * 0.0155, 0.019, 0.0026, 0.0135);
      for (const [z, o] of [
        [0.0075, 0],
        [0.019, 0.0014],
        [0.0305, 0],
      ])
        bar(-0.3595, z, 0.0155, 0.0021, o);
    } else bar(-0.3595, 0.019, 0.017, 0.0125);
  }
  const sets = (
    [
      [tab, web],
      [clip, hard],
    ] as [Piece, Mesh][]
  ).map(([q, m]) => {
    const first = q.into(m, bag),
      P = m.geometry.attributes.position as BufferAttribute,
      out = P.array.slice(first * 3),
      away = out.slice(),
      M = m.matrixWorld.clone().invert().multiply(bag.matrixWorld);
    for (let i = 0; i < q.c.length; i++)
      V.fromArray(q.p, i * 3)
        .setZ(Math.min(V.z, -0.052))
        .setX(Math.sign(V.x) * Math.min(Math.abs(V.x), q === tab ? 1 : 0.12))
        .applyMatrix4(M)
        .toArray(away, i * 3);
    return { P, first, out, away };
  });
  return (worn) => {
    for (const { P, first, out, away } of sets) {
      P.array.set(worn ? out : away, first * 3);
      P.needsUpdate = true;
    }
  };
}
